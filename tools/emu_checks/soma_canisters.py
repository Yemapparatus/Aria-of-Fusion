"""Every canister of the Soma mode's seed taken as Soma on the station: its souls, its box, its break and the sprite
graphics slots the break takes (src/soma/pickups.c P7, P9; docs/design/m8-soma-pickups.md 19 and 20).

soma-canisters-a   The canisters of the Main Deck and Sectors 1-3 (13; Main Deck room 73's and Sector 1 room 52's are
soma-canisters-b   soma-canister-break's, which measures the break frame by frame against Aria's) and those of Sectors
                   4-6 (10). The hero image with --soma-pickups, as soma-canister-break builds it (the bare MARS base,
                   the hero units, the test unit hero-probe). One tracer session each: New with SOMA, the probe's
                   hand-over to the station with his record from Aria's player block, then for each canister Fusion's
                   own room load from a door of its room, a hidden one revealed as MARS's RevealTank reveals it (clip
                   0x801C + the room's tank slot), Soma beside the spot until the camera stands still, then onto it.
                   Round 5 (m8-soma-pickups.md 32; the lead: "Canisters break by touch, ideally they would break by
                   hit"): three frames on the spot, which must not take it (the unit's struct Ht counts the touch
                   refused once Fusion's map has his tile), then a block beside it, facing it, and B: his swing takes it
                   (struct Ht: one taking, by his swing's box or a block test of his).
                   Judged per canister, from the taking until MARS's box has closed (A pressed once it waits):
                     - his record changed as Aria's own taking changes it (the model of cvaos sub_080441F8 on the
                       record before; soma_canister_break.give_model);
                     - the box lists the seed's souls in the seed's order, the rest counted ("+N");
                     - P9: the sprite graphics slots the room's set leaves free, counted here from Fusion's RAM
                       (gSpritesetSpriteIds, gSpritesetSpriteGfxSlots) and the graphics lengths in the image
                       (sSpritesGraphicsLength): when one is free, the break ran in the two highest (Cb.slots) (batch
                       16: where none is, in the two the message box takes there), every
                       soul flew out and was taken (Cb arrived and bursts = the souls), every cell of the souls', the
                       puffs' and the burst's animations fitted, and the sparkles' too unless only one slot is free
                       (Sector 3 room 19);
                     - P9: the OBJ tiles of every slot the room's set takes (but the box's own, which its text is
                       drawn into) the same at the box's release as at the touch (the world stands still between).
                   Round 5 (m8-soma-pickups.md 28; the lead: "Stand aside the level up sign in those rooms"): in
                   the two rooms whose set leaves one slot (Main Deck room 35, Sector 3 room 19), before he steps onto
                   the spot, step `sign`: he stands upright 2 to 5 blocks from it (Sector 3 room 19's spot is in a
                   one-block corridor); the canister stands in that slot (struct Cn: its slot, held, five entries);
                   his experience one short of the next level and a Hornoad with 1 health at his chest, B until the
                   kill raises his level (struct Lv +0 is 1); then on every frame of the sign the sign has no slot
                   (struct Lv +4 is 0), the canister's five entries are drawn, and its slot's eight tiles and its
                   body's colours in its OBJ row are what they were before the kill (the soul's colours turn by kind);
                   the stop is kept (59 frames, struct Lv +3).
Mutations (SOMA_CANISTERS_MUTATE): slot7 (SOMA_MUT_PK_SLOT7: only the slot a sprite starts in counts, as before P9):
Main Deck room 69's animals (slots 4-7) and Sector 4 rooms 6 and 28 (slot 6 to 7) are drawn over, and Main Deck room
35's break takes slot 6, its box's; the check fails. sign (SOMA_MUT_LV_OVER_CAN: the sign takes the canister's slot,
as before round 5): step `sign` fails in both rooms. touch (SOMA_MUT_PK_TOUCH: taken by his touch, a hit does nothing,
as before round 5): every canister is taken while he stands on it.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import soma_quarantine_bay as Q
from . import soma_visitor as V
from .soma_life import Play
from .soma_pickups import box_text, box_model, PK, REC, HT, strike
from .soma_pickups_playtest import box_names, diff
from .soma_canister_break import give_model, ARRIVAL

import crossings  # noqa: E402
import layout  # noqa: E402
import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402

SEED = "seeds/soma-pickups.json"
MUT_DEFINES = {"slot7": "SOMA_MUT_PK_SLOT7", "sign": "SOMA_MUT_LV_OVER_CAN", "touch": "SOMA_MUT_PK_TOUCH"}
SIGN_ROOMS = {(0, 35), (3, 19)}           # the set leaves one slot, a canister stands in it (m8-soma-mode.md 65.8)
LV = 0x0300648A                           # combat.c struct Lv: +0 n, +1 seed, +2 shown, +3 stops, +4 slot + 1
CN = 0x03006500                           # pickups.c struct Cn: +0 on, +1 slot, +0xC entries, +0xD held
F_DIR = 0x03001256                        # gSamusData.direction (KEY_RIGHT 0x10): his facing
SOMA_HP = 0x03006030
HORNOAD = 0x12                            # mf PSPRITE_HORNOAD
CB = 0x0201A000                           # pickups.c struct Cb: +0 on, +1 n, +2 launched, +3 arrived, +0xC bursts,
                                          # +0xD cells, +0xF failed, +0x20 starts, +0x22 releases, +0xBC slots
PX = 0x03006660
SET_IDS, SET_SLOTS = 0x03000680, 0x0300068F    # mf gSpritesetSpriteIds, gSpritesetSpriteGfxSlots
GFX_LEN = 0x082E4A50                      # mf sSpritesGraphicsLength (u32 by sprite id - 0x10)
DEBUG_ID, BANNER_ID = 0x10, 0x21
MINORS_PTR = 0x087FF004                   # MARS MinorLocationsPointer: 16-byte minor locations
ROOM_TANKS = 0x030053DC                   # MARS RoomTanks: 3 x {delay, frame, location index, sprite}
DONE = {(0, 73), (1, 52)}                 # soma-canister-break's
GROUPS = {"a": (0, 1, 2, 3), "b": (4, 5, 6)}


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def set_usage(t, img):
    """The slots the room's set takes (a bit a slot; a sprite's graphics from its slot over as many as their length
    fills, mf SpriteLoadSpriteset) and the banner's own slots."""
    ids, slots = bytes(t.mem(SET_IDS, 15)), bytes(t.mem(SET_SLOTS, 15))
    used, banner = 0, 0
    for i in range(15):
        if ids[i] == DEBUG_ID or ids[i] < 0x10:
            continue
        n = (u32(img, GFX_LEN - 0x08000000 + 4 * (ids[i] - 0x10)) + 0x7FF) >> 11
        for s in range(slots[i] & 7, min(8, (slots[i] & 7) + n)):
            used |= 1 << s
            if ids[i] == BANNER_ID:
                banner |= 1 << s
    return used, banner, [(ids[i], slots[i]) for i in range(15) if ids[i] != DEBUG_ID]


