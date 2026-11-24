#!/usr/bin/env python3
"""The compass writer over many seeds on a real image (docs/design/m15-compass.md 2.2): for seeds FIRST..LAST of the
generator (default settings), the writer's lists from IMAGE (a built image on the MARS base with the relocated Aria,
e.g. one of the compass check's) must place every counted location, and agree in total with the SeedSpec's list.
Prints each seed's per-area counts and the largest area.

    python3 tools/spikes/compass/seeds.py IMAGE [FIRST [LAST]]
"""
import json
import os
import sys

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, TOOLS)
from rando.gen import core, data as D  # noqa: E402
from rando.patch import compass as CW  # noqa: E402


def main(argv):
    img = bytearray(open(argv[1], "rb").read())
    first = int(argv[2]) if len(argv) > 2 else 1
    last = int(argv[3]) if len(argv) > 3 else first + 19
    with open(os.path.join(TOOLS, "..", "layout.json"), encoding="utf-8") as f:
        lay = json.load(f)
    data, worst, bad = D.load_dir(), 0, []
    for n in range(first, last + 1):
        spec = core.generate({}, n, data).spec
        try:
            castle, station, split = CW.lists(spec, lambda: CW._Image(img, lay))
        except CW.PatchError as e:
            bad.append((n, str(e)))
            print("seed %d: refused: %s" % (n, e))
            continue
        total = sum(map(len, castle.values())) + sum(map(len, station.values()))
        if total != len(spec["compass"]["locations"]):
            bad.append((n, "total %d of %d" % (total, len(spec["compass"]["locations"]))))
        worst = max([worst] + [len(v) for v in list(castle.values()) + list(station.values())])
        print("seed %d: %d counted; castle %s; station %s" % (
            n, total, {k: len(v) for k, v in sorted(castle.items())}, {k: len(v) for k, v in sorted(station.items())}))
    print("largest area: %d; problems: %s" % (worst, bad or "none"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
