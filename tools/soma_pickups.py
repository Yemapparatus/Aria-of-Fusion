#!/usr/bin/env python3
"""The Soma playtest mode's placement (docs/design/m8-soma-mode.md 3 and 18): what each station item spot gives Soma.

    python3 tools/soma_pickups.py table [OUT]    # the proposed table (default build/soma-mode/placement.md)

First version, for the lead's review before anything is built: the station's spots (MARS's location list, read from
the patcher clone named by MARS_PATCHER at run time; nothing of it is copied) in vanilla Fusion's order -- the ability
spots in MARS's list order (the story's), the others by the sector's first visit in vanilla (Main Deck, Sectors 1, 2,
4, 3, 6, 5), then by room -- and the castle's own room pickups (tools/samus_pickups.py rom_pickups, the user's Aria
ROM) in vanilla Aria's order (the castle's areas in DSVEdit's order, then by room), dealt by the approved rules:
- the 17 ability spots: section 3.1's souls, three weapons (the castle's first, middle and last weapon pickups) and
  one soul canister;
- the 20 Energy Tank spots: healing items (the castle's HP items, then MP items);
- the other 86 (Missile and Power Bomb Tank spots, MARS's two metroid spots and its three event spots): the castle's
  other weapons, its armour and accessories and its other consumables (not the castle maps), with soul canisters
  spread evenly among them;
- the canisters (those 24 and the Sector 4 data room's) share every soul not given otherwise, four or five each, in
  index order (ASSUMED to follow the enemies' order in the castle).
Reachability with Soma's gates (section 4) is not modelled yet: the order is the story's, not a walk.
Prints counts; the table names rooms, Fusion's item and Aria's thing by name (no ROM bytes).
"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projconfig  # noqa: E402
import samus_pickups  # noqa: E402

SECTORS = ["Main Deck", "Sector 1", "Sector 2", "Sector 3", "Sector 4", "Sector 5", "Sector 6"]
VISIT = {0: 0, 1: 1, 2: 2, 4: 3, 3: 4, 6: 5, 5: 6}            # vanilla Fusion's first visits
STRINGS = 0x08506B38                                          # Aria's English string table
MAJOR = {"MISSILES": ("soul", "red", 32), "MORPH_BALL": ("soul", "ability", 1), "CHARGE_BEAM": ("weapon", 0),
         "BOMBS": ("soul", "blue", 4), "HI_JUMP": ("soul", "ability", 2), "SPEED_BOOSTER": ("soul", "blue", 3),
         "SUPER_MISSILES": ("soul", "blue", 1), "VARIA_SUIT": ("soul", "ability", 5),
         "ICE_MISSILES": ("soul", "yellow", 1), "WIDE_BEAM": ("weapon", 1), "POWER_BOMBS": ("soul", "red", 38),
         "SPACE_JUMP": ("soul", "ability", 4), "PLASMA_BEAM": ("weapon", 2), "GRAVITY_SUIT": ("soul", "yellow", 2),
         "DIFFUSION_MISSILES": ("canister",), "WAVE_BEAM": ("soul", "blue", 2), "SCREW_ATTACK": ("soul", "blue", 6)}
# Soul numbers as the equipped bytes have them (diamondsoul's enum table, m8 3.1): red Slime 32, Mandragora 38; blue
# Flying Armor 1, Giant Bat 2, Black Panther 3, Buer 4, Giant Ghost 6; yellow Undine 1, Skula 2; ability Skeleton
# Blaze 1, Malphas 2, Hippogryph 4, Galamoth 5. Name strings: red 0xE3 + n - 1, blue 0x11A + n, yellow 0x133 + n - 1,
# ability 0x156 + n.
NAME_BASE = {"red": 0xE3 - 1, "blue": 0x11A, "yellow": 0x133 - 1, "ability": 0x156}
SOUL_RANGE = {"red": range(1, 56), "blue": range(1, 25), "yellow": range(1, 36), "ability": range(0, 6)}
HP_ITEMS = {"Potion", "High Potion", "Super Potion", "Melon", "Tasty Meat", "Pudding"}
MP_ITEMS = {"Mana Prism", "Mind Up", "High Mind Up"}


def aria_rom():
    return open(projconfig.path(projconfig.load(), "ARIA_ROM"), "rb").read()


def string(rom, i):
    p = struct.unpack_from("<I", rom, STRINGS - 0x08000000 + 4 * i)[0] - 0x08000000
    q = rom[p:p + 40]
    if q[:1] == b"\x01":
        q = q[2:]
    end = min([k for k in (q.find(b"\x06"), q.find(b"\x0a")) if k >= 0] or [len(q)])
    return q[:end].decode("latin1")


def locations():
    path = os.path.join(projconfig.path(projconfig.load(), "MARS_PATCHER"), "src", "mars_patcher", "mf", "data",
                        "locations.json")
    return json.load(open(path))


def build():
    rom = aria_rom()
    loc = locations()
    rows = samus_pickups.rom_pickups()
    castle = sorted(rows, key=lambda r: (int(r["room"][:2]), int(r["room"][3:]), r["x"], r["y"]))
    name = lambda r: string(rom, {2: 0x5B, 3: 0x7B, 4: 0xB6}[r["subtype"]] + r["item"])  # noqa: E731
    weapons = [r for r in castle if r["subtype"] == 3]
    gear = [r for r in castle if r["subtype"] == 4]
    cons = [r for r in castle if r["subtype"] == 2 and not name(r).startswith("CASTLE MAP")]
    heal = [r for r in cons if name(r) in HP_ITEMS] + [r for r in cons if name(r) in MP_ITEMS]
    heal = heal[:20]
    other_cons = [r for r in cons if r not in heal]
    major_weapons = [weapons[0], weapons[len(weapons) // 2], weapons[-1]]
    rest_weapons = [w for w in weapons if w not in major_weapons]
    placed = {(MAJOR[k][1], MAJOR[k][2]) for k in MAJOR if MAJOR[k][0] == "soul"} | {("red", 1)}
    souls = [(k, n) for k in ("red", "blue", "yellow", "ability") for n in SOUL_RANGE[k] if (k, n) not in placed]
    souls.sort(key=lambda kn: (list(SOUL_RANGE[kn[0]]).index(kn[1]) / len(SOUL_RANGE[kn[0]]), kn[0]))
    majors = [m for m in loc["major_locations"] if not m["original"].startswith("LEVEL_")]
    ability_spots = [m for m in majors if m["original"] in MAJOR]
    event_spots = [m for m in majors if m["original"] not in MAJOR]
    minors = loc["minor_locations"]
    etanks = sorted([m for m in minors if m["original"] == "ENERGY_TANK"], key=lambda m: (VISIT[m["area"]], m["room"]))
    others = sorted([m for m in minors if m["original"] != "ENERGY_TANK"] + event_spots,
                    key=lambda m: (VISIT[m["area"]], m["room"]))
    pool = rest_weapons + gear + other_cons
    pool.sort(key=lambda r: castle.index(r))
    n_can = len(others) - len(pool)
    can_at = {round((k + 0.5) * len(others) / n_can) for k in range(n_can)} if n_can > 0 else set()
    canisters = n_can + 1                                     # and the Sector 4 data room's
    chunks = [souls[round(k * len(souls) / canisters):round((k + 1) * len(souls) / canisters)] for k in range(canisters)]
    soul_name = lambda kn: string(rom, NAME_BASE[kn[0]] + kn[1])  # noqa: E731
    out, ci = [], 0

    def canister():
        nonlocal ci
        ci += 1
        return None                                           # filled below, in the spots' own order
    for m in ability_spots:
        g = MAJOR[m["original"]]
        what = (soul_name((g[1], g[2])) + " (%s)" % g[1] if g[0] == "soul" else
                "weapon: " + name(major_weapons[g[1]]) if g[0] == "weapon" else canister())
        out.append((SECTORS[m["area"]], m["room"], m.get("source", ""), m["original"], what))
    for m, h in zip(etanks, heal):
        out.append((SECTORS[m["area"]], m["room"], "", m["original"], name(h)))
    pi = 0
    for k, m in enumerate(others):
        if k in can_at or pi >= len(pool):
            what = canister()
        else:
            r = pool[pi]
            pi += 1
            what = {3: "weapon: ", 4: "armour/accessory: ", 2: ""}[r["subtype"]] + name(r)
        out.append((SECTORS[m["area"]], m["room"], m.get("source", ""), m["original"], what))
    order = sorted((i for i, row in enumerate(out) if row[4] is None),
                   key=lambda i: (VISIT[SECTORS.index(out[i][0])], out[i][1]))
    for k, i in enumerate(order):
        out[i] = out[i][:4] + ("canister: " + ", ".join(soul_name(x) for x in chunks[k]),)
    return out, {"spots": len(out), "souls_left": len(souls), "canisters": canisters, "canisters_used": ci,
                 "weapons": len(weapons), "gear": len(gear), "consumables": len(cons), "healing_at_etanks": len(heal)}


def main(argv):
    if len(argv) < 2 or argv[1] != "table":
        print(__doc__)
        return 2
    out, facts = build()
    path = argv[2] if len(argv) > 2 else os.path.join(projconfig.BUILD, "soma-mode", "placement.md")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("| # | Where | Spot | Fusion's item | Soma gets |\n|---|---|---|---|---|\n")
        for i, (sec, room, src, orig, what) in enumerate(out, 1):
            f.write("| %d | %s, room %d | %s | %s | %s |\n" % (i, sec, room, src.replace("_", " ").title(),
                                                              orig.replace("_", " ").title(), what))
    print(facts, "->", path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
