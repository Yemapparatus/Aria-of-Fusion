"""Unit tests for tools/soma_logic.py, the Soma mode's logic (no ROMs needed: synthetic rows and rooms).
docs/design/m8-soma-bosses.md 9.2: Mega-X needs a heavy weapon before it (the lead, 2026-11-19); round 5
(m8-soma-pickups.md 29): the way through the rooms, blocks by the side he meets them (the dive kick under him, Black
Panther beside, Hippogryph below, the slide in a one-block passage), gates and his logical Wave Beam counted once
built, MARS's levels each its own. Mutation: run these against round 4's tools/soma_logic.py (git show
2e543ba:tools/soma_logic.py): they fail; the slide's three against 04ce25c's (before round 5's notes) fail too
(VERIFIED)."""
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


def grid(rows_):
    """A room from rows of symbols: # solid, . air, s beam (shot) block, S Speed Booster block, b bomb block, 1 a blue
    (level 1) hatch, = an elevator's platform."""
    sym = {"#": "solid", ".": "air", "s": "shot", "S": "speed", "b": "bomb", "1": "hatch1", "=": "elev"}
    return {"w": len(rows_[0]), "h": len(rows_), "k": [sym[c] for r in rows_ for c in r]}


class TestBlocksBySide(unittest.TestCase):
    """Round 5 (m8-soma-pickups.md 29): a breakable block is passed by what breaks it from the side he meets it."""

    PIT = ["#######",
           "#.....#",
           "#.....#",
           "#.....#",
           "###s###",
           "#.....#",
           "#.....#",
           "#######"]

    def test_beam_block_under_him_needs_the_dive_kick(self):
        rm = grid(self.PIT)
        self.assertNotIn((3, 6), L.walk(rm, {}, {(1, 3)}))                      # his swing does not reach down
        self.assertNotIn((3, 6), L.walk(rm, {"dj": True}, {(1, 3)}))
        self.assertIn((3, 6), L.walk(rm, {"dj": True, "kick": True}, {(1, 3)}))

    def test_beam_block_beside_him_any_hit(self):
        rm = grid(["#######",
                   "#..s..#",
                   "#..s..#",
                   "#######"])
        self.assertIn((5, 2), L.walk(rm, {}, {(1, 2)}))

    def test_kick_only_with_kicker_skeleton_the_double_jump_and_once_built(self):
        self.assertFalse(L.kit_of({L.KICKER}, kick_breaks=True)["kick"])          # no Malphas: no dive kick
        self.assertFalse(L.kit_of({L.MALPHAS}, kick_breaks=True)["kick"])         # no Kicker Skeleton
        self.assertTrue(L.kit_of({L.MALPHAS, L.KICKER}, kick_breaks=True)["kick"])
        self.assertFalse(L.kit_of({L.MALPHAS, L.KICKER}, kick_breaks=False)["kick"])   # not built: not counted
        self.assertEqual(L.KICKER, ("ability soul", 3))                           # Aria's ability soul 3

    # Round 5 (m8-soma-pickups.md 35; the lead, 2026-11-20: "Make slide break beam-breakable blocks"): a one-block
    # passage six blocks long from x 3, a beam block five in from his last place upright (x 2): in the passage he
    # slides and has no swing, and from the mouth his swing reaches SWING_REACH (3) blocks.
    TUNNEL = ["###########",
              "#..######.#",
              "#......s..#",
              "###########"]

    def test_beam_block_deep_in_a_passage_needs_the_slide_once_built(self):
        rm = grid(self.TUNNEL)
        self.assertNotIn((9, 2), L.walk(rm, {"slide": True}, {(1, 2)}))               # beyond his swing's reach
        self.assertIn((9, 2), L.walk(rm, {"slide": True, "slide_breaks": True}, {(1, 2)}))

    def test_beam_block_in_a_passage_within_a_swing_of_its_mouth(self):
        rm = grid(["###########",
                   "#..######.#",
                   "#....s....#",
                   "###########"])                                                     # three blocks from x 2
        self.assertEqual(L.SWING_REACH, 3)
        self.assertIn((9, 2), L.walk(rm, {"slide": True}, {(1, 2)}))

    def test_slide_breaks_only_with_skeleton_blaze_and_once_built(self):
        self.assertTrue(L.kit_of({L.SLIDER}, slide_breaks=True)["slide_breaks"])
        self.assertFalse(L.kit_of({L.SLIDER}, slide_breaks=False)["slide_breaks"])     # not built: not counted
        self.assertFalse(L.kit_of({("blue soul", 2)}, slide_breaks=True)["slide_breaks"])   # the Giant Bat's form
        self.assertEqual(L.SLIDER, ("ability soul", 1))                                 # Aria's ability soul 1
        self.assertEqual(L.kit_of({L.SLIDER})["slide_breaks"], L.SLIDE_BREAKS)          # the default: as built

    def test_speed_blocks_beside_panther_below_hippogryph(self):
        wall = grid(["#######",
                     "#..S..#",
                     "#..S..#",
                     "#######"])
        self.assertNotIn((5, 2), L.walk(wall, {"speed_below": True}, {(1, 2)}))
        self.assertIn((5, 2), L.walk(wall, {"speed": True}, {(1, 2)}))
        shaft = grid(["#####",
                      "#...#",
                      "#...#",
                      "##S##",
                      "#...#",
                      "#...#",
                      "#####"])
        self.assertNotIn((2, 2), L.walk(shaft, {"speed": True}, {(2, 5)}))        # struck from below
        self.assertIn((2, 2), L.walk(shaft, {"speed_below": True}, {(2, 5)}))
        self.assertNotIn((2, 5), L.walk(shaft, {"speed_below": True, "speed": True}, {(2, 2)}))   # never from above

    def test_bomb_block_under_him_with_buer(self):
        rm = grid([r.replace("s", "b") for r in self.PIT])
        self.assertNotIn((3, 6), L.walk(rm, {}, {(1, 3)}))
        self.assertIn((3, 6), L.walk(rm, {"bomb": True}, {(1, 3)}))

    def test_hatch_levels_each_its_own(self):
        rm = grid(["#######",
                   "#..1..#",
                   "#..1..#",
                   "#######"])
        self.assertNotIn((5, 2), L.walk(rm, {"levels": frozenset({2})}, {(1, 2)}))   # MARS: each level its own
        self.assertIn((5, 2), L.walk(rm, {"levels": frozenset({1})}, {(1, 2)}))
        self.assertIn((5, 2), L.walk(rm, {"level": 2}, {(1, 2)}))                     # the story's deal: up to it


