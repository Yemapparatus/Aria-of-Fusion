"""Reads Aria's HUD BG0 cells (rows 0-4, columns 0-12) with MP full and with MP set to 0, and how they evolve
over 120 frames (does MP regenerate; does the bar writer redraw every frame?). Writes
build/samus-hud-proto/mp_cells.json. Map cell numbers only, read from VRAM at run time."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import run_hud as R  # noqa: E402
import sram_trace as T  # noqa: E402

MP = 0x0201327C


def main():
    rom = os.path.join(R.OUT, "img", "combined.gba")
    res = {}
    t = T.Tracer(rom, os.path.join(R.OUT, "scratch"), timeout=40)
    try:
        t.until(1500, R.A_MENU, 8, "==", 1)
        t.run(60)
        res["full"] = R.bg0_rows(t)
        res["mp_before"] = t.read(MP, 16)
        t.write(MP, 16, 0)
        t.run(2)
        res["mp0"] = R.bg0_rows(t)
        # Poke one MP-bar cell and see whether the game rewrites it while MP does not change.
        sb = (t.read(0x04000008, 16) >> 8) & 0x1F
        cell = 0x06000000 + sb * 0x800 + (2 * 32 + 8) * 2
        res["poke_cell_addr"] = hex(cell)
        t.write(cell, 16, 0)
        t.run(1)
        res["poked_after_1f"] = t.read(cell, 16)
        t.run(30)
        res["poked_after_31f"] = t.read(cell, 16)
        res["mp_after_33f"] = t.read(MP, 16)
    finally:
        t.close()
    with open(os.path.join(R.OUT, "mp_cells.json"), "w") as f:
        json.dump(res, f, indent=1)
    for k in ("full", "mp0"):
        print(k, res[k][1], res[k][2])
    print({k: v for k, v in res.items() if k not in ("full", "mp0")})


if __name__ == "__main__":
    main()
