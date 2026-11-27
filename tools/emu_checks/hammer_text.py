"""Hammer's lines in 05-07 are the lead's (lane HD; the lead, 2026-11-26: "I want to write hammer's dialogue in the
Garden myself", then his line; src/aria/text.c, tools/hammer_text.py, text/hammer-garden.txt;
docs/design/m14-ship-garden.md 8). The text box is read from RAM and video memory: the string Aria's dialogue reads
(gEwramData+0x40C, set by sub_08067934 from the string lookup), and each page's pixels in the box's glyph tiles
(0x06004000, 32 tiles a row of 8 px), compared pixel for pixel with the page drawn here from the user's Aria ROM's
font (its widths at 0x080E2B4C, its glyphs at 0x0850A136), the way Aria draws it (12 px rows, a proportional pen from
x 0). Judged once the page is fully typed (the dialogue's state, gEwramData+0x414 low nibble, 1: waiting for A).

hammer-text-HERO  the ship-garden image (the playtest mode's, MARS base; hammer_garden's image), New as HERO at the
                  landing, Stay, walk to Hammer, UP: every page is the file's (the image's compiled text, the one the
                  build made from text/hammer-garden.txt), in order, the dialogue reading our string; after the last
                  page his shop opens by itself (menu state 9) and sells pool 2 (BUY).
hammer-text-00    00-00 in two images, the same without the goal (ship only: P) and with it (the randomizer's kind:
                  G): a fresh game as Soma at 00-00's right door, flag 0x2E poked (Hammer met), 00-00 entered again,
                  UP beside him: the dialogue reads Aria's own string for the conversation his talk chose (his +0x14),
                  and its first page is Aria's, drawn from the image's own string table.
hammer-text-books the Ancient Books' descriptions in an image with the ship and without the goal (P, the books
                  given to a fresh Soma in 00-01, ITEM USE) are Aria's own: the description rows' pixels equal those
                  of the goal image built with ARIA_MUT_GOAL_NO_TEXT (Aria's text in every menu; goal_castle's image,
                  V), and differ from the goal image with its seed's text (S: the yardstick that the rows tell the two
                  apart).

Mutations (HAMMER_TEXT_MUTATE): aria (ARIA_MUT_HAMMER_TEXT_ARIA: Aria's own lines in 05-07 too) breaks
hammer-text-HERO; anyroom (ARIA_MUT_HAMMER_TEXT_ANYROOM: the lead's text in every room) breaks hammer-text-00.
"""
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import goal_castle as GC
from . import hammer_garden as HG
from . import samus_late as SL
from . import ship_garden as G
from .crossing_progress import aria_room_request

import hammer_text  # noqa: E402
import layout  # noqa: E402
import sram_trace as T  # noqa: E402
import verify_roms  # noqa: E402

A_MENU = 0x02000064
TEXT_PTR = 0x0200040C                 # gEwramData+0x40C: the dialogue's string (sub_08067934)
TEXT_STATE = 0x02000414               # gEwramData+0x60+0x3B4: low nibble, the dialogue's state (1: waiting for A)
INK, PAPER = 0x020115C4, 0x020115C6   # gEwramData+0x115C4/6: the glyphs' colour and their cells' colour
GLYPHS = 0x06004000                   # the box's glyph tiles (sub_080412DC(0x06004000) in sub_08067934)
ROW_PX, ROWS, WINDOW_PX = 12, 3, 186  # the window with a portrait: 3 rows of 12 px; 31 cells of 6 px cleared a page
STRING_TABLE = 0x08506B38             # vanilla Aria: the string table (pointers)
HAMMER_CONV = range(0x29, 0x2E)       # his conversations (sub_08065DB8)
MUTATIONS = {"aria": "ARIA_MUT_HAMMER_TEXT_ARIA", "anyroom": "ARIA_MUT_HAMMER_TEXT_ANYROOM"}


