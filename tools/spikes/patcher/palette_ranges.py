#!/usr/bin/env python3
"""Lane P evidence for the castle palette option (batch 8; docs/design/m14-patcher.md 13): what JonataGuitar's
"Symphony of the Colors" v1.0 changes in the clean Aria, and whether anything of ours lies in it.

    DIAMONDSOUL_DIR=<diamondsoul> python3 tools/spikes/patcher/palette_ranges.py [BPS]

1. The BPS applied to the verified Aria ROM (tools/bps.py): the changed ranges (bytes, aligned colours), first and last.
2. Each range against: every guarded patch site on Aria (each unit's patches.json, its guard's length), every Aria ROM
   address a unit names in symbols.txt (a data or code symbol), the castle room pickups' entity records (Samus's table
   and our entity writes; tools/samus_pickups.py rom_pickups), and the Aria ROM tables the patch path reads
   (tools/soma_pickups.py ICON_TABLES, ARIA_OBJ_ROWS, COMMON_SHEET, SOUL_ROWS). Prints each overlap by name.
3. The patch file's literal bytes (its TargetRead runs) scanned against both ROMs in 32-byte windows at a 32-byte
   step (tools/rando/patch/romscan.py's rule), as MARS's base patch was (m14-web.md 6).
Prints counts and addresses only, never ROM bytes.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import aria_doors  # noqa: E402
import bps  # noqa: E402
import layout  # noqa: E402
import patchspec  # noqa: E402
import projconfig  # noqa: E402
import samus_pickups  # noqa: E402
import soma_pickups  # noqa: E402
import units  # noqa: E402
import verify_roms  # noqa: E402
from rando.patch import romscan  # noqa: E402

# The lead's diamondsoul workspace (read only), found through DIAMONDSOUL_DIR as every spike finds it, or argv[1]
BPS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ.get("DIAMONDSOUL_DIR", ""), "vendor", "palettes",
                                                         "symphony-of-the-colors-v1.0.bps")
BASE = 0x08000000


def ranges_of(a, b):
    out, i, n = [], 0, len(a)
    while i < n:
        if a[i] != b[i]:
            j = i
            while j < n and a[j] != b[j]:
                j += 1
            out.append((i, j))
            i = j
        else:
            i += 1
    return out


def literals(patch):
    """The TargetRead runs of a BPS (its own new bytes)."""
    r = bps._Reader(patch, len(patch) - 12)
    if bytes(patch[:4]) != b"BPS1":
        raise SystemExit("not BPS1")
    r.p = 4
    src, dst, meta = r.varint(), r.varint(), r.varint()
    r.p += meta
    out, written = [], 0
    while r.p < len(patch) - 12:
        d = r.varint()
        cmd, length = d & 3, (d >> 2) + 1
        if cmd == 1:
            out.append(bytes(patch[r.p:r.p + length]))
            r.p += length
        elif cmd in (2, 3):
            r.signed()
        written += length
    return out


def main():
    cfg, L = projconfig.load(), layout.load()
    aria = verify_roms.verified_rom("aria", cfg, L)
    fusion = verify_roms.verified_rom("fusion", cfg, L)
    with open(BPS, "rb") as f:
        patch = f.read()
    out = bytes(bps.apply(patch, aria))
    rs = ranges_of(aria, out)
    words = sum(1 for o in range(0, len(aria) - 1, 2) if aria[o:o + 2] != out[o:o + 2])
    print("1. %d ranges, %d bytes changed, %d aligned 16-bit words, 0x%08X-0x%08X"
          % (len(rs), sum(b - a for a, b in rs), words, BASE + rs[0][0], BASE + rs[-1][1]))

    def hit(lo, hi):
        return [(BASE + a, BASE + b) for a, b in rs if a < hi - BASE and lo - BASE < b]
    found = []
    for u in units.discover(L).values():
        for p in patchspec.load(u.file("patches.json"), u):
            if p["engine"] != "aria":
                continue
            n = (p.get("guard") or next(iter(p["guards"].values())))["len"]
            if hit(p["at"], p["at"] + n):
                found.append("patch site %s (%s 0x%08X+%d)" % (p.get("name"), u.name, p["at"], n))
        for name, s in units.parse_symbols(u.file("symbols.txt"), u.engine, L, "mars").items():
            if s["engine"] == "aria" and BASE <= s["vanilla"] < 0x08800000 and hit(s["vanilla"], s["vanilla"] + 4):
                found.append("symbol %s of unit %s (0x%08X, %s)" % (name, u.name, s["vanilla"], s["kind"]))
    A = aria_doors.Aria.__new__(aria_doors.Aria)
    A.b = aria
    for (sec, rm), hdr in sorted(A.rooms().items()):
        p = A.w(hdr + 0x14)
        k = 0
        while p and int.from_bytes(aria[p - BASE:p - BASE + 2], "little") != 0x7FFF and k < 300:
            if hit(p, p + 12):
                found.append("room %02d-%02d entity record 0x%08X" % (sec, rm, p))
            p += 12
            k += 1
    reads = {"ICON_TABLES %s" % k: (a, a + 16 * 200) for k, (a, _) in soma_pickups.ICON_TABLES.items()}
    reads.update({"ARIA_OBJ_ROWS %d" % k: (a, a + 32) for k, a in soma_pickups.ARIA_OBJ_ROWS.items()})
    reads["COMMON_SHEET (first 0x2000)"] = (soma_pickups.COMMON_SHEET, soma_pickups.COMMON_SHEET + 0x2000)
    reads["SOUL_ROWS"] = (soma_pickups.SOUL_ROWS, soma_pickups.SOUL_ROWS + 16)
    for name, (lo, hi) in reads.items():
        h = hit(lo, hi)
        if h:
            found.append("patch-time read %s 0x%08X-0x%08X: in %s" % (name, lo, hi, ", ".join("0x%08X-0x%08X" % x
                                                                                            for x in h[:3])))
    print("2. %d overlaps%s" % (len(found), "".join("\n   " + f for f in found)))
    lit = literals(patch)
    blob = b"".join(lit)
    hits = romscan.scan({"literals": blob}, {"aria": aria, "fusion": fusion})
    whole = romscan.scan({"file": patch}, {"aria": aria, "fusion": fusion})
    print("3. %d literal runs, %d bytes; ROM windows found: literals %s, the whole file %s"
          % (len(lit), len(blob), hits or "none", whole or "none"))


if __name__ == "__main__":
    main()
