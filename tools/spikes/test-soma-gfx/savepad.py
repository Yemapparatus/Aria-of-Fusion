"""Spike (test-soma-gfx): from the s1-save-room arrival, walk right onto the save pad and take screenshots while the pad
runs. python3 tools/spikes/test-soma-gfx/savepad.py IMAGE OUTDIR"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import sram_trace as T  # noqa: E402

F_MODE, SAMUS = 0x03000BDE, 0x03001244


def main(img, out):
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"))
    try:
        t.until(1500, F_MODE, 16, "==", 1)
        t.run(60)
        t.keys("RIGHT")
        for i in range(60):
            t.run(2)
            x = t.read(SAMUS + 0x16, 16)
            if x >= 288 + 4 * 124:
                break
        t.keys(None)
        t.run(20)
        for i in range(12):
            t.run(20)
            t.shot(os.path.join(out, "p%02d.png" % i))
            print(i, t.frame(), "pose", t.read(SAMUS + 1, 8), "x", t.read(SAMUS + 0x16, 16), "y", t.read(SAMUS + 0x18, 16))
    finally:
        t.close()


if __name__ == "__main__":
    main(*sys.argv[1:])
