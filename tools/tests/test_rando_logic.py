"""Unit tests for tools/rando/logic/, the combined randomizer's logic (docs/design/m14-logic.md 9). No ROMs needed: the
converted graphs and the sources' own answers are committed JSON.

Each source's own answers are reproduced: Randovania's Fusion test layouts (its resolver test's verdicts), Fuse's own
placements for 40 seeds (each placement reachable when Fuse made it, each seed completable), samus_random.py's seeds
(its defs-b check with Samus's equivalents). Each check has a mutation, run here: the same check on a world with one
requirement broken must fail (it does, VERIFIED by these tests themselves)."""
import collections
import copy
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from rando.logic import expr as X  # noqa: E402
from rando.logic import load_world, reachable_locations, spheres, sweep  # noqa: E402
from rando.logic.convert_aria import TOKENS  # noqa: E402
from rando.logic.world import CASTLE_START, FILES, ROOT  # noqa: E402

_DOCS = {}


def docs():
    """The JSON documents load_world reads, loaded once; callers deep-copy before changing them."""
    if not _DOCS:
        for k, p in FILES.items():
            with open(p, encoding="utf-8") as f:
                _DOCS[k] = json.load(f)
    return _DOCS


def mutated(**changes):
    """A copy of the documents with changes: {"fusion_templates": {id: expr}, "aria_templates": {...},
    "caps": {table: {id: expr}}}."""
    d = copy.deepcopy(docs())
    d["fusion"]["templates"].update(changes.get("fusion_templates", {}))
    d["aria"]["templates"].update(changes.get("aria_templates", {}))
    for table, rows in changes.get("caps", {}).items():
        d["caps"]["tables"][table].update(rows)
    return d


def load(name):
    with open(os.path.join(ROOT, *name.split("/")), encoding="utf-8") as f:
        return json.load(f)


def everything(W):
    out = []
    for iid in W.items:
        if iid != "fusion.Nothing":
            out += [iid] * (20 if iid in ("fusion.EnergyTank", "fusion.MissileTank", "fusion.PowerBombTank") else 1)
    return out


class TestExpr(unittest.TestCase):
    class Ctx:
        def __init__(self, have, tpl=None, caps=None):
            self.have, self.tpl, self.caps = have, tpl or {}, caps or {}

        def count(self, r):
            return self.have.get(r, 0)

        def capability(self, r):
            return self.caps.get(r)

        def template(self, t):
            return self.tpl[t]

        def damage(self, d, n):
            return n

    def test_and_or_counts_negate_templates_damage(self):
        c = self.Ctx({"a": 1, "m": 5}, {"T": {"or": [{"r": "b"}, {"r": "m", "n": 5}]}})
        self.assertTrue(X.holds({"and": [{"r": "a"}, {"t": "T"}]}, c))
        self.assertFalse(X.holds({"r": "m", "n": 6}, c))
        self.assertTrue(X.holds({"r": "b", "not": True}, c))
        self.assertEqual(X.cost({"and": [{"dmg": "lava", "n": 30}, {"or": [{"dmg": "x", "n": 50}, {"dmg": "y", "n": 20}]}]},
                                c), 50)
        self.assertIsNone(X.cost(False, c))

    def test_capability_replaces_a_term(self):
        c = self.Ctx({"aria.803": 1}, caps={"fusion.Hi-Jump": {"r": "aria.803"}})
        self.assertTrue(X.holds({"r": "fusion.Hi-Jump"}, c))
        self.assertFalse(X.holds({"r": "fusion.Hi-Jump", "not": True}, c))

    def test_simplify(self):
        self.assertEqual(X.simplify({"and": [True, {"or": [False, {"r": "a"}]}]}), {"r": "a"})
        self.assertIs(X.simplify({"or": [{"r": "a"}, True]}), True)


class TestRandovaniaLayouts(unittest.TestCase):
    """Randovania's own Fusion test layouts: its resolver test calls six beatable and high_lava_dmg not."""
    LAYOUTS = load("third_party/randovania-fusion/test-layouts.json")["layouts"]

    def verdict(self, name, d=None, energy="per_edge"):
        L = self.LAYOUTS[name]
        W = load_world(settings={"goal": "fusion", "resources": L["settings"], "ammo": L["ammo"],
                                 "fusion_damage": L["damage"], "energy": energy}, docs=d)
        return sweep(W, L["placement"], start_hero="samus", starting=L["starting"], start_node=L["start"],
                     heroes=["samus"]).beatable

    def test_beatable_layouts(self):
        for name, L in self.LAYOUTS.items():
            if L["beatable"]:
                for energy in ("per_edge", "path"):
                    with self.subTest(layout=name, energy=energy):
                        self.assertTrue(self.verdict(name, energy=energy))

    @unittest.expectedFailure
    def test_high_lava_damage_not_beatable(self):
        """Known difference (m14-logic.md 9): Randovania's resolver gives up on it; our sweep (either energy model)
        finds Hi-Jump in the lava lake within her energy and goes on."""
        self.assertFalse(self.verdict("high_lava_dmg", energy="path"))

    def test_mutation_bombs_break_reproduction(self):
        d = mutated(fusion_templates={"fusion.tpl.Can Use Bombs": False})
        broken = [n for n, L in self.LAYOUTS.items() if L["beatable"] and not self.verdict(n, d)]
        self.assertTrue(broken, "breaking Can Use Bombs must make a beatable layout fail")


