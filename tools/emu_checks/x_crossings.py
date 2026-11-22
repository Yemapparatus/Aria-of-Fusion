"""The lead's default crossing ends (2026-11-21) walked both ways by both heroes (docs/design/m14-crossings.md, lane X
of round R1): every Aria area transition, the numbered tubes between sectors and the six main sector elevators.

Each check builds an image with both hook units, the hero units and the hero-probe test unit, a cold-boot arrival
into the first end of a tour and a TEST links file written into the check's folder: a cycle in which each end's
exit leads to the next end's arrival through a real kernel hand-over. Every link of a tour obeys the world rules'
facing (W4: the hero walks out of an end the way he walks into the next) and keeps one vanilla door per transition
room (W8), so the arrivals are the ones a seed makes. One tracer session per hero (mGBA 0.10.5, HLE BIOS, under 60
s). At every end of the tour, for the hero of that session:

  crossing  from the exit's trigger (Aria: the door's menu state 3; Fusion: the exit hook's mark) every frame is
            black until the arrival's first lit frame, the kernel token names the next end's arrival, the first lit
            frame is that end's engine in play, and the black lasts at most BUDGET frames (the crossing budget);
  arrival   the hero is the session's hero in that engine (Aria: slot 0 runs the Samus unit's update for Samus and
            not for Soma; Fusion: the Soma unit's switch byte is set for Soma and clear for Samus), in the end's room:
              Aria      at the door edge (x 4 or 236) at the height of Aria's own entry (y 111, the transition rooms'
                        floor, VERIFIED for Soma by aria-bounds), camera and current sector/room bytes as a vanilla
                        door entry leaves them (the ROM's room key, not the record), facing into the room;
              tube      at the position Fusion's own door load gives for that door (read from the ROM), standing;
              elevator  riding in (pose 23) when the room fades in, then stopped on the platform facing the screen
                        (pose 57), as after a vanilla ride (m2-boundaries-elevators.md 3);
  walk      Aria: holding the facing direction walks the hero across the transition room and through its other,
            vanilla door into the castle (the neighbour room of the ROM, no hand-over); then the other way, back
            through that door (and its wooden door) into the transition room and across it;
            tube: the hero walks along the tube room's corridor at least two blocks and back;
            elevator: the hero turns, walks along or off the platform and back onto it;
  exit      walking (riding: UP or DOWN) out through the end itself starts the crossing to the next end.

Each check walks one hero (the suffix -samus or -soma), so the two run side by side.
x-aria-HERO       all 32 ends of the 16 transition rooms, Aria to Aria, in two tours (each tour links one end of every
                  room; the second the other end): 2 sessions.
x-tubes-HERO      the 12 ends of the six numbered tubes, each followed by a castle end (14 rooms: two castle-to-castle
                  hops join the walk-left and walk-right tubes), so every hop changes engine.
x-elevators-HERO  the 12 ends of the six main elevators, each followed by a castle end (the mixed form, AD-38): every
                  elevator arrival comes after a hand-over from Aria (SP-24).
x-tubes-HERO-mars-demo, x-elevators-HERO-mars-demo  the same on the seeded MARS base (skipped without the MARS patch).
x-options    no emulator: every preset of world_links.py on today's data, 40 seeds each, passes the world rules
             (world_links.check with the seed's groups, rule W7 on vanilla and the MARS demo base, crossings.py) and
             is strongly connected; each preset's seed 1 makes the build's tables; the "all" seed builds an image.

Mutations (X_MUTATE, built into the image under the check's own folder, never a source file):
  aria-cur      every Aria arrival record of the tour writes the next room number as its current room (as the old
                dance-hall-03-23 record writes its neighbour's): x-aria-* must fail (the bytes are judged against the
                ROM's room key).
  tube-door     every tube arrival record of the tour names another door of its room (Fusion places the hero
                there, not at the tube): x-tubes-* must fail (positions are judged against the ROM's door table).
  elev-noride   AOF_FUSION_TEST_NO_ELEVATOR_ARRIVAL: no ride-in after a hand-over (the hero stands mid-shaft and the
                exit hook takes her straight back): x-elevators-* fails.
  options-facing (x-options) world_links' matching gives a walk-left Fusion end the castle end walked into
                rightwards (and the other way round): the world rules (W4) must refuse every such table.
"""
import json
import os
import sys

from . import _common as C
from .aria_crossing import TOKEN, tok_word, image_room, sx, P, A_PRIO, A_CAM_X, A_CAM_Y
from .samus_in_aria import unit_symbol

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import fusion_doors  # noqa: E402
import sram_trace as T  # noqa: E402
import verify_roms  # noqa: E402

