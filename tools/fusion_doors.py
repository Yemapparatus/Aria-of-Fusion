#!/usr/bin/env python3
"""Fusion door table helper for the Fusion crossing data (crossings/fusion.json). Reads the user's ROM; prints numbers
only, never ROM bytes.

    python3 tools/fusion_doors.py room AREA ROOM     # the doors of one room: index, type, trigger box, destination,
                                                     # and where Fusion's room load places Samus entering through it
    python3 tools/fusion_doors.py check              # validate crossings/fusion.json against the ROM

Door records are 12 bytes in sAreaDoorPointers[area] (vanilla 0x0879B894), mf include/structs/connection.h:
type, srcRoom, xStart, xEnd, yStart, yEnd, dstDoor, xExit (s8), yExit (s8). A list ends at type 0. Arrival position
(mf src/room.c, RoomReset): x = xStart*64 + (xExit+8)*4, y = (yEnd+1)*64 + yExit*4 - 1 (sub-pixels, 64 per block).
"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projconfig  # noqa: E402
import verify_roms  # noqa: E402

DOOR_TABLE = 0x0879B894
AREAS = 7                                   # Main Deck and Sectors 1-6 (test areas 7-9 are not crossing ends)
TYPES = {0: "NONE", 1: "AREA_CONNECTION", 2: "NO_HATCH", 3: "OPEN_HATCH", 4: "HATCH_CAN_LOCK"}


def doors(rom, area):
    """All door records of an area as dicts, in index order."""
    tab = struct.unpack_from("<I", rom, DOOR_TABLE - 0x08000000 + 4 * area)[0] - 0x08000000
    out, i = [], 0
    while rom[tab + 12 * i] != 0:
        o = tab + 12 * i
        t, room, x0, x1, y0, y1, dst = rom[o:o + 7]
        xe, ye = struct.unpack_from("<bb", rom, o + 7)
        out.append({"index": i, "type": t, "kind": TYPES.get(t & 0xF, "?"), "room": room, "x": [x0, x1],
                    "y": [y0, y1], "dst_door": dst, "exit": [xe, ye],
                    "arrive_xy": [x0 * 64 + (xe + 8) * 4, (y1 + 1) * 64 + ye * 4 - 1]})
        i += 1
    return out


def check(rom):
    with open(os.path.join(projconfig.ROOT, "crossings", "fusion.json"), encoding="utf-8") as f:
        d = json.load(f)
    problems = []
    for kind in ("arrivals", "exits"):
        for rec in d[kind]:
            what = "%s %s" % (kind[:-1], rec["name"])
            if not 0 <= rec["area"] < AREAS:
                problems.append("%s: area %d is not 0-6" % (what, rec["area"]))
                continue
            ds = doors(rom, rec["area"])
            if rec["door"] >= len(ds):
                problems.append("%s: area %d has no door %d" % (what, rec["area"], rec["door"]))
                continue
            dr = ds[rec["door"]]
            if dr["room"] != rec["room"]:
                problems.append("%s: door %d is in room %d, not %d" % (what, rec["door"], dr["room"], rec["room"]))
            if kind == "exits" and dr["type"] & 0xF != 1:
                problems.append("%s: door %d is %s; only AREA_CONNECTION exits are intercepted today"
                                % (what, rec["door"], dr["kind"]))
            if kind == "arrivals" and not (rec["security"] <= 4 or rec["security"] == 255):
                problems.append("%s: security must be 0-4 or 255" % what)
    return problems


def main(argv):
    rom = verify_roms.verified_rom("fusion")
    if argv[:1] == ["room"] and len(argv) == 3:
        area, room = int(argv[1], 0), int(argv[2], 0)
        for dr in doors(rom, area):
            if dr["room"] == room:
                print(json.dumps(dr))
        return 0
    if argv[:1] == ["check"]:
        p = check(rom)
        for x in p:
            print("problem:", x)
        print("crossings/fusion.json: %s" % ("OK" if not p else "%d problem(s)" % len(p)))
        return 1 if p else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
