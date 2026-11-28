"""The generator's settings: defaults, checking, and the seed code players share.

Settings are JSON. Every key has a default (DEFAULTS); a settings file gives only what it changes. Keys:
  crossings    lane X's crossing options, version 1 (tools/world_links.py resolve_settings, docs/design/
               m14-crossings.md): {"version": 1, "preset": "vanilla|sectors|default|all", "groups", "pairing",
               "keep_vanilla", "seed"}; the default is the lead's set ("default": every Aria transition, the six
               numbered tubes, the six main elevators) with pairing "cross-first" (provisional, a question for the
               lead); without "seed" the crossing shuffle's seed comes from the seed. Or {"mode": "links", "links":
               [{"exit": ..., "arrival": ...}, ...]}: a fixed link table (crossings/README.md form).
  metroids     how many Infant Metroids are scattered (in the pool); go mode needs every one (the lead: "find every
               Metroid") and the vampire Metroid behind Graham (vampire(), below): 5 chosen, 6 needed in all
  swap         where a swap is allowed: "anywhere" (the lead's default since 2026-11-22: the pause menu's Swap, anywhere
               but from the mimic's defeat to the Omega's, in a boss fight or a scene; docs/design/m15-swap-anywhere.md),
               "save_rooms" (only in a save room; the ship counts) or "never". SeedSpec writes it as lane S's byte
               (SWAP_RULE)
  starts       the heroes the character select offers; the seed is beatable from each one's start
  start_items  what each hero owns from New, by the owner's own names
  chaos_ring   "rare" (the lead: 1 seed in 32), "never" or "always"
  logic        lane L's own world settings, passed through: resources (tricks), energy, fusion_damage, ammo,
               aria_pairs, ship_to_castle, castle_to_ship (docs/design/m14-logic.md)
  compass      the number beside each hero's HP: the counted locations left in the current area (true, the default;
               lane CP, docs/design/m15-compass.md). It decides nothing of the fill
  castle_palette  the castle's colours: "aria" (Aria's own, the default) or "symphony" (JonataGuitar's Symphony of the
               Colors v1.0, re-encoded; tools/rando/patch/palette.py, docs/design/m14-patcher.md 13). Cosmetic too

The seed code: "AOF1-" and base64url of a raw deflate of the JSON [seed, the settings that differ from the
defaults, the data tag], with a 16-bit check. Decoding it gives back the seed and the full settings.
"""
import base64
import binascii
import copy
import json
import os
import zlib

from . import items

SWAP_RULE = {"never": 0, "save_rooms": 1, "anywhere": 2}   # lane S's byte (kernel.h KERNEL_SWAP_*); 3-255 kept
DEFAULTS = {
    "crossings": {"version": 1, "preset": "default", "pairing": "cross-first"},
    "metroids": 5,
    "swap": "anywhere",          # the lead, 2026-11-22: "swap anywhere" replaces "swap at save rooms" (lane SW)
    "starts": ["samus", "soma"],
    "start_items": {"samus": [], "soma": ["Grave Keeper"]},
    "chaos_ring": "rare",
    "logic": {},
    "compass": True,
    "castle_palette": "aria",    # batch 8, lane P (the lead, 2026-11-23): JonataGuitar's recolour as an option
}
if os.environ.get("AOF_RANDO_MUTATE") == "kicker_start":     # a unit test's mutation: the old playtest start
    DEFAULTS["start_items"]["soma"].append("Kicker Skeleton")
COSMETIC = ("compass", "castle_palette")     # settings that place nothing: left out of the fill's random streams (core._stream)
CASTLE_PALETTES = ("aria", "symphony")      # tools/rando/patch/palette.py PALETTES (tests/test_patch.py: the same)
CROSSING_KEYS = ("version", "preset", "groups", "pairing", "keep_vanilla", "seed")
LOGIC_KEYS = ("resources", "energy", "fusion_damage", "ammo", "aria_pairs", "ship_to_castle", "castle_to_ship")
CODE_PREFIX = "AOF1-"
MAX_SEED = 2 ** 63 - 1
MAX_METROIDS = 20                 # scattered ones (Randovania's Infant Metroid 1-20); the vampire one comes on top
# Lane V, 2026-11-27 (the lead: "Always replace the vanilla Black Panther canister behind Graham with an 'Evil vampire
# baby metroid' So if the player chooses 5 metroids to win, 5 will be scattered as usual, but they will need 5 + the 1
# vampire metroid behind Graham to win"). Whether a seed with 0 Metroids chosen has it: the lead's answer (2026-11-27,
# relayed by the coordinating session), "Yes, still needed": with 0 chosen the vampire Metroid alone is needed. This is
# the one place that decides it.
VAMPIRE_WITH_NONE = os.environ.get("AOF_RANDO_MUTATE") != "vampire_not_alone"   # the mutation: none with 0 chosen


