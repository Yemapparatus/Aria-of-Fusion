#!/usr/bin/env python3
"""The Soma playtest mode's placement (docs/design/m8-soma-mode.md 3 and 18, docs/design/m8-soma-pickups.md): what
each station item spot gives Soma.

    python3 tools/soma_pickups.py gen [SEED] [--draw N]   # write the seed file (default seeds/soma-pickups.json)
                                                 # from the approved rules and the lead's moves; N (default 0, the
                                                 # playtest seed's) is the draw for the very rare Chaos Ring
    python3 tools/soma_pickups.py check [SEED]   # the seed against the user's ROMs: every spot once, every name one of
                                                 # Aria's own, every soul given exactly once
    python3 tools/soma_pickups.py table [OUT]    # the approved table from the seed (default build/soma-mode/placement.md)

The rules (approved 2026-11-17): the station's spots (MARS's location list, read from the patcher clone named by
MARS_PATCHER at run time; nothing of it is copied) in vanilla Fusion's order -- the ability spots in MARS's list order
(the story's), the others by the sector's first visit in vanilla (Main Deck, Sectors 1, 2, 4, 3, 6, 5), then by room --
and the castle's own room pickups (tools/samus_pickups.py rom_pickups, the user's Aria ROM) in vanilla Aria's order
(the castle's areas in DSVEdit's order, then by room), dealt as follows:
- the 17 ability spots: section 3.1's souls, three weapons (the castle's first, middle and last weapon pickups) and
  one soul canister;
- the 20 Energy Tank spots: healing items (the castle's HP items, then MP items);
- the other 86 (Missile and Power Bomb Tank spots, MARS's two metroid spots and its three event spots): the castle's
  other weapons, its armour and accessories and its other consumables (not the castle maps), with soul canisters
  spread evenly among them;
- the canisters (those 24 and the Sector 4 data room's) share every soul not given otherwise, four or five each, in
  index order (ASSUMED to follow the enemies' order in the castle).
Then the lead's two moves (00-lead-directives.md, 2026-11-17, evening: "Place Double Jump in the Quarantine Bay, and
place Giant Bat at Zazabi"): Malphas at the Quarantine Bay's item spot (Main Deck room 71, mf location_text.c; see
m8-soma-pickups.md 1), the Giant Bat at Zazabi's spot, and what the Quarantine Bay's spot held at the Wave Core-X's
spot, which the Giant Bat left. No other row moves.
Then the lead's decision of 2026-11-18 ("Grave keeper won't be a pickup, soma will start with it by default"):
Grave Keeper leaves the canisters (the first canister takes the next soul in the order, no other row moving) and is
the seed's `start`: what a new Soma of the mode owns from New (m8-soma-pickups.md 18).
Then the lead's decision of 2026-11-19 ("Award Catoblepas and Cockatrice souls as the ice missile equivalent";
"Yes, all three"): the Ice Missiles' spot (Sector 5 data room 1) gives Undine, Catoblepas and Cockatrice, and the two
leave their canisters (Sector 2 rooms 25 and 50), no other row moving (m8-soma-mode.md 61). And the lead's decision of
the same day ("Wide Core-X, with Hrunting"): Mandragora leaves Sector 5 data room 2, which MARS never gives (its data
rooms pick their one download by the area, and ARCData2 is listed only under area 7, which no room of play uses:
mars-fusion-asm src/nonlinear/data-rooms.s, read), for the Wide Core-X with Hrunting; that spot keeps its row and
gives nothing, and `check` refuses anything there.
Then the lead's decision of 2026-11-20 (variant B1, lane C): the Charge Core-X's spot gives the charged swing (kind
`special`) in place of Vjaya. And the lead's of the same day ("Start Soma with Kicker Skeleton for now so I can
experiment with the movement"): Kicker Skeleton leaves its canister (Sector 4 room 15), which keeps its other three
souls, no other row moving, and joins Grave Keeper in `start` (m8-soma-pickups.md 38).
Then the lead's note of 2026-11-21 ("Add the Hard Mode and Boss Rush items and Chaos Ring to the 100% file and to the
rando pool. The Chaos Ring should be very rare"; m8-soma-pickups.md 50): the pool also holds the things Aria gives only
in its Hard Mode (its type-5 room entities), as Boss Rush prizes (its table of three) and the Chaos Ring (its one
type-6 entity, the all-souls pickup), read from the user's Aria ROM (extra_things). They take, in that order (the Hard
Mode things by castle room, the Boss Rush prizes slowest first, the Chaos Ring last), the spots of the pool's surplus
restoratives: the nine MP items left over after the Energy Tank spots' twenty healing items, in the pool's order. The
pool keeps its size, so the canisters and every other row stay as they were. The Chaos Ring is drawn into a seed with
chance CHAOS_RING_CHANCE (one in 32) by the draw N; not drawn, its spot keeps its MP item. The playtest seed's draw (0)
does not draw it.

The seed names spots by area, room and (for a tank spot) its block, and things by kind and Aria's own name; the build
(tools/build_combined.py --soma-pickups SEED) finds each tank spot in the base's own minor-location table (MARS's
item code, read from the ROM at build time) and each name in Aria's string table, so no ROM byte is in the seed.
"""
import json
import os
import random
import struct
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projconfig  # noqa: E402
import samus_pickups  # noqa: E402

SEED = os.path.join("seeds", "soma-pickups.json")
SECTORS = ["Main Deck", "Sector 1", "Sector 2", "Sector 3", "Sector 4", "Sector 5", "Sector 6"]
VISIT = {0: 0, 1: 1, 2: 2, 4: 3, 3: 4, 6: 5, 5: 6}            # vanilla Fusion's first visits
STRINGS = 0x08506B38                                          # Aria's English string table

# The kinds of thing, as the seed names them: Aria's first name string, how many, the first index used, and the
# kind's number in the unit's table (src/soma/pickups.c). The index is the one Aria's player block counts by: item,
# weapon and armour counts at +0x38, +0x58, +0x93 (armour and accessories one list); the souls' owned nibbles at
# +0xC0 (red), +0xF8 (blue, index 0 unused), +0x112 (yellow), +0x136 (ability). Name strings: DSVEdit's text ranges
# (m8-soma-mode.md 13-15, 21, 22; read in the image).
KINDS = {"item": (0x5B, 32, 0, 1), "weapon": (0x7B, 59, 0, 2), "armor": (0xB6, 45, 0, 3),
         "red soul": (0xE3, 55, 0, 4), "blue soul": (0x11A, 25, 1, 5), "yellow soul": (0x133, 35, 0, 6),
         "ability soul": (0x156, 6, 0, 7), "special": (None, 1, 0, 8)}
# Lane C, round 6 (docs/design/m13-charged-swing.md): things of the station's own with no Aria name, unit kind 8, by
# index: (name, description). 0 the charged swing (B1: the Charge Core-X's spot), a bit of his record's status byte +8
# (src/soma/charge.c soma_chg_give). The unit's text is the same (src/soma/pickups.c thing_text).
# Lane D, 2026-11-22 (the lead: "The charged attack box should probably mention about how it only works on the
# station"): the description's last sentence (two rows in the box's small font, measured).
SPECIAL = {0: ("Charged Swing", "Hold B to charge; let go to strike as a charged beam. Works only on the station")}
SOUL_KINDS = ("red soul", "blue soul", "yellow soul", "ability soul")

# The 17 ability spots by the Samus upgrade Fusion has there (MARS's list order is the story's): what Soma gets
# (m8-soma-mode.md 3.1, with the lead's two moves), and the spot's name in our words.
MAJOR = {"MISSILES": ("Main Deck data room", ("red soul", 31)), "MORPH_BALL": ("Arachnus", ("ability soul", 1)),
         "CHARGE_BEAM": ("Charge Core-X", ("special", 0)), "BOMBS": ("Sector 2 data room", ("blue soul", 4)),
         "HI_JUMP": ("Zazabi", ("blue soul", 2)), "SPEED_BOOSTER": ("Serris", ("blue soul", 3)),
         "SUPER_MISSILES": ("Sector 3 data room", ("blue soul", 1)), "VARIA_SUIT": ("Mega Core-X", ("ability soul", 5)),
         "ICE_MISSILES": ("Sector 5 data room 1", ("yellow soul", 0)), "WIDE_BEAM": ("Wide Core-X", ("weapon", 1)),
         "POWER_BOMBS": ("Sector 5 data room 2", ("red soul", 37)), "SPACE_JUMP": ("Yakuza", ("ability soul", 4)),
         "PLASMA_BEAM": ("Nettori", ("weapon", 2)), "GRAVITY_SUIT": ("Nightmare", ("yellow soul", 1)),
         "DIFFUSION_MISSILES": ("Sector 4 data room", ("canister",)), "WAVE_BEAM": ("Wave Core-X", ("moved",)),
         "SCREW_ATTACK": ("Ridley", ("blue soul", 6))}
