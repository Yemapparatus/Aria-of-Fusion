"""Lane V of R2 batch 16 (2026-11-27): the vampire Metroid behind Graham (docs/design/m14-vampire-metroid.md). The lead:
"Always replace the vanilla Black Panther canister behind Graham with an 'Evil vampire baby metroid' So if the player
chooses 5 metroids to win, 5 will be scattered as usual, but they will need 5 + the 1 vampire metroid behind Graham to
win. Change the colors of this Metroid to look like a little vampire".

vampire-metroid  Seed 1's own image: the randomizer's composition (build_combined.rando_build) with the generator's
    seed 1 (5 Metroids chosen; the vampire one at 09-00's canister, flag 10; 6 needed) and the hero probe. MARS's base
    patch, its patcher and its packages are needed (SKIP without them). Two tracer sessions:
  Samus, New as SOMA, then Samus made the hero and handed into the castle by the probe (as a swap is seen):
    A  09-00 entered behind Graham (behind_graham: his boss flag and event 58 written, as his true defeat leaves them;
       Aria's room request into 09-04 at its left edge, LEFT through its boss door): the canister of flag 10 is an item
       of ours from the room's load (it came out of the canister, state bit 7, set up and drawn), no Aria canister has
       that flag.
    V  an ordinary infant Metroid of ours (MARS id 28) dropped 40 px right of it (pickups.c sm_pk_drop, the probe's
       CALL); the picture V-beside.png (both on her screen; V-beside-zoom.png the two, 4 x): around the vampire one
       no pixel of the Metroid's green and some pale grey-white and some red ones; around the ordinary one green
       pixels.
    T  moved onto her: taken; the live foreign record's Metroid count 0 -> 1; Aria's flag 10 set; the unit asked Aria's
       item box for text id 0x7F3E (0x7F00 + 32 + 30), whose name in the image's text gate is "Vampire Metroid" (the
       box as drawn: seed-castle-boxes, kind 30; box_asked says why not here).
    S  the probe hands her to the station (the docking hall's arrival): MARS's count (PermanentUpgrades +3) is 1, the
       foreign record's 0 (drained into it); go mode's count 0xFF (Graham not beaten), the shown count 6 (the seed's 5
       and the vampire one).
    G  Graham's defeat written into the world flags (bit 0, the block resealed, as lane GA's write), a Fusion entry
       (a crossing exit poked): go mode's count 6. MARS's count 5 (four scattered and it): the Operations Deck (Main
       Deck room 13, by its door 27) holds no SA-X boss; 6: the SA-X boss (primary sprite 0xC0) is there.
  Soma, New as SOMA:
    M  09-00: the vampire one is there for him too; his touch takes it: the foreign record's Metroid count 0 -> 1, the
       box asked 0x7F3E, "Vampire Metroid"; pictures M-09-00.png, M-taken.png.
Mutations: VAMPIRE_MUTATE=uncounted (SM_PK_MUT_VAMPIRE_UNCOUNTED: the take counts nothing) fails T, S and M;
SAMUS_PICKUPS_MUTATE=vampire-green (set for the whole run: tools/samus_pickups.py maps the vampire one with the
infant Metroid's own colours) fails V.
Emulator: mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py (the kernel's screen).
"""
import json
import os

from . import _common as C
from . import drops as D
from . import frontend_common as F
from . import goal_station as GS
from . import playtest_seed as PS
from . import samus_pickups as SPK
from . import soma_visitor as V
from .demo_world import a_room
from .crossing_progress import aria_room_request
from .foreign_items import aria_in_play, foreign, own_trace
from .foreign_r2 import _png_rgb

import build_combined  # noqa: E402
import savelayout  # noqa: E402
import title_art  # noqa: E402

SEED = 1
FLAG = 10                               # 09-00's soul canister (Fuse's TopFloor - Boss Black Panther): its flag
ROOM = (9, 0)
VAMPIRE, METROID = 30, 28               # src/samus/pickups.c U_VAMPIRE, U_METROID
TEXT_FIRST = 0x7F00
LAST_BOX = 0x0203DCC0 + 0x2E             # src/samus/pickups.c PK +0x2E: the last box's text id it asked for
FR_METROIDS = 0x0C                      # src/kernel/include/foreign.h
F_PERM = 0x0300003B                     # MARS PermanentUpgrades: +3 the infant Metroids
ONCE = 440                              # a drop-once bit no seed slot reaches (playtest_seed uses 400-428)
MUTATIONS = {"uncounted": "SM_PK_MUT_VAMPIRE_UNCOUNTED"}
BOSS, EVENTS, SUB = 0x0200037E, 0x0200033C, 0x02000064   # Aria's boss flags (bit 0 Graham), event flags, sub-state


