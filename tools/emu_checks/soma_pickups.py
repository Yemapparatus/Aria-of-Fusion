"""The Soma mode's pickups (docs/design/m8-soma-pickups.md; src/soma/pickups.c): a station tank spot taken by Soma
gives the seed's thing into his record and nothing to Samus; the same spot taken by Samus gives Fusion's (MARS's) item.

soma-pickups   bare MARS base (the playtest image's), front end with the hero question, the hero units, the test unit
               hero-probe and --soma-pickups seeds/soma-pickups.json. Two tracer sessions on a blank chip, under a
               minute together:
  soma   New with SOMA; his record written from Aria's own player block (HP 100, MP 10); hand-over to Sector 4's
         tube room (arrival s4-s5-tube-s4, Sector 4 room 23, which holds a Power Bomb Tank spot at block 57, 19:
         MARS's own minor-location table, read from the image); lane P's RAM (IWRAM 0x03006400-0x0300647F) zero at
         the arrival; his position written beside the tank (the room is out of his reach on foot from the tube).
         Then: MARS's own touch and message box run (the time stop, the jingle); his record gets the seed's thing for
         that spot (resolved here from the seed and Aria's string table in the image), on the chip as well, and
         nothing else of it changes; Samus's gEquipment and PermanentUpgrades are as before the touch; the message
         box's first page is his thing's name and Aria's description (round 4: tools/soma_pickups.py box_pages, from
         Aria's strings and Fusion's widths; decoded from the unit's text and its replaced lines counted; a picture
         of the box, S-1-box.png); MARS's collected bit of the spot is
         set when the box has closed (the spot is gone for both heroes). Then the probe's hand-over (it writes no
         record) to Sector 1's west tube room: his record read there from the kernel holds the thing; and LEFT
         through that room's crossing, a real exit: the record on the chip after it still holds the thing (the
         exit's store reads the record back from the kernel first); the chip's write trace is clean.
  samus  New with SAMUS (the station), the probe's hand-over to the same room, her position written beside the tank:
         her maximum power bombs go up by MARS's own figure (TankIncrements, read from the image), the unit gives
         him nothing (lane P's counters stay 0) and the index used is the block's own (on the bare MARS base MARS's
         slot lookup names an empty slot there, m8-soma-pickups.md), and MARS's collected bit is set.

  bare   (P3, m8-soma-pickups.md 12.5) the same as samus on the same options without --soma-pickups, as every other
         bare-MARS image is built: her power bombs go up by MARS's figure and the collected bit is set (the Fusion
         unit's tank_index.c gives the touched block's own index there; before it MARS's slot lookup named an empty
         slot and the game stood in the time stop).

Mutations (SOMA_PICKUPS_MUTATE, each a build define), each must make the check fail:
  samus   his spot gives MARS's item, as before the piece (SOMA_MUT_PK_SAMUS).
  slot    MARS's own slot index is used, as before the piece (SOMA_MUT_PK_SLOT; also turns off tank_index.c).
  bare    the Fusion unit's fix off (FUSION_MUT_TANK_SLOT): the bare session fails (P3).
"""
import json
import os
import struct

from . import _common as C
from . import frontend_common as F
from . import soma_visitor as V
from .soma_life import Play, F_X, F_Y, G_EQ

