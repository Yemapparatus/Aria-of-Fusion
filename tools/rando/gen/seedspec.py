"""SeedSpec: the generator's output and round R2's patcher's input (docs/design/m14-seedspec.md, whose JSON Schema is
SCHEMA below; tools/tests/test_rando.py checks the two are the same).
"""
import json

from . import compass
from . import items as I
from .fill import MUTATION
from .settings import SWAP_RULE, canonical, metroids_needed

ARRIVALS = {"samus": "fusion/md-docking-bay-ship", "soma": "aria/castle-start-00-00"}   # the character select's

GAME = "Metroidvania: Aria of Fusion Randomizer"
HEADER = {"title": "AOF RANDO", "game_code": "AOFE"}

_HERO = {"enum": ["samus", "soma"]}
_ITEM = {
    "type": "object", "required": ["hero", "kind", "name", "id"], "additionalProperties": False,
    "properties": {"hero": {"enum": ["samus", "soma", "world"]}, "kind": {"type": "string"},
                   "name": {"type": "string"}, "id": {"type": "string"}, "mars": {"type": "string"}}}
SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "AOF SeedSpec",
    "type": "object",
    "required": ["format", "version", "game", "header", "seed", "seed_code", "data_version", "graph", "settings",
                 "swap_rule", "starts", "links", "goal", "chaos_ring", "left_out",
                 "locations"],
    "additionalProperties": False,
    "properties": {
        "format": {"const": "aof-seedspec"},
        "version": {"const": 1},
        "game": {"const": GAME},
        "header": {"type": "object", "required": ["title", "game_code"], "additionalProperties": False,
                   "properties": {"title": {"type": "string", "pattern": "^[A-Z0-9 ]{1,12}$"},
                                  "game_code": {"type": "string", "pattern": "^[A-Z0-9]{4}$"}}},
        "seed": {"type": "integer", "minimum": 0},
        "seed_code": {"type": "string", "pattern": "^AOF1-[A-Za-z0-9_-]+$"},
        "data_version": {"type": "string", "pattern": "^[0-9a-f]{16}$"},
        "graph": {"type": "string"},
        "settings": {"type": "object"},
        "swap_rule": {"type": "integer", "minimum": 0, "maximum": 255},
        "starts": {
            "type": "object", "required": ["select"], "additionalProperties": False,
            "properties": {
                "select": {"type": "array", "items": _HERO, "minItems": 1},
                "samus": {"$ref": "#/$defs/start"}, "soma": {"$ref": "#/$defs/start"}}},
        "links": {"type": "object", "required": ["rules", "links"],
                  "additionalProperties": False,
                  "properties": {"rules": {"const": "world"},
                                 "crossings": {"type": "object"},
                                 "links": {"type": "array", "items": {
                                     "type": "object", "required": ["exit", "arrival"], "additionalProperties": False,
                                     "properties": {"exit": {"type": "string"}, "arrival": {"type": "string"}}}},
                                 "kinds": {"type": "object", "additionalProperties": {"type": "integer"}}}},
        "goal": {
            "type": "object", "required": ["graham", "metroids", "point_of_no_return", "end"],
            "additionalProperties": False,
            "properties": {
                "graham": {"type": "object", "required": ["souls", "books"], "additionalProperties": False,
                           "properties": {
                               "souls": {"type": "object", "required": ["red", "blue", "yellow"],
                                         "additionalProperties": False,
                                         "properties": {c: {"$ref": "#/$defs/goal_soul"}
                                                        for c in ("red", "blue", "yellow")}},
                               "books": {"type": "array", "minItems": 3, "maxItems": 3, "items": {
                                   "type": "object", "required": ["book", "colour", "text"],
                                   "additionalProperties": False,
                                   "properties": {"book": {"type": "string"},
                                                  "colour": {"enum": ["red", "blue", "yellow"]},
                                                  "text": {"type": "string"}}}}}},
                "metroids": {"type": "object", "required": ["count", "required"], "additionalProperties": False,
                             "properties": {"count": {"type": "integer", "minimum": 0, "maximum": 21},
                                            "required": {"type": "integer", "minimum": 0, "maximum": 21},
                                            "vampire": {"type": "string"}}},
                "point_of_no_return": {"const": "destruct"},
                "end": {"const": "chaos"}}},
        "chaos_ring": {"type": "boolean"},
        "left_out": {"type": "array", "items": _ITEM},
        "compass": {"type": "object", "required": ["on", "locations"], "additionalProperties": False,
                    "properties": {"on": {"type": "boolean"},
                                   "locations": {"type": "array", "items": {"type": "string"}}}},
        "locations": {"type": "array", "items": {
            "type": "object", "required": ["id", "world", "label", "ref", "item", "foreign"],
            "additionalProperties": False,
            "properties": {"id": {"type": "string"}, "world": {"enum": ["fusion", "aria"]}, "label": {"type": "string"},
                           "ref": {"type": "object"}, "item": _ITEM, "foreign": {"type": "boolean"}}}},
    },
    "$defs": {
        "start": {"type": "object", "required": ["arrival", "items"], "additionalProperties": False,
                  "properties": {"arrival": {"type": "string"},
                                 "items": {"type": "array", "items": _ITEM}}},
        "goal_soul": {"type": "object", "required": ["soul", "location", "drop", "holder"],
                      "additionalProperties": False,
                      "properties": {"soul": {"type": "string"}, "location": {"type": "string"},
                                     "drop": {"type": "string"}, "holder": {"type": "string"}}},
    },
}


