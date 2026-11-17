#!/usr/bin/env python3
"""soma-mode spike (m8, his menu; docs/design/m8-soma-mode.md 12): the playtest mode's image (build/samus-mode), New as
SOMA, the castle's start, Mina's question, Yes; on the station START (Fusion's pause: the map), R (the status page,
MARS's equipment toggles), pictures of each, then B and START back. Writes build/soma-mode/menu/.

    python3 tools/spikes/soma-mode/menu.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as SM  # noqa: E402
import sram_trace as T  # noqa: E402

img = os.path.join(TOOLS, "..", "build", "samus-mode", "aria-of-fusion-samus-mode.gba")
out = os.path.join(TOOLS, "..", "build", "soma-mode", "menu")
os.makedirs(out, exist_ok=True)
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=120)
P = []
p = AP.Play(t, P)
try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, 1, P, "New as SOMA")
    for i in range(400):
        t.run(1)
        if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and t.read(C.A_LOCK, 8):
            break
    t.run(30)
    for _ in range(30):
        p.press("A", 4, 12)
    p.press("START", 4, 20)
    SM.talk(p, SM.MINA_X)
    SM.go_yes(p, P, "yes")
    SM.release(t)
    p.press("RIGHT", 2, 30)
    for tag, key, wait in (("1-map", "START", 90), ("2-status", "R", 90), ("3-status-a", "A", 30),
                           ("4-back", "B", 60), ("5-play", "START", 90)):
        p.press(key, 4, wait)
        print(tag, "Fusion game mode", t.read(C.F_MODE, 16), flush=True)
        t.shot(os.path.join(out, tag + ".png"))
finally:
    t.close()
print("problems", P)
