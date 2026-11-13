"""Unit tests for the unit framework: crossings generator, symbol files, patch specs, unit discovery, token format.
Synthetic data only (no ROM, no toolchain)."""
import hashlib
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import build_combined as bc  # noqa: E402
import crossings as cx  # noqa: E402
import layout  # noqa: E402
import patchspec  # noqa: E402
import projconfig  # noqa: E402
import units  # noqa: E402

L = layout.load()


def engine_doc(engine, arrivals=(), exits=(), afields=(), xfields=()):
    return {"engine": engine, "arrival_fields": list(afields), "exit_fields": list(xfields),
            "arrivals": list(arrivals), "exits": list(exits)}


def raw(fusion=None, aria=None, links=()):
    return {"fusion": fusion or engine_doc("fusion"), "aria": aria or engine_doc("aria"),
            "links": {"links": list(links)}}


class CrossingsTest(unittest.TestCase):
    def test_ids_are_engine_bit_and_position(self):
        m = cx.resolve(raw(engine_doc("fusion", [{"name": "a"}, {"name": "b"}]),
                           engine_doc("aria", [{"name": "c"}])), L)
        self.assertEqual([a["id"] for a in m["fusion"]["arrivals"]], [0x0001, 0x0002])
        self.assertEqual([a["id"] for a in m["aria"]["arrivals"]], [0x8001])
        self.assertEqual(cx.counts(m), {"fusion": 2, "aria": 1})

    def test_links_set_targets_and_unlinked_exits_keep_vanilla(self):
        m = cx.resolve(raw(engine_doc("fusion", [{"name": "in"}], [{"name": "out"}, {"name": "spare"}]),
                           engine_doc("aria", [{"name": "dh"}], [{"name": "x"}]),
                           [{"exit": "fusion/out", "arrival": "aria/dh"}]), L)
        self.assertEqual(m["fusion"]["exits"][0]["target"], 0x8001)
        self.assertEqual(m["fusion"]["exits"][1]["target"], cx.NO_ARRIVAL)
        self.assertEqual(m["aria"]["exits"][0]["target"], cx.NO_ARRIVAL)

    def test_exit_linked_twice_is_refused(self):
        with self.assertRaises(cx.CrossingError):
            cx.resolve(raw(engine_doc("fusion", [{"name": "in"}], [{"name": "out"}]),
                           engine_doc("aria", [{"name": "dh"}]),
                           [{"exit": "fusion/out", "arrival": "aria/dh"},
                            {"exit": "fusion/out", "arrival": "fusion/in"}]), L)

    def test_unknown_names_and_keys_are_refused(self):
        with self.assertRaises(cx.CrossingError):
            cx.resolve(raw(links=[{"exit": "fusion/nope", "arrival": "aria/x"}]), L)
        with self.assertRaises(cx.CrossingError):
            cx.resolve(raw(engine_doc("fusion", [{"name": "a", "room": 3}])), L)  # field not declared
        with self.assertRaises(cx.CrossingError):
            cx.resolve(raw(engine_doc("fusion", [{"name": "Bad Name"}])), L)

    def test_field_layout_follows_c_rules(self):
        lay, size = cx.field_layout({"name": "id", "type": "u16"},
                                    [{"name": "a", "type": "u8"}, {"name": "p", "type": "rom_ptr"},
                                     {"name": "b", "type": "s16"}], "t")
        self.assertEqual([(n, o) for n, _, o in lay], [("id", 0), ("a", 2), ("p", 4), ("b", 8)])
        self.assertEqual(size, 12)

    def test_values_are_range_checked_and_aria_pointers_translated(self):
        f = [{"name": "room", "type": "rom_ptr"}, {"name": "x", "type": "s8"}]
        m = cx.resolve(raw(aria=engine_doc("aria", [{"name": "r", "room": "0x08500000", "x": -4}], afields=f)), L)
        self.assertEqual(m["aria"]["arrivals"][0]["values"]["room"], 0x08D00000)
        self.assertEqual(m["aria"]["arrivals"][0]["values"]["x"], 0xFC)
        with self.assertRaises(cx.CrossingError):
            cx.resolve(raw(aria=engine_doc("aria", [{"name": "r", "room": "0x02000000", "x": 0}], afields=f)), L)
        with self.assertRaises(cx.CrossingError):
            cx.resolve(raw(aria=engine_doc("aria", [{"name": "r", "room": "0x08500000", "x": 200}], afields=f)), L)

    def test_parse_arrival(self):
        m = cx.resolve(raw(engine_doc("fusion", [{"name": "t"}]), engine_doc("aria", [{"name": "dh"}])), L)
        self.assertEqual(cx.parse_arrival("aria:0", m), 0x8000)
        self.assertEqual(cx.parse_arrival("aria:dh", m), 0x8001)
        self.assertEqual(cx.parse_arrival("fusion:1", m), 0x0001)
        self.assertEqual(cx.parse_arrival("0x8001", m), 0x8001)
        for bad in ("aria:2", "fusion:zz", "0x8005", "mars:1"):
            with self.assertRaises(cx.CrossingError):
                cx.parse_arrival(bad, m)

    def test_generated_files(self):
        f = [{"name": "room", "type": "u8"}]
        m = cx.resolve(raw(engine_doc("fusion", [{"name": "s1-west-tube", "room": 49}], afields=f)), L)
        h = cx.emit_header(m)
        self.assertIn("#define ARRIVAL_FUSION_S1_WEST_TUBE 0x0001", h)
        self.assertIn("struct FusionArrival {", h)
        asm = cx.emit_asm(m, "fusion")
        self.assertIn("fusion_arrivals:", asm)
        self.assertIn(".byte 0x31", asm)
        self.assertIn(".equ FUSION_ARRIVAL_ROOM, 2", cx.emit_inc(m))

    def test_u32_counts_and_tables_are_word_aligned(self):
        # Odd-sized record tables (here 3 records of 2 bytes) must not leave the next u32 count at a halfword offset:
        # an unaligned LDR on the ARM7TDMI returns a rotated word.
        m = cx.resolve(raw(engine_doc("fusion", [{"name": "a"}, {"name": "b"}, {"name": "c"}], [{"name": "x"}])), L)
        lines = [s.strip() for s in cx.emit_asm(m, "fusion").splitlines()]
        for label in ("fusion_arrival_count:", "fusion_arrivals:", "fusion_exit_count:", "fusion_exits:"):
            i = lines.index(label)
            self.assertEqual(lines[i - 1], ".balign 4", label)

    def test_committed_crossings_are_valid(self):
        m = cx.resolve(cx.load(), L)
        self.assertGreaterEqual(cx.counts(m)["fusion"], 1)
        self.assertGreaterEqual(cx.counts(m)["aria"], 1)


