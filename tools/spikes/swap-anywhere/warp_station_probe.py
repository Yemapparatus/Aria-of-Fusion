#!/usr/bin/env python3
"""swap-anywhere spike (research only; batch 14, Soma's warp to start on the station). The MARS demo with rule
anywhere and his New on the station: Sector 1's room 1/5 loaded through its door, a walk, his menu, UP (the fifth
row), RIGHT (WARP), A (the question), A: where he is after the warp (MARS's StartingLocation?), who he is, every frame
of the first 60 in play, and pictures. Outputs under build/swap-anywhere/warp-station/.

    python3 tools/spikes/swap-anywhere/warp_station_probe.py
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import fusion_save as FS  # noqa: E402
from emu_checks import goal_station as G  # noqa: E402
from emu_checks import swap_menu as M  # noqa: E402
from emu_checks.adventure_play import MARS_DEMO_BASE, Session, choose, launch, wait_screen  # noqa: E402
import sram_trace as T  # noqa: E402


def main():
    out = os.path.join(ROOT, "build", "swap-anywhere", "warp-station")
    os.makedirs(out, exist_ok=True)
    img, info = M.image("anywhere", MARS_DEMO_BASE, soma_on_station=True)
    P = []
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    res = {}
    wait_screen(p)
    choose(p, "A", "A", "DOWN")
    launch(p, "fusion", "New as Soma", P)
    W.ride_in(p, P, "ride")
    p.run(30)
    res["room"] = M.warp(p, M.S1_BLOCK_ROOM[0], M.M_door(t))
    p.fusion_playing(300)
    p.run(30)
    p.keys("RIGHT")
    p.run(30)
    p.keys("none")
    p.run(30)
    res["before"] = M.f_where(t)
    res["start"] = M.mars_start(t)
    res["menu"] = M.soma_menu_onto_swap(p)
    t.shot(os.path.join(out, "1-swap.png"))
    p.press("RIGHT", 3, 12)
    t.shot(os.path.join(out, "2-warp.png"))
    p.press("A", 3, 12)
    t.shot(os.path.join(out, "3-ask.png"))
    p.keys("A")
    rows = p.run(2)
    p.keys("none")
    more, _ = p.until(lambda r: r["token"] is not None, 300)
    rows += more
    more, _ = p.until(lambda r: r["lit"] and r["engine"] == "fusion" and r["f_mode"] == 1
                      and t.read(G.F_SUB, 16) == G.SUB_PLAYING, 600)
    rows += more
    res["tokens"] = sorted({r["token"] for r in rows if r["token"] is not None})
    prev = None
    trace = []
    for r in rows:
        k = (r["engine"], "0x%08X" % r["f_exit"], "0x%08X" % r["tok"], r["f_mode"], r["f_sub"], r["lit"])
        if k != prev:
            trace.append([r["frame"]] + list(k))
        prev = k
    res["trace"] = trace[:40]
    after = []
    for _ in range(60):
        p.run(1)
        after.append([t.read(FS.AREA, 8), t.read(FS.ROOM, 8), t.read(W.F_X, 16), t.read(W.F_Y, 16)])
    res["in_play"], res["after_60"] = after[0], after[-1]
    res["still"] = all(v == after[0] for v in after)
    res["after"] = M.f_where(t)
    t.shot(os.path.join(out, "4-after.png"))
    p.run(120)
    t.shot(os.path.join(out, "5-later.png"))
    res["problems"] = P
    print(json.dumps(res, default=str))
    t.close()


if __name__ == "__main__":
    main()
