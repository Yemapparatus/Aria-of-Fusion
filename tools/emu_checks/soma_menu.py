"""His menu on the station in Aria's look (docs/design/m9-soma-menu.md; src/soma/amenu.c).

soma-menu  The playtest image (as soma-fixes-1118 builds it). One tracer session on a blank chip: New as SOMA, Mina's
  question, Yes, the station (soma_walker.to_station), Main Deck room 8 loaded through its door; souls, weapons, armour,
  Potions and two ability souls written into his record (as tools/spikes/soma-menu/pages.py does), HP 150 of 320.
  first    START, B as the room's first pause: OBJ VRAM (all 32 KiB, his own animating tiles 0-3 aside) and the OBJ
           palette as they were, the BG palette but for the room's animated row 1 (the lead, 2026-11-19: the Gadora and
           the ice X gone after a pause: his menu saved only 16 KiB of the 32 Fusion's pause saves).
  settle   UP+SELECT (m10: SELECT alone swaps his sets), B: Fusion's own map, not his menu (struct Am +2 menus opened unchanged); back in play.
  mars page  (before that B) R: MARS's own status page, Samus's equipment (Fusion's pause state +0x28 is 1, BG0 off in
           the pause screen's DISPCNT, BG0CNT not the old page's 0x0C04); B: the map again (state 0). The lead,
           2026-11-19: the old black-and-white page (menu.c) removed, his things only in this menu (m9 8).
  flash    START (his record's status bit 0 set first): from the frame his menu begins (Am +2 counted) six black
           frames, none white, then lit: Aria's frame 0 and 5 black (m9 3). The first version drew in forced blank,
           which the GBA shows white (4 frames measured): the lead's "small flash when entering the menu".
  status   the main page's status word at cells (12..15, 9) is Aria's word 2 (BG0 art 0x32A-0x32D) for status bit 0
           (Aria's sub_080471E4), not GOOD; the bit is cleared again after.
  main     his menu (Am +7 page 0) in Aria's registers (DISPCNT 0x1300 shadow), BG0's four main-page labels
           (tiles 0x340, 0x350, 0x360, 0x370 at cells (2, 12..15)), the hand (OAM tile 30, palette 13), his STR and
           ATT as BG0 digits where Aria prints them (right columns 14 and 24, row 5) equal to the figures the unit
           derives (combat.c struct Bal +4 STR, +0 ATK).
  before A A: SOULSET (page 1) with its slot column: the red list already drawn on BG0 (cells (3, 10) and (3, 11) map
           the list's text fields), as Aria (the lead, 2026-11-19).
  soul     A: the red list; DOWN: the third entry; A: his record's red soul byte is that entry's
           by Aria's list rule ("---", then the souls he owns in Aria's order, a soul's count the sum of its two
           nibbles; worked out here from his record) (Am +C cursor 2); the song started last is Aria's 0xF4 (sound.c
           SND_LAST).
  recent   A, DOWN, DOWN, A: a second red soul equipped; A: the list now leads (after "---") with the soul equipped
           before it, not in index order (Aria's four recently used, player block +0x180; the lead, 2026-11-19:
           "category ordering should have a basis in the most recent soul or item used before").
  icons equip  B, DOWN, A: EQUIP (page 2): a 16 x 16 OBJ in palette 6 at (104, 34 + 16 k) for each slot holding an
           item and at (20, 132) for the HAND's, and nowhere else, each the pixels of that item's icon in the image's
           copy of Aria's icon sheets (the record's +2); OBJ row 6 Aria's (the common palette record's row 2). Places
           as Aria's OAM was measured (m9 3).
  equip    A: the HAND list; DOWN; A: the weapon byte is the entry's ("---", then the weapons he holds in index
           order).
  icons item  B, DOWN, A: ITEM USE (page 3) opens on the Potion: its icon, Aria's, at (20, 132), the only one.
  item     A on the Potion: HP 150 + its amount (Aria's item record), its count one less, the song 0xF8.
  ability  B, DOWN, A: ABILITY (page 4): A on ability soul 0 flips bit 0 of +0x13A, the song 0xF4.
  close    B, B: back in play (sub-mode 2) within 60 frames; the kernel's copy of his record (the chip) holds the red
           soul, weapon, Potion count and ability bit; the unit took the weapon (WeapState +0) and the red soul
           (combat.c Cmb +5).
  room     START, B again: the room as it was (OBJ VRAM and its palette as in first; BG VRAM differs at most in the
           menu's and the map's scratch areas).
  samus    (not here: soma-mode and the Samus checks keep START for her.)

Mutations (SOMA_MENU_MUTATE): nomenu (SOMA_MUT_NO_AMENU: START opens Fusion's map for him, as before) fails main;
backup16 (SOMA_MUT_BACKUP_16K: 16 KiB of OBJ VRAM saved, as before) fails first; lista (SOMA_MUT_LIST_ON_A: a slot's
list blank until A, as before) fails before A; recent (SOMA_MUT_NO_RECENT: index order only) fails recent; noicons
(SOMA_MUT_NO_ICONS: no icons, as before) fails icons equip and icons item; flash (SOMA_MUT_OPEN_FLASH: forced blank
while it opens, as before) fails flash; good (SOMA_MUT_STATUS_GOOD: always GOOD, as before) fails status; oldpage
(SOMA_MUT_OLD_PAGE: the retired page and its patch built in, as before) fails mars page.
"""
import json
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import heroes_play as H
from . import soma_walker as SW
from .soma_quarantine_bay import build_image
from .soma_fixes_1119b import door_to

