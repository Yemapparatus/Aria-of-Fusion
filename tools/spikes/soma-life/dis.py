#!/usr/bin/env python3
"""Disassemble a few bytes of a Fusion base at a vanilla address, on screen only (no ROM bytes are written to a file
that is kept): to write an orig stub's mnemonics and to see whether MARS changed a routine's entry.

    python3 tools/spikes/soma-life/dis.py ADDR [LEN] [BASE ...]      (bases: vanilla mars mars-demo)
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
import fusion_base  # noqa: E402

OD = os.path.join(TOOLS, "..", ".tools", "arm-gnu-toolchain-14.3.rel1", "bin", "arm-none-eabi-objdump")


def main():
    addr = int(sys.argv[1], 16)
    n = int(sys.argv[2], 0) if len(sys.argv) > 2 else 16
    bases = sys.argv[3:] or ["vanilla", "mars"]
    seen = {}
    for b in bases:
        rom = fusion_base.rom(None if b == "vanilla" else b)
        if isinstance(rom, str):
            rom = open(rom, "rb").read()
        chunk = bytes(rom[addr - 0x08000000: addr - 0x08000000 + n])
        if chunk in seen:
            print("%s: same bytes as %s" % (b, seen[chunk]))
            continue
        seen[chunk] = b
        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(chunk)
        try:
            out = subprocess.check_output([OD, "-D", "-b", "binary", "-marm", "-Mforce-thumb",
                                           "--adjust-vma=0x%x" % addr, f.name], text=True)
        finally:
            os.remove(f.name)
        print(b)
        print("\n".join(ln for ln in out.splitlines() if ":\t" in ln))


if __name__ == "__main__":
    main()
