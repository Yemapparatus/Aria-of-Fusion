"""Spike (soma-gfx): a strip of Soma's walk cycle in Fusion (image with --test-hooks soma-gfx, cold-boot arrival
fusion:md-docking-hall). Holds LEFT, crops a 64 x 72 px box around the hero every 3 frames, writes one PNG strip.
    python3 tools/spikes/soma-gfx/walk_strip.py IMAGE OUTDIR
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import sram_trace as T  # noqa: E402
import zoom  # noqa: E402

S = 0x03001244


def main(img, out, n=12, step=3):
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"))
    crops = []
    try:
        t.until(1500, 0x03000BDE, 16, "==", 1)
        t.run(150)
        t.keys("LEFT")
        t.run(10)
        for i in range(n):
            t.run(step)
            p = os.path.join(out, "walk_%02d.png" % i)
            t.shot(p)
            sx = (t.read(S + 0x16, 16) >> 2) - (t.read(0x03001228, 16) >> 2)
            sy = (t.read(S + 0x18, 16) >> 2) - (t.read(0x0300122A, 16) >> 2)
            w, h, rows = zoom.read_png(p)
            x0 = max(0, min(w - 64, sx - 32))
            y0 = max(0, min(h - 72, sy - 66))
            crops.append([rows[y][x0 * 3:(x0 + 64) * 3] for y in range(y0, y0 + 72)])
    finally:
        t.close()
    s = 3
    strip = []
    for y in range(72):
        r = b"".join(b"".join(c[y][x * 3:x * 3 + 3] * s for x in range(64)) for c in crops)
        strip += [r] * s
    zoom.write_png(os.path.join(out, "walk_strip.png"), 64 * s * len(crops), 72 * s, strip)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
