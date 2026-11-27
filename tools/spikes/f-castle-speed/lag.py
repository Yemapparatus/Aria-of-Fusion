#!/usr/bin/env python3
"""f-castle-speed spike: lag frames in the castle, room by room and in Graham's fight (flib.py says what a lag frame
is and which images and heroes).

    python3 tools/spikes/f-castle-speed/lag.py HERO GROUP [TAG]
      HERO   samus | soma | vanilla
      GROUP  rooms1 | rooms2 | rooms3 (the rooms below, each a session of about a minute) | graham (09-04: his scene,
             then his three phases: the first form, the second form with its two hands, the core once the hands are
             down) | ROOMS=SS-RR:x:y,... (any rooms)
    PROF=1  also an instruction profile of 48 frames of each window (slow): busy scanlines per game frame and a
            profile for tools/spikes/samus-speed/funcmap.py.
Output: build/f-castle-speed/<TAG or HERO-GROUP>/result.json and a screenshot per window.

The rooms' input is flib.walk_keys (RIGHT 20, LEFT 40, RIGHT 20 about the place, B every 8, a jump every 80) for 240
frames after 60 still; "stayed" says the hero was still in the room (a walk out of it measures another room); Graham's fight is flib.fight_keys for 300 frames a phase. The hero's HP (her energy) is kept up.
Graham's phases are reached the same way for every hero, by writing what his hit handlers write on a lethal hit
(cvaos sub_080D4C98: the first time +0x16 bit 1 and state 3, then state 5, which brings his second form; sub_080D5E6C:
a hand's state 0xF0): Soma's swing does not land on the first form in a scripted session (goal_castle.py)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flib as F  # noqa: E402

ROOMS = {
    # ordinary: the corridor's first rooms (00-00 no enemy, 00-03 three zombies, 00-06 five skeletons), a save room
    "rooms1": [(0, 0, 200, 150), (0, 3, 300, 159), (0, 6, 300, 150), (0, 1, 120, 120), (0, 10, 160, 150),
               (3, 19, 140, 150), (2, 10, 190, 150)],
    # busy: the rooms with the most enemies in Aria's room lists (08-19 15, 07-29 14, 08-11 12, 04-08 11, 03-06 10,
    # 07-18 10, 07-55 10, 07-14 10), at a place near the first of them
    "rooms2": [(8, 11, 160, 160), (4, 8, 200, 170), (3, 6, 200, 160), (7, 14, 220, 400), (7, 55, 220, 140),
               (7, 20, 250, 140)],
    "rooms3": [(8, 19, 60, 170), (7, 29, 100, 500), (7, 18, 60, 100), (4, 1, 280, 140), (2, 3, 200, 150),
               (0, 16, 360, 160), (0, 18, 220, 160)],
}


def rooms(s, lst, res, prof):
    for sector, rm, x, y in lst:
        name = "%02d-%02d" % (sector, rm)
        ok = s.room(sector, rm, x, y)
        s.run(60)
        r = {"room": name, "entered": ok}
        r["slots_used"], r["enemies_live"] = s.enemies()
        r.update(s.window(F.walk_keys, 240))
        r["slots_used_after"], r["enemies_live_after"] = s.enemies()
        v = s.t.read(F.A_SECTOR_ROOM, 16)
        r["stayed"] = (v & 0xFF, v >> 8) == (sector, rm) and s.t.read(F.A_GS, 8) == 4
        if prof:
            r["prof"] = s.prof_window(F.walk_keys, 48, name)
        s.shot(name)
        res["rooms"].append(r)
        print(r, flush=True)


def graham(s, res, prof):
    t = s.t
    f1, hand, core = s.A(F.G_FORM1), s.A(F.G_HAND), s.A(F.G_CORE)

    def parts(h):
        return [F.P0 + e * F.SLOT for e in s.slots(lambda a: t.read(a + 0x36, 8) == F.GRAHAM and
                                                     t.read(a + 0x80, 32) & ~1 == h)]
    ok = s.room(9, 4, 40, 120)
    s.run(40)
    t.keys("RIGHT")
    s.run(60)
    for i in range(700):
        if i % 20 == 0:
            s.keep_hp()
        t.keys("A" if i % 8 < 2 else "none")
        t.run(1)
    t.keys("none")
    res["entered"] = ok
    res["phases"] = []

    def phase(name):
        r = {"phase": name}
        r["slots_used"], r["enemies_live"] = s.enemies()
        r.update(s.window(F.fight_keys, 300))
        if prof:
            r["prof"] = s.prof_window(F.fight_keys, 48, "graham-" + name)
        s.shot("graham-" + name)
        res["phases"].append(r)
        print(r, flush=True)
    res["form1_at_start"] = len(parts(f1))
    phase("1")
    # his first form: what sub_080D4C98 writes on a lethal hit, until his second form's hands are there
    seen = []
    for i in range(900):
        s.keep_hp() if i % 20 == 0 else None
        if parts(hand):
            break
        for a in parts(f1):
            st = t.read(a + 0x0A, 8)
            if st not in (3, 5):
                if not t.read(a + 0x16, 16) & 2:
                    t.write(a + 0x16, 16, t.read(a + 0x16, 16) | 2)
                    t.write(a + 0x0A, 8, 3)
                else:
                    t.write(a + 0x0A, 8, 5)
                t.write(a + 0x0B, 8, 0)
                t.write(a + 0x0C, 8, 0)
                seen.append((i, st))
        t.keys("A" if i % 8 < 2 else "none")
        t.run(1)
    t.keys("none")
    res["form1_writes"] = seen[:8]
    res["form2_at"] = len(parts(hand))
    s.run(60)
    phase("2")
    for a in parts(hand):
        for o, b, v in ((0x34, 16, 0), (0x0A, 8, 0xF0), (0x0B, 8, 0), (0x0C, 8, 0)):
            t.write(a + o, b, v)
    s.run(120)
    res["core_at"] = len(parts(core))
    phase("3")


def main():
    hero, group = sys.argv[1], sys.argv[2]
    tag = sys.argv[3] if len(sys.argv) > 3 else "%s-%s" % (hero, group)
    prof = os.environ.get("PROF") == "1"
    s = F.Sess(hero, tag, timeout=int(os.environ.get("TIMEOUT", "110")))
    res = {"hero": hero, "group": group, "image": s.rom, "rooms": []}
    try:
        s.start()
        if group == "graham":
            graham(s, res, prof)
        elif group in ROOMS:
            rooms(s, ROOMS[group], res, prof)
        else:
            lst = []
            for spec in os.environ["ROOMS"].split(","):
                sr, x, y = spec.split(":")
                a, b = sr.split("-")
                lst.append((int(a), int(b), int(x), int(y)))
            rooms(s, lst, res, prof)
    finally:
        res["problems"] = s.P
        res["wall"] = round(F.time.time() - s.t0, 1)
        s.close()
        F.dump(os.path.join(s.out, "result.json"), res)
    print("problems", s.P, "wall", res["wall"])


if __name__ == "__main__":
    main()
