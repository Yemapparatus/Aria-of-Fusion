"""The Clock Tower's great gear holds her on its own curve, and she passes up through it (the lead's play
reports of 2026-11-13, "Samus phased through the vertical gear", of 2026-11-14, "Vertical gears are still
intangible", and then "The vertical gears are just not quite right. I bump my head on the top from the bottom,
and their platform doesn't match the curve of their visual geometry"; docs/design/m5-samus-castle.md 23 and 26).

Aria holds a hero up in three ways: the collision map, the standable list (section 14) and a **shape** a room
registers at 0x0201316C. The great gear in 06-10 is one. Its floor function (vanilla 0x0805A748) is read rather
than called, and all of its arithmetic is in src/samus/samus.c: the surface is the circle
y = cy - sqrt(r * r - dx * dx) for |dx| <= r - 6, and it answers nothing while the hero's y velocity is upward,
which is what makes a gear something a hero jumps up through.

samus-shape-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute, in room
06-10 (reached by Aria's room request):
  N  New as SOMA, Aria's own hero: the yardstick -- that the room really does hold a hero up on the gear.
  S  New as SAMUS: dropped over the gear at seven x across it, then put inside the solid band.
Judged:
  - a shape is registered in the room, and its radius is the great gear's (else the room proves nothing);
  - N: Aria's own hero comes to rest above the gear's centre;
  - S: at every one of the seven x she is held **above the gear's centre** -- she does not fall past it;
  - S: at five or more of the seven she settles standing where she was put -- 06-10 holds more than the gear,
    and at a couple of the seven something else of its own takes her -- and at **every** one of those her feet
    come to rest on the circle, within SLACK px of what cy - sqrt(r * r - dx * dx) says;
  - S: and the surface **falls away towards the edge**: her feet at |dx| = 48 are at least 10 px below her feet
    at |dx| = 32, where the circle drops 13 and a flat line drops none. That pair is the lead's "doesn't match
    the curve of their visual geometry";
  - S: walked across the gear from each flank, she gets across it, her feet stay on the circle, and she is on
    the ground the whole way (the lead's "Samus still falls through when she tries to walk on them"), with
    Aria's own hero walked the same way as the yardstick for the curve;
  - S: put inside the solid band she is **not** held there -- the gear is a one-way platform, as it is for
    Aria's own hero, which is the lead's "I bump my head on the top from the bottom".
Both sessions also walk their hero at the **16 px hole** in the same room's floor (m5 17.1 and 38), which Aria's
own hero crosses on his 12 px foot and she used to fall into, stopping 24 px short of the room's door.
Mutations:
  SAMUS_SHAPE_MUTATE=nofoot  (SM_MUT_NO_FOOT)       her centre alone decides her footing again: she falls into
                                                    the hole at x 184 instead of walking over it.
  SAMUS_SHAPE_MUTATE=noshape (SM_MUT_NO_SHAPE)      the unit knows nothing of the shape: she falls past it.
  SAMUS_SHAPE_MUTATE=flat    (SM_MUT_SHAPE_FLAT)    section 23's flat line instead of the circle: the drops
                                                    away from the middle land far off it.
  SAMUS_SHAPE_MUTATE=solid   (SM_MUT_SHAPE_SOLID)   the band is solid from every side, as before: she is held
                                                    inside it instead of passing through.
  SAMUS_SHAPE_MUTATE=grace   (SM_MUT_EDGE_GRACE)    clip_at answers one-way a pixel above the arc again, as it
                                                    did from 2026-11-14: every frame she walks on the gear
                                                    takes her off the ground (Fusion's own rule for a one-way
                                                    surface, m5 29) and she walks off the arc into the middle.
  SAMUS_SHAPE_MUTATE=edges   (SM_MUT_SHAPE_EDGES)   the arc is asked about at each probe's own x rather than at
                                                    her centre, as Aria asks it: her trailing foot edge is
                                                    below the arc on a curve, so she is off the ground for
                                                    much of the walk.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import math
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
DXS = (-48, -32, -16, 0, 16, 32, 48)
SLACK = 3                          # px: how far off the circle a landing may be
PLATS, PLATS_N = 0x0203F640, 0x0203F660     # samus.c: the standable boxes, so a drop onto one is not judged
GEAR_R = 64                        # the great gear's radius, read from its own +0x18


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def shape(t):
    obj = t.read(PROV, 32)
    if not obj:
        return None
    return {"obj": obj, "cx": s16(t.read(obj + 0x42, 16)) + t.read(CAM_X, 16),
            "cy": s16(t.read(obj + 0x46, 16)) + t.read(CAM_Y, 16), "r": s16(t.read(obj + 0x18, 16))}


def circle(g, dx):
    return g["cy"] - int(math.isqrt(max(0, g["r"] * g["r"] - dx * dx)))


def feet(t, samus):
    return t.read(SD + 0x18, 16) / 4.0 if samus else float(s16(t.read(P0 + 0x46, 16)) + t.read(CAM_Y, 16))


def her_x(t, samus):
    return t.read(SD + 0x16, 16) / 4.0 - 64 if samus else float(s16(t.read(P0 + 0x42, 16)) + t.read(CAM_X, 16))


def put(t, samus, x, y):
    """Set down, not dropped: her y velocity is zeroed with every write, so she never builds up a fall that
    could carry her through the gear's band in one frame."""
    for _ in range(5):
        if samus:
            t.write(SD + 0x16, 16, (x + 64) * 4)
            t.write(SD + 0x18, 16, y * 4)
            t.write(SD + 0x1C, 16, 0)
            t.write(SD + 0x1A, 16, 0)
            t.write(SD + 1, 8, 0x04)                   # MID_AIR: every drop starts from the same state, so one
            t.write(SD + 3, 8, 0)                      # that lands badly cannot spoil the next
            t.write(SD + 0x20, 8, 2)
        else:
            t.write(P0 + 0x42, 16, (x - t.read(CAM_X, 16)) & 0xFFFF)
            t.write(P0 + 0x46, 16, (y - t.read(CAM_Y, 16)) & 0xFFFF)
        t.run(1)


