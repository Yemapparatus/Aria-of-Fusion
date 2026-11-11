#!/usr/bin/env python3
"""Tester spike: three crossings in each of several generated worlds (build/test-world-links/seeds/sN.json).

    python3 tools/spikes/test-world-links/cross3.py SEED [SEED...]

Per seed: (1) cold boot at a Fusion walk-left tube arrival, hold LEFT; (2) cold boot at an Aria transition room's
right-door arrival, hold LEFT through the room's LEFT door (the far door: shows where the castle sector went);
(3) cold boot at an Aria right-door arrival whose right end is linked to a Fusion elevator, hold RIGHT.
Pass = the pending-arrival token names the arrival the links give that exit, then the engine's area/room (Fusion)
or room header + sector/room bytes (Aria) match that arrival record. Results build/test-world-links/emu/.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "emu_checks")); sys.path.insert(0, HERE)
import projconfig
from emu_checks import _common as C
import crossings, indep

TOKEN = 0x03007FF4
F_AREA, F_ROOM = 0x0300002C, 0x0300002D
A_SECTOR, A_ROOM = 0x0200009E, 0x0200009F


def plan(links, ends, ex, arr):
    tgt = {l["exit"]: l["arrival"] for l in links}
    rev_ex = {}
    for n, k in ex.items(): rev_ex.setdefault(k, n)
    rev_arr = {}
    for n, k in arr.items(): rev_arr.setdefault(k, n)
    runs = []
    # 1 fusion tube out left
    for n, k in sorted(ex.items()):
        if k[0] == "F" and ends[k]["kind"] == "tube" and ends[k]["out"] == "left" and n in tgt:
            runs.append(("f-tube", "fusion:" + rev_arr[k].split("/")[1], "LEFT", n)); break
    # 2 aria: arrive at right door (walking left), walk out the left door
    for n, k in sorted(ex.items()):
        if k[0] == "A" and k[2] == "left" and n in tgt and indep.ends_ok(k):
            rk = ("A", k[1], "right")
            if rk in rev_arr and n == indep.FIRST[k]:
                runs.append(("a-far", "aria:" + rev_arr[rk].split("/")[1], "LEFT", n)); break
    # 3 aria right end linked to a fusion elevator
    for n, k in sorted(ex.items()):
        if k[0] == "A" and k[2] == "right" and n in tgt and n == indep.FIRST[k]:
            y = arr[tgt[n]]
            if ends[y]["kind"] == "elev":
                runs.append(("a-elev", "aria:" + rev_arr[k].split("/")[1], "RIGHT", n)); break
    return runs, tgt


def one(tag, cold, key, exn, linksf, tgt, recs, ids, out):
    want = tgt[exn]
    img, _ = C.build_variant(tag, links=linksf, cold_boot_arrival=cold)
    r = C.Runner(img, aos=False)
    a = {"cold": cold, "key": key, "exit": exn, "want": want, "want_id": "0x%04X" % ids[want]}
    try:
        if cold.startswith("aria:"):
            r.until(600, C.A_MENU, 8, "==", 1); r.run(5)
        else:
            r.run(60)
        r.keys(key)
        seen = None
        for _ in range(500):
            r.run(1)
            if ((r.read(TOKEN) & 0xFFFFFF) >> 8) & 0xFFFF == ids[want]:
                seen = r.frame(); break
        a["token_frame"] = seen
        r.keys("0x0")
        got = exp = None; reached = None
        if seen:
            rec = recs[want]
            for _ in range(60):
                r.run(10)
                if want.startswith("fusion/"):
                    got = [r.read(F_AREA, 8), r.read(F_ROOM, 8)]; exp = [int(rec["area"]), int(rec["room"])]
                else:
                    got = ["0x%08X" % r.read(C.A_ROOM), r.read(A_SECTOR, 8), r.read(A_ROOM, 8)]
                    exp = ["0x%08X" % C.layout.load().to_combined("aria", int(rec["room"], 0)),
                           int(rec["cur_sector"]), int(rec["cur_room"])]
                if got == exp:
                    reached = r.frame(); break
            r.run(90)
            r.shot(os.path.join(out, tag + "-end.png"))
        a.update(got=got, expected=exp, reached_frame=reached, fail=r.fail)
        a["ok"] = bool(seen) and bool(reached) and not r.fail
    finally:
        rep = r.close()
        a["runner"] = rep.get("result") if isinstance(rep, dict) else str(rep)
    return a


def main(seeds):
    out = os.path.join(projconfig.BUILD, "test-world-links", "emu")
    C.set_out(out); os.makedirs(out, exist_ok=True)
    ends, ex, arr, fe = indep.load()
    indep.FIRST = fe
    res = {}
    for s in seeds:
        linksf = os.path.join("build", "test-world-links", "seeds", "s%s.json" % s)
        raw = crossings.load(links=linksf)
        model = crossings.resolve(raw, C.layout.load())
        recs = {"%s/%s" % (e, a["name"]): a for e in ("fusion", "aria") for a in raw[e]["arrivals"]}
        ids = {"%s/%s" % (e, a["name"]): a["id"] for e in ("fusion", "aria") for a in model[e]["arrivals"]}
        runs, tgt = plan(json.load(open(os.path.join(projconfig.ROOT, linksf)))["links"], ends, ex, arr)
        for tag, cold, key, exn in runs:
            t = "s%s-%s" % (s, tag)
            res[t] = one(t, cold, key, exn, linksf, tgt, recs, ids, out)
            print(t, json.dumps({k: v for k, v in res[t].items() if k != "runner"}, default=str), flush=True)
    with open(os.path.join(out, "summary.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return 0 if all(v["ok"] for v in res.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
