#!/usr/bin/env python3
"""soma-menu spike (research only): checks where the pause menu's VRAM and palette come from in Aria's ROM, against
the dumps of aria_menu_probe.py (build/soma-menu/probe/). Prints only addresses, sizes and match counts; no ROM byte
is written anywhere.

    python3 tools/spikes/soma-menu/verify_sources.py

Checks (vanilla Aria bus addresses; the user's ROM through tools/soma_pickups.aria_rom()):
- the menu's BG tiles 0x0815E02C (GFX header: byte 0 = 1 LZ77 through a pointer, size byte 3 << 9) at VRAM 0x06000000
  and 0x0827B200 at 0x0600A000 (sub_08047684);
- BG1's map: the page's layer record (0x085254A0 table; width/height in 256-px screens, flags, LZ77 32x32-px block set
  at +4, block map at +0xC) expanded as Aria's sub_0803F710 does, against screen block 29 (0x0600E800);
- the OBJ tiles 0x082052D8 against OBJ VRAM 0x06010000.
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
import soma_pickups as P  # noqa: E402

PROBE = os.path.normpath(os.path.join(TOOLS, "..", "build", "soma-menu", "probe"))
B = 0x08000000


def lz77(rom, addr):
    """GBA BIOS LZ77 (type 0x10)."""
    p = addr - B
    hdr = struct.unpack_from("<I", rom, p)[0]
    assert hdr & 0xF0 == 0x10, hex(hdr)
    size, out, p = hdr >> 8, bytearray(), p + 4
    while len(out) < size:
        flags = rom[p]
        p += 1
        for i in range(8):
            if len(out) >= size:
                break
            if flags & (0x80 >> i):
                b1, b2 = rom[p], rom[p + 1]
                p += 2
                n, d = (b1 >> 4) + 3, ((b1 & 15) << 8 | b2) + 1
                for _ in range(n):
                    out.append(out[-d])
            else:
                out.append(rom[p])
                p += 1
    return bytes(out)


def gfx(rom, addr):
    """Aria's GFX record (sub_0803FD9C): data and size."""
    h = rom[addr - B:addr - B + 4]
    size = h[3] << 9 if h[1] in (0, 4) else 0x4000
    if h[0] == 1:
        data = lz77(rom, struct.unpack_from("<I", rom, addr - B + 4)[0])[4:]
    else:
        data = rom[addr - B + 4:addr - B + 4 + size]
    return h, data[:size]


def bg1_map(rom, rec):
    """The BG1 screen a page's layer record makes (sub_0803F8A8 -> sub_0803F710 -> sub_08001994, read)."""
    w, h, flags, tiles_p, _, map_p = struct.unpack_from("<BBHIII", rom, rec - B)
    blocks = lz77(rom, tiles_p) if flags & 2 else rom[tiles_p - B:]
    blocks = blocks[4:] if flags & 2 else blocks          # the decompressed set starts 4 bytes early (A108 - 2)
    cells = {}
    for ty in range(32):
        for tx in range(32):
            e = struct.unpack_from("<H", rom, map_p - B + 2 * ((tx >> 2) + ((ty >> 2) << 3) * w))[0]
            n = e & 0x3FFF
            if not n:
                cells[(tx, ty)] = 0
                continue
            x, y = tx & 3, ty & 3
            if e & 0x4000:
                x = 3 - x
            if e & 0x8000:
                y = 3 - y
            v = struct.unpack_from("<H", blocks, 2 * ((n - 1) * 16 + x + y * 4))[0]
            cells[(tx, ty)] = v ^ ((e & 0xC000) >> 4)     # the block's flips folded into the tile's (<< 8 of >> 12)
    return (w, h, flags, hex(tiles_p), hex(map_p), len(blocks) // 32), cells


def main():
    rom = P.aria_rom()
    vram = open(os.path.join(PROBE, "01-main", "vram.bin"), "rb").read()
    for addr, dst in ((0x0815E02C, 0x0000), (0x0827B200, 0xA000)):
        h, data = gfx(rom, addr)
        same = sum(1 for i in range(0, len(data), 32) if vram[dst + i:dst + i + 32] == data[i:i + 32])
        print("BG gfx %08X hdr %s -> VRAM %08X: %d bytes, %d of %d tiles equal (main page)"
              % (addr, h.hex(), 0x06000000 + dst, len(data), same, len(data) // 32))
    steps = {"01-main": -1, "02-soulset": 0, "16-equip": 1, "22-item": 2, "25-ability": 3}
    for step, cur in steps.items():
        rec = struct.unpack_from("<I", rom, 0x085254A0 - B + 4 * (cur + 1))[0]
        info, cells = bg1_map(rom, rec)
        v = open(os.path.join(PROBE, step, "vram.bin"), "rb").read()
        same = sum(1 for (tx, ty), e in cells.items() if struct.unpack_from("<H", v, 0xE800 + 2 * (ty * 32 + tx))[0] == e)
        print("BG1 %-11s record %08X %r: %d of 1024 map cells equal" % (step, rec, info, same))
    h, data = gfx(rom, 0x082052D8)
    v = open(os.path.join(PROBE, "05-red-list", "vram.bin"), "rb").read()
    obj = v[0x10000:0x18000]
    same = [i // 32 for i in range(0, len(data), 32) if data[i:i + 32] in (obj[j:j + 32] for j in range(0, 0x8000, 32))
            and any(data[i:i + 32])]
    print("OBJ gfx 082052D8 hdr %s: %d bytes; %d non-empty source tiles found somewhere in OBJ VRAM (SOULSET)"
          % (h.hex(), len(data), len(same)))


if __name__ == "__main__":
    main()
