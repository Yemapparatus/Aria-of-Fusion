#!/usr/bin/env python3
"""soma-souls spike (research only, lane O2 of round 5): Aria's dive kick into a candle, for the station's beam blocks
(docs/design/m8-soma-souls.md 10.1; the lead, 2026-11-19: the kick breaks beam blocks "but bounces, like candles in
aria"). The soma-combat lab's image: New as Soma, Kicker Skeleton (ability soul 3) and Malphas (2) owned and on, Aria's
room request to 00-03 (its candle hangs at room x 256, 79 px above the floor: samus-candles), then a key plan; per
frame his entity (state +0x0A, flags +0x10, place, velocity, second acceleration +0x54, animation) and the candles of
the room (entity slot, place, state). Writes build/soma-combat/candle-<tag>/candle.json (positions only, no ROM bytes).

    python3 tools/spikes/soma-souls/candle_kick.py TAG --x 230 --plan "A:12,none:4,A:8,none:6,DOWN+A:1,none:40"
"""
import argparse
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402

ABIL_INV, ABIL_ON = L.ARIA_PLAYER + 0x136, L.ARIA_PLAYER + 0x13A
HITBOXES = 0x03001A58


def candle_fn():
    out = subprocess.check_output([sys.executable, os.path.join(HERE, "..", "..", "layout.py"), "aria", "0x08045EE0"],
                                  text=True)
    return int(re.findall(r"0x[0-9A-Fa-f]{8}", out)[-1], 16) | 1


def s32(b):
    return int.from_bytes(b, "little", signed=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--room", type=int, default=3)
    ap.add_argument("--x", type=int, default=230)
    ap.add_argument("--y", type=int, default=159)
    ap.add_argument("--settle", type=int, default=40)
    ap.add_argument("--shots", default="")
    a = ap.parse_args()
    lab = L.Lab("candle-" + a.tag, None, variant="lab-spear")
    t = lab.t
    shots = {int(x) for x in a.shots.split(",") if x}
    fn = candle_fn()
    out = {"plan": a.plan, "x": a.x, "rows": []}
    try:
        lab.new_soma()
        for n in (3, 2):
            t.write(ABIL_INV + n // 2, 8, t.read(ABIL_INV + n // 2, 8) | (1 << (4 * (n & 1))))
            t.write(ABIL_ON, 8, t.read(ABIL_ON, 8) | (1 << n))
        aria_room_request(t, 0, a.room, a.x, a.y)
        t.run(30)
        for _ in range(300):
            t.run(2)
            if t.read(0x02000064, 8) == 1:
                break
        t.run(a.settle)
        f = 0
        for step in a.plan.split(","):
            k, n = step.split(":")
            t.keys(k if k != "none" else None)
            for _ in range(int(n)):
                t.run(1)
                e = bytes(t.mem(L.ENT, 0x84))
                r = lab.aria_row()
                r.pop("e")
                r.pop("ents", None)
                hb = t.mem(HITBOXES + 8 * e[0x73], 8) if e[0x73] != 0xFF else b""
                r.update(f=f, keys=k, flags="%08X" % int.from_bytes(e[0x10:0x14], "little"),
                         ay=s32(e[0x54:0x58]) / 65536.0, e70=e[0x70:0x76].hex(),
                         box=[int.from_bytes(hb[j:j + 1], "little", signed=(j < 2)) for j in range(4)] if hb else None,
                         candles=[])
                for i in range(0x1B, 0x49):
                    b = bytes(t.mem(L.ENT + i * 0x84, 0x84))
                    if int.from_bytes(b[0:4], "little") == fn:
                        r["candles"].append((i, s32(b[0x40:0x44]) / 65536.0, s32(b[0x44:0x48]) / 65536.0, b[0x0A],
                                             b[0x0D], "%08X" % int.from_bytes(b[0x10:0x14], "little")))
                out["rows"].append(r)
                if f in shots:
                    t.shot(os.path.join(lab.out, "candle-%03d.png" % f))
                f += 1
        t.keys("none")
    finally:
        lab.close()
    lab.save("candle.json", out)


if __name__ == "__main__":
    main()
