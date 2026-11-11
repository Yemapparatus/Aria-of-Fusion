#!/usr/bin/env python3
"""Verifier spike for docs/design/port-hero-gates.md: five boundary ends tried in the emulator with a fresh hero.

    python3 tools/spikes/hero-gates/verify_arrivals.py OUT [name,name...]

Each end: a cold-boot arrival (--cold-boot-arrival, one engine unit only), then a scripted walk into the world:
hold the walk key with a jump (A) and attack/shoot (B) rhythm; in Aria also a slide (DOWN+A) now and then. Records
every room entered (RAM) and screenshots. One runner session per end, one at a time, each well under 60 s.
Evidence only: a short scripted walk does not try every way, so "did not leave" is not proof of a gate.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import fusion_crossing as F  # noqa: E402

# (engine, arrival name, walk plan [(key, frames)], what port-hero-gates.md predicts)
ENDS = {
    "s3-s5-tube-s5": ("fusion", [("LEFT", 900), ("RIGHT", 300)], "open: S5 d83, room behind 5/36, nothing"),
    "s1-s2-tube-s2": ("fusion", [("RIGHT", 900), ("LEFT", 300)], "blocked: S2 d127, room behind 2/33, Screw"),
    "md-s1-elev-s1": ("fusion", [("LEFT", 600), ("RIGHT", 600)], "elevator: shaft, then gray hatch; not walked"),
    "bound-00-29-left": ("aria", [("RIGHT", 900)], "gates file labels 00-29-left as 09-10; hero really walks into 00-21"),
    "bound-00-34-left": ("aria", [("RIGHT", 900)], "hero walks into 04-16: model says 16 px crawl (gates file "
                                                   "labels it 00-34-right)"),
    "bound-03-23-right": ("aria", [("LEFT", 1500)], "hero walks into 03-13: model says Hi-Jump / Hippogryph (gates "
                                                    "file labels it 03-23-left)"),
}


def fusion_state(r):
    s = F.sample(r)
    return (s["area"], s["room"]), {k: s[k] for k in ("area", "room", "x", "y", "pose", "energy")}


def aria_state(r):
    room = "0x%08X" % r.read(C.A_ROOM)
    p = 0x020004E4
    return room, {"room": room, "x": r.read(p + 0x42, 16), "y": r.read(p + 0x46, 16), "hp": r.read(C.A_HP, 16)}


def run_end(out, name):
    eng, plan, pred = ENDS[name]
    img, _ = C.build_variant("vhg-" + name, units=eng, cold_boot_arrival="%s:%s" % (eng, name))
    r = C.Runner(img, aos=False)
    st = fusion_state if eng == "fusion" else aria_state
    rooms, shots = [], []
    try:
        r.run(300 if eng == "aria" else 120)
        k0, s0 = st(r)
        rooms.append(k0)
        r.shot(os.path.join(out, "%s-0-arrived.png" % name))
        shots.append("%s-0-arrived.png" % name)
        for pi, (key, frames) in enumerate(plan):
            for i in range(frames // 10):
                ph = i % 8
                if eng == "aria" and ph == 7:
                    k = "DOWN+A"
                else:
                    k = key + {0: "+B", 1: "+A", 2: "+A", 3: "+A"}.get(ph, "")
                r.keys(k)
                r.run(10)
                kk, _ = st(r)
                if rooms[-1] != kk:
                    rooms.append(kk)
            fn = "%s-%d-%s.png" % (name, pi + 1, key)
            r.shot(os.path.join(out, fn))
            shots.append(fn)
        _, fin = st(r)
        res = {"engine": eng, "prediction": pred, "rooms": rooms, "final": fin, "fail": r.fail, "shots": shots}
    finally:
        r.close()
    print(name, json.dumps(res))
    return res


def main(argv):
    out = os.path.abspath(argv[0])
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    names = argv[1].split(",") if len(argv) > 1 else list(ENDS)
    res = {}
    for n in names:
        res[n] = run_end(out, n)
    with open(os.path.join(out, "verify_arrivals.json"), "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