def _mutation():
    m = os.environ.get("HAMMER_TEXT_MUTATE", "")
    if m and m not in MUTATIONS:
        raise ValueError("HAMMER_TEXT_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


# ------------------------------------------------------------------------------------------------ the text and font

class Font:
    """Aria's dialogue font, read from the user's ROM (nothing of it is kept)."""

    def __init__(self, rom=None):
        self.rom = bytes(rom if rom is not None else verify_roms.verified_rom("aria"))

    def width(self, c):
        return self.rom[hammer_text.FONT_WIDTHS - 0x08000000 + (c - 0x20) * 4 + 1]

    def row(self, c, y):
        return self.rom[hammer_text.FONT_GLYPHS - 0x08000000 + (c - 0x20) * 14 + y]


def pages(data):
    """The pages of a dialogue string (Aria's codes: tools/hammer_text.py): [[line bytes, ...], ...], up to its end."""
    out, page, line, i = [], [], bytearray(), 2         # 01 00: the header
    while i < len(data):
        b = data[i]
        if b == 0x0A:
            break
        if b >= 0x20:
            line.append(b)
            i += 1
        elif b == 0x06:
            page.append(bytes(line))
            line = bytearray()
            i += 1
        elif b == 0x05:                                 # wait for A; 09 (a new page) or 04 (the box closes) follows
            out.append(page)
            page, line = [], bytearray()
            i += 2
        elif b in (0x01, 0x02, 0x03, 0x07, 0x08):        # codes with an argument (portrait, name, cues)
            i += 2
        else:
            i += 1
    return out


def ink_of_page(font, lines):
    """{(x, y)} of the page's ink pixels, as Aria draws it: each glyph's columns 0..width-1 of its 12 rows at the pen,
    the pen moving on by the width; a line a row of 12 px."""
    ink = set()
    for r, line in enumerate(lines[:ROWS]):
        x = 0
        for c in line:
            w = font.width(c)
            for y in range(12):
                bits = font.row(c, y)
                for k in range(w):
                    if (bits << k) & 0x80:
                        ink.add((x + k, r * ROW_PX + y))
            x += w
    return ink


def ink_in_vram(t):
    """{(x, y)} of the pixels of the glyph colour in the box's three rows (x 0-185, y 0-35)."""
    ink = t.read(INK, 16) & 0xF
    tiles = t.mem(GLYPHS, 5 * 0x400)
    out = set()
    for y in range(ROWS * ROW_PX):
        for x in range(WINDOW_PX):
            b = tiles[(y >> 3) * 0x400 + (x >> 3) * 32 + (y & 7) * 4 + ((x & 7) >> 1)]
            if ((b >> 4) if x & 1 else (b & 0xF)) == ink:
                out.add((x, y))
    return out


def text(page):
    return [ln.decode("latin-1") for ln in page]


def wait_page(t, maxf=600):
    """Until the dialogue waits for A with the page typed (the state 1 for 8 frames running): the frames run, or
    None."""
    calm = 0
    for f in range(maxf):
        t.run(1)
        calm = calm + 1 if t.read(TEXT_STATE, 8) & 0xF == 1 else 0
        if calm >= 8:
            return f
    return None


def aria_string(img_bytes, conv):
    """(address, bytes up to its end) of Aria's string `conv` in the image (its own table, relocated)."""
    L = layout.load()
    tab = L.to_combined("aria", STRING_TABLE) - 0x08000000
    ptr = struct.unpack_from("<I", img_bytes, tab + 4 * conv)[0]
    o = ptr - 0x08000000
    end = img_bytes.index(b"\x0A", o)
    return ptr, bytes(img_bytes[o:end + 1])


def read_pages(R, font, want, tag):
    """Page by page while the dialogue runs: [{page, typed, ptr, same, ...}]; A after each. want: the pages expected."""
    t, p = R.t, R.p
    got = []
    for k, page in enumerate(want):
        f = wait_page(t)
        seen = ink_in_vram(t)
        exp = ink_of_page(font, page)
        rec = {"page": k + 1, "typed_after": f, "ptr": "0x%08X" % t.read(TEXT_PTR), "want": text(page),
               "ink_px": len(seen), "want_px": len(exp), "same": seen == exp,
               "extra": sorted(seen - exp)[:6], "missing": sorted(exp - seen)[:6]}
        t.shot(os.path.join(R.out, "%s-page%d.png" % (tag, k + 1)))
        got.append(rec)
        p.press("A", 2, 10)
    return got


# ------------------------------------------------------------------------------------------------ the images

def image(mut, start=None, goal=False):
    """hammer_garden's images (the ship-garden image; start: New's arrival for both heroes), with the goal if asked."""
    opts = G.SS.mode_opts()
    opts.update(start_arrival_samus=start or "aria:ship-landing", start_arrival_soma=start or "aria:ship-landing",
                one_pool=True, soma_pickups="seeds/soma-pickups.json")
    if goal:
        opts["goal"] = True
    if mut and MUTATIONS[mut]:
        opts["defines"] = {MUTATIONS[mut]: 1}
    name = "hammer-garden" + ("-00" if start else "") + ("-goal" if goal else "") + ("-text-" + mut if mut else "")
    return C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True, **opts)