class SpecError(ValueError):
    pass


def item_json(W, it):
    d = {"hero": I.owner(W, it.id), "kind": it.kind, "name": it.name, "id": it.id}
    m = I.mars_name(it)
    if m:
        d["mars"] = m
    return d


def book_text(soul, holder):
    """The book's hint, as Fuse's randomizer shows it: the soul and, in brackets, the enemy that drops it (the lead,
    2026-11-21: the only hint)."""
    return "%s (%s)" % (soul, holder)


def native(lid):
    return "samus" if lid.startswith("fusion") else "soma"


def owner_of(W, it, lid):
    if MUTATION == "route_to_collector":          # the mutation: the item is written as the finder's world's hero's
        return native(lid)
    return I.owner(W, it.id)


def enemy_of(W, cat, lid):
    """The enemy whose drop a location is, by name: lane L's `enemy_name` (DSVEdit's Aria enemy list)."""
    L = W.locations.get(lid) or {}
    if L.get("enemy_name"):
        return L["enemy_name"]
    raise ValueError("drop %s has no enemy name in lane L's world" % lid)


def metroids_block(cat, placement, settings):
    """goal.metroids: every Infant Metroid of the seed, the scattered ones and the vampire one behind Graham (lane V,
    2026-11-27; settings.metroids_needed: 5 chosen, 6), all needed ("find every Metroid"); "vampire" names its
    location when the seed has it."""
    n = metroids_needed(settings)
    out = {"count": n, "required": n}
    at = [lid for lid, it in sorted(placement.items()) if it == cat.vampire]
    if at:
        out["vampire"] = at[0]
    return out


def links_block(facts):
    """The link table as a links file of crossings/README.md (rules "world"; with lane X's resolved settings under
    "crossings", so a build applies the seed's groups), and how many of its pairs join station and castle, the
    station to itself and the castle to itself ("kinds"; round R2, lane X2: R1's one-way neighbours are gone, every
    crossing is two-way)."""
    x = facts["crossings"]
    out = {"rules": "world", "links": [{"exit": l["exit"], "arrival": l["arrival"]} for l in facts["links"]]}
    if x["crossings"] is not None:
        out["crossings"] = x["crossings"]
    if x.get("kinds") is not None:
        out["kinds"] = x["kinds"]
    return out


