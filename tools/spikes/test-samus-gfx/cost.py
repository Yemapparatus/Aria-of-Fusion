"""Frame cost of the samus-gfx probe while walking right and attacking through Aria's first corridors (zombies).

    python3 tools/spikes/test-samus-gfx/cost.py IMG_DIR TAG

Per frame: mailbox VCOUNT at entry [6] and exit [7]. Also OBJ palette rows used by Aria's own OAM entries (every
30 frames) and a screenshot every 90 frames. Output build/test-samus-gfx/<TAG>/cost.json.
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(__file__))
import sram_trace  # noqa: E402
from probe import oam, BOX  # noqa: E402

img, tag = sys.argv[1], sys.argv[2]
out = os.path.join(ROOT, "build", "test-samus-gfx", tag)
os.makedirs(out, exist_ok=True)
t = sram_trace.Tracer(os.path.join(ROOT, img, "combined.gba"), os.path.join(out, "tmp"), timeout=55)
res = {"vc": [], "rows": [], "clash": []}
try:
    t.run(380)
    t.write(BOX + 1, 8, 1)
    t.write(BOX, 8, 0x53)
    for k in range(40):
        t.keys("RIGHT B" if k % 2 else "RIGHT")
        rows, _ = t.frames(30, watch=((BOX + 6, 8), (BOX + 7, 8), (0x02000088, 32)))
        res["vc"] += [[r["frame"]] + r["v"] for r in rows]
        b = t.mem(BOX, 16)
        o = [e for e in oam(t) if e["i"] < b[5]]
        res["rows"].append(sorted({e["pal"] for e in o}))
        res["clash"] += [dict(e, f=t.frame()) for e in o if e["pal"] in (2, 3) or e["hi_tiles"]]
        if k % 3 == 0:
            t.shot(os.path.join(out, "c%02d.png" % k))
finally:
    t.close()
    with open(os.path.join(out, "cost.json"), "w", encoding="utf-8") as f:
        json.dump(res, f)
vc = res["vc"]
d = [(x[2] - x[1]) % 228 for x in vc]
print("frames", len(vc), "entry min/max", min(x[1] for x in vc), max(x[1] for x in vc),
      "exit min/max", min(x[2] for x in vc), max(x[2] for x in vc), "cost min/max", min(d), max(d))
print("exit outside VBlank (<160):", sum(1 for x in vc if x[2] < 160), "entry outside:", sum(1 for x in vc if x[1] < 160))
print("rooms", sorted({"0x%08X" % x[3] for x in vc}))
print("rows used by Aria", sorted({r for rr in res["rows"] for r in rr}))
print("aria entries on rows 2/3 or tiles 0x380+ (excluding Soma's 0x390/0x398):",
      [(c["f"], c["i"], c["tile"], c["pal"]) for c in res["clash"] if c["tile"] not in (0x390, 0x398)][:20])
