"""Find Thumb BL call sites to given targets in a GBA ROM. Usage: blcallers.py rom target_hex... (prints caller addresses)."""
import sys, struct
rom = open(sys.argv[1], 'rb').read()
targets = {int(t, 16) for t in sys.argv[2:]}
lim = min(len(rom), 0x00800000)
hw = struct.unpack_from('<%dH' % (lim // 2), rom)
res = {t: [] for t in targets}
for i in range(len(hw) - 1):
    a, b = hw[i], hw[i + 1]
    if (a & 0xF800) == 0xF000 and (b & 0xF800) == 0xF800:
        off = ((a & 0x7FF) << 12) | ((b & 0x7FF) << 1)
        if off & 0x400000: off -= 0x800000
        pc = 0x08000000 + i * 2
        tgt = pc + 4 + off
        if tgt in targets: res[tgt].append(pc)
for t in sorted(res):
    print(hex(t), [hex(x) for x in res[t]])
