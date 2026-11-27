"""The combined randomizer's generator (tools/rando/gen/; docs/design/m14-seedspec.md 8) on lane L's world and sweep
(rando.logic). No ROM needed.

Each property has a mutation that fails it (AOF_RANDO_MUTATE=NAME; the doc's section 8 records the runs):
  one_start            the fill checks only the first start         -> test_beatable_from_both_starts
  ponr_ignored         the fill forgets the point of no return      -> test_point_of_no_return
  route_to_collector   SeedSpec gives an item to the finder's hero  -> test_foreign_items_go_to_their_owner
  swap_anywhere        the fill's sweeps swap anywhere              -> test_the_seeds_own_swap_rule
  nondeterministic     the fill's random stream is not seeded       -> test_deterministic
  drops_for_logic      the fill may put a needed item at a drop     -> test_no_logic_item_at_a_drop
  book_soul_once       Graham's souls only once in the pool         -> test_book_souls_at_their_enemy_and_in_a_canister
  kicker_start         Soma starts with Kicker Skeleton again       -> test_kicker_skeleton_in_the_pool
  tanks_to_drops       the needed tanks put at drops                -> test_surplus_tanks_at_drops
  crossings_ignored    the fill sees no crossings, the check does   -> test_default_crossings_beatable_from_both_starts
  neighbour_doors_open the linked neighbours' doors keep their way in -> test_two_way_castle_crossings
  souls_kept           Soma keeps his souls after the mimic fight   -> test_mimic_route_without_souls_refused (and
                                                                       test_rando_logic's souls test)
  mimic_swap           a swap at the mimic's fight                  -> test_rando_logic's
                                                                       test_mimic_fighter_fights_the_omega
  drops_any_kind       any item at any drop (before 2026-11-22)     -> test_drops_by_kind
  souls_spread         souls over soul drops and canisters alike    -> test_every_soul_drop_holds_a_soul
  own_drops_kept       Aria's drop items not in the pool            -> test_drop_items_in_the_pool
  weights_off          no early weights in the fill                 -> TestWeights.test_earlier
  copies_any           any restorative left out, a last copy too    -> test_drop_items_in_the_pool
  compass_drops        the compass counts the souls at drops too    -> TestCompass.test_counted_locations
  beatable_only        a link table kept when beatable with every item, nothing asked of the locations (before batch
                       16)                                          -> TestReach.test_every_location_reached
  fuse_names           the spoiler names places by Fuse's and Randovania's labels, crossings by end id (before batch
                       16)                                          -> TestSpoilerNames.test_areas_and_locations,
                                                                       test_crossings_in_words
  vampire_in_pool      the vampire Metroid placed by the fill       -> TestVampire.test_behind_graham_in_every_seed
  vampire_uncounted    go mode on the scattered Metroids alone      -> TestVampire.test_go_mode_needs_it_and_it_is_behind_graham
  vampire_not_alone    with 0 chosen no Metroid at all (the answer  -> TestVampire.test_none_chosen
                       the lead did not give, 2026-11-27)
"""
import ast
import collections
import copy
import functools
import hashlib
import json
import os
import re
import subprocess
import sys
import unittest

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)

from rando.gen import core, data as D, items as I, seedspec, settings as S  # noqa: E402
from rando.logic import sweep  # noqa: E402

DATA = D.load_dir()
SOMA_ALONE = {"swap": "never", "starts": ["soma"]}          # fast: one start, no swaps
FINALE = ("aria.loc.item_70", "aria.loc.item_71", "aria.loc.item_72")


def links_world():
    with open(os.path.join(ROOT, "crossings", "links-world.json"), encoding="utf-8") as f:
        return [{"exit": l["exit"], "arrival": l["arrival"]} for l in json.load(f)["links"]]


# The starts differ: no way back from the castle's start to the ship, so Soma's castle reaches the station only
# through the crossings of links-world.json, which ask for abilities.
TWO_STARTS = {"logic": {"castle_to_ship": False}, "crossings": {"mode": "links", "links": links_world()}}


@functools.lru_cache(maxsize=None)
def _gen(settings_json, seed):
    return core.generate(json.loads(settings_json), seed, DATA)


def gen(settings, seed):
    return _gen(json.dumps(settings, sort_keys=True), seed)


class TestBeatable(unittest.TestCase):
    def test_beatable_from_both_starts(self):
        """Seeds are beatable from Samus's start and from Soma's: by default, and where the starts differ (Soma's
        castle without its way back to the ship, the worlds joined by crossings)."""
        for settings, seed in ((TWO_STARTS, 0), (TWO_STARTS, 1), ({}, 1)):
            r = gen(settings, seed)                       # raises when a start's sweep fails
            self.assertEqual(sorted(r.report), ["samus", "soma"])
            for h, x in r.report.items():
                self.assertTrue(x["beatable"], (seed, h))
                self.assertEqual(x["missing"], [], (seed, h))

    def test_point_of_no_return(self):
        """No progression item lies behind the destruct sequence: the finale's locations (the Chaotic Realm's and
        Julius's pickups and the Chaotic Realm's enemies' drops) hold none, so the finale is reached with what was
        collected before it."""
        for settings, seed in ((SOMA_ALONE, 0), (SOMA_ALONE, 1), ({}, 1)):
            r = gen(settings, seed)
            finale = {lid for lid, L in r.world.locations.items() if L["node"] in r.world.after_ponr}
            self.assertTrue(set(FINALE) <= finale)
            self.assertEqual([l for l in r.needed_locs if l in finale], [], seed)
            self.assertTrue(all(x["finale_progression"] == [] for x in r.report.values()))


class TestMimicRoute(unittest.TestCase):
    def test_mimic_route_without_souls_refused(self):
        """R2 (lane GF, m14-goal-station.md 7; lane SX's SO-X ending: Soma's red, blue and yellow souls taken at the end
        of the mimic fight, until the Omega): a seed whose only way from the mimic fight to the Omega needs one of them
        is refused. Soma alone (swap rule never, his start), and a world whose way from the fight to the Flight Controls
        also asks for the Missiles (his red soul 0x520): the generator raises; the same seed with the repository's world
        is made."""
        from rando.logic import expr as X
        from rando.logic import world as WM
        self.assertTrue(gen(SOMA_ALONE, 0).report["soma"]["beatable"])
        real = core.world_for

        def needs_red(*a, **kw):
            W = real(*a, **kw)
            for e in W.edges:
                if e["from"] == WM.SAX and e["to"] == WM.CONTROLS:
                    e["req"] = X.all_of(e["req"], X.res("fusion.Missiles"))
            W._deps = {}
            return W
        core.world_for = needs_red
        try:
            with self.assertRaises(Exception) as cm:
                core.generate(SOMA_ALONE, 0, DATA)
            self.assertIn("soma", str(cm.exception))
        finally:
            core.world_for = real


