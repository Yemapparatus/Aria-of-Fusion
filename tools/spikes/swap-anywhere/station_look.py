#!/usr/bin/env python3
"""swap-anywhere spike (research only; docs/design/m15-swap-anywhere.md 4): Fusion's pause screen as Samus on the
station (the map, its L dialogue, its R status page), on the MARS demo image or the vanilla demo, with screenshots and
the pause screen's state, so that the place of a "Swap" entry can be chosen. Outputs under build/swap-anywhere/station/.

    python3 tools/spikes/swap-anywhere/station_look.py [mars|vanilla]
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks.adventure_play import MARS_DEMO_BASE, Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.heroes_play import image as heroes_image  # noqa: E402
import sram_trace as T  # noqa: E402


def main():
    kind = sys.argv[1] if len(sys.argv) > 1 else "mars"
    out = os.path.join(ROOT, "build", "swap-anywhere", "station-" + kind)
    os.makedirs(out, exist_ok=True)
    img, info = heroes_image(MARS_DEMO_BASE if kind == "mars" else None)
    P = []
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    wait_screen(p)
    choose(p, "A", "A")
    launch(p, "fusion", "New as Samus", P)
    p.fusion_playing(600)
    p.run(120)
    t.shot(os.path.join(out, "0-play.png"))
    res = {}
    p.press("START", 3, 90)
    t.shot(os.path.join(out, "1-map.png"))
    res["map"] = {"main": t.read(0x03000BDE, 16), "flag": t.read(0x03000B84, 8)}
    p.press("L", 3, 90)
    t.shot(os.path.join(out, "2-L.png"))
    open(os.path.join(out, "L-vram.bin"), "wb").write(t.mem(0x06000000, 0x10000))
    open(os.path.join(out, "L-pal.bin"), "wb").write(t.mem(0x05000000, 0x400))
    res["L"] = {"dispcnt": "0x%04X" % t.read(0x04000000, 16), "bg0cnt": "0x%04X" % t.read(0x04000008, 16)}
    p.press("RIGHT", 3, 30)
    t.shot(os.path.join(out, "3-L-right.png"))
    p.press("B", 3, 90)
    t.shot(os.path.join(out, "4-back.png"))
    p.press("R", 3, 90)
    t.shot(os.path.join(out, "5-status.png"))
    print(json.dumps(res, indent=1), P)
    t.close()


if __name__ == "__main__":
    main()
