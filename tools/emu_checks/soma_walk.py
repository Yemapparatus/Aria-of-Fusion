"""The first slice walked by a new Soma with real keys (docs/design/m8-soma-pickups.md 13): the ship to the Quarantine
Bay and its double jump, then the Main Deck's data room and its soul, with no poke at all.

soma-walk   The playtest image (as make samus-mode and the soma-mode check build it: bare MARS base, the hero units,
            the front end with the hero question, --samus-mode, both modes' pickups). One tracer session on a blank
            chip, about 40 s:
  journey   New as SOMA, the castle's opening skipped (A, START), Mina's question, Yes: Fusion's release under the
            ship, a RIGHT tap (tools/emu_checks/soma_walker.py to_station).
  walk      The walker (soma_walker.py: a plan over the live room's blocks, done with held keys, read back after each
            step) takes him room by room through the doors: the docking bay 0/0, 0/3, the shaft 0/6 (climbed), 0/7,
            0/18, the navigation room 0/16 (walked over its pad), 0/20 (climbed), 0/23, the Quarantine Bay 0/71; the
            tank at block (6, 9): the box "Malphas" / "Ability soul" and his abilities gain the double jump (bit 2).
            Back 0/23, 0/20, 0/16, 0/18, 0/70, 0/33, 0/21, 0/9, 0/12, 0/61, the elevator ridden UP to 0/60, 0/13,
            0/32, the data room 0/39; he stops on the data pad: MARS's major location 0 (the Main Deck data room)
            is set, the box reads "Slime" / "Red soul", the pad lets him go. Every room is entered in that order
            through its door; nothing is written into the game but keys.
Mutation (SOMA_WALK_MUTATE=room, define SOMA_MUT_PK_ROOM: the bare base's Quarantine Bay with no tank, as before P3):
no tank to walk into, no Malphas; must make the check fail.
"""
import json
import os

from . import _common as C
from . import soma_walker as SW
from .soma_pickups import box_model

SLIME = 31                                         # red soul 31 (the seed's Main Deck data room)
from .soma_quarantine_bay import build_image

MUT_DEFINES = {"room": "SOMA_MUT_PK_ROOM"}
ROUTE_QB = SW.ex(0, 3, 6, 7, 18, 16, 20, 23, 71) + [("tank", 6, 9)]
ROUTE_DATA = SW.ex(0, 23, 20, 16, 18, 70, 33, 21, 9, 12, 61) + [("cell", 9, 18), ("ride", "UP", 0, 60)] \
    + SW.ex(0, 13, 32, 39) + [("padat", 7, 10, 0)]


def soma_walk(check="soma-walk", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_WALK_MUTATE", "")
    img, info = build_image(check, mut, MUT_DEFINES, base)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    goals = ROUTE_QB + ROUTE_DATA
    log = SW.run_leg(check, {"goals": goals}, img, out, timeout=110, quiet=True)
    done = log.get("goals", [])
    res["walked"] = [[e["goal"], e.get("ok"), e.get("after", {}).get("room"), e.get("after", {}).get("f")]
                     for e in done]
    res["seconds"], res["end"] = log.get("seconds"), log.get("end")
    want(not log.get("error"), "the session stopped: %s", log.get("error"))
    want(len(done) == len(goals) and all(e.get("ok") for e in done),
         "the walk stopped at goal %d of %d: %r", len(done), len(goals), done[-1] if done else None)
    for e in done:
        g = e["goal"]
        if g[0] == "exit":
            want(e.get("after", {}).get("room") == "%d/%d" % (g[1], g[2]), "%r: in room %s", g,
                 e.get("after", {}).get("room"))
        if g[0] == "tank":
            res["tank"] = {"text": e.get("text"), "abilities": e.get("after", {}).get("abil")}
            want((e.get("text") or [])[:2] == box_model([("ability soul", 2)])[0], "the Quarantine Bay's box: %r",
                 e.get("text"))
            want((e.get("after", {}).get("abil") or 0) & 4, "no double jump after the Quarantine Bay: %r",
                 e.get("after"))
        if g[0] == "padat":
            res["pad"] = {"given_closed": e.get("pad"), "text": e.get("text")}
            want((e.get("text") or [])[:2] == box_model([("red soul", SLIME)])[0], "the data room's box: %r",
                 e.get("text"))
    want(any(e["goal"][0] == "padat" and e.get("ok") for e in done), "the data pad did not give its soul")
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"soma-walk": soma_walk}
