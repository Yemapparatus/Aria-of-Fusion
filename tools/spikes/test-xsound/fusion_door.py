#!/usr/bin/env python3
"""test-xsound: Fusion host, foreign sounds sent every 15 frames while Samus shoots the right hatch and walks through.
usage: fusion_door.py IMAGE   (img-fusion: --cold-boot-arrival fusion:s1-west-tube)"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import emu  # noqa: E402
BOX, MI = 0x0203FF00, 0x030019D0
r = emu.Runner(sys.argv[1], aos=False)
rows = []
try:
    r.run(420)
    r.cmd("write 0x%X 8 0" % (BOX + 12))
    for i in range(36):
        if i % 6 == 0:
            r.press("B", 4, 4)
        r.keys("RIGHT")
        for off, v in ((1, i % 3), (13, 0), (12, 0x58), (0, 1)):
            r.cmd("write 0x%X 8 %d" % (BOX + off, v))
        r.run(15)
        busy = sum(1 for c in range(11) if r.read(MI + 0x1824 + 0x34 * c, 8))
        rows.append([r.frame(), i % 3, r.read(BOX, 8), r.read(BOX + 4, 8), r.read(BOX + 13, 8), busy,
                     hex(r.read(0x03000BDE, 16))])
        if i in (12, 24):
            r.shot(str(ROOT / ("build/test-xsound/door-%d.png" % i)))
    r.keys("0x0")
    r.shot(str(ROOT / "build/test-xsound/door-end.png"))
finally:
    rep = r.close().get("result")
out = {"rows_frame_n_box0_status_engine_busychannels_gamemode": rows, "report": rep}
(ROOT / "build/test-xsound/door.json").write_text(json.dumps(out))
print(json.dumps(out))
