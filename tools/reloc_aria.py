#!/usr/bin/env python3
"""Relocate Aria of Sorrow (USA) by ARIA_DELTA using fusecv's relink pointer list.

    python3 tools/reloc_aria.py [--out-dir build/aria]

Writes, under build/ only:
  aria-relocated.bin   8 MiB: vanilla Aria with every pointer site v rewritten to v + ARIA_DELTA. It is meant to be
                       placed at the Aria base of the combined image (tools/build_combined.py does that).
  aria-reloc-gate.gba  The relocation release gate (feasibility study E3, review M4): a standalone image with Aria's
                       header, an entry stub into Aria's crt0 at its new base, and *poison* everywhere in the old
                       window. Any pointer the list misses then crashes or shows up as poison in RAM, instead of
                       silently reading Fusion bytes as it would in the combined image. tools/test_emu.py drives it.

Why only pointer sites: the whole 8 MiB moves by one constant, so PC-relative code (Thumb BL, ARM B, the BL sites
in fusecv's list) needs no change. Only absolute 0x08xxxxxx words (literal pools, switch tables, data pointers,
some unaligned) must be fixed, and the list's `pointerSites` are exactly those (proven bit-identical, study E3).

Rules this tool enforces (the list is fusecv's work, included in third_party/fusecv-relink/ by permission):
  * the list is read from ARIA_RELINK_DATA (default: the included copy) and checked by SHA-256, count and block
    bounds against layout.json; any mismatch stops the build;
  * the ROM is checked by SHA-1 first;
  * every site must hold a value inside vanilla Aria's ROM window, or the build stops;
  * outputs go under build/ (refused elsewhere) and nothing printed names a site; only counts are reported.
"""
import argparse
import hashlib
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout  # noqa: E402
import projconfig  # noqa: E402
import verify_roms  # noqa: E402

ROM_BASE = 0x08000000
ARIA_SIZE = 0x800000


class RelinkError(Exception):
    pass


def read_relink(path, expect):
    """Parse relink-data.json and return the pointer sites as sorted ROM offsets. Raises RelinkError."""
    with open(path, "rb") as f:
        raw = f.read()
    return parse_relink(raw, expect, path)


def parse_relink(raw, expect, what="the relink list"):
    """read_relink() on the file's bytes (no file read: the patcher's pure path, R2 lane P)."""
    sha = hashlib.sha256(raw).hexdigest()
    if sha != expect["file_sha256"]:
        raise RelinkError("relink list SHA-256 is %s, expected %s: not the list this project was validated "
                          "against (%s)" % (sha, expect["file_sha256"], what))
    try:
        d = json.loads(raw)
        gc = d["gameConfig"]
        text = d["pointerSites"]
    except (ValueError, KeyError) as e:
        raise RelinkError("relink list has an unexpected format: %s" % e)
    for k_json, k_exp in (("codeStart", "code_start"), ("codeEnd", "code_end"), ("dataEnd", "data_end")):
        if int(gc[k_json], 16) != int(expect[k_exp], 16):
            raise RelinkError("relink list %s differs from layout.json" % k_json)
    sites = [int(s, 16) - ROM_BASE for s in text.split()]
    if len(sites) != expect["pointer_sites"] or len(set(sites)) != len(sites):
        raise RelinkError("relink list holds %d sites (%d distinct), expected %d"
                          % (len(sites), len(set(sites)), expect["pointer_sites"]))
    return check_sites(sorted(sites))


def check_sites(sites, rom_size=ARIA_SIZE):
    """Sites must be in the ROM and must not overlap (each is a 4-byte word at any alignment)."""
    prev = -4
    for o in sites:
        if not (0 <= o <= rom_size - 4):
            raise RelinkError("a site lies outside the ROM")
        if o - prev < 4:
            raise RelinkError("two sites overlap")
        prev = o
    return sites


def relocate(rom, sites, delta):
    """Return a copy of rom with each site's word v (in vanilla's ROM window) replaced by v + delta."""
    out = bytearray(rom)
    for o in sites:
        v = struct.unpack_from("<I", out, o)[0]
        if not (ROM_BASE <= v < ROM_BASE + len(rom)):
            raise RelinkError("a site does not hold a ROM pointer: wrong ROM or wrong list")
        struct.pack_into("<I", out, o, v + delta)
    return out


def poison_word(off):
    """Undefined in Thumb (0xDExx) and in ARM (CDP); encodes off >> 7, so poison in RAM tells where it came from."""
    k = (off >> 7) & 0xFFFF
    return 0xDE00DE00 | ((k >> 8) << 16) | (k & 0xFF)


def gate_image(vanilla, relocated, delta):
    """Standalone test image: poisoned old window + relocated Aria at delta (see module doc)."""
    img = bytearray(struct.pack("<%dI" % (delta // 4), *(poison_word(o) for o in range(0, delta, 4))))
    img += relocated
    img[0:0xC0] = vanilla[0:0xC0]  # Aria's header; its word 0 is `b 0x080000C0`
    # 0x080000C0: ARM `ldr pc, [pc, #-4]` followed by the target word: jump into Aria's own crt0 at the new base.
    struct.pack_into("<II", img, 0xC0, 0xE51FF004, ROM_BASE + delta + 0xC0)
    return img


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out-dir", default=os.path.join(projconfig.BUILD, "aria"))
    a = ap.parse_args()
    if not projconfig.under_build(a.out_dir):
        raise SystemExit("refusing to write outside build/: %s" % a.out_dir)
    cfg, L = projconfig.load(), layout.load()
    rom = verify_roms.verified_rom("aria", cfg, L)
    try:
        sites = read_relink(projconfig.require(cfg, "ARIA_RELINK_DATA"), L.relink)
        rel = relocate(rom, sites, L.aria_delta)
    except RelinkError as e:
        raise SystemExit("relocation failed: %s" % e)
    os.makedirs(a.out_dir, exist_ok=True)
    # Written to a scratch name and renamed, so a build reading these files while another process rewrites them
    # (several builds at once) always sees a complete file.
    for name, data in (("aria-relocated.bin", rel), ("aria-reloc-gate.gba", gate_image(rom, rel, L.aria_delta))):
        tmp = os.path.join(a.out_dir, ".%s.%d" % (name, os.getpid()))
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, os.path.join(a.out_dir, name))
    print(json.dumps({"delta": "0x%X" % L.aria_delta, "sites_rewritten": len(sites),
                      "unaligned": sum(1 for o in sites if o & 3),
                      "out": os.path.relpath(a.out_dir, projconfig.ROOT)}))


if __name__ == "__main__":
    main()
