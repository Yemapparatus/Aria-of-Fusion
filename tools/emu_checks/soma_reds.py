"""Lane O, round 4 (docs/design/m8-soma-souls.md 7): the red souls src/soma/reds.c builds, on the station, thrown with
UP+B. Each part is one soul, measured in Aria first (tools/spikes/soma-souls/red_soul.py, the castle room of 0x8001,
thrown left; the figures below are those runs') and read (ref/cvaos).

soma-reds       vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA; his record written from Aria's own player block with the Axe Armor (byte 5) owned and equipped and MP 80; a
  hand-over to s1-save-room and the walk to Sector 1 room 21 (as soma-faults S), so he faces left. The room's sprite
  in slot 1 is given health 999 and kept where the part says (his HP and Fusion's invincibility timer held: its touch
  is not what is measured).
  A  The Axe Armor. A missile block on the axe's path (its cell at frame 6). UP+B: MP falls by the record's cost (22);
     slot 0 is the axe (kind 0x14) from the press frame; its place relative to his whole pixel on every frame is
     Aria's arithmetic (3.25 px a frame forward, slowed 1/16 a frame, 26 px up: x += v, then v += a), which equals
     Aria's measured places of frames 0-4, 50-55 and 100-119, so it turns and passes behind him; it goes the frame
     after its whole-pixel place is 48 px off the screen. Hardware OAM on frames 1-12 and 50-56: for the axe and the
     one of Aria's two copies drawn that frame (the copy 3 frames behind on even ages, the one 6 behind on odd: Fusion
     shows a semi-transparent sprite opaque, so reds.c draws each copy every other frame) two 32 x 16 affine
     double-size halves whose middle is Aria's centre of that picture (its whole-pixel place of the frame before: the
     axe's, the copy's from 3 or 6 frames before that) to within 1 px, with Aria's matrix for that picture as measured
     on those frames, the copy semi-transparent and the axe not; the tiles hold the 32 x 32 cell of entry 0's frame 6;
     row 2 its colours. The sprite kept on the axe loses health once; the block on its path breaks.
  R  The Skull Archer (his red soul poked to byte 6). UP+B: MP falls by 8; slot 0 is the archer (kind 0x15) at his
     whole pixel 12 px behind him and 24 px up from the press frame to frame 63 (Aria's 64-frame animation); hardware
     OAM on frames 1-64 shows the archer's parts as Aria showed them, relative to its place (measured: Aria's OAM on
     frames 1, 3, 6, 8, 10, 12, 23, 37, 53 and 54; the station's on every frame equals the sprite data's frame of
     animation 0 read from the image, mirrored); the arrow appears on frame 53 at the archer's place moved 6 px
     forward and flies 6 px a frame (its OAM a 16 x 8 entry 10 px behind and 5 px above its place, flipped); the
     sprite put 64 px before him stops it: it is hit once, on the frame the arrow's 2 x 2 box first meets it, and the
     arrow stays where it stopped 16 frames more and goes on the 17th; a missile block on its path before the sprite
     breaks. The tiles of the drawn parts hold their cells of entry 18; row 2 its colours.
  N  The Siren (byte 11): MP falls by 10; its note 8 px in front and 26 px up, 1 px a frame forward, its height
     by Aria's arithmetic from its angle (by chance; read from the slot: y += sine(a), a += 0x400 a frame, which from
     Aria's measured start gives Aria's measured heights), gone the frame after it is 16 px off the screen; its
     picture the sprite data's frame 2 or 3 of entry 0 (as its chance says), unmirrored; the sprite on it hit once.
  K  Durga (byte 13): MP falls by 20; its katana 8 px in front, 26 px up, 4 px a frame from the throw's frame
     (Aria's -12, -16, -20 ...), deleted the frame it is more than 32 px off the screen; entry 24's frame 2 mirrored;
     the sprite on it hit once.
soma-reds-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_REDS_MUTATE), each must make the check fail:
  none      REDS_MUT_NONE: these souls are not built (UP+B swings his weapon, as before).
  noblocks  REDS_MUT_NO_BLOCKS: they break nothing.
  straight  REDS_MUT_AXE_STRAIGHT: the axe never slows or comes back.
  flat      REDS_MUT_AXE_FLAT: the axe is not turned.
  arrowon   REDS_MUT_ARROW_ON: the arrow flies on through what it meets.
  ghosts    REDS_MUT_AXE_GHOSTS: both copies every frame.
  fishstill REDS_MUT_FISH_STILL: the fish never leaps.
  fishsteady REDS_MUT_FISH_STEADY: the leaping fish shown every frame.
  fishleap  REDS_MUT_FISH_LEAP_HITS: the leaping fish hurts, as rounds 4 and 5 built it (F fails; round 6, m8-soma-souls.md
            41.6: it hurts only while it swims).
  crowstill REDS_MUT_CROW_STILL: the crow stays over his head.
  sirenflat REDS_MUT_SIREN_FLAT: the note flies straight.
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, INVINC, TO_ROOM21, SAVE_ROOM, ROOM21
from . import frontend_common as F
from .soma_souls_red import (rehits_ok, record, oam_row2, keep_on, hold_him, clear_slots, him, clip_addr, s32, s16, gfx_entry,
                             pin_phase,
                             SOMA_S, SOMA_MP, CMB, SPEAR0, ENEMY, BG1X, BG1Y, MISSILE_BLOCK, RED_SOULS, SOUL_GFX)

AXE, ARCHER, FISH, CROW, SIREN, DURGA = 5, 6, 7, 8, 11, 13      # equipped bytes
K_AXE, K_ARCHER, K_FISH, K_CROW, K_SIREN, K_DURGA = 0x14, 0x15, 0x16, 0x17, 0x19, 0x1A
# (red_soul.py "Siren"): its height relative to his feet by frame (its angle by chance: 0x5B08-0x5B17 there)
SIREN_ARIA = {0: -25.213, 1: -24.489, 2: -23.837, 3: -23.263, 10: -21.769, 30: -36.916, 64: -25.213, 100: -40.989,
              149: -28.228}
SIREN_A0 = 0x5B08
# (red_soul.py "Durga"): its place relative to his whole pixel: -12, -16, -20 on frames 0-2, 26 px up; gone on 49
DURGA_ARIA = {0: -12.0, 1: -16.0, 2: -20.0, 48: -204.0}
T_FIRST = 0x80
SINE = 0x080E0368                 # vanilla Aria: cvaos sSineTable (symbols.txt sa_aria_sine)
MUTS = {"none": "REDS_MUT_NONE", "noblocks": "REDS_MUT_NO_BLOCKS", "straight": "REDS_MUT_AXE_STRAIGHT",
        "flat": "REDS_MUT_AXE_FLAT", "arrowon": "REDS_MUT_ARROW_ON", "ghosts": "REDS_MUT_AXE_GHOSTS",
        "fishstill": "REDS_MUT_FISH_STILL", "fishsteady": "REDS_MUT_FISH_STEADY", "fishleap": "REDS_MUT_FISH_LEAP_HITS", "crowstill": "REDS_MUT_CROW_STILL",
        "sirenflat": "REDS_MUT_SIREN_FLAT"}

# Aria, measured (red_soul.py "Axe Armor", thrown left): the axe's place relative to his whole pixel (172) by frame
AXE_ARIA = {0: -3.25, 1: -6.4375, 2: -9.5625, 3: -12.625, 4: -15.625, 50: -86.0625, 51: -86.125, 52: -86.125,
            53: -86.0625, 54: -85.9375, 55: -85.75, 100: -12.625, 104: 0.0, 108: 13.625, 112: 28.25, 116: 43.875}
# its three pictures' matrices (the axe, the copy 3 behind, the copy 6 behind) on the frames' states 0-6
AXE_MTX = {0: ([256, 0, 0, 256], [236, 97, -97, 236], [142, 212, -212, 142]),
           1: ([251, -49, 49, 251], [251, 49, -49, 251], [181, 181, -181, 181]),
           2: ([236, -97, 97, 236], [256, 0, 0, 256], [212, 142, -142, 212]),
           3: ([212, -142, 142, 212], [251, -49, 49, 251], [236, 97, -97, 236]),
           4: ([181, -181, 181, 181], [236, -97, 97, 236], [251, 49, -49, 251]),
           5: ([142, -212, 212, 142], [212, -142, 142, 212], [256, 0, 0, 256]),
           6: ([97, -236, 236, 97], [181, -181, 181, 181], [251, -49, 49, 251])}
# (red_soul.py "Skull Archer"): the archer's OAM relative to its whole-pixel place on screen, (x, y, w, h, flips)
ARCHER_OAM = {1: [(-4, -4, 8, 8, 1)], 3: [(-4, -4, 8, 8, 1)],
              6: [(-4, -4, 8, 8, 1), (-4, -2, 8, 8, 3), (-4, -7, 8, 8, 1)],
              8: [(-4, 1, 8, 8, 3), (-4, -10, 8, 8, 1), (-4, -4, 8, 8, 1)],
              10: [(-4, -3, 8, 16, 3), (-4, -14, 8, 16, 1), (-4, -4, 8, 8, 1)],
              12: [(-4, -1, 8, 16, 3), (-4, -16, 8, 16, 1)],
              23: [(-5, -1, 16, 16, 3), (-5, -16, 16, 16, 1)],
              37: [(-5, -1, 16, 16, 3), (-5, -16, 16, 16, 1)],
              53: [(-5, -1, 16, 16, 3), (-5, -16, 16, 16, 1)],
              54: [(-2, -1, 8, 16, 3), (-2, -16, 8, 16, 1)]}
ARROW_AT, ARCHER_LIFE = 53, 64
# (red_soul.py "Killer Fish"): its place relative to his whole pixel by frame; its OAM relative to its whole pixel
FISH_ARIA = {0: (-20.0, -12.0), 24: (-20.0, -12.0), 27: (-23.75, -21.75), 30: (-27.5, -30.375), 45: (-46.25, -56.625),
             60: (-65.0, -54.75), 90: (-102.5, 33.375), 102: (-117.5, 100.125)}
FISH_OAM = {1: [(-5, -4, 16, 8, 0)], 5: [(-6, -10, 16, 16, 0)], 13: [(-11, -10, 16, 16, 0), (5, -10, 8, 16, 0)],
            17: [(-14, -12, 32, 8, 0), (-14, -4, 32, 8, 0), (-14, 4, 32, 8, 0)],
            21: [(-14, -12, 16, 16, 0), (-14, 4, 16, 8, 0), (2, -12, 16, 16, 0), (2, 4, 16, 8, 0)],
            25: [(-14, -12, 16, 8, 2), (-14, -4, 16, 16, 2), (2, -12, 16, 8, 2), (2, -4, 16, 16, 2)], 26: [],
            31: [(-13, -11, 16, 8, 2), (-13, -4, 16, 16, 2), (3, -12, 16, 8, 2), (3, -4, 16, 16, 2)]}
FISH_GONE = 103
# (red_soul.py "Blue Crow"): its place relative to his exact place by frame; its OAM relative to its whole pixel
CROW_ARIA = {0: (0.0, -18.0), 1: (-2.838272, -17.028442), 5: (-17.626465, -14.353088), 10: (-34.959946, -16.336411),
             20: (-55.003922, -32.94928), 25: (-53.827057, -42.156906), 30: (-47.682358, -49.229279),
             40: (-21.953506, -45.258301), 49: (-1.15654, -20.768097), 50: (0.0, -18.0)}
CROW_OAM = {1: [(-18, -34, 32, 16, 0), (-8, -18, 16, 16, 0), (8, -18, 8, 8, 0)], 9: [(-17, -19, 32, 16, 0)],
            13: [(-14, 0, 8, 8, 0), (-8, -17, 16, 16, 0), (-8, -1, 16, 16, 0)]}
CROW_GONE = 51


def sine16(rom_sine, a):
    """Aria's sine (cvaos sub_080009E4) in 16.16, from its table read from the image."""
    a = (a + 8) & 0xFFFF
    neg = a & 0x8000
    if neg:
        a -= 0x8000
    if a & 0x4000:
        v = rom_sine((0x800F - a) >> 4) if (a & 0xFFFFBFF0) else 0x10000
    else:
        v = rom_sine(a >> 4)
    return -v if neg else v


