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


class TestPowamps(unittest.TestCase):
    """Round 6 (m8-soma-pickups.md 39; the lead, 2026-11-20: Killer Mantle kills a Powamp at once, "relevant for
    logic"): a Powamp is a wall in its block and the two above until his kit kills it from where he reaches."""

    # A corridor two blocks tall (as Sector 4 room 19's): the Powamp stands on the floor at x 5 and rises into both
    # rows; he comes from the left.
    CORRIDOR = ["##########",
                "#........#",
                "#........#",
                "##########"]
    # A one-block passage (row 2) over a notch (as Sector 4 room 36's): the Powamp stands in the notch at (5, 3) and
    # rises into the passage; to its left a shaft down from the passage (x 2, rows 2-5) where he stands upright.
    PASSAGE = ["##########",
               "######...#",
               "#........#",
               "##.##.####",
               "##.#######",
               "##.#######",
               "##########"]

    def test_corridor_blocked_without_a_killer(self):
        rm = grid(self.CORRIDOR)
        self.assertNotIn((8, 2), L.walk(rm, {}, {(1, 2)}, powamps={(5, 2)}))
        self.assertIn((8, 2), L.walk(rm, {}, {(1, 2)}))                         # no Powamp: open
        self.assertNotIn((8, 2), L.walk(rm, {"bomb": True, "missile": True, "pbomb": True, "slide": True},
                                        {(1, 2)}, powamps={(5, 2)}))            # nothing else of his kills it

    def test_corridor_passed_by_mantle_ghost_or_panther(self):
        rm = grid(self.CORRIDOR)
        for k in ("mantle", "screw", "speed"):
            self.assertIn((8, 2), L.walk(rm, {k: True}, {(1, 2)}, powamps={(5, 2)}), k)

    def test_mantle_needs_the_cape_to_reach(self):
        # the cape meets its risen box only with his feet one to three blocks before its column (MANTLE_AHEAD), in
        # its foot's row or the row below (MANTLE_ROWS: measured, tools/spikes/soma-pickups/powamp.py), standing tall
        rm, kit, p = grid(self.CORRIDOR), {"mantle": True}, (5, 2)
        self.assertEqual((L.MANTLE_AHEAD, L.MANTLE_ROWS), ((1, 3), (0, 1)))
        for at, killed in (((2, 2), True), ((4, 2), True), ((8, 2), True), ((1, 2), False), ((9, 2), False),
                           ((5, 2), False), ((3, 1), False), ((3, 3), True), ((3, 4), False)):
            self.assertEqual(L.powamp_killed(rm, kit, p, {at}, {at}), killed, at)
        self.assertFalse(L.powamp_killed(rm, kit, p, {(3, 2)}, set()))           # sliding there: no throw

    def test_passage_over_a_notch(self):
        rm = grid(self.PASSAGE)
        pw = {(5, 3)}
        start = {(2, 5)}                                                         # the shaft's foot
        self.assertNotIn((7, 2), L.walk(rm, {"slide": True}, start, powamps=pw))
        self.assertNotIn((7, 2), L.walk(rm, {"slide": True, "speed": True}, start, powamps=pw))   # no dash in it
        self.assertIn((7, 2), L.walk(rm, {"slide": True, "screw": True}, start, powamps=pw))     # his body's touch
        # Killer Mantle from the shaft (x 2, three blocks before it; his feet in rows 3-4, its foot's row and the next)
        self.assertIn((7, 2), L.walk(rm, {"slide": True, "mantle": True}, start, powamps=pw))

    def test_mantle_not_from_above_its_foot(self):
        # from the passage's row alone (no place to stand at or below its foot's row) the cape passes over its box
        rm = grid(["##########",
                   "#....#####",
                   "#........#",
                   "#####.####",
                   "##########"])
        self.assertNotIn((8, 2), L.walk(rm, {"slide": True, "mantle": True}, {(1, 2)}, powamps={(5, 3)}))
        self.assertIn((8, 2), L.walk(rm, {"slide": True, "screw": True}, {(1, 2)}, powamps={(5, 3)}))

    def test_killer_mantle_in_the_kit(self):
        self.assertEqual(L.KILLER_MANTLE, ("red soul", 52))                    # Aria's red soul 52, equipped byte 53
        self.assertTrue(L.kit_of({L.KILLER_MANTLE})["mantle"])
        self.assertFalse(L.kit_of({("red soul", 31)})["mantle"])
        self.assertIn("mantle", L.room_uses(grid(self.CORRIDOR), False, True)[0])   # the cache key knows it
        self.assertNotIn("mantle", L.room_uses(grid(self.CORRIDOR), False, False)[0])


