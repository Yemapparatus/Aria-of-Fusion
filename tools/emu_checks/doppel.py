"""The Doppelganger: Soma's two sets A and B, castle and station (docs/design/m10-doppelganger.md; src/aria/doppel.c,
src/soma/doppel.c). The lead, 2026-11-19: "Write our own"; a set is his souls, weapon, armour and accessory; SELECT
swaps the sets, UP+SELECT opens the map; LEFT and RIGHT on his soul page switch between A and B.

Both checks run on the demo image (`make demo`'s options: the hero question, both hero units, crossings/links-demo.json
and the demo's starts), one tracer session each on a blank chip, every frame judged by adventure_play's rules and
every chip store by the ownership rules (sram_trace.classify). doppel-castle-mars-demo and doppel-station-mars-demo are
the same on `make demo-mars`'s image (Fusion base mars-demo); they are skipped when MARS's files are absent.

doppel-castle  New as SOMA in 00-00; souls, weapons and armour written into his block.
  (walk)  Through 00-03 and 00-05 to the save room 00-36 (demo_world's route); the steps below are made 48 px left
          of its statue.
  page    START, A: Aria's SOULSET with the mark (BG0 cells (16, 0) and (18, 0): "A" in row 3, white, "B" in row 7,
          grey); RIGHT: he wears set B (empty: no weapon, no souls, no armour), the mark's rows exchanged, the page's
          ATT (BG0 digits in row 2) his figure; the red list's entry 2 equipped by Aria's own A (Aria's list),
          then on EQUIP the HAND list's entry 4 (a weapon whose graphics are not a dagger's): his figures as Aria
          computed them for B (Fb); SOULSET, LEFT: he
          wears A again, his figures those of the start (Fa).
  select  The menu closed. SELECT: the six bytes are B's, his figures Fb (Aria's own for that set, from the menu),
          and a swing (B) loads B's weapon's graphics (Aria's lastUsedWeapon 0x020131C0 equal to the weapon record's
          +0x12, read from the vanilla ROM); SELECT: A's, Fa, and a swing loads A's. UP+SELECT: Aria's map (play's sub-state 0x02000064 leaves 1), nothing swapped; B back to
          play. UP+RIGHT+SELECT: a swap, not the map.
  save    Wearing B, back to the statue, its save: the checkpoint's record of him holds B as the worn set and the record's status area (+0x1A0) the mark 0xD6, set 1, A's six bytes.
  death   SELECT (he wears A), Aria's own death: the kernel's restore puts him at the statue wearing B, the castle's
          copy (0x0203F2F0) on set 1 with A as the other set.

doppel-station  New as SOMA; souls, weapons and armour in his block; set B made by a SELECT and his worn bytes
          written (A's weapon, so that the walks swing as heroes' do; red soul 5; armour 3), a SELECT back to A; to the save room 00-36 (no save), 00-04, its left door.
  cross   On the station his record (REC 0x0203E800) holds A worn and B in its status area: the crossing kept it.
          He steps off the elevator's platform (UP on it rides).
  select  SELECT: REC wears B (status: set 1, A as the other), the unit took B's weapon (0x03006040) and red soul
          (0x03006205), and the kernel's live copy on the chip holds the swap (soma_hero_rec_commit).
  map     UP+SELECT: Fusion's map (game mode 3, the pause), nothing swapped; B back to play.
  page    START, A: his SOULSET with the mark (B worn: cell (16, 0) row 7, (18, 0) row 3); RIGHT: A worn, the mark's
          rows exchanged; B, B: the unit took A's weapon and red soul, the chip's record holds set 0.
  save    SELECT (B), the save pad of 1/1: the checkpoint's record wears B (set 1).
  back    To the elevator and up into 00-04: the castle wears B, which only the station's record says (the castle's
          own live slot left him wearing A), its copy (0x0203F2F0) on set 1 with A as the other set.
  death   SELECT (A) in the castle, Aria's own death: the kernel's restore puts him on the station's pad wearing B
          (REC set 1, the unit's weapon B's).

Mutations (DOPPEL_MUTATE=NAME):
  page    ARIA_MUT_DG_NO_PAGE      LEFT and RIGHT do nothing on the castle's soul page      fails doppel-castle page
  stats   ARIA_MUT_DG_NO_STATS     a castle swap writes the bytes only                     fails doppel-castle select
  map     ARIA_MUT_DG_SELECT_MAP   every castle SELECT opens the map                       fails doppel-castle select
  keep    ARIA_MUT_DG_NO_KEEP      the castle writes no status bytes into his record       fails doppel-castle save
  smap    SOMA_MUT_DG_SELECT_MAP   every station SELECT opens the map                      fails doppel-station select
  spage   SOMA_MUT_DG_NO_PAGE      LEFT and RIGHT do nothing on the station's soul page    fails doppel-station page
  commit  SOMA_MUT_DG_NO_COMMIT    a station swap is not written to the kernel             fails doppel-station select
  take    ARIA_MUT_DG_NO_TAKE      the castle's arrival does not take the worn set         fails doppel-station back
"""
import json
import os

