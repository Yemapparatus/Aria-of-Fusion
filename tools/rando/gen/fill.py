"""The fill: an assumed fill that keeps the seed beatable from every start the character select offers.

Each progression item (an item some requirement asks for) is placed, in a random order, at a random empty location
that a player reaches from EVERY start while holding every progression item not yet placed (the assumed ones) and
whatever placed items that reach collects. By induction the seed stays beatable from each start: with the unplaced
items assumed, the sweep collects every placed one and reaches the goal. Locations behind the point of no return
(the finale's) take no progression item: everything the finale needs is collected before the destruct sequence.
Then the other items go to the other locations: first those that take only some kinds (an enemy's drop: souls), then
the rest; spare locations get the pool's filler, a drop with no soul left gives nothing.
"""
from . import items as I
from .search import MUTATION, goal, reachable_locations, start_state, sweep

ATTEMPTS = 20


class FillError(RuntimeError):
    pass


def roll_goal_souls(cat, rng, settings):
    """Graham's three souls, one of each colour (the lead, 2026-11-21: rolled per seed)."""
    start = set(settings["start_items"]["soma"])
    out = {}
    for colour in ("red", "blue", "yellow"):
        cands = [s.name for s in cat.souls(colour + " soul") if s.name not in start]
        out[colour] = rng.choice(cands)
    return out


def assumed_state(world, cat, start_hero, assumed, placement):
    st, starts = start_state(world, cat, start_hero)
    for it in assumed:
        st.add(it)
    st, seen, _ = sweep(world, placement, starts, st)
    return st, seen


def _starts_used(starts):
    return starts[:1] if MUTATION == "one_start" else starts


def fill(world, cat, pool, rng, starts):
    """{location index: Item} for every location. starts: the heroes whose New must be able to beat the seed."""
    prog = [it for it in pool if (it.hero, it.name) in world.progression]
    junk = [it for it in pool if (it.hero, it.name) not in world.progression]
    for sh in starts:
        st, seen = assumed_state(world, cat, sh, prog, {})
        if goal(world, st, seen) is None:
            raise FillError("the seed cannot be beaten from %s's start even with every item" % sh)
    last = None
    for attempt in range(ATTEMPTS):
        try:
            placement = _progression(world, cat, prog, rng, starts)
            break
        except FillError as e:
            last = e
    else:
        raise FillError("no fill after %d attempts: %s" % (ATTEMPTS, last))
    _rest(world, cat, placement, junk, rng)
    return placement


def _progression(world, cat, prog, rng, starts):
    placement = {}
    todo = prog[:]
    rng.shuffle(todo)
    while todo:
        item = todo.pop()
        cands = None
        for sh in _starts_used(starts):
            st, seen = assumed_state(world, cat, sh, todo, placement)
            reach = {i for i in reachable_locations(world, seen, st)
                     if i not in placement and world.locs[i].accepts(item)}
            cands = reach if cands is None else cands & reach
        if MUTATION == "ponr_ignored":         # the mutation: the fill forgets the point of no return
            cands |= {l.i for l in world.locs if l.finale and l.i not in placement and l.accepts(item)}
        if not cands:
            raise FillError("no place for %s's %s" % (item.hero, item.name))
        placement[rng.choice(sorted(cands))] = item
    return placement


def _rest(world, cat, placement, junk, rng):
    empty = [l.i for l in world.locs if l.i not in placement]
    rng.shuffle(empty)
    junk = junk[:]
    rng.shuffle(junk)
    for i in [i for i in empty if not world.locs[i].accepts_any]:
        loc = world.locs[i]
        k = next((k for k, it in enumerate(junk) if loc.accepts(it)), None)
        placement[i] = junk.pop(k) if k is not None else I.NOTHING
    free = [i for i in empty if world.locs[i].accepts_any]
    if len(junk) > len(free):
        raise FillError("the pool has %d items more than the world has locations" % (len(junk) - len(free)))
    for i in free:
        placement[i] = junk.pop() if junk else cat.filler


def verify(world, cat, placement, starts):
    """The sweep self-test: from each start, phase 1 collected to its end, then the goal through the point of no
    return to Chaos. {start: {"goal": (destruct hero, Chaos hero) or None, "spheres": [...], "missing": [...],
    "finale_progression": [...]}}."""
    out = {}
    prog_locs = [i for i, it in placement.items() if (it.hero, it.name) in world.progression]
    for sh in starts:
        st, sts = start_state(world, cat, sh)
        record = []
        st, seen, taken = sweep(world, placement, sts, st, record)
        out[sh] = {"goal": goal(world, st, seen), "spheres": record,
                   "missing": [i for i in prog_locs if i not in taken],
                   "finale_progression": [i for i in prog_locs if world.locs[i].finale]}
    return out
