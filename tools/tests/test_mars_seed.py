"""Unit tests for the seeded Fusion base: tools/mars_seed.py, tools/pydeps.py and the "like" rule of
tools/fusion_base.py. Synthetic data only: no ROM, no patcher and no download is needed."""
import json
import os
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import fusion_base  # noqa: E402
import layout  # noqa: E402
import mars_seed  # noqa: E402
import patchspec  # noqa: E402
import projconfig  # noqa: E402
import pydeps  # noqa: E402


def fake_patcher(d):
    """A folder shaped like the patcher clone, with a tiny location list of its own."""
    p = os.path.join(d, "patcher", "src", "mars_patcher", "mf", "data")
    os.makedirs(p)
    with open(os.path.join(p, "locations.json"), "w") as f:
        json.dump({"major_locations": [{"area": 0, "room": 1, "source": "ALPHA", "original": "ITEM_A"},
                                       {"area": 0, "room": 2, "source": "BETA", "original": "ITEM_B"}],
                   "minor_locations": [{"area": 1, "room": 3, "block_x": 4, "block_y": 5, "hidden": True,
                                        "original": "TANK"}]}, f)
    return {"MARS_PATCHER": os.path.join(d, "patcher")}


SEED = {"name": "t", "seed_hash": "ABCD1234", "placement": "vanilla", "required_metroid_count": 0,
        "omit_major_sources": ["BETA"], "mars": {"starting_items": {"energy": 99}}}


