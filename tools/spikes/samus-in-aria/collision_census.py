#!/usr/bin/env python3
"""collision_census.py - samus-in-aria spike. Static census of Aria of Sorrow (USA) room collision, read the
way the game's own lookup reads it (FUN_08001800 / FUN_08001A00, disassembled in the study):

  * a room's collision layer is the first entry of its layer list (room header +0x08, 12-byte entries,
    metadata pointer at entry +0x08; checked in the emulator: bgInfo[1] metadata == layer-list entry 0);
  * metadata: +0 width (screens), +1 height (screens), +2 flags (bit 1: collision tileset is LZ77),
    +8 collision tileset pointer, +0xC tile-data pointer (u16 per 32x32 block, bit14 h-flip, bit15 v-flip);
  * collision byte for 8x8 cell (cx,cy): tileset[(idx-1)*16 + (cx&3) + 4*(cy&3)] (flips mirror the sub-cell).

It prints aggregate numbers only (no ROM bytes): per-shape histogram, how many 32-px blocks are internally
non-uniform, floor-surface and wall-edge alignment modulo 16 px, and vertical clearance above floors.
Standard library only. Usage: python3 -I collision_census.py <aria.gba>
"""
import struct
import sys
from collections import Counter

rom = open(sys.argv[1], 'rb').read()
B = 0x08000000
u8 = lambda a: rom[a - B]
u16 = lambda a: struct.unpack_from('<H', rom, a - B)[0]
u32 = lambda a: struct.unpack_from('<I', rom, a - B)[0]


def lz77(a):
    hdr = u32(a)
    assert hdr & 0xFF == 0x10, hex(hdr)
    size = hdr >> 8
    out = bytearray()
    p = a - B + 4
    while len(out) < size:
        flags = rom[p]; p += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if flags & (0x80 >> bit):
                b0, b1 = rom[p], rom[p + 1]; p += 2
                n = (b0 >> 4) + 3
                disp = ((b0 & 0xF) << 8 | b1) + 1
                for _ in range(n):
                    out.append(out[-disp])
            else:
                out.append(rom[p]); p += 1
    return bytes(out)


ROOMS = 0x0850E9AC
N_ROOMS = 343
shape_hist = Counter()
floor_mod = Counter()
stand_floor_mod = Counter()
wall_mod = Counter()
clearance = Counter()
blocks = nonuni = 0
rooms_ok = 0
errors = []
seen_layers = set()
for r in range(N_ROOMS):
    hdr = u32(ROOMS + 4 * r)
    try:
        ll = u32(hdr + 8)
        meta = u32(ll + 8)
        if meta in seen_layers:
            continue
        seen_layers.add(meta)
        W, H, flags = u8(meta), u8(meta + 1), u16(meta + 2)
        cptr, tptr = u32(meta + 8), u32(meta + 12)
        coll = lz77(cptr) if flags & 2 else rom[cptr - B:cptr - B + 0x4000]
        bw, bh = W * 8, H * 8
        tiles = struct.unpack_from('<%dH' % (bw * bh), rom, tptr - B)
    except Exception as e:  # noqa: BLE001 - census: skip odd rooms, report count
        errors.append((r, hex(hdr), str(e)[:60]))
        continue
    rooms_ok += 1
    cw, ch = bw * 4, bh * 4

    def cell(cx, cy):
        if cx < 0 or cy < 0 or cx >= cw or cy >= ch:
            return 0x03  # outside: treat as solid
        t = tiles[(cx >> 2) + (cy >> 2) * bw]
        idx = t & 0x3FFF
        if not idx:
            return 0
        sx, sy = cx & 3, cy & 3
        if t & 0x4000:
            sx = 3 - sx
        if t & 0x8000:
            sy = 3 - sy
        o = (idx - 1) * 16 + sx + 4 * sy
        return coll[o] if o < len(coll) else 0

    grid = [[cell(cx, cy) for cx in range(cw)] for cy in range(ch)]
    for by in range(bh):
        for bx in range(bw):
            vals = {grid[by * 4 + sy][bx * 4 + sx] for sy in range(4) for sx in range(4)}
            blocks += 1
            nonuni += len(vals) > 1
    solid = lambda b: (b >> 4) < 4 and (b & 3) != 0      # flat cell with a top (bit0) or full (bit1)
    empty = lambda b: (b & 0xF7) == 0                     # air or water-only
    for cy in range(ch):
        for cx in range(cw):
            b = grid[cy][cx]
            shape_hist[(b >> 4, b & 0xF)] += 1
            if solid(b) and cy > 0 and empty(grid[cy - 1][cx]):
                floor_mod[(cy * 8) % 16] += 1
                k = cy - 1
                while k >= 0 and empty(grid[k][cx]):
                    k -= 1
                clr = (cy - 1 - k) * 8
                if k >= 0:  # bounded clearance only
                    clearance[min(clr, 64)] += 1
                if k < 0 or clr >= 32:  # room for a standing Samus (31 px)
                    stand_floor_mod[(cy * 8) % 16] += 1
            if (b & 2) and (b >> 4) < 4 and cx > 0 and empty(grid[cy][cx - 1]):
                wall_mod[(cx * 8) % 16] += 1

def pct(c):
    t = sum(c.values()) or 1
    return {k: f'{v} ({100 * v / t:.1f}%)' for k, v in sorted(c.items())}

print('rooms parsed:', rooms_ok, 'distinct collision layers:', len(seen_layers), 'errors:', len(errors), errors[:3])
print('32px blocks:', blocks, 'non-uniform (8px detail inside):', nonuni, f'({100 * nonuni / max(blocks, 1):.1f}%)')
shape_names = {0: 'flat', 1: 'flat?', 2: 'half/conveyor', 3: 'half/conveyor', 4: 'slope 1:1 (8px)', 8: 'slope 1:2 lo', 10: 'slope 1:2 hi'}
by_shape = Counter()
for (s, lo), n in shape_hist.items():
    if s or lo:
        by_shape[s] += n
print('non-air cells by shape nibble:', {f'{s:X} {shape_names.get(s, "slope 1:4" if s >= 12 else "?")}': n for s, n in sorted(by_shape.items())})
print('low-nibble flags among non-air (bit0 top, bit1 solid, bit2 effect/flip, bit3 water):',
      dict(sorted(Counter(lo for (s, lo), n in shape_hist.items() for _ in range(n) if s or lo).items())))
print('floor surfaces by y mod 16:', pct(floor_mod))
print('floor surfaces with >= 32 px clearance by y mod 16:', pct(stand_floor_mod))
print('left wall faces by x mod 16:', pct(wall_mod))
print('bounded vertical clearance above floor cells (px, 64 = 64+):', pct(clearance))
