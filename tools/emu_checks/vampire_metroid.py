"""Lane V of R2 batch 16 (2026-11-27): the vampire Metroid behind Graham (docs/design/m14-vampire-metroid.md). The lead:
"Always replace the vanilla Black Panther canister behind Graham with an 'Evil vampire baby metroid' So if the player
chooses 5 metroids to win, 5 will be scattered as usual, but they will need 5 + the 1 vampire metroid behind Graham to
win. Change the colors of this Metroid to look like a little vampire".

vampire-metroid  Seed 1's own image: the randomizer's composition (build_combined.rando_build) with the generator's
    seed 1 (5 Metroids chosen; the vampire one at 09-00's canister, flag 10; 6 needed) and the hero probe. MARS's base
    patch, its patcher and its packages are needed (SKIP without them). Two tracer sessions (about 45 s each; the
    tracer's limit 120 s), each New as SOMA, then Samus made the hero and handed into the castle by the probe, then
    Graham beaten for real by her with the seed's three souls equipped and his true ending's scene played to its end
    (graham_then_09_00), then a walk through 09-04's left door into 09-00:
  Samus walks:
    A  Graham beaten (boss flag bit 0, event 58), she is in play in 09-00: the canister of flag 10 is an item of ours
       from the room's load (it came out of the canister, state bit 7, set up and drawn), no Aria canister has that
       flag.
    V  an ordinary infant Metroid of ours (MARS id 28) dropped 40 px right of it (pickups.c sm_pk_drop, the probe's
       CALL); the picture V-beside.png (both on her screen; V-beside-zoom.png the two, 4 x): around the vampire one
       no pixel of the Metroid's green and some pale grey-white and some red ones; around the ordinary one green
       pixels.
    R  its own row (the lead's "pale, red eyes"; the grant of OBJ palette row 13 in 09-00): row 13 of Aria's base
       copy, made copy and the hardware holds its exact colours (MARS's palette 1 in the image with
       tools/samus_pickups.py VAMPIRE_COLOURS); the OAM entries over it are drawn with row 13, the ordinary one's
       with row 2.
    T  held on her: taken; the live foreign record's Metroid count 0 -> 1; Aria's flag 10 set; Aria's item box drawn
       with text id 0x7F3E (0x7F00 + 32 + 30), whose name in the image's text gate is "Vampire Metroid"; picture
       T-box.png; row 13 zero again in the three copies.
    S  the probe hands her to the station (the docking hall's arrival): MARS's count (PermanentUpgrades +3) is 1, the
       foreign record's 0 (drained into it); world flag bit 0 set by Graham's real defeat, so go mode's count and the
       shown count are both 6 (the seed's 5 and the vampire one).
    G  MARS's count 5 (four scattered and it): the Operations Deck (Main Deck room 13, by its door 27) holds no SA-X
       boss; 6: the SA-X boss (primary sprite 0xC0) is there.
  Soma walks (the lead's swap, L and R held, after the scene):
    H  row 13 his too (as R). Another's colours written into row 13's base copy (a stand-in for another loader): within
       3 frames it is drawn with row 2 and those colours are kept (not overwritten); row 13 zeroed and Aria's
       graphics slot 5 marked in use in its OBJ slot table: row 2, nothing written into row 13; the slot freed again:
       row 13 with its colours again.
    M  09-00: the vampire one is there for him too; his touch takes it: the foreign record's Metroid count 0 -> 1,
       Aria's box drawn with 0x7F3E, "Vampire Metroid"; pictures M-09-00.png, M-box.png.
Mutations: VAMPIRE_MUTATE=uncounted (SM_PK_MUT_VAMPIRE_UNCOUNTED: the take counts nothing) fails T, S and M;
VAMPIRE_MUTATE=row2 (SM_PK_MUT_VAMPIRE_ROW2: the row-2 map always) fails R and H; SAMUS_PICKUPS_MUTATE=vampire-green
(set for the whole run: tools/samus_pickups.py gives the vampire one the infant Metroid's own colours) fails V.
Emulator: mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py (the kernel's screen).
"""
import json
import os

