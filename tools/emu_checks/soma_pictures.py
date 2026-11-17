"""The souls' pictures on the station (docs/design/m8-soma-mode.md 35 to 37, 39, 40): src/soma/combat.c ghost_draw,
md_draw, armor_draw, the Slime's head and trail, and their tiles in Samus's beam rows (OBJ tiles 0x88-0x8F, 0xA8-0xAF the Giant Ghost and Flying Armor;
0x90-0x99, 0xB0-0xB9 Mandragora).

soma-pictures           vanilla base; the soma-life image (hero units, the test unit hero-probe). Two tracer sessions.
  Soma: New with SOMA; his record from Aria's own player block with Giant Ghost (blue 6) and Mandragora (red 38) owned
  and equipped, maximum MP and MP 200; a hand-over to Sector 1's west tube room, a step right.
  G: R, 130 frames, R again (frame 120), 20 frames. Each frame the hardware OAM: his body's top part (tile 0, row 0)
     and the ghost's entries (tiles 0x88/0x8C, row 2) give the ghost's place against his body, its flip and, while it
     grows or shrinks, its scale. Compared frame by frame with Aria's own (tools/spikes/soma-mode/ghost_frames.py,
     facing right, the same frame count from the press): nothing on frame 0; frames 1-8 growing k/8 (x 16 or 17 px,
     y 29 ... 18 px from his body's top-left); then plain at (16, 15), flipped against his facing every 3 frames with
     a 1 px step; after R again 7 frames shrinking 7/8 ... 1/8, then gone. The ghost's 16 tiles in VRAM are Aria's
     cell (read from the user's Aria ROM) while it shows; his palette row 2 holds its colours.
  M: a tap LEFT (he turns), UP+B, 80 frames: each frame the entries of tiles 0x90-0x99 (row 2) give Mandragora's
     stalk phase and leaf cell (its four mirrored places, or the two diagonal ones), compared with Aria's frame table
     (mandragora_frames.py, thrown left: the same codes as the unit's MD_PIC, written out here from the measurement);
     the leaf tiles in VRAM are the sheet's cell of the frame.
  A: Flying Armor put in place of the ghost (struct Guard's blue soul), R held 60 frames and let go: compared with
     Aria's (armor_frames.py, facing left): nothing on frame 0, then its first cell for 10 frames, its second for 10
     and so on to frame 60, 28 px on from his body's left, mirrored, 1 (2) px above its top; gone from frame 61. The
     tiles are the sheet's cell of the frame and row 2 holds its colours.
  BU: Buer put in place of the armour, R, 48 frames: compared with Aria's (buer_frames.py): the wheels' tiles hold the
     sheet's cell ((f - 1) / 4) mod 8 (its animation); flames: none before frame 4, then 2, and 4 on the two frames
     after each fourth (two generations of 6 frames), each new one at its wheel's top-left plus 3 to 5 px across; the
     flame tiles hold Aria's three cells with their colours put on Buer's nearest.
  S: the Slime put in place of Mandragora (struct Cmb's red soul), thrown right, 60 frames: compared with Aria's
     (slime_frames.py): nothing on the press frame; its head (an 8 x 8 cell) the sheet's (0, 0) for frames 1-10, (0, 1)
     for 11-20 and so on; from frame 10 a trail of 8 cells exactly at the head's places of the 8 frames before, the
     cells (1, 0) twice, (1, 1) twice, (2, 0) twice, (2, 1) twice (before frame 10 at least 7, at the head's earlier
     places or its first); tiles 0x84, 0x85, 0xA4, 0xA5, 0x9A, 0xBA hold those sheet cells.
  Every frame of the three: no entry of anyone else uses tiles 0x88-0x99 or 0xA8-0xB9 (measured free while he plays).
  Samus: New with SAMUS, the same room as Samus, B pressed a few times: her beam is drawn from her rows, and none of
  rows 4-5's tiles 0x88-0x99/0xA8-0xB9 holds a tile of the ghost's, Mandragora's or the armour's (Samus
  untouched).
soma-pictures-mars-demo The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_PICTURES_MUTATE): noghost (SC_MUT_NO_GHOST_PIC: the ghost not drawn), nomandragora
(SC_MUT_NO_MD_PIC), noarmor (SC_MUT_NO_ARMOR_PIC), notrail (SC_MUT_SLIME_NO_TRAIL) and noflames
(SC_MUT_BUER_NO_FLAMES: one wheel cell, no flames) must each make the check fail.
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play

TUBE_ROOM = 0x0001
GHOST, MANDRAGORA, MD_BYTE, ARMOR = 6, 37, 38, 1
GUARD = 0x030061C4                  # combat.c struct Guard: +0 on, +1 the blue soul
ARIA_ARMOR = 0x0825E090             # vanilla Aria: Flying Armor's sheet (two 32 x 32 cells, rows 0x200 apart)
ARIA_SLIME = 0x0825F31C             # vanilla Aria: the Slime's sheet (rows 0x200 apart)
ARIA_BUER, ARIA_FLAME, ARIA_FLAME_PAL = 0x081E0168, 0x081C2018, 0x08209A60   # Buer's 8 cells; the flames' 3; row 7
BUER = 4
CMB, SOMA_MP, SLIME = 0x03006200, 0x03006032, 32    # combat.c struct Cmb (+5 the red soul); his MP; the Slime's byte
SL_HEAD = 0x84                      # its head's two cells 0x84, 0x85; its trail's 0xA4, 0xA5, 0x9A, 0xBA
SL_DOTS = (0xA4, 0xA5, 0x9A, 0xBA)
SL_DOTS_ORDER = (0xA4, 0xA4, 0xA5, 0xA5, 0x9A, 0x9A, 0xBA, 0xBA)
SL_VRAM = (0x84, 0x85, 0xA4, 0xA5, 0x9A, 0xBA)     # the sheet's (0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (2, 1)
SOMA_ON = 0x03006000
PIC = 0x030061EC                    # combat.c struct Pic: +0 gage, +1 gleave, +2 gdrawn, +4 mdrawn, +6 mleaf
ARIA_GHOST, ARIA_MD_SHEET = 0x081E09AC, 0x081D892C    # vanilla Aria: the ghost's cell, Mandragora's sheet (rows 0x200)
GH_TILE, MD_LEAF, MD_STALK = 0x88, 0x90, 0x98
OURS = set(range(0x88, 0x9A)) | set(range(0xA8, 0xBA))
# Aria, measured (ghost_frames.py FACE=right): y of the growing picture's top from his body's top, k = 1..8
GH_DY = [None, 29, 27, 26, 24, 22, 21, 19, 18]
# Aria, measured (mandragora_frames.py, thrown left), per screen frame from the press: bit 0 the stalk's phase, bits
# 1-3 the leaf (1 bud 16, 2 and 3 small 16, 4 and 5 big 32, 6 and 7 the two diagonals), 0x80 nothing
ARIA_MD_PIC = [0x80, 0, 0, 0, 1, 1, 1, 0, 0, 0, 3, 3, 3, 4, 4, 4, 7, 7, 7, 8, 8, 7, 7, 8, 8, 4, 4, 11, 11, 8, 8, 11, 11,
           13, 13, 14, 14, 11, 11, 8, 8, 11, 11, 13, 13, 14, 14, 11, 11, 8, 8, 11, 11, 13, 13, 14, 14, 11, 11, 8, 8,
           11, 11, 0x80, 13, 0x80, 14, 0x80, 11, 0x80, 8, 0x80]
MD_LEAF_RC = {1: (2, 10, 16), 2: (0, 10, 16), 3: (0, 8, 16), 4: (0, 4, 32), 5: (0, 0, 32), 6: (0, 12, 32),
              7: (0, 12, 32)}
DIMS = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (1, 2): (32, 16), (2, 0): (8, 16)}


def oam(t):
    raw = t.mem(0x07000000, 1024)
    out = []
    for i in range(128):
        a0, a1, a2 = (raw[i * 8 + k] | raw[i * 8 + k + 1] << 8 for k in (0, 2, 4))
        if (a0 & 0x300) == 0x200:
            continue
        x, y = a1 & 0x1FF, a0 & 0xFF
        e = {"i": i, "x": x - 512 if x >= 256 else x, "y": y - 256 if y >= 160 else y, "tile": a2 & 0x3FF,
             "pal": a2 >> 12, "shape": a0 >> 14, "size": a1 >> 14, "aff": bool(a0 & 0x100)}
        if e["aff"]:
            m = (a1 >> 9) & 31
            e["pa"] = int.from_bytes(raw[(m * 4) * 8 + 6:(m * 4) * 8 + 8], "little", signed=True)
            e["h"] = e["v"] = 0
        else:
            e["h"], e["v"] = (a1 >> 12) & 1, (a1 >> 13) & 1
        out.append(e)
    return out


def body_of(es):
    b = [e for e in es if e["tile"] == 0 and e["pal"] == 0 and e["shape"] == 1 and e["size"] == 3]
    return (b[0]["x"], b[0]["y"]) if b else None


def ghost_seen(es, bx, by):
    """The ghost's place (x, y of its 32 x 32 top-left against his body), flip and scale k (8 plain), or None."""
    g = [e for e in es if e["tile"] in (GH_TILE, GH_TILE + 4) and e["pal"] == 2]
    top = [e for e in g if e["tile"] == GH_TILE]
    bot = [e for e in g if e["tile"] == GH_TILE + 4]
    if not top or not bot:
        return None, g
    a, b = top[0], bot[0]
    if a["aff"]:
        k = (b["y"] - a["y"]) // 2
        return {"dx": a["x"] - bx, "dy": (a["y"] + b["y"]) // 2 - 8 - by, "k": k, "pa": a["pa"]}, g
    return {"dx": a["x"] - bx, "dy": min(a["y"], b["y"]) - by, "k": 8, "h": a["h"], "v": a["v"],
            "split": b["y"] - a["y"]}, g


def ghost_want(f, fr):
    """Aria's ghost on screen frame f facing right (fr: the frame R was pressed again); "any" where Aria shows a picture
    scaled to almost nothing (its last frame)."""
    if f > fr:
        k = 8 - (f - fr)
        if k < 0:
            return None
        if k == 0:
            return "any"
        return {"k": k, "dy": GH_DY[k], "dx": (16, 17)}
    if f == 0:
        return None
    if f <= 8:
        return {"k": f, "dy": GH_DY[f], "dx": (16, 17)}
    m = ((f - 7) // 3) & 1
    return {"k": 8, "plain": True, "dy": 15, "dx": (17,) if m else (16,), "h": m}


def md_seen(es):
    """Mandragora's code as the unit's table has it, read back from the entries, with its centre; or None."""
    mine = [e for e in es if MD_LEAF <= e["tile"] < MD_STALK + 2 and e["pal"] == 2]
    st = [e for e in mine if e["tile"] in (MD_STALK, MD_STALK + 1)]
    lf = [e for e in mine if e["tile"] == MD_LEAF]
    if not st:
        return None, mine
    top = [e for e in st if e["tile"] == MD_STALK and e["h"] == 0]
    low = [e for e in st if e["tile"] == MD_STALK + 1 and e["h"] == 0]
    if not top or not low:
        return {"bad": "stalk"}, mine
    ex, ph = top[0]["x"], 1 if low[0]["y"] - top[0]["y"] == 14 else 0
    ey = top[0]["y"] + 16 - ph
    k = 0
    if lf:
        wide = [e for e in lf if (e["shape"], e["size"]) == (1, 2)]
        if wide:
            quads = sorted({(e["x"] - ex, e["h"], e["v"]) for e in wide})
            k = ("big", len(quads), tuple(quads))
        else:
            k = ("small", len(lf))
    return {"ph": ph, "leaf": k, "ex": ex, "ey": ey}, mine


def tiles(t, first, rows, cols):
    return [bytes(t.mem(0x06010000 + (first + 32 * r + c) * 32, 32)) for r in range(rows) for c in range(cols)]


def soma_session(img, out, want, rom):
    p = Play(img, out, "tmp-p")
    t = p.t
    r = {"ghost": [], "md": [], "armor": [], "buer": [], "slime": [], "foreign": 0}
    ghost_tiles = None
    gh_src = [rom[ARIA_GHOST - 0x08000000 + rr * 0x200 + c * 0x20:][:32] for rr in range(4) for c in range(4)]
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0E] = GHOST
        block[0xF8 + GHOST // 2] |= 1 << (4 * (GHOST & 1))
        block[0x0D] = MD_BYTE
        block[0xC0 + MANDRAGORA // 2] |= 1 << (4 * (MANDRAGORA & 1))
        block[0x24:0x26] = (200).to_bytes(2, "little")
        want(p.put_record(bytes(block), 100, 200) is not None, "the probe could not write his record")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in the tube room (%r)", aid)
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(20)
        # G: the ghost, facing right
        bad, fr = [], 120
        t.keys("R")
        for f in range(150):
            if f in (3, fr + 3):
                t.keys("none")
            if f == fr:
                t.keys("R")
            t.run(1)
            es = oam(t)
            b = body_of(es)
            seen, mine = ghost_seen(es, *(b or (0, 0)))
            r["foreign"] += len([e for e in es if e["tile"] in OURS and e not in mine])
            wantf = ghost_want(f, fr)
            row = {"f": f, "body": b, "seen": seen, "want": wantf}
            ok = True
            if wantf is None:
                ok = seen is None
            elif wantf == "any":
                ok = True
            elif seen is None or b is None:
                ok = False
            else:
                ok = seen["k"] == wantf["k"] and abs(seen["dy"] - wantf["dy"]) <= 1 and seen["dx"] in wantf["dx"]
                if wantf.get("plain"):
                    ok = ok and "h" in seen and seen["dy"] == 15 and seen["h"] == wantf["h"] and seen["split"] == 16
                else:
                    ok = ok and "pa" in seen and seen["pa"] == 2048 // wantf["k"]
            if not ok:
                bad.append(row)
            if f in (2, 6, 40, 123):
                t.shot(os.path.join(out, "G-%03d.png" % f))
            if f == 40:
                ghost_tiles = tiles(t, GH_TILE, 2, 4) + tiles(t, GH_TILE + 4, 2, 4)
                r["row2"] = [t.read(0x05000240 + 2 * i, 16) for i in range(16)]
            r["ghost"].append(row)
        r["ghost_tiles_ok"] = ghost_tiles == gh_src      # rows 0-1 at 0x88/0xA8, rows 2-3 at 0x8C/0xAC
        pal = rom[0x0820B62C - 0x08000000:][:32]
        r["row2_ok"] = all(r["row2"][i] == int.from_bytes(pal[2 * i:2 * i + 2], "little") for i in range(1, 16))
        r["ghost_bad"] = bad[:12]
        r["ghost_bad_n"] = len(bad)
        r["ghost_drawn"] = t.read(PIC + 2, 16)
        want(not bad, "the ghost's picture differs from Aria's on %d frames, first %r", len(bad), bad[:3])
        want(r["ghost_tiles_ok"], "the ghost's tiles in VRAM are not Aria's cell")
        want(r["row2_ok"], "OBJ row 2 does not hold the ghost's colours while it is out: %r", r["row2"])
        # M: Mandragora, thrown to the left
        t.keys("LEFT")
        t.run(2)
        t.keys("none")
        t.run(30)
        bad = []
        t.keys("UP+B")
        for f in range(80):
            if f == 3:
                t.keys("none")
            t.run(1)
            es = oam(t)
            seen, mine = md_seen(es)
            r["foreign"] += len([e for e in es if e["tile"] in OURS and e not in mine])
            code = ARIA_MD_PIC[f] if f < len(ARIA_MD_PIC) else 0x80
            row = {"f": f, "seen": seen, "want": code}
            if code & 0x80:
                ok = seen is None
            elif seen is None or "bad" in seen:
                ok = False
            else:
                k = code >> 1
                ok = seen["ph"] == code & 1
                if k == 0:
                    ok = ok and seen["leaf"] == 0
                elif MD_LEAF_RC[k][2] == 16:
                    ok = ok and seen["leaf"] == ("small", 4)
                else:
                    lf = seen["leaf"]
                    if k in (6, 7):
                        # thrown left: 6 the quadrants (+0, h) and (-32, v); 7 (-32, none) and (+0, h+v)
                        wantq = ((-32, 0, 1), (0, 1, 0)) if k == 6 else ((-32, 0, 0), (0, 1, 1))
                    else:
                        wantq = ((-32, 0, 0), (-32, 0, 1), (0, 1, 0), (0, 1, 1))
                    ok = ok and lf != 0 and lf[0] == "big" and lf[2] == tuple(sorted(wantq))
                if ok:
                    rr, cc, n = MD_LEAF_RC[k] if k else (2, 10, 16)
                    if k:
                        want_t = [rom[ARIA_MD_SHEET - 0x08000000 + (rr + i) * 0x200 + (cc + j) * 0x20:][:32]
                                  for i in range(n // 8) for j in range(n // 8)]
                        got = []
                        for i in range(n // 8):
                            for j in range(n // 8):
                                got.append(bytes(t.mem(0x06010000 + (MD_LEAF + (i & 2) * 2 + 32 * (i & 1) + j) * 32,
                                                       32)))
                        ok = got == want_t
                        if not ok:
                            row["tiles"] = "differ"
            if not ok:
                bad.append(row)
            if f in (8, 16, 30, 50):
                t.shot(os.path.join(out, "M-%02d.png" % f))
            r["md"].append(row)
        r["md_bad"] = bad[:12]
        r["md_bad_n"] = len(bad)
        r["md_drawn"] = t.read(PIC + 4, 16)
        want(not bad, "Mandragora's picture differs from Aria's on %d frames, first %r", len(bad), bad[:3])
        # A: Flying Armor (blue 1) in place of the ghost (struct Guard +1, the blue soul his record gave), facing left
        t.write(GUARD + 1, 8, ARMOR)
        t.run(80)
        bad = []
        t.keys("R")
        for f in range(70):
            if f == 60:
                t.keys("none")
            t.run(1)
            es = oam(t)
            b = body_of(es)
            seen, mine = ghost_seen(es, *(b or (0, 0)))
            r["foreign"] += len([e for e in es if e["tile"] in OURS and e not in mine])
            cell = ((f - 1) // 10) & 1
            wantf = None if f == 0 or f > 60 else {"dx": 28, "dy": -1 - cell, "h": 1, "cell": cell}
            row = {"f": f, "body": b, "seen": seen, "want": wantf}
            if wantf is None:
                ok = seen is None
            else:
                ok = (seen is not None and b is not None and "h" in seen and seen["dx"] == 28
                      and seen["dy"] == wantf["dy"] and seen["h"] == 1 and seen["split"] == 16)
                if ok:
                    src = [rom[ARIA_ARMOR - 0x08000000 + cell * 0x80 + rr * 0x200 + c * 0x20:][:32]
                           for rr in range(4) for c in range(4)]
                    ok = tiles(t, GH_TILE, 2, 4) + tiles(t, GH_TILE + 4, 2, 4) == src
                    if not ok:
                        row["tiles"] = "differ"
            if not ok:
                bad.append(row)
            if f == 15:
                t.shot(os.path.join(out, "A-015.png"))
                r["row2_armor"] = [t.read(0x05000240 + 2 * i, 16) for i in range(16)]
            r["armor"].append(row)
        pal = rom[0x0825E918 - 0x08000000:][:32]
        r["row2_armor_ok"] = all(r["row2_armor"][i] == int.from_bytes(pal[2 * i:2 * i + 2], "little")
                                 for i in range(1, 16))
        r["armor_bad"] = bad[:12]
        r["armor_bad_n"] = len(bad)
        want(not bad, "Flying Armor's picture differs from Aria's on %d frames, first %r", len(bad), bad[:3])
        want(r["row2_armor_ok"], "OBJ row 2 does not hold the armour's colours while it is out")
        # BU: Buer (blue 4) in place of the armour: its wheels' animation and its flames
        t.write(GUARD + 1, 8, BUER)
        t.run(20)
        bad = []
        sheet = [b"".join(rom[ARIA_BUER - 0x08000000 + 0x40 * n + rr * 0x200:][:0x40] for rr in range(2))
                 for n in range(8)]
        fpal = [int.from_bytes(rom[ARIA_FLAME_PAL - 0x08000000 + 2 * i:][:2], "little") for i in range(16)]
        bpal = [int.from_bytes(rom[0x0820B608 - 0x08000000 + 2 * i:][:2], "little") for i in range(16)]
        cmap = [0] + [min(range(1, 16), key=lambda j: (sum(((fpal[i] >> s_ & 31) - (bpal[j] >> s_ & 31)) ** 2
                                                           for s_ in (0, 5, 10)), j)) for i in range(1, 16)]
        fl_want = [bytes(cmap[b & 15] | cmap[b >> 4] << 4 for b in rom[ARIA_FLAME - 0x08000000 + 0x20 * n:][:32])
                   for n in range(3)]     # 0xA1, 0xA2, 0xA3
        t.keys("R")
        for f in range(48):
            if f == 3:
                t.keys("none")
            t.run(1)
            es = oam(t)
            wh = [e for e in es if e["tile"] == 0x86 and e["pal"] == 2]
            fl = [e for e in es if e["tile"] in (0x9B, 0xBB, 0xBC) and e["pal"] == 2]
            cell = bytes(t.mem(0x06010000 + 0x86 * 32, 64)) + bytes(t.mem(0x06010000 + 0xA6 * 32, 64))
            n_cell = sheet.index(cell) if cell in sheet else None
            row = {"f": f, "wheels": [(e["x"], e["y"]) for e in wh], "cell": n_cell,
                   "flames": [(e["x"], e["y"], e["tile"]) for e in fl]}
            ok = f == 0 or (len(wh) == 2 and n_cell == ((f - 1) // 4) % 8)
            nfl = 0 if f < 4 else (4 if f >= 8 and f % 4 in (0, 1) else 2)
            ok = ok and len(fl) == nfl
            if ok and f >= 4 and f % 4 == 0:
                new = [e for e in fl if e["tile"] == 0x9B and any(3 <= e["x"] - w["x"] <= 5 and e["y"] == w["y"]
                                                                  for w in wh)]
                row["new"] = len(new)
                ok = len(new) == 2
            if ok and f == 20:
                got = [bytes(t.mem(0x06010000 + tl * 32, 32)) for tl in (0xBC, 0xBB, 0x9B)]
                ok = got == fl_want
                row["flame_tiles_ok"] = ok
            if not ok:
                bad.append(row)
            if f == 20:
                t.shot(os.path.join(out, "BU-020.png"))
            r["buer"].append(row)
        t.keys("R")
        t.run(3)
        t.keys("none")
        t.run(30)
        r["buer_bad"] = bad[:12]
        r["buer_bad_n"] = len(bad)
        want(not bad, "Buer's wheels or flames differ from Aria's on %d frames, first %r", len(bad), bad[:3])
        t.write(GUARD + 1, 8, 0)
        # S: the Slime (red 32) in place of Mandragora (struct Cmb +5, the red soul his record gave), thrown right
        t.write(CMB + 5, 8, SLIME)
        t.write(SOMA_MP, 16, 200)
        t.keys("RIGHT")
        t.run(2)
        t.keys("none")
        t.run(30)
        bad, heads = [], {}
        sl_src = [rom[ARIA_SLIME - 0x08000000 + o:][:32] for o in (0, 0x20, 0x200, 0x220, 0x400, 0x420)]
        t.keys("UP+B")
        for f in range(60):
            if f == 3:
                t.keys("none")
            t.run(1)
            es = oam(t)
            hd = [e for e in es if e["tile"] in (SL_HEAD, SL_HEAD + 1) and e["pal"] == 2]
            dots = [e for e in es if e["tile"] in SL_DOTS and e["pal"] == 2]
            row = {"f": f, "head": [(e["x"], e["y"], e["tile"], e["h"]) for e in hd],
                   "dots": [(e["x"], e["y"], e["tile"]) for e in dots]}
            if f == 0:
                ok = not hd and not dots
            else:
                ok = len(hd) == 1 and hd[0]["tile"] == SL_HEAD + (((f - 1) // 10) & 1) and hd[0]["h"] == 0
                if ok:
                    heads[f] = (hd[0]["x"], hd[0]["y"])
                    want_d = [(heads[max(f - k, 1)][0], heads[max(f - k, 1)][1], SL_DOTS_ORDER[k - 1])
                              for k in range(1, 9)]
                    got = [(e["x"], e["y"], e["tile"]) for e in dots]
                    ok = got == want_d if f >= 10 else all(g in want_d for g in got) and len(got) >= 7
            if ok and f == 20:
                got_t = [bytes(t.mem(0x06010000 + tl * 32, 32)) for tl in SL_VRAM]
                ok = got_t == sl_src
                row["tiles_ok"] = ok
            if not ok:
                bad.append(row)
            if f == 20:
                t.shot(os.path.join(out, "S-020.png"))
            r["slime"].append(row)
        r["slime_bad"] = bad[:12]
        r["slime_bad_n"] = len(bad)
        want(not bad, "the Slime's picture differs from Aria's on %d frames, first %r", len(bad), bad[:3])
        want(r["foreign"] == 0, "%d entries of someone else used tiles 0x88-0x99/0xA8-0xB9 while he played",
             r["foreign"])
    finally:
        t.close()
    return r


def samus_session(img, out, want, rom):
    p = Play(img, out, "tmp-ps")
    t = p.t
    r = {}
    ours = {rom[ARIA_GHOST - 0x08000000 + rr * 0x200 + c * 0x20:][:32] for rr in range(4) for c in range(4)}
    ours |= {rom[ARIA_MD_SHEET - 0x08000000 + rr * 0x200 + c * 0x20:][:32] for rr in range(4) for c in range(16)}
    ours |= {rom[ARIA_ARMOR - 0x08000000 + rr * 0x200 + c * 0x20:][:32] for rr in range(4) for c in range(8)}
    ours.discard(bytes(32))
    try:
        p.new(soma=False)
        want(p.fusion_lit(), "Samus: no lit Fusion frame after New with SAMUS")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit() and t.read(SOMA_ON, 8) == 0, "Samus: no arrival as Samus in the "
             "tube room (%r)", aid)
        beam = 0
        for _ in range(4):
            t.keys("B")
            t.run(2)
            t.keys("none")
            for _ in range(10):
                t.run(1)
                beam += len([e for e in oam(t) if 0x80 <= e["tile"] < 0xC0])
        vram = tiles(t, 0x88, 2, 18)
        r["beam_entries"] = beam
        r["ours_in_rows"] = sum(1 for b in vram if b in ours)
        t.shot(os.path.join(out, "S-beam.png"))
        want(beam > 0, "Samus's beam was not drawn from her rows")
        want(r["ours_in_rows"] == 0, "%d of rows 4-5's tiles hold the souls' pictures while Samus plays",
             r["ours_in_rows"])
    finally:
        t.close()
    return r


MUT_DEFINES = {"noghost": "SC_MUT_NO_GHOST_PIC", "nomandragora": "SC_MUT_NO_MD_PIC", "noarmor": "SC_MUT_NO_ARMOR_PIC",
               "notrail": "SC_MUT_SLIME_NO_TRAIL", "noflames": "SC_MUT_BUER_NO_FLAMES"}


def soma_pictures(check="soma-pictures", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_PICTURES_MUTATE", "")
    name = "soma-pictures" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={MUT_DEFINES[mut]: 1} if mut else None, **C.base_opts(base))
    rom = open(C.rom("aria"), "rb").read()
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["soma"] = soma_session(img, out, want, rom)
    res["samus"] = samus_session(img, out, want, rom)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-pictures": soma_pictures,
          "soma-pictures-mars-demo": lambda: soma_pictures("soma-pictures-mars-demo", "mars-demo")}