def crow_place(sine, age, right):
    """The crow's offset from his place at its age (reds.c's rule, Aria's routine read), px."""
    d = 50 - age
    r = sine(d * 0x28F) * 60
    r = r >> 16 if r >= 0 else -((-r) >> 16)
    a = 0x1000 - 0x147 * (age + 1) if right else 0x7000 + 0x147 * (age + 1)
    return r * sine(a + 0x4000) / 65536, r * sine(a) / 65536 - 18


def fish_place(n):
    """The fish's offset after n moves of its leap, thrown left (Aria's sub_0806D3D8 rule), px."""
    v, y = -3.5, 0.0
    for _ in range(n):
        v = min(v + 0.125, 8)
        y += v
    return -20 - 1.25 * n, -12 + y


def drawn(parts, left=False, up=False):
    """A frame's parts as drawn: (x, y, w, h, flips 1 h 2 v), mirrored when thrown left, upside down when `up`."""
    out = []
    for x, y, sx, sy, w, h, fl in parts:
        f = (fl >> 1 & 1) | (fl & 1) << 1
        if left:
            x, f = -(x + w), f ^ 1
        if up:
            y, f = -(y + h), f ^ 2
        out.append((x, y, w, h, f))
    return sorted(out)


def axe_off(n):
    """The axe's distance from where it was made after its moves of frames 0..n, px (Aria's arithmetic)."""
    v, x = 3.25, 0.0
    for _ in range(n + 1):
        x += v
        if v > -8:
            v -= 1 / 16
    return x