def expected_slots(used, banner=0):
    """The slots the break takes (Cb.slots: the first in bits 0-3, the second in 4-7): the two highest free ones; where
    the set leaves none (batch 16, m15-playtest-seed.md 11; the lead: soul canisters break open there too), the two
    MARS's box takes there: the set's box slot and the next, or 6 and 7."""
    free = [s for s in range(7, -1, -1) if not used >> s & 1]
    if not free:
        b = next((s for s in range(8) if banner >> s & 1), None)
        return 0x67 if b is None else (b + 1) | (b << 4)
    return free[0] | ((free[1] if len(free) > 1 else 0xF) << 4)


def slot_tiles(t, mask):
    return {s: bytes(t.mem(0x06014000 + 0x800 * s, 0x800)) for s in range(8) if mask >> s & 1}


def door_into(rom, area, room):
    for d in range(256):
        try:
            if Q.door_room(rom, area, d) == room:
                return d
        except struct.error:
            break
    return None


def minor_index(img, area, room, x, y):
    tab = u32(img, MINORS_PTR - 0x08000000) - 0x08000000
    for i in range(140):
        e = img[tab + 16 * i:tab + 16 * i + 16]
        if (e[0], e[1], e[3], e[4]) == (area, room, x, y):
            return i
    return None


def need(x):
    """Aria's experience for level x (hero.c level_up: x (x + 1) (3x + 8))."""
    return x * (x + 1) * (3 * x + 8)


