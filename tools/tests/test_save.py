"""Unit tests for the save layer's tooling: the chip layout, the directory format and the tracer's attribution.
Synthetic data only (no ROM, no emulator)."""
import json
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import projconfig  # noqa: E402
import savelayout  # noqa: E402
import sram_trace  # noqa: E402


class LayoutTest(unittest.TestCase):
    def setUp(self):
        self.S = savelayout.load()

    def test_rows_tile_the_chip_and_match_findings_5_3(self):
        S = self.S
        self.assertEqual(S.rows[0]["start"], 0)
        self.assertEqual(S.rows[-1]["end"], 0x8000)
        self.assertEqual(S.ranges("fusion"), [(0x0000, 0x0100), (0x0200, 0x4A00), (0x7000, 0x70C0), (0x7100, 0x7180),
                                              (0x7FE0, 0x7FF0)])
        self.assertEqual(S.ranges("aria"), [(0x4A00, 0x5C00), (0x64F8, 0x6500)])
        self.assertEqual(S.owner(0x0100), "kernel")
        self.assertEqual(S.owner(0x6D00), "kernel")
        self.assertEqual(S.owner(0x7800), "unused")

    def test_aria_window(self):
        S = self.S
        self.assertEqual(S.aria_to_chip(0x0000), 0x4A00)
        self.assertEqual(S.aria_to_chip(0x0010), 0x4A10)          # slot 0, lock byte
        self.assertEqual(S.aria_to_chip(0x11FF), 0x5BFF)          # end of slot 3
        self.assertIsNone(S.aria_to_chip(0x1200))                 # slot 4 (third file): not mapped
        self.assertEqual(S.aria_to_chip(0x1AFC), 0x64FC)          # language
        self.assertIsNone(S.aria_to_chip(0x1B00))

    def test_bad_layouts_are_refused(self):
        with open(os.path.join(projconfig.ROOT, "layout.json")) as f:
            raw = json.load(f)["save"]
        gap = json.loads(json.dumps(raw))
        gap["rows"][1]["start"] = "0x0180"
        with self.assertRaises(ValueError):
            savelayout.SaveLayout(gap)
        dir_in_fusion = json.loads(json.dumps(raw))
        dir_in_fusion["directory"]["backup"] = "0x0200"
        with self.assertRaises(ValueError):
            savelayout.SaveLayout(dir_in_fusion)
        window_off = json.loads(json.dumps(raw))
        window_off["aria_window"]["base"] = "0x4A01"
        with self.assertRaises(ValueError):
            savelayout.SaveLayout(window_off)

    def test_header_lists_the_ranges(self):
        h = self.S.header()
        self.assertIn("#define AOF_SAVE_FUSION_RANGE_LIST {0x0000u, 0x0100u}, {0x0200u, 0x4A00u}", h)
        self.assertIn("#define AOF_SAVE_ARIA_RANGE_LIST {0x0000u, 0x1200u}, {0x1AF8u, 0x1B00u}", h)
        self.assertIn("#define AOF_SAVE_DIR_BACKUP 0x6D00u", h)
        self.assertIn(".equ AOF_SAVE_DIR_PRIMARY, 0x100", self.S.header(asm=True))


class DirectoryTest(unittest.TestCase):
    def setUp(self):
        self.S = savelayout.load()

    def chip(self, p=None, b=None):
        c = bytearray(b"\xff" * 0x8000)
        if p is not None:
            c[0x0100:0x0120] = p
        if b is not None:
            c[0x6D00:0x6D20] = b
        return bytes(c)

    def test_record_round_trip(self):
        r = self.S.pack_directory(7, active=1, live=(3, 1))
        self.assertEqual(len(r), 32)
        self.assertEqual(self.S.unpack_directory(r), {"seq": 7, "active": 1, "live": [3, 1]})
        self.assertEqual(struct.unpack_from("<I", r)[0], 0x44466F41)

    def test_every_single_byte_corruption_is_caught(self):
        r = self.S.pack_directory(5, active=0, live=(1, 2))
        for i in range(32):
            bad = bytearray(r)
            bad[i] ^= 0x01
            self.assertIsNone(self.S.unpack_directory(bytes(bad)), "byte %d" % i)

    def test_blank_chips_hold_no_directory(self):
        for fill in (0x00, 0xFF):
            self.assertEqual(self.S.parse_directory(bytes([fill]) * 0x8000), (None, None, None))

    def test_newer_copy_wins_and_a_torn_copy_falls_back(self):
        old, new = self.S.pack_directory(4, live=(1, 0)), self.S.pack_directory(5, live=(3, 0))
        self.assertEqual(self.S.parse_directory(self.chip(old, new))[0]["seq"], 5)
        self.assertEqual(self.S.parse_directory(self.chip(new, old))[0]["seq"], 5)
        torn = bytearray(new)
        torn[8] ^= 0xFF
        self.assertEqual(self.S.parse_directory(self.chip(bytes(torn), old))[0]["seq"], 4)
        self.assertEqual(self.S.parse_directory(self.chip(new, None))[0]["seq"], 5)

    def test_sequence_wraps(self):
        self.assertTrue(savelayout.seq_newer(0, 0xFFFFFFFF))
        self.assertFalse(savelayout.seq_newer(0xFFFFFFFF, 0))
        self.assertFalse(savelayout.seq_newer(3, 3))


