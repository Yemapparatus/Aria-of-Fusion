#!/usr/bin/env python3
"""m5 47: Samus on the heroes check's route through 00-05 (demo_world.samus_0004_to_statue), every frame logged:
her room x and y, pose, Fusion's slowed flag, her x velocity and the keys held. New as SAMUS on the heroes image
(vanilla base unless BASE is given), the ride in, the elevator to 00-04, then the route.

    python3 tools/spikes/samus-castle/pool_route.py [BASE]
    ROUTE=held python3 tools/spikes/samus-castle/pool_route.py     # a held jump at the pool's right wall instead
    ROUTE=back python3 tools/spikes/samus-castle/pool_route.py     # the way back from the statue, after its save
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
import sram_trace as T  # noqa: E402

SB = 0x02035800
base = sys.argv[1] if len(sys.argv) > 1 else None
img, _ = H.image(base)
out = os.path.join(TOOLS, "..", "build", "samus-castle", "pool-route")
os.makedirs(out, exist_ok=True)
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=90)
P = []
p = AP.Play(t, P)
log = []
try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, 0, P, "New as SAMUS")
    W.ride_in(p, P, "New")
    W.step_off_and_board(p, 0, P, "board")
    W.elevator_to_castle(p, P, "elevator -> 00-04")
    print("suit", hex(t.read(SB + 0x1310 + 0x0C, 8)), "room", W.a_room(t))
    run0, keys0 = p.run, p.keys
    held = {"k": "none"}

    def keys(k):
        held["k"] = k
        keys0(k)

    def run(n):
        res = None
        for _ in range(n):
            res = run0(1)
            sd = SB + 0x1244
            v = t.read(sd + 0x1A, 16)
            log.append((W.a_room(t)[1], round(t.read(sd + 0x16, 16) / 4 - 64, 2), round(t.read(sd + 0x18, 16) / 4, 2),
                        t.read(sd + 1, 8), t.read(SB + 0x1330, 8), v - 0x10000 if v & 0x8000 else v, held["k"]))
        return res
    p.run, p.keys = run, keys
    if os.environ.get("ROUTE") == "held":
        # the experiment: a held jump at the pool's right wall instead of the route's 6-frame taps
        r = {"00-05": W.castle_walk(p, "RIGHT", 300)}
        W.hold(p, "RIGHT", lambda q: W.a_x(t) >= 400, 400)
        for n in range(4):
            W.hold(p, "RIGHT+A", lambda q: False, 30)
            W.hold(p, "RIGHT", lambda q: False, 40)
            if W.a_x(t) > 420:
                break
        r["jumps_out"] = n + 1
        r["x_after"] = W.a_x(t)
        r["00-36"] = W.castle_walk(p, "RIGHT", 600, tap="A", th=6, tr=50)
        r["at_statue"] = W.castle_to_x(p, 116)
        r["room"] = list(W.a_room(t))
    elif os.environ.get("ROUTE") == "back":
        # the heroes check's way back after its statue save: to the statue, the save, then back to 00-04
        p.run, p.keys = run0, keys0
        W.samus_0004_to_statue(p, P, "to the statue")
        W.statue(p)
        p.run, p.keys = run, keys
        log.clear()
        r = W.samus_statue_to_0004(p, P, "back")
    else:
        r = W.samus_0004_to_statue(p, P, "route")
    print(r, P)
    t.shot(os.path.join(out, "end.png"))
finally:
    t.close()
with open(os.path.join(out, "log.txt"), "w") as f:
    for i, row in enumerate(log):
        f.write("%d %r\n" % (i, row))
last = None
for i, row in enumerate(log):
    key = (row[0], row[3], row[4], row[6])
    if key != last:
        print(i, row)
        last = key