def _unavailable():
    return C.base_unavailable("mars-demo")       # MARS's base patch, its patcher and its packages (as playtest_seed)


def seed_image(out, defines=None, tag=""):
    from rando.gen import core, data as gdata
    spec = json.loads(core.generate({}, SEED, gdata.load_dir()).spec_json())
    d = os.path.join(out, "image" + tag)
    opts = {"test_hooks": "hero-probe"}
    if defines:
        opts["defines"] = defines
    info = build_combined.rando_build(d, seedspec=spec, **opts)
    return os.path.join(d, "combined.gba"), info, spec


def classify(shot, x, y):
    """The pixels of a picture around an item's screen place (x, y: its entity's): counts of the infant Metroid's
    green, of pale grey-white and of red."""
    w, rows = _png_rgb(shot)
    px = [rows[yy][xx] for yy in range(max(0, y - 16), min(len(rows), y + 8))
          for xx in range(max(0, x - 10), min(w, x + 10))]
    return {"green": sum(1 for r, g, b in px if g > 150 and g > r + 60 and g > b + 40),
            "pale": sum(1 for r, g, b in px if min(r, g, b) > 150 and max(r, g, b) - min(r, g, b) < 40),
            "red": sum(1 for r, g, b in px if r > 200 and g < 110 and b < 110)}


def behind_graham(t, shot=None):
    """09-00 in play, entered by its door from Graham's arena. Aria's room request straight into 09-00 (or 09-01, the
    arena's other neighbour) never ends its room transition (in-game sub-state 3 for 600 frames; measured,
    tools/spikes/vampire-metroid/probe.py); 09-04 and the other rooms tried load. Graham's boss flag (bit 0) and event
    58 are written as his true defeat leaves them (docs/design/m14-goal-castle.md 2), then the room request into 09-04
    at x 2 and LEFT through its left door, at the door's height (screen y 120: at y 150 Samus went through below the
    door, came into 09-00 inside its floor and fell out of the room's bottom into a transition that never ends, as a
    walk does not: measured, the spike). The area's name banner is waited out."""
    t.write(BOSS, 8, t.read(BOSS, 8) | 1)
    t.write(EVENTS + 4, 32, t.read(EVENTS + 4, 32) | (1 << (58 - 32)))
    aria_room_request(t, 9, 4, 2, 120)            # she may go on through the door at once: no wait for 09-04
    t.run(30)
    t.keys("LEFT")
    for _ in range(400):
        t.run(2)
        if a_room(t) == ROOM and t.read(SUB, 8) == 1:
            break
    t.keys("none")
    t.run(260)                                    # the area banner holds the entities about 190 frames
    ok = a_room(t) == ROOM and t.read(SUB, 8) == 1
    if shot and not ok:
        t.shot(shot)
    return ok


def zoom(shot, dst, xs, y, z=4):
    """The strip of a picture holding the items at screen x in xs around y, z times as large (for the lead)."""
    w, rows = _png_rgb(shot)
    x0, x1 = max(0, min(xs) - 24), min(w, max(xs) + 24)
    title_art.write_png(dst, [list(r[x0:x1]) for r in rows[max(0, y - 28):min(len(rows), y + 12)]], zoom=z)


def box_asked(t, img_bytes, info):
    """The text id the unit asked Aria's item box for (pickups.c PK +0x2E) and the name the image's text gate gives
    it. Aria's box itself is not judged here: entered this way, 09-00 showed no item box for any item of ours (the
    ordinary Metroid's either: Aria's box id stayed 0 for 40 frames; measured 2026-11-27, with and without event 58
    written); seed-castle-boxes measures the vampire one's box (kind 30) in the Castle Corridor."""
    tid = t.read(LAST_BOX, 16)
    return tid, (PS.text_of(img_bytes, info, tid) if TEXT_FIRST <= tid < TEXT_FIRST + 64 else None)


def ours_with(s, flag):
    return [k for k, v in s.pool().items() if v[0] == "ours" and v[4] == flag]


def _s16(v):
    return v - 0x10000 if v & 0x8000 else v


def screen_xy(t, slot):
    """An entity's place on the screen (Aria keeps a pickup's +0x42, +0x46 in screen pixels)."""
    a = D.P0 + slot * D.SLOT
    return _s16(t.read(a + 0x42, 16)), _s16(t.read(a + 0x46, 16))


