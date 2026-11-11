#!/usr/bin/env python3
"""Spike (docs/design/m2-world-links.md): two real crossings through crossings/links-world.json.

    python3 tools/spikes/world-links/world_cross.py [LINKS_FILE [RUN...]]    # runs A B C D (default all)

A: power-on into aria/dance-hall-03-23, hold RIGHT through its door 1: the token must name the arrival that the world
   links give that exit, and Fusion must reach that arrival's area and room.
C: power-on into aria/dance-hall-03-23, hold LEFT through its door 0 (whatever the links give it; seed 1: an elevator).
D: power-on into aria/bound-00-34-right, hold LEFT through its left door (seed 1: an Aria-to-Aria link).
B: power-on into fusion/s1-west-tube, hold LEFT through the tube: the token must name the linked arrival, and Aria
   must reach that arrival's current-sector and current-room bytes.
Images and results under build/world-links/spike/. About 10 s of emulation each.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "emu_checks"))
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
import crossings  # noqa: E402

TOKEN = 0x03007FF4
A_MENU = C.A_MENU
F_AREA, F_ROOM, F_MODE, F_SUB1 = 0x0300002C, 0x0300002D, 0x03000BDE, 0x03000BE0
A_SECTOR, A_ROOM = 0x0200009E, 0x0200009F


def token_id(r):
    w = r.read(TOKEN) & 0xFFFFFF
    return (w >> 8) & 0xFFFF


RUNS = [("A", "aria:dance-hall-03-23", "RIGHT", "aria/dance-hall-03-23"),
        ("B", "fusion:s1-west-tube", "LEFT", "fusion/s1-west-tube"),
        ("C", "aria:dance-hall-03-23", "LEFT", "aria/dance-hall-03-23-west"),
        ("D", "aria:bound-00-34-right", "LEFT", "aria/bound-00-34-left")]


def run(tag, cold, key, ex, links, out, tgt, recs, ids):
    want = tgt.get(ex)
    img, _ = C.build_variant("wl-" + tag, links=links, cold_boot_arrival=cold)
    r = C.Runner(img, aos=False)
    a = {"exit": ex, "linked_arrival": want, "want_id": "0x%04X" % ids[want] if want else None}
    try:
        if cold.startswith("aria:"):
            a["controllable"] = r.until(600, A_MENU, 8, "==", 1)[0]
            r.run(5)
        else:
            r.run(60)
        r.keys(key)
        seen = None
        for _ in range(400):
            r.run(1)
            if want and token_id(r) == ids[want]:
                seen = r.frame()
                break
        a["token_frame"] = seen
        r.keys("0x0")
        if seen:
            rec = recs[want]
            reached = None
            for _ in range(60):
                r.run(10)
                if want.startswith("fusion/"):
                    got = [r.read(F_AREA, 8), r.read(F_ROOM, 8)]
                    exp = [int(rec["area"]), int(rec["room"])]
                else:
                    # the room header pointer (0x02000088, an image address) and the current sector/room bytes
                    got = ["0x%08X" % r.read(C.A_ROOM), r.read(A_SECTOR, 8), r.read(A_ROOM, 8)]
                    exp = ["0x%08X" % C.layout.load().to_combined("aria", int(rec["room"], 0)),
                           int(rec["cur_sector"]), int(rec["cur_room"])]
                if got == exp:
                    reached = r.frame()
                    break
            r.run(120)
            a["got"], a["expected"], a["reached_frame"] = got, exp, reached
            a["fusion_mode_sub1"] = [r.read(F_MODE, 16), r.read(F_SUB1, 16)]
            r.shot(os.path.join(out, "%s-end.png" % tag))
        a["ok"] = bool(seen) and bool(a.get("reached_frame")) and not r.fail
        a["fail"] = r.fail
    finally:
        a["report"] = r.close().get("result")
    return a


def main(argv):
    links = argv[0] if argv else "crossings/links-world.json"
    out = os.path.join(projconfig.BUILD, "world-links", "spike")
    C.set_out(out)
    raw = crossings.load(links=links)
    model = crossings.resolve(raw, C.layout.load())
    tgt = {l["exit"]: l["arrival"] for l in model["links"]}
    recs = {"%s/%s" % (e, a["name"]): a for e in ("fusion", "aria") for a in raw[e]["arrivals"]}
    ids = {"%s/%s" % (e, a["name"]): a["id"] for e in ("fusion", "aria") for a in model[e]["arrivals"]}
    res = {}

    only = set(argv[1:])
    for tag, cold, key, ex in RUNS:
        if only and tag not in only:
            continue
        res[tag] = run(tag, cold, key, ex, links, out, tgt, recs, ids)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "summary-%s.json" % os.path.basename(links).split(".")[0]), "w") as f:
        json.dump(res, f, indent=1, default=str)
    print(json.dumps({k: {kk: v[kk] for kk in v if kk != "report"} for k, v in res.items()}, indent=1, default=str))
    return 0 if all(v["ok"] for v in res.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
