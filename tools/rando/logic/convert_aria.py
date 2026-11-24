#!/usr/bin/env python3
"""Fuse's Aria logic to the combined logic graph (docs/design/m14-logic.md 5). A build-time tool.

    python3 tools/rando/logic/convert_aria.py            # graph; and the save rooms' places if the Aria ROM is there

Fuse's default logic (AreaTechTiers2, fusecv's Aria of Sorrow Randomizer 2) is a graph: 13 maps, one per area
(third_party/fuse-logic/graph/*.graphml, as the lead's diamondsoul project decoded them from Fuse's page), whose
nodes are places, whose edges carry `s:` skills, `t:` triggers and `f:` flags, and whose `Door_N` nodes are the
area's doors, numbered as defs-b's `<area>_door_N` keys. The rules below that are not in the maps are transcribed from
the lead's notes on Fuse (diamondsoul docs/re/fuse-logic.md: 4.4 the skills, 4.5 the flags, 4.6 the triggers and the
vanilla door pairs, 7.1 the door records), each with its section. Writes:
    third_party/fuse-logic/aria-graph.json   the graph in our format (Fuse's work, credited, not relicensed)
    tools/rando/logic/data/aria-saves.json    ours: Aria's save rooms, each attached to the Fuse node of the nearest
                                              room that holds one (by doors; read from the user's Aria ROM, numbers
                                              only). Skipped without the ROM (the committed copy stays).
    tools/rando/logic/data/aria-drops.json    ours: the enemies that drop a soul or an item, their item slots, their
                                              rooms, the Fuse node of each (as the save rooms), from the same ROM
                                              reading.
"""
import json
import os
import struct
import sys
import xml.etree.ElementTree as ET
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
import projconfig  # noqa: E402
from rando.logic import expr as X  # noqa: E402

FUSE = os.path.join(projconfig.ROOT, "third_party", "fuse-logic")
DATA = os.path.join(HERE, "data")

# fuse-logic.md 4.1: the map files (their original names, XmlMap$) and Fuse's area of each.
MAPS = {"arena": "Arena", "cemetary": "Cemetary", "chaotic": "Chaotic", "chapel": "Chapel", "clocktower": "ClockTower",
        "dancehall": "DanceHall", "entrance": "InnerCorridor", "forbidden": "Forbidden", "gardens": "FloatingGardens",
        "quarters": "InnerQuarters", "reservoir": "Reservoir", "study": "Study", "topfloor": "TopFloor"}
# fuse-logic.md 4.6: the trigger each node gives when reached.
TRIGGERS = {("InnerCorridor", "11"): "boss_ent", ("Chapel", "13"): "boss_chpl", ("Study", "18"): "boss_stdy",
            ("DanceHall", "28"): "boss_dh", ("InnerQuarters", "12"): "boss_qrtrs", ("ClockTower", "5"): "boss_clock",
            ("Cemetary", "5"): "boss_cem", ("Arena", "19"): "boss_arena", ("Forbidden", "3"): "forb_button",
            ("TopFloor", "17"): "top_wreck", ("TopFloor", "27"): "grahm_precond", ("TopFloor", "24"): "grahm_beat"}
# fuse-logic.md 4.6: the vanilla door pairs (Po().OG) and the always-added pair (Po().KG).
PAIRS = [("Reservoir", 1, "InnerCorridor", 1), ("DanceHall", 1, "InnerCorridor", 2), ("InnerCorridor", 3, "Reservoir", 2),
         ("InnerCorridor", 4, "FloatingGardens", 1), ("InnerCorridor", 5, "InnerQuarters", 2),
         ("TopFloor", 2, "InnerCorridor", 6), ("InnerCorridor", 7, "ClockTower", 3), ("InnerCorridor", 8, "Chapel", 1),
         ("DanceHall", 2, "InnerQuarters", 1), ("InnerQuarters", 3, "TopFloor", 1), ("TopFloor", 3, "ClockTower", 1),
         ("ClockTower", 2, "FloatingGardens", 2), ("Chapel", 2, "Study", 1), ("Forbidden", 1, "Study", 2),
         ("Reservoir", 3, "Forbidden", 2), ("Reservoir", 4, "Cemetary", 1), ("Arena", 1, "Reservoir", 5)]
