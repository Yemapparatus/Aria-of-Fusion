"""Soma on the station while Samus's code carries his body, and at a door (docs/design/m4-soma-combat.md section 10,
the independent verification of stage 4). On exactly the images `make demo` and `make demo-mars` build (the variant
of the heroes checks: compare image_sha1), with real keys from New, through the save-chip tracer; every frame judged
by adventure_play's rules and every chip store owned.

What the verifier saw on the demo before the repairs (src/soma/soma.c carried_begin and carried_update,
src/soma/soma_gfx.c choose and sa_hero_draw), each a thing the lead would see within a minute of arriving:
  - through the whole elevator ride into Sector 1, and on the platform until a direction was pressed, Soma hung in
    his falling pose (the same on a save pad after a Continue);
  - a pad that took him in the middle of a swing or a walk kept him swinging, blade out, or walking on the spot,
    for as long as it had him;
  - UP+B on the elevator platform (the red soul's keys) fired Samus's beam as the ride began;
  - at every door he walked on the spot through the transition (Fusion keeps Samus on one frame there).

soma-carried             the vanilla demo            soma-carried-mars-demo   the MARS demo (skipped without it)
  S (Samus, the reference)  New as SAMUS: she rides into 1/41 and runs RIGHT through the hatch into 1/2. Read: her
       animation frame (gSamusData.currentAnimationFrame) on every frame of the door transition (sub-mode not 2).
       This is what the game itself does with its own hero.
  M (Soma)  New as SOMA in the castle's 00-00. Read first: Aria's own standing Soma, the pictures of his body in OBJ
       VRAM (64 tiles at Aria's tile 0x390) over 240 frames of standing still. Then the demo's route to 00-04 and out
       of its left door: the crossing and the ride down into 1/41.
    A  On every frame of the ride (pose 0x17) and of the facing pose after it (0x39), his body's picture in OBJ VRAM
       (the unit's 64 tiles) is one of Aria's standing pictures.
    B  A tap of RIGHT, then UP+B on the platform: the ride starts (pose 0x17) and on none of the next 40 frames is a
       projectile slot of Fusion's in use. The ride ends in the castle's 00-04 (the crossing judged as any other).
       LEFT out of 00-04: the ride down again, A again.
    C  RIGHT through the hatch into 1/2: his animation frame changes on no more frames of the door transition than
       Samus's did in S (hers: none).
    D  In 1/2, RIGHT over the navigation pad's middle, swinging: on the frame the pad takes him a swing is in
       progress; from then on, for as long as play goes on (60 frames at most), no blade is drawn and, from the third
       frame, his body's picture is one of Aria's standing pictures.
Mutations (AOF_SOMA_CARRIED_MUTATE, each a build define of the unit; the check must fail):
  ride-air   SOMA_MUT_RIDE_DRAW: the old drawing while he is carried, and no end of the attack state. A and D fail.
  ride-keys  SOMA_MUT_RIDE_KEYS: her update gets every key. B fails.
  door-walk  SOMA_MUT_DOOR_ANIM: his animation runs through a door transition. C fails.
Not covered: a save pad and a recharge pad (the same hand-over; looked at by the verifier, not asserted), sound.
Emulator only (mGBA 0.10.5 with its HLE BIOS).
"""
import hashlib
import os

from . import _common as C
from . import demo_world as W
from . import fusion_save as FS
from .adventure_play import MARS_DEMO_BASE, Session
from .heroes_play import new_game

import sram_trace as T  # noqa: E402

SAMUS = 0x03001244                     # gSamusData: +0x21 animationDurationCounter, +0x22 currentAnimationFrame
PROJ = 0x03000960                      # gProjectileData, 16 x 0x20
OAM, VRAM_OBJ = 0x07000000, 0x06010000
SOMA_S = 0x03006000                    # src/soma/soma.c: +0x1A attack clock, +0x26 ride
SOMA_ANIM = 0x03006070                 # src/soma/soma_gfx.c: +0 animation, +3 frame
ARIA_BODY, UNIT_BODY = 0x390, 0x000    # the first OBJ tile of his 64 x 64 cell in each world
POSE_ELEVATOR, POSE_FACING, POSE_NAV = 0x17, 0x39, 0x36
MUTATIONS = {"ride-air": "SOMA_MUT_RIDE_DRAW", "ride-keys": "SOMA_MUT_RIDE_KEYS", "door-walk": "SOMA_MUT_DOOR_ANIM"}


