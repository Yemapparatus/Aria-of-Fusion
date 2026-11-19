#!/usr/bin/env python3
"""soma-mode spike (research only, lane E round 3, docs/design/m8-soma-engine-r3.md 5): what Soma shows in Aria while UP
is held (the lead: "Soma doesn't have his 'holding up' pose"), and what UP does to his movement. The soma-combat lab's
image: New as Soma, a hand-over to the castle room 03-23 (arrival 0x8001; walking RIGHT from there crosses to the
station, so every trial walks LEFT first), the back-dash's ability soul given (as bdcancel.py). For every trial he is
walked to the same place facing left and left calm, then the trial's key script runs; per frame his state (player entity
+0x0A), flags (+0x10), animation (an index of Aria's list), entry, tick, the frame drawn (the entry's frame number),
place in the room and speed, facing, and the camera.

    python3 tools/spikes/soma-mode/hold_up.py [TRIAL ...]     (default: every trial below)
    TRIALS="name:KEYS:frames,..."   one more trial of your own (KEYS "none", "+" joins keys)

Writes build/soma-combat/hold-up/hold_up.json and prints, per trial, the animation runs (anim x frames).
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

CAM_X, CAM_Y = 0x0200A09A, 0x0200A09E
ABIL_OWN, ABIL_ON = L.ARIA_PLAYER + 0x136, L.ARIA_PLAYER + 0x13A

TRIALS = {
    "stand": "calm:none:10,up:UP:90,rel:none:40",
    "tap": "calm:none:5,up:UP:1,rel:none:40",
    "tap4": "calm:none:5,up:UP:4,rel:none:40",
    "walk": "walk:LEFT:20,upwalk:UP+LEFT:20,walk2:LEFT:10,rel:none:40",
    "walkup": "walk:LEFT:20,up:UP:40,rel:none:40",
    "upwalk": "up:UP:30,upleft:UP+LEFT:30,up2:UP:30,rel:none:40",
    "upleft": "calm:none:5,upleft:UP+LEFT:20,up:UP:30,rel:none:40",
    "turn": "up:UP:30,upright:UP+RIGHT:12,up2:UP:30,back:UP+LEFT:12,rel:none:40",
    "jump": "up:UP:20,upjump:UP+A:40,up2:UP:40,rel:none:40",
    "air": "calm:none:5,jump:A:8,airup:UP+A:30,fallup:UP:40,rel:none:40",
    "bd": "bd:L:1,dash:none:8,dashup:UP:40,rel:none:40",
    "bdafter": "bd:L:1,dash:none:40,up:UP:40,rel:none:40",
    "crouch": "down:DOWN:20,both:DOWN+UP:20,up:UP:30,rel:none:40",
    "upcrouch": "up:UP:30,both:UP+DOWN:20,down:DOWN:20,rel:none:40",
    "upb": "up:UP:20,upb:UP+B:2,up2:UP:60,rel:none:40",
    "upl": "up:UP:20,upl:UP+L:2,up2:UP:40,rel:none:40",
    "upa": "up:UP:20,a:A:30,up2:UP:40,rel:none:40",
    "land": "jump:A:20,fall:none:10,landup:UP:60,rel:none:40",
    "land0": "jump:A:20,fall:none:60,rel:none:10",
    "landlate": "jump:A:20,fall:none:21,landup:UP:40,rel:none:20",
    "airrel": "up:UP:20,upjump:UP+A:10,air:A:10,fall:none:8,landup:UP:30,rel:none:20",
    "swingup": "b:B:2,swing:none:2,up:UP:60,rel:none:30",
    "upb0": "calm:none:5,upb:UP+B:2,up:UP:60,rel:none:30",
    "bdup": "bd:L:1,dash:none:22,up:UP:30,rel:none:30",
}


def frame(t, ptrs):
    e = t.mem(L.ENT, 0x84)
    cx, cy = t.read(CAM_X, 16), t.read(CAM_Y, 16)
    a = int.from_bytes(e[0x68:0x6C], "little")
    an = ptrs.index(a) if a in ptrs else None
    fr = None
    if an is not None:
        img = t.mem(a, 4 + 4 * (e[0x6E] + 1))
        if e[0x6E] < (img[0] | img[1] << 8):
            fr = img[4 + 4 * e[0x6E]]
    return {"state": e[0x0A], "flags": "%08X" % int.from_bytes(e[0x10:0x14], "little"),
            "anim": an, "entry": e[0x6E], "tick": e[0x6F], "frame": fr,
            "x": struct.unpack_from("<i", e, 0x40)[0] / 65536.0 + cx,
            "y": struct.unpack_from("<i", e, 0x44)[0] / 65536.0 + cy,
            "vx": struct.unpack_from("<i", e, 0x48)[0] / 65536.0,
            "vy": struct.unpack_from("<i", e, 0x4C)[0] / 65536.0,
            "flip": e[0x58], "cam": [cx, cy], "b0d": e[0x0D], "b0b": e[0x0B], "b0c": e[0x0C]}


def runs(rows, key="anim"):
    out, last, n = [], object(), 0
    for r in rows:
        v = r[key]
        if v == last:
            n += 1
        else:
            if n:
                out.append("%s x%d" % (last, n))
            last, n = v, 1
    out.append("%s x%d" % (last, n))
    return ", ".join(out)


def main():
    names = sys.argv[1:] or list(TRIALS)
    trials = dict(TRIALS)
    if os.environ.get("TRIALS"):
        trials["own"] = os.environ["TRIALS"]
        names = names if sys.argv[1:] else ["own"]
    lab = L.Lab("hold-up", None, variant="lab-bdc")
    t = lab.t
    res = {"trials": {}}
    try:
        lab.new_soma()
        lab.aria_goto(0x8001)
        calm = 0
        for _ in range(1500):
            calm = calm + 1 if t.read(L.F.A_GS, 8) == 4 and t.mem(L.ENT, 0x84)[0x0A] == 0 else 0
            if calm >= 90:
                break
            t.run(1)
        t.write(ABIL_OWN, 8, (t.read(ABIL_OWN, 8) & 0xF0) | 1)
        t.write(ABIL_ON, 8, t.read(ABIL_ON, 8) | 1)
        x_arr = frame(t, lab.ptrs)["x"]
        res["arrival_x"] = x_arr
        x0 = x_arr - 100

        def goto(xt):
            t.keys("LEFT")
            for _ in range(300):
                if frame(t, lab.ptrs)["x"] <= xt:
                    break
                t.run(1)
            t.keys("RIGHT")
            for _ in range(300):
                if frame(t, lab.ptrs)["x"] >= xt - 2:
                    break
                t.run(1)
            t.keys("none")
            t.run(20)
            t.keys("LEFT")
            t.run(3)
            t.keys("none")
            t.run(60)

        for name in names:
            goto(x0)
            rows = []
            for part in trials[name].split(","):
                seg, keys, n = part.split(":")
                t.keys(keys)
                for f in range(int(n)):
                    t.run(1)
                    r = frame(t, lab.ptrs)
                    r["seg"], r["f"], r["keys"] = seg, f, keys
                    rows.append(r)
                if seg in ("up", "upwalk", "airup", "dashup"):
                    t.shot(os.path.join(lab.out, "%s-%s.png" % (name, seg)))
            t.keys("none")
            t.run(40)
            res["trials"][name] = rows
            print("%-9s anim: %s" % (name, runs(rows)), flush=True)
            print("%-9s state: %s" % ("", runs(rows, "state")), flush=True)
        # the animations seen, their entries (frame, duration) as Aria's list has them
        seen = sorted({r["anim"] for rows in res["trials"].values() for r in rows if r["anim"] is not None})
        res["anims"] = {}
        for an in seen:
            p = lab.ptrs[an]
            h = t.mem(p, 4)
            n = h[0] | h[1] << 8
            b = t.mem(p, 4 + 4 * n)
            res["anims"][an] = {"flags": h[2] | h[3] << 8,
                                "entries": [(b[4 + 4 * i], b[5 + 4 * i], b[6 + 4 * i] | b[7 + 4 * i] << 8)
                                            for i in range(n)]}
            print("anim %3d flags %04X: %s" % (an, res["anims"][an]["flags"], res["anims"][an]["entries"]))
    finally:
        lab.close()
    with open(os.path.join(lab.out, "hold_up.json"), "w") as fh:
        json.dump(res, fh, indent=0)
    print("wrote", os.path.join(lab.out, "hold_up.json"))


if __name__ == "__main__":
    main()
