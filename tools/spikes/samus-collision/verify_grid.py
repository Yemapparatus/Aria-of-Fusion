#!/usr/bin/env python3
"""verify_grid.py - independent re-measurement of the floor-grid census in port-samus-collision.md.

Written separately from aria_rooms.py (its own LZ77 and cell reader). For every distinct collision layer it counts
standable flat floors by y mod 16 twice: reading the decompressed tileset from byte 4 (the game's base 0x0200E0D0,
data decompressed to 0x0200E0CC) and from byte 0 (the earlier collision_census.py). Two standability rules:
  new: flat floor-solid cell (bit 0) with 4 clear cells (32 px) above (aria_rooms.py's rule);
  old: collision_census.py's rule (flat cell with bit 0 or 1, clearance >= 32 px or open to the room top).
Also writes build/verify-samus-collision/floors.json: candidate floors for the emulator check (emu_floors.py).
Prints counts only; no ROM bytes. Usage: python3 -I verify_grid.py [aria.gba]
"""
import glob
import json
import os
import struct
import sys
from collections import Counter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
rom = open(sys.argv[1] if len(sys.argv) > 1 else
           glob.glob(os.path.join(ROOT, 'roms', 'aria-of-sorrow-usa', '*.gba'))[0], 'rb').read()
OUT = os.path.join(ROOT, 'build', 'verify-samus-collision')
os.makedirs(OUT, exist_ok=True)


def w32(a):
    return struct.unpack_from('<I', rom, a & 0x1FFFFFF)[0]


def unlz(a):
    o = a & 0x1FFFFFF
    n = w32(a) >> 8
    o += 4
    d = bytearray()
    while len(d) < n:
        f = rom[o]
        o += 1
        for i in range(7, -1, -1):
            if len(d) >= n:
                break
            if (f >> i) & 1:
                v = rom[o] << 8 | rom[o + 1]
                o += 2
                L, D = (v >> 12) + 3, (v & 0xFFF) + 1
                for _ in range(L):
                    d.append(d[-D])
            else:
                d.append(rom[o])
                o += 1
    return bytes(d)


def grid(meta, skip):
    W, H = rom[meta & 0x1FFFFFF], rom[(meta & 0x1FFFFFF) + 1]
    fl = struct.unpack_from('<H', rom, (meta & 0x1FFFFFF) + 2)[0]
    cp, tp = w32(meta + 8), w32(meta + 12)
    data = unlz(cp)[skip:] if fl & 2 else rom[cp & 0x1FFFFFF:]
    bw = W * 8
    cw, ch = W * 32, H * 32
    g = []
    for cy in range(ch):
        row = []
        for cx in range(cw):
            t = struct.unpack_from('<H', rom, (tp & 0x1FFFFFF) + 2 * ((cx >> 2) + (cy >> 2) * bw))[0]
            i = t & 0x3FFF
            if not i:
                row.append(0)
                continue
            sx = (3 - (cx & 3)) if t & 0x4000 else cx & 3
            sy = (3 - (cy & 3)) if t & 0x8000 else cy & 3
            k = (i - 1) * 16 + sx + 4 * sy
            row.append(data[k] if k < len(data) else 0)
        g.append(row)
    return W, H, g


def floors(g, rule):
    ch, cw = len(g), len(g[0])
    clear = lambda b: (b & 0xF7) == 0          # air or water only
    out = []
    for cy in range(1, ch):
        for cx in range(cw):
            b = g[cy][cx]
            if b & 0xC0:
                continue
            if rule == 'new':
                ok = (b & 1) and cy >= 4 and all(clear(g[cy - k][cx]) for k in range(1, 5))
            else:
                if not (b & 3) or not clear(g[cy - 1][cx]):
                    continue
                k = cy - 1
                while k >= 0 and clear(g[k][cx]):
                    k -= 1
                ok = k < 0 or (cy - 1 - k) * 8 >= 32
            if ok:
                out.append((cx, cy))
    return out


ROOMS = 0x0850E9AC
metas, room_of = [], {}
for r in range(343):
    try:
        m = w32(w32(w32(ROOMS + 4 * r) + 8) + 8)
        if 0x08000000 <= m < 0x0A000000 and m not in room_of:
            room_of[m] = r
            metas.append(m)
    except Exception:  # noqa: BLE001
        pass

res = {}
cands = []
for skip in (4, 0):
    for rule in ('new', 'old'):
        c = Counter()
        for m in metas:
            try:
                W, H, g = grid(m, skip)
            except Exception:  # noqa: BLE001
                continue
            for cx, cy in floors(g, rule):
                c[(cy * 8) % 16] += 1
        tot = sum(c.values())
        res['skip%d_%s' % (skip, rule)] = {'cells': tot, 'off16': c[8], 'pct_off16': round(100 * c[8] / tot, 2)}
        print('skip %d rule %s: standable %d, off the 16 px grid %d (%.1f%%)' % (skip, rule, tot, c[8], 100 * c[8] / tot))

# emulator candidates: per room, flat floor cells where the byte-4 and byte-0 readings disagree about the floor
# height in that column, with a clear 6-cell column above (so Soma, 1 screen tall rooms aside, falls straight down).
for m in metas:
    W, H, g4 = grid(m, 4)
    _, _, g0 = grid(m, 0)
    f4 = set(floors(g4, 'new'))
    for cx, cy in sorted(f4, key=lambda p: (p[1] % 2 == 0, p)):
        if cx < 4 or cx > W * 32 - 5 or cy < 8 or g4[cy][cx] != 3:   # solid floors only (one-way ones are
            continue                                                      # passed by a falling spawn, see doc)
        col_ok = all((g4[cy - k][cx + dx] & 0xF7) == 0 and g4[cy][cx + dx] == g4[cy][cx]
                     for k in range(1, 7) for dx in (-1, 0, 1))
        if not col_ok:
            continue
        # solid floor the byte-0 reading would predict for the same column, falling from 40 px above
        y0 = next((y for y in range(cy - 5, len(g0)) if g0[y][cx] & 2), None)
        cands.append({'room_index': room_of[m], 'meta': '0x%08X' % m, 'cx': cx, 'cy': cy,
                      'floor_top_px': cy * 8, 'floor_top_px_byte0_reading': None if y0 is None else y0 * 8,
                      'mod16': (cy * 8) % 16})
        break
with open(os.path.join(OUT, 'floors.json'), 'w') as f:
    json.dump({'census': res, 'candidates': cands}, f, indent=1)
print('candidates', len(cands))
