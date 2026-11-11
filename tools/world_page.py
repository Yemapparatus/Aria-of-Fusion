#!/usr/bin/env python3
"""World page: the ROM form of the shared world-links page, and a host renderer that draws it as the GBA would.

    python3 tools/world_page.py build [LINKS_FILE] [--out DIR]            blob, C header and page.json
    python3 tools/world_page.py render [LINKS_FILE] [--out DIR] [--cursor ROW,COL] [--here NODE]
                                       [--discovered all|none|N|b0,b1,...] [--scale K] [--name NAME]

LINKS_FILE is any file tools/world_links.py accepts (default crossings/links-world.json). Outputs go to
build/world-page/ by default: world_page.bin (the ROM form), world_page.h (the same bytes as a C array plus the
offsets), page.json (the page links, readable) and PNGs from `render`.

The tiles are drawn in this file (a 5x7 font and a few symbols, 4bpp); no game graphics. Design:
docs/design/port-world-map.md (the page) and docs/design/m2-world-page.md (this format and the kernel steps).

The renderer works only from the blob bytes: it runs the same steps the kernel routine must run (wm_draw) on a copy
of the tilemap, then draws BG and the cursor OBJ pixel by pixel with GBA colour rules (palette index 0 transparent,
BGR555 expanded by << 3).
"""
import argparse
import json
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "build", "world-page")

VERSION = 1
MAX_LINKS = 64            # 8 discovered bytes in the shared block (port-world-map 2)
STR_LEN = 16              # bytes per string: up to 15 tile indices, then the palette row
BOX_CHARS = 13            # visible characters of an end label each side of the arrow
NO_DBIT = 0xFF            # a native link: no discovered bit, always shown
POS_NONE = 0xFFFF
POS_NOPIP = 0x8000        # bit 15 of a position: link held under the cell's "+", no pip of its own

# ---------------------------------------------------------------- nodes and layout

CASTLE = [("Castle Corridor", "CC"), ("Chapel", "CH"), ("Study", "ST"), ("Dance Hall", "DH"),
          ("Inner Quarters", "IQ"), ("Floating Garden", "FG"), ("Clock Tower", "CT"),
          ("Underground Reservoir", "UR"), ("The Arena", "AR"), ("Top Floor", "TF"), ("Forbidden Area", "FA")]
STATION = [("Main Deck", "MD"), ("Sector 1 (SRX)", "S1"), ("Sector 2 (TRO)", "S2"), ("Sector 3 (PYR)", "S3"),
           ("Sector 4 (AQA)", "S4"), ("Sector 5 (ARC)", "S5"), ("Sector 6 (NOC)", "S6")]
NODES = [("aria:" + n, c, "castle") for n, c in CASTLE] + [("fusion:" + n, c, "station") for n, c in STATION]
NODE_ID = {n: i for i, (n, _, _) in enumerate(NODES)}
N_CASTLE, N_STATION = len(CASTLE), len(STATION)
SHORT = ["CASTLE CORR.", "CHAPEL", "STUDY", "DANCE HALL", "INNER QUART.", "FLOAT.GARDEN", "CLOCK TOWER",
         "RESERVOIR", "THE ARENA", "TOP FLOOR", "FORBIDDEN", "MAIN DECK", "SECTOR 1 SRX", "SECTOR 2 TRO",
         "SECTOR 3 PYR", "SECTOR 4 AQA", "SECTOR 5 ARC", "SECTOR 6 NOC"]
S_STATION, S_CASTLE, S_UNSEEN = 18, 19, 20          # fixed strings after the 18 node names
N_FIXED_STR = 21

COL0, ROW0, CELL_W = 4, 3, 3          # first link column (tiles), first castle row, tiles per cell
IN_COL, IN_ROW = N_STATION, N_CASTLE  # the castle-internal column, the station-internal row
COUNTER_X, COUNTER_Y = 22, 0          # "nn/NN"
BOX_Y = 16                            # first text line of the info box
ARROW_X, RIGHT_X = 14, 16
MAP_W, MAP_H = 32, 20                 # tilemap entries (a 32x32 screen block's first 20 rows)

