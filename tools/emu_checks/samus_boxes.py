"""Her weapons reach each enemy's own box, not one box for all of them (the lead's play reports of 2026-11-15,
"Yes, I've noticed that and it does seem important"; docs/design/m5-samus-castle.md 30.3 and 36).

Aria reads what the player's attack may reach from the hitbox table: the **second** four bytes of the entry at
0x03001A58 + 8 * ent[0x73] -- an x offset, a y offset (both signed), a width and a height -- laid out from the
entity's position at +0x42/+0x46 and mirrored by its +0x58 bit 6 across and bit 7 down, with a width or height
of exactly 1 meaning "no box" (cvaos sub_08041BDC, which hands 0x03001A5C + 8 * ent[0x73] to sub_080417A0; the
entry's first four bytes are the entity's own attack box, which sub_08041864 compares against another's +4).
Her hit pass used the same 16 x 32 box about every entity instead.

samus-boxes-mars-demo   The demo image of `make demo-mars`. One tracer session, under a minute, in two rooms
reached by Aria's room request:
  * 00-10, whose 240 HP enemy is 44 x 52 where the assumed box was 16 x 32;
  * 06-10, the Clock Tower's gear room.
Judged, against Aria's own table read from the running game in the same frames and never against a figure of
ours:
  - for **every** live enemy in both rooms, the box her hit pass uses (published at WPN+0x8A for the slot asked
    for at WPN+0x88) is exactly the box Aria's own test would build from the entry;
  - she **hits** 00-10's enemy with a beam fired at a height its own box holds and the assumed box does not
    (the assumed box ends 20 px below its top);
  - and the same shots take nothing when that enemy is held 120 px lower, which is what says the probe can
    tell a miss at all.
Mutation:
  SAMUS_BOXES_MUTATE=box16 (SM_MUT_BOX_16x32)   the one box for all of them, as before 2026-11-15: the
                                                published boxes are not Aria's and the high shot never lands.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H

import sram_trace as T  # noqa: E402

SB = 0x02035800
SD = SB + 0x1244
EQ = SB + 0x1310
PROJ = SB + 0x960                  # her Fusion projectile array in the swap buffer, 16 entries of 0x20
WPN = 0x0203DD00
P0 = 0x020004E4
TABLE = 0x03001A58                 # cvaos: 8 bytes an entry, +0 its attack box, +4 its hurt box
CAM_X, CAM_Y = 0x0200A09A, 0x0200A09E
ARIA_HP = 0x0201327A
ROOMS = ((0, 10), (6, 10))
BIG = (0, 10)                      # the room whose enemy is 44 x 52
GUN = 21                           # px: her beam leaves her about this far above her feet (measured)


def s8(v):
    return v - 0x100 if v & 0x80 else v


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def aria_box(t, ent):
    """The entity's own hurt box in Aria room pixels, as cvaos sub_080417A0 builds it."""
    b = t.mem(TABLE + 8 * t.read(ent + 0x73, 8) + 4, 4)
    if b[2] == 1 or b[3] == 1:
        return None
    ex = s16(t.read(ent + 0x42, 16)) + t.read(CAM_X, 16)
    ey = s16(t.read(ent + 0x46, 16)) + t.read(CAM_Y, 16)
    f = t.read(ent + 0x58, 8)
    x1, x0 = (ex - s8(b[0]), ex - s8(b[0]) - b[2] + 1) if f & 0x40 else (ex + s8(b[0]) + b[2] - 1, ex + s8(b[0]))
    y1, y0 = (ey - s8(b[1]), ey - s8(b[1]) - b[3] + 1) if f & 0x80 else (ey + s8(b[1]) + b[3] - 1, ey + s8(b[1]))
    return {"entry": list(b), "box": [x0, y0, x1, y1]}


def live_enemies(t):
    out = []
    for e in range(0x1B, 0x49):
        ent = P0 + e * 0x84
        if t.read(ent, 32) and t.read(ent + 0x34, 16) > 0:
            out.append((e, ent))
    return out


def fire(t, n=1):
    """Keep something of hers alive, so the hit pass (and its publishing) runs."""
    for f in range(n):
        t.cmd("keys B" if f % 6 == 0 else "keys none")
        t.run(1)


def published(t, slot, ent, n=14):
    """The box her hit pass uses for this slot, with the entity frozen where it stands so that Aria's own box
    can be built from the same position (a flying enemy moves a pixel a frame)."""
    t.write(WPN + 0x88, 8, slot)
    t.write(WPN + 0x84, 32, 0)
    px, py = t.read(ent + 0x42, 16), t.read(ent + 0x46, 16)
    for f in range(n):
        t.write(ent + 0x42, 16, px)
        t.write(ent + 0x46, 16, py)
        t.cmd("keys B" if f % 6 == 0 else "keys none")
        t.run(1)
    t.cmd("keys none")
    t.write(ent + 0x42, 16, px)
    t.write(ent + 0x46, 16, py)
    if not t.read(WPN + 0x84, 32):
        return None
    return [s16(t.read(WPN + 0x8A + i * 2, 16)) for i in range(4)]


