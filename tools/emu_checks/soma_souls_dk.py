"""Lane O2 of round 4 (docs/design/m8-soma-souls.md 10): the dive kick (Kicker Skeleton, ability soul 3) on the station,
and its rebound off an enemy. src/soma/souls.c ("The dive kick"), its hooks in soma.c, soma_gfx.c and combat.c
(sc_kick_box).

soma-souls-dk     vanilla base; the soma-life image with the Soma mode built (samus_mode, its start arrivals and links:
  the mid-air slide is the mode's), the hero units and the test unit hero-probe. Three tracer sessions, each New with
  SOMA, Skeleton Blaze (the slide), Malphas (the double jump) and Kicker Skeleton owned, Kicker switched on or off, in
  Aria's player block, his record written from it, the walk to Sector 1 room 21 (as soma-life); the room's sprite
  parked away, Fusion's invincibility timer held there. The lead's rule (2026-11-19, "Only after double jump", Aria's:
  dive_kick.py measured no kick after a plain jump): the kick comes only after a double jump.
  N  Switched off: a jump, a double jump, DOWN+A: no kick (souls.c's count 0), the air slide.
  P  Switched on: a plain jump, DOWN+A: the mid-air slide (soma.c's count of air slides + 1, his body the slide's in the
     air), no kick.
  K  Switched on: a jump, a double jump, then DOWN+A with no direction. Aria (dive_kick.py, the castle's 00-00):
     vertical speed 5.102, 5.266, 5.430, 5.594 px a frame from the press frame (+0.164 a frame: 1/1024 px 5224, 5392,
     5560, 5728), no sideways speed, animation 39; landing, the hard landing: animation 19 for 28 frames then 10 for 6.
     Here: those speeds, the unit's animation 39 while it kicks, then his knock counter 34 on the landing frame counting
     down (kind 5: the kick's landing) and animations 19 and 10 as for 28 and 6 frames; no invincibility held for it.
  B  Switched on: a jump, a double jump, the sprite put under him and 12 px in front, DOWN+LEFT+A (he faces left).
     Aria: 4 px a frame
     that way, animation 38; the frame after the kick meets the enemy it still moves down, and its speed is -3.273
     (-3.5 and that frame's gravity), then -3.047 (1/1024 px: -3352, -3120), the jump's song asked for, animation 11,
     the rise not cut with A let go; the double jump back (A after it: -3.898, then DOWN+A kicks again; the lead,
     2026-11-19: "The bounce does refresh the jump and the kick"). Here: sideways
     -4096 while it kicks, animation 38, the meeting counted, then those two speeds and the rebound counted, the kick
     over; the sprite took Aria's attack kind 2 (STR x 8 / 16) through the unit's scale; he was not hurt.
  Q  (round 5, a third session; the lead, 2026-11-19: the kick breaks "Beam blocks only" and he bounces off each as off
     an Aria candle; candle_kick.py measured the candle of 00-03: the same rebound as off an enemy.) The air cell over
     block 13's floor made each block kind in turn (a clip value of that mf behaviour from the room's own table) and he
     put on it; a jump, a double jump, a kick straight down. The three beam kinds (shot block never-reform, reform,
     no-reform): the kick meets it (struct O2 +0x16), it breaks, and the rebound's speeds are Aria's (-3352, -3120). The
     six others (missile, bomb, bomb reform, Power Bomb, speed booster, Screw Attack): he lands on it, no rebound, the
     cell unchanged. Fusion's invincibility timer is held through these kicks (the MARS base's room has other sprites).
  R  The room's own 2 x 2 shot block in the floor (blocks 10-11, rows 39-40, vanilla; the MARS base's room 21 has none):
     a kick onto its middle breaks all four cells, with the same rebound.
  (K kicks on plain floor, block 13: before round 5 it kicked onto that 2 x 2 block, which now breaks.)
soma-souls-dk-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_DK_MUTATE), each must make the check fail:
  none      SOULS_MUT_DK_NONE: no dive kick (K and B fail).
  nobounce  SOULS_MUT_DK_NO_BOUNCE: the kick goes through what it meets (B fails).
  anyair    SOULS_MUT_DK_ANY_AIR: any DOWN+A in the air kicks, no double jump asked (P fails).
  norefresh SOULS_MUT_DK_NO_REFRESH: the rebound keeps the double jump spent (B's second kick fails).
  noblocks  SOULS_MUT_DK_NO_BLOCKS: the kick breaks no block (Q's beam kinds and R fail).
  anyblock  SOULS_MUT_DK_ANY_BLOCK: he rebounds off any block his box covers (Q's other kinds fail).
"""
import json
import os
import struct

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, ENEMY, F_X, F_Y, INVINC, SAVE_ROOM, TO_ROOM21, ROOM21, SOMA_HP, ANIM
from . import frontend_common as F