class SeedTest(unittest.TestCase):
    def write(self, d, seed):
        p = os.path.join(d, "seed.json")
        with open(p, "w") as f:
            json.dump(seed, f)
        return p

    def test_vanilla_placement_comes_from_the_patchers_own_list(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = fake_patcher(d)
            data = mars_seed.patch_data(mars_seed.load_seed(self.write(d, SEED)), cfg)
        self.assertEqual(data["seed_hash"], "ABCD1234")
        self.assertEqual(data["required_metroid_count"], 0)
        self.assertEqual(data["starting_items"], {"energy": 99})
        self.assertEqual(data["locations"]["major_locations"], [{"source": "ALPHA", "item": "ITEM_A", "jingle": "MAJOR"}])
        self.assertEqual(data["locations"]["minor_locations"],
                         [{"area": 1, "room": 3, "block_x": 4, "block_y": 5, "item": "TANK", "jingle": "MINOR"}])

    def test_bad_seed_files_are_refused(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = fake_patcher(d)
            for change, msg in (({"placement": "random"}, "not supported"), ({"surprise": 1}, "unknown keys"),
                                ({"mars": {"locations": {}}}, "may not set"),
                                ({"omit_major_sources": ["GAMMA"]}, "unknown locations")):
                seed = dict(SEED, **change)
                with self.assertRaisesRegex(mars_seed.SeedError, msg):
                    mars_seed.patch_data(mars_seed.load_seed(self.write(d, seed)), cfg)
            missing = {k: v for k, v in SEED.items() if k != "seed_hash"}
            with self.assertRaisesRegex(mars_seed.SeedError, "missing 'seed_hash'"):
                mars_seed.load_seed(self.write(d, missing))

    def test_missing_patcher_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(mars_seed.SeedError, "MARS_PATCHER"):
                mars_seed.patcher_dir({"MARS_PATCHER": os.path.join(d, "nowhere")})

    def test_build_refuses_to_write_outside_build(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(mars_seed.SeedError, "outside build/"):
                mars_seed.build(self.write(d, SEED), os.path.join(d, "out.gba"), fake_patcher(d))

    def test_the_demo_seed_is_well_formed(self):
        seed = mars_seed.load_seed(os.path.join(projconfig.ROOT, "seeds", "demo-open.json"))
        self.assertRegex(seed["seed_hash"], "^[0-9A-Z]{8}$")
        self.assertEqual(len(seed["omit_major_sources"]), 1)    # the patcher's schema takes 23 of its 24 sources


class PydepsTest(unittest.TestCase):
    def test_pins_are_complete_and_target_is_under_tools(self):
        p = pydeps.pins()
        self.assertTrue(os.path.realpath(pydeps.target(p)).startswith(
            os.path.realpath(os.path.join(projconfig.ROOT, ".tools")) + os.sep))
        names = [w["name"] for w in p["wheels"]]
        self.assertEqual(sorted(names), sorted(set(names)))
        for w in p["wheels"]:
            self.assertRegex(w["sha256"], "^[0-9a-f]{64}$")
            self.assertTrue(w["file"].endswith(".whl") and w["size"] > 0 and w["licence"] and w["version"])

    def test_unsafe_archive_members_are_refused(self):
        with tempfile.TemporaryDirectory() as d:
            bad = os.path.join(d, "bad.whl")
            with zipfile.ZipFile(bad, "w") as z:
                z.writestr("../escape.py", "x = 1\n")
            with self.assertRaises(SystemExit):
                pydeps._unpack(bad, os.path.join(d, "dest"))
            self.assertFalse(os.path.exists(os.path.join(d, "escape.py")))


class LikeTest(unittest.TestCase):
    def test_a_seeded_base_uses_its_parents_guards_and_symbols(self):
        L = layout.load()
        self.assertEqual(fusion_base.like("mars-demo", L), "mars")
        self.assertEqual(fusion_base.like("mars", L), "mars")
        self.assertEqual(fusion_base.like("vanilla", L), "vanilla")
        self.assertEqual(fusion_base.family("mars-demo", L), "mars")
        self.assertEqual(fusion_base.defines("mars-demo", L), fusion_base.defines("mars", L))
        self.assertNotIn("mars-demo", fusion_base.data_names(L))
        self.assertIn("mars-demo", fusion_base.names(L))

    def test_patch_files_may_not_name_a_derived_base(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "patches.json")
            with open(p, "w") as f:
                json.dump({"patches": [{"name": "x", "engine": "fusion", "at": "0x08000100", "kind": "word",
                                        "value": "0", "bases": ["mars-demo"],
                                        "guard": {"len": 4, "sha1": "0" * 40}}]}, f)
            unit = type("U", (), {"name": "u", "engine": "fusion"})()
            with self.assertRaisesRegex(patchspec.PatchError, "bases must be"):
                patchspec.load(p, unit)

# Synthetic lists shaped like the patcher's (names follow its pairing rule; doors and areas are made up).
LISTS = {"tops": {"HUB_TO_A": (0, 10, True), "HUB_TO_B": (0, 11, True), "HUB_TO_C": (0, 12, True),
                  "DECK_TOP": (0, 13, False)},
         "bottoms": {"A_TO_HUB": (1, 0, True), "B_TO_HUB": (2, 0, True), "C_TO_HUB": (3, 0, True),
                     "DECK_BOTTOM": (0, 14, False)},
         "left": [1, 2, 3, 4, 5, 6], "right": [7, 8, 9, 10, 11, 12], "left_vanilla": [3, 1, 5, 2, 6, 4]}
ENDS = {"a-md": (0, 20, 10), "a-a": (1, 30, 0), "b-md": (0, 21, 11), "b-b": (2, 31, 0),
        "t1-left": (1, 40, 1), "t3-right": (3, 41, 9)}


class BoundsDataTest(unittest.TestCase):
    def test_partner_rule(self):
        self.assertEqual(mars_seed.elevator_partner("MAIN_HUB_TO_SECTOR_1"), "SECTOR_1_TO_MAIN_HUB")
        self.assertEqual(mars_seed.elevator_partner("SECTOR_1_TO_RESTRICTED_LAB"), "RESTRICTED_LAB_TO_SECTOR_1")
        self.assertEqual(mars_seed.elevator_partner("OPERATIONS_DECK_TOP"), "OPERATIONS_DECK_BOTTOM")
        self.assertEqual(mars_seed.elevator_partner("HABITATION_DECK_BOTTOM"), "HABITATION_DECK_TOP")

    def test_crossed_elevators_keep_vanilla_and_the_rest_are_shuffled_among_themselves(self):
        for rng in range(20):
            d = mars_seed.bounds_patch_data({"links": "-", "elevators": "shuffle", "rng": rng}, LISTS, ENDS,
                                            {"a-md", "a-a"})
            tops, bots = d["elevator_connections"]["elevator_tops"], d["elevator_connections"]["elevator_bottoms"]
            self.assertEqual(tops["HUB_TO_A"], "A_TO_HUB")
            self.assertEqual(bots["A_TO_HUB"], "HUB_TO_A")
            self.assertEqual(len(tops), 4)
            self.assertEqual(len(bots), 4)
            for t, b in tops.items():       # the two directions agree
                self.assertEqual(bots[b], t)
            self.assertNotIn("sector_shortcuts", d)

    def test_vanilla_mode_writes_nothing(self):
        self.assertEqual(mars_seed.bounds_patch_data({"links": "-"}, LISTS, ENDS, {"a-md", "a-a"}), {})

    def test_half_a_boundary_is_refused(self):
        with self.assertRaisesRegex(mars_seed.SeedError, "rule 1"):
            mars_seed.bounds_patch_data({"links": "-", "elevators": "shuffle"}, LISTS, ENDS, {"a-md"})
        with self.assertRaisesRegex(mars_seed.SeedError, "rule 1"):
            mars_seed.bounds_patch_data({"links": "-", "shortcuts": "shuffle"}, LISTS, ENDS, {"t1-left"})

    def test_unknown_end_is_refused(self):
        with self.assertRaisesRegex(mars_seed.SeedError, "not in"):
            mars_seed.bounds_patch_data({"links": "-"}, LISTS, ENDS, {"nowhere"})

    def test_shortcuts_crossed_stay_and_free_ones_never_loop(self):
        for rng in range(30):
            d = mars_seed.bounds_patch_data({"links": "-", "shortcuts": "shuffle", "rng": rng}, LISTS, ENDS,
                                            {"t1-left", "t3-right"})
            left, right = d["sector_shortcuts"]["left_areas"], d["sector_shortcuts"]["right_areas"]
            self.assertEqual(left[0], 3)
            self.assertEqual(sorted(left), [1, 2, 3, 4, 5, 6])
            for i, b in enumerate(left):
                self.assertNotEqual(b, i + 1)
                self.assertEqual(right[b - 1], i + 1)

    def test_seed_may_not_also_write_marss_fields(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "s.json")
            with open(p, "w") as f:
                json.dump(dict(SEED, fusion_bounds={"links": "x"}, mars={"sector_shortcuts": {}}), f)
            with self.assertRaisesRegex(mars_seed.SeedError, "fusion_bounds"):
                mars_seed.load_seed(p)


def fake_rom(doors, table):
    """An 8 MiB image with door lists for areas 0-6 ({area: [(type, room, rect, dst)]}) and a moved table."""
    rom = bytearray(0x800000)
    base, tab = 0x100000, 0x200000
    for a in range(7):
        addr = base + a * 0x1000
        o = mars_seed.DOORS_PTRS - 0x08000000 + 4 * a
        rom[o:o + 4] = (0x08000000 + addr).to_bytes(4, "little")
        for i, (t, room, rect, dst) in enumerate(doors.get(a, [])):
            rom[addr + 12 * i: addr + 12 * i + 7] = bytes([t, room, *rect, dst])
    o = mars_seed.CONN_LITERAL - 0x08000000
    rom[o:o + 4] = (0x08000000 + tab).to_bytes(4, "little")
    for i, e in enumerate(table):
        rom[tab + 3 * i: tab + 3 * i + 3] = bytes(e)
    rom[tab + 3 * len(table)] = 0xFF
    return rom


R = (0, 1, 0, 1)
ROM_ENDS = {"top": (0, 5, 1), "bottom": (1, 7, 0)}


class CheckRomTest(unittest.TestCase):
    def test_good_crossing(self):
        rom = fake_rom({0: [(2, 5, R, 0), (1, 5, (4, 5, 4, 5), 0)], 1: [(1, 7, R, 1)]}, [(0, 1, 1), (1, 0, 0)])
        fails, lines = mars_seed.check_rom(rom, {"top", "bottom"}, {"top", "bottom"}, ROM_ENDS)
        self.assertEqual(fails, [])
        self.assertTrue(any("0x08200000" in l for l in lines))     # the table is read through the literal

    def test_door_that_lost_its_area_connection_is_caught(self):
        rom = fake_rom({0: [(2, 5, R, 0), (2, 5, (4, 5, 4, 5), 3)], 1: [(1, 7, R, 1)]}, [(1, 0, 0)])
        fails, _ = mars_seed.check_rom(rom, {"top"}, set(), ROM_ENDS)
        self.assertTrue(any("not AREA_CONNECTION" in f for f in fails))

    def test_wrong_room_missing_door_and_overlap_are_caught(self):
        rom = fake_rom({0: [(1, 5, R, 0), (1, 5, R, 0)], 1: [(1, 9, R, 1)]}, [(0, 0, 1), (0, 1, 1), (1, 0, 0)])
        fails, _ = mars_seed.check_rom(rom, {"top"}, {"bottom"}, dict(ROM_ENDS, gone=(1, 7, 5)))
        self.assertTrue(any("overlaps" in f for f in fails))
        self.assertTrue(any("arrival bottom" in f for f in fails))
        fails, _ = mars_seed.check_rom(rom, set(), {"gone"}, dict(ROM_ENDS, gone=(1, 7, 5)))
        self.assertTrue(any("no door 5" in f for f in fails))

    def test_one_way_partner_is_caught(self):
        rom = fake_rom({0: [(2, 5, R, 0), (1, 5, (4, 5, 4, 5), 0)], 1: [(1, 7, R, 1)]}, [(0, 1, 1), (1, 0, 0)])
        fails, _ = mars_seed.check_rom(rom, {"top"}, {"top"}, ROM_ENDS)
        self.assertTrue(any("still leads into" in f for f in fails))

    def test_elevator_data_is_compared(self):
        lists = {"tops": {"X_TO_Y": (0, 1, True)}, "bottoms": {"Y_TO_X": (1, 0, True)}}
        expect = {"elevator_connections": {"elevator_tops": {"X_TO_Y": "Y_TO_X"},
                                           "elevator_bottoms": {"Y_TO_X": "X_TO_Y"}}}
        rom = fake_rom({0: [(2, 5, R, 0), (1, 5, (4, 5, 4, 5), 9)], 1: [(1, 7, R, 1)]}, [(0, 1, 1), (1, 0, 0)])
        fails, _ = mars_seed.check_rom(rom, set(), set(), ROM_ENDS, expect, lists)
        self.assertEqual(len(fails), 1)
        self.assertIn("X_TO_Y", fails[0])


class ShippedSeedTest(unittest.TestCase):
    def test_elevator_shuffle_seed_is_well_formed(self):
        seed = mars_seed.load_seed(os.path.join(projconfig.ROOT, "seeds", "mars-elev-shuffle.json"))
        ex, ar = mars_seed.linked_fusion_ends(mars_seed._links_path(seed["fusion_bounds"]))
        self.assertEqual(ex, {"md-s1-elev-md", "md-s1-elev-s1", "md-s2-elev-md", "md-s2-elev-s2"})
        self.assertEqual(ar, ex)


if __name__ == "__main__":
    unittest.main()
