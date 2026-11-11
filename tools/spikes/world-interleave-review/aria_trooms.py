#!/usr/bin/env python3 -I
"""Review R3: independent re-read of Aria's transition-room list and of every entity (all types, not only type 1)
in the 16 transition rooms and their 32 neighbours; plus the door records' destination fields for the
lead's example. Reuses the study's connectors.aria() parser for the room table, then re-reads entity lists raw.
Usage: python3 -I aria_trooms.py <aria.gba>
"""
import os, struct, sys
from collections import Counter
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "world-interleave"))
import connectors  # noqa: E402
BASE = 0x08000000

rom = open(sys.argv[1], "rb").read()
A = connectors.aria(rom)
ri = A["room_index"]
def ents(ptr):
    hdr = struct.unpack_from("<HHIIIIIIII", rom, int(ptr, 16) - BASE)
    ep = hdr[6]; out = []
    if not (BASE <= ep < BASE + len(rom)):
        return out
    for e in range(120):
        x, y = struct.unpack_from("<hh", rom, ep + 12 * e - BASE)
        if x == 0x7FFF:
            break
        uid, typ, sub, b7 = struct.unpack_from("<BBBB", rom, ep + 12 * e + 4 - BASE)
        out.append((typ, sub))
    return out
tot = Counter()
for t in A["transition_rooms"]:
    c = Counter(f"t{a}:{b:02X}" for a, b in ents(t["ptr"]))
    tot.update(c)
    nb = [(d["to"], dict(Counter(f"t{a}:{b:02X}" for a, b in ents(ri[d["to"]]["ptr"])))) for d in t["doors"]]
    print(t["room"], dict(c), "| neighbours:", nb)
print("all entity type:sub in T rooms:", dict(tot))
for r in ("03-23", "04-03", "03-13"):
    print(r, ri[r]["size"], ri[r]["doors"])
