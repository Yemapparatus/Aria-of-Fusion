"""Round R2, lane D (docs/design/m14-drops.md): what lane F's R1 left of the foreign items (m14-foreign-items.md 9).

Images as drops-castle's image S (the one item pool, the hero units, the probe, both tables, a SeedSpec).

foreign-boxes     Samus in the castle (New as SOMA, then Samus made the hero and handed into the castle by the probe,
                  as a swap is seen by the kernel). An Aria weapon made beside her (Aria's own item routine, through
                  the probe's CALL) and moved onto her: his block counts it, her kit is unchanged, and Aria's box is
                  Aria's own for it (the weapon's own name id: no "Soma: " prefix, the lead, 2026-11-22). An Aria soul
                  made beside her: it flies to her and is absorbed into his block (its banner Aria's own). R2's two
                  box sites are Aria's own bytes in the image. Pictures of both. No mutation: no code of ours is left
                  on that path; the sites are compared with the vanilla ROM.
foreign-canister  The castle's canisters show the item they hold (the lead, 2026-11-23: "the vanilla canisters in the
                  castle shouldn't always look like canisters. They should outwardly reflect whatever item they've
                  become"). New as SOMA, 00-05: the soul canister the castle table names (flag 1, the table's
                  Missiles) is no Aria canister but the table's Fusion item of ours from the room's load (it came out
                  of the canister: state bit 7), standing where the canister stood; his touch takes it: the foreign
                  record holds Samus's Missiles (MARS upgrade 2). Then Samus made the hero by the probe, in 04-10
                  (Bombs) and 02-05 (Hi-Jump): the same. Pictures of the three.
                  Mutation SM_PK_MUT_CAN_LOOK (the canister stands until broken, as before): fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import frontend_common as F
from . import samus_breakables as SB_
from . import samus_pickups as SPK
from . import soma_visitor as V
from .drops import Session, image, P0, SLOT
from .foreign_items import BASE, CASTLE_SEED as CASTLE, STATION_SEED, foreign, own_trace, aria_in_play, to_room, save

import layout  # noqa: E402
import savelayout  # noqa: E402
import samus_pickups as SPK_SEED  # noqa: E402
import soma_pickups as SP  # noqa: E402

ITEM_CREATE, SOUL_CREATE = 0x08044054, 0x0804459C
BOX_ID = 0x02000420
PKA = 0x0203DCC0
BLK = 0x0201325C
G_EQ = 0x03001310
WEAPON = 0x24                          # Excalibur (weapon index 0x24; Aria's global id 33 + 0x24)
RED_SOUL = 5                           # red soul index 5 (0-based, as Aria's soul routine takes it)
ARIA_CANISTER = 0x08044840
FR_MAJORS = 0x08


def mutation(names):
    m = os.environ.get("FOREIGN_R2_MUTATE", "")
    return m, ({names[m]: 1} if m in names else None)


def site_bytes(img, vaddr, n=8):
    """The image's bytes at an Aria site (vanilla address) and the user's Aria ROM's own there."""
    delta = layout.load().aria_delta
    b = open(img, "rb").read()
    rom = SP.aria_rom()
    o = vaddr + delta - 0x08000000
    return b[o:o + n], rom[vaddr - 0x08000000:vaddr - 0x08000000 + n]


