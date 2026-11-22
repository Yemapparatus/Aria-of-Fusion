"""The stub logic graph (aof-logic/1) the generator runs on until lane L's graph is usable.

STUB: what it says about the station is ASSUMED (invented to give the fill dependencies like Fusion's, not Fusion's
logic); the castle is Fuse's own requirement file (third_party/fuse-logic/), read with each Aria ability token given
Soma's soul or Samus's equivalent (tools/samus_random.py EQUIV); the enemies' soul drops are spread over the castle's
areas in turn (ASSUMED: the stub does not know where each enemy is). Only the shapes are real:
- the station's 127 locations are MARS's (third_party/mars/mf-locations.json), named as MARS's patcher names them;
- the castle's 118 are Fuse's (third_party/fuse-logic/items.json, by room entity record);
- one drop per Aria soul, named by the soul (the enemy whose vanilla soul it is);
- the 66 boundary ends of both games (tools/rando/data/stub-ends.json), the ship and the castle's start;
- the goal of m14-randomizer.md 6, with its point of no return (the finale's regions after the destruct sequence).
"""
import re

FUSION_AREAS = ["Main Deck", "Sector 1 (SRX)", "Sector 2 (TRO)", "Sector 3 (PYR)", "Sector 4 (AQA)",
                "Sector 5 (ARC)", "Sector 6 (NOC)"]
ARIA_AREAS = {"Castle Corridor": "castle-start", "Chapel": "chapel", "Study": "study", "Dance Hall": "dance_hall",
              "Inner Quarters": "inner_quarters", "Floating Garden": "floating_garden", "Clock Tower": "clock_tower",
              "Underground Reservoir": "reservoir", "The Arena": "arena", "Top Floor": "top_floor",
              "Forbidden Area": "forbidden", "Underground Cemetery": "cemetary"}
FUSE_AREAS = ["inner_corridor", "chapel", "study", "dance_hall", "inner_quarters", "floating_garden", "top_floor",
              "clock_tower", "reservoir", "eastern_reservoir", "cemetary", "forbidden", "arena"]
FUSE_ITEM_AREA = {"InnerCorridor": "inner_corridor", "Reservoir": "reservoir", "Chapel": "chapel", "Study": "study",
                  "DanceHall": "dance_hall", "TopFloor": "top_floor", "InnerQuarters": "inner_quarters",
                  "EasternReservoir": "eastern_reservoir", "Arena": "arena", "FloatingGardens": "floating_garden",
                  "ClockTower": "clock_tower", "Cemetary": "cemetary", "Forbidden": "forbidden"}
NO_SAVE = {"eastern_reservoir", "cemetary"}            # ASSUMED (stub): castle areas without a save room
# Fuse's Aria ability tokens: Soma's souls (Aria's lists; 6xx blue soul 0xXX, 7xx yellow soul XX-1, 8xx ability soul
# XX-1, VERIFIED against Aria's names in the user's ROM) and Samus's equivalents (tools/samus_random.py EQUIV).
TOKENS = {"601": ("Flying Armor", True), "602": ("Giant Bat", "Space Jump"), "603": ("Black Panther", "Speed Booster"),
          "612": ("Devil", "Speed Booster"), "613": ("Manticore", "Speed Booster"),
          "614": ("Curly", "Speed Booster"), "701": ("Undine", True), "702": ("Skula", "Gravity Suit"),
          "801": ("Grave Keeper", True), "802": ("Skeleton Blaze", "Morph Ball"), "803": ("Malphas", "Hi-Jump"),
          "804": ("Kicker Skeleton", False), "805": ("Hippogryph", "Space Jump"), "806": ("Galamoth", "Ice Beam")}
FINALE_FUSE = {"item_70": "aria:chaotic-realm", "item_71": "aria:chaotic-realm", "item_72": "aria:julius"}
GRAHAM_FUSE = ("item_65", "item_66")                   # Fuse's `dracula` spots: after Graham

