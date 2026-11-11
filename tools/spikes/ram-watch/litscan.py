#!/usr/bin/env python3
"""Independent check for docs/design/port-ram-watch.md: every aligned 32-bit word in a ROM that points into an
EWRAM range, bucketed by 0x400 (research only; prints counts and addresses, never ROM bytes beyond the word values).

    python3 tools/spikes/ram-watch/litscan.py fusion|aria LO HI
"""
import os
import struct
import sys
from collections import Counter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import projconfig  # noqa: E402

cfg = projconfig.load()
rom = open(projconfig.path(cfg, "FUSION_ROM" if sys.argv[1] == "fusion" else "ARIA_ROM"), "rb").read()
lo, hi = int(sys.argv[2], 16), int(sys.argv[3], 16)
hits = Counter()
where = {}
for o in range(0, len(rom) - 3, 4):
    w = struct.unpack_from("<I", rom, o)[0]
    if lo <= w <= hi:
        hits[w] += 1
        where.setdefault(w, []).append(0x08000000 + o)
for w in sorted(hits):
    print("0x%08X x%-3d at %s" % (w, hits[w], " ".join("0x%08X" % a for a in where[w][:4])))
