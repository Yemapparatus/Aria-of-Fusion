"""The seed region's header (lane P; docs/design/m14-patcher.md): what the image was made from, and the settings
bytes the code reads. Written into every image, seed or not.

  +0x00  u8      version (1)
  +0x01  7 B     magic "AOFSEED"
  +0x08  u8      SeedSpec version the image was made from (0: built without a seed)
  +0x09  u8      the swap rule (SeedSpec swap_rule: 0 never, 1 save rooms, 2 anywhere; kernel.h KERNEL_SWAP_*)
  +0x0A  u8      the pickup tables in the image: bit 0 the castle's (Samus's, AOF_SEED_PICKUPS_SAMUS), bit 1 the
                 station's (Soma's, AOF_SEED_PICKUPS_SOMA)
  +0x0B  u8      the one item pool (1: a pickup goes to its owner; m14-foreign-items.md)
  +0x0C  4 B     spare settings bytes (0)
  +0x10  16 B    the generator's data version (ASCII hex; zeros without a seed)
  +0x20  u64     the seed (little-endian; 0 without a seed)
  +0x28  u16     the seed code's length in bytes (0: none; 0xFFFF: longer than the field, see the spoiler)
  +0x2A  6 B     spare (0)
  +0x30  208 B   the seed code (ASCII, zero-padded)
"""
import struct

from . import PatchError, put, table

OWNS = ("header",)
VERSION = 1
MAGIC = b"AOFSEED"
CODE_AT, CODE_MAX = 0x30, 0xD0
FIELDS = {"header": {"version": 0x00, "magic": 0x01, "spec_version": 0x08, "swap_rule": 0x09, "pickups": 0x0A,
                     "one_pool": 0x0B, "data_version": 0x10, "seed": 0x20, "code_len": 0x28, "code": CODE_AT}}
DEFINES = {"AOF_SEED_PICKUPS_SAMUS": 1, "AOF_SEED_PICKUPS_SOMA": 2}


def encode(spec, size):
    im = spec["image"]
    rule = int(im["swap_rule"])
    if not 0 <= rule <= 0xFF:
        raise PatchError("header: swap rule %r is not a byte" % rule)
    b = bytearray(size)
    b[0] = VERSION
    b[1:8] = MAGIC
    if spec.get("format") == "aof-seedspec":
        b[8] = int(spec["version"])
        dv = str(spec.get("data_version", "")).encode("ascii")[:16]
        b[0x10:0x10 + len(dv)] = dv
        struct.pack_into("<Q", b, 0x20, int(spec.get("seed") or 0))
        code = str(spec.get("seed_code") or "").encode("ascii")
        if len(code) <= CODE_MAX:
            struct.pack_into("<H", b, 0x28, len(code))
            b[CODE_AT:CODE_AT + len(code)] = code
        else:
            struct.pack_into("<H", b, 0x28, 0xFFFF)
    b[9] = rule
    b[0x0A] = (DEFINES["AOF_SEED_PICKUPS_SAMUS"] if im["samus_pickups"] else 0) | \
        (DEFINES["AOF_SEED_PICKUPS_SOMA"] if im["soma_pickups"] else 0)
    b[0x0B] = 1 if im["one_pool"] else 0
    return bytes(b)


def write(image, spec, layout):
    start, end = table(layout, "header")
    put(image, layout, "header", encode(spec, end - start))


def decode(data):
    """The header's facts from its bytes (for tools and tests)."""
    if data[0] != VERSION or bytes(data[1:8]) != MAGIC:
        raise PatchError("no seed header (version %d, magic %r)" % (data[0], bytes(data[1:8])))
    n = struct.unpack_from("<H", data, 0x28)[0]
    return {"version": data[0], "spec_version": data[8], "swap_rule": data[9],
            "samus_pickups": bool(data[0x0A] & 1), "soma_pickups": bool(data[0x0A] & 2), "one_pool": bool(data[0x0B]),
            "data_version": bytes(data[0x10:0x20]).rstrip(b"\0").decode("ascii"),
            "seed": struct.unpack_from("<Q", data, 0x20)[0],
            "seed_code": None if n == 0xFFFF else bytes(data[CODE_AT:CODE_AT + n]).decode("ascii")}
