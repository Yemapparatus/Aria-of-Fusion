"""Unit tests for the crossing options of tools/world_links.py (docs/design/m14-crossings.md): the settings, the
presets and pairings, gen_options and the groups in check. Synthetic ends only: no ROMs needed."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import crossings  # noqa: E402
import layout  # noqa: E402
import world_links as W  # noqa: E402

OPP = W.OPPOSITE
AREA = {0: "MD", 1: "S1", 2: "S2", 3: "S3", 4: "S4"}


def fend(area, room, door, out, partner, group, kind="horizontal"):
    key = ("fusion", area, room, door)
    cls = {"elevator": "elevator", "lab-elevator": "elevator", "passage": "passage"}.get(group, "tube")
    return {"key": key, "engine": "fusion", "kind": kind, "class": cls, "group": group, "out": out, "in": OPP[out],
            "area_from": "fusion:" + AREA[area], "area_to": "fusion:" + AREA[partner[1]], "partner": partner,
            "excluded": None, "label": "F%d/%d/%d" % (area, room, door)}


def fpair(a, b, out_a, group, kind="horizontal"):
    """Both ends of one vanilla Fusion boundary: a = (area, room, door), b likewise."""
    ka, kb = ("fusion",) + a, ("fusion",) + b
    return [fend(*a, out_a, kb, group, kind), fend(*b, OPP[out_a], ka, group, kind)]


def room(name, left_area, right_area, group="transition"):
    """The four ends of one transition room between left_area and right_area: per side the room's door and the
    neighbour's door into the room, partners (round R2: each side one boundary, as world_links.boundary_table)."""
    out = []
    for side in ("left", "right"):
        to = left_area if side == "left" else right_area
        frm = right_area if side == "left" else left_area
        key, nkey = ("aria", name, side), ("aria", name, side, "door")
        out.append({"key": key, "engine": "aria", "kind": "horizontal", "class": "transition",
                    "group": group, "out": side, "in": OPP[side], "area_from": "aria:" + frm,
                    "area_to": "aria:" + to, "partner": nkey, "excluded": None, "neighbour": name + "-n" + side[0],
                    "label": "A%s-%s" % (name, side)})
        out.append({"key": nkey, "engine": "aria", "kind": "horizontal", "class": "neighbour",
                    "group": group, "out": OPP[side], "in": side, "area_from": "aria:" + to,
                    "area_to": W.ROOM_NODE + name, "partner": key, "excluded": None,
                    "neighbour": name + "-n" + side[0], "transition_room": name, "label": "N%s-%s" % (name, side)})
    return out


def ref(e):
    k = e["key"]
    if k[0] == "fusion":
        return "fusion/f%d-%d-%d" % k[1:]
    return "aria/%s-%s-%s" % ("nbr" if len(k) == 4 else "bound", k[1], k[2])


def sample():
    """A small station and castle: MD with three elevators (to S1, S2, S3), the tubes S1-S2, S2-S3 and S3-S4 (S4 only
    by a tube), an S1-S4 passage, a side link S3-S4; six castle rooms in a ring of four areas."""
    ends = []
    ends += fpair((0, 28, 67), (1, 41, 0), "down", "elevator", "elevator")
    ends += fpair((0, 25, 68), (2, 29, 0), "down", "elevator", "elevator")
    ends += fpair((0, 29, 69), (3, 20, 0), "down", "elevator", "elevator")
    ends += fpair((1, 48, 104), (2, 52, 127), "right", "tube")
    ends += fpair((2, 53, 130), (3, 37, 89), "right", "tube")
    ends += fpair((3, 38, 86), (4, 44, 108), "right", "tube")
    ends += fpair((1, 55, 127), (4, 24, 55), "left", "passage")
    ends += fpair((3, 23, 77), (4, 50, 123), "left", "side-link")
    ends += room("00-04", "Corridor", "Chapel") + room("01-13", "Chapel", "Study")
    ends += room("02-06", "Study", "Dance") + room("03-23", "Dance", "Corridor")
    ends += room("00-07", "Corridor", "Study") + room("02-13", "Forbidden", "Study", "forbidden")
    ends += room("10-07", "Forbidden", "Corridor", "forbidden")
    return ends


def world(ends, extra=()):
    table = {e["key"]: e for e in ends}
    by_ref = {}
    for e in ends:
        by_ref[("exit", ref(e))] = e["key"]
        by_ref[("arrival", ref(e))] = e["key"]
    for kind, name, key in extra:
        by_ref[(kind, name)] = key
    return W.World(None, table=table, by_ref=by_ref)


class Starts:
    def setUp(self):
        self._starts = W.STARTS
        W.STARTS = ("fusion:MD", "aria:Corridor")

    def tearDown(self):
        W.STARTS = self._starts


