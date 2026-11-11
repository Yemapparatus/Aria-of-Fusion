"""Hatch lock levels: s1-save-room (Sector 1 room 19, closed blue hatch on the left). Every existing hatch's lockType
is rewritten to LOCK and gEquipment.securityHatchLevel to LEVEL, then Soma swings once and walks left 200 frames.
    python3 tools/spikes/test-soma-proto/hatch.py LOCK LEVEL [samus]"""
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(__file__))
import sram_trace as T  # noqa
import t as M  # noqa
lock, level = int(sys.argv[1]), int(sys.argv[2])
samus = len(sys.argv) > 3
tr = T.Tracer(M.img("s1-save-room"), os.path.join(M.OUT, "tmp"), timeout=58)
log = []
try:
    M.boot(tr)
    if not samus:
        tr.write(M.FLAG, 8, 1)
    M.run(tr, [("LEFT", 3), ("none", 10)], log)
    h = bytearray(tr.mem(0x03004DEC, 24))
    for i in range(0, 24, 4):
        if h[i] & 1:
            tr.write(0x03004DEC + i, 8, (h[i] & 0x1F) | (lock << 5))
    tr.write(0x0300131D, 8, level)
    before = tr.mem(0x03004DEC, 24).hex()
    M.run(tr, [("B", 4), ("none", 60)], log)
    after = tr.mem(0x03004DEC, 24).hex()
    M.run(tr, [("LEFT", 200), ("none", 6)], log)
    tr.shot(os.path.join(M.OUT, "hatch-%d-%d%s.png" % (lock, level, "-samus" if samus else "")))
finally:
    tr.close()
print(json.dumps({"lock": lock, "level": level, "samus": samus, "before": before, "after": after,
                  "rooms": sorted(set((r["area"], r["room"]) for r in log)), "hatches_opened": log[-1]["hatches"],
                  "xmin": min(r["x"] for r in log)}))
