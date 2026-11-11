#!/usr/bin/env python3
"""Boot a seeded Fusion ROM (no save), press through the title and file select, and screenshot the first room.
    python3 tools/spikes/mars-seed-bounds/boot.py ROM OUTDIR"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import sram_trace  # noqa: E402


def main(rom, out):
    os.makedirs(out, exist_ok=True)
    t = sram_trace.Tracer(rom, out, timeout=55)
    try:
        t.run(300)
        for k in ["START", "A", "A", "A", "A", "A", "A", "A"]:
            t.press(k, hold=4, release=60)
        t.run(600)
        t.shot(os.path.join(out, "boot.png"))
        print("area %d room %d mode %d" % (t.read(0x0300002C, 8), t.read(0x0300002D, 8), t.read(0x03000BDE, 16)))
    finally:
        t.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
