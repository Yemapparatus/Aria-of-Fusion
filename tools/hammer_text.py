"""Hammer's lines in the Floating Garden's room before Julius (05-07): the lead's text file, checked against Aria's
dialogue box and made into Aria's dialogue text (lane HD; the lead, 2026-11-26: "I want to write hammer's dialogue in
the Garden myself"; docs/design/m14-ship-garden.md 8).

The file (default text/hammer-garden.txt; its own header says the same for the writer):
  - plain UTF-8; a line starting with # is a comment;
  - every other non-blank line is one line in the box, as written (spaces at its end are dropped);
  - a blank line starts a new box (the player presses A between boxes); after the last box his shop opens.

The limits (measured: docs/design/m14-ship-garden.md 8):
  - LINES lines a box: Aria's dialogue window with a portrait has three rows (sub_08040748(0, 0, 0x1F, 3)), and no
    page of Aria's own dialogue has a fourth;
  - LINE_PX pixels a line: the box shows 22 tiles (176 px) of each text row (the tile map Aria draws for it), and the
    font is proportional (most letters 6 px; i 2; l : ; | 3; j r t { } 5; space ! ' , . ( ) [ ] I 1 4);
  - BOXES boxes: our own cap (the engine reads the text with a 16-bit index, so it would take far more);
  - the characters CHARS below: those Aria's font draws as themselves (others are refused, with a hint).

The text made (Aria's dialogue codes, as Hammer's own conversations use them): 01 00 (the header), 03 06 07 09 (his
portrait and his name, string 9), then each line followed by 06 (a new line), 05 09 between boxes (wait for A, a new
page of the same box), 05 04 after the last (wait for A, close) and 0A (the end). The widths come from the user's
Aria ROM at build time (the font's width table, vanilla 0x080E2B4C; its glyphs at 0x0850A136, 14 bytes a character from
0x20): no byte of the game is in this file. The unit tests pass widths of their own.

    python3 tools/hammer_text.py check [FILE]     the boxes as they will show, each line's width, or what to fix
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projconfig  # noqa: E402

DEFAULT = "text/hammer-garden.txt"
LINE_PX = 176
LINES = 3
BOXES = 8
HEADER = b"\x01\x00"
SPEAKER = b"\x03\x06\x07\x09"       # Hammer's portrait (03 06) and name (07 09: string table entry 9)
NEWLINE, NEXT_BOX, LAST_BOX, END = b"\x06", b"\x05\x09", b"\x05\x04", b"\x0A"
FONT_WIDTHS, FONT_GLYPHS = 0x080E2B4C, 0x0850A136     # vanilla Aria (USA) addresses, read at build time

# The characters Aria's font draws as themselves (VERIFIED: its glyphs drawn from the ROM and looked at; the accents,
# digits and punctuation shown in his box by tools/spikes/hammer-text/measure.py, the letters by Aria's own dialogue
# and the lead's line): ASCII but * and @ (blank in the font), \ ^ ` (drawn
# as a yen sign, a tilde and an opening quote); the accented letters of the font, at their Latin-1 codes; OE ligatures
# at the font's own codes (0x90, 0x91); French quotes at theirs.
CHARS = {chr(c): c for c in range(0x20, 0x7F) if chr(c) not in "*@\\^`"}
CHARS.update({ch: ord(ch) for ch in "ÀÁÂÄÇÈÉÊËÖÛÜßàâäçèéêëîïôöùûü«»"})
CHARS.update({"Œ": 0x90, "œ": 0x91})
# Typographic forms drawn by the nearest glyph the font has: its apostrophe is curly (’) and its double quote a
# closing one (”); its opening single quote is ` (0x60).
CHARS.update({"’": 0x27, "‘": 0x60, "“": 0x22, "”": 0x22, "¥": 0x5C})
HINTS = {"…": "write three full stops (...)", "—": "write a hyphen (-)", "–": "write a hyphen (-)",
         "\t": "use spaces", "*": "Aria's font has no asterisk", "@": "Aria's font has no @",
         "\\": "Aria's font draws a yen sign there", "^": "Aria's font draws a tilde there",
         "`": "write ‘ if you want an opening quote"}


class TextError(Exception):
    pass


def font(aria_rom):
    """{code: width in pixels} for every code CHARS uses, from the user's Aria ROM; a code whose glyph is blank there
    is left out (refused like any other missing character)."""
    rom = bytes(aria_rom)
    out = {}
    for code in sorted(set(CHARS.values())):
        w = rom[FONT_WIDTHS - 0x08000000 + (code - 0x20) * 4 + 1]
        g = rom[FONT_GLYPHS - 0x08000000 + (code - 0x20) * 14:FONT_GLYPHS - 0x08000000 + (code - 0x20) * 14 + 12]
        if code == 0x20 or any(b & (0xFF << (8 - w)) for b in g):
            out[code] = w
    return out


def parse(text):
    """[[(file line number, line), ...] a box, ...]: comments and blank lines dropped, blank lines between boxes."""
    if text.startswith("﻿"):
        text = text[1:]
    boxes, cur = [], []
    for n, raw in enumerate(text.splitlines(), 1):
        if raw.startswith("#"):
            continue
        line = raw.rstrip()
        if not line:
            if cur:
                boxes.append(cur)
                cur = []
            continue
        cur.append((n, line))
    if cur:
        boxes.append(cur)
    return boxes


def width(line, widths):
    return sum(widths.get(CHARS.get(ch, -1), 0) for ch in line)


def check(text, widths, name=DEFAULT):
    """The boxes of `text` ([[line, ...], ...]) if it fits Hammer's box; else TextError naming every problem."""
    boxes = parse(text)
    problems = []
    if not boxes:
        problems.append("%s: no text (every line is blank or a comment); write at least one box" % name)
    if len(boxes) > BOXES:
        problems.append("%s line %d: box %d of %d; his talk takes at most %d boxes" % (
            name, boxes[BOXES][0][0], BOXES + 1, len(boxes), BOXES))
    for k, box in enumerate(boxes, 1):
        if len(box) > LINES:
            problems.append("%s line %d: box %d has %d lines; a box holds at most %d (a blank line starts a new box)"
                            % (name, box[LINES][0], k, len(box), LINES))
        for n, line in box:
            bad = [ch for ch in line if ch not in CHARS or CHARS[ch] not in widths]
            for ch in sorted(set(bad), key=line.index):
                problems.append("%s line %d: the character %r (U+%04X) is not in Aria's font%s" % (
                    name, n, ch, ord(ch), "; " + HINTS[ch] if ch in HINTS else ""))
            px = width(line, widths)
            if px > LINE_PX:
                fit, cut = 0, 0
                for i, ch in enumerate(line):
                    fit += widths.get(CHARS.get(ch, -1), 0)
                    if fit > LINE_PX:
                        cut = i
                        break
                problems.append("%s line %d: %d pixels wide; a line holds at most %d (it fits up to %r)" % (
                    name, n, px, LINE_PX, line[:cut]))
    if problems:
        raise TextError("\n".join(problems))
    return [[line for _, line in box] for box in boxes]