class TestHeroes(unittest.TestCase):
    def test_foreign_items_go_to_their_owner(self):
        """SeedSpec gives every item to its owner (lane L's owner: Samus, Soma or the world), wherever it lies, and
        marks as foreign a hero's item in the other hero's world."""
        r = gen({}, 1)
        W = r.world
        n = collections.Counter()
        for l in r.spec["locations"]:
            it = l["item"]
            self.assertEqual(it["hero"], I.owner(W, it["id"]), l["id"])
            native = "samus" if l["world"] == "fusion" else "soma"
            self.assertEqual(l["foreign"], it["hero"] not in (native, "world"), l["id"])
            n[(l["world"], it["hero"])] += 1
        self.assertGreater(n[("aria", "samus")], 0)
        self.assertGreater(n[("fusion", "soma")], 0)

    def test_the_seeds_own_swap_rule(self):
        """The fill and the self-test sweep with the seed's own swap rule: with rule 0 (never), seeds are beatable
        with no swap, from Soma's start and, since either hero may win Graham's event (the lead, 2026-11-21), from
        Samus's too. SeedSpec writes lane S's byte: 2 (anywhere) by default since 2026-11-22 (the lead: "swap
        anywhere"; lane SW), 1 for "save_rooms"."""
        for seed in (0, 1, 2):
            r = gen(SOMA_ALONE, seed)
            self.assertEqual(r.spec["swap_rule"], 0)
            self.assertTrue(r.report["soma"]["beatable"])
        both = gen({"swap": "never"}, 1)
        self.assertEqual(sorted(both.report), ["samus", "soma"])
        self.assertTrue(all(x["beatable"] for x in both.report.values()))
        self.assertEqual(gen({}, 1).spec["swap_rule"], 2)
        self.assertEqual(S.resolve()["swap"], "anywhere")
        rooms = gen({"swap": "save_rooms"}, 1)
        self.assertEqual(rooms.spec["swap_rule"], 1)
        self.assertTrue(all(x["beatable"] for x in rooms.report.values()))
        self.assertEqual(S.SWAP_RULE, {"never": 0, "save_rooms": 1, "anywhere": 2})


