"""Spike (lane S, round R1; docs/design/m14-swap.md 3): which way does the incoming hero face after a swap?

On the swap-statue check's image: New as Soma, his walk to 00-36's statue; he is turned to face left (a tap of LEFT),
UP, the dialogue, Swap; Samus's facing is read (Fusion's gSamusData direction in the Samus unit's swap buffer: 0x10
right, 0x20 left). Then she is turned to face left, UP, Swap, and Soma's facing is read (Aria's player entity +0x58
bit 6: facing left). Prints both, and the same with the outgoing hero facing right.

    cd tools && python3 spikes/swap/facing.py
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

SAMUS_DIR = 0x02035800 + 0x1244 + 0x12   # her gSamusData.direction in the swap buffer (Fusion 0x03001256)
SOMA_FLAGS58 = 0x020004E4 + 0x58


def facing(t):
    if t.read(S.HOOK, 32) == S.VISITOR_MAGIC:
        return "samus " + {0x10: "right", 0x20: "left"}.get(t.read(SAMUS_DIR, 16), hex(t.read(SAMUS_DIR, 16)))
    return "soma " + ("left" if t.read(SOMA_FLAGS58, 8) & 0x40 else "right")


def turn(p, key):
    p.press(key, 1, 20)


def main():
    C.set_out(os.path.join(projconfig.BUILD, "swap", "spike"))
    P = []
    img, info = S.image()
    s = Session(C.out_dir("facing"), "F", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "new", P)
        p.aria_ctl(300)
        W.soma_start_to_statue(p, P, "walk")
        for key in ("LEFT", "LEFT", "RIGHT", "RIGHT"):
            turn(p, key)
            before = facing(t), W.a_x(t)
            S.open_dialogue(p)
            S.swap(p, "swap", P)
            print("outgoing", before, "-> incoming", facing(t), W.a_x(t))
    finally:
        s.close()
    print("problems:", P)


if __name__ == "__main__":
    main()