EVENTS = {"INFANT_METROID": "Infant Metroid"}
EVENT_SPOTS = {(0, 54): "Auxiliary power", (0, 69): "Animals", (3, 25): "Boiler"}
FUSION_NAMES = {"MISSILE_TANK": "Missile Tank", "POWER_BOMB_TANK": "Power Bomb Tank", "ENERGY_TANK": "Energy Tank",
                "INFANT_METROID": "Infant Metroid"}
# Souls placed at ability spots before the moves (Malphas, ability 2, was Zazabi's) and the new game's own (red 0, the
# Winged Skeleton): the canisters share every other soul.
PLACED = {("red soul", 31), ("ability soul", 1), ("blue soul", 4), ("ability soul", 2), ("blue soul", 3),
          ("blue soul", 1), ("ability soul", 5), ("yellow soul", 0), ("red soul", 37), ("ability soul", 4),
          ("yellow soul", 1), ("blue soul", 2), ("blue soul", 6), ("red soul", 0)}
QUARANTINE_BAY = (0, 71)       # mf location_text.c: Main Deck room 71 shows LT_QUARANTINE_BAY (rooms from 0)
MALPHAS = ("ability soul", 2)
GRAVE_KEEPER = ("ability soul", 0)   # the back-dash's soul (DSVEdit's ability range: 0x156 + 0, "Grave Keeper")
MANDRAGORA = ("red soul", 37)
NEVER_GIVEN = "Sector 5 data room 2"      # MARS's ARCData2: never downloaded in play (the lead, 2026-11-19)
ICE_SOULS = (("blue soul", 9), ("red soul", 21))   # Catoblepas, Cockatrice (0x11A + 9, 0xE3 + 21): the Ice Missiles'
KICKER_SKELETON = ("ability soul", 3)   # the dive kick's soul (0x156 + 3, "Kicker Skeleton")
# A new Soma of the mode owns these from New: Grave Keeper (the lead, 2026-11-18) and, "for now", Kicker Skeleton (the
# lead, 2026-11-20: "Start Soma with Kicker Skeleton for now so I can experiment with the movement").
START = [GRAVE_KEEPER, KICKER_SKELETON]
# Where Aria's player block keeps a soul kind's owned nibbles (one per soul, soul 0 low) and the ability souls' switch
START_AT = {"red soul": 0xC0, "blue soul": 0xF8, "yellow soul": 0x112, "ability soul": 0x136}
ABILITY_ON = 0x13A
HP_ITEMS = {"Potion", "High Potion", "Super Potion", "Melon", "Tasty Meat", "Pudding"}
MP_ITEMS = {"Mana Prism", "Mind Up", "High Mind Up"}
# Round 6's third batch (the lead, 2026-11-21; m8-soma-pickups.md 50): what Aria gives only in its Hard Mode, as Boss
# Rush prizes, and the Chaos Ring. Room entities of type 5 (DSVEdit's "Hard mode pickup": cvaos Load_Entity loads one
# only with the hard-mode nibble of 0x020000A1 set, diamondsoul aos-kb.md 9) and type 6 (DSVEdit's all-souls pickup:
# the Chaos Ring's, room 11-00); the Boss Rush prizes are three records of (the clear time in frames, Aria's global item
# id) at 0x08526390 (cvaos code_08050A3C.s 0x08051138-0x0805118A, read: the first prize whose time the clear beats and
# which he does not own yet, else item id 1, a Potion). None of them is a room pickup (type 4) or an enemy's drop
# (Aria's enemy table, 0x080E9644 +8 and +0xA, read 2026-11-21).
HARD_MODE_PICKUP, ALL_SOULS_PICKUP = 5, 6
BOSS_RUSH = 0x08526390
BOSS_RUSH_PRIZES = 3
CHAOS_RING = ("armor", 0x2C)            # Aria's armour list 44, the accessory byte 0x2C (MP at its maximum every frame)
# "Very rare": a seed holds it with this chance (Reading, for the lead to change: one seed in 32). Its full MP every
# frame makes every soul free, so it is left out of most seeds; the go-mode save gives it for trying.
CHAOS_RING_CHANCE = 1 / 32

# MARS's major locations by their number (MARS's MajorLocation enum, inc/enums.inc, read 2026-11-17: the number
# ObtainMajorLocation takes, from the data rooms, the bosses' Core-X and the story's consoles), as the seed names each
# spot: (area, room, spot). None: a security level, an event that stays MARS's own.
MAJOR_IDS = [(0, 39, "Main Deck data room"), (0, 38, "Arachnus"), (1, 40, "Charge Core-X"), None,
             (2, 8, "Sector 2 data room"), (2, 18, "Zazabi"), (4, 42, "Serris"), None,
             (3, 21, "Sector 3 data room"), (6, 13, "Mega Core-X"), None, (5, 5, "Sector 5 data room 1"),
             (3, 25, "Wide Core-X"), (5, 5, "Sector 5 data room 2"), (0, 86, "Yakuza"), (2, 22, "Nettori"),
             (5, 20, "Nightmare"), None, (4, 4, "Sector 4 data room"), (6, 16, "Wave Core-X"), (1, 27, "Ridley"),
             (3, 25, "Boiler"), (0, 69, "Animals"), (0, 54, "Auxiliary power")]

# MARS addresses (the Fusion half of a MARS-based image is not relocated): ReservedPatcherAddrs (src/main.s) holds
# MinorLocationTablePointer, then MinorLocationsPointer; a minor location is 16 bytes: area, room, index in the room,
# block x, block y, upgrade, sprite, message, jingle (inc/structs.inc). Read 2026-11-17.
MINOR_LOCATIONS_PTR = 0x087FF004
MINOR_SIZE = 16


class PickupsError(RuntimeError):
    pass


FIRST_ACCESSORY = 0x19                  # Aria's armour list: 0-0x18 armour, accessories from 0x19 (src/soma/menu.c EQ_*)
WORDS = {"item": "Item", "weapon": "Weapon", "armor": "Armor", "red soul": "Red soul", "blue soul": "Blue soul",
         "yellow soul": "Yellow soul", "ability soul": "Ability soul", "special": "Ability"}


def kind_word(kind, n):
    """The word the Soma unit's box writes under one thing's name (src/soma/pickups.c message)."""
    return "Accessory" if kind == "armor" and n >= FIRST_ACCESSORY else WORDS[kind]


# Round 4 (docs/design/m8-soma-pickups.md 23): the pickup box's pages as the Soma unit lays them out (src/soma/pickups.c
# message, desc_lines, fit), from Aria's own strings and Fusion's own glyph widths, for the checks to compare the
# unit's text with. Aria's description of a thing is string DESC[kind] + index (cvaos sub_08047330 for the souls, the
# menu's ids for the rest); the lead's own texts (src/soma/texts.c) take a description's place.
DESC = {"item": 0x15C, "weapon": 0x17C, "armor": 0x1B7, "red soul": 0x1E4, "blue soul": 0x21B, "yellow soul": 0x234,
        "ability soul": 0x257}
# (Hippogryph's "lid-jump", Aria's own, was made "mid-jump" in round 6's playtest batch and is Aria's own again: the
# lead, 2026-11-21, "In that case leave it"; m8-soma-pickups.md 49.)
OVERRIDES = {0x257 + 5: b"Resist the effects of\x06cold and heat\x06"}   # the lead, 2026-11-19: Galamoth's text
BOX_W = 224                                     # MARS's patcher's MAX_LINE_WIDTH: 28 tiles a line
CHAR_WIDTH_FN = 0x08079118                      # Fusion's TextGetCharacterWidth: its literal pool holds the table's
                                                # size (+0x14) and address (+0x18)


def char_widths(fusion):
    """Fusion's glyph widths by character code, read from a Fusion ROM or image (vanilla or MARS: the same place)."""
    n, tab = struct.unpack_from("<II", fusion, CHAR_WIDTH_FN - 0x08000000 + 0x14)
    return fusion[tab - 0x08000000:tab - 0x08000000 + n]


def fcode(c):
    if c == "\n":
        c = " "
    o = ord(c)
    if 0x20 <= o < 0x40:
        return o + 0x20
    if "A" <= c <= "Z":
        return o + 0x40
    if "a" <= c <= "z":
        return o + 0x60
    return None


def text_width(widths, s):
    return sum(widths[c] if c < len(widths) else 10 for c in (fcode(ch) for ch in s) if c)


