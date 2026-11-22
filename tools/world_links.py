#!/usr/bin/env python3
"""World links: the seed's link table between boundary ends, its rules, a demo generator and a reachability graph.

    python3 tools/world_links.py ends                     # every boundary end found in crossings/*.json
    python3 tools/world_links.py check [LINKS_FILE]       # the world rules on a links file (default links-world.json)
    python3 tools/world_links.py gen [--seed N] [--out F] # a fully bridged demo world -> crossings/links-world.json
    python3 tools/world_links.py graph [LINKS_FILE]       # areas reachable from the start, ignoring items
    python3 tools/world_links.py options                  # the randomizer's crossing settings: schema, presets
    python3 tools/world_links.py gen --preset P --seed N --out F   # a seed's table (or --settings FILE)
    python3 tools/world_links.py ends --json              # the end catalogue for the generator

The randomizer's link options (presets vanilla, sectors, default, all; end groups; pairings): docs/design/
m14-crossings.md, functions resolve_settings, gen_options, end_catalog.

Design: docs/design/m2-world-links.md. Terms:
  end       one side of one vanilla boundary link: a Fusion area-connection door (tube, elevator, one-block passage,
            the AQA-ARC side link) or one side of an Aria transition room. As an EXIT the hero leaves through it; as an
            ARRIVAL the hero comes in through it. crossings/<engine>.json lists exits and arrivals separately; this
            tool joins an exit and an arrival into one end by the door they name, not by their names.
  out / in  the direction the hero walks when leaving through the end (out) and when arriving through it (in):
            left, right, up (rising in an elevator), down. For one door out and in are opposite.
  partner   the end at the other side of the same vanilla link (Fusion only; an Aria end's vanilla neighbour is an
            ordinary door that keeps leading into the transition room).
Rules (architecture 7.2), checked on a links file whose "rules" is "world":
  W1 every link names a boundary end on both sides (no test points), and no excluded end;
  W2 an exit is linked at most once, an arrival is the target of at most one exit;
  W3 coupling: exit X -> arrival Y needs exit Y -> arrival X (two-way);
  W4 facing: X.out == Y.in for horizontal and elevator-elevator links; an elevator end may pair with an Aria
     horizontal end in either direction (the mixed form, AD-38); never an elevator with a Fusion horizontal end;
  W5 no end linked to itself;
  W6 for a Fusion end, an exit named by a link is the first exit record for its door (the Fusion side takes the first
     record of a door). Aria's lookup (aria_exit_target in src/aria/crossing.c) returns the first LINKED record of a
     door, so a later Aria record may be linked as long as no earlier record of the same door is linked too (two
     linked records of one door: the later one never fires);
  W8 each Aria transition room keeps at least one vanilla door: at most one of its two ends is linked. A link on one
     end replaces that side's neighbour with the other world; the hero arriving there walks out of the other door
     into the castle. With both ends linked the hero only ever passes through the one-screen room;
  warning: a linked Fusion end whose vanilla partner keeps its vanilla door (an orphan: the partner then leads one
     way into the linked end's room).
End metadata (direction, area, partner) comes from the ROM through the world study's connector inventory
(build/world-interleave/*_connectors.json; regenerated into build/world-links/connectors/ from the user's ROMs if
missing). Numbers and names only; no ROM bytes.
"""
import argparse
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projconfig  # noqa: E402

ROOT = projconfig.ROOT
CROSSINGS_DIR = os.path.join(ROOT, "crossings")
WORLD_LINKS = os.path.join(CROSSINGS_DIR, "links-world.json")
CONN_DIRS = [os.path.join(ROOT, "build", "world-interleave"), os.path.join(ROOT, "build", "world-links", "connectors")]
SPIKE = os.path.join(ROOT, "tools", "spikes", "world-interleave", "connectors.py")

FUSION_AREAS = ["Main Deck", "Sector 1 (SRX)", "Sector 2 (TRO)", "Sector 3 (PYR)", "Sector 4 (AQA)", "Sector 5 (ARC)",
                "Sector 6 (NOC)"]
OPPOSITE = {"left": "right", "right": "left", "up": "down", "down": "up"}
EDGE_OUT = {"left": "left", "right": "right", "top": "up", "bottom": "down"}
# Architecture 7.2 exclusions that touch boundary ends. Fusion: (area, room, door); Aria: transition room.
FUSION_EXCLUDED = {(0, 67, 154): "Restricted Lab elevator (architecture 7.2 exclusions)",
                   (1, 31, 65): "Restricted Lab elevator (architecture 7.2 exclusions)"}
ARIA_EXCLUDED = {"02-13": "Forbidden Area link (excluded at first, architecture 7.2)",
                 "10-07": "Forbidden Area link (excluded at first, architecture 7.2)"}
PASSAGE_REASON = "one-block passage: 16 px tall, character-gated (architecture 7.1); --allow-passages to use it"
TUBE_ROOM = (19, 14)                          # blocks: every numbered tube room (architecture 7.1)
START = "fusion:Main Deck"
STARTS = ("fusion:Main Deck", "aria:Castle Corridor")   # Samus at her ship, Soma at the castle's start (2026-11-21)
ROOM_NODE = "aria-room:"                     # graph node: inside one transition room


class WorldError(ValueError):
    pass


def _int(v):
    return v if isinstance(v, int) else int(v, 0)


# ---------------------------------------------------------------- connector data (ROM-derived, numbers only)

def connectors(conn_dir=None):
    """(fusion_connectors, aria_connectors) dicts. Generates them from the user's ROMs if no copy exists."""
    dirs = [conn_dir] if conn_dir else CONN_DIRS
    for d in dirs:
        fp, ap = os.path.join(d, "fusion_connectors.json"), os.path.join(d, "aria_connectors.json")
        if os.path.isfile(fp) and os.path.isfile(ap):
            with open(fp, encoding="utf-8") as f, open(ap, encoding="utf-8") as g:
                return json.load(f), json.load(g)
    if conn_dir:
        raise WorldError("no connector data in %s" % conn_dir)
    import subprocess   # only here: the generator's import chain must stay browser-safe (Pyodide, m14-web.md)
    cfg = projconfig.load()
    out = CONN_DIRS[-1]
    os.makedirs(out, exist_ok=True)
    subprocess.run([sys.executable, "-I", SPIKE, projconfig.path(cfg, "ARIA_ROM"), projconfig.path(cfg, "FUSION_ROM"),
                    out], check=True, stdout=subprocess.DEVNULL)
    return connectors(out)


