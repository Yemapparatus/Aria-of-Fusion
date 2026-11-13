#!/usr/bin/env python3
"""samus-walls spike (research only): which rooms hold a breakable wall, and what the wall's own data says.

Aria's breakable wall is a special object (room entity type 2). Its update routine is the word for its id in the
special-object update list (DSVEdit's AoS ROM Map: create list 0x084F0DF8, update list 0x084F0ED8); the object's
var A indexes the list of walls at 0x08526064 (0xC bytes each: visual type, palette, frame, then width and height in
pixels at +6, +7). This script finds the id whose update routine is the one the labels call the breakable wall's
(0x0805008C), lists every room that holds one, and prints each wall's size. Prints addresses and sizes only.

    python3 tools/spikes/samus-walls/find_walls.py [UPDATE_ADDR]
"""
import os
import struct
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import projconfig  # noqa: E402

rom = open(projconfig.path(projconfig.load(), "ARIA_ROM"), "rb").read()
B = 0x08000000
u8 = lambda a: rom[a - B]  # noqa: E731
u16 = lambda a: struct.unpack_from("<H", rom, a - B)[0]  # noqa: E731
s16 = lambda a: struct.unpack_from("<h", rom, a - B)[0]  # noqa: E731
u32 = lambda a: struct.unpack_from("<I", rom, a - B)[0]  # noqa: E731
SECTORS = 0x08001990          # the literal holding Aria's sector table (tools/emu_checks/crossing_progress.py)
OBJ_UPDATE, WALL_LIST = 0x084F0ED8, 0x08526064

want = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x0805008C
ids = [i for i in range(0x38) if (u32(OBJ_UPDATE + 4 * i) & ~1) == want]
print("special objects whose update is 0x%08X: %s" % (want, ids))
print("walls in the list at 0x%08X:" % WALL_LIST)
for i in range(0x12):
    e = WALL_LIST + 0xC * i
    print("  %2d  visual %d  pal %d  frame %d  %3d x %3d px  +8 %d  +9 %d"
          % (i, u16(e), u8(e + 2), u8(e + 3), u8(e + 6), u8(e + 7), u8(e + 8), u8(e + 9)))

tab = u32(SECTORS)
print("rooms holding one (sector-room: entities):")
for sec in range(13):
    sp = u32(tab + 4 * sec)
    for rm in range(64):
        if not (B <= sp + 4 * rm < B + len(rom) - 4):
            break
        hp = u32(sp + 4 * rm)
        if not (0x08000000 <= hp < 0x09000000):
            break
        try:
            p = u32(hp + 0x14)
            out = []
            n = 0
            while p and s16(p) != 0x7FFF and n < 200:
                ty, sub, var = u8(p + 5), u8(p + 6), u16(p + 8)
                if ty == 2 and sub in ids:
                    out.append("x %4d y %4d varA %d" % (s16(p), s16(p + 2), var & 0xFF))
                p += 12
                n += 1
            if out:
                print("  %02d-%02d: %s" % (sec, rm, "; ".join(out)))
        except Exception:      # noqa: BLE001 - a census: odd rooms are skipped
            continue
