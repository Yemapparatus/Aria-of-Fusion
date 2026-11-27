#!/usr/bin/env python3
"""The Soma mode's logic (docs/design/m8-soma-bosses.md 9.2, m8-soma-pickups.md 29): Mega-X needs a heavy weapon
before it, and the way there is walked through the station's rooms.

    python3 tools/soma_logic.py check [SEED]       # the seed (default seeds/soma-pickups.json) against the rule
    python3 tools/soma_logic.py route A R [SEED]   # the doors from his start to room A/R with the kit before Mega-X
    python3 tools/soma_logic.py tube               # what each way of the Sector 4-5 tube's two ends asks of him

The lead (00-lead-directives.md, 2026-11-19, round 4): "Require a heavy weapon before Mega X", the first of the three
choices of m8-soma-bosses.md 8.3: a heavy weapon (Aria's class 1) is his charged beam, Mega-X is the Charge Beam's
boss, so the placement must give him one before Mega-X and the randomizer's logic must ask for it there. NEEDS is that
rule as data.

Round 5 (m8-soma-pickups.md 29): `check` walks the station from his start (the docking bay's arrival under the ship)
through doors, elevators and tubes (the image's Fusion base: its door lists and area connections), room by room with a
block model of each room (its clipdata, read at run time; no byte kept), and gathers what the seed's rows and MARS's
security rooms give him where he reaches them, until nothing more is reached; Mega-X's room is a dead end (beyond it
is after Mega-X) and its row gives nothing. The rule holds when a heavy weapon is among the rows gathered. The model:
- a hero two blocks tall who slides through one-block passages (Skeleton Blaze, the Giant Bat), jumps four blocks up
  and four across (six with Malphas's double jump, any with the Giant Bat or Hippogryph), climbs ladders;
- a breakable block is passed by what breaks it **from the side he meets it** (m8-soma-mode.md 4): a beam (shot)
  block beside or above him by any hit; **under his feet only by the dive kick** (the lead, 2026-11-19: it breaks
  beam blocks; DIVE_KICK_BREAKS says whether it is built), after Malphas's double jump; **deeper in a one-block
  passage than his swing reaches from its mouth** (SWING_REACH) **by his slide** (the lead, 2026-11-20: "Make slide
  break beam-breakable blocks"; SLIDE_BREAKS: built by lane E), Buer's wheels or the Giant Ghost; a Speed Booster
  block beside him by Black Panther's dash, struck from below by Hippogryph (m8-soma-pickups.md 26), never from
  above; bomb, missile, Power Bomb and Screw Attack blocks by their souls from any side;
- hatches by MARS's security levels (each its own: levels gathered at MARS's security rooms); grey and white hatches
  open;
- a gate (Fusion's PSPRITE_GATE in the room's sprite list) is solid four blocks tall; it opens from its switch's side
  for anyone and from the far side only for his logical Wave Beam (the lead, 2026-11-19: twelve souls; the Reading:
  a listed soul counts only once it is built on the station, WAVE_BUILT).
Round 6 (m8-soma-pickups.md 39 and 40):
- a Powamp (Fusion's PSPRITE_POWAMP in any of the room's sprite lists: Sector 4 rooms 3, 19, 35 and 36) is a wall in
  its block and the two above (its box when it rises at him; Fusion pushes her out of it sideways, mf sprite_util.c
  SSC_E); it is passed once he kills it: by Killer Mantle's cape (the lead, 2026-11-20: "Powamp (relevant for logic)")
  from where the cape's box meets it, by the Giant Ghost's body (his Screw Attack) on touch, by Black Panther's dash
  (his Speed Booster) beside it upright (combat.c screw_touch kills a sprite weak only to those two: the Powamp is);
  an unfrozen Powamp is no floor; frozen (the lead, 2026-11-20: "freezing them counts"; Catoblepas, Cockatrice) it is a
  platform, and frozen at rest by Cockatrice's beam from beyond its rising range it leaves the passage over its notch;
- Mega-X's rule: a heavy weapon **or the charged swing** (the lead's variant B1, 2026-11-20: the Charge Core-X's spot
  gives his charge beam; a heavy weapon's swing already counts as charged).
Not modelled (each ASSUMED harmless or left to the walker, tools/emu_checks/soma_walker.py): enemies and bosses but
the Powamps (every boss is beaten when its room is reached), water, heat, events that lock a hatch, one-way drops (a
door he came in by is a way back), the exact reach of his swing.
"""
import functools
import json
import os
import re
import struct
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fusion_base  # noqa: E402
import fusion_doors  # noqa: E402
import projconfig  # noqa: E402
import soma_pickups as SP  # noqa: E402

ROOM_PTRS = 0x0879B8BC                       # mf sAreaRoomEntryPointers (the same in MARS's bases)
SPRITESETS = 0x0879ADD8                      # mf sSpritesetPointers
CONN_LITERAL = 0x0806945C                    # the literal holding sAreaConnections' address (MARS moves the table;
                                             # tools/mars_seed.py)
ROOMS = [87, 54, 61, 39, 48, 52, 41]         # rooms per area (docs/research/01; tools/spikes/hero-gates)
ARIA_WEAPONS = 0x08505D3C                    # Aria's weapon records, 28 bytes: +8 class (port-soma-combat.md 2.1)
HEAVY = 1                                    # Aria's class 1, heavy: a charged beam to Fusion (soma.c swing_hit)
START = "md-docking-bay-ship"                # crossings/fusion.json: the Soma mode's Soma comes to the station here
GATE_SPRITE = "PSPRITE_GATE"                 # mf sprites_AI/gate.c; its switch's side by the room slot's type

# The rule: a spot named here needs that before it (the lead, 2026-11-19: "Require a heavy weapon before Mega X").
# Round 6 (the lead, 2026-11-20, variant B1: the charged swing where MARS places the Charge Beam; m8-soma-pickups.md 40):
# his charge beam is now also the charged swing (`special` 0, tools/soma_pickups.py SPECIAL), which any weapon swings;
# **Reading:** Mega-X, the Charge Beam's boss, asks for either.
# Round 6's playtest batch (00-lead-directives.md 2026-11-21; m8-soma-pickups.md 45): "Yes, charged swing only" (Mega-X
# and its shields take only the charged swing: the logic asks for it, not a heavy weapon), and "Dive-kick should be
# logically required in the rando for BOX and XBOX". A need is a kit key: `charged` (the charged swing owned), `kicker`
# (Kicker Skeleton and Malphas's double jump: the dive kick as an attack). NEEDS: the spots checked; the bosses' rooms
# (station(): W["boss"]) are passed, and their spots taken, only with their need.
NEEDS = {"Mega Core-X": "charged", "Wave Core-X": "kicker"}
NEED_WORDS = {"charged": "the charged swing", "kicker": "the dive kick (Kicker Skeleton and Malphas's double jump)"}
BOX_SPRITES = ("PSPRITE_BOX", "PSPRITE_BOX_2")   # B.O.X. (Sector 3 room 23) and X-B.O.X. (Sector 6 room 16): "kicker"
CHARGED_SWING = ("special", 0)               # the seed's ["special", "Charged Swing"] (src/soma/charge.c)

