"""Lane O, round 5 (docs/design/m8-soma-souls.md 14): the red souls src/soma/reds.c builds in round 5, on the station,
thrown with UP+B. Each part is one soul, measured in Aria first (tools/spikes/soma-souls/red_soul.py, the castle room
of 0x8001, thrown left) and its routine read (ref/cvaos); the yardstick below is Aria's rule as read, checked against
Aria's measured figures where the castle could show them.

soma-reds5       vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA; his record written from Aria's own player block with the Ghost (byte 10) owned and equipped and MP 80; a
  hand-over to s1-save-room and the walk to Sector 1 room 21 (as soma-faults S), so he faces left. The room's sprite
  in slot 1 is given health 999, kept where the part says and frozen there (Fusion's freeze timer: its own AI does
  not move it), his HP and Fusion's invincibility timer held.
  G  The Ghost. The sprite 70 px before him and 40 px up. UP+B: MP falls by the record's cost (16); two slots are
     spirits (kind 0x1B) from the press frame, 16 px from his whole pixel 24 px up at headings h of Aria's ranges
     ((chance 0 .. 0xFFF) - 0x7800, and that + 0x6000), placed by Aria's sine exactly (16.16); unmoved while their
     animation plays (entry 21's 1, 15 frames: Aria's measured spirits stood still to frame 14); on its last frame
     each chooses the sprite (the only enemy on the screen) and from then on every frame is Aria's rule from the
     frame before: speed + 0.125 a frame to 4 px, heading turned 0x300 toward the sprite's middle (the BIOS's
     ArcTan2 of the whole-pixel difference: the way is asserted except within 64 of the turn's two edges), moved by
     (sin >> 8) x (speed >> 8) in 16.16 exactly; the sprite is hit (health falls), and a spirit's heading is
     constant from the frame after its hit; each is deleted the frame its whole pixel is more than 24 px off the
     screen. Hardware OAM, every frame, is the sprite data's pictures of the frame before: the animation's frame,
     then the trail of frames 16-20 at its whole pixels 0, 2, 4, 6, 8 frames before (from the anim's end on; Aria
     also draws frame 16 at its place, the trail's first again: drawn once here); ten frames after the choice the
     tiles under every entry are cells of entry 21's sheet, and row 2 holds its colours. Aria's song 0xD6 is the last
     started on the frame after the press. G2: the sprite made one no soul may choose (IGNORE_PROJECTILES): the
     spirits turn 0x300 each frame toward points of the screen for 64 frames, then fly straight.
  T  The Tiny Devil (byte 12). The sprite 60 px before him and 20 px up. UP+B: MP falls by 18; three slots are
     blades (kind 0x1C) 8 px in front and 26 px up, headings 0x9800, 0x8000, 0x6800 (thrown left; Aria's measured);
     unmoved for their animation (entry 21's 0, 16 frames: Aria's measured blades moved from frame 16); then each
     seeks the sprite by Aria's rule (0.25 a frame to 5 px, turn 0x100), hits it, goes straight from the frame after.
     OAM: the animation's frames unmirrored (Aria's measured: frames 6 .. 4 as the sprite data has them), then the
     frame by heading (((h + 0x4000) toward 0 by 0x1000) & 15: 14, 12, 10 for the three, Aria's measured) and one
     copy, semi-transparent, at its place and picture 3 frames before on even ages and 7 on odd. Aria's 0x1A3 the
     frame after the press; 0x134 as the blades choose.
soma-reds5-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_REDS5_MUTATE), each must make the check fail:
  none      REDS_MUT_NONE: reds.c's souls are not built (UP+B swings his weapon).
  blind     REDS_MUT_SEEK_BLIND: the seekers never choose a target.
  straight  REDS_MUT_SEEK_STRAIGHT: the seekers never turn.
  silent    SOMA_SND_MUT_REDS: the red souls' songs are not played.
"""
import json
import math
import os