class SettingsTest(unittest.TestCase):
    def test_defaults_are_the_leads_default(self):
        c = W.resolve_settings({})
        self.assertEqual(c["preset"], "default")
        self.assertEqual(c["groups"], ["tube", "elevator", "transition", "forbidden", "cemetery"])
        self.assertEqual(c["pairing"], "cross-first")
        self.assertEqual(c["version"], 1)
        self.assertEqual(W.resolve_settings({"crossings": {}}), c)      # the whole settings or the member alone

    def test_presets(self):
        self.assertEqual(W.resolve_settings({"preset": "vanilla"})["groups"], [])
        # the middle option (the lead, 2026-11-22): the default's doors, a random mix of links
        self.assertEqual(W.resolve_settings({"preset": "sectors"})["pairing"], "any")
        self.assertEqual(W.resolve_settings({"preset": "sectors"})["groups"],
                         W.resolve_settings({"preset": "default"})["groups"])
        # everything, but the Main Deck - Sector 2 passage's after-Nettori version (the lead, 2026-11-22)
        self.assertEqual(W.resolve_settings({"preset": "all"})["groups"], [g for g in W.GROUPS if g != "passage-late"])
        self.assertNotIn("passage-late", sum((p["groups"] for p in W.PRESETS.values()), []))

    def test_overrides(self):
        c = W.resolve_settings({"preset": "sectors", "groups": ["tube", "transition"], "pairing": "any",
                                "keep_vanilla": ["aria/bound-00-04-left"], "seed": 9})
        self.assertEqual(c["groups"], ["tube", "transition"])
        self.assertEqual((c["pairing"], c["keep_vanilla"], c["seed"]), ("any", ["aria/bound-00-04-left"], 9))

    def test_refusals(self):
        for bad in ({"preset": "chaos"}, {"pairing": "random"}, {"groups": ["tubes"]}, {"groups": "tube"},
                    {"groups": ["tube", "tube"]}, {"colour": 1}, {"version": 2}, {"seed": "1"},
                    {"keep_vanilla": "aria/x"}):
            with self.assertRaises(W.WorldError, msg=str(bad)):
                W.resolve_settings(bad)


