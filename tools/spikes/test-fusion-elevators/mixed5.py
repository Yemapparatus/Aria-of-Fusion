"""Tester (test-fusion-elevators): the mixed form, five times each way. usage: mixed5.py ELEV_END ARIA_ARRIVAL N KEY
Links: fusion/ELEV_END exit -> aria/ARIA_ARRIVAL, aria/ARIA_ARRIVAL exit -> fusion/ELEV_END. Power on into ELEV_END.
Each round: ride out of the elevator into the castle, walk RIGHT through the castle door back into the elevator.
Counts, per crossing, frames from the exit start (Fusion: crossing state set; Aria: the frame RIGHT was pressed after
control) to the first lit frame, and to control. Output build/test-fusion-elevators/mixed5/<end>-<aria>/."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa
from emu_checks import aria_crossing as A  # noqa
from emu_checks import fusion_elevator as E  # noqa
end, aria, n, key = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
C.set_out(os.path.join(C.projconfig.BUILD, "test-fusion-elevators"))
out = C.out_dir("mixed5/%s-%s" % (end, aria))
arr, _ = E._ends()
links = os.path.join(out, "links.json")
json.dump({"links": [{"exit": "fusion/" + end, "arrival": "aria/" + aria},
                     {"exit": "aria/" + aria, "arrival": "fusion/" + end}]}, open(links, "w"))
img, _ = C.build_variant("mixed5-%s-%s" % (end, aria), units="all", links=links,
                         cold_boot_arrival="fusion:%d" % arr[end]["id"])
names = [x["name"] for x in json.load(open(os.path.join(C.projconfig.ROOT, "crossings", "aria.json")))["arrivals"]]
aria_id = 0x8000 | (names.index(aria) + 1)
a = dict(arr[end], door_bottom=arr[end]["area"] == 0)
res = {"rounds": []}
r = C.Runner(img, aos=False)
try:
    r0, p = E._arrive(r, out, "f0", a, True)
    res["first"] = [r0, p]
    for k in range(n):
        rd = {}
        res["rounds"].append(rd)
        rd["walk"], p = E._walk_and_return(r, "f%d" % k, 30 if a["area"] == 0 else 8)
        rd["ride"], p2 = E._ride_out(r, out, "f%d" % k, key, aria_id)
        p = p + p2
        rd["ride_problems"] = p
        if p:
            break
        ho = r.frame()
        frames = A.follow(r, out, "a%d" % k, ho - 1)
        lit, bad = A.black_until_lit(frames, allow_power_on_white=False)
        ctl = bool(frames) and A.controllable(frames[-1], r)
        x2h = rd["ride"]["frames_exit_to_handover"]
        rd["to_aria"] = {"exit_to_lit": (x2h + frames[lit]["frame"] - ho) if lit is not None else None,
                         "exit_to_control": x2h + frames[-1]["frame"] - ho if ctl else None, "nonblack": bad[:5]}
        if not ctl:
            break
        t0 = r.frame()
        r.keys("RIGHT")
        tok = None
        for _ in range(400):
            r.run(1)
            _, aid, ok = C.read_token(r)
            if ok:
                tok = aid; break
        r.keys("0x0")
        rd["aria_walk_frames"] = r.frame() - t0
        rd["aria_token"] = None if tok is None else "0x%04X" % tok
        if tok is None:
            break
        fa, p = E._arrive(r, out, "f%d" % (k + 1), a, False)
        rd["to_fusion"] = fa["frames_after_kernel_entry"]
        rd["to_fusion_problems"] = p
        if p:
            break
    res["fail"] = r.fail
finally:
    res["report"] = r.close().get("result")
json.dump(res, open(os.path.join(out, "res.json"), "w"), indent=0)
for k, rd in enumerate(res["rounds"]):
    print(k, rd.get("ride", {}).get("frames_exit_to_handover"), rd.get("ride_problems"), rd.get("to_aria"),
          rd.get("aria_walk_frames"), rd.get("aria_token"), rd.get("to_fusion"), rd.get("to_fusion_problems"))
print("first", res["first"][1], "fail", res["fail"], res["report"])