class AttributionTest(unittest.TestCase):
    def setUp(self):
        self.S = savelayout.load()
        self.W = {0x09000100: "kernel", 0x09000200: "fusion", 0x09000300: "aria"}

    def ev(self, pc, off, width=8, value=0, frame=1):
        return {"frame": frame, "pc": pc, "width": width, "offset": off, "value": value, "old": 0xFF, "lr": "",
                "chain": ""}

    def test_own_rows_pass(self):
        evs = [self.ev(0x09000100, 0x0100, value=1), self.ev(0x09000200, 0x0200), self.ev(0x09000300, 0x4A10)]
        before = b"\xff" * 0x8000
        after = bytearray(before)
        after[0x0100], after[0x0200], after[0x4A10] = 1, 0, 0
        rep = sram_trace.classify(evs, self.W, self.S, before, bytes(after))
        self.assertTrue(rep["ok"], rep)

    def test_violations(self):
        cases = [self.ev(0x09000200, 0x0100),          # Fusion into the directory
                 self.ev(0x09000300, 0x0000),          # Aria into Fusion's header
                 self.ev(0x08004C78, 0x0200),          # vanilla Fusion store loop: unknown writer
                 self.ev(0x09000200, 0x0200, width=16)]
        for e in cases:
            self.assertEqual(sram_trace.classify([e], self.W, self.S)["violations"], 1, e)

    def test_kernel_rows_and_untraced_changes(self):
        before = b"\xff" * 0x8000
        after = bytearray(before)
        after[0x6D05] = 0                               # kernel row changed with no kernel store
        rep = sram_trace.classify([], self.W, self.S, before, bytes(after))
        self.assertEqual(rep["kernel_rows_differ_from_kernel_writes"], 1)
        self.assertEqual(rep["bytes_changed_without_a_traced_store"], 1)
        self.assertFalse(rep["ok"])

    def test_loads_must_run_from_ram(self):
        ram = [{"pc": "0x03002162", "reads": 4}, {"pc": "0x03007E4C", "reads": 64}, {"pc": "0x02010000", "reads": 1}]
        rep = sram_trace.classify([], self.W, self.S, reads=ram)
        self.assertTrue(rep["ok"], rep)
        self.assertEqual(rep["loads_from_rom"], [])
        rep = sram_trace.classify([], self.W, self.S, reads=ram + [{"pc": "0x08004C76", "reads": 1}])
        self.assertEqual(rep["loads_from_rom"], ["0x08004C76"])
        self.assertFalse(rep["ok"])

    def test_writers_from_build_info(self):
        info = {"kernel_symbols": {"ksram_store_kernel": "0x090008FA", "ksram_store_fusion": "0x0900091C",
                                   "ksram_store_aria": "0x0900093E", "ksram_store_aria_fill": "0x0900095E"}}
        self.assertEqual(sram_trace.writers(info), {0x090008FA: "kernel", 0x0900091C: "fusion", 0x0900093E: "aria",
                                                    0x0900095E: "aria"})

    def test_pattern_has_no_00_or_ff(self):
        p = sram_trace.pattern(3)
        self.assertEqual(len(p), 0x8000)
        self.assertFalse({0, 0xFF} & set(p))


class PatchGroupTest(unittest.TestCase):
    def test_save_patches_are_the_seven_findings_sites(self):
        with open(os.path.join(projconfig.ROOT, "src", "kernel", "patches.json")) as f:
            pats = json.load(f)["patches"]
        save = {(p["engine"], p["at"]) for p in pats if p.get("group") == "save"}
        self.assertEqual(save, {("fusion", "0x08004C54"), ("fusion", "0x0807FC0C"), ("fusion", "0x0807FCEE"),
                                ("aria", "0x080D81A4"), ("aria", "0x080D8280"), ("aria", "0x080D82BC"),
                                ("aria", "0x08001004")})
        self.assertNotIn(("fusion", "0x0807F3AC"), save)    # F4 (native-save commit) is not in this stage
        self.assertNotIn(("aria", "0x08013620"), save)      # A5 neither


if __name__ == "__main__":
    unittest.main()
