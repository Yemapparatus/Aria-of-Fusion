#!/usr/bin/env python3
"""swap-anywhere spike (research only; the lead, 2026-11-26: a swap keeps the room's broken blocks, in the castle too).
Lists Aria's breakable walls (special objects 0x08 and 0x09) by room with their var A and var B, read from the user's
ROM at run time: var B != 0 (and always for 0x09) is a flag bit in gEwramData+0x344 that keeps the wall broken in the
save (cvaos asm Object08Create, Object09Create); var B == 0 on 0x08 is a wall with no flag, rebuilt on every room
load. Prints a summary; nothing is written but under build/.

    python3 tools/spikes/swap-anywhere/walls_census.py
"""
import glob
import importlib.util
import json
import os
import struct

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
spec = importlib.util.spec_from_file_location("conn", os.path.join(ROOT, "tools", "spikes", "world-interleave",
                                                                   "connectors.py"))
CONN = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CONN)


def main():
    rom_path = glob.glob(os.path.join(ROOT, "roms", "aria-of-sorrow-usa", "*.gba"))[0]
    rom = open(rom_path, "rb").read()
    BASE = CONN.BASE
    u32 = lambda a: struct.unpack_from("<I", rom, a - BASE)[0]
    isptr = lambda v: BASE <= v < BASE + len(rom)
    area = u32(CONN.A_AREA_LIST_PTR)
    sectors = []
    while True:
        q = u32(area + 4 * len(sectors))
        if q == 0 or not isptr(q):
            break
        sectors.append(q)
    order, rooms = [], {}
    for si, sp in enumerate(sectors):
        nxt = sectors[si + 1] if si + 1 < len(sectors) else None
        k = 0
        while True:
            off = sp + 4 * k
            if off == nxt or off == area:
                break
            rp = u32(off)
            if rp == 0 or not isptr(rp):
                break
            if rp not in rooms:
                rooms[rp] = {"sector": si, "index": k}
                order.append(rp)
            k += 1
    out = []
    for rp in order:
        r = rooms[rp]
        hdr = struct.unpack_from("<HHIIIIIIII", rom, rp - 0x08000000)
        ent_ptr = hdr[6]
        if not (0x08000000 <= ent_ptr < 0x08000000 + len(rom)):
            continue
        for e in range(80):
            a = ent_ptr + 12 * e - 0x08000000
            ex, ey = struct.unpack_from("<hh", rom, a)
            if ex == 0x7FFF:
                break
            uid, typ, sub, b7, va, vb = struct.unpack_from("<BBBBhh", rom, a + 4)
            if typ == 2 and sub in (8, 9):
                out.append({"room": "%02d-%02d" % (r["sector"], r["index"]), "sub": sub, "x": ex, "y": ey,
                            "varA": va, "varB": vb, "flagged": sub == 9 or vb != 0})
    unflagged = [w for w in out if not w["flagged"]]
    print(json.dumps({"walls": len(out), "unflagged": len(unflagged), "list": out}))


if __name__ == "__main__":
    main()