from . import _common as C
from . import drops as D
from . import frontend_common as F
from . import goal_castle as GC
from . import goal_station as GS
from . import playtest_seed as PS
from . import samus_late as SL
from . import samus_pickups as SPK
from . import soma_visitor as V
from .demo_world import a_room
from .crossing_progress import aria_room_request
from .foreign_items import aria_in_play, foreign, own_trace
from .foreign_r2 import _png_rgb

import build_combined  # noqa: E402
import samus_pickups as SAP  # noqa: E402
import savelayout  # noqa: E402
import sram_trace as T  # noqa: E402
import title_art  # noqa: E402
from rando.patch import castle_goal  # noqa: E402

SEED = 1
FLAG = 10                               # 09-00's soul canister (Fuse's TopFloor - Boss Black Panther): its flag
ROOM = (9, 0)
VAMPIRE, METROID = 30, 28               # src/samus/pickups.c U_VAMPIRE, U_METROID
TEXT_FIRST = 0x7F00
LAST_BOX = 0x0203DCC0 + 0x2E             # src/samus/pickups.c PK +0x2E: the last box's text id it asked for
FR_METROIDS = 0x0C                      # src/kernel/include/foreign.h
F_PERM = 0x0300003B                     # MARS PermanentUpgrades: +3 the infant Metroids
ONCE = 440                              # a drop-once bit no seed slot reaches (playtest_seed uses 400-428)
MUTATIONS = {"uncounted": "SM_PK_MUT_VAMPIRE_UNCOUNTED", "row2": "SM_PK_MUT_VAMPIRE_ROW2"}
BOSS, EVENTS, SUB = 0x0200037E, 0x0200033C, 0x02000064   # Aria's boss flags (bit 0 Graham), event flags, sub-state
BEAMS = 0x02035800 + 0x1310 + 0x0A      # her gEquipment's beams, in her Fusion buffer (samus_pickups SBUF + EQ)
VAMP_ROW, VAMP_SLOT = 13, 5             # src/samus/pickups.c: the granted OBJ palette row, Aria's slot whose row it is
OAM, PAL_HW, PAL_MADE, PAL_BASE = 0x07000000, 0x05000200, 0x020121DC, 0x02011DDC   # Aria's OBJ rows: made, base copy
OBJ_TAB = 0x02012FF0                    # Aria's OBJ slot table (8 bytes a slot, byte 0 in use; src/aria/ship.c)
SOMA_UPDATE = 0x0801B0D8                # Aria's player update (vanilla): Soma is the hero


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


class Session(D.Session):
    """lane D's session with a longer wall-time limit: Graham's fight and his scene come first (about 40 s)."""

    def __init__(self, img, info, out, sub):
        old = F.tracer
        F.tracer = lambda img_, out_, sub_="tmp": T.Tracer(img_, os.path.join(out_, sub_), timeout=120)
        try:
            super().__init__(img, info, out, sub)
        finally:
            F.tracer = old


def as_samus(s, info, want, tag):
    """New as SOMA, then Samus made the hero and handed into the castle's start by the probe (as a swap is seen)."""
    t = s.t
    aid = s.p.new(soma=True)
    want(aid is not None and aria_in_play(t), "%s: New as Soma did not reach the castle (%r)", tag, aid)
    ok, box = F.probe(t, 10, V.SAMUS)
    want(ok and box[4] == 1, "%s: the probe could not make Samus active", tag)
    aid = s.p.exit_to(int(info["heroes"]["start_arrival"]["soma"], 16))
    want(aid is not None and aria_in_play(t, 60), "%s: no castle arrival as Samus (%r)", tag, aid)


