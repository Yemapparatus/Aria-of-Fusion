"""Spike (lane G, batch 16): the station's tank spots with a block right above (a canister there stands 16 x 32 with its
top behind that block: the 2026-11-19 decision "Keep it whole"). Every MARS minor location of the bare MARS base: the
clip value of the block above its spot in the room's clipdata (tools/soma_pickups.py room_layer; 0 is air). Prints
the spots whose block above is not air, with Randovania's names where the area, room and block match.

    python3 tools/spikes/station-pictures/low_spots.py
"""
import glob
import json
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fusion_base  # noqa: E402
import projconfig  # noqa: E402
import soma_pickups as SP  # noqa: E402


def names():
    out = {}
    for f in glob.glob(os.path.join(projconfig.ROOT, "ref", "randovania", "randovania", "games", "fusion",
                                    "logic_database", "*.json")):
        d = json.load(open(f))
        for an, a in d.get("areas", {}).items():
            for nn, n in a["nodes"].items():
                ex = n.get("extra", {})
                if n.get("node_type") == "pickup" and "blockx" in ex and "area" in ex:
                    out[(ex["area"], ex["room"], ex["blockx"], ex["blocky"])] = "%s - %s" % (an, nn)
    return out


def main():
    mars = fusion_base.rom("mars")
    arr = struct.unpack_from("<I", mars, 0x087FF004 - 0x08000000)[0] - 0x08000000
    nm = names()
    low = []
    for i in range(103):
        e = mars[arr + 16 * i:arr + 16 * i + 16]
        area, room, x, y = e[0], e[1], e[3], e[4]
        _, _, (w, h, clip) = SP.room_layer(mars, area, room, 0x14)
        above = clip[(y - 1) * w + x] if y > 0 else None
        if above:
            low.append((area, room, x, y, above, nm.get((area, room, x, y), "?")))
    for r in low:
        print("%d/%-3d (%2d, %2d) above 0x%02X  %s" % r)
    print(len(low), "of 103 spots have a block right above")


if __name__ == "__main__":
    main()