def vampire(s):
    """Whether the seed has the vampire Metroid behind Graham (items.Catalogue.vampire, its fixed location)."""
    return s["metroids"] > 0 or VAMPIRE_WITH_NONE


def metroids_needed(s):
    """The Infant Metroids go mode needs in all: the scattered ones and the vampire one (5 chosen: 6)."""
    return s["metroids"] + (1 if vampire(s) else 0)


class SettingsError(ValueError):
    pass


def resolve(given=None):
    """The full settings: the defaults with `given` on top (top-level keys replaced whole), checked."""
    s = copy.deepcopy(DEFAULTS)
    for k, v in (given or {}).items():
        if k not in DEFAULTS:
            raise SettingsError("unknown setting %r" % (k,))
        s[k] = copy.deepcopy(v)
    check(s)
    return s


def check(s):
    c = s["crossings"]
    if not isinstance(c, dict):
        raise SettingsError("crossings: an object")
    if "mode" not in c:
        extra = set(c) - set(CROSSING_KEYS)
        if extra or c.get("version", 1) != 1:
            raise SettingsError("crossings: lane X's version 1 keys %s" % ", ".join(CROSSING_KEYS))
    elif c["mode"] != "links":
        raise SettingsError("crossings: mode must be links (or lane X's options)")
    else:
        if set(c) != {"mode", "links"} or not isinstance(c["links"], list):
            raise SettingsError("crossings: links needs a list of links")
        for ln in c["links"]:
            if not isinstance(ln, dict) or set(ln) != {"exit", "arrival"}:
                raise SettingsError("crossings: a link is {exit, arrival}: %r" % (ln,))
    if not isinstance(s["metroids"], int) or isinstance(s["metroids"], bool) or \
            not 0 <= s["metroids"] <= MAX_METROIDS:
        raise SettingsError("metroids: 0 to %d" % MAX_METROIDS)
    if s["swap"] not in SWAP_RULE:
        raise SettingsError("swap: one of %s" % ", ".join(SWAP_RULE))
    st = s["starts"]
    if not isinstance(st, list) or not st or len(set(st)) != len(st) or not set(st) <= {"samus", "soma"}:
        raise SettingsError("starts: a list of samus and/or soma")
    si = s["start_items"]
    if not isinstance(si, dict) or set(si) != {"samus", "soma"} or \
            not all(isinstance(v, list) and all(isinstance(n, str) for n in v) for v in si.values()):
        raise SettingsError("start_items: {samus: [names], soma: [names]}")
    if s["chaos_ring"] not in items.CHAOS_CHANCES:
        raise SettingsError("chaos_ring: one of %s" % ", ".join(items.CHAOS_CHANCES))
    if not isinstance(s["logic"], dict) or not set(s["logic"]) <= set(LOGIC_KEYS):
        raise SettingsError("logic: a dict of %s" % ", ".join(LOGIC_KEYS))
    if not isinstance(s["compass"], bool):
        raise SettingsError("compass: true or false")
    if s["castle_palette"] not in CASTLE_PALETTES:
        raise SettingsError("castle_palette: one of %s" % ", ".join(CASTLE_PALETTES))


def canonical(s):
    return json.dumps(s, sort_keys=True, separators=(",", ":"))


def check_seed(seed):
    if not isinstance(seed, int) or isinstance(seed, bool) or not 0 <= seed <= MAX_SEED:
        raise SettingsError("the seed is a whole number from 0 to %d" % MAX_SEED)


def _deflate(b):
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return c.compress(b) + c.flush()


def _inflate(b):
    return zlib.decompress(b, -15)


def encode(seed, s, data_tag):
    """The seed code for (seed, settings) made with data whose tag is data_tag (4 hex digits)."""
    check_seed(seed)
    s = resolve(s)
    diff = {k: v for k, v in s.items() if v != DEFAULTS[k]}
    body = json.dumps([seed, diff, data_tag], sort_keys=True, separators=(",", ":")).encode()
    packed = _deflate(body)
    crc = binascii.crc32(packed) & 0xFFFF
    raw = crc.to_bytes(2, "big") + packed
    return CODE_PREFIX + base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode(code):
    """(seed, full settings, data tag) from a seed code."""
    code = code.strip()
    if not code.startswith(CODE_PREFIX):
        raise SettingsError("a seed code starts with %s" % CODE_PREFIX)
    b64 = code[len(CODE_PREFIX):]
    try:
        raw = base64.urlsafe_b64decode(b64 + "=" * (-len(b64) % 4))
        crc, packed = int.from_bytes(raw[:2], "big"), raw[2:]
        if binascii.crc32(packed) & 0xFFFF != crc:
            raise SettingsError("the seed code's check fails (mistyped?)")
        seed, diff, tag = json.loads(_inflate(packed).decode())
    except (ValueError, zlib.error, binascii.Error, TypeError) as e:
        if isinstance(e, SettingsError):
            raise
        raise SettingsError("not a seed code: %s" % e)
    check_seed(seed)
    return seed, resolve(diff), tag
