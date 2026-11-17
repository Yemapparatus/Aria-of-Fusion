"""The Giant Bat's soul on the station (docs/design/m8-soma-mode.md 29): src/soma/soma.c bat_frame, combat.c guard_step
(the lead: the Giant Bat at Zazabi's spot, his early flight, because his jump is much shorter than hers).

soma-bat           vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session:
  New with SOMA; his record written from Aria's own player block with the Giant Bat (blue soul 2) owned and equipped
  and MP 80; a hand-over to Sector 1's west tube room (as soma-ghost), a step right. A wall one block thick is put in
  the room's clipdata in RAM three columns right of him (clip value 0x10, SOLID), from the tube's ceiling down to the
  row over the floor, which stays open: a gap one block high at floor level. Walking RIGHT he stops at the wall. R: the bat
  (struct Bat phase 2 after Aria's 10 changing frames). UP: 2 px a frame up, x unchanged; let go: slows by 0.25 px a
  frame to rest (2, then 1.75 + ... + 0.25 = 9 px after the last driven frame, as Aria); DOWN back to the floor.
  UP+RIGHT: 2 px a frame on each axis (Aria: each axis on its own, a diagonal not shortened), to the tube's ceiling, which
  stops the bat with its feet row 15 px under it (Aria's body, 16 px high). RIGHT: 2 px a frame across, through
  the gap and out the other side. MP: 1 every 2 frames (Aria's upkeep, measured: 80 to 60 in 40 frames). R again: 5
  still frames, then himself, standing on the floor beyond the wall. Then R with MP 6: at 0 MP he changes back by
  himself and lands.
soma-bat-mars-demo The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_BAT_MUTATE) must make the check fail:
  tall  SOMA_MUT_BAT_TALL: the bat's sides as high as his standing body: the gap stops it.
  stop  SOMA_MUT_BAT_STOP: letting go stops the bat at once: it does not slow to rest as Aria's.
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play

TUBE_ROOM = 0x0001
GIANT_BAT = 2
GUARD = 0x030061C4                # combat.c struct Guard: +0 on, +1 blue
BAT = 0x03006380                  # soma.c struct Bat: +0 phase, +3 starts, +4 ends, +5 fit, +8 blocked
SOMA_S = 0x03006000               # soma.c struct SomaState: +2 grounded, +4 x, +8 y (sub-pixels << 8), +23 move
SOMA_MP = 0x03006032
CLIP = (0x0300009C, 0x030000A0)   # gBackgroundsData.pClipDecomp, .clipdataWidth
SOLID = 0x10                      # mf CLIPDATA_SOLID


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


def pos(t):
    """His x and feet y in pixels (soma.c S.x, S.y: Fusion sub-pixels << 8)."""
    def s32(a):
        v = t.read(a, 32)
        return v - (1 << 32) if v & 0x80000000 else v
    return s32(SOMA_S + 4) / 1024.0, s32(SOMA_S + 8) / 1024.0


def run_keys(t, k, n):
    t.keys(k)
    rows = []
    for _ in range(n):
        t.run(1)
        x, y = pos(t)
        rows.append((round(x, 2), round(y, 2), t.read(BAT, 8), t.read(GUARD, 8), t.read(SOMA_MP, 16)))
    t.keys("none")
    return rows


def session(img, out, want):
    p = Play(img, out, "tmp-b")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0E] = GIANT_BAT
        block[0xF8 + GIANT_BAT // 2] |= 1 << (4 * (GIANT_BAT & 1))
        want(p.put_record(bytes(block), 100, 80) is not None, "the probe could not write his record")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in the tube room (%r)", aid)
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(20)
        x0, y0 = pos(t)
        floor = (int(y0 * 4) + 1) // 64
        col = int(x0) // 16 + 3
        wall = []                                  # the rows above the gap up to the tube's ceiling
        for k in range(2, 8):
            if t.read(clip_addr(t, col, floor - k), 16):
                break
            wall.append((col, floor - k))
        r["him"], r["floor_row"], r["wall"] = (x0, y0), floor, wall
        r["cells_before"] = {"wall": [t.read(clip_addr(t, cx, cy), 16) for cx, cy in wall],
                             "gap": t.read(clip_addr(t, col, floor - 1), 16),
                             "floor": t.read(clip_addr(t, col, floor), 16)}
        want(wall and r["cells_before"]["gap"] == 0 and r["cells_before"]["floor"] != 0, "the wall's cells are not air over a floor: %r", r["cells_before"])
        for cx, cy in wall:
            t.write(clip_addr(t, cx, cy), 16, SOLID)
        wall_face = col * 16                       # its left face, px
        # walking, he stops at the wall: the gap is too low for him
        t.keys("RIGHT")
        t.run(60)
        t.keys("none")
        t.run(10)
        r["walked_to"] = pos(t)
        want(r["walked_to"][0] < wall_face, "he walked through the gap on foot: %r", r["walked_to"])
        t.keys("LEFT")
        t.run(12)
        t.keys("none")
        t.run(20)
        xs, ys = pos(t)
        mp0 = t.read(SOMA_MP, 16)
        # R: the bat
        r["R_on"] = run_keys(t, "R", 3) + run_keys(t, "none", 12)
        r["on"] = (t.read(GUARD, 8), t.read(BAT, 8), t.read(BAT + 3, 8))
        want(r["on"][:2] == (1, 2), "R did not make the bat (guard on, phase): %r", r["on"])
        want(all(abs(a[1] - ys) < 0.01 for a in r["R_on"]), "the bat did not hover where he was: %r",
             [a[1] for a in r["R_on"]])
        # UP: 2 px a frame, then let go: slows to rest
        up = run_keys(t, "UP", 3)
        rest = run_keys(t, "none", 12)
        r["up"], r["rest"] = up, rest
        dys = [round(up[i + 1][1] - up[i][1], 2) for i in range(len(up) - 1)]
        want(dys[1:] == [-2.0] * (len(dys) - 1) and all(a[0] == up[0][0] for a in up),
             "UP did not fly 2 px a frame straight up: %r", dys)
        coast = round(up[-1][1] - rest[-1][1], 2)
        want(coast == 9.0, "letting go did not slow to rest as Aria (2 more, then 1.75 ... 0.25): %r px", coast)
        down = run_keys(t, "DOWN", 14)
        r["down_end"] = down[-1]
        want(abs(down[-1][1] - ys) < 0.01, "DOWN did not fly back to the floor: %r (floor at %r)", down[-1], ys)
        # UP+RIGHT: 2 and 2 a frame (Aria: each axis on its own)
        ul = run_keys(t, "UP+RIGHT", 10)
        r["upleft"] = ul
        dxy = [(round(ul[i + 1][0] - ul[i][0], 2), round(ul[i + 1][1] - ul[i][1], 2)) for i in range(7)]
        want(dxy == [(2.0, -2.0)] * 7, "UP+RIGHT did not fly 2 px a frame on each axis: %r", dxy)
        r["ceiling"] = ul[-1][1]
        # the tube's ceiling (a block's top edge) stops the bat with its top 15 px above its feet row
        want(r["ceiling"] % 16 == 15.0, "the ceiling did not stop the bat 15 px under it: feet at %r", r["ceiling"])
        run_keys(t, "DOWN", 14)
        # RIGHT: across, through the gap
        rt = run_keys(t, "RIGHT", 40)
        r["right"] = rt
        dxs = [round(rt[i + 1][0] - rt[i][0], 2) for i in range(1, 15)]
        want(dxs == [2.0] * len(dxs), "RIGHT did not fly 2 px a frame: %r", dxs)
        r["through"] = rt[-1]
        want(rt[-1][0] > wall_face + 16 + 6, "the bat did not pass the gap one block high: x %r (wall %r-%r)",
             rt[-1][0], wall_face, wall_face + 15)
        t.shot(os.path.join(out, "B-through.png"))
        flown = len(r["R_on"]) - 1 + len(up) + len(rest) + len(down) + len(ul) + 14 + len(rt)
        mp1 = t.read(SOMA_MP, 16)
        r["mp"] = [mp0, mp1, flown]
        # 1 MP every 2 frames; the unit's own return of 1 every 64 frames beside it
        want(mp0 - flown // 2 - 1 <= mp1 <= mp0 - flown // 2 + flown // 64 + 2, "MP not drained 1 every 2 frames: %r",
             r["mp"])
        # R again: 5 still frames, then himself
        off = run_keys(t, "R", 3) + run_keys(t, "none", 30)
        r["off"] = off
        ph = [a[2] for a in off]
        want(ph[1:6] == [3] * 5 and ph[6] == 0 and all(a[0] == off[1][0] for a in off[1:6]),
             "R again did not change him back after 5 still frames: %r", ph[:10])
        r["after"] = (pos(t), t.read(SOMA_S + 2, 8), t.read(SOMA_S + 0x23, 8))
        want(r["after"][1] == 1 and r["after"][2] == 0 and abs(r["after"][0][1] - ys) < 0.01,
             "not standing on the floor after: %r", r["after"])
        # 0 MP ends it
        t.write(SOMA_MP, 16, 6)
        run_keys(t, "R", 3)
        t.write(SOMA_MP, 16, 6)
        up2 = run_keys(t, "UP", 8) + run_keys(t, "none", 40)
        r["mp0"] = [(a[1], a[2], a[4]) for a in up2]
        want(any(a[2] == 3 and a[4] == 0 for a in up2) and up2[-1][2] == 0
             and abs(up2[-1][1] - ys) < 0.01 and t.read(GUARD, 8) == 0,
             "0 MP did not end the flight and let him land: %r", r["mp0"][::4])
        r["bat"] = t.mem(BAT, 10).hex()
    finally:
        t.close()
    return r


def soma_bat(check="soma-bat", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_BAT_MUTATE", "")
    name = "soma-bat" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    defines = {"tall": {"SOMA_MUT_BAT_TALL": 1}, "stop": {"SOMA_MUT_BAT_STOP": 1}}.get(mut)
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defines, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["B"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-bat": soma_bat,
          "soma-bat-mars-demo": lambda: soma_bat("soma-bat-mars-demo", "mars-demo")}