def boundary_table(fconn, aconn, allow_passages=False):
    """Every vanilla boundary end -> {key, engine, kind, out, in, area_from, area_vanilla_to, partner, excluded}.
    Keys: ('fusion', area, room, door) and ('aria', transition room, side)."""
    ends = {}
    for c in fconn["area_connections"]:
        s, d = c["src"], c["dst"]
        key = ("fusion", s["area_id"], s["room"], s["door"])
        if key in ends:
            continue
        shape = c["shape"]
        kind = "elevator" if shape.startswith("elevator") else "passage" if shape.startswith("square") else "tube"
        out = EDGE_OUT[s["edge"]]
        excl = FUSION_EXCLUDED.get(key[1:]) or FUSION_EXCLUDED.get((d["area_id"], d["room"], d["door"]))
        if kind == "passage" and not allow_passages:
            excl = excl or PASSAGE_REASON
        if kind == "elevator":
            group = "lab-elevator" if key[1:] in FUSION_EXCLUDED else "elevator"
        elif kind == "passage":
            group = "passage"
        else:       # the numbered tubes join two 19x14 tube rooms; the AQA-ARC side link joins two large rooms
            group = "tube" if tuple(s["room_size_blocks"]) == tuple(d["room_size_blocks"]) == TUBE_ROOM else "side-link"
        ends[key] = {"key": key, "engine": "fusion", "kind": "elevator" if kind == "elevator" else "horizontal",
                     "class": kind, "group": group, "out": out, "in": OPPOSITE[out],
                     "area_from": "fusion:" + FUSION_AREAS[s["area_id"]],
                     "area_to": "fusion:" + FUSION_AREAS[d["area_id"]],
                     "partner": ("fusion", d["area_id"], d["room"], d["door"]), "excluded": excl,
                     "label": "%s room %d door %d (%s, %s edge)" % (FUSION_AREAS[s["area_id"]], s["room"], s["door"],
                                                                    kind, s["edge"])}
    for t in aconn["transition_rooms"]:
        doors = {d["side"]: d for d in t["doors"]}
        for side in ("left", "right"):
            other = doors[OPPOSITE[side]]
            key = ("aria", t["room"], side)
            ends[key] = {"key": key, "engine": "aria", "kind": "horizontal", "class": "transition",
                         "group": "forbidden" if t["room"] in ARIA_EXCLUDED else "transition", "out": side,
                         "in": OPPOSITE[side], "area_from": "aria:" + other["to_sector"],
                         "area_to": "aria:" + doors[side]["to_sector"], "partner": None,
                         "neighbour": doors[side]["to"], "walks_into_room": other["to"],
                         "excluded": ARIA_EXCLUDED.get(t["room"]), "room_ptr": _int(t["ptr"]),
                         "label": "transition room %s, %s door (toward %s %s)" % (t["room"], side, doors[side]["to"],
                                                                                 doors[side]["to_sector"])}
    return ends


def match_records(raw, fconn, aconn, table):
    """Join crossings/<engine>.json records to boundary ends. Returns (ends_by_ref, notes):
    ends_by_ref: {"<engine>/<name>" (exit or arrival ref): end key}; a record that is not a boundary end is absent."""
    by_ref, notes = {}, []
    # The inventory lists the one door record of each transition room that changes sector; the room's other door
    # record sits in the same 16-byte-per-door list (room header +0x18), so its address follows from the door index.
    door_rec = {}
    trans = {t["room"]: t for t in aconn["transition_rooms"]}
    for r in aconn["inter_sector_records"]:
        if r.get("src_is_transition_room") and r["src_room"] in trans:
            base = _int(r["door_rec"]) - 16 * r["door_index"]
            for d in trans[r["src_room"]]["doors"]:
                door_rec[base + 16 * d["door_index"]] = ("aria", r["src_room"], d["side"])
    room_by_ptr = {_int(t["ptr"]): t["room"] for t in aconn["transition_rooms"]}
    for kind in ("exits", "arrivals"):
        for r in raw["fusion"].get(kind, []):
            key = ("fusion", _int(r["area"]), _int(r["room"]), _int(r["door"]))
            if key in table:
                by_ref[(kind[:-1], "fusion/" + r["name"])] = key
            else:
                notes.append("fusion %s %s: not a boundary end (area %d room %d door %d)" % (kind[:-1], r["name"],
                                                                                           *key[1:]))
        for r in raw["aria"].get(kind, []):
            if kind == "exits":
                key = door_rec.get(_int(r["door"]))
            else:
                room = room_by_ptr.get(_int(r["room"]))
                # walking left in = came in through the right door, and the other way round
                key = ("aria", room, "right" if _int(r["facing"]) else "left") if room else None
            if key in table:
                by_ref[(kind[:-1], "aria/" + r["name"])] = key
            else:
                notes.append("aria %s %s: not a boundary end" % (kind[:-1], r["name"]))
    return by_ref, notes


class World:
    """The boundary ends present in crossings/ and the refs that name them."""

    def __init__(self, raw, fconn=None, aconn=None, allow_passages=False, table=None, by_ref=None):
        if table is None:
            if fconn is None:
                fconn, aconn = connectors()
            table = boundary_table(fconn, aconn, allow_passages)
            by_ref, self.notes = match_records(raw, fconn, aconn, table)
        else:
            self.notes = []
        self.table, self.by_ref = table, by_ref
        self.exit_of, self.arrival_of, self.exits_for, self.arrivals_for = {}, {}, {}, {}
        for (kind, ref), key in by_ref.items():   # in file order: the first exit record of a door is the live one
            (self.exit_of if kind == "exit" else self.arrival_of).setdefault(key, ref)
            (self.exits_for if kind == "exit" else self.arrivals_for).setdefault(key, []).append(ref)

    def end(self, kind, ref):
        return self.table.get(self.by_ref.get((kind, ref)))

    def pref(self, kind, key):
        """The record a generated seed links for an end: for an Aria end the systematic bound-* record when there is
        one (the older dance-hall-03-23 arrival still writes the neighbour's current sector/room bytes,
        m2-boundaries-aria.md 3; an Aria exit may be a later record of its door, rule W6), else the first record."""
        refs = (self.exits_for if kind == "exit" else self.arrivals_for).get(key, [])
        if key[0] == "aria":
            for r in refs:
                if r.split("/", 1)[1].startswith("bound-"):
                    return r
        return refs[0] if refs else None

    def complete_ends(self):
        """Ends with both an exit and an arrival record, in a stable order."""
        return sorted(k for k in self.table if k in self.exit_of and k in self.arrival_of)


# ---------------------------------------------------------------- rules