def thing_desc(rom, kind, n):
    """A thing's description as the unit reads it: the override or Aria's string, its control codes as the station's
    keys, Aria's line breaks as '\\n', spaces collapsed."""
    if kind == "special":
        return SPECIAL[n][1]                                     # lane C: the unit's own words (pickups.c)
    i = DESC[kind] + n
    raw = OVERRIDES.get(i)
    if raw is None:
        p = struct.unpack_from("<I", rom, STRINGS - 0x08000000 + 4 * i)[0] - 0x08000000
        raw = rom[p:p + 200]
        if raw[:1] == b"\x01":
            raw = raw[2:]
    out = ""
    for c in raw:
        if c in (0, 0x0A):
            break
        if c in (0x06, 0x20):
            if out and out[-1] == " " and c == 0x06:
                out = out[:-1] + "\n"
            elif out and out[-1] not in " \n":
                out += "\n" if c == 0x06 else " "
        elif 0x0B <= c <= 0x0E:
            out += "BALR"[c - 0x0B]
        elif c == 0x0F:
            out += "Up"
        elif c == 0x10:
            out += "Down"
        elif 0x20 <= c < 0x7F:
            out += chr(c)
        if len(out) >= 96:
            break
    return out.rstrip(" \n")


def _fit(widths, s, at, hard):
    n, end, j = len(s), at, at
    while j < n:
        k = j
        while k < n and s[k] not in " \n":
            k += 1
        if text_width(widths, s[at:k]) > BOX_W:
            break
        end, j = k, k + 1
        if hard and k < n and s[k] == "\n" and (at == 0 or s[at - 1] == "\n"):
            break
    if end == at:
        while end < n and text_width(widths, s[at:end + 1]) <= BOX_W:
            end += 1
    return end - at


def desc_lines(widths, d):
    """A description wrapped into the box's lines (the unit's desc_lines)."""
    hard, at, out = text_width(widths, d) > BOX_W, 0, []
    while at < len(d):
        k = _fit(widths, d, at, hard)
        out.append(d[at:at + k].replace("\n", " "))
        at += k + (1 if at + k < len(d) else 0)
    return out


# Round 5 (m8-soma-pickups.md 36): text that Fusion's font would spread over a second page, or a canister's names it
# would count (" +N"), is drawn in Aria's small font (the unit's small_line): VANILLA Aria addresses, read from the ROM.
SMALL_FONT = 0x08509876                         # 10 bytes a glyph, 8 rows of 1 bit a pixel, character - 0x20
SMALL_WIDTHS = 0x080E2EC0                       # 4 bytes a glyph: +0 bits dropped on the left, +1 width (the advance)


def small_width(rom, s):
    return sum(rom[SMALL_WIDTHS - 0x08000000 + 4 * (ord(c) - 0x20) + 1] for c in s.replace("\n", " ")
               if 0x20 <= ord(c) < 0x7F)


def small_rows(rom, s, most):
    """s word-wrapped into rows of the box's width in the small font (the unit's srows); None when more than most."""
    words, rows, cur = s.replace("\n", " ").split(), [], ""
    for w in words:
        t = cur + " " + w if cur else w
        if not cur or small_width(rom, t) <= BOX_W:
            if not cur and small_width(rom, w) > BOX_W:          # one word too long for a row: cut
                while w:
                    k = len(w)
                    while k > 1 and small_width(rom, w[:k]) > BOX_W:
                        k -= 1
                    rows.append(w[:k])
                    w = w[k:]
                continue
            cur = t
        else:
            rows.append(cur)
            cur = w
    if cur:
        rows.append(cur)
    return rows if len(rows) <= most else None


def small_lines(rom, page):
    """The small rows of a page the box draws small (box_small): {line (1, 2): its rows}."""
    kind, lines = page
    if kind == 1:
        return {1: None, 2: small_rows(rom, lines[1], 2)}
    # round 6's playtest batch (m8-soma-pickups.md 46): a canister's names line by line (each its own half of them),
    # not wrapped from line 1 on (which filled line 1 and left line 2 empty: "bad text", the lead)
    return {1: small_rows(rom, lines[0], 2), 2: small_rows(rom, lines[1], 2)}


def small_pixels(rom, rows):
    """One line's 224 x 16 pixels (colour indices) as the unit draws its small rows: the fill 15, the shadows (3) one
    pixel right and down of each glyph pixel where the fill is, then the glyphs (2); one row in the line's middle."""
    px = [[15] * BOX_W for _ in range(16)]
    ys = [4] if len(rows) == 1 else [0, 8][:len(rows)]
    for pas in (0, 1):
        for y0, row in zip(ys, rows):
            x = (BOX_W - small_width(rom, row)) // 2
            for ch in row:
                g = ord(ch) - 0x20
                if not 0 <= g < 0x5F:
                    continue
                sh, w = rom[SMALL_WIDTHS - 0x08000000 + 4 * g], rom[SMALL_WIDTHS - 0x08000000 + 4 * g + 1]
                for r in range(8):
                    bits = rom[SMALL_FONT - 0x08000000 + 10 * g + r] << sh
                    for c in range(w):
                        if bits & (0x80 >> c):
                            if pas:
                                if x + c < BOX_W and y0 + r < 16:
                                    px[y0 + r][x + c] = 2
                            elif x + c + 1 < BOX_W and y0 + r + 1 < 16 and px[y0 + r + 1][x + c + 1] == 15:
                                px[y0 + r + 1][x + c + 1] = 3
                x += w
    return px


def box_small(rom, widths, things, names_of=None):
    """(kind, lines) when the unit draws this box small (1: the description; 2: a canister's names), else None."""
    names_of = names_of or names(rom)
    if len(things) == 1:
        kind, n = things[0]
        d = thing_desc(rom, kind, n)
        if len(desc_lines(widths, d)) > 1 and small_rows(rom, d, 2) is not None:
            return 1, [names_of[kind][n], d.replace("\n", " ")]
        return None
    nm = [names_of[k][n] for k, n in things]
    if " +" not in "".join(_box_names(widths, nm)) or small_rows(rom, ", ".join(nm), 4) is None:
        return None
    cut = (len(nm) + 1) // 2
    return 2, [", ".join(nm[:cut]), ", ".join(nm[cut:])]


def box_pages(rom, widths, things, names_of=None):
    """The box's pages, two lines each, for the things a spot gives: one thing its name and its description's lines,
    the description's first on the first page; several the names over both lines, about even, the rest counted.
    Round 5: one page when the unit draws it small (box_small): the name and the whole description, or every name."""
    names_of = names_of or names(rom)
    small = box_small(rom, widths, things, names_of) if rom is not None else None    # (no ROM: no small font)
    if small:
        return [small[1]]
    if len(things) == 1:
        kind, n = things[0]
        lines = [names_of[kind][n]] + desc_lines(widths, thing_desc(rom, kind, n))
        lines += [""] * (len(lines) % 2)
        return [lines[i:i + 2] for i in range(0, len(lines), 2)]
    return [_box_names(widths, [names_of[k][n] for k, n in things])]


