#!/usr/bin/env python3
"""Lane B spike (m8-soma-bosses.md): which Main Deck rooms hold the story's sprites (navigation pads, data pads, save
pads, Arachnus, the Quarantine Bay's Hornoad), read from the user's vanilla Fusion ROM through mf's own structures
(RoomEntryRom: default sprite data +0x20, default spriteset +0x24; sSpritesetPointers; the enemy room data's 3-byte
records, mf sprite.c SpriteInitPrimary). Prints names and numbers only.

    python3 tools/spikes/soma-bosses/rooms.py [AREA]
"""
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import verify_roms  # noqa: E402

BASE = 0x08000000
ROOM_PTRS, SPRITESETS = 0x0879B8BC, 0x0879ADD8


def names():
    src = open(os.path.join(ROOT, "ref", "mf", "include", "constants", "sprite.h")).read()
    body = src[src.index("enum PrimarySpriteId"):]
    body = body[:body.index("};")]
    out = []
    for line in body.splitlines()[1:]:
        m = re.match(r"\s*(PSPRITE_\w+)", line)
        if m:
            out.append(m.group(1)[8:])
    return out


def sprites(rom, a, r, nm):
    e = struct.unpack_from("<I", rom, ROOM_PTRS - BASE + 4 * a)[0] - BASE + 0x3C * r
    data = struct.unpack_from("<I", rom, e + 0x20)[0] - BASE
    sset = rom[e + 0x24]
    sp = struct.unpack_from("<I", rom, SPRITESETS - BASE + 4 * sset)[0] - BASE
    ids = []
    for j in range(16):
        sid = rom[sp + 2 * j]
        if sid == 0:
            break
        ids.append(sid)
    out = []
    for i in range(24):
        y, x, slot = rom[data + 3 * i: data + 3 * i + 3]
        if y == 0xFF:
            break
        s = slot & 0x7F
        sid = ids[(s - 1) % 16] if s > 0x10 and (s - 1) % 16 < len(ids) else (s - 1 if s <= 0x10 else None)
        out.append((nm[sid] if sid is not None and sid < len(nm) else "?%s" % sid, x, y))
    return out


def main():
    a = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    rom = verify_roms.verified_rom("fusion")
    nm = names()
    for r in range(100):
        try:
            s = sprites(rom, a, r, nm)
        except Exception:
            break
        print(a, r, s)


if __name__ == "__main__":
    main()
