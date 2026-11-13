#!/usr/bin/env python3
"""samus-walls spike (research only): Samus breaking the wall of 00-35 (src/samus/candles.c sm_walls).

New as SAMUS in the MARS demo image, the ride and crossing, then 00-35 by Aria's room request; she faces the wall
and fires. Recorded per frame: the wall's HP, its flag byte, whether its slot is still live, and the unit's counters
(0x0203F7A0 +0x0A weapon, +0x0C walls broken, +0x10 hits); the box bitmap before and after.
    python3 tools/spikes/samus-walls/her_break.py [X Y]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-speed"))
import slib as S  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "tools"))
import layout  # noqa: E402

P0, SLOT = 0x020004E4, 0x84
WALL_UPDATE = 0x0805008C
CAN = 0x0203F7A0
BITMAP, BITMAP_LEN = 0x0200F0C0, 0x400
OUT = os.path.join(ROOT, "build", "samus-walls")


def main():
    x, y = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (60, 392)
    s = S.Sess(S.image("mars"), OUT, "her", timeout=58)
    t = s.t
    delta = layout.load().aria_delta
    res = {}
    try:
        S.new_samus_to_castle(s)
        S.kit(t)
        res["room_ok"] = S.goto_room(s, 0, 35, x, y)
        wall = None
        for e in range(0x1B, 0x49):
            if (t.read(P0 + e * SLOT, 32) & ~1) - delta == WALL_UPDATE:
                wall = P0 + e * SLOT
                res["slot"] = e
                break
        if wall is None:
            raise SystemExit("no wall entity in the room")
        res["wall"] = {"hp": t.read(wall + 0x34, 16), "x": t.read(wall + 0x42, 16), "y": t.read(wall + 0x46, 16),
                       "hitbox_index": t.read(wall + 0x73, 8),
                       "hitbox": [t.read(0x03001A58 + t.read(wall + 0x73, 8) * 8 + k, 8) for k in range(8)],
                       "her_x": t.read(S.SD + 0x16, 16) / 4.0 - 64, "her_y": t.read(S.SD + 0x18, 16) / 4.0}
        bm0 = bytes(t.mem(BITMAP, BITMAP_LEN))
        s.shot("her-before")
        rows = []
        for k in range(300):
            t.keys("LEFT+B" if k % 8 < 2 else "LEFT")
            t.run(1)
            live = t.read(wall, 32) != 0
            rows.append({"k": k, "hp": t.read(wall + 0x34, 16) if live else None, "live": live,
                         "hits": t.read(CAN + 0x0E, 16), "broken": t.read(CAN + 0x0C, 16),
                         "x": t.read(S.SD + 0x16, 16) / 4.0 - 64})
            if not live:
                break
        t.keys("none")
        s.p.run(30)
        bm1 = bytes(t.mem(BITMAP, BITMAP_LEN))
        res["frames"] = len(rows)
        res["track"] = [r for i, r in enumerate(rows) if i < 3 or r["hits"] != rows[i - 1]["hits"] or i >= len(rows) - 2]
        from emu_checks import demo_world as DW
        res["counters"] = {"weapon": t.read(CAN + 0x0A, 8), "broken": t.read(CAN + 0x0C, 16),
                           "hits": t.read(CAN + 0x0E, 16), "room": DW.a_room(t)}
        res["bitmap"] = {"before": sum(1 for v in bm0 if v), "after": sum(1 for v in bm1 if v)}
        res["walked_through"] = None
        for k in range(120):                                    # can she now walk where the wall stood?
            t.keys("LEFT")
            t.run(1)
        t.keys("none")
        t.run(10)
        res["walked_through"] = t.read(S.SD + 0x16, 16) / 4.0 - 64
        s.shot("her-after")
    finally:
        s.close()
    res["problems"] = s.P
    S.dump(os.path.join(OUT, "her.json"), res)
    print(json.dumps(res, indent=1, default=str)[:1800])


if __name__ == "__main__":
    main()
