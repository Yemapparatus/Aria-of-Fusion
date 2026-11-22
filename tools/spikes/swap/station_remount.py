"""Spike (lane S, round R1; m14-swap.md 5): getting back onto Sector 1's save pad (1/1) after a save, for each hero, on
the demo image built with the station's test answer (FUSION_TEST_STATION_ANSWER). Prints the hero's x, y and pose at
each step, and whether the pad took the hero again ("Save?" banner up). Also tries the swap through the test answer.

    cd tools && python3 spikes/swap/station_remount.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import swap_station as S  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402


def main():
    C.set_out(os.path.join(projconfig.BUILD, "swap", "spike"))
    P = []
    img, info = S.image()
    s = Session(C.out_dir("remount"), "R", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "UP")
        launch(p, "fusion", "new", P)
        W.ride_in(p, P, "ride")
        print("to the pad:", W.to_station_save(p, 0, P, "walk"), S.where(t))
        W.after_station_save(p)
        print("after the save:", S.where(t))
        for k in range(2):
            print("remount", k, S.remount(p, S.hero(t)), S.where(t))
            print("swap", S.answer_swap(p, P, "swap %d" % k), S.where(t))
    finally:
        s.close()
    print("problems:", P)


if __name__ == "__main__":
    main()
