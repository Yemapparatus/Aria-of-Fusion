"""Unit tests for the relocation and image-building helpers, on synthetic data only (no ROM, no relink list)."""
import hashlib
import json
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import build_combined as bc  # noqa: E402
import projconfig  # noqa: E402
import reloc_aria as ra  # noqa: E402


class BranchTest(unittest.TestCase):
    def test_vanilla_entry_branch(self):
        # Both games start with `b 0x080000C0` = 0xEA00002E.
        self.assertEqual(bc.arm_b(0x08000000, 0x080000C0), 0xEA00002E)
        self.assertEqual(bc.decode_arm_b(0xEA00002E, 0x08000000), 0x080000C0)

    def test_branch_to_kernel(self):
        w = bc.arm_b(0x08000000, 0x09000000)
        self.assertEqual(w, 0xEA3FFFFE)
        self.assertEqual(bc.decode_arm_b(w, 0x08000000), 0x09000000)

    def test_backward_branch(self):
        w = bc.arm_b(0x09000000, 0x08000000)
        self.assertEqual(bc.decode_arm_b(w, 0x09000000), 0x08000000)

    def test_out_of_range(self):
        with self.assertRaises(ValueError):
            bc.arm_b(0x08000000, 0x0A000008)
        with self.assertRaises(ValueError):
            bc.decode_arm_b(0xE12FFF10, 0)  # bx r0


class HeaderTest(unittest.TestCase):
    def test_complement(self):
        hdr = bytearray(0xC0)
        hdr[0xA0:0xAC] = b"TESTTITLE\0\0\0"
        hdr[0xAC:0xB0] = b"ABCE"
        hdr[0xB0:0xB2] = b"01"
        hdr[0xB2] = 0x96
        c = bc.header_complement(hdr)
        hdr[0xBD] = c
        # The BIOS check: sum of 0xA0..0xBD plus 0x19 is 0 mod 256.
        self.assertEqual((sum(hdr[0xA0:0xBE]) + 0x19) & 0xFF, 0)

    def test_word0_not_covered(self):
        hdr = bytearray(0xC0)
        c = bc.header_complement(hdr)
        hdr[0:4] = b"\x01\x02\x03\x04"
        self.assertEqual(bc.header_complement(hdr), c)


def fake_rom(size=0x1000):
    """A tiny 'ROM' with pointers at known places, one unaligned."""
    rom = bytearray(size)
    struct.pack_into("<I", rom, 0x10, 0x08000100)
    struct.pack_into("<I", rom, 0x23, 0x08000FFF)  # unaligned site
    struct.pack_into("<I", rom, 0x40, 0x12345678)  # not a pointer: not a site
    return rom


class RelocateTest(unittest.TestCase):
    def test_moves_listed_sites_only(self):
        rom = fake_rom()
        out = ra.relocate(bytes(rom), [0x10, 0x23], 0x800000)
        self.assertEqual(struct.unpack_from("<I", out, 0x10)[0], 0x08800100)
        self.assertEqual(struct.unpack_from("<I", out, 0x23)[0], 0x08800FFF)
        self.assertEqual(struct.unpack_from("<I", out, 0x40)[0], 0x12345678)
        diff = [i for i in range(len(rom)) if rom[i] != out[i]]
        self.assertTrue(all(0x10 <= i < 0x14 or 0x23 <= i < 0x27 for i in diff))

    def test_site_without_pointer_fails(self):
        with self.assertRaises(ra.RelinkError):
            ra.relocate(bytes(fake_rom()), [0x40], 0x800000)

    def test_pointer_past_rom_end_fails(self):
        rom = fake_rom(0x100)
        struct.pack_into("<I", rom, 0x10, 0x08000100)  # == ROM_BASE + len(rom): outside
        with self.assertRaises(ra.RelinkError):
            ra.relocate(bytes(rom), [0x10], 0x800000)

    def test_overlapping_sites_fail(self):
        with self.assertRaises(ra.RelinkError):
            ra.check_sites([0x10, 0x12], 0x1000)

    def test_site_outside_rom_fails(self):
        with self.assertRaises(ra.RelinkError):
            ra.check_sites([0xFFE], 0x1000)

    def test_poison_is_undefined_and_encodes_offset(self):
        for off in (0, 0x80, 0x7FFF80):
            w = ra.poison_word(off)
            self.assertEqual(w & 0xFF00FF00, 0xDE00DE00)
            self.assertEqual(((w >> 16) & 0xFF) << 8 | (w & 0xFF), (off >> 7) & 0xFFFF)

    def test_gate_image_layout(self):
        delta = 0x1000
        rom = bytes(fake_rom(0x1000))
        img = ra.gate_image(rom, rom, delta)
        self.assertEqual(len(img), delta + len(rom))
        self.assertEqual(img[0:0xC0], rom[0:0xC0])
        self.assertEqual(struct.unpack_from("<II", img, 0xC0), (0xE51FF004, 0x08000000 + delta + 0xC0))
        self.assertEqual(struct.unpack_from("<I", img, 0x200)[0] & 0xFF00FF00, 0xDE00DE00)
        self.assertEqual(img[delta:], rom)


