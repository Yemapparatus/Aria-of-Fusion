"""HP-word proxy under a statue save and reload (samus-hud unit, source 1). New game in build/test-samus-hud/img-ng;
energy 99 of max 199 in Soma's HP words, flag set; save at a statue (save_survival.aria_statue_save), reset, load
file 1, read the HP words and mailbox. One tracer session < 60 s. RAM values only."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402
from emu_checks import save_survival as SS  # noqa: E402
from t_levelup import st, BOX, HP, HPMAX, OUT  # noqa: E402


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
        t.write(HP, 16, 99)
        t.write(BOX + 6, 8, 57)
        t.write(BOX + 7, 8, 10)
        t.write(BOX + 4, 16, 10)
        t.write(BOX + 1, 8, 1)
        t.write(BOX + 0, 8, 1)
        t.run(5)
        res.append(st(t, "before"))
        r = SS.aria_statue_save(t)
        s = st(t, "after-save")
        s["save"] = r
        res.append(s)
        t.shot(os.path.join(OUT, "save-after.png"))
        t.keys("SELECT")
        t.cmd("reset")
        t.run(30)
        t.keys("none")
        SS.aria_to_title(t)
        res.append({"loaded": SS.aria_load_file1(t)})
        res.append(st(t, "after-load"))
        t.shot(os.path.join(OUT, "save-loaded.png"))
    finally:
        t.close()
    json.dump(res, open(os.path.join(OUT, "save.json"), "w"), indent=1)
    for r in res:
        print(r)


if __name__ == "__main__":
    main()