def samus_session(img, info, out, want, S, res):
    img_bytes = open(img, "rb").read()
    elf = os.path.join(C.projconfig.ROOT, info["units"]["samus"]["elf"])
    drop = SPK._symbol(elf, "sm_pk_drop") | 1
    s = D.Session(img, info, out, "tmp-samus")
    t = s.t
    r = res
    try:
        aid = s.p.new(soma=True)
        want(aid is not None and aria_in_play(t), "New as Soma did not reach the castle (%r)", aid)
        ok, box = F.probe(t, 10, V.SAMUS)
        want(ok and box[4] == 1, "the probe could not make Samus active")
        aid = s.p.exit_to(int(info["heroes"]["start_arrival"]["soma"], 16))
        want(aid is not None and aria_in_play(t, 60), "no castle arrival as Samus (%r)", aid)
        want(t.read(D.P0, 32) & ~1 == SPK._symbol(elf, "sm_update"), "Samus is not the hero in the castle")
        # A: 09-00, the canister behind Graham
        want(behind_graham(t, os.path.join(out, "A-fail.png")), "A: 09-00 was not entered from Graham's arena")
        mine = ours_with(s, FLAG)
        pool = s.pool()
        r["A"] = {"ours": {k: list(pool[k]) for k in mine},
                  "aria_canisters": [k for k, v in pool.items() if v[0] != "ours" and v[4] == FLAG]}
        want(len(mine) == 1 and pool[mine[0]][3] & 0x81 == 0x81 and not r["A"]["aria_canisters"],
             "A: 09-00's canister (flag %d) is not one item of ours out of it: %r", FLAG, r["A"])
        if len(mine) != 1:
            return
        vslot = mine[0]
        vx, vy = screen_xy(t, vslot)
        # V: an ordinary infant Metroid beside it, a picture of both
        before = s.pool()
        e = s.call(drop, (vx + 40) & 0xFFFF, (vy - 8) & 0xFFFF, METROID, ONCE)
        new = [k for k, v in s.pool().items() if k not in before and v[0] == "ours"]
        fall = []
        for k in range(8):
            t.run(5)
            if new:
                fall.append(list(screen_xy(t, new[0])))
        want(bool(e) and len(new) == 1, "V: the ordinary infant Metroid was not dropped beside it (%r)", new)
        shot = os.path.join(out, "V-beside.png")
        t.shot(shot)
        vx, vy = screen_xy(t, vslot)
        r["V"] = {"vampire_at": [vx, vy], "vampire": classify(shot, vx, vy),
                  "icon_cells": bytes(t.mem(SPK.ICON_IDS, 8)).hex(), "cells_refused": t.read(SPK.PK + 0x1A, 8)}
        if new:
            mx, my = screen_xy(t, new[0])
            r["V"]["metroid_at"] = [mx, my]
            r["V"]["metroid_state"] = t.read(D.P0 + new[0] * D.SLOT + 0x0A, 8)
            r["V"]["fall"] = fall
            r["V"]["metroid"] = classify(shot, mx, my)
            zoom(shot, os.path.join(out, "V-beside-zoom.png"), (vx, mx), vy)
            want(r["V"]["metroid"]["green"] >= 10, "V: the ordinary infant Metroid is not green: %r", r["V"])
        c = r["V"]["vampire"]
        want(c["green"] == 0 and c["pale"] >= 10 and c["red"] >= 2,
             "V: the vampire one is not drawn pale with red eyes and no green: %r", r["V"])
        # T: her touch
        v0, fr0 = foreign(S, t.sram())
        n0 = fr0[FR_METROIDS] if fr0 else 0
        taken = s.onto_him(vslot, 60)
        t.run(4)
        box, name = box_asked(t, img_bytes, info)
        v1, fr1 = foreign(S, t.sram())
        r["T"] = {"taken": taken, "box": "0x%04X" % box, "name": name, "flag": SPK.flag_set(t, FLAG),
                  "metroids": [n0, fr1[FR_METROIDS] if fr1 else None]}
        t.run(120)
        want(taken and r["T"]["flag"] and box == TEXT_FIRST + 32 + VAMPIRE and name == "Vampire Metroid",
             "T: her touch did not take it as the vampire Metroid (flag set, the box 0x%04X, its name): %r",
             TEXT_FIRST + 32 + VAMPIRE, r["T"])
        want(v1 and fr1[FR_METROIDS] == n0 + 1, "T: the foreign record's Metroid count did not rise: %r", r["T"])
        # S: the station, as Samus
        aid = s.p.exit_to(GS.fusion_arrival("md-docking-hall"))
        lit = s.p.fusion_lit()
        v2, fr2 = foreign(S, t.sram())
        r["S"] = {"arrival": aid, "lit": lit, "metroids": t.read(F_PERM + 3, 8),
                  "foreign": fr2[FR_METROIDS] if fr2 else None, "required": t.read(GS.REQUIRED, 8),
                  "shown": t.read(GS.SHOWN, 8)}
        want(lit and r["S"]["metroids"] == 1 and r["S"]["foreign"] == 0,
             "S: on the station MARS's count is not the vampire one: %r", r["S"])
        want(r["S"]["required"] == 0xFF and r["S"]["shown"] == 6,
             "S: the counts are not 0xFF (Graham not beaten) and the seed's 6: %r", r["S"])
        # G: Graham beaten, go mode at 6
        GS.set_world(t, GS.WORLD_GRAHAM)
        toks, ok = GS.enter_by_exit(t, GS.fusion_arrival("md-docking-hall"))
        r["G"] = {"in_play": ok, "required": t.read(GS.REQUIRED, 8), "metroids": t.read(F_PERM + 3, 8)}
        want(ok and r["G"]["required"] == 6, "G: after Graham's defeat go mode's count is not 6: %r", r["G"])
        for n, sa_x in ((5, False), (6, True)):
            t.write(F_PERM + 3, 8, n)
            room = GS.warp(t, 0, GS.DOOR_INTO_OPS_DECK)
            t.run(30)
            ids = GS.primaries(t)
            t.shot(os.path.join(out, "G%d.png" % n))
            g = r["G%d" % n] = {"room": room, "sprites": ["0x%02X" % i for i in ids], "sa_x": GS.SA_X_BOSS in ids}
            want(room == [0, GS.OPS_DECK] and g["sa_x"] == sa_x, "G: %d Metroids held, the SA-X boss %s: %r", n,
                 "wanted" if sa_x else "not wanted", g)
        own_trace(t, out, "samus", info, S, want, r)
    finally:
        s.close()


