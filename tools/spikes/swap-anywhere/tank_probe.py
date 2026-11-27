#!/usr/bin/env python3
"""swap-anywhere spike (research only; batch 14, the warps' checks: an item taken after a save). The MARS demo with
rule anywhere, New as Samus: room 1/5 through its door, the shot block (19, 10) broken, the ball rolled right along
the passage toward MARS's minor location (27, 10), an Energy Tank in the demo seed: her x, the area's collected-tank
count (IWRAM 0x0300003C) and her maximum energy every 10 frames, then A presses for any message. Outputs under
build/swap-anywhere/tank/.

    python3 tools/spikes/swap-anywhere/tank_probe.py
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import swap_menu as M  # noqa: E402
from emu_checks.adventure_play import MARS_DEMO_BASE, Session, choose, launch, wait_screen  # noqa: E402
import sram_trace as T  # noqa: E402

TANKS1, EQ = 0x0300003C, 0x03001310


def main():
    out = os.path.join(ROOT, "build", "swap-anywhere", "tank")
    os.makedirs(out, exist_ok=True)
    img, info = M.image("anywhere", MARS_DEMO_BASE, soma_on_station=True)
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
    res["tank_found"] = M.s1_tank(p, P, "probe")
    t.shot(os.path.join(out, "1-tank.png"))
    res["problems"] = P
    print(json.dumps(res, default=str))
    t.close()


if __name__ == "__main__":
    main()
