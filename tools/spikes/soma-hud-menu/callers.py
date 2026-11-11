#!/usr/bin/env python3
"""Soma HUD/menu spike: BL callers in Fusion (USA) of the HUD, status-screen, refill and banner functions.

Scans the user's Fusion ROM for Thumb BL pairs whose target is one of the functions below (addresses from
ref/mf-zm-info sym, addresses only) and prints caller addresses. Pointer-table references (literal words equal to the
function address | 1) are counted too. Prints addresses and counts only.

Writes build/soma-hud-menu/callers.json. Usage: python3 -I tools/spikes/soma-hud-menu/callers.py
"""
import json
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "build", "soma-hud-menu")
FUSION = os.path.join(ROOT, "roms", "metroid-fusion-usa", "Metroid Fusion (USA, Australia).gba")
B = 0x08000000
CODE_END = 0x000F0000  # Fusion's code ends well before 0x080F0000 (data after); scan the first 0xF0000 bytes

TARGETS = {
    "HudDraw": 0x08072768, "HudDrawOam": 0x080719F8, "HudDrawEnergy": 0x08071C4C,
    "HudDrawMissiles": 0x0807223C, "HudDrawPowerBombs": 0x08072434,
    "StatusScreenHandler": 0x0807E678, "StatusScreenDrawEverything": 0x0807E6AC,
    "SpriteUtilRefillEnergy": 0x08012340, "SpriteUtilRefillMissiles": 0x0801236C,
    "SpriteUtilRefillPowerBombs": 0x08012398, "SpriteUtilRefillSamus": 0x080123C4,
    "SpriteUtilHealSamusOfOneTank": 0x0801242C, "SamusAbsorbX": 0x080615B8,
    "TextDrawMessageBanner": 0x080797D0, "EventCheckDownloadedDataItem": 0x08074F30,
    "EventCheckUnlockSecurityLevel": 0x08074F70, "SpriteUtilTakeDamageFromSprite": 0x0800FE18,
}


def main():
    rom = open(FUSION, "rb").read()
    hw = struct.unpack_from("<%dH" % (CODE_END // 2), rom, 0)
    inv = {v: k for k, v in TARGETS.items()}
    calls = {k: [] for k in TARGETS}
    for i in range(len(hw) - 1):
        a, b = hw[i], hw[i + 1]
        if (a & 0xF800) == 0xF000 and (b & 0xF800) == 0xF800:
            off = ((a & 0x7FF) << 12) | ((b & 0x7FF) << 1)
            if off & 0x400000:
                off -= 0x800000
            pc = B + 2 * i
            t = pc + 4 + off
            if t in inv:
                calls[inv[t]].append("0x%08X" % pc)
    words = struct.unpack_from("<%dI" % (len(rom) // 4), rom, 0)
    ptrs = {k: [] for k in TARGETS}
    for i, w in enumerate(words):
        if (w & ~1) in inv and w & 1:
            ptrs[inv[w & ~1]].append("0x%08X" % (B + 4 * i))
    res = {k: {"bl_callers": calls[k], "pointer_words": ptrs[k]} for k in TARGETS}
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, "callers.json"), "w"), indent=1)
    for k, v in res.items():
        print("%-32s BL %2d %s  ptr %d %s" % (k, len(v["bl_callers"]), " ".join(v["bl_callers"][:6]),
                                             len(v["pointer_words"]), " ".join(v["pointer_words"][:3])))


if __name__ == "__main__":
    main()
