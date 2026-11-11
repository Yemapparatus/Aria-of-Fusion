"""Unit tests for the world page's ROM form and host renderer (tools/world_page.py). Synthetic links only: no ROMs."""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import world_page as W  # noqa: E402

CC, DH, TF, MD, S4, S6 = 0, 3, 9, 11, 15, 17


def link(a, b, kind="seed", excluded=False, la="A", lb="B"):
    return {"kind": kind, "excluded": excluded, "a": {"node": a, "label": la}, "b": {"node": b, "label": lb}}


def entry(blob, tm, x, y):
    return tm[y * W.MAP_W + x]


class Format(unittest.TestCase):
    def test_tiles_palette_sizes(self):
        blob, info = W.build([link(CC, MD)])
        self.assertEqual(info["sections"]["tiles"][1], 57 * 32)
        self.assertEqual(info["sections"]["bgpal"][1], 128)
        self.assertEqual(info["sections"]["tilemap"][1], 1280)
        self.assertEqual(info["sections"]["links"][1], 8)
        P = W.parse(blob)
        self.assertEqual((P["n_links"], P["n_tiles"]), (1, 57))
        for off in P["offs"].values():
            self.assertEqual(off % 4, 0)
        self.assertEqual(P["offs"]["size"], len(blob))

    def test_pack_roundtrip(self):
        for i in range(W.N_TILES):
            px = W.tile_pixels(i)
            self.assertEqual(W.unpack4(W.pack4(px)), px)

    def test_empty_world(self):
        blob, info = W.build([])
        tm, obj = W.wm_draw(blob, bytes(8), (0, 0))
        self.assertEqual(info["links"], 0)
        self.assertEqual(entry(blob, tm, W.COUNTER_X, 0), 0)                   # " 0/ 0"
        self.assertEqual(entry(blob, tm, W.COUNTER_X + 1, 0), W.CHARSET.index("0"))
        px = W.render(blob, tm, obj)
        self.assertEqual((len(px), len(px[0])), (160, 240))

    def test_too_many(self):
        with self.assertRaises(ValueError):
            W.build([link(CC, MD)] * (W.MAX_LINKS + 1))

    def test_bad_char(self):
        with self.assertRaises(ValueError):
            W.build([link(CC, MD, la="a_b")])


class Cells(unittest.TestCase):
    def check_count(self, n):
        links = [link(DH, S4, la="L%d" % i) for i in range(n)]
        blob, info = W.build(links)
        base = W.cell_base(DH, S4 - 11)
        tm0 = list(struct.unpack_from("<640H", blob, W.parse(blob)["offs"]["tilemap"]))
        slots = [tm0[base + k] for k in range(3)]
        if n == 0:
            self.assertEqual(slots, [0, W.T["dot"], 0])
        elif n == 1:
            self.assertEqual(slots, [0, W.T["unseen"], 0])
        elif n <= 3:
            self.assertEqual(slots[:n], [W.T["unseen"]] * n)
        else:
            self.assertEqual(slots, [W.T["unseen"], W.T["unseen"], W.T["more"]])
        recs = W.parse(blob)["recs"]
        nopip = sum(1 for r in recs if r[4] & W.POS_NOPIP)
        self.assertEqual(nopip, max(0, n - 2) if n > 3 else 0)
        # all discovered: every drawn pip turns gold, the "+" stays, the counter reads n
        tm, _ = W.wm_draw(blob, W.discovered_from("all", n), (DH, S4 - 11))
        golds = sum(1 for k in range(3) if tm[base + k] == W.T["seen"])
        self.assertEqual(golds, min(n, 3) if n <= 3 else 2)
        self.assertEqual("".join(" " if tm[W.COUNTER_X + k] == 0 else str(tm[W.COUNTER_X + k] - W.CHARSET.index("0"))
                                 for k in range(2)), "%2d" % n)
        # info box: at most two lines, the cursor's cell names
        lines = sum(1 for y in (W.BOX_Y + 1, W.BOX_Y + 2) if tm[y * 32 + W.ARROW_X] == W.T["link"])
        self.assertEqual(lines, min(n, 2))

    def test_every_count(self):
        for n in range(0, W.MAX_LINKS + 1):
            with self.subTest(n=n):
                self.check_count(n)

    def test_discovered_mask(self):
        blob, _ = W.build([link(DH, S4, la="X1"), link(DH, S4, la="X2")])
        base = W.cell_base(DH, S4 - 11)
        tm, _ = W.wm_draw(blob, W.discovered_from("1", 2), (DH, S4 - 11))
        self.assertEqual((tm[base], tm[base + 1]), (W.T["seen"], W.T["unseen"]))
        # the second box line says "? NOT CROSSED"
        q = W.CHARSET.index("?")
        self.assertEqual(tm[(W.BOX_Y + 2) * 32 + 1] & 0x3FF, q)
        self.assertEqual(tm[(W.BOX_Y + 1) * 32 + W.ARROW_X], W.T["link"])

    def test_native_always_shown(self):
        blob, _ = W.build([link(CC, MD, kind="native"), link(CC, S6, kind="native", excluded=True)])
        tm, _ = W.wm_draw(blob, bytes(8), (0, 0))
        self.assertEqual(tm[W.cell_base(CC, 0) + 1], W.T["native"])
        self.assertEqual(tm[W.cell_base(CC, 6) + 1], W.T["excluded"])
        self.assertEqual(tm[W.COUNTER_X + 1], W.CHARSET.index("2"))
        for r in W.parse(blob)["recs"]:
            self.assertEqual(r[1], W.NO_DBIT)