STATUS = 0x02013270                # cvaos: the player's status bits; 06-10's Medusa Heads set its stone bit


def no_stone(t):
    """m5 37: this room's Medusa Heads petrify a hero, and since 2026-11-15 they petrify her too -- which is a
    hold, not a walk. The status word is cleared on every frame of a walk, so what is judged below is the gear
    and the floor and nothing else."""
    t.write(STATUS, 16, 0)


def one_walk(t, samus, g, dx0, key, frames):
    """One attempt: set down on the arc at dx0, hold a direction, and stop at the first frame a hit throws her
    (06-10 has enemies of its own, and a knockback is not a walk)."""
    put(t, samus, g["cx"] + dx0, circle(g, dx0) - 2)
    t.run(20)
    rows, off, air = [], [], 0
    t.cmd("keys " + key)
    hurt = 0
    for _ in range(frames):
        no_stone(t)
        t.run(1)
        gg = shape(t)
        x = (t.read(SD + 0x16, 16) / 4.0 - 64) if samus else float(s16(t.read(P0 + 0x42, 16)) + t.read(CAM_X, 16))
        y = feet(t, samus)
        pose = t.read(SD + 1, 8) if samus else 0
        ground = (t.read(SD + 0x20, 8) == 0) if samus else True
        if pose in (0x11, 0x12, 0x13, 0x14):           # mf SPOSE_GETTING_HURT / _KNOCKED_BACK: stop there
            hurt = 1
            break
        dx = int(x) - gg["cx"]
        if abs(dx) <= gg["r"] - 8:                     # over the gear: its own |dx| <= r - 6, less her half-width
            off.append(round(y + (0.25 if samus else 0) - circle(gg, dx), 2))
            if not ground:
                air += 1
        rows.append((round(x, 2), round(y, 2), dx, circle(gg, dx), int(ground), pose))
    t.cmd("keys none")
    t.run(10)
    xs = [r[2] for r in rows]
    return {"from dx": dx0, "key": key, "frames": len(rows), "frames over the gear": len(off),
            "worst off the circle": max((abs(v) for v in off), default=None), "off the ground": air,
            "stopped by a hit": hurt, "dx from": xs[0] if xs else None, "dx to": xs[-1] if xs else None,
            "crossed": abs(xs[-1] - xs[0]) if xs else 0, "every 4": rows[::4], "off by": off}


