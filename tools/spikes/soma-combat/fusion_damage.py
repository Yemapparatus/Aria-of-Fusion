#!/usr/bin/env python3
"""Soma-combat spike, part 1: Fusion's damage model as data.

Reads, from the user's Fusion (USA) ROM at run time:
  - the primary and secondary sprite stat tables (health, contact damage, weakness bits),
  - every room's clipdata (RLE) and enemy lists, through the room-entry and spriteset tables,
and joins them with names parsed from the matching decomp (ref/mf, MIT). Prints counts and names only, never ROM
bytes. Writes a JSON summary of derived numbers to build/soma-combat/fusion_damage.json.

Table addresses are vanilla USA addresses (read from ref/mf-zm-info's mf_u.sym for addresses only; nothing copied).

Usage: python3 -I tools/spikes/soma-combat/fusion_damage.py [fusion.gba]
"""
import json
import os
import re
import struct
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MF = os.path.join(ROOT, "ref", "mf")
OUT = os.path.join(ROOT, "build", "soma-combat")
BASE = 0x08000000

PRIMARY_STATS = 0x082E4D4C      # sPrimarySpriteStats[PSPRITE_END][7] u16
SECONDARY_STATS = 0x082E589E    # sSecondarySpriteStats[SSPRITE_END][4] u16
CLIP_BEHAVIOR = 0x083F11E8      # sClipdataBehaviorTypes[176] u16
CLIP_TILEMAP_BEHAVIOR = 0x083BE3A0  # sClipdataTilemapBehaviorTypes u16
SPRITESETS = 0x0879ADD8         # sSpritesetPointers[130]
ROOM_PTRS = 0x0879B8BC          # sAreaRoomEntryPointers
AREAS = ["Main Deck", "Sector 1 (SRX)", "Sector 2 (TRO)", "Sector 3 (PYR)", "Sector 4 (AQA)",
         "Sector 5 (ARC)", "Sector 6 (NOC)"]
ROOMS = [87, 54, 61, 39, 48, 52, 41]   # as in tools/spikes/world-interleave/connectors.py

WEAK = {0: "CHARGE_BEAM", 1: "BEAM_BOMBS", 2: "SUPER_MISSILES", 3: "MISSILES", 4: "POWER_BOMB",
        5: "SPEEDBOOSTER_SCREW_ATTACK", 6: "CAN_BE_FROZEN"}


def parse_enum(path, start_pat):
    """Return [names] in value order for a simple C enum (handles NAME, and NAME = int)."""
    text = open(path).read()
    i = text.index(start_pat)
    body = text[text.index("{", i) + 1:text.index("};", i)]
    names, val = {}, 0
    for line in body.splitlines():
        line = line.split("//")[0].strip()
        if not line or line.startswith("CLIP_BEHAVIOR_MAKE_CATEGORY") or line.startswith("#"):
            continue
        m = re.match(r"([A-Z0-9_]+)\s*(?:=\s*([^,]+))?,?$", line)
        if not m:
            continue
        name, expr = m.group(1), m.group(2)
        if expr is not None:
            expr = expr.strip()
            if re.fullmatch(r"0x[0-9A-Fa-f]+|\d+", expr):
                val = int(expr, 0)
            elif expr in names.values():
                val = [k for k, v in names.items() if v == expr][0]
                continue   # alias, does not create a new id
            else:
                continue
        names.setdefault(val, name)
        val += 1
    return names


def rle(rom, off, size):
    out = bytearray(size)
    for p in range(2):
        nb = rom[off]; off += 1
        i = p
        while True:
            if nb == 1:
                n = rom[off]; off += 1; rep = n & 0x80; n &= 0x7F
            else:
                n = (rom[off] << 8) | rom[off + 1]; off += 2; rep = n & 0x8000; n &= 0x7FFF
            if n == 0:
                break
            if rep:
                v = rom[off]; off += 1
                for _ in range(n):
                    if i < size:
                        out[i] = v
                    i += 2
            else:
                for _ in range(n):
                    if i < size:
                        out[i] = rom[off]
                    off += 1; i += 2
    return out


