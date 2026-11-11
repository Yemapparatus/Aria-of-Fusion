#!/usr/bin/env python3
"""Verifier: on the shuffled test seed (build/mars-bounds/mars-shuffle.gba, MARS's patcher moved the area-connection
table and left it without its own 0xFF terminator), start a game, RAM-poke Samus to area 1 door 107 (Sector 1's west
tube room) and walk left into the tube. Vanilla ConnectionCheckAreaConnection must read the moved table: the seed
pairs this door with area 5 door 83. Prints where she ends up.

    python3 tools/spikes/mars-bounds/shuffle_cross.py [ROM] [AREA DOOR DIR]
POKE_XY=x,y (sub-pixels) puts Samus inside the door trigger instead of walking (inputs did not move her on the
plain image in the verifier's runs).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace  # noqa: E402

MODE, SUB1, AREA, ROOM, DOOR, X, Y = 0x03000BDE, 0x03000BE0, 0x0300002C, 0x0300002D, 0x0300002E, 0x0300125A, 0x0300125C
rom = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build", "mars-bounds", "mars-shuffle.gba")
area, door, d = (int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]) if len(sys.argv) > 4 else (1, 107, "LEFT")
out = os.path.join(ROOT, "build", "verify-mars-bounds")
t = sram_trace.Tracer(rom, os.path.join(out, "scratch-shuffle"), timeout=58)
st = lambda: {"mode": t.read(MODE, 16), "sub1": t.read(SUB1, 16), "area": t.read(AREA, 8), "room": t.read(ROOM, 8),  # noqa
              "door": t.read(DOOR, 8), "x": t.read(X, 16), "y": t.read(Y, 16)}
playing = lambda: t.read(MODE, 16) == 1 and t.read(SUB1, 16) == 2  # noqa
try:
    f = 0
    while t.read(MODE, 16) not in (1, 3) and f < 2400:
        t.press("START" if t.read(MODE, 16) == 0 and (f // 40) % 2 else "A", 3, 12)
        t.run(25)
        f += 40
    for _ in range(120):                # the briefing on the map screen (mode 3): A advances its text
        if t.read(MODE, 16) == 1:
            break
        t.press("A", 3, 8)
        t.run(80)
    for _ in range(300):
        if playing():
            break
        t.run(10)
    t.run(60)
    print("start", f, st())
    t.write(AREA, 8, area); t.write(DOOR, 8, door); t.write(0x03004E58, 32, 6); t.write(0x03004E5C, 8, 0)
    t.write(SUB1, 16, 3); t.run(10)
    for _ in range(80):
        t.run(5)
        if playing():
            break
    t.run(30)
    print("arrived", st())
    if os.environ.get("POKE_XY"):        # inputs are ignored on the plain image here: put Samus in the door's box
        px, py = map(int, os.environ["POKE_XY"].split(","))
        t.write(X, 16, px); t.write(Y, 16, py)
    trail = []
    for i in range(480):
        t.keys(d if i % 40 < 30 else "none"); t.run(1)
        if i % 40 == 39:
            trail.append((t.read(X, 16), t.read(SUB1, 16), t.read(AREA, 8)))
        if t.read(AREA, 8) != area:
            break
    print("walk", trail)
    t.keys("none")
    for _ in range(80):
        t.run(5)
        if playing():
            break
    t.run(20)
    print("after", st())
    t.shot(os.path.join(out, "shuffle-cross.png"))
finally:
    t.close()
