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
        self.assertIn("#define AOF_SAVE_ARIA_LIVE_1 0x5784u", h)
        self.assertIn("#define AOF_SAVE_FUSION_SLOT_SIZE 0x1200u", h)

    def test_slots_must_lie_in_their_owner_rows(self):
        with open(os.path.join(projconfig.ROOT, "layout.json")) as f:
            raw = json.load(f)["save"]
        bad = json.loads(json.dumps(raw))
        bad["slots"]["fusion"]["live"][0] = "0x4A00"
        with self.assertRaises(ValueError):
            savelayout.SaveLayout(bad)
        bad = json.loads(json.dumps(raw))
        bad["slots"]["aria"]["lock_byte"] = "0x4A00"
        with self.assertRaises(ValueError):
            savelayout.SaveLayout(bad)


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
        r = self.S.pack_directory(7, active=1, live=(3, 1), flags=(7, 1), committed=(3, 0), saves=(12, 0),
                                  pending=savelayout.pending_byte(2, 1, 1))
        self.assertEqual(len(r), 32)
        self.assertEqual(self.S.unpack_directory(r), {"seq": 7, "active": 1, "live": [3, 1], "flags": [7, 1],
                                                      "committed": [3, 0], "saves": [12, 0], "pending": 0x0E,
                                                      "heroes": 0, "shared_live": [0, 0], "shared_committed": [0, 0]})
        self.assertEqual(struct.unpack_from("<I", r)[0], 0x44466F41)
        self.assertEqual(struct.unpack_from("<H", r, 4)[0], 2)               # format / layout version 2
        self.assertEqual(r[0x10:0x16], bytes([3, 1, 7, 1, 3, 0]))            # live, flags, committed
        self.assertEqual(savelayout.pending_parts(0x0E), (2, 1, 1))

    def test_version_1_records_are_not_valid(self):
        body = struct.pack("<IHHIBBHBB10sI", 0x44466F41, 1, 32, 9, 1, 2, 0, 0, 3, bytes(10), 0)
        rec = body[:-4] + struct.pack("<I", savelayout.checksum(body))
        self.assertIsNone(self.S.unpack_directory(rec))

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