# What breaks which block kind, by the souls of m8-soma-mode.md 3.1 and 4 (as (kind, index) of Aria's lists).
# Lane PB (m15-playtest-station.md 2; the lead, 2026-11-22: "red souls act as missiles now. Make sure missile blocks
# are weak to all red souls"; then "Yes, logically, but all souls should break em"): in play every red soul with a hit
# breaks the missile blocks its hit meets (reds.c aria_box and wall_hit; the check soma-reds-missile); the four red
# souls with no hit at all (Aria's own: Killer Doll's decoy, Nemesis, Kyoma Demon's invincibility, Chronomage's clock;
# combat.c's "souls with no box") break nothing (HIT_SOULS: the other 51). The logic counts as missiles only the red
# souls that reach a block from every side (MISSILE_SOULS): measured soul by soul (2026-11-22, the spike
# tools/spikes/m15-playtest-station/reds_sides.py and the check soma-reds-missile's layouts `ahead`, a two-block wall
# right before him, `above`, the row right over his head, and `below`, the floor beside him; up to three throws a
# side, some souls' ways being Aria's chance), the nine that broke a block in all three; then the lead (2026-11-23):
# "Lets remove Ghost, Needles, and Cockatrice from the \"is missiles\" pool. I don't think they will be reliable
# enough. Also, Mandragora and Bomber Armor, as \"power bombs\" shouldn't break missile blocks, only reveal them": five.
# Mandragora and Bomber Armor stay his power bombs (GATE_SOULS "bomb" and "pbomb"); in play they reveal a missile
# block and break none (reds.c th_pb_box, Fusion's own power bomb: mf block.c), the other red souls with a hit break
# them (Ghost, Needles and Cockatrice too: the lead's "all souls should break em" of 2026-11-22). The logic's walk passes a missile block from any side for them (as for the Slime before).
# Before: the Slime only (red soul 31), the gate soul of m8-soma-mode.md 3.1.
RED_SOUL_COUNT = SP.KINDS["red soul"][1]     # Aria's 55 red souls (indexes 0-54)
NO_HIT_SOULS = (("red soul", 50), ("red soul", 51), ("red soul", 53), ("red soul", 54))
HIT_SOULS = [("red soul", i) for i in range(RED_SOUL_COUNT) if ("red soul", i) not in NO_HIT_SOULS]
MISSILE_SOULS = [("red soul", 1),            # Bat
                 ("red soul", 11),           # Tiny Devil
                 ("red soul", 29),           # Disc Armor
                 ("red soul", 31),           # Slime
                 ("red soul", 40)]           # Giant Skeleton
POWER_BOMB_SOULS = (("red soul", 37), ("red soul", 46))     # Mandragora, Bomber Armor: they reveal missile blocks
# The opening's first red soul (Aria's red soul 0, the Winged Skeleton): Aria's new game's own in the Soma playtest
# mode; the randomizer's new game undoes the opening's grant (src/aria/crossing.c aria_opening_soul_undo), and since
# the lead's answer of 2026-11-22 ("Yes") the pool holds it as one more red soul.
OPENING_SOUL = ("red soul", 0)
GATE_SOULS = {"missile": MISSILE_SOULS,                 # the red souls that reach a block from every side
              # Buer; Mandragora and Bomber Armor (a power bomb also breaks them: mf block.c, a bomb block's damage
              # types hold the power bomb's). Bomber Armor (red soul 46, equipped byte 47) is a second Mandragora since
              # round 6's playtest batch (the lead, 2026-11-21: "Add it to the logic as another source of Power
              # Bombs"; lane O's 97931ab: its bomb starts Fusion's own Power Bomb explosion)
              "bomb": [("blue soul", 4), ("red soul", 37), ("red soul", 46)],
              "pbomb": [("red soul", 37), ("red soul", 46)],  # Mandragora; Bomber Armor (2026-11-19, d14ef30)
              "speed": [("blue soul", 3)],              # Black Panther: a Speed Booster block beside him
              "speed_below": [("ability soul", 4)],     # Hippogryph: one struck from straight below (26)
              "screw": [("blue soul", 6)],              # Giant Ghost
              "slide": [("ability soul", 1), ("blue soul", 2)],   # Skeleton Blaze; the Giant Bat's form
              "fly": [("blue soul", 2), ("ability soul", 4)],     # the Giant Bat; Hippogryph
              "mantle": [("red soul", 52)],             # Killer Mantle: a Powamp killed at once (round 6)
              # his Ice Missiles (2026-11-19: Catoblepas's clouds and Cockatrice's beam freeze what Samus's Ice Missile
              # freezes; the petrify weapon freezes too, but the logic leaves it out: the lead, 2026-11-19)
              "freeze": [("blue soul", 9), ("red soul", 21)],
              "freeze_rest": [("red soul", 21)]}        # Cockatrice's long beam: a Powamp frozen before it rises
MALPHAS = ("ability soul", 2)
SHADOW_KNIGHT = ("blue soul", 13)            # the super missile's weakness while it is out (combat.c sc_blue_box)
KILLER_MANTLE = ("red soul", 52)            # Aria's red soul 52 (name 0xE3 + 52), equipped byte 53 (combat.c
                                             # SOUL_KILLER_MANTLE; lane O, m8-soma-souls.md 41.4)
# Round 6 (m8-soma-pickups.md 39): the Powamps. Fusion's Powamp (mf sprites_AI/powamp.c, read) stands with its foot on
# the bottom of its block, 0.75 blocks to each side of its middle; at rest its box is 0.3125-0.8125 blocks above its
# foot, and with Samus within its range it rises to 2.1875 blocks (35 px): its block and the two above, the third by 3
# px. Its touch (SSC_E) pushes her out of it sideways and hurts her unless she screw-attacks or speed-boosts (mf
# sprite_util.c); it is hurt only by those two (mf sprite_data.c: WEAKNESS_SPEEDBOOSTER_SCREW_ATTACK, and freezing).
# Placed (every sprite list of the room, read at run time): Sector 4 rooms 3, 19, 35 and 36, the same on the vanilla
# ROM and both MARS bases (MARS's 4/35 has its seven not hidden: mars-fusion-asm room-edits/sector-4/room-23.s).
POWAMP_SPRITE = "PSPRITE_POWAMP"
POWAMP_UP = 3                                # blocks: its own and the two above (the risen box)
# Killer Mantle's cape (Aria's soul graphics entry 26, animation 0: frames 2-6 have boxes, read from the user's Aria
# ROM as src/soma/reds.c frame_box reads them; the cape follows his whole pixel, reds.c mantle_step): together 15-46 px
# ahead of his middle and 21-33 px above his feet; against the Powamp's risen box (its middle +-12 px, 0-35 px above
# its foot). Measured on the Powamp of Sector 4 room 36 (tools/spikes/soma-pickups/powamp.py, m8-soma-pickups.md 39):
# killed with his feet 1 px above its foot to 28 px below it (one and three blocks before its column), not with them
# 31 px below (standing two rows below its foot's row) nor 17 px above (standing a row above, facing it). So, by
# blocks: his feet's block one to three blocks before its column, in its foot's row or the row below, standing tall.
MANTLE_AHEAD = (1, 3)
MANTLE_ROWS = (0, 1)
# Round 6, the freeze (the lead, 2026-11-20: "freezing them counts"; m8-soma-pickups.md 44). A frozen sprite is solid to
# Samus: she stands on its top, it stops her from below and at its sides (mf sprite_util.c
# SpriteUtilSamusAndSpriteCollision, its freezeTimer branch), unless she speed-boosts or screw-attacks through it; a
# frozen Powamp's AI does not run (mf powamp.c: SpriteUtilUpdateFreezeTimer, then return), so it keeps the box it had:
# risen (35 px), or at rest (5-13 px above its foot, in its own block). His freeze is Fusion's Ice Missile's (combat.c
# ON_FREEZE: Catoblepas's clouds, Cockatrice's beam). Catoblepas's clouds go about 60-75 px before him (souls.c's
# figures), inside a Powamp's rising range (5 blocks): it is frozen risen. Cockatrice's beam reaches 8 + 7 x 32 px
# down-forward: from beyond the range, with his feet COCK_ABOVE rows above its foot and COCK_AWAY columns off, it is
# frozen at rest (INFERRED from the beam's figures).
COCK_AWAY = (5, 7)
COCK_ABOVE = (3, 8)
KICKER = ("ability soul", 3)                 # Kicker Skeleton: the dive kick (lane O2, m8-soma-souls.md 10.1)
# Blocks he moves sideways in the air before he lands again: his jump carries him about 3.75 blocks (walk 1.5 px a
# frame for the 40 frames of soma.c's jump, 4.953 px/f up against 0.2266 gravity), the double jump about 2 more
# (INFERRED from soma.c's figures; the walker's flight simulation is the finer model).
AIR, AIR_DJ = 4, 6
LEVELS = {"LEVEL_1": 1, "LEVEL_2": 2, "LEVEL_3": 3, "LEVEL_4": 4}

