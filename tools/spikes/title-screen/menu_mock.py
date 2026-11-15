#!/usr/bin/env python3
"""title-screen spike: the kernel's file menu over the lead's art, as the GBA would draw it (a mock-up to agree a
look before building it; the screen's own text, rows and choices are the ones src/kernel/front.c draws today, so
the checks that read the screen keep their contract).

Layers, as the hardware would stack them:
  BG1  the art (8bpp, its palette dimmed: every colour scaled by DIM, which is a palette write, not a blend)
  BG2  the panels: 8x8 frame tiles, alpha-blended over BG1 (BLDCNT 1st target BG2, 2nd BG1; EVA/EVB below)
  BG0  the text: the kernel's own 5x7 font (src/kernel/font.c) made bold (each row OR-ed with itself shifted one
       pixel) with a one-pixel shadow down and right, in a two-colour gradient (top four rows, bottom three)

    python3 tools/spikes/title-screen/menu_mock.py ART [state]     state: actions (default), hero, confirm, empty
writes build/title-screen/menu-<state>-x3.png.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import convert as CV  # noqa: E402

ROOT = CV.ROOT
DIM = 0.30
EVA, EVB = 12, 5
PRESS_BOX = (80, 134, 162, 153)   # x0, y0, x1, y1 (exclusive) of the art's PRESS START at 240 x 160
FILL = (3, 1, 8)                  # the panel's colour (5-bit), blended over the art
EDGE_HI, EDGE_LO = (24, 28, 31), (9, 12, 20)   # silver-cyan bevel, after the art's METROID lettering
TEXT = {"text": ((31, 31, 31), (22, 22, 30)),       # white over lavender
        "sel": ((31, 30, 8), (31, 17, 2)),          # the art's PRESS START: gold over orange
        "dim": ((21, 20, 27), (17, 16, 24))}
SHADOW = (1, 0, 4)


def font():
    src = open(os.path.join(ROOT, "src", "kernel", "font.c")).read()
    glyphs = {}
    for m in re.finditer(r"\['(\\?.)' - 32\] = G\(([^)]*)\)", src):
        ch = m.group(1)[-1]
        rows = re.findall(r'"([.#]{5})"', m.group(2))
        glyphs[ch] = [[c == "#" for c in r] for r in rows]
    return glyphs


def glyph_px(g):
    """8x8: ink (1 top, 2 bottom) in columns 1-6 (bold), shadow 3 one down and right."""
    ink = [[False] * 8 for _ in range(8)]
    for y, row in enumerate(g):
        for x, on in enumerate(row):
            if on:
                ink[y][x + 1] = ink[y][x + 2] = True
    px = [[0] * 8 for _ in range(8)]
    for y in range(8):
        for x in range(8):
            if ink[y][x]:
                px[y][x] = 1 if y < 4 else 2
            elif y > 0 and x > 0 and ink[y - 1][x - 1]:
                px[y][x] = 3
    return px


def blend(a, b):
    return tuple(min(31, (a[i] * EVA + b[i] * EVB) >> 4) for i in range(3))


def render(art, state):
    src, _, _ = CV.load_scaled(art)
    c15 = CV.to15(src, False)
    hist = {}
    for row in c15:
        for c in row:
            hist[c] = hist.get(c, 0) + 1
    pal = CV.kmeans(hist, CV.median_cut(hist, 192))
    near = {c: min(pal, key=lambda p: CV.dist(c, p)) for c in hist}
    q = [[near[c] for c in row] for row in c15]
    if state != "title":
        x0, y0, x1, y1 = PRESS_BOX
        edge = [row[:] for row in q]
        for x in range(x0, x1):            # the mean of a vertical and a horizontal blend across the box
            for y in range(y0, y1):
                tv, th = (y - y0 + 1) / (y1 - y0 + 1), (x - x0 + 1) / (x1 - x0 + 1)
                a, b, l, r = edge[y0 - 1][x], edge[y1][x], edge[y][x0 - 1], edge[y][x1]
                c = tuple(round(((a[i] + (b[i] - a[i]) * tv) + (l[i] + (r[i] - l[i]) * th)) / 2) for i in range(3))
                q[y][x] = min(pal, key=lambda p: CV.dist(c, p))
    if state == "title" or state == "title-off":
        CV.write_png(os.path.join(CV.OUT, "%s-x3.png" % state), [[CV.rgb8(c) for c in r] for r in q], 3)
        return
    scr = [[tuple(int(v * DIM + 0.5) for v in c) for c in row] for row in q]

    def panel(X0, Y0, X1, Y1):            # pixels, inclusive (the panel layer scrolls 4 px off the text's grid)
        for y in range(Y0, Y1 + 1):
            for x in range(X0, X1 + 1):
                edge = x in (X0, X1) or y in (Y0, Y1)
                corner = (x in (X0, X1)) and (y in (Y0, Y1))
                if corner:
                    continue
                if edge:
                    scr[y][x] = EDGE_HI if (y == Y0 or x == X0) else EDGE_LO
                elif x in (X0 + 1, X1 - 1) or y in (Y0 + 1, Y1 - 1):
                    scr[y][x] = blend(EDGE_LO, scr[y][x])
                else:
                    scr[y][x] = blend(FILL, scr[y][x])

    F = font()

    def put(cx, cy, s, kind):
        top, bot = TEXT[kind]
        for i, ch in enumerate(s):
            g = F.get(ch)
            if not g:
                continue
            for y, row in enumerate(glyph_px(g)):
                for x, v in enumerate(row):
                    if v:
                        scr[cy * 8 + y][(cx + i) * 8 + x] = top if v == 1 else bot if v == 2 else SHADOW

    put(8, 1, "ARIA OF FUSION", "sel")
    panel(12, 28, 227, 58)
    panel(12, 61, 227, 91)
    files = [("SAMUS", "SAVED IN THE CASTLE", 3), (None, "EMPTY", None)]
    if state == "empty":
        files[0] = (None, "EMPTY", None)
    for f, (hero, summ, saves) in enumerate(files):
        y, here = 4 + 4 * f, f == 0
        put(2, y, ">" if here else " ", "sel")
        put(4, y, "FILE %d" % (f + 1), "sel" if here else "text")
        if hero:
            put(12, y, hero, "text" if here else "dim")
        put(6, y + 1, summ, "text" if here else "dim")
        if saves is not None:
            put(6, y + 2, "SAVES", "dim")
            put(12, y + 2, str(saves), "dim")
    if state in ("actions", "hero", "confirm"):
        panel(28, 99, 211, 140)
    if state == "actions":
        for i, a in enumerate(("CONTINUE", "NEW", "ERASE")):
            put(4, 13 + i, ">" if i == 0 else " ", "sel")
            put(6, 13 + i, a, "sel" if i == 0 else "text")
    elif state == "hero":
        put(4, 13, "WHICH HERO?", "text")
        for i, h in enumerate(("SAMUS", "SOMA")):
            put(4, 14 + i, ">" if i == 0 else " ", "sel")
            put(6, 14 + i, h, "sel" if i == 0 else "text")
    elif state == "confirm":
        put(4, 13, "ERASE FILE 1?", "text")
        put(4, 14, "ITS ADVENTURE WILL BE LOST", "dim")
        put(6, 16, ">", "sel")
        put(8, 16, "NO", "sel")
        put(15, 16, "YES", "text")
    put(4, 19, "A: CHOOSE" if state == "empty" else "A: CHOOSE    B: BACK", "dim")
    out = os.path.join(CV.OUT, "menu-%s-x3.png" % state)
    CV.write_png(out, [[CV.rgb8(c) for c in r] for r in scr], 3)
    print(out)


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "actions")
