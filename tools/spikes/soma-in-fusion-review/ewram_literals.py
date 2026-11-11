"""Count aligned 32-bit literals pointing into low EWRAM (0x02000000-0x0201BFFF) and 0x02033000-0x02033FFF /
0x02024000-0x02025FFF in the Fusion code area, to see which code addresses the study's candidate holes.
Usage: python3 -I ewram_literals.py <fusion rom>"""
import sys, struct, collections
r = open(sys.argv[1], 'rb').read()
code_end = 0x000B0000  # Fusion code + early data; generous
c = collections.Counter(); sites = collections.defaultdict(list)
for i in range(0, code_end, 4):
    w = struct.unpack_from('<I', r, i)[0]
    if 0x02000000 <= w < 0x0201C000 or 0x02024000 <= w < 0x02026000 or 0x02033000 <= w < 0x02034000 or 0x02036000 <= w < 0x02040000:
        c[w] += 1; sites[w].append(0x08000000 + i)
for w in sorted(c):
    print(hex(w), c[w], [hex(s) for s in sites[w][:6]])
