"""Lane PA (docs/design/m15-playtest-castle.md 2.1): many quick Screw Attack kills on a randomizer's image. The lead
(2026-11-23): "Arc Demon causes a crash when killed with Screw Attack" and "Many Screw Attack multi hit kills in the
castle causing crashes".

samus-screw-spree   lane D's seed image (tools/emu_checks/drops.py seed_build: the one item pool, the hero units, both
                    pickup tables, the bare MARS base) with seed 1 of the generator written into its seed tables, as
                    `python3 -m tools.rando patch` composes it. One tracer session: New as Soma, 00-14's statue, Swap;
                    her Screw Attack and Space Jump, 900 energy, Aria's luck at its top (0x020131F8: her kills roll
                    their drops through lane D's code far more often). Then 00-03 (zombies that keep coming), 04-00
                    (an Arc Demon and its orbs), 07-19 (Medusa Heads, Mermen), 10-05 (Fish Heads' pillars of parts,
                    Harpies), 07-25 (another Arc Demon) and 08-09 (the Arena's crowd), each by Aria's room request
                    with the camera on the spot, 250 frames each of space-jumping Screw Attacks across the room.
In 00-03 and 08-09 every enemy with HP is left 1 HP every 4 frames, so that her Screw Attack kills one after another.
Judged: no entity loses HP while its HP is already below 0 (a dying one; every slot, every frame, the same entity before
and after); the castle never stops (no 60 frames in a row with Aria's frame counter standing still; at least a third of
the frames counted in each room); at least two Arc Demons met and one killed; at least 10 contact hits and 4 drop rolls (kills) in all; her IWRAM code
(combined.json units.samus.iwram) reads as the image's copy at the end; no frame breaks adventure_play's rules.
Breakages (AOF_SPREE_MUTATE): castle-drop (SOMA_MUT_CHG_DROP_CASTLE, the Soma unit's charge drop in the castle again):
her IWRAM code is not the image's copy; hit-dying (SM_MUT_HIT_DYING, a dying entity and a part of a dying body reachable again):
the 07-25 Arc Demon loses HP at -70 (to -184, through its orbs): hits on dying
entities.
"""
import copy
import json
import os

from . import _common as C
from . import drops as D
from . import statue_twice as ST
from . import swap_statue as S
from .adventure_play import Session, choose, launch, wait_screen
from .crossing_progress import aria_room_request

import sram_trace as T  # noqa: E402

SB = 0x02035800
EQ = SB + 0x1310
A_FRAME = 0x02000000
ENT = 0x020004E4
LUCK = 0x020131F8
CONTACT_HITS = 0x0203DD14          # weapons.c W32(0x14)
ROLLS = 0x0203DCF4                 # drops.c +0x34 u16: rolls run
ARC_DEMON = 0x48
LAST_HIT = 0x0203B047               # samus.c CTL+0x47: the slot her pass hit last
# Enemies whose deaths differ: the zombies that keep coming (00-03), an Arc Demon with its orbs (04-00, 07-25), the
# Medusa Heads that fly and the Mermen (07-19), the Fish Heads' pillars of parts and the Harpies (10-05), the Arena's
# crowd (08-09).
ROOMS = (("00-03", 0, 3, 60, 159), ("04-00", 4, 0, 170, 120), ("07-19", 7, 19, 100, 500), ("10-05", 10, 5, 100, 100),
         ("07-25", 7, 25, 100, 100), ("08-09", 8, 9, 100, 100))
FRAMES = 250
QUICK = ("00-03", "08-09")                # rooms where every enemy is left 1 HP every 4 frames: many quick kills
MUTATIONS = {"castle-drop": {"SOMA_MUT_CHG_DROP_CASTLE": 1}, "hit-dying": {"SM_MUT_HIT_DYING": 1}}


