"""The waterfall before the Forbidden Area throws Samus back unless she has the Gravity Suit and is speed-boosting or
shinesparking (the lead's sixth play report, 2026-11-16: "The waterfall leading to Forbidden should be inaccessible
without gravity suit"; and 2026-11-18: "change the waterfall so the requirement is two-pronged: Must have gravity suit,
and must be speed-boosting or shinesparking to get through"; and the same day: "the waterfall needs to be a one-way
passage if you don't have the requirements": from the Forbidden Area's side, the right, she walks through;
src/samus/samus.c waterfall_check; docs/design/m7-sixth-report.md 3, 25 and 34).

samus-waterfall-mars-demo   The demo image of `make demo-mars`. Tracer sessions, each under a minute, each put in
  07-33 by Aria's room request. The room (512 px wide): the pool, x 64-383, its floor at y 1216 and its surface at
  1184; the falling water, x 352-383, above it; the way on is the surface level's ground (feet at y 1183) on each side,
  left of x 64 and right of x 384, where the exits are. The push zone of Aria's zone object: kind 2, x 344-392,
  y 1088-1232 (read from the ROM: cvaos Object0CUpdate's lists).
  N  New as SOMA (the yardstick), at x 300 on the pool's floor, RIGHT for 70 frames: Aria's own push throws him back
     (his slot's state 14) and he never gets past x 352.
  S  New as SAMUS, her suits taken off, the same walk: thrown back (the unit's count of throws at EWRAM 0x0203F698
     rises), never past x 352, and at least 10 px back from the furthest she got.
  G  the same with the Gravity Suit alone: thrown back as S.
  B  her whole kit (suitMisc 0x7F), on the left side's ground (x 40), RIGHT: once Fusion has her running, her Speed
     Booster run is put in place (Fusion's run counter, gSamusData +0x0F, 160, past the 140 of its boost cap; her x
     velocity 0xA0, the boost's cap: the room is too short for the 140 frames of run-up), and Fusion's own running
     keeps it (its speedboosting counter, +6, counts; over the pool she runs on its surface, samus-undine). Judged: no
     throw, she gets 16 px past the zone (x 408 or more, or into the next room), and the counter ran on at least 20
     frames. (Until the one-way rule B ran from the right side, LEFT; that side now passes with no requirement.)
  K  her whole kit, on the left side's ground (x 40): a shinespark stored (gSamusAnimationInfo.shinesparkTimer, 180),
     A, then RIGHT held: Fusion's own sideways shinespark at the surface level. Judged: no throw, the spark pose (0x24)
     seen, and she gets 16 px past the zone (x 408 or more, or into the next room).
  F  her suits taken off, on the right side's ground (x 460), LEFT for 110 frames: the way back from the Forbidden
     Area. Judged: no throw, and she gets 16 px past the zone (x below 328).
Mutations: SAMUS_WATERFALL_MUTATE=none (SM_MUT_NO_WATERFALL): S and G walk through; =gravity
(SM_MUT_WATERFALL_GRAVITY_ONLY): the suit alone lets her through, as before 2026-11-18; G fails; =bothways
(SM_MUT_WATERFALL_BOTH_WAYS): thrown back from either side, as before the one-way rule; F fails.

samus-undine-mars-demo   Her Speed Booster run on the water (the lead, 2026-11-18: "make it so Samus has the undine
  effect while she's running in a speed boost, so she can run along the surface of the water, but only while in a
  speed boost"; samus.c undine_cell; m7-sixth-report.md 26). In 07-33, whose left ground is level with the pool's
  surface. Three sessions from x 40 on that ground, RIGHT:
  N  New as SOMA with Undine (his yellow soul, 0x0201326B, 1), 110 frames: the yardstick, his feet over the pool's
     water (x 72-376) at one height (measured: 1183, the ground's).
  U  New as SAMUS, her whole kit (the Gravity Suit too), her run put in place as in B above, RIGHT for 30 frames and
     then let go. Judged: while the counter runs over the pool her feet are within 1 px of Soma's on at least 10
     frames, and the unit's band count (EWRAM 0x0203D3F2) rose by 10 or more; after she lets go the counter stops and
     she goes 20 px or more under the surface (with the suit, to the pool's floor).
  R  the same without the Gravity Suit (suitMisc 0x5F), RIGHT held: on the surface as U, and Fusion never slowed her
     there (the unit's count of slowed updates, 0x0203F694, does not move while the counter runs over the pool), and
     the falling water throws her back (the waterfall asks the suit as well).
Mutation: SAMUS_UNDINE_MUTATE=none (SM_MUT_NO_UNDINE): she runs into the water: U and R fail.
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

SB_EQ = 0x02035800 + (0x03001310 - 0x03000000)   # her swap buffer's gEquipment
WFALL = 0x0203F698                                # samus.c: +0 throws, +4 frames inside a push zone
ZONE_X, ZONE_END = 344, 392
CAM_Y = 0x0200A09E
YELLOW_SOUL = 0x0201326B                          # Soma's yellow soul, its number plus one: 1 Undine (m5-samus-water 1)
UW_SLOWED = 0x0203F694                            # samus.c: updates Fusion's physics ran slowed (water)
UNDINE_FRAMES = 0x0203D3F2                        # samus.c: updates she stood on the water's surface (the band)
POOL = (72, 376)                                  # her x over the pool's water, clear of its walls (x 64-383)
SURFACE = 1183                                    # feet on the surface level (the ground beside it, the water's top)
LEFT_AT, RIGHT_AT = (40, 1130), (460, 1130)   # the surface level's ground: left of the pool, right of it


SB_SD = 0x02035800 + (0x03001244 - 0x03000000)   # her swap buffer's gSamusData
SPARK = 0x02035800 + (0x030012DC - 0x03000000)   # gSamusAnimationInfo.shinesparkTimer in her swap buffer


def session(img, out, tag, hero, suit=None, mode="walk", at=(300, 1180), way="RIGHT", n=None, release=None, soul=None):
    """mode walk: RIGHT for 70 frames. boost: RIGHT, and after 4 frames of running her Speed Booster run is put in
    place (Fusion's run counter, gSamusData +0x0F, 160: past the 140 at which its boost cap applies; her x velocity,
    +0x1A, the boost's cap 0xA0), then RIGHT held: Fusion's own running keeps the boost (its speedboosting counter,
    +6, counts). spark: a shinespark stored (Fusion's 180) while she stands facing right, A, then RIGHT held: Fusion's
    sideways shinespark."""
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, [])
    res = {"xs": [], "states": [], "poses": [], "boost": [], "ys": [], "slowed": []}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, hero, [], tag + ": New")
        if hero == 0:
            W.ride_in(p, [], tag)
            W.step_off_and_board(p, 0, [], tag)
            W.elevator_to_castle(p, [], tag)
        p.run(100)
        aria_room_request(t, 7, 33, at[0], at[1])
        p.run(40)
        if suit is not None:
            t.write(SB_EQ + 0x0C, 8, suit)
        if soul is not None:
            t.write(YELLOW_SOUL, 8, soul)
        p.run(4)
        res["room"] = list(W.a_room(t))
        res["x0"] = W.a_x(t)
        n0 = 70
        if mode == "boost":
            t.keys(way)
            p.run(4)
            for _ in range(20):                        # (a turn first, when she faces the other way)
                if t.read(SB_SD + 1, 8) == 3:          # mf SPOSE_RUNNING
                    break
                p.run(1)
            p.run(2)
            t.write(SB_SD + 0x0F, 8, 160)
            t.write(SB_SD + 0x1A, 16, 0xA0 if way == "RIGHT" else 0x10000 - 0xA0)
            n0 = 60
        elif mode == "spark":
            t.keys("RIGHT")
            p.run(2)
            t.keys("none")
            p.run(12)
            t.write(SPARK, 8, 180)
            t.keys("A")
            p.run(1)
            n0 = 110
        res["slowed0"], res["undine0"] = t.read(UW_SLOWED, 32), t.read(UNDINE_FRAMES, 16)
        t.keys(way)
        for f in range(n or n0):
            if f == release:
                t.keys("none")
                res["slowed_release"] = t.read(UW_SLOWED, 32)
            p.run(1)
            res["ys"].append(AP.AC.sx(t.read(W.A_P0 + 0x46, 16)) + t.read(CAM_Y, 16))
            res["slowed"].append(t.read(UW_SLOWED, 32))
            res["xs"].append(W.a_x(t))
            res["states"].append(t.read(W.A_P0 + 0x0A, 8))
            if hero == 0:
                res["poses"].append(t.read(SB_SD + 1, 8))
                res["boost"].append(t.read(SB_SD + 6, 8))
            if f == 30:
                t.shot(os.path.join(out, "%s.png" % tag))
        t.keys("none")
        res["room_end"] = list(W.a_room(t))
        res["throws"] = t.read(WFALL, 16)
        res["inside"] = t.read(WFALL + 4, 16)
        res["slowed1"], res["undine1"] = t.read(UW_SLOWED, 32), t.read(UNDINE_FRAMES, 16)
    finally:
        t.close()
    xs = res.pop("xs")
    res["max_x"] = max(xs)
    res["min_x"] = min(xs)
    res["last_x"] = xs[-1]
    res["state14"] = 14 in res.pop("states")
    res["path"] = xs[::5]
    ys = res.pop("ys")
    res["track"] = list(zip(xs, ys, res["boost"] or [0] * len(xs)))
    sl = res.pop("slowed")
    # updates Fusion ran slowed while her run lasted over the pool (each frame's step of the counter)
    res["slowed_boosting"] = sum(sl[i] - sl[i - 1] for i in range(1, len(sl))
                                 if res["track"][i][2] and POOL[0] <= xs[i] <= POOL[1])
    res["boosting"] = sum(1 for b in res.pop("boost") if b)
    res["poses"] = sorted(set(res["poses"]))
    return res


def samus_waterfall(check="samus-waterfall-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_WATERFALL_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut:
        opts["defines"] = {{"none": "SM_MUT_NO_WATERFALL", "gravity": "SM_MUT_WATERFALL_GRAVITY_ONLY",
                            "bothways": "SM_MUT_WATERFALL_BOTH_WAYS"}[mut]: 1}
    img, _ = C.build_variant("waterfall-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = res["N"] = session(img, out, "N", 1)
    s = res["S"] = session(img, out, "S", 0, suit=0)
    g = res["G"] = session(img, out, "G", 0, suit=0x20)
    b = res["B"] = session(img, out, "B", 0, suit=0x7F, mode="boost", at=LEFT_AT, n=90)
    k = res["K"] = session(img, out, "K", 0, suit=0x7F, mode="spark", at=LEFT_AT)
    f = res["F"] = session(img, out, "F", 0, suit=0, at=RIGHT_AT, way="LEFT", n=110)
    for key, r in (("N", n), ("S", s), ("G", g), ("B", b), ("K", k), ("F", f)):
        want(r.get("room") == [7, 33], "%s: not in 07-33: %r", key, r)
    want(n.get("state14") and n["max_x"] < ZONE_X + 8, "N: Soma was not thrown back by the falling water: %r", n)
    for key, r, what in (("S", s, "without the Gravity Suit"), ("G", g, "with the Gravity Suit, walking")):
        want(r.get("throws", 0) >= 1 and r["max_x"] < ZONE_X + 8 and r["max_x"] - r["last_x"] >= 10,
             "%s: %s she was not thrown back before the zone (x %d): %r", key, what, ZONE_X, r)
    want(b.get("throws") == 0 and (b["max_x"] >= ZONE_END + 16 or b["room"] != b["room_end"])
         and b.get("boosting", 0) >= 20,
         "B: with the Gravity Suit on a Speed Booster run she did not pass the falling water: %r", b)
    want(f.get("throws") == 0 and f["min_x"] < ZONE_X - 16,
         "F: from the Forbidden Area's side, with no suit, she did not pass the falling water: %r", f)
    want(k.get("throws") == 0 and (k["max_x"] >= ZONE_END + 16 or k["room"] != k["room_end"])
         and 0x24 in k.get("poses", []),
         "K: with the Gravity Suit in a shinespark she did not pass the falling water: %r", k)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def over_pool(r, boosting=True):
    """(x, y) of the frames she was over the pool's water (and, if boosting, with the counter running)."""
    return [(x, y) for x, y, b in r["track"] if POOL[0] <= x <= POOL[1] and (b or not boosting)]


def samus_undine(check="samus-undine-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_UNDINE_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut:
        opts["defines"] = {{"none": "SM_MUT_NO_UNDINE"}[mut]: 1}
    img, _ = C.build_variant("undine-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = res["N"] = session(img, out, "N", 1, at=LEFT_AT, n=110, soul=1)
    u = res["U"] = session(img, out, "U", 0, suit=0x7F, mode="boost", at=LEFT_AT, n=60, release=30)
    r = res["R"] = session(img, out, "R", 0, suit=0x5F, mode="boost", at=LEFT_AT, n=90)
    for key, x in (("N", n), ("U", u), ("R", r)):
        want(x.get("room") == [7, 33], "%s: not in 07-33: %r", key, x)
    ny = sorted(set(y for _, y in over_pool(n, boosting=False)))
    res["soma_ys"] = ny
    want(len(ny) == 1, "N: Soma with Undine did not walk the water at one height: %r", ny)
    surface = ny[0] if ny else SURFACE
    for key, x, what in (("U", u, "with the Gravity Suit"), ("R", r, "without it")):
        on = over_pool(x)
        x["over_pool_boosting"] = len(on)
        want(len(on) >= 10 and all(abs(y - surface) <= 1 for _, y in on),
             "%s: %s, boosting over the pool, she was not on the surface (Soma's y %d): %r", key, what, surface, on)
        want(x.get("undine1", 0) - x.get("undine0", 0) >= 10, "%s: the band counted %r updates", key,
             x.get("undine1", 0) - x.get("undine0", 0))
    # U: let go at frame 30; the run ends and she goes into the water (with the suit, to the pool's floor).
    after = [y for x, y, b in u["track"][31:] if POOL[0] <= x <= POOL[1]]
    want(after and max(after) >= surface + 20, "U: after her run ended she stayed on the water: %r", u["track"][28:])
    want(not any(b for _, _, b in u["track"][40:]), "U: the counter still ran after she let go: %r", u["track"][28:])
    # R: no suit. On the surface Fusion does not slow her and the run lasts to the falling water, which throws her
    # back (the waterfall asks the suit as well: m7-sixth-report.md 25).
    want(r.get("slowed_boosting") == 0, "R: Fusion slowed her on the surface %r times", r.get("slowed_boosting"))
    want(r.get("throws", 0) >= 1 and r["max_x"] < ZONE_X + 8,
         "R: without the suit her run on the water was not thrown back by the falling water: %r", r)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-waterfall-mars-demo": samus_waterfall, "samus-undine-mars-demo": samus_undine}
