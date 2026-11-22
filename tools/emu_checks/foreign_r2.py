"""Round R2, lane D (docs/design/m14-drops.md): what lane F's R1 left of the foreign items (m14-foreign-items.md 9).

Images as drops-castle's image S (the one item pool, the hero units, the probe, both tables, a SeedSpec).

foreign-boxes     Samus in the castle (New as SOMA, then Samus made the hero and handed into the castle by the probe,
                  as a swap is seen by the kernel). An Aria weapon made beside her (Aria's own item routine, through
                  the probe's CALL) and moved onto her: his block counts it, her kit is unchanged, and Aria's box is
                  asked for the id 0x7F40 whose text is "Soma: <the weapon's name>" (Aria's head and ending kept).
                  An Aria soul made beside her: it flies to her and is absorbed into his block; its banner's name is
                  "Soma: <the soul's name>". Pictures of both. Mutation DROPS_MUT_NO_SOMA_BOX (Aria's own texts):
                  fails.
foreign-canister  Soma in 00-05 (New as SOMA): the soul canister the castle table names (flag 1, the table's
                  Missiles) broken by his weapon: the table's Fusion item comes out (an entity of ours from the
                  canister), not Aria's soul; taken: the foreign record holds Samus's Missiles (MARS upgrade 2).
                  Mutation SM_PK_MUT_CAN_SOUL (Aria's own soul, as before R2): fails.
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
from .foreign_items import BASE, CASTLE_SEED as CASTLE, foreign, own_trace, aria_in_play, to_room

import layout  # noqa: E402
import savelayout  # noqa: E402
import samus_pickups as SPK_SEED  # noqa: E402
import soma_pickups as SP  # noqa: E402

ITEM_CREATE, SOUL_CREATE = 0x08044054, 0x0804459C
BOX_ID, BUF = 0x02000420, 0x0203F2B8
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


def text(t, n=48):
    b = bytes(t.mem(BUF, n))
    return b[:b.find(b"\0", 2) + 1] if b.find(b"\0", 2) >= 0 else b


def foreign_boxes(check="foreign-boxes"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defs = mutation({"no-box": "DROPS_MUT_NO_SOMA_BOX"})
    img, info = image(check + ("-mut-" + mut if defs else ""), out, defines=defs)
    res, problems = {"mutation": mut or None, "base": BASE}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    S = savelayout.load(one_pool=True)
    names = SP.names(SP.aria_rom())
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
            want_text = b"\x01\x00Soma: " + names["weapon"][WEAPON].encode("latin1") + b"\x06\x0a\x00"
            r["box"] = {"id": "0x%04X" % t.read(BOX_ID, 16), "text": text(t).hex(), "wanted": want_text.hex()}
            want(t.read(BOX_ID, 16) == 0x7F40 and text(t) == want_text, "the box: %r", r["box"])
            blk1, eq1 = bytes(t.mem(BLK, 0x190)), bytes(t.mem(G_EQ, 16))
            r["weapon_count"] = (blk0[0x58 + WEAPON], blk1[0x58 + WEAPON])
            want(blk1[0x58 + WEAPON] == blk0[0x58 + WEAPON] + 1, "his block's count of the weapon: %r",
                 r["weapon_count"])
        # an Aria soul beside her: it flies to her; its banner
        for i in range(48):
            t.write(BUF + i, 8, 0)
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
        want_text = b"\x01\x00Soma: " + names["red soul"][RED_SOUL].encode("latin1") + b"\x06\x0a\x00"
        r["soul"] = {"absorbed": shot, "count": (cnt0, cnt1), "text": text(t).hex(), "wanted": want_text.hex(),
                     "composed": t.read(PKA + 0x3F, 8)}
        want(shot and cnt1 == cnt0 + 1, "the soul was not absorbed into his block: %r", r["soul"])
        want(text(t) == want_text, "the soul's banner text: %r", r["soul"])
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
    mut, defs = mutation({"aria-soul": "SM_PK_MUT_CAN_SOUL"})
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
    try:
        aid = s.p.new(soma=True)
        want(aid is not None and aria_in_play(t), "New as Soma did not reach the castle (%r)", aid)
        want(to_room(t, 0, 5, 215, 300), "00-05 was not entered")
        t.run(10)
        pl = SPK.pool(t, delta, s.ours)
        can = next((e for e in pl if e["flag"] == 1 and e["upd"] == "0x%08X" % ARIA_CANISTER), None)
        r["canister"] = can and can["slot"]
        want(can is not None, "00-05's canister (flag 1) is not Aria's canister: %r", pl)
        if can:
            before = s.pool()
            k = SB_.hit_one(t, P0 + can["slot"] * SLOT, False, 160)
            t.keys("none")
            t.run(6)
            new = {k2: v for k2, v in s.pool().items() if k2 not in before}
            r["broken_after"] = k
            r["made"] = new
            ours = [k2 for k2, v in new.items() if v[0] == "ours" and v[3] & 0x80 and v[4] == 1]
            want(len(ours) == 1, "the broken canister gave %r, not the table's Fusion item", new)
            t.shot(os.path.join(out, "canister.png"))
            if ours:
                want(s.onto_him(ours[0], 60), "the canister's item was not taken")
                t.run(2)
                v, fr = foreign(S, t.sram())
                r["foreign"] = fr and fr.hex()
                want(v and fr[FR_MAJORS] & 0x04, "the foreign record lacks Samus's Missiles: %r", r["foreign"])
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
    from .drops import seedspec
    from .foreign_items import STATION_SEED
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defs = mutation({"same-hero": "ARIA_MUT_SWAP_SAME_HERO", "no-first": "KERNEL_MUT_NO_FIRST_RECORD"})
    img, info = C.build_variant(check + ("-mut-" + mut if defs else ""), units="all", front_end=True, hero_screen=True,
                                hero_units=True, links=W.LINKS, samus_pickups=CASTLE, soma_pickups=STATION_SEED,
                                one_pool=True, seed_tables=seedspec(out), defines=defs,
                                **dict(W.starts(), **C.base_opts(BASE)))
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


CHECKS = {"foreign-boxes": foreign_boxes, "foreign-canister": foreign_canister, "foreign-keycards": foreign_keycards,
          "foreign-drains": foreign_drains, "foreign-swap": foreign_swap, "foreign-pictures": foreign_pictures}
