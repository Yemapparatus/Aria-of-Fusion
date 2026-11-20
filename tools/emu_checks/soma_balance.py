"""His attack and defence from what he wears, and what the souls do to enemies (docs/design/m8-soma-mode.md 47, 48):
combat.c sc_bal, attack_box, blue_touch, Mandragora's scream; life.c's damage in with his own DEF.

soma-balance             vanilla base. Image: front end with the hero question, the hero units and the test unit
                         hero-probe (as soma-exp). One tracer session, blank chip, under a minute:
  A (Aria)   New with SOMA. In the castle his player block gets STR 20, CON 30, INT 40, Burtgang (weapon 14: its
             record's +0xA 50 and +0xB 1 are its ATK and DEF bytes, its +0xD CON + 2; m8-soma-engine-r3.md 6; until
             E12 the Baselard, weapon 1, with neither), the
             Cloth Tunic's neighbour armour 2 and the accessory 0x1A, all held; Aria's own pause menu is opened and
             closed, which makes Aria compute his figures (cvaos sub_0804AD9C): its ATK, DEF, STR and INT are read from
             its RAM (+0x131EE, +0x131F0, +0x131F2, +0x131F6). The comparison is with the vanilla game, not our record.
  S (station) That player block becomes his record; a hand-over to Sector 1's tube room (room 49). The unit's figures
             (combat.c struct Bal) are Aria's four.
  W          A Hornoad at his chest (health 200): one swing takes floor(ATK x Aria's kind-3 multiplier / 16, by the
             station's elements (round 5, m11-soma-elements.md: Sector 1 is weak to Sword, Burtgang's Slash x1.25) / 10)
             (the multiplier read from the image), the swing's worth in WeapState +2 is that ATK.
  D          The Hornoad's touch: what it cost him is 2 x its damage - Aria's DEF (life.c's last hit; the damage on
             the area's scale since m8-soma-mode.md 58: soma_damage_rule.py).
  B          Buer (Guard +1 poked to 4), R: the Hornoad beside him at a wheel's height is hurt by the wheels, each hit
             (12 + 1 x INT / 2 + remainder) / 10, the hits at least 25 frames apart, at least three in 200 frames
             (Buer's Flame meets nothing in Sector 1).
  P          Black Panther (Guard +1 poked to 3), RIGHT+R: his dash into a Hornoad in front takes (8 + 1 x INT / 2) / 10,
             its Slash x1.25 in Sector 1 (round 5).
  M          Mandragora (his red soul poked to Aria's 38), UP+B: the Hornoad in front loses, once, exactly 50, Fusion's
             power bomb's (the lead, 2026-11-19; m8-soma-mode.md 59). Before: Aria's red-soul figure with the soul's
             multiplier on the red souls' missile scale (m8-soma-engine-r3.md 4), which the result still records.
soma-balance-mars-demo   The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_BALANCE_MUTATE, each a build define), each must make the check fail:
  const     the constants of before: ATK the weapon's own, DEF 11 (SOMA_MUT_BAL_CONST): S, W and D fail.
  harmless  the souls hurt nothing (SOMA_MUT_SOULS_HARMLESS): B, P and M fail.
  halfword  the weapon's +0xA read as a halfword with +0xB (Burtgang 306), its +0xB not counted as DEF
            (SOMA_MUT_BAL_HALFWORD): S and W fail.
"""
import json
import math
import os
import re

from . import _common as C
from . import soma_visitor as V
from . import soma_damage_rule as R
from .soma_life import Play, SPRITES, SOMA_HP, F_X, F_Y
from .soma_exp import C_spawn, TUBE_ROOM, HORNOAD
from . import soma_elements as E

import layout  # noqa: E402

MUT_DEFINES = {"const": "SOMA_MUT_BAL_CONST", "harmless": "SOMA_MUT_SOULS_HARMLESS",
               "halfword": "SOMA_MUT_BAL_HALFWORD"}
WEAPON = 14                        # Burtgang (m8-soma-engine-r3.md 6)
EW = 0x02000000                    # Aria's gEwramData (the lab's addresses)
BAL = 0x030064D4                   # combat.c struct Bal: +0 atk, +2 def, +4 str, +6 int, +8 blueDealt, +A hits
W_ATK = 0x03006042                 # soma.c WeapState +2
GUARD = 0x030061C4                 # combat.c struct Guard: +0 on, +1 blue soul
C_SOUL = 0x03006205                # combat.c struct Cmb +5: the red soul
SOMA_MP = 0x03006032
LIFE = 0x03006180                  # life.c struct Life: +2 lastRaw, +4 lastCost, +6 hits
KINDS = 0x080E1320                 # vanilla Aria: the attack kinds' multipliers (u16[8])
RED_SOULS = 0x080E1598             # vanilla Aria: red soul records, 16 B (+0xA multiplier)
K = 10                             # numbers.h SOMA_DMG_OUT_K (a Hornoad is not a boss)
AREA = 0x0300002C                  # mf gCurrentArea


