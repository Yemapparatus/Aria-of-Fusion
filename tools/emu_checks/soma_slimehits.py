"""How often the Slime hits the same enemy, as Aria's (docs/design/m8-soma-engine-r3.md 3; the lead, 2026-11-18: "Slime
only seems to deal damage once, it should be able to hit again on a ricochet").

Aria's rule (cvaos, read): an enemy that a red soul (attack kind 5) meets puts the kind in its own hit list with a wait
of EwramData +0x1307D + 1 frames (sub_08041864), which the Slime's throw sets to 15 (SkillSlimeUse:
sub_08042A54(1, 0xF)); while the kind is in the list nothing of that kind hits the enemy again (sub_08042088), and the
wait counts down after the enemy's every update (sub_080426B0). A bounce changes nothing; the time does.

One tracer session on one image (front end with the hero question, both hero units, the test unit hero-probe):
  A  The castle (the reference): a room request to 00-03 (zombies), the Slime given and equipped, MP 400, the nearest
     zombie on the screen faced, UP+B; on every frame the Slime's place is written onto the zombie's and the zombie's HP
     held at 999 (so that the Slime stays on it and it never dies). The frames on which its HP fell: at least 6 hits,
     every one 16 frames after the one before (as tools/spikes/soma-mode/soul_door.py measured).
  H  The station, held: Sector 1's tube room, a Hornoad made beside him and held in place (health 999, its touch kept
     off him), the Slime thrown and its place written onto the Hornoad's middle on every frame. The frames on which its
     health fell: as many hits as the castle's in the same number of frames from the first, every gap the castle's.
  R  The station, a ricochet, nothing written to the Slime: a wall of solid blocks put in the tube's clipdata in RAM
     7 blocks ahead of him (so that the far hatch, which a Slime opens, is not reached and both throws meet the same
     room); the Slime's flight recorded once with no sprite near (R0, the unit's frame counter set before the throw so
     that its random angle is the same); two of its places at least 20 frames apart, within 5 px of each other, with
     the Slime 30 px or more away in between (it turned back at the wall); the same throw again (R1) with the
     Hornoad's middle held between those two places: it is hit on both passes, no two hits under 16 frames apart.

Round 4 (docs/design/m8-soma-engine-r4.md 1 and 2):
  E  The Slime's end, Aria's (E14): the castle, a Slime thrown free in 00-03 (nothing written to it), its screen place
     every frame until it goes: it goes on the first step that takes its middle more than 64 px outside the screen
     (cvaos sub_0806D128(e, 6), read: x under -64 or over 304, y under -64 or over 224), its last place within one
     step (3 px) of that bound, before its 256 frames. The station: the tube room, the Slime thrown free with him
     standing still (Fusion's camera, gBg1XPosition and gBg1YPosition, still): the same, by his screen, and its last
     place more than 64 px from the room's edge (the old end, at the room's edge, would let it fly on unseen).
  P  The spear's re-hits, Aria's (E15): the castle, the Winged Skeleton's spear thrown at a zombie of 00-03 and the
     zombie's place written each frame onto the spear's hit entity (cvaos sub_08025F70; HP held at 999), RIGHT held
     after the throw so that the stuck spear stays on the screen (Aria leaves enemies off the screen out of the hits):
     a hit every 21 frames (its wait, sub_08042A54(1, 0x14), read, plus one), one of them while the spear stands stuck.
     The station: the tube room, the spear thrown (combat.c's red soul byte set to it) and a Hornoad's middle held on
     the spear's middle every frame (health 999): hits at the castle's gaps, as many in the same span, one while it
     stands stuck (struct Spear +0 is 2).

soma-slimehits (vanilla Fusion base), soma-slimehits-mars-demo (the MARS demo base; skipped without it).
Mutations (SOMA_SLIMEHITS_MUTATE, a build define of the unit; each must make the check fail):
  once   SC_MUT_SLIME_ONCE: one hit a sprite a throw, as before.
  flash  SC_MUT_SLIME_FLASH: the sprite's hit flash (Fusion's 17 frames after a hit of more than 3) holds the Slime back
         as it holds his other attacks: a hit every 17 frames, not Aria's 16.
  edge   SC_MUT_SLIME_ROOM_EDGE: the Slime ends only at the room's edge, as before round 4 (fails E).
  spear  SC_MUT_SPEAR_ONCE: the spear meets a sprite once a throw and not while stuck, as before round 4 (fails P).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import math
import os

from . import _common as C
from . import frontend_common as F
from . import soma_visitor as V
from .soma_life import Play, SPRITES, SOMA_HP, F_X, F_Y
from .soma_exp import C_spawn, TUBE_ROOM, HORNOAD
from .crossing_progress import aria_room_request
import layout

ENT, SLOT, NSLOT = 0x020004E4, 0x84, 0xE0
A_MODE = 0x02000064
PB = V.ARIA_PLAYER
A_MP = PB + 0x20
SLIME, SLIME_BYTE = 31, 32
SKILL_SLIME = 0x0802CFC4          # vanilla (cvaos asm code_080211F0.s)
CMB = 0x03006200                  # combat.c struct Cmb: +0x28 the six thrown souls (0x18 each: +0 on, +4 x, +8 y)
S_MP, S_FRAMES = 0x03006032, 0x0300601C
TRAIL = 0x03006398
CLIP = (0x0300009C, 0x030000A0)   # gBackgroundsData.pClipDecomp, .clipdataWidth (as soma-slime)
SOLID_CLIP = 0x10                 # mf include/constants/clipdata.h CLIPDATA_SOLID
SL_ON = 3
FRAMES = 130
MUTATIONS = {"once": "SC_MUT_SLIME_ONCE", "flash": "SC_MUT_SLIME_FLASH", "edge": "SC_MUT_SLIME_ROOM_EDGE",
             "spear": "SC_MUT_SPEAR_ONCE"}
SPEAR_HIT = 0x08025F70            # vanilla: the spear's hit entity (cvaos asm code_080211F0.s)
BG1 = (0x03001228, 0x0300122A)    # Fusion's gBg1XPosition, gBg1YPosition (sub-pixels)
ROOM_WH = (0x030000A0, 0x030000A2)  # gBackgroundsData.clipdataWidth, clipdataHeight (blocks)
SL_OFF = 64
WIDE_ROOM = 0x0002                # arrival 2: md-docking-hall, Main Deck room 3
SP_GAP = 21


def s32(b, o):
    return int.from_bytes(b[o:o + 4], "little", signed=True)


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


def castle(p, want):
    t = p.t
    r = {}
    aria_room_request(t, 0, 3, 300, 159)
    t.run(30)
    for _ in range(300):
        t.run(2)
        if t.read(A_MODE, 8) == 1:
            break
    t.run(40)
    t.write(PB + 0xC0 + SLIME_BYTE - 1, 8, 1)
    t.write(PB + 0x0D, 8, SLIME_BYTE)
    t.write(A_MP + 4, 16, 400)
    t.write(A_MP, 16, 400)
    t.run(3)
    me = bytes(t.mem(ENT, SLOT))
    mx, my, left = s32(me, 0x40) >> 16, s32(me, 0x44) >> 16, bool(me[0x58] & 0x40)
    m = bytes(t.mem(ENT, NSLOT * SLOT))
    cands = []
    for i in range(1, 0x49):
        b = m[i * SLOT:(i + 1) * SLOT]
        hp = int.from_bytes(b[0x34:0x36], "little", signed=True)
        x, y = s32(b, 0x40) >> 16, s32(b, 0x44) >> 16
        if int.from_bytes(b[0:4], "little") and hp > 0 and b[0x70] not in (3, 5, 6, 9) and b[0x72] & 1 \
                and abs(y - my) < 64 and 0 <= x < 240:
            cands.append((abs(x - mx), i, x))
    want(cands, "A: no zombie on the screen in 00-03")
    if not cands:
        return r
    _, tg, tx = min(cands)
    r["target"] = tg
    if (tx < mx) != left:
        t.keys("RIGHT" if left else "LEFT")
        t.run(1)
        t.keys("none")
        t.run(6)
    before = {i for i in range(1, NSLOT) if t.read(ENT + i * SLOT, 32)}
    fn = layout.load().to_combined("aria", SKILL_SLIME) | 1
    slime, hits = None, []
    t.keys("UP+B")
    for f in range(1, FRAMES + 1):
        if f == 4:
            t.keys("none")
        tb = bytes(t.mem(ENT + tg * SLOT, SLOT))
        if slime is not None:
            t.write(ENT + slime * SLOT + 0x40, 32, s32(tb, 0x40) & 0xFFFFFFFF)
            t.write(ENT + slime * SLOT + 0x44, 32, (s32(tb, 0x44) - (12 << 16)) & 0xFFFFFFFF)
        t.write(ENT + tg * SLOT + 0x34, 16, 999)
        t.run(1)
        if slime is None:
            slime = next((i for i in range(1, 0x49) if i not in before and t.read(ENT + i * SLOT, 32) == fn), None)
        hp = t.read(ENT + tg * SLOT + 0x34, 16)
        if hp < 999:
            hits.append((f, 999 - hp))
    t.keys("none")
    r.update(slime=slime, hits=hits)
    return r


def station(p, block, want):
    t = p.t
    r = {}
    b = bytearray(block)
    b[0x0D] = SLIME_BYTE
    b[0xC0 + SLIME // 2] |= 1 << (4 * (SLIME & 1))
    want(p.put_record(bytes(b), 300, 400) is not None, "the probe could not write his record")
    # ---- E: the Slime's end, in the Main Deck's docking hall (the tube room is 304 px wide: a Slime never gets 64 px
    #      off the screen there), thrown free while he stands still where he arrives
    aid = p.exit_to(WIDE_ROOM)
    want(aid == WIDE_ROOM and p.fusion_lit(), "E: no arrival in the docking hall (%r)", aid)
    t.run(30)
    r["E"] = station_end(p, want, t.read(F_X, 16), t.read(F_Y, 16))
    aid = p.exit_to(TUBE_ROOM)
    want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in the tube room (%r)", aid)
    t.keys("RIGHT")
    t.run(8)
    t.keys("none")
    t.run(20)
    x, y = t.read(F_X, 16), t.read(F_Y, 16)

    def clear():
        for k in range(6):
            t.write(CMB + 0x28 + 0x18 * k, 8, 0)
        t.write(TRAIL, 16, 0)
        t.run(30)

    def hornoad(px, py):
        """A Hornoad whose hitbox middle is held at (px, py), Fusion units; returns its slot or None."""
        s = C_spawn(t, HORNOAD, py, px)
        if s is None:
            return None
        a = SPRITES + s * 0x38
        for _ in range(4):
            t.write(a + 0x26, 8, 8)
            t.run(1)
        return s

    def hold(s, px, py):
        a = SPRITES + s * 0x38
        hb = bytes(t.mem(a, 0x38))
        top, bot, lft, rgt = (int.from_bytes(hb[o:o + 2], "little", signed=True) for o in (0x0A, 0x0C, 0x0E, 0x10))
        t.write(a + 4, 16, (px - (lft + rgt) // 2) & 0xFFFF)
        t.write(a + 2, 16, (py - (top + bot) // 2) & 0xFFFF)
        t.write(a + 0x14, 16, 999)
        t.write(a + 0x26, 8, 8)
        t.write(SOMA_HP, 16, 300)

    def slime_slot():
        c = bytes(t.mem(CMB + 0x28, 6 * 0x18))
        return next((k for k in range(6) if c[k * 0x18] == SL_ON), None)

    def throw(pin):
        t.write(S_MP, 16, 400)
        t.write(S_FRAMES, 16, pin)
        t.keys("UP+B")
        t.run(1)
        t.keys("none")

    # ---- P: the spear's re-hits on a Hornoad held on it
    r["P"] = station_spear(p, want, x, y, hornoad, hold)
    clear()

    # ---- H: held on the Hornoad
    hx, hy = x + 40 * 4, y - 20 * 4
    s = hornoad(hx, hy)
    want(s is not None, "H: no free sprite slot for the Hornoad")
    if s is None:
        return r
    a = SPRITES + s * 0x38
    hits = []
    throw(0x1234)
    for f in range(1, FRAMES + 1):
        hold(s, hx, hy)
        k = slime_slot()
        if k is not None:
            o = CMB + 0x28 + 0x18 * k
            t.write(o + 4, 32, (hx << 8) & 0xFFFFFFFF)
            t.write(o + 8, 32, (hy << 8) & 0xFFFFFFFF)
        t.run(1)
        h = t.read(a + 0x14, 16)
        if h < 999:
            hits.append((f, 999 - h))
    r["H"] = {"hits": hits, "slot": s}
    t.shot(os.path.join(p.out, "H-held.png"))
    t.write(a, 16, 0)                       # the Hornoad gone
    clear()

    # ---- R0: the flight alone, between him and a wall of solid blocks put in the room's clipdata in RAM 7 blocks ahead
    #      (clip value 0x10, mf CLIPDATA_SOLID), so that the tube's far hatch, which a Slime opens, is never reached and
    #      both throws meet the same room
    bx, by = (x // 4) // 16 + 7, (y // 4 - 1) // 16
    for yy in range(by - 5, by + 1):
        t.write(clip_addr(t, bx, yy), 16, SOLID_CLIP)
    r["wall"] = (bx, by - 5, by)
    track = []
    throw(0x2345)
    for f in range(1, 200):
        t.run(1)
        k = slime_slot()
        if k is None:
            break
        c = bytes(t.mem(CMB + 0x28 + 0x18 * k, 0x18))
        track.append((s32(c, 4) >> 8, s32(c, 8) >> 8))       # Fusion units
    clear()
    pick = None
    for i in range(10, len(track)):
        for j in range(i + 20, len(track)):
            if abs(track[i][0] - track[j][0]) <= 5 * 4 and abs(track[i][1] - track[j][1]) <= 5 * 4 and max(
                    math.dist(track[i], track[q]) for q in range(i, j)) >= 30 * 4:
                pick = (i, j)
                break
        if pick:
            break
    steps = [(i, track[i][0] - track[i - 1][0]) for i in range(1, len(track)) if track[i][0] != track[i - 1][0]]
    turned = [i for (_, a), (i, b) in zip(steps, steps[1:]) if a * b < 0]
    r["R0"] = {"frames": len(track), "pick": pick, "turned_at": turned[:4], "track": track,
               "him": (t.read(F_X, 16), t.read(F_Y, 16))}
    want(turned, "R: the Slime never turned back at the wall (its flight %d frames)", len(track))
    want(pick, "R: no place the Slime passes twice (its flight %d frames)", len(track))
    if not pick:
        return r
    # ---- R1: the same flight, the Hornoad's middle between the two passes
    px, py = (track[pick[0]][0] + track[pick[1]][0]) // 2, (track[pick[0]][1] + track[pick[1]][1]) // 2
    s = hornoad(px, py)
    want(s is not None, "R: no free sprite slot for the Hornoad")
    if s is None:
        return r
    a = SPRITES + s * 0x38
    hits, track1 = [], []
    hold(s, px, py)
    throw(0x2345)
    for f in range(1, len(track) + 1):
        hold(s, px, py)
        t.run(1)
        k = slime_slot()
        if k is not None:
            c = bytes(t.mem(CMB + 0x28 + 0x18 * k, 0x18))
            track1.append((s32(c, 4) >> 8, s32(c, 8) >> 8))
        h = t.read(a + 0x14, 16)
        if h < 999:
            hits.append((f, 999 - h))
    r["R1"] = {"hits": hits, "same_flight": track1[:len(track)] == track[:len(track1)], "track": track1,
               "him": (t.read(F_X, 16), t.read(F_Y, 16))}
    t.write(a, 16, 0)
    clear()
    return r


def castle_room(t):
    aria_room_request(t, 0, 3, 300, 159)
    t.run(30)
    for _ in range(300):
        t.run(2)
        if t.read(A_MODE, 8) == 1:
            break
    t.run(40)
    t.write(A_MP + 4, 16, 400)
    t.write(A_MP, 16, 400)


def castle_end(p, want):
    """E, the castle: a Slime thrown free; its screen place each frame until it is gone."""
    t = p.t
    castle_room(t)
    t.write(PB + 0xC0 + SLIME_BYTE - 1, 8, 1)
    t.write(PB + 0x0D, 8, SLIME_BYTE)
    t.run(3)
    me = bytes(t.mem(ENT, SLOT))
    if me[0x58] & 0x40:                     # face right: 00-03 runs on to the right
        t.keys("RIGHT")
        t.run(1)
        t.keys("none")
        t.run(6)
    before = {i for i in range(1, NSLOT) if t.read(ENT + i * SLOT, 32)}
    fn = layout.load().to_combined("aria", SKILL_SLIME) | 1
    slime, track = None, []
    t.keys("UP+B")
    for f in range(1, 300):
        if f == 4:
            t.keys("none")
        t.run(1)
        if slime is None:
            slime = next((i for i in range(1, 0x49) if i not in before and t.read(ENT + i * SLOT, 32) == fn), None)
            continue
        b = bytes(t.mem(ENT + slime * SLOT, 0x48))
        if int.from_bytes(b[0:4], "little") != fn:
            break
        track.append((f, s32(b, 0x40) >> 16, s32(b, 0x44) >> 16))
    want(slime is not None and track, "E: no Slime thrown in the castle")
    return {"track": track, "frames": len(track)}


def castle_spear(p, want):
    """P, the castle: a zombie of 00-03 kept in the spear's hit entity; the frames its HP fell."""
    t = p.t
    castle_room(t)
    t.write(PB + 0xC0, 8, t.read(PB + 0xC0, 8) | 1)
    t.write(PB + 0x0D, 8, 1)
    t.run(3)
    me = bytes(t.mem(ENT, SLOT))
    mx, my, left = s32(me, 0x40) >> 16, s32(me, 0x44) >> 16, bool(me[0x58] & 0x40)
    m = bytes(t.mem(ENT, NSLOT * SLOT))
    cands = []
    for i in range(1, 0x49):
        b = m[i * SLOT:(i + 1) * SLOT]
        hp = int.from_bytes(b[0x34:0x36], "little", signed=True)
        x, y = s32(b, 0x40) >> 16, s32(b, 0x44) >> 16
        if int.from_bytes(b[0:4], "little") and hp > 0 and b[0x70] not in (3, 5, 6, 9) and b[0x72] & 1 \
                and abs(y - my) < 64 and 0 <= x < 240:
            cands.append((abs(x - mx), i, x))
    want(cands, "P: no zombie on the screen in 00-03")
    if not cands:
        return {}
    _, tg, tx = min(cands)
    right = tx >= mx
    if right == left:
        t.keys("RIGHT" if right else "LEFT")
        t.run(1)
        t.keys("none")
        t.run(6)
    before = {i for i in range(1, NSLOT) if t.read(ENT + i * SLOT, 32)}
    fn = layout.load().to_combined("aria", SPEAR_HIT) | 1
    src, hits, stuck, life = None, [], None, 0
    t.keys("UP+B")
    for f in range(1, 100):
        if f == 4:
            t.keys("none")
        if f == 24:
            t.keys("RIGHT" if right else "LEFT")    # the camera follows him: the stuck spear stays on the screen
        if f == 84:
            t.keys("none")
        if src is not None and t.read(ENT + src * SLOT, 32) == fn:
            sb = bytes(t.mem(ENT + src * SLOT, 0x48))
            t.write(ENT + tg * SLOT + 0x40, 32, s32(sb, 0x40) & 0xFFFFFFFF)
            t.write(ENT + tg * SLOT + 0x44, 32, (s32(sb, 0x44) + (12 << 16)) & 0xFFFFFFFF)
        t.write(ENT + tg * SLOT + 0x34, 16, 999)
        prev = bytes(t.mem(ENT + src * SLOT, 0x48)) if src is not None else None
        t.run(1)
        if src is None:
            src = next((i for i in range(1, 0x49) if i not in before and t.read(ENT + i * SLOT, 32) == fn), None)
        elif t.read(ENT + src * SLOT, 32) == fn:
            life = f
            cur = bytes(t.mem(ENT + src * SLOT, 0x48))
            if stuck is None and prev is not None and f > 10 and abs((s32(cur, 0x44) - s32(prev, 0x44)) >> 16) == 0 \
                    and (s32(cur, 0x40) >> 16) - (s32(prev, 0x40) >> 16) in (0, -1, -2, 1, 2):
                stuck = f                   # the spear's tip no longer falls (the camera's walk moves it 1-2 px)
        if t.read(ENT + tg * SLOT + 0x34, 16) < 999:
            hits.append(f)
    t.keys("none")
    want(src is not None, "P: no spear thrown in the castle")
    return {"hits": hits, "stuck": stuck, "last": life, "target": tg}


