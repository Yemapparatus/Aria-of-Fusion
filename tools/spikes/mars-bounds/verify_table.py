#!/usr/bin/env python3
"""Independent check (verifier, port-mars-bounds.md): read the area-connection table through the literal at
0x0806945C, count entries up to the first 0xFF source area, list blanked and appended entries, and check that every
AREA_CONNECTION door finds its entry before the terminator. Prints numbers only.

    python3 tools/spikes/mars-bounds/verify_table.py ROM [ROM ...]
"""
import struct, sys

DOORPTRS = 0x0879B894
LIT = 0x0806945C

def u32(r, a): return struct.unpack_from("<I", r, a - 0x08000000)[0]

def doors(r, area):
    p = u32(r, DOORPTRS + 4 * area) - 0x08000000
    out = []
    while r[p] != 0:
        out.append((r[p], r[p + 1], r[p + 6]))
        p += 12
    return out

def main():
    for path in sys.argv[1:]:
        r = open(path, "rb").read()
        t = u32(r, LIT)
        ents = []
        a = t - 0x08000000
        while r[a] != 0xFF:
            ents.append(tuple(r[a:a + 3])); a += 3
        print("== %s: table at 0x%08X, %d entries before first 0xFF" % (path, t, len(ents)))
        for i, e in enumerate(ents[:50]):
            print("  %2d %r" % (i, e))
        zeros = [i for i, e in enumerate(ents) if e == (0, 0, 0)]
        print("  (0,0,0) entries at", zeros[:20], "count", len(zeros))
        for area in range(7):
            for i, (ty, room, dst) in enumerate(doors(r, area)):
                if ty & 0xF != 1:
                    continue
                hit = [k for k, e in enumerate(ents) if e[0] == area and e[1] == i]
                print("  AREA_CONN door a%d d%d room %d dst %d -> entry %s dstArea %s" % (
                    area, i, room, dst, hit[:1], ents[hit[0]][2] if hit else None))
        md = doors(r, 0)
        print("  MD door 0 type 0x%02X room %d" % (md[0][0], md[0][1]))

main()
