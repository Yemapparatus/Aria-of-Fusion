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
  1/10      Round 6 (m8-soma-pickups.md 42): Sector 1 room 10, loaded through its door 24 (from 1/9), where round 4's
            walk stopped (the beam blocks under his feet). The walker's plan to door 84 has no way; kick_block (the
            dive kick: Kicker Skeleton, his from New in the playtest seed, after the double jump) breaks a beam block
            under him, and the plan then takes him through door 84 into 1/40, the Charge Core-X's room.
  2/13      Sector 2 room 13, loaded through its door 31 (from 2/28), where round 5's walk stopped: Buer (owned and
            equipped, and Skeleton Blaze, by pokes) breaks the bomb block at (5, 10), and the plan's slide through the
            opening ends over the one-wide shaft below it (soma_walker SLIDE_DROPS: a slide ending over a drop, a step
            whose end is lower than its start); then through door 30 into 2/14. His HP held at 3000 in both (the
            route, not the balance).
Mutations (each must make the check fail):
  none    SOMA_WALK_LEDGE_MUTATE=none, define SOMA_MUT_NO_LEDGE (the image has no ledge grab): the plan's catches are
          missed, struck out, and no other way is left.
  noplan  SOMA_WALK_LEDGE_MUTATE=noplan: the image as it is, the walker without the ledge model
          (soma_walker.PLAN_LEDGES False): no plan out of the shaft's foot, nor up 2/31.
  nokick  SOMA_WALK_LEDGE_MUTATE=nokick: the walker without kick_block (soma_walker.KICK_BLOCKS False): 1/10 fails.
  nodrop  SOMA_WALK_LEDGE_MUTATE=nodrop: no slide ends over a drop (soma_walker.SLIDE_DROPS False): 2/13 fails.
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
        r["blocks"] = blocks(t, out, want)
        r["problems_play"] = P
    finally:
        t.close()
    return r


# Round 6 (m8-soma-pickups.md 42): two of round 4's and 5's stops, walked through by the walker alone.
BLOCK_LEGS = (
    # name, area, the door loaded through, the door to go out by, the room beyond, what opens the way
    ("1/10", 1, 24, 84, 40, "kick"),
    ("2/13", 2, 31, 30, 14, "drop"),
)


def blocks(t, out, want):
    """The kick (1/10's beam blocks under his feet: soma_walker.kick_block, the dive kick from Kicker Skeleton, his from
    New, after the double jump) and the drop (2/13's opening into its one-wide shaft, past Buer's bomb block: a slide
    that ends over a drop, soma_walker SLIDE_DROPS). Each: the room loaded through a door, the walker's plan to the
    other door first has no way; then the opener (kick_block; Buer's wheels then the plan again) and the plan takes him
    through the door into the room beyond. His HP held at 3000 (the route, not the balance: 2/13's Zoros)."""
    out_r = {}
    for name, area, door, exit_door, beyond, how in BLOCK_LEGS:
        e = {}
        t.write(SW.SOMA_HP, 16, 3000)
        if how == "drop":                                # Buer owned and equipped (the Sector 2 data room's, a poke)
            rec = SW.REC + 0x10
            t.write(rec + 0xF8 + SW.BUER // 2, 8, t.read(rec + 0xF8 + SW.BUER // 2, 8) | 1 << (4 * (SW.BUER & 1)))
            t.write(rec + 0x0E, 8, SW.BUER)
            t.write(SW.GUARD + 1, 8, SW.BUER)
            t.write(SW.ABIL, 8, t.read(SW.ABIL, 8) | 2)  # and the slide (Skeleton Blaze, a poke as the walk's legs)
        SW.warp(t, area, door)
        e["room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
        e["abilities"] = t.read(SW.ABIL, 8)
        w = SW.Walker(t, out, {"goals": [], "blocks": []})
        rm = SW.Room(t)
        d = next((x for x in rm.doors if x["index"] == exit_door), None)
        if d is None:
            want(False, "%s: no door %d in the room loaded (%s)", name, exit_door, e["room"])
            out_r[name] = e
            continue
        goals, dhow = SW.door_goals(rm, d)
        ok0, info0 = w.go(goals, dhow, "%s before" % name)
        e["before"] = {"ok": ok0, "why": info0.get("why"), "at": info0.get("at")}
        k0 = t.read(SW.DK_BLOCKS, 8)
        if how == "kick":
            e["opened"] = SW.kick_block(t, w, e, d)
        else:
            e["opened"] = SW.buer_block(t, w, e, d)
        e["kick_breaks"] = (t.read(SW.DK_BLOCKS, 8) - k0) & 0xFF
        ok1, info1 = w.go(goals, dhow, "%s after" % name)
        e["after"] = {"ok": ok1, "why": info1.get("why"), "steps": walked(info1)}
        e["through"] = ok1 and w.through(d, dhow)
        e["end_room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
        t.shot(os.path.join(out, "B-%s.png" % name.replace("/", "-")))
        out_r[name] = e
        want(e["room"] == name and not ok0 and e["before"]["why"] == "no plan", "%s: the walker had a way to door %d "
             "before the %s (or the room is not %s): %r", name, exit_door, how, name, e)
        if how == "kick":
            want(e["opened"] and e["kick_breaks"] >= 1, "%s: the dive kick broke no beam block under him: %r", name,
                 e.get("kick_blocks"))
        else:
            want(e["opened"] and any(s[0] == "slide" and isinstance(s[2], list) and s[2][1] > s[1][1]
                                     for s in e["after"]["steps"]),
                 "%s: no slide out over the drop after Buer's block: %r", name, e["after"])
        want(e["through"] and e["end_room"] == "%d/%d" % (area, beyond), "%s: not through door %d into %d/%d: %r",
             name, exit_door, area, beyond, e)
    return out_r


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
    SW.KICK_BLOCKS = mut != "nokick"
    SW.SLIDE_DROPS = mut != "nodrop"
    try:
        res["W"] = session(img, out, want)
    finally:
        SW.PLAN_LEDGES = SW.KICK_BLOCKS = SW.SLIDE_DROPS = True
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-walk-ledge": soma_walk_ledge}