ALWAYS_PAIR = ("Chaotic", 1, "FloatingGardens", 3)
# fuse-logic.md 7.1: the area rando's door table (DoorDef): each door's own 16-byte record and its vanilla partner's.
DSL_AREA = {"InnerCorridor": "inner_corridor", "Chapel": "chapel", "Study": "study", "DanceHall": "dance_hall",
            "InnerQuarters": "inner_quarters", "FloatingGardens": "floating_garden", "ClockTower": "clock_tower",
            "Reservoir": "reservoir", "Arena": "arena", "TopFloor": "top_floor", "Forbidden": "forbidden",
            "Cemetary": "cemetary"}
DOORS = {"inner_corridor_door_1": (0x0850F1C4, 0x0851A564), "inner_corridor_door_2": (0x0850F394, 0x08514850),
         "inner_corridor_door_6": (0x085100FC, 0x08520150), "inner_quarters_door_1": (0x08514D50, 0x085147C0),
         "inner_quarters_door_2": (0x085103A4, 0x0851031C), "top_floor_door_1": (0x08516448, 0x085166E0),
         "clock_tower_door_1": (0x08520AE8, 0x08520730), "clock_tower_door_3": (0x08510184, 0x0850FD3C),
         "chapel_door_1": (0x08510284, 0x0850FF74), "study_door_1": (0x08512264, 0x0851191C),
         "study_door_2": (0x0851333C, 0x085214F0), "forbidden_door_2": (0x08521870, 0x0851B80C),
         "reservoir_door_2": (0x08510074, 0x0850F934), "reservoir_door_5": (0x0851C03C, 0x0851F0A0),
         "cemetary_door_1": (0x0851AE64, 0x0851AC04), "floating_garden_door_1": (0x0850FFEC, 0x0850FAE4),
         "floating_garden_door_2": (0x08519880, 0x08518AB8), "inner_corridor_door_3": (0x0850F934, 0x08510074),
         "inner_corridor_door_4": (0x0850FAE4, 0x0850FFEC), "inner_corridor_door_5": (0x0851031C, 0x085103A4),
         "inner_corridor_door_7": (0x0850FD3C, 0x08510184), "inner_corridor_door_8": (0x0850FF74, 0x08510284),
         "dance_hall_door_1": (0x08514850, 0x0850F394), "dance_hall_door_2": (0x085147C0, 0x08514D50),
         "inner_quarters_door_3": (0x085166E0, 0x08516448), "top_floor_door_2": (0x08520150, 0x085100FC),
         "top_floor_door_3": (0x08520730, 0x08520AE8), "clock_tower_door_2": (0x08518AB8, 0x08519880),
         "chapel_door_2": (0x0851191C, 0x08512264), "forbidden_door_1": (0x085214F0, 0x0851333C),
         "reservoir_door_1": (0x0851A564, 0x0850F1C4), "reservoir_door_3": (0x0851B80C, 0x08521870),
         "reservoir_door_4": (0x0851AC04, 0x0851AE64), "arena_door_1": (0x0851F0A0, 0x0851C03C)}
# fuse-logic.md 3.3: the progression tokens as item codes (Fuse's item code = type << 8 | index).
TOKENS = {"Float": "601", "GiantBat": "602", "Panther": "603", "Undine": "701", "Skula": "702", "Backdash": "801",
          "Slide": "802", "DoubleJump": "803", "Kicker": "804", "HighJump": "805", "TimeStop": "806",
          "Book1": "21a", "Book2": "21b", "Book3": "21c"}
NAMES = {"601": "Flying Armor", "602": "Giant Bat", "603": "Black Panther", "612": "Devil", "613": "Manticore",
         "614": "Curly", "701": "Undine", "702": "Skula", "801": "Gravekeeper", "802": "Skeleton Blaze",
         "803": "Malphas", "804": "Kicker Skeleton", "805": "Hippogryph", "806": "Galamoth", "21a": "Ancient Book 1",
         "21b": "Ancient Book 2", "21c": "Ancient Book 3"}
# fuse-logic.md 4.5: the flags AreaTechTiers2 (Fuse's default) sets, for the vanilla map, Graham's book souls
# (BookSouls: g_bs, g_no_ab) and vanilla enemies. map_v: see m14-logic.md 5.3 (the init skill).
FLAGS_ON = {"l_norm", "map_v", "g_bs", "g_no_ab", "en_v", "br_allow", "loc_clc"}
FLAGS = ["map_v", "map_a", "l_norm", "l_hard", "l_exp", "g_bs", "g_no_bs", "g_ab", "g_no_ab", "g_someb", "en_v", "en_r",
         "br_allow", "seq_br", "loc_clc", "loc_hard", "null"]