# His logical Wave Beam (the lead, 2026-11-19, b380b82): these twelve, by name.
WAVE = ("Altair", "Arachne", "Axe Armor", "Beam Skeleton", "Demon Lord", "Legion", "Lightning Doll", "Nightmare",
        "Siren", "Tiny Devil", "Valkyrie", "Creaking Skull")
# What is built on the station, as the logic counts it (the Reading of 2026-11-19: a listed soul counts only once it is
# built). The lane that builds one of the twelve, or the dive kick's breaking, adds it here with its check; round 4
# built Axe Armor and Siren (m8-soma-souls.md 7.4). Round 5's lane O built the other red ten (m8-soma-souls.md 14,
# check soma-reds5; added at round 5's integration, m8-soma-mode.md 67). Creaking Skull (blue) built by lane O2c of
# round 5 (m8-soma-souls.md 27, check soma-souls-cs): the twelfth.
WAVE_BUILT = ("Axe Armor", "Siren",
              "Altair", "Arachne", "Beam Skeleton", "Demon Lord", "Legion", "Lightning Doll", "Nightmare",
              "Tiny Devil", "Valkyrie", "Creaking Skull")
# Lane O2, round 5 (7d246c3, m8-soma-souls.md 10.1): the dive kick breaks every beam (shot) block its box covers, 12 px
# below his feet, and he rebounds off it; it needs Kicker Skeleton and a double jump (Malphas; Zombie Officer's
# recovery also allows it in play, not counted here). Built: the coordinating session, 2026-11-19.
DIVE_KICK_BREAKS = True
# The lead, 2026-11-20 ("Make slide break beam-breakable blocks"; m8-soma-pickups.md 35): his slide (Skeleton Blaze,
# DOWN+A) breaks the beam (shot) blocks it meets at his feet's row in front of him. Built by lane E (eada874 on
# claude/r5-engine-ac1797, combat.c sc_slide_blocks; its check soma-fixes-1118 step slide); counted on lane E's word,
# 2026-11-20. Without it, a beam block in a one-block passage beyond his swing's reach from its mouth (SWING_REACH; in
# the passage he slides and has no swing: measured in Sector 3 room 19's corridor, m8-soma-pickups.md 28) stops him
# unless what he has there acts on it: Buer's wheels (a bomb's action) or the Giant Ghost's body (the Screw Attack's)
# break a beam block as any weapon's action does in Fusion (mf block.c BlockCheckClipdataAction: no test for a shot
# block).
SLIDE_BREAKS = True
SLIDER = ("ability soul", 1)                 # Skeleton Blaze: the slide (the Giant Bat's form is not a slide)
# How far into a one-block passage his swing reaches from a place with room for him upright: measured, a Knife swing
# from Main Deck room 14's passage mouth (in the air at the pillar's face) broke both its beam blocks, two and three
# blocks from his own (tools/spikes/soma-pickups/tunnel.py; the Winged Skeleton's spear too). Deeper ones need the
# slide, Buer or the Giant Ghost.
SWING_REACH = 3


class LogicError(RuntimeError):
    pass


def _enum(path, enum):
    txt = open(path, encoding="utf-8").read()
    m = re.search(r"(?:MAKE_ENUM\(u\d+, %s\)(?: ENUM_FLAG)?|enum %s)\s*\{(.*?)\};" % (enum, enum), txt, re.S)
    out, v = {}, 0
    for line in m.group(1).split("\n"):
        line = line.split("//")[0].strip().rstrip(",")
        if not line:
            continue
        if "=" in line:
            name, val = [s.strip() for s in line.split("=", 1)]
            try:
                v = int(val, 0)
            except ValueError:
                continue
        else:
            name = line
        out[v] = name
        v += 1
    return out


def _ref(*rel):
    p = os.path.join(projconfig.ROOT, "ref", "mf", *rel)
    if not os.path.exists(p):
        raise LogicError("ref/mf is not there: the model reads names from %s" % "/".join(rel))
    return p


def clip_names():
    """The clip values' names, parsed from the decomp's header at run time (ref/mf, read-only; nothing copied)."""
    return _enum(_ref("include", "constants", "clipdata.h"), "Clipdata")


def collision_types():
    """{clip name: collision type name}: Fusion's sClipdataCollisionTypes, parsed from the decomp's data file at run
    time (ref/mf, read-only; nothing copied). Round 5: the wet, dusty and bubbly grounds of Sector 2 are solid floors
    there, which the names alone did not say."""
    txt = open(_ref("src", "data", "clipdata_types_tilemap.c"), encoding="utf-8").read()
    m = re.search(r"sClipdataCollisionTypes\[CLIPDATA_COUNT\]\s*=\s*\{(.*?)\};", txt, re.S)
    return dict(re.findall(r"\[(CLIPDATA_\w+)\]\s*=\s*(CLIPDATA_TYPE_\w+)", m.group(1))) if m else {}


def kind_of(name, ctype=None):
    """'solid', 'air', 'ladder', 'elev' (an elevator's platform: solid to stand on), a breakable gate ('shot',
    'bomb', 'missile', 'pbomb', 'speed', 'screw') or a hatch's level ('hatch1'..'hatch4'; grey and white hatches are
    air) for one clip value's name, and its collision type's name when known (collision_types)."""
    if name is None:
        return "solid"
    for key, kind in (("SCREW_ATTACK", "screw"), ("SPEEDBOOST", "speed"), ("POWER_BOMB_BLOCK", "pbomb"),
                      ("BOMB_CHAIN", "bomb"), ("BOMB_BLOCK", "bomb"), ("MISSILE_BLOCK", "missile"),
                      ("SHOT_BLOCK", "shot"), ("BLUE_DOOR", "hatch1"), ("GREEN_DOOR", "hatch2"),
                      ("YELLOW_DOOR", "hatch3"), ("RED_DOOR", "hatch4"), ("ELEVATOR", "elev"), ("RUNGS", "ladder")):
        if key in name:
            return kind
    if "DOOR" in name or "TANK" in name or "CRUMBLE" in name:
        return "air"
    if "SLOPE" in name:                          # the ceiling slopes are type 0 in the table, solid in play
        return "solid"                           # (the walker's CEILING_SLOPES)
    if ctype is not None:
        return "solid" if ctype in ("CLIPDATA_TYPE_SOLID", "CLIPDATA_TYPE_PASS_THROUGH_BOTTOM") or "SLOPE" in ctype \
            else "air"
    if ("SOLID" in name and "UNUSED" not in name) or ("SLOPE" in name) or name == "CLIPDATA_PASS_THROUGH_BOTTOM":
        return "solid"
    return "air"


def rooms(rom):
    names, types = clip_names(), collision_types()
    out = {}
    for a in range(7):
        for r in range(ROOMS[a]):
            _, _, (w, h, grid) = SP.room_layer(rom, a, r, 0x14)
            out[(a, r)] = {"w": w, "h": h, "k": [kind_of(names.get(v), types.get(names.get(v))) for v in grid]}
    return out


def opens(kit, level):
    """Does his kit open a hatch of this security level? MARS's levels are each its own (kit "levels"); a kit with
    only "level" (the story's deal, kit_before) opens every level up to it."""
    if level <= 0:
        return True
    if "levels" in kit:
        return level in kit["levels"]
    return level <= kit.get("level", 0)


