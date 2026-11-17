"""Giant Ghost's soul on the station (docs/design/m8-soma-mode.md 26): src/soma/combat.c ghost_body, a gate soul (the
lead: "Screw Attack blocks: Giant Ghost Soul"; decision 4: his body breaks them while the ghost is out).

soma-ghost           vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session:
  New with SOMA; his record written from Aria's own player block with Giant Ghost (blue soul 6) owned and equipped
  and MP 80; a hand-over to Sector 1's west tube room (as soma-exp), a step right. Two Screw Attack blocks (clip value
  0x59, Fusion's SCREW_ATTACK_NO_REFORM) are put in the room's clipdata in RAM, the cell column right of his, at his
  body's two heights. R, then RIGHT held 40 frames: both blocks are broken and he walks through (his x past the
  column's left edge, 16 px on); his MP falls by 1 every 12 frames as Aria's blue souls' upkeep does (80 to between 69
  and 72 at frame 143: Aria 70 to 71 there, tools/spikes/soma-mode/ghost.py, and the unit's own return of 1 MP
  every 64 frames may move it by one); R again: off.
soma-ghost-mars-demo The same on the MARS demo base (skipped without the MARS patch).

Mutation (SOMA_GHOST_MUTATE=noblocks, SC_MUT_GHOST_NO_BLOCKS: his body breaks nothing) must make the check fail: the
blocks stay and stop him.
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, F_X, F_Y

TUBE_ROOM = 0x0001
GHOST = 6
GUARD = 0x030061C4                # combat.c struct Guard: +0 on
SOMA_MP = 0x03006032
CLIP = (0x0300009C, 0x030000A0)   # gBackgroundsData.pClipDecomp, .clipdataWidth
SCREW_BLOCK = 0x59


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


def session(img, out, want):
    p = Play(img, out, "tmp-g")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0E] = GHOST
        block[0xF8 + GHOST // 2] |= 1 << (4 * (GHOST & 1))
        want(p.put_record(bytes(block), 100, 80) is not None, "the probe could not write his record")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in the tube room (%r)", aid)
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(20)
        x, y = t.read(F_X, 16) // 4, t.read(F_Y, 16) // 4
        col = x // 16 + 1
        cells = [(col, (y - 4) // 16), (col, (y - 20) // 16)]
        r["him"], r["cells"] = (x, y), cells
        r["cells_before"] = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        want(r["cells_before"] == [0, 0], "the cells right of him are not air: %r", r["cells_before"])
        for cx, cy in cells:
            t.write(clip_addr(t, cx, cy), 16, SCREW_BLOCK)
        r["cells_poked"] = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        mp0 = t.read(SOMA_MP, 16)
        t.keys("R")
        t.run(3)
        t.keys("none")
        t.run(10)
        r["on"] = t.read(GUARD, 8)
        t.keys("RIGHT")
        t.run(40)
        t.keys("none")
        t.run(90)
        r["x_after"] = t.read(F_X, 16) / 4
        r["cells_after"] = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        r["mp"] = [mp0, t.read(SOMA_MP, 16)]
        t.shot(os.path.join(out, "G-through.png"))
        t.keys("R")
        t.run(3)
        t.keys("none")
        t.run(5)
        r["on_after_R"] = t.read(GUARD, 8)
        want(r["cells_poked"] == [SCREW_BLOCK] * 2 and r["on"] == 1, "not set up (blocks %r, on %r)",
             r["cells_poked"], r["on"])
        want(r["cells_after"] == [0, 0] and r["x_after"] > col * 16 + 16, "his body did not break the Screw Attack "
             "blocks and walk through: %r -> %r, x %r", r["cells_poked"], r["cells_after"], r["x_after"])
        # Aria: 71 to 70 around frame 143 (ghost.py); the return of 1 MP every 64 frames runs on the unit's own
        # frame counter, so its phase against the press can move the figure by one
        want(69 <= r["mp"][1] <= 72, "MP not drained as Aria's blue souls do: %r", r["mp"])
        want(r["on_after_R"] == 0, "R again did not end it: %r", r["on_after_R"])
    finally:
        t.close()
    return r


def soma_ghost(check="soma-ghost", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_GHOST_MUTATE", "")
    name = "soma-ghost" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={"SC_MUT_GHOST_NO_BLOCKS": 1} if mut == "noblocks" else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["G"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-ghost": soma_ghost,
          "soma-ghost-mars-demo": lambda: soma_ghost("soma-ghost-mars-demo", "mars-demo")}
