"""The compass: which locations of a seed the HUD's number counts (the playtest batch after R2, lane CP;
docs/design/m15-compass.md).

The lead (2026-11-22): "Everything the Fuse compass points to, in addition to: Missile Launcher, Super Missiles, Ice
Missiles, Diffusion Missiles, Charge Beam, Soma Charge, Wide Beam, Plasma Beam, Wave Beam, Ice Beam, Varia Suit,
Gravity Suit, High Jump/Jumpball, Morph Ball, Space Jump, Speed Booster, Screw Attack, Bombs, Power Bombs". Fuse's
Soul Compass counts the soul canisters and books left in the current area. So a location counts when it is a fixed
spot (a castle pickup or a station spot, never an enemy's drop: a drop is no place, and a soul there is not in a
canister) and it holds a soul of any kind, an Ancient Book, one of the lead's eighteen Samus items, or Soma's charged
attack. The patcher's writer (tools/rando/patch/compass.py) turns the list into the image's table by area.

SeedSpec gets {"compass": {"on": settings["compass"], "locations": [location ids in SeedSpec order]}}; the list is
written whether or not the compass is on (the setting only switches the number off).
"""

from .fill import MUTATION

SOUL_KINDS = frozenset({"red soul", "blue soul", "yellow soul", "ability soul"})
# The lead's list in the lead's words -> the pool's own names (tools/rando/gen/data/pool.json "samus" "ability";
# tests/test_rando.py checks that these are exactly the pool's eighteen)
LEAD_SAMUS = {"Missile Launcher": "Missiles", "Super Missiles": "Super Missiles", "Ice Missiles": "Ice Missiles",
              "Diffusion Missiles": "Diffusion Missiles", "Charge Beam": "Charge Beam", "Wide Beam": "Wide Beam",
              "Plasma Beam": "Plasma Beam", "Wave Beam": "Wave Beam", "Ice Beam": "Ice Beam",
              "Varia Suit": "Varia Suit", "Gravity Suit": "Gravity Suit", "High Jump/Jumpball": "Hi-Jump",
              "Morph Ball": "Morph Ball", "Space Jump": "Space Jump", "Speed Booster": "Speed Booster",
              "Screw Attack": "Screw Attack", "Bombs": "Bombs", "Power Bombs": "Power Bombs"}
SAMUS_NAMES = frozenset(LEAD_SAMUS.values())
SOMA_CHARGE = "aria.charged_swing"         # "Soma Charge": the charged attack (the pool's "Charged Swing")
BOOK_PREFIX = "Ancient Book "              # the pool's books (pool.json "books"): the world's, either hero takes one


def is_drop(loc):
    return loc["id"].startswith("aria.drop.")


def holds_counted(item):
    """Whether an item is one the compass counts (wherever it lies)."""
    if item.get("kind") in SOUL_KINDS:
        return True
    if item.get("hero") == "world" and item.get("name", "").startswith(BOOK_PREFIX):
        return True
    if item.get("hero") == "samus" and item.get("kind") == "ability" and item.get("name") in SAMUS_NAMES:
        return True
    return item.get("id") == SOMA_CHARGE


def counts(loc):
    """Whether a SeedSpec location counts: a fixed spot holding a counted item."""
    if MUTATION == "compass_drops":          # a unit test's mutation: the souls at drops counted too
        return holds_counted(loc["item"])
    return not is_drop(loc) and holds_counted(loc["item"])


def section(locations, on):
    """SeedSpec's "compass" section from its locations and the setting."""
    return {"on": bool(on), "locations": [loc["id"] for loc in locations if counts(loc)]}