def facing_ok(x, y):
    """May exit end x lead into arrival end y? (W4)"""
    if x["kind"] == "elevator" and y["kind"] == "elevator":
        return x["out"] == y["in"]
    if x["kind"] == "elevator" or y["kind"] == "elevator":
        other = y if x["kind"] == "elevator" else x
        return other["engine"] == "aria"        # mixed form: Fusion elevator <-> Aria horizontal buffer end
    return x["out"] == y["in"]


def check(links, world, groups=None):
    """World rules on a list of {"exit", "arrival"} -> (errors, warnings). groups: the end groups a seed's crossing
    settings put in play (resolve_settings; a links file written by gen_options carries them in "crossings"): an end
    of another group is refused (W1). None: the architecture's exclusions (7.2) and the passages are refused."""
    errors, warnings = [], []
    seen_x, seen_a, pairs = {}, {}, set()
    linked_x = {ln.get("exit") for ln in links}
    for i, ln in enumerate(links):
        xr, ar = ln.get("exit"), ln.get("arrival")
        what = "link %d (%s -> %s)" % (i, xr, ar)
        x, y = world.end("exit", xr), world.end("arrival", ar)
        if x is None or y is None:
            errors.append("%s: W1 %s is not a boundary end" % (what, xr if x is None else ar))
            continue
        for e in (x, y):
            if groups is not None:
                if group_of(e) not in groups:
                    errors.append("%s: W1 %s is in group %s, which the seed's crossing settings leave vanilla (%s)"
                                  % (what, e["label"], group_of(e), ", ".join(groups) or "no group"))
            elif e["excluded"]:
                errors.append("%s: W1 %s is excluded: %s" % (what, e["label"], e["excluded"]))
        if xr in seen_x:
            errors.append("%s: W2 exit already linked by link %d" % (what, seen_x[xr]))
        if ar in seen_a:
            errors.append("%s: W2 arrival already the target of link %d (each end is used at most once)"
                          % (what, seen_a[ar]))
        if x["engine"] == "fusion" and world.exit_of.get(x["key"]) != xr:
            errors.append("%s: W6 exit %s is shadowed by the earlier exit record %s for the same door (link that one)"
                          % (what, xr, world.exit_of[x["key"]]))
        elif x["engine"] == "aria":
            recs = world.exits_for.get(x["key"], [])
            earlier = [r for r in recs[:recs.index(xr)] if r in linked_x] if xr in recs else []
            if earlier:
                errors.append("%s: W6 exit %s is shadowed by the earlier linked exit record %s for the same door (the "
                              "Aria hook takes the first linked record of a door)" % (what, xr, earlier[0]))
        seen_x.setdefault(xr, i)
        seen_a.setdefault(ar, i)
        if x["key"] == y["key"]:
            errors.append("%s: W5 an end linked to itself turns the hero around" % what)
        elif not facing_ok(x, y):
            errors.append("%s: W4 facing: the hero walks %s out of %s but %s into %s" % (
                what, x["out"], x["label"], y["in"], y["label"]))
        pairs.add((x["key"], y["key"]))
    for (xk, yk) in sorted(pairs):
        if (yk, xk) not in pairs:
            errors.append("W3 one-way link: %s -> %s has no link back (needs exit %s -> arrival %s)" % (
                world.exit_of.get(xk), world.arrival_of.get(yk), world.exit_of.get(yk, "<no exit record>"),
                world.arrival_of.get(xk, "<no arrival record>")))
    linked = {xk for xk, _ in pairs}
    aria_rooms = {}
    for k in linked | {yk for _, yk in pairs}:
        if k[0] == "aria":
            aria_rooms.setdefault(k[1], set()).add(k[2])
    for room, sides in sorted(aria_rooms.items()):
        if len(sides) > 1:
            errors.append("W8 transition room %s has both doors linked; it must keep one vanilla door so the hero "
                          "arriving there can walk into the castle" % room)
    for k in sorted(linked):
        p = world.table[k]["partner"]
        if p is not None and p not in linked:
            warnings.append("orphan: %s is linked but its vanilla partner %s is not; the partner now leads one way "
                            "into %s's room" % (world.table[k]["label"], world.table[p]["label"],
                                                world.table[k]["label"]))
    return errors, warnings


# ---------------------------------------------------------------- generator

