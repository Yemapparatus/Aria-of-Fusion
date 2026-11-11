"""Control for run.py: the same walk from 03-23 through door 0 into 03-13 with the probe OFF; prints Aria's OBJ slot
table (0x02012FF0, 16 x 8 bytes) in both rooms, to tell which slots the rooms take without Samus.

    python3 tools/spikes/samus-gfx/slots_vanilla.py      (after run.py has built build/samus-gfx/img)
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-gfx")


def table(t):
    d = t.mem(0x02012FF0, 128)
    return " ".join("%X:%s" % (i, d[i * 8:i * 8 + 4].hex()) for i in range(16))


t = sram_trace.Tracer(os.path.join(OUT, "img", "combined.gba"), os.path.join(OUT, "tmp"), timeout=50)
try:
    t.run(420)
    res = {"03-23": table(t)}
    room0 = t.read(0x02000088)
    t.keys("LEFT")
    t.frames(300, stop=(0x02000088, 32, "!=", room0))
    t.keys("none")
    t.run(80)
    res["03-13"] = table(t)
finally:
    t.close()
with open(os.path.join(OUT, "slots_vanilla.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, indent=1)
print(json.dumps(res, indent=1))
