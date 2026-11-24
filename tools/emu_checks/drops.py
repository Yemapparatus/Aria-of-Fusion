"""Round R2, lane D (docs/design/m14-drops.md): Aria's enemies drop the seed's things by kind (the lead, 2026-11-22,
"drops by kind"): the soul drop only a soul, at the soul's chance; the item drop slots an Aria item or a Samus item, at
Aria's own chance of the slot; a Samus item at a drop is taken once; the bosses' certain drops only souls.

Images: the bare MARS base, the front end with the hero question, the hero units, the test unit hero-probe (with its
CALL command, R2), both pickup tables (the castle's and the station's playtest seeds) and --one-pool, like the
foreign-items checks; image S also gets a SeedSpec (seed 1 of the generator, its drops for a few enemies set by this
check, written into the check's folder), image V none (its drops table holds no drops: Aria's own code everywhere).
Every image of lane D's checks is built by seed_build (one place: the build's arguments, the SeedSpec's option).
The enemy's death is called through the probe (cvaos sub_080683BC on a stand-in enemy entity in the probe's buffer,
the random number set first), so every roll is reproducible.

drops-castle  New as SOMA, in the castle. Sessions:
  R   (the soul roll's yardstick) the same 48 random numbers into the Bat's death in V (Aria's own soul roll) and in S
      (the Bat's soul drop its own soul, through our roll), with his luck as the image has it and raised, the Bat's
      soul owned and not: the drop or not, the soul made (type, index) and the random number after, equal in both.
  R2  (the item roll's yardstick) the same 96 random numbers into the Zombie's death (a soul of rarity 180, items in
      both slots) in V and in S, luck raised and high: in S its soul drop is its own soul, its item slot 1 its own
      item (made by Aria's own code from our roll) and its item slot 2 its own item written as the seed's (made by
      ours): every thing made (item, money, hearts, soul) and the random number after equal in both, items of both
      slots among them.
  K   in S: Axe Armor's item slot 1 a Missile Tank (MARS 24; its once index 8): killed until it drops (luck raised):
      an entity of ours with the tank, his block unchanged; moved onto him and taken: the live foreign record +1
      Missile Tank, the drops row's bit 8 set; killed 48 more times: no Samus item again (the slot is empty: money
      and hearts). Rock Armor's soul drop nothing, its item slot 2 Excalibur, slot 1 its own: killed until each has
      dropped: Excalibur (Aria's item entity of that weapon) and its own item 1; no soul in all its deaths. A save
      (the probe) and a death: Continue; the bit is in the checkpoint; 24 kills: no Samus item.
  B   in S: Death's soul routine (cvaos sub_080D7308, flag 1) with Death's soul drop the Bat's soul: Aria's soul
      entity of it carrying the boss's flag (+0x30 1, +0x0B 2); taken: the boss's bit 1 in 0x0200037E set,
      0x0200042C bit 1 cleared. Headhunter's (flag 4) with nothing: nothing made, the bit 4 set and 0x0200042C bit 1
      cleared at once (the fight ends).
  H   (2026-11-23, the lead's playtest) a real boss death: 04-11, Headhunter's own death state run by his own code:
      his own soul with his flag (his soul drop holds nothing, which is his own soul now), no item at any frame.
  W   (2026-11-23) Samus in 00-05's water, the Killer Fish's Missile Tank dropped beside her: it sinks to the floor,
      and when she walks and the camera follows, its place in the room stays.
  (B and K since 2026-11-23: "nothing" at a soul drop is the enemy's own soul, a boss's included.)
Every session's chip write trace must be clean.

Mutations (DROPS_MUTATE, a build define each), each must make the check fail:
  on-screen  SM_PK_MUT_DROP_ON_SCREEN: the drop of ours stays on the screen (W)
  repeat     DROPS_MUT_REPEAT: the drops row is never read or set (a taken Samus item drops again)
  certain    DROPS_MUT_CERTAIN: every roll of ours drops (not Aria's rate: R and R2 differ)
  own        the drops-kill patch's C answers "Aria's own" for every enemy (DROPS_MUT_OWN): S drops Aria's things
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import collections
import copy
import json
import os
import struct

from . import _common as C
from . import frontend_common as F
from . import samus_pickups as SPK
from . import soma_visitor as V
from .foreign_items import (BASE, CASTLE_SEED, STATION_SEED, foreign, own_trace, save, death_continue,
                            aria_in_play)
from .soma_life import Play

import layout  # noqa: E402
import savelayout  # noqa: E402

MUT_DEFINES = {"repeat": "DROPS_MUT_REPEAT", "certain": "DROPS_MUT_CERTAIN", "own": "DROPS_MUT_OWN",
               "on-screen": "SM_PK_MUT_DROP_ON_SCREEN"}
CMD_CALL = 0x30
CALL_ARGS = 0x0203E980
FAKE = 0x0203E800                   # the stand-in enemy entity (the probe's buffer; 0x84 bytes)
RNG = 0x02000008                    # gEwramData->randomNumber
LUCK_BASE = 0x0201325C + 0x2C       # the player block's base LCK (u16)
LUCK = 0x020131F8                   # the luck the roll reads
SOULS = 0x0201331C                  # owned red souls, a nibble each (soul 0 low)
BOSS_FLAGS, BOSS_STATE = 0x0200037E, 0x0200042C
P0, SLOT, POOL = 0x020004E4, 0x84, (0x49, 0xCF)
PKA = 0x0203DCC0                    # the Samus pickups block; drops.c from +0x31
# vanilla Aria code (the image's are these + ARIA_DELTA)
DEATH, BOSS_SOUL, DELETE = 0x080683BC, 0x080D7308, 0x08000E14
SOUL_UPD, ITEM_UPD = 0x080446D4, 0x08043DD0
BAT, ZOMBIE, AXE_ARMOR, KILLER_FISH, ROCK_ARMOR, HEADHUNTER, DEATH_ID = 0x00, 0x01, 0x04, 0x07, 0x12, 0x6A, 0x6B
CAM_X, CAM_Y = 0x0200A09A, 0x0200A09E   # Aria's camera (gEwramData + 0xA094 + 6, + 0xA), pixels
STATES = [0x13579BDF * (i + 1) & 0xFFFFFFFF for i in range(48)]
FR_MISSILE_TANKS = 0x04
ENEMY_TABLE = 0x080E9644                # Aria's enemy records (36 B): +0x08/+0x0A item 1 and 2 (global ids)
ITEM_TYPE = {"item": 2, "weapon": 3, "armor": 4}     # an Aria item entity's +0x36 (its +0x32 the index)
WEAPON = 0x24                           # Excalibur: weapon index 0x24
TANK = {"hero": "samus", "kind": "tank", "name": "Missile Tank", "id": "fusion.MissileTank", "mars": "MISSILE_TANK"}
EXCALIBUR = {"hero": "soma", "kind": "weapon", "name": "Excalibur", "id": "aria.324"}
BAT_SOUL = {"hero": "soma", "kind": "red soul", "name": "Bat", "id": "aria.502"}
OWN = {"hero": "soma", "kind": "own drop", "name": "Its own drop", "id": "aria.own_drop"}
NOTHING = {"hero": "soma", "kind": "nothing", "name": "Nothing", "id": "aria.no_soul"}


def mutation():
    m = os.environ.get("DROPS_MUTATE", "")
    return m, ({MUT_DEFINES[m]: 1} if m in MUT_DEFINES else None)


def own_item(enemy, slot):
    """The enemy record's own item of slot 1 or 2 (read from the user's Aria ROM): (SeedSpec item, its kind, its
    index)."""
    import soma_pickups as SP
    rom = SP.aria_rom()
    g = struct.unpack_from("<H", rom, ENEMY_TABLE - 0x08000000 + 36 * enemy + (0x08 if slot == 1 else 0x0A))[0]
    kind, idx = SP.global_thing(g)
    base = {"item": 0x200, "weapon": 0x300, "armor": 0x400}[kind]
    return ({"hero": "soma", "kind": kind, "name": SP.names(rom)[kind][idx], "id": "aria.%x" % (base + idx)}, kind,
            idx)


def own_soul_fields(enemy):
    """The enemy's own soul as Aria's soul entity holds it: (+0x36 5 + its type, +0x32 its index)."""
    c = int(own_soul(enemy)[5:], 16)
    return c >> 8, (c & 0xFF) - 1


def own_soul(enemy):
    """The enemy's own soul as the generator's world names it (its vanilla)."""
    from rando.logic import load_world
    return load_world().locations["aria.drop.0x%02X" % enemy]["vanilla"]


def seedspec(out):
    """Seed 1 of the generator with this check's drops (written into the check's folder)."""
    import rando.gen.core as core
    import rando.gen.data as gdata
    spec = copy.deepcopy(core.generate({}, 1, gdata.load_dir()).spec)
    zsoul = own_soul(ZOMBIE)
    kinds = {5: "red soul", 6: "blue soul", 7: "yellow soul", 8: "ability soul"}
    want = {"0x%02X" % BAT: BAT_SOUL,
            "0x%02X" % ZOMBIE: {"hero": "soma", "kind": kinds[int(zsoul[5:], 16) >> 8], "name": "Zombie",
                                "id": zsoul},
            "0x%02X.item1" % ZOMBIE: OWN, "0x%02X.item2" % ZOMBIE: own_item(ZOMBIE, 2)[0],
            "0x%02X.item1" % AXE_ARMOR: TANK,
            "0x%02X" % ROCK_ARMOR: NOTHING, "0x%02X.item1" % ROCK_ARMOR: OWN,
            "0x%02X.item2" % ROCK_ARMOR: EXCALIBUR,
            "0x%02X" % DEATH_ID: BAT_SOUL, "0x%02X" % HEADHUNTER: NOTHING,
            "0x%02X.item2" % KILLER_FISH: TANK}
    for loc in spec["locations"]:
        k = loc["id"][len("aria.drop."):] if loc["id"].startswith("aria.drop.") else None
        if k in want:
            loc["item"] = want[k]
            loc["foreign"] = want[k]["hero"] == "samus"
    path = os.path.join(out, "seedspec.json")
    with open(path, "w") as f:
        json.dump(spec, f, indent=1)
    return path


def seed_build(name, spec=None, defines=None, **opts):
    """Every image of lane D's checks (drops-castle, drops-first-records, foreign-*): the one item pool, the hero
    units, the front end with the hero question, both pickup tables, the bare MARS base; `spec` a SeedSpec file for
    the seed-region writers, or None. The one place the SeedSpec is handed to the build (lane I's option)."""
    o = dict(C.base_opts(BASE))
    o.update(units="all", front_end=True, hero_screen=True, hero_units=True, samus_pickups=CASTLE_SEED,
             soma_pickups=STATION_SEED, one_pool=True, defines=defines)
    o.update(opts)
    if spec:
        o["seed_tables"] = spec
    return C.build_variant(name, **o)


def image(name, out, seed=True, defines=None, castle=None):
    return seed_build(name, seedspec(out) if seed else None, defines, test_hooks="hero-probe",
                      samus_pickups=castle or CASTLE_SEED)


class Session:
    def __init__(self, img, info, out, sub):
        self.p = Play(img, out, sub)
        self.t = self.p.t
        self.delta = layout.load().aria_delta
        elf = os.path.join(C.projconfig.ROOT, info["units"]["samus"]["elf"])
        self.ours = SPK._symbol(elf, "sm_pk_update")

    def code(self, vanilla):
        return (vanilla + self.delta) | 1

    def call(self, fn, *args):
        t = self.t
        a = [fn] + list(args) + [0] * (5 - len(args))
        for i, v in enumerate(a):
            t.write(CALL_ARGS + 4 * i, 32, v & 0xFFFFFFFF)
        ok, box = F.probe(t, CMD_CALL)
        return int.from_bytes(bytes(box[4:8]), "little") if ok else None

    def pool(self):
        """{slot: (update name, +0x36, +0x32, +0x0A, +0x30, +0x0B)} of Aria's pickup pool."""
        t, out = self.t, {}
        for e in range(POOL[0], POOL[1] + 1):
            d = t.mem(P0 + e * SLOT, SLOT)
            upd = int.from_bytes(d[0:4], "little")
            if not upd or d[0x59] & 8:
                continue
            u = upd & ~1
            name = "ours" if u == self.ours else ("soul" if u == SOUL_UPD + self.delta else
                                                  "item" if u == ITEM_UPD + self.delta else "0x%08X" % u)
            out[e] = (name, d[0x36], d[0x32] | d[0x33] << 8, d[0x0A], d[0x30] | d[0x31] << 8, d[0x0B])
        return out

    def kill(self, enemy, state, dx=0):
        """The enemy's death called on the stand-in at Soma's place with the random number `state`. Returns (new
        pickups {slot: ...}, the random number after)."""
        t = self.t
        before = self.pool()
        for i in range(0, SLOT, 4):
            t.write(FAKE + i, 32, 0)
        t.write(FAKE + 0x36, 8, enemy)
        t.write(FAKE + 0x42, 16, (t.read(P0 + 0x42, 16) + dx) & 0xFFFF)
        t.write(FAKE + 0x46, 16, (t.read(P0 + 0x46, 16) - 16) & 0xFFFF)
        t.write(RNG, 32, state)
        self.call(self.code(DEATH), FAKE)
        after_rng = t.read(RNG, 32)
        new = {k: v for k, v in self.pool().items() if k not in before}
        return new, after_rng

    def clear(self, slots):
        for s in slots:
            self.call(self.code(DELETE), P0 + s * SLOT)

    def onto_him(self, slot, frames=40):
        """Pickup `slot` moved onto him until it is gone (taken). Aria's own item is taken only once it has landed
        (its state 1; measured: while it falls a touch does nothing), so it is left to land first."""
        t = self.t
        a = P0 + slot * SLOT
        if self.pool().get(slot, ("ours",))[0] != "ours":
            for _ in range(90):
                if t.read(a + 0x0A, 8) != 0:
                    break
                t.run(1)
        for _ in range(frames):
            if slot not in self.pool():
                return True
            a = P0 + slot * SLOT
            t.write(a + 0x42, 16, t.read(P0 + 0x42, 16))
            t.write(a + 0x46, 16, (t.read(P0 + 0x46, 16) - 8) & 0xFFFF)
            t.run(1)
        return slot not in self.pool()

    def luck(self, v):
        self.t.write(LUCK_BASE, 16, v)
        self.t.write(LUCK, 16, v)

    def bit(self, S, i, live=True):
        chip = self.t.sram()
        row = S.shared_row(0, live)
        b = S.unpack_shared(chip[row:row + S.sb_used])
        return None if not b else bool(b["drops_taken"][i // 8] >> (i % 8) & 1)

    def close(self):
        self.t.close()


SOUL_SETTINGS = ("as-is", "raised", "raised-owned", "as-is-owned")


def yardstick(img, info, out, tag, res, enemy=BAT, settings=SOUL_SETTINGS, states=None):
    """Sessions R and R2 on one image: the enemy's deaths, each from its random number (48, or `states`), in each
    setting (luck as is, raised or high; for the Bat, his Bat soul owned or not). Returns [(setting, state, made, rng
    after)]."""
    s = Session(img, info, out, "tmp-r-" + tag)
    t = s.t
    rows = []
    try:
        aid = s.p.new(soma=True)
        if aid is None or not aria_in_play(t):
            res["problem"] = "New as Soma did not reach the castle (%r)" % aid
            return None
        luck0 = t.read(LUCK_BASE, 16)
        res["luck_as_is"] = [luck0, t.read(LUCK, 16)]
        for setting in settings:
            own = 0x10 if setting.endswith("owned") else 0x00
            if enemy == BAT:
                t.write(SOULS, 8, (t.read(SOULS, 8) & 0x0F) | own)     # the Bat's soul (red 1): the high nibble
            for st in states or STATES:
                if setting.startswith("raised"):
                    s.luck(2000)
                elif setting == "high":
                    s.luck(LUCK_HIGH)
                new, after = s.kill(enemy, st)
                made = sorted((v[0], v[1], v[2]) for v in new.values())
                rows.append((setting, st, made, after))
                s.clear(new)
                if enemy == BAT:
                    t.write(SOULS, 8, (t.read(SOULS, 8) & 0x0F) | own)
            s.luck(luck0)
        res["drops"] = {k: sum(1 for r in rows if r[0] == k and r[2]) for k in settings}
    finally:
        s.close()
    return rows


def compare(rv, rs, res, key, want, what):
    """Two yardstick runs equal death by death (V is Aria's own code, S ours)."""
    diff = [(a[0], "0x%08X" % a[1], a[2], b[2], "0x%08X" % a[3], "0x%08X" % b[3]) for a, b in zip(rv, rs) if a != b]
    res[key + "_differences"] = diff[:12]
    res[key + "_rows"] = len(rv)
    want(not diff and len(rv) == len(rs), "%s: our %s differs from Aria's in %d of %d deaths: %r", key, what,
         len(diff), len(rv), diff[:4])


def drops_castle(check="drops-castle"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defs = mutation()
    img_s, info_s = image(check + "-s" + ("-mut-" + mut if mut else ""), out, defines=defs)
    img_v, info_v = image(check + "-v" + ("-mut-" + mut if mut else ""), out, seed=False, defines=defs)
    res, problems = {"mutation": mut or None, "base": BASE}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    S = savelayout.load(one_pool=True)
    # R: the yardstick
    rv = yardstick(img_v, info_v, out, "v", res.setdefault("R_v", {}))
    rs = yardstick(img_s, info_s, out, "s", res.setdefault("R_s", {}))
    want(rv is not None and rs is not None, "R: a session did not reach the castle: %r", res)
    if rv and rs:
        compare(rv, rs, res, "R", want, "soul roll")
        want(res["R_v"].get("drops", {}).get("raised", 0) >= 8, "R: too few drops to compare (%r)", res["R_v"])
        souls = {m for r in rv for m in r[2] if m[0] == "soul"}
        want(souls == {("soul", 5, 1)}, "R: Aria's own Bat dropped a soul other than its own (red, index 1): %r",
             souls)
    # R2: the item roll's yardstick (the Zombie: slot 1 its own through Aria's make, slot 2 its own as the seed's)
    r2v = yardstick(img_v, info_v, out, "v2", res.setdefault("R2_v", {}), ZOMBIE, ("raised", "high"), STATES96)
    r2s = yardstick(img_s, info_s, out, "s2", res.setdefault("R2_s", {}), ZOMBIE, ("raised", "high"), STATES96)
    want(r2v is not None and r2s is not None, "R2: a session did not reach the castle: %r", res)
    if r2v and r2s:
        compare(r2v, r2s, res, "R2", want, "item roll")
        made = collections.Counter(m for r in r2v for m in r[2])
        res["R2_made"] = {"%s %d %d" % m: n for m, n in sorted(made.items())}
        for sl in (1, 2):
            _, kind, idx = own_item(ZOMBIE, sl)
            n = made.get(("item", ITEM_TYPE[kind], idx), 0)
            res["R2_slot%d" % sl] = n
            want(n > 0, "R2: the Zombie's item %d (%s %d) never dropped in Aria's own %d deaths: nothing to compare",
                 sl, kind, idx, len(r2v))
    # K and B: the seed's things
    k_session(img_s, info_s, out, want, S, res.setdefault("K", {}))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


STATES96 = [0x2468ACE1 * (i + 1) & 0xFFFFFFFF for i in range(96)]
LUCK_HIGH = 30000                       # every range at its least (16): the chance rolls drop a quarter of the time


def until_drop(s, enemy, pred, seen=None, tries=96):
    """Deaths of `enemy` (luck high) until a pickup with pred(fields) is made; (slot, its fields) or (None, None).
    seen: a list given every pickup made on the way (then cleared)."""
    for st in STATES96[:tries]:
        s.luck(LUCK_HIGH)
        new, _ = s.kill(enemy, st)
        if seen is not None:
            seen += list(new.values())
        hit = [(k, v) for k, v in new.items() if pred(v)]
        s.clear([k for k, v in new.items() if not pred(v)])
        if hit:
            return hit[0]
    return None, None


def ours(v):
    return v[0] == "ours"


def kills(s, enemy, states):
    """The pickups made by the enemy's deaths from these random numbers (luck high), each cleared."""
    made = []
    for st in states:
        s.luck(LUCK_HIGH)
        new, _ = s.kill(enemy, st)
        made += list(new.values())
        s.clear(new)
    return made


def k_session(img, info, out, want, S, r):
    s = Session(img, info, out, "tmp-k")
    t = s.t
    try:
        aid = s.p.new(soma=True)
        want(aid is not None and aria_in_play(t), "K: New as Soma did not reach the castle (%r)", aid)
        blk0 = bytes(t.mem(0x0201325C, 0x190))
        once = 2 * AXE_ARMOR + 1 - 1                 # its item slot 1's bit (drops.py once_index)
        slot, f = until_drop(s, AXE_ARMOR, ours)
        r["samus_drop"] = f
        want(slot is not None and f[1] == 24 and f[3] & 0x40 and f[2] == once,
             "K: Axe Armor never dropped its item slot's Missile Tank as ours: %r", f)
        if slot is not None:
            t.run(4)
            t.shot(os.path.join(out, "K-tank.png"))
            want(s.onto_him(slot), "K: the dropped Missile Tank was not taken")
            t.run(2)
            v, fr = foreign(S, t.sram())
            r["foreign"] = fr and fr.hex()
            want(v and fr[FR_MISSILE_TANKS] == 1, "K: the foreign record after the take: %r", r["foreign"])
            r["bit_live"] = s.bit(S, once)
            want(r["bit_live"], "K: the drops row's bit %d not set after the take", once)
        blk1 = bytes(t.mem(0x0201325C, 0x190))
        r["inventory_changed"] = [i for i in range(0x38, 0x13C) if blk0[i] != blk1[i]]
        want(not r["inventory_changed"], "K: his inventory changed: %r", r["inventory_changed"])
        again = [v for v in kills(s, AXE_ARMOR, STATES) if ours(v)]
        r["samus_again"] = len(again)
        want(not again, "K: the taken Missile Tank dropped again %d times", len(again))
        # Rock Armor: no soul (its soul drop nothing); Excalibur at item 2 (ours), its own item 1 (Aria's make)
        seen = []
        slot, f = until_drop(s, ROCK_ARMOR, lambda v: v[0] == "item" and v[1] == 3 and v[2] == WEAPON, seen)
        r["aria_drop"] = f
        want(slot is not None, "K: Rock Armor's item slot 2 (Excalibur) did not drop: %r", f)
        if slot is not None:
            s.clear([slot])
        _, k1, i1 = own_item(ROCK_ARMOR, 1)
        slot, f = until_drop(s, ROCK_ARMOR, lambda v: v[0] == "item" and v[1] == ITEM_TYPE[k1] and v[2] == i1, seen)
        r["own_drop"] = f
        want(slot is not None, "K: Rock Armor's own item 1 (%s %d) did not drop", k1, i1)
        if slot is not None:
            s.clear([slot])
        r["rock_souls"] = [v for v in seen if v[0] == "soul"]
        own = own_soul_fields(ROCK_ARMOR)               # "nothing" is its own soul (2026-11-23: always a soul)
        want(all((v[1], v[2]) == own for v in r["rock_souls"]), "K: Rock Armor (its soul drop nothing) dropped "
             "souls other than its own %r: %r", own, r["rock_souls"])
        # the checkpoint: a save and a death
        save(t, want, "K-save")
        r["bit_committed"] = s.bit(S, once, live=False)
        want(r["bit_committed"], "K: the committed block lacks the bit")
        death_continue(t, want, "K-death", 1)
        want(aria_in_play(t), "K: the castle is not in play after the death")
        r["bit_after_death"] = s.bit(S, once)
        again = [v for v in kills(s, AXE_ARMOR, STATES[:24]) if ours(v)]
        r["samus_after_death"] = len(again)
        want(r["bit_after_death"] and not again, "K: after the death: bit %r, %d Missile Tanks", r["bit_after_death"],
             len(again))
        # B: the bosses' souls
        b_part(s, want, S, r.setdefault("B", {}))
        h_part(s, want, out, r.setdefault("H", {}))
        w_part(s, info, want, out, S, r.setdefault("W", {}))
        r["pk"] = bytes(t.mem(PKA + 0x31, 15)).hex()
        own_trace(t, out, "k", info, S, want, r)
    finally:
        s.close()


def b_part(s, want, S, r):
    t = s.t
    x, y = t.read(P0 + 0x42, 16) + 60, (t.read(P0 + 0x46, 16) - 16) & 0xFFFF    # away from him: not taken at once
    # Death: the seed's soul (the Bat's: red, index 1) with the boss's flag; Headhunter: nothing, which is his own
    # soul since 2026-11-23 ("Soul drops should always be souls, including bosses"), with his flag
    for name, enemy, flag, soul in (("death", DEATH_ID, 1, (5, 1)), ("headhunter", HEADHUNTER, 4,
                                                                      own_soul_fields(HEADHUNTER))):
        t.write(BOSS_FLAGS, 16, 0)
        t.write(BOSS_STATE, 32, t.read(BOSS_STATE, 32) | 2)
        before = s.pool()
        s.call(s.code(BOSS_SOUL), x, y, enemy, flag)
        new = {k: v for k, v in s.pool().items() if k not in before and v[0] in ("soul", "item", "ours")}
        r[name] = {"made": new}         # (Aria's companions of a soul, its glow and a taken soul's effects, not counted)
        if soul is None:
            r[name]["flags"] = ("0x%04X" % t.read(BOSS_FLAGS, 16), "0x%08X" % t.read(BOSS_STATE, 32))
            want(not new and t.read(BOSS_FLAGS, 16) >> flag & 1 and not t.read(BOSS_STATE, 32) & 2,
                 "B: %s's soul drop holds nothing: made %r, the boss's state %r", name, new, r[name]["flags"])
            continue
        hit = [k for k, v in new.items() if v[0] == "soul" and (v[1], v[2]) == soul and v[4] == flag and v[5] == 2]
        want(len(hit) == 1 and len(new) == 1, "B: %s's soul routine made %r, wanted the soul %r with the boss's flag "
             "%d", name, new, soul, flag)
        if hit and enemy == HEADHUNTER:          # (outside his room it is not absorbed; H takes his real one)
            s.clear(hit)
            continue
        if hit:
            want(s.onto_him(hit[0], 200), "B: %s's drop was not taken", name)
            t.run(2)
            r[name]["flags"] = ("0x%04X" % t.read(BOSS_FLAGS, 16), "0x%08X" % t.read(BOSS_STATE, 32))
            want(t.read(BOSS_FLAGS, 16) >> flag & 1 and not t.read(BOSS_STATE, 32) & 2,
                 "B: after %s's drop the boss's state %r", name, r[name]["flags"])


def h_part(s, want, out, r):
    """H: a real boss death (the lead's playtest, 2026-11-23: "I got a potion from Headhunter"). 04-11 by Aria's room
    request; Headhunter's body (enemy 0x6A, its HP not 0) put in its own death state (+0x0A 2: its update runs
    sub_08083860, whose end calls sub_080D7308 with flag 4); its own code runs on for 600 frames. Wanted: a soul
    with his flag (his own: the seed's soul drop holds nothing) and no Aria item entity at any frame; his flag set
    once the soul is taken."""
    from .crossing_progress import aria_room_request
    t = s.t
    t.write(BOSS_FLAGS, 16, 0)
    t.write(BOSS_STATE, 32, t.read(BOSS_STATE, 32) | 2)
    aria_room_request(t, 4, 11, 60, 120)
    t.run(90)
    body = [P0 + e * SLOT for e in range(0x1B, 0xD0) if t.read(P0 + e * SLOT, 32)
            and t.read(P0 + e * SLOT + 0x36, 8) == HEADHUNTER and t.read(P0 + e * SLOT + 0x34, 16)]
    r["body"] = len(body)
    want(len(body) == 1, "H: no single Headhunter body in 04-11: %d", len(body))
    for a in body:
        for o, b, v in ((0x34, 16, 0), (0x0A, 8, 2), (0x0B, 8, 0), (0x0C, 8, 0)):
            t.write(a + o, b, v)
    items, souls, boss0 = set(), set(), t.read(PKA + 0x3E, 8)
    for _ in range(600):
        t.run(1)
        for k, v in s.pool().items():
            if v[0] in ("item", "ours"):
                items.add((k,) + v)
            if v[0] == "soul" and v[4] == 4:
                souls.add((v[1], v[2]))
        t.write(0x0201325C + 0x1E, 16, 320)        # his HP kept
    t.shot(os.path.join(out, "H-after.png"))
    r.update({"items": sorted(items), "souls": sorted(souls), "flags": "0x%04X" % t.read(BOSS_FLAGS, 16)})
    want(not items, "H: Headhunter's death made an item: %r", r["items"])
    want(souls == {own_soul_fields(HEADHUNTER)}, "H: Headhunter's death made the souls %r with his flag, wanted his "
         "own %r", r["souls"], own_soul_fields(HEADHUNTER))
    want(t.read(BOSS_FLAGS, 16) >> 4 & 1, "H: his flag not set after his death: %r", r["flags"])
    r["pk_boss_drops"] = (boss0, t.read(PKA + 0x3E, 8))


def w_part(s, info, want, out, S, r):
    """W: the lead's playtest (2026-11-23): "Merman dropped a missile tank in the water, which sank to the bottom, and
    moved with Samus when she moved". Samus the hero in 00-05 (the merman room, in its water); the Killer Fish (a water
    enemy with an item slot: the Merman has none) killed 60 px left of her with its item slot 2 a Missile Tank: the
    drop of ours sinks to the floor as Aria's own items fall (Aria's item update has no water case); then she walks
    right for 40 frames and the camera follows: the drop's place in the room (its screen place plus the camera) does
    not change. SM_PK_MUT_DROP_ON_SCREEN (the drop without +0x59 bit 1, as before): it moves with the camera."""
    from .foreign_items import to_room
    t = s.t
    ok, box = F.probe(t, 10, V.SAMUS)
    want(ok and box[4] == 1, "W: the probe could not make Samus active")
    aid = s.p.exit_to(int(info["heroes"]["start_arrival"]["soma"], 16))
    want(aid is not None and aria_in_play(t, 60), "W: no castle arrival as Samus (%r)", aid)
    want(to_room(t, 0, 5, 215, 300), "W: 00-05 was not entered as Samus")
    t.run(20)
    slot = None
    for st in STATES96:
        s.luck(LUCK_HIGH)
        new, _ = s.kill(KILLER_FISH, st, dx=-60)
        hit = [k for k, v in new.items() if ours(v)]
        s.clear([k for k, v in new.items() if not ours(v)])
        if hit:
            slot = hit[0]
            break
    want(slot is not None, "W: the Killer Fish's Missile Tank did not drop")
    if slot is None:
        return
    a = P0 + slot * SLOT
    t.run(90)                                    # it sinks to the floor
    sx = lambda v: v - 0x10000 if v & 0x8000 else v   # noqa: E731 (screen places are signed)
    room = lambda: (sx(t.read(a + 0x42, 16)) + t.read(CAM_X, 16), sx(t.read(a + 0x46, 16)) + t.read(CAM_Y, 16))  # noqa
    cam0, at0 = (t.read(CAM_X, 16), t.read(CAM_Y, 16)), room()
    t.shot(os.path.join(out, "W-sunk.png"))
    t.keys("RIGHT")
    t.run(40)
    t.keys("none")
    t.run(10)
    cam1, at1 = (t.read(CAM_X, 16), t.read(CAM_Y, 16)), room()
    t.shot(os.path.join(out, "W-moved.png"))
    r.update({"slot": slot, "alive": t.read(a, 32) != 0, "cam": (cam0, cam1), "room": (at0, at1)})
    want(cam1 != cam0, "W: the camera did not move: %r", r["cam"])
    want(r["alive"] and at1 == at0, "W: the drop's place in the room moved with the camera: %r", r)


# ---------------------------------------------------------------- drops-first-records

SH = 0x03006120                         # src/soma/hero.c SomaHero: +2 recValid
REC = 0x0203E800                        # hero.c's record buffer
SOMA_ON, SOMA_ABIL = 0x03006000, 0x03006022
TUBE_ROOM = 0x0001                      # fusion:s1-west-tube: its LEFT is a crossing into 03-23
VIS = 0x0203F400 + 0x1C0                # the Samus unit's state words: +2 her record read at the arrival, +4 built
G_EQ, PERM = 0x03001310, 0x0300003B
CMD_HERO_STATE, CMD_HERO_READ, CMD_HERO_ACTIVE = 7, 8, 10


def first_records_spec(out):
    """drops-castle's SeedSpec with Soma's start the station table's (Grave Keeper and Kicker Skeleton), so that his
    new game in the castle (which the image's --soma-pickups start writes) and his first record have the same."""
    path = seedspec(out)
    with open(path) as f:
        spec = json.load(f)
    spec["starts"]["soma"]["items"] = [i for i in spec["starts"]["soma"]["items"] if i["hero"] == "world"] + [
        {"hero": "soma", "kind": "ability soul", "name": "Grave Keeper", "id": "aria.801"},
        {"hero": "soma", "kind": "ability soul", "name": "Kicker Skeleton", "id": "aria.804"}]
    with open(path, "w") as f:
        json.dump(spec, f, indent=1)
    return path


def fr_image(name, out, defines=None):
    return seed_build(name, first_records_spec(out), defines, test_hooks="hero-probe")


def table_records(img):
    """The two first records the image's drops table holds (bytes or None)."""
    import rando.patch as P
    import rando.patch.drops as DR
    L = layout.load().raw
    rom = open(img, "rb").read()
    a, _ = P.table(L, "drops")
    o = P.offset(L, a)
    t = rom[o:o + 0x200]
    return (t[DR.SAMUS_REC_AT:DR.SAMUS_REC_AT + DR.SAMUS_REC_SIZE] if t[1] & DR.HAVE_SAMUS_REC else None,
            t[DR.SOMA_REC_AT:DR.SOMA_REC_AT + DR.SOMA_REC_SIZE] if t[1] & DR.HAVE_SOMA_REC else None)


def hero_state(t):
    ok, box = F.probe(t, CMD_HERO_STATE)
    return int.from_bytes(bytes(box[4:8]), "little") if ok else None


def hero_read(t, hero):
    ok, box = F.probe(t, CMD_HERO_READ, hero)
    return bytes(t.mem(V.HBUF, 0x30 if hero == V.SAMUS else 0x1B0)) if ok and box[4] == 1 else None


def drops_first_records(check="drops-first-records"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut = os.environ.get("DROPS_MUTATE", "")
    defs = {"KERNEL_MUT_NO_FIRST_RECORD": 1} if mut == "no-first" else None
    img, info = fr_image(check + ("-mut-" + mut if defs else ""), out, defines=defs)
    res, problems = {"mutation": mut or None, "base": BASE}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    S = savelayout.load(one_pool=True)
    sam_t, soma_t = table_records(img)
    want(sam_t is not None and soma_t is not None, "the image's table holds no first records: %r", (sam_t, soma_t))
    res["tables"] = {"samus": sam_t and sam_t.hex(), "soma_block_nonzero": soma_t and
                     [(hex(i), soma_t[0x10 + i]) for i in range(0x190) if soma_t[0x10 + i]]}
    # B: New as SOMA: Aria's own new game, her record from New
    s = Session(img, info, out, "tmp-b")
    t = s.t
    r = res.setdefault("B", {})
    try:
        aid = s.p.new(soma=True)
        met, _ = t.until(900, F.A_GS, 8, "==", 4)
        want(aid is not None and met, "B: New as Soma did not reach the castle (%r)", aid)
        blk = bytes(t.mem(0x0201325C, 0x190))
        if soma_t:
            diff = [(hex(i), blk[i], soma_t[0x10 + i]) for i in range(0x190) if blk[i] != soma_t[0x10 + i]
                    and i != 0x0A]
            r["block_vs_table"] = diff
            want(not diff, "B: his new game's block and his first record of the table differ: %r", diff[:8])
        aria_in_play(t)
        hs = hero_state(t)
        r["hero_state"] = hs is not None and "0x%08X" % hs
        want(hs is not None and (hs >> 8) & 3 == 1, "B: at New as Soma her record is not valid (state %r)",
             r["hero_state"])
        rec = hero_read(t, V.SAMUS)
        r["samus_record"] = rec and rec.hex()
        want(rec is not None and rec == sam_t, "B: her record from New is not the table's: %r", r["samus_record"])
        # Samus made the hero and handed into the castle (the swap as the kernel sees it): built from her record
        ok, box = F.probe(t, CMD_HERO_ACTIVE, V.SAMUS)
        want(ok and box[4] == 1, "B: the probe could not make Samus active")
        aid = s.p.exit_to(int(info["heroes"]["start_arrival"]["soma"], 16))
        want(aid is not None and aria_in_play(t), "B: no castle arrival as Samus (%r)", aid)
        r["samus_in_castle"] = {"record_read": t.read(VIS + 2, 8), "built": t.read(VIS + 4, 8),
                                "player_is_her": t.read(P0, 32) & ~1 == SPK._symbol(
                                    os.path.join(C.projconfig.ROOT, info["units"]["samus"]["elf"]), "sm_update")}
        want(r["samus_in_castle"]["record_read"] == 1 and r["samus_in_castle"]["player_is_her"],
             "B: in the castle Samus was not built from her record: %r", r["samus_in_castle"])
        own_trace(t, out, "b", info, S, want, r)
    finally:
        s.close()
    # A: New as SAMUS: MARS's new game, his record from New
    s = Session(img, info, out, "tmp-a")
    t = s.t
    r = res.setdefault("A", {})
    try:
        aid = s.p.new(soma=False)
        want(aid is not None and s.p.fusion_lit(), "A: New as Samus did not reach the station (%r)", aid)
        eq = bytes(t.mem(G_EQ, 16)) + bytes(t.mem(PERM, 3))
        r["her_new_game"] = eq.hex()
        if sam_t:
            mine = sam_t[0x10:0x10 + 0x10] + sam_t[0x20:0x23]
            diff = [i for i in range(len(eq)) if eq[i] != mine[i] and i not in (0x0D, 0x0E)]
            r["her_vs_table"] = diff
            want(not diff, "A: her new game %s and her first record of the table %s differ at %r", eq.hex(),
                 mine.hex(), diff)
        hs = hero_state(t)
        r["hero_state"] = hs is not None and "0x%08X" % hs
        want(hs is not None and (hs >> 8) & 3 == 2, "A: at New as Samus his record is not valid (state %r)",
             r["hero_state"])
        rec = hero_read(t, V.SOMA)
        want(rec is not None and rec == soma_t, "A: his record from New is not the table's")
        # Soma made the hero on the station before he ever reached the castle (m14-swap.md 9.2's gap)
        ok, box = F.probe(t, CMD_HERO_ACTIVE, V.SOMA)
        want(ok and box[4] == 1, "A: the probe could not make Soma active")
        aid = s.p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and s.p.fusion_lit(), "A: no arrival as Soma (%r)", aid)
        r["soma_on_station"] = {"switch": t.read(SOMA_ON, 8), "rec_valid": t.read(SH + 2, 8),
                                "abilities": t.read(SOMA_ABIL, 8), "owned": t.read(REC + 0x10 + 0x136, 16)}
        want(r["soma_on_station"]["switch"] == 1 and r["soma_on_station"]["rec_valid"] == 1
             and r["soma_on_station"]["owned"] == 0x1001,
             "A: Soma on the station before the castle: %r", r["soma_on_station"])
        t.keys("LEFT")
        aid = F.catch_entry(t, 400)
        t.keys("none")
        want(aid is not None and aid & 0x8000 and aria_in_play(t), "A: LEFT made no crossing into the castle (%r)",
             aid)
        blk = bytes(t.mem(0x0201325C, 0x190))
        diff = [(hex(i), blk[i], soma_t[0x10 + i]) for i in range(0x190)
                if soma_t and blk[i] != soma_t[0x10 + i] and i not in (0x0A, 0x1E, 0x1F, 0x20, 0x21)]
        r["castle_block_vs_record"] = diff
        want(not diff, "A: in the castle his block is not his first record: %r", diff[:8])
        t.shot(os.path.join(out, "A-castle.png"))
        own_trace(t, out, "a", info, S, want, r)
    finally:
        s.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"drops-castle": drops_castle, "drops-first-records": drops_first_records}