def u16(t, a):
    return t.read(a, 16)


def numbers():
    h = open(os.path.join(C.projconfig.ROOT, "src", "soma", "numbers.h")).read()
    return {k: int(v) for k, v in re.findall(r"#define (SOMA_RED_\w+) (\d+)", h)}


def session(img, out, want):
    p = Play(img, out, "tmp-b")
    t = p.t
    rom = open(img, "rb").read()
    delta = layout.load().aria_delta
    rd = lambda a, n=2: int.from_bytes(rom[a + delta - 0x08000000:a + delta - 0x08000000 + n], "little")
    r = {}
    try:
        p.new()
        p.wait_aria()
        pb = V.ARIA_PLAYER
        for i, v in enumerate((20, 30, 40, 9)):
            t.write(pb + 0x26 + 2 * i, 16, v)
        t.write(pb + 0x58 + WEAPON, 8, 1)
        t.write(pb + 0x0C, 8, WEAPON)
        t.write(pb + 0x93 + 2, 8, 1)
        t.write(pb + 0x10, 8, 2)
        t.write(pb + 0xAC + 0x1A - 0x19, 8, 1)
        t.write(pb + 0x11, 8, 0x1A)
        for k, n in (("START", 2), ("none", 90), ("START", 2), ("none", 90), ("B", 2), ("none", 60)):
            t.keys(k)
            t.run(n)
        aria = {"atk": u16(t, EW + 0x131EE), "def": u16(t, EW + 0x131F0), "str": u16(t, EW + 0x131F2),
                "int": u16(t, EW + 0x131F6)}
        r["A_aria"] = aria
        want(aria["atk"] > 20 and aria["def"] > 11, "A: Aria did not take the equipment (%r)", aria)
        wrec = rd(0x08505D3C + WEAPON * 28 + 0xA, 1), rd(0x08505D3C + WEAPON * 28 + 0xB, 1)
        r["A_weapon"] = {"a": wrec[0], "b": wrec[1], "eq_atk": u16(t, EW + 0x131FC), "eq_def": u16(t, EW + 0x131FE)}
        want(u16(t, EW + 0x131FC) == wrec[0], "A: Aria's equipment ATK %d, the weapon's +0xA byte %d",
             u16(t, EW + 0x131FC), wrec[0])
        block = bytearray(t.mem(pb, 0x190))
        want(p.put_record(bytes(block), 300, 120) is not None, "the probe could not write his record")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in the tube room (%r)", aid)
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(10)
        b = t.mem(BAL, 12)
        st = {"atk": b[0] | b[1] << 8, "def": b[2] | b[3] << 8, "str": b[4] | b[5] << 8, "int": b[6] | b[7] << 8}
        r["S_station"] = st
        want(st == aria, "S: his figures on the station %r, Aria's %r", st, aria)

        x, y = t.read(F_X, 16), t.read(F_Y, 16)
        slot = C_spawn(t, HORNOAD, y - 24 * 4, x + 8 * 4)
        want(slot is not None, "no free sprite slot for the Hornoad")
        if slot is None:
            return r
        a = SPRITES + slot * 0x38
        for _ in range(4):
            t.write(a + 0x26, 8, 8)                 # (Fusion's own init sets it up; its touch must not reach him)
            t.run(1)

        def place(dx, dy, hp=None, harmless=True):
            t.write(a + 4, 16, x + dx * 4)
            t.write(a + 2, 16, y - dy * 4)
            if hp is not None:
                t.write(a + 0x14, 16, hp)
            if harmless:
                t.write(a + 0x26, 8, 8)             # ignoreSamusCollisionTimer: its touch does not reach him
            t.write(SOMA_HP, 16, 300)

        def run_with(keys, n, dx, dy, harmless=True, log=None):
            t.keys(keys)
            for i in range(n):
                place(dx, dy, harmless=harmless)
                h0 = u16(t, a + 0x14)
                t.run(1)
                h1 = u16(t, a + 0x14)
                if log is not None and h1 != h0:
                    log.append((i, h0 - h1))
                if i == 4 and keys in ("B", "UP+B", "R"):
                    t.keys("none")
            t.keys("none")

        kind3 = rd(KINDS + 6)
        # W: one swing
        for _ in range(60):
            place(8, 24, 200)
            t.run(1)
        hits = []
        run_with("B", 40, 8, 24, log=hits)
        worth = aria["atk"] * kind3 // 16
        # round 5 (m11-soma-elements.md): the hit then takes the station's elements by Aria's rule (the room's area,
        # the Hornoad's owner id, Burtgang's elements read in Aria's ROM: Sector 1 is weak to Sword, x1.25)
        area = t.read(AREA, 8)
        el = E.Aria()
        hw, hr = E.table(area, HORNOAD)
        wworth = E.rule(min(255, worth), el.weapon_el(WEAPON), hw, hr)[0]
        wworth = E.swung(wworth)            # round 6 (m11-soma-elements.md 13): his weapon's scale (no boss)
        r["W"] = {"hits": hits, "w_atk": t.read(W_ATK, 8), "kind3": kind3, "want": wworth // K, "area": area}
        want(hits == [(hits[0][0], wworth // K)] if hits else False, "W: the swing took %r, the rule %d", hits,
             wworth // K)
        want(t.read(W_ATK, 8) == min(255, worth), "W: the swing's worth %d, Aria's %d", t.read(W_ATK, 8), worth)

        # D: its touch
        h0 = t.mem(LIFE, 8)
        place(0, 0, 200, harmless=False)
        t.write(a + 0x26, 8, 0)
        for i in range(60):
            t.write(a + 4, 16, x)
            t.write(a + 2, 16, y - 4)
            t.run(1)
            if t.read(LIFE + 6, 8) != h0[6]:
                break
        raw, cost = u16(t, LIFE + 2), u16(t, LIFE + 4)
        r["D"] = {"raw": raw, "cost": cost, "want": R.cost_here(t, raw, aria["def"]), "hits": t.read(LIFE + 6, 8) - h0[6]}
        want(r["D"]["hits"] >= 1 and cost == r["D"]["want"], "D: his hit %r", r["D"])
        t.run(70)                                    # his flinch and invincibility
        t.write(SOMA_HP, 16, 300)

        # B: Buer's wheels
        t.write(GUARD + 1, 8, 4)
        t.write(SOMA_MP, 16, 120)
        place(28, 20, 200)
        d0 = t.mem(BAL + 8, 4)
        log = []
        run_with("R", 200, 28, 20, log=log)
        t.keys("R")
        t.run(2)
        t.keys("none")
        t.run(40)
        bw = E.rule(12 + (12 >> 3) * (aria["int"] >> 1), E.BLUE_EL[4], hw, hr)[0]     # Buer: Flame (round 5)
        gaps = [b2[0] - b1[0] for b1, b2 in zip(log, log[1:])]
        r["B"] = {"log": log, "gaps": gaps, "worth": bw, "bal": list(t.mem(BAL + 8, 4)), "before": list(d0)}
        want(len(log) >= 3 and all(g >= 25 for g in gaps) and all(v in (bw // K, bw // K + 1) for _, v in log),
             "B: the wheels' hits %r (worth %d, at least 25 frames apart)", log, bw)
        t.write(GUARD + 1, 8, 0)
        t.run(10)

        # P: the dash
        t.write(GUARD + 1, 8, 3)
        t.write(SOMA_MP, 16, 120)
        x, y = t.read(F_X, 16), t.read(F_Y, 16)
        log = []
        t.keys("RIGHT+R")
        for i in range(40):
            if i == 0:
                place(40, 14, 200)
            else:
                t.write(a + 0x26, 8, 8)
                t.write(SOMA_HP, 16, 300)
            h0 = u16(t, a + 0x14)
            t.run(1)
            if u16(t, a + 0x14) != h0:
                log.append((i, h0 - u16(t, a + 0x14)))
        t.keys("none")
        t.run(20)
        pw = E.rule(8 + (8 >> 3) * (aria["int"] >> 1), E.BLUE_EL[3], hw, hr)[0]       # the dash: Slash (round 5)
        r["P"] = {"log": log, "worth": pw}
        want(log and log[0][1] in (pw // K, pw // K + 1), "P: the dash's hit %r (worth %d)", log, pw)
        t.write(GUARD + 1, 8, 0)
        t.run(10)

        # M: Mandragora
        t.write(C_SOUL, 8, 38)
        t.write(SOMA_MP, 16, 120)
        x, y = t.read(F_X, 16), t.read(F_Y, 16)
        place(40, 20, 400)
        log = []
        run_with("UP+B", 80, 40, 20, log=log)
        m, ms = rd(RED_SOULS + 38 * 16 + 10), rd(RED_SOULS + 1 * 16 + 10)
        mw = aria["str"] * m // 10 + (aria["int"] >> 2) + 6 * m         # Aria's figure, in sixteenths
        n = numbers()
        ref = n["SOMA_RED_AT_STR"] * ms // 10 + (n["SOMA_RED_AT_INT"] >> 2) + 6 * ms
        fig = n["SOMA_RED_MISSILE"] * mw / ref
        r["M"] = {"log": log, "multiplier": m, "aria_x16": mw, "spear_x16": ref, "figure": fig}
        # the lead, 2026-11-19: Mandragora hurts as Fusion's power bomb (50), not by Aria's red-soul figure (m8 59)
        want(len(log) == 1 and log[0][1] == 50, "M: the scream's hits %r (a power bomb's 50 wanted; the red-soul "
             "figure would be %.2f)", log, fig)
        t.shot(os.path.join(out, "B-end.png"))
    finally:
        t.close()
    return r


def soma_balance(check="soma-balance", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_BALANCE_MUTATE", "")
    name = "soma-balance" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                test_hooks="hero-probe", defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None,
                                **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["B"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-balance": soma_balance,
          "soma-balance-mars-demo": lambda: soma_balance("soma-balance-mars-demo", "mars-demo")}
