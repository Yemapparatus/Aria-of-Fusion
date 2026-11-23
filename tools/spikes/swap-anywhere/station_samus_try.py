#!/usr/bin/env python3
"""swap-anywhere spike (research only; docs/design/m15-swap-anywhere.md 4): Samus's pause on the station, L's
dialogue as the three-answer prompt, Swap. The demo image (or MARS's) with the swap rule given (default anywhere):
New as Samus, her ride in, START, L, LEFT (Swap), A; who stands where after. Outputs under
build/swap-anywhere/station-samus[-mars]/.

    python3 tools/spikes/swap-anywhere/station_samus_try.py [rule] [mars]
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks.adventure_play import MARS_DEMO_BASE, Session, choose, launch, wait_screen  # noqa: E402
from station_soma_try import who  # noqa: E402
from emu_checks.heroes_play import SOMA_SWITCH  # noqa: E402
import sram_trace as T  # noqa: E402

NGR = 0x03001484


def main():
    rule = sys.argv[1] if len(sys.argv) > 1 else "anywhere"
    base = MARS_DEMO_BASE if "mars" in sys.argv[2:] else None
    out = os.path.join(ROOT, "build", "swap-anywhere", "station-samus" + ("-mars" if base else ""))
    os.makedirs(out, exist_ok=True)
    opts = dict(C.base_opts(base)) if base else {}
    opts.update(W.starts())
    img, info = C.build_variant("swapany-station-" + rule + C.base_suffix(base), units="all", front_end=True,
                                hero_screen=True, hero_units=True, links=W.LINKS, swap_rule=rule, **opts)
    P = []
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    wait_screen(p)
    choose(p, "A", "A", "UP")
    launch(p, "fusion", "New as Samus", P)
    res = {"ride": W.ride_in(p, P, "A")}
    p.run(30)
    p.press("LEFT", 2, 30)
    res["before"] = who(t)
    p.press("START", 3, 90)
    p.press("L", 3, 60)
    res["dialog"] = {"pause_state": t.read(NGR + 0x28, 8), "stage": t.read(NGR + 7, 8), "cx": t.read(NGR + 0x3A, 16),
                     "mark": "0x%04X" % t.read(0x0600C000 + (8 * 32 + 24) * 2, 16), "locked": t.read(0x03004E3B, 8), "unlock": t.read(0x03000046, 8)}
    t.shot(os.path.join(out, "1-dialog.png"))
    p.press("LEFT", 2, 10)
    res["on_swap"] = {"cx": t.read(NGR + 0x3A, 16)}
    t.shot(os.path.join(out, "2-on-swap.png"))
    p.press("A", 2, 0)
    for i in range(300):
        p.run(1)
        if t.read(SOMA_SWITCH, 8) and t.read(0x03000BDE, 16) == 1 and t.read(0x03000BE0, 16) == 2:
            break
    p.run(60)
    res["after"] = who(t)
    t.shot(os.path.join(out, "3-after.png"))
    res["problems"] = P
    print(json.dumps(res, indent=1))
    t.close()


if __name__ == "__main__":
    main()