def walk(t, samus, g, dx0, key, frames=34, tries=3):
    """The lead, 2026-11-15: "I can see that they have the curved geometry now, but Samus still falls through
    when she tries to walk on them." The drops settle her on the arc; walking is a different question, and the
    answer was Fusion's own rule for a one-way surface (m5 29, mf SamusCheckWalkingSidesCollision): a one-way
    block one sub-pixel below her feet and another one sub-pixel **above** them means she is inside the platform
    rather than on it, and it requests mid-air. The pixel of grace of m5 27 made every surface answer one-way a
    pixel above itself, so every frame she walked on the gear took her off the ground, and Fusion's landing
    could not catch her again (a one-way block is landed on only by crossing its top): she walked off the arc
    into the middle of the gear and out of the bottom. The best of a few attempts is kept, because a hit from
    one of the room's own enemies ends an attempt."""
    best = None
    for _ in range(tries):
        w = one_walk(t, samus, shape(t) or g, dx0, key, frames)
        if best is None or w["frames over the gear"] > best["frames over the gear"]:
            best = w
        if not w["stopped by a hit"]:
            break
    return best


HOLE = (176, 191)                  # m5 17.1: the 16 px hole in 06-10's floor, between the gear floor and solid
HOLE_FROM = (164, 160)             # where each hero is put to walk at it, and the row they walk on
                                   # (on the gear floor, whose carry drags a hero left a few pixels a frame)
FOOT_FRAMES = 0x0203F684           # samus.c: answers her foot gave that her centre alone did not


