#!/usr/bin/env python3 -I
"""World-interleave connector inventory, read straight from the lead's two ROMs.

Aria of Sorrow (USA, A2CE): formats from DSVEdit (MIT, LagoLunatic) dsvlib/{room,layer,door,game}.rb and
constants/aos_constants.rb. Screen unit = 256x256 px (DSVEdit gba_constants). A door is
left if x==0xFF, up if y==0xFF, right if x==room.width, down if y==room.height, else interior.

Metroid Fusion (USA, AMTE): formats from metroidret/mf (MIT) include/structs/{connection,room}.h and
src/connection.c. Door = 11 B at stride 12; room entry = 0x3C B; clipdata/BG1 blobs start with width, height
(in 16 px blocks) before the RLE stream (VERIFIED here: both bytes agree for every room).

Writes JSON (identifiers, coordinates and counts only; no ROM bytes) to build/world-interleave/.
Usage: python3 -I connectors.py <aria.gba> <fusion.gba> <outdir>
"""
import json
import os
import struct
import sys
from collections import Counter, defaultdict

BASE = 0x08000000

# ---------------------------------------------------------------- Aria
A_AREA_LIST_PTR = 0x08001990
A_TRANSITION_LIST_PTR = 0x080017DC
A_SECTOR_MUSIC = 0x084F106C          # DSVEdit SECTOR_MUSIC_LIST_START_OFFSET, 2 B per sector
A_SECTORS = ["Castle Corridor", "Chapel", "Study", "Dance Hall", "Inner Quarters", "Floating Garden",
             "Clock Tower", "Underground Reservoir", "The Arena", "Top Floor", "Forbidden Area",
             "Chaotic Realm"]
A_SPECIAL = {0x00: "wooden door", 0x02: "boss door", 0x1C: "save point", 0x1F: "warp point"}


