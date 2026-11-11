#!/usr/bin/env python3
"""Independent check of port-soma-combat.md section 1: shoot sprites in vanilla Fusion code and watch their health.

    python3 tools/spikes/soma-combat/verify_fusion_weakness.py [IMAGE]

IMAGE defaults to build/soma-proto/img-s1-save-room/combined.gba (built by tools/spikes/soma-proto/run.py build
s1-save-room; the soma-proto flag is left clear, so Samus runs Fusion's own code). Samus walks from the Sector 1 save
room through the hatch into room 21, where sprite slot 1 is a ground Zebesian (id 115). The test moves that sprite
in front of her before each shot. For the second and third cases the test rewrites the sprite's id byte (+0x1D), so
Fusion's weakness lookup reads another sprite type's stats; the sprite's AI then also runs as that type, which is a
test artefact. Writes build/verify-soma-combat/weakness.json and screenshots. One session, under 60 s.
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "verify-soma-combat")
IMG = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build", "soma-proto", "img-s1-save-room",
                                                         "combined.gba")
F_MODE, F_ROOM = 0x03000BDE, 0x0300002D
SD = 0x03001244                     # gSamusData
X, Y = SD + 0x16, SD + 0x18
EQ = 0x03001310                     # gEquipment
SPR = 0x03000140                    # gSpriteData, 0x38 per slot
SLOT = 1
ZEB = bool(os.environ.get("ZEB_CONTROL"))   # ZEB_CONTROL=1: Zebesian control only, writes weakness-zeb.json


def sb(t, off):
    return SPR + SLOT * 0x38 + off


def place(t, dx):
    t.write(sb(t, 4), 16, t.read(X, 16) + dx)
    t.write(sb(t, 2), 16, t.read(Y, 16) + 1)


def state(t):
    return {"id": t.read(sb(t, 0x1D), 8), "hp": t.read(sb(t, 0x14), 16), "status": t.read(sb(t, 0), 16),
            "props": t.read(sb(t, 0x34), 8), "missiles": t.read(EQ + 4, 16), "room": t.read(F_ROOM, 8)}


def shoot(t, keys, dx, log, label):
    if "R" in keys:                # arm the missile first: hold R, then press B
        t.keys("R")
        t.run(10)
    place(t, dx)
    before = state(t)
    t.keys(keys)
    t.run(2)
    for _ in range(12):            # keep the sprite in the shot's path while the shot flies
        place(t, dx)
        t.keys("R" if "R" in keys else "none")
        t.run(1)
    t.keys("none")
    t.run(20)
    after = state(t)
    log.append({"label": label, "keys": keys, "before": before, "after": after})


def main():
    os.makedirs(OUT, exist_ok=True)
    t = T.Tracer(IMG, os.path.join(OUT, "tmp"), timeout=58)
    log = []
    try:
        t.cmd("reset")
        t.frames(900, [(F_MODE, 16)], (F_MODE, 16, "==", 1))
        t.run(30)
        for keys, n in [("none", 40), ("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 200),
                        ("none", 30)]:
            t.keys(keys)
            t.run(n)
        log.append({"label": "arrived", "after": state(t)})
        # give missiles (weaponsStatus |= MBF_MISSILES), 20 of 20
        t.write(EQ + 4, 16, 20)
        t.write(EQ + 6, 16, 20)
        t.write(EQ + 0xB, 8, t.read(EQ + 0xB, 8) | 1)
        dx = -160                   # 40 px in front of her (she faces left after walking in)
        # case 1: Zebesian (ground) as placed. Doc: weakness 57 = charge, missile, PB, screw; no bit 1.
        t.write(sb(t, 0x14), 16, 90)
        for i in range(2):
            shoot(t, "B", dx, log, "zebesian-beam-%d" % i)
        t.shot(os.path.join(OUT, "zeb-after-beam.png"))
        shoot(t, "R+B", dx, log, "zebesian-missile")
        if ZEB:                     # control: a missile that does fire hits the Zebesian at this placement
            shoot(t, "R+B", dx, log, "zebesian-missile2")
            for i in range(2):
                shoot(t, "B", dx, log, "zebesian-beam-again-%d" % i)
            raise StopIteration
        t.shot(os.path.join(OUT, "zeb-after-missile.png"))
        # case 2: id 65 (Geron, missile), weakness 56 = missile, PB, screw: beam should do nothing, missile 10.
        t.write(sb(t, 0x1D), 8, 65)
        t.write(sb(t, 0x14), 16, 30)
        for i in range(2):
            shoot(t, "B", dx, log, "geron-beam-%d" % i)
        shoot(t, "R+B", dx, log, "geron-missile")
        t.shot(os.path.join(OUT, "geron-after-missile.png"))
        # case 3: id 18 (Hornoad), weakness 122 = beam, missile, PB, screw, freeze: dies to anything.
        t.write(sb(t, 0x1D), 8, 18)
        t.write(sb(t, 0x14), 16, 30)
        shoot(t, "B", dx, log, "hornoad-beam")
        shoot(t, "R+B", dx, log, "hornoad-missile")
        t.write(sb(t, 0x14), 16, 2)
        shoot(t, "B", dx, log, "hornoad-beam-kill")
        shoot(t, "B", dx, log, "hornoad-beam-kill2")
        t.shot(os.path.join(OUT, "hornoad-after-kill.png"))
    except StopIteration:
        pass
    finally:
        t.close()
    with open(os.path.join(OUT, "weakness-zeb.json" if ZEB else "weakness.json"), "w") as f:
        json.dump(log, f, indent=1)
    for r in log:
        print(r["label"], r.get("before", {}).get("hp"), "->", r["after"]["hp"], "id", r["after"]["id"],
              "status", hex(r["after"]["status"]), "missiles", r["after"]["missiles"], "props", hex(r["after"]["props"]), "room", r["after"]["room"])


if __name__ == "__main__":
    main()
