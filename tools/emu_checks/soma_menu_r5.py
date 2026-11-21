"""Round 5, lane M2: the lead's notes of 2026-11-20 on his menu and the Doppelganger (docs/design/m9-soma-menu.md 9,
docs/design/m10-doppelganger.md 10). The lead's notes: "We need an on-screen indicator of which Doppelganger loadout is
selected (A or B)"; "doppelganger should be switchable from the equip menu as well as the soul menu"; "No sound when
consuming consumables in the menu"; "Is rune ring working? IT didn't seem to grant increased MP regeneration speed".
(The note "If you access the pause menu in Soma's landing pose, the sound doesn't work" is lane E's, check
soma-fixes-1118 step pause.)

soma-menu-r5  The playtest image (soma-menu's build: make samus-mode's options, MARS base). One tracer session on a
  blank chip: the station (soma_walker.to_station), Main Deck room 8 through its door, soma_menu.give, and the Rune Ring
  (accessory 0x29) and two Rotten Meat (item 23) in his record.
  hud      his HUD's OAM entry 5 is the mark: 8 x 8 at (0x55, 6), tile 0x7A, palette 3; the tile's letter pixels (the
           label fill colour, hud.c's mailbox +6) are "A" (he wears A).
  select   SELECT (in play: a swap, m10): the Doppelganger's swap count 1; the tile's letter is "B".
  equip    START, DOWN, A: his EQUIP page (Am +7 page 2) with the mark (BG0 cells (16, 0) and (18, 0): "A" in row 7,
           "B" in row 3, he wears B); RIGHT on the slot column: the sets swapped (doppel.c struct Dg +5 one EQUIP swap,
           the worn bytes A's again, the record's set 0), the mark's rows exchanged, the song Aria's equip 0xF4.
  rotten   B, DOWN, A: ITEM USE; RIGHT to the Rotten Meat (the list: Potion, Rotten Meat), A: his HP down to 1 (Aria's
           type 3), its count one less, and the songs Aria's sub_0804B36C plays for it, read from the image's copy of
           Aria's code (vanilla 0x0804B472: movs r0, #0xCC; lsls r0, r0, #1 -> 0x198; 0x0804B47A: movs r0, #0xEF; the
           other items' 0x0804B482: movs r0, #0xF8): 0x198 started on its own group (sound.c's copy for group 7 made
           from 0x198's header) and 0xEF the last song.
  rune     B, B: play. The Rune Ring worn (+0x11 0x29), his MP 0: over 160 frames one MP every N frames, N read from the
           image's copy of Aria's regeneration (vanilla 0x08021BE2: cmp r0, #0x29, the ring; 0x08021C04: movs r0, #0x0F,
           its mask; 0x08021BEA: movs r0, #0x3F, the mask without it), measured in vanilla Aria 16 and 64
           (tools/spikes/soma-menu/rune_ring.py); then no accessory, MP 0, 200 frames: one every 64.
  chaos    (round 6's third batch, lane P; m8-soma-pickups.md 50) the Chaos Ring owned and worn (+0x11 0x2C, read from
           the image's copy of Aria's routine: vanilla 0x08021C1C cmp r0, #0x2C), his MP 0: at his maximum from the
           next frame on, 30 frames; MP 7 (a soul's cost): at his maximum again by the next frame; as Aria's (measured
           in vanilla Aria by tools/spikes/soma-menu/chaos_ring.py: MP 0 and 7 at 200 of 200 by the next frame); then
           the ring off, MP 0, 70 frames: the regeneration again (one MP, not his maximum).

doppel-castle-r5  The demo image (make demo's options; doppel-castle's). One tracer session on a blank chip: New as SOMA
  in 00-00, souls, weapons and armour given (doppel.give).
  hud      in play: BG0 cell (4, 3) is tile 0x38 in palette row 13, and the tile is Aria's small-font "A" (the font
           read from the image's copy of Aria's) in row 13's lightest colour, edged in its darkest.
  select   SELECT: a swap (struct Dg +2 set 1), the tile "B". UP+SELECT: Aria's map, where cell (4, 3) is not the mark
           (the map's own BG0); B: play, the mark "B" again.
  equip    START, DOWN, A: Aria's EQUIP with the mark (cells (16, 0) and (18, 0): "A" row 7, "B" row 3); RIGHT on the
           slot column: the sets swapped (struct Dg +E one EQUIP swap, +2 set 0, the worn bytes A's), the mark's rows
           exchanged, the panel's ATT (BG0 digits in row 2) his figure as Aria computed it; B, B: play, the HUD's mark
           "A".

Mutations (SOMA_MENU_R5_MUTATE=NAME):
  shud    SOMA_MUT_DG_NO_HUD     no mark beside his HUD                         fails soma-menu-r5 hud (and select)
  sequip  SOMA_MUT_DG_NO_EQUIP   his EQUIP page neither swaps nor shows the mark   fails soma-menu-r5 equip
  rotten  SOMA_MUT_ITEM_SND_F8   0xF8 for every item used, as before              fails soma-menu-r5 rotten
  rune    SC_MUT_NO_RUNE         the Rune Ring does nothing, as before            fails soma-menu-r5 rune
  chaos   SC_MUT_NO_CHAOS        the Chaos Ring does nothing, as before           fails soma-menu-r5 chaos
  hud     ARIA_MUT_DG_NO_HUD     no mark beside Aria's HUD                        fails doppel-castle-r5 hud (and select)
  equip   ARIA_MUT_DG_NO_EQUIP   Aria's EQUIP page neither swaps nor shows the mark  fails doppel-castle-r5 equip
"""
import json
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from . import soma_menu as SM
from . import soma_walker as SW
from . import doppel as DP
from .adventure_play import Session
from .soma_fixes_1119b import door_to
from .soma_quarantine_bay import build_image