import crossings  # noqa: E402
import layout  # noqa: E402
import savelayout  # noqa: E402
import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"samus": "SOMA_MUT_PK_SAMUS", "slot": "SOMA_MUT_PK_SLOT", "bare": "FUSION_MUT_TANK_SLOT"}
ARRIVAL = "fusion:s4-s5-tube-s4"
AREA, ROOM, BX, BY = 4, 23, 57, 19      # the seed's tank spot in that room
PK = 0x03006400                         # pickups.c struct Pk, lane P's reserve to 0x0300647F
REC = 0x0203E800                        # hero.c's record buffer; Aria's player block from +0x10
SH = 0x03006120                         # hero.c SomaHero: +2 recValid
PERM = 0x0300003B                       # MARS PermanentUpgrades
TANKS_COLLECTED = 0x02037200            # MARS TanksCollected (inc/structs.inc)
LAST_TANK = 0x03004FA4                  # MARS LastTankCollected: u16 clip value, u8 x, u8 y while a box is up
TANK_INCREMENTS_PTR = 0x087FF00C        # MARS ReservedPatcherAddrs: TankIncrementsPointer (samus_pickups.py)
TUBE_ROOM = 0x0001                      # arrival id 1: s1-west-tube (soma-exp's), whose LEFT is a crossing
KIND_OFF = {"item": 0x38, "weapon": 0x58, "armor": 0x93}
SEED = "seeds/soma-pickups.json"


TX = 0x0201AE80                         # pickups.c's box text since round 4 (m8-soma-pickups.md 23): the page shown


HT = 0x03006520                         # pickups.c struct Ht (round 5): +0 cans, +1 pending, +2 by, +3 caa, +4 takes,
                                        # +5 refused, +6 fromHit, +7 lastBy, +8 tests, +A boxes, +C lastCaa, +D seqHit,
                                        # +E small, +F rows


def strike(t, bx, by, on=3, swing=True):
    """Round 5 (m8-soma-pickups.md 32; the lead: canisters break by a hit, not by touch): Soma on the canister's spot
    for `on` frames (his touch must not take it; the unit counts it refused once Fusion's map has his tile there),
    then a block beside it where he has room (left, else right), facing it, and B (his swing). Returns {"touched":
    taken while he stood on it, "refused": the unit's refused touches then, "from": the side he swung from}."""
    from . import soma_quarantine_bay as Q
    r0, g0 = t.read(HT + 5, 8), t.read(PK + 1, 8)
    touched = False
    for _ in range(on):
        t.write(F_X, 16, bx * 64 + 32)
        t.write(F_Y, 16, (by + 1) * 64 - 1)
        t.run(1)
        touched = touched or t.read(PK + 1, 8) != g0     # struct Pk +1: spots taken (LastTankCollected can keep a
                                                         # water clip value after a canister under water)
    out = {"touched": touched, "refused": (t.read(HT + 5, 8) - r0) & 0xFF, "ht": bytes(t.mem(HT, 16)).hex()}
    if swing and not touched:
        side = next((d for d in (-1, 1) if Q.block(t, 0x18, bx + d, by) == 0 and Q.block(t, 0x18, bx + d, by - 1) == 0),
                    0)
        out["from"] = side
        for k in ("RIGHT" if side < 0 else "LEFT", "none"):
            t.write(F_X, 16, (bx + side) * 64 + 32)
            t.write(F_Y, 16, (by + 1) * 64 - 1)
            t.keys(k if side else "none")
            t.run(1)
        t.write(F_X, 16, (bx + side) * 64 + 32)
        t.keys("B")
        t.run(2)
        t.keys("none")
    return out


def box_text(t):
    """The box's page on show (pickups.c TX, Fusion's character codes), decoded into its two lines."""
    b = bytes(t.mem(TX, 252))
    return decode([int.from_bytes(b[2 * i:2 * i + 2], "little") for i in range(126)])


def box_model(things, fusion=None):
    """The box's pages as the unit should lay them out for these things (tools/soma_pickups.py box_pages: Aria's names
    and descriptions, Fusion's glyph widths from the bare MARS base unless given)."""
    import fusion_base
    return SP.box_pages(SP.aria_rom(), SP.char_widths(fusion or fusion_base.rom("mars")), list(things))


