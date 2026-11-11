#!/usr/bin/env python3
"""Independent check: which OAM slots Fusion's HUD uses when Samus owns missiles and power bombs.

Loads build/soma-in-fusion/fusion-try.state in the plain Fusion ROM (runner, --no-aos), sets
gEquipment.weaponsStatus (0x0300131B, ref/mf linker.ld + structs/samus.h) to include missiles and power bombs,
runs 60 frames and decodes OAM entries 0-7 (attr0/1/2). One session of about 1 s emulation.
Writes build/verify-soma-hud-menu/oam.json.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import emu  # noqa: E402
STATE = os.path.join(ROOT, "build", "soma-in-fusion", "fusion-try.state")
FUSION = os.path.join(ROOT, "roms", "metroid-fusion-usa", "Metroid Fusion (USA, Australia).gba")
OUT = os.path.join(ROOT, "build", "verify-soma-hud-menu")


def oam(r, n=8):
    out = []
    for i in range(n):
        a0 = r.read(0x07000000 + 8 * i, 16); a1 = r.read(0x07000002 + 8 * i, 16); a2 = r.read(0x07000004 + 8 * i, 16)
        out.append({"slot": i, "y": a0 & 0xFF, "x": a1 & 0x1FF, "tile": hex(a2 & 0x3FF), "pal": a2 >> 12,
                    "hidden": bool(a0 & 0x200) and not (a0 & 0x100)})
    return out


def main():
    r = emu.Runner(FUSION, aos=False, timeout=60)
    res = {}
    try:
        r.cmd('loadstate "%s"' % STATE)
        r.run(30)
        res["before_weapons"] = r.read(0x0300131B, 8)
        res["oam_before"] = oam(r)
        res["write_reply"] = r.cmd("write 0x%X 8 %d" % (0x0300131B, res["before_weapons"] | 0x21))
        r.run(60)
        res["after_weapons"] = r.read(0x0300131B, 8)
        res["oam_after"] = oam(r)
        os.makedirs(OUT, exist_ok=True)
        r.shot(os.path.join(OUT, "oam_after.png"))
    finally:
        res["final"] = r.close()
    res["runner_fail"] = r.fail
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, "oam.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


main()
