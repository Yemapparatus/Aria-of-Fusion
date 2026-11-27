"""Reachability over the combined world with two heroes and one body (docs/design/m14-logic.md 8). Pure standard
library.

    res = sweep(W, placement, start_hero="samus", starting=())

The hero in play walks the graph from its start; whatever a reached location holds is collected (into its owner's
inventory: Samus's, Soma's or the world's), whatever event a reached node gives is set (one world: both heroes see it).
Where the swap rule allows (a save room, or anywhere but the windows World.swap_ok refuses), the other hero takes over at
a place either has reached and walks from there. Repeated until nothing more is reached. The point of no return (the destruct sequence) is crossed only once
everything before it has been reached; after it, only the nodes behind it are walked.

Samus's damage on the station (Randovania's damage requirements): with the setting energy "per_edge" each edge is
tested against her full energy; with "path" the energy left is carried from node to node and refilled at a recharge
node (Randovania's `heal`), where she takes an Energy Tank, after a crossing and where the other hero hands over (INFERRED: the resolver's
energy state, without its order of actions).
"""
from collections import deque


class SweepResult:
    def __init__(self):
        self.collected = []          # location ids in the order collected
        self.reached = {}            # hero -> set of node ids
        self.inventory = {}          # item id -> count (all owners; W.owner says whose)
        self.events = set()
        self.beatable = False
        self.past_ponr = False
        self.locations_reached = set()
        self.chance = []             # chance locations (drops) reached that hold something: not counted

    def __repr__(self):
        return "SweepResult(beatable=%s, collected=%d, events=%d)" % (self.beatable, len(self.collected),
                                                                       len(self.events))


