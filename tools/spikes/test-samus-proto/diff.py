"""Diff on/off RAM dumps, excluding the swapped ranges, the unit's EWRAM buffers and its draw targets.
    python3 tools/spikes/test-samus-proto/diff.py TAG"""
import os, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
d = os.path.join(ROOT, "build", "test-samus-proto", sys.argv[1])
def rd(m, r): return open(os.path.join(d, "ram-%s-%s.bin" % (m, r)), "rb").read()
EXCL = {"ewram": [(0x30000, 0x3D400), (0x121DC + 6 * 32, 0x121DC + 7 * 32)],
        "iwram": [(0x0000, 0x0100), (0x0960, 0x0C00), (0x0DE8, 0x1500), (0x4D00, 0x4E00), (0x5300, 0x5400),
                  (0x0C58 + 96 * 8, 0x0C58 + 120 * 8), (0x7E00, 0x8000)]}
for r, base in (("ewram", 0x02000000), ("iwram", 0x03000000)):
    a, b = rd("on", r), rd("off", r)
    diffs = [i for i in range(len(a)) if a[i] != b[i] and not any(lo <= i < hi for lo, hi in EXCL[r])]
    print(r, "differing bytes outside exclusions:", len(diffs))
    runs = []
    for i in diffs:
        if runs and i - runs[-1][1] <= 4: runs[-1][1] = i
        else: runs.append([i, i])
    for lo, hi in runs[:40]:
        print("  0x%08X-0x%08X (%d)" % (base + lo, base + hi, hi - lo + 1))
