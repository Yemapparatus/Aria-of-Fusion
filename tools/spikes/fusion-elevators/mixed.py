"""Spike (fusion-elevators): AD-38's mixed form. --units all; links: Main Deck elevator md-s1-elev-md -> Aria's Dance
Hall transition room 03-23 (aria/dance-hall-03-23), and that room's exit -> the Sector 1 elevator end md-s1-elev-s1.
Power on into md-s1-elev-md, ride down into the castle, walk Soma right through 03-23's door, ride into Sector 1.
Results under build/fusion-elevators/spike/fusion-elevator/mixed/."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import aria_crossing as A  # noqa: E402
from emu_checks import fusion_elevator as E  # noqa: E402

C.set_out(os.path.join(C.projconfig.BUILD, "fusion-elevators", "spike"))
out = C.out_dir("fusion-elevator/mixed")
arr, _ = E._ends()
links = os.path.join(out, "mixed-links.json")
with open(links, "w", encoding="utf-8") as f:
    json.dump({"links": [{"exit": "fusion/md-s1-elev-md", "arrival": "aria/dance-hall-03-23"},
                         {"exit": "aria/dance-hall-03-23", "arrival": "fusion/md-s1-elev-s1"}]}, f)
img, _ = C.build_variant("fusion-elevator-mixed", units="all", links=links,
                         cold_boot_arrival="fusion:%d" % arr["md-s1-elev-md"]["id"])
aria_id = None
res = {}
r = C.Runner(img, aos=False)
try:
    a = dict(arr["md-s1-elev-md"], door_bottom=True)
    res["md"], p1 = E._arrive(r, out, "md", a, True)
    res["md-walk"], p2 = E._walk_and_return(r, "md", 30)
    with open(os.path.join(C.projconfig.ROOT, "crossings", "aria.json"), encoding="utf-8") as f:
        names = [x["name"] for x in json.load(f)["arrivals"]]
    aria_id = 0x8000 | (names.index("dance-hall-03-23") + 1)
    res["ride"], p3 = E._ride_out(r, out, "md", "DOWN", aria_id)
    print("fusion leg problems", p1 + p2 + p3)
    ho = r.frame()
    r.keys("0x0")
    frames = A.follow(r, out, "aria", ho - 1)
    lit, bad = A.black_until_lit(frames, allow_power_on_white=False)
    ctl = frames[-1] if frames and A.controllable(frames[-1], r) else None
    res["aria"] = {"lit_after": frames[lit]["frame"] - ho if lit is not None else None, "nonblack": bad,
                   "controllable": bool(ctl), "room": ctl["room"] if ctl else None}
    r.keys("RIGHT")
    tok = None
    for _ in range(400):
        r.run(1)
        _, aid, ok = C.read_token(r)
        if ok:
            tok = aid
            break
    res["aria_exit_token"] = None if tok is None else "0x%04X" % tok
    r.keys("0x0")
    b = dict(arr["md-s1-elev-s1"], door_bottom=False)
    res["s1"], p4 = E._arrive(r, out, "s1", b, False)
    res["s1-walk"], p5 = E._walk_and_return(r, "s1", 8)
    print("sector leg problems", p4 + p5)
    res["fail"] = r.fail
finally:
    res["report"] = r.close().get("result")
print(json.dumps(res, indent=1)[:3500])
