"""Measure where Soma's sprite sits in Aria's OAM (priority bits and entry index) in a plain image (no test unit), so
Samus can be drawn as Soma would be (docs/design/port-samus-all.md, item 3). One tracer session, < 60 s.

    python3 tools/spikes/samus-all/soma_oam.py [--arrival castle-corridor-00-00]
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_combined  # noqa: E402
import sram_trace as T  # noqa: E402


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arrival", default="castle-corridor-00-00")
    a = ap.parse_args()
    out = os.path.join(ROOT, "build", "samus-fix")
    d = os.path.join(out, "img-plain-" + a.arrival)
    build_combined.build(units="aria", out_dir=d, cold_boot_arrival="aria:" + a.arrival)
    t = T.Tracer(os.path.join(d, "combined.gba"), os.path.join(out, "scratch"), timeout=40)
    try:
        t.until(1500, 0x02000064, 8, "==", 1)
        t.run(90)
        for k in range(3):
            P = 0x020004E4
            sx, sy = s16(t.read(P + 0x42, 16)), s16(t.read(P + 0x46, 16))
            print("frame", t.frame(), "soma screen", sx, sy)
            for i in range(128):
                a0, a1, a2 = t.read(0x07000000 + i * 8, 16), t.read(0x07000002 + i * 8, 16), t.read(0x07000004 + i * 8, 16)
                if (a0 & 0x300) == 0x200:
                    continue
                y, x = a0 & 0xFF, a1 & 0x1FF
                if x >= 256:
                    x -= 512
                if abs(x - sx) < 48 and (abs(y - sy) < 64 or abs(y + 256 - sy) < 64):
                    print("  oam", i, "x", x, "y", y, "tile", hex(a2 & 0x3FF), "prio", (a2 >> 10) & 3, "pal", a2 >> 12)
            print("  slot0", t.mem(P, 0x84).hex() if hasattr(t, "mem") else "")
            print("  slots", [(i, t.read(0x02012FF0 + 8 * i, 8), hex(t.read(0x02012FF4 + 8 * i, 16))) for i in range(16)])
            t.keys("RIGHT")
            t.run(20)
            t.keys("none")
    finally:
        t.close()


if __name__ == "__main__":
    main()
