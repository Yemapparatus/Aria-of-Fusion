#!/usr/bin/env python3
"""aria_rooms.py - samus-collision spike. Reads every room's collision layer from the user's Aria of Sorrow (USA)
ROM the way the game's own lookup does (cvaos sub_08001A00 / sub_08001800, vanilla 0x08001A00 / 0x08001800), and

  * writes build/samus-collision/rooms.bin: one record per distinct collision layer, each cell already resolved to the
    byte the game would return (slope h-flip applied, block 0 resolved, clamp size), for the host C tests;
  * prints a census (JSON to build/samus-collision/census.json, summary to stdout): every collision byte value with
    counts over all 343 room headers and over the distinct layers, and the hard cases for Samus.

No ROM bytes are written to any file under version control; outputs go to build/ (git-ignored).
Standard library only. Usage: python3 -I aria_rooms.py [aria.gba] [out_dir]
"""
import glob
import json
import os
import struct
import sys
from collections import Counter, defaultdict

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
rom_path = sys.argv[1] if len(sys.argv) > 1 else glob.glob(os.path.join(ROOT, 'roms', 'aria-of-sorrow-usa', '*.gba'))[0]
out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'build', 'samus-collision')
os.makedirs(out_dir, exist_ok=True)
rom = open(rom_path, 'rb').read()
B = 0x08000000
u8 = lambda a: rom[a - B]
u16 = lambda a: struct.unpack_from('<H', rom, a - B)[0]
s16 = lambda a: struct.unpack_from('<h', rom, a - B)[0]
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


# The game decompresses the collision tileset to EWRAM 0x0200E0CC (cvaos code_08039340.c: LZ77UnCompWram(...,
# &gEwramData->unk_E0D0 - 4)) but sub_08001A00 indexes from 0x0200E0D0, so the first 4 decompressed bytes are skipped.
# collision_census.py (samus-in-aria) indexed from byte 0, which shifts every cell by 4 (one 8 px row).
DECOMP_SKIP = 4
ROOMS = 0x0850E9AC   # room header pointer list used by collision_census.py (samus-in-aria study), 343 entries
N_ROOMS = 343


def read_layer(meta):
    """Return (cw, ch, cells, info) with cells resolved exactly as sub_08001A00 returns them (box bitmap excluded)."""
    W, H, flags = u8(meta), u8(meta + 1), u16(meta + 2)
    cptr, tptr = u32(meta + 8), u32(meta + 12)
    comp = bool(flags & 2)
    coll = lz77(cptr) if comp else None
    bw = W * 8
    # sub_08001A00 clamps the cell coordinate: W*32 cells, or 30 when W == 1; H*32, or 26 when H == 1.
    cw = 30 if W == 1 else W * 32
    ch = 26 if H == 1 else H * 32
    idx0 = 0
    cells = bytearray(cw * ch)
    for cy in range(ch):
        for cx in range(cw):
            t = u16(tptr + 2 * ((cx >> 2) + (cy >> 2) * bw))
            idx = t & 0x3FFF
            if idx == 0:
                # sub_08001800 returns -1: the game reads the byte just before the tileset base. Uncompressed: the
                # ROM byte before [meta+8]. Compressed: EWRAM 0x0200E0CF = decompressed byte 3 (see DECOMP_SKIP).
                idx0 += 1
                b = coll[DECOMP_SKIP - 1] if comp else u8(cptr - 1)
            else:
                sx, sy = cx & 3, cy & 3
                if t & 0x4000:
                    sx = 3 - sx
                if t & 0x8000:
                    sy = 3 - sy
                o = (idx - 1) * 16 + sx + 4 * sy
                b = coll[DECOMP_SKIP + o] if comp else u8(cptr + o)
                # sub_08001A00: for slope cells (b & 0xC0) the block's h-flip toggles bit 2. The stored flip value is
                # (t & 0xC000) >> 12 (4 = h, 8 = v) and the v test is "& 3", so v-flip never changes the byte.
                if (b & 0xC0) and (t & 0x4000):
                    b ^= 4
            cells[cx + cy * cw] = b
    return cw, ch, bytes(cells), {'W': W, 'H': H, 'compressed': comp, 'idx0_cells': idx0,
                                  'idx0_byte': coll[DECOMP_SKIP - 1] if comp else u8(cptr - 1)}


