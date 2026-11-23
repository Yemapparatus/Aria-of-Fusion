"""Round R2, lane GA: the castle_goal writer (tools/rando/patch/castle_goal.py; docs/design/m14-goal-castle.md). No ROM:
the scene's text needs the user's ROM and is checked by the emulator checks (tools/emu_checks/goal_castle.py)."""
import json
import os
import sys
import unittest

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, TOOLS)
from rando import patch as P  # noqa: E402
from rando.patch import castle_goal as G  # noqa: E402
from emu_checks import goal_castle as GC  # noqa: E402

NAMES = os.path.join(TOOLS, "rando", "logic", "data", "aria-enemy-names.json")


def small_layout():
    return {"image": {"base": "0x08000000", "size": "0x100000", "fill": "0xFF"},
            "regions": [{"name": "rest", "start": "0x08000000", "end": "0x080F0000"},
                        {"name": "seed", "start": "0x080F0000", "end": "0x08100000"}],
            "seed": {"region": "seed", "ranges": [{"start": "0x080FA000", "end": "0x080FC000", "owner": "GA"}],
                     "tables": [{"name": "castle_goal", "start": "0x080FA000", "end": "0x080FC000", "owner": "GA"}]},
            "ARIA_DELTA": "0x00000000"}


class CastleGoalTest(unittest.TestCase):
    def test_book_text(self):
        self.assertEqual(G.book_text("Gladiator (Biphron)"), b"\x01\x00Gladiator (Biphron)\x06\x0A\x00\x00")
        two = G.book_text("Skeleton Knight (Waiter Skeleton)")             # 33 characters: two lines
        self.assertEqual(two, b"\x01\x00Skeleton Knight\x06(Waiter Skeleton)\x06\x0A\x00\x00")
        with self.assertRaises(P.PatchError):
            G.book_text("Glädiator (Biphron)")                         # no glyph for it
        with self.assertRaises(P.PatchError):
            G.book_text("x" * 40)                                          # no bracket to split at

    def test_every_soul_and_holder_fits(self):
        """Every enemy name as the soul's and as the holder's: the book's text fits two lines (Aria's soul names are
        its enemies' names; the generator's holder is lane L's enemy name)."""
        with open(NAMES, encoding="utf-8") as f:
            names = list(json.load(f)["names"].values())
        longest = max(names, key=len)
        for n in names:
            G.book_text("%s (%s)" % (n, longest))
            G.book_text("%s (%s)" % (longest, n))

    def test_message(self):
        b = G.message_bytes()
        self.assertEqual(b.count(b"\x05\x09"), 1)
        self.assertTrue(all(0x20 <= c < 0x7F or c in (5, 6, 9) for c in b))
        with self.assertRaises(P.PatchError):
            G.message_bytes((("x" * 29,),))

    def test_soul_bytes(self):
        spec = GC.spec()
        self.assertEqual([G.soul_byte(spec, c) for c in G.COLOURS], list(GC.SEED_SOULS))
        bad = GC.spec()
        bad["locations"][0]["item"]["name"] = "Bat"
        with self.assertRaises(P.PatchError):
            G.soul_byte(bad, "red")
        bad = GC.spec()
        bad["locations"][1]["item"]["id"] = "aria.52a"                     # a red soul as the blue one
        with self.assertRaises(P.PatchError):
            G.soul_byte(bad, "blue")

    def test_no_seed(self):
        lay = small_layout()
        img = bytearray(b"\xFF" * 0x100000)
        G.write(img, P.make_spec(), lay)
        t = img[0xFA000:0xFC000]
        self.assertEqual((t[0], t[1]), (1, 0))                              # version 1, nothing of a seed
        self.assertEqual(G.decode(t)["has"], 0)

    def test_seed_needs_aria_scene(self):
        """With a seed the writer copies the scene's text from the image's own string table and refuses an image
        whose entry 28 is not Aria's (its SHA-1)."""
        lay = small_layout()
        img = bytearray(0x100000)
        o = G.STRING_TABLE - 0x08000000 + 4 * G.SCENE_ENTRY
        img[o:o + 4] = (0x08001000).to_bytes(4, "little")
        img[0x1000:0x1010] = b"\x01\x00not Aria's\x0A\x00\x00\x00"
        with self.assertRaises(P.PatchError):
            G.write(img, P.make_spec(GC.spec()), lay)

    def test_listed(self):
        self.assertIn("castle_goal", P.TABLES)
        d = P.defines(__import__("layout").load().raw)
        for k in ("AOF_SEED_CASTLE_GOAL_VERSION", "AOF_SEED_CASTLE_GOAL_HAS", "AOF_SEED_CASTLE_GOAL_SOULS",
                  "AOF_SEED_CASTLE_GOAL_BOOKS", "AOF_SEED_CASTLE_GOAL_SCENE", "AOF_SEED_CASTLE_GOAL_HAS_SOULS"):
            self.assertIn(k, d)


if __name__ == "__main__":
    unittest.main()
