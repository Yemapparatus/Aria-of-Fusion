#!/usr/bin/env python3
"""soma-souls spike (research only, round 4): which of Aria's red souls test the room's walls. For each red soul's
routine (its record's +0), the functions it can reach in ref/cvaos's assembly (its `bl` calls and the function
pointers in its literal pool, which is how a soul makes its child entities), to a depth; a soul "tests walls" when one
of them is a clipdata reader of cvaos's code_08001194 (0x08001994-0x08002170: sub_08001A00 and the others that read
BG1's collision map, read). Shared routines (the thrower, Arachne's) test walls only for some variants: their flags
decide, so they are printed as found and read further by hand. Prints a table; nothing of the ROM is written.
docs/design/m8-soma-souls.md 7.4 (the lead's logical Wave Beam: the red souls that pass through walls).

    python3 tools/spikes/soma-souls/walls.py [--depth 4]
"""
import argparse
import glob
import os
import re
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import soma_pickups as SP  # noqa: E402

RED = 0x080E1598
CLIP_LO, CLIP_HI = 0x08001994, 0x08002170


def load_asm():
    funcs, order = {}, []
    for f in sorted(glob.glob(os.path.join(ROOT, "ref", "cvaos", "asm", "**", "*.s"), recursive=True)):
        cur = None
        for line in open(f, errors="replace"):
            m = re.match(r"^(\w+): @ 0x([0-9A-Fa-f]{8})", line)
            if m:
                cur = int(m.group(2), 16)
                funcs[cur] = {"name": m.group(1), "lines": []}
                order.append(cur)
                continue
            if cur is not None:
                funcs[cur]["lines"].append(line)
    names = {v["name"]: k for k, v in funcs.items()}
    return funcs, names


def addr_of(tok, names):
    """A callee's address: a label of the assembly, or a sub_XXXXXXXX name (functions cvaos has moved to C keep no
    label in the assembly)."""
    if tok in names:
        return names[tok]
    m = re.match(r"sub_([0-9A-Fa-f]{8})$", tok)
    return int(m.group(1), 16) if m else None


def callees(fn, funcs, names):
    out = set()
    for line in funcs[fn]["lines"]:
        m = re.search(r"\bbl (\w+)", line)
        if m and addr_of(m.group(1), names) is not None:
            out.add(addr_of(m.group(1), names))
        m = re.search(r"\.4byte (\w+)", line)
        if m:
            tok = m.group(1)
            if addr_of(tok, names) is not None:
                out.add(addr_of(tok, names))
            elif tok.startswith("0x"):
                v = int(tok, 16) & ~1
                if v in funcs:
                    out.add(v)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--depth", type=int, default=4)
    ap.add_argument("--all", action="store_true", help="follow calls outside the souls' code too (0x08020000-)")
    a = ap.parse_args()
    funcs, names = load_asm()
    rom = SP.aria_rom()
    nm = SP.names(rom)
    for i in range(55):
        rec = rom[RED - 0x08000000 + 16 * (i + 1):][:16]
        fn = struct.unpack_from("<I", rec, 0)[0] & ~1
        seen, frontier, hit = {fn}, {fn}, []
        for _ in range(a.depth):
            nxt = set()
            for f in frontier:
                if f not in funcs:
                    continue
                for c in callees(f, funcs, names):
                    if CLIP_LO <= c < CLIP_HI:
                        hit.append((funcs[f]["name"], funcs.get(c, {"name": hex(c)})["name"]))
                    elif c not in seen and (a.all or 0x08020000 <= c < 0x08034000):   # the souls' code
                        seen.add(c)
                        nxt.add(c)
            frontier = nxt
        print("%2d %-16s %-60s %s" % (i + 1, nm["red soul"][i], funcs.get(fn, {"name": hex(fn)})["name"][:60],
                                      "WALLS " + ", ".join(sorted({h[1] for h in hit})) if hit else "passes"))


if __name__ == "__main__":
    main()