def build(W, cat, placement, settings, seed, code, data_version, facts, goal_souls):
    hint_at = facts["hint_at"]
    souls, books = {}, []
    for colour in ("red", "blue", "yellow"):
        soul = goal_souls[colour]
        drop = hint_at.get(colour, "")
        canister = next((lid for lid, it in placement.items() if it.id == soul.id and lid != drop), "")
        holder = enemy_of(W, cat, drop) if drop else ""
        souls[colour] = {"soul": soul.name, "location": canister, "drop": drop, "holder": holder}
        books.append({"book": cat.book(colour).name, "colour": colour, "text": book_text(soul.name, holder)})
    starts = {"select": list(settings["starts"])}
    for h in settings["starts"]:
        starts[h] = {"arrival": ARRIVALS[h], "items": [item_json(W, it) for it in cat.start_items(settings)
                                                       if I.owner(W, it.id) in (h, "world")]}
    locs = []
    for lid, L in W.locations.items():
        it = placement[lid]
        d = item_json(W, it)
        d["hero"] = owner_of(W, it, lid)
        locs.append({"id": lid, "world": "fusion" if lid.startswith("fusion") else "aria", "label": L.get("label", ""),
                     "ref": L.get("ref", {}), "item": d, "foreign": d["hero"] not in (native(lid), "world")})
    return {
        "format": "aof-seedspec", "version": 1, "game": GAME, "header": dict(HEADER),
        "seed": seed, "seed_code": code, "data_version": data_version,
        "graph": "rando.logic (lane L): Randovania's Fusion database and Fuse's Aria graph",
        "settings": json.loads(canonical(settings)), "swap_rule": SWAP_RULE[settings["swap"]], "starts": starts,
        "links": links_block(facts),
        "goal": {"graham": {"souls": souls, "books": books}, "metroids": metroids_block(cat, placement, settings),
                 "point_of_no_return": "destruct", "end": "chaos"},
        "chaos_ring": facts["chaos_ring"],
        "left_out": [item_json(W, it) for it in facts["left_out"]],
        "compass": compass.section(locs, settings["compass"]),      # lane CP (docs/design/m15-compass.md)
        "locations": locs,
    }


# ---------------------------------------------------------------- a small JSON Schema checker (the keywords used)

def validate(doc, schema=SCHEMA):
    errors = []
    _check(doc, schema, schema, "$", errors)
    if errors:
        raise SpecError("SeedSpec does not match its schema: " + "; ".join(errors[:10]))


def _check(v, s, root, path, errors):
    import re
    if "$ref" in s:
        name = s["$ref"].rsplit("/", 1)[1]
        return _check(v, root["$defs"][name], root, path, errors)
    if "const" in s and v != s["const"]:
        errors.append("%s: must be %r" % (path, s["const"]))
    if "enum" in s and v not in s["enum"]:
        errors.append("%s: must be one of %r" % (path, s["enum"]))
    t = s.get("type")
    types = {"object": dict, "array": list, "string": str, "boolean": bool}
    if t == "integer":
        if not isinstance(v, int) or isinstance(v, bool):
            errors.append("%s: must be an integer" % path)
            return
    elif t in types and not isinstance(v, types[t]):
        errors.append("%s: must be %s" % (path, t))
        return
    if isinstance(v, int) and not isinstance(v, bool):
        if "minimum" in s and v < s["minimum"]:
            errors.append("%s: below %d" % (path, s["minimum"]))
        if "maximum" in s and v > s["maximum"]:
            errors.append("%s: above %d" % (path, s["maximum"]))
    if isinstance(v, str) and "pattern" in s and not re.search(s["pattern"], v):
        errors.append("%s: does not match %s" % (path, s["pattern"]))
    if isinstance(v, dict):
        for k in s.get("required", []):
            if k not in v:
                errors.append("%s: %s missing" % (path, k))
        props = s.get("properties", {})
        for k, x in v.items():
            if k in props:
                _check(x, props[k], root, path + "." + k, errors)
            elif s.get("additionalProperties") is False:
                errors.append("%s: unknown key %s" % (path, k))
    if isinstance(v, list):
        if "minItems" in s and len(v) < s["minItems"]:
            errors.append("%s: fewer than %d" % (path, s["minItems"]))
        if "maxItems" in s and len(v) > s["maxItems"]:
            errors.append("%s: more than %d" % (path, s["maxItems"]))
        if "items" in s:
            for k, x in enumerate(v):
                _check(x, s["items"], root, "%s[%d]" % (path, k), errors)