def graham_then_09_00(s, spec, hero, want, tag, out):
    """Graham beaten for real, then a walk into 09-00 by `hero` (tools/spikes/vampire-metroid/walk.py). Samus fights
    him, as goal-graham does: her beams given Wide, Plasma and Wave (her kit by then; the new seed's plain beam did not
    beat him in 2600 frames, measured), Aria's room request into 09-04 at (40, 120), the seed's three rolled souls
    equipped (castle_goal's bytes), RIGHT, A through his scene, his fight shortened as goal_castle.graham_session does,
    A until his true ending's scene ends (event 58). For Soma, the lead's swap (L and R held) in place then. Then LEFT,
    with A every 40 frames: 09-04's left door is above the top of its stairs (both heroes stop at x 23 walking).
    Returns the facts; {"in_0900": True} once in play in 09-00."""
    t = s.t
    L = C.layout.load()
    f1, hand, core = (L.to_combined("aria", a) for a in (GC.FORM1, GC.FORM2_HAND, GC.FORM2_CORE))
    souls = [castle_goal.soul_byte(spec, c) for c in ("red", "blue", "yellow")]
    t.write(BEAMS, 8, t.read(BEAMS, 8) | 0x0E)
    aria_room_request(t, 9, 4, 40, 120)
    t.run(60)
    for i, v in enumerate(souls):
        t.write(GC.EQ + i, 8, v)
    t.keys("RIGHT")
    t.run(60)
    GC.tap(t, "A", 700, 0)
    form2_at = done_at = None
    for i in range(2600):
        GC.keep_hp(t, 0)
        fire = False
        for e in SL.slots(t, lambda a: t.read(a + 0x36, 8) == SL.GRAHAM and t.read(a + 0x80, 32)):
            a = SL.P0 + e * SL.SLOT
            h = t.read(a + 0x80, 32) & ~1
            if h == f1 and SL.hp(t, a) > 0 and t.read(a + 0x0A, 8) != 5:
                fire = True
                if SL.hp(t, a) > 1:
                    t.write(a + 0x34, 16, 1)
            if h == hand and form2_at is None:
                form2_at = i
            if form2_at is not None and h == hand and t.read(a + 0x0A, 8) == 2:
                for o, b, v in ((0x34, 16, 0), (0x0A, 8, 0xF0), (0x0B, 8, 0), (0x0C, 8, 0)):
                    t.write(a + o, b, v)
            if form2_at is not None and h == core and i > form2_at + 200 and t.read(a + 0x0A, 8) != 0xE0:
                for o, b, v in ((0x34, 16, 0), (0x0A, 8, 0xE0), (0x0B, 8, 0), (0x0C, 8, 0)):
                    t.write(a + o, b, v)
                t.write(a + 0x3E, 8, t.read(a + 0x3E, 8) | 2)
                done_at = done_at if done_at is not None else i
        t.keys(("B" if fire else "A") if i % 8 < 2 else "none")
        t.run(1)
        if done_at is not None and i > done_at + 60:
            break
    for k in range(2400):                         # his true ending's scene, A until event 58
        if k % 20 == 0:
            GC.keep_hp(t, 0)
        t.keys("A" if k % 8 < 2 else "none")
        t.run(1)
        if t.read(EVENTS + 4, 32) >> 26 & 1:
            break
    t.keys("none")
    res = {"graham": {"form2": form2_at is not None, "beaten": done_at is not None, "boss": "%04X" % t.read(BOSS, 16),
                      "event58": bool(t.read(EVENTS + 4, 32) >> 26 & 1), "room": list(a_room(t))}}
    GC.tap(t, "none", 120, 0)
    if hero == "soma":
        t.keys("L+R")
        for k in range(200):
            t.run(1)
            _, aid, ok = F.token(t)
            if ok and aid:
                break
        t.keys("none")
        aria_in_play(t, 200)
        res["swap"] = {"held": k, "soma": t.read(D.P0, 32) & ~1 == SOMA_UPDATE + C.layout.load().aria_delta}
    for i in range(600):
        t.keys("LEFT+A" if i % 40 < 12 else "LEFT")
        t.run(1)
        if a_room(t) == ROOM and t.read(SUB, 8) == 1:
            break
    t.keys("none")
    t.run(220)                  # Aria shows the area's name ("Top Floor") on entering 09-00 even from 09-04, and holds
    #                             the room's entities meanwhile (about 190 frames: a take came no sooner; measured)
    res["in_0900"] = a_room(t) == ROOM and t.read(SUB, 8) == 1
    res["walk_frames"] = i
    if not res["in_0900"]:
        t.shot(os.path.join(out, tag + "-fail.png"))
    return res


