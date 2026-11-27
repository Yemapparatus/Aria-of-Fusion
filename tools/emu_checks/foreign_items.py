"""The one item pool's foreign items (docs/design/m14-foreign-items.md; build_combined.py --one-pool): a pickup always
goes to its owner. Where the picker's world has no place for the owner's state, the item goes into the foreign
record of the kernel's shared block, and the owner gets it when built in play.

Both checks build one image: the bare MARS base (the playtest image's), the front end with the hero question, the hero
units, the test unit hero-probe, both tables (the castle's seeds/samus-pickups.json with 00-05's Energy Tank made an
infant Metroid, written into the check's folder; the station's seeds/soma-pickups.json) and --one-pool. Chip contents
are read through tools/savelayout.py's one-pool model; every session's chip write trace must be clean.

foreign-station   a Soma item on the station taken as Samus. Sessions:
  S  New with SAMUS. The probe's hand-over to Sector 4 room 23 (arrival s4-s5-tube-s4), her position written on the
     Power Bomb Tank spot (57, 19), MARS minor location 68, which the station table gives Soma (Pitch Black Suit):
     MARS's touch, jingle and box run; the box's first line is the thing's name alone (no "Soma: " since
     2026-11-22, the lead); her kit is as before;
     MARS's collected bit is set; the live foreign record holds bit 68 of Soma's part (and the counter of spots set).
     A save (the probe's: Fusion's own save code and the kernel's commit): the committed foreign record holds the bit.
     A death (the probe's): Continue in Fusion; the bit is still there, and the spot is gone (her position on it
     again gives no touch). A power cycle and Continue FILE 1 on the screen: the same. Then the probe's hand-over to
     Sector 1's west tube room and LEFT through its crossing: the castle (03-23) with her as the hero; there Aria's
     player block, his castle state, holds the thing (the armour count +1), the bit is cleared and the castle's drain
     counted. RIGHT through 03-23's door: back on the station; Soma's record on the chip (written at her castle exit
     from the block) holds it. Then a swap as the kernel sees one (the probe: Soma made the active hero, a hand-over
     to the tube room): Soma on the station with his record valid, his record buffer holding the thing.
  V  (the coordinating session's request) a version 1 chip, made by the same image without --one-pool (New with
     SAMUS, the probe's save), loaded into the --one-pool image: power on, Continue FILE 1 reaches the station with
     Samus (the version 1 block does not check: the kernel reads no block), and the probe's save then leaves a
     version 2 block on the chip that the one-pool model reads as valid.

foreign-castle    a Samus item in the castle taken as Soma. Session C, New with SOMA:
     The room request into 00-05: the table's two room pickups there (flag 17, Missile Tank; flag 64, made an infant
     Metroid) are Fusion items of ours although he is the hero, and her rows 2 and 3 hold Fusion's common OBJ rows 3
     and 4 (read from the image) while they are on his screen. Each moved onto him: taken by Aria's contact rule;
     his player block is as before; Aria's flag is set; the Missile Tank asks for the castle's two-line box of its
     vanilla Fusion message (0xF018 recorded, batch 16; A closes it; castle-messages judges the box) and the
     Metroid for Aria's box with its own text id (0x7F3C); the live foreign record holds one Missile Tank in her part and one Metroid in the station's.
     A save (the probe's in Aria: Aria's slot and the kernel's commit) and a death: Continue in the castle; the record
     is still so and neither pickup comes back in 00-05. A power cycle and Continue: the same. The room request into
     03-23 and RIGHT through its door: the station with him as the hero; there the Metroid is in MARS's count
     (PermanentUpgrades +3, 0 -> 1) and gone from the foreign record, her Missile Tank still in it. A save and a death
     (the probe's): Continue on the station: MARS's count is still 1. Then a swap as the kernel sees one (Samus made
     active, a hand-over to the tube room): Samus in play, her missiles and their maximum up by MARS's Missile Tank
     figure (TankIncrements[0], read from the image), and her part of the foreign record empty.

Mutations (FOREIGN_ITEMS_MUTATE, a build define each), each must make its check fail:
  station-lost   SOMA_MUT_FR_NO_SPOT: Samus's take of his spot sets nothing in the foreign record.
  castle-drain   ARIA_MUT_FR_NO_DRAIN: the castle never gives him what the record holds.
  sync           ARIA_MUT_FR_NO_SYNC: the castle keeps his block and record apart, as before --one-pool.
  castle-lost    SM_PK_MUT_FR_LOST: Soma's take of her item sets nothing in the foreign record.
  castle-aria    SM_PK_MUT_FR_ARIA: the table's spots are Aria's own while Soma is the hero, as before --one-pool.
  metroids       FUSION_MUT_FR_NO_METROIDS: the castle's Metroids never reach MARS's count.
  samus-drain    FUSION_MUT_FR_NO_SAMUS: her castle items never reach her on the station.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import frontend_common as F
from . import samus_pickups as SPK
from . import soma_pickups as SOP
from . import soma_visitor as V
from .crossing_progress import aria_room_request
from .demo_world import a_room
from .soma_life import Play, G_EQ

import crossings  # noqa: E402
import layout  # noqa: E402
import samus_pickups as SAP  # noqa: E402
import savelayout  # noqa: E402
import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"station-lost": "SOMA_MUT_FR_NO_SPOT", "castle-drain": "ARIA_MUT_FR_NO_DRAIN",
               "sync": "ARIA_MUT_FR_NO_SYNC", "castle-lost": "SM_PK_MUT_FR_LOST", "castle-aria": "SM_PK_MUT_FR_ARIA",
               "metroids": "FUSION_MUT_FR_NO_METROIDS", "samus-drain": "FUSION_MUT_FR_NO_SAMUS"}
BASE = "mars"
CASTLE_SEED = "seeds/samus-pickups.json"
STATION_SEED = "seeds/soma-pickups.json"
F_X, F_Y = 0x0300125A, 0x0300125C       # Samus's (or the body's) position in Fusion's gSamusData
PERM = 0x0300003B                       # MARS PermanentUpgrades: +3 the infant Metroids
SH = 0x03006120                         # src/soma/hero.c SomaHero: +2 recValid
REC = 0x0203E800                        # hero.c's record buffer: Aria's player block from +0x10
FG = 0x03006410                         # src/soma/pickups.c struct Fg (m14)
PKA = 0x0203DCC0                        # src/samus/pickups.c's EWRAM (m14 from +0x28)
BLK = 0x0201325C                        # Aria's player block
OBJ_PAL = 0x05000200
TUBE_ROOM = 0x0001                      # arrival 1: fusion:s1-west-tube, whose LEFT is a crossing (to 03-23)
ARMOR = 0x93                            # the block's armour and accessory counts (cvaos ewram.h)
# the foreign record (src/kernel/include/foreign.h)
FR_MISSILE_TANKS, FR_METROIDS, FR_SOMA_MINORS = 0x04, 0x0C, 0x10
FR_N_SET_SAMUS, FR_N_SET_SOMA, FR_N_SET_METROID = 0x24, 0x25, 0x26
FR_N_DRAIN_SAMUS_F, FR_N_DRAIN_SOMA_A, FR_N_DRAIN_METROID = 0x28, 0x2A, 0x2C
U_MISSILE_TANK, U_METROID = 24, 28
CMD_HERO_STATE = 7                      # the hero probe's kernel_hero_state()
CMD_HERO_ACTIVE = 10                    # the hero probe's kernel_hero_set_active(this engine, [1])


def mutation():
    m = os.environ.get("FOREIGN_ITEMS_MUTATE", "")
    return m, ({MUT_DEFINES[m]: 1} if m in MUT_DEFINES else None)


def castle_seed(out):
    """The castle table with 00-05's Energy Tank made an infant Metroid (written into the check's folder)."""
    s = SAP.load(CASTLE_SEED)
    rows = [r for r in s["pickups"] if r["room"] == "00-05" and r["gets"] == "Energy Tank"]
    if len(rows) != 1:
        raise RuntimeError("the castle seed has no single Energy Tank in 00-05")
    rows[0]["gets"] = "Infant Metroid"
    s["name"] = "foreign-items-test"
    path = os.path.join(out, "castle-seed.json")
    with open(path, "w") as f:
        json.dump(s, f, indent=1)
    return path


def image(name, out, one_pool=True, defines=None):
    return C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                           test_hooks="hero-probe", samus_pickups=castle_seed(out) if one_pool else CASTLE_SEED,
                           soma_pickups=STATION_SEED,
                           one_pool=one_pool, defines=defines, **C.base_opts(BASE))


def foreign(S, chip, live=True):
    """The foreign record of file 1 (live or committed copy) on the chip: (valid, bytes) or (None, None)."""
    row = S.shared_row(0, live)
    blk = S.unpack_shared(chip[row:row + S.sb_used])
    if not blk:
        return None, None
    return blk["valid"].get("foreign"), bytes(blk["records"]["foreign"])


def soma_rec(S, chip):
    row = S.shared_row(0, True)
    blk = S.unpack_shared(chip[row:row + S.sb_used])
    if not blk or not blk["valid"]["soma"]:
        return None
    return bytes(blk["records"]["soma"])


def bit(r, off, i):
    return bool(r and (r[off + i // 8] >> (i % 8)) & 1)


def own_trace(t, out, tag, info, S, want, res):
    path = os.path.join(out, "trace-%s.csv" % tag)
    t.save_trace(path)
    own = T.classify(T.read_trace(path), T.writers(info), S, reads=t.reads())
    res["save_chip_" + tag] = {k: own.get(k) for k in ("stores", "violations", "ok")}
    want(own.get("ok"), "%s: save-chip ownership: %r", tag, res["save_chip_" + tag])


def death_continue(t, want, tag, engine):
    ok, _ = F.probe(t, F.CMD_DEATH, maxf=5)
    aid = F.catch_entry(t, 200)
    want(aid is not None and aid & 0x7FFF == F.LOCAL_CONTINUE and (aid >> 15) == engine,
         "%s: the death entered %r, not Continue", tag, aid)
    return aid


def power_continue(t, want, tag, engine):
    t.cmd("reset")
    want(F.wait_screen(t, 240) is not None, "%s: no screen after the power cycle", tag)
    F.key(t, "A")
    t.keys("A")
    aid = F.catch_entry(t, 60)
    t.keys("none")
    want(aid is not None and aid & 0x7FFF == F.LOCAL_CONTINUE and (aid >> 15) == engine,
         "%s: Continue FILE 1 entered %r", tag, aid)
    return aid


def save(t, want, tag):
    ok, box = F.probe(t, F.CMD_SAVE)
    want(ok and box[4] == 1, "%s: the probe's save did not commit (%r)", tag, box[4:6])


def aria_in_play(t, frames=40):
    met, _ = t.until(900, F.A_GS, 8, "==", 4)
    t.run(frames)
    return met


def hold_right_until_crossing(t, maxf=500):
    t.keys("RIGHT")
    aid = F.catch_entry(t, maxf)
    t.keys("none")
    return aid


# ---------------------------------------------------------------- foreign-station

def station_session(img, info, out, want, S, idx, thing, names, res):
    p = Play(img, out, "tmp-station")
    t = p.t
    kind, n = thing
    off = ARMOR if kind == "armor" else SOP.KIND_OFF[kind]
    r = res
    try:
        aid = p.new(soma=False)
        want(aid is not None and p.fusion_lit(), "S: New as Samus did not reach the station (%r)", aid)
        model = crossings.resolve(crossings.load(), layout.load())
        aid = p.exit_to(crossings.parse_arrival(SOP.ARRIVAL, model))
        want(aid is not None and p.fusion_lit(), "S: no arrival in Sector 4's tube room (%r)", aid)
        want((t.read(0x0300002C, 8), t.read(0x0300002D, 8)) == (SOP.AREA, SOP.ROOM) and t.read(0x03006000, 8) == 0,
             "S: not Samus in Sector 4 room 23")
        eq0, perm0 = bytes(t.mem(G_EQ, 16)), bytes(t.mem(PERM, 4))
        SOP.to_tank(t)
        touched, closed = SOP.wait_box(t, r, "box", os.path.join(out, "S-1-box.png"))
        want(touched is not None and closed is not None, "S: no tank touch, or its box never closed (%r)", r["box"])
        t.run(2)
        eq1, perm1 = bytes(t.mem(G_EQ, 16)), bytes(t.mem(PERM, 4))
        r["kit"] = {"before": eq0.hex() + "/" + perm0.hex(), "after": eq1.hex() + "/" + perm1.hex()}
        want(eq0[2:] == eq1[2:] and perm0 == perm1, "S: her kit changed: %r", r["kit"])
        r["text"] = r.get("box_text")
        want(r["text"] and r["text"][0] == names[0], "S: the box's first line %r, wanted %r (no prefix)",
             r["text"], names[0])
        cbit = t.read(SOP.TANKS_COLLECTED + idx // 8, 8) >> (idx % 8) & 1
        want(cbit == 1, "S: MARS's collected bit of spot %d not set", idx)
        fg = bytes(t.mem(FG, 16))
        r["fg"] = fg.hex()
        want(fg[3] == 1 and fg[8] & 0x80 and fg[9] == idx, "S: the unit's counters %s (one spot set, index %d)",
             fg.hex(), idx)
        v, fr = foreign(S, t.sram())
        r["foreign_live"] = fr and fr.hex()
        want(v and bit(fr, FR_SOMA_MINORS, idx) and fr[FR_N_SET_SOMA] == 1,
             "S: the live foreign record lacks spot %d: %r", idx, r["foreign_live"])
        # a save, a death, Continue
        save(t, want, "S-save")
        v, fr = foreign(S, t.sram(), live=False)
        want(v and bit(fr, FR_SOMA_MINORS, idx), "S: the committed foreign record lacks spot %d", idx)
        death_continue(t, want, "S-death", 0)
        want(p.fusion_lit(), "S: Fusion not in play after the death")
        v, fr = foreign(S, t.sram())
        want(v and bit(fr, FR_SOMA_MINORS, idx), "S: after the death the foreign record lacks spot %d", idx)
        lt0 = t.read(SOP.LAST_TANK, 16)
        SOP.to_tank(t)
        hit = False
        for _ in range(30):
            t.run(1)
            hit = hit or t.read(SOP.LAST_TANK, 16) != 0
        r["retake_after_death"] = hit
        want(not hit and lt0 == 0, "S: the spot came back after the death (a touch on it)")
        # a power cycle, Continue
        power_continue(t, want, "S-power", 0)
        want(p.fusion_lit(), "S: Fusion not in play after Continue")
        v, fr = foreign(S, t.sram())
        want(v and bit(fr, FR_SOMA_MINORS, idx), "S: after Continue the foreign record lacks spot %d", idx)
        # the crossing to the castle: his block there holds the thing
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "S: no arrival in Sector 1's tube room (%r)", aid)
        t.keys("LEFT")
        aid = F.catch_entry(t, 400)
        t.keys("none")
        want(aid is not None and aid & 0x8000, "S: LEFT made no crossing into the castle (%r)", aid)
        want(aria_in_play(t), "S: the castle is not in play")
        r["castle_room"] = a_room(t)
        cnt = t.read(BLK + off + n, 8)
        v, fr = foreign(S, t.sram())
        r["castle"] = {"count": cnt, "foreign": fr and fr.hex()}
        want(cnt >= 1, "S: in the castle his block's %s %d count is %d", kind, n, cnt)
        want(v and not bit(fr, FR_SOMA_MINORS, idx) and fr[FR_N_DRAIN_SOMA_A] == 1,
             "S: in the castle the foreign record still holds spot %d, or no drain counted: %r", idx, r["castle"])
        aid = hold_right_until_crossing(t)
        want(aid is not None and not aid & 0x8000, "S: RIGHT through 03-23 made no crossing (%r)", aid)
        want(p.fusion_lit(), "S: the station is not in play after the castle")
        rec = soma_rec(S, t.sram())
        r["soma_record_count"] = rec and rec[0x10 + off + n]
        want(rec is not None and rec[0x10 + off + n] == cnt,
             "S: Soma's record on the chip after her castle exit: %r, wanted %d", r["soma_record_count"], cnt)
        # a swap as the kernel sees one: Soma active, a hand-over to the tube room
        ok, box = F.probe(t, CMD_HERO_ACTIVE, V.SOMA)
        want(ok and box[4] == 1, "S: the probe could not make Soma active")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "S: no arrival as Soma (%r)", aid)
        r["soma_on_station"] = {"switch": t.read(0x03006000, 8), "rec_valid": t.read(SH + 2, 8),
                                "count": t.read(REC + 0x10 + off + n, 8)}
        want(r["soma_on_station"]["switch"] == 1 and r["soma_on_station"]["rec_valid"] == 1
             and r["soma_on_station"]["count"] == cnt, "S: Soma on the station: %r", r["soma_on_station"])
        # his record changed on the station (a stand-in: the probe writes it with one more of item 0, as a take of
        # his own there would), then LEFT into the castle as Soma: his block there is the record's, whole
        block = bytearray(t.mem(REC + 0x10, 0x190))
        block[0x38] = min(9, block[0x38] + 1)
        want(p.put_record(bytes(block), t.read(0x03006030, 16), t.read(0x03006032, 16)) is not None,
             "S: the probe could not write his record")
        t.keys("LEFT")
        aid = F.catch_entry(t, 400)
        t.keys("none")
        want(aid is not None and aid & 0x8000, "S: LEFT made no crossing into the castle as Soma (%r)", aid)
        want(aria_in_play(t), "S: the castle is not in play for Soma")
        r["castle_as_soma"] = {"item0": t.read(BLK + 0x38, 8), "wanted": block[0x38],
                               "count": t.read(BLK + off + n, 8)}
        want(r["castle_as_soma"]["item0"] == block[0x38] and r["castle_as_soma"]["count"] == cnt,
             "S: in the castle as Soma his block is not his record's: %r", r["castle_as_soma"])
        own_trace(t, out, "station", info, S, want, r)
    finally:
        t.close()


def v1_session(img_v2, img_v1, info, out, want, S, res):
    """A version 1 chip (the same options without --one-pool) Continued on the --one-pool image."""
    r = res
    p = Play(img_v1, out, "tmp-v1-make")
    t = p.t
    try:
        aid = p.new(soma=False)
        want(aid is not None and p.fusion_lit(), "V: New as Samus on the version 1 image (%r)", aid)
        save(t, want, "V-save-v1")
        chip = bytes(t.sram())
    finally:
        t.close()
    S1 = savelayout.load()
    row = S1.shared_row(0, False)
    r["v1_block"] = bool(S1.unpack_shared(chip[row:row + S1.sb_used]))
    want(r["v1_block"], "V: the version 1 image left no version 1 block")
    t = T.Tracer(img_v2, os.path.join(out, "tmp-v1-continue"))
    try:
        t.sram_load(chip)
        t.cmd("reset")
        t.clear_trace()
        power_continue(t, want, "V-continue", 0)
        lit = False
        for _ in range(600):
            t.run(1)
            if t.read(F.F_MODE, 16) == 1 and F.frame_class(t.pixels())[0] != "black":
                lit = True
                break
        want(lit, "V: Continue of the version 1 chip did not reach the station")
        t.run(30)
        r["hero"] = t.read(0x03006000, 8)
        want(r["hero"] == 0, "V: not Samus after Continue of the version 1 chip")
        ok, box = F.probe(t, CMD_HERO_STATE)
        hs = int.from_bytes(bytes(box[4:8]), "little")
        r["hero_state_after_continue"] = "0x%08X" % hs
        want(ok and hs >> 24 == 0xFF and hs & 0xFF == 0,
             "V: after Continue the kernel reads a block (state %s), wanted none and Samus", r["hero_state_after_continue"])
        ok, box = F.probe(t, CMD_HERO_ACTIVE, V.SAMUS)      # the first hero write (as an exit's or a save's would be)
        want(ok and box[4] == 1, "V: the first hero write after Continue failed")
        save(t, want, "V-save-v2")
        chip = t.sram()
        blk = S.unpack_shared(chip[S.shared_row(0, False):S.shared_row(0, False) + S.sb_used])
        r["v2_block_after_save"] = bool(blk)
        want(blk and blk["active"] == 0, "V: after the first hero write and a save there is no version 2 block")
        own_trace(t, out, "v1", info, S, want, r)
    finally:
        t.close()


def foreign_station(check="foreign-station"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defs = mutation()
    img, info = image(check + ("-mut-" + mut if mut else ""), out, defines=defs)
    res, problems = {"mutation": mut or None, "base": BASE}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    rom = open(img, "rb").read()
    idx = SOP.minor_index(rom)
    seed = SP.load(STATION_SEED)
    row = [k for k, s in enumerate(seed["spots"])
           if (s["area"], s["room"], s.get("x"), s.get("y")) == (SOP.AREA, SOP.ROOM, SOP.BX, SOP.BY)]
    aria = SP.aria_rom()
    things = SP.resolve_gets(seed, aria)[row[0]] if row else []
    want(idx is not None and len(things) == 1 and things[0][0] in SOP.KIND_OFF,
         "the spot (minor index %r) or its seed row %r is not one item, weapon or armour", idx, things)
    if problems:
        res["problems"] = problems
        return False, res
    kind, n = things[0]
    nm = SP.names(aria)[kind][n]
    res["spot"] = {"minor_index": idx, "gets": [kind, nm]}
    S = savelayout.load(one_pool=True)
    station_session(img, info, out, want, S, idx, (kind, n), [nm], res.setdefault("S", {}))
    img1, _ = image(check + "-v1", out, one_pool=False)
    v1_session(img, img1, info, out, want, S, res.setdefault("V", {}))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


# ---------------------------------------------------------------- foreign-castle

def ours_in(t, delta, ours):
    return {e["flag"]: e for e in SPK.pool(t, delta, ours) if e["upd"] == "ours" and not e["gone"]}


def take_onto_him(t, delta, ours, flag, frames=40, shot=None):
    """The item of ours with that flag moved onto him (both are positions on the screen) until it is taken; a
    picture of it beside him first (shot), drawn on his screen."""
    if shot:
        mine = ours_in(t, delta, ours)
        if flag in mine:
            a = SPK.P0 + mine[flag]["slot"] * SPK.SLOT
            t.write(a + 0x42, 16, (t.read(SPK.P0 + 0x42, 16) + 24) & 0xFFFF)
            t.write(a + 0x46, 16, (t.read(SPK.P0 + 0x46, 16) - 8) & 0xFFFF)
            t.run(3)
            t.shot(shot)
    for _ in range(frames):
        mine = ours_in(t, delta, ours)
        if flag not in mine:
            return True
        a = SPK.P0 + mine[flag]["slot"] * SPK.SLOT
        t.write(a + 0x42, 16, t.read(SPK.P0 + 0x42, 16))
        t.write(a + 0x46, 16, (t.read(SPK.P0 + 0x46, 16) - 8) & 0xFFFF)
        t.run(1)
    return flag not in ours_in(t, delta, ours)


def to_room(t, sector, room, x, y):
    for _ in range(3):
        aria_room_request(t, sector, room, x, y)
        t.run(30)
        for _ in range(200):
            t.run(2)
            if a_room(t) == (sector, room):
                break
        t.run(40)
        if a_room(t) == (sector, room):
            return True
    return False


def castle_session(img, info, out, want, S, ours, res):
    p = Play(img, out, "tmp-castle")
    t = p.t
    r = res
    delta = layout.load().aria_delta
    rom = open(img, "rb").read()
    try:
        aid = p.new(soma=True)
        want(aid is not None and aria_in_play(t), "C: New as Soma did not reach the castle (%r)", aid)
        want(to_room(t, 0, 5, 215, 300), "C: 00-05 was not entered")
        t.run(10)
        mine = ours_in(t, delta, ours)
        r["ours_in_0005"] = sorted(mine)
        want(17 in mine and 64 in mine, "C: 00-05's table spots are not Fusion items for him: %r", sorted(mine))
        pal = bytes(t.mem(OBJ_PAL + 2 * 32, 64))
        want_pal = rom[SAP.COMMON_SPRITES_PAL + 32 - 0x08000000:SAP.COMMON_SPRITES_PAL + 96 - 0x08000000]
        r["rows_2_3"] = pal == want_pal
        want(pal == want_pal, "C: rows 2 and 3 do not hold Fusion's common OBJ rows 3 and 4 while his items are on screen")
        t.shot(os.path.join(out, "C-0005.png"))
        blk0 = bytes(t.mem(BLK, 0x190))
        boxes = {}
        for flag in (17, 64):
            want(take_onto_him(t, delta, ours, flag, shot=os.path.join(out, "C-item-%d.png" % flag)),
                 "C: the item with flag %d was not taken", flag)
            t.run(2)
            boxes[flag] = t.read(PKA + 0x2E, 16)
            want(SPK.flag_set(t, flag), "C: Aria's flag %d not set", flag)
            if flag == 17:                   # batch 16: her Missile Tank's two-line box (src/aria/fmsg.c) holds
                t.run(30)                    # him until A (castle-messages judges it)
                t.keys("A")
                t.run(2)
                t.keys("none")
                t.run(6)
        t.shot(os.path.join(out, "C-taken.png"))
        r["boxes"] = {k: "0x%04X" % v for k, v in boxes.items()}
        want(boxes.get(17) == 0xF000 + U_MISSILE_TANK and boxes.get(64) == 0x7F00 + 32 + U_METROID,
             "C: the boxes asked %r (her Missile Tank's two-line box 0xF018, batch 16; the Metroid's 0x7F3C)",
             r["boxes"])
        blk1 = bytes(t.mem(BLK, 0x190))
        diff = [i for i in range(0x190) if blk0[i] != blk1[i] and i not in range(0x1E, 0x22)]
        r["block_changed"] = diff
        want(not [i for i in diff if 0x38 <= i < 0x13C], "C: his inventory changed: %r", diff)
        v, fr = foreign(S, t.sram())
        r["foreign_live"] = fr and fr.hex()
        want(v and fr[FR_MISSILE_TANKS] == 1 and fr[FR_METROIDS] == 1, "C: the live foreign record %r",
             r["foreign_live"])
        r["pk"] = bytes(t.mem(PKA + 0x28, 8)).hex()
        # a save, a death, Continue in the castle
        save(t, want, "C-save")
        v, fr = foreign(S, t.sram(), live=False)
        want(v and fr[FR_MISSILE_TANKS] == 1 and fr[FR_METROIDS] == 1, "C: the committed foreign record %r",
             fr and fr.hex())
        death_continue(t, want, "C-death", 1)
        want(aria_in_play(t), "C: the castle is not in play after the death")
        t.run(20)
        mine = ours_in(t, delta, ours)
        want(a_room(t) == (0, 5) and 17 not in mine and 64 not in mine,
             "C: after the death in %r the taken items are back: %r", a_room(t), sorted(mine))
        v, fr = foreign(S, t.sram())
        want(v and fr[FR_MISSILE_TANKS] == 1 and fr[FR_METROIDS] == 1, "C: after the death the record %r",
             fr and fr.hex())
        power_continue(t, want, "C-power", 1)
        want(aria_in_play(t), "C: the castle is not in play after Continue")
        v, fr = foreign(S, t.sram())
        want(v and fr[FR_MISSILE_TANKS] == 1 and fr[FR_METROIDS] == 1, "C: after Continue the record %r",
             fr and fr.hex())
        # the crossing to the station: the Metroid is the station's at once
        want(to_room(t, 3, 23, 200, 111), "C: 03-23 was not entered")
        aid = hold_right_until_crossing(t)
        want(aid is not None and not aid & 0x8000, "C: RIGHT through 03-23 made no crossing (%r)", aid)
        want(p.fusion_lit(), "C: the station is not in play")
        want(t.read(0x03006000, 8) == 1, "C: not Soma on the station")
        m = t.read(PERM + 3, 8)
        v, fr = foreign(S, t.sram())
        r["station"] = {"metroids": m, "foreign": fr and fr.hex()}
        want(m == 1 and v and fr[FR_METROIDS] == 0 and fr[FR_N_DRAIN_METROID] == 1 and fr[FR_MISSILE_TANKS] == 1,
             "C: on the station as Soma: %r", r["station"])
        eq_before = bytes(t.mem(G_EQ, 16))
        save(t, want, "C-save-station")
        death_continue(t, want, "C-death-station", 0)
        want(p.fusion_lit(), "C: the station is not in play after the death")
        r["metroids_after_death"] = t.read(PERM + 3, 8)
        want(r["metroids_after_death"] == 1, "C: MARS's Metroid count after the death %d", r["metroids_after_death"])
        # a swap as the kernel sees one: Samus active, a hand-over to the tube room
        ok, box = F.probe(t, CMD_HERO_ACTIVE, V.SAMUS)
        want(ok and box[4] == 1, "C: the probe could not make Samus active")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "C: no arrival as Samus (%r)", aid)
        inc_p = struct.unpack_from("<I", rom, SAP.TANK_INCREMENTS_PTR - 0x08000000)[0] - 0x08000000
        inc = struct.unpack_from("<h", rom, inc_p)[0]
        eq = bytes(t.mem(G_EQ, 16))
        mis0, mis1 = struct.unpack_from("<HH", eq_before, 4), struct.unpack_from("<HH", eq, 4)
        v, fr = foreign(S, t.sram())
        r["samus"] = {"switch": t.read(0x03006000, 8), "missiles_before": mis0, "missiles": mis1, "increment": inc,
                      "foreign": fr and fr.hex(), "metroids": t.read(PERM + 3, 8)}
        want(r["samus"]["switch"] == 0 and mis1 == (mis0[0] + inc, mis0[1] + inc),
             "C: Samus's missiles %r -> %r, wanted +%d", mis0, mis1, inc)
        want(v and fr[FR_MISSILE_TANKS] == 0 and fr[FR_N_DRAIN_SAMUS_F] == 1,
             "C: her part of the foreign record after her arrival %r", r["samus"]["foreign"])
        own_trace(t, out, "castle", info, S, want, r)
    finally:
        t.close()


def foreign_castle(check="foreign-castle"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defs = mutation()
    img, info = image(check + ("-mut-" + mut if mut else ""), out, defines=defs)
    res, problems = {"mutation": mut or None, "base": BASE}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    elf = os.path.join(C.projconfig.ROOT, info["units"]["samus"]["elf"])
    ours = SPK._symbol(elf, "sm_pk_update")
    S = savelayout.load(one_pool=True)
    castle_session(img, info, out, want, S, ours, res.setdefault("C", {}))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"foreign-station": foreign_station, "foreign-castle": foreign_castle}