def decode(words):
    """The unit's text (Fusion's character codes) as two lines."""
    out, line = [], ""
    for w in words:
        if w == 0xFF00:
            break
        if w == 0xFE00:
            out.append(line)
            line = ""
        elif w >> 8 == 0x80:
            continue
        elif 0x40 <= w < 0x60:
            line += chr(w - 0x20)
        elif 0x81 <= w <= 0x9A:
            line += chr(w - 0x40)
        elif 0xC1 <= w <= 0xDA:
            line += chr(w - 0x60)
    out.append(line)
    return out


def minor_index(rom):
    p = struct.unpack_from("<I", rom, SP.MINOR_LOCATIONS_PTR - 0x08000000)[0] - 0x08000000
    for i in range(256):
        e = rom[p + 16 * i:p + 16 * i + 16]
        if (e[0], e[1], e[3], e[4]) == (AREA, ROOM, BX, BY):
            return i
    return None


def to_tank(t):
    """His (or her) position written to stand in the tank's block, feet at its bottom edge, then a few frames."""
    for _ in range(3):
        t.write(F_X, 16, BX * 64 + 32)
        t.write(F_Y, 16, (BY + 1) * 64 - 1)
        t.run(1)


def wait_box(t, res, key, shot=None):
    """Frames until the tank's touch (LastTankCollected set), then until the box is gone (cleared again), pressing A
    now and then as a player would."""
    touched = closed = None
    for f in range(900):
        lt = t.read(LAST_TANK, 16)
        if touched is None and lt:
            touched = f
        if touched is not None and not lt and f > touched:
            closed = f
            break
        if shot and touched is not None and f == touched + 40:
            t.shot(shot)
            res[key + "_text"] = box_text(t)            # the first page (round 4: Aria's description, pages)
        t.keys("A" if touched is not None and f % 40 == 20 else "none")
        t.run(1)
    t.keys("none")
    res[key] = {"touched_at": touched, "closed_at": closed}
    return touched, closed


