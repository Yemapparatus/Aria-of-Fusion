#!/usr/bin/env python3
"""Spike (docs/design/m2-boundary-facts.md): cold-boot a fresh Samus (vanilla base, no items) into one Fusion
arrival and play a scripted key sequence, logging every room reached. Evidence only, not a check.

    python3 tools/spikes/bounds-facts/walk.py OUT ARRIVAL_NAME '[["LEFT",40],["UP",8],...]'

A step's keys may end in "*" to add B (shoot) every 6th and A (jump) on 2 of every 6 10-frame slices.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import fusion_crossing as F  # noqa: E402


def main(argv):
    out, name, seq = argv[0], argv[1], json.loads(argv[2])
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    arr, _, _ = F.fusion_crossings()
    local = [k for k, a in arr.items() if a.get("name") == name]
    assert local, "no arrival named " + name
    img, _ = C.build_variant("walk-" + name, units="fusion", cold_boot_arrival="fusion:%d" % local[0])
    r = C.Runner(img, aos=False)
    log, rooms = [], []
    try:
        r.run(45)
        for i, (keys, n) in enumerate(seq):
            spice = keys.endswith("*")
            keys = keys.rstrip("*")
            for j in range(max(1, n // 10)):
                k = keys + ({0: "+B", 1: "+A", 2: "+A"}.get(j % 6, "") if spice else "")
                r.keys(k)
                r.run(min(10, n))
                s = F.sample(r)
                if not rooms or rooms[-1] != [s["area"], s["room"]]:
                    rooms.append([s["area"], s["room"]])
            s = F.sample(r)
            s["step"] = "%s x%d" % (keys, n)
            log.append({k: s[k] for k in ("step", "area", "room", "x", "y", "pose", "energy", "frame")})
            print(log[-1], flush=True)
            if i % 3 == 2:
                r.shot(os.path.join(out, "step%02d.png" % i))
        r.keys("none")
        r.shot(os.path.join(out, "final.png"))
    finally:
        r.close()
    json.dump({"arrival": name, "rooms": rooms, "log": log, "fail": r.fail}, open(os.path.join(out, "walk.json"), "w"),
              indent=1)
    print("rooms", rooms, "fail", r.fail)


if __name__ == "__main__":
    main(sys.argv[1:])
