#!/usr/bin/env python3
"""Verifier: arrive at a door by RAM poke (as walk_tubes.py) on the demo image and print the room's clipdata as the
game decompressed it into gDecompClipdataMap (0x02026000, mf linker.ld). Values only, printed to the terminal and
build/verify-mars-bounds/clip-<label>.txt.

    python3 tools/spikes/mars-bounds/clip_ram.py IMAGE AREA DOOR WIDTH HEIGHT X0 X1 Y0 Y1 label
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace  # noqa: E402

img = sys.argv[1]
area, door, w, h, x0, x1, y0, y1 = map(int, sys.argv[2:10])
label = sys.argv[10]
out = os.path.join(ROOT, "build", "verify-mars-bounds")
t = sram_trace.Tracer(img, os.path.join(out, "scratch-clip-" + label), timeout=58)
try:
    t.run(8); t.press("A", 3, 8); t.press("A", 3, 8)
    for _ in range(60):
        t.run(5)
        if t.read(0x03000BDE, 16) == 1 and t.read(0x03000BE0, 16) == 2:
            break
    t.run(30)
    t.write(0x0300002C, 8, area); t.write(0x0300002E, 8, door)
    t.write(0x03004E58, 32, 6); t.write(0x03004E5C, 8, 0); t.write(0x03000BE0, 16, 3)
    for _ in range(80):
        t.run(5)
        if t.read(0x03000BE0, 16) == 2:
            break
    t.run(10)
    room = t.read(0x0300002D, 8)
    raw = t.mem(0x02026000, w * h * 2)
finally:
    t.close()
vals = struct.unpack("<%dH" % (w * h), bytes(raw)[:w * h * 2])
lines = ["area %d room %d, cols %d-%d" % (area, room, x0, x1)]
for y in range(y0, y1 + 1):
    lines.append("%2d " % y + " ".join("%02X" % vals[y * w + x] for x in range(x0, x1 + 1)))
open(os.path.join(out, "clip-%s.txt" % label), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
