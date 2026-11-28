#!/usr/bin/env python3
"""The Samus playtest mode's pickups (docs/design/m7-samus-pickups.md): every castle room pickup becomes a Fusion item.

    python3 tools/samus_pickups.py gen [OUT]     # write the seed file (default seeds/samus-pickups.json) from the
                                                 # approved rules (docs/design/m7-samus-mode.md section 4)
    python3 tools/samus_pickups.py check [SEED]  # the seed file against the user's Aria ROM: every row is one room
                                                 # pickup, every room pickup has one row, every item is known
    python3 tools/samus_pickups.py table [SEED]  # the markdown table of m7-samus-mode.md section 4, from the seed

Promoted from the spikes tools/spikes/samus-mode/pickups.py (the ROM reading) and placement.py (the rules), which the
lead approved on 2026-11-15. The seed file says, for each pickup by its room and position, which Fusion item it
becomes; it holds no ROM bytes (rooms, positions, the item Aria had there named by kind and number, as the design
document does). The build (tools/build_combined.py --samus-pickups SEED) reads the collected-flag index of each pickup
from the ROM at build time and writes the unit's table by that index (asm() below), with the addresses of MARS's own
item graphics and palettes in the Fusion ROM of the image's base (found and checked here, never copied).

A room pickup is a room entity of type 4 (12 bytes: x, y (s16), index, type, subtype, then two halfwords that become
the entity's +0x30, its collected flag's bit index into EWRAM 0x02000360, and +0x32, the item). VERIFIED (2026-11-15):
cvaos sub_0800F1FC case 4 tests that bit before it creates the pickup, and sub_080441F8 sets it when the pickup is
taken (both read); the flags of the 115 pickups are distinct.
"""
import json
import os
import struct
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projconfig  # noqa: E402

SEED = os.path.join("seeds", "samus-pickups.json")
FLAGS = 256                       # the unit's table covers flag indexes 0-255 (the castle's run 1-157; the randomizer's
#                                   three candles made pickups, 160-162: rom_pickups made)

AREA = {0: "Castle Corridor", 1: "Chapel", 2: "Study", 3: "Dance Hall", 4: "Inner Quarters", 5: "Floating Garden",
        6: "Clock Tower", 7: "Underground Reservoir", 8: "The Arena", 9: "Top Floor", 10: "Forbidden Area",
        11: "Chaotic Realm"}      # DSVEdit's order of the twelve sectors (INFERRED; checked against rooms we know)
SOULS = {(6, 1): "Flying Armor (float)", (6, 2): "Giant Bat (flight)", (6, 3): "Black Panther (dash)",
         (7, 1): "Undine (walk on water)", (7, 2): "Skula (walk under water)", (8, 1): "Gravekeeper (back-dash)",
         (8, 2): "Skeleton Blaze (slide)", (8, 3): "Malphas (double jump)", (8, 5): "Hippogryph (high jump)",
         (8, 6): "Galamoth (time stop)"}
KIND = {1: "money", 2: "consumable", 3: "weapon", 4: "armour or accessory", 6: "blue soul", 7: "yellow soul",
        8: "grey soul"}

# The approved rules (m7-samus-mode.md 3 and 4; tools/spikes/samus-mode/placement.py).
MAJORS_AT_CANISTERS = {"00-05": "Missiles", "00-16": "Charge Beam", "02-05": "Hi-Jump", "03-10": "Morph Ball",
                       "04-10": "Bombs", "06-17": "Gravity Suit", "07-22": "Ice Beam", "08-00": "Screw Attack",
                       "09-00": "Speed Booster", "09-06": "Space Jump"}
MAJORS_ELSEWHERE = {("01-06", None): "Wide Beam", ("02-08", None): "Super Missiles", ("03-16", None): "Varia Suit",
                    ("04-00", 3): "Ice Missiles", ("05-03", None): "Power Bombs", ("06-09", None): "Plasma Beam",
                    ("07-24", None): "Diffusion Missiles", ("09-02", None): "Wave Beam"}
PB_FROM_AREA = 5
ENERGY_TANKS = 20

