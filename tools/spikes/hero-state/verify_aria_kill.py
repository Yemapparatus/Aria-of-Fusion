"""Independent run-time check of docs/design/port-hero-state.md (Aria side, part 2). One tracer session (< 60 s).

New game, Soma's experience poked high (so the next kill levels up), then walk right attacking until the experience
word changes (an enemy kill). Diffs Soma's player block and the world pieces across the kill and the following
second (level-up, possible soul or drop). Output: build/verify-hero-state/aria_kill.json.
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import sram_trace as T  # noqa: E402
from emu_checks import save_survival as SS  # noqa: E402
from verify_aria_block import grab, diff, BLOCK, BLEN, WORLD, WLEN, OUT  # noqa: E402

EXP, LVL = 0x0201328C, 0x02013279


def main():
    img = os.path.join(OUT, "img-aria", "combined.gba")
    res = {}
    t = T.Tracer(img, os.path.join(OUT, "tmp"))
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.keys("SELECT")
        t.cmd("reset")
        t.run(30)
        t.keys("none")
        res["title"] = SS.aria_to_title(t)
        res["control"] = SS.aria_new_game(t)
        t.write(EXP, 32, 50000)
        t.run(2)
        a = (grab(t, BLOCK, BLEN), grab(t, WORLD, WLEN))
        res["level_before"] = t.read(LVL, 8)
        kills = 0
        for i in range(900):
            t.keys("RIGHT+B" if (i > 200 and i % 12 == 0) else "RIGHT")
            t.run(4)
            if t.read(0x0201327A, 16) < 15:
                t.write(0x0201327A, 16, 40)
            if t.read(EXP, 32) != 50000:
                kills = 1
                break
        t.keys("none")
        t.run(90)
        res["kill"] = kills
        res["level_after"] = t.read(LVL, 8)
        b = (grab(t, BLOCK, BLEN), grab(t, WORLD, WLEN))
        res["block_diff"] = diff(a[0], b[0], BLOCK)
        res["world_diff"] = diff(a[1], b[1], WORLD)
    finally:
        t.close()
    with open(os.path.join(OUT, "aria_kill.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
