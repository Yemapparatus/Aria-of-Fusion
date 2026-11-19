"""His menu on the station in Aria's look (docs/design/m9-soma-menu.md; src/soma/amenu.c).

soma-menu  The playtest image (as soma-fixes-1118 builds it). One tracer session on a blank chip: New as SOMA, Mina's
  question, Yes, the station (soma_walker.to_station), Main Deck room 8 loaded through its door; souls, weapons, armour,
  Potions and two ability souls written into his record (as tools/spikes/soma-menu/pages.py does), HP 150 of 320.
  settle   SELECT, B: Fusion's own map, not his menu (struct Am +2 menus opened unchanged); back in play.
  main     START: his menu (Am +7 page 0) in Aria's registers (DISPCNT 0x1300 shadow), BG0's four main-page labels
           (tiles 0x340, 0x350, 0x360, 0x370 at cells (2, 12..15)), the hand (OAM tile 30, palette 13), his STR and
           ATT as BG0 digits where Aria prints them (right columns 14 and 24, row 5) equal to the figures the unit
           derives (combat.c struct Bal +4 STR, +0 ATK).
  soul     A: SOULSET (page 1); A: the red list; DOWN: the third entry; A: his record's red soul byte is that entry's
           by Aria's list rule ("---", then the souls he owns in Aria's order, a soul's count the sum of its two
           nibbles; worked out here from his record) (Am +C cursor 2); the song started last is Aria's 0xF4 (sound.c
           SND_LAST).
  equip    B, DOWN, A: EQUIP (page 2); A: the HAND list; DOWN; A: the weapon byte is the entry's ("---", then the
           weapons he holds in index order).
  item     B, DOWN, A: ITEM USE (page 3): A on the Potion: HP 150 + its amount (Aria's item record), its count one
           less, the song 0xF8.
  ability  B, DOWN, A: ABILITY (page 4): A on ability soul 0 flips bit 0 of +0x13A, the song 0xF4.
  close    B, B: back in play (sub-mode 2) within 60 frames; the kernel's copy of his record (the chip) holds the red
           soul, weapon, Potion count and ability bit; the unit took the weapon (WeapState +0) and the red soul
           (combat.c Cmb +5).
  room     START, B again: the room as it was (OBJ VRAM's first 16 KiB and BG palette rows other than the room's
           animated row 1 equal before and after; BG VRAM differs at most in the menu's and the map's scratch areas).
  samus    (not here: soma-mode and the Samus checks keep START for her.)

Mutation (SOMA_MENU_MUTATE): nomenu (SOMA_MUT_NO_AMENU: START opens Fusion's map for him, as before) fails main.
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import heroes_play as H
from . import soma_walker as SW
from .soma_quarantine_bay import build_image
from .soma_fixes_1119b import door_to

import sram_trace as T  # noqa: E402

MUT_DEFINES = {"nomenu": "SOMA_MUT_NO_AMENU"}
REC = 0x0203E800
PB = REC + 0x10
AM = 0x03006780
MAP0 = 0x0600E000
SND_LAST = 0x03006366
BAL = 0x030064D4
W_WEAPON = 0x03006040
C_SOUL = 0x03006205
SOMA_HP = 0x03006030
SUBMODE = 0x03000BE0
ITEMS = 0x08505B3C                       # vanilla Aria: item records, 16 B (+0xA amount)


def give(t):
    for b in (1, 3, 4, 7, 12, 30, 38):
        i = b - 1
        t.write(PB + 0xC0 + i // 2, 8, t.read(PB + 0xC0 + i // 2, 8) | (1 << (4 * (i & 1))))
    for b in (2, 3, 4, 13):
        t.write(PB + 0xF8 + b // 2, 8, t.read(PB + 0xF8 + b // 2, 8) | (1 << (4 * (b & 1))))
    for w in (1, 3, 10, 11):
        t.write(PB + 0x58 + w, 8, 1)
    for a in (1, 2):
        t.write(PB + 0x93 + a, 8, 1)
    t.write(PB + 0x38, 8, 3)
    t.write(PB + 0x136, 8, 0x11)
    t.write(SOMA_HP, 16, 150)


def press(t, k, n):
    t.keys(k)
    t.run(2)
    t.keys("none")
    t.run(n)


def am(t):
    b = t.mem(AM, 16)
    return {"want": b[0], "opened": b[2] | b[3] << 8, "dispcnt": b[4] | b[5] << 8, "page": b[7], "cur": b[12],
            "slot": b[13], "list": b[14], "main": b[15]}


def snap(t):
    return {"bgpal": bytes(t.mem(0x05000000, 512)), "obj": bytes(t.mem(0x06010000, 0x4000)),
            "bg": bytes(t.mem(0x06000000, 0x10000))}


def session(img, out, want):
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    P, r = [], {}
    p = AP.Play(t, P)
    rom = open(img, "rb").read()
    try:
        SW.to_station(t, p, P)
        SW.warp(t, 0, door_to(0, 8))
        t.run(60)
        give(t)
        n0 = am(t)["opened"]
        press(t, "SELECT", 60)
        r["settle"] = {"am": am(t), "flag": t.read(0x03000B84, 8)}
        press(t, "B", 80)
        want(am(t)["opened"] == n0 and t.read(SUBMODE, 16) == 2, "settle: SELECT did not open Fusion's map: %r", r)

        press(t, "START", 30)
        a = r["main"] = {"am": am(t), "labels": [t.read(MAP0 + 2 * ((12 + i) * 32 + 2), 16) for i in range(4)],
                         "oam0": [t.read(0x07000000 + k * 2, 16) for k in range(3)],
                         "str": [t.read(MAP0 + 2 * (5 * 32 + c), 16) & 0x3FF for c in (13, 14)],
                         "att": [t.read(MAP0 + 2 * (5 * 32 + c), 16) & 0x3FF for c in (23, 24)],
                         "bal": {"str": t.read(BAL + 4, 16), "atk": t.read(BAL, 16)}}
        t.shot(os.path.join(out, "M-main.png"))

        def digits(cells):
            return int("".join(str(c - 0x300) for c in cells if 0x300 <= c <= 0x309) or "-1")
        want(a["am"]["opened"] == n0 + 1 and a["am"]["page"] == 0 and a["am"]["dispcnt"] == 0x1300,
             "main: START did not open his menu: %r", a)
        want([v & 0x3FF for v in a["labels"]] == [0x340, 0x350, 0x360, 0x370], "main: the page's labels: %r", a)
        want(a["oam0"][2] & 0x3FF == 30 and a["oam0"][2] >> 12 == 13, "main: no hand at OAM 0: %r", a)
        want(digits(a["str"]) == a["bal"]["str"] and digits(a["att"]) == a["bal"]["atk"],
             "main: STR and ATT on the page are not the unit's: %r", a)

        def red_count(b):                # Aria's SoulInventory_GetSoulTotal: both nibble groups, index b - 1
            i = b - 1
            return sum((t.read(PB + g + i // 2, 8) >> (4 * (i & 1))) & 0xF for g in (0xC0, 0xDC))
        reds = [b for b in range(1, 0x38) if red_count(b)]
        weapons = [w for w in range(59) if t.read(PB + 0x58 + w, 8)]
        press(t, "A", 30)
        press(t, "A", 12)
        press(t, "DOWN", 8)
        cur = am(t)["cur"]
        press(t, "A", 6)
        r["soul"] = s = {"am": am(t), "red": t.read(PB + 0x0D, 8), "snd": t.read(SND_LAST, 16)}
        t.shot(os.path.join(out, "S-soul.png"))
        s["want"] = reds[cur - 1]           # "---", then what he owns in Aria's order
        want(cur == 2 and s["am"]["page"] == 1 and s["red"] == s["want"] and s["snd"] == 0xF4,
             "soul: the third red entry was not equipped with 0xF4: %r (cursor %d, owned %r)", s, cur, reds)

        press(t, "B", 30)
        press(t, "DOWN", 8)
        press(t, "A", 30)
        press(t, "A", 12)
        press(t, "DOWN", 8)
        e = am(t)
        w0 = t.read(PB + 0x0C, 8)
        press(t, "A", 6)
        r["equip"] = q = {"am": e, "weapon_before": w0, "weapon": t.read(PB + 0x0C, 8)}
        q["want"] = weapons[e["cur"] - 1]
        want(e["page"] == 2 and e["list"] == 1 and e["cur"] == 2 and q["weapon"] == q["want"],
             "equip: the HAND list's third entry was not equipped: %r (held %r)", q, weapons)

        press(t, "B", 30)
        press(t, "DOWN", 8)
        press(t, "A", 30)
        amount = rom[ITEMS + 0x00800000 - 0x08000000 + 0xA] | rom[ITEMS + 0x00800000 - 0x08000000 + 0xB] << 8
        press(t, "A", 8)
        r["item"] = it = {"am": am(t), "hp": t.read(SOMA_HP, 16), "potions": t.read(PB + 0x38, 8),
                          "snd": t.read(SND_LAST, 16), "amount": amount}
        t.shot(os.path.join(out, "I-item.png"))
        want(it["am"]["page"] == 3 and it["hp"] == min(320, 150 + amount) and it["potions"] == 2 and it["snd"] == 0xF8,
             "item: the Potion: %r", it)

        press(t, "B", 30)
        press(t, "DOWN", 8)
        press(t, "A", 30)
        b0 = t.read(PB + 0x13A, 8)
        press(t, "A", 8)
        r["ability"] = ab = {"am": am(t), "before": b0, "after": t.read(PB + 0x13A, 8), "snd": t.read(SND_LAST, 16)}
        want(ab["am"]["page"] == 4 and ab["after"] == ab["before"] ^ 1 and ab["snd"] == 0xF4,
             "ability: A did not switch ability soul 0: %r", ab)

        press(t, "B", 30)
        press(t, "B", 60)
        rec = H.record(t.sram(), 1)[2]
        r["close"] = c = {"submode": t.read(SUBMODE, 16), "am": am(t),
                          "rec": rec and {"red": rec[0x10 + 0x0D], "weapon": rec[0x10 + 0x0C],
                                          "potions": rec[0x10 + 0x38], "abil_on": rec[0x10 + 0x13A]},
                          "unit_weapon": t.read(W_WEAPON, 8), "unit_red": t.read(C_SOUL, 8)}
        t.shot(os.path.join(out, "C-close.png"))
        want(c["submode"] == 2 and c["rec"] == {"red": s["want"], "weapon": q["want"], "potions": 2,
                                                "abil_on": ab["after"]}
             and c["unit_weapon"] == q["want"] and c["unit_red"] == s["want"],
             "close: not in play with his choices kept: %r", c)

        before = snap(t)
        press(t, "START", 40)
        press(t, "B", 80)
        after = snap(t)
        r["room"] = rm = {
            "obj_same": before["obj"] == after["obj"],
            "pal_rows": sorted({i // 32 for i in range(512) if before["bgpal"][i] != after["bgpal"][i]}),
            "bg_blocks": sorted({i // 1024 for i in range(0x10000) if before["bg"][i] != after["bg"][i]})}
        scratch = {5, 6, 7, 16, 17, 63} | set(range(32, 56))
        want(rm["obj_same"] and set(rm["pal_rows"]) <= {1} and set(rm["bg_blocks"]) <= scratch,
             "room: not as it was after his menu: %r", rm)
    finally:
        t.close()
    return r


def soma_menu(check="soma-menu", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_MENU_MUTATE", "")
    img, info = build_image(check, mut, MUT_DEFINES, base)
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["M"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-menu": soma_menu}