# MARS's Upgrade enum (ref/mars-fusion-asm/inc/enums.inc, "non-vanilla enums"), which is also the index of each
# item's graphics in its major-tanks sheet (the UpgradeSprite enum runs in the same order up to 26) and of its entry in
# TankPalettes (src/randomizer/tank-majors.s). Read 2026-11-15.
CANISTERS = (6, 7, 8)        # room pickup subtypes: blue, yellow and grey soul canisters (m7-samus-mode.md 2)
SOUL_TOO = 0x80              # in the unit's table: the canister's own soul comes out too, when she takes the item
UPGRADES = {"Missiles": 2, "Morph Ball": 3, "Charge Beam": 4, "Bombs": 6, "Hi-Jump": 7, "Speed Booster": 8,
            "Super Missiles": 10, "Varia Suit": 11, "Ice Missiles": 13, "Wide Beam": 14, "Power Bombs": 15,
            "Space Jump": 16, "Plasma Beam": 17, "Gravity Suit": 18, "Diffusion Missiles": 20, "Wave Beam": 21,
            "Screw Attack": 22, "Ice Beam": 23, "Missile Tank": 24, "Energy Tank": 25, "Power Bomb Tank": 26}
# m14 (docs/design/m14-foreign-items.md; build_combined.py --one-pool only): the castle may hold an infant Metroid too,
# the station's for go mode whoever takes it. MARS's upgrade id 28; MARS draws it with its item graphic 30
# (UpgradeSprite_InfantMetroid, enums.inc), not its id. Without --one-pool a seed naming it is refused, and the
# generated table is what it was.
METROID = {"Infant Metroid": 28}
GRAPHIC = {28: 30}
# Lane V, 2026-11-27 (the lead: "Always replace the vanilla Black Panther canister behind Graham with an 'Evil vampire
# baby metroid' ... Change the colors of this Metroid to look like a little vampire"; --one-pool only): id 30, no MARS
# upgrade's (src/samus/pickups.c U_VAMPIRE), drawn with the infant Metroid's picture (30) in colours of ours, and taken
# as an infant Metroid (the station's count, whoever takes it). Its colours: the Metroid's own palette (MARS's palette
# 1, read from the ROM at build time) with the indices below replaced by ours (5-bit RGB). The indices are the
# picture's parts (VERIFIED 2026-11-27 by drawing its four frames with each index its own colour: 9 the dome's outer
# ring, 8 its inner ring, around a transparent inside; 7 the darkest, 14 and 15 the nuclei, 12 and 13 the fangs; 2-6
# the item box, kept). The lead's choice (2026-11-27, "3: pale, red eyes"): a white shell, a pale grey-white inner
# ring, a dark crimson inside, red eyes, white fangs. In 09-00 it is drawn in these exact colours in a row of its own
# (row 13, src/samus/pickups.c vamp_row; asm() gives sm_pk_vampire_pal); anywhere else, or when that row is held, its
# colours are mapped to her row's nearest as every item's are (her_row_maps).
METROID["Vampire Metroid"] = 30
GRAPHIC[30] = 30
VAMPIRE_COLOURS = {9: (31, 31, 31), 8: (24, 25, 26), 7: (14, 0, 4), 14: (16, 0, 0), 15: (31, 4, 4), 12: (14, 14, 16),
                   13: (31, 31, 31)}
if os.environ.get("SAMUS_PICKUPS_MUTATE") == "vampire-green":    # the breakage: the ordinary Metroid's colours
    VAMPIRE_COLOURS = {}
# R2 (lane D, docs/design/m14-drops.md; --one-pool only): the security levels too (MARS's Upgrade_SecurityLevel0-4,
# drawn with their own item graphics, which have the same numbers): shared by both heroes, the station's whoever takes
# one in the castle (the lead, 2026-11-21), as the Metroid is.
LEVELS = {"Level 0": 1, "Level 1": 5, "Level 2": 9, "Level 3": 12, "Level 4": 19}
# Lane D, 2026-11-22 (--one-pool only; docs/design/m14-drops.md 4): Soma's charged swing ("special") may lie at a
# castle room pickup too: id 29 (no MARS upgrade has it; src/samus/pickups.c U_SWING), drawn with MARS's anonymous
# item graphic 27 (UpgradeSprite_Anonymous); whoever takes it, it goes to Soma's record (his status byte +8 bit 0).
SPECIALS = {"Charged Swing": 29}
GRAPHIC[29] = 27