# Palette rows (relative): 0 normal text, 1 castle, 2 station, 3 highlight.
PAL_NORMAL, PAL_CASTLE, PAL_STATION, PAL_HI = 0, 1, 2, 3

# ---------------------------------------------------------------- tiles (our own drawing)

CHARSET = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-?/.:()"   # tile index = position; space = tile 0 (blank)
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
# Colour indices inside a tile. 1 = text (its colour depends on the palette row), 2..7 fixed in every row.
TEXT, PIP_SEEN, PIP_UNSEEN, PIP_NATIVE, FRAME, DOT, PIP_EXCL = 1, 2, 3, 4, 5, 6, 7

SYMBOL_ROWS = {
    "seen": (["........", "...##...", "..####..", ".######.", ".######.", "..####..", "...##...", "........"], PIP_SEEN),
    "unseen": (["........", "...##...", "..#..#..", ".#....#.", ".#....#.", "..#..#..", "...##...", "........"],
               PIP_UNSEEN),
    "native": (["........", "........", "..####..", "..####..", "..####..", "..####..", "........", "........"],
               PIP_NATIVE),
    "excluded": (["........", ".#....#.", "..#..#..", "...##...", "...##...", "..#..#..", ".#....#.", "........"],
                 PIP_EXCL),
    "dot": (["........", "........", "........", "...##...", "...##...", "........", "........", "........"], DOT),
    "more": (["........", "...##...", "...##...", ".######.", ".######.", "...##...", "...##...", "........"], TEXT),
    "h": (["........", "........", "........", "########", "........", "........", "........", "........"], FRAME),
    "v": (["...#...."] * 8, FRAME),
    "tl": (["........", "........", "........", "...#####", "...#....", "...#....", "...#....", "...#...."], FRAME),
    "tr": (["........", "........", "........", "####....", "...#....", "...#....", "...#....", "...#...."], FRAME),
    "bl": (["...#....", "...#....", "...#....", "...#####", "........", "........", "........", "........"], FRAME),
    "br": (["...#....", "...#....", "...#....", "####....", "........", "........", "........", "........"], FRAME),
    "link": (["........", "........", "..#..#..", ".##..##.", "########", ".##..##.", "..#..#..", "........"], TEXT),
}
SYMBOLS = list(SYMBOL_ROWS)
T = {name: len(CHARSET) + i for i, name in enumerate(SYMBOLS)}      # symbol tile indices
N_TILES = len(CHARSET) + len(SYMBOLS)                                # 44 + 13 = 57

BASE_COLOURS = {0: (16, 16, 40), PIP_SEEN: (248, 200, 64), PIP_UNSEEN: (120, 120, 152), PIP_NATIVE: (96, 136, 176),
                FRAME: (88, 96, 168), DOT: (48, 48, 88), PIP_EXCL: (176, 64, 64)}
TEXT_COLOURS = [(240, 240, 248), (232, 112, 136), (96, 216, 208), (255, 240, 96)]
CURSOR_COLOUR = (255, 255, 255)
CURSOR_W, CURSOR_H = 26, 10           # outline inside one 32x16 OBJ (8 tiles, 1D mapping)


def tile_pixels(i):
    """64 colour indices for tile i."""
    t = [0] * 64
    if 0 < i < len(CHARSET):
        rows = [int(h, 16) for h in FONT[CHARSET[i]].split()]
        for y, r in enumerate(rows):
            for x in range(5):
                if r & (1 << (4 - x)):
                    t[y * 8 + 1 + x] = TEXT
    elif i >= len(CHARSET):
        rows, colour = SYMBOL_ROWS[SYMBOLS[i - len(CHARSET)]]
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                if c == "#":
                    t[y * 8 + x] = colour
    return t


def pack4(px):
    """64 indices -> 32 bytes GBA 4bpp (low nibble = left pixel)."""
    return bytes(px[k] | (px[k + 1] << 4) for k in range(0, 64, 2))


