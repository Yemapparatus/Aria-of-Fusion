#!/usr/bin/env python3
"""World-graph page spike: the page data a seed's links give, and a mock-up of the page drawn with our own tiles.

    python3 tools/spikes/world-map/world_map.py [LINKS_FILE] [--discovered N] [--here NODE]

Reads the seed's links (default crossings/links-world.json) through tools/world_links.py, builds the page data
(nodes, links, discovered-bit index, matrix cells) and draws a 240x160 mock-up of the page from a tileset defined in
this file (a 5x7 font and a few symbols drawn by hand here; no game graphics). It also reads, from the user's Aria
ROM, the map-tile metadata word of each transition room's map cell (numbers only) and counts the cells that carry
bits 14 and 15 of that table.

Outputs (build/world-map/): page.json (the data format the page reads), page-mock.png (1x), page-mock-x3.png,
page-mock-start.png (nothing discovered yet), stats.json (tile, palette and byte counts), aria_trooms.json.
Design: docs/design/port-world-map.md. No ROM bytes are written anywhere: addresses, counts and flags only.
"""
import argparse
import json
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import projconfig  # noqa: E402
import world_links as wl  # noqa: E402

OUT = os.path.join(ROOT, "build", "world-map")

# ---------------------------------------------------------------- nodes

CASTLE = [("Castle Corridor", "CC"), ("Chapel", "CH"), ("Study", "ST"), ("Dance Hall", "DH"),
          ("Inner Quarters", "IQ"), ("Floating Garden", "FG"), ("Clock Tower", "CT"),
          ("Underground Reservoir", "UR"), ("The Arena", "AR"), ("Top Floor", "TF"), ("Forbidden Area", "FA")]
STATION = [("Main Deck", "MD"), ("Sector 1 (SRX)", "S1"), ("Sector 2 (TRO)", "S2"), ("Sector 3 (PYR)", "S3"),
           ("Sector 4 (AQA)", "S4"), ("Sector 5 (ARC)", "S5"), ("Sector 6 (NOC)", "S6")]
NODES = [("aria:" + n, c, "castle") for n, c in CASTLE] + [("fusion:" + n, c, "station") for n, c in STATION]
NODE_ID = {n: i for i, (n, _, _) in enumerate(NODES)}
# Names for the info box, at most 13 characters (the box has 13 cells each side of the link arrow).
SHORT = ["CASTLE CORR.", "CHAPEL", "STUDY", "DANCE HALL", "INNER QUART.", "FLOAT.GARDEN", "CLOCK TOWER",
         "RESERVOIR", "THE ARENA", "TOP FLOOR", "FORBIDDEN", "MAIN DECK", "SECTOR 1 SRX", "SECTOR 2 TRO",
         "SECTOR 3 PYR", "SECTOR 4 AQA", "SECTOR 5 ARC", "SECTOR 6 NOC"]


def short_end(e):
    """A short label for one end, at most 13 characters (fits the info box)."""
    if e["engine"] == "aria":
        room = e["key"][1]
        return "%s %s" % ("T" + room, "EAST" if e["out"] == "right" else "WEST")
    area, room = e["key"][1], e["key"][2]
    code = STATION[area][1]
    kind = {"elevator": "LIFT", "tube": "TUBE", "passage": "DUCT"}[e["class"]]
    return "%s R%d %s" % (code, room, kind)


def build_page(links_file):
    raw = wl.load_raw(links_file)
    fc, ac = wl.connectors()
    world = wl.World(raw, fc, ac)
    with open(os.path.join(ROOT, links_file), encoding="utf-8") as f:
        links = json.load(f)["links"]
    seen, out = set(), []
    linked = set()
    for ln in links:
        x, y = world.end("exit", ln["exit"]), world.end("arrival", ln["arrival"])
        if not x or not y:
            continue
        linked.update([x["key"], y["key"]])
        k = frozenset([x["key"], y["key"]])
        if k in seen:
            continue
        seen.add(k)
        out.append({"kind": "seed", "a": x, "b": y, "a_area": x["area_from"], "b_area": y["area_from"]})
    # Vanilla boundaries the seed left alone (their ends are linked nowhere): Fusion end + partner, Aria room.
    for key, e in sorted(world.table.items()):
        if key in linked:
            continue
        if e["engine"] == "fusion":
            p = world.table.get(e["partner"])
            if not p or p["key"] in linked:
                continue
            k = frozenset([key, p["key"]])
        else:
            other = ("aria", key[1], "left" if key[2] == "right" else "right")
            if other in linked:
                continue
            p = world.table[other]
            k = frozenset([key, other])
        if k in seen:
            continue
        seen.add(k)
        out.append({"kind": "native", "a": e, "b": p, "a_area": e["area_from"], "b_area": p["area_from"],
                    "excluded": bool(e["excluded"] or p["excluded"])})
    page_links = []
    for bit, ln in enumerate(out):
        a, b = ln["a_area"], ln["b_area"]
        # Castle end first for a mixed link.
        if a.startswith("fusion:") and b.startswith("aria:"):
            ln["a"], ln["b"], a, b = ln["b"], ln["a"], b, a
        page_links.append({
            "bit": bit, "kind": ln["kind"], "excluded": ln.get("excluded", False),
            "a": {"node": NODE_ID[a], "end": "/".join(str(v) for v in ln["a"]["key"]), "label": short_end(ln["a"])},
            "b": {"node": NODE_ID[b], "end": "/".join(str(v) for v in ln["b"]["key"]), "label": short_end(ln["b"])},
        })
    return page_links