def upgrades(one_pool=False):
    """The names a seed row may give: MARS's upgrades, and with --one-pool the infant Metroid, the security levels and
    Soma's charged swing as well."""
    return dict(UPGRADES, **METROID, **LEVELS, **SPECIALS) if one_pool else UPGRADES


# TankPalettes (tank-majors.s): the items MARS draws with its own second palette; every other one uses palette 0.
PALETTE1 = {"Speed Booster", "Super Missiles", "Plasma Beam", "Diffusion Missiles", "Level 0", "Level 1", "Level 2",
            "Level 3", "Level 4",
            # lane D, 2026-11-24 (the lead: "Found an infant metroid in the castle, it looked kinda pink instead of
            # green"): TankPalettes gives the infant Metroid's picture (30) palette 1 too; with palette 0 it was pink.
            # The breakage SAMUS_PICKUPS_MUTATE=metroid-palette0 (foreign-boxes) leaves it out, as before.
            "Infant Metroid",
            "Vampire Metroid"}     # lane V: its colours start from the infant Metroid's (VAMPIRE_COLOURS)
if os.environ.get("SAMUS_PICKUPS_MUTATE") == "metroid-palette0":
    PALETTE1 = PALETTE1 - {"Infant Metroid"}

# Addresses in a MARS-patched Fusion ROM (MARS addresses; the Fusion half of the image is not relocated).
MARS_TANK_ANIM = 0x08069A98       # UpdateTankAnimation, .org in tank-majors.s (area 0x6C): its pool names @TankTiles
MARS_TANK_ANIM_LEN = 0x6C
DMA3_SAD = 0x040000D4
TANK_VRAM = 0x06004A00            # the BG tiles MARS animates the room's tanks into, next in the same pool
COMMON_BG_PAL = 0x0840805C        # Fusion's CommonBGPalette (ref/mars-fusion-asm/mf_u.sym): row 0 is MARS's palette 0
ALT_TANK_PAL = 0x0846F134 + 0x0D * 32   # tileset 08's palette row 13, where tank-majors.s writes AltTankPal0-F
TANK_INCREMENTS_PTR = 0x087FF00C  # main.s: ReservedPatcherAddrs 0x087FF000, the fourth reserved pointer
COMMON_SPRITES_PAL = 0x083E40DC   # Fusion's sCommonSpritesPal (src/samus/symbols.txt sm_common_pal): OBJ rows 2-7
# Her common-sheet rows in Aria (src/samus/weapons.c sw_palettes, every frame she is drawn): Aria row 2 holds Fusion's
# OBJ row 3 (sCommonSpritesPal row 1), Aria row 3 its OBJ row 4 (row 2). The items are drawn in one of the two (the
# lead's session, 2026-11-15: row 14 stays with freezing, the items get no row of their own).
HER_ROWS = ((2, COMMON_SPRITES_PAL + 32), (3, COMMON_SPRITES_PAL + 64))


class PickupsError(RuntimeError):
    pass


def rom_pickups(A=None, made=None):
    """Every room pickup of the castle, from the user's Aria ROM: room, x, y, subtype, flag, item.

    made (R2 batch 14, lane D2, 2026-11-26): {entity record (vanilla address): collected flag} of room entities that
    are no pickup in the ROM but that the randomizer's patcher makes room pickups (tools/rando/patch/compose.py
    CANDLE_FLAGS: Fuse's three candles, the lead's money bags). Each is a row too, at its place in its room's list,
    with that flag, "made": True and no subtype or item (the patcher writes those). PickupsError if one is not a room
    entity of the ROM, or is a pickup already."""
    if A is None:
        import aria_doors
        A = aria_doors.Aria()
    made = dict(made or {})
    rows = []
    for (sec, rm), hdr in sorted(A.rooms().items()):
        p, n = A.w(hdr + 0x14), 0
        while p and struct.unpack_from("<h", A.b, p - 0x08000000)[0] != 0x7FFF and n < 300:
            ty, sub = A.b[p - 0x08000000 + 5], A.b[p - 0x08000000 + 6]
            at = {"room": "%02d-%02d" % (sec, rm), "x": struct.unpack_from("<h", A.b, p - 0x08000000)[0],
                  "y": struct.unpack_from("<h", A.b, p - 0x08000000 + 2)[0]}
            if p in made and ty == 4:
                raise PickupsError("entity 0x%08X (%s) is a room pickup already" % (p, at["room"]))
            if ty == 4:
                rows.append(dict(at, subtype=sub, flag=A.h(p + 8), item=A.h(p + 10)))
            elif p in made:
                rows.append(dict(at, subtype=None, flag=made.pop(p), item=None, made=True))
            p += 12
            n += 1
    if made:
        raise PickupsError("entity 0x%08X is no room entity of the castle" % min(made))
    return rows


