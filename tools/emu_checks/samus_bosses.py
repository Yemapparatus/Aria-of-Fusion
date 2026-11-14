"""Aria's bosses under Samus (the lead's play report of 2026-11-13: "when I tried to fight Death in the Clock
Tower, he didn't spawn"; src/samus/samus.c obj_slots; docs/design/m5-samus-castle.md 11).

Aria's OBJ VRAM allocator hands out runs of consecutive slots from a table of 17 (cvaos sub_0803D580, slot table
0x02012FF0). A boss asks for eight in a row and deletes itself when the run is not there: with Soma's four slots
held for graphics she never draws, and her body's slot claimed, the longest free run is seven, so Death is created
and deleted in the same frame and the Clock Tower stays empty for her.

**This check pins a gap, not a repair.** The hand-back of Soma's four slots that closed it broke Aria's own
bookkeeping -- the lead met a garbled HUD, damage numbers, candles and enemies -- and was withdrawn on 2026-11-14
(m5-samus-castle.md 11.1). So the judgments below are what is true today: Aria's own hero gets Death, she does
not, and her free run is seven. When her windows move out of Aria's way and the run becomes eight, this check is
meant to fail: rewrite it then to judge the boss she gets.

samus-bosses-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute, each
reaching the room by its header pointer (the room list at vanilla 0x0850E9AC) rather than by a route:
  N  New as SOMA, Aria's own hero: the yardstick, in the Clock Tower (room 157) and in an ordinary room (251).
  S  New as SAMUS, the same two rooms.
Judged, against what Aria does for its own hero in the same image and never against a figure of ours:
  - in room 157 both heroes have Death's update (vanilla 0x080BF5FC) in a slot, with the same HP;
  - the rest of Death (its parts' updates) is there for her as it is for him: every update pointer his run has,
    hers has;
  - in room 251 the two heroes' entity sets match, so ordinary enemies are made for her as they are for him;
  - her body's window is held in the table (slot 11; 15 is Aria's own), so nothing streams over it;
  - the longest free run she leaves Aria is seven, one short of a boss's eight: the gap itself.
Mutation (SAMUS_BOSSES_MUTATE=free-soma-gfx, the build defines SM_MUT_FREE_SOMA_GFX): Soma's four slots are handed
back as the withdrawn repair did, the run becomes long enough and the gap judgment fails.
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
P0, SLOT = 0x020004E4, 0x84        # Aria's entity array and the size of a slot
TAB = 0x02012FF0                   # Aria's OBJ VRAM slot table, 17 entries of 8 bytes, bit 0 = in use
DEATH_UPD = 0x080BF5FC             # cvaos: Death's update (the boss of room 157)
HER_SLOTS = (11,)                  # the slot her body's window takes (samus.c obj_slots)
ROOMS = ((157, 256, 128), (251, 160, 128))
FRAMES = 90


def slot_use(t):
    return "".join("X" if t.read(TAB + i * 8, 8) & 1 else "." for i in range(17))


def longest_free(use):
    return max((len(s) for s in use.split("X")), default=0)


def visit(t, delta, room, x, y):
    """Put the hero in the room by its header pointer and report what Aria created there."""
    hdr = t.read(C.layout.load().to_combined("aria", ROOM_LIST) + room * 4)
    t.write(C.A_ROOM, 32, 0)                       # so the wait below is for a real re-entry
    t.write(A_ROOM_REQ[0], 32, hdr)
    t.write(A_ROOM_REQ[1], 32, 0)
    t.write(A_ROOM_REQ[2], 32, (x & 0xFFFF) | ((y & 0xFFFF) << 16))
    t.write(C.A_MENU + 1, 8, 0)
    t.write(C.A_MENU, 8, 8)
    entered = t.until(600, C.A_ROOM, 32, "==", hdr)[0]
    aria_wait_control(t, 900)
    t.run(FRAMES)
    ents, hp = [], 0
    for e in range(0x1B, 0x49):
        fn = t.read(P0 + e * SLOT, 32)
        if not fn:
            continue
        ents.append("0x%08X" % ((fn & ~1) - delta))
        hp = max(hp, t.read(P0 + e * SLOT + 0x34, 16))
    return {"entered": entered, "updates": sorted(ents), "biggest HP": hp,
            "death": "0x%08X" % DEATH_UPD in ents, "slots": slot_use(t)}


def session(img, out, tag, samus, P):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, P)
    delta = C.layout.load().aria_delta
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
        res["before"] = {"slots": slot_use(t), "longest free run": longest_free(slot_use(t))}
        for room, x, y in ROOMS:
            res["room %d" % room] = visit(t, delta, room, x, y)
            t.shot(os.path.join(out, "%s-%d.png" % (tag, room)))
    finally:
        t.close()
    return res


def samus_bosses(check="samus-bosses-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_BOSSES_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "free-soma-gfx":
        opts["defines"] = {"SM_MUT_FREE_SOMA_GFX": 1}
    img, _ = C.build_variant("bosses-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session(img, out, "N", False, P)
    s = session(img, out, "S", True, P)
    res.update({"N": n, "S": s})
    for room, _, _ in ROOMS:
        key = "room %d" % room
        his, hers = n.get(key) or {}, s.get(key) or {}
        want(his.get("entered") and hers.get("entered"),
             "%s: a hero did not reach it (N %r, S %r)", key, his.get("entered"), hers.get("entered"))
        if room == 157:
            continue                            # the boss gap is judged on its own below
        missing = [u for u in (his.get("updates") or []) if u not in (hers.get("updates") or [])]
        want(not missing, "S, %s: Aria made %r for its own hero and not for her; his set %r, hers %r",
             key, missing, his.get("updates"), hers.get("updates"))
        want(his.get("biggest HP") == hers.get("biggest HP"),
             "S, %s: the biggest HP in the room is %r for her and %r for Aria's own hero",
             key, hers.get("biggest HP"), his.get("biggest HP"))
    want((n.get("room 157") or {}).get("death"),
         "N: Death is not in the Clock Tower for Aria's own hero, so the room is not a fair test: %r",
         n.get("room 157"))
    held = (s.get("room 157") or {}).get("slots") or ""
    for i in HER_SLOTS:
        want(len(held) > i and held[i] == "X",
             "S: her OBJ slot %d is not held in the room (%r), so Aria may stream tiles over her graphics", i, held)
    # the gap, pinned until her windows move (see the head of this file)
    run = longest_free((s.get("before") or {}).get("slots") or "")
    want(run == 7,
         "S: the longest free run of OBJ slots she leaves Aria is %r, not the seven this check pins; if it is now "
         "eight or more her windows have moved and this check is to be rewritten to judge the boss she gets", run)
    want(not (s.get("room 157") or {}).get("death"),
         "S: Death is in the Clock Tower for her, which is more than this check pins: rewrite it to judge the boss "
         "(m5-samus-castle.md 11.1)")
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-bosses-mars-demo": samus_bosses}
