"""Her shots reach what has no HP of its own (the lead's sixth play report, 2026-11-16: "Big Golem has broken hit
boxes, he doesn't shield and is really hard to hit"; src/samus/weapons.c enemy_box; docs/design/m7-sixth-report.md 4).

samus-parts-mars-demo   The demo image of `make demo-mars`. One tracer session, under a minute: New as SAMUS, Aria's
  room request to Big Golem's room 03-19 (x 40), RIGHT for 20 frames, then B tapped for 150 frames at him. Big Golem is
  a body (enemy 0x45 with its HP, 1200) and parts with no HP whose hit handler (cvaos sub_080AD00C) answers for him;
  Aria's own collision step calls a part's handler when the player's attack reaches it, and her pass used to take only
  entities with HP. Judged: her shots hit parts (the unit's count at WPN+0x94) and Big Golem's HP falls by at least
  200 (measured 2026-11-16: 1200 -> 213; with the damage scale of section 22 he dies, 1200 -> -1350).
Mutation: SAMUS_PARTS_MUTATE=hp (SM_MUT_HP_ONLY): the pass takes only entities with HP again; no part is hit.

samus-puzzle-mars-demo   The Study's back-dash head (02-18, special object 0x37; the lead: "Simply open the puzzle
  for her"; src/samus/samus.c puzzle_check). Two sessions: New as SOMA (the yardstick) and New as SAMUS, each put in
  02-18 at x 100 and walked RIGHT for 150 frames. Judged: Soma is stopped by the shut head (x at most 210, still in
  02-18), and she passes it (into 02-11, the room beyond, or past x 260).
Mutation: SAMUS_PUZZLE_MUTATE=shut (SM_MUT_PUZZLE_SHUT): the head is left as it is; she is stopped as Soma is.

samus-crate-mars-demo   The Study's pushable crate (02-10, made by special object 0x01, cvaos sub_08033370; the lead:
  "The pushable box puzzle in study is intangible"; src/samus/samus.c crate_snapshot). New as SAMUS, 02-10 at x 190,
  RIGHT for 120 frames. Judged: the crate moves right by at least 20 px (Soma pushes it 53 px in the same walk,
  measured) and she never gets past its left edge (her x below the crate's x less 8 on every frame).
Mutation: SAMUS_CRATE_MUTATE=air (SM_MUT_CRATE_AIR): the crate is air to her again; she walks through it.

samus-elevator-mars-demo   The Arena's elevator (08-05, special object 0x17; the lead: "The Arena elevator is
  intangible, results in a softlock without flight"; src/samus/samus.c plats_snapshot). New as SAMUS, 08-05 at the
  top (x 120), DOWN for 170 frames, then UP for 200; then put near its floor's two ends (x 82 and 158, clear of the
  shaft's sides). Judged: she stands on its floor at the top (feet within 2 px of y 159, where Aria's own hero stands, measured), is at the first
  floor down after DOWN (y 415, within 2 px, the object's own floor 1), back at the top after UP, and stands at both
  ends of its floor (the shaft's width, the lead's gaps). Aria's own rule for the keys (within 32 px of its middle)
  holds for her as for Soma (measured at x 70 and 170: neither moves it).
Mutation: SAMUS_ELEVATOR_MUTATE=air (SM_MUT_ELEVATOR_AIR): its floor is air to her; she falls to the shaft's
  bottom. SAMUS_ELEVATOR_MUTATE=narrow (SM_MUT_ELEV_NARROW): the first build's 48 px floor; she falls at its ends.

samus-hurtbox-mars-demo   Her hurtbox no larger than Soma's (the lead: "Samus is too big in ball form to dodge Death or
  Balore", and in every pose, the ball no larger than his crouching box; src/samus/samus.c her_hurtbox). Two
  sessions in 00-03: New as SOMA standing, then DOWN (crouching); New as SAMUS standing, DOWN (crouching), DOWN again
  (the ball). Each time the player hurtbox Aria laid out (IWRAM 0x03001A50: x0, y0, x1, y1) is read. Judged: hers
  standing is no larger than his standing (width and height), and hers crouching and in the ball no larger than his
  crouching.
samus-balls-mars-demo   The Top Floor's wrecking ball (09-18: special object 0x13, its ball at x 72, the wall it breaks,
  special object 9, at x 144; the lead: "build it"; src/samus/candles.c balls). New as SAMUS, 09-18 at x 30 facing
  the ball, B tapped every 12 frames for 300 frames. Judged: the swing's speed (the parent's +0x50) moved, and the wall
  entity is gone (its update no longer the wall's: broken), as Soma's swings break it.
Mutation: SAMUS_BALLS_MUTATE=none (SM_MUT_NO_BALLS): the ball takes nothing from her; the wall stands.
samus-balls-behind-mars-demo   The same from behind the wall (the lead, 2026-11-23: "Samus wave beam should allow
  breaking the top floor dead end wrecking ball from behind"; lane PA): 09-18 at x 156, against the wall, facing LEFT,
  B tapped every 12 frames for up to 600 frames: her Wave Beam (the demo kit's beams 0x1F) through the wall to the ball,
  84 px from her. The same judgment (measured: the wall broken after about 370 frames; from there Aria's push adds
  only on every other hit, by the side the ball is on). Mutation: SAMUS_BALLS_MUTATE=window80 (SM_MUT_BALL_WINDOW_80): Aria's 80 px window;
  the ball takes nothing from there and the wall stands.

samus-chests-mars-demo   The Forbidden Area's chests (special object 0x18; the lead: "a long hallway with treasure chests,
  then in the next room there's a chest containing a bunch of Rippers"; src/samus/candles.c chests). Two sessions,
  New as SAMUS: in 10-10 at x 1080 facing the chest at x 1152, and in 10-11 at x 140 facing the Ripper chest at x 64,
  B tapped every 12 frames for 120 frames. Judged: each chest is opened by its own update (the unit's count at EWRAM
  0x0203DC22, taken when the chest's state leaves 0 in the wrapped update); in 10-11 Rippers (enemy 0x4A) are let
  out (measured: 9).
Mutation: SAMUS_CHESTS_MUTATE=shut (SM_MUT_CHEST_SHUT): her fire opens nothing.

samus-legion-mars-demo   The room before Legion and Legion's own (the lead: "The room right before Legion has a floor
  issue where Samus clips into it", "Legion doesn't spawn and results in a softlock"; src/samus/samus.c
  aria_surface). Two sessions, New as SOMA (the yardstick) and New as SAMUS, each put in 07-36 at x 20 and walked RIGHT
  into 07-37 (and then no key). Judged: her feet in the dip (x 100-140) at Soma's height there (his: 167, measured in
  the same check), and in 07-37 Legion's intro runs to its end for her as for him: Aria's boss bit (0x0200042C bit 1),
  the intro's hold (0x0200001B = 8, measured; the door's 4 comes and goes before it), and the hold let go (the camera's pan up to Legion and back done, the fight on).
Mutation: SAMUS_LEGION_MUTATE=shallow (SM_MUT_SNAP_SHALLOW): her floor snap reaches 8 px only; she walks the dip 8 px
  low. SAMUS_LEGION_MUTATE=camera (SM_MUT_CAMERA_DIRECT): her scroll of before, past Aria's camera lock; the intro
  never lets go of her (the lead's "the boss still refuses to spawn").

samus-ride-mars-demo   The Arena's bottom challenge room (08-11: a platform, special object 0x22, at x 64 before twelve
  Beam Skeletons; the lead: "The bottom challenge room of arena doesn't function"; src/samus/samus.c PLAT_SAG and the
  carry in spike_check). New as SAMUS, put on the platform (x 64), no key for 160 frames. Judged: the platform
  leaves its waiting state (its +0x0B, after 60 frames of her standing on it) and she is carried with it (her x up by
  50 px or more while she holds nothing).
Mutation: SAMUS_RIDE_MUTATE=sag (SM_MUT_PLAT_NO_SAG): the window of before; the platform never starts.

samus-warp-mars-demo   Saving after a warp (the lead: "Can't save after using warp - suspend fixes it"; src/samus/samus.c
  idle_state). New as SAMUS: Aria's room request to warp room 01-12 (a visited warp point), then to warp room 00-01;
  UP opens the warp map (Aria's state 7), LEFT picks 01-12, A warps; then a statue save in 00-14 (samus_life's
  route). Judged: the warp took her to 01-12, slot 0's state byte (+0x0A) is back to 0 within 120 frames of the
  arrival (the warp leaves 0x11, measured), and the statue save wrote the chip (it differs from before the save).
Mutation: SAMUS_WARP_MUTATE=keep (SM_MUT_KEEP_STATE): the state byte stays 0x11; the statue offers no save.

samus-ceiling-mars-demo   Spikes in a ceiling (the lead: "there are some spikes on the ceilling that don't seem to have a
  hitbox", the Arena's challenge room 08-11; src/samus/samus.c spike_check). New as SAMUS, Aria's room request into
  08-11 just under its ceiling at x 200 (no spikes above: the yardstick) and at x 396 (under its spike cells, row 72,
  measured), 30 frames each. Judged: none taken at x 200, and at x 396 a spike above her head counted and her spike
  hit given (the unit's counters at 0x0203DC2C and 0x0203F628).
  Batch 14 (the lead, 2026-11-26: the lower Clock Tower's ceiling spikes): 06-21 at x 100, driven up into its
  ceiling (her head put on the solid row and Fusion's y speed set upward for 20 frames, so no rise through the spikes
  catches them first): her head stays at the solid row, inside two rows of spike cells. Judged: within those 20 frames the
  ceiling's spikes are taken and a spike hit is given (her hurt pose then holds the rest off), and her energy falls.
Mutation: SAMUS_CEILING_MUTATE=none (SM_MUT_NO_CEILING_SPIKES): only the cells at her feet are asked; no hit.
  SAMUS_CEILING_MUTATE=head (SM_MUT_CEILING_HEAD_ONLY): the cell above her head alone; pressed, no hit.

samus-freeze-parts-mars-demo   A frozen enemy is frozen whole (the lead's freezing notes: "Poison worm ... still move
  while frozen", "Frozen Triton still has a hitbox on his trident", "Ice doesn't seem to freeze fish head";
  src/samus/freeze.c freeze_group, enemy_part). New as SAMUS (the demo's kit: the Ice Beam), one session: 07-14 at
  x 110 firing RIGHT at Triton (enemy 0x43; his trident a child, +0x1C him); 07-20 at x 430 firing RIGHT at a Poison
  Worm (0x47: a head and four segments); 07-14 at x 230 firing RIGHT at a Fish Head pillar (0x41: seven heads). Each
  time the frozen records (EWRAM 0x0203D300) and, over the next 60 frames, every entity of that id or a child of one.
  Judged: Triton and his trident frozen; the worm's five frozen and none of them moved; at least five of the pillar's
  heads frozen.
Mutation: SAMUS_FREEZEPARTS_MUTATE=alone (SM_MUT_FREEZE_ALONE): only the struck entity freezes; fails all three.

Mutation: SAMUS_HURTBOX_MUTATE=stand (SM_MUT_HURTBOX_STAND): the entry as Soma left it (his standing box) in every
  pose of hers; the ball's judgment fails.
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
WPN = 0x0203DD00
GOLEM = 0x45


def golem(t):
    for e in range(0x1B, 0x49):
        a = P0 + e * SLOT
        if t.read(a, 32) and t.read(a + 0x36, 8) == GOLEM and t.read(a + 0x34, 16) not in (0, ) \
                and t.read(a + 0x34, 16) < 0x8000:
            return a
    return None


def samus_parts(check="samus-parts-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_PARTS_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "hp":
        opts["defines"] = {"SM_MUT_HP_ONLY": 1}
    img, _ = C.build_variant("parts-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=60)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "ride")
        W.step_off_and_board(p, 0, P, "board")
        W.elevator_to_castle(p, P, "elevator")
        p.run(100)
        aria_room_request(t, 3, 19, 40, 150)
        p.run(60)
        res["room"] = list(W.a_room(t))
        t.keys("RIGHT")
        p.run(20)
        t.keys("none")
        p.run(5)
        g = golem(t)
        res["hp_before"] = t.read(g + 0x34, 16) if g else None
        parts0, shots0 = t.read(WPN + 0x94, 32), t.read(WPN + 0x1C, 32)
        for f in range(150):
            t.keys("B" if f % 8 < 2 else "none")
            p.run(1)
            if f == 75:
                t.shot(os.path.join(out, "golem.png"))
        t.keys("none")
        res["hp_after"] = AP.AC.sx(t.read(g + 0x34, 16)) if g else None   # signed: since her damage of 2026-11-16
                                                                         # he can die in the 150 frames (-1350)
        res["part_hits"] = t.read(WPN + 0x94, 32) - parts0
        res["shot_hits"] = t.read(WPN + 0x1C, 32) - shots0
    finally:
        t.close()
    want(res.get("room") == [3, 19] and res.get("hp_before"), "not in Big Golem's room with him there: %r", res)
    want(res.get("part_hits", 0) >= 1, "her shots hit none of Big Golem's parts: %r", res)
    want(res.get("hp_before") and res.get("hp_after") is not None and res["hp_before"] - res["hp_after"] >= 200,
         "Big Golem lost less than 200 HP to 150 frames of her fire: %r", res)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def walk(img, out, tag, hero):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, [])
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, hero, [], tag)
        if hero == 0:
            W.ride_in(p, [], tag)
            W.step_off_and_board(p, 0, [], tag)
            W.elevator_to_castle(p, [], tag)
        p.run(100)
        aria_room_request(t, 2, 18, 100, 120)
        p.run(40)
        res["start"] = list(W.a_room(t))
        t.keys("RIGHT")
        xs = []
        for f in range(150):
            p.run(1)
            if list(W.a_room(t)) != [2, 18]:
                break
            xs.append(W.a_x(t))
            if f == 100:
                t.shot(os.path.join(out, tag + ".png"))
        t.keys("none")
        res["room"] = list(W.a_room(t))
        res["max_x"] = max(xs) if xs else None
    finally:
        t.close()
    return res


def samus_puzzle(check="samus-puzzle-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_PUZZLE_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "shut":
        opts["defines"] = {"SM_MUT_PUZZLE_SHUT": 1}
    img, _ = C.build_variant("puzzle-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = res["N"] = walk(img, out, "N", 1)
    s = res["S"] = walk(img, out, "S", 0)
    want(n.get("start") == [2, 18] and n.get("room") == [2, 18] and (n.get("max_x") or 999) <= 210,
         "N: Soma was not stopped by the shut head: %r", n)
    want(s.get("start") == [2, 18] and (s.get("room") == [2, 11] or (s.get("max_x") or 0) > 260),
         "S: she did not pass the head: %r", s)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def samus_crate(check="samus-crate-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_CRATE_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "air":
        opts["defines"] = {"SM_MUT_CRATE_AIR": 1}
    img, _ = C.build_variant("crate-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=60)
    p = AP.Play(t, P)
    crate = P0 + 0x49 * SLOT

    def crate_x():
        v = t.read(crate + 0x40, 32)
        return ((v - (1 << 32) if v & 0x80000000 else v) >> 16) + t.read(0x0200A09A, 16)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "ride")
        W.step_off_and_board(p, 0, P, "board")
        W.elevator_to_castle(p, P, "elevator")
        p.run(100)
        aria_room_request(t, 2, 10, 190, 150)
        p.run(40)
        res["room"] = list(W.a_room(t))
        res["crate_before"] = crate_x()
        past = 0
        t.keys("RIGHT")
        for f in range(120):
            p.run(1)
            if W.a_x(t) >= crate_x() - 8:
                past += 1
            if f == 100:
                t.shot(os.path.join(out, "crate.png"))
        t.keys("none")
        res["crate_after"] = crate_x()
        res["her_x"] = W.a_x(t)
        res["frames_past_its_edge"] = past
    finally:
        t.close()
    if res.get("room") != [2, 10]:
        P.append("not in 02-10: %r" % res)
    if not (res["crate_after"] - res["crate_before"] >= 20 and past == 0):
        P.append("she did not push the crate (moved %d px, %d frames past its left edge): %r"
                 % (res["crate_after"] - res["crate_before"], past, res))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def samus_elevator(check="samus-elevator-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_ELEVATOR_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "air":
        opts["defines"] = {"SM_MUT_ELEVATOR_AIR": 1}
    elif mut == "narrow":
        opts["defines"] = {"SM_MUT_ELEV_NARROW": 1}
    img, _ = C.build_variant("elevator-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=60)
    p = AP.Play(t, P)

    def y():
        v = t.read(P0 + 0x46, 16)
        return (v - 0x10000 if v & 0x8000 else v) + t.read(0x0200A09E, 16)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "ride")
        W.step_off_and_board(p, 0, P, "board")
        W.elevator_to_castle(p, P, "elevator")
        p.run(100)
        aria_room_request(t, 8, 5, 120, 100)
        p.run(40)
        res["room"] = list(W.a_room(t))
        res["top"] = y()
        t.keys("DOWN")
        p.run(170)
        t.keys("none")
        p.run(20)
        res["down"] = y()
        t.shot(os.path.join(out, "down.png"))
        t.keys("UP")
        p.run(200)
        t.keys("none")
        p.run(10)
        res["up"] = y()
        # The lead (2026-11-16): "there are still gaps on the left and right sides that Samus can fall through".
        # The shaft is open from x 64 to 175; she must stand anywhere on it.
        res["edges"] = []
        for x in (82, 158):
            aria_room_request(t, 8, 5, x, 100)
            p.run(60)
            res["edges"].append(y())
    finally:
        t.close()
    if not (res.get("room") == [8, 5] and abs(res["top"] - 159) <= 2 and abs(res["down"] - 415) <= 2
            and abs(res["up"] - 159) <= 2 and all(abs(e - 159) <= 2 for e in res["edges"])):
        P.append("she did not ride the elevator down a floor and back (feet at 159, 415, 159 wanted): %r" % res)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def boxes(img, out, tag, hero):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, [])
    res = {}

    def rect():
        x0, y0 = t.read(0x03001A50, 16), t.read(0x03001A52, 16)
        x1, y1 = t.read(0x03001A54, 16), t.read(0x03001A56, 16)
        return {"w": x1 - x0, "h": y1 - y0, "pose": t.read(0x02035800 + 0x1245, 8) if hero == 0 else None}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, hero, [], tag)
        if hero == 0:
            W.ride_in(p, [], tag)
            W.step_off_and_board(p, 0, [], tag)
            W.elevator_to_castle(p, [], tag)
        p.run(100)
        aria_room_request(t, 0, 3, 300, 150)
        p.run(40)
        res["stand"] = rect()
        for name in ("crouch", "ball") if hero == 0 else ("crouch",):
            t.keys("DOWN")
            p.run(8)
            t.keys("none" if hero == 0 else "DOWN")
            p.run(8)
            res[name] = rect()
        t.keys("none")
    finally:
        t.close()
    return res


def samus_hurtbox(check="samus-hurtbox-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_HURTBOX_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "stand":
        opts["defines"] = {"SM_MUT_HURTBOX_STAND": 1}
    img, _ = C.build_variant("hurtbox-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []
    n = res["N"] = boxes(img, out, "N", 1)
    s = res["S"] = boxes(img, out, "S", 0)

    def fits(a, b):
        return a and b and a["w"] <= b["w"] and a["h"] <= b["h"] and a["w"] > 0 and a["h"] > 0
    if not (n.get("stand", {}).get("h", 0) > n.get("crouch", {}).get("h", 99)):
        P.append("N: Soma's crouching box is not lower than his standing one: %r" % n)
    for pose, his in (("stand", "stand"), ("crouch", "crouch"), ("ball", "crouch")):
        if not fits(s.get(pose), n.get(his)):
            P.append("S: her %s box %r is larger than Soma's %s box %r" % (pose, s.get(pose), his, n.get(his)))
    if (s.get("ball") or {}).get("pose") not in (0x0D, 0x0E, 0x10):
        P.append("S: not in the ball for the ball's box: %r" % s.get("ball"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def samus_balls(check="samus-balls-mars-demo", base="mars-demo", behind=False):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_BALLS_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "none":
        opts["defines"] = {"SM_MUT_NO_BALLS": 1}
    elif mut == "window80":
        opts["defines"] = {"SM_MUT_BALL_WINDOW_80": 1}
    img, _ = C.build_variant("balls-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=60)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "ride")
        W.step_off_and_board(p, 0, P, "board")
        W.elevator_to_castle(p, P, "elevator")
        p.run(100)
        aria_room_request(t, 9, 18, 156 if behind else 30, 150)
        p.run(40)
        res["room"] = list(W.a_room(t))
        ents = {}
        for e in range(0x1B, 0x49):
            if t.read(P0 + e * SLOT, 32) and t.read(P0 + e * SLOT + 0x36, 8) in (0x09, 0x13):
                ents[t.read(P0 + e * SLOT + 0x36, 8)] = e
        res["slots"] = ents
        par, wall = ents.get(0x13), ents.get(0x09)
        wall_fn = t.read(P0 + wall * SLOT, 32) if wall else None
        t.keys("LEFT" if behind else "RIGHT")
        p.run(3)
        res["x"] = W.a_x(t)
        res["beams"] = "0x%02X" % t.read(0x02035800 + 0x1310 + 0x0A, 8)   # the Wave Beam goes through the wall
        speeds = []
        for f in range(600 if behind else 300):
            if wall and res.get("broken_at") is None and t.read(P0 + wall * SLOT, 32) != wall_fn:
                res["broken_at"] = f                   # (from behind the swing builds on every other hit: longer)
            if behind and f >= 300 and res.get("broken_at") is not None:
                break
            t.keys("B" if f % 12 < 2 else "none")
            p.run(1)
            if par:
                speeds.append(t.read(P0 + par * SLOT + 0x50, 32))
                if f % 10 == 0:
                    res.setdefault("swing", []).append(["0x%04X" % (t.read(P0 + par * SLOT + 0x48, 32) & 0xFFFF),
                                                        T.s32(speeds[-1]) if hasattr(T, "s32") else speeds[-1]])
            if f == 150:
                t.shot(os.path.join(out, "ball.png"))
        t.keys("none")
        res["speed_moved"] = len(set(speeds)) > 1
        res["wall_broken"] = bool(wall) and t.read(P0 + wall * SLOT, 32) != wall_fn
    finally:
        t.close()
    if not (res.get("room") == [9, 18] and res.get("speed_moved") and res.get("wall_broken")):
        P.append("her fire did not swing the ball into the wall: %r" % res)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def chest_session(img, out, tag, room, at, face):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, [])
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, [], tag)
        W.ride_in(p, [], tag)
        W.step_off_and_board(p, 0, [], tag)
        W.elevator_to_castle(p, [], tag)
        p.run(100)
        aria_room_request(t, room[0], room[1], at[0], at[1])
        p.run(40)
        res["room"] = list(W.a_room(t))
        chest = None
        for e in range(0x1B, 0x49):
            if t.read(P0 + e * SLOT, 32) and t.read(P0 + e * SLOT + 0x36, 8) == 0x18:
                chest = e
        res["chest"] = chest
        t.keys(face)
        p.run(3)
        for f in range(120):
            t.keys("B" if f % 12 < 2 else "none")
            p.run(1)
            if f == 60:
                t.shot(os.path.join(out, tag + ".png"))
        t.keys("none")
        p.run(30)
        res["chest_state"] = t.read(P0 + chest * SLOT + 0x0A, 8) if chest else None
        res["opened"] = t.read(0x0203DC22, 16)
        res["rippers"] = sum(1 for e in range(0x1B, 0xD0) if t.read(P0 + e * SLOT, 32)
                             and t.read(P0 + e * SLOT + 0x36, 8) == 0x4A and t.read(P0 + e * SLOT + 0x34, 16))
    finally:
        t.close()
    return res


def samus_chests(check="samus-chests-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_CHESTS_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "shut":
        opts["defines"] = {"SM_MUT_CHEST_SHUT": 1}
    img, _ = C.build_variant("chests-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []
    a = res["treasure"] = chest_session(img, out, "treasure", (10, 10), (1080, 120), "RIGHT")
    b = res["rippers"] = chest_session(img, out, "rippers", (10, 11), (140, 380), "LEFT")
    if not (a.get("opened", 0) >= 1):
        P.append("10-10: the treasure chest did not open to her fire: %r" % a)
    if not (b.get("opened", 0) >= 1 and b.get("rippers", 0) >= 1):
        P.append("10-11: the Ripper chest did not open to her fire and let its Rippers out: %r" % b)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def legion_walk(img, out, tag, hero):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=90)
    p = AP.Play(t, [])
    res = {"dip": [], "boss": False}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, hero, [], tag)
        if hero == 0:
            W.ride_in(p, [], tag)
            W.step_off_and_board(p, 0, [], tag)
            W.elevator_to_castle(p, [], tag)
        p.run(100)
        aria_room_request(t, 7, 36, 20, 120)
        p.run(40)
        t.keys("RIGHT")
        for f in range(1900):
            p.run(1)
            room = list(W.a_room(t))
            if room == [7, 36] and 100 <= W.a_x(t) <= 140:
                v = t.read(P0 + 0x46, 16)
                res["dip"].append((v - 0x10000 if v & 0x8000 else v) + t.read(0x0200A09E, 16))
            if room == [7, 37] and t.read(0x0200042C, 8) & 2 and not res["boss"]:
                res["boss"] = f
                t.keys("none")
            if res["boss"] and not res.get("held") and t.read(0x0200001B, 8) == 8:
                res["held"] = f                         # the intro holds the hero (Aria's hold byte 8; the door's
                                                        # own hold, 4, comes and goes before it)
            if res.get("held") and not t.read(0x0200001B, 8):
                res["freed"] = f                        # and lets go once Legion has risen: the fight
                t.shot(os.path.join(out, tag + "-legion.png"))
                break
        t.keys("none")
        res["room"] = list(W.a_room(t))
        res["dip"] = sorted(set(res["dip"]))
    finally:
        t.close()
    return res


def samus_legion(check="samus-legion-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_LEGION_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "shallow":
        opts["defines"] = {"SM_MUT_SNAP_SHALLOW": 1}
    elif mut == "camera":
        opts["defines"] = {"SM_MUT_CAMERA_DIRECT": 1}
    img, _ = C.build_variant("legion-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []
    n = res["N"] = legion_walk(img, out, "N", 1)
    s = res["S"] = legion_walk(img, out, "S", 0)
    if not (n["dip"] and s["dip"] and max(s["dip"]) <= max(n["dip"]) + 1 and min(s["dip"]) >= min(n["dip"]) - 1):
        P.append("07-36: her feet in the dip at %r where Soma's are at %r" % (s["dip"], n["dip"]))
    if not (n.get("freed") and s.get("freed")):
        P.append("07-37: Legion's intro did not end in his fight (Soma %r, her %r)" % (n, s))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def samus_ride(check="samus-ride-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_RIDE_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "sag":
        opts["defines"] = {"SM_MUT_PLAT_NO_SAG": 1}
    img, _ = C.build_variant("ride-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=60)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "ride")
        W.step_off_and_board(p, 0, P, "board")
        W.elevator_to_castle(p, P, "elevator")
        p.run(100)
        aria_room_request(t, 8, 11, 64, 100)
        p.run(40)
        res["room"] = list(W.a_room(t))
        plat = None
        for e in range(0x1B, 0x49):
            if t.read(P0 + e * SLOT, 32) and t.read(P0 + e * SLOT + 0x36, 8) == 0x22:
                plat = e
        res["x0"] = W.a_x(t)
        states = set()
        for f in range(160):
            p.run(1)
            if plat:
                states.add(t.read(P0 + plat * SLOT + 0x0B, 8))
        res["x1"] = W.a_x(t)
        res["states"] = sorted(states)
        t.shot(os.path.join(out, "ride.png"))
    finally:
        t.close()
    if not (res.get("room") == [8, 11] and any(s_ for s_ in res["states"] if s_) and res["x1"] - res["x0"] >= 50):
        P.append("the platform did not start and carry her: %r" % res)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def samus_warp(check="samus-warp-mars-demo", base="mars-demo"):
    from . import samus_life as SL
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_WARP_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "keep":
        opts["defines"] = {"SM_MUT_KEEP_STATE": 1}
    img, _ = C.build_variant("warp-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=90)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "ride")
        W.step_off_and_board(p, 0, P, "board")
        W.elevator_to_castle(p, P, "elevator")
        p.run(100)
        aria_room_request(t, 1, 12, 120, 120)
        p.run(120)
        aria_room_request(t, 0, 1, 120, 120)
        p.run(120)
        t.keys("UP")
        p.run(4)
        t.keys("none")
        p.run(60)
        res["map_state"] = t.read(0x02000064, 8)
        for k in ("LEFT", "none"):
            t.keys(k)
            p.run(6)
        p.run(20)
        t.keys("A")
        p.run(4)
        t.keys("none")
        for _ in range(400):
            p.run(1)
            if list(W.a_room(t)) == [1, 12] and t.read(0x02000064, 8) == 1:
                break
        res["warped_to"] = list(W.a_room(t))
        p.run(120)
        res["state_byte"] = t.read(P0 + 0x0A, 8)
        chip0 = bytes(t.sram())
        res["save"] = SL.statue_save(t, SL.her_x)
        t.run(30)
        res["chip_written"] = bytes(t.sram()) != chip0
        t.shot(os.path.join(out, "saved.png"))
    finally:
        t.close()
    if res.get("map_state") != 7 or res.get("warped_to") != [1, 12]:
        P.append("the warp did not take her from 00-01 to 01-12: %r" % res)
    if res.get("state_byte") != 0:
        P.append("slot 0's state byte is 0x%02X 120 frames after the warp (0 wanted)" % (res.get("state_byte") or 0))
    if not res.get("chip_written"):
        P.append("the statue save after the warp wrote nothing: %r" % res.get("save"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def samus_ceiling(check="samus-ceiling-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_CEILING_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "none":
        opts["defines"] = {"SM_MUT_NO_CEILING_SPIKES": 1}
    elif mut == "head":
        opts["defines"] = {"SM_MUT_CEILING_HEAD_ONLY": 1}
    img, _ = C.build_variant("ceiling-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=60)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "ride")
        W.step_off_and_board(p, 0, P, "board")
        W.elevator_to_castle(p, P, "elevator")
        p.run(100)
        for name, x in (("plain", 200), ("spikes", 396)):
            c0, h0 = t.read(0x0203DC2C, 16), t.read(0x0203F628, 32)
            aria_room_request(t, 8, 11, x, 60)          # (the request's y lands 48 px lower: feet at 108)
            p.run(30)
            res[name] = {"room": list(W.a_room(t)), "ceiling": t.read(0x0203DC2C, 16) - c0,
                         "hits": t.read(0x0203F628, 32) - h0}
            t.shot(os.path.join(out, name + ".png"))
            p.run(60)
        # batch 14 (the lead, 2026-11-26: the lower Clock Tower's ceiling spikes): 06-21's two rows of spike cells
        # (y 64-79) under its solid ceiling (y 63 and up). She is put under them at x 100 and driven up into the
        # ceiling (Fusion's y speed, gSamusData +0x1C, set upward each frame for 20 frames): her head stops at the
        # solid row, inside the spikes.
        sd = 0x02035800 + 0x1244
        aria_room_request(t, 6, 21, 100, 60)
        p.run(60)
        t.write(0x02035800 + 0x1310 + 2, 16, 900)
        t.write(0x02035800 + 0x1310, 16, 900)
        c0, h0, e0 = t.read(0x0203DC2C, 16), t.read(0x0203F628, 32), t.read(0x02035800 + 0x1310, 16)
        heads, pressed_frames, pressed_hits = [], 0, 0
        for k in range(40):
            if k == 20:
                pressed_frames = t.read(0x0203DC2C, 16) - c0
                pressed_hits = t.read(0x0203F628, 32) - h0
            if k < 20:
                t.write(sd + 0x16, 16, (100 + 64) * 4)
                if k == 0:                             # her head on the solid row from the start: no way up
                    top = t.read(sd + 0x26, 16)        # through the spikes for the cell above it to catch
                    t.write(sd + 0x18, 16, 63 * 4 - (top - 0x10000 if top & 0x8000 else top))
                t.write(sd + 0x1C, 16, 0x60)
            p.run(1)
            top = t.read(sd + 0x26, 16)
            heads.append((t.read(sd + 0x18, 16) + (top - 0x10000 if top & 0x8000 else top)) >> 2)
        res["pressed"] = {"room": list(W.a_room(t)), "ceiling": t.read(0x0203DC2C, 16) - c0,
                          "ceiling_while_pressed": pressed_frames, "hits_while_pressed": pressed_hits,
                          "hits": t.read(0x0203F628, 32) - h0, "head_min": min(heads),
                          "energy": [e0, t.read(0x02035800 + 0x1310, 16)]}
        t.shot(os.path.join(out, "pressed.png"))
    finally:
        t.close()
    if res["plain"]["ceiling"] or res["plain"]["hits"]:
        P.append("under a plain ceiling she was hurt: %r" % res["plain"])
    if not (res["spikes"]["room"] == [8, 11] and res["spikes"]["ceiling"] and res["spikes"]["hits"]):
        P.append("under the ceiling's spikes she was not hurt: %r" % res["spikes"])
    pr = res.get("pressed") or {}
    if not (pr.get("room") == [6, 21] and pr.get("head_min", 99) <= 66 and pr.get("ceiling_while_pressed", 0) >= 1
            and pr.get("hits_while_pressed") and pr["energy"][1] < pr["energy"][0]):
        P.append("pressed against 06-21's ceiling, inside its spikes, she was not hurt: %r" % pr)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def freeze_target(t, p, room, x, ids):
    """Fire her beam RIGHT four times from room x; the target's entities (an id in ids, or a child of one) with
    whether each is frozen at the start of 60 frames and whether it moved during them."""
    aria_room_request(t, room[0], room[1], x, 380 if room == (7, 14) else 120)
    p.run(40)
    t.keys("RIGHT")
    p.run(3)
    for _ in range(4):
        t.keys("B")
        p.run(2)
        t.keys("none")
        p.run(14)

    def snap():
        sel = {P0 + e * SLOT for e in range(0x1B, 0xD0) if t.read(P0 + e * SLOT, 32)
               and t.read(P0 + e * SLOT + 0x36, 8) in ids}
        o = {}
        for e in range(0x1B, 0xD0):
            a = P0 + e * SLOT
            if t.read(a, 32) and (a in sel or t.read(a + 0x1C, 32) in sel):
                o[e] = (AP.AC.sx(t.read(a + 0x42, 16)) + t.read(0x0200A09A, 16),
                        AP.AC.sx(t.read(a + 0x46, 16)) + t.read(0x0200A09E, 16), t.read(a + 0x36, 8))
        return o
    rec = bytes(t.mem(0x0203D300, 40 * 6))
    frozen = {rec[i * 6 + 4] for i in range(40) if rec[i * 6 + 5]}
    a = snap()
    p.run(60)
    b = snap()
    return {"room": list(W.a_room(t)), "parts": len(a), "frozen": sum(1 for e in a if e in frozen),
            "moved": sum(1 for e in a if b.get(e) != a[e]), "ids": sorted({v[2] for v in a.values()})}


def samus_freeze_parts(check="samus-freeze-parts-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_FREEZEPARTS_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "alone":
        opts["defines"] = {"SM_MUT_FREEZE_ALONE": 1}
    img, _ = C.build_variant("freezeparts-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""),
                             units="all", front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=90)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "ride")
        W.step_off_and_board(p, 0, P, "board")
        W.elevator_to_castle(p, P, "elevator")
        p.run(100)
        res["triton"] = freeze_target(t, p, (7, 14), 110, (0x43,))
        t.shot(os.path.join(out, "triton.png"))
        res["worm"] = freeze_target(t, p, (7, 20), 430, (0x47,))
        t.shot(os.path.join(out, "worm.png"))
        res["fish_head"] = freeze_target(t, p, (7, 14), 230, (0x41,))
        t.shot(os.path.join(out, "fish-head.png"))
    finally:
        t.close()
    tr, wo, fh = res["triton"], res["worm"], res["fish_head"]
    if not (tr["parts"] >= 2 and tr["frozen"] == tr["parts"] and 0 in tr["ids"]):
        P.append("Triton and his trident were not frozen together: %r" % tr)
    if not (wo["parts"] >= 5 and wo["frozen"] == wo["parts"] and wo["moved"] == 0):
        P.append("the Poison Worm was not frozen whole and still: %r" % wo)
    if not (fh["frozen"] >= 5):
        P.append("the Fish Head pillar was not frozen: %r" % fh)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-freeze-parts-mars-demo": samus_freeze_parts, "samus-ceiling-mars-demo": samus_ceiling, "samus-warp-mars-demo": samus_warp, "samus-ride-mars-demo": samus_ride, "samus-legion-mars-demo": samus_legion, "samus-chests-mars-demo": samus_chests, "samus-balls-mars-demo": samus_balls,
          "samus-balls-behind-mars-demo": lambda: samus_balls("samus-balls-behind-mars-demo", behind=True), "samus-parts-mars-demo": samus_parts, "samus-puzzle-mars-demo": samus_puzzle,
          "samus-crate-mars-demo": samus_crate, "samus-elevator-mars-demo": samus_elevator,
          "samus-hurtbox-mars-demo": samus_hurtbox}