# ---------------------------------------------------------------- matrix layout (30 x 20 tiles)

COL0, ROW0, CELL_W = 4, 3, 3          # first link column (tiles), first castle row, tiles per cell
IN_COL = 7                            # the castle-internal column after the 7 station columns
IN_ROW = 11                           # the station-internal row after the 11 castle rows


def cells_for(link):
    """Matrix cells (row 0..11, col 0..7) that show this link."""
    a, b = link["a"]["node"], link["b"]["node"]
    na, nb = NODES[a][2], NODES[b][2]
    if na == "castle" and nb == "station":
        return [(a, b - 11)]
    if na == "castle":
        return sorted({(a, IN_COL), (b, IN_COL)})
    return sorted({(IN_ROW, a - 11), (IN_ROW, b - 11)})


# ---------------------------------------------------------------- tiles (our own drawing)

FONT = {
    "A": "0E 11 11 1F 11 11 11", "B": "1E 11 11 1E 11 11 1E", "C": "0E 11 10 10 10 11 0E",
    "D": "1E 11 11 11 11 11 1E", "E": "1F 10 10 1E 10 10 1F", "F": "1F 10 10 1E 10 10 10",
    "G": "0E 11 10 17 11 11 0F", "H": "11 11 11 1F 11 11 11", "I": "0E 04 04 04 04 04 0E",
    "J": "07 02 02 02 02 12 0C", "K": "11 12 14 18 14 12 11", "L": "10 10 10 10 10 10 1F",
    "M": "11 1B 15 15 11 11 11", "N": "11 11 19 15 13 11 11", "O": "0E 11 11 11 11 11 0E",
    "P": "1E 11 11 1E 10 10 10", "Q": "0E 11 11 11 15 12 0D", "R": "1E 11 11 1E 14 12 11",
    "S": "0F 10 10 0E 01 01 1E", "T": "1F 04 04 04 04 04 04", "U": "11 11 11 11 11 11 0E",
    "V": "11 11 11 11 11 0A 04", "W": "11 11 11 15 15 15 0A", "X": "11 11 0A 04 0A 11 11",
    "Y": "11 11 0A 04 04 04 04", "Z": "1F 01 02 04 08 10 1F",
    "0": "0E 11 13 15 19 11 0E", "1": "04 0C 04 04 04 04 0E", "2": "0E 11 01 02 04 08 1F",
    "3": "1F 02 04 02 01 11 0E", "4": "02 06 0A 12 1F 02 02", "5": "1F 10 1E 01 01 11 0E",
    "6": "06 08 10 1E 11 11 0E", "7": "1F 01 02 04 08 08 08", "8": "0E 11 11 0E 11 11 0E",
    "9": "0E 11 11 0F 01 02 0C", "-": "00 00 00 1F 00 00 00", "?": "0E 11 01 02 04 00 04",
    "/": "01 02 02 04 08 08 10", ".": "00 00 00 00 00 0C 0C", ":": "00 0C 0C 00 0C 0C 00",
    "(": "02 04 08 08 08 04 02", ")": "08 04 02 02 02 04 08",
}

# Colour indices inside a tile. 1 = text (its colour depends on the palette row), 2..7 fixed per page.
TEXT, PIP_SEEN, PIP_UNSEEN, PIP_NATIVE, FRAME, DOT, PIP_EXCL = 1, 2, 3, 4, 5, 6, 7


