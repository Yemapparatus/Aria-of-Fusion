"""Aria's petrification holds her as it holds its own hero (the lead, 2026-11-15, "I also want to get
petrification working as well", and of 2026-11-13, the cockatrice's attack not paralysing Samus;
docs/design/m5-samus-castle.md 37).

Aria keeps the player's status ailments in a word of its own (0x02013270; bit 2 is stone) with a counter for
each (0x02013272, 0x02013274, 0x02013276). A hit whose attack word carries the status sets both in DamagePlayer
(vanilla 0x080218FE, the counter from the table at 0x080E1338); its own hero reads that bit at the top of his
update and goes into his stone state (0x0801B414, state 0x0F), and the status step at the end of his update
(sub_08021994) takes the buttons pressed off the counter and ends it. Neither runs for her, and life.c put the
ailments back to Soma's on every hit, so a Medusa Head's gaze did nothing to her at all.

samus-stone-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute, in the
Clock Tower's gear room 06-10 (reached by Aria's room request), which carries three Medusa Heads:
  N  New as SOMA, Aria's own hero: the yardstick -- that the room petrifies a hero at all, that the bit stays
     while nothing is pressed, and how long mashing takes to end it.
  S  New as SAMUS: the same, and that she cannot move while it holds her.
Judged, against what Aria does to its own hero in the same room:
  - N: the gaze sets the bit and his state becomes 0x0F (else the room proves nothing);
  - N and S: with nothing pressed the bit stays set for at least 100 frames;
  - S: holding a direction moves her no more than a pixel while the bit is set;
  - S: mashing ends it in about the frames it takes him (within 20).
Mutations:
  SAMUS_STONE_MUTATE=none (SM_MUT_NO_STONE)      her update ignores the bit and never calls Aria's status step,
                                                 as before 2026-11-15: she walks away while stone and nothing
                                                 ends it.
  SAMUS_STONE_MUTATE=wipe (SM_MUT_NO_AILMENTS)   life.c puts the ailments back to Soma's on every hit again:
                                                 the bit is gone the frame after the gaze sets it.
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
P0 = 0x020004E4
ARIA_HP = 0x0201327A
STATUS = 0x02013270                # cvaos: the player's status bits (bit 2 stone)
TIMER = 0x02013276                 # its stone counter
STATE = P0 + 0x0A                  # the player entity's state byte; 0x0F is Aria's stone state
CAM_X, CAM_Y = 0x0200A09A, 0x0200A09E
ROOM = (6, 10)
MASH = ("LEFT", "none", "RIGHT", "none", "A", "none", "B", "none")


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def hero_x(t, samus):
    if samus:
        return t.read(SD + 0x16, 16) / 4.0 - 64
    return s16(t.read(P0 + 0x42, 16)) + t.read(CAM_X, 16)


def watch(t, samus, P, tag):
    """Wait for a gaze, then hold still, then hold a direction, then mash."""
    res = {}
    for f in range(400):                               # the gaze, with nothing pressed
        t.cmd("keys none")
        t.run(1)
        t.write(ARIA_HP, 16, 900)
        if samus:
            t.write(EQ, 16, 900)
        if t.read(STATUS, 16) & 4:
            res["petrified after"] = f
            break
    else:
        res["petrified after"] = None
        return res
    res["its counter"] = t.read(TIMER, 16)
    t.run(2)                                           # its own hero enters the stone state on his next update
    res["the state then"] = t.read(STATE, 8)
    held = 0
    for _ in range(100):                               # it must not end on its own
        t.cmd("keys none")
        t.run(1)
        t.write(ARIA_HP, 16, 900)
        if samus:
            t.write(EQ, 16, 900)
        if t.read(STATUS, 16) & 4:
            held += 1
    res["frames it held with nothing pressed"] = held
    x0 = hero_x(t, samus)
    moved, still_stone = 0.0, t.read(STATUS, 16) & 4
    if still_stone:
        for _ in range(30):                            # a direction held must not move a stone hero
            t.cmd("keys RIGHT")
            t.run(1)
            t.write(ARIA_HP, 16, 900)
            if samus:
                t.write(EQ, 16, 900)
            moved = max(moved, abs(hero_x(t, samus) - x0))
            if not (t.read(STATUS, 16) & 4):
                break
    res["moved while it held"] = round(moved, 2)
    res["still stone before the mashing"] = bool(t.read(STATUS, 16) & 4)
    freed = None
    for f in range(300):                               # and mashing must end it
        t.cmd("keys " + MASH[f % len(MASH)])
        t.run(1)
        t.write(ARIA_HP, 16, 900)
        if samus:
            t.write(EQ, 16, 900)
        if not (t.read(STATUS, 16) & 4):
            freed = f
            break
    t.cmd("keys none")
    res["frames of mashing to end it"] = freed
    return res


def session(img, out, tag, samus, P):
    from .crossing_progress import aria_room_request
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
        aria_room_request(t, ROOM[0], ROOM[1], 120, 160)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(C.A_MENU, 8) == 1:
                break
        t.run(40)
        t.write(ARIA_HP, 16, 900)
        if samus:
            t.write(EQ, 16, 900)
            t.write(EQ + 2, 16, 999)
        res.update(watch(t, samus, P, tag))
        t.shot(os.path.join(out, "%s.png" % tag))
    finally:
        t.close()
    return res


def samus_stone(check="samus-stone-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_STONE_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    defines = {"none": {"SM_MUT_NO_STONE": 1}, "wipe": {"SM_MUT_NO_AILMENTS": 1}}.get(mut)
    if defines:
        opts["defines"] = defines
    img, _ = C.build_variant("stone-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session(img, out, "N", False, P)
    s = session(img, out, "S", True, P)
    res.update({"N": n, "S": s})
    want(n.get("petrified after") is not None,
         "N: nothing in %02d-%02d petrified Aria's own hero in 400 frames, so the room proves nothing: %r",
         ROOM[0], ROOM[1], n)
    want(n.get("the state then") == 0x0F,
         "N: the gaze set the status bit and Aria's own hero was in state %r, not its stone state 0x0F, so the "
         "bit is not what holds him: %r", n.get("the state then"), n)
    want((n.get("frames it held with nothing pressed") or 0) >= 100,
         "N: the stone bit left Aria's own hero after %r of 100 frames with nothing pressed, so it ends on its "
         "own and the judgments below say nothing: %r", n.get("frames it held with nothing pressed"), n)
    want(n.get("frames of mashing to end it") is not None,
         "N: mashing never ended it for Aria's own hero (%r)", n)
    want(s.get("petrified after") is not None,
         "S: nothing petrified her in 400 frames in the same room (%r)", s)
    want((s.get("frames it held with nothing pressed") or 0) >= 100,
         "S: the stone bit held her for %r of 100 frames with nothing pressed (Aria's own hero %r): her unit "
         "either ignores it or something of ours puts the ailments back (m5 37) -- %r",
         s.get("frames it held with nothing pressed"), n.get("frames it held with nothing pressed"), s)
    want(s.get("still stone before the mashing") and (s.get("moved while it held") or 0) <= 1.0,
         "S: holding a direction moved her %r px while the stone bit was set: she can act where Aria's own hero "
         "cannot (m5 37) -- %r", s.get("moved while it held"), s)
    hm, sm = n.get("frames of mashing to end it"), s.get("frames of mashing to end it")
    want(sm is not None and hm is not None and abs(sm - hm) <= 20,
         "S: mashing ended it for her in %r frames and for Aria's own hero in %r: the counter Aria keeps is not "
         "being run down for her as it is for him", sm, hm)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-stone-mars-demo": samus_stone}
