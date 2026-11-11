#!/usr/bin/env python3 -I
"""Metroid Fusion (USA, AMTE) door/connection census, read straight from the user's ROM.

Formats follow metroidret/mf (MIT): include/structs/connection.h (struct Door, 11 bytes, stored with stride 12),
include/constants/connection.h (door types), and the data-map offsets quoted in docs/research/01:
door tables start at file 0x3C0030, sAreaConnections at 0x3C8B90 ({srcArea, srcDoor, dstArea}, 0xFF-terminated),
sElevatorRoomPairs at 0x3C8BFC, sEventBasedConnections at 0x3C8C68 ({area, srcDoor, event, dstDoor}).
The per-area door pointer table is located by searching for a 7-entry pointer array whose first entry is 0x083C0030.
Prints counts only. Usage: python3 -I fusion_census.py <fusion.gba>
"""
import struct
import sys
from collections import Counter

BASE = 0x08000000
AREAS = ["Main Deck", "S1 SRX", "S2 TRO", "S3 PYR", "S4 AQA", "S5 ARC", "S6 NOC"]
EXPECTED_DOORS = [206, 116, 147, 91, 119, 125, 94]   # report 01 (data.yml)
TYPE_NAMES = {1: "AREA_CONNECTION", 2: "NO_HATCH", 3: "OPEN_HATCH", 4: "HATCH_CAN_LOCK"}


def main(argv):
    rom = open(argv[1], "rb").read()
    first = BASE + 0x3C0030
    needle = struct.pack("<I", first)
    hits = [i for i in range(0, len(rom) - 4, 4) if rom[i:i + 4] == needle]
    table = None
    for h in hits:
        ptrs = struct.unpack_from("<10I", rom, h)
        if all(BASE + 0x3C0000 <= p < BASE + 0x3C9000 for p in ptrs[:7]):
            table = (h, ptrs)
            break
    print("pointer-array hits for 0x083C0030:", [hex(BASE + h) for h in hits])
    if not table:
        print("door pointer table not found")
        return
    h, ptrs = table
    print(f"sAreaDoorPointers candidate @0x{BASE + h:08X}: " + " ".join(f"{p:08X}" for p in ptrs[:10]))
    total = Counter()
    conn_doors = {}
    for a in range(7):
        start = ptrs[a]
        # door count: next table start, else expected count
        n = EXPECTED_DOORS[a]  # tables are not stored in area order; use the decomp's sizes
        kinds = Counter()
        flags = Counter()
        conn_doors[a] = []
        for d in range(n):
            off = start - BASE + 12 * d  # 11 data bytes + 1 pad: 206*12 == 0x083C09D8-0x083C0030
            typ, src, x0, x1, y0, y1, dst, xe, ye = struct.unpack_from("<BBBBBBBbb", rom, off)
            kinds[TYPE_NAMES.get(typ & 0xF, f"t{typ & 0xF}")] += 1
            if typ & 0x20:
                flags["LOAD_EVENT_BASED_ROOM"] += 1
            if typ & 0x40:
                flags["DISPLAY_LOCATION_NAME"] += 1
            if typ & 0xF == 1:
                conn_doors[a].append((d, src))
        total.update(kinds)
        tail = rom[start - BASE + 12 * n: start - BASE + 12 * n + 12]
        print(f"{AREAS[a]:<10} doors {n:4d} {dict(kinds)} {dict(flags)} next-entry-type=0x{tail[0]:02X}")
    print("TOTAL", sum(total.values()), dict(total))

    # sAreaConnections
    off = 0x3C8B90
    conns = []
    while rom[off] != 0xFF and len(conns) < 40:
        conns.append(tuple(rom[off:off + 3]))
        off += 3
    print(f"sAreaConnections: {len(conns)} entries")
    by_pair = Counter((AREAS[s] if s < 7 else s, AREAS[t] if t < 7 else t) for s, d, t in conns)
    for k, v in sorted(by_pair.items(), key=str):
        print(f"  {k[0]} -> {k[1]}: {v}")
    # elevator room pairs (11 x ? bytes) - print raw count only
    ev = 0x3C8C68
    n_ev = 0
    while rom[ev] != 0xFF and n_ev < 64:
        n_ev += 1
        ev += 4
    print(f"sEventBasedConnections: {n_ev} entries before 0xFF")


if __name__ == "__main__":
    main(sys.argv)
