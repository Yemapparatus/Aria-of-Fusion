#!/usr/bin/env python3
"""verify_decomp.py - samus-collision spike. One emulator run of vanilla Aria (runner, AoS mode, about 30 s):
drive to Soma in control (the aria-route steps), then compare the collision tileset buffer the game built in EWRAM
with aria_rooms.py's decompression, to confirm where sub_08001A00's base 0x0200E0D0 lands in the decompressed data.
Prints offsets and counts only. Usage (repository root): python3 tools/spikes/samus-collision/verify_decomp.py
"""
import os
import struct
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from emu_checks import _common as C  # noqa: E402

rom_path = C.rom('aria')
rom = open(rom_path, 'rb').read()
B = 0x08000000
u32 = lambda a: struct.unpack_from('<I', rom, a - B)[0]


def lz77(a):
    hdr = u32(a)
    size = hdr >> 8
    out = bytearray()
    p = a - B + 4
    while len(out) < size:
        flags = rom[p]; p += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if flags & (0x80 >> bit):
                b0, b1 = rom[p], rom[p + 1]; p += 2
                disp = ((b0 & 0xF) << 8 | b1) + 1
                for _ in range((b0 >> 4) + 3):
                    out.append(out[-disp])
            else:
                out.append(rom[p]); p += 1
    return bytes(out)


r = C.Runner(rom_path, aos=True)
try:
    r.until(3000, C.A_GS, 8, "==", 1)
    r.until(3000, C.A_LOCK, 8, "==", 0)
    r.cmd("run 120")
    for _ in range(40):
        if r.read(C.A_GS, 8) == 2:
            break
        r.press("A", 4, 30)
    r.press("A", 4, 40)
    r.press("A", 4, 40)
    for _ in range(6):
        r.press("START", 4, 40)
        if r.until(300, C.A_GS, 8, "==", 4)[0]:
            break
        r.press("A", 4, 40)
    spent = 0
    while spent < 6000:
        if r.read(C.A_GS, 8) == 4 and r.read(C.A_MENU, 8) == 1 and r.read(C.A_LOCK, 8) == 0 and r.read(C.A_PUPD):
            break
        r.press("B", 4, 30) if r.read(C.A_MENU, 8) == 6 else r.press("A", 2, 10)
        spent += 12
    meta = r.read(0x0200A094)
    cptr = u32(meta + 8)
    ram = b''.join(struct.pack('<I', r.read(0x0200E0C0 + 4 * i) & 0xFFFFFFFF) for i in range(64))
finally:
    r.close() if hasattr(r, 'close') else None

data = lz77(cptr)
print('meta 0x%08X collision tileset 0x%08X decompressed %d bytes' % (meta, cptr, len(data)))
# ram[k] is EWRAM 0x0200E0C0 + k. Find the shift s with EWRAM 0x0200E0C0 + s + j == data[j] for j in 0..200
for s in range(0, 32):
    n = min(len(ram) - s, len(data))
    same = sum(1 for j in range(n) if ram[s + j] == data[j])
    if same == n:
        print('decompressed data starts at EWRAM 0x%08X (all %d bytes compared match); base 0x0200E0D0 = data[%d]'
              % (0x0200E0C0 + s, n, 0x10 - s))
print('byte at 0x0200E0CF (read for block index 0):', ram[0xF])
