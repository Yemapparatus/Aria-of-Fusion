#!/usr/bin/env python3
"""Verifier: bounds.py counts a door as reached when the flood fill touches its trigger box grown by 2 blocks, so a
locked hatch (level 1-4, gray) in front of the door is never crossed. List, per boundary end and per door the model
reports, the hatch classes inside that grown box. Also cross-checks bounds.py's clip decoder against a RAM dump.

    python3 tools/spikes/mars-bounds/verify_goal_hatches.py [ROM]   (default build/mars-bounds/mars-demo.gba)
"""
import importlib.util, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
s = importlib.util.spec_from_file_location("b", os.path.join(HERE, "bounds.py"))
b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
rom = open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build", "mars-bounds", "mars-demo.gba"), "rb").read()
J = json.load(open(os.path.join(ROOT, "build", "mars-bounds", "bounds.json")))
w, h, raw = b.clip(rom, 4, 23)[:3]
mism = 0
for name in ("clip-s4-r23-left.txt", "clip-s4-r23.txt"):
    pth = os.path.join(ROOT, "build", "verify-mars-bounds", name)
    if not os.path.exists(pth):
        continue
    L = open(pth).read().split("\n")
    x0 = int(L[0].split("cols ")[1].split("-")[0])
    for line in L[1:]:
        if not line.strip():
            continue
        y, *v = line.split()
        for i, hv in enumerate(v):
            mism += raw[int(y) * w + x0 + i] != int(hv, 16)
print("decoder vs RAM, room 4/23: %d mismatching blocks" % mism)
for bd in J["boundaries"]:
    for e in bd["ends"]:
        a = e["area"]
        td = b.doors(rom, a)
        r = e["per_rom"].get("mars-demo") or e["per_rom"]["mars"]
        clipres = b.clip(rom, a, e["room"])
        print("%s a%d r%d d%d:" % (bd["kind"], a, e["room"], e["door"]), end="")
        for p in r["room"]["from_boundary_door_to"]:
            d = td[p["door"]]
            print("  d%d stand=%s morph=%s" % (p["door"], p["stand"], p["morph"]), end="")
            try:
                w, h, raw = clipres[0], clipres[1], clipres[2]
                cats = {b.category(raw[y * w + x]) for (x, y) in b.box(d, 2) if 0 <= x < w and 0 <= y < h}
                locks = sorted(c for c in cats if c.startswith("hatch") and c != "hatch-L0")
                if locks:
                    print(" [LOCK %s]" % ",".join(locks), end="")
            except Exception as ex:   # noqa
                print(" [?%s]" % ex, end="")
            nr = p.get("next_room")
            if nr:
                nclip = b.clip(rom, a, nr["room"])
                print("\n      -> r%d:" % nr["room"], end="")
                for q in nr["from_boundary_door_to"]:
                    dq = td[q["door"]]
                    cq = {b.category(nclip[2][y * nclip[0] + x]) for (x, y) in b.box(dq, 2)
                          if 0 <= x < nclip[0] and 0 <= y < nclip[1]}
                    lk = sorted(c for c in cq if c.startswith("hatch") and c != "hatch-L0")
                    print("  d%d %s/%s%s" % (q["door"], q["stand"], q["morph"], " [LOCK %s]" % ",".join(lk) if lk else ""),
                          end="")
        print()
