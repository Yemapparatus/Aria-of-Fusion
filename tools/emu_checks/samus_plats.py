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
A third session (B) judges what the bridge does with a box, on a second image whose snapshot leaves the list
alone (SM_MUT_PLATS_FIXED): the check writes a box of its own into the list in 00-00 and drops her over it, and
she must come to rest above the room's own floor (y 697.75) rather than through it.
A fifth session (D) sets her down over one of 05-01's platforms from four heights, judges that she is still
riding it 40 frames later, and then rides one for 240 frames -- a whole up and down -- counting the frames she
was off the ground with its box still under her. That was written to reproduce the lead's "I still fell through
a little bit" (2026-11-14) and **does not**: she is on it for all 240 frames with the edge grace of m5 27 and
without it alike. It stands as cover, not as a reproduction of that report.
A fourth session (P) stands her on one of 05-01's own moving platforms, in a room whose camera is **not** at the
origin: her feet must stay within 2 px of the platform's live top, on the ground, for most of a minute's worth of
frames. That is what the unit's camera-relative boxes could not do (m5 section 19): they were right only where
the camera sits at the origin, which room 251 does, so every room the lead played had its platforms in the wrong
place.
Session D also **walks** her along a box, which is where Fusion's own rule for a one-way surface bites (m5 29):
over the frames her x is over the box she must not sink more than 8 px below its live top. The ride above does
not catch that, because riding is not walking and Fusion's walking check is what asks the question.
Mutations:
  SAMUS_PLATS_MUTATE=none  (SM_MUT_NO_PLATS)     the unit keeps no boxes and does not empty Aria's list, which
                                                 then saturates at its cap of seven: every judgment fails.
  SAMUS_PLATS_MUTATE=grace (SM_MUT_EDGE_GRACE)   clip_at answers one-way a pixel above every surface again, as
                                                 it did from 2026-11-14: walking along a box takes her off the
                                                 ground every frame and she drops 12 px below its top, where
                                                 the repair holds her at 0.0.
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
# Session B: a box of the check's own, written into the unit's list on an image whose snapshot leaves it alone
# (SM_MUT_PLATS_FIXED), so that what the bridge does with a box is judged without walking her to one of Aria's.
B_ROOM, B_AT, B_BOX = 0, (310, 630), (280, 660, 340, 700)   # 00-00: the floor there is y 697.75
SD = 0x02035800 + 0x1244                     # her gSamusData in the swap buffer: +0x16 x, +0x18 y
ARIA_HP = 0x0201327A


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
                        # +0x40/+0x44 are camera-relative: the camera belongs on them, as it does on the unit's
                        # own boxes (m5 section 19; without it this judgment passed only because room 251's
                        # camera sits at the origin).
                        ents = [(t.read(e + 0x40, 32) >> 16) + s8(t.read(hb, 8)) + t.read(0x0200A09A, 16),
                                (t.read(e + 0x44, 32) >> 16) + s8(t.read(hb + 1, 8)) + t.read(0x0200A09E, 16)]
        res["aria's count, highest"] = max(counts)
        res["aria's count, each frame"] = counts[:12]
        res["the unit's boxes"] = boxes
        res["the first entity's left and top"] = ents
        t.shot(os.path.join(out, "%s.png" % tag))
    finally:
        t.close()
    return res


