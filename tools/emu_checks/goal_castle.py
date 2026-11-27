"""Round R2, lane GA: the combined randomizer's goal on the castle side (docs/design/m14-goal-castle.md). Every check
runs on one image: the MARS demo base with the hero units, both pickup tables and the one item pool (the world flags'
row), built with --goal and a SeedSpec of this module's own (spec(): Graham's three souls Gladiator 0x2A, Curly 0x14
and Quezlcoatl 0x1B, as the generator's seed 1 rolled them, and their books' text). Emulator only (mGBA 0.10.5 with
its HLE BIOS, through tools/sram_trace.py); each session New as SAMUS (via her ship and the elevator, as the
samus_late checks) or New as SOMA, then Aria's room request.

goal-books-mars-demo   The books' text (src/aria/goal.c 1; tools/rando/patch/castle_goal.py). Soma in 00-01 holding
  the three Ancient Books: START, DOWN, DOWN, A (ITEM USE, the cursor on Ancient Book 1), DOWN (Ancient Book 3).
  Judged on the description line (screen rows 128-138, x 38-229, right of the icon): for each book, the seed image's pixels differ from
  those of the same image built with the mutation `notext` (Aria's own text); the first line of book 1 differs from
  book 3's; and the second line (rows 140-149) is blank for both (the seed's texts are one line each) and not for
  Aria's (two lines each).
Mutation: GOAL_CASTLE_MUTATE=notext (ARIA_MUT_GOAL_NO_TEXT): Aria's text; fails.

goal-books-station-mars-demo   The books' text in Soma's menu on the station (batch 14; the lead, 2026-11-26: "I had
  one seed where the book text was fully vanilla, but the spoiler log indicated they had been randomized";
  src/soma/texts.c goal_book). Its own image: make samus-mode's options (Mina's "Return to the station?") with the
  goal and this module's SeedSpec. New as SOMA, Mina's question, Yes: he is the hero at the station
  (soma_walker.to_station); his record holds the three Ancient Books and no other use item; START, DOWN, DOWN, A (his
  ITEM USE page, Am +7 page 3, the cursor on Ancient Book 1), DOWN (Ancient Book 3; the list's entry checked each
  time). Judged on the description box (screen rows 128-151, x 38-229): for each book the image's pixels differ from
  those of the same image built with ARIA_MUT_GOAL_NO_TEXT (Aria's own text in every menu), and book 1's differ from
  book 3's.
Mutation: GOAL_CASTLE_MUTATE=stationbooks (SOMA_MUT_GOAL_BOOKS_ARIA: only his station menu and the station's pickup
  box read Aria's own text, as before 2026-11-26); fails.

goal-graham-mars-demo   Graham's rolled souls (goal.c 2). In 09-04: his scene (A tapped, 700 frames), then his
  first form's HP written to 1 while Samus fires (B), and once his second form fights, its two parts put in their hit
  handlers' lethal states (0xF0 and 0xE0, as cvaos sub_080D5E6C and sub_080D5E44 do on a lethal hit), then A tapped.
  Sessions: S, Samus with the seed's souls written into the equipped bytes; V, Samus with Aria's own (Flame Demon,
  Giant Bat, Succubus). Judged: S stays in 09-04 (the true ending's scene, measured to follow there) with boss flag
  bit 0 (Graham) and the world flag GRAHAM (bit 0 of file 1's live world row) set; V is taken to 11-23 (the bad
  ending) with the world flag clear. Soma is not run: his swing did not land on the first form in a scripted session
  (tools/spikes/goal-castle/; Graham's teleports), and the comparison reads the same bytes for either hero.
Mutations: =vanilla (ARIA_MUT_GOAL_VANILLA_SOULS: Aria's own three asked; S takes the bad ending and V the true
  one; fails); =noworld (ARIA_MUT_GOAL_NO_WORLD: the flag not set; S fails).

goal-seal-mars-demo   The sealed room before Julius and the castle's point of no return (goal.c 3). Both heroes:
  H, put above 05-05's hole at x 616, 640 and 664 (y 340), 60 frames, DOWN+A 20 frames, 60 frames: each time still in
  05-05 standing at y 431; C, put in 05-07 at x 112 (on its lift), A held 25 frames four times: never in 05-05.
  The seal's smoke (goal.c 4; the lead, 2026-11-22: Aria's own barrier over the seal): at the end of each H, at least
  10 of Aria's effect particles (slots 0x49-0xCF) over the hole (x 576-703, y 416-455), of exactly the kinds (their
  update) that Aria's own barrier in 05-07 (object 0x06, standing: boss bit 0 clear) has around it at the end of C
  (x 0-63), which must be at least two.
Mutations: =noseal (ARIA_MUT_GOAL_NO_SEAL): both fall into 05-07 and rise into 05-05; fails. =nosmoke
  (ARIA_MUT_GOAL_NO_SMOKE): no particle over the hole; fails.

goal-julius-mars-demo   Samus against Julius (05-06), the fight's scripts and the Chaotic Realm's entry. Boss flag bit
  0 (Graham) and event 58 (the true ending's scene) written, put in 05-07 at x 40, LEFT 60 frames into 05-06: his talk
  (A tapped while it holds him, state 1), then the fight (B tapped; the hero's HP word kept up), his HP written to 1
  at frame 1300; then A tapped until boss flag bit 2 (Julius beaten, after his talk), LEFT into 05-14, and on (its portal takes
  the hero) until the Chaotic Realm (sector 11). Judged for her (S): his talk ended into the fight; he hit her at least
  once; her fire took his HP down at least three times between his talk and the write; boss flag bit 2; 05-14 and then sector 11.
  Soma (N, the yardstick) is judged on the talk and Julius's hits only.
Mutation: =nofire (the check's own breakage, no image change: B is not pressed in the fight): her fire takes
  nothing off him; fails. (No fix was needed for her here, so no breakage of the image's code applies: samus-graham's
  SM_MUT_FLASH_HOLDS was tried and still passes, Julius's flash byte counting down as Graham's does not.)

goal-ending-mars-demo   After Chaos (the seed's end; the lead, 2026-11-16: "Game crashes after beating Chaos";
  src/samus/samus.c, the ending's float). In 11-20 his scene, his first phase's own death (state 3) into 11-22, his
  second phase's core (slot 0x1C) put in its lethal state (cvaos sub_080A4C0C's: state 3), A tapped 4200 frames.
  Sessions N (Soma, the yardstick) and S (Samus). Judged: both pass through 11-40 and 11-23 and reach 00-36 (Mina's
  shrine) and then leave Aria's play (game mode not 4), as the staff roll does; and she never sits in a room
  transition (in-game sub-state 3) for 300 frames.
Mutation: =falls (SM_MUT_ENDING_FALLS): she falls out of 11-40's sky into a transition that never ends; fails.

goal-finale-statue-mars-demo   The Chaotic Realm's save rooms through the finale (the lead, 2026-11-21: "leave Save
  Rooms usable during the escape and the final castle sequence"). Both heroes put in 11-01 (the first of its three
  save rooms, after Julius) beside its statue: UP opens our dialogue (Save / Swap / Cancel), Save makes a save (the
  directory's save count goes up). Nothing of the castle's statue reads the world flags (src/aria; INFERRED by
  reading), so they are not set here.
Mutation: =nodialogue (ARIA_MUT_SWAP_NO_DIALOGUE, swap-statue's breakage): the statue's own prompt; fails.
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import samus_late as SL
from . import soma_menu as SM
from . import soma_walker as SW
from . import swap_statue as SS
from .crossing_progress import aria_room_request

import savelayout  # noqa: E402
import sram_trace as T  # noqa: E402

BASE = "mars-demo"
MUTATIONS = {"notext": "ARIA_MUT_GOAL_NO_TEXT", "vanilla": "ARIA_MUT_GOAL_VANILLA_SOULS",
             "noworld": "ARIA_MUT_GOAL_NO_WORLD", "noseal": "ARIA_MUT_GOAL_NO_SEAL", "nofire": None,
             "falls": "SM_MUT_ENDING_FALLS", "nodialogue": "ARIA_MUT_SWAP_NO_DIALOGUE",
             "nosmoke": "ARIA_MUT_GOAL_NO_SMOKE", "stationbooks": "SOMA_MUT_GOAL_BOOKS_ARIA"}
SOULS = (("red", "Gladiator", "aria.52a", "Winged Skeleton"), ("blue", "Curly", "aria.614", "Blue Crow"),
         ("yellow", "Quezlcoatl", "aria.71b", "Peeping Eye"))
SEED_SOULS = (0x2A, 0x14, 0x1B)
ARIA_SOULS = (0x2C, 0x02, 0x07)                    # Flame Demon, Giant Bat, Succubus
EQ = 0x02013269                                    # gEwramData+0x1325C +0x0D/E/F: the equipped red, blue, yellow
ARIA_PLAYER = 0x0201325C
HP_WORD = 0x0201327A
SUB = 0x02000064                                   # Aria's in-game sub-state (1 play, 3 a room transition)
GAME_MODE = 0x02000010
BOSS = 0x0200037E                                  # Aria's boss flags: bit 0 Graham, bit 2 Julius, bit 7 Chaos
EVENTS = 0x0200033C
FORM1, FORM2_HAND, FORM2_CORE = 0x080D4C98, 0x080D5E6C, 0x080D5E44   # Graham's parts' hit handlers (vanilla)


def _mutation():
    m = os.environ.get("GOAL_CASTLE_MUTATE", "")
    if m and m not in MUTATIONS:
        raise RuntimeError("unknown GOAL_CASTLE_MUTATE %r (have %s)" % (m, ", ".join(sorted(MUTATIONS))))
    return m


def spec():
    """A SeedSpec with only what the castle_goal and header writers read (m14-seedspec.md 1, 4)."""
    locs, souls, books = [], {}, []
    for i, (colour, name, iid, holder) in enumerate(SOULS):
        loc = "aria.loc.test_%d" % i
        locs.append({"id": loc, "world": "aria", "label": "test", "ref": {}, "foreign": False,
                     "item": {"hero": "soma", "kind": colour + " soul", "name": name, "id": iid}})
        souls[colour] = {"soul": name, "location": loc, "drop": "aria.drop.0x00", "holder": holder}
        books.append({"book": "Ancient Book %d" % (i + 1), "colour": colour, "text": "%s (%s)" % (name, holder)})
    return {"format": "aof-seedspec", "version": 1, "seed": 1, "seed_code": "AOF1-goal-castle-test",
            "data_version": "goal-castle-test", "swap_rule": 1,
            "goal": {"graham": {"souls": souls, "books": books}, "metroids": {"count": 5, "required": 5},
                     "point_of_no_return": "destruct", "end": "chaos"},
            "locations": locs}


def image(mut=None):
    out = C.out_dir("goal-castle-images")
    path = os.path.join(out, "seedspec.json")
    with open(path, "w") as f:
        json.dump(spec(), f, indent=1)
    opts = dict(C.base_opts(BASE))
    opts.update(W.starts())
    if mut and MUTATIONS[mut]:
        opts["defines"] = {MUTATIONS[mut]: 1}
    img, info = C.build_variant("goal-castle" + C.base_suffix(BASE) + ("-mut-" + mut if mut else ""), units="all",
                                front_end=True, hero_screen=True, hero_units=True, links=W.LINKS,
                                samus_pickups="seeds/samus-pickups.json", soma_pickups="seeds/soma-pickups.json",
                                one_pool=True, goal=True, seed_tables=path, **opts)
    return img


def world(t, live=True):
    S = savelayout.load(one_pool=True)
    chip = t.sram()
    row = S.shared_row(0, live)
    blk = S.unpack_shared(chip[row:row + S.sb_used])
    return chip[row + 0x2A0] if blk is not None else None


def keep_hp(t, hero):
    t.write(HP_WORD, 16, 300 if hero == 1 else 99)


def tap(t, keys, n, hero, every=8, each=None):
    for i in range(n):
        if i % 20 == 0:
            keep_hp(t, hero)
        if each:
            each(i)
        t.keys(keys if i % every < 2 else "none")
        t.run(1)
    t.keys("none")


def finish(check, out, res, P):
    return SL.finish(check, out, res, P)


# ---------------------------------------------------------------------------------------------------- the books

def _crop(frame, rows, x0=38, x1=230):
    w, h, px = frame
    return [px[(y * w + x0) * 3:(y * w + x1) * 3] for y in range(*rows)]


def _blank(rows):
    return all(len(set(r[i:i + 3] for i in range(0, len(r), 3))) <= 1 for r in rows)


def books_session(img, out, tag, P):
    t, p = SL.castle(img, out, tag, P, 1)
    shots = {}
    try:
        aria_room_request(t, 0, 1, 120, 100)
        p.run(80)
        for i in (26, 27, 28):
            t.write(ARIA_PLAYER + 0x38 + i, 8, 1)
        for k, n in (("START", 60), ("DOWN", 10), ("DOWN", 10), ("A", 40), (None, 0), ("DOWN", 10)):
            if k is None:
                shots[1] = t.pixels(os.path.join(out, tag + "-book1.png"))
                continue
            t.keys(k)
            p.run(2)
            t.keys("none")
            p.run(n)
        shots[3] = t.pixels(os.path.join(out, tag + "-book3.png"))
    finally:
        t.close()
    return shots


def goal_books(check="goal-books-mars-demo"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut = _mutation()
    res, P = {"mutation": mut or None}, []
    s = books_session(image(mut if mut == "notext" else None), out, "S", P)
    v = books_session(image("notext"), out, "V", P)
    line1, line2 = (128, 139), (140, 150)
    for b in (1, 3):
        a1, a2, v1 = _crop(s[b], line1), _crop(s[b], line2), _crop(v[b], line1)
        res["book%d" % b] = {"differs_from_aria": a1 != v1, "second_line_blank": _blank(a2),
                             "aria_second_line_blank": _blank(_crop(v[b], line2))}
        if a1 == v1 or not _blank(a2) or res["book%d" % b]["aria_second_line_blank"]:
            P.append("Ancient Book %d: the description is not the seed's one-line text: %r" % (b, res["book%d" % b]))
    if _crop(s[1], line1) == _crop(s[3], line1):
        P.append("Ancient Books 1 and 3 show the same text")
    return finish(check, out, res, P)


def station_image(define=None):
    """make samus-mode's options (soma_quarantine_bay.build_image's) with the goal and this module's SeedSpec."""
    out = C.out_dir("goal-castle-images")
    path = os.path.join(out, "seedspec.json")
    with open(path, "w") as f:
        json.dump(spec(), f, indent=1)
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts(BASE))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json", soma_pickups="seeds/soma-pickups.json"))
    if define:
        opts["defines"] = {define: 1}
    img, info = C.build_variant("goal-station" + C.base_suffix(BASE) + ("-" + define if define else ""), units="all",
                                front_end=True, hero_screen=True, hero_units=True, links=sm["links"], one_pool=True,
                                goal=True, seed_tables=path, **opts)
    return img


