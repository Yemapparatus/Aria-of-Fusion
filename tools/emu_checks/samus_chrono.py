"""Chronomage's rewind and her ice (the lead, 2026-11-15: "Maybe freezing him could work though? that could be cool",
and 2026-11-16: "Yes"; src/samus/weapons.c chronomage; docs/design/m7-sixth-report.md 10).

samus-chrono-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute, each New as
  SAMUS, Aria's room request to 04-04 beside its door to 04-02 (x 30, y 380), her Speed Booster taken off (so that
  she walks, as the lead's Samus without it), then LEFT into Chronomage's hallway 04-02 (Chronomage, enemy 0x28, at
  x 256) towards 04-01.
  R  she walks on: his rewind takes her (Aria's room request, state 8, while in 04-02) back to 04-04, and she never
     reaches 04-01. The yardstick that the rewind applies to her at all (she never has Galamoth's ability).
  F  she stops at x 420, fires LEFT three times (her beam with the Ice Beam), walks to him and jumps (LEFT+A): the
     freeze is counted (freeze.c, EWRAM 0x0203DC92), no rewind, and she reaches 04-01 through the door.
Mutation: SAMUS_CHRONO_MUTATE=immune (SM_MUT_CHRONO_IMMUNE): her shots cannot reach him; F is rewound.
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

SB_EQ = 0x02035800 + (0x03001310 - 0x03000000)
FREEZES = 0x0203DC92


def session(img, out, tag, freeze):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=90)
    p = AP.Play(t, [])
    res = {"rooms": [], "rewound": False}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, [], tag)
        W.ride_in(p, [], tag)
        W.step_off_and_board(p, 0, [], tag)
        W.elevator_to_castle(p, [], tag)
        p.run(100)
        aria_room_request(t, 4, 4, 30, 380)
        p.run(40)
        t.write(SB_EQ + 0x0C, 8, t.read(SB_EQ + 0x0C, 8) & ~0x02)   # (mf SMF_SPEEDBOOSTER)
        f0 = t.read(FREEZES, 16)
        phase = "walk"
        fired = 0
        for f in range(1500):
            room = list(W.a_room(t))
            if not res["rooms"] or res["rooms"][-1] != room:
                res["rooms"].append(room)
            if room == [4, 1]:
                break
            if room == [4, 2] and t.read(0x02000064, 8) == 8:
                res["rewound"] = True
            if res["rewound"] and room == [4, 4] and len(res["rooms"]) >= 3:
                break
            x = W.a_x(t)
            if freeze and room == [4, 2] and phase == "walk" and x <= 420:
                phase = "fire"
            if phase == "fire":
                t.keys("LEFT+B" if fired % 12 < 2 else "none")
                fired += 1
                if fired >= 36:
                    phase = "jump"
                    t.shot(os.path.join(out, tag + "-fired.png"))
            elif phase == "jump":
                t.keys("LEFT+A" if 255 < x < 290 or W.a_x(t) < 256 else "LEFT")
            else:
                t.keys("LEFT")
            t.run(1)
        t.keys("none")
        res["freezes"] = t.read(FREEZES, 16) - f0
        res["frames"] = f
    finally:
        t.close()
    return res


def samus_chrono(check="samus-chrono-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_CHRONO_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "immune":
        opts["defines"] = {"SM_MUT_CHRONO_IMMUNE": 1}
    img, _ = C.build_variant("chrono-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []
    r = res["R"] = session(img, out, "R", False)
    f = res["F"] = session(img, out, "F", True)
    if not (r["rewound"] and [4, 1] not in r["rooms"]):
        P.append("R: Chronomage did not rewind her: %r" % r)
    if not (f["freezes"] >= 1 and not f["rewound"] and f["rooms"][-1:] == [[4, 1]]):
        P.append("F: frozen, he did not let her through to 04-01: %r" % f)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=str)
    return not P, res


CHECKS = {"samus-chrono-mars-demo": samus_chrono}