class InsideOneWorld(unittest.TestCase):
    def test_castle_castle(self):
        blob, _ = W.build([link(DH, TF)])
        r = W.parse(blob)["recs"][0]
        self.assertTrue(r[0] & 4)
        self.assertEqual({r[4], r[5]}, {W.cell_base(DH, W.IN_COL) + 1, W.cell_base(TF, W.IN_COL) + 1})
        tm, _ = W.wm_draw(blob, W.discovered_from("all", 1), (TF, W.IN_COL))
        self.assertEqual(tm[W.cell_base(DH, W.IN_COL) + 1], W.T["seen"])
        self.assertEqual(tm[W.cell_base(TF, W.IN_COL) + 1], W.T["seen"])
        self.assertEqual(tm[(W.BOX_Y + 1) * 32 + W.ARROW_X], W.T["link"])

    def test_station_station(self):
        blob, _ = W.build([link(MD, S6)])
        r = W.parse(blob)["recs"][0]
        self.assertEqual({r[4], r[5]}, {W.cell_base(W.IN_ROW, 0) + 1, W.cell_base(W.IN_ROW, 6) + 1})

    def test_same_area(self):
        blob, _ = W.build([link(S4, S4)])
        r = W.parse(blob)["recs"][0]
        self.assertEqual(r[5], W.POS_NONE)

    def test_station_first_is_flipped(self):
        blob, _ = W.build([link(S4, DH)])
        self.assertEqual(W.parse(blob)["recs"][0][4], W.cell_base(DH, S4 - 11) + 1)


class Render(unittest.TestCase):
    def test_cursor_drawn(self):
        blob, _ = W.build([link(DH, S4)])
        tm, obj = W.wm_draw(blob, bytes(8), (DH, S4 - 11))
        px = W.render(blob, tm, obj)
        self.assertEqual(px[obj[1]][obj[0]], W.rgb(W.bgr555(W.CURSOR_COLOUR)))
        self.assertEqual(px[obj[1] + W.CURSOR_H - 1][obj[0] + W.CURSOR_W - 1], W.rgb(W.bgr555(W.CURSOR_COLOUR)))

    def test_here_highlight(self):
        blob, _ = W.build([])
        tm, _ = W.wm_draw(blob, bytes(8), (0, 0), here=S4)
        x = W.COL0 + W.CELL_W * (S4 - 11) + 1
        self.assertEqual(tm[2 * 32 + x] >> 12, W.PAL_HI)


if __name__ == "__main__":
    unittest.main()
