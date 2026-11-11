"""Spike (test-soma-gfx): drive a fresh Samus through reachable poses, a pause screen and a long walk, in an image with
or without the soma-gfx unit; per step a screenshot, Samus's pose, OBJ palette RAM and OBJ VRAM (into the output folder
under build/, never committed).

    python3 tools/spikes/test-soma-gfx/poses.py IMAGE OUTDIR
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import sram_trace as T  # noqa: E402

F_MODE, SAMUS = 0x03000BDE, 0x03001244


def main(img, out):
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rec = []
    try:
        met, _ = t.until(1500, F_MODE, 16, "==", 1)
        t.run(150)

        def snap(name):
            t.shot(os.path.join(out, "%s.png" % name))
            with open(os.path.join(out, "%s.pal" % name), "wb") as f:
                f.write(t.mem(0x05000000, 0x400))
            with open(os.path.join(out, "%s.obj" % name), "wb") as f:
                f.write(t.mem(0x06010000, 0x8000))
            with open(os.path.join(out, "%s.oam" % name), "wb") as f:
                f.write(t.mem(0x07000000, 0x400))
            rec.append({"name": name, "frame": t.frame(), "pose": t.read(SAMUS + 1, 8),
                        "x": t.read(SAMUS + 0x16, 16), "y": t.read(SAMUS + 0x18, 16),
                        "bldcnt": t.read(0x03000000 + 0, 8)})

        snap("00_stand")
        t.keys("DOWN"); t.run(12); snap("01_crouch")
        t.keys(None); t.run(30)
        t.keys("UP"); t.run(12); snap("02_aimup")
        t.keys(None); t.run(20)
        t.keys("R"); t.run(12); snap("03_aimdiag_R")
        t.keys("L"); t.run(12); snap("04_aimdiag_L")
        t.keys(None); t.run(20)
        t.keys("A"); t.run(8); snap("05_jump")
        t.keys("A+DOWN"); t.run(6); snap("06_jump_aimdown")
        t.keys(None); t.run(60)
        t.keys("RIGHT"); t.run(20); t.keys("RIGHT+A"); t.run(10); snap("07_spin")
        t.keys("RIGHT"); t.run(40); snap("08_run_after")
        t.keys(None); t.run(40)
        t.keys("B"); t.run(3); snap("09_shoot")
        t.keys(None); t.run(30)
        t.press("START", 4, 90); snap("10_pause")
        t.press("START", 4, 90); snap("11_unpause")
        t.keys("LEFT")
        for i in range(8):
            t.run(30); snap("12_left_%d" % i)
        t.keys(None)
        for i in range(4):
            t.run(30); snap("13_after_%d" % i)
    finally:
        t.close()
    with open(os.path.join(out, "steps.json"), "w") as f:
        json.dump(rec, f, indent=1)
    for r in rec:
        print(r)


if __name__ == "__main__":
    main(*sys.argv[1:])
