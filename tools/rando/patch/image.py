"""The image put together from its parts, in pure Python (round R2, lane P; docs/design/m14-patcher.md 3).

tools/build_combined.py compiles the units and the patches' bytes, then calls place() with them; the one code bundle
(bundle.py) is those same parts saved once per release, and the patcher calls place() with the bundle and the
player's ROMs. One function for both, so the command line's image and the build's are the same bytes for the same
inputs.

parts:
    units     [{"name", "base", "data"}]           each unit's linked binary at its address
    art       {"base", "data"} or None              the title art (front-end images)
    patches   [{"name", "engine", "at", "image_at", "guard": {"len", "sha1"}, "data"}]
              each guarded patch's bytes: "at" the vanilla address of "engine" whose bytes the guard covers (Fusion:
              the base the image is built on), "image_at" where they go
    entry     the address the cartridge's entry word branches to (kernel_boot)
    title, game_code   optional: the GBA header's 12-character title and 4-character code (the randomizer's
              "AOF RANDO" / "AOFE"); without them the header keeps Fusion's
fusion: the Fusion base ROM (8 MiB), aria_relocated: Aria moved by ARIA_DELTA, aria: vanilla Aria (its guards).
Every guard is checked against those bytes before anything is written: a player's ROM that is not the expected one
stops here, with the patch's name, and no byte of either game is in the parts.
"""
import hashlib

from . import PatchError


def _int(v):
    return int(v, 0) if isinstance(v, str) else int(v)


def arm_b(src, dst):
    """ARM `b dst` placed at src (always-condition). Reach is +-32 MiB."""
    off = dst - (src + 8)
    if off & 3 or not (-(1 << 25) <= off < (1 << 25)):
        raise PatchError("ARM branch out of range: 0x%08X -> 0x%08X" % (src, dst))
    return 0xEA000000 | ((off >> 2) & 0xFFFFFF)


def header_complement(hdr):
    """GBA header checksum byte 0xBD: -(sum of 0xA0..0xBC) - 0x19, mod 256. The BIOS refuses a wrong value."""
    return (-(sum(hdr[0xA0:0xBD]) + 0x19)) & 0xFF


def check_guard(p, rom, vanilla_base):
    g = p["guard"]
    off = _int(p["at"]) - vanilla_base
    n = _int(g["len"])
    if n <= 0 or off < 0 or off + n > len(rom):
        raise PatchError("patch %s: its guard 0x%08X+%d is outside the %s ROM" % (p["name"], _int(p["at"]), n,
                                                                                  p["engine"]))
    if hashlib.sha1(rom[off:off + n]).hexdigest() != g["sha1"]:
        raise PatchError("patch %s: guard mismatch at %s 0x%08X: the ROM's bytes are not the expected ones"
                         % (p["name"], p["engine"], _int(p["at"])))
    if not p["data"] or len(p["data"]) > n:
        raise PatchError("patch %s: %d bytes, but its guard covers %d" % (p["name"], len(p["data"]), n))


def write_aria(img, writes, layout, patches=()):
    """A seed's writes into Aria's data (compose.castle_writes: the castle pickups' room entities), each at its
    vanilla Aria address moved by ARIA_DELTA; none may touch a guarded patch's bytes or leave Aria's region."""
    base = _int(layout["image"]["base"])
    g = layout["games"]["aria"]
    lo, hi = _int(g["base"]), _int(g["base"]) + _int(g["size"])
    delta = _int(g["base"]) - _int(g["vanilla_base"])
    sites = [(_int(p["image_at"]), _int(p["image_at"]) + len(p["data"]), p["name"]) for p in patches]
    for at, data in writes:
        a = _int(at) + delta
        if not (lo <= a and a + len(data) <= hi):
            raise PatchError("a write at Aria 0x%08X lies outside Aria" % _int(at))
        for s0, s1, name in sites:
            if a < s1 and s0 < a + len(data):
                raise PatchError("a write at Aria 0x%08X touches patch %s" % (_int(at), name))
        img[a - base:a - base + len(data)] = data


def place(parts, fusion, aria_relocated, aria, layout):
    """The assembled image (bytearray), before the seed tables are written."""
    base, size, fill = (_int(layout["image"][k]) for k in ("base", "size", "fill"))
    games = layout["games"]
    fb, ab = _int(games["fusion"]["base"]), _int(games["aria"]["base"])
    fv, av = _int(games["fusion"]["vanilla_base"]), _int(games["aria"]["vanilla_base"])
    for what, rom, n in (("Fusion", fusion, games["fusion"]["size"]), ("relocated Aria", aria_relocated,
                                                                       games["aria"]["size"]), ("Aria", aria,
                                                                                                games["aria"]["size"])):
        if len(rom) != _int(n):
            raise PatchError("the %s ROM is %d bytes, not %d" % (what, len(rom), _int(n)))
    img = bytearray(bytes([fill]) * size)
    img[fb - base:fb - base + len(fusion)] = fusion
    img[ab - base:ab - base + len(aria_relocated)] = aria_relocated
    for u in parts["units"]:
        o = _int(u["base"]) - base
        if o < 0 or o + len(u["data"]) > size:
            raise PatchError("unit %s lies outside the image" % u["name"])
        img[o:o + len(u["data"])] = u["data"]
    art = parts.get("art")
    if art:
        o = _int(art["base"]) - base
        img[o:o + len(art["data"])] = art["data"]
    taken = []
    for p in parts["patches"]:
        check_guard(p, fusion if p["engine"] == "fusion" else aria, fv if p["engine"] == "fusion" else av)
        lo = _int(p["image_at"])
        hi = lo + len(p["data"])
        for a, b, other in taken:
            if lo < b and a < hi:
                raise PatchError("patch %s overlaps %s" % (p["name"], other))
        taken.append((lo, hi, p["name"]))
        img[lo - base:hi - base] = p["data"]
    # Header: Fusion's, with the entry word redirected to the kernel (and the randomizer's title and code).
    img[0:4] = arm_b(base, _int(parts["entry"])).to_bytes(4, "little")
    if parts.get("title") is not None:
        t = parts["title"].encode("ascii")
        if len(t) > 12 or not all(0x20 <= c < 0x7F for c in t):
            raise PatchError("the header's title %r is not up to 12 printable ASCII characters" % parts["title"])
        img[0xA0:0xAC] = t + bytes(12 - len(t))
    if parts.get("game_code") is not None:
        c = parts["game_code"].encode("ascii")
        if len(c) != 4 or not all(0x30 <= x <= 0x5A for x in c):
            raise PatchError("the header's game code %r is not 4 upper-case letters or digits" % parts["game_code"])
        img[0xAC:0xB0] = c
    img[0xBD] = header_complement(img)
    if img[0x04:0xA0] != aria[0x04:0xA0]:   # both carry the same Nintendo logo; a mismatch means a bad header
        raise PatchError("header logo check failed")
    if img[0xB2] != 0x96 or header_complement(img) != img[0xBD]:
        raise PatchError("header fixed byte or complement check failed")
    return img