from . import _common as C
from . import demo_world as W
from . import heroes_play as H
from .adventure_play import Session, soma_dies

import sram_trace as T  # noqa: E402

MUT_DEFINES = {"page": "ARIA_MUT_DG_NO_PAGE", "stats": "ARIA_MUT_DG_NO_STATS", "map": "ARIA_MUT_DG_SELECT_MAP",
               "keep": "ARIA_MUT_DG_NO_KEEP", "smap": "SOMA_MUT_DG_SELECT_MAP", "spage": "SOMA_MUT_DG_NO_PAGE",
               "commit": "SOMA_MUT_DG_NO_COMMIT", "take": "ARIA_MUT_DG_NO_TAKE"}

PB = 0x0201325C                 # Aria's player block (his worn set at +0x0C..+0x11)
DG = 0x0203F2F0                 # src/aria/doppel.c struct Dg: +0 loaded, +1 on, +2 set, +3..+8 the other set
FIG = 0x020131EE                # Aria: ATK, DEF, STR, CON, INT, LCK (s16)
LAST_WEAPON = 0x020131C0        # Aria: lastUsedWeapon, the graphics id the last swing loaded (cvaos sub_080221CC)
WEAPONS = 0x08505D3C            # vanilla Aria: the weapon records, 28 B (+0x12 the graphics id)
A_SUB = 0x02000064              # Aria: play's sub-state (gEwramData+0x60 +4; 1 in play)
MAP0 = 0x0600E000               # BG0's map in both menus (screen block 28)
REC = 0x0203E800                # the Soma unit's record buffer: +0x10 the block, +0x1A0 the status area
SDG = 0x03006798                # src/soma/doppel.c struct Dg
W_WEAPON = 0x03006040           # weapons.c: the weapon the unit swings
C_SOUL = 0x03006205             # combat.c struct Cmb +5: the red soul the unit throws
SOMA_ON = 0x03006000
F_MODE = 0x03000BDE             # Fusion's gGameMode (1 in game, 3 the map's pause)
EMPTY = [0xFF, 0, 0, 0, 0xFF, 0xFF]
MAGIC = 0xD6


def mutation():
    m = os.environ.get("DOPPEL_MUTATE", "")
    if m and m not in MUT_DEFINES:
        raise ValueError("DOPPEL_MUTATE must be one of %s" % ", ".join(MUT_DEFINES))
    return m


def image(check, mut, base=None):
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut:
        opts["defines"] = {MUT_DEFINES[mut]: 1}
    return C.build_variant(check + ("-mut-" + mut if mut else ""), units="all", front_end=True, hero_screen=True,
                           hero_units=True, links=W.LINKS, **opts)


