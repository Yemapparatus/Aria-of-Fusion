"""The generator's settings described for the web page (round R3, lane W1; docs/design/m16-web-page.md 3).

`settings_schema()` is a JSON-ready document: every setting's key, label, kind, choices and default, the sections they
are shown in, and the presets. The page builds its form from it alone, so a new setting needs a line here and no page
code (`tools/tests/test_web.py` fails when a setting of `gen/settings.py` DEFAULTS is not described). Printed by
`python3 -m tools.rando schema`; the web worker answers the page's `schema` message with it.

This module is outside `gen/` on purpose: the data version hashes every `.py` file directly in `gen/` and `logic/`
(`gen/data.py` SOURCE_DIRS), and labels for the page decide no placement.

Kinds (each field has `key`, `path`, `section`, `label`, `kind`, `default` or `default_by`, and may have `help`,
`advanced`). `max_seed` is a decimal string, since JSON.parse would round 2^63 - 1; every number in the document is
below 2^53, so a browser reads each one exactly.
  choice   one value of `choices` ([{value, label, help}])
  multi    a list of values of `choices`, in the choices' order; `min_count` the fewest allowed
  int      a whole number from `min` to `max`; `optional`: empty means null; `total` {add, add_at_zero, text}: the
           help also shows `text` with {n} the value plus `add` (plus `add_at_zero` when the value is 0)
  bool     true or false
  names    a list of free-text names (comma-separated on the page)
  json     any JSON value, edited as text (for experts)
  const    a fixed value (`value`), never shown
A field with `hidden` true is not shown; the page leaves its value as the defaults, a preset or a seed code give it.
`default_by` {"key": another field's key, "values": {that field's value: this field's default}}: the default follows
another field (a crossing preset decides its groups and pairing).

`objects` says how a setting that is an object is written. The generator replaces top-level keys whole and seeds its
random streams from the resolved settings' text (`gen/core.py` `_stream`), so the same choices must always give the
same object: when every field of the object has its default's value, the page sends the default object as it is;
otherwise, with `partial` true, only the `const` fields and the fields that differ from their defaults (the rest
follows from them, as `world_links.resolve_settings` fills a crossing preset in), and with `partial` false every
field (`gen/settings.py` check() asks for both heroes' start items).
"""
import copy
import json

from .gen import crossing_ends as CE
from .gen import items as I
from .gen import settings as S

FORMAT = "aof-settings-schema"
VERSION = 1

SECTIONS = [
    {"id": "crossings", "label": "Crossings",
     "help": "Which doors between areas lead somewhere new. A crossing between the station and the castle is an "
             "ordinary door with a short fade."},
    {"id": "goal", "label": "Goal and items"},
    {"id": "heroes", "label": "Heroes"},
    {"id": "display", "label": "Display"},
]

# Shown in this order; world_links.PRESETS' comments are for developers, these for players.
PRESET_LABELS = {
    "default": ("Standard", "Every castle area door, the sector tubes and the six main elevators. As many as can be "
                            "lead between the station and the castle; the rest stay inside their own world."),
    "sectors": ("Mixed", "The same doors, linked at random: station to castle, station to station or castle to "
                         "castle."),
    "all": ("Everything", "Every door between areas in both games, linked at random."),
    "vanilla": ("None", "Every door leads where it does in its own game. The ship and the castle's start join the "
                        "two worlds."),
}
GROUP_LABELS = {
    "tube": ("Sector tubes", "the six numbered tubes between sectors"),
    "elevator": ("Main elevators", "Main Deck to Sectors 1 to 6"),
    "transition": ("Castle area doors", "the castle's area transition rooms, the Forbidden Area's aside"),
    "forbidden": ("Forbidden Area doors", "its two transition rooms"),
    "cemetery": ("The Cemetery's door", "the Underground Cemetery's one door out, so it is an area of its own"),
    "side-link": ("The AQA-ARC side link", "Sector 4 to Sector 5, without a tube"),
    "passage": ("One-block passages", "Main Deck to Sectors 2 and 6: Samus needs the Morph Ball; Soma his slide, "
                                     "Skeleton Blaze or the Giant Bat"),
    "passage-late": ("The later Sector 2 passage", "the version the station loads after Nettori; in no preset"),
    "lab-elevator": ("The Restricted Lab elevator", None),
}
PAIRING_LABELS = {
    "cross-only": ("Station to castle only", "every link joins the station and the castle; a door that cannot "
                                             "cross keeps its own way"),
    "cross-first": ("Station to castle first", "as many station-castle links as the smaller side allows, the rest "
                                               "inside their own world"),
    "any": ("Any pair", "station to castle, station to station or castle to castle, at random"),
}
SWAP_LABELS = {
    "anywhere": ("Anywhere, from the pause menu",
                 "except from the SA-X's defeat until the Omega Metroid's, in a boss fight or in a scene"),
    "save_rooms": ("In save rooms only", "the ship counts as one"),
    "never": ("Never", "each start is beatable by its own hero alone"),
}
PALETTE_LABELS = {      # batch 8, lane P (the lead, 2026-11-23; tools/rando/patch/palette.py)
    "aria": ("Aria's own", None),
    "symphony": ("Symphony of the Colors v1.0 by JonataGuitar",
                 "JonataGuitar's recolour of the castle, re-encoded for this project (the same colours)"),
}
CHAOS_LABELS = {
    "rare": ("Rarely", "1 seed in 32 holds it"),
    "never": ("Never", None),
    "always": ("Always", None),
}
HERO_LABELS = {"samus": "Samus, under her ship", "soma": "Soma, at the castle's start"}
# Lane V, 2026-11-27: the vampire Metroid behind Graham comes on top of the scattered ones (gen/settings.py vampire);
# the page shows the total beside the number ("total": the field's value plus `add`, or plus `add_at_zero` at 0)
VAMPIRE_HELP = ("Go mode needs every one, one more always behind Graham (the vampire Metroid), and Graham's three "
                "souls.")