class TestFrozenPowamps(unittest.TestCase):
    """Round 6's freeze (m8-soma-pickups.md 44; the lead, 2026-11-20: "freezing them counts"): a frozen sprite is solid
    to Samus, a platform (mf sprite_util.c), and a frozen Powamp keeps the box it had; an unfrozen one is no floor."""

    # A climb to a ledge (stand at (5..7, 2)) eight rows over the floor: only by standing on the Powamp's top at
    # (3, 6), its blocks (3, 7-9).
    CLIMB = ["#########",
             "#.......#",
             "#.......#",
             "#....####",
             "#.......#",
             "#.......#",
             "#.......#",
             "#.......#",
             "#.......#",
             "#.......#",
             "#.......#",
             "#########"]
    # A passage (row 6) over a notch (6, 7), reached down a shaft (x 10-11) from an upper floor (rows 1-2), as Sector 4
    # room 36's; the goal its west end (1, 6).
    NOTCH = ["#############",
             "#...........#",
             "#...........#",
             "##########..#",
             "##########..#",
             "##########..#",
             "#..........##",
             "######.######",
             "#############"]

    def test_unfrozen_is_no_floor_frozen_is_a_platform(self):
        rm = grid(self.CLIMB)
        self.assertNotIn((6, 2), L.walk(rm, {}, {(1, 10)}, powamps={(3, 9)}))      # its touch pushes him off
        self.assertNotIn((6, 2), L.walk(rm, {}, {(1, 10)}))                          # no Powamp: too high
        self.assertIn((6, 2), L.walk(rm, {"freeze": True}, {(1, 10)}, powamps={(3, 9)}))   # frozen: a step up

    def test_frozen_at_rest_leaves_the_passage(self):
        rm, pw, start = grid(self.NOTCH), {(6, 7)}, {(2, 2)}
        self.assertNotIn((1, 6), L.walk(rm, {"slide": True}, start, powamps=pw))
        self.assertNotIn((1, 6), L.walk(rm, {"slide": True, "freeze": True}, start, powamps=pw))    # frozen risen: a wall
        self.assertNotIn((1, 6), L.walk(rm, {"slide": True, "mantle": True}, start, powamps=pw))    # the cape: above it
        self.assertIn((1, 6), L.walk(rm, {"slide": True, "freeze": True, "freeze_rest": True}, start, powamps=pw))

    def test_cockatrice_from_beyond_its_range(self):
        self.assertEqual((L.COCK_AWAY, L.COCK_ABOVE), ((5, 7), (3, 8)))
        kit, p = {"freeze_rest": True}, (6, 7)
        for at, rest in (((1, 2), True), ((13, 4), True), ((2, 2), False), ((1, 6), False), ((1, 5), False),
                         ((11, -1), True), ((11, -2), False)):
            self.assertEqual(L.powamp_frozen_at_rest(kit, p, {at}), rest, at)
        self.assertFalse(L.powamp_frozen_at_rest({"freeze": True}, p, {(1, 2)}))      # Catoblepas: not from there

    def test_freeze_souls(self):
        cock, cato = ("red soul", 21), ("blue soul", 9)
        self.assertEqual({k: L.kit_of({cock})[k] for k in ("freeze", "freeze_rest")}, {"freeze": True,
                                                                                         "freeze_rest": True})
        self.assertEqual({k: L.kit_of({cato})[k] for k in ("freeze", "freeze_rest")}, {"freeze": True,
                                                                                         "freeze_rest": False})
        self.assertFalse(any(L.kit_of({("weapon", n)})["freeze"] for n in range(59)))   # the petrify weapon left out
        self.assertIn("freeze_rest", L.room_uses(grid(self.NOTCH), False, True)[0])


