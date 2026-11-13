#!/usr/bin/env python3
"""samus-menu spike: draw her portrait for Aria's status page and preview it without the emulator.

The lead, 2026-11-13: "are you able to make a more detailed looking Samus menu picture with more colors?" The page's
portrait region is 6 x 7 cells (48 x 56 px) and its cells can point at any palette row, so the drawing gets a row of
its own (row 14, which no page of the menu and no room cell refers to: tools/spikes/samus-menu/palette.py) and
fifteen colours of our own choosing. This script holds the geometry, writes the art as the character rows `life.c`
compiles and renders a PNG preview at 6x so the shape can be judged before a build.

Our own drawing: every shape here is geometry written by hand and every colour a number chosen by hand. Nothing is
read from either ROM.

    python3 tools/spikes/samus-menu/portrait.py          # build/samus-menu/portrait.png + the C rows on stdout
"""
import math
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "build", "samus-menu")
W, H = 48, 48

# index: (character, r, g, b) in the GBA's five bits a channel. Index 0 of a background palette row is transparent,
# so index 1 is the panel's own colour, written at run time from the page's own palette.
TONES = [
    (".", None),                  # 1 panel (run time)
    ("o", (2, 1, 3)),             # 2 outline
    ("d", (11, 2, 4)),            # 3 red, in shadow
    ("r", (18, 3, 5)),            # 4 red
    ("R", (25, 6, 6)),            # 5 red, lit
    ("y", (31, 13, 5)),           # 6 orange
    ("Y", (31, 25, 11)),          # 7 yellow highlight
    ("g", (1, 8, 5)),             # 8 green, in shadow
    ("G", (3, 17, 9)),            # 9 green
    ("L", (10, 26, 14)),          # 10 green, lit
    ("W", (23, 31, 24)),          # 11 the visor's shine
    ("k", (5, 5, 9)),             # 12 grey, in shadow
    ("m", (11, 12, 17)),          # 13 grey
    ("M", (19, 20, 25)),          # 14 grey, lit
    ("w", (31, 31, 31)),          # 15 white
]
CH = {t[0]: i + 1 for i, t in enumerate(TONES)}


def ell(x, y, cx, cy, rx, ry):
    return ((x - cx) / float(rx)) ** 2 + ((y - cy) / float(ry)) ** 2


CX = 23.5                                            # the drawing's middle, between the two middle columns


def helmet_half(y):
    """Half the helmet's width at row y: the dome above the lens, tapering to the chin below it."""
    if y < 1 or y > 37:
        return -1.0
    if y <= 19:
        v = 1.0 - ((19.0 - y) / 18.0) ** 2
        return 15.5 * math.sqrt(v) if v > 0 else -1.0
    return 15.5 * (1.0 - 0.56 * ((y - 19.0) / 18.5) ** 1.8)


def visor(x, y):
    """The lens: a wide, slightly flattened ellipse."""
    return ell(x, y, CX, 19.5, 11.8, 7.0) <= 1.0


def shoulder(x, y):
    """Either pauldron, as a number: at most 1 inside, bigger towards its edge."""
    return min(ell(x, y, 0.0, 49.0, 16.0, 12.0), ell(x, y, 47.0, 49.0, 16.0, 12.0))


def chest(x, y):
    """Her neck and the plate below it: a column under the helmet, widening into the suit."""
    if y < 35:
        return 9.0
    return abs(x - CX) / (8.5 + (y - 35) * 0.42)


RAMP = "drRyY"                                        # the suit's red, from its shadow to its highlight
LIGHT = (-0.46, -0.56, 0.69)                          # from above her left shoulder, towards the viewer


BAYER = ((0.0, 0.5), (0.75, 0.25))                    # a 2 x 2 pattern, to break the bands between two tones


def tone(i, ramp=RAMP, steps=(0.30, 0.54, 0.76, 0.93), x=None, y=None):
    """The tone of a ramp for a lighting number between 0 and 1. Given a place, the number is nudged by the pattern
    first, so that the step from one tone to the next is a chequer two pixels wide instead of a hard line."""
    if x is not None:
        i += (BAYER[y & 1][x & 1] - 0.375) * 0.042
    for k, s in enumerate(steps):
        if i < s:
            return ramp[k]
    return ramp[len(steps)]


def lambert(nx, ny, dim=1.0):
    """How much light a point of a curved surface takes, as a number between 0 and 1: (nx, ny) is where it sits on
    the surface, -1 to 1 each way, and the rest of the normal is what is left over."""
    v = 1.0 - nx * nx - ny * ny
    nz = math.sqrt(v) if v > 0 else 0.0
    i = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
    return max(0.0, min(1.0, (0.10 + 0.86 * i) * dim))