def _box_names(widths, nm):
    """A canister's names over the box's two lines in Fusion's font, about even, the rest counted (" +N")."""
    sep = text_width(widths, ", ")
    half = (sum(text_width(widths, x) for x in nm) + sep * (len(nm) - 1)) // 2
    while True:                                 # even first; when that leaves a name out, the first line full
        lines, k = [], 0
        for line in range(2):
            if k >= len(nm):
                break
            cur = ""
            while k < len(nm):
                more = line and k + 1 < len(nm)
                w = text_width(widths, cur)
                if cur and (w + sep + text_width(widths, nm[k]) + (text_width(widths, " +9") if more else 0) > BOX_W
                            or (not line and w + sep + text_width(widths, nm[k]) // 2 > half)):
                    break
                cur = (cur + ", " if cur else "") + nm[k]
                k += 1
            if line and k < len(nm):
                cur += " +%d" % (len(nm) - k)
            lines.append(cur)
        if k == len(nm) or half == 0xFFFF:
            return (lines + [""])[:2]
        half = 0xFFFF


def aria_rom():
    return open(projconfig.path(projconfig.load(), "ARIA_ROM"), "rb").read()


def string(rom, i, base=0x08000000):
    p = struct.unpack_from("<I", rom, STRINGS - base + 4 * i)[0] - base
    q = rom[p:p + 40]
    if q[:1] == b"\x01":
        q = q[2:]
    end = min([k for k in (q.find(b"\x06"), q.find(b"\x0a")) if k >= 0] or [len(q)])
    return q[:end].decode("latin1")


def names(rom):
    """{kind: {index: Aria's name}} for every index a thing of that kind can have."""
    out = {k: {i: string(rom, b + i) for i in range(first, n)} for k, (b, n, first, _) in KINDS.items() if b is not None}
    out["special"] = {i: v[0] for i, v in SPECIAL.items()}     # lane C: no Aria string
    return out


def locations():
    path = os.path.join(projconfig.path(projconfig.load(), "MARS_PATCHER"), "src", "mars_patcher", "mf", "data",
                        "locations.json")
    return json.load(open(path))


def global_thing(i):
    """Aria's global item id as (kind, index): cvaos sub_08044F24 and sub_08044F50 (read): 1-32 items, 33-91 weapons,
    92-136 armour and accessories (0 nothing)."""
    if not 1 <= i <= 0x88:
        raise PickupsError("no thing has Aria's global item id %d" % i)
    i -= 1
    return ("item", i) if i <= 0x1F else ("weapon", i - 0x20) if i <= 0x5A else ("armor", i - 0x5B)


def castle_entities(types, A=None):
    """Every room entity of the castle whose type is one of types, from the user's Aria ROM (as samus_pickups
    rom_pickups reads the type-4 pickups): room, x, y, type, subtype, item."""
    if A is None:
        import aria_doors
        A = aria_doors.Aria()
    rows = []
    for (sec, rm), hdr in sorted(A.rooms().items()):
        p, n = A.w(hdr + 0x14), 0
        while p and struct.unpack_from("<h", A.b, p - 0x08000000)[0] != 0x7FFF and n < 300:
            o = p - 0x08000000
            if A.b[o + 5] in types:
                rows.append({"room": "%02d-%02d" % (sec, rm), "x": struct.unpack_from("<h", A.b, o)[0],
                             "y": struct.unpack_from("<h", A.b, o + 2)[0], "type": A.b[o + 5],
                             "subtype": A.b[o + 6], "item": A.h(p + 10)})
            p += 12
            n += 1
    return rows


def boss_rush_prizes(rom):
    """Aria's Boss Rush prizes: [(the clear time it wants, in frames; (kind, index))], in the table's order."""
    o = BOSS_RUSH - 0x08000000
    return [(f, global_thing(i)) for f, i in struct.iter_unpack("<II", rom[o:o + 8 * BOSS_RUSH_PRIZES])]


def extra_things(A=None):
    """The pool's additions of the lead's note of 2026-11-21, in the order they take their spots: the Hard Mode
    pickups by castle room, the Boss Rush prizes slowest first, the Chaos Ring last. [(thing, where Aria gives it)]."""
    if A is None:
        import aria_doors
        A = aria_doors.Aria()
    kind = {2: "item", 3: "weapon", 4: "armor"}
    ents = castle_entities((HARD_MODE_PICKUP, ALL_SOULS_PICKUP), A)
    if any(e["subtype"] not in kind for e in ents):
        raise PickupsError("a Hard Mode or all-souls pickup that is no item, weapon or armour: %r" % ents)
    out = [((kind[e["subtype"]], e["item"]), "hard mode, castle room %s" % e["room"])
           for e in ents if e["type"] == HARD_MODE_PICKUP]
    out += [(th, "boss rush under %d:%02d" % (f // 3600, f // 60 % 60))
            for f, th in sorted(boss_rush_prizes(A.b), key=lambda p: -p[0])]
    chaos = [e for e in ents if e["type"] == ALL_SOULS_PICKUP]
    if [(kind[e["subtype"]], e["item"]) for e in chaos] != [CHAOS_RING]:
        raise PickupsError("the all-souls pickup is not the Chaos Ring alone: %r" % chaos)
    out.append((CHAOS_RING, "all souls, castle room %s" % chaos[0]["room"]))
    return out


def chaos_drawn(draw):
    """Whether a seed made with draw N holds the Chaos Ring (chance CHAOS_RING_CHANCE; None: never)."""
    return draw is not None and random.Random(draw).random() < CHAOS_RING_CHANCE


def extras_in(out, rows, things, chaos):
    """The lead's note of 2026-11-21: the additions (extra_things: [(thing, where)], the Chaos Ring last) take, in
    their order, the rows `rows` (indexes into out: the pool's surplus restoratives, in the pool's order), each of which
    gives one item; the Chaos Ring only when drawn (chaos), else its row keeps its item. No other row changes."""
    take = [th for th, _ in things if th != CHAOS_RING] + ([CHAOS_RING] if chaos else [])
    if len(rows) < len(take):
        raise PickupsError("%d additions for %d surplus spots" % (len(take), len(rows)))
    for i, th in zip(rows, take):
        g = out[i]["gets"]
        if not (isinstance(g, list) and len(g) == 1 and g[0][0] == "item"):
            raise PickupsError("row %d gives %r, not one item" % (i, g))
        out[i]["gets"] = [th]
    return take


def placement(grave_keeper_out=True, ice_souls=True, kicker_start=True, extras=True, draw=0):
    """The approved table: a list of spots in the table's order, each {area, room, x, y (tank spots), spot (ability
    and event spots), fusion, gets: [(kind, index)]}. grave_keeper_out=False: the table as before the lead's note of
    2026-11-18 (Grave Keeper in the first canister; the soma-pickups-playtest check's mutation `gk`). ice_souls=False:
    as before the lead's decision of 2026-11-19 (Catoblepas and Cockatrice in their canisters; the soma-stone check's
    mutation `place`). kicker_start=False: as before the lead's decision of 2026-11-20 (Kicker Skeleton in Sector 4 room
    15's canister; with seed_doc(start=[GRAVE_KEEPER]) the soma-pickups-playtest check's mutation `kick`).
    extras=False: as before the lead's note of 2026-11-21 (no Hard Mode or Boss Rush thing, no Chaos Ring); draw: the
    Chaos Ring's draw (chaos_drawn; 0 the playtest seed's)."""
    rom = aria_rom()
    loc = locations()
    rows = samus_pickups.rom_pickups()
    castle = sorted(rows, key=lambda r: (int(r["room"][:2]), int(r["room"][3:]), r["x"], r["y"]))
    nm = names(rom)
    thing = lambda r: ({2: "item", 3: "weapon", 4: "armor"}[r["subtype"]], r["item"])  # noqa: E731
    weapons = [r for r in castle if r["subtype"] == 3]
    gear = [r for r in castle if r["subtype"] == 4]
    cons = [r for r in castle if r["subtype"] == 2 and not nm["item"][r["item"]].startswith("CASTLE MAP")]
    heal = [r for r in cons if nm["item"][r["item"]] in HP_ITEMS] + [r for r in cons if nm["item"][r["item"]] in MP_ITEMS]
    heal = heal[:20]
    other_cons = [r for r in cons if r not in heal]
    major_weapons = [weapons[0], weapons[len(weapons) // 2], weapons[-1]]
    rest_weapons = [w for w in weapons if w not in major_weapons]
    order = {k: list(range(KINDS[k][2], KINDS[k][1])) for k in SOUL_KINDS}
    souls = [(k, n) for k in SOUL_KINDS for n in order[k] if (k, n) not in PLACED]
    souls.sort(key=lambda kn: (order[kn[0]].index(kn[1]) / len(order[kn[0]]), kn[0]))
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

    def spot(m):
        s = {"area": m["area"], "room": m["room"]}
        if "block_x" in m:
            s.update(x=m["block_x"], y=m["block_y"])
        else:
            s["spot"] = MAJOR[m["original"]][0] if m["original"] in MAJOR else EVENT_SPOTS[(m["area"], m["room"])]
        s["fusion"] = FUSION_NAMES.get(m["original"]) or m["original"].replace("_", " ").title()
        return s
    out = []
    for m in ability_spots:
        g = MAJOR[m["original"]][1]
        gets = ([thing(major_weapons[g[1]])] if g[0] == "weapon" else None if g[0] == "canister"
                else "moved" if g[0] == "moved" else [g])
        out.append(dict(spot(m), gets=gets))
    for m, h in zip(etanks, heal):
        out.append(dict(spot(m), gets=[thing(h)]))
    pi, dealt = 0, []
    for k, m in enumerate(others):
        if k in can_at or pi >= len(pool):
            gets = None
        else:
            gets = [thing(pool[pi])]
            dealt.append((pool[pi], len(out)))
            pi += 1
        out.append(dict(spot(m), gets=gets))
    empty = sorted((i for i, row in enumerate(out) if row["gets"] is None),
                   key=lambda i: (VISIT[out[i]["area"]], out[i]["room"]))
    for k, i in enumerate(empty):
        out[i]["gets"] = list(chunks[k])
    # The lead's two moves (2026-11-17, evening).
    qb = [r for r in out if (r["area"], r["room"]) == QUARANTINE_BAY and "x" in r]
    wave = [r for r in out if r.get("spot") == MAJOR["WAVE_BEAM"][0]]
    if len(qb) != 1 or len(wave) != 1:
        raise PickupsError("the Quarantine Bay's spot or the Wave Core-X's is not one spot (%d, %d)" % (len(qb), len(wave)))
    wave[0]["gets"], qb[0]["gets"] = qb[0]["gets"], [MALPHAS]
    if grave_keeper_out:
        grave_keeper_out_of(out, empty)
    if ice_souls:
        ice_souls_to_data_room(out)
    mandragora_to_wide_core(out)
    if kicker_start:
        kicker_from_new(out)
    if extras:
        surplus = [i for r, i in dealt if r in other_cons and nm["item"][r["item"]] in MP_ITEMS]
        extras_in(out, surplus, extra_things(), chaos_drawn(draw))
    return out


def kicker_from_new(out):
    """The lead's decision of 2026-11-20 ("Start Soma with Kicker Skeleton for now so I can experiment with the
    movement"): Kicker Skeleton leaves the canister that held it (Sector 4 room 15's), which keeps its other souls in
    their order, no other row moving (as the Ice Missiles' two left theirs, m8-soma-mode.md 61); a new Soma owns it from
    New instead (START). m8-soma-pickups.md 38."""
    held = [r for r in out if isinstance(r["gets"], list) and KICKER_SKELETON in r["gets"]]
    if len(held) != 1:
        raise PickupsError("Kicker Skeleton is not in one row (%d)" % len(held))
    held[0]["gets"].remove(KICKER_SKELETON)
    if not held[0]["gets"]:
        raise PickupsError("Kicker Skeleton's row would give nothing")


def mandragora_to_wide_core(out):
    """The lead's decision of 2026-11-19 ("Wide Core-X, with Hrunting"): Mandragora leaves Sector 5 data room 2, which
    MARS never gives, for the Wide Core-X, after its weapon; the data room's row stays, giving nothing."""
    never = [r for r in out if r.get("spot") == NEVER_GIVEN]
    wide = [r for r in out if r.get("spot") == MAJOR["WIDE_BEAM"][0]]
    if len(never) != 1 or len(wide) != 1:
        raise PickupsError("Sector 5 data room 2 or the Wide Core-X is not one spot (%d, %d)" % (len(never), len(wide)))
    if MANDRAGORA in never[0]["gets"]:
        never[0]["gets"].remove(MANDRAGORA)
        wide[0]["gets"].append(MANDRAGORA)
    if never[0]["gets"]:
        raise PickupsError("Sector 5 data room 2 still gives %r" % (never[0]["gets"],))


def ice_souls_to_data_room(out):
    """The lead's decision of 2026-11-19 (m8-soma-mode.md 61): Catoblepas and Cockatrice, the station's Ice Missiles,
    leave the canisters that held them and join Undine at the Ice Missiles' spot (Sector 5 data room 1), in that order.
    No other row moves: those two canisters hold one soul fewer."""
    spot = [r for r in out if r.get("spot") == MAJOR["ICE_MISSILES"][0]]
    if len(spot) != 1:
        raise PickupsError("the Ice Missiles' spot is not one spot (%d)" % len(spot))
    for soul in ICE_SOULS:
        held = [r for r in out if isinstance(r["gets"], list) and soul in r["gets"]]
        if len(held) != 1:
            raise PickupsError("%s %d is not in one row (%d)" % (soul[0], soul[1], len(held)))
        held[0]["gets"].remove(soul)
        spot[0]["gets"].append(soul)


def grave_keeper_out_of(out, canisters):
    """The lead's note of 2026-11-18 ("Gravekeeper was in the first bundle of souls when we're already starting with
    backdash") and his decision the same day ("Grave keeper won't be a pickup, soma will start with it by default"):
    Grave Keeper (the back-dash's ability soul) leaves the canisters, and the first canister takes the next soul in the
    order, no other row moving. `canisters` are the canister rows' indexes in the deal's order. The canister Grave
    Keeper left takes the first soul of the next one, which takes the first of the one after, and so on until a
    canister of five souls gives one up and keeps four: so every canister still holds four or five souls in the deal's
    order, and only the rows on that way change (m8-soma-pickups.md 14, 18). He owns it from New instead (START)."""
    first = next((k for k, i in enumerate(canisters) if GRAVE_KEEPER in out[i]["gets"]), None)
    if first is None:
        return
    out[canisters[first]]["gets"].remove(GRAVE_KEEPER)
    k = first
    while len(out[canisters[k]]["gets"]) < 4 and k + 1 < len(canisters):
        nxt = out[canisters[k + 1]]["gets"]
        out[canisters[k]]["gets"].append(nxt.pop(0))
        k += 1
    if len(out[canisters[k]]["gets"]) < 4:
        raise PickupsError("no canister of five souls after the first to keep four in each")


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


def resolve_gets(seed, rom):
    """Every seed row's things as (kind, index), by Aria's names; PickupsError on an unknown or doubtful name."""
    nm = names(rom)
    by = {k: {} for k in KINDS}
    for k, d in nm.items():
        for i, n in d.items():
            by[k].setdefault(n, []).append(i)
    out = []
    for r in seed["spots"]:
        got = []
        for kind, name in r["gets"]:
            if kind not in KINDS:
                raise PickupsError("%s: unknown kind %r" % (where(r), kind))
            ix = by[kind].get(name, [])
            if len(ix) != 1:
                raise PickupsError("%s: %s %r is %s" % (where(r), kind, name, "not one of Aria's" if not ix else "doubtful"))
            got.append((kind, ix[0]))
        out.append(got)
    return out


def resolve_start(seed, rom):
    """The seed's `start` (souls a new Soma owns from New) as (kind, index), by Aria's names."""
    got = resolve_gets({"spots": [{"area": 0, "room": 0, "spot": "start", "gets": seed.get("start", [])}]}, rom)[0]
    for kind, n in got:
        if kind not in SOUL_KINDS:
            raise PickupsError("start: %s is not a soul (only souls are given from New)" % kind)
        if (kind, n) == ("red soul", 0):
            raise PickupsError("start: the Winged Skeleton is the new game's own")
    return got


def start_abilities(seed, rom=None):
    """The ability souls the seed's `start` switches on, as the bits of Aria's +0x13A (and of the Soma unit's abilities,
    soma.c SomaState +0x22, which a new Soma of the mode has on the station): Grave Keeper bit 0, Kicker Skeleton bit 3
    (m8-soma-pickups.md 38)."""
    bits = 0
    for kind, n in resolve_start(seed, rom or aria_rom()):
        if kind == "ability soul":
            bits |= 1 << n
    return bits


def start_writes(seed, rom=None):
    """Byte writes (offset in Aria's player block, value) for the seed's `start`: each soul owned once (its nibble 1),
    an ability soul also switched on. The Aria unit makes them after Aria's own new-game set-up, only when New starts
    as Soma (src/aria/crossing.c; build_combined.py soma_start_asm). Aria's new game owns no soul there but the
    opening's Winged Skeleton (red 0, low nibble of +0xC0), so each byte is written whole from 0 and +0xC0 is never
    written."""
    rom = rom or aria_rom()
    cells = {}
    for kind, n in resolve_start(seed, rom):
        o = START_AT[kind] + n // 2
        cells[o] = cells.get(o, 0) | (1 << (4 if n & 1 else 0))
        if kind == "ability soul":
            cells[ABILITY_ON] = cells.get(ABILITY_ON, 0) | (1 << n)
    if START_AT["red soul"] in cells:
        raise PickupsError("start: red soul 1 shares its byte with the opening's Winged Skeleton")
    return sorted(cells.items())


def where(r):
    return "%s room %d %s" % (SECTORS[r["area"]], r["room"], r.get("spot") or "(%d, %d)" % (r["x"], r["y"]))


def check(seed, rom=None, all_souls=True):
    """The seed against the rules every placement keeps: each spot once; each name Aria's; every soul but the new
    game's Winged Skeleton and the seed's `start` (owned from New) given exactly once. Returns counts.
    all_souls=False (R2 lane P: a randomizer seed's station spots, most souls being in the castle): each soul at most
    once."""
    rom = rom or aria_rom()
    keys = [(r["area"], r["room"], r.get("x"), r.get("y"), r.get("spot")) for r in seed["spots"]]
    if len(set(keys)) != len(keys):
        raise PickupsError("a spot appears twice")
    if any(r.get("spot") == NEVER_GIVEN and r["gets"] for r in seed["spots"]):
        raise PickupsError("%s gives something, but MARS never gives that spot (ARCData2; the lead, 2026-11-19)"
                           % NEVER_GIVEN)
    gets = resolve_gets(seed, rom)
    start = resolve_start(seed, rom)
    if len(set(start)) != len(start):
        raise PickupsError("start: a soul named twice")
    souls = Counter(g for gs in gets for g in gs if g[0] in SOUL_KINDS)
    souls.update(start)
    want = {(k, n) for k in SOUL_KINDS for n in range(KINDS[k][2], KINDS[k][1])} - {("red soul", 0)}
    twice = sorted(s for s, c in souls.items() if c > 1)
    missing = sorted(want - set(souls))
    if twice or (missing and all_souls):
        raise PickupsError("souls given twice %r, never %r" % (twice, missing))
    return {"spots": len(keys), "tank_spots": sum(1 for r in seed["spots"] if "x" in r),
            "kinds": dict(sorted(Counter(g[0] for gs in gets for g in gs).items())), "souls": len(souls),
            "start": len(start)}


def table_md(seed, rom=None):
    rom = rom or aria_rom()
    nm = names(rom)
    gets = resolve_gets(seed, rom)
    out = ["| # | Where | Spot | Fusion's item | Soma gets |", "|---|---|---|---|---|"]
    for i, (r, g) in enumerate(zip(seed["spots"], gets), 1):
        if not g:
            what = "nothing (MARS never gives this spot)"
        elif len(g) > 1 and r.get("spot") and r["spot"] != MAJOR["DIFFUSION_MISSILES"][0]:
            what = ", ".join(nm[k][n] + " (%s)" % k.split()[0] if k in SOUL_KINDS else
                             {"item": "", "weapon": "weapon: ", "armor": "armour/accessory: "}[k] + nm[k][n]
                             for k, n in g)
        elif len(g) > 1:
            what = "canister: " + ", ".join(nm[k][n] for k, n in g)
        else:
            k, n = g[0]
            what = (nm[k][n] + " (%s)" % k.split()[0] if k in SOUL_KINDS else
                    {"item": "", "weapon": "weapon: ", "armor": "armour/accessory: "}[k] + nm[k][n])
        out.append("| %d | %s, room %d | %s | %s | %s |" % (i, SECTORS[r["area"]], r["room"], r.get("spot", ""),
                                                           r["fusion"], what))
    return "\n".join(out) + "\n"


def minor_table(from_, seed, rom=None):
    """The base's own minor locations (MARS's item code: MinorLocationsPointer), each matched to its seed row by area,
    room and block. Returns [(index, entry, seed row or None)] for the indexes up to the last matched one, and the
    things of each matched row. `from_` is the image base's Fusion ROM (a MARS base)."""
    rom = rom or aria_rom()
    p = struct.unpack_from("<I", from_, MINOR_LOCATIONS_PTR - 0x08000000)[0]
    if not 0x08000000 <= p < 0x08800000:
        raise PickupsError("MARS's MinorLocationsPointer (0x%08X) holds no ROM address: not a MARS base"
                           % MINOR_LOCATIONS_PTR)
    tanks = {(r["area"], r["room"], r["x"], r["y"]): k for k, r in enumerate(seed["spots"]) if "x" in r}
    gets = resolve_gets(seed, rom)
    entries, found = [], set()
    for i in range(256):
        e = from_[p - 0x08000000 + MINOR_SIZE * i:p - 0x08000000 + MINOR_SIZE * (i + 1)]
        key = (e[0], e[1], e[3], e[4])
        k = tanks.get(key)
        if k is not None and k in found:
            raise PickupsError("%s is in MARS's table twice" % where(seed["spots"][k]))
        if k is not None:
            found.add(k)
        entries.append((i, e, k))
        if len(found) == len(tanks):
            break
    missing = sorted(set(tanks.values()) - found)
    if missing:
        raise PickupsError("%d tank spots of the seed are not in MARS's table (first: %s)"
                           % (len(missing), where(seed["spots"][missing[0]])))
    return entries, gets


# R2 lane P (docs/design/m14-patcher.md 12): the security rooms' spots, MAJOR_IDS's None entries, by MARS's major
# number: a randomizer seed may put one of Soma's things there (MARS then gives NONE; soma_pk_major_obtain gives his
# thing as at any major spot). The playtest seed names none of them, so its table is what it was. MARS's own list
# (mf/data/locations.json, read 2026-11-22) gives the rooms.
SECURITY_SPOTS = {3: (2, 26, "Level 1 security room"), 7: (3, 4, "Level 2 security room"),
                  10: (5, 10, "Level 3 security room"), 17: (4, 26, "Level 4 security room")}


def major_table(seed):
    """The seed row of each of MARS's major locations (MAJOR_IDS, and SECURITY_SPOTS for the security levels), by
    area, room and spot name; None for a spot the seed does not name."""
    rows = {(r["area"], r["room"], r.get("spot")): k for k, r in enumerate(seed["spots"]) if "spot" in r}
    return [rows.get(m if m is not None else SECURITY_SPOTS.get(i)) for i, m in enumerate(MAJOR_IDS)]


# P3 (m8-soma-pickups.md 12): a seed tank spot whose block holds no tank in the base's own room data. MARS's per-seed
# patcher writes every minor location's tank into its room (mars_patcher item_patcher.py, read: the clip value of the
# location's slot in its room, and a visible tank's BG1 block: the tileset's metatile among 0x40-0x4F whose first tile
# is the slot's tank tile); the bare MARS base (the playtest image's) never ran it, so a location MARS added to the
# game has no tank there. Measured: the Quarantine Bay (Main Deck room 71, block (6, 9)), clip 0 and BG1 0 on the bare
# base, clip 0x62 and BG1 0x46 on the seeded mars-demo base. Fusion addresses (vanilla, the same in MARS's bases):
ROOM_ENTRIES_PTRS = 0x0879B8BC                 # mf sAreaRoomEntryPointers; 0x3C-byte room entries (mf struct RoomEntryRom)
TILESETS = 0x083BF888                          # mf sTilesetEntries; 0x14 bytes: graphics, palette, bg gfx, tilemap, ...
TANK_CLIPS = (0x62, 0x63, 0x68)                # a room's first, second and third tank (visible)
HIDDEN_TANK_CLIPS = (0x64, 0x65, 0x69)
TANK_TILES = (0x50, 0x54, 0x58)                # the first tile of that slot's tank metatile


def _ptr(rom, a):
    v = struct.unpack_from("<I", rom, a - 0x08000000)[0]
    if not 0x08000000 <= v < 0x08000000 + len(rom):
        raise PickupsError("0x%08X holds no ROM address (0x%08X)" % (a, v))
    return v


def rle_decode(rom, addr):
    """A room layer as Fusion's RoomRleDecompress (mf room.c) reads it: width, height, then two byte planes (low,
    high), each a mode byte (1: one-byte counts, else two-byte), then runs (count with the top bit: one value
    repeated; else that many literal bytes) to a zero count. Returns (width, height, [u16 values])."""
    o = addr - 0x08000000
    w, h = rom[o], rom[o + 1]
    o += 2
    out = [0] * (w * h)
    for plane in range(2):
        one = rom[o] == 1
        o += 1
        i = 0
        while True:
            if one:
                n, o = rom[o], o + 1
                rep, n = n & 0x80, n & 0x7F
            else:
                n, o = rom[o] << 8 | rom[o + 1], o + 2
                rep, n = n & 0x8000, n & 0x7FFF
            if not n:
                break
            for _ in range(n):
                v = rom[o]
                if not rep:
                    o += 1
                if i < len(out):
                    out[i] |= v << (8 * plane)
                i += 1
            if rep:
                o += 1
    return w, h, out


def room_layer(rom, area, room, field):
    """field 0x0C BG1, 0x14 clipdata of a room entry (mf struct RoomEntryRom)."""
    entry = _ptr(rom, ROOM_ENTRIES_PTRS + 4 * area) + 0x3C * room
    return entry, rom[entry - 0x08000000], rle_decode(rom, _ptr(rom, entry + field))


def tank_metatile(rom, tileset, slot):
    tilemap = _ptr(rom, TILESETS + 0x14 * tileset + 12) - 0x08000000
    for i in range(16):
        if rom[tilemap + 2 + 8 * (0x40 + i)] == TANK_TILES[slot]:
            return 0x40 + i
    raise PickupsError("tileset %d has no tank metatile for slot %d" % (tileset, slot))


def room_adds(from_, seed, entries):
    """[(area, room, x, y, clip, bg1)] for every seed tank spot whose block in the base `from_` holds no tank (a
    visible tank of its MARS room slot is written there at the room's load: pickups.c soma_pk_room_tanks). MARS's
    metroid spots are left out (on the bare base they hold no tank either: a sprite's spot, not looked into)."""
    tanks = set(range(0x62, 0x6A))             # every tank clip value of the bases (0x66, 0x67: measured in Sector 4)
    out = []
    for i, e, k in entries:
        if k is None or seed["spots"][k].get("fusion") in EVENTS.values():
            continue                           # MARS's two metroid spots: not tanks (left as they are; see 12)
        area, room, slot, x, y = e[0], e[1], e[2], e[3], e[4]
        _, tileset, (w, h, clip) = room_layer(from_, area, room, 0x14)
        if clip[y * w + x] in tanks:
            continue
        if clip[y * w + x] != 0 or slot >= len(TANK_CLIPS):
            raise PickupsError("%s: block (%d, %d) holds clip 0x%X, not air: no tank written"
                               % (where(seed["spots"][k]), x, y, clip[y * w + x]))
        out.append((area, room, x, y, TANK_CLIPS[slot], tank_metatile(from_, tileset, slot)))
    return out


# P6 (m8-soma-pickups.md 15): what each tank spot looks like while Soma is the hero. Measured first (VERIFIED,
# tools/spikes/soma-pickups/aria_icons.py and cvaos, read): Aria draws a room pickup's icon from one of three sheets
# (cvaos sub_0801232C: icon n from 1, sheet (n - 1) >> 6 after its 4-byte header, 16 tiles a row, an icon's top two
# tiles at +((q >> 3) << 10) + ((q & 7) << 6) and its bottom two 0x200 further, q = (n - 1) & 63), the icon id at +2
# and the palette at +3 of the thing's record (cvaos sub_08044054); every consumable, weapon and armour names OBJ row
# 6, whose colours are at 0x08209A40 in the ROM. A soul canister (cvaos sub_08044980) is two sprites from Aria's common
# sheet (0x081C15F4, its tiles after a 4-byte header, 16 a row): its body, an 8 x 32 column at sheet row 8, column 9,
# drawn twice (the left half flipped) in OBJ row 8; and its soul, a 16 x 16 cell at rows 5-6, columns 9-10, in front,
# in the row its kind names (cvaos sUnk_080E1CD0: red 7, blue 6, yellow 8, ability 9). Fusion's tank is BG1: a
# metatile of 2 x 2 tiles of its room slot k (tiles 0x50 + 4 k, VRAM 0x06004A00 + 0x80 k), which MARS's tank code
# fills from its own item graphics every 5 frames (UpdateTankAnimation); MARS's alternate metatiles 0x53 + k show
# the same tiles in the tileset's spare row, which MARS loads with its own second item palette (tank-majors.s).
ICON_SHEETS = (0x081C5E00, 0x081C7E04, 0x081C9E08)
ICON_TABLES = {"item": (0x08505B3C, 16), "weapon": (0x08505D3C, 28), "armor": (0x085063B0, 20)}
ARIA_OBJ_ROWS = {6: 0x08209A40, 7: 0x08209A60, 8: 0x08209A80, 9: 0x08209AC0}
COMMON_SHEET = 0x081C15F8                      # Aria's common sheet's tiles (after the 4-byte header at 0x081C15F4)
SOUL_ROWS = 0x080E1CD0                         # cvaos sUnk_080E1CD0: the canister soul's OBJ row by kind
CANISTER_BODY_ROW = 8                          # sub_08044980: sub_0803B924(canister, ..., 8)
PIC_CANISTER = 0xF0                            # picture codes: 1-180 an icon id; 0xF0 + kind a canister (0 red ... 3 ability)
ALT_METATILE = 0x53                            # MARS's alternate tank metatiles 0x53, 0x54, 0x55 (slot 0, 1, 2)


def _u16s(rom, a, n):
    return list(struct.unpack_from("<%dH" % n, rom, a - 0x08000000))


def _rgb(c):
    return (c & 31, (c >> 5) & 31, (c >> 10) & 31)


def colour_lut(src, dst, used=range(1, 16)):
    """Each of src's 16 colours (index 0 transparent) to the nearest of dst's 1-15: (lut, largest error, mean
    error) over the indices `used`, errors in 5-bit RGB units (0 to 53.7)."""
    lut, errs = [0], {}
    for i, c in enumerate(src[1:], 1):
        e, k = min((sum((a - b) ** 2 for a, b in zip(_rgb(c), _rgb(d))) ** 0.5, k) for k, d in enumerate(dst) if k)
        lut.append(k)
        errs[i] = e
    es = [errs[i] for i in used if i] or [0.0]
    return lut, max(es), sum(es) / len(es)


def _tile_px(rom, a):
    """8 x 8 pixels (rows of colour indices) of the 4bpp tile at ROM address a."""
    b = rom[a - 0x08000000:a - 0x08000000 + 32]
    return [[(b[y * 4 + x // 2] >> (4 * (x & 1))) & 15 for x in range(8)] for y in range(8)]


def _tiles_of(px):
    """16 x 16 pixels as four 4bpp tiles in the order of a tank metatile's: top left, top right, bottom left, bottom
    right (MARS's metatiles 0x53 + k: tiles 0x50 + 4 k .. + 3 in that order)."""
    out = bytearray()
    for ty in (0, 8):
        for tx in (0, 8):
            for y in range(8):
                for x in range(0, 8, 2):
                    out.append(px[ty + y][tx + x] | px[ty + y][tx + x + 1] << 4)
    return bytes(out)


def icon_id(rom, kind, n):
    base, size = ICON_TABLES[kind]
    a = base - 0x08000000 + size * n
    if rom[a + 3] != 6:
        raise PickupsError("%s %d's icon names OBJ row %d, not 6" % (kind, n, rom[a + 3]))
    return rom[a + 2]


def _half(px):
    """A picture halved both ways: of each 2 x 2 block the colour most of its pixels have (the top left's on a tie),
    transparent only when the whole block is."""
    out = []
    for y in range(0, len(px), 2):
        row = []
        for x in range(0, len(px[0]), 2):
            b = [px[y][x], px[y][x + 1], px[y + 1][x], px[y + 1][x + 1]]
            v = [c for c in b if c]
            row.append(max(v, key=lambda c: (v.count(c), c == b[0])) if v else 0)
        out.append(row)
    return out


def canister_pictures(rom, half=False):
    """The four canister pictures (red, blue, yellow, ability), 0x80 bytes each, and their colour maps' errors, every
    colour mapped to the nearest of Aria's OBJ row 6. The picture shows in the spot's 16 x 16 BG block only where the
    canister cannot stand whole as sprites (src/soma/pickups.c cn_prep: no sprite graphics slot left for it).
    Lane PC, batch 14 (docs/design/m15-playtest-seed.md 7; the lead, 2026-11-26: "a broken charged swing canister"):
    the whole canister, its 32 rows halved to 16 (every other row of Aria's body column, flipped on the left), the
    soul halved both ways in front of its upper half, one row down, as Aria puts it. half=True: the picture of before,
    the canister's upper 16 rows at full size, which looked like a broken canister (a check's breakage)."""
    row6 = _u16s(rom, ARIA_OBJ_ROWS[6], 16)
    col = [_tile_px(rom, COMMON_SHEET + 0x20 * (16 * r + 9)) for r in ((8, 9) if half else (8, 9, 10, 11))]
    body = [row for t in col for row in t]                        # 8 wide, 16 high (half) or 32
    if not half:
        body = body[::2]                                          # the whole column, every other row: 16 high
    soul = [[0] * 16 for _ in range(16)]
    for r in (0, 1):
        for c in (0, 1):
            t = _tile_px(rom, COMMON_SHEET + 0x20 * (16 * (5 + r) + 9 + c))
            for y in range(8):
                soul[8 * r + y][8 * c:8 * c + 8] = t[y]
    if not half:                                                  # halved, centred, one row down in the halved tube
        small = _half(soul)
        soul = [[0] * 16 for _ in range(16)]
        for y in range(8):
            soul[y][4:12] = small[y]
    bused = {v for r in body for v in r} - {0}
    sused = {v for r in soul for v in r} - {0}
    blut, berr, bmean = colour_lut(_u16s(rom, ARIA_OBJ_ROWS[CANISTER_BODY_ROW], 16), row6, bused)
    pics, errs = [], []
    for kind in range(4):
        srow = rom[SOUL_ROWS - 0x08000000 + kind]
        if srow not in ARIA_OBJ_ROWS:
            raise PickupsError("the canister soul of kind %d names OBJ row %d, not one measured" % (kind, srow))
        slut, serr, smean = colour_lut(_u16s(rom, ARIA_OBJ_ROWS[srow], 16), row6, sused)
        px = [[0] * 16 for _ in range(16)]
        for y in range(16):
            for x in range(16):
                b = body[y][7 - x] if x < 8 else body[y][x - 8]
                s = soul[y - 1][x] if y >= 1 else 0
                px[y][x] = slut[s] if s else blut[b] if b else 0
        pics.append(_tiles_of(px))
        errs.append({"kind": SOUL_KINDS[kind], "soul_row": srow, "body_max": round(berr, 1), "body_mean": round(bmean, 1),
                     "soul_max": round(serr, 1), "soul_mean": round(smean, 1)})
    return pics, errs


def picture(rom, things):
    """A tank spot's picture code: the icon of its one item, weapon or armour; a canister of its first soul's kind."""
    kind, n = things[0]
    if kind in ICON_TABLES and len(things) == 1:
        return icon_id(rom, kind, n)
    if kind in SOUL_KINDS:
        return PIC_CANISTER + SOUL_KINDS.index(kind)
    if kind == "special":       # R2 lane P: the charged swing at a tank spot (a seed's): the ability canister's picture
        return PIC_CANISTER + SOUL_KINDS.index("ability soul")
    raise PickupsError("no picture for %r" % (things,))


def alt_rows(from_, seed, entries):
    """{tileset: its spare row} for every tileset of a room holding a seed tank spot: MARS's alternate metatiles
    0x53 + k must be tiles 0x50 + 4 k .. + 3 in one row (the bare and seeded MARS bases hold them for every tileset of
    a tank room: VERIFIED by this build)."""
    rows = {}
    for i, e, k in entries:
        if k is None:
            continue
        ts = from_[_ptr(from_, ROOM_ENTRIES_PTRS + 4 * e[0]) + 0x3C * e[1] - 0x08000000]
        tm = _ptr(from_, TILESETS + 0x14 * ts + 12) + 2
        got = set()
        for s in range(3):
            v = _u16s(from_, tm + 8 * (ALT_METATILE + s), 4)
            if [x & 0x3FF for x in v] != [0x50 + 4 * s + j for j in range(4)]:
                raise PickupsError("%s: tileset 0x%X has no alternate tank metatile for slot %d"
                                   % (where(seed["spots"][k]), ts, s))
            got |= {x >> 12 for x in v}
        if len(got) != 1:
            raise PickupsError("tileset 0x%X's alternate tank metatiles name rows %r" % (ts, sorted(got)))
        rows[ts] = got.pop()
    return rows


def asm(seed_file, from_, rom=None, all_souls=True):
    """The Soma unit's generated data (build_combined.py --soma-pickups): by MARS minor-location index, the offset and
    count of its things (0 things: Fusion's own item, as before); the same by MARS major-location number (the ability
    and event spots); then the things, two bytes each (kind, index)."""
    rom = rom or aria_rom()
    seed = load(seed_file)
    check(seed, rom, all_souls)
    entries, gets = minor_table(from_, seed, rom)
    things, idx, major = [], [], []

    def add(k, out):
        if k is None:
            out.append((0, 0))
            return
        out.append((len(things) // 2, len(gets[k])))
        for kind, n in gets[k]:
            things.extend([KINDS[kind][3], n])
    for i, e, k in entries:
        add(k, idx)
    for k in major_table(seed):
        add(k, major)
    if len(things) // 2 > 255:
        raise PickupsError("too many things for the unit's one-byte offsets")
    src = seed_path(seed_file) if isinstance(seed_file, dict) else os.path.relpath(seed_path(seed_file),
                                                                                    projconfig.ROOT)
    lines = ["@ Generated by tools/soma_pickups.py from %s. Do not edit." % src,
             "    .section .rodata.soma_pickups, \"a\", %progbits",
             "    .global soma_pk_count", "    .balign 4", "soma_pk_count:", "    .word %d" % len(idx),
             "    .global soma_pk_minor",
             "soma_pk_minor:        @ by MARS minor-location index: first thing, count (0 = Fusion's own item)"]
    for j in range(0, len(idx), 8):
        lines.append("    .byte " + ", ".join("%d, %d" % t for t in idx[j:j + 8]))
    lines += ["    .global soma_pk_major",
              "soma_pk_major:        @ by MARS major-location number (%d): first thing, count (0 = MARS's own)" % len(major)]
    for j in range(0, len(major), 8):
        lines.append("    .byte " + ", ".join("%d, %d" % t for t in major[j:j + 8]))
    lines += ["    .global soma_pk_things",
              "soma_pk_things:       @ kind (1 item, 2 weapon, 3 armour, 4-7 red, blue, yellow, ability soul), index"]
    for j in range(0, len(things), 16):
        lines.append("    .byte " + ", ".join("%d" % v for v in things[j:j + 16]))
    adds = room_adds(from_, seed, entries)
    lines += ["    .global soma_pk_add_count", "    .balign 4", "soma_pk_add_count:", "    .word %d" % len(adds),
              "    .global soma_pk_adds",
              "soma_pk_adds:         @ P3: tanks the base's room data lacks: area, room, x, y, clip value, BG1 value"]
    for a in adds:
        lines.append("    .byte %d, %d, %d, %d\n    .hword 0x%X, 0x%X" % a)
    # P6: the pictures (m8-soma-pickups.md 15)
    pics = [0 if k is None or seed["spots"][k].get("fusion") in EVENTS.values() else picture(rom, gets[k])
            for i, e, k in entries]
    canisters, canister_errs = canister_pictures(rom)
    rows = alt_rows(from_, seed, entries)
    lines += ["    .global soma_pk_pic",
              "soma_pk_pic:          @ P6: by minor-location index, the picture while Soma is the hero: 0 Fusion's own,"
              " 1-180 Aria's icon, 0xF0 + kind a canister"]
    for j in range(0, len(pics), 16):
        lines.append("    .byte " + ", ".join("0x%02X" % v for v in pics[j:j + 16]))
    lines += ["    .global soma_pk_canisters", "    .balign 4",
              "soma_pk_canisters:    @ P6: four canister pictures (red, blue, yellow, ability), 4 tiles each, in Aria's"
              " OBJ row 6 (made from the user's Aria ROM at build time)"]
    for c in canisters:
        for j in range(0, len(c), 16):
            lines.append("    .byte " + ", ".join("0x%02X" % v for v in c[j:j + 16]))
    unmatched = [{"index": i, "area": e[0], "room": e[1], "x": e[3], "y": e[4]} for i, e, k in entries if k is None]
    return "\n".join(lines) + "\n", {"minor_locations": len(idx), "things": len(things) // 2,
                                     "major_locations": sum(1 for c in major if c[1]), "unmatched": unmatched,
                                     "room_adds": [{"area": a[0], "room": a[1], "x": a[2], "y": a[3],
                                                    "clip": "0x%X" % a[4], "bg1": "0x%X" % a[5]} for a in adds],
                                     "pictures": {"icons": sum(1 for v in pics if 0 < v < PIC_CANISTER),
                                                  "canisters": sum(1 for v in pics if v >= PIC_CANISTER),
                                                  "none": sum(1 for v in pics if not v),
                                                  "by_index": pics,
                                                  "canister_colours": canister_errs,
                                                  "alt_rows": {"0x%02X" % t: r for t, r in sorted(rows.items())}}}


def seed_doc(rows, rom=None, start=None):
    """The seed file's contents for a placement() table and a start list (default START): things by Aria's names."""
    nm = names(rom or aria_rom())
    spots = [dict({k: v for k, v in r.items() if k != "gets"}, gets=[[k, nm[k][n]] for k, n in r["gets"]])
             for r in rows]
    return {"comment": "The Soma playtest mode's pickups (docs/design/m8-soma-pickups.md): what each station item "
                       "spot gives Soma while he is the hero, in images built with build_combined.py "
                       "--soma-pickups. The table the lead approved on 2026-11-17 with his two moves (Malphas at "
                       "the Quarantine Bay, the Giant Bat at Zazabi), Grave Keeper not a pickup but owned from New "
                       "(the lead, 2026-11-18), Catoblepas and Cockatrice at the Ice Missiles' spot with Undine and "
                       "Mandragora at the Wide Core-X with Hrunting, Sector 5 data room 2 (which MARS never gives) "
                       "giving nothing (the lead, 2026-11-19), the charged swing at the Charge Core-X in place of "
                       "Vjaya (the lead's variant B1, 2026-11-20), Kicker Skeleton out of its canister and owned from "
                       "New \"for now\" (the lead, 2026-11-20), the Hard Mode and Boss Rush things at the spots of "
                       "the pool's surplus MP items and the Chaos Ring very rarely (the lead, 2026-11-21), written out "
                       "by `python3 tools/soma_pickups.py gen`. "
                       "`start`: the souls a new Soma of the mode owns from New (each once, an ability soul switched "
                       "on), written on "
                       "his record by the Aria unit after Aria's own new game. A spot is "
                       "its area and room (Fusion's room numbers, from 0) and, for a tank spot, its block; `spot` "
                       "names an ability or event spot. `gets` is a list of [kind, Aria's name]; kinds: item, "
                       "weapon, armor (armour or accessory), red soul, blue soul, yellow soul, ability soul, special "
                       "(the station's own: Charged Swing). "
                       "`fusion` is only a note. Edit freely, then `python3 tools/soma_pickups.py check`.",
            "name": "soma-mode", "start": [[k, nm[k][n]] for k, n in (START if start is None else start)],
            "spots": spots}


def main(argv):
    if not argv or argv[0] not in ("gen", "check", "table"):
        print(__doc__)
        return 2
    if argv[0] == "gen":
        draw = 0
        if "--draw" in argv:
            k = argv.index("--draw")
            draw = int(argv[k + 1])
            argv = argv[:k] + argv[k + 2:]
        out = seed_path(argv[1] if len(argv) > 1 else None)
        seed = seed_doc(placement(draw=draw))
        with open(out, "w", encoding="utf-8") as f:
            f.write(json.dumps(seed, indent=1) + "\n")
        print("wrote", os.path.relpath(out, projconfig.ROOT), len(seed["spots"]), "spots")
        return 0
    if argv[0] == "check":
        try:
            print("soma pickups ok:", check(load(argv[1] if len(argv) > 1 else None)))
        except PickupsError as e:
            print("soma pickups: %s" % e)
            return 1
        return 0
    path = argv[1] if len(argv) > 1 else os.path.join(projconfig.BUILD, "soma-mode", "placement.md")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as f:
        f.write(table_md(load()))
    print("->", path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
