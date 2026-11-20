"""Soma's ledge grab on the station (docs/design/m8-soma-mode.md 52): src/soma/soma.c ledge_grab and ledge_frame,
Samus's rules (the lead, 2026-11-18: "Samus can grab ledges to traverse higher, and Soma can't").

soma-ledge  The playtest image (as soma-walk builds it: bare MARS base, the hero units, the front end with the hero
            question, --samus-mode, both modes' pickups). One tracer session on a blank chip:
  journey   New as SOMA, Mina's question, Yes, the station (tools/emu_checks/soma_walker.py to_station). The double
            jump (Malphas) is given by a poke of his abilities: the soma-walk check proves he takes it by keys in the
            Quarantine Bay before this room.
  room      Arachnus's room, Main Deck 0/38, loaded through its own door 88 (from 0/10): he stands there, at the foot of the
            room's shaft (blocks 34-38, rows 6-18), whose only holds are two one-block notches (39, 13) and (35, 10)
            and the top corridor's edge (39, 8). Without a ledge grab he cannot leave the shaft's floor (the soma-walk
            spike's leg r10, m8-soma-pickups.md 13.3 1).
  climb     Real keys only. RIGHT to the shaft's right wall; A held with RIGHT: he catches the ledge (39, 14)'s top on
            the way down and hangs, his feet 34.75 px under it (Fusion's snap), still for 10 frames with no key; A with
            LEFT jumps away from the wall (her wall jump) and the double jump, LEFT held: he catches (35, 11)'s top;
            A with RIGHT (the jump alone): he catches (39, 8)'s top; UP: Samus's pull-up path onto the corridor.
  overhang  RIGHT held off the corridor's end: he falls into the pit beside the overhang (blocks 45-48, floor row
            18; the overhang's wall keeps him from its right side until the floor); there, A with RIGHT and the double
            jump: he catches the top of block (49, 11) on the way down and hangs; UP: the pull-up into the two-block
            gap under the overhang (rows 9-10; he is 28 px tall), standing.
  on        The walker (soma_walker.py) takes him from there along the gap and down the room's right shaft into
            Arachnus's arena (block 52, 30): "from above", as the lead asked.
  attack    Round 4 (docs/design/m8-soma-engine-r4.md 9; the lead: "Soma can't attack while hanging from a ladder or a
            ledge"): hanging on (39, 14), B: the attack state starts on the press frame (combat.c struct Cmb +0 kind
            2, the air's swing), he faces away from the wall while it runs and stays hanging (struct Ladder +0 stays 4,
            his place the same); after it he faces the wall again, still hanging (Samus has no attack there: a Reading).
Mutations (SOMA_LEDGE_MUTATE): none (SOMA_MUT_NO_LEDGE: no ledge grab) and noattack (SOMA_MUT_LADDER_NO_ATTACK: B does
nothing while he hangs, as before round 4) must make the check fail.
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import soma_walker as SW
from .soma_quarantine_bay import build_image

import sram_trace as T  # noqa: E402

MUT_DEFINES = {"none": "SOMA_MUT_NO_LEDGE", "noattack": "SOMA_MUT_LADDER_NO_ATTACK"}
CMB = 0x03006200                  # combat.c struct Cmb: +0 kind
DIR = 0x03001244 + 0x12           # gSamusData.direction
LAD = 0x030061E0                  # soma.c struct Ladder: +0 kind (4 a ledge, 3 pulling up), +4 grabs (ladders and ledges)
PULLS = 0x030064CD                # soma.c struct Pull +9: pull-ups (onto a ladder's top or a ledge)
LEDGES = [(39, 14), (35, 11), (39, 8)]      # the blocks whose tops he catches, in order
OVERHANG = (49, 11)               # the ledge under the overhang, caught from the pit beside it
ARENA = (52, 30)


def pos(t):
    return t.read(SW.F_X, 16), t.read(SW.F_Y, 16)


def until(t, keys, cond, maxf):
    t.keys(keys)
    for i in range(maxf):
        t.run(1)
        if cond():
            return i
    return None


def session(img, out, want):
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=110)
    P, r = [], {}
    p = AP.Play(t, P)
    try:
        r["release"] = SW.to_station(t, p, P)
        r["grabs_journey"] = t.read(LAD + 4, 8)
        t.write(SW.ABIL, 8, t.read(SW.ABIL, 8) | 4)          # the double jump (soma-walk: Malphas by keys)
        SW.warp(t, 0, 88)
        r["grabs_warp"] = t.read(LAD + 4, 8)
        r["room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
        r["start"] = pos(t)
        t.shot(os.path.join(out, "L-0-door88.png"))
        want(r["room"] == "0/38" and r["start"][0] // 64 == 34, "not at door 88 of 0/38: %r %r", r["room"],
             r["start"])
        # to the right wall
        px = None
        t.keys("RIGHT")
        for i in range(120):
            t.run(1)
            x = t.read(SW.F_X, 16)
            if x == px and i > 10:
                break
            px = x
        t.keys("none")
        t.run(6)
        r["at_wall"] = pos(t)
        hangs = []

        def hanging():
            return t.read(LAD, 8) == 4

        # 1: jump, catch (39, 14)
        f = until(t, "RIGHT+A", hanging, 90)
        hangs.append({"ledge": LEDGES[0], "after": f, "at": pos(t)})
        t.keys("none")
        t.run(10)
        hangs[-1]["still"] = hanging() and pos(t) == hangs[-1]["at"]
        t.shot(os.path.join(out, "L-1-hang.png"))
        # attack (round 4): B while he hangs
        wall = t.read(DIR, 16) & 0x30
        att = []
        t.keys("B")
        for i in range(50):
            if i == 2:
                t.keys("none")
            t.run(1)
            att.append((t.read(CMB, 8), t.read(LAD, 8), t.read(DIR, 16) & 0x30) + tuple(pos(t)))
            if i == 6:
                t.shot(os.path.join(out, "L-1-attack.png"))
        r["attack"] = {"wall": wall, "rows": att}
        # 2: away to the left with the double jump, catch (35, 11); away to the right, catch (39, 8)
        for k, (d, ledge, dj) in enumerate((("LEFT", LEDGES[1], True), ("RIGHT", LEDGES[2], False))):
            t.keys(d + "+A")
            t.run(1)
            left_ledge = not hanging()
            if dj:                          # the double jump near the wall jump's top (his jump alone is 54 px)
                t.run(17)
                t.keys(d)
                t.run(2)
            f = until(t, d + "+A", hanging, 90)
            hangs.append({"ledge": ledge, "left_ledge": left_ledge, "after": f, "at": pos(t)})
            t.keys("none")
            t.run(10)
            t.shot(os.path.join(out, "L-%d-hang.png" % (k + 2)))
        # 3: UP, the pull-up onto the corridor
        f = until(t, "UP", lambda: t.read(LAD, 8) == 3, 4)
        t.keys("none")
        g = until(t, "none", lambda: t.read(LAD, 8) == 0 and t.read(SW.S_GROUND, 8), 80)
        t.run(20)
        r["pulled"] = {"started": f, "done_after": g, "at": pos(t)}
        t.shot(os.path.join(out, "L-4-on-top.png"))
        r["hangs"] = hangs
        r["counts"] = {"grabs": t.read(LAD + 4, 8), "pulls": t.read(PULLS, 8)}
        for h in hangs:
            top = h["ledge"][1] * 64
            want(h["after"] is not None and h["at"][1] == top + 139 and abs(h["at"][0] // 64 - h["ledge"][0]) <= 1,
                 "he did not hang on the top of block %r with his feet 139 sub-pixels under it: %r", h["ledge"], h)
        want(hangs[0].get("still"), "he did not stay on the ledge with no key: %r", hangs[0])
        at = r.get("attack", {})
        rows = at.get("rows", [])
        run = [q for q in rows if q[0] == 2]
        want(rows and rows[0][0] == 2 and run and all(q[1] == 4 and q[2] == 0x30 ^ at["wall"] for q in run)
             and len(set(q[3:] for q in rows)) == 1 and rows[-1][0] == 0 and rows[-1][1] == 4
             and rows[-1][2] == at["wall"],
             "attack: B on the ledge is not his air swing turned from the wall, hanging on, then back: %r",
             rows[:3] + rows[-2:])
        want(r["grabs_warp"] == 0 and r["counts"] == {"grabs": 3, "pulls": 1}, "grabs or pull-ups not the climb's own "
             "(none on the journey, 3 and 1 in the shaft): journey %r, after the warp %r, after the shaft %r",
             r["grabs_journey"], r["grabs_warp"], r["counts"])
        want(all(h.get("left_ledge") for h in hangs[1:]), "A with the other direction did not take him off: %r", hangs)
        want(g is not None and r["pulled"]["at"][1] == LEDGES[2][1] * 64 - 1 and r["pulled"]["at"][0] // 64 >= 39,
             "UP did not pull him onto the corridor (feet on row 8's top): %r", r["pulled"])
        # 4: right off the corridor into the pit beside the overhang (blocks 45-48, floor row 18); against its right
        # wall a jump with the double jump: catch (49, 11) on the way down; UP into the 2-block gap under the overhang
        # (he is 28 px tall), standing on (49, 11)
        fall = until(t, "RIGHT", lambda: t.read(SW.S_GROUND, 8) and t.read(SW.F_Y, 16) // 64 == 17, 150)
        t.run(8)
        pit = pos(t)
        t.keys("RIGHT+A")
        t.run(18)
        t.keys("RIGHT")
        t.run(2)
        f = until(t, "RIGHT+A", hanging, 90)
        h4 = {"ledge": OVERHANG, "pit": pit, "fell_after": fall, "after": f, "at": pos(t)}
        t.keys("none")
        t.run(10)
        t.shot(os.path.join(out, "L-5-hang.png"))
        g = until(t, "UP", lambda: t.read(LAD, 8) == 3, 4)
        t.keys("none")
        g2 = until(t, "none", lambda: t.read(LAD, 8) == 0 and t.read(SW.S_GROUND, 8), 80)
        t.run(30)
        h4["pulled"] = {"started": g, "done_after": g2, "at": pos(t), "standing": t.read(0x03006023, 8) == 0}
        r["overhang"] = h4
        t.shot(os.path.join(out, "L-6-under-overhang.png"))
        want(f is not None and h4["at"][1] == OVERHANG[1] * 64 + 139, "falling beside the overhang he did not catch "
             "the top of block %r: %r", OVERHANG, h4)
        want(g2 is not None and h4["pulled"]["at"][1] == OVERHANG[1] * 64 - 1 and h4["pulled"]["at"][0] // 64 >= 49
             and h4["pulled"]["standing"], "UP did not put him standing under the overhang: %r", h4["pulled"])
        # 5: on to the arena, from above
        log = {"goals": [], "blocks": []}
        w = SW.Walker(t, out, log)
        ok, info = w.go({ARENA}, None, "arena")
        r["arena"] = {"ok": ok, "info": info, "at": pos(t), "room": "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))}
        t.shot(os.path.join(out, "L-5-arena.png"))
        want(ok and r["arena"]["room"] == "0/38", "the walker did not take him from the corridor into the arena: %r",
             r["arena"])
    finally:
        t.close()
    return r


def soma_ledge(check="soma-ledge", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_LEDGE_MUTATE", "")
    img, info = build_image(check, mut, MUT_DEFINES, base)
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["L"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-ledge": soma_ledge}
