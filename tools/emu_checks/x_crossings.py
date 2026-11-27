"""The lead's default crossing ends (2026-11-21) walked both ways by both heroes (docs/design/m14-crossings.md, lane X
of round R1): every Aria area transition, the numbered tubes between sectors and the six main sector elevators.

Each check builds an image with both hook units, the hero units (no test unit), a cold-boot arrival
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
                        (pose 57), as after a vanilla ride (m2-boundaries-elevators.md 3); and (lane PC, 2026-11-22,
                        m15-playtest-seed.md 3: the lead's "starts on the elevator pad phasing into the top of the
                        elevator station") the start and the scene as Fusion's own ride has them (mf RoomLoad, and
                        Fusion's rides into Main Deck room 26 and Sector 4 room 27, measured): at the fade-in the hero
                        is three blocks beyond the door's exit along the ride (the ROM's door table; within 8 units,
                        the two frames Fusion's own ride has run by then), and the camera shows the door's exit (vanilla
                        sets it with her there, then moves her); from the fade-in to the stop the camera's x never
                        changes and the hero is on the screen or just beyond its edge (screen y -48 to 208 px);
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
             (world_links.check with the seed's groups, rule W7 on vanilla and the MARS demo base, crossings.py), has
             no orphan, links every castle boundary whole (both its ends, round R2), is coupled and strongly
             connected; the mix of station-castle, station-station and castle-castle pairs per preset is recorded;
             each preset's seed 1 makes the build's tables; the "all" seed builds an image.

Round R2 (lane X2, docs/design/m14-crossings.md 8; the lead's two-way castle crossings and "everything"):
x-nbr-HERO        the 32 neighbour-door ends (nbr-SS-RR-side: the neighbour room's door into a transition room), in
                  one tour alternating the left and right neighbours (W4). Arrival: in the neighbour room the ROM's
                  door record names, with that record's camera (+48 in y, as every entry), the room's own sector/room
                  bytes, at the door's edge (x 236 walking left, 4 walking right) at y 111 (a vanilla walk out of the
                  transition room leaves y as it was: 111 in all 32, measured, tools/spikes/x2-neighbour-ends),
                  facing away from the door. Walk: a few steps into the room, then back through the door (its
                  wooden door opens) into the crossing.
x-back-HERO       turning straight back returns the hero where he was: two sessions on coupled links (a seed's shape):
                  from a transition room out through its left door into a neighbour's door and straight back, then
                  out through its right door into a main elevator (the mixed form) and straight back; and from a
                  neighbour's door into a tube and straight back. Each return lands at the end he left by.
x-passages-HERO   the six one-block passage ends, each followed by castle ends (so every hop changes engine). Arrival
                  at Fusion's door position: Samus in the morph ball pose (13), Soma crouched (his unit's move 1).
                  Walk: Samus rolls in and back out; Soma slides (DOWN+A) in, turns crouched and slides back out.
x-lab-HERO        the Restricted Lab elevator's two ends (as the main elevators: riding in, stopped facing the
                  screen, a walk, ridden out) and the AQA-ARC side link's two ends (as the tubes).
x-passages-HERO-mars-demo, x-lab-HERO-mars-demo  the same on the seeded MARS base.
x-passage-stuck   (and -mars-demo) the lead's answer 1 of 2026-11-22: Soma in the playtest mode's image (his grant the
                  back-dash only; no Skeleton Blaze, no Giant Bat in his record) arrives by a real hand-over in each of
                  the four passage ends a seed may link: stuck (holding the way in does not move him), DOWN+A slides
                  him on until he stands out of the passage, and back at its mouth DOWN+A does not take him in again.

Mutations (X_MUTATE, built into the image under the check's own folder, never a source file):
  aria-cur      every Aria arrival record of the tour writes the next room number as its current room (as the old
                dance-hall-03-23 record writes its neighbour's): x-aria-* must fail (the bytes are judged against the
                ROM's room key).
  tube-door     every tube arrival record of the tour names another door of its room (Fusion places the hero
                there, not at the tube): x-tubes-* must fail (positions are judged against the ROM's door table).
  elev-noride   AOF_FUSION_TEST_NO_ELEVATOR_ARRIVAL: no ride-in after a hand-over (the hero stands mid-shaft and the
                exit hook takes her straight back): x-elevators-* fails.
  elev-early    AOF_FUSION_TEST_ELEVATOR_EARLY_MOVE: the ride-in's three-block move made before the camera is set,
                as before 2026-11-22 (the lead's playtest note): x-elevators-* fails on the camera and the scene.
  options-facing (x-options) world_links' matching ignores facing (any two ends may pair): the world rules
                (W4) must refuse the tables.
  options-oneway (x-options) the pool leaves out the neighbours' doors (R1's one-way castle neighbours): every
                table with a castle link must be refused (an orphan per linked room door).
  nbr-cam       every neighbour-door arrival record of the tour gives the camera 256 px lower: x-nbr-* must fail (the
                camera is judged against the ROM's door record).
  nbr-exit      every neighbour-door exit record of the tour names no door (the table's door field 0): walking back
                through the neighbour's door is then vanilla (into the transition room), x-nbr-* must fail.
  back-oneway   x-back-*: the turn-back link of the first pair leads to another end (R1's one-way neighbour): the
                return must fail.
  passage-stand AOF_FUSION_TEST_PASSAGE_STANDING and SOMA_MUT_ARRIVE_STANDING: Samus arrives standing in a passage
                (the fix of m2-boundaries-fusion 3 undone), and Soma standing (his crouched arrival under a low ceiling
                undone): x-passages-samus and x-passages-soma must fail.
  stuck-noslide SOMA_MUT_PASSAGE_STUCK: no slide out of a passage without the souls (as before the lead's answer):
                x-passage-stuck must fail at the slide out.
  stuck-anywhere SOMA_MUT_PASSAGE_SLIDE_ANY: the free slide wherever he crouches without the souls, not only when
                stuck: x-passage-stuck must fail at the re-entry.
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
WATCH += [(P + 0x42, 16), (P + 0x46, 16)]      # Aria's player screen x, y (the neighbour-door ends' placement)
W_TOK, W_GS, W_MENU, W_PRIO, W_PUPD, W_HP, W_AROOM, W_FMODE, W_FSUB, W_FAREA, W_FROOM, W_POSE, W_XING, W_PX, W_PY = \
    range(15)
HEROES = ("samus", "soma")
MUTATIONS = ("aria-cur", "tube-door", "elev-noride", "elev-early", "options-facing", "options-oneway", "nbr-cam",
             "nbr-exit", "back-oneway", "passage-stand", "stuck-noslide", "stuck-anywhere", "cem-x")
SIDE_LINK = "s4-s5-tube-"                     # the AQA-ARC side link's end names (group side-link)
SOMA_MOVE = 0x03006023                        # the Soma unit's move: 0 normal, 1 crouched, 2 sliding (soma.c)
F_CAM_X, F_CAM_Y = 0x03001228, 0x0300122A     # mf gBg1XPosition, gBg1YPosition (the camera; units of 1/4 px)
RIDE_IN = 3 * BLOCK                           # mf RoomLoad: a rider moved BLOCK_TO_SUB_PIXEL(3) back along the ride
RIDE_SLACK = 8                                # two frames of the ride (4 units a frame): Fusion's own has run them by
                                              # its fade-in (Main Deck room 26: 1591 = exit 1407 + 192 - 8, measured)
SCREEN_Y = (-64, 224)                         # px: the hero on the screen or within 64 px of its edge (Fusion's own
                                              # ride in starts at 205.75 riding up and -30.25 riding down, measured)
EXIT_MARGIN = 8 * 4                           # one tile (units) around the screen for the door's exit at the fade-in
                                              # (Fusion's own: 159.75 px down in Main Deck room 26, measured)
X_AT = {"left": 4, "right": 236}              # an Aria door entry's settled screen x at a left / right edge
Y_DOOR = 111                                  # the y a vanilla walk out of a transition room keeps (all 32, measured)


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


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
    out = {}
    for e in aria_bounds.ends():
        out["aria/" + aria_bounds.name(e)] = {"walks_into": rooms[e["other"]], "cur": [e["room_key"][0],
                                                                                      e["room_key"][1]]}
        # the neighbour-door end of this side: the room the transition room's door leads to, that door record's
        # camera (+48 in y on entry), the neighbour's own room key, walking away from the transition room
        cam = e["door"]["dest_camera"]
        out["aria/" + aria_bounds.nbr_name(e)] = {
            "room": e["door"]["dest"], "camera": [cam[0], cam[1] + 48], "cur": list(e["neighbour"]),
            "facing_left": e["side"] == "left", "x": X_AT["right" if e["side"] == "left" else "left"], "y": Y_DOOR}
    # batch 14: the Cemetery's two ends, each at its own door walking in: the camera of the door that leads there
    # (+48), the room's own key, the edge's x and y 111 (what a vanilla walk through those doors leaves, measured:
    # tools/spikes/x2-neighbour-ends/cemetery_measure.py)
    g = aria_bounds.cemetery_gate()
    for me, other in (("inner", "outer"), ("outer", "inner")):
        e, o = g[me], g[other]
        cam = o["door"]["dest_camera"]
        out["aria/" + aria_bounds.cem_name(e)] = {
            "room": e["header"], "camera": [cam[0], cam[1] + 48], "cur": list(e["room"]),
            "facing_left": e["side"] == "right", "x": X_AT[e["side"]], "y": Y_DOOR}
    return out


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


def tour_nbr():
    """One tour of the 32 neighbour-door ends: a left neighbour's door (walked out of rightwards) then a right
    neighbour's door (walked into rightwards), and so on (W4)."""
    ends = _ends_of(("transition", "forbidden"))
    by = {e["name"]: e for e in ends}
    ls = sorted(e["name"] for e in ends if e["class"] == "neighbour" and e["key"][2] == "left")
    rs = sorted(e["name"] for e in ends if e["class"] == "neighbour" and e["key"][2] == "right")
    rs = rs[1:] + rs[:1]                  # no hop from a room's left neighbour to its own right neighbour
    order = [n for pair in zip(ls, rs) for n in pair]
    assert _cycle_ok(order, by), order
    return order, by