TIMEOUT = 58
BUDGET = 60                                   # frames of black at a crossing (adventure_play's crossing budget)
GS_IN_GAME = 4
A_CUR = 0x0200009E                            # Aria's current sector, room (bytes)
F_MODE, F_SUB1, F_AREA, F_ROOM, F_DOOR = 0x03000BDE, 0x03000BE0, 0x0300002C, 0x0300002D, 0x0300002E
F_X, F_Y, F_POSE, F_XING = 0x0300125A, 0x0300125C, 0x03001245, 0x020334F0
SOMA_ON = 0x03006000                          # the Soma unit's switch (Fusion IWRAM; in Aria a sample buffer byte)
F_IN_GAME, F_FADE_IN, F_PLAYING = 1, 1, 2
POSE_STANDING, POSE_BALL, POSE_RIDING, POSE_FACING = 0, 13, 23, 57
BLOCK = 64
WATCH = [(TOKEN, 32), (C.A_GS, 8), (C.A_MENU, 8), (A_PRIO, 8), (C.A_PUPD, 32), (C.A_HP, 16), (C.A_ROOM, 32),
         (F_MODE, 16), (F_SUB1, 16), (F_AREA, 8), (F_ROOM, 8), (F_POSE, 8), (F_XING, 32)]
W_TOK, W_GS, W_MENU, W_PRIO, W_PUPD, W_HP, W_AROOM, W_FMODE, W_FSUB, W_FAREA, W_FROOM, W_POSE, W_XING = range(13)
HEROES = ("samus", "soma")
MUTATIONS = ("aria-cur", "tube-door", "elev-noride", "options-facing")


