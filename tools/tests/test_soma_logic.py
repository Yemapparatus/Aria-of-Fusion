"""Unit tests for tools/soma_logic.py, the Soma mode's first logic rule (no ROMs needed: synthetic rows and rooms).
docs/design/m8-soma-bosses.md 9.2: Mega-X needs a heavy weapon before it (the lead, 2026-11-19)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import soma_logic as L  # noqa: E402

HEAVY = {18, 34}                    # two heavy weapons' indexes (Aria's Broadsword and Hammer in the real table)


def rows():
    """A story in brief: two ability spots before Mega-X, Mega-X, one after; tank rows in Sector 2 (visited before
    Sector 6), Sector 6 itself and Sector 5 (after)."""
    spots = [{"area": 0, "room": 39, "spot": "Main Deck data room"},
             {"area": 2, "room": 18, "spot": "Zazabi"},
             {"area": 6, "room": 13, "spot": "Mega Core-X"},
             {"area": 0, "room": 86, "spot": "Yakuza"},
             {"area": 2, "room": 9, "x": 13, "y": 4},
             {"area": 6, "room": 30, "x": 1, "y": 1},
             {"area": 5, "room": 30, "x": 1, "y": 1},
             {"area": 0, "room": 71, "x": 6, "y": 9}]
    gets = [[("red soul", 31)], [("blue soul", 2)], [("ability soul", 5)], [("ability soul", 4)],
            [("weapon", 18)], [("weapon", 34)], [("weapon", 34)], [("ability soul", 2)]]
    return spots, gets


class TestStoryBefore(unittest.TestCase):
    def test_rows(self):
        spots, _ = rows()
        self.assertEqual(L.story_before(spots, "Mega Core-X"), [0, 1, 4, 7])   # not Sector 6's or 5's, nor Yakuza

    def test_unknown_spot(self):
        spots, _ = rows()
        with self.assertRaises(L.LogicError):
            L.story_before(spots, "Nowhere")


class TestKitBefore(unittest.TestCase):
    def test_kit(self):
        spots, gets = rows()
        kit = L.kit_before(spots, gets, [], "Mega Core-X")
        self.assertTrue(kit["missile"])            # Slime, the data room's
        self.assertTrue(kit["fly"] and kit["slide"])   # the Giant Bat at Zazabi
        self.assertTrue(kit["dj"])                 # Malphas at the Quarantine Bay (0/71)
        self.assertFalse(kit["pbomb"] or kit["screw"])
        self.assertEqual(kit["level"], 2)          # MARS's levels 1 and 2 come before Mega-X in its list

    def test_after_is_not_owned(self):
        spots, gets = rows()
        kit = L.kit_before(spots, gets, [], "Main Deck data room")
        self.assertFalse(kit["missile"])
        self.assertEqual(kit["level"], 0)


class TestRule(unittest.TestCase):
    def test_met(self):
        spots, gets = rows()
        got = L.meets(spots, gets, HEAVY, L.story_before(spots, "Mega Core-X"), lambda k: True)
        self.assertEqual(got, [(4, 18)])           # Sector 2's row; Sector 6's and 5's heavy weapons are after

    def test_not_met_without_a_heavy_weapon_before(self):
        spots, gets = rows()
        gets[4] = [("weapon", 5)]                  # a sword (class 0) in its place: the rule's mutation
        self.assertEqual(L.meets(spots, gets, HEAVY, L.story_before(spots, "Mega Core-X"), lambda k: True), [])

    def test_not_met_when_its_room_is_gated(self):
        spots, gets = rows()
        self.assertEqual(L.meets(spots, gets, HEAVY, L.story_before(spots, "Mega Core-X"), lambda k: k != 4), [])


class TestRoomWalk(unittest.TestCase):
    def room(self, rows_):
        h, w = len(rows_), len(rows_[0])
        sym = {"#": "solid", ".": "air", "P": "pbomb", "B": "bomb"}
        return {"w": w, "h": h, "k": [sym[c] for r in rows_ for c in r]}

    def test_gate(self):
        rm = self.room(["#######",
                        "#..P..#",
                        "#..P..#",
                        "#######"])
        self.assertNotIn((5, 2), L.walk(rm, {}, {(1, 2)}))
        self.assertIn((5, 2), L.walk(rm, {"pbomb": True}, {(1, 2)}))

    def test_slide(self):
        rm = self.room(["#######",
                        "#..####",
                        "#.....#",
                        "#######"])
        self.assertNotIn((5, 2), L.walk(rm, {}, {(1, 2)}))
        self.assertIn((5, 2), L.walk(rm, {"slide": True}, {(1, 2)}))

    def test_kind_names(self):
        self.assertEqual(L.kind_of("CLIPDATA_POWER_BOMB_BLOCK_NEVER_REFORM"), "pbomb")
        self.assertEqual(L.kind_of("CLIPDATA_YELLOW_DOOR"), "hatch3")
        self.assertEqual(L.kind_of("CLIPDATA_AIR"), "air")
        self.assertEqual(L.kind_of(None), "solid")


if __name__ == "__main__":
    unittest.main()
