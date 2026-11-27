#!/usr/bin/env python3
"""swap-anywhere spike (research only; the lead, 2026-11-24: "Make the station swap faster, that whole save room
loading jingle is too long", then "pad swaps skip the jingle"). Soma at Sector 1's save pad (1/1), the prompt's Swap:
the frames from the A press to Samus in play and free (out of the loading-save pose), and the pose the live copy saved.
Outputs under build/swap-anywhere/pad/.

    python3 tools/spikes/swap-anywhere/pad_probe.py
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import swap_menu as M  # noqa: E402
from emu_checks import swap_station as SS  # noqa: E402
from emu_checks.adventure_play import MARS_DEMO_BASE, Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.heroes_play import SOMA_SWITCH  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "swap-anywhere", "pad")


def main():
    os.makedirs(OUT, exist_ok=True)
    img, info = M.image("anywhere", MARS_DEMO_BASE, soma_on_station=True)
    P = []
    s = Session(OUT, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    wait_screen(p)
    choose(p, "A", "A", "DOWN")
    launch(p, "fusion", "New as Soma", P)
    W.ride_in(p, P, "ride")
    res = {"to_pad": W.to_station_save(p, 1, P, "pad")}
    W.after_station_save(p)
    res["remount"] = SS.remount(p, 1)
    SS.to_answer(p, 1)
    f0 = p.frame()
    p.keys("A")
    p.run(2)
    p.keys("none")
    log = []
    for i in range(600):
        p.run(1)
        r = [bool(t.read(SOMA_SWITCH, 8)), t.read(0x03000BDE, 16), t.read(0x03000BE0, 16), t.read(W.F_POSE, 8),
             t.read(W.F_X, 16)]
        log.append(r)
        if not r[0] and r[1] == 1 and r[2] == 2 and r[3] != 0x3D and i > 40:
            break
    res["frames_to_free"] = len(log) + 2
    res["saved_pose"] = t.read(0x02038200 + 0x61, 8)
    res["first_play"] = next((i for i, r in enumerate(log) if r[1] == 1 and r[2] == 2), None)
    res["end"] = log[-1]
    t.shot(os.path.join(OUT, "end.png"))
    res["problems"] = P
    print(json.dumps(res))
    t.close()


if __name__ == "__main__":
    main()