def _mutation():
    m = os.environ.get("AOF_SPREE_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_SPREE_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def image(out):
    import rando.gen.core as core
    import rando.gen.data as gdata
    spec = copy.deepcopy(core.generate({}, 1, gdata.load_dir()).spec)
    path = os.path.join(out, "seedspec.json")
    with open(path, "w") as f:
        json.dump(spec, f, indent=1)
    m = _mutation()
    return D.seed_build("screw-spree" + ("-mut-" + m if m else ""), path, dict(MUTATIONS[m]) if m else None)


def arcs(t):
    return sum(1 for i in range(0x1B, 0xD0) if t.read(ENT + 0x84 * i, 32) and t.read(ENT + 0x84 * i + 0x36, 8)
               == ARC_DEMON and ST._sx(t.read(ENT + 0x84 * i + 0x34, 16)) > 0)


def screw_spree():
    out = C.out_dir("samus-screw-spree")
    P, res = [], {"mutation": _mutation(), "rooms": []}
    img, info = image(out)
    iw = info["units"]["samus"]["iwram"]
    iw0, iw1, load = int(iw["start"], 16), int(iw["end"], 16), int(iw["load"], 16)

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "New as Soma", P)
        p.aria_ctl(300)
        ptr = aria_room_request(t, 0, 14, 0x60, 0x80)
        p.until(lambda r: r["a_room"] == ptr, 600)
        p.aria_ctl(1200)
        p.run(30)
        ST.walk_to_statue(p)
        d = S.open_dialogue(p)
        want(d["ours"], "the statue's dialogue did not open for the swap: %r", d)
        S.swap(p, "Soma -> Samus", P)
        p.run(30)
        h0, r0 = t.read(CONTACT_HITS, 32), t.read(ROLLS, 16)
        for name, sec, rm, x, y in ROOMS:
            t.write(EQ + 0x0C, 8, t.read(EQ + 0x0C, 8) | 0x0C)    # her Screw Attack and Space Jump
            t.write(EQ + 2, 16, 900)
            t.write(EQ, 16, 900)
            t.write(LUCK, 16, 0x7FFF)
            cy = max(0, y - 100)
            aria_room_request(t, sec, rm, x, y - cy)
            t.write(0x020003FC, 32, cy << 16)
            p.run(30)
            p.aria_ctl(600)
            p.run(30)
            row = {"room": name, "arcs": arcs(t)}
            quick = name in QUICK
            a0 = last = t.read(A_FRAME, 32)
            still = worst = 0
            dying_hits = []
            for k in range(FRAMES):
                p.keys(("RIGHT" if (k // 150) % 2 == 0 else "LEFT") + ("+A" if k % 12 < 6 else ""))
                if quick and k % 4 == 0:                       # the quick kills: whatever has HP is left 1 of it
                    for sl in range(0x1B, 0xD0):
                        o = ENT + 0x84 * sl
                        if t.read(o, 32) and 1 < ST._sx(t.read(o + 0x34, 16)) < 2000:
                            t.write(o + 0x34, 16, 1)
                d0 = t.mem(ENT, 0x84 * 0xD0)                   # every slot before the frame
                p.run(1)
                d1 = t.mem(ENT, 0x84 * 0xD0)
                for sl in range(0x1B, 0xD0):
                    o = 0x84 * sl
                    v0 = int.from_bytes(d0[o + 0x34:o + 0x36], "little", signed=True)
                    if v0 < 0 and d0[o:o + 4] == d1[o:o + 4] and d0[o + 0x36] == d1[o + 0x36]:
                        v1 = int.from_bytes(d1[o + 0x34:o + 0x36], "little", signed=True)
                        if v1 < v0:                            # it lost HP while it was already dying
                            dying_hits.append({"frame": k, "slot": sl, "id": d0[o + 0x36], "hp": [v0, v1]})
                a = t.read(A_FRAME, 32)
                still = still + 1 if a == last else 0
                worst = max(worst, still)
                last = a
                if still >= 60:
                    break
            p.keys("none")
            p.run(30)
            row.update({"aria_frames": (t.read(A_FRAME, 32) - a0) & 0xFFFFFFFF, "longest_still": worst,
                        "arcs_after": arcs(t), "dying_hits": dying_hits[:5], "n_dying_hits": len(dying_hits)})
            want(not dying_hits, "%s: %d hits of hers on an entity whose HP was already below 0: %r", name,
                 len(dying_hits), dying_hits[:3])
            res["rooms"].append(row)
            t.shot(os.path.join(out, name + ".png"))
            want(worst < 60 and row["aria_frames"] * 3 >= FRAMES, "%s: the castle stopped (%d frames standing; %d of "
                 "Aria's in %d)", name, worst, row["aria_frames"], FRAMES)
            if worst >= 60:
                break
        res["contact_hits"] = t.read(CONTACT_HITS, 32) - h0
        res["rolls"] = t.read(ROLLS, 16) - r0
        want(res["contact_hits"] >= 10 and res["rolls"] >= 4, "too few kills: %d contact hits, %d drop rolls",
             res["contact_hits"], res["rolls"])
        met = [r for r in res["rooms"] if r["arcs"]]
        want(len(met) >= 2 and any(not r["arcs_after"] for r in met),
             "not two Arc Demons met, or none killed by her Screw Attack: %r", res["rooms"])
        res["iwram_intact"] = t.mem(iw0, iw1 - iw0) == t.mem(load, iw1 - iw0)
        want(res["iwram_intact"], "her IWRAM code (0x%08X-0x%08X) is not the image's copy", iw0, iw1)
    finally:
        r = s.close()
        res["session"] = {k: r[k] for k in ("frames", "violations", "ownership")}
    res["problems"] = P
    return not P, res


SHOT_HITS = 0x0203DD1C             # weapons.c W32(0x1C): her shot hits


def skull_bones():
    """samus-skull-bones (the lead, 2026-11-24: "Creaking Skull's head is still shootable after death"; m15 2.3): the
    demo image (what `make demo` builds); New as Soma, 00-14's statue, Swap; Aria's room request into 00-10 at x 60, 240
    frames for the fight to start, the skull's body (enemy 0x21 with HP) left 1 HP, then B tapped at it for 400 frames.
    Judged: the body dies to her shots, and none of her shots hits anything after that (measured before the fix: one
    of the bones the body leaves, HP 0 with a handler and +0x1C on the body's emptied slot, took 15 shots).
    Breakage AOF_SPREE_MUTATE=hit-dying (SM_MUT_HIT_DYING): the bone takes her shots again."""
    out = C.out_dir("samus-skull-bones")
    P, res = [], {"mutation": _mutation(), "after": []}
    m = res["mutation"]
    if m:
        img, info = C.build_variant("skull-bones-mut-" + m, units="all", front_end=True, hero_screen=True,
                                    hero_units=True, links=ST.W.LINKS, defines=dict(MUTATIONS[m]), **ST.W.starts())
    else:
        img, info = ST.heroes_image()
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "New as Soma", P)
        p.aria_ctl(300)
        ptr = aria_room_request(t, 0, 14, 0x60, 0x80)
        p.until(lambda r: r["a_room"] == ptr, 600)
        p.aria_ctl(1200)
        p.run(30)
        ST.walk_to_statue(p)
        S.open_dialogue(p)
        S.swap(p, "Soma -> Samus", P)
        p.run(30)
        aria_room_request(t, 0, 10, 60, 150)
        p.run(240)
        body = next((i for i in range(0x1B, 0xD0) if t.read(ENT + 0x84 * i, 32) and t.read(ENT + 0x84 * i + 0x36, 8)
                     == 0x21 and ST._sx(t.read(ENT + 0x84 * i + 0x34, 16)) > 0), None)
        res["body"] = body
        if body is not None:
            t.write(ENT + 0x84 * body + 0x34, 16, 1)
            dead, h0 = None, t.read(SHOT_HITS, 32)
            for k in range(400):
                t.keys("RIGHT+B" if k % 12 < 2 else "RIGHT" if k < 6 else "none")
                p.run(1)
                if dead is None and ST._sx(t.read(ENT + 0x84 * body + 0x34, 16)) <= 0:
                    dead = k
                h1 = t.read(SHOT_HITS, 32)
                if h1 != h0 and dead is not None and k > dead:
                    sl = t.read(LAST_HIT, 8)
                    res["after"].append({"frame": k, "slot": sl, "id": t.read(ENT + 0x84 * sl + 0x36, 8)})
                h0 = h1
            res["dead_at"] = dead
    finally:
        r = s.close()
        res["session"] = {k: r[k] for k in ("frames", "violations", "ownership")}
    if res.get("body") is None:
        P.append("no Creaking Skull in 00-10")
    elif res.get("dead_at") is None:
        P.append("the Creaking Skull did not die to her shots")
    if res["after"]:
        P.append("%d shots of hers hit something after the skull died: %r" % (len(res["after"]), res["after"][:3]))
    res["problems"] = P
    return not P, res


CHECKS = {"samus-screw-spree": screw_spree, "samus-skull-bones": skull_bones}
