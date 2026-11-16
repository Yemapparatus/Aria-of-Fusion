"""What remained for Samus after the sixth report's repairs (the lead, 2026-11-16: "Frozen flame demon wings move with
screen", "Graham still only takes one hit before becoming undamageable", "Legion corpse spawns hurt Samus but can't
be damaged"; docs/design/m7-sixth-report.md 21).

samus-graham-mars-demo   Graham's fight (09-04; src/samus/weapons.c enemy_box, the flash rule). New as SAMUS, Aria's
  room request into 09-04 at x 40, RIGHT for 60 frames, A pressed through his scene (700 frames: the fight starts
  with a second Graham, enemy 0x6F with 1500 HP and a hit handler), then B tapped for 400 frames at him. Judged: his
  HP falls at least three times (Aria's own collision step lets every new attack of the player hit him: cvaos
  sub_080421AC remembers the ids of the last three attacks, +0x74-+0x76, read; measured 2026-11-16: 1500 -> 1492 in
  eight hits of 1, his defence 100).
Mutation: SAMUS_GRAHAM_MUTATE=flash (SM_MUT_FLASH_HOLDS): a set +0x2D holds her off for good, as before; one hit.

samus-corpses-mars-demo   Legion's corpses (07-37; weapons.c hit_live_body). New as SAMUS, put in 07-36 at x 20 and
  walked RIGHT into 07-37 for 420 frames, 500 frames with no key (Legion's intro and the start of his fight), then B
  tapped for 600 frames. Judged: a corpse (enemy 0x6C with 200 HP, made in slots 0x49-0xCF by EntityCreateInRange,
  read: cvaos sub_0809F410's maker) is in a slot past 0x48 and loses HP to her (measured: 200 -> 110).
Mutation: SAMUS_CORPSES_MUTATE=low (SM_MUT_LOW_SLOTS): the pass walks slots 0x1B-0x48 only, as before; none is hit.

samus-freeze-camera-mars-demo   A frozen Flame Demon (07-13; src/samus/freeze.c sm_frozen_update). New as SAMUS, Aria's
  room request into 07-13 at x 336 (48 px left of him), her beam (the demo's kit: the Ice Beam) fired three times
  RIGHT and three times UP, then LEFT for 60 frames (the camera follows) and 60 frames still. Judged: his parts (the
  body and eight wing parts, a child's +0x1C him) all frozen, the camera moved, and every frozen part keeps its room
  position (Aria moves a part placed from its parent only through its own update; the body, +0x59 bit 1 set, is moved
  by Aria's camera step, cvaos sub_08000F60).
Mutation: SAMUS_FREEZECAM_MUTATE=screen (SM_MUT_FROZEN_ON_SCREEN): the wing parts keep their place on the screen.

samus-gear-drop-mars-demo   A Clock Tower gear (06-04, its shape at 0x0201316C; the lead: "Vertical Gears in clock tower
  can be dropped down through - shouldn't be able to"; src/samus/samus.c GEAR_NO_DROP). Two sessions, New as SOMA
  (the yardstick) and New as SAMUS, each put on the gear's top (x 96) and then DOWN held with A pressed for 2 frames
  of every 12, 60 frames. Judged: Soma stays on the gear (his feet never below its centre, y 288: measured, its
  turning rim carries him down to 258); and so does she (Fusion's own drop through a one-way platform took her to
  y 388).
Mutation: SAMUS_GEARDROP_MUTATE=drop (SM_MUT_GEAR_DROP): Fusion is told of DOWN; she drops through.

samus-grand-cross-mars-demo   Julius's Grand Cross (05-06; the lead: "Julius's Grand Cross doesn't pull Samus";
  samus.c, the shape's push). Two sessions, New as SOMA (the yardstick) and New as SAMUS, each put in 05-06 at x 60 with
  Julius's HP written down to 1500 (his Grand Cross, state 8, comes then: measured) and her energy kept up, no key.
  Judged: in the frames Julius is in state 8, each is pulled to within 16 px of his x (measured: Soma 65 -> 156 in
  120 frames; she stood at 132).
Mutation: SAMUS_GRANDCROSS_MUTATE=none (SM_MUT_NO_SHAPE_PUSH): the shape's push is not asked; she is not pulled.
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

P0, SLOT = 0x020004E4, 0x84
CAM_X, CAM_Y = 0x0200A09A, 0x0200A09E
GRAHAM, LEGION, FLAME_DEMON, JULIUS = 0x6F, 0x6C, 0x68, 0x6E


def image(name, base, mut, defines):
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut:
        opts["defines"] = {defines[mut]: 1}
    img, _ = C.build_variant(name + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    return img


def castle(img, out, tag, P, hero=0):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=120)
    p = AP.Play(t, P)
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    if hero == 1:
        H.new_game(p, 1, P, "New as SOMA")
    else:
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "ride")
        W.step_off_and_board(p, 0, P, "board")
        W.elevator_to_castle(p, P, "elevator")
    p.run(100)
    return t, p


def room_y(t):
    return AP.AC.sx(t.read(P0 + 0x46, 16)) + t.read(CAM_Y, 16)


def slots(t, pred):
    """The entity slots 0x1B-0xCF holding an update for which pred(address) holds."""
    return [e for e in range(0x1B, 0xD0) if t.read(P0 + e * SLOT, 32) and pred(P0 + e * SLOT)]


def hp(t, a):
    return AP.AC.sx(t.read(a + 0x34, 16))


def tap(t, keys, n, every=8):
    for i in range(n):
        t.keys(keys if i % every < 2 else "none")
        t.run(1)


def finish(check, out, res, P):
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def samus_graham(check="samus-graham-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_GRAHAM_MUTATE", "")
    img = image("graham-demo", base, mut, {"flash": "SM_MUT_FLASH_HOLDS"})
    res, P = {"mutation": mut or None, "base": base, "hp": []}, []
    t, p = castle(img, out, "S", P)
    try:
        aria_room_request(t, 9, 4, 40, 120)
        p.run(40)
        t.keys("RIGHT")
        p.run(60)
        tap(t, "A", 700)
        him = slots(t, lambda a: t.read(a + 0x36, 8) == GRAHAM and t.read(a + 0x80, 32))
        res["slots"] = ["%02X" % e for e in him]
        if him:
            a = P0 + him[0] * SLOT
            last = hp(t, a)
            res["hp"].append(last)
            for i in range(400):
                t.keys("B" if i % 8 < 2 else "none")
                t.run(1)
                if hp(t, a) != last:
                    last = hp(t, a)
                    res["hp"].append(last)
        t.keys("none")
        t.shot(os.path.join(out, "graham.png"))
    finally:
        t.close()
    falls = sum(1 for x, y in zip(res["hp"], res["hp"][1:]) if y < x)
    res["falls"] = falls
    if falls < 3:
        P.append("Graham's HP fell %d times under 400 frames of her fire: %r" % (falls, res))
    return finish(check, out, res, P)


def samus_corpses(check="samus-corpses-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_CORPSES_MUTATE", "")
    img = image("corpses-demo", base, mut, {"low": "SM_MUT_LOW_SLOTS"})
    res, P = {"mutation": mut or None, "base": base}, []
    t, p = castle(img, out, "S", P)
    seen = {}
    try:
        aria_room_request(t, 7, 36, 20, 120)
        p.run(40)
        t.keys("RIGHT")
        p.run(420)
        t.keys("none")
        p.run(500)
        res["room"] = list(W.a_room(t))
        for i in range(600):
            t.keys("B" if i % 8 < 2 else "none")
            t.run(1)
            if i % 4 == 0:
                for e in slots(t, lambda a: t.read(a + 0x36, 8) == LEGION and (a - P0) // SLOT > 0x48
                               and hp(t, a) > 0):
                    h = hp(t, P0 + e * SLOT)
                    seen[e] = min(seen.get(e, h), h)
        t.keys("none")
        t.shot(os.path.join(out, "corpses.png"))
    finally:
        t.close()
    res["corpses"] = {"%02X" % e: v for e, v in sorted(seen.items())}
    if not seen:
        P.append("no corpse of Legion's in a slot past 0x48: %r" % res)
    elif not any(v < 200 for v in seen.values()):
        P.append("no corpse lost HP to her fire: %r" % res["corpses"])
    return finish(check, out, res, P)


def samus_freeze_camera(check="samus-freeze-camera-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_FREEZECAM_MUTATE", "")
    img = image("freezecam-demo", base, mut, {"screen": "SM_MUT_FROZEN_ON_SCREEN"})
    res, P = {"mutation": mut or None, "base": base}, []
    t, p = castle(img, out, "S", P)

    def parts():
        body = {P0 + e * SLOT for e in slots(t, lambda a: t.read(a + 0x36, 8) == FLAME_DEMON)}
        return {e: (AP.AC.sx(t.read(P0 + e * SLOT + 0x42, 16)) + t.read(CAM_X, 16),
                    AP.AC.sx(t.read(P0 + e * SLOT + 0x46, 16)) + t.read(CAM_Y, 16))
                for e in slots(t, lambda a: a in body or t.read(a + 0x1C, 32) in body)}
    try:
        aria_room_request(t, 7, 13, 336, 100)          # (the request's y lands 48 px lower)
        p.run(40)
        t.keys("RIGHT")
        p.run(3)
        for keys in ("B", "B", "B", "UP+B", "UP+B", "UP+B"):
            t.keys(keys)
            p.run(2)
            t.keys("UP" if "UP" in keys else "none")
            p.run(14)
        rec = bytes(t.mem(0x0203D300, 40 * 6))
        frozen = {rec[i * 6 + 4] for i in range(40) if rec[i * 6 + 5]}
        a, cam0 = parts(), (t.read(CAM_X, 16), t.read(CAM_Y, 16))
        t.keys("LEFT")
        p.run(60)
        t.keys("none")
        p.run(60)
        b, cam1 = parts(), (t.read(CAM_X, 16), t.read(CAM_Y, 16))
        t.shot(os.path.join(out, "flame-demon.png"))
    finally:
        t.close()
    res.update({"parts": len(a), "frozen": sorted("%02X" % e for e in a if e in frozen), "camera": [cam0, cam1],
                "moved": {"%02X" % e: [a[e], b.get(e)] for e in a if b.get(e) != a[e]}})
    if not (len(a) >= 9 and all(e in frozen for e in a)):
        P.append("the Flame Demon was not frozen whole: %r" % res)
    elif cam0 == cam1:
        P.append("the camera did not move: %r" % res)
    elif res["moved"]:
        P.append("frozen parts moved in the room while the camera moved: %r" % res["moved"])
    return finish(check, out, res, P)


def gear_session(img, out, tag, hero, P):
    t, p = castle(img, out, tag, P, hero)
    ys = []
    try:
        aria_room_request(t, 6, 4, 96, 150)
        p.run(60)
        ys.append(room_y(t))
        for i in range(60):
            t.keys("DOWN+A" if i % 12 < 2 else "DOWN")
            t.run(1)
            ys.append(room_y(t))
        t.keys("none")
        t.shot(os.path.join(out, tag + "-gear.png"))
    finally:
        t.close()
    return {"y_first": ys[0], "y_max": max(ys), "y_last": ys[-1]}


def samus_gear_drop(check="samus-gear-drop-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_GEARDROP_MUTATE", "")
    img = image("geardrop-demo", base, mut, {"drop": "SM_MUT_GEAR_DROP"})
    res, P = {"mutation": mut or None, "base": base}, []
    n = res["N"] = gear_session(img, out, "N", 1, P)
    s = res["S"] = gear_session(img, out, "S", 0, P)
    limit = 288                                        # the gear's centre (y 288, radius 64): below it is through
                                                       # (Soma rides its turning rim down to 258, measured)
    if not (n["y_max"] <= limit):
        P.append("Soma, the yardstick, went down through the gear: %r" % n)
    if not (s["y_max"] <= limit):
        P.append("DOWN with A took her down through the gear (her feet to y %d, Soma's to %d): %r"
                 % (s["y_max"], n["y_max"], s))
    return finish(check, out, res, P)


def cross_session(img, out, tag, hero, P):
    t, p = castle(img, out, tag, P, hero)
    jul = P0 + 0x24 * SLOT
    res = {"pulled": []}
    try:
        aria_room_request(t, 5, 6, 60, 120)
        p.run(40)
        for f in range(1300):
            if f == 460:
                t.write(jul + 0x34, 16, 1500)          # Julius's HP down: his Grand Cross comes
            if f % 40 == 0:
                t.write(0x0201327A, 16, 300 if hero == 1 else 99)   # the hero's HP word kept up
            t.run(1)
            if t.read(jul, 32) and t.read(jul + 0x36, 8) == JULIUS and t.read(jul + 0x0A, 8) == 8:
                jx = AP.AC.sx(t.read(jul + 0x42, 16)) + t.read(CAM_X, 16)
                res["pulled"].append(abs(W.a_x(t) - jx))
        t.shot(os.path.join(out, tag + "-cross.png"))
    finally:
        t.close()
    res["frames"] = len(res["pulled"])
    res["nearest"] = min(res["pulled"]) if res["pulled"] else None
    res["pulled"] = res["pulled"][::20]
    return res


def samus_grand_cross(check="samus-grand-cross-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_GRANDCROSS_MUTATE", "")
    img = image("grandcross-demo", base, mut, {"none": "SM_MUT_NO_SHAPE_PUSH"})
    res, P = {"mutation": mut or None, "base": base}, []
    n = res["N"] = cross_session(img, out, "N", 1, P)
    s = res["S"] = cross_session(img, out, "S", 0, P)
    if not (n["frames"] and n["nearest"] is not None and n["nearest"] <= 16):
        P.append("Soma, the yardstick, was not pulled to Julius in his Grand Cross: %r" % n)
    if not (s["frames"] and s["nearest"] is not None and s["nearest"] <= 16):
        P.append("she was not pulled to Julius in his Grand Cross (nearest %r px; Soma %r): %r"
                 % (s["nearest"], n["nearest"], s))
    return finish(check, out, res, P)


CHECKS = {"samus-graham-mars-demo": samus_graham, "samus-corpses-mars-demo": samus_corpses,
          "samus-freeze-camera-mars-demo": samus_freeze_camera, "samus-gear-drop-mars-demo": samus_gear_drop,
          "samus-grand-cross-mars-demo": samus_grand_cross}