def unpack4(b):
    out = []
    for v in b:
        out += [v & 15, v >> 4]
    return out


def bgr555(rgb):
    r, g, b = (c >> 3 for c in rgb)
    return r | (g << 5) | (b << 10)


def rgb(c):
    return ((c & 31) << 3, ((c >> 5) & 31) << 3, ((c >> 10) & 31) << 3)


def cursor_tiles():
    """8 tiles of a 32x16 OBJ in 1D order (top row tiles 0-3, bottom row 4-7): a 26x10 outline at (0,0)."""
    img = [[0] * 32 for _ in range(16)]
    for x in range(CURSOR_W):
        img[0][x] = img[CURSOR_H - 1][x] = 1
    for y in range(CURSOR_H):
        img[y][0] = img[y][CURSOR_W - 1] = 1
    out = b""
    for ty in range(2):
        for tx in range(4):
            out += pack4([img[ty * 8 + y][tx * 8 + x] for y in range(8) for x in range(8)])
    return out


def encode(s, pal):
    s = s.upper()
    if len(s) > STR_LEN - 1:
        raise ValueError("string too long for the page: %r" % s)
    bad = [c for c in s if c not in CHARSET]
    if bad:
        raise ValueError("characters not in the page font: %r in %r" % (bad, s))
    return bytes(CHARSET.index(c) for c in s) + bytes(STR_LEN - 1 - len(s)) + bytes([pal])


# ---------------------------------------------------------------- page links from a links file

def short_end(e):
    """A short label for one boundary end, at most 13 characters."""
    if e["engine"] == "aria":
        return "T%s %s" % (e["key"][1], "EAST" if e["out"] == "right" else "WEST")
    area, room = e["key"][1], e["key"][2]
    kind = {"elevator": "LIFT", "tube": "TUBE", "passage": "DUCT"}.get(e["class"], "DOOR")
    return "%s R%d %s" % (STATION[area][1], room, kind)


def page_links_from_file(links_file):
    """The page's links: the seed's links (one per coupled pair) and the vanilla boundaries it left alone."""
    sys.path.insert(0, HERE)
    import world_links as wl
    rel = os.path.relpath(os.path.abspath(links_file), ROOT)
    raw = wl.load_raw(rel)
    fc, ac = wl.connectors()
    world = wl.World(raw, fc, ac)
    links = raw["links"].get("links", [])
    seen, out, linked = set(), [], set()
    for ln in links:
        x, y = world.end("exit", ln["exit"]), world.end("arrival", ln["arrival"])
        if not x or not y:
            continue
        linked.update([x["key"], y["key"]])
        k = frozenset([x["key"], y["key"]])
        if k in seen:
            continue
        seen.add(k)
        out.append(("seed", False, x, y))
    for key, e in sorted(world.table.items()):
        if key in linked:
            continue
        if e["engine"] == "fusion":
            p = world.table.get(e["partner"])
            if not p or p["key"] in linked:
                continue
        else:
            other = ("aria", key[1], "left" if key[2] == "right" else "right")
            if other in linked or other not in world.table:
                continue
            p = world.table[other]
        k = frozenset([key, p["key"]])
        if k in seen:
            continue
        seen.add(k)
        out.append(("native", bool(e["excluded"] or p["excluded"]), e, p))
    result = []
    for kind, excl, x, y in out:
        a, b = x["area_from"], y["area_from"]
        if a.startswith("fusion:") and b.startswith("aria:"):
            x, y, a, b = y, x, b, a
        result.append({"kind": kind, "excluded": excl,
                       "a": {"node": NODE_ID[a], "end": "/".join(str(v) for v in x["key"]), "label": short_end(x)},
                       "b": {"node": NODE_ID[b], "end": "/".join(str(v) for v in y["key"]), "label": short_end(y)}})
    return result


# ---------------------------------------------------------------- the ROM form

