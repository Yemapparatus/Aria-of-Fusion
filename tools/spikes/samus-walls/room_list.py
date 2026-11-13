#!/usr/bin/env python3
"""samus-walls spike (research only): a room's entity list as Aria's ROM holds it (no emulator).

Each entity record is 12 bytes: x and y (s16), the list index, the type (1 enemy, 2 special object, 3 candle,
4 pickup), the subtype, then two words of its own (which become the entity's +0x30 and +0x32). For a special object
the update routine its subtype names in the list at 0x084F0ED8 is printed too, which is how the merman room's soul
canister (a pickup), its wall torches (object 15) and the Top Floor's large candles (object 14) were told apart
(docs/design/m5-samus-walls.md section 6). Prints addresses, ids and positions only.

    python3 tools/spikes/samus-walls/room_list.py SECTOR [ROOM]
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
SECTORS, OBJ_UPDATE = 0x08001990, 0x084F0ED8
KINDS = {1: "enemy", 2: "object", 3: "candle", 4: "pickup"}


def dump(sec, rm, header):
    p = u32(header + 0x14)
    out, n = [], 0
    while p and s16(p) != 0x7FFF and n < 200:
        ty, sub = u8(p + 5), u8(p + 6)
        upd = ""
        if ty == 2 and sub < 0x38:
            upd = "  update 0x%08X" % (u32(OBJ_UPDATE + 4 * sub) & ~1)
        out.append("   x %5d y %5d  %-6s %3d  v30 %04X v32 %04X%s"
                   % (s16(p), s16(p + 2), KINDS.get(ty, "ty %d" % ty), sub, u16(p + 8), u16(p + 10), upd))
        p += 12
        n += 1
    if out:
        print("%02d-%02d (%d entities)" % (sec, rm, n))
        print("\n".join(out))


def main():
    sec = int(sys.argv[1])
    only = int(sys.argv[2]) if len(sys.argv) > 2 else None
    tab = u32(SECTORS)
    sp = u32(tab + 4 * sec)
    for rm in range(64):
        if not (B <= sp + 4 * rm < B + len(rom) - 4):
            break
        hp = u32(sp + 4 * rm)
        if not (0x08000000 <= hp < 0x09000000):
            break
        if only is None or rm == only:
            dump(sec, rm, hp)


if __name__ == "__main__":
    main()