def glyph_tile(ch):
    rows = [int(h, 16) for h in FONT[ch].split()]
    t = [0] * 64
    for y, r in enumerate(rows):
        for x in range(5):
            if r & (1 << (4 - x)):
                t[y * 8 + 1 + x] = TEXT
    return tuple(t)


def shape_tile(rows, colour):
    t = [0] * 64
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c == "#":
                t[y * 8 + x] = colour
    return tuple(t)


DIAMOND = ["........", "...##...", "..####..", ".######.", ".######.", "..####..", "...##...", "........"]
RING = ["........", "...##...", "..#..#..", ".#....#.", ".#....#.", "..#..#..", "...##...", "........"]
SQUARE = ["........", "........", "..####..", "..####..", "..####..", "..####..", "........", "........"]
CROSS = ["........", ".#....#.", "..#..#..", "...##...", "...##...", "..#..#..", ".#....#.", "........"]
GRIDDOT = ["........", "........", "........", "...##...", "...##...", "........", "........", "........"]
PLUS = ["........", "...##...", "...##...", ".######.", ".######.", "...##...", "...##...", "........"]
H_LINE = ["........", "........", "........", "########", "........", "........", "........", "........"]
V_LINE = ["...#...."] * 8
CORNER_TL = ["........", "........", "........", "...#####", "...#....", "...#....", "...#....", "...#...."]
CORNER_TR = ["........", "........", "........", "####....", "...#....", "...#....", "...#....", "...#...."]
CORNER_BL = ["...#....", "...#....", "...#....", "...#####", "........", "........", "........", "........"]
CORNER_BR = ["...#....", "...#....", "...#....", "####....", "........", "........", "........", "........"]
LINKARROW = ["........", "........", "..#..#..", ".##..##.", "########", ".##..##.", "..#..#..", "........"]

SYMBOLS = {"seen": (DIAMOND, PIP_SEEN), "unseen": (RING, PIP_UNSEEN), "native": (SQUARE, PIP_NATIVE),
           "excluded": (CROSS, PIP_EXCL), "dot": (GRIDDOT, DOT), "more": (PLUS, TEXT), "h": (H_LINE, FRAME),
           "v": (V_LINE, FRAME), "tl": (CORNER_TL, FRAME), "tr": (CORNER_TR, FRAME), "bl": (CORNER_BL, FRAME),
           "br": (CORNER_BR, FRAME), "link": (LINKARROW, TEXT)}

# BGR555-friendly 8-bit RGB. Row 0 normal, row 1 castle, row 2 station, row 3 highlight (current node / cursor).
BASE = {0: (16, 16, 40), PIP_SEEN: (248, 200, 64), PIP_UNSEEN: (120, 120, 152), PIP_NATIVE: (96, 136, 176),
        FRAME: (88, 96, 168), DOT: (48, 48, 88), PIP_EXCL: (176, 64, 64)}
TEXT_COLOURS = [(240, 240, 248), (232, 112, 136), (96, 216, 208), (255, 240, 96)]
OBJ_CURSOR = (255, 255, 255)


def palette_rows():
    rows = []
    for tc in TEXT_COLOURS:
        r = [(0, 0, 0)] * 16
        for i, c in BASE.items():
            r[i] = c
        r[TEXT] = tc
        rows.append(r)
    return rows


class Page:
    def __init__(self):
        self.map = [[("blank", 0)] * 30 for _ in range(20)]

    def put(self, x, y, tile, pal=0):
        if 0 <= x < 30 and 0 <= y < 20:
            self.map[y][x] = (tile, pal)

    def text(self, x, y, s, pal=0):
        for i, ch in enumerate(s.upper()):
            self.put(x + i, y, "blank" if ch == " " else "g" + ch, pal)


