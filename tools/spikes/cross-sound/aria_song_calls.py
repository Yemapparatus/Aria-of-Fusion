#!/usr/bin/env python3
"""cross-sound: static list of Aria call sites of PlaySong 0x080D7910 / StartSong 0x080D73B8
whose r0 is a constant set within the 6 instructions before the BL (movs; movs+lsls; movs+adds;
ldr from literal pool). Prints call site, song id and the id's music player. Vanilla addresses.
usage: aria_song_calls.py [ID ...]  (filter)"""
import pathlib, struct, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]
b = (ROOT / "roms/aria-of-sorrow-usa/Castlevania - Aria of Sorrow (USA).gba").read_bytes()
TARGETS = {0x080D7910: "PlaySong", 0x080D73B8: "StartSong"}
ms = {i: struct.unpack_from("<H", b, 0x27CD38 + 8 * i + 4)[0] for i in range(495)}
want = {int(x, 0) for x in sys.argv[1:]}
h = lambda o: struct.unpack_from("<H", b, o)[0]
for o in range(0, 0xD7000, 2):
    hi, lo = h(o), h(o + 2)
    if hi & 0xF800 != 0xF000 or lo & 0xF800 != 0xF800:
        continue
    off = ((hi & 0x7FF) << 12) | ((lo & 0x7FF) << 1)
    if off & 0x400000:
        off -= 0x800000
    t = 0x08000000 + o + 4 + off
    if t not in TARGETS:
        continue
    val = None
    for k in range(1, 7):
        ins = h(o - 2 * k)
        if ins & 0xFF00 == 0x2000:          # movs r0,#imm
            val = ins & 0xFF
            for j in range(k - 1, 0, -1):    # following lsls/adds on r0
                i2 = h(o - 2 * j)
                if i2 & 0xF83F == 0x0000 and (i2 >> 6) & 31:   # lsls r0,r0,#n
                    val <<= (i2 >> 6) & 31
                elif i2 & 0xFF00 == 0x3000:                    # adds r0,#imm
                    val += i2 & 0xFF
            break
        if ins & 0xFF00 == 0x4800:          # ldr r0,[pc,#]
            a = ((o - 2 * k + 4) & ~3) + (ins & 0xFF) * 4
            val = struct.unpack_from("<I", b, a)[0]
            break
    if val is None or val >= 495 or (want and val not in want):
        continue
    print("0x%08X %s id %d (0x%X) player %d" % (0x08000000 + o, TARGETS[t], val, val, ms[val]))