def shot_probe(t, ent, y, dy=0, frames=48):
    """Her beam at one height against a frozen enemy: the heights the shots really took, and its HP. `dy`
    holds the enemy that many pixels lower, which is the same probe with its box out of the way."""
    hp0 = t.read(ent + 0x34, 16)
    px, py = t.read(ent + 0x42, 16), (t.read(ent + 0x46, 16) + dy) & 0xFFFF
    ex = s16(px) + t.read(CAM_X, 16)
    left = ex > 110
    hx, face = (ex - 70, 0x10) if left else (ex + 70, 0x20)
    drops, seen, xs = 0, [], []
    for f in range(frames):
        t.write(ent + 0x42, 16, px)                    # frozen where it stands for the probe
        t.write(ent + 0x46, 16, py)
        t.write(ent + 0x2D, 8, 0)                      # its flash, and Aria's "already hit me" record
        for k in (0x74, 0x75, 0x76, 0x78, 0x79, 0x7A):
            t.write(ent + k, 8, 0)
        t.write(SD + 0x16, 16, (hx + 64) * 4)
        t.write(SD + 0x18, 16, (y + GUN) * 4)
        t.write(SD + 0x1A, 16, 0)
        t.write(SD + 0x1C, 16, 0)
        t.write(SD + 0x12, 16, face)                   # mf gSamusData.direction
        t.write(EQ, 16, 900)
        t.write(EQ + 0x0A, 8, 0)                       # the plain beam: a Wave Beam's shots wander 20 px
        t.cmd("keys B" if f % 6 == 0 else "keys none")
        t.run(1)
        for i in range(16):
            pr = PROJ + i * 0x20
            if t.read(pr, 8) & 1 and t.read(pr + 0x0F, 8) not in (15, 16, 17):
                seen.append(t.read(pr + 0x08, 16) / 4.0)
                xs.append(t.read(pr + 0x0A, 16) / 4.0 - 64)
        hp = t.read(ent + 0x34, 16)
        if hp < hp0:
            drops += 1
        t.write(ent + 0x34, 16, hp0)                   # keep it alive for the whole probe
    t.cmd("keys none")
    return {"aimed at": y, "the enemy held": dy, "frames it lost HP": drops,
            "shot heights": [min(seen), max(seen)] if seen else None,
            "shots reached x": [min(xs), max(xs)] if xs else None}


def session(img, out, P):
    from .crossing_progress import aria_room_request
    t = T.Tracer(img, os.path.join(out, "tmp-S"), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "S: New as SAMUS")
        W.ride_in(p, P, "S: New")
        W.step_off_and_board(p, 0, P, "S: board")
        W.elevator_to_castle(p, P, "S: elevator -> 00-04")
        for sec, rm in ROOMS:
            aria_room_request(t, sec, rm, 120, 120)
            p.run(30)
            for _ in range(300):
                p.run(2)
                if t.read(C.A_MENU, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1:
                    break
            t.run(40)
            t.write(ARIA_HP, 16, 900)
            t.write(EQ, 16, 900)
            t.write(EQ + 2, 16, 999)
            t.write(SD + 5, 8, 0xFF)
            rows = []
            for slot, ent in live_enemies(t):
                got = published(t, slot, ent)          # the entity is left frozen where its box was published
                a = aria_box(t, ent)
                rows.append({"slot": slot, "hp": t.read(ent + 0x34, 16), "aria": a and a["box"],
                             "entry": a and a["entry"], "the unit's": got})
            res["%02d-%02d" % (sec, rm)] = rows
            if (sec, rm) == BIG and rows:
                ent = P0 + rows[0]["slot"] * 0x84
                a = aria_box(t, ent)
                if a:
                    ey = s16(t.read(ent + 0x46, 16)) + t.read(CAM_Y, 16)
                    assumed = [ey - 32, ey]
                    own = [y for y in range(a["box"][1], a["box"][3] + 1)
                           if not (assumed[0] <= y <= assumed[1])]
                    aim = own[len(own) // 2] if own else None
                    res["its own box only"] = shot_probe(t, ent, aim) if aim is not None else None
                    res["the same shots, its box 120 px lower"] = (shot_probe(t, ent, aim, dy=120)
                                                                   if aim is not None else None)
                    res["the probe's enemy"] = {"slot": rows[0]["slot"], "aria": a["box"], "assumed y": assumed}
            t.shot(os.path.join(out, "%02d-%02d.png" % (sec, rm)))
    finally:
        t.close()
    return res


def samus_boxes(check="samus-boxes-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_BOXES_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    defines = {"box16": {"SM_MUT_BOX_16x32": 1}}.get(mut)
    if defines:
        opts["defines"] = defines
    img, _ = C.build_variant("boxes-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    s = session(img, out, P)
    res["S"] = s
    seen = 0
    for sec, rm in ROOMS:
        rows = s.get("%02d-%02d" % (sec, rm)) or []
        want(rows, "no enemy was alive in %02d-%02d, so the room proves nothing", sec, rm)
        for r in rows:
            if r["aria"] is None or r["the unit's"] is None:
                continue
            seen += 1
            want(r["the unit's"] == r["aria"],
                 "%02d-%02d slot %02X: her hit pass uses the box %r where Aria's own test builds %r from its "
                 "entry %r (0x03001A58 + 8 * its +0x73, +4)", sec, rm, r["slot"], r["the unit's"], r["aria"],
                 r["entry"])
    want(seen >= 3, "only %d live enemies had a box to compare, so this proves little", seen)
    own = s.get("its own box only") or {}
    above = s.get("the same shots, its box 120 px lower") or {}
    want(own.get("frames it lost HP"),
         "S: a beam fired at %r, a height %02d-%02d's enemy's own box holds and the assumed 16 x 32 box does "
         "not (%r), never took its HP: %r", own.get("aimed at"), BIG[0], BIG[1], s.get("the probe's enemy"), own)
    want(own.get("shots reached x") and not above.get("frames it lost HP"),
         "S: the same beam took its HP with its box held 120 px lower (%r), so the probe above says nothing "
         "about where the box is", above)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-boxes-mars-demo": samus_boxes}
