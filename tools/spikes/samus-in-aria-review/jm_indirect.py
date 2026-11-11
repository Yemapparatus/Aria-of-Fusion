# jm_indirect.py - look for JuliusMode (EWRAM 0x02013266, offset 0x13266) accesses that a literal-equality
# scan for 0x13266/0x02013266 would miss: a nearby base literal (0x13200..0x13270 or the absolute form)
# followed within 16 halfwords by ldrb/strb/ldrh with an immediate offset that lands exactly on 0x13266.
# Read-only. Usage: python3 -I jm_indirect.py <aria.gba>
import sys, struct
rom = open(sys.argv[1], 'rb').read()
B, END = 0x08000000, 0x080E0334
u16 = lambda a: struct.unpack_from('<H', rom, a - B)[0]
u32 = lambda a: struct.unpack_from('<I', rom, a - B)[0]
TARGET = 0x13266
hits = []; lits = {}
for a in range(0x080000C0, END, 2):
    hw = u16(a)
    if hw & 0xF800 != 0x4800: continue
    lit = ((a + 4) & ~3) + (hw & 0xFF) * 4
    if lit >= END: continue
    v = u32(lit); off = v - 0x02000000 if v >> 24 == 2 else v
    if not (0x13200 <= off <= 0x13270): continue
    lits[off] = lits.get(off, 0) + 1
    if off == TARGET: continue
    rd = (hw >> 8) & 7
    for k in range(1, 17):
        h = u16(a + 2 * k)
        op = h >> 11
        if op in (0x0F, 0x0E, 0x11, 0x10, 0x0D, 0x0C):  # ldrb/strb, ldrh/strh, ldr/str imm
            scale = {0x0F: 1, 0x0E: 1, 0x11: 2, 0x10: 2, 0x0D: 4, 0x0C: 4}[op]
            imm = ((h >> 6) & 31) * scale
            if off + imm == TARGET:
                hits.append((a, off, a + 2 * k, h))
print('base literals near JuliusMode (offset: count):', {hex(k): v for k, v in sorted(lits.items())})
print('indirect candidate accesses landing on 0x13266:', len(hits))
for h in hits: print('  loader 0x%08X base 0x%X access at 0x%08X op 0x%04X' % h)
