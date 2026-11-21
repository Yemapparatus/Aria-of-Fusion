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
  A  Arachne (byte 16) and M Mudman (byte 21), the thrower's variants 6 and 7 through Arachne's own routine: MP falls by
     the record's cost; its flight from the throw's frame is the variant's arithmetic (read from the image), which
     equals Aria's measured places; the sprite put on its path is hit once, on the frame its frame's box meets it;
     from the next frame it holds on at its place against the sprite as the sprite is moved; the web stands 16
     frames blinking (frame 5) and goes, the mud splashes (Aria's 0xD2) and goes at once when the sprite's health
     is gone; OAM the sprite data's frames (the flight's animation, the web's frame 5 every other frame, the mud's
     animation 2), mirrored thrown left.
  F  Fleaman (byte 17), between two walls on a whole floor (as W): MP falls by 15; its first frames equal Aria's
     measured places; every frame it moves 1.5 px its way, or is back where it was and turned at a wall; its
     vertical speed falls by Aria's gravity, and on the floor it springs again, a hop (-1 px a frame) or a leap (-5
     to -4); on frame 160 it fades, 16 frames, and goes; its OAM the sprite data's frame by its vertical speed
     (mirrored while it moves right), frame 10 every other frame as it fades; Aria's 0x19C the frame after the press.
  E  Altair (byte 20), the sprite kept where the eagle is made: MP falls by 22; its place by its age is Aria's
     measured (still 32 frames where it was made, 20 px in front and 26 up, then 2.5 px a frame forward); the sprite
     is hit once, on frame 32, when its box goes live; it goes the frame it is 24 px off the screen; its OAM the sprite
     data's animations 1, 2 and 0 by its age, mirrored thrown right; Aria's 0xD6 the frame after the press and 0xEE at
     its first wing beat.
  B  The Beam Skeleton (byte 39), L Legion (49), D the Demon Lord (43), the sprite kept in their boxes' way: MP falls
     by the record's cost; the Beam Skeleton and Legion are at Aria's measured place with him (his whole pixel, 20 px
     in front and 16 up; his whole pixel) every frame, out for their animation's frames as Aria's (59, 76), no frame
     lost; the demon where it was made, its flame at Aria's measured places from frame 28 and with Aria's measured
     matrices (two 32 x 16 affine halves); the sprite hit once; a missile block in the beam's way breaks; OAM the
     sprite data's frames mirrored as he faced; Aria's songs (0x1A9 and the hum 0xCE at its entry 10 or 12, stopped
     at its end; 0x1A4 and 0x12A). X the Lightning Doll (byte 45) and V Valkyrie (46) the same way where they were
     made: the doll's box 16 px wide growing 8 a frame from its animation's entry 4 to 128 (Aria's measured widths), the
     sprite hit as the box reaches it, upside down as its chance said, 0xE9 and 0x1A9; Valkyrie's 58 frames and 10 more
     blinking (Aria's 68), 0x1AF.
  N  Nightmare (byte 31), the sprite in its way: MP falls by 30; its places Aria's measured (from his whole pixel 8 px
     in front at his feet, 0.25 px a frame and 0.125 more each frame), no frame lost; deleted the frame it is 32 px off
     the screen; the sprite hit once; OAM its looped frames, marked semi-transparent for its first 16, then with one
     copy by turns (3 frames behind on even ages, 7 on odd, semi-transparent, with its current frame); 0xE1 and 0x19C.
  O  Another owner (reds.c reds_owner, 14.13, for lane S's mirror), written into RAM by the check around his own Ghost
     throw (his slots and masks, its side state at EWRAM 0x0201A020, no hit function, tiles 0x300, row 11, matrices from 17,
     a point 60 px before him and 40 up): the spirits seek the point (Aria's turn), keep their state in the owner's
     (the hero's mark as target; his own untouched), hurt nothing, break no block put on their way, and draw in tiles
     0x300-0x33C and row 11, none in row 2.
  S  The songs of rounds 3 and 4's souls (each thrown in turn): the Bat 0xE2, the Skeleton's and the thrower's
     variants their record's +0x10 (read from the image), the Merman 0xED, the Axe Armor 0xE3, the Killer Fish 0x19C,
     the Blue Crow 0xEE, Durga 0xC7 the frame after the press; the Siren one of its two (read) by the chance bit that
     picks its frame; the Skull Archer's arrow 0xC8 as it is loosed on frame 53.
  W  The Student Witch (byte 15). A wall on its way: the floor's own clip value put 72 px before him at his middle's
     height, and in the floor's row between them (room 21 has a two-cell hole where the cat lands). UP+B: MP falls by 20; one slot is the cat (kind 0x1D), made 8 px in front and 26 px up and moved on the
     throw's frame (Aria's frame 0: 2 px forward, 0.125 down); 2 px a frame forward while it runs; it lands with Aria's
     song 0xD0 and runs with its feet on the floor (Aria's probe table read from the image); the wall puts it back
     where it was across on that frame (Aria's sub_0806CAF8), it stands there 16 frames and goes on the 17th; its OAM
     the sprite data's animation (0 or 1 as its chance said) looped, mirrored as it faces, shown every other frame
     while it stands.
soma-reds5-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_REDS5_MUTATE), each must make the check fail:
  none      REDS_MUT_NONE: reds.c's souls are not built (UP+B swings his weapon).
  blind     REDS_MUT_SEEK_BLIND: the seekers never choose a target.
  straight  REDS_MUT_SEEK_STRAIGHT: the seekers never turn.
  silent    SOMA_SND_MUT_REDS: the red souls' songs are not played.
  catfloat  REDS_MUT_CAT_FLOAT: the cat meets no floor or wall.
  webloose  REDS_MUT_WEB_LOOSE: the web and the mud fly on through what they hit.
  fleaflat  REDS_MUT_FLEA_FLAT: the flea never springs.
  eaglestill REDS_MUT_EAGLE_STILL: the eagle never flies.
  attplace  REDS_MUT_ATT_PLACE: the Beam Skeleton stands at his whole pixel itself.
  flamestill REDS_MUT_FLAME_STILL: the Demon Lord's flame does not move.
  dollshort REDS_MUT_DOLL_SHORT: the Lightning Doll's lightning never grows.
  silent4   SOMA_SND_MUT_REDS4: the songs of rounds 3 and 4's red souls are not played.
  nmarestill REDS_MUT_NMARE_STILL: Nightmare does not move.
  ownerignored REDS_MUT_OWNER_IGNORED: an owner set by reds_owner is never seen.
  once      REDS_MUT_ONCE_A_THROW: one hit a sprite a throw, as before round 6's playtest batch (B, L, D, X, N fail: the
            sprite in a lingering box is hit again every N + 1 frames in Aria, m8-soma-souls.md 42.7).
"""
import json
import math
import os

from . import _common as C
from .soma_life import Play, INVINC, TO_ROOM21, SAVE_ROOM, ROOM21
from . import frontend_common as F
from .soma_souls_red import (rehits_ok, ARIA_RED_WAIT, record, keep_on, hold_him, clear_slots, him, s32, s16, gfx_entry, clip_addr, SOMA_S,
                             SOMA_MP, CMB, SPEAR0, ENEMY, BG1X, BG1Y, RED_SOULS, MISSILE_BLOCK)
from .soma_reds import sprite_frames, mirrored, pieces, anim_at, sine16, SINE, drawn

GHOST, DEVIL, CAT, ARACHNE, MUDMAN, FLEAMAN, ALTAIR = 10, 12, 15, 16, 21, 17, 20   # equipped bytes
BEAMSKEL, LEGION, DEMONLORD, LDOLL, VALKYRIE, NIGHTMARE = 39, 49, 43, 45, 46, 31
K_NMARE = 0x26
# (red_soul.py "Nightmare", thrown left): its x relative to his exact place by frame (at his feet throughout)
NMARE_ARIA = {0: -8.625, 1: -9.125, 5: -12.375, 10: -19.25, 20: -42.375, 30: -78.0, 40: -126.125}
K_GHOST, K_DEVIL, K_CAT, K_WEB, K_FLEA, K_EAGLE = 0x1B, 0x1C, 0x1D, 0x1E, 0x1F, 0x20
K_BEAM, K_LEGION, K_DEMON, K_DOLL, K_VALK = 0x21, 0x22, 0x23, 0x24, 0x25
# Aria, measured (red_soul.py, thrown left), relative to his exact place (172.25, 111): the Beam Skeleton (-20.25, -16)
# and Legion (-0.25, 0) on every frame they are out (frames 0-58, 0-75), the demon (-8.25, -16) to frame 36, its flame
DEMON_FLAME_ARIA = {28: -19.766, 29: -21.297, 30: -22.844, 31: -24.406, 35: -30.812, 40: -39.172, 50: -57.062,
                    60: -76.516, 70: -97.531}
DEMON_FLAME_MTX = {29: [-255, 13, 13, 255], 30: [-254, 27, 27, 254], 31: [-252, 41, 41, 252], 32: [-250, 54, 54, 250],
                   33: [-246, 68, 68, 246]}
ATT_ARIA = {BEAMSKEL: ((-20.25, -16.0), 58), LEGION: ((-0.25, 0.0), 75), DEMONLORD: ((-8.25, -16.0), 36),
            LDOLL: ((-16.25, -28.0), 23), VALKYRIE: ((-20.25, -16.0), 67)}
# (red_soul.py "Lightning Doll"): its box's width by frame (its +0xD): 16 to frame 7, then 8 more a frame
DOLL_W_ARIA = {0: 16, 10: 40, 15: 80, 20: 120}
SONG_TABLE = 0x0827CD38           # vanilla Aria: the songs, 8 B (header, u16 player) (symbols.txt sa_a_gSongTable)
TRACK_DATA = 0x080A8CDC           # Fusion: sMusicTrackDataRom, 12 B a group (track RAM first)
SND_SRC = 0x030062C0 + 0x80       # sound.c SRC(g): the Aria header group g last got
# Aria, measured (red_soul.py "Altair", thrown left): its x relative to his exact place by frame (26 px up throughout)
EAGLE_ARIA = {0: -20.25, 31: -20.25, 32: -20.25, 35: -27.75, 40: -40.25, 50: -65.25, 60: -90.25, 80: -140.25}
# Aria, measured (red_soul.py "Fleaman", thrown left): its place relative to his exact place, frames 0-3 and 10
FLEA_ARIA = {0: (-9.75, -25.875), 1: (-11.25, -25.625), 2: (-12.75, -25.25), 3: (-14.25, -24.75), 10: (-24.75, -17.75)}
THROWER = 0x084F12C8              # vanilla Aria: the thrower's variants, 24 B (Arachne 6, Mudman 7)
# Aria, measured (red_soul.py "Arachne" / "Mudman", thrown left): places relative to his exact place (172.25, 111)
WEB_ARIA = {ARACHNE: {0: (-11.25, -26.875), 1: (-14.25, -27.625), 2: (-17.25, -28.25), 20: (-71.25, -18.125),
                      40: (-131.25, 40.625)},
            MUDMAN: {0: (-10.75, -27.875), 1: (-13.25, -29.625), 2: (-15.75, -31.25), 20: (-60.75, -39.125),
                     40: (-110.75, -0.375)}}
CAT_PROBE = 0x084F12BC            # vanilla Aria: the cat's probe table (count, top, bottom, side x, side ys)
SIDE_FRAC, SIDE_TARGET = 0x03006630, 0x03006774
SND_LAST = 0x030062C0 + 0xA6
SND_SRC, SND_STARTED = 0x030062C0 + 0x80, 0x030062C0 + 0xA0   # sound.c: SRC(g) for 8 groups; the count started
SONG_TABLE = 0x0827CD38                                          # Aria's gSongTable (vanilla address), 8 B a song


def songs_started(img, delta, rows):
    """Round 6 (lane E, m8-soma-engine-r6.md 5): {frame: [song ids]} started by sound.c on each frame of throw()'s rows,
    from its count started and the Aria header each group last got (a song started again on the group that holds it
    already is seen by the count and the last id). Several songs on one frame are all seen, unlike SND_LAST."""
    tab = SONG_TABLE + delta - 0x08000000
    ids = {int.from_bytes(img[tab + 8 * i:tab + 8 * i + 4], "little"): i for i in range(495)}
    out, prev = {}, None
    for q in rows:
        if prev is not None and q["started"] != prev["started"]:
            new = [ids.get(h) for g, h in enumerate(q["src"]) if h != prev["src"][g]]
            if q["snd"] not in new:
                new.append(q["snd"])
            out[q["f"]] = [v for v in new if v is not None]
        prev = q
    return out
SEEK_GFX = 21
# Aria, measured (red_soul.py "Ghost" / "Tiny Devil", no enemy in the room): the Ghost's spirits stood still to
# frame 14 and moved from 15; the Tiny Devil's blades stood to 15, moved from 16, headings 0x9800, 0x8000, 0x6800,
# their frames by heading 14, 12, 10.
GHOST_STILL, DEVIL_STILL = 14, 15
DEVIL_H = [0x9800, 0x8000, 0x6800]
DEVIL_FRAMES = [14, 12, 10]
MUTS = {"none": "REDS_MUT_NONE", "blind": "REDS_MUT_SEEK_BLIND", "straight": "REDS_MUT_SEEK_STRAIGHT",
        "silent": "SOMA_SND_MUT_REDS", "catfloat": "REDS_MUT_CAT_FLOAT",
        "webloose": "REDS_MUT_WEB_LOOSE", "fleaflat": "REDS_MUT_FLEA_FLAT",
        "eaglestill": "REDS_MUT_EAGLE_STILL", "attplace": "REDS_MUT_ATT_PLACE",
        "flamestill": "REDS_MUT_FLAME_STILL", "dollshort": "REDS_MUT_DOLL_SHORT", "silent4": "SOMA_SND_MUT_REDS4",
        "nmarestill": "REDS_MUT_NMARE_STILL", "ownerignored": "REDS_MUT_OWNER_IGNORED",
        "once": "REDS_MUT_ONCE_A_THROW"}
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


def oam_all(t, row=2):
    """Hardware OAM in palette row `row`: (x, y, w, h, tile, flips (-1: an affine entry), semi)."""
    oam = bytes(t.mem(0x07000000, 1024))
    sizes = (((8, 8), (16, 16), (32, 32), (64, 64)), ((16, 8), (32, 8), (32, 16), (64, 32)),
             ((8, 16), (8, 32), (16, 32), (32, 64)))
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(oam[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 >> 8) & 3 == 2 or (a2 >> 12) != row or (a0 >> 14) == 3:
            continue
        w, h = sizes[a0 >> 14][a1 >> 14]
        y, x = a0 & 0xFF, a1 & 0x1FF
        y -= 256 if y >= 160 else 0
        x -= 512 if x >= 256 else 0
        out.append((x, y, w, h, a2 & 0x3FF, -1 if (a0 >> 8) & 1 else (a1 >> 12) & 3, (a0 >> 10) & 3 == 1))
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
        oam11 = oam_all(t, 11)
        mt = bytes(t.mem(0x07000000, 1024))
        mtx = {i: [s16(int.from_bytes(mt[32 * i + o:32 * i + o + 2], "little")) for o in (6, 14, 22, 30)]
               for i in range(26, 32)}
        if f in tiles_at:                               # the tiles under each entry, and row 2's colours
            tiles_at[f] = ([(e, bytes(t.mem(0x06010000 + 32 * (e[4] + 32 * r + c), 32)))
                            for e in oam for r in range(e[3] // 8) for c in range(e[2] // 8)],
                           bytes(t.mem(0x05000240, 32)))
        rows.append({"f": f, "sl": slots(t), "tp": tp, "hit": h0 - t.read(ENEMY + 0x14, 16), "oam": oam, "oam11": oam11, "mtx": mtx,
                     "cam": (t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2), "snd": t.read(SND_LAST, 16),
                     "started": t.read(SND_STARTED, 16),
                     "src": [int.from_bytes(t.mem(SND_SRC, 32)[4 * g:4 * g + 4], "little") for g in range(8)],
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


def part_w(p, img, want):
    """The Student Witch's cat: Aria's rule frame by frame from the slot's own previous frame."""
    t = p.t
    parts, anims = sprite_frames(img, p.delta, 4)
    pr = img[CAT_PROBE + p.delta - 0x08000000:][:12]
    probe = [int.from_bytes(pr[i:i + 2], "little", signed=True) for i in range(0, 12, 2)]
    r = {"probe": probe}

    def keep():
        hx, hy = him(t)
        keep_on(t, (hx + 120) * 4, (hy - 120) * 4)     # out of the way
        t.write(ENEMY + 0x32, 8, 30)
    # a wall on its way: the floor's own clip value (under him) put in the cell 72 px before him at its height,
    hx, hy = him(t)
    floor = next(v for v in (t.read(clip_addr(t, hx // 16 + d, (hy + 8) // 16), 16) for d in (0, 1, -1, 2, -2)) if v)
    wall = ((hx - 72) // 16, (hy - 8) // 16)
    # and the floor made whole between them (room 21 has a two-cell hole where the cat lands: it fell in)
    cells = [wall] + [(c, (hy + 8) // 16) for c in range(wall[0] + 1, hx // 16 + 1)]
    kept = [t.read(clip_addr(t, *c), 16) for c in cells]
    for c in cells:
        t.write(clip_addr(t, *c), 16, floor)
    r["wall"] = (wall, floor, kept)
    hx, hy, mp0, rows = throw(p, CAT, 80, 110, keep)
    for c, v in zip(cells, kept):
        t.write(clip_addr(t, *c), 16, v)
    r["him"] = (hx, hy)
    want(mp0 - rows[1]["mp"] == 20, "W: UP+B did not throw for its cost (20): MP %d -> %d", mp0, rows[1]["mp"])
    tr = tracks(rows, K_CAT)
    want(len(tr) == 1, "W: not one cat: %r", sorted(tr))
    if len(tr) != 1:
        return r
    (k, life), = tr.items()
    s0 = life[0][1]
    # made 8 px in front, 26 up, and moved on the throw's frame: 2 px forward, 0.125 down (Aria's frame 0: -10.25,
    # -25.875 from his exact place 172.25: his whole pixel - 10, - 26 + 0.125)
    want((s0["x"], s0["y"]) == ((hx - 10) << 10, ((hy - 26) << 10) + 128), "W: not made and moved as Aria's frame 0: %r",
         ((s0["x"] - (hx << 10)) / 1024, (s0["y"] - (hy << 10)) / 1024))
    bad, landed, stood = [], None, None
    for (f, s), (f2, s2) in zip(life, life[1:]):
        st, st2 = s2["vy"] >> 24 & 7, s["vy"] >> 24 & 7
        if (s["vy"] >> 24 & 7) == 1 and (s2["vy"] >> 24 & 7) == 1:
            dx = s2["x"] - s["x"]
            if dx != -2048:
                bad.append(("not 2 px a frame", f2, dx))
        if landed is None and s2["vy"] >> 27 & 1:
            landed = f2
        if stood is None and (s2["vy"] >> 24 & 7) == 2:
            stood = f2
    r["landed"], r["stood"], r["last"] = landed, stood, life[-1][0]
    want(not bad, "W: its run is not 2 px a frame: %r", bad[:3])
    want(landed is not None and rows[landed]["snd"] == 0xD0, "W: no landing with Aria's song 0xD0: %r",
         (landed, landed is not None and rows[landed]["snd"]))
    # on the floor: its feet on the floor cell's top row (Aria's probe at its feet, +bot)
    if landed is not None:
        y_feet = [s["y"] >> 10 for f, s in life if f >= landed + 2 and (s["vy"] >> 24 & 7) == 1][:20]
        r["feet"] = sorted(set(y_feet))
        want(len(set(y_feet)) == 1 and (y_feet[0] + 1 + probe[2]) % 16 == 0, "W: it does not run on the floor: %r",
             r["feet"])
    # a wall: it stands 16 frames, shown every other frame, then goes
    want(stood is not None, "W: the wall did not stop it: %r", life[-1][0])
    if stood is not None:
        before = [s for f, s in life if f == stood - 1][0]
        at = [s for f, s in life if f == stood][0]
        want(at["x"] == before["x"], "W: on the wall's frame it is not back where it was across: %r", (at["x"],
             before["x"]))
        want(all(s["x"] == at["x"] for f, s in life if f >= stood), "W: it moves after the wall")
        want(life[-1][0] == stood + 16 + 1, "W: it does not stand 16 frames and go: stood %r, last %r", stood,
             life[-1][0])
    # its picture: entry 4's animation (0 or 1 as its chance said), looped, mirrored as it faces, from the frame before
    obad = []
    for (f, s) in life[:-1]:
        q = rows[f + 1]
        an = anims(1 if s["vy"] >> 28 & 1 else 0)
        n = sum(d for _, d in an)
        st = s["vy"] >> 24 & 7
        x, y = (s["x"] >> 10) - q["cam"][0], (s["y"] >> 10) - q["cam"][1]
        if st == 2 and (16 - (s["vy"] >> 16 & 0xFF)) & 1 or st == 3:
            exp = []
        else:
            exp = [(x + a, y + b, w, h, fl) for a, b, w, h, fl in pieces(mirrored(parts(anim_at(an, s["age"] % n)),
                                                                                 not s["right"]))]
        exp = [e for e in exp if -64 < e[0] < 240 and -64 < e[1] < 160]
        got = sorted((x, y, w, h, fl) for x, y, w, h, tl, fl, sm in q["oam"])
        if got != sorted(exp):
            obad.append((f + 1, got, sorted(exp)))
    r["oam_bad"] = obad[:2]
    want(not obad, "W: OAM is not the sprite data's frames on %d frames: %r", len(obad), obad[:1])
    r["element"] = img[RED_SOULS + p.delta - 0x08000000 + 16 * CAT + 0xC]
    for _ in range(20):
        hold_him(t)
        t.run(1)
    return r


def web_track(img, delta, soul, n):
    """Its place relative to his whole pixel after the moves of frames 0..n, thrown left (the variant's arithmetic:
    v += g capped at 8, then the move), px."""
    v = img[THROWER + delta - 0x08000000 + 24 * (6 if soul == ARACHNE else 7):][:24]
    vx, vy, g = (int.from_bytes(v[o:o + 4], "little", signed=True) / 65536 for o in (0, 4, 8))
    x, y, out = -8.0, -26.0, []
    for _ in range(n + 1):
        vy = min(vy + g, 8)
        x, y = x - vx, y + vy
        out.append((x, y))
    return out, v


def part_web(p, img, want, soul):
    """Arachne's web or Mudman's mud: its flight, its one hit, held at its place against the sprite, its end."""
    t = p.t
    name = "A" if soul == ARACHNE else "M"
    exp, v = web_track(img, p.delta, soul, 80)
    r = {}
    bad = [(f, a, exp[f]) for f, a in WEB_ARIA[soul].items() if abs(exp[f][0] - 0.25 - a[0]) > 1e-6
           or abs(exp[f][1] - a[1]) > 1e-6]
    want(not bad, "%s: the variant's arithmetic is not Aria's measured flight: %r", name, bad[:2])
    parts, anims = sprite_frames(img, p.delta, v[0xC])
    hold, hit_at = int.from_bytes(v[0x12:0x14], "little") & 0x100, 10
    pos = {}

    def keep():
        hx, hy = him(t)
        f = pos.get("f", 0)
        if f < 20:                                      # on its path where it is on frame 10
            keep_on(t, int((hx + exp[hit_at][0]) * 4), int((hy + exp[hit_at][1]) * 4))
        elif f < 30:                                    # then moved: it holds on where it hit
            keep_on(t, int((hx + exp[hit_at][0] - 20) * 4), int((hy + exp[hit_at][1] - 10) * 4))
        t.write(ENEMY + 0x32, 8, 30)
        t.write(ENEMY + 0x14, 16, 0 if f == 30 and hold else max(t.read(ENEMY + 0x14, 16), 500))
        pos["f"] = f + 1
    hx, hy, mp0, rows = throw(p, soul, 80, 60, keep)
    cost = int.from_bytes(img[RED_SOULS + p.delta - 0x08000000 + 16 * soul + 6:][:2], "little")
    want(mp0 - rows[1]["mp"] == cost, "%s: UP+B did not throw for its cost (%d): MP %d -> %d", name, cost, mp0,
         rows[1]["mp"])
    tr = tracks(rows, K_WEB)
    want(len(tr) == 1, "%s: not one object: %r", name, sorted(tr))
    if len(tr) != 1:
        return r
    (k, life), = tr.items()
    hit = next((f for f, s in life if s["vy"] >> 27 & 1), None)
    r["hit"] = hit
    fly = [(f, ((s["x"] >> 10) - hx + (s["x"] & 1023) / 1024, (s["y"] - (hy << 10)) / 1024)) for f, s in life
           if hit is None or f <= hit]
    fbad = [(f, a, exp[f]) for f, a in fly if a != exp[f]]
    r["fly_bad"] = fbad[:3]
    want(not fbad, "%s: its flight is not the arithmetic: %r", name, fbad[:2])
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    r["dealt"] = dealt
    want(hit is not None and len(dealt) == 1 and dealt[0][0] == hit, "%s: not one hit, on the frame its box met the "
         "sprite: hit %r, dealt %r", name, hit, dealt)
    if hit is None:
        return r
    at = [s for f, s in life if f == hit][0]
    off = (at["x"] - (rows[hit]["tp"][0] << 10), at["y"] - (rows[hit]["tp"][1] << 10))
    hbad = []
    for f, s in life:
        if f <= hit or (s["vy"] >> 24 & 7) == 4:
            continue
        sx, sy = rows[f]["tp"]                          # (the sprite's middle where it stood this frame)
        if (s["x"] - (sx << 10), s["y"] - (sy << 10)) != off:
            hbad.append((f, (s["x"] - (sx << 10)) / 1024, (s["y"] - (sy << 10)) / 1024, off))
    r["held_bad"] = hbad[:3]
    want(not hbad, "%s: it does not hold on where it hit as the sprite moves: %r", name, hbad[:2])
    obad = []
    for f, s in life[:-1]:                              # its pictures, from the frame before, mirrored thrown left
        q = rows[f + 1]
        st = s["vy"] >> 24 & 7
        if st == 4 or (st == 2 and (16 - (s["vy"] >> 16 & 0xFF)) & 1):
            fr = None
        elif st == 2:
            fr = 5
        elif st == 3:
            fr = anim_at(anims(2), s["vy"] & 0xFFFF)
        else:
            seq = anims(v[0xE])
            n = sum(d for _, d in seq)
            fr = anim_at(seq, s["age"] % n if v[0xF] else s["age"])
        x, y = (s["x"] >> 10) - q["cam"][0], (s["y"] >> 10) - q["cam"][1]
        exp_o = [] if fr is None else [(x + a, y + b, w, h, fl) for a, b, w, h, fl in pieces(mirrored(parts(fr),
                                                                                                   not s["right"]))]
        exp_o = sorted(e for e in exp_o if -64 < e[0] < 240 and -64 < e[1] < 160)
        got = sorted((x, y, w, h, fl) for x, y, w, h, tl, fl, sm in q["oam"])
        if got != exp_o:
            obad.append((f + 1, st, got, exp_o))
    r["oam_bad"] = obad[:2]
    want(not obad, "%s: OAM is not the sprite data's frames on %d frames: %r", name, len(obad), obad[:1])
    last = life[-1][0]
    r["last"] = last
    if not hold:
        want(last == hit + 18, "%s: the web does not stay 16 frames held and go: hit %d, last %d", name, hit, last)
    else:
        n2 = sum(d for _, d in anims(2))
        want(last <= 31 and rows[hit + 1]["snd"] == 0xD2, "%s: the mud does not splash with 0xD2 and go when the sprite "
             "has no health (frame 30): last %d, song %r", name, last, rows[hit + 1]["snd"])
        r["anim2"] = n2
    for _ in range(20):
        hold_him(t)
        t.run(1)
    return r


def walls_and_floor(t, hx, hy, left, right):
    """Walls (the floor's own clip value) left px before and right px behind him at his middle's height, and the
    floor's row whole between them; returns what to put back."""
    floor = next(v for v in (t.read(clip_addr(t, hx // 16 + d, (hy + 8) // 16), 16) for d in (0, 1, -1, 2, -2)) if v)
    cells = [((hx - left) // 16, (hy - 8) // 16), ((hx + right) // 16, (hy - 8) // 16)]
    cells += [(c, (hy + 8) // 16) for c in range((hx - left) // 16, (hx + right) // 16 + 1)]
    kept = [(c, t.read(clip_addr(t, *c), 16)) for c in cells]
    for c in cells:
        t.write(clip_addr(t, *c), 16, floor)
    return kept


def part_flea(p, img, want):
    """Fleaman's flea: Aria's rule frame by frame from its own frame before."""
    t = p.t
    parts, anims = sprite_frames(img, p.delta, 20)
    r = {}
    hx, hy = him(t)
    kept = walls_and_floor(t, hx, hy, 72, 56)

    def keep():
        hx, hy = him(t)
        keep_on(t, (hx + 120) * 4, (hy - 120) * 4)
        t.write(ENEMY + 0x32, 8, 30)
    hx, hy, mp0, rows = throw(p, FLEAMAN, 80, 190, keep)
    for c, v in kept:
        t.write(clip_addr(t, *c), 16, v)
    want(mp0 - rows[1]["mp"] == 15, "F: UP+B did not throw for its cost (15): MP %d -> %d", mp0, rows[1]["mp"])
    tr = tracks(rows, K_FLEA)
    want(len(tr) == 1, "F: not one flea: %r", sorted(tr))
    if len(tr) != 1:
        return r
    (k, life), = tr.items()
    early = {f: ((s["x"] - (hx << 10)) / 1024 - 0.25, (s["y"] - (hy << 10)) / 1024) for f, s in life if f in FLEA_ARIA}
    want(early == FLEA_ARIA, "F: its first frames are not Aria's measured: %r", early)
    bad, springs, turns = [], [], 0
    for (f, s), (f2, s2) in zip(life, life[1:]):
        w, w2 = s["vy"], s2["vy"]
        st, st2 = w >> 24 & 7, w2 >> 24 & 7
        if st != 1 or st2 != 1:
            continue
        vy, vy2 = s16(w & 0xFFFF) * 4, s16(w2 & 0xFFFF) * 4
        dx = s2["x"] - s["x"]
        moving = 1536 if w >> 27 & 1 else -1536
        if (w2 >> 27 & 1) != (w >> 27 & 1):
            turns += 1
            if dx != 0:
                bad.append(("not back at the wall", f2, dx))
        elif dx != moving:
            bad.append(("not 1.5 px a frame", f2, dx, moving))
        if vy2 < 0 and vy2 != min(vy + 128, 8192):
            springs.append((f2, vy2))
            if not (vy2 == -1024 or -5120 <= vy2 < -4096):
                bad.append(("not a hop or a leap", f2, vy2))
        elif vy2 >= 0 and vy2 not in (min(vy + 128, 8192), 0):
            bad.append(("not its gravity", f2, vy, vy2))
    r["springs"], r["turns"] = springs[:6], turns
    want(not bad, "F: %d frames not Aria's rule: %r", len(bad), bad[:3])
    want(len(springs) >= 3 and any(v == -1024 for f, v in springs) and turns >= 1, "F: it does not hop and turn: %r",
         (springs[:6], turns))
    fade = next((f for f, s in life if (s["vy"] >> 24 & 7) == 2), None)
    r["fade"], r["last"] = fade, life[-1][0]
    want(fade == 160 and life[-1][0] == 176, "F: it does not fade on frame 160 and go 16 frames on: %r", (fade,
         life[-1][0]))
    obad = []
    for f, s in life[:-1]:
        q = rows[f + 1]
        st = s["vy"] >> 24 & 7
        if st == 2 and (16 - (s["vy"] >> 16 & 0xFF)) & 1:
            exp_o = []
        else:
            vy = s16(s["vy"] & 0xFFFF) * 4
            fr = 10 if st == 2 else (0 if vy < -512 else 2 if vy > 512 else 1)
            x, y = (s["x"] >> 10) - q["cam"][0], (s["y"] >> 10) - q["cam"][1]
            exp_o = [(x + a, y + b, w, h, fl) for a, b, w, h, fl in pieces(mirrored(parts(fr), s["vy"] >> 27 & 1))]
        exp_o = sorted(e for e in exp_o if -64 < e[0] < 240 and -64 < e[1] < 160)
        got = sorted((x, y, w, h, fl) for x, y, w, h, tl, fl, sm in q["oam"])
        if got != exp_o:
            obad.append((f + 1, got, exp_o))
    r["oam_bad"] = obad[:2]
    want(not obad, "F: OAM is not the sprite data's frames on %d frames: %r", len(obad), obad[:1])
    want(rows[1]["snd"] == 0x19C, "F: Aria's 0x19C is not started the frame after the press: %r", rows[1]["snd"])
    for _ in range(20):
        hold_him(t)
        t.run(1)
    return r


def part_eagle(p, img, want):
    """Altair's eagle: its place by its age (Aria's measured), its box live once it flies, songs, pictures."""
    t = p.t
    parts, anims = sprite_frames(img, p.delta, 10)
    a1, a2 = sum(d for _, d in anims(1)), sum(d for _, d in anims(2))
    fly = a1 + a2
    r = {"fly": fly}
    want(fly == 32, "E: animations 1 and 2 are not 32 frames (Aria's eagle flew from frame 33): %d", fly)

    def keep():
        hx, hy = him(t)
        keep_on(t, (hx - 20) * 4, (hy - 26) * 4)       # on the place it is made: met only once it flies
        t.write(ENEMY + 0x32, 8, 30)
        t.write(ENEMY + 0x14, 16, max(t.read(ENEMY + 0x14, 16), 500))
    hx, hy, mp0, rows = throw(p, ALTAIR, 80, 110, keep)
    want(mp0 - rows[1]["mp"] == 22, "E: UP+B did not throw for its cost (22): MP %d -> %d", mp0, rows[1]["mp"])
    tr = tracks(rows, K_EAGLE)
    want(len(tr) == 1, "E: not one eagle: %r", sorted(tr))
    if len(tr) != 1:
        return r
    (k, life), = tr.items()
    exp = {a: -20.0 - (2.5 * (a - fly) if a > fly else 0) for a in range(200)}
    want(all(abs(exp[a] - 0.25 - v) < 1e-6 for a, v in EAGLE_ARIA.items()), "E: the rule is not Aria's measured")
    bad = [(f, (s["x"] - (hx << 10)) / 1024, exp[s["age"]]) for f, s in life
           if (s["x"] - (hx << 10)) / 1024 != exp[s["age"]] or s["y"] != (hy - 26) << 10]
    want(not bad and life[0][0] == 0, "E: its place is not the rule: %r", bad[:3])
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    r["dealt"] = dealt
    want(len(dealt) == 1 and dealt[0][0] == fly, "E: the sprite on its place is not hit once, on frame %d: %r", fly,
         dealt)
    last_f, last = life[-1]
    cam = rows[last_f]["cam"]
    gone = next((a for a in range(last["age"], 200) if (hx + int(exp[a] // 1)) - cam[0] < -24), None)
    r["last"] = (last_f, gone)
    want(gone is not None and last["age"] == gone - 1, "E: it does not go the frame it is 24 px off the screen: %r",
         r["last"])
    obad = []
    for f, s in life[:-1]:
        q = rows[f + 1]
        a = s["age"]
        fr = anim_at(anims(1), a) if a < a1 else anim_at(anims(2), a - a1) if a < fly else \
            anim_at(anims(0), (a - fly) % sum(d for _, d in anims(0)))
        x, y = (s["x"] >> 10) - q["cam"][0], (s["y"] >> 10) - q["cam"][1]
        exp_o = sorted(e for e in [(x + a_, y + b, w, h, fl) for a_, b, w, h, fl in pieces(mirrored(parts(fr), s["right"]))]
                       if -64 < e[0] < 240 and -64 < e[1] < 160)
        got = sorted((x, y, w, h, fl) for x, y, w, h, tl, fl, sm in q["oam"])
        if got != exp_o:
            obad.append((f + 1, got, exp_o))
    r["oam_bad"] = obad[:2]
    want(not obad, "E: OAM is not the sprite data's frames on %d frames: %r", len(obad), obad[:1])
    wing = fly + 7                                      # anim 0's entry 2 (after 5 + 2 frames): the first wing beat
    r["snd"] = (rows[1]["snd"], rows[wing]["snd"])
    want(rows[1]["snd"] == 0xD6 and rows[wing]["snd"] == 0xEE, "E: not Aria's 0xD6 at the throw and 0xEE at its first "
         "wing beat (frame %d): %r", wing, r["snd"])
    for _ in range(20):
        hold_him(t)
        t.run(1)
    return r


def hum_playing(t, img, delta, song=0xCE):
    """Whether the group of Aria's song is playing it (sound.c's last header for the group, the track's flag 2)."""
    a = SONG_TABLE + delta - 0x08000000 + 8 * song
    hdr, player = int.from_bytes(img[a:a + 4], "little"), img[a + 4] & 7
    g = {2: 3, 3: 4, 4: 2, 5: 2, 6: 7, 7: 6}.get(player)
    if g is None:
        return None
    track = int.from_bytes(img[TRACK_DATA - 0x08000000 + 12 * g:][:4], "little")
    return t.read(SND_SRC + 4 * g, 32) == hdr and bool(t.read(track, 8) & 2)


def part_att(p, img, want, soul):
    """The Beam Skeleton, Legion and the Demon Lord: their places (Aria's measured), pictures, hits and songs."""
    t = p.t
    name = {BEAMSKEL: "B", LEGION: "L", DEMONLORD: "D", LDOLL: "X", VALKYRIE: "V"}[soul]
    kind = {BEAMSKEL: K_BEAM, LEGION: K_LEGION, DEMONLORD: K_DEMON, LDOLL: K_DOLL, VALKYRIE: K_VALK}[soul]
    gfx = {BEAMSKEL: 19, LEGION: 29, DEMONLORD: 28, LDOLL: 9, VALKYRIE: 2}[soul]
    parts, anims = sprite_frames(img, p.delta, gfx)
    seq = anims(0)
    n = sum(d for _, d in seq)
    (ax, ay), last_aria = ATT_ARIA[soul]
    life = n if soul == BEAMSKEL else n + 10 if soul == VALKYRIE else n - 1
    r = {"anim": n}
    want(life - 1 == last_aria, "%s: its animation's frames do not end where Aria's did (%d): %d", name, last_aria, life)
    sprite_at = {BEAMSKEL: (-60, -16), LEGION: (-60, -20), DEMONLORD: (-60, -18), LDOLL: (-80, -28),
                 VALKYRIE: (-44, -30)}[soul]
    hum = {}

    def keep():
        hx, hy = him(t)
        keep_on(t, (hx + sprite_at[0]) * 4, (hy + sprite_at[1]) * 4)
        t.write(ENEMY + 0x32, 8, 30)
        t.write(ENEMY + 0x14, 16, max(t.read(ENEMY + 0x14, 16), 500))
    blk = None
    if soul == BEAMSKEL:                                # a missile block in the beam's way (as a missile, 5)
        hx, hy = him(t)
        blk = ((hx - 84) // 16, (hy - 16) // 16)
        r["block"] = (blk, t.read(clip_addr(t, *blk), 16))
        if r["block"][1] == 0:
            t.write(clip_addr(t, *blk), 16, MISSILE_BLOCK)
    hx, hy, mp0, rows = throw(p, soul, 120, 130, keep)
    if blk is not None and r["block"][1] == 0:
        after = t.read(clip_addr(t, *blk), 16)
        r["block_after"] = after
        want(after != MISSILE_BLOCK, "B: the missile block in the beam's way did not break: %r", r["block"])
    cost = int.from_bytes(img[RED_SOULS + p.delta - 0x08000000 + 16 * soul + 6:][:2], "little")
    want(mp0 - rows[1]["mp"] == cost, "%s: UP+B did not throw for its cost (%d): MP %d -> %d", name, cost, mp0,
         rows[1]["mp"])
    tr = tracks(rows, kind)
    want(len(tr) == 1, "%s: not one slot: %r", name, sorted(tr))
    if len(tr) != 1:
        return r
    (k, lf), = tr.items()
    r["last"] = lf[-1][0]
    lost = [(f, s["age"]) for f, s in lf if s["age"] != f]
    r["lost"] = lost[:3]
    want(not lost, "%s: frames lost (its age stood still): %r", name, lost[:3])
    if soul != DEMONLORD:
        want(lf[-1][0] == life - 1, "%s: not out for its animation's %d frames: last %d", name, life, lf[-1][0])
        bad = [(f, (s["x"] - (hx << 10)) / 1024 - 0.25, (s["y"] - (hy << 10)) / 1024) for f, s in lf
               if ((s["x"] - (hx << 10)) / 1024 - 0.25, (s["y"] - (hy << 10)) / 1024) != (ax, ay)]
        want(not bad, "%s: not at Aria's measured place with him: %r", name, bad[:3])
    else:
        fig = [(s["age"], (s["x"], s["y"])) for f, s in lf]
        r["flame"] = []
        bad = []
        for f, s in lf:
            if f in DEMON_FLAME_ARIA:
                v = (s["x"] - (hx << 10)) / 1024 - 0.25
                r["flame"].append((f, v))
                if abs(v - DEMON_FLAME_ARIA[f]) > 0.001 or (s["y"] - (hy << 10)) / 1024 != -18:
                    bad.append((f, v, DEMON_FLAME_ARIA[f]))
        want(not bad and len(r["flame"]) >= 6, "%s: the flame is not at Aria's measured places: %r", name,
             (bad[:3], r["flame"][:3]))
        mbad = [(f, rows[f]["mtx"][31 - k], m) for f, m in DEMON_FLAME_MTX.items() if rows[f]["mtx"][31 - k] != m]
        r["mtx_bad"] = mbad[:2]
        want(not mbad, "D: the flame's matrices are not Aria's measured: %r", mbad[:2])
        fo = [(f, [e for e in q["oam"] if e[5] == -1]) for f, q in ((f, rows[f]) for f in (30, 40))]
        want(all(len(es) == 2 for f, es in fo), "D: the flame is not drawn as two 32 x 16 halves: %r", fo)
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    r["dealt"] = dealt
    want(rehits_ok(dealt, soul, 1 if soul == VALKYRIE else 2),     # (Valkyrie's box is out less than its wait 60)
         "%s: the sprite in its box is not hit, again every %d frames (Aria's rule, round 6's "
         "batch): %r", name, ARIA_RED_WAIT.get(soul, 0) + 1, dealt)
    obad = []
    for f, s in lf[:-1]:
        q = rows[f + 1]
        a = s["age"]
        exp_o = []
        shown = a < life if soul != VALKYRIE else (a < n or (a - n) % 2 == 0) and a < life
        if shown:
            px = (s["x"] if soul != DEMONLORD else (hx - 8) << 10) >> 10
            py = (s["y"] if soul != DEMONLORD else (hy - 16) << 10) >> 10
            x, y = px - q["cam"][0], py - q["cam"][1]
            up = soul == LDOLL and bool(s["vy"] & 4)
            exp_o = [(x + a_, y + b, w, h, fl) for a_, b, w, h, fl in pieces(drawn(parts(anim_at(seq, min(a, n - 1))),
                                                                                 not s["right"], up))]
        exp_o = sorted(e for e in exp_o if -64 < e[0] < 240 and -64 < e[1] < 160)
        got = sorted((x, y, w, h, fl) for x, y, w, h, tl, fl, sm in q["oam"] if fl != -1)   # (the flame's apart)
        if got != exp_o:
            obad.append((f + 1, got[:3], exp_o[:3]))
    r["oam_bad"] = obad[:2]
    want(not obad, "%s: OAM is not the sprite data's frames on %d frames: %r", name, len(obad), obad[:1])
    if soul == LDOLL:
        past = sum(d for _, d in seq[:4])
        width = {a: min(128, 16 + 8 * max(0, a - past + 1)) for a in range(30)}
        want(all(width[a] == v for a, v in DOLL_W_ARIA.items()), "X: the width rule is not Aria's measured: %r",
             [(a, width[a], v) for a, v in DOLL_W_ARIA.items()])
        # the hit: on the first frame the growing box (x .. x - w + 1, thrown left) meets the sprite's box
        f_hit = dealt[0][0] if dealt else None
        sright = (t.read(ENEMY + 4, 16) + s16(t.read(ENEMY + 0x10, 16))) // 4     # the sprite's right edge, px
        exp_hit = next((a for a in range(30) if (hx - 16) - width[a] + 1 <= sright), None)
        r["hit"] = (f_hit, exp_hit)
        want(f_hit is not None and abs(f_hit - exp_hit) <= 1, "X: not hit when its box reaches the sprite: %r",
             r["hit"])
        want(rows[0]["snd"] == 0xE9 and rows[1]["snd"] == 0x1A9, "X: not Aria's 0xE9 and 0x1A9 at the throw: %r",
             (rows[0]["snd"], rows[1]["snd"]))
    elif soul == VALKYRIE:
        want(rows[1]["snd"] == 0x1AF, "V: not Aria's 0x1AF at the throw: %r", rows[1]["snd"])
    elif soul == DEMONLORD:
        want(rows[1]["snd"] == 0x1A4 and rows[28]["snd"] == 0x12A, "D: not Aria's 0x1A4 at the throw and 0x12A at the "
             "flame (frame 28): %r", (rows[1]["snd"], rows[28]["snd"]))
    else:
        entry = 10 if soul == BEAMSKEL else 12
        at = sum(d for _, d in seq[:entry])
        r["hum_at"] = at
        want(rows[1]["snd"] == 0x1A9 and rows[at]["snd"] == 0xCE, "%s: not Aria's 0x1A9 at the throw and the hum 0xCE "
             "at its entry %d (frame %d): %r", name, entry, at, (rows[1]["snd"], rows[at]["snd"]))
        r["hum_end"] = (hum_playing(t, img, p.delta), lf[-1][0])
        want(r["hum_end"][0] is False, "%s: its hum still plays after it: %r", name, r["hum_end"])
    for _ in range(20):
        hold_him(t)
        t.run(1)
    return r


SIREN_SONGS = 0x084F13A6          # vanilla Aria: the Siren's two songs (u16), by the chance that picks its frame


def part_songs(p, img, want):
    """Rounds 3 and 4's red souls' songs (read in each routine): the frame after the press, and the arrow's and the
    fish's leap's on their frames."""
    t = p.t
    var = lambda v, o: int.from_bytes(img[THROWER + p.delta - 0x08000000 + 24 * v + o:][:2], "little")  # noqa: E731
    want_at = {2: 0xE2, 3: var(3, 0x10), 4: 0xED, 5: 0xE3, 7: 0x19C, 8: 0xEE, 13: 0xC7, 9: var(5, 0x10),
               14: var(0, 0x10), 19: var(1, 0x10), 41: var(4, 0x10), 47: var(2, 0x10)}
    r, bad = {}, []

    def keep():
        hx, hy = him(t)
        keep_on(t, (hx + 120) * 4, (hy - 120) * 4)
        t.write(ENEMY + 0x32, 8, 30)
    for soul, song in sorted(want_at.items()):
        hx, hy, mp0, rows = throw(p, soul, 120, 3, keep)
        r[soul] = (song, rows[1]["snd"])
        if song and rows[1]["snd"] != song:
            bad.append((soul, hex(song), hex(rows[1]["snd"])))
        for _ in range(60):
            hold_him(t)
            t.run(1)
        clear_slots(t)
    hx, hy, mp0, rows = throw(p, 11, 120, 3, keep)      # the Siren: its song by its chance bit
    k = next(i for i, sl in enumerate(rows[0]["sl"]) if sl["on"] == 0x19)
    bit = rows[0]["sl"][k]["vy"] >> 16 & 1
    sv = int.from_bytes(img[SIREN_SONGS + p.delta - 0x08000000 + 2 * bit:][:2], "little")
    r[11] = (sv, rows[1]["snd"])
    if rows[1]["snd"] != sv:
        bad.append((11, hex(sv), hex(rows[1]["snd"])))
    for _ in range(80):
        hold_him(t)
        t.run(1)
    hx, hy, mp0, rows = throw(p, 6, 120, 60, keep)      # the Skull Archer's arrow: 0xC8 as it is loosed (frame 53)
    r[6] = rows[53]["snd"]
    if rows[53]["snd"] != 0xC8:
        bad.append((6, "0xc8", hex(rows[53]["snd"])))
    for _ in range(40):
        hold_him(t)
        t.run(1)
    r["bad"] = bad
    want(not bad, "S: rounds 3 and 4's souls' songs are not Aria's: %r", bad[:4])
    return r


def part_nmare(p, img, want):
    """Nightmare: Aria's measured places, its copies from its 17th frame, its hit and songs."""
    t = p.t
    parts, anims = sprite_frames(img, p.delta, 23)
    seq = anims(0)
    n = sum(d for _, d in seq)
    r = {}

    def off(a):
        return sum(min(0.25 + 0.125 * i, 8) for i in range(1, a + 2))

    want(all(abs(-8 - off(a) - 0.25 - v) < 1e-6 for a, v in NMARE_ARIA.items()), "N: the rule is not Aria's measured")

    def keep():
        hx, hy = him(t)
        keep_on(t, (hx - 50) * 4, (hy - 16) * 4)
        t.write(ENEMY + 0x32, 8, 30)
        t.write(ENEMY + 0x14, 16, max(t.read(ENEMY + 0x14, 16), 500))
    hx, hy, mp0, rows = throw(p, NIGHTMARE, 120, 70, keep)
    want(mp0 - rows[1]["mp"] == 30, "N: UP+B did not throw for its cost (30): MP %d -> %d", mp0, rows[1]["mp"])
    tr = tracks(rows, K_NMARE)
    want(len(tr) == 1, "N: not one slot: %r", sorted(tr))
    if len(tr) != 1:
        return r
    (k, lf), = tr.items()
    bad = [(f, (s["x"] - (hx << 10)) / 1024) for f, s in lf if (s["x"] - (hx << 10)) / 1024 != -8 - off(s["age"])
           or s["y"] != hy << 10 or s["age"] != f]
    want(not bad, "N: its places are not the rule (or frames lost): %r", bad[:3])
    last_f, last = lf[-1]
    cam = rows[last_f]["cam"]
    gone = next((a for a in range(last["age"], 200) if (hx + int((-8 - off(a)) // 1)) - cam[0] < -32), None)
    r["last"] = (last_f, gone)
    want(gone is not None and last["age"] == gone - 1, "N: not deleted the frame it is 32 px off the screen: %r",
         r["last"])
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    r["dealt"] = dealt
    want(rehits_ok(dealt, 31), "N: the sprite in its way is not hit, again every 21 frames (Aria's rule, measured, "
         "round 6's batch): %r", dealt)
    obad = []
    for f, s in lf[:-1]:
        q = rows[f + 1]
        a = s["age"]
        pics = [(a, s["x"] >> 10, a < 16)]
        if a >= 16:
            b = max(a - (7 if a & 1 else 3), 16)
            pics.append((a, hx + int((-8 - off(b)) // 1), True))     # (with its current frame: the tiles' room)
        exp_o = []
        for aa, px, sm in pics:
            x, y = px - q["cam"][0], hy - q["cam"][1]
            exp_o += [(x + a_, y + b_, w, h, fl, sm) for a_, b_, w, h, fl in
                      pieces(mirrored(parts(anim_at(seq, aa % n)), bool(s["right"])))]
        exp_o = sorted(e for e in exp_o if -64 < e[0] < 240 and -64 < e[1] < 160)
        got = sorted((x, y, w, h, fl, sm) for x, y, w, h, tl, fl, sm in q["oam"])
        if got != exp_o:
            obad.append((f + 1, [e for e in got if e not in exp_o], [e for e in exp_o if e not in got]))
    r["oam_bad"] = obad[:2]
    want(not obad, "N: OAM is not its frames and copies on %d frames: %r", len(obad), obad[:1])
    want(rows[0]["snd"] == 0xE1 and rows[1]["snd"] == 0x19C, "N: not Aria's 0xE1 and 0x19C at the throw: %r",
         (rows[0]["snd"], rows[1]["snd"]))
    for _ in range(20):
        hold_him(t)
        t.run(1)
    return r


OWNER_PTR, OWNER, OWNER_SIDE = 0x03006DC0, 0x0201A000, 0x0201A020   # reds.c reds_owner (14.13): the check's own (lane O3: moved
# from 0x03006DC4 and 0x03006DE0 to lane P's EWRAM, which only images with SOMA_PICKUPS use; this image has none)


def part_owner(p, img, want):
    """Another owner (reds_owner, for lane S's mirror): the check writes one into RAM around his own Ghost throw (his
    slots and masks, its side state at EWRAM 0x0201A020, no hit function, tiles 0x300, row 11, matrices from 17, a point to
    aim at): the spirits draw there, keep their state there, aim at the point, hurt nothing and break no block."""
    t = p.t
    r = {}
    hx, hy = him(t)
    tx, ty = hx - 60, hy - 40
    blob = (0x03006228).to_bytes(4, "little") + (0x03006210).to_bytes(4, "little") + OWNER_SIDE.to_bytes(4, "little") \
        + bytes(4) + (tx & 0xFFFF).to_bytes(2, "little") + (ty & 0xFFFF).to_bytes(2, "little") \
        + (0x300).to_bytes(2, "little") + bytes([17, 11, GHOST, 0, 0, 0])
    for i in range(0, 0x3C, 4):
        t.write(OWNER + i, 32, 0)
    for i, b in enumerate(blob):
        t.write(OWNER + i, 8, b)
    his_side = [t.read(SIDE_FRAC + 2 * k, 16) for k in range(6)]
    blk = {}

    def keep():
        hx2, hy2 = him(t)
        keep_on(t, (hx2 - 20) * 4, (hy2 - 30) * 4)     # on the spirits' way out
        t.write(ENEMY + 0x32, 8, 30)
        t.write(ENEMY + 0x14, 16, max(t.read(ENEMY + 0x14, 16), 500))
        t.write(OWNER_PTR, 32, OWNER)                   # set around his update, as an owner would
        sl0 = bytes(t.mem(SPEAR0, 0x18))
        if sl0[0] == K_GHOST and sl0[2] == 5 and not blk:
            c = ((s32(int.from_bytes(sl0[4:8], "little")) >> 10) // 16, (s32(int.from_bytes(sl0[8:12], "little")) >> 10) // 16)
            if t.read(clip_addr(t, *c), 16) == 0:
                t.write(clip_addr(t, *c), 16, MISSILE_BLOCK)
                blk["c"] = c
    hp0 = t.read(ENEMY + 0x14, 16)
    hx, hy, mp0, rows = throw(p, GHOST, 80, 60, keep)
    t.write(OWNER_PTR, 32, 0)
    tr = tracks(rows, K_GHOST)
    want(len(tr) == 2, "O: not two spirits: %r", sorted(tr))
    bad = []
    for k, life in tr.items():
        for (f, s), (f2, s2) in zip(life, life[1:]):
            if (s2["vy"] >> 22 & 3) == 1 and (s["vy"] >> 22 & 3) == 1:
                if not turn_ok(s["vy"] & 0xFFFF, s2["vy"] & 0xFFFF, s["x"] >> 10, s["y"] >> 10, tx, ty, 0x300):
                    bad.append((k, f2))
    r["aim_bad"] = bad[:3]
    want(not bad and any((s["vy"] >> 22 & 3) == 1 for life in tr.values() for f, s in life),
         "O: the spirits do not seek the owner's point: %r", bad[:3])
    side = bytes(t.mem(OWNER_SIDE, 32))
    r["side"] = side.hex()
    want(side[14] == 0xFF and side[16 + 14] == 0xFF, "O: their target is not the hero's mark in the owner's state: %r",
         side.hex())
    want([t.read(SIDE_FRAC + 2 * k, 16) for k in range(6)] == his_side, "O: his own side state was written")
    r["dealt"] = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    want(not r["dealt"], "O: an owner's soul hurt a sprite: %r", r["dealt"])
    if "c" in blk:
        r["block"] = (blk["c"], t.read(clip_addr(t, *blk["c"]), 16))
        want(r["block"][1] == MISSILE_BLOCK, "O: an owner's soul broke a block: %r", r["block"])
        t.write(clip_addr(t, *blk["c"]), 16, 0)
    r["oam"] = rows[30]["oam11"] if "oam11" in rows[30] else None
    want(rows[30].get("oam11") and all(0x300 <= e[4] <= 0x33C for e in rows[30]["oam11"]) and not rows[30]["oam"],
         "O: its pictures are not in tiles 0x300-0x33C, row 11: %r", (rows[30].get("oam11"), rows[30]["oam"][:2]))
    for _ in range(40):
        hold_him(t)
        t.run(1)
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
        res["W"] = part_w(p, img, want)
        res["A"] = part_web(p, img, want, ARACHNE)
        res["M"] = part_web(p, img, want, MUDMAN)
        res["F"] = part_flea(p, img, want)
        res["E"] = part_eagle(p, img, want)
        for soul in (BEAMSKEL, LEGION, DEMONLORD, LDOLL, VALKYRIE):
            res["att-%d" % soul] = part_att(p, img, want, soul)
        res["N"] = part_nmare(p, img, want)
        res["S"] = part_songs(p, img, want)
        res["O"] = part_owner(p, img, want)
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
