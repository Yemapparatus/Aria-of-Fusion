"""Lane PB, the playtest batch after R2 (docs/design/m15-playtest-station.md 3; the lead, 2026-11-22: "I entered a door in
Fusion, then turned around instantly as the hatch was closing again and I got stuck in the hatch and softlocked").
Not reproduced (the page's section 3 lists what was tried); this check keeps the cases that were.

hatch-turn-mars-demo   MARS demo base (soma-hatch's image: front end, hero units, hero-probe). Each session: New as the
  hero, the probe's hand-over to Sector 1's save room 19, a shot at its left hatch, LEFT through it into room 21, whose
  hatch (block x 15, y 35) closes as the game resumes; then at once the way back:
  soma-walk   Soma, RIGHT held from the room change: he walks into the closing hatch (measured: x 971, inside its
              block, when it shuts);
  soma-slide  Soma, RIGHT, then DOWN+A 47 frames after the room change: he slides into it past its middle (x 1007);
  samus-walk  Samus, RIGHT held (she turns and starts slower: stopped at its face, x 929).
  Then 40 frames still and LEFT 20.
Judged for each: never more than 8 px above the floor in room 21 (the old lift went up through the walls), never in the
shut hatch's block for more than 2 frames running unless standing still in it as Fusion leaves Samus, and free in the
end: back in room 19, or in room 21 having walked 60 sub-pixels or more away from the hatch.
Mutation (HATCH_TURN_MUTATE=lift, SOMA_MUT_HATCH_LIFT: the landing code before m5 lifts him out of a shut hatch) fails
soma-slide (lifted from y 2495 to 2398; VERIFIED 2026-11-22, build/mut-hatch-lift).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import frontend_common as F
from . import soma_visitor as V
from .soma_hatch import TO_HATCH, ROOM21, HATCH_BX, BLOCK, hatch_state
from .soma_life import F_X, F_Y, SAVE_ROOM, Play

MUT_DEFINES = {"lift": "SOMA_MUT_HATCH_LIFT"}
ROOM19 = 19
ESCAPE = (("none", 40), ("LEFT", 20), ("none", 10))     # (a longer walk left falls into the pit to room 51)
CASES = {"soma-walk": (True, 0, (("RIGHT", 90),)),
         "soma-slide": (True, 47, (("RIGHT", 2), ("DOWN", 1), ("DOWN+A", 2), ("none", 60))),
         "samus-walk": (False, 0, (("RIGHT", 90),))}


def session(img, out, tag, want):
    soma, delay, approach = CASES[tag]
    p = Play(img, out, "tmp-" + tag)
    t = p.t
    rows = []
    try:
        p.new(soma=soma)
        p.wait_aria()
        if soma:
            want(p.put_record(bytes(t.mem(V.ARIA_PLAYER, 0x190)), 300, 20) is not None, "%s: no record", tag)
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "%s: no lit Fusion frame", tag)
        p.keys(TO_HATCH)
        r0 = t.read(F.F_ROOM, 8)
        t.keys("LEFT")
        for _ in range(400):
            t.run(1)
            if t.read(F.F_ROOM, 8) != r0:
                break
        want(t.read(F.F_ROOM, 8) == ROOM21, "%s: not in room 21 (room %d)", tag, t.read(F.F_ROOM, 8))
        t.keys("none")
        for k, n in (("none", delay),) + approach + ESCAPE:
            t.keys(k)
            for _ in range(n):
                t.run(1)
                rows.append({"k": k, "room": t.read(F.F_ROOM, 8), "x": t.read(F_X, 16), "y": t.read(F_Y, 16),
                             "hatch": hatch_state(t)})
        t.shot(os.path.join(out, tag + "-end.png"))
    finally:
        t.close()
    return rows


def judge(tag, rows, want):
    in21 = [r for r in rows if r["room"] == ROOM21]
    floor = in21[0]["y"] if in21 else None
    r = {"floor_y": floor, "min_y": min((x["y"] for x in in21), default=None)}
    shut = [x for x in in21 if x["hatch"] == 0]
    r["shut_at"] = shut[0] if shut else None
    run, worst, prev = 0, 0, None
    for x in shut:
        inside = HATCH_BX * BLOCK <= x["x"] < (HATCH_BX + 1) * BLOCK
        still = prev is not None and x["x"] == prev["x"] and x["k"] == "none"
        run = run + 1 if inside and not still else 0
        worst = max(worst, run)
        prev = x
    r["inside_run"] = worst
    last = rows[-1]
    lefts = [x for x in rows if x["k"] == "LEFT"]
    r["last"] = last
    r["left_moved"] = (lefts[0]["x"] - lefts[-1]["x"]) if lefts and lefts[0]["room"] == lefts[-1]["room"] else None
    want(floor is not None and r["min_y"] >= floor - 8 * 4, "%s: lifted in room 21 from y %r to %r", tag, floor,
         r["min_y"])
    want(worst <= 2, "%s: in the shut hatch's block for %d frames running", tag, worst)
    free = last["room"] == ROOM19 or (last["room"] == ROOM21 and (r["left_moved"] or 0) >= 60)
    want(free, "%s: not free at the end (back in room 19, or walking away in room 21): %r", tag, r)
    return r


def hatch_turn(check="hatch-turn-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("HATCH_TURN_MUTATE", "")
    img, _ = C.build_variant("hatch-turn" + C.base_suffix(base) + ("-mut-" + mut if mut in MUT_DEFINES else ""),
                             units="all", front_end=True, hero_screen=True, hero_units=True, test_hooks="hero-probe",
                             defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    for tag in CASES:
        rows = session(img, out, tag, want)
        with open(os.path.join(out, tag + "-rows.json"), "w") as f:
            json.dump(rows, f)
        res[tag] = judge(tag, rows, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"hatch-turn-mars-demo": hatch_turn}
