"""The lead's fourth playtest notes of 2026-11-19, the batch built in one piece (docs/design/m8-soma-mode.md 57).

soma-fixes-1119b  The playtest image (as soma-fixes-1118 builds it). One tracer session on a blank chip: New as SOMA,
  Mina's question, Yes, the station (soma_walker.to_station), then rooms loaded through their doors (soma_walker.warp).
  bat       Main Deck room 8, block 8: the Giant Bat (blue soul 2) given, R, 15 frames, LEFT 20 frames, then R with
            LEFT held and LEFT on: through the change back (Bat +0 phase 3) he goes on left (Aria, measured: 2 px a
            frame through its animation 30 with a direction held; src/soma/soma.c bat_frame).
  element   Sector 2 room 46 (on arrival), a Hornoad spawned at his chest each frame (soma-balance's way, harmless):
            one swing each with Mystletain (Aria's weapon 10), Rahab's Sword (11) and the Short Sword (3), the songs he
            starts followed frame by frame (sound.c SND_LAST): Mystletain's hit starts 166 (Aria's holy hit), Rahab's
            165 (its ice hit), the Short Sword's neither element song but Aria's plain hit, 164 (since 2026-11-20 every
            hit plays Aria's song of its index, sound.c soma_snd_hit, m11-soma-elements.md 11). Each swing
            took the Hornoad's health (it landed). Round 5 (m11-soma-elements.md): the step moved here from Main Deck
            room 8, where the station's enemies are now weak to Sword, so that Aria's rule gives these two hits Slash's
            index (no element song); in Sector 2 (weak to Fire) neither weapon meets a weakness or a resistance.
  fall      Sector 2 room 46 (the shaft after Zazabi): at the top of its longest clear column, an air hit poked as
            soma_hurt makes it (SomaState +3 KNOCK_START, +0x3E the backward kind, Fusion's invincibility timer 50):
            he falls more than 30 frames, the knockback (to his landing and the 34 frames after it) lasts more than
            55 (longer than the hit's 50 frames of invincibility), and Fusion's invincibility timer is never 0 while it
            runs; it is 0 within 10 frames after (soma.c, after `placed:`).
  cocoon    The same room's Zoro cocoons (sprite 0x89): he is dropped onto each, and on each he stands on he presses
            A: on at least one he rises more than 150 units (one with headroom: 208 measured). Before the fix Fusion's
            SpriteUtilSamusStandingOnSprite put him back on its top on the next frame (a stale gSamusDataCopy).

Mutations (SOMA_FIXES_MUTATE, each a define of the unit; each must make the check fail):
  copy      SOMA_MUT_NO_DATA_COPY: gSamusDataCopy is not written: cocoon fails.
  iframes   SOMA_MUT_AIR_IFRAMES_OFF: the 50 frames only: fall fails.
  bat       SOMA_MUT_BAT_STILL_CHANGE: the changes hold him still, as before: bat fails.
  element   SOMA_SND_MUT_ELEMENT: no element sound: element fails.
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import soma_walker as SW
from .soma_quarantine_bay import build_image
from .soma_fixes_1118 import press, walk_to, CLIP, REC, BLUE, BLUE_OWN, GUARD, BAT, BAT_PHASE, SOMA_S, SPRITES
from .soma_exp import C_spawn, HORNOAD

import fusion_base  # noqa: E402
import fusion_doors  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"copy": "SOMA_MUT_NO_DATA_COPY", "iframes": "SOMA_MUT_AIR_IFRAMES_OFF",
               "bat": "SOMA_MUT_BAT_STILL_CHANGE", "element": "SOMA_SND_MUT_ELEMENT"}
INV = 0x03001249                         # gSamusData.invincibilityTimer
SND_LAST = 0x03006366                    # sound.c: the last song started
WEAPON = REC + 0x10 + 0x0C               # Aria's player block +0x0C: the weapon equipped
WEAPON_INV = REC + 0x10 + 0x58
W_WEAPON = 0x03006040                    # soma.c WeapState +0: the weapon he swings (as soma-swing pokes it)
COCOON = 0x89                            # mf PSPRITE_ZORO_COCOON
KNOCK_START, KK_AIR_BACK = 0xFF, 2
SONG_HOLY, SONG_ICE = 166, 165           # Aria's hit songs by element (0x08526D0C, indices 6 and 3)


def door_to(area, room):
    rom = fusion_base.rom("mars")
    return next(d for d in fusion_doors.doors(rom, area) if d["room"] == room)["index"]


def put(t, x, y):
    t.write(SW.F_X, 16, x)
    t.write(SW.F_Y, 16, y)
    t.write(SOMA_S + 4, 32, x << 8)
    t.write(SOMA_S + 8, 32, y << 8)
    t.write(SOMA_S + 0x10, 32, 0)


def bat(t, out, want):
    r = {}
    t.write(BLUE_OWN + BAT // 2, 8, t.read(BLUE_OWN + BAT // 2, 8) | (1 << (4 * (BAT & 1))))
    t.write(BLUE, 8, BAT)
    t.write(GUARD + 1, 8, BAT)
    t.write(GUARD, 8, 0)
    t.write(SW.SOMA_MP, 16, 80)
    t.run(5)
    press(t, "", "R", 15)
    t.keys("UP")                                # clear of the step at block 7 (the bat cannot climb it)
    t.run(14)
    t.keys("LEFT")
    t.run(20)
    t.keys("LEFT+R")
    rows = []
    for f in range(14):
        t.run(1)
        rows.append((t.read(SW.F_X, 16), t.read(BAT_PHASE, 8)))
        t.keys("LEFT")
    t.keys("none")
    t.run(40)
    back = [x for x, ph in rows if ph == 3]
    r["rows"] = rows
    r["moved_in_change_back"] = (back[0] - back[-1]) / 4 if len(back) > 1 else None
    t.write(BLUE, 8, 0)
    t.write(GUARD + 1, 8, 0)
    want(len(back) >= 3 and r["moved_in_change_back"] >= 1.5 * (len(back) - 1),
         "bat: with LEFT held he did not go on across through the change back: %r", r)
    return r


def element(t, out, want):
    r = {}
    t.keys("RIGHT")
    t.run(1)
    t.keys("none")
    t.run(10)
    x, y = t.read(SW.F_X, 16), t.read(SW.F_Y, 16)
    slot = C_spawn(t, HORNOAD, y - 24 * 4, x + 8 * 4)
    want(slot is not None, "element: no free sprite slot for the Hornoad")
    if slot is None:
        return r
    a = SPRITES + slot * 0x38

    def place(hp=None):
        t.write(a + 4, 16, x + 8 * 4)
        t.write(a + 2, 16, y - 24 * 4)
        t.write(a + 0x26, 8, 8)                 # ignoreSamusCollisionTimer: its touch does not reach him
        if hp is not None:
            t.write(a + 0x14, 16, hp)
    for _ in range(30):
        place(200)
        t.run(1)
    for w in (10, 11, 3):
        t.write(WEAPON_INV + w, 8, 1)
        t.write(WEAPON, 8, w)
        t.write(W_WEAPON, 8, w)
        for _ in range(20):
            place(200)
            t.run(1)
        t.write(SND_LAST, 16, 0)
        seen, h0 = [], t.read(a + 0x14, 16)
        t.keys("B")
        for f in range(40):
            place()
            t.run(1)
            if f == 2:
                t.keys("none")
            s = t.read(SND_LAST, 16)
            if not seen or seen[-1] != s:
                seen.append(s)
        r[w] = {"songs": seen, "took": h0 - t.read(a + 0x14, 16)}
    t.write(a, 16, 0)                           # the Hornoad goes
    t.write(WEAPON, 8, 0)
    t.write(W_WEAPON, 8, 0)
    t.run(10)
    t.shot(os.path.join(out, "E-element.png"))
    want(all(r[w]["took"] > 0 for w in (10, 11, 3)), "element: a swing missed the Hornoad: %r", r)
    want(SONG_HOLY in r[10]["songs"], "element: Mystletain's hit did not start the holy song (166): %r", r)
    want(SONG_ICE in r[11]["songs"], "element: Rahab's Sword's hit did not start the ice song (165): %r", r)
    want(not set(r[3]["songs"]) & {160, 161, 165, 166, 168}, "element: the Short Sword started an element song: %r", r)
    want(164 in r[3]["songs"], "element: the Short Sword's hit did not start Aria's plain hit (164): %r", r)
    return r


def cocoons(t):
    out = []
    for i in range(24):
        s = bytes(t.mem(SPRITES + 0x38 * i, 0x38))
        if s[0] & 1 and s[0x1D] == COCOON:
            hb = [int.from_bytes(s[k:k + 2], "little", signed=True) for k in (0xA, 0xC, 0xE, 0x10)]
            out.append({"x": s[4] | s[5] << 8, "y": s[2] | s[3] << 8, "hb": hb})
    return out


def fall(t, out, want):
    """The longest run of air in one column, clear of the cocoons; he is put two blocks under its top."""
    r = {}
    ca, w = t.read(CLIP[0], 32), t.read(CLIP[1], 16)
    h = t.read(CLIP[1] + 2, 16)
    taken = set()                               # the cocoons' cells, a block wider each side (his body)
    for q in cocoons(t):
        for c in range((q["x"] + q["hb"][2]) // 64 - 1, (q["x"] + q["hb"][3]) // 64 + 2):
            for row in range((q["y"] + q["hb"][0]) // 64, (q["y"] + q["hb"][1]) // 64 + 1):
                taken.add((c, row))
    best = (0, 0, 0)
    for c in range(1, w - 1):
        run = 0
        for row in range(h):
            air = (t.read(ca + 2 * (row * w + c), 16) & 0xFF) == 0 and (c, row) not in taken
            run = run + 1 if air else 0
            if run > best[0]:
                best = (run, c, row - run + 1)
    r["column"] = {"blocks": best[0], "col": best[1], "top_row": best[2]}
    put(t, best[1] * 64 + 32, (best[2] + 2) * 64 + 60)
    t.write(SOMA_S + 3, 8, KNOCK_START)
    t.write(SOMA_S + 0x3E, 8, KK_AIR_BACK)
    t.write(INV, 8, 50)
    rows, zero_in_knock, air, after = [], 0, 0, None
    for f in range(400):
        t.run(1)
        inv, knock, grounded = t.read(INV, 8), t.read(SOMA_S + 3, 8), t.read(SOMA_S + 2, 8)
        rows.append((inv, knock, grounded))
        if knock and inv == 0:
            zero_in_knock += 1
        if not grounded and knock:
            air += 1
        if not knock:
            after = f
            break
    tail = []
    for f in range(12):
        t.run(1)
        tail.append(t.read(INV, 8))
    r.update({"air_frames": air, "zero_in_knock": zero_in_knock, "ended": after, "tail": tail, "rows": rows[::10]})
    want(air > 30 and after is not None and after > 55, "fall: the knockback lasted %r frames, %d in the air (%r)",
         after, air, r["column"])
    want(after is not None and zero_in_knock == 0, "fall: his invincibility ran out during the knockback: %r", r)
    want(0 in tail[:10], "fall: his invincibility did not end after the knockback: %r", r)
    return r


def cocoon(t, out, want):
    r = {"each": []}
    for q in cocoons(t):
        top = q["y"] + q["hb"][0]
        put(t, q["x"] + (q["hb"][2] + q["hb"][3]) // 2, top - 40)
        t.run(40)
        y0 = t.read(SW.F_Y, 16)
        if y0 != top + 1:
            r["each"].append({"cocoon": q, "on": False, "y": y0})
            continue
        t.keys("A")
        ys = []
        for f in range(24):
            t.run(1)
            ys.append(t.read(SW.F_Y, 16))
        t.keys("none")
        t.run(5)
        r["each"].append({"cocoon": q, "on": True, "rise": y0 - min(ys)})
    rises = [e["rise"] for e in r["each"] if e["on"]]
    r["rises"] = rises
    want(rises and max(rises) > 150, "cocoon: no jump from a cocoon rose more than 150 units: %r", r)
    return r


def session(img, out, want):
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=110)
    P, r = [], {}
    p = AP.Play(t, P)
    try:
        SW.to_station(t, p, P)
        SW.warp(t, 0, door_to(0, 8))
        t.run(30)
        walk_to(t, 8)
        r["room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
        want(r["room"] == "0/8", "not in Main Deck room 8: %r", r["room"])
        r["bat"] = bat(t, out, want)
        SW.warp(t, 2, door_to(2, 46))
        t.run(30)
        r["room2"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
        want(r["room2"] == "2/46", "not in Sector 2 room 46: %r", r["room2"])
        r["element"] = element(t, out, want)
        r["fall"] = fall(t, out, want)
        r["cocoon"] = cocoon(t, out, want)
    finally:
        t.close()
    return r


def soma_fixes_1119b(check="soma-fixes-1119b", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_FIXES_MUTATE", "")
    img, info = build_image(check, mut, MUT_DEFINES, base)
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["F"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-fixes-1119b": soma_fixes_1119b}