def generate(world, seed):
    """A bridged demo world: Fusion ends into the castle as far as the rules allow, one end per transition room (W8,
    the room's other door stays vanilla and leads into the castle). Returns (links, unlinked [(label, reason)], pairs [(a, b, form)])."""
    rng = random.Random(seed)
    unlinked, usable = [], []
    for k, e in sorted(world.table.items()):
        if e["excluded"]:
            unlinked.append((e, e["excluded"]))
        elif k not in world.exit_of or k not in world.arrival_of:
            unlinked.append((e, "no %s record in crossings/%s.json yet" % (
                "exit" if k not in world.exit_of else "arrival", e["engine"])))
        else:
            usable.append(e)
    # A Fusion end whose vanilla partner cannot be linked stays vanilla too, so no end is left an orphan.
    keys = {e["key"] for e in usable}
    for e in list(usable):
        p = e["partner"]
        if p is not None and p not in keys:
            usable.remove(e)
            unlinked.append((e, "its vanilla partner %s cannot be linked (kept as a vanilla pair)"
                             % world.table[p]["label"]))

    def pool(pred):
        lst = [e for e in usable if pred(e)]
        rng.shuffle(lst)
        return lst

    # W8: each transition room links at most one end. Choose the side by what the Fusion pools need (a Fusion end
    # walking left out needs an Aria end walked into leftwards, the room's right end; and the other way round); the
    # other side stays vanilla and leads into the castle.
    f_need = {"right": sum(1 for e in usable if e["engine"] == "fusion" and e["kind"] == "horizontal" and e["out"] == "left"),
              "left": sum(1 for e in usable if e["engine"] == "fusion" and e["kind"] == "horizontal" and e["out"] == "right")}
    rooms = sorted({e["key"][1] for e in usable if e["engine"] == "aria"})
    rng.shuffle(rooms)
    for room in rooms:
        sides = [e for e in usable if e["key"][:2] == ("aria", room)]
        if len(sides) < 2:
            continue
        want = max(("right", "left"), key=lambda s: (f_need[s], rng.random()))
        f_need[want] -= 1
        for e in sides:
            if e["out"] != want:
                usable.remove(e)
                unlinked.append((e, "kept vanilla: the room's other end is linked and this door leads into the castle "
                                    "(W8)"))

    f_left = pool(lambda e: e["engine"] == "fusion" and e["kind"] == "horizontal" and e["out"] == "left")
    f_right = pool(lambda e: e["engine"] == "fusion" and e["kind"] == "horizontal" and e["out"] == "right")
    f_elev = pool(lambda e: e["engine"] == "fusion" and e["kind"] == "elevator")
    a_left = pool(lambda e: e["engine"] == "aria" and e["out"] == "left")
    a_right = pool(lambda e: e["engine"] == "aria" and e["out"] == "right")
    pairs = []
    # 1. Fusion horizontal ends into the castle, facing-correct: walk left out of Fusion, walk left into Aria.
    for fl, ar in ((f_left, a_right), (f_right, a_left)):
        while fl and ar:
            pairs.append((fl.pop(), ar.pop(), "fusion-aria"))
    # 2. Elevators into the castle (mixed form), taking from the larger Aria pool first.
    # Both ends of a vanilla elevator go together (or neither), so no elevator is left an orphan.
    while len(f_elev) >= 2 and len(a_left) + len(a_right) >= 2:
        x = f_elev.pop()
        mate = next((e for e in f_elev if e["key"] == x["partner"]), None)
        if mate is None:
            f_elev.insert(0, x)
            break
        f_elev.remove(mate)
        for e in (x, mate):
            ap = a_left if len(a_left) >= len(a_right) else a_right
            pairs.append((e, ap.pop(), "elevator-aria (mixed)"))
    # 3. What is left pairs inside its own game, facing-correct, never with its own room or vanilla partner.
    def same_game(left, right, form):
        while left and right:
            x = left.pop()
            for j in range(len(right) - 1, -1, -1):
                y = right[j]
                if x["key"][:2] != y["key"][:2] and x["partner"] != y["key"]:
                    pairs.append((x, right.pop(j), form))
                    break
            else:
                unlinked.append((x, "no facing-compatible partner left"))
    same_game(a_left, a_right, "aria-aria")
    same_game(f_left, f_right, "fusion-fusion")
    downs = [e for e in f_elev if e["out"] == "down"]
    ups = [e for e in f_elev if e["out"] == "up"]
    same_game(downs, ups, "elevator-elevator")
    for e in f_left + f_right + a_left + a_right + downs + ups:
        unlinked.append((e, "no facing-compatible partner left (counts)"))
    # a Fusion end left over together with its vanilla partner simply keeps its vanilla link (no orphan)
    left_keys = {e["key"] for e, _ in unlinked}
    unlinked = [(e, "kept as a vanilla pair with %s" % world.table[e["partner"]]["label"])
                if r.startswith("no facing") and e["partner"] in left_keys else (e, r) for e, r in unlinked]
    links = []
    for x, y, _ in pairs:
        links.append({"exit": world.exit_of[x["key"]], "arrival": world.arrival_of[y["key"]]})
        links.append({"exit": world.exit_of[y["key"]], "arrival": world.arrival_of[x["key"]]})
    return links, unlinked, pairs


# ---------------------------------------------------------------- link options (docs/design/m14-crossings.md)
# The lead (2026-11-21): crossings at Fusion's elevators and sector tubes and Aria's area transition hallways, with
# options for how random; the default every Aria transition, all the numbered tubes between sectors and the six main
# sector elevators. A seed's settings name a preset and may override its groups and its pairing.

SETTINGS_VERSION = 1
GROUPS = {
    "tube": "Fusion's numbered tubes between sectors: the six tubes whose two rooms are 19x14 tube rooms (12 ends)",
    "elevator": "Fusion's six main elevators, Main Deck - Sector 1 to 6 (12 ends)",
    "transition": "Aria's area transition rooms outside the Forbidden Area (14 rooms, one end each: W8)",
    "forbidden": "Aria's two Forbidden Area transition rooms, 02-13 and 10-07 (one end each: W8)",
    "side-link": "Fusion's AQA-ARC side link, Sector 4 room 23 - Sector 5 room 50 (2 ends; large rooms, no tube)",
    "passage": "Fusion's three one-block passages, Main Deck - Sector 2 (two) and Main Deck - Sector 6 (6 ends, 16 px "
               "tall: Samus arrives as a ball; Soma does not fit, port-terrain-fit.md)",
    "lab-elevator": "Fusion's Restricted Lab elevator (2 ends; story-bound, m2-boundaries-elevators.md 6)",
}
PAIRINGS = {
    "cross-only": "every link joins the station and the castle; Fusion ends without a castle partner keep their "
                  "vanilla link, castle rooms without one keep their doors",
    "cross-first": "as many station-castle links as the castle's rooms allow, then the rest inside its own game",
    "any": "any legal pair, inside a game or across, drawn at random",
}
PRESETS = {
    "vanilla": {"groups": [], "pairing": "cross-first",
                "comment": "no crossing link: every door leads where it does in its own game"},
    "sectors": {"groups": ["elevator", "transition", "forbidden"], "pairing": "cross-only",
                "comment": "the middle option: only the six main elevators cross; each of their 12 ends leads into a "
                           "castle transition, the tubes and the rest of each game stay vanilla"},
    "default": {"groups": ["tube", "elevator", "transition", "forbidden"], "pairing": "cross-first",
                "comment": "the lead's default (2026-11-21): every Aria transition, the numbered tubes, the six main "
                           "elevators"},
    "all": {"groups": list(GROUPS), "pairing": "any",
            "comment": "every boundary end of both games, any legal pair"},
}
SETTINGS_KEYS = {"version", "preset", "groups", "pairing", "keep_vanilla", "seed"}


def group_of(e):
    """An end's option group (boundary_table sets it; synthetic test ends may leave it out)."""
    if e.get("group"):
        return e["group"]
    if e["engine"] == "aria":
        return "transition"
    return {"elevator": "elevator", "passage": "passage"}.get(e.get("class"), "tube")


