"""Lane D's seed table (round R2; docs/design/m14-drops.md): each Aria enemy's drops as the seed gives them, and each
hero's first record at New.

The lead (00-lead-directives.md, 2026-11-21): "Enemies can hold any item, use Aria's drop rates always"; 2026-11-22: a
Samus item in an enemy drop comes once only, Aria's own drops keep repeating; at New each hero's starting items go into
that hero's own record, whoever starts; "drops by kind": "the soul drop should only ever be Aria souls", the item drop
slots "should swap with Samus items like tanks". The SeedSpec's drop locations are lane L's: `aria.drop.0xNN` the
enemy's soul drop (a soul, at the enemy's soul rate: Aria's soul roll), `aria.drop.0xNN.item1` and `.item2` its item
drop slots (an Aria item or a Samus item, at Aria's own chance of that slot: Aria's item roll; src/samus/drops.c).

Table `drops` (layout.json seed, 0x2000 bytes):

  +0x000  u8      version (2; 1 was R2's first table, one slot an enemy)
  +0x001  u8      what it holds: bit 0 the drops (AOF_SEED_DROPS_HAVE_DROPS), bit 1 Samus's first record, bit 2 Soma's
  +0x002  u16     entries (ENEMIES, Aria's enemy table's count)
  +0x004  12 B    spare (0)
  +0x010  0x30    Samus's first record (a whole record: header, CRC; docs/design/port-hero-records.md), with bit 1
  +0x040  0x1B0   Soma's first record, with bit 2
  +0x1F0  16 B    spare (0)
  +0x200  12 B x ENEMIES, by enemy id: three slots of 4 B (soul, item 1, item 2), each u8 kind, u8 a, u16 b
            kind 0  the enemy's own (its record's soul or item there), as in vanilla (no location, or an item slot the
                    fill left with its own item)
            kind 1  an Aria soul (the soul slot only): a = soul type (0 red, 1 blue, 2 yellow, 3 ability), b = soul
                    (1-based, as the enemy table's +0x18; Aria makes it with value b - 1)
            kind 2  an Aria item (an item slot only): b = Aria's global item id (1-32 items, 33-91 weapons, 92-136
                    armour and accessories: sub_08044054 with kind 0xFF, as Aria's own item drop)
            kind 3  a Samus item (an item slot only): a = MARS's upgrade id, b = its once-flag index, 2 x enemy + the
                    slot - 1 (a bit of the shared block's drops row)
            kind 4  nothing (the soul slot: the enemy drops no soul)

One-pool images built without a seed get the version and nothing (bits 0-2 clear): the code then keeps Aria's own drops.
Other images keep the fill byte (no code reads it). No ROM byte here: names, MARS's enum numbers and offsets only.
"""
import struct

from . import PatchError, put, table

OWNS = ("drops",)
VERSION = 2
ENEMIES = 113                       # Aria's enemy table (0x080E9644, 36 bytes each; lane L's convert_aria.py)
SLOTS = 3                           # soul, item 1, item 2
SLOT_SOUL = 0
HAVE_DROPS, HAVE_SAMUS_REC, HAVE_SOMA_REC = 1, 2, 4
SAMUS_REC_AT, SAMUS_REC_SIZE = 0x010, 0x30
SOMA_REC_AT, SOMA_REC_SIZE = 0x040, 0x1B0
ENTRIES_AT = 0x200
K_OWN, K_SOUL, K_ITEM, K_SAMUS, K_NONE = 0, 1, 2, 3, 4
FIELDS = {"drops": {"have": 0x01, "count": 0x02, "samus_rec": SAMUS_REC_AT, "soma_rec": SOMA_REC_AT,
                    "entries": ENTRIES_AT}}