class CheckpointModelTest(unittest.TestCase):
    """The Python model of the kernel's slot copies and recovery (the save-checkpoint check compares the kernel
    against it on real power cuts)."""

    def setUp(self):
        self.S = savelayout.load()

    def chip_with(self, rec):
        c = bytearray(sram_trace.pattern(5))
        c[0x0100:0x0120] = rec
        c[0x6D00:0x6D20] = rec
        return c

    def test_slots_and_copy_targets(self):
        S = self.S
        self.assertEqual(S.slot("fusion", 0, False), (0x0200, 0x1200))
        self.assertEqual(S.slot(0, 1, True), (0x3800, 0x1200))
        self.assertEqual(S.slot("aria", 0, False), (0x4A10, 0x47C))
        self.assertEqual(S.slot(1, 1, True), (0x5784, 0x47C))
        t = S.copy_targets()
        self.assertIn(0x4A10, t)
        self.assertNotIn(0x0100, t)
        self.assertNotIn(0x4A00, t)            # Aria's magic
        self.assertNotIn(0x64F8, t)

    def test_aria_copy_keeps_aria_rules(self):
        S = self.S
        c = bytearray(0x8000)
        c[0x4A10] = 0x05                       # slot 0 first byte: player data, bit 0 = slot 0 locked? (here: set)
        c[0x4E8C] = 0x13
        S.copy_slot(c, 1, 0, to_live=False)    # slot 1 -> slot 0
        self.assertEqual(c[0x4A10], 0x12)      # the source's first byte, slot 0's own lock bit cleared
        c[0x4A10] = 0x06
        S.copy_slot(c, 1, 0, to_live=True)     # slot 0 -> slot 1
        self.assertEqual(c[0x4E8C], 0x06)      # the source's first byte as it was before the lock
        self.assertEqual(c[0x4A10], 0x04)      # slot 1's lock bit ends clear

    def test_recover_rolls_back_and_forward(self):
        S = self.S
        P = savelayout.pending_byte
        back = self.chip_with(S.pack_directory(5, live=(0, 0), flags=(3, 0), committed=(1, 0), saves=(2, 0),
                                               pending=P(1, 0, 0)))
        back[0x1400:0x2600] = b"\x11" * 0x1200   # the backup the begin made
        r = S.recover(back)
        self.assertEqual(r[0x0200:0x1400], b"\x11" * 0x1200)
        d = S.parse_directory(r)[0]
        self.assertEqual((d["pending"], d["seq"], d["saves"][0]), (0, 6, 2))
        fwd = self.chip_with(S.pack_directory(5, live=(2, 0), flags=(3, 0), committed=(3, 0), saves=(3, 0),
                                              pending=P(2, 0, 0)))
        fwd[0x4E8D:0x5308] = b"\x22" * (0x47C - 1)
        r = S.recover(fwd)
        self.assertEqual(r[0x4A11:0x4E8C], b"\x22" * (0x47C - 1))
        self.assertEqual(S.parse_directory(r)[0]["pending"], 0)
        none = self.chip_with(S.pack_directory(5, flags=(3, 0), committed=(1, 0)))
        self.assertEqual(S.recover(none), none)

    def test_checkpoint_view(self):
        S = self.S
        c = self.chip_with(S.pack_directory(5, flags=(7, 0), committed=(2, 0), saves=(4, 0)))
        v = S.checkpoint(c, 0)
        self.assertEqual((v["flags"], v["committed"], v["saves"]), (7, 2, 4))
        self.assertEqual(set(v["bytes"]), {"aria"})
        c2 = bytearray(c)
        c2[0x4A10] ^= 0x02                     # another slot's lock bit: masked
        self.assertEqual(S.checkpoint(c2, 0), v)
        c2[0x4A11] ^= 0x01
        self.assertNotEqual(S.checkpoint(c2, 0), v)