class OptionsTest(Starts, unittest.TestCase):
    def gen(self, settings, seed=1, ends=None):
        w = world(ends or sample())
        return w, W.gen_options(w, settings, seed)

    def assert_valid(self, w, doc):
        errors, warnings = W.check(doc["links"], w, groups=doc["crossings"]["groups"])
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])                                  # no orphan
        # every crossing two-way, and each boundary linked whole: an end is linked with its partner or not at all
        linked = {w.end("exit", ln["exit"])["key"] for ln in doc["links"]}
        for k in linked:
            self.assertIn(w.table[k]["partner"], linked, k)
        self.assertNotIn("one_way_neighbours", doc)
        if doc["links"]:
            ok, facts = W.strongly_connected(doc["links"], w)
            self.assertTrue(ok, facts)

    def groups_linked(self, w, doc):
        return {W.group_of(w.end("exit", ln["exit"])) for ln in doc["links"]}

    def test_vanilla_links_nothing(self):
        w, doc = self.gen({"preset": "vanilla"})
        self.assertEqual(doc["links"], [])
        self.assertTrue(all("group" in u["reason"] for u in doc["unlinked"]))

    def test_default_every_preset_group_and_valid(self):
        for seed in range(20):
            w, doc = self.gen({}, seed)
            self.assert_valid(w, doc)
            self.assertEqual(self.groups_linked(w, doc) - {"tube", "elevator", "transition", "forbidden"}, set())
            linked = {W.end_name(w, k) for k in (w.end("exit", ln["exit"])["key"] for ln in doc["links"])}
            # every Fusion end of the pool is linked (its partner too, so nothing is left an orphan)
            pool = [e for e in w.table.values() if e["engine"] == "fusion" and e["group"] in ("tube", "elevator")]
            self.assertEqual({W.end_name(w, e["key"]) for e in pool} - linked, set(), seed)
            # 12 Fusion ends (6 boundaries) and 7 rooms (14 boundaries, 28 ends): cross-first crosses every Fusion end
            # and pairs the castle's other 16 ends inside the castle; nothing is left unlinked
            cross = [p for p in doc["pairs"] if "(cross)" in p["form"]]
            self.assertEqual(len(cross), 12)
            self.assertEqual(doc["kinds"], {"station-castle": 12, "station-station": 0, "castle-castle": 8})
            self.assertFalse(any(u["end"].startswith("aria/") for u in doc["unlinked"]), doc["unlinked"])

    def test_sectors_random_mix(self):
        """The middle option: the default's doors; the number of station-castle links drawn per seed (every even
        count from 2 to the station's 12 ends), the rest paired inside each game."""
        seen = set()
        for seed in range(30):
            w, doc = self.gen({"preset": "sectors"}, seed)
            self.assert_valid(w, doc)
            self.assertEqual(self.groups_linked(w, doc) - {"tube", "elevator", "transition", "forbidden"}, set())
            k = doc["kinds"]
            self.assertEqual(2 * (k["station-station"]) + k["station-castle"], 12)     # every station end linked
            self.assertEqual(2 * (k["castle-castle"]) + k["station-castle"], 28)       # every castle end linked
            seen.add(k["station-castle"])
        self.assertGreater(len(seen), 3, seen)
        self.assertTrue(min(seen) >= 2 and max(seen) <= 12 and all(c % 2 == 0 for c in seen), seen)

    def test_cross_only_leaves_whole_boundaries(self):
        # more Fusion ends than rooms: what does not cross stays a vanilla pair, never an orphan
        for seed in range(10):
            w, doc = self.gen({"preset": "default", "pairing": "cross-only"}, seed)
            self.assert_valid(w, doc)
            self.assertTrue(all("(cross)" in p["form"] for p in doc["pairs"]))
            self.assertTrue(any("vanilla pair" in u["reason"] for u in doc["unlinked"]))

    def test_all_any(self):
        for seed in range(20):
            w, doc = self.gen({"preset": "all"}, seed)
            self.assert_valid(w, doc)
            # every Fusion end of every group is linked: the passages and the side link too
            linked = {p[k] for p in doc["pairs"] for k in ("a", "b")}
            fus = {W.end_name(w, k) for k, e in w.table.items() if e["engine"] == "fusion"}
            self.assertEqual(fus - linked, set(), seed)

    def test_any_mixes_inside_and_across(self):
        forms = set()
        for seed in range(30):
            _, doc = self.gen({"preset": "all"}, seed)
            forms |= {p["form"] for p in doc["pairs"]}
        self.assertTrue(any("(fusion)" in f for f in forms), forms)
        self.assertTrue(any("(cross)" in f for f in forms), forms)

    def test_keep_vanilla(self):
        for seed in range(10):
            w, doc = self.gen({"keep_vanilla": ["aria/bound-00-04-left", "fusion/f1-48-104"]}, seed)
            self.assert_valid(w, doc)
            names = {ln["exit"] for ln in doc["links"]} | {ln["arrival"] for ln in doc["links"]}
            self.assertNotIn("aria/bound-00-04-left", names)
            self.assertNotIn("aria/nbr-00-04-left", names)          # its boundary's other end stays with it
            # the tube's other end stays with it: kept as a vanilla pair
            self.assertNotIn("fusion/f1-48-104", names)
            self.assertNotIn("fusion/f2-52-127", names)
        with self.assertRaises(W.WorldError):
            self.gen({"keep_vanilla": ["aria/nowhere"]})

    def test_deterministic_and_varied(self):
        a = self.gen({}, 5)[1]
        b = self.gen({}, 5)[1]
        self.assertEqual(a["links"], b["links"])
        self.assertGreater(len({str(self.gen({}, s)[1]["links"]) for s in range(10)}), 3)
        self.assertEqual(a["crossings"]["seed"], 5)
        self.assertEqual(self.gen({"seed": 7})[1]["crossings"]["seed"], 1)      # an explicit seed wins

    def test_no_fusion_loop_inside_one_area(self):
        for seed in range(30):
            w, doc = self.gen({"preset": "all"}, seed)
            for p in doc["pairs"]:
                if "(fusion)" in p["form"]:
                    x, y = w.end("exit", p["a"]), w.end("exit", p["b"])
                    self.assertNotEqual(x["area_from"], y["area_from"], p)

    def test_turning_straight_back_returns(self):
        """Round R2 (the lead: two-way castle crossings): from every end, leaving and then leaving again through the
        end arrived at brings the hero back to the end he left from, and an end of a transition room's side is
        linked only together with the other end of that side."""
        for preset in ("default", "sectors", "all"):
            for seed in range(10):
                w, doc = self.gen({"preset": preset}, seed)
                to = {ln["exit"]: ln["arrival"] for ln in doc["links"]}
                for x, y in to.items():
                    self.assertEqual(to.get(y), x, (preset, seed, x))
                rooms = {}
                for ln in doc["links"]:
                    k = w.end("exit", ln["exit"])["key"]
                    if k[0] == "aria":
                        rooms.setdefault((k[1], k[2]), set()).add(len(k))
                self.assertTrue(all(v == {3, 4} for v in rooms.values()), (preset, seed, rooms))

    def test_both_sides_of_a_room_may_cross(self):
        both = 0
        for seed in range(20):
            w, doc = self.gen({}, seed)
            sides = {}
            for ln in doc["links"]:
                k = w.end("exit", ln["exit"])["key"]
                if k[0] == "aria":
                    sides.setdefault(k[1], set()).add(k[2])
            both += sum(1 for v in sides.values() if v == {"left", "right"})
        self.assertGreater(both, 0)

    def test_check_refuses_a_group_out_of_play(self):
        w, doc = self.gen({"preset": "all"}, 2)
        errors, _ = W.check(doc["links"], w, groups=["tube", "elevator", "transition", "forbidden"])
        if any(W.group_of(w.end("exit", ln["exit"])) in ("passage", "side-link") for ln in doc["links"]):
            self.assertTrue(any("W1" in e and "leave vanilla" in e for e in errors), errors)

    def test_settings_in_a_links_file_reach_the_build_rules(self):
        w, doc = self.gen({"preset": "all"}, 4)
        self.assertEqual(W.settings_groups(doc), [g for g in W.GROUPS if g != "passage-late"])
        self.assertIsNone(W.settings_groups({"links": []}))