class TestFuseGolden(unittest.TestCase):
    """Fuse's own placements: each progression item went where Fuse's graph logic reached with the items placed
    before it, and each seed is completable (Chaos reached) with them and Graham's three souls."""
    GOLDEN = load("third_party/fuse-logic/golden-placements.json")["presets"]
    SOULS = ["aria.x.red", "aria.x.blue", "aria.x.yellow"]

    def check(self, run, d=None):
        st = {"goal": "aria", "swap": "never", "graham_souls": self.SOULS}
        if run["pairs"]:
            st["aria_pairs"] = run["pairs"]
            st["resources"] = {"aria.flag.map_v": 0, "aria.flag.map_a": 1}
        W = load_world(settings=st, docs=d)
        by_label = {L["label"]: lid for lid, L in W.locations.items() if lid.startswith("aria")}
        held, bad, placement = {}, [], {}
        for tok, area, lab in run["placed"]:
            if tok == "GrahmSouls":
                for s in self.SOULS:
                    held[s] = 1
                continue
            lid = by_label["%s - %s" % (area, lab)]
            if lid not in reachable_locations(W, "soma", held, heroes=["soma"]):
                bad.append((tok, lab))
            item = "aria." + TOKENS.get(tok, "612")       # Rush: any of 612-614 (Fuse draws it later)
            held[item] = held.get(item, 0) + 1
            placement[lid] = item
        done = sweep(W, placement, start_hero="soma", heroes=["soma"], starting=self.SOULS).beatable
        return bad, done

    def test_every_golden_seed(self):
        for preset, runs in self.GOLDEN.items():
            for run in runs:
                with self.subTest(preset=preset, seed=run["seed"]):
                    bad, done = self.check(run)
                    self.assertEqual(bad, [])
                    self.assertTrue(done)

    def test_mutation_double_jump_skill(self):
        d = mutated(aria_templates={"aria.skill.dj": False})
        fails = sum(1 for run in self.GOLDEN["Normal"][:5] if self.check(run, d) != ([], True))
        self.assertGreater(fails, 0)


class TestSamusInCastle(unittest.TestCase):
    """samus_random.py's seeds (Fuse's defs-b with EQUIV) against the graph with Samus's castle table."""
    SEEDS = load("tools/rando/logic/data/samus-random-seeds.json")["seeds"]
    NAME = {"Hi-Jump": "fusion.Hi-Jump", "Morph Ball": "fusion.MorphBall", "Space Jump": "fusion.SpaceJump",
            "Speed Booster": "fusion.SpeedBooster", "Gravity Suit": "fusion.GravitySuit", "Ice Beam": "fusion.IceBeam"}
    # Fuse's graph asks its `boss` skill (a double jump; Samus's Hi-Jump) at the Study's boss, where Malphas's spot is;
    # defs-b asks only `study` there. A difference of Fuse's two logics, not of the table.
    KNOWN = {"5"}

    def answers(self, d=None):
        W = load_world(settings={"goal": "aria", "swap": "never",
                                 "resources": {"aria.flag.g_bs": 0, "aria.flag.g_no_bs": 1}}, docs=d)
        out = {}
        for s, v in self.SEEDS.items():
            pl = {"aria.loc." + k: self.NAME[i] for k, i in v["progression"].items()}
            r = sweep(W, pl, start_hero="samus", heroes=["samus"], start_node=CASTLE_START,
                      goal="aria.event.grahm_beat")
            out[s] = (set(r.inventory) == set(self.NAME.values()), r.beatable)
        return out

    def test_seeds_agree(self):
        got = self.answers()
        for s, v in self.SEEDS.items():
            with self.subTest(seed=s):
                if s in self.KNOWN:
                    self.assertEqual(got[s], (False, False))
                else:
                    self.assertEqual(got[s], (v["all"], v["goal"]))

    def test_mutation_skula_row(self):
        got = self.answers(mutated(caps={"samus@aria": {"aria.702": False}}))
        self.assertTrue(any(got[s] != (v["all"], v["goal"]) for s, v in self.SEEDS.items() if s not in self.KNOWN))


