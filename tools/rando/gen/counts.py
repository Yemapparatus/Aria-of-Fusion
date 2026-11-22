"""How many copies of each item the logic can need: the largest count any requirement of lane L's world asks for,
per item and per hero (each hero's own requirements, its capability table followed in the other game).

The lead (2026-11-21): "if a soul is required for logic, guarantee it gets placed in a canister"; the coordinating
session's Reading: only the copies the logic can need are required, so the copies of a counted item (a tank) above
the largest count are surplus and may go to drops like any other item. Counts:
- {"r": item, "n": N}: N copies;
- {"r": derived, "n": N} (Missiles = 10 per launcher + 5 per tank once the launcher is held): the copies of each part
  that N needs when the other parts are all held, and the "needs" item once;
- {"dmg": ...} on an edge where the hero's energy counts (Samus on the station): the Energy Tanks that make her
  energy exceed the edge's cost (per-edge energy, lane L's default), the cost taken as its largest with any of her
  suits missing; with lane L's "path" energy every tank counts.
A hero's capability for an item of the other hero (lane L's tables) replaces the count, and is followed instead.
"""
import os

COLOURS = ("red", "blue", "yellow")


def _trick_unmet(W, e, hero, game):
    """A trick term this world's settings never meet (tricks are settings, not items: such a branch never holds)."""
    if not (isinstance(e, dict) and "r" in e and ".trick." in e["r"]):
        return False
    if W.native[hero] != game:
        have = W.cap_tricks.get("%s@%s" % (hero, game), 0)
    else:
        have = W.count(e["r"], {}, ())
    return have < e.get("n", 1)


def _walk(W, e, hero, game, need, seen):
    if e is True or e is False or e is None:
        return
    if "and" in e and any(_trick_unmet(W, c, hero, game) for c in e["and"]):
        return
    for k in ("and", "or"):
        if k in e:
            for c in e[k]:
                _walk(W, c, hero, game, need, seen)
            return
    foreign = W.native[hero] != game
    cap = W.cap_tables.get("%s@%s" % (hero, game), {}) if foreign else {}
    if "r" in e:
        rid, n = e["r"], e.get("n", 1)
        if foreign and W.owner(rid) not in (None, "world", hero):
            sub = cap.get(rid)
            if isinstance(sub, dict):
                _walk(W, sub, hero, game, need, seen)
            return
        d = W.derived.get(rid)
        if d is not None:
            if d.get("needs"):
                _bump(need, d["needs"], 1)
            for k, v in d["sum"].items():
                others = sum(w * W.items.get(o, {}).get("max", 1) for o, w in d["sum"].items() if o != k)
                _bump(need, k, max(0, -(-(n - others) // v)))
            return
        _bump(need, rid, n)
        return
    if "t" in e:
        t = e["t"]
        if (hero, game, t) not in seen:
            seen.add((hero, game, t))
            _walk(W, cap[t] if t in cap else W.templates[t], hero, game, need, seen)


def _bump(need, rid, n):
    if n > need.get(rid, 0):
        need[rid] = n


def _energy_tanks(W, hero, all_items):
    """The Energy Tanks this hero's damage on the station can need (per-edge energy)."""
    D = W.damage
    tank = D["tank"]
    if W.settings.get("energy") == "path":
        return W.items[tank]["max"]
    events = set(W.events) | {v for v in W.event_node.values()}
    best = 0
    variants = [()] + [(s,) for s in D["suits"]] + [tuple(D["suits"])]
    for drop in variants:
        inv = {k: v for k, v in all_items.items() if k not in drop}
        for e in W.edges:
            if not W.counts_energy(hero, e["game"]):
                continue
            c = W.edge_cost(e, hero, inv, events)
            if c:
                best = max(best, (c - D["starting_energy"]) // D["energy_per_tank"] + 1 if c >= D["starting_energy"]
                           else 0)
    return min(best, W.items[tank]["max"])


def needed(W, pool_ids):
    """({item id: copies the logic can need}, {hero: {item id: copies}}) over every edge of the world."""
    all_items = {}
    for i in pool_ids:
        all_items[i] = all_items.get(i, 0) + 1
    by_hero = {}
    for h in ("samus", "soma"):
        need, seen = {}, set()
        for e in W.edges:
            _walk(W, W.edge_req(e, h), h, e["game"], need, seen)
        t = _energy_tanks(W, h, all_items)
        if t:
            _bump(need, W.damage["tank"], t)
        if os.environ.get("AOF_RANDO_MUTATE") == "count_one":      # a unit test's mutation: every count taken as 1
            need = {k: min(v, 1) for k, v in need.items()}
        by_hero[h] = need
    total = {}
    for need in by_hero.values():
        for k, v in need.items():
            _bump(total, k, v)
    return total, by_hero
