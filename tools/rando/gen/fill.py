"""The fill on lane L's world and sweep (rando.logic): an assumed fill that keeps the seed beatable from every start
the character select offers, and the sweep self-test.

Each progression item (one some requirement of L's world names, Graham's rolled souls and the books included) is
placed, all copies of one item at a time, in a random order: its copies go to random empty **canisters** (the lead,
2026-11-21: any fixed item spot, not an enemy's drop, which is by chance) that L's sweep reaches from EVERY start
while holding every progression item not yet placed (the assumed ones), whatever placed items that sweep collects,
and the start items. By induction the seed stays beatable from each start. No progression item goes behind the point
of no return (L's W.after_ponr): everything the finale needs is collected before the destruct sequence.
Then each of Graham's three souls gets its second copy at an enemy's drop (the one its book names), and the rest of
the pool goes to the other locations, drops and canisters alike; an item is left out only if the counts force it;
spare locations get the filler.
"""
import os

from ..logic import sweep

from . import items as I
from . import unheld as UH

MUTATION = os.environ.get("AOF_RANDO_MUTATE", "")     # unit tests' mutations (tools/tests/test_rando.py)
ATTEMPTS = 20
COLOURS = ("red", "blue", "yellow")


class FillError(RuntimeError):
    pass


def roll_goal_souls(cat, rng, settings):
    """Graham's three souls, one of each colour (the lead, 2026-11-21: rolled per seed), not a start soul."""
    start = set(settings["start_items"]["soma"])
    return {c: rng.choice([s for s in cat.souls(c + " soul") if s.name not in start]) for c in COLOURS}


def _swap(settings):
    return "anywhere" if MUTATION == "swap_anywhere" else settings["swap"]


def _starts(starts):
    return starts[:1] if MUTATION == "one_start" else starts


class Filler:
    def __init__(self, W, cat, settings, rules=None):
        self.W, self.cat, self.settings = W, cat, settings
        self.rules = rules or UH.Rules()    # R2 lane P: what the patcher cannot hold takes no item (unheld.py)
        self.start = [it.id for it in cat.start_items(settings)]
        self.finale = {lid for lid, L in W.locations.items() if L["node"] in W.after_ponr}
        self.drops = {lid for lid, L in W.locations.items() if L.get("kind") == "drop"}
        self.hint_at = {}
        self.left_out = []

    def run(self, hero, placement, assumed=(), swap=None):
        return sweep(self.W, {lid: it.id for lid, it in placement.items()}, start_hero=hero,
                     starting=self.start + list(assumed), swap=swap or _swap(self.settings))

    def fill(self, prog, junk, rng, starts, hints):
        """prog: the needed copies (to canisters); junk: the other Items; hints: {colour: soul Item}, the second
        copies of Graham's souls (for drops)."""
        for sh in starts:
            if not self.run(sh, {}, [it.id for it in prog]).beatable:
                raise FillError("the seed cannot be beaten from %s's start even with every item" % sh)
        last = None
        for _ in range(ATTEMPTS):
            try:
                placement = self._progression(prog, rng, starts)
                break
            except FillError as e:
                last = e
        else:
            raise FillError("no fill after %d attempts: %s" % (ATTEMPTS, last))
        free = sorted(l for l in self.drops if l not in placement and l not in self.finale)
        for c in COLOURS:
            if c in hints:
                if not free:
                    raise FillError("no enemy's drop left for the %s book's soul" % c)
                lid = free.pop(rng.randrange(len(free)))
                placement[lid] = hints[c]
                self.hint_at[c] = lid
        self._rest(placement, junk, rng)
        return placement

    def _progression(self, prog, rng, starts):
        groups = {}
        for it in prog:
            groups.setdefault(it.id, []).append(it)
        order = sorted(groups)
        rng.shuffle(order)
        placement = {}
        self.prog_locs = []
        banned = set(self.finale) | (set() if MUTATION == "drops_for_logic" else self.drops)
        while order:
            iid = order.pop()
            copies = groups[iid]
            assumed = [it.id for k in order for it in groups[k]]
            cands = None
            for sh in _starts(starts):
                res = self.run(sh, placement, assumed)
                reach = {l for l in res.locations_reached if l not in placement and l not in banned}
                cands = reach if cands is None else cands & reach
            cands = {l for l in cands if self.rules.allowed(l, copies[0])}
            if MUTATION == "ponr_ignored":        # the mutation: the fill forgets the point of no return
                cands |= {l for l in self.finale if l not in placement}
            if MUTATION == "tanks_to_drops" and len(copies) > 1:   # the mutation: needed tanks at enemies' drops
                res = self.run(starts[0], placement, assumed)
                cands = {l for l in res.locations_reached if l in self.drops and l not in placement} or cands
            if len(cands) < len(copies):
                raise FillError("no place for %d of %s" % (len(copies), iid))
            for lid, it in zip(rng.sample(sorted(cands), len(copies)), copies):
                placement[lid] = it
                self.prog_locs.append(lid)
        return placement

    def _rest(self, placement, junk, rng):
        empty = [lid for lid in self.W.locations if lid not in placement and lid not in self.rules.unheld]
        for lid in self.W.locations:
            if lid in self.rules.unheld and lid not in placement:
                placement[lid] = self.cat.filler     # R2 lane P: the patcher holds nothing there (unheld.py)
        rng.shuffle(empty)
        junk = junk[:]
        rng.shuffle(junk)
        while len(junk) > len(empty):
            k = next((k for k, it in enumerate(junk) if I.removable(it, self.cat)), None)
            if k is None:
                raise FillError("the pool has %d items more than the world has locations" % (len(junk) - len(empty)))
            self.left_out.append(junk.pop(k))
        for lid in empty:
            k = next((k for k in range(len(junk) - 1, -1, -1) if self.rules.allowed(lid, junk[k])), None)
            placement[lid] = junk.pop(k) if k is not None else self.cat.filler

    def verify(self, placement, starts):
        """The sweep self-test: from each start, L's sweep with the seed's own swap rule (whatever the fill used):
        the goal (Chaos, through the point of no return), every needed copy collected, none behind the point of no
        return, none at an enemy's drop; and the goal still reached with every drop ignored (a drop is by chance).
        {start: {...}}."""
        out = {}
        prog_locs = self.prog_locs
        no_drops = {l: it for l, it in placement.items() if l not in self.drops}
        for sh in starts:
            res = self.run(sh, placement, swap=self.settings["swap"])
            got = set(res.collected)
            out[sh] = {"beatable": res.beatable, "collected": list(res.collected),
                       "beatable_without_drops": self.run(sh, no_drops, swap=self.settings["swap"]).beatable,
                       "missing": [l for l in prog_locs if l not in got],
                       "finale_progression": [l for l in prog_locs if l in self.finale],
                       "drop_progression": [l for l in prog_locs if l in self.drops]}
        return out


def progression(W, pool_ids, goal_souls, cat):
    """The item ids some requirement of L's world names (its edges, both heroes), with Graham's souls and the
    books: the items the fill places with care."""
    deps = set()
    for e in W.edges:
        for h in ("samus", "soma"):
            deps |= set(W.deps(W.edge_req(e, h), h, e["game"]))
    deps |= {s.id for s in goal_souls.values()} | {cat.book(c).id for c in COLOURS}
    return {i for i in pool_ids if i in deps}
