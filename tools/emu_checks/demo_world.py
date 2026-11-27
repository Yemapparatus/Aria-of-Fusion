"""The demo world's routes, as key presses (docs/design/m4-demo-world.md). Used by heroes_play (the checks `heroes` and
`heroes-mars`); no check of its own. Every step drives an adventure_play.Play, so every frame is judged.

The world (crossings/links-demo.json): riding UP on Sector 1's elevator (room 1/41) arrives in the castle's transition
room 00-04 at its left edge; leaving 00-04 by its left door rides down into 1/41. Starts (layout.json front_end
demo_start_arrival_samus / _soma): Samus rides into 1/41, Soma stands in the castle's first room 00-00.

The key sequences are the surveys' (docs/design/m4-survey-station.md, m4-survey-castle.md), walked there on cold-boot
images and here on the demo images from New. Positions on the station are Fusion's sub-pixels (64 a block); in the
castle they are room pixels.
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import aria_save as AS
from . import fusion_save as FS

LINKS = "crossings/links-demo.json"
F_X, F_Y, F_POSE = 0x0300125A, 0x0300125C, 0x03001245
SPOSE_USING_ELEVATOR = 23              # Samus's pose while an elevator carries her (also kept while Soma rides)
SPOSE_SAVING = 0x20                    # on a save pad, taken by it
A_SECTOR_ROOM = 0x0200009E             # Aria: current sector (low byte) and room (high byte)
A_P0, A_CAM_X = 0x020004E4, 0x0200A09A  # Aria: the player entity, the camera's x
S1_ELEV, S1_NAV, S1_SAVE = 41, 2, 1    # Sector 1 rooms: the elevator room, the navigation room, the save room
ROOM_0004, ROOM_0005, ROOM_0036, ROOM_0003, ROOM_0000 = (0, 4), (0, 5), (0, 36), (0, 3), (0, 0)


ABILITY_ON = 0x02013396                 # Aria: the ability souls switched on (bit n = ability soul n)


def starts():
    """The demo's start arrivals (layout.json front_end), as build_combined options."""
    with open(os.path.join(C.projconfig.ROOT, "layout.json"), encoding="utf-8") as f:
        fe = json.load(f)["front_end"]
    return {"start_arrival_samus": fe["demo_start_arrival_samus"], "start_arrival_soma": fe["demo_start_arrival_soma"],
            "soma_start": fe["demo_soma_start"]}


# ---------------------------------------------------------------- keys

