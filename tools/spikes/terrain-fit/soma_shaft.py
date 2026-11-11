"""SP-15: does Soma drop into a vertical opening 16 px wide? (Fusion's one-block shafts are 16 px wide.)

In the control room, tile 0x38 (the only block at x=192..223, y=672..703) gets two 8 px wide, 24 px tall
walls in the RAM copy of the collision tileset, leaving an opening of `gap` px centred near x=208. Soma is
placed above the opening (or, as a control, above a wall top at x=196) (screen position written directly) and allowed to fall for 60 frames.
Run like soma_gaps.py. Prints JSON lines.
"""
import json
import struct
from soma_room import Emu, AOS_ROM, STATE, PLAYER, COLL_RAM, CAM, Room, pos

e = Emu(AOS_ROM)
for gap, walls, tx in ((32, (), 208), (24, (0,), 208), (16, (0, 3), 208), (16, (0, 3), 207), (16, (0, 3), 202),
                      (16, (0, 3), 214), (0, (0, 3), 196)):
    e.cmd("loadstate " + STATE)
    e.run(2)
    room = Room(e)
    idx = 0x38
    base = (idx - 1) * 16
    for sy in range(4):
        for sx in range(4):
            room.coll[base + 4 * sy + sx] = 0x03 if (sx in walls and sy >= 1) else 0
    e.cmd("writebytes 0x%X %s" % (COLL_RAM + base, bytes(room.coll[base:base + 16]).hex()))
    cx, cy = struct.unpack("<ii", e.rb(CAM, 8))
    # centre of the opening: walls at x 192..199 and 216..223 -> opening 200..215, centre 208
    e.wr(PLAYER + 0x40, 32, (tx << 16) - cx)
    e.wr(PLAYER + 0x44, 32, (640 << 16) - cy)
    room.reload()
    wall_cells = [room.cell(x // 8, 85) for x in (192, 200, 208, 216)]
    ys = []
    for _ in range(60):
        e.cmd("step none 1")
        ys.append(pos(e))
    print(json.dumps({"opening_px": int(gap), "drop_x": tx, "end": ys[-1], "reached_floor": ys[-1][1] >= 702,
                      "cells_y680_x192_200_208_216": wall_cells}))
e.close()
