#!/usr/bin/env python3
"""swap-anywhere spike (research only; batch 14): the warp to start where MARS's StartingLocation is its default,
Main Deck room 0 (the docking bay: the randomizer's images). swap-menu-window's image (MARS, the one item pool, the
station's goal, seed 1's tables, the ship's departure) with the demo's starts and links: New as SAMUS (never saved),
her L dialogue's Warp: where she is, her pose, whether she is drawn and moves, every 20 frames for 300 frames, and
pictures. Outputs under build/swap-anywhere/warp-room0/.

    python3 tools/spikes/swap-anywhere/warp_room0_probe.py
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import goal_station as G  # noqa: E402
from emu_checks import swap_menu as M  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
import sram_trace as T  # noqa: E402


def main():
    out = os.path.join(ROOT, "build", "swap-anywhere", "warp-room0")
    os.makedirs(out, exist_ok=True)
    opts = dict(units="all", front_end=True, hero_screen=True, hero_units=True, fusion_base="mars",
                samus_pickups="seeds/samus-pickups.json", soma_pickups="seeds/soma-pickups.json", one_pool=True,
                ship_depart=True, seed_tables=G.seedspec(), links=W.LINKS)
    opts.update(W.starts())
    img, info = C.build_variant("swap-menu-goal", **opts)
    P = []
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    res = {}
    wait_screen(p)
    choose(p, "A", "A", "UP")
    launch(p, "fusion", "New as Samus", P)
    W.ride_in(p, P, "ride")
    p.run(30)
    res["start"] = M.mars_start(t)
    res["before"] = M.f_where(t)
    res["dialog"] = M.open_l(p)
    p.press("LEFT", 3, 8)
    p.press("LEFT", 3, 8)
    p.keys("A")
    res["go"] = M.warp_go(p, P, "warp", "fusion", int(info["defines"]["AOF_LOCAL_WARP"], 0))
    log = []
    for i in range(15):
        p.run(20)
        log.append([M.f_where(t), t.read(0x03000BE0, 16)])
        if i == 2:
            t.shot(os.path.join(out, "1-after.png"))
    p.keys("LEFT")
    p.run(40)
    p.keys("none")
    res["walk"] = M.f_where(t)
    t.shot(os.path.join(out, "2-walk.png"))
    res["log"] = log
    res["problems"] = P
    print(json.dumps(res, default=str))
    t.close()


if __name__ == "__main__":
    main()
