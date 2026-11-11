"""Either hero in either world, on exactly the images `make demo` and `make demo-mars` build (docs/design/m3-heroes.md).
Emulator only (mGBA 0.10.5, HLE BIOS, through the save-chip tracer). Every frame of every session is judged by
adventure_play's rules (no title, logo, file select or GAME OVER of either game shown; black only inside crossings),
and every chip store of every session must pass the ownership rules (sram_trace.classify).

heroes        The demo image (variant heroes-demo: units all, the front end with the hero question, both hero units,
              crossings/links-demo.json; the image `make demo` builds byte for byte: compare image_sha1).
  S (Samus)   Power-on, FILE 1, NEW, SAMUS: she stands in the station's tube room. Her energy is set to a mark (41) on
              the station; her Fusion gEquipment (0x03001310, 0x0D bytes) is read as Fusion has it. LEFT into the
              tube: a crossing into 03-23 with Samus still the hero (the Samus unit's visitor word set, her update is
              the player's) and the castle's Samus has exactly that kit (the record written by Fusion at the exit).
              In the castle her energy is set to a second mark (23); 03-23's west door, 03-20, the save room; LEFT
              out of it: a crossing back to the station, and Fusion's Samus has energy 23 (the record written by
              Aria, applied by Fusion at the arrival).
  M (Soma)    FILE 1, NEW, SOMA on a blank chip: he stands in 03-20. His HP is set to a mark (100). RIGHT into the
              save room, LEFT out: a crossing onto the station with Soma still the hero (the Soma unit's switch byte
              0x03006000 set) and his HP there 100 (Aria's record, read by the Soma unit). On the station his HP is
              set to a second mark (60); LEFT into the tube: a crossing into 03-23, Soma the hero, his HP word
              0x0201327A 60 (the Soma unit's record, applied by Aria at the arrival).
  S, second   Samus walks in again, saves at the statue as the visitor (the checkpoint's live block names Samus with
  round       her record holding her energy), the castle world changes (energy 9) and she walks out: the station has 9;
              Fusion's own death on the station: the kernel's restore puts Samus (not Soma) at the statue with the
              saved energy; Aria's soft reset reaches the screen; Continue: the same.
  M, with     Before the mark, Soma saves at the statue (the checkpoint holds his record with his healed HP). After the
  a save      round trip, Aria's death in the castle: Soma at the statue with the saved HP.
  M2          A power cycle on M's chip: Continue puts Soma at the statue with the saved HP.
heroes-mars   The same on the MARS demo image (variant heroes-demo-mars-demo; `make demo-mars`).

Not covered here (docs/design/m3-heroes.md 5): FILE 2 with the other hero, a station save (none is reachable), a death
of the visitor himself or herself (Samus dies on her own station, Soma in his own castle), hits and shots, and the
screen's file text (recorded in the summary, not judged).

Also (verifier, 2026-11-11): Aria's HUD-digit palette row (OBJ row 7) with Samus in 03-23 must equal Aria's own row with
Soma in 03-23 (session M, after his return): the vanilla game's value, not ours.

Deliberate breakage: AOF_HEROES_MUTATE=no-records builds the same image with AOF_NO_NATIVE_RECORD (each engine
unit's native record store and apply compiled out). Six assertions must then fail (results in m3-heroes.md 4).
AOF_HEROES_MUTATE=proj-pal-7 puts her beam palette back in row 7 (SAMUS_PROJ_PAL=7): the HUD-row assertion fails.
"""
import hashlib
import os

from . import _common as C
from . import aria_save as AS
from . import frontend_common as F
from .adventure_play import (DEMO_LINKS, MARS_DEMO_BASE, Session, castle_to_tube, choose, launch, samus_dies,
                             screen_files, soft_reset, soma_dies, to_statue, tube_to_castle, wait_screen, west_door)

import sram_trace as T  # noqa: E402

