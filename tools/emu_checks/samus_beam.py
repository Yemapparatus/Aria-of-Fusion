"""Her beam tiles survive a room that takes the slot they live in (the lead's play of 2026-11-14: "as soon as I
entered the clock tower ... just the beam itself goes, there's a tiny bit of blue left over";
docs/design/m5-samus-castle.md 20).

Her beam, missile and flare graphics are Aria OBJ tiles 0x340-0x37F, inside Aria's OBJ slot 10, and they were
loaded once per arrival. Section 11.2 dropped the unit's claim on Aria's slots so that a boss's run of eight
could fit again, and slot 10 cannot be claimed either (every run of eight in the free range passes through it),
so a room is free to stream its own tiles over hers. 05-10, the Floating Garden room next to the Clock Tower,
does: Aria holds slots 0 to 11 there, and her shots came out dark and jagged with a hint of blue left.

samus-beam-mars-demo   The demo image of `make demo-mars`. One tracer session, under a minute:
  - she fires in 00-05, where Aria does not hold slot 10, with the slot's own in-use bit set by the check so
    that her tiles are loaded afresh there as well: the yardstick, her graphics as Fusion's loaders give them
    for the equipment she has;
  - she is put in 05-10, where Aria does hold slot 10, and fires again.
No kit is written. Her tiles are loaded once per arrival, before her own record is applied, so a later load
gives a different set from the arrival's -- an older fault of its own (her shot graphics do not follow a beam
she picks up), noted in section 20 and not repaired here.
Judged: Aria really does hold slot 10 in 05-10 (else the room proves nothing) and does not in 00-05; firing in
05-10 loads her tiles again (they change), and firing in 00-05 does not (no work where none is needed).
The tiles of the two rooms are not compared byte for byte: Fusion's loaders fill only part of the window, and
the rest keeps whatever Aria had in those tiles, which is room's own. What the bytes look like on screen is in
the pictures of docs/design/m5-samus-castle.md 20.
Mutation (SAMUS_BEAM_MUTATE=noreload, the build defines SM_MUT_NO_PROJ_RELOAD: the tiles are loaded once per
arrival as before): they differ, and the check fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import hashlib
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .crossing_progress import aria_room_request

import sram_trace as T  # noqa: E402

TILES, NBYTES = 0x06010000 + 0x340 * 32, 0x800
OBJ_TAB = 0x02012FF0
EQ = 0x02035800 + 0x1310
SAFE, TAKEN = (0, 5), (5, 10)


def samus_beam(check="samus-beam-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_BEAM_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "noreload":
        opts["defines"] = {"SM_MUT_NO_PROJ_RELOAD": 1}
    img, _ = C.build_variant("beam-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=60)
    p = AP.Play(t, P)

    def visit(sec, rm, tag):
        aria_room_request(t, sec, rm, 120, 120)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(0x02000064, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1:
                break
        t.run(40)
        held = t.read(OBJ_TAB + 10 * 8, 8) & 1
        before = hashlib.sha1(bytes(t.mem(TILES, NBYTES))).hexdigest()
        t.keys("RIGHT")
        t.run(6)
        t.keys("none")
        for _ in range(4):
            t.keys("B")
            t.run(3)
            t.keys("none")
            t.run(6)
        d = {"slot10": held, "before firing": before,
             "after firing": hashlib.sha1(bytes(t.mem(TILES, NBYTES))).hexdigest(),
             "room": W.a_room(t)}
        t.shot(os.path.join(out, "%s.png" % tag))
        res[tag] = d
        return d

    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "New")
        W.step_off_and_board(p, 0, P, "board")
        W.elevator_to_castle(p, P, "elevator -> 00-04")
        safe = visit(SAFE[0], SAFE[1], "safe")
        taken = visit(TAKEN[0], TAKEN[1], "taken")
    finally:
        t.close()

    want(safe.get("room") == list(SAFE) or safe.get("room") == SAFE,
         "she did not reach %r (reached %r)", SAFE, safe.get("room"))
    want(taken.get("room") == list(TAKEN) or taken.get("room") == TAKEN,
         "she did not reach %r (reached %r)", TAKEN, taken.get("room"))
    want(safe.get("slot10") == 0,
         "Aria holds slot 10 in %r too, so the two rooms prove nothing", SAFE)
    want(taken.get("slot10") == 1,
         "Aria does not hold slot 10 in %r, so the room cannot take her tiles and proves nothing", TAKEN)
    want(taken.get("before firing") and taken.get("before firing") != taken.get("after firing"),
         "in %r, where Aria holds the slot her beam tiles live in, firing did not load them again (%r before and "
         "after): the room has streamed over them and her shots draw from whatever it left", TAKEN,
         taken.get("before firing"))
    want(safe.get("before firing") == safe.get("after firing"),
         "in %r, where Aria does not hold that slot, firing loaded her tiles again for nothing (%r -> %r)",
         SAFE, safe.get("before firing"), safe.get("after firing"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-beam-mars-demo": samus_beam}