# The station's capabilities (ASSUMED stub, after soma_logic.py's GATE_SOULS for Soma).
SAMUS_DEFS = {"morph": "Morph Ball", "bombs": {"all": ["Morph Ball", "Bombs"]}, "missiles": "Missiles",
              "super": {"all": ["Missiles", "Super Missiles"]}, "pb": {"all": ["Morph Ball", "Power Bombs"]},
              "speed": "Speed Booster", "hijump": "Hi-Jump", "space": "Space Jump", "gravity": "Gravity Suit",
              "varia": "Varia Suit", "screw": "Screw Attack", "charge": "Charge Beam", "kicker": True}
SOMA_DEFS = {"morph": {"any": ["Skeleton Blaze", "Giant Bat"]},
             "bombs": {"any": ["Buer", "Mandragora", "Bomber Armor"]}, "missiles": "Slime", "super": "Shadow Knight",
             "pb": {"any": ["Mandragora", "Bomber Armor"]}, "speed": "Black Panther", "hijump": "Malphas",
             "space": {"any": ["Giant Bat", "Hippogryph"]}, "gravity": "Skula", "varia": True, "screw": "Giant Ghost",
             "charge": "Charged Swing", "kicker": {"all": ["Kicker Skeleton", "Malphas"]}}
# A Fusion boundary pair's vanilla requirement (ASSUMED stub), by its two areas' numbers and its class.
PAIRS = {(0, 1, "elevator"): True, (0, 2, "elevator"): {"def": "morph"}, (0, 3, "elevator"): {"def": "bombs"},
         (0, 4, "elevator"): {"all": [{"def": "missiles"}, {"has": "Level 1", "of": "samus"}]},
         (0, 5, "elevator"): {"all": [{"def": "speed"}, {"has": "Level 2", "of": "samus"}]},
         (0, 6, "elevator"): {"all": [{"def": "varia"}, {"has": "Level 3", "of": "samus"}]},
         (0, 2, "passage"): {"def": "morph"}, (0, 6, "passage"): {"all": [{"def": "morph"}, {"def": "pb"}]},
         (1, 2, "tube"): {"def": "bombs"}, (1, 3, "tube"): {"def": "super"}, (2, 4, "tube"): {"def": "speed"},
         (3, 5, "tube"): {"def": "space"}, (4, 5, "tube"): {"def": "gravity"}, (4, 6, "tube"): {"def": "screw"},
         (5, 6, "tube"): {"def": "pb"}}
LAB_ELEVATOR = ("fusion:0-67-d154", "fusion:1-31-d65")
MAJOR_NEEDS = {"MEGA_X": {"samus": {"def": "missiles"}, "soma": {"def": "charge"}},
               "WAVE_CORE_X": {"samus": True, "soma": {"def": "kicker"}}}
MINOR_NEEDS = [True, {"def": "morph"}, {"def": "bombs"}, {"any": [{"def": "hijump"}, {"def": "space"}]}]


def fuse_expr(text):
    """Fuse's form (alternatives |, each a & of terms) as an expression: tokens and Fuse's names are definitions."""
    alts = []
    for alt in text.split("|"):
        terms = []
        for t in alt.split("&"):
            t = t.strip()
            if t in ("*", ""):
                continue
            terms.append({"def": ("f" + t) if t in TOKENS else "fuse_" + t})
        alts.append({"all": terms} if len(terms) != 1 else terms[0])
        if not terms:
            return True
    return alts[0] if len(alts) == 1 else {"any": alts}