class TestDrops(unittest.TestCase):
    def test_no_logic_item_at_a_drop(self):
        """Every enemy's drop is a location and may hold any item, but no item the logic needs (a drop is by chance):
        those are in canisters (the lead, 2026-11-21, and the Reading for every needed item)."""
        for settings, seed in ((SOMA_ALONE, 0), ({}, 1)):
            r = gen(settings, seed)
            drops = [l for l in r.spec["locations"] if l["id"].startswith("aria.drop.")]
            self.assertEqual(len(drops), 110 + 96)          # the soul drops and the item drop slots
            ids = {l["id"] for l in drops}
            self.assertEqual([l for l in r.needed_locs if l in ids], [], seed)
            kinds = collections.Counter(l["item"]["kind"] for l in drops)
            self.assertGreater(kinds["weapon"] + kinds["armor"] + kinds["item"], 0)   # not only souls
            self.assertTrue(all(x["drop_progression"] == [] for x in r.report.values()))

    def test_drops_by_kind(self):
        """The lead (2026-11-22): an enemy's soul drop holds only an Aria soul (or nothing, when the pool has no soul
        left for it); its item drop slots hold only items, Aria's or Samus's (tanks among them), or the enemy's own
        item; never a soul."""
        for settings, seed in ((SOMA_ALONE, 0), ({}, 1)):
            r = gen(settings, seed)
            souls = [l["item"] for l in r.spec["locations"] if l["id"].startswith("aria.drop.") and
                     ".item" not in l["id"][len("aria.drop."):]]
            items = [l["item"] for l in r.spec["locations"] if l["id"].startswith("aria.drop.") and
                     ".item" in l["id"][len("aria.drop."):]]
            self.assertEqual((len(souls), len(items)), (110, 96))
            self.assertEqual([i for i in souls if i["kind"] not in I.SOUL_KINDS and i["id"] != "aria.no_soul"], [])
            self.assertEqual([i for i in items if i["kind"] in I.SOUL_KINDS or i["hero"] == "world"
                              or i["kind"] == "special"], [])
            self.assertGreater(sum(i["kind"] in I.SOUL_KINDS for i in souls), 0, seed)
            self.assertGreater(sum(i["kind"] == "tank" for i in items), 0, seed)     # Samus's tanks at item slots

    def test_drop_items_in_the_pool(self):
        """The lead (2026-11-23): "Items that are given only as drops should still exist in the item pool like any
        other"; "Shuffle Aria's drops in". Every item slot's own item is in the pool (the Muramasa, Lubicant's, given
        only as a drop, among them) and no item slot keeps its own drop."""
        from rando.gen import fill as F
        for settings, seed in ((SOMA_ALONE, 0), ({}, 1)):
            r = gen(settings, seed)
            own = F.drop_items(r.world)
            self.assertEqual(len(own), 96)
            self.assertEqual([l["id"] for l in r.spec["locations"] if l["item"]["id"] == "aria.own_drop"], [], seed)
            placed = collections.Counter(l["item"]["id"] for l in r.spec["locations"])
            placed.update(i["id"] for i in r.spec["left_out"])
            self.assertGreater(placed["aria.321"], 0, seed)               # the Muramasa
            # left out: a restorative, or a copy of Aria's equipment placed elsewhere; and each drop item is
            # somewhere (mutation copies_any)
            at = collections.Counter(l["item"]["id"] for l in r.spec["locations"])
            left = [i for i in r.spec["left_out"] if i["kind"] != "item" and not (i["kind"] in ("weapon", "armor")
                                                                                and at[i["id"]] > 0)]
            self.assertEqual(left, [], seed)
            self.assertEqual(sorted({it.name for it in own if at[it.id] == 0}), [], seed)

    def test_every_soul_drop_holds_a_soul(self):
        """The lead (2026-11-22): "All Aria enemies need to have a soul drop. Excess can go in canisters". Every soul
        drop holds a soul. The surplus souls go to soul drops first: while any soul drop holds a second copy, no
        surplus soul is in a canister. A soul at two soul drops is a surplus one, never one the logic needs."""
        for settings, seed in ((SOMA_ALONE, 0), ({}, 1)):
            r = gen(settings, seed)
            soul_drop = lambda lid: lid.startswith("aria.drop.") and ".item" not in lid[len("aria.drop."):]  # noqa
            sd = [l["item"] for l in r.spec["locations"] if soul_drop(l["id"])]
            self.assertEqual([i["id"] for i in sd if i["kind"] not in I.SOUL_KINDS], [], seed)
            twice = {i for i, n in collections.Counter(x["id"] for x in sd).items() if n > 1}
            self.assertEqual(twice & set(r.progression), set(), seed)
            in_canisters = [l["item"]["id"] for l in r.spec["locations"] if not l["id"].startswith("aria.drop.")
                            and l["item"]["kind"] in I.SOUL_KINDS and l["item"]["id"] not in r.progression]
            if twice:
                self.assertEqual(in_canisters, [], seed)

    def test_book_souls_at_their_enemy_and_in_a_canister(self):
        """Each book names its soul and the enemy that drops it; that enemy's drop holds the soul, and a canister (a
        fixed spot, not a drop) holds a second copy, which the sweep collects."""
        for settings, seed in ((SOMA_ALONE, 0), ({}, 1)):
            r = gen(settings, seed)
            by = {l["id"]: l for l in r.spec["locations"]}
            g = r.spec["goal"]["graham"]
            for b in g["books"]:
                s = g["souls"][b["colour"]]
                self.assertTrue(s["drop"].startswith("aria.drop."), (seed, s))
                self.assertEqual(by[s["drop"]]["item"]["name"], s["soul"])
                self.assertEqual(s["holder"], seedspec.enemy_of(r.world, I.Catalogue(DATA.json("pool")), s["drop"]))
                self.assertEqual(b["text"], "%s (%s)" % (s["soul"], s["holder"]))
                self.assertFalse(s["location"].startswith("aria.drop."), (seed, s))
                self.assertEqual(by[s["location"]]["item"]["name"], s["soul"])
                self.assertIn(s["location"], r.report[r.spec["starts"]["select"][0]]["collected"])

    def test_surplus_tanks_at_drops(self):
        """Only the copies the logic can need are needed: the largest count any requirement asks for (lane L's
        requirements, each hero's table). The other tanks are surplus, and some sit at drops; the seed is still
        beatable with every drop ignored, from each start."""
        r = gen({}, 1)
        pool = collections.Counter(l["item"]["id"] for l in r.spec["locations"])
        for tank in ("fusion.MissileTank", "fusion.EnergyTank"):
            self.assertLess(r.counted[tank], pool[tank], tank)
        at_drops = [l for l in r.spec["locations"] if l["id"].startswith("aria.drop.") and l["item"]["kind"] == "tank"]
        self.assertGreater(len(at_drops), 0)
        W = r.world
        ignore = {l["id"] for l in r.spec["locations"] if l["id"].startswith("aria.drop.")}
        placement = {l["id"]: l["item"]["id"] for l in r.spec["locations"] if l["id"] not in ignore}
        start = [d["id"] for d in r.spec["starts"]["samus"]["items"] + r.spec["starts"]["soma"]["items"]]
        for h in ("samus", "soma"):
            self.assertTrue(sweep(W, placement, start_hero=h, starting=start,
                                  swap=r.spec["settings"]["swap"]).beatable, h)     # the seed's own rule
            self.assertTrue(r.report[h]["beatable_without_drops"], h)

    def test_kicker_skeleton_in_the_pool(self):
        """Kicker Skeleton is in the pool again and Grave Keeper stays Soma's from New (the lead, 2026-11-21)."""
        r = gen({}, 1)
        self.assertEqual([d["name"] for d in r.spec["starts"]["soma"]["items"] if d["hero"] == "soma"],
                         ["Grave Keeper"])
        self.assertEqual(sum(l["item"]["name"] == "Kicker Skeleton" for l in r.spec["locations"]), 1)


class TestCrossings(unittest.TestCase):
    def test_default_crossings_beatable_from_both_starts(self):
        """The lead's default crossings (lane X's preset "default": every Aria transition, the six numbered tubes,
        the six main elevators; pairing "cross-first", provisional) are the default; seeds are beatable from both
        starts over many seeds, each with its own link table; every preset is offered; SeedSpec holds the table and
        X's resolved settings; the seed code carries the crossing settings."""
        tables = set()
        for seed in range(6):
            r = gen({}, seed)
            L = r.spec["links"]
            self.assertEqual((L["crossings"]["preset"], L["crossings"]["pairing"]), ("default", "cross-first"))
            self.assertGreaterEqual(len(L["links"]), 30)
            self.assertTrue(all(x["beatable"] and not x["missing"] for x in r.report.values()), seed)
            tables.add(json.dumps(L["links"], sort_keys=True))
        self.assertEqual(len(tables), 6)
        for preset, n in (("vanilla", 0), ("sectors", 24), ("all", 30)):
            r = gen({"crossings": {"version": 1, "preset": preset}}, 1)
            self.assertGreaterEqual(len(r.spec["links"]["links"]), n, preset)
            if preset == "vanilla":
                self.assertEqual(r.spec["links"]["links"], [])
        mine = {"crossings": {"version": 1, "preset": "all", "pairing": "any", "keep_vanilla": ["aria/bound-07-38-left"]}}
        self.assertEqual(S.decode(S.encode(5, mine, DATA.tag))[1]["crossings"], mine["crossings"])

    def test_two_way_castle_crossings(self):
        """Round R2 (lane X2; the lead, 2026-11-22: every castle crossing two-way): a seed links both ends of each
        castle boundary (the transition room's door and the neighbour's door into it), and lane L's world leaves
        neither end its vanilla way: from each linked end's node the only way through that door is the crossing,
        so walking through and turning straight back returns where the hero was."""
        n = 0
        for seed in (0, 1):
            r = gen({}, seed)
            W = r.world
            to = {l["exit"]: l["arrival"] for l in r.spec["links"]["links"]}
            self.assertNotIn("one_way_neighbours", r.spec["links"])
            for x, a in to.items():
                self.assertEqual(to.get(a), x, (seed, x))                    # coupled: back where he was
                if not x.startswith("aria/"):
                    continue
                if x.startswith("aria/cem-"):                # batch 14: the Cemetery's boundary, its two doors
                    self.assertTrue({"aria/cem-07-13-left", "aria/cem-07-10-right"} <= set(to), (seed, x))
                else:
                    room, side = x.split("-", 1)[1].rsplit("-", 1)
                    self.assertIn("aria/%s-%s-%s" % ("nbr" if x.startswith("aria/bound-") else "bound", room, side),
                                  to, (seed, x))                            # the boundary's other end linked too
                end = W.ends[x]
                kind = "pair" if end["side"] == "far" else "near"
                back = [e for e in W.out[end["node"]] if e.get("kind") == kind]
                self.assertEqual(back, [], (seed, x))
                n += 1
        self.assertGreater(n, 60)


