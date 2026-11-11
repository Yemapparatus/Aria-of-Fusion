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


if __name__ == "__main__":
    unittest.main()