class TestGerons(unittest.TestCase):
    """Round 6's second small batch (m8-soma-pickups.md 49; the lead, 2026-11-21: "Gerons should be included in
    logic", "Black Panther: Not kill Gerons"): a Geron makes its column's four blocks solid until his kit kills it."""

    # A corridor two blocks tall (rows 3-4) with a Geron standing on block (5, 4): its column rows 3-6 solid.
    ROOM = ["##########",
            "##########",
            "##########",
            "#........#",
            "#........#",
            "#........#",
            "#........#",
            "##########"]

    def test_cells(self):
        self.assertEqual(L.geron_cells((5, 4, "super")), {(5, 3), (5, 4), (5, 5), (5, 6)})

    def test_each_kind_by_its_killers(self):
        rm = grid(self.ROOM)
        for kind, kills, keeps in (("missile", ("geron_missile", "pbomb", "screw"), ("geron_super", "speed")),
                                   ("super", ("geron_super", "pbomb", "screw"), ("geron_missile", "speed")),
                                   ("pbomb", ("pbomb", "screw"), ("geron_missile", "geron_super", "speed"))):
            g = {(5, 4, kind)}
            self.assertNotIn((8, 6), L.walk(rm, {}, {(1, 6)}, gerons=g), kind)
            for k in kills:
                self.assertIn((8, 6), L.walk(rm, {k: True}, {(1, 6)}, gerons=g), (kind, k))
            for k in keeps:                                          # Black Panther never (the lead)
                self.assertNotIn((8, 6), L.walk(rm, {k: True}, {(1, 6)}, gerons=g), (kind, k))

    def test_kit(self):
        # lane PB (2026-11-22): a Missile Geron needs a red soul owned; none is his from New in the randomizer, the
        # opening's Winged Skeleton is the playtest mode's (before()'s start)
        self.assertFalse(L.kit_of(set())["geron_missile"])
        self.assertTrue(L.kit_of({L.OPENING_SOUL})["geron_missile"])
        self.assertTrue(L.kit_of({("red soul", 40)})["geron_missile"])          # Giant Skeleton (byte 41)
        for s in L.NO_HIT_SOULS:                                                  # no hit: no missile, no Geron
            self.assertFalse(L.kit_of({s})["missile"] or L.kit_of({s})["geron_missile"])
        self.assertTrue(all(L.kit_of({s})["geron_missile"] for s in L.HIT_SOULS))  # a Geron: every other red soul
        # missile blocks (the lead, 2026-11-22: "Yes, logically"): only the souls that reach one from every side
        self.assertEqual({s for s in L.HIT_SOULS if L.kit_of({s})["missile"]}, set(L.MISSILE_SOULS))
        self.assertFalse(L.kit_of({("red soul", 0)})["missile"])                  # the Winged Skeleton: ahead only
        self.assertTrue(L.kit_of({("red soul", 31)})["missile"])                  # the Slime
        # the lead, 2026-11-23: five; Ghost, Needles and Cockatrice out; the power bombs never missiles
        self.assertEqual(len(L.MISSILE_SOULS), 5)
        for s in ((("red soul", 9),), (("red soul", 25),), (("red soul", 21),)) + tuple((p,) for p in L.POWER_BOMB_SOULS):
            self.assertFalse(L.kit_of(set(s))["missile"], s)
        for p in L.POWER_BOMB_SOULS:
            self.assertTrue(L.kit_of({p})["pbomb"] and L.kit_of({p})["bomb"])      # still his power bombs
        self.assertTrue(L.kit_of({("red soul", 46)})["geron_super"])             # Bomber Armor: a super soul
        self.assertTrue(L.kit_of({L.SHADOW_KNIGHT})["geron_super"])
        self.assertFalse(L.kit_of({("blue soul", 4), ("blue soul", 3)})["geron_super"])   # Buer, Black Panther
        self.assertEqual(len(L.super_souls()), 17)
        self.assertIn("geron_super", L.room_uses(grid(self.ROOM), False, False, True)[0])


