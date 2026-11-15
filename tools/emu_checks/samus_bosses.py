"""Aria's bosses under Samus (the lead's play report of 2026-11-13: "when I tried to fight Death in the Clock
Tower, he didn't spawn"; src/samus/samus.c obj_slots; docs/design/m5-samus-castle.md 11).

Aria's OBJ VRAM allocator hands out runs of consecutive slots from a table of 17 (cvaos sub_0803D580, slot table
0x02012FF0). A boss asks for eight in a row and deletes itself when the run is not there: with Soma's four slots
held for graphics she never draws, and her body's slot claimed, the longest free run is seven, so Death is created
and deleted in the same frame and the Clock Tower stays empty for her.

The repair is that the unit claims no slot of Aria's any more (m5-samus-castle.md 11.2): the claim it used to
make on her body's own slot was the one thing standing between a boss and its eight, and her sprite does not need
it, because her parts are copied into the window every frame.

samus-bosses-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute, each
reaching the room by its header pointer (the room list at vanilla 0x0850E9AC) rather than by a route:
  N  New as SOMA, Aria's own hero: the yardstick, in the Clock Tower (room 157) and in an ordinary room (251).
  S  New as SAMUS, the same two rooms.
Judged, against what Aria does for its own hero in the same image and never against a figure of ours:
  - in room 157 both heroes have Death's update (vanilla 0x080BF5FC) in a slot, with the same HP;
  - the rest of Death (its parts' updates) is there for her as it is for him: every update pointer his run has,
    hers has;
  - in room 251 the two heroes' entity sets match, so ordinary enemies are made for her as they are for him;
  - Death's update is in a slot for both heroes, with the same HP, and every entity Aria made for him it made
    for her;
  - the longest free run she leaves Aria is at least eight, which is what a boss asks for.
Her projectile window is read here too, with Death in the room: it must already be what loading it again would
give. **No mutation of this check fails that judgment**, including putting the window back inside Aria's pool:
Death does not write over those tiles in the frames after the room loads, only once the fight is under way,
which this check does not drive. It is an invariant worth holding, not a reproduction of the lead's report.
Mutation (SAMUS_BOSSES_MUTATE=claim, the build defines SM_MUT_CLAIM_SLOT): the unit claims her body's slot again,
the run falls to seven and she loses Death.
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
ROOMS = ((157, 256, 128), (251, 160, 128))
FRAMES = 90


def slot_use(t):
    return "".join("X" if t.read(TAB + i * 8, 8) & 1 else "." for i in range(17))


def longest_free(use):
    return max((len(s) for s in use.split("X")), default=0)


PROJ_TILE = 0x0C0                  # src/samus/weapons.c PROJ_TILE: her projectile window (m5 section 22)
PROJ_BYTES = 0x800


def her_window(t, samus):
    """Her projectile window against what loading it again gives. A boss holds a run of eight slots and streams
    its own frames into them every frame, so a window inside Aria's pool is overwritten while the boss lives
    (the lead, 2026-11-14: her beam gone in the Clock Tower, Death's scythe corrupted, both back when he died).
    Hers is in Soma's own slot 1, which Aria hands to nobody while she plays."""
    if not samus:
        return None
    import hashlib
    base = 0x06010000 + PROJ_TILE * 32
    before = hashlib.sha1(bytes(t.mem(base, PROJ_BYTES))).hexdigest()
    t.write(0x0203B040, 8, t.read(0x0203B040, 8) | 2)
    t.run(3)
    return {"window": before,
            "window after loading it again": hashlib.sha1(bytes(t.mem(base, PROJ_BYTES))).hexdigest()}


def visit(t, delta, room, x, y, samus=False):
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
    ents, hp, parts, own = [], 0, {}, None
    for e in range(0x1B, 0x49):
        fn = t.read(P0 + e * SLOT, 32)
        if not fn:
            continue
        ents.append("0x%08X" % ((fn & ~1) - delta))
        h, idn = t.read(P0 + e * SLOT + 0x34, 16), t.read(P0 + e * SLOT + 0x36, 8)
        hp = max(hp, h)
        if h:
            parts.setdefault(idn, []).append(h)
        if (fn & ~1) - delta == DEATH_UPD:
            own = {"slot": "0x%02X" % e, "dna id": idn, "its own HP": h}
    # Aria splits a boss's HP across the entities that share its DNA id: Death's body carries 2444 and his
    # scythe 2000, which is the 4444 the DNA table gives id 107 (m5 28.3). "biggest HP" is the body alone, so
    # the total is reported beside it.
    return {"entered": entered, "updates": sorted(ents), "biggest HP": hp,
            "Death's own entity": own,
            "HP by DNA id": {str(k): {"parts": v, "total": sum(v)} for k, v in sorted(parts.items())},
            "death": "0x%08X" % DEATH_UPD in ents, "slots": slot_use(t),
            "her graphics": her_window(t, samus)}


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
            res["room %d" % room] = visit(t, delta, room, x, y, samus)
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
    if mut == "claim":
        opts["defines"] = {"SM_MUT_CLAIM_SLOT": 1}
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
    want((s.get("room 157") or {}).get("death"),
         "S: Death is not in the Clock Tower for her: %r", s.get("room 157"))
    want((n.get("room 157") or {}).get("biggest HP") == (s.get("room 157") or {}).get("biggest HP"),
         "S: the biggest HP in the Clock Tower is %r for her and %r for Aria's own hero",
         (s.get("room 157") or {}).get("biggest HP"), (n.get("room 157") or {}).get("biggest HP"))
    want((n.get("room 157") or {}).get("HP by DNA id") == (s.get("room 157") or {}).get("HP by DNA id"),
         "S: the Clock Tower's bosses do not carry the same HP for her as for Aria's own hero: hers %r, his %r",
         (s.get("room 157") or {}).get("HP by DNA id"), (n.get("room 157") or {}).get("HP by DNA id"))
    missing = [u for u in ((n.get("room 157") or {}).get("updates") or [])
               if u not in ((s.get("room 157") or {}).get("updates") or [])]
    want(not missing, "S, the Clock Tower: Aria made %r for its own hero and not for her", missing)
    run = longest_free((s.get("before") or {}).get("slots") or "")
    want(run >= 8,
         "S: the longest free run of OBJ slots she leaves Aria is %r; a boss asks for eight", run)
    g = (s.get("room 157") or {}).get("her graphics") or {}
    want((s.get("room 157") or {}).get("death"),
         "S: Death is not in a slot in room 157, so her graphics cannot be judged against a boss")
    want(g.get("window") and g["window"] == g.get("window after loading it again"),
         "S: with Death alive, her projectile window is not what loading it again gives (%r -> %r): the boss is "
         "streaming its own frames over her beam, missile and flare graphics (m5 section 22)",
         g.get("window"), g.get("window after loading it again"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-bosses-mars-demo": samus_bosses}
