#!/usr/bin/env python3
"""soma-mode spike (research only): the elevator's floor panel during a ride (docs/design/m8-soma-mode.md 43; the
lead's report of 2026-11-12). Fusion draws it as Samus's arm-cannon part in the pose SPOSE_USING_ELEVATOR (mf
SamusDraw, gSamusGraphicsInfo.unk_26 & 0x2000; sArmCannonOam_UsingElevator, palette row 3, tiles 0x40-0x45 and
0x60-0x65 from sArmCannonGfx_Elevator_Top/Bottom). New as HERO (samus or soma, env HERO), a hand-over to the elevator
arrival 0x0018 (Main Deck to Sector 1, rides down), then per frame for FRAMES frames: Samus's pose, her position, the
OAM entries using palette row 3 (and their tiles' first words), OBJ palette row 3. Writes
build/soma-mode/elevator-panel-<hero>.json and a few screenshots.

    HERO=samus python3 tools/spikes/soma-mode/elevator_panel.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402

POSE, F_X, F_Y = 0x03001245, 0x03001244 + 0x16, 0x03001244 + 0x18
ARR = int(os.environ.get("ARR", "0x0018"), 0)


def oam(t):
    m = bytes(t.mem(0x07000000, 1024))
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(m[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 & 0x0300) == 0x0200:
            continue
        out.append((i, a0, a1, a2))
    return out


def main():
    hero = os.environ.get("HERO", "samus")
    frames = int(os.environ.get("FRAMES", "400"))
    out = os.path.join(ROOT, "build", "soma-mode")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    img, _ = C.build_variant("spike-elevator-panel", units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe")
    t = F.tracer(img, out, "elev-" + hero)
    res = {"hero": hero, "rows": []}
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        F.wait_screen(t)
        F.key(t, "A")
        F.key(t, "A")
        if hero == "soma":
            F.key(t, "DOWN")
        t.keys("A")
        F.catch_entry(t, 40)
        t.keys("none")
        t.until(600, F.A_GS, 8, "==", 4)
        t.run(20)
        for i, a in enumerate((5, ARR & 0xFF, ARR >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, 11)
        res["entry"] = F.catch_entry(t, 60)
        for f in range(frames):
            t.run(1)
            o = oam(t)
            p3 = [(i, a0, a1, a2, bytes(t.mem(0x06010000 + (a2 & 0x3FF) * 32, 8)).hex()) for i, a0, a1, a2 in o
                  if (a2 >> 12) == 3]
            res["rows"].append({"f": f, "pose": t.read(POSE, 8), "x": t.read(F_X, 16), "y": t.read(F_Y, 16),
                                "p3": p3, "pal3": bytes(t.mem(0x05000260, 32)).hex()})
            if f in (60, 120, 200):
                t.shot(os.path.join(out, "elev-%s-%03d.png" % (hero, f)))
    finally:
        t.close()
    with open(os.path.join(out, "elevator-panel-%s.json" % hero), "w") as fh:
        json.dump(res, fh)
    last = None
    for r in res["rows"]:
        key = (r["pose"], len(r["p3"]), r["pal3"][:16])
        if key != last:
            print(r["f"], "pose 0x%02X" % r["pose"], "x", r["x"], "y", r["y"], "pal3", r["pal3"][:24],
                  [(i, hex(a0), hex(a1), hex(a2), d) for i, a0, a1, a2, d in r["p3"]][:3])
            last = key


if __name__ == "__main__":
    main()