def hold(p, keys, pred, maxf, fire=False):
    """Hold keys frame by frame until pred(row) or maxf frames. fire: B for 3 frames in every 12 (a shot or a swing:
    it opens the hatches on the way). Keys are released at the end. Returns the row that met pred, or None."""
    for n in range(maxf):
        k = keys
        if fire and (n // 3) % 4 == 0:
            k = "B" if keys == "none" else keys + "+B"
        p.keys(k)
        r = p.run(1)[0]
        if pred(r):
            p.keys("none")
            return r
    p.keys("none")
    return None


def f_room(p, room):
    t = p.t
    return lambda r: r["engine"] == "fusion" and r["f_sub"] == 2 and t.read(FS.ROOM, 8) == room


def f_x(p, op, x):
    t = p.t
    if op == ">=":
        return lambda r: r["f_sub"] == 2 and t.read(F_X, 16) >= x
    return lambda r: r["f_sub"] == 2 and t.read(F_X, 16) <= x


def a_room(t):
    v = t.read(A_SECTOR_ROOM, 16)
    return (v & 0xFF, v >> 8)


def a_x(t):
    return AP.AC.sx(t.read(A_P0 + 0x42, 16)) + t.read(A_CAM_X, 16)


def castle_walk(p, keys, n, tap=None, th=18, tr=6):
    """Hold keys up to n frames, tapping `tap` (held th frames, released tr) if given; stop when the castle room
    changes, release and let 50 frames pass (the door's fade). Returns True if the room changed."""
    t = p.t
    r0 = a_room(t)
    for i in range(n):
        k = keys
        if tap and i % (th + tr) < th:
            k = tap if keys == "none" else keys + "+" + tap
        p.keys(k)
        p.run(1)
        if a_room(t) != r0:
            p.keys("none")
            p.run(50)
            return True
    p.keys("none")
    return False


def castle_to_x(p, want, maxf=400):
    t = p.t
    for _ in range(maxf):
        x = a_x(t)
        if abs(x - want) <= 2:
            break
        p.keys("RIGHT" if x < want else "LEFT")
        p.run(1)
    p.keys("none")
    p.run(20)
    return abs(a_x(t) - want) <= 2


def statue(p):
    """At a statue: UP, then A through Aria's own prompts."""
    t = p.t
    p.press("UP", 4, 20)
    for _ in range(12):
        p.run(30)
        if t.read(C.A_LOCK, 8) != 0:
            p.press("A", 4, 20)
    p.run(60)


def station_to_x(p, want, tol, maxf=200):
    """Step LEFT or RIGHT a frame at a time until the hero's x is within tol sub-pixels of want."""
    t = p.t
    for _ in range(maxf):
        x = t.read(F_X, 16)
        if abs(x - want) <= tol:
            break
        p.keys("RIGHT" if x < want else "LEFT")
        p.run(3)
        p.keys("none")
        p.run(3)
    p.keys("none")
    return abs(t.read(F_X, 16) - want) <= tol


# ---------------------------------------------------------------- the station: Sector 1's entrance

def ride_in(p, P, what):
    """After an arrival by the elevator (New, a crossing): wait until the ride is over and the hero stands on the
    platform in 1/41."""
    t = p.t
    p.until(lambda r: r["engine"] == "fusion" and t.read(F_POSE, 8) == SPOSE_USING_ELEVATOR, 200)
    _, r = p.until(lambda r: r["engine"] == "fusion" and r["f_mode"] == 1 and r["f_sub"] == 2
                   and t.read(F_POSE, 8) != SPOSE_USING_ELEVATOR, 600)
    p.run(20)
    ok = r is not None and t.read(FS.ROOM, 8) == S1_ELEV and t.read(FS.AREA, 8) == 1
    if not ok:
        P.append("%s: the ride into 1/41 did not end on the platform (area %d room %d pose 0x%02X)" % (
            what, t.read(FS.AREA, 8), t.read(FS.ROOM, 8), t.read(F_POSE, 8)))
    return ok


def to_station_save(p, hero, P, what, over_pad=False):
    """From the platform in 1/41 to the save pad in 1/1 and a save. Soma jumps the navigation pad's middle (it seizes
    him if he walks over it: the survey's trap 1); over_pad=True walks him over it instead (a mutation of the check).
    Returns the frames at which each room was entered."""
    t = p.t
    out = {}
    p.press("RIGHT", 2, 10)                            # out of the after-ride facing pose
    r = hold(p, "RIGHT", f_room(p, S1_NAV), 300, fire=True)
    out["nav"] = r and r["frame"]
    if hero == 1 and not over_pad:
        hold(p, "RIGHT", f_x(p, ">=", 470), 100)
        hold(p, "RIGHT+A", lambda r: False, 44)
    r = hold(p, "RIGHT", f_room(p, S1_SAVE), 300, fire=True)
    out["save_room"] = r and r["frame"]
    if r is None:
        P.append("%s: the save room 1/1 was not reached (area %d room %d x %d pose 0x%02X mode %d)" % (
            what, t.read(FS.AREA, 8), t.read(FS.ROOM, 8), t.read(F_X, 16), t.read(F_POSE, 8), p.log[-1]["f_mode"]))
        return out
    if hero == 1:
        hold(p, "RIGHT", f_x(p, ">=", 372), 60)        # the floor's edge; then a hop onto the pad's top
        hold(p, "RIGHT+A", lambda r: False, 20)
        hold(p, "RIGHT", f_x(p, ">=", 604), 80)
    else:
        # Samus (whose jump and run depend on her kit): walk down into the pit beside the pad, stand under the
        # pad's middle, and jump straight up: she comes down on its top.
        hold(p, "RIGHT", f_x(p, ">=", 604), 120)
        p.run(8)
        hold(p, "A", lambda r: False, 12)
    p.run(150)                                         # lands, the pad takes the hero: "Save data?"
    if hero == 0 and t.read(F_POSE, 8) != SPOSE_SAVING:
        out["second_hop"] = [t.read(F_X, 16), t.read(F_Y, 16)]
        station_to_x(p, 608, 24)
        p.run(8)
        hold(p, "A", lambda r: False, 12)
        p.run(150)
    out["pose_on_pad"] = t.read(F_POSE, 8)
    p.press("A", 2, 0)
    p.run(300)                                         # "Save complete."
    out["saved_frame"] = p.frame()
    return out


def after_station_save(p):
    """Close the save's message and let the pad let go."""
    p.press("A", 2, 0)
    p.run(120)


def save_room_to_elevator(p, hero, P, what):
    """From the save pad in 1/1 back to the platform in 1/41, standing on it and out of the facing pose."""
    t = p.t
    p.press("LEFT", 2, 10)
    r = hold(p, "LEFT", f_room(p, S1_NAV), 300, fire=True)
    if hero == 1:
        hold(p, "LEFT", f_x(p, "<=", 748), 100)
        hold(p, "LEFT+A", lambda r: False, 44)
    r = hold(p, "LEFT", f_room(p, S1_ELEV), 300, fire=True)
    if r is None:
        P.append("%s: the elevator room 1/41 was not reached (room %d x %d)" % (what, t.read(FS.ROOM, 8),
                                                                            t.read(F_X, 16)))
        return False
    return board(p, hero, P, what)


def board(p, hero, P, what):
    """In 1/41, on the floor right of the platform: jump onto it (it is 48 px above the floor; Soma's jump clears it
    only from the flat floor) and walk to its middle."""
    t = p.t
    if hero == 1:
        hold(p, "LEFT", f_x(p, "<=", 836), 120)
        hold(p, "LEFT+A", lambda r: False, 30)
        p.run(30)
    else:
        hold(p, "LEFT", f_x(p, "<=", 744), 120)
        p.run(6)
        hold(p, "A", lambda r: False, 16)
        hold(p, "LEFT+A", lambda r: False, 20)
        p.run(40)
    hold(p, "LEFT", f_x(p, "<=", 612), 60)
    p.run(10)
    ok = t.read(F_Y, 16) <= 1030 and 540 <= t.read(F_X, 16) <= 680
    if not ok:
        P.append("%s: not on the elevator platform (x %d y %d)" % (what, t.read(F_X, 16), t.read(F_Y, 16)))
    return ok


def step_off_and_board(p, hero, P, what):
    """On the platform after a ride-in: step off to the floor on the right, then board again (so that the ride key
    is pressed from an ordinary standing pose, as a player would after walking up)."""
    p.press("RIGHT", 2, 10)
    hold(p, "RIGHT", f_x(p, ">=", 900), 120)
    p.run(10)
    return board(p, hero, P, what)


def elevator_to_castle(p, P, what):
    """On the platform in 1/41: UP. The ride, the crossing, the castle's 00-04 lit. Returns the window's facts."""
    rows = p.press("UP", 4, 0)
    more, r = p.until(lambda r: r["token"] is not None, 500)
    rows += more
    if r is None:
        P.append("%s: UP on the platform never reached a hand-over (engine %s, room %d, pose 0x%02X)" % (
            what, p.log[-1]["engine"], p.t.read(FS.ROOM, 8), p.t.read(F_POSE, 8)))
        return {"entry": None}
    more, _ = p.until(lambda r: r["lit"] and r["engine"] == "aria" and r["a_gs"] == AS.GS_IN_GAME, 300)
    rows += more
    f = AP.judge_window(rows, "fusion", "aria", what, P)
    p.run(30)
    f["room"] = list(a_room(p.t))
    if tuple(f["room"]) != ROOM_0004:
        P.append("%s: the castle room is %r, not 00-04" % (what, f["room"]))
    return f


def door_to_station(p, P, what):
    """In 00-04: LEFT out of its left door. The crossing, the ride down into 1/41. Returns the window's facts."""
    p.keys("LEFT")
    rows, r = p.until(lambda r: r["token"] is not None, 500)
    if r is None:
        p.keys("none")
        P.append("%s: LEFT in 00-04 never reached a hand-over (room %r x %d)" % (what, a_room(p.t), a_x(p.t)))
        return {"entry": None}
    more, _ = p.until(lambda r: r["lit"] and r["engine"] == "fusion" and r["f_mode"] == 1, 300)
    rows += more
    p.keys("none")
    f = AP.judge_window(rows, "aria", "fusion", what, P)
    f["rode_in"] = ride_in(p, P, what)
    return f


# ---------------------------------------------------------------- the castle: the corridor's west end

def samus_0004_to_statue(p, P, what):
    """Samus from 00-04's left edge: into 00-05 (its wooden door opens as she comes in), through the pool, into the
    save room 00-36 and to the statue (the castle survey's run B3).

    Since Fusion's underwater physics are on in Aria's water (m5-samus-water.md 5, 2026-11-15) she is slowed in the
    pool without the Gravity Suit (the vanilla demo's Samus has none), and a 6-frame tap of A lifts her 9 px from
    where she floats, short of the pool's right lip (measured, tools/spikes/samus-castle/pool_route.py). So the walk
    takes her to the pool's right wall by her position and, if Fusion has her slowed there, jumps out with A held, as
    the way back does at the left wall. With the suit (the MARS demo) she is not slowed, and a held jump from the
    pool's floor lands her on the staircase above the lip, so there the taps of before do it, as they always did."""
    t = p.t
    out = {"00-05": castle_walk(p, "RIGHT", 300)}
    hold(p, "RIGHT", lambda r: a_x(t) >= 400, 600)     # over the mound and the platform, to the pool's right wall
    out["slowed_at_wall"] = t.read(0x02035800 + 0x1330, 8)     # her gSamusPhysics.slowed (the swap buffer)
    if out["slowed_at_wall"] == 1:
        for n in range(4):
            hold(p, "RIGHT+A", lambda r: False, 30)    # out of the water, over the lip
            hold(p, "RIGHT", lambda r: False, 40)
            if a_x(t) > 420:
                break
        out["jumps_out"] = n + 1
    out["00-36"] = castle_walk(p, "RIGHT", 600, tap="A", th=6, tr=50)
    out["at_statue"] = castle_to_x(p, 116)
    out["room"] = list(a_room(t))
    if tuple(out["room"]) != ROOM_0036 or not out["at_statue"]:
        P.append("%s: Samus did not reach the statue of 00-36 (%r, x %d)" % (what, out, a_x(t)))
    return out


def samus_statue_to_0004(p, P, what, ledges=False):
    """Samus from the statue of 00-36 back to the transition room 00-04: LEFT into 00-05, a short hop over the low
    wall at the top of the right-hand steps (A for 12 frames: a tap does not clear it, a full jump lands her on the
    staircase above and leads up into the room), LEFT across the pool's floor to its left wall, a jump out of the
    water onto the mound (A held, LEFT held), LEFT down the mound to the wooden door at the left wall, which opens
    for her from inside the room since the integration of stage 4 (her slot height is Soma's: src/samus/samus.c
    Y_OFF; before it the door never opened and a Samus who had saved at the statue could not leave the castle,
    m4-demo-world.md 4) and walks her through. Positions are read, so a different start or an enemy's push does not
    throw the walk off (independent verification, m4-demo-world.md 10).

    ledges=True is the route of before that verification (the mutation `ledge-route` of the heroes checks): full
    jumps timed 22 frames on and 8 off from the door of 00-36, onto the ledge above the wooden door, a step RIGHT
    off it, LEFT against the door. It arrives only when she begins exactly where a restore puts her (x 114); from
    where the statue's own save leaves her (x 116) the same keys carry her up the staircase on the MARS demo and
    drop her in the pool on the vanilla demo."""
    t = p.t
    out = {"00-05": castle_walk(p, "LEFT", 300)}
    if ledges:
        castle_walk(p, "LEFT", 420, tap="A", th=22, tr=8)
        p.run(40)
        out["on_ledge"] = [a_x(t), a_room(t)[1]]
        p.keys("RIGHT")
        p.run(30)
        p.keys("none")
        p.run(30)
        out["below_ledge_x"] = a_x(t)
        out["00-04"] = castle_walk(p, "LEFT", 400)
    else:
        hold(p, "LEFT", lambda r: a_x(t) <= 456, 120)      # against the low wall (the pool's right lip)
        hold(p, "LEFT+A", lambda r: False, 12)             # the hop over it
        hold(p, "LEFT", lambda r: a_x(t) <= 136, 400)      # down into the water and along its floor
        # A merman's knock-back can leave her hanging from the edge of the pool's middle platform (she grabs Aria's
        # one-way ledges, also from the water: m5-samus-castle.md 35); holding LEFT then does nothing. As a player
        # would, she lets go (DOWN) and goes on, up to three times (seen 2026-11-15 after a change of timing).
        out["let_go"] = 0
        while a_x(t) > 136 and t.read(0x02035800 + 0x1245, 8) in (24, 25) and out["let_go"] < 3:
            hold(p, "DOWN", lambda r: False, 6)
            out["let_go"] += 1
            hold(p, "LEFT", lambda r: a_x(t) <= 136, 400)
        out["at_pool_wall"] = a_x(t)
        for n in range(4):
            hold(p, "LEFT+A", lambda r: False, 30)         # out of the water, onto the mound
            hold(p, "LEFT", lambda r: False, 40)
            if a_x(t) < 128:
                break
        out["jumps_out"] = n + 1
        out["00-04"] = castle_walk(p, "LEFT", 300)         # down the mound; the door opens after about a second
    out["room"] = list(a_room(t))
    out["x"] = a_x(t)
    if tuple(out["room"]) != ROOM_0004:
        P.append("%s: Samus did not get back into the transition room 00-04 (%r)" % (what, out))
    return out


# The rooms of soma_start_to_statue's walk.
STATUE_WALK_ROOMS = ("00-00", "00-03", "00-05", "00-36")


def castle_table_off_walk(out, src="seeds/samus-pickups.json"):
    """A castle table for an image whose check walks soma_start_to_statue's way (the integration, R2 batch 10): src
    with every row in STATUE_WALK_ROOMS given back to Aria ("gets": null), written into out. Since lane D's batch 10
    (m14-drops.md) a canister the castle table names is its item, taken by touch, and the playtest table puts Missiles
    in 00-05's Gravekeeper canister on the walk's lower floor, which stopped Soma at x 215 in 00-05. Returns the path."""
    with open(os.path.join(C.projconfig.ROOT, src), encoding="utf-8") as f:
        doc = json.load(f)
    for r in doc["pickups"]:
        if r["room"] in STATUE_WALK_ROOMS:
            r["gets"] = None
    doc["name"] = "%s with no Fusion item on the walk to 00-36's statue" % src
    path = os.path.join(out, "castle-off-walk.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    return path


def soma_start_to_statue(p, P, what):
    """Soma from the castle's first room 00-00: 00-03, 00-05 (dropping to its lower floor), the save room 00-36 and
    the statue (the castle survey's run A2).

    2026-11-12: the demos' New as SOMA owns every soul with every ability soul switched on (seeds/soma-demo-100.json).
    This route was planned for a new Soma without them (a double jump or a sprint carries him elsewhere), so it starts
    by switching his ability souls off, as Aria's own soul menu can (0x02013396 = 0; the souls stay owned). His record
    then carries them off, and on the station he has the visitor's granted back-dash and slide only, as before. A
    poke, not play: the 100% start itself is checked by soma-abilities-mars-demo."""
    t = p.t
    t.write(ABILITY_ON, 8, 0)
    out = {"00-03": castle_walk(p, "RIGHT", 300)}
    out["00-05"] = castle_walk(p, "RIGHT", 1500, tap="A")
    castle_walk(p, "RIGHT", 100)
    castle_walk(p, "LEFT", 150)
    out["00-36"] = castle_walk(p, "RIGHT", 900, tap="A")
    castle_walk(p, "RIGHT", 70)
    out["room"] = list(a_room(t))
    out["x"] = a_x(t)
    if tuple(out["room"]) != ROOM_0036:
        P.append("%s: Soma did not reach the save room 00-36 (%r)" % (what, out))
    return out


def soma_statue_to_0004(p, P, what):
    """Soma from the statue: back into 00-05, over the pool, through the wooden door (it opens for him after a
    wait), into the transition room 00-04."""
    t = p.t
    out = {"00-05": castle_walk(p, "LEFT", 300)}
    out["00-04"] = castle_walk(p, "LEFT", 900, tap="A")
    out["room"] = list(a_room(t))
    if tuple(out["room"]) != ROOM_0004:
        P.append("%s: Soma did not reach the transition room 00-04 (%r, x %d)" % (what, out, a_x(t)))
    return out


def soma_0004_to_statue(p, P, what):
    """Soma from 00-04's left edge to the statue of 00-36 (the castle survey's run D2)."""
    t = p.t
    out = {"00-05": castle_walk(p, "RIGHT", 300)}
    out["00-36"] = castle_walk(p, "RIGHT", 900, tap="A")
    castle_walk(p, "RIGHT", 70)
    out["room"] = list(a_room(t))
    if tuple(out["room"]) != ROOM_0036:
        P.append("%s: Soma did not reach the save room 00-36 (%r)" % (what, out))
    return out
