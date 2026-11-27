#!/usr/bin/env python3
"""batch16-k spike (research only): which kind of recharge pad each station room holds (mf PSPRITE_ENERGY_RECHARGE_PAD
0x28, _AMMO_ 0x29, _ENERGY_AMMO_ 0x2A), with the save pads (0x1F) and the gunship (0x1A), from each room's three sprite
lists in an image (tools/spikes/swap/save_rooms.py's reader). Prints numbers only; nothing is written.

    python3 tools/spikes/batch16-k/pad_census.py IMAGE.gba
"""
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "swap"))
import soma_logic as SL  # noqa: E402
from save_rooms import lists  # noqa: E402

WANT = {0x28: "energy", 0x29: "ammo", 0x2A: "energy+ammo", 0x1A: "gunship", 0x1F: "savepad"}


def main():
    rom = open(sys.argv[1], "rb").read()
    kinds = {}
    for a in range(7):
        for r in range(SL.ROOMS[a]):
            has = [sorted({WANT[s] for s in li["sprites"] if s in WANT}) for li in lists(rom, a, r)]
            if any(has):
                print(a, r, has)
                for h in has:
                    for k in h:
                        kinds[k] = kinds.get(k, 0) + 1
    print(kinds)


if __name__ == "__main__":
    main()