class SymbolFileTest(unittest.TestCase):
    def write(self, text):
        fd, p = tempfile.mkstemp(suffix=".txt")
        with os.fdopen(fd, "w") as f:
            f.write(text)
        self.addCleanup(os.remove, p)
        return p

    def test_kinds_engines_and_translation(self):
        p = self.write("# c\nfoo 0x08001000 thumb   # comment\nbar 0x08001000 arm aria\nram 0x03000BDE data\n")
        s = units.parse_symbols(p, "fusion", L)
        self.assertEqual(s["foo"]["value"], 0x08001001)
        self.assertEqual(s["bar"]["value"], 0x08801000)
        self.assertEqual(s["ram"]["value"], 0x03000BDE)

    def test_errors(self):
        for text in ("foo 0x08001001 thumb\n", "foo 0x08001000 code\n", "foo 0x08001000 arm\nfoo 0x8 data\n",
                     "1foo 0x08001000 arm\n", "foo 0x08001000\n"):
            with self.assertRaises(units.UnitError, msg=text):
                units.parse_symbols(self.write(text), "fusion", L)
        with self.assertRaises(units.UnitError):  # the kernel unit has no default engine
            units.parse_symbols(self.write("foo 0x08001000 arm\n"), None, L)


class SymbolObjectTest(unittest.TestCase):
    def test_symbols_are_typed(self):
        txt = units.symbol_asm({"t": (0x08000A2C, "thumb"), "a": (0x080000C0, "arm"), "d": (0x03000BDE, "data")})
        self.assertIn(".thumb_set t, 0x08000A2C", txt)
        self.assertIn(".type a, %function", txt)
        self.assertIn(".set d, 0x03000BDE", txt)
        self.assertEqual(units.sym_value((0x08000A2C, "thumb")), 0x08000A2D)
        self.assertEqual(units.sym_value((0x080000C0, "arm")), 0x080000C0)