class TestBossNeeds(unittest.TestCase):
    """Round 6's playtest batch (m8-soma-pickups.md 45; the lead, 2026-11-21): "Yes, charged swing only" (Mega-X asks
    for the charged swing, not a heavy weapon) and "Dive-kick should be logically required in the rando for BOX and
    XBOX" (their rooms passed, their spots taken, only with Kicker Skeleton and Malphas's double jump)."""

    def test_charged_swing_only(self):
        spots, gets = rows()
        before = L.story_before(spots, "Mega Core-X")
        self.assertEqual(L.NEEDS["Mega Core-X"], "charged")
        self.assertEqual(L.need_rows("charged", gets, before), [])                   # row 4's heavy weapon: no longer
        gets[0] = gets[0] + [L.CHARGED_SWING]
        self.assertEqual(L.need_rows("charged", gets, before), [(0, L.CHARGED_SWING)])
        self.assertEqual(L.CHARGED_SWING, ("special", 0))

    def test_kicker_wants_both(self):
        spots, gets = rows()
        before = L.story_before(spots, "Mega Core-X")                                 # rows 0, 1, 4, 7 (Malphas)
        self.assertEqual(L.NEEDS["Wave Core-X"], "kicker")
        self.assertEqual(L.need_rows("kicker", gets, before), [])                    # Malphas, no Kicker Skeleton
        self.assertEqual(L.need_rows("kicker", gets, before, start=[L.KICKER]), [(None, L.KICKER), (7, L.MALPHAS)])
        self.assertEqual(L.need_rows("kicker", gets, [0, 1, 4], start=[L.KICKER]), [])   # no Malphas
        self.assertTrue(L.kit_of({L.KICKER, L.MALPHAS})["kicker"])
        self.assertFalse(L.kit_of({L.KICKER})["kicker"])
        self.assertTrue(L.kit_of({L.CHARGED_SWING})["charged"])

    def test_bomber_armor_power_bombs(self):
        # the lead, 2026-11-21: Bomber Armor "another source of Power Bombs" (red soul 46, equipped byte 47): its blast
        # is Fusion's Power Bomb, which breaks Power Bomb and bomb blocks as Mandragora's does
        for soul in (("red soul", 46), ("red soul", 37)):
            kit = L.kit_of({soul})
            self.assertTrue(kit["pbomb"] and kit["bomb"], soul)
        self.assertFalse(L.kit_of({("red soul", 45)})["pbomb"])

    def test_boss_room_passed_and_its_spot_taken_only_with_its_need(self):
        W = station()
        W["boss"] = {(0, 1): "kicker"}                                       # B as B.O.X.'s room
        kit = {"bomb": True, "levels": frozenset({1})}
        cells, _ = L.world_reach(W, kit, (0, 0))
        self.assertIn((0, 1), cells)
        self.assertNotIn((0, 2), cells)                                      # not past it without the kick
        cells, _ = L.world_reach(W, dict(kit, kicker=True), (0, 0))
        self.assertIn((0, 2), cells)
        spots = [{"area": 0, "room": 0, "x": 4, "y": 2}, {"area": 0, "room": 1, "x": 4, "y": 5}]
        gets = [[("blue soul", 4)], [("weapon", 18)]]
        got, *_ = L.gather(W, spots, gets, [], (0, 0), [])
        self.assertEqual(got, {0})                                           # its room's spot: not without it
        got, *_ = L.gather(W, spots, gets, [L.KICKER, L.MALPHAS], (0, 0), [])
        self.assertEqual(got, {0, 1})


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
