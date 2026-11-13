#!/usr/bin/env python3
"""Who reaches a function? Reverse call graph over Thumb BL sites and literal function pointers in the first MiB of
Aria's ROM (spike aria-iwram, research only; prints addresses). A BL site is attributed to the nearest `push {..., lr}`
at or before it (agbcc / GCC Thumb prologues); a literal word equal to a function's address | 1 is reported as a
pointer reference (a call through a table or register cannot be followed further).

    python3 tools/spikes/aria-iwram/reach.py aria FUNC [DEPTH]
"""
import bisect
import os
import struct
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import projconfig  # noqa: E402

cfg = projconfig.load()
rom = open(projconfig.path(cfg, "FUSION_ROM" if sys.argv[1] == "fusion" else "ARIA_ROM"), "rb").read()
END = 0x100000
starts, calls, words = [], {}, {}
for o in range(0, END - 2, 2):
    h1, h2 = struct.unpack_from("<HH", rom, o)
    if h1 & 0xFF00 == 0xB500:
        starts.append(0x08000000 + o)
    if h1 & 0xF800 == 0xF000 and h2 & 0xF800 == 0xF800:
        off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
        if off & 0x400000:
            off -= 0x800000
        calls.setdefault(0x08000000 + o + 4 + off, []).append(0x08000000 + o)
for o in range(0, len(rom) - 3, 4):
    w = struct.unpack_from("<I", rom, o)[0]
    if w & 1 and 0x08000000 <= w < 0x08000000 + END:
        words.setdefault(w & ~1, []).append(0x08000000 + o)


def owner(a):
    i = bisect.bisect_right(starts, a) - 1
    return starts[i] if i >= 0 else None


root, depth = int(sys.argv[2], 16) & ~1, int(sys.argv[3]) if len(sys.argv) > 3 else 12
seen, frontier = {root}, [root]
for d in range(depth):
    nxt = []
    for f in frontier:
        ptr = words.get(f, [])
        sites = calls.get(f, [])
        print("%s0x%08X  called from %s%s" % ("  " * d, f, " ".join("0x%08X(in 0x%08X)" % (s, owner(s)) for s in sites)
                                            or "-", ("  POINTER at " + " ".join("0x%08X" % p for p in ptr[:6]))
                                            if ptr else ""))
        for s in sites:
            g = owner(s)
            if g not in seen:
                seen.add(g)
                nxt.append(g)
    frontier = nxt
    if not frontier:
        break
