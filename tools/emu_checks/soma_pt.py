"""Lane PT (docs/design/m8-soma-souls.md 43): the lead's playtest notes of 2026-11-21 on Soma on the station
(00-lead-directives.md, "the generator's eight questions; playtest notes; the SO-X ending"), each in the station's own
room where it was met, in the playtest image (make samus-mode's: the bare MARS base, both hero units, the mode's starts,
links and pickups; soma_boss.run's image). One tracer session a check: New as SOMA, the castle's start, Mina's Yes, the
release in the docking bay (soma_boss.to_station), then each room loaded through one of its own doors (soma_boss.warp).
His HP is held high where a part does not measure it.

soma-pt-a
  C  "Space Pirates still don't freeze during Chronomage, including their lasers" (43.1). Sector 5 room 46: he is put
     2.5 blocks beside one of its Space Pirates (mf PSPRITE_ZEBESIAN_PRE_AQUA 0xB4, the room's three), on its floor, until
     one of them shoots; then Chronomage (byte 55). Wanted: the stop on (struct Sight +0 bit 2) for frames 6-289 of the
     clock, at least one pirate and one of their beams there on frame 6, and none of them (nor any secondary sprite of
     theirs) changes place or pose in those frames; after the stop they act again (one changes within 120 frames).
     Mutation preaqua (SIGHT_MUT_NO_PRE_AQUA: 0xB4 and 0xB9 off the chosen set, as before) fails it.
  R  "Red Minotaur messed up Ridley's graphics during his fight when used" (43.2). Sector 1 room 27 (door 58): LEFT off the
     ledge; Ridley forms (0xCB); 60 frames later the OBJ tiles 0x200-0x3FF and colours of rows 8-15 are kept; Red
     Minotaur (byte 48) thrown with Ridley's health held: the axe takes no graphics slot (struct Mino +0 stays 0) and is
     drawn partly (+6 counts), and after it (140 frames, its hits and their effects included) Ridley's tiles and
     colours are as they were. Mutation ridley (SOMA_MUT_RIDLEY_SLOTS_FREE: Ridley's sheet's slots free, as before):
     the axe takes slot 6 and writes over them.
  G  "Power bombs are not supposed to activate wave gates" (43.5). Sector 1 room 14: he is put 2 blocks right of the
     gate; Mandragora (byte 38) and then Bomber Armor (byte 47) thrown: each ends in Fusion's Power Bomb explosion
     (gCurrentPowerBomb +0 on), whose box at its largest covers the gate switch's box (the blast met it), and the switch
     keeps its 1 health (the gate stays shut), as Fusion's own Power Bomb leaves it (Samus's, measured:
     tools/spikes/pt-notes/survey.py samusgate). Mutation pbgate (SOMA_MUT_PB_GATE: his Power Bombs meet a switch as any
     soul, as before): the switch is pressed.
soma-pt-b
  H  "I hippogryphed into two Space Pirates while using Giant Ghost, the first pirate died on contact as it should, but
     the second one traded a hit with Soma as it died" (43.3). Sector 1 room 18: he stands on an open floor (nine empty
     cells over it); Giant Ghost (blue soul 6) out; the room's Space Pirate (0x73) and a copy of it in a free sprite slot
     held over him, 8 px over his head and 40 px over the first; UP+L (the Hippogryph, his ability bit 4 given): both
     die (combat.c's screw kills +2) and his HP is what it was. Mutation early (SC_MUT_GHOST_EARLY: the ghost's touch at
     his place of the frame before, as before): the second trades a hit (measured: 50 HP on the 11th frame, its kill the
     frame after).
  F  "Giant Ghost doesn't seem to reflect projectiles like pirate lasers and Scizer balls, he took damage when he should be
     immune" (43.4). Room 18 again: the ghost out and grown; the pirate held 80 px before him on his floor, facing him,
     for 240 frames: its beams (secondary 0x3F) meet the ghost's box and are repelled (blues.c struct Gr +1 counts, a bolt
     flies: +0), and his HP is what it was. Sector 1 room 38: once one of its Scisers' balls (secondary 0x04) is out, it
     is put on his body: it is gone the next frame, repelled, and his HP is what it was. Mutation norepel
     (BLUES_MUT_GHOST_NOREPEL: shots pass the ghost, as before): the beams and the ball hurt him.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py); skipped without MARS's base patch.
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import soma_boss as B

import fusion_base  # noqa: E402
import fusion_doors  # noqa: E402
import sram_trace as T  # noqa: E402

MUTS = {"preaqua": "SIGHT_MUT_NO_PRE_AQUA", "ridley": "SOMA_MUT_RIDLEY_SLOTS_FREE", "pbgate": "SOMA_MUT_PB_GATE",
        "early": "SC_MUT_GHOST_EARLY", "norepel": "BLUES_MUT_GHOST_NOREPEL"}
SPRITES = B.SPRITES
CMB = 0x03006200                  # combat.c struct Cmb: +5 the red soul worn
SOMA_S, SOMA_HP, SOMA_MP, SOMA_ABIL = 0x03006000, 0x03006030, 0x03006032, 0x03006022
SG = 0x03006EA0                   # sight.c struct Sight: +0 mode (bit 2 the stop)
MINO = 0x03006EC0                 # reds.c struct Mino: +0 slot + 1, +6 u16 frames drawn partly
GR = 0x03006E48                   # blues.c struct Gr: +0 bolts flying, +1 shots repelled, +2 u16 frames live
GUARD = 0x030061C4                # combat.c struct Guard: +0 on, +1 blue soul
REC = 0x0203E800
BLUE, BLUE_OWN = REC + 0x10 + 0x0E, REC + 0x10 + 0xF8
F_INV = 0x03001249                # mf gSamusData.invincibilityTimer
EL_SCREWS = 0x03006D5A            # elements.c struct El +0x1A: sprites his Screw Attack (the ghost's body) killed
PB = 0x03000110                   # mf gCurrentPowerBomb: +0 animationState, +4 x, +6 y, +8 left, +A right, +C top, +E bottom
CLIP, CLIP_H = (0x0300009C, 0x030000A0), 0x030000A2
CHRONO, MINOTAUR, MANDRAGORA, BOMBER = 55, 48, 38, 47
GHOST = 6
PRE_AQUA, ZB_GROUND, RIDLEY, SCISER = 0xB4, 0x73, 0xCB, 0x3C
GATE_SWITCH, SCISER_BALL, ZB_BEAM = 0x0F, 0x04, 0x3F
SSC_HURTS_DIES = 4                # mf SSC_HURTS_SAMUS_DIES_WHEN_HIT (a Sciser ball's touch, measured in RAM)


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def door_to(area, room):
    rom = fusion_base.rom("mars")
    return next(d for d in fusion_doors.doors(rom, area) if d["room"] == room)["index"]


def spr(t):
    """Every sprite: slot, id, secondary, its primary's slot, pose, x, y, health, hitbox (top, bottom, left, right)."""
    d = bytes(t.mem(SPRITES, 24 * 0x38))
    out = []
    for i in range(24):
        s = d[i * 0x38:(i + 1) * 0x38]
        if not s[0] & 1:
            continue
        h = [s16(int.from_bytes(s[o:o + 2], "little")) for o in (0x0A, 0x0C, 0x0E, 0x10)]
        out.append({"i": i, "id": s[0x1D], "sec": bool(s[0x34] & 0x80), "prim": s[0x23], "pose": s[0x24],
                    "x": s[4] | s[5] << 8, "y": s[2] | s[3] << 8, "hp": s[0x14] | s[0x15] << 8, "box": h})
    return out