DEFINES = {"AOF_SEED_DROPS_HAVE_DROPS": HAVE_DROPS, "AOF_SEED_DROPS_HAVE_SAMUS_REC": HAVE_SAMUS_REC,
           "AOF_SEED_DROPS_HAVE_SOMA_REC": HAVE_SOMA_REC, "AOF_SEED_DROPS_ENEMIES": ENEMIES,
           "AOF_SEED_DROPS_VERSION": VERSION}
OWN_DROP, NO_SOUL = "aria.own_drop", "aria.no_soul"     # the generator's empty drops (rando.gen.fill)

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


def entry(enemy, slot, item):
    """(kind, a, b) of drop slot `slot` (0 the soul, 1 and 2 the items) of `enemy` holding `item` (a SeedSpec item).
    A soul drop takes only a soul or nothing; an item slot only an Aria item, a Samus item or its own item."""
    hero, kind, iid = item.get("hero"), item.get("kind"), item.get("id")
    if slot == SLOT_SOUL:
        if iid == NO_SOUL:
            return K_NONE, 0, 0
        if hero == "soma" and kind in SOUL_KINDS:
            c = _code(item)
            t, s = (c >> 8) - 5, c & 0xFF
            if t != SOUL_KINDS[kind] or not 1 <= s <= 0xFF:
                raise PatchError("drops: %s's code %r is no %s" % (item.get("name"), item.get("id"), kind))
            return K_SOUL, t, s
        raise PatchError("drops: enemy 0x%02X's soul drop holds %r: only an Aria soul (the lead, 2026-11-22)"
                         % (enemy, item))
    if iid == OWN_DROP:
        return K_OWN, 0, 0
    if hero == "soma" and kind in ITEM_KINDS:
        c = _code(item)
        t, first, n = ITEM_KINDS[kind]
        if c >> 8 != t or not 0 <= (c & 0xFF) < n:
            raise PatchError("drops: %s's code %r is no %s" % (item.get("name"), item.get("id"), kind))
        return K_ITEM, 0, first + (c & 0xFF)
    if hero == "samus" and item.get("name") in SAMUS:
        return K_SAMUS, SAMUS[item["name"]], once_index(enemy, slot)
    raise PatchError("drops: enemy 0x%02X's item drop %d holds %r: only an Aria item or a Samus item (no soul, no "
                     "world item, no special: the generator puts none there)" % (enemy, slot, item))


def once_index(enemy, slot):
    """A Samus item's bit in the shared block's drops row: 2 x enemy + the item slot - 1 (0-225 of its 512)."""
    return 2 * enemy + slot - 1


def slot_of(loc):
    """(enemy, slot) of a drop location: lane L's ref (enemy; slot "soul", 1 or 2), else its id."""
    ref = loc.get("ref") or {}
    rest = str(loc["id"])[len("aria.drop."):]
    e = int(str(ref.get("enemy", rest.split(".")[0])), 16)
    s = ref.get("slot", rest.split(".")[1] if "." in rest else "soul")
    s = {"soul": SLOT_SOUL, "item1": 1, "item2": 2}.get(s, s)
    if s not in (SLOT_SOUL, 1, 2):
        raise PatchError("drops: %r names no drop slot" % loc["id"])
    return e, s


def entries(spec):
    """{(enemy id, slot): (kind, a, b)} for every drop location of the SeedSpec."""
    out = {}
    for loc in spec.get("locations", ()):
        if not str(loc.get("id", "")).startswith("aria.drop."):
            continue
        e, s = slot_of(loc)
        if not 0 <= e < ENEMIES or (e, s) in out:
            raise PatchError("drops: %r twice or out of range" % loc["id"])
        out[(e, s)] = entry(e, s, loc["item"])
    return out


def encode(spec, size, records=None):
    """The table's bytes. records: {"samus": bytes, "soma": bytes} first records (bits 1, 2), or None."""
    b = bytearray(size)
    b[0] = VERSION
    struct.pack_into("<H", b, 2, ENEMIES)
    have = 0
    if spec.get("format") == "aof-seedspec":
        for (e, sl), (k, a, v) in entries(spec).items():
            struct.pack_into("<BBH", b, ENTRIES_AT + 4 * (SLOTS * e + sl), k, a, v)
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
    if ENTRIES_AT + 4 * SLOTS * ENEMIES > size:
        raise PatchError("drops: the table does not fit")
    return bytes(b)


