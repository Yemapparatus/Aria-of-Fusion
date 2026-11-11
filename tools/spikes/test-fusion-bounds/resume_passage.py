#!/usr/bin/env python3
"""Adversarial spike (test-fusion-bounds): a RESUMED arrival at a horizontal end. Image: cold-boot arrival at the end
and AOF_FUSION_TEST_EXIT_TARGET = the same end, so walking back into its door crosses Fusion -> Fusion and the second
arrival is resumed from the live copy. Records Samus's state at both arrivals. Evidence only.

    python3 tools/spikes/test-fusion-bounds/resume_passage.py OUT NAME [vanilla|mars]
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

KEYS = ("frame", "mode", "sub1", "area", "room", "door", "x", "y", "pose", "dir", "energy", "token")


def st(r):
    s = F.sample(r)
    d = {k: s[k] for k in KEYS}
    d["misc"] = r.read(0x0300131C, 8)
    return d


def main(argv):
    out, name = argv[0], argv[1]
    base = None if len(argv) < 3 or argv[2] == "vanilla" else argv[2]
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    rom = verify_roms.verified_rom("fusion") if not base else __import__("fusion_base").rom(base)
    e = [x for x in fusion_bounds.ends(rom) if x["name"] == name][0]
    arr, _, _ = F.fusion_crossings()
    ids = {(a["area"], a["room"], a["door"]): k for k, a in arr.items()}
    local = ids[(e["area"], e["room"], e["door"])]
    img, _ = C.build_variant("resume-%d%s" % (local, C.base_suffix(base)), units="fusion",
                             cold_boot_arrival="fusion:%d" % local,
                             defines={"AOF_FUSION_TEST_EXIT_TARGET": local}, **C.base_opts(base))
    back = "LEFT" if e["walk_in"] == "RIGHT" else "RIGHT"
    log = {}
    r = C.Runner(img, aos=False)
    try:
        r.run(80)
        log["fresh"] = st(r)
        r.shot(os.path.join(out, "%s-fresh.png" % name))
        r.keys(back)
        played_out = False
        for i in range(80):
            r.run(5)
            s = st(r)
            if s["mode"] != 1 and not played_out:
                played_out = True
                r.keys("none")
                log["left_at"] = s
            if played_out and s["mode"] == 1 and s["sub1"] == 2:
                break
        r.keys("none")
        r.run(20)
        log["resumed"] = st(r)
        r.shot(os.path.join(out, "%s-resumed.png" % name))
        r.keys(e["walk_in"]); r.run(30); r.keys("none"); r.run(5)
        log["resumed_moved"] = st(r)
        r.run(600)
        log["resumed_idle600"] = st(r)
        log["fail"] = r.fail
    finally:
        r.close()
    for k, v in log.items():
        print(k, v)
    with open(os.path.join(out, "resume-%s.json" % name), "w") as f:
        json.dump(log, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