class UnitDiscoveryTest(unittest.TestCase):
    def test_units_and_regions(self):
        us = units.discover(L)
        self.assertEqual(us["kernel"].region, "kernel")
        self.assertEqual(us["fusion"].region, "fusion_hooks")
        self.assertEqual(us["aria"].region, "aria_hooks")
        self.assertTrue(us["fusion-to-aria"].test and us["aria-to-fusion"].test)
        # The kernel's sources exclude its test units' folders.
        ks = [os.path.relpath(s, projconfig.ROOT) for s in us["kernel"].sources()]
        self.assertTrue(ks and not any("testhooks" in s for s in ks))

    def test_iwram_range(self):
        # unit.json "iwram": a word-aligned IWRAM range or nothing (m5-samus-speed.md 9); the Samus unit has one.
        self.assertIsNone(units.discover(L)["kernel"].iwram)
        lo, hi = units.discover(L)["samus"].iwram
        self.assertTrue(0x03000000 <= lo < hi <= 0x03008000)
        with tempfile.TemporaryDirectory() as d:
            for iw, ok in (({"start": "0x03006400", "end": "0x03007000"}, (0x03006400, 0x03007000)),
                           ({"start": "0x03006402", "end": "0x03007000"}, None),
                           ({"start": "0x02006400", "end": "0x02007000"}, None),
                           ({"start": "0x03007000", "end": "0x03006400"}, None), ({"start": "0x03006400"}, None)):
                with open(os.path.join(d, "unit.json"), "w") as f:
                    json.dump({"name": "t", "engine": "aria", "region": "test_hooks", "iwram": iw}, f)
                if ok:
                    self.assertEqual(units.Unit(d).iwram, ok)
                else:
                    with self.assertRaises(units.UnitError):
                        units.Unit(d)
        # Without a range, IWRAM sections fail the link; with one, they load after .text and are copied out.
        self.assertIn("SIZEOF(.iwram_none) == 0", units.LINKER_NO_IWRAM)
        self.assertIn("AT(LOADADDR(.text) + SIZEOF(.text))", units.LINKER_IWRAM)

    def test_hook_regions_exist(self):
        names = {r["name"]: r for r in L.regions}
        for n in ("kernel", "test_hooks", "fusion_hooks", "aria_hooks"):
            self.assertIn(n, names)
        self.assertEqual(names["kernel"]["start"], L.new_code_base)


class PatchSpecTest(unittest.TestCase):
    class FakeUnit:
        name, engine = "u", "fusion"

    def write(self, obj):
        fd, p = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w") as f:
            json.dump(obj, f)
        self.addCleanup(os.remove, p)
        return p

    def test_guard_is_a_hash(self):
        rom = bytes(range(64))
        g = patchspec.guard_of(rom, 0x08000000, 0x08000010, 8)
        self.assertEqual(g, {"len": 8, "sha1": hashlib.sha1(rom[16:24]).hexdigest()})
        with self.assertRaises(patchspec.PatchError):
            patchspec.guard_of(rom, 0x08000000, 0x0800003C, 8)

    def test_load_validates(self):
        good = {"name": "p", "at": "0x08000010", "kind": "word", "value": 1, "guard": {"len": 4, "sha1": "a" * 40}}
        ps = patchspec.load(self.write({"patches": [good]}), self.FakeUnit())
        self.assertEqual((ps[0]["at"], ps[0]["engine"]), (0x08000010, "fusion"))
        for bad in (dict(good, kind="nope"), dict(good, guard={"len": 4}), dict(good, engine="mars")):
            with self.assertRaises(patchspec.PatchError):
                patchspec.load(self.write({"patches": [bad]}), self.FakeUnit())

    def test_apply_checks_guard_size_and_overlap(self):
        rom = bytes(range(256)) * 4
        img = bytearray(L.image_size)  # whole image, zeroed; patches go to the Fusion half
        ctx = patchspec.Context(None, {"sym": (0x09000000, "thumb")}, None)
        g = lambda at, n: patchspec.guard_of(rom, 0x08000000, at, n)  # noqa: E731
        p1 = {"name": "a", "unit": "u", "what": "a", "engine": "fusion", "kind": "word", "at": 0x08000010,
              "symbol": "sym", "guard": g(0x08000010, 4)}
        rep = patchspec.apply([p1], {"fusion": rom}, L, img, lambda u: ctx)
        self.assertEqual(img[0x10:0x14], (0x09000001).to_bytes(4, "little"))
        self.assertEqual(rep[0]["bytes"], 4)
        bad_guard = dict(p1, guard={"len": 4, "sha1": "0" * 40})
        with self.assertRaises(patchspec.PatchError):
            patchspec.apply([bad_guard], {"fusion": rom}, L, img, lambda u: ctx)
        short_guard = dict(p1, guard=g(0x08000010, 2))
        with self.assertRaises(patchspec.PatchError):
            patchspec.apply([short_guard], {"fusion": rom}, L, img, lambda u: ctx)
        p2 = dict(p1, name="b", what="b", at=0x08000012, value=5, guard=g(0x08000012, 4))
        del p2["symbol"]
        with self.assertRaises(patchspec.PatchError):
            patchspec.apply([p1, p2], {"fusion": rom}, L, img, lambda u: ctx)

    def test_thumb_literals_at_halfword_sites(self):
        # Uses the Arm assembler when it is configured (skipped otherwise). A Thumb `ldr rX, [pc, #n]` reads from
        # align4(site + 4) + n, so a longjump at a site that is 2 mod 4 must put its literal 6 bytes in (10 bytes in
        # all), and an asm patch must be assembled for its real address. Patches end at their last byte.
        try:
            cfg = projconfig.load()
            projconfig.tool(cfg, "as"), projconfig.tool(cfg, "ld"), projconfig.tool(cfg, "nm")
        except (SystemExit, Exception) as e:  # noqa: B014
            self.skipTest("Arm toolchain not configured: %s" % e)
        work = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(work, ignore_errors=True))
        ctx = patchspec.Context(cfg, {"far": (0x09000070, "arm"), "near": (0x08000870, "thumb")}, work)
        site = lambda at: {"what": "t", "image_at": at}  # noqa: E731
        aligned = patchspec.kind_longjump({"to": "far", "reg": "r0"}, ctx, site(0x08000824))
        self.assertEqual(aligned, bytes.fromhex("00480047") + (0x09000070).to_bytes(4, "little"))
        odd = patchspec.kind_longjump({"to": "far", "reg": "r0"}, ctx, site(0x08000826))
        self.assertEqual(len(odd), 10)
        self.assertEqual(odd[:2], bytes.fromhex("0148"))  # ldr r0, [pc, #4]: align4(0x0800082A) + 4 = site + 6
        self.assertEqual(odd[6:], (0x09000070).to_bytes(4, "little"))
        self.assertEqual(patchspec.kind_asm({"code": ["b near"]}, ctx, site(0x08000826)), bytes.fromhex("23e0"))
        self.assertEqual(len(patchspec.kind_asm({"code": ["movs r0, #1"]}, ctx, site(0x08000824))), 2)
        with self.assertRaises(patchspec.PatchError):
            patchspec.kind_longjump({"to": "far", "reg": "r0", "mode": "arm"}, ctx, site(0x08000826))


