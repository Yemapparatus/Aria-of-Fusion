#!/usr/bin/env python3
"""swap-anywhere spike (research only; batch 14): the station's warp to start after a station save. The MARS demo
with rule anywhere: New as Samus, her walk to 1/1's pad and a save, then L's Warp: her pose, animation frame and
counter (gSamusData +0x01, +0x22, +0x21) and the loading animation's state (gSamusAnimationInfo) every 5 frames for
300 frames in play, then LEFT held. Outputs under build/swap-anywhere/warp-saved/.

    python3 tools/spikes/swap-anywhere/warp_saved_probe.py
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

SD = 0x03001244                        # gSamusData (pose at +1)


def main():
    out = os.path.join(ROOT, "build", "swap-anywhere", "warp-saved")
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
    res["save"] = W.to_station_save(p, 0, P, "save")
    W.after_station_save(p)
    p.fusion_playing(300)
    res["saved_pose"] = t.read(SD + 1, 8)
    M.open_l(p)
    p.press("LEFT", 3, 8)
    p.press("LEFT", 3, 8)
    p.keys("A")
    res["go"] = M.warp_go(p, P, "warp", "fusion", int(info["defines"]["AOF_LOCAL_WARP"], 0))
    log = []
    for i in range(60):
        p.run(5)
        log.append([t.read(SD + 1, 8), t.read(SD + 0x21, 8), t.read(SD + 0x22, 8), t.read(W.F_X, 16),
                    t.read(W.F_Y, 16)])
    t.shot(os.path.join(out, "1-after.png"))
    p.keys("LEFT")
    p.run(40)
    p.keys("none")
    res["walk"] = M.f_where(t)
    prev = None
    res["log"] = []
    for i, v in enumerate(log):
        if v != prev:
            res["log"].append([i * 5] + v)
        prev = v
    res["problems"] = P
    print(json.dumps(res, default=str))
    t.close()


if __name__ == "__main__":
    main()