def can_state(t, slot):
    """The canister's slot's eight tiles (columns 0-3 of its two rows) and its OBJ row."""
    base = 0x06014000 + 0x800 * slot
    return bytes(t.mem(base, 0x80)) + bytes(t.mem(base + 0x400, 0x80)), bytes(t.mem(0x05000200 + 32 * (8 + slot), 32))


def stand_near(t, bx, by):
    """A block of the spot's row, 2 to 5 from it, where he stands upright (free with the block above, solid under):
    in Sector 3 room 19 the spot is in a one-block corridor, where he slides and has no swing."""
    for d in (-2, 2, -3, 3, -4, 4, -5, 5):
        if Q.block(t, 0x18, bx + d, by) == 0 and Q.block(t, 0x18, bx + d, by - 1) == 0 and \
                Q.block(t, 0x18, bx + d, by + 1) != 0:
            return bx + d
    return None


def sign_aside(t, want, tag, used, bx, by):
    """Step `sign`: a kill beside the standing canister raises his level; the sign stands aside (no slot), the
    canister keeps its slot's tiles, row and entries on every frame of the sign, the stop is kept."""
    from .samus_freeze import spawn
    sx = stand_near(t, bx, by)
    want(sx is not None, "%s sign: nowhere to stand upright beside the spot", tag)
    if sx is None:
        return {}
    t.write(Q.F_X, 16, sx * 64 + 32)
    t.write(Q.F_Y, 16, (by + 1) * 64 - 1)
    t.run(40)
    t.keys("LEFT" if sx < bx else "RIGHT")       # round 5: facing away, so that his swings at the Hornoad do not
    t.run(1)                                     # break the canister (a canister breaks by his hit)
    t.keys("none")
    t.write(Q.F_X, 16, sx * 64 + 32)
    t.run(4)
    free = [s_ for s_ in range(8) if not used >> s_ & 1]
    cn = bytes(t.mem(CN, 0x10))
    r = {"stand": sx, "free": free, "cn": list(cn[:2]) + [cn[0xC], cn[0xD]]}
    want(len(free) == 1 and cn[0] == 1 and cn[1] == free[0] and cn[0xC] == 5 and cn[0xD] == 1,
         "%s sign: the canister does not stand in the room's one free slot %r (on, slot, entries, held %r)", tag, free,
         r["cn"])
    want(cn[1] >= 8 or (cn[0xE] | cn[0xF] << 8), "%s sign: the canister's body uses no colour", tag)
    if cn[1] >= 8:
        return r
    slot = cn[1]
    body = cn[0xE] | cn[0xF] << 8                # struct Cn +0xE: the body's colours (its soul's turn by kind)
    before = can_state(t, slot)

    def same(st):
        return st[0] == before[0], all(st[1][2 * i:2 * i + 2] == before[1][2 * i:2 * i + 2]
                                       for i in range(16) if body >> i & 1)
    lvl = t.read(REC + 0x10 + 0x1D, 8)
    t.write(REC + 0x10 + 0x30, 32, need(lvl + 1) - 1)
    lv0 = bytes(t.mem(LV, 5))
    x, y = t.read(Q.F_X, 16), t.read(Q.F_Y, 16)
    dx = 8 * 4 if t.read(F_DIR, 16) & 0x10 else -8 * 4
    h = spawn(t, HORNOAD, y - 24 * 4, x + dx)
    want(h is not None, "%s sign: no free sprite slot for the Hornoad", tag)
    if h is None:
        return r
    hb = Q.SPRITES + Q.SPR * h
    t.run(4)
    t.write(hb + 0x14, 16, 1)
    seen = None
    for i in range(400):
        t.keys("B" if i % 30 < 2 else "none")
        if t.read(hb + 0x14, 16):
            t.write(hb + 4, 16, x + dx)
            t.write(hb + 2, 16, y - 24 * 4)
        t.write(hb + 0x26, 8, 8)                 # its touch must not push him onto the spot
        t.write(SOMA_HP, 16, 300)
        t.run(1)
        if t.read(LV, 8) == 1:
            seen = i
            break
    t.keys("none")
    r["kill_frame"] = seen
    want(seen is not None, "%s sign: no LEVEL UP from the kill (struct Lv +0 never 1)", tag)
    if seen is None:
        return r
    frames = []
    for f in range(1, 66):
        t.run(1)
        lv = bytes(t.mem(LV, 5))
        e = t.read(CN + 0xC, 8)
        st = can_state(t, slot) if f in (3, 10, 30, 52, 60) else None
        frames.append((f, lv[0], lv[4], e, None if st is None else same(st)))
    lv1 = bytes(t.mem(LV, 5))
    r["frames"] = frames
    r["lv"] = [list(lv0), list(lv1)]
    shown = [fr for fr in frames if 3 <= fr[1] <= 60]
    want(len(shown) >= 50 and all(fr[2] == 0 for fr in shown), "%s sign: the sign took a slot during it: %r", tag,
         sorted({fr[2] for fr in shown}))
    want(all(fr[3] == 5 for fr in shown), "%s sign: the canister's entries during the sign %r", tag,
         sorted({fr[3] for fr in shown}))
    bad = [fr for fr in frames if fr[4] is not None and fr[4] != (True, True)]
    want(not bad, "%s sign: the canister's slot's tiles or its body's colours changed during the sign (frame, tiles "
         "same, colours same) %r", tag, [(fr[0], fr[4]) for fr in bad])
    want(lv1[2] == (lv0[2] + 1) & 0xFF and lv1[3] == 59 and lv1[0] == 0,
         "%s sign: not one whole sign with its stop (shown %d to %d, stops %d, n %d)", tag, lv0[2], lv1[2], lv1[3],
         lv1[0])
    t.run(20)
    return r