def station_end(p, want, x, y):
    """E, the station: a Slime thrown free from where he stands; its screen place by Fusion's camera."""
    t = p.t
    t.write(S_MP, 16, 400)
    t.write(S_FRAMES, 16, 0x3456)
    track = []
    t.keys("UP+B")
    t.run(1)
    t.keys("none")
    for f in range(1, 300):
        t.run(1)
        c = bytes(t.mem(CMB + 0x28, 6 * 0x18))
        k = next((k for k in range(6) if c[k * 0x18] == SL_ON), None)
        if k is None:
            break
        sx, sy = s32(c, k * 0x18 + 4) >> 10, s32(c, k * 0x18 + 8) >> 10
        track.append((f, sx - (t.read(BG1[0], 16) >> 2), sy - (t.read(BG1[1], 16) >> 2), sx, sy))
    rw, rh = t.read(ROOM_WH[0], 16) * 16, t.read(ROOM_WH[1], 16) * 16
    want(track, "E: no Slime thrown on the station")
    return {"track": track, "frames": len(track), "room_px": (rw, rh), "him": (x, y)}


def station_spear(p, want, x, y, hornoad, hold):
    """P, the station: the spear thrown, a Hornoad's middle held on the spear's middle every frame."""
    t = p.t
    t.write(CMB + 5, 8, 1)                  # combat.c struct Cmb +5: the red soul, the Winged Skeleton's spear
    t.write(S_MP, 16, 400)
    s = hornoad(x + 60 * 4, y - 60 * 4)     # made out of the way, then held on the spear
    want(s is not None, "P: no free sprite slot for the Hornoad")
    if s is None:
        return {}
    a = SPRITES + s * 0x38
    hits, stuck, last = [], None, 0
    t.keys("UP+B")
    for f in range(1, 100):
        if f == 2:
            t.keys("none")
        c = bytes(t.mem(CMB + 0x28, 0x18))
        if c[0] in (1, 2):
            hold(s, s32(c, 4) >> 8, s32(c, 8) >> 8)
            if c[0] == 2 and stuck is None:
                stuck = f
            last = f
        else:
            hold(s, x + 60 * 4, y - 60 * 4)
        t.run(1)
        if t.read(a + 0x14, 16) < 999:
            hits.append(f)
    t.write(a, 16, 0)
    t.write(CMB + 5, 8, SLIME_BYTE)
    return {"hits": hits, "stuck": stuck, "last": last, "slot": s}


