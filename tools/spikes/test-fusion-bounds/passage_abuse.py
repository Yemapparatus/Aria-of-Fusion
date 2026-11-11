#!/usr/bin/env python3
"""Adversarial spike (test-fusion-bounds): a fresh passage arrival in morph-ball form without the Morph Ball item.
For one passage end: idle 600 frames; UP inside the tunnel; START (pause) and back; roll out, unmorph, then try to get
back into the tunnel (DOWN, DOWN+walk) and reach the exit door. Evidence only.

    python3 tools/spikes/test-fusion-bounds/passage_abuse.py OUT NAME [vanilla|mars]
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

MISC = 0x0300131C   # gEquipment.suitMiscStatus (mf linker.ld gEquipment 0x03001310 + 0x0C)


def snap(r, log, tag):
    s = F.sample(r)
    d = {k: s[k] for k in ("mode", "sub1", "area", "room", "x", "y", "pose", "token")}
    d["misc"] = r.read(MISC, 8)
    d["tag"] = tag
    log.append(d)
    print(d)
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
    img, _ = C.build_variant("abuse-%d%s" % (local, C.base_suffix(base)), units="fusion",
                             cold_boot_arrival="fusion:%d" % local, **C.base_opts(base))
    wi = e["walk_in"]
    back = "LEFT" if wi == "RIGHT" else "RIGHT"
    log = []
    r = C.Runner(img, aos=False)
    try:
        r.run(60)
        snap(r, log, "arrived")
        r.run(600)
        snap(r, log, "idle600")
        r.shot(os.path.join(out, "%s-idle.png" % name))
        r.keys("UP"); r.run(4); r.keys("none"); r.run(30)
        snap(r, log, "up-in-tunnel")
        r.keys("START"); r.run(4); r.keys("none"); r.run(90)
        snap(r, log, "paused")
        r.shot(os.path.join(out, "%s-pause.png" % name))
        r.keys("START"); r.run(4); r.keys("none"); r.run(90)
        snap(r, log, "unpaused")
        r.keys(wi); r.run(16); r.keys("none"); r.run(20)
        snap(r, log, "rolled-16")
        # roll on, pressing UP every 30 frames, until she unmorphs (max 900 frames)
        for i in range(30):
            r.keys(wi); r.run(26); r.keys("UP"); r.run(4); r.keys("none"); r.run(10)
            if F.sample(r)["pose"] != 13:
                break
        r.run(30)
        snap(r, log, "out-unmorphed")
        r.shot(os.path.join(out, "%s-out.png" % name))
        # try to morph again: DOWN twice
        for _ in range(3):
            r.keys("DOWN"); r.run(4); r.keys("none"); r.run(15)
        snap(r, log, "down-x3")
        # walk back toward the exit door for 240 frames
        r.keys(back); r.run(400); r.keys("none"); r.run(5)
        snap(r, log, "walk-back-400")
        r.keys(back + "+DOWN"); r.run(120); r.keys("none"); r.run(5)
        snap(r, log, "walk-back-down")
        r.shot(os.path.join(out, "%s-back.png" % name))
        for _ in range(3):
            r.keys("UP"); r.run(4); r.keys("none"); r.run(20)
        snap(r, log, "final-up")
        r.keys(wi + "+A"); r.run(200); r.keys("none"); r.run(5)
        snap(r, log, "final-walk-in-jump")
        r.keys(back + "+A"); r.run(200); r.keys("none"); r.run(5)
        snap(r, log, "final-back-jump")
        r.shot(os.path.join(out, "%s-final.png" % name))
        log.append({"fail": r.fail})
    finally:
        r.close()
    with open(os.path.join(out, "%s.json" % name), "w") as f:
        json.dump({"end": e["name"], "walk_in": wi, "log": log}, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
