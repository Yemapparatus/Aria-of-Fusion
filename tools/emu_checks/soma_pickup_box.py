"""The pickup box with Aria's descriptions, centred, in the colour of a soul's kind (src/soma/pickups.c message,
box_frame; src/soma/texts.c; docs/design/m8-soma-pickups.md 23). The lead: "Add the text descriptions from Aria to the
pickups, and center the text in the boxes", "make the color of the text boxes match the color of the souls picked up
... remove the 'blue soul' description" (2026-11-18), "add aria soul descriptions and box colors", "Change Galamoth
description on pickup and menu to "Resist the effects of cold and heat"" (2026-11-19).

soma-pickup-box   The hero image with --soma-pickups (as soma-canisters builds it: the bare MARS base, the hero units,
                  the test unit hero-probe). One tracer session, about 30 s: New with SOMA, the probe's hand-over, then
                  four spots. At each, every page of the box is read when it waits for A (the unit's TX, decoded), the
                  box's fill (colour 15 of the banner's row) read then, and A pressed once; the pages are compared with
                  tools/soma_pickups.py box_pages, made here from Aria's own strings in the ROM and Fusion's glyph
                  widths in the image (the name, Aria's description from the second line on, two lines a page, Aria's
                  line breaks kept when it is wider than a line; a canister's names over both lines), each line
                  centred (its 0x80nn tag (224 - its width) / 2: the unit's own measure is checked against Fusion's
                  table here). Spots:
                    malphas  Main Deck room 71's tank, Malphas (ability soul): one page, "Malphas" / "Jump again in
                             mid-jump."; the fill Aria's ability colour (its menu palette, row 3, colour 1) halved;
                    ring     Sector 2 room 54's Sherman Ring (armour): two pages turned by A; the fill Fusion's own;
                             after malphas's box, the row's colour 15 was given back (equal to the ring's, unchanged);
                    galamoth the Main Deck data room, Mega-X's Core-X nucleus (sprite 0x46, MARS's number 9: the
                             Soma mode gives Galamoth there) written at him: "Galamoth" / "Resist the effects of",
                             then "cold and heat" (the lead's text, src/soma/texts.c); the ability colour;
                    canister Main Deck room 73's canister (Ghost, Witch, Succubus, Siren): its names over two lines;
                             the fill Aria's red (row 8) halved: its first soul's kind.
                    menu     his menu (START), ABILITY (DOWN x3, A), Galamoth (DOWN, DOWN, RIGHT): the description
                             field (BG0 tiles 0x240-0x2D9, 23 x 6 tiles at cell (4, 13), amenu.c draw_abil) holds, pixel
                             for pixel, the lead's text drawn with Aria's large font from the image (14 bytes a glyph,
                             its widths table; Aria's line 12 px) as amenu.c's text() lays it.
Mutations (SOMA_BOX_MUTATE): box (SOMA_MUT_PK_BOX: the name alone, no description, Fusion's colour) fails malphas,
ring, galamoth and canister's colour; galamoth (SOMA_MUT_TEXT_GALAMOTH: Aria's own text for Galamoth) fails galamoth and menu.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import soma_quarantine_bay as Q
from . import soma_visitor as V
from .soma_life import Play
from .soma_pickups import box_text, box_model
from .soma_canisters import ARRIVAL, door_into, minor_index, ROOM_TANKS, SEED
from .soma_pickups_major import core_x, MISC_MAJORS

import crossings  # noqa: E402
import layout  # noqa: E402
import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"box": "SOMA_MUT_PK_BOX", "galamoth": "SOMA_MUT_TEXT_GALAMOTH"}
TX = 0x0201AE80
AM_PAL = 0x080E5C20                       # Aria's menu palette record (soma_am_pal): BG rows from +4
KIND_ROW = {"red soul": 8, "blue soul": 9, "yellow soul": 6, "ability soul": 3}
DATA_DOOR = 90                            # the Main Deck data room's door (soma-pickups-major's)
MEGA_CORE, MEGA_BIT = 0x46, 9


def kind_colour(img, delta, kind):
    """A soul kind's box fill as the unit should make it: Aria's menu colour of that kind, each part halved."""
    if kind not in KIND_ROW:
        return None
    v = struct.unpack_from("<H", img, AM_PAL + delta - 0x08000000 + 4 + 32 * KIND_ROW[kind] + 2)[0]
    return (v >> 1) & 0x3DEF


def banner(t):
    spr = bytes(t.mem(Q.SPRITES, 24 * Q.SPR))
    b = [i for i in range(24) if spr[i * Q.SPR] & 1 and spr[i * Q.SPR + 0x1D] == 0x21]
    if not b:
        return None
    o = b[0] * Q.SPR
    return {"pose": spr[o + 0x24], "wait": spr[o + 6] | spr[o + 7] << 8, "slot": spr[o + 0x1F] & 7}


def pages(t, maxf=1500, start=None):
    """Every page of the box as it waits for A: its lines, its 0x80nn tags, the fill; A once a page."""
    out, waited, seen = [], 0, False
    for f in range(maxf):
        b = banner(t)
        if not b:
            if seen:
                break
            t.run(1)
            continue
        seen = True
        if b["pose"] == 0x18 and b["wait"] == 0 and t.read(0x0300640E, 8) & 0x7F in (0, 1, 8):
            waited += 1
            if waited == 5:
                words = [t.read(TX + 2 * i, 16) for i in range(126)]
                tags = [w & 0xFF for w in words[:words.index(0xFF00) + 1 if 0xFF00 in words else 0]
                        if w >> 8 == 0x80]
                row = 8 + b["slot"]
                out.append({"lines": box_text(t), "tags": tags, "row": row,
                            "fill": t.read(0x05000200 + 32 * row + 30, 16) & 0x7FFF, "frame": f})
                t.keys("A")
                t.run(4)
                t.keys("none")
                waited = 0
                continue
        t.run(1)
    t.keys("none")
    t.run(10)
    return out


def centred(widths, lines, tags):
    want_tags = [(SP.BOX_W - SP.text_width(widths, s)) // 2 if SP.text_width(widths, s) < SP.BOX_W else 0
                 for s in lines]
    return tags == want_tags, want_tags


FONT_L, FONT_LW = 0x0850A136, 0x080E2B4C   # Aria's large font and its widths (amenu.c's soma_am_font_l, _lw)
AM = 0x03006780                           # amenu.c struct Am: +7 the page, +0xC the cursor
DESC_TILE, DESC_W, DESC_H = 0x240, 23, 6


def aria_render(img, delta, text, w, h):
    """The pixels amenu.c's text() sets (colour 1) for an Aria string in its large font, as a set of (x, y)."""
    out, x, y = set(), 0, 0
    for ch in text:
        c = ord(ch)
        if c == 0x0A:
            break
        if c == 0x06:
            x, y = 0, y + 12
            continue
        g = c - 0x20
        gl = img[FONT_L + delta - 0x08000000 + 14 * g:][:12]
        wd = img[FONT_LW + delta - 0x08000000 + 4 * g:][:2]
        for r in range(12):
            bits = gl[r] << wd[0]
            for k in range(wd[1]):
                if bits & (0x80 >> k) and x + k < w * 8 and y + r < h * 8:
                    out.add((x + k, y + r))
        x += wd[1]
    return out


