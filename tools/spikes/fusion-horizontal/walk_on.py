#!/usr/bin/env python3
"""Spike (docs/design/m2-boundaries-fusion.md): what a fresh Samus can do from each horizontal end. For every end,
cold-boot into it (--units fusion, game links) and hold the key that walks into the room for 600 frames, pressing A
(jump) for 20 frames and B (shoot, opens hatches) for 10 frames out of every 60. At a one-block passage
(arrival as a morph ball) it then presses UP twice (unmorph) and walks on for 300 more frames. Records every room she reaches and where she ends; screenshots the end.
Evidence only, not a check.

    python3 tools/spikes/fusion-horizontal/walk_on.py OUT [vanilla|mars] [name,name...]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import fusion_crossing as F  # noqa: E402
import fusion_bounds  # noqa: E402
import verify_roms  # noqa: E402


def main(argv):
    out = argv[0]
    base = None if len(argv) < 2 or argv[1] == "vanilla" else argv[1]
    names = argv[2].split(",") if len(argv) > 2 else None
    C.set_out(out)
    if base:
        import fusion_base
        rom = fusion_base.rom(base)
    else:
        rom = verify_roms.verified_rom("fusion")
    arr, _, _ = F.fusion_crossings()
    ids = {(a["area"], a["room"], a["door"]): k for k, a in arr.items()}
    res = {}
    for e in fusion_bounds.ends(rom):
        if names and e["name"] not in names:
            continue
        local = ids[(e["area"], e["room"], e["door"])]
        img, _ = C.build_variant("walk-%d%s" % (local, C.base_suffix(base)), units="fusion",
                                 cold_boot_arrival="fusion:%d" % local, **C.base_opts(base))
        r = C.Runner(img, aos=False)
        rooms, xs = [], []
        try:
            r.run(40)
            for i in range(600 // 10):
                k = e["walk_in"] + {0: "+B", 1: "+A", 2: "+A"}.get(i % 6, "")
                r.keys(k)
                r.run(10)
                s = F.sample(r)
                key = (s["area"], s["room"])
                if not rooms or rooms[-1] != key:
                    rooms.append(key)
                xs.append(s["x"])
            r.shot(os.path.join(out, "walk-%s.png" % e["name"]))
            s = F.sample(r)
            unmorph = None
            if e["kind"] == "passage":
                # out of the tunnel? press UP twice (unmorph, then stand), then walk on for 300 more frames
                for _ in range(2):
                    r.keys("UP")
                    r.run(4)
                    r.keys("none")
                    r.run(20)
                unmorph = F.sample(r)["pose"]
                for i in range(300 // 10):
                    r.keys(e["walk_in"] + {0: "+B", 1: "+A", 2: "+A"}.get(i % 6, ""))
                    r.run(10)
                    s2 = F.sample(r)
                    if rooms[-1] != (s2["area"], s2["room"]):
                        rooms.append((s2["area"], s2["room"]))
                    xs.append(s2["x"])
                r.shot(os.path.join(out, "walk-%s-after-up.png" % e["name"]))
                s = F.sample(r)
            res[e["name"]] = {"rooms": rooms, "final": {k: s[k] for k in ("area", "room", "x", "y", "pose", "energy")},
                              "x_min": min(xs), "x_max": max(xs), "fail": r.fail,
                              "pose_after_up": unmorph}
        finally:
            r.close()
        print(e["name"], res[e["name"]])
    with open(os.path.join(out, "walk_on%s.json" % C.base_suffix(base)), "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
