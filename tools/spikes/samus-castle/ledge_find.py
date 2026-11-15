#!/usr/bin/env python3
"""samus-castle spike: the castle's grabbable ledge edges, room by room, and where each top falls on Fusion's 16 px
grid (the lead, 2026-11-15: "some odd ledges that she would momentarily grab but then always instantly let go").

Fusion's hanging pose puts her y on its own 16 px grid (mf SamusSetPose, SPOSE_HANGING_ON_LEDGE); Aria's cells are
8 px, so a ledge top at y = 8 (mod 16) is one Fusion never has. A ledge here: a cell that answers solid or
solid-topped (Aria's collision byte, as room_map.py reads it) with three cells of air above it, and on one side
(the open side) the cell beside it and the four below that are air. Printed per room: each edge's x, top y, side,
kind, and "OFF-GRID" when its top is 8 px off Fusion's grid.
    python3 tools/spikes/samus-castle/ledge_find.py [SECTOR:ROOM,...]      default: sector 0, rooms 0-36
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-speed"))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-collision"))
import slib as L  # noqa: E402
import room_map as RM  # noqa: E402


def solid(b):
    s = RM.shape(b)
    return s in ("#", "T")


def air(b):
    return RM.shape(b) == "."


def main():
    rooms = [tuple(int(v) for v in r.split(":")) for r in sys.argv[1].split(",")] if len(sys.argv) > 1 else \
        [(0, r) for r in range(0, 37)]
    out = os.path.join(ROOT, "build", "samus-castle", "ledge-find")
    s = L.Sess(L.image("mars"), out, "find", timeout=58)
    t = s.t
    allx = []
    try:
        L.new_soma(s)
        s.p.run(120)
        for sec, rm in rooms:
            if not L.goto_room(s, sec, rm, 168, 111, False):
                print("%02d-%02d: not reached" % (sec, rm))
                continue
            meta = t.read(RM.BG1_META, 32)
            w8, h8, flags = t.read(meta, 8), t.read(meta + 1, 8), t.read(meta + 2, 16)
            table = RM.TABLE_RAM if flags & 2 else t.read(meta + 8, 32)
            tilemap = t.read(meta + 12, 32)
            wc = 0x1E if w8 == 1 else w8 * 32
            hc = 0x1A if h8 == 1 else h8 * 32
            entries = t.mem(tilemap, 2 * 8 * w8 * ((hc + 3) // 4))
            seen = {}

            def tile(e):
                if e not in seen:
                    seen[e] = t.mem(table + (e - 1) * 16, 16)
                return seen[e]

            def cell(cx, cy):
                if cx < 0 or cy < 0 or cx >= wc or cy >= hc:
                    return 0x00
                i = 2 * ((cx >> 2) + ((cy >> 2) * 8) * w8)
                e = entries[i] | (entries[i + 1] << 8)
                flip, idx = e & 0xC000, e & 0x3FFF
                if idx == 0:
                    return 0
                a, b = cx & 3, cy & 3
                return tile(idx)[(3 - b if flip & 0x8000 else b) * 4 + (3 - a if flip & 0x4000 else a)]
            edges = []
            for cy in range(3, hc - 4):
                for cx in range(1, wc - 1):
                    c = cell(cx, cy)
                    if not solid(c) or not all(air(cell(cx, cy - k)) for k in (1, 2, 3)):
                        continue
                    for side, dx in (("left", -1), ("right", 1)):
                        if all(air(cell(cx + dx, cy + k)) for k in range(0, 5)) and \
                                all(air(cell(cx + dx, cy - k)) for k in (1, 2, 3)):
                            edges.append((cx * 8 + (0 if dx < 0 else 7), cy * 8, side, RM.shape(c)))
            off = [e for e in edges if e[1] % 16 == 8]
            allx.extend([sec, rm, e[0], 0 if e[2] == "left" else 1, e[1]] for e in edges)
            print("%02d-%02d: %d edges, %d off Fusion's grid%s" % (
                sec, rm, len(edges), len(off),
                (": " + ", ".join("x %d top %d %s %s" % e for e in off[:8])) if off else ""))
    finally:
        s.close()
        import json
        with open(os.path.join(out, "edges.json"), "w") as f:
            json.dump(allx, f)
        print("edges written:", os.path.join(out, "edges.json"))


if __name__ == "__main__":
    main()
