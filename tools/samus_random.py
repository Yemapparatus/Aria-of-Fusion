#!/usr/bin/env python3
"""A randomized seed of the Samus playtest mode: her upgrades and tanks shuffled over the castle's 115 room pickups,
logically beatable by Fuse's own item logic with Samus's equivalents (the lead, 2026-11-17; docs/design/m7-samus-mode.md
10).

    python3 tools/samus_random.py SEED [OUT]   # write seeds/samus-random-SEED.json (or OUT); prints the check

The logic is Fuse's normal requirement file (third_party/fuse-logic/, copied with the lead's permission), read with
each Aria ability token given what does that job for Samus (EQUIV below; the Samus mode's own mapping,
m7-samus-mode.md 3). Fuse's 118 locations are matched to the castle's pickups by their room entity record; a pickup
Fuse has no entry for takes only a non-progression item. The fill is an assumed fill (each progression item goes to a
place reachable with every progression item not yet placed), then the rest at random; then a sweep from nothing must
collect every progression item and reach Graham. The Chaotic Realm's and Graham's own spots (Fuse's `dracula`,
`julius`, `chaos`) take no progression item. The 08-00 canister's own soul (`soul: true`) stays with that spot.
"""
import json
import os
import random
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projconfig  # noqa: E402
import samus_pickups as SP  # noqa: E402

LOGIC = os.path.join(projconfig.ROOT, "third_party", "fuse-logic")

# Aria's progression tokens (Fuse's hex ids) and what does each job for Samus. None: nothing needed (her own moves do
# it); False: never (she has no equivalent, so only another way counts).
EQUIV = {
    "601": None,              # Flying Armor (float): her jump clears what float carries Soma over (m7 3)
    "602": "Space Jump",      # Giant Bat (flight)
    "603": "Speed Booster",   # Black Panther (dash), as m7 3
    "612": "Speed Booster", "613": "Speed Booster", "614": "Speed Booster",   # rush souls: the dash through
    "701": None,              # Undine: without the Gravity Suit she floats on water already (m7 3)
    "702": "Gravity Suit",    # Skula: moving under water, as m7 3
    "801": None,              # Gravekeeper (back-dash): no gate for her (m7 3)
    "802": "Morph Ball",      # Skeleton Blaze (slide): low passages, as m7 3
    "803": "Hi-Jump",         # Malphas (double jump): higher ledges, as m7 3
    "804": False,             # Kicker Skeleton: none (its gate also opens with hippogryph)
    "805": "Space Jump",      # Hippogryph (high jump), as m7 3
    "806": "Ice Beam",        # Galamoth (time stop), as m7 3
    "21a": None, "21b": None, "21c": None,   # the Ancient Books: hints only
    "dracula_bullet": None, "dracula_guardian": None, "dracula_enchanted": None,   # the ending's souls, not pickups
}
PROGRESSION = ["Hi-Jump", "Morph Ball", "Space Jump", "Speed Booster", "Gravity Suit", "Ice Beam"]
NO_PROGRESSION_AREAS = ("dracula", "julius", "chaos")
GOAL = "dracula"


def load_logic():
    defs, items = {}, {}
    for line in open(os.path.join(LOGIC, "logic-defs-b.txt")):
        line = line.strip()
        if not line or line.startswith(".prefer"):
            continue
        if line.startswith(".def "):
            _, name, expr = line.split(None, 2)
            defs[name] = expr
        else:
            key, expr = line.split(None, 1)
            items[key] = expr
    return defs, items


def evaluate(expr, defs, have, seen=()):
    """Fuse's form: alternatives joined by |, each a & of terms; a term is *, a hex token or a defined name."""
    for alt in expr.split("|"):
        ok = True
        for term in alt.split("&"):
            term = term.strip()
            if term == "*" or term == "":
                continue
            if term in defs:
                if term in seen or not evaluate(defs[term], defs, have, seen + (term,)):
                    ok = False
                    break
                continue
            e = EQUIV.get(term, False) if term in EQUIV else False
            if e is False or (e is not None and e not in have):
                ok = False
                break
        if ok:
            return True
    return False


