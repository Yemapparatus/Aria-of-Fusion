"""Crop a runner picture and scale it up (lane PC's tools/spikes/m15-playtest/zoom.py, as a function)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "m15-playtest"))
from zoom import write_png  # noqa: E402
from emu_checks.handover import png_pixels  # noqa: E402


def zoom(src, dst, x0, y0, x1, y1, k=6):
    w, _, px = png_pixels(src)
    out = bytearray()
    for y in range(y0, y1):
        row = bytearray()
        for x in range(x0, x1):
            row += bytes(px[(y * w + x) * 3:(y * w + x) * 3 + 3]) * k
        out += row * k
    write_png(dst, (x1 - x0) * k, (y1 - y0) * k, out)
