#!/usr/bin/env python3
"""Station survey: print one Fusion room's clip grid as text, with its doors, to plan a key sequence.

    python3 tools/spikes/demo-survey-station/roommap.py AREA ROOM [AREA ROOM ...]

Reads the user's vanilla ROM (through fusion_gates); prints a drawing made of our own symbols and door numbers, never
ROM bytes. '#' solid, '.' air, letters: s shot block, b bomb, m missile, p power bomb, w screw, d speed, c crumble,
E elevator, H hatch, D a door's trigger box, ~ other non-solid special (ladder, water).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "hero-gates"))
import fusion_doors  # noqa: E402
import fusion_gates as G  # noqa: E402
import verify_roms  # noqa: E402

SYM = {"shot": "s", "bomb": "b", "bomb_chain": "b", "missile": "m", "pbomb": "p", "screw": "w", "speed": "d",
       "crumble": "c", "elevator": "E", "ladder": "~", "water_clip": "~", "tank": "T"}


def show(rom, a, r):
    rm = G.room(rom, a, r)
    w, h, g = rm["w"], rm["h"], rm["grid"]
    ds = [d for d in fusion_doors.doors(rom, a) if d["room"] == r]
    rows = []
    for y in range(h):
        row = []
        for x in range(w):
            v = g[y * w + x]
            k = G.gate_of(v)
            if k and k.startswith("hatch"):
                c = "H"
            elif k in SYM:
                c = SYM[k]
            else:
                c = "#" if G.solid_kind(v) == "solid" else "."
            row.append(c)
        rows.append(row)
    for d in ds:
        for y in range(d["y"][0], d["y"][1] + 1):
            for x in range(d["x"][0], d["x"][1] + 1):
                if 0 <= y < h and 0 <= x < w:
                    rows[y][x] = "D"
    print("room %d/%d  %dx%d  effect %s" % (a, r, w, h, rm["effect_name"]))
    print("    " + "".join(str(x // 10 % 10) for x in range(w)))
    print("    " + "".join(str(x % 10) for x in range(w)))
    for y, row in enumerate(rows):
        print("%3d %s" % (y, "".join(row)))
    all_d = fusion_doors.doors(rom, a)
    for d in ds:
        dst = all_d[d["dst_door"]]["room"] if d["dst_door"] < len(all_d) else "?"
        print("  door %d %s x%s y%s -> door %d (room %s%s) arrive_xy %s" % (
            d["index"], d["kind"], d["x"], d["y"], d["dst_door"], dst,
            ", other area" if d["kind"] == "AREA_CONNECTION" else "", d["arrive_xy"]))


def main(argv):
    rom = verify_roms.verified_rom("fusion")
    for i in range(0, len(argv) - 1, 2):
        show(rom, int(argv[i]), int(argv[i + 1]))


if __name__ == "__main__":
    main(sys.argv[1:])