class TestGates(unittest.TestCase):
    ROOM = ["#######",
            "#.....#",
            "#.....#",
            "#.....#",
            "#.....#",
            "#######"]
    GATE = {(3, y): -1 for y in range(1, 5)}         # its switch on the left

    def test_from_the_switch_side(self):
        self.assertIn((5, 4), L.walk(grid(self.ROOM), {}, {(1, 4)}, self.GATE))

    def test_far_side_needs_the_wave_beam(self):
        rm = grid(self.ROOM)
        self.assertNotIn((1, 4), L.walk(rm, {}, {(5, 4)}, self.GATE))
        self.assertIn((1, 4), L.walk(rm, {"wave": True}, {(5, 4)}, self.GATE))

    def test_wave_souls_count_only_once_built(self):
        nm = {"red soul": {4: "Axe Armor", 10: "Siren", 30: "Nightmare", 1: "Winged Skeleton"},
              "blue soul": {14: "Creaking Skull", 2: "Giant Bat"}}
        self.assertEqual(L.wave_ids(nm, ("Axe Armor", "Siren")), {("red soul", 4), ("red soul", 10)})
        self.assertEqual(L.wave_ids(nm, ()), set())
        self.assertEqual(L.wave_ids(nm, ("Giant Bat", "Winged Skeleton")), set())     # built, but not his Wave Beam
        self.assertIn(("blue soul", 14), L.wave_ids(nm, ("Creaking Skull",)))
        self.assertTrue(L.kit_of({("blue soul", 14)}, wave=L.wave_ids(nm))["wave"])   # Creaking Skull: built (lane O2c)
        self.assertFalse(L.kit_of({("blue soul", 14)}, wave=L.wave_ids(nm, L.WAVE_BUILT[:-1]))["wave"])  # before it
        self.assertTrue(L.kit_of({("red soul", 30)}, wave=L.wave_ids(nm))["wave"])   # Nightmare: built in round 5
        self.assertTrue(L.kit_of({("red soul", 10)}, wave=L.wave_ids(nm))["wave"])


