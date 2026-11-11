"""test-samus-dummy: static scan of vanilla Aria for literal-pool references to the hero byte and its bases.
Usage: python3 tools/spikes/test-samus-dummy/scan.py ARIA_ROM   (prints PCs of Thumb ldr-literal loads; no ROM bytes kept)"""
import struct, sys
rom = open(sys.argv[1], 'rb').read()
B = 0x08000000
targets = {}
for v in list(range(0x02013200, 0x02013270)) + list(range(0x13200, 0x13270)):
    targets[v] = 'ewram'
for v in (0x084F10AC, 0x084F10B4, 0x02000000, 0x02013110):
    targets[v] = 'tbl/base'
hits = {}
for off in range(0, len(rom) - 3, 4):
    w = struct.unpack_from('<I', rom, off)[0]
    if w in targets:
        hits.setdefault(off, w)
# Thumb ldr rX,[pc,#imm]: 01001 rrr iiiiiiii ; target = (pc+4)&~3 + imm*4
for off in range(0, len(rom) - 1, 2):
    h = struct.unpack_from('<H', rom, off)[0]
    if h & 0xF800 == 0x4800:
        t = ((off + 4) & ~3) + (h & 0xFF) * 4
        if t in hits:
            print('thumb %08X r%d <- [%08X] = %08X' % (B + off, (h >> 8) & 7, B + t, hits[t]))
# ARM ldr rd,[pc,#imm]
for off in range(0, len(rom) - 3, 4):
    w = struct.unpack_from('<I', rom, off)[0]
    if w & 0x0F7F0000 == 0x051F0000:
        imm = w & 0xFFF
        t = off + 8 + (imm if w & 0x00800000 else -imm)
        if t in hits:
            print('arm   %08X r%d <- [%08X] = %08X' % (B + off, (w >> 12) & 15, B + t, hits[t]))