def take(s, slot, out, shot):
    """The item held on the hero until taken (at most 400 frames), then Aria's item box: its text id once it is drawn,
    and a picture. Returns (taken, box id)."""
    t = s.t
    a = D.P0 + slot * D.SLOT
    for _ in range(400):
        if slot not in s.pool():
            break
        t.write(a + 0x42, 16, t.read(D.P0 + 0x42, 16))
        t.write(a + 0x46, 16, (t.read(D.P0 + 0x46, 16) - 8) & 0xFFFF)
        t.run(1)
    taken = slot not in s.pool()
    for _ in range(40):
        if not t.read(PS.BOX_DRAW, 8) and t.read(PS.BOX_ID, 16) >= TEXT_FIRST:
            break
        t.run(1)
    t.run(6)
    t.shot(os.path.join(out, shot))
    return taken, t.read(PS.BOX_ID, 16)


def zoom(shot, dst, xs, y, z=4):
    """The strip of a picture holding the items at screen x in xs around y, z times as large (for the lead)."""
    w, rows = _png_rgb(shot)
    x0, x1 = max(0, min(xs) - 24), min(w, max(xs) + 24)
    title_art.write_png(dst, [list(r[x0:x1]) for r in rows[max(0, y - 28):min(len(rows), y + 12)]], zoom=z)


def name_of(img_bytes, info, tid):
    """The name the image's text gate gives one of our text ids."""
    return PS.text_of(img_bytes, info, tid) if TEXT_FIRST <= tid < TEXT_FIRST + 64 else None


def ours_with(s, flag):
    return [k for k, v in s.pool().items() if v[0] == "ours" and v[4] == flag]


def exact_palette(img_bytes):
    """The vampire Metroid's 16 colours as the build makes them: MARS's palette 1 in the image's Fusion half with
    tools/samus_pickups.py VAMPIRE_COLOURS (the lead's "pale, red eyes")."""
    p1 = [int.from_bytes(img_bytes[SAP.ALT_TANK_PAL - 0x08000000 + 2 * i:][:2], "little") for i in range(16)]
    return SAP.vampire_palette(p1)


def row13(t):
    """Row 13 of Aria's base copy, made copy and the hardware: 16 colours each."""
    return {k: [t.read(a + VAMP_ROW * 32 + 2 * i, 16) for i in range(16)] for k, a in
            (("base", PAL_BASE), ("made", PAL_MADE), ("hw", PAL_HW))}


def oam_rows_at(t, x, y):
    """The palette rows of the OAM entries drawn over the screen point (x, y - 8) (an item 16 x 16 above its place)."""
    m = bytes(t.mem(OAM, 1024))
    rows = set()
    for k in range(128):
        a0, a1, a2 = (int.from_bytes(m[8 * k + o:8 * k + o + 2], "little") for o in (0, 2, 4))
        if a0 & 0x0300 == 0x0200 or a0 & 0x2000:
            continue
        ex, ey = a1 & 0x1FF, a0 & 0xFF
        ex, ey = ex - 512 if ex >= 256 else ex, ey - 256 if ey >= 160 else ey
        if ex - 4 <= x <= ex + 20 and ey - 4 <= y - 8 <= ey + 20:
            rows.add(a2 >> 12)
    return sorted(rows)