def _mutation():
    m = os.environ.get("X_MUTATE") or None
    if m and m not in MUTATIONS:
        raise ValueError("X_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


# ---------------------------------------------------------------- data

def records():
    """{"fusion/<name>" | "aria/<name>": arrival record with "id", "engine", "local"} from crossings/*.json."""
    out = {}
    for eng, bit in (("fusion", 0), ("aria", 0x8000)):
        with open(os.path.join(C.projconfig.ROOT, "crossings", eng + ".json"), encoding="utf-8") as f:
            doc = json.load(f)
        for i, a in enumerate(doc["arrivals"], 1):
            rec = {k: (int(v, 0) if isinstance(v, str) and v.startswith("0x") else v) for k, v in a.items()}
            rec.update({"id": bit | i, "local": i, "engine": eng})
            out[eng + "/" + a["name"]] = rec
    return out


def aria_rom_facts():
    """{"aria/bound-...": {"walks_into": header of the room behind the opposite door, "cur": [sector, room] a vanilla
    entry leaves}} from the ROM (tools/aria_bounds.py), never from the records."""
    import aria_bounds
    rooms = aria_bounds.aria_doors.Aria().rooms()
    return {"aria/" + aria_bounds.name(e): {"walks_into": rooms[e["other"]], "cur": [e["room_key"][0],
                                                                                    e["room_key"][1]]}
            for e in aria_bounds.ends()}


def fusion_rom(base):
    if base in (None, "vanilla"):
        return verify_roms.verified_rom("fusion")
    import fusion_base
    return fusion_base.rom(base)


def fusion_door_facts(rec, rom):
    """Where Fusion's door load puts the hero for the arrival door, and the door's shape (fusion_crossing)."""
    from .fusion_crossing import expected_arrival
    dr = fusion_doors.doors(rom, rec["area"])[rec["door"]]
    exp = expected_arrival(rec, None)
    exp.update({"x": dr["arrive_xy"][0], "y": dr["arrive_xy"][1], "door_bottom": dr["y"][0] >= 8,
                "inward": "LEFT" if dr["exit"][0] < 0 else "RIGHT"})
    return exp


# ---------------------------------------------------------------- tours

def _ends_of(world_group):
    import world_links as W
    world = W.World(W.load_raw())
    out = []
    for k, e in sorted(world.table.items()):
        if W.group_of(e) in world_group:
            out.append(dict(e, name=world.pref("exit", k), arrival=world.pref("arrival", k)))
    return out


def _cycle_ok(order, by):
    """W4 along the cycle: each end's out == the next end's in (elevators: any Aria side, the mixed form)."""
    import world_links as W
    for i, n in enumerate(order):
        x, y = by[n], by[order[(i + 1) % len(order)]]
        if not W.facing_ok(x, y):
            return False
    return True


def tours_aria():
    """Two tours; each links one end of every transition room, alternating walk-left and walk-right ends (W4), the
    second the ends the first left vanilla."""
    ends = _ends_of(("transition", "forbidden"))
    rooms = sorted({e["key"][1] for e in ends})
    half = len(rooms) // 2
    by = {e["name"]: e for e in ends}
    tours = []
    for flip in (False, True):
        lefts = [r for i, r in enumerate(rooms) if (i < half) != flip]
        rights = [r for i, r in enumerate(rooms) if (i < half) == flip]
        order = []
        for a, b in zip(lefts, rights):
            order += ["aria/bound-%s-left" % a, "aria/bound-%s-right" % b]
        assert _cycle_ok(order, by), order
        tours.append(order)
    return tours, by


def tour_tubes():
    """One tour: the six walk-left tube ends, each followed by the right-side end of a castle room (walked into
    leftwards), a castle-to-castle hop, the six walk-right tube ends each followed by a left-side castle end, and a
    castle hop back: 12 tube ends, 14 rooms, one end each."""
    tubes = _ends_of(("tube",))
    rooms = sorted({e["key"][1] for e in _ends_of(("transition", "forbidden"))})
    aria = {e["name"]: e for e in _ends_of(("transition", "forbidden"))}
    fl = [e["name"] for e in tubes if e["out"] == "left"]
    fr = [e["name"] for e in tubes if e["out"] == "right"]
    order = []
    for i, t in enumerate(fl):
        order += [t, "aria/bound-%s-right" % rooms[i]]
    order.append("aria/bound-%s-left" % rooms[12])
    for i, t in enumerate(fr):
        order += [t, "aria/bound-%s-left" % rooms[6 + i]]
    order.append("aria/bound-%s-right" % rooms[13])
    by = dict(aria, **{e["name"]: e for e in tubes})
    assert _cycle_ok(order, by), order
    return order, by


def tour_elevators():
    """One tour: the 12 elevator ends, each followed by one castle end (the mixed form takes either side; the rooms
    and sides are the ones tour_tubes leaves vanilla, where there are such, so the two tours together arrive at 26
    different castle ends)."""
    elev = _ends_of(("elevator",))
    aria = {e["name"]: e for e in _ends_of(("transition", "forbidden"))}
    rooms = sorted({e["key"][1] for e in aria.values()})
    used, _ = tour_tubes()
    sides = []
    for r in rooms:                       # prefer the side the tube tour did not arrive at
        side = "left" if "aria/bound-%s-right" % r in used else "right"
        sides.append("aria/bound-%s-%s" % (r, side))
    md = [e["name"] for e in elev if e["out"] == "down"]
    sec = [e["name"] for e in elev if e["out"] == "up"]
    order = []
    for i in range(6):
        order += [md[i], sides[2 * i], sec[i], sides[2 * i + 1]]
    by = dict(aria, **{e["name"]: e for e in elev})
    assert _cycle_ok(order, by), order
    return order, by


def write_links(path, order):
    links = [{"exit": order[i], "arrival": order[(i + 1) % len(order)]} for i in range(len(order))]
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"comment": "TEST links of tools/emu_checks/x_crossings.py: a tour, each end's exit to the next "
                              "end's arrival", "links": links}, f, indent=1)
    return path


# ---------------------------------------------------------------- one session

