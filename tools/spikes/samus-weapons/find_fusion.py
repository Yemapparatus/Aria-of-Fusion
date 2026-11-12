#!/usr/bin/env python3
"""samus-weapons spike: locate Fusion routines and data the Samus unit needs, in the user's ROM (prints addresses
only, never bytes). ParticleUpdate: the Thumb function whose literal pool names gSubGameMode1, gParticleEffects and
gCurrentParticle and that ends with a call of EscapeUpdate (0x08072C48, mf src/escape.c). Data: by searching the ROM
for bytes read from the running game (the census of oam_census.py holds the OBJ palette as the station shows it).

  python3 tools/spikes/samus-weapons/find_fusion.py"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import projconfig  # noqa: E402

rom = open(projconfig.path(projconfig.load(), "FUSION_ROM"), "rb").read()
B = 0x08000000


def bl_target(off):
    hi, lo = struct.unpack_from("<HH", rom, off)
    if (hi & 0xF800) != 0xF000 or (lo & 0xF800) != 0xF800:
        return None
    d = ((hi & 0x7FF) << 12) | ((lo & 0x7FF) << 1)
    if d & 0x400000:
        d -= 0x800000
    return B + off + 4 + d


def callers(target, lo=0, hi=None):
    out = []
    for off in range(lo, (hi or len(rom)) - 4, 2):
        if bl_target(off) == target:
            out.append(B + off)
    return out


def words(lo, hi, value):
    return [B + o for o in range(lo, hi, 4) if struct.unpack_from("<I", rom, o)[0] == value]


def func_start(addr):
    """Walk back from a code address to the nearest push {.., lr} (0xB5xx)."""
    off = addr - B
    while off > 0:
        if rom[off + 1] == 0xB5:
            return B + off
        off -= 2


if __name__ == "__main__":
    esc = callers(0x08072C48)
    print("callers of EscapeUpdate 0x08072C48:", [hex(a) for a in esc])
    for a in esc:
        s = func_start(a)
        pool = [struct.unpack_from("<I", rom, o)[0] for o in range((a - B + 4) & ~3, (a - B + 0x40) & ~3, 4)]
        print("  in function", hex(s), "pool after:", [hex(p) for p in pool[:8]])
    for name, v in (("gParticleEffects", 0x030007F8), ("gCurrentParticle", 0x030008B8)):
        print(name, [hex(a) for a in words(0x70000, 0x76000, v)][:20])
    # sCommonSpritesGfx: the DMA source of HudGenericLoadCommonSpriteGfx (destination 0x06010800, mf hud_generic.c)
    for a in words(0, 0x100000, 0x06010800):
        o = a - B
        near = [struct.unpack_from("<I", rom, o + d)[0] for d in (-8, -4, 4, 8)]
        print("literal 0x06010800 at", hex(a), "neighbours", [hex(x) for x in near])
    # sCommonSpritesPal: OBJ rows 3 and 4 as the station shows them (census.json), searched in the ROM
    import json
    cj = os.path.join(ROOT, "build", "samus-weapons", "census", "census.json")
    if os.path.exists(cj):
        pal = bytes.fromhex(json.load(open(cj))["obj_pal"])
        for row in (3, 4, 5, 6, 7):
            key = pal[row * 32 + 2:row * 32 + 32]
            hits, p = [], rom.find(key)
            while p >= 0 and len(hits) < 6:
                hits.append(B + p - 2 - row * 32)
                p = rom.find(key, p + 1)
            print("OBJ row %d found: table base (row 0 would be at)" % row, [hex(h) for h in hits])