def sweep(W, placement=None, start_hero="samus", starting=(), start_node=None, swap=None, heroes=None,
          goal=None, stop_at_goal=False):
    """placement: {location id: item id} (a location absent holds nothing). starting: items held from New (ids, with
    repeats). swap: the setting's rule unless given. heroes: the heroes that may play (default both).
    Returns a SweepResult; .beatable is whether the goal event is set."""
    placement = placement or {}
    swap = swap or W.settings["swap"]
    heroes = tuple(heroes or ("samus", "soma"))
    if start_hero not in heroes:
        heroes = (start_hero,) + heroes
    goal = goal or W.goal
    path = W.settings.get("energy") == "path"
    R = SweepResult()
    inv, events = R.inventory, R.events
    for i in starting:
        inv[i] = inv.get(i, 0) + 1
    reached = {h: set() for h in heroes}
    R.reached = reached
    energy = {h: {} for h in heroes}              # path mode: hero -> {node: most energy left there}
    blocked = {h: {} for h in heroes}             # hero -> {edge index: edge} from reached nodes, not yet passed
    queue = {h: deque() for h in heroes}
    changed = set(inv)                            # resources changed since the blocked edges were last tested
    phase = [1]

    def allowed(node):
        return phase[0] == 1 or node in W.after_ponr

    def full(n):
        return W.energy(inv)

    def reach_node(h, n, en=None):
        if not allowed(n):
            return False
        if path:
            node = W.nodes[n]
            if en is None or node.get("heal"):
                en = full(n)
            if en <= energy[h].get(n, 0):
                return False
            energy[h][n] = en
            if n in reached[h]:
                queue[h].append(n)                # more energy here: walk on from it again
                return True
        if n in reached[h]:
            return False
        reached[h].add(n)
        queue[h].append(n)
        return True

    def collect(h, n):
        ev = W.event_node.get(n)
        if ev is not None and ev not in events:
            events.add(ev)
            changed.add(ev)
        for lid in W.loc_at.get(n, ()):
            if lid in R.locations_reached:
                continue
            R.locations_reached.add(lid)
            it = placement.get(lid)
            if it is not None and W.locations[lid].get("chance"):
                R.chance.append(lid)                 # a drop: found by luck, never counted by the logic
                continue
            if it is not None:
                R.collected.append(lid)
                inv[it] = inv.get(it, 0) + 1
                changed.add(it)
                if path and it == W.damage["tank"]:
                    energy[h][n] = full(n)           # a new tank fills her up where she takes it

    def try_edge(h, e):
        """(passed, energy on arrival or None)."""
        if e.get("ponr") and phase[0] == 1:
            return False, None
        if not allowed(e["to"]):
            return False, None
        c = W.edge_cost(e, h, inv, events)
        if c is None:
            return False, None
        if not W.counts_energy(h, e["game"]):
            return True, None
        if path:
            en = energy[h].get(e["from"], full(e["from"]))
            return (c < en), en - c
        return (c < W.energy(inv) if c else True), None

    def expand(h):
        moved = False
        while queue[h]:
            n = queue[h].popleft()
            moved = True
            collect(h, n)
            for e in W.out[n]:
                if e["to"] in reached[h] and not path:
                    continue
                ok, en = try_edge(h, e)
                if ok:
                    reach_node(h, e["to"], en if W.counts_energy(h, W.nodes[e["to"]]["game"]) else None)
                    blocked[h].pop(e["i"], None)
                elif e["to"] not in reached[h] or path:
                    blocked[h][e["i"]] = e
        return moved

    reach_node(start_hero, start_node or W.starts[start_hero])
    while True:
        progress = False
        for h in heroes:
            if expand(h):
                progress = True
        if changed:
            ch = set(changed)
            changed.clear()
            for h in heroes:
                for i, e in list(blocked[h].items()):
                    if e["to"] in reached[h] and not path:
                        del blocked[h][i]
                        continue
                    if not (W.deps(W.edge_req(e, h), h, e["game"]) & ch):
                        continue
                    ok, en = try_edge(h, e)
                    if ok:
                        del blocked[h][i]
                        if reach_node(h, e["to"], en if W.counts_energy(h, W.nodes[e["to"]]["game"]) else None):
                            progress = True
        if swap != "never" and len(heroes) > 1:
            for h in heroes:
                for o in heroes:
                    if o == h:
                        continue
                    if swap == "anywhere":         # R2 lane SW: anywhere but in a refused window (W.swap_ok)
                        seeds = [n for n in reached[h] if W.swap_ok(n, events)]
                    else:
                        seeds = reached[h] & W.saves
                    for n in seeds:
                        if n not in reached[o] and allowed(n):
                            if reach_node(o, n):
                                progress = True
        if goal in events and stop_at_goal:
            break
        if progress:
            continue
        if phase[0] == 1 and goal not in events and W.after_ponr:
            phase[0] = 2                          # everything before it is reached: cross the point of no return
            R.past_ponr = True
            for h in heroes:
                for i, e in list(blocked[h].items()):
                    if e.get("ponr"):
                        ok, en = try_edge(h, e)
                        if ok:
                            del blocked[h][i]
                            if reach_node(h, e["to"], en):
                                progress = True
            if progress:
                continue
        break
    R.beatable = goal in events
    return R


def spheres(W, placement, start_hero="samus", starting=(), start_node=None, swap=None, heroes=None, goal=None):
    """The spoiler's spheres: sphere 0 is what is reachable with what is held from New; sphere k + 1 what the items of
    spheres 0..k open besides. Returns (spheres, beatable): spheres a list of sorted lists of location ids (each
    holding something; the empty locations are left out), beatable as sweep's. Each sphere is one sweep with a fixed
    inventory, so an item counts only from the sphere after the one it is found in."""
    held = list(starting)
    got, out = set(), []
    while True:
        r = sweep(W, {}, start_hero=start_hero, starting=held, start_node=start_node, swap=swap, heroes=heroes,
                  goal=goal)
        new = sorted(l for l in r.locations_reached if l not in got and placement.get(l) is not None)
        if not new:
            return out, r.beatable
        out.append(new)
        got.update(new)
        held += [placement[l] for l in new if not W.locations[l].get("chance")]


def reachable_locations(W, hero, inv, start=None, heroes=None):
    """The locations a sweep reaches with a fixed inventory and nothing collected on the way (an assumed fill's
    question): {location id}."""
    res = sweep(W, {}, start_hero=hero, starting=[k for k, n in inv.items() for _ in range(n)], start_node=start,
                heroes=heroes)
    return res.locations_reached
