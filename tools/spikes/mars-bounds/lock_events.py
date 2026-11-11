#!/usr/bin/env python3
"""Event-driven hatch locks at 0x083C8A5C that fall in a boundary room. Numbers only.

Vanilla: sHatchLockEvents[75], 4 bytes each (event, area, room + 1, hatch bits; mf include/structs/connection.h;
mf src/room_effect.c compares gCurrentRoom with room - 1).
MARS (src/nonlinear/room-states.s): its own DoorLockEvents, 15 records of 5 bytes (event, area, room + 1, bitmask,
value), read by MARS's replacement handler at 0x08063D40. Any ROM given on the command line is read as MARS.

    python3 tools/spikes/mars-bounds/lock_events.py [ROM]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bounds  # noqa: E402


def main(argv):
    v = bounds.verify_roms.verified_rom("fusion")
    roms = [("vanilla", v)] + [(p, open(p, "rb").read()) for p in argv]
    rooms = set()
    for b in bounds.boundaries(v):
        for a, d in b["ends"]:
            rooms.add((a, bounds.doors(v, a)[d][1]))
    for lab, r in roms:
        o = 0x083C8A5C - bounds.B
        hits = []
        if lab == "vanilla":
            for i in range(75):
                ev, a, rm1, bits = r[o + 4 * i:o + 4 * i + 4]
                if (a, rm1 - 1) in rooms:
                    hits.append({"i": i, "event": ev, "area": a, "room": rm1 - 1, "hatch_bits": bits})
        else:
            for i in range(15):
                ev, a, rm1, mask, val = r[o + 5 * i:o + 5 * i + 5]
                if (a, rm1 - 1) in rooms:
                    hits.append({"i": i, "event": ev, "area": a, "room": rm1 - 1, "mask": mask, "value": val})
        print(lab, "lock-event records in boundary rooms:", hits)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