# The boss rooms of the trigger nodes and Graham's (the lead's diamondsoul rom-facts.json "bosses", sector:room), and the
# castle's start: rooms whose Fuse node is known, for placing the save rooms.
NODE_ROOMS = {("InnerCorridor", "Start"): (0, 0), ("InnerCorridor", "11"): (0, 10), ("Chapel", "13"): (1, 6),
              ("Study", "18"): (2, 15), ("DanceHall", "28"): (3, 19), ("InnerQuarters", "12"): (4, 11),
              ("ClockTower", "5"): (6, 7), ("Cemetary", "5"): (7, 37), ("Arena", "19"): (8, 1),
              ("TopFloor", "24"): (9, 4)}
# Aria's save rooms (the lead's diamondsoul rom-facts.json "saveRooms", sector:room).
SAVE_ROOMS = [(0, 14), (0, 31), (0, 36), (1, 14), (2, 12), (3, 21), (3, 22), (4, 20), (5, 11), (5, 12), (6, 15),
              (6, 31), (7, 39), (7, 41), (7, 48), (8, 21), (9, 22), (11, 1), (11, 18), (11, 30)]


def _json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def tok(t):
    return X.res("aria." + TOKENS[t])


def flag(f):
    return X.res("aria.flag." + f)


def skills():
    """fuse-logic.md 4.4 (Skills$.go): each skill from the progression held and the flags. `bd`: Gravekeeper or the
    start-with-backdash option. DracSoul1-3 are Graham's three souls (aria.tpl.graham_souls, set per seed)."""
    A, O = X.all_of, X.any_of
    F, DJ, P, HJ, GB = tok("Float"), tok("DoubleJump"), tok("Panther"), tok("HighJump"), tok("GiantBat")
    N, H, Xp, S = flag("l_norm"), flag("l_hard"), flag("l_exp"), flag("seq_br")
    bd = O(tok("Backdash"), X.res("aria.setting.backdash"))
    books = A(tok("Book1"), tok("Book2"), tok("Book3"))
    not_s = O(X.res("aria.flag.seq_br", negate=True), A(GB, tok("Skula")))
    rush = O(X.res("aria.612"), X.res("aria.613"), X.res("aria.614"))
    s = {
        "fl_s": O(F, DJ, P, HJ, GB, A(bd, H)),
        "fl": O(F, DJ, P, HJ, GB),
        "dj": O(DJ, HJ, GB),
        "bump": O(DJ, HJ, GB, A(P, H)),
        "fl_ml": O(A(DJ, O(F, P, A(bd, H))), HJ, GB),
        "fl_l": O(A(DJ, O(F, P)), HJ, GB),
        "p_clmb": O(A(P, N), HJ, GB),
        "kick": O(A(DJ, tok("Kicker"), H), HJ, GB),
        "bckdsh": A(bd, N),
        "bd_door": O(bd, H),
        "wtr_low": O(A(DJ, H), A(DJ, tok("Undine")), HJ, GB),
        "wtr_high": O(A(DJ, tok("Kicker"), H), A(DJ, P, Xp), A(DJ, tok("Undine")), HJ, GB),
        "wtr_rush": A(rush, tok("Undine")),
        "swim": A(tok("Skula"), O(DJ, A(HJ, N), H)),
        "fly": O(HJ, GB),
        "fly_high": O(HJ, A(GB, X.res("aria.setting.levelexp_lvl1", negate=True))),
        "slide": O(tok("Slide"), A(GB, N)),
        "bat": GB,
        "time": tok("TimeStop"),
        "br_fl": A(N, O(P, DJ, HJ, GB)),
        "br_ceil": A(N, O(P, DJ, HJ, GB)),
        "b_info": A(books, not_s),
        "grahm_sreq": A(O(flag("g_bs"), flag("g_someb")), books, {"t": "aria.tpl.graham_souls"}, not_s),
        "boss": O(DJ, HJ, GB),
        # `init` (at least one progression item placed) is Fuse's fill steering, not a rule of the game: true here.
        "init": True,
    }
    return {"aria.skill." + k: v for k, v in s.items()}


