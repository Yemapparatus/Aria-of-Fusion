"""Unit tests for Hammer's text in 05-07 (tools/hammer_text.py, text/hammer-garden.txt; docs/design/m14-ship-garden.md
8): the file's format, the writer's refusals (each names the line and the limit), the text it makes, and the committed
file (the lead's words, every one kept, within the limits even if every character were the font's widest). No ROMs:
the widths here are the tests' own (6 px, the font's widest, with a few narrower ones)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import hammer_text as H  # noqa: E402

WIDE = {c: 6 for c in set(H.CHARS.values())}          # every character the widest the font has
NARROW = dict(WIDE)
NARROW.update({ord("i"): 2, ord("l"): 3, ord(" "): 4, ord("!"): 4, ord("'"): 4, ord(","): 4, ord("."): 4})
LEAD = "Hey there! That's a fancy ship ya got there. No wonder yer so popular with the ladies!"


def problems(text, widths=WIDE):
    try:
        H.check(text, widths, "t.txt")
    except H.TextError as e:
        return str(e).splitlines()
    return []


class Format(unittest.TestCase):
    def test_boxes_lines_comments(self):
        t = "# a note\nHello there.\n  Two spaces in front.   \n\n\n# between\nSecond box.\n"
        self.assertEqual(H.check(t, WIDE), [["Hello there.", "  Two spaces in front."], ["Second box."]])

    def test_byte_order_mark_and_crlf(self):
        self.assertEqual(H.check("﻿One.\r\n\r\nTwo.\r\n", WIDE), [["One."], ["Two."]])

    def test_encode(self):
        data = H.encode([["Hi!", "Yo"], ["Bye."]])
        self.assertEqual(data, b"\x01\x00\x03\x06\x07\x09Hi!\x06Yo\x06\x05\x09Bye.\x06\x05\x04\x0A")

    def test_typographic_forms(self):
        boxes = H.check("That’s “it” ‘ok’ été Œuvre\n", WIDE)
        self.assertEqual(H.encode(boxes)[6:-4], b"That's \"it\" `ok' \xe9t\xe9 \x90uvre")

    def test_width_counts_each_character(self):
        self.assertEqual(H.width("Hi, li!", NARROW), 6 + 2 + 4 + 4 + 3 + 2 + 4)

    def test_c_header(self):
        h = H.c_header(b"\x01\x00\x0A", "text/x.txt")
        self.assertIn("static const unsigned char aria_hammer_garden_text[3] = {", h)
        self.assertIn("0x01, 0x00, 0x0A", h)
        self.assertIn("from text/x.txt", h)


class Refusals(unittest.TestCase):
    def test_line_too_wide(self):
        ok = "M" * 29 + "i"                              # 176 px with i at 2
        self.assertEqual(problems(ok, NARROW), [])
        p = problems("Fine.\n" + "M" * 30 + "\n", NARROW)
        self.assertEqual(len(p), 1)
        self.assertIn("t.txt line 2: 180 pixels wide; a line holds at most 176", p[0])
        self.assertIn("fits up to %r" % ("M" * 29), p[0])

    def test_four_lines(self):
        p = problems("a\nb\nc\nd\n")
        self.assertEqual(p, ["t.txt line 4: box 1 has 4 lines; a box holds at most 3 (a blank line starts a new box)"])

    def test_too_many_boxes(self):
        p = problems("\n\n".join("Box %d." % k for k in range(1, 10)) + "\n")
        self.assertEqual(p, ["t.txt line 17: box 9 of 9; his talk takes at most 8 boxes"])
        self.assertEqual(problems("\n\n".join("Box %d." % k for k in range(1, 9)) + "\n"), [])

    def test_characters_not_in_the_font(self):
        p = problems("Wait… *now* @you\n")
        self.assertEqual(len(p), 3)
        self.assertIn("line 1: the character '…' (U+2026) is not in Aria's font; write three full stops (...)",
                      p[0])
        self.assertIn("'*' (U+002A) is not in Aria's font; Aria's font has no asterisk", p[1])
        self.assertIn("'@' (U+0040)", p[2])

    def test_a_glyph_the_rom_lacks(self):
        widths = dict(WIDE)
        del widths[ord("é")]                        # font() leaves out a code whose glyph is blank
        self.assertIn("is not in Aria's font", problems("café\n", widths)[0])

    def test_empty(self):
        self.assertEqual(problems("# only notes\n\n"), ["t.txt: no text (every line is blank or a comment); write at "
                                                        "least one box"])

    def test_every_problem_at_once(self):
        self.assertEqual(len(problems("a\nb\nc\nd\n" + "M" * 40 + "*\n")), 3)

    def test_not_utf8(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.txt")
            with open(p, "wb") as f:
                f.write(b"caf\xe9\n")
            with self.assertRaises(H.TextError) as e:
                H.load(p)
        self.assertIn("not UTF-8", str(e.exception))


class CommittedFile(unittest.TestCase):
    def test_lead_words_kept_within_limits(self):
        """The lead's line (00-lead-directives.md, 2026-11-26, "Hammer's line in the Garden", with the period and the
        capital "No" of "Hammer's line, punctuation"), every word and mark, in boxes that fit even if every character
        were 6 px."""
        boxes = H.check(H.load(), WIDE)
        self.assertEqual(" ".join(line for box in boxes for line in box), LEAD)
        self.assertLessEqual(len(boxes), H.BOXES)

    def test_refused_ascii(self):
        for ch in "*@\\^`\t":
            self.assertNotIn(ch, H.CHARS)
        self.assertTrue(all(0x20 <= c < 0x100 for c in H.CHARS.values()))


if __name__ == "__main__":
    unittest.main()
