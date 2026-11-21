"""Round 6's playtest batch (docs/design/m8-soma-pickups.md 47; the lead, 2026-11-21): "Canisters should be breakable
via slide, divekick, and any other ability that has the capacity to do damage", "Panther should also break canisters
as should all blue souls" (src/soma/pickups.c soma_pk_box, called by combat.c attack_box, sc_kick_box, screw_touch and
sc_slide_blocks); and "Elfin Robe label has the wrong color" (pickups.c cn_box_over: a canister standing in the box's
sprite graphics slot stands aside while the box is up).

soma-canister-hits  The hero image with --soma-pickups (as soma-kago builds it: the bare MARS base, the hero units, the
                    test unit hero-probe). One tracer session, about 30 s: New with SOMA, the probe's hand-over with his
                    record from Aria's player block (Malphas, Skeleton Blaze, Black Panther and Catoblepas owned besides
                    the seed's start: Grave Keeper and Kicker Skeleton), MP 400; his abilities 0x0F.
  hits   Main Deck room 73's canister (row 51, block (6, 10): two blocks of floor to its left, four rows of air
         over it: the soma-canister-break check's room), taken four times: before each, MARS's collected bit of its
         minor location cleared and the room loaded again through its door 170 (struct Ht +0 holds it again), then
           slide    from block (4, 10), RIGHT tapped, DOWN, DOWN+A: his slide's front (by 5);
           kick     held in the air over it (feet at row 7), A (the double jump), then DOWN+A with no direction: the
                    dive kick's box (by 4);
           panther  Black Panther equipped (his record +0x0E, combat.c struct Guard +1), from (4, 10), R+RIGHT held: his
                    dash (screw_touch, by 6, or its touch through attack_box, by 3);
           clouds   Catoblepas equipped, from (4, 10) facing right, R held: its clouds (attack_box, by 3).
         Each: taken within 90 frames (struct Ht +4 takes +1), by the way named (Ht +7, the last taking's `by`), never
         by his swing's box (1) or a block test (2); the box then closed with A.
  box    Sector 4 room 38 through its door: its canister (row 86) stands in the sprite graphics slot the box takes (6);
         Elfin Robe's spot (42, 5) touched: on every frame of the box from its third, the canister is not held (struct
         Cn +0xD 0: it stands aside) and the box row's colour 15 is not the canister's (Aria's row 8 colour 15, 0x7FFF).
  full   Main Deck room 69 and Sector 4 room 6 (the lead: "The soul canister in animals had a broken graphic", "The
         canister at the bottom middle of Eastern Reservoir ... is graphically wrong"), whose sets take every slot: the
         room loaded through its door, its hidden spot (4/6's) revealed as MARS's RevealTank does, Soma two blocks
         before it for 60 frames: the canister in the second slot of the set's message box (sprite 0x21, read from
         gSpritesetSpriteIds), its five entries drawn, held (until the batch P6's picture stood there).
Mutations (SOMA_HITS_MUTATE): nohits (SOMA_MUT_PK_BOX_HITS: only his swing and his block tests strike a canister, as
before the batch): hits fails; overbox (SOMA_MUT_PK_CAN_OVER_BOX: the canister over the box, as before): box fails;
nobanner (SOMA_MUT_PK_CAN_NO_BANNER_SLOT: P6's picture where the set takes every slot, as before): full fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import soma_quarantine_bay as Q
from . import soma_visitor as V
from .soma_life import Play
from .soma_pickups import HT, TANKS_COLLECTED
from .soma_canisters import ARRIVAL, door_into, minor_index, SEED, ROOM_TANKS

import crossings  # noqa: E402
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"nohits": "SOMA_MUT_PK_BOX_HITS", "overbox": "SOMA_MUT_PK_CAN_OVER_BOX",
               "nobanner": "SOMA_MUT_PK_CAN_NO_BANNER_SLOT"}
ABIL, SOMA_MP = 0x03006022, 0x03006032
GUARD = 0x030061C4                       # combat.c struct Guard: +0 a blue soul out, +1 which
CN = 0x03006500                          # pickups.c struct Cn: +1 slot, +0xD held
SPRITES, SPR = 0x03000140, 0x38
PANTHER, CATOBLEPAS = 3, 9               # blue souls (his record +0x0E: the equipped blue soul's number)
HIT_ROOM = (0, 73, 170, 6, 10)           # area, room, a door into it, the canister's block (Main Deck room 73)
BOX_ROOM = (4, 38, 42, 5)                # Elfin Robe's spot in the room of row 86's canister
CAN_WHITE = 0x7FFF                       # Aria's row 8 colour 15 (the canister body's), measured over the box


def soul_bits(block, kind_off, n):
    block[kind_off + n // 2] |= 0x10 if n & 1 else 0x01


def at(t, bx, row, frames=4, keys="none"):
    for _ in range(frames):
        t.write(Q.F_X, 16, bx * 64 + 32)
        t.write(Q.F_Y, 16, (row + 1) * 64 - 1)
        t.keys(keys)
        t.run(1)


def take_one(t, img, how):
    area, room, door, bx, by = HIT_ROOM
    idx = minor_index(img, area, room, bx, by)
    a = TANKS_COLLECTED + idx // 8
    t.write(a, 8, t.read(a, 8) & ~(1 << (idx % 8)) & 0xFF)
    loaded = Q.load_room_from(t, area, door)
    t.run(10)
    t.write(SOMA_MP, 16, 400)
    t0, cans = t.read(HT + 4, 8), t.read(HT, 8)
    r = {"how": how, "loaded": loaded, "cans": cans}
    if how == "slide":
        at(t, 4, by, 6)
        at(t, 4, by, 2, "RIGHT")
        seq = [("DOWN", 3), ("DOWN+A", 3), ("DOWN", 60)]
    elif how == "kick":
        at(t, bx, 7, 3)
        seq = [("A", 3), ("none", 14), ("DOWN+A", 2), ("none", 60)]
    elif how == "panther":
        t.write(V.HBUF + 0x10 + 0x0E, 8, PANTHER)
        t.write(GUARD + 1, 8, PANTHER)
        at(t, 4, by, 6)
        seq = [("R+RIGHT", 60)]
    else:
        t.write(V.HBUF + 0x10 + 0x0E, 8, CATOBLEPAS)
        t.write(GUARD + 1, 8, CATOBLEPAS)
        at(t, 4, by, 6)
        at(t, 4, by, 2, "RIGHT")
        seq = [("R", 60)]
    f, took, trail = 0, None, []
    for k, n in seq:
        t.keys(k)
        for _ in range(n):
            t.run(1)
            f += 1
            if f % 6 == 0:
                trail.append((t.read(Q.F_X, 16) // 16, t.read(Q.F_Y, 16) // 16, t.read(0x03006023, 8)))
            if took is None and t.read(HT + 4, 8) != t0:
                took = f
        if took is not None:
            break
    t.keys("none")
    r.update(took_at=took, by=t.read(HT + 7, 8), takes=(t.read(HT + 4, 8) - t0) & 0xFF, trail=trail[:14],
             ht=bytes(t.mem(HT, 16)).hex())
    for i in range(400):                         # the box: closed with A
        up = any(t.read(SPRITES + SPR * j, 16) & 1 and t.read(SPRITES + SPR * j + 0x1D, 8) == 0x21 for j in range(24))
        if i > 30 and not up:
            break
        t.keys("A" if i % 30 == 29 else "none")
        t.run(1)
    t.keys("none")
    t.write(GUARD, 8, 0)
    t.write(GUARD + 1, 8, 0)
    t.run(10)
    return r


def box_step(t, img):
    area, room, bx, by = BOX_ROOM
    r = {"loaded": Q.load_room_from(t, area, door_into(img, area, room))}
    at(t, 20, 10, 60)                            # (the room's canister on screen first: its slot chosen)
    t.run(5)
    r["cn_slot"] = t.read(CN + 1, 8)
    frames = []
    at(t, bx, by, 10)
    for f in range(160):
        bn = [j for j in range(24) if t.read(SPRITES + SPR * j, 16) & 1 and t.read(SPRITES + SPR * j + 0x1D, 8) == 0x21]
        if bn:
            g = t.read(SPRITES + SPR * bn[0] + 0x1F, 8) & 7
            frames.append({"gfx": g, "held": t.read(CN + 0xD, 8),
                           "c15": t.read(0x05000200 + 32 * (8 + g) + 30, 16)})
        t.keys("A" if f % 40 == 39 and bn else "none")
        t.run(1)
    t.keys("none")
    r["frames"] = len(frames)
    r["box_gfx"] = sorted({x["gfx"] for x in frames})
    r["held_on"] = sum(1 for x in frames[2:] if x["held"])
    r["white_on"] = sum(1 for x in frames[2:] if x["c15"] == CAN_WHITE)
    r["c15"] = hex(frames[min(30, len(frames) - 1)]["c15"]) if frames else None
    return r


FULL_ROOMS = ((0, 69, 29, 29), (4, 6, 22, 29))   # the sets that take every slot (soma-canisters' counts)
SET_IDS, SET_SLOTS = 0x03000680, 0x0300068F    # mf gSpritesetSpriteIds[15], gSpritesetSpriteGfxSlots[15]


def full_step(t, img, out):
    """The rooms whose set takes every sprite graphics slot: the canister in the set's message box's second slot,
    drawn (its five entries; a hidden spot revealed first, as MARS's RevealTank)."""
    res = {}
    for area, room, bx, by in FULL_ROOMS:
        r = res["%d/%d" % (area, room)] = {"loaded": Q.load_room_from(t, area, door_into(img, area, room))}
        t.run(5)
        ids, slots = bytes(t.mem(SET_IDS, 15)), bytes(t.mem(SET_SLOTS, 15))
        r["banner_slot"] = next((slots[i] & 7 for i in range(15) if ids[i] == 0x21), None)
        k = [j for j in range(3) if t.read(ROOM_TANKS + 4 * j + 2, 8) == minor_index(img, area, room, bx, by)]
        if k and Q.block(t, 0x18, bx, by) in (0x64, 0x65, 0x66, 0x69, 0x6A, 0x6B):   # hidden: as MARS's RevealTank
            data, stride = t.read(Q.LAYERS + 0x18, 32), t.read(Q.LAYERS + 0x18 + 4, 16)
            t.write(data + 2 * (by * stride + bx), 16, 0x801C + k[0])
            bg1, s1 = t.read(Q.LAYERS + 8, 32), t.read(Q.LAYERS + 8 + 4, 16)
            t.write(bg1 + 2 * (by * s1 + bx), 16, 0x53 + k[0])                      # MARS's alternate metatile
            r["revealed"] = True
        at(t, bx - 2, by, 60)
        r["cn"] = {"slot": t.read(CN + 1, 8), "entries": t.read(CN + 0xC, 8), "held": t.read(CN + 0xD, 8)}
        t.shot(os.path.join(out, "full-%d-%d.png" % (area, room)))
    return res


def soma_canister_hits(check="soma-canister-hits", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_HITS_MUTATE", "")
    img_path, info = C.build_variant(check + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                                     hero_screen=True, hero_units=True, test_hooks="hero-probe", soma_pickups=SEED,
                                     defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None,
                                     **C.base_opts(base))
    img = open(img_path, "rb").read()
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    p = Play(img_path, out, "tmp")
    t = p.t
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        for n in (1, 2, 3):                          # Skeleton Blaze, Malphas, Kicker Skeleton owned and switched on
            soul_bits(block, 0x136, n)
            block[0x13A] |= 1 << n
        soul_bits(block, 0xF8, PANTHER - 1)          # Black Panther, Catoblepas (a blue soul's nibble at byte - 1)
        soul_bits(block, 0xF8, CATOBLEPAS - 1)
        want(p.put_record(bytes(block), 320, 400) is not None, "the probe could not write his record")
        model = crossings.resolve(crossings.load(), layout.load())
        aid = p.exit_to(crossings.parse_arrival(ARRIVAL, model))
        want(aid is not None and p.fusion_lit(), "no arrival on the station (%r)", aid)
        t.write(ABIL, 8, t.read(ABIL, 8) | 0x0F)
        res["abilities"] = t.read(ABIL, 8)
        hits = res["hits"] = []
        for how, ok_by in (("slide", (5,)), ("kick", (4,)), ("panther", (6, 3)), ("clouds", (3,))):
            r = take_one(t, img, how)
            hits.append(r)
            t.shot(os.path.join(out, "hit-%s.png" % how))
            want(r["loaded"] == list(HIT_ROOM[:2]) and r["cans"], "%s: the canister not there: %r", how, r)
            want(r["took_at"] is not None and r["takes"] == 1 and r["by"] in ok_by, "hits: the %s did not break the "
                 "canister (Ht `by` %s wanted): %r", how, ok_by, r)
        b = res["box"] = box_step(t, img)
        t.shot(os.path.join(out, "box.png"))
        want(b["loaded"] == list(BOX_ROOM[:2]) and b["cn_slot"] in b["box_gfx"] and b["frames"] > 20,
             "box: not the room where the canister holds the box's slot: %r", b)
        want(b["held_on"] == 0 and b["white_on"] == 0, "box: the canister did not stand aside while the box was up "
             "(held on %d frames, the box's colour 15 the canister's on %d): %r", b["held_on"], b["white_on"], b)
        full = res["full"] = full_step(t, img, out)
        for name, r in full.items():
            bs = r["banner_slot"]
            want(bs is not None and r["cn"] == {"slot": bs + 1, "entries": 5, "held": 1}, "full %s: the canister not "
                 "drawn in the set's message box's second slot (its slot %s): %r", name, bs, r)
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1)
    return not problems, res


CHECKS = {"soma-canister-hits": soma_canister_hits}