def _bridged(fusion, castle):
    """A W4 cycle through the Fusion ends `fusion` (in order), each followed by one castle end it faces, or two where
    the next Fusion end walks out the same way as the castle end does. Castle ends come from `castle` (end dicts),
    each used once."""
    import world_links as W
    pool = list(castle)
    order = []

    def take(pred):
        for i, c in enumerate(pool):
            if pred(c):
                return pool.pop(i)
        raise AssertionError("no castle end left")
    for i, f in enumerate(fusion):
        g = fusion[(i + 1) % len(fusion)]
        order.append(f["name"])
        c = take(lambda c: W.facing_ok(f, c) and W.facing_ok(c, g)) if any(
            W.facing_ok(f, c) and W.facing_ok(c, g) for c in pool) else take(lambda c: W.facing_ok(f, c))
        order.append(c["name"])
        if not W.facing_ok(c, g):
            order.append(take(lambda d: W.facing_ok(c, d) and W.facing_ok(d, g))["name"])
    return order


def tour_everything(groups):
    """The Fusion ends of `groups` (passages; or the lab elevator and the side link), each bridged into the castle by
    neighbour-door ends (the cheapest castle ends to walk)."""
    fus = _ends_of(groups)
    castle = [e for e in _ends_of(("transition", "forbidden")) if e["class"] == "neighbour"]
    order = _bridged(fus, castle)
    by = dict({e["name"]: e for e in castle}, **{e["name"]: e for e in fus})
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
        # A frame can end inside the kernel's byte stores of the token (the id in place, the check byte not yet:
        # C.handover_row): a few frames more, one at a time, until the complete word, which must come.
        for _ in range(4):
            ho, mid = C.handover_row([r["v"][W_TOK] for r in rows], rec["id"])
            if ho is not None or not mid:
                break
            more, _ = t.frames(1, WATCH)
            rows += more
        while len(rows) < maxf and not any(r["lit"] and not (cold and r["white"]) for r in rows[-2:]) \
                and any((r["v"][W_TOK] & 0xFFFFFF) == want for r in rows):
            more, _ = t.frames(2, WATCH)
            rows += more
        ho, mid = C.handover_row([r["v"][W_TOK] for r in rows], rec["id"])
        res = {"handover_frames": None}
        if mid:
            res["token_mid_store"] = mid + (["0x%06X" % want] if ho is not None else [])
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
        self.last_rows = rows[ho:]           # from the hand-over on (the placement frame of an Aria end)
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

    # -- Aria neighbour-door end (round R2)
    def nbr_arrive(self, rec, rows, name):
        t = self.t
        met = any(r["v"][W_GS] == GS_IN_GAME and r["v"][W_MENU] == 1 and r["v"][W_PRIO] >> 2 == 0 and r["v"][W_PUPD]
                  and r["v"][W_HP] > 0 for r in rows)
        if not met:
            for _ in range(40):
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
        # placed at the door's edge (the frame the room is set); then, where the room's wooden door stands, Aria walks
        # him through it (input held for about a second, door opening and closing) before he has control: settled
        # inside the room within 48 px of the edge (a vanilla walk out of the transition room finds that door open
        # and settles about 5 px in; m14-crossings.md 8)
        room = image_room(rf["room"])
        placed = next((r for r in getattr(self, "last_rows", []) if r["v"][W_AROOM] == room), None)
        st["placed"] = [sx(placed["v"][W_PX]), sx(placed["v"][W_PY])] if placed else None
        inward = -1 if rf["facing_left"] else 1
        st["settled_in"] = (st["px"][0] - rf["x"]) * inward
        checks = {"control": met, "hero": ok, "room": st["room"] == "0x%08X" % room,
                  "placed": st["placed"] == [rf["x"], rf["y"]], "settled_x": 0 <= st["settled_in"] <= 48,
                  "camera": st["camera"] == rf["camera"],
                  "facing": st["facing_left"] == rf["facing_left"], "cur_as_vanilla_entry": st["cur"] == rf["cur"]}
        return st, ["arrival: %s (%r, want %r)" % (k, st, rf) for k, v in checks.items() if not v]

    def nbr_walk_and_exit(self, rec, name, nxt, steps=12):
        """A few steps into the neighbour room, then back through its door into the transition room's side: the
        crossing."""
        t = self.t
        inward = "LEFT" if rec["facing"] else "RIGHT"
        outward = "RIGHT" if inward == "LEFT" else "LEFT"
        sign = -1 if inward == "LEFT" else 1
        room0, tok0 = t.read(C.A_ROOM), t.read(TOKEN) & 0xFFFFFF
        x0 = sx(t.read(P + 0x42, 16)) + t.read(A_CAM_X, 16)
        t.keys(inward)
        t.run(steps)
        t.keys("none")
        t.run(4)
        x1 = sx(t.read(P + 0x42, 16)) + t.read(A_CAM_X, 16)
        res, problems = {"walked": (x1 - x0) * sign}, []
        if res["walked"] < 8:
            problems.append("walk: %d px into the neighbour room (want 8 or more)" % res["walked"])
        if t.read(C.A_ROOM) != room0 or (t.read(TOKEN) & 0xFFFFFF) not in (0, tok0):
            problems.append("walk: left the neighbour room or handed over")
        # back to the door, jumping now and then: where the door stands on a step (04-16's door into 00-34 is 32 px
        # above the floor the walk-through drops him to), as a player would
        met, fr = False, None
        for i in range(24):
            t.keys(outward + "+A" if i % 3 == 2 else outward)
            m, f = t.until(12, C.A_MENU, 8, "==", 3)
            if m:
                met, fr = True, f
                break
        t.keys("none")
        res["exit_trigger_frame"] = fr
        if not met:
            problems.append("exit: the neighbour's door never triggered")
        return res, problems

    # -- Fusion one-block passage end (round R2)
    def passage_arrive(self, rec, rows, name):
        exp = fusion_door_facts(rec, self.rom_fusion)
        placed, playing = self.fusion_place(rec, rows)
        ok, on = self.hero_ok("fusion")
        move = self.t.read(SOMA_MOVE, 8)
        for _ in range(15):          # his unit sets him up on its first update in play, a few frames after this
            if self.hero != "soma" or move in (1, 2):
                break
            self.t.run(2)
            move = self.t.read(SOMA_MOVE, 8)
        st = {"placed": placed, "soma_switch": on, "soma_move": move,
              "expected": {k: exp[k] for k in ("x", "y", "inward")}}
        if placed is None or not playing:
            return st, ["arrival: never in play in area %d room %d" % (rec["area"], rec["room"])]
        checks = {"hero": ok, "door": placed["door"] == rec["door"], "x": placed["x"] == exp["x"],
                  "y": placed["y"] == exp["y"]}
        if self.hero == "samus":
            checks["ball_pose"] = placed["pose"] == POSE_BALL
        else:
            checks["crouched_or_sliding"] = move in (1, 2)
        return st, ["arrival: %s (%r)" % (k, st) for k, v in checks.items() if not v]

    def passage_walk_and_exit(self, rec, name, nxt):
        """Samus rolls a block into the tunnel and back out; Soma turns crouched and slides back out (DOWN+A). Short
        on purpose: three of the six passages are one-way past their mouth in Fusion's own design (crumble blocks,
        port-terrain-fit.md 2), so going further in would leave no way back to the door."""
        t = self.t
        exp = fusion_door_facts(rec, self.rom_fusion)
        inward = exp["inward"]
        outward = "RIGHT" if inward == "LEFT" else "LEFT"
        sign = 1 if inward == "RIGHT" else -1
        x0 = t.read(F_X, 16)
        far = x0
        if self.hero == "samus":
            t.keys(inward)
            for _ in range(3):
                t.run(2)
                far = max(far, t.read(F_X, 16)) if sign > 0 else min(far, t.read(F_X, 16))
            t.keys("none")
            t.run(4)
        res = {"walked": (far - x0) * sign}
        problems = []
        if t.read(F_ROOM, 8) != rec["room"]:
            problems.append("walk: left the passage's room")
        if self.hero == "samus":
            t.keys(outward)
            met, fr = t.until(600, F_XING, 32, "!=", 0)
        else:
            met, fr = False, None
            for i in range(40):
                t.keys("DOWN+A+" + outward if i % 2 == 0 else "DOWN+" + outward)
                t.run(2 if i % 2 == 0 else 12)
                if t.read(F_XING) != 0:
                    met, fr = True, i
                    break
        t.keys("none")
        res["exit_frame"] = fr
        if not met:
            problems.append("exit: back through the passage never reached the exit hook")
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
            if SIDE_LINK in name and (far - x0) * sign >= 3 * BLOCK:
                break           # the side link's rooms are large (64 and 49 blocks): three blocks in, then back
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
        ride = []                                   # (sub1, pose, y, camera x, camera y) from the fade-in on
        for _ in range(650):
            s = {"mode": t.read(F_MODE, 16), "sub1": t.read(F_SUB1, 16), "area": t.read(F_AREA, 8),
                 "room": t.read(F_ROOM, 8), "pose": t.read(F_POSE, 8), "x": t.read(F_X, 16), "y": t.read(F_Y, 16),
                 "cam_x": t.read(F_CAM_X, 16), "cam_y": t.read(F_CAM_Y, 16)}
            here = s["mode"] == F_IN_GAME and (s["area"], s["room"]) == (rec["area"], rec["room"])
            if here and placed is None:
                placed = s
            if here and s["pose"] == POSE_RIDING:
                riding = riding or s
            if here:
                ride.append((s["sub1"], s["pose"], s16(s["y"]), s["cam_x"], s["cam_y"]))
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
        if placed["pose"] == POSE_RIDING:
            st["scene"], p = self.elevator_scene(rec, placed, ride)
            problems += p
        return st, problems

    def elevator_scene(self, rec, placed, ride):
        """Lane PC (m15-playtest-seed.md 3): the start and the scene of a ride in, against Fusion's own ride (the door's
        exit from the ROM; mf RoomLoad sets the camera with the rider at the exit and then moves her three blocks back
        along the ride; Fusion's own rides into Main Deck room 26 and Sector 4 room 27 measured so, the camera's x
        unchanged through the ride). Returns (facts, problems)."""
        exp = fusion_door_facts(rec, self.rom_fusion)
        ex, ey = exp["x"], s16(exp["y"])
        start = ey + (RIDE_IN if exp["door_bottom"] else -RIDE_IN)
        y0, cx0, cy0 = s16(placed["y"]), placed["cam_x"], placed["cam_y"]
        riding = [r for r in ride if r[1] == POSE_RIDING]
        scr_y = [(r[2] - r[4]) / 4 for r in riding]
        facts = {"exit": [ex, ey], "start_wanted": start, "start": y0, "camera_at_fade_in": [cx0, cy0],
                 "exit_on_screen_px": [(ex - cx0) / 4, (ey - cy0) / 4], "camera_x_seen": sorted({r[3] for r in riding}),
                 "hero_screen_y": [min(scr_y), max(scr_y)] if scr_y else None, "frames_riding": len(riding)}
        problems = []
        if abs(y0 - start) > RIDE_SLACK:
            problems.append("arrival: the ride starts at y %d, not three blocks beyond the door's exit (%d)"
                            % (y0, start))
        m = EXIT_MARGIN
        if not (-m <= ex - cx0 <= 240 * 4 + m and -m <= ey - cy0 <= 160 * 4 + m):
            problems.append("arrival: the camera (%d, %d) at the fade-in does not show the door's exit (%d, %d)"
                            % (cx0, cy0, ex, ey))
        if len(facts["camera_x_seen"]) > 1:
            problems.append("arrival: the camera's x moved during the ride (%s)" % facts["camera_x_seen"])
        if scr_y and (min(scr_y) < SCREEN_Y[0] or max(scr_y) > SCREEN_Y[1]):
            problems.append("arrival: the hero rode off the screen (screen y %.1f to %.1f px)" % tuple(
                facts["hero_screen_y"]))
        return facts, problems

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

    def leave(self, how, name, by):
        """x-back: leave the end the hero stands at. "across": hold the way he faces until a door triggers (an Aria
        transition room's other door); "back": turn straight round and leave through the end he arrived by."""
        t = self.t
        rec = self.recs[name]
        kind = self.kind(name, by)
        if kind in ("aria", "nbr"):
            inward = "LEFT" if rec["facing"] else "RIGHT"
            key = inward if how == "across" else ("RIGHT" if inward == "LEFT" else "LEFT")
            t.keys(key)
            met, _ = t.until(600, C.A_MENU, 8, "==", 3)
            t.keys("none")
            return [] if met else ["leave (%s): no door triggered" % how]
        if kind == "tube":
            exp = fusion_door_facts(rec, self.rom_fusion)
            t.keys("RIGHT" if exp["inward"] == "LEFT" else "LEFT")
            met, _ = t.until(600, F_XING, 32, "!=", 0)
            t.keys("none")
            return [] if met else ["leave (back): the tube's door never reached the exit hook"]
        _, p = self.elevator_walk_and_exit(rec, name, None)
        return p

    def kind(self, name, by):
        e = by[name]
        if e["engine"] == "aria":
            return "nbr" if e.get("class") in ("neighbour", "area door") else "aria"
        if e["kind"] == "elevator":
            return "elevator"
        return "passage" if e.get("class") == "passage" else "tube"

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
            arrive = {"aria": self.aria_arrive, "tube": self.tube_arrive, "elevator": self.elevator_arrive,
                      "nbr": self.nbr_arrive, "passage": self.passage_arrive}[kind]
            hop["arrival"], p = arrive(rec, rows, name)
            hop["problems"] += p
            if shots:
                self.t.shot(os.path.join(self.out, "%s-%02d-%s.png" % (self.hero, i, name.split("/", 1)[1])))
            if i == len(visits) - 1 or hop["problems"]:
                break
            walk = {"aria": self.aria_walk_and_exit, "tube": self.tube_walk_and_exit,
                    "elevator": self.elevator_walk_and_exit, "nbr": self.nbr_walk_and_exit,
                    "passage": self.passage_walk_and_exit}[kind]
            hop["walk"], p = walk(rec, name, visits[i + 1])
            hop["problems"] += p
            if p:
                break
        return self.hops


