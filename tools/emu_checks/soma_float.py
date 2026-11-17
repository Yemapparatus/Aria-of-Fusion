"""Flying Armor's soul on the station (docs/design/m8-soma-mode.md 31): src/soma/soma.c (the float), combat.c
guard_step (the upkeep), a gate soul of section 3.1 (Flying Armor at the Sector 3 data room's spot: gaps).

soma-float           vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session:
  New with SOMA; his record written from Aria's own player block with Flying Armor (blue soul 1) owned and equipped
  and MP 80; a hand-over to the Main Deck's docking hall (arrival 0x0002, as soma-ladder), placed on its floor. Two
  jumps, each A held 14 frames then nothing for 14 (falling, his fall's second acceleration at its top), the second
  with R held from then on to the landing:
  - the plain one falls 0.1016 + 0.0625 px a frame faster each frame (Aria's ordinary fall);
  - with R: the soul is on from the press frame; that frame falls as ever, and from the next his speed grows by
    1/128 px a frame only (0.15625 taken off before the gravity: cvaos sub_0801938C, read; Aria measured, hold_soul.py:
    +0.0078 a frame once that acceleration is at its top); he lands at least 8 frames later than without it (16 and 28 frames from the press); MP falls
    by 1 every 12 frames held (Aria's).
soma-float-mars-demo The same on the MARS demo base (skipped without the MARS patch).

Mutation (SOMA_FLOAT_MUTATE=none, SOMA_MUT_FLOAT_NONE: no float) must make the check fail.
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, F_X, F_Y

HALL = 0x0002
FLYING_ARMOR = 1
GUARD = 0x030061C4                # combat.c struct Guard: +0 on, +1 blue
SOMA_S = 0x03006000               # soma.c struct SomaState: +2 grounded, +8 y, +0x10 vy (sub-pixels << 8)
SOMA_MP = 0x03006032
FLOOR_Y = 11 * 64 - 1
# Aria's fall speed changes (1/1024 px a frame) once his fall's second acceleration is at its top (0.0625): the
# ordinary fall adds 0.1016 + 0.0625 a frame (168), the float 0.15625 less (8: 1/128 px). Measured in the castle
# (hold_soul.py, SOUL="Flying Armor", "jump:A:14,fall:none:6,float:R:50": from float 3 on +0.0078 a frame; "w" after
# R let go +0.164); the transition frames there depend on the acceleration's phase and are not compared.
PLAIN_D, FLOAT_D = 168, 8


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def session(img, out, want):
    p = Play(img, out, "tmp-f")
    t = p.t
    r = {}

    def jump(float_keys):
        t.write(F_X, 16, 200 * 4)
        t.write(F_Y, 16, FLOOR_Y)
        t.run(10)
        t.keys("LEFT")
        t.run(1)
        t.keys("none")
        t.run(30)
        pre = []
        for k, n in (("A", 14), ("none", 14)):
            t.keys(k)
            for _ in range(n):
                t.run(1)
                pre.append(round(s32(t.read(SOMA_S + 0x10, 32)) / 1024.0, 3))
        r.setdefault("pre", []).append(pre)
        mp0 = t.read(SOMA_MP, 16)
        t.keys(float_keys)
        rows = []
        for _ in range(120):
            t.run(1)
            rows.append((s32(t.read(SOMA_S + 0x10, 32)), t.read(SOMA_S + 2, 8),
                         t.read(GUARD, 8), t.read(SOMA_MP, 16)))
            if rows[-1][1]:
                break
        t.keys("none")
        t.run(10)
        return rows, mp0

    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0E] = FLYING_ARMOR
        block[0xF8 + FLYING_ARMOR // 2] |= 1 << (4 * (FLYING_ARMOR & 1))
        want(p.put_record(bytes(block), 100, 80) is not None, "the probe could not write his record")
        aid = p.exit_to(HALL)
        want(aid == HALL and p.fusion_lit(), "no arrival in the docking hall (%r)", aid)
        plain, _ = jump("none")
        fl, mp0 = jump("R")
        t.shot(os.path.join(out, "F-landed.png"))
        r["plain"], r["float"], r["mp0"] = plain, fl, mp0
        r["plain_land"], r["float_land"] = len(plain), len(fl)
        vys = [r["pre"][1][-1] * 1024] + [row[0] for row in fl[:-1]]
        r["float_d"] = [round(b - a) for a, b in zip(vys, vys[1:])]
        r["plain_d"] = [round(b[0] - a[0]) for a, b in zip(plain, plain[1:-1])]
        want(fl[0][2] == 1, "the soul is not on on the press frame: %r", fl[0])
        want(r["plain_d"][:10] == [PLAIN_D] * 10, "the plain fall is not at its top acceleration: %r", r["plain_d"])
        want(r["float_d"][0] == PLAIN_D and set(r["float_d"][1:]) == {FLOAT_D},
             "his fall with Flying Armor is not Aria's (+%d on the press frame, then +%d a frame): %r", PLAIN_D,
             FLOAT_D, r["float_d"])
        want(r["float_land"] >= r["plain_land"] + 8, "the float did not lengthen the fall: landed %r frames after "
             "the press, %r without it", r["float_land"], r["plain_land"])
        mps = [row[3] for row in fl]
        drops = [i for i in range(1, len(mps)) if mps[i] < mps[i - 1]]
        r["mp_drops"] = drops
        want(drops[:2] == [11, 23], "MP not drained as Aria's (1 every 12 frames held): %r", drops)
    finally:
        t.close()
    return r


def soma_float(check="soma-float", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_FLOAT_MUTATE", "")
    name = "soma-float" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={"SOMA_MUT_FLOAT_NONE": 1} if mut == "none" else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["F"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-float": soma_float,
          "soma-float-mars-demo": lambda: soma_float("soma-float-mars-demo", "mars-demo")}
