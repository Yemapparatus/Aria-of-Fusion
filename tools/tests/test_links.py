"""Unit tests for the world link rules and generator (tools/world_links.py) and the links checks of
tools/crossings.py. Synthetic ends only: no ROMs needed."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import crossings  # noqa: E402
import layout  # noqa: E402
import world_links as W  # noqa: E402

OPP = W.OPPOSITE


def fend(area, room, door, out, partner, kind="horizontal", excluded=None):
    key = ("fusion", area, room, door)
    return {"key": key, "engine": "fusion", "kind": kind, "class": "tube" if kind == "horizontal" else kind,
            "out": out, "in": OPP[out], "area_from": "fusion:F%d" % area, "area_to": "fusion:F%d" % partner[1],
            "partner": partner, "excluded": excluded, "label": "F%d/%d/%d" % (area, room, door)}


def aend(room, side, frm, to, excluded=None):
    return {"key": ("aria", room, side), "engine": "aria", "kind": "horizontal", "class": "transition", "out": side,
            "in": OPP[side], "area_from": "aria:" + frm, "area_to": "aria:" + to, "partner": None,
            "excluded": excluded, "label": "A%s-%s" % (room, side)}


def ref(e):
    k = e["key"]
    if k[0] == "fusion":
        return "fusion/f%d-%d-%d" % k[1:]
    return "aria/%s%s-%s" % ("n" if len(k) == 4 else "a", k[1], k[2])


def world(ends, extra_exits=()):
    table = {e["key"]: e for e in ends}
    by_ref = {}
    for e in ends:
        by_ref[("exit", ref(e))] = e["key"]
        by_ref[("arrival", ref(e))] = e["key"]
    for name, key in extra_exits:
        by_ref[("exit", name)] = key
    return W.World(None, table=table, by_ref=by_ref)


def sample():
    """Main Deck (0) <-> F1 by an elevator, F1 <-> F2 by a tube; two castle transition rooms."""
    md_e = fend(0, 28, 67, "down", ("fusion", 1, 41, 0), kind="elevator")
    s1_e = fend(1, 41, 0, "up", ("fusion", 0, 28, 67), kind="elevator")
    s1_t = fend(1, 49, 107, "left", ("fusion", 2, 38, 86))
    s2_t = fend(2, 38, 86, "right", ("fusion", 1, 49, 107))
    a1l, a1r = aend("03-23", "left", "Inner", "Dance"), aend("03-23", "right", "Dance", "Inner")
    a2l, a2r = aend("00-07", "left", "Corridor", "Dance"), aend("00-07", "right", "Dance", "Corridor")
    return [md_e, s1_e, s1_t, s2_t, a1l, a1r, a2l, a2r]


def pair(x, y):
    return [{"exit": ref(x), "arrival": ref(y)}, {"exit": ref(y), "arrival": ref(x)}]


class RulesTest(unittest.TestCase):
    def setUp(self):
        self.ends = sample()
        self.md_e, self.s1_e, self.s1_t, self.s2_t, self.a1l, self.a1r, self.a2l, self.a2r = self.ends
        self.w = world(self.ends)

    def check(self, links):
        return W.check(links, self.w)

    def test_lead_example_is_valid(self):
        # walk left out of the tube, walk left into 03-23 (through its right door), and back
        # (the second pair uses another room: W8 keeps one vanilla door per transition room)
        links = pair(self.s1_t, self.a1r) + pair(self.s2_t, self.a2l)
        errors, warnings = self.check(links)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_both_doors_of_a_room_allowed(self):
        # round R2 (the lead, 2026-11-22): W8 is gone; both sides of a transition room may cross
        errors, _ = self.check(pair(self.s1_t, self.a1r) + pair(self.s2_t, self.a1l))
        self.assertEqual(errors, [])

    def test_aria_orphan_warned(self):
        # with the neighbour's door as the room door's partner, linking one end of the side alone leaves the other a
        # one-way door: a warning, which the randomizer's tables never have
        n = dict(self.a1r, key=("aria", "03-23", "right", "door"), out="left", **{"in": "right"},
                 partner=self.a1r["key"], label="N03-23-right")
        a1r = dict(self.a1r, partner=n["key"])
        w = world([e if e is not self.a1r else a1r for e in self.ends] + [n])
        _, warnings = W.check(pair(self.s1_t, a1r), w)
        self.assertTrue(any(x.startswith("orphan: A03-23-right is linked but its vanilla partner N03-23-right")
                            for x in warnings), warnings)

    def test_facing(self):
        errors, _ = self.check(pair(self.s1_t, self.a1l))
        self.assertTrue(any("W4 facing" in e for e in errors), errors)

    def test_one_way(self):
        errors, _ = self.check(pair(self.s1_t, self.a1r)[:1])
        self.assertTrue(any("W3 one-way" in e for e in errors), errors)

    def test_end_used_twice(self):
        links = pair(self.s1_t, self.a1r) + [{"exit": ref(self.a2r), "arrival": ref(self.s1_t)}]
        errors, _ = self.check(links)
        self.assertTrue(any("W2 arrival already the target" in e for e in errors), errors)

    def test_exit_twice(self):
        links = pair(self.s1_t, self.a1r) + [{"exit": ref(self.s1_t), "arrival": ref(self.a2r)}]
        errors, _ = self.check(links)
        self.assertTrue(any("W2 exit already linked" in e for e in errors), errors)

    def test_not_a_boundary_end(self):
        errors, _ = self.check([{"exit": "fusion/nowhere", "arrival": ref(self.a1r)}])
        self.assertTrue(any("W1" in e for e in errors), errors)

    def test_excluded(self):
        self.a1r["excluded"] = "Forbidden Area"
        errors, _ = self.check(pair(self.s1_t, self.a1r))
        self.assertTrue(any("excluded" in e for e in errors), errors)

    def test_elevator_mixed_either_side(self):
        for a in (self.a1l, self.a1r):
            errors, _ = self.check(pair(self.md_e, a))
            self.assertEqual(errors, [], a["label"])

    def test_elevator_never_with_fusion_horizontal(self):
        errors, _ = self.check(pair(self.md_e, self.s1_t))
        self.assertTrue(any("W4" in e for e in errors), errors)

    def test_elevator_elevator_facing(self):
        md2 = fend(0, 25, 68, "down", ("fusion", 2, 29, 0), kind="elevator")
        s2e = fend(2, 29, 0, "up", ("fusion", 0, 25, 68), kind="elevator")
        w = world(self.ends + [md2, s2e])
        self.assertEqual(W.check(pair(self.md_e, s2e) + pair(md2, self.s1_e), w)[0], [])
        self.assertTrue(W.check(pair(self.md_e, md2), w)[0])          # down out, up in: turned around

    def test_self_link(self):
        errors, _ = self.check([{"exit": ref(self.a1r), "arrival": ref(self.a1r)}])
        self.assertTrue(any("W5" in e for e in errors), errors)

    def test_shadowed_exit(self):
        # a second Aria exit record for the same door: the Aria hook takes the first LINKED record, so linking the
        # second alone works (src/aria/crossing.c aria_exit_target) ...
        w = world(self.ends, extra_exits=[("aria/late-duplicate", self.a1r["key"])])
        links = [{"exit": "aria/late-duplicate", "arrival": ref(self.s1_t)},
                 {"exit": ref(self.s1_t), "arrival": ref(self.a1r)}]
        self.assertEqual(W.check(links, w)[0], [])
        # ... but not when the earlier record of that door is linked as well: the later one never fires
        links.append({"exit": ref(self.a1r), "arrival": ref(self.s2_t)})
        errors, _ = W.check(links, w)
        self.assertTrue(any("W6" in e and "late-duplicate" in e for e in errors), errors)
        # a Fusion exit stays first-record-only
        w = world(self.ends, extra_exits=[("fusion/late-duplicate", self.s1_t["key"])])
        errors, _ = W.check([{"exit": "fusion/late-duplicate", "arrival": ref(self.a1r)},
                             {"exit": ref(self.a1r), "arrival": ref(self.s1_t)}], w)
        self.assertTrue(any("W6" in e for e in errors), errors)

    def test_orphan_warning(self):
        errors, warnings = self.check(pair(self.s1_t, self.a1r))
        self.assertEqual(errors, [])
        self.assertTrue(any("orphan" in x and "F2/38/86" in x for x in warnings), warnings)

    def test_fusion_to_fusion_and_aria_to_aria(self):
        # same-engine links are allowed (the engines hand over to themselves)
        self.assertEqual(self.check(pair(self.a2l, self.a1r))[0], [])
        self.assertEqual(self.check(pair(self.s1_t, self.s2_t))[0], [])


class GeneratorTest(unittest.TestCase):
    def ends(self):
        return sample()

    def test_valid_and_complete(self):
        w = world(self.ends())
        links, unlinked, pairs = W.generate(w, 7)
        self.assertEqual(W.check(links, w)[0], [])
        self.assertEqual(len(links), 2 * len(pairs))
        # 4 Fusion ends, 2 transition rooms: one end of each room links (W8), the other two Fusion ends pair together
        aria_linked = [k for x, y, _ in pairs for k in (x["key"], y["key"]) if k[0] == "aria"]
        self.assertEqual(sorted(k[1] for k in aria_linked), ["00-07", "03-23"])
        reasons = sorted(r for _, r in unlinked)
        self.assertEqual(sum("W8" in r for r in reasons), 2, reasons)
        self.assertEqual(sum("vanilla pair" in r for r in reasons), 2, reasons)   # the elevator pair
        self.assertEqual(W.check(links, w)[1], [])                                 # no orphans

    def test_deterministic(self):
        a = W.generate(world(self.ends()), 3)[0]
        b = W.generate(world(self.ends()), 3)[0]
        self.assertEqual(a, b)
        seen = {str(W.generate(world(self.ends()), s)[0]) for s in range(12)}
        self.assertGreater(len(seen), 1)

    def test_excluded_partner_stays_vanilla(self):
        ends = self.ends()
        ends[3]["excluded"] = "test"                              # s2 tube end excluded -> s1 tube end stays too
        links, unlinked, _ = W.generate(world(ends), 1)
        reasons = {e["label"]: r for e, r in unlinked}
        self.assertIn("F2/38/86", reasons)
        self.assertIn("partner", reasons["F1/49/107"])
        self.assertEqual(W.check(links, world(ends))[1], [])      # no orphans

    def test_missing_record(self):
        ends = self.ends()
        w = world(ends)
        del w.arrival_of[ends[4]["key"]]
        _, unlinked, _ = W.generate(w, 1)
        self.assertTrue(any("no arrival record" in r for _, r in unlinked))

    def test_surplus_pairs_inside_a_game(self):
        ends = self.ends() + [aend("00-04", "left", "Reservoir", "Corridor"),
                              aend("00-04", "right", "Corridor", "Reservoir")]
        w = world(ends)
        links, unlinked, pairs = W.generate(w, 2)
        self.assertEqual(W.check(links, w)[0], [])
        self.assertEqual(W.check(links, w)[1], [])                   # no orphans: elevators go in vanilla pairs
        rooms = [k[1] for x, y, _ in pairs for k in (x["key"], y["key"]) if k[0] == "aria"]
        self.assertEqual(len(rooms), len(set(rooms)))               # W8: one end per room


class GraphTest(unittest.TestCase):
    def test_reachability(self):
        ends = sample()
        w = world(ends)
        md_e, s1_e, s1_t, s2_t, a1l, a1r, a2l, a2r = ends
        old = W.START
        W.START = "fusion:F0"
        try:
            # vanilla: F0 <-> F1 <-> F2, the castle unreached
            _, seen = W.graph([], w)
            self.assertEqual(seen, {"fusion:F0", "fusion:F1", "fusion:F2"})
            # one end of 03-23 linked (its right door, toward Inner): arriving there the hero walks out of the vanilla
            # left door into Dance; Inner lies behind the linked door and is not reached through this room
            _, seen = W.graph(pair(s1_t, a1r), w)
            self.assertIn("aria:Dance", seen)
            self.assertNotIn("aria:Inner", seen)
            # both doors of 03-23 linked: the hero only passes through the room, the castle is never entered
            _, seen = W.graph(pair(s1_t, a1r) + pair(s2_t, a1l), w)
            self.assertNotIn("aria:Inner", seen)
            self.assertNotIn("aria:Dance", seen)
            self.assertIn("fusion:F2", seen)                     # through the room, out of its other door
            edges, _ = W.graph(pair(s1_t, a1r) + pair(s2_t, a1l), w)
            self.assertEqual(edges[W.ROOM_NODE + "03-23"], {"fusion:F1", "fusion:F2"})
        finally:
            W.START = old


class CrossingsWorldModeTest(unittest.TestCase):
    RAW = {"fusion": {"engine": "fusion", "arrival_fields": [], "exit_fields": [],
                      "arrivals": [{"name": "a"}, {"name": "b"}], "exits": [{"name": "x"}, {"name": "y"}]},
           "aria": {"engine": "aria", "arrival_fields": [], "exit_fields": [], "arrivals": [], "exits": []}}

    def raw(self, links, rules=None):
        r = dict(self.RAW)
        r["links"] = {"links": links}
        if rules:
            r["links"]["rules"] = rules
        return r

    def test_basic_allows_shared_arrival(self):
        links = [{"exit": "fusion/x", "arrival": "fusion/a"}, {"exit": "fusion/y", "arrival": "fusion/a"}]
        m = crossings.resolve(self.raw(links), layout.load())
        self.assertEqual(m["rules"], "basic")

    def test_world_refuses_shared_arrival(self):
        links = [{"exit": "fusion/x", "arrival": "fusion/a"}, {"exit": "fusion/y", "arrival": "fusion/a"}]
        with self.assertRaisesRegex(crossings.CrossingError, "at most once"):
            crossings.resolve(self.raw(links, "world"), layout.load())

    def test_bad_rules(self):
        with self.assertRaisesRegex(crossings.CrossingError, "rules"):
            crossings.resolve(self.raw([], "loose"), layout.load())

    def test_capacity_ids(self):
        # 70 arrivals per engine stay far below the 15-bit local index and the kernel's continue marker 0x7FFE
        raw = self.raw([])
        raw["fusion"] = dict(raw["fusion"], arrivals=[{"name": "a%d" % i} for i in range(70)],
                             exits=[{"name": "x%d" % i} for i in range(70)])
        raw["links"] = {"links": [{"exit": "fusion/x%d" % i, "arrival": "fusion/a%d" % (69 - i)} for i in range(70)],
                        "rules": "world"}
        m = crossings.resolve(raw, layout.load())
        self.assertEqual(m["fusion"]["arrivals"][-1]["id"], 70)
        self.assertLess(70, crossings.MAX_LOCAL)
        self.assertEqual(len(m["links"]), 70)


class CommitArrivalTest(unittest.TestCase):
    """R1 lane S2 (docs/design/m14-swap.md 10): a field's default, and no exit may lead to an arrival that commits."""
    RAW = {"fusion": {"engine": "fusion", "arrival_fields": [], "exit_fields": [], "arrivals": [{"name": "a"}],
                      "exits": [{"name": "x"}]},
           "aria": {"engine": "aria", "exit_fields": [], "exits": [{"name": "y"}],
                    "arrival_fields": [{"name": "commit", "type": "u8", "default": 0}],
                    "arrivals": [{"name": "plain"}, {"name": "landing", "commit": 1}]}}

    def raw(self, links):
        return dict(self.RAW, links={"links": links})

    def test_default(self):
        m = crossings.resolve(self.raw([]), layout.load())
        self.assertEqual([r["values"]["commit"] for r in m["aria"]["arrivals"]], [0, 1])

    def test_link_to_plain_allowed(self):
        m = crossings.resolve(self.raw([{"exit": "fusion/x", "arrival": "aria/plain"}]), layout.load())
        self.assertEqual(m["links"][0]["arrival_id"], "0x8001")

    def test_link_to_commit_refused(self):
        with self.assertRaisesRegex(crossings.CrossingError, "never commits"):
            crossings.resolve(self.raw([{"exit": "fusion/x", "arrival": "aria/landing"}]), layout.load())

    def test_repository_landing(self):
        # the repository's own data: the ship's landing commits, its departure does not, and no link file leads there
        L = layout.load()
        ship = L.raw["ship"]
        for links in (None, "crossings/links-demo.json", L.raw["samus_mode"]["links"]):
            m = crossings.resolve(crossings.load(links=links), L)
            land = crossings.parse_arrival(ship["landing_arrival"], m)
            dep = crossings.parse_arrival(ship["depart_arrival"], m)
            self.assertEqual(m["aria"]["arrivals"][(land & 0x7FFF) - 1]["values"]["commit"], 1)
            self.assertEqual(m["aria"]["arrivals"][(dep & 0x7FFF) - 1]["values"]["commit"], 0)
            self.assertEqual(sum(r["values"]["commit"] for r in m["aria"]["arrivals"]), 1)


if __name__ == "__main__":
    unittest.main()
