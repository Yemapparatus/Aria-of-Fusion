"""Her Ice Beam, Ice Missiles and Diffusion Missiles freeze Aria's enemies as Fusion freezes its own sprites, and a
frozen enemy is something she stands on (the lead, 2026-11-15: "ice beam, ice missiles, and diffusion missiles
don't freeze enemies and make them standable like Fusion does"; src/samus/freeze.c; docs/design/m7-samus-freeze.md).

samus-freeze-mars-demo   The demo image of `make demo-mars` (MARS: the demo seed gives her every beam and missile).
Two tracer sessions, each under a minute.

  S, the station, where Fusion is the engine and the yardstick: a Hornoad (Fusion's sprite 0x12, freezable by its own
    stats) is put into the elevator room's free sprite slot and set up by Fusion's own AI. She freezes it with her
    beam and Fusion's own code does the rest; per frame, its freezeTimer and palette row, and Fusion's frozen palette
    row (OBJ row 7). Then Fusion's ice missile on it at 1 HP (it is kept at 1, frozen), a beam on it frozen at 1 HP
    (it dies), and her charged diffusion missile on it (the flakes it bursts into).
  C, the castle, the same Samus after the elevator: in 00-09 she freezes its enemy with the same beam, and per frame
    the unit's record, its update, its place and the palette field it is drawn with; then the same 1 HP tests, her
    contact with it unfrozen and frozen, a drop onto it frozen, the charged diffusion missile, in 00-10 her beam on
    Creaking Skull's boss form, and in 00-35 her beam on the breakable wall.

Judged against what Fusion did in S, and against Aria's own enemy where it is Aria's:
  - she freezes Aria's enemy; it stays frozen for as many frames as Fusion's Hornoad (within 4: the frame the count
    starts on), and for the same
    last stretch it flickers between the frozen row and its own (Fusion's last 46 counts), then thaws: its own
    update back and its own palette row;
  - while frozen it is drawn with Aria's OBJ row 14 holding exactly Fusion's frozen row (the colours Fusion loaded
    into its own OBJ row 7 in S), its place does not change, and her contact with it takes nothing, where the same
    contact unfrozen takes her energy (Aria's own contact);
  - dropped onto it frozen, she comes to rest on its top, as Fusion's frozen sprite holds Samus; set against its
    side she is put where Fusion's own frozen-sprite collision put her against its Hornoad's side in S;
  - an ice missile on it at 1 HP and not frozen leaves it at 1 HP, frozen, as in S; a beam on it frozen at 1 HP kills
    it, as in S: its own update back, its HP gone;
  - her charged diffusion missile on it bursts into Fusion's four flakes, as in S;
  - Creaking Skull's boss form takes her beam and never freezes (no Fusion boss can be frozen);
  - 00-35's breakable wall, which her hit pass reaches too, is never frozen and breaks (Fusion freezes sprites only;
    breaking it is Aria's own rule, samus-walls).
Mutations (SAMUS_FREEZE_MUTATE):
  none     SM_MUT_NO_FREEZE: nothing of hers freezes, as before (her hits as they were).
  solid    SM_MUT_FROZEN_NOT_SOLID: a frozen enemy is not in her bridge's answers; the drop ends on the floor.
  point    SM_MUT_FROZEN_POINT: the frozen box is answered at the probe's point, not for her body; she falls past
           00-09's enemy, which is narrower than her stance.
  save     SM_MUT_NO_SAVE: the ice missile's hit at 1 HP kills it.
  bosses   SM_MUT_FREEZE_BOSSES: Creaking Skull freezes.
  anything SM_MUT_FREEZE_ANYTHING: whatever her hit pass reaches freezes; 00-35's breakable wall freezes and never
           breaks.
  top      SM_MUT_FROZEN_TOP_ONLY: a frozen enemy is a one-way top only; set against its side she stays inside it.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .samus_in_aria import unit_symbol

import sram_trace as T  # noqa: E402

SB = 0x02035800                    # her Fusion IWRAM in the swap buffer, while Aria runs
SD, EQ, PROJ = 0x03001244, 0x03001310, 0x03000960
F_X, F_Y = 0x0300125A, 0x0300125C
SPRITES = 0x03000140               # mf gSpriteData, 24 x 0x38
PAL_OBJ = 0x05000200
HORNOAD = 0x12
FZ = 0x0203DC90                    # freeze.c's block
P0 = 0x020004E4
TABLE = 0x03001A58
CAM_X, CAM_Y = 0x0200A09A, 0x0200A09E
ARIA_HP = 0x0201327A
ROOM_E, ROOM_BOSS = (0, 9), (0, 10)
ROW_FROZEN_ARIA = 14
ROW_FROZEN_FUSION = 7
TRACE = 520


def s8(v):
    return v - 0x100 if v & 0x80 else v


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


# ---------------------------------------------------------------- the station

def spr(t, slot, off, bits=8):
    return t.read(SPRITES + slot * 0x38 + off, bits)


def spawn(t, sprite_id, y, x):
    """A primary sprite in the first free slot, as mf SpriteSpawnPrimary leaves one (sprite.c): Fusion's own AI sets
    it up on its next update (pose 0)."""
    for i in range(24):
        if spr(t, i, 0, 16) & 1:
            continue
        b = SPRITES + i * 0x38
        for o in range(0, 0x38, 4):
            t.write(b + o, 32, 0)
        t.write(b + 0x02, 16, y)
        t.write(b + 0x04, 16, x)
        t.write(b + 0x1D, 8, sprite_id)
        t.write(b + 0x21, 8, 2)                        # bgPriority
        t.write(b + 0x22, 8, 4)                        # drawOrder
        t.write(b + 0x23, 8, i)                        # primarySpriteRamSlot
        t.write(b + 0x26, 8, 1)                        # ignoreSamusCollisionTimer
        t.write(b + 0x2A, 8, 0x20)                     # SSP_X_ABSORBABLE_BY_SAMUS, spriteset slot 0
        t.write(b + 0x00, 16, 0x0007)                  # EXISTS | ON_SCREEN | NOT_DRAWN
        return i
    return None


def row_kind(t, slot):
    """Which of its palettes Fusion draws the sprite with, from its paletteRow: "F" the frozen row (mf
    SPRITE_SET_ABSOLUTE_PALETTE_ROW(OBJ_PAL_ROW_FROZEN_SPRITE) = 7 + 8 - (gfx slot + frozenPaletteRowOffset), which
    is the 15 - (...) the freezing hit writes), "X" the hit flash (the same with row 5), "O" its own (0). The OBJ row
    itself also depends on the frame's own palette number, which is the sprite's (the Hornoad's frames are drawn
    with row 9 measured, so its frozen row is 7 and its flash 5)."""
    g = spr(t, slot, 0x1F) + spr(t, slot, 0x35)
    r = spr(t, slot, 0x20)
    return "F" if r == (15 - g) & 0xFF else "X" if r == (13 - g) & 0xFF else "O" if r == 0 else r


def her_projectiles(t, base):
    return [t.read(base + PROJ - 0x03000000 + k * 0x20 + 0x0F, 8) if base else t.read(PROJ + k * 0x20 + 0x0F, 8)
            for k in range(16) if t.read((base + PROJ - 0x03000000 if base else PROJ) + k * 0x20, 8) & 1]


def station(img, out, P):
    t = T.Tracer(img, os.path.join(out, "tmp-S"), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "S: New as SAMUS")
        W.ride_in(p, P, "S: New")
        # the floor right of the elevator's platform, facing back towards it: 24 px to her left is open floor
        # (further left it drops towards the platform's pit; to her right is the hatch)
        p.press("RIGHT", 2, 10)
        W.hold(p, "RIGHT", W.f_x(p, ">=", 900), 120)
        p.run(20)
        p.press("LEFT", 2, 10)
        res["kit"] = {"beams": t.read(EQ + 0x0A, 8), "weapons": t.read(EQ + 0x0B, 8)}
        y, x = t.read(F_Y, 16), t.read(F_X, 16)
        slot = spawn(t, HORNOAD, y, x - 24 * 4)
        res["slot"] = slot
        if slot is None:
            P.append("S: no free sprite slot in 1/41")
            return res
        t.run(20)
        home = (spr(t, slot, 2, 16), spr(t, slot, 4, 16))
        res["hornoad"] = {"health": spr(t, slot, 0x14, 16), "pose": spr(t, slot, 0x24), "status": spr(t, slot, 0, 16),
                          "y": home[0], "x": home[1]}
        res["froze after"] = st_fire(t, slot, "B", 999, home)
        res["trace"] = []
        for f in range(TRACE):
            t.keys("DOWN")
            t.run(1)
            res["trace"].append([spr(t, slot, 0x32), row_kind(t, slot), spr(t, slot, 4, 16), spr(t, slot, 2, 16)])
            if f == 30:
                res["row 7"] = list(t.mem(PAL_OBJ + ROW_FROZEN_FUSION * 32, 32))
                res["rows drawn while frozen"] = sorted({(a2 >> 12) for a2 in oam_attr2(t)})
                t.shot(os.path.join(out, "station-frozen.png"))
        t.keys("none")
        t.run(10)
        # Fusion's ice missile on it at 1 HP, unfrozen
        res["missile at 1 HP"] = st_save(t, slot, home)
        res["side"] = st_side(t, slot)
        # a beam on it frozen at 1 HP
        res["beam on it frozen at 1 HP"] = st_kill(t, slot)
        # the charged diffusion missile on a second one
        t.run(30)
        for _ in range(4):                             # back to her place, facing it (the side test moved her)
            t.write(F_X, 16, x)
            t.write(F_Y, 16, y)
            t.write(F_X - 4, 16, 0x20)
            t.run(1)
        slot2 = spawn(t, HORNOAD, y, x - 24 * 4)
        t.run(20)
        res["charged diffusion"] = st_burst(t, slot2, home)
    finally:
        t.close()
    return res


def st_hold(t, slot, home):
    """Keep the Hornoad where it stood (its own AI hops it about): a probe, while it is not frozen."""
    if not spr(t, slot, 0x32):
        t.write(SPRITES + slot * 0x38 + 2, 16, home[0])
        t.write(SPRITES + slot * 0x38 + 4, 16, home[1])


def st_fire(t, slot, keys, hp, home, maxf=180):
    """Crouched (her shot then passes through a Hornoad's 16 px), fire until it is frozen; its health held."""
    for f in range(maxf):
        st_hold(t, slot, home)
        if hp is not None:
            t.write(SPRITES + slot * 0x38 + 0x14, 16, hp)
        t.keys(("DOWN+" + keys) if f % 8 == 0 else ("DOWN+R" if "R" in keys else "DOWN"))
        t.run(1)
        if spr(t, slot, 0x32):
            t.keys("DOWN")
            return f
    t.keys("DOWN")
    return None


def st_save(t, slot, home):
    for _ in range(600):                               # thawed first
        if not spr(t, slot, 0x32):
            break
        t.run(1)
    for _ in range(30):
        st_hold(t, slot, home)
        t.run(1)
    t.write(EQ + 4, 16, 50)
    t.write(SPRITES + slot * 0x38 + 0x14, 16, 1)
    got = st_fire(t, slot, "R+B", 1, home)
    return {"froze after": got, "health": spr(t, slot, 0x14, 16), "freezeTimer": spr(t, slot, 0x32),
            "alive": bool(spr(t, slot, 0, 16) & 1)}


def st_side(t, slot):
    """Her centre set 2 px right of the frozen sprite's right edge (inside the reach of her body, feet at its feet),
    held two frames, then one frame of Fusion's own: where its frozen-sprite collision puts her, relative to that
    edge (mf: x = its right - drawDistanceLeft)."""
    if not spr(t, slot, 0x32):
        return {"not frozen": True}
    right = spr(t, slot, 4, 16) + s16(spr(t, slot, 0x10, 16))
    for _ in range(2):
        t.write(F_X, 16, right + 8)
        t.write(F_Y, 16, spr(t, slot, 2, 16))
        t.write(F_X + 4, 16, 0)
        t.run(1)
    t.run(1)
    return {"her x less its right (px)": (t.read(F_X, 16) - right) / 4.0, "frozen": bool(spr(t, slot, 0x32))}


def st_kill(t, slot):
    if not spr(t, slot, 0x32):
        return {"not frozen": True}
    t.run(20)
    t.write(SPRITES + slot * 0x38 + 0x14, 16, 1)
    dead = None
    for f in range(120):
        t.keys("DOWN+B" if f % 8 == 0 else "DOWN")
        t.run(1)
        if spr(t, slot, 0x14, 16) == 0 or not spr(t, slot, 0, 16) & 1:
            dead = f
            break
    t.keys("DOWN")
    return {"dead after": dead, "health": spr(t, slot, 0x14, 16), "freezeTimer": spr(t, slot, 0x32)}


def st_burst(t, slot, home):
    """Hold the missile button to charge Fusion's diffusion missile, fire it crouched at the Hornoad, and count the
    flakes (type 18) that appear while the missile's burst lasts."""
    if slot is None:
        return None
    t.write(EQ + 4, 16, 50)
    for f in range(150):
        st_hold(t, slot, home)
        t.write(SPRITES + slot * 0x38 + 0x14, 16, 999)
        t.keys("DOWN+R")
        t.run(1)
    t.keys("DOWN+R+B")
    t.run(2)
    t.keys("DOWN")
    most, types = 0, set()
    for f in range(90):
        st_hold(t, slot, home)
        t.write(SPRITES + slot * 0x38 + 0x14, 16, 999)
        t.run(1)
        pr = her_projectiles(t, 0)
        types |= set(pr)
        most = max(most, pr.count(18))
    t.keys("none")
    return {"projectile types seen": sorted(types), "flakes at most": most}


# ---------------------------------------------------------------- the castle

def a_box(t, ent):
    b = t.mem(TABLE + 8 * t.read(ent + 0x73, 8) + 4, 4)
    if b[2] <= 1 or b[3] <= 1:
        return None
    ex = s16(t.read(ent + 0x42, 16)) + t.read(CAM_X, 16)
    ey = s16(t.read(ent + 0x46, 16)) + t.read(CAM_Y, 16)
    f = t.read(ent + 0x58, 8)
    x0 = ex - s8(b[0]) - b[2] + 1 if f & 0x40 else ex + s8(b[0])
    y0 = ey - s8(b[1]) - b[3] + 1 if f & 0x80 else ey + s8(b[1])
    return [x0, y0, x0 + b[2] - 1, y0 + b[3] - 1]


def fz(t):
    d = t.mem(FZ, 0x30)
    u16 = lambda o: d[o] | d[o + 1] << 8
    return {"live": d[1], "made": u16(2), "thawed": u16(4), "killed": u16(6), "refused": u16(8),
            "stood": u16(0x0A), "bursts": d[0x0E], "saved": d[0x0F], "full": d[0x2E], "away": d[0x2F]}


def room_xy(t, ent):
    return (s16(t.read(ent + 0x42, 16)) + t.read(CAM_X, 16), s16(t.read(ent + 0x46, 16)) + t.read(CAM_Y, 16))


def hold_it(t, ent, xy):
    """Keep an enemy that can move where it stood, in room pixels (its +0x42/+0x46 are screen pixels: the camera
    follows her, so the screen position alone would drift). A probe, while it is not frozen."""
    t.write(ent + 0x42, 16, (xy[0] - t.read(CAM_X, 16)) & 0xFFFF)
    t.write(ent + 0x46, 16, (xy[1] - t.read(CAM_Y, 16)) & 0xFFFF)


def hold_her(t, x, feet, face):
    t.write(SB + 0x1244 + 0x16, 16, (x + 64) * 4)
    t.write(SB + 0x1244 + 0x18, 16, feet * 4)
    t.write(SB + 0x1244 + 0x1A, 16, 0)
    t.write(SB + 0x1244 + 0x1C, 16, 0)
    t.write(SB + 0x1244 + 0x12, 16, face)


def enter(p, t, sec, rm):
    from .crossing_progress import aria_room_request
    aria_room_request(t, sec, rm, 120, 120)
    p.run(30)
    for _ in range(300):
        p.run(2)
        if t.read(C.A_MENU, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1:
            break
    t.run(40)
    t.write(ARIA_HP, 16, 900)
    t.write(SB + 0x1310, 16, 900)


def the_enemy(t):
    for e in range(0x1B, 0x49):
        ent = P0 + e * 0x84
        if t.read(ent, 32) and s16(t.read(ent + 0x34, 16)) > 0 and t.read(ent + 0x73, 8) and a_box(t, ent):
            return e, ent
    return None, None


def c_fire(t, ent, stub, keys, hp, home, maxf=180, want=True, dist=60):
    """From `dist` px, level with its box at home (its place when the room was entered): fire until it is frozen
    (want) or for maxf frames. Its HP held if hp. A missile is fired from 8 px: 00-09's enemy hovers beside a
    staircase, and a missile made 60 px away is made inside the stairs and bursts there (measured; the beam's
    smaller box passes)."""
    xy = home
    for _ in range(2):
        hold_it(t, ent, xy)
        t.run(1)
    b = a_box(t, ent)
    mid = (b[1] + b[3]) // 2
    hx, face = (b[0] - dist, 0x10) if b[0] > 110 else (b[2] + dist, 0x20)
    for f in range(maxf):
        hold_her(t, hx, mid + 21, face)
        if t.read(ent, 32) != stub:                    # held where it stood while it can move (a probe)
            hold_it(t, ent, xy)
        if hp is not None:
            t.write(ent + 0x34, 16, hp)
        t.cmd(("keys " + keys) if f % 8 == 0 else ("keys R" if "R" in keys else "keys none"))
        t.run(1)
        if want and t.read(ent, 32) == stub:
            t.cmd("keys none")
            return f
    t.cmd("keys none")
    return None


def castle(img, info, out, P):
    stub = unit_symbol(info, "samus", "sm_frozen_update")
    t = T.Tracer(img, os.path.join(out, "tmp-C"), timeout=60)
    p = AP.Play(t, P)
    res = {"stub": "0x%08X" % stub}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "C: New as SAMUS")
        W.ride_in(p, P, "C: New")
        W.step_off_and_board(p, 0, P, "C: board")
        W.elevator_to_castle(p, P, "C: elevator -> 00-04")
        enter(p, t, *ROOM_E)
        res["kit"] = {"beams": t.read(SB + 0x1310 + 0x0A, 8), "weapons": t.read(SB + 0x1310 + 0x0B, 8)}
        slot, ent = the_enemy(t)
        res["slot"] = slot
        if ent is None:
            P.append("C: no enemy with a box of its own in %02d-%02d" % ROOM_E)
            return res
        own_update = t.read(ent, 32)
        home = room_xy(t, ent)
        res["its update"] = "0x%08X" % own_update
        res["its own row"] = t.read(ent + 0x2C, 8) & 15
        res["box"] = a_box(t, ent)
        res["id"] = t.read(ent + 0x36, 8)
        # contact unfrozen: her in its box
        res["contact unfrozen"] = c_contact(t, ent, stub)
        t.run(60)
        res["froze after"] = c_fire(t, ent, stub, "B", 999, home)
        b = a_box(t, ent)
        hx = b[0] - 60 if b[0] > 110 else b[2] + 60
        trace = []
        for f in range(TRACE):
            hold_her(t, hx, b[3] + 1, 0x10)
            t.run(1)
            d = t.mem(ent, 0x84)
            trace.append([int.from_bytes(d[0:4], "little") == stub, (d[0x5A] >> 3) & 15,
                          s16(d[0x42] | d[0x43] << 8) + t.read(CAM_X, 16), s16(d[0x46] | d[0x47] << 8) + t.read(CAM_Y, 16)])
            if f == 30:
                res["row 14"] = list(t.mem(PAL_OBJ + ROW_FROZEN_ARIA * 32, 32))
                res["rows drawn while frozen"] = sorted({(a2 >> 12) for a2 in oam_attr2(t)})
                t.shot(os.path.join(out, "castle-frozen.png"))
        res["trace"] = trace
        res["update after"] = "0x%08X" % t.read(ent, 32)
        res["row after"] = (t.read(ent + 0x5A, 8) >> 3) & 15
        # frozen again: contact, then a drop onto it
        t.run(30)
        res["froze again after"] = c_fire(t, ent, stub, "B", 999, home)
        t.run(12)
        res["contact frozen"] = c_contact(t, ent, stub)
        res["drop"] = c_drop(t, ent, stub)
        t.shot(os.path.join(out, "castle-standing.png"))
        res["side"] = c_side(t, ent, stub)
        # the 1 HP rules
        for _ in range(600):
            if t.read(ent, 32) != stub:
                break
            t.run(1)
        t.run(30)
        t.write(SB + 0x1310 + 4, 16, 50)
        got = c_fire(t, ent, stub, "R+B", 1, home, dist=8)
        res["missile at 1 HP"] = {"froze after": got, "hp": s16(t.read(ent + 0x34, 16)),
                                  "frozen": t.read(ent, 32) == stub}
        res["beam on it frozen at 1 HP"] = c_kill(t, ent, stub, own_update)
        res["fz"] = fz(t)
        # the charged diffusion missile: a fresh room, the same enemy
        enter(p, t, *ROOM_E)
        slot, ent = the_enemy(t)
        res["charged diffusion"] = c_burst(t, ent, stub) if ent else None
        # not an enemy: 00-35's breakable wall, which her hit pass also reaches (before the boss: leaving his room
        # by a room request mid-fight leaves Aria's boss-fight bit set, and nothing freezes while it is)
        res["wall"] = c_wall(p, t, stub)
        # the boss
        enter(p, t, *ROOM_BOSS)
        res["boss"] = c_boss(t, stub)
        res["fz end"] = fz(t)
    finally:
        t.close()
    return res


def oam_attr2(t):
    d = t.mem(0x07000000, 0x400)
    return [d[i * 8 + 4] | d[i * 8 + 5] << 8 for i in range(128) if (d[i * 8 + 1] & 3) != 2]


def c_contact(t, ent, stub, n=40):
    b = a_box(t, ent)
    xy = room_xy(t, ent)
    t.write(SB + 0x1310, 16, 900)
    e0, falls = 900, 0
    for f in range(n):
        hold_her(t, (b[0] + b[2]) // 2, b[3], 0x10)
        if t.read(ent, 32) != stub:
            hold_it(t, ent, xy)
        t.run(1)
        e = t.read(SB + 0x1310, 16)
        falls += e < e0
        e0 = e
    t.write(SB + 0x1310, 16, 900)
    return falls


def c_drop(t, ent, stub):
    b = a_box(t, ent)
    cx = (b[0] + b[2]) // 2
    for _ in range(4):
        hold_her(t, cx, b[1] - 12, 0x10)
        t.run(1)
    ys = []
    for f in range(40):
        t.run(1)
        ys.append(t.read(SB + 0x1244 + 0x18, 16) / 4.0)
    return {"box": b, "frozen then": t.read(ent, 32) == stub, "her feet": ys[-1],
            "on the ground": t.read(SB + 0x1244 + 0x20, 8) == 0, "last ten": ys[-10:]}


def c_side(t, ent, stub):
    """The same as st_side, against the frozen enemy's own box: her centre 2 px right of its right edge (the
    boundary after its last pixel), her feet 4 px above its bottom (00-09's enemy hovers), held two frames, then one
    frame of her own. Its left side is no test there: the staircase is where she would be put, and Fusion's rule
    puts her nowhere then."""
    if t.read(ent, 32) != stub:
        return {"not frozen": True}
    b = a_box(t, ent)
    edge = b[2] + 1
    for _ in range(2):
        hold_her(t, edge + 2, b[3] - 4, 0x20)
        t.run(1)
    t.run(1)
    return {"her x less its right (px)": t.read(SB + 0x1244 + 0x16, 16) / 4.0 - 64 - edge,
            "frozen": t.read(ent, 32) == stub}


def c_kill(t, ent, stub, own_update):
    if t.read(ent, 32) != stub:
        return {"not frozen": True}
    t.run(12)
    t.write(ent + 0x34, 16, 1)
    b = a_box(t, ent)
    mid = (b[1] + b[3]) // 2
    hx, face = (b[0] - 60, 0x10) if b[0] > 110 else (b[2] + 60, 0x20)
    back = None
    for f in range(120):
        hold_her(t, hx, mid + 21, face)
        t.write(ent + 0x34, 16, 1) if t.read(ent, 32) == stub else None
        t.cmd("keys B" if f % 8 == 0 else "keys none")
        t.run(1)
        if t.read(ent, 32) != stub:
            back = f
            break
    t.cmd("keys none")
    hp = s16(t.read(ent + 0x34, 16))
    upd = t.read(ent, 32)
    t.run(90)
    return {"update back after": back, "hp then": hp, "update then": "0x%08X" % upd,
            "own update then": upd == own_update, "90 frames on, the slot": "0x%08X" % t.read(ent, 32)}


def c_burst(t, ent, stub):
    b = a_box(t, ent)
    mid = (b[1] + b[3]) // 2
    hx, face = (b[0] - 16, 0x10) if b[0] > 110 else (b[2] + 16, 0x20)   # clear of its contact, which would
    bursts0 = fz(t)["bursts"]                                              # hurt her and lose the charge
    t.write(SB + 0x1310 + 4, 16, 50)
    xy = room_xy(t, ent)

    def hold():
        if t.read(ent, 32) and t.read(ent, 32) != stub:
            hold_it(t, ent, xy)
        t.write(ent + 0x34, 16, 999)
    for f in range(150):
        hold_her(t, hx, mid + 21, face)
        hold()
        t.cmd("keys R")
        t.run(1)
    t.cmd("keys R+B")
    t.run(2)
    t.cmd("keys none")
    most, types = 0, set()
    for f in range(90):
        hold_her(t, hx, mid + 21, face)
        hold()
        t.run(1)
        pr = her_projectiles(t, SB)
        types |= set(pr)
        most = max(most, pr.count(18))
    return {"projectile types seen": sorted(types), "flakes at most": most, "bursts by a hit": fz(t)["bursts"] - bursts0,
            "fz": fz(t)}


def c_boss(t, stub):
    for e in range(0x1B, 0x49):
        ent = P0 + e * 0x84
        if t.read(ent, 32) and s16(t.read(ent + 0x34, 16)) > 0 and t.read(ent + 0x36, 8) == 0x21 \
                and t.read(ent + 0x30, 16):
            break
    else:
        return None
    hp0 = s16(t.read(ent + 0x34, 16))
    r0 = fz(t)["refused"]
    frozen = 0
    b = a_box(t, ent)
    mid = (b[1] + b[3]) // 2
    hx, face = (b[0] - 60, 0x10) if b[0] > 110 else (b[2] + 60, 0x20)
    for f in range(150):
        hold_her(t, hx, mid + 21, face)
        t.write(SB + 0x1310, 16, 900)
        t.cmd("keys B" if f % 8 == 0 else "keys none")
        t.run(1)
        frozen += t.read(ent, 32) == stub
    t.cmd("keys none")
    return {"slot": e, "hp before": hp0, "hp after": s16(t.read(ent + 0x34, 16)), "frames frozen": frozen,
            "refusals": fz(t)["refused"] - r0}


def c_wall(p, t, stub):
    """00-35's breakable wall (special object 8, HP 3; samus_walls.py): her beam, fired at it from where that check
    stands her, for 240 frames. A wall is not a sprite and Fusion freezes none; Aria's own rule (samus-walls) is
    that it loses a HP a hit and breaks."""
    from . import samus_walls as SW
    import layout
    delta = layout.load().aria_delta
    SW.to_room(p, t, True)
    slot, wall = SW.find_wall(t, delta)
    if wall is None:
        return None
    hp0, frozen = t.read(wall + 0x34, 16), 0
    for k in range(240):
        t.keys("LEFT+B" if k % 8 < 2 else "LEFT")
        t.run(1)
        if not t.read(wall, 32):
            break
        frozen += t.read(wall, 32) == stub
    t.keys("none")
    return {"slot": slot, "hp before": hp0, "frames frozen": frozen, "gone": t.read(wall, 32) == 0}


# ---------------------------------------------------------------- the judgment

def runs(trace, pred):
    return [i for i, r in enumerate(trace) if pred(r)]


def samus_freeze(check="samus-freeze-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_FREEZE_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    defines = {"none": "SM_MUT_NO_FREEZE", "solid": "SM_MUT_FROZEN_NOT_SOLID", "point": "SM_MUT_FROZEN_POINT",
               "save": "SM_MUT_NO_SAVE", "bosses": "SM_MUT_FREEZE_BOSSES", "top": "SM_MUT_FROZEN_TOP_ONLY",
               "anything": "SM_MUT_FREEZE_ANYTHING"}.get(mut)
    if defines:
        opts["defines"] = {defines: 1}
    img, info = C.build_variant("freeze-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                                front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    s = station(img, out, P)
    c = castle(img, info, out, P)
    res["S"], res["C"] = s, c
    # the station: the yardstick holds
    st = s.get("trace") or []
    want(s.get("froze after") is not None and st and st[0][0],
         "S: her beam never froze Fusion's own Hornoad (%r), so there is no yardstick", s.get("froze after"))
    s_frozen = runs(st, lambda r: r[0] != 0)
    s_frames = (s_frozen[-1] + 1) if s_frozen else 0
    want(s_frozen and s_frames < TRACE and len(s_frozen) == s_frames,
         "S: Fusion's Hornoad was not frozen for one unbroken stretch that ended within %d frames: %r",
         TRACE, s_frozen[:3] + s_frozen[-3:])
    s_own = st[s_frames][1] if s_frames < len(st) else None
    s_flicker = runs(st[:s_frames], lambda r: r[1] == "O")
    s_flick = [i for i in s_flicker if i > 60]
    res["fusion"] = {"frozen frames": s_frames, "its own row": s_own, "flicker from": s_flick[:1],
                     "own-row frames in the flicker": len(s_flick)}
    want(len(s_flick) > 10, "S: Fusion's frozen Hornoad did not flicker before thawing: %r", s_flicker[-12:])
    want(ROW_FROZEN_FUSION in (s.get("rows drawn while frozen") or []),
         "S: Fusion drew nothing with its frozen row 7 while the Hornoad was frozen: %r", s.get("rows drawn while frozen"))
    # the castle: frozen as long, flickering as long
    ct = c.get("trace") or []
    want(c.get("froze after") is not None and ct and ct[0][0],
         "C: her beam never froze 00-09's enemy (after %r frames of fire; the unit's record %r)",
         c.get("froze after"), (c.get("fz") or {}))
    c_frozen = runs(ct, lambda r: r[0])
    c_frames = (c_frozen[-1] + 1) if c_frozen else 0
    want(c_frozen and len(c_frozen) == c_frames and c_frames < TRACE,
         "C: it was not frozen for one unbroken stretch that ended within %d frames: %r", TRACE,
         c_frozen[:3] + c_frozen[-3:])
    want(abs(c_frames - s_frames) <= 4,
         "C: it stayed frozen %d frames where Fusion's Hornoad stayed frozen %d", c_frames, s_frames)
    c_flick = [i for i in runs(ct[:c_frames], lambda r: r[1] == c.get("its own row")) if i > 60]
    want(abs(len(c_flick) - len(s_flick)) <= 2 and c_flick[:1] and s_flick[:1]
         and abs((c_frames - c_flick[0]) - (s_frames - s_flick[0])) <= 2,
         "C: its last stretch flickered for %d frames from %d frames before the thaw; Fusion's for %d from %d",
         len(c_flick), c_frames - (c_flick[0] if c_flick else 0), len(s_flick),
         s_frames - (s_flick[0] if s_flick else 0))
    want(c_frames < len(ct) and not ct[c_frames][0] and ct[c_frames][1] == c.get("its own row")
         and c.get("update after") == c.get("its update"),
         "C: after the thaw it is not itself again (stub %r, row %r of its own %r, update %r of its own %r)",
         ct[c_frames][0] if c_frames < len(ct) else None, ct[c_frames][1] if c_frames < len(ct) else None,
         c.get("its own row"), c.get("update after"), c.get("its update"))
    want(len({(r[2], r[3]) for r in ct[:c_frames]}) == 1,
         "C: it moved while frozen: %r", sorted({(r[2], r[3]) for r in ct[:c_frames]})[:6])
    want(s.get("row 7") and c.get("row 14") == s.get("row 7"),
         "C: Aria's row 14 does not hold Fusion's frozen row: %r against Fusion's own row 7 %r",
         c.get("row 14"), s.get("row 7"))
    want(ROW_FROZEN_ARIA in (c.get("rows drawn while frozen") or []),
         "C: nothing was drawn with row 14 while it was frozen: %r", c.get("rows drawn while frozen"))
    # contact
    want(c.get("contact unfrozen", 0) > 0,
         "C: her contact with it unfrozen took nothing (%r), so the frozen probe proves nothing", c.get("contact unfrozen"))
    want(c.get("contact frozen") == 0, "C: her contact with it frozen took her energy on %r frames",
         c.get("contact frozen"))
    # standing
    d = c.get("drop") or {}
    want(d.get("frozen then") and d.get("on the ground") and d.get("box")
         and abs(d.get("her feet", 0) + 0.25 - d["box"][1]) <= 1,
         "C: dropped onto it frozen, she did not come to rest on its top: %r", d)
    # its side, against Fusion's
    ss, cs = s.get("side") or {}, c.get("side") or {}
    want(ss.get("frozen") and ss.get("her x less its right (px)") is not None and ss["her x less its right (px)"] > 2,
         "S: Fusion did not put her against its frozen Hornoad's side: %r", ss)
    want(cs.get("frozen") and cs.get("her x less its right (px)") is not None
         and abs(cs["her x less its right (px)"] - ss.get("her x less its right (px)", 99)) <= 0.5,
         "C: set against the frozen enemy's side she was left at %r px from its right edge; Fusion puts her at %r",
         cs.get("her x less its right (px)"), ss.get("her x less its right (px)"))
    # the 1 HP rules, against Fusion's
    sm, cm = s.get("missile at 1 HP") or {}, c.get("missile at 1 HP") or {}
    want(sm.get("froze after") is not None and sm.get("health") == 1,
         "S: Fusion's own ice missile on its Hornoad at 1 HP did not leave it at 1, frozen: %r", sm)
    want(cm.get("froze after") is not None and cm.get("hp") == 1 and cm.get("frozen"),
         "C: her ice missile on it at 1 HP did not leave it at 1, frozen (Fusion's rule, %r): %r", sm, cm)
    sk, ck = s.get("beam on it frozen at 1 HP") or {}, c.get("beam on it frozen at 1 HP") or {}
    want(sk.get("dead after") is not None, "S: Fusion's frozen Hornoad at 1 HP survived her beam: %r", sk)
    want(ck.get("update back after") is not None and ck.get("hp then", 1) <= 0 and ck.get("own update then"),
         "C: her beam on it frozen at 1 HP did not kill it and give it back its own update: %r", ck)
    # the burst
    sb, cb = s.get("charged diffusion") or {}, c.get("charged diffusion") or {}
    want(sb.get("flakes at most") == 4, "S: Fusion's charged diffusion missile on its Hornoad made %r flakes",
         sb.get("flakes at most"))
    want(cb.get("bursts by a hit"),
         "C: her charged diffusion missile did not burst on the enemy (it burst on something else, or not at all): %r",
         cb)
    want(cb.get("flakes at most") == sb.get("flakes at most"),
         "C: her charged diffusion missile on it made %r flakes; Fusion's made %r", cb.get("flakes at most"),
         sb.get("flakes at most"))
    # the boss
    bo = c.get("boss") or {}
    want(bo and bo.get("hp after", 0) < bo.get("hp before", 0),
         "C: her beam did not reach Creaking Skull in %02d-%02d, so it proves nothing: %r", ROOM_BOSS[0], ROOM_BOSS[1], bo)
    want(bo and bo.get("frames frozen") == 0,
         "C: Creaking Skull's boss form froze (%r frames); no Fusion boss can be frozen", bo.get("frames frozen"))
    wa = c.get("wall") or {}
    want(wa and wa.get("frames frozen") == 0 and wa.get("gone"),
         "C: 00-35's breakable wall, not an enemy, was frozen for %r frames of her beam or did not break: %r",
         wa.get("frames frozen"), wa)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-freeze-mars-demo": samus_freeze}
