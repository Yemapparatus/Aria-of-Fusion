#!/usr/bin/env python3
"""samus-castle spike (research only): the railing of 00-04 that hides her ball, her bombs and her shots fired
upwards (docs/design/m3-heroes.md section 5, fault 4).

New as SAMUS in the MARS demo image, the ride and the crossing into 00-04 itself; she stands, morphs and fires
upwards. Recorded: Aria's four BG control registers (their priority is the low two bits) and, for every OAM entry
that is hers (tiles 0x340-0x3FF), its priority bits; then the same for Soma's own entries in a second session, as the
yardstick for what Aria gives the player in that room. Screenshots beside it.
    python3 tools/spikes/samus-castle/railing.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-speed"))
import slib as S  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-castle")
BGCNT = 0x04000008


def oam_rows(t, lo, hi):
    oam = t.mem(0x07000000, 0x400)
    out = []
    for i in range(128):
        a0 = oam[i * 8] | oam[i * 8 + 1] << 8
        a1 = oam[i * 8 + 2] | oam[i * 8 + 3] << 8
        a2 = oam[i * 8 + 4] | oam[i * 8 + 5] << 8
        if (a0 & 0x300) == 0x200 or (a1 & 0x1FF) >= 240:
            continue
        if lo <= (a2 & 0x3FF) < hi:
            out.append({"i": i, "tile": a2 & 0x3FF, "prio": (a2 >> 10) & 3, "pal": a2 >> 12,
                        "x": a1 & 0x1FF, "y": a0 & 0xFF})
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    res = {}
    s = S.Sess(S.image("mars"), OUT, "rail", timeout=58)
    t = s.t
    try:
        S.new_samus_to_castle(s)
        S.kit(t)
        s.p.run(60)
        res["room"] = __import__("emu_checks.demo_world", fromlist=["x"]).a_room(t)
        res["bgcnt"] = [t.read(BGCNT + 2 * k, 16) for k in range(4)]
        res["bg_priority"] = [v & 3 for v in res["bgcnt"]]

        def shot(keys, frames, name):
            t.keys(keys)
            for _ in range(frames):
                t.run(1)
            t.keys("none")
            t.run(2)
            s.shot(name)
            return {"hers": oam_rows(t, 0x340, 0x400)[:8]}
        res["standing"] = shot("none", 10, "rail-standing")
        res["firing_up"] = shot("UP+B", 6, "rail-up")
        res["ball"] = shot("DOWN", 20, "rail-ball")
        res["ball_fired"] = shot("B", 6, "rail-ball-bomb")
    finally:
        s.close()
    # the yardstick: Aria's own Soma in the same room, standing and swinging (his own tiles are 0x380 and up with
    # bit 4 set; everything of his that is not his body is read too)
    from emu_checks import heroes_play as H
    from emu_checks.crossing_progress import aria_room_request
    n = S.Sess(S.image("mars"), OUT, "rail-n", timeout=58)
    t = n.t
    try:
        H.new_game(n.p, 1, n.P, "New as SOMA")
        n.p.run(90)
        aria_room_request(t, 0, 4, 200, 200)
        n.p.run(30)
        for _ in range(150):
            n.p.run(2)
            if t.read(0x02000064, 8) == 1:
                break
        n.p.run(60)
        res["soma_bgcnt"] = [t.read(BGCNT + 2 * k, 16) for k in range(4)]

        def nshot(keys, frames, name):
            t.keys(keys)
            for _ in range(frames):
                t.run(1)
            t.keys("none")
            t.run(2)
            n.shot(name)
            return oam_rows(t, 0x000, 0x400)
        res["soma_standing"] = [r for r in nshot("none", 10, "n-standing")][:10]
        res["soma_swing"] = [r for r in nshot("B", 4, "n-swing")][:14]
    finally:
        n.close()
    res["problems"] += n.P
    res["problems"] = s.P
    S.dump(os.path.join(OUT, "railing.json"), res)
    print(json.dumps(res, indent=1, default=str)[:1200])


if __name__ == "__main__":
    main()