def aria(rom):
    end = BASE + len(rom)
    u32 = lambda a: struct.unpack_from("<I", rom, a - BASE)[0]
    isptr = lambda v: BASE <= v < end

    area = u32(A_AREA_LIST_PTR)
    sectors = []
    i = 0
    while True:
        p = u32(area + 4 * i)
        if p == 0 or not isptr(p):
            break
        sectors.append(p)
        i += 1
    rooms = {}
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
                layer_list, ent_ptr, door_ptr, extra, extra2 = hdr[3], hdr[6], hdr[7], hdr[8], hdr[9]
                # first layer list entry (12 B): z, scroll, bgctrl, w_px, h_px, layer metadata ptr
                lm = struct.unpack_from("<BBHHHI", rom, layer_list - BASE)[5]
                w, h = (rom[lm - BASE], rom[lm - BASE + 1]) if isptr(lm) else (1, 1)
                doors = []
                for d in range(extra & 0xFFFF):
                    dp = door_ptr + 16 * d
                    dest, x, y, dx2, dy2, dx, dy = struct.unpack_from("<IBBHHHH", rom, dp - BASE)
                    doors.append({"rec": dp, "dest": dest, "x": x, "y": y, "dest_x2": dx2, "dest_y2": dy2,
                                  "dest_x": dx, "dest_y": dy})
                ents = []
                if isptr(ent_ptr):
                    e = 0
                    while e < 80:
                        ep = ent_ptr + 12 * e
                        ex, ey = struct.unpack_from("<hh", rom, ep - BASE)
                        if ex == 0x7FFF:
                            break
                        uid, typ, sub, b7 = struct.unpack_from("<BBBB", rom, ep + 4 - BASE)
                        ents.append({"x": ex, "y": ey, "type": typ, "sub": sub})
                        e += 1
                rooms[rp] = {"sector": si, "index": k, "w": w, "h": h, "doors": doors, "ents": ents,
                             "map": [(extra2 >> 16) & 0x7F, (extra2 >> 23) & 0x7F]}
                order.append(rp)
            k += 1

    tlist = u32(A_TRANSITION_LIST_PTR)
    trans = []
    while True:
        p = u32(tlist + 4 * len(trans))
        if p == 0:
            break
        trans.append(p)
    music = [rom[A_SECTOR_MUSIC - BASE + 2 * s] for s in range(len(sectors))]

    def direction(r, d):
        if d["x"] == 0xFF:
            return "left"
        if d["y"] == 0xFF:
            return "up"
        if d["x"] == r["w"]:
            return "right"
        if d["y"] == r["h"]:
            return "down"
        return "interior"

    def partner(rp, d):
        """DSVEdit Door#destination_door."""
        dst = rooms.get(d["dest"])
        if dst is None:
            return None
        px, py = d["dest_x"] // 256, d["dest_y"] // 256
        dr = direction(rooms[rp], d)
        px += {"left": 1, "right": -1}.get(dr, 0)
        py += {"up": 1, "down": -1}.get(dr, 0)
        px, py = (0xFF if px == -1 else px), (0xFF if py == -1 else py)
        for j, dd in enumerate(dst["doors"]):
            if dd["x"] == px and dd["y"] == py:
                return j
        return None

    def rid(rp):
        r = rooms[rp]
        return f"{r['sector']:02d}-{r['index']:02d}"

    dirs = Counter()
    records = []
    for rp in order:
        r = rooms[rp]
        for di, d in enumerate(r["doors"]):
            dirs[direction(r, d)] += 1
            dst = rooms.get(d["dest"])
            if dst is None or dst["sector"] == r["sector"]:
                continue
            pj = partner(rp, d)
            records.append({
                "src_room": rid(rp), "src_room_ptr": f"0x{rp:08X}", "src_sector": A_SECTORS[r["sector"]],
                "src_room_size_screens": [r["w"], r["h"]], "src_is_transition_room": rp in trans,
                "door_index": di, "door_rec": f"0x{d['rec']:08X}", "screen_xy": [d["x"] if d["x"] != 0xFF else -1,
                                                                             d["y"] if d["y"] != 0xFF else -1],
                "side": direction(r, d),
                "dst_room": rid(d["dest"]), "dst_room_ptr": f"0x{d['dest']:08X}", "dst_sector": A_SECTORS[dst["sector"]],
                "dst_room_size_screens": [dst["w"], dst["h"]], "dst_is_transition_room": d["dest"] in trans,
                "dst_offsets": {"x2": d["dest_x2"], "y2": d["dest_y2"], "x": d["dest_x"], "y": d["dest_y"]},
                "partner_door_index": pj,
            })
    # transition rooms
    trooms = []
    for tp in trans:
        r = rooms.get(tp)
        if r is None:
            trooms.append({"ptr": f"0x{tp:08X}", "unlisted": True})
            continue
        ds = []
        for di, d in enumerate(r["doors"]):
            dst = rooms.get(d["dest"])
            ds.append({"door_index": di, "side": direction(r, d), "to": rid(d["dest"]) if dst else None,
                       "to_sector": A_SECTORS[dst["sector"]] if dst else None,
                       "to_room_size": [dst["w"], dst["h"]] if dst else None,
                       "partner_door_index": partner(tp, d)})
        specials = [A_SPECIAL.get(e["sub"], f"special 0x{e['sub']:02X}") for e in r["ents"] if e["type"] == 2]
        trooms.append({"room": rid(tp), "ptr": f"0x{tp:08X}", "sector": A_SECTORS[r["sector"]],
                       "size_screens": [r["w"], r["h"]], "map_xy": r["map"], "doors": ds,
                       "enemies": sum(1 for e in r["ents"] if e["type"] == 1), "specials": specials})
    # per-room summary for rooms adjacent to a boundary
    save_rooms = [rid(rp) for rp in order if any(e["type"] == 2 and e["sub"] == 0x1C for e in rooms[rp]["ents"])]
    warp_rooms = [rid(rp) for rp in order if any(e["type"] == 2 and e["sub"] == 0x1F for e in rooms[rp]["ents"])]
    # all left/right edge doors per sector (pool for added cross-game doors)
    edge_by_sector = defaultdict(Counter)
    for rp in order:
        r = rooms[rp]
        for d in r["doors"]:
            edge_by_sector[A_SECTORS[r["sector"]]][direction(r, d)] += 1
    return {
        "rom": "A2CE", "sectors": len(sectors), "rooms": len(rooms),
        "door_records": sum(len(r["doors"]) for r in rooms.values()), "door_direction_histogram": dict(dirs),
        "door_directions_by_sector": {k: dict(v) for k, v in edge_by_sector.items()},
        "transition_room_list_ptr": f"0x{tlist:08X}", "transition_rooms": trooms,
        "inter_sector_records": records, "sector_music_song_ids": dict(zip(A_SECTORS, music)),
        "save_rooms": save_rooms, "warp_rooms": warp_rooms,
        "room_index": {rid(rp): {"ptr": f"0x{rp:08X}", "sector": A_SECTORS[rooms[rp]["sector"]],
                                 "size": [rooms[rp]["w"], rooms[rp]["h"]], "map": rooms[rp]["map"],
                                 "doors": [{"i": j, "side": direction(rooms[rp], d),
                                            "to": rid(d["dest"]) if d["dest"] in rooms else None,
                                            "xy": [d["x"], d["y"]],
                                            "dest_xy": [d["dest_x"], d["dest_y"]]}
                                           for j, d in enumerate(rooms[rp]["doors"])],
                                 "enemies": sum(1 for e in rooms[rp]["ents"] if e["type"] == 1),
                                 "specials": [A_SPECIAL.get(e["sub"], f"0x{e['sub']:02X}")
                                              for e in rooms[rp]["ents"] if e["type"] == 2]}
                       for rp in order},
    }


