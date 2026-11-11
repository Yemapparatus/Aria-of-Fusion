"""Spike helper (soma-hero): a contact sheet of crops around the hero, 3x, stdlib only.
    python3 tools/spikes/soma-hero/sheet.py OUT.png W H COLS IN.png[:cx,cy] ...   (crop W x H centred on cx,cy;
    default centre is the screen centre)
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "soma-gfx"))
from zoom import read_png, write_png  # noqa: E402


def main(out, cw, ch, cols, *ins):
    cw, ch, cols, s = int(cw), int(ch), int(cols), 3
    tiles = []
    for spec in ins:
        p, _, c = spec.partition(":")
        w, h, rows = read_png(p)
        cx, cy = map(int, c.split(",")) if c else (w // 2, h // 2)
        x0, y0 = max(0, min(w - cw, cx - cw // 2)), max(0, min(h - ch, cy - ch // 2))
        tiles.append([b"".join(rows[y][x * 3:x * 3 + 3] * s for x in range(x0, x0 + cw)) for y in range(y0, y0 + ch)])
    nrows = (len(tiles) + cols - 1) // cols
    W, gap = cw * s * cols + 2 * (cols - 1), b"\xff\x00\xff"
    outrows = []
    for r in range(nrows):
        for y in range(ch):
            line = b""
            for c in range(cols):
                i = r * cols + c
                line += (tiles[i][y] if i < len(tiles) else b"\0" * cw * s * 3) + (gap * 2 if c < cols - 1 else b"")
            outrows += [line] * s
        if r < nrows - 1:
            outrows += [gap * W] * 2
    write_png(out, W, len(outrows), outrows)


if __name__ == "__main__":
    main(*sys.argv[1:])
