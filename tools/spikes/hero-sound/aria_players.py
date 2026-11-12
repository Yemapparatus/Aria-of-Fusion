#!/usr/bin/env python3
"""hero-sound spike: Aria's song table by music player: ids, track counts, priorities, reverb bytes.

    python3 tools/spikes/hero-sound/aria_players.py [id ...]

Prints addresses and small integers only. Vanilla addresses (gSongTable 0x0827CD38, 8 B per id: header, ms, me)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tables import Rom, header  # noqa: E402


def main(argv):
    a = Rom("ARIA_ROM")
    by = {}
    for i in range(495):
        e = 0x0827CD38 + 8 * i
        h, ms = a.u32(e), a.u16(e + 4)
        d = header(a, h)
        by.setdefault(ms, []).append((i, h, d))
    for ms in sorted(by):
        rows = by[ms]
        ids = [r[0] for r in rows]
        tr = sorted({r[2]["tracks"] for r in rows})
        pr = sorted({r[2]["prio"] for r in rows})
        print("player %d: %d ids, %d..%d, tracks %r, priorities %r, reverb-bit ids %d" % (
            ms, len(ids), min(ids), max(ids), tr, pr, sum(1 for r in rows if r[2]["reverb"] & 0x80)))
    for x in argv:
        i = int(x, 0)
        e = 0x0827CD38 + 8 * i
        h = a.u32(e)
        d = header(a, h)
        print("  id %d (0x%X): header 0x%08X player %d tracks %d prio %d reverb 0x%02X" % (
            i, i, h, a.u16(e + 4), d["tracks"], d["prio"], d["reverb"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