class TestCombinedWorld(unittest.TestCase):
    """The joined world and the combined goal (m14-randomizer.md 6)."""

    @classmethod
    def setUpClass(cls):
        cls.W = load_world()
        cls.ALL = everything(cls.W)

    def test_everything_beats_it_from_either_start(self):
        for hero in ("samus", "soma"):
            with self.subTest(start=hero):
                r = sweep(self.W, {}, start_hero=hero, starting=self.ALL)
                self.assertTrue(r.beatable)
                self.assertTrue(r.past_ponr)

    def test_go_mode_needs_graham_and_every_metroid(self):
        for missing in ("fusion.Infant Metroid 5", "aria.707", "aria.21b"):
            with self.subTest(missing=missing):
                r = sweep(self.W, {}, start_hero="soma", starting=[i for i in self.ALL if i != missing])
                self.assertFalse(r.beatable)
                self.assertNotIn("fusion.event.SA-X", r.events)

    def test_point_of_no_return(self):
        """A Metroid in the Chaotic Realm (behind the destruct sequence) cannot open go mode."""
        r = sweep(self.W, {"aria.loc.item_70": "fusion.Infant Metroid 1"}, start_hero="soma",
                  starting=[i for i in self.ALL if i != "fusion.Infant Metroid 1"])
        self.assertFalse(r.beatable)
        self.assertNotIn("fusion.event.Controls", r.events)

    def test_souls_taken_from_the_mimic_to_the_destruct(self):
        """R2 (lane GF, m14-goal-station.md 7; lane SX's SO-X ending): the SO-X takes Soma's red, blue and yellow souls
        at the end of the mimic fight, until the Omega, so his way from the fight to the Flight Controls is passed
        without them. The repository's way needs none (Soma alone wins with everything); a world whose way needs one
        (here the Missiles, his red soul 0x520 in his capability table) is lost by Soma alone, holding everything, and
        still won by Samus. Mutation souls_kept (the souls still counted there) fails it."""
        from rando.logic import world as WM
        W = load_world()
        route = [e for e in W.edges if e["from"] == WM.SAX]
        self.assertEqual([(e["to"], e.get("souls_taken")) for e in route], [(WM.CONTROLS, ("soma",))])
        self.assertTrue(all(e.get("ponr") for e in W.edges if e["to"] == WM.SAX))
        self.assertEqual([e["from"] for e in W.edges if e["to"] == WM.CONTROLS], [WM.SAX])
        self.assertTrue(W.taken_soul("aria.520") and W.taken_soul("aria.602") and W.taken_soul("aria.707"))
        self.assertFalse(W.taken_soul("aria.802") or W.taken_soul("fusion.Missiles"))
        self.assertTrue(sweep(W, {}, start_hero="soma", heroes=["soma"], starting=self.ALL).beatable)
        route[0]["req"] = X.all_of(route[0]["req"], X.res("fusion.Missiles"))
        W._deps, W._gated = {}, {}
        r = sweep(W, {}, start_hero="soma", heroes=["soma"], starting=self.ALL)
        self.assertFalse(r.beatable)
        self.assertIn("fusion.event.SA-X", r.events)
        self.assertNotIn("fusion.event.Controls", r.events)
        self.assertTrue(sweep(W, {}, start_hero="samus", heroes=["samus"], starting=self.ALL).beatable)

    def test_soma_reaches_the_core_x(self):
        """R2 (lane GF, m14-goal-station.md 7; lane SX, m14-sox.md 10.4 and 12.1): at the end of the mimic fight the
        core X rests low when Soma owns neither Malphas nor Hippogryph (lane SX's sox-rest), so the route from the
        mimic to the Flight Controls asks him nothing for the climb (the integration, R2 batch 3: the old
        SOMA_CORE_X_CLIMB rule dropped) and Samus nothing more than the room's own chain: Soma alone without Malphas
        and Hippogryph passes the mimic to the Flight Controls and the Omega (the castle's finale still asks more of
        him elsewhere). The SO-X's taken souls are still not held on that way: his yellow souls (Undine 0x701,
        Skula 0x702) are among them, and the Omega's edge asks him nothing, so the way from the mimic to the Omega needs
        none of them. Mutation core_x_climb (the old rule asked again) fails it."""
        from rando.logic import world as WM
        W = load_world()
        route = next(e for e in W.edges if e["from"] == WM.SAX)
        self.assertNotIn("hero_req", route)
        self.assertEqual(tuple(route.get("souls_taken", ())), ("soma",))
        self.assertEqual(W.edge_req(route, "samus"), route["req"])
        self.assertEqual(W.edge_req(route, "soma"), route["req"])
        self.assertTrue(W.taken_soul("aria.701") and W.taken_soul("aria.702"))
        omega = [e for e in W.edges if e["to"] == "goal:omega"]
        self.assertTrue(omega and all(W.edge_req(e, "soma") is True for e in omega))
        malphas, hippogryph, giant_bat = "aria.803", "aria.805", "aria.602"
        self.assertTrue(all(i in self.ALL for i in (malphas, hippogryph, giant_bat)))

        def soma_alone(without):
            return sweep(W, {}, start_hero="soma", heroes=["soma"], starting=[i for i in self.ALL if i not in without])
        r = soma_alone((malphas, hippogryph))      # past the mimic to the Flight Controls and the Omega without them
        self.assertIn("fusion.event.SA-X", r.events)
        self.assertIn("fusion.event.Controls", r.events)
        self.assertIn("fusion.event.OmegaMetroid", r.events)
        self.assertTrue(soma_alone(()).beatable)
        self.assertTrue(sweep(W, {}, start_hero="samus", heroes=["samus"], starting=self.ALL).beatable)

    def test_mimic_fighter_fights_the_omega(self):
        """R2 (lane GF, m14-goal-station.md 8; the lead, 2026-11-22: "You shouldn't be able to swap characters between
        the SA-X/SO-X and Omega fights"): the hero who fights the mimic is the hero at the Omega. With everything held
        and the save-room swap: a world where only Samus can fight the mimic and only Soma can beat the Omega is lost;
        where Samus can do both it is won. Mutation mimic_swap (a swap at the fight) fails it."""
        from rando.logic import world as WM
        W = load_world()
        orig = W.edge_cost

        def blocked(rule):
            def cost(e, h, inv, events):
                if (h, e["to"]) in rule:
                    return None
                return orig(e, h, inv, events)
            return cost
        W.edge_cost = blocked({("soma", WM.SAX), ("samus", "goal:omega")})
        self.assertFalse(sweep(W, {}, start_hero="samus", starting=self.ALL, swap="save_rooms").beatable)
        self.assertFalse(sweep(W, {}, start_hero="soma", starting=self.ALL, swap="save_rooms").beatable)
        W.edge_cost = blocked({("soma", WM.SAX)})
        self.assertTrue(sweep(W, {}, start_hero="soma", starting=self.ALL, swap="save_rooms").beatable)

    def test_no_swap_from_the_mimic_to_the_omega_anywhere(self):
        """R2 playtest, lane SW (m15-swap-anywhere.md 5): with the rule "anywhere" too, the hero who fights the mimic is
        the hero at the Omega (the window's nodes refuse the swap). The world of the test above: lost with "anywhere";
        won where Samus can do both. Mutation window_swap (the window left out) fails it."""
        from rando.logic import world as WM
        W = load_world()
        orig = W.edge_cost

        def blocked(rule):
            def cost(e, h, inv, events):
                if (h, e["to"]) in rule:
                    return None
                return orig(e, h, inv, events)
            return cost
        W.edge_cost = blocked({("soma", WM.SAX), ("samus", "goal:omega")})
        for h in ("samus", "soma"):
            self.assertFalse(sweep(W, {}, start_hero=h, starting=self.ALL, swap="anywhere").beatable, h)
        W.edge_cost = blocked({("soma", WM.SAX)})
        self.assertTrue(sweep(W, {}, start_hero="soma", starting=self.ALL, swap="anywhere").beatable)

    def test_no_swap_in_a_boss_fight(self):
        """R2 playtest, lane SW (m15-swap-anywhere.md 5): with "anywhere" the other hero does not take over inside a
        Fusion boss's arena before its event (the game refuses the swap while the arena's hatches are locked). A world
        where only Soma may enter Arachnus's arena and only Samus may fight Arachnus: the event is not set; when
        Samus may enter too, it is; after the event, the arena's nodes take a swap. Mutation boss_swap (no boss
        rooms) fails it."""
        W = load_world()
        arena = "fusion:Main Deck/Arachnus Arena/"
        ev = "fusion.event.Arachnus"
        self.assertEqual({n for n, e in W.boss_room.items() if e == ev},
                         {n for n in W.nodes if n.startswith(arena)})
        inside = next(n for n in W.boss_room if n.startswith(arena))
        self.assertFalse(W.swap_ok(inside, set()))
        self.assertTrue(W.swap_ok(inside, {ev}))
        orig = W.edge_cost

        def cost(rule):
            def c(e, h, inv, events):
                into = e["to"].startswith(arena) and not e["from"].startswith(arena)
                if (h == "samus" and into and rule) or (h == "soma" and W.event_node.get(e["to"]) == ev):
                    return None
                return orig(e, h, inv, events)
            return c
        W.edge_cost = cost(True)
        r = sweep(W, {}, start_hero="soma", starting=self.ALL, swap="anywhere")
        self.assertTrue(any(n.startswith(arena) for n in r.reached["soma"]))
        self.assertNotIn(ev, r.events)
        W.edge_cost = cost(False)
        self.assertIn(ev, sweep(W, {}, start_hero="soma", starting=self.ALL, swap="anywhere").events)

    def test_no_swap_during_an_elevator_ride(self):
        """R2 batch 16, lane K (docs/design/m14-swap.md 11; the lead, 2026-11-27: "I swapped characters mid elevator
        ride and got stuck, so forbid that"): the nodes passed only in the middle of a ride (the Main Elevator Shaft's)
        take no swap; the platforms at a ride's ends do. A sweep where Soma cannot ride into the shaft himself: with
        "anywhere" he never reaches its nodes, though Samus rides through them. Mutation ride_swap (no ride nodes)
        fails it."""
        W = load_world()
        shaft = "fusion:Main Deck/Main Elevator Shaft/"
        self.assertEqual(W.ride, {n for n in W.nodes if n.startswith(shaft)})
        self.assertEqual(len(W.ride), 2)
        for n in W.ride:
            self.assertFalse(W.swap_ok(n, set()))
        for n in ("fusion:Main Deck/Sector Hub/Elevator to Main Elevator Shaft",
                  "fusion:Main Deck/Main Elevator/Elevator to Main Elevator Shaft"):
            self.assertTrue(W.swap_ok(n, set()), n)
        orig = W.edge_cost

        def cost(e, h, inv, events):
            if h == "soma" and e["to"].startswith(shaft) and not e["from"].startswith(shaft):
                return None
            return orig(e, h, inv, events)
        W.edge_cost = cost
        r = sweep(W, {}, start_hero="samus", starting=self.ALL, swap="anywhere")
        self.assertTrue(any(n.startswith(shaft) for n in r.reached["samus"]))
        self.assertFalse(any(n.startswith(shaft) for n in r.reached["soma"]))

    def test_graham_by_either_hero(self):
        """The lead, 2026-11-21: Samus equips the rolled souls from Soma's menu, so either hero beats Graham when Soma's
        inventory holds them and the books are found."""
        self.assertTrue(sweep(self.W, {}, start_hero="samus", heroes=["samus"], starting=self.ALL).beatable)
        r = sweep(self.W, {}, start_hero="samus", swap="never", starting=self.ALL)     # swap rule 0
        self.assertTrue(r.beatable)
        self.assertIn("goal.chaos", r.events)
        self.assertFalse(r.reached["soma"])
        r = sweep(self.W, {}, start_hero="samus", heroes=["samus"], starting=[i for i in self.ALL if i != "aria.52c"])
        self.assertNotIn("aria.event.grahm_beat", r.events)

    def test_the_swap_rule(self):
        """Samus starts with nothing of hers; Soma holds everything of his: only a swap (at a save room, or anywhere)
        gets on."""
        his = [i for i in self.ALL if self.W.owner(i) in ("soma", "world")]
        self.assertFalse(sweep(self.W, {}, start_hero="samus", swap="never", starting=his).beatable)
        self.assertTrue(sweep(self.W, {}, start_hero="samus", swap="save_rooms", starting=his).beatable)
        self.assertTrue(sweep(self.W, {}, start_hero="samus", swap="anywhere", starting=his).beatable)

    def test_soma_on_the_station_and_its_mutation(self):
        r = sweep(self.W, {}, start_hero="soma", heroes=["soma"], starting=self.ALL)
        self.assertTrue(r.beatable)
        n = sum(1 for l in r.locations_reached if l.startswith("fusion"))
        W2 = load_world(docs=mutated(caps={"soma@fusion": {"fusion.MorphBall": False}}))
        r2 = sweep(W2, {}, start_hero="soma", heroes=["soma"], starting=self.ALL)
        self.assertLess(sum(1 for l in r2.locations_reached if l.startswith("fusion")), n)

    def test_bosses_need_his_needs(self):
        """Mega-X (Randovania's Varia Core-X) asks the charged swing of him, B.O.X. the dive kick."""
        for missing, event in (("aria.charged_swing", "fusion.event.VariaCore-X"), ("aria.804", "fusion.event.B.O.X.")):
            with self.subTest(missing=missing):
                r = sweep(self.W, {}, start_hero="soma", heroes=["soma"],
                          starting=[i for i in self.ALL if i != missing])
                self.assertNotIn(event, r.events)

    def test_every_crossing_end_has_a_node_and_links_join_the_worlds(self):
        for f in ("links-world.json", "links.json", "links-demo.json"):     # links-statue-loop.json is no world
            for L in load("crossings/" + f)["links"]:
                for end in (L["exit"], L["arrival"]):
                    with self.subTest(file=f, end=end):
                        self.assertTrue(end in self.W.ends)
        alone = {"ship_to_castle": False, "castle_to_ship": False}
        W0 = load_world(settings=alone)
        r0 = sweep(W0, {}, start_hero="soma", heroes=["soma"], starting=self.ALL)
        self.assertFalse(any(n.startswith("fusion:") for n in r0.reached["soma"]))
        W1 = load_world(settings=alone, links=load("crossings/links-world.json")["links"])
        r1 = sweep(W1, {}, start_hero="soma", heroes=["soma"], starting=self.ALL)
        self.assertTrue(any(n.startswith("fusion:") for n in r1.reached["soma"]))

    def test_a_linked_exit_loses_its_vanilla_way(self):
        W = load_world(links=[{"exit": "aria/bound-00-04-left", "arrival": "fusion/s1-west-tube"}])
        far = W.ends["aria/bound-00-04-left"]["node"]
        self.assertEqual([e["kind"] for e in W.out[far] if e.get("kind") in ("pair", "crossing")], ["crossing"])

    def test_save_rooms_and_starts(self):
        self.assertIn("fusion:Main Deck/Docking Bay Hangar/Ship", self.W.saves)
        self.assertEqual(sum(1 for s in self.W.saves if s.startswith("aria:save/")), 20)
        self.assertEqual(sum(1 for s in self.W.saves if s.endswith("/Save Station")), 33)