EQ_FUSION = 0x03001310                 # gEquipment (Fusion IWRAM)
EQ_SWAP = 0x02035800 + 0x1310          # the same in the Samus unit's swap buffer while Aria runs (outside her swap)
HOOK = 0x0203F7F0                      # aria_visitor_hook: {0x56495331, function} while Samus is Aria's hero
SOMA_SWITCH = 0x03006000               # the Soma unit's switch byte in Fusion
SOMA_HP_F = 0x03006030                 # his HP in Fusion (the Soma unit's state)
SOMA_HP_A = 0x0201327A                 # his HP in Aria's player block
A_LOCK = C.A_LOCK
SAVE_ROOM = [3, 21]
OBJ_ROW7 = 0x05000200 + 7 * 32         # OBJ palette row 7: Aria's HUD draws the HP digits with it (OAM 0-2)


def statue(p):
    """At the statue: UP, then A through Aria's own prompts (as adventure_play.statue_save, without its wait for
    Soma's control, which does not apply to Samus)."""
    t = p.t
    p.press("UP", 4, 20)
    for _ in range(12):
        p.run(30)
        if t.read(A_LOCK, 8) != 0:
            p.press("A", 4, 20)
    p.run(60)


def record(chip, hero):
    """The hero's record as the kernel's hero calls would read it for file 1 (savelayout's model), or None."""
    v = F.S.hero_view(chip, 0)
    recs = v.get("records") or {}
    r = recs.get(hero, recs.get(("samus", "soma")[hero]))
    return v.get("source"), v.get("active"), r


MUTATIONS = {"no-records": {"AOF_NO_NATIVE_RECORD": 1},
             "proj-pal-7": {"SAMUS_PROJ_PAL": 7}}     # her beam palette back in Aria's HUD-digit row (before 2026-11-11)


