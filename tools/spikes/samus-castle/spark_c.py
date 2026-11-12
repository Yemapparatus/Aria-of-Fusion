#!/usr/bin/env python3
"""Samus's sideways shinespark at Aria's stairs in the castle (the counterpart of spark_st.py). The demo image, New as
SAMUS, the real ride and crossing, then Aria's room request: ROOM X Y STEPS ("poke:V" stores a spark in her swap
buffer's shinesparkTimer). Measured with
    V=1 python3 tools/spikes/samus-castle/spark_c.py 0 168 655 "none:20,poke:180,RIGHT+A:2,RIGHT:70"
(00-00's bottom floor: the spark meets the stairs at x 312 and becomes a run, then one mid-air frame at x 343 on a stair
step drops her speed to 0)."""
import os, sys
sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
from emu_checks import _common as C, demo_world as W, adventure_play as AP, heroes_play as H
from emu_checks.crossing_progress import aria_room_request
import sram_trace as T
out = os.path.join("build", "spark"); os.makedirs(out, exist_ok=True); C.set_out(out)
opts = dict(C.base_opts(os.environ.get("BASE") or None)); opts.update(W.starts())
img, _ = C.build_variant("spark-" + (os.environ.get("BASE") or "vanilla"), units="all", front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
SB = 0x02035800; SD = SB + 0x1244; P0 = 0x020004E4
def s16(v): return v - 0x10000 if v & 0x8000 else v
t = T.Tracer(img, os.path.join(out, "tmp-c"), timeout=60); P = []
p = AP.Play(t, P)
def st(): return (t.read(SD + 0x16, 16) // 4 - 64, t.read(SD + 0x18, 16) // 4, s16(t.read(SD + 0x1A, 16)), s16(t.read(SD + 0x1C, 16)), t.read(SD + 1, 8), t.read(SD + 3, 8))
try:
    t.sram_load(b"\xff" * T.SRAM_SIZE); t.cmd("reset"); t.clear_trace()
    H.new_game(p, 0, P, "N"); W.ride_in(p, P, "r"); W.step_off_and_board(p, 0, P, "b"); W.elevator_to_castle(p, P, "c")
    room, x, y = [int(v) for v in sys.argv[1:4]]
    aria_room_request(t, 0, room, x, y); p.run(30)
    for _ in range(300):
        p.run(2)
        if t.read(0x02000064, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1: break
    p.run(40)
    print("at (room px x, y, vx, vy, pose, forced)", st())
    for step in sys.argv[4].split(","):
        k, n = step.split(":")
        if k == "poke": t.write(SB + 0x12DC, 8, int(n)); continue
        if k == "shot": t.shot(os.path.join(out, "c-%s.png" % n)); continue
        t.keys(k); last = None
        for i in range(int(n)):
            t.run(1); s = st()
            if s != last and os.environ.get("V"): print(k, i, s)
            last = s
        print("after", step, st())
finally:
    t.close()
