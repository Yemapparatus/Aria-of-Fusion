#!/usr/bin/env python3
"""Apply a BPS patch (standard library only).

    python3 tools/bps.py info PATCH
    python3 tools/bps.py apply PATCH SOURCE OUT      (OUT must be inside build/)

BPS is the patch format MARS ships its Fusion base patch in (m4rs.bps). The format, from byuu's specification:

    "BPS1"  varint source_size  varint target_size  varint metadata_size  metadata
    actions ...                                     (until 12 bytes before the end)
    u32 source_crc32  u32 target_crc32  u32 patch_crc32      (little-endian; the last covers all bytes before it)

Each action starts with a varint `d`: command = d & 3, length = (d >> 2) + 1.
    0 SourceRead   copy `length` bytes from the source at the current output offset
    1 TargetRead   copy `length` bytes that follow in the patch
    2 SourceCopy   a signed varint moves a source cursor; copy `length` bytes from there
    3 TargetCopy   a signed varint moves a target cursor; copy `length` bytes from the output already written
                   (byte by byte: the ranges may overlap, which is how runs are encoded)

apply() checks all three CRC32s and both sizes, and raises BpsError on any mismatch, so a wrong ROM or a damaged
patch never produces an output. No game bytes are stored in this file or printed by it.
"""
import os
import struct
import sys
import zlib

MAGIC = b"BPS1"


class BpsError(Exception):
    pass


class _Reader:
    def __init__(self, data, end):
        self.d, self.p, self.end = data, 0, end

    def byte(self):
        if self.p >= self.end:
            raise BpsError("patch is truncated")
        b = self.d[self.p]
        self.p += 1
        return b

    def varint(self):
        value, shift = 0, 1
        while True:
            x = self.byte()
            value += (x & 0x7F) * shift
            if x & 0x80:
                return value
            shift <<= 7
            value += shift
            if shift > 1 << 63:
                raise BpsError("patch holds an oversized number")

    def signed(self):
        v = self.varint()
        return -(v >> 1) if v & 1 else (v >> 1)


def header(patch):
    """Return the patch's header and footer fields. Raises BpsError if it is not a well-formed BPS patch."""
    if len(patch) < len(MAGIC) + 3 + 12 or patch[:4] != MAGIC:
        raise BpsError("not a BPS patch")
    src_crc, dst_crc, patch_crc = struct.unpack_from("<III", patch, len(patch) - 12)
    if zlib.crc32(patch[:-4]) & 0xFFFFFFFF != patch_crc:
        raise BpsError("the patch file is damaged (its own CRC32 does not match)")
    r = _Reader(patch, len(patch) - 12)
    r.p = 4
    src_size, dst_size, meta_size = r.varint(), r.varint(), r.varint()
    if r.p + meta_size > r.end:
        raise BpsError("patch is truncated")
    return {"source_size": src_size, "target_size": dst_size, "metadata_size": meta_size,
            "actions_at": r.p + meta_size, "source_crc32": src_crc, "target_crc32": dst_crc,
            "patch_crc32": patch_crc}


def apply(patch, source):
    """Return the patched bytes. Raises BpsError if the source or the result is not what the patch expects."""
    h = header(patch)
    if len(source) != h["source_size"]:
        raise BpsError("source is %d bytes, the patch expects %d" % (len(source), h["source_size"]))
    if zlib.crc32(source) & 0xFFFFFFFF != h["source_crc32"]:
        raise BpsError("source CRC32 is %08X, the patch expects %08X: not the ROM this patch was made for"
                       % (zlib.crc32(source) & 0xFFFFFFFF, h["source_crc32"]))
    r = _Reader(patch, len(patch) - 12)
    r.p = h["actions_at"]
    size = h["target_size"]
    out = bytearray(size)
    o = src_rel = dst_rel = 0
    while r.p < r.end:
        d = r.varint()
        cmd, n = d & 3, (d >> 2) + 1
        if o + n > size:
            raise BpsError("patch writes past the end of its target")
        if cmd == 0:
            if o + n > len(source):
                raise BpsError("patch reads past the end of the source")
            out[o:o + n] = source[o:o + n]
        elif cmd == 1:
            if r.p + n > r.end:
                raise BpsError("patch is truncated")
            out[o:o + n] = patch[r.p:r.p + n]
            r.p += n
        elif cmd == 2:
            src_rel += r.signed()
            if src_rel < 0 or src_rel + n > len(source):
                raise BpsError("patch copies from outside the source")
            out[o:o + n] = source[src_rel:src_rel + n]
            src_rel += n
        else:
            dst_rel += r.signed()
            if dst_rel < 0 or dst_rel >= o:
                raise BpsError("patch copies from target bytes not written yet")
            for i in range(n):          # may overlap the bytes being written: byte by byte, as the format requires
                out[o + i] = out[dst_rel + i]
            dst_rel += n
        o += n
    if o != size:
        raise BpsError("patch produced %d bytes, its header says %d" % (o, size))
    if zlib.crc32(out) & 0xFFFFFFFF != h["target_crc32"]:
        raise BpsError("result CRC32 does not match the patch's target CRC32")
    return bytes(out)


def main(argv):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import projconfig
    if len(argv) == 2 and argv[0] == "info":
        with open(argv[1], "rb") as f:
            h = header(f.read())
        for k in ("source_size", "target_size", "metadata_size"):
            print("%-14s %d" % (k, h[k]))
        for k in ("source_crc32", "target_crc32", "patch_crc32"):
            print("%-14s %08X" % (k, h[k]))
        return 0
    if len(argv) == 4 and argv[0] == "apply":
        if not projconfig.under_build(argv[3]):
            raise SystemExit("refusing to write outside build/: %s" % argv[3])
        with open(argv[1], "rb") as f:
            patch = f.read()
        with open(argv[2], "rb") as f:
            source = f.read()
        try:
            out = apply(patch, source)
        except BpsError as e:
            raise SystemExit("cannot apply %s: %s" % (os.path.basename(argv[1]), e))
        os.makedirs(os.path.dirname(os.path.abspath(argv[3])), exist_ok=True)
        with open(argv[3], "wb") as f:
            f.write(out)
        print("wrote %d bytes, CRC32 %08X" % (len(out), zlib.crc32(out) & 0xFFFFFFFF))
        return 0
    raise SystemExit(__doc__.split("\n\n")[1])


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except BpsError as e:
        raise SystemExit("error: %s" % e)