def metroids_total():
    """The Metroids needed in all for a number scattered, as the page computes it (settings.metroids_needed)."""
    return {"add": S.metroids_needed(S.resolve({"metroids": 1})) - 1,
            "add_at_zero": S.metroids_needed(S.resolve({"metroids": 0})),
            "text": "Needed in all: {n}."}

# The presets the page offers: whole settings over the defaults, each written as the page would write it (canonical:
# test_web checks). Recommended to the lead in docs/design/m16-web-page.md 7; changing this list needs no page code.
PRESETS = [
    {"id": "standard", "label": "Standard",
     "help": "The default goal and the default crossings: every castle area door, the sector tubes and the main "
             "elevators, station to castle first; five Metroids; swap anywhere.",
     "settings": {}},
    {"id": "mixed", "label": "Mixed crossings",
     "help": "The same doors as Standard, linked as a random mix of station-castle, station-station and "
             "castle-castle.",
     "settings": {"crossings": {"version": 1, "preset": "sectors"}}},
    {"id": "everything", "label": "Everything shuffled",
     "help": "Every boundary door of both games, any legal pair.",
     "settings": {"crossings": {"version": 1, "preset": "all"}}},
    {"id": "items", "label": "Items only",
     "help": "No door changes: the station and the castle are joined by the ship and by the way back from the "
             "castle; only the items move.",
     "settings": {"crossings": {"version": 1, "preset": "vanilla"}}},
]


def _choices(labels, order, helps=None):
    out = []
    for v in order:
        lab = labels[v]
        if isinstance(lab, tuple):
            lab, h = lab
            h = h or (helps or {}).get(v)
        else:
            h = (helps or {}).get(v)
        c = {"value": v, "label": lab}
        if h:
            c["help"] = h
        out.append(c)
    return out


