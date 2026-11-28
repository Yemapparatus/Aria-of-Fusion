#!/usr/bin/env python3
"""f-castle-speed spike: castle-messages (lane C's check) with every one of its walks traced a frame at a time: Aria's
frame counter, her room x, her Fusion pose, x speed and x (in her swap buffer), Aria's world-stop byte (+0xA074) and
slot 0's state. For telling a change of her behaviour from a change of timing around the item box.

    python3 tools/spikes/f-castle-speed/cm_walks.py OUT     # build/f-castle-speed/<OUT>/walks.json"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import castle_messages as CM  # noqa: E402

out = os.path.join(ROOT, "build", "f-castle-speed", sys.argv[1])
C.set_out(out)
SD = 0x02035800 + 0x1244           # her gSamusData in the swap buffer
LOG = []


def walk(t, keys, frames=20):
    x0 = CM.a_x(t)
    rows = []
    t.keys(keys)
    for i in range(frames + 6):
        if i == frames:
            t.keys("none")
        t.run(1)
        rows.append([t.read(C.A_FRAME), CM.a_x(t), t.read(SD + 1, 8), t.read(SD + 0x1A, 16), t.read(SD + 0x16, 16),
                     t.read(0x0200A074, 8), t.read(0x020004E4 + 0x0A, 8)])
    LOG.append({"keys": keys, "dx": CM.a_x(t) - x0, "rows": rows})
    return CM.a_x(t) - x0


CM.walk = walk
ok, res = CM.castle_messages()
with open(os.path.join(out, "walks.json"), "w") as f:
    json.dump({"ok": ok, "problems": res.get("problems"), "walks": LOG}, f)
print("ok", ok, [w["dx"] for w in LOG])
