"""Spike (test-soma-gfx): boot an image at its cold-boot arrival and take a screenshot plus Samus's pose every N frames;
optional held keys after the first shots.

    python3 tools/spikes/test-soma-gfx/arrive.py IMAGE OUTDIR [KEYS] [EVERY] [COUNT]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import sram_trace as T  # noqa: E402

F_MODE, SAMUS = 0x03000BDE, 0x03001244


def main(img, out, keys="", every="20", count="15"):
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rec = []
    try:
        met, _ = t.until(1500, F_MODE, 16, "==", 1)
        for i in range(int(count)):
            if i == 5 and keys:
                t.keys(keys)
            t.run(int(every))
            p = os.path.join(out, "a%02d.png" % i)
            t.shot(p)
            rec.append({"i": i, "frame": t.frame(), "pose": t.read(SAMUS + 1, 8), "x": t.read(SAMUS + 0x16, 16),
                        "y": t.read(SAMUS + 0x18, 16), "oam0": t.mem(0x07000000, 16).hex()})
    finally:
        t.close()
    json.dump(rec, open(os.path.join(out, "steps.json"), "w"), indent=1)
    for r in rec:
        print(r)


if __name__ == "__main__":
    main(*sys.argv[1:])