import sram_trace as T  # noqa: E402

MUT_DEFINES = {"shud": "SOMA_MUT_DG_NO_HUD", "sequip": "SOMA_MUT_DG_NO_EQUIP", "rotten": "SOMA_MUT_ITEM_SND_F8",
               "rune": "SC_MUT_NO_RUNE", "chaos": "SC_MUT_NO_CHAOS", "hud": "ARIA_MUT_DG_NO_HUD", "equip": "ARIA_MUT_DG_NO_EQUIP"}

REC = 0x0203E800
PB = REC + 0x10                 # the station's copy of his player block
ST = PB + 0x190                 # its status area (the sets: m10 3)
SDG = 0x03006798                # src/soma/doppel.c struct Dg: +0 SELECT swaps, +2 soul-page swaps, +5 EQUIP swaps
BOX = 0x03006130                # hud.c's mailbox: +6 the label colours (outline | fill << 4)
SND = 0x030062C0                # sound.c: +0x80 + 4g the Aria header group g last got, +0xA0 started, +0xA6 last
SOMA_HP = 0x03006030
SOMA_MP = 0x03006032
SH_MAXMP = 0x0300612A
MAP0 = 0x0600E000
A_SONGS = 0x0827CD38            # vanilla Aria: gSongTable, 8 B a song (+0 its header)
A_FONT_S, A_FONT_SW = 0x08509876, 0x080E2EC0   # vanilla Aria: the small font and its widths (m9 3)
A_ITEM_ROTTEN = 0x0804B472      # vanilla Aria sub_0804B36C: movs r0, #0xCC; lsls r0, r0, #1 (0x198)
A_ITEM_REFUSE = 0x0804B47A      # movs r0, #0xEF
A_ITEM_USED = 0x0804B482        # movs r0, #0xF8
A_RUNE_CMP, A_RUNE_MASK, A_MP_MASK = 0x08021BE2, 0x08021C04, 0x08021BEA
A_CHAOS_CMP = 0x08021C1C        # vanilla Aria: cmp r0, #0x2C (the accessory byte against the Chaos Ring), then MP = max
ROTTEN = 23                     # Aria's item 23, Rotten Meat (type 3)
GLYPH = {"A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11), "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E)}
CDG = 0x0203F2F0                # src/aria/doppel.c struct Dg: +2 set, +3..+8 the other set, +E EQUIP swaps
A_PB = 0x0201325C
FIG = 0x020131EE