ABIL_INV, ABIL_ON = 0x136, 0x13A          # player block: abilitySoulInventory (nibbles), the switched-on bits
SS = 0x03006000                            # soma.c struct SomaState
S_GROUNDED, S_KNOCK, S_VX, S_VY, S_KK = SS + 2, SS + 3, SS + 0x0C, SS + 0x10, SS + 0x3E
DK = 0x030065D8                            # souls.c struct Dk: +0 mask, +4 on, +5 bounced, +7 kicks, +8 rebounds, +9 lands,
                                           # +0xA the rebound due
BAL = 0x030064D4                           # combat.c struct Bal: +4 STR
W_FRAC = 0x03006048
SPR_SLOT = 1
SND_STARTED, SND_LOST = 0x030062C0 + 0xA0, 0x030062C0 + 0xA3
K_VY = (5224, 5392, 5560, 5728)            # Aria's kick, from the press frame (dive_kick.py)
B_VY = (-3352, -3120)                      # Aria's rebound: the frame after the meeting, and the next
DK_LAND, KK_KICK_LAND = 34, 5
AN_KICK_FAST, AN_KICK, AN_LAND, AN_RISE, AN_JUMP_MOVING, AN_DOUBLE = 38, 39, 19, 10, 11, 20
K, KIND2 = 10, 8                           # numbers.h SOMA_DMG_OUT_K; Aria's attack kind 2 multiplier (0x080E1320[2])
MUT_DEFINES = {"none": "SOULS_MUT_DK_NONE", "nobounce": "SOULS_MUT_DK_NO_BOUNCE", "anyair": "SOULS_MUT_DK_ANY_AIR",
               "norefresh": "SOULS_MUT_DK_NO_REFRESH", "noblocks": "SOULS_MUT_DK_NO_BLOCKS",
               "anyblock": "SOULS_MUT_DK_ANY_BLOCK"}
PLAIN_X = 13 * 64 + 32                     # Sector 1 room 21: block 13, plain floor (clip 16) under him
ROOM_BLOCK = (10, 39)                      # the room's own 2 x 2 shot block (mf behaviours 17-20), its top-left cell
DJ_VY = -4224 + 232                        # the double jump's -4.125 and its frame's gravity (Aria: -3.898)
S_MOVE, AIR_SLIDES = SS + 0x23, 0x03006177   # soma.c: his move (2 the slide), the mid-air slides begun (m8 17)


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def row(t, f, keys):
    return {"f": f, "keys": keys, "vy": s32(t.read(S_VY, 32)), "vx": s32(t.read(S_VX, 32)),
            "grounded": t.read(S_GROUNDED, 8), "knock": t.read(S_KNOCK, 8), "kk": t.read(S_KK, 8),
            "on": t.read(DK + 4, 8), "bounce": t.read(DK + 0x0A, 8), "kicks": t.read(DK + 7, 8),
            "rebounds": t.read(DK + 8, 8), "lands": t.read(DK + 9, 8), "anim": t.read(ANIM, 8),
            "inv": t.read(INVINC, 8), "hp": t.read(SOMA_HP, 16),
            "snd": t.read(SND_STARTED, 16) + t.read(SND_LOST, 8)}