def cells_for(link):
    """Matrix cells (row, col) that show this link; row 0..11, col 0..7."""
    a, b = link["a"]["node"], link["b"]["node"]
    if a > b and NODES[a][2] == "castle" and NODES[b][2] == "station":
        a, b = b, a
    wa, wb = NODES[a][2], NODES[b][2]
    if wa == "castle" and wb == "station":
        return [(a, b - N_CASTLE)]
    if wa == "station" and wb == "castle":
        return [(b, a - N_CASTLE)]
    if wa == "castle":
        return sorted({(a, IN_COL), (b, IN_COL)})
    return sorted({(IN_ROW, a - N_CASTLE), (IN_ROW, b - N_CASTLE)})


def cell_base(row, col):
    return (ROW0 + row) * MAP_W + COL0 + CELL_W * col


def build(page_links):
    """page_links: [{kind seed|native, excluded, a:{node,label}, b:{node,label}}] -> (blob bytes, info dict).
    Seed links get discovered bits 0.. in list order."""
    if len(page_links) > MAX_LINKS:
        raise ValueError("%d links: the page holds at most %d" % (len(page_links), MAX_LINKS))
    links = []
    dbit = 0
    for l in page_links:
        l = dict(l)
        if l["kind"] == "seed":
            l["dbit"], dbit = dbit, dbit + 1
        else:
            l["dbit"] = NO_DBIT
        links.append(l)
    # Pips per cell, in link order. 1 link: middle slot; 2-3: from the left; more than 3: two pips and a "+".
    fill = {}
    for i, l in enumerate(links):
        for c in cells_for(l):
            fill.setdefault(c, []).append(i)
    pos = {i: [] for i in range(len(links))}
    for (r, c), idx in sorted(fill.items()):
        base = cell_base(r, c)
        if len(idx) == 1:
            pos[idx[0]].append(base + 1)
            continue
        for k, i in enumerate(idx):
            if len(idx) > 3 and k >= 2:
                pos[i].append(base | POS_NOPIP)
            else:
                pos[i].append(base + k)
    # Strings: node names, fixed texts, then each distinct end label.
    strings = [encode(SHORT[n][:BOX_CHARS], PAL_CASTLE if NODES[n][2] == "castle" else PAL_STATION)
               for n in range(len(NODES))]
    strings += [encode("STATION", PAL_STATION), encode("CASTLE", PAL_CASTLE), encode("? NOT CROSSED", PAL_NORMAL)]
    sidx = {}

    def label(end):
        pal = PAL_CASTLE if NODES[end["node"]][2] == "castle" else PAL_STATION
        s = encode(end["label"][:BOX_CHARS], pal)
        if s not in sidx:
            sidx[s] = len(strings)
            strings.append(s)
        return sidx[s]
    recs = b""
    for i, l in enumerate(links):
        kind = 0 if l["kind"] == "seed" else (2 if l["excluded"] else 1)
        cs = cells_for(l)
        intra = 4 if (cs[0][1] == IN_COL or cs[0][0] == IN_ROW) else 0
        p = pos[i] + [POS_NONE]
        recs += struct.pack("<BBBBHH", kind | intra, l["dbit"], label(l["a"]), label(l["b"]), p[0], p[1])
    if len(strings) > 255:
        raise ValueError("too many strings")
    # Base tilemap: every seed link "not crossed".
    tm = [0] * (MAP_W * MAP_H)

    def put(x, y, tile, pal=0):
        tm[y * MAP_W + x] = tile | (pal << 12)

    def text(x, y, s, pal=0):
        for k, ch in enumerate(s):
            put(x + k, y, CHARSET.index(ch), pal)
    text(1, 0, "WORLD LINKS")
    n_known_fixed = sum(1 for l in links if l["kind"] != "seed")
    text(COUNTER_X, COUNTER_Y, "--/%2d" % len(links))
    for x in range(30):
        put(x, 1, T["h"])
    for j in range(N_STATION):
        text(COL0 + CELL_W * j + 1, 2, NODES[N_CASTLE + j][1], PAL_STATION)
    text(COL0 + CELL_W * IN_COL + 1, 2, "IN", PAL_CASTLE)
    for i in range(N_CASTLE + 1):
        text(1, ROW0 + i, NODES[i][1] if i < N_CASTLE else "IN", PAL_CASTLE if i < N_CASTLE else PAL_STATION)
        for j in range(N_STATION + 1):
            if not (i == IN_ROW and j == IN_COL):
                put(COL0 + CELL_W * j + 1, ROW0 + i, T["dot"])
    for (r, c), idx in fill.items():
        if len(idx) > 3:
            tm[cell_base(r, c) + 2] = T["more"]
    for i, l in enumerate(links):
        sym = "unseen" if l["kind"] == "seed" else ("excluded" if l["excluded"] else "native")
        for p in pos[i]:
            if not p & POS_NOPIP:
                tm[p] = T[sym]
    put(0, 15, T["tl"]); put(29, 15, T["tr"]); put(0, 19, T["bl"]); put(29, 19, T["br"])
    for x in range(1, 29):
        put(x, 15, T["h"]); put(x, 19, T["h"])
    for y in range(16, 19):
        put(0, y, T["v"]); put(29, y, T["v"])
    tiles = b"".join(pack4(tile_pixels(i)) for i in range(N_TILES))
    bgpal = b""
    for tc in TEXT_COLOURS:
        row = [(0, 0, 0)] * 16
        for k, c in BASE_COLOURS.items():
            row[k] = c
        row[TEXT] = tc
        bgpal += struct.pack("<16H", *(bgr555(c) for c in row))
    objpal = struct.pack("<16H", 0, bgr555(CURSOR_COLOUR), *([0] * 14))
    sections = [("tiles", tiles), ("bgpal", bgpal), ("tilemap", struct.pack("<%dH" % len(tm), *tm)),
                ("links", recs), ("strings", b"".join(strings)), ("cursor", cursor_tiles()), ("objpal", objpal)]
    off, offs, body = 48, {}, b""
    for name, data in sections:
        offs[name] = off
        body += data + bytes((-len(data)) % 4)
        off += len(data) + (-len(data)) % 4
    header = b"AOFW" + struct.pack("<BBBB", VERSION, len(links), len(strings), N_TILES)
    header += struct.pack("<8H", *(offs[n] for n, _ in sections), off)
    header += struct.pack("<16B", COL0, ROW0, CELL_W, IN_ROW, IN_COL, COUNTER_X, COUNTER_Y, BOX_Y,
                          ARROW_X, RIGHT_X, T["seen"], T["link"], CHARSET.index("0"), n_known_fixed,
                          N_CASTLE, N_STATION)
    header += bytes(48 - len(header))
    blob = header + body
    info = {"bytes": len(blob), "sections": {n: [offs[n], len(d)] for n, d in sections}, "links": len(links),
            "seed_links": dbit, "strings": len(strings), "tiles": N_TILES,
            "cells_over_3": sum(1 for v in fill.values() if len(v) > 3)}
    return blob, info