def label(up):
    """An edge's upText: `&`-joined sections s:, t:, f:, each a `,`-joined list, all needed (fuse-logic.md 4.2)."""
    need = []
    for sec in up.replace("&amp;", "&").split("&"):
        sec = sec.strip()
        if not sec:
            continue
        kind, items = sec[:2], [x.strip() for x in sec[2:].split(",") if x.strip()]
        for it in items:
            if kind == "s:":
                need.append({"t": "aria.skill." + it})
            elif kind == "t:":
                need.append(X.res("aria.event." + it))
            elif kind == "f:":
                need.append(flag(it))
            else:
                raise ValueError("label section %r" % sec)
    return X.all_of(*need)


def nid(area, name):
    return "aria:%s/%s" % (area, name)


def convert():
    nodes, edges = {}, []
    for fname, area in sorted(MAPS.items()):
        root = ET.parse(os.path.join(FUSE, "graph", fname + ".graphml")).getroot()
        g = root.find("graph")
        ids = {}
        for n in g.findall("node"):
            name = n.get("mainText") or "_autogen_%s" % n.get("id")
            ids[n.get("id")] = name
            node = {"kind": "door" if name.startswith("Door_") else "generic", "area": area, "name": name}
            if (area, name) in TRIGGERS:
                node["event"] = "aria.event." + TRIGGERS[(area, name)]
            nodes[nid(area, name)] = node
        for e in g.findall("edge"):
            a, b = nid(area, ids[e.get("source")]), nid(area, ids[e.get("target")])
            req = label(e.get("upText") or "")
            edges.append({"from": a, "to": b, "req": req})
            if (e.get("isDirect") or "").lower() != "true":
                edges.append({"from": b, "to": a, "req": req})
    nodes[nid("InnerCorridor", "Start")]["start"] = True
    nodes[nid("Chaotic", "End")]["kind"] = "goal"
    for a1, d1, a2, d2 in PAIRS + [ALWAYS_PAIR]:
        x, y = nid(a1, "Door_%d" % d1), nid(a2, "Door_%d" % d2)
        for f, t in ((x, y), (y, x)):
            edges.append({"from": f, "to": t, "req": True, "kind": "pair"})
    for area, dsl in DSL_AREA.items():
        for k in range(1, 9):
            key = "%s_door_%d" % (dsl, k)
            if key in DOORS:
                n = nodes[nid(area, "Door_%d" % k)]
                n["door_key"] = key
                n["record"] = "0x%08X" % DOORS[key][0]
                n["partner_record"] = "0x%08X" % DOORS[key][1]
    items = _json(os.path.join(FUSE, "items.json"))["items"]
    locations = {}
    for key, it in sorted(items.items()):
        n = nid(it["graph_area"], it["graph_node"])
        if n not in nodes:
            raise ValueError("%s: no node %s" % (key, n))
        nodes[n].setdefault("locations", []).append("aria.loc." + key)
        locations["aria.loc." + key] = {"node": n, "label": "%s - %s" % (it["area"], it["label"]), "fuse_area":
                                        it["area"], "entity": it["entity"], "key": key}
    events = {}
    for n, v in nodes.items():
        if "event" in v:
            events.setdefault(v["event"], []).append(n)
    item_table = {}
    for code, name in NAMES.items():
        item_table["aria." + code] = {"name": name, "owner": "world" if code.startswith("21") else "soma", "max": 1,
                                      "progression": True}
    settings = {"aria.flag." + f: (1 if f in FLAGS_ON else 0) for f in FLAGS}
    settings["aria.setting.backdash"] = 0
    settings["aria.setting.levelexp_lvl1"] = 0
    for e in edges:
        if e["to"] not in nodes or e["from"] not in nodes:
            raise ValueError(e)
    return {"format": "aof-logic-graph", "version": 1, "game": "aria",
            "source": {"name": "Fuse's Aria of Sorrow Randomizer 2 (fusecv): its AreaTechTiers2 graph logic",
                       "maps": "third_party/fuse-logic/graph/*.graphml (decoded from Fuse's page by the lead's "
                               "diamondsoul project)",
                       "rules": "diamondsoul docs/re/fuse-logic.md 4.4-4.6, 7.1 (transcribed in convert_aria.py)",
                       "permission": "fusecv, as relayed by the lead (2026-11-17, 2026-11-21); not relicensed",
                       "note": "Converted by tools/rando/logic/convert_aria.py."},
            "start": nid("InnerCorridor", "Start"), "victory": X.res("aria.event.chaos"),
            "items": item_table, "derived": {}, "resources": {}, "templates": skills(), "settings": settings,
            "nodes": nodes, "edges": edges, "locations": locations, "events": events}


