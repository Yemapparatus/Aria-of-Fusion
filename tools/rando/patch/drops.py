"""Lane D's seed table (round R2; docs/design/m14-drops.md): each Aria enemy's drop as the seed gives it, and each
hero's first record at New.

The lead (00-lead-directives.md, 2026-11-21): "Enemies can hold any item, use Aria's drop rates always"; 2026-11-22: a
Samus item in an enemy drop comes once only, Aria's own drops keep repeating; at New each hero's starting items go into
that hero's own record, whoever starts. The SeedSpec's drop locations (`aria.drop.0xNN`, lane L's, one per enemy whose
record names a soul) are the enemy's soul slot: the seed's item drops there at the enemy's own soul rate (Aria's roll,
src/samus/drops.c), and when it does not, Aria's own item roll follows as in vanilla.

Table `drops` (layout.json seed, 0x2000 bytes):

  +0x000  u8      version (1)
  +0x001  u8      what it holds: bit 0 the drops (AOF_SEED_DROPS_HAVE_DROPS), bit 1 Samus's first record, bit 2 Soma's
  +0x002  u16     entries (ENEMIES, Aria's enemy table's count)
  +0x004  12 B    spare (0)
  +0x010  0x30    Samus's first record (a whole record: header, CRC; docs/design/port-hero-records.md), with bit 1
  +0x040  0x1B0   Soma's first record, with bit 2
  +0x1F0  16 B    spare (0)
  +0x200  4 B x ENEMIES, by enemy id: u8 kind, u8 a, u16 b
            kind 0  the enemy's own soul slot, as in vanilla (an enemy that is no drop location)
            kind 1  an Aria soul: a = soul type (0 red, 1 blue, 2 yellow, 3 ability), b = soul (1-based, as the enemy
                    table's +0x18; Aria makes it with value b - 1)
            kind 2  an Aria item: b = Aria's global item id (1-32 items, 33-91 weapons, 92-136 armour and accessories:
                    sub_08044054 with kind 0xFF, as Aria's own item drop)
            kind 3  a Samus item: a = MARS's upgrade id, b = its once-flag index (a bit of the shared block's drops row)
            kind 4  nothing

One-pool images built without a seed get version 1 and nothing (bits 0-2 clear): the code then keeps Aria's own drops.
Other images keep the fill byte (no code reads it). No ROM byte here: names, MARS's enum numbers and offsets only.
"""
import struct

from . import PatchError, put, table

OWNS = ("drops",)
VERSION = 1
ENEMIES = 113                       # Aria's enemy table (0x080E9644, 36 bytes each; lane L's convert_aria.py)
HAVE_DROPS, HAVE_SAMUS_REC, HAVE_SOMA_REC = 1, 2, 4
SAMUS_REC_AT, SAMUS_REC_SIZE = 0x010, 0x30
SOMA_REC_AT, SOMA_REC_SIZE = 0x040, 0x1B0
ENTRIES_AT = 0x200
K_OWN, K_SOUL, K_ITEM, K_SAMUS, K_NONE = 0, 1, 2, 3, 4
FIELDS = {"drops": {"have": 0x01, "count": 0x02, "samus_rec": SAMUS_REC_AT, "soma_rec": SOMA_REC_AT,
                    "entries": ENTRIES_AT}}
DEFINES = {"AOF_SEED_DROPS_HAVE_DROPS": HAVE_DROPS, "AOF_SEED_DROPS_HAVE_SAMUS_REC": HAVE_SAMUS_REC,
           "AOF_SEED_DROPS_HAVE_SOMA_REC": HAVE_SOMA_REC, "AOF_SEED_DROPS_ENEMIES": ENEMIES}

SOUL_KINDS = {"red soul": 0, "blue soul": 1, "yellow soul": 2, "ability soul": 3}
# Fuse's code type << 8 | index: 2 items, 3 weapons, 4 armour; Aria's global item id = first + index
# (cvaos sub_08044054 with kind 0xFF: 1-32, 33-91, 92-136)
ITEM_KINDS = {"item": (2, 1, 32), "weapon": (3, 33, 59), "armor": (4, 92, 45)}
# MARS's Upgrade enum (ref/mars-fusion-asm/inc/enums.inc), as tools/samus_pickups.py UPGRADES names them
SAMUS = {"Missiles": 2, "Morph Ball": 3, "Charge Beam": 4, "Bombs": 6, "Hi-Jump": 7, "Speed Booster": 8,
         "Super Missiles": 10, "Varia Suit": 11, "Ice Missiles": 13, "Wide Beam": 14, "Power Bombs": 15,
         "Space Jump": 16, "Plasma Beam": 17, "Gravity Suit": 18, "Diffusion Missiles": 20, "Wave Beam": 21,
         "Screw Attack": 22, "Ice Beam": 23, "Missile Tank": 24, "Energy Tank": 25, "Power Bomb Tank": 26}


