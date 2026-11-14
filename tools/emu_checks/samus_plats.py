"""Aria's standable list, kept as its own hero keeps it (src/samus/samus.c plats_snapshot;
docs/design/m5-samus-castle.md 14).

An object a hero can stand on registers itself in Aria's list of seven (count 0x020131B4, entities 0x02013170,
kinds 0x020131AC) every frame while the player is within 32 pixels, and emptying that list is the hero's own job.
Nothing of ours did either, so the list stood full of one repeated entity while she played and no object was ever
under her.

samus-plats-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute, in room 251
(reached by its header pointer, the room list at vanilla 0x0850E9AC), whose object 0x1B registers:
  N  New as SOMA, Aria's own hero: the yardstick -- how long the list grows while he stands there.
  S  New as SAMUS: the same place.
Judged, against what Aria does for its own hero in the same image:
  - the list never grows past what it reaches for Aria's own hero (it reached the cap of seven before this);
  - the unit's own copy holds at least one box while the object is registering;
  - the box is the registering entity's own: its left and top are the entity's position plus its hitbox entry,
    within the few pixels the object moves between the copy and the reading.
The unit's list work is **off** in the images the lead plays, and this check builds it in (SM_SAMUS_PLATS).
Mutation (SAMUS_PLATS_MUTATE=none): the image is built as the lead's is, the list saturates at its cap of seven
and the unit keeps no boxes, so every judgment below fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H

import sram_trace as T  # noqa: E402

A_ROOM_REQ = (0x020003F8, 0x020003FC, 0x02000400)
ROOM_LIST = 0x0850E9AC
P0 = 0x020004E4
PLAT_COUNT, PLAT_LIST = 0x020131B4, 0x02013170
PLAT_HITBOX = 0x03001A58
PLATS, PLATS_N = 0x0203F640, 0x0203F660      # samus.c
ROOM, ENTRY = 251, (120, 100)
WATCH = 40


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def s8(v):
    return v - 0x100 if v & 0x80 else v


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
        hdr = t.read(C.layout.load().to_combined("aria", ROOM_LIST) + ROOM * 4)
        t.write(C.A_ROOM, 32, 0)
        t.write(A_ROOM_REQ[0], 32, hdr)
        t.write(A_ROOM_REQ[1], 32, 0)
        t.write(A_ROOM_REQ[2], 32, ENTRY[0] | (ENTRY[1] << 16))
        t.write(C.A_MENU + 1, 8, 0)
        t.write(C.A_MENU, 8, 8)
        res["entered"] = t.until(600, C.A_ROOM, 32, "==", hdr)[0]
        for _ in range(200):
            t.run(2)
            if t.read(C.A_MENU, 8) == 1:
                break
        t.run(30)
        t.write(0x0201327A, 16, 900)
        counts, boxes, ents = [], [], []
        for _ in range(WATCH):
            t.run(1)
            counts.append(t.read(PLAT_COUNT, 8))
            if samus:
                n = t.read(PLATS_N, 8)
                if n and not boxes:
                    boxes = [[s16(t.read(PLATS + i * 8 + j * 2, 16)) for j in range(4)] for i in range(min(n, 4))]
                    e = t.read(PLAT_LIST, 32)
                    if e:
                        hb = PLAT_HITBOX + 8 * t.read(e + 0x73, 8) + 4
                        ents = [(t.read(e + 0x40, 32) >> 16) + s8(t.read(hb, 8)),
                                (t.read(e + 0x44, 32) >> 16) + s8(t.read(hb + 1, 8))]
        res["aria's count, highest"] = max(counts)
        res["aria's count, each frame"] = counts[:12]
        res["the unit's boxes"] = boxes
        res["the first entity's left and top"] = ents
        t.shot(os.path.join(out, "%s.png" % tag))
    finally:
        t.close()
    return res


def samus_plats(check="samus-plats-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_PLATS_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    # The list work is off in the images the lead plays (m5-samus-castle.md 14); this check builds it in.
    if mut != "none":
        opts["defines"] = {"SM_SAMUS_PLATS": 1}
    img, _ = C.build_variant("plats-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session(img, out, "N", False, P)
    s = session(img, out, "S", True, P)
    res.update({"N": n, "S": s})
    want(n.get("entered") and s.get("entered"),
         "a hero did not reach room %d (N %r, S %r)", ROOM, n.get("entered"), s.get("entered"))
    want(s.get("aria's count, highest") is not None
         and s["aria's count, highest"] <= max(1, n.get("aria's count, highest") or 1),
         "S: Aria's standable list grew to %r while she stood there and to %r for its own hero; it is hers to "
         "empty and it was not emptied", s.get("aria's count, highest"), n.get("aria's count, highest"))
    want(s.get("the unit's boxes"),
         "S: the unit kept no box while the room's object was registering (Aria's count reached %r)",
         s.get("aria's count, highest"))
    box, ent = (s.get("the unit's boxes") or [[None] * 4])[0], s.get("the first entity's left and top") or []
    want(len(ent) == 2 and box[0] is not None
         and abs(box[0] - ent[0]) <= 8 and abs(box[1] - ent[1]) <= 8,
         "S: the unit's first box starts at %r and the registering entity's own box at %r (the object moves a few "
         "pixels a frame, so they are judged within 8)", box[:2], ent)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-plats-mars-demo": samus_plats}
