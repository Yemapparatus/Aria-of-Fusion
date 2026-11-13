#!/usr/bin/env python3
"""samus-walls spike (research only): do her shots stop at a breakable wall, and does Wave let them through?
(The lead, 2026-11-13: "Wave beam ... is supposed to pass through walls however if wave beam is not equipped, shots
should collide with walls and stop. I think these collisions should still contribute to breaking walls though.")

New as SAMUS in the MARS demo image, the ride and crossing, then 00-35 beside its wall. With the wall's HP poked
high so it cannot break, she fires with Wave equipped and then with Wave cleared (gEquipment.beamStatus bit 3,
0x02035800+0x131A; bit 3 is Wave: weapons.c damage_of reads it that way, and clearing it changes her shot's type).
Each way, every shot's own life is recorded (its slot's run with one type: where it appeared, where it was last seen
and for how many frames), so that a shot ending at the wall's face can be told from one flying past it; the wall's
own box is printed with it. Then the HP is put back and she fires with Wave off, to see whether the wall still takes
its four hits.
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

        def fire(frames=60):
            """Fire left; every shot's own life (the slot's run with one type): where it started, where it ended and
            how long it lived, so that a shot stopping at the wall can be told from one flying past it."""
            h0 = t.read(CAN + 0x0E, 16)
            runs, done = {}, []
            for k in range(frames):
                t.keys("LEFT+B" if k % 8 < 2 else "LEFT")
                t.run(1)
                for i in range(16):
                    pr = S.SB + 0x960 + i * 0x20
                    ty = t.read(pr + 0x0F, 8) if t.read(pr, 8) & 1 else None
                    if ty is not None and ty != 17:
                        px = t.read(pr + 0x0A, 16) / 4.0 - 64
                        r = runs.get(i)
                        if r is None or r["type"] != ty:
                            if r:
                                done.append(r)
                            r = runs[i] = {"slot": i, "type": ty, "first_frame": k, "from": px, "to": px,
                                           "y": t.read(pr + 0x08, 16) / 4.0, "frames": 0}
                        r["to"] = px
                        r["frames"] += 1
                    elif i in runs:
                        done.append(runs.pop(i))
            t.keys("none")
            done.extend(runs.values())
            beams = [r for r in done if r["type"] < 10]
            return {"shots": done, "hits": t.read(CAN + 0x0E, 16) - h0,
                    "beam_ends": sorted(r["to"] for r in beams),
                    "leftmost": min((r["to"] for r in done), default=None)}

        t.write(wall + 0x34, 16, 60)                 # it must not break while the two are compared
        t.run(2)
        res["with_wave"] = fire()
        t.write(BEAM, 8, t.read(BEAM, 8) & ~0x08)
        t.write(wall + 0x34, 16, 60)
        t.run(2)
        res["no_wave"] = fire()
        res["beam_bits_now"] = t.read(BEAM, 8)
        # frame by frame with Wave off: where her live shots are against the wall's box as the unit computes it
        # (its own hitbox entry), and what the unit counted on each frame
        t.write(wall + 0x34, 16, 60)
        t.run(2)
        hb = 0x03001A58 + t.read(wall + 0x73, 8) * 8 + 4
        hbc = layout.load().to_combined("aria", hb) if hb >= 0x08000000 else hb
        d = [t.read(hbc + i, 8) for i in range(4)]
        d = [v - 256 if v > 127 else v for v in d[:2]] + d[2:]
        wx = t.read(wall + 0x42, 16) + t.read(0x0200A09A, 16)
        box = [wx + d[0], wx + d[0] + d[2]]
        rows, last = [], t.read(CAN + 0x0E, 16)
        for k in range(60):
            t.keys("LEFT+B" if k % 8 < 2 else "LEFT")
            t.run(1)
            live = []
            for i in range(16):
                pr = S.SB + 0x960 + i * 0x20
                if (t.read(pr, 8) & 1) and t.read(pr + 0x0F, 8) < 10:
                    live.append([i, t.read(pr + 0x0A, 16) / 4.0 - 64])
            now = t.read(CAN + 0x0E, 16)
            inside = [l for l in live if box[0] <= l[1] <= box[1]]
            if inside or now != last:
                rows.append({"frame": k, "in_box": inside, "live": live, "hit": now - last})
            last = now
        t.keys("none")
        res["watch_no_wave"] = {"box": box, "hitbox": d, "rows": rows,
                                "frames_with_a_shot_in_the_box": sum(1 for r in rows if r["in_box"]),
                                "hits": sum(r["hit"] for r in rows)}

        t.write(wall + 0x34, 16, 3)                  # its own HP back: does it still break without Wave?
        t.run(2)
        steps = []
        hp = 3
        for k in range(120):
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