def walk(rm, kit, starts, gates=None, powamps=None, gerons=None):
    """The foot cells reached from `starts` in one room: two blocks tall upright, one sliding (kit 'slide'); a jump of
    four blocks (six with Malphas's double jump, any height with flight) and at most AIR blocks sideways in the air
    (AIR_DJ with the double jump) before he lands; ladders climbed; a breakable block passed as
    the kit breaks it from the side he meets it (enter); a gate cell ({(x, y): -1 its switch on the left, +1 on the
    right}) from its switch's side, or with his logical Wave Beam (kit 'wave'). Round 6: a Powamp ({(x, y)} its
    blocks, standing on each one's bottom) is a wall in its block and the two above until the walk reaches where his
    kit kills it (powamp_killed); then the room is walked again with it gone, until no more is killed.
    Round 6's freeze (m8-soma-pickups.md 44): an unfrozen Powamp is no floor (its touch pushes him off sideways); with
    his freeze (kit 'freeze') its cells are a platform; frozen at rest from beyond its rising range (kit
    'freeze_rest', powamp_frozen_at_rest) it is a wall and a platform in its own block only.
    Round 6's second small batch (m8-soma-pickups.md 49): a Geron ({(x, y, kind)}) is solid clipdata in its column's
    four blocks (geron_cells) until his kit kills it from a cell beside them (geron_killed); then the room is walked
    again without it."""
    gone, rest, dead = set(), set(), set()
    while True:
        wall, slip = set(), set()
        for (px, py) in (powamps or ()):
            if (px, py) in gone:
                continue
            mine = {(px, py)} if (px, py) in rest else {(px, py - j) for j in range(POWAMP_UP)}
            wall |= mine
            if not kit.get("freeze"):
                slip |= mine
        for g in (gerons or ()):
            if g not in dead:
                wall |= geron_cells(g)
        cells, upright = _walk(rm, kit, starts, gates, wall, slip)
        more = {p for p in (powamps or ()) if p not in gone and powamp_killed(rm, kit, p, cells, upright)}
        still = {p for p in (powamps or ()) if p not in gone and p not in rest and p not in more
                 and powamp_frozen_at_rest(kit, p, upright)}
        killed = {g for g in (gerons or ()) if g not in dead and geron_killed(kit, g, cells)}
        if not more and not still and not killed:
            return cells
        gone |= more
        rest |= still
        dead |= killed


def geron_cells(g):
    """A Geron standing on block (x, y) (its yPosition the block's bottom): mf GeronSetCollision makes its column solid
    (CAA_MAKE_SOLID_STOP_ENEMY) at the blocks of y - 1 to y + 2 (from half a block above its foot, one up and two down)
    while it lives, and clears them (CAA_REMOVE_SOLID) when it dies."""
    x, y, _ = g
    return {(x, y + j) for j in (-1, 0, 1, 2)}


def geron_killed(kit, g, cells):
    """Does his kit kill the Geron g = (x, y, kind) from a cell beside its column (his souls fly further; beside it is
    the strict place)? By lane R's rule (m11-soma-elements.md 17, 18) and the lead's (2026-11-21: "Black Panther: Not
    kill Gerons"): a Missile Geron any red soul (`geron_missile`); a Super Missile Geron the super souls and Shadow
    Knight (`geron_super`); both those and a Power Bomb Geron Mandragora's or Bomber Armor's Power Bomb (`pbomb`) and
    the Giant Ghost's touch (`screw`)."""
    kind = g[2]
    if not (kit.get("pbomb") or kit.get("screw") or (kind == "missile" and kit.get("geron_missile"))
            or (kind == "super" and kit.get("geron_super"))):
        return False
    return any((x + dx, y + dy) in cells for (x, y) in geron_cells(g) for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)))


def powamp_frozen_at_rest(kit, p, upright):
    """Round 6 (m8-soma-pickups.md 44): can Cockatrice's beam (kit 'freeze_rest') freeze the Powamp standing on block
    p = (px, py) at rest, from beyond its rising range (5 blocks across, mf powamp.c POWAMP_SAMUS_NEAR)? From an
    upright cell COCK_AWAY columns from its column and COCK_ABOVE rows above its foot's row: the beam's line (souls.c:
    from 8 px before him and 26 px above his feet, 45-56 degrees below the level, eight 16 px boxes 32 px apart) meets it
    there (INFERRED from the beam's figures; not measured on a Powamp)."""
    if not kit.get("freeze_rest"):
        return False
    px, py = p
    return any((px + s * a, py - u) in upright for s in (-1, 1) for a in range(COCK_AWAY[0], COCK_AWAY[1] + 1)
               for u in range(COCK_ABOVE[0], COCK_ABOVE[1] + 1))