def classify(weak, health):
    w = {WEAK[b] for b in WEAK if weak >> b & 1}
    if "BEAM_BOMBS" in w:
        return "beam"
    if "CHARGE_BEAM" in w:
        return "charge"
    if w & {"MISSILES"}:
        return "missile"
    if w & {"SUPER_MISSILES"}:
        return "super-missile"
    if "POWER_BOMB" in w:
        return "power-bomb"
    if "SPEEDBOOSTER_SCREW_ATTACK" in w:
        return "screw/speed only"
    if "CAN_BE_FROZEN" in w:
        return "freeze only"
    return "immune"


def main():
    rompath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        ROOT, "roms", "metroid-fusion-usa", "Metroid Fusion (USA, Australia).gba")
    rom = open(rompath, "rb").read()
    u16 = lambda a: struct.unpack_from("<H", rom, a - BASE)[0]
    u32 = lambda a: struct.unpack_from("<I", rom, a - BASE)[0]

    pnames = parse_enum(os.path.join(MF, "include/constants/sprite.h"), "enum PrimarySpriteId")
    snames = parse_enum(os.path.join(MF, "include/constants/sprite.h"), "enum SecondarySpriteId")
    bnames = parse_enum(os.path.join(MF, "include/constants/clipdata.h"), "MAKE_ENUM(u16, ClipBehavior)")
    pend = max(k for k, v in pnames.items() if v != "PSPRITE_END" and v.startswith("PSPRITE")) + 1
    pend = [k for k, v in pnames.items() if v == "PSPRITE_END"][0] if "PSPRITE_END" in pnames.values() else pend
    send = [k for k, v in snames.items() if v == "SSPRITE_END"][0]
    # Sanity: the two tables must abut (primary end == secondary start, allowing 2-byte alignment)
    assert PRIMARY_STATS + pend * 14 in (SECONDARY_STATS, SECONDARY_STATS - 2), (hex(PRIMARY_STATS + pend * 14), pend)

    prim = {}
    for i in range(pend):
        h, d, sr, wk = (u16(PRIMARY_STATS + 14 * i + 2 * k) for k in range(4))
        prim[i] = {"name": pnames.get(i, f"PSPRITE_{i:02X}"), "health": h, "damage": d, "weak": wk,
                   "class": classify(wk, h), "frozen": bool(wk & 0x40)}
    sec = {}
    for i in range(send):
        h, d, sr, wk = (u16(SECONDARY_STATS + 8 * i + 2 * k) for k in range(4))
        sec[i] = {"name": snames.get(i, f"SSPRITE_{i:02X}"), "health": h, "damage": d, "weak": wk,
                  "class": classify(wk, h)}

    # Spritesets and rooms: which primary sprites appear in which rooms
    sset = []
    for s in range(130):
        p = u32(SPRITESETS + 4 * s) - BASE
        ids = []
        for j in range(15):
            sid = rom[p + 2 * j]
            if sid == 0:
                break
            ids.append(sid)
        sset.append(ids)
    rooms_with = defaultdict(set)
    placed = Counter()
    clipcount = Counter()
    hatch_runs = Counter()
    total_rooms = 0
    for a in range(7):
        rp = u32(ROOM_PTRS + 4 * a)
        for r in range(ROOMS[a]):
            e = rp + 0x3C * r - BASE
            f = struct.unpack_from("<BBBBBxxxIIIIIBBxxIBBxxIBBxxIBBBBBxH", rom, e)
            total_rooms += 1
            clip = f[8] - BASE
            w, h = rom[clip], rom[clip + 1]
            raw = rle(rom, clip + 2, w * h * 2)
            grid = [struct.unpack_from("<H", raw, 2 * k)[0] for k in range(w * h)]

            def beh(v):
                return u16(CLIP_TILEMAP_BEHAVIOR + 2 * (v & 0x7FFF)) if v & 0x8000 else u16(CLIP_BEHAVIOR + 2 * v)
            bgrid = [beh(v) if (v & 0x7FFF) < 0x1000 else 0 for v in grid]
            for k, b in enumerate(bgrid):
                if b:
                    clipcount[bnames.get(b, f"CLIP_BEHAVIOR_{b}")] += 1
            # hatches: vertical runs of a door-colour behaviour
            for x in range(w):
                prev = None
                for y in range(h):
                    n = bnames.get(bgrid[y * w + x], "")
                    col = n.split("_")[2] if "_DOOR_SLOT_" in n or n == "CLIP_BEHAVIOR_GRAY_DOOR" else None
                    if n == "CLIP_BEHAVIOR_GRAY_DOOR":
                        col = "GRAY"
                    if col and col != prev:
                        hatch_runs[col] += 1
                    prev = col
            # enemies (all three spriteset variants of the room)
            for sp_ptr, ss in ((f[12], f[13]), (f[15], f[16]), (f[18], f[19])):
                if not sp_ptr or ss >= 130:
                    continue
                o = sp_ptr - BASE
                for k in range(24):
                    y = rom[o + 3 * k]
                    if y == 0xFF:
                        break
                    slot = rom[o + 3 * k + 2] & 0x7F
                    if slot > 0x10:
                        idx = (slot - 1) % 16
                        sid = sset[ss][idx] if idx < len(sset[ss]) else None
                    else:
                        sid = slot - 1
                    if sid is not None and sid in prim:
                        rooms_with[sid].add((a, r))
                        placed[sid] += 1

    # Report
    classes = defaultdict(list)
    for i, p in prim.items():
        if not rooms_with[i]:
            continue
        classes[p["class"]].append(i)
    print(f"Primary sprite ids: {pend}; secondary: {send}; rooms scanned: {total_rooms}")
    print(f"Primary sprite ids placed in at least one room: {sum(1 for i in prim if rooms_with[i])}")
    print("\n== Placed primary sprites by what hurts them (class: count) ==")
    for c in ["beam", "charge", "missile", "super-missile", "power-bomb", "screw/speed only", "freeze only", "immune"]:
        print(f"  {c:18s} {len(classes[c])}")
    print("\n== Detail (name  health contact-damage  weakness-flags  rooms) ==")
    for c in ["charge", "missile", "super-missile", "power-bomb", "screw/speed only", "freeze only", "immune", "beam"]:
        print(f"-- {c}")
        for i in sorted(classes[c], key=lambda i: prim[i]["name"]):
            p = prim[i]
            flags = ",".join(WEAK[b] for b in WEAK if p["weak"] >> b & 1) or "-"
            print(f"   {p['name'][8:]:34s} hp {p['health']:5d} dmg {p['damage']:4d}  {flags:60s} rooms {len(rooms_with[i])}")
    fz = [i for i in prim if prim[i]["frozen"] and rooms_with[i]]
    print(f"\nFreezable placed sprites: {len(fz)} ids, in {len(set().union(*[rooms_with[i] for i in fz]))} rooms")
    hp = sorted(prim[i]["health"] for i in prim if rooms_with[i] and prim[i]["class"] == "beam" and prim[i]["health"])
    if hp:
        print(f"Beam-weak placed sprites, spawn health: min {hp[0]}, median {hp[len(hp)//2]}, max {hp[-1]}")
    print("\n== Secondary sprites (projectiles/parts) by class ==")
    sc = Counter(s["class"] for s in sec.values())
    print("  " + ", ".join(f"{k} {v}" for k, v in sorted(sc.items())))

    print("\n== Breakable blocks and hatches in all room clipdata (tiles) ==")
    for n, v in sorted(clipcount.items()):
        if any(t in n for t in ("BLOCK", "TANK", "CHAIN")):
            print(f"   {n[14:]:40s} {v}")
    print("Hatch runs (one run ~ one hatch) by lock colour:", dict(hatch_runs))

    os.makedirs(OUT, exist_ok=True)
    summary = {
        "rooms_scanned": total_rooms,
        "placed_primary_by_class": {c: [prim[i]["name"] for i in sorted(v)] for c, v in classes.items()},
        "placed_primary_detail": {prim[i]["name"]: {"health": prim[i]["health"], "contact_damage": prim[i]["damage"],
                                                   "weakness": [WEAK[b] for b in WEAK if prim[i]["weak"] >> b & 1],
                                                   "rooms": len(rooms_with[i]), "placements": placed[i]}
                                 for i in prim if rooms_with[i]},
        "block_tiles": {n: v for n, v in clipcount.items() if any(t in n for t in ("BLOCK", "TANK", "CHAIN"))},
        "hatch_runs": dict(hatch_runs),
        "freezable_rooms": len(set().union(*[rooms_with[i] for i in fz])) if fz else 0,
    }
    with open(os.path.join(OUT, "fusion_damage.json"), "w") as fh:
        json.dump(summary, fh, indent=1)
    print(f"\nwrote {os.path.relpath(os.path.join(OUT, 'fusion_damage.json'), ROOT)}")


if __name__ == "__main__":
    main()
