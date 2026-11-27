#!/usr/bin/env python3
"""batch16-k spike (research only): the never-reform blocks of one Fusion area in an image (MARS's ClipdataTile
values 0x50-0x52, 0x54, 0x55, 0x57, 0x60, 0x61, read from each room's clipdata in ROM), with their places. Prints numbers
only; nothing is written.

    python3 tools/spikes/batch16-k/nr_census.py IMAGE.gba AREA
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from soma_pickups import room_layer  # noqa: E402
import soma_logic as SL  # noqa: E402

NEVER = {0x50: "2x2-TL-shot", 0x51: "2x2-TR-shot", 0x52: "shot", 0x54: "missile", 0x55: "bomb", 0x57: "power-bomb",
         0x60: "2x2-BL-shot", 0x61: "2x2-BR-shot"}


def main():
    rom = open(sys.argv[1], "rb").read()
    area = int(sys.argv[2])
    out = {}
    for r in range(SL.ROOMS[area]):
        try:
            _, _, (w, h, clip) = room_layer(rom, area, r, 0x14)
        except Exception as e:  # noqa: BLE001
            out[r] = "unreadable: %s" % e
            continue
        found = [(i % w, i // w, NEVER[v]) for i, v in enumerate(clip) if v in NEVER]
        if found:
            out[r] = {"size": [w, h], "blocks": found}
    print(json.dumps(out))


if __name__ == "__main__":
    main()