class OnePoolBlockModelTest(unittest.TestCase):
    """m14 (docs/design/m14-foreign-items.md): the --one-pool block, the foreign record at 0x220; version 3 since R2
    (R2-ram.md; docs/design/m14-drops.md) with the drops row at 0x260 and the world row at 0x2A0."""

    def test_layout_and_header(self):
        S1, S2 = savelayout.load(), savelayout.load(one_pool=True)
        self.assertEqual((S1.sb_version, S1.sb_used, S1.sb_foreign, S1.sb_drops, S1.sb_world),
                         (1, 0x220, None, None, None))
        self.assertEqual((S2.sb_version, S2.sb_used, S2.sb_foreign), (3, 0x2C0, (0x220, 0x40)))
        self.assertEqual((S2.sb_drops, S2.sb_world), ((0x260, 0x40), (0x2A0, 0x08)))
        self.assertLessEqual(S2.sb_used, S2.sb_row)
        h = S1.header()                    # one header for every image; save.c picks under AOF_ONE_POOL
        for d in ("AOF_SAVE_SHARED_USED 0x220u", "AOF_SAVE_SHARED_USED_ONE_POOL 0x2C0u",
                  "AOF_SAVE_SHARED_VERSION_ONE_POOL 0x3u", "AOF_SAVE_SHARED_FOREIGN_OFF 0x220u",
                  "AOF_SAVE_SHARED_FOREIGN_SIZE 0x40u", "AOF_SAVE_SHARED_DROPS_OFF 0x260u",
                  "AOF_SAVE_SHARED_DROPS_SIZE 0x40u", "AOF_SAVE_SHARED_WORLD_OFF 0x2A0u",
                  "AOF_SAVE_SHARED_WORLD_SIZE 0x8u"):
            self.assertIn("#define " + d, h)

    def test_world_flags(self):
        """R2 (docs/design/m14-goal-station.md 3): the world byte read as kernel_world_flags reads it, and the stand-in
        for another lane's kernel_world_set that the goal checks use."""
        S1, S2 = savelayout.load(), savelayout.load(one_pool=True)
        rec = S2.pack_directory(4, live=(4, 0), flags=(3, 0), committed=(4, 0), heroes=0x01)
        c = bytearray(sram_trace.pattern(3))
        c[0x0100:0x0120] = c[0x6D00:0x6D20] = rec
        c[0x6000:0x6000 + 0x2C0] = S2.pack_shared(0, flags=1)
        c[0x5C00:0x5C00 + 0x2C0] = S2.pack_shared(0, flags=1)
        self.assertEqual(S2.world_flags(bytes(c), 0), 0)
        c2 = S2.set_world_flags(bytes(c), 0, 0x01)
        self.assertEqual(S2.world_flags(c2, 0), 0x01)
        self.assertEqual(S2.unpack_shared(c2[0x6000:0x6000 + 0x2C0])["world"], b"\x01" + b"\0" * 7)
        self.assertEqual(S2.world_flags(S2.set_world_flags(c2, 0, 0x06), 0), 0x07)
        self.assertEqual(S1.world_flags(c2, 0), 0)            # no world row without --one-pool
        with self.assertRaises(ValueError):
            S1.set_world_flags(c2, 0, 1)

    def test_round_trip_and_versions(self):
        S1, S2 = savelayout.load(), savelayout.load(one_pool=True)
        fr, dr = bytes(range(0x40)), bytes(range(0x40, 0x80))
        b = S2.pack_shared(0, flags=1 | savelayout.FOREIGN_FLAG_VALID, records={"foreign": fr, "drops_taken": dr})
        self.assertEqual(len(b), 0x2C0)
        u = S2.unpack_shared(b)
        self.assertTrue(u["valid"]["foreign"] and u["records"]["foreign"] == fr and u["valid"]["samus"])
        self.assertEqual((u["drops_taken"], u["world"]), (dr, b"\0" * 8))
        self.assertIsNone(S1.unpack_shared(b))          # a version 3 block is no version 1 block
        self.assertIsNone(S2.unpack_shared(S1.pack_shared(0, flags=1).ljust(0x2C0, b"\0")))   # nor the other way
        v2 = bytearray(b)                               # nor is a version 2 one (R1's) a version 3 one
        v2[8], v2[0x0A:0x0C] = 2, (0x260).to_bytes(2, "little")
        self.assertIsNone(S2.unpack_shared(bytes(v2)))
        u = S2.unpack_shared(S2.pack_shared(1, flags=2))
        self.assertFalse(u["valid"]["foreign"])
        self.assertEqual(u["records"]["foreign"], b"\0" * 0x40)


