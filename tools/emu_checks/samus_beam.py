"""Her beam tiles survive a room that takes the slot they live in (the lead's play of 2026-11-14: "as soon as I
entered the clock tower ... just the beam itself goes, there's a tiny bit of blue left over";
docs/design/m5-samus-castle.md 20).

Her beam, missile and flare graphics live in OBJ slot 14, which the unit claims: four strips of sixteen tiles at
0x310, 0x330, 0x350 and 0x370 (m5 25; until 2026-11-15 this check still read 0x0C0-0x0FF, where they were before
that section moved them, and so compared tiles that were not hers -- m5 41). Aria holds Soma's slots
for as long as she plays and draws nothing from them, so no room and no boss is handed those tiles; what does
write there is Aria streaming the player's own graphics when a room loads, so the unit loads hers again at every
room load. Section 11.2 dropped the unit's claim on Aria's slots so that a boss's run of eight
could fit again, and slot 10 cannot be claimed either (every run of eight in the free range passes through it),
so a room is free to stream its own tiles over hers. 05-10, the Floating Garden room next to the Clock Tower,
does: Aria holds slots 0 to 11 there, and her shots came out dark and jagged with a hint of blue left.

samus-beam-mars-demo   The demo image of `make demo-mars`. One tracer session, under a minute:
  - she fires in 00-05, where Aria does not hold slot 10, with the slot's own in-use bit set by the check so
    that her tiles are loaded afresh there as well: the yardstick, her graphics as Fusion's loaders give them
    for the equipment she has;
  - she is put in 05-10, where Aria does hold slot 10, and fires again.
  - then, still in 05-10, her beam byte is changed in the middle of the room, as a pickup changes it (m5 41, the
    lead's "Yes" of 2026-11-15): the unit must load her graphics again by itself, so the window changes and is
    again exactly what loading it would give.
Judged: Aria really does hold slot 10 in 05-10 (else the room proves nothing) and does not in 00-05; and in
**each** room her projectile window is already exactly what loading it again would give, so nothing has streamed
over her graphics since the room loaded them. The window is not compared between rooms: Fusion's loaders fill
only part of it and the rest keeps whatever was in those tiles, which is never drawn.
The tiles of the two rooms are not compared byte for byte: Fusion's loaders fill only part of the window, and
the rest keeps whatever Aria had in those tiles, which is room's own. What the bytes look like on screen is in
the pictures of docs/design/m5-samus-castle.md 20.
Mutations: SAMUS_BEAM_MUTATE=noreload (SM_MUT_NO_PROJ_RELOAD): the unit stops loading her graphics again at a
room load, so a room's streaming stands and the window is not what loading it would give; it fails. kit
(SM_MUT_NO_KIT_RELOAD): a change of kit in the middle of a room loads nothing, and the kit phase fails.
SM_MUT_PROJ_TILES_IN_POOL, which puts the window back inside Aria's pool, is **not** a breakage of this check:
with the room-load reload in place, 05-10 no longer disturbs it either. What that mutation is for is a boss,
which no check drives (section 22).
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

STRIPS = (0x310, 0x330, 0x350, 0x370)   # src/samus/weapons.c PROJ_TILE and PROJ_MAP: slot 14's four strips (m5 25)
KIT_BEAMS, KIT_RELOADS = 0x0203F7E0, 0x0203F7E2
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
    elif mut == "kit":
        opts["defines"] = {"SM_MUT_NO_KIT_RELOAD": 1}
    img, _ = C.build_variant("beam-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=60)
    p = AP.Play(t, P)

    def window():
        return hashlib.sha1(b"".join(bytes(t.mem(0x06010000 + s * 32, 16 * 32)) for s in STRIPS)).hexdigest()

    def forced():
        t.write(0x0203B040, 8, t.read(0x0203B040, 8) | 2)
        t.run(3)
        return window()

    def visit(sec, rm, tag):
        aria_room_request(t, sec, rm, 120, 120)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(0x02000064, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1:
                break
        t.run(40)
        held = t.read(OBJ_TAB + 10 * 8, 8) & 1
        t.keys("RIGHT")
        t.run(6)
        t.keys("none")
        for _ in range(4):
            t.keys("B")
            t.run(3)
            t.keys("none")
            t.run(6)
        # Nothing may have disturbed her graphics since the room loaded them: force the unit to load them
        # again (CTL+0x40 bit 1) and the window must come back the same bytes.
        before_forced = window()
        d = {"slot10": held, "window": before_forced, "window after loading it again": forced(),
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
        # the kit phase: her beams changed in the middle of the room, as a pickup changes them
        beams = t.read(EQ + 0x0A, 8)
        r0 = t.read(KIT_RELOADS, 16)
        w0 = window()
        t.write(EQ + 0x0A, 8, 0x00 if beams else 0x1F)
        t.run(6)
        w1 = window()
        res["kit"] = {"beams": [beams, t.read(EQ + 0x0A, 8)], "window before": w0, "window after": w1,
                      "after loading it again": forced(), "reloads asked": t.read(KIT_RELOADS, 16) - r0}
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
    for tag, d in (("00-05", safe), ("05-10", taken)):
        want(d.get("window") == d.get("window after loading it again"),
             "in %s her projectile window is not what loading it again gives (%r -> %r): something has streamed "
             "over her graphics since the room loaded them", tag,
             d.get("window"), d.get("window after loading it again"))
    k = res.get("kit", {})
    want(k.get("window before") != k.get("after loading it again"),
         "the kit change does not change what her graphics load as, so the kit phase proves nothing (%r)", k)
    want(k.get("window after") == k.get("after loading it again") and k.get("reloads asked", 0) >= 1,
         "after her beams changed in the room her shot graphics are not what loading them gives (%r)", k)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-beam-mars-demo": samus_beam}
