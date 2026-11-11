"""Restore the OLD aria_exit_target behaviour (first record with a matching door wins, linked or not) in the built
aria-bounds-exits image by patching the compiled loop, then run the check. Run from the repository root.
The patch site is found by symbol (units/aria/aria.elf) and its expected bytes are asserted first."""
import os, subprocess, sys
ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C
from emu_checks import aria_bounds as AB
C._STATE["out"] = os.path.join(ROOT, "build", "test-aria-bounds", "mut-oldloop")
C._STATE["images"] = None
orig = C.build_variant
NM = os.path.join(ROOT, ".tools/arm-gnu-toolchain-14.3.rel1/bin/arm-none-eabi-nm")

def broken(name, **opts):
    img, info = orig(name, **opts)
    elf = os.path.join(os.path.dirname(img), "units", "aria", "aria.elf")
    sym = next(int(l.split()[0], 16) for l in subprocess.check_output([NM, elf], text=True).splitlines()
               if l.endswith(" aria_exit_target"))
    d = bytearray(open(img, "rb").read())
    o = sym - 0x08000000
    # expected: ...  ldrh r0,[r3,#0] ; cmp r0,r5 ; bne <ret>  at sym+0x20
    assert d[o + 0x20:o + 0x26] == bytes.fromhex("1888a842f6d1"), d[o + 0x20:o + 0x26].hex()
    d[o + 0x22:o + 0x24] = bytes.fromhex("f7e7")   # b <ret> (sym+0x14): return the first door match, linked or not
    open(img, "wb").write(bytes(d))
    return img, info

C.build_variant = broken
ok, det = AB.exits()
print("aria-bounds-exits", "PASS" if ok else "FAIL", "count", det["count"], "failed", det["failed"])
