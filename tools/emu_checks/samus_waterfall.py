"""The waterfall before the Forbidden Area throws Samus back without the Gravity Suit (the lead's sixth play report,
2026-11-16: "The waterfall leading to Forbidden should be inaccessible without gravity suit"; src/samus/samus.c
waterfall_check; docs/design/m7-sixth-report.md 3).

samus-waterfall-mars-demo   The demo image of `make demo-mars`. Three tracer sessions, each under a minute, each put
  in 07-33 at x 300 on the pool's floor by Aria's room request and walked RIGHT for 70 frames towards the push zone of
  Aria's zone object (kind 2, x 344-392, read from the ROM: cvaos Object0CUpdate's lists).
  N  New as SOMA (the yardstick): Aria's own push throws him back (his slot's state 14) and he never gets past x 352.
  S  New as SAMUS, her suits taken off: thrown back (the unit's count of throws at EWRAM 0x0203F698 rises) and never
     past x 352, and at least 10 px back from the furthest she got.
  G  the same with the Gravity Suit: no throw, and she walks into the zone (x 370 or more).
Mutation: SAMUS_WATERFALL_MUTATE=none (SM_MUT_NO_WATERFALL): S walks through as it did before; fails S.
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
ZONE_X = 344


def session(img, out, tag, hero, suit=None):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = AP.Play(t, [])
    res = {"xs": [], "states": []}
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
        aria_room_request(t, 7, 33, 300, 1180)
        p.run(40)
        if suit is not None:
            t.write(SB_EQ + 0x0C, 8, suit)
        p.run(4)
        res["room"] = list(W.a_room(t))
        t.keys("RIGHT")
        for f in range(70):
            p.run(1)
            res["xs"].append(W.a_x(t))
            res["states"].append(t.read(W.A_P0 + 0x0A, 8))
            if f == 30:
                t.shot(os.path.join(out, "%s.png" % tag))
        t.keys("none")
        res["throws"] = t.read(WFALL, 16)
        res["inside"] = t.read(WFALL + 4, 16)
    finally:
        t.close()
    xs = res.pop("xs")
    res["max_x"] = max(xs)
    res["last_x"] = xs[-1]
    res["state14"] = 14 in res.pop("states")
    return res


def samus_waterfall(check="samus-waterfall-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_WATERFALL_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "none":
        opts["defines"] = {"SM_MUT_NO_WATERFALL": 1}
    img, _ = C.build_variant("waterfall-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    n = res["N"] = session(img, out, "N", 1)
    s = res["S"] = session(img, out, "S", 0, suit=0)
    g = res["G"] = session(img, out, "G", 0, suit=0x20)
    for k, r in (("N", n), ("S", s), ("G", g)):
        want(r.get("room") == [7, 33], "%s: not in 07-33: %r", k, r)
    want(n.get("state14") and n["max_x"] < ZONE_X + 8, "N: Soma was not thrown back by the falling water: %r", n)
    want(s.get("throws", 0) >= 1 and s["max_x"] < ZONE_X + 8 and s["max_x"] - s["last_x"] >= 10,
         "S: without the Gravity Suit she was not thrown back before the zone (x %d): %r", ZONE_X, s)
    want(g.get("throws") == 0 and g["max_x"] >= 370, "G: with the Gravity Suit she did not walk into the falling "
         "water: %r", g)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-waterfall-mars-demo": samus_waterfall}