def held_over_a_box(img, out, P):
    """Drop her over a box written into the unit's list: does it hold her above the room's floor?"""
    from .crossing_progress import aria_room_request
    t = T.Tracer(img, os.path.join(out, "tmp-B"), timeout=60)
    p = AP.Play(t, P)
    res = {"box": B_BOX}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "B: New as SAMUS")
        W.ride_in(p, P, "B: New")
        W.step_off_and_board(p, 0, P, "B: board")
        W.elevator_to_castle(p, P, "B: elevator -> 00-04")
        aria_room_request(t, 0, B_ROOM, 168, 655)
        p.run(30)
        for _ in range(200):
            p.run(2)
            if t.read(C.A_MENU, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1:
                break
        t.run(30)
        t.write(ARIA_HP, 16, 900)
        t.write(0x02035800 + 0x1312, 16, 999)
        t.write(0x02035800 + 0x1310, 16, 900)

        def put_box():
            for j, v in enumerate(B_BOX):
                t.write(PLATS + j * 2, 16, v & 0xFFFF)
            t.write(PLATS_N, 8, 1)

        for _ in range(8):
            t.write(SD + 0x16, 16, (B_AT[0] + 64) * 4)
            t.write(SD + 0x18, 16, B_AT[1] * 4)
            put_box()
            t.run(1)
        ys = []
        for _ in range(60):
            put_box()
            t.run(1)
            t.write(ARIA_HP, 16, 900)
            ys.append(t.read(SD + 0x18, 16) / 4.0)
        res["her y"] = ys[::6]
        res["settled at"] = ys[-1]
        t.shot(os.path.join(out, "B.png"))
    finally:
        t.close()
    return res


GARDEN = (5, 1)                  # the first Floating Garden room from the Corridor, camera y 111 there


def held_by_a_real_platform(img, out, P):
    """05-01's moving platforms, in a room whose camera is NOT at the origin: does one of Aria's own standable
    objects hold her and carry her? (m5 section 19: the unit's boxes were camera-relative, so every room but one
    with its camera at the origin put them in the wrong place.)"""
    from . import demo_world as W2
    t = T.Tracer(img, os.path.join(out, "tmp-P"), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "P: New as SAMUS")
        W2.ride_in(p, P, "P: New")
        W2.step_off_and_board(p, 0, P, "P: board")
        W2.elevator_to_castle(p, P, "P: elevator -> 00-04")
        from .crossing_progress import aria_room_request
        aria_room_request(t, GARDEN[0], GARDEN[1], 120, 120)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(C.A_MENU, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1:
                break
        t.run(40)
        res["camera"] = (t.read(0x0200A09A, 16), t.read(0x0200A09E, 16))
        res["registrations"] = t.read(PLAT_COUNT, 8)
        n = t.read(PLATS_N, 8)
        res["boxes"] = [[s16(t.read(PLATS + i * 8 + j * 2, 16)) for j in range(4)] for i in range(n)]
        if n:
            left, top, right = res["boxes"][0][0], res["boxes"][0][1], res["boxes"][0][2]
            mid = (left + right) // 2
            for _ in range(6):
                t.write(SD + 0x16, 16, (mid + 64) * 4)
                t.write(SD + 0x18, 16, (top - 6) * 4)
                t.run(1)
            rows = []
            for _ in range(60):
                t.run(1)
                live = s16(t.read(PLATS + 2, 16)) if t.read(PLATS_N, 8) else None
                rows.append((t.read(SD + 0x18, 16) / 4.0, t.read(SD + 0x20, 8), live))
            res["on_it"] = sum(1 for y, st, lt in rows if st == 0 and lt is not None and abs(y + 0.25 - lt) <= 2)
            res["frames"] = [(round(y, 2), st, lt) for y, st, lt in rows[::10]]
            res["fell_to"] = rows[-1][0]
        t.shot(os.path.join(out, "P.png"))
    finally:
        t.close()
    return res


def walked_along_a_platform(t):
    """The lead, 2026-11-15, of the Clock Tower's gears: "Samus still falls through when she tries to walk on
    them". The mechanism is the one-way surface itself, not the gear (m5 29): Fusion's walking check takes a
    one-way block one sub-pixel below her feet and then asks for the row one sub-pixel **above** them, and when
    that is one-way too she is inside the platform rather than on it, so it requests mid-air. A standable box is
    one-way for her in just the same way, so the walk is judged here as well as on the gear.

    She is set on the middle of a box and walks along it: the frames she is off the ground with a box still
    under her are counted (knockback excluded -- 05-01 has its own enemies)."""
    n = t.read(PLATS_N, 8)
    if not n:
        return {"error": "no box under her"}
    left, top, right = (s16(t.read(PLATS + j * 2, 16)) for j in (0, 1, 2))
    for _ in range(4):
        t.write(SD + 0x16, 16, ((left + right) // 2 + 64) * 4)
        t.write(SD + 0x18, 16, (top - 2) * 4)
        t.write(SD + 0x1C, 16, 0)
        t.run(1)
    t.run(30)
    rows, hurt, below = [], 0, []
    t.cmd("keys RIGHT")
    for _ in range(40):
        t.run(1)
        n = t.read(PLATS_N, 8)
        box = [s16(t.read(PLATS + j * 2, 16)) for j in (0, 1, 2)] if n else None
        x, y, pose = t.read(SD + 0x16, 16) / 4.0 - 64, t.read(SD + 0x18, 16) / 4.0, t.read(SD + 1, 8)
        ground = t.read(SD + 0x20, 8) == 0
        if pose in (0x11, 0x12, 0x13, 0x14):           # mf SPOSE_GETTING_HURT / _KNOCKED_BACK
            hurt += 1
        elif box and box[0] <= x <= box[2]:
            below.append(round(y + 0.25 - box[1], 2))  # + is below its top: how far she has sunk
        rows.append((round(x, 2), round(y, 2), box and box[1], int(ground), pose))
    t.cmd("keys none")
    t.run(10)
    return {"box": [left, top, right], "frames": len(rows), "knocked back": hurt,
            "frames over its box": len(below), "deepest below its top": max(below) if below else None,
            "every 5": rows[::5], "ended": rows[-1],
            "moved": round(t.read(SD + 0x16, 16) / 4.0 - 64 - (left + right) // 2, 2)}


def dropped_onto_a_platform(img, out, P):
    """The lead, 2026-11-14: "The Garden platforms seem better but I still fell through a little bit." She is
    set down over one of 05-01's platforms from four heights and must still be riding it 40 frames later.
    What this catches is m5 27: Fusion asks whether she is still on the ground at her **foot edges**, and her
    feet come to rest a quarter of a pixel above the floor row that caught her, so the row her feet are on is
    the row above the box -- air, unless clip_at gives it a pixel of grace."""
    t = T.Tracer(img, os.path.join(out, "tmp-D"), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "D: New as SAMUS")
        W.ride_in(p, P, "D: New")
        W.step_off_and_board(p, 0, P, "D: board")
        W.elevator_to_castle(p, P, "D: elevator -> 00-04")
        from .crossing_progress import aria_room_request
        aria_room_request(t, GARDEN[0], GARDEN[1], 120, 120)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(C.A_MENU, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1:
                break
        t.run(40)
        rows = []
        for h in (2, 6, 12, 24):
            n = t.read(PLATS_N, 8)
            if not n:
                break
            left, top, right = (s16(t.read(PLATS + j * 2, 16)) for j in (0, 1, 2))
            mid = (left + right) // 2
            for _ in range(4):
                t.write(SD + 0x16, 16, (mid + 64) * 4)
                t.write(SD + 0x18, 16, (top - h) * 4)
                t.write(SD + 0x1C, 16, 0)
                t.run(1)
            for _ in range(40):
                t.run(1)
            live = s16(t.read(PLATS + 2, 16)) if t.read(PLATS_N, 8) else None
            y = t.read(SD + 0x18, 16) / 4.0
            rows.append({"from": h, "box top then": top, "its live top": live, "her feet": y,
                         "on the ground": t.read(SD + 0x20, 8) == 0,
                         "still on it": live is not None and abs(y + 0.25 - live) <= 3
                                        and t.read(SD + 0x20, 8) == 0})
        # then ride one through a whole cycle: a platform that is coming down leaves her feet above its top,
        # and that is the row the edge probes read (m5 27)
        ride, air = [], 0
        for _ in range(240):
            t.run(1)
            live = s16(t.read(PLATS + 2, 16)) if t.read(PLATS_N, 8) else None
            y = t.read(SD + 0x18, 16) / 4.0
            ground = t.read(SD + 0x20, 8) == 0
            near = live is not None and abs(y + 0.25 - live) <= 4
            if near and not ground:
                air += 1
            ride.append((round(y, 2), live, int(ground)))
        res["ride"] = {"frames": len(ride), "airborne over a box": air,
                       "every 20": ride[::20], "ended": ride[-1]}
        res["drops"] = rows
        res["walk"] = walked_along_a_platform(t)
        t.shot(os.path.join(out, "D.png"))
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
    defines = {"none": {"SM_MUT_NO_PLATS": 1}, "grace": {"SM_MUT_EDGE_GRACE": 1}}.get(mut)
    if defines:
        opts["defines"] = defines
    img, _ = C.build_variant("plats-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    fixed = dict(opts)
    fixed["defines"] = dict(fixed.get("defines") or {})
    fixed["defines"]["SM_MUT_PLATS_FIXED"] = 1
    img_b, _ = C.build_variant("plats-box" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                               front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **fixed)
    n = session(img, out, "N", False, P)
    s = session(img, out, "S", True, P)
    b = held_over_a_box(img_b, out, P)
    res.update({"N": n, "S": s, "B": b})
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
    pl = held_by_a_real_platform(img, out, P)
    res["P"] = pl
    dr = dropped_onto_a_platform(img, out, P)
    res["D"] = dr
    want((pl.get("registrations") or 0) >= 1 and pl.get("boxes"),
         "P: nothing registered as standable in %02d-%02d, so the room proves nothing: %r", GARDEN[0], GARDEN[1], pl)
    want((pl.get("camera") or (0, 0))[1] != 0,
         "P: the camera there is at the origin (%r), which is the one case the old fault did not show, so the "
         "room proves nothing", pl.get("camera"))
    want((pl.get("on_it") or 0) >= 30,
         "P: one of Aria's own standable objects held her on only %r of 60 frames (her feet within 2 px of its "
         "live top, on the ground); frames %r, she ended at y %r",
         pl.get("on_it"), pl.get("frames"), pl.get("fell_to"))
    off = [r for r in (dr.get("drops") or []) if not r["still on it"]]
    want(dr.get("drops") and not off,
         "D: set down over a Garden platform from %r px she is not on it 40 frames later: %r",
         [r["from"] for r in off], off)
    wk = dr.get("walk") or {}
    want(wk.get("frames over its box", 0) >= 10 and abs(wk.get("moved") or 0) >= 8
         and (wk.get("deepest below its top") or 0) <= 8,
         "D: walking along one of %02d-%02d's platforms she sinks %r px below its top (judged over the %r of %r "
         "frames her x was over its box; she moved %r px, knocked back for %r): a surface that answers one-way "
         "a pixel above itself takes her off the ground every frame she walks on it and she drops away from it "
         "(m5 29) -- %r",
         GARDEN[0], GARDEN[1], wk.get("deepest below its top"), wk.get("frames over its box"), wk.get("frames"),
         wk.get("moved"), wk.get("knocked back"), wk.get("every 5"))
    ride = dr.get("ride") or {}
    want(ride.get("frames") and (ride.get("airborne over a box") or 0) <= 4,
         "D: riding a Garden platform for %r frames she was off the ground with its box still under her on %r "
         "of them -- that is the lead's falling through it a little; %r",
         ride.get("frames"), ride.get("airborne over a box"), ride.get("every 20"))
    want(b.get("settled at") is not None and b["settled at"] < 690,
         "B: a box of the check's own at %r did not hold her: she settled at y %r, and the room's floor there is "
         "697.75", B_BOX, b.get("settled at"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-plats-mars-demo": samus_plats}
