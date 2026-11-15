#!/usr/bin/env python3
"""samus-castle spike: Aria's spikes while she is in one of Fusion's damaging poses (m5 section 32).

The lead, 2026-11-15: "Spikes behave a little weird, sometimes they don't damage if entering while spinning it
seems?". weapons.c holds Aria's invulnerability counter of the player (slot 0 +0x1E) up to 2 on every frame she
is Screw Attacking, shinesparking or boosting, so that Aria's DamagePlayer does not take her contact with an
enemy -- and samus.c hands the spike's hit to that same DamagePlayer. This stands her on the Clock Tower's spike
floor in each of those states and counts what she loses.

    python3 tools/spikes/samus-castle/spikespin.py [NAME=VALUE ...]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lib as L  # noqa: E402

ROOM = (6, 9)                       # the Clock Tower's spike corridor is room index 159; by sector/room below
ROOM_INDEX = 159
OUT = os.path.join(L.OUT, "spikespin")
SPIKE_HITS, SPIKE_TIMER = 0x0203F628, 0x0203F630
SPIKE_SEEN, SPIKE_BELOW, HAZ = 0x0203F631, 0x0203F632, 0x0203F633
ARIA_HP = 0x0201327A
AT = (120, 143)


def goto_index(s, index, x, y):
    """The room by its index in Aria's own room list, as samus_spikes does."""
    from emu_checks import _common as C
    t = s.t
    hdr = t.read(C.layout.load().to_combined("aria", 0x0850E9AC) + index * 4)
    t.write(C.A_ROOM, 32, 0)
    t.write(0x020003F8, 32, hdr)
    t.write(0x020003FC, 32, 0)
    t.write(0x02000400, 32, x | (y << 16))
    t.write(C.A_MENU + 1, 8, 0)
    t.write(C.A_MENU, 8, 8)
    ok = t.until(600, C.A_ROOM, 32, "==", hdr)[0]
    for _ in range(200):
        t.run(2)
        if t.read(C.A_MENU, 8) == 1:
            break
    t.run(30)
    return ok


def sample(t):
    return {"x": t.read(L.SD + 0x16, 16) / 4.0 - 64, "y": t.read(L.SD + 0x18, 16) / 4.0,
            "pose": t.read(L.SD + 1, 8), "ground": t.read(L.SD + 0x20, 8),
            "energy": t.read(L.EQ, 16), "hits": t.read(SPIKE_HITS, 32), "timer": t.read(SPIKE_TIMER, 8),
            "inv": t.read(L.P0 + 0x1E, 8), "boost": t.read(L.SD + 6, 8),
            "cells": [t.read(SPIKE_SEEN, 8), t.read(SPIKE_BELOW, 8)], "haz": t.read(HAZ, 8)}


def run(s, tag, seq, at=AT, frames=130):
    t = s.t
    t.write(ARIA_HP, 16, 900)
    t.write(L.EQ, 16, 999)
    t.write(L.EQ + 2, 16, 999)
    for _ in range(4):
        t.write(L.SD + 0x16, 16, (at[0] + 64) * 4)
        t.write(L.SD + 0x18, 16, at[1] * 4)
        t.write(L.SD + 0x1C, 16, 0)
        t.run(1)
    t.write(SPIKE_HITS, 32, 0)
    t.write(SPIKE_TIMER, 8, 0)
    rows = []
    i = 0
    for key, n in seq:
        t.keys(key)
        for _ in range(n):
            t.run(1)
            r = sample(t)
            r["key"] = key
            rows.append(r)
            i += 1
            if i >= frames:
                break
    t.keys("none")
    return {"tag": tag, "frames": rows, "hits": rows[-1]["hits"],
            "lost": rows[0]["energy"] - rows[-1]["energy"],
            "poses": sorted({r["pose"] for r in rows}),
            "every 10": [(r["pose"], r["energy"], r["hits"], r["inv"], r["cells"]) for r in rows[::10]]}


def haz(c):
    return (c & 0xC4) == 4 and ((c >> 4) & 3) <= 1


