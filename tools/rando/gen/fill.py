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

Drops by kind (the lead, 2026-11-22; lane D, docs/design/m14-drops.md): an enemy's soul drop holds only an Aria soul,
and its item drop slots only items (Aria's or Samus's), never a soul. The book souls go to soul drops. Every enemy has
a soul drop (the lead, 2026-11-22): the surplus souls go to the soul drops first, the souls left over to canisters,
and soul drops still empty get a second copy of a surplus soul (_souls_first). The rest of the pool goes, each item to
a random empty location that takes its kind (a canister takes any). A soul drop left empty (no surplus soul at all)
holds nothing (NO_SOUL: the enemy drops no soul; Aria's item roll follows); an item slot left empty keeps the enemy's
own item (OWN_DROP: Aria's own drop, as in vanilla); a canister left empty gets the filler.
"""
import collections
import os

from ..logic import sweep

from . import items as I
from . import unheld as UH

MUTATION = os.environ.get("AOF_RANDO_MUTATE", "")     # unit tests' mutations (tools/tests/test_rando.py)
ATTEMPTS = 20
# Lane D, 2026-11-26 (the lead: "Raise the priority of Samus's weapons in the pool, particularly beams. Soma is getting
# weapons way faster"; "Give Malphas and Buer/Bombs higher weight than Hippogryph/Bat and Mandragora/Bomber
# Armor/Power Bombs ... Don't make it an impossibility, but make it less common"). A weight, not a rule: an item here
# is placed before the others, and among the locations the fill may give it (every one keeps the seed beatable), each
# one reachable from the starts with only what is placed so far (no item still to place assumed: the early ones) weighs
# EARLY_WEIGHT[id], every other 1. Below 1 the item leans late. Mutation weights_off: no weights, as before.
EARLY_WEIGHT = {
    "fusion.ChargeBeam": 12, "fusion.WideBeam": 12, "fusion.PlasmaBeam": 12, "fusion.WaveBeam": 12,
    "fusion.IceBeam": 12,
    "fusion.MissileData": 12, "fusion.SuperMissileData": 6, "fusion.IceMissileData": 6,
    "fusion.DiffusionMissileData": 6,
    "aria.803": 15,                       # Malphas
    "aria.604": 15, "fusion.MorphBallBombData": 15,   # Buer, Samus's Bombs
    "aria.805": 0.1, "aria.602": 0.1,     # Hippogryph, the Giant Bat
    "aria.526": 0.1, "aria.52f": 0.1, "fusion.PowerBombData": 0.1}   # Mandragora, Bomber Armor, Power Bombs
COLOURS = ("red", "blue", "yellow")
# what an empty drop holds (lane D, drops by kind): not pool items; the patcher's drops table reads their ids
OWN_DROP = I.Item("own drop", "Its own drop", "aria.own_drop")      # an item slot: the enemy's own item, as in vanilla
NO_SOUL = I.Item("nothing", "Nothing", "aria.no_soul")              # a soul drop: no soul


SHED_COPIES = ("weapon", "armor")        # Aria's equipment: a copy of one already placed may be left out


def _copies_last(junk, cat):
    """The junk in its order, what may be left out last: every restorative and every copy of Aria's equipment after
    the rest; then the restoratives' first copies, the equipment's second copies, and the restoratives' later copies.
    Lane D, 2026-11-23: with Aria's drop items in the pool there are more items than locations (seed 1: 42), and the
    lead's "Items that are given only as drops should still exist in the item pool like any other": what is left out
    is a copy of something placed, while the locations allow. Mutation copies_any: any restorative, as before."""
    seen = collections.Counter()
    ranked = []
    for k, it in enumerate(junk):
        r = 0
        rest = I.removable(it, cat)
        if rest or it.kind in SHED_COPIES:
            seen[it.id] += 1
            first = seen[it.id] == 1 or MUTATION == "copies_any"
            r = (1 if first else 3) if rest else (0 if first else 2)
        ranked.append((r, k, it))
    return [it for _, _, it in sorted(ranked, key=lambda t: t[:2])]


def _weighted(rng, cands, weight, n):
    """n distinct candidates drawn with the given weights."""
    pool, out = list(cands), []
    for _ in range(n):
        ws = [weight(l) for l in pool]
        x, acc = rng.random() * sum(ws), 0.0
        for k, wt in enumerate(ws):
            acc += wt
            if x < acc or k == len(ws) - 1:
                out.append(pool.pop(k))
                break
    return out


def drop_items(W):
    """Every item slot's own item (lane L's world: its "own_item", Aria's item there), as pool Items (2026-11-23: the
    lead, "Items that are given only as drops should still exist in the item pool like any other"). None with the
    mutation own_drops_kept."""
    if MUTATION == "own_drops_kept":
        return []
    return [I.Item(o["kind"], o["name"], o["id"]) for _, L in sorted(W.locations.items())
            for o in (L.get("own_item"),) if o]


def drop_slot(L):
    """A location's drop slot: "soul", "item1", "item2", or None for a canister (any fixed item spot)."""
    return L.get("slot") if L.get("kind") == "drop" else None


def takes(L, it):
    """Whether location L may hold item `it`: a soul drop only a soul, an item slot only an item, a canister any."""
    s = drop_slot(L)
    if s is None or MUTATION == "drops_any_kind":     # the mutation: any item at any drop, as before 2026-11-22
        return True
    return (it.kind in I.SOUL_KINDS) == (s == "soul")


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
        self.soul_copies = []               # lane D, 2026-11-22: (soul drop, soul) second copies (_souls_first)
        # lane V, 2026-11-27: what lies at a location before the fill (the vampire Metroid behind Graham): every sweep
        # sees it there, and the fill places nothing there (its location is never empty)
        self.fixed = cat.fixed(settings)

    def run(self, hero, placement, assumed=(), swap=None):
        held = dict(self.fixed)
        held.update(placement)
        return sweep(self.W, {lid: it.id for lid, it in held.items()}, start_hero=hero,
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
        free = sorted(l for l in self.drops if l not in placement and l not in self.finale
                      and (MUTATION == "drops_any_kind" or drop_slot(self.W.locations[l]) == "soul"))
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
        weights = {} if MUTATION == "weights_off" else EARLY_WEIGHT
        order.sort(key=lambda i: weights.get(i, 1) > 1)       # the early-leaning ones are placed first (popped last)
        placement = dict(self.fixed)                          # lane V: taken before the fill, never a candidate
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
            w = weights.get(iid, 1)
            if w != 1:
                early = None
                for sh in _starts(starts):
                    res = self.run(sh, placement, [])
                    reach = {l for l in res.locations_reached if l in cands}
                    early = reach if early is None else early & reach
                chosen = _weighted(rng, sorted(cands), lambda l: w if l in early else 1, len(copies))
            else:
                chosen = rng.sample(sorted(cands), len(copies))
            for lid, it in zip(chosen, copies):
                placement[lid] = it
                self.prog_locs.append(lid)
        return placement

    def _rest(self, placement, junk, rng):
        """The rest of the pool, each item to a random empty location that takes it (takes()) and that the patcher's
        rule allows (lane P, unheld.py); what finds none is left out if it may be (a restorative, or a copy of Aria's
        equipment placed elsewhere: _copies_last), else the fill fails.
        Then the empty ones: a canister the filler, an item slot its own item (OWN_DROP), a soul drop nothing
        (NO_SOUL). A location the patcher cannot hold (rules.unheld) gets the filler first and nothing else."""
        L = self.W.locations
        empty = [lid for lid in L if lid not in placement and lid not in self.rules.unheld]
        for lid in L:
            if lid in self.rules.unheld and lid not in placement:
                placement[lid] = self.cat.filler     # R2 lane P: the patcher holds nothing there (unheld.py)
        rng.shuffle(empty)
        junk = junk[:]
        rng.shuffle(junk)
        junk = _copies_last(junk, self.cat)       # what may be left out last
        if MUTATION != "souls_spread":           # the mutation: souls spread over drops and canisters, as before
            junk = self._souls_first(placement, junk, empty, rng)
        if MUTATION != "own_drops_kept":         # the mutation: item slots filled at random, as before 2026-11-23
            junk = self._items_first(placement, junk, empty)
        for it in junk:
            k = next((k for k, lid in enumerate(empty) if takes(L[lid], it) and self.rules.allowed(lid, it)),
                     None)
            if k is None:
                copy = it.kind in SHED_COPIES and any(getattr(p, "id", None) == it.id for p in placement.values())
                if not (I.removable(it, self.cat) or copy and MUTATION != "copies_any"):
                    raise FillError("no empty location takes %s (%s)" % (it.name, it.kind))
                self.left_out.append(it)
                continue
            placement[empty.pop(k)] = it
        for lid in empty:
            s = drop_slot(L[lid])
            placement[lid] = self.cat.filler if s is None else NO_SOUL if s == "soul" else OWN_DROP

    def _items_first(self, placement, junk, empty):
        """The lead (2026-11-23): "Shuffle Aria's drops in": no item slot keeps its own drop. The rest of the pool's
        items (not souls) go to the empty item slots first, one each, in the pool's shuffled order; what is left goes
        on (to canisters). The pool holds every item slot's own item (drop_items), so there are enough."""
        L = self.W.locations
        rest = []
        for it in junk:
            k = None
            if it.kind not in I.SOUL_KINDS:
                k = next((k for k, lid in enumerate(empty) if drop_slot(L[lid]) in ("item1", "item2")
                          and takes(L[lid], it) and self.rules.allowed(lid, it)), None)
            if k is None:
                rest.append(it)
                continue
            placement[empty.pop(k)] = it
        return rest

    def _souls_first(self, placement, junk, empty, rng):
        """The lead (2026-11-22): "All Aria enemies need to have a soul drop. Excess can go in canisters". The surplus
        souls go to the empty soul drops first, one each; the souls left over stay in the pool's rest (to canisters:
        item slots take no soul). Soul drops still empty then (the pool holds fewer surplus souls than enemies: the
        needed souls stay in canisters) get a second copy of a surplus soul each, chosen at random, every one at most
        once while they last (**Reading**: not a needed soul's copy, so no needed soul can be farmed from an enemy;
        not the enemy's own soul either, which may be a needed one). Returns the rest of the pool; `empty` loses the
        soul drops filled. The copies are listed in self.soul_copies."""
        L = self.W.locations
        rest, placed = [], []
        for it in junk:
            k = None
            if it.kind in I.SOUL_KINDS:
                k = next((k for k, lid in enumerate(empty) if drop_slot(L[lid]) == "soul"
                          and self.rules.allowed(lid, it)), None)
            if k is None:
                rest.append(it)
                continue
            placement[empty.pop(k)] = it
            placed.append(it)
        left = [lid for lid in empty if drop_slot(L[lid]) == "soul"]
        if left and placed:
            copies = rng.sample(placed, min(len(left), len(placed)))
            while len(copies) < len(left):
                copies.append(rng.choice(placed))
            for lid, it in zip(left, copies):
                if self.rules.allowed(lid, it):
                    placement[lid] = it
                    empty.remove(lid)
                    self.soul_copies.append((lid, it))
        return rest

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
                       "unreached": sorted(set(self.W.locations) - res.locations_reached),   # lane R, batch 16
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
