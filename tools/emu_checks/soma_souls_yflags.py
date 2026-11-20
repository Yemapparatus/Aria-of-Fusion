"""Lane O2 of round 5 (docs/design/m8-soma-souls.md 15): the other yellow souls that set a flag, on the station:
Succubus, Dead Warrior, Flesh Golem and Erinys (and Peeping Eye, section 16). src/soma/souls.c ("round 5"), its hooks
in soma.c (swing_step, the ground swing's lock), combat.c (sc_tick, sc_dw_throw), hero.c (soma_hero_kill) and amenu.c
(item_use).

soma-souls-yflags     vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session per
  yellow soul equipped (none, Succubus, Dead Warrior, Flesh Golem, Erinys, Peeping Eye). Each: New with SOMA, the soul owned and
  equipped in Aria's player block with the Winged Skeleton (red soul 1), his record written from it, the walk to Sector 1
  room 21 (as soma-life). The unit must read the soul from his record. Fusion's invincibility timer is held so the
  room's sprite never hurts him; his HP is put at 200.
  S  (none, Succubus) The room's sprite held 20 px in front of him, one swing. Aria (yellow_plan.py, the zombie of the
     castle's 00-00): the hit sets his flag 0x80000 on frame N and HP rises by 5 on N + 1 (100, 105), once a hit; with no
     soul HP stays. Here: the frame the swing meets the sprite (soma.c's hit mask; this sprite, id 115, takes no damage
     from a blade: met is what Aria's flag says, as for the dive kick's rebound) is N; HP 200 to N, 205 from N + 1 with
     Succubus, one heal; 200 throughout with none.
  D  (none, Dead Warrior) The sprite parked away, MP 80; B, then UP+B on the swing's 9th frame. Aria (yellow_plan.py):
     the throw on that frame (state 2, animation 22, MP 80 to 68), the weapon gone; with no soul the swing goes on.
     Here: combat.c's attack state is the throw (kind 4) from the press frame with a spear out and MP less its cost;
     with none it stays the swing (kind 1), no spear, MP 80.
  F  (none, Flesh Golem) His items emptied but one rotting beef (Aria's item 23, a harmful food: type 3); his
     menu (START), ITEM USE (DOWN, DOWN, A), A on it. Aria's rule (sub_0804B36C, read): its amount taken from HP, or
     with Flesh Golem given (amenu.c: up to his maximum; taken, at least 1 left). Here, from HP 250 and its amount 200:
     320 (his maximum) with Flesh Golem, 50 with none, whose record's saved
     flags word is given a stale Flesh Golem bit first (the soul he wears counts, not that word: only Aria updates it).
  E  (none, Erinys; last) The sprite held 40 px in front with health 1, the Winged Skeleton's spear (UP+B) kills it. Aria (sub_080683BC, read): the
     kill's experience x 0x133 / 256. Here: hero.c's last award with Erinys is none's x 307 >> 8 (the same sprite,
     room and area in both sessions).
  P  (none, Peeping Eye) Aria (Object08Update, Object09Update, read): a breakable wall sparkles every 16 frames while
     the soul is worn. Here, the station's breakable blocks drawn as their kind (souls.c souls_peep): on arrival room 21
     is scanned from its first frames (struct O2 +0x36: area 1, room 21, done); then six air cells near him are given
     a clip of each kind (missile, bomb, Power Bomb, Screw Attack, speed booster, shot) and the scan asked again (its
     room byte changed, as a room's load changes it): each cell's BG1 is Fusion's common block graphic of its kind
     (0x8000 | 6, 5, 7, 10, 8, 12). With none: no scan, BG1 unchanged.
soma-souls-yflags-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_YFLAGS_MUTATE), each must make the check fail:
  none  SOULS_MUT_Y6_NONE: the five flag souls do nothing (S, D, F, E and P of their sessions fail).
  dw    SOULS_MUT_DW_NONE: Dead Warrior throws nothing (D fails).
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, SOMA_HP, ENEMY, F_X, F_Y, INVINC, SAVE_ROOM, TO_ROOM21, ROOM21
from . import frontend_common as F

YELLOW_INV, RED_INV = 0x112, 0xC0           # player block: the yellow and red souls' nibbles
WINGED_SKELETON = 1
CMB = 0x03006200                            # combat.c struct Cmb: +0 kind, +4 clock, +0xC last cost, +0x28 spears
S_MP = 0x03006032
W_HITMASK = 0x03006044                      # soma.c struct WeapState +4: the sprites this swing has met (slot 1: bit 1)
Y5 = 0x030065F2                             # souls.c struct O2 +0x32: Succubus due, heals, Dead Warrior throws, Erinys
EXP_LAST = 0x0300617A                       # hero.c struct (0x03006178) +2: experience the last kill gave
REC = 0x0203E800
PB = REC + 0x10
AM = 0x03006780
ITEMS = 0x08505B3C                          # vanilla Aria: item records, 16 B (+8 type, +0xA amount)
ROTTEN = 23
HP_F = 250
MAXHP = 0x03006128                          # hero.c SH.maxHp
SOULS = (("none", None), ("Succubus", 6), ("Dead Warrior", 4), ("Flesh Golem", 7), ("Erinys", 15), ("Peeping Eye", 5))
BGD = 0x03000084                            # mf gBackgroundsData: +8 BG1's decompressed map, +0xC its width; +0x18 clip
CLIP_BEH = 0x03004DDC + 8                   # mf gTilemapAndClipPointers.pClipBehaviors
PEEP = 0x030065F6                           # souls.c struct O2 +0x36: area, room scanned, next row (0xFF done), -, u16
# mf ClipBehavior -> the common tilemap entry of its kind (mf ClipdataTilemap), the cells P gives these kinds
PEEP_KINDS = ((22, 6), (23, 5), (25, 7), (34, 10), (32, 8), (16, 12))
MUT_DEFINES = {"none": "SOULS_MUT_Y6_NONE", "dw": "SOULS_MUT_DW_NONE"}


def park(t, frames, dx=80):
    for _ in range(frames):
        t.write(ENEMY + 4, 16, t.read(F_X, 16) + dx * 4)
        t.write(ENEMY + 2, 16, t.read(F_Y, 16))
        t.write(INVINC, 8, 40)
        t.run(1)


def facing_left(t):
    return not (t.read(0x03001244 + 0x12, 16) & 0x10)     # mf gSamusData.direction: KEY_RIGHT 0x10


def press(t, k, n):
    t.keys(k)
    t.run(2)
    t.keys("none")
    t.run(n)


def test_s(t, tag, soul, want, r):
    t.write(ENEMY + 0x14, 16, 2000)
    t.write(SOMA_HP, 16, 200)
    dx = -20 if facing_left(t) else 20
    park(t, 30, dx)
    rows = []
    for f in range(40):
        t.write(ENEMY + 4, 16, t.read(F_X, 16) + dx * 4)
        t.write(ENEMY + 2, 16, t.read(F_Y, 16))
        t.write(INVINC, 8, 40)
        t.keys("B" if f == 0 else "none")
        t.run(1)
        rows.append((t.read(SOMA_HP, 16), t.read(W_HITMASK, 32) & 2, t.read(Y5 + 1, 8)))
    t.keys("none")
    n = next((f for f in range(1, 40) if rows[f][1] and not rows[f - 1][1]), None)
    r["s"] = {"hit": n, "hp": [x[0] for x in rows], "heals": rows[-1][2]}
    want(n is not None, "%s S: the swing never hit the sprite", tag)
    if n is None:
        return
    if soul == "Succubus":
        want(rows[n][0] == 200 and rows[n + 1][0] == 205 and rows[-1][0] == 205 and rows[-1][2] == 1,
             "S: Succubus: HP %r around the hit on frame %d (Aria: 200, then 205 on the next frame, once)",
             [x[0] for x in rows[n - 1:n + 3]], n)
    else:
        want(all(x[0] == 200 for x in rows), "%s S: HP changed with no Succubus: %r", tag, [x[0] for x in rows])


def test_d(t, tag, soul, want, r):
    t.write(S_MP, 16, 80)
    park(t, 30)
    rows = []
    for f in range(30):
        park_x = t.read(F_X, 16) + 80 * 4
        t.write(ENEMY + 4, 16, park_x)
        t.write(INVINC, 8, 40)
        t.keys("B" if f == 0 else "UP+B" if f == 8 else "none")
        t.run(1)
        spears = sum(1 for i in range(6) if t.read(CMB + 0x28 + 0x18 * i, 8))
        rows.append({"kind": t.read(CMB, 8), "t": t.read(CMB + 4, 8), "mp": t.read(S_MP, 16), "spears": spears})
    t.keys("none")
    r["d"] = {"rows": rows[:16], "cost": t.read(CMB + 0xC, 16), "throws": t.read(Y5 + 2, 8)}
    want(rows[7]["kind"] == 1, "%s D: no ground swing before the press: %r", tag, rows[7])
    if soul == "Dead Warrior":
        x = rows[8]
        want(x["kind"] == 4 and x["t"] == 1 and x["spears"] >= 1 and x["mp"] == 80 - r["d"]["cost"] and
             r["d"]["cost"] > 0 and r["d"]["throws"] == 1,
             "D: Dead Warrior: on the UP+B frame %r (the throw from that frame, a spear, MP less its cost %d)", x,
             r["d"]["cost"])
    else:
        want(rows[8]["kind"] == 1 and all(x["spears"] == 0 and x["mp"] == 80 for x in rows[:20]),
             "%s D: UP+B in a swing threw with no Dead Warrior: %r", tag, rows[8:12])


def test_f(t, tag, soul, want, r, rom_item):
    for i in range(0x20):
        t.write(PB + 0x38 + i, 8, 0)
    t.write(PB + 0x38 + ROTTEN, 8, 1)
    if soul != "Flesh Golem":
        t.write(PB + 6, 8, t.read(PB + 6, 8) | 0x10)     # a stale Flesh Golem bit in his record's saved flags word
    t.write(SOMA_HP, 16, HP_F)
    mx = t.read(MAXHP, 16)
    used0 = t.read(AM + 0xB, 8)
    press(t, "START", 40)
    press(t, "DOWN", 8)
    press(t, "DOWN", 8)
    press(t, "A", 30)
    page = t.read(AM + 7, 8)
    press(t, "A", 10)
    hp = t.read(SOMA_HP, 16)
    r["f"] = {"page": page, "hp": hp, "used": t.read(AM + 0xB, 8) - used0, "left": t.read(PB + 0x38 + ROTTEN, 8),
              "item": rom_item}
    press(t, "B", 30)
    press(t, "B", 80)
    typ, amount = rom_item
    want(page == 3 and typ == 3 and amount > 0, "%s F: ITEM USE not reached (page %d) or item %d not a harmful food %r",
         tag, page, ROTTEN, rom_item)
    if soul == "Flesh Golem":
        w = min(mx, HP_F + amount)
        want(hp == w and r["f"]["used"] == 1, "F: Flesh Golem: HP %d after the rotting beef (Aria: %d + %d to the "
             "maximum %d: %d)", hp, HP_F, amount, mx, w)
    else:
        w = HP_F - amount if HP_F > amount + 1 else 1
        want(hp == w and r["f"]["used"] == 1, "%s F: HP %d after the rotting beef (Aria: %d - %d, at least 1: %d)", tag,
             hp, HP_F, amount, w)


def test_e(t, tag, soul, want, r):
    t.write(ENEMY + 0x14, 16, 1)
    t.write(S_MP, 16, 80)
    dx = -40 if facing_left(t) else 40
    park(t, 20, dx)
    t.write(EXP_LAST, 16, 0)
    for f in range(50):
        if t.read(ENEMY, 16) & 1:
            t.write(ENEMY + 4, 16, t.read(F_X, 16) + dx * 4)
            t.write(ENEMY + 2, 16, t.read(F_Y, 16))
        t.write(INVINC, 8, 40)
        t.keys("UP+B" if f == 0 else "none")       # the Winged Skeleton's spear (the room's sprite takes no beam)
        t.run(1)
    t.keys("none")
    r["e"] = {"last": t.read(EXP_LAST, 16), "kills": t.read(Y5 + 3, 8)}
    want(r["e"]["last"] > 0, "%s E: the swing did not kill the sprite (no experience)", tag)


def test_p(t, tag, soul, want, r):
    scan = [t.read(PEEP + k, 8) for k in range(3)]
    table = [t.read(t.read(CLIP_BEH, 32) + 2 * c, 16) for c in range(256)]
    clip_of = {}
    for c, b in enumerate(table):
        if c and b not in clip_of:
            clip_of[b] = c
    bg1, w1 = t.read(BGD + 8, 32), t.read(BGD + 0xC, 16)
    clip, cw = t.read(BGD + 0x18, 32), t.read(BGD + 0x1C, 16)
    hx, hy = t.read(F_X, 16) // 64, t.read(F_Y, 16) // 64
    cells = []
    for k, (beh, tile) in enumerate(PEEP_KINDS):
        x, y = hx - 1 - k, hy - 2
        ca, ba = clip + 2 * (y * cw + x), bg1 + 2 * (y * w1 + x)
        cells.append({"x": x, "y": y, "beh": beh, "tile": tile, "clip": clip_of.get(beh), "orig": t.read(ca, 16),
                      "bg1": t.read(ba, 16), "ca": ca, "ba": ba})
        if clip_of.get(beh):
            t.write(ca, 16, clip_of[beh])
    t.write(PEEP + 1, 8, 0xFE)                 # the room as if new: the scan again (it runs from a room's first frame)
    park(t, 20)
    for c in cells:
        c["after"] = t.read(c["ba"], 16)
        t.write(c["ca"], 16, c["orig"])
    r["p"] = {"scan": scan, "cells": [{k: v for k, v in c.items() if k not in ("ca", "ba")} for c in cells],
              "redrawn": t.read(PEEP + 4, 16)}
    want(all(c["clip"] and c["orig"] == 0 for c in cells), "%s P: the cells are not air or a kind has no clip: %r", tag,
         r["p"]["cells"])
    if soul == "Peeping Eye":
        want(scan == [1, ROOM21, 0xFF], "P: Peeping Eye: room 21 not scanned from its first frames (%r)", scan)
        want(all(c["after"] == 0x8000 | c["tile"] for c in cells), "P: Peeping Eye: the blocks not drawn as their kind "
             "(BG1 %r, want %r)", [hex(c["after"]) for c in cells], [hex(0x8000 | c["tile"]) for c in cells])
    else:
        want(scan[2] != 0xFF and all(c["after"] == c["bg1"] for c in cells), "%s P: blocks redrawn with no Peeping Eye "
             "(scan %r, BG1 %r)", tag, scan, [(c["bg1"], c["after"]) for c in cells])


def session(img, out, want, tag, soul, rom_item):
    p = Play(img, out, "tmp-yf-" + tag.replace(" ", ""))
    t = p.t
    r = {"soul": tag}
    try:
        p.new()
        p.wait_aria()
        if soul is not None:
            inv = V.ARIA_PLAYER + YELLOW_INV + soul // 2
            t.write(inv, 8, t.read(inv, 8) | (1 << (4 * (soul & 1))))
            t.write(V.ARIA_PLAYER + 0x0F, 8, soul + 1)
        i = WINGED_SKELETON - 1
        t.write(V.ARIA_PLAYER + RED_INV + i // 2, 8, t.read(V.ARIA_PLAYER + RED_INV + i // 2, 8) | (1 << (4 * (i & 1))))
        t.write(V.ARIA_PLAYER + 0x0D, 8, WINGED_SKELETON)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "%s: the probe could not write his record", tag)
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "%s: no lit Fusion frame", tag)
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "%s: not in room 21 (room %d)", tag, t.read(F.F_ROOM, 8))
        park(t, 20)
        if soul is None or tag == "Succubus":
            test_s(t, tag, tag, want, r)
            park(t, 40)
        if soul is None or tag == "Dead Warrior":
            test_d(t, tag, tag, want, r)
            park(t, 60)
        if soul is None or tag == "Flesh Golem":
            test_f(t, tag, tag, want, r, rom_item)
            park(t, 20)
        if soul is None or tag == "Peeping Eye":
            test_p(t, tag, tag, want, r)
            t.shot(os.path.join(out, "P-%s.png" % tag.replace(" ", "")))
        if soul is None or tag == "Erinys":
            test_e(t, tag, tag, want, r)
        t.shot(os.path.join(out, "Y-%s.png" % tag.replace(" ", "")))
    finally:
        t.close()
    return r


def soma_souls_yflags(check="soma-souls-yflags", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_YFLAGS_MUTATE", "")
    name = "soma-souls-yflags" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUT_DEFINES[mut]: 1} if mut else None,
                             **C.base_opts(base))
    rom = open(img, "rb").read()
    delta = C.layout.load().aria_delta
    o = ITEMS + delta - 0x08000000 + ROTTEN * 16
    rom_item = (rom[o + 8], rom[o + 10] | rom[o + 11] << 8)
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    for tag, soul in SOULS:
        res[tag] = session(img, out, want, tag, soul, rom_item)
    none_last, er = res["none"].get("e", {}).get("last"), res["Erinys"].get("e", {})
    if none_last:
        res["erinys_want"] = none_last * 0x133 >> 8
        want(er.get("last") == res["erinys_want"] and er.get("kills") == 1 and res["erinys_want"] != none_last,
             "E: Erinys: the kill gave %r, not none's %d x 0x133 / 256 = %d", er.get("last"), none_last,
             res["erinys_want"])
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-souls-yflags": soma_souls_yflags,
          "soma-souls-yflags-mars-demo": lambda: soma_souls_yflags("soma-souls-yflags-mars-demo", "mars-demo")}
