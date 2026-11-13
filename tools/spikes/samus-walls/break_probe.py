#!/usr/bin/env python3
"""samus-walls spike (research only): Aria's own Soma breaking the wall of 00-35, the yardstick.

New as SOMA in the MARS demo image, 00-35 by Aria's room request beside the wall (special object 8, update
0x0805008C, HP 3); he swings until it is gone. Recorded per frame: the wall's HP, its flag byte +0x59, its own
hitbox entry (Aria's table 0x03001A58, index at +0x73), the broken-wall flag word the update sets, the box bitmap
0x0200F0C0 and whether the cell behind the wall is still solid (Aria's own lookup through the Samus unit's bridge is
not available here, so the bitmap's non-zero bytes stand in).
    python3 tools/spikes/samus-walls/break_probe.py [X Y]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

P0, SLOT = 0x020004E4, 0x84
WALL_UPDATE = 0x0805008C
FLAG_PTR_LIT = 0x084F0B14      # the update's literal: *(this) + 0x344 + (wall id >> 5) * 4, bit (wall id & 31)
BITMAP, BITMAP_LEN = 0x0200F0C0, 0x400
OUT = os.path.join(ROOT, "build", "samus-walls")


def main():
    x, y = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (60, 392)
    os.makedirs(OUT, exist_ok=True)
    L = layout.load()
    delta = L.aria_delta
    t = T.Tracer(os.path.join(ROOT, "build", "demo-mars", "combined.gba"), os.path.join(OUT, "tmp-b"), timeout=58)
    P = []
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 1, P, "New as SOMA")
        p.run(90)
        aria_room_request(t, 0, 35, x, y)
        p.run(30)
        for _ in range(150):
            p.run(2)
            if t.read(0x02000064, 8) == 1:
                break
        p.run(60)
        wall = None
        for e in range(0x1B, 0x49):
            if (t.read(P0 + e * SLOT, 32) & ~1) - delta == WALL_UPDATE:
                wall = P0 + e * SLOT
                res["slot"] = e
                break
        if wall is None:
            raise SystemExit("no wall entity in the room")
        hb = t.read(wall + 0x73, 8)
        tab = t.read(0x03001A58, 32)
        res["wall"] = {"hp": t.read(wall + 0x34, 16), "x": t.read(wall + 0x42, 16), "y": t.read(wall + 0x46, 16),
                       "id32": t.read(wall + 0x32, 16), "var14": t.read(wall + 0x14, 8), "f59": t.read(wall + 0x59, 8),
                       "f5c": t.read(wall + 0x5C, 8), "hitbox_index": hb,
                       "hitbox": [t.read(tab + hb * 8 + k * 2, 16) for k in range(4)] if tab else None,
                       "hitbox_table": "0x%08X" % tab}
        flag_base = t.read(t.read(L.to_combined("aria", FLAG_PTR_LIT)), 32) if True else 0
        wid = res["wall"]["id32"]
        fa = flag_base + 0x344 + ((wid >> 5) & 0xFF) * 4
        res["flag_word"] = {"addr": "0x%08X" % fa, "before": t.read(fa, 32), "bit": wid & 31}
        bm0 = bytes(t.mem(BITMAP, BITMAP_LEN))
        t.shot(os.path.join(OUT, "before.png"))
        rows = []
        for k in range(260):
            t.keys("LEFT+B" if k % 10 < 2 else ("LEFT" if k % 10 < 5 else "none"))
            t.run(1)
            rows.append({"k": k, "hp": t.read(wall + 0x34, 16), "f59": t.read(wall + 0x59, 8),
                         "fn": t.read(wall, 32) != 0, "sx": t.read(P0 + 0x42, 16)})
            if rows[-1]["f59"] & 8 or not rows[-1]["fn"]:
                break
        t.keys("none")
        p.run(30)
        bm1 = bytes(t.mem(BITMAP, BITMAP_LEN))
        res["hits"] = [r for r in rows if not rows or r["hp"] != rows[0]["hp"] or r["f59"] != rows[0]["f59"]][:12]
        res["frames"] = len(rows)
        res["after"] = {"hp": t.read(wall + 0x34, 16), "f59": t.read(wall + 0x59, 8), "fn": t.read(wall, 32),
                        "flag_word": t.read(fa, 32)}
        res["bitmap"] = {"before_nonzero": sum(1 for v in bm0 if v), "after_nonzero": sum(1 for v in bm1 if v),
                         "changed": [i for i in range(BITMAP_LEN) if bm0[i] != bm1[i]][:16]}
        t.shot(os.path.join(OUT, "after.png"))
    finally:
        t.close()
    res["problems"] = P
    with open(os.path.join(OUT, "break.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    print(json.dumps({k: v for k, v in res.items() if k != "hits"}, indent=1, default=str))
    print("hits", res.get("hits"))


if __name__ == "__main__":
    main()
