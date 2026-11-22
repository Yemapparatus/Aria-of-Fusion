"""Round R2, lane D (docs/design/m14-drops.md): Aria's enemies drop the seed's item, at Aria's own rate; a Samus item at
a drop is taken once.

Images: the bare MARS base, the front end with the hero question, the hero units, the test unit hero-probe (with its
CALL command, R2), both pickup tables (the castle's and the station's playtest seeds) and --one-pool, like the
foreign-items checks; image S also gets a SeedSpec (seed 1 of the generator, its drops for a few enemies set by this
check, written into the check's folder), image V none (its drops table holds no drops: Aria's own code everywhere).
The enemy's death is called through the probe (cvaos sub_080683BC on a stand-in enemy entity in the probe's buffer,
the random number set first), so every roll is reproducible.

drops-castle  New as SOMA, in the castle. Sessions:
  R  (the yardstick) the same 48 random numbers into the Bat's death in V (Aria's own soul roll) and in S (the
     Bat's entry is its own soul, through our roll), with his luck as the image has it and raised, the Bat's soul
     owned and not: the drop or not, the soul made (type, index) and the random number after, equal in both.
  K  in S: the Skeleton's entry a Missile Tank (MARS 24): killed until it drops (luck raised): an entity of ours with
     the tank, his block unchanged; moved onto him and taken: the live foreign record +1 Missile Tank, the drops row's
     bit 0x02 set; killed 48 more times: no Samus item again (the slot is empty; Aria's own item roll runs). The
     Merman's entry an Aria weapon: killed until it drops: Aria's item entity of that weapon. A save (the probe) and a
     death: Continue; the bit is in the checkpoint; 48 kills: no Samus item. A copy made while the bit is set (a second
     drop entity, the mutation's way) gives nothing when taken.
  B  in S: Death's soul routine (cvaos sub_080D7308, flag 1) with Death's entry an Aria weapon: Aria's item entity
     carrying the boss's flag (+0x30 1, +0x0B 2); taken: the boss's bit 1 in 0x0200037E set, 0x0200042C bit 1
     cleared. Headhunter's (flag 4) with a Missile Tank: ours, the flag carried; taken: the bit 4, the foreign record.
Every session's chip write trace must be clean.

Mutations (DROPS_MUTATE, a build define each), each must make the check fail:
  repeat     DROPS_MUT_REPEAT: the drops row is never read or set (a taken Samus item drops again)
  certain    DROPS_MUT_CERTAIN: every roll of ours drops (not Aria's rate: R differs)
  own        the drops-kill patch's C answers "Aria's own" for every enemy (DROPS_MUT_OWN): S drops Aria's things
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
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

MUT_DEFINES = {"repeat": "DROPS_MUT_REPEAT", "certain": "DROPS_MUT_CERTAIN", "own": "DROPS_MUT_OWN"}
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
BAT, SKELETON, MERMAN, HEADHUNTER, DEATH_ID = 0x00, 0x02, 0x03, 0x6A, 0x6B
STATES = [0x13579BDF * (i + 1) & 0xFFFFFFFF for i in range(48)]
FR_MISSILE_TANKS = 0x04


def mutation():
    m = os.environ.get("DROPS_MUTATE", "")
    return m, ({MUT_DEFINES[m]: 1} if m in MUT_DEFINES else None)


def seedspec(out):
    """Seed 1 of the generator with this check's drops (written into the check's folder)."""
    import rando.gen.core as core
    import rando.gen.data as gdata
    spec = copy.deepcopy(core.generate({}, 1, gdata.load_dir()).spec)
    want = {BAT: {"hero": "soma", "kind": "red soul", "name": "Bat", "id": "aria.502"},
            SKELETON: {"hero": "samus", "kind": "tank", "name": "Missile Tank", "id": "fusion.MissileTank",
                       "mars": "MISSILE_TANK"},
            MERMAN: {"hero": "soma", "kind": "weapon", "name": "Excalibur", "id": "aria.324"},
            DEATH_ID: {"hero": "soma", "kind": "weapon", "name": "Excalibur", "id": "aria.324"},
            HEADHUNTER: {"hero": "samus", "kind": "tank", "name": "Missile Tank", "id": "fusion.MissileTank",
                         "mars": "MISSILE_TANK"}}
    for loc in spec["locations"]:
        if loc["id"].startswith("aria.drop."):
            e = int(loc["ref"]["enemy"], 16)
            if e in want:
                loc["item"] = want[e]
                loc["foreign"] = want[e]["hero"] == "samus"
    path = os.path.join(out, "seedspec.json")
    with open(path, "w") as f:
        json.dump(spec, f, indent=1)
    return path


def image(name, out, seed=True, defines=None, castle=None):
    return C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                           test_hooks="hero-probe", samus_pickups=castle or CASTLE_SEED, soma_pickups=STATION_SEED,
                           one_pool=True, defines=defines, seed_tables=seedspec(out) if seed else None,
                           **C.base_opts(BASE))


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

    def kill(self, enemy, state):
        """The enemy's death called on the stand-in at Soma's place with the random number `state`. Returns (new
        pickups {slot: ...}, the random number after)."""
        t = self.t
        before = self.pool()
        for i in range(0, SLOT, 4):
            t.write(FAKE + i, 32, 0)
        t.write(FAKE + 0x36, 8, enemy)
        t.write(FAKE + 0x42, 16, t.read(P0 + 0x42, 16))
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


def yardstick(img, info, out, tag, res):
    """Session R on one image: the Bat's 48 deaths, each from its random number, in four settings (luck as is or
    raised, his Bat soul owned or not). Returns [(setting, state, made, rng after)]."""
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
        for setting in ("as-is", "raised", "raised-owned", "as-is-owned"):
            own = 0x10 if setting.endswith("owned") else 0x00
            t.write(SOULS, 8, (t.read(SOULS, 8) & 0x0F) | own)     # the Bat's soul (red 1): the high nibble
            for st in STATES:
                if setting.startswith("raised"):
                    s.luck(2000)
                new, after = s.kill(BAT, st)
                made = sorted((v[0], v[1], v[2]) for v in new.values())
                rows.append((setting, st, made, after))
                s.clear(new)
                t.write(SOULS, 8, (t.read(SOULS, 8) & 0x0F) | own)
            s.luck(luck0)
        res["drops"] = {k: sum(1 for r in rows if r[0] == k and r[2]) for k in ("as-is", "raised", "raised-owned",
                                                                              "as-is-owned")}
    finally:
        s.close()
    return rows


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
        diff = [(a[0], "0x%08X" % a[1], a[2], b[2], "0x%08X" % a[3], "0x%08X" % b[3])
                for a, b in zip(rv, rs) if a != b]
        res["R_differences"] = diff[:12]
        res["R_rows"] = len(rv)
        want(not diff, "R: our roll differs from Aria's in %d of %d deaths: %r", len(diff), len(rv), diff[:4])
        want(res["R_v"].get("drops", {}).get("raised", 0) >= 8, "R: too few drops to compare (%r)", res["R_v"])
        souls = {m for r in rv for m in r[2] if m[0] == "soul"}
        want(souls == {("soul", 5, 1)}, "R: Aria's own Bat dropped a soul other than its own (red, index 1): %r",
             souls)
    # K and B: the seed's things
    k_session(img_s, info_s, out, want, S, res.setdefault("K", {}))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


def until_drop(s, enemy, kind, tries=48):
    """Deaths of `enemy` (luck raised) until a pickup of `kind` is made; (slot, its fields) or (None, None)."""
    for st in STATES[:tries]:
        s.luck(2000)
        new, _ = s.kill(enemy, st)
        hit = [(k, v) for k, v in new.items() if v[0] == kind]
        others = [k for k, v in new.items() if v[0] != kind]
        s.clear(others)
        if hit:
            return hit[0]
    return None, None


def k_session(img, info, out, want, S, r):
    s = Session(img, info, out, "tmp-k")
    t = s.t
    try:
        aid = s.p.new(soma=True)
        want(aid is not None and aria_in_play(t), "K: New as Soma did not reach the castle (%r)", aid)
        blk0 = bytes(t.mem(0x0201325C, 0x190))
        slot, f = until_drop(s, SKELETON, "ours")
        r["samus_drop"] = f
        want(slot is not None and f[1] == 24 and f[3] & 0x40 and f[2] == SKELETON,
             "K: the Skeleton never dropped its Missile Tank as ours: %r", f)
        if slot is not None:
            t.run(4)
            t.shot(os.path.join(out, "K-tank.png"))
            want(s.onto_him(slot), "K: the dropped Missile Tank was not taken")
            t.run(2)
            v, fr = foreign(S, t.sram())
            r["foreign"] = fr and fr.hex()
            want(v and fr[FR_MISSILE_TANKS] == 1, "K: the foreign record after the take: %r", r["foreign"])
            r["bit_live"] = s.bit(S, SKELETON)
            want(r["bit_live"], "K: the drops row's bit 0x02 not set after the take")
        blk1 = bytes(t.mem(0x0201325C, 0x190))
        r["inventory_changed"] = [i for i in range(0x38, 0x13C) if blk0[i] != blk1[i]]
        want(not r["inventory_changed"], "K: his inventory changed: %r", r["inventory_changed"])
        again = []
        for st in STATES:
            s.luck(2000)
            new, _ = s.kill(SKELETON, st)
            again += [v for v in new.values() if v[0] == "ours"]
            s.clear(new)
        r["samus_again"] = len(again)
        want(not again, "K: the taken Missile Tank dropped again %d times", len(again))
        slot, f = until_drop(s, MERMAN, "item")
        r["aria_drop"] = f
        want(slot is not None and f[1] == 3 and f[2] == 0x24, "K: the Merman's weapon (Excalibur) did not drop: %r",
             f)
        if slot is not None:
            s.clear([slot])
        # the checkpoint: a save and a death
        save(t, want, "K-save")
        r["bit_committed"] = s.bit(S, SKELETON, live=False)
        want(r["bit_committed"], "K: the committed block lacks the bit")
        death_continue(t, want, "K-death", 1)
        want(aria_in_play(t), "K: the castle is not in play after the death")
        r["bit_after_death"] = s.bit(S, SKELETON)
        again = []
        for st in STATES[:24]:
            s.luck(2000)
            new, _ = s.kill(SKELETON, st)
            again += [v for v in new.values() if v[0] == "ours"]
            s.clear(new)
        r["samus_after_death"] = len(again)
        want(r["bit_after_death"] and not again, "K: after the death: bit %r, %d Missile Tanks", r["bit_after_death"],
             len(again))
        # B: the bosses' souls
        b_part(s, want, S, r.setdefault("B", {}))
        r["pk"] = bytes(t.mem(PKA + 0x31, 15)).hex()
        own_trace(t, out, "k", info, S, want, r)
    finally:
        s.close()


def b_part(s, want, S, r):
    t = s.t
    x, y = t.read(P0 + 0x42, 16) + 60, (t.read(P0 + 0x46, 16) - 16) & 0xFFFF    # away from him: not taken at once
    for name, enemy, flag, kind in (("death", DEATH_ID, 1, "item"), ("headhunter", HEADHUNTER, 4, "ours")):
        t.write(BOSS_FLAGS, 16, 0)
        t.write(BOSS_STATE, 32, t.read(BOSS_STATE, 32) | 2)
        before = s.pool()
        s.call(s.code(BOSS_SOUL), x, y, enemy, flag)
        new = {k: v for k, v in s.pool().items() if k not in before}
        r[name] = {"made": new}
        hit = [k for k, v in new.items() if v[0] == kind and v[4] == flag and v[5] == 2]
        want(len(hit) == 1, "B: %s's soul routine made %r, wanted one %s with the boss's flag %d", name, new, kind, flag)
        if hit:
            want(s.onto_him(hit[0]), "B: %s's drop was not taken", name)
            t.run(2)
            r[name]["flags"] = ("0x%04X" % t.read(BOSS_FLAGS, 16), "0x%08X" % t.read(BOSS_STATE, 32))
            want(t.read(BOSS_FLAGS, 16) >> flag & 1 and not t.read(BOSS_STATE, 32) & 2,
                 "B: after %s's drop the boss's state %r", name, r[name]["flags"])
    v, fr = foreign(S, t.sram())
    r["foreign"] = fr and fr.hex()
    want(v and fr[FR_MISSILE_TANKS] == 2 and s.bit(S, HEADHUNTER),
         "B: Headhunter's Missile Tank not in the foreign record or its bit not set: %r", r["foreign"])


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
    return C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                           test_hooks="hero-probe", samus_pickups=CASTLE_SEED, soma_pickups=STATION_SEED,
                           one_pool=True, defines=defines, seed_tables=first_records_spec(out), **C.base_opts(BASE))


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
