"""The Clock Tower's great gear holds her (the lead's play reports of 2026-11-13, "Samus phased through the
vertical gear", and of 2026-11-14, "Vertical gears are still intangible"; docs/design/m5-samus-castle.md 23).

Aria holds a hero up in three ways: the collision map, the standable list (section 14) and a **shape** a room
registers at 0x0201316C. The great gear in 06-10 is one. Its object carries a table of five functions at +0x10
whose third is its floor; calling that function from the unit answered 0 at every point of a fall, so the shape
is measured from the object's own fields instead -- its centre (+0x40/+0x44, camera-relative 16.16, converted
with the 16.16 camera words at 0x0200A098/0x0200A09C as the function itself does) and its radius (+0x18, u16).
Aria's own hero's feet rest on a flat line about 62 px above the centre right across the gear, so the floor is
the rim's top, flat, not the circle's curve.

samus-shape-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute, in room
06-10 (reached by Aria's room request), each hero dropped over the gear's centre from 10 px above its rim:
  N  New as SOMA, Aria's own hero: the yardstick -- where his feet come to rest on it.
  S  New as SAMUS: the same place.
Judged:
  - N: Aria's own hero comes to rest above the gear's centre, so the room really does hold him up there (else
    the room proves nothing);
  - S: she comes to rest above the gear's centre too, and within 8 px of where Aria's own hero rests.
The gear turns, so the surface at one x is not the same from one moment to the next -- both heroes have been
measured resting anywhere from 48 to 63 px above the centre at the same x on different runs. Only the centre x
is used and the tolerance is 16 px, which is what that rotation allows; a tighter judgment would be measuring
the gear's turning, not her. What the check is really for is that she is held **above the centre at all**,
which is what she was not before.
Mutation (SAMUS_SHAPE_MUTATE=noshape, the build defines SM_MUT_NO_SHAPE): the unit knows nothing of the shape,
as before, and she falls past the gear: S fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .crossing_progress import aria_room_request

import sram_trace as T  # noqa: E402

PROV, P0 = 0x0201316C, 0x020004E4
CAM_X, CAM_Y = 0x0200A09A, 0x0200A09E
SD = 0x02035800 + 0x1244
ROOM = (6, 10)


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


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
        aria_room_request(t, ROOM[0], ROOM[1], 96, 160)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(0x02000064, 8) == 1 and (not samus or t.read(0x0203F400 + 0x1C0 + 4, 8) == 1):
                break
        t.run(40)
        obj = t.read(PROV, 32)
        res["shape registered"] = bool(obj)
        if not obj:
            return res
        r = t.read(obj + 0x18, 16)
        cx = s16(t.read(obj + 0x42, 16)) + t.read(CAM_X, 16)
        cy = s16(t.read(obj + 0x46, 16)) + t.read(CAM_Y, 16)
        res["centre"], res["radius"] = (cx, cy), r
        for _ in range(4):
            if samus:
                t.write(SD + 0x16, 16, (cx + 64) * 4)
                t.write(SD + 0x18, 16, (cy - r - 10) * 4)
            else:
                t.write(P0 + 0x42, 16, (cx - t.read(CAM_X, 16)) & 0xFFFF)
                t.write(P0 + 0x46, 16, (cy - r - 10 - t.read(CAM_Y, 16)) & 0xFFFF)
            t.run(1)
        ys = []
        for _ in range(60):
            t.run(1)
            ys.append(t.read(SD + 0x18, 16) / 4.0 if samus
                      else float(s16(t.read(P0 + 0x46, 16)) + t.read(CAM_Y, 16)))
        res["feet"] = ys[-1]
        res["centre y at the end"] = s16(t.read(obj + 0x46, 16)) + t.read(CAM_Y, 16)
        res["above the centre by"] = res["centre y at the end"] - ys[-1]
        res["feet every 10 frames"] = [round(v, 2) for v in ys[::10]]
        t.shot(os.path.join(out, "%s.png" % tag))
    finally:
        t.close()
    return res


def samus_shape(check="samus-shape-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_SHAPE_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "noshape":
        opts["defines"] = {"SM_MUT_NO_SHAPE": 1}
    img, _ = C.build_variant("shape-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session(img, out, "N", False, P)
    s = session(img, out, "S", True, P)
    res.update({"N": n, "S": s})
    want(n.get("shape registered") and s.get("shape registered"),
         "no shape is registered in %02d-%02d, so the room proves nothing (N %r, S %r)", ROOM[0], ROOM[1],
         n.get("shape registered"), s.get("shape registered"))
    want((n.get("above the centre by") or -1) > 0,
         "N: Aria's own hero does not come to rest above the gear's centre (feet %r, centre %r), so the room "
         "proves nothing", n.get("feet"), n.get("centre y at the end"))
    want((s.get("above the centre by") or -1) > 0,
         "S: she does not come to rest above the gear's centre: her feet end at %r with the centre at %r. She "
         "has fallen through the gear", s.get("feet"), s.get("centre y at the end"))
    want(n.get("above the centre by") is not None and s.get("above the centre by") is not None
         and abs(n["above the centre by"] - s["above the centre by"]) <= 16,
         "S: she rests %r px above the gear's centre where Aria's own hero rests %r px above it",
         s.get("above the centre by"), n.get("above the centre by"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-shape-mars-demo": samus_shape}
