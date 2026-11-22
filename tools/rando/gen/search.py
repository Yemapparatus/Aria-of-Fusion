"""Reachability with two heroes, one body and the swap rule; the sweep; the goal with its point of no return.

A search state is (region, hero): the one body is there as that hero. From (r, h) the hero walks an edge whose
requirement h meets, and where the seed's swap rule allows a swap at r (a save room, the ship included, under the
default rule) the other hero takes over in place: (r, other). An item taken goes to its owner's inventory, whoever
took it (the lead, 2026-11-21: a foreign item goes to the other hero). Phase 1 is the world before the destruct
sequence (the finale's regions are closed); the goal asks that some hero can beat the mimic once go mode holds and
then, in phase 2 (the finale's regions only, the inventories as they were at the point of no return), reach Chaos.
"""
import os

from .expr import HEROES

MUTATION = os.environ.get("AOF_RANDO_MUTATE", "")     # unit tests' mutations (tools/tests/test_rando.py)
OTHER = {0: 1, 1: 0}


class State:
    __slots__ = ("inv", "events")

    def __init__(self, inv=None, events=None):
        self.inv = {h: dict((inv or {}).get(h, {})) for h in HEROES}
        self.events = set(events or ())

    def copy(self):
        return State(self.inv, self.events)

    def add(self, item, collector=None):
        if item.hero is None:
            return
        owner = item.hero
        if MUTATION == "route_to_collector" and collector is not None:
            owner = collector
        d = self.inv[owner]
        d[item.name] = d.get(item.name, 0) + 1


def explore(world, state, starts, finale=False):
    """Every (region, hero index) reachable from starts [(region, hero index)] within one phase."""
    allowed = world.finale
    seen = set()
    stack = []
    for s in starts:
        if allowed[s[0]] == finale and s not in seen:
            seen.add(s)
            stack.append(s)
    swap = world.settings["swap"] == "save_rooms"
    save = world.save
    anywhere = MUTATION == "swap_anywhere"
    while stack:
        r, h = stack.pop()
        if swap and (save[r] or anywhere):
            o = (r, OTHER[h])
            if o not in seen:
                seen.add(o)
                stack.append(o)
        for to, fns in world.adj[r]:
            if allowed[to] != finale:
                continue
            t = (to, h)
            if t not in seen and fns[h](state):
                seen.add(t)
                stack.append(t)
    return seen


def who_can(seen, region, fns, state):
    """The first hero index that stands in region and meets fns, or None."""
    for h in (0, 1):
        if (region, h) in seen and fns[h](state):
            return h
    return None


def sweep(world, placement, starts, state, record=None):
    """Collect everything reachable in phase 1 until nothing more is: events, then items at their locations.
    placement: {location index: Item}. record: a list that gets one entry per sphere, [(location index, hero index)]
    and events. Returns (state, seen, taken location indexes)."""
    taken = set()
    events_left = list(world.events)
    while True:
        seen = explore(world, state, starts)
        sphere = []
        for ev in list(events_left):
            name, region, fns = ev
            h = who_can(seen, region, fns, state)
            if h is not None:
                events_left.remove(ev)
                sphere.append(("event", name, h))
        got = []
        for i, item in placement.items():
            if i in taken:
                continue
            loc = world.locs[i]
            if loc.finale:
                continue
            h = who_can(seen, loc.region, loc.f, state)
            if h is not None:
                got.append((i, h))
        if not sphere and not got:
            return state, seen, taken
        for kind, name, h in sphere:
            state.events.add(name)
        for i, h in got:
            taken.add(i)
            state.add(placement[i], HEROES[h])
        if record is not None:
            record.append(sphere + [("item", i, h) for i, h in got])


def reachable_locations(world, seen, state):
    """Location indexes of phase 1 that some hero reaches and meets."""
    out = []
    for loc in world.locs:
        if loc.finale:
            continue
        if who_can(seen, loc.region, loc.f, state) is not None:
            out.append(loc.i)
    return out


def goal(world, state, seen):
    """(hero index who starts the destruct sequence, hero index who beats Chaos) or None. Phase 2 sees only the
    finale's regions and the inventories as they are now: nothing behind the point of no return is collected."""
    for h in (0, 1):
        if (world.mimic_region, h) in seen and world.mimic[h](state):
            fin = explore(world, state, [(world.finale_entry, h)], finale=True)
            e = who_can(fin, world.end_region, world.end, state)
            if e is not None:
                return h, e
    return None


def start_state(world, cat, start_hero):
    """The search start for a New as start_hero: both heroes' start items owned, the hero at the start's region."""
    st = State()
    for h in HEROES:
        for n in world.settings["start_items"][h]:
            st.add(cat.get(h, n))
    region = world.starts[start_hero][0]
    return st, [(region, HEROES.index(start_hero))]
