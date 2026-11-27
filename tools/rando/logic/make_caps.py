#!/usr/bin/env python3
"""The capability tables (docs/design/m14-logic.md 6): what each hero uses, in the other hero's world, for each of
that world's requirements. A build-time tool; writes tools/rando/logic/data/capabilities.json.

    python3 tools/rando/logic/make_caps.py

A hero in its own world needs no table (Samus on the station, Soma in the castle: the requirement's own item). A
requirement on a world item (keycards, Infant Metroids, the books) is the item itself for either hero. Everything
else a foreign hero meets goes through its table; a requirement the table does not name is false for that hero.
Sources, kept single: Soma on the station from tools/soma_logic.py (GATE_SOULS, the Wave Beam's souls, the super
souls, the bosses' needs; the lead's rules, 00-lead-directives.md) with the soul names read from the user's Aria ROM
(only their indexes are written); Samus in the castle from tools/samus_random.py's EQUIV.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from rando.logic import expr as X  # noqa: E402

CHARGED_SWING = "aria.charged_swing"         # the Soma mode's charged swing (soma_pickups SPECIAL 0), his item
GALAMOTH = ("ability soul", 5)              # src/soma/life.c (Aria's name for ability soul 5, read from the ROM)
SKULA = ("yellow soul", 1)                  # yellow soul 1 (aria.702)
SLIDER = ("ability soul", 1)                # Skeleton Blaze, his slide
GIANT_BAT = ("blue soul", 2)                # the Giant Bat
# 2026-11-23, the lead: "Hippogryph should be logically required for vertical speed booster blocks". The station's
# rooms (Fusion area/room) by their Speed Booster blocks, as tools/spikes/hero-gates/speed_below.py classes them from
# the user's vanilla ROM (m8-soma-pickups.md 26; INFERRED, a block-grid model; room numbers only): blocks struck from
# straight below (Hippogryph's strike) and blocks beside a place he stands (Black Panther's dash). world.py
# _soma_speed asks Hippogryph where a room has only the first, both souls where it has both (the safe side).
SPEED_ROOMS = {
    "below": ["0/17", "0/69", "0/73", "0/77", "1/40", "1/47", "3/0", "3/3", "3/9", "3/28", "3/30", "3/35", "4/9",
              "4/23", "4/33", "5/4", "5/7", "5/15", "5/27", "5/42", "5/50", "6/5", "6/9", "6/14", "6/38", "6/39"],
    "beside": ["0/7", "0/23", "0/73", "2/55", "3/3", "3/9", "4/6", "4/19", "4/20", "4/33", "4/38", "5/4", "5/27",
               "5/42", "5/50", "6/5", "6/9", "6/14", "6/38", "6/39"]}


def code(kind, i):
    """Aria's (kind, index) as soma_logic writes them, to Fuse's item code (type << 8 | index; VERIFIED against
    fuse-logic.md 3.3: Giant Bat blue 2 = 602, Malphas ability 2 = 803, Undine yellow 0 = 701, Devil blue 18 = 612)."""
    base = {"red soul": 0x501, "blue soul": 0x600, "yellow soul": 0x701, "ability soul": 0x801, "weapon": 0x300}[kind]
    return "aria.%03x" % (base + i)


def any_code(things):
    return X.any_of(*[X.res(code(*t)) for t in sorted(set(things))])


def soma_on_station():
    import soma_logic as L
    import soma_pickups as SP
    G = {k: any_code(v) for k, v in L.GATE_SOULS.items()}
    aria = SP.aria_rom()
    wave = any_code(L.wave_souls(aria))
    sup = any_code(L.super_souls() + (L.SHADOW_KNIGHT,))
    dj = X.res(code(*L.MALPHAS))
    kicker = X.all_of(X.res(code(*L.KICKER)), dj)
    charged = X.res(CHARGED_SWING)
    hit = any_code(L.HIT_SOULS)                    # lane PB: every red soul with a hit (a Geron is a sprite)
    hi_jump = X.any_of(dj, G["fly"])
    galamoth, skula = X.res(code(*GALAMOTH)), X.res(code(*SKULA))
    t = {
        "fusion.MorphBall": G["slide"],                    # one-block passages: Skeleton Blaze, the Giant Bat's form
        # lane PB, batch 15 (the lead, 2026-11-26: "Logic should count bat"): in a room whose one-block passage lies in
        # its liquid (world.py _soma_morph, MORPH_WET_ROOMS) the Giant Bat flies only with Skula
        "fusion.MorphBall.wet": X.any_of(X.res(code(*SLIDER)), X.all_of(X.res(code(*GIANT_BAT)), skula)),
        "fusion.MorphBallBombData": G["bomb"],             # bomb blocks: Buer, Mandragora, Bomber Armor
        "fusion.PowerBombData": G["pbomb"], "fusion.PowerBombs": G["pbomb"],   # Mandragora, Bomber Armor
        "fusion.MissileData": G["missile"], "fusion.Missiles": G["missile"],   # missile blocks: the red souls
        #                                                  that reach one from every side (soma_logic MISSILE_SOULS)
        "fusion.SuperMissileData": sup,                    # Super Missile Gerons: the super souls, Shadow Knight
        "fusion.IceMissileData": G["freeze"], "fusion.IceBeam": G["freeze"],   # freezing: Catoblepas, Cockatrice
        "fusion.DiffusionMissileData": G["missile"],       # ASSUMED: as a missile (no soul is his diffusion yet)
        "fusion.ChargeBeam": charged,                      # his charge beam is the charged swing (round 6, B1)
        "fusion.WideBeam": True, "fusion.PlasmaBeam": True,    # ASSUMED: his weapons do a beam's killing
        "fusion.WaveBeam": wave,                           # his logical Wave Beam: the twelve souls (2026-11-19)
        "fusion.Hi-Jump": hi_jump,                         # higher ledges: Malphas (6 blocks), or flight
        "fusion.SpaceJump": G["fly"],                      # flight: the Giant Bat, Hippogryph
        "fusion.SpeedBooster": G["speed"],                 # Speed Booster blocks beside him: Black Panther
        "fusion.SpeedBooster.below": G["speed_below"],     # struck from straight below: Hippogryph (SPEED_ROOMS)
        "fusion.SpeedBooster.both": X.all_of(G["speed"], G["speed_below"]),   # a room of both kinds: the safe side
        "fusion.ScrewAttack": G["screw"],                  # Screw Attack blocks and kills: the Giant Ghost
        # lane PB (the lead, 2026-11-24: "Giant Ghost shouldn't work underwater in the station without Skula"): in a
        # room of water (world.py _soma_water) the Giant Ghost and Skula
        "fusion.ScrewAttack.water": X.all_of(G["screw"], skula),
        # 2026-11-23, the lead: "Match the game" (src/soma/life.c, xpar.c soma_blue_x; m16-web-page.md 11.4): Galamoth
        # stops heat and cold damage and lets the Ice-X be absorbed; Galamoth with Skula stops lava damage; Skula is
        # his way under water. The Varia Suit is Galamoth (heat rooms, cold rooms, the Ice-X); the Gravity Suit is
        # Galamoth with Skula (lava, and where the database cannot tell), Skula where it is water (world.py
        # _soma_gravity: "fusion.GravitySuit.water"); the damages those souls stop are asked of him (world.py
        # Ctx.damage). Any other damage is not counted for him (his own HP).
        "fusion.VariaSuit": galamoth,
        "fusion.GravitySuit": X.all_of(galamoth, skula),
        "fusion.GravitySuit.water": skula,
        "fusion.dmg.HeatDamage": galamoth, "fusion.dmg.ColdDamage": galamoth, "fusion.dmg.BlueXDamage": galamoth,
        "fusion.EnergyTank": True,                         # his own HP; counts not asked
        # templates the item rows would get wrong for him
        "fusion.tpl.Can Use Bombs": G["bomb"],             # his bombs need no slide first
        "fusion.tpl.Can Use Power Bombs": G["pbomb"],
        "fusion.tpl.Can Use Springball": False,            # ASSUMED: no jump from the slide
        "fusion.tpl.Can Kill Geron": hit,                  # a Missile Geron: any red soul with a hit (none from New)
        "fusion.tpl.Can Kill Purple Geron": X.any_of(sup, G["pbomb"], G["screw"]),   # lane R's rule, round 6
        "fusion.tpl.Can Kill PB Geron": X.any_of(G["pbomb"], G["screw"]),
        "fusion.tpl.Can Kill Stabilizer Geron": hit,       # ASSUMED: a missile-weak Geron (any red soul with a hit)
        "fusion.tpl.Can Freeze Enemies With Any Weapon": G["freeze"],
        "fusion.tpl.Can Kill Tough Beam-Weak Enemy": True,         # ASSUMED: his weapons
        "fusion.tpl.Can Kill Tough Beam-Resistant Enemy": True,    # ASSUMED
        "fusion.tpl.Can Kill Tough Underwater Beam-Resistant Enemy": True,   # ASSUMED
        "fusion.tpl.Can Kill Gadora": True,                # ASSUMED
    }
    # A boss's need gates its whole room (the lead, 2026-11-21): the fight's requirement for him is his need only;
    # the others are beaten when their room is reached (soma_logic's model).
    bosses = {e: True for e in ("Arachnus", "ChargeCore-X", "Zazabi", "Serris", "Yakuza", "Nettori", "Wide X",
                                "Nightmare", "Ridley", "OmegaMetroid", "SA-X")}
    bosses["VariaCore-X"] = charged                      # Mega-X: the charged swing only (2026-11-21)
    bosses["B.O.X."] = kicker                            # B.O.X. and X-B.O.X.: the dive kick (2026-11-21)
    bosses["X-B.O.X."] = kicker
    soma_items = sorted({k for v in list(t.values()) + list(bosses.values()) if isinstance(v, dict)
                         for (kind, k) in X.terms(v) if kind == "r"})
    return t, {"fusion.event." + k: v for k, v in bosses.items()}, soma_items


def soma_heights():
    """{"from|to": "hi" or "fly"} (make_heights.py; "dj", Malphas alone in the model, is asked as "hi": the model's
    flight is the coarser one). The previous table's when Randovania's database (ref/randovania) is not here."""
    import make_heights as MH
    if not os.path.isdir(MH.RDV):
        with open(os.path.join(HERE, "data", "capabilities.json"), encoding="utf-8") as f:
            return json.load(f).get("height_edges", {}).get("soma@fusion", {})
    out, _ = MH.compute()
    return {k: ("hi" if v == "dj" else "fly" if v == "unplaced" else v) for k, v in sorted(out.items())}


def wet_rooms():
    """Lane PB, batch 15: ["area/room"] of the station's rooms with a one-block passage in their liquid
    (tools/soma_logic.py wet_passage_rooms, from the MARS base read at run time); the previous table's when the ROM is
    not here."""
    try:
        import fusion_base
        import soma_logic as L
        return L.wet_passage_rooms(fusion_base.rom("mars"))
    except Exception:                                       # no ROM: keep what the table had
        with open(os.path.join(HERE, "data", "capabilities.json"), encoding="utf-8") as f:
            return json.load(f).get("morph_wet_rooms", {}).get("soma@fusion", [])


def samus_in_castle():
    import samus_random as SR
    t = {}
    for tok, v in SR.EQUIV.items():
        if tok.startswith("dracula_") or tok.startswith("21"):
            continue                                     # the books are world items; Graham's souls: his
        t["aria." + tok] = True if v is None else (False if v is False else X.res(
            "fusion." + {"Space Jump": "SpaceJump", "Speed Booster": "SpeedBooster", "Gravity Suit": "GravitySuit",
                         "Morph Ball": "MorphBall", "Hi-Jump": "Hi-Jump", "Ice Beam": "IceBeam"}[v]))
    return t


def main(argv):
    soma_t, soma_bosses, soma_items = soma_on_station()
    doc = {"comment": "What each hero uses for the other hero's world's requirements (docs/design/m14-logic.md 6). "
                      "Made by tools/rando/logic/make_caps.py from tools/soma_logic.py (Soma on the station) and "
                      "tools/samus_random.py's EQUIV (Samus in the castle); edit those, then rerun.",
           "native": {"samus": "fusion", "soma": "aria"},
           "tables": {"soma@fusion": soma_t, "samus@aria": samus_in_castle()},
           "events": {"soma@fusion": soma_bosses},
           "tricks": {"soma@fusion": 0, "samus@aria": 0},
           "damage": {"soma@fusion": "ignored but the kinds the table names", "samus@aria": "ignored"},
           "soma_items": soma_items,
           "speed_rooms": {"soma@fusion": SPEED_ROOMS},
           # lane PB, batch 15: the rooms whose one-block passages lie in their liquid (world.py _soma_morph)
           "morph_wet_rooms": {"soma@fusion": wet_rooms()},
           # lane PB (2026-11-24): the station's edges Samus's base jump climbs and his does not (make_heights.py,
           # from the MARS base's rooms and Randovania's node places: INFERRED, a model of his moves)
           "height_edges": {"soma@fusion": soma_heights()}}
    path = os.path.join(HERE, "data", "capabilities.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
        f.write("\n")
    print("capabilities: soma@fusion %d rows, %d bosses; samus@aria %d rows; soma items %d" % (
        len(soma_t), len(soma_bosses), len(doc["tables"]["samus@aria"]), len(soma_items)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