class TestForTheGenerator(unittest.TestCase):
    """What lane G's fill asked for (lane-L-R1.md): owners of every Aria code, the drops, the spheres."""

    def test_owner_of_any_aria_code(self):
        W = load_world()
        self.assertEqual([W.owner(i) for i in ("aria.31f", "aria.40c", "aria.51e", "aria.803", "aria.21a",
                                                "fusion.MorphBall", "fusion.L1Locks", "fusion.Missiles")],
                         ["soma", "soma", "soma", "soma", "world", "samus", "world", "samus"])
        self.assertIsNone(W.owner("aria.not-a-code"))
        self.assertIsNone(W.owner("fusion.event.SA-X"))

    def test_drops(self):
        """The lead, 2026-11-21: every soul-dropping enemy's drop is a location, always; chance, so never counted."""
        self.assertFalse([l for l in load_world(settings={"drops": False}).locations if l.startswith("aria.drop.")])
        W = load_world()
        drops = {l: L for l, L in W.locations.items() if L["kind"] == "drop"}
        souls = {l: L for l, L in drops.items() if L["slot"] == "soul"}
        self.assertEqual((len(drops), len(souls)), (110 + 96, 110))           # 2026-11-22: and the item drop slots
        self.assertEqual(len({L["vanilla"] for L in souls.values()}), 110)       # one soul each, none twice
        for l, L in drops.items():
            self.assertTrue(L["areas"] and L["rooms"] and L["ref"]["enemy"] == L["enemy"] and L["chance"])
            self.assertIn("drop_rate", L)
            self.assertNotEqual(L["enemy_name"], L["enemy"])                    # DSVEdit's name for each
            if L["slot"] != "soul":                 # an item slot: at its enemy's drop node, as its soul drop
                self.assertEqual(l, "aria.drop.%s.%s" % (L["enemy"], L["slot"]))
                self.assertEqual(L["node"], souls["aria.drop.%s" % L["enemy"]]["node"])
                self.assertTrue(0 < L["drop_rate"] <= 255)
        self.assertEqual((W.locations["aria.drop.0x00"]["enemy_name"], W.locations["aria.drop.0x21"]["enemy_name"]),
                         ("Bat", "Creaking Skull"))
        self.assertEqual(len(W.enemy_names), 113)
        r = sweep(W, {}, start_hero="soma", starting=everything(W))
        self.assertTrue(r.beatable)
        self.assertEqual(sorted(l for l in drops if l not in r.locations_reached), [])
        r0 = sweep(W, {}, start_hero="soma")                      # with nothing: some of them (32, VERIFIED)
        self.assertTrue(0 < sum(1 for l in souls if l in r0.locations_reached) < 55)
        # mutation: the first enemy placed only at Graham's node is not reached without his souls
        no_soul = [i for i in everything(W) if i != "aria.707"]
        self.assertIn("aria.drop.0x00", sweep(W, {}, start_hero="soma", starting=no_soul).locations_reached)
        d = mutated()
        d["drops"]["drops"]["0x00"]["places"] = [dict(p, node="aria:TopFloor/24")
                                                for p in d["drops"]["drops"]["0x00"]["places"]]
        W2 = load_world(settings={"drops": True}, docs=d)
        self.assertNotIn("aria.drop.0x00", sweep(W2, {}, start_hero="soma", starting=no_soul).locations_reached)

    def test_a_needed_item_on_a_drop_does_not_count(self):
        W = load_world()
        rest = [i for i in everything(W) if i != "fusion.Infant Metroid 1"]
        drop = "aria.drop.0x00"
        on_drop = sweep(W, {drop: "fusion.Infant Metroid 1"}, start_hero="soma", starting=rest)
        self.assertIn(drop, on_drop.chance)
        self.assertFalse(on_drop.beatable)
        self.assertTrue(sweep(W, {"aria.loc.item_03": "fusion.Infant Metroid 1"}, start_hero="soma",
                              starting=rest).beatable)
        sp, ok = spheres(W, {drop: "fusion.Infant Metroid 1"}, start_hero="soma", starting=rest)
        self.assertFalse(ok)

    def test_drop_needs_its_place(self):
        """A drop placed only in the Chaotic Realm is behind the point of no return."""
        W = load_world(settings={"drops": True})
        chaotic = [l for l, L in W.locations.items() if L["kind"] == "drop" and L["areas"] == ["Chaotic Realm"]]
        self.assertTrue(chaotic)
        self.assertTrue(all(W.locations[l]["node"] in W.after_ponr for l in chaotic))

    def test_spheres(self):
        L = TestRandovaniaLayouts.LAYOUTS["starter_preset"]
        W = load_world(settings={"goal": "fusion", "resources": L["settings"], "ammo": L["ammo"],
                                 "fusion_damage": L["damage"]})
        sp, ok = spheres(W, L["placement"], start_hero="samus", starting=L["starting"], start_node=L["start"],
                         heroes=["samus"])
        self.assertTrue(ok)
        flat = [l for s in sp for l in s]
        self.assertEqual(len(flat), len(set(flat)))
        self.assertGreater(len(sp), 3)
        r = sweep(W, L["placement"], start_hero="samus", starting=L["starting"], start_node=L["start"],
                  heroes=["samus"])
        self.assertEqual(set(flat), set(r.collected))
        first = set(sp[0])                    # sphere 0: reachable with nothing found
        r0 = sweep(W, {}, start_hero="samus", starting=L["starting"], start_node=L["start"], heroes=["samus"])
        self.assertEqual(first, {l for l in r0.locations_reached if l in L["placement"]})


