#!/usr/bin/env python3
"""samus-castle spike: Aria's petrification, as it happens to its own hero and as it does not to her
(the lead, 2026-11-15: "I also want to get petrification working as well"; and of 2026-11-13, the cockatrice's
attack not paralysing Samus).

Aria keeps the player's state in the player entity's +0x0A (0x020004EE), and 0x0F is its stone state; a word at
0x020131B8 carries a petrify flag of its own (bit 1). Both are read, not assumed: this sets each in turn, for
each hero, and records what the game then does -- where he stands, what his update does with it, how long it
lasts and what ends it -- so that her unit can be given the same.

    python3 tools/spikes/samus-castle/petrify.py [soma|samus|both] [state|flag|both]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lib as L  # noqa: E402

OUT = os.path.join(L.OUT, "petrify")
ROOM = (0, 5)
STATE = L.P0 + 0x0A                        # the player entity's state byte (0x020004EE)
PETRIFY = 0x020131B8                       # Aria's player ability-block bits (DSVEdit: no-clip, no gravity, ...)
STONE_WORD = 0x02013270                    # cvaos: its bit 2 is "the player is stone" -- the hero's update reads
                                           # it to enter state 0x0F (0x0801B414), its state handler
                                           # (sub_08019BB0, the case at 0x0801CC50) leaves the state when it
                                           # clears, and DamagePlayer doubles damage while it is set (0x0802172A)
STONE = 0x0F


def sample(t, samus):
    r = {"state": t.read(STATE, 8), "stone": t.read(STONE_WORD, 16), "flags": t.read(PETRIFY, 32),
         "timers": [t.read(0x02013272, 16), t.read(0x02013274, 16), t.read(0x02013276, 16)],
         "input 1E": t.read(0x0200001E, 16), "anim": t.read(L.P0 + 0x59, 8),
         "f58": t.read(L.P0 + 0x58, 8), "hp": t.read(L.BLK + 0x1E, 16),
         "lock": t.read(0x0200042C, 32), "keys": t.read(0x02000014, 16)}
    if samus:
        r.update({"x": t.read(L.SD + 0x16, 16) / 4.0 - 64, "y": t.read(L.SD + 0x18, 16) / 4.0,
                  "pose": t.read(L.SD + 1, 8), "ground": t.read(L.SD + 0x20, 8)})
    else:
        x, y = L.hero_xy(t)
        r.update({"x": x, "y": y, "pose": t.read(L.P0 + 0x58, 8), "ground": 0})
    return r


MEDUSA_DNA = 57                            # DSVEdit's Medusa Head is enemy type 0x39; its gaze is the petrifier
GEAR = (6, 10)                             # the Clock Tower's gear room carries three of them


def run(hero, what="still", frames=900):
    """Let a Medusa Head reach the hero and watch what Aria does with the player's state."""
    samus = hero == "samus"
    img, _ = L.build("petrify-" + hero, hero)
    s = L.Sess(img, OUT, hero, timeout=90)
    t = s.t
    res = {"hero": hero}
    try:
        if not L.wait_play(t, samus):
            raise SystemExit("never reached play")
        if not L.goto(s, samus, GEAR[0], GEAR[1], 120, 160):
            raise SystemExit("never reached %02d-%02d" % GEAR)
        t.write(0x0201327A, 16, 900)
        if samus:
            L.give_kit(t)
            t.write(L.EQ, 16, 900)
            t.write(L.EQ + 2, 16, 999)
        t.run(40)
        heads = [e["slot"] for e in L.entities(t) if e["kind36"] == MEDUSA_DNA]
        res["medusa heads"] = heads
        rows, hits = [], []
        prev = sample(t, samus)
        mashing, freed = False, None
        keys = ("LEFT", "none", "RIGHT", "none", "A", "none", "B", "none")
        for f in range(frames):
            if what == "mash" and mashing:
                t.cmd("keys " + keys[f % len(keys)])
            else:
                t.cmd("keys none")
            t.run(1)
            t.write(0x0201327A, 16, 900)               # keep the hero alive through the fight
            if samus:
                t.write(L.EQ, 16, 900)
            r = sample(t, samus)
            r["heads"] = [[L.sx(t.read(L.P0 + e * 0x84 + 0x42, 16)) + t.read(L.CAM_X, 16),
                           L.sx(t.read(L.P0 + e * 0x84 + 0x46, 16)) + t.read(L.CAM_Y, 16)] for e in heads]
            if (r["stone"] & 4) != (prev["stone"] & 4):
                hits.append({"frame": f, "stone bit": bool(r["stone"] & 4), "state": r["state"],
                             "at": [r["x"], r["y"]]})
                if (r["stone"] & 4) and what == "mash":
                    mashing, stoned_at = True, f
                elif not (r["stone"] & 4) and mashing and freed is None:
                    freed = f - stoned_at
            rows.append(r)
            prev = r
        res["around the first stone bit"] = []
        for i, r in enumerate(rows):
            if r["stone"] & 4:
                res["around the first stone bit"] = [{k: q[k] for k in
                                                      ("state", "stone", "timers", "input 1E", "x", "y")}
                                                     for q in rows[max(0, i - 2):i + 6]]
                break
        res["state changes"] = hits[:40]
        res["frames of mashing to break out"] = freed
        res["states seen"] = sorted({r["state"] for r in rows})
        res["frames in the stone state"] = sum(1 for r in rows if r["state"] == STONE)
        res["frames with the stone bit"] = sum(1 for r in rows if r["stone"] & 4)
        res["every 30"] = rows[::30]
        s.shot(hero)
        print("  %-5s %-5s heads %s, states %s, %d of %d frames in state 0x0F, %d with the stone bit, broke "
              "out after %s; changes %s"
              % (hero, what, heads, res["states seen"], res["frames in the stone state"], frames,
                 res["frames with the stone bit"], freed, [(h["frame"], h["stone bit"]) for h in hits[:10]]))
    finally:
        s.close()
    return res


def main():
    os.makedirs(OUT, exist_ok=True)
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    what = sys.argv[2] if len(sys.argv) > 2 else "still"
    out = {}
    for hero in (("soma", "samus") if which == "both" else (which,)):
        out[hero] = run(hero, what)
    with open(os.path.join(OUT, "petrify.json"), "w") as f:
        json.dump(out, f, indent=1, default=str)
    print("->", os.path.join(OUT, "petrify.json"))


if __name__ == "__main__":
    main()
