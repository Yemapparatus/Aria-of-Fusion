#!/usr/bin/env python3
"""Assemble the combined 32 MiB image (v0).  Usage: python3 tools/build_combined.py [--out build/combined.gba]

Needs build/aria/aria-relocated.bin from tools/reloc_aria.py (`make aria-reloc`).

Image (addresses from layout.json):
  0x08000000  Fusion, unchanged except header word 0, which becomes `b boot_selector`
  0x08800000  Aria relocated by ARIA_DELTA (its own header copy there is inert data)
  0x09000000  kernel: src/kernel/*.s assembled and linked with the configured Arm toolchain
  elsewhere   0xFF

The header stays valid: Nintendo logo and title/code/complement are Fusion's, and the complement is recomputed and
checked (it covers 0xA0-0xBC, which word 0 is not part of).

What v0 does NOT do yet: hand over at doors (each game only reaches its own world) and share a save (each game
uses SRAM as it does alone; booting one game may erase the other's SRAM data, see review-combined-rom.md R-a).
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout  # noqa: E402
import projconfig  # noqa: E402
import verify_roms  # noqa: E402

KERNEL_SRC = ["src/kernel/boot_selector.s"]
KERNEL_LD = "src/kernel/kernel.ld"
KEY_BITS = {"A": 0, "B": 1, "SELECT": 2, "START": 3, "RIGHT": 4, "LEFT": 5, "UP": 6, "DOWN": 7, "R": 8, "L": 9}
LIMITATIONS = ("v0: boot selector only. No door handover between the games and no shared save yet: each game "
               "uses SRAM as if alone, and Fusion's boot may erase Aria's SRAM data.")


def arm_b(src, dst):
    """ARM `b dst` placed at src (always-condition). Reach is +-32 MiB."""
    off = dst - (src + 8)
    if off & 3 or not (-(1 << 25) <= off < (1 << 25)):
        raise ValueError("ARM branch out of range: 0x%08X -> 0x%08X" % (src, dst))
    return 0xEA000000 | ((off >> 2) & 0xFFFFFF)


def decode_arm_b(word, src):
    """Target of an always-condition ARM `b` at src; ValueError if word is not one."""
    if word >> 24 != 0xEA:
        raise ValueError("not an ARM b instruction: 0x%08X" % word)
    off = word & 0xFFFFFF
    if off & 0x800000:
        off -= 0x1000000
    return src + 8 + off * 4


def header_complement(hdr):
    """GBA header checksum byte 0xBD: -(sum of 0xA0..0xBC) - 0x19, mod 256. The BIOS refuses a wrong value."""
    return (-(sum(hdr[0xA0:0xBD]) + 0x19)) & 0xFF


def build_kernel(cfg, L, defs, outdir):
    """Assemble and link src/kernel into a flat binary for KERNEL_BASE. Returns (bytes, symbols)."""
    os.makedirs(outdir, exist_ok=True)
    as_, ld, objcopy, nm = (projconfig.tool(cfg, t) for t in ("as", "ld", "objcopy", "nm"))
    objs = []
    for src in KERNEL_SRC:
        obj = os.path.join(outdir, os.path.basename(src) + ".o")
        cmd = [as_, "-mcpu=arm7tdmi", "-o", obj, os.path.join(projconfig.ROOT, src)]
        for k, v in defs.items():
            cmd += ["--defsym", "%s=0x%X" % (k, v)]
        subprocess.run(cmd, check=True)
        objs.append(obj)
    elf, binp = os.path.join(outdir, "kernel.elf"), os.path.join(outdir, "kernel.bin")
    subprocess.run([ld, "-T", os.path.join(projconfig.ROOT, KERNEL_LD), "--defsym",
                    "KERNEL_BASE=0x%X" % L.new_code_base, "-Map", os.path.join(outdir, "kernel.map"),
                    "-o", elf] + objs, check=True)
    subprocess.run([objcopy, "-O", "binary", elf, binp], check=True)
    syms = {}
    for line in subprocess.run([nm, elf], check=True, capture_output=True, text=True).stdout.splitlines():
        parts = line.split()
        if len(parts) == 3:
            syms[parts[2]] = int(parts[0], 16)
    with open(binp, "rb") as f:
        return f.read(), syms


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(projconfig.BUILD, "combined.gba"))
    a = ap.parse_args()
    if not projconfig.under_build(a.out):
        raise SystemExit("refusing to write outside build/: %s" % a.out)
    cfg, L = projconfig.load(), layout.load()
    fusion = verify_roms.verified_rom("fusion", cfg, L)
    aria = verify_roms.verified_rom("aria", cfg, L)
    rel_path = os.path.join(projconfig.BUILD, "aria", "aria-relocated.bin")
    if not os.path.isfile(rel_path):
        raise SystemExit("missing %s: run `make aria-reloc` first" % rel_path)
    with open(rel_path, "rb") as f:
        rel = f.read()
    if len(rel) != len(aria):
        raise SystemExit("%s has the wrong size" % rel_path)

    fus, ari = L.games["fusion"], L.games["aria"]
    # Each game's crt0 is wherever its own header branch points; Aria's moves by ARIA_DELTA.
    fusion_entry = L.to_combined("fusion", decode_arm_b(int.from_bytes(fusion[0:4], "little"), 0x08000000))
    aria_entry = L.to_combined("aria", decode_arm_b(int.from_bytes(aria[0:4], "little"), 0x08000000))
    key = L.boot_selector["key"]
    defs = {"FUSION_ENTRY": fusion_entry, "ARIA_ENTRY": aria_entry, "BOOT_KEY_MASK": 1 << KEY_BITS[key]}
    kernel, syms = build_kernel(cfg, L, defs, os.path.join(projconfig.BUILD, "kernel"))
    if syms.get("boot_selector") != L.boot_selector["address"]:
        raise SystemExit("boot_selector linked at 0x%X, layout.json says 0x%X"
                         % (syms.get("boot_selector", 0), L.boot_selector["address"]))
    kr = L.region_at(L.new_code_base)
    if L.new_code_base + len(kernel) > kr["end"]:
        raise SystemExit("kernel (%d bytes) overflows its region" % len(kernel))

    img = bytearray(bytes([L.fill]) * L.image_size)
    img[L.offset(fus["base"]):L.offset(fus["base"]) + len(fusion)] = fusion
    img[L.offset(ari["base"]):L.offset(ari["base"]) + len(rel)] = rel
    img[L.offset(L.new_code_base):L.offset(L.new_code_base) + len(kernel)] = kernel

    # Header: Fusion's, with the entry word redirected to the selector.
    img[0:4] = arm_b(L.image_base, L.boot_selector["address"]).to_bytes(4, "little")
    img[0xBD] = header_complement(img)
    if img[0x04:0xA0] != aria[0x04:0xA0]:  # both carry the same Nintendo logo; a mismatch means a bad header
        raise SystemExit("header logo check failed")
    if img[0xB2] != 0x96 or header_complement(img) != img[0xBD]:
        raise SystemExit("header fixed byte or complement check failed")

    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "wb") as f:
        f.write(img)
    info = {"out": os.path.relpath(a.out, projconfig.ROOT), "size": len(img),
            "fusion_entry": "0x%08X" % fusion_entry, "aria_entry": "0x%08X" % aria_entry,
            "boot_selector": "0x%08X" % syms["boot_selector"], "kernel_bytes": len(kernel),
            "boot_key_for_aria": key, "title": img[0xA0:0xAC].rstrip(b"\0").decode("ascii"),
            "game_code": img[0xAC:0xB0].decode("ascii"), "complement": "0x%02X" % img[0xBD],
            "limitations": LIMITATIONS}
    with open(os.path.splitext(a.out)[0] + ".json", "w") as f:
        json.dump(info, f, indent=1)
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
