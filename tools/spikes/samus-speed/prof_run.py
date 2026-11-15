#!/usr/bin/env python3
"""samus-speed spike (m5 43): a profile of the castle while Samus runs and fires every 4 frames among enemies (the
lead, 2026-11-15: "decent slowdown at max fire rate of the full beam while running"). The MARS demo image of this
tree, New as SAMUS, the ride and crossing, then 00-06 (five skeletons) by Aria's room request; RIGHT held with B
every 4 frames, and three profiles of 8 frames each through the tracer's "prof" command, into
build/samus-speed/prof-run-*.txt. Name them with funcmap.py:
    python3 tools/spikes/samus-speed/prof_run.py [room]
    python3 tools/spikes/samus-speed/funcmap.py build/samus-speed/prof-run-0.txt 12"""
import os
import sys
sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
from emu_checks import demo_world as W, adventure_play as AP, heroes_play as H  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import sram_trace as T  # noqa: E402
rm = int(sys.argv[1]) if len(sys.argv) > 1 else 6
out = os.path.abspath("build/samus-speed")
os.makedirs(out, exist_ok=True)
t = T.Tracer("build/demo-mars/combined.gba", os.path.join(out, "tmp-prof-run"), timeout=120)
P = []
p = AP.Play(t, P)
try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    H.new_game(p, 0, P, "N")
    W.ride_in(p, P, "r")
    W.step_off_and_board(p, 0, P, "b")
    W.elevator_to_castle(p, P, "c")
    aria_room_request(t, 0, rm, 40, 150)
    p.run(200)
    for k in range(3):
        for _ in range(6):
            t.keys("RIGHT+B"); t.run(2); t.keys("RIGHT"); t.run(2)
        t.keys("RIGHT+B")
        print(t.cmd("prof 8 %s/prof-run-%d.txt" % (out, k)))
        t.keys("RIGHT")
finally:
    t.close()
