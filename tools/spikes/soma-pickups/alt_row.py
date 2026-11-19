#!/usr/bin/env python3
"""soma-pickups spike (research only): is the BG row that MARS's alternate tank metatiles name (0x53 + k) used by
anything else in the rooms that hold a seed tank spot (docs/design/m8-soma-pickups.md 15)? For every such room of the
base (default the bare MARS base, the playtest image's): its four layers as the room load reads them (mf room.c
RoomLoadBackgrounds: BG0, BG1 and BG2 run-length coded metatile maps or an LZ77 tilemap, BG3 an LZ77 tilemap after a
4-byte head; mf struct RoomEntryRom), every metatile or tile entry used and the BG row it names. Prints, per room,
the spare row and every place that names it other than the alternate metatiles; and the tilesets' animated palette
(Fusion's AnimatedPaletteUpdate writes row 15). Nothing of the ROM is written anywhere.

    python3 tools/spikes/soma-pickups/alt_row.py [BASE]
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import fusion_base  # noqa: E402
import soma_pickups as SP  # noqa: E402

RLE, LZ = 1 << 4, 1 << 6                  # mf BG_PROP_RLE_COMPRESSED, BG_PROP_LZ77_COMPRESSED


def lz77(rom, o):
    """GBA BIOS LZ77 (type 0x10) at file offset o."""
    n = rom[o + 1] | rom[o + 2] << 8 | rom[o + 3] << 16
    o += 4
    out = bytearray()
    while len(out) < n:
        flags = rom[o]
        o += 1
        for b in range(8):
            if len(out) >= n:
                break
            if flags & (0x80 >> b):
                v = rom[o] << 8 | rom[o + 1]
                o += 2
                ln, d = (v >> 12) + 3, (v & 0xFFF) + 1
                for _ in range(ln):
                    out.append(out[-d])
            else:
                out.append(rom[o])
                o += 1
    return bytes(out[:n])


def main(base="mars"):
    rom = fusion_base.rom(base)
    seed = SP.load()
    entries, _ = SP.minor_table(rom, seed)
    rooms = sorted({(e[0], e[1]) for i, e, k in entries if k is not None})
    anim = {}
    total_hits = 0
    for area, room in rooms:
        entry = SP._ptr(rom, SP.ROOM_ENTRIES_PTRS + 4 * area) + 0x3C * room - 0x08000000
        ts = rom[entry]
        props = rom[entry + 1:entry + 5]
        tm = SP._ptr(rom, SP.TILESETS + 0x14 * ts + 12) + 2
        meta = lambda m: SP._u16s(rom, tm + 8 * m, 4)  # noqa: E731
        alt = meta(0x53)[0] >> 12
        anim[ts] = rom[SP.TILESETS - 0x08000000 + 0x14 * ts + 0x11]
        hits = []
        for layer, field in ((0, 0x08), (1, 0x0C), (2, 0x10)):
            prop = props[layer]
            p = SP._ptr(rom, entry + 0x08000000 + field)
            if layer == 1 or prop & RLE:
                w, h, vals = SP.rle_decode(rom, p)
                for m in sorted(set(vals)):
                    if m and m not in (0x53, 0x54, 0x55) and any(x >> 12 == alt for x in meta(m & 0x3FF)):
                        hits.append("BG%d metatile 0x%X" % (layer, m))
            elif prop & LZ:
                d = lz77(rom, p + 4 - 0x08000000)
                if any(struct.unpack_from("<H", d, i)[0] >> 12 == alt for i in range(0, len(d) - 1, 2)):
                    hits.append("BG%d (LZ77 tilemap)" % layer)
        p3 = SP._ptr(rom, entry + 0x08000000 + 0x18)
        d = lz77(rom, p3 + 4 - 0x08000000)
        used3 = {struct.unpack_from("<H", d, i)[0] >> 12 for i in range(0, len(d) - 1, 2)}
        if alt in used3:
            hits.append("BG3 names row %d (rows used %s)" % (alt, sorted(used3)))
        total_hits += len(hits)
        print("%d/%-3d tileset 0x%02X spare row %2d anim pal %d props %s %s" % (
            area, room, ts, alt, anim[ts], props.hex(), "; ".join(hits) if hits else "nothing else names it"))
    print("rooms", len(rooms), "rooms where something else names the spare row:", total_hits)


if __name__ == "__main__":
    main(*sys.argv[1:])
