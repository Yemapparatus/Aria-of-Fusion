#!/usr/bin/env python3
"""samus-mode spike (research only): every pickup placed in a castle room, from the user's Aria ROM (no emulator).

A pickup is a room entity of type 4 (the walls work's entity reader, tools/spikes/samus-walls/room_list.py): 12 bytes,
x and y (s16), index, type, subtype, then two words that become the entity's +0x30 (its collected flag's bit index
into EWRAM 0x02000360, per docs/research/04-aos-randomizers.md) and +0x32 (the item). Prints room, position, subtype,
flag and item ids only; writes build/samus-mode/pickups.json.

    python3 tools/spikes/samus-mode/pickups.py [--summary]
"""
import json
import os
import struct
import sys
from collections import Counter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import aria_doors  # noqa: E402

A = aria_doors.Aria()
rows = []
for (sec, rm), hdr in sorted(A.rooms().items()):
    p, n = A.w(hdr + 0x14), 0
    while p and struct.unpack_from("<h", A.b, p - 0x08000000)[0] != 0x7FFF and n < 300:
        ty, sub = A.b[p - 0x08000000 + 5], A.b[p - 0x08000000 + 6]
        if ty == 4:
            rows.append({"room": "%02d-%02d" % (sec, rm), "x": struct.unpack_from("<h", A.b, p - 0x08000000)[0],
                         "y": struct.unpack_from("<h", A.b, p - 0x08000000 + 2)[0], "subtype": sub,
                         "flag": A.h(p + 8), "item": A.h(p + 10)})
        p += 12
        n += 1
out = os.path.join(ROOT, "build", "samus-mode")
os.makedirs(out, exist_ok=True)
json.dump(rows, open(os.path.join(out, "pickups.json"), "w"), indent=1)
print(len(rows), "pickups;", "by subtype:", dict(sorted(Counter(r["subtype"] for r in rows).items())))
print("by sector:", dict(sorted(Counter(int(r["room"][:2]) for r in rows).items())))
print("flags distinct:", len({r["flag"] for r in rows}))
if "--summary" not in sys.argv:
    for sub in sorted({r["subtype"] for r in rows}):
        items = Counter(r["item"] for r in rows if r["subtype"] == sub)
        print("subtype", sub, "items:", dict(sorted(items.items())))