def session(img, out, want):
    p = Play(img, out, "tmp-h")
    p.out = out
    t = p.t
    res = {}
    try:
        p.new()
        p.wait_aria()
        block = bytes(t.mem(PB, 0x190))
        res["A"] = castle(p, want)
        res["AE"] = castle_end(p, want)
        res["AP"] = castle_spear(p, want)
        res.update(station(p, block, want))
    finally:
        t.close()
    return res


def judge(res, want):
    a = res.get("A", {}).get("hits", [])
    ga = [h2[0] - h1[0] for h1, h2 in zip(a, a[1:])]
    res["A_gaps"] = ga
    want(len(a) >= 6 and set(ga) == {16}, "A: the castle's zombie was hit on frames %r, not every 16 frames (the "
         "reference is not what the check was written for)", [h[0] for h in a])
    h = res.get("H", {}).get("hits", [])
    gh = [h2[0] - h1[0] for h1, h2 in zip(h, h[1:])]
    res["H_gaps"] = gh
    if a and h:
        na = len([f for f, _ in a if f - a[0][0] <= FRAMES - h[0][0]])
        want(len(h) == na and set(gh) <= set(ga or [16]), "H: the station's Hornoad was hit on frames %r (gaps %r), "
             "the castle's zombie every %r frames (%d hits in the same span)", [x[0] for x in h], gh, ga[:1], na)
    else:
        want(False, "H: no hit in one world or the other (castle %r, station %r)", a, h)
    r1 = res.get("R1", {})
    hits = r1.get("hits", [])
    want(r1.get("same_flight"), "R: the second throw did not fly as the first (the angle's pin)")
    pick = res.get("R0", {}).get("pick")
    if pick:
        near = lambda f0: [f for f, _ in hits if abs(f - (f0 + 1)) <= 6]     # (track index i is frame i + 1)
        want(near(pick[0]) and near(pick[1]), "R: the Hornoad was hit on frames %r; the Slime passed it on frames %d "
             "and %d (a hit on each pass wanted)", [x[0] for x in hits], pick[0] + 1, pick[1] + 1)
        gaps = [h2[0] - h1[0] for h1, h2 in zip(hits, hits[1:])]
        want(all(g >= 16 for g in gaps), "R: hits closer than 16 frames: %r", hits)


