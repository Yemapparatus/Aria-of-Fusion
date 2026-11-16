"""Unit tests for tools/samus_pickups.py, the Samus playtest mode's pickups (no ROMs needed: synthetic rows and bytes)."""
import json
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import samus_pickups as S  # noqa: E402


def row(room, x, y, sub, item, flag):
    return {"room": room, "x": x, "y": y, "subtype": sub, "item": item, "flag": flag}


class TestPlacement(unittest.TestCase):
    def test_rules(self):
        rows = [row("00-05", 10, 20, 8, 1, 1),        # Gravekeeper's canister -> Missiles (rule 1)
                row("00-05", 30, 20, 4, 25, 2),       # armour -> Energy Tank (rule 3)
                row("01-06", 40, 20, 3, 37, 3),       # the Chapel's weapon spot -> Wide Beam (rule 2)
                row("01-06", 50, 20, 3, 38, 4),       # a second one in that room -> a missile tank
                row("04-00", 60, 20, 2, 27, 5),       # 04-00's Ice Missiles are for its weapon, not its consumable
                row("04-00", 70, 20, 3, 23, 6),
                row("05-04", 80, 20, 1, 5, 7),        # money from the Floating Garden on -> Power Bomb Tank
                row("02-01", 90, 20, 1, 3, 8)]        # money before it -> Missile Tank
        got = [p["gets"] for p in S.placement(rows)]
        self.assertEqual(got, ["Missiles", "Energy Tank", "Wide Beam", "Missile Tank", "Missile Tank",
                               "Ice Missiles", "Power Bomb Tank", "Missile Tank"])

    def test_energy_tanks_capped(self):
        rows = [row("00-00", i, 0, 4, i, i + 1) for i in range(S.ENERGY_TANKS + 2)]
        got = [p["gets"] for p in S.placement(rows)]
        self.assertEqual(got.count("Energy Tank"), S.ENERGY_TANKS)
        self.assertEqual(got[-2:], ["Missile Tank", "Missile Tank"])

    def test_was(self):
        self.assertEqual(S.was(row("00-05", 0, 0, 8, 1, 1)), "Gravekeeper (back-dash)")
        self.assertEqual(S.was(row("00-02", 0, 0, 3, 16, 1)), "weapon 16")

    def test_upgrades_are_mars_ids(self):
        # MARS's Upgrade enum: the three tanks are 24-26 and every name the rules hand out is known
        self.assertEqual((S.UPGRADES["Missile Tank"], S.UPGRADES["Energy Tank"], S.UPGRADES["Power Bomb Tank"]),
                         (24, 25, 26))
        names = set(S.MAJORS_AT_CANISTERS.values()) | set(S.MAJORS_ELSEWHERE.values())
        self.assertEqual(len(names), 18)
        self.assertTrue(names <= set(S.UPGRADES))
        self.assertTrue(S.PALETTE1 <= names)


class TestResolve(unittest.TestCase):
    def setUp(self):
        self.rows = [row("00-00", 1, 2, 4, 1, 10), row("00-01", 3, 4, 3, 2, 11)]
        self.seed = {"pickups": [{"room": "00-00", "x": 1, "y": 2, "gets": "Energy Tank"},
                                 {"room": "00-01", "x": 3, "y": 4, "gets": "Missile Tank"}]}

    def test_one_to_one(self):
        pairs = S.resolve(self.seed, self.rows)
        self.assertEqual([(r["flag"], s["gets"]) for r, s in pairs], [(10, "Energy Tank"), (11, "Missile Tank")])

    def test_missing_row(self):
        self.seed["pickups"].pop()
        with self.assertRaises(S.PickupsError):
            S.resolve(self.seed, self.rows)

    def test_unknown_position(self):
        self.seed["pickups"][0]["x"] = 99
        with self.assertRaises(S.PickupsError):
            S.resolve(self.seed, self.rows)

    def test_twice(self):
        self.seed["pickups"][1] = dict(self.seed["pickups"][0])
        with self.assertRaises(S.PickupsError):
            S.resolve(self.seed, self.rows)

    def test_unknown_item(self):
        self.seed["pickups"][0]["gets"] = "Long Beam"
        with self.assertRaises(S.PickupsError):
            S.resolve(self.seed, self.rows)


class TestMarsAddresses(unittest.TestCase):
    def rom(self, pool):
        b = bytearray(0x00080000)
        o = S.MARS_TANK_ANIM - 0x08000000
        for i, w in enumerate(pool):
            struct.pack_into("<I", b, o + 4 * i, w)
        return bytes(b)

    def test_tank_tiles_found(self):
        pool = [0] * (S.MARS_TANK_ANIM_LEN // 4)
        pool[-4:] = [S.DMA3_SAD, 0x08104DCC, S.TANK_VRAM, 0x80000040]
        self.assertEqual(S.find_tank_tiles(self.rom(pool)), 0x08104DCC)

    def test_not_mars(self):
        with self.assertRaises(S.PickupsError):
            S.find_tank_tiles(self.rom([0] * (S.MARS_TANK_ANIM_LEN // 4)))


class TestSeedFile(unittest.TestCase):
    def test_committed_seed(self):
        # the committed seed is the approved table: 115 rows, 20 energy, 52 missile and 25 power bomb tanks, 18 upgrades
        with open(S.seed_path(), encoding="utf-8") as f:
            seed = json.load(f)
        gets = [p["gets"] for p in seed["pickups"]]
        self.assertEqual(len(gets), 115)
        self.assertEqual((gets.count("Energy Tank"), gets.count("Missile Tank"), gets.count("Power Bomb Tank")),
                         (20, 52, 25))
        ups = [g for g in gets if "Tank" not in g]
        self.assertEqual(len(ups), 18)
        self.assertEqual(len(set(ups)), 18)
        self.assertTrue(all(g in S.UPGRADES for g in gets))


if __name__ == "__main__":
    unittest.main()
