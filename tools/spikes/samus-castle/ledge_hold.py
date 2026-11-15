#!/usr/bin/env python3
"""samus-castle spike: does a grab hold? (the lead, 2026-11-15: "some odd ledges that she would momentarily grab but
then always instantly let go"). For each ledge (room, the cell edge's x and side, its top), she is put beside it with
her feet 18 px below its top (lib.goto: Aria's room request; she goes where slot 0 is), holding toward it, and falls;
every frame for 60 frames her pose (24 = hanging) and her y. Printed: the frame she grabbed, how many of the next 40
she hung for with the direction still held, and the poses she went through.
    python3 tools/spikes/samus-castle/ledge_hold.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib as L  # noqa: E402

# (room, edge x, side the open air is on, top y), from ledge_find.py
LEDGES = [((0, 5), 96, "left", 320), ((0, 5), 448, "left", 336), ((0, 3), 384, "left", 72)]


def main():
    if len(sys.argv) > 1 and sys.argv[1].endswith(".json"):
        import json
        sel = json.load(open(sys.argv[1]))
        lo, hi = (int(v) for v in sys.argv[2].split(":")) if len(sys.argv) > 2 else (0, len(sel))
        ledges = [((a[0], a[1]), a[2], "left" if a[3] == 0 else "right", a[4]) for a in sel[lo:hi]]
        drops = ((6, 16),)
    else:
        extra = [tuple(int(v) for v in a.split(":")) for a in sys.argv[1:]]
        ledges = LEDGES + [((a[0], a[1]), a[2], "left" if a[3] == 0 else "right", a[4]) for a in extra]
        drops = ((6, 16), (9, 16), (6, 22))
    img, _ = L.build("ledge-hold-" + (sys.argv[2].replace(":", "-") if len(sys.argv) > 2 else "x"), "samus")
    s = L.Sess(img, os.path.join(L.OUT, "ledge-hold"), "hold", timeout=58)
    t = s.t
    try:
        L.wait_play(t, True)
        L.give_kit(t)
        here = None
        for (sec, rm), ex, side, top in ledges:
            key = "RIGHT" if side == "left" else "LEFT"
            if here != (sec, rm):
                if not L.goto(s, True, sec, rm, 120, 100):
                    print("%02d-%02d: not reached" % (sec, rm))
                    continue
                here = (sec, rm)
                t.write(0x0200042C, 32, t.read(0x0200042C, 32) | 1)   # held invulnerable, as samus_ledge does
            for dx, dy in drops:
                x = ex - dx if side == "left" else ex + dx
                for _ in range(6):                       # off any ledge, on her feet (samus_ledge.let_go)
                    t.keys("DOWN")
                    t.run(3)
                t.keys("none")
                t.run(30)
                for _ in range(3):                       # her position written, as samus_ledge.drop does
                    t.write(L.SD + 0x16, 16, (x + 64) * 4)
                    t.write(L.SD + 0x18, 16, (top + dy) * 4)
                    t.write(L.SD + 0x1C, 16, 0)
                    t.run(1)
                t.keys(key)
                poses, ys, grab = [], [], None
                for f in range(60):
                    t.run(1)
                    p = t.read(L.SD + 1, 8)
                    poses.append(p)
                    ys.append(t.read(L.SD + 0x18, 16) / 4.0)
                    if p == 24 and grab is None:
                        grab = f
                t.keys("none")
                held = sum(1 for p in poses[grab:grab + 40] if p == 24) if grab is not None else 0
                seq = []
                for p in poses:
                    if not seq or seq[-1][0] != p:
                        seq.append([p, 0])
                    seq[-1][1] += 1
                print("%02d-%02d edge x %d %s top %d, from x %d feet %d: grab at %r (feet y %s), hung %d of 40; "
                      "poses %s" % (sec, rm, ex, side, top, x, top + dy, grab,
                                    None if grab is None else ys[grab], held,
                                    " ".join("%d*%d" % (p, n) for p, n in seq[:10])))
    finally:
        s.close()


if __name__ == "__main__":
    main()
