#!/usr/bin/env python3
"""Lane P (R2) evidence: tools/rando/patch/dataasm.py against GNU as, on every generated table source found under a
folder (gen/crossings_*.s, soma_start_aria.s, samus_pickups.s, soma_pickups.s of built images).

    python3 tools/spikes/patcher/dataasm_vs_gas.py build/patcher/variants/step1

For each file: assembled by arm-none-eabi-as (the configured toolchain) and its one section's bytes and global symbol
offsets read back (objcopy, readelf), assembled by dataasm, and compared. Prints each file's size and whether both agree.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import projconfig  # noqa: E402
from rando.patch import dataasm  # noqa: E402

NAMES = ("crossings_fusion.s", "crossings_aria.s", "soma_start_aria.s", "samus_pickups.s", "soma_pickups.s")


def gas(cfg, path, tmp):
    obj = os.path.join(tmp, "t.o")
    subprocess.run([projconfig.tool(cfg, "as"), "-mcpu=arm7tdmi", "-o", obj, path], check=True)
    txt = subprocess.run([projconfig.tool(cfg, "readelf"), "-SW", obj], check=True, capture_output=True,
                         text=True).stdout
    secs = [ln.split("]", 1)[1].split()[0] for ln in txt.splitlines() if "] .rodata" in ln]
    if len(secs) != 1:
        raise RuntimeError("%s: sections %r" % (path, secs))
    binp = os.path.join(tmp, "t.bin")
    subprocess.run([projconfig.tool(cfg, "objcopy"), "-O", "binary", "-j", secs[0], obj, binp], check=True)
    with open(binp, "rb") as f:
        data = f.read()
    syms = {}
    for ln in subprocess.run([projconfig.tool(cfg, "readelf"), "-sW", obj], check=True, capture_output=True,
                             text=True).stdout.splitlines():
        p = ln.split()
        if len(p) >= 8 and p[4] == "GLOBAL" and p[6] not in ("UND", "ABS"):
            syms[p[7]] = int(p[1], 16)
    return data, syms


def main(argv):
    if len(argv) != 1:
        print(__doc__)
        return 1
    cfg = projconfig.load()
    bad = n = 0
    sizes = {}
    with tempfile.TemporaryDirectory() as tmp:
        for root, _, files in sorted(os.walk(argv[0])):
            for fn in sorted(files):
                if fn not in NAMES:
                    continue
                p = os.path.join(root, fn)
                with open(p, encoding="utf-8") as f:
                    text = f.read()
                gd, gs = gas(cfg, p, tmp)
                dd, labels, globs = dataasm.assemble(text, fn)
                ds = {g: labels[g] for g in globs}
                # objcopy -O binary drops trailing bytes only if the section ends in .space? it keeps them; compare
                ok = gd == dd and gs == ds
                n += 1
                bad += not ok
                sizes[fn] = max(sizes.get(fn, 0), len(dd))
                if not ok:
                    print("DIFFERENT %s (%d vs %d bytes; symbols %s)" % (p, len(gd), len(dd),
                                                                       sorted(set(gs.items()) ^ set(ds.items()))[:4]))
    print("%d files, %d differ; largest sizes: %s" % (n, bad, ", ".join("%s %d" % kv for kv in sorted(sizes.items()))))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