def was(r):
    return SOULS.get((r["subtype"], r["item"])) or "%s %d" % (KIND[r["subtype"]], r["item"])


def placement(rows):
    """The approved rules applied to the ROM's pickups, in the ROM's order (m7-samus-mode.md 4)."""
    out, energy = [], 0
    for r in rows:
        sec, room = int(r["room"][:2]), r["room"]
        gets = None
        if r["subtype"] in (6, 7, 8):
            gets = MAJORS_AT_CANISTERS[room]
        for (rm, sub), m in MAJORS_ELSEWHERE.items():
            if rm == room and (sub is None or sub == r["subtype"]) and r["subtype"] in (2, 3, 4) and m not in [
                    o["gets"] for o in out]:
                gets = m
        if gets is None:
            if r["subtype"] == 4 and energy < ENERGY_TANKS:
                gets, energy = "Energy Tank", energy + 1
            elif r["subtype"] in (1, 2) and sec >= PB_FROM_AREA:
                gets = "Power Bomb Tank"
            else:
                gets = "Missile Tank"
        out.append({"room": room, "x": r["x"], "y": r["y"], "was": was(r), "gets": gets})
    return out


def seed_path(path=None):
    if isinstance(path, dict):     # R2 lane P: a document the patcher made from a SeedSpec, not a file
        return path.get("name", "a SeedSpec")
    p = path or SEED
    return p if os.path.isabs(p) else os.path.join(projconfig.ROOT, p)


def load(path=None):
    if isinstance(path, dict):     # R2 lane P: a document the patcher made from a SeedSpec (tools/rando/patch/compose.py)
        return path
    with open(seed_path(path), encoding="utf-8") as f:
        return json.load(f)


def resolve(seed, rows, one_pool=False):
    """Seed rows matched to the ROM's pickups: [(rom row, seed row)]. PickupsError unless it is one to one."""
    ups = upgrades(one_pool)
    by_pos = {(r["room"], r["x"], r["y"]): r for r in rows}
    if len(by_pos) != len(rows):
        raise PickupsError("two pickups share a room and position in the ROM")
    out, seen = [], set()
    for s in seed["pickups"]:
        key = (s["room"], int(s["x"]), int(s["y"]))
        if key not in by_pos:
            raise PickupsError("seed row %s %d, %d is not a room pickup of the ROM" % key)
        if key in seen:
            raise PickupsError("seed row %s %d, %d appears twice" % key)
        if s["gets"] is not None and s["gets"] not in ups:      # R2 lane P: None = Aria's own (table 0)
            raise PickupsError("seed row %s %d, %d: unknown item %r%s" % (key + (s["gets"],) + (
                " (an infant Metroid, a security level or the charged swing needs --one-pool)"
                if s["gets"] in dict(METROID, **LEVELS, **SPECIALS) else "",)))
        if s.get("soul") and by_pos[key]["subtype"] not in CANISTERS:
            raise PickupsError("seed row %s %d, %d: \"soul\" is for a soul canister's row" % key)
        seen.add(key)
        out.append((by_pos[key], s))
    missing = sorted(set(by_pos) - seen)
    if missing:
        raise PickupsError("%d room pickups have no seed row (first: %s %d, %d)" % ((len(missing),) + missing[0]))
    return out


