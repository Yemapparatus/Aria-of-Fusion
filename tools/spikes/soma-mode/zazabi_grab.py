#!/usr/bin/env python3
"""soma-mode spike (research only): Zazabi's grab with Soma (the lead's answers of 2026-11-19; src/soma/soma.c
zaz_held, struct Zaz at 0x03006790). The soma-boss-zazabi image and walk into the arena (tools/emu_checks/soma_boss.py),
then: he stands still below Zazabi until it grabs him (struct Zaz +0 on, Fusion's pose 0x3C); some frames held (HP
before and after: the drain); Buer given (blue soul 4, MP 200) and R: the spit (Zaz +2); then, Buer taken away and HP 7,
a second grab: eaten, his death (Fusion's pose 0x3E). Prints the frames; screenshots under build/probe-zazabi/.

    python3 tools/spikes/soma-mode/zazabi_grab.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.chdir(ROOT)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
import sram_trace as T  # noqa: E402

ZG = 0x03006790
PB = 0x0203E800 + 0x10


def zg(t):
    b = t.mem(ZG, 8)
    return {"on": b[0], "grabs": b[1], "spits": b[2], "drains": b[3], "frames": b[6] | b[7] << 8}


def main():
    sm = json.load(open("layout.json"))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    C.set_out("build/probe-zazabi")
    img, _ = C.build_variant("zazabi-grab", units="all", front_end=True, hero_screen=True, hero_units=True,
                             links=sm["links"], **opts)
    out = "build/probe-zazabi"
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    P = []
    p = AP.Play(t, P)
    want = lambda c, m, *a: None  # noqa: E731
    try:
        B.to_station(t, p, P, want)
        B.warp(t, 2, 40)
        t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | 4)
        B.hold(t, "RIGHT", 10)
        B.to_x(t, 330)
        B.hold(t, "RIGHT+A", 20)
        B.hold(t, "RIGHT", 1)
        B.hold(t, "RIGHT+A", 24)
        B.hold(t, "RIGHT", 80)
        t.write(B.SOMA_HP, 16, 300)
        print("landed", t.read(B.F_X, 16), t.read(B.F_Y, 16))
        for phase in ("buer", "eaten"):
            grabbed = None
            for i in range(3000):
                z = B.find(t, B.ZAZABI)
                x = t.read(B.F_X, 16)
                k = "none"
                if z and abs(z["x"] - x) > 16:
                    k = "RIGHT" if z["x"] > x else "LEFT"
                t.keys(k)
                t.write(B.SOMA_HP, 16, 300)              # (the fight's touches are not what is measured here)
                t.run(1)
                if zg(t)["on"]:
                    grabbed = i
                    break
            t.keys("none")
            print(phase, "grabbed after", grabbed, zg(t), "pose", hex(t.read(B.F_POSE, 8)), "hp", t.read(B.SOMA_HP, 16),
                  "zazabi", B.find(t, B.ZAZABI))
            if grabbed is None:
                break
            t.shot(os.path.join(out, "%s-0-grabbed.png" % phase))
            hp0 = t.read(B.SOMA_HP, 16)
            t.run(150)
            print("  held 150:", zg(t), "pose", hex(t.read(B.F_POSE, 8)), "hp", hp0, "->", t.read(B.SOMA_HP, 16),
                  "energy", t.read(0x03001310, 16))
            t.shot(os.path.join(out, "%s-1-held.png" % phase))
            if phase == "buer":
                i = 3                                  # Buer: blue byte 4, owned at +0xF8 nibble 4
                t.write(PB + 0xF8 + 2, 8, t.read(PB + 0xF8 + 2, 8) | 1)
                t.write(PB + 0x0E, 8, 4)
                t.write(0x030061C5, 8, 4)
                t.write(0x03006032, 16, 200)
                t.keys("R")
                t.run(2)
                t.keys("none")
                for f in range(200):
                    t.run(1)
                    if not zg(t)["on"]:
                        break
                print("  R:", "freed after", f, zg(t), "pose", hex(t.read(B.F_POSE, 8)), "knock",
                      t.read(0x03006003, 8), "wheels", t.read(0x030061C4, 8))
                t.run(30)
                t.shot(os.path.join(out, "buer-2-spat.png"))
                t.write(PB + 0x0E, 8, 0)
                t.write(0x030061C5, 8, 0)
                t.write(0x030061C4, 8, 0)
                t.run(60)
            else:
                t.write(B.SOMA_HP, 16, 7)
                for f in range(600):
                    t.run(1)
                    if t.read(B.F_POSE, 8) == 0x3E:
                        break
                print("  eaten:", "dying after", f, "pose", hex(t.read(B.F_POSE, 8)), "hp", t.read(B.SOMA_HP, 16), zg(t))
                t.shot(os.path.join(out, "eaten-2-dying.png"))
    finally:
        t.close()


if __name__ == "__main__":
    main()
