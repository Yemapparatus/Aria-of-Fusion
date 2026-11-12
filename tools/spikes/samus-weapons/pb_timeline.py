#!/usr/bin/env python3
"""samus-weapons spike: Fusion's own power bomb on the station, frame by frame (gCurrentPowerBomb 0x03000110, the
projectile, the blend registers), to copy its timing in the castle. Baseline MARS demo image."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
import sram_trace as T  # noqa: E402

out = os.path.join(ROOT, "build", "samus-weapons", "pb")
os.makedirs(out, exist_ok=True)
from repro import baseline_image  # noqa: E402
img = baseline_image()
t = T.Tracer(img, os.path.join(out, "tmp"))
try:
    t.sram_load(bytes([0xFF]) * C.savelayout.load().chip_size)
    t.cmd("reset")
    F.wait_screen(t)
    for k in ("A", "A", "UP", "A"):
        F.key(t, k)
    t.until(900, 0x03000BDE, 16, "==", 1)
    t.run(200)
    for k, n in (("RIGHT", 40), ("none", 20), ("DOWN", 6), ("none", 6), ("DOWN", 6), ("none", 20), ("R", 10),
                 ("R+B", 4), ("none", 1)):
        t.keys(k)
        t.run(n)
    last = None
    for i in range(420):
        t.run(1)
        pb = t.mem(0x03000110, 0x14)
        pr = [p for p in (t.mem(0x03000960 + s * 0x20, 0x20) for s in range(4)) if p[0] & 1 and p[15] == 17]
        row = (pb[0], pb[1], pb[2], int.from_bytes(pb[8:10], "little", signed=True),
               int.from_bytes(pb[10:12], "little", signed=True), int.from_bytes(pb[12:14], "little", signed=True),
               int.from_bytes(pb[14:16], "little", signed=True), pb[16],
               (pr[0][18], pr[0][0x1E]) if pr else None, t.read(0x04000050, 16), t.read(0x04000000, 16))
        if row[:2] != (last or (None,))[:2] or i % 10 == 0 or (last and (row[8] is None) != (last[8] is None)):
            print(i + 5, row)
        last = row
        if i in (150, 160, 175, 200, 230):
            t.shot(os.path.join(out, "station-pb-%03d.png" % i))
finally:
    t.close()