class TestSomaSuits(unittest.TestCase):
    """The lead (2026-11-23, "Match the game"; src/soma/life.c, xpar.c soma_blue_x): for Soma on the station the Varia
    Suit is Galamoth (heat rooms, cold rooms, the Ice-X), and the damages it stops are asked of him (heat, cold, the
    Ice-X); the Gravity Suit is Galamoth with Skula against lava (and where the database cannot tell), Skula alone
    under water. Mutations (AOF_RANDO_MUTATE): damage_free (no damage asked of him, as before) fails the first;
    gravity_all_lava (every Gravity edge the lava side) fails the second."""
    GALAMOTH, SKULA = "aria.806", "aria.702"
    HIPPOGRYPH, PANTHER = "aria.805", "aria.603"

    def cost(self, W, e, drop=()):
        from rando.logic.world import Ctx
        inv = dict(collections.Counter(i for i in everything(W) if i not in drop))
        return X.cost(W.edge_req(e, "soma"), Ctx(W, "soma", "fusion", inv, set(W.events)))

    def edges(self, W, term, room=""):
        return [e for e in W.edges if e["game"] == "fusion" and term in {t for _, t in X.terms(e["req"])}
                and room in e["from"]]

    def test_varia_heat_cold_and_ice_x_ask_galamoth(self):
        W = load_world()
        for term, room in (("fusion.VariaSuit", ""), ("fusion.dmg.HeatDamage", ""),
                           ("fusion.dmg.ColdDamage", "Frozen Tower"), ("fusion.dmg.BlueXDamage", "")):
            es = self.edges(W, term, room)
            self.assertTrue(es, term)
            asked = [e for e in es if self.cost(W, e) is not None and self.cost(W, e, (self.GALAMOTH,)) is None]
            self.assertTrue(asked, "%s: no edge where Galamoth decides for him" % term)
        # the damage itself (every such edge also offers the Varia Suit, and its damage run asks a trick): Galamoth
        # stops it, and without him it is not taken at all (he is never asked a damage run)
        from rando.logic.world import Ctx
        inv = dict(collections.Counter(everything(W)))
        bare = {i: n for i, n in inv.items() if i != self.GALAMOTH}
        for kind in ("fusion.dmg.HeatDamage", "fusion.dmg.ColdDamage", "fusion.dmg.BlueXDamage"):
            expr = {"dmg": kind, "n": 80}
            self.assertIsNotNone(X.cost(expr, Ctx(W, "soma", "fusion", inv, set(W.events))), kind)
            self.assertIsNone(X.cost(expr, Ctx(W, "soma", "fusion", bare, set(W.events))), kind)

    def test_gravity_by_the_room(self):
        W = load_world()
        g = W.gravity_split
        self.assertEqual(sum(g.values()), 87)
        self.assertTrue(g["lava"] > 0 and g["water"] > 0, g)
        water = [e for e in self.edges(W, "fusion.GravitySuit", "Sector 4 (AQA)")
                 if self.cost(W, e) is not None and self.cost(W, e, (self.SKULA,)) is None]
        self.assertTrue(water)
        self.assertTrue(all(self.cost(W, e, (self.GALAMOTH,)) is not None for e in water))   # Skula alone
        lava = [e for e in self.edges(W, "fusion.GravitySuit", "Lava Lake") if self.cost(W, e) is not None]
        self.assertTrue(lava)
        self.assertTrue(any(self.cost(W, e, (self.GALAMOTH,)) is None for e in lava))   # lava: Galamoth too

    def test_screw_attack_under_water_asks_skula(self):
        """Lane PB (the lead, 2026-11-24: "Giant Ghost shouldn't work underwater in the station without Skula"): a
        Screw Attack edge in a room of water (the Gravity split's rule) asks Soma the Giant Ghost and Skula; one in a dry
        room the Giant Ghost alone. Mutation screw_water_dry (no water rule) fails it."""
        W = load_world()
        self.assertTrue(W.screw_split["water"] > 0 and W.screw_split["dry"] > 0, W.screw_split)
        ghost = "aria.606"                                  # the Giant Ghost (blue soul 6)
        # the edges where his way is the Giant Ghost (passed with everything, not without the Ghost)
        water = [e for e in self.edges(W, "fusion.ScrewAttack", "Sector 4 (AQA)")
                 if self.cost(W, e) is not None and self.cost(W, e, (ghost,)) is None]
        self.assertTrue(water)
        self.assertTrue(all(self.cost(W, e, (self.SKULA,)) is None for e in water))     # no Skula: not passed
        dry = [e for e in self.edges(W, "fusion.ScrewAttack", "Sector 1 (SRX)")
               if self.cost(W, e) is not None and self.cost(W, e, (ghost,)) is None]
        self.assertTrue(dry)
        self.assertTrue(all(self.cost(W, e, (self.SKULA,)) is not None for e in dry))   # dry: the Ghost alone

    def test_morph_ball_in_a_wet_passage_asks_skula_for_the_bat(self):
        """Lane PB, batch 15 (the lead, 2026-11-26: "Logic should count bat"): a Morph Ball edge in a room whose
        one-block passage lies in its liquid (capabilities.json "morph_wet_rooms") is passed by Soma with Skeleton
        Blaze, or with the Giant Bat and Skula (the bat flies in a liquid only with Skula); one in a dry room with the
        Giant Bat alone. Mutation morph_wet_dry (no wet rule) fails it."""
        W = load_world()
        self.assertTrue(W.morph_split["wet"] > 0 and W.morph_split["dry"] > 0, W.morph_split)
        slider, bat = "aria.802", "aria.602"                # Skeleton Blaze (ability soul 1), the Giant Bat (blue 2)
        wet = W.morph_wet_rooms

        def room(e):
            n = W.nodes.get(e["from"], {})
            return {"%d/%d" % (n["area_id"], r) for r in n.get("rooms", ())} if "area_id" in n else set()
        es = [e for e in self.edges(W, "fusion.MorphBall") if self.cost(W, e) is not None
              and self.cost(W, e, (slider,)) is not None and self.cost(W, e, (slider, bat)) is None]
        wet_es = [e for e in es if room(e) & wet]
        dry_es = [e for e in es if not room(e) & wet]
        self.assertTrue(wet_es and dry_es, (len(wet_es), len(dry_es)))
        self.assertTrue(all(self.cost(W, e, (slider, self.SKULA)) is None for e in wet_es))   # the bat without Skula
        # dry: Skula is asked of the bat no more than of the slide (a water room asks it for other moves too)
        self.assertTrue(all((self.cost(W, e, (slider, self.SKULA)) is None) == (self.cost(W, e, (self.SKULA,)) is None)
                            for e in dry_es))
        self.assertTrue(any(self.cost(W, e, (slider, self.SKULA)) is not None for e in dry_es))

    def test_tanks_alone_fire_nothing(self):
        """The lead (2026-11-24): "missile tanks without missile launcher, and pb tanks without power bombs, do not let
        you fire the weapon". Samus's Missiles need the Missile Launcher, her Power Bombs the Power Bomb data; tanks
        only add to them; and the Arachnus fight (Missiles) is not hers with Bombs and a Missile Tank. Mutation
        tank_ammo (a tank's ammo counted without its data) fails it."""
        from rando.logic.world import Ctx
        W = load_world()

        def has(inv, rid):
            return X.cost({"r": rid}, Ctx(W, "samus", "fusion", inv, set())) is not None
        self.assertFalse(has({"fusion.MissileTank": 5}, "fusion.Missiles"))
        self.assertFalse(has({"fusion.PowerBombTank": 3}, "fusion.PowerBombs"))
        self.assertTrue(has({"fusion.MissileData": 1}, "fusion.Missiles"))
        self.assertTrue(has({"fusion.PowerBombData": 1}, "fusion.PowerBombs"))
        e = next(x for x in W.edges if x["from"] == "fusion:Main Deck/Arachnus Arena/Arena"
                 and x["to"] == "fusion:Main Deck/Arachnus Arena/Event - Arachnus")
        inv = {"fusion.MorphBallBombData": 1, "fusion.MissileTank": 1, "fusion.EnergyTank": 2}
        self.assertIsNone(X.cost(W.edge_req(e, "samus"), Ctx(W, "samus", "fusion", inv, set())))

    def test_height_he_cannot_jump_asks_his_height(self):
        """Lane PB (the lead's playtest, 2026-11-24: "Soma can't reach Arachnus as he can't jump high enough to make it
        through the first half of his room"): the Arachnus Arena's climb from beside the pickup to the arena, which
        Fusion's database leaves free (Samus's base jump), asks Soma flight (the Giant Bat or Hippogryph); Samus is
        asked nothing more. Mutation height_none (no height asked) fails it."""
        W = load_world()
        self.assertTrue(W.height_split["hi"] > 0 and W.height_split["fly"] > 0, W.height_split)
        e = next(x for x in W.edges if x["from"] == "fusion:Main Deck/Arachnus Arena/Next to Pickup"
                 and x["to"] == "fusion:Main Deck/Arachnus Arena/Arena")
        self.assertEqual(W.edge_req(e, "samus"), True)
        bat, hippo = "aria.602", self.HIPPOGRYPH
        self.assertIsNotNone(self.cost(W, e))
        self.assertIsNone(self.cost(W, e, (bat, hippo)))                         # no flight: not climbed
        self.assertIsNotNone(self.cost(W, e, (bat,)))                            # Hippogryph alone
        self.assertIsNotNone(self.cost(W, e, (hippo,)))                          # the Giant Bat alone

    def test_speed_blocks_from_below_ask_hippogryph(self):
        """The lead (2026-11-23): "Hippogryph should be logically required for vertical speed booster blocks". A room
        whose Speed Booster blocks are struck from below (Cargo Hold) asks Hippogryph and not Black Panther; one whose
        blocks are beside him (Reservoir East) Black Panther and not Hippogryph. Mutation speed_all_beside (Black
        Panther everywhere, as before) fails it."""
        W = load_world()
        g = W.speed_split
        self.assertEqual(sum(g.values()), 120)
        self.assertTrue(g["below"] > 0 and g["both"] > 0 and g["beside"] > 0, g)
        below = [e for e in self.edges(W, "fusion.SpeedBooster", "Cargo Hold") if self.cost(W, e) is not None]
        self.assertTrue(below)
        for e in below:
            self.assertIsNone(self.cost(W, e, (self.HIPPOGRYPH,)), e["from"])
            self.assertIsNotNone(self.cost(W, e, (self.PANTHER,)), e["from"])
        beside = [e for e in self.edges(W, "fusion.SpeedBooster", "Reservoir East") if self.cost(W, e) is not None]
        self.assertTrue(beside)
        self.assertTrue(any(self.cost(W, e, (self.PANTHER,)) is None for e in beside))
        self.assertTrue(all(self.cost(W, e, (self.HIPPOGRYPH,)) is not None for e in beside))


