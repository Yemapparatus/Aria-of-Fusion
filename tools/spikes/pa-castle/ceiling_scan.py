"""Spike (lane PA, batch 14; docs/design/m15-playtest-castle.md 10): the castle's ceiling spikes, room by room (the lead,
2026-11-26: "In the lower clock tower, post Skula check, the downward facing spikes on the ceiling do no damage to
Samus").

One session on the MARS demo image as Soma (tools/spikes/samus-speed/slib.py); for each room of ROOMS (sector-room)
Aria's room request, then the room's collision cells read as tools/spikes/samus-collision/room_map.py reads them
(BG1's metadata, its tile map and collision table, both flips of the tile index). Printed per room: every cell with a
floor effect (Aria's (b & 0xC4) == 4) whose cell below is air, a spike that faces down: its x, y, byte, the metatile's
flips, and the byte the unit's bridge would give for it (samus.c aria_cell_fast: the horizontal flip toggles a slope's
bit 2, the vertical one only picks the row).

    ROOMS=6-19,6-20 python3 tools/spikes/pa-castle/ceiling_scan.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-speed"))
import slib as L  # noqa: E402

BG1_META, TABLE_RAM = 0x0200A094, 0x0200E0D0


def main():
    s = L.Sess(L.image("mars"), os.path.join(ROOT, "build", "pa-castle", "ceiling"), "scan", timeout=90)
    t = s.t
    try:
        L.new_soma(s)
        s.p.run(120)
        for spec in os.environ.get("ROOMS", "6-19").split(","):
            sec, rm = (int(v) for v in spec.split("-"))
            L.goto_room(s, sec, rm, 168, 111, False)
            meta = t.read(BG1_META, 32)
            w8, h8, flags = t.read(meta, 8), t.read(meta + 1, 8), t.read(meta + 2, 16)
            table = TABLE_RAM if flags & 2 else t.read(meta + 8, 32)
            tilemap = t.read(meta + 12, 32)
            wc = 0x1E if w8 == 1 else w8 * 32
            hc = 0x1A if h8 == 1 else h8 * 32
            entries = t.mem(tilemap, 2 * 8 * w8 * ((hc + 3) // 4))
            seen = {}

            def cell(cx, cy):
                cx = min(max(cx, 0), wc - 1)
                cy = min(max(cy, 0), hc - 1)
                i = 2 * ((cx >> 2) + ((cy >> 2) * 8) * w8)
                e = entries[i] | (entries[i + 1] << 8)
                flip, idx = e & 0xC000, e & 0x3FFF
                if idx == 0:
                    return 0, flip
                if idx not in seen:
                    seen[idx] = t.mem(table + (idx - 1) * 16, 16)
                a, b = cx & 3, cy & 3
                return seen[idx][(3 - b if flip & 0x8000 else b) * 4 + (3 - a if flip & 0x4000 else a)], flip

            found = []
            for cy in range(hc - 1):
                for cx in range(wc):
                    b, fl = cell(cx, cy)
                    if (b & 0xC4) == 4 and cell(cx, cy + 1)[0] == 0:
                        found.append("(%d,%d) 0x%02X%s" % (cx * 8, cy * 8, b, " vflip" if fl & 0x8000 else ""))
            print("%02d-%02d (%s): %d cells  %s" % (sec, rm, list(L.W.a_room(t)), len(found), " ".join(found[:16])),
                  flush=True)
    finally:
        s.close()


if __name__ == "__main__":
    main()