def take(t, img, rom, want, spot, things, names, hidden):
    area, room, bx, by = spot
    tag = "%d/%d" % (area, room)
    door = door_into(rom, area, room)
    r = {"room": tag, "door": door}
    if door is None:
        want(False, "%s: no door of the room found", tag)
        return r
    r["loaded"] = Q.load_room_from(t, area, door)
    want(r["loaded"] == [area, room], "%s: not in the room: %r", tag, r["loaded"])
    if r["loaded"] != [area, room]:
        return r
    t.run(10)
    idx = minor_index(img, area, room, bx, by)
    k = [j for j in range(3) if t.read(ROOM_TANKS + 4 * j + 2, 8) == idx]
    r["idx"], r["tank_slot"] = idx, k[0] if k else None
    if hidden:                                   # revealed as MARS's RevealTank reveals it (clip 0x801C + slot)
        want(bool(k), "%s: the hidden spot %r has no room tank slot", tag, idx)
        if k:
            data, stride = t.read(Q.LAYERS + 0x18, 32), t.read(Q.LAYERS + 0x18 + 4, 16)
            r["hidden_clip"] = t.read(data + 2 * (by * stride + bx), 16)
            t.write(data + 2 * (by * stride + bx), 16, 0x801C + k[0])
    used, banner, ents = set_usage(t, img)
    r["set"] = ["%02x@%d" % e for e in ents]
    r["used"], r["banner_slots"] = used, banner
    r["want_slots"] = expected_slots(used, banner)
    rec0 = bytes(t.mem(REC + 0x10, 0x190))
    cb0 = bytes(t.mem(CB, 0x24))
    side = next((d for d in (-2, 2, -3, 3, -1, 1) if Q.block(t, 0x18, bx + d, by) == 0), -2)
    t.write(Q.F_X, 16, (bx + side) * 64 + 32)
    t.write(Q.F_Y, 16, (by + 1) * 64 - 1)
    t.run(10)
    still, last = 0, None
    for _ in range(120):
        t.run(1)
        cam = (t.read(0x03001228, 16), t.read(0x0300122A, 16))
        still = still + 1 if cam == last else 0
        last = cam
        if still >= 8:
            break
    if (area, room) in SIGN_ROOMS:
        r["sign"] = sign_aside(t, want, tag, used, bx, by)
        rec0 = bytes(t.mem(REC + 0x10, 0x190))
        cb0 = bytes(t.mem(CB, 0x24))
        t.write(Q.F_X, 16, (bx + side) * 64 + 32)
        t.write(Q.F_Y, 16, (by + 1) * 64 - 1)
        t.run(10)
    ht0 = bytes(t.mem(HT, 16))
    r["strike"] = strike(t, bx, by)               # round 5: on it (the touch refused), then his swing
    want(not r["strike"]["touched"], "%s: taken by his touch (round 5: a canister breaks by a hit): %r", tag,
         r["strike"])
    touched, tiles0, tiles1, shown, closed, text, cb_on = None, None, None, None, None, None, None
    keep = used & ~banner
    banner_i = None
    for f in range(900):
        lt = t.read(Q.LAST_TANK, 16)
        if touched is None and lt:
            touched = f
            tiles0 = slot_tiles(t, keep)
        if touched is not None:
            hdr = bytes(t.mem(CB, 0x24))
            if hdr[0]:
                cb_on = f - touched
            if banner_i is None:
                spr = bytes(t.mem(Q.SPRITES, 24 * Q.SPR))
                b = [i for i in range(24) if spr[i * Q.SPR] & 1 and spr[i * Q.SPR + 0x1D] == BANNER_ID]
                banner_i = b[0] if b else None
            pose = t.read(Q.SPRITES + Q.SPR * banner_i + 0x24, 8) if banner_i is not None else None
            if os.environ.get("SOMA_CANISTERS_SHOTS"):
                r.setdefault("trace", []).append((f - touched, lt, pose, t.read(Q.SPRITES + Q.SPR * banner_i, 16)
                                                  if banner_i is not None else None, t.read(0x03001348, 16),
                                                  t.read(0x03000BE0, 16)))
            if pose == 0x18 and shown is None:
                shown = f - touched
                tiles1 = slot_tiles(t, keep)    # the box released and up: the world stood still since the touch
                text = box_text(t)
            gone = banner_i is not None and not t.read(Q.SPRITES + Q.SPR * banner_i, 16) & 1
            if f - touched > 5 and shown is not None and (not lt or gone):   # under water Fusion's finish leaves
                closed = f - touched                                         # the block's water value there
                break
            if os.environ.get("SOMA_CANISTERS_SHOTS") and (f - touched) % 60 == 0:
                t.shot(os.path.join(C.out_dir("soma-canisters-shots"), "%d-%d-f%03d.png" % (area, room, f - touched)))
            t.keys("A" if shown is not None and f % 20 == 10 else "none")
        t.run(1)
    t.keys("none")
    t.run(10)
    rec1 = bytes(t.mem(REC + 0x10, 0x190))
    cb1 = bytes(t.mem(CB, 0x594 + 52 * 10))
    fails = [cb1[0x594 + 52 * i + 2] for i in range(10)]   # struct CbAnim +2 by instance: souls 0-3, sparkles 4-7,
                                                            # puffs 8, burst 9
    r.update({"touched": touched, "shown": shown, "closed": closed, "text": text})
    want(touched is not None and shown is not None and closed is not None,
         "%s: not taken, or its box not shown and closed (%r, %r, %r)", tag, touched, shown, closed)
    ht1 = bytes(t.mem(HT, 16))
    r["hit"] = {"takes": (ht1[4] - ht0[4]) & 0xFF, "by": ht1[7], "caa": ht1[0xC]}
    want(r["hit"]["takes"] == 1 and r["hit"]["by"] in (1, 2), "%s: not taken by his swing (struct Ht) %r", tag,
         r["hit"])
    model = give_model(rec0, things)
    r["rec"] = diff(rec0, rec1)
    want(diff(model, rec1) == {}, "%s: his record changed %r, not as Aria's own taking would (%r)", tag, r["rec"],
         diff(rec0, model))
    want(text is not None and (text[0] == names[0] if len(names) == 1 else box_names(text[:2], names)),
         "%s: the box %r does not list %r", tag, text, names)
    starts = (cb1[0x20] | cb1[0x21] << 8) - (cb0[0x20] | cb0[0x21] << 8)
    r.update({"starts": starts, "slots": cb1[0xBC], "n": cb1[1], "arrived": cb1[3], "bursts": cb1[0xC],
              "cells": cb1[0xD], "failed": cb1[0xF], "palN": cb1[0xE], "maxErr2": cb1[0x1C] | cb1[0x1D] << 8,
              "timeouts": cb1[0x2A], "anim_fails": fails})
    souls = len([1 for kd, _ in things if kd.endswith("soul")])
    if r["want_slots"] is None:
        want(starts == 0, "%s: the room's set takes every slot, yet a break ran (slots %02x)", tag, cb1[0xBC])
    else:
        want(starts == 1 and cb1[0xBC] == r["want_slots"], "%s: the break took slots %02x (%d begun), the set "
             "leaves %02x free: %02x wanted", tag, cb1[0xBC], starts, ~used & 0xFF, r["want_slots"])
        want(cb1[1] == souls and cb1[3] == souls and cb1[0xC] == souls and cb1[0x2A] == 0,
             "%s: %d souls flew, %d taken, %d bursts, %d timed out, of %d", tag, cb1[1], cb1[3], cb1[0xC],
             cb1[0x2A], souls)
        one = cb1[0xBC] >> 4 == 0xF
        want(sum(fails[:4]) + fails[8] + fails[9] == 0 and (one or sum(fails[4:8]) == 0) and sum(fails) == cb1[0xF],
             "%s: cells that did not fit by animation %r (%d in all; sparkles may lose some only in a room that "
             "leaves one slot)", tag, fails, cb1[0xF])
    if tiles0 is not None and tiles1 is not None:
        bad = [s for s in tiles0 if tiles0[s] != tiles1[s]]
        r["set_slots_drawn_over"] = bad
        want(not bad, "%s: the OBJ tiles of the set's slots %r changed between the touch and the box", tag, bad)
    return r


