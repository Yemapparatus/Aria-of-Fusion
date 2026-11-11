"""Tester (test-fusion-elevators): arrive at an elevator end, walk off and back, optionally change energy and
missiles, ride out, follow 900 frames. usage: ride.py BASE LINKS(chain|none) START KEY [energy]
Output: build/test-fusion-elevators/ride/<tag>/."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa
from emu_checks import fusion_elevator as E  # noqa
base, linkmode, start, key = sys.argv[1:5]
energy = len(sys.argv) > 5
C.set_out(os.path.join(C.projconfig.BUILD, "test-fusion-elevators"))
tag = "-".join(sys.argv[1:])
out = C.out_dir(os.path.join("ride", tag))
arr, _ = E._ends()
b = None if base == "vanilla" else base
opts = dict(units="fusion", cold_boot_arrival="fusion:%d" % arr[start]["id"], **C.base_opts(b))
if linkmode == "chain":
    opts["links"] = E.write_chain_links(out, E.chain_order(E.SECTORS))
else:
    p = os.path.join(out, "nolinks.json"); json.dump({"links": []}, open(p, "w")); opts["links"] = p
img, _ = C.build_variant("ridein-%s-%s%s" % (linkmode, start, C.base_suffix(b)), **opts)
r = C.Runner(img, aos=False)
res = {"tag": tag}
try:
    a = dict(arr[start], door_bottom=arr[start]["area"] == 0)
    res["arrive"], p1 = E._arrive(r, out, "a", a, True)
    res["walk"], p2 = E._walk_and_return(r, "a", 30 if a["area"] == 0 else 8)
    res["problems"] = p1 + p2
    if energy:
        r.cmd("write 0x3001310 16 37")      # current energy
        res["energy_set"] = r.read(0x03001310, 16)
    r.keys(key); r.run(4); r.keys("0x0")
    ch, prev = [], None
    for i in range(900):
        r.run(1)
        s = E._sample(r)
        k = (s["mode"], s["sub1"], s["area"], s["room"], s["pose"], s["token"])
        if k != prev:
            ch.append([i, s["mode"], s["sub1"], s["area"], s["room"], s["pose"], s["x"], s["y"], s["token"], s["xing"]])
            prev = k
        if i in (200, 450, 899):
            r.shot(os.path.join(out, "r%03d.png" % i))
    res["changes"] = ch
    res["energy_end"] = r.read(0x03001310, 16)
    res["fail"] = r.fail
finally:
    res["report"] = r.close().get("result")
json.dump(res, open(os.path.join(out, "res.json"), "w"), indent=0)
print(json.dumps(res)[:2500])
