#!/usr/bin/env python3
"""samus-mode spike (m7 1): New as SAMUS on an image whose Samus start is the docking-bay arrival
(fusion:md-docking-bay-ship, through door 0 under the gunship), logging each frame her area and room, pose and y,
Fusion's in-game flag (IWRAM 0x03000BE3) and loading-file flag (0x03000B8B). Screenshots to build/samus-mode/ship/.

    python3 tools/spikes/samus-mode/ship_start.py [BASE]        # BASE: mars-demo (default) or vanilla"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
import sram_trace as T  # noqa: E402

base = sys.argv[1] if len(sys.argv) > 1 else "mars-demo"
opts = dict(C.base_opts(base)) if base != "vanilla" else {}
opts.update(W.starts())
opts["start_arrival_samus"] = "fusion:md-docking-bay-ship"
img, _ = C.build_variant("ship-start-" + base, units="all", front_end=True, hero_screen=True, hero_units=True,
                         links=W.LINKS, **opts)
out = os.path.join(TOOLS, "..", "build", "samus-mode", "ship-" + base)
os.makedirs(out, exist_ok=True)
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=90)
P = []
p = AP.Play(t, P)
try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, 0, P, "New as SAMUS")
    last = None
    for i in range(420):
        t.run(1)
        row = (t.read(0x0300002C, 8), t.read(0x0300002D, 8), t.read(0x03001245, 8), t.read(0x0300125C, 16) // 4,
               t.read(0x03000BE3, 8), t.read(0x03000B8B, 8), t.read(C.F_MODE, 16))
        if row[:3] != (last or (None,) * 3)[:3] or i % 60 == 0:
            print(i, "area %d room %d pose 0x%02X y %d ingame %d loading %d mode %d" % row, flush=True)
        last = row
        if i in (2, 30, 90, 150, 240, 400):
            t.shot(os.path.join(out, "f%03d.png" % i))
    print("problems", P)
finally:
    t.close()