HEADER_FIELDS = ["tiles", "bgpal", "tilemap", "links", "strings", "cursor", "objpal", "size"]


def parse(blob):
    if blob[:4] != b"AOFW":
        raise ValueError("not a world page blob")
    ver, nl, ns, nt = struct.unpack_from("<BBBB", blob, 4)
    offs = dict(zip(HEADER_FIELDS, struct.unpack_from("<8H", blob, 8)))
    g = struct.unpack_from("<16B", blob, 24)
    geo = dict(zip(["col0", "row0", "cell_w", "in_row", "in_col", "counter_x", "counter_y", "box_y", "arrow_x",
                    "right_x", "t_seen", "t_link", "t_digit0", "n_native", "n_castle", "n_station"], g))
    recs = [struct.unpack_from("<BBBBHH", blob, offs["links"] + 8 * i) for i in range(nl)]
    return {"version": ver, "n_links": nl, "n_strings": ns, "n_tiles": nt, "offs": offs, "geo": geo, "recs": recs}


# ---------------------------------------------------------------- what the kernel does (wm_draw), in Python

def discovered_from(spec, n_seed):
    """8 discovered bytes from all|none|N (first N seed bits)|b0,b1,..."""
    bits = set()
    if spec == "all":
        bits = set(range(n_seed))
    elif spec in (None, "", "none"):
        bits = set()
    elif "," in spec or not spec.isdigit():
        bits = {int(v) for v in spec.split(",") if v != ""}
    else:
        bits = set(range(min(int(spec), n_seed)))
    out = bytearray(8)
    for b in bits:
        out[b >> 3] |= 1 << (b & 7)
    return bytes(out)