def find_tank_tiles(from_):
    """@TankTiles in a MARS-patched Fusion ROM: the pool word after DMA3's source register and before the BG tiles
    UpdateTankAnimation copies into (both are in its pool; tank-majors.s)."""
    w = [struct.unpack_from("<I", from_, a - 0x08000000)[0]
         for a in range(MARS_TANK_ANIM, MARS_TANK_ANIM + MARS_TANK_ANIM_LEN, 4)]
    for i in range(len(w) - 2):
        if w[i] == DMA3_SAD and w[i + 2] == TANK_VRAM and 0x08000000 <= w[i + 1] < 0x08800000:
            return w[i + 1]
    raise PickupsError("MARS's UpdateTankAnimation pool does not name its item graphics: not a MARS base")


def nearest_lut(from_, to_palette=0):
    """For one OBJ palette row only: each colour index of MARS's other palette mapped to the nearest colour of the
    palette the row holds (`to_palette` 0 or 1; index 0 stays transparent). Derived from the ROM's colours at build
    time; never committed."""
    def pal(a):
        return [struct.unpack_from("<H", from_, a - 0x08000000 + 2 * i)[0] for i in range(16)]

    def rgb(c):
        return (c & 31, (c >> 5) & 31, (c >> 10) & 31)
    p0, p1 = pal(COMMON_BG_PAL), pal(ALT_TANK_PAL)
    src, dst = (p1, p0) if to_palette == 0 else (p0, p1)
    lut = [0]
    for i in range(1, 16):
        a = rgb(src[i])
        lut.append(min(range(1, 16), key=lambda j: sum((x - y) ** 2 for x, y in zip(a, rgb(dst[j])))))
    return lut


def _pal(from_, a):
    return [struct.unpack_from("<H", from_, a - 0x08000000 + 2 * i)[0] for i in range(16)]


def _rgb(c):
    return (c & 31, (c >> 5) & 31, (c >> 10) & 31)


def vampire_palette(metroid):
    """The vampire Metroid's 16 colours (GBA 15-bit): the infant Metroid's own (MARS's palette 1, from the ROM) with
    VAMPIRE_COLOURS in their places."""
    return [(lambda c: c[0] | c[1] << 5 | c[2] << 10)(VAMPIRE_COLOURS[i]) if i in VAMPIRE_COLOURS else metroid[i]
            for i in range(16)]


def colour_error(a, b):
    """Distance of two GBA colours in 5-bit RGB units (Euclidean; 0 the same colour, 53.7 black to white)."""
    return sum((x - y) ** 2 for x, y in zip(_rgb(a), _rgb(b))) ** 0.5


def her_row_maps(from_, tiles, one_pool=False):
    """For every MARS upgrade id: the Aria row of hers (2 or 3) whose colours are nearest to the item's own, the map
    of its 16 indices into that row (index 0 stays transparent), and the largest error over the colours its four
    frames use. The row is the one with the smaller largest error (then the smaller mean). Colours read from the ROM
    at build time; never committed."""
    pals = {0: _pal(from_, COMMON_BG_PAL), 1: _pal(from_, ALT_TANK_PAL)}
    rows = [(r, _pal(from_, a)) for r, a in HER_ROWS]
    out = {}
    ups = upgrades(one_pool)
    for u in range(32):
        name = next((n for n, v in ups.items() if v == u), None)
        own = pals[1 if name in PALETTE1 else 0]
        if name == "Vampire Metroid":       # lane V: the Metroid's own palette with our colours (VAMPIRE_COLOURS)
            own = vampire_palette(own)
        gu = GRAPHIC.get(u, u)
        g = from_[tiles - 0x08000000 + 512 * gu:tiles - 0x08000000 + 512 * (gu + 1)] if name else b""
        used = sorted(({b & 15 for b in g} | {b >> 4 for b in g}) - {0}) or list(range(1, 16))
        best = None
        for r, rc in rows:
            lut = [0] + [min(range(1, 16), key=lambda j: colour_error(own[i], rc[j])) for i in range(1, 16)]
            errs = [colour_error(own[i], rc[lut[i]]) for i in used]
            key = (max(errs), sum(errs) / len(errs))
            if best is None or key < best[0]:
                worst = max(used, key=lambda i: colour_error(own[i], rc[lut[i]]))
                best = (key, r, lut, {"from": _rgb(own[worst]), "to": _rgb(rc[lut[worst]])})
        (mx, mean), r, lut, worst = best
        out[u] = {"name": name, "row": r, "lut": lut, "max_error": round(mx, 1), "mean_error": round(mean, 1),
                  "worst": worst}
    return out


