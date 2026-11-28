#!/usr/bin/env python3
"""Spike (lane H of batch 17): can a real sound of Samus's hold Aria's music player 1 above Hammer's priority (50)
when his talk starts, so that his song 0x1E is refused? The ship-garden image, New at the landing as Samus, Save,
hero_sound's kit (screw attack, bombs, morph ball); from x START to his right, KEYS (a list of KEY:FRAMES), then UP
(and held keys, if UP_WITH) on each of the frames listed by UP_AT; per frame his scene's state, player 1's sound and
priority, her place.

    python3 tools/spikes/hammer-music/refuse.py OUT_DIR START KEYS UP_AT [UP_WITH]
    e.g.  refuse.py build/h-music/refuse 110 "LEFT+A:12" 6 LEFT+A
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
from emu_checks import _common as C  # noqa: E402
from emu_checks import hammer_garden as HG  # noqa: E402
from emu_checks import hero_sound as HS  # noqa: E402
from emu_checks import ship_garden as G  # noqa: E402

import p1_survey as PS  # noqa: E402


def main(argv):
    out, start, keys, up_at = argv[0], int(argv[1]), argv[2], [int(x) for x in argv[3].split(",")]
    up_with = argv[4] if len(argv) > 4 else ""
    C.set_out(out)
    tb = HS.Tables()
    R = G.Run("refuse-samus", "samus")
    t = R.start()
    rows = []
    try:
        R.landing()
        R.answer("save")
        R.p.run(90)
        for i, v in enumerate(HS.KIT):
            t.write(HS.SB + (HS.F_EQUIP - 0x03000000) + i, 8, v)
        for _ in range(300):                    # to x START
            x = G.sx(t.read(G.PX, 16))
            if abs(x - start) <= 2:
                break
            t.keys("LEFT" if x > start else "RIGHT")
            R.p.run(1)
        t.keys("RIGHT")                         # face left: a tap the other way is not needed, she walked left
        t.keys("none")
        R.p.run(20)
        slot = HG.hammers(t)[0][0]
        seq = []
        for k in keys.split(","):
            kk, n = k.split(":")
            seq += [kk] * int(n)
        for i in range(max(len(seq), max(up_at) + 1) + 200):
            k = seq[i] if i < len(seq) else "none"
            if i in up_at:
                k = "+".join(x for x in ("UP", up_with) if x)
            t.keys(k)
            R.p.run(1)
            s, pr, busy = PS.p1(t, tb)
            rows.append({"i": i, "k": k, "ham": t.read(0x020004E4 + slot * 0x84 + 0xA, 8), "p1": s, "prio": pr,
                         "busy": busy, "x": G.sx(t.read(G.PX, 16)), "y": G.sx(t.read(G.PY, 16)),
                         "cur": t.read(0x02000090, 16)})
        t.keys("none")
    finally:
        t.close()
    last = None
    for r in rows:
        k = (r["k"], r["ham"], r["p1"], r["busy"], r["cur"])
        if k != last:
            print(json.dumps(r))
            last = k


if __name__ == "__main__":
    main(sys.argv[1:])
