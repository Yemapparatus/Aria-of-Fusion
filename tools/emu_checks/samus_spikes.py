"""Aria's spikes under Samus (the lead's play report of 2026-11-13: "Samus doesn't respond to spikes, she phases
through"; src/samus/samus.c spike_check; docs/design/m5-samus-castle.md 10).

Aria's collision byte carries a floor effect on a flat cell: when (b & 0xC4) == 4 its type is (b & 0x30) >> 4, and
types 1, 2 and 3 are spikes (measured; type 0 costs no HP). The bridge that answers Fusion's terrain questions for
her dropped those bits, so she walked over them.

samus-spikes-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute, each in the
room that holds the cell, reached by its own header pointer (the room list at vanilla 0x0850E9AC, entry by index,
plus ARIA_DELTA) rather than by a route:
  N  New as SOMA, Aria's own hero: the yardstick. He stands on the spike cell and on a plain floor cell of the
     same room, 200 frames each.
  S  New as SAMUS, her suits cleared so that her defence is Soma's own at level 1 (life.c DEF_BASE 11), on the
     same two cells.
Each session then stands on the floor of the Clock Tower's spike corridor (room 159), which is the other kind of
hurting cell: effect type 0 (0x04), where room 251's is type 1 (0x14). That probe does not pin either hero to a
cell -- it puts them in the room and lets them land on the spikes -- so its "placed" record is only a note of what
the unit saw on the way down; what is judged is what each hero loses.
Judged, against what Aria did to its own hero in the same run and never against a figure of ours:
  - on the spike cell he loses HP in even steps and she loses energy; on the plain cell neither loses anything;
  - the damage Aria computed for her hit (life.c L_LAST_D) is the figure it took off him, because their defences
    are equal there;
  - her own loss is half of it (decision H4), and her hits are as far apart as his (Aria hurts its own hero every
    50 frames on a spike; the unit keeps that cadence).
A fourth probe (m5 32) spin-jumps her along room 159's spike floor with the unit's own 50-frame timer held off
except on the frames she is Screw Attacking over a hazard cell: every hit the unit makes then falls due in one of
Fusion's damaging poses, and must cost her the same 60 energy that standing on the same floor costs her.
Mutations:
  SAMUS_SPIKES_MUTATE=none  (SM_MUT_NO_SPIKES)     she takes nothing: S fails.
  SAMUS_SPIKES_MUTATE=screw (SM_MUT_SCREW_PROOF)   the contact protection of weapons.c stops the spikes again,
                                                   as it did until 2026-11-15: the hits are counted and her
                                                   energy does not move.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .save_survival import aria_wait_control

import layout  # noqa: E402
import sram_trace as T  # noqa: E402

A_ROOM_REQ = (0x020003F8, 0x020003FC, 0x02000400)
ROOM_LIST = 0x0850E9AC             # vanilla: the room header pointers, one per room index
HP = 0x0201327A                    # Aria's HP word: Soma's HP, and her energy one for one
SB = 0x02035800
EQ = SB + 0x1310                   # her gEquipment in the swap buffer: +0 energy, +2 max, +0x0C the suits
HER_POS = (SB + 0x1244 + 0x16, SB + 0x1244 + 0x18)   # her gSamusData x and y, sub-pixels
SPIKE_HITS, SPIKE_SEEN, SPIKE_BELOW = 0x0203F628, 0x0203F631, 0x0203F632
LIFE_LAST_D = 0x0203F624           # life.c L_LAST_D: Aria's damage of the last hit on her, before the halving
X_OFF = 64                         # her own pixels are the room's plus this
FRAMES = 120                       # three hazard hits at Aria's 50-frame cadence
# room index, the spike cell (room px, her feet), a plain floor cell of the same room
SPIKE_ROOM, SPIKE_AT, PLAIN_AT = 251, (36, 172), (12, 28)
# Aria has two kinds of hurting floor, and they are different cells: 0x14 (effect type 1) in room 251 above, and
# 0x04 (type 0) on the floor of the Clock Tower's spike corridor, room 159. Both end at the same DamagePlayer in
# Aria's own hero's code (m5-samus-castle.md 13); the unit hurt her on type 1 and not on type 0 until 2026-11-14,
# so the spikes the lead met in the Clock Tower still did nothing to her after the first repair.
TYPE0_ROOM, TYPE0_AT = 159, (120, 143)


def spike_byte(b):
    """A cell that hurts: a floor effect of type 0 or 1 (m5-samus-castle.md 13; types 2 and 3 carry)."""
    return (b & 0xC4) == 4 and ((b & 0x30) >> 4) <= 1


def stand(t, hdr, x, y, samus, tries=2):
    """Up to `tries` whole re-entries: a room change now and then leaves her somewhere else."""
    for k in range(tries):
        got = stand_once(t, hdr, x, y, samus)
        if not samus or (isinstance(got, dict) and got.get("dy") is not None):
            return got
    return got


def stand_once(t, hdr, x, y, samus):
    """Put the hero in the room and on the cell; returns what the unit saw under her, or None."""
    t.write(C.A_ROOM, 32, 0)                       # so the wait below is for a real re-entry, not the room she
    t.write(A_ROOM_REQ[0], 32, hdr)                # is already standing in
    t.write(A_ROOM_REQ[1], 32, 0)
    t.write(A_ROOM_REQ[2], 32, (x & 0xFFFF) | ((y & 0xFFFF) << 16))
    t.write(C.A_MENU + 1, 8, 0)
    t.write(C.A_MENU, 8, 8)
    t.until(600, C.A_ROOM, 32, "==", hdr)
    aria_wait_control(t, 900)
    t.run(20)
    if not samus:
        t.write(HP, 16, 900)
        return True
    t.write(EQ + 2, 16, 999)                       # her energy first: a hazard hit costs 60, and placing her on
    t.write(EQ, 16, 900)                           # the spike with 99 would kill her before the watch begins
    t.write(HP, 16, 900)
    t.run(2)
    tried = []
    for dy in (0, 4, 8, 12, -4, -8, 16, 20):       # her feet, until the unit reports the cell under them
        for _ in range(6):
            t.write(HER_POS[0], 16, (x + X_OFF) * 4)
            t.write(HER_POS[1], 16, (y + dy) * 4)
            t.run(1)
        tried.append("dy %d at (%d,%d): 0x%02X/0x%02X" % (dy, t.read(HER_POS[0], 16) // 4 - X_OFF,
                                                          t.read(HER_POS[1], 16) // 4,
                                                          t.read(SPIKE_SEEN, 8), t.read(SPIKE_BELOW, 8)))
        if spike_byte(t.read(SPIKE_SEEN, 8)) or spike_byte(t.read(SPIKE_BELOW, 8)):
            return {"dy": dy, "cells": "0x%02X/0x%02X" % (t.read(SPIKE_SEEN, 8), t.read(SPIKE_BELOW, 8))}
    return {"dy": None, "tried": tried}


def stand_and_watch(t, samus):
    """FRAMES frames where she is: every fall of the figure that is her life, and the frames it fell on."""
    live = EQ if samus else HP
    t.write(HP, 16, 900)
    if samus:
        t.write(EQ + 2, 16, 999)
        t.write(EQ, 16, 900)
    t.run(4)
    drops, frames, prev = [], [], t.read(live, 16)
    spiked, hits0 = [], t.read(SPIKE_HITS, 32) if samus else 0
    for f in range(FRAMES):
        t.run(1)
        v = t.read(live, 16)
        if v < prev:
            drops.append(prev - v)
            frames.append(f)
        prev = v
        if samus:                                   # the frames the unit itself called a spike hit
            now = t.read(SPIKE_HITS, 32)
            if now > hits0:
                spiked.append(f)
                hits0 = now
    # her rooms hold enemies too, so what is judged is the hits the unit made, not every fall of the figure
    own = spiked if samus else frames
    gaps = [b - a for a, b in zip(own, own[1:])]
    return {"drops": drops, "frames": frames, "spike_frames": spiked, "gaps": gaps,
            "aria_damage": t.read(LIFE_LAST_D, 16) if samus else None,
            "hits_counted": t.read(SPIKE_HITS, 32) if samus else None}


SD = SB + 0x1244                   # her gSamusData in the swap buffer
SPIKE_TIMER = 0x0203F630           # samus.c: frames until the next hazard hit
P0 = 0x020004E4                    # cvaos: Aria's player entity, slot 0 (+0x1E its invulnerability counter)
SCREW, SPARK = 30, 36              # mf SPOSE_SCREW_ATTACKING, SPOSE_SHINESPARKING


def screw_over_spikes(t):
    """m5 32 (the lead, 2026-11-15: "sometimes they don't damage if entering while spinning it seems?").

    Her hit pass holds Aria's invulnerability counter of the player up while she is in one of Fusion's damaging
    poses, so that Aria does not take her contact with the enemies she is hurting -- and the spike's hit goes to
    the same DamagePlayer. She spin-jumps along the Clock Tower's spike floor; the unit's own 50-frame timer is
    held off except on the frames she is Screw Attacking (or shinesparking, or boosting) over a hazard cell,
    where it is zeroed, so every hit the unit makes falls due in that state. Each must cost her the same 60 as
    standing on the same floor costs her."""
    # mf SMF_SCREW_ATTACK is bit 3 of gEquipment.suitMiscStatus, and Varia (bit 4) and Gravity (bit 5) are what
    # the hazard figure counts: with the Screw Attack alone it is the lead's 60, as in the Fusion suit.
    t.write(EQ + 0x0C, 8, 0x08)
    t.write(EQ + 0x0D, 8, t.read(EQ + 0x0D, 8) | 0x08)
    # Energy enough for the whole probe (2026-11-15): the probe used to write her energy back to 900 whenever it
    # fell under 300, and that write races her update -- on the timing of the m5 41-44 build it landed on a frame
    # where her update put the old figure back, and the probe read a "drop" of 682. With 1999 it never refills.
    t.write(EQ + 2, 16, 1999)
    t.write(EQ, 16, 1999)
    t.write(HP, 16, 1999)
    t.write(SPIKE_HITS, 32, 0)
    t.write(SPIKE_TIMER, 8, 50)
    t.run(2)
    prev, hits0 = t.read(EQ, 16), t.read(SPIKE_HITS, 32)
    drops, at, forced, poses = [], [], 0, []
    for key, n in [("RIGHT", 6), ("RIGHT+A", 24), ("RIGHT", 10)] * 6:
        t.keys(key)
        for _ in range(n):
            t.run(1)
            pose, boost = t.read(SD + 1, 8), t.read(SD + 6, 8)
            cells = (t.read(SPIKE_SEEN, 8), t.read(SPIKE_BELOW, 8))
            hot = any(spike_byte(c) for c in cells)
            damaging = pose in (SCREW, SPARK) or boost
            if hot and damaging:
                if t.read(SPIKE_TIMER, 8):
                    t.write(SPIKE_TIMER, 8, 0)         # a hit falls due now, in this state
                    forced += 1
                    at.append({"pose": pose, "boost": boost, "cells": ["0x%02X" % c for c in cells],
                               "inv": t.read(P0 + 0x1E, 8)})
            else:
                t.write(SPIKE_TIMER, 8, 50)            # and at no other time
            now = t.read(SPIKE_HITS, 32)
            if now > hits0:
                poses.append(pose)                     # the pose a frame after the hit (its knockback, often)
                hits0 = now
            e = t.read(EQ, 16)
            if e < prev:
                drops.append(prev - e)
            prev = e
            if e < 300:
                t.write(EQ, 16, 900)
                prev = 900
    t.keys("none")
    t.run(10)
    return {"hits": t.read(SPIKE_HITS, 32), "drops": drops, "made due": forced, "made due in": at,
            "in a damaging pose": sum(1 for h in at if h["pose"] in (SCREW, SPARK) or h["boost"]),
            "poses a frame after each hit": poses}


def session(img, out, tag, samus, P):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        if samus:
            H.new_game(p, 0, P, tag + ": New as SAMUS")
            W.ride_in(p, P, tag + ": New")
            W.step_off_and_board(p, 0, P, tag + ": board")
            W.elevator_to_castle(p, P, tag + ": elevator -> 00-04")
        else:
            H.new_game(p, 1, P, tag + ": New as SOMA")
            p.run(120)
        hdr = t.read(C.layout.load().to_combined("aria", ROOM_LIST) + SPIKE_ROOM * 4)
        for name, (x, y) in (("spike", SPIKE_AT), ("plain", PLAIN_AT)):
            placed = stand(t, hdr, x, y, samus)
            if samus:
                t.write(EQ + 0x0C, 8, 0)               # no suits, for the figure the lead set
                t.run(2)
            res[name] = {"placed": placed, **stand_and_watch(t, samus)}
            t.shot(os.path.join(out, "%s-%s.png" % (tag, name)))
        hdr0 = t.read(C.layout.load().to_combined("aria", ROOM_LIST) + TYPE0_ROOM * 4)
        placed0 = stand(t, hdr0, TYPE0_AT[0], TYPE0_AT[1], samus)
        if samus:
            t.write(EQ + 0x0C, 8, 0)
            t.run(2)
        res["type0"] = {"placed": placed0, **stand_and_watch(t, samus)}
        t.shot(os.path.join(out, "%s-type0.png" % tag))
        if samus:
            res["screw"] = screw_over_spikes(t)        # m5 32: a hit due while she is Screw Attacking
            t.shot(os.path.join(out, "%s-screw.png" % tag))
        if samus:
            # the lead, 2026-11-13: "Just make the hazard do 60 damage with Fusion suit and reduce damage by 20
            # for each suit". So 60, 40 with either one of Varia and Gravity, 20 with both.
            res["suits"] = {}
            for suit, bits in (("varia", 0x10), ("gravity", 0x20), ("both", 0x30)):
                p2 = stand(t, hdr, x if False else SPIKE_AT[0], SPIKE_AT[1], True)
                t.write(EQ + 0x0C, 8, bits)
                t.run(2)
                res["suits"][suit] = {"placed": p2, "bits": "0x%02X" % bits, **stand_and_watch(t, True)}
    finally:
        t.close()
    return res


def samus_spikes(check="samus-spikes-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_SPIKES_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    defines = {"none": {"SM_MUT_NO_SPIKES": 1}, "screw": {"SM_MUT_SCREW_PROOF": 1}}.get(mut)
    if defines:
        opts["defines"] = defines
    img, _ = C.build_variant("spikes-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session(img, out, "N", False, P)
    s = session(img, out, "S", True, P)
    res.update({"N": n, "S": s})
    his, hers = n.get("spike") or {}, s.get("spike") or {}
    want(his.get("drops"), "N: Aria's own hero lost nothing on the spike cell (the yardstick): %r", his)
    want(not (n.get("plain") or {}).get("drops"),
         "N: Aria's own hero lost HP on the plain floor cell of the same room, so the room is not a fair test: %r",
         n.get("plain"))
    want(hers.get("drops"), "S: she lost no energy on the spike cell: %r", hers)
    want(not (s.get("plain") or {}).get("drops"),
         "S: she lost energy standing on a plain floor cell: %r", s.get("plain"))
    one = his.get("drops") and min(his["drops"])
    want(one == 35, "N: the spike takes %r off Aria's own hero; 35 wanted, which is Aria's own 2 * 23 - 11 and "
         "says nothing of ours changed what it does to him", one)
    # the lead's figures: 60 in the Fusion suit, less 20 for each of Varia and Gravity
    want(hers.get("drops") and set(d for d in hers["drops"] if d in (60, 40, 20)) == {60},
         "S: in the Fusion suit the spike cost her %r energy a hit; 60 wanted", hers.get("drops"))
    for suit, wanted in (("varia", 40), ("gravity", 40), ("both", 20)):
        r = (s.get("suits") or {}).get(suit) or {}
        got = [d for d in (r.get("drops") or []) if d in (60, 40, 20)]
        want(got and set(got) == {wanted},
             "S: with %s the spike cost her %r energy a hit; %d wanted", suit, r.get("drops"), wanted)
    want(abs(len(hers.get("spike_frames") or []) - len(his.get("drops") or [])) <= 1
         and len(hers.get("spike_frames") or []) >= 2,
         "S: the unit made %r spike hits in %d frames; Aria made %r on its own hero in the same room (one apart "
         "is allowed, because she is put on the cell a few frames later than he lands on it)",
         len(hers.get("spike_frames") or []), FRAMES, len(his.get("drops") or []))
    want(his.get("gaps") and hers.get("gaps") and min(hers["gaps"]) >= min(his["gaps"]) - 2
         and max(hers["gaps"]) <= max(his["gaps"]) + 2,
         "S: her hits are %r frames apart, Aria's own hero's %r", hers.get("gaps"), his.get("gaps"))
    his0, hers0 = n.get("type0") or {}, s.get("type0") or {}
    want(his0.get("drops"), "N: Aria's own hero lost nothing on the type 0 floor of room %d (the yardstick): %r",
         TYPE0_ROOM, his0)
    want(hers0.get("drops") and set(d for d in hers0["drops"] if d in (60, 40, 20)) == {60},
         "S: the type 0 floor of room %d cost her %r energy a hit; 60 wanted, as on the type 1 cell",
         TYPE0_ROOM, hers0.get("drops"))
    sc = s.get("screw") or {}
    want((sc.get("in a damaging pose") or 0) >= 3
         and sc.get("in a damaging pose") == sc.get("made due"),
         "S: the probe made %r spike hits fall due and only %r of them while she was Screw Attacking, "
         "shinesparking or boosting, so it proves nothing about those poses: %r",
         sc.get("made due"), sc.get("in a damaging pose"), sc.get("made due in"))
    want((sc.get("hits") or 0) >= (sc.get("made due") or 0),
         "S: %r hits were made due while she was in one of Fusion's damaging poses and the unit made %r",
         sc.get("made due"), sc.get("hits"))
    want(sc.get("hits") and len([d for d in (sc.get("drops") or []) if d == 60]) >= sc["hits"],
         "S: %r spike hits while she was in one of Fusion's damaging poses cost her %r energy; 60 a hit wanted, "
         "the same as standing on the same floor. Her hit pass holds Aria's invulnerability counter of the "
         "player up in those poses (weapons.c), and Aria's DamagePlayer then refuses the hazard: the unit counts "
         "the hit, her energy does not move (m5 32)", sc.get("hits"), sc.get("drops"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-spikes-mars-demo": samus_spikes}