def put(t, x, y):
    """Him at Fusion sub-pixels (x, y: his feet), still."""
    t.write(B.F_X, 16, x)
    t.write(B.F_Y, 16, y)
    t.write(SOMA_S + 4, 32, x << 8)
    t.write(SOMA_S + 8, 32, y << 8)
    t.write(SOMA_S + 0x10, 32, 0)


def arrive(t, want, area, room):
    got = B.warp(t, area, door_to(area, room))
    want(got == [area, room], "the warp did not reach area %d room %d: %r", area, room, got)
    x0 = t.read(B.F_X, 16)
    t.keys("RIGHT" if x0 < 400 else "LEFT")     # (the arrival's pose ends when he moves)
    t.run(3)
    t.keys("none")
    t.run(10)
    return got


def throw(t, soul):
    t.write(CMB + 5, 8, soul)
    t.write(SOMA_MP, 16, 300)
    t.keys("UP+B")
    t.run(2)
    t.keys("none")


def open_spot(t, air):
    """A floor cell with `air` empty cells over it and over its two neighbours, nearest to him: his feet's place there."""
    base, w, h = t.read(CLIP[0], 32), t.read(CLIP[1], 16), t.read(CLIP_H, 16)
    cells = bytes(t.mem(base, 2 * w * h))

    def c(x, y):
        return int.from_bytes(cells[2 * (y * w + x):2 * (y * w + x) + 2], "little") if 0 <= x < w and 0 <= y < h else 1
    hx, hy = t.read(B.F_X, 16) // 64, t.read(B.F_Y, 16) // 64
    best = None
    for y in range(air + 1, h - 1):
        for x in range(2, w - 2):
            if c(x, y) and c(x - 1, y) and c(x + 1, y) and all(c(x + dx, y - k) == 0 for k in range(1, air + 1)
                                                                for dx in (-1, 0, 1)):
                d = abs(x - hx) + abs(y - hy)
                if best is None or d < best[0]:
                    best = (d, x, y)
    return best and (best[1] * 64 + 32, best[2] * 64 - 1)