class RelinkFileTest(unittest.TestCase):
    """read_relink must refuse anything but the expected list. Uses a synthetic file and expectation."""

    def write(self, obj):
        fd, p = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "wb") as f:
            raw = json.dumps(obj).encode()
            f.write(raw)
        self.addCleanup(os.remove, p)
        return p, hashlib.sha256(raw).hexdigest()

    def doc(self, sites):
        return {"gameConfig": {"codeStart": "0x080000C0", "codeEnd": "0x080E0334", "dataEnd": "0x086511E8"},
                "pointerSites": "\n".join("%X" % (0x08000000 + s) for s in sites)}

    def expect(self, sha, n):
        return {"file_sha256": sha, "pointer_sites": n, "code_start": "0x080000C0", "code_end": "0x080E0334",
                "data_end": "0x086511E8"}

    def test_accepts_expected(self):
        p, sha = self.write(self.doc([0x23, 0x10]))
        self.assertEqual(ra.read_relink(p, self.expect(sha, 2)), [0x10, 0x23])

    def test_wrong_hash(self):
        p, _ = self.write(self.doc([0x10]))
        with self.assertRaises(ra.RelinkError):
            ra.read_relink(p, self.expect("0" * 64, 1))

    def test_wrong_count(self):
        p, sha = self.write(self.doc([0x10, 0x20]))
        with self.assertRaises(ra.RelinkError):
            ra.read_relink(p, self.expect(sha, 3))

    def test_duplicates(self):
        p, sha = self.write(self.doc([0x10, 0x10]))
        with self.assertRaises(ra.RelinkError):
            ra.read_relink(p, self.expect(sha, 2))

    def test_wrong_block_bounds(self):
        d = self.doc([0x10])
        d["gameConfig"]["dataEnd"] = "0x08700000"
        p, sha = self.write(d)
        with self.assertRaises(ra.RelinkError):
            ra.read_relink(p, self.expect(sha, 1))


class ConfigTest(unittest.TestCase):
    def test_precedence_env_over_file_over_default(self):
        fd, p = tempfile.mkstemp(suffix=".env")
        with os.fdopen(fd, "w") as f:
            f.write("# comment\nGBA_RUNNER=from/file\nARIA_ROM=file.gba\nNODE=\n")
        self.addCleanup(os.remove, p)
        cfg = projconfig.load(env={"ARIA_ROM": "env.gba"}, local_file=p)
        self.assertEqual(cfg["GBA_RUNNER"], "from/file")
        self.assertEqual(cfg["ARIA_ROM"], "env.gba")
        self.assertEqual(cfg["FUSION_ROM"], projconfig.DEFAULTS["FUSION_ROM"])
        self.assertEqual(cfg["NODE"], "")
        self.assertEqual(projconfig.path(cfg, "GBA_RUNNER"), os.path.join(projconfig.ROOT, "from", "file"))
        self.assertIsNone(projconfig.path(cfg, "NODE"))

    def test_under_build(self):
        self.assertTrue(projconfig.under_build(os.path.join(projconfig.BUILD, "x", "y.gba")))
        self.assertFalse(projconfig.under_build(os.path.join(projconfig.ROOT, "tools", "y.gba")))
        self.assertFalse(projconfig.under_build(projconfig.BUILD + "-other/y.gba"))


if __name__ == "__main__":
    unittest.main()
