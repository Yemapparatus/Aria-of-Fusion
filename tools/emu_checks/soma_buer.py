"""Buer's soul on the station (docs/design/m8-soma-mode.md 24): src/soma/combat.c guard_step, a gate soul (the lead:
"Looks like Bat won't work, how about Buer instead?" for the bomb blocks).

soma-buer            vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session:
  New with SOMA; his record written from Aria's own player block with Buer (blue soul 4) owned and equipped and MP 80;
  a hand-over to Sector 1's west tube room (as soma-exp), a step right. Two bomb blocks (clip value 0x55, Fusion's
  BOMB_BLOCK_NEVER_REFORM) are put in the room's clipdata in RAM: in the floor beside the cell he stands on (the
  wheels' 20 px box reaches it at the bottom of their circle), and at chest height 28 px ahead of him. R, 150 frames, R, 30 frames. Compared with Aria (SkillBuerUse, read, and
  tools/spikes/soma-mode/buer.py, measured): the radius grows 1 px a frame to 28 (10 after 10 frames, 28 from 28);
  the centre settles 20 px above his feet; the wheels stay 56 px apart, opposite on a radius of 28 (within 1); they turn 0x200 a frame (0x1400
  in 10 frames, rising while he faces right); his MP falls by 1 every 12 frames (Aria's ordinary 1 every 64 coming
  back beside it: 80 to between 69 and 71 in 144 frames, as Aria measured); both bomb blocks are broken (their clip
  value 0); R again: gone within 15 frames, MP no longer falling.
soma-buer-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutation (SOMA_BUER_MUTATE=noblocks, SC_MUT_BUER_NO_BLOCKS: the wheels break nothing) must make the check fail.
"""
import json
import math
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, F_X, F_Y

import savelayout  # noqa: E402,F401

TUBE_ROOM = 0x0001
BUER = 4
GUARD = 0x030061C4                # combat.c struct Guard: +0 on, +2 radius, +4 angle, +6 centre (1/256 px), +0xC wheels
SOMA_MP = 0x03006032
CLIP = (0x0300009C, 0x030000A0)   # gBackgroundsData.pClipDecomp, .clipdataWidth
BOMB_BLOCK = 0x55


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


def s32(b, o):
    return int.from_bytes(b[o:o + 4], "little", signed=True)


def session(img, out, want):
    p = Play(img, out, "tmp-b")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0E] = BUER
        block[0xF8 + BUER // 2] |= 1 << (4 * (BUER & 1))
        want(p.put_record(bytes(block), 100, 80) is not None, "the probe could not write his record")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in the tube room (%r)", aid)
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(20)
        x, y = t.read(F_X, 16), t.read(F_Y, 16)
        cells = [(x // 64 + 1, (y + 4) // 64), ((x // 4 + 28) // 16, (y // 4 - 20) // 16)]
        before = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        r["him"], r["cells"], r["cells_before"] = (x / 4, y / 4), cells, before
        want(before[0] != 0 and before[1] == 0, "not floor under him and air beside him: %r", before)
        for cx, cy in cells:
            t.write(clip_addr(t, cx, cy), 16, BOMB_BLOCK)
        r["cells_poked"] = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        mp0 = t.read(SOMA_MP, 16)
        t.keys("R")
        rows = []
        for f in range(180):
            if f in (3, 153):
                t.keys("none")
            if f == 150:
                t.keys("R")
            t.run(1)
            g = bytes(t.mem(GUARD, 0x1C))
            hx, hy = t.read(F_X, 16) / 4, t.read(F_Y, 16) / 4
            rows.append({"f": f, "on": g[0], "rad": g[2], "ang": g[4] | g[5] << 8,
                         "cy": int.from_bytes(g[6:8], "little", signed=True) / 256, "mp": t.read(SOMA_MP, 16),
                         "w": [(s32(g, 0xC + 4 * k) / 4 - hx, s32(g, 0x14 + 4 * k) / 4 - hy) for k in range(2)]})
            if f == 64:                     # the wheels level with the centre, in the open (lower down the
                t.shot(os.path.join(out, "B-wheels.png"))   # tube room's floor and pipes are drawn over them)
        after = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        r["cells_after"] = after
        r["rad"] = [rows[i]["rad"] for i in (0, 9, 27, 60)]
        r["centre"] = rows[40]["cy"]
        r["wheel_dist"] = [round(math.hypot(rows[i]["w"][0][0] - rows[i]["w"][1][0],
                                            rows[i]["w"][0][1] - rows[i]["w"][1][1]) / 2, 2) for i in (40, 80, 120)]
        r["turn_10"] = (rows[50]["ang"] - rows[40]["ang"]) & 0xFFFF
        r["mp"] = [mp0, rows[143]["mp"], rows[149]["mp"], rows[179]["mp"]]
        off = [i for i in range(150, 180) if rows[i]["on"] == 0]
        r["gone_after"] = off[0] - 150 if off else None
        want(r["cells_poked"] == [BOMB_BLOCK] * 2, "the bomb blocks did not take: %r", r["cells_poked"])
        want(r["rad"] == [1, 10, 28, 28] and r["centre"] == -20, "radius or centre not Aria's: %r %r", r["rad"],
             r["centre"])
        want(all(abs(d - 28) <= 1 for d in r["wheel_dist"]), "the wheels are not 28 px from the centre: %r",
             r["wheel_dist"])
        want(r["turn_10"] == 0x1400, "the wheels did not turn 0x200 a frame (facing right): %r", r["turn_10"])
        want(69 <= r["mp"][1] <= 71 and r["mp"][3] >= r["mp"][2], "MP not drained as in Aria: %r", r["mp"])
        want(r["gone_after"] is not None and r["gone_after"] <= 15, "R again did not end it: %r", r["gone_after"])
        want(after == [0, 0], "the bomb blocks were not broken: %r -> %r", r["cells_poked"], after)
    finally:
        t.close()
    return r


def soma_buer(check="soma-buer", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_BUER_MUTATE", "")
    name = "soma-buer" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={"SC_MUT_BUER_NO_BLOCKS": 1} if mut == "noblocks" else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["B"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-buer": soma_buer,
          "soma-buer-mars-demo": lambda: soma_buer("soma-buer-mars-demo", "mars-demo")}