class Tour:
    def __init__(self, t, out, hero, info, base, rom_aria, rom_fusion, recs):
        self.t, self.out, self.hero, self.base = t, out, hero, base
        self.sm_update = unit_symbol(info, "samus", "sm_update")
        self.rom_aria, self.rom_fusion, self.recs = rom_aria, rom_fusion, recs
        self.hops = []

    # -- crossing: from an exit's trigger (or power-on) to the arrival's first lit frame
    def cross(self, rec, cold=False, maxf=200):
        """Phase 1: frames until the token word changes (the kernel's hand-over writes it); phase 2: two frames at a
        time until the first lit frame. Returns (facts, problems, rows from the first lit frame on)."""
        t = self.t
        want = tok_word(rec["id"])
        w0 = t.read(TOKEN)
        rows, _ = t.frames(maxf, WATCH, stop=(TOKEN, 32, "!=", w0))
        while len(rows) < maxf and not any(r["lit"] and not (cold and r["white"]) for r in rows[-2:]) \
                and any((r["v"][W_TOK] & 0xFFFFFF) == want for r in rows):
            more, _ = t.frames(2, WATCH)
            rows += more
        ho = next((i for i, r in enumerate(rows) if (r["v"][W_TOK] & 0xFFFFFF) == want), None)
        res = {"handover_frames": None}
        if ho is None:
            seen = sorted({"0x%06X" % (r["v"][W_TOK] & 0xFFFFFF) for r in rows})
            return res, ["no hand-over to 0x%04X (tokens seen %s)" % (rec["id"], seen)], rows
        aria = rec["engine"] == "aria"

        def in_play(r):
            if aria:
                return r["v"][W_GS] == GS_IN_GAME
            return r["v"][W_FMODE] == F_IN_GAME and r["v"][W_FAREA] == rec["area"] and r["v"][W_FROOM] == rec["room"]
        lit = next((i for i in range(ho, len(rows)) if rows[i]["lit"] and not (cold and rows[i]["white"])), None)
        problems = []
        if lit is None:
            return res, ["no lit frame within %d frames of the hand-over" % maxf], rows
        # The leaving engine fades out after its trigger (Fusion's exit hook starts the fade; Aria's door trigger comes
        # on a black frame). From the first black frame on, every frame must be black until the arrival's first lit
        # frame, and the hand-over must come inside that black (adventure_play.judge_window's rule).
        fb = next((i for i in range(0, ho + 1) if not rows[i]["lit"]), None) if not cold else 0
        if fb is None:
            problems.append("the screen was not black when the kernel handed over")
            fb = ho
        bad = [rows[i]["frame"] for i in range(fb, lit) if rows[i]["lit"] and not (cold and rows[i]["white"])]
        if bad:
            problems.append("lit frames inside the crossing's black: %s" % bad[:6])
        if not in_play(rows[lit]):
            problems.append("the first lit frame is not %s in play" % rec["engine"])
        res.update({"fade_out_frames": fb, "handover_frames": ho, "black_frames": lit - fb,
                    "first_lit": rows[lit]["frame"]})
        if not cold and lit - fb > BUDGET:
            problems.append("%d black frames at the crossing (budget %d)" % (lit - fb, BUDGET))
        return res, problems, rows[lit:]

    # -- the hero in play
    def hero_ok(self, engine):
        t = self.t
        if engine == "aria":
            upd = t.read(P)
            is_samus = upd == self.sm_update
            return (is_samus if self.hero == "samus" else (not is_samus and upd != 0)), "0x%08X" % upd
        on = t.read(SOMA_ON, 8)
        return (on == 0 if self.hero == "samus" else on == 1), on

    # -- Aria transition end
    def aria_arrive(self, rec, rows, name):
        t = self.t
        problems = []
        met = any(r["v"][W_GS] == GS_IN_GAME and r["v"][W_MENU] == 1 and r["v"][W_PRIO] >> 2 == 0 and r["v"][W_PUPD]
                  and r["v"][W_HP] > 0 for r in rows)
        if not met:
            for _ in range(30):
                t.run(3)
                if (t.read(C.A_GS, 8) == GS_IN_GAME and t.read(C.A_MENU, 8) == 1 and t.read(A_PRIO, 8) >> 2 == 0
                        and t.read(C.A_PUPD) and t.read(C.A_HP, 16) > 0):
                    met = True
                    break
        t.run(6)
        st = {"room": "0x%08X" % t.read(C.A_ROOM), "px": [sx(t.read(P + 0x42, 16)), sx(t.read(P + 0x46, 16))],
              "camera": [t.read(A_CAM_X, 16), t.read(A_CAM_Y, 16)], "facing_left": bool(t.read(P + 0x58, 8) & 0x40),
              "cur": [t.read(A_CUR, 8), t.read(A_CUR + 1, 8)]}
        ok, upd = self.hero_ok("aria")
        st["update"] = upd
        rf = self.rom_aria[name]
        want_left = bool(rec["facing"])
        checks = {"control": met, "hero": ok, "room": st["room"] == "0x%08X" % image_room(rec["room"]),
                  "x": st["px"][0] == rec["x"], "y": st["px"][1] == 111,
                  "camera": st["camera"] == [rec["cam_x"], rec["cam_y"] + 48],
                  "facing": st["facing_left"] == want_left, "cur_as_vanilla_entry": st["cur"] == rf["cur"]}
        problems += ["arrival: %s (%r)" % (k, st) for k, v in checks.items() if not v]
        return st, problems

    def aria_walk_and_exit(self, rec, name, nxt):
        """In through the room's vanilla door and back, then out through the end itself."""
        t = self.t
        problems, res = [], {}
        inward = "LEFT" if rec["facing"] else "RIGHT"
        outward = "RIGHT" if inward == "LEFT" else "LEFT"
        tok0 = t.read(TOKEN) & 0xFFFFFF
        t.keys(inward)
        met, fr = t.until(400, C.A_MENU, 8, "==", 3)
        if met:
            met, _ = t.until(120, C.A_MENU, 8, "==", 1)
        t.run(4)
        room = t.read(C.A_ROOM)
        res["walked_into"] = "0x%08X" % room
        want_room = image_room(self.rom_aria[name]["walks_into"])
        if not met or room != want_room:
            problems.append("walk in: not in the neighbour 0x%08X (at 0x%08X)" % (want_room, room))
        if (t.read(TOKEN) & 0xFFFFFF) not in (0, tok0):
            problems.append("walk in: the vanilla door started a hand-over")
        t.keys("none")
        t.run(8)
        if problems:
            return res, problems
        ok, upd = self.hero_ok("aria")
        if not ok:
            problems.append("walk in: the hero changed in the neighbour room (update %s)" % upd)
        t.keys(outward)
        met, _ = t.until(600, C.A_MENU, 8, "==", 3)
        if met:
            met, _ = t.until(120, C.A_MENU, 8, "==", 1)
        t.run(2)
        back = t.read(C.A_ROOM)
        res["walked_back_into"] = "0x%08X" % back
        if not met or back != image_room(rec["room"]):
            problems.append("walk back: not in the transition room again (at 0x%08X)" % back)
            t.keys("none")
            return res, problems
        met, fr = t.until(400, C.A_MENU, 8, "==", 3)
        t.keys("none")
        if not met:
            problems.append("exit: the end's door never triggered")
        res["exit_trigger_frame"] = fr
        return res, problems

    # -- Fusion tube end
    def fusion_place(self, rec, rows, maxf=120):
        """(placed state at the fade-in, playing reached) from the rows after the first lit frame and on."""
        t = self.t
        placed, playing = None, False
        for _ in range(maxf):
            s = {"mode": t.read(F_MODE, 16), "sub1": t.read(F_SUB1, 16), "area": t.read(F_AREA, 8),
                 "room": t.read(F_ROOM, 8), "door": t.read(F_DOOR, 8), "x": t.read(F_X, 16), "y": t.read(F_Y, 16),
                 "pose": t.read(F_POSE, 8)}
            if s["mode"] == F_IN_GAME and (s["area"], s["room"]) == (rec["area"], rec["room"]):
                if placed is None:
                    placed = s
                if s["sub1"] == F_PLAYING:
                    playing = True
                    break
            t.run(1)
        return placed, playing

    def tube_arrive(self, rec, rows, name):
        problems = []
        exp = fusion_door_facts(rec, self.rom_fusion)
        placed, playing = self.fusion_place(rec, rows)
        ok, on = self.hero_ok("fusion")
        st = {"placed": placed, "soma_switch": on, "expected": {k: exp[k] for k in ("x", "y", "inward")}}
        if placed is None or not playing:
            return st, ["arrival: never in play in area %d room %d" % (rec["area"], rec["room"])]
        checks = {"hero": ok, "door": placed["door"] == rec["door"], "x": placed["x"] == exp["x"],
                  "y": placed["y"] == exp["y"], "pose": placed["pose"] == POSE_STANDING}
        problems += ["arrival: %s (%r)" % (k, st) for k, v in checks.items() if not v]
        return st, problems

    def tube_walk_and_exit(self, rec, name, nxt):
        t = self.t
        exp = fusion_door_facts(rec, self.rom_fusion)
        inward = exp["inward"]
        outward = "RIGHT" if inward == "LEFT" else "LEFT"
        sign = 1 if inward == "RIGHT" else -1
        x0 = t.read(F_X, 16)
        t.keys(inward)
        far, still = x0, 0
        for _ in range(60):
            t.run(4)
            x = t.read(F_X, 16)
            if (x - far) * sign > 0:
                far, still = x, 0
            else:
                still += 1
                if still >= 6:
                    break
            if t.read(F_ROOM, 8) != rec["room"]:
                break
        res = {"walked": (far - x0) * sign}
        problems = []
        if res["walked"] < 2 * BLOCK:
            problems.append("walk: the hero went %d units into the room (want two blocks, %d)" % (res["walked"],
                                                                                                2 * BLOCK))
        if t.read(F_ROOM, 8) != rec["room"]:
            problems.append("walk: left the tube room")
        t.keys("none")
        t.run(4)
        t.keys(outward)
        met, fr = t.until(600, F_XING, 32, "!=", 0)
        t.keys("none")
        res["exit_frame"] = fr
        if not met:
            problems.append("exit: walking back never reached the tube (exit hook)")
        return res, problems

    # -- Fusion elevator end
    def elevator_arrive(self, rec, rows, name):
        t = self.t
        st, problems = {}, []
        placed = riding = None
        stopped = None
        for _ in range(650):
            s = {"mode": t.read(F_MODE, 16), "sub1": t.read(F_SUB1, 16), "area": t.read(F_AREA, 8),
                 "room": t.read(F_ROOM, 8), "pose": t.read(F_POSE, 8), "x": t.read(F_X, 16), "y": t.read(F_Y, 16)}
            here = s["mode"] == F_IN_GAME and (s["area"], s["room"]) == (rec["area"], rec["room"])
            if here and placed is None:
                placed = s
            if here and s["pose"] == POSE_RIDING:
                riding = riding or s
            if here and riding and s["sub1"] == F_PLAYING and s["pose"] != POSE_RIDING:
                stopped = s
                break
            t.run(1)
        ok, on = self.hero_ok("fusion")
        st.update({"placed": placed, "riding": riding, "stopped": stopped, "soma_switch": on})
        if placed is None:
            return st, ["arrival: never in area %d room %d" % (rec["area"], rec["room"])]
        if placed["pose"] != POSE_RIDING:
            problems.append("arrival: not riding when the room fades in (pose %d)" % placed["pose"])
        if stopped is None:
            problems.append("arrival: the ride never stopped")
        elif stopped["pose"] != POSE_FACING:
            problems.append("arrival: stopped in pose %d, not facing the screen (57)" % stopped["pose"])
        if not ok:
            problems.append("arrival: not the session's hero (Soma switch %r)" % on)
        return st, problems

    def elevator_walk_and_exit(self, rec, name, nxt):
        t = self.t
        exp = fusion_door_facts(rec, self.rom_fusion)
        flush = rec["area"] == 0                       # Main Deck platforms are flush with the floor
        frames = 30 if flush else 8
        x0, y0 = t.read(F_X, 16), t.read(F_Y, 16)
        t.keys("RIGHT")
        t.run(2)
        t.keys("none")
        t.run(20)
        t.keys("RIGHT")
        t.run(frames)
        t.keys("none")
        t.run(20)
        x1 = t.read(F_X, 16)
        t.keys("LEFT")
        for _ in range(120):
            t.run(1)
            if t.read(F_X, 16) <= x0:
                break
        t.keys("none")
        t.run(30)
        x2, y2 = t.read(F_X, 16), t.read(F_Y, 16)
        res = {"platform": [x0, y0], "walked_to": x1, "back_at": [x2, y2]}
        problems = []
        if x1 < x0 + (BLOCK if flush else 4):
            problems.append("walk: RIGHT did not walk the hero (x %d -> %d)" % (x0, x1))
        if abs(x2 - x0) > BLOCK // 2 or y2 != y0:
            problems.append("walk: not back on the platform (%d,%d; platform %d,%d)" % (x2, y2, x0, y0))
        key = "DOWN" if exp["door_bottom"] else "UP"
        res["ride_key"] = key
        t.keys(key)
        t.run(4)
        t.keys("none")
        met, fr = t.until(700, F_XING, 32, "!=", 0)
        res["exit_frame"] = fr
        if not met:
            problems.append("exit: %s on the platform never reached the exit hook" % key)
        return res, problems

    def kind(self, name, by):
        e = by[name]
        if e["engine"] == "aria":
            return "aria"
        return "elevator" if e["kind"] == "elevator" else "tube"

    def run(self, order, by, shots=True):
        """The tour: power-on into order[0], then every end once and order[0] again (resumed) at the end."""
        visits = order + [order[0]]
        for i, name in enumerate(visits):
            rec = self.recs[by[name]["arrival"]]
            kind = self.kind(name, by)
            hop = {"end": name, "kind": kind, "id": "0x%04X" % rec["id"]}
            self.hops.append(hop)
            hop["cross"], p, rows = self.cross(rec, cold=(i == 0), maxf=260 if i == 0 else 200)
            hop["problems"] = list(p)
            if hop["cross"]["handover_frames"] is None or any("no lit" in x for x in p):
                break
            arrive = {"aria": self.aria_arrive, "tube": self.tube_arrive, "elevator": self.elevator_arrive}[kind]
            hop["arrival"], p = arrive(rec, rows, name)
            hop["problems"] += p
            if shots:
                self.t.shot(os.path.join(self.out, "%s-%02d-%s.png" % (self.hero, i, name.split("/", 1)[1])))
            if i == len(visits) - 1 or hop["problems"]:
                break
            walk = {"aria": self.aria_walk_and_exit, "tube": self.tube_walk_and_exit,
                    "elevator": self.elevator_walk_and_exit}[kind]
            hop["walk"], p = walk(rec, name, visits[i + 1])
            hop["problems"] += p
            if p:
                break
        return self.hops