BOOKS = (26, 27, 28)                               # Aria's use items: Ancient Book 1-3 (descriptions 374-376)


def station_books_session(img, out, tag, P):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=150)
    p = AP.Play(t, P)
    shots, res = {}, {}
    try:
        SW.to_station(t, p, P)
        t.run(60)
        for i in range(26):
            t.write(SM.PB + 0x38 + i, 8, 0)            # no other use item in his list
        for i in BOOKS:
            t.write(SM.PB + 0x38 + i, 8, 1)
        t.run(10)
        for k, n in (("START", 40), ("DOWN", 8), ("DOWN", 8), ("A", 40)):
            SM.press(t, k, n)
        for b, k in ((1, None), (3, "DOWN")):
            if k:
                SM.press(t, k, 12)
            am = SM.am(t)
            lst = list(t.mem(SM.WK_LIST, max(1, t.read(SM.WK_COUNT, 8))))
            res["book%d" % b] = {"page": am["page"], "cur": am["cur"], "list": lst,
                                 "item": lst[am["cur"]] if am["cur"] < len(lst) else None}
            shots[b] = t.pixels(os.path.join(out, "%s-book%d.png" % (tag, b)))
    finally:
        t.close()
    return shots, res


def goal_books_station(check="goal-books-station-mars-demo"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut = _mutation()
    res, P = {"mutation": mut or None}, []
    s, res["S"] = station_books_session(station_image(MUTATIONS[mut] if mut == "stationbooks" else None), out, "S", P)
    v, res["V"] = station_books_session(station_image(MUTATIONS["notext"]), out, "V", P)
    box = (128, 152)
    for tag, r in (("S", res["S"]), ("V", res["V"])):
        for b, item in ((1, BOOKS[0]), (3, BOOKS[2])):
            e = r["book%d" % b]
            if e["page"] != 3 or e["item"] != item:
                P.append("%s: his ITEM USE page is not on Ancient Book %d: %r" % (tag, b, e))
    for b in (1, 3):
        same = _crop(s[b], box) == _crop(v[b], box)
        res["book%d_differs_from_aria" % b] = not same
        if same:
            P.append("Ancient Book %d in his menu on the station: Aria's own text, not the seed's" % b)
    if _crop(s[1], box) == _crop(s[3], box):
        P.append("Ancient Books 1 and 3 show the same text in his menu on the station")
    return finish(check, out, res, P)


# ---------------------------------------------------------------------------------------------------- Graham

def graham_session(img, out, tag, hero, souls, P):
    L = C.layout.load()
    f1, hand, core = (L.to_combined("aria", a) for a in (FORM1, FORM2_HAND, FORM2_CORE))
    t, p = SL.castle(img, out, tag, P, hero)
    res = {"rooms": []}
    try:
        aria_room_request(t, 9, 4, 40, 120)
        p.run(40)
        for i, v in enumerate(souls):
            t.write(EQ + i, 8, v)
        t.keys("RIGHT")
        p.run(60)
        tap(t, "A", 700, hero)
        form2_at, done = None, False
        for i in range(2600):
            keep_hp(t, hero)
            live = [(e, SL.P0 + e * SL.SLOT) for e in SL.slots(t, lambda a: t.read(a + 0x36, 8) == SL.GRAHAM
                                                             and t.read(a + 0x80, 32))]
            fire = False
            for e, a in live:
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
                    done = True
            t.keys(("B" if fire else "A") if i % 8 < 2 else "none")
            p.run(1)
            r = list(W.a_room(t))
            if not res["rooms"] or res["rooms"][-1] != r:
                res["rooms"].append(r)
        t.keys("none")
        res.update({"form2": form2_at is not None, "beaten": done, "boss": "%04X" % t.read(BOSS, 16),
                    "room": list(W.a_room(t)), "world": world(t)})
        t.shot(os.path.join(out, tag + ".png"))
    finally:
        t.close()
    return res


def goal_graham(check="goal-graham-mars-demo"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut = _mutation()
    img = image(mut if mut in ("vanilla", "noworld") else None)
    res, P = {"mutation": mut or None}, []
    for tag, hero, souls in (("S", 0, SEED_SOULS), ("V", 0, ARIA_SOULS)):
        r = res[tag] = graham_session(img, out, tag, hero, souls, P)
        true_end = r["room"] == [9, 4] and [11, 23] not in r["rooms"]
        if not (r["form2"] and r["beaten"] and int(r["boss"], 16) & 1):
            P.append("%s: Graham was not beaten: %r" % (tag, r))
        elif tag == "S" and not (true_end and r["world"] is not None and r["world"] & 1):
            P.append("%s: the seed's souls equipped, not the true ending with the world flag GRAHAM: %r" % (tag, r))
        elif tag == "V" and not (r["room"] == [11, 23] and r["world"] is not None and not r["world"] & 1):
            P.append("V: Aria's own souls equipped, not the bad ending without the world flag: %r" % r)
    return finish(check, out, res, P)


# ---------------------------------------------------------------------------------------------------- the seal

def effects(t):
    """Aria's effect slots in use (0x49-0xCF, where sub_08045CEC and sub_08045B44 put their particles): (update,
    room x, room y). An entity's place is in screen pixels (+0x42, +0x46); the camera is added."""
    cx, cy, rows = t.read(SL.CAM_X, 16), t.read(SL.CAM_Y, 16), []
    for i in range(0x49, 0xD0):
        a = SL.P0 + i * SL.SLOT
        u = t.read(a, 32)
        if u:
            x, y = t.read(a + 0x42, 16), t.read(a + 0x46, 16)
            rows.append((u, (x - 0x10000 if x & 0x8000 else x) + cx, (y - 0x10000 if y & 0x8000 else y) + cy))
    return rows


def seal_session(img, out, tag, hero, P):
    t, p = SL.castle(img, out, tag, P, hero)
    res = {"hole": [], "ceiling": []}
    try:
        for x in (616, 640, 664):
            aria_room_request(t, 5, 5, x, 340)
            p.run(40)
            tap(t, "none", 60, hero)
            for i in range(20):
                t.keys("DOWN+A")
                p.run(1)
            tap(t, "none", 60, hero)
            fx = [u for u, ex, ey in effects(t) if 576 <= ex <= 703 and 416 <= ey <= 455]
            res["hole"].append({"x": x, "room": list(W.a_room(t)), "y": SL.room_y(t), "smoke": len(fx),
                                "smoke_kinds": sorted("%08X" % u for u in set(fx))})
            if x == 640:
                t.shot(os.path.join(out, tag + "-hole.png"))
        aria_room_request(t, 5, 7, 112, 20)
        p.run(40)
        rooms = set()
        for k in range(4):
            for i in range(30):
                keep_hp(t, hero)
                t.keys("A" if i < 25 else "none")
                p.run(1)
                rooms.add(tuple(W.a_room(t)))
        res["ceiling"] = sorted(rooms)
        in_0507 = list(W.a_room(t)) == [5, 7]
        res["barrier_kinds"] = sorted("%08X" % u for u in {u for u, ex, ey in effects(t) if in_0507 and 0 <= ex <= 63})
        t.shot(os.path.join(out, tag + ".png"))
    finally:
        t.close()
    return res


def goal_seal(check="goal-seal-mars-demo"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut = _mutation()
    img = image(mut if mut in ("noseal", "nosmoke") else None)
    res, P = {"mutation": mut or None}, []
    for tag, hero in (("S", 0), ("N", 1)):
        r = res[tag] = seal_session(img, out, tag, hero, P)
        for h in r["hole"]:
            if h["room"] != [5, 5] or h["y"] != 431:
                P.append("%s: over 05-05's hole at x %d the hero did not stand on it: %r" % (tag, h["x"], h))
        if (5, 5) in r["ceiling"]:
            P.append("%s: from 05-07 the hero rose into 05-05: %r" % (tag, r["ceiling"]))
        bk = r.get("barrier_kinds") or []
        if len(bk) < 2:
            P.append("%s: Aria's own barrier in 05-07 showed no smoke to compare with: %r" % (tag, bk))
        for h in r["hole"]:
            if h["smoke"] < 10 or h["smoke_kinds"] != bk:
                P.append("%s: over 05-05's hole (hero at x %d) %d particles of kinds %r, not Aria's barrier's smoke %r"
                         % (tag, h["x"], h["smoke"], h["smoke_kinds"], bk))
    return finish(check, out, res, P)


# ---------------------------------------------------------------------------------------------------- Julius

def julius_session(img, out, tag, hero, P):
    """From 05-07 into Julius's room on the true ending's path: his talk, the fight (B tapped), his HP written to 1 at
    frame 1300 of the fight; then, for Samus, B tapped until her hit beats him and A tapped through his defeat (state
    0xF0: its scene's lines) until his beaten boss flag (bit 2), LEFT into 05-14 and on until the Chaotic Realm. Soma,
    the yardstick for the talk and his hits, stops after the fight (his short swing did not reach Julius in a scripted
    session: not judged). (Batch 14: until then A was tapped from frame 1900 whatever his state, so the run passed only
    when a shot of hers happened to beat him before that frame; a jump does not hurt a boss, lane PA's rule.)"""
    t, p = SL.castle(img, out, tag, P, hero)
    res = {"hero_hits": 0, "his_falls": 0, "talk": False, "rooms": []}
    try:
        t.write(BOSS, 16, t.read(BOSS, 16) | 1)
        t.write(EVENTS + 4, 32, t.read(EVENTS + 4, 32) | (1 << (58 - 32)))
        aria_room_request(t, 5, 7, 40, 120)
        p.run(40)
        tap(t, "LEFT", 60, hero, every=1)
        res["entered"] = list(W.a_room(t))
        jul = None
        last_hp, last_his = None, None
        for f in range(1900 if hero == 1 else 4400):
            boss = t.read(BOSS, 16)
            if not res["talk"]:
                k = "A" if f % 8 < 2 else "none"         # through his talk
            elif f < 1900 or (not boss & 4 and jul is not None and SL.hp(t, jul) > 0
                                and t.read(jul + 0x0A, 8) != 0xF0):
                k = "B" if f % 8 < 2 and _mutation() != "nofire" else "none"
            elif not boss & 4:
                k = "A" if f % 8 < 2 else "none"           # through his defeat's scene
            elif list(W.a_room(t)) == [5, 6]:
                k = "LEFT"
            else:
                k = "UP" if f % 16 < 2 else "none"
            s = SL.slots(t, lambda a: t.read(a + 0x36, 8) == SL.JULIUS)
            if s:
                jul = SL.P0 + s[0] * SL.SLOT
            if jul is not None and t.read(jul + 0x0A, 8) not in (0, 1):
                res["talk"] = True                      # his talk over: he fights (state 1 holds him through it)
            if jul is not None and f == 1300:
                t.write(jul + 0x34, 16, 1)
            hp = t.read(HP_WORD, 16)
            if last_hp is not None and hp < last_hp:
                res["hero_hits"] += 1
            if f % 20 == 0 or (last_hp is not None and hp < last_hp):
                keep_hp(t, hero)
            last_hp = t.read(HP_WORD, 16)
            if jul is not None and res["talk"] and f < 1300:  # the fight's fire, before the HP is written down
                his = SL.hp(t, jul)
                if last_his is not None and his < last_his:
                    res["his_falls"] += 1
                last_his = his
            r = list(W.a_room(t))
            if not res["rooms"] or res["rooms"][-1] != r:
                res["rooms"].append(r)
            if r[0] == 11:
                break
            t.keys(k)
            p.run(1)
        t.keys("none")
        res.update({"boss": "%04X" % t.read(BOSS, 16), "room": list(W.a_room(t))})
        t.shot(os.path.join(out, tag + ".png"))
    finally:
        t.close()
    return res


def goal_julius(check="goal-julius-mars-demo"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut = _mutation()
    img = image()
    res, P = {"mutation": mut or None}, []
    for tag, hero in (("S", 0), ("N", 1)):
        r = res[tag] = julius_session(img, out, tag, hero, P)
        if r["entered"] != [5, 6] or not r["talk"]:
            P.append("%s: not taken into Julius's room and through his talk: %r" % (tag, r))
        if r["hero_hits"] < 1:
            P.append("%s: Julius never hit the hero: %r" % (tag, r))
        if hero == 1:
            continue
        if r["his_falls"] < 3:
            P.append("S: her fire took Julius's HP down %d times (3 wanted): %r" % (r["his_falls"], r))
        if not int(r["boss"], 16) & 4:
            P.append("S: Julius not beaten (boss flags %s)" % r["boss"])
        if [5, 14] not in r["rooms"] or r["room"][0] != 11:
            P.append("S: not through 05-14 into the Chaotic Realm: %r" % r)
    return finish(check, out, res, P)


# ---------------------------------------------------------------------------------------------------- the ending

def ending_session(img, out, tag, hero, P):
    t, p = SL.castle(img, out, tag, P, hero)
    res = {"rooms": [], "stuck": 0, "modes": []}
    try:
        aria_room_request(t, 11, 20, 120, 120)
        p.run(40)
        tap(t, "A", 300, hero)
        p.run(30)
        t.write(SL.P0 + 0x1B * SL.SLOT + 0x0B, 8, 0)
        t.write(SL.P0 + 0x1B * SL.SLOT + 0x0A, 8, 3)
        for i in range(900):
            keep_hp(t, hero) if i % 20 == 0 else None
            p.run(1)
            if list(W.a_room(t)) == [11, 22]:
                break
        p.run(120)
        c = SL.P0 + 0x1C * SL.SLOT
        res["core"] = t.read(c + 0x36, 8)
        for o, b, v in ((0x34, 16, 0), (0x0D, 8, 0x78), (0x15, 8, 0), (0x0B, 8, 0), (0x0A, 8, 3)):
            t.write(c + o, b, v)
        run3 = 0
        for i in range(4200):
            t.keys("A" if i % 8 < 2 else "none")
            p.run(1)
            gm = t.read(GAME_MODE, 8)
            if not res["modes"] or res["modes"][-1] != gm:
                res["modes"].append(gm)
            if gm == 4:
                r = list(W.a_room(t))
                if not res["rooms"] or res["rooms"][-1] != r:
                    res["rooms"].append(r)
                run3 = run3 + 1 if t.read(SUB, 8) == 3 else 0
                res["stuck"] = max(res["stuck"], run3)
            if gm != 4 and [0, 36] in res["rooms"]:
                break
        t.keys("none")
        t.shot(os.path.join(out, tag + ".png"))
    finally:
        t.close()
    return res


def goal_ending(check="goal-ending-mars-demo"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut = _mutation()
    img = image(mut if mut == "falls" else None)
    res, P = {"mutation": mut or None}, []
    for tag, hero in (("N", 1), ("S", 0)):
        r = res[tag] = ending_session(img, out, tag, hero, P)
        seen = r["rooms"]
        ok = all(x in seen for x in ([11, 40], [11, 23], [0, 36])) and r["modes"][-1] != 4 and r["stuck"] < 300
        if not ok:
            P.append("%s: Chaos beaten, the ending did not reach the staff roll: %r" % (tag, r))
    return finish(check, out, res, P)


# ---------------------------------------------------------------------------------------------------- the finale's statue

def goal_finale_statue(check="goal-finale-statue-mars-demo"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut = _mutation()
    img = image(mut if mut == "nodialogue" else None)
    res, P = {"mutation": mut or None}, []
    for tag, hero in (("S", 0), ("N", 1)):
        t, p = SL.castle(img, out, tag, P, hero)
        pl = AP.Play(t, P)
        r = res[tag] = {}
        try:
            aria_room_request(t, 11, 1, 120, 120)
            p.run(60)
            r["room"] = list(W.a_room(t))
            d = SS.open_dialogue(pl)
            r["dialogue"] = d
            if d["ours"]:
                before = SS.facts(t.sram())["saves"]
                SS.save_here(pl)
                r["saves_before"], r["saves_after"] = before, SS.facts(t.sram())["saves"]
            t.shot(os.path.join(out, tag + ".png"))
        finally:
            t.close()
        if not r["dialogue"]["ours"]:
            P.append("%s: in 11-01 the statue did not open our dialogue: %r" % (tag, r))
        elif not (r["saves_after"] or 0) > (r["saves_before"] or 0):
            P.append("%s: Save at 11-01's statue made no save: %r" % (tag, r))
    return finish(check, out, res, P)


CHECKS = {"goal-books-mars-demo": goal_books, "goal-graham-mars-demo": goal_graham, "goal-seal-mars-demo": goal_seal,
          "goal-julius-mars-demo": goal_julius, "goal-ending-mars-demo": goal_ending,
          "goal-finale-statue-mars-demo": goal_finale_statue, "goal-books-station-mars-demo": goal_books_station}
