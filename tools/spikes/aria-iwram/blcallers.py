#!/usr/bin/env python3
"""Thumb BL call sites of given targets in the first MiB of a ROM (spike aria-iwram, research only; prints addresses).

    python3 tools/spikes/aria-iwram/blcallers.py aria|fusion TARGET [TARGET...]
"""
import os
import struct
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import projconfig  # noqa: E402

cfg = projconfig.load()
rom = open(projconfig.path(cfg, "FUSION_ROM" if sys.argv[1] == "fusion" else "ARIA_ROM"), "rb").read()
want = {int(a, 16) & ~1 for a in sys.argv[2:]}
found = {t: [] for t in want}
for o in range(0, 0x100000 - 2, 2):
    h1, h2 = struct.unpack_from("<HH", rom, o)
    if h1 & 0xF800 == 0xF000 and h2 & 0xF800 == 0xF800:
        off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
        if off & 0x400000:
            off -= 0x800000
        t = 0x08000000 + o + 4 + off
        if t in want:
            found[t].append(0x08000000 + o)
for t in sorted(found):
    print("0x%08X: %d BL sites %s" % (t, len(found[t]), " ".join("0x%08X" % a for a in found[t][:12])))
