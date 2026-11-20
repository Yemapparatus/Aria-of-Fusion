"""Lane O5, round 5 (docs/design/m8-soma-souls.md 40.29 on): the red souls that move him (Werejaguar, Weretiger,
Balore: src/soma/soma.c struct Body, src/soma/reds.c "Lane O5"), in soma-reds5c's session (Sector 1 room 21, he faces
left; the ground Zebesian of sprite slot 1 kept frozen where a part says). Each soul was measured in Aria first
(tools/spikes/soma-souls/body_soul.py and red_soul.py, the room of 0x8001, thrown left: Aria's frame f is the frame
f after the press here) and its routine read (cvaos UseSoul sub_08019478, the player's state 2, the souls' routines).
The places below are Aria's measured moves from his place at the press, in 1/1024 px (Aria's 16.16 places are exact
there); his HP is held, his invincibility timer is not touched during a throw (it is the part's subject).

soma-reds5f      vanilla base; the soma-life image (hero units, hero-probe); soma-reds5c's session.
  J  Werejaguar (40.29), on a whole floor: his pose Aria's 79 for its 36 frames (kind 4); his place moves 3 px on the
     frame after the press, then 0.25 px a frame less (Aria's: 19.5 px to frame 12, then still); 15 frames with no damage
     (Fusion's invincibility timer 8 after frames 0-14, 0 after frame 15) with his colours not flashed; the soul's slot
     (kind 0x3A) on his whole pixel every frame 0-20 (Aria's), drawn in row 2 from frame 1 from entry 8's sheet; the
     sprite in its boxes hit once; MP by its cost (40); 0xEB the frame after the press.
  T  Weretiger (40.30), with three rows clear above him: his pose 78 for its 24 frames, then his air animation (Aria's
     12); his height Aria's measured on every frame 0-35 (the pounce from the frame after the press, -3.5 px a frame,
     his fall's rule, landed on 35); 15 frames with no damage; the slot (kind 0x3A) frames 0-22 on him; the sprite above
     him hit once; 0xEB. Thrown again with RIGHT held from frame 3: 1.5 px a frame from frame 4 to its landing (Aria's),
     his facing kept through the pose.
  B  Balore (40.31), on a whole floor: his pose 80 for its 61 frames; still to frame 24, then the lunge (Aria's: 3.75 px
     on frame 25, 0.25 less a frame, 30 px to frame 39) with 0xEB on frame 24; 49 frames with no damage; the slot (kind
     0x3B) frames 0-41; the sprite before him hit once; 0x1A1. Thrown in a jump: no lunge, 19 frames with no damage
     (Aria's 20 in the air), and the landing ends his pose (Aria's state 2 ends there, measured) and its slot.
  F  The Killer Fish's swim (40.32), the room's water made below a line by its effect (gCurrentRoomEntry.effectY, the
     water movement's offset allowed for: soma.c's probes ask it): in water at its animation's end (frame 24) it swims
     (its side state's target byte 1) with 0xDA; its places Aria's rule (SkillKillerFishUse state 3, read; 2.5 px a frame
     across, measured) on every frame but its last: homing on the sprite 34 px above it, put under the surface whenever
     7 px above it is out of the water; drawn upright; the sprite in the water hit once. Thrown again with a block 70 px
     before him: put back out of it (its probe on the face + 1, the fraction kept) and gone the frame after.
soma-reds5f-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_REDS5F_MUTATE), each must make the check fail:
  bodynone   REDS_MUT_BODY_NONE: the three throw with the ordinary throw's pose and move nothing (J, T, B fail).
  bodystill  REDS_MUT_BODY_STILL: his speed is not changed (J, T, B fail).
  bodyhurt   REDS_MUT_BODY_HURT: no frames with no damage (J, T, B fail).
  bodynobox  REDS_MUT_BODY_NO_BOX: the soul meets nothing (J, T, B fail).
  bodylandon REDS_MUT_BODY_LAND_ON: his pose goes on after a landing (B fails).
  fishdry    REDS_MUT_FISH_DRY: the Killer Fish leaps in water too (F fails).
"""
import json
import os

from . import _common as C
from .soma_life import INVINC, SAMUS
from .soma_souls_red import keep_on, clear_slots, him, s32, SOMA_S, SOMA_MP, CMB, ENEMY
from .soma_reds5 import slots, oam_all, SND_LAST, tgt_point
from .soma_reds5c import Cells, floor_value, common, wait_still, session as session_c, GFX, SONG

