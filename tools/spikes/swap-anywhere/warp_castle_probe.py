#!/usr/bin/env python3
"""swap-anywhere spike (research only; batch 14, the castle's warp to start). The demo with rule anywhere, New as Soma
(or Samus: swapped in first), Aria's room request to 00-36, START, UP (row 19), RIGHT (WARP), A (the question), A:
where the hero is after the warp, who he is, and pictures of the row and the help lines. Outputs under
build/swap-anywhere/warp-castle/.

    python3 tools/spikes/swap-anywhere/warp_castle_probe.py [soma|samus]
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import swap_menu as M  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
from emu_checks.swap_statue import at  # noqa: E402
import sram_trace as T  # noqa: E402


def main():
    hero = sys.argv[1] if len(sys.argv) > 1 else "soma"
    out = os.path.join(ROOT, "build", "swap-anywhere", "warp-castle", hero)
    os.makedirs(out, exist_ok=True)
    img, info = M.image("anywhere")
    P = []
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    res = {}
    wait_screen(p)
    choose(p, "A", "A", "DOWN")
    launch(p, "aria", "New as Soma", P)
    p.aria_ctl(300)
    p.run(100)
    res["start"] = at(t)
    if hero == "samus":
        M.aria_menu_onto_swap(p)
        M.press_a_swap(p, P, "to samus", "aria")
    ptr = aria_room_request(t, 0, 36, 0x80, 0x80)
    p.until(lambda r: r["a_room"] == ptr, 600)
    p.aria_ctl(1200)
    p.run(60)
    res["before"] = at(t)
    res["menu"] = M.aria_menu_onto_swap(p)
    t.shot(os.path.join(out, "1-swap.png"))
    p.press("RIGHT", 3, 12)
    res["on_warp"] = {"cursor": t.read(M.CURSOR, 8), "cell": "0x%04X" % t.read(M.SWAP_CELL_ARIA, 16)}
    t.shot(os.path.join(out, "2-warp.png"))
    p.press("A", 3, 12)
    res["ask"] = {"cursor": t.read(M.CURSOR, 8)}
    t.shot(os.path.join(out, "3-ask.png"))
    p.keys("A")
    rows = p.run(2)
    p.keys("none")
    more, _ = p.until(lambda r: r["token"] is not None, 200)
    rows += more
    more, _ = p.until(lambda r: r["lit"] and r["engine"] == "aria" and r["a_gs"] == 4, 600)
    rows += more
    res["tokens"] = sorted({r["token"] for r in rows if r["token"] is not None})
    res["trace"] = [[r["frame"], r["engine"], r["lit"], r["token"], r["a_gs"]] for r in rows][:60]
    p.aria_ctl(600)
    p.run(60)
    res["after"] = at(t)
    t.shot(os.path.join(out, "4-after.png"))
    res["problems"] = P
    print(json.dumps(res, default=str))
    t.close()


if __name__ == "__main__":
    main()