def draw(page_links, discovered, here, cursor):
    p = Page()
    seen_n = sum(1 for l in page_links if l["bit"] in discovered or l["kind"] == "native")
    p.text(1, 0, "WORLD LINKS", 0)
    p.text(22, 0, "%2d/%2d" % (seen_n, len(page_links)), 0)
    # frame line under the title
    for x in range(30):
        p.put(x, 1, "h")
    # column headers
    for j, (_, code, _) in enumerate(NODES[11:]):
        p.text(COL0 + CELL_W * j + 1, 2, code, 3 if NODE_ID[NODES[11 + j][0]] == here else 2)
    p.text(COL0 + CELL_W * IN_COL + 1, 2, "IN", 1)
    # row headers and the empty grid
    for i in range(12):
        if i < 11:
            p.text(1, ROW0 + i, NODES[i][1], 3 if i == here else 1)
        else:
            p.text(1, ROW0 + i, "IN", 2)
        for j in range(8):
            if i == IN_ROW and j == IN_COL:
                continue
            p.put(COL0 + CELL_W * j + 1, ROW0 + i, "dot")
    # links
    fill = {}
    for l in page_links:
        for c in cells_for(l):
            fill.setdefault(c, []).append(l)
    for (i, j), ls in fill.items():
        ls = sorted(ls, key=lambda l: l["bit"])
        x0, y = COL0 + CELL_W * j, ROW0 + i
        slots = [x0 + 1] if len(ls) == 1 else [x0, x0 + 1, x0 + 2][:len(ls)] if len(ls) <= 3 else [x0, x0 + 1, x0 + 2]
        for k, x in enumerate(slots):
            if len(ls) > 3 and k == 2:
                p.put(x, y, "more")
                continue
            l = ls[k]
            sym = ("excluded" if l["excluded"] else "native") if l["kind"] == "native" else \
                ("seen" if l["bit"] in discovered else "unseen")
            p.put(x, y, sym)
        if len(ls) == 1:
            p.put(x0 + 1, y, p.map[y][x0 + 1][0])
    # info box rows 15..19
    p.put(0, 15, "tl"); p.put(29, 15, "tr"); p.put(0, 19, "bl"); p.put(29, 19, "br")
    for x in range(1, 29):
        p.put(x, 15, "h"); p.put(x, 19, "h")
    for y in range(16, 19):
        p.put(0, y, "v"); p.put(29, y, "v")
    ci, cj = cursor
    ls = sorted(fill.get((ci, cj), []), key=lambda l: l["bit"])
    left = SHORT[ci] if ci < 11 else "STATION"
    right = SHORT[11 + cj] if cj < 7 else "CASTLE"
    p.text(1, 16, left[:12], 1 if ci < 11 else 2)
    p.put(14, 16, "link")
    p.text(16, 16, right[:13], 2 if cj < 7 else 1)
    for k, l in enumerate(ls[:2]):
        if l["kind"] == "seed" and l["bit"] not in discovered:
            p.text(1, 17 + k, "?  NOT YET CROSSED", 0)
        else:
            p.text(1, 17 + k, l["a"]["label"][:12], 1 if NODES[l["a"]["node"]][2] == "castle" else 2)
            p.put(14, 17 + k, "link")
            p.text(16, 17 + k, l["b"]["label"][:13], 2 if NODES[l["b"]["node"]][2] == "station" else 1)
    return p, (COL0 + CELL_W * cj, ROW0 + ci)


def tileset(p):
    """Unique tiles the page uses (palette row does not make a new tile)."""
    tiles = {"blank": tuple([0] * 64)}
    for ch in FONT:
        tiles["g" + ch] = glyph_tile(ch)
    for name, (rows, col) in SYMBOLS.items():
        tiles[name] = shape_tile(rows, col)
    used = sorted({t for row in p.map for t, _ in row})
    return tiles, used


