"""Unit tests for tools/soma_pickups.py, the Soma playtest mode's pickups (no ROMs needed: synthetic rows and colours).
docs/design/m8-soma-pickups.md 14 and 17 (Grave Keeper out of the canisters, owned from New) and 15 (the spots'
pictures); docs/design/m8-soma-mode.md 61 (Catoblepas and Cockatrice at the Ice Missiles' spot) and 62 (Mandragora
at the Wide Core-X)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import soma_pickups as S  # noqa: E402

GK = S.GRAVE_KEEPER


def red(n):
    return ("red soul", n)


class TestGraveKeeperOut(unittest.TestCase):
    def table(self):
        out = [{"gets": [("weapon", 3)]},                                   # not a canister: never touched
               {"gets": [GK, red(1), red(2), red(3)]},                       # the first canister
               {"gets": [red(4), red(5), red(6), red(7)]},
               {"gets": [red(8), red(9), red(10), red(11), red(12)]},        # five: it gives one up
               {"gets": [red(13), red(14), red(15), red(16)]},
               {"gets": [red(17), red(18), red(19), red(20)]}]               # the last canister
        return out, [1, 2, 3, 4, 5]

    def test_out(self):
        out, can = self.table()
        S.grave_keeper_out_of(out, can)
        self.assertEqual(out[0]["gets"], [("weapon", 3)])
        self.assertEqual(out[1]["gets"], [red(1), red(2), red(3), red(4)])  # the next soul in the order
        self.assertEqual(out[2]["gets"], [red(5), red(6), red(7), red(8)])
        self.assertEqual(out[3]["gets"], [red(9), red(10), red(11), red(12)])
        self.assertEqual(out[4]["gets"], [red(13), red(14), red(15), red(16)])  # past the five: unchanged
        self.assertEqual(out[5]["gets"], [red(17), red(18), red(19), red(20)])  # the last: no Grave Keeper
        souls = [g for r in out[1:] for g in r["gets"]]
        self.assertEqual(sorted(souls), sorted(red(n) for n in range(1, 21)))
        self.assertTrue(all(4 <= len(out[i]["gets"]) <= 5 for i in can))

    def test_five_in_the_last(self):
        out, can = self.table()
        out[3]["gets"].pop()                       # no five before the last: the last gives one up
        out[5]["gets"].append(red(21))
        S.grave_keeper_out_of(out, can)
        self.assertEqual(out[5]["gets"], [red(18), red(19), red(20), red(21)])
        self.assertTrue(all(len(out[i]["gets"]) == 4 for i in can))

    def test_already_last_or_absent(self):
        out, can = self.table()
        out[1]["gets"].remove(GK)
        out[1]["gets"].append(red(0))
        before = [list(r["gets"]) for r in out]
        S.grave_keeper_out_of(out, can)
        self.assertEqual([r["gets"] for r in out], before)

    def test_no_five_fails(self):
        out, can = self.table()
        out[3]["gets"].pop()
        with self.assertRaises(S.PickupsError):
            S.grave_keeper_out_of(out, can)


class TestIceSouls(unittest.TestCase):
    """The lead's decision of 2026-11-19: Catoblepas and Cockatrice join Undine at the Ice Missiles' spot."""

    def table(self):
        ice = S.MAJOR["ICE_MISSILES"][0]
        cato, cock = S.ICE_SOULS
        return [{"spot": ice, "gets": [("yellow soul", 0)]},
                {"gets": [("yellow soul", 13), red(19), cato, ("yellow soul", 15)]},   # Sector 2 room 25's canister
                {"gets": [("weapon", 7)]},
                {"gets": [cock, red(28), ("yellow soul", 14), ("blue soul", 10)]}]    # Sector 2 room 50's

    def test_moved(self):
        out = self.table()
        S.ice_souls_to_data_room(out)
        self.assertEqual(out[0]["gets"], [("yellow soul", 0)] + list(S.ICE_SOULS))   # Undine, Catoblepas, Cockatrice
        self.assertEqual(out[1]["gets"], [("yellow soul", 13), red(19), ("yellow soul", 15)])
        self.assertEqual(out[2]["gets"], [("weapon", 7)])                            # no other row moves
        self.assertEqual(out[3]["gets"], [red(28), ("yellow soul", 14), ("blue soul", 10)])

    def test_missing_fails(self):
        out = self.table()
        out[3]["gets"].remove(S.ICE_SOULS[1])
        with self.assertRaises(S.PickupsError):
            S.ice_souls_to_data_room(out)


class TestMandragora(unittest.TestCase):
    """The lead's decision of 2026-11-19: Mandragora at the Wide Core-X, Sector 5 data room 2 (never given) empty."""

    def table(self):
        return [{"spot": S.MAJOR["WIDE_BEAM"][0], "gets": [("weapon", 31)]},
                {"spot": S.NEVER_GIVEN, "gets": [S.MANDRAGORA]},
                {"gets": [red(3)]}]

    def test_moved(self):
        out = self.table()
        S.mandragora_to_wide_core(out)
        self.assertEqual(out[0]["gets"], [("weapon", 31), S.MANDRAGORA])
        self.assertEqual(out[1]["gets"], [])
        self.assertEqual(out[2]["gets"], [red(3)])

    def test_never_given_spot_must_stay_empty(self):
        out = self.table()
        out[1]["gets"].append(red(4))
        with self.assertRaises(S.PickupsError):
            S.mandragora_to_wide_core(out)