layers = {}          # meta -> (cw, ch, cells, info)
room_meta = {}       # room index -> meta
room_entities = {}   # room index -> list of (type, subtype, x, y)
errors = []
for r in range(N_ROOMS):
    hdr = u32(ROOMS + 4 * r)
    try:
        meta = u32(u32(hdr + 8) + 8)
        if meta not in layers:
            layers[meta] = read_layer(meta)
        room_meta[r] = meta
    except Exception as e:  # noqa: BLE001 - census: report odd rooms
        errors.append({'room': r, 'header': hex(hdr), 'error': str(e)[:80]})
        continue
    ents = []
    try:
        p = u32(hdr + 0x14)
        while p and s16(p) != 0x7FFF and len(ents) < 200:
            ents.append((u8(p + 5), u8(p + 6), s16(p), s16(p + 2)))
            p += 12
    except Exception:  # noqa: BLE001
        pass
    room_entities[r] = ents

# ---- rooms.bin for the C tests: "ARCL", u32 count, then per layer: u32 meta, u16 cw, u16 ch, cells ----
with open(os.path.join(out_dir, 'rooms.bin'), 'wb') as f:
    f.write(b'ARCL' + struct.pack('<I', len(layers)))
    for meta, (cw, ch, cells, info) in sorted(layers.items()):
        f.write(struct.pack('<IHH', meta, cw, ch) + cells)

# ---- census ----
def is_slope(b):
    return bool(b & 0xC0)


val_layers = Counter()
val_rooms = Counter()
val_examples = defaultdict(list)
meta_rooms = defaultdict(list)
for r, m in room_meta.items():
    meta_rooms[m].append(r)
for m, (cw, ch, cells, info) in layers.items():
    c = Counter(cells)
    val_layers.update(c)
    for v in c:
        if len(val_examples[v]) < 4:
            val_examples[v].append(meta_rooms[m][0])
    for _ in meta_rooms[m]:
        val_rooms.update(c)


def describe(b):
    if b == 0:
        return 'air'
    if b == 0xFF:
        return 'full 16 px solid (special case 0xFF)'
    parts = []
    shape = b >> 4
    if is_slope(b):
        cls = {1: '1:1', 2: '1:2', 3: '1:4'}[b >> 6]
        base = (b & 0x30) >> 3
        kind = 'ceiling slope' if b & 2 else ('floor slope' if b & 1 else 'non-solid slope')
        rises = 'rises to the left (high on the left)' if not (b & 4) else 'rises to the right (high on the right)'
        if b & 2:
            rises = 'ceiling ' + ('drops to the right' if not (b & 4) else 'drops to the left')
        parts.append(f'{kind} {cls}, segment base {base} px, {rises}')
        if base + (7 >> ((b >> 6) - 1)) > 7:
            parts.append('ODD: surface offset can exceed 7 (h up to %d)' % (base + (7 >> ((b >> 6) - 1))))
    else:
        if b & 3 == 3:
            parts.append('solid (top, sides, bottom)')
        elif b & 1:
            parts.append('one-way floor (top only, drop-through)')
        elif b & 2:
            parts.append('bottom only')
        if b & 4:
            parts.append('floor-effect type %d (Soma code stores (b & 0x30) >> 4 when (b & 0xC4) == 4)' % ((b & 0x30) >> 4))
        if shape and not b & 4:
            parts.append(f'shape nibble {shape:X} on a flat cell (ignored by the probes)')
    if b & 8:
        parts.append('water')
    return '; '.join(parts) or 'no flags'


