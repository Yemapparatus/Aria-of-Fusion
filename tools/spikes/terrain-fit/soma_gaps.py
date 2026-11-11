"""SP-15: measure the smallest gap Soma passes in each movement state, by editing the live collision tileset.

The control room (build/soma-in-fusion/aria-control.state, first castle room, flat floor at y=704) keeps its
collision tileset decompressed in EWRAM (layer metadata +2 bit 1), so this script writes a ceiling slab into
the RAM copy: one 8 px cell row, full solid (0x03), in tiles that occur only over x=128..287 (blocks 4-8; for gaps of
32 px and more only blocks 5 and 7 carry a tile, so the ceiling is two 32 px patches over x=160..191 and
224..255). The floor there is flat at y=704 (x=80..287). Soma first walks left to the wall (x=88.5), then
approaches rightwards by walking, sliding, back-dashing or jumping, and the
script reports how far right he got and his state. Nothing is written to the ROM or the repository.
Also measures: wall contact (half-width), running-jump length and height with and without double jump.

Run: TF_STATE=<space-free copy of aria-control.state> DIAMONDSOUL_DIR=<diamondsoul> python3 soma_gaps.py
Output: JSON lines on stdout (and build/terrain-fit/soma_gaps.json).
"""
import json
import struct
from soma_room import Emu, AOS_ROM, STATE, PLAYER, COLL_RAM, Room, pos, OUT
import os

FLOOR = 704
e = Emu(AOS_ROM)
R = []


def grant(mask):
    owned = bytearray(3)
    for i in range(6):
        if mask >> i & 1:
            owned[i // 2] |= 1 << (4 * (i & 1))
    e.cmd("writebytes 0x02013392 %s" % owned.hex())
    e.wr(0x02013396, 8, mask)


def fresh(mask=0b111, to_wall=False):
    e.cmd("loadstate " + STATE)
    grant(mask)
    e.run(2)
    if to_wall:
        for _ in range(90):
            e.cmd("step LEFT 1")
        for _ in range(4):
            e.cmd("step none 1")
    return Room(e)


def ceiling(room, gap):
    """Solid cell row whose bottom edge is FLOOR-gap, in the tiles covering the chosen span."""
    cy = (FLOOR - gap) // 8 - 1
    by, sy = cy >> 2, cy & 3
    span = range(4, 9)
    idxs = set()
    for bx in span:
        t = room.tiles[bx + by * room.bw]
        if t & 0x3FFF:
            idxs.add(t & 0x3FFF)
    # refuse if an index also occurs outside the span on the floor's walking band
    for i, t in enumerate(room.tiles):
        bx, b2 = i % room.bw, i // room.bw
        if (t & 0x3FFF) in idxs and not (bx in span and b2 == by):
            raise RuntimeError("tile 0x%x reused at block %d,%d" % (t & 0x3FFF, bx, b2))
    for idx in idxs:
        base = (idx - 1) * 16
        if room.tiles[[i for i, t in enumerate(room.tiles) if t & 0x3FFF == idx][0]] & 0x8000:
            raise RuntimeError("v-flipped tile")
        for s in range(4):
            room.coll[base + 4 * sy + s] = 0x03
            for s2 in range(sy + 1, 4):
                room.coll[base + 4 * s2 + s] = 0x00
        e.cmd("writebytes 0x%X %s" % (COLL_RAM + base, bytes(room.coll[base:base + 16]).hex()))
    return span[0] * 32


def sample():
    x, y = pos(e)
    st = e.rb(PLAYER + 0x0A, 1)[0]
    fl = e.rb(PLAYER + 0x10, 4).hex()
    hb = e.rb(PLAYER + 0x73, 1)[0]
    return x, y, st, fl, hb


def play(seq):
    tr = []
    for keys, n in seq:
        for _ in range(n):
            e.cmd("step %s 1" % keys)
            tr.append(sample())
    return tr


def report(name, gap, x0, tr):
    xs = [t[0] for t in tr]
    out = {"test": name, "gap_px": gap, "ceiling_from_x": x0, "max_x": max(xs), "end_x": xs[-1],
           "end_y": tr[-1][1], "min_y": min(t[1] for t in tr), "end_state": tr[-1][2], "end_flags": tr[-1][3],
           "hurtbox_slot_end": tr[-1][4], "passed": max(xs) > 290}
    R.append(out)
    print(json.dumps(out), flush=True)


# baseline: wall to the left (wall face at x=80), and running jump numbers on the flat floor
fresh()
tr = play([("LEFT", 90)])
R.append({"test": "wall-left", "wall_face_x": 80, "stop_x": tr[-1][0], "half_width_px": tr[-1][0] - 80})
print(json.dumps(R[-1]), flush=True)
for name, seq in [("run-jump", [("RIGHT", 4), ("A+RIGHT", 40), ("RIGHT", 40)]),
                  ("run-jump-double", [("RIGHT", 4), ("A+RIGHT", 20), ("RIGHT", 2), ("A+RIGHT", 40), ("RIGHT", 40)])]:
    fresh()
    s0 = sample()
    tr = play(seq)
    land = next((i for i, t in enumerate(tr) if i > 8 and abs(t[1] - s0[1]) < 0.5), None)
    R.append({"test": name, "apex_px": round(s0[1] - min(t[1] for t in tr), 2),
              "air_frames": land, "dx_until_landing_px": round(tr[land][0] - tr[3][0], 2) if land else None})
    print(json.dumps(R[-1]), flush=True)

for gap in (8, 16, 24, 32, 40):
    # walk
    room = fresh(to_wall=True)
    x0 = ceiling(room, gap)
    report("walk", gap, x0, play([("RIGHT", 160)]))
    # single slide from the wall (40 px before the ceiling), then hold DOWN, then RIGHT
    room = fresh(to_wall=True)
    x0 = ceiling(room, gap)
    report("slide", gap, x0, play([("RIGHT", 1), ("DOWN", 3), ("DOWN+A", 2), ("DOWN", 40), ("DOWN+RIGHT", 40), ("RIGHT", 40)]))
    # repeated slides
    room = fresh(to_wall=True)
    x0 = ceiling(room, gap)
    seq = [("RIGHT", 1)]
    for _ in range(6):
        seq += [("DOWN", 3), ("DOWN+A", 2), ("DOWN", 30)]
    report("slide-x6", gap, x0, play(seq))
    # back-dash rightwards: face left (already, after walking to the wall), then L repeatedly
    room = fresh(to_wall=True)
    x0 = ceiling(room, gap)
    seq = []
    for _ in range(8):
        seq += [("L", 2), ("none", 20)]
    report("backdash-x8", gap, x0, play(seq))
    # running jump under the ceiling (does a ceiling cap the jump, and can he pass)
    room = fresh(to_wall=True)
    x0 = ceiling(room, gap)
    report("run-jump", gap, x0, play([("RIGHT", 2), ("A+RIGHT", 30), ("RIGHT", 120)]))

json.dump(R, open(os.path.join(OUT, "soma_gaps.json"), "w"), indent=1)
e.close()
