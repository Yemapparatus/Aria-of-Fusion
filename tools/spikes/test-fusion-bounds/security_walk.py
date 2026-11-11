#!/usr/bin/env python3
"""Adversarial spike (test-fusion-bounds): cold-boot arrival at an end (game links), force the security hatch level
(gSecurityHatchLevel 0x0300001C and gEquipment.securityHatchLevel 0x0300131D) to LEVEL after the arrival, then walk
into the room for 600 frames as tools/spikes/fusion-horizontal/walk_on.py does (A and B on a rhythm; at a passage,
UP every 30 frames to unmorph). Records the rooms reached. Evidence only; uses the tracer (write access).

    python3 tools/spikes/test-fusion-bounds/security_walk.py OUT NAME LEVEL [vanilla|mars]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import fusion_crossing as F  # noqa: E402
import fusion_bounds  # noqa: E402
import sram_trace  # noqa: E402
import verify_roms  # noqa: E402


def main(argv):
    out, name, level = argv[0], argv[1], int(argv[2])
    base = None if len(argv) < 4 or argv[3] == "vanilla" else argv[3]
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    rom = verify_roms.verified_rom("fusion") if not base else __import__("fusion_base").rom(base)
    e = [x for x in fusion_bounds.ends(rom) if x["name"] == name][0]
    arr, _, _ = F.fusion_crossings()
    ids = {(a["area"], a["room"], a["door"]): k for k, a in arr.items()}
    local = ids[(e["area"], e["room"], e["door"])]
    img, _ = C.build_variant("sec-%d%s" % (local, C.base_suffix(base)), units="fusion",
                             cold_boot_arrival="fusion:%d" % local, **C.base_opts(base))
    t = sram_trace.Tracer(img, os.path.join(out, "scratch"), timeout=55)
    rooms, res = [], {}
    try:
        t.run(60)
        res["security_at_arrival"] = [t.read(0x0300001C, 8), t.read(0x0300131D, 8)]
        t.write(0x0300001C, 8, level)
        t.write(0x0300131D, 8, level)
        for i in range(60):
            k = e["walk_in"] + {0: "+B", 1: "+A", 2: "+A", 3: "+UP"}.get(i % 6, "")
            t.keys(k)
            t.run(10)
            s = F.sample(t)
            if not rooms or rooms[-1] != (s["area"], s["room"]):
                rooms.append((s["area"], s["room"]))
        s = F.sample(t)
        res.update({"rooms": rooms, "final": {k: s[k] for k in ("area", "room", "x", "y", "pose", "energy")},
                    "security_end": [t.read(0x0300001C, 8), t.read(0x0300131D, 8)]})
        t.shot(os.path.join(out, "sec-%s-%d.png" % (name, level)))
    finally:
        t.close()
    print(name, level, res)
    with open(os.path.join(out, "sec-%s-%d.json" % (name, level)), "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