def wm_draw(blob, discovered, cursor, here=None):
    """The kernel's steps on a copy of the base tilemap. Returns (tilemap [640 u16], cursor OBJ (x, y)).
    cursor = (row 0..11, col 0..7); here = node id whose head is highlighted, or None."""
    P = parse(blob)
    g, o = P["geo"], P["offs"]
    tm = list(struct.unpack_from("<%dH" % (MAP_W * MAP_H), blob, o["tilemap"]))

    def known(dbit):
        return dbit == NO_DBIT or bool(discovered[dbit >> 3] & (1 << (dbit & 7)))

    def string(i, x, y):
        s = blob[o["strings"] + STR_LEN * i: o["strings"] + STR_LEN * (i + 1)]
        pal = s[STR_LEN - 1]
        for k in range(STR_LEN - 1):
            if x + k < 30 - 1 + 1 and s[k]:
                tm[y * MAP_W + x + k] = s[k] | (pal << 12)
    # Step 3: gold pips for discovered seed links; count what is known.
    count = 0
    for flags, dbit, sa, sb, p0, p1 in P["recs"]:
        if not known(dbit):
            continue
        count += 1
        if flags & 3:
            continue
        for p in (p0, p1):
            if p != POS_NONE and not p & POS_NOPIP:
                tm[p] = g["t_seen"]
    # Step 4: counter digits.
    for k, d in enumerate("%2d" % count):
        tm[g["counter_y"] * MAP_W + g["counter_x"] + k] = 0 if d == " " else g["t_digit0"] + int(d)
    # Step 5: highlight the current area's head.
    if here is not None:
        if here < g["n_castle"]:
            xs, y = [1, 2], g["row0"] + here
        else:
            j = here - g["n_castle"]
            xs, y = [g["col0"] + g["cell_w"] * j + 1, g["col0"] + g["cell_w"] * j + 2], 2
        for x in xs:
            tm[y * MAP_W + x] = (tm[y * MAP_W + x] & 0x0FFF) | (PAL_HI << 12)
    # Step 6: info box for the cursor cell.
    row, col = cursor
    by = g["box_y"]
    string(row if row < g["n_castle"] else S_STATION, 1, by)
    tm[by * MAP_W + g["arrow_x"]] = g["t_link"]
    string(g["n_castle"] + col if col < g["n_station"] else S_CASTLE, g["right_x"], by)
    base = (g["row0"] + row) * MAP_W + g["col0"] + g["cell_w"] * col
    line = 0
    for flags, dbit, sa, sb, p0, p1 in P["recs"]:
        if line == 2:
            break
        if not any(p != POS_NONE and base <= (p & 0x3FF) < base + g["cell_w"] for p in (p0, p1)):
            continue
        y = by + 1 + line
        if known(dbit):
            string(sa, 1, y)
            tm[y * MAP_W + g["arrow_x"]] = g["t_link"]
            string(sb, g["right_x"], y)
        else:
            string(S_UNSEEN, 1, y)
        line += 1
    # Step 7: cursor OBJ at the cell's left tile, one pixel up and left.
    obj = ((g["col0"] + g["cell_w"] * col) * 8 - 1, (g["row0"] + row) * 8 - 1)
    return tm, obj


