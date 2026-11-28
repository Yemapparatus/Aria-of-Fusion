"""Unit tests for the patcher's seed tables (tools/rando/patch; docs/design/m14-patcher.md). No ROMs needed."""
import ast
import builtins
import copy
import json
import os
import subprocess
import sys
import types
import unittest
from unittest import mock

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, TOOLS)
import layout  # noqa: E402
from rando import patch as P  # noqa: E402
from rando.patch import asmtables as AT  # noqa: E402
from rando.patch import dataasm as DA  # noqa: E402
from rando.patch import header as H  # noqa: E402

PATCH_DIR = os.path.join(TOOLS, "rando", "patch")
# What the patch path may import: the standard library modules a browser's Python has, this package, and the pure
# tools of tools/ it reuses (each of which is held to the same list, TOOLS_PURE's own imports included).
ALLOWED_IMPORTS = {"struct", "hashlib", "importlib", "json", "zlib", "base64", "binascii", "copy", "itertools",
                   "collections", "functools", "math", "re", "os", "sys", "argparse", "io", "contextlib", "builtins",
                   "random"}
TOOLS_PURE = {"bps", "reloc_aria", "layout", "projconfig", "verify_roms", "crossings",
              "aria_doors", "samus_pickups", "soma_pickups"}   # the last three: compose.py (lane D's generators, given
#                                                                the ROMs' bytes; they read a ROM by path only if not)


def small_layout():
    """layout.json's seed section moved into a 1 MiB image at 0x080F0000 (the writers see only what they are
    passed), so the tests stay small and follow the real tables."""
    with open(layout.MANIFEST, encoding="utf-8") as f:
        seed = json.load(f)["seed"]
    move = lambda v: "0x%08X" % (int(v, 16) - 0x097E0000 + 0x080F0000)  # noqa: E731
    for kind in ("ranges", "tables"):
        for t in seed[kind]:
            t["start"], t["end"] = move(t["start"]), move(t["end"])
    return {"image": {"base": "0x08000000", "size": "0x100000", "fill": "0xFF"},
            "regions": [{"name": "rest", "start": "0x08000000", "end": "0x080F0000"},
                        {"name": "seed", "start": "0x080F0000", "end": "0x08100000"}],
            "seed": seed, "ARIA_DELTA": "0x00800000"}


def seedspec(**kw):
    d = {"format": "aof-seedspec", "version": 1, "seed": 1, "seed_code": "AOF1-0YuLNtSprtVRSjUytlSKBQA",
         "data_version": "e23973ccdd3b7391", "swap_rule": 1}
    d.update(kw)
    return d


class SeedLayoutTest(unittest.TestCase):
    def setUp(self):
        self.L = layout.load()
        with open(layout.MANIFEST, encoding="utf-8") as f:
            self.raw = json.load(f)

    def test_region_and_tables(self):
        r = next(r for r in self.L.regions if r["name"] == "seed")
        self.assertEqual((r["start"], r["end"]), (0x097E0000, 0x097F0000))   # R2-ram.md
        self.assertEqual(self.L.seed_table("header"), (0x097E0000, 0x097E0100))
        d = self.L.seed_defines()
        self.assertEqual(d["AOF_SEED_HEADER"], 0x097E0000)
        self.assertEqual(d["AOF_SEED_HEADER_SIZE"], 0x100)
        self.assertEqual(d["AOF_SEED_REGION"], 0x097E0000)
        owners = {(rr["owner"], rr["start"], rr["end"]) for rr in self.L.seed["ranges"]}
        self.assertEqual(owners, {("P", 0x097E0000, 0x097E8000), ("D", 0x097E8000, 0x097EA000),
                                  ("GA", 0x097EA000, 0x097EC000), ("GF", 0x097EC000, 0x097EC100),
                                  ("CP", 0x097EC100, 0x097ED000)})       # lane CP's grant (R2-ram.md)

    def test_every_writer_table_is_in_layout(self):
        for m in P.writers():
            for t in m.OWNS:
                self.L.seed_table(t)

    def broken(self, fn):
        d = copy.deepcopy(self.raw)
        fn(d["seed"])
        with self.assertRaises(ValueError):
            layout.Layout(d)

    def test_table_outside_its_owner_range_rejected(self):
        self.broken(lambda s: s["tables"][0].update(owner="D"))

    def test_overlapping_tables_rejected(self):
        self.broken(lambda s: s["tables"].append({"name": "other", "start": "0x097E0080", "end": "0x097E0180",
                                                  "owner": "P"}))

    def test_table_outside_region_rejected(self):
        self.broken(lambda s: s["ranges"].append({"start": "0x097F0000", "end": "0x097F1000", "owner": "X"}))

    def test_duplicate_name_rejected(self):
        self.broken(lambda s: s["tables"].append({"name": "header", "start": "0x097E0200", "end": "0x097E0300",
                                                  "owner": "P"}))

    def test_colliding_define_rejected(self):
        d = copy.deepcopy(self.raw)
        d["seed"]["tables"].append({"name": "region", "start": "0x097E0200", "end": "0x097E0300", "owner": "P"})
        with self.assertRaises(ValueError):
            layout.Layout(d).seed_defines()

    def test_field_defines(self):
        d = P.defines(self.raw)
        self.assertEqual(d["AOF_SEED_HEADER_SWAP_RULE"], 0x097E0009)
        self.assertEqual(d["AOF_SEED_HEADER_PICKUPS"], 0x097E000A)
        self.assertEqual(d["AOF_SEED_HEADER_ONE_POOL"], 0x097E000B)
        self.assertEqual(d["AOF_SEED_PICKUPS_SAMUS"] | d["AOF_SEED_PICKUPS_SOMA"], 3)
        self.assertFalse(set(d) & set(self.L.seed_defines()))


