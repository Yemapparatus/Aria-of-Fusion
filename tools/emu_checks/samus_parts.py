"""Her shots reach what has no HP of its own (the lead's sixth play report, 2026-11-16: "Big Golem has broken hit
boxes, he doesn't shield and is really hard to hit"; src/samus/weapons.c enemy_box; docs/design/m7-sixth-report.md 4).

samus-parts-mars-demo   The demo image of `make demo-mars`. One tracer session, under a minute: New as SAMUS, Aria's
  room request to Big Golem's room 03-19 (x 40), RIGHT for 20 frames, then B tapped for 150 frames at him. Big Golem is
  a body (enemy 0x45 with its HP, 1200) and parts with no HP whose hit handler (cvaos sub_080AD00C) answers for him;
  Aria's own collision step calls a part's handler when the player's attack reaches it, and her pass used to take only
  entities with HP. Judged: her shots hit parts (the unit's count at WPN+0x94) and Big Golem's HP falls by at least
  200 (measured 2026-11-16: 1200 -> 213).
Mutation: SAMUS_PARTS_MUTATE=hp (SM_MUT_HP_ONLY): the pass takes only entities with HP again; no part is hit.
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
        res["hp_after"] = t.read(g + 0x34, 16) if g else None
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


CHECKS = {"samus-parts-mars-demo": samus_parts}