values = [{'value': '0x%02X' % v, 'cells_distinct_layers': val_layers[v], 'cells_all_rooms': val_rooms[v],
           'meaning': describe(v), 'example_rooms': val_examples[v]} for v in sorted(val_layers)]

# ---- hard cases ----
def solid_px(b, x, y):
    """Geometric solidity of pixel (x,y) inside cell byte b (x,y in 0..7). 'top' = floor-solid, 'bot' = ceiling."""
    if b == 0xFF:
        return True
    if is_slope(b):
        h = ((b & 0x30) >> 3) + (((7 - x) if b & 4 else x) >> ((b >> 6) - 1))
        if b & 2:
            return y <= h
        if b & 1:
            return y >= h
        return False
    return bool(b & 3)


hard = {'one_way_cells': 0, 'one_way_runs': 0, 'one_way_rooms': set(), 'water_cells': 0, 'water_rooms': set(),
        'effect_flat_cells': 0, 'effect_rooms': set(), 'slope_cells': Counter(), 'slope_rooms': defaultdict(set),
        'ceiling_slope_cells': 0, 'ceiling_slope_rooms': set(), 'odd_slope_cells': 0, 'odd_slope_rooms': set(),
        'thin_floor_cells': 0, 'thin_floor_rooms': set(),
        'tunnel8_runs': 0, 'tunnel16_runs': 0, 'tunnel8_rooms': set(), 'tunnel16_rooms': set(),
        'tunnel16_examples': [], 'tunnel8_examples': [],
        'wall_off16': 0, 'wall_faces': 0, 'floor_off16_standable': 0, 'floor_standable': 0}
for m, (cw, ch, cells, info) in layers.items():
    rid = meta_rooms[m][0]
    g = lambda cx, cy: cells[min(max(cx, 0), cw - 1) + min(max(cy, 0), ch - 1) * cw]
    flat_solid = lambda b: (not is_slope(b)) and (b & 2) or b == 0xFF   # bit 1 flat = wall/ceiling
    top_solid = lambda b: (b & 1) != 0                                   # anything one can stand on (or slope)
    empty = lambda b: not (b & 3) and not is_slope(b)
    for cy in range(ch):
        run = 0
        for cx in range(cw):
            b = cells[cx + cy * cw]
            if not is_slope(b) and b & 3 == 1:
                hard['one_way_cells'] += 1
                hard['one_way_rooms'].add(rid)
                run += 1
            else:
                if run:
                    hard['one_way_runs'] += 1
                run = 0
            if b & 8:
                hard['water_cells'] += 1
                hard['water_rooms'].add(rid)
            if not is_slope(b) and b & 4 and b != 0xFF:
                hard['effect_flat_cells'] += 1
                hard['effect_rooms'].add(rid)
            if is_slope(b):
                cls = {1: '1:1', 2: '1:2', 3: '1:4'}[b >> 6]
                hard['slope_cells'][cls] += 1
                hard['slope_rooms'][cls].add(rid)
                if b & 2:
                    hard['ceiling_slope_cells'] += 1
                    hard['ceiling_slope_rooms'].add(rid)
                if ((b & 0x30) >> 3) + (7 >> ((b >> 6) - 1)) > 7:
                    hard['odd_slope_cells'] += 1
                    hard['odd_slope_rooms'].add(rid)
            # thin floor: an 8 px thick solid slab (air above and below) that Samus can stand on
            if b == 3 and cy > 0 and cy < ch - 1 and empty(g(cx, cy - 1)) and empty(g(cx, cy + 1)):
                hard['thin_floor_cells'] += 1
                hard['thin_floor_rooms'].add(rid)
            # floor alignment (standable: 32 px of air above)
            if top_solid(b) and not is_slope(b) and cy >= 4 and all(empty(g(cx, cy - k)) for k in range(1, 5)):
                hard['floor_standable'] += 1
                hard['floor_off16_standable'] += (cy * 8) % 16 != 0
            if flat_solid(b) and cx > 0 and empty(g(cx - 1, cy)):
                hard['wall_faces'] += 1
                hard['wall_off16'] += (cx * 8) % 16 != 0
        if run:
            hard['one_way_runs'] += 1
    # horizontal tunnels: runs of >= 3 columns (24 px) where a floor is directly under an air gap of exactly 8 or 16
    # px capped by a ceiling. A 15 px tall morph ball fits 16, not 8.
    for gap in (8, 16):
        n = gap // 8
        for cy in range(1, ch - n):
            run = 0
            for cx in range(cw + 1):
                ok = False
                if cx < cw:
                    ok = (all(empty(g(cx, cy + k)) for k in range(n)) and (g(cx, cy + n) & 1)
                          and flat_solid(g(cx, cy - 1)))
                if ok:
                    run += 1
                else:
                    if run >= 3:
                        hard['tunnel%d_runs' % gap] += 1
                        hard['tunnel%d_rooms' % gap].add(rid)
                        ex = hard['tunnel%d_examples' % gap]
                        if len(ex) < 6:
                            ex.append({'room': rid, 'x_px': (cx - run) * 8, 'y_px': cy * 8, 'len_px': run * 8})
                    run = 0