def _mutation():
    m = os.environ.get("AOF_SOMA_CARRIED_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_SOMA_CARRIED_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def image(base=None):
    """The demo image (the heroes checks' variant, byte for byte `make demo` or `make demo-mars`), or it with one
    mutation define."""
    m = _mutation()
    opts = dict(C.base_opts(base)) if base else {}
    opts.update(W.starts())
    if m:
        opts["defines"] = {MUTATIONS[m]: 1}
    return C.build_variant("heroes-demo" + C.base_suffix(base) + ("-carried-mut-" + m if m else ""), units="all",
                           front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)


def body(t, first):
    """The picture of his body: the 64 tiles of his cell (4 rows of 16 from `first`), hashed."""
    return hashlib.sha1(b"".join(bytes(t.mem(VRAM_OBJ + (first + 32 * r) * 32, 16 * 32)) for r in range(4))).hexdigest()


def blades(t):
    """OAM entries shown with palette row 1 from the unit's sword sheet (tiles 0x10-0x1F, 0x30-0x3F): the blade."""
    raw = t.mem(OAM, 0x400)
    n = 0
    for i in range(128):
        a0, a2 = raw[i * 8] | raw[i * 8 + 1] << 8, raw[i * 8 + 4] | raw[i * 8 + 5] << 8
        if (a0 & 0x300) != 0x200 and (a2 >> 12) == 1 and (a2 & 0x3FF) in set(range(0x10, 0x20)) | set(range(0x30, 0x40)):
            n += 1
    return n


def shots(t):
    d = t.mem(PROJ, 16 * 0x20)
    return [d[k * 0x20 + 0x0F] for k in range(16) if d[k * 0x20] & 1]


def door_walk(p, frame_of, room):
    """RIGHT (a shot or swing every 12 frames once near the hatch) until the next room is in play. Returns the
    animation frame on every frame the game was not in play (the door transition)."""
    t = p.t
    out, n = [], 0
    for n in range(500):
        k = "RIGHT+B" if (t.read(W.F_X, 16) >= 900 and (n // 3) % 4 == 0) else "RIGHT"
        p.keys(k)
        r = p.run(1)[0]
        if r["f_sub"] != 2:
            out.append(frame_of())
        elif t.read(FS.ROOM, 8) == room:
            break
    p.keys("none")
    return out, t.read(FS.ROOM, 8) == room


def ride_down(p, stand, P, what):
    """After the crossing's hand-over: every frame of the ride and 40 frames of the facing pose. Returns the facts;
    appends a problem if his body is ever not one of Aria's standing pictures."""
    t = p.t
    p.until(lambda r: r["lit"] and r["engine"] == "fusion" and r["f_mode"] == 1, 400)
    p.run(12)                              # the fade in: OBJ VRAM is the room's by now
    seen, bad, facing, n = {}, [], 0, 0
    for n in range(700):
        p.run(1)
        pose = t.read(W.F_POSE, 8)
        if pose not in (POSE_ELEVATOR, POSE_FACING):
            continue
        b = body(t, UNIT_BODY)
        seen[b] = seen.get(b, 0) + 1
        if b not in stand:
            bad.append((n, pose, t.read(SOMA_ANIM, 8), t.read(SOMA_ANIM + 3, 8)))
        if pose == POSE_FACING:
            facing += 1
            if facing >= 40:
                break
    f = {"frames": sum(seen.values()), "pictures": len(seen), "facing_frames": facing, "not_standing": len(bad),
         "first_not_standing": bad[:3], "room": t.read(FS.ROOM, 8), "pose": t.read(W.F_POSE, 8)}
    if facing < 40:
        P.append("%s: the ride did not end in the facing pose on the platform: %r" % (what, f))
    if bad:
        P.append("%s (A): on %d of %d frames of the ride and the facing pose his body is not one of Aria's standing "
                 "pictures (first: frame, pose, animation, frame number %r)" % (what, len(bad), f["frames"], bad[:3]))
    return f


def soma_carried(base=None):
    name = "soma-carried" + C.base_suffix(base)
    na = C.base_unavailable(base)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation()}
    img, info = image(base)
    with open(img, "rb") as fh:
        res["image_sha1"] = hashlib.sha1(fh.read()).hexdigest()

    # ---------------- S: Samus, the game's own hero through a door
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    r = res["S"] = {}
    try:
        new_game(p, 0, P, "S New as Samus")
        W.ride_in(p, P, "S New")
        p.press("RIGHT", 2, 10)
        fr, ok = door_walk(p, lambda: t.read(SAMUS + 0x22, 8), W.S1_NAV)
        r["door"] = {"transition_frames": len(fr), "distinct_animation_frames": len(set(fr)), "reached": ok}
        if not ok or len(fr) < 20:
            P.append("S: Samus did not walk through the hatch into 1/2 (%r)" % r["door"])
    finally:
        r["session"] = s.close()
    r["session"].pop("events", None)
    r["session"].pop("final", None)
    samus_changes = r["door"]["distinct_animation_frames"]

    # ---------------- M: Soma
    s = Session(out, "M", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    r = res["M"] = {}
    try:
        new_game(p, 1, P, "M New as Soma")
        p.aria_ctl()
        p.run(40)
        stand = {}
        for _ in range(240):
            p.run(1)
            b = body(t, ARIA_BODY)
            stand[b] = stand.get(b, 0) + 1
        r["aria_standing_pictures"] = len(stand)
        if not 2 <= len(stand) <= 8:
            P.append("M: Aria's standing Soma showed %d pictures in 240 frames (expected a few: the reference is not "
                     "a standing animation)" % len(stand))
        W.soma_start_to_statue(p, P, "M")
        W.soma_statue_to_0004(p, P, "M")
        p.keys("LEFT")
        _, row = p.until(lambda r: r["token"] is not None, 500)
        p.keys("none")
        if row is None:
            P.append("M: LEFT in 00-04 reached no hand-over")
        r["ride_1"] = ride_down(p, stand, P, "M the ride into 1/41")
        t.shot(os.path.join(out, "A-facing.png"))
        # B: UP+B on the platform
        p.press("RIGHT", 2, 10)
        r["on_platform"] = {"x": t.read(W.F_X, 16), "y": t.read(W.F_Y, 16), "pose": t.read(W.F_POSE, 8),
                            "ride": t.read(SOMA_S + 0x26, 8)}
        fired, poses = [], []
        p.keys("UP+B")
        for i in range(40):
            if i == 4:
                p.keys("none")
            p.run(1)
            poses.append(t.read(W.F_POSE, 8))
            sh = shots(t)
            if sh:
                fired.append((i, sh))
            if i == 8:
                t.shot(os.path.join(out, "B-up-b.png"))
        r["up_b"] = {"rode": POSE_ELEVATOR in poses[:10], "projectile_frames": len(fired), "first": fired[:3]}
        if not r["up_b"]["rode"]:
            P.append("M (B): UP+B on the platform did not start the ride (poses %r, he stood at %r)" % (
                sorted(set(poses)), r["on_platform"]))
        if fired:
            P.append("M (B): UP+B on the platform put a projectile of Fusion's on the screen on %d of 40 frames "
                     "(frame, types: %r): Samus's weapon fired while Soma is the hero" % (len(fired), fired[:3]))
        r["x_castle"] = W.elevator_to_castle(p, P, "M elevator -> 00-04")
        p.aria_ctl()
        p.keys("LEFT")
        _, row = p.until(lambda r: r["token"] is not None, 500)
        p.keys("none")
        if row is None:
            P.append("M: LEFT in 00-04 reached no hand-over (the second time)")
        r["ride_2"] = ride_down(p, stand, P, "M the second ride into 1/41")
        # C: the door
        p.press("RIGHT", 2, 10)
        fr, ok = door_walk(p, lambda: t.read(SOMA_ANIM + 3, 8), W.S1_NAV)
        r["door"] = {"transition_frames": len(fr), "distinct_animation_frames": len(set(fr)), "reached": ok,
                     "samus": samus_changes}
        if not ok or len(fr) < 20:
            P.append("M: Soma did not walk through the hatch into 1/2 (%r)" % r["door"])
        elif len(set(fr)) > samus_changes:
            P.append("M (C): through the door transition his animation showed %d different frames in %d frames; "
                     "Fusion's own Samus showed %d (he walks on the spot)" % (len(set(fr)), len(fr), samus_changes))
        # D: the navigation pad takes him in the middle of a swing
        p.run(20)
        W.hold(p, "RIGHT", W.f_x(p, ">=", 520), 200)
        took, swinging, rows, n = None, None, [], 0
        for n in range(500):
            p.keys("RIGHT+B" if n % 30 < 2 else "RIGHT")
            att = t.read(SOMA_S + 0x1A, 8)
            p.run(1)
            if t.read(SOMA_S + 0x26, 8):
                took, swinging = n, att
                break
        p.keys("none")
        if took is None:
            P.append("M (D): the navigation pad of 1/2 did not take him (x %d)" % t.read(W.F_X, 16))
        else:
            for i in range(60):
                row = p.run(1)[0]
                if row["f_mode"] != 1 or not t.read(SOMA_S + 0x26, 8):
                    break
                rows.append((i, blades(t), body(t, UNIT_BODY) in stand, t.read(W.F_POSE, 8)))
                if i == 20:
                    t.shot(os.path.join(out, "D-on-the-pad.png"))
            blade = [x[0] for x in rows if x[1] and x[0] >= 1]
            notst = [x[0] for x in rows if not x[2] and x[0] >= 3]
            r["pad"] = {"took_after": took, "swing_clock_when_taken": swinging, "frames": len(rows),
                        "blade_frames": len(blade), "not_standing_frames": len(notst),
                        "poses": sorted(set(x[3] for x in rows))}
            if not swinging:
                P.append("M (D): no swing was in progress when the pad took him (the check's walk needs repair)")
            if len(rows) < 30:
                P.append("M (D): the pad held him in play for only %d frames" % len(rows))
            if blade or notst:
                P.append("M (D): while the navigation pad has him the blade is drawn on %d frames and his body is "
                         "not a standing picture on %d of %d (first %r, %r)" % (len(blade), len(notst), len(rows),
                                                                                blade[:3], notst[:3]))
    finally:
        r["session"] = s.close()
    r["session"].pop("events", None)
    r["session"].pop("final", None)
    res["problems"] = P
    return not P, res


CHECKS = {"soma-carried": soma_carried, "soma-carried-mars-demo": lambda: soma_carried(MARS_DEMO_BASE)}