class TestStart(unittest.TestCase):
    """The seed's `start` as byte writes on Aria's player block (no ROM: the names are resolved by a stand-in)."""

    def writes(self, souls):
        real = S.resolve_start
        S.resolve_start = lambda seed, rom: souls
        try:
            return S.start_writes({}, rom=b"")
        finally:
            S.resolve_start = real

    def test_grave_keeper(self):
        self.assertEqual(self.writes([GK]), [(0x136, 0x01), (0x13A, 0x01)])

    def test_nibbles_and_switches(self):
        self.assertEqual(self.writes([("ability soul", 3), ("ability soul", 2), ("blue soul", 5)]),
                         [(0xFA, 0x10), (0x137, 0x11), (0x13A, 0x0C)])

    def test_opening_byte_refused(self):
        with self.assertRaises(S.PickupsError):
            self.writes([red(1)])

    def test_start_grave_keeper_and_kicker_skeleton(self):
        # the lead, 2026-11-20: "Start Soma with Kicker Skeleton for now" (m8-soma-pickups.md 38): both owned once and
        # switched on (ability souls 0 and 3: +0x136 low nibble, +0x137 high nibble, +0x13A bits 0 and 3)
        self.assertEqual(S.START, [GK, ("ability soul", 3)])
        self.assertEqual(self.writes(S.START), [(0x136, 0x01), (0x137, 0x10), (0x13A, 0x09)])


class TestTexts(unittest.TestCase):
    """Round 6's playtest batch (m8-soma-pickups.md 46): the lead's own texts in place of Aria's (no ROM: overrides)."""

    def test_hippogryph_aria_own(self):
        # the lead, 2026-11-21: Aria's own string reads "lid-jump": "Hippogryph: That's funny. In that case leave it"
        self.assertNotIn(0x257 + 4, S.OVERRIDES)
        self.assertEqual(sorted(S.OVERRIDES), [0x257 + 5])                    # Galamoth's alone

    def test_galamoth_kept(self):
        self.assertEqual(S.thing_desc(None, "ability soul", 5), "Resist the effects of\ncold and heat")