class BuildOptionsTest(unittest.TestCase):
    def test_parse_units(self):
        self.assertEqual(bc.parse_units("all"), ("fusion", "aria"))
        self.assertEqual(bc.parse_units("none"), ())
        self.assertEqual(bc.parse_units("aria,fusion"), ("fusion", "aria"))
        with self.assertRaises(bc.BuildError):
            bc.parse_units("kernel")

    def test_token_check_values(self):
        # The kernel's check byte: ((lo + hi) XOR salt) AND 0xFF. All-zero and all-0xFF bytes must be invalid.
        salt = int(L.raw["handover"]["token_salt"], 0)
        chk = lambda a: (((a & 0xFF) + (a >> 8)) ^ salt) & 0xFF  # noqa: E731
        self.assertNotEqual(chk(0x0000), 0x00)
        self.assertNotEqual(chk(0xFFFF), 0xFF)
        self.assertEqual(int(L.raw["handover"]["token"], 0), 0x03007FF4)


class EmulatorLockTest(unittest.TestCase):
    """tools/emu.py: one emulator at a time across processes; counted inside one process."""

    def test_lock_is_exclusive_across_processes_and_counted_within_one(self):
        import subprocess
        import emu
        probe = ("import fcntl, os, sys\n"
                 "fd = os.open(sys.argv[1], os.O_CREAT | os.O_RDWR)\n"
                 "try:\n"
                 "    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
                 "    print('free')\n"
                 "except OSError:\n"
                 "    print('held')\n")
        # A lock file of its own (AOF_EMU_LOCK), so the test neither waits for nor is confused by emulator sessions
        # other processes are running while it runs.
        lock = os.path.join(projconfig.BUILD, ".emu.lock.unittest-%d" % os.getpid())
        os.makedirs(projconfig.BUILD, exist_ok=True)
        os.environ["AOF_EMU_LOCK"] = lock
        self.addCleanup(os.environ.pop, "AOF_EMU_LOCK", None)
        self.addCleanup(lambda: os.path.exists(lock) and os.remove(lock))

        def state():
            return subprocess.run([sys.executable, "-c", probe, lock], capture_output=True, text=True,
                                  timeout=30).stdout.strip()
        emu.heavy_acquire()
        try:
            emu.heavy_acquire()         # a second holder in the same process must not block
            self.assertEqual(state(), "held")
            emu.heavy_release()
            self.assertEqual(state(), "held")   # still one holder left
        finally:
            emu.heavy_release()
        self.assertEqual(state(), "free")
        emu.heavy_release()             # an extra release is harmless
        self.assertEqual(state(), "free")


if __name__ == "__main__":
    unittest.main()
