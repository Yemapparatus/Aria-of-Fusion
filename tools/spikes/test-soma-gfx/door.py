"""Spike (test-soma-gfx): the poses.py input sequence up to the spin jump, then a screenshot and the OBJ palette row 0
every 3 frames through the door transition. python3 tools/spikes/test-soma-gfx/door.py IMAGE OUTDIR"""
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
        t.run(150)
        t.keys("DOWN"); t.run(12); t.keys(None); t.run(30)
        t.keys("UP"); t.run(12); t.keys(None); t.run(20)
        t.keys("R"); t.run(12); t.keys("L"); t.run(12); t.keys(None); t.run(20)
        t.keys("A"); t.run(8); t.keys("A+DOWN"); t.run(6); t.keys(None); t.run(60)
        t.keys("RIGHT"); t.run(20); t.keys("RIGHT+A"); t.run(10)
        t.keys("RIGHT")
        for i in range(16):
            t.run(3)
            t.shot(os.path.join(out, "d%02d.png" % i))
            print(i, t.frame(), "pose", t.read(SAMUS + 1, 8), "x", t.read(SAMUS + 0x16, 16),
                  "objpal0", t.mem(0x05000200, 8).hex(), "objpal1", t.mem(0x05000220, 8).hex(),
                  "bgpal", t.mem(0x05000002, 4).hex(), "bldy", t.read(0x04000054, 16))
    finally:
        t.close()


if __name__ == "__main__":
    main(*sys.argv[1:])