def _image(tag, hero, order, base, out, defines=None):
    links = write_links(os.path.join(out, "links-%s.json" % tag), order)
    return C.build_variant("x-%s-%s%s" % (tag, hero, C.base_suffix(base)), units="all", hero_units=True,
                           cold_boot_arrival=order[0].replace("/", ":", 1),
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
    eng = "aria" if mut in ("aria-cur", "nbr-cam", "nbr-exit", "cem-x") else "fusion"
    lay = model[eng]
    table = unit_symbol(info, eng, eng + "_arrivals") & ~1
    offs = {f["name"]: f["offset"] for f in lay["arrival_layout"]}
    n = 0
    if mut == "nbr-exit":
        # the exits table: {u16 target; door}; the tour's neighbour-door exits get door 0, which no door record is
        xt = unit_symbol(info, eng, eng + "_exits") & ~1
        xoffs = {f["name"]: f["offset"] for f in lay["exit_layout"]}
        for i, x in enumerate(model[eng]["exits"]):
            if ("aria/" + x["name"]) in order and x["name"].startswith("nbr-"):
                at = xt - 0x08000000 + i * lay["exit_size"] + xoffs["door"]
                data[at:at + 4] = bytes(4)
                n += 1
        order = ()
    for name in order:
        rec = recs.get(name)
        if not rec or rec["engine"] != eng:
            continue
        at = table - 0x08000000 + (rec["local"] - 1) * lay["arrival_size"]
        if mut == "aria-cur":
            data[at + offs["cur_room"]] = (rec["cur_room"] + 1) & 0xFF
            n += 1
        elif mut == "nbr-cam":
            if name.startswith("aria/nbr-"):
                v = rec["cam_y"] + 256
                data[at + offs["cam_y"]:at + offs["cam_y"] + 2] = bytes([v & 0xFF, v >> 8])
                n += 1
        elif mut == "cem-x":
            # the Cemetery's arrivals at the other edge (x 4 and 236 swapped). A camera 256 px off, as nbr-cam, is
            # absorbed here: Aria clamps it to both rooms (measured, 2026-11-26)
            if name.startswith("aria/cem-"):
                v = (240 - rec["x"]) & 0xFFFF
                data[at + offs["x"]:at + offs["x"] + 2] = bytes([v & 0xFF, v >> 8])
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
    defines = {"AOF_FUSION_TEST_NO_ELEVATOR_ARRIVAL": 1} if mut == "elev-noride" else \
        {"AOF_FUSION_TEST_ELEVATOR_EARLY_MOVE": 1} if mut == "elev-early" else \
        {"AOF_FUSION_TEST_PASSAGE_STANDING": 1, "SOMA_MUT_ARRIVE_STANDING": 1} if mut == "passage-stand" else None
    for hero in heroes:
        for ti, order in enumerate(tours):
            tag = "%s%d" % (check.split("-")[1], ti)
            img, info = _image(tag + ("-mut-" + mut if defines else ""), hero, order, base, out, defines)
            if mut in ("aria-cur", "tube-door", "nbr-cam", "nbr-exit", "cem-x"):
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


def x_nbr(hero):
    order, by = tour_nbr()
    return run_tours("x-nbr-" + hero, [order], by, heroes=(hero,))


def tour_cemetery():
    """Batch 14: the Cemetery's two ends, each bridged by castle neighbour-door ends (W4)."""
    cem = _ends_of(("cemetery",))
    castle = [e for e in _ends_of(("transition", "forbidden")) if e["class"] == "neighbour"]
    order = _bridged(cem, castle)
    by = dict({e["name"]: e for e in castle}, **{e["name"]: e for e in cem})
    assert _cycle_ok(order, by), order
    return order, by


def x_cemetery(hero):
    order, by = tour_cemetery()
    return run_tours("x-cemetery-" + hero, [order], by, heroes=(hero,))


def x_passages(hero, base=None):
    order, by = tour_everything(("passage",))
    return run_tours("x-passages-%s%s" % (hero, C.base_suffix(base)), [order], by, base, heroes=(hero,))


def x_lab(hero, base=None):
    order, by = tour_everything(("lab-elevator", "side-link"))
    return run_tours("x-lab-%s%s" % (hero, C.base_suffix(base)), [order], by, base, heroes=(hero,))


# ---------------------------------------------------------------- turning straight back (round R2)

def back_plans():
    """The x-back sessions: (start end, coupled pairs, steps). A step is (how to leave the end the hero is at, the
    end he must arrive at): "across" walks across the transition room and out through its other door; "back" turns
    straight round and leaves through the end he arrived by."""
    import world_links as W
    castle = {e["name"]: e for e in _ends_of(("transition", "forbidden"))}
    tubes = {e["name"]: e for e in _ends_of(("tube",))}
    elev = {e["name"]: e for e in _ends_of(("elevator",))}
    t1 = "00-04"
    r_l, r_r = "aria/bound-%s-left" % t1, "aria/bound-%s-right" % t1
    n2 = "aria/nbr-07-38-left"                       # 08-20 (the Arena), its door into 07-38
    e1 = "fusion/md-s1-elev-s1"
    n3 = "aria/nbr-01-13-right"                      # 02-06 (Study), its door into 01-13
    g = next(n for n, e in sorted(tubes.items()) if W.facing_ok(castle[n3], e) and W.facing_ok(e, castle[n3]))
    by = dict(castle, **tubes, **elev)
    assert W.facing_ok(by[r_l], by[n2]) and W.facing_ok(by[n2], by[r_l]) and W.facing_ok(by[r_r], by[e1])
    a = {"start": r_r, "pairs": [(r_l, n2), (r_r, e1)],
         "steps": [("across", n2), ("back", r_l), ("across", e1), ("back", r_r)]}
    b = {"start": n3, "pairs": [(n3, g)], "steps": [("back", g), ("back", n3), ("back", g)]}
    return [a, b], by


def x_back(hero):
    out = C.out_dir("x-back-" + hero)
    mut = _mutation()
    plans, by = back_plans()
    recs = records()
    rom_aria = aria_rom_facts()
    rom_fusion = fusion_rom(None)
    res, problems = {"mutation": mut, "sessions": []}, []
    for si, plan in enumerate(plans):
        links = []
        for x, y in plan["pairs"]:
            links += [{"exit": x, "arrival": y}, {"exit": y, "arrival": x}]
        if mut == "back-oneway" and si == 0:
            # the first pair's way back leads elsewhere: R1's one-way neighbour
            links[1]["arrival"] = "aria/bound-07-38-left"
        path = os.path.join(out, "links-back%d.json" % si)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"comment": "TEST links of x_crossings.x_back: coupled pairs", "links": links}, f, indent=1)
        img, info = C.build_variant("x-back%d-%s" % (si, hero), units="all", hero_units=True,
                                    cold_boot_arrival=plan["start"].replace("/", ":", 1), cold_boot_hero=hero,
                                    links=path)
        t = T.Tracer(img, os.path.join(out, "scratch"), timeout=TIMEOUT)
        tour = Tour(t, out, hero, info, None, rom_aria, rom_fusion, recs)
        hops = tour.hops
        try:
            here = plan["start"]
            visits = [(None, here)] + list(plan["steps"])
            for i, (how, name) in enumerate(visits):
                if how is not None:
                    p = tour.leave(how, here, by)
                    hops[-1]["problems"] += p
                    if p:
                        break
                rec = recs[name]
                kind = tour.kind(name, by)
                hop = {"end": name, "kind": kind, "how": how, "id": "0x%04X" % rec["id"]}
                hops.append(hop)
                hop["cross"], p, rows = tour.cross(rec, cold=(i == 0), maxf=260 if i == 0 else 200)
                hop["problems"] = list(p)
                if hop["cross"]["handover_frames"] is None or any("no lit" in x for x in p):
                    break
                arrive = {"aria": tour.aria_arrive, "tube": tour.tube_arrive, "elevator": tour.elevator_arrive,
                          "nbr": tour.nbr_arrive}[kind]
                hop["arrival"], p = arrive(rec, rows, name)
                hop["problems"] += p
                t.shot(os.path.join(out, "%s-%d-%02d-%s.png" % (hero, si, i, name.split("/", 1)[1])))
                if hop["problems"]:
                    break
                here = name
        except RuntimeError as e:
            problems.append("%s session %d: %s" % (hero, si, e))
        finally:
            t.close()
        want = len(plan["steps"]) + 1
        done = sum(1 for h in hops if not h["problems"])
        res["sessions"].append({"plan": plan, "hops": hops, "passed": done, "of": want})
        for h in hops:
            problems += ["%s session %d %s: %s" % (hero, si, h["end"], x) for x in h["problems"]]
        if done != want and not any(h["problems"] for h in hops):
            problems.append("%s session %d: stopped after %d of %d" % (hero, si, len(hops), want))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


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
    patched = {}
    if mut == "options-facing":
        # the matching ignores facing (any two ends that are not partners may pair): the rules must refuse it
        patched["_compatible"] = W._compatible
        W._compatible = lambda x, y: x["key"] != y["key"] and x.get("partner") != y["key"] and (
            x["engine"] != "fusion" or y["engine"] != "fusion" or x["kind"] == y["kind"])
    if mut == "options-oneway":
        # the pool leaves out the neighbours' doors and keeps the room doors without them (R1's one-way neighbours)
        patched["_pool"] = W._pool

        def oneway(world_, cfg):
            pool, un = patched["_pool"](world_, cfg)
            return [e for e in pool if e.get("class") != "neighbour"], un
        W._pool = oneway
    fusion_roms = {"vanilla": verify_roms.verified_rom("fusion")}    # bytes; W7 per base
    if not C.base_missing("mars-demo"):
        import fusion_base
        fusion_roms["mars-demo"] = fusion_base.rom("mars-demo")
    try:
        for preset in W.PRESETS:
            facts = {"seeds": 0, "pairs": set(), "attempts_max": 0,
                     "kinds": {"station-castle": 0, "station-station": 0, "castle-castle": 0}, "station_castle": set()}
            for seed in range(1, 41):
                try:
                    doc = W.gen_options(world, {"preset": preset}, seed)
                except (W.WorldError, KeyError) as e:     # KeyError: a mutation's pool without partners
                    problems.append("%s seed %d: %s: %s" % (preset, seed, type(e).__name__,
                                                            str(e).splitlines()[0] if str(e) else ""))
                    continue
                errors, warnings = W.check(doc["links"], world, groups=doc["crossings"]["groups"])
                errors += ["warning: %s" % w for w in warnings]
                for name, rom in fusion_roms.items():
                    errors += W.exit_door_types(doc["links"], rom, name)
                if errors:
                    problems.append("%s seed %d: %s" % (preset, seed, errors[:3]))
                # round R2: coupled, and every castle boundary linked whole (no one-way door)
                to = {ln["exit"]: ln["arrival"] for ln in doc["links"]}
                if any(to.get(a) != x for x, a in to.items()):
                    problems.append("%s seed %d: a link without its way back" % (preset, seed))
                linked = {world.end("exit", x)["key"] for x in to}
                half = sorted(world.table[k]["label"] for k in linked if world.table[k].get("partner") not in linked)
                if half:
                    problems.append("%s seed %d: boundaries linked by one end only: %s" % (preset, seed, half[:2]))
                for k, n in doc["kinds"].items():
                    facts["kinds"][k] += n
                facts["station_castle"].add(doc["kinds"]["station-castle"])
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
            facts["station_castle"] = sorted(facts["station_castle"])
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
        for k, v in patched.items():
            setattr(W, k, v)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


