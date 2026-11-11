"""Fusion bases (tools/fusion_base.py) and their data in symbols.txt and patches.json. Synthetic data only: no ROM,
no MARS patch and no toolchain are needed (docs/design/m1-mars-base.md)."""
import hashlib
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import fusion_base  # noqa: E402
import layout  # noqa: E402
import patchspec  # noqa: E402
import units  # noqa: E402

L = layout.load()


class BaseTableTest(unittest.TestCase):
    def test_committed_table(self):
        self.assertEqual(fusion_base.default(L), "vanilla")
        self.assertIn("mars", fusion_base.names(L))
        self.assertEqual(fusion_base.family("mars", L), "mars")
        self.assertEqual(fusion_base.defines("mars", L), {"AOF_FUSION_MARS": 1})
        self.assertEqual(fusion_base.defines("vanilla", L), {})
        p = fusion_base.info("mars", L)["patch"]
        for k in ("file_sha1", "result_sha1"):
            self.assertEqual(len(p[k]), 40)
        with self.assertRaises(fusion_base.BaseError):
            fusion_base.info("mars-9", L)

    def test_missing_or_wrong_patch_is_refused_before_any_rom_is_read(self):
        cfg = {"MARS_BASE_PATCH": os.path.join(tempfile.gettempdir(), "aof-no-such-patch.bps")}
        with self.assertRaises(fusion_base.BaseError) as e:
            fusion_base.rom("mars", cfg, L)
        self.assertIn("MARS_BASE_PATCH", str(e.exception))
        fd, p = tempfile.mkstemp(suffix=".bps")
        with os.fdopen(fd, "wb") as f:
            f.write(b"BPS1 not the release patch")
        self.addCleanup(os.remove, p)
        with self.assertRaises(fusion_base.BaseError) as e:
            fusion_base.rom("mars", {"MARS_BASE_PATCH": p}, L)
        self.assertIn("SHA-1", str(e.exception))


class SymbolBaseTest(unittest.TestCase):
    def write(self, text):
        fd, p = tempfile.mkstemp(suffix=".txt")
        with os.fdopen(fd, "w") as f:
            f.write(text)
        self.addCleanup(os.remove, p)
        return p

    def test_lines_follow_the_base(self):
        p = self.write("a 0x08001000 thumb\n"
                       "old 0x08002000 thumb base=vanilla  # a routine one base reuses\n"
                       "old 0x08003000 thumb base=mars\n"
                       "only 0x08004000 thumb base=mars\n")
        v = units.parse_symbols(p, "fusion", L, "vanilla")
        m = units.parse_symbols(p, "fusion", L, "mars")
        self.assertEqual(sorted(v), ["a", "old"])
        self.assertEqual(sorted(m), ["a", "old", "only"])
        self.assertEqual((v["old"]["vanilla"], m["old"]["vanilla"]), (0x08002000, 0x08003000))
        self.assertEqual(sorted(units.parse_symbols(p, "fusion", L)), ["a", "old"])   # default base: vanilla

    def test_errors(self):
        for bad in ("x 0x08001000 thumb base=nope\n", "x 0x08001000 thumb base=\n",
                    "x 0x08001000 thumb\nx 0x08002000 thumb base=mars\n"):
            with self.assertRaises(units.UnitError):
                units.parse_symbols(self.write(bad), "fusion", L, "mars")


class PatchBaseTest(unittest.TestCase):
    class FakeUnit:
        name, engine = "u", "fusion"

    def write(self, obj):
        fd, p = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w") as f:
            json.dump(obj, f)
        self.addCleanup(os.remove, p)
        return p

    def test_load_bases_and_guards(self):
        g = {"len": 4, "sha1": "a" * 40}
        good = [{"name": "all", "at": "0x08000010", "kind": "word", "value": 1, "guard": g},
                {"name": "v", "at": "0x08000020", "kind": "word", "value": 1, "guard": g, "bases": ["vanilla"]},
                {"name": "m", "at": "0x08000030", "kind": "word", "value": 1, "bases": ["mars"],
                 "guards": {"mars": dict(g, sha1="b" * 40)}}]
        ps = {p["name"]: p for p in patchspec.load(self.write({"patches": good}), self.FakeUnit())}
        self.assertEqual([n for n in ps if patchspec.applies(ps[n], "vanilla")], ["all", "v"])
        self.assertEqual([n for n in ps if patchspec.applies(ps[n], "mars")], ["all", "m"])
        self.assertEqual(patchspec.guard_for(ps["m"], "mars")["sha1"], "b" * 40)
        self.assertEqual(patchspec.guard_for(ps["all"], "mars")["sha1"], "a" * 40)
        for bad in (dict(good[2], bases=["mars", "vanilla"]),        # no guard for vanilla
                    dict(good[0], bases=["nope"]), dict(good[0], bases=[]),
                    dict(good[0], guards={"nope": g})):
            with self.assertRaises(patchspec.PatchError):
                patchspec.load(self.write({"patches": [bad]}), self.FakeUnit())

    def test_apply_uses_the_base_guard_and_skips_other_bases(self):
        van = bytes(range(256)) * 4
        mars = bytearray(van)
        mars[0x30:0x34] = b"\x00\x11\x22\x33"
        mars = bytes(mars)
        img = bytearray(L.image_size)
        ctx = patchspec.Context(None, {}, None)
        h = lambda rom, at: {"len": 4, "sha1": hashlib.sha1(rom[at - 0x08000000:at - 0x08000000 + 4]).hexdigest()}  # noqa: E731,E501
        p_v = {"name": "v", "unit": "u", "what": "v", "engine": "fusion", "kind": "word", "at": 0x08000030,
               "value": 7, "guard": h(van, 0x08000030), "guards": {}, "bases": ["vanilla"]}
        p_m = dict(p_v, name="m", what="m", guard=None, guards={"mars": h(mars, 0x08000030)}, bases=["mars"])
        rep = patchspec.apply([p_v, p_m], {"fusion": mars}, L, img, lambda u: ctx, "mars")
        self.assertEqual([r["name"] for r in rep], ["m"])
        rep = patchspec.apply([p_v, p_m], {"fusion": van}, L, img, lambda u: ctx, "vanilla")
        self.assertEqual([r["name"] for r in rep], ["v"])
        # a site whose bytes differ under the base, guarded only by the vanilla bytes: the build must stop
        p_all = dict(p_v, name="all", what="all", bases=None)
        with self.assertRaises(patchspec.PatchError):
            patchspec.apply([p_all], {"fusion": mars}, L, img, lambda u: ctx, "mars")


if __name__ == "__main__":
    unittest.main()
