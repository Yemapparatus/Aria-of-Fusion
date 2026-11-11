#!/usr/bin/env python3 -I
"""Aria of Sorrow (USA, A2CE) world census, read straight from the user's ROM.

Formats follow DSVEdit (MIT, LagoLunatic): constants/aos_constants.rb, dsvlib/{area,sector,room,door,entity}.rb.
No third-party data (Fuse lists, graphml, DSL) is read. Prints counts only; writes an optional JSON summary
(counts and addresses, no ROM bytes) to the path given with --out.

Usage: python3 -I aria_census.py <aria.gba> [--out build/randomizer-core/aria_census.json]
"""
import json
import struct
import sys
from collections import Counter, defaultdict

BASE = 0x08000000
AREA_LIST_PTR = 0x08001990          # DSVEdit AREA_LIST_RAM_START_OFFSET (AoS: one area)
SECTOR_NAMES = ["Castle Corridor", "Chapel", "Study", "Dance Hall", "Inner Quarters", "Floating Garden",
                "Clock Tower", "Underground Reservoir", "The Arena", "Top Floor", "Forbidden Area",
                "Chaotic Realm"]
ENTITY_TYPES = {0: "nothing", 1: "enemy", 2: "special", 3: "candle", 4: "pickup", 5: "hard-pickup",
                6: "allsouls-pickup"}
SAVE_SUB, WARP_SUB = 0x1C, 0x1F     # DSVEdit SAVE_POINT_SUBTYPE / WARP_POINT_SUBTYPE (special objects)


def main(argv):
    rom = open(argv[1], "rb").read()
    out = argv[argv.index("--out") + 1] if "--out" in argv else None
    used_end = BASE + len(rom)

    def u32(a):
        return struct.unpack_from("<I", rom, a - BASE)[0]

    def isptr(v):
        return BASE <= v < used_end

    area = u32(AREA_LIST_PTR)
    sectors = []
    i = 0
    while True:
        p = u32(area + 4 * i)
        if p == 0 or not isptr(p):
            break
        sectors.append(p)
        i += 1

    rooms = {}          # room ptr -> dict
    order = []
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
                hdr = struct.unpack_from("<HHIIIIIIII", rom, rp - BASE)
                ent_ptr, door_ptr, extra, extra2 = hdr[6], hdr[7], hdr[8], hdr[9]
                ndoors = extra & 0xFFFF
                mapx = (extra2 >> 16) & 0x7F
                mapy = (extra2 >> 23) & 0x7F
                doors = []
                for d in range(ndoors):
                    dp = door_ptr + 16 * d
                    dest, sx, sy = struct.unpack_from("<Ibb", rom, dp - BASE)
                    doors.append({"rec": dp, "dest": dest, "sx": sx, "sy": sy})
                ents = []
                if isptr(ent_ptr):
                    e = 0
                    while True:
                        ep = ent_ptr + 12 * e
                        x, y = struct.unpack_from("<hh", rom, ep - BASE)
                        if x == 0x7FFF:
                            break
                        uid, typ, sub, b8 = struct.unpack_from("<BBBB", rom, ep + 4 - BASE)
                        va, vb = struct.unpack_from("<HH", rom, ep + 8 - BASE)
                        ents.append({"rec": ep, "type": typ, "sub": sub, "varA": va, "varB": vb})
                        e += 1
                        if e > 64:
                            break
                rooms[rp] = {"sector": si, "doors": doors, "ents": ents, "map": (mapx, mapy)}
                order.append(rp)
            k += 1

    print(f"area list @0x{area:08X}; sectors: {len(sectors)}; unique rooms: {len(rooms)}")
    per_sector = defaultdict(lambda: Counter())
    inter_sector = []      # (src room, door idx, src sector, dst sector)
    dangling = 0
    for rp in order:
        r = rooms[rp]
        s = r["sector"]
        per_sector[s]["rooms"] += 1
        per_sector[s]["doors"] += len(r["doors"])
        for di, d in enumerate(r["doors"]):
            dst = rooms.get(d["dest"])
            if dst is None:
                dangling += 1
                continue
            if dst["sector"] != s:
                inter_sector.append((rp, di, s, dst["sector"], d["sx"], d["sy"]))
        for e in r["ents"]:
            per_sector[s][ENTITY_TYPES.get(e["type"], f"type{e['type']}")] += 1
            if e["type"] == 2 and e["sub"] == SAVE_SUB:
                per_sector[s]["save"] += 1
            if e["type"] == 2 and e["sub"] == WARP_SUB:
                per_sector[s]["warp"] += 1

    cols = ["rooms", "doors", "enemy", "pickup", "hard-pickup", "allsouls-pickup", "candle", "special", "save", "warp"]
    print("sector".ljust(24) + "".join(c[:9].rjust(10) for c in cols))
    tot = Counter()
    for s in range(len(sectors)):
        name = SECTOR_NAMES[s] if s < len(SECTOR_NAMES) else f"sector{s}"
        print(name[:23].ljust(24) + "".join(str(per_sector[s][c]).rjust(10) for c in cols))
        tot.update(per_sector[s])
    print("TOTAL".ljust(24) + "".join(str(tot[c]).rjust(10) for c in cols))
    print(f"doors whose destination is not a listed room: {dangling}")

    # inter-sector transitions; a physical connection has two records (A->B and B->A)
    pairs = Counter()
    edge_kinds = Counter()
    for rp, di, s, t, sx, sy in inter_sector:
        pairs[tuple(sorted((s, t)))] += 1
        w = rooms[rp]
        kind = "left-edge" if sx == -1 else ("right-edge-or-interior (sx>=0)" if sx >= 0 else "?")
        edge_kinds[kind] += 1
    print(f"inter-sector door records: {len(inter_sector)} (two per physical link) ; by kind {dict(edge_kinds)}")
    for (a, b), n in sorted(pairs.items()):
        print(f"  {SECTOR_NAMES[a]:<22} <-> {SECTOR_NAMES[b]:<22} records {n}")

    # left/right edge door pairing statistics (what a door rando would shuffle)
    lr = Counter()
    for rp in order:
        for d in rooms[rp]["doors"]:
            lr["left" if d["sx"] == -1 else ("top/bottom" if d["sy"] == -1 else "other")] += 1
    print(f"door records by screen-x/-y marker: {dict(lr)}")

    # pickups: subtype/varB histogram summary
    psub = Counter()
    for rp in order:
        for e in rooms[rp]["ents"]:
            if e["type"] in (4, 5, 6):
                psub[(e["type"], e["sub"])] += 1
    print("pickup (type, subtype) histogram:", dict(sorted(psub.items())))

    if out:
        summary = {
            "rom": "A2CE", "sectors": len(sectors), "rooms": len(rooms),
            "per_sector": {SECTOR_NAMES[s]: dict(per_sector[s]) for s in range(len(sectors))},
            "inter_sector_door_records": len(inter_sector),
            "inter_sector_pairs": {f"{SECTOR_NAMES[a]}|{SECTOR_NAMES[b]}": n for (a, b), n in pairs.items()},
            "inter_sector_records": [{"room": f"0x{rp:08X}", "door": di, "from": SECTOR_NAMES[s],
                                      "to": SECTOR_NAMES[t], "sx": sx, "sy": sy}
                                     for rp, di, s, t, sx, sy in inter_sector],
        }
        with open(out, "w") as f:
            json.dump(summary, f, indent=1)
        print("wrote", out)


if __name__ == "__main__":
    main(sys.argv)