def fields():
    """The settings' fields, in the order the page shows them."""
    WL = CE.wl()
    d = S.DEFAULTS
    return [
        {"key": "crossings.version", "path": ["crossings", "version"], "section": "crossings", "kind": "const",
         "value": WL.SETTINGS_VERSION, "default": WL.SETTINGS_VERSION, "label": "Crossing settings version"},
        {"key": "crossings.preset", "path": ["crossings", "preset"], "section": "crossings", "kind": "choice",
         "label": "Doors that lead somewhere new", "choices": _choices(PRESET_LABELS, list(PRESET_LABELS)),
         "default": d["crossings"]["preset"]},
        {"key": "crossings.pairing", "path": ["crossings", "pairing"], "section": "crossings", "kind": "choice",
         "label": "How they are paired", "choices": _choices(PAIRING_LABELS, list(WL.PAIRINGS)),
         "default_by": {"key": "crossings.preset", "values": {k: v["pairing"] for k, v in WL.PRESETS.items()}}},
        {"key": "crossings.groups", "path": ["crossings", "groups"], "section": "crossings", "kind": "multi",
         "label": "Doors in play", "choices": _choices(GROUP_LABELS, list(WL.GROUPS)), "min_count": 0,
         "default_by": {"key": "crossings.preset",
                        "values": {k: [g for g in WL.GROUPS if g in v["groups"]] for k, v in WL.PRESETS.items()}},
         "advanced": True},
        {"key": "crossings.keep_vanilla", "path": ["crossings", "keep_vanilla"], "section": "crossings",
         "kind": "names", "label": "Doors kept as they are (end names, e.g. aria/bound-09-24-left)", "default": [],
         "advanced": True},
        {"key": "crossings.seed", "path": ["crossings", "seed"], "section": "crossings", "kind": "int",
         "optional": True, "min": 0, "max": 2 ** 31 - 1, "default": None,
         "label": "The crossings' own seed (empty: drawn from the seed)", "advanced": True},
        {"key": "metroids", "path": ["metroids"], "section": "goal", "kind": "int", "min": 0, "max": S.MAX_METROIDS,
         "default": d["metroids"], "label": "Infant Metroids scattered",
         "help": VAMPIRE_HELP, "total": metroids_total()},
        {"key": "chaos_ring", "path": ["chaos_ring"], "section": "goal", "kind": "choice",
         "label": "The Chaos Ring in the pool", "choices": _choices(CHAOS_LABELS, list(I.CHAOS_CHANCES)),
         "default": d["chaos_ring"]},
        # hidden (the lead, 2026-11-23: "The game itself should give an option to start as either, but the rando page
        # doesn't need to give a choice to change that option"): the page keeps the default, both heroes
        {"key": "starts", "path": ["starts"], "section": "heroes", "kind": "multi", "min_count": 1, "hidden": True,
         "label": "Heroes offered at New", "choices": _choices(HERO_LABELS, ["samus", "soma"]),
         "default": d["starts"], "help": "The seed is beatable from each offered start."},
        {"key": "swap", "path": ["swap"], "section": "heroes", "kind": "choice", "label": "Swapping heroes",
         "choices": _choices(SWAP_LABELS, sorted(S.SWAP_RULE, key=lambda k: -S.SWAP_RULE[k])),
         "default": d["swap"]},
        {"key": "start_items.samus", "path": ["start_items", "samus"], "section": "heroes", "kind": "names",
         "label": "Samus's items from New", "default": d["start_items"]["samus"], "advanced": True},
        {"key": "start_items.soma", "path": ["start_items", "soma"], "section": "heroes", "kind": "names",
         "label": "Soma's souls and items from New", "default": d["start_items"]["soma"], "advanced": True},
        {"key": "logic", "path": ["logic"], "section": "goal", "kind": "json", "default": d["logic"],
         "label": "Logic options (JSON, for experts)",
         "help": "Passed to the logic as is: " + ", ".join(S.LOGIC_KEYS) + " (docs/design/m14-logic.md).",
         "advanced": True},
        {"key": "compass", "path": ["compass"], "section": "display", "kind": "bool", "default": d["compass"],
         "label": "Compass", "help": "Beside each hero's HP, the counted locations left in the current area."},
        {"key": "castle_palette", "path": ["castle_palette"], "section": "display", "kind": "choice",
         "label": "Castle palette", "choices": _choices(PALETTE_LABELS, list(S.CASTLE_PALETTES)),
         "default": d["castle_palette"],
         "help": "The castle's colours. It places nothing. Soma's colours on the station follow it: his palette is "
                 "Aria's."},
    ]


def settings_schema():
    """The whole schema document (JSON-ready)."""
    return {
        "format": FORMAT, "version": VERSION,
        # a string: 2^63 - 1 is beyond JavaScript's exact integers, and JSON.parse would round it (the page reads it
        # with BigInt); every number in the schema stays below 2^53 (test_web)
        "code_prefix": S.CODE_PREFIX, "max_seed": str(S.MAX_SEED),
        "defaults": copy.deepcopy(S.DEFAULTS),
        "objects": {"crossings": {"partial": True}, "start_items": {"partial": False}},
        "sections": copy.deepcopy(SECTIONS),
        "fields": fields(),
        "presets": copy.deepcopy(PRESETS),
    }


def schema_json():
    return json.dumps(settings_schema(), indent=1, sort_keys=False)


# ---------------------------------------------------------------- the page's rule, in Python (web/app.js normalise)
def _get(obj, path):
    for p in path:
        if not isinstance(obj, dict) or p not in obj:
            return None, False
        obj = obj[p]
    return obj, True


def effective(schema, settings, key):
    """A field's value in `settings`: its own, else its default (default_by follows the other field's value)."""
    f = {x["key"]: x for x in schema["fields"]}[key]
    v, there = _get(settings, f["path"])
    if there:
        return v
    if "default_by" in f:
        return copy.deepcopy(f["default_by"]["values"].get(effective(schema, settings, f["default_by"]["key"])))
    return copy.deepcopy(f.get("default"))


def normalise(schema, settings):
    """The settings as the page writes them (the object rule of the module's docstring). Objects holding a key no
    field describes (a fixed link table from a seed code) are kept as they are."""
    out = copy.deepcopy(settings)
    defaults = schema["defaults"]
    for top, rule in schema["objects"].items():
        cur = out.get(top, copy.deepcopy(defaults[top]))
        fs = [f for f in schema["fields"] if f["path"][0] == top and len(f["path"]) == 2]
        if set(cur) - {f["path"][1] for f in fs}:
            continue
        if all(effective(schema, out, f["key"]) == effective(schema, defaults, f["key"]) for f in fs):
            out[top] = copy.deepcopy(defaults[top])
            continue
        obj = {}
        for f in fs:
            v = effective(schema, out, f["key"])
            if f["kind"] == "const" or not rule["partial"]:
                obj[f["path"][1]] = v
            else:
                bare = {top: dict(obj)}         # the fields written so far: what this one's default follows
                if v != effective(schema, bare, f["key"]):
                    obj[f["path"][1]] = v
        out[top] = obj
    return out
