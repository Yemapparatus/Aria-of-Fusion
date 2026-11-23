#!/usr/bin/env python3
"""swap-anywhere spike (research only; docs/design/m15-swap-anywhere.md 4): Soma's menu on the station, SWAP. An image
whose Soma starts where Samus does (the demo's Sector 1 elevator), the swap rule given (default anywhere): New as
Soma, his ride in, START, UP (SWAP), A; who stands where after. Outputs under build/swap-anywhere/station-soma/.

    python3 tools/spikes/swap-anywhere/station_soma_try.py [rule] [mars]
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import fusion_save as FS  # noqa: E402
from emu_checks.adventure_play import MARS_DEMO_BASE, Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.heroes_play import SOMA_SWITCH  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "swap-anywhere", "station-soma")


def who(t):
    return {"room": [t.read(FS.AREA, 8), t.read(FS.ROOM, 8)], "x": t.read(W.F_X, 16), "y": t.read(W.F_Y, 16),
            "pose": t.read(W.F_POSE, 8), "soma": bool(t.read(SOMA_SWITCH, 8)), "dir": t.read(0x03001256, 16),
            "main": t.read(0x03000BDE, 16), "sub": t.read(0x03000BE0, 16), "page": t.read(0x03006787, 8),
            "cur": t.read(0x0300678F, 8)}


def main():
    rule = sys.argv[1] if len(sys.argv) > 1 else "anywhere"
    base = MARS_DEMO_BASE if "mars" in sys.argv[2:] else None
    os.makedirs(OUT, exist_ok=True)
    opts = dict(C.base_opts(base)) if base else {}
    opts.update(W.starts())
    opts["start_arrival_soma"] = opts["start_arrival_samus"]
    img, info = C.build_variant("swapany-station-soma-" + rule + C.base_suffix(base), units="all", front_end=True,
                                hero_screen=True, hero_units=True, links=W.LINKS, swap_rule=rule, **opts)
    P = []
    s = Session(OUT, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    wait_screen(p)
    choose(p, "A", "A", "DOWN")
    launch(p, "fusion", "New as Soma", P)
    res = {"ride": W.ride_in(p, P, "A")}
    p.run(60)
    p.press("LEFT", 2, 30)
    res["before"] = who(t)
    t.shot(os.path.join(OUT, "0-play.png"))
    p.press("START", 3, 60)
    res["menu"] = who(t)
    p.press("UP", 3, 12)
    res["on_swap"] = who(t)
    t.shot(os.path.join(OUT, "1-on-swap.png"))
    p.press("A", 3, 0)
    for i in range(200):
        p.run(1)
        if not t.read(SOMA_SWITCH, 8) and t.read(0x03000BDE, 16) == 1 and t.read(0x03000BE0, 16) == 2:
            break
    p.run(60)
    res["after"] = who(t)
    t.shot(os.path.join(OUT, "2-after.png"))
    p.press("RIGHT", 2, 30)
    res["moved"] = who(t)
    p.press("START", 3, 90)
    t.shot(os.path.join(OUT, "3-samus-pause.png"))
    p.press("B", 3, 60)
    res["problems"] = P
    print(json.dumps(res, indent=1))
    t.close()


if __name__ == "__main__":
    main()
