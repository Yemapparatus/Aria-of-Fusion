#!/usr/bin/env python3
"""Lane S, round 6 (docs/design/m12-sax-soma.md 14.1): Aria's own petrified player, measured before the mirror's
Catoblepas freezes Soma (the lead, 2026-11-20: "Freeze Soma"; Reading: as Aria holds the player when petrified, freed by
wiggling).

Read first (cvaos code_080211F0.c): a hit with the stone element sets his ailments' bit 2 (player block +0x14) and the
stone count (+0x1A) to the table's 15 (0x080E1338 [2]: 15, song 177), with song 0x198; each frame while the count is
not 0, every newly pressed key of A, B, the four directions takes 1 off (sub_08021994), song 0xB0 on an odd count, and
at 0 he is free (song 0xAF, four pieces); a hit on him while petrified costs twice (sub_08021654).

Here: the soma-combat lab's image (Aria's side), New as Soma, the hand-over to the room of arrival 0x8001, a step LEFT,
then his ailment set as the hit sets it (bit 2 and the count 15) and his state as the hurt path sets it (+0x0A 15, flags
+0x10 | 0x80; STATE15=0 leaves it), and a key script; per frame his place, speeds, state,
animation, flags and the count. Writes build/soma-combat/stone-player-<tag>/rows.json.

    python3 tools/spikes/sax-soma/aria_stone.py TAG [KEYS]     # KEYS as "RIGHT:30,A:1,none:3,..." (default below)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

AIL, STONE_N = L.ARIA_PLAYER + 0x14, L.ARIA_PLAYER + 0x1A
DEFAULT = "none:10,RIGHT:30,A:20,none:10" + ",RIGHT:2,none:2" * 6 + ",A:2,none:2" * 6 + ",LEFT+A:2,none:2" * 3 \
          + ",RIGHT:30,none:10"


def main(tag, keys=DEFAULT):
    lab = L.Lab("stone-player-" + tag, None, variant="lab-spear")
    t = lab.t
    rows = []
    try:
        lab.new_soma()
        lab.aria_goto(0x8001)
        t.keys("LEFT")
        t.run(40)
        t.keys("none")
        t.run(30)
        t.write(AIL, 16, t.read(AIL, 16) | 4)
        t.write(STONE_N, 16, 15)
        if os.environ.get("STATE15", "1") == "1":
            # the hurt path's (code_08014548.s 0x0801B414, read): petrified, his state +0x0A = 15 and flags +0x10 | 0x80
            t.write(L.ENT + 0x0A, 8, 15)
            t.write(L.ENT + 0x10, 32, t.read(L.ENT + 0x10, 32) | 0x80)
        f = 0
        for st in keys.split(","):
            k, n = st.split(":")
            t.keys(k)
            for _ in range(int(n)):
                t.run(1)
                r = lab.aria_row()
                e = bytes.fromhex(r["e"])
                rows.append({"f": f, "keys": k, "x": r["x"], "y": r["y"], "vx": r["vx"], "vy": r["vy"],
                             "anim": r["anim"], "state": r["state"], "flags": int.from_bytes(e[0x10:0x14], "little"),
                             "ail": t.read(AIL, 16), "n": t.read(STONE_N, 16)})
                f += 1
        t.keys("none")
    finally:
        lab.close()
    os.makedirs(lab.out, exist_ok=True)
    with open(os.path.join(lab.out, "rows.json"), "w") as fo:
        json.dump(rows, fo, indent=0)
    last = None
    for r in rows:
        sig = (r["keys"], r["n"], r["ail"] & 4, r["state"], r["anim"], r["x"] != (last or {}).get("x"))
        if last is None or sig != last["sig"]:
            print(r["f"], r["keys"], "n", r["n"], "stone", bool(r["ail"] & 4), "state", r["state"], "anim", r["anim"],
                  "x", r["x"], "y", r["y"], "vx", r["vx"])
        r["sig"] = sig
        last = r


if __name__ == "__main__":
    main(*sys.argv[1:])
