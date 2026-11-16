#!/usr/bin/env python3
"""samus-mode spike (m7 1): New as SAMUS on an image whose Samus start is the castle's start (aria:castle-corridor-00-00,
the demo's Soma start): what she meets there on a fresh castle. Logs room, her x and y, the unit's scene hold, Aria's
game state each 30 frames; screenshots to build/samus-mode/castle-start-BASE/.

    python3 tools/spikes/samus-mode/castle_start.py [BASE] [START]   # BASE mars (default) | mars-demo | vanilla"""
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

base = sys.argv[1] if len(sys.argv) > 1 else "mars"
press = sys.argv[2] if len(sys.argv) > 2 else ""
opts = dict(C.base_opts(base)) if base != "vanilla" else {}
opts.update(W.starts())
opts["start_arrival_samus"] = os.environ.get("START", "aria:castle-start-00-00")
img, _ = C.build_variant("castle-start-" + base, units="all", front_end=True, hero_screen=True, hero_units=True,
                         links=W.LINKS, **opts)
out = os.path.join(TOOLS, "..", "build", "samus-mode", "castle-start-" + base)
os.makedirs(out, exist_ok=True)
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=90)
P = []
p = AP.Play(t, P)
try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, 0, P, "New as SAMUS")
    for i in range(0, 1500, 30):
        if press and i == int(os.environ.get("PRESS_AT", "600")):
            p.press(press, 4, 10)
        if os.environ.get("PRESS_A") and 120 <= i < 1200:
            p.press("A", 4, 10)                        # the dialogue, line by line
            t.run(16)
        elif os.environ.get("PRESS_A") and i >= 1200:
            t.keys("RIGHT")                            # free again: she walks
        t.run(30)
        print(i, "room", W.a_room(t), "x", W.a_x(t), "cam", t.read(0x0200A09A, 16), t.read(0x0200A09E, 16), "hook 0x%08X" % t.read(0x0203F7F0, 32), "gs", t.read(C.A_GS, 8),
              "lock", t.read(C.A_LOCK, 8), "menu", t.read(C.A_MENU, 8), flush=True)
        if i in (0, 120, 300, 600, 900, 1200):
            t.shot(os.path.join(out, "f%04d.png" % i))
    print("problems", P)
finally:
    t.close()
