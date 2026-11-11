#!/usr/bin/env python3
"""World-map spike: what Aria's map screen and Fusion's pause map use of BG palettes, BG control and VRAM.

    python3 tools/spikes/world-map/pause_vram.py [aria|fusion|both]

Aria: loads build/soma-in-fusion/aria-control.state in the plain Aria ROM, presses SELECT, waits for the map screen
(MenuState 0x02000064 == 4, substate 0x02000065 == 2). Fusion: loads build/soma-in-fusion/fusion-try.state in the
plain Fusion ROM (--no-aos), presses START for the pause map, then R for the status screen. At each stop it dumps
BG palette RAM and VRAM to build/world-map/ (never committed), reads DISPCNT and BG0-3CNT, and takes a screenshot.
Reports which BG palette rows are non-empty and which BG/char/screen bases are in use. One short session per game.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import emu  # noqa: E402
import projconfig  # noqa: E402

OUT = os.path.join(ROOT, "build", "world-map", "vram")


def snap(r, name):
    pal_p = os.path.join(OUT, name + "-bgpal.bin")
    vram_p = os.path.join(OUT, name + "-vram.bin")
    r.cmd('dump 0x05000000 0x200 "%s"' % pal_p)
    r.cmd('dump 0x06000000 0x18000 "%s"' % vram_p)
    r.shot(os.path.join(OUT, name + ".png"))
    disp = r.read(0x04000000, 16)
    bgs = []
    for i in range(4):
        c = r.read(0x04000008 + 2 * i, 16)
        bgs.append({"bg": i, "on": bool(disp & (0x100 << i)), "prio": c & 3, "char_base": "0x%05X" % (((c >> 2) & 3) * 0x4000),
                    "screen_base": "0x%05X" % (((c >> 8) & 31) * 0x800), "size": (c >> 14) & 3, "8bpp": bool(c & 0x80)})
    pal = open(pal_p, "rb").read()
    rows = [row for row in range(16) if any(pal[row * 32 + 2:row * 32 + 32])]
    vram = open(vram_p, "rb").read()
    # Free 2 KiB blocks in BG VRAM (0x00000-0x0FFFF): all zero.
    free = ["0x%05X" % (b * 0x800) for b in range(32) if not any(vram[b * 0x800:(b + 1) * 0x800])]
    return {"dispcnt": "0x%04X" % disp, "bgs": bgs, "bg_palette_rows_nonempty": rows, "zero_2k_blocks_bg_vram": free}


def aria(cfg):
    r = emu.Runner(projconfig.path(cfg, "ARIA_ROM"), aos=True, timeout=60)
    res = {}
    try:
        r.cmd('loadstate "%s"' % os.path.join(ROOT, "build", "soma-in-fusion", "aria-control.state"))
        r.run(30)
        res["before"] = {"menu": r.read(0x02000064, 8)}
        r.press("SELECT", 4, 10)
        met, fr = r.until(240, 0x02000065, 8, "==", 2)
        r.run(30)
        res["map"] = {"reached": met, "menu": r.read(0x02000064, 8), "sub": r.read(0x02000065, 8)}
        res["map"].update(snap(r, "aria-map"))
    finally:
        res["runner"] = r.close()
    return res


def fusion(cfg):
    r = emu.Runner(projconfig.path(cfg, "FUSION_ROM"), aos=False, timeout=60)
    res = {}
    try:
        r.cmd('loadstate "%s"' % os.path.join(ROOT, "build", "soma-in-fusion", "fusion-try.state"))
        r.run(30)
        r.press("START", 4, 90)
        r.run(60)
        res["pause_map"] = snap(r, "fusion-pausemap")
        r.press("R", 4, 90)
        r.run(60)
        res["status"] = snap(r, "fusion-status")
    finally:
        res["runner"] = r.close()
    return res


def main(argv):
    which = argv[0] if argv else "both"
    os.makedirs(OUT, exist_ok=True)
    cfg = projconfig.load()
    res = {}
    if which in ("aria", "both"):
        res["aria"] = aria(cfg)
    if which in ("fusion", "both"):
        res["fusion"] = fusion(cfg)
    with open(os.path.join(OUT, "pause_vram.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