def resolve_settings(settings=None):
    """A seed's crossing settings -> the full form {version, preset, groups, pairing, keep_vanilla, seed}. Accepts
    the whole settings document (its "crossings" member) or the crossings member itself; missing keys come from the
    preset (default "default"). Raises WorldError on anything unknown."""
    s = settings or {}
    if not isinstance(s, dict):
        raise WorldError("crossing settings must be an object")
    c = s.get("crossings", s) if "crossings" in s else s
    if not isinstance(c, dict):
        raise WorldError("\"crossings\" must be an object")
    extra = set(c) - SETTINGS_KEYS
    if extra:
        raise WorldError("crossing settings: unknown keys %s (known: %s)" % (", ".join(sorted(extra)),
                                                                           ", ".join(sorted(SETTINGS_KEYS))))
    if c.get("version", SETTINGS_VERSION) != SETTINGS_VERSION:
        raise WorldError("crossing settings: version %r, this tool reads version %d" % (c.get("version"),
                                                                                       SETTINGS_VERSION))
    preset = c.get("preset", "default")
    if preset not in PRESETS:
        raise WorldError("crossing settings: preset %r is none of %s" % (preset, ", ".join(PRESETS)))
    groups = c.get("groups", PRESETS[preset]["groups"])
    if not isinstance(groups, list) or any(g not in GROUPS for g in groups) or len(set(groups)) != len(groups):
        raise WorldError("crossing settings: groups must be a list of distinct names from %s, not %r"
                         % (", ".join(GROUPS), groups))
    pairing = c.get("pairing", PRESETS[preset]["pairing"])
    if pairing not in PAIRINGS:
        raise WorldError("crossing settings: pairing %r is none of %s" % (pairing, ", ".join(PAIRINGS)))
    keep = c.get("keep_vanilla", [])
    if not isinstance(keep, list) or not all(isinstance(k, str) for k in keep):
        raise WorldError("crossing settings: keep_vanilla must be a list of end names")
    seed = c.get("seed")
    if seed is not None and not isinstance(seed, int):
        raise WorldError("crossing settings: seed must be an integer")
    return {"version": SETTINGS_VERSION, "preset": preset, "groups": [g for g in GROUPS if g in groups],
            "pairing": pairing, "keep_vanilla": sorted(keep), "seed": seed}


def end_name(world, key):
    """The name of an end as settings and reports give it: its preferred exit record ("aria/bound-09-24-left")."""
    return world.pref("exit", key) or world.pref("arrival", key)


def _pool(world, cfg):
    """(fusion ends, {room: [aria ends]}, unlinked [(end, reason)]) for resolved settings."""
    keep = set(cfg["keep_vanilla"])
    known = {r for (_, r) in world.by_ref}
    unknown = sorted(keep - known)
    if unknown:
        raise WorldError("crossing settings: keep_vanilla names no end: %s" % ", ".join(unknown))
    keep_keys = {world.by_ref[(k, r)] for (k, r) in world.by_ref if r in keep}
    fusion, rooms, unlinked = [], {}, []
    for k, e in sorted(world.table.items()):
        g = group_of(e)
        if g not in cfg["groups"]:
            unlinked.append((e, "group %s is not in the settings' groups" % g))
        elif k in keep_keys:
            unlinked.append((e, "kept vanilla by the settings (keep_vanilla)"))
        elif world.pref("exit", k) is None or world.pref("arrival", k) is None:
            unlinked.append((e, "no %s record in crossings/%s.json yet" % (
                "exit" if world.pref("exit", k) is None else "arrival", e["engine"])))
        elif e["engine"] == "fusion":
            fusion.append(e)
        else:
            rooms.setdefault(k[1], []).append(e)
    keys = {e["key"] for e in fusion}
    for e in list(fusion):          # a Fusion end whose vanilla partner stays vanilla stays too: no orphan
        if e["partner"] not in keys:
            fusion.remove(e)
            unlinked.append((e, "its vanilla partner %s stays vanilla (kept as a vanilla pair)"
                             % (world.table[e["partner"]]["label"] if e["partner"] in world.table else e["partner"])))
    return fusion, rooms, unlinked


def _aria_side_for(f):
    """The side of a transition room that may pair with Fusion end f (W4): a walk-left Fusion exit needs the hero to
    walk left into the room, through its right door; an elevator takes either side (None)."""
    if f["kind"] == "elevator":
        return None
    return "right" if f["out"] == "left" else "left"


def _fusion_ok(x, y):
    """May Fusion ends x and y pair inside Fusion? Not an end with itself or its own vanilla partner (that is the
    vanilla link), not two ends of one area (a loop inside a sector), and facing-correct both ways (W4)."""
    return (x["key"] != y["key"] and x["partner"] != y["key"] and x["kind"] == y["kind"]
            and x["area_from"] != y["area_from"] and facing_ok(x, y) and facing_ok(y, x))


def _orient(world, rooms, rng):
    """Choose, per transition room of the pool, the one end that may be linked (W8), so that every castle area keeps
    at least one transition room that still leads into it. Linking a room's end on area A's side takes A's way in
    through that room (A's own door still leads into the room, but nothing in the room leads back to A), so an area
    whose every room were linked on its side could not be entered at all (the Arena has a single room). A room whose
    two sides are both last ways in stays vanilla in this attempt. Returns {room: [the chosen end]}."""
    ways_in = {}
    for t, e in world.table.items():               # every transition room counts, linked or not
        if e["engine"] == "aria":
            ways_in[e["area_to"]] = ways_in.get(e["area_to"], 0) + 1
    out = {}
    order = sorted(rooms)
    rng.shuffle(order)
    for r in order:
        sides = list(rooms[r])
        rng.shuffle(sides)
        for e in sides:
            if ways_in[e["area_to"]] > 1:
                ways_in[e["area_to"]] -= 1
                out[r] = [e]
                break
    return out


