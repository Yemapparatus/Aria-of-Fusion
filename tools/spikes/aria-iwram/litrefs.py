#!/usr/bin/env python3
"""Which IWRAM addresses does Aria's code load as pc-relative literals? (spike aria-iwram, research only)

Every Thumb `ldr rX, [pc, #imm]` and ARM `ldr rX, [pc, #+-imm]` in the first MiB of the ROM is decoded (both
alignments, so data decoded as code can add false hits, never remove true ones); the word it loads is kept when it
lies in [LO, HI). Prints the address loaded, the instruction's address and the literal's address; no ROM bytes.

    python3 tools/spikes/aria-iwram/litrefs.py aria|fusion LO HI
"""
import os
import struct
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import projconfig  # noqa: E402

cfg = projconfig.load()
rom = open(projconfig.path(cfg, "FUSION_ROM" if sys.argv[1] == "fusion" else "ARIA_ROM"), "rb").read()
lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
END = 0x100000
hits = []
for o in range(0, END, 2):
    hw = struct.unpack_from("<H", rom, o)[0]
    if hw & 0xF800 == 0x4800:
        lit = ((o + 4) & ~3) + (hw & 0xFF) * 4
        w = struct.unpack_from("<I", rom, lit)[0]
        if lo <= w < hi:
            hits.append((w, "thumb", 0x08000000 + o, 0x08000000 + lit))
for o in range(0, END, 4):
    w = struct.unpack_from("<I", rom, o)[0]
    if w & 0x0F7F0000 == 0x051F0000 and w >> 28 != 0xF:
        imm = w & 0xFFF
        lit = o + 8 + (imm if w & 0x00800000 else -imm)
        if 0 <= lit < len(rom) - 3:
            v = struct.unpack_from("<I", rom, lit)[0]
            if lo <= v < hi:
                hits.append((v, "arm", 0x08000000 + o, 0x08000000 + lit))
for v, kind, at, lit in sorted(hits):
    print("0x%08X  %-5s ldr at 0x%08X  literal 0x%08X" % (v, kind, at, lit))
