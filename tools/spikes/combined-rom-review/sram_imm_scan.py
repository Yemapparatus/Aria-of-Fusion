#!/usr/bin/env python3
"""Review spike R3: find Thumb code that BUILDS an SRAM address (0x0E000000-0x0E00FFFF) with mov/lsl instead of a
literal, i.e. `movs rD,#imm ; ... lsls rX,rD,#sh` within 4 instructions where (imm << sh) lands in SRAM.
Prints offsets only (no ROM bytes).   python3 -I sram_imm_scan.py ROM.gba START END"""
import struct, sys
rom = open(sys.argv[1], "rb").read()
lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
hits = []
for o in range(lo, hi - 2, 2):
    h = struct.unpack_from("<H", rom, o)[0]
    if h >> 11 == 0b00100:            # movs rd,#imm8
        rd, imm = (h >> 8) & 7, h & 0xFF
        for k in range(1, 5):
            h2 = struct.unpack_from("<H", rom, o + 2 * k)[0]
            if h2 >> 11 == 0b00000:   # lsls rd2, rs, #sh
                sh, rs, rd2 = (h2 >> 6) & 31, (h2 >> 3) & 7, h2 & 7
                if rs == rd and sh:
                    v = (imm << sh) & 0xFFFFFFFF
                    if 0x0E000000 <= v < 0x0E010000:
                        hits.append((o, v, k))
                    break
for o, v, k in hits:
    print("0x%08X  builds 0x%08X  (lsl %d insns later)" % (0x08000000 + o, v, k))
print("total", len(hits))