class SharedBlockModelTest(unittest.TestCase):
    """The shared block (docs/design/m3-hero-kernel.md): format, the fallback the hero calls use, and its part in the
    checkpoint. The hero-kernel emulator check compares the kernel against this model."""

    def setUp(self):
        self.S = savelayout.load()

    def chip(self, rec, blocks=()):
        c = bytearray(sram_trace.pattern(3))
        c[0x0100:0x0120] = rec
        c[0x6D00:0x6D20] = rec
        for off, b in blocks:
            c[off:off + len(b)] = b
        return c

    def test_rows_and_parts(self):
        S = self.S
        self.assertEqual((S.sb_committed, S.sb_live, S.sb_used), ([0x5C00, 0x6500], [0x6000, 0x6900], 0x220))
        self.assertEqual(S.sb_records, {"samus": (0x40, 0x30), "soma": (0x70, 0x1B0)})
        for a in S.sb_committed + S.sb_live:
            self.assertEqual(S.owner(a), "kernel")
            self.assertEqual(S.owner(a + 0x3FF), "kernel")
        h = S.header()
        self.assertIn("#define AOF_SAVE_SHARED_LIVE_1 0x6900u", h)
        self.assertIn("#define AOF_SAVE_SHARED_SOMA_SIZE 0x1B0u", h)

    def test_block_round_trip_and_corruption(self):
        S = self.S
        b = S.pack_shared(1, flags=2, seq=9, writer=0, records={"soma": b"\x5A" * 0x1B0})
        self.assertEqual(len(b), 0x220)
        u = S.unpack_shared(b)
        self.assertEqual((u["active"], u["writer"], u["seq"], u["valid"]), (1, 0, 9, {"samus": False, "soma": True}))
        self.assertEqual(u["records"]["soma"], b"\x5A" * 0x1B0)
        for i in list(range(0, 0x10)) + [0x10, 0x20, 0x22, 0x40, 0x70, 0x21F]:
            bad = bytearray(b)
            bad[i] ^= 0x01
            self.assertIsNone(S.unpack_shared(bytes(bad)), "byte 0x%X" % i)

    def test_hero_view_falls_back_live_committed_new(self):
        S = self.S
        live = S.pack_shared(1, flags=1, seq=3, writer=1, records={"samus": b"\x11" * 0x30})
        comm = S.pack_shared(0, flags=0, seq=0)
        rec = S.pack_directory(4, live=(4, 0), flags=(3, 0), committed=(4, 0), heroes=0x02)
        c = self.chip(rec, [(0x6000, live), (0x5C00, comm)])
        v = S.hero_view(c, 0)
        self.assertEqual((v["source"], v["active"], set(v["records"])), ("live", 1, {"samus"}))
        c[0x6000 + 0x50] ^= 1                    # a torn live block: the committed one
        self.assertEqual(S.hero_view(c, 0)["source"], "committed")
        rec2 = S.pack_directory(5, live=(0, 0), flags=(3, 0), committed=(4, 0), heroes=0x02)
        c2 = self.chip(rec2, [(0x6000, live), (0x5C00, comm)])
        self.assertEqual(S.hero_view(c2, 0)["source"], "committed")   # live bit clear: not read even if it checks
        rec3 = S.pack_directory(6, live=(0, 0), flags=(1, 0), committed=(0, 0), heroes=0x02)
        v3 = S.hero_view(self.chip(rec3), 0)
        self.assertEqual((v3["source"], v3["active"]), ("none", 1))  # nibble 2 = Soma chosen at New
        self.assertEqual(S.hero_view(self.chip(rec3), 1, default_hero=0)["active"], 0)

    def test_recover_forward_copies_the_block_and_checkpoint_names_it(self):
        S = self.S
        P = savelayout.pending_byte
        live = S.pack_shared(0, flags=1, seq=2, writer=0, records={"samus": b"\x33" * 0x30})
        rec = S.pack_directory(5, live=(6, 0), flags=(3, 0), committed=(5, 0), saves=(1, 0), pending=P(2, 0, 0))
        c = self.chip(rec, [(0x6000, live)])
        r = S.recover(c)
        self.assertEqual(bytes(r[0x5C00:0x5C00 + 0x220]), live)
        self.assertEqual(S.checkpoint(r, 0)["bytes"]["shared"], live)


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

    def test_kernel_copy_only_into_slots(self):
        W = dict(self.W)
        W[0x09000400] = "kernel-copy"
        ok = [self.ev(0x09000400, 0x0200), self.ev(0x09000400, 0x4E8C), self.ev(0x09000400, 0x4A10)]
        self.assertTrue(sram_trace.classify(ok, W, self.S)["ok"])
        for off in (0x0100, 0x0000, 0x4A00, 0x64F8, 0x7000):
            self.assertEqual(sram_trace.classify([self.ev(0x09000400, off)], W, self.S)["violations"], 1, hex(off))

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
                                   "ksram_store_aria": "0x0900093E", "ksram_store_aria_fill": "0x0900095E",
                                   "ksram_store_copy": "0x09000980"}}
        self.assertEqual(sram_trace.writers(info), {0x090008FA: "kernel", 0x0900091C: "fusion", 0x0900093E: "aria",
                                                    0x0900095E: "aria", 0x09000980: "kernel-copy"})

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