def _image(tag, hero, order, base, out, defines=None):
    links = write_links(os.path.join(out, "links-%s.json" % tag), order)
    return C.build_variant("x-%s-%s%s" % (tag, hero, C.base_suffix(base)), units="all", hero_units=True,
                           test_hooks="hero-probe", cold_boot_arrival=order[0].replace("/", ":", 1),
                           cold_boot_hero=hero, links=links, defines=defines, **C.base_opts(base))


def _mutate_records(img, info, order, recs, out, mut, rom_fusion):
    """A copy of the image whose arrival tables (the generated crossings_<engine>.s, linked into each hook unit) are
    broken for the tour's ends: aria-cur gives each Aria arrival the current-room byte of the next room number (as the
    old dance-hall-03-23 record does with its neighbour's); tube-door gives each tube arrival another door of the same
    room, so Fusion places the hero at that door."""
    with open(os.path.join(os.path.dirname(img), "gen", "crossings.json"), encoding="utf-8") as f:
        model = json.load(f)
    with open(img, "rb") as f:
        data = bytearray(f.read())
    eng = "aria" if mut == "aria-cur" else "fusion"
    lay = model[eng]
    table = unit_symbol(info, eng, eng + "_arrivals") & ~1
    offs = {f["name"]: f["offset"] for f in lay["arrival_layout"]}
    n = 0
    for name in order:
        rec = recs.get(name)
        if not rec or rec["engine"] != eng:
            continue
        at = table - 0x08000000 + (rec["local"] - 1) * lay["arrival_size"]
        if mut == "aria-cur":
            data[at + offs["cur_room"]] = (rec["cur_room"] + 1) & 0xFF
            n += 1
        else:
            doors = fusion_doors.doors(rom_fusion, rec["area"])
            other = next((i for i, d in enumerate(doors) if d["room"] == rec["room"] and i != rec["door"]), None)
            if other is not None and "-tube-" in name or (other is not None and name.endswith("west-tube")):
                data[at + offs["door"]] = other
                n += 1
    path = os.path.join(out, "mutated-%s-%s.gba" % (mut, os.path.basename(os.path.dirname(img))))
    with open(path, "wb") as f:
        f.write(data)
    return path, n


