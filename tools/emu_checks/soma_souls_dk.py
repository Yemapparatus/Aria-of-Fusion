"""Lane O2 of round 4 (docs/design/m8-soma-souls.md 10): the dive kick (Kicker Skeleton, ability soul 3) on the station,
and its rebound off an enemy. src/soma/souls.c ("The dive kick"), its hooks in soma.c, soma_gfx.c and combat.c
(sc_kick_box).

soma-souls-dk     vanilla base; the soma-life image with the Soma mode built (samus_mode, its start arrivals and links:
  the mid-air slide is the mode's), the hero units and the test unit hero-probe. Three tracer sessions, each New with
  SOMA, Skeleton Blaze (the slide), Malphas (the double jump) and Kicker Skeleton owned, Kicker switched on or off, in
  Aria's player block, his record written from it, the walk to Sector 1 room 21 (as soma-life); the room's sprite
  parked away, Fusion's invincibility timer held there. The lead's rule (2026-11-19, "Only after double jump", Aria's:
  dive_kick.py measured no kick after a plain jump): the kick comes only after a double jump.
  N  Switched off: a jump, a double jump, DOWN+A: no kick (souls.c's count 0); round 6's batch: no air slide either (no
     opening ahead, the context slide below).
  P  Switched on: a plain jump, DOWN+A with no opening ahead: no kick (the lead, 2026-11-21: "no dive kick on a single
     jump"), no slide (the context slide, C), but the double jump (Malphas owned): its speed on the press frame, as
     Aria's (dive_land.py: DOWN+A on a single jump with Malphas and Kicker is the double jump, -3.898, animation 20).
  K  Switched on: a jump, a double jump, then DOWN+A with no direction (round 6's batch: the high jump of part L, so that
     the landing is Aria's hard one). Aria (dive_kick.py, the castle's 00-00):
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
  L  (round 6's batch, lane E; the lead, 2026-11-21: "there should be no hard fall when dive-kicking from low-height, and
     using giant bat should instantly cancel any end-lag from a hard fall"; docs/design/m8-soma-engine-r6.md 9; a fourth
     session.) Aria, measured (tools/spikes/soma-mode/dive_land.py, 00-00): a kick begun 46.1 px or more above the floor
     (9 kick frames or more) lands hard, one begun 43.3 px or less (8 or fewer) as any landing: each kick here lands hard
     exactly when its frames to the landing are 9 or more, and by height as Aria's away from the boundary. Kicks after a jump (A
     12 frames) and a double jump (A 10 frames from frame 16), pressed 0 to 34 frames after it: each kick's height above the floor at its press; those at 48 px or
     more must land hard (the knock 34, kind 5), those at 41 px or less as any landing (no knock); the speed met is
     recorded (soma.c struct E6 +0). Then the Giant Bat (blue soul 2 in combat.c's Guard, MP 80): a hard landing, R on
     the frame after it: the bat begins (soma.c struct Bat +0 from the next frame), the landing's count ended (Aria:
     state 4 to 8 on the press frame), struct E6 +4 counts it.
  C  (round 6's batch, the context slide; m8-soma-engine-r6.md 10.) A probe jump finds the row his feet are in at its top;
     a one-tile opening (a solid cell over and under an air cell in that row) laid in the room's clipdata two blocks
     ahead of his front (facing left: room 21's open side): the same jump with DOWN+A at its top is the air slide (soma.c's count of air slides + 1, his body
     the slide's), no kick; the opening five blocks ahead (beyond the slide's 53.6 px): no slide and, a single jump, no
     kick: the double jump; the cells put back.
  BR (round 6's second small batch; the lead, 2026-11-21: "Only a double jump after a rebound, no dive kick on a single
     jump"; **Reading:** the kick again straight after a rebound): a kick onto the sprite as B, and on the frame after the
     rebound DOWN+LEFT+A: a kick at once (souls.c's count + 1, Aria's kick speed), no double jump between.
soma-souls-dk-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_DK_MUTATE), each must make the check fail:
  none      SOULS_MUT_DK_NONE: no dive kick (K and B fail).
  nobounce  SOULS_MUT_DK_NO_BOUNCE: the kick goes through what it meets (B fails).
  anyair    SOULS_MUT_DK_ANY_AIR: any DOWN+A in the air kicks, a single jump's too, as in the playtest batch (P, C fail).
  double    SOULS_MUT_DK_DOUBLE_ONLY: Aria's rebound (its flags & ~5): no kick straight after it (BR fails).
  hard      SOULS_MUT_DK_HARD_ALWAYS: every kick lands hard, as before round 6's batch (L fails).
  batnone   SOMA_MUT_DK_BAT_NONE: the hard landing ends the bat, as before (L's bat fails).
  slideany  SOMA_MUT_AIR_SLIDE_ANY: DOWN+A in mid-air slides anywhere, as before (P, N and C fail).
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
MUT_DEFINES = {"none": "SOULS_MUT_DK_NONE", "nobounce": "SOULS_MUT_DK_NO_BOUNCE", "double": "SOULS_MUT_DK_DOUBLE_ONLY",
               "anyair": "SOULS_MUT_DK_ANY_AIR",
               "hard": "SOULS_MUT_DK_HARD_ALWAYS", "batnone": "SOMA_MUT_DK_BAT_NONE", "slideany": "SOMA_MUT_AIR_SLIDE_ANY",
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

        def jump_high():
            for f in HIGH_JUMP[1]:
                t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
                t.keys(f)
                t.run(1)
        if on:
            # P: a plain jump, DOWN+A with no opening ahead: no kick, no slide, the double jump (Aria's)
            jump(False)
            n0, k0 = t.read(AIR_SLIDES, 8), t.read(DK + 7, 8)
            pl = []
            for f in range(10):
                t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
                t.keys("DOWN+A" if f == 0 else "DOWN")
                t.run(1)
                pl.append((t.read(S_MOVE, 8), t.read(S_GROUNDED, 8), t.read(DK + 7, 8), s32(t.read(S_VY, 32))))
            t.keys("none")
            r["p"] = {"slides": t.read(AIR_SLIDES, 8) - n0, "kicks": pl[-1][2] - k0, "rows": pl}
            want(r["p"]["slides"] == 0 and not any(m == 2 for m, g, _, _ in pl),
                 "P: DOWN+A after a plain jump slid with no opening ahead (slides %d, rows %r)", r["p"]["slides"],
                 pl[:5])
            want(r["p"]["kicks"] == 0 and pl[0][3] == DJ_VY, "P: DOWN+A on a single jump was a kick, or not the double "
                 "jump (kicks %d, speed %d; the double jump's %d)", r["p"]["kicks"], pl[0][3], DJ_VY)
            park(60)
            t.write(INVINC, 8, 0)
            park(60)
            park(60)
            t.write(INVINC, 8, 0)
        # K (or N): a jump, a double jump, a kick to the floor (round 5: on plain floor, block 13 of row 39; the room's
        # 2 x 2 shot block at blocks 10-11 is session Q's, since the kick breaks beam blocks)
        put(t, PLAIN_X, t.read(F_Y, 16))
        park(10)
        t.write(INVINC, 8, 0)
        jump_high()                     # (round 6's batch: high enough for Aria's hard landing, part L)
        k = []
        for f in range(80):
            t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
            t.keys("DOWN+A" if f == 0 else "none")
            t.run(1)
            k.append(row(t, f, "DOWN+A" if f == 0 else "none"))
        t.keys("none")
        r["k"] = k
        if not on:
            want(k[-1]["kicks"] == 0 and k[0]["vy"] != K_VY[0], "N: a kick switched off (kicks %d, speed %d)",
                 k[-1]["kicks"], k[0]["vy"])
            r["n_slides"] = t.read(AIR_SLIDES, 8)
            want(r["n_slides"] == 0, "N: DOWN+A slid in mid-air with no opening ahead (slides %d)", r["n_slides"])
            return r
        got = tuple(x["vy"] for x in k[:4])
        want(got == K_VY, "K: its vertical speeds %r, not Aria's %r", got, K_VY)
        want(k[0]["kicks"] == 1 and all(x["vx"] == 0 for x in k[:4]), "K: no kick, or sideways speed %r",
             [x["vx"] for x in k[:4]])
        land = next((x["f"] for x in k if x["lands"] > k[0]["lands"]), None)   # (round 6's batch: P kicks too)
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
        # BR (round 6's second small batch): the kick again straight after a rebound
        park(60)
        t.write(INVINC, 8, 0)
        jump()
        hx, hy = t.read(F_X, 16), t.read(F_Y, 16)
        ex2 = (hx - 12 * 4 - (left + right) // 2) & 0xFFFF
        ey2 = (hy + 12 * 4 - top) & 0xFFFF
        br, reb, k_at = [], None, None
        for f in range(16):
            t.write(ENEMY + 4, 16, ex2 if reb is None else (t.read(F_X, 16) + 120 * 4) & 0xFFFF)
            t.write(ENEMY + 2, 16, ey2)
            keys = "DOWN+LEFT+A" if f == 0 or (reb is not None and f == reb + 1) else "LEFT"
            t.keys(keys)
            t.run(1)
            q = row(t, f, keys)
            br.append(q)
            if reb is None and f > 0 and q["rebounds"] > br[0]["rebounds"]:
                reb = f
            if reb is not None and f == reb + 1:
                k_at = q
        t.keys("none")
        r["br"] = {"rebound": reb, "after": (k_at or {}).get("kicks"), "before": br[0]["kicks"],
                   "vy": (k_at or {}).get("vy"), "dj": t.read(SS + 0x25, 8)}
        want(reb is not None and k_at is not None and k_at["kicks"] == br[0]["kicks"] + 1 and k_at["vy"] == K_VY[0],
             "BR: DOWN+A on the frame after a rebound did not kick at once: %r", r["br"])
        park(60)
        worth = str_ * KIND2 // 16
        r["b_want_health"] = (worth + frac0) // K
        want(r["b_health"] == r["b_want_health"], "B: the sprite lost %d, not kind 2's (%d + %d) / %d = %d",
             r["b_health"], worth, frac0, K, r["b_want_health"])
        want(r["b_hurt"] == 0, "B: the kick's rebound cost him %d HP", r["b_hurt"])
        t.shot(os.path.join(out, "B-%s.png" % tag))
    finally:
        t.close()
    return r


E6 = 0x03006E80                                     # soma.c struct E6 (round 6's batch): +0 landVy, +4 batCuts
GUARD, BAT = 0x030061C4, 0x03006380                  # combat.c struct Guard (+0 on, +1 blue); soma.c struct Bat +0
ARIA_HARD_FROM, ARIA_SOFT_TO = 46.1, 43.32           # dive_land.py, 00-00: the kick's height (px) landing hard / not
L_DELAYS = (0, 14, 18, 20, 22, 26, 30)
# a jump with A held 12 frames and a double jump held 9 from frame 16 (near dive_land.py's JUMP=12 DJ=16 DJH=10), A let
# go on frame 25, then DOWN+A: the kick from frame 26 on
HIGH_JUMP = (26, ["A" if f < 12 or 16 <= f < 25 else "none" for f in range(26)])


def land_session(img, out, want, tag="land", base=None):
    """L and C (round 6's batch)."""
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
        want(p.put_record(block, 300, 80) is not None, "L: the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "L: no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "L: not in room 21 (room %d)", t.read(F.F_ROOM, 8))
        t.write(ENEMY + 0x14, 16, 2000)

        def park(n):
            for _ in range(n):
                t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
                t.write(ENEMY + 2, 16, t.read(F_Y, 16))
                t.write(INVINC, 8, 40)
                t.run(1)
        park(30)
        hy0 = t.read(F_Y, 16)

        def kick(delay, after_land=None):
            """At block 13's floor; a jump, a double jump, `delay` frames, DOWN+A; then to the landing and 40 frames."""
            put(t, PLAIN_X, hy0)
            park(20)
            t.write(INVINC, 8, 0)
            y0 = s32(t.read(SS + 8, 32))
            for f in range(HIGH_JUMP[0] + delay):
                t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
                t.keys(HIGH_JUMP[1][f] if f < HIGH_JUMP[0] else "none")
                t.run(1)
            rows, land = [], None
            for f in range(90):
                t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
                t.write(INVINC, 8, 40)          # no sprite's touch (the MARS base's room 21 has more than the one parked)
                k = "DOWN+A" if f == 0 else "none"
                if after_land is not None and land is not None and f == land + 1 + after_land:
                    k = "R"
                t.keys(k)
                t.run(1)
                q = row(t, f, k)
                q.update(y=s32(t.read(SS + 8, 32)), bat=t.read(BAT, 8), landvy=s32(t.read(E6, 32)),
                         cuts=t.read(E6 + 4, 8))
                rows.append(q)
                if land is None and f > 0 and q["grounded"]:
                    land = f
            t.keys("none")
            h = round((y0 - rows[0]["y"]) / 1024.0, 2)
            return {"h": h, "land": land, "rows": rows, "kicked": rows[0]["on"] == 1,
                    "rebounded": rows[-1]["rebounds"] != rows[0]["rebounds"]}

        # L: the heights
        r["l"] = []
        for d in L_DELAYS:
            k = kick(d)
            land = k["land"]
            hard = land is not None and k["rows"][land]["knock"] == DK_LAND and k["rows"][land]["kk"] == KK_KICK_LAND
            e = {"delay": d, "h": k["h"], "land": land, "kicked": k["kicked"], "hard": hard,
                 "frames": land, "landvy": k["rows"][land]["landvy"] if land is not None else None}
            r["l"].append(e)
            if land is None:
                e["trace"] = [(q["f"], q["y"] >> 10, q["grounded"], q["on"], q["knock"], q["vy"]) for q in k["rows"][::6]]
            if k["rebounded"] or (base and (not k["kicked"] or land is None or land > 20)):
                # (the MARS base's room 21 has more sprites than the one parked: a kick that met one, or a jump that
                # stood on one, is no trial of the landing; the boundary trials are asked for below)
                e["skipped"] = "a sprite of the room's: rebounded, or no kick from the floor (MARS base)"
                park(60)
                continue
            want(k["kicked"] and land is not None, "L: delay %d: no kick or no landing: %r", d, e)
            want(land is None or hard == (land >= 9), "L: a kick of %r frames to the landing (Aria: hard from 9 frames, "
                 "none at 8 or fewer) landed %s: %r", land, "hard" if hard else "soft", e)
            if e["h"] >= 48:
                want(hard, "L: a kick from %.1f px (Aria: hard from %.1f) did not land hard: %r", e["h"], ARIA_HARD_FROM, e)
            elif e["h"] <= 41:
                want(not hard and (land is None or k["rows"][land]["knock"] == 0),
                     "L: a kick from %.1f px (Aria: none at %.1f or less) landed hard: %r", e["h"], ARIA_SOFT_TO, e)
            park(40)
        fr_ = {e["frames"] for e in r["l"] if not e.get("skipped") and e["frames"] is not None}
        want(8 in fr_ and 9 in fr_ and max(fr_) >= 10 and min(fr_) <= 5,
             "L: the kicks did not cover Aria's boundary (8 and 9 frames) and both sides: %r", sorted(fr_))
        # J: the Giant Bat cuts a hard landing short
        t.write(GUARD + 1, 8, 2)
        t.write(SS + 0x32, 16, 80)
        c0 = t.read(E6 + 4, 8)
        k = kick(0, after_land=0)
        land = k["land"]
        j = {"land": land}
        if land is not None:
            rows = k["rows"]
            j.update(knock=[q["knock"] for q in rows[land:land + 6]], bat=[q["bat"] for q in rows[land:land + 6]],
                     anim=[q["anim"] for q in rows[land:land + 6]], cuts=rows[-1]["cuts"] - c0,
                     hard=rows[land]["knock"] == DK_LAND)
            want(j["hard"], "J: the kick did not land hard: %r", j)
            # Aria (dive_land.py BAT=1, R on the frame after the landing frame): state 8 on the R frame, animation 19
            # there and the bat's change (29) from the next; here the bat (combat.c) begins on the next frame, its count
            # ended then
            want(j["knock"][2] == 0 and j["bat"][2] == 1 and j["anim"][1:3] == [AN_LAND, 29] and j["cuts"] == 1,
                 "J: R on the frame after the hard landing did not end it with the bat's change from the next frame "
                 "(Aria: 19 then 29): %r", j)
        r["j"] = j
        t.keys("R")
        t.run(2)
        t.keys("none")
        park(90)
        t.write(GUARD + 1, 8, 0)
        park(30)
        # C: the context slide
        w = t.read(CLIP_W, 16)
        base = t.read(CLIP_DECOMP, 32)

        def cell(bx, by):
            return base + 2 * (by * w + bx)
        put(t, PLAIN_X, hy0)
        park(20)
        y0 = t.read(F_Y, 16)
        for f in range(13):                  # the probe jump: A on frames 1-11, none on 12; where he is then
            t.keys("LEFT" if f == 0 else "A" if f < 12 else "none")
            t.run(1)
        top = (t.read(F_X, 16), t.read(F_Y, 16))
        t.keys("none")
        park(60)
        fr = (top[1] - 1) // 64
        front = PLAIN_X - 6 * 4             # (facing left: his front edge, 6 px left of his middle)
        floor_clip = t.read(cell(PLAIN_X // 64, (y0 + 1) // 64), 16)
        c = {"top": top, "feet_row": fr, "floor_clip": floor_clip, "tries": {}}
        for name, ahead, want_slide in (("near", 2, True), ("far", 5, False)):
            bx = front // 64 - ahead
            put(t, PLAIN_X, hy0)
            park(20)
            cells = [(bx, fr - 1), (bx, fr), (bx, fr + 1)]
            old = {xy: t.read(cell(*xy), 16) for xy in cells}
            path = [t.read(cell(x_, fr), 16) for x_ in range(bx, front // 64 + 1)]
            want(not any(path) or not want_slide, "C: %s: the row of his feet (%d) is not air from his front to block "
                 "%d: %r", name, fr, bx, path)       # (far: on the MARS base's room 21 a wall stands between: a kick too)
            for xy in ((bx, fr - 1), (bx, fr + 1)):
                if not old[xy]:
                    t.write(cell(*xy), 16, floor_clip)  # (a cell already solid is the opening's lid or floor as it is)
            n0, k0 = t.read(AIR_SLIDES, 8), t.read(DK + 7, 8)
            got = []
            for f in range(30):
                ks = "LEFT" if f == 0 else "A" if f < 12 else "DOWN+A" if f == 13 else "none"
                t.keys(ks)
                t.run(1)
                got.append((t.read(S_MOVE, 8), t.read(DK + 4, 8), t.read(F_Y, 16), s32(t.read(S_VY, 32))))
            t.keys("none")
            for xy, v in old.items():
                t.write(cell(*xy), 16, v)
            e = {"slides": t.read(AIR_SLIDES, 8) - n0, "kicks": t.read(DK + 7, 8) - k0, "press_y": got[13][2],
                 "press_vy": got[13][3], "rows": got[12:18]}
            c["tries"][name] = e
            if want_slide:
                want(e["slides"] == 1 and e["kicks"] == 0, "C: DOWN+A at the top before a one-tile opening %d blocks "
                     "ahead did not slide: %r", ahead, e)
            else:
                want(e["slides"] == 0 and e["kicks"] == 0 and e["press_vy"] == DJ_VY, "C: DOWN+A on a single jump with "
                     "the opening %d blocks ahead (beyond the slide's reach) was not the double jump (no slide, no kick): "
                     "%r", ahead, e)
            park(60)
        r["c"] = c
        t.shot(os.path.join(out, "L-%s.png" % tag))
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
    res["land"] = land_session(img, out, want, base=base)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-souls-dk": soma_souls_dk,
          "soma-souls-dk-mars-demo": lambda: soma_souls_dk("soma-souls-dk-mars-demo", "mars-demo")}
