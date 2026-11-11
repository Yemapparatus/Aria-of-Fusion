#!/usr/bin/env python3
"""emu_floors.py - emulator half of the independent verification of port-samus-collision.md.

Vanilla Aria in the runner (AoS mode), one session under 60 s. Starts from the soma-in-fusion control savestate
(build/soma-in-fusion/aria-control.state, copied to a space-free path given as argument 1), then for each chosen floor
from build/verify-samus-collision/floors.json (verify_grid.py) teleports Soma above it (the room-change request used by
tools/spikes/world-interleave/aria_dance_hall_arrival.py), lets him fall and settle, and records his feet height in
room pixels (player y + BG1 camera y) and that height mod 16. It also compares the game's collision buffer in EWRAM
(from 0x0200E0CC) with verify_grid.py's own decompression, at offsets 0 and 4. Prints and writes numbers only.
Usage: python3 -I emu_floors.py STATE_COPY [room_index ...]
"""
import json
import os
import struct
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emu  # noqa: E402
sys.argv, _args = sys.argv[:1], sys.argv[1:]
import verify_grid as V  # noqa: E402  (re-runs the census quickly; ~3 s)

STATE = _args[0]
PICK = [int(a) for a in _args[1:]]
PLAYER, CAM = 0x020004E4, 0x0200A098
ROOM, MENU, SUB = 0x02000088, 0x02000064, 0x02000065
OUT = os.path.join(ROOT, 'build', 'verify-samus-collision')

cands = {c['room_index']: c for c in json.load(open(os.path.join(OUT, 'floors.json')))['candidates']}
r = emu.Runner(V.glob.glob(os.path.join(ROOT, 'roms', 'aria-of-sorrow-usa', '*.gba'))[0], aos=True, timeout=58)
res = []
try:
    r.cmd('loadstate "%s"' % STATE)
    r.cmd('run 10')
    for ri in PICK:
        c = cands[ri]
        hdr = V.w32(V.ROOMS + 4 * ri)
        x, y = c['cx'] * 8 + 4, c['floor_top_px'] - 40
        r.cmd('write 0x%X 32 %d' % (0x020003F8, hdr))
        r.cmd('write 0x%X 32 0' % 0x020003FC)
        r.cmd('write 0x%X 32 %d' % (0x02000400, x | (y << 16)))
        r.cmd('write 0x%X 8 0' % SUB)
        r.cmd('write 0x%X 8 8' % MENU)
        met = r.cmd('until 600 0x%X 32 == %d' % (ROOM, hdr)).get('met')
        r.cmd('run 90')
        sx, sy = (r.read(PLAYER + 0x40), r.read(PLAYER + 0x44))
        cx_, cy_ = r.read(CAM), r.read(CAM + 4)
        sgn = lambda v: v - (1 << 32) if v >= 1 << 31 else v
        px, py = (sgn(sx) + sgn(cx_)) / 65536, (sgn(sy) + sgn(cy_)) / 65536
        meta = r.read(0x0200A094)
        buf = bytes.fromhex(r.cmd('readbytes 0x%X %d' % (0x0200E0CC, 512))['hex'])
        data = V.unlz(V.w32(meta + 8))
        match_at_cc = sum(a == b for a, b in zip(buf, data[:512]))
        r.shot(os.path.join(OUT, 'room%03d.png' % ri))
        row = {'room_index': ri, 'entered': met, 'menu': r.read(MENU, 8), 'meta_ok': '0x%08X' % meta == c['meta'],
               'spawn_px': [x, y], 'feet_px': [px, py], 'feet_y_mod16': py % 16,
               'predicted_floor_top_byte4': c['floor_top_px'], 'predicted_floor_top_byte0': c['floor_top_px_byte0_reading'],
               'ewram_0x0200E0CC_equals_decompressed_bytes': '%d/512' % match_at_cc, 'fail': r.fail}
        res.append(row)
        print(json.dumps(row))
finally:
    r.close() if hasattr(r, 'close') else r.p.kill()
with open(os.path.join(OUT, 'emu_floors.json'), 'w') as f:
    json.dump(res, f, indent=1)