class HeaderTest(unittest.TestCase):
    def test_no_seed(self):
        lay = small_layout()
        img = bytearray(b"\xFF" * 0x100000)
        spec = P.make_spec(None, {"swap_rule": 0, "samus_pickups": True})
        P.write_all(img, spec, lay)
        hdr = H.decode(img[0xF0000:0xF0100])
        self.assertEqual(hdr, {"version": 1, "spec_version": 0, "swap_rule": 0, "samus_pickups": True,
                               "soma_pickups": False, "one_pool": False, "data_version": "", "seed": 0,
                               "seed_code": ""})
        self.assertEqual(img[0xF0000:0xF0008], b"\x01AOFSEED")

    def test_seed(self):
        lay = small_layout()
        img = bytearray(b"\xFF" * 0x100000)
        P.write_all(img, P.make_spec(seedspec(seed=2 ** 63 - 1), {"one_pool": True, "soma_pickups": True}), lay)
        hdr = H.decode(img[0xF0000:0xF0100])
        self.assertEqual((hdr["spec_version"], hdr["seed"], hdr["seed_code"], hdr["data_version"], hdr["swap_rule"]),
                         (1, 2 ** 63 - 1, "AOF1-0YuLNtSprtVRSjUytlSKBQA", "e23973ccdd3b7391", 1))
        self.assertTrue(hdr["one_pool"] and hdr["soma_pickups"] and not hdr["samus_pickups"])

    def test_long_code_not_cut(self):
        img = bytearray(b"\xFF" * 0x100000)
        P.write_all(img, P.make_spec(seedspec(seed_code="AOF1-" + "x" * 600)), small_layout())
        self.assertIsNone(H.decode(img[0xF0000:0xF0100])["seed_code"])

    def test_swap_rule_from_the_seed(self):
        self.assertEqual(P.make_spec(seedspec(swap_rule=0))["image"]["swap_rule"], 0)
        self.assertEqual(P.make_spec(None)["image"]["swap_rule"], 1)

    def test_bad_specs(self):
        with self.assertRaises(P.PatchError):
            P.make_spec(seedspec(version=2))
        with self.assertRaises(P.PatchError):
            P.make_spec(seedspec(image={}))
        with self.assertRaises(P.PatchError):
            P.make_spec(None, {"unknown": 1})


class ConfinementTest(unittest.TestCase):
    """write_all refuses a writer that writes outside its own tables (the mutation: a writer that does)."""

    def run_with(self, write, owns=("soma_pickups",)):
        mod = types.ModuleType("rando.patch._t")
        mod.OWNS, mod.write = owns, write
        img = bytearray(b"\xFF" * 0x100000)
        with mock.patch.object(P, "writers", lambda: [mod]):
            return P.write_all(img, P.make_spec(None), small_layout()), img

    def test_own_table_is_fine(self):
        def w(image, spec, lay):
            P.put(image, lay, "soma_pickups", b"\x01\x02")
        rep, img = self.run_with(w)
        self.assertEqual(img[0xF3900:0xF3903], b"\x01\x02\xFF")
        self.assertEqual(rep, {"_t": ["soma_pickups"]})

    def test_other_table_in_region_refused(self):
        def w(image, spec, lay):
            image[P.offset(lay, 0x080F0010)] = 0
        with self.assertRaises(P.PatchError):
            self.run_with(w)

    def test_outside_region_refused(self):
        def w(image, spec, lay):
            image[0x1234] = 0
        with self.assertRaises(P.PatchError):
            self.run_with(w)

    def test_size_change_refused(self):
        def w(image, spec, lay):
            image.append(0)
        with self.assertRaises(P.PatchError):
            self.run_with(w)

    def test_put_bounds(self):
        with self.assertRaises(P.PatchError):
            P.put(bytearray(0x100000), small_layout(), "header", b"\0" * 0x101)


SAMPLE = """@ a generated table
    .section .rodata.t, "a", %progbits
    .global t_count
    .balign 4
t_count:
    .word 2
    .global t_rows
t_rows:        @ two rows
    .hword 0x1234, -1
    .byte 7
    .space 3, 0xAA
    .global t_end
    .balign 8
t_end: .byte 1, 2
"""


class DataAsmTest(unittest.TestCase):
    """dataasm takes exactly the generators' data subset (tools/spikes/patcher/dataasm_vs_gas.py compares it with GNU
    as on every generated file of 17 images)."""

    def test_sample(self):
        data, labels, globs = DA.assemble(SAMPLE)
        self.assertEqual(data, bytes.fromhex("02000000" "3412ffff" "07aaaaaa" "00000000" "0102"))
        self.assertEqual({g: labels[g] for g in globs}, {"t_count": 0, "t_rows": 4, "t_end": 16})

    def test_capacity_fixes_what_follows(self):
        # t_rows given 16 bytes: t_end lies at 4 + 16 = 20, aligned up to 8 (its .balign) = 24, whatever t_rows holds
        for rows in ("    .hword 0x1234, -1\n", "    .hword 1, 2, 3, 4, 5, 6\n"):
            text = SAMPLE.replace("    .hword 0x1234, -1\n", rows)
            data, labels, _ = DA.assemble(text, capacity={"t_rows": 16})
            self.assertEqual((labels["t_rows"], labels["t_end"]), (4, 24))
        with self.assertRaises(DA.AsmError):
            DA.assemble(SAMPLE, capacity={"t_rows": 4})

    def test_refuses_what_it_does_not_take(self):
        for bad in ("    mov r0, r1\n", "    .word some_symbol\n", "    .byte 256\n", "    .balign 32\n",
                    "x:\nx:\n", "    .global y\n", "    .ascii \"a\"\n"):
            with self.assertRaises(DA.AsmError, msg=bad):
                DA.assemble(bad)


class AsmTablesTest(unittest.TestCase):
    def test_written_and_linked_alike(self):
        lay = small_layout()
        img = bytearray(b"\xFF" * 0x100000)
        P.write_all(img, P.make_spec(None, sources={"soma_start": SAMPLE}), lay)
        start = P.table(lay, "soma_start")[0]
        o = P.offset(lay, start)
        self.assertEqual(img[o], AT.VERSION)
        self.assertEqual(int.from_bytes(img[o + 4:o + 8], "little"), 18)
        self.assertEqual(img[o + 0x10:o + 0x22], DA.assemble(SAMPLE)[0])
        self.assertEqual(img[o + 0x22], 0xFF)                      # the rest of the table keeps the fill byte
        syms = AT.symbols(lay, {"soma_start": SAMPLE})["soma_start"]
        self.assertEqual(syms, {"t_count": start + 0x10, "t_rows": start + 0x14, "t_end": start + 0x20})
        # a table with no source keeps the fill byte
        o2 = P.offset(lay, P.table(lay, "samus_pickups")[0])
        self.assertEqual(img[o2:o2 + 0x1000], b"\xFF" * 0x1000)

    def test_refusals(self):
        lay = small_layout()
        with self.assertRaises(P.PatchError):             # a source for a table no writer owns
            P.write_all(bytearray(0x100000), P.make_spec(None, sources={"nobody": SAMPLE}), lay)
        with self.assertRaises(P.PatchError):             # too big for its table
            AT.blob(lay, "soma_start", "    .space 0x800\n")
        with self.assertRaises(P.PatchError):             # one label in two tables
            AT.symbols(lay, {"soma_start": SAMPLE, "samus_pickups": SAMPLE})


