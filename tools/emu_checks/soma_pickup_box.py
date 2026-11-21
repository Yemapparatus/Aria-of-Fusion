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
Round 5 (m8-soma-pickups.md 32, 33, 36; the lead, 2026-11-20): "Can you shrink the text to fit it in one banner"; "Canisters
break by touch, ideally they would break by hit"; "Galamoth needed to be unequipped and re-equipped after getting it to
get it to work":
  - every box is one page now: ring's and galamoth's descriptions, which Fusion's font spread over a second page, are
    drawn in Aria's small font in the second line (struct Ht +0xE small 1); the box's OBJ tiles for that line hold,
    pixel for pixel, what tools/soma_pickups.py small_pixels draws from the ROM's small font (each row centred, the
    glyphs in colour 2 and their shadows in 3 on the fill); its tag is 0; malphas's fits and stays in Fusion's font
    (small 0). A fifth spot, five: Sector 3 room 35's canister of five souls, whose names Fusion's font cut to four
    and " +1": all five over both lines in the small font (small 2), every pixel of both lines as modelled.
    Round 6's playtest batch (m8-soma-pickups.md 46; the lead: "The Giant Skeleton, Quetzacotl etc pickup message
    has bad text"): each line draws its own names ("Giant Skeleton, Quezlcoatl, Gladiator" / "Manticore, Demon
    Lord"), one row in its middle, where round 5 wrapped all five from line 1 on (two rows there, line 2 empty).
  - malphas, canister and five are canisters: three frames on the spot (the touch must not take them), then beside
    it, facing it, B;
  - galamoth: once the Core-X's box has closed and before his page is ever opened, Galamoth's flag (soma.c struct
    Water +1) is 1 and 60 frames of heat (the room's effect poked as soma-hazard does) take nothing (his Varia).
Mutations (SOMA_BOX_MUTATE): box (SOMA_MUT_PK_BOX: the name alone, no description, Fusion's colour) fails malphas,
ring, galamoth and canister's colour; galamoth (SOMA_MUT_TEXT_GALAMOTH: Aria's own text for Galamoth) fails galamoth and
menu; two (SOMA_MUT_PK_TWO_BANNERS: a second page, names cut, as before round 5) fails ring, galamoth and five; late
(SOMA_MUT_PK_GALAMOTH_LATE: Galamoth's flag only from his page, as before round 5) fails galamoth's heat; joined
(SOMA_MUT_PK_SMALL_JOINED: the names wrapped from line 1 on, as before round 6's batch) fails five.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import soma_quarantine_bay as Q
from . import soma_visitor as V
from .soma_life import Play
from .soma_pickups import box_text, box_model, HT, strike
from .soma_hazard import set_hazard
from .soma_life import SOMA_HP, LIFE
from .soma_canisters import ARRIVAL, door_into, minor_index, ROOM_TANKS, SEED
from .soma_pickups_major import core_x, MISC_MAJORS

import crossings  # noqa: E402
import layout  # noqa: E402
import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"box": "SOMA_MUT_PK_BOX", "galamoth": "SOMA_MUT_TEXT_GALAMOTH", "two": "SOMA_MUT_PK_TWO_BANNERS",
               "late": "SOMA_MUT_PK_GALAMOTH_LATE", "joined": "SOMA_MUT_PK_SMALL_JOINED"}
GALAMOTH_ON = 0x03006391                  # soma.c struct Water +1: Galamoth owned and switched on (combat.c)
HEAT = (3, 0x7000)                        # the room's damaging effect and line for heat (soma_hazard.py HAZARDS)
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
                vram = bytes(t.mem(0x06014000 + 0x800 * b["slot"], 0x1000))     # both lines' tiles (28 a row used)
                out.append({"lines": box_text(t), "tags": tags, "row": row,
                            "fill": t.read(0x05000200 + 32 * row + 30, 16) & 0x7FFF, "frame": f,
                            "small": t.read(HT + 0xE, 8), "px": {ln: line_pixels(vram, ln) for ln in (1, 2)}})
                t.keys("A")
                t.run(4)
                t.keys("none")
                waited = 0
                continue
        t.run(1)
    t.keys("none")
    t.run(10)
    return out


def line_pixels(vram, line):
    """A box line's 224 x 16 pixels (colour indices) from the box's OBJ tiles (its graphics slot's: line 1's top tile row
    at +0, bottom +0x400; line 2's at +0x800, +0xC00; 28 tiles a row), as mf TextDrawMessageBanner copies them."""
    base = 0x800 * (line - 1)
    return [[(vram[base + 0x400 * (y >> 3) + 32 * (x >> 3) + 4 * (y & 7) + (x & 7) // 2] >> (4 * (x & 1))) & 15
             for x in range(SP.BOX_W)] for y in range(16)]


def small_ok(aria, widths, model_things, pg):
    """Round 5 (m8-soma-pickups.md 36): a page drawn small holds, on the lines drawn small, exactly the pixels
    tools/soma_pickups.py small_pixels makes from Aria's small font in the ROM; 0 and 0 when the box is not small."""
    sm = SP.box_small(aria, widths, model_things)
    if not sm:
        return pg["small"] == 0, {"small": pg["small"]}
    rows = SP.small_lines(aria, sm)
    bad = {}
    for ln, rs in rows.items():
        if rs is None:
            continue
        exp = SP.small_pixels(aria, rs)
        bad[ln] = sum(1 for y in range(16) for x in range(SP.BOX_W) if exp[y][x] != pg["px"][ln][y][x])
    return pg["small"] == sm[0] and not any(bad.values()), {"small": pg["small"], "want": sm[0], "rows": rows,
                                                             "differ": bad}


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
              "galamoth": row_of[(6, 13, None, None, "Mega Core-X")], "canister": row_of[(0, 73, 6, 10, None)],
              "five": row_of[(3, 35, 15, 86, None)]}
    want(things["galamoth"] == [("ability soul", 5)], "the seed's Mega Core-X row is not Galamoth: %r",
         things["galamoth"])
    model = {k: SP.box_pages(aria, widths, v) for k, v in things.items()}
    res["model"] = model
    p = Play.__new__(Play)
    p.t = T.Tracer(img_path, os.path.join(out, "tmp"), timeout=110)
    p.delta, p.pages = delta, {}
    t = p.t

    def tank(key, area, room, bx, by, canister=True):
        r = {"loaded": Q.load_room_from(t, area, door_into(img, area, room))}
        want(r["loaded"] == [area, room], "%s: not in %d/%d", key, area, room)
        t.run(10)
        if canister:                              # round 5: a canister breaks by his hit (its touch refused)
            r["strike"] = strike(t, bx, by)
            want(not r["strike"]["touched"], "%s: taken by his touch: %r", key, r["strike"])
        else:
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
        sm = SP.box_small(aria, widths, things[key])
        for pg in r.get("pages", []):
            ok, wt = centred(widths, pg["lines"], pg["tags"])
            if sm:                                # round 5: a line drawn small has a 0 tag (its rows are centred
                wt = [w if (sm[0] == 1 and i == 0) else 0 for i, w in enumerate(wt)]     # by small_line)
                ok = pg["tags"] == wt
            want(ok, "%s: the lines %r are not centred: tags %r, wanted %r", key, pg["lines"], pg["tags"], wt)
            want(fill is None or pg["fill"] == fill, "%s: the box's fill %04x, wanted %04x", key, pg["fill"],
                 fill or 0)
        if r.get("pages"):
            ok, why = small_ok(aria, widths, things[key], r["pages"][0])
            r["small"] = why
            want(ok, "%s: the small text (round 5) %r", key, why)
        for pg in r.get("pages", []):
            pg.pop("px", None)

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
        res["ring"] = r = tank("ring", 2, 54, 9, 14, canister=False)
        fusion_fill = r["pages"][0]["fill"] if r.get("pages") else None
        judge("ring", r, None)
        want(len(r.get("pages", [])) == 1, "ring: %d pages, wanted one (round 5: the description small)",
             len(r.get("pages", [])))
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
        # round 5 (m8-soma-pickups.md 33): Galamoth works at once, his page never opened: its flag, and heat for 60
        # frames takes nothing (Galamoth is his Varia: soma-hazard's table; without it a tick every 10th frame)
        g["on"] = t.read(GALAMOTH_ON, 8)
        t.write(SOMA_HP, 16, 300)
        t0, hp0 = t.read(LIFE + 0x10, 16), t.read(SOMA_HP, 16)
        set_hazard(t, *HEAT)
        t.run(60)
        g["heat"] = {"lost": hp0 - t.read(SOMA_HP, 16), "ticks": (t.read(LIFE + 0x10, 16) - t0) & 0xFFFF,
                     "seen": t.read(LIFE + 0x0C, 8)}
        set_hazard(t, 0, 0)
        t.run(10)
        want(g["on"] == 1 and g["heat"]["lost"] == 0 and g["heat"]["ticks"] == 0 and g["heat"]["seen"],
             "galamoth: not at work once got (its flag %r; 60 frames of heat %r)", g["on"], g["heat"])
        res["canister"] = r = tank("canister", 0, 73, 6, 10)
        judge("canister", r, kind_colour(img, delta, "red soul"))
        res["five"] = r = tank("five", 3, 35, 15, 86)    # round 5: five names Fusion's font cannot hold, all small
        judge("five", r, None)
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
