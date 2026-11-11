"""HP-word proxy under a level-up (samus-hud unit, source 1). New game in build/test-samus-hud/img-ng (Aria unit,
samus-hud, no cold-boot arrival); energy 199/199 put in Soma's HP words, experience poked to 50000, walk right
attacking until a kill. Records HP words, level and the HUD digits. One tracer session < 60 s. RAM values only."""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402
from emu_checks import save_survival as SS  # noqa: E402
from t_hud import oam_digits  # noqa: E402

OUT = os.path.join(ROOT, "build", "test-samus-hud")
BOX, EXP, LVL, HP, HPMAX = 0x0203FF00, 0x0201328C, 0x02013279, 0x0201327A, 0x0201327E


def st(t, tag):
    d, _ = oam_digits(t)
    return {"tag": tag, "frame": t.frame(), "lvl": t.read(LVL, 8), "hp": t.read(HP, 16), "hpmax": t.read(HPMAX, 16),
            "exp": t.read(EXP), "box": t.mem(BOX, 8).hex(), "digits": d}


def main():
    res = []
    t = T.Tracer(os.path.join(OUT, "img-ng", "combined.gba"), os.path.join(OUT, "scratch"), timeout=58)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.keys("SELECT")
        t.cmd("reset")
        t.run(30)
        t.keys("none")
        SS.aria_to_title(t)
        SS.aria_new_game(t)
        t.write(HPMAX, 16, 199)
        t.write(HP, 16, 199)
        t.write(EXP, 32, 50000)
        t.write(BOX + 6, 8, 57)
        t.write(BOX + 7, 8, 10)
        t.write(BOX + 4, 16, 10)
        t.write(BOX + 1, 8, 1)
        t.write(BOX + 0, 8, 1)
        t.run(5)
        res.append(st(t, "before"))
        for i in range(900):
            t.keys("RIGHT+B" if (i > 200 and i % 12 == 0) else "RIGHT")
            t.run(4)
            if t.read(EXP) != 50000:
                break
        t.keys("none")
        res.append(st(t, "kill"))
        t.run(120)
        res.append(st(t, "after120"))
        t.shot(os.path.join(OUT, "levelup-after.png"))
    finally:
        t.close()
    json.dump(res, open(os.path.join(OUT, "levelup.json"), "w"), indent=1)
    for r in res:
        print(r)


if __name__ == "__main__":
    main()
