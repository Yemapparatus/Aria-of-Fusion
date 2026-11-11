"""Unit tests for tools/boundary_facts.py (no ROMs needed)."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import boundary_facts as B  # noqa: E402


def need(v, ev="model"):
    return {"needs": v, "evidence": ev, "source": "x.md"}


def row(world="fusion", sa=(), sl=(), oa=(), ol=()):
    return {"world": world, "areas": ["A", "B"], "kind": "tube", "facing": "left",
            "samus": {"arrive": need(list(sa)), "leave": need(list(sl))},
            "soma": {"arrive": need(list(oa)), "leave": need(list(ol))}}


class TestBoundaryFacts(unittest.TestCase):
    def setUp(self):
        self.doc = {"ends": {"e1": row(), "e2": row(sa=["screw"]), "e3": row(world="aria", ol=["slide"]),
                             "t": {"world": "fusion", "kind": "test point"},
                             "al": {"world": "aria", "kind": "alias", "alias_of": "e3"}}}

    def test_valid(self):
        self.assertEqual(B.validate(self.doc, {"e1", "e2", "e3", "t", "al"}), [])

    def test_missing_crossing_name(self):
        errs = B.validate(self.doc, {"e1", "nope"})
        self.assertTrue(any("nope" in e for e in errs))

    def test_bad_entries(self):
        d = copy.deepcopy(self.doc)
        d["ends"]["e1"]["samus"]["arrive"]["evidence"] = "guess"
        d["ends"]["e2"]["soma"]["leave"]["needs"] = "maybe"
        d["ends"]["al"]["alias_of"] = "t"
        d["ends"]["e3"]["areas"] = ["A"]
        errs = B.validate(d)
        self.assertEqual(len(errs), 4, errs)

    def test_alternatives_allowed(self):
        d = copy.deepcopy(self.doc)
        d["ends"]["e1"]["samus"]["arrive"]["needs"] = [["security-4"], ["speed"]]
        self.assertEqual(B.validate(d), [])
        self.assertEqual(B.fmt(d["ends"]["e1"]["samus"]["arrive"]), "security-4 | speed [m]")

    def test_counts(self):
        c = B.counts(self.doc)
        self.assertEqual(c["fusion"]["ends"], 2)
        self.assertEqual(c["fusion"]["samus"]["open_both_ways"], 1)
        self.assertEqual(c["fusion"]["soma"]["open_both_ways"], 2)
        self.assertEqual(c["aria"]["soma"]["open_both_ways"], 0)
        self.assertEqual(c["aria"]["soma"]["areas_with_none"], ["A"])

    def test_committed_table(self):
        """The committed table validates and covers every end named in crossings/*.json."""
        self.assertEqual(B.validate(B.load(), B.crossing_names()), [])


if __name__ == "__main__":
    unittest.main()
