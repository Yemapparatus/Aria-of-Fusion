#!/usr/bin/env python3
"""Spike for docs/design/port-samus-hud-items.md: how Aria draws its HP/MP HUD in normal play.

Loads an existing in-game savestate of vanilla Aria (default build/samus-in-aria/control.state, made by the
samus-in-aria study), runs a few frames, then records:
  - DISPCNT, BG0..BG3 control registers, BLDCNT, window registers;
  - the HUD entity in restricted slots 0x16..0x19 (update pointer, OBJ fields);
  - OAM entries whose top-left lies in the HUD corner (x < 120, y < 40): count, tile range, palettes, sizes;
  - non-empty BG0 map cells in the top 5 rows and the tile/palette numbers they use;
  - screenshots with BG0 shown and hidden, and with the HUD-corner OBJ hidden, to tell which layer draws the bars.
Writes only counts, register values and tile/palette indices to build/samus-hud-items/hud_probe.json, and the
screenshots under build/samus-hud-items/. Plain Aria image, so the runner's AoS mode is on.

Usage: python3 tools/spikes/samus-hud-items/hud_probe.py [aria.gba] [state]
"""
import glob
import json
import os
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import emu  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-hud-items")


def rb(r, addr, n):
    v = r.cmd("readbytes 0x%X %d" % (addr, n))
    d = v.get("hex") or v.get("bytes") or v.get("value")
    if isinstance(d, list):
        return bytes(d)
    return bytes.fromhex(d.replace(" ", ""))


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else glob.glob(os.path.join(ROOT, "roms", "aria-of-sorrow-usa", "*.gba"))[0]
    state = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "build", "samus-in-aria", "control.state")
    os.makedirs(OUT, exist_ok=True)
    r = emu.Runner(rom, aos=True, timeout=55)
    res = {}
    try:
        res["load"] = r.cmd('loadstate "%s"' % state)
        r.run(30)
        res["menu_state_0x02000064"] = r.read(0x02000064, 8)
        io = rb(r, 0x04000000, 0x60)
        dispcnt = struct.unpack_from("<H", io, 0)[0]
        res["DISPCNT"] = hex(dispcnt)
        res["BGCNT"] = [hex(struct.unpack_from("<H", io, 8 + 2 * i)[0]) for i in range(4)]
        res["BLDCNT"] = hex(struct.unpack_from("<H", io, 0x50)[0])
        res["WININ_WINOUT"] = [hex(struct.unpack_from("<H", io, 0x48)[0]), hex(struct.unpack_from("<H", io, 0x4A)[0])]
        # HUD entity slots 0x16..0x19 (base 0x020004E4 + i*0x84)
        hud = []
        for i in range(0x16, 0x1A):
            e = 0x020004E4 + i * 0x84
            b = rb(r, e, 0x84)
            upd, drw = struct.unpack_from("<II", b, 0)
            if upd:
                hud.append({"slot": hex(i), "update": hex(upd), "draw": hex(drw), "sprite_info_0x64": b[0x64],
                            "pal_bits_0x5A": hex(b[0x5A]), "x": struct.unpack_from("<h", b, 0x42)[0],
                            "y": struct.unpack_from("<h", b, 0x46)[0]})
        res["hud_entities"] = hud
        # OAM in the HUD corner
        oam = rb(r, 0x07000000, 0x400)
        corner, all_used = [], 0
        for i in range(128):
            a0, a1, a2 = struct.unpack_from("<HHH", oam, i * 8)
            if (a0 >> 8) & 3 == 2:  # disabled
                continue
            y, x = a0 & 0xFF, a1 & 0x1FF
            all_used += 1
            if x < 120 and y < 40:
                corner.append({"i": i, "x": x, "y": y, "shape": a0 >> 14, "size": a1 >> 14, "tile": a2 & 0x3FF,
                               "pal": a2 >> 12, "prio": (a2 >> 10) & 3})
        res["oam_used"] = all_used
        res["oam_hud_corner"] = corner
        # BG0 map, top 5 rows
        bg0 = struct.unpack_from("<H", io, 8)[0]
        sbb = (bg0 >> 8) & 0x1F
        cbb = (bg0 >> 2) & 3
        m = rb(r, 0x06000000 + sbb * 0x800, 64 * 5)
        cells = [struct.unpack_from("<H", m, j * 2)[0] for j in range(32 * 5)]
        used = [(j % 32, j // 32, c & 0x3FF, c >> 12) for j, c in enumerate(cells) if c & 0x3FF]
        res["bg0_screenblock"], res["bg0_charblock"] = sbb, cbb
        res["bg0_top5rows_nonzero"] = len(used)
        res["bg0_top5rows_tiles"] = sorted({u[2] for u in used})
        res["bg0_top5rows_pals"] = sorted({u[3] for u in used})
        res["bg0_top5rows_cols"] = sorted({u[0] for u in used})
        r.shot(os.path.join(OUT, "hud-normal.png"))
        # hide BG0
        # The game may rewrite DISPCNT in VBlank from a shadow copy; write it, render one frame, shoot, and record
        # what DISPCNT was at the shot so a reader can tell whether the toggle took.
        r.cmd("write 0x4000000 16 0x%X" % (dispcnt & ~0x100))
        r.cmd("run 1")
        res["dispcnt_at_no_bg0_shot"] = hex(r.read(0x04000000, 16))
        r.shot(os.path.join(OUT, "hud-no-bg0.png"))
        r.cmd("write 0x4000000 16 0x%X" % (dispcnt & ~0x1000))
        r.cmd("run 1")
        res["dispcnt_at_no_obj_shot"] = hex(r.read(0x04000000, 16))
        r.shot(os.path.join(OUT, "hud-no-obj.png"))
        r.cmd("write 0x4000000 16 0x%X" % dispcnt)
        # hide the corner OBJ (set the disable bit in OAM; the game rewrites OAM next frame, shot is immediate)
        for c in corner:
            a0 = struct.unpack_from("<H", oam, c["i"] * 8)[0]
            r.cmd("write 0x%X 16 0x%X" % (0x07000000 + c["i"] * 8, (a0 & ~0x300) | 0x200))
        r.shot(os.path.join(OUT, "hud-no-corner-obj.png"))
        res["hp_mp"] = [r.read(0x0201327A, 16), r.read(0x0201327E, 16), r.read(0x0201327C, 16),
                        r.read(0x02013280, 16)]
        # Drop HP to 100 and MP to 20, let the HUD update, and see what changed: BG0 map cells or OBJ.
        r.cmd("write 0x0201327A 16 100")
        r.cmd("write 0x0201327C 16 20")
        r.cmd("run 90")
        m2 = rb(r, 0x06000000 + sbb * 0x800, 64 * 5)
        cells2 = [struct.unpack_from("<H", m2, j * 2)[0] for j in range(32 * 5)]
        ch = [(j % 32, j // 32) for j in range(32 * 5) if cells[j] != cells2[j]]
        res["bg0_cells_changed_after_hp_mp_drop"] = len(ch)
        res["bg0_changed_cols_rows"] = ch
        oam2 = rb(r, 0x07000000, 0x400)
        corner2 = []
        for i in range(128):
            a0, a1, a2 = struct.unpack_from("<HHH", oam2, i * 8)
            if (a0 >> 8) & 3 != 2 and (a1 & 0x1FF) < 120 and (a0 & 0xFF) < 40:
                corner2.append({"i": i, "x": a1 & 0x1FF, "y": a0 & 0xFF, "tile": a2 & 0x3FF, "pal": a2 >> 12})
        res["oam_hud_corner_after"] = corner2
        r.shot(os.path.join(OUT, "hud-hp100-mp20.png"))
        # Energy-sized numbers: does the HP readout take 4 digits (Samus's maximum is 2099)?
        r.cmd("write 0x0201327E 16 2099")
        r.cmd("write 0x0201327A 16 1234")
        r.cmd("run 90")
        oam3 = rb(r, 0x07000000, 0x400)
        corner3 = []
        for i in range(128):
            a0, a1, a2 = struct.unpack_from("<HHH", oam3, i * 8)
            if (a0 >> 8) & 3 != 2 and (a1 & 0x1FF) < 120 and (a0 & 0xFF) < 40:
                corner3.append({"i": i, "x": a1 & 0x1FF, "y": a0 & 0xFF, "tile": a2 & 0x3FF, "pal": a2 >> 12})
        res["oam_hud_corner_hp1234"] = corner3
        res["hp_after_1234"] = r.read(0x0201327A, 16)
        r.shot(os.path.join(OUT, "hud-hp1234.png"))
    finally:
        res["final"] = r.close()
    with open(os.path.join(OUT, "hud_probe.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