def run_tours(check, tours, by, base=None, heroes=HEROES):
    if base and C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = _mutation()
    recs = records()
    rom_aria = aria_rom_facts()
    rom_fusion = fusion_rom(base)
    res = {"base": base or "vanilla", "mutation": mut, "sessions": []}
    problems = []
    defines = {"AOF_FUSION_TEST_NO_ELEVATOR_ARRIVAL": 1} if mut == "elev-noride" else None
    for hero in heroes:
        for ti, order in enumerate(tours):
            tag = "%s%d" % (check.split("-")[1], ti)
            img, info = _image(tag + ("-mut-noride" if defines else ""), hero, order, base, out, defines)
            if mut in ("aria-cur", "tube-door"):
                img, n = _mutate_records(img, info, order, recs, out, mut, rom_fusion)
                res.setdefault("mutated_records", {})["%s-%d" % (hero, ti)] = n
            t = T.Tracer(img, os.path.join(out, "scratch"), timeout=TIMEOUT)
            tour = Tour(t, out, hero, info, base, rom_aria, rom_fusion, recs)
            try:
                hops = tour.run(order, by)
            except RuntimeError as e:
                hops = tour.hops
                problems.append("%s tour %d: %s" % (hero, ti, e))
            finally:
                t.close()
            done = sum(1 for h in hops if not h["problems"])
            want = len(order) + 1
            sess = {"hero": hero, "tour": ti, "order": order, "hops": hops, "passed": done, "of": want}
            res["sessions"].append(sess)
            for h in hops:
                problems += ["%s tour %d %s: %s" % (hero, ti, h["end"], p) for p in h["problems"]]
            if done != want and not any(h["problems"] for h in hops):
                problems.append("%s tour %d: stopped after %d of %d ends" % (hero, ti, len(hops), want))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


