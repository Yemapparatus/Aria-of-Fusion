#!/usr/bin/env python3
"""room_map.py - samus-collision spike. Prints a castle room's collision layer as Aria's own lookup reads it.

Aria's lookup is cvaos `sub_08001A00` (vanilla 0x08001A00) over `sub_08001800`'s tile index. Both work from the
layer metadata the engine builds when a room loads, which is why this drives the built image rather than reading
the ROM alone: `bgInfo[1].pBgMetadata` (EWRAM 0x0200A094) gives the layer's width and height (`unk_0`/`unk_1`: 1
means 30 cells across and 26 down, anything else is 32 cells per unit), its tile map (`unk_C`) and its collision
table (`unk_8`, or the RAM copy at 0x0200E0D0 when `unk_2 & 2`).

    python3 tools/spikes/samus-collision/room_map.py SECTOR ROOM [X0 X1 Y0 Y1] [--hero samus]

Each cell is printed as one character and its byte: `.` air, `#` solid both ways, `T` solid-topped, `B`
solid-bottomed, `/` a slope, `o` a flat cell carrying a floor effect (0x04/0x14 hurt, 0x27/0x37 carry).

The dump is of the user's own ROM data in their own build and is printed, never written to a file under version
control. Checked against the engine on 2026-11-15: every byte of room 06-10's walking row matches what the
bridge reports when she is placed on it.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-speed"))
import slib as L  # noqa: E402

BG1_META = 0x0200A094              # cvaos gEwramData->bgInfo[1].pBgMetadata
TABLE_RAM = 0x0200E0D0             # the RAM copy of the collision table, used when metadata unk_2 & 2
CAM_X, CAM_Y = 0x0200A09A, 0x0200A09E


def shape(b):
    if b == 0:
        return "."
    if (b & 3) == 3:
        return "#"
    if b & 0xC0:
        return "/"
    if b & 1:
        return "T"
    if b & 2:
        return "B"
    return "o"


def main(argv):
    hero = "soma"
    if "--hero" in argv:
        i = argv.index("--hero")
        hero = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    if len(argv) not in (2, 6):
        raise SystemExit(__doc__)
    sec, rm = int(argv[0]), int(argv[1])
    x0, x1, y0, y1 = (int(a) for a in argv[2:6]) if len(argv) == 6 else (0, 240, 0, 208)
    out = os.path.join(ROOT, "build", "samus-collision")
    s = L.Sess(L.image("mars"), out, "map", timeout=60)
    t = s.t
    try:
        if hero == "samus":
            L.new_samus_to_castle(s)
        else:
            L.new_soma(s)
            s.p.run(120)
        if not L.goto_room(s, sec, rm, 168, 111, hero == "samus"):
            raise SystemExit("could not reach room %02d-%02d" % (sec, rm))
        meta = t.read(BG1_META, 32)
        w8, h8, flags = t.read(meta, 8), t.read(meta + 1, 8), t.read(meta + 2, 16)
        table = TABLE_RAM if flags & 2 else t.read(meta + 8, 32)
        tilemap = t.read(meta + 12, 32)
        wc = 0x1E if w8 == 1 else w8 * 32
        hc = 0x1A if h8 == 1 else h8 * 32
        print("room %02d-%02d: %d x %d cells, %d x %d px   camera (%d, %d)"
              % (sec, rm, wc, hc, wc * 8, hc * 8, t.read(CAM_X, 16), t.read(CAM_Y, 16)))
        entries = t.mem(tilemap, 2 * 8 * w8 * ((hc + 3) // 4))
        seen = {}

        def tile(e):
            if e not in seen:
                seen[e] = t.mem(table + (e - 1) * 16, 16)
            return seen[e]

        def cell(cx, cy):
            cx = min(max(cx, 0), wc - 1)
            cy = min(max(cy, 0), hc - 1)
            i = 2 * ((cx >> 2) + ((cy >> 2) * 8) * w8)
            e = entries[i] | (entries[i + 1] << 8)
            flip, idx = e & 0xC000, e & 0x3FFF
            if idx == 0:
                return 0
            a, b = cx & 3, cy & 3
            return tile(idx)[(3 - b if flip & 0x8000 else b) * 4 + (3 - a if flip & 0x4000 else a)]

        for y in range(y0, y1, 8):
            print("y %4d: %s" % (y, " ".join("%s%02X" % (shape(c), c)
                                             for c in (cell(x >> 3, y >> 3) for x in range(x0, x1, 8)))))
        print("cell x: %s" % " ".join("%3d" % (x >> 3) for x in range(x0, x1, 8)))
    finally:
        s.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