def give(t):
    """Red souls 1, 3, 5, blue 2 and 4 (nibble byte - 1, both kinds); weapons 1, 5, 10; armour 3."""
    for g, bs in ((0xC0, (1, 3, 5)), (0xF8, (2, 4))):
        for b in bs:
            i = b - 1
            t.write(PB + g + i // 2, 8, t.read(PB + g + i // 2, 8) | (1 << (4 * (i & 1))))
    for w in (1, 5, 10):
        t.write(PB + 0x58 + w, 8, 1)
    t.write(PB + 0x93 + 3, 8, 1)


def worn(t):
    return list(t.mem(PB + 0x0C, 6))


def figs(t):
    v = [t.read(FIG + 2 * i, 16) for i in range(6)]
    return [x - 0x10000 if x & 0x8000 else x for x in v]


def dg(t):
    b = t.mem(DG, 16)
    return {"loaded": b[0], "on": b[1], "set": b[2], "other": list(b[3:9]), "swaps": b[9], "maps": b[10],
            "pages": b[11], "dropped": b[12], "fromRec": b[13]}


def mark(t, x0=16):
    """The mark's two top cells: (tile, palette row) of "A" and "B"."""
    out = []
    for k in range(2):
        e = t.read(MAP0 + 2 * (x0 + 2 * k), 16)
        out.append([e & 0x3FF, e >> 12])
    return out


def status_of(rec):
    if not rec:
        return None
    st = rec[0x1A0:0x1A8]
    return {"magic": st[0], "set": st[1], "other": list(st[2:8]), "worn": list(rec[0x10 + 0x0C:0x10 + 0x12])}


def press(p, k, n, hold=2):
    p.press(k, hold, n)


def sel(p, pad=None, n=20):
    """SELECT, alone or with the pad keys `pad` held from a few frames before."""
    if pad:
        p.keys(pad)
        p.run(3)
        p.keys(pad + "+SELECT")
    else:
        p.keys("SELECT")
    p.run(2)
    p.keys("none")
    p.run(n)


def doppel_castle(check="doppel-castle", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = mutation()
    img, info = image(check, mut, base)
    P, res = [], {"mutation": mut or None, "base": base or "vanilla"}

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    s = Session(out, "C", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    r = res["C"] = {}
    try:
        r["new"] = H.new_game(p, 1, P, "C New as Soma")
        p.aria_ctl()
        give(t)
        # the steps below are made in the save room, away from its statue (the walk there is tuned from 00-00's
        # start, and UP at the statue is its save)
        r["to_statue"] = W.soma_start_to_statue(p, P, "C")
        statue_x = W.a_x(t)
        W.castle_to_x(p, statue_x - 48)
        p.run(10)
        fa, wa = figs(t), worn(t)
        r["start"] = {"worn": wa, "figs": fa, "dg": dg(t)}
        want(r["start"]["dg"]["loaded"] == MAGIC and r["start"]["dg"]["on"] == 1 and r["start"]["dg"]["set"] == 0
             and r["start"]["dg"]["other"] == EMPTY, "start: the castle's copy is not on set A with B empty: %r",
             r["start"])

        # ---- page: Aria's SOULSET, the mark, RIGHT, set B made with Aria's own lists, LEFT
        press(p, "START", 60)
        press(p, "A", 60)
        g = r["page"] = {"mark_a": mark(t)}
        t.shot(os.path.join(out, "C-1-soulset-A.png"))
        press(p, "RIGHT", 30)
        g.update({"mark_b": mark(t), "worn_b": worn(t), "figs_b0": figs(t), "dg": dg(t),
                  "att_cells": [t.read(MAP0 + 2 * (2 * 32 + c), 16) & 0x3FF for c in range(19, 28)]})
        t.shot(os.path.join(out, "C-2-soulset-B.png"))
        want(g["mark_a"] == [[0x1F8, 3], [0x1FA, 7]], "page: the mark is not \"A\" white and \"B\" grey: %r",
             g["mark_a"])
        want(g["worn_b"] == EMPTY and g["dg"]["set"] == 1 and g["dg"]["other"] == wa
             and g["mark_b"] == [[0x1F8, 7], [0x1FA, 3]],
             "page: RIGHT did not put on the empty set B (the mark's rows exchanged): %r", g)
        att = "".join(str(c - 0x300) for c in g["att_cells"] if 0x300 <= c <= 0x309)
        want(att == str(g["figs_b0"][0]), "page: the panel's ATT %r is not his figure %d", att, g["figs_b0"][0])
        press(p, "A", 20)                           # the red list
        press(p, "DOWN", 10)
        press(p, "A", 30)                           # Aria's own equip
        press(p, "B", 60)                           # the main page
        press(p, "DOWN", 10)
        press(p, "A", 60)                           # EQUIP
        press(p, "A", 20)                           # the HAND list
        press(p, "DOWN", 10)
        press(p, "DOWN", 10)                        # entry 4: a weapon with graphics of its own (not a dagger's)
        press(p, "A", 30)
        wb, fb = worn(t), figs(t)
        g.update({"worn_made": wb, "figs_made": fb})
        t.shot(os.path.join(out, "C-3-equip-B.png"))
        press(p, "B", 60)
        press(p, "UP", 10)
        press(p, "A", 60)                           # SOULSET again
        press(p, "LEFT", 30)
        g.update({"worn_a": worn(t), "figs_a": figs(t), "dg_a": dg(t), "mark_a2": mark(t)})
        want(wb[0] not in (0xFF, wa[0]) and wb[1] not in (0, wa[1]) and g["dg_a"]["other"] == wb,
             "page: set B was not made with Aria's lists (a weapon and a red soul): %r", g)
        want(g["worn_a"] == wa and g["figs_a"] == fa and g["dg_a"]["set"] == 0 and g["mark_a2"] == g["mark_a"],
             "page: LEFT did not give back set A with its figures %r: %r", fa, g)

        # ---- select: in play, SELECT swaps with Aria's own figures; UP+SELECT is the map
        press(p, "B", 60)
        press(p, "B", 90)
        p.aria_ctl()
        rom = open(C.rom("aria"), "rb").read()

        def gfx(w):                                 # Aria's weapon record +0x12: the graphics its swing loads
            return None if w >= 59 else rom[WEAPONS - 0x08000000 + 28 * w + 0x12]

        def swing():
            press(p, "B", 40)
            return t.read(LAST_WEAPON, 8)
        sel(p)
        q = r["select"] = {"worn1": worn(t), "figs1": figs(t), "dg1": dg(t)}
        q["swing1"] = {"loaded": swing(), "want": gfx(wb[0])}
        sel(p)
        q.update({"worn2": worn(t), "figs2": figs(t), "dg2": dg(t)})
        q["swing2"] = {"loaded": swing(), "want": gfx(wa[0])}
        want(q["swing1"]["want"] != q["swing2"]["want"] and q["swing1"]["loaded"] == q["swing1"]["want"]
             and q["swing2"]["loaded"] == q["swing2"]["want"],
             "select: a swing after each swap did not load that set's weapon graphics (Aria's records): %r",
             [q["swing1"], q["swing2"]])
        want(q["worn1"] == wb and q["figs1"] == fb, "select: SELECT did not put on set B with Aria's figures %r: %r",
             fb, q)
        want(q["worn2"] == wa and q["figs2"] == fa and q["dg2"]["set"] == 0,
             "select: SELECT again did not put back set A with %r: %r", fa, q)
        sub0 = t.read(A_SUB, 8)
        sel(p, "UP", 40)
        q["map"] = {"sub_before": sub0, "sub": t.read(A_SUB, 8), "worn": worn(t), "dg": dg(t)}
        t.shot(os.path.join(out, "C-4-map.png"))
        want(sub0 == 1 and q["map"]["sub"] != 1 and q["map"]["worn"] == wa and q["map"]["dg"]["set"] == 0,
             "select: UP+SELECT was not Aria's map with nothing swapped: %r", q["map"])
        press(p, "B", 90)
        p.aria_ctl()
        sel(p, "UP+RIGHT")
        q["diag"] = {"worn": worn(t), "sub": t.read(A_SUB, 8), "dg": dg(t)}
        want(q["diag"]["worn"] == wb and q["diag"]["dg"]["set"] == 1,
             "select: UP+RIGHT+SELECT did not swap (only UP alone opens the map): %r", q["diag"])

        # ---- save: wearing B, the statue of 00-36
        press(p, "B", 30)
        p.aria_ctl()
        r["back_to_statue"] = W.castle_to_x(p, statue_x)
        W.statue(p)
        chip = t.sram()
        r["save"] = sv = {"record": status_of(H.record(chip, 1)[2]), "worn": worn(t), "dg": dg(t)}
        t.shot(os.path.join(out, "C-5-statue.png"))
        want(sv["record"] == {"magic": MAGIC, "set": 1, "other": wa, "worn": wb},
             "save: the statue's record does not hold B worn and A in its status area: %r (A %r, B %r)", sv, wa, wb)

        # ---- death: wearing A, Aria's death; the restore brings back the statue's B
        sel(p)
        r["before_death"] = {"worn": worn(t), "dg": dg(t)}
        r["death"] = soma_dies(p, "C death", P, dst="aria")
        p.aria_ctl()
        p.run(20)
        r["after_death"] = ad = {"worn": worn(t), "dg": dg(t), "room": list(t.mem(0x0200009E, 2))}
        t.shot(os.path.join(out, "C-6-after-death.png"))
        want(r["before_death"]["worn"] == wa, "death: SELECT before the death did not put on A: %r", r["before_death"])
        want(ad["room"] == [0, 36] and ad["worn"] == wb and ad["dg"]["set"] == 1 and ad["dg"]["other"] == wa,
             "death: the restore did not give him the statue's sets (B worn, A the other): %r", ad)
    finally:
        r["session"] = s.close()
    r["session"].pop("events", None)
    r["session"].pop("final", None)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def rec_worn(t):
    return list(t.mem(REC + 0x10 + 0x0C, 6))


def rec_status(t):
    b = t.mem(REC + 0x1A0, 8)
    return {"magic": b[0], "set": b[1], "other": list(b[2:8])}


def doppel_station(check="doppel-station", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = mutation()
    img, info = image(check, mut, base)
    P, res = [], {"mutation": mut or None, "base": base or "vanilla"}

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    r = res["S"] = {}
    try:
        r["new"] = H.new_game(p, 1, P, "S New as Soma")
        p.aria_ctl()
        give(t)
        p.run(10)
        wa = worn(t)
        sel(p)                                      # set B (empty), then its weapon and red soul: A's weapon, so
        t.write(PB + 0x0C, 8, wa[0])                # that the walks (which open hatches with his swing) are as
        t.write(PB + 0x0D, 8, 5)                    # heroes' are; red soul 5, not A's
        t.write(PB + 0x10, 8, 3)                    # and armour 3
        p.run(2)
        wb = worn(t)
        sel(p)                                      # A again; B is the castle's other set
        r["setup"] = {"a": wa, "b": wb, "dg": dg(t)}
        want(r["setup"]["dg"]["set"] == 0 and r["setup"]["dg"]["other"] == wb and worn(t) == wa,
             "setup: the castle's sets are not A worn and B the other: %r", r["setup"])
        r["to_statue"] = W.soma_start_to_statue(p, P, "S")
        r["to_0004"] = W.soma_statue_to_0004(p, P, "S")
        r["x1"] = W.door_to_station(p, P, "S 00-04 -> elevator")
        p.fusion_playing()
        p.run(20)

        # ---- cross: his record on the station
        c = r["cross"] = {"on": t.read(SOMA_ON, 8), "worn": rec_worn(t), "status": rec_status(t)}
        want(c["on"] == 1 and c["worn"] == wa and c["status"] == {"magic": MAGIC, "set": 0, "other": wb},
             "cross: the station's record does not hold A worn and B in its status area: %r", c)
        p.press("RIGHT", 2, 10)                     # off the elevator's platform (UP on it rides)
        W.hold(p, "RIGHT", W.f_x(p, ">=", 900), 120)
        p.run(10)

        # ---- select
        sel(p)
        q = r["select"] = {"worn": rec_worn(t), "status": rec_status(t), "weapon": t.read(W_WEAPON, 8),
                           "red": t.read(C_SOUL, 8), "chip": status_of(H.record(t.sram(), 1)[2]),
                           "dg": list(t.mem(SDG, 8))}
        t.shot(os.path.join(out, "S-1-select-B.png"))
        want(q["worn"] == wb and q["status"] == {"magic": MAGIC, "set": 1, "other": wa}
             and q["weapon"] == wb[0] and q["red"] == wb[1],
             "select: SELECT on the station did not put on B (his record and the unit's weapon and soul): %r", q)
        want(q["chip"] == {"magic": MAGIC, "set": 1, "other": wa, "worn": wb},
             "select: the kernel's copy of his record does not hold the swap: %r", q["chip"])

        # ---- map: UP+SELECT is Fusion's map
        modes = []
        p.keys("UP")
        p.run(3)
        p.keys("UP+SELECT")
        p.run(2)
        p.keys("none")
        for _ in range(60):
            modes.append(p.run(1)[0]["f_mode"])
        m = r["map"] = {"modes": sorted(set(modes)), "worn": rec_worn(t), "status": rec_status(t)}
        t.shot(os.path.join(out, "S-2-map.png"))
        want(3 in m["modes"] and m["worn"] == wb and m["status"]["set"] == 1,
             "map: UP+SELECT was not Fusion's map with nothing swapped: %r", m)
        press(p, "B", 80)
        p.fusion_playing()
        p.run(10)

        # ---- page: his SOULSET, the mark, RIGHT
        press(p, "START", 40)
        press(p, "A", 40)
        g = r["page"] = {"mark_b": mark(t)}
        t.shot(os.path.join(out, "S-3-soulset-B.png"))
        press(p, "RIGHT", 20)
        g.update({"mark_a": mark(t), "worn": rec_worn(t), "status": rec_status(t)})
        t.shot(os.path.join(out, "S-4-soulset-A.png"))
        press(p, "B", 40)
        press(p, "B", 80)
        p.fusion_playing()
        p.run(10)
        g.update({"weapon": t.read(W_WEAPON, 8), "red": t.read(C_SOUL, 8),
                  "chip": status_of(H.record(t.sram(), 1)[2])})
        want(g["mark_b"] == [[0x2F8, 7], [0x2FA, 3]], "page: the mark is not \"A\" grey and \"B\" white: %r",
             g["mark_b"])
        want(g["worn"] == wa and g["status"]["set"] == 0 and g["mark_a"] == [[0x2F8, 3], [0x2FA, 7]],
             "page: RIGHT did not put on A (the mark's rows exchanged): %r", g)
        want(g["weapon"] == (wa[0] if wa[0] < 59 else 0) and g["red"] == wa[1]
             and g["chip"] == {"magic": MAGIC, "set": 0, "other": wb, "worn": wa},
             "page: after the menu the unit and the kernel's copy do not hold A: %r", g)

        # ---- save: wearing B, the pad of 1/1
        sel(p)
        W.hold(p, "LEFT", W.f_x(p, "<=", 870), 60)  # where the ride left him, to_station_save's start
        r["to_save"] = W.to_station_save(p, 1, P, "S")
        chip = t.sram()
        r["save"] = sv = {"record": status_of(H.record(chip, 1)[2])}
        t.shot(os.path.join(out, "S-5-save.png"))
        want(sv["record"] == {"magic": MAGIC, "set": 1, "other": wa, "worn": wb},
             "save: the station save's record does not hold B worn: %r", sv)
        W.after_station_save(p)

        # ---- back: up into the castle, which takes the station's sets (B worn; the castle's own slot left A worn)
        r["boarded"] = W.save_room_to_elevator(p, 1, P, "S back to the elevator")
        r["x2"] = W.elevator_to_castle(p, P, "S elevator -> 00-04")
        p.aria_ctl()
        p.run(10)
        r["back"] = b = {"worn": worn(t), "dg": dg(t)}
        t.shot(os.path.join(out, "S-6-castle.png"))
        want(b["worn"] == wb and b["dg"]["set"] == 1 and b["dg"]["other"] == wa,
             "back: the castle does not wear the station's B (A the other): %r", b)

        # ---- death: wearing A in the castle, Aria's death; the restore is the station save's B
        sel(p)
        r["before_death"] = {"worn": worn(t), "dg": dg(t)}
        r["death"] = soma_dies(p, "S death in the castle", P, dst="fusion")
        p.fusion_playing()
        p.run(30)
        r["after_death"] = ad = {"worn": rec_worn(t), "status": rec_status(t), "weapon": t.read(W_WEAPON, 8),
                                 "on": t.read(SOMA_ON, 8)}
        t.shot(os.path.join(out, "S-7-after-death.png"))
        want(r["before_death"]["worn"] == wa, "death: SELECT before the death did not put on A: %r",
             r["before_death"])
        want(ad["on"] == 1 and ad["worn"] == wb and ad["status"] == {"magic": MAGIC, "set": 1, "other": wa}
             and ad["weapon"] == wb[0], "death: the restore did not give him the station save's sets (B worn): %r",
             ad)
    finally:
        r["session"] = s.close()
    r["session"].pop("events", None)
    r["session"].pop("final", None)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"doppel-castle": doppel_castle, "doppel-station": doppel_station,
          "doppel-castle-mars-demo": lambda: doppel_castle("doppel-castle-mars-demo", "mars-demo"),
          "doppel-station-mars-demo": lambda: doppel_station("doppel-station-mars-demo", "mars-demo")}
