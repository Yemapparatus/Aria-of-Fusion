import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bd_lib as B
kind = sys.argv[1]
out = os.path.join(B.ROOT, "build", "backdash")
t, d = B.boot(kind, out, "walk-" + kind)
try:
    lst = B.anim_list(t, d)
    ab = lambda: bytes(t.mem(0x02013392, 6)).hex() + " btn " + bytes(t.mem(0x02013398, 8)).hex()
    print("control", B.state(t, d, lst)["room"], ab())
    last = ab()
    for k in range(10):
        t.keys("RIGHT")
        for f in range(120):
            t.keys("RIGHT+A" if f % 24 < 18 else "RIGHT")
            t.run(1)
            if ab() != last:
                last = ab(); print("  change at", t.frame(), B.state(t, d, lst)["room"], last)
        t.keys("none"); t.run(40)
        s0 = B.state(t, d, lst)
        t.keys("L"); t.run(2); t.keys("none"); t.run(25)
        s1 = B.state(t, d, lst)
        t.write(B.A_HP, 16, 320)
        print(k, s0["room"], "x", round(s0["x"]), "L dx", round(s1["x"] - s0["x"], 2), ab())
finally:
    t.close()