# platform-like entities: special objects whose update registers a standable platform via the platform register
# (vanilla 0x08021278; callers read in ref/cvaos asm: Object0D, 1B, 22, 29, 2A, 32, 35 among others)
PLATFORM_OBJECTS = {0x0D, 0x1B, 0x22, 0x29, 0x2A, 0x32, 0x35}
plat = Counter()
plat_rooms = defaultdict(list)
for r, ents in room_entities.items():
    for t, st, x, y in ents:
        if t == 2 and st in PLATFORM_OBJECTS:
            plat[st] += 1
            if len(plat_rooms[st]) < 5 and r not in plat_rooms[st]:
                plat_rooms[st].append(r)

for k in list(hard):
    if isinstance(hard[k], set):
        hard[k] = {'rooms': len(hard[k]), 'examples': sorted(hard[k])[:8]}
    elif isinstance(hard[k], defaultdict):
        hard[k] = {kk: {'rooms': len(v), 'examples': sorted(v)[:8]} for kk, v in hard[k].items()}
hard['slope_cells'] = dict(hard['slope_cells'])
hard['platform_objects'] = {'0x%02X' % k: {'count': v, 'example_rooms': plat_rooms[k]} for k, v in sorted(plat.items())}

census = {
    'rooms_listed': N_ROOMS, 'rooms_parsed': len(room_meta), 'distinct_layers': len(layers), 'errors': errors,
    'compressed_layers': sum(1 for v in layers.values() if v[3]['compressed']),
    'idx0_cells': sum(v[3]['idx0_cells'] for v in layers.values()),
    'idx0_bytes_uncompressed': dict(Counter(str(v[3]['idx0_byte']) for v in layers.values()
                                            if v[3]['idx0_cells'])),
    'values': values, 'hard_cases': hard,
}
with open(os.path.join(out_dir, 'census.json'), 'w') as f:
    json.dump(census, f, indent=1)

print('rooms listed %d, parsed %d, distinct collision layers %d, errors %s' % (N_ROOMS, len(room_meta), len(layers), errors))
print('compressed layers', census['compressed_layers'], 'block-0 cells', census['idx0_cells'],
      'block-0 byte values', census['idx0_bytes_uncompressed'])
print('%-6s %10s %10s  %s' % ('value', 'layers', 'all rooms', 'meaning'))
for v in values:
    print('%-6s %10d %10d  %s' % (v['value'], v['cells_distinct_layers'], v['cells_all_rooms'], v['meaning']))
print(json.dumps(hard, indent=1))