class TestKickerFromNew(unittest.TestCase):
    """The lead's decision of 2026-11-20: Kicker Skeleton out of its canister (Sector 4 room 15), owned from New."""

    def table(self):
        return [{"gets": [("weapon", 3)]},
                {"gets": [S.KICKER_SKELETON, ("blue soul", 12), red(29), ("yellow soul", 16)]},   # Sector 4 room 15's
                {"gets": [red(4), red(5), red(6), red(7)]}]

    def test_out(self):
        out = self.table()
        S.kicker_from_new(out)
        self.assertEqual(S.KICKER_SKELETON, ("ability soul", 3))
        self.assertEqual(out[1]["gets"], [("blue soul", 12), red(29), ("yellow soul", 16)])   # three, in their order
        self.assertEqual(out[0]["gets"], [("weapon", 3)])                                     # no other row moves
        self.assertEqual(out[2]["gets"], [red(4), red(5), red(6), red(7)])
        self.assertIn(S.KICKER_SKELETON, S.START)

    def test_absent_or_twice_fails(self):
        out = self.table()
        out[1]["gets"].remove(S.KICKER_SKELETON)
        with self.assertRaises(S.PickupsError):
            S.kicker_from_new(out)
        out = self.table()
        out[2]["gets"].append(S.KICKER_SKELETON)
        with self.assertRaises(S.PickupsError):
            S.kicker_from_new(out)


class TestKindWord(unittest.TestCase):
    def test_accessory(self):           # the lead, 2026-11-18: "The scarf was listed as armor when it's an accessory"
        self.assertEqual(S.kind_word("armor", 0x18), "Armor")
        self.assertEqual(S.kind_word("armor", 0x19), "Accessory")
        self.assertEqual(S.kind_word("armor", 30), "Accessory")      # the Scarf
        self.assertEqual(S.kind_word("weapon", 30), "Weapon")
        self.assertEqual(S.kind_word("blue soul", 4), "Blue soul")


class TestPictures(unittest.TestCase):
    def test_colour_lut(self):
        black, white, red_, blue = 0, 0x7FFF, 0x001F, 0x7C00
        lut, worst, mean = S.colour_lut([0, red_, 0x0018, blue, white] + [0] * 11,
                                        [0x1234, black, red_, white, blue] + [black] * 11, used=[1, 2, 3, 4])
        self.assertEqual(lut[:5], [0, 2, 2, 4, 3])
        self.assertAlmostEqual(worst, 7.0)
        self.assertAlmostEqual(mean, 7.0 / 4)

    def test_tiles_of_order(self):
        px = [[(1 if x < 8 else 2) if y < 8 else (3 if x < 8 else 4) for x in range(16)] for y in range(16)]
        b = S._tiles_of(px)
        self.assertEqual(len(b), 128)
        self.assertEqual([b[32 * t] for t in range(4)], [0x11, 0x22, 0x33, 0x44])   # TL, TR, BL, BR


if __name__ == "__main__":
    unittest.main()


class TestBoxPages(unittest.TestCase):
    """Round 4 (m8-soma-pickups.md 23): the box's pages as the unit lays them out, on synthetic glyph widths (every
    character's code maps to 8 px, so a 224 px line holds 28 characters)."""
    W = bytes([8] * 0x200)

    def names(self, **kinds):
        return {k: dict(enumerate(v)) for k, v in kinds.items()}

    def test_one_line(self):
        self.assertEqual(S.desc_lines(self.W, "Jump again in mid-jump."), ["Jump again in mid-jump."])

    def test_aria_breaks_kept_when_wider(self):
        # wider than a line: Aria's own break kept ("of" / "cold and heat"), not "... of cold and" / "heat"
        self.assertEqual(S.desc_lines(self.W, "Resist the effects of\ncold and heat"),
                         ["Resist the effects of", "cold and heat"])

    def test_wrapped_line_runs_on(self):
        # an Aria line wider than the box is wrapped and runs on into the next (no lone word)
        d = "Increases experience points when\nyou walk wearing this ring."
        self.assertEqual(S.desc_lines(self.W, d), ["Increases experience points", "when you walk wearing this",
                                                   "ring."])

    def test_canister_even_then_full(self):
        nm = self.names(**{"red soul": ["Ghost", "Witch", "Succubus", "Siren"]})
        things = [("red soul", i) for i in range(4)]
        self.assertEqual(S.box_pages(None, self.W, things, nm), [["Ghost, Witch", "Succubus, Siren"]])
        long_names = ["Giant Skeleton", "Quezlcoatl", "Gladiator", "Manticore", "Demon Lord"]
        nm = self.names(**{"red soul": long_names})
        pages = S.box_pages(None, self.W, [("red soul", i) for i in range(5)], nm)
        self.assertEqual(pages[0][1].rsplit(" +", 1)[1], "1")   # one name counted, never cut silently