class TestSamusWaveWreck(unittest.TestCase):
    """The lead (2026-11-23): "Samus wave beam should allow breaking the top floor dead end wrecking ball from behind,
    ensure the logic accounts for this". From the Top Floor's door to the Clock Tower (Door_3) to the ball's side (17),
    with the wall standing (no aria.event.top_wreck): Samus passes with the Wave Beam and not without it; Soma does
    not pass with it. Mutation wave_wreck_off (no copy for her, as before) fails it."""

    def cost(self, W, e, hero, inv):
        from rando.logic.world import Ctx
        return X.cost(W.edge_req(e, hero), Ctx(W, hero, "aria", inv, set()))

    def test_wave_beam_breaks_the_wall_from_behind(self):
        W = load_world()
        e = next(e for e in W.edges if (e["from"], e["to"]) == ("aria:TopFloor/Door_3", "aria:TopFloor/17"))
        self.assertIsNotNone(self.cost(W, e, "samus", {"fusion.WaveBeam": 1}))
        self.assertIsNone(self.cost(W, e, "samus", {}))
        self.assertIsNone(self.cost(W, e, "soma", {"fusion.WaveBeam": 1}))
        back = next(e for e in W.edges if (e["from"], e["to"]) == ("aria:TopFloor/17", "aria:TopFloor/Door_3"))
        self.assertIsNone(self.cost(W, back, "samus", {"fusion.WaveBeam": 1}))   # from the ball's side: the event