def walked_over_the_hole(t, samus, frames=60):
    """m5 38 (section 17.4): the 16 px hole in 06-10's floor. Aria's own hero crosses it on a foot 12 px wide;
    her footing is decided under her centre, and Fusion's own foot edges at +- 7.5 px land half a pixel inside
    a hole of exactly two of Aria's cells, so she fell in and was stopped 24 px short of the room's door."""
    put(t, samus, HOLE_FROM[0], HOLE_FROM[1])
    no_stone(t)
    t.run(10)
    t.cmd("keys RIGHT")                                # the gear floor under them carries; let it settle first
    for _ in range(8):
        no_stone(t)
        t.run(1)
    y0 = feet(t, samus)
    before = t.read(FOOT_FRAMES, 32) if samus else 0
    rows, room = [], t.read(0x02000088, 32)
    for _ in range(frames):
        no_stone(t)
        t.run(1)
        if t.read(0x02000088, 32) != room:             # the room's door is 50 px past the hole: stop there
            break
        rows.append((round(her_x(t, samus), 2), round(feet(t, samus), 2),
                     t.read(SD + 0x20, 8) if samus else 0))
    t.cmd("keys none")
    t.run(4)
    near = [r for r in rows if r[0] <= HOLE[1] + 8] or rows                # before the room's door, not past it
    return {"from": list(HOLE_FROM), "started at": y0, "reached x": max(r[0] for r in rows),
            "deepest dip": round(max(r[1] for r in near) - y0, 2),
            "its foot answered": (t.read(FOOT_FRAMES, 32) - before) if samus else None,
            "every 5": rows[::5]}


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
        g = shape(t)
        res["shape"] = g and {k: v for k, v in g.items() if k != "obj"}
        if not g:
            return res
        if not samus:
            put(t, samus, g["cx"], circle(g, 0) - 4)
            t.run(45)
            gg = shape(t)
            res["feet"] = feet(t, samus)
            res["above the centre"] = gg["cy"] - res["feet"]
            t.shot(os.path.join(out, "%s.png" % tag))
            res["walks"] = [walk(t, samus, gg, -40, "RIGHT")]
            res["the hole"] = walked_over_the_hole(t, samus)
            return res
        res["walks"] = [walk(t, samus, g, -40, "RIGHT"), walk(t, samus, g, 40, "LEFT")]
        t.shot(os.path.join(out, "%s-walk.png" % tag))
        rows = []
        for dx in DXS:
            gg = shape(t)
            put(t, samus, gg["cx"] + dx, circle(gg, dx) - 12)
            asked0 = t.read(0x0203B0DC, 32)
            tr = []
            for _ in range(45):
                no_stone(t)                            # m5 37: this room's Medusa Heads hold a hero still
                t.run(1)
                tr.append((t.read(SD + 0x18, 16) / 4.0, t.read(SD + 1, 8), t.read(SD + 0x20, 8)))
            gg = shape(t)
            f = feet(t, samus)
            boxes = [[s16(t.read(PLATS + i * 8 + j * 2, 16)) for j in range(4)]
                     for i in range(t.read(PLATS_N, 8))]
            rx = t.read(SD + 0x16, 16) / 4.0 - 64
            on_box = [b for b in boxes if b[0] - 8 <= rx <= b[2] + 8]
            rows.append({"dx": dx, "feet": f, "the circle says": circle(gg, dx), "a box is under her": on_box,
                         "settled where she was put": t.read(SD + 1, 8) == 0 and abs(rx - (gg["cx"] + dx)) <= 2,
                         "shape answered": t.read(0x0203B0DC, 32) - asked0,
                         "off by": round(f - circle(gg, dx), 2), "obj": "0x%08X" % gg["obj"],
                         "centre": (gg["cx"], gg["cy"]), "r": gg["r"], "pose": t.read(SD + 1, 8),
                         "x": t.read(SD + 0x16, 16) / 4.0 - 64, "standing": t.read(SD + 0x20, 8),
                         "trace": [(round(a, 2), round(b, 2), c) for a, b, c in tr] if dx == 0 else []})
        res["drops"] = rows
        res["worst"] = max(abs(r["off by"]) for r in rows)
        t.shot(os.path.join(out, "%s.png" % tag))
        gg = shape(t)
        surf = circle(gg, 0)
        put(t, samus, gg["cx"], surf + 6)
        ys = []
        for _ in range(40):
            no_stone(t)
            t.run(1)
            ys.append(feet(t, samus))
        # last of all, because crossing it takes her through the room's own door and out of 06-10
        res["the hole"] = walked_over_the_hole(t, samus)
        res["from inside the band"] = {"put at": surf + 6, "surface": surf, "ended": ys[-1],
                                       # the room's own floor is 16 px under the top of the arc, so "through"
                                       # is anywhere clear of the rim, not a long fall
                                       "passed through": ys[-1] >= surf + 12,
                                       "every 8": [round(v, 2) for v in ys[::8]]}
        t.shot(os.path.join(out, "%s-inside.png" % tag))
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
    defines = {"nofoot": {"SM_MUT_NO_FOOT": 1}, "noshape": {"SM_MUT_NO_SHAPE": 1}, "flat": {"SM_MUT_SHAPE_FLAT": 1},
               "solid": {"SM_MUT_SHAPE_SOLID": 1},
               "grace": {"SM_MUT_EDGE_GRACE": 1},
               "edges": {"SM_MUT_SHAPE_EDGES": 1}}.get(mut)
    if defines:
        opts["defines"] = defines
    img, _ = C.build_variant("shape-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = session(img, out, "N", False, P)
    s = session(img, out, "S", True, P)
    res.update({"N": n, "S": s})
    want(n.get("shape") and s.get("shape") and s["shape"]["r"] == GEAR_R,
         "no shape of the great gear's radius %d is registered in %02d-%02d (N %r, S %r), so the room proves "
         "nothing", GEAR_R, ROOM[0], ROOM[1], n.get("shape"), s.get("shape"))
    want((n.get("above the centre") or -1) > 0,
         "N: Aria's own hero does not come to rest above the gear's centre (feet %r, shape %r), so the room "
         "proves nothing", n.get("feet"), n.get("shape"))
    want(s.get("drops"), "S: she was never dropped over the gear (%r)", s.get("shape"))
    if s.get("drops"):
        centre = s["shape"]["cy"]
        past = [r for r in s["drops"] if r["feet"] >= centre]
        want(not past, "S: at %d of the %d places across the gear she is not held above its centre at all -- "
                       "she falls past it: %r", len(past), len(s["drops"]),
             [{"dx": r["dx"], "feet": r["feet"]} for r in past])
        judged = [r for r in s["drops"] if r["settled where she was put"] and not r["a box is under her"]]
        want(len(judged) >= 5, "S: only %d of the %d places across the gear left her standing where she was put "
                               "(06-10 holds more than the gear), so its curve is barely judged: %r",
             len(judged), len(s["drops"]), [r["dx"] for r in judged])
        off = [{"dx": r["dx"], "feet": r["feet"], "the circle says": r["the circle says"], "off by": r["off by"]}
               for r in judged if abs(r["off by"]) > SLACK]
        want(not off, "S: at %d of the %d places that left her standing where she was put her feet do not come "
                      "to rest on the gear's circle (more than %d px off): %r",
             len(off), len(judged), SLACK, off)
        near = [r for r in judged if abs(r["dx"]) == 32]
        far = [r for r in judged if abs(r["dx"]) == 48]
        want(near and far and min(f["feet"] for f in far) - max(n["feet"] for n in near) >= 10,
             "S: the gear's surface does not fall away towards its edge (at |dx| 32 her feet are %r, at 48 %r, "
             "and the circle drops 13 px between them): it is a flat line, not a curve",
             [n["feet"] for n in near], [f["feet"] for f in far])
    nw = (n.get("walks") or [{}])[0]
    want((nw.get("frames over the gear") or 0) >= 10 and (nw.get("worst off the circle") or 99) <= SLACK + 2,
         "N: Aria's own hero walking on the gear does not keep his feet on the circle (worst %r px off over %r "
         "frames, and he moves in whole pixels), so the circle is not the surface the game itself walks and "
         "her walk below is judged against the wrong curve", nw.get("worst off the circle"),
         nw.get("frames over the gear"),
         nw.get("every 4"))
    for w in (s.get("walks") or []):
        want((w.get("frames over the gear") or 0) >= 18 and (w.get("crossed") or 0) >= 20,
             "S: walking from dx %+r she got %r px along the gear over %r frames of %r (dx %r -> %r, stopped by "
             "a hit: %r): %r", w.get("from dx"), w.get("crossed"), w.get("frames over the gear"),
             w.get("frames"), w.get("dx from"), w.get("dx to"), w.get("stopped by a hit"), w.get("every 4"))
        want((w.get("off the ground") or 0) <= 2,
             "S: walking from dx %+r she is off the ground for %r of the %r frames she is over the gear: "
             "Fusion takes her to be inside a one-way platform rather than on it and requests mid-air every "
             "frame (m5 29) -- %r", w.get("from dx"), w.get("off the ground"), w.get("frames over the gear"),
             w.get("every 4"))
        want(w.get("worst off the circle") is not None and w["worst off the circle"] <= SLACK,
             "S: walking from dx %+r her feet leave the gear's circle by %r px (more than %d): %r",
             w.get("from dx"), w.get("worst off the circle"), SLACK, w.get("off by"))
    want(len(s.get("walks") or []) == 2, "S: she was not walked across the gear (%r)", s.get("walks"))
    nh, sh = n.get("the hole") or {}, s.get("the hole") or {}
    ndip = nh.get("deepest dip")
    sdip = sh.get("deepest dip")
    want((nh.get("reached x") or 0) >= HOLE[1] + 4 and ndip is not None and ndip <= 2,
         "N: Aria's own hero does not walk over the 16 px hole at x %r in %02d-%02d (he reached x %r, dipping "
         "%r px), so the room proves nothing about it: %r", list(HOLE), ROOM[0], ROOM[1], nh.get("reached x"),
         nh.get("deepest dip"), nh)
    want((sh.get("reached x") or 0) >= HOLE[1] + 4,
         "S: walking at the same hole she reached x %r where Aria's own hero reached %r: her footing is decided "
         "under her centre and Fusion's own foot edges land half a pixel inside a hole of two of Aria's cells, "
         "so she falls in and is stopped short of the room's door (m5 17.2, 38) -- %r",
         sh.get("reached x"), nh.get("reached x"), sh)
    want(sdip is not None and ndip is not None and sdip <= ndip + 2,
         "S: crossing the hole she dips %r px where Aria's own hero dips %r", sdip, ndip)
    ins = s.get("from inside the band") or {}
    want(ins.get("passed through"),
         "S: put inside the gear's solid band she is held there instead of passing through (%r): it is solid "
         "from every side, not a platform", ins)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-shape-mars-demo": samus_shape}