def field_pixels(t, tile, w, h):
    vram = bytes(t.mem(0x06000000 + 0x4000 + 32 * tile, 32 * w * h))
    out = set()
    for ty in range(h):
        for tx in range(w):
            b = vram[32 * (ty * w + tx):][:32]
            for py in range(8):
                for px in range(8):
                    if (b[py * 4 + px // 2] >> (4 * (px & 1))) & 15:
                        out.add((tx * 8 + px, ty * 8 + py))
    return out


def soma_pickup_box(check="soma-pickup-box", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_BOX_MUTATE", "")
    img_path, info = C.build_variant(check + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                                     hero_screen=True, hero_units=True, test_hooks="hero-probe", soma_pickups=SEED,
                                     defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None,
                                     **C.base_opts(base))
    img = open(img_path, "rb").read()
    delta = layout.load().aria_delta
    widths = SP.char_widths(img)
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    seed = SP.load(SEED)
    aria = SP.aria_rom()
    gets = SP.resolve_gets(seed, aria)
    row_of = {(s["area"], s["room"], s.get("x"), s.get("y"), s.get("spot")): g for s, g in zip(seed["spots"], gets)}
    things = {"malphas": row_of[(0, 71, 6, 9, None)], "ring": row_of[(2, 54, 9, 14, None)],
              "galamoth": row_of[(6, 13, None, None, "Mega Core-X")], "canister": row_of[(0, 73, 6, 10, None)]}
    want(things["galamoth"] == [("ability soul", 5)], "the seed's Mega Core-X row is not Galamoth: %r",
         things["galamoth"])
    model = {k: SP.box_pages(aria, widths, v) for k, v in things.items()}
    res["model"] = model
    p = Play.__new__(Play)
    p.t = T.Tracer(img_path, os.path.join(out, "tmp"), timeout=110)
    p.delta, p.pages = delta, {}
    t = p.t

    def tank(key, area, room, bx, by):
        r = {"loaded": Q.load_room_from(t, area, door_into(img, area, room))}
        want(r["loaded"] == [area, room], "%s: not in %d/%d", key, area, room)
        t.run(10)
        for _ in range(3):
            t.write(Q.F_X, 16, bx * 64 + 32)
            t.write(Q.F_Y, 16, (by + 1) * 64 - 1)
            t.run(1)
        r["pages"] = pages(t)
        t.shot(os.path.join(out, "%s-after.png" % key))
        return r

    def judge(key, r, fill):
        got = [pg["lines"] for pg in r.get("pages", [])]
        want(got == model[key], "%s: the box's pages %r, wanted %r", key, got, model[key])
        for pg in r.get("pages", []):
            ok, wt = centred(widths, pg["lines"], pg["tags"])
            want(ok, "%s: the lines %r are not centred: tags %r, wanted %r", key, pg["lines"], pg["tags"], wt)
            want(fill is None or pg["fill"] == fill, "%s: the box's fill %04x, wanted %04x", key, pg["fill"],
                 fill or 0)

    try:
        p.new()
        p.wait_aria()
        want(p.put_record(bytes(t.mem(V.ARIA_PLAYER, 0x190)), 320, 80) is not None, "the probe could not write "
             "his record")
        m = crossings.resolve(crossings.load(), layout.load())
        aid = p.exit_to(crossings.parse_arrival(ARRIVAL, m))
        want(aid is not None and p.fusion_lit(), "no arrival on the station (%r)", aid)
        res["malphas"] = r = tank("malphas", 0, 71, 6, 9)
        judge("malphas", r, kind_colour(img, delta, "ability soul"))
        res["malphas"]["row_after"] = t.read(0x05000200 + 32 * r["pages"][0]["row"] + 30, 16) & 0x7FFF \
            if r.get("pages") else None
        res["ring"] = r = tank("ring", 2, 54, 9, 14)
        fusion_fill = r["pages"][0]["fill"] if r.get("pages") else None
        judge("ring", r, None)
        want(len(r.get("pages", [])) >= 2, "ring: the description's second page did not come")
        want(fusion_fill is not None and all(pg["fill"] == fusion_fill for pg in r["pages"])
             and res["malphas"]["row_after"] == fusion_fill,
             "ring: the fill %r is not Fusion's own on every page, or malphas's row was not given back (%r)",
             [pg["fill"] for pg in r.get("pages", [])], res["malphas"]["row_after"])
        # Galamoth: Mega-X's Core-X nucleus written at him in the Main Deck data room (MARS's own major path)
        g = res["galamoth"] = {"loaded": Q.load_room_from(t, 0, DATA_DOOR)}
        t.keys("LEFT")
        t.run(40)
        t.keys("none")
        t.run(5)
        core_x(t, MEGA_CORE)
        for f in range(200):
            t.run(1)
            if t.read(MISC_MAJORS, 32) >> MEGA_BIT & 1:
                break
        g["given"] = bool(t.read(MISC_MAJORS, 32) >> MEGA_BIT & 1)
        g["pages"] = pages(t)
        t.shot(os.path.join(out, "galamoth-after.png"))
        want(g["given"], "galamoth: MARS's major bit 9 not set by the Core-X")
        judge("galamoth", g, kind_colour(img, delta, "ability soul"))
        res["canister"] = r = tank("canister", 0, 73, 6, 10)
        judge("canister", r, kind_colour(img, delta, "red soul"))
        # his menu's ABILITY page on Galamoth (owned since the Core-X): the description field drawn
        mn = res["menu"] = {}
        for keys, wait in (["START"], 60), (["DOWN"] * 3 + ["A"], 50), (["DOWN", "DOWN", "RIGHT"], 30):
            for k in keys:
                t.keys(k)
                t.run(2)
                t.keys("none")
                t.run(8)
            t.run(wait)
        mn["page"], mn["cur"] = t.read(AM + 7, 8), t.read(AM + 0xC, 8)
        got = field_pixels(t, DESC_TILE, DESC_W, DESC_H)
        exp = aria_render(img, delta, "Resist the effects of\x06cold and heat\x06\x0A", DESC_W, DESC_H)
        mn["pixels"], mn["expected"], mn["differ"] = len(got), len(exp), len(got ^ exp)
        t.shot(os.path.join(out, "menu-galamoth.png"))
        want(mn["page"] == 4 and mn["cur"] == 5, "menu: not on the ABILITY page at Galamoth: %r", mn)
        want(exp and got == exp, "menu: the description field differs from the lead's text in Aria's font: %d of %d "
             "pixels", mn["differ"], len(exp))
        for k in ("B", "B", "B"):
            t.keys(k)
            t.run(2)
            t.keys("none")
            t.run(30)
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1)
    return not problems, res


CHECKS = {"soma-pickup-box": soma_pickup_box}
