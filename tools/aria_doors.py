#!/usr/bin/env python3
"""aria_doors.py - Aria room and door records, for writing crossings/aria.json (Aria track, M1).

    python3 tools/aria_doors.py room SS-RR            # the room header address and its door records
    python3 tools/aria_doors.py into SS-RR            # every door record in the castle that leads into room SS-RR

Reads the user's vanilla Aria ROM (checked against layout.json) and prints VANILLA addresses and the decoded numbers
the arrival and exit records need: the door record address (an exit's "door"), its trigger cell, its destination room
and the destination camera (+0x0A/+0x0C, an arrival's cam_x/cam_y). Nothing else of the ROM is printed.

What it cannot give, and was measured in the emulator instead (docs/design/m1-aria-track.md): the player's screen
position, facing and the current sector/room bytes after a door entry.
Record layouts (VERIFIED by this tool resolving every door to a room header; DS aos-kb.md section 5, DSVEdit):
room header +0x18 door list, +0x1C u16 door count; door record 16 bytes: +0 destination room header, +4/+5 s8 trigger
cell x/y (screens; -1 or the room width/height = beyond an edge), +0x0A/+0x0C u16 destination camera x/y.
"""
import struct
import sys

import verify_roms

SECTOR_TABLE_PTR = 0x08001990     # literal of GetRoomPointer (0x08001980): the word there points at the sector list
# Rooms per sector (aos-kb.md section 5, VERIFIED there by a scan of the clean ROM; 343 rooms in all).
ROOM_COUNTS = (45, 17, 22, 29, 22, 15, 35, 56, 23, 26, 12, 41)
ROM = 0x08000000


class Aria:
    def __init__(self):
        self.b = verify_roms.verified_rom("aria")

    def w(self, a):
        return struct.unpack_from("<I", self.b, a - ROM)[0]

    def h(self, a):
        return struct.unpack_from("<H", self.b, a - ROM)[0]

    def s8(self, a):
        return struct.unpack_from("<b", self.b, a - ROM)[0]

    def rooms(self):
        """{(sector, room): header address}."""
        lst = self.w(SECTOR_TABLE_PTR)
        return {(s, r): self.w(self.w(lst + 4 * s) + 4 * r) for s, n in enumerate(ROOM_COUNTS) for r in range(n)}

    def doors(self, room):
        lst, n = self.w(room + 0x18), self.h(room + 0x1C)
        return [{"index": i, "record": lst + 16 * i, "dest": self.w(lst + 16 * i),
                 "cell": (self.s8(lst + 16 * i + 4), self.s8(lst + 16 * i + 5)),
                 "dest_camera": (self.h(lst + 16 * i + 10), self.h(lst + 16 * i + 12))} for i in range(n)]


def name(key):
    return "%02d-%02d" % key


def parse(s):
    a, b = s.split("-")
    return int(a), int(b)


def main(argv):
    if len(argv) != 2 or argv[0] not in ("room", "into"):
        raise SystemExit(__doc__)
    A = Aria()
    rooms = A.rooms()
    by_ptr = {p: k for k, p in rooms.items()}
    key = parse(argv[1])
    if key not in rooms:
        raise SystemExit("no room %s" % argv[1])
    if argv[0] == "room":
        print("room %s header 0x%08X" % (name(key), rooms[key]))
        for d in A.doors(rooms[key]):
            print("  door %d record 0x%08X cell %s -> %s camera %s" % (
                d["index"], d["record"], d["cell"], name(by_ptr[d["dest"]]) if d["dest"] in by_ptr else
                "0x%08X" % d["dest"], d["dest_camera"]))
    else:
        for k, p in sorted(rooms.items()):
            for d in A.doors(p):
                if d["dest"] == rooms[key]:
                    print("from %s door %d record 0x%08X cell %s: camera %s (arrival cam_x/cam_y)" % (
                        name(k), d["index"], d["record"], d["cell"], d["dest_camera"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