def sprite_frames(img, delta, entry):
    """Soul graphics entry's sprite data, read from the image: (frames, animations), as reds.c reads them (the table
    at Aria's vanilla address moved by delta; the pointers in it are the image's own)."""
    u32 = lambda a: int.from_bytes(img[a - 0x08000000:a - 0x08000000 + 4], "little")  # noqa: E731
    spr = u32(SOUL_GFX + delta + 12 * entry + 8)
    frames, anims = u32(spr + 4), u32(spr + 12)

    def parts(f):
        fr = frames + 16 * f - 0x08000000
        n, p = img[fr + 5], u32(frames + 16 * f + 12) - 0x08000000
        out = []
        for i in range(n):
            q = p + 12 * i
            x = int.from_bytes(img[q:q + 1], "little", signed=True)
            y = int.from_bytes(img[q + 1:q + 2], "little", signed=True)
            out.append((x, y, img[q + 4], img[q + 5], img[q + 6], img[q + 7], img[q + 10]))
        return out

    def anim(a):
        p = u32(anims + 4 * a) - 0x08000000
        n = int.from_bytes(img[p:p + 2], "little")
        return [(img[p + 4 + 4 * i], img[p + 5 + 4 * i]) for i in range(n)]
    return parts, anim


def mirrored(parts, left):
    """A frame's parts as drawn: (x, y, w, h, flips 1 h 2 v), mirrored when thrown left (Aria's rule)."""
    out = []
    for x, y, sx, sy, w, h, fl in parts:
        f = (fl >> 1 & 1) | (fl & 1) << 1
        if left:
            x, f = -(x + w), f ^ 1
        out.append((x, y, w, h, f))
    return out


def pieces(parts):
    """Drawn parts cut as reds.c's frame_put cuts them (at most 32 x 16 each: the souls' tiles are two rows tall)."""
    out = []
    for x, y, w, h, fl in parts:
        for j in range(0, h, 16):
            for i in range(0, w, 32):
                pw, ph = min(32, w - i), min(16, h - j)
                out.append((x + w - i - pw if fl & 1 else x + i, y + h - j - ph if fl & 2 else y + j, pw, ph, fl))
    return sorted(out)


def anim_at(seq, t):
    acc = 0
    for f, d in seq:
        acc += d
        if t < acc:
            return f
    return seq[-1][0]


