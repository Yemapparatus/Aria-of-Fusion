#!/usr/bin/env python3
"""swap-anywhere spike (research only; batch 14, the broken blocks' check coverage). Reads a built image's Fusion rooms
(sAreaRoomEntryPointers 0x0879B8BC, 0x3C a room, the clipdata at +0x14: width, height, then Fusion's RLE of type 1,
mf room.c RoomRleDecompress) and lists, by MARS's ClipdataTile kind, the rooms of Main Deck and Sector 1 holding
breakable blocks, with each block's place. Prints numbers only; nothing is written.

    python3 tools/spikes/swap-anywhere/block_rooms.py IMAGE.gba
"""
import json
import struct
import sys

LEVELS = 0x0879B8BC
KINDS = {0x52: "weak-never", 0x53: "weak-reform", 0x54: "missile-never", 0x55: "bomb-never", 0x56: "bomb-reform",
         0x57: "pbomb", 0x58: "speed-noreform", 0x59: "screw", 0x5A: "crumble", 0x5B: "weak-noreform",
         0x5E: "missile-noreform", 0x6B: "speed-reform", 0x70: "vchain1", 0x74: "hchain1"}


def rle(rom, a, n):
    out = bytearray(2 * n)
    for pass_ in range(2):
        d = pass_
        kind = rom[a]
        a += 1
        if kind == 1:
            v = rom[a]; a += 1
            while v:
                if v & 0x80:
                    for _ in range(v & 0x7F):
                        out[d] = rom[a]; d += 2
                    a += 1
                else:
                    for _ in range(v):
                        out[d] = rom[a]; a += 1; d += 2
                v = rom[a]; a += 1
        else:
            v = rom[a] << 8 | rom[a + 1]; a += 2
            while v:
                if v & 0x8000:
                    for _ in range(v & 0x7FFF):
                        out[d] = rom[a]; d += 2
                    a += 1
                else:
                    for _ in range(v):
                        out[d] = rom[a]; a += 1; d += 2
                v = rom[a] << 8 | rom[a + 1]; a += 2
    return struct.unpack("<%dH" % n, bytes(out))


def main():
    rom = open(sys.argv[1], "rb").read()
    u32 = lambda a: struct.unpack_from("<I", rom, a - 0x08000000)[0]
    areas = [u32(LEVELS + 4 * i) for i in range(7)]
    found = {}
    for ai in (0, 1):
        base = areas[ai]
        nxt = min([x for x in areas if x > base] or [base + 0x3C * 100])
        for r in range((nxt - base) // 0x3C):
            e = base + 0x3C * r
            cp = u32(e + 0x14)
            if not 0x08000000 <= cp < 0x08000000 + len(rom):
                continue
            o = cp - 0x08000000
            w, h = rom[o], rom[o + 1]
            if not w or not h or w * h > 0x3000:
                continue
            try:
                tiles = rle(rom, o + 2, w * h)
            except IndexError:
                continue
            for i, v in enumerate(tiles):
                k = KINDS.get(v)
                if k:
                    found.setdefault(k, {}).setdefault("%d/%d" % (ai, r), []).append((i % w, i // w))
    summary = {k: {room: (len(v), v[:3]) for room, v in sorted(rooms.items())[:6]} for k, rooms in found.items()}
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