def soma_canisters(check, group, base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_CANISTERS_MUTATE", "")
    img_path, info = C.build_variant(check + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                                     hero_screen=True, hero_units=True, test_hooks="hero-probe", soma_pickups=SEED,
                                     defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None,
                                     **C.base_opts(base))
    img = open(img_path, "rb").read()
    rom = img                                    # the Fusion half of a MARS-based image is the MARS ROM in place
    delta = layout.load().aria_delta
    res, problems = {"mutation": mut or None, "base": base, "group": group}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    seed = SP.load(SEED)
    aria = SP.aria_rom()
    gets = SP.resolve_gets(seed, aria)
    nm = SP.names(aria)
    hid = {(m["area"], m["room"], m["block_x"], m["block_y"]): m.get("hidden")
           for m in SP.locations()["minor_locations"]}
    specs = []
    for i, s in enumerate(seed["spots"]):
        souls = [g for g in s["gets"] if g[0].endswith("soul")]
        if s.get("x") is None or not souls or (s["area"], s["room"]) in DONE or s["area"] not in GROUPS[group]:
            continue
        spot = (s["area"], s["room"], s["x"], s["y"])
        specs.append((spot, gets[i], [nm[a][b] for a, b in gets[i]], bool(hid.get(spot))))
    only = os.environ.get("SOMA_CANISTERS_ONLY")         # a debugging aid: "area/room,..."
    if only:
        specs = [x for x in specs if "%d/%d" % x[0][:2] in only.split(",")]
    res["canisters"] = len(specs)
    want(only or len(specs) == {"a": 13, "b": 10}[group], "%d canisters in group %s", len(specs), group)
    p = Play.__new__(Play)
    p.t = T.Tracer(img_path, os.path.join(out, "tmp"), timeout=110)
    p.delta, p.pages = delta, {}
    t = p.t
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(bytes(block), 320, 80) is not None, "the probe could not write his record")
        model = crossings.resolve(crossings.load(), layout.load())
        aid = p.exit_to(crossings.parse_arrival(ARRIVAL, model))
        want(aid is not None and p.fusion_lit(), "no arrival on the station (%r)", aid)
        res["rooms"] = []
        for spot, things, names, hidden in specs:
            r = take(t, img, rom, want, spot, things, names, hidden)
            res["rooms"].append(r)
            if r.get("shown") is None:
                t.shot(os.path.join(out, "fail-%d-%d.png" % spot[:2]))
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=lambda o: o.hex() if isinstance(o, bytes) else str(o))
    return not problems, res


CHECKS = {"soma-canisters-a": lambda: soma_canisters("soma-canisters-a", "a"),
          "soma-canisters-b": lambda: soma_canisters("soma-canisters-b", "b")}
