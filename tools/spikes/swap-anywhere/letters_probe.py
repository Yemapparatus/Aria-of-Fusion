#!/usr/bin/env python3
"""swap-anywhere spike (research only; batch 14, the warp's label): the castle's START menu open, the menu's letters
(its BG0 label tiles 0x340 + 16 i, colour-1 pixels in rows 0-5) printed as text, to draw WARP's R from the P. Prints
only shapes (dots and hashes) to the terminal; nothing is written but under build/.

    python3 tools/spikes/swap-anywhere/letters_probe.py
"""
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import swap_menu as M  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
import sram_trace as T  # noqa: E402

BG0_TILES = 0x06004000


def px(t, tile, x, y):
    a = BG0_TILES + tile * 32 + (x >> 3) * 32 + y * 4 + ((x & 7) >> 1)
    b = t.read(a, 8)
    return (b >> 4) if x & 1 else b & 15


def main():
    out = os.path.join(ROOT, "build", "swap-anywhere", "letters")
    os.makedirs(out, exist_ok=True)
    img, info = M.image("anywhere")
    P = []
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    wait_screen(p)
    choose(p, "A", "A", "DOWN")
    launch(p, "aria", "New as Soma", P)
    p.aria_ctl(300)
    p.run(100)
    M.aria_menu_onto_swap(p)
    for i, name in enumerate(["SOULSET", "EQUIP", "ITEM USE", "ABILITY", "SLEEP", "CONFIG", "ENEMY"]):
        print(name)
        for y in range(8):
            print("".join("#" if px(t, 0x340 + 16 * i, x, y) == 1 else ("+" if px(t, 0x340 + 16 * i, x, y) else ".")
                          for x in range(48)))
    print("SWAP label")
    for y in range(8):
        print("".join("#" if px(t, 0x1F0, x, y) == 1 else "." for x in range(48)))
    print("problems", P)
    t.close()


if __name__ == "__main__":
    main()