def forced(s, seq, frames=200):
    """A spike hit that falls due while she is in a damaging pose: the timer is zeroed the moment she is over a
    hazard cell in pose 30 or 36 (or boosting), which is what a player meets by chance."""
    t = s.t
    t.write(ARIA_HP, 16, 900)
    t.write(L.EQ, 16, 999)
    t.write(L.EQ + 2, 16, 999)
    for _ in range(4):
        t.write(L.SD + 0x16, 16, (AT[0] + 64) * 4)
        t.write(L.SD + 0x18, 16, AT[1] * 4)
        t.write(L.SD + 0x1C, 16, 0)
        t.run(1)
    t.write(SPIKE_HITS, 32, 0)
    t.write(SPIKE_TIMER, 8, 0)
    rows, tries = [], []
    i = 0
    for key, n in seq:
        t.keys(key)
        for _ in range(n):
            t.run(1)
            r = sample(t)
            r["key"] = key
            rows.append(r)
            if (r["pose"] in (30, 36) or r["boost"]) and any(haz(c) for c in r["cells"]):
                if r["timer"]:
                    t.write(SPIKE_TIMER, 8, 0)         # a hit is due now, in this state
                    tries.append({"at": i, "pose": r["pose"], "energy": r["energy"], "hits": r["hits"],
                                  "inv": r["inv"], "cells": r["cells"]})
            i += 1
            if i >= frames:
                break
    t.keys("none")
    t.run(10)
    end = sample(t)
    return {"frames": len(rows), "tries": tries[:20], "hits": end["hits"], "lost": rows[0]["energy"] - end["energy"],
            "poses when a hit was made due": sorted({x["pose"] for x in tries}),
            "every 10": [(r["pose"], r["energy"], r["hits"], r["inv"], r["timer"], r["cells"]) for r in rows[::10]]}


def main():
    os.makedirs(OUT, exist_ok=True)
    defs = {}
    for a in sys.argv[1:]:
        k, _, v = a.partition("=")
        if "=" in a:
            defs[k] = int(v, 0) if v else 1
    tag = "-".join("%s%s" % (k, v) for k, v in defs.items()) or "plain"
    img, _ = L.build("spikespin-" + tag, "samus", defines=defs or None)
    s = L.Sess(img, OUT, tag)
    res = {"defines": defs}
    try:
        if not L.wait_play(s.t, True):
            raise SystemExit("never reached play")
        if not goto_index(s, ROOM_INDEX, *AT):
            raise SystemExit("never reached room %d" % ROOM_INDEX)
        L.give_kit(s.t)
        s.t.run(20)
        res["stand"] = run(s, "stand", [("none", 130)])
        res["walk"] = run(s, "walk", [("RIGHT", 130)])
        res["spin"] = run(s, "spin", [("RIGHT", 6), ("RIGHT+A", 20), ("RIGHT", 20)] * 4)
        res["boost"] = run(s, "boost", [("RIGHT", 130)], at=(60, 143))
        res["forced"] = forced(s, [("RIGHT", 6), ("RIGHT+A", 24), ("RIGHT", 10)] * 8)
        s.shot("after")
    finally:
        s.close()
    with open(os.path.join(OUT, "%s.json" % tag), "w") as f:
        json.dump(res, f, indent=1, default=str)
    f = res.get("forced") or {}
    print("forced hits %s lost %s  poses when due %s  tries %d" % (f.get("hits"), f.get("lost"),
          f.get("poses when a hit was made due"), len(f.get("tries") or [])))
    for x in (f.get("tries") or [])[:10]:
        print("     at %3d pose %2d energy %4d hits %d inv %d cells %s" % (x["at"], x["pose"], x["energy"],
                                                                           x["hits"], x["inv"], x["cells"]))
    for k in ("stand", "walk", "spin", "boost"):
        r = res.get(k) or {}
        print("%-6s hits %-3s lost %-5s poses %s" % (k, r.get("hits"), r.get("lost"), r.get("poses")))
        for row in (r.get("every 10") or []):
            print("     pose %02X energy %4d hits %d inv %d cells %s" % (row[0], row[1], row[2], row[3], row[4]))
    print("->", os.path.join(OUT, "%s.json" % tag))


if __name__ == "__main__":
    main()
