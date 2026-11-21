#!/usr/bin/env python3
"""soma-elements spike (research only; the lead, 2026-11-21: "Giant Ghost also isn't reliably breaking blocks on
contact"; docs/design/m11-soma-elements.md 18): whether his body breaks Screw Attack blocks (clip value 0x59, Fusion's
SCREW_ATTACK_NO_REFORM) while the Giant Ghost is out, from every approach.

The soma-ghost check's setup (the soma-life image; Giant Ghost owned and equipped; Sector 1's west tube room). He is put
back at the same place before each case (his place written, the cells cleared), the ghost switched on with R, then:
  wall-d-p   a wall of two blocks (his body's two heights) d cells right of his; his start moved p x 6 sub-pixels
             left (one frame's walk: the same phase of his walk each time; the soma-swingscale check's ghostwall step
             takes six starts a sub-pixel apart); RIGHT held 90 frames.
  head-d-p   one block at his head's height only, the same way.
  ceiling    one block right over his head: A (a jump).
Per case: broken or not, the frame, his x when he stopped. DEFINES=NAME[,NAME] builds the image with those defines (for
example SOMA_MUT_GHOST_SHORT, the side points of before); the script only measures.

Writes build/soma-elements/ghost-blocks/ghost_blocks.json and prints a table.

    python3 tools/spikes/soma-elements/ghost_blocks.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

from emu_checks import _common as C  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
from emu_checks.soma_life import Play, F_X, F_Y  # noqa: E402
from emu_checks.soma_ghost import TUBE_ROOM, GHOST, GUARD, clip_addr, SCREW_BLOCK  # noqa: E402

SOMA_S, SOMA_HP, SOMA_MP = 0x03006000, 0x03006030, 0x03006032


def put(t, x, y):
    """him at (x, y) Fusion sub-pixels, at rest"""
    t.write(F_X, 16, x)
    t.write(F_Y, 16, y)
    t.write(SOMA_S + 4, 32, x << 8)
    t.write(SOMA_S + 8, 32, y << 8)
    t.write(SOMA_S + 0x10, 32, 0)
    t.write(SOMA_S + 0x14, 32, 0)


def main():
    tag = os.environ.get("TAG", "ghost-blocks")
    out = os.path.join(TOOLS, "..", "build", "soma-elements", tag)
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-elements"))
    defines = {k: 1 for k in os.environ.get("DEFINES", "").split(",") if k}
    img, _ = C.build_variant("ghost-blocks" + ("-" + "-".join(sorted(defines)) if defines else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, test_hooks="hero-probe",
                             defines=defines or None)
    p = Play(img, out, "tmp-gb")
    t = p.t
    res = {"cases": []}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0E] = GHOST
        block[0xF8 + GHOST // 2] |= 1 << (4 * (GHOST & 1))
        p.put_record(bytes(block), 300, 400)
        p.exit_to(TUBE_ROOM)
        p.fusion_lit()
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(30)
        x0, y0 = t.read(F_X, 16), t.read(F_Y, 16)
        res["home"] = (x0, y0)
        t.keys("R")
        t.run(3)
        t.keys("none")
        t.run(10)
        res["on"] = t.read(GUARD, 8)

        def case(name, cells, start_x, keys, frames=90):
            put(t, start_x, y0)
            for _ in range(4):
                t.write(SOMA_MP, 16, 400)
                t.run(1)
            for cx, cy in cells:
                t.write(clip_addr(t, cx, cy), 16, SCREW_BLOCK)
            hit, xs = None, []
            t.keys(keys)
            for f in range(frames):
                t.write(SOMA_MP, 16, 400)
                t.write(SOMA_HP, 16, 300)
                t.run(1)
                xs.append(t.read(F_X, 16))
                if hit is None and all(t.read(clip_addr(t, cx, cy), 16) != SCREW_BLOCK for cx, cy in cells):
                    hit = f
                if keys == "A" and f == 10:
                    t.keys("none")
            t.keys("none")
            left = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
            for cx, cy in cells:
                t.write(clip_addr(t, cx, cy), 16, 0)
            row = {"case": name, "broken_at": hit, "left": left, "x_stop": max(xs) if xs else None,
                   "edge_px": (max(xs) // 4 + 6) if xs else None, "cell_px": cells[0][0] * 16, "on": t.read(GUARD, 8)}
            res["cases"].append(row)
            print(name, row, flush=True)
            t.run(10)

        hx, hy = x0 // 4, y0 // 4
        for d in (2, 3):
            for p_ in range(4):
                col = hx // 16 + d
                case("wall-%d-%d" % (d, p_), [(col, (hy - 4) // 16), (col, (hy - 20) // 16)], x0 - p_ * 6, "RIGHT")
                case("head-%d-%d" % (d, p_), [(col, (hy - 24) // 16)], x0 - p_ * 6, "RIGHT")
        case("ceiling", [(hx // 16, (hy - 28 - 8) // 16)], x0, "A", 40)
        case("ceiling2", [(hx // 16, (hy - 28 - 24) // 16)], x0, "A", 40)
    finally:
        t.close()
    json.dump(res, open(os.path.join(out, "ghost_blocks.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