def palette1_rooms(pairs):
    """The rooms of the items MARS draws with palette 1, with each one's flag: where the one row holds palette 1 for
    as long as that item has not been taken (the lead's session, 2026-11-15)."""
    return sorted({(int(r["room"][:2]), int(r["room"][3:]), r["flag"]) for r, s in pairs if s["gets"] in PALETTE1})


def asm(seed_file, from_, A=None, one_pool=False):
    """The unit's generated data (tools/build_combined.py --samus-pickups): the table by flag index and MARS's
    addresses. `from_` is the image base's Fusion ROM (a MARS base). A document may list "made": [{"entity": vanilla
    address, "flag": n}], room entities the patcher makes room pickups (rom_pickups made; lane D2, 2026-11-26): their
    rows are matched and written by that flag like the ROM's own."""
    doc = load(seed_file)
    made = {int(str(m["entity"]), 0): int(m["flag"]) for m in doc.get("made", ())}
    rows = rom_pickups(A, made)
    if len({r["flag"] for r in rows}) != len(rows):
        raise PickupsError("two pickups share a collected flag")
    pairs = resolve(doc, rows, one_pool)
    ups = upgrades(one_pool)
    table = [0] * FLAGS
    for r, s in pairs:
        if not 0 < r["flag"] < FLAGS:
            raise PickupsError("flag %d of %s is outside the table" % (r["flag"], r["room"]))
        table[r["flag"]] = (0 if s["gets"] is None else ups[s["gets"]]) | (SOUL_TOO if s.get("soul") else 0)
    tiles = find_tank_tiles(from_)
    maps = her_row_maps(from_, tiles, one_pool)
    p = struct.unpack_from("<I", from_, TANK_INCREMENTS_PTR - 0x08000000)[0]
    if not 0x08000000 <= p < 0x08800000:
        raise PickupsError("MARS's TankIncrementsPointer (0x%08X) holds no ROM address" % TANK_INCREMENTS_PTR)
    src = seed_path(seed_file) if isinstance(seed_file, dict) else os.path.relpath(seed_path(seed_file),
                                                                                    projconfig.ROOT)
    lines = ["@ Generated by tools/samus_pickups.py from %s. Do not edit." % src,
             "@ %d pickups: %s" % (len(pairs), dict(sorted(Counter(s["gets"] or "Aria's own"
                                                                   for _, s in pairs).items()))),
             "    .section .rodata.samus_pickups, \"a\", %progbits",
             "    .global sm_pk_table", "sm_pk_table:          @ by collected-flag index: MARS's upgrade id, 0 = Aria's own;"
             " bit 7: the canister's own soul too"]
    for i in range(0, FLAGS, 16):
        lines.append("    .byte " + ", ".join("%d" % v for v in table[i:i + 16]))
    lines += ["    .global sm_pk_mars", "    .balign 4", "sm_pk_mars:",
              "    .word 0x%08X        @ MARS's item graphics (@TankTiles: 512 bytes an item, 4 frames of 2 x 2 tiles)"
              % tiles,
              "    .word 0x%08X        @ Fusion's CommonBGPalette, row 0: MARS's palette 0" % COMMON_BG_PAL,
              "    .word 0x%08X        @ MARS's own item palette (AltTankPal, tileset 08 row 13): palette 1"
              % ALT_TANK_PAL,
              "    .word 0x%08X        @ MARS's TankIncrementsPointer (the seed's tank figures)" % TANK_INCREMENTS_PTR,
              "    .global sm_pk_lut", "sm_pk_lut:            @ one row only: palette 1 -> nearest of palette 0, then 0 -> 1",
              "    .byte " + ", ".join("%d" % v for v in nearest_lut(from_, 0)),
              "    .byte " + ", ".join("%d" % v for v in nearest_lut(from_, 1)),
              "    .global sm_pk_pal1", "sm_pk_pal1:           @ by MARS upgrade id: 1 = drawn with palette 1",
              "    .byte " + ", ".join("1" if any(ups.get(n) == u for n in PALETTE1) else "0" for u in range(32)),
              "    .global sm_pk_rows", "sm_pk_rows:           @ by MARS upgrade id: her common-sheet row it is drawn in",
              "    .byte " + ", ".join("%d" % maps[u]["row"] for u in range(32)),
              "    .global sm_pk_luts", "sm_pk_luts:           @ by MARS upgrade id: its 16 colour indices in that row"]
    lines += ["    .byte " + ", ".join("%d" % v for v in maps[u]["lut"]) for u in range(32)]
    if one_pool:     # lane V: the vampire Metroid's exact colours, for its own row in 09-00 (pickups.c vamp_row); here,
        #              before the rooms' list, whose length differs from seed to seed, so its label never moves
        lines += ["    .global sm_pk_vampire_pal", "    .balign 4",
                  "sm_pk_vampire_pal:    @ the vampire Metroid's 16 colours: MARS's palette 1 with VAMPIRE_COLOURS",
                  "    .hword " + ", ".join("0x%04X" % c for c in vampire_palette(_pal(from_, ALT_TANK_PAL)))]
    lines += ["    .global sm_pk_pal1_rooms", "    .balign 4",
              "sm_pk_pal1_rooms:     @ count, then sector, room, u16 flag: the rooms where the one row holds palette 1"]
    p1 = palette1_rooms(pairs)
    lines += ["    .word %d" % len(p1)] + ["    .byte %d, %d\n    .hword %d" % e for e in p1]
    errors = {maps[u]["name"]: {"row": maps[u]["row"], "max": maps[u]["max_error"], "mean": maps[u]["mean_error"],
                                "worst": maps[u]["worst"]}
              for u in sorted({ups[s_["gets"]] for _, s_ in pairs if s_["gets"] is not None})}
    return "\n".join(lines) + "\n", {"pickups": len(pairs), "tank_tiles": "0x%08X" % tiles,
                                    "tank_increments": "0x%08X" % p, "colour_error": errors}


