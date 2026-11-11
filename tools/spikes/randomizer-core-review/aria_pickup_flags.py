#!/usr/bin/env python3 -I
"""Review check: pickup flag (var A) usage in vanilla Aria, and entity-list lengths (does the census's
65-entity cap ever bite?). Counts only. Usage: python3 -I aria_pickup_flags.py <aria.gba>"""
import struct, sys
from collections import Counter
B = 0x08000000
rom = open(sys.argv[1], "rb").read()
u32 = lambda a: struct.unpack_from("<I", rom, a - B)[0]
area = u32(0x08001990)
secs = [u32(area + 4 * i) for i in range(12)]
rooms = []
for si, sp in enumerate(secs):
    nxt = secs[si + 1] if si + 1 < 12 else None
    k = 0
    while True:
        off = sp + 4 * k
        if off == nxt or off == area: break
        rp = u32(off)
        if not (B <= rp < B + len(rom)): break
        if rp not in rooms: rooms.append(rp)
        k += 1
flags, maxlen, subs = Counter(), 0, Counter()
for rp in rooms:
    ep = u32(rp + 0x14)
    if not (B <= ep < B + len(rom)): continue
    n = 0
    while struct.unpack_from("<h", rom, ep + 12 * n - B)[0] != 0x7FFF: n += 1
    maxlen = max(maxlen, n)
    for i in range(n):
        typ, sub = rom[ep + 12 * i + 5 - B], rom[ep + 12 * i + 6 - B]
        va = struct.unpack_from("<H", rom, ep + 12 * i + 8 - B)[0]
        if typ in (4, 5, 6):
            flags[va] += 1; subs[(typ, sub)] += 1
print("rooms", len(rooms), "max entities in one room", maxlen)
print("pickup entities", sum(flags.values()), "distinct varA flags", len(flags),
      "min", min(flags), "max", max(flags), "shared flags", sum(1 for v in flags.values() if v > 1))
used = set(flags)
print("unused flag indices below 240 (bitfield 0x02000360..0x0200037D):", sum(1 for i in range(240) if i not in used))
print("(type,subtype)", dict(sorted(subs.items())))