def encode(boxes):
    """Aria's dialogue text for the boxes (checked first by check())."""
    out = bytearray(HEADER + SPEAKER)
    for k, box in enumerate(boxes):
        for line in box:
            out += bytes(CHARS[ch] for ch in line) + NEWLINE
        out += NEXT_BOX if k < len(boxes) - 1 else LAST_BOX
    return bytes(out + END)


def load(path=None):
    path = path or os.path.join(projconfig.ROOT, DEFAULT)
    with open(path, "rb") as f:
        raw = f.read()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as e:
        raise TextError("%s: not UTF-8 text (byte %d); save it as UTF-8" % (path, e.start))


def build(aria_rom, path=None):
    """(the encoded text, the boxes, the file's name as given) for the build: checked against the ROM's font."""
    name = os.path.relpath(path, projconfig.ROOT) if path else DEFAULT
    boxes = check(load(path), font(aria_rom), name)
    return encode(boxes), boxes, name


def c_header(data, name):
    """The generated header src/aria/text.c includes (build/.../gen/aria_hammer_text.h)."""
    body = ",".join(("\n    " if i % 16 == 0 else " ") + "0x%02X" % b for i, b in enumerate(data))
    return ("/* Generated by tools/build_combined.py from %s (tools/hammer_text.py). Do not edit. */\n"
            "static const unsigned char aria_hammer_garden_text[%d] = {%s\n};\n" % (name, len(data), body))


def main(argv):
    if not argv or argv[0] != "check" or len(argv) > 2:
        print(__doc__.strip().splitlines()[-1].strip())
        return 2
    path = os.path.abspath(argv[1]) if len(argv) > 1 else None
    cfg = projconfig.load()
    with open(projconfig.require(cfg, "ARIA_ROM"), "rb") as f:
        widths = font(f.read())
    name = argv[1] if len(argv) > 1 else DEFAULT
    try:
        boxes = check(load(path), widths, name)
    except TextError as e:
        print(e)
        print("Limits: %d lines a box, %d pixels a line, %d boxes." % (LINES, LINE_PX, BOXES))
        return 1
    print("%s: %d box%s; fits (limits: %d lines a box, %d pixels a line, %d boxes)" % (
        name, len(boxes), "" if len(boxes) == 1 else "es", LINES, LINE_PX, BOXES))
    for k, box in enumerate(boxes, 1):
        print("box %d" % k)
        for line in box:
            print("  | %-32s %3d px" % (line, width(line, widths)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
