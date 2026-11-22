"""SeedSpec: the generator's output and round R2's patcher's input (docs/design/m14-seedspec.md, whose JSON Schema is
SCHEMA below; tools/tests/test_rando.py checks the two are the same).
"""
from . import items as I
import json

from .settings import SWAP_RULE, canonical
from .world import NATIVE

GAME = "Metroidvania: Aria of Fusion Randomizer"
HEADER = {"title": "AOF RANDO", "game_code": "AOFE"}

_HERO = {"enum": ["samus", "soma"]}
_ITEM = {
    "type": "object", "required": ["hero", "kind", "name"], "additionalProperties": False,
    "properties": {"hero": {"enum": ["samus", "soma", None]}, "kind": {"type": "string"},
                   "name": {"type": "string"}, "mars": {"type": "string"}}}
SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "AOF SeedSpec",
    "type": "object",
    "required": ["format", "version", "game", "header", "seed", "seed_code", "data_version", "graph", "settings",
                 "swap_rule", "starts", "links", "goal", "chaos_ring", "locations"],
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
        "links": {"type": "object", "required": ["rules", "links"], "additionalProperties": False,
                  "properties": {"rules": {"const": "world"},
                                 "links": {"type": "array", "items": {
                                     "type": "object", "required": ["exit", "arrival"], "additionalProperties": False,
                                     "properties": {"exit": {"type": "string"}, "arrival": {"type": "string"}}}}}},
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
                             "properties": {"count": {"type": "integer", "minimum": 0, "maximum": 20},
                                            "required": {"type": "integer", "minimum": 0, "maximum": 20}}},
                "point_of_no_return": {"const": "destruct"},
                "end": {"const": "chaos"}}},
        "chaos_ring": {"type": "boolean"},
        "locations": {"type": "array", "items": {
            "type": "object", "required": ["id", "world", "ref", "item", "foreign"], "additionalProperties": False,
            "properties": {"id": {"type": "string"}, "world": {"enum": ["fusion", "aria"]},
                           "ref": {"type": "object"}, "item": _ITEM, "foreign": {"type": "boolean"}}}},
    },
    "$defs": {
        "start": {"type": "object", "required": ["arrival", "items"], "additionalProperties": False,
                  "properties": {"arrival": {"type": "string"},
                                 "items": {"type": "array", "items": _ITEM}}},
        "goal_soul": {"type": "object", "required": ["soul", "location", "holder"], "additionalProperties": False,
                      "properties": {"soul": {"type": "string"}, "location": {"type": "string"},
                                     "holder": {"type": "string"}}},
    },
}


class SpecError(ValueError):
    pass


def item_json(it):
    d = {"hero": it.hero, "kind": it.kind, "name": it.name}
    m = I.mars_name(it)
    if m:
        d["mars"] = m
    return d


def book_text(soul, holder):
    """The book's hint, as Fuse's randomizer shows it: the soul and, in brackets, who holds it."""
    return "%s (%s)" % (soul, holder)


def build(world, cat, placement, settings, seed, code, data_version, facts):
    where = {}
    for i, it in placement.items():
        if it.hero == "soma" and it.kind.endswith("soul"):
            where.setdefault(it.name, i)
    souls, books = {}, []
    for colour in ("red", "blue", "yellow"):
        soul = world.goal_souls[colour]
        loc = world.locs[where[soul]] if soul in where else None
        holder = loc.holder if loc else "Soma"           # a start soul (not rolled while a start item)
        souls[colour] = {"soul": soul, "location": loc.id if loc else "start", "holder": holder}
        books.append({"book": cat.book(colour).name, "colour": colour, "text": book_text(soul, holder)})
    starts = {"select": list(settings["starts"])}
    for h in settings["starts"]:
        starts[h] = {"arrival": world.starts[h][1],
                     "items": [item_json(cat.get(h, n)) for n in settings["start_items"][h]]}
    locs = []
    for loc in world.locs:
        it = placement[loc.i]
        locs.append({"id": loc.id, "world": loc.world, "ref": loc.ref, "item": item_json(it),
                     "foreign": it.hero is not None and it.hero != NATIVE[loc.world]})
    return {
        "format": "aof-seedspec", "version": 1, "game": GAME, "header": dict(HEADER),
        "seed": seed, "seed_code": code, "data_version": data_version, "graph": world.graph.get("source", ""),
        "settings": json.loads(canonical(settings)), "swap_rule": SWAP_RULE[settings["swap"]], "starts": starts,
        "links": {"rules": "world", "links": world.links},
        "goal": {"graham": {"souls": souls, "books": books},
                 "metroids": {"count": settings["metroids"], "required": settings["metroids"]},
                 "point_of_no_return": "destruct", "end": "chaos"},
        "chaos_ring": facts["chaos_ring"],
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