# ---------------------------------------------------------------- Fusion
F_DOOR_PTRS = 0x0879B894
F_ROOM_PTRS = 0x0879B8BC
F_AREA_CONN = 0x083C8B90
F_ELEV_PAIRS = 0x083C8BFC
F_EVENT_CONN = 0x083C8C68
F_AREAS = ["Main Deck", "Sector 1 (SRX)", "Sector 2 (TRO)", "Sector 3 (PYR)", "Sector 4 (AQA)",
           "Sector 5 (ARC)", "Sector 6 (NOC)"]
F_ROOMS = [87, 54, 61, 39, 48, 52, 41]          # report 01 (decomp sizes); verified below by table spacing
F_DOORS = [206, 116, 147, 91, 119, 125, 94]
F_TYPES = {1: "AREA_CONNECTION", 2: "NO_HATCH", 3: "OPEN_HATCH", 4: "HATCH_CAN_LOCK"}


def fusion(rom):
    u32 = lambda a: struct.unpack_from("<I", rom, a - BASE)[0]
    dptr = [u32(F_DOOR_PTRS + 4 * a) for a in range(7)]
    rptr = [u32(F_ROOM_PTRS + 4 * a) for a in range(7)]
    rooms = {}
    for a in range(7):
        for r in range(F_ROOMS[a]):
            e = rptr[a] + 0x3C * r - BASE
            f = struct.unpack_from("<BBBBBxxxIIIIIBBxxIBBxxIBBxxIBBBBBxH", rom, e)
            clip, bg1 = f[8] - BASE, f[6] - BASE
            w, h = rom[clip], rom[clip + 1]
            assert (w, h) == (rom[bg1], rom[bg1 + 1]), (a, r)
            rooms[(a, r)] = {"w": w, "h": h, "map": [f[20], f[21]], "music": f[24],
                             "spriteset_events": [f[14], f[17]]}
    doors = {}
    for a in range(7):
        for d in range(F_DOORS[a]):
            o = dptr[a] + 12 * d - BASE
            typ, src, x0, x1, y0, y1, dst, xe, ye = struct.unpack_from("<BBBBBBBbb", rom, o)
            doors[(a, d)] = {"type": typ, "src": src, "x0": x0, "x1": x1, "y0": y0, "y1": y1, "dst": dst,
                             "xe": xe, "ye": ye}
    conns = []
    o = F_AREA_CONN - BASE
    while rom[o] != 0xFF:
        conns.append(tuple(rom[o:o + 3]))
        o += 3
    elev = [tuple(rom[F_ELEV_PAIRS - BASE + 4 * i: F_ELEV_PAIRS - BASE + 4 * i + 4]) for i in range(11)]
    ev = [tuple(rom[F_EVENT_CONN - BASE + 4 * i: F_EVENT_CONN - BASE + 4 * i + 4]) for i in range(60)]
    ev_src = {(e[0], e[1]) for e in ev}

    def side(a, d):
        dd = doors[(a, d)]
        r = rooms[(a, dd["src"])]
        w, h = dd["x1"] - dd["x0"] + 1, dd["y1"] - dd["y0"] + 1
        # playable area is the clip grid minus a 2-block margin (INFERRED from widths 34 = 2x15 + 4)
        if dd["x0"] <= 2:
            s = "left"
        elif dd["x1"] >= r["w"] - 3:
            s = "right"
        elif dd["y0"] <= 2:
            s = "top"
        elif dd["y1"] >= r["h"] - 3:
            s = "bottom"
        else:
            s = "interior"
        return s, w, h

    def doorinfo(a, d):
        dd = doors[(a, d)]
        s, w, h = side(a, d)
        r = rooms[(a, dd["src"])]
        return {"area": F_AREAS[a], "area_id": a, "door": d, "door_hex": f"0x{d:02X}", "room": dd["src"],
                "room_size_blocks": [r["w"], r["h"]], "room_map_xy": r["map"], "room_music": r["music"],
                "type": F_TYPES.get(dd["type"] & 0xF, dd["type"] & 0xF),
                "flags": [n for b, n in ((0x10, "NORMAL"), (0x20, "LOAD_EVENT_BASED_ROOM"),
                                         (0x40, "DISPLAY_LOCATION_NAME")) if dd["type"] & b],
                "trigger_blocks": {"x": [dd["x0"], dd["x1"]], "y": [dd["y0"], dd["y1"]]},
                "trigger_wh": [w, h], "edge": s, "exit_offset": [dd["xe"], dd["ye"]],
                "dst_door": dd["dst"], "has_event_override": (a, d) in ev_src}

    conn_out = []
    for sa, sd, da in conns:
        src = doorinfo(sa, sd)
        dst = doorinfo(da, doors[(sa, sd)]["dst"])
        w, h = src["trigger_wh"]
        shape = "elevator (vertical, w>h)" if w > h else ("tube/side (horizontal, h>w)" if h > w else "square 1x1")
        conn_out.append({"src": src, "dst": dst, "shape": shape})
    type_hist = Counter(F_TYPES.get(v["type"] & 0xF, v["type"] & 0xF) for v in doors.values())
    edge_hist = defaultdict(Counter)
    for (a, d), v in doors.items():
        if v["type"] & 0xF in (3, 4) or v["type"] & 0xF == 2:
            edge_hist[F_AREAS[a]][side(a, d)[0] + "/" + F_TYPES[v["type"] & 0xF]] += 1
    all_doors = [doorinfo(a, d) for (a, d) in sorted(doors)]
    return {
        "rom": "AMTE", "door_ptr_table": f"0x{F_DOOR_PTRS:08X}", "room_ptr_table": f"0x{F_ROOM_PTRS:08X}",
        "rooms": len(rooms), "door_slots": len(doors), "door_type_histogram": dict(type_hist),
        "area_connections": conn_out, "area_connection_count": len(conns),
        "elevator_room_pairs": [{"a1": F_AREAS[e[0]] if e[0] < 7 else e[0], "r1": e[1],
                                 "a2": F_AREAS[e[2]] if e[2] < 7 else e[2], "r2": e[3]} for e in elev],
        "event_based_connections": [{"area": F_AREAS[e[0]] if e[0] < 7 else e[0], "src_door": e[1],
                                     "event": e[2], "dst_door": e[3]} for e in ev],
        "edge_doors_by_area": {k: dict(v) for k, v in edge_hist.items()},
        "doors": all_doors,
    }