def render(p, tiles, cursor_xy, scale=1):
    pal = palette_rows()
    w, h = 240, 160
    px = [[pal[0][0]] * w for _ in range(h)]
    for ty in range(20):
        for tx in range(30):
            name, row = p.map[ty][tx]
            t = tiles[name]
            for i, c in enumerate(t):
                if c:
                    px[ty * 8 + i // 8][tx * 8 + i % 8] = pal[row][c]
    if cursor_xy:
        cx, cy = cursor_xy[0] * 8 - 1, cursor_xy[1] * 8 - 1   # a 26x10 OBJ outline (one 32x16 sprite)
        for x in range(cx, cx + 26):
            for y in (cy, cy + 9):
                if 0 <= x < w and 0 <= y < h:
                    px[y][x] = OBJ_CURSOR
        for y in range(cy, cy + 10):
            for x in (cx, cx + 25):
                if 0 <= x < w and 0 <= y < h:
                    px[y][x] = OBJ_CURSOR
    if scale > 1:
        px = [[c for c in row for _ in range(scale)] for row in px for _ in range(scale)]
    return px


def write_png(path, px):
    h, w = len(px), len(px[0])
    raw = b"".join(b"\x00" + bytes(v for c in row for v in c) for row in px)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- Aria transition-room map cells

def aria_trooms():
    """The map-tile metadata word at each transition room's map cell, and table-wide counts of bits 14 and 15."""
    cfg = projconfig.load()
    with open(projconfig.path(cfg, "ARIA_ROM"), "rb") as f:
        rom = f.read()
    base = 0x116650   # MapTileMetadata, vanilla 0x08116650 (64 x 40 u16, 0xFFFF = empty); diamondsoul jbx.md
    word = lambda x, y: struct.unpack_from("<H", rom, base + 2 * (y * 64 + x))[0]  # noqa: E731
    _, ac = wl.connectors()
    rows = []
    for t in ac["transition_rooms"]:
        x, y = t["map_xy"]
        v = word(x, y)
        rows.append({"room": t["room"], "map_xy": [x, y], "empty": v == 0xFFFF, "bit15": bool(v & 0x8000),
                     "bit14": bool(v & 0x4000), "reveal_group": (v >> 6) & 0xF})
    counts = {"cells": 0, "bit14": 0, "bit15": 0}
    for y in range(40):
        for x in range(64):
            v = word(x, y)
            if v == 0xFFFF:
                continue
            counts["cells"] += 1
            counts["bit14"] += bool(v & 0x4000)
            counts["bit15"] += bool(v & 0x8000)
    return {"transition_rooms": rows, "table_counts": counts}


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("links", nargs="?", default=os.path.relpath(wl.WORLD_LINKS, ROOT))
    ap.add_argument("--discovered", type=int, default=9, help="mock-up: the first N seed links count as crossed")
    ap.add_argument("--here", default="CC", help="mock-up: node code of the hero's current area")
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    links = build_page(a.links)
    here = next(i for i, n in enumerate(NODES) if n[1] == a.here)
    seed_bits = [l["bit"] for l in links if l["kind"] == "seed"]
    disc = set(seed_bits[:a.discovered])
    # Put the cursor on the first cell of the current row that holds a discovered link.
    cur = next(((c[0], c[1]) for l in links if l["bit"] in disc for c in cells_for(l) if c[0] == here),
               (here if here < 11 else IN_ROW, 0))
    p, cxy = draw(links, disc, here, cur)
    tiles, used = tileset(p)
    write_png(os.path.join(OUT, "page-mock.png"), render(p, tiles, cxy))
    write_png(os.path.join(OUT, "page-mock-x3.png"), render(p, tiles, cxy, 3))
    p0, cxy0 = draw(links, set(), here, (here, 0))
    write_png(os.path.join(OUT, "page-mock-start.png"), render(p0, tiles, cxy0, 3))
    page = {
        "format": "aof-world-page/1",
        "comment": "Data the world-graph page reads (docs/design/port-world-map.md). Generated from %s." % a.links,
        "nodes": [{"id": i, "world": w, "name": n.split(":", 1)[1], "short": SHORT[i], "code": c} for i, (n, c, w) in enumerate(NODES)],
        "links": links,
        "matrix": {"cols": [n[1] for n in NODES[11:]] + ["IN"], "rows": [n[1] for n in NODES[:11]] + ["IN"],
                   "cells": [{"bit": l["bit"], "cells": cells_for(l)} for l in links]},
        "discovered_bytes": (len(links) + 7) // 8,
    }
    with open(os.path.join(OUT, "page.json"), "w", encoding="utf-8") as f:
        json.dump(page, f, indent=1)
    mult = {}
    for l in links:
        for c in cells_for(l):
            mult[tuple(c)] = mult.get(tuple(c), 0) + 1
    stats = {
        "links": len(links), "seed_links": len(seed_bits), "native_links": len(links) - len(seed_bits),
        "max_links_in_one_cell": max(mult.values()),
        "tiles_defined": len(tiles), "tiles_used_by_this_page": len(used),
        "tile_bytes_4bpp_defined": 32 * len(tiles), "bg_palette_rows": len(TEXT_COLOURS),
        "colours_per_row_used": 1 + 1 + len(BASE) - 1, "obj_tiles_cursor": "one 32x16 sprite (8 tiles)",
        "tilemap_bytes": 32 * 20 * 2,
    }
    with open(os.path.join(OUT, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=1)
    tr = aria_trooms()
    with open(os.path.join(OUT, "aria_trooms.json"), "w", encoding="utf-8") as f:
        json.dump(tr, f, indent=1)
    print(json.dumps(stats))
    print(json.dumps(tr["table_counts"]), sum(r["bit14"] or r["bit15"] for r in tr["transition_rooms"]),
          "transition-room cells with bit 14/15;", sum(r["empty"] for r in tr["transition_rooms"]), "empty")
    for r in tr["transition_rooms"]:
        print("  T", r["room"], r["map_xy"], "group", r["reveal_group"])


if __name__ == "__main__":
    main(sys.argv[1:])