def soma_session(img, info, out, want, S, res):
    img_bytes = open(img, "rb").read()
    s = D.Session(img, info, out, "tmp-soma")
    t = s.t
    r = res
    try:
        aid = s.p.new(soma=True)
        want(aid is not None and aria_in_play(t), "M: New as Soma did not reach the castle (%r)", aid)
        want(behind_graham(t, os.path.join(out, "M-fail.png")), "M: 09-00 was not entered from Graham's arena")
        mine = ours_with(s, FLAG)
        want(len(mine) == 1, "M: 09-00's canister is not one item of ours for him: %r", s.pool())
        if len(mine) != 1:
            return
        t.shot(os.path.join(out, "M-09-00.png"))
        v0, fr0 = foreign(S, t.sram())
        n0 = fr0[FR_METROIDS] if fr0 else 0
        taken = s.onto_him(mine[0], 60)
        t.run(4)
        box, name = box_asked(t, img_bytes, info)
        v1, fr1 = foreign(S, t.sram())
        r["M"] = {"taken": taken, "box": "0x%04X" % box, "name": name, "flag": SPK.flag_set(t, FLAG),
                  "metroids": [n0, fr1[FR_METROIDS] if fr1 else None]}
        t.shot(os.path.join(out, "M-taken.png"))
        want(taken and r["M"]["flag"] and box == TEXT_FIRST + 32 + VAMPIRE and name == "Vampire Metroid"
             and v1 and fr1[FR_METROIDS] == n0 + 1, "M: his touch did not take it as a Metroid of the count: %r", r["M"])
        own_trace(t, out, "soma", info, S, want, r)
    finally:
        s.close()


def vampire_metroid(check="vampire-metroid"):
    na = _unavailable()
    if na:
        return na
    out = C.out_dir(check)
    mut = os.environ.get("VAMPIRE_MUTATE", "")
    if mut and mut not in MUTATIONS:
        raise ValueError("VAMPIRE_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    green = os.environ.get("SAMUS_PICKUPS_MUTATE") == "vampire-green"
    img, info, spec = seed_image(out, {MUTATIONS[mut]: 1} if mut else None,
                                 ("-mut-" + mut if mut else "") + ("-green" if green else ""))
    res = {"seed": SEED, "seed_code": spec["seed_code"], "mutation": mut or ("vampire-green" if green else None),
           "goal": spec["goal"]["metroids"],
           "at": next(l["item"]["name"] for l in spec["locations"] if l["id"] == spec["goal"]["metroids"]["vampire"])}
    P = []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    want(spec["goal"]["metroids"] == {"count": 6, "required": 6, "vampire": "aria.loc.item_66"}
         and res["at"] == "Vampire Metroid", "the seed's SeedSpec does not ask for the vampire one: %r", res)
    S = savelayout.load(one_pool=True)
    samus_session(img, info, out, want, S, res)
    soma_session(img, info, out, want, S, res)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"vampire-metroid": vampire_metroid}
