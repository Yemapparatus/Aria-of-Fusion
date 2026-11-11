"""Unit tests for tools/layout.py and layout.json. No ROMs needed."""
import copy
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import layout  # noqa: E402


class ManifestTest(unittest.TestCase):
    def setUp(self):
        self.L = layout.load()

    def test_lead_layout(self):
        L = self.L
        self.assertEqual(L.image_base, 0x08000000)
        self.assertEqual(L.image_size, 32 << 20)
        self.assertEqual(L.games["fusion"]["base"], 0x08000000)
        self.assertEqual(L.games["aria"]["base"], 0x08800000)
        self.assertEqual(L.aria_delta, 0x00800000)
        self.assertEqual(L.new_code_base, 0x09000000)
        self.assertEqual(L.boot_selector["address"], L.new_code_base)

    def test_regions_cover_image_without_gaps(self):
        rs = sorted(self.L.regions, key=lambda r: r["start"])
        self.assertEqual(rs[0]["start"], self.L.image_base)
        self.assertEqual(rs[-1]["end"], self.L.image_base + self.L.image_size)
        for a, b in zip(rs, rs[1:]):
            self.assertEqual(a["end"], b["start"], "gap or overlap between %s and %s" % (a["name"], b["name"]))

    def test_games_fill_their_regions(self):
        for k in ("fusion", "aria"):
            g = self.L.games[k]
            r = self.L.region_at(g["base"])
            self.assertEqual((r["start"], r["end"]), (g["base"], g["base"] + g["size"]))

    def test_no_absolute_paths(self):
        with open(layout.MANIFEST, encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn("/home/", text)


class TranslateTest(unittest.TestCase):
    def setUp(self):
        self.L = layout.load()

    def test_aria_moves_by_delta(self):
        self.assertEqual(self.L.to_combined("aria", 0x08002B54), 0x08802B54)
        self.assertEqual(self.L.to_combined("aria", 0x080000C0), 0x088000C0)
        self.assertEqual(self.L.to_combined("aria", 0x087FFFFF), 0x08FFFFFF)

    def test_fusion_stays(self):
        self.assertEqual(self.L.to_combined("fusion", 0x08064E38), 0x08064E38)
        self.assertEqual(self.L.to_combined("fusion", 0x087FF000), 0x087FF000)

    def test_ram_io_sram_pass_through(self):
        for a in (0x02000064, 0x03007F00, 0x04000130, 0x0E000000, 0x00000000):
            self.assertEqual(self.L.to_combined("aria", a), a)
            self.assertEqual(self.L.to_combined("fusion", a), a)

    def test_rejects_addresses_outside_a_vanilla_rom(self):
        with self.assertRaises(ValueError):
            self.L.to_combined("aria", 0x08800000)
        with self.assertRaises(ValueError):
            self.L.to_combined("fusion", 0x09000000)
        with self.assertRaises(ValueError):
            self.L.to_combined("zelda", 0x08000000)

    def test_round_trip(self):
        for game, a in (("aria", 0x08000000), ("aria", 0x086511E8), ("fusion", 0x080000C0), ("fusion", 0x087FFFFC)):
            self.assertEqual(self.L.from_combined(self.L.to_combined(game, a)), (game, a))

    def test_new_code_space_has_no_game(self):
        self.assertEqual(self.L.from_combined(0x09000000), (None, 0x09000000))
        self.assertEqual(self.L.from_combined(0x09FFFFFF), (None, 0x09FFFFFF))

    def test_offset(self):
        self.assertEqual(self.L.offset(0x08800000), 0x800000)
        self.assertEqual(self.L.offset(0x09000000), 0x1000000)
        with self.assertRaises(ValueError):
            self.L.offset(0x0A000000)


class ConsistencyTest(unittest.TestCase):
    def raw(self):
        with open(layout.MANIFEST, encoding="utf-8") as f:
            return json.load(f)

    def test_delta_must_match_aria_base(self):
        d = self.raw()
        d["ARIA_DELTA"] = "0x01000000"
        with self.assertRaises(ValueError):
            layout.Layout(d)

    def test_overlapping_regions_rejected(self):
        d = self.raw()
        d["regions"].append(copy.deepcopy(d["regions"][0]))
        with self.assertRaises(ValueError):
            layout.Layout(d)

    def test_fusion_must_not_move(self):
        d = self.raw()
        d["games"]["fusion"]["base"] = "0x08100000"
        with self.assertRaises(ValueError):
            layout.Layout(d)


if __name__ == "__main__":
    unittest.main()