# The link table of the lead's seed of release 344b (AOF1-zKqLNrEwtDQwNjI3NzO0NDE1NNapVkpOLC7JSY0vSMxJLSlJVbJSKq7MLcjIz
# 6tUqtVRMjYxSVKKBQA, the lead's playtest of 2026-11-27): its 45 crossings, each pair two coupled one-way links. It shut
# the Chapel, the Dance Hall, the Underground Cemetery and the Forbidden Area's 10-00 side in a ring with the hallways
# 00-28, 07-38 and 03-23, whose only way in was the Forbidden Area entered at 10-01 (closed until its button is pressed
# from inside): 27 locations and 18 enemy drops unreached from both starts with every item
# (docs/design/m14-randomizer.md 11).
LEAD_344B = (("fusion/s4-s6-tube-s4", "aria/bound-00-27-left"), ("fusion/s5-s6-tube-s6", "aria/nbr-09-24-right"),
             ("fusion/s3-s5-tube-s5", "aria/nbr-01-13-right"), ("fusion/s1-s3-tube-s3", "aria/nbr-04-15-right"),
             ("fusion/s2-s4-tube-s2", "aria/bound-10-07-left"), ("fusion/s1-s2-tube-s1", "aria/nbr-00-29-right"),
             ("fusion/s1-s2-tube-s2", "aria/bound-01-13-right"), ("fusion/s3-s5-tube-s3", "aria/bound-09-24-right"),
             ("fusion/s2-s4-tube-s4", "aria/nbr-06-34-left"), ("fusion/s1-west-tube", "aria/nbr-00-27-left"),
             ("fusion/s5-s6-tube-s5", "aria/bound-00-29-right"), ("fusion/s4-s6-tube-s6", "aria/nbr-00-30-left"),
             ("aria/nbr-09-24-left", "fusion/md-s5-elev-s5"), ("fusion/md-s2-elev-md", "aria/nbr-00-07-right"),
             ("fusion/md-s3-elev-md", "aria/nbr-10-07-left"), ("fusion/md-s6-elev-md", "aria/bound-00-07-right"),
             ("aria/nbr-00-30-right", "fusion/md-s6-elev-s6"), ("aria/bound-00-30-left", "fusion/md-s5-elev-md"),
             ("fusion/md-s2-elev-s2", "aria/bound-09-24-left"), ("aria/bound-06-34-left", "fusion/md-s1-elev-md"),
             ("fusion/md-s4-elev-md", "aria/bound-02-13-left"), ("aria/nbr-02-13-left", "fusion/md-s4-elev-s4"),
             ("fusion/md-s1-elev-s1", "aria/bound-04-15-right"), ("aria/bound-00-30-right", "fusion/md-s3-elev-s3"),
             ("aria/bound-06-34-right", "aria/nbr-07-38-right"), ("aria/bound-10-07-right", "aria/nbr-03-23-right"),
             ("aria/bound-00-04-right", "aria/nbr-00-28-right"), ("aria/bound-00-27-right", "aria/nbr-06-34-right"),
             ("aria/bound-02-13-right", "aria/nbr-00-27-right"), ("aria/bound-00-34-right", "aria/nbr-02-13-right"),
             ("aria/bound-00-32-right", "aria/nbr-00-34-right"), ("aria/bound-00-28-right", "aria/nbr-10-07-right"),
             ("aria/bound-07-38-right", "aria/nbr-00-32-right"), ("aria/bound-03-23-right", "aria/cem-07-13-left"),
             ("aria/nbr-00-04-left", "aria/bound-04-15-left"), ("aria/nbr-00-07-left", "aria/bound-00-28-left"),
             ("aria/bound-00-34-left", "aria/nbr-00-29-left"), ("aria/bound-01-13-left", "aria/nbr-00-28-left"),
             ("aria/bound-07-38-left", "aria/nbr-03-23-left"), ("aria/nbr-00-32-left", "aria/bound-00-04-left"),
             ("aria/nbr-00-04-right", "aria/nbr-07-38-left"), ("aria/cem-07-10-right", "aria/bound-00-29-left"),
             ("aria/bound-00-32-left", "aria/nbr-04-15-left"), ("aria/nbr-01-13-left", "aria/bound-03-23-left"),
             ("aria/nbr-00-34-left", "aria/bound-00-07-left"))


def _lead_links():
    return [{"exit": x, "arrival": y} for a, b in LEAD_344B for x, y in ((a, b), (b, a))]


def _every(W, cat, s, pool):
    """Every item from New: the pool's, the drops' own, the start items."""
    from rando.gen import fill as F
    return [it.id for it in pool + F.drop_items(W) + cat.start_items(s)]