def x_aria(hero):
    tours, by = tours_aria()
    return run_tours("x-aria-" + hero, tours, by, heroes=(hero,))


def x_tubes(hero, base=None):
    order, by = tour_tubes()
    return run_tours("x-tubes-%s%s" % (hero, C.base_suffix(base)), [order], by, base, heroes=(hero,))


def x_elevators(hero, base=None):
    order, by = tour_elevators()
    return run_tours("x-elevators-%s%s" % (hero, C.base_suffix(base)), [order], by, base, heroes=(hero,))


# ---------------------------------------------------------------- the options on today's data (no emulator)

def x_options():
    import crossings
    import layout
    import world_links as W
    out = C.out_dir("x-options")
    mut = _mutation()
    raw = W.load_raw()
    world = W.World(raw)
    res, problems = {"mutation": mut, "presets": {}}, []
    if mut == "options-facing":
        # the matching gives a walk-left Fusion end the castle end walked into rightwards: the rules must refuse it
        orig = W._aria_side_for
        W._aria_side_for = lambda f: None if f["kind"] == "elevator" else ("left" if f["out"] == "left" else "right")
    fusion_roms = {"vanilla": verify_roms.verified_rom("fusion")}    # bytes; W7 per base
    if not C.base_missing("mars-demo"):
        import fusion_base
        fusion_roms["mars-demo"] = fusion_base.rom("mars-demo")
    try:
        for preset in W.PRESETS:
            facts = {"seeds": 0, "pairs": set(), "attempts_max": 0}
            for seed in range(1, 41):
                try:
                    doc = W.gen_options(world, {"preset": preset}, seed)
                except W.WorldError as e:
                    problems.append("%s seed %d: %s" % (preset, seed, str(e).splitlines()[0]))
                    continue
                errors, warnings = W.check(doc["links"], world, groups=doc["crossings"]["groups"])
                errors += ["warning: %s" % w for w in warnings]
                for name, rom in fusion_roms.items():
                    errors += W.exit_door_types(doc["links"], rom, name)
                if errors:
                    problems.append("%s seed %d: %s" % (preset, seed, errors[:3]))
                ok, conn = W.strongly_connected(doc["links"], world)
                if doc["links"] and not ok:
                    problems.append("%s seed %d: not strongly connected %r" % (preset, seed, conn))
                r2 = dict(raw, links=doc)
                try:
                    crossings.check_world(r2, crossings.resolve(r2, layout.load()))
                except crossings.CrossingError as e:
                    problems.append("%s seed %d: crossings.py refuses it: %s" % (preset, seed, e))
                facts["seeds"] += 1
                facts["pairs"].add(len(doc["pairs"]))
                facts["attempts_max"] = max(facts["attempts_max"], doc["attempt"])
                if seed == 1:
                    p = os.path.join(out, "%s-1.json" % preset)
                    with open(p, "w", encoding="utf-8") as f:
                        json.dump(doc, f, indent=1)
                    facts["seed1"] = os.path.relpath(p, C.projconfig.ROOT)
            facts["pairs"] = sorted(facts["pairs"])
            res["presets"][preset] = facts
        # The tables a build makes from each preset's seed 1 (crossings.generate, the build's own step), and one whole
        # image from the preset with the most links (every group: the passages and the Restricted Lab elevator too).
        for preset in W.PRESETS:
            p = os.path.join(out, "%s-1.json" % preset)
            if os.path.isfile(p):
                try:
                    model = crossings.generate(os.path.join(out, "gen-" + preset), layout.load(), links=p)
                    res["presets"][preset]["tables"] = len(model["links"])
                except crossings.CrossingError as e:
                    problems.append("%s: the build's tables refuse it: %s" % (preset, e))
        try:
            C.build_variant("x-options-all", units="all", hero_units=True, links=os.path.join(out, "all-1.json"))
            res["presets"]["all"]["image"] = "built"
        except Exception as e:      # noqa: BLE001
            problems.append("all: the image does not build: %s" % e)
    finally:
        if mut == "options-facing":
            W._aria_side_for = orig
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"x-options": x_options}
for _h in HEROES:
    CHECKS["x-aria-" + _h] = (lambda h: lambda: x_aria(h))(_h)
    for _b in (None, "mars-demo"):
        CHECKS["x-tubes-%s%s" % (_h, C.base_suffix(_b))] = (lambda h, b: lambda: x_tubes(h, b))(_h, _b)
        CHECKS["x-elevators-%s%s" % (_h, C.base_suffix(_b))] = (lambda h, b: lambda: x_elevators(h, b))(_h, _b)
