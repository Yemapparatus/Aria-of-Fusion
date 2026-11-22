"""Spike (lane S, round R1; docs/design/m14-swap.md 2.4): Aria's save statue after a save.

On the demo image (the swap-statue check's image): New as Soma, his walk to 00-36's statue, UP, A (Save) through the
statue's own sequence; then the statue's entity (its update is Object1CUpdate) is looked for, and UP is pressed six
times. Then out of the room and back, and UP once more. Prints whether the statue is there and whether UP opens the
dialogue each time. Measured 2026-11-21: after the save the statue's entity is gone (its state 99, cvaos asm
code_08050A3C.s _08054D5C) and UP opens nothing; after the walk out and back it is there again.

    cd tools && python3 spikes/swap/statue_retire.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import swap_statue as S  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402


def main():
    C.set_out(os.path.join(projconfig.BUILD, "swap", "spike"))
    P = []
    img, info = S.image()
    s = Session(C.out_dir("statue-retire"), "X", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "new", P)
        p.aria_ctl(300)
        W.soma_start_to_statue(p, P, "walk")
        print("before the save:", S.open_dialogue(p))
        S.save_here(p)
        print("after the save, the statue:", S.statue(t)[0])
        for k in range(6):
            print("UP", k, S.open_dialogue(p)["phase"])
            p.run(30)
        W.castle_walk(p, "LEFT", 300)
        W.castle_walk(p, "RIGHT", 200)
        W.castle_walk(p, "RIGHT", 70)
        print("out and back, the statue:", S.statue(t)[0], S.open_dialogue(p))
    finally:
        s.close()
    print("problems:", P)


if __name__ == "__main__":
    main()