class TestReach(unittest.TestCase):
    def test_every_location_reached(self):
        """Lane R, batch 16 (the lead, 2026-11-27: "All areas should be reachable in every seed"; the Reading: enemy
        drops count as locations): the generator refuses a link table that leaves any location unreachable from
        either start with every item. The lead's 344b table is refused; over default and "all" seeds the table kept
        reaches every location from both starts (the test's own sweep, holding every item); seeds 0 and 1 reach every
        location from both starts with their own placements; with the default settings the world without crossings
        reaches every location (so no location is excused)."""
        from rando.gen import fill as F
        with self.assertRaises(F.FillError) as cm:
            core.generate({"crossings": {"mode": "links", "links": _lead_links()}}, 1, DATA)
        self.assertIn("cut off", str(cm.exception))
        cat = I.Catalogue(DATA.json("pool"))
        for settings, seeds in (({}, range(40)), ({"crossings": {"version": 1, "preset": "all"}}, range(20))):
            s = S.resolve(settings)
            for seed in seeds:
                pool, _ = I.build_pool(cat, s, core._stream(seed, s, DATA, "chaos ring").random())
                goal = F.roll_goal_souls(cat, core._stream(seed, s, DATA, "graham"), s)
                links, _, W, base = core.link_table(s, seed, DATA, goal, cat, pool)
                self.assertEqual(base, {"samus": [], "soma": []}, seed)
                # the placements made before the fill (lane V: the vampire Metroid behind Graham, never in the pool,
                # which go mode needs) stand where they are, as in the generator's own sweep (Filler.run)
                fixed = {lid: it.id for lid, it in cat.fixed(s).items()}
                for h in s["starts"]:
                    r = sweep(W, fixed, start_hero=h, starting=_every(W, cat, s, pool), swap=s["swap"])
                    self.assertTrue(r.beatable, (settings, seed, h))
                    self.assertEqual(sorted(set(W.locations) - r.locations_reached), [], (settings, seed, h))
        for seed in (0, 1):
            r = gen({}, seed)
            placement = {l["id"]: l["item"]["id"] for l in r.spec["locations"]}
            for h in ("samus", "soma"):
                res = sweep(r.world, placement, start_hero=h, starting=[i["id"] for i in r.spec["starts"][h]["items"]],
                            swap=r.spec["settings"]["swap"])
                self.assertEqual(sorted(set(r.world.locations) - res.locations_reached), [], (seed, h))
                self.assertEqual(r.report[h]["unreached"], [], (seed, h))

    def test_settings_that_excuse_locations(self):
        """With swaps never and Soma alone, the world without crossings already leaves some station locations to
        Samus (her own abilities; VERIFIED 2026-11-27: ten); the rule asks every link table for the rest, and the
        seed's report and spoiler name the ten."""
        r = gen(SOMA_ALONE, 0)
        gone = r.report["soma"]["unreached"]
        self.assertTrue(gone and all(l.startswith("fusion.") for l in gone), gone)
        self.assertIn("Not reachable from Soma's start", r.spoiler)


def _readable(spoiler):
    """The spoiler without its last section (the link table by end id, kept for tools)."""
    from rando.gen import spoiler as SP
    return spoiler.split(SP.LINK_IDS)[0]


class TestSpoilerNames(unittest.TestCase):
    """Lane R, batch 16 (the lead, 2026-11-27: "Change the spoiler log to have more comprehensible area names"):
    areas by the games' own names, locations as "area - place", crossing ends by area, room and side; the ids kept
    for tools (each location line ends with its id; the last section is the link table by end id)."""
    FUSE = re.compile(r"\b(InnerCorridor|TopFloor|Cemetary|DanceHall|FloatingGardens|ClockTower|EasternReservoir|"
                      r"InnerQuarters|Chaotic -|Forbidden -)|(?<!Underground )Reservoir -|(?<!The )Arena -")

    def test_areas_and_locations(self):
        from rando.gen import names, spoiler as SP
        r = gen({}, 1)
        text = _readable(r.spoiler)
        self.assertIsNone(self.FUSE.search(text), self.FUSE.search(text))
        self.assertEqual(len(names.CASTLE), 13)
        fuse = {n["area"] for k, n in r.world.nodes.items() if k.startswith("aria:") and n.get("area")}
        self.assertLessEqual(fuse, set(names.FUSE))
        got = SP.location_items(r.spoiler)
        self.assertEqual(got, {l["id"]: l["item"]["name"] for l in r.spec["locations"]})
        N = names.Names(r.world)
        areas = set(names.CASTLE) | set(names.STATION)
        cem = set()
        for lid in r.world.locations:
            a = N.area_of(lid)
            self.assertTrue(a and set(a.split(", ")) <= areas, (lid, a))
            if a == "Underground Cemetery":
                cem.add(lid)
            self.assertNotIn("  ", N.location(lid), lid)           # location_items splits at two spaces
            if not lid.startswith("aria.drop."):
                self.assertTrue(N.location(lid).startswith(a + " - ") or N.location(lid).startswith(a + " ("), lid)
                self.assertIn("    " + N.location(lid), text)
        self.assertTrue({"aria.loc.item_51", "aria.loc.item_5b", "aria.loc.item_5c", "aria.loc.item_5d"} <= cem)
        self.assertTrue(any(l.startswith("aria.drop.") for l in cem))       # the Cemetery's own enemies

    def test_crossings_in_words(self):
        """Every crossing end of lane X's table in words, each one distinct and in an area of the games' own names;
        the seed's crossings by area, both ways, none by its id; the ids at the end."""
        from rando.gen import crossing_ends as CE, names
        xw = CE.world(DATA.json("crossing_ends"))
        N = names.Names(gen({}, 1).world, xw)
        areas = set(names.CASTLE) | set(names.STATION)
        said = {}
        for k in xw.table:
            n = CE.wl().end_name(xw, k)
            d = N.end(n)
            self.assertIn(d.split(", ")[0], areas, (n, d))
            self.assertNotIn(n, d)
            said.setdefault(d, []).append(n)
        self.assertEqual([v for v in said.values() if len(v) > 1], [])
        self.assertEqual(N.end("aria/bound-01-13-right"), "Chapel, hallway 01-13, right door")
        self.assertEqual(N.end("fusion/s3-s5-tube-s3"), "Sector 3 (PYR), the tube to Sector 5 (ARC)")
        self.assertEqual(N.end("aria/nbr-01-13-left"), "Chapel, room 01-00, right door (into hallway 01-13)")
        r = gen({}, 1)
        text = _readable(r.spoiler)
        self.assertNotIn("aria/", text)
        self.assertNotIn("fusion/", text)
        for ln in r.spec["links"]["links"]:
            self.assertIn("    %s  ->  %s" % (N.end(ln["exit"]), N.end(ln["arrival"])), text)
            self.assertIn("  %s  ->  %s" % (ln["exit"], ln["arrival"]), r.spoiler.split(text)[1])

    def test_names_against_the_logic(self):
        """The Cemetery as an area of its own matches the logic: every enemy place in sector 7 lies at a Fuse node of
        the Cemetery exactly when its room is one of the thirteen of m15-compass.md 2.3 (VERIFIED, the vanilla ROM's
        door lists); each castle pickup's Fuse area is a castle area."""
        from rando.gen import names
        drops = DATA.json("logic:drops")["drops"]
        cem_rooms = {13, 16, 22, 34, 35, 36, 37, 41, 51, 52, 53, 54, 55}
        n = 0
        for d in drops.values():
            for p in d["places"]:
                sector, room = (int(x) for x in p["room"].split("-"))
                fuse = p["node"].split(":", 1)[1].split("/")[0]
                self.assertEqual(names.castle_area(fuse), "Underground Cemetery" if sector == 7 and room in cem_rooms
                                 else names.CASTLE[sector], p)
                n += 1
        self.assertGreater(n, 200)