def _code(item):
    i = str(item.get("id", ""))
    if not i.startswith("aria."):
        raise PatchError("drops: %r has no Aria code" % (item,))
    return int(i[5:], 16)


def entry(enemy, item):
    """(kind, a, b) of one drop slot holding `item` (a SeedSpec item)."""
    hero, kind = item.get("hero"), item.get("kind")
    if hero == "soma" and kind in SOUL_KINDS:
        c = _code(item)
        t, s = (c >> 8) - 5, c & 0xFF
        if t != SOUL_KINDS[kind] or not 1 <= s <= 0xFF:
            raise PatchError("drops: %s's code %r is no %s" % (item.get("name"), item.get("id"), kind))
        return K_SOUL, t, s
    if hero == "soma" and kind in ITEM_KINDS:
        c = _code(item)
        t, first, n = ITEM_KINDS[kind]
        if c >> 8 != t or not 0 <= (c & 0xFF) < n:
            raise PatchError("drops: %s's code %r is no %s" % (item.get("name"), item.get("id"), kind))
        return K_ITEM, 0, first + (c & 0xFF)
    if hero == "samus" and item.get("name") in SAMUS:
        return K_SAMUS, SAMUS[item["name"]], enemy
    raise PatchError("drops: enemy 0x%02X: %r cannot be a drop (the generator places only items the logic does not "
                     "need at drops: no world item, no special)" % (enemy, item))


def entries(spec):
    """{enemy id: (kind, a, b)} for every drop location of the SeedSpec."""
    out = {}
    for loc in spec.get("locations", ()):
        if not str(loc.get("id", "")).startswith("aria.drop."):
            continue
        ref = loc.get("ref") or {}
        e = int(str(ref.get("enemy", loc["id"][len("aria.drop."):])), 16)
        if not 0 <= e < ENEMIES or e in out:
            raise PatchError("drops: enemy %r twice or out of range" % loc["id"])
        out[e] = entry(e, loc["item"])
    return out


def encode(spec, size, records=None):
    """The table's bytes. records: {"samus": bytes, "soma": bytes} first records (bits 1, 2), or None."""
    b = bytearray(size)
    b[0] = VERSION
    struct.pack_into("<H", b, 2, ENEMIES)
    have = 0
    if spec.get("format") == "aof-seedspec":
        for e, (k, a, v) in entries(spec).items():
            struct.pack_into("<BBH", b, ENTRIES_AT + 4 * e, k, a, v)
        have |= HAVE_DROPS
    for hero, at, n, bit in (("samus", SAMUS_REC_AT, SAMUS_REC_SIZE, HAVE_SAMUS_REC),
                             ("soma", SOMA_REC_AT, SOMA_REC_SIZE, HAVE_SOMA_REC)):
        r = (records or {}).get(hero)
        if r is not None:
            if len(r) != n:
                raise PatchError("drops: %s's first record is %d bytes, not %d" % (hero, len(r), n))
            b[at:at + n] = r
            have |= bit
    b[1] = have
    if ENTRIES_AT + 4 * ENEMIES > size:
        raise PatchError("drops: the table does not fit")
    return bytes(b)


def write(image, spec, layout):
    """Only the one item pool's images read the table (AOF_ONE_POOL): every other image keeps the fill byte, so it
    is what it was."""
    if not spec["image"].get("one_pool"):
        return
    start, end = table(layout, "drops")
    put(image, layout, "drops", encode(spec, end - start))


def decode(data):
    """The table's facts (for tools and tests)."""
    if data[0] != VERSION:
        raise PatchError("no drops table (version %d)" % data[0])
    n = struct.unpack_from("<H", data, 2)[0]
    return {"have": data[1], "count": n,
            "entries": {e: struct.unpack_from("<BBH", data, ENTRIES_AT + 4 * e) for e in range(n)}}
