#!/usr/bin/env python3
"""samus-weapons spike: the charged shot's sprites, station against castle: every OAM entry that is not her body
(Fusion tile, palette row, size, position relative to her) and whether the tile bytes and the palette colours the
castle shows equal the station's. Image: the tree as built (variant demo-mars under build/samus-weapons/repaired)."""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
import sram_trace as T  # noqa: E402

SB = 0x02035800
SIZES = {(0, 0): (1, 1), (0, 1): (2, 2), (0, 2): (4, 4), (0, 3): (8, 8), (1, 0): (2, 1), (1, 1): (4, 1),
         (1, 2): (4, 2), (1, 3): (8, 4), (2, 0): (1, 2), (2, 1): (1, 4), (2, 2): (2, 4), (2, 3): (4, 8)}


def entries(d, n=128):
    out = []
    for i in range(n):
        a0, a1, a2 = (d[i * 8] | d[i * 8 + 1] << 8, d[i * 8 + 2] | d[i * 8 + 3] << 8, d[i * 8 + 4] | d[i * 8 + 5] << 8)
        if (a0 & 0x300) == 0x200 or 160 <= (a0 & 0xFF) < 192:
            continue
        out.append((a2 & 0x3FF, a2 >> 12, SIZES[(a0 >> 14, a1 >> 14)], a1 & 0x1FF, a0 & 0xFF, (a1 >> 12) & 3))
    return out


def tile(t, n):
    return t.mem(0x06010000 + n * 32, 32)


def dump(t, castle, label):
    vram = t.mem(0x06010000, 0x8000)
    pal = t.mem(0x05000200, 0x200)
    if castle:
        n = t.read(SB + 0x11EE, 8)
        her = entries(t.mem(SB + 0xDE8, n * 8), n)
    else:
        her = entries(t.mem(0x07000000, 0x400))
    res = []
    for tl, p, (w, h), x, y, fl in her:
        if tl < 0x80 and not castle or tl >= 0x200:
            continue
        res.append((tl, p, w, h, x, y, fl))
    print(label, "entries", [(hex(a), "p%d" % b, "%dx%d" % (c, d), e, f, g) for a, b, c, d, e, f, g in res])
    return vram, pal, res


def main():
    out = os.path.join(ROOT, "build", "samus-weapons", "repaired")
    img = os.path.join(out, "images", "demo-mars", "combined.gba")
    seq = [("B", 90), ("none", int(sys.argv[1]) if len(sys.argv) > 1 else 3)]
    t = T.Tracer(img, os.path.join(out, "tmp"))
    try:
        t.sram_load(bytes([0xFF]) * C.savelayout.load().chip_size)
        t.cmd("reset")
        F.wait_screen(t)
        for k in ("A", "A", "UP", "A"):
            F.key(t, k)
        t.until(900, 0x03000BDE, 16, "==", 1)
        t.run(200)
        t.keys("RIGHT"); t.run(40); t.keys("none"); t.run(20)
        for k, n in seq:
            t.keys(k); t.run(n)
        sv, sp, se = dump(t, False, "station")
        t.shot(os.path.join(out, "dbg-station.png"))
        t.run(60)
        t.keys("LEFT")
        for _ in range(400):
            t.run(2)
            if t.read(0x0203F7F0) == 0x56495331 and t.read(0x02000064, 8) == 1 and t.read(0x0203F5C4, 8) == 1:
                break
        t.keys("none"); t.run(40)
        t.keys("LEFT"); t.run(40); t.keys("none"); t.run(20)
        for k, n in seq:
            t.keys(k); t.run(n)
        cv, cp, ce = dump(t, True, "castle ")
        t.shot(os.path.join(out, "dbg-castle.png"))
        hw = entries(t.mem(0x07000000, 0x400))
        print("castle hardware", [(hex(a), "p%d" % b, "%dx%d" % c, d, e) for a, b, c, d, e, f in hw if a >= 0x300])
        print("weapons block", t.mem(0x0203DD00, 0x40).hex())
        cells = [int.from_bytes(t.mem(0x0203DD40 + 2 * i, 2), "little") for i in range(32)]
        # compare tile bytes: castle Aria tile for each Fusion tile of her entries
        for tl, p, w, h, x, y, fl in ce:
            for j in range(h):
                for i in range(w):
                    ft = tl + i + 32 * j
                    if ft < 0x80:
                        at = 0x380 + ft
                    elif ft < 0xC0:
                        at = 0x340 + ft - 0x80
                    elif ft in cells[:cv and 32]:
                        c = cells.index(ft)
                        at = 0x3D0 + (c & 15) + ((c >> 4) << 5)
                    else:
                        print("  tile", hex(ft), "not in a cell")
                        continue
                    same = cv[at * 32:at * 32 + 32] == sv[ft * 32:ft * 32 + 32]
                    if not same and ft >= 0x80:
                        print("  tile %s (Aria %s) differs from the station's" % (hex(ft), hex(at)))
        rows = {0: 6, 1: 5, 2: 15, 3: 2, 4: 3}
        for fr, ar in rows.items():
            print("  palette Fusion row %d -> Aria row %d: %s" % (fr, ar, "same" if sp[fr * 32 + 2:fr * 32 + 32] ==
                  cp[ar * 32 + 2:ar * 32 + 32] else "DIFFERENT"))
    finally:
        t.close()


if __name__ == "__main__":
    main()