def draw():
    g = [["."] * W for _ in range(H)]

    def put(x, y, ch):
        if 0 <= x < W and 0 <= y < H:
            g[y][x] = ch

    for y in range(31, H):                            # her suit under the helmet, then a pauldron each side
        for x in range(W):
            if chest(x, y) <= 1.0:
                put(x, y, tone(lambert((x - CX) / 13.0, (y - 50.0) / 16.0, 1.0), "kkmmM", x=x, y=y))
            d = shoulder(x, y)
            if d <= 1.0:
                cx, cy = (0.0, 49.0) if x < CX else (47.0, 49.0)
                ch = tone(lambert((x - cx) / 16.0, (y - cy) / 12.0, 0.90), x=x, y=y)
                put(x, y, "d" if d > 0.93 else "y" if 0.84 < d <= 0.93 and y < cy - 9 else ch)
    for y in range(39, H):                            # the plate's own rim, and a small light on her chest
        for x in range(W):
            if 0.88 <= chest(x, y) <= 1.0 and y > 41:
                put(x, y, "m")
            if ell(x, y, CX, 46.0, 2.6, 2.6) <= 1.0:
                put(x, y, "Y" if y < 46 else "y")

    for y in range(H):                                # the helmet, lit from the upper left
        hw = helmet_half(y)
        if hw < 0:
            continue
        for x in range(W):
            dx = x - CX
            if abs(dx) > hw:
                continue
            edge = abs(dx) / hw
            ch = tone(lambert(dx / 16.5, (y - 18.0) / 18.5), x=x, y=y)
            if edge > 0.92:
                ch = "d"
            put(x, y, ch)
    for y in range(2, 16):                            # the crest: a raised ridge down the middle of the dome
        hw = helmet_half(y)
        if hw < 0:
            continue
        for x in range(W):
            dx = abs(x - CX)
            if dx <= 2.5:
                put(x, y, "d" if dx > 1.6 else "Y" if y > 5 else "y")

    for y in range(H):                                # the chin plate under the lens: its vents and its lip
        hw = helmet_half(y)
        if hw <= 0 or y < 25:
            continue
        for x in range(W):
            dx = x - CX
            if abs(dx) > hw * 0.95:
                continue
            put(x, y, tone(lambert(dx / 13.0, (y - 29.0) / 14.0, 1.0), x=x, y=y))
            if abs(dx) > hw * 0.84 or y > 36:
                put(x, y, "d")
            if 28 <= y <= 31 and 5.0 <= abs(dx) <= 6.2:          # a slot each side of it
                put(x, y, "d")
            if y == 35 and abs(dx) < hw * 0.72:                  # the lip along its lower edge
                put(x, y, "r")

    for y in range(H):                                # the lens, darker towards its edges
        for x in range(W):
            if not visor(x, y):
                continue
            d = ell(x, y, CX, 19.5, 11.8, 7.0)
            ch = "g" if d > 0.80 else "G" if d > 0.40 else "L"
            if (x - CX) * 0.45 + (y - 19.5) > 5.0:
                ch = "g"
            put(x, y, ch)
    for y in range(H):                                # two streaks of shine across it
        for x in range(W):
            if not visor(x, y):
                continue
            s = (x - CX) + (y - 19.5) * 1.7
            if -15 < s < -9.5 or -7.5 < s < -4.5:
                put(x, y, "W")
            elif -9.5 <= s <= -7.5:
                put(x, y, "L")
    for y in range(H):                                # and a glint at the head of the wider streak
        for x in range(W):
            if visor(x, y) and ell(x, y, CX - 6.2, 16.6, 2.3, 1.6) <= 1.0:
                put(x, y, "w")

    out = [row[:] for row in g]                       # a dark edge wherever a shape meets what is behind it
    for y in range(H):
        for x in range(W):
            if g[y][x] == ".":
                continue
            for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + ax, y + ay                   # the frame's own edge is not an edge of the drawing
                if 0 <= nx < W and 0 <= ny < H and g[ny][nx] == ".":
                    out[y][x] = "o"
    for y in range(H):                                # and around the lens, inside the helmet
        for x in range(W):
            if visor(x, y):
                for ax, ay in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                    if not visor(x + ax, y + ay) and 0 <= x + ax < W and 0 <= y + ay < H:
                        out[y + ay][x + ax] = "o"
    return ["".join(r) for r in out]


def png(path, rows, scale=6):
    data = b""
    for row in rows:
        line = b""
        for ch in row:
            i = CH[ch]
            rgb = TONES[i - 1][1] or (8, 8, 11)
            line += bytes((rgb[0] * 255 // 31, rgb[1] * 255 // 31, rgb[2] * 255 // 31)) * scale
        data += (b"\x00" + line) * scale

    def chunk(tag, d):
        return struct.pack(">I", len(d)) + tag + d + struct.pack(">I", zlib.crc32(tag + d) & 0xFFFFFFFF)
    out = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W * scale, H * scale, 8, 2, 0, 0, 0))
    out += chunk(b"IDAT", zlib.compress(data, 6)) + chunk(b"IEND", b"")
    open(path, "wb").write(out)


def hexify(rows):
    """The art as life.c holds it: one character a pixel, the colour's own index as a hex digit, so that the unit
    turns a character into a colour with a subtraction instead of a table."""
    return ["".join("%X" % CH[c] for c in r) for r in rows]


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = draw()
    png(os.path.join(OUT, "portrait.png"), rows, 6 if len(sys.argv) < 2 else int(sys.argv[1]))
    print("/* legend: " + " ".join("%X=%s" % (CH[t[0]], t[0]) for t in TONES) + " */")
    for r in hexify(rows):
        print('    "%s",' % r)
    print("colours used:", "".join(sorted({c for r in rows for c in r})))
    print("the palette row, indices 2 to 15 (the GBA's five bits a channel; index 1 is the panel, at run time):")
    print("    " + ",\n    ".join(", ".join("0x%04X" % (t[1][0] | t[1][1] << 5 | t[1][2] << 10)
                                            for t in TONES[1:][i:i + 5]) for i in range(0, 14, 5)))


if __name__ == "__main__":
    main()
