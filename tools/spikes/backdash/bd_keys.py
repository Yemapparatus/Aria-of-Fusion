import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bd_lib as B
kind = sys.argv[1]
out = os.path.join(B.ROOT, "build", "backdash")
t, d = B.boot(kind, out, "keys-" + kind)
try:
    lst = B.anim_list(t, d)
    t.run(150)
    print("rest", {k: v for k, v in B.state(t, d, lst).items() if k != "e"})
    for keys, hold in (("L", 2), ("L", 20), ("R", 2), ("L+LEFT", 6), ("L+RIGHT", 6), ("SELECT", 2)):
        s0 = B.state(t, d, lst)
        t.keys(keys); seq = []
        for f in range(30):
            if f == hold: t.keys("none")
            t.run(1)
            s = B.state(t, d, lst); seq.append((s["anim"], round(s["vx"], 3)))
        moved = round(B.state(t, d, lst)["x"] - s0["x"], 2)
        an = []
        for a, v in seq:
            if not an or an[-1] != a: an.append(a)
        print(keys, hold, "dx", moved, "anims", an, "vx", sorted({v for _, v in seq})[:6])
        t.run(90)
finally:
    t.close()
