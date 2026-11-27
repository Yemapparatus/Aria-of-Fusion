"""Seeds 1-N of the generator: from each start, the sphere (reach.spheres, as the spoiler's) where each group's first
item is found; means and medians over the seeds.

    python3 tools/spikes/arena-candle/spheres_40.py N OUT.json

Lane D's measurement of batch 14's fill weights (m14-drops.md section 0's table), kept here by lane D2 to measure them
again once the candles take every thing. Spike code: evidence, not the build (CLAUDE.md)."""
import json
import os
import statistics
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from rando.gen import core, data as D  # noqa: E402
from rando.logic.reach import spheres  # noqa: E402

BEAMS = {"Charge Beam", "Wide Beam", "Plasma Beam", "Wave Beam", "Ice Beam"}
GROUPS = {"samus first beam": lambda it: it["hero"] == "samus" and it["name"] in BEAMS,
          "samus Missiles": lambda it: it["name"] == "Missiles",
          "samus Bombs": lambda it: it["name"] == "Bombs",
          "samus Power Bombs": lambda it: it["name"] == "Power Bombs",
          "soma first red soul": lambda it: it["kind"] == "red soul",
          "soma first weapon": lambda it: it["hero"] == "soma" and it["kind"] == "weapon",
          "Malphas": lambda it: it["name"] == "Malphas",
          "Buer": lambda it: it["name"] == "Buer",
          "Hippogryph": lambda it: it["name"] == "Hippogryph",
          "Giant Bat": lambda it: it["name"] == "Giant Bat",
          "Mandragora": lambda it: it["name"] == "Mandragora",
          "Bomber Armor": lambda it: it["name"] == "Bomber Armor"}
n, out = int(sys.argv[1]), sys.argv[2]
data = D.load_dir()
rows = {}
for seed in range(1, n + 1):
    r = core.generate({}, seed, data)
    spec = r.spec
    items = {l["id"]: l["item"] for l in spec["locations"]}
    ids = {l["id"]: l["item"]["id"] for l in spec["locations"]}
    for sh in ("samus", "soma"):
        start = [i["id"] for i in spec["starts"][sh]["items"]]
        sph, ok = spheres(r.world, ids, start_hero=sh, starting=start, swap=spec["settings"]["swap"])
        for g, f in GROUPS.items():
            k = next((k for k, s in enumerate(sph) if any(f(items[l]) for l in s)), None)
            rows.setdefault("%s | %s" % (sh, g), []).append(k)
res = {}
for key, v in rows.items():
    got = [x for x in v if x is not None]
    res[key] = {"mean": round(statistics.mean(got), 2) if got else None,
                "median": statistics.median(got) if got else None, "missing": len(v) - len(got)}
json.dump({"rows": rows, "summary": res}, open(out, "w"), indent=1)
for k, v in sorted(res.items()):
    print("%-34s mean %-6s median %-5s missing %d" % (k, v["mean"], v["median"], v["missing"]))
