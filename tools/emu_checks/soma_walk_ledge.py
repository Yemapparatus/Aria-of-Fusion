"""The walker plans climbs by ledges (docs/design/m8-soma-pickups.md 17): tools/emu_checks/soma_walker.py models
Fusion's ledge grab as src/soma/soma.c ledge_grab has it (m8-soma-mode.md 52) and plans with it, so that Soma is
walked up where Samus climbs by ledges with no scripted key.

soma-walk-ledge  The playtest image (as soma-walk builds it: bare MARS base, the hero units, the front end with the hero
                 question, --samus-mode, both modes' pickups). One tracer session on a blank chip, about 20 s:
  journey   New as SOMA, Mina's question, Yes, the station (soma_walker.to_station). The double jump (Malphas) is
            given by a poke of his abilities: the soma-walk check proves he takes it by keys in the Quarantine Bay.
  0/38      Arachnus's room, Main Deck 0/38, loaded through its door 88 (from 0/10): he stands at the foot of the
            room's shaft. The walker alone (its plan, held keys, read back after each step) takes him to block (52, 30)
            of the arena, from above: its plan holds a jump that ends on a ledge, jumps away from a ledge to another
            and pull-ups (the walk of soma-ledge, which scripts the same climb's keys, found by the planner); Fusion's
            grab is made at least 3 times and the pull-up at least twice (soma.c struct Ladder +4, struct Pull +9).
  2/31      Sector 2 room 31, loaded through its door 16 (from 2/3), where the walk of m8-soma-pickups.md 13 stopped
            (13.3 7: the data room's door 10 rows up). The walker alone climbs by ledges to block (4, 8), at the data
            room's door 17: at least one grab and one pull-up there.
Mutations (each must make the check fail):
  none    SOMA_WALK_LEDGE_MUTATE=none, define SOMA_MUT_NO_LEDGE (the image has no ledge grab): the plan's catches are
          missed, struck out, and no other way is left.
  noplan  SOMA_WALK_LEDGE_MUTATE=noplan: the image as it is, the walker without the ledge model
          (soma_walker.PLAN_LEDGES False): no plan out of the shaft's foot, nor up 2/31.
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import soma_walker as SW
from .soma_quarantine_bay import build_image

import sram_trace as T  # noqa: E402

MUT_DEFINES = {"none": "SOMA_MUT_NO_LEDGE"}
GRABS = SW.LAD_KIND + 4              # soma.c struct Ladder +4: grabs (ladders and ledges)
PULLS = 0x030064CD                   # soma.c struct Pull +9: pull-ups (onto a ladder's top or a ledge)
LEDGE_MOVES = ("hjump", "hop", "letgo", "pull")
LEGS = (
    # name, area, door, goal block, at least grabs, at least pull-ups, at least jumps away from a ledge
    ("0/38", 0, 88, (52, 30), 3, 2, 2),
    ("2/31", 2, 16, (4, 8), 1, 1, 1),
)


def walked(info):
    """The walker's steps (its log of moves), the misses and the 'hp' rows left out."""
    return [j for j in info.get("jumps", []) if j and j[0] not in ("hp", "missed")]


def session(img, out, want):
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=110)
    P, r = [], {}
    p = AP.Play(t, P)
    try:
        r["release"] = SW.to_station(t, p, P)
        r["abilities0"] = t.read(SW.ABIL, 8)
        t.write(SW.ABIL, 8, t.read(SW.ABIL, 8) | 4)          # the double jump (soma-walk: Malphas by keys)
        for name, area, door, goal, n_grab, n_pull, n_away in LEGS:
            e = {}
            SW.warp(t, area, door)
            e["room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
            e["start"] = [t.read(SW.F_X, 16), t.read(SW.F_Y, 16)]
            g0, p0 = t.read(GRABS, 8), t.read(PULLS, 8)
            w = SW.Walker(t, out, {"goals": [], "blocks": []})
            f0 = t.frame()
            ok, info = w.go({goal}, None, "ledge check %s" % name)
            e["ok"], e["frames"] = ok, t.frame() - f0
            e["at"] = [t.read(SW.F_X, 16) // 64, t.read(SW.F_Y, 16) // 64]
            e["end_room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
            e["grabs"], e["pulls"] = (t.read(GRABS, 8) - g0) & 0xFF, (t.read(PULLS, 8) - p0) & 0xFF
            e["steps"] = walked(info)
            e["why"] = info.get("why")
            kinds = [s[0] for s in e["steps"]]
            e["to_ledge"] = sum(1 for s in e["steps"] if s[0] in ("jump", "drop") and isinstance(s[2], list)
                                and s[2][:1] == ["h"])
            e["away"] = kinds.count("hjump")
            t.shot(os.path.join(out, "W-%s.png" % name.replace("/", "-")))
            r[name] = e
            want(e["room"] == name, "%s: the room load through door %d gave %s", name, door, e["room"])
            want(ok and e["end_room"] == name and tuple(e["at"]) == goal, "%s: the walker did not take him to block "
                 "%r: %r at %r in %s (%s)", name, goal, ok, e["at"], e["end_room"], e["why"])
            want(e["to_ledge"] >= 1 and e["away"] >= n_away and kinds.count("pull") >= n_pull,
                 "%s: the plan walked was not a climb by ledges (a jump onto a ledge, %d jumps away, %d pull-ups "
                 "wanted): %r", name, n_away, n_pull, e["steps"])
            want(e["grabs"] >= n_grab and e["pulls"] >= n_pull, "%s: Fusion's grab %d times (%d wanted), pull-ups %d "
                 "(%d wanted)", name, e["grabs"], n_grab, e["pulls"], n_pull)
        r["problems_play"] = P
    finally:
        t.close()
    return r


def soma_walk_ledge(check="soma-walk-ledge", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_WALK_LEDGE_MUTATE", "")
    img, info = build_image(check, mut, MUT_DEFINES, base)
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    SW.PLAN_LEDGES = mut != "noplan"
    try:
        res["W"] = session(img, out, want)
    finally:
        SW.PLAN_LEDGES = True
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-walk-ledge": soma_walk_ledge}
