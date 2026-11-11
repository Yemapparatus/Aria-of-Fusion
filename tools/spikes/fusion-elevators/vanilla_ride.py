"""Spike (fusion-elevators): an elevator end that is NOT linked (default crossings/links.json) keeps Fusion's own
area load: power on into md-s1-elev-md, ride down, and Fusion itself loads Sector 1 room 41 and brings Samus in."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import fusion_elevator as E  # noqa: E402

C.set_out(os.path.join(C.projconfig.BUILD, "fusion-elevators", "spike"))
arr, _ = E._ends()
img, _ = C.build_variant("vanilla-ride", units="fusion", cold_boot_arrival="fusion:%d" % arr["md-s1-elev-md"]["id"])
r = C.Runner(img, aos=False)
try:
    r.run(330)
    r.keys("RIGHT"); r.run(2); r.keys("0x0"); r.run(20)
    r.keys("DOWN"); r.run(4); r.keys("0x0")
    seen = []
    for _ in range(700):
        r.run(2)
        s = E._sample(r)
        sig = (s["area"], s["room"], s["pose"], s["sub1"], s["token"], s["xing"])
        if not seen or seen[-1][0] != sig:
            seen.append((sig, s["frame"], s["y"]))
    for x in seen:
        print(json.dumps(x))
    print("fail", r.fail)
finally:
    r.close()
