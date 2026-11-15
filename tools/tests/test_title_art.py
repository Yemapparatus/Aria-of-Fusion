"""Unit tests for the title art (tools/title_art.py, docs/design/m6-title-screen.md): the stdlib PNG reader, and the
blob made from the committed picture (art/title.json): its format, its limits and that it is made the same way every
time, which frontend-screen relies on when it compares the image's art with the tool's. No ROMs."""
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import title_art as TA  # noqa: E402


class Png(unittest.TestCase):
    def test_round_trip(self):
        rows = [[((x * 37) & 255, (y * 91) & 255, (x ^ y) & 255) for x in range(13)] for y in range(7)]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.png")
            TA.write_png(p, rows)
            w, h, back = TA.read_png(p)
        self.assertEqual((w, h), (13, 7))
        self.assertEqual(back, rows)


class Blob(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = TA.config()
        cls.blob, cls.facts = TA.convert(cls.cfg)
        cls.art = TA.parse(cls.blob)

    def test_header(self):
        magic, ver = struct.unpack_from("<IH", self.blob, 0)
        self.assertEqual((magic, ver), (TA.MAGIC, TA.VERSION))
        self.assertEqual(struct.unpack_from("<I", self.blob, 0x1C)[0], len(self.blob))
        self.assertEqual(self.art["tiles"], 600)

    def test_palette_leaves_the_text_its_entries(self):
        a = self.art
        self.assertEqual(a["first"], 64)
        self.assertLessEqual(a["colours"], self.cfg["colours"])
        self.assertLessEqual(a["first"] + a["colours"], 256)
        self.assertTrue(all(c < 0x8000 for c in a["palette"]))

    def test_every_pixel_is_an_art_entry(self):
        a = self.art
        lo, hi = a["first"], a["first"] + a["colours"]
        self.assertTrue(all(lo <= v < hi for v in a["tile_bytes"]))
        self.assertTrue(all(lo <= v < hi for v in a["box_bytes"]))

    def test_box_hides_press_start_and_nothing_else(self):
        on, off = TA.render(self.blob, True), TA.render(self.blob, False)
        x0, y0, x1, y1 = self.cfg["press_start_box"]
        diff = [(x, y) for y in range(TA.H) for x in range(TA.W) if on[y][x] != off[y][x]]
        self.assertGreater(len(diff), 200)                    # PRESS START is gone
        self.assertTrue(all(x0 <= x < x1 and y0 <= y < y1 for x, y in diff))

    def test_made_the_same_way_every_time(self):
        again, _ = TA.convert(TA.config())
        self.assertEqual(again, self.blob)

    def test_dim_scales_each_channel(self):
        full, dim = TA.render(self.blob, True, 16), TA.render(self.blob, True, 5)
        c5 = lambda v: v >> 3  # noqa: E731 (rgb8 keeps the 5-bit value in the top bits)
        for y, x in ((10, 10), (80, 120), (150, 200)):
            self.assertEqual([c5(v) for v in dim[y][x]], [c5(v) * 5 >> 4 for v in full[y][x]])


if __name__ == "__main__":
    unittest.main()
