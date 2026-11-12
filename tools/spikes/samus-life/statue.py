#!/usr/bin/env python3
"""Scratch: a statue save as Samus right after a crossing into 00-00 (docs/design/m4-samus-life.md): does the save
happen, what are her figures after it. Arguments: frames to wait before the room request; 1 to give her missiles."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import aria_save as AS  # noqa: E402
from emu_checks.samus_in_aria import EQ, LOOP_TARGET, _image, choose, unit_symbol, wait_her  # noqa: E402
from emu_checks.save_survival import aria_statue_save  # noqa: E402
import sram_trace as T  # noqa: E402


def main():
    wait, mis = int(sys.argv[1]), int(sys.argv[2])
    out = os.path.join(ROOT, "build", "samus-life", "statue")
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(ROOT, "build", "samus-life", "work"))
    img, info = _image(None, "samus-life-probe")
    upd = unit_symbol(info, "samus", "sm_update")
    S = C.savelayout.load()
    t = T.Tracer(img, os.path.join(out, "tmp"))
    try:
        t.sram_load(bytes([0xFF]) * S.chip_size)
        t.cmd("reset")
        choose(t, 0)
        wait_her(t, upd)
        AS.walk_out(t, LOOP_TARGET)
        wait_her(t, upd)
        if mis:
            t.write(EQ + 4, 16, 2)
            t.write(EQ + 6, 16, 10)
            t.write(EQ + 8, 8, 1)
            t.write(EQ + 9, 8, 10)
        t.write(EQ, 16, 30)
        t.run(wait)
        sv = aria_statue_save(t)
        t.run(30)
        t.shot(os.path.join(out, "after-%d-%d.png" % (wait, mis)))
        print(sv, "energy", t.read(EQ, 16), "mis", t.read(EQ + 4, 16), "pb", t.read(EQ + 8, 8), "statues",
              t.read(0x0203F61C), "checkpoint", S.checkpoint(t.sram(), 0) is not None, "x",
              t.read(0x020004E4 + 0x40) >> 16, "lock", t.read(C.A_LOCK, 8))
    finally:
        t.close()


if __name__ == "__main__":
    main()