def row_facts(t, slot, pal):
    """Row 13 holds the exact colours in all three copies, and the item's OAM entries' rows."""
    x, y = screen_xy(t, slot)
    r = row13(t)
    return {"row13": {k: v == pal for k, v in r.items()}, "oam_rows": oam_rows_at(t, x, y)}


def _s16(v):
    return v - 0x10000 if v & 0x8000 else v


def screen_xy(t, slot):
    """An entity's place on the screen (Aria keeps a pickup's +0x42, +0x46 in screen pixels)."""
    a = D.P0 + slot * D.SLOT
    return _s16(t.read(a + 0x42, 16)), _s16(t.read(a + 0x46, 16))


def samus_session(img, info, out, want, S, spec, res):
    img_bytes = open(img, "rb").read()
    elf = os.path.join(C.projconfig.ROOT, info["units"]["samus"]["elf"])
    drop = SPK._symbol(elf, "sm_pk_drop") | 1
    s = Session(img, info, out, "tmp-samus")
    t = s.t
    r = res
    try:
        as_samus(s, info, want, "A")
        want(t.read(D.P0, 32) & ~1 == SPK._symbol(elf, "sm_update"), "A: Samus is not the hero in the castle")
        # A: Graham beaten, her walk into 09-00, the canister behind him
        w = r["A-walk"] = graham_then_09_00(s, spec, "samus", want, "A", out)
        want(w["graham"]["beaten"] and w["graham"]["event58"] and w["in_0900"],
             "A: Graham beaten (true ending) and her walk into 09-00: %r", w)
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
        # R: row 13 holds its exact colours, and it is drawn with row 13 (the ordinary one with row 2)
        pal = exact_palette(img_bytes)
        rf = r["R"] = row_facts(t, vslot, pal)
        if new:
            rf["ordinary_oam_rows"] = oam_rows_at(t, *screen_xy(t, new[0]))
        want(all(rf["row13"].values()) and rf["oam_rows"] == [VAMP_ROW] and rf.get("ordinary_oam_rows") == [2],
             "R: row 13 does not hold the vampire Metroid's colours, or it is not drawn with it: %r", rf)
        # T: her touch
        v0, fr0 = foreign(S, t.sram())
        n0 = fr0[FR_METROIDS] if fr0 else 0
        taken, box = take(s, vslot, out, "T-box.png")
        v1, fr1 = foreign(S, t.sram())
        r["T"] = {"taken": taken, "box": "0x%04X" % box, "name": name_of(img_bytes, info, box),
                  "asked": "0x%04X" % t.read(LAST_BOX, 16), "flag": SPK.flag_set(t, FLAG),
                  "metroids": [n0, fr1[FR_METROIDS] if fr1 else None]}
        t.run(120)
        want(taken and r["T"]["flag"] and box == TEXT_FIRST + 32 + VAMPIRE and r["T"]["name"] == "Vampire Metroid",
             "T: her touch did not take it as the vampire Metroid (flag set, Aria's box 0x%04X drawn, its name): %r",
             TEXT_FIRST + 32 + VAMPIRE, r["T"])
        want(v1 and fr1[FR_METROIDS] == n0 + 1, "T: the foreign record's Metroid count did not rise: %r", r["T"])
        r["T"]["row13_zero"] = {k: not any(v) for k, v in row13(t).items()}
        want(all(r["T"]["row13_zero"].values()), "T: row 13 not given back after the take: %r", r["T"])
        # S: the station, as Samus; Graham's real defeat set world flag bit 0 (goal.c), so go mode's count is 6
        aid = s.p.exit_to(GS.fusion_arrival("md-docking-hall"))
        lit = s.p.fusion_lit()
        v2, fr2 = foreign(S, t.sram())
        r["S"] = {"arrival": aid, "lit": lit, "metroids": t.read(F_PERM + 3, 8),
                  "foreign": fr2[FR_METROIDS] if fr2 else None, "required": t.read(GS.REQUIRED, 8),
                  "shown": t.read(GS.SHOWN, 8), "world": GS.world(t)}
        want(lit and r["S"]["metroids"] == 1 and r["S"]["foreign"] == 0,
             "S: on the station MARS's count is not the vampire one: %r", r["S"])
        want(r["S"]["required"] == 6 and r["S"]["shown"] == 6 and r["S"]["world"]["read"] & GS.WORLD_GRAHAM,
             "S: Graham beaten, the counts are not the seed's 6 and 6: %r", r["S"])
        # G: go mode at 6, not at 5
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


