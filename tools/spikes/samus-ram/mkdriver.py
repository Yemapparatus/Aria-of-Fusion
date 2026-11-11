#!/usr/bin/env python3
"""Build the samus-ram spike's RAM-map tracer: tools/sram_trace.c with ram_map.inc spliced in.

Writes build/samus-ram/ram_trace.c and compiles build/samus-ram/bin/ram_trace against the same libmgba SDK as the
save-chip tracer (tools/sram_trace.py sdk_dir). Research only; nothing in the test suite uses it.
"""
import os
import subprocess
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "build", "samus-ram")
BIN = os.path.join(OUT, "bin", "ram_trace")

SUBS = [
    ("static struct ARMMemory orig;\n", ""),
    ("static uint32_t hookLoad8(", '#include "ram_map.inc"\n\nstatic uint32_t hookLoad8('),
    ("\trecordRead(a);\n\tif (policy", "\trecordRead(a);\n\tramMark(a, 1, 0);\n\tif (policy"),
    ("\trecordRead(a);\n\treturn orig.load16", "\trecordRead(a);\n\tramMark(a & ~1u, 2, 0);\n\treturn orig.load16"),
    ("\trecordRead(a);\n\treturn orig.load32", "\trecordRead(a);\n\tramMark(a & ~3u, 4, 0);\n\treturn orig.load32"),
    ("\trecord(a, 8, (uint8_t) v);", "\trecord(a, 8, (uint8_t) v);\n\tramMark(a, 1, 1);"),
    ("\trecord(a, 16, (uint16_t) v);", "\trecord(a, 16, (uint16_t) v);\n\tramMark(a & ~1u, 2, 1);"),
    ("\trecord(a, 32, (uint32_t) v);", "\trecord(a, 32, (uint32_t) v);\n\tramMark(a & ~3u, 4, 1);"),
    ("\treturn orig.storeMultiple(c, base, mask, dir, cc);",
     "\tramMarkMultiple(base, mask, dir, 1);\n\treturn orig.storeMultiple(c, base, mask, dir, cc);"),
    ("\t\tcpu->memory.load32 = hookLoad32;", "\t\tcpu->memory.load32 = hookLoad32;\n\t\tcpu->memory.loadMultiple = hookLoadMultiple;"),
    ("\tevents = malloc(", "\tramInit();\n\tevents = malloc("),
    ('\t\tif (!strcmp(c, "quit")) {', '\t\tif (ramCommand(ac, av)) continue;\n\t\tif (!strcmp(c, "quit")) {'),
]


def main():
    src = open(os.path.join(ROOT, "tools", "sram_trace.c")).read()
    for a, b in SUBS:
        if src.count(a) != 1:
            raise SystemExit("splice point not unique or missing: %r (%d)" % (a, src.count(a)))
        src = src.replace(a, b)
    os.makedirs(os.path.join(OUT, "bin"), exist_ok=True)
    c = os.path.join(OUT, "ram_trace.c")
    with open(c, "w") as fh:
        fh.write(src)
    sdk = sram_trace.sdk_dir()
    subprocess.run(["gcc", "-O2", "-std=gnu11", "-Wall", "-I", os.path.join(sdk, "include"), "-I", HERE, c,
                    os.path.join(sdk, "lib", "libmgba.a"), "-lm", "-lpthread", "-o", BIN], check=True, timeout=120)
    print(BIN)


if __name__ == "__main__":
    main()