def table_md(seed):
    out = ["| Room | Area | x, y | Was | Becomes |", "|---|---|---|---|---|"]
    for s in seed["pickups"]:
        g = s["gets"]
        out.append("| %s | %s | %d, %d | %s | %s |" % (s["room"], AREA[int(s["room"][:2])], s["x"], s["y"], s["was"],
                                                      g if "Tank" in g else "**%s**" % g))
    return "\n".join(out)


def main(argv):
    if not argv or argv[0] not in ("gen", "check", "table"):
        print(__doc__)
        return 2
    if argv[0] == "gen":
        out = seed_path(argv[1] if len(argv) > 1 else None)
        seed = {"comment": "The Samus playtest mode's pickups (docs/design/m7-samus-pickups.md): what each castle room "
                           "pickup becomes while Samus is the hero, in the mode's image only (build_combined.py "
                           "--samus-pickups). The placement table the lead approved on 2026-11-15 "
                           "(docs/design/m7-samus-mode.md section 4), written out by `python3 tools/samus_pickups.py "
                           "gen` from its rules; edit `gets` freely (an item of UPGRADES in tools/samus_pickups.py), "
                           "then `python3 tools/samus_pickups.py check`. Rows are found by room and position; the "
                           "build reads each one's collected flag from the ROM. `was` is only a note.",
                "name": "samus-mode", "pickups": placement(rom_pickups())}
        with open(out, "w", encoding="utf-8") as f:
            f.write(json.dumps(seed, indent=1) + "\n")
        print("wrote", os.path.relpath(out, projconfig.ROOT), len(seed["pickups"]), "pickups")
        return 0
    seed = load(argv[1] if len(argv) > 1 else None)
    if argv[0] == "table":
        print(table_md(seed))
        return 0
    try:
        pairs = resolve(seed, rom_pickups())
    except PickupsError as e:
        print("samus pickups: %s" % e)
        return 1
    c = Counter(s["gets"] if "Tank" in s["gets"] else "upgrades" for _, s in pairs)
    ups = Counter(s["gets"] for _, s in pairs if "Tank" not in s["gets"])
    twice = sorted(u for u, n in ups.items() if n > 1)
    print("samus pickups ok: %d rows, one per room pickup; %s; %d distinct upgrades%s"
          % (len(pairs), dict(sorted(c.items())), len(ups), (" (twice: %s)" % ", ".join(twice)) if twice else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