class TestExtras(unittest.TestCase):
    """Round 6's third batch (the lead, 2026-11-21: "Add the Hard Mode and Boss Rush items and Chaos Ring to the 100%
    file and to the rando pool. The Chaos Ring should be very rare"; m8-soma-pickups.md 50). No ROM: synthetic rows and
    the committed seed's names."""
    HARD_RUSH = [("weapon", "Kaiser Knuckle"), ("weapon", "Death's Sickle"), ("armor", "Death's Robe"),
                 ("weapon", "Silver Gun"), ("armor", "Tear Of Blood"), ("weapon", "Excalibur"),
                 ("weapon", "Positron Rifle"), ("weapon", "Valmanway")]

    def test_global_thing(self):
        # cvaos sub_08044F24 / sub_08044F50: 1-32 items, 33-91 weapons, 92-136 armour; the Boss Rush table's ids
        self.assertEqual([S.global_thing(i) for i in (1, 32, 33, 69, 90, 91, 92, 136)],
                         [("item", 0), ("item", 31), ("weapon", 0), ("weapon", 36), ("weapon", 57), ("weapon", 58),
                          ("armor", 0), ("armor", 44)])
        for bad in (0, 137):
            with self.assertRaises(S.PickupsError):
                S.global_thing(bad)

    def table(self):
        out = [{"gets": [red(1), red(2), red(3), red(4)]}]                        # a canister: never touched
        out += [{"gets": [("item", 10 + k)]} for k in range(9)]                    # the surplus MP items' spots
        out += [{"gets": [("weapon", 3)]}]
        things = [(("weapon", 51 + k), "hard mode") for k in range(8)] + [(S.CHAOS_RING, "all souls")]
        return out, list(range(1, 10)), things

    def test_take_the_surplus_in_order(self):
        out, rows, things = self.table()
        S.extras_in(out, rows, things, chaos=False)
        self.assertEqual([r["gets"] for r in out[1:9]], [[("weapon", 51 + k)] for k in range(8)])
        self.assertEqual(out[9]["gets"], [("item", 18)])          # the Chaos Ring's spot keeps its item, not drawn
        self.assertEqual(out[0]["gets"], [red(1), red(2), red(3), red(4)])
        self.assertEqual(out[10]["gets"], [("weapon", 3)])

    def test_chaos_ring_last_when_drawn(self):
        out, rows, things = self.table()
        S.extras_in(out, rows, things, chaos=True)
        self.assertEqual(out[9]["gets"], [S.CHAOS_RING])
        self.assertEqual(S.CHAOS_RING, ("armor", 0x2C))            # the accessory byte 0x2C, Aria's armour 44

    def test_too_few_or_not_an_item_fails(self):
        out, rows, things = self.table()
        with self.assertRaises(S.PickupsError):
            S.extras_in(out, rows[:8], things, chaos=True)
        out, rows, things = self.table()
        with self.assertRaises(S.PickupsError):
            S.extras_in(out, [0] + rows, things, chaos=False)     # a canister's row is no surplus item

    def test_chaos_ring_very_rare(self):
        drawn = sum(S.chaos_drawn(n) for n in range(3200))
        self.assertEqual(S.CHAOS_RING_CHANCE, 1 / 32)
        self.assertTrue(3200 / 64 < drawn < 3200 / 16, drawn)       # about one seed in 32
        self.assertFalse(S.chaos_drawn(0))                         # the playtest seed's draw
        self.assertFalse(S.chaos_drawn(None))

    def test_playtest_seed(self):
        seed = S.load()
        names = [tuple(g) for r in seed["spots"] for g in r["gets"]]
        for th in self.HARD_RUSH:
            self.assertEqual(names.count(th), 1, th)
        self.assertNotIn(("armor", "Chaos Ring"), names)          # draw 0: not drawn