class TestVendoredData(unittest.TestCase):
    """The committed JSON is what the converters make, and the runtime is standard library only (the browser)."""

    def test_aria_graph_is_the_converters(self):
        from rando.logic import convert_aria
        self.assertEqual(json.loads(json.dumps(convert_aria.convert())), docs()["aria"])

    @unittest.skipUnless(os.path.isdir(os.path.join(ROOT, "ref", "randovania", "randovania", "games", "fusion")) and
                         os.path.isdir(os.path.join(ROOT, "ref", "mars-patcher-py")),
                         "ref/randovania or ref/mars-patcher-py not there")
    def test_fusion_graph_is_the_converters(self):
        from rando.logic import convert_fusion
        c = convert_fusion.Converter(os.path.join(ROOT, "ref", "randovania"))
        g = c.convert()
        self.assertEqual(json.loads(json.dumps(g)), docs()["fusion"])
        self.assertEqual(json.loads(json.dumps(c.layouts(g))), load("third_party/randovania-fusion/test-layouts.json"))

    def test_monotone_and_refs(self):
        """No "not" is left once a world's settings are decided (the fill's assumption), and every location has its
        patcher ref: Fusion's 23 majors and 103 minors of MARS's list, each once; the castle's entity and key."""
        W = load_world(links=load("crossings/links-world.json")["links"])
        exprs = [e["req"] for e in W.edges] + [e["gate"] for e in W.edges if "gate" in e] + list(W.templates.values())
        exprs += [v for t in list(W.cap_tables.values()) + list(W.cap_events.values()) for v in t.values()]
        self.assertFalse([e for e in exprs if '"not"' in json.dumps(e)])
        refs = [json.dumps(L["ref"], sort_keys=True) for L in W.locations.values()]
        self.assertEqual(len(set(refs)), len(W.locations))
        kinds = [L["ref"].get("mars") for L in W.locations.values() if L["ref"]["engine"] == "fusion"]
        self.assertEqual((kinds.count("major"), kinds.count("minor")), (23, 103))
        self.assertEqual(sorted(W.goal_nodes), ["destruct", "end", "finale_entry", "graham", "mimic"])

    def test_runtime_imports(self):
        import ast
        allowed = {"json", "math", "os", "collections", "sys"}
        for mod in ("__init__", "expr", "world", "reach"):
            path = os.path.join(ROOT, "tools", "rando", "logic", mod + ".py")
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read())
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and not node.level:
                    names = [node.module.split(".")[0]]
                for n in names:
                    with self.subTest(module=mod, imports=n):
                        self.assertIn(n, allowed)


if __name__ == "__main__":
    unittest.main()