def render(blob, tm, obj, scale=1):
    """240x160 RGB pixels: BG0 from the tilemap (no flip bits used), then the cursor OBJ."""
    P = parse(blob)
    o = P["offs"]
    pal = [rgb(c) for c in struct.unpack_from("<64H", blob, o["bgpal"])]
    objpal = [rgb(c) for c in struct.unpack_from("<16H", blob, o["objpal"])]
    tiles = [unpack4(blob[o["tiles"] + 32 * i: o["tiles"] + 32 * (i + 1)]) for i in range(P["n_tiles"])]
    backdrop = pal[0]
    px = [[backdrop] * 240 for _ in range(160)]
    for ty in range(20):
        for tx in range(30):
            e = tm[ty * MAP_W + tx]
            t, row = tiles[e & 0x3FF], e >> 12
            for k, c in enumerate(t):
                if c:
                    px[ty * 8 + k // 8][tx * 8 + k % 8] = pal[row * 16 + c]
    if obj:
        ct = blob[o["cursor"]: o["cursor"] + 256]
        for tile in range(8):
            t = unpack4(ct[32 * tile: 32 * tile + 32])
            for k, c in enumerate(t):
                if c:
                    x = obj[0] + (tile % 4) * 8 + k % 8
                    y = obj[1] + (tile // 4) * 8 + k // 8
                    if 0 <= x < 240 and 0 <= y < 160:
                        px[y][x] = objpal[c]
    if scale > 1:
        px = [[c for c in r for _ in range(scale)] for r in px for _ in range(scale)]
    return px


def write_png(path, px):
    h, w = len(px), len(px[0])
    raw = b"".join(b"\x00" + bytes(v for c in r for v in c) for r in px)

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def c_header(blob, info, src):
    lines = ["/* Generated by tools/world_page.py from %s. Do not edit. Format: docs/design/m2-world-page.md */" % src,
             "#ifndef AOF_WORLD_PAGE_H", "#define AOF_WORLD_PAGE_H", ""]
    for n, (off, ln) in info["sections"].items():
        lines.append("#define WORLD_PAGE_OFF_%s 0x%04X  /* %d bytes */" % (n.upper(), off, ln))
    lines += ["#define WORLD_PAGE_SIZE %d" % len(blob), "#define WORLD_PAGE_LINKS %d" % info["links"],
              "#define WORLD_PAGE_SEED_LINKS %d" % info["seed_links"], "",
              "static const unsigned char world_page[%d] __attribute__((aligned(4))) = {" % len(blob)]
    for i in range(0, len(blob), 16):
        lines.append("    " + ", ".join("0x%02X" % b for b in blob[i:i + 16]) + ",")
    lines += ["};", "", "#endif", ""]
    return "\n".join(lines)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("build", "render"))
    ap.add_argument("links", nargs="?", default=os.path.join(ROOT, "crossings", "links-world.json"))
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--name", default="page")
    ap.add_argument("--cursor", default="0,0")
    ap.add_argument("--here", type=int)
    ap.add_argument("--discovered", default="none")
    ap.add_argument("--scale", type=int, default=1)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    links = page_links_from_file(a.links)
    blob, info = build(links)
    src = os.path.relpath(os.path.abspath(a.links), ROOT)
    if a.cmd == "build":
        with open(os.path.join(a.out, a.name + ".bin"), "wb") as f:
            f.write(blob)
        with open(os.path.join(a.out, a.name + ".h"), "w") as f:
            f.write(c_header(blob, info, src))
        with open(os.path.join(a.out, a.name + ".json"), "w") as f:
            json.dump({"source": src, "info": info, "links": links}, f, indent=1)
        print(json.dumps(info))
        return 0
    r, c = (int(v) for v in a.cursor.split(","))
    disc = discovered_from(a.discovered, info["seed_links"])
    tm, obj = wm_draw(blob, disc, (r, c), a.here)
    path = os.path.join(a.out, a.name + ".png")
    write_png(path, render(blob, tm, obj, a.scale))
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