def spots():
    """The castle's pickups (samus_pickups' rows) with their room entity record address."""
    import aria_doors
    A = aria_doors.Aria()
    out = []
    for (sec, rm), hdr in sorted(A.rooms().items()):
        p, n = A.w(hdr + 0x14), 0
        while p and struct.unpack_from("<h", A.b, p - 0x08000000)[0] != 0x7FFF and n < 300:
            if A.b[p - 0x08000000 + 5] == 4:
                out.append({"room": "%02d-%02d" % (sec, rm), "x": struct.unpack_from("<h", A.b, p - 0x08000000)[0],
                            "y": struct.unpack_from("<h", A.b, p - 0x08000000 + 2)[0], "entity": p})
            p += 12
            n += 1
    return out


def reachable(locs, defs, have):
    return [i for i, l in enumerate(locs) if l["req"] is not None and evaluate(l["req"], defs, have)]


def sweep(locs, defs, placed):
    have = set()
    while True:
        got = {placed[i] for i in reachable(locs, defs, have) if placed.get(i) in PROGRESSION} - have
        if not got:
            return have
        have |= got


def generate(seed):
    defs, items = load_logic()
    fuse = json.load(open(os.path.join(LOGIC, "items.json")))["items"]
    by_entity = {int(v["entity"], 16): k for k, v in fuse.items()}
    base = SP.load()                                        # the approved seed: its rows and item pool
    pos = {(s["room"], s["x"], s["y"]): s for s in spots()}
    locs = []
    for r in base["pickups"]:
        s = pos[(r["room"], r["x"], r["y"])]
        key = by_entity.get(s["entity"])
        req = items.get(key) if key else None
        terms = re.findall(r"[a-z_]+", req or "")
        locs.append({"row": r, "key": key, "req": req,
                     "progression_ok": req is not None and not any(t in NO_PROGRESSION_AREAS for t in terms)})
    pool = [r["gets"] for r in base["pickups"]]
    for p in PROGRESSION:
        pool.remove(p)
    rng = random.Random(seed)
    placed = {}
    todo = PROGRESSION[:]
    rng.shuffle(todo)
    while todo:
        item = todo.pop()
        assumed = set(todo)
        have = set(assumed)
        while True:                                         # what the placed items add, with the assumed ones
            more = {placed[i] for i in reachable(locs, defs, have) if placed.get(i) in PROGRESSION} - have
            if not more:
                break
            have |= more
        free = [i for i in reachable(locs, defs, have) if i not in placed and locs[i]["progression_ok"]]
        if not free:
            raise SystemExit("seed %d: no place for %s" % (seed, item))
        placed[rng.choice(free)] = item
    rng.shuffle(pool)
    for i in range(len(locs)):
        if i not in placed:
            placed[i] = pool.pop()
    have = sweep(locs, defs, placed)
    facts = {"seed": seed, "progression_collected": sorted(have), "all": sorted(have) == sorted(PROGRESSION),
             "goal": evaluate(defs[GOAL], defs, have), "unmatched_spots": sum(1 for l in locs if l["req"] is None),
             "reachable_spots_at_end": len(reachable(locs, defs, have)),
             "where": {placed[i]: "%s (%s)" % (locs[i]["row"]["room"], locs[i]["key"]) for i in placed
                       if placed[i] in PROGRESSION}}
    rows = []
    for i, l in enumerate(locs):
        r = dict(l["row"])
        r["gets"] = placed[i]
        rows.append(r)
    return rows, facts


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    seed = int(argv[1])
    rows, facts = generate(seed)
    if not (facts["all"] and facts["goal"]):
        print(facts)
        return 1
    out = argv[2] if len(argv) > 2 else os.path.join("seeds", "samus-random-%d.json" % seed)
    base = SP.load()
    doc = {"comment": "A randomized seed of the Samus playtest mode (tools/samus_random.py %d): her upgrades and tanks "
                      "shuffled over the castle's room pickups, logically beatable by Fuse's normal item logic with "
                      "Samus's equivalents (third_party/fuse-logic, docs/design/m7-samus-mode.md 10). Rows as in "
                      "seeds/samus-pickups.json." % seed,
           "name": "samus-random-%d" % seed, "pickups": rows}
    with open(SP.seed_path(out), "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
        f.write("\n")
    print(json.dumps(facts, indent=1))
    print("->", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
