#!/usr/bin/env python3
"""f-castle-speed spike: the union of access.py runs over the Samus unit's swap windows, by window, with the Fusion
variables (ref/mf/linker.ld) the touched bytes belong to.

    python3 tools/spikes/f-castle-speed/access_sum.py TAG|DIR [...]   # build/f-castle-speed/access-<TAG>/access.txt, or
                                                                      # every map in DIR (AOF_ACCESS_MAP, a suite)"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
WINDOWS = [(0x0000, 0x0058), (0x0058, 0x0140), (0x0140, 0x0680), (0x0680, 0x0C00), (0x0DE8, 0x11E8),
           (0x11E8, 0x1458), (0x1458, 0x1500), (0x4810, 0x4814), (0x4D00, 0x4E00), (0x5300, 0x5400)]


def fusion_iwram_vars():
    s = open(os.path.join(ROOT, "ref", "mf", "linker.ld")).read()
    rows = re.findall(r"\. = 0x([0-9a-fA-F]+); (\w+) = \.;", s)
    k = [i for i, (a, n) in enumerate(rows) if n == "gLastDoorUsed"][0]
    j = k
    while j > 0 and int(rows[j - 1][0], 16) < int(rows[j][0], 16):
        j -= 1
    out = []
    for a, n in rows[j:]:
        a = int(a, 16)
        if out and a < out[-1][0]:
            break
        out.append((a, n))
    return out


def name_of(vars_, off):
    best = None
    for a, n in vars_:
        if a <= off:
            best = (a, n)
        else:
            break
    return "%s+0x%X" % (best[1], off - best[0]) if best else "?"


def main(tags):
    r, w = {}, {}
    files = []
    for tag in tags:
        if os.path.isdir(tag):                         # a folder of AOF_ACCESS_MAP dumps (tools/sram_trace.py)
            files += [os.path.join(tag, f) for f in sorted(os.listdir(tag)) if f.endswith(".txt")]
        else:
            files.append(os.path.join(ROOT, "build", "f-castle-speed", "access-" + tag, "access.txt"))
    print("%d maps" % len(files))
    for path in files:
        for ln in open(path):
            a, rm, wm = ln.split()
            a = int(a, 16) - 0x03000000
            r[a] = r.get(a, 0) | int(rm)
            w[a] = w.get(a, 0) | int(wm)
    vars_ = fusion_iwram_vars()
    for lo, hi in WINDOWS:
        touched = [a for a in range(lo, hi) if (r.get(a, 0) | w.get(a, 0)) & 0x1F]
        written = [a for a in range(lo, hi) if w.get(a, 0) & 0x1F]
        print("== window 0x%04X-0x%04X (%d B): %d touched, %d written" % (lo, hi, hi - lo, len(touched), len(written)))
        # runs of touched bytes
        runs, cur = [], None
        for a in range(lo, hi + 1):
            t = a < hi and (r.get(a, 0) | w.get(a, 0)) & 0x1F
            if t and cur is None:
                cur = a
            elif not t and cur is not None:
                runs.append((cur, a))
                cur = None
        for a, b in runs:
            wr = any(w.get(x, 0) & 0x1F for x in range(a, b))
            who = 0
            for x in range(a, b):
                who |= (r.get(x, 0) | w.get(x, 0)) & 0x1F
            print("   0x%04X-0x%04X %4d B %s who %02X  %s" % (a, b, b - a, "W" if wr else "r", who, name_of(vars_, a)))
    # the pieces src/samus/samus.c exchanges only on a full-window swap (N_FULL): any byte touched there is a fault
    bad = 0
    for lo, hi in DROPPED:
        hit = [a for a in range(lo, hi) if (r.get(a, 0) | w.get(a, 0)) & 0x1F]
        dma = [a for a in range(lo, hi) if (r.get(a, 0) | w.get(a, 0)) & 0x20]
        bad += len(hit) + len(dma)
        print("dropped 0x%04X-0x%04X: %d bytes touched%s; %d by DMA" % (
            lo, hi, len(hit), " " + " ".join("0x%04X" % a for a in hit[:8]) if hit else "", len(dma)))
    print("touched in the dropped pieces:", bad)


DROPPED = [(0x0680, 0x07F8), (0x08D8, 0x0954), (0x0BE8, 0x0C00), (0x1458, 0x1500), (0x4D00, 0x4D1C),
           (0x4D90, 0x4DDC), (0x4DE8, 0x4E00), (0x5300, 0x5400)]


if __name__ == "__main__":
    main(sys.argv[1:])