class TestOutput(unittest.TestCase):
    def test_deterministic(self):
        """The same (settings, seed, data) gives the same SeedSpec and spoiler, whatever Python's hash seed; another
        seed gives another (the subprocesses have no ROM configured); the seed code gives back the seed and the
        settings."""
        a, b = core.generate(SOMA_ALONE, 3, DATA), core.generate(SOMA_ALONE, 3, DATA)
        self.assertEqual(a.spec_json(), b.spec_json())
        self.assertEqual(a.spoiler, b.spoiler)
        self.assertNotEqual(a.spec_json(), gen(SOMA_ALONE, 4).spec_json())
        prog = ("import sys, hashlib; sys.path.insert(0, %r); from rando.gen import core, data; "
                "print(hashlib.sha256(core.generate(%r, 3, data.load_dir()).spec_json().encode()).hexdigest())"
                % (TOOLS, SOMA_ALONE))
        out = set()
        for hs in ("0", "4242"):
            env = dict(os.environ, PYTHONHASHSEED=hs, ARIA_ROM="/nonexistent/aria.gba",   # and no ROM is read
                       FUSION_ROM="/nonexistent/fusion.gba")
            out.add(subprocess.run([sys.executable, "-c", prog], env=env, capture_output=True, text=True,
                                   check=True).stdout.strip())
        self.assertEqual(out, {hashlib.sha256(a.spec_json().encode()).hexdigest()})
        seed, s, tag = S.decode(a.code)
        self.assertEqual((seed, s, tag), (3, S.resolve(SOMA_ALONE), DATA.tag))
        self.assertLess(len(S.encode(1, {}, DATA.tag)), 40)
        mine = {"metroids": 3, "swap": "never", "crossings": {"mode": "links", "links": [
            {"exit": "fusion/s1-west-tube", "arrival": "aria/dance-hall-03-23"}]}}
        self.assertEqual(S.decode(S.encode(7, mine, "abcd"))[1], S.resolve(mine))
        bad = a.code[:-2] + ("A" if a.code[-2] != "A" else "B") + a.code[-1]
        with self.assertRaises(S.SettingsError):
            S.decode(bad)

    def test_data_version_hashes_the_sources(self):
        """The data version hashes the placement-deciding sources (gen/data.py SOURCE_DIRS, SOURCE_FILES; the
        integration, R2 batch 3): fill.py, the logic and world_links.py are among them, the default is the package's
        own files, and one changed byte of fill.py's text (in memory) changes the data version and the seed code's
        tag."""
        src = D.source_texts()
        for p in ("tools/rando/gen/fill.py", "tools/rando/gen/core.py", "tools/rando/logic/reach.py",
                  "tools/rando/logic/world.py", "tools/world_links.py"):
            self.assertIn(p, src)
        self.assertFalse([p for p in src if not p.endswith(".py")])
        self.assertEqual(D.Data(DATA.texts, src).version, DATA.version)
        fill = bytearray(src["tools/rando/gen/fill.py"])
        fill[len(fill) // 2] ^= 0x01
        changed = D.Data(DATA.texts, dict(src, **{"tools/rando/gen/fill.py": bytes(fill)}))
        self.assertNotEqual(changed.version, DATA.version)
        self.assertNotEqual(changed.tag, DATA.tag)
        self.assertNotEqual(D.Data(DATA.texts, {}).version, DATA.version)      # no sources: another version

    def test_seedspec_schema(self):
        """SeedSpec matches its schema, which is the one docs/design/m14-seedspec.md prints; the header, the swap
        rule byte, MARS's naming of the station's locations and the books' text are filled in."""
        r = gen({}, 1)
        seedspec.validate(r.spec)
        self.assertEqual(r.spec["header"], {"title": "AOF RANDO", "game_code": "AOFE"})
        for b in r.spec["goal"]["graham"]["books"]:
            soul = r.spec["goal"]["graham"]["souls"][b["colour"]]
            self.assertEqual(b["text"], "%s (%s)" % (soul["soul"], soul["holder"]))
        mars = collections.Counter(l["ref"].get("mars") for l in r.spec["locations"] if l["world"] == "fusion")
        self.assertEqual(mars, {"major": 23, "minor": 103})
        broken = copy.deepcopy(r.spec)
        del broken["locations"][0]["item"]["hero"]
        with self.assertRaises(seedspec.SpecError):
            seedspec.validate(broken)
        with open(os.path.join(ROOT, "docs", "design", "m14-seedspec.md"), encoding="utf-8") as f:
            doc = f.read()
        m = re.search(r"<!-- schema -->\s*```json\n(.*?)\n```", doc, re.S)
        self.assertIsNotNone(m, "the doc's schema block")
        self.assertEqual(json.loads(m.group(1)), json.loads(json.dumps(seedspec.SCHEMA)))

    def test_pool_and_placement(self):
        """Every item of the pool is placed once (Graham's three souls twice), with drops as locations nothing is
        left out, and the rest is the filler. Graham's souls are one of each colour."""
        cat = I.Catalogue(DATA.json("pool"))
        pool, _ = I.build_pool(cat, S.resolve({}), 0.5)
        self.assertEqual(len(pool), 128 + 204)            # Samus 18 + 4 + 101 + 5 Metroids; Soma's round-6 pool
        #                                                   and the Winged Skeleton (the lead, 2026-11-22: "Yes")
        r = gen({}, 1)
        # the seed's own Chaos Ring draw (1 seed in 32; seed 1 draws it since the Winged Skeleton joined the pool):
        # the pool the seed placed, the Chaos Ring in a Mana Prism's place when it is drawn
        if r.spec["chaos_ring"]:
            pool, _ = I.build_pool(cat, S.resolve({}), 0.0)
        from rando.gen import fill as F
        self.assertEqual(len(r.spec["locations"]), 450)   # lane L's 244 fixed spots, 110 soul drops, 96 item slots
        got = collections.Counter(l["item"]["id"] for l in r.spec["locations"])
        want = collections.Counter(it.id for it in pool)
        want.update(it.id for it in F.drop_items(r.world))          # 2026-11-23: Aria's drop items join the pool
        want.update(cat.get("soma", s["soul"]).id for s in r.spec["goal"]["graham"]["souls"].values())
        want.update([cat.vampire.id])                               # lane V: placed before the fill, not a pool item
        want.subtract(collections.Counter(i["id"] for i in r.spec["left_out"]))
        extra = got - want
        self.assertEqual(want - got, collections.Counter())
        # the rest: the filler (a canister), the enemy's own item (an item slot), nothing (a soul drop), and second
        # copies of surplus souls at soul drops (the lead, 2026-11-22: every enemy has a soul drop)
        at_soul_drops = {l["item"]["id"] for l in r.spec["locations"] if l["id"].startswith("aria.drop.")
                         and ".item" not in l["id"][len("aria.drop."):]}
        self.assertLessEqual(set(extra) - {cat.filler.id, "aria.own_drop", "aria.no_soul"}, at_soul_drops)
        for d in r.spec["left_out"]:                    # a restorative, or a copy of equipment placed elsewhere
            self.assertTrue(d["kind"] == "item" or d["kind"] in ("weapon", "armor") and got[d["id"]] > 0, d)
        for colour, soul in r.spec["goal"]["graham"]["souls"].items():
            self.assertEqual(cat.get("soma", soul["soul"]).kind, colour + " soul")
            self.assertTrue(soul["location"].startswith(("fusion.loc.", "aria.loc.")))

    def test_browser_safe(self):
        """The generator imports only Python's standard library, lane L's logic and lane X's world_links (Pyodide),
        never subprocess; only the loader opens files; the link generator runs from the crossing ends' data file
        (no ROM)."""
        allowed = {"base64", "binascii", "collections", "copy", "hashlib", "json", "os", "random", "re", "zlib",
                   "world_links"}
        rdir = os.path.join(TOOLS, "rando", "gen")
        for name in sorted(os.listdir(rdir)):
            if not name.endswith(".py") or name.startswith("make_"):   # build-time scripts
                continue
            with open(os.path.join(rdir, name), encoding="utf-8") as f:
                src = f.read()
            for node in ast.walk(ast.parse(src)):
                if isinstance(node, ast.Import):
                    mods = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    mods = [node.module]
                else:
                    continue
                for m in mods:
                    self.assertIn(m.split(".")[0], allowed, (name, m))
            if name != "data.py":
                self.assertNotIn("open(", src, name)


class TestWeights(unittest.TestCase):
    """The lead (2026-11-26): Samus's weapons, beams above all, earlier; Malphas, Buer and Bombs earlier than
    Hippogryph, the Giant Bat, Mandragora, Bomber Armor and Power Bombs (fill.py EARLY_WEIGHT). Over seeds 1-12 from
    Samus's start (lane L's spheres, as the spoiler's): her first beam's sphere averages at most 1, and the first group's
    three quarters of a sphere earlier than the second's at least (the history below). Lane D's first measurement: 0.17 and 1.06 against 3.83; without the weights 2.83
    and 3.33 against 4.63 (the mutation weights_off fails both). Lane D2 (2026-11-26): the margin was two spheres, but
    over six seeds it moves with every data version (any change to the generator's or the patcher's sources reshuffles
    every seed): 1.93 at one of lane D2's trees and 0.92 at its last (3.78 against 4.70), while seeds 1-40 give 2.00
    and 1.70 (tools/spikes/arena-candle/spheres_40.py). Every window of six consecutive seeds in 1-40, at both trees,
    has a margin of 0.74 or more with the weights; without them (seeds 1-20, the last tree) every window's is 0.16 or
    less (seeds 1-6: beam 1.50, 2.67 against 2.10). So half a sphere. Lane I2 (2026-11-26, batch 14's merged tree,
    data version 8be8e7d7 without a bundle): six seeds are too few. Seeds 1-6 gave a margin of 0.10 with the weights
    (it failed) and 0.79 with weights_off, beam 0.83 (it passed); seeds 1-12 give 1.08, beam 0.17, and 0.45, beam
    1.08 without them (both assertions fail). Every twelve-seed window of seeds 1-40 has 1.08 or more, beam 0.50 or
    less, with the weights (scratch measurement, as spheres_40.py). So seeds 1-12, and (the coordinating session) a
    margin of three quarters of a sphere, room on both sides of 1.08 and 0.45; the beam's threshold as it was."""

    def first(self, seed, names):
        from rando.logic.reach import spheres
        r = gen({}, seed)
        items = {l["id"]: l["item"] for l in r.spec["locations"]}
        sph, _ = spheres(r.world, {k: v["id"] for k, v in items.items()}, start_hero="samus",
                         starting=[i["id"] for i in r.spec["starts"]["samus"]["items"]],
                         swap=r.spec["settings"]["swap"])
        return next(k for k, sp in enumerate(sph) if any(items[l]["name"] in names for l in sp))

    def test_earlier(self):
        beams = {"Charge Beam", "Wide Beam", "Plasma Beam", "Wave Beam", "Ice Beam"}
        seeds = range(1, 13)
        beam = sum(self.first(k, beams) for k in seeds) / len(seeds)
        early = [self.first(k, {n}) for k in seeds for n in ("Malphas", "Buer", "Bombs")]
        late = [self.first(k, {n}) for k in seeds for n in ("Hippogryph", "Giant Bat", "Mandragora", "Bomber Armor",
                                                             "Power Bombs")]
        early, late = sum(early) / len(early), sum(late) / len(late)
        self.assertLessEqual(beam, 1, beam)
        self.assertLess(early + 0.75, late, (early, late))


class TestCompass(unittest.TestCase):
    """The compass's counted locations (lane CP, docs/design/m15-compass.md): the lead's list is the pool's eighteen
    Samus items; a location counts exactly when it is a fixed spot (never a drop) holding a soul, a book, one of those
    or the charged swing; the setting switches the number, not the list."""

    def test_lead_list_is_the_pools(self):
        from rando.gen import compass
        pool = json.loads(DATA.texts["pool"])
        self.assertEqual(sorted(compass.LEAD_SAMUS.values()), sorted(pool["samus"]["ability"]))
        self.assertEqual(len(compass.LEAD_SAMUS), 18)
        self.assertTrue(all(b.startswith(compass.BOOK_PREFIX) for b in pool["books"].values()))

    def test_counted_locations(self):
        r = gen({}, 1)
        c = r.spec["compass"]
        self.assertTrue(c["on"])
        want = []
        for loc in r.spec["locations"]:
            it = loc["item"]
            fixed = not loc["id"].startswith("aria.drop.")
            if fixed and (it["kind"].endswith(" soul") or it["name"].startswith("Ancient Book")
                          or (it["hero"] == "samus" and it["kind"] == "ability") or it["id"] == "aria.charged_swing"):
                want.append(loc["id"])
        self.assertEqual(c["locations"], want)
        kinds = collections.Counter(next(l for l in r.spec["locations"] if l["id"] == i)["item"]["kind"]
                                    for i in c["locations"])
        self.assertEqual(kinds["ability"], 18)
        self.assertEqual(kinds["special"], 1)
        self.assertFalse([i for i in c["locations"] if i.startswith("aria.drop.")])

    def test_setting(self):
        off = gen({"compass": False}, 1)
        on = gen({}, 1)
        self.assertFalse(off.spec["compass"]["on"])
        self.assertEqual(off.spec["compass"]["locations"], on.spec["compass"]["locations"])
        self.assertEqual(off.spec["locations"], on.spec["locations"])
        with self.assertRaises(S.SettingsError):
            S.resolve({"compass": 1})


class TestVampire(unittest.TestCase):
    """The vampire Metroid (lane V, 2026-11-27; docs/design/m14-vampire-metroid.md). The lead: "Always replace the
    vanilla Black Panther canister behind Graham with an 'Evil vampire baby metroid' So if the player chooses 5 metroids
    to win, 5 will be scattered as usual, but they will need 5 + the 1 vampire metroid behind Graham to win"."""
    WHERE = "aria.loc.item_66"                    # Fuse's TopFloor - Boss Black Panther (room 09-00)
    VAMPIRE = "fusion.Vampire Metroid"

    def test_behind_graham_in_every_seed(self):
        """The location holds the vampire Metroid, outside the fill (no needed copy of the fill's there); go mode's
        count is the scattered ones and it (5 chosen: 6); Black Panther is placed elsewhere; the spoiler names it in
        the goal and at its location. Mutation vampire_in_pool (the fill places it, anywhere) fails it."""
        cat = I.Catalogue(DATA.json("pool"))
        self.assertEqual((cat.vampire.id, cat.vampire_location), (self.VAMPIRE, self.WHERE))
        for settings, seed in (({}, 1), (SOMA_ALONE, 0), ({}, 2)):
            with self.subTest(seed=seed, settings=settings):
                r = gen(settings, seed)
                locs = {l["id"]: l for l in r.spec["locations"]}
                self.assertEqual(locs[self.WHERE]["label"], "TopFloor - Boss Black Panther")
                self.assertEqual(locs[self.WHERE]["item"], {"hero": "world", "kind": "metroid",
                                                            "name": "Vampire Metroid", "id": self.VAMPIRE,
                                                            "mars": "INFANT_METROID"})
                self.assertFalse(locs[self.WHERE]["foreign"])
                self.assertEqual([i for i, l in locs.items() if l["item"]["id"] == self.VAMPIRE], [self.WHERE])
                self.assertEqual(r.spec["goal"]["metroids"], {"count": 6, "required": 6, "vampire": self.WHERE})
                self.assertNotIn(self.WHERE, r.needed_locs)
                self.assertTrue([i for i, l in locs.items() if l["item"]["name"] == "Black Panther"])
                # in lane R's plain names (batch 16's integration): the goal's line and the location's, which
                # location_items reads like every other
                self.assertIn("The vampire Metroid: Top Floor - Boss Black Panther (behind Graham), one of the 6",
                              r.spoiler)
                self.assertIn("5 Metroids scattered, 6 needed", r.spoiler)
                self.assertRegex(r.spoiler, r"\n    Top Floor - Boss Black Panther +Vampire Metroid \(the world's "
                                            r"metroid\) +\[aria\.loc\.item_66\]\n")
                from rando.gen import spoiler as SP
                self.assertEqual(SP.location_items(r.spoiler)[self.WHERE], "Vampire Metroid")

    def test_go_mode_needs_it_and_it_is_behind_graham(self):
        """In the seed's own world (the generator's settings): with every other item go mode is not reached without
        the vampire Metroid, and is with it at its location; its location is reached only once Graham is beaten (with
        one of his rolled souls missing it is not). Mutation vampire_uncounted (the world's goal on the scattered
        ones alone) fails it."""
        r = gen({}, 1)
        W = r.world
        rest = [i for i in W.items if i not in (self.VAMPIRE, "fusion.Nothing")]
        rest += ["fusion.EnergyTank", "fusion.MissileTank", "fusion.PowerBombTank"] * 19
        for hero in ("samus", "soma"):
            with self.subTest(start=hero):
                self.assertFalse(sweep(W, {}, start_hero=hero, starting=rest).beatable)
                self.assertTrue(sweep(W, {self.WHERE: self.VAMPIRE}, start_hero=hero, starting=rest).beatable)
                soul = r.spec["goal"]["graham"]["souls"]["blue"]["soul"]
                no_soul = [i for i in rest if i != I.Catalogue(DATA.json("pool")).get("soma", soul).id]
                res = sweep(W, {self.WHERE: self.VAMPIRE}, start_hero=hero, starting=no_soul)
                self.assertNotIn("aria.event.grahm_beat", res.events)
                self.assertNotIn(self.WHERE, res.locations_reached)

    def test_none_chosen(self):
        """The case of 0 Metroids chosen (settings.VAMPIRE_WITH_NONE, the one place): the lead's answer (2026-11-27,
        relayed), "Yes, still needed": with 0 chosen the vampire Metroid alone is needed. Mutation vampire_not_alone
        (the other answer: none needed) fails it."""
        self.assertEqual([S.metroids_needed(S.resolve({"metroids": n})) for n in (0, 1, 5, 20)], [1, 2, 6, 21])
        r = gen({"metroids": 0}, 1)
        self.assertEqual(r.spec["goal"]["metroids"], {"count": 1, "required": 1, "vampire": self.WHERE})
        self.assertEqual([l["id"] for l in r.spec["locations"] if l["item"]["kind"] == "metroid"], [self.WHERE])
        self.assertIn("0 Metroids scattered, 1 needed", r.spoiler)


if __name__ == "__main__":
    unittest.main()