import sram_trace as T  # noqa: E402

MUT_DEFINES = {"nomenu": "SOMA_MUT_NO_AMENU", "backup16": "SOMA_MUT_BACKUP_16K", "lista": "SOMA_MUT_LIST_ON_A",
               "recent": "SOMA_MUT_NO_RECENT", "noicons": "SOMA_MUT_NO_ICONS", "flash": "SOMA_MUT_OPEN_FLASH",
               "good": "SOMA_MUT_STATUS_GOOD", "oldpage": "SOMA_MUT_OLD_PAGE"}
PAUSE_STATE = 0x030014AC                 # mf PAUSE_SCREEN_DATA +0x28: 0 the map, 1 the status page (pause_screen.c)
PAUSE_DISPCNT = 0x030016EC               # mf PAUSE_SCREEN_DATA.dispcnt, which PauseScreenVBlank writes
OLD_PAGE_BG0CNT = 0x0C04                 # the retired page (menu.c) turned BG0 on at char base 1, screen block 12
WK_LIST = 0x03001484 + 16                # amenu.c struct Wk +0x10: the list's entries (Wk +5 their count)
WK_COUNT = 0x03001484 + 5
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
    for b in (2, 3, 4, 13):                          # blue byte b at nibble b - 1 (Aria's, m9-soma-menu.md 4)
        i = b - 1
        t.write(PB + 0xF8 + i // 2, 8, t.read(PB + 0xF8 + i // 2, 8) | (1 << (4 * (i & 1))))
    for w in (1, 3, 10, 11):
        t.write(PB + 0x58 + w, 8, 1)
    for a in (1, 2):
        t.write(PB + 0x93 + a, 8, 1)
    t.write(PB + 0xAC, 8, 1)                         # accessory 0x19, worn: EQUIP's third icon (m9 7)
    t.write(PB + 0x11, 8, 0x19)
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
    return {"bgpal": bytes(t.mem(0x05000000, 512)), "objpal": bytes(t.mem(0x05000200, 512)),
            "obj": bytes(t.mem(0x06010000, 0x8000)), "bg": bytes(t.mem(0x06000000, 0x10000))}


def room_diff(before, after):
    return {"obj_blocks": sorted({i // 1024 for i in range(0x8000) if before["obj"][i] != after["obj"][i]}),
            "objpal_rows": sorted({i // 32 for i in range(512) if before["objpal"][i] != after["objpal"][i]}),
            "pal_rows": sorted({i // 32 for i in range(512) if before["bgpal"][i] != after["bgpal"][i]}),
            "bg_blocks": sorted({i // 1024 for i in range(0x10000) if before["bg"][i] != after["bg"][i]})}


ICON_SHEETS = (0x081C5E00, 0x081C7E04, 0x081C9E08)   # vanilla Aria: the item icon sheets (cvaos sub_0801232C)
ICON_PAL = 0x082099FC                                 # the common OBJ palette record; its row 2 is OBJ row 6
RECORDS = {"weapon": (0x08505D3C, 28), "armour": (0x085063B0, 20), "item": (0x08505B3C, 16)}


def aria_offset(a):
    lay = C.layout.load()
    return lay.offset(lay.to_combined("aria", a))


def icon_pixels(rom, kind, i):
    """The 128 bytes of the icon of Aria's record `kind` i, from the image's copy of Aria's sheets (its +2 the icon,
    1 on): the top two tiles, then the bottom two (0x200 on)."""
    base, size = RECORDS[kind]
    n = rom[aria_offset(base + size * i + 2)]
    k = (n - 1) & 63
    s = aria_offset(ICON_SHEETS[(n - 1) >> 6]) + 4 + (k >> 3) * 0x400 + (k & 7) * 0x40
    return rom[s:s + 64] + rom[s + 0x200:s + 0x240]


def shown_icons(t):
    """The 16 x 16 OBJ in palette 6 on the screen: {(x, y): their four tiles as the 2D map lays them}."""
    oam, vram, r = t.mem(0x07000000, 1024), t.mem(0x06010000, 0x8000), {}
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", oam, 8 * i)
        if (a0 >> 8) & 3 == 2 or a0 >> 14 or a1 >> 14 != 1 or a2 >> 12 != 6:
            continue
        tl = a2 & 0x3FF
        r[(a1 & 0x1FF, a0 & 0xFF)] = b"".join(vram[(tl + d) * 32:(tl + d + 1) * 32] for d in (0, 1, 32, 33))
    return r


def icons_step(t, rom, expect):
    """m9 7: the icons shown against `expect` {(x, y): (kind, index)}, and OBJ row 6 against Aria's."""
    got = shown_icons(t)
    row = aria_offset(ICON_PAL) + 4 + 2 * 32
    res = {"at": sorted(got), "want_at": sorted(expect),
           "same": {"%d,%d" % xy: got.get(xy) == icon_pixels(rom, *ki) for xy, ki in expect.items()},
           "row6": bytes(t.mem(0x05000200 + 6 * 32, 32)) == rom[row:row + 32]}
    res["ok"] = set(got) == set(expect) and all(res["same"].values()) and res["row6"] and bool(expect)
    return res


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
        # the first pause in the room is his menu (the lead's report of 2026-11-19: sprites gone after it)
        before = snap(t)
        press(t, "START", 40)
        press(t, "B", 80)
        r["first"] = fr = room_diff(before, snap(t))
        want(set(fr["obj_blocks"]) <= {0, 1, 2, 3} and not fr["objpal_rows"] and set(fr["pal_rows"]) <= {1},
             "first: his menu as the room's first pause left OBJ VRAM or the palettes changed: %r", fr)
        press(t, "UP+SELECT", 60)          # m10 (Lane D): the map is UP+SELECT; SELECT swaps his sets
        n0 = am(t)["opened"]
        r["settle"] = {"am": am(t), "flag": t.read(0x03000B84, 8)}
        # m9 8 (the lead, 2026-11-19: the old page removed): R on the map is MARS's own status page while he plays
        press(t, "R", 60)
        r["mars_page"] = mp = {"state": t.read(PAUSE_STATE, 8), "dispcnt": t.read(PAUSE_DISPCNT, 16),
                               "bg0cnt": t.read(0x04000008, 16)}
        t.shot(os.path.join(out, "R-mars-page.png"))
        press(t, "B", 60)
        mp["back"] = t.read(PAUSE_STATE, 8)
        want(mp["state"] == 1 and not mp["dispcnt"] & 0x0100 and mp["bg0cnt"] != OLD_PAGE_BG0CNT and mp["back"] == 0,
             "mars page: R on the station's map while he plays is not MARS's own status page (BG0 off, not the old "
             "page's BG0), or B does not return to the map: %r", mp)
        press(t, "B", 80)
        want(am(t)["opened"] == n0 and t.read(SUBMODE, 16) == 2, "settle: UP+SELECT did not open Fusion's map: %r", r)

        # m9 7: a status bit he brought from the castle shows Aria's word; the opening is black, never white
        t.write(PB + 0x14, 8, 1)
        t.keys("START")
        rows, _ = t.frames(2, watch=((AM + 2, 16),))
        t.keys("none")
        rows2, _ = t.frames(28, watch=((AM + 2, 16),))
        rows += rows2
        f0 = next((x["frame"] for x in rows if x["v"][0] != n0), -1)     # the frame his menu began (Am +2 counted)
        opening = [x for x in rows if f0 <= x["frame"] < f0 + 6]
        black = 0
        for x in rows:
            if x["frame"] >= f0 >= 0:
                if x["lit"]:
                    break
                black += 1
        r["flash"] = fl = {"menu_first": f0, "white": [x["white"] for x in opening], "black": black}
        want(len(opening) == 6 and max(fl["white"]) == 0 and black == 6,
             "flash: his menu's opening is not black for Aria's 6 frames (frame 0 and 5 more; forced blank shows "
             "white): %r", fl)
        r["status"] = st = [t.read(MAP0 + 2 * (9 * 32 + 12 + k), 16) & 0x3FF for k in range(4)]
        want(st == [0x32A, 0x32B, 0x32C, 0x32D], "status: status bit 0 does not show Aria's word 2: %r", st)
        t.write(PB + 0x14, 8, 0)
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
        r["before_a"] = ba = {"inList": am(t)["list"], "cells": [t.read(MAP0 + 2 * ((10 + k) * 32 + 3), 16) & 0x3FF
                                                                   for k in range(2)]}
        want(ba["inList"] == 0 and ba["cells"] == [0x240, 0x240 + 24],
             "before A: SOULSET's red list is not shown before A (Aria shows it): %r", ba)
        press(t, "A", 12)
        press(t, "DOWN", 8)
        cur = am(t)["cur"]
        press(t, "A", 6)
        r["soul"] = s = {"am": am(t), "red": t.read(PB + 0x0D, 8), "snd": t.read(SND_LAST, 16)}
        t.shot(os.path.join(out, "S-soul.png"))
        s["want"] = reds[cur - 1]           # "---", then what he owns in Aria's order
        want(cur == 2 and s["am"]["page"] == 1 and s["red"] == s["want"] and s["snd"] == 0xF4,
             "soul: the third red entry was not equipped with 0xF4: %r (cursor %d, owned %r)", s, cur, reds)
        # a second equip (the next entry down), then the list again: the soul before it comes first (Aria's recently
        # used, player block +0x180)
        press(t, "A", 12)
        press(t, "DOWN", 8)
        press(t, "DOWN", 8)
        second = am(t)["cur"]
        press(t, "A", 6)
        press(t, "A", 12)
        n = t.read(WK_COUNT, 8)
        lst = [t.read(WK_LIST + k, 8) for k in range(min(n, 8))]
        s["recent"] = rc = {"second_cursor": second, "red_now": t.read(PB + 0x0D, 8), "list": lst,
                            "recent_bytes": [t.read(PB + 0x180 + k, 8) for k in range(4)]}
        want(len(lst) > 2 and lst[0] == 0xFF and lst[1] == s["want"] and lst[1:] != sorted(lst[1:]),
             "recent: after a second equip the list does not lead with the soul equipped before: %r", rc)
        press(t, "B", 8)

        press(t, "B", 30)
        press(t, "DOWN", 8)
        press(t, "A", 30)
        # m9 7: EQUIP's icons, Aria's: each slot's item at (104, 34 + 16 k), the HAND's in the description box
        slots = [t.read(PB + o, 8) for o in (0x0C, 0x10, 0x11)]
        ex = {(104, 34 + 16 * k): ("weapon" if k == 0 else "armour", b) for k, b in enumerate(slots) if b != 0xFF}
        if slots[0] != 0xFF:
            ex[(20, 132)] = ("weapon", slots[0])
        r["icons_equip"] = ie = icons_step(t, rom, ex)
        ie["slots"] = slots
        t.shot(os.path.join(out, "E-equip.png"))
        want(ie["ok"], "icons equip: EQUIP's item icons are not Aria's at Aria's places: %r", ie)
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
        amount = rom[aria_offset(ITEMS + 0xA)] | rom[aria_offset(ITEMS + 0xB)] << 8
        r["icons_item"] = ii = icons_step(t, rom, {(20, 132): ("item", 0)})   # the list opens on the Potion
        want(ii["ok"], "icons item: ITEM USE's Potion icon is not Aria's at (20, 132): %r", ii)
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
        want(c["submode"] == 2 and c["rec"] == {"red": s["recent"]["red_now"], "weapon": q["want"], "potions": 2,
                                                "abil_on": ab["after"]}
             and c["unit_weapon"] == q["want"] and c["unit_red"] == s["recent"]["red_now"],
             "close: not in play with his choices kept: %r", c)

        before = snap(t)
        press(t, "START", 40)
        press(t, "B", 80)
        r["room"] = rm = room_diff(before, snap(t))
        scratch = {5, 6, 7, 16, 17, 63} | set(range(32, 56))
        want(set(rm["obj_blocks"]) <= {0, 1, 2, 3} and not rm["objpal_rows"] and set(rm["pal_rows"]) <= {1}
             and set(rm["bg_blocks"]) <= scratch, "room: not as it was after his menu: %r", rm)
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