def station():
    """Three rooms in a row, joined by doors: A (0/0) -- B (0/1), a bomb block under the way down to B's far door,
    -- C (0/2), behind a blue hatch. Doors are fusion_doors.doors records."""
    A = grid(["##########",
              "#........#",
              "#........#",
              "##########"])
    B = grid(["##########",
              "#........#",
              "#........#",
              "#######b##",
              "#........#",
              "#........#",
              "##########"])
    C = grid(["##########",
              "#1.......#",
              "#1.......#",
              "##########"])

    def door(i, room, x, y, dst):
        return {"index": i, "type": 3, "room": room, "x": [x, x], "y": [y, y + 1], "dst_door": dst,
                "level": 0, "elev": False}
    doors = [door(0, 0, 8, 1, 1), door(1, 1, 1, 1, 0), door(2, 1, 8, 4, 3), door(3, 2, 0, 1, 2)]
    doors[3]["level"] = 1
    return {"rooms": {(0, 0): A, (0, 1): B, (0, 2): C}, "doors": {0: doors}, "conn": {}, "gates": {},
            "plat": {}}


class TestWorld(unittest.TestCase):
    """Round 5 (m8-soma-pickups.md 29): the rooms joined by doors, the kit gathered on the way."""

    def test_reach_through_doors(self):
        W = station()
        cells, prev = L.world_reach(W, {"bomb": True, "levels": frozenset({1})}, (0, 0))
        self.assertIn((0, 2), cells)
        self.assertEqual(L.route(W, prev, (0, 2)), ["0/0", "0/1", "0/2"])

    def test_blocks_and_hatches_on_the_way(self):
        W = station()
        cells, _ = L.world_reach(W, {"levels": frozenset({1})}, (0, 0))
        self.assertNotIn((0, 2), cells)                                      # B's bomb block, no Buer
        cells, _ = L.world_reach(W, {"bomb": True}, (0, 0))
        self.assertNotIn((0, 2), cells)                                      # C's blue hatch, no level 1

    def test_stop_room(self):
        W = station()
        cells, _ = L.world_reach(W, {"bomb": True, "levels": frozenset({1})}, (0, 0), stop_rooms={(0, 1)})
        self.assertIn((0, 1), cells)
        self.assertNotIn((0, 2), cells)                                      # not past a boss not yet beaten

    def test_gather(self):
        W = station()
        spots = [{"area": 0, "room": 0, "x": 4, "y": 2},                    # Buer in A
                 {"area": 0, "room": 1, "x": 4, "y": 5},                    # a heavy weapon in B's lower half
                 {"area": 0, "room": 2, "x": 5, "y": 2}]                    # C, behind the blue hatch
        gets = [[("blue soul", 4)], [("weapon", 18)], [("weapon", 34)]]
        rows, owned, levels, cells, _ = L.gather(W, spots, gets, [], (0, 0), [(1, (0, 1))])
        self.assertEqual(rows, {0, 1, 2})                                    # Buer opens B, B's room gives level 1
        self.assertEqual(levels, {1})
        rows, *_ = L.gather(W, spots, gets, [], (0, 0), [])
        self.assertEqual(rows, {0, 1})                                       # no level: C stays shut
        rows, *_ = L.gather(W, spots, gets, [], (0, 0), [(1, (0, 1))], skip={0})
        self.assertEqual(rows, set())                                        # Buer's row skipped: nothing past A
        self.assertEqual(L.meets(spots, gets, HEAVY, [1, 2], lambda k: True), [(1, 18), (2, 34)])


if __name__ == "__main__":
    unittest.main()
