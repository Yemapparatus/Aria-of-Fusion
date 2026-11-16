#!/usr/bin/env python3
"""samus-speed spike (m5 48): the direct cell reader against Aria's own lookup. The MARS demo of this tree (or IMAGE),
New as SAMUS, the ride and the crossing, then the unit's sweep (AC_SWITCH bit 1, EWRAM 0x0203DC60) in each room of a
list, by Aria's room request: every cell of the room and two around it looked up both ways and compared.

    python3 tools/spikes/samus-speed/cells_sweep.py [IMAGE]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import sram_trace as T  # noqa: E402

AC = 0x0203DC60
img = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TOOLS, "..", "build", "demo-mars", "combined.gba")
ROOMS = [(0, 0), (0, 3), (0, 5), (0, 6), (0, 14), (0, 36), (3, 21), (3, 23), (1, 0), (2, 0), (4, 0), (5, 0), (7, 0), (8, 0)]
out = os.path.join(TOOLS, "..", "build", "samus-speed", "cells-sweep")
os.makedirs(out, exist_ok=True)
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=120)
P = []
p = AP.Play(t, P)
try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    H.new_game(p, 0, P, "N")
    W.ride_in(p, P, "r")
    W.step_off_and_board(p, 0, P, "b")
    W.elevator_to_castle(p, P, "c")
    t.write(0x02035800 + 0x1310, 16, 1999)      # her energy: no room's enemies end the tour
    t.write(AC, 8, 2)
    for a, r in ROOMS:
        aria_room_request(t, a, r, 60, 150)
        p.run(30)
        meta = t.read(AC + 0x14, 32)
        r0, c0, d0 = t.read(AC + 0x18, 32), t.read(AC + 0x08, 32), t.read(AC + 0x0C, 32)
        n = 0
        while t.read(AC + 0x18, 32) == r0 and n < 900:
            p.run(10)
            n += 10
        print("%02d-%02d room %s, sweep done %s after %d frames: compared %d, differed %d, last %s, fallbacks %d" % (
            a, r, [t.read(0x02000064 + i, 8) for i in (0, 1)] if False else W.a_room(t), t.read(AC + 0x18, 32) > r0, n,
            t.read(AC + 0x08, 32) - c0, t.read(AC + 0x0C, 32) - d0, hex(t.read(AC + 0x1C, 32)),
            t.read(AC + 0x04, 32)), flush=True)
finally:
    t.close()