# ---------------------------------------------------------------- Soma stuck in a passage (round R2, the lead's answer 1)

STUCK_ENDS = ("fusion/md-s2-passage-md", "fusion/md-s2-passage-s2", "fusion/md-s6-passage-md",
              "fusion/md-s6-passage-s6")       # the passage ends a seed may link (the after-Nettori version is not)
SOMA_ABIL = 0x03006022                         # the Soma unit's abilities: bit 1 the slide (soma.c SomaState +0x22)
SOMA_RECVALID = 0x03006122                     # hero.c SomaHero +2: his record was valid at the arrival


def stuck_walk(t, rec, rom_fusion):
    """After a passage arrival as Soma without the slide: (1) holding the way in does not move him (crouched, he only
    turns: stuck); (2) DOWN+A slides him on into the room until he stands (out of the passage); (3) walked back to
    the mouth, DOWN+A does not take him in again (he did not get in from outside)."""
    exp = fusion_door_facts(rec, rom_fusion)
    inward = exp["inward"]
    outward = "RIGHT" if inward == "LEFT" else "LEFT"
    sign = 1 if inward == "RIGHT" else -1
    st = {"abilities": t.read(SOMA_ABIL, 8), "record_valid": t.read(SOMA_RECVALID, 8), "inward": inward}
    problems = []
    if st["abilities"] & 2:
        problems.append("setup: he has the slide (abilities 0x%02X), not the playtest mode's grant" % st["abilities"])
    x0 = t.read(F_X, 16)
    t.keys(inward)
    t.run(30)
    t.keys("none")
    t.run(4)
    st["held_in"] = {"moved": (t.read(F_X, 16) - x0) * sign, "move": t.read(SOMA_MOVE, 8)}
    if abs(st["held_in"]["moved"]) > 4 or st["held_in"]["move"] != 1:
        problems.append("setup: not stuck: holding %s moved him %d (move %d)" % (
            inward, st["held_in"]["moved"], st["held_in"]["move"]))
    # Slide on until he stands. A long passage goes on through a vanilla door into the next room (0/55's runs into
    # 0/49), where he arrives crouched under the same ceiling: that is still the passage, so the slides go on there.
    slides, out = [], False
    floor_y = t.read(F_Y, 16)
    for _ in range(16):
        t.keys("DOWN+A+" + inward)
        t.run(2)
        t.keys("none")
        slid = False
        for _ in range(22):
            t.run(2)
            slid = slid or t.read(SOMA_MOVE, 8) == 2
        m = t.read(SOMA_MOVE, 8)
        s = {"room": t.read(F_ROOM, 8), "x": t.read(F_X, 16), "y": t.read(F_Y, 16), "move": m, "slid": slid}
        slides.append(s)
        if t.read(F_XING) or t.read(F_AREA, 8) != rec["area"]:
            break
        if m == 0:
            out = True
            break
        floor_y = s["y"]                    # crouched under the ceiling: the passage's floor
    st["slides"] = slides
    if t.read(F_XING) or t.read(F_AREA, 8) != rec["area"]:
        problems.append("slide out: crossed or left the area (%r)" % slides[-1])
        return st, problems
    if not out:
        problems.append("slide out: still not standing after %d presses of DOWN+A (%r)" % (len(slides), slides))
        return st, problems
    if not slides[0]["slid"]:
        problems.append("slide out: the first DOWN+A did not slide (%r)" % slides[0])
    same_room = slides[-1]["room"] == rec["room"]
    st["out_by"] = (t.read(F_X, 16) - x0) * sign if same_room else None
    if same_room and st["out_by"] < 64:
        problems.append("slide out: stands %d sub-pixels in from the arrival (want a block or more)" % st["out_by"])
    # Back in from outside: only where the mouth has a floor in front of it (he stands at the passage floor's
    # height). Where the passage opens high on a wall (three of the four), the slide out drops him to the floor below,
    # and no ground slide reaches the mouth (the mid-air slide still needs his own slide, soma.c); that is recorded,
    # not judged.
    if slides[-1]["y"] != floor_y or slides[-1]["room"] != slides[max(0, len(slides) - 2)]["room"]:
        st["re_entry"] = {"tried": False, "why": "no floor in front of the mouth: he stood at y %d in room %d, the "
                                                 "passage floor is y %d" % (slides[-1]["y"], slides[-1]["room"],
                                                                            floor_y)}
        return st, problems
    # back to the mouth: walk the way out until he stops (the wall over the passage)
    t.keys(outward)
    prev = None
    for _ in range(40):
        t.run(3)
        x = t.read(F_X, 16)
        if x == prev:
            break
        prev = x
    t.keys("none")
    t.run(4)
    xb = t.read(F_X, 16)
    st["mouth_x"] = xb
    if same_room and (x0 - xb) * sign > 0:
        problems.append("re-entry: walking back took him past the arrival (x %d, arrived at %d)" % (xb, x0))
    if t.read(F_Y, 16) != floor_y or t.read(SOMA_MOVE, 8) != 0:
        problems.append("re-entry: walking back to the mouth did not leave him standing at the passage floor (y %d,"
                        " floor %d)" % (t.read(F_Y, 16), floor_y))
        return st, problems
    deepest, slid = 0, False
    for _ in range(4):
        t.keys("DOWN+A+" + outward)
        t.run(2)
        t.keys("DOWN+" + outward)
        for _ in range(20):
            t.run(2)
            slid = slid or t.read(SOMA_MOVE, 8) == 2
            deepest = max(deepest, (xb - t.read(F_X, 16)) * sign)
        t.keys("none")
        t.run(6)
    st["re_entry"] = {"tried": True, "deepest": deepest, "slid": slid, "crossed": t.read(F_XING) != 0}
    if slid or deepest > 16 or st["re_entry"]["crossed"]:
        problems.append("re-entry: from outside he went into the passage (%r)" % st["re_entry"])
    return st, problems


