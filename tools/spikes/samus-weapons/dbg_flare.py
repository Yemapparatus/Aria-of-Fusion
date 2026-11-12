#!/usr/bin/env python3
"""samus-weapons spike: the flare tiles in the castle frame by frame after a charged shot (her window tiles 0x354..,
Aria's own tiles 0x94.., the flare projectile). Image: build/samus-weapons/repaired."""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
import sram_trace as T  # noqa: E402

SB = 0x02035800
out = os.path.join(ROOT, "build", "samus-weapons", "repaired")
img = os.path.join(out, "images", "demo-mars", "combined.gba")
t = T.Tracer(img, os.path.join(out, "tmp"))
h = lambda b: hashlib.sha1(b).hexdigest()[:6] + ("z" if not any(b) else "")
try:
    t.sram_load(bytes([0xFF]) * C.savelayout.load().chip_size)
    t.cmd("reset")
    F.wait_screen(t)
    for k in ("A", "A", "UP", "A"):
        F.key(t, k)
    t.until(900, 0x03000BDE, 16, "==", 1)
    t.run(200)
    t.keys("LEFT")
    for _ in range(400):
        t.run(2)
        if t.read(0x0203F7F0) == 0x56495331 and t.read(0x02000064, 8) == 1 and t.read(0x0203F5C4, 8) == 1:
            break
    t.keys("none"); t.run(40)
    t.keys("LEFT"); t.run(40); t.keys("none"); t.run(20)
    a94 = t.mem(0x06010000 + 0x94 * 32, 0x100)
    t.keys("B"); t.run(90); t.keys("none")
    for i in range(14):
        t.run(1)
        fl = [p for p in (t.mem(SB + 0x960 + s * 0x20, 0x20) for s in range(16)) if p[0] & 1 and p[15] == 15]
        print(i, "flare", [(p[0], p[0x1E], p[0x10]) for p in fl], "win", h(t.mem(0x06010000 + 0x354 * 32, 0x100)),
              h(t.mem(0x06010000 + 0x374 * 32, 0x100)), "aria94 same", t.mem(0x06010000 + 0x94 * 32, 0x100) == a94,
              "copies", t.read(0x0203DD28), "new", t.read(SB + 0x124D, 8), "charge", t.read(SB + 0x1250, 8),
              "ctl40", hex(t.read(0x0203B040, 8)))
finally:
    t.close()