def main(argv):
    aria_rom = open(argv[1], "rb").read()
    fus_rom = open(argv[2], "rb").read()
    out = argv[3]
    os.makedirs(out, exist_ok=True)
    A = aria(aria_rom)
    F = fusion(fus_rom)
    with open(os.path.join(out, "aria_connectors.json"), "w") as f:
        json.dump(A, f, indent=1)
    with open(os.path.join(out, "fusion_connectors.json"), "w") as f:
        json.dump(F, f, indent=1)
    # console summary
    print(f"ARIA rooms {A['rooms']} doors {A['door_records']} dirs {A['door_direction_histogram']}")
    print(f"ARIA transition rooms {len(A['transition_rooms'])}; inter-sector records {len(A['inter_sector_records'])}")
    for t in A["transition_rooms"]:
        print("  T", t.get("room"), t.get("sector"), t.get("size_screens"), "map", t.get("map_xy"),
              [(d["side"], d["to"], d["to_sector"], d["partner_door_index"]) for d in t.get("doors", [])],
              "en", t.get("enemies"), t.get("specials"))
    sides = Counter((r["side"], r["src_is_transition_room"], r["dst_is_transition_room"]) for r in A["inter_sector_records"])
    print("  inter-sector (side, src_is_T, dst_is_T):", dict(sides))
    print("  sector music:", A["sector_music_song_ids"])
    print(f"FUSION rooms {F['rooms']} door slots {F['door_slots']} {F['door_type_histogram']}; area conns {F['area_connection_count']}")
    for c in F["area_connections"]:
        s, d = c["src"], c["dst"]
        print(f"  {s['area'][:9]:9} d{s['door']:3} r{s['room']:2} {s['edge']:8} {s['trigger_wh']} ex{s['exit_offset']} "
              f"{','.join(s['flags'])[:30]:30} ev={int(s['has_event_override'])} -> {d['area'][:9]:9} d{d['door']:3} "
              f"r{d['room']:2} {d['edge']:8} {d['trigger_wh']} ex{d['exit_offset']} | {c['shape']}")
    print("  elevator pairs:", F["elevator_room_pairs"])
    print("  edge doors by area:")
    for k, v in F["edge_doors_by_area"].items():
        print("   ", k, dict(sorted(v.items())))


if __name__ == "__main__":
    main(sys.argv)