def x_passage_stuck(base=None):
    """The lead's answer 1 (2026-11-22, m14-crossings.md 8.8): Soma in the playtest mode's image (no slide granted, no
    soul in his record) arrives by a real hand-over in each passage end a seed may link, gets out by sliding, and
    cannot slide back in from outside. One session per end: a castle neighbour door, linked both ways with the
    passage end, is the cold-boot arrival; walking back through it crosses into the passage."""
    check = "x-passage-stuck%s" % C.base_suffix(base)
    if base and C.base_unavailable(base):
        return C.base_unavailable(base)
    import world_links as W
    out = C.out_dir(check)
    mut = _mutation()
    defines = {"SOMA_MUT_PASSAGE_STUCK": 1} if mut == "stuck-noslide" else \
        {"SOMA_MUT_PASSAGE_SLIDE_ANY": 1} if mut == "stuck-anywhere" else None
    recs = records()
    rom_aria = aria_rom_facts()
    rom_fusion = fusion_rom(base)
    pas = {e["name"]: e for e in _ends_of(("passage",))}
    castle = [e for e in _ends_of(("transition", "forbidden")) if e["class"] == "neighbour"]
    res = {"base": base or "vanilla", "mutation": mut, "sessions": []}
    problems = []
    for pname in STUCK_ENDS:
        p = pas[pname]
        c = next(e for e in castle if W.facing_ok(e, p) and W.facing_ok(p, e))
        order = [c["name"], pname]
        links = write_links(os.path.join(out, "links-%s.json" % pname.split("/")[1]), order)
        img, info = C.build_variant("x-stuck-%s%s%s" % (pname.split("/")[1], "-mut-" + mut if defines else "",
                                                        C.base_suffix(base)),
                                    units="all", hero_units=True, samus_mode=True,
                                    cold_boot_arrival=c["name"].replace("/", ":", 1), cold_boot_hero="soma",
                                    links=links, defines=defines, **C.base_opts(base))
        t = T.Tracer(img, os.path.join(out, "scratch"), timeout=TIMEOUT)
        tour = Tour(t, out, "soma", info, base, rom_aria, rom_fusion, recs)
        sess = {"end": pname, "via": c["name"]}
        p_here = []
        try:
            crec, prec = recs[c["arrival"]], recs[p["arrival"]]
            sess["cold"], pr, rows = tour.cross(crec, cold=True, maxf=260)
            p_here += pr
            if not pr:
                sess["castle"], pr = tour.nbr_arrive(crec, rows, c["name"])
                p_here += pr
            if not p_here:
                sess["leave"], pr = tour.nbr_walk_and_exit(crec, c["name"], pname)
                p_here += pr
            if not p_here:
                sess["cross"], pr, rows = tour.cross(prec)
                p_here += pr
            if not p_here:
                sess["arrival"], pr = tour.passage_arrive(prec, rows, pname)
                p_here += pr
            if not p_here:
                sess["stuck"], pr = stuck_walk(t, prec, rom_fusion)
                p_here += pr
            t.shot(os.path.join(out, "%s.png" % pname.split("/")[1]))
        except RuntimeError as e:
            p_here.append(str(e))
        finally:
            t.close()
        sess["problems"] = p_here
        res["sessions"].append(sess)
        problems += ["%s: %s" % (pname, x) for x in p_here]
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"x-options": x_options}
for _b in (None, "mars-demo"):
    CHECKS["x-passage-stuck%s" % C.base_suffix(_b)] = (lambda b: lambda: x_passage_stuck(b))(_b)
for _h in HEROES:
    CHECKS["x-aria-" + _h] = (lambda h: lambda: x_aria(h))(_h)
    CHECKS["x-nbr-" + _h] = (lambda h: lambda: x_nbr(h))(_h)
    CHECKS["x-back-" + _h] = (lambda h: lambda: x_back(h))(_h)
    CHECKS["x-cemetery-" + _h] = (lambda h: lambda: x_cemetery(h))(_h)
    for _b in (None, "mars-demo"):
        CHECKS["x-tubes-%s%s" % (_h, C.base_suffix(_b))] = (lambda h, b: lambda: x_tubes(h, b))(_h, _b)
        CHECKS["x-elevators-%s%s" % (_h, C.base_suffix(_b))] = (lambda h, b: lambda: x_elevators(h, b))(_h, _b)
        CHECKS["x-passages-%s%s" % (_h, C.base_suffix(_b))] = (lambda h, b: lambda: x_passages(h, b))(_h, _b)
        CHECKS["x-lab-%s%s" % (_h, C.base_suffix(_b))] = (lambda h, b: lambda: x_lab(h, b))(_h, _b)
