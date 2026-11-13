#!/usr/bin/env python3
"""samus-speed spike: a profile of the castle while Samus fires (m5-samus-speed.md 8). The MARS demo image of this
tree (make demo-mars), New as SAMUS, the ride and crossing, 00-03 by Aria's room request; then four profiles of 8
frames each while she fires missiles and three while she fires her beam every 15 frames, through the tracer's
"prof" command, into build/spark/prof-*.txt. Name them with funcmap.py:
    python3 tools/spikes/samus-speed/prof.py
    python3 tools/spikes/samus-speed/funcmap.py build/spark/prof-mis0.txt 8"""
import os, sys
sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
from emu_checks import _common as C, demo_world as W, adventure_play as AP, heroes_play as H
from emu_checks.crossing_progress import aria_room_request
import sram_trace as T
t = T.Tracer("build/demo-mars/combined.gba", "build/spark/tmp-prof2", timeout=120); P = []; p = AP.Play(t, P)
out = os.path.abspath("build/spark")
try:
    t.sram_load(b"\xff" * T.SRAM_SIZE); t.cmd("reset"); t.clear_trace()
    H.new_game(p, 0, P, "N"); W.ride_in(p, P, "r"); W.step_off_and_board(p, 0, P, "b"); W.elevator_to_castle(p, P, "c")
    aria_room_request(t, 0, 3, 60, 159); p.run(200)
    tot = []
    for k in range(4):
        t.keys("R"); t.run(6); t.keys("R+B"); t.run(3); t.keys("R"); t.run(4)
        print(t.cmd("prof 8 %s/prof-mis%d.txt" % (out, k)))
    for k in range(3):
        t.keys("RIGHT+B"); t.run(3); t.keys("none"); t.run(4)
        print(t.cmd("prof 8 %s/prof-b15-%d.txt" % (out, k)))
finally:
    t.close()
