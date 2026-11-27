#!/usr/bin/env python3
"""Lane D2, batch 14: what the castle's three candles hold in seeds FIRST..LAST (default 1-40, default settings), and
that every one of those seeds composes with the ROMs (tools/rando/patch/compose.py sources(): none refused, the
candles' rows in the castle's table and their entity writes), as tools/spikes/patcher/seeds_held.py composes them.

    python3 tools/spikes/arena-candle/candles_40.py [FIRST LAST]

Prints one line a seed (its code and the three candles' things) and a summary: the candles' things by kind, split
into Aria's things (the room entity holds them) and the castle table's (Samus's, keycards, Metroids, the charged
swing). Spike code: evidence, not the build (CLAUDE.md)."""
import collections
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


def table_thing(it):
    return it["hero"] == "samus" or bool(it.get("mars")) or it["kind"] == "special"


def main(argv):
    first, last = (int(argv[0]), int(argv[1])) if len(argv) == 2 else (1, 40)
    cfg, L = projconfig.load(), layout.load()
    fb = fusion_base.rom("mars", cfg, L)
    with open(projconfig.require(cfg, "ARIA_ROM"), "rb") as f:
        aria = f.read()
    d, raw = data.load_dir(), crossings.load()
    kinds, refused = collections.Counter(), []
    for seed in range(first, last + 1):
        spec = json.loads(core.generate({}, seed, d).spec_json())
        at = {loc["id"]: loc["item"] for loc in spec["locations"] if loc["id"] in compose.CANDLE_FLAGS}
        try:
            _, rep, _, writes = compose.sources(spec, L.raw, raw, fb, aria)
        except PatchError as e:
            refused.append((seed, str(e)))
            print("seed %d %s: REFUSED %s" % (seed, spec["seed_code"], e))
            continue
        for it in at.values():
            kinds[("table" if table_thing(it) else "aria", it["hero"], it["kind"])] += 1
        print("seed %d %s: %s" % (seed, spec["seed_code"], "; ".join("%s %s (%s)" % (lid[-7:], it["name"], it["kind"])
                                                                    for lid, it in sorted(at.items()))))
    print(json.dumps({"seeds": [first, last], "refused": refused,
                      "candle_things": {" / ".join(k): n for k, n in sorted(kinds.items())},
                      "table_things": sum(n for k, n in kinds.items() if k[0] == "table"),
                      "aria_things": sum(n for k, n in kinds.items() if k[0] == "aria")}, indent=1))
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