MUTS = {"bodynone": "REDS_MUT_BODY_NONE", "bodystill": "REDS_MUT_BODY_STILL", "bodyhurt": "REDS_MUT_BODY_HURT",
        "bodynobox": "REDS_MUT_BODY_NO_BOX", "bodylandon": "REDS_MUT_BODY_LAND_ON", "fishdry": "REDS_MUT_FISH_DRY"}
WEREJAGUAR, WERETIGER, BALORE = 35, 36, 50                  # equipped bytes
K_WERE, K_BALORE = 0x3A, 0x3B
GFX.update({WEREJAGUAR: 8, WERETIGER: 8, BALORE: 30})
SONG.update({WEREJAGUAR: 0xEB, WERETIGER: 0xEB, BALORE: 0x1A1})
SND_LUNGE = 0xEB
DIR = SAMUS + 0x12                                          # gSamusData.direction
BODY = 0x03006DD4                                           # soma.c struct Body
A_ANIM = 0x03006070                                         # soma_gfx.c struct Anim +0: the animation drawn
OBJ_ROW0 = 0x05000200                                       # his colours (Fusion's Samus row)
# Aria, measured (body_soul.py, thrown left), 1/1024 px from his place at the press
WERE_X = [0, -3072, -5888, -8448, -10752, -12800, -14592, -16128, -17408, -18432, -19200, -19712, -19968, -19968,
          -19968, -19968]
WERE_POSE, WERE_N, WERE_LAST, NODMG_WERE = 79, 36, 20, 15
TIGER_Y = [0, -3352, -6472, -9360, -12016, -14440, -16632, -18592, -20320, -21816, -23080, -24112, -24912, -25480,
           -25816, -25920, -25856, -25608, -25288, -24880, -24368, -23736, -22968, -22048, -20960, -19704, -18280,
           -16688, -14928, -13000, -10904, -8640, -6208, -3608, -840, 0]
TIGER_RX = [0, 0, 0, 0] + [1536 * (f - 3) for f in range(4, 35)]     # RIGHT held from frame 3 (to the landing)
TIGER_POSE, TIGER_N, TIGER_LAST, AN_RISE = 78, 24, 22, 12
BALORE_X = [0] * 25 + [-3840, -7424, -10752, -13824, -16640, -19200, -21504, -23552, -25344, -26880, -28160, -29184,
                       -29952, -30464, -30720, -30720, -30720]
BALORE_POSE, BALORE_N, BALORE_LAST, NODMG_BALORE, NODMG_BALORE_AIR, LUNGE_F = 80, 61, 41, 49, 19, 24
AN_LAND = 13
# Aria's soul pictures in OAM (red_soul.py): frames 1-21, 3-13 (its frames with parts), 1-42
OAM_AT = {WEREJAGUAR: (1, 21), WERETIGER: (3, 13), BALORE: (1, 42)}