from . import _common as C
from .soma_life import Play, INVINC, TO_ROOM21, SAVE_ROOM, ROOM21
from . import frontend_common as F
from .soma_souls_red import (record, keep_on, hold_him, clear_slots, him, s32, s16, gfx_entry, SOMA_S, SOMA_MP, CMB,
                             SPEAR0, ENEMY, BG1X, BG1Y, RED_SOULS)
from .soma_reds import sprite_frames, mirrored, pieces, anim_at, sine16, SINE

GHOST, DEVIL = 10, 12                                  # equipped bytes
K_GHOST, K_DEVIL = 0x1B, 0x1C
SIDE_FRAC, SIDE_TARGET = 0x03006630, 0x03006774
SND_LAST = 0x030062C0 + 0xA6
SEEK_GFX = 21
# Aria, measured (red_soul.py "Ghost" / "Tiny Devil", no enemy in the room): the Ghost's spirits stood still to
# frame 14 and moved from 15; the Tiny Devil's blades stood to 15, moved from 16, headings 0x9800, 0x8000, 0x6800,
# their frames by heading 14, 12, 10.
GHOST_STILL, DEVIL_STILL = 14, 15
DEVIL_H = [0x9800, 0x8000, 0x6800]
DEVIL_FRAMES = [14, 12, 10]
MUTS = {"none": "REDS_MUT_NONE", "blind": "REDS_MUT_SEEK_BLIND", "straight": "REDS_MUT_SEEK_STRAIGHT",
        "silent": "SOMA_SND_MUT_REDS"}
SPRITE_IGNORE_PROJ = 0x8000
PROF = 0x030067F0                 # soma.c SOMA_PROF (with SOMA_REDS5_PROF=1 only): scanlines of his update, souls, draw


def slots(t):
    """The six spear slots: (on, right, age, drawn, x, y, vy, frac, target)."""
    out = []
    for k in range(6):
        b = bytes(t.mem(SPEAR0 + 0x18 * k, 0x18))
        out.append({"on": b[0], "right": b[1], "age": b[2], "drawn": b[3],
                    "x": s32(int.from_bytes(b[4:8], "little")), "y": s32(int.from_bytes(b[8:12], "little")),
                    "vy": int.from_bytes(b[12:16], "little"), "frac": t.read(SIDE_FRAC + 2 * k, 16),
                    "tgt": t.read(SIDE_TARGET + k, 8)})
    return out


def oam_all(t):
    """Hardware OAM in palette row 2: (x, y, w, h, tile, flips, semi)."""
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
        out.append((x, y, w, h, a2 & 0x3FF, (a1 >> 12) & 3, (a0 >> 10) & 3 == 1))
    return out


def tgt_point(t):
    """The sprite's middle, whole pixels (reds.c tgt_point)."""
    sy, sx = t.read(ENEMY + 2, 16), t.read(ENEMY + 4, 16)
    top, bot = s16(t.read(ENEMY + 0x0A, 16)), s16(t.read(ENEMY + 0x0C, 16))
    lf, rt = s16(t.read(ENEMY + 0x0E, 16)), s16(t.read(ENEMY + 0x10, 16))
    return (sx + ((lf + rt) >> 1)) >> 2, (sy + ((top + bot) >> 1)) >> 2


def p16(s):
    """A slot's 16.16 place from its 1/1024 px and the fraction kept."""
    return s["x"] * 64 + (s["frac"] & 63), s["y"] * 64 + (s["frac"] >> 6 & 63)


def turn_ok(h, h2, ox, oy, tx, ty, turn):
    """Aria's turn toward (tx, ty) from (ox, oy): h2 is h +- turn the shorter way (either within 64 of an edge)."""
    a = math.atan2(ty - oy, tx - ox) * 0x8000 / math.pi
    a = int(round(a)) & 0xFFFF
    d = a - s16(h)
    plus = (d <= 0x7FFF) if d > 0 else (d < -0x8000)
    want = (h + (turn if plus else -turn)) & 0xFFFF
    near = min(abs(d), abs(abs(d) - 0x8000)) < 64
    return h2 == want or (near and h2 in ((h + turn) & 0xFFFF, (h - turn) & 0xFFFF))


