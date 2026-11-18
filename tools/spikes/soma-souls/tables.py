#!/usr/bin/env python3
"""soma-souls spike (research only): Aria's three soul tables read from the user's ROM, each record's routine named
from ref/cvaos's labels, every soul's canister rank from seeds/soma-pickups.json. Prints a table; writes
build/soma-souls/tables.json (names, routine names, the records' small fields: no ROM bytes kept beyond what the
survey cites). docs/design/m8-soma-souls.md 2.

    python3 tools/spikes/soma-souls/tables.py [--raw]
"""
import glob
import json
import os
import re
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import soma_pickups as SP  # noqa: E402

RED, BLUE, YELLOW = 0x080E1598, 0x080E192C, 0x080E1B08


def labels():
    out = {}
    for f in glob.glob(os.path.join(ROOT, "ref", "cvaos", "asm", "code", "*.s")):
        for m in re.finditer(r"^(\w+): @ 0x([0-9A-Fa-f]{8})", open(f).read(), re.M):
            out[int(m.group(2), 16)] = m.group(1)
    return out


def ranks():
    seed = json.load(open(os.path.join(ROOT, "seeds", "soma-pickups.json")))
    out = {}
    for i, r in enumerate(seed["spots"]):
        for kind, name in r["gets"]:
            if "soul" in kind:
                out[(kind, name)] = (i, SP.where(r))
    return out


def main():
    rom = SP.aria_rom()
    nm = SP.names(rom)
    lab = labels()
    rk = ranks()
    u32 = lambda a: struct.unpack_from("<I", rom, a - 0x08000000)[0]  # noqa: E731
    rows = []
    for kind, base, size, n, first in (("red soul", RED, 16, 55, 0), ("blue soul", BLUE, 12, 25, 1),
                                       ("yellow soul", YELLOW, 12, 35, 0)):
        for i in range(first, n):
            a = base + size * (i if kind == "blue soul" else i + 1)   # red and yellow: soul n at n + 1; blue: at n
            rec = rom[a - 0x08000000:a - 0x08000000 + size]
            fn = struct.unpack_from("<I", rec, 0)[0]
            name = nm[kind][i]
            rows.append({"kind": kind, "index": i, "name": name, "routine": lab.get(fn & ~1, "0x%08X" % fn),
                         "fields": rec[4:].hex(), "rank": rk.get((kind, name), (None, "-"))[0],
                         "spot": rk.get((kind, name), (None, "-"))[1]})
    os.makedirs(os.path.join(ROOT, "build", "soma-souls"), exist_ok=True)
    json.dump(rows, open(os.path.join(ROOT, "build", "soma-souls", "tables.json"), "w"), indent=1)
    for r in rows:
        print("%-12s %2d %-16s rank %-4s %-60s %s" % (r["kind"], r["index"], r["name"], r["rank"], r["routine"][:60],
                                                      r["fields"] if "--raw" in sys.argv else ""))


if __name__ == "__main__":
    main()