def _mutation():
    m = os.environ.get("AOF_HEROES_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_HEROES_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def image(base=None):
    m = _mutation()
    opts = dict(C.base_opts(base)) if base else {}
    if m:
        opts["defines"] = dict(MUTATIONS[m])
    return C.build_variant("heroes-demo" + C.base_suffix(base) + ("-mut-" + m if m else ""),
                           units="all", front_end=True, hero_screen=True, hero_units=True, links=DEMO_LINKS, **opts)


def kit(t, addr):
    return [t.read(addr + i, 8) for i in range(0x0D)]


def new_game(p, hero, P, what):
    """FILE 1, NEW, the hero (UP SAMUS, DOWN SOMA), A: run to the hero's lit start room."""
    wait_screen(p)
    choose(p, "A", "A", "UP" if hero == 0 else "DOWN")
    return launch(p, "fusion" if hero == 0 else "aria", what, P)


def heroes(base=None):
    name = "heroes" + C.base_suffix(base)
    na = C.base_unavailable(base)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation()}
    img, info = image(base)
    with open(img, "rb") as fh:
        res["image_sha1"] = hashlib.sha1(fh.read()).hexdigest()
    res["links"] = info.get("links")

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    # ---------------- S: Samus, station -> castle -> station
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    r = res["S"] = {}
    try:
        r["new"] = new_game(p, 0, P, "S New as Samus")
        r["playing"] = p.fusion_playing()
        p.run(20)
        t.write(EQ_FUSION, 16, 41)
        p.run(2)
        r["kit_station"] = kit(t, EQ_FUSION)
        t.shot(os.path.join(out, "S-1-station.png"))
        r["x1"], _ = tube_to_castle(p, "S tube -> 03-23", P)
        p.run(30)
        r["hook"] = "0x%08X" % t.read(HOOK, 32)
        r["kit_castle"] = kit(t, EQ_SWAP)
        r["room1"] = AS.facts(t)["cur_sector_room"]
        r["hud_row7"] = t.mem(OBJ_ROW7, 32).hex()     # Aria's HUD-digit row while Samus plays (judged in M below)
        t.shot(os.path.join(out, "S-2-castle.png"))
        want(t.read(HOOK, 32) == 0x56495331, "S: Samus is not the castle's hero after the crossing (hook %s)",
             r["hook"])
        want(r["kit_castle"] == r["kit_station"], "S: her castle kit %r is not her station kit %r",
             r["kit_castle"], r["kit_station"])
        t.write(EQ_SWAP, 16, 23)
        p.run(2)
        r["x2"] = west_door(p, "S 03-23 -> 03-20", P)
        r["statue"] = to_statue(p, P, "S")
        t.shot(os.path.join(out, "S-3-save-room.png"))
        r["x3"], _ = castle_to_tube(p, "LEFT", "S save room -> tube", P)
        p.run(20)
        r["energy_back"] = t.read(EQ_FUSION, 16)
        t.shot(os.path.join(out, "S-4-station.png"))
        want(r["energy_back"] == 23, "S: back on the station her energy is %d, not 23 (as she left the castle)",
             r["energy_back"])
        # Back in, save at the statue as Samus, change both worlds, die, soft reset, Continue.
        r["x4"], _ = tube_to_castle(p, "S tube -> 03-23 (2)", P)
        p.run(30)
        r["x5"] = west_door(p, "S 03-23 -> 03-20 (2)", P)
        to_statue(p, P, "S (2)")
        e_save = t.read(EQ_SWAP, 16)
        statue(p)
        chip = t.sram()
        src, act, rec = record(chip, 0)
        d = F.S.parse_directory(chip)[0]
        r["save"] = {"energy": e_save, "source": src, "active": act, "saves": d and d.get("saves"),
                     "record_energy": rec and int.from_bytes(rec[0x10:0x12], "little")}
        t.shot(os.path.join(out, "S-5-saved.png"))
        want(rec is not None and r["save"]["record_energy"] == e_save and act in (0, "samus"),
             "S: the statue save does not hold Samus with energy %d: %r", e_save, r["save"])
        t.write(EQ_SWAP, 16, 9)                     # the castle world changed after the save
        p.run(2)
        r["x6"], _ = castle_to_tube(p, "LEFT", "S save room -> tube (2)", P)
        p.run(20)
        r["energy_station_after_save"] = t.read(EQ_FUSION, 16)
        want(r["energy_station_after_save"] == 9, "S: her energy on the station after the save is %d, not 9",
             r["energy_station_after_save"])
        r["death"] = samus_dies(p, "S death on the station", P, dst="aria")
        p.run(60)
        r["after_death"] = {"hook": "0x%08X" % t.read(HOOK, 32), "energy": t.read(EQ_SWAP, 16),
                            "room": AS.facts(t)["cur_sector_room"]}
        t.shot(os.path.join(out, "S-6-after-death.png"))
        want(t.read(HOOK, 32) == 0x56495331 and r["after_death"]["energy"] == e_save
             and r["after_death"]["room"] == SAVE_ROOM,
             "S: after her death she is not Samus at the statue with energy %d: %r", e_save, r["after_death"])
        r["reset"] = soft_reset(p, "aria", "S soft reset", P)
        r["screen"], _ = screen_files(p)
        choose(p, "A")
        r["continue"] = launch(p, "aria", "S Continue", P)
        p.run(60)
        r["after_continue"] = {"hook": "0x%08X" % t.read(HOOK, 32), "energy": t.read(EQ_SWAP, 16),
                               "room": AS.facts(t)["cur_sector_room"]}
        t.shot(os.path.join(out, "S-7-after-continue.png"))
        want(t.read(HOOK, 32) == 0x56495331 and r["after_continue"]["energy"] == e_save,
             "S: Continue did not give Samus with energy %d: %r", e_save, r["after_continue"])
    finally:
        r["session"] = s.close()
    r["session"].pop("events", None)
    r["session"].pop("final", None)

    # ---------------- M: Soma, castle -> station -> castle
    s = Session(out, "M", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    r = res["M"] = {}
    try:
        r["new"] = new_game(p, 1, P, "M New as Soma")
        r["ctl"] = p.aria_ctl()
        r["room0"] = AS.facts(t)["cur_sector_room"]
        t.write(SOMA_HP_A, 16, 100)
        p.run(2)
        t.shot(os.path.join(out, "M-1-castle.png"))
        r["statue"] = to_statue(p, P, "M")
        statue(p)                                   # his save (the statue heals him)
        r["hp_saved"] = t.read(SOMA_HP_A, 16)
        src, act, rec = record(t.sram(), 1)
        r["save"] = {"source": src, "active": act, "record_hp": rec and int.from_bytes(rec[0x10 + 0x1E:0x10 + 0x20],
                                                                                         "little")}
        want(rec is not None and r["save"]["record_hp"] == r["hp_saved"],
             "M: the statue save does not hold Soma's record with HP %d: %r", r["hp_saved"], r["save"])
        t.write(SOMA_HP_A, 16, 100)                 # the mark that must cross (not his fresh or healed HP)
        p.run(2)
        r["x1"], _ = castle_to_tube(p, "LEFT", "M save room -> tube", P)
        p.run(30)
        r["switch"] = t.read(SOMA_SWITCH, 8)
        r["hp_station"] = t.read(SOMA_HP_F, 16)
        t.shot(os.path.join(out, "M-2-station.png"))
        want(r["switch"] != 0, "M: Soma is not the station's hero after the crossing")
        want(r["hp_station"] == 100, "M: his HP on the station is %d, not 100 (as he left the castle)",
             r["hp_station"])
        t.write(SOMA_HP_F, 16, 60)
        p.run(2)
        r["x2"], _ = tube_to_castle(p, "M tube -> 03-23", P)
        p.run(30)
        r["hp_castle"] = t.read(SOMA_HP_A, 16)
        r["hook"] = "0x%08X" % t.read(HOOK, 32)
        t.shot(os.path.join(out, "M-3-castle.png"))
        want(t.read(HOOK, 32) != 0x56495331, "M: Samus became the castle's hero")
        # Aria's own HUD-digit palette row, as Aria has it with its own hero in 03-23, must be the same while Samus
        # plays there (her beam palette once went into this row and blacked out the HP number).
        hud_row_soma = t.mem(OBJ_ROW7, 32)
        r["hud_row7"] = {"soma": hud_row_soma.hex(), "samus": res["S"].get("hud_row7")}
        want(any(hud_row_soma) and res["S"].get("hud_row7") == hud_row_soma.hex(),
             "M: Aria's HUD-digit palette row with Samus in 03-23 %s is not Aria's own %s", res["S"].get("hud_row7"),
             hud_row_soma.hex())
        want(r["hp_castle"] == 60, "M: back in the castle his HP is %d, not 60 (as he left the station)",
             r["hp_castle"])
        r["death"] = soma_dies(p, "M death in the castle", P)
        p.aria_ctl()
        p.run(10)
        r["after_death"] = {"hp": t.read(SOMA_HP_A, 16), "room": AS.facts(t)["cur_sector_room"],
                            "hook": "0x%08X" % t.read(HOOK, 32)}
        want(r["after_death"]["hp"] == r["hp_saved"] and r["after_death"]["room"] == SAVE_ROOM
             and t.read(HOOK, 32) != 0x56495331,
             "M: after his death he is not Soma at the statue with HP %d: %r", r["hp_saved"], r["after_death"])
    finally:
        r["session"] = s.close()
    r["session"].pop("events", None)
    chip = r["session"].pop("final", None)

    # ---------------- M2: a power cycle on Soma's chip, Continue
    s = Session(out, "M2", img, info, chip, P)
    p = s.open()
    t = p.t
    r2 = res["M2"] = {}
    try:
        wait_screen(p)
        r2["screen"], _ = screen_files(p)
        choose(p, "A")
        r2["continue"] = launch(p, "aria", "M2 Continue", P)
        p.aria_ctl()
        p.run(10)
        r2["after"] = {"hp": t.read(SOMA_HP_A, 16), "room": AS.facts(t)["cur_sector_room"]}
        t.shot(os.path.join(out, "M2-continue.png"))
        want(r2["after"]["hp"] == res["M"].get("hp_saved") and r2["after"]["room"] == SAVE_ROOM,
             "M2: Continue after a power cycle gave %r", r2["after"])
    finally:
        r2["session"] = s.close()
    r2["session"].pop("events", None)
    r2["session"].pop("final", None)
    res["problems"] = P
    return not P, res


CHECKS = {"heroes": heroes, "heroes-mars": lambda: heroes(MARS_DEMO_BASE)}