def soma_session(img, info, out, want, S, seed_thing, idx, names):
    p = Play(img, out, "tmp-soma")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(bytes(block), 100, 10) is not None, "the probe could not write his record")
        model = crossings.resolve(crossings.load(), layout.load())
        aid = p.exit_to(crossings.parse_arrival(ARRIVAL, model))
        want(aid is not None and p.fusion_lit(), "no arrival in Sector 4's tube room (%r)", aid)
        want(t.read(SH + 2, 8) == 1, "his record was not valid at the arrival")
        r["room"] = (t.read(0x0300002C, 8), t.read(0x0300002D, 8))
        want(r["room"] == (AREA, ROOM), "not in Sector 4 room 23: %r", r["room"])
        pk0 = bytes(t.mem(PK, 0x80))
        want(not any(pk0), "lane P's RAM is not zero at the arrival: %s", pk0.hex())
        rec0 = bytes(t.mem(REC, 0x200))
        eq0, perm0 = bytes(t.mem(G_EQ, 16)), bytes(t.mem(PERM, 4))
        t.shot(os.path.join(out, "S-0-arrival.png"))
        to_tank(t)
        touched, closed = wait_box(t, r, "box", os.path.join(out, "S-1-box.png"))
        want(touched is not None, "no tank touch (LastTankCollected never set)")
        t.run(2)
        rec1 = bytes(t.mem(REC, 0x200))
        eq1, perm1 = bytes(t.mem(G_EQ, 16)), bytes(t.mem(PERM, 4))
        pk = bytes(t.mem(PK, 0x80))
        r["pk"] = {"pending": pk[0], "given": pk[1], "last_idx": pk[2], "last_n": pk[3], "renders": pk[4],
                   "fallbacks": pk[5]}
        r["text"] = r.get("box_text")
        kind, n = seed_thing
        off = 0x10 + KIND_OFF[kind] + n
        diff = [i for i in range(0x10, 0x200) if rec0[i] != rec1[i] and i not in range(0x10 + 0x1E, 0x10 + 0x22)]
        r["record_changed"] = ["+0x%X: %d -> %d" % (i - 0x10, rec0[i], rec1[i]) for i in diff]
        want(r["pk"]["given"] == 1 and r["pk"]["last_idx"] == idx and r["pk"]["last_n"] == 1,
             "the unit did not give his thing for minor location %d: %r", idx, r["pk"])
        want(diff == [off] and rec1[off] == rec0[off] + 1,
             "his record: wanted +0x%X (%s %s) up by one, changed %r", off - 0x10, kind, names[0], r["record_changed"])
        r["samus_kit"] = {"before": eq0.hex() + "/" + perm0.hex(), "after": eq1.hex() + "/" + perm1.hex()}
        want(eq0[2:] == eq1[2:] and perm0 == perm1, "Samus's kit changed: %r", r["samus_kit"])
        want(r["text"][:2] == names and r["pk"]["renders"] >= 2 and r["pk"]["pending"] == 0,
             "the box's text %r (renders %d, pending %d); wanted %r", r["text"], r["pk"]["renders"],
             r["pk"]["pending"], names)
        bit = t.read(TANKS_COLLECTED + idx // 8, 8) >> (idx % 8) & 1
        r["collected_bit"] = bit
        want(closed is not None and bit == 1, "MARS's collected bit of spot %d not set after the box (%r)", idx, r["box"])
        chip = bytes(t.sram())
        row = S.shared_row(0, True)
        blk = S.unpack_shared(chip[row:row + S.sb_used])
        mrec = blk and bytes(blk["records"]["soma"])
        r["chip_count"] = mrec and mrec[off]
        want(blk and blk["valid"]["soma"] and mrec[off] == rec0[off] + 1,
             "his record on the chip: %s %d, wanted %d", kind, r["chip_count"] if mrec else -1, rec0[off] + 1)
        want(not any(pk[0x10 + 2 * 56:]), "lane P's RAM past the text was written")
        # a hand-over that writes no record (the probe's, NO_HERO) to Sector 1's west tube room: his record there is
        # read back from the kernel; then the real exit, LEFT through that room's crossing (soma-exp's)
        aid1 = p.exit_to(TUBE_ROOM)
        want(aid1 == TUBE_ROOM and p.fusion_lit(), "no arrival in Sector 1's tube room (%r)", aid1)
        r["count_at_next_arrival"] = t.read(REC + off, 8)
        want(t.read(SH + 2, 8) == 1 and r["count_at_next_arrival"] == rec0[off] + 1,
             "his record at the next arrival: %s %d, wanted %d", kind, r["count_at_next_arrival"], rec0[off] + 1)
        t.keys("LEFT")
        aid2 = F.catch_entry(t, 400)
        t.keys("none")
        want(aid2 is not None and aid2 & 0x8000, "LEFT made no crossing (%r)", aid2)
        chip = bytes(t.sram())
        blk = S.unpack_shared(chip[row:row + S.sb_used])
        mrec = blk and bytes(blk["records"]["soma"])
        r["chip_count_after_exit"] = mrec and mrec[off]
        want(blk and blk["valid"]["soma"] and mrec[off] == rec0[off] + 1,
             "his record on the chip after the exit: %s %r, wanted %d", kind, r["chip_count_after_exit"], rec0[off] + 1)
        path = os.path.join(out, "trace-soma.csv")
        t.save_trace(path)
        own = T.classify(T.read_trace(path), T.writers(info), S, reads=t.reads())
        r["save_chip"] = {k: own.get(k) for k in ("stores", "violations", "ok")}
        want(own.get("ok"), "save-chip ownership: %r", r["save_chip"])
    finally:
        t.close()
    return r


def samus_session(img, out, want, idx, increment, pickups=True):
    p = Play(img, out, "tmp-samus" if pickups else "tmp-bare")
    t = p.t
    r = {}
    try:
        aid = p.new(soma=False)
        want(aid is not None and p.fusion_lit(), "New as Samus did not reach the station (%r)", aid)
        model = crossings.resolve(crossings.load(), layout.load())
        aid = p.exit_to(crossings.parse_arrival(ARRIVAL, model))
        want(aid is not None and p.fusion_lit(), "no arrival in Sector 4's tube room (%r)", aid)
        r["room"] = (t.read(0x0300002C, 8), t.read(0x0300002D, 8))
        want(r["room"] == (AREA, ROOM) and t.read(0x03006000, 8) == 0, "not Samus in Sector 4 room 23: %r", r["room"])
        eq0 = bytes(t.mem(G_EQ, 16))
        to_tank(t)
        touched, closed = wait_box(t, r, "box")
        want(touched is not None, "no tank touch (LastTankCollected never set)")
        t.run(2)
        eq1 = bytes(t.mem(G_EQ, 16))
        r["max_power_bombs"] = (eq0[9], eq1[9])
        want(eq1[9] == eq0[9] + increment, "her maximum power bombs %r; MARS's figure +%d", r["max_power_bombs"],
             increment)
        pk = bytes(t.mem(PK, 0x80))
        r["pk"] = pk[:8].hex()
        want(not pickups or (pk[0] == 0 and pk[1] == 0 and pk[7] == idx and not any(pk[8:])),
             "lane P's RAM while Samus played: %s (wanted nothing given, the spot's index %d)", pk[:8].hex(), idx)
        bit = t.read(TANKS_COLLECTED + idx // 8, 8) >> (idx % 8) & 1
        want(closed is not None and bit == 1, "MARS's collected bit not set for her (%r)", r["box"])
    finally:
        t.close()
    return r


def soma_pickups(check="soma-pickups", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_PICKUPS_MUTATE", "")
    name = check + ("-mut-" + mut if mut else "")
    img, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                test_hooks="hero-probe", soma_pickups=SEED,
                                defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    rom = open(img, "rb").read()
    idx = minor_index(rom)
    seed = SP.load(SEED)
    row = [k for k, s in enumerate(seed["spots"]) if (s["area"], s["room"], s.get("x"), s.get("y")) == (AREA, ROOM, BX, BY)]
    aria = SP.aria_rom()
    things = SP.resolve_gets(seed, aria)[row[0]] if row else []
    want(idx is not None and len(things) == 1 and things[0][0] in KIND_OFF,
         "the spot (minor index %r) or its seed row %r is not one item, weapon or armour", idx, things)
    if problems:
        res["problems"] = problems
        return False, res
    kind, n = things[0]
    nm = SP.names(aria)[kind][n]                                      # Aria's name (the user's Aria ROM)
    names = box_model([(kind, n)], rom)[0]                            # round 4: the name, its description
    res["spot"] = {"minor_index": idx, "gets": [kind, nm]}
    inc_p = struct.unpack_from("<I", rom, TANK_INCREMENTS_PTR - 0x08000000)[0] - 0x08000000
    increment = struct.unpack_from("<h", rom, inc_p + 2 * 2)[0]       # (Tank_PowerBombs - 1) x 2: MARS's enum, 3
    res["power_bomb_increment"] = increment
    res["soma"] = soma_session(img, info, out, want, savelayout.load(), (kind, n), idx, names)
    res["samus"] = samus_session(img, out, want, idx, increment)
    # P3 (m8-soma-pickups.md 12.5): the same image without --soma-pickups (every other bare-MARS image): Samus's tank
    # gives its own spot's item there too (src/fusion/tank_index.c), no freeze in the time stop.
    bare, _ = C.build_variant(name + "-bare", units="all", front_end=True, hero_screen=True, hero_units=True,
                              test_hooks="hero-probe",
                              defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None, **C.base_opts(base))
    want(minor_index(open(bare, "rb").read()) == idx, "the bare image's minor index differs")
    res["bare"] = samus_session(bare, out, want, idx, increment, pickups=False)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-pickups": soma_pickups}
