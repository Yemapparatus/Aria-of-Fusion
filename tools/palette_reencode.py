#!/usr/bin/env python3
"""JonataGuitar's "Symphony of the Colors" v1.0, re-encoded for this project (batch 8, lane P; the lead, 2026-11-23:
"Yes, re-encode it"; docs/design/m14-patcher.md 13).

    python3 tools/palette_reencode.py [--original FILE]

Reads JonataGuitar's original BPS (default: <diamondsoul>/vendor/palettes/symphony-of-the-colors-v1.0.bps, found
through DIAMONDSOUL_DIR in the environment or config.local.env; diamondsoul is only read), applies it to the verified
clean Aria (tools/bps.py) and writes our own BPS from the clean Aria to the same target into
third_party/symphony-of-the-colors/symphony-of-the-colors-v1.0-aof.bps. In it every run of the target that equals
the source ROM at the same place is a SourceRead, and every changed run of at least MIN_COPY bytes that the source
holds elsewhere is a SourceCopy from the player's own ROM; only the rest is literal (the colours JonataGuitar chose).
Checks, each stopping the tool before anything is written:
  1. the original's target CRC32 and size are what diamondsoul's docs record (00d0fddf, 8 MiB), and the file's SHA-256;
  2. the new patch applied to the clean Aria gives exactly the original's target (bps.apply checks its CRC32s too);
  3. no 32-byte window of either ROM in the new file (tools/rando/patch/romscan.py's rule).
The original is never written into the repository. Prints sizes and counts only.
"""
import argparse
import hashlib
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bps  # noqa: E402
import layout  # noqa: E402
import projconfig  # noqa: E402
import verify_roms  # noqa: E402
from rando.patch import romscan  # noqa: E402

ORIGINAL_SHA256 = "03de3b167f9b79a6688d6e5aca1f8562080e191a6a35bab24108c1238df59a2c"
ORIGINAL_SIZE = 141702
TARGET_CRC32 = 0x00D0FDDF
OUT = os.path.join(projconfig.ROOT, "third_party", "symphony-of-the-colors", "symphony-of-the-colors-v1.0-aof.bps")
MIN_COPY = 8          # a changed run the source holds elsewhere becomes a SourceCopy from this length on


def varint(n):
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1


def command(action, length):
    return varint(((length - 1) << 2) | action)


def signed(n):
    return varint((abs(n) << 1) | (1 if n < 0 else 0))


def encode(source, target, min_copy=MIN_COPY):
    """A BPS from source to target (equal sizes): SourceRead where the bytes are the source's at the same place,
    SourceCopy for a changed run the source holds elsewhere (whole, or in pieces of min_copy bytes or more), TargetRead
    for the rest. Returns the patch's bytes."""
    if len(source) != len(target):
        raise ValueError("source and target differ in size")
    src, tgt, n = bytes(source), bytes(target), len(target)
    out = bytearray(b"BPS1") + varint(len(src)) + varint(len(tgt)) + varint(0)
    i, rel = 0, 0                          # rel: SourceCopy's running source offset
    lit = bytearray()

    def flush():
        if lit:
            out.extend(command(1, len(lit)) + lit)
            lit.clear()
    while i < n:
        if tgt[i] == src[i]:
            j = i
            while j < n and tgt[j] == src[j]:
                j += 1
            flush()
            out.extend(command(0, j - i))
            i = j
            continue
        j = i
        while j < n and tgt[j] != src[j]:
            j += 1
        k = i                              # the changed run [i, j): copy what the source holds, the rest literal
        while k < j:
            best = (0, 0)
            if j - k >= min_copy:
                lo, hi = min_copy, j - k
                at = src.find(tgt[k:k + lo])
                if at >= 0:
                    best = (lo, at)
                    while lo < hi:         # the longest piece from k the source holds (binary search on length)
                        mid = (lo + hi + 1) // 2
                        a2 = src.find(tgt[k:k + mid])
                        if a2 >= 0:
                            lo, best = mid, (mid, a2)
                        else:
                            hi = mid - 1
            if best[0]:
                flush()
                length, at = best
                out.extend(command(2, length) + signed(at - rel))
                rel = at + length
                k += length
            else:
                lit.append(tgt[k])
                k += 1
        i = j
    flush()
    out += struct.pack("<II", zlib.crc32(src) & 0xFFFFFFFF, zlib.crc32(tgt) & 0xFFFFFFFF)
    out += struct.pack("<I", zlib.crc32(bytes(out)) & 0xFFFFFFFF)
    return bytes(out)


def original_path(given=None):
    if given:
        return given
    cfg = projconfig.load()
    d = os.environ.get("DIAMONDSOUL_DIR") or cfg.get("DIAMONDSOUL_DIR")
    if not d:
        raise SystemExit("set DIAMONDSOUL_DIR (the lead's diamondsoul workspace) or give --original")
    return os.path.join(d, "vendor", "palettes", "symphony-of-the-colors-v1.0.bps")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--original", default=None)
    a = ap.parse_args(argv)
    with open(original_path(a.original), "rb") as f:
        orig = f.read()
    if len(orig) != ORIGINAL_SIZE or hashlib.sha256(orig).hexdigest() != ORIGINAL_SHA256:
        raise SystemExit("not JonataGuitar's Symphony of the Colors v1.0 (size or SHA-256 differs)")
    cfg, L = projconfig.load(), layout.load()
    aria = verify_roms.verified_rom("aria", cfg, L)
    fusion = verify_roms.verified_rom("fusion", cfg, L)
    target = bytes(bps.apply(orig, aria))
    if zlib.crc32(target) & 0xFFFFFFFF != TARGET_CRC32 or len(target) != len(aria):
        raise SystemExit("the original's target is not the one diamondsoul records (CRC32 %08X)" % TARGET_CRC32)
    new = encode(aria, target)
    if bytes(bps.apply(new, aria)) != target:
        raise SystemExit("the re-encoded patch does not give the original's target")
    hits = romscan.scan({"re-encoded": new}, {"aria": aria, "fusion": fusion})
    if hits:
        raise SystemExit("the re-encoded patch holds ROM windows: %r" % hits)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(new)
    print("wrote %s: %d bytes, SHA-256 %s; the original applied and this one give the same target (CRC32 %08X); no "
          "32-byte window of either ROM in it" % (os.path.relpath(OUT, projconfig.ROOT), len(new),
                                                   hashlib.sha256(new).hexdigest(), TARGET_CRC32))
    return 0


if __name__ == "__main__":
    sys.exit(main())