def part_a(p, img, want):
    t = p.t
    r = {}
    clear_slots(t)
    t.write(CMB + 5, 8, AXE)
    t.write(SOMA_MP, 16, 80)
    for _ in range(4):
        hold_him(t)
        t.run(1)
    hx, hy = him(t)
    r["him"] = (hx, hy)
    exp = [-axe_off(a) for a in range(260)]
    want(all(abs(exp[a] - v) < 1e-6 for a, v in AXE_ARIA.items()), "A: Aria's arithmetic does not give Aria's "
         "measured places: %r", [(a, exp[a], v) for a, v in AXE_ARIA.items() if abs(exp[a] - v) >= 1e-6][:3])
    bx, by = int(hx + exp[6]) // 16, (hy - 26) // 16
    cell_free = t.read(clip_addr(t, bx, by), 16) == 0
    r["cell"] = (bx, by, cell_free)
    if cell_free:
        t.write(clip_addr(t, bx, by), 16, MISSILE_BLOCK)
    t.write(ENEMY + 0x14, 16, 999)
    mp0, d0 = t.read(SOMA_MP, 16), t.read(CMB + 0x0E, 16)
    rows, oam_bad, mtx_bad = [], [], []
    sx0, sy0 = t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2
    t.keys("UP+B")
    for f in range(170):
        if f == 2:
            t.keys("none")
        hold_him(t)
        if f in (5, 6):
            t.write(INVINC, 8, 0)                   # (his flicker blends row 2 every other two frames)
        sp = bytes(t.mem(SPEAR0, 0x18))
        if f >= 1 and sp[0] == K_AXE and f <= 40:
            keep_on(t, s32(int.from_bytes(sp[4:8], "little")) >> 8, s32(int.from_bytes(sp[8:12], "little")) >> 8)
        elif f == 41:
            keep_on(t, (hx + 120) * 4, (hy - 100) * 4)         # out of its way for the rest
        h_before = t.read(ENEMY + 0x14, 16)
        t.run(1)
        sp = bytes(t.mem(SPEAR0, 0x18))
        sx, sy = t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2
        row = {"f": f, "on": sp[0], "age": sp[2], "x": s32(int.from_bytes(sp[4:8], "little")) / 1024 - hx,
               "y": s32(int.from_bytes(sp[8:12], "little")) / 1024 - hy, "mp": t.read(SOMA_MP, 16),
               "hit": h_before - t.read(ENEMY + 0x14, 16), "cell": t.read(clip_addr(t, bx, by), 16),
               "cam": (sx, sy)}
        if 1 <= f <= 12 or 50 <= f <= 56:
            a = f - 1
            ents = [e for e in oam_row2(t) if e[6]]
            # Aria's three pictures' centres on screen: the axe's whole pixel, the copies' of 3 and 6 frames before
            centres = []
            for d in (0, 3 if a % 2 == 0 else 6):         # a copy on every other frame, by turns (reds.c)
                xa = hx + exp[max(a - d, 0)]
                centres.append((int(xa // 1) - sx, hy - 26 - sy))
            got = []
            for x, y, w, h, tile, fl, aff, dbl, mi in ents:
                got.append(((x + 32, y + 16), tile, mi, w, h, dbl))
            row["oam"] = got
            row["semi"] = [bool(t.read(0x07000000 + 8 * i, 16) & 0x400) for i in range(128)
                           if (t.read(0x07000000 + 8 * i, 16) >> 8) & 3 == 3
                           and (t.read(0x07000000 + 8 * i + 4, 16) >> 12) == 2]
            # pair the halves of each picture (same matrix, tiles T and T + 4) and compare their middle
            pics = {}
            for c, tile, mi, w, h, dbl in got:
                pics.setdefault(mi, []).append((tile, c))
            mids = []
            for mi, hs in pics.items():
                if len(hs) % 2:
                    mids.append(("odd", mi, hs))
                    continue
                tops = [c for tl, c in hs if tl == T_FIRST]
                bots = [c for tl, c in hs if tl == T_FIRST + 4]
                for tc, bc in zip(tops, bots):
                    mids.append(((tc[0] + bc[0]) / 2, (tc[1] + bc[1]) / 2, mi))
            row["mids"] = mids
            ok = len(mids) == 2 and all(isinstance(m[0], float) or isinstance(m[0], int) for m in mids)
            if ok:
                for cx, cy in centres:
                    if not any(abs(m[0] - cx) <= 1 and abs(m[1] - cy) <= 1 for m in mids):
                        ok = False
            if not ok:
                oam_bad.append((f, centres, mids))
            if a in AXE_MTX:
                mats = sorted(C_matrix(t, m[2]) for m in mids if not isinstance(m[0], str))
                if mats != sorted([AXE_MTX[a][0], AXE_MTX[a][1 if a % 2 == 0 else 2]]):
                    mtx_bad.append((f, mats, AXE_MTX[a]))
            if f == 6:
                sheet = gfx_entry(img, p.delta, 0, 0)
                cell = [(8 + c, rr) for rr in range(4) for c in range(4)]
                vt = [bytes(t.mem(0x06010000 + (T_FIRST + 4 * (rr >> 1) + 32 * (rr & 1) + (c - 8)) * 32, 32))
                      for c, rr in cell]
                st = [bytes(img[sheet + rr * 0x200 + c * 0x20:][:0x20]) for c, rr in cell]
                r["tiles_ok"] = vt == st
                pal_at = gfx_entry(img, p.delta, 0, 1)
                r["palette"] = (bytes(t.mem(0x05000200 + 0x40, 32)).hex(), bytes(img[pal_at:pal_at + 32]).hex())
                r["palette_ok"] = bytes(t.mem(0x05000200 + 0x42, 30)) == bytes(img[pal_at + 2:pal_at + 32])
                t.shot(os.path.join(p.out, "A-axe.png"))
        if f in (20, 60):
            t.shot(os.path.join(p.out, "A-axe-%d.png" % f))
            r.setdefault("blend", {})[f] = (t.read(0x04000050, 16), t.read(0x04000052, 16))
        rows.append(row)
    r["rows"] = rows[:16] + rows[48:58]
    want(mp0 - rows[1]["mp"] == 22, "A: UP+B did not throw the axe for its cost (22): MP %d -> %d", mp0, rows[1]["mp"])
    life = [row for row in rows if row["on"] == K_AXE]
    want(life and life[0]["f"] == 0, "A: the axe is not out from the press frame: %r", [row["on"] for row in rows[:4]])
    track = [(row["x"], row["y"]) for row in life]
    bad = [(i, a, (exp[i], -26)) for i, a in enumerate(track) if abs(a[0] - exp[i]) > 1e-6 or a[1] != -26]
    r["track_bad"] = bad[:3]
    want(not bad, "A: the axe's flight is not Aria's on %d frames: %r", len(bad), bad[:2])
    want(any(x > 0 for x, _ in track), "A: the axe never came back past him: last %r", track[-1:])
    gone = next((row["f"] for row in rows if row["f"] > 0 and row["on"] != K_AXE), None)
    cam = rows[0]["cam"]
    off = next((a for a in range(260) if not (-48 <= int((hx + exp[a]) // 1) - cam[0] <= 288)), None)
    r["gone"], r["off"] = gone, off
    want(gone is not None and off is not None and gone == off + 1, "A: the axe did not go the frame after it was 48 px "
         "off the screen: gone %r, off %r", gone, off)
    r["oam_bad"] = oam_bad[:3]
    want(not oam_bad, "A: the axe's pictures are not Aria's three (halves about Aria's centres) on %d frames: %r",
         len(oam_bad), oam_bad[:1])
    r["mtx_bad"] = mtx_bad[:3]
    want(not mtx_bad, "A: the pictures' matrices are not Aria's on %d frames: %r", len(mtx_bad), mtx_bad[:1])
    semi = [row.get("semi") for row in rows if row.get("semi")]
    r["semi"] = semi[:3]
    want(semi and all(s.count(True) == 2 and s.count(False) == 2 for s in semi[:10]),
         "A: the copies are not semi-transparent and the axe opaque: %r", semi[:2])
    want(r.get("tiles_ok") and r.get("palette_ok"), "A: the tiles or colours are not the axe's: %r",
         (r.get("tiles_ok"), r.get("palette_ok")))
    hits = [(row["f"], row["hit"]) for row in rows if row["hit"]]
    r["hits"], r["dealt"] = hits, t.read(CMB + 0x0E, 16) - d0
    want(rehits_ok(hits, 5) and sum(h for _, h in hits) == r["dealt"] > 0, "A: the sprite on the axe is not hit by what "
         "combat.c dealt, again every 16 frames (Aria's rule, round 6's batch): %r, dealt %d", hits, r["dealt"])
    if cell_free:
        broke = next((row["f"] for row in rows if row["cell"] == 0), None)
        r["block_broke"] = broke
        want(broke is not None and broke <= 8, "A: the missile block on the axe's path did not break: %r", broke)
    return r


def C_matrix(t, idx):
    m = bytes(t.mem(0x07000000 + 32 * idx, 32))
    return [s16(int.from_bytes(m[o:o + 2], "little")) for o in (6, 14, 22, 30)]


def part_r(p, img, want):
    t = p.t
    r = {}
    clear_slots(t)
    t.write(CMB + 5, 8, ARCHER)
    t.write(SOMA_MP, 16, 80)
    for _ in range(4):
        hold_him(t)
        t.run(1)
    hx, hy = him(t)
    r["him"] = (hx, hy)
    parts, anim = sprite_frames(img, p.delta, 18)
    seq = anim(0)
    r["anim"] = seq
    want(sum(d for _, d in seq) == ARCHER_LIFE and sum(d for _, d in seq[:14]) == ARROW_AT,
         "R: the archer's animation 0 does not last Aria's 64 frames with entry 14 at 53: %r", seq)
    # Aria's measured OAM is the sprite data's frames, mirrored
    for f, ents in ARCHER_OAM.items():
        want(sorted(mirrored(parts(anim_at(seq, f - 1)), True)) == sorted(ents),
             "R: Aria's measured archer on frame %d is not the sprite data's: %r vs %r", f,
             mirrored(parts(anim_at(seq, f - 1)), True), ents)
    ax0, ay0 = hx + 12, hy - 24
    # the sprite 64 px before him at the arrow's height, a missile block on the way
    tx = hx - 64
    bx, by = (hx - 30) // 16, ay0 // 16
    cell_free = t.read(clip_addr(t, bx, by), 16) == 0
    r["cell"] = (bx, by, cell_free)
    if cell_free:
        t.write(clip_addr(t, bx, by), 16, MISSILE_BLOCK)
    t.write(ENEMY + 0x14, 16, 999)
    mp0, d0 = t.read(SOMA_MP, 16), t.read(CMB + 0x0E, 16)
    rows, oam_bad = [], []
    sheet = gfx_entry(img, p.delta, 18, 0)
    t.keys("UP+B")
    for f in range(100):
        if f == 2:
            t.keys("none")
        hold_him(t)
        if f in (53, 54):
            t.write(INVINC, 8, 0)                   # (his flicker blends row 2 every other two frames)
        keep_on(t, tx * 4, ay0 * 4)
        h_before = t.read(ENEMY + 0x14, 16)
        t.run(1)
        sp = bytes(t.mem(SPEAR0, 0x18))
        sx, sy = t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2
        row = {"f": f, "on": sp[0], "age": sp[2], "x": s32(int.from_bytes(sp[4:8], "little")) / 1024 - hx,
               "y": s32(int.from_bytes(sp[8:12], "little")) / 1024 - hy, "st": sp[0xC], "left": sp[0xD],
               "ax": s32(int.from_bytes(sp[0x10:0x14], "little")) / 1024 - hx, "mp": t.read(SOMA_MP, 16),
               "hit": h_before - t.read(ENEMY + 0x14, 16), "cell": t.read(clip_addr(t, bx, by), 16)}
        if 1 <= f <= 70:
            a = f - 1
            ents = oam_row2(t)
            prev = rows[-1] if rows else None
            exp = []
            if a < ARCHER_LIFE:
                exp += [(x + ax0 - sx, y + ay0 - sy, w, h, fl) for x, y, w, h, fl in
                        mirrored(parts(anim_at(seq, a)), True)]
            if prev and prev["st"] in (1, 2):
                axp = int(hx + prev["ax"])
                exp += [(x + axp - sx, y + ay0 - sy, w, h, fl) for x, y, w, h, fl in mirrored(parts(1), True)]
            got = sorted((e[0], e[1], e[2], e[3], e[5]) for e in ents)
            if got != sorted(exp):
                oam_bad.append((f, got, sorted(exp)))
            # the tiles of the drawn parts hold their cells
            if f in (6, 12, 30, 54):
                ok = True
                o = bytes(t.mem(0x07000000, 1024))
                for i in range(128):
                    a0, a1, a2 = (int.from_bytes(o[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
                    if (a0 >> 8) & 3 == 2 or (a2 >> 12) != 2:
                        continue
                    r.setdefault("tiles_seen", 0)
                    r["tiles_seen"] += 1
                pa = mirrored(parts(anim_at(seq, a)), True) if a < ARCHER_LIFE else []
                raw = parts(anim_at(seq, a)) if a < ARCHER_LIFE else []
                for (x, y, sxx, syy, w, h, fl), (mx, my, mw, mh, mfl) in zip(raw, pa):
                    e = next((e for e in ents if (e[0], e[1]) == (mx + ax0 - sx, my + ay0 - sy)), None)
                    if not e:
                        ok = False
                        continue
                    tl = e[4]
                    for rr in range(h // 8):
                        for c in range(w // 8):
                            if bytes(t.mem(0x06010000 + (tl + 32 * rr + c) * 32, 32)) != bytes(
                                    img[sheet + (syy // 8 + rr) * 0x200 + (sxx // 8 + c) * 0x20:][:0x20]):
                                ok = False
                r.setdefault("tiles_ok", {})[f] = ok
            if f == 54:
                t.shot(os.path.join(p.out, "R-archer.png"))
                pal_at = gfx_entry(img, p.delta, 18, 1)
                r["palette_ok"] = bytes(t.mem(0x05000200 + 0x42, 30)) == bytes(img[pal_at + 2:pal_at + 32])
        rows.append(row)
    r["rows"] = rows[50:80]
    want(mp0 - rows[1]["mp"] == 8, "R: UP+B did not throw the archer for its cost (8): MP %d -> %d", mp0,
         rows[1]["mp"])
    life = [row["f"] for row in rows if row["on"] == K_ARCHER]
    want(life and life[0] == 0, "R: the archer is not out from the press frame: %r", [row["on"] for row in rows[:4]])
    places = {(row["x"], row["y"]) for row in rows if row["on"] == K_ARCHER}
    want(places == {(12.0, -24.0)}, "R: the archer is not 12 px behind his whole pixel and 24 px up, fixed: %r",
         places)
    loosed = next((row for row in rows if row["st"] in (1, 2) and row["on"] == K_ARCHER), None)
    want(loosed and loosed["f"] == ARROW_AT and loosed["ax"] == 6.0, "R: the arrow is not loosed on frame 53 at "
         "the archer's place moved 6 px: %r", loosed and (loosed["f"], loosed["ax"]))
    fl = [row["ax"] for row in rows if row["st"] == 1]
    want(all(b - a == -6 for a, b in zip(fl, fl[1:])), "R: the arrow does not fly 6 px a frame: %r", fl[:6])
    hits = [(row["f"], row["hit"]) for row in rows if row["hit"]]
    r["hits"], r["dealt"] = hits, t.read(CMB + 0x0E, 16) - d0
    # the frame its box (x - 10 .. x - 8, thrown left) first meets the sprite's box
    lf, rt = s16(t.read(ENEMY + 0x0E, 16)), s16(t.read(ENEMY + 0x10, 16))
    ex = tx * 4 - (lf + rt) // 2                     # keep_on's place for the sprite
    # Aria's box thrown left: 2 px, x - 9 .. x - 8 (sub_080415A8: mirrored, inclusive), sub-pixels 4p .. 4p + 3
    first = next((a for a in range(ARROW_AT, 100)
                  if (ax0 - 6 * (a - ARROW_AT + 1) - 9) * 4 <= ex + rt
                  and (ax0 - 6 * (a - ARROW_AT + 1) - 8) * 4 + 3 >= ex + lf), None)
    r["first_meet"] = first
    want(len(hits) == 1 and hits[0][0] == first and hits[0][1] == r["dealt"] > 0, "R: the sprite is not hit once on "
         "the frame the arrow meets it (%r): %r, dealt %d", first, hits, r["dealt"])
    stuck = [row["f"] for row in rows if row["st"] == 2]
    r["stuck"] = (stuck[:1], stuck[-1:])
    want(first is not None and stuck == list(range(first, first + 17)), "R: the arrow does not stay where it stopped "
         "16 frames after the hit (hit %r): %r", first, r["stuck"])
    stay = {row["ax"] for row in rows if row["st"] == 2}
    want(len(stay) == 1, "R: the stopped arrow moved: %r", stay)
    end = next((row["f"] for row in rows if row["f"] > 0 and row["on"] != K_ARCHER), None)
    r["end"] = end
    want(end == max(ARCHER_LIFE, (first or 0) + 17), "R: the slot does not end when the archer and the arrow are both "
         "gone: %r", end)
    r["oam_bad"] = oam_bad[:2]
    want(not oam_bad, "R: the station's archer and arrow are not Aria's on %d frames: %r", len(oam_bad), oam_bad[:1])
    want(r.get("tiles_ok") and all(r["tiles_ok"].values()) and r.get("palette_ok"),
         "R: the tiles or colours are not the archer's: %r", (r.get("tiles_ok"), r.get("palette_ok")))
    if cell_free:
        broke = next((row["f"] for row in rows if row["cell"] == 0), None)
        r["block_broke"] = broke
        reach = next((a for a in range(ARROW_AT, 100)
                      if (ax0 - 6 * (a - ARROW_AT + 1) - 9) >> 4 <= bx <= (ax0 - 6 * (a - ARROW_AT + 1) - 8) >> 4), None)
        r["block_reach"] = reach
        want(broke is not None and broke == reach, "R: the missile block on the arrow's path did not break on the frame "
             "its box reaches the cell (%r): %r", reach, broke)
    return r


def part_f(p, img, want):
    t = p.t
    r = {}
    clear_slots(t)
    t.write(CMB + 5, 8, FISH)
    t.write(SOMA_MP, 16, 80)
    for _ in range(4):
        hold_him(t)
        t.run(1)
    hx, hy = him(t)
    parts, anim = sprite_frames(img, p.delta, 11)
    jump = sum(d for _, d in anim(1))
    r["jump"] = jump
    want(jump == 24, "F: the fish's animation 1 does not last Aria's 24 frames: %r", anim(1))
    exp = [(-20.0, -12.0) if a <= jump else fish_place(a - jump) for a in range(140)]
    want(all(exp[a] == v for a, v in FISH_ARIA.items()), "F: Aria's arithmetic does not give Aria's measured places: "
         "%r", [(a, exp[a], v) for a, v in FISH_ARIA.items() if exp[a] != v])
    for f, ents in FISH_OAM.items():
        a = f - 1
        pred = drawn(parts(anim_at(anim(1), a))) if a < jump else (
            drawn(parts(anim_at(anim(0), a - jump)), up=True) if (a - jump) % 2 == 0 else [])
        want(pred == sorted(ents), "F: Aria's measured fish on frame %d is not the sprite data's: %r vs %r", f, pred,
             ents)
    bx, by = int(hx + exp[40][0]) // 16, int(hy + exp[40][1]) // 16
    cell_free = t.read(clip_addr(t, bx, by), 16) == 0
    r["cell"] = (bx, by, cell_free)
    if cell_free:
        t.write(clip_addr(t, bx, by), 16, MISSILE_BLOCK)
    t.write(ENEMY + 0x14, 16, 999)
    mp0, d0 = t.read(SOMA_MP, 16), t.read(CMB + 0x0E, 16)
    rows, oam_bad = [], []
    t.keys("UP+B")
    for f in range(110):
        if f == 2:
            t.keys("none")
        hold_him(t)
        if 26 <= f <= 34:
            x, y = exp[f]
            keep_on(t, int((hx + x) * 4), int((hy + y) * 4))
        else:
            keep_on(t, (hx + 100) * 4, (hy - 100) * 4)
        h_before = t.read(ENEMY + 0x14, 16)
        t.run(1)
        sp = bytes(t.mem(SPEAR0, 0x18))
        sx, sy = t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2
        row = {"f": f, "on": sp[0], "age": sp[2], "x": s32(int.from_bytes(sp[4:8], "little")) / 1024 - hx,
               "y": s32(int.from_bytes(sp[8:12], "little")) / 1024 - hy, "mp": t.read(SOMA_MP, 16),
               "hit": h_before - t.read(ENEMY + 0x14, 16), "cell": t.read(clip_addr(t, bx, by), 16)}
        if 1 <= f <= 60:
            a = f - 1
            ex, ey = int((hx + exp[a][0]) // 1) - sx, int((hy + exp[a][1]) // 1) - sy
            pred = drawn(parts(anim_at(anim(1), a))) if a < jump else (
                drawn(parts(anim_at(anim(0), a - jump)), up=True) if (a - jump) % 2 == 0 else [])
            got = sorted((e[0] - ex, e[1] - ey, e[2], e[3], e[5]) for e in oam_row2(t))
            if got != pred:
                oam_bad.append((f, got, pred))
        if f == 30:
            t.shot(os.path.join(p.out, "F-fish.png"))
        rows.append(row)
    r["rows"] = rows[20:40]
    want(mp0 - rows[1]["mp"] == 16, "F: UP+B did not throw the fish for its cost (16): MP %d -> %d", mp0, rows[1]["mp"])
    life = [row for row in rows if row["on"] == K_FISH]
    want(life and life[0]["f"] == 0, "F: the fish is not out from the press frame")
    bad = [(row["f"], (row["x"], row["y"]), exp[row["f"]]) for row in life if (row["x"], row["y"]) != exp[row["f"]]]
    r["track_bad"] = bad[:3]
    want(not bad, "F: the fish's place is not Aria's on %d frames: %r", len(bad), bad[:2])
    gone = next((row["f"] for row in rows if row["f"] > 0 and row["on"] != K_FISH), None)
    off = next((a for a in range(140) if int(hy + exp[a][1]) - rows[0].get("sy", t.read(BG1Y, 16) >> 2) > 208), None)
    r["gone"], r["off"] = gone, off
    want(gone is not None and off is not None and gone == off + 1, "F: the fish did not go the frame after it was 48 px "
         "below the screen: gone %r, off %r", gone, off)
    r["oam_bad"] = oam_bad[:2]
    want(not oam_bad, "F: the station's fish is not Aria's on %d frames: %r", len(oam_bad), oam_bad[:1])
    hits = [(row["f"], row["hit"]) for row in rows if row["hit"]]
    r["hits"], r["dealt"] = hits, t.read(CMB + 0x0E, 16) - d0
    want(not hits and r["dealt"] == 0, "F: the sprite put on the leaping fish was hurt (round 6: the leap does no damage, "
         "Aria's box is off out of water, m8-soma-souls.md 41.6): %r, dealt %d", hits, r["dealt"])
    if cell_free:
        broke = next((row["f"] for row in rows if row["cell"] == 0), None)
        r["block_broke"] = broke
        want(broke is not None and broke <= 41, "F: the missile block on the fish's path did not break: %r", broke)
    return r


def part_c(p, img, want):
    t = p.t
    r = {}
    clear_slots(t)
    t.write(CMB + 5, 8, CROW)
    t.write(SOMA_MP, 16, 80)
    for _ in range(4):
        hold_him(t)
        t.run(1)
    sx_, sy_ = s32(t.read(SOMA_S + 4, 32)) / 1024, s32(t.read(SOMA_S + 8, 32)) / 1024
    tab = SINE + p.delta - 0x08000000
    sine = lambda a: sine16(lambda i: int.from_bytes(img[tab + 2 * i:tab + 2 * i + 2], "little"), a)  # noqa: E731
    exp = [crow_place(sine, a, False) for a in range(51)]
    want(all(abs(exp[a][0] - v[0]) < 1e-5 and abs(exp[a][1] - v[1]) < 1e-5 for a, v in CROW_ARIA.items()),
         "C: Aria's arithmetic does not give Aria's measured places: %r",
         [(a, exp[a], v) for a, v in CROW_ARIA.items() if abs(exp[a][0] - v[0]) >= 1e-5][:2])
    parts, anim = sprite_frames(img, p.delta, 31)
    for f, ents in CROW_OAM.items():
        want(drawn(parts(anim_at(anim(2), f - 1))) == sorted(ents), "C: Aria's measured crow on frame %d is not the "
             "sprite data's", f)
    t.write(ENEMY + 0x14, 16, 999)
    mp0, d0 = t.read(SOMA_MP, 16), t.read(CMB + 0x0E, 16)
    rows, oam_bad = [], []
    t.keys("UP+B")
    for f in range(60):
        if f == 2:
            t.keys("none")
        hold_him(t)
        if 18 <= f <= 22:
            x, y = exp[f]
            keep_on(t, int((sx_ + x) * 4), int((sy_ + y - 10) * 4))
        else:
            keep_on(t, int(sx_ + 100) * 4, int(sy_ - 100) * 4)
        h_before = t.read(ENEMY + 0x14, 16)
        t.run(1)
        sp = bytes(t.mem(SPEAR0, 0x18))
        sx, sy = t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2
        row = {"f": f, "on": sp[0], "age": sp[2], "x": s32(int.from_bytes(sp[4:8], "little")) / 1024 - sx_,
               "y": s32(int.from_bytes(sp[8:12], "little")) / 1024 - sy_, "mp": t.read(SOMA_MP, 16),
               "hit": h_before - t.read(ENEMY + 0x14, 16)}
        if 1 <= f <= 52:
            a = f - 1
            pred = []
            if a <= 50:
                ex, ey = int((sx_ + exp[a][0]) // 1) - sx, int((sy_ + exp[a][1]) // 1) - sy
                pred = drawn(parts(anim_at(anim(2), a)))
            got = sorted((e[0] - ex, e[1] - ey, e[2], e[3], e[5]) for e in oam_row2(t)) if pred else oam_row2(t)
            if got != pred:
                oam_bad.append((f, got, pred))
        if f == 20:
            t.shot(os.path.join(p.out, "C-crow.png"))
        rows.append(row)
    r["rows"] = rows[:6]
    want(mp0 - rows[1]["mp"] == 10, "C: UP+B did not throw the crow for its cost (10): MP %d -> %d", mp0, rows[1]["mp"])
    life = [row for row in rows if row["on"] == K_CROW]
    want([row["f"] for row in life] == list(range(CROW_GONE)), "C: the crow is not out from the press frame to frame "
         "50: %r", [row["f"] for row in life][-1:])
    bad = [(row["f"], (row["x"], row["y"]), exp[row["f"]]) for row in life
           if abs(row["x"] - exp[row["f"]][0]) > 1 / 512 or abs(row["y"] - exp[row["f"]][1]) > 1 / 512]
    r["track_bad"] = bad[:3]
    want(not bad, "C: the crow's place is not Aria's on %d frames: %r", len(bad), bad[:2])
    r["oam_bad"] = oam_bad[:2]
    want(not oam_bad, "C: the station's crow is not Aria's on %d frames: %r", len(oam_bad), oam_bad[:1])
    hits = [(row["f"], row["hit"]) for row in rows if row["hit"]]
    r["hits"], r["dealt"] = hits, t.read(CMB + 0x0E, 16) - d0
    want(len(hits) == 1 and 18 <= hits[0][0] <= 22 and hits[0][1] == r["dealt"] > 0, "C: the sprite put on the crow's "
         "path is not hit once by what combat.c dealt: %r, dealt %d", hits, r["dealt"])
    return r


def part_n(p, img, want):
    """The Siren's note (byte 11) and Durga's katana (byte 13)."""
    t = p.t
    r = {}
    tab = SINE + p.delta - 0x08000000
    sine = lambda a: sine16(lambda i: int.from_bytes(img[tab + 2 * i:tab + 2 * i + 2], "little"), a)  # noqa: E731

    def note_track(a0, n, step):
        """Heights for frames 0..n-1 from angle a0 (each frame y += sine(a), a += 0x400); `step` the rounding."""
        y, a, out = -26.0, a0, []
        for _ in range(n):
            y += step(sine(a))
            a = (a + 0x400) & 0xFFFF
            out.append(y)
        return out
    aria = note_track(SIREN_A0, 150, lambda v: v / 65536)
    want(all(abs(aria[f] - v) < 0.001 for f, v in SIREN_ARIA.items()), "N: Aria's arithmetic from angle %#x does not "
         "give Aria's measured note: %r", SIREN_A0, [(f, aria[f], v) for f, v in SIREN_ARIA.items()][:3])
    for soul, kind, cost, frames in ((SIREN, K_SIREN, 10, 260), (DURGA, K_DURGA, 20, 60)):
        clear_slots(t)
        t.write(CMB + 5, 8, soul)
        t.write(SOMA_MP, 16, 80)
        for _ in range(4):
            hold_him(t)
            t.run(1)
        hx, hy = him(t)
        t.write(ENEMY + 0x14, 16, 999)
        mp0, d0 = t.read(SOMA_MP, 16), t.read(CMB + 0x0E, 16)
        rows = []
        t.keys("UP+B")
        for f in range(frames):
            if f == 2:
                t.keys("none")
            hold_him(t)
            sp = bytes(t.mem(SPEAR0, 0x18))
            if 4 <= f <= 8 and sp[0] == kind:
                keep_on(t, s32(int.from_bytes(sp[4:8], "little")) >> 8, s32(int.from_bytes(sp[8:12], "little")) >> 8)
            else:
                keep_on(t, (hx + 100) * 4, (hy - 100) * 4)
            h_before = t.read(ENEMY + 0x14, 16)
            t.run(1)
            sp = bytes(t.mem(SPEAR0, 0x18))
            rows.append({"f": f, "on": sp[0], "x": s32(int.from_bytes(sp[4:8], "little")) / 1024 - hx,
                         "y": s32(int.from_bytes(sp[8:12], "little")) / 1024 - hy,
                         "w": int.from_bytes(sp[0xC:0x10], "little"), "mp": t.read(SOMA_MP, 16),
                         "hit": h_before - t.read(ENEMY + 0x14, 16), "oam": oam_row2(t),
                         "cam": (t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2)})
        name = "N" if kind == K_SIREN else "K"
        res = {}
        want(mp0 - rows[1]["mp"] == cost, "%s: UP+B did not throw for its cost (%d): MP %d -> %d", name, cost, mp0,
             rows[1]["mp"])
        life = [q for q in rows if q["on"] == kind]
        want(life and life[0]["f"] == 0, "%s: not out from the press frame", name)
        if kind == K_SIREN:
            a0 = ((rows[0]["w"] & 0xFFFF) - 0x400) & 0xFFFF
            bit = rows[0]["w"] >> 16 & 1
            exp_y = note_track(a0, frames, lambda v: (v >> 6) / 1024)
            exp = [(-9.0 - f, exp_y[f]) for f in range(frames)]
            res["a0"], res["frame"] = a0, 2 + bit
            gone = next((f for f in range(frames) if not (-16 <= int((hx + exp[f][0]) // 1) - rows[0]["cam"][0] <= 256
                                                          and -16 <= int((hy + exp[f][1]) // 1) - rows[0]["cam"][1]
                                                          <= 176)), None)
            res["gone"] = gone
            want(gone is not None and [q["f"] for q in life] == list(range(gone + 1)), "N: the note does not go the "
                 "frame after it is 16 px off the screen (%r): %r", gone, life[-1:] and life[-1]["f"])
            pic = 2 + bit
            mirror = False
        else:
            exp = [(-12.0 - 4 * f, -26.0) for f in range(frames)]
            want(all(exp[f][0] == v for f, v in DURGA_ARIA.items()), "K: the arithmetic is not Aria's measured")
            gone = next(f for f in range(frames) if int(hx + exp[f][0]) - rows[0]["cam"][0] < -32)
            res["gone"] = gone
            want([q["f"] for q in life] == list(range(gone)), "K: the katana is not deleted the frame it is 32 px off "
                 "the screen (%d): %r", gone, life[-1:] and life[-1]["f"])
            pic = 2
            mirror = True
        bad = [(q["f"], (q["x"], q["y"]), exp[q["f"]]) for q in life if (q["x"], q["y"]) != exp[q["f"]]]
        res["track_bad"] = bad[:2]
        want(not bad, "%s: its flight is not the arithmetic on %d frames: %r", name, len(bad), bad[:2])
        parts, anim = sprite_frames(img, p.delta, 0 if kind == K_SIREN else 24)
        badp = []
        for q in rows[1:30]:
            pv = rows[q["f"] - 1]
            if pv["on"] != kind:
                continue
            ex, ey = int((hx + pv["x"]) // 1) - q["cam"][0], int((hy + pv["y"]) // 1) - q["cam"][1]
            got = sorted((e[0] - ex, e[1] - ey, e[2], e[3], e[5]) for e in q["oam"])
            if got != pieces(drawn(parts(pic), left=mirror)):
                badp.append((q["f"], got, pieces(drawn(parts(pic), left=mirror))))
        want(not badp, "%s: its picture is not the sprite data's frame %d on %d frames: %r", name, pic, len(badp),
             badp[:1])
        hits = [(q["f"], q["hit"]) for q in rows if q["hit"]]
        res["hits"] = hits
        want(len(hits) == 1 and hits[0][1] == t.read(CMB + 0x0E, 16) - d0 > 0, "%s: the sprite kept on it is not hit "
             "once: %r", name, hits)
        r[name] = res
        for _ in range(10):
            hold_him(t)
            t.run(1)
    return r


def session(img_path, out, want):
    img = open(img_path, "rb").read()
    p = Play(img_path, out, "tmp-r4")
    p.out = out
    t = p.t
    res = {}
    try:
        p.new()
        p.wait_aria()
        want(record(p, AXE, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA_S, 8) == 1, "not Soma in room 21 (room %d)",
             t.read(F.F_ROOM, 8))
        want(t.read(CMB + 5, 8) == AXE, "his red soul is not the Axe Armor on the station: %d", t.read(CMB + 5, 8))
        pin_phase(t)                    # round 5 (lane M2): soma_souls_red.pin_phase
        for _ in range(30):
            hold_him(t)
            t.run(1)
        res["A"] = part_a(p, img, want)
        for _ in range(20):
            hold_him(t)
            t.run(1)
        res["R"] = part_r(p, img, want)
        for _ in range(20):
            hold_him(t)
            t.run(1)
        res["F"] = part_f(p, img, want)
        for _ in range(20):
            hold_him(t)
            t.run(1)
        res["C"] = part_c(p, img, want)
        res.update(part_n(p, img, want))
    finally:
        t.close()
    return res


def soma_reds(check="soma-reds", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_REDS_MUTATE", "")
    name = "soma-reds" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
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


CHECKS = {"soma-reds": soma_reds,
          "soma-reds-mars-demo": lambda: soma_reds("soma-reds-mars-demo", "mars-demo")}
