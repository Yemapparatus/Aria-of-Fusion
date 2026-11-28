"""Spike (lane C, batch 16; m14-foreign-items.md 13): vanilla Fusion's message for each of Samus's items, read from the
user's Fusion ROM through the vanilla pointers MARS's English message table names (ref/mars-fusion-asm,
src/nonlinear/messages/english-messages.s: the `.dw 086Bxxxxh ; name` lines), decoded with MARS's character map
(ref/mars-patcher-py, char_map_mf.json); then each line's width in Aria's box font (the glyph advances at 0x080E2EC0,
cvaos sub_08040C60; the item box holds about 113 px, m15-playtest-seed.md 2). Prints to the terminal only (no game text
is written to any file).
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import projconfig  # noqa: E402
import verify_roms  # noqa: E402

ROOT = projconfig.ROOT
MSGS = os.path.join(ROOT, "ref", "mars-fusion-asm", "src", "nonlinear", "messages", "english-messages.s")
CMAP = os.path.join(ROOT, "ref", "mars-patcher-py", "src", "mars_patcher", "mf", "data", "char_map_mf.json")
WIDTHS = 0x080E2EC0
BOX_PX = 113


def char_map():
    inv = {}
    for sec in json.load(open(CMAP)):
        for k, v in sec["chars"].items():
            inv.setdefault(v, k)
    return inv


def decode(rom, addr, inv):
    o, lines, cur = addr - 0x08000000, [], ""
    while True:
        v = rom[o] | rom[o + 1] << 8
        o += 2
        if v == 0xFF00:
            break
        if v in (0xFE00, 0xFD00):
            lines.append(cur)
            cur = ""
            continue
        if v >> 8 in (0x80, 0x81, 0x82, 0x83, 0xE1) or v >> 12 in (0x9, 0xA):
            continue                                   # spacing, colour, speed, indent, wait, sounds
        cur += inv.get(v, "{%04X}" % v)
    lines.append(cur)
    return lines


def aria_width(aria, s):
    w = 0
    for c in s:
        k = ord(c) - 0x20
        w += aria[WIDTHS - 0x08000000 + 4 * k + 1] if 0 <= k < 0x60 else 99
    return w


def main():
    fus = verify_roms.verified_rom("fusion")
    aria = verify_roms.verified_rom("aria")
    inv = char_map()
    rows = []
    for i, ln in enumerate(l for l in open(MSGS) if l.strip().startswith(".dw")):
        m = re.match(r"\s*\.dw\s+0?([0-9A-Fa-f]{7,8})h\s*;\s*(.*)", ln)
        if m:
            rows.append((i, int(m.group(1), 16), m.group(2).strip()))
    show = os.environ.get("SHOW") == "1"
    for i, a, name in rows:
        if not (1 <= i <= 22 or 50 <= i <= 52):
            continue
        lines = decode(fus, a, inv)
        ws = [aria_width(aria, s) for s in lines]
        print("%2d %-20s 0x%08X lines %d chars %s aria px %s %s" % (
            i, name, a, len(lines), [len(s) for s in lines], ws,
            "FITS" if max(ws) <= BOX_PX else "too wide"), (lines if show else ""))


if __name__ == "__main__":
    main()