# ------------------------------------------------------------------ the castle's own tables (need the Aria ROM)

ENEMY_TABLE = 0x080E9644          # Aria's enemy records, 36 bytes, 113 of them (research report 03; DSVEdit's
ENEMY_COUNT = 113                 # ENEMY_DNA_FORMAT: +0x12 soul rarity, +0x17 soul type, +0x18 soul, 0 = none;
                                  # +0x08/+0x0A item 1 and 2, 0 = none; +0x15/+0x16 their chances)
SOUL_BASE = (0x500, 0x600, 0x700, 0x800)      # soul type 0 red, 1 blue, 2 yellow, 3 ability: Fuse's code = base + soul
SECTORS = ["Castle Corridor", "Chapel", "Study", "Dance Hall", "Inner Quarters", "Floating Garden", "Clock Tower",
           "Underground Reservoir", "The Arena", "Top Floor", "Forbidden Area", "Chaotic Realm"]


class Castle:
    """The castle's rooms, doors and entities, read from the user's Aria ROM (numbers only are kept), and the rooms
    of the Fuse nodes whose room is known."""

    def __init__(self, A, graph):
        self.A = A
        rooms = A.rooms()
        by_header = {h: k for k, h in rooms.items()}
        self.room_of_record, self.room_of_entity, self.adj, self.enemies = {}, {}, {}, {}
        for k, h in rooms.items():
            for d in A.doors(h):
                self.room_of_record[d["record"]] = k
                if d["dest"] in by_header:
                    self.adj.setdefault(k, set()).add(by_header[d["dest"]])
            p, n = A.w(h + 0x14), 0
            while p and struct.unpack_from("<h", A.b, p - 0x08000000)[0] != 0x7FFF and n < 300:
                self.room_of_entity[p] = k
                if A.b[p - 0x08000000 + 5] == 1:                     # an enemy: its id at +6
                    self.enemies.setdefault(A.b[p - 0x08000000 + 6], set()).add(k)
                p += 12
                n += 1
        self.known = {}                                              # room -> Fuse nodes in it
        for n, v in graph["nodes"].items():
            r = None
            if "record" in v:
                r = self.room_of_record.get(int(v["record"], 16))
            if (v["area"], v["name"]) in NODE_ROOMS:
                r = NODE_ROOMS[(v["area"], v["name"])]
            if r is not None:
                self.known.setdefault(r, set()).add(n)
        for lid, L in graph["locations"].items():
            r = self.room_of_entity.get(int(L["entity"], 16))
            if r is not None:
                self.known.setdefault(r, set()).add(L["node"])

    def nearest(self, room):
        """(room with a known node, doors away) nearest to `room` by doors, or (None, None)."""
        seen, q = {room: 0}, deque([room])
        while q:
            r = q.popleft()
            if r in self.known:
                return r, seen[r]
            for o in sorted(self.adj.get(r, ())):
                if o not in seen:
                    seen[o] = seen[r] + 1
                    q.append(o)
        return None, None


def save_rooms(C):
    out = {}
    for s in SAVE_ROOMS:
        found, away = C.nearest(s)
        if found is None:
            out["%02d-%02d" % s] = None
            continue
        out["%02d-%02d" % s] = {"node": sorted(C.known[found])[0], "via_room": "%02d-%02d" % found,
                                "doors_away": away, "nodes_in_that_room": sorted(C.known[found])}
    return {"comment": "Aria's save rooms (the lead's diamondsoul rom-facts.json saveRooms), each attached to the Fuse "
                       "graph node of the nearest room (by door records, read from the user's Aria ROM) that holds a "
                       "node: an item location, a door of Fuse's door table, a boss trigger or the start. INFERRED: "
                       "the save room is reached from that node, and back, with nothing more. Made by "
                       "tools/rando/logic/convert_aria.py; edit 'node' by hand where play shows better (keep the "
                       "reason in 'note').", "saves": out}


