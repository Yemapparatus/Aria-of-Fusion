#!/usr/bin/env python3
"""Soma HUD/menu spike: what Fusion's in-game screen uses of OAM, OBJ tiles and OBJ palettes.

Loads build/soma-in-fusion/fusion-try.state (Samus in control on the Main Deck, made by the soma-in-fusion study) in
the plain Fusion ROM (runner with --no-aos), runs 60 frames, dumps OAM, OBJ palette RAM and DISPCNT to build/ (never
committed), then decodes: every visible OAM entry (x, y, shape/size, tile, palette, priority), which 8x8 OBJ tile
cells (2D mapping, 32x32 grid) are covered, which OBJ palette rows are referenced, and which are non-empty.
Also takes a screenshot. One short session (about 1 s of emulation).

Writes build/soma-hud-menu/hud_vram.json and hud_vram.png. Usage: python3 tools/spikes/soma-hud-menu/hud_vram.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import emu  # noqa: E402

OUT = os.path.join(ROOT, "build", "soma-hud-menu")
STATE = os.path.join(ROOT, "build", "soma-in-fusion", "fusion-try.state")
FUSION = os.path.join(ROOT, "roms", "metroid-fusion-usa", "Metroid Fusion (USA, Australia).gba")
SIZES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64),
         (1, 0): (16, 8), (1, 1): (32, 8), (1, 2): (32, 16), (1, 3): (64, 32),
         (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def main():
    os.makedirs(OUT, exist_ok=True)
    oam_p, pal_p = os.path.join(OUT, "oam.bin"), os.path.join(OUT, "objpal.bin")
    r = emu.Runner(FUSION, aos=False, timeout=60)
    try:
        r.cmd('loadstate "%s"' % STATE)
        r.run(60)
        dispcnt = r.read(0x04000000, 16)
        r.cmd('dump 0x07000000 0x400 "%s"' % oam_p)
        r.cmd('dump 0x05000200 0x200 "%s"' % pal_p)
        r.shot(os.path.join(OUT, "hud_vram.png"))
        energy = r.read(0x03001310 + 2, 16)  # ASSUMED gEquipment.currentEnergy offset; reported only
    finally:
        r.close()
    oam = open(oam_p, "rb").read()
    pal = open(pal_p, "rb").read()
    ents, cells, pals = [], set(), {}
    for i in range(128):
        a0, a1, a2 = [int.from_bytes(oam[i * 8 + 2 * k:i * 8 + 2 * k + 2], "little") for k in range(3)]
        if (a0 >> 8) & 3 == 2:  # hidden
            continue
        shape, size = (a0 >> 14) & 3, (a1 >> 14) & 3
        if shape == 3:
            continue
        w, h = SIZES[(shape, size)]
        y, x = a0 & 0xFF, a1 & 0x1FF
        tile, palrow, prio = a2 & 0x3FF, (a2 >> 12) & 15, (a2 >> 10) & 3
        if not ((y < 160 or y > 256 - h) and (x < 240 or x > 512 - w)):
            continue  # parked off screen
        ents.append({"slot": i, "x": x, "y": y, "w": w, "h": h, "tile": "0x%03X" % tile, "pal": palrow, "prio": prio})
        pals[palrow] = pals.get(palrow, 0) + 1
        for ty in range(h // 8):
            for tx in range(w // 8):
                cells.add(((tile // 32 + ty) % 32, (tile % 32 + tx) % 32))
    nonempty = [row for row in range(16) if any(pal[row * 32 + 2:row * 32 + 32])]
    res = {"dispcnt": "0x%04X" % dispcnt, "obj_1d": bool(dispcnt & 0x40), "visible_oam": len(ents),
           "entries": ents, "palette_rows_referenced": pals, "palette_rows_nonempty": nonempty,
           "tile_rows_touched": sorted({c[0] for c in cells}), "cells_touched": len(cells),
           "energy_read": energy}
    json.dump(res, open(os.path.join(OUT, "hud_vram.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "entries"}))
    for e in ents:
        print(e)


if __name__ == "__main__":
    main()
