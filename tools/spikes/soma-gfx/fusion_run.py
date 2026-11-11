"""Spike (soma-gfx): run an image built with --test-hooks soma-gfx and a Fusion cold-boot arrival; screenshots of Soma
standing, running right and running left, plus the OAM entries and OBJ palette row 0.

    python3 tools/build_combined.py --units all --cold-boot-arrival fusion:s1-west-tube --test-hooks soma-gfx \
        --out-dir build/soma-gfx/img-proto
    python3 tools/spikes/soma-gfx/fusion_run.py build/soma-gfx/img-proto/combined.gba build/soma-gfx/fusion [vanilla]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import sram_trace as T  # noqa: E402

F_MODE, SAMUS = 0x03000BDE, 0x03001244


def main(img, out, tag="soma"):
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rec = {"shots": []}
    try:
        met, _ = t.until(1500, F_MODE, 16, "==", 1)
        rec["in_game"] = bool(met)
        t.run(150)

        def snap(name):
            p = os.path.join(out, "%s_%s.png" % (tag, name))
            t.shot(p)
            oam = t.mem(0x07000000, 32)
            rec["shots"].append({"name": name, "pose": t.read(SAMUS + 1, 8), "dir": t.read(SAMUS + 0x12, 16),
                                 "x": t.read(SAMUS + 0x16, 16), "y": t.read(SAMUS + 0x18, 16),
                                 "oam0_3": oam.hex(), "pal0": t.mem(0x05000200, 32).hex()})

        snap("stand")
        t.keys("RIGHT")
        for i in range(4):
            t.run(5)
            snap("runR%d" % i)
        t.keys("LEFT")
        t.run(20)
        for i in range(3):
            t.run(5)
            snap("runL%d" % i)
        t.keys(None)
        t.run(30)
        snap("standL")
    finally:
        t.close()
    with open(os.path.join(out, "%s_run.json" % tag), "w") as f:
        json.dump(rec, f, indent=1)
    for s in rec["shots"]:
        print(s["name"], s["pose"], hex(s["dir"]), s["x"], s["y"], s["oam0_3"][:48])


if __name__ == "__main__":
    main(*sys.argv[1:])
