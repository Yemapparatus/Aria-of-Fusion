#!/usr/bin/env python3
"""samus-speed spike: names for the code addresses of a tracer profile (tools/sram_trace.c "prof N PATH": cycles per
16-byte block of code). Fusion functions from the decomp's "@brief ADDR | SIZE" notes and asm labels (ref/mf), Aria's
from its asm labels and "@brief" notes (ref/cvaos, +0x800000 in the combined image), the hero units' from their ELF
symbols (build/demo-mars/units, or the folder UNITS names). Reads reference clones and build outputs only.

    python3 tools/spikes/samus-speed/funcmap.py PROFILE.txt FRAMES     # scanlines a frame, by function

Names are the nearest function at or below an address; a ".end" suffix marks an address past a function's known size
(an undocumented function follows). Profiles are of the MARS demo (MARS code beyond the vanilla functions is named by
its nearest vanilla neighbour)."""
import re, glob, subprocess, bisect, os, pickle
def build():
    fns = []
    for f in glob.glob("ref/mf/src/**/*.c", recursive=True):
        s = open(f, errors="ignore").read()
        for m in re.finditer(r"@brief ([0-9a-fA-F]+) \| ([0-9a-fA-F]+) \|", s):
            rest = s[m.end():m.end() + 3000]
            k = rest.find("*/")
            n = re.search(r"\n\s*(?:static\s+)?[\w\*]+[\s\*]+(\w+)\s*\(", rest[k:]) if k >= 0 else None
            fns.append((0x08000000 + int(m.group(1), 16), int(m.group(2), 16), "F:" + (n.group(1) if n else "?")))
    for f in glob.glob("ref/mf/asm/**/*.s", recursive=True):
        for line in open(f, errors="ignore"):
            m = re.match(r"\s*thumb_func_start (\w+)", line) or re.match(r"(\w+): @ 0x([0-9A-Fa-f]{8})", line)
            if m and m.lastindex == 2:
                fns.append((int(m.group(2), 16), 0, "F:" + m.group(1)))
    for f in glob.glob("ref/cvaos/asm/**/*.s", recursive=True):
        for line in open(f, errors="ignore"):
            m = re.match(r"(\w+): @ 0x([0-9A-Fa-f]{8})", line)
            if m and int(m.group(2), 16) >= 0x08000000:
                fns.append((int(m.group(2), 16) + 0x800000, 0, "A:" + m.group(1)))
    for f in glob.glob("ref/cvaos/src/**/*.c", recursive=True):
        s = open(f, errors="ignore").read()
        for m in re.finditer(r"@brief ([0-9a-fA-F]+) \|[^\n]*\n(?:[^\n]*\n)*?\*/\s*\n([^\n(]*?)(\w+)\(", s):
            fns.append((0x08000000 + int(m.group(1), 16) + 0x800000, 0, "A:" + m.group(3)))
    nm = ".tools/arm-gnu-toolchain-14.3.rel1/bin/arm-none-eabi-nm"
    for elf in glob.glob(os.environ.get("UNITS", "build/demo-mars/units") + "/*/*.elf"):
        unit = elf.split("/")[-2]
        for line in subprocess.check_output([nm, "-n", elf], text=True).splitlines():
            p = line.split()
            if len(p) == 3 and p[1] in "tT" and int(p[0], 16) >= 0x09000000:
                fns.append((int(p[0], 16) & ~1, 0, unit + ":" + p[2]))
    fns.sort()
    return fns
fns = build()
addrs = [f[0] for f in fns]
def name(a):
    i = bisect.bisect_right(addrs, a) - 1
    if i < 0: return "?"
    if fns[i][1] and a >= fns[i][0] + fns[i][1]:
        return "%s.end+0x%X" % (fns[i][2], a - fns[i][0] - fns[i][1])
    return "%s+0x%X" % (fns[i][2], a - fns[i][0])
if __name__ == "__main__":
    import sys
    tot = {}
    rows = [l.split() for l in open(sys.argv[1])]
    allc = sum(int(c) for a, c in rows)
    for a, c in rows:
        a = int(a, 16); n = name(a).split("+")[0] if a >= 0x08000000 else ("IWRAM" if a >> 24 == 3 else "EWRAM" if a >> 24 == 2 else "BIOS/other")
        tot[n] = tot.get(n, 0) + int(c)
    print("total cycles in top blocks", allc, "(%.1f lines)" % (allc / 1232))
    for n, c in sorted(tot.items(), key=lambda x: -x[1])[:45]:
        print("%7.2f lines  %s" % (c / 1232 / int(sys.argv[2]), n))
