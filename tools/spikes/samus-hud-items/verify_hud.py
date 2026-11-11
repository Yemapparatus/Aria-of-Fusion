#!/usr/bin/env python3
"""Verifier probe for docs/design/port-samus-hud-items.md (independent of hud_probe.py).

Loads the vanilla Aria in-game state, then records the HUD layers in four situations: normal play, after HP and max HP
are both set to 1234 and left 400 frames (does the readout take 4 digits?), with the SELECT map open, and with the
START menu open. Per situation: DISPCNT, BG0CNT, non-empty BG0 cells in the top 5 rows (count, tile range, palettes),
OAM entries in the HUD corner (x < 40, y < 24). Writes counts and indices only to build/verify-samus-hud-items/.

Usage: python3 tools/spikes/samus-hud-items/verify_hud.py [aria.gba] [state]
"""
import glob, json, os, struct, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import emu  # noqa: E402

OUT = os.path.join(ROOT, "build", "verify-samus-hud-items")


def rb(r, addr, n):
    v = r.cmd("readbytes 0x%X %d" % (addr, n))
    d = v.get("hex") or v.get("bytes") or v.get("value")
    return bytes(d) if isinstance(d, list) else bytes.fromhex(d.replace(" ", ""))


def snap(r, name):
    io = rb(r, 0x04000000, 0x10)
    disp, bg0 = struct.unpack_from("<H", io, 0)[0], struct.unpack_from("<H", io, 8)[0]
    sbb = (bg0 >> 8) & 0x1F
    m = rb(r, 0x06000000 + sbb * 0x800, 64 * 5)
    cells = [struct.unpack_from("<H", m, j * 2)[0] for j in range(160)]
    used = [(j % 32, j // 32, c & 0x3FF, c >> 12) for j, c in enumerate(cells) if c & 0x3FF]
    oam = rb(r, 0x07000000, 0x400)
    corner = []
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", oam, i * 8)
        if (a0 >> 8) & 3 == 2:
            continue
        x, y = a1 & 0x1FF, a0 & 0xFF
        if x < 40 and y < 24:
            corner.append({"i": i, "x": x, "y": y, "tile": a2 & 0x3FF, "pal": a2 >> 12})
    r.shot(os.path.join(OUT, name + ".png"))
    return {"DISPCNT": hex(disp), "BG0CNT": hex(bg0), "bg0_on": bool(disp & 0x100),
            "bg0_cells": len(used), "bg0_tiles": [min((u[2] for u in used), default=None),
                                                  max((u[2] for u in used), default=None)],
            "bg0_pals": sorted({u[3] for u in used}), "corner_obj": corner,
            "hp": r.read(0x0201327A, 16), "maxhp": r.read(0x0201327E, 16),
            "game_mode": r.read(0x02000064, 8)}


def main():
    rom = sys.argv[1] if len(sys.argv) > 1 else glob.glob(os.path.join(ROOT, "roms", "aria-of-sorrow-usa", "*.gba"))[0]
    state = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "build", "samus-in-aria", "control.state")
    os.makedirs(OUT, exist_ok=True)
    r = emu.Runner(rom, aos=True, timeout=55)
    res = {}
    try:
        r.cmd('loadstate "%s"' % state)
        r.run(30)
        res["normal"] = snap(r, "v-normal")
        r.cmd("write 0x0201327E 16 1234")
        r.cmd("write 0x0201327A 16 1234")
        r.run(400)
        res["hp1234_400f"] = snap(r, "v-hp1234")
        r.cmd("write 0x0201327E 16 320")
        r.cmd("write 0x0201327A 16 320")
        r.run(200)
        r.press("select", hold=4, release=60)
        r.run(60)
        res["select_map"] = snap(r, "v-select-map")
        r.press("select", hold=4, release=60)
        r.run(60)
        r.press("start", hold=4, release=60)
        r.run(60)
        res["start_menu"] = snap(r, "v-start-menu")
    finally:
        res["final"] = r.close()
    with open(os.path.join(OUT, "verify_hud.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: (v if k == "final" else {kk: vv for kk, vv in v.items()}) for k, v in res.items()}, indent=0)[:6000])


if __name__ == "__main__":
    main()