class PureTest(unittest.TestCase):
    """The writers run in a browser: standard library only, no subprocess, no file of their own (m14-web.md 3)."""

    def imports(self, path, whole=True):
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read(), path)
        for node in (ast.walk(tree) if whole else tree.body):
            if isinstance(node, ast.Import):
                yield from (a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and not node.level:
                yield node.module.split(".")[0]

    def test_imports(self):
        for fn in sorted(os.listdir(PATCH_DIR)):
            if fn.endswith(".py"):
                for n in self.imports(os.path.join(PATCH_DIR, fn)):
                    self.assertIn(n, ALLOWED_IMPORTS | TOOLS_PURE | {"mars_patcher"}, "%s imports %s" % (fn, n))
        # (mars_patcher: MARS's own patcher, pure Python on the path mars.py takes: tools/spikes/patcher/mars_no_rpds.py)
        # the tools the patch path reuses: their module-level imports (crossings.check_world's world_links, which
        # imports subprocess, is a function-level import the patch path never reaches)
        for m in sorted(TOOLS_PURE):
            for n in self.imports(os.path.join(TOOLS, m + ".py"), whole=False):
                self.assertIn(n, ALLOWED_IMPORTS | TOOLS_PURE, "tools/%s.py imports %s" % (m, n))

    def test_runs_with_subprocess_and_files_blocked(self):
        def blocked(*a, **k):
            raise AssertionError("the patch path must not call this")
        with open(layout.MANIFEST, encoding="utf-8") as f:
            raw = json.load(f)
        img = bytearray(b"\xFF" * (32 << 20))
        P.writers()     # imported before the block (importing reads the modules' own files)
        with mock.patch.object(subprocess, "run", blocked), mock.patch.object(subprocess, "Popen", blocked), \
                mock.patch.object(os, "system", blocked), mock.patch.object(builtins, "open", blocked):
            P.write_all(img, P.make_spec(seedspec()), raw)
        self.assertEqual(H.decode(img[0x17E0000:0x17E0100])["seed"], 1)


def tiny_world():
    """A 256 KiB image with 64 KiB games, the real seed section moved to 0x08030000, two ROMs sharing a header, a relink
    list of two sites, and a bundle of one unit and one guarded patch: make_image()'s whole path on synthetic data."""
    import hashlib
    with open(layout.MANIFEST, encoding="utf-8") as f:
        raw = json.load(f)
    seed = raw["seed"]
    move = lambda v: "0x%08X" % (int(v, 16) - 0x097E0000 + 0x08030000)  # noqa: E731
    for kind in ("ranges", "tables"):
        for t in seed[kind]:
            t["start"], t["end"] = move(t["start"]), move(t["end"])
    hdr = bytes(range(256))[:0xC0]
    fusion, aria = bytearray(0x10000), bytearray(0x10000)
    for rom in (fusion, aria):
        rom[0:0xC0] = hdr
        rom[0xB2] = 0x96
    fusion[0x400:0x408] = b"FUSIONxx"
    aria[0x100:0x104] = (0x08001234).to_bytes(4, "little")
    aria[0x200:0x204] = (0x08004321).to_bytes(4, "little")
    relink = json.dumps({"gameConfig": {"codeStart": "0x080000C0", "codeEnd": "0x08008000", "dataEnd": "0x08010000"},
                         "pointerSites": "0x08000100 0x08000200"}).encode()
    L = {"image": {"base": "0x08000000", "size": "0x40000", "fill": "0xFF"},
         "games": {"fusion": {"vanilla_base": "0x08000000", "base": "0x08000000", "size": "0x10000",
                              "rom_size": 0x10000, "rom_sha1": hashlib.sha1(fusion).hexdigest()},
                   "aria": {"vanilla_base": "0x08000000", "base": "0x08010000", "size": "0x10000",
                            "rom_size": 0x10000, "rom_sha1": hashlib.sha1(aria).hexdigest()}},
         "ARIA_DELTA": "0x00010000",
         "aria_relink_data": {"file_sha256": hashlib.sha256(relink).hexdigest(), "pointer_sites": 2,
                              "code_start": "0x080000C0", "code_end": "0x08008000", "data_end": "0x08010000"},
         "regions": [{"name": "rest", "start": "0x08000000", "end": "0x08030000"},
                     {"name": "seed", "start": "0x08030000", "end": "0x08040000"}], "seed": seed}
    sources = {"soma_start": SAMPLE}
    parts = {"units": [{"name": "kernel", "base": 0x08020000, "data": b"OURCODE!"}], "art": None,
             "patches": [{"name": "p1", "engine": "fusion", "at": 0x08000400, "image_at": 0x08000400,
                          "guard": {"len": 8, "sha1": hashlib.sha1(b"FUSIONxx").hexdigest()}, "data": b"\x00\xbf"}],
             "entry": 0x08020000, "title": "AOF RANDO", "game_code": "AOFE"}
    meta = {"layout": L, "composition": {"image": {"swap_rule": 1}},
            "fusion_base": {"family": "vanilla", "rom_sha1": hashlib.sha1(fusion).hexdigest()},
            "seed_symbols": {s: "0x%08X" % a for t in AT.symbols(L, sources).values() for s, a in t.items()}}
    from rando.patch import bundle as BU
    return bytes(fusion), bytes(aria), relink, BU.dump(parts, meta), sources, L


class MakeImageTest(unittest.TestCase):
    """make_image() on synthetic data: the whole patch path with subprocess and every file read blocked (check (c)
    of the brief; tools/spikes/patcher/bundle_equal.py and the check patcher-equal run it on the real ROMs)."""

    def test_whole_path_blocked(self):
        from rando.patch import make as MK
        fusion, aria, relink, bundle, sources, L = tiny_world()

        def blocked(*a, **k):
            raise AssertionError("the patch path must not call this")
        P.writers()
        with mock.patch.object(subprocess, "run", blocked), mock.patch.object(subprocess, "Popen", blocked), \
                mock.patch.object(os, "system", blocked), mock.patch.object(builtins, "open", blocked):
            img = MK.make_image(fusion, aria, json.loads(json.dumps(bundle)), relink, None, sources,
                                seedspec=seedspec(swap_rule=0))
        self.assertEqual(img[0x20000:0x20008], b"OURCODE!")
        self.assertEqual(img[0x400:0x408], b"\x00\xbfSIONxx")
        self.assertEqual(int.from_bytes(img[0x10100:0x10104], "little"), 0x08011234)   # relocated by ARIA_DELTA
        self.assertEqual(img[0xA0:0xB0], b"AOF RANDO\0\0\0AOFE")
        self.assertEqual(img[0x30009], 0)                                              # the seed's swap rule
        o = P.offset(L, P.table(L, "soma_start")[0])
        self.assertEqual(img[o + 0x10:o + 0x22], DA.assemble(SAMPLE)[0])

    def test_refusals(self):
        from rando.patch import make as MK
        fusion, aria, relink, bundle, sources, L = tiny_world()
        with self.assertRaises(P.PatchError):                       # another ROM
            MK.make_image(fusion[:-1] + b"\1", aria, bundle, relink, None, sources)
        with self.assertRaises(P.PatchError):                       # a guard that does not hold
            bad = copy.deepcopy(bundle)
            bad["parts"]["patches"][0]["guard"]["sha1"] = "0" * 40
            MK.make_image(fusion, aria, bad, relink, None, sources)
        with self.assertRaises(P.PatchError):                       # labels not where the bundle linked them
            MK.make_image(fusion, aria, bundle, relink, None, {"soma_start": "    .byte 0\n" + SAMPLE})
        with self.assertRaises(P.PatchError):                       # another relink list
            MK.make_image(fusion, aria, bundle, relink + b" ", None, sources)


_SEED1 = []


def seed1():
    """Seed 1's SeedSpec with the default settings (generated once)."""
    if not _SEED1:
        from rando.gen import core, data
        _SEED1.append(json.loads(core.generate({}, 1, data.load_dir()).spec_json()))
    return _SEED1[0]


class SeedComposeTest(unittest.TestCase):
    """MARS's patch data and the station's document from a generated SeedSpec (seed 1, default settings): no ROM."""

    @classmethod
    def setUpClass(cls):
        cls.spec = seed1()

    def test_mars_patch_data(self):
        from rando.patch import mars
        d = mars.patch_data(self.spec)
        self.assertEqual(len(d["locations"]["major_locations"]), 23)
        self.assertEqual(len(d["locations"]["minor_locations"]), 103)
        self.assertRegex(d["seed_hash"], r"^[0-9A-Z]{8}$")
        self.assertEqual(d["required_metroid_count"], self.spec["goal"]["metroids"]["required"])
        self.assertEqual(d["starting_items"]["security_levels"], [0])
        # every station spot: Samus's (and the world's MARS) items by MARS's name, everything else NONE
        by_spot = {}
        for loc in self.spec["locations"]:
            r = loc["ref"]
            if r.get("engine") == "fusion":
                key = r["source"] if r["mars"] == "major" else (r["area"], r["room"], r["block_x"], r["block_y"])
                by_spot[key] = loc["item"].get("mars") or "NONE"
        got = {m["source"]: m["item"] for m in d["locations"]["major_locations"]}
        got.update({(m["area"], m["room"], m["block_x"], m["block_y"]): m["item"]
                    for m in d["locations"]["minor_locations"]})
        self.assertEqual(got, by_spot)
        # lane PC (m15-playtest-seed.md 1): every minor spot holding a MARS item names that item's own picture; a
        # spot the station's table draws (NONE) names none
        for m in d["locations"]["minor_locations"]:
            self.assertEqual(m.get("item_sprite"), None if m["item"] == "NONE" else m["item"], m)

    def test_mars_refuses_a_short_seed(self):
        from rando.patch import mars
        bad = dict(self.spec, locations=[x for x in self.spec["locations"] if x["ref"].get("mars") != "major"][:-1])
        with self.assertRaises(P.PatchError):
            mars.patch_data(bad)

    def test_station_doc(self):
        from rando.patch import compose
        un = []
        doc = compose.station_doc(self.spec, un)
        soma_at_station = [x for x in self.spec["locations"] if x["ref"].get("engine") == "fusion"
                           and not x["item"].get("mars")]
        self.assertEqual(len(doc["spots"]) + len(un), len(soma_at_station))
        self.assertEqual(doc["start"], [["ability soul", "Grave Keeper"]])
        for u in un:   # what the station's table cannot hold: a security room's spot, or MARS's ARCData2
            self.assertIn("no row", u["why"])


class EveryLocationHeldTest(unittest.TestCase):
    """A seed never loses an item (the coordinating session, 2026-11-22): seeds 1-40 with the default settings put
    nothing where the image cannot hold it (compose.unheld, the patcher's own refusal rule), and the generator's
    placement rule (gen/data/patcher.json) is the patcher's list."""

    def test_rule_lists_agree(self):
        from rando.patch import compose
        root = os.path.join(TOOLS, "rando", "gen", "data")
        with open(os.path.join(root, "patcher.json"), encoding="utf-8") as f:
            rule = json.load(f)
        with open(os.path.join(root, "pool.json"), encoding="utf-8") as f:
            filler = json.load(f)["filler"]
        self.assertEqual(set(rule["unheld"]), set(compose.UNHELD))
        # lane D2, 2026-11-26: the candles hold every thing (the castle's table rows); the patcher refuses none there
        self.assertEqual(rule["aria_only"], {})
        self.assertFalse(hasattr(compose, "ARIA_ONLY"))
        self.assertEqual(tuple(rule["special_not_at"]), compose.SPECIAL_NOT_AT)
        self.assertEqual({k: filler[k] for k in compose.FILLER}, compose.FILLER)

    def test_seeds_1_to_40(self):
        from rando.gen import core, data
        from rando.patch import compose
        d = data.load_dir()
        bad = {}
        for seed in range(1, 41):
            spec = json.loads(core.generate({}, seed, d).spec_json())
            u = compose.unheld(spec)
            if u:
                bad[seed] = u[:2]
            for loc in spec["locations"]:
                if loc["id"] in compose.UNHELD:
                    self.assertTrue(compose.is_filler(loc["item"]), (seed, loc))
        self.assertEqual(bad, {})

    def test_refused(self):
        """The mutation's partner: a seed with a thing where the image cannot hold it is refused before anything is
        made. Since lane D2 (2026-11-26) a candle holds anything, so the case is a thing of a kind no station spot
        holds (money) at the station's first minor spot."""
        from rando.patch import compose
        spec = seed1()
        bad = copy.deepcopy(spec)
        loc = next(loc for loc in bad["locations"] if loc["ref"].get("mars") == "minor")
        loc["item"] = {"hero": "soma", "kind": "money", "name": "$1000", "id": "aria.100"}
        self.assertEqual([u["location"] for u in compose.unheld(bad)], [loc["id"]])
        with self.assertRaisesRegex(P.PatchError, "never lose an item"):
            compose.sources(bad, {}, {}, b"", b"")

    def test_hand_back_is_the_filler(self):
        """compose.HAND_BACK, what a candle holding one of the table's things holds for Aria, is the filler's code."""
        from rando.patch import compose
        ids = {loc["item"]["id"] for loc in seed1()["locations"] if compose.is_filler(loc["item"])}
        self.assertEqual(ids, {"aria.%x" % compose.HAND_BACK})


class CandlesTest(unittest.TestCase):
    """Fuse's three candles hold any thing (lane D2, 2026-11-26; the lead's one pool). Seed 1 is changed by hand so
    that the Dance Hall's candle holds one of Samus's abilities, the Eastern Reservoir's a keycard and the Arena's the
    charged swing (each swapped with the place that held it): the seed composes, nothing is refused; the castle's
    table names each by the candle's flag (160-162); each candle entity is made a room pickup with that flag holding
    the filler. Seed 1 as generated: an Aria thing at a candle is the entity's subtype and index. Needs the ROMs and the
    MARS base (skipped without them). Breakage: without the candles' rows (castle_doc "made" left out) the seed is
    refused (the table has no row for the flag)."""

    def setUp(self):
        try:
            import crossings
            import fusion_base
            import verify_roms
            self.aria = verify_roms.verified_rom("aria")
            self.fb = fusion_base.rom("mars")
            self.crossings = crossings.load()
        except Exception as e:      # no ROMs, no MARS base patch here
            self.skipTest("needs the ROMs and the MARS base: %s" % e)

    @staticmethod
    def table(text):
        lines = text.splitlines()
        i = next(k for k, l in enumerate(lines) if l.startswith("sm_pk_table:"))
        out = []
        for l in lines[i + 1:i + 17]:
            out += [int(v) for v in l.split(".byte", 1)[1].split(",")]
        return out

    def spec(self):
        from rando.patch import compose
        spec = copy.deepcopy(seed1())
        by_id = {loc["id"]: loc for loc in spec["locations"]}
        picks = (("aria.loc.item_73", lambda it: it["hero"] == "samus" and it["kind"] == "ability"),
                 ("aria.loc.item_74", lambda it: it["kind"] == "keycard"),
                 ("aria.loc.item_75", lambda it: it["kind"] == "special"))
        for lid, want in picks:
            if want(by_id[lid]["item"]):     # the seed put one there already (lane I2: seed 1's swing at item_75)
                continue
            src = next(loc for loc in spec["locations"] if loc["id"] not in compose.CANDLE_FLAGS and want(loc["item"]))
            by_id[lid]["item"], src["item"] = src["item"], by_id[lid]["item"]
        return spec, by_id

    def test_any_thing_at_a_candle(self):
        import samus_pickups
        from rando.patch import compose
        spec, by_id = self.spec()
        self.assertEqual(compose.unheld(spec), [])
        texts, report, _, writes = compose.sources(spec, layout.load().raw, self.crossings, self.fb, self.aria)
        self.assertEqual(report["unsupported"], [])
        table = self.table(texts["samus_pickups"])
        w = dict(writes)
        for lid, flag in compose.CANDLE_FLAGS.items():
            it = by_id[lid]["item"]
            name = "Infant Metroid" if it["kind"] == "metroid" else it["name"]
            self.assertEqual(table[flag], samus_pickups.upgrades(True)[name], lid)
            ent = int(by_id[lid]["ref"]["entity"], 16)
            self.assertEqual((w[ent + 5], w[ent + 8], w[ent + 6], w[ent + 10]),
                             (b"\x04", flag.to_bytes(2, "little"), bytes([compose.HAND_BACK >> 8]),
                              (compose.HAND_BACK & 0xFF).to_bytes(2, "little")), lid)

    def test_aria_things_at_the_candles(self):
        from rando.patch import compose
        spec = seed1()
        texts, report, _, writes = compose.sources(spec, layout.load().raw, self.crossings, self.fb, self.aria)
        table, w = self.table(texts["samus_pickups"]), dict(writes)
        for loc in spec["locations"]:
            if loc["id"] not in compose.CANDLE_FLAGS:
                continue
            flag, ent, it = compose.CANDLE_FLAGS[loc["id"]], int(loc["ref"]["entity"], 16), loc["item"]
            if it["hero"] == "samus" or it.get("mars") or it["kind"] == "special":
                self.assertTrue(table[flag], loc["id"])
                continue
            code = int(it["id"][5:], 16)
            self.assertEqual(table[flag], 0, loc["id"])
            self.assertEqual((w[ent + 5], w[ent + 8], w[ent + 6], w[ent + 10]),
                             (b"\x04", flag.to_bytes(2, "little"), bytes([code >> 8]),
                              (code & 0xFF).to_bytes(2, "little")), loc["id"])

    def test_rows_needed(self):
        """The breakage: castle_doc without the candles' rows; the table cannot name a candle's flag."""
        from rando.patch import compose
        spec, _ = self.spec()
        real = compose.castle_doc

        def without(*a):
            doc = real(*a)
            doc.pop("made")
            return doc
        with mock.patch.object(compose, "castle_doc", without), self.assertRaises(P.PatchError):
            compose.sources(spec, layout.load().raw, self.crossings, self.fb, self.aria)

    def test_made_rows_refused(self):
        """rom_pickups refuses a made row that is a pickup already, or no entity at all."""
        import samus_pickups
        from rando.patch import compose
        A = compose._aria(self.aria)
        rows = samus_pickups.rom_pickups(A)
        ents = {loc["id"]: int(loc["ref"]["entity"], 16) for loc in seed1()["locations"] if "entity" in loc["ref"]}
        pickup = next(e for e in ents.values() if A.b[e - 0x08000000 + 5] == 4)
        for made in ({pickup: 160}, {0x08000000: 160}):
            with self.assertRaises(samus_pickups.PickupsError):
                samus_pickups.rom_pickups(A, made)
        more = samus_pickups.rom_pickups(A, {ents["aria.loc.item_75"]: 162})
        self.assertEqual(len(more), len(rows) + 1)
        self.assertEqual([r for r in more if r.get("made")], [{"room": "08-06", "x": 984, "y": 119, "subtype": None,
                                                               "flag": 162, "item": None, "made": True}])


class CastleSwingTest(unittest.TestCase):
    """The Charged Swing at a castle room pickup (the integration, R2 batch 2, on the coordinating session's word):
    lane D's castle table row (tools/samus_pickups.py SPECIALS) and lane P's composition of it (compose.py, c227dea).
    None of seeds 1-40 puts the swing there, so seed 1 is changed by hand: the swing and a castle room pickup's thing
    of Soma's swap places. The seed composes, nothing is refused, and the castle's table holds "gets": "Charged
    Swing". Needs the ROMs and the MARS base (skipped without them); with SPECIALS emptied it fails (the seed is
    refused: "unknown item 'Charged Swing'")."""

    def test_swing_at_a_castle_pickup(self):
        try:
            import crossings
            import fusion_base
            import verify_roms
            aria = verify_roms.verified_rom("aria")
            fb = fusion_base.rom("mars")
        except Exception as e:      # no ROMs, no MARS base patch here
            self.skipTest("needs the ROMs and the MARS base: %s" % e)
        from rando.patch import compose
        spec = copy.deepcopy(seed1())
        A = compose._aria(aria)

        def room_pickup(loc):
            r = loc["ref"]
            return (r.get("engine") == "aria" and "entity" in r and loc["id"] not in compose.UNHELD
                    and A.b[int(r["entity"], 16) - 0x08000000 + 5] == 4)

        swing = [loc for loc in spec["locations"] if loc["item"]["kind"] == "special"]
        self.assertEqual(len(swing), 1)
        cand = next(loc for loc in spec["locations"] if room_pickup(loc) and loc["item"]["hero"] == "soma"
                    and loc["item"]["kind"] in ("item", "weapon", "armor"))
        swing[0]["item"], cand["item"] = cand["item"], swing[0]["item"]
        self.assertEqual(compose.unheld(spec), [])
        un = []
        doc = compose.castle_doc(spec, aria, un)
        self.assertEqual(un, [])
        self.assertEqual([r["gets"] for r in doc["pickups"]].count("Charged Swing"), 1)
        texts, report, _, writes = compose.sources(spec, layout.load().raw, crossings.load(), fb, aria)
        self.assertEqual(report["unsupported"], [])
        self.assertIn("samus_pickups", texts)
        ent = int(cand["ref"]["entity"], 16)
        self.assertFalse([w for w in writes if ent <= w[0] < ent + 12])   # no entity write: the table gives it


class VampireTableTest(unittest.TestCase):
    """The vampire Metroid (lane V, 2026-11-27; docs/design/m14-vampire-metroid.md) in seed 1's tables: the castle's
    table gives 09-00's canister (flag 10, Fuse's TopFloor - Boss Black Panther) MARS id 30, which is drawn with the
    infant Metroid's picture in the lead's "pale, red eyes" (its exact colours for row 13, its row-2 map): no green;
    the station's goal table counts 6 (5 scattered and it) and MARS's own byte stays within MARS's 0-20. Needs the ROMs
    and the MARS base (skipped without them). Breakage SAMUS_PICKUPS_MUTATE=vampire-green (the infant Metroid's own
    colours) fails it."""

    FLAG = 10

    @staticmethod
    def luts(text):
        lines = text.splitlines()
        i = next(k for k, l in enumerate(lines) if l.startswith("sm_pk_luts:"))
        rows = next(k for k, l in enumerate(lines) if l.startswith("sm_pk_rows:"))
        return ([[int(v) for v in l.split(".byte", 1)[1].split(",")] for l in lines[i + 1:i + 33]],
                [int(v) for v in lines[rows + 1].split(".byte", 1)[1].split(",")])

    def test_vampire_row_and_colours(self):
        try:
            import crossings
            import fusion_base
            import verify_roms
            aria = verify_roms.verified_rom("aria")
            fb = fusion_base.rom("mars")
        except Exception as e:      # no ROMs, no MARS base patch here
            self.skipTest("needs the ROMs and the MARS base: %s" % e)
        import samus_pickups as SPK
        from rando.patch import compose, goal_fusion, mars
        spec = seed1()
        texts, report, _, _ = compose.sources(spec, layout.load().raw, crossings.load(), fb, aria)
        self.assertEqual(report["unsupported"], [])
        table = CandlesTest.table(texts["samus_pickups"])
        self.assertEqual(table[self.FLAG], 30)
        self.assertEqual(SPK.upgrades(True)["Vampire Metroid"], 30)
        self.assertEqual(table.count(30), 1)
        luts, rows = self.luts(texts["samus_pickups"])
        pal = {r: SPK._pal(fb, a) for r, a in SPK.HER_ROWS}

        def colours(u):
            return {i: SPK._rgb(pal[rows[u]][luts[u][i]]) for i in range(1, 16)}
        metroid, vampire = colours(28), colours(30)
        tiles = SPK.find_tank_tiles(fb)
        pic = fb[tiles - 0x08000000 + 512 * 30:tiles - 0x08000000 + 512 * 31]       # the picture's own indices
        used = sorted(({b & 15 for b in pic} | {b >> 4 for b in pic}) - {0})
        # the lead's "pale, red eyes" (2026-11-27): its exact colours, for its own row in 09-00 (sm_pk_vampire_pal),
        # and the row-2 map it falls back on (sm_pk_luts row 30): white shell, pale inner ring, dark inside, red eyes
        lines = texts["samus_pickups"].splitlines()
        k = next(i for i, l in enumerate(lines) if l.startswith("sm_pk_vampire_pal:"))
        exact = [int(v, 16) for v in lines[k + 1].split(".hword", 1)[1].split(",")]
        self.assertEqual(exact, SPK.vampire_palette(SPK._pal(fb, SPK.ALT_TANK_PAL)))
        exact = {i: SPK._rgb(c) for i, c in enumerate(exact)}
        self.assertLess(k, next(i for i, l in enumerate(lines) if l.startswith("sm_pk_pal1_rooms:")))   # fixed place
        for got in (vampire, exact):
            shell, ring, inside, eyes, fangs = (got[i] for i in (9, 8, 7, 15, 13))
            greenish = [i for i in used if got[i][1] > got[i][0] + 6 and got[i][1] > got[i][2] + 6]
            self.assertEqual(greenish, [], got)                                     # no green left
            self.assertEqual(shell, (31, 31, 31))                                   # white
            self.assertTrue(min(ring) >= 18 and max(ring) - min(ring) <= 4, ring)   # pale grey-white
            self.assertTrue(max(inside) <= 14 and inside[1] <= 4, inside)           # dark, no green
            self.assertTrue(eyes[0] >= 28 and eyes[1] <= 12 and eyes[2] <= 12, eyes)  # red
            self.assertEqual(fangs, (31, 31, 31))                                   # white
        self.assertEqual(exact[15], (31, 4, 4))
        self.assertTrue(metroid[9][1] > 25 and metroid[9][0] < 10, metroid[9])       # the ordinary one: green
        self.assertEqual({i: metroid[i] for i in (2, 3, 4, 5, 6)}, {i: vampire[i] for i in (2, 3, 4, 5, 6)})
        got = goal_fusion.decode(goal_fusion.encode(spec, 256))
        self.assertEqual((got["count"], got["required"], got["graham"]), (6, 6, True))
        big = copy.deepcopy(spec)
        big["goal"]["metroids"] = {"count": 21, "required": 21, "vampire": "aria.loc.item_66"}
        self.assertEqual(goal_fusion.decode(goal_fusion.encode(big, 256))["required"], 21)
        self.assertEqual(mars.patch_data(big)["required_metroid_count"], 20)
        self.assertEqual(mars.patch_data(spec)["required_metroid_count"], 6)


class CompassTableTest(unittest.TestCase):
    """The compass's writer (lane CP, docs/design/m15-compass.md) on a stand-in image reader: each counted location by
    its area and flag, the setting's bit, the refusals. The image readings themselves are the compass check's
    (tools/emu_checks/compass.py, which works the lists out from the vanilla ROM and compares the HUD)."""

    class Img:
        """Entities 0x08500000 + 12 i with flag 10 + i (a room pickup), and 0x08600000 (not one); MARS's minor j at
        (area 4, room j, block j, j)."""
        def aria(self, v, n=4):
            if v >= 0x08600000:
                return 1 if n == 1 else 0
            i = (v - 0x08500000) // 12
            return {5: 4, 8: 10 + i}[(v - 0x08500000) % 12]

    # entities 0-5 in rooms (i // 2, 0); 6 in 7-10 (the Reservoir), 7 in 7-16 (behind 7-13: the Cemetery). Doors: 0-0 to
    # 1-0, 2-0 and 7-10; 7-10 to 7-13; 7-13 to 7-16.
    ROOMS = {0x08500000 + 12 * i: (i // 2, 0) for i in range(6)}
    ROOMS.update({0x08500000 + 12 * 6: (7, 10), 0x08500000 + 12 * 7: (7, 16), 0x08600000: (0, 0)})
    DOORS = {(0, 0): {(1, 0), (2, 0), (7, 10)}, (1, 0): {(0, 0)}, (2, 0): {(0, 0)}, (7, 10): {(0, 0), (7, 13)},
             (7, 13): {(7, 10), (7, 16)}, (7, 16): {(7, 13)}}

    def lists(self, spec):
        from rando.patch import compass as CW
        with mock.patch.object(CW, "castle_rooms", lambda img: (self.ROOMS, self.DOORS)), \
                mock.patch.object(CW, "mars_minors", lambda img: {(4, j, j, j): j for j in range(103)}):
            return CW, CW.encode(spec, self.Img, 0x200)

    def spec(self, ids, on=True):
        locs = [{"id": "aria.loc.%d" % i, "world": "aria", "ref": {"entity": "0x%08X" % (0x08500000 + 12 * i)}}
                for i in range(8)]
        locs += [{"id": "fusion.loc.m%d" % j, "world": "fusion",
                  "ref": {"mars": "minor", "area": 4, "room": j, "block_x": j, "block_y": j}} for j in range(5)]
        locs += [{"id": "fusion.loc.arachnus", "world": "fusion", "ref": {"mars": "major", "source": "ARACHNUS"}},
                 {"id": "aria.drop.0x01", "world": "aria", "ref": {"enemy": "0x01"}},
                 {"id": "aria.loc.wall", "world": "aria", "ref": {"entity": "0x08600000"}}]
        return seedspec(locations=locs, compass={"on": on, "locations": ids})

    def test_by_area(self):
        CW, b = self.lists(self.spec(["aria.loc.0", "aria.loc.5", "aria.loc.4", "fusion.loc.m3",
                                      "fusion.loc.arachnus", "fusion.loc.m1"]))
        t = CW.decode(b)
        split = {"area": 12, "sector": 7, "rooms": [13, 16]}
        self.assertEqual(t, {"on": True, "castle": {0: [10], 2: [15, 14]}, "station": {4: [3, 1], 0: [0x81]},
                             "split": split})
        self.assertEqual(b[2:4], bytes([16, 8]))
        _, b = self.lists(self.spec(["aria.loc.0"], on=False))
        self.assertEqual(CW.decode(b), {"on": False, "castle": {0: [10]}, "station": {}, "split": split})

    def test_cemetery(self):
        """The lead (2026-11-22): "Split the Cemetery": a pickup behind 7-13 counts in area 12, one elsewhere in sector
        7 in the sector's."""
        CW, b = self.lists(self.spec(["aria.loc.6", "aria.loc.7"]))
        self.assertEqual(CW.decode(b)["castle"], {7: [16], 12: [17]})

    def test_no_compass(self):
        from rando.patch import compass as CW
        b = CW.encode(seedspec(), lambda: self.fail("no image reading without a compass list"), 0x200)
        self.assertEqual(CW.decode(b), {"on": False, "castle": {}, "station": {}, "split": None})

    def test_refusals(self):
        for ids in (["aria.drop.0x01"], ["aria.loc.wall"], ["aria.loc.nowhere"]):
            with self.assertRaises(P.PatchError, msg=ids):
                self.lists(self.spec(ids))

    def test_candles(self):
        """Lane D2 (2026-11-26; lane I's batch 14 run: 20 checks built with --seed-tables stopped on "aria.loc.item_75
        ... is not a room pickup of the castle"): a candle whose entity the image keeps as no pickup (a --seed-tables
        image: compose's rewrite is the --seedspec path's) is left out; a candle the image made a pickup counts by its
        flag; any other location that is no pickup is still refused. Breakage COMPASS_MUTATE=candles-refused."""
        spec = self.spec(["aria.loc.item_75", "aria.loc.item_73", "aria.loc.0"])
        spec["locations"] += [{"id": "aria.loc.item_75", "world": "aria", "ref": {"entity": "0x08600000"}},
                              {"id": "aria.loc.item_73", "world": "aria", "ref": {"entity": "0x0850000C"}}]
        CW, b = self.lists(spec)
        self.assertEqual(CW.decode(b)["castle"], {0: [11, 10]})
        with mock.patch.dict(os.environ, {"COMPASS_MUTATE": "candles-refused"}), self.assertRaises(P.PatchError):
            self.lists(spec)


class CastlePaletteTest(unittest.TestCase):
    """Batch 8 (the lead, 2026-11-23: JonataGuitar's recolour, re-encoded): the castle palette changes only palette
    bytes and no seed's placement (docs/design/m14-patcher.md 13)."""

    def test_setting_is_cosmetic(self):
        from rando.gen import settings as S
        from rando.patch import palette
        from rando import schema as SCH
        self.assertEqual(S.DEFAULTS["castle_palette"], "aria")
        self.assertIn("castle_palette", S.COSMETIC)
        self.assertEqual(set(S.CASTLE_PALETTES), set(palette.PALETTES))
        f = [x for x in SCH.fields() if x["key"] == "castle_palette"][0]
        self.assertEqual((f["section"], f["kind"], f["default"]), ("display", "choice", "aria"))
        self.assertIn("Soma", f["help"])

    def test_no_placement_changes(self):
        from rando.gen import core, data
        d = data.load_dir()
        plain = seed1()
        r = core.generate({"castle_palette": "symphony"}, 1, d)
        sym = json.loads(r.spec_json())
        for k in ("locations", "links", "goal", "starts", "swap_rule", "compass", "data_version"):
            self.assertEqual(sym.get(k), plain.get(k), k)
        self.assertNotEqual(sym["seed_code"], plain["seed_code"])          # the code carries the setting
        self.assertIn("Symphony of the Colors v1.0 by JonataGuitar, re-encoded", r.spoiler)

    def test_encoder_copies_what_the_source_holds(self):
        import palette_reencode as PR
        import bps
        rnd = __import__("random").Random(5)
        src = bytes(rnd.randrange(256) for _ in range(4096))
        tgt = bytearray(src)
        tgt[100:164] = src[2000:2064]           # a changed run the source holds elsewhere: a SourceCopy
        tgt[300:310] = bytes(range(10))         # one it does not: literal
        new = PR.encode(src, bytes(tgt))
        self.assertEqual(bytes(bps.apply(new, src)), bytes(tgt))
        self.assertEqual(new.find(src[2000:2032]), -1)       # the copied bytes are not in the file
        self.assertLess(len(new), 80)

    def test_only_the_look_changes_the_image(self):
        """make_image with aria_look: the image differs from the plain one exactly where the look differs from the
        clean Aria (moved by ARIA_DELTA); guards still checked on the clean bytes."""
        from rando.patch import make as MK
        fusion, aria, relink, bundle, sources, L = tiny_world()
        look = bytearray(aria)
        look[0x5000:0x5010] = b"\x1f\x7c" * 8                 # colours somewhere no patch or site lies
        a = MK.make_image(fusion, aria, bundle, relink, None, sources)
        b = MK.make_image(fusion, aria, bundle, relink, None, sources, aria_look=bytes(look))
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        self.assertEqual(diff, list(range(0x15000, 0x15010)))

    @unittest.skipUnless(os.path.isfile(os.path.join(TOOLS, "..", "roms", "aria-of-sorrow-usa",
                                                     "Castlevania - Aria of Sorrow (USA).gba")), "no Aria ROM here")
    def test_the_real_recolour(self):
        """With the ROMs: the committed re-encoding gives JonataGuitar's target (CRC32 00d0fddf), changes only 16-bit
        colours in 0x080E5382-0x0860AD6A (69,801), touches no guarded patch site, and holds no ROM window."""
        import projconfig
        import units
        import patchspec
        import verify_roms
        from rando.patch import palette, romscan
        cfg, L = projconfig.load(), layout.load()
        aria = verify_roms.verified_rom("aria", cfg, L)
        fusion = verify_roms.verified_rom("fusion", cfg, L)
        files = palette.read_files(os.path.join(TOOLS, ".."))
        out = palette.recolour(aria, "symphony", files)
        words = [o for o in range(0, len(aria), 2) if aria[o:o + 2] != out[o:o + 2]]
        self.assertEqual(len(words), 69801)
        self.assertEqual((0x08000000 + words[0], 0x08000000 + words[-1] + 2), (0x080E5382, 0x0860AD6A))
        changed = set(words)
        for u in units.discover(L).values():
            for p in patchspec.load(u.file("patches.json"), u):
                if p["engine"] == "aria":
                    n = (p.get("guard") or next(iter(p["guards"].values())))["len"]
                    hit = [o for o in range(p["at"] - 0x08000000 - 1, p["at"] - 0x08000000 + n) if o in changed]
                    self.assertEqual(hit, [], p.get("name"))
        self.assertEqual(romscan.scan({"bps": files["symphony"]}, {"aria": aria, "fusion": fusion}), {})


if __name__ == "__main__":
    unittest.main()
