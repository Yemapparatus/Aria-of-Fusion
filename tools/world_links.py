#!/usr/bin/env python3
"""World links: the seed's link table between boundary ends, its rules, a demo generator and a reachability graph.

    python3 tools/world_links.py ends                     # every boundary end found in crossings/*.json
    python3 tools/world_links.py check [LINKS_FILE]       # the world rules on a links file (default links-world.json)
    python3 tools/world_links.py gen [--seed N] [--out F] # a fully bridged demo world -> crossings/links-world.json
    python3 tools/world_links.py graph [LINKS_FILE]       # areas reachable from the start, ignoring items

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
import subprocess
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
START = "fusion:Main Deck"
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
        ends[key] = {"key": key, "engine": "fusion", "kind": "elevator" if kind == "elevator" else "horizontal",
                     "class": kind, "out": out, "in": OPPOSITE[out],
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
            ends[key] = {"key": key, "engine": "aria", "kind": "horizontal", "class": "transition", "out": side,
                         "in": OPPOSITE[side], "area_from": "aria:" + other["to_sector"],
                         "area_to": "aria:" + doors[side]["to_sector"], "partner": None,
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
        self.exit_of, self.arrival_of, self.exits_for = {}, {}, {}
        for (kind, ref), key in by_ref.items():   # in file order: the first exit record of a door is the live one
            (self.exit_of if kind == "exit" else self.arrival_of).setdefault(key, ref)
            if kind == "exit":
                self.exits_for.setdefault(key, []).append(ref)

    def end(self, kind, ref):
        return self.table.get(self.by_ref.get((kind, ref)))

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


def check(links, world):
    """World rules on a list of {"exit", "arrival"} -> (errors, warnings)."""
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
            if e["excluded"]:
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

def exit_door_types(links, rom_path):
    """Rule W7 (docs/design/m2-boundaries.md): Fusion's exit hook (src/fusion/crossing.c fusion_try_exit) runs inside
    ConnectionCheckAreaConnection, which vanilla reaches only for AREA_CONNECTION doors. A base that rewrites a door's
    type (MARS's elevator and tube shuffle sets NO_HATCH, type 2, on a pair inside one area: port-mars-bounds.md
    section 5) silently turns a listed exit into an ordinary door to the base's destination. So every linked Fusion
    exit must be AREA_CONNECTION (low nibble 1) in the ROM the image is built from. Returns the errors."""
    import fusion_doors
    with open(os.path.join(CROSSINGS_DIR, "fusion.json"), encoding="utf-8") as f:
        fex = {e["name"]: e for e in json.load(f)["exits"]}
    with open(rom_path, "rb") as f:
        rom = f.read()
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
                          "would never see it" % (ln["exit"], e["area"], e["door"], t, os.path.basename(rom_path)))
    return errors


def load_raw(links_file=None):
    import crossings
    return crossings.load(links=links_file)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("ends", "check", "gen", "graph"))
    ap.add_argument("links", nargs="?", help="links file (check, graph); default crossings/links-world.json")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", help="gen: output file (default crossings/links-world.json)")
    ap.add_argument("--allow-passages", action="store_true")
    ap.add_argument("--connectors", help="folder with fusion_connectors.json and aria_connectors.json")
    ap.add_argument("--fusion-rom", help="check: also rule W7 on this Fusion ROM or base (e.g. a MARS seed): every "
                                         "linked Fusion exit must still be an AREA_CONNECTION door there")
    a = ap.parse_args(argv)
    links_file = a.links or os.path.relpath(WORLD_LINKS, ROOT)
    raw = load_raw(links_file if a.cmd in ("check", "graph") else None)
    fc, ac = connectors(a.connectors)
    world = World(raw, fc, ac, a.allow_passages)
    if a.cmd == "ends":
        for k, e in sorted(world.table.items()):
            print("%-7s %-10s out %-5s %s%s | exit %s | arrival %s" % (
                e["engine"], e["class"], e["out"], e["label"], " [excluded: %s]" % e["excluded"] if e["excluded"] else "",
                world.exit_of.get(k, "-"), world.arrival_of.get(k, "-")))
        for n in world.notes:
            print("note:", n)
        return 0
    if a.cmd == "gen":
        links, unlinked, pairs = generate(world, a.seed)
        errors, warnings = check(links, world)
        if errors:
            raise SystemExit("world_links: generated links break the rules:\n  " + "\n  ".join(errors))
        doc = {"comment": "Generated by tools/world_links.py gen --seed %d from the ends present in crossings/fusion.json "
                          "and crossings/aria.json. A fully bridged demo world: each pair is two coupled one-way "
                          "links. Regenerate, do not edit. Rules: docs/design/m2-world-links.md." % a.seed,
               "rules": "world", "seed": a.seed, "links": links,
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
        errors, warnings = check(links, world)
        if a.fusion_rom:
            errors += exit_door_types(links, a.fusion_rom)
        for w in warnings:
            print("warning:", w)
        if errors:
            raise SystemExit("world_links: %d rule errors:\n  " % len(errors) + "\n  ".join(errors))
        print("%s: %d links follow the world rules" % (links_file, len(links)))
        return 0
    lines, _, _ = area_report(links, world)
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
