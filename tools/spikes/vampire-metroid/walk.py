#!/usr/bin/env python3
"""Lane V's spike (R2 batch 16; docs/design/m14-vampire-metroid.md): the real walk into 09-00 after Graham.
Evidence only; the check is tools/emu_checks/vampire_metroid.py.

    python3 tools/spikes/vampire-metroid/walk.py samus|soma [flags]

Seed 1's own image (vampire_metroid.seed_image). New as Soma, then Samus made the hero by the probe and handed into the
castle; she fights (her beams given Wide, Plasma and Wave: the plain beam did not beat him). With `flags`, Graham's
boss flag and event 58 are written first (it changes nothing: he still stands there). Aria's room request into 09-04
at (40, 120), his three rolled souls equipped (the seed's castle_goal bytes), RIGHT, his scene tapped through, his
fight shortened as goal_castle.graham_session does (his HP written down, his second form's parts put into their death
states), then A tapped until the true ending's scene ends (event 58). For `soma`, the lead's swap (L and R held). Then
LEFT with A taps (the door is above the stairs' top: a plain walk stops at x 23) into 09-00. There: the pool, the
vampire Metroid held on the hero until taken (+0x42C sampled), Aria's box id and draw flag, the foreign record's
Metroid count. Found 2026-11-27: both heroes walk in, the box shows ("Vampire Metroid"), the count rises; the take
comes about 190 frames after the arrival (Aria's area banner holds the room). Outputs under build/vampire-metroid/.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

from emu_checks import _common as C  # noqa: E402
from emu_checks import drops as D  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
from emu_checks import goal_castle as GC  # noqa: E402
from emu_checks import samus_late as SL  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
from emu_checks import vampire_metroid as VM  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
from emu_checks.demo_world import a_room  # noqa: E402
from emu_checks.foreign_items import aria_in_play, foreign  # noqa: E402

import savelayout  # noqa: E402
import sram_trace as T  # noqa: E402
from rando.patch import castle_goal  # noqa: E402

F.tracer = lambda img, out, sub="tmp": T.Tracer(img, os.path.join(out, sub), timeout=150)   # a fight is long

OUT = os.path.join(C.projconfig.BUILD, "vampire-metroid")
BOX_ID, BOX_DRAW = 0x02000420, 0x02000423


def fight(t, hero, log):
    """Graham's fight, shortened as goal_castle.graham_session shortens it; then A until his true scene ends."""
    L = C.layout.load()
    f1, hand, core = (L.to_combined("aria", a) for a in (GC.FORM1, GC.FORM2_HAND, GC.FORM2_CORE))
    form2_at, done_at = None, None
    for i in range(2600):
        GC.keep_hp(t, hero)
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
                done_at = done_at or i
        t.keys(("B" if fire else "A") if i % 8 < 2 else "none")
        t.run(1)
        if i in (5, 300, 1000) and os.environ.get("DEBUG"):
            ents = []
            for e in range(0x1B, 0xD0):
                a = SL.P0 + e * SL.SLOT
                if t.read(a, 32) and t.read(a + 0x80, 32):
                    ents.append([e, "%02X" % t.read(a + 0x36, 8), "%08X" % t.read(a + 0x80, 32), SL.hp(t, a),
                                 t.read(a + 0x0A, 8)])
            log.setdefault("debug", []).append([i, "%08X" % f1, ents])
        if done_at is not None and i > done_at + 60 and t.read(GC.EVENTS + 4, 32) >> 26 & 1 \
                and t.read(GC.SUB, 8) == 1:
            break
    t.keys("none")
    log["fight"] = {"form2_at": form2_at, "done_at": done_at, "frames": i, "boss": "%04X" % t.read(GC.BOSS, 16),
                    "event58": bool(t.read(GC.EVENTS + 4, 32) >> 26 & 1), "room": list(a_room(t)),
                    "sub": t.read(GC.SUB, 8)}


