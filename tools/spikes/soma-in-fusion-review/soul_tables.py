"""Re-count soul-table code pointers (red 0x080E1598 x0x38 stride16, blue 0x080E192C x0x19 stride12,
yellow 0x080E1B08 x0x24 stride12). Prints counts only (no ROM bytes). python3 -I soul_tables.py <aria rom>"""
import sys, struct
r = open(sys.argv[1], 'rb').read()
w = lambda a: struct.unpack_from('<I', r, a - 0x08000000)[0]
tot = set(); per = {}
for name, base, n, st in (("red", 0x080E1598, 0x38, 16), ("blue", 0x080E192C, 0x19, 12), ("yellow", 0x080E1B08, 0x24, 12)):
    ptrs = [w(base + st * i) for i in range(n)]
    nz = [p for p in ptrs[1:] if p]
    code = [p for p in nz if p & 1 and 0x08000000 <= p < 0x080E0334]
    per[name] = dict(entry0_zero=ptrs[0] == 0, entries=n - 1, nonzero=len(nz), thumb_code=len(code), distinct=len(set(code)))
    tot |= set(code)
print(per, "distinct total", len(tot))