class PreferredRecordTest(unittest.TestCase):
    def test_bound_record_preferred_for_aria(self):
        ends = sample()
        a = next(e for e in ends if e["key"] == ("aria", "03-23", "right"))
        # an older record of the same door, earlier in the file: the generator still names the bound-* one
        w = world(ends, extra=[("exit", "aria/dance-hall-03-23", a["key"]), ("arrival", "aria/dance-hall-03-23",
                                                                               a["key"])])
        w.exits_for[a["key"]].sort(key=lambda r: r != "aria/dance-hall-03-23")
        w.arrivals_for[a["key"]].sort(key=lambda r: r != "aria/dance-hall-03-23")
        self.assertEqual(w.pref("exit", a["key"]), "aria/bound-03-23-right")
        self.assertEqual(w.pref("arrival", a["key"]), "aria/bound-03-23-right")
        # and the W6 rule accepts the later record linked alone
        f = next(e for e in ends if e["key"][0] == "fusion" and e["out"] == "left" and e["group"] == "tube")
        links = [{"exit": "aria/bound-03-23-right", "arrival": ref(f)}, {"exit": ref(f),
                                                                          "arrival": "aria/bound-03-23-right"}]
        self.assertEqual(W.check(links, w, groups=["tube", "transition"])[0], [])


class CrossingsBuildTest(unittest.TestCase):
    def test_links_document_with_settings_resolves(self):
        raw = {"fusion": {"engine": "fusion", "arrival_fields": [], "exit_fields": [], "arrivals": [{"name": "a"}],
                          "exits": [{"name": "x"}]},
               "aria": {"engine": "aria", "arrival_fields": [], "exit_fields": [], "arrivals": [], "exits": []},
               "links": {"rules": "world", "crossings": W.resolve_settings({}), "pairs": [], "unlinked": [],
                         "links": []}}
        m = crossings.resolve(raw, layout.load())
        self.assertEqual(m["rules"], "world")


class HallwayTest(unittest.TestCase):
    """W9 (the lead's playtest, 2026-11-23: "3 Aria hallway transition rooms in a row"; m14-crossings.md 8.9): over seeds
    1-40 of every preset on today's ends (the generator's own data, no ROM), no link joins two castle transition
    rooms' own doors. The test's own test, not world_links.hallways, so a generator without the rule fails here
    (mutation: world_links.hallways made always false)."""

    def test_no_transition_room_into_another(self):
        import json
        from rando.gen import crossing_ends as CE
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rando", "gen", "data", "crossing-ends.json")
        with open(p, encoding="utf-8") as f:
            w = CE.world(json.load(f))

        def hall(e):
            return e["engine"] == "aria" and e["class"] == "transition"
        for preset in W.PRESETS:
            for seed in range(1, 41):
                doc = W.gen_options(w, {"preset": preset}, seed=seed)
                bad = [(ln["exit"], ln["arrival"]) for ln in doc["links"]
                       if hall(w.end("exit", ln["exit"])) and hall(w.end("arrival", ln["arrival"]))]
                self.assertEqual(bad, [], "%s seed %d" % (preset, seed))
        # and the world rules refuse such a link in a seed's table
        a, b = sorted(k for k, e in w.table.items() if hall(e))[:2]
        links = [{"exit": w.pref("exit", a), "arrival": w.pref("arrival", b)}]
        errors, _ = W.check(links, w, groups=list(W.GROUPS))
        self.assertTrue(any("W9" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