def powamp_killed(rm, kit, p, cells, upright):
    """Does his kit kill the Powamp standing on block p = (px, py), from the cells his walk reached (`upright`: those
    he reached standing tall, not sliding)? Killer Mantle (kit 'mantle'): from an upright cell MANTLE_AHEAD blocks to
    either side of its column, in its foot's row or MANTLE_ROWS below (the cape's box against its risen box). The Giant
    Ghost's body (kit 'screw'): from any cell beside its blocks (his body's touch, sliding too). Black Panther's dash
    (kit 'speed'): from an upright cell beside its column at its height (the dash runs upright)."""
    px, py = p
    col = [(px, py - j) for j in range(POWAMP_UP)]
    if kit.get("mantle"):
        for dx in range(MANTLE_AHEAD[0], MANTLE_AHEAD[1] + 1):
            for dy in range(MANTLE_ROWS[0], MANTLE_ROWS[1] + 1):
                if (px - dx, py + dy) in upright or (px + dx, py + dy) in upright:
                    return True
    if kit.get("screw") and any((x + dx, y + dy) in cells for (x, y) in col
                                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
        return True
    if kit.get("speed") and any((x + dx, y) in upright for (x, y) in col[:2] for dx in (-1, 1)):
        return True
    return False


def _walk(rm, kit, starts, gates, wall, slip=frozenset()):
    """walk's one pass with `wall` (the standing Powamps' cells) solid, `slip` (the unfrozen ones') no floor: he can
    neither stand on such a cell nor fall into it (its touch pushes him off sideways). (foot cells reached, those
    reached upright)."""
    w, h, k = rm["w"], rm["h"], rm["k"]
    jump = 99 if kit.get("fly") else (6 if kit.get("dj") else 4)
    reach = 99 if kit.get("fly") else (AIR_DJ if kit.get("dj") else AIR)
    gates = gates or {}
    slide = kit.get("slide")

    def enter(x, y, dx, dy, fx, fy, low=False):
        """Block (x, y) entered moving (dx, dy) by the part of him that was in (fx, fy), sliding when low."""
        if not (0 <= x < w and 0 <= y < h):
            return False
        if (x, y) in wall:
            return False
        if (x, y) in gates and not (kit.get("wave") or dx == -gates[(x, y)] or (fx, fy) in gates):
            return False
        c = k[y * w + x]
        if c == "air" or c == "ladder":
            return True
        if c.startswith("hatch"):
            return opens(kit, int(c[5]))
        if c == "shot":                          # beside or above him any hit; under his feet the dive kick
            if dy > 0:
                return bool(kit.get("kick"))
            if low and dy == 0 and not swing_from(x, y, dx):     # deep in a one-block passage, where no swing
                return bool(kit.get("slide_breaks") or kit.get("bomb") or kit.get("screw"))    # reaches: his slide,
                                                                 # Buer's wheels, the Giant Ghost's body
            return True
        if c == "speed":                         # beside him Black Panther's dash; from below Hippogryph's strike
            return (dy == 0 and bool(kit.get("speed"))) or (dy < 0 and bool(kit.get("speed_below")))
        if c in ("solid", "elev"):
            return False
        return bool(kit.get(c))                  # bomb, missile, pbomb, screw: from any side

    def swing_from(x, y, dx):
        return swing_reaches(rm, x, y, dx)

    def ladder(x, y, low):
        return k[y * w + x] == "ladder" or (not low and y > 0 and k[(y - 1) * w + x] == "ladder")

    best, q, cells = {}, deque(), set()

    def push(s):
        """Queue a state unless one at the same block and form has as much jump left and as little air used: what
        it can do the other can (a dominated state is never needed)."""
        x, y, low, bud, air = s
        fr = best.get((x, y, low))
        if fr is None:
            best[(x, y, low)] = [(bud, air)]
        else:
            for b, a in fr:
                if b >= bud and a <= air:
                    return
            fr[:] = [(b, a) for b, a in fr if not (bud >= b and air <= a)] + [(bud, air)]
        q.append(s)

    for (x, y) in starts:
        for low in (False, True):
            if (not low or slide) and enter(x, y, 0, 0, x, y) and (low or enter(x, y - 1, 0, 0, x, y - 1)):
                push((x, y, low, jump if not low else 0, 0))
    while q:
        x, y, low, bud, air = q.popleft()
        cells.add((x, y))
        on_slip = (x, y + 1) in slip
        ground = not on_slip and not enter(x, y + 1, 0, 1, x, y)
        if ground or ladder(x, y, low):
            bud, air = (jump if not low else 0), 0
        for dx in (-1, 1):                       # sideways, keeping what is left of the jump; in the air at most
            a2 = air if ground or ladder(x, y, low) else air + 1    # `reach` blocks before he lands again
            if a2 <= reach and enter(x + dx, y, dx, 0, x, y, low) and (low or enter(x + dx, y - 1, dx, 0, x, y - 1)):
                push((x + dx, y, low, bud, a2))
        if not ground and not on_slip:           # down: the head goes where the feet were
            push((x, y + 1, low, 0, air))
        if bud > 0 and (enter(x, y - 1, 0, -1, x, y) if low else enter(x, y - 2, 0, -1, x, y - 1)):
            push((x, y - 1, low, bud - 1, air))  # up: the feet go where the head was
        if slide:
            if low and enter(x, y - 1, 0, -1, x, y):
                push((x, y, False, bud, air))    # stand up
            elif not low:
                push((x, y, True, bud, air))     # slide (on the ground or in the air)
    return cells, {(x, y) for (x, y, low) in best if not low}


def swing_reaches(rm, x, y, dx):
    """A place within SWING_REACH blocks back along row y from block (x, y) (toward -dx, where he comes from) with
    room for him upright, from which his swing reaches it."""
    w, k = rm["w"], rm["k"]
    for j in range(1, SWING_REACH + 1):
        cx = x - dx * j
        if not 0 <= cx < w or k[y * w + cx] == "solid":
            return False
        if y > 0 and k[y * w + cx] in ("air", "ladder") and k[(y - 1) * w + cx] in ("air", "ladder"):
            return True
    return False


def deep_shot(rm):
    """Whether the room has a beam block in a one-block passage (solid above it) that no swing reaches from one side
    or the other: only such a room's walk depends on the slide, Buer or the Giant Ghost for it (room_uses)."""
    w, h, k = rm["w"], rm["h"], rm["k"]
    if "memo_deep" not in rm:
        rm["memo_deep"] = any(k[y * w + x] == "shot" and k[(y - 1) * w + x] == "solid"
                              and not (swing_reaches(rm, x, y, 1) and swing_reaches(rm, x, y, -1))
                              for y in range(1, h) for x in range(w))
    return rm["memo_deep"]


def door_cells(d, rm):
    xs = range(max(0, d["x"][0] - 1), min(rm["w"], d["x"][1] + 2))
    return {(x, y) for x in xs for y in range(max(0, d["y"][0]), min(rm["h"], d["y"][1] + 1))}


# ---------------------------------------------------------------- the station as rooms joined by doors

def area_connections(rom):
    """{(area, door): destination area} from the image's sAreaConnections (3-byte records ending at 0xFF)."""
    o = struct.unpack_from("<I", rom, CONN_LITERAL - 0x08000000)[0] - 0x08000000
    out = {}
    while rom[o] != 0xFF:
        out[(rom[o], rom[o + 1])] = rom[o + 2]
        o += 3
    return out


def room_gates(rom):
    """{(area, room): {(x, y): side}}: every gate of the rooms' default sprite lists (mf RoomEntryRom +0x20, the
    spriteset +0x24; 3-byte entries y, x, slot ending at 0xFF; a slot over 0x10 names spriteset entry (slot - 1) & 15
    and its low nibble is the gate's type, gate.c: 1 and 3 its switch on the left, 2 and 4 on the right; others are the
    habitation deck's gate, opened by the animals' event: not counted). A gate stands on its block and is solid four
    blocks up (GateSetCollision)."""
    names = _enum(_ref("include", "constants", "sprite.h"), "PrimarySpriteId")
    gate = next(v for v, n in names.items() if n == GATE_SPRITE)
    u32 = lambda a: struct.unpack_from("<I", rom, a - 0x08000000)[0]  # noqa: E731
    out = {}
    for a in range(7):
        for r in range(ROOMS[a]):
            e = u32(ROOM_PTRS + 4 * a) - 0x08000000 + 0x3C * r
            p = struct.unpack_from("<I", rom, e + 0x20)[0]
            if p < 0x08000000:
                continue
            sp = u32(SPRITESETS + 4 * rom[e + 0x24]) - 0x08000000
            ids = []
            for i in range(15):
                if rom[sp + 2 * i] == 0:
                    break
                ids.append(rom[sp + 2 * i])
            q = p - 0x08000000
            for i in range(24):
                y, x, slot = rom[q + 3 * i:q + 3 * i + 3]
                if y == 0xFF:
                    break
                s = slot & 0x7F
                if s <= 0x10 or (s - 1) % 16 >= len(ids) or ids[(s - 1) % 16] != gate or (s & 0xF) not in (1, 2, 3, 4):
                    continue
                side = -1 if s & 0xF in (1, 3) else 1
                g = out.setdefault((a, r), {})
                for yy in range(y - 3, y + 1):
                    g[(x, yy)] = side
    return out


def room_sprites(rom, sprite):
    """{(area, room): {(x, y)}}: the blocks of every placement of primary sprite `sprite` (its mf name) in any of the
    room's three sprite lists (mf RoomEntryRom: the default +0x20 with its spriteset +0x24, the first event's +0x28 /
    +0x2C, the second's +0x30 / +0x34; a slot over 0x10 names spriteset entry (slot - 1) % 16, bit 7 hidden, mf
    sprite.c SpriteInitPrimary). A sprite stands on its block's bottom (yPosition = its block's + one block)."""
    names = _enum(_ref("include", "constants", "sprite.h"), "PrimarySpriteId")
    sid = next(v for v, n in names.items() if n == sprite)
    u32 = lambda a: struct.unpack_from("<I", rom, a - 0x08000000)[0]  # noqa: E731
    out = {}
    for a in range(7):
        for r in range(ROOMS[a]):
            e = u32(ROOM_PTRS + 4 * a) - 0x08000000 + 0x3C * r
            for po, so in ((0x20, 0x24), (0x28, 0x2C), (0x30, 0x34)):
                p = struct.unpack_from("<I", rom, e + po)[0]
                if p < 0x08000000:
                    continue
                sp = u32(SPRITESETS + 4 * rom[e + so]) - 0x08000000
                ids = []
                for i in range(15):
                    if rom[sp + 2 * i] == 0:
                        break
                    ids.append(rom[sp + 2 * i])
                q = p - 0x08000000
                for i in range(24):
                    y, x, slot = rom[q + 3 * i:q + 3 * i + 3]
                    if y == 0xFF:
                        break
                    s = slot & 0x7F
                    if s > 0x10 and (s - 1) % 16 < len(ids) and ids[(s - 1) % 16] == sid:
                        out.setdefault((a, r), set()).add((x, y))
    return out


def boss_rooms(rom):
    """{(area, room): need}: the rooms of the bosses the logic asks a need of (round 6's playtest batch): Mega-X's (the
    Mega Core-X's spot, MARS's major location list as tools/soma_pickups.py MAJOR_IDS has it) the charged swing; the
    rooms whose sprite lists hold B.O.X. or X-B.O.X. (BOX_SPRITES, read) the dive kick."""
    out = {(a, r): "charged" for m in SP.MAJOR_IDS if m and m[2] == "Mega Core-X" for a, r in [m[:2]]}
    for name in BOX_SPRITES:
        for room in room_sprites(rom, name):
            out[room] = "kicker"
    return out


GERON_KINDS = (("PSPRITE_GERON_MISSILE_", "missile"), ("PSPRITE_GERON_SUPER_MISSILE_", "super"),
               ("PSPRITE_GERON_POWER_BOMB_", "pbomb"))


def room_gerons(rom):
    """{(area, room): {(x, y, kind)}}: the Gerons of every sprite list of every room (room_sprites), by kind: mf's
    Missile Gerons 1-3, Super Missile Gerons 1-8, Power Bomb Gerons 1-8 (sprite.h, read at run time)."""
    names = _enum(_ref("include", "constants", "sprite.h"), "PrimarySpriteId").values()
    out = {}
    for prefix, kind in GERON_KINDS:
        for n in sorted(x for x in names if x.startswith(prefix)):
            for room, blocks in room_sprites(rom, n).items():
                out.setdefault(room, set()).update((x, y, kind) for x, y in blocks)
    return out


@functools.lru_cache(maxsize=None)
def super_souls():
    """The red souls whose hit carries Fusion's super missile's weakness (src/soma/combat.c SUPER_SOULS: equipped
    bytes, Aria's index + 1; read from the unit's source at run time), as (kind, index)."""
    with open(os.path.join(projconfig.ROOT, "src", "soma", "combat.c"), encoding="utf-8") as f:
        src = f.read()
    m = re.search(r"SUPER_SOULS\[\d+\]\s*=\s*\{([^}]*)\}", src)
    if not m:
        raise LogicError("src/soma/combat.c has no SUPER_SOULS")
    return tuple(("red soul", int(v) - 1) for v in m.group(1).split(",") if v.strip())


def station(rom):
    """The model of the whole station: rooms, door lists (each with its hatch level and whether it is an elevator's),
    area connections, gates, Powamps and elevator platforms."""
    W = {"rooms": rooms(rom), "doors": {a: fusion_doors.doors(rom, a) for a in range(7)},
         "conn": area_connections(rom), "gates": room_gates(rom), "powamps": room_sprites(rom, POWAMP_SPRITE),
         "gerons": room_gerons(rom), "plat": {}, "boss": boss_rooms(rom)}
    W["uses"] = {}
    for (a, r), rm in W["rooms"].items():
        w = rm["w"]
        W["plat"][(a, r)] = {(i % w, i // w - 1) for i, c in enumerate(rm["k"]) if c == "elev"}
        W["uses"][(a, r)] = room_uses(rm, (a, r) in W["gates"], (a, r) in W["powamps"], (a, r) in W["gerons"])
    for a, ds in W["doors"].items():
        for d in ds:
            rm = W["rooms"].get((a, d["room"]))
            d["elev"] = d["x"][1] - d["x"][0] + 1 != 1
            if rm is None:                       # a record of no room (room 255): never arrived at
                d["level"] = 99
                continue
            lv = [int(rm["k"][y * rm["w"] + x][5]) for (x, y) in door_cells(d, rm)
                  if rm["k"][y * rm["w"] + x].startswith("hatch")]
            d["level"] = max(lv) if lv else 0
    return W


LIQUIDS = (1, 2, 3, 4)                       # mf RoomEffect: water, lava, lava with heat haze, acid


def room_liquids(rom):
    """{(area, room): its liquid's top row} for every room whose entry names a liquid (mf RoomEntryRom +0x37 effect,
    +0x38 effectY in blocks, 0xFF none; room.c: the line is the block's top). The ROM's line: a room whose water an
    event lowers (Sector 4's pump) has it at its higher place, the safe side."""
    u32 = lambda a: struct.unpack_from("<I", rom, a - 0x08000000)[0]  # noqa: E731
    out = {}
    for a in range(7):
        for r in range(ROOMS[a]):
            e = u32(ROOM_PTRS + 4 * a) - 0x08000000 + 0x3C * r
            if rom[e + 0x37] in LIQUIDS and rom[e + 0x38] != 0xFF:
                out[(a, r)] = rom[e + 0x38]
    return out


def passages(W, kit=None):
    """{(area, room): {(x, y)}}: the one-block passages of every room (lane PB, batch 15): the cells his walk reaches
    from the room's doors only in his low form (`kit`, default every soul) with solid clipdata on both sides across (a
    breakable block is no wall: it is broken first): above and below (a passage across) or left and right (a shaft).
    The Giant Bat goes through them as the slide does (GATE_SOULS "slide"; soma.c bat_passage shrinks it there)."""
    if kit is None:
        kit = {g: True for g in GATE_SOULS}
        kit.update(slide_breaks=True, wave=True, levels=frozenset({1, 2, 3, 4}), charged=True, geron_missile=True,
                   geron_super=True, dj=True, kick=True, kicker=True, fly=True, speed_below=True)
    out = {}
    for (a, r), rm in W["rooms"].items():
        starts = set()
        for d in W["doors"][a]:
            if d["room"] == r:
                starts |= set(door_cells(d, rm))
        if not starts:
            continue
        cells, upright = _walk(rm, kit, starts, W["gates"].get((a, r)), set(), set())
        w, h, k = rm["w"], rm["h"], rm["k"]

        def op(x, y):
            return 0 <= x < w and 0 <= y < h and k[y * w + x] in ("air", "ladder")

        def so(x, y):
            return not (0 <= x < w and 0 <= y < h) or k[y * w + x] in ("solid", "elev")
        got = {(x, y) for (x, y) in cells - upright
               if op(x, y) and ((so(x, y - 1) and so(x, y + 1)) or (so(x - 1, y) and so(x + 1, y)))}
        if got:
            out[(a, r)] = got
    return out


def wet_passage_rooms(rom, W=None):
    """["area/room"]: the rooms with a one-block passage (passages) in their liquid (room_liquids: a cell at or under
    the liquid's top row). The Giant Bat flies in a liquid only with Skula (combat.c guard_step, soma.c), so there the
    logic asks Skeleton Blaze, or the Giant Bat with Skula (world.py _soma_morph)."""
    W = W or station(rom)
    liq = room_liquids(rom)
    return sorted("%d/%d" % ar for ar, cells in passages(W).items()
                  if ar in liq and any(y >= liq[ar] for (_, y) in cells))


def room_uses(rm, gated, powamps=False, gerons=False):
    """The parts of a kit a walk of this room can depend on (its cache key, world_reach): the moves always, a breakable
    kind only where the room has it, the hatch levels it has, the Wave Beam where it has a gate, what kills a Powamp
    where it has one."""
    present = set(rm["k"])
    uses = ["slide", "dj", "fly"]
    uses += [k for k in ("bomb", "missile", "pbomb", "screw") if k in present]
    uses += ["kick"] if "shot" in present else []
    uses += ["slide_breaks", "bomb", "screw"] if "shot" in present and deep_shot(rm) else []
    uses += ["speed", "speed_below"] if "speed" in present else []
    uses += ["wave"] if gated else []
    uses += ["mantle", "screw", "speed", "freeze", "freeze_rest"] if powamps else []
    uses += ["geron_missile", "geron_super", "pbomb", "screw"] if gerons else []
    return tuple(uses), frozenset(int(c[5]) for c in present if c.startswith("hatch"))


def link(W, a, d):
    """Where door d of area a leads: (area, door), or None."""
    na = W["conn"].get((a, d["index"]), a) if d["type"] & 0xF == 1 else a
    if na > 6 or d["dst_door"] >= len(W["doors"][na]):
        return None
    return (na, d["dst_door"])


def world_reach(W, kit, start, stop_rooms=(), cache=None):
    """The station walked from `start` (area, door: just come in through it) with `kit`: {(area, room): foot cells}
    and the arrival before each arrival (a route). A room of stop_rooms is reached but not passed (a boss not yet
    beaten). cache: {(area, door, the parts of the kit the room uses, its hatch levels open): cells} across calls."""
    prev, q, cells = {start: None}, deque([start]), {}
    while q:
        a, di = q.popleft()
        d = W["doors"][a][di]
        r = d["room"]
        rm = W["rooms"].get((a, r))
        if rm is None or not opens(kit, d["level"]):
            continue
        plat = W["plat"].get((a, r), set())
        uses, lv = W["uses"][(a, r)] if "uses" in W else (tuple(sorted(k for k in kit if k not in ("levels", "level"))),
                                                          frozenset(range(1, 5)))
        ck = (a, di, tuple(bool(kit.get(k)) for k in uses), frozenset(n for n in lv if opens(kit, n)))
        if cache is not None and ck in cache:
            got = cache[ck]
        else:
            st = door_cells(d, rm) | (plat if d["elev"] else set())
            got = walk(rm, kit, st, W["gates"].get((a, r)), W.get("powamps", {}).get((a, r)),
                       W.get("gerons", {}).get((a, r)))
            if cache is not None:
                cache[ck] = got
        cells.setdefault((a, r), set()).update(got)
        need = W.get("boss", {}).get((a, r))
        if (a, r) in stop_rooms or (need and not kit.get(need)):
            continue                             # a boss not yet beaten (or not beatable with this kit)
        for o in W["doors"][a]:
            if o["room"] != r or not opens(kit, o["level"]):
                continue
            if door_cells(o, rm) & got or (o["elev"] and got & plat):
                n = link(W, a, o)
                if n and n not in prev:
                    prev[n] = (a, di)
                    q.append(n)
    return cells, prev


def route(W, prev, room):
    """The rooms from the start to the first arrival into `room` (area, room), as 'A/R' strings; None if not reached."""
    end = next((s for s in prev if (s[0], W["doors"][s[0]][s[1]]["room"]) == room), None)
    if end is None:
        return None
    out = []
    while end is not None:
        out.append("%d/%d" % (end[0], W["doors"][end[0]][end[1]]["room"]))
        end = prev[end]
    return out[::-1]


def start_door(name=START):
    with open(os.path.join(projconfig.ROOT, "crossings", "fusion.json"), encoding="utf-8") as f:
        for a in json.load(f)["arrivals"]:
            if a["name"] == name:
                return (a["area"], a["door"])
    raise LogicError("no arrival %s in crossings/fusion.json" % name)


def level_rooms():
    """[(level, (area, room))]: MARS's security rooms, from its location list (read at run time, nothing kept)."""
    return [(LEVELS[m["source"]], (m["area"], m["room"])) for m in SP.locations()["major_locations"]
            if m["source"] in LEVELS]


def wave_ids(nm, built=WAVE_BUILT):
    """The (kind, index) of the Wave Beam's souls that count, from Aria's names by kind (soma_pickups.names): listed
    by the lead and built (`built`; the Reading of 2026-11-19)."""
    want = set(WAVE) & set(built)
    return {(k, i) for k in ("red soul", "blue soul") for i, n in nm[k].items() if n in want}


def wave_souls(aria, built=WAVE_BUILT):
    return wave_ids(SP.names(aria), built)


def kit_of(owned, levels=(), wave=frozenset(), kick_breaks=None, slide_breaks=None):
    """His kit from what he owns: which blocks his souls break, Malphas's double jump, the dive kick (Kicker Skeleton,
    after the double jump) as a beam-block breaker under him once built, his slide (Skeleton Blaze) as one in a
    one-block passage once built, his logical Wave Beam, the security levels."""
    kit = {g: any(x in owned for x in v) for g, v in GATE_SOULS.items()}
    kit["dj"] = MALPHAS in owned
    kit["kick"] = (DIVE_KICK_BREAKS if kick_breaks is None else kick_breaks) and kit["dj"] and KICKER in owned
    kit["slide_breaks"] = (SLIDE_BREAKS if slide_breaks is None else slide_breaks) and SLIDER in owned
    kit["wave"] = any(x in owned for x in wave)
    kit["levels"] = frozenset(levels)
    kit["charged"] = CHARGED_SWING in owned           # round 6's playtest batch: the bosses' needs (NEEDS)
    kit["kicker"] = KICKER in owned and MALPHAS in owned
    # round 6's second small batch (m8-soma-pickups.md 49): the Gerons. A Missile Geron takes any red soul's hit. A
    # Super Missile Geron the super souls (combat.c SUPER_SOULS) and Shadow Knight (blue soul 13, the lead's 18th).
    # Lane PB (2026-11-22): a red soul owned, no longer always (the opening's Winged Skeleton is the playtest mode's
    # from New, in `before`'s start, and no randomizer Soma's)
    kit["geron_missile"] = any(x in owned for x in HIT_SOULS)
    kit["geron_super"] = any(x in owned for x in super_souls() + (SHADOW_KNIGHT,))
    return kit


def gather(W, spots, gets, start_things, start, levels_at, wave=frozenset(), skip=(), stop_rooms=(), kick_breaks=None,
           slide_breaks=None):
    """What he gathers walking the station from `start`, until nothing more is reached: every row of `spots` whose
    place he reaches (a tank's block, or the block under it for his head; an ability or event spot: its room) but
    those of `skip`, and every security level whose room (levels_at: [(level, room)]) he reaches. Returns (rows
    gathered, owned, levels, cells, prev)."""
    owned, levels, rows, cache = set(start_things), set(), set(), {}
    while True:
        kit = kit_of(owned, levels, wave, kick_breaks, slide_breaks)
        cells, prev = world_reach(W, kit, start, stop_rooms, cache)
        more = False
        for k, s in enumerate(spots):
            need = W.get("boss", {}).get((s["area"], s["room"]))
            if k not in rows and k not in skip and spot_reached(s, cells) and (not need or kit.get(need)):
                rows.add(k)
                owned |= set(gets[k])
                more = True
        for lv, room in levels_at:
            if lv not in levels and room in cells:
                levels.add(lv)
                more = True
        if not more:
            return rows, owned, levels, cells, prev


# ---------------------------------------------------------------- the story's deal (round 4) and the rule

def story_index(spot):
    names = [m[2] if m else None for m in SP.MAJOR_IDS]
    if spot not in names:
        raise LogicError("%s is not a story spot" % spot)
    return names.index(spot), names


def kit_before(spots, gets, start, spot):
    """The kit once every story spot before `spot` (MARS's list order) is behind him, with the Quarantine Bay's spot
    (Malphas, on the way to Arachnus) and what he owns from New (`start`): which gates his souls break, Malphas's
    double jump, and the security level (MARS's levels 1-4 sit in its list among the story spots). gets[k] are row
    k's things as (kind, index). The story's deal (how tools/soma_pickups.py deals), not the walk."""
    upto, names = story_index(spot)
    level = sum(1 for i, m in enumerate(SP.MAJOR_IDS) if m is None and i < upto)
    owned = set(start)
    for k, s in enumerate(spots):
        if (s.get("spot") and s["spot"] in names[:upto]) or ((s["area"], s["room"]) == SP.QUARANTINE_BAY and "x" in s):
            owned |= set(gets[k])
    kit = {g: any(x in owned for x in v) for g, v in GATE_SOULS.items()}
    kit["dj"] = MALPHAS in owned
    kit["level"] = level
    return kit


def story_before(spots, spot):
    """Row indexes the story's deal reaches before `spot`: the ability rows before it in MARS's list, and every
    other row of a sector the story visits before the spot's sector (soma_pickups.VISIT)."""
    upto, names = story_index(spot)
    boss = next(s for s in spots if s.get("spot") == spot)
    out = []
    for k, s in enumerate(spots):
        if s is boss:
            continue
        if s.get("spot") and s["spot"] in names:
            if names.index(s["spot"]) < upto:
                out.append(k)
        elif SP.VISIT[s["area"]] < SP.VISIT[boss["area"]]:
            out.append(k)
    return out


def meets(spots, gets, heavy, rows, room_ok):
    """The rows of `rows` that hold a heavy weapon (an index of `heavy`) and whose place he reaches (room_ok(row)
    true). [(row index, weapon index)]."""
    return [(k, n) for k in rows for kind, n in gets[k] if kind == "weapon" and n in heavy and room_ok(k)]


def need_rows(need, gets, rows, start=()):
    """The rows of `rows` (and "New", None, for what he owns from New: `start`) that give a need of NEEDS: `charged`
    the charged swing; `kicker` Kicker Skeleton and Malphas, both wanted (an empty list unless both are given).
    [(row index or None, thing)] by row."""
    if need == "charged":
        return [(k, CHARGED_SWING) for k in sorted(rows) if CHARGED_SWING in gets[k]]
    if need == "kicker":
        out = []
        for thing in (KICKER, MALPHAS):
            got = [(None, thing)] if thing in start else [(k, thing) for k in sorted(rows) if thing in gets[k]]
            if not got:
                return []
            out += got[:1]
        return out
    raise LogicError("no such need %r" % need)


def heavy_weapons(aria):
    """Aria's weapon indexes of the heavy class, read from the user's Aria ROM."""
    base = ARIA_WEAPONS - 0x08000000
    return {i for i in range(59) if aria[base + 28 * i + 8] == HEAVY}


def spot_reached(s, cells):
    c = cells.get((s["area"], s["room"]))
    if not c:
        return False
    return "x" not in s or (s["x"], s["y"]) in c or (s["x"], s["y"] + 1) in c     # his feet or his head on it


def before(W, seed, aria, spot, wave=None, kick_breaks=None, slide_breaks=None):
    """The walk with the kit gathered before `spot`: its row gives nothing and its room is a dead end."""
    spots = seed["spots"]
    gets = SP.resolve_gets(seed, aria)
    boss = next(k for k, s in enumerate(spots) if s.get("spot") == spot)
    # the playtest mode's new game keeps the opening's soul (lane PB: only the randomizer's drops it)
    return gather(W, spots, gets, SP.resolve_start(seed, aria) + [OPENING_SOUL], start_door(), level_rooms(),
                  wave_souls(aria) if wave is None else wave, skip={boss},
                  stop_rooms={(spots[boss]["area"], spots[boss]["room"])}, kick_breaks=kick_breaks,
                  slide_breaks=slide_breaks), gets


def check(seed=None, fusion=None, aria=None, W=None):
    """The rule against the seed: for each spot of NEEDS, its need (round 6's playtest batch: the charged swing for
    Mega-X, the dive kick for X-B.O.X.'s Wave Core-X; B.O.X.'s room is passed only with the kick) given at rows he
    reaches from his start through the rooms with what he gathers on the way, before the spot (or from New). Returns
    {spot: (kit, [(row number, 0 for New, thing's name, where)])}; LogicError if a rule is not met."""
    seed = seed or SP.load()
    aria = aria or SP.aria_rom()
    W = W or station(fusion or fusion_base.rom("mars"))
    nm = SP.names(aria)
    spots = seed["spots"]
    start = SP.resolve_start(seed, aria)
    out = {}
    for spot, need in NEEDS.items():
        (rows, owned, levels, cells, prev), gets = before(W, seed, aria, spot)
        kit = kit_of(owned, levels, wave_souls(aria))
        ok = need_rows(need, gets, rows, start)
        if not ok:
            raise LogicError("%s needs %s before it: not given where he reaches before it through the rooms (%d rows "
                             "reached; kit %r)" % (spot, NEED_WORDS[need], len(rows), kit))
        out[spot] = (kit, [(0 if k is None else k + 1, SP.SPECIAL[t[1]][0] if t[0] == "special" else nm[t[0]][t[1]],
                            "from New" if k is None else SP.where(spots[k])) for k, t in ok])
    return out


# ---------------------------------------------------------------- the Sector 4-5 tube's ends

def tube_ends(W, names=("s4-s5-tube-s4", "s4-s5-tube-s5")):
    """For each end (crossings/fusion.json's arrival of that name): from its door, which other doors of its room each
    Speed Booster kit reaches (with everything else in his kit): {name: {kit name: [door index, ...]}}."""
    with open(os.path.join(projconfig.ROOT, "crossings", "fusion.json"), encoding="utf-8") as f:
        arr = {a["name"]: a for a in json.load(f)["arrivals"]}
    base = {g: True for g in GATE_SOULS}
    base.update(dj=True, kick=True, slide_breaks=SLIDE_BREAKS, wave=True, levels=frozenset({1, 2, 3, 4}))
    kits = {"neither": dict(base, speed=False, speed_below=False), "Black Panther": dict(base, speed_below=False),
            "Hippogryph": dict(base, speed=False), "both": dict(base)}
    out = {}
    for name in names:
        e = arr[name]
        d = W["doors"][e["area"]][e["door"]]
        rm = W["rooms"][(e["area"], d["room"])]
        res = {}
        for kn, kit in kits.items():
            got = walk(rm, kit, door_cells(d, rm), W["gates"].get((e["area"], d["room"])),
                       W.get("powamps", {}).get((e["area"], d["room"])), W.get("gerons", {}).get((e["area"], d["room"])))
            res[kn] = [o["index"] for o in W["doors"][e["area"]] if o["room"] == d["room"] and o is not d
                       and door_cells(o, rm) & got]
        out[name] = {"area": e["area"], "room": d["room"], "door": e["door"], "ways": res}
    return out


def main(argv):
    if len(argv) < 2 or argv[1] not in ("check", "route", "tube"):
        print(__doc__)
        return 2
    if argv[1] == "tube":
        for name, v in tube_ends(station(fusion_base.rom("mars"))).items():
            print("%s (room %d/%d, door %d):" % (name, v["area"], v["room"], v["door"]))
            for kn, ds in v["ways"].items():
                print("   %-14s doors %s" % (kn, ds))
        return 0
    if argv[1] == "route":
        seed = SP.load(argv[4] if len(argv) > 4 else None)
        aria = SP.aria_rom()
        W = station(fusion_base.rom("mars"))
        (rows, owned, levels, cells, prev), gets = before(W, seed, aria, "Mega Core-X")
        r = route(W, prev, (int(argv[2]), int(argv[3])))
        print(" ".join(r) if r else "not reached before Mega-X")
        return 0 if r else 1
    seed = SP.load(argv[2] if len(argv) > 2 else None)
    try:
        res = check(seed)
    except LogicError as e:
        print("FAIL", e)
        return 1
    for spot, (kit, rows) in res.items():
        print("OK %s needs %s; the kit gathered before it: %s" % (spot, NEED_WORDS[NEEDS[spot]], kit))
        for r in rows:
            print("   row %d %s (%s)" % r)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
