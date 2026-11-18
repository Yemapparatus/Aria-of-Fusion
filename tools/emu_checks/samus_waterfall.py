"""The waterfall before the Forbidden Area throws Samus back unless she has the Gravity Suit and is speed-boosting or
shinesparking (the lead's sixth play report, 2026-11-16: "The waterfall leading to Forbidden should be inaccessible
without gravity suit"; and 2026-11-18: "change the waterfall so the requirement is two-pronged: Must have gravity suit,
and must be speed-boosting or shinesparking to get through"; src/samus/samus.c waterfall_check;
docs/design/m7-sixth-report.md 3 and 25).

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
  B  her whole kit (suitMisc 0x7F), on the right side's ground (x 460), LEFT: once Fusion has her running, her Speed
     Booster run is put in place (Fusion's run counter, gSamusData +0x0F, 160, past the 140 of its boost cap; her x
     velocity -0xA0, the boost's cap: the room is too short for the 140 frames of run-up), and Fusion's own running
     keeps it (its speedboosting counter, +6, counts). Judged: no throw, she gets 16 px past the zone (x below 328),
     and the counter ran on at least 20 frames.
  K  her whole kit, on the left side's ground (x 40): a shinespark stored (gSamusAnimationInfo.shinesparkTimer, 180),
     A, then RIGHT held: Fusion's own sideways shinespark at the surface level. Judged: no throw, the spark pose (0x24)
     seen, and she gets 16 px past the zone (x 408 or more, or into the next room).
Mutations: SAMUS_WATERFALL_MUTATE=none (SM_MUT_NO_WATERFALL): S and G walk through; =gravity
(SM_MUT_WATERFALL_GRAVITY_ONLY): the suit alone lets her through, as before 2026-11-18; G fails.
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
LEFT_AT, RIGHT_AT = (40, 1130), (460, 1130)   # the surface level's ground: left of the pool, right of it


SB_SD = 0x02035800 + (0x03001244 - 0x03000000)   # her swap buffer's gSamusData
SPARK = 0x02035800 + (0x030012DC - 0x03000000)   # gSamusAnimationInfo.shinesparkTimer in her swap buffer


def session(img, out, tag, hero, suit=None, mode="walk", at=(300, 1180), way="RIGHT"):
    """mode walk: RIGHT for 70 frames. boost: RIGHT, and after 4 frames of running her Speed Booster run is put in
    place (Fusion's run counter, gSamusData +0x0F, 160: past the 140 at which its boost cap applies; her x velocity,
    +0x1A, the boost's cap 0xA0), then RIGHT held: Fusion's own running keeps the boost (its speedboosting counter,
    +6, counts). spark: a shinespark stored (Fusion's 180) while she stands facing right, A, then RIGHT held: Fusion's
    sideways shinespark."""
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, [])
    res = {"xs": [], "states": [], "poses": [], "boost": []}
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
        p.run(4)
        res["room"] = list(W.a_room(t))
        res["x0"] = W.a_x(t)
        n = 70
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
            n = 60
        elif mode == "spark":
            t.keys("RIGHT")
            p.run(2)
            t.keys("none")
            p.run(12)
            t.write(SPARK, 8, 180)
            t.keys("A")
            p.run(1)
            n = 110
        t.keys(way)
        for f in range(n):
            p.run(1)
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
    finally:
        t.close()
    xs = res.pop("xs")
    res["max_x"] = max(xs)
    res["min_x"] = min(xs)
    res["last_x"] = xs[-1]
    res["state14"] = 14 in res.pop("states")
    res["path"] = xs[::5]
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
        opts["defines"] = {{"none": "SM_MUT_NO_WATERFALL", "gravity": "SM_MUT_WATERFALL_GRAVITY_ONLY"}[mut]: 1}
    img, _ = C.build_variant("waterfall-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = res["N"] = session(img, out, "N", 1)
    s = res["S"] = session(img, out, "S", 0, suit=0)
    g = res["G"] = session(img, out, "G", 0, suit=0x20)
    b = res["B"] = session(img, out, "B", 0, suit=0x7F, mode="boost", at=RIGHT_AT, way="LEFT")
    k = res["K"] = session(img, out, "K", 0, suit=0x7F, mode="spark", at=LEFT_AT)
    for key, r in (("N", n), ("S", s), ("G", g), ("B", b), ("K", k)):
        want(r.get("room") == [7, 33], "%s: not in 07-33: %r", key, r)
    want(n.get("state14") and n["max_x"] < ZONE_X + 8, "N: Soma was not thrown back by the falling water: %r", n)
    for key, r, what in (("S", s, "without the Gravity Suit"), ("G", g, "with the Gravity Suit, walking")):
        want(r.get("throws", 0) >= 1 and r["max_x"] < ZONE_X + 8 and r["max_x"] - r["last_x"] >= 10,
             "%s: %s she was not thrown back before the zone (x %d): %r", key, what, ZONE_X, r)
    want(b.get("throws") == 0 and b["min_x"] < ZONE_X - 16 and b.get("boosting", 0) >= 20,
         "B: with the Gravity Suit on a Speed Booster run she did not pass the falling water: %r", b)
    want(k.get("throws") == 0 and (k["max_x"] >= ZONE_END + 16 or k["room"] != k["room_end"])
         and 0x24 in k.get("poses", []),
         "K: with the Gravity Suit in a shinespark she did not pass the falling water: %r", k)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-waterfall-mars-demo": samus_waterfall}
