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
# What a writer may import: the standard library modules a browser's Python has, and this package.
ALLOWED_IMPORTS = {"struct", "hashlib", "importlib", "json", "zlib", "base64", "binascii", "copy", "itertools",
                   "collections", "functools", "math", "re"}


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
                                  ("GA", 0x097EA000, 0x097EC000), ("GF", 0x097EC000, 0x097EC100)})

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

    def test_imports(self):
        for fn in sorted(os.listdir(PATCH_DIR)):
            if not fn.endswith(".py"):
                continue
            with open(os.path.join(PATCH_DIR, fn), encoding="utf-8") as f:
                tree = ast.parse(f.read(), fn)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [] if node.level else [node.module.split(".")[0]]
                else:
                    continue
                for n in names:
                    self.assertIn(n, ALLOWED_IMPORTS, "%s imports %s" % (fn, n))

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


if __name__ == "__main__":
    unittest.main()