def session(img, out, want, tag, on):
    p = Play(img, out, "tmp-dk-" + tag)
    t = p.t
    r = {"on": on}
    try:
        p.new()
        p.wait_aria()
        inv = V.ARIA_PLAYER + ABIL_INV
        t.write(inv, 8, t.read(inv, 8) | 0x10)                    # soul 1 (Skeleton Blaze): byte 0, high nibble
        t.write(inv + 1, 8, t.read(inv + 1, 8) | 0x11)            # souls 2 (Malphas) and 3 (Kicker): byte 1
        t.write(V.ARIA_PLAYER + ABIL_ON, 8, t.read(V.ARIA_PLAYER + ABIL_ON, 8) | 0x06 | (0x08 if on else 0))
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "%s: the probe could not write his record", tag)
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "%s: no lit Fusion frame", tag)
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "%s: not in room 21 (room %d)", tag, t.read(F.F_ROOM, 8))
        t.write(ENEMY + 0x14, 16, 2000)

        def park(n):
            for _ in range(n):
                t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
                t.write(ENEMY + 2, 16, t.read(F_Y, 16))
                t.write(INVINC, 8, 40)
                t.run(1)
        park(30)
        t.write(INVINC, 8, 0)

        def jump(double=True):
            for f in range(14 if double else 12):
                t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
                t.keys("A" if f < 6 or (double and 9 <= f < 11) else "none")
                t.run(1)
        if on:
            # P: a plain jump, DOWN+A: the air slide, no kick
            jump(False)
            n0 = t.read(AIR_SLIDES, 8)
            pl = []
            for f in range(10):
                t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
                t.keys("DOWN+A" if f == 0 else "DOWN")
                t.run(1)
                pl.append((t.read(S_MOVE, 8), t.read(S_GROUNDED, 8), t.read(DK + 7, 8)))
            t.keys("none")
            r["p"] = {"slides": t.read(AIR_SLIDES, 8) - n0, "rows": pl}
            want(r["p"]["slides"] == 1 and sum(1 for m, g, _ in pl if m == 2 and not g) >= 3,
                 "P: DOWN+A after a plain jump did not slide (slides %d, rows %r)", r["p"]["slides"], pl[:5])
            want(pl[-1][2] == 0, "P: a kick after a plain jump (kicks %d)", pl[-1][2])
            park(60)
            t.write(INVINC, 8, 0)
        # K (or N): a jump, a double jump, a kick to the floor (round 5: on plain floor, block 13 of row 39; the room's
        # 2 x 2 shot block at blocks 10-11 is session Q's, since the kick breaks beam blocks)
        put(t, PLAIN_X, t.read(F_Y, 16))
        park(10)
        t.write(INVINC, 8, 0)
        jump()
        k = []
        for f in range(60):
            t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
            t.keys("DOWN+A" if f == 0 else "none")
            t.run(1)
            k.append(row(t, f, "DOWN+A" if f == 0 else "none"))
        t.keys("none")
        r["k"] = k
        if not on:
            want(k[-1]["kicks"] == 0 and k[0]["vy"] != K_VY[0], "N: a kick switched off (kicks %d, speed %d)",
                 k[-1]["kicks"], k[0]["vy"])
            return r
        got = tuple(x["vy"] for x in k[:4])
        want(got == K_VY, "K: its vertical speeds %r, not Aria's %r", got, K_VY)
        want(k[0]["kicks"] == 1 and all(x["vx"] == 0 for x in k[:4]), "K: no kick, or sideways speed %r",
             [x["vx"] for x in k[:4]])
        land = next((x["f"] for x in k if x["lands"]), None)
        r["k_land"] = land
        want(land is not None, "K: it never landed")
        if land is not None:
            want(all(x["anim"] == AN_KICK and x["on"] for x in k[1:land]), "K: animation %r while it kicked (39)",
                 sorted({x["anim"] for x in k[1:land]}))
            want(k[land]["knock"] == DK_LAND and k[land]["kk"] == KK_KICK_LAND, "K: landing knock %d kind %d (34, 5)",
                 k[land]["knock"], k[land]["kk"])
            want([x["knock"] for x in k[land:land + 34]] == list(range(34, 0, -1)), "K: the landing's count %r",
                 [x["knock"] for x in k[land:land + 34]])
            an = [x["anim"] for x in k[land + 1:land + 35]]
            want(an == [AN_LAND] * 27 + [AN_RISE] * 6 + an[33:], "K: the landing's animations %r (19 x 27, 10 x 6 "
                 "after the landing frame)", an)
        park(40)
        t.write(INVINC, 8, 0)
        # B: a kick onto the sprite
        jump()
        top, bot = struct.unpack("<hh", bytes(t.mem(ENEMY + 0x0A, 4)))
        left, right = struct.unpack("<hh", bytes(t.mem(ENEMY + 0x0E, 4)))
        hx, hy = t.read(F_X, 16), t.read(F_Y, 16)
        ex = (hx - 12 * 4 - (left + right) // 2) & 0xFFFF
        ey = (hy + 12 * 4 - top) & 0xFFFF
        hp0, health0 = t.read(SOMA_HP, 16), t.read(ENEMY + 0x14, 16)
        frac0, str_ = t.read(W_FRAC + SPR_SLOT, 8), t.read(BAL + 4, 16)
        b = []
        for f in range(24):
            t.write(ENEMY + 4, 16, ex)
            t.write(ENEMY + 2, 16, ey)
            keys = "DOWN+LEFT+A" if f == 0 else "A" if f == 5 else "LEFT"
            t.keys(keys)
            t.run(1)
            b.append(row(t, f, keys))
        t.keys("none")
        r["b"] = b
        r["b_health"] = health0 - t.read(ENEMY + 0x14, 16)
        r["b_hurt"] = hp0 - t.read(SOMA_HP, 16)
        meet = next((x["f"] for x in b if x["bounce"]), None)
        r["b_meet"] = meet
        want(b[0]["kicks"] == 2 and b[0]["vx"] == -4096 and b[0]["vy"] == K_VY[0],
             "B: the kick to the left did not begin (kicks %d, speed %d, %d)", b[0]["kicks"], b[0]["vx"], b[0]["vy"])
        want(meet is not None, "B: the kick never met the sprite")
        if meet is not None:
            want(all(x["vx"] == -4096 and x["anim"] == AN_KICK_FAST for x in b[1:meet + 1]),
                 "B: sideways %r, animation %r while it kicked (-4096, 38)", [x["vx"] for x in b[:meet + 1]],
                 [x["anim"] for x in b[:meet + 1]])
            got = (b[meet + 1]["vy"], b[meet + 2]["vy"]) if meet + 2 < len(b) else None
            want(got == B_VY, "B: speeds %r after the meeting, not Aria's rebound %r", got, B_VY)
            want(b[meet + 1]["rebounds"] == 1 and not b[meet + 1]["on"], "B: no rebound counted, or still kicking")
            want(b[meet + 1]["snd"] > b[meet]["snd"], "B: no sound asked for at the rebound")
            want(all(x["anim"] == AN_JUMP_MOVING for x in b[meet + 1:5]), "B: animation %r after the rebound "
                 "(Aria's 11)", [x["anim"] for x in b[meet + 1:5]])
            want(all(x["anim"] == AN_DOUBLE for x in b[6:10]), "B: animation %r after the rebound's double jump "
                 "(Aria's 20)", [x["anim"] for x in b[6:10]])
        # the rebound gives the double jump back (Aria, measured): A on frame 5 is a double jump, and DOWN+A after it kicks
        if meet is not None and meet < 4:
            want(b[5]["vy"] == DJ_VY, "B: A after the rebound: speed %d, not the double jump's %d", b[5]["vy"], DJ_VY)
            park(1)
            r2 = []
            for f in range(6):
                t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
                t.keys("DOWN+LEFT+A" if f == 0 else "LEFT")
                t.run(1)
                r2.append(row(t, f, ""))
            t.keys("none")
            r["b_again"] = r2
            want(r2[0]["kicks"] == 3 and r2[0]["vy"] == K_VY[0], "B: DOWN+A after the rebound's double jump did not "
                 "kick again (kicks %d, speed %d)", r2[0]["kicks"], r2[0]["vy"])
        worth = str_ * KIND2 // 16
        r["b_want_health"] = (worth + frac0) // K
        want(r["b_health"] == r["b_want_health"], "B: the sprite lost %d, not kind 2's (%d + %d) / %d = %d",
             r["b_health"], worth, frac0, K, r["b_want_health"])
        want(r["b_hurt"] == 0, "B: the kick's rebound cost him %d HP", r["b_hurt"])
        t.shot(os.path.join(out, "B-%s.png" % tag))
    finally:
        t.close()
    return r


CLIP_DECOMP, CLIP_W = 0x0300009C, 0x030000A0      # mf gBackgroundsData.pClipDecomp, .clipdataWidth
CLIP_BEH = 0x03004DDC + 8                           # mf gTilemapAndClipPointers.pClipBehaviors
DK_BLOCKS = 0x030065D6                              # souls.c struct O2 +0x16: beam blocks the kick met
# mf ClipBehavior: the beam blocks the kick breaks (the lead: "Beam blocks only"), and the others it must not
BEAM_KINDS = {16: "shot never-reform", 21: "shot reform", 27: "shot no-reform"}
OTHER_KINDS = {22: "missile never-reform", 23: "bomb never-reform", 24: "bomb reform", 25: "power bomb",
               32: "speed booster", 34: "screw attack"}


def put(t, x, y):
    t.write(F_X, 16, x)
    t.write(F_Y, 16, y)
    t.write(SS + 4, 32, x << 8)
    t.write(SS + 8, 32, y << 8)
    t.write(S_VY, 32, 0)


def blocks_session(img, out, want, base=None, tag="blocks"):
    """Q: the floor cell under him made each block kind in turn (a clip value of that behaviour from the room's own
    table), a jump, a double jump and a kick straight down onto it. A beam block: it breaks (its cell changes), the kick
    met it (struct O2 +0x16), and the rebound follows as off Aria's candle (candle_kick.py: the same rebound as off an
    enemy, -3352 then -3120 in 1/1024 px from the frame after the meeting). Any other kind: he lands on it, no rebound,
    the cell unchanged."""
    p = Play(img, out, "tmp-dk-" + tag)
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        inv = V.ARIA_PLAYER + ABIL_INV
        t.write(inv, 8, t.read(inv, 8) | 0x10)
        t.write(inv + 1, 8, t.read(inv + 1, 8) | 0x11)
        t.write(V.ARIA_PLAYER + ABIL_ON, 8, t.read(V.ARIA_PLAYER + ABIL_ON, 8) | 0x0E)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "Q: the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "Q: no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "Q: not in room 21 (room %d)", t.read(F.F_ROOM, 8))

        def park(n):
            for _ in range(n):
                t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
                t.write(ENEMY + 2, 16, t.read(F_Y, 16))
                t.write(INVINC, 8, 40)
                t.run(1)
        park(30)
        beh_ptr = t.read(CLIP_BEH, 32)
        table = struct.unpack("<1024H", bytes(t.mem(beh_ptr, 2048)))
        clip_of = {}
        for c, b in enumerate(table):
            if c and b not in clip_of:
                clip_of[b] = c
        r["clip_of"] = {k: clip_of.get(k) for k in list(BEAM_KINDS) + list(OTHER_KINDS)}
        hx, hy = t.read(F_X, 16), t.read(F_Y, 16)
        hx = PLAIN_X
        put(t, hx, hy)
        park(10)
        # the air cell over the floor at his feet becomes the block, and he stands on it: a block that breaks drops him
        # one block onto the room's floor (on the MARS demo base row 39 is room 21's last row: a hole there leaves it)
        bx, by = hx // 64, (hy + 1) // 64 - 1
        w = t.read(CLIP_W, 16)
        addr = t.read(CLIP_DECOMP, 32) + 2 * (by * w + bx)
        orig = t.read(addr, 16)
        floor = t.read(addr + 2 * w, 16)
        r["cell"] = {"bx": bx, "by": by, "orig": orig, "floor": floor}
        want(orig == 0 and floor and table[floor] == 0, "Q: the cell over block %d's floor is not air over a plain floor "
             "(0x%X over 0x%X)", bx, orig, floor)
        hy = by * 64 - 1
        r["kinds"] = {}
        for beh, name in list(BEAM_KINDS.items()) + list(OTHER_KINDS.items()):
            c = clip_of.get(beh)
            if c is None:
                want(beh in OTHER_KINDS, "Q: no clip value of behaviour %d (%s) in the room's table", beh, name)
                continue
            # back to where he started, standing on the cell made this kind
            t.write(addr, 16, c)
            put(t, hx, hy)
            park(20)
            t.write(INVINC, 8, 0)
            n0 = (t.read(DK + 8, 8), t.read(DK + 9, 8), t.read(DK_BLOCKS, 8))
            for f in range(14):
                t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
                t.write(INVINC, 8, 40)          # no sprite's touch (MARS's room 21 has more than the one parked)
                t.keys("A" if f < 6 or 9 <= f < 11 else "none")
                t.run(1)
            q = []
            for f in range(50):
                t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
                t.write(INVINC, 8, 40)
                t.keys("DOWN+A" if f == 0 else "none")
                t.run(1)
                x = row(t, f, "")
                x.update(cell=t.read(addr, 16), blocks=t.read(DK_BLOCKS, 8), y=t.read(F_Y, 16), x=t.read(F_X, 16))
                q.append(x)
                if x["grounded"] and f > 2 and not x["on"]:
                    break
            t.keys("none")
            met = next((x["f"] for x in q if x["blocks"] != n0[2]), None)
            res = {"clip": c, "met": met, "rebounds": q[-1]["rebounds"] - n0[0], "lands": q[-1]["lands"] - n0[1],
                   "cell_after": q[-1]["cell"], "vy": [x["vy"] for x in q[:16]], "kicks": q[0]["kicks"],
                   "ys": [(x["x"], x["y"], x["grounded"], x["cell"], x["blocks"]) for x in q]}
            r["kinds"][name] = res
            want(q[0]["on"] and q[0]["vy"] == K_VY[0], "Q %s: the kick did not begin (speed %d)", name, q[0]["vy"])
            if beh in BEAM_KINDS:
                want(met is not None, "Q %s: the kick never met the block", name)
                want(q[-1]["cell"] != c, "Q %s: the block did not break (cell 0x%X)", name, q[-1]["cell"])
                if met is not None and met + 2 < len(q):
                    got = (q[met + 1]["vy"], q[met + 2]["vy"])
                    want(got == B_VY, "Q %s: speeds %r after the meeting, not Aria's candle rebound %r", name, got,
                         B_VY)
                    want(q[met + 1]["rebounds"] == n0[0] + 1, "Q %s: no rebound counted", name)
            else:
                want(met is None and res["rebounds"] == 0, "Q %s: the kick met it (frame %r) or rebounded (%d)", name,
                     met, res["rebounds"])
                want(res["lands"] == 1 and q[-1]["cell"] == c, "Q %s: no landing on it (%d), or the cell changed "
                     "(0x%X)", name, res["lands"], q[-1]["cell"])
            t.write(addr, 16, orig)
            park(40)
        put(t, hx, hy)
        park(20)
        # R: the room's own 2 x 2 shot block in the floor (not poked): he is put over its middle, kicks straight down;
        # all four cells break and he rebounds
        cells = [t.read(CLIP_DECOMP, 32) + 2 * ((ROOM_BLOCK[1] + j) * w + ROOM_BLOCK[0] + i) for j in (0, 1)
                 for i in (0, 1)]
        before = [t.read(a, 16) for a in cells]
        r["room_block_here"] = all(table[c] in (17, 18, 19, 20) for c in before)
        if not r["room_block_here"]:
            # the MARS demo base's room 21 has no such block (measured: the four cells are air there)
            want(base, "R: the room's 2 x 2 is not a shot block on the vanilla base (%r)", [(c, table[c]) for c in before])
            t.shot(os.path.join(out, "Q-%s.png" % tag))
            return r
        put(t, ROOM_BLOCK[0] * 64 + 64, (ROOM_BLOCK[1] * 64) - 1)
        park(20)
        t.write(INVINC, 8, 0)
        n0 = (t.read(DK + 8, 8), t.read(DK_BLOCKS, 8))
        for f in range(14):
            t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
            t.write(INVINC, 8, 40)              # no sprite's touch (MARS's room 21 has more than the one parked)
            t.keys("A" if f < 6 or 9 <= f < 11 else "none")
            t.run(1)
        q = []
        for f in range(24):
            t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
            t.write(INVINC, 8, 40)
            t.keys("DOWN+A" if f == 0 else "none")
            t.run(1)
            q.append(row(t, f, ""))
            q[-1]["blocks"] = t.read(DK_BLOCKS, 8)
        t.keys("none")
        t.run(30)
        after = [t.read(a, 16) for a in cells]
        met = next((x["f"] for x in q if x["blocks"] != n0[1]), None)
        r["room_block"] = {"before": before, "after": after, "met": met, "vy": [x["vy"] for x in q[:16]]}
        want(met is not None and all(a != b for a, b in zip(before, after)), "R: the room's block: met %r, cells %r "
             "after %r", met, before, after)
        if met is not None and met + 2 < len(q):
            got = (q[met + 1]["vy"], q[met + 2]["vy"])
            want(got == B_VY and q[met + 1]["rebounds"] == n0[0] + 1, "R: speeds %r after the meeting, not Aria's "
                 "candle rebound %r", got, B_VY)
        t.shot(os.path.join(out, "Q-%s.png" % tag))
    finally:
        t.close()
    return r


def soma_souls_dk(check="soma-souls-dk", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_DK_MUTATE", "")
    name = "soma-souls-dk" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts(base))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, links=sm["links"]))
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUT_DEFINES[mut]: 1} if mut else None, **opts)
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["off"] = session(img, out, want, "off", False)
    res["on"] = session(img, out, want, "on", True)
    res["blocks"] = blocks_session(img, out, want, base)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-souls-dk": soma_souls_dk,
          "soma-souls-dk-mars-demo": lambda: soma_souls_dk("soma-souls-dk-mars-demo", "mars-demo")}
