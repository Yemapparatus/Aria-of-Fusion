#!/usr/bin/env python3
"""Adversarial spike (test-fusion-bounds): hold a key from power-on through a cold-boot arrival, with the chained test
links (every end linked), and record where Samus goes. Holding the key that walks BACK into the arrival door should
end in a crossing hand-over (token set) or in staying put, never in Fusion's vanilla area connection to the partner
room. Evidence only.

    python3 tools/spikes/test-fusion-bounds/held_keys.py OUT LINKS NAME KEY(in|back) [vanilla|mars]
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
    out, links, name, which = argv[0], argv[1], argv[2], argv[3]
    base = None if len(argv) < 5 or argv[4] == "vanilla" else argv[4]
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    rom = verify_roms.verified_rom("fusion") if not base else __import__("fusion_base").rom(base)
    e = [x for x in fusion_bounds.ends(rom) if x["name"] == name][0]
    arr, _, _ = F.fusion_crossings()
    ids = {(a["area"], a["room"], a["door"]): k for k, a in arr.items()}
    local = ids[(e["area"], e["room"], e["door"])]
    img, _ = C.build_variant("held-%d%s" % (local, C.base_suffix(base)), units="fusion",
                             cold_boot_arrival="fusion:%d" % local, links=links, **C.base_opts(base))
    key = e["walk_in"] if which == "in" else ("LEFT" if e["walk_in"] == "RIGHT" else "RIGHT")
    log = []
    r = C.Runner(img, aos=False)
    try:
        r.keys(key)
        played = False
        for i in range(80):
            r.run(5)
            s = F.sample(r)
            d = {k: s[k] for k in ("frame", "mode", "sub1", "area", "room", "x", "y", "pose", "token")}
            if not log or any(log[-1][k] != d[k] for k in ("mode", "sub1", "area", "room", "pose", "token")):
                log.append(d)
            if s["mode"] == 1 and s["sub1"] == 2:
                played = True
            if played and s["token"] is not None:
                break
        log.append({k: s[k] for k in ("frame", "mode", "sub1", "area", "room", "x", "y", "pose", "token")})
        r.shot(os.path.join(out, "held-%s-%s.png" % (name, which)))
        log.append({"fail": r.fail})
    finally:
        r.close()
    for d in log:
        print(d)
    with open(os.path.join(out, "held-%s-%s.json" % (name, which)), "w") as f:
        json.dump({"end": name, "key": key, "log": log}, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
