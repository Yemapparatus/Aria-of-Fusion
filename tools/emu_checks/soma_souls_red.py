"""Lane O, the other souls (docs/design/m8-soma-souls.md 5, 6): the first canister's red souls on the station, thrown
with UP+B. src/soma/souls.c (souls_red_*) and its hooks in combat.c (marked "Lane O").

soma-souls-red       vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New
  with SOMA; his record written from Aria's own player block with the Bat (red soul 1, byte 2) owned and equipped and
  MP 80; a hand-over to s1-save-room and the walk to Sector 1 room 21 (as soma-faults S), so he faces left. The room's
  sprite in slot 1 is given health 999 and kept on the soul (his HP and Fusion's invincibility timer held: its touch is
  not what is measured). The yardstick is Aria, measured in the castle (tools/spikes/soma-souls/red_soul.py, the room
  of 0x8001, thrown left) and read (SkillBatUse, the thrower Skill_Skeleton_..._BomberArmor_Use; m8-soma-souls.md 5).
  B  The Bat. Two missile blocks (clip 0x54) are put in the room's clipdata in RAM: one in the row or column of the
     ring's centre, the air cell there that a box reaches latest (at least Aria's 32 x 32 of frame 10), and one in its
     row that no box reaches. UP+B: MP falls by the table's cost (5); slot 0 is the Bat (this file's kind) from the
     press frame, at his whole pixel and 26 px above his feet, and stays 17 frames (Aria's), not moving; the sprite
     kept on it loses health once, on the frame its box first exists (Aria's frame 4), as much as combat.c counts
     dealt; the first block breaks on the frame Aria's box first reaches its cell (its boxes: 16, 32, 48 px from
     frames 4, 10, 12, 64 px on frame 16), the other stays. Hardware OAM, frame by frame after the press, shows Aria's
     picture: on frames 1 to 17 the cells Aria showed, relative to the ring's centre on screen (one 8 x 8 cell, then
     four quadrants mirrored, each cell pulled in for two frames and at its place for two; a 32 x 32 quadrant is two
     32 x 16 entries on the station), and nothing on frame 18; on the frames a cell is first shown the OBJ tiles hold
     that cell of Aria's sheet (read from the image through Aria's soul graphics table, entry 3); OBJ row 2 holds the
     sheet's colours.
  S  The Skeleton (his red soul poked to byte 3 in combat.c's state). A missile block on the bone's path (its cell at
     frame 10 of Aria's track). UP+B: MP falls by 8; slot 0 is the bone, made 8 px in front and 26 px above his feet;
     its place relative to his whole pixel, every frame of its flight, is Aria's arithmetic from the thrower's variant
     3 read from the image (vx 0.5, vy -4, gravity 0.125: each frame vy += g, then the move) and equals Aria's
     measured places for the first frames; its OAM entry is a 16 x 16 affine entry (not double size) 8 px up and left
     of its place on the frame before, and its matrix on frames 1 to 5 is Aria's measured one ([-246, 68, 68, 246],
     [-219, 131, 131, 219], [-176, 185, 185, 176], [-120, 225, 225, 120], [-56, 249, 249, 56]); it goes the frame after
     its whole-pixel place on screen is more than 48 px below it; the block on its path breaks; the sprite kept on it
     loses health once; its tiles are the cell at its sheet's start (gfx entry 7, the variant's +0xC).
  M  The Merman (his red soul poked to byte 4; m8-soma-souls.md 6). A missile block on the last drop's path (its cell
     at frame 8). UP+B: MP falls by 14; slot 0 is the Merman from the press frame until the frame after its last drop
     is 32 px off the screen (each drop's place by Aria's arithmetic, which equals Aria's measured drops at frames 0,
     1, 15, 16, 17, 30 and 45); hardware OAM on frames 1-20 is exactly the five 16 x 8 drops (8 px left and 5 px up of
     their places of the frame before, flipped, the two cells by turns every two frames) and on frames 1-5 the 16 x 16
     mouth at his whole pixel (16 px left, 34 up; on 4-5 flipped both ways, 35 up); the OBJ tiles and row 2 are its
     (Aria's soul graphics entry 0); the sprite kept on the middle drop loses health once; the block breaks. Every
     frame of the slot is a frame of its age (a lost frame fails it: five calls a frame lost frames on mars-demo).
soma-souls-red-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_SOULS_RED_MUTATE), each must make the check fail:
  none      SOULS_MUT_RED_NONE: the souls are not built (UP+B swings his weapon, as before).
  noblocks  SOULS_MUT_RED_NO_BLOCKS: they break nothing.
  flat      SOULS_MUT_BONE_FLAT: the bone is not turned.
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, INVINC, TO_ROOM21, SAVE_ROOM, ROOM21
from . import frontend_common as F

SOMA_S = 0x03006000
SOMA_MP = 0x03006032
CMB = 0x03006200                  # combat.c struct Cmb: +5 the red soul, +9 thrown, +0xE soul damage dealt
SPEAR0 = CMB + 0x28               # struct Spear sp[0]: +0 on, +2 age, +3 drawn, +4 x, +8 y (1/1024 px)
ENEMY = 0x03000140 + 0x38         # Fusion sprite slot 1
BG1X, BG1Y = 0x03001228, 0x0300122A
CLIP = (0x0300009C, 0x030000A0)   # gBackgroundsData.pClipDecomp, .clipdataWidth
MISSILE_BLOCK = 0x54
RED_SOULS = 0x080E1598            # vanilla Aria: red soul records, 16 B (+6 cost)
SOUL_GFX = 0x080E13BC             # vanilla Aria: soul graphics, 12 B (tiles, palette, sprites; 4-byte headers)
THROWER = 0x084F12C8              # vanilla Aria: the thrower's variants, 24 B
BAT, SKELETON, MERMAN = 2, 3, 4   # equipped bytes
SO_BAT, SO_BONE, SO_MERMAN = 0x10, 0x11, 0x12
T_BAT, T_BONE = 0x90, 0x80
MUTS = {"none": "SOULS_MUT_RED_NONE", "noblocks": "SOULS_MUT_RED_NO_BLOCKS", "flat": "SOULS_MUT_BONE_FLAT"}

# Aria, measured (red_soul.py Bat): its OAM on frame g after the press, relative to the ring's centre on screen:
# (x, y, cell size, flips 1 h 2 v), and the cell (sheet row, column).
_Q = lambda s, i: [(-i, -s + i, s, 0), (-i, -i, s, 2), (-s + i, -i, s, 3), (-s + i, -s + i, s, 1)]  # noqa: E731
BAT_OAM = {1: [(-4, -4, 8, 1)], 2: [(-4, -4, 8, 1)], 3: _Q(8, 1), 4: _Q(8, 1), 5: _Q(8, 0), 6: _Q(8, 0),
           7: _Q(16, 2), 8: _Q(16, 2), 9: _Q(16, 0), 10: _Q(16, 0), 11: _Q(32, 2), 12: _Q(32, 2), 13: _Q(32, 0),
           14: _Q(32, 0), 15: _Q(32, 3), 16: _Q(32, 3), 17: _Q(32, 0)}
BAT_CELL = {1: (0, 0, 8), 3: (1, 0, 8), 7: (0, 1, 16), 11: (0, 4, 32), 15: (0, 8, 32)}   # first frame shown
BAT_HALF = [0, 0, 0, 0, 8, 8, 8, 8, 8, 8, 16, 16, 24, 24, 24, 24, 32]                    # its box by frame
# (red_soul.py Skeleton): the bone's place relative to his whole pixel, frames 0-5; its matrix on frames 1-5
BONE_ARIA = [(-8.0, -26.0), (-8.5, -29.875), (-9.0, -33.625), (-9.5, -37.25), (-10.0, -40.75), (-10.5, -44.125)]
BONE_MTX = [[-246, 68, 68, 246], [-219, 131, 131, 219], [-176, 185, 185, 176], [-120, 225, 225, 120],
            [-56, 249, 249, 56]]


# (red_soul.py Merman): its five drops' places relative to his whole pixel at frames 0, 1, 15, 16, 17, 30, 45
MER_ARIA = {0: [-6.9922, -7.9844, -8.9766, -9.9688, -10.9609], 1: [-7.9766, -9.9531, -11.9297, -13.9062, -15.8828],
            15: [-20.9375, -35.875, -50.8125, -65.75, -80.6875], 16: [-22.6641, -39.3281, -55.9922, -72.6562, -89.3203],
            17: [-23.5156, -41.0312, -58.5469, -76.0625, -93.5781], 30: [-33.875, -61.75, -89.625, -117.5, -145.375],
            45: [-44.1875, -82.375, -120.5625, -158.75, -196.9375]}
MER_ARIA_Y = {0: -26.0, 1: -26.0, 15: -26.0, 16: -25.875, 17: -25.625, 30: -11.0, 45: 32.125}


def mer_drop(i, a):
    """Drop i's place relative to his whole pixel at frame a, thrown left (Aria's arithmetic, m8-soma-souls.md 6)."""
    n = a + (2 if a >= 16 else 1)
    m = a - 15 if a >= 16 else 0
    return -6 + (i + 1) * (-1024 * n + 4 * n * (n + 1)) / 1024, -26 + 64 * m * (m + 1) / 1024


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


def record(p, soul, mp):
    t = p.t
    block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
    block[0x0D] = soul
    block[0xC0 + (soul - 1) // 2] |= 1 << (4 * ((soul - 1) & 1))
    return p.put_record(bytes(block), 100, mp)


def oam_row2(t):
    """Hardware OAM entries in palette row 2, not hidden: (x, y, w, h, tile, flips, affine, double, matrix)."""
    oam = bytes(t.mem(0x07000000, 1024))
    sizes = (((8, 8), (16, 16), (32, 32), (64, 64)), ((16, 8), (32, 8), (32, 16), (64, 32)),
             ((8, 16), (8, 32), (16, 32), (32, 64)))
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(oam[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 >> 8) & 3 == 2 or (a2 >> 12) != 2 or (a0 >> 14) == 3:
            continue
        w, h = sizes[a0 >> 14][a1 >> 14]
        y, x = a0 & 0xFF, a1 & 0x1FF
        y -= 256 if y >= 160 else 0
        x -= 512 if x >= 256 else 0
        aff = (a0 >> 8) & 1
        out.append((x, y, w, h, a2 & 0x3FF, 0 if aff else (a1 >> 12) & 3, aff, (a0 >> 9) & 1 if aff else 0,
                    (a1 >> 9) & 31 if aff else None))
    return out


def matrix(t, idx):
    m = bytes(t.mem(0x07000000 + 32 * idx, 32))
    return [s16(int.from_bytes(m[o:o + 2], "little")) for o in (6, 14, 22, 30)]


def bat_cells(entries, cx, cy):
    """The station's entries as Aria's cells relative to the centre: a 32 x 32 is two 32 x 16 entries."""
    cells, halves = [], {}
    for x, y, w, h, tile, fl, aff, dbl, mi in entries:
        if not (T_BAT <= tile < T_BAT + 0x28):
            continue
        if (w, h) == (32, 16):
            halves.setdefault((x, fl), []).append(y)
        else:
            cells.append((x - cx, y - cy, w, fl))
    for (x, fl), ys in halves.items():
        if len(ys) == 2 and abs(ys[0] - ys[1]) == 16:
            cells.append((x - cx, min(ys) - cy, 32, fl))
        else:
            cells.append(("half", x - cx, ys, fl))
    return sorted(cells, key=str)


# Round 6's playtest batch (docs/design/m8-soma-souls.md 42.7): Aria's red souls' hit wait N by equipped byte (cvaos
# sub_08042A54(1, N) in each soul's routine, the main object's figure; read), and its rule: a sprite in a soul's box is
# hit again every N + 1 frames while a box meets it (measured in Aria: Nightmare every 21, the Biphron every 13).
ARIA_RED_WAIT = {1: 20, 2: 15, 3: 30, 4: 30, 5: 15, 6: 10, 7: 30, 8: 30, 9: 30, 10: 15, 11: 10, 12: 20, 13: 30,
                 14: 30, 15: 10, 16: 30, 17: 20, 18: 10, 19: 40, 20: 30, 21: 30, 22: 60, 23: 12, 24: 20, 25: 20,
                 26: 15, 27: 20, 28: 20, 29: 20, 30: 10, 31: 20, 32: 15, 33: 20, 34: 20, 35: 15, 36: 15, 37: 12,
                 39: 16, 41: 30, 42: 30, 43: 15, 44: 4, 45: 10, 46: 60, 48: 60, 49: 15, 50: 60, 53: 20}


def rehits_ok(hits, soul, least=2):
    """hits: [(frame, dealt)] of one sprite kept in a soul's box longer than its wait: at least `least`, each N + 1
    frames after the one before (Aria's rule)."""
    gap = ARIA_RED_WAIT.get(soul, 0) + 1
    fs = [f for f, _ in hits]
    return len(fs) >= least and all(b - a == gap for a, b in zip(fs, fs[1:]))


def keep_on(t, x, y):
    """The sprite of slot 1 put with its hitbox's middle at (x, y), Fusion sub-pixels."""
    top, bot = s16(t.read(ENEMY + 0x0A, 16)), s16(t.read(ENEMY + 0x0C, 16))
    lf, rt = s16(t.read(ENEMY + 0x0E, 16)), s16(t.read(ENEMY + 0x10, 16))
    t.write(ENEMY + 2, 16, (y - (top + bot) // 2) & 0xFFFF)
    t.write(ENEMY + 4, 16, (x - (lf + rt) // 2) & 0xFFFF)


S_FRAMES, FRAME8 = 0x0300601C, 0x03000BE5    # soma.c his frame count (u16); Fusion's gFrameCounter8Bit
PHASE = (157, 8)                              # their values here when these checks were written (vanilla base)


def pin_phase(t):
    """Round 5 (lane M2, m9-soma-menu.md 9.6): his frame count and Fusion's 8-bit frame counter set to the values they
    had at this point when the checks were written. Both depend on how many frames the walk to room 21 lagged, which a
    change of where the unit's code lands moves (m9-soma-menu.md 2), and these checks' windows depend on them: his MP
    comes back 1 when his count & 63 is 0 (combat.c), which landing between a throw's MP read and its next frame made
    the cost one short; his invincibility flash tints palette row 2 on frames where the counter & 3 is 0 or 1
    (soma_gfx.c), which landing on a palette read made the soul's colours not Aria's."""
    t.write(S_FRAMES, 16, PHASE[0])
    t.write(FRAME8, 8, PHASE[1])


def hold_him(t):
    t.write(SOMA_S + 0x30, 16, 100)
    t.write(INVINC, 8, 60)


def clear_slots(t):
    for k in range(6):
        t.write(SPEAR0 + 0x18 * k, 8, 0)


def him(t):
    """His whole pixel (x, y), as the throw takes it."""
    return s32(t.read(SOMA_S + 4, 32)) >> 10, s32(t.read(SOMA_S + 8, 32)) >> 10


def gfx_entry(img, delta, i, which):
    """Soul graphics entry i, pointer `which` (0 tiles, 1 palette), after its header: an offset in the image."""
    a = SOUL_GFX + delta - 0x08000000 + 12 * i + 4 * which
    return int.from_bytes(img[a:a + 4], "little") - 0x08000000 + 4


def cell_tiles(img, sheet, row, col, px):
    """The bytes of a cell's 8 x 8 tiles in the station's layout order (rows of px / 8 tiles, 0x200 a sheet row)."""
    n = px // 8
    return [bytes(img[sheet + (row + r) * 0x200 + (col + c) * 0x20:][:0x20]) for r in range(n) for c in range(n)]


def vram_bat(t, px):
    """The station's T_BAT tiles in the same order (rows 0-1 at T, T + 32; rows 2-3 at T + 4, T + 36)."""
    n = px // 8
    out = []
    for r in range(n):
        base = T_BAT + (r & 1) * 32 + (r & 2) * 2
        out += [bytes(t.mem(0x06010000 + (base + c) * 32, 32)) for c in range(n)]
    return out


def part_b(p, img, out, want):
    t = p.t
    r = {}
    clear_slots(t)
    t.write(SOMA_MP, 16, 80)
    hx, hy = him(t)
    cx, cy = hx, hy - 26
    r["him"], r["centre"] = (hx, hy), (cx, cy)
    # a block in the ring's row or column whose cell a later box reaches first (the latest such air cell), another
    # in its row out of every box's reach
    def first_reach(bx, by_):
        return next((a for a in range(17) if BAT_HALF[a] and bx * 16 < cx + BAT_HALF[a]
                     and bx * 16 + 16 > cx - BAT_HALF[a] and by_ * 16 < cy + BAT_HALF[a]
                     and by_ * 16 + 16 > cy - BAT_HALF[a]), None)
    cand = [(bx, cy // 16) for bx in range((cx - 48) // 16, (cx + 48) // 16 + 1)]
    cand += [(cx // 16, by_) for by_ in range((cy - 48) // 16, (cy + 48) // 16 + 1)]
    cand = [(first_reach(*c), c) for c in cand if first_reach(*c) is not None and t.read(clip_addr(t, *c), 16) == 0]
    cells = [max(cand)[1]] if cand else []
    far = ((cx - 64) // 16 - 1, cy // 16)
    if t.read(clip_addr(t, *far), 16) == 0:
        cells.append(far)
    r["cells"], r["block_expected"] = cells, max(cand)[0] if cand else None
    want(len(cells) == 2 and r["block_expected"] >= 10, "B: no air cells for the blocks about the ring: %r", cand)
    for bx, by_ in cells:
        t.write(clip_addr(t, bx, by_), 16, MISSILE_BLOCK)
    t.write(ENEMY + 0x14, 16, 999)
    mp0, n0, d0 = t.read(SOMA_MP, 16), t.read(CMB + 9, 8), t.read(CMB + 0x0E, 16)
    rows = []
    t.keys("UP+B")
    for f in range(24):
        if f == 2:
            t.keys("none")
        hold_him(t)
        keep_on(t, cx * 4, cy * 4)
        h_before = t.read(ENEMY + 0x14, 16)
        t.run(1)
        sp = bytes(t.mem(SPEAR0, 0x18))
        sx, sy = t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2
        row = {"f": f, "on": sp[0], "age": sp[2], "x": s32(int.from_bytes(sp[4:8], "little")) / 1024,
               "y": s32(int.from_bytes(sp[8:12], "little")) / 1024, "mp": t.read(SOMA_MP, 16),
               "health": t.read(ENEMY + 0x14, 16), "hit": h_before - t.read(ENEMY + 0x14, 16),
               "cells": [t.read(clip_addr(t, bx, by_), 16) for bx, by_ in cells],
               "oam": bat_cells(oam_row2(t), cx - sx, cy - sy)}
        if f in BAT_CELL:                  # (f 0 is the press frame's run, as Aria's frame 0 in red_soul.py)
            row["tiles_ok"] = vram_bat(t, BAT_CELL[f][2]) == cell_tiles(img, gfx_entry(img, p.delta, 3, 0),
                                                                         *BAT_CELL[f])
        if f == 12:                        # (while it is out: the row is the thrown soul's only then)
            t.shot(os.path.join(out, "B-bat.png"))
            pal = bytes(t.mem(0x05000200 + 0x40, 32))
        rows.append(row)
    r["rows"] = rows
    pal_at = gfx_entry(img, p.delta, 3, 1)
    cost = int.from_bytes(img[RED_SOULS + p.delta - 0x08000000 + 16 * BAT + 6:][:2], "little")
    r["cost"] = cost
    want(t.read(CMB + 9, 8) - n0 == 1 and mp0 - rows[1]["mp"] == cost == 5, "B: UP+B did not throw the Bat for its "
         "cost (5): thrown %d, MP %d -> %d", t.read(CMB + 9, 8) - n0, mp0, rows[1]["mp"])
    life = [row["f"] for row in rows if row["on"] == SO_BAT]
    r["life"] = life
    want(life == list(range(17)), "B: the Bat is not out for Aria's 17 frames from the press: %r", life)
    places = {(row["x"], row["y"]) for row in rows if row["on"] == SO_BAT}
    want(places == {(float(cx), float(cy))}, "B: the Bat is not at his whole pixel, 26 px up, unmoving: %r vs %r",
         places, (cx, cy))
    hits = [(row["f"], row["hit"]) for row in rows if row["hit"]]
    r["hits"], r["dealt"] = hits, t.read(CMB + 0x0E, 16) - d0
    want(len(hits) == 1 and hits[0][0] == 4 and hits[0][1] == r["dealt"] > 0,
         "B: the sprite on the ring is not hit once on Aria's frame 4 by what combat.c dealt: %r, dealt %d", hits,
         r["dealt"])
    if len(cells) == 2:
        broke = next((row["f"] for row in rows if row["cells"][0] == 0), None)
        r["block_broke"] = broke
        want(broke is not None and broke == r["block_expected"], "B: the block did not break on the frame Aria's box "
             "first reaches its cell (%r): broke %r", r["block_expected"], broke)
        want(rows[-1]["cells"][1] == MISSILE_BLOCK, "B: the block out of reach broke: %r", rows[-1]["cells"])
    bad = []
    for g in range(1, 19):
        exp = sorted(BAT_OAM.get(g, []), key=str)
        got = rows[g]["oam"] if g < len(rows) else None
        if got != exp:
            bad.append((g, got, exp))
    r["oam_bad"] = bad[:4]
    want(not bad, "B: the station's picture is not Aria's on %d frames: first %r", len(bad), bad[:1])
    tiles = {row["f"]: row.get("tiles_ok") for row in rows if "tiles_ok" in row}
    r["tiles_ok"] = tiles
    want(tiles and all(tiles.values()), "B: the OBJ tiles do not hold Aria's cell: %r", tiles)
    r["palette"] = (pal.hex(), bytes(img[pal_at:pal_at + 32]).hex())
    r["palette_ok"] = pal[2:] == bytes(img[pal_at + 2:pal_at + 32])
    want(r["palette_ok"], "B: OBJ row 2 is not the Bat's colours")
    return r


def part_s(p, img, want):
    t = p.t
    r = {}
    clear_slots(t)
    t.write(CMB + 5, 8, SKELETON)
    t.write(SOMA_MP, 16, 80)
    for _ in range(4):
        hold_him(t)
        t.run(1)
    hx, hy = him(t)
    r["him"] = (hx, hy)
    v = THROWER + p.delta - 0x08000000 + 24 * 3
    vx, vy0, g = (int.from_bytes(img[v + o:v + o + 4], "little", signed=True) / 65536 for o in (0, 4, 8))
    gfx_i = img[v + 0xC]
    r["variant"] = (vx, vy0, g, gfx_i)
    want((vx, vy0, g) == (0.5, -4.0, 0.125), "S: the thrower's variant 3 is not as read (0.5, -4, 0.125): %r",
         (vx, vy0, g))
    # its place by Aria's arithmetic, frames 0..
    exp, x, y, vy = [], -8.0, -26.0, vy0
    for a in range(200):
        if a:
            vy += g
            x -= vx
            y += vy
        exp.append((x, y))
    want(exp[:6] == BONE_ARIA, "S: Aria's arithmetic does not give Aria's measured track: %r", exp[:6])
    bx, by = int(hx + exp[10][0]) // 16, int(hy + exp[10][1]) // 16
    cell_free = t.read(clip_addr(t, bx, by), 16) == 0
    r["cell"] = (bx, by, cell_free)
    if cell_free:
        t.write(clip_addr(t, bx, by), 16, MISSILE_BLOCK)
    t.write(ENEMY + 0x14, 16, 999)
    mp0, d0 = t.read(SOMA_MP, 16), t.read(CMB + 0x0E, 16)
    rows = []
    t.keys("UP+B")
    for f in range(120):
        if f == 2:
            t.keys("none")
        hold_him(t)
        sp = bytes(t.mem(SPEAR0, 0x18))
        if sp[0] == SO_BONE and f >= 1:
            keep_on(t, s32(int.from_bytes(sp[4:8], "little")) >> 8, s32(int.from_bytes(sp[8:12], "little")) >> 8)
        h_before = t.read(ENEMY + 0x14, 16)
        t.run(1)
        sp = bytes(t.mem(SPEAR0, 0x18))
        sx, sy = t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2
        ents = [e for e in oam_row2(t) if T_BONE <= e[4] < T_BONE + 0x22]
        rows.append({"f": f, "on": sp[0], "age": sp[2], "x": s32(int.from_bytes(sp[4:8], "little")) / 1024 - hx,
                     "y": s32(int.from_bytes(sp[8:12], "little")) / 1024 - hy, "mp": t.read(SOMA_MP, 16),
                     "hit": h_before - t.read(ENEMY + 0x14, 16), "cell": t.read(clip_addr(t, bx, by), 16),
                     "oam": [(e[0] + sx - hx, e[1] + sy - hy) + e[2:] for e in ents],
                     "mtx": matrix(t, ents[0][8]) if ents and ents[0][8] is not None else None,
                     "sy": sy})
        if f == 30:
            sheet = gfx_entry(img, p.delta, gfx_i, 0)
            want([bytes(t.mem(0x06010000 + (T_BONE + o) * 32, 32)) for o in (0, 1, 32, 33)]
                 == [bytes(img[sheet + o:sheet + o + 32]) for o in (0, 0x20, 0x200, 0x220)],
                 "S: the bone's tiles are not its sheet's first cell")
    r["rows"] = rows[:40]
    want(mp0 - rows[1]["mp"] == 8, "S: UP+B did not throw the bone for its cost (8): MP %d -> %d", mp0, rows[1]["mp"])
    life = [row for row in rows if row["on"] == SO_BONE]
    want(life and life[0]["f"] == 0, "S: the bone is not out from the press frame: %r", [row["on"] for row in rows[:4]])
    track = [(row["x"], row["y"]) for row in life]
    bad = [(i, a, b) for i, (a, b) in enumerate(zip(track, exp)) if a != b]
    r["track_bad"] = bad[:3]
    want(not bad, "S: the bone's flight is not Aria's on %d frames: %r", len(bad), bad[:2])
    # it goes the frame after its whole-pixel place on screen is more than 48 px off it
    gone = next((row["f"] for row in rows if row["f"] > 0 and row["on"] != SO_BONE), None)
    off = next((i for i, (ex, ey) in enumerate(exp) if int(hy + ey) - rows[0]["sy"] > 208), None)
    r["gone"], r["off"] = gone, off
    want(gone is not None and off is not None and gone == off + 1, "S: the bone did not go the frame after it was 48 "
         "px below the screen: gone %r, off %r", gone, off)
    oam_bad, mtx = [], []
    for row in rows[1:min(len(rows), (gone or 0) - 2)]:
        prev = exp[row["f"] - 1]
        want_e = [(int(hx + prev[0]) - 8 - hx, int(hy + prev[1]) - 8 - hy, 16, 16, T_BONE, 0, 1, 0)]
        got = [e[:8] for e in row["oam"]]
        if row["oam"] and -16 < row["oam"][0][1] + hy - row["sy"] < 160 and got != want_e:
            oam_bad.append((row["f"], got, want_e))
        if row["f"] <= 5:
            mtx.append(row["mtx"])
    r["oam_bad"], r["mtx"] = oam_bad[:3], mtx
    want(not oam_bad, "S: the bone's OAM entry is not Aria's (16 x 16 affine, 8 px up-left of its place of the frame "
         "before) on %d frames: %r", len(oam_bad), oam_bad[:2])
    want(mtx == BONE_MTX, "S: the bone's matrix on frames 1-5 is not Aria's: %r", mtx)
    hits = [(row["f"], row["hit"]) for row in rows if row["hit"]]
    r["hits"], r["dealt"] = hits, t.read(CMB + 0x0E, 16) - d0
    want(rehits_ok(hits, SKELETON) and sum(h for _, h in hits) == r["dealt"] > 0, "S: the sprite on the bone is not hit "
         "by what combat.c dealt, again every 31 frames (Aria's rule, round 6's batch): %r, dealt %d", hits, r["dealt"])
    if cell_free:
        broke = next((row["f"] for row in rows if row["cell"] == 0), None)
        r["block_broke"] = broke
        want(broke is not None and broke <= 12, "S: the missile block on the bone's path did not break: %r", broke)
    return r


def part_m(p, img, out, want):
    t = p.t
    r = {}
    clear_slots(t)
    t.write(CMB + 5, 8, MERMAN)
    t.write(SOMA_MP, 16, 80)
    for _ in range(4):
        hold_him(t)
        t.run(1)
    hx, hy = him(t)
    r["him"] = (hx, hy)
    want(all(abs(mer_drop(i, a)[0] - MER_ARIA[a][i]) < 1e-3 and abs(mer_drop(i, a)[1] - MER_ARIA_Y[a]) < 1e-3
             for a in MER_ARIA for i in range(5)), "M: Aria's arithmetic does not give Aria's measured drops")
    # a missile block on the last drop's path at frame 8
    bx, by = int(hx + mer_drop(4, 8)[0]) // 16, int(hy + mer_drop(4, 8)[1]) // 16
    cell_free = t.read(clip_addr(t, bx, by), 16) == 0
    r["cell"] = (bx, by, cell_free)
    if cell_free:
        t.write(clip_addr(t, bx, by), 16, MISSILE_BLOCK)
    t.write(ENEMY + 0x14, 16, 999)
    mp0, d0 = t.read(SOMA_MP, 16), t.read(CMB + 0x0E, 16)
    sy0 = t.read(BG1Y, 16) >> 2
    sx0 = t.read(BG1X, 16) >> 2
    rows, oam_bad = [], []
    t.keys("UP+B")
    for f in range(70):
        if f == 2:
            t.keys("none")
        hold_him(t)
        if f <= 14:                                  # the sprite kept on the middle drop while it flies
            mx, my = mer_drop(2, f)
            keep_on(t, int((hx + mx) * 4), int((hy + my) * 4))
        h_before = t.read(ENEMY + 0x14, 16)
        t.run(1)
        sp = bytes(t.mem(SPEAR0, 0x18))
        row = {"f": f, "on": sp[0], "age": sp[2], "mp": t.read(SOMA_MP, 16), "gone": sp[0x0C],
               "hit": h_before - t.read(ENEMY + 0x14, 16), "cell": t.read(clip_addr(t, bx, by), 16)}
        if 1 <= f <= 20:                             # OAM: the state of the frame before, all on screen
            a = f - 1
            exp = [(int(hx + mer_drop(i, a)[0]) - 8 - sx0, int(hy + mer_drop(i, a)[1]) - 5 - sy0, 16, 8,
                    T_BAT + (4 if (a >> 1) & 1 == 0 else 2), 1) for i in range(5)]
            if a < 5:
                exp.append((hx - 16 - sx0, hy - 26 - 8 - (1 if a >= 3 else 0) - sy0, 16, 16, T_BAT,
                            3 if a >= 3 else 1))
            got = sorted(e[:6] for e in oam_row2(t))
            if got != sorted(exp):
                oam_bad.append((f, got, sorted(exp)))
        if f == 6:
            t.shot(os.path.join(out, "M-merman.png"))
            sheet = gfx_entry(img, p.delta, 0, 0)
            r["tiles_ok"] = ([bytes(t.mem(0x06010000 + (T_BAT + o) * 32, 32)) for o in (0, 1, 32, 33, 2, 3, 4, 5)]
                             == [bytes(img[sheet + o:sheet + o + 32]) for o in (0x4C0, 0x4E0, 0x6C0, 0x6E0, 0x80, 0xA0,
                                                                                0x280, 0x2A0)])
            pal_at = gfx_entry(img, p.delta, 0, 1)
            r["palette_ok"] = bytes(t.mem(0x05000200 + 0x42, 30)) == bytes(img[pal_at + 2:pal_at + 32])
        rows.append(row)
    r["rows"] = rows[:24]
    want(mp0 - rows[1]["mp"] == 14, "M: UP+B did not throw the Merman for its cost (14): MP %d -> %d", mp0,
         rows[1]["mp"])
    want(rows[0]["on"] == SO_MERMAN, "M: slot 0 is not the Merman on the press frame: %r", rows[0])
    # each drop goes the frame after its whole-pixel place is 32 px off the screen; the slot when all have gone
    gone_at = []
    for i in range(5):
        off = next(a for a in range(200) if not (-32 <= int(hx + mer_drop(i, a)[0]) - sx0 <= 272
                                                 and -32 <= int(hy + mer_drop(i, a)[1]) - sy0 <= 192))
        gone_at.append(off + 1)
    end = max(gone_at + [5])
    life = [row["f"] for row in rows if row["on"] == SO_MERMAN]
    r["gone_at"], r["life_end"] = gone_at, life[-1] + 1 if life else None
    want(life == list(range(end)), "M: the slot is not out until its last drop goes (frame %d): %r", end,
         (life[:1], life[-1:]))
    r["oam_bad"] = oam_bad[:2]
    want(not oam_bad, "M: the station's picture is not Aria's (five 16 x 8 drops 8 px left and 5 up of their places, "
         "the 16 x 16 mouth on frames 1-5) on %d frames: %r", len(oam_bad), oam_bad[:1])
    want(r.get("tiles_ok") and r.get("palette_ok"), "M: the tiles or colours are not the Merman's: %r",
         (r.get("tiles_ok"), r.get("palette_ok")))
    hits = [(row["f"], row["hit"]) for row in rows if row["hit"]]
    r["hits"], r["dealt"] = hits, t.read(CMB + 0x0E, 16) - d0
    want(len(hits) == 1 and hits[0][0] <= 1 and hits[0][1] == r["dealt"] > 0, "M: the sprite on a drop is not hit "
         "once at once by what combat.c dealt: %r, dealt %d", hits, r["dealt"])
    if cell_free:
        broke = next((row["f"] for row in rows if row["cell"] == 0), None)
        r["block_broke"] = broke
        want(broke is not None and broke <= 9, "M: the missile block on the last drop's path did not break: %r", broke)
    return r


def session(img_path, out, want):
    img = open(img_path, "rb").read()
    p = Play(img_path, out, "tmp-r")
    t = p.t
    res = {}
    try:
        p.new()
        p.wait_aria()
        want(record(p, BAT, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA_S, 8) == 1, "not Soma in room 21 (room %d)",
             t.read(F.F_ROOM, 8))
        want(t.read(CMB + 5, 8) == BAT, "his red soul is not the Bat on the station: %d", t.read(CMB + 5, 8))
        pin_phase(t)
        for _ in range(30):
            hold_him(t)
            t.run(1)
        res["B"] = part_b(p, img, out, want)
        t.shot(os.path.join(out, "B-end.png"))
        for _ in range(30):
            hold_him(t)
            t.run(1)
        res["S"] = part_s(p, img, want)
        t.shot(os.path.join(out, "S-end.png"))
        res["M"] = part_m(p, img, out, want)
    finally:
        t.close()
    return res


def soma_souls_red(check="soma-souls-red", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SOULS_RED_MUTATE", "")
    name = "soma-souls-red" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUTS[mut]: 1} if mut in MUTS else None,
                             **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res.update(session(img, out, want))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-souls-red": soma_souls_red,
          "soma-souls-red-mars-demo": lambda: soma_souls_red("soma-souls-red-mars-demo", "mars-demo")}