def fuse_logic(text):
    defs, items = {}, {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(".prefer"):
            continue
        if line.startswith(".def "):
            _, name, e = line.split(None, 2)
            defs[name] = e
        else:
            key, e = line.split(None, 1)
            items[key] = e
    return defs, items


def _title(src):
    if src.startswith("LEVEL_"):
        return "Security Room %s" % src[-1]
    return " ".join(w if w in ("TRO", "PYR", "AQA", "ARC") else w.capitalize() for w in src.split("_")).replace(
        "Core X", "Core-X").replace("Mega X", "Mega-X")


def build(data):
    pool = data.json("pool")
    fdefs, fitems = fuse_logic(data.text("fuse_defs"))
    fuse_loc = data.json("fuse_items")["items"]
    mars = data.json("mars_locations")
    ends_doc = data.json("stub_ends")

    defs = {"samus": dict(SAMUS_DEFS), "soma": dict(SOMA_DEFS)}
    for tok, (soma, samus) in TOKENS.items():
        defs["soma"]["f" + tok] = soma
        defs["samus"]["f" + tok] = samus
    for name, e in fdefs.items():
        if name.startswith("dracula") or name in ("julius", "chaos"):
            continue                                  # the goal is the generator's own (m14 6)
        for h in defs:
            defs[h]["fuse_" + name] = fuse_expr(e)

    regions, edges, locations, events, ends = {}, [], {}, {}, {}

    def region(rid, world, name, save=False, finale=False):
        regions[rid] = {"world": world, "name": name, "save": save, "finale": finale}

    def edge(a, b, req=True, back=None):
        edges.append({"from": a, "to": b, "req": req})
        if back is not None:
            edges.append({"from": b, "to": a, "req": back})

    # ---- the station: one region per area (ASSUMED: all of an area reachable once it is entered)
    for a in FUSION_AREAS:
        region("fusion:" + a, "fusion", a, save=True)
    region("fusion:ship", "fusion", "Samus's ship (a recharge room: save, swap, return to the castle)", save=True)
    region("fusion:operations-deck", "fusion", "Operations Deck (the mimic)", save=True)
    edge("fusion:ship", "fusion:Main Deck", True, back=True)
    edge("fusion:Main Deck", "fusion:operations-deck", {"has": "Level 4", "of": "samus"}, back=True)
    for kind in ("major_locations", "minor_locations"):
        per_area = {}
        for m in mars[kind]:
            area = FUSION_AREAS[m["area"]]
            n = per_area[area] = per_area.get(area, -1) + 1
            if kind == "major_locations":
                lid = "fusion/major/" + m["source"]
                ref = {"engine": "fusion", "mars": "major", "source": m["source"]}
                req = MAJOR_NEEDS.get(m["source"], True)
                name = _title(m["source"])
                holder = name
            else:
                lid = "fusion/minor/%d-%d-%d-%d" % (m["area"], m["room"], m["block_x"], m["block_y"])
                ref = {"engine": "fusion", "mars": "minor", "area": m["area"], "room": m["room"],
                       "block_x": m["block_x"], "block_y": m["block_y"]}
                req = MINOR_NEEDS[n % len(MINOR_NEEDS)]
                name = "%s room %d (%d, %d)" % (area, m["room"], m["block_x"], m["block_y"])
                holder = area.split(" (")[0]
            locations[lid] = {"region": "fusion:" + area, "req": req, "kind": kind.split("_")[0], "name": name,
                              "holder": holder, "ref": ref}

    # ---- the castle: Fuse's areas around its start (Fuse's requirements are from the start)
    region("aria:castle-start", "aria", "Castle Corridor (the castle's start)", save=True)
    edge("fusion:ship", "aria:castle-start", True)          # the ship flies to the castle's start
    edge("aria:castle-start", "fusion:ship", True)          # Mina's or Arikado's "Return to the station?"
    for a in FUSE_AREAS:
        region("aria:" + a, "aria", a.replace("_", " ").title(), save=a not in NO_SAVE)
        edge("aria:castle-start", "aria:" + a, {"def": "fuse_" + a}, back=True)
    region("aria:graham", "aria", "Graham's throne room")
    edge("aria:top_floor", "aria:graham", {"def": "f805"}, back=True)
    events["graham"] = {"region": "aria:graham", "req": {"soma": True, "samus": False}}
    for key, loc in fuse_loc.items():
        if key not in fitems:
            continue
        ref = {"engine": "aria", "entity": loc["entity"], "fuse": key}
        name = "%s (%s)" % (re.sub(r"(?<!^)([A-Z])", r" \1", loc["area"]), key)
        if key in FINALE_FUSE:
            r, req = FINALE_FUSE[key], True
        elif key in GRAHAM_FUSE:
            r, req = "aria:graham", {"event": "graham"}
        else:
            r, req = "aria:" + FUSE_ITEM_AREA[loc["area"]], fuse_expr(fitems[key])
        locations["aria/" + key] = {"region": r, "req": req, "kind": "item", "name": name,
                                    "holder": re.sub(r"(?<!^)([A-Z])", r" \1", loc["area"]), "ref": ref}
    drop_regions = ["aria:castle-start"] + ["aria:" + a for a in FUSE_AREAS]
    n = 0
    for kind in ("red soul", "blue soul", "yellow soul", "ability soul"):
        for soul in pool["soma"][kind]:
            # a drop is taken by Soma only (ASSUMED, the safe side: whether Samus's kills give souls is lane F's)
            locations["aria/drop/" + soul] = {"region": drop_regions[n % len(drop_regions)], "kind": "drop",
                                              "req": {"soma": True, "samus": False},
                                              "name": "%s's drop" % soul, "holder": soul,
                                              "ref": {"engine": "aria", "enemy_soul": soul}}
            n += 1

    # ---- the crossing ends
    for e in ends_doc["ends"]:
        d = {"exit": e["exit"], "arrival": e["arrival"], "linkable": "excluded" not in e}
        if e["engine"] == "fusion":
            d["region"] = "fusion:" + e["area_from"]
            d["vanilla_to"] = "fusion:" + e["area_to"]
            a, b = sorted((FUSION_AREAS.index(e["area_from"]), FUSION_AREAS.index(e["area_to"])))
            if e["key"] in LAB_ELEVATOR:
                d["vanilla_req"] = {"def": "pb"}
            else:
                d["vanilla_req"] = PAIRS[(a, b, e["class"])]
        else:
            d["region"] = "aria:" + ARIA_AREAS[e["area_from"]]
            d["vanilla_to"] = None            # the castle's vanilla ways are Fuse's (its areas from the start)
        ends[e["key"]] = d

    # ---- the goal and the finale (m14-randomizer.md 6): after the destruct sequence only these
    for rid, name, save in (("fusion:escape", "the escape (the destruct sequence)", True),
                            ("fusion:omega", "the Omega Metroid", False),
                            ("fusion:ship-finale", "Samus's ship, after the destruct sequence", True),
                            ("aria:julius-anteroom", "the sealed room before Julius", False),
                            ("aria:julius", "Julius", False),
                            ("aria:after-julius", "the save room after Julius", True),
                            ("aria:chaotic-realm", "the Chaotic Realm", True),
                            ("aria:chaos", "Chaos", False)):
        region(rid, rid.split(":")[0], name, save=save, finale=True)
    edge("fusion:escape", "fusion:omega", True)
    edge("fusion:omega", "fusion:ship-finale", {"samus": {"def": "missiles"}, "soma": True})
    edge("fusion:ship-finale", "aria:julius-anteroom", True)
    edge("aria:julius-anteroom", "aria:julius", True)
    edge("aria:julius", "aria:after-julius", True)
    edge("aria:after-julius", "aria:chaotic-realm", {"def": "fuse_swim"})
    edge("aria:chaotic-realm", "aria:chaos", True)
    return {
        "format": "aof-logic/1",
        "source": "stub (tools/rando/stub.py): station ASSUMED, castle Fuse's logic, drops spread in turn",
        "defs": defs, "regions": regions, "edges": edges, "locations": locations, "events": events, "ends": ends,
        "starts": {"samus": {"region": "fusion:ship", "arrival": "fusion/md-docking-bay-ship"},
                   "soma": {"region": "aria:castle-start", "arrival": "aria/castle-start-00-00"}},
        "goal": {"graham": "graham",
                 "mimic": {"region": "fusion:operations-deck", "req": {"samus": {"def": "missiles"}, "soma": True}},
                 "finale_entry": "fusion:escape",
                 "end": {"region": "aria:chaos", "req": True}},
    }