def throw(p, soul, mp, frames, keep=None, before=None, tiles_at=None):
    """UP+B with soul equipped; per frame the slots, the sprite, OAM, camera, the song started last; on the frames
    keyed in tiles_at, the OBJ tiles under every entry of row 2 and row 2's colours."""
    tiles_at = {} if tiles_at is None else tiles_at
    t = p.t
    clear_slots(t)
    t.write(CMB + 5, 8, soul)
    t.write(SOMA_MP, 16, mp)
    for _ in range(4):
        hold_him(t)
        if keep:
            keep()
        t.run(1)
    hx, hy = him(t)
    mp0 = t.read(SOMA_MP, 16)
    if before:
        before(hx, hy)
    rows = []
    t.keys("UP+B")
    for f in range(frames):
        if f == 2:
            t.keys("none")
        hold_him(t)
        if f in tiles_at or f + 1 in tiles_at:
            t.write(INVINC, 8, 0)                       # (his flicker blends row 2 every other two frames)
        if keep:
            keep()
        tp = tgt_point(t)
        h0 = t.read(ENEMY + 0x14, 16)
        t.run(1)
        oam = oam_all(t)
        if f in tiles_at:                               # the tiles under each entry, and row 2's colours
            tiles_at[f] = ([(e, bytes(t.mem(0x06010000 + 32 * (e[4] + 32 * r + c), 32)))
                            for e in oam for r in range(e[3] // 8) for c in range(e[2] // 8)],
                           bytes(t.mem(0x05000240, 32)))
        rows.append({"f": f, "sl": slots(t), "tp": tp, "hit": h0 - t.read(ENEMY + 0x14, 16), "oam": oam,
                     "cam": (t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2), "snd": t.read(SND_LAST, 16),
                     "mp": t.read(SOMA_MP, 16), "prof": bytes(t.mem(PROF, 8)).hex()})
    return hx, hy, mp0, rows


def tracks(rows, kind):
    """Each object of `kind` by its slot: [(frame, state)] in order of appearance."""
    out = {}
    for r in rows:
        for k, s in enumerate(r["sl"]):
            if s["on"] == kind:
                out.setdefault(k, []).append((r["f"], s))
    return out


def seek_part(p, img, want, name, soul, kind, cost, nobj, anim, still, inc, steps, turn, sound, at_pos, nb, enemy):
    t = p.t
    tab = SINE + p.delta - 0x08000000
    sine = lambda a: sine16(lambda i: int.from_bytes(img[tab + 2 * i:tab + 2 * i + 2], "little"), a)  # noqa: E731
    parts, anims = sprite_frames(img, p.delta, SEEK_GFX)
    seq = anims(anim)
    alen = sum(d for _, d in seq)
    r = {"anim_len": alen}
    want(alen == still + 1, "%s: the animation is not %d frames (Aria's spirits stood still to frame %d): %d", name,
         still + 1, still, alen)
    ex, ey = enemy

    def keep():
        hx, hy = him(t)
        keep_on(t, (hx + ex) * 4, (hy + ey) * 4)
        t.write(ENEMY + 0x32, 8, 30)                    # its freeze timer: its own AI holds it still
        t.write(ENEMY + 0x14, 16, max(t.read(ENEMY + 0x14, 16), 500))
    tiles_at = {still + 10: None}
    hx, hy, mp0, rows = throw(p, soul, 80, 120, keep, tiles_at=tiles_at)
    r["him"] = (hx, hy)
    # the tiles: every 8 x 8 tile under the entries drawn is a tile of entry 21's sheet at its frames' cells
    sheet, pal = gfx_entry(img, p.delta, SEEK_GFX, 0), gfx_entry(img, p.delta, SEEK_GFX, 1)
    shown, colours = tiles_at[still + 10]
    cells = set()
    for fr in range(16) if kind == K_DEVIL else range(16, 21):
        for x0, y0, sx, sy, w, hh, fl in parts(fr):
            for rr in range(hh // 8):
                for cc in range(w // 8):
                    cells.add(bytes(img[sheet + (sy // 8 + rr) * 0x200 + (sx // 8 + cc) * 0x20:][:0x20]))
    tbad = [e[4] for e, b in shown if b not in cells]
    r["tiles"] = (len(shown), tbad[:4])
    want(shown and not tbad, "%s: the tiles under its entries are not entry 21's cells: %r", name, r["tiles"])
    want(colours[2:] == bytes(img[pal + 2:pal + 32]), "%s: row 2 is not entry 21's colours", name)
    want(mp0 - rows[1]["mp"] == cost, "%s: UP+B did not throw for its cost (%d): MP %d -> %d", name, cost, mp0,
         rows[1]["mp"])
    tr = tracks(rows, kind)
    r["slots"] = sorted(tr)
    want(len(tr) == nobj and all(v[0][0] == 0 for v in tr.values()), "%s: not %d objects from the press frame: %r",
         name, nobj, {k: v[0][0] for k, v in tr.items()})
    bad, hits, gone = [], [], {}
    for n, (k, life) in enumerate(sorted(tr.items())):
        s0 = life[0][1]
        h = s0["vy"] & 0xFFFF
        okp = at_pos(n, h, hx, hy, s0, sine)
        if okp is not True:
            bad.append(("place", k, okp))
        for (f, s), (f2, s2) in zip(life, life[1:]):
            if f2 != f + 1 or s2["age"] != s["age"] + 1:
                bad.append(("frame lost", k, f, f2))
                break
            w, w2 = s["vy"], s2["vy"]
            ph, ph2 = w >> 22 & 3, w2 >> 22 & 3
            if s2["age"] <= still:
                if (s2["x"], s2["y"]) != (s0["x"], s0["y"]) or (s2["age"] == still) != (ph2 != 0):
                    bad.append(("still", k, f2, ph2))
                if s2["age"] == still:
                    if ph2 != 1 or s2["tgt"] != 2 or (w2 >> 24 & 127) != 64:
                        bad.append(("no target", k, f2, ph2, s2["tgt"]))
                continue
            spd = min((w >> 16 & 63) + 1, steps)
            if (w2 >> 16 & 63) != spd:
                bad.append(("speed", k, f2, w2 >> 16 & 63, spd))
            h, h2 = w & 0xFFFF, w2 & 0xFFFF
            ox, oy = s["x"] >> 10, s["y"] >> 10
            if ph == 1:
                tx, ty = rows[f2]["tp"]
                if not turn_ok(h, h2, ox, oy, tx, ty, turn):
                    bad.append(("turn", k, f2, hex(h), hex(h2), (ox, oy), (tx, ty)))
            elif h2 != h:
                bad.append(("straight", k, f2, hex(h), hex(h2)))
            v = (spd * inc) >> 8
            x16, y16 = p16(s)
            nx, ny = x16 + (sine(s16(h2) + 0x4000) >> 8) * v, y16 + (sine(s16(h2)) >> 8) * v
            if (nx, ny) != p16(s2):
                bad.append(("move", k, f2, (nx, ny), p16(s2)))
        last_f, last = life[-1]
        gone[k] = last_f
        if last_f < len(rows) - 1:
            cam = rows[last_f + 1]["cam"]
            # deleted the frame it is more than 24 px off: its last frame was within (the next is not recorded)
            lx, ly = (last["x"] >> 10) - rows[last_f]["cam"][0], (last["y"] >> 10) - rows[last_f]["cam"][1]
            if not (-24 <= lx <= 264 and -24 <= ly <= 184):
                bad.append(("shown off screen", k, last_f, (lx, ly), cam))
        hitf = [f for (f, s), (f2, s2) in zip(life, life[1:]) if s2["vy"] >> 31 and not s["vy"] >> 31]
        if hitf:
            hits.append((k, hitf[0]))
            after = [s["vy"] & 0xFFFF for f, s in life if f > hitf[0] + 1]
            if len(set(after)) > 1:
                bad.append(("turns after its hit", k, hitf[0]))
    r["bad"] = bad[:6]
    r["hits"], r["gone"] = hits, gone
    want(not bad, "%s: %d frames not Aria's rule: %r", name, len(bad), bad[:4])
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    r["dealt"] = dealt
    want(len(dealt) >= nb, "%s: the sprite is hit %d times, fewer than %d: %r", name, len(dealt), nb, dealt)
    want(len(gone) == nobj and all(f < len(rows) - 1 for f in gone.values()), "%s: not all gone in %d frames: %r",
         name, len(rows), gone)
    # its pictures: the sprite data's, from the slots of the frame before
    hist = {}
    obad = []
    for q in rows[1:100]:
        f = q["f"]
        pv = rows[f - 1]
        want_e = []
        for k, s in enumerate(pv["sl"]):
            if s["on"] != kind:
                continue
            hist.setdefault(k, {})
            x, y = s["x"] >> 10, s["y"] >> 10
            hist[k][s["age"]] = (x, y, s)
            cx, cy = x - pv["cam"][0], y - pv["cam"][1]
            ph = s["vy"] >> 22 & 3
            if not ph:
                fr = anim_at(seq, s["age"])
                want_e += [(cx + a, cy + b, w, hh, fl) for a, b, w, hh, fl in pieces(mirrored(parts(fr), False))]
                continue
            if kind == K_GHOST:
                pics = []                       # (the spirit's own picture is the trail's first: drawn once)
                for i in range(5):
                    a = max(s["age"] - 2 * i, still)
                    pics.append((16 + i, hist[k][a][0], hist[k][a][1]))
                semi = [False] * 5
            else:
                back = 7 if s["age"] & 1 else 3
                a = max(s["age"] - back, still)
                # the copy's picture: the frame by heading it had then; before the choice, the animation's last
                fb = devil_frame(hist[k][a][2]["vy"] & 0xFFFF) if s["age"] - back >= still else anim_at(seq, still)
                pics = [(devil_frame(s["vy"] & 0xFFFF), x, y), (fb, hist[k][a][0], hist[k][a][1])]
                semi = [False, True]
            for (fr, px, py), sm in zip(pics, semi):
                want_e += [(px - pv["cam"][0] + a, py - pv["cam"][1] + b, w, hh, fl, sm)
                           for a, b, w, hh, fl in pieces(mirrored(parts(fr), False))]
        # (an entry wholly off the screen is not written: reds.c put's rule, x or y 64 px out or more)
        want_e = [e for e in want_e if -64 < e[0] < 240 and -64 < e[1] < 160]
        if kind == K_GHOST:
            got = sorted((x, y, w, h, fl) for x, y, w, h, tl, fl, sm in q["oam"])
            want_e = sorted(e[:5] for e in want_e)
        else:
            got = sorted((x, y, w, h, fl, sm) for x, y, w, h, tl, fl, sm in q["oam"])
            want_e = sorted(e if len(e) == 6 else e + (False,) for e in want_e)
        if got != want_e:
            obad.append((f, got[:4], want_e[:4]))
    r["oam_bad"] = obad[:3]
    want(not obad, "%s: OAM is not the sprite data's pictures on %d frames: %r", name, len(obad), obad[:2])
    snd = [q["snd"] for q in rows[:3]]
    r["snd"] = snd
    want(snd[1] == sound, "%s: Aria's song 0x%X is not started the frame after the press: %r", name, sound, snd)
    rec = img[RED_SOULS + p.delta - 0x08000000 + 16 * soul:][:16]
    r["element"] = int.from_bytes(rec[0xC:0xE], "little")
    for _ in range(20):
        hold_him(t)
        t.run(1)
    return r, rows


def devil_frame(h):
    a = s16(h) + 0x4000
    if a < 0:
        a = s16(h) + 0x4FFF
    return (a >> 12) & 15


def part_g(p, img, want):
    t = p.t

    def at(n, h, hx, hy, s0, sine):
        lo = (0x8800, 0x97FF) if n == 0 else (0xE800, 0xF7FF)
        if not lo[0] <= h <= lo[1]:
            return ("heading", hex(h))
        x16 = (hx << 16) + (sine(s16(h) + 0x4000) << 4)
        y16 = ((hy - 24) << 16) + (sine(s16(h)) << 4)
        return True if p16(s0) == (x16, y16) else ("at", p16(s0), (x16, y16))
    r, rows = seek_part(p, img, want, "G", GHOST, K_GHOST, 16, 2, 1, GHOST_STILL, 0x2000, 32, 0x300, 0xD6, at, 1,
                        (-70, -40))
    want(r["element"] == 0x20, "G: the Ghost's record +0xC is not 0x20: %r", r["element"])
    # G2: no sprite to choose: points of the screen for 64 frames, then straight
    t.write(ENEMY, 16, t.read(ENEMY, 16) | SPRITE_IGNORE_PROJ)
    _, _, _, rows2 = throw(p, GHOST, 80, 100)
    t.write(ENEMY, 16, t.read(ENEMY, 16) & ~SPRITE_IGNORE_PROJ)
    tr = tracks(rows2, K_GHOST)
    bad = []
    for k, life in tr.items():
        for (f, s), (f2, s2) in zip(life, life[1:]):
            ph2, a2 = s2["vy"] >> 22 & 3, s2["age"]
            d = (s2["vy"] - s["vy"]) & 0xFFFF
            if a2 == GHOST_STILL and ph2 != 2:
                bad.append(("not a point", k, f2, ph2))
            if GHOST_STILL < a2 <= GHOST_STILL + 64 and d not in (0x300, 0x10000 - 0x300):
                bad.append(("no turn", k, f2, hex(d)))
            if a2 > GHOST_STILL + 64 and (d or ph2 != 3):
                bad.append(("not straight", k, f2, hex(d), ph2))
    r["G2"] = {"slots": sorted(tr), "bad": bad[:4]}
    r["prof"] = [q["prof"] for q in rows[:60]]
    want(len(tr) == 2 and not bad, "G2: with no enemy the spirits do not seek points then fly straight: %r", bad[:3])
    return r


def part_t(p, img, want):
    def at(n, h, hx, hy, s0, sine):
        if h != DEVIL_H[n]:
            return ("heading", hex(h), hex(DEVIL_H[n]))
        if devil_frame(h) != DEVIL_FRAMES[n]:
            return ("frame", devil_frame(h))
        return True if (s0["x"], s0["y"]) == ((hx - 8) << 10, (hy - 26) << 10) else ("at", s0["x"], s0["y"])
    r, rows = seek_part(p, img, want, "T", DEVIL, K_DEVIL, 18, 3, 0, DEVIL_STILL, 0x4000, 20, 0x100, 0x1A3, at, 1,
                        (-60, -20))
    choose = [q["snd"] for q in rows if q["f"] == DEVIL_STILL]
    r["snd_choose"] = choose
    want(choose == [0x134], "T: Aria's song 0x134 is not started as the blades choose: %r", choose)
    want(r["element"] == 1, "T: the Tiny Devil's record +0xC is not 1: %r", r["element"])
    return r


def session(img_path, out, want):
    img = open(img_path, "rb").read()
    p = Play(img_path, out, "tmp-r5")
    p.out = out
    t = p.t
    res = {}
    try:
        p.new()
        p.wait_aria()
        want(record(p, GHOST, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA_S, 8) == 1, "not Soma in room 21 (room %d)",
             t.read(F.F_ROOM, 8))
        for _ in range(30):
            hold_him(t)
            t.run(1)
        res["G"] = part_g(p, img, want)
        res["T"] = part_t(p, img, want)
    finally:
        t.close()
    return res


def soma_reds5(check="soma-reds5", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_REDS5_MUTATE", "")
    name = "soma-reds5" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    defs = {MUTS[mut]: 1} if mut in MUTS else {}
    if os.environ.get("SOMA_REDS5_PROF"):           # (a measurement, not the check: the frame's scanlines recorded)
        defs["SOMA_PROF"] = 1
        name += "-prof"
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defs or None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res.update(session(img, out, want))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-reds5": soma_reds5,
          "soma-reds5-mars-demo": lambda: soma_reds5("soma-reds5-mars-demo", "mars-demo")}
