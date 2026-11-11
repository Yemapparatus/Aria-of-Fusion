#!/usr/bin/env python3 -I
"""Spike: two-game, two-character logic model + assumed fill, standard library only.

Proves the schema in example_world.json is evaluable:
  * requirements are and/or trees over item:, cap:, event:, loc:, trick:x@tier, char:, true
  * capabilities are derived per character (the same item means different things to Soma and Samus)
  * reachability runs over (region, character) states; portals join the games; character rules
    'native' (portal swaps to the other game's native character) or 'free' (character persists,
    switch only at switch_point regions)
  * assumed fill places the pool so the goal is reachable, then a sphere playthrough is printed.
Usage: python3 -I logic_spike.py example_world.json [--seeds N] [--tier intermediate]
"""
import json
import random
import sys


class World:
    def __init__(self, data, tier="intermediate", mode=None):
        self.d = data
        self.tiers = data["tiers"]
        self.tier = self.tiers.index(tier)
        self.mode = mode or data["character_rules"]["mode"]
        self.regions = {}
        for g, gd in data["games"].items():
            for rid, r in gd["regions"].items():
                self.regions[rid] = dict(r, game=g)
        self.loc_region = {l: rid for rid, r in self.regions.items() for l in r.get("pickups", [])}
        self.door_region = {k: v["region"] for k, v in data["doors"].items()}
        self.portals = []
        for a, b in data["portals"]["fixed"]:
            self.portals.append((a, b))

    # ---- requirement evaluation -------------------------------------------------------
    def ev(self, req, char, inv, events, locs, depth=0):
        if depth > 20:
            return False
        if isinstance(req, dict):
            if "all" in req:
                return all(self.ev(r, char, inv, events, locs, depth + 1) for r in req["all"])
            if "any" in req:
                return any(self.ev(r, char, inv, events, locs, depth + 1) for r in req["any"])
            raise ValueError(req)
        if req == "true":
            return True
        kind, _, arg = req.partition(":")
        if kind == "item":
            name, _, n = arg.partition(">=")
            return inv.get(name, 0) >= (int(n) if n else 1)
        if kind == "cap":
            rule = self.d["capabilities"][arg].get(char)
            return rule is not None and self.ev(rule, char, inv, events, locs, depth + 1)
        if kind == "event":
            return arg in events
        if kind == "loc":
            return arg in locs
        if kind == "char":
            return char == arg
        if kind == "trick":
            _, _, t = arg.partition("@")
            return self.tiers.index(t) <= self.tier
        raise ValueError(req)

    # ---- reachability over (region, character) ----------------------------------------
    def reach(self, inv):
        starts = []
        for g, gd in self.d["games"].items():
            first = next(iter(gd["regions"]))
            if g == "aria":
                starts.append((first, gd["start_character"]))
        events, locs = set(), set()
        while True:
            seen = set(starts)
            todo = list(starts)
            while todo:
                rid, ch = todo.pop()
                r = self.regions[rid]
                nxt = []
                for dst, req in r.get("edges", {}).items():
                    if self.ev(req, ch, inv, events, locs):
                        nxt.append((dst, ch))
                for door in r.get("doors", []):
                    for a, b in self.portals:
                        other = b if door == a else a if door == b else None
                        if other:
                            dreg = self.door_region[other]
                            dgame = self.regions[dreg]["game"]
                            nch = self.d["games"][dgame]["start_character"] if self.mode == "native" else ch
                            nxt.append((dreg, nch))
                if self.mode == "free" and r.get("switch_point"):
                    for c in self.d["characters"]:
                        nxt.append((rid, c))
                for s in nxt:
                    if s not in seen:
                        seen.add(s)
                        todo.append(s)
            new_events = {e for (rid, ch) in seen for e, req in self.regions[rid].get("events", {}).items()
                          if self.ev(req, ch, inv, events, locs)}
            new_locs = {l for (rid, ch) in seen for l in self.regions[rid].get("pickups", [])}
            if new_events <= events and new_locs <= locs:
                return seen, events, locs
            events |= new_events
            locs |= new_locs

    def beatable(self, inv):
        seen, events, locs = self.reach(inv)
        return self.ev(self.d["goal"], None, inv, events, locs)


def assumed_fill(w, rng):
    pool = list(w.d["pool"])
    rng.shuffle(pool)
    empty = list(w.d["locations"])
    rng.shuffle(empty)
    placement = {}
    while pool:
        item = pool.pop()
        base = {}
        for it in pool:
            base[it] = base.get(it, 0) + 1
        assumed = dict(base)
        # collect items already placed and reachable with the assumed inventory, to a fixed point
        while True:
            _, _, locs = w.reach(assumed)
            got = dict(base)
            for l, it in placement.items():
                if l in locs:
                    got[it] = got.get(it, 0) + 1
            if got == assumed:
                break
            assumed = got
        _, _, locs = w.reach(assumed)
        cands = [l for l in empty if l in locs]
        if not cands:
            return None
        loc = cands[0]
        empty.remove(loc)
        placement[loc] = item
    return placement


def playthrough(w, placement):
    inv, spheres = {}, []
    collected = set()
    while True:
        seen, events, locs = w.reach(inv)
        new = sorted(l for l in locs if l not in collected and l in placement)
        if not new:
            break
        spheres.append([(l, placement[l]) for l in new])
        for l in new:
            collected.add(l)
            inv[placement[l]] = inv.get(placement[l], 0) + 1
    return spheres, w.beatable(inv)


def main(argv):
    data = json.load(open(argv[1]))
    n = int(argv[argv.index("--seeds") + 1]) if "--seeds" in argv else 200
    tier = argv[argv.index("--tier") + 1] if "--tier" in argv else "intermediate"

    # 1. the same inventory means different things per character
    for mode in ("native", "free"):
        w = World(data, tier, mode)
        inv = {"MorphBall": 1, "Malphas": 1}
        seen, _, locs = w.reach(inv)
        states = sorted(f"{r}/{c}" for r, c in seen)
        print(f"[{mode}] inv={inv}: {len(seen)} (region,character) states; locations {sorted(locs)}")
        print("   states:", ", ".join(states))

    # 2. assumed fill, many seeds
    w = World(data, tier)
    retries = int(argv[argv.index("--retries") + 1]) if "--retries" in argv else 1
    ok = fail = stuck = 0
    first = None
    for s in range(n):
        rng = random.Random(s)
        p = None
        for _ in range(retries):
            p = assumed_fill(w, rng)
            if p is not None:
                break
            stuck += 1
        if p is None:
            fail += 1
            continue
        spheres, beat = playthrough(w, p)
        ok += beat
        fail += not beat
        if first is None:
            first = (s, p, spheres)
    print(f"assumed fill: {n} seeds, beatable {ok}, failed {fail}, stuck attempts {stuck} (retries={retries}, tier={tier}, mode={w.mode})")
    if first is None:
        print("no beatable seed: the pool cannot satisfy the goal at this tier")
        return
    s, p, spheres = first
    print(f"seed {s} playthrough:")
    for i, sp in enumerate(spheres):
        print(f"  sphere {i}: " + "; ".join(f"{l} -> {it}" for l, it in sp))


if __name__ == "__main__":
    main(sys.argv)