def off_by_one_step(x, y):
    """A last place from which one more step of the Slime (3 px at most) takes it past the bound of 64 px."""
    return x < -SL_OFF + 4 or x > 240 + SL_OFF - 4 or y < -SL_OFF + 4 or y > 160 + SL_OFF - 4


def judge_round4(res, want):
    ae = res.get("AE", {}).get("track", [])
    want(ae and len(ae) < 250 and off_by_one_step(*ae[-1][1:3])
         and -SL_OFF <= ae[-1][1] <= 240 + SL_OFF and -SL_OFF <= ae[-1][2] <= 160 + SL_OFF,
         "E: the castle's Slime did not end 64 px off the screen (last %r of %d frames): the reference is not what "
         "the check was written for", ae[-1:] if ae else None, len(ae))
    se = res.get("E", {})
    tr = se.get("track", [])
    if tr:
        f, sx, sy, wx, wy = tr[-1]
        rw, rh = se["room_px"]
        res["E_last"] = {"screen": (sx, sy), "world": (wx, wy), "room_px": (rw, rh), "frames": len(tr)}
        want(len(tr) < 250 and off_by_one_step(sx, sy) and -SL_OFF <= sx <= 240 + SL_OFF
             and -SL_OFF <= sy <= 160 + SL_OFF,
             "E: the station's Slime ended at screen %r after %d frames, not on its first step past 64 px off the "
             "screen", (sx, sy), len(tr))
        want(min(wx, rw - wx) > SL_OFF, "E: the station's Slime reached within 64 px of the room's edge (%r of %r): "
             "the room does not tell the two ends apart", (wx, wy), (rw, rh))
    ap = res.get("AP", {})
    ha = ap.get("hits", [])
    ga = [b - a for a, b in zip(ha, ha[1:])]
    res["AP_gaps"] = ga
    want(len(ha) >= 3 and set(ga) == {SP_GAP} and ap.get("stuck") and any(h >= ap["stuck"] for h in ha),
         "P: the castle's spear hit on frames %r (stuck from %r): not every %d frames with one while stuck (the "
         "reference is not what the check was written for)", ha, ap.get("stuck"), SP_GAP)
    sp = res.get("P", {})
    hs = sp.get("hits", [])
    gs = [b - a for a, b in zip(hs, hs[1:])]
    res["P_gaps"] = gs
    if ha and hs:
        na = len([f for f in ha if f - ha[0] <= sp.get("last", 0) - hs[0]])
        want(len(hs) >= 3 and set(gs) <= set(ga or [SP_GAP]) and sp.get("stuck") and any(h > sp["stuck"] for h in hs),
             "P: the station's spear hit the Hornoad on frames %r (gaps %r, stuck from %r); the castle's every %r "
             "frames, one while stuck", hs, gs, sp.get("stuck"), ga[:1])
        res["P_castle_hits_in_span"] = na
    else:
        want(False, "P: no spear hit in one world or the other (castle %r, station %r)", ha, hs)


def soma_slimehits(check="soma-slimehits", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SLIMEHITS_MUTATE", "")
    if mut and mut not in MUTATIONS:
        return False, {"problems": ["unknown SOMA_SLIMEHITS_MUTATE %r" % mut]}
    name = "soma-slimehits" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUTATIONS[mut]: 1} if mut else None,
                             **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res.update(session(img, out, want))
    judge(res, want)
    judge_round4(res, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-slimehits": soma_slimehits,
          "soma-slimehits-mars-demo": lambda: soma_slimehits("soma-slimehits-mars-demo", "mars-demo")}
