#!/usr/bin/env python3
"""samus-walls spike (research only): do her shots stop at a breakable wall, and does Wave let them through?
(The lead, 2026-11-13: "Wave beam ... is supposed to pass through walls however if wave beam is not equipped, shots
should collide with walls and stop. I think these collisions should still contribute to breaking walls though.")

New as SAMUS in the MARS demo image, the ride and crossing, then 00-35 beside its wall. With the wall's HP poked
high so it cannot break, she fires with Wave equipped and then with Wave cleared (gEquipment.beamStatus bit 3,
0x02035800+0x131A); the left-most room x any live projectile of hers reaches is recorded each way, against the wall's
own box. Then the HP is put back and she fires with Wave off, to see whether the wall still takes its four hits.
    python3 tools/spikes/samus-walls/wave.py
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
BEAM = S.EQ + 0x0A
CAN = 0x0203F7A0
OUT = os.path.join(ROOT, "build", "samus-walls")


def main():
    s = S.Sess(S.image("mars"), OUT, "wave", timeout=58)
    t = s.t
    delta = layout.load().aria_delta
    res = {}
    try:
        S.new_samus_to_castle(s)
        S.kit(t)
        res["room_ok"] = S.goto_room(s, 0, 35, 60, 392)
        wall = None
        for e in range(0x1B, 0x49):
            if (t.read(P0 + e * SLOT, 32) & ~1) - delta == WALL_UPDATE:
                wall = P0 + e * SLOT
        if wall is None:
            raise SystemExit("no wall in 00-35")
        cx = t.read(wall + 0x42, 16) + t.read(0x0200A09A, 16)
        res["wall"] = {"x": cx, "box": [cx - 16, cx + 16], "beam_bits": t.read(BEAM, 8)}

        def fire(frames=90):
            """Fire left; the left-most room x any live projectile reaches, and the hits the unit counted."""
            h0 = t.read(CAN + 0x0E, 16)
            best = 9999
            for k in range(frames):
                t.keys("LEFT+B" if k % 8 < 2 else "LEFT")
                t.run(1)
                for i in range(16):
                    pr = S.SB + 0x960 + i * 0x20
                    if t.read(pr, 8) & 1 and t.read(pr + 0x0F, 8) != 17:
                        px = t.read(pr + 0x0A, 16) / 4.0 - 64
                        best = min(best, px)
            t.keys("none")
            return {"leftmost": best, "hits": t.read(CAN + 0x0E, 16) - h0}
        t.write(wall + 0x34, 16, 60)                 # it must not break while the two are compared
        t.run(2)
        res["with_wave"] = fire()
        t.write(BEAM, 8, t.read(BEAM, 8) & ~0x08)
        t.write(wall + 0x34, 16, 60)
        t.run(2)
        res["no_wave"] = fire()
        res["beam_bits_now"] = t.read(BEAM, 8)
        t.write(wall + 0x34, 16, 3)                  # its own HP back: does it still break without Wave?
        t.run(2)
        steps = []
        hp = 3
        for k in range(160):
            t.keys("LEFT+B" if k % 8 < 2 else "LEFT")
            t.run(1)
            if not t.read(wall, 32):
                break
            now = t.read(wall + 0x34, 16)
            if now != hp:
                steps.append(now)
                hp = now
        t.keys("none")
        res["break_no_wave"] = {"hp_steps": steps, "gone": t.read(wall, 32) == 0, "frames": k + 1,
                                "broken": t.read(CAN + 0x0C, 16), "hits": t.read(CAN + 0x0E, 16)}
        s.shot("wave-after")
    finally:
        s.close()
    res["problems"] = s.P
    S.dump(os.path.join(OUT, "wave.json"), res)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