def _match(fusion, rooms, pairing, rng):
    """One random matching -> (pairs [(a, b, form)], leftover fusion ends, leftover rooms) or None (dead end)."""
    fusion = list(fusion)
    rng.shuffle(fusion)
    room_ids = sorted(rooms)
    rng.shuffle(room_ids)
    free_rooms = {r: {e["out"]: e for e in rooms[r]} for r in room_ids}
    pairs, done = [], set()

    def take_room(side):
        cands = [r for r in free_rooms if side is None or side in free_rooms[r]]
        if not cands:
            return None
        r = rng.choice(cands)
        sides = free_rooms.pop(r)
        return sides[side] if side else sides[rng.choice(sorted(sides))]

    def fusion_partner(x, pool):
        cands = [y for y in pool if y["key"] not in done and _fusion_ok(x, y)]
        return rng.choice(cands) if cands else None

    if pairing in ("cross-first", "cross-only"):
        n_cross = min(len(fusion), len(free_rooms))
        if pairing == "cross-only":
            # whole vanilla boundaries cross (both ends) or stay vanilla (both ends): no orphan, no same-game link
            units, seen = [], set()
            for e in fusion:
                if e["key"] not in seen:
                    units.append((e, next(p for p in fusion if p["key"] == e["partner"])))
                    seen |= {e["key"], e["partner"]}
            crossing = [e for u in units[:n_cross // 2] for e in u]
        else:
            if (len(fusion) - n_cross) % 2:
                n_cross -= 1
            # the same-game pairs first, so that what is left over can always pair inside Fusion
            m = (len(fusion) - n_cross) // 2
            for x in fusion:
                if m == 0:
                    break
                if x["key"] in done:
                    continue
                y = fusion_partner(x, fusion)
                if y is None:
                    continue
                done |= {x["key"], y["key"]}
                pairs.append((x, y, "%s-%s (fusion)" % (x["class"], y["class"])))
                m -= 1
            if m:
                return None
            crossing = [e for e in fusion if e["key"] not in done]
        # the most constrained first: horizontal ends need a given side, elevators take either
        crossing.sort(key=lambda e: e["kind"] == "elevator")
        for x in crossing:
            a = take_room(_aria_side_for(x))
            if a is None:
                return None
            done.add(x["key"])
            pairs.append((x, a, "%s-transition (cross)" % x["class"]))
        left = [e for e in fusion if e["key"] not in done]
        if pairing == "cross-only":
            # what does not cross stays vanilla in whole boundaries
            if any(e["partner"] not in {f["key"] for f in left} for e in left):
                return None
    else:   # any: each Fusion end draws any free compatible partner, a Fusion end or a castle room alike
        def options(x):
            side = _aria_side_for(x)
            return (side, [y for y in fusion if y["key"] not in done and _fusion_ok(x, y)],
                    [r for r in free_rooms if side is None or side in free_rooms[r]])
        while True:
            todo = [x for x in fusion if x["key"] not in done]
            if not todo:
                break
            # the end with the fewest partners first (ties at random), so the last ones are not left without any
            x = min(todo, key=lambda e: (sum(map(len, options(e)[1:])), rng.random()))
            side, fy, ry = options(x)
            if not fy and not ry:
                return None
            pick = rng.randrange(len(fy) + len(ry))
            done.add(x["key"])
            if pick < len(fy):
                y = fy[pick]
                done.add(y["key"])
                pairs.append((x, y, "%s-%s (fusion)" % (x["class"], y["class"])))
            else:
                r = ry[pick - len(fy)]
                sides = free_rooms.pop(r)
                a = sides[side] if side else sides[rng.choice(sorted(sides))]
                pairs.append((x, a, "%s-transition (cross)" % x["class"]))
        left = [e for e in fusion if e["key"] not in done]
        if left:
            return None
    # castle rooms left over: pairs inside the castle (cross-first, any), one end of each room (W8)
    if pairing != "cross-only":
        rest = list(free_rooms)
        rng.shuffle(rest)
        while len(rest) >= 2:
            r1 = rest.pop()
            for j in range(len(rest) - 1, -1, -1):
                r2 = rest[j]
                opts = [(s, OPPOSITE[s]) for s in ("left", "right")
                        if s in free_rooms[r1] and OPPOSITE[s] in free_rooms[r2]]
                if opts:
                    s1, s2 = rng.choice(opts)
                    pairs.append((free_rooms.pop(r1)[s1], free_rooms.pop(r2)[s2], "transition-transition"))
                    rest.pop(j)
                    break
    return pairs, left, sorted(free_rooms)


def strongly_connected(links, world):
    """(ok, facts): every area of both games reachable from both starts (Samus's ship on the Main Deck, Soma's start
    in the Castle Corridor) and back, ignoring items, locks and heroes (the area graph of graph())."""
    edges, _ = graph(links, world)
    nodes = set(edges) | {b for v in edges.values() for b in v}
    areas = sorted(a for a in nodes if not a.startswith(ROOM_NODE))

    def reach(src, fwd=True):
        seen, todo = {src}, [src]
        rev = {}
        if not fwd:
            for a, bs in edges.items():
                for b in bs:
                    rev.setdefault(b, set()).add(a)
        nxt = edges if fwd else rev
        while todo:
            a = todo.pop()
            for b in nxt.get(a, ()):
                if b not in seen:
                    seen.add(b)
                    todo.append(b)
        return seen
    facts = {}
    for s in STARTS:
        if s not in nodes:
            facts[s] = {"missing": True}
            continue
        f, b = reach(s), reach(s, fwd=False)
        facts[s] = {"unreached": [a for a in areas if a not in f], "no_way_back": [a for a in areas if a not in b]}
    ok = all(not v.get("missing") and not v["unreached"] and not v["no_way_back"] for v in facts.values())
    return ok, facts


def one_way_neighbours(links, world):
    """For each linked Aria end: its neighbour on the linked side still enters the transition room through its own
    door (vanilla), but nothing in the room leads back to it (the room's door on that side leads into the other
    world). [{room, side, neighbour, enters, leaves_to}]: lane G's logic needs these directed edges."""
    out = []
    for ln in links:
        x = world.end("exit", ln["exit"])
        if x and x["engine"] == "aria":
            y = world.end("arrival", ln["arrival"])
            out.append({"room": x["key"][1], "side": x["key"][2], "neighbour": x.get("neighbour"),
                        "neighbour_area": x["area_to"], "enters": "transition room %s at its %s edge, walking %s"
                        % (x["key"][1], x["key"][2], x["in"]), "room_door_leads_to": ln["arrival"],
                        "linked_end": ln["exit"], "arrival_label": y["label"] if y else None})
    return out


def gen_options(world, settings=None, seed=None, attempts=2000):
    """A seed's link table from its crossing settings (resolve_settings). Deterministic from (settings, seed). Each
    attempt is a random legal matching (W1-W8 by construction); the first whose area graph is strongly connected
    from both starts is kept (the vanilla preset has no links and is not judged: its two worlds are joined only
    outside the link table). Returns the links document (the format of crossings/links-world.json, with the resolved
    settings under "crossings")."""
    cfg = resolve_settings(settings)
    if seed is None:
        seed = cfg["seed"] if cfg["seed"] is not None else 1
    cfg = dict(cfg, seed=seed)
    fusion, rooms, unlinked = _pool(world, cfg)
    rng = random.Random(seed)
    result = None
    for attempt in range(1, attempts + 1):
        m = _match(fusion, _orient(world, rooms, rng), cfg["pairing"], rng)
        if m is None:
            continue
        pairs, left, free_rooms = m
        links = []
        for x, y, _ in pairs:
            links.append({"exit": world.pref("exit", x["key"]), "arrival": world.pref("arrival", y["key"])})
            links.append({"exit": world.pref("exit", y["key"]), "arrival": world.pref("arrival", x["key"])})
        errors, warnings = check(links, world, groups=cfg["groups"])
        if errors:
            raise WorldError("gen_options made links that break the rules (a bug):\n  " + "\n  ".join(errors))
        ok, conn = strongly_connected(links, world)
        if ok or not links:
            result = (attempt, pairs, left, free_rooms, links, warnings, conn)
            break
    if result is None:
        raise WorldError("no strongly connected world in %d attempts for %r" % (attempts, cfg))
    attempt, pairs, left, free_rooms, links, warnings, conn = result
    un = [{"end": end_name(world, e["key"]), "label": e["label"], "reason": r} for e, r in unlinked]
    un += [{"end": end_name(world, e["key"]), "label": e["label"],
            "reason": "kept as a vanilla pair (no partner left in this seed)"} for e in left]
    for room in free_rooms:
        for e in rooms[room]:
            un.append({"end": end_name(world, e["key"]), "label": e["label"],
                       "reason": "no partner left in this seed: the room keeps both its doors"})
    for room, es in sorted(rooms.items()):
        used = {k for x, y, _ in pairs for k in (x["key"], y["key"])}
        if room not in free_rooms:
            for e in es:
                if e["key"] not in used:
                    un.append({"end": end_name(world, e["key"]), "label": e["label"],
                               "reason": "kept vanilla: the room's other end is linked and this door leads into "
                                         "the castle (W8)"})
    doc = {"comment": "Generated by tools/world_links.py gen --preset/--settings from the ends of crossings/fusion.json "
                      "and crossings/aria.json (docs/design/m14-crossings.md). Each pair is two coupled one-way "
                      "links. Regenerate, do not edit.",
           "rules": "world", "crossings": cfg, "attempt": attempt, "links": links,
           "pairs": [{"a": end_name(world, x["key"]), "b": end_name(world, y["key"]), "form": f} for x, y, f in pairs],
           "unlinked": sorted(un, key=lambda u: u["end"]),
           "one_way_neighbours": one_way_neighbours(links, world),
           "connected": conn, "warnings": warnings}
    return doc


def end_catalog(world):
    """Every boundary end with the facts lane G's logic needs to join the two games' graphs at the links."""
    out = []
    for k, e in sorted(world.table.items()):
        row = {"end": end_name(world, k), "exit": world.pref("exit", k), "arrival": world.pref("arrival", k),
               "engine": e["engine"], "group": group_of(e), "class": e["class"], "out": e["out"], "in": e["in"],
               "area": e["area_from"], "vanilla_to": e["area_to"], "label": e["label"]}
        if e["engine"] == "fusion":
            row.update({"fusion_area": k[1], "fusion_room": k[2], "fusion_door": k[3],
                        "partner": end_name(world, e["partner"]) if e["partner"] in world.table else None})
        else:
            row.update({"aria_room": k[1], "side": k[2], "neighbour": e.get("neighbour"),
                        "walks_into_room": e.get("walks_into_room"),
                        "note": "arriving puts the hero in transition room %s at its %s edge; walking %s leads "
                                "through its other door into %s (%s)" % (k[1], k[2], e["in"], e.get("walks_into_room"),
                                                                         e["area_from"])})
        out.append(row)
    return out


# ---------------------------------------------------------------- reachability

def graph(links, world):
    """Area graph: vanilla boundary links, with each linked exit redirected. Each transition room is its own node
    (ROOM_NODE + room): an arrival through an Aria end lands in the room, which reaches a castle area only through a
    door that still leads to its vanilla neighbour. Returns (edges {node: set}, reachable areas without room nodes)."""
    target = {}
    for ln in links:
        x, y = world.end("exit", ln["exit"]), world.end("arrival", ln["arrival"])
        if x and y:
            target[x["key"]] = y
    edges = {}

    def node(y):
        # arriving through a Fusion end puts the hero in that end's room, in its area; arriving through an Aria end
        # puts the hero in the transition room itself, which leads on only through its doors
        return y["area_from"] if y["engine"] == "fusion" else ROOM_NODE + y["key"][1]

    for k, e in world.table.items():
        y = target.get(k)
        dst = e["area_to"] if y is None else node(y)
        if e["engine"] == "fusion":
            edges.setdefault(e["area_from"], set()).add(dst)
        else:
            # the castle neighbour's door always leads into the room; from the room this door leads to its vanilla
            # neighbour, or into the other world when linked
            edges.setdefault(e["area_to"], set()).add(ROOM_NODE + k[1])
            edges.setdefault(ROOM_NODE + k[1], set()).add(dst)
    seen, todo = {START}, [START]
    while todo:
        a = todo.pop()
        for b in sorted(edges.get(a, ())):
            if b not in seen:
                seen.add(b)
                todo.append(b)
    return edges, {a for a in seen if not a.startswith(ROOM_NODE)}


def area_report(links, world):
    edges, seen = graph(links, world)
    nodes = sorted(set(edges) | {b for v in edges.values() for b in v})
    areas = [a for a in nodes if not a.startswith(ROOM_NODE)]
    back = {START}
    changed = True
    while changed:                                   # areas from which the start can be reached again
        changed = False
        for a in nodes:
            if a not in back and edges.get(a, set()) & back:
                back.add(a)
                changed = True
    lines = ["Areas reachable from %s (ignoring items and locks): %d of %d" % (START, len(seen), len(areas)),
             "Areas reachable but with no way back to %s: %s" % (START, ", ".join(sorted(seen - back)) or "none"),
             "(a transition room reaches a castle area only through a door that still leads to its neighbour)"]
    for a in areas:
        lines.append("  %s %-34s -> %s" % ("+" if a in seen else "-", a, ", ".join(sorted(edges.get(a, ())))))
    return lines, seen, areas


# ---------------------------------------------------------------- CLI

def exit_door_types(links, rom_path, name=None):
    """Rule W7 (docs/design/m2-boundaries.md): Fusion's exit hook (src/fusion/crossing.c fusion_try_exit) runs inside
    ConnectionCheckAreaConnection, which vanilla reaches only for AREA_CONNECTION doors. A base that rewrites a door's
    type (MARS's elevator and tube shuffle sets NO_HATCH, type 2, on a pair inside one area: port-mars-bounds.md
    section 5) silently turns a listed exit into an ordinary door to the base's destination. So every linked Fusion
    exit must be AREA_CONNECTION (low nibble 1) in the ROM the image is built from. rom_path: a file, or the ROM's
    bytes (then name says which base it is). Returns the errors."""
    import fusion_doors
    with open(os.path.join(CROSSINGS_DIR, "fusion.json"), encoding="utf-8") as f:
        fex = {e["name"]: e for e in json.load(f)["exits"]}
    if isinstance(rom_path, (bytes, bytearray)):
        rom, name = bytes(rom_path), name or "the Fusion base"
    else:
        with open(rom_path, "rb") as f:
            rom = f.read()
        name = name or os.path.basename(rom_path)
    errors, cache = [], {}
    for ln in links:
        if not ln["exit"].startswith("fusion/"):
            continue
        e = fex.get(ln["exit"].split("/", 1)[1])
        if e is None:
            continue
        if e["area"] not in cache:
            cache[e["area"]] = fusion_doors.doors(rom, e["area"])
        t = cache[e["area"]][e["door"]]["type"]
        if t & 0xF != 1:
            errors.append("W7: %s (area %d door %d) has door type 0x%02X in %s, not AREA_CONNECTION: the exit hook "
                          "would never see it" % (ln["exit"], e["area"], e["door"], t, name))
    return errors


def load_raw(links_file=None):
    import crossings
    return crossings.load(links=links_file)


def settings_groups(doc):
    """The groups a links document's crossing settings put in play (None: a file without settings, the older rule
    set of architecture 7.2)."""
    c = doc.get("crossings") if isinstance(doc, dict) else None
    return resolve_settings(c)["groups"] if c is not None else None


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("ends", "check", "gen", "graph", "options"))
    ap.add_argument("links", nargs="?", help="links file (check, graph); default crossings/links-world.json")
    ap.add_argument("--seed", type=int, default=None, help="gen: the seed (default 1, or the settings' own)")
    ap.add_argument("--out", help="gen: output file (default crossings/links-world.json; with --preset or "
                                  "--settings it must be given)")
    ap.add_argument("--preset", choices=sorted(PRESETS), help="gen: a crossing preset (docs/design/m14-crossings.md)")
    ap.add_argument("--settings", help="gen: a JSON file of crossing settings (the whole settings or their "
                                       "\"crossings\" member)")
    ap.add_argument("--json", action="store_true", help="ends: the end catalogue as JSON (for the generator)")
    ap.add_argument("--allow-passages", action="store_true")
    ap.add_argument("--connectors", help="folder with fusion_connectors.json and aria_connectors.json")
    ap.add_argument("--fusion-rom", help="check: also rule W7 on this Fusion ROM or base (e.g. a MARS seed): every "
                                         "linked Fusion exit must still be an AREA_CONNECTION door there")
    a = ap.parse_args(argv)
    if a.cmd == "options":
        print(json.dumps({"version": SETTINGS_VERSION, "keys": sorted(SETTINGS_KEYS), "groups": GROUPS,
                          "pairings": PAIRINGS, "presets": PRESETS, "default": resolve_settings({})}, indent=1))
        return 0
    links_file = a.links or os.path.relpath(WORLD_LINKS, ROOT)
    raw = load_raw(links_file if a.cmd in ("check", "graph") else None)
    fc, ac = connectors(a.connectors)
    world = World(raw, fc, ac, a.allow_passages)
    if a.cmd == "ends":
        if a.json:
            print(json.dumps(end_catalog(world), indent=1))
            return 0
        for k, e in sorted(world.table.items()):
            print("%-7s %-10s %-12s out %-5s %s%s | exit %s | arrival %s" % (
                e["engine"], e["class"], group_of(e), e["out"], e["label"],
                " [excluded: %s]" % e["excluded"] if e["excluded"] else "",
                world.exit_of.get(k, "-"), world.arrival_of.get(k, "-")))
        for n in world.notes:
            print("note:", n)
        return 0
    if a.cmd == "gen" and (a.preset or a.settings):
        if not a.out:
            raise SystemExit("world_links: gen --preset/--settings needs --out (crossings/links-world.json is seed 1 "
                             "of the older demo generator)")
        settings = {}
        if a.settings:
            with open(a.settings, encoding="utf-8") as f:
                settings = json.load(f)
        if a.preset:
            settings = dict(settings.get("crossings", settings), preset=a.preset)
        try:
            doc = gen_options(world, settings, a.seed)
        except WorldError as e:
            raise SystemExit("world_links: %s" % e)
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=1)
            f.write("\n")
        c = doc["crossings"]
        print("preset %s, pairing %s, seed %d (attempt %d): %d pairs, %d links -> %s" % (
            c["preset"], c["pairing"], c["seed"], doc["attempt"], len(doc["pairs"]), len(doc["links"]), a.out))
        for p in doc["pairs"]:
            print("  %-34s %s  <->  %s" % (p["form"], p["a"], p["b"]))
        print("unlinked: %d; one-way castle neighbours: %d" % (len(doc["unlinked"]), len(doc["one_way_neighbours"])))
        for w in doc["warnings"]:
            print("warning:", w)
        return 0
    if a.cmd == "gen":
        seed = 1 if a.seed is None else a.seed
        links, unlinked, pairs = generate(world, seed)
        errors, warnings = check(links, world)
        if errors:
            raise SystemExit("world_links: generated links break the rules:\n  " + "\n  ".join(errors))
        doc = {"comment": "Generated by tools/world_links.py gen --seed %d from the ends present in crossings/fusion.json "
                          "and crossings/aria.json. A fully bridged demo world: each pair is two coupled one-way "
                          "links. Regenerate, do not edit. Rules: docs/design/m2-world-links.md." % seed,
               "rules": "world", "seed": seed, "links": links,
               "unlinked": [{"end": e["label"], "reason": r} for e, r in unlinked]}
        out = a.out or WORLD_LINKS
        with open(out, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=1)
            f.write("\n")
        print("%d pairs, %d links -> %s" % (len(pairs), len(links), os.path.relpath(out, ROOT)))
        for x, y, form in pairs:
            print("  %-22s %s  <->  %s" % (form, x["label"], y["label"]))
        print("unlinked: %d" % len(unlinked))
        for e, r in unlinked:
            print("  %s: %s" % (e["label"], r))
        for w in warnings:
            print("warning:", w)
        lines, _, _ = area_report(links, world)
        print("\n".join(lines))
        return 0
    links = raw["links"].get("links", [])
    if a.cmd == "check":
        try:
            groups = settings_groups(raw["links"])
        except WorldError as e:
            raise SystemExit("world_links: %s" % e)
        errors, warnings = check(links, world, groups=groups)
        if a.fusion_rom:
            errors += exit_door_types(links, a.fusion_rom)
        for w in warnings:
            print("warning:", w)
        if errors:
            raise SystemExit("world_links: %d rule errors:\n  " % len(errors) + "\n  ".join(errors))
        print("%s: %d links follow the world rules%s" % (links_file, len(links), "" if groups is None else
                                                         " (crossing groups %s)" % ", ".join(groups)))
        return 0
    lines, _, _ = area_report(links, world)
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