def body_throw(p, soul, mp, frames, enemy=None, hold=None, hold_from=3, jump=0, tiles_at=None, every=None):
    """UP+B with soul in combat.c's Cmb +5 (after `jump` frames of A when not 0); per frame his place and speed, the
    attack state, Fusion's invincibility timer, struct Body, the slots, row 2's OAM, his colours, the song started last,
    the sprite's health lost. enemy: (x, y) whole px of the frozen sprite's middle, held there. tiles_at: {frame: None}
    filled with (the row-2 entries and the tiles under them, row 2's colours), as soma_reds5.throw."""
    tiles_at = {} if tiles_at is None else tiles_at
    t = p.t
    clear_slots(t)
    t.write(CMB + 5, 8, soul)
    t.write(SOMA_MP, 16, mp)

    def keep():
        t.write(SOMA_S + 0x30, 16, 100)
        if every:
            every()
        if enemy:
            keep_on(t, enemy[0] * 4, enemy[1] * 4)
            t.write(ENEMY + 0x32, 8, 30)
            t.write(ENEMY + 0x14, 16, max(t.read(ENEMY + 0x14, 16), 500))
    for _ in range(4):
        keep()
        t.write(INVINC, 8, 0)
        t.write(DIR, 16, 0x20)                          # facing left, as Aria's measured throws
        t.run(1)
    if jump:
        t.keys("A")
        for _ in range(jump):
            keep()
            t.run(1)
    x0, y0 = s32(t.read(SOMA_S + 4, 32)), s32(t.read(SOMA_S + 8, 32))
    mp0 = t.read(SOMA_MP, 16)
    rows = []
    t.keys("UP+B" + ("+A" if jump else ""))
    for f in range(frames):
        if f == 2:
            t.keys("none")
        if hold and f == hold_from:
            t.keys(hold)
        keep()
        h0 = t.read(ENEMY + 0x14, 16)
        t.run(1)
        c = bytes(t.mem(CMB, 5))
        oam = oam_all(t)
        if f in tiles_at:
            tiles_at[f] = ([(e, bytes(t.mem(0x06010000 + 32 * (e[4] + 32 * r + c_), 32)))
                            for e in oam for r in range(e[3] // 8) for c_ in range(e[2] // 8)],
                           bytes(t.mem(0x05000240, 32)))
        rows.append({"f": f, "x": s32(t.read(SOMA_S + 4, 32)) - x0, "y": s32(t.read(SOMA_S + 8, 32)) - y0,
                     "hx": s32(t.read(SOMA_S + 4, 32)) >> 10, "hy": s32(t.read(SOMA_S + 8, 32)) >> 10,
                     "kind": c[0], "anim": c[1], "n": c[3], "t": c[4], "inv": t.read(INVINC, 8),
                     "body": bytes(t.mem(BODY, 8)).hex(), "sl": slots(t), "oam": oam,
                     "row0": bytes(t.mem(OBJ_ROW0, 32)).hex(), "drawn": t.read(A_ANIM, 8), "dir": t.read(DIR, 16),
                     "gr": t.read(SOMA_S + 2, 8), "tp": tgt_point(t), "eff": t.read(0x03000044, 16),
                     "snd": t.read(SND_LAST, 16), "mp": t.read(SOMA_MP, 16), "hit": h0 - t.read(ENEMY + 0x14, 16)})
    return x0, y0, mp0, rows


def on_him(rows, kind, last):
    """The slot of `kind`: its frames, and those where it is not on his whole pixel."""
    got, off = [], []
    for q in rows:
        for s in q["sl"]:
            if s["on"] == kind:
                got.append(q["f"])
                if (s["x"], s["y"]) != (q["hx"] << 10, q["hy"] << 10):
                    off.append(q["f"])
    return got, off


def judge_common(want, tag, rows, pose, n, last, kind, nodmg, oam_at):
    """His pose, the slot's frames and place, the no-damage frames, his colours, one hit, its pictures in OAM on Aria's
    frames oam_at = (first, last) (each the frame after a drawing with parts: OAM is copied the frame after, in both
    games)."""
    poses = [(q["f"], q["anim"], q["n"]) for q in rows[:n] if (q["anim"], q["n"]) != (pose, n) or not q["t"]]
    want(not poses, "%s: his pose is not Aria's %d for its %d frames: %r", tag, pose, n, poses[:4])
    got, off = on_him(rows, kind, last)
    want(got == list(range(last + 1)) and not off, "%s: its slot not on his whole pixel on frames 0-%d (Aria's): %r",
         tag, last, (got[:3], got[-3:], off[:3]))
    inv = [q["inv"] for q in rows[:nodmg + 1]]
    want(inv == [8] * nodmg + [0], "%s: not %d frames with no damage (Fusion's timer 8, then 0): %r", tag, nodmg, inv)
    want(len({q["row0"] for q in rows[:nodmg]}) == 1, "%s: his colours flashed while the count ran", tag)
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    want(len(dealt) == 1, "%s: the sprite in its boxes not hit once: %r", tag, dealt)
    oam = [q["f"] for q in rows[:last + 4] if q["oam"]]
    want(oam == list(range(oam_at[0], oam_at[1] + 1)), "%s: its pictures not in OAM on frames %d-%d (Aria's): %r",
         tag, oam_at[0], oam_at[1], (oam[:3], oam[-3:]))
    return {"poses": poses[:4], "slot": (got[:1], got[-1:], off[:3]), "inv": inv, "dealt": dealt, "oam0": oam[:1]}


def whole_floor(t, hx, hy, back, up=3, ahead=3):
    cells = Cells(t)
    fv = floor_value(t)
    frow = (hy + 8) // 16
    cells.put([(c, frow) for c in range((hx - back) // 16, hx // 16 + ahead)], fv)
    cells.put([(c, frow - j) for c in range((hx - back) // 16, hx // 16 + ahead) for j in range(1, up + 1)], 0)
    return cells


def part_j(p, img, want):
    t = p.t
    hx, hy = him(t)
    whole_floor(t, hx, hy, 80)
    tiles = {14: None}
    x0, y0, mp0, rows = body_throw(p, WEREJAGUAR, 120, 40, enemy=(hx - 40, hy - 25), tiles_at=tiles)
    common(p, img, want, "J", WEREJAGUAR, mp0, rows, tiles, K_WERE)
    r = judge_common(want, "J", rows, WERE_POSE, WERE_N, WERE_LAST, K_WERE, NODMG_WERE, OAM_AT[WEREJAGUAR])
    xs = [q["x"] for q in rows[:len(WERE_X)]]
    r["x"] = xs
    want(xs == WERE_X, "J: his dash is not Aria's (3 px, 0.25 less a frame): %r", xs)
    wait_still(t, 20)
    return r


def part_t(p, img, want):
    t = p.t
    hx, hy = him(t)
    whole_floor(t, hx, hy, 40, up=4, ahead=4)
    tiles = {6: None}
    x0, y0, mp0, rows = body_throw(p, WERETIGER, 120, 40, enemy=(hx - 12, hy - 40), tiles_at=tiles)
    common(p, img, want, "T", WERETIGER, mp0, rows, tiles, K_WERE)
    r = judge_common(want, "T", rows, TIGER_POSE, TIGER_N, TIGER_LAST, K_WERE, NODMG_WERE, OAM_AT[WERETIGER])
    ys = [q["y"] for q in rows[:len(TIGER_Y)]]
    r["y"] = ys
    want(ys == TIGER_Y, "T: his pounce is not Aria's (its height on every frame 0-35): %r", ys)
    want(rows[TIGER_N]["drawn"] == AN_RISE, "T: not his air animation (Aria's 12) the frame after his pose: %d",
         rows[TIGER_N]["drawn"])
    wait_still(t, 30)
    _, _, _, rows = body_throw(p, WERETIGER, 120, 40, hold="RIGHT")
    xs = [q["x"] for q in rows[:len(TIGER_RX)]]
    faced = [q["f"] for q in rows[:TIGER_N] if q["dir"] & 0x10]
    r["right"] = {"x": xs, "faced_right": faced[:3]}
    want(xs == TIGER_RX and not faced, "T: RIGHT held in the pounce does not move him 1.5 px a frame from frame 4 "
         "with his facing kept (Aria's): %r", r["right"])
    t.keys("none")
    wait_still(t, 20)
    t.keys("LEFT")                                  # back where the part began (49 px: 33 frames of his walk)
    wait_still(t, 33)
    t.keys("none")
    wait_still(t, 30)
    return r


def part_b(p, img, want):
    t = p.t
    hx, hy = him(t)
    whole_floor(t, hx, hy, 80)
    tiles = {33: None}
    x0, y0, mp0, rows = body_throw(p, BALORE, 200, 66, enemy=(hx - 62, hy - 25), tiles_at=tiles)
    common(p, img, want, "B", BALORE, mp0, rows, tiles, K_BALORE)
    r = judge_common(want, "B", rows, BALORE_POSE, BALORE_N, BALORE_LAST, K_BALORE, NODMG_BALORE, OAM_AT[BALORE])
    xs = [q["x"] for q in rows[:len(BALORE_X)]]
    r["x"] = xs
    want(xs == BALORE_X, "B: his lunge is not Aria's (still to 24, 3.75 px on 25, 0.25 less a frame): %r", xs)
    r["snd24"] = hex(rows[LUNGE_F]["snd"])
    want(rows[LUNGE_F]["snd"] == SND_LUNGE, "B: not 0x%X at the lunge (frame %d): %s", SND_LUNGE, LUNGE_F, r["snd24"])
    wait_still(t, 30)
    # thrown in a jump: no lunge, Aria's 20 in the air, the landing ends his pose and its slot
    hx, hy = him(t)
    _, _, _, rows = body_throw(p, BALORE, 200, 60, jump=6, enemy=(hx + 60, hy - 60))
    land = next((q["f"] for q in rows if q["gr"]), None)
    inv = [q["inv"] for q in rows[:NODMG_BALORE_AIR + 1]]
    xs = {q["x"] for q in rows}
    r["air"] = {"land": land, "inv": inv, "xs": sorted(xs)[:3],
                "at_land": rows[land]["t"] if land is not None else None,
                "slot_at_land": [s["on"] for s in rows[land]["sl"] if s["on"]] if land is not None else None,
                "drawn": rows[land]["drawn"] if land is not None else None}
    want(inv == [8] * NODMG_BALORE_AIR + [0], "B: thrown in the air, not %d frames with no damage: %r",
         NODMG_BALORE_AIR, inv)
    want(xs == {0}, "B: thrown in the air, he moved across (no lunge there, Aria's): %r", sorted(xs)[:3])
    want(land is not None and land < BALORE_N and rows[land]["t"] == 0 and not r["air"]["slot_at_land"]
         and rows[land]["drawn"] == AN_LAND, "B: the landing did not end his pose and its slot (Aria's 13 there): %r",
         r["air"])
    wait_still(t, 30)
    return r


KILLERFISH, K_FISH = 7, 0x16
GFX[KILLERFISH], SONG[KILLERFISH] = 11, 0x19C
FISH_ANIM = 24                                  # its animation 1 (it decides at its end: Aria's frame 24)
ROOM_ENTRY, WATER_MOVE = 0x030000A4, 0x03004E4C   # mf gCurrentRoomEntry (+1 bg0Prop, +0x12 effectY, +0x14
# damagingEffect), gWaterMovement (+4 yOffset, +8 unk_8: added to effectY each frame for gEffectYPosition, mf scroll.c)


def fish_rule(x0, y0, right, ty, line, frames):
    """Aria's swim (SkillKillerFishUse state 3, read): its places (1/1024 px) from frame FISH_ANIM + 1, with water below
    the effect line (whole px) and a target's middle ty (whole px) or None."""
    def wet(y):
        return y * 4 >= line            # (line: gEffectYPosition, Fusion sub-pixels, as soma.c liquid asks it)

    def d128(v):
        return -((-v) >> 7) if v < 0 else v >> 7
    x, y16, vy, ay, out = x0, y0 << 6, 0, 0, {"pushes": 0}
    if ty is not None:
        dy = (ty << 16) - y16
        if abs(dy) > 32 << 16:
            vy, ay = d128(dy), d128(d128(dy))
    for f in range(FISH_ANIM + 1, frames):
        x += 2560 if right else -2560
        vy = max(-0x30000, min(0x30000, vy + ay))
        y16 += vy
        if not wet((y16 >> 16) - 7):
            k = next((i for i in range(8) if wet((y16 >> 16) - 7 + i)), 8)
            y16 += k << 16
            vy, ay = 0, 0x400
            out["pushes"] += 1
        out[f] = (x, y16 >> 6)
    return out


def part_f(p, img, want):
    """Killer Fish (40.32): water made below a line (the room's effect, as soma.c's probes ask it)."""
    t = p.t
    hx, hy = him(t)
    whole_floor(t, hx, hy, 120)
    line = [(hy - 21) * 4]          # effectY; the water's top (gEffectYPosition) wanted 21 px above his feet
    keep = (t.read(ROOM_ENTRY + 1, 8), t.read(ROOM_ENTRY + 0x14, 8), t.read(ROOM_ENTRY + 0x12, 16))

    def water():
        t.write(ROOM_ENTRY + 1, 8, keep[0] or 1)
        t.write(ROOM_ENTRY + 0x14, 8, 1)
        t.write(ROOM_ENTRY + 0x12, 16, line[0])
        t.write(WATER_MOVE + 4, 16, 0)
        t.write(WATER_MOVE + 8, 16, 0)
    water()
    t.run(2)
    line[0] += (hy - 21) * 4 - t.read(0x03000044, 16)   # (Fusion adds its water movement's offset each frame)
    r = {}
    try:
        tiles = {FISH_ANIM + 6: None}
        x0, y0, mp0, rows = body_throw(p, KILLERFISH, 120, 70, enemy=(hx - 84, hy - 46), tiles_at=tiles,
                                       every=water)
        common(p, img, want, "F", KILLERFISH, mp0, rows, tiles, K_FISH)
        got = {}
        for q in rows:
            for k, s in enumerate(q["sl"]):
                if s["on"] == K_FISH:
                    got.setdefault(k, {})[q["f"]] = s
        k = next(iter(got), None)
        g = got.get(k, {})
        s0 = g.get(FISH_ANIM)
        hit = [q["f"] for q in rows if q["hit"]]
        r["swim"] = {"tgt": s0 and s0["tgt"], "snd": hex(rows[FISH_ANIM]["snd"]), "hit": hit,
                     "last": max(g, default=None)}
        want(s0 is not None and s0["tgt"] == 1 and rows[FISH_ANIM]["snd"] == 0xDA,
             "F: in water at its animation's end it does not swim with 0xDA: %r", r["swim"])
        if s0 is not None:
            # the target: the sprite's middle as the station reads it (its hitbox) at that frame
            ty = rows[FISH_ANIM]["tp"][1]
            # (Fusion computes gEffectYPosition each frame from the room entry's effectY and its water movement: the
            # value it held, read)
            rule = fish_rule(s0["x"], s0["y"], s0["right"], ty, rows[FISH_ANIM]["eff"], max(g) + 1)
            pushes = rule.pop("pushes")
            # (its last frame may be a wall's, which the second throw below checks)
            bad = [f for f, xy in rule.items() if f in g and f < max(g) and (g[f]["x"], g[f]["y"]) != xy]
            r["swim"]["bad"] = [(f, (g[f]["x"], g[f]["y"]), rule[f]) for f in bad[:3]]
            r["swim"]["ty"] = ty
            r["swim"]["pushes"] = pushes
            r["swim"]["eff"] = sorted({q["eff"] for q in rows})
            want(not bad and len(rule) > 30 and pushes, "F: its swim is not Aria's rule (homing, put under the surface): %r",
                 r["swim"])
            ups = [q["f"] for q in rows[FISH_ANIM + 1:max(g) + 1] if any(e[5] in (2, 3) for e in q["oam"])]
            want(not ups, "F: drawn upside down while it swims: %r", ups[:3])
        want(len(hit) == 1, "F: the sprite in the water not hit once: %r", hit)
        wait_still(t, 20)
        # a wall before it, no sprite near: gone the frame after its probe meets the wall
        wx = (hx - 70) // 16
        cells = Cells(t)
        cells.put([(wx, (hy - 12) // 16)], floor_value(t))
        _, _, _, rows = body_throw(p, KILLERFISH, 120, 60, enemy=(hx + 80, hy - 20), every=water)
        cells.back()
        g = {}
        for q in rows:
            for s in q["sl"]:
                if s["on"] == K_FISH:
                    g[q["f"]] = s
        # (its probe 8 px before it: the move that puts the probe in the wall puts it back out, the probe on the wall's
        # face + 1, the fraction kept (Aria's, measured: 153 to 151 before a face at 160); gone the frame after)
        last = max(g, default=None)
        meet = next((f + 1 for f, s in sorted(g.items())
                     if f >= FISH_ANIM and ((s["x"] - 2560) >> 10) - 8 < wx * 16 + 16), None)
        r["wall"] = {"meet": meet, "last": last, "x": (g[last]["x"] >> 10) if last is not None else None}
        want(meet is not None and last == meet and r["wall"]["x"] == wx * 16 + 16 + 8
             and g[last]["x"] & 1023 == (g[last - 1]["x"] - 2560) & 1023,
             "F: not put back out of the wall and gone the frame after its probe met it: %r", r["wall"])
    finally:
        t.write(ROOM_ENTRY + 1, 8, keep[0])
        t.write(ROOM_ENTRY + 0x14, 8, keep[1])
        t.write(ROOM_ENTRY + 0x12, 16, keep[2])
    wait_still(t, 20)
    return r


PARTS = [("J", part_j), ("B", part_b), ("T", part_t), ("F", part_f)]


def soma_reds5f(check="soma-reds5f", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_REDS5F_MUTATE", "")
    name = "soma-reds5f" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    defs = {MUTS[mut]: 1} if mut in MUTS else {}
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defs or None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    parts = os.environ.get("SOMA_REDS5F_PARTS", "")
    res.update(session_c(img, out, want, parts.split(",") if parts else None, PARTS))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-reds5f": soma_reds5f,
          "soma-reds5f-mars-demo": lambda: soma_reds5f("soma-reds5f-mars-demo", "mars-demo")}
