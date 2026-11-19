"""The lead's playtest notes after the menu (2026-11-19), the ones built in m8-soma-mode.md 60.

soma-fixes-1119e  The playtest image (as soma-fixes-1118 builds it). One tracer session on a blank chip: New as SOMA,
  Mina's question, Yes, the station (soma_walker.to_station), then Main Deck room 8 loaded through its door, block 8.
  alarm     Fusion's low-health alarm (song 0x8D, every 16 frames; mf SamusCheckPlayLowHealthSound), counted as it
            starts on Fusion's track groups (hero_sound.py's reading): with Samus's low-health flag poked on and his HP
            300 it does not start in 70 frames; with his HP 20 (her flag poked off) it starts at least twice; her flag
            is as poked after each (src/soma/life.c soma_low_health, patch soma-low-health).
  blue      Buer (blue soul 4) out, R: a Mimic missile tank (PSPRITE_MIMIC_MISSILE_TANK, weak to missiles only; its
            health poked to 200) held beside him at a wheel's height (soma-balance's place) is hurt by the wheels
            (combat.c blue_touch: any weakness, m8 60; before, only Fusion's bomb weakness).
  galamoth  Galamoth on (soma.c struct Water +1, as combat.c sc_resolve sets it), his HP 200: a blue X spawned 50 px
            from him ends farther from him than it began, and he takes nothing (xpar.c soma_blue_x: Fusion's own AI
            with Samus's Varia bit, MARS's flee); a second held on him is absorbed: his HP 200 -> 230 (Fusion's 30
            energy, 1 HP a unit), no hurt (SomaState +0x19), Fusion's energy and Samus's suit byte unchanged.

Mutations (SOMA_FIXES_MUTATE, each a define of the unit; each must make the check fail):
  alarm     SOMA_MUT_LOW_HEALTH_HERS: Samus's flag decides: alarm fails.
  blue      SOMA_MUT_BLUE_GATE_ONLY: the gate's weakness only: blue fails.
  galamoth  SOMA_MUT_BLUE_X_NO_VARIA: Fusion's AI as for a Samus without Varia: galamoth fails.
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import hero_sound as HS
from . import soma_walker as SW
from .soma_quarantine_bay import build_image
from .soma_fixes_1118 import walk_to, SOMA_S, SPRITES, GUARD
from .soma_fixes_1119b import door_to, INV
from .samus_freeze import spawn

import sram_trace as T  # noqa: E402

MUT_DEFINES = {"alarm": "SOMA_MUT_LOW_HEALTH_HERS", "blue": "SOMA_MUT_BLUE_GATE_ONLY",
               "galamoth": "SOMA_MUT_BLUE_X_NO_VARIA"}
EN, SUIT, LOW = 0x03001310, 0x0300131C, 0x0300131F     # gEquipment: energy, suitMiscStatus, lowHealth
SOMA_HP, SOMA_MP = 0x03006030, 0x03006032
HURTS, KNOCK = SOMA_S + 0x19, SOMA_S + 3
GALAMOTH = 0x03006391                   # soma.c struct Water +1
SONG_LOW_HEALTH = 0x8D
BLUE_X, MIMIC_MISSILE = 0x74, 0xAE
BUER = 4


def pos(t):
    return t.read(SW.F_X, 16), t.read(SW.F_Y, 16)


def face(t, key):
    t.keys(key)
    t.run(1)
    t.keys("none")
    t.run(10)


def alarm(t, out, want):
    tb = HS.Tables("mars")
    r = {}
    for name, hp, flag in (("her_flag_his_hp_300", 300, 1), ("his_hp_20", 20, 0)):
        rows = []
        for f in range(70):
            t.write(SOMA_HP, 16, hp)
            t.write(LOW, 8, flag)
            t.run(1)
            rows.append(HS.fusion_row(t, tb))
        starts = [e for e in HS.fusion_starts(rows, tb, range(0, 8)) if e["id"] == SONG_LOW_HEALTH]   # mf unk_3b78: group 1 (or 0, 5)
        r[name] = {"starts": len(starts), "flag_after": t.read(LOW, 8)}
    t.write(LOW, 8, 0)
    t.write(SOMA_HP, 16, 300)
    t.run(20)
    a, b = r["her_flag_his_hp_300"], r["his_hp_20"]
    want(a["starts"] == 0 and a["flag_after"] == 1,
         "alarm: with her flag on and his HP 300 the alarm started %d times (flag after %d)", a["starts"],
         a["flag_after"])
    want(b["starts"] >= 2 and b["flag_after"] == 0,
         "alarm: with his HP 20 the alarm started %d times (flag after %d)", b["starts"], b["flag_after"])
    return r


def blue(t, out, want):
    r = {}
    walk_to(t, 8)
    face(t, "RIGHT")
    x, y = pos(t)
    slot = spawn(t, MIMIC_MISSILE, y - 80, x + 112)
    want(slot is not None, "blue: no free sprite slot")
    if slot is None:
        return r
    a = SPRITES + 0x38 * slot

    def place(hp=None):
        t.write(a + 4, 16, x + 28 * 4)
        t.write(a + 2, 16, y - 20 * 4)
        t.write(a + 0x26, 8, 8)             # its touch does not reach him
        if hp is not None:
            t.write(a + 0x14, 16, hp)
        t.write(SOMA_HP, 16, 300)
    for f in range(30):
        place(200)
        t.run(1)
    t.write(GUARD + 1, 8, BUER)
    t.write(SOMA_MP, 16, 120)
    log = []
    t.keys("R")
    for f in range(150):
        place()
        h0 = t.read(a + 0x14, 16)
        t.run(1)
        h1 = t.read(a + 0x14, 16)
        if h1 != h0:
            log.append((f, h0 - h1))
        if f == 4:
            t.keys("none")
    t.keys("R")
    t.run(2)
    t.keys("none")
    t.run(30)
    r.update({"hits": log, "status": t.read(a, 16), "id": t.read(a + 0x1D, 8), "props": t.read(a + 0x34, 8)})
    t.write(a, 16, 0)
    t.write(GUARD + 1, 8, 0)
    t.run(10)
    want(len(log) >= 2 and all(d > 0 for _, d in log),
         "blue: Buer's wheels did not hurt the missile-only Mimic tank: %r", r)
    return r


def galamoth(t, out, want):
    r = {}
    walk_to(t, 8)
    face(t, "LEFT")
    t.write(GALAMOTH, 8, 1)
    t.write(SOMA_HP, 16, 200)
    t.write(INV, 8, 0)
    x, y = pos(t)
    en0, suit0, hurts0 = t.read(EN, 16), t.read(SUIT, 8), t.read(HURTS, 8)
    # flee: one spawned 50 px to his left at chest height
    slot = spawn(t, BLUE_X, y - 80, x - 200)
    want(slot is not None, "galamoth: no free sprite slot")
    if slot is None:
        return r
    a = SPRITES + 0x38 * slot
    dist = []
    for f in range(90):
        t.run(1)
        sx, sy = t.read(a + 4, 16), t.read(a + 2, 16)
        if t.read(a, 16) & 1:
            dist.append(abs(sx - x) + abs(sy - (y - 80)))
    r["flee"] = {"first": dist[:3], "last": dist[-3:], "hp": t.read(SOMA_HP, 16), "hurts": t.read(HURTS, 8) - hurts0}
    t.write(a, 16, 0)
    t.run(5)
    # absorb: one held on his chest until it sticks
    slot = spawn(t, BLUE_X, y - 80, x)
    a = SPRITES + 0x38 * slot
    stuck = None
    for f in range(60):
        t.write(a + 4, 16, x)
        t.write(a + 2, 16, y - 80)
        t.run(1)
        if t.read(a + 0x24, 8) == 0x1A:
            stuck = f
            break
    en_seen, suit_seen = set(), set()
    for f in range(60):
        t.run(1)
        en_seen.add(t.read(EN, 16))
        suit_seen.add(t.read(SUIT, 8))
    r["absorb"] = {"stuck_at": stuck, "hp": t.read(SOMA_HP, 16), "hurts": t.read(HURTS, 8) - hurts0,
                   "knock": t.read(KNOCK, 8), "energy_seen": sorted(en_seen), "suit_seen": sorted(suit_seen),
                   "x_on": t.read(a, 16) & 1}
    t.write(a, 16, 0)
    t.write(GALAMOTH, 8, 0)
    t.write(SOMA_HP, 16, 300)
    t.run(10)
    fl, ab = r["flee"], r["absorb"]
    want(dist and fl["last"][-1] > fl["first"][0] and fl["hp"] == 200 and fl["hurts"] == 0,
         "galamoth: the blue X did not turn away from him: %r", fl)
    want(stuck is not None and ab["hp"] == 230 and ab["hurts"] == 0 and ab["knock"] == 0,
         "galamoth: absorbing a blue X did not give him 30 HP without a hurt: %r", ab)
    want(ab["energy_seen"] == [en0] and ab["suit_seen"] == [suit0],
         "galamoth: Samus's energy or suit byte changed: %r (before %d, %d)", ab, en0, suit0)
    return r


def session(img, out, want):
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=110)
    P, r = [], {}
    p = AP.Play(t, P)
    try:
        SW.to_station(t, p, P)
        SW.warp(t, 0, door_to(0, 8))
        t.run(30)
        walk_to(t, 8)
        r["room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
        want(r["room"] == "0/8", "not in Main Deck room 8: %r", r["room"])
        for name, step in (("alarm", alarm), ("blue", blue), ("galamoth", galamoth)):
            r[name] = step(t, out, want)
        t.shot(os.path.join(out, "end.png"))
    finally:
        t.close()
    return r


def soma_fixes_1119e(check="soma-fixes-1119e", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_FIXES_MUTATE", "")
    img, info = build_image(check, mut, MUT_DEFINES, base)
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["F"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-fixes-1119e": soma_fixes_1119e}
