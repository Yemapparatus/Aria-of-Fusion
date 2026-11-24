"""Lane PA (docs/design/m15-playtest-castle.md 2.1): many quick Screw Attack kills on a randomizer's image. The lead
(2026-11-23): "Arc Demon causes a crash when killed with Screw Attack" and "Many Screw Attack multi hit kills in the
castle causing crashes".

samus-screw-spree   lane D's seed image (tools/emu_checks/drops.py seed_build: the one item pool, the hero units, both
                    pickup tables, the bare MARS base) with seed 1 of the generator written into its seed tables, as
                    `python3 -m tools.rando patch` composes it. One tracer session: New as Soma, 00-14's statue, Swap;
                    her Screw Attack and Space Jump, 900 energy, Aria's luck at its top (0x020131F8: her kills roll
                    their drops through lane D's code far more often). Then 04-00 (an Arc Demon), 07-25 (another),
                    08-09 (the Arena's crowd) and 00-03 (the zombies that keep coming), each by Aria's room request
                    with the camera on the spot, 300 frames each of space-jumping Screw Attacks across the room.
Judged: the castle never stops (no 60 frames in a row with Aria's frame counter standing still; at least a third of
the frames counted in each room); both Arc Demons die; at least 10 contact hits and 4 drop rolls (kills) in all; her IWRAM code
(combined.json units.samus.iwram) reads as the image's copy at the end; no frame breaks adventure_play's rules.
Breakage (AOF_SPREE_MUTATE=castle-drop: SOMA_MUT_CHG_DROP_CASTLE, the Soma unit's charge drop in the castle again):
the castle stops.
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
ROOMS = (("04-00", 4, 0, 170, 120), ("07-25", 7, 25, 100, 100), ("08-09", 8, 9, 100, 100), ("00-03", 0, 3, 60, 159))
FRAMES = 300
MUTATIONS = {"castle-drop": {"SOMA_MUT_CHG_DROP_CASTLE": 1}}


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
            a0 = last = t.read(A_FRAME, 32)
            still = worst = 0
            for k in range(FRAMES):
                p.keys(("RIGHT" if (k // 150) % 2 == 0 else "LEFT") + ("+A" if k % 12 < 6 else ""))
                p.run(1)
                a = t.read(A_FRAME, 32)
                still = still + 1 if a == last else 0
                worst = max(worst, still)
                last = a
                if still >= 60:
                    break
            p.keys("none")
            p.run(30)
            row.update({"aria_frames": (t.read(A_FRAME, 32) - a0) & 0xFFFFFFFF, "longest_still": worst,
                        "arcs_after": arcs(t)})
            res["rooms"].append(row)
            t.shot(os.path.join(out, name + ".png"))
            want(worst < 60 and row["aria_frames"] * 3 >= FRAMES, "%s: the castle stopped (%d frames standing; %d of "
                 "Aria's in %d)", name, worst, row["aria_frames"], FRAMES)
            if worst >= 60:
                break
            if row["arcs"]:
                want(row["arcs_after"] == 0, "%s: the Arc Demon did not die to her Screw Attack", name)
        res["contact_hits"] = t.read(CONTACT_HITS, 32) - h0
        res["rolls"] = t.read(ROLLS, 16) - r0
        want(res["contact_hits"] >= 10 and res["rolls"] >= 4, "too few kills: %d contact hits, %d drop rolls",
             res["contact_hits"], res["rolls"])
        want(sum(1 for r in res["rooms"] if r["arcs"]) == 2, "not two Arc Demons met: %r", res["rooms"])
        res["iwram_intact"] = t.mem(iw0, iw1 - iw0) == t.mem(load, iw1 - iw0)
        want(res["iwram_intact"], "her IWRAM code (0x%08X-0x%08X) is not the image's copy", iw0, iw1)
    finally:
        r = s.close()
        res["session"] = {k: r[k] for k in ("frames", "violations", "ownership")}
    res["problems"] = P
    return not P, res


CHECKS = {"samus-screw-spree": screw_spree}
