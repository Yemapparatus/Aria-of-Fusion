#!/usr/bin/env python3
"""sp-margin spike: two one-frame tracer profiles (runfire.py PROF=A-B) side by side, by function, in scanlines
(funcmap.py's names; UNITS names the image's units folder for the hero units' symbols).

    UNITS=build/sp-margin/images/<image>/units python3 tools/spikes/sp-margin/pdiff.py PROF_A.txt PROF_B.txt"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
os.chdir(ROOT)
spec = importlib.util.spec_from_file_location("funcmap", os.path.join(ROOT, "tools/spikes/samus-speed/funcmap.py"))
fm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fm)


def load(f):
    t = {}
    for line in open(f):
        a, c = line.split()
        a = int(a, 16)
        if a >= 0x08000000:
            n = fm.name(a).split("+")[0]
        else:
            n = "IWRAM %X" % (a & ~0xFF) if a >> 24 == 3 else "EWRAM" if a >> 24 == 2 else "BIOS"
        t[n] = t.get(n, 0) + int(c)
    return t


A, B = load(sys.argv[1]), load(sys.argv[2])
print("total %.1f %.1f" % (sum(A.values()) / 1232, sum(B.values()) / 1232))
d = {k: A.get(k, 0) - B.get(k, 0) for k in set(A) | set(B)}
for k, v in sorted(d.items(), key=lambda x: -abs(x[1]))[:int(os.environ.get("TOP", "30"))]:
    print("%7.2f  %7.2f %7.2f  %s" % (v / 1232, A.get(k, 0) / 1232, B.get(k, 0) / 1232, k))
