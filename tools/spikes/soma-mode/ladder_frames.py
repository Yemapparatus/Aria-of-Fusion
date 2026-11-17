#!/usr/bin/env python3
"""soma-mode spike (research only): Soma's animations as Aria lists them, drawn offline from the user's Aria ROM, to
choose a borrowed pose for climbing the station's ladders (docs/design/m8-soma-mode.md 28; the lead's decision 6: "a
borrowed pose of his", he has no climbing frames in Aria). For each animation of the list (vanilla 0x08639660) its
frames in order, each frame cut from his graphics pages (0x081604A8, stride 0x2004, four 64 x 64 frames a page, as
src/soma/soma_gfx.c frame_src reads them) and coloured with his palette (0x082097D8). Writes
build/soma-mode/ladder/anim-NNN.png (the frames of one animation side by side, 3x, a grey line at the feet's row) and
anims.json (each animation's entries: frame, duration). Nothing of the ROM is written outside build/.

    python3 tools/spikes/soma-mode/ladder_frames.py [FIRST LAST]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
import projconfig  # noqa: E402
from zoom import write_png  # noqa: E402

LIST, PAGES, PAL = 0x08639660, 0x081604A8, 0x082097D8
FEET_DROP = 15      # soma_gfx.c: his feet are 64 - 2 - 15 = 47 px below the frame's top (y + 2 - 64 + 15)


def u16(b, a):
    return b[a] | b[a + 1] << 8


def u32(b, a):
    return int.from_bytes(b[a:a + 4], "little")


def frame_pixels(rom, n):
    """64 x 64 colour indices of frame n (8 rows of 8 tiles, 4bpp)."""
    base = PAGES - 0x08000000 + (n >> 2) * 0x2004 + 4 + (n & 1) * 0x100 + ((n >> 1) & 1) * 0x1000
    px = [[0] * 64 for _ in range(64)]
    for r in range(8):
        for c in range(8):
            t = base + r * 0x200 + c * 0x20
            for y in range(8):
                for x in range(8):
                    v = rom[t + y * 4 + x // 2]
                    px[r * 8 + y][c * 8 + x] = (v >> 4) if x & 1 else (v & 15)
    return px


def main():
    cfg = projconfig.load()
    rom = open(projconfig.path(cfg, "ARIA_ROM"), "rb").read()
    first, last = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 200)
    out = os.path.join(ROOT, "build", "soma-mode", "ladder")
    os.makedirs(out, exist_ok=True)
    pal = []
    for i in range(16):
        c = u16(rom, PAL - 0x08000000 + 2 * i)
        pal.append(bytes((((c >> s) & 31) * 255 // 31) for s in (0, 5, 10)))
    anims = {}
    for a in range(first, last + 1):
        p = u32(rom, LIST - 0x08000000 + 4 * a)
        if not 0x08000000 <= p < 0x08800000:
            break
        q = p - 0x08000000
        n = u16(rom, q)
        if n == 0 or n > 64:
            anims[a] = []
            continue
        ents = [(rom[q + 4 + 4 * e], rom[q + 5 + 4 * e]) for e in range(n)]
        anims[a] = ents
        s, cells = 3, []
        for f, _ in ents:
            if f >= 37 * 4:
                cells.append(None)
                continue
            cells.append(frame_pixels(rom, f))
        W = 64 * s * len(cells) + 4 * (len(cells) - 1)
        rows = []
        for y in range(64):
            line = b""
            for k, c in enumerate(cells):
                for x in range(64):
                    v = c[y][x] if c else 0
                    if v:
                        col = pal[v]
                    elif y == 64 - 2 - FEET_DROP:
                        col = b"\x80\x80\x80"
                    else:
                        col = b"\x20\x40\x40"
                    line += col * s
                if k < len(cells) - 1:
                    line += b"\xff\x00\xff" * 4
            rows += [line] * s
        write_png(os.path.join(out, "anim-%03d.png" % a), W, 64 * s, rows)
    json.dump(anims, open(os.path.join(out, "anims.json"), "w"), indent=0)
    print(len(anims), "animations;", ", ".join("%d:%d" % (a, len(e)) for a, e in anims.items()))


if __name__ == "__main__":
    main()
