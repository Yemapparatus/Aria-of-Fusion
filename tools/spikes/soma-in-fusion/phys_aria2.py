"""Second pass: full traces for double jump, Hippogryph, backdash, slide, terminal velocity. Uses phys_aria helpers."""
import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import importlib.util
src = open(os.path.join(os.path.dirname(__file__), "phys_aria.py")).read().split("R = []")[0]
g = {"__file__": os.path.join(os.path.dirname(__file__), "phys_aria.py")}
exec(compile(src, "phys_aria_head", "exec"), g)
test, e = g["test"], g["e"]
def brief(tr, every=1):
    return [(round(t["y"] - tr[0]["y"], 1), round(t["vy"], 3), round(t["x"] - tr[0]["x"], 1), t["state"]) for t in tr[::every]]
res = {}
o, tr = test("dj-early", ["A"] * 12 + ["none"] * 1 + ["A"] * 40 + ["none"] * 40, mask=4); res["dj-early"] = (o, brief(tr, 3))
o, tr = test("dj-apex", ["A"] * 22 + ["none"] * 1 + ["A"] * 40 + ["none"] * 40, mask=4); res["dj-apex"] = (o, brief(tr, 3))
o, tr = test("hippo", ["A"] * 6 + ["L"] * 2 + ["none"] * 110, mask=16); res["hippo"] = (o, brief(tr, 3))
o, tr = test("hippo-hold", ["A"] * 6 + ["L"] * 60 + ["none"] * 60, mask=16); res["hippo-hold"] = (o, brief(tr, 4))
for m in (0, 1):
    o, tr = test("backdash-L-hold-m%d" % m, ["none"] * 5 + ["L"] * 20 + ["none"] * 30, mask=m); res["bd%d" % m] = (o, brief(tr, 2))
o, tr = test("backdash-R", ["none"] * 5 + ["R"] * 20 + ["none"] * 30, mask=1); res["bdR"] = (o, brief(tr, 2))
o, tr = test("slide", ["DOWN"] * 3 + ["DOWN+A"] * 2 + ["DOWN"] * 40, mask=2); res["slide"] = (o, brief(tr, 2))
for k, (o, b) in res.items():
    print(k, json.dumps(o)); print("   ", b)
print(e.close().get("result"))
