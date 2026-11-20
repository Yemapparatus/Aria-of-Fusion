#!/usr/bin/env python3
"""soma-mode spike (research only): Aria's hit effect by element (the lead, 2026-11-19: "Rahab's sword needs its visual
ice "puff" when hitting non-resistant enemies ... each has a unique graphic"; docs/design/m8-soma-mode.md 60).

Aria: the soma-combat lab's image, New as Soma, for each weapon (WEAPONS, Aria's indices) given and equipped, a room
request to 00-03 (its zombies) and RIGHT+B every 40 frames. Per frame the hardware OAM's entries in palette rows 6-8
whose first tile in OBJ VRAM equals a cell of Aria's common sheet (vanilla 0x081C15F4, 4-byte header, 16 tiles a row,
rows 0x200 apart; matched in memory, nothing written): the frame from the press, x, y, size, flips, palette row and the
cell. Also where Aria's OBJ rows 6-8 come from (their 32 bytes searched in the ROM: addresses printed, not bytes).

    WEAPONS=11,10,13,15,16 python3 tools/spikes/soma-mode/elem_fx.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
from balance import PB  # noqa: E402

SHEET = 0x081C15F4 + 4
SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64), (1, 0): (16, 8), (1, 1): (32, 8),
         (1, 2): (32, 16), (1, 3): (64, 32), (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def main():
    weapons = [int(w, 0) for w in os.environ.get("WEAPONS", "11,10").split(",")]
    frames = int(os.environ.get("FRAMES", "200"))
    sys.path.insert(0, L.TOOLS)
    import verify_roms
    rom = verify_roms.verified_rom("aria")
    cells = {}
    for r in range(16):
        for c in range(16):
            o = SHEET - 0x08000000 + r * 0x200 + c * 32
            cells.setdefault(bytes(rom[o:o + 32]), (c * 8, r * 8))
    lab = L.Lab("elem-fx", None, variant="lab-spear")
    t = lab.t
    from emu_checks.crossing_progress import aria_room_request
    try:
        lab.new_soma()
        t.run(30)
        for w in weapons:
            t.write(PB + 0x58 + w, 8, 1)
            t.write(PB + 0x0C, 8, w)
            aria_room_request(t, 0, 3, 300, 159)
            t.run(30)
            for _ in range(300):
                t.run(2)
                if t.read(0x02000064, 8) == 1:
                    break
            t.run(40)
            last = None
            print("== weapon", w)
            for i in range(frames):
                t.keys("RIGHT+B" if i % 40 < 2 else "none")
                hp = t.read(0x02000064, 8)
                t.run(1)
                oam = t.mem(0x07000000, 1024)
                seen = []
                for k in range(128):
                    a0, a1, a2 = (int.from_bytes(oam[8 * k + 2 * j:8 * k + 2 * j + 2], "little") for j in range(3))
                    if (a0 >> 8) & 3 == 2 or (a2 >> 12) not in (6, 7, 8) or (a0 & 0xFF) < 24:
                        continue                    # (the top rows: the HUD's)
                    tile = a2 & 0x3FF
                    cell = cells.get(bytes(t.mem(0x06010000 + 32 * tile, 32)))
                    if cell is None:
                        continue
                    wh = SIZES.get(((a0 >> 14) & 3, (a1 >> 14) & 3))
                    seen.append((k, a1 & 0x1FF, a0 & 0xFF, wh, (a1 >> 12) & 3, a2 >> 12, tile, cell))
                if seen != last:
                    print(i % 40, i, seen)
                    last = seen
            for r in (6, 7, 8):
                b = bytes(t.mem(0x05000200 + 32 * r, 32))
                hits, p = [], rom.find(b)
                while p >= 0 and len(hits) < 4:
                    hits.append(hex(0x08000000 + p))
                    p = rom.find(b, p + 2)
                print("OBJ row", r, "found in the ROM at", hits)
    finally:
        lab.close()


if __name__ == "__main__":
    main()