def _item_of(g, names):
    """An item slot's own item (Aria's global id g) as the pool names one (lane D, 2026-11-23: Aria's drop items join
    the pool): its kind, Fuse's code and Aria's name for it (as tools/rando/gen/data/pool.json names the castle's)."""
    import soma_pickups as SP
    kind, i = SP.global_thing(g)
    return {"item": "aria.%x" % ({"item": 0x200, "weapon": 0x300, "armor": 0x400}[kind] + i), "kind": kind,
            "name": names[kind][i]}


def drops(C):
    """One entry per enemy kind whose record names a soul or an item drop: the soul (Fuse's code) or None, its rarity
    byte, the item slots (2026-11-22, the lead's "drops by kind": slot 1 and 2, each kept only when the record names
    an item there, with its chance byte and the item, 2026-11-23), the rooms the enemy is placed in (room entity
    lists) and, per room, the Fuse node of the nearest room that has one."""
    import soma_pickups as SP
    out = {}
    b = C.A.b
    names = SP.names(b)
    for eid in range(ENEMY_COUNT):
        o = ENEMY_TABLE - 0x08000000 + 36 * eid
        kind, soul, rarity = b[o + 0x17], b[o + 0x18], b[o + 0x12]
        item1, item2 = struct.unpack_from("<HH", b, o + 0x08)
        items = [dict({"slot": n, "chance": b[o + at]}, **_item_of(i, names)) for n, i, at in
                 ((1, item1, 0x15), (2, item2, 0x16)) if i]
        has_soul = soul != 0 and kind <= 3
        if not has_soul and not items:
            continue
        places = []
        for room in sorted(C.enemies.get(eid, ())):
            found, away = C.nearest(room)
            if found is not None:
                places.append({"room": "%02d-%02d" % room, "node": sorted(C.known[found])[0], "doors_away": away})
        out["0x%02X" % eid] = {"soul": "aria.%03x" % (SOUL_BASE[kind] + soul) if has_soul else None,
                               "rarity": rarity, "items": items,
                               "areas": sorted({SECTORS[int(p["room"][:2])] for p in places
                                                if int(p["room"][:2]) < len(SECTORS)}),
                               "places": places}
    return {"comment": "Aria's enemies that drop a soul or an item (the enemy table at 0x080E9644, DSVEdit's field "
                       "names: the soul type and soul at +0x17/+0x18, its rarity at +0x12; the item slots 1 and 2 at "
                       "+0x08/+0x0A, each kept only when it names an item, with its chance at +0x15/+0x16 and the item "
                       "(Fuse's code, its kind, Aria's name: the pool holds it, 2026-11-23)), keyed by enemy id, with "
                       "the rooms that place them (room entity lists, type 1) and the Fuse node each room is attached "
                       "to as the save rooms "
                       "are (INFERRED). Read from the user's Aria ROM by tools/rando/logic/convert_aria.py; numbers "
                       "only. An enemy with no places is spawned some other way (a boss's, a swarm's): no drop "
                       "location.", "drops": out}


def write(path, doc, indent=None):
    with open(path, "w", encoding="utf-8") as f:
        if indent:
            json.dump(doc, f, indent=indent)
        else:
            json.dump(doc, f, separators=(",", ":"))
        f.write("\n")


def main(argv):
    g = convert()
    write(os.path.join(FUSE, "aria-graph.json"), g)
    print("aria: %d nodes, %d edges, %d locations, %d skills" % (len(g["nodes"]), len(g["edges"]),
                                                                len(g["locations"]), len(g["templates"])))
    try:
        import aria_doors
        A = aria_doors.Aria()
    except SystemExit as e:
        print("no Aria ROM (%s): aria-saves.json and aria-drops.json not rebuilt" % e)
        return 0
    C = Castle(A, g)
    s = save_rooms(C)
    write(os.path.join(DATA, "aria-saves.json"), s, indent=1)
    print("aria saves: %d, unplaced %s" % (len(s["saves"]), [k for k, v in s["saves"].items() if v is None]))
    d = drops(C)
    write(os.path.join(DATA, "aria-drops.json"), d, indent=1)
    print("aria drops: %d enemies with a soul or an item, %d placed, %d item slots placed" % (
        len(d["drops"]), sum(1 for v in d["drops"].values() if v["places"]),
        sum(len(v["items"]) for v in d["drops"].values() if v["places"])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