# ---------------------------------------------------------------- each hero's first record at New

def crc16(data):
    """CRC-16 CCITT (init 0xFFFF, polynomial 0x1021) of a record's payload (docs/design/port-hero-records.md)."""
    c = 0xFFFF
    for b in data:
        c ^= b << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return c


def record(hero_id, engine, payload):
    """A whole record: the 0x10-byte header (hero id 1 Samus / 2 Soma, version 1, the payload's size and CRC, the
    engine whose format it is: 0xF0 Fusion, 0xA0 Aria), then the payload."""
    h = bytearray(0x10)
    h[0], h[1] = hero_id, 1
    struct.pack_into("<HH", h, 2, len(payload), crc16(payload))
    h[6] = engine
    return bytes(h) + bytes(payload)


def start_items(spec, hero):
    """The hero's own starting items of the SeedSpec (the world's, the keycards, are the world's state, not a
    record's)."""
    return [i for i in (spec.get("starts", {}).get(hero) or {}).get("items", ()) if i.get("hero") == hero]


# Aria's new game, as the player block holds it once Soma is in play (VERIFIED 2026-11-22: measured at New as Soma,
# build/dbg-drops; tools/emu_checks/drops.py "drops-first-records" compares every byte with the engine's own on each
# run): cvaos sub_08014548's level 1 kit (sub_08033DA4: level 1, HP 320, MP 80, STR 10, CON 12, INT 11, LCK 9; the
# first weapon and armour owned and worn, no accessory: +0x11 0xFF), sub_08046A18's soul sets (+0x174-+0x18B 0xFF),
# sub_0804C3C8's buttons. Not what the opening leaves (the first red soul owned once and worn, +0xC0 low nibble and
# +0x0D): lane PB (the lead, 2026-11-22: "Soma shouldn't have a starting red soul anymore"; m15-playtest-station.md 2)
# took it out of the randomizer's new game (src/aria/crossing.c aria_opening_soul_drop), so his first record has none.
# Numbers only.
SOMA_NEW_GAME = {0x11: 0xFF, 0x1D: 1, 0x58: 1, 0x93: 1,
                 0x13C: 2, 0x13E: 1, 0x141: 2, 0x143: 1}
SOMA_NEW_GAME_U16 = {0x1E: 320, 0x20: 80, 0x22: 320, 0x24: 80, 0x26: 10, 0x28: 12, 0x2A: 11, 0x2C: 9}
SOMA_SOUL_SETS = (0x174, 0x18C)
# the player block's counts (docs/design/m8-soma-mode.md; soma_pickups KINDS): items, weapons, armour one byte each;
# souls one nibble each (soul 0 low); ability souls switched on at +0x13A, bit n soul n
SOMA_COUNTS = {"item": 0x38, "weapon": 0x58, "armor": 0x93}
SOMA_SOULS = {"red soul": (0xC0, 1), "blue soul": (0xF8, 0), "yellow soul": (0x112, 1), "ability soul": (0x136, 1)}
SOMA_ABILITY_ON = 0x13A


