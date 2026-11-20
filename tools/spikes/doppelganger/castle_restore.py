#!/usr/bin/env python3
"""doppelganger spike (research only, docs/design/m10-doppelganger.md): does closing Aria's own pause menu put back BG
VRAM that the menu's pages leave unnamed? Junk is written into candidate ranges while the menu is up; after it closes
each range is compared with the room's own bytes from before it opened. Several castle rooms.

    python3 tools/spikes/doppelganger/castle_restore.py

Outputs under build/doppelganger/castle-restore/ (git-ignored). One tracer session (under 60 s). Vanilla addresses.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

RANGES = [(0x06002000, 0x2000), (0x06004000, 0x4000), (0x06007E00, 0x200)]


def press(t, k, n):
    t.keys(k)
    t.run(2)
    t.keys("none")
    t.run(n)


def main():
    lab = L.Lab("castle-restore", None, variant="lab-spear")
    lab.out = os.path.join(L.OUT, "..", "doppelganger", "castle-restore")
    os.makedirs(lab.out, exist_ok=True)
    t, res = lab.t, {}
    try:
        lab.new_soma()
        for arr in (0x8001, 0x8003):
            lab.aria_goto(arr)
            t.run(20)
            before = {a: t.mem(a, n) for a, n in RANGES}
            press(t, "START", 80)
            press(t, "A", 70)
            for a, n in RANGES[:2]:
                for o in range(0, n, 4):
                    pass
            # junk: one word per tile row in each range (enough to see a reload)
            for a, n in RANGES:
                for o in range(0, n, 32):
                    t.write(a + o, 32, 0x5A5A5A5A)
            press(t, "B", 70)
            press(t, "B", 90)
            after = {a: t.mem(a, n) for a, n in RANGES}
            res["%04X" % arr] = {"%08X" % a: {"same": before[a] == after[a],
                                             "junk_left": sum(1 for o in range(0, n, 32)
                                                              if after[a][o:o + 4] == b"\x5a\x5a\x5a\x5a"),
                                             "nonzero_before": sum(1 for o in range(0, n, 32)
                                                                   if any(before[a][o:o + 32]))}
                                 for a, n in RANGES}
            t.shot(os.path.join(lab.out, "closed-%04X.png" % arr))
    finally:
        lab.close()
    with open(os.path.join(lab.out, "result.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