def walk(hero, flags=False):
    C.set_out(OUT)
    os.makedirs(OUT, exist_ok=True)
    img, info, spec = VM.seed_image(OUT)
    souls = [castle_goal.soul_byte(spec, c) for c in ("red", "blue", "yellow")]
    s = D.Session(img, info, OUT, "tmp-walk-" + hero)
    t = s.t
    S = savelayout.load(one_pool=True)
    log = {"hero": hero, "flags": flags, "souls": souls}
    h = 0                                # Samus fights him (her beam reaches him: goal-graham's way)
    try:
        log["new"] = s.p.new(soma=True)
        aria_in_play(t)
        ok, box = F.probe(t, 10, V.SAMUS)
        log["samus"] = [ok, s.p.exit_to(int(info["heroes"]["start_arrival"]["soma"], 16)), aria_in_play(t, 60)]
        beams = 0x02035800 + 0x1310 + 0x0A   # her gEquipment's beams (her Fusion buffer): Wide, Plasma, Wave, as
        t.write(beams, 8, t.read(beams, 8) | 0x0E)   # goal-graham's demo kit (a new seed's plain beam falls short)
        if flags:
            t.write(GC.BOSS, 16, t.read(GC.BOSS, 16) | 1)
            t.write(GC.EVENTS + 4, 32, t.read(GC.EVENTS + 4, 32) | (1 << 26))
        aria_room_request(t, 9, 4, 40, 120)
        t.run(60)
        log["arena"] = {"room": list(a_room(t)), "sub": t.read(GC.SUB, 8)}
        for i, v in enumerate(souls):
            t.write(GC.EQ + i, 8, v)
        t.keys("RIGHT")
        t.run(60)
        t.keys("none")
        GC.tap(t, "A", 700, h)
        t.shot(os.path.join(OUT, "walk-%s-scene.png" % hero))
        fight(t, "samus", log)
        for k in range(2400):                # the true ending's scene: A until event 58
            if k % 20 == 0:
                GC.keep_hp(t, h)
            t.keys("A" if k % 8 < 2 else "none")
            t.run(1)
            if t.read(GC.EVENTS + 4, 32) >> 26 & 1:
                break
        t.keys("none")
        log["scene"] = {"frames": k, "event58": bool(t.read(GC.EVENTS + 4, 32) >> 26 & 1),
                        "room": list(a_room(t)), "sub": t.read(GC.SUB, 8)}
        t.shot(os.path.join(OUT, "walk-%s-after.png" % hero))
        GC.tap(t, "none", 120, h)
        if hero == "soma":                   # the lead's swap (2026-11-24): L and R held, in place
            t.keys("L+R")
            for k in range(200):
                t.run(1)
                _, aid, ok = F.token(t)
                if ok and aid:
                    break
            t.keys("none")
            aria_in_play(t, 200)
            log["swap"] = {"held": k, "player_update": "%08X" % t.read(D.P0, 32), "room": list(a_room(t))}
        trail = []
        for i in range(600):
            t.keys("LEFT+A" if i % 40 < 12 else "LEFT")   # the doorway is above the stairs' top: jump to it
            t.run(1)
            if i % 50 == 0:
                trail.append([i, list(a_room(t)), t.read(GC.SUB, 8), t.read(D.P0 + 0x42, 16), t.read(D.P0 + 0x46, 16),
                              "%08X" % t.read(0x0200042C, 32)])
            if a_room(t) == (9, 0) and t.read(GC.SUB, 8) == 1:
                break
        t.keys("none")
        log["trail"] = trail
        doors = []
        for e in range(0x1B, 0x49):
            a = SL.P0 + e * SL.SLOT
            if t.read(a, 32):
                doors.append([e, "%08X" % t.read(a, 32), t.read(a + 0x42, 16), t.read(a + 0x46, 16), t.read(a + 0x0A, 8)])
        log["room_entities"] = doors
        t.run(60)
        log["walk"] = {"frames": i, "room": list(a_room(t)), "sub": t.read(GC.SUB, 8),
                       "pool": {k: list(v) for k, v in s.pool().items()}}
        t.shot(os.path.join(OUT, "walk-%s-0900.png" % hero))
        mine = VM.ours_with(s, VM.FLAG)
        if mine:
            v0, fr0 = foreign(S, t.sram())
            seen = []
            a = D.P0 + mine[0] * D.SLOT
            log["before_take"] = {"item": [t.read(a + 0x42, 16), t.read(a + 0x46, 16), t.read(a + 0x0A, 8),
                                           t.read(a + 0x59, 8), t.read(a + 0x72, 8)],
                                  "hero": [t.read(D.P0 + 0x42, 16), t.read(D.P0 + 0x46, 16)],
                                  "42C": "%08X" % t.read(0x0200042C, 32)}
            hold = []
            for k in range(400):             # the item on the hero until it is taken; Aria's +0x42C on the way
                if k % 20 == 0:
                    hold.append([k, "%08X" % t.read(0x0200042C, 32)])
                if mine[0] not in s.pool():
                    break
                t.write(a + 0x42, 16, t.read(D.P0 + 0x42, 16))
                t.write(a + 0x46, 16, (t.read(D.P0 + 0x46, 16) - 8) & 0xFFFF)
                t.run(1)
            log["hold"] = hold
            log["taken_after"] = k + 60          # frames after the hero was in play in 09-00 (the 60 before)
            taken = mine[0] not in s.pool()
            for k in range(60):
                seen.append([t.read(BOX_DRAW, 8), t.read(BOX_ID, 16)])
                if k == 20:
                    t.shot(os.path.join(OUT, "walk-%s-box.png" % hero))
                t.run(1)
            v1, fr1 = foreign(S, t.sram())
            log["take"] = {"taken": taken, "box": seen[::5], "last_box": "0x%04X" % t.read(VM.LAST_BOX, 16),
                           "metroids": [fr0 and fr0[VM.FR_METROIDS], fr1 and fr1[VM.FR_METROIDS]]}
    finally:
        s.close()
    with open(os.path.join(OUT, "walk-%s.json" % hero), "w") as f:
        json.dump(log, f, indent=1, default=str)
    print(json.dumps(log, default=str)[:3000])


if __name__ == "__main__":
    a = sys.argv[1:] or ["soma"]
    walk(a[0], "flags" in a[1:])