def mutation():
    m = os.environ.get("SOMA_MENU_R5_MUTATE", "")
    if m and m not in MUT_DEFINES:
        raise ValueError("SOMA_MENU_R5_MUTATE must be one of %s" % ", ".join(MUT_DEFINES))
    return m


def aria_at(img, a, n):
    o = SM.aria_offset(a)
    return img[o:o + n]


def thumb_imm(img, a):
    """The 8-bit immediate of a Thumb `movs r0, #imm` / `cmp r0, #imm` at vanilla Aria address a, and its opcode byte."""
    lo, hi = aria_at(img, a, 2)
    return lo, hi


def tile_nibbles(b):
    """A 4bpp tile's 64 pixels, row by row."""
    return [[(b[y * 4 + x // 2] >> (4 * (x & 1))) & 15 for x in range(8)] for y in range(8)]


def ink_mask(px, colour):
    return [sum(1 << (7 - x) for x in range(8) if px[y][x] == colour) for y in range(8)]


def station_letter(t):
    """The letter in OBJ tile 0x7A by its fill colour (hud.c put_glyph: glyph rows 1-7, columns 1-5)."""
    fill = t.read(BOX + 6, 8) >> 4
    m = ink_mask(tile_nibbles(t.mem(0x06010000 + 0x7A * 32, 32)), fill)
    for k, g in GLYPH.items():
        if m == [0] + [v << 2 for v in g]:
            return k
    return m


def station(img, out, want):
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    P, r = [], {}
    p = AP.Play(t, P)
    rom = open(img, "rb").read()
    try:
        SW.to_station(t, p, P)
        SW.warp(t, 0, door_to(0, 8))
        t.run(60)
        SM.give(t)
        t.write(PB + 0xAC + 0x29 - 0x19, 8, 1)       # the Rune Ring owned
        t.write(PB + 0x38 + ROTTEN, 8, 2)            # two Rotten Meat
        t.run(30)

        # ---- hud: his set's letter beside the MP counter
        o5 = struct.unpack("<HHH", t.mem(0x07000000 + 5 * 8, 6))
        r["hud"] = h = {"oam5": [o5[0] & 0xFF, o5[1] & 0x1FF, o5[2] & 0x3FF, o5[2] >> 12], "letter": station_letter(t),
                        "status": list(t.mem(ST, 2))}
        t.shot(os.path.join(out, "S-1-hud-A.png"))
        want(h["oam5"] == [6, 0x55, 0x7A, 3] and h["letter"] == "A",
             "hud: no \"A\" beside his HUD (OAM entry 5 at (0x55, 6), tile 0x7A): %r", h)

        # ---- select: SELECT swaps; the letter follows
        SM.press(t, "SELECT", 30)
        r["select"] = s = {"swaps": t.read(SDG, 8), "letter": station_letter(t), "status": list(t.mem(ST, 2)),
                           "worn": list(t.mem(PB + 0x0C, 6))}
        t.shot(os.path.join(out, "S-2-hud-B.png"))
        want(s["swaps"] == 1 and s["status"] == [0xD6, 1] and s["letter"] == "B",
             "select: after SELECT's swap the mark is not \"B\": %r", s)

        # ---- equip: his EQUIP page swaps and shows the mark
        SM.press(t, "START", 40)
        SM.press(t, "DOWN", 8)
        SM.press(t, "A", 40)
        e0 = {"page": SM.am(t)["page"], "mark": DP.mark(t), "worn": list(t.mem(PB + 0x0C, 6))}
        t.shot(os.path.join(out, "S-3-equip-B.png"))
        SM.press(t, "RIGHT", 20)
        e1 = {"mark": DP.mark(t), "worn": list(t.mem(PB + 0x0C, 6)), "equips": t.read(SDG + 5, 8),
              "status": list(t.mem(ST, 2)), "snd": t.read(SND + 0xA6, 16), "page": SM.am(t)["page"]}
        t.shot(os.path.join(out, "S-4-equip-A.png"))
        r["equip"] = {"before": e0, "after": e1}
        want(e0["page"] == 2 and e0["mark"] == [[0x2F8, 7], [0x2FA, 3]],
             "equip: his EQUIP page does not show the mark (\"A\" grey, \"B\" white while he wears B): %r", e0)
        want(e1["equips"] == 1 and e1["status"] == [0xD6, 0] and e1["mark"] == [[0x2F8, 3], [0x2FA, 7]]
             and e1["worn"] != e0["worn"] and e1["snd"] == 0xF4 and e1["page"] == 2,
             "equip: RIGHT on EQUIP's slot column did not swap the sets back to A (the mark, 0xF4): %r", e1)

        # ---- rotten: Aria's sounds for an item that hurts him
        SM.press(t, "B", 30)
        SM.press(t, "DOWN", 8)
        SM.press(t, "A", 30)
        SM.press(t, "RIGHT", 8)
        n0, hp0, c0 = t.read(SND + 0xA0, 16), t.read(SOMA_HP, 16), t.read(PB + 0x38 + ROTTEN, 8)
        cur = SM.am(t)["cur"]
        SM.press(t, "A", 8)
        tab = SM.aria_offset(A_SONGS)
        want_rot = thumb_imm(rom, A_ITEM_ROTTEN)
        sh = aria_at(rom, A_ITEM_ROTTEN + 2, 2)
        aria = {"rotten": want_rot[0] << ((sh[0] >> 6) & 31) if sh[1] == 0x00 else None,
                "refuse": thumb_imm(rom, A_ITEM_REFUSE)[0], "used": thumb_imm(rom, A_ITEM_USED)[0],
                "ops": [want_rot[1], thumb_imm(rom, A_ITEM_REFUSE)[1], thumb_imm(rom, A_ITEM_USED)[1]]}
        hdr = struct.unpack_from("<I", rom, tab + 8 * aria["rotten"])[0] if aria["rotten"] else None
        r["rotten"] = ro = {"cursor": cur, "hp_before": hp0, "hp": t.read(SOMA_HP, 16), "count_before": c0,
                            "count": t.read(PB + 0x38 + ROTTEN, 8), "started": t.read(SND + 0xA0, 16) - n0,
                            "last": t.read(SND + 0xA6, 16), "group7_src": t.read(SND + 0x80 + 4 * 7, 32),
                            "aria": aria, "aria_header_0x198": hdr}
        t.shot(os.path.join(out, "S-5-rotten.png"))
        want(aria["ops"] == [0x20, 0x20, 0x20] and aria["rotten"] == 0x198 and aria["refuse"] == 0xEF
             and aria["used"] == 0xF8, "rotten: the image's copy of Aria's item use is not as read: %r", aria)
        want(cur == 1 and ro["hp"] == 1 and ro["count"] == c0 - 1 and ro["started"] == 2
             and ro["last"] == aria["refuse"] and ro["group7_src"] == hdr,
             "rotten: the Rotten Meat did not play Aria's 0x198 (its own group) and 0xEF: %r", ro)

        # ---- rune: the Rune Ring's regeneration, as Aria's
        SM.press(t, "B", 30)
        SM.press(t, "B", 80)
        ring, mask_r, mask = thumb_imm(rom, A_RUNE_CMP), thumb_imm(rom, A_RUNE_MASK), thumb_imm(rom, A_MP_MASK)
        aria = {"ring": ring[0], "every_ring": mask_r[0] + 1, "every": mask[0] + 1, "ops": [ring[1], mask_r[1], mask[1]]}

        def regen(acc, frames):
            t.write(PB + 0x11, 8, acc)
            t.write(SOMA_MP, 16, 0)
            t.run(1)
            rows, _ = t.frames(frames, ((SOMA_MP, 16),))
            mp = [x["v"][0] for x in rows]
            at = [i for i in range(1, len(mp)) if mp[i] > mp[i - 1]]
            return {"gained": mp[-1] - mp[0], "gaps": sorted({b - a for a, b in zip(at, at[1:])}),
                    "steps": sorted({mp[i] - mp[i - 1] for i in at})}
        r["rune"] = ru = {"aria": aria, "max": t.read(SH_MAXMP, 16), "ring": regen(0x29, 160), "none": regen(0xFF, 200)}
        want(aria["ops"] == [0x28, 0x20, 0x20] and aria["ring"] == 0x29,
             "rune: the image's copy of Aria's regeneration is not as read: %r", aria)
        want(ru["ring"]["gaps"] == [aria["every_ring"]] and ru["ring"]["steps"] == [1]
             and ru["none"]["gaps"] == [aria["every"]] and ru["none"]["steps"] == [1],
             "rune: one MP every %d frames with the Rune Ring and every %d without, as Aria's, is not what he gets: %r",
             aria["every_ring"], aria["every"], ru)

        # ---- chaos: the Chaos Ring's full MP every frame, as Aria's
        ring = thumb_imm(rom, A_CHAOS_CMP)
        t.write(PB + 0xAC + ring[0] - 0x19, 8, 1)    # owned
        t.write(PB + 0x11, 8, ring[0])
        t.write(SOMA_MP, 16, 0)
        rows, _ = t.frames(30, ((SOMA_MP, 16),))
        worn = [x["v"][0] for x in rows]
        t.write(SOMA_MP, 16, 7)
        rows, _ = t.frames(2, ((SOMA_MP, 16),))
        spent = [x["v"][0] for x in rows]
        t.write(PB + 0x11, 8, 0xFF)
        t.write(SOMA_MP, 16, 0)
        rows, _ = t.frames(70, ((SOMA_MP, 16),))
        off = [x["v"][0] for x in rows]
        mx = t.read(SH_MAXMP, 16)
        r["chaos"] = ch = {"aria": {"ring": ring[0], "op": ring[1]}, "max": mx, "worn": sorted(set(worn)),
                           "spent": spent, "off": [off[0], off[-1]]}
        want(ring == (0x2C, 0x28), "chaos: the image's copy of Aria's Chaos Ring test is not as read: %r", ring)
        want(mx > 7 and ch["worn"] == [mx] and spent == [mx, mx] and off[0] == 0 and 0 < off[-1] < mx,
             "chaos: with the Chaos Ring his MP is not at its maximum every frame (and with it off back to the "
             "regeneration): %r", ch)
    finally:
        t.close()
    r["play_problems"] = P
    return r


def soma_menu_r5(check="soma-menu-r5", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = mutation()
    img, info = build_image(check, mut, MUT_DEFINES, base)
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["S"] = station(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


# ---------------------------------------------------------------- the castle

def castle_glyph(img, t, ch):
    """The tile aria_dg_hud draws for ch: Aria's small-font glyph from the image (rows 0-6 at rows 1-7) in BG row 13's
    lightest colour, edged in its darkest (palette RAM)."""
    g = aria_at(img, A_FONT_S + 10 * (ord(ch) - 0x20), 10)
    w = aria_at(img, A_FONT_SW + 4 * (ord(ch) - 0x20), 4)
    pal = t.mem(0x05000000 + 13 * 32, 32)
    lum = [sum(((pal[2 * k] | pal[2 * k + 1] << 8) >> s) & 31 for s in (0, 5, 10)) for k in range(16)]
    fill = max(range(1, 16), key=lambda k: (lum[k], -k))
    edge = min(range(1, 16), key=lambda k: (lum[k], k))
    mask = (0xFF00 >> w[1]) & 0xFF
    rows = [0] + [((g[r] << w[0]) & mask) for r in range(7)]
    out = []
    for r in range(8):
        near = 0
        for k in range(max(0, r - 1), min(7, r + 1) + 1):
            near |= rows[k] | (rows[k] << 1) | (rows[k] >> 1)
        near &= 0xFF & ~rows[r]
        out.append([fill if rows[r] & (0x80 >> x) else edge if near & (0x80 >> x) else 0 for x in range(8)])
    return out, fill, edge


def castle_hud(t, img, ch):
    tile = tile_nibbles(t.mem(0x06000000 + 0x38 * 32, 32))
    want_tile, fill, edge = castle_glyph(img, t, ch)
    return {"cell": t.read(MAP0 + 2 * (3 * 32 + 4), 16), "same": tile == want_tile, "fill": fill, "edge": edge}


def castle(img_path, info, out, want):
    img = open(img_path, "rb").read()
    P = []
    s = Session(out, "C", img_path, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    r = {}
    try:
        r["new"] = H.new_game(p, 1, P, "C New as Soma")
        p.aria_ctl()
        DP.give(t)
        p.run(30)
        wa = DP.worn(t)

        # ---- hud
        r["hud"] = h = castle_hud(t, img, "A")
        h["dg"] = DP.dg(t)
        t.shot(os.path.join(out, "C-1-hud-A.png"))
        want(h["cell"] == 0xD038 and h["same"], "hud: no \"A\" beside Aria's HUD (BG0 cell (4, 3), tile 0x38): %r", h)

        # ---- select, and the map
        DP.sel(p)
        q = r["select"] = {"hud": castle_hud(t, img, "B"), "dg": DP.dg(t)}
        t.shot(os.path.join(out, "C-2-hud-B.png"))
        want(q["dg"]["set"] == 1 and q["hud"]["cell"] == 0xD038 and q["hud"]["same"],
             "select: after SELECT's swap the mark is not \"B\": %r", q)
        DP.sel(p, "UP", 40)
        q["map"] = {"sub": t.read(DP.A_SUB, 8), "cell": t.read(MAP0 + 2 * (3 * 32 + 4), 16),
                    "bg0cnt": t.read(0x04000008, 16)}
        t.shot(os.path.join(out, "C-3-map.png"))
        DP.press(p, "B", 90)
        p.aria_ctl()
        p.run(10)
        q["after_map"] = castle_hud(t, img, "B")
        want(q["map"]["sub"] != 1 and q["map"]["cell"] != 0xD038 and q["after_map"]["cell"] == 0xD038
             and q["after_map"]["same"], "select: the map shows the mark, or play does not after it: %r", q)

        # ---- equip: Aria's EQUIP page swaps and shows the mark
        DP.press(p, "START", 60)
        DP.press(p, "DOWN", 10)
        DP.press(p, "A", 60)
        e0 = {"mark": DP.mark(t), "worn": DP.worn(t), "dg": DP.dg(t)}
        t.shot(os.path.join(out, "C-4-equip-B.png"))
        DP.press(p, "RIGHT", 30)
        e1 = {"mark": DP.mark(t), "worn": DP.worn(t), "dg": DP.dg(t), "equips": t.read(CDG + 0xE, 8),
              "figs": DP.figs(t), "att_cells": [t.read(MAP0 + 2 * (2 * 32 + c), 16) & 0x3FF for c in range(19, 28)]}
        t.shot(os.path.join(out, "C-5-equip-A.png"))
        att = "".join(str(c - 0x300) for c in e1["att_cells"] if 0x300 <= c <= 0x309)
        r["equip"] = {"before": e0, "after": e1, "att": att}
        want(e0["mark"] == [[0x1F8, 7], [0x1FA, 3]],
             "equip: Aria's EQUIP page does not show the mark (\"A\" grey, \"B\" white while he wears B): %r", e0)
        want(e1["equips"] == 1 and e1["dg"]["set"] == 0 and e1["worn"] == wa and e1["mark"] == [[0x1F8, 3], [0x1FA, 7]]
             and att == str(e1["figs"][0]),
             "equip: RIGHT on EQUIP's slot column did not put A back on with the page redrawn (ATT %r): %r", att, e1)
        DP.press(p, "B", 60)
        DP.press(p, "B", 90)
        p.aria_ctl()
        p.run(10)
        r["equip"]["hud"] = castle_hud(t, img, "A")
        want(r["equip"]["hud"]["cell"] == 0xD038 and r["equip"]["hud"]["same"],
             "equip: back in play the HUD's mark is not \"A\": %r", r["equip"]["hud"])
    finally:
        r["session"] = s.close()
    r["session"].pop("events", None)
    r["session"].pop("final", None)
    for x in P:
        want(False, "%s", x)
    return r


def doppel_castle_r5(check="doppel-castle-r5", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = mutation()
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut:
        opts["defines"] = {MUT_DEFINES[mut]: 1}
    img, info = C.build_variant(check + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                                hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["C"] = castle(img, info, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-menu-r5": soma_menu_r5, "doppel-castle-r5": doppel_castle_r5}