def _encoded(info):
    return hammer_text.encode(info["hammer_text"]["boxes"])


# ------------------------------------------------------------------------------------------------ the checks

def garden(hero):
    if G._base_skip():
        return G._base_skip()
    mut = _mutation()
    R = G.Run("hammer-text-" + hero, hero)
    R.mut = mut
    R.res["mutation"] = mut or None
    img, info = image(mut)
    data = _encoded(info)
    blob = open(img, "rb").read()
    at = blob.find(data)
    R.res["text"] = {"file": info["hammer_text"]["file"], "boxes": info["hammer_text"]["boxes"],
                     "in_image": "0x%08X" % (0x08000000 + at) if at >= 0 else None}
    R.want(at >= 0 and blob.find(data, at + 1) < 0, "the image does not hold the file's text once: %r", R.res["text"])
    font = Font()
    want = pages(data)
    t = T.Tracer(img, os.path.join(R.out, "tmp"), timeout=150)
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    R.t, R.p = t, AP.Play(t, [])
    try:
        AP.wait_screen(R.p)
        AP.choose(R.p, "A", "A", "UP" if hero == "samus" else "DOWN")
        R.res["new"] = AP.launch(R.p, "aria", "New at the landing", [])
        G._landed_and_saved(R)
        R.p.run(10)
        hs = HG.hammers(t)
        R.want(len(hs) == 1, "Hammer is not in 05-07: %r", hs)
        if not hs:
            return R.finish()
        HG.to_him(R, HG.HAMMER_X)
        R.p.press("UP", 2, 2)
        R.res["pages"] = got = read_pages(R, font, want, "P")
        for g in got:
            R.want(g["same"] and g["typed_after"] is not None and g["ptr"] == R.res["text"]["in_image"],
                   "page %d is not the file's text in his box (the dialogue's string %s, the file's at %s): %r",
                   g["page"], g["ptr"], R.res["text"]["in_image"], g)
        shop = False
        for f in range(200):                       # measured: it opens 16 frames after the last page's A
            t.run(1)
            if t.read(A_MENU, 8) == 9:
                shop = True
                R.res["shop_after"] = f
                break
        R.p.run(60)
        t.shot(os.path.join(R.out, "S-shop.png"))
        if shop:
            R.p.press("A", 2, 60)                  # BUY: the list's setup chooses the pool
        R.res["S"] = s = {"shop": shop, "pool": t.read(HG.POOL, 8)}
        t.shot(os.path.join(R.out, "S-buy.png"))
        R.want(shop and s["pool"] == 2, "after his lines his shop did not open with pool 2: %r", s)
        HG.leave_shop(R)
    finally:
        t.close()
    return R.finish()


