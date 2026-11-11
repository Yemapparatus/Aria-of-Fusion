"""Death, elevator and save pad with Soma on.
    python3 tools/spikes/test-soma-proto/misc.py death            # s1-save-room -> room 21, Zebesian moved onto him
    python3 tools/spikes/test-soma-proto/misc.py elevator ARRIVAL [samus]
    python3 tools/spikes/test-soma-proto/misc.py savepad DX [samus]   # s1-save-room: walk right DX frames, wait"""
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(__file__))
import sram_trace as T  # noqa
import t as M  # noqa
W = M.WATCH + [(0x03000140 + 0x38 + 4, 16), (0x03000BE0, 8)]
M.NAMES = M.NAMES + ["s1x", "submode"]
M.WATCH = W
what = sys.argv[1]
samus = "samus" in sys.argv
arr = {"death": "s1-save-room", "savepad": "s1-save-room", "pad": "s1-save-room"}.get(what, sys.argv[2] if len(sys.argv) > 2 else "")
tr = T.Tracer(M.img(arr), os.path.join(M.OUT, "tmp"), timeout=58)
log = []
tag = what + ("-samus" if samus else "") + ("-" + sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "samus" else "")
try:
    M.boot(tr)
    if what == "elevator2":
        M.run(tr, [("none", 300)], log)
    if not samus:
        tr.write(M.FLAG, 8, 1)
    if what == "elevator2":
        M.run(tr, [("none", 30), ("DOWN", 30), ("none", 200), ("UP", 30), ("none", 150)], log)
        tr.shot(os.path.join(M.OUT, "%s-end.png" % tag))
    if what == "death":
        M.run(tr, [("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 10)], log)
        if not os.environ.get("NOLOW"): tr.write(0x03001310, 16, 5)
        for i in range(4):
            b = 0x03000140 + 0x38
            tr.write(b + 4, 16, tr.read(M.X, 16) + 40)
            tr.write(b + 2, 16, tr.read(M.Y, 16) + 1)
            M.run(tr, [("none", 90)], log)
            tr.shot(os.path.join(M.OUT, "death-%d.png" % i))
        M.run(tr, [("none", 600)], log)
        tr.shot(os.path.join(M.OUT, "death-end.png"))
    elif what == "elevator":
        M.run(tr, [("none", 60)], log)
        tr.shot(os.path.join(M.OUT, "%s-0.png" % tag))
        M.run(tr, [("DOWN", 30), ("none", 120), ("UP", 30), ("none", 200)], log)
        tr.shot(os.path.join(M.OUT, "%s-end.png" % tag))
    elif what == "pad":     # test teleport onto the save pad (sprite slot 1, x 672) and wait
        M.run(tr, [("RIGHT", 60), ("none", 5)], log)
        tr.write(M.X, 16, 672)
        tr.write(M.Y, 16, 640)
        M.run(tr, [("none", 400)], log)
        tr.shot(os.path.join(M.OUT, "%s-end.png" % tag))
    elif what == "savepad":
        M.run(tr, [("RIGHT", int(sys.argv[2])), ("none", 400)], log)
        tr.shot(os.path.join(M.OUT, "%s-end.png" % tag))
finally:
    tr.close()
json.dump(log, open(os.path.join(M.OUT, "misc-%s.json" % tag), "w"))
ch = []
prev = None
for r in log:
    k = (r["on"], r["pose"], r["energy"], r["mode"], r["submode"], r["area"], r["room"], r["reqpose"])
    if k != prev:
        ch.append({"f": r["f"], "x": r["x"], "y": r["y"], "on": k[0], "pose": k[1], "energy": k[2], "mode": k[3],
                   "sub": k[4], "area": k[5], "room": k[6], "req": k[7]})
    prev = k
print(json.dumps(ch[:40]))