def foreign_boxes(check="foreign-boxes"):
    """The lead (2026-11-22): no "Soma: " prefix on Aria's boxes while Samus is the hero (every item is plainly one
    hero's). Samus takes an Aria weapon and an Aria soul in the castle: his block counts each, her kit is unchanged, and
    the box is Aria's own (the weapon's own name id, not one of ours); the soul's banner is Aria's own routine (R2's two
    sites, 0x0800EF98 and 0x0800E708, are Aria's own bytes in the image). No mutation: no code of ours is on that path
    (the check compares with the vanilla ROM instead)."""
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    img, info = image(check, out)
    res, problems = {"base": BASE}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    S = savelayout.load(one_pool=True)
    for name, at in (("box", 0x0800EF98), ("soul_banner", 0x0800E708)):
        got, own = site_bytes(img, at)
        res["site_" + name] = {"image": got.hex(), "vanilla": own.hex()}
        want(got == own, "R2's %s site 0x%08X is not Aria's own bytes: %r", name, at, res["site_" + name])
    s = Session(img, info, out, "tmp-boxes")
    t = s.t
    r = res
    try:
        aid = s.p.new(soma=True)
        want(aid is not None and aria_in_play(t), "New as Soma did not reach the castle (%r)", aid)
        ok, box = F.probe(t, 10, V.SAMUS)
        want(ok and box[4] == 1, "the probe could not make Samus active")
        aid = s.p.exit_to(int(info["heroes"]["start_arrival"]["soma"], 16))
        want(aid is not None and aria_in_play(t, 60), "no castle arrival as Samus (%r)", aid)
        elf = os.path.join(C.projconfig.ROOT, info["units"]["samus"]["elf"])
        want(t.read(P0, 32) & ~1 == SPK._symbol(elf, "sm_update"), "Samus is not the hero in the castle")
        x, y = t.read(P0 + 0x42, 16), t.read(P0 + 0x46, 16)
        # an Aria weapon beside her
        blk0, eq0 = bytes(t.mem(BLK, 0x190)), bytes(t.mem(G_EQ, 16))
        before = s.pool()
        s.call(s.code(ITEM_CREATE), (x + 24) & 0xFFFF, (y - 16) & 0xFFFF, 0xFF, 33 + WEAPON, 0)
        new = [k for k, v in s.pool().items() if k not in before and v[0] == "item"]
        want(len(new) == 1, "the weapon was not made: %r", s.pool())
        if new:
            want(s.onto_him(new[0], 60), "the weapon was not taken")
            t.run(3)
            t.shot(os.path.join(out, "box.png"))
            want_id = SP.KINDS["weapon"][0] + WEAPON              # the weapon's own name string (Aria's id)
            r["box"] = {"id": "0x%04X" % t.read(BOX_ID, 16), "wanted": "0x%04X" % want_id}
            want(t.read(BOX_ID, 16) == want_id, "the box is not Aria's own for the weapon: %r", r["box"])
            blk1, eq1 = bytes(t.mem(BLK, 0x190)), bytes(t.mem(G_EQ, 16))
            r["weapon_count"] = (blk0[0x58 + WEAPON], blk1[0x58 + WEAPON])
            want(blk1[0x58 + WEAPON] == blk0[0x58 + WEAPON] + 1, "his block's count of the weapon: %r",
                 r["weapon_count"])
            want(eq1 == eq0, "her kit changed: %s -> %s", eq0.hex(), eq1.hex())
        # an Aria soul beside her: it flies to her; its banner
        before = s.pool()
        s.call(s.code(SOUL_CREATE), (x + 24) & 0xFFFF, (y - 16) & 0xFFFF, 0, RED_SOUL, 0)
        new = [k for k, v in s.pool().items() if k not in before and v[0] == "soul"]
        want(len(new) == 1, "the soul was not made: %r", s.pool())
        cnt0 = t.read(BLK + 0xC0 + RED_SOUL // 2, 8) >> (4 if RED_SOUL & 1 else 0) & 0xF
        shot = False
        for f in range(240):
            t.run(1)
            if not shot and new and new[0] not in s.pool():
                t.run(8)
                t.shot(os.path.join(out, "banner.png"))
                shot = True
            if shot and f > 60:
                break
        cnt1 = t.read(BLK + 0xC0 + RED_SOUL // 2, 8) >> (4 if RED_SOUL & 1 else 0) & 0xF
        r["soul"] = {"absorbed": shot, "count": (cnt0, cnt1)}
        want(shot and cnt1 == cnt0 + 1, "the soul was not absorbed into his block: %r", r["soul"])
        own_trace(t, out, "boxes", info, S, want, r)
    finally:
        s.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


def foreign_canister(check="foreign-canister"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defs = mutation({"can-look": "SM_PK_MUT_CAN_LOOK"})
    img, info = image(check + ("-mut-" + mut if defs else ""), out, defines=defs)
    res, problems = {"mutation": mut or None, "base": BASE}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    S = savelayout.load(one_pool=True)
    delta = layout.load().aria_delta
    s = Session(img, info, out, "tmp-can")
    t = s.t
    r = res

    def shows_item(tag, flag):
        """No Aria canister with the flag; one item of ours with it, out of the canister, set up (drawn)."""
        pl = SPK.pool(t, delta, s.ours)
        can = [e["slot"] for e in pl if e["flag"] == flag and e["upd"] == "0x%08X" % ARIA_CANISTER]
        items = {k: v for k, v in s.pool().items() if v[0] == "ours" and v[4] == flag}
        r[tag] = {"canisters": can, "items": {k: list(v) for k, v in items.items()}}
        want(not can and len(items) == 1 and all(v[3] & 0x81 == 0x81 for v in items.values()),
             "%s: the canister of flag %d does not show its item (canisters %r, items of ours %r)", tag, flag, can,
             items)
        t.shot(os.path.join(out, tag + ".png"))
        return next(iter(items), None)

    try:
        aid = s.p.new(soma=True)
        want(aid is not None and aria_in_play(t), "New as Soma did not reach the castle (%r)", aid)
        want(to_room(t, 0, 5, 215, 300), "00-05 was not entered")
        t.run(10)
        k = shows_item("soma-00-05", 1)
        if k is not None:
            want(s.onto_him(k, 60), "00-05: the canister's item was not taken by his touch")
            t.run(2)
            v, fr = foreign(S, t.sram())
            r["foreign"] = fr and fr.hex()
            want(v and fr[FR_MAJORS] & 0x04, "the foreign record lacks Samus's Missiles: %r", r["foreign"])
        as_samus_in_castle(s, info, want, "samus")
        for tag, room, x, y in (("samus-04-10", (4, 10), 620, 184), ("samus-02-05", (2, 5), 60, 112)):
            sector, rm = (0, room) if isinstance(room, int) else room
            want(to_room(t, sector, rm, x, y), "%s was not entered", tag)
            t.run(10)
            flag = next((e["flag"] for e in SPK.pool(t, delta, s.ours) if e["upd"] == "0x%08X" % ARIA_CANISTER),
                        None)
            r[tag + "-aria-canister"] = flag
            ours = [v[4] for v in s.pool().values() if v[0] == "ours" and v[3] & 0x80]
            want(flag is None and len(ours) == 1, "%s: an Aria canister (%r) or not one item of ours out of a "
                 "canister (%r)", tag, flag, ours)
            t.shot(os.path.join(out, tag + ".png"))
        own_trace(t, out, "can", info, S, want, r)
    finally:
        s.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


# ---------------------------------------------------------------- foreign-keycards, foreign-drains

FR_MISSILE_TANKS, FR_METROIDS, FR_SOMA_MINORS = 0x04, 0x0C, 0x10
FR_N_DRAIN_SAMUS_A, FR_N_DRAIN_SOMA_F, FR_N_DRAIN_METROID = 0x29, 0x2B, 0x2C
FR_LEVELS, FR_N_SET_LEVEL, FR_N_DRAIN_LEVEL = 0x2D, 0x2E, 0x2F
F_PERM = 0x0300003B
TUBE_ROOM = 0x0001
LEVEL2, METROID = 9, 28                 # MARS's upgrade ids


def castle_seed(out, changes):
    """The castle table with 00-05's pickups given by flag changed ({flag: item}), written into the check's folder."""
    s = SPK_SEED.load(CASTLE)
    flags = {17: "Missile Tank", 64: "Energy Tank"}
    for flag, item in changes.items():
        rows = [r for r in s["pickups"] if r["room"] == "00-05" and r["gets"] == flags[flag]]
        if len(rows) != 1:
            raise RuntimeError("the castle seed has no single %s in 00-05" % flags[flag])
        rows[0]["gets"] = item
    s["name"] = "foreign-r2-test"
    path = os.path.join(out, "castle-seed.json")
    with open(path, "w") as f:
        json.dump(s, f, indent=1)
    return path


def take_flag(s, flag, frames=60):
    """00-05's table pickup with that flag (an entity of ours) moved onto the hero until taken."""
    t = s.t
    pl = s.pool()
    slot = next((k for k, v in pl.items() if v[0] == "ours" and v[4] == flag), None)
    if slot is None:
        return None
    return s.onto_him(slot, frames)


def as_samus_in_castle(s, info, want, tag):
    t = s.t
    ok, box = F.probe(t, 10, V.SAMUS)
    want(ok and box[4] == 1, "%s: the probe could not make Samus active", tag)
    aid = s.p.exit_to(int(info["heroes"]["start_arrival"]["soma"], 16))
    want(aid is not None and aria_in_play(t, 60), "%s: no castle arrival as Samus (%r)", tag, aid)


def foreign_keycards(check="foreign-keycards"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defs = mutation({"no-levels": "FUSION_MUT_FR_NO_LEVELS"})
    img, info = image(check + ("-mut-" + mut if defs else ""), out, defines=defs,
                      castle=castle_seed(out, {17: "Level 2", 64: "Infant Metroid"}))
    res, problems = {"mutation": mut or None, "base": BASE}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    S = savelayout.load(one_pool=True)
    s = Session(img, info, out, "tmp-keys")
    t = s.t
    r = res
    try:
        aid = s.p.new(soma=True)
        want(aid is not None and aria_in_play(t), "New as Soma did not reach the castle (%r)", aid)
        want(to_room(t, 0, 5, 215, 300), "00-05 was not entered")
        t.run(10)
        blk0 = bytes(t.mem(BLK, 0x190))
        want(take_flag(s, 17), "Soma did not take 00-05's Level 2")
        t.run(2)
        t.shot(os.path.join(out, "level-box.png"))
        v, fr = foreign(S, t.sram())
        r["after_soma"] = {"box": "0x%04X" % t.read(PKA + 0x2E, 16), "foreign": fr and fr.hex()}
        want(t.read(PKA + 0x2E, 16) == 0x7F00 + 32 + LEVEL2 and v and fr[FR_LEVELS] == 0x04
             and fr[FR_N_SET_LEVEL] == 1, "Soma's Level 2: %r", r["after_soma"])
        want(bytes(t.mem(BLK + 0x38, 0x104)) == blk0[0x38:0x13C], "his inventory changed with the keycard")
        # Samus in the castle: 00-05's Metroid
        as_samus_in_castle(s, info, want, "K")
        want(to_room(t, 0, 5, 215, 300), "00-05 was not entered as Samus")
        t.run(10)
        eq0 = SPK.her(t)
        want(take_flag(s, 64), "Samus did not take 00-05's Infant Metroid")
        t.run(2)
        v, fr = foreign(S, t.sram())
        eq1 = SPK.her(t)
        r["after_samus"] = {"foreign": fr and fr.hex(), "kit_same": eq0 == eq1}
        want(v and fr[FR_METROIDS] == 1 and eq0 == eq1, "Samus's Metroid: %r", r["after_samus"])
        # to the station: the level and the Metroid are the station's
        want(to_room(t, 3, 23, 200, 111), "03-23 was not entered")
        t.keys("RIGHT")
        aid = F.catch_entry(t, 500)
        t.keys("none")
        want(aid is not None and not aid & 0x8000 and s.p.fusion_lit(), "RIGHT through 03-23 made no crossing (%r)",
             aid)
        v, fr = foreign(S, t.sram())
        r["station"] = {"security": "0x%02X" % t.read(G_EQ + 0x0D, 8), "flash": "0x%02X" % t.read(0x0300001C, 8),
                        "metroids": t.read(F_PERM + 3, 8), "foreign": fr and fr.hex()}
        want(t.read(G_EQ + 0x0D, 8) & 0x04 and t.read(0x0300001C, 8) & 0x04, "the station has no Level 2: %r",
             r["station"])
        want(t.read(F_PERM + 3, 8) == 1, "MARS's Metroid count: %r", r["station"])
        want(v and fr[FR_LEVELS] == 0 and fr[FR_METROIDS] == 0 and fr[FR_N_DRAIN_LEVEL] == 1,
             "the foreign record after the station's start: %r", r["station"])
        own_trace(t, out, "keys", info, S, want, r)
    finally:
        s.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


def foreign_drains(check="foreign-drains"):
    """D1: Soma takes her Missile Tank in 00-05, then she is built in the castle (the probe's swap): her castle drain
    (pickups.c sm_pk_drain) gives it. D2: New as Samus, Sector 4 room 23's spot of his taken by her, then he is built
    on the station (the probe's swap; his record valid from New, R2): his station drain (pickups.c
    soma_pk_foreign_drain) gives it. Mutations: castle (SM_PK_MUT_FR_NO_DRAIN), station (SOMA_MUT_FR_NO_DRAIN)."""
    from . import soma_pickups as SOP
    import crossings  # noqa: E402
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defs = mutation({"castle": "SM_PK_MUT_FR_NO_DRAIN", "station": "SOMA_MUT_FR_NO_DRAIN"})
    img, info = image(check + ("-mut-" + mut if defs else ""), out, defines=defs)
    res, problems = {"mutation": mut or None, "base": BASE}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    S = savelayout.load(one_pool=True)
    rom = open(img, "rb").read()
    inc = int.from_bytes(rom[int.from_bytes(rom[0x007FF00C:0x007FF010], "little") - 0x08000000:][:2], "little")
    s = Session(img, info, out, "tmp-d1")
    t = s.t
    r = res.setdefault("D1", {})
    try:
        aid = s.p.new(soma=True)
        want(aid is not None and aria_in_play(t), "D1: New as Soma did not reach the castle (%r)", aid)
        want(to_room(t, 0, 5, 215, 300), "D1: 00-05 was not entered")
        t.run(10)
        want(take_flag(s, 17), "D1: Soma did not take 00-05's Missile Tank")
        t.run(2)
        v, fr = foreign(S, t.sram())
        want(v and fr[FR_MISSILE_TANKS] == 1, "D1: the foreign record %r", fr and fr.hex())
        as_samus_in_castle(s, info, want, "D1")
        t.run(10)
        her = SPK.her(t)
        v, fr = foreign(S, t.sram())
        r["her"] = {"missiles": (her["mis"], her["mis_max"]), "increment": inc, "foreign": fr and fr.hex(),
                    "drains": t.read(PKA + 0x2C, 8)}
        want((her["mis"], her["mis_max"]) == (inc, inc), "D1: her missiles in the castle %r, wanted %d of %d",
             r["her"], inc, inc)
        want(v and fr[FR_MISSILE_TANKS] == 0 and fr[FR_N_DRAIN_SAMUS_A] == 1, "D1: the foreign record %r", r["her"])
        own_trace(t, out, "d1", info, S, want, r)
    finally:
        s.close()
    s = Session(img, info, out, "tmp-d2")
    t = s.t
    r = res.setdefault("D2", {})
    try:
        aid = s.p.new(soma=False)
        want(aid is not None and s.p.fusion_lit(), "D2: New as Samus did not reach the station (%r)", aid)
        model = crossings.resolve(crossings.load(), layout.load())
        aid = s.p.exit_to(crossings.parse_arrival(SOP.ARRIVAL, model))
        want(aid is not None and s.p.fusion_lit(), "D2: no arrival in Sector 4's tube room (%r)", aid)
        idx = SOP.minor_index(rom)
        SOP.to_tank(t)
        rr = {}
        touched, closed = SOP.wait_box(t, rr, "box")
        want(touched is not None and closed is not None, "D2: no tank touch, or its box never closed")
        v, fr = foreign(S, t.sram())
        want(v and fr and fr[FR_SOMA_MINORS + idx // 8] >> (idx % 8) & 1, "D2: the spot's bit not set")
        ok, box = F.probe(t, 10, V.SOMA)
        want(ok and box[4] == 1, "D2: the probe could not make Soma active")
        aid = s.p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and s.p.fusion_lit(), "D2: no arrival as Soma (%r)", aid)
        v, fr = foreign(S, t.sram())
        rec = bytes(t.mem(0x0203E800 + 0x10, 0x190))
        r["soma"] = {"rec_valid": t.read(0x03006120 + 2, 8), "armor_counts": rec[0x93:0x93 + 45].hex(),
                     "bit": bool(fr and fr[FR_SOMA_MINORS + idx // 8] >> (idx % 8) & 1),
                     "drains": fr and fr[FR_N_DRAIN_SOMA_F]}
        want(r["soma"]["rec_valid"] == 1 and sum(rec[0x93:0x93 + 45]) == 2 and not r["soma"]["bit"]
             and r["soma"]["drains"] == 1, "D2: Soma on the station after the drain: %r", r["soma"])
        own_trace(t, out, "d2", info, S, want, r)
    finally:
        s.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


# ---------------------------------------------------------------- foreign-swap

def swap_inputs(out):
    """foreign-swap's fixed inputs (the integration, R2 batch 10). The check is about the swap, so nothing a seed or a
    table places may stand on its scripted walk. Two files in the check's folder:
      castle-off-walk.json  seeds/samus-pickups.json with every row of the walk's rooms given back to Aria
                     (demo_world.castle_table_off_walk): since lane D's batch 10 a canister the castle table names is
                     its item, taken by touch, and 00-05's Gravekeeper canister (the table's Missiles) on the walk's
                     lower floor stopped Soma at x 215 (VERIFIED: the check passes at 8cb1e17, fails at 2a7d4b6, lane
                     D's merge).
      seedspec.json  a SeedSpec of its own, not a generated seed: no location (every enemy drops Aria's own), the
                     starts of the default settings (Level 0 for both, Grave Keeper for Soma), swap rule 2: the first
                     records of New are those starts', whatever the generator makes of seed 1.
    Returns (castle path, SeedSpec path)."""
    from . import demo_world as W
    castle = W.castle_table_off_walk(out, CASTLE)
    level0 = {"hero": "world", "kind": "keycard", "name": "Level 0", "id": "fusion.L0Locks", "mars": "LEVEL_0"}
    spec = {"format": "aof-seedspec", "version": 1, "seed": 0, "seed_code": "", "data_version": "", "swap_rule": 2,
            "locations": [],
            "starts": {"samus": {"arrival": "fusion/md-docking-bay-ship", "items": [level0]},
                       "soma": {"arrival": "aria/castle-start-00-00", "items": [
                           level0, {"hero": "soma", "kind": "ability soul", "name": "Grave Keeper", "id": "aria.801"}]}}}
    path = os.path.join(out, "seedspec.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=1)
    return castle, path


def foreign_swap(check="foreign-swap"):
    """The swap itself (lane S's statue dialogue, real keys) on a --one-pool image (version 3 block, the first records
    of New): the demo's starts and links (swap-statue's walk to 00-36's statue), the bare MARS base, both tables, the
    one pool and a SeedSpec. New as SOMA, the walk, UP, Swap: Samus in play where he stood, judged as a crossing (no
    title, logo or menu, black within the budget), built from her record of New (the Samus unit read it); the live
    block names her, both records valid. UP, Swap: Soma again, his block his record's. The chip trace clean."""
    from . import demo_world as W
    from .adventure_play import Session as Play2, choose, launch, wait_screen
    from .swap_statue import open_dialogue, swap
    import sram_trace as T  # noqa: E402
    from .drops import seed_build
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defs = mutation({"same-hero": "ARIA_MUT_SWAP_SAME_HERO", "no-first": "KERNEL_MUT_NO_FIRST_RECORD"})
    castle, spec = swap_inputs(out)     # fixed: no generated seed, no castle-table item on the walk
    img, info = seed_build(check + ("-mut-" + mut if defs else ""), spec, defs, links=W.LINKS,
                           samus_pickups=castle, **W.starts())
    P, res = [], {"base": BASE, "mutation": mut or None}

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    S = savelayout.load(one_pool=True)
    elf = os.path.join(C.projconfig.ROOT, info["units"]["samus"]["elf"])
    her_update = SPK._symbol(elf, "sm_update")

    def live():
        chip = p.t.sram()
        a = S.shared_row(0, True)
        b = S.unpack_shared(chip[a:a + S.sb_used])
        return b and {"active": b["active"], "valid": b["valid"]}

    s = Play2(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        res["new"] = launch(p, "aria", "New as Soma", P)
        p.aria_ctl(300)
        res["new_block"] = live()
        want(res["new_block"] and res["new_block"]["valid"] == {"samus": True, "soma": False, "foreign": False},
             "at New as Soma the block %r (her record of New valid)", res["new_block"])
        res["walk"] = W.soma_start_to_statue(p, P, "A")
        d = open_dialogue(p)
        want(d["ours"], "UP at the statue did not open the dialogue: %r", d)
        x0 = t.read(P0 + 0x42, 16)
        res["to_samus"] = swap(p, "Soma to Samus", P)
        t.shot(os.path.join(out, "samus.png"))
        res["samus"] = {"player_is_her": t.read(P0, 32) & ~1 == her_update, "record_read": t.read(0x0203F5C2, 8),
                        "x": (x0, t.read(P0 + 0x42, 16)), "block": live()}
        want(res["samus"]["player_is_her"] and res["samus"]["record_read"] == 1,
             "after the swap Samus is not in play built from her record: %r", res["samus"])
        want(res["samus"]["block"] and res["samus"]["block"]["active"] == 0
             and res["samus"]["block"]["valid"]["samus"] and res["samus"]["block"]["valid"]["soma"],
             "after the swap the live block %r", res["samus"]["block"])
        d = open_dialogue(p)
        want(d["ours"], "UP at the statue (Samus) did not open the dialogue: %r", d)
        res["to_soma"] = swap(p, "Samus to Soma", P)
        rec = None
        chip = t.sram()
        a = S.shared_row(0, True)
        b = S.unpack_shared(chip[a:a + S.sb_used])
        if b and b["valid"]["soma"]:
            rec = b["records"]["soma"]
        blk = bytes(t.mem(BLK, 0x190))
        diff = [i for i in range(0x190) if rec and blk[i] != rec[0x10 + i] and i not in (0x0A, 0x1E, 0x1F, 0x20,
                                                                                         0x21)]
        res["soma"] = {"active": b and b["active"], "block_vs_record": diff}
        want(b and b["active"] == 1 and rec is not None and not diff, "after the swap back: %r", res["soma"])
    finally:
        res["session"] = s.close()
        res["session"].pop("final", None)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


# ---------------------------------------------------------------- foreign-pictures

PX = 0x03006660                         # src/soma/pickups.c struct Px: +0 slots, +1 pic[3]
ROOM_TANKS = 0x030053DC                 # MARS RoomTanks: 3 x {delay, frame, location index, sprite}
TANK_VRAM = 0x06004A00


def foreign_pictures(check="foreign-pictures"):
    """New as SAMUS, Sector 4 room 23 (the probe's hand-over to its tube room): the station table's spot there (MARS
    minor location 68, the Pitch Black Suit) shows his picture for her too (pickups.c soma_pk_room_pictures: its room
    slot's picture code set, the slot drawn from it, MARS's tank graphics not), and she takes it by touch (into the
    foreign record, as foreign-station measures). Mutation SOMA_MUT_PK_PIC_HERS (MARS's tank for her, as before R2)."""
    from . import soma_pickups as SOP
    import crossings  # noqa: E402
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defs = mutation({"hers": "SOMA_MUT_PK_PIC_HERS"})
    img, info = image(check + ("-mut-" + mut if defs else ""), out, defines=defs)
    res, problems = {"mutation": mut or None, "base": BASE}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    S = savelayout.load(one_pool=True)
    rom = open(img, "rb").read()
    idx = SOP.minor_index(rom)
    tiles = SPK_SEED.find_tank_tiles(rom)
    s = Session(img, info, out, "tmp-pics")
    t = s.t
    r = res
    try:
        aid = s.p.new(soma=False)
        want(aid is not None and s.p.fusion_lit(), "New as Samus did not reach the station (%r)", aid)
        model = crossings.resolve(crossings.load(), layout.load())
        aid = s.p.exit_to(crossings.parse_arrival(SOP.ARRIVAL, model))
        want(aid is not None and s.p.fusion_lit(), "no arrival in Sector 4's tube room (%r)", aid)
        want(t.read(0x03006000, 8) == 0, "not Samus on the station")
        slots = [k for k in range(3) if t.read(ROOM_TANKS + 4 * k + 2, 8) == idx]
        r["slot"] = slots
        want(len(slots) == 1, "no room tank slot holds minor location %d: %r", idx, slots)
        if slots:
            k = slots[0]
            t.run(12)
            vram = bytes(t.mem(TANK_VRAM + 0x80 * k, 0x80))
            marsg = [rom[tiles - 0x08000000 + 512 * 26 + 128 * f:][:128] for f in range(4)]   # MARS's PB tank frames
            r["px"] = {"slots": t.read(PX, 8), "pic": t.read(PX + 1 + k, 8)}
            r["mars_tank_tiles"] = vram in marsg
            t.shot(os.path.join(out, "spot.png"))
            want(r["px"]["slots"] >> k & 1 and r["px"]["pic"] and not r["mars_tank_tiles"],
                 "her spot does not show his picture: %r", r)
            SOP.to_tank(t)
            rr = {}
            touched, closed = SOP.wait_box(t, rr, "box")
            v, fr = foreign(S, t.sram())
            want(touched is not None and v and fr[FR_SOMA_MINORS + idx // 8] >> (idx % 8) & 1,
                 "her touch did not take the pictured spot for him")
        own_trace(t, out, "pics", info, S, want, r)
    finally:
        s.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


# ---------------------------------------------------------------- foreign-canister-break

CB_ = 0x0201A000                        # src/soma/pickups.c struct Cb: +0 on, +1 souls, +2 launched, +3 arrived,
                                        # +8 the box held, +9 puffs made, +0xC bursts
CN_ = 0x03006500                        # struct Cn: +0 on (the canister drawn whole), +0xC entries drawn last frame
HT_ = 0x03006520                        # struct Ht: +0 cans, +4 takes, +5 refused, +7 what struck the last one
ROOM73 = (0, 73, 170, 6, 10)            # Main Deck room 73 (door 170): the table's canister at block (6, 10) (Ghost,
                                        # Witch, Succubus, Siren: soma-canister-break's room)
NAMES73 = ("Ghost", "Witch", "Succubus", "Siren")


def foreign_canister_break(check="foreign-canister-break"):
    """The lead (2026-11-22): "A breaking animation would be better, as she does with canisters in the castle". New as
    SAMUS (the one item pool), Main Deck room 73 by Fusion's own room load (door 170): the station table's canister
    there stands for her (struct Ht's bit for its slot, struct Cn on: drawn whole). Her body on its block for three
    frames takes nothing (her touch refused, struct Ht +5). Two blocks beside it, facing it, her beam (B) breaks it:
    taken by a shot of hers (struct Ht +7 = 7); the break's sequence runs (struct Cb: its four souls launched and every
    one arrived at her, puffs made); MARS's box is held until it ends, then shown (its text the four names, no prefix
    since 2026-11-22) and closed with A; the foreign record gains the spot's bit; her kit is unchanged. Mutation
    SOMA_MUT_PK_HER_TOUCH (hers by touch, as before): fails."""
    from . import soma_quarantine_bay as Q
    from . import soma_pickups as SOP
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defs = mutation({"touch": "SOMA_MUT_PK_HER_TOUCH"})
    img, info = image(check + ("-mut-" + mut if defs else ""), out, defines=defs)
    res, problems = {"mutation": mut or None, "base": BASE}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    S = savelayout.load(one_pool=True)
    area, room, door, bx, by = ROOM73
    s = Session(img, info, out, "tmp-canbreak")
    t = s.t
    r = res
    try:
        aid = s.p.new(soma=False)
        want(aid is not None and s.p.fusion_lit(), "New as Samus did not reach the station (%r)", aid)
        want(t.read(0x03006000, 8) == 0, "not Samus on the station")
        r["loaded"] = Q.load_room_from(t, area, door)
        want(r["loaded"] == [area, room], "not in room %d/%d: %r", area, room, r["loaded"])
        t.run(10)
        r["stands"] = {"px_slots": t.read(PX, 8), "cans": t.read(HT_, 8), "cn_on": t.read(CN_, 8)}
        want(r["stands"]["cans"] and r["stands"]["cn_on"], "the canister does not stand for her: %r", r["stands"])
        side = next((d for d in (-2, 2, -3, 3) if Q.block(t, 0x18, bx + d, by) == 0), -2)
        r["side"] = side
        t.write(Q.F_X, 16, (bx + side) * 64 + 32)
        t.write(Q.F_Y, 16, (by + 1) * 64 - 1)
        still, last = 0, None
        for _ in range(150):                      # the camera at rest before anything is judged
            t.run(1)
            cam = (t.read(0x03001228, 16), t.read(0x0300122A, 16))
            still = still + 1 if cam == last else 0
            last = cam
            if still >= 10:
                break
        v0, fr0 = foreign(S, t.sram())
        eq0 = bytes(t.mem(G_EQ, 16))
        ht0 = bytes(t.mem(HT_, 16))
        # her body on the canister's block: refused
        for _ in range(3):
            t.write(Q.F_X, 16, bx * 64 + 32)
            t.write(Q.F_Y, 16, (by + 1) * 64 - 1)
            t.run(1)
        ht1 = bytes(t.mem(HT_, 16))
        r["touch"] = {"taken": bool(t.read(Q.LAST_TANK, 16)), "refused": (ht1[5] - ht0[5]) & 0xFF}
        want(not r["touch"]["taken"] and r["touch"]["refused"] > 0, "her touch was not refused: %r", r["touch"])
        # back beside it, facing it, and her beam
        t.write(Q.F_X, 16, (bx + side) * 64 + 32)
        t.write(Q.F_Y, 16, (by + 1) * 64 - 1)
        t.run(4)
        t.keys("RIGHT" if side < 0 else "LEFT")
        t.run(1)
        t.keys("none")
        t.run(4)
        r["before_shot"] = bool(t.read(Q.LAST_TANK, 16))
        want(not r["before_shot"], "taken before her shot")
        t.keys("B")
        t.run(2)
        t.keys("none")
        touched, closed, most, held, shown = None, None, {"n": 0, "launched": 0, "arrived": 0, "puffs": 0}, 0, None
        text = None
        for f in range(900):
            lt = t.read(Q.LAST_TANK, 16)
            if touched is None and lt:
                touched = f
            cb = bytes(t.mem(CB_, 16))
            if cb[0]:
                most = {"n": max(most["n"], cb[1]), "launched": max(most["launched"], cb[2]),
                        "arrived": max(most["arrived"], cb[3]), "puffs": max(most["puffs"], cb[9])}
                held = held or cb[8]
            spr = bytes(t.mem(Q.SPRITES, 24 * Q.SPR))
            ban = [spr[i * Q.SPR + 0x24] for i in range(24) if spr[i * Q.SPR] & 1 and spr[i * Q.SPR + 0x1D] == 0x21]
            if touched is not None and f - touched in (6, 16, 30):
                t.shot(os.path.join(out, "break-f%03d.png" % (f - touched)))
            if ban and ban[0] == 0x18 and shown is None:
                shown = f
                text = SOP.box_text(t)
                t.shot(os.path.join(out, "box.png"))
            if shown is not None and f - shown == 24:
                t.shot(os.path.join(out, "box-text.png"))
            if touched is not None and f - touched > 5 and not lt:
                closed = f
                break
            t.keys("A" if shown is not None and f % 20 == 10 else "none")
            t.run(1)
        t.keys("none")
        t.run(10)
        ht2 = bytes(t.mem(HT_, 16))
        r["break"] = {"touched": touched, "shown": shown, "closed": closed, "cb": most, "held": held,
                      "takes": (ht2[4] - ht0[4]) & 0xFF, "by": ht2[7]}
        want(touched is not None and closed is not None, "the canister was not taken by her shot or its box not "
             "closed: %r", r["break"])
        want(r["break"]["takes"] == 1 and r["break"]["by"] == 7, "not taken by a shot of hers: %r", r["break"])
        want(most["n"] == 4 and most["launched"] == 4 and most["arrived"] == 4 and most["puffs"] >= 8,
             "the break's sequence: %r (four souls, all arrived at her, the puffs)", most)
        want(held and shown is not None, "MARS's box not held, then shown: held %r, shown %r", held, shown)
        r["text"] = text
        want(text is not None and all(n in " ".join(text) for n in NAMES73),
             "the box's text does not name the four souls %r: %r", NAMES73, text)
        v1, fr1 = foreign(S, t.sram())
        new = [i for i in range(FR_SOMA_MINORS, FR_SOMA_MINORS + 16) if fr0 and fr1 and fr1[i] & ~fr0[i]]
        r["foreign_new"] = new
        want(v1 and len(new) == 1, "the foreign record did not gain the spot: %r", r["foreign_new"])
        eq1 = bytes(t.mem(G_EQ, 16))
        r["kit"] = (eq0.hex(), eq1.hex())
        want(eq0 == eq1, "her kit changed: %r", r["kit"])
        own_trace(t, out, "canbreak", info, S, want, r)
    finally:
        s.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


# ---------------------------------------------------------------- foreign-swing

SWING_ID = 0x7F00 + 32 + 29             # src/samus/pickups.c U_SWING's box id (sm_pk_texts_more[29])
DG_ST8 = 0x0203F2FF                     # src/aria/doppel.c struct Dg +0xF: his record's status byte +8 in the castle
REC_ST8 = 0x10 + 0x190 + 8              # his record: header, then the payload's status bytes from +0x190


def swing_bit(t):
    """His record's status byte +8 bit 0 as the kernel holds it (the probe's read), or None."""
    from .drops import hero_read
    rec = hero_read(t, V.SOMA)
    return None if rec is None else rec[REC_ST8] & 1


def close_box(t):
    """Aria's item box closed (A, until its draw flag at gEwramData + 0x423 is clear), so the game runs on."""
    for _ in range(12):
        if not t.read(0x02000423, 8):
            break
        t.press("A", 4, 20)
    t.run(30)


def cross_to_station(s, want, tag):
    """03-23 by Aria's room request, then RIGHT through its crossing into the station (the castle's exit stores his
    record: src/aria/crossing.c soma_native_store; the probe's save writes Aria's slot without it)."""
    t = s.t
    want(to_room(t, 3, 23, 200, 111), "%s: 03-23 was not entered", tag)
    t.keys("RIGHT")
    aid = F.catch_entry(t, 500)
    t.keys("none")
    want(aid is not None and not aid & 0x8000 and s.p.fusion_lit(), "%s: RIGHT through 03-23 made no crossing (%r)",
         tag, aid)


def foreign_swing(check="foreign-swing"):
    """Lane D, 2026-11-22 (seed 1 puts the Charged Swing at a castle room pickup): a castle table naming 00-05's
    pickups 17 and 64 "Charged Swing" (id 29, the one item pool). S: New as SOMA, 00-05: the entity of ours for 17
    (MARS's anonymous item graphic), taken by him: the castle's copy of his status byte +8 (struct Dg +0xF) has bit 0,
    the box is the swing's ("Station: Charged Swing"), his inventory unchanged; his record's status byte +8 has
    bit 0 after the castle's exit (03-23's crossing to the station: a store); it had none before. M: New as SOMA
    again, Samus made the hero in the castle (the probe), 00-05's 64 taken by her: her kit unchanged, the box the
    swing's; after the same exit his record's status byte +8 has bit 0 (the store ORs it in while she plays). Pictures
    of the item and both boxes. Mutation SM_PK_MUT_SWING_LOST (the castle's swing is lost, as before): fails."""
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defs = mutation({"lost": "SM_PK_MUT_SWING_LOST"})
    img, info = image(check + ("-mut-" + mut if defs else ""), out, defines=defs,
                      castle=castle_seed(out, {17: "Charged Swing", 64: "Charged Swing"}))
    res, problems = {"mutation": mut or None, "base": BASE}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    S = savelayout.load(one_pool=True)
    # S: Soma takes it
    s = Session(img, info, out, "tmp-swing-s")
    t = s.t
    r = res.setdefault("S", {})
    try:
        aid = s.p.new(soma=True)
        want(aid is not None and aria_in_play(t), "S: New as Soma did not reach the castle (%r)", aid)
        r["record_before"] = swing_bit(t)
        want(not r["record_before"], "S: his record has the charged swing before he took it: %r", r["record_before"])
        want(to_room(t, 0, 5, 215, 300), "S: 00-05 was not entered")
        t.run(10)
        ours = [v for v in s.pool().values() if v[0] == "ours" and v[4] == 17]
        r["entity"] = ours
        want(len(ours) == 1, "S: 00-05's pickup 17 is not an entity of ours: %r", ours)
        slot = next((k for k, v in s.pool().items() if v[0] == "ours" and v[4] == 17), None)
        if slot is not None:                      # the item 40 px beside him for its picture
            a = P0 + slot * SLOT
            for _ in range(6):
                t.write(a + 0x42, 16, (t.read(P0 + 0x42, 16) - 40) & 0xFFFF)
                t.write(a + 0x46, 16, (t.read(P0 + 0x46, 16) - 8) & 0xFFFF)
                t.run(1)
        t.shot(os.path.join(out, "swing.png"))
        blk0 = bytes(t.mem(BLK, 0x190))
        want(take_flag(s, 17), "S: Soma did not take the swing")
        t.run(20)
        t.shot(os.path.join(out, "swing-box-soma.png"))
        r["after"] = {"st8": t.read(DG_ST8, 8), "box": "0x%04X" % t.read(PKA + 0x2E, 16)}
        want(r["after"]["st8"] & 1, "S: the castle's copy of his status byte +8 lacks the swing: %r", r["after"])
        want(t.read(PKA + 0x2E, 16) == SWING_ID, "S: the box is not the swing's: %r", r["after"])
        want(bytes(t.mem(BLK + 0x38, 0x104)) == blk0[0x38:0x13C], "S: his inventory changed with the swing")
        close_box(t)
        cross_to_station(s, want, "S")      # a store: the castle's exit
        r["record_after"] = swing_bit(t)
        want(r["record_after"] == 1, "S: after the exit his record lacks the swing: %r", r["record_after"])
        own_trace(t, out, "swing-s", info, S, want, r)
    finally:
        s.close()
    # M: Samus takes it for him
    s = Session(img, info, out, "tmp-swing-m")
    t = s.t
    r = res.setdefault("M", {})
    try:
        aid = s.p.new(soma=True)
        want(aid is not None and aria_in_play(t), "M: New as Soma did not reach the castle (%r)", aid)
        as_samus_in_castle(s, info, want, "M")
        want(to_room(t, 0, 5, 215, 300), "M: 00-05 was not entered as Samus")
        t.run(10)
        r["record_before"] = swing_bit(t)
        want(not r["record_before"], "M: his record has the charged swing before: %r", r["record_before"])
        eq0 = SPK.her(t)
        want(take_flag(s, 64), "M: Samus did not take the swing")
        t.run(20)
        t.shot(os.path.join(out, "swing-box-samus.png"))
        r["after"] = {"st8": t.read(DG_ST8, 8), "box": "0x%04X" % t.read(PKA + 0x2E, 16), "kit_same": SPK.her(t) == eq0}
        want(t.read(PKA + 0x2E, 16) == SWING_ID and r["after"]["kit_same"], "M: her take: %r", r["after"])
        close_box(t)
        cross_to_station(s, want, "M")      # a store: the castle's exit
        r["record_after"] = swing_bit(t)
        want(r["record_after"] == 1, "M: after the exit his record lacks the swing she took: %r",
             r["record_after"])
        own_trace(t, out, "swing-m", info, S, want, r)
    finally:
        s.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


# ---------------------------------------------------------------- foreign-pictures-swap

def foreign_pictures_swap(check="foreign-pictures-swap"):
    """The lead (2026-11-23): "I had an issue where Skula appeared as a missile tank". A swap in place re-enters Fusion
    and loads the room before Soma's unit is on, and the station's pictures were set up only for Samus or a Soma
    unit already on: after Samus -> Soma the spot showed MARS's tank (its vanilla sprite, a Missile Tank) until the
    next room. The foreign checks' image with the swap rule "anywhere" and the station's table with Sector 2 room 9's
    spot (Zig-Zag-Zone, the far-left one) holding room 33's four souls (a canister). New as SAMUS, Fusion's own load
    of room 9; then L, Swap (Soma in place); then his menu, Swap (Samus again). Each time the spot is drawn by the
    table: its tank slot's bit and a canister's picture code (struct Px), RoomTanks' sprite 1 (not MARS's tank), no
    MARS frame of any item in its tiles, the canister drawn whole (struct Cn on). Pictures of it after each swap.
    Mutation SOMA_MUT_PK_PIC_SWAP (the unit's own gate, as before): fails after Samus -> Soma."""
    from . import soma_quarantine_bay as Q
    from . import swap_menu as SM
    from .adventure_play import Session as Play2, choose, launch, wait_screen
    from .drops import seedspec, seed_build
    from .playtest_seed import ANIM_POOL_TILES, MARS_SPRITES
    import sram_trace as T  # noqa: E402
    import struct
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defs = mutation({"swap": "SOMA_MUT_PK_PIC_SWAP"})
    seed = json.load(open(os.path.join(C.projconfig.ROOT, STATION_SEED)))
    a = next(sp for sp in seed["spots"] if sp["area"] == 2 and sp["room"] == 9)
    b = next(sp for sp in seed["spots"] if sp["area"] == 2 and sp["room"] == 33)
    a["gets"], b["gets"] = b["gets"], a["gets"]
    station = os.path.join(out, "soma-pickups.json")
    with open(station, "w") as f:
        json.dump(seed, f, indent=1)
    img, info = seed_build(check + ("-mut-" + mut if defs else ""), seedspec(out), defs, test_hooks="hero-probe",
                           samus_pickups=CASTLE, swap_rule="anywhere", soma_pickups=station)
    rom = open(img, "rb").read()
    tiles = struct.unpack_from("<I", rom, ANIM_POOL_TILES - 0x08000000)[0] - 0x08000000
    frames = [rom[tiles + 0x200 * spr + 0x80 * n:tiles + 0x200 * spr + 0x80 * (n + 1)]
              for spr in range(1, len(MARS_SPRITES)) for n in range(4)]
    P, res = [], {"base": BASE, "mutation": mut or None}

    def want(c, msg, *a_):
        if not c:
            P.append(msg % a_ if a_ else msg)

    s = Play2(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t

    def spot(tag):
        tanks = [tuple(t.mem(ROOM_TANKS + 4 * k, 4)) for k in range(3)]
        k = next((k for k in range(3) if tanks[k][0] != 0xFF and tanks[k][2] != 0xFF), None)
        px = [t.read(PX + i, 8) for i in range(4)]
        r = res[tag] = {"room": [t.read(Q.F_AREA, 8), t.read(Q.F_ROOM, 8)], "slot": k, "tanks": tanks, "px": px,
                        "cn_on": t.read(CN_, 8), "soma": bool(t.read(0x03006000, 8))}
        if k is not None:
            r["mars_frame"] = bytes(t.mem(TANK_VRAM + 0x80 * k, 0x80)) in frames
        want(r["room"] == [2, 9] and k is not None and px[0] >> k & 1 and px[1 + k] >= 0xF0 and tanks[k][3] == 1
             and not r.get("mars_frame") and r["cn_on"],
             "%s: the far-left spot is not the table's canister: %r", tag, r)
        t.write(Q.F_X, 16, 16 * 64 + 32)                 # three blocks right of the spot (13, 4), to see it
        t.write(Q.F_Y, 16, 5 * 64 - 1)
        t.run(60)
        t.shot(os.path.join(out, tag + ".png"))

    try:
        wait_screen(p)
        choose(p, "A", "A", "UP")
        res["new"] = launch(p, "fusion", "New as Samus", P)
        p.fusion_playing(600)
        p.run(60)
        res["loaded"] = Q.load_room_from(t, 2, 20)
        p.fusion_playing(300)
        p.run(30)
        spot("samus")
        SM.open_l(p)
        p.press("LEFT", 2, 8)
        res["swap1"] = SM.press_a_swap(p, P, "Samus -> Soma", "fusion")
        p.run(30)
        spot("soma")
        SM.soma_menu_onto_swap(p)
        res["swap2"] = SM.press_a_swap(p, P, "Soma -> Samus", "fusion")
        p.run(30)
        spot("samus-again")
    finally:
        s.close()
    res["problems"] = [x for x in P if "frames emulated but" not in x]
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not res["problems"], res


# ---------------------------------------------------------------- foreign-metroid

def _png_rgb(path):
    """A screenshot's pixels (8-bit RGB or RGBA, not interlaced): (width, rows of (r, g, b))."""
    import struct
    import zlib
    d = open(path, "rb").read()
    pos, idat = 8, b""
    while pos < len(d):
        n, tag = struct.unpack(">I4s", d[pos:pos + 8])
        body = d[pos + 8:pos + 8 + n]
        if tag == b"IHDR":
            w, h, _, ctype = struct.unpack(">IIBB", body[:10])
        elif tag == b"IDAT":
            idat += body
        pos += 12 + n
    bpp = {2: 3, 6: 4}[ctype]
    raw, stride, rows, prev, i = zlib.decompress(idat), w * bpp, [], bytearray(w * bpp), 0
    for _ in range(h):
        f, line = raw[i], bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b, c = prev[x], prev[x - bpp] if x >= bpp else 0
            pr = a + b - c
            pred = (0, a, b, (a + b) // 2,
                    a if abs(pr - a) <= abs(pr - b) and abs(pr - a) <= abs(pr - c) else b if abs(pr - b) <= abs(pr - c)
                    else c)[f]
            line[x] = (line[x] + pred) & 255
        rows.append([tuple(line[k * bpp:k * bpp + 3]) for k in range(w)])
        prev = line
    return w, rows


def foreign_metroid(check="foreign-metroid"):
    """The lead (2026-11-24): "Found an infant metroid in the castle, it looked kinda pink instead of green". MARS
    draws the infant Metroid's picture with its palette 1 (tank-majors.s TankPalettes); the castle's table mapped it
    from palette 0, so it came out pink. New as SOMA in the castle, an infant Metroid of ours dropped beside him
    (pickups.c sm_pk_drop through the probe's CALL), a picture: around it, pixels of its green ring (green above 200,
    red under 100, blue under 180) and none of a pink one (red and blue above 150, green under 100). Breakage
    SAMUS_PICKUPS_MUTATE=metroid-palette0 (tools/samus_pickups.py: palette 0, as before): fails."""
    from . import samus_pickups as SPK_
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_PICKUPS_MUTATE", "")
    img, info = image(check + ("-mut-" + mut if mut else ""), out)
    res, P = {"mutation": mut or None, "base": BASE}, []
    s = Session(img, info, out, "tmp-metroid")
    t = s.t
    try:
        s.p.new(soma=True)
        aria_in_play(t)
        t.run(30)
        fn = SPK_._symbol(os.path.join(C.projconfig.ROOT, info["units"]["samus"]["elf"]), "sm_pk_drop") | 1
        x, y = t.read(P0 + 0x42, 16), t.read(P0 + 0x46, 16)
        res["made"] = bool(s.call(fn, x - 40, (y - 8) & 0xFFFF, 28, 401))
        t.run(40)
        e = next((k for k, v in s.pool().items() if v[0] == "ours" and v[1] == 28), None)
        res["at"] = ex, ey = (t.read(P0 + e * SLOT + 0x42, 16), t.read(P0 + e * SLOT + 0x46, 16)) if e else (0, 0)
        shot = os.path.join(out, "metroid.png")
        t.shot(shot)
    finally:
        s.close()
    w, rows = _png_rgb(shot)
    px = [rows[yy][xx] for yy in range(max(0, ey - 24), min(160, ey + 8)) for xx in range(max(0, ex - 12),
                                                                                        min(w, ex + 12))]
    res["green"] = sum(1 for r, g, b in px if g > 200 and r < 100 and b < 180)
    res["pink"] = sum(1 for r, g, b in px if r > 150 and b > 150 and g < 100)
    if not (res["made"] and e and res["green"] > 0 and res["pink"] == 0):
        P.append("the infant Metroid in the castle is not drawn green: %r" % res)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"foreign-boxes": foreign_boxes, "foreign-canister": foreign_canister, "foreign-keycards": foreign_keycards,
          "foreign-drains": foreign_drains, "foreign-swap": foreign_swap, "foreign-pictures": foreign_pictures,
          "foreign-canister-break": foreign_canister_break, "foreign-swing": foreign_swing,
          "foreign-pictures-swap": foreign_pictures_swap, "foreign-metroid": foreign_metroid}