def _talk_00(R, img, tag):
    """A fresh game as Soma at 00-00's right door; flag 0x2E poked, 00-00 entered again, UP beside Hammer: his first
    page against Aria's string for the conversation he chose."""
    t = T.Tracer(img, os.path.join(R.out, "tmp-" + tag), timeout=150)
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    R.t, R.p = t, AP.Play(t, [])
    p = R.p
    res = {}
    try:
        AP.wait_screen(p)
        AP.choose(p, "A", "A", "DOWN")
        res["new"] = AP.launch(p, "aria", "New at 00-00's right door", [])
        p.run(30)
        t.write(HG.FLAGS_20_3F, 32, t.read(HG.FLAGS_20_3F) | 1 | 1 << 14)   # the start's flag, "Hammer met" (0x2E)
        room0 = t.read(0x02000088)
        p.keys("RIGHT")                         # through 00-00's door into 00-03 and back: 00-00 made again
        for _ in range(300):
            p.run(1)
            if t.read(0x02000088) != room0:
                break
        p.keys("none")
        p.run(60)
        p.keys("LEFT")
        for _ in range(300):
            p.run(1)
            if t.read(0x02000088) == room0 and t.read(A_MENU, 8) == 1:
                break
        p.run(40)
        hs = HG.hammers(t)
        res["room"] = [t.read(0x0200009E, 8), t.read(0x0200009F, 8)]
        if not hs or res["room"] != [0, 0]:
            R.want(False, "%s: no Hammer in 00-00: %r", tag, hs)
            return res
        p.keys("LEFT")
        for _ in range(400):
            p.run(1)
            now = HG.hammers(t)
            if now and abs(G.sx(t.read(G.PX, 16)) - now[0][2]) <= 20:
                break
        p.keys("none")
        p.run(10)
        p.press("UP", 2, 2)
        f = wait_page(t)
        conv = t.read(0x020004E4 + hs[0][0] * 0x84 + 0x14)
        blob = open(img, "rb").read()
        ptr, data = aria_string(blob, conv) if conv in HAMMER_CONV else (None, b"")
        first = pages(data)[:1]
        seen = ink_in_vram(t)
        exp = ink_of_page(Font(), first[0]) if first else set()
        res.update({"conversation": "0x%02X" % conv, "typed_after": f, "ptr": "0x%08X" % t.read(TEXT_PTR),
                    "aria_ptr": None if ptr is None else "0x%08X" % ptr, "ink_px": len(seen), "aria_px": len(exp),
                    "same": bool(first) and seen == exp})
        t.shot(os.path.join(R.out, "%s-page1.png" % tag))
        R.want(conv in HAMMER_CONV and res["ptr"] == res["aria_ptr"] and res["same"],
               "%s: Hammer in 00-00 does not say Aria's own line (the dialogue's string %s, Aria's %s): %r",
               tag, res["ptr"], res["aria_ptr"], res)
    finally:
        t.close()
    return res


def room_00():
    if G._base_skip():
        return G._base_skip()
    mut = _mutation()
    R = G.Run("hammer-text-00", "soma")
    R.res["mutation"] = mut or None
    for tag, goal in (("P", False), ("G", True)):
        img, info = image(mut, start="aria:castle-corridor-00-00", goal=goal)
        R.res[tag] = _talk_00(R, img, tag)
        R.res[tag]["defines"] = {k: info["defines"].get(k) for k in ("AOF_GOAL", "AOF_SHIP_DEPART", "AOF_ARIA_TEXT")}
    return R.finish()


def _books(R, img, tag):
    """Soma in 00-01 holding only the three Ancient Books: ITEM USE (book 1), DOWN (book 3): the screens."""
    t, p = SL.castle(img, R.out, tag, R.P, 1)
    shots = {}
    try:
        aria_room_request(t, 0, 1, 120, 100)
        p.run(80)
        for i in range(32):
            t.write(GC.ARIA_PLAYER + 0x38 + i, 8, 1 if i in (26, 27, 28) else 0)
        for k, n in (("START", 60), ("DOWN", 10), ("DOWN", 10), ("A", 40), (None, 0), ("DOWN", 10)):
            if k is None:
                shots[1] = t.pixels(os.path.join(R.out, tag + "-book1.png"))
                continue
            t.keys(k)
            p.run(2)
            t.keys("none")
            p.run(n)
        shots[3] = t.pixels(os.path.join(R.out, tag + "-book3.png"))
    finally:
        t.close()
    return shots


def books():
    if G._base_skip() or C.base_unavailable(GC.BASE):
        return G._base_skip() or C.base_unavailable(GC.BASE)
    R = G.Run("hammer-text-books", "soma")
    img, info = image(None, start="aria:castle-corridor-00-00")
    R.res["P_defines"] = {k: info["defines"].get(k) for k in ("AOF_GOAL", "AOF_SHIP_DEPART", "AOF_ARIA_TEXT")}
    p_ = _books(R, img, "P")
    v = _books(R, GC.image("notext"), "V")
    s = _books(R, GC.image(), "S")
    rows = (128, 150)
    for b in (1, 3):
        cp, cv, cs = (GC._crop(x[b], rows) for x in (p_, v, s))
        R.res["book%d" % b] = r = {"same_as_aria": cp == cv, "seed_differs": cs != cv}
        R.want(r["same_as_aria"], "Ancient Book %d: in the ship image without the goal the description is not "
               "Aria's own: %r", b, r)
        R.want(r["seed_differs"], "Ancient Book %d: the seed's text and Aria's look the same (the comparison tells "
               "nothing): %r", b, r)
    return R.finish()


CHECKS = {"hammer-text-samus": lambda: garden("samus"), "hammer-text-soma": lambda: garden("soma"),
          "hammer-text-00": room_00, "hammer-text-books": books}