def ghost_on(t):
    t.write(BLUE_OWN + GHOST // 2, 8, t.read(BLUE_OWN + GHOST // 2, 8) | (1 << (4 * (GHOST & 1))))
    t.write(BLUE, 8, GHOST)
    t.write(GUARD + 1, 8, GHOST)
    t.write(GUARD, 8, 0)
    t.write(SOMA_MP, 16, 300)
    t.run(2)
    t.keys("R")
    t.run(2)
    t.keys("none")
    t.run(12)                                   # (grown: its box live from its 9th frame)
    return [t.read(GUARD, 8), t.read(GUARD + 1, 8)]


def ghost_off(t):
    if t.read(GUARD, 8):
        t.keys("R")
        t.run(2)
        t.keys("none")
        t.run(20)


# ---------------------------------------------------------------- soma-pt-a

def part_c(t, want, r):
    arrive(t, want, 5, 46)
    pr = next((s for s in spr(t) if s["id"] == PRE_AQUA and not s["sec"]), None)
    want(pr is not None, "C: no Space Pirate (0xB4) in Sector 5 room 46: %r", spr(t))
    if pr is None:
        return
    put(t, pr["x"] + 160, pr["y"])
    mine = lambda ss: {s["i"] for s in ss if s["id"] == PRE_AQUA and not s["sec"]}  # noqa: E731
    shot = None
    for f in range(400):
        t.write(SOMA_HP, 16, 9999)
        t.run(1)
        ss = spr(t)
        if any(s["sec"] and s["prim"] in mine(ss) for s in ss):
            shot = f
            break
    r["shot_after"] = shot
    want(shot is not None, "C: none of the room's pirates shot in 400 frames")
    throw(t, CHRONO)
    rows = []
    for f in range(300):
        t.write(SOMA_HP, 16, 9999)
        t.run(1)
        ss = spr(t)
        pid = mine(ss)
        theirs = {s["i"]: (s["id"], s["pose"], s["x"], s["y"]) for s in ss
                  if s["i"] in pid or (s["sec"] and s["prim"] in pid)}
        rows.append((f, t.read(SG, 8), theirs))
    first = rows[6][2]
    moved = [(f, i, first[i], v) for f, m, th in rows[6:290] for i, v in th.items() if i in first and v != first[i]]
    modes = sorted({m for f, m, th in rows[6:290]})
    after = None
    last = rows[-1][2]
    for f in range(120):
        t.write(SOMA_HP, 16, 9999)
        t.run(1)
        now = {s["i"]: (s["id"], s["pose"], s["x"], s["y"]) for s in spr(t)}
        if any(i in now and now[i] != v for i, v in last.items()):
            after = f
            break
    r["C"] = {"theirs": first, "modes": modes, "moved": moved[:4], "acted_after": after}
    want(modes and all(m & 4 for m in modes), "C: the stop was not on for frames 6-289: %r", modes)
    want(any(v[0] == PRE_AQUA for v in first.values()) and any(v[0] != PRE_AQUA for v in first.values()),
         "C: no pirate and beam of theirs out when time stopped: %r", first)
    want(not moved, "C: a Space Pirate of Sector 5 or its beam moved while time stood: %r", moved[:4])
    want(after is not None, "C: they did not act again after the stop")


def part_r(t, want, r):
    got = B.warp(t, 1, 58)
    want(got == [1, 27], "R: the warp did not reach Sector 1 room 27: %r", got)
    t.write(SOMA_HP, 16, 9999)
    t.keys("LEFT")
    t.run(70)
    t.keys("none")
    rd = None
    for i in range(900):
        t.write(SOMA_HP, 16, 9999)
        rd = next((s for s in B.sprites(t) if s["id"] == RIDLEY and not s["sec"] and not s["st"] & 0x8000), None)
        if rd:
            break
        t.run(1)
    want(rd is not None, "R: Ridley did not come: %r", B.sprites(t))
    if rd is None:
        return
    t.run(60)
    rd = next((s for s in B.sprites(t) if s["id"] == RIDLEY and not s["sec"]), rd)
    hp = rd["hp"]
    vr0, pal0 = bytes(t.mem(0x06014000, 0x4000)), bytes(t.mem(0x05000300, 0x100))
    part0 = t.read(MINO + 6, 16)
    throw(t, MINOTAUR)
    slots = set()
    for f in range(140):
        t.write(SOMA_HP, 16, 9999)
        t.write(SPRITES + 0x38 * rd["i"] + 0x14, 16, hp)    # (its health held: no palette change of its own)
        t.run(1)
        slots.add(t.read(MINO, 8))
    vr1, pal1 = bytes(t.mem(0x06014000, 0x4000)), bytes(t.mem(0x05000300, 0x100))
    tiles = sorted({0x200 + i // 32 for i in range(0, 0x4000, 32) if vr0[i:i + 32] != vr1[i:i + 32]})
    rows = sorted({8 + i // 32 for i in range(0, 0x100, 2) if pal0[i:i + 2] != pal1[i:i + 2]})
    r["R"] = {"slots": sorted(slots), "partly": t.read(MINO + 6, 16) - part0, "tiles": tiles[:8], "ntiles": len(tiles),
              "rows": rows}
    want(slots == {0} and r["R"]["partly"] > 0, "R: the axe took a graphics slot in Ridley's fight or was not drawn "
         "partly: %r", r["R"])
    want(not tiles and not rows, "R: Ridley's OBJ tiles or colours were written over: %r", r["R"])
    t.write(SOMA_HP, 16, 9999)


def part_g(t, want, r):
    arrive(t, want, 1, 14)
    sw = next((s for s in spr(t) if s["sec"] and s["id"] == GATE_SWITCH), None)
    want(sw is not None, "G: no gate switch in Sector 1 room 14: %r", spr(t))
    if sw is None:
        return
    g = r["G"] = {"switch": sw}
    for name, soul in (("mandragora", MANDRAGORA), ("bomber", BOMBER)):
        put(t, sw["x"] + 128, sw["y"] - 1)
        t.run(30)
        throw(t, soul)
        hp, big, on = set(), None, False
        for f in range(300):
            t.write(SOMA_HP, 16, 9999)
            t.run(1)
            s = next((q for q in spr(t) if q["i"] == sw["i"]), None)
            hp.add(s and s["hp"])
            if t.read(PB, 8):
                on = True
                x, y = t.read(PB + 4, 16), t.read(PB + 6, 16)
                b = [s16(t.read(PB + o, 16)) for o in (8, 0xA, 0xC, 0xE)]
                box = (x + b[0], x + b[1], y + b[2], y + b[3])
                if big is None or box[1] - box[0] > big[1] - big[0]:
                    big = box
            elif on:
                break
        top, bot, lf, rt = sw["box"]
        met = big is not None and big[0] <= sw["x"] + rt and big[1] >= sw["x"] + lf and big[2] <= sw["y"] + bot \
            and big[3] >= sw["y"] + top
        g[name] = {"switch_hp": sorted(map(str, hp)), "blast": on, "largest": big, "met": met}
        want(on and met, "G: %s's Power Bomb explosion did not cover the switch: %r", name, g[name])
        want(hp == {1}, "G: %s's Power Bomb pressed the gate's switch: %r", name, g[name])
        t.run(30)


# ---------------------------------------------------------------- soma-pt-b

def part_h(t, want, r):
    arrive(t, want, 1, 18)
    spot = open_spot(t, 9)
    want(spot is not None, "H: no open floor in Sector 1 room 18")
    if spot is None:
        return
    put(t, *spot)
    t.run(10)
    h = r["H"] = {"spot": spot, "ghost": ghost_on(t)}
    want(h["ghost"] == [1, GHOST], "H: the Giant Ghost did not come out: %r", h["ghost"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 0x10)
    zb = next((s for s in spr(t) if s["id"] == ZB_GROUND and not s["sec"]), None)
    free = next((i for i in range(24) if not t.read(SPRITES + 0x38 * i, 16) & 1), None)
    want(zb is not None and free is not None, "H: no Space Pirate (0x73) or no free sprite slot: %r", spr(t))
    if zb is None or free is None:
        return
    for o in range(0, 0x38, 4):
        t.write(SPRITES + 0x38 * free + o, 32, t.read(SPRITES + 0x38 * zb["i"] + o, 32))
    hx, hy = t.read(B.F_X, 16), t.read(B.F_Y, 16)
    places = {zb["i"]: (hx, hy - 28 * 4 - 8 * 4), free: (hx, hy - 28 * 4 - 8 * 4 + zb["box"][0] - 40 * 4)}
    hp0 = 9000
    t.write(SOMA_HP, 16, hp0)
    k0 = t.read(EL_SCREWS, 8)
    falls = []
    for f in range(40):
        for i, (x, y) in places.items():
            if t.read(SPRITES + 0x38 * i + 0x14, 16) and t.read(SPRITES + 0x38 * i + 0x24, 8) < 0x57:
                t.write(SPRITES + 0x38 * i + 4, 16, x)
                t.write(SPRITES + 0x38 * i + 2, 16, y & 0xFFFF)
        t.keys("UP+L" if f < 2 else "none")
        t.run(1)
        if t.read(SOMA_HP, 16) < hp0 and not falls:
            falls.append((f, hp0 - t.read(SOMA_HP, 16)))
    h.update(hp=[hp0, t.read(SOMA_HP, 16)], hurt=falls, kills=t.read(EL_SCREWS, 8) - k0,
             health=[t.read(SPRITES + 0x38 * i + 0x14, 16) for i in places])
    want(h["kills"] == 2 and h["health"] == [0, 0], "H: the Hippogryph into two pirates with the ghost out did not "
         "kill both: %r", h)
    want(h["hp"][1] == hp0, "H: a pirate met with the ghost out hurt him: %r", h)
    t.keys("none")
    t.run(60)
    ghost_off(t)


def part_f(t, want, r):
    arrive(t, want, 1, 18)
    spot = open_spot(t, 4)
    want(spot is not None, "F: no open floor in Sector 1 room 18")
    if spot is None:
        return
    put(t, *spot)
    t.run(20)
    f_ = r["F"] = {"ghost": ghost_on(t)}
    zb = next((s for s in spr(t) if s["id"] == ZB_GROUND and not s["sec"]), None)
    want(zb is not None, "F: no Space Pirate (0x73) in room 18: %r", spr(t))
    if zb is None:
        return
    hx, hy = t.read(B.F_X, 16), t.read(B.F_Y, 16)
    gr0 = bytes(t.mem(GR, 4))
    hp0 = 9000
    t.write(SOMA_HP, 16, hp0)
    beams, bolts = 0, 0
    for f in range(240):
        if t.read(SPRITES + 0x38 * zb["i"] + 0x14, 16):
            t.write(SPRITES + 0x38 * zb["i"] + 4, 16, hx - 80 * 4)
            t.write(SPRITES + 0x38 * zb["i"] + 2, 16, hy)
            t.write(SPRITES + 0x38 * zb["i"], 16, t.read(SPRITES + 0x38 * zb["i"], 16) | 0x40)    # facing him
        t.run(1)
        beams = max(beams, sum(1 for s in spr(t) if s["sec"] and s["id"] == ZB_BEAM))
        bolts |= t.read(GR, 8)
    gr1 = bytes(t.mem(GR, 4))
    f_["beam"] = {"hp": [hp0, t.read(SOMA_HP, 16)], "repelled": gr1[1] - gr0[1], "bolts": bolts, "beams": beams}
    want(beams and f_["beam"]["repelled"] >= 1 and bolts, "F: the pirate's beams were not repelled by the ghost: %r",
         f_["beam"])
    want(f_["beam"]["hp"][1] == hp0, "F: a pirate's beam hurt him with the ghost out: %r", f_["beam"])
    ghost_off(t)
    # a Sciser's ball (Sector 1 room 38)
    arrive(t, want, 1, 38)
    spot = open_spot(t, 4)
    if spot:
        put(t, *spot)
        t.run(20)
    f_["ghost2"] = ghost_on(t)
    sc = next((s for s in spr(t) if s["id"] == SCISER and not s["sec"]), None)
    hx, hy = t.read(B.F_X, 16), t.read(B.F_Y, 16)
    ball = None
    for f in range(600):
        t.write(SOMA_HP, 16, 9000)
        if sc and t.read(SPRITES + 0x38 * sc["i"] + 0x14, 16):
            t.write(SPRITES + 0x38 * sc["i"] + 4, 16, hx - 40 * 4)     # a Sciser held 40 px before him on his floor
            t.write(SPRITES + 0x38 * sc["i"] + 2, 16, hy)
        t.run(1)
        ball = next((s for s in spr(t) if s["sec"] and s["id"] == SCISER_BALL), None)
        if ball:
            break
    want(ball is not None, "F: no Sciser ball in Sector 1 room 38 in 600 frames: %r", spr(t))
    if ball is None:
        return
    hx, hy = t.read(B.F_X, 16), t.read(B.F_Y, 16)
    rep0, hp0 = t.read(GR + 1, 8), 9000
    t.write(SOMA_HP, 16, hp0)
    t.write(F_INV, 8, 0)                                          # (no invincibility left from before)
    # the ball as it flies (mf SciserProjectileInit: pose 2, SSC_HURTS_SAMUS_DIES_WHEN_HIT; one spawned into the floor
    # beside him is stopped at once), on his body's middle
    t.write(SPRITES + 0x38 * ball["i"] + 0x24, 8, 2)
    t.write(SPRITES + 0x38 * ball["i"] + 0x25, 8, SSC_HURTS_DIES)
    t.write(SPRITES + 0x38 * ball["i"] + 0x26, 8, 0)
    t.write(SPRITES + 0x38 * ball["i"] + 4, 16, hx)
    t.write(SPRITES + 0x38 * ball["i"] + 2, 16, hy - 14 * 4)
    t.run(1)
    gone = not (t.read(SPRITES + 0x38 * ball["i"], 16) & 1) or t.read(SPRITES + 0x38 * ball["i"] + 0x1D, 8) != SCISER_BALL
    t.run(10)
    f_["ball"] = {"gone": gone, "repelled": t.read(GR + 1, 8) - rep0, "hp": [hp0, t.read(SOMA_HP, 16)]}
    want(gone and f_["ball"]["repelled"] == 1, "F: a Sciser ball on him with the ghost out was not repelled: %r",
         f_["ball"])
    want(f_["ball"]["hp"][1] == hp0, "F: a Sciser ball hurt him with the ghost out: %r", f_["ball"])
    ghost_off(t)


def run(check, parts):
    base = "mars"
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_PT_MUTATE", "")
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts(base))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json", soma_pickups=B.PK_SEED))
    img, _ = C.build_variant("soma-pt" + ("-mut-" + mut if mut in MUTS else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"],
                             defines={MUTS[mut]: 1} if mut in MUTS else None, **opts)
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    P = []
    p = AP.Play(t, P)
    try:
        B.to_station(t, p, P, want)
        for fn in parts:
            fn(t, want, res)
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-pt-a": lambda: run("soma-pt-a", (part_c, part_r, part_g)),
          "soma-pt-b": lambda: run("soma-pt-b", (part_h, part_f))}
