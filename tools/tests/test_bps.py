"""Unit tests for tools/bps.py on synthetic patches (no ROMs needed)."""
import os
import struct
import sys
import unittest
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bps  # noqa: E402


def varint(v):
    out = bytearray()
    while True:
        x = v & 0x7F
        v >>= 7
        if v == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        v -= 1


def signed(v):
    return varint((abs(v) << 1) | (1 if v < 0 else 0))


def make_patch(source, target, actions, metadata=b""):
    """actions: ('source', n) | ('target', bytes) | ('scopy', n, delta) | ('tcopy', n, delta)."""
    body = bytearray(bps.MAGIC + varint(len(source)) + varint(len(target)) + varint(len(metadata)) + metadata)
    for a in actions:
        if a[0] == "source":
            body += varint(((a[1] - 1) << 2) | 0)
        elif a[0] == "target":
            body += varint(((len(a[1]) - 1) << 2) | 1) + a[1]
        elif a[0] == "scopy":
            body += varint(((a[1] - 1) << 2) | 2) + signed(a[2])
        else:
            body += varint(((a[1] - 1) << 2) | 3) + signed(a[2])
    body += struct.pack("<II", zlib.crc32(source) & 0xFFFFFFFF, zlib.crc32(target) & 0xFFFFFFFF)
    body += struct.pack("<I", zlib.crc32(bytes(body)) & 0xFFFFFFFF)
    return bytes(body)


SOURCE = bytes(range(64)) * 4                       # 256 bytes
# Target: source[0:16], 4 new bytes, source[100:132], a run of 20 x 0xAB, source[40:48] again (backward copy).
TARGET = SOURCE[0:16] + b"\x01\x02\x03\x04" + SOURCE[100:132] + b"\xAB" * 20 + SOURCE[40:48]
ACTIONS = [("source", 16), ("target", b"\x01\x02\x03\x04"), ("scopy", 32, 100),
           ("target", b"\xAB"), ("tcopy", 19, 52),  # overlapping target copy: repeats the byte just written
           ("scopy", 8, 40 - 132)]


class VarintTest(unittest.TestCase):
    def test_round_trip_including_multi_byte_values(self):
        for v in (0, 1, 127, 128, 129, 16511, 16512, 2 ** 21 + 5, 8 * 1024 * 1024):
            r = bps._Reader(varint(v), len(varint(v)))
            self.assertEqual(r.varint(), v)

    def test_signed(self):
        for v in (0, 1, -1, 300, -300):
            data = signed(v)
            self.assertEqual(bps._Reader(data, len(data)).signed(), v)


class ApplyTest(unittest.TestCase):
    def test_all_four_actions(self):
        patch = make_patch(SOURCE, TARGET, ACTIONS, metadata=b"<note/>")
        self.assertEqual(bps.apply(patch, SOURCE), TARGET)
        h = bps.header(patch)
        self.assertEqual((h["source_size"], h["target_size"], h["metadata_size"]), (256, len(TARGET), 7))

    def test_wrong_source_is_refused(self):
        patch = make_patch(SOURCE, TARGET, ACTIONS)
        other = bytes([SOURCE[0] ^ 1]) + SOURCE[1:]
        with self.assertRaisesRegex(bps.BpsError, "source CRC32"):
            bps.apply(patch, other)
        with self.assertRaisesRegex(bps.BpsError, "expects 256"):
            bps.apply(patch, SOURCE + b"\x00")

    def test_damaged_patch_is_refused(self):
        patch = bytearray(make_patch(SOURCE, TARGET, ACTIONS))
        patch[20] ^= 0x10
        with self.assertRaisesRegex(bps.BpsError, "damaged"):
            bps.apply(bytes(patch), SOURCE)
        with self.assertRaisesRegex(bps.BpsError, "not a BPS patch"):
            bps.apply(b"IPS1" + bytes(40), SOURCE)

    def test_result_crc_is_checked(self):
        # A well-formed patch whose actions do not build the target its footer names.
        wrong = TARGET[:-1] + bytes([TARGET[-1] ^ 0xFF])
        patch = make_patch(SOURCE, wrong, ACTIONS)
        with self.assertRaisesRegex(bps.BpsError, "result CRC32"):
            bps.apply(patch, SOURCE)

    def test_out_of_range_copies_are_refused(self):
        for actions, msg in (([("scopy", 8, 250)], "outside the source"),
                             ([("tcopy", 8, 0)], "not written yet"),
                             ([("source", 8), ("target", b"\x00" * 300)], "past the end")):
            patch = make_patch(SOURCE, bytes(16), actions)
            with self.assertRaisesRegex(bps.BpsError, msg):
                bps.apply(patch, SOURCE)

    def test_short_output_is_refused(self):
        patch = make_patch(SOURCE, bytes(16), [("source", 8)])
        with self.assertRaisesRegex(bps.BpsError, "produced 8 bytes"):
            bps.apply(patch, SOURCE)


if __name__ == "__main__":
    unittest.main()