def soma_session(img, info, out, want, S, spec, res):
    img_bytes = open(img, "rb").read()
    s = Session(img, info, out, "tmp-soma")
    t = s.t
    r = res
    try:
        as_samus(s, info, want, "M")
        w = r["M-walk"] = graham_then_09_00(s, spec, "soma", want, "M", out)
        want(w["graham"]["beaten"] and w["graham"]["event58"] and w.get("swap", {}).get("soma") and w["in_0900"],
             "M: Graham beaten, the swap to Soma and his walk into 09-00: %r", w)
        mine = ours_with(s, FLAG)
        want(len(mine) == 1, "M: 09-00's canister is not one item of ours for him: %r", s.pool())
        if len(mine) != 1:
            return
        t.shot(os.path.join(out, "M-09-00.png"))
        # H: row 13 his too; held by another (its base colours someone else's, or Aria's slot 5 in use): row 2 that
        # frame and the other's colours left as they are; given back: row 13 again
        pal = exact_palette(img_bytes)
        h = r["H"] = {"own": row_facts(t, mine[0], pal)}
        other = [0x7C1F] * 16                                   # a stand-in for another's colours
        base13 = PAL_BASE + VAMP_ROW * 32
        for i in range(16):
            t.write(base13 + 2 * i, 16, other[i])
        t.run(3)
        h["other_colours"] = dict(row_facts(t, mine[0], pal), kept=row13(t)["base"] == other)
        for i in range(16):
            t.write(base13 + 2 * i, 16, 0)
        t.write(OBJ_TAB + VAMP_SLOT * 8, 8, 1)
        t.run(3)
        h["slot5_used"] = row_facts(t, mine[0], pal)
        t.write(OBJ_TAB + VAMP_SLOT * 8, 8, 0)
        t.run(3)
        h["free_again"] = row_facts(t, mine[0], pal)
        want(all(h["own"]["row13"].values()) and h["own"]["oam_rows"] == [VAMP_ROW]
             and h["other_colours"]["oam_rows"] == [2] and h["other_colours"]["kept"]
             and h["slot5_used"]["oam_rows"] == [2] and not h["slot5_used"]["row13"]["base"]
             and all(h["free_again"]["row13"].values()) and h["free_again"]["oam_rows"] == [VAMP_ROW],
             "H: row 13 for him, given up when another holds it, taken again: %r", h)
        v0, fr0 = foreign(S, t.sram())
        n0 = fr0[FR_METROIDS] if fr0 else 0
        taken, box = take(s, mine[0], out, "M-box.png")
        v1, fr1 = foreign(S, t.sram())
        r["M"] = {"taken": taken, "box": "0x%04X" % box, "name": name_of(img_bytes, info, box),
                  "flag": SPK.flag_set(t, FLAG), "metroids": [n0, fr1[FR_METROIDS] if fr1 else None]}
        want(taken and r["M"]["flag"] and box == TEXT_FIRST + 32 + VAMPIRE and r["M"]["name"] == "Vampire Metroid"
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
    samus_session(img, info, out, want, S, spec, res)
    soma_session(img, info, out, want, S, spec, res)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"vampire-metroid": vampire_metroid}
