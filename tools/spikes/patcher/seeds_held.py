#!/usr/bin/env python3
"""Lane P (R2) evidence: seeds FIRST..LAST (default 1-40, default settings) are composed with the ROMs (the castle's
entity types and flags, the station's MARS tables), so nothing the ROM-free rule misses is lost either.

    python3 tools/spikes/patcher/seeds_held.py [FIRST LAST]

Runs tools/rando/patch/compose.py sources() for each seed on the bare MARS base (its minor and major tables are the
seeded base's; MARS's per-seed writes change only the items) and vanilla Aria. sources() refuses a seed that puts an
item where the image cannot hold it; prints each seed's code, the castle pickups written, the station spots and the
places kept as Aria's own, and any refusal.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import crossings  # noqa: E402
import fusion_base  # noqa: E402
import layout  # noqa: E402
import projconfig  # noqa: E402
from rando.gen import core, data  # noqa: E402
from rando.patch import PatchError, compose  # noqa: E402


def main(argv):
    first, last = (int(argv[0]), int(argv[1])) if len(argv) == 2 else (1, 40)
    cfg, L = projconfig.load(), layout.load()
    fb = fusion_base.rom("mars", cfg, L)
    with open(projconfig.require(cfg, "ARIA_ROM"), "rb") as f:
        aria = f.read()
    d = data.load_dir()
    raw = crossings.load()
    bad = 0
    for seed in range(first, last + 1):
        spec = json.loads(core.generate({}, seed, d).spec_json())
        try:
            _, rep, _, _ = compose.sources(spec, L.raw, raw, fb, aria)
            print("seed %d %s: %d castle pickups written, %d station spots, kept Aria's own %s"
                  % (seed, spec["seed_code"], rep["castle_pickups_written"], rep["station_spots"], rep["kept_aria_own"]),
                  flush=True)
        except PatchError as e:
            bad += 1
            print("seed %d %s: REFUSED: %s" % (seed, spec["seed_code"], e), flush=True)
    print("%d of %d seeds refused" % (bad, last - first + 1))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