def soma_block(items):
    """Aria's new-game player block (0x190 bytes) with these SeedSpec items owned, as soma_pickups.start_writes
    writes a start (a soul owned once, an ability soul switched on too; an item, weapon or armour one more)."""
    b = bytearray(0x190)
    for o, v in SOMA_NEW_GAME.items():
        b[o] = v
    for o, v in SOMA_NEW_GAME_U16.items():
        struct.pack_into("<H", b, o, v)
    b[SOMA_SOUL_SETS[0]:SOMA_SOUL_SETS[1]] = b"\xff" * (SOMA_SOUL_SETS[1] - SOMA_SOUL_SETS[0])
    for it in items:
        kind, c = it.get("kind"), _code(it) if str(it.get("id", "")).startswith("aria.") else None
        if kind in SOMA_SOULS and c is not None:
            base, less = SOMA_SOULS[kind]
            n = (c & 0xFF) - less      # the nibble's index: Fuse's 1-based soul, the blue ones as soma_pickups counts
            o = base + n // 2
            cur = (b[o] >> (4 if n & 1 else 0)) & 0xF
            b[o] = (b[o] & (0x0F if n & 1 else 0xF0)) | (min(cur + 1, 9) << (4 if n & 1 else 0))
            if kind == "ability soul":
                b[SOMA_ABILITY_ON] |= 1 << n
        elif kind in SOMA_COUNTS and c is not None:
            o = SOMA_COUNTS[kind] + (c & 0xFF)
            b[o] = min(b[o] + 1, 9)
        else:
            raise PatchError("drops: Soma's start item %r is not one this table can give" % (it,))
    return bytes(b)


def soma_record(spec):
    return record(2, 0xA0, soma_block(start_items(spec, "soma")) + bytes(0x10))


# MARS's new game (VERIFIED 2026-11-22, measured at New as Samus on the bare MARS base: gEquipment 99/99 energy and
# nothing else, PermanentUpgrades 0): ref/mars-fusion-asm src/nonlinear/new-game-init.s copies StartingItems (MARS
# address 0x0828D2AC, a SamusUpgrades struct of 15 bytes, which MARS's patcher writes per seed) into her equipment
# and PermanentUpgrades, and her missiles' maximum is its current missiles. Read from the image at patch time.
MARS_STARTING_ITEMS = 0x0828D2AC


def samus_record(image, layout):
    """Her first record from MARS's StartingItems in the image (her new game on the station), or None when the image
    does not hold a plausible one (no MARS base)."""
    o = MARS_STARTING_ITEMS - _image_base(layout)
    if not 0 <= o <= len(image) - 15:
        return None
    s = bytes(image[o:o + 15])
    cur, mx, mis = struct.unpack_from("<HHH", s, 0)
    if not 1 <= cur <= mx <= 9999 or mis > 999:
        return None
    eq = bytearray(0x10)
    struct.pack_into("<HHHH", eq, 0, cur, mx, mis, mis)
    eq[8], eq[9], eq[0x0A], eq[0x0B], eq[0x0C] = s[8], s[9], s[0x0A], s[0x0B], s[0x0C]
    eq[0x0F] = 1 if cur < 30 else 0
    payload = bytes(eq) + bytes([s[0x0A], s[0x0B], s[0x0C]]) + bytes(0x20 - 0x13)
    return record(1, 0xF0, payload)


def _image_base(layout):
    v = layout["image"]["base"]
    return int(v, 0) if isinstance(v, str) else int(v)


def write(image, spec, layout):
    """Only the one item pool's images read the table (AOF_ONE_POOL): every other image keeps the fill byte, so it
    is what it was. With a SeedSpec: the drops, and each hero's first record (the kernel gives the hero who does not
    start his or hers at New)."""
    if not spec["image"].get("one_pool"):
        return
    start, end = table(layout, "drops")
    recs = None
    if spec.get("format") == "aof-seedspec":
        recs = {"soma": soma_record(spec)}
        s = samus_record(image, layout)
        if s is not None:
            recs["samus"] = s
    put(image, layout, "drops", encode(spec, end - start, recs))


def decode(data):
    """The table's facts (for tools and tests)."""
    if data[0] != VERSION:
        raise PatchError("no drops table (version %d)" % data[0])
    n = struct.unpack_from("<H", data, 2)[0]
    return {"have": data[1], "count": n,
            "entries": {(e, sl): struct.unpack_from("<BBH", data, ENTRIES_AT + 4 * (SLOTS * e + sl))
                        for e in range(n) for sl in range(SLOTS)}}
