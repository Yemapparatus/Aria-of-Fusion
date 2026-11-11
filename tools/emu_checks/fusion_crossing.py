"""Fusion track checks (M1 crossing prototype, stage 2): arrivals into Fusion rooms and the Fusion crossing exit.

Images are built with --units fusion (the Aria unit is NOT applied), so a crossing into Aria ends in Aria's normal
boot. Every run is the headless runner (mGBA 0.10.5, HLE BIOS); nothing here says anything about hardware.

fusion-crossing-data   crossings/fusion.json against the ROM's door tables (tools/fusion_doors.py check; no emulator).
fusion-arrive-tube     Cold boot with the built-in arrival fusion/s1-west-tube (id 0x0001), RIGHT held from power-on.
                       Every frame until the room starts to fade in must be all black (screenshots); Samus must be in
                       area 1 room 49 through door 107 at the position Fusion's own door load gives (from the ROM's
                       door table), standing and facing right, in-game; held RIGHT must move her. Then she walks LEFT
                       into the tube: the exit hook must start the fade, the last Fusion frame must be black, and the
                       kernel token must name 0x8001 (aria/dance-hall-03-23, from links.json). Aria (no hooks in this
                       image) must then boot normally to its title.
fusion-arrive-md       The same for fusion/md-docking-hall (0x0002, Main Deck room 3 through door 2, facing left), then
                       she walks LEFT through the room's unlisted hatch door 7: vanilla loads room 6, no crossing.
fusion-unlisted-doors  (a) Tube arrival, walk right and shoot the lockable hatch d105 (unlisted): vanilla loads room 20.
                       (b) A test image whose exit hook ignores the exit list (AOF_FUSION_TEST_IGNORE_EXITS): walking
                       LEFT into the same tube runs the vanilla area connection to Sector 3 room 38 (door 86), i.e. the
                       hook's fall-through re-does the displaced prologue correctly. No token in either case.
fusion-f2f-handover    Test images whose exit sends the tube to a Fusion arrival (AOF_FUSION_TEST_EXIT_TARGET), so a
                       real kernel hand-over lands in each arrival point: frames from the hand-over to the first lit
                       frame and to the first frame the hero responds, and all-black up to the fade-in. Into the Main
                       Deck point START, L and R are held through the crossing as well: Fusion must stay in play (no
                       pause menu from the held START, no erase-all-saves prompt from L+R). Each arrival is judged as
                       its kind (arrival_kind, from the ROM's door record): a walk-in stands (pose 0), a one-block
                       passage arrives as a morph ball (pose 13), an elevator end rides in (pose 23 at the fade-in,
                       stopped facing the screen, then RIGHT moves her: fusion_elevator._arrive). A wrong kind fails.
fusion-lead-example    --units all (the Aria track's unit too): power-on into the S1 west tube, walk left into the tube,
                       arrive in Aria's Dance Hall 03-23 through the Aria track's hooks, walk right through its door 1,
                       and arrive in the tube again, controllable. The lead's example, both ways. The Aria leg is judged
                       with the Aria track's helpers: all black until the Dance Hall fades in, no front-end mode, Soma
                       controllable in the linked room; the last Aria frame and the hand-over frame back are black.
fusion-cold-boot       The fusion-track image with no arrival behaves like vanilla Fusion: at frame 600 its RAM and
                       video memory equal a vanilla run (stack residue tolerated), DISPCNT shows the vanilla forced-blank
                       frames at boot, and the unit's RAM slice is untouched.
Measurements are written to <out>/<check>/summary.json. See docs/design/m1-fusion-track.md.
"""
import json
import os
import struct

from . import _common as C
from . import aria_crossing as A
from . import fusion_elevator as E
from .handover import png_pixels

import fusion_doors  # noqa: E402  (tools/ is on sys.path through _common)
import verify_roms  # noqa: E402

# Fusion RAM (mf linker.ld) and the unit's own slice (src/fusion/symbols.txt).
RAM = {"mode": (0x03000BDE, 16), "sub1": (0x03000BE0, 16), "area": (0x0300002C, 8), "room": (0x0300002D, 8),
       "door": (0x0300002E, 8), "x": (0x0300125A, 16), "y": (0x0300125C, 16), "pose": (0x03001245, 8),
       "dir": (0x03001256, 16), "event": (0x03000B87, 8), "security": (0x0300001C, 8), "energy": (0x03001310, 16),
       "dispcnt": (0x04000000, 16), "xing_exit": (0x020334F0, 32), "fctr": (0x03000002, 16)}
UNIT_RAM = (0x020334F0, 0x02033500)
IN_GAME, SUB_DOOR_TRANSITION, SUB_PLAYING, SUB_LOADING = 1, 1, 2, 3
SPOSE_STANDING, KEY_RIGHT, KEY_LEFT = 0, 0x10, 0x20
SPOSE_MORPH_BALL = 13              # mf include/constants/samus.h
MAX_ARRIVAL_FRAMES = 120           # generous: the arrivals measured 33-36 frames to control
SYNC_LINE = int(C.layout.load().raw["handover"]["sync_line"])   # also mGBA's power-on cartridge entry line


# ---------------------------------------------------------------- data from the repository and the ROM

def fusion_crossings():
    with open(os.path.join(C.projconfig.ROOT, "crossings", "fusion.json"), encoding="utf-8") as f:
        d = json.load(f)
    arr = {i + 1: a for i, a in enumerate(d["arrivals"])}
    ex = {e["name"]: e for e in d["exits"]}
    with open(os.path.join(C.projconfig.ROOT, "crossings", "links.json"), encoding="utf-8") as f:
        links = json.load(f)["links"]
    return arr, ex, links


def expected_arrival(a, base=None):
    """Where Fusion's RoomReset places Samus for the arrival door (tools/fusion_doors.py), and the facing
    fusion_arrival_pose gives her (from the sign of the door's xExit). base: the Fusion base whose door table is read
    (None = vanilla)."""
    if base in (None, "vanilla"):
        rom = verify_roms.verified_rom("fusion")
    else:
        import fusion_base
        rom = fusion_base.rom(base)
    dr = fusion_doors.doors(rom, a["area"])[a["door"]]
    return {"room_of_door": dr["room"], "x": dr["arrive_xy"][0], "y": dr["arrive_xy"][1],
            "dir": KEY_LEFT if dr["exit"][0] < 0 else KEY_RIGHT, "door_type": dr["type"],
            # a one-block passage door (1x1 trigger) is a 16-pixel tunnel: the unit places Samus as a morph ball
            # (src/fusion/crossing.c, arrival_pose_at; docs/design/m2-boundaries-fusion.md)
            "pose": SPOSE_MORPH_BALL if dr["x"][0] == dr["x"][1] and dr["y"][0] == dr["y"][1] else SPOSE_STANDING,
            "kind": arrival_kind(dr)}


def arrival_kind(dr):
    """What an arrival through door record dr is: "elevator" (an AREA_CONNECTION whose trigger is one block high and
    three wide, the shape of all 14 elevator ends: Samus rides in, src/fusion/elevator.c), "passage" (a 1x1 trigger:
    she arrives as a morph ball) or "walk-in" (she stands at the door's exit)."""
    if dr["type"] & 0xF == 1 and dr["y"][0] == dr["y"][1] and dr["x"][1] - dr["x"][0] == 2:
        return "elevator"
    if dr["x"][0] == dr["x"][1] and dr["y"][0] == dr["y"][1]:
        return "passage"
    return "walk-in"


def link_target(exit_name, links):
    for ln in links:
        if ln["exit"] == "fusion/" + exit_name:
            return ln["arrival"]
    return None


# ---------------------------------------------------------------- emulator helpers

def sample(r):
    s = {k: r.read(a, b) for k, (a, b) in RAM.items()}
    s["frame"] = r.frame()
    _, aid, ok = C.read_token(r)
    s["token"] = aid if ok else None
    return s


def black(path, from_row=0):
    """True if every pixel of a screenshot (from row `from_row` down) is #000000."""
    w, _, px = png_pixels(path)
    return not any(px[from_row * w * 3:])


def observe_arrival(r, outdir, tag, start, a, key, cold_boot=False, base=None, expect=None):
    """From the current frame, hold `key` and step one frame at a time until the hero moves (or a limit).

    start is the frame boundary that counts as "kernel entry" (0 for a cold boot; the boundary before the hand-over
    frame for a crossing). Every frame is screenshotted until the first lit frame. Returns facts and a list of
    problems (empty = pass).

    Cold boot: the emulator powers on with DISPCNT's reset value (forced blank, drawn white) and enters the cartridge
    at scanline SYNC_LINE of the first frame, so rows 0 to SYNC_LINE of frame 1 are white before any code runs (real
    hardware shows the BIOS logo there instead). mGBA then also shows row SYNC_LINE alone white on frames 2 and 3
    of a power-on (measured; DISPCNT reads 0 at the end of those frames, and the same arrival entered by a hand-over
    shows no such row, fusion-f2f-handover). So for a cold boot, frames 1-3 are judged below row SYNC_LINE and the
    rows ignored are reported; every other frame, and every frame after a hand-over, is judged in full.

    base: the Fusion base of the image (its door table gives the expected position). expect: values that replace
    the record's own expectations for the state Samus is placed with (e.g. {"event": 0, "security": 1} on MARS,
    whose fresh game does not take the record's vanilla story fields)."""
    exp = expected_arrival(a, base)
    res = {"expected": exp, "key_held": key}
    problems = []
    r.keys(key)
    first = {}
    nonblack_before_fadein = []
    placed = None
    lit_shot = None
    ignored = []
    token_gone = False
    modes = set()
    for _ in range(MAX_ARRIVAL_FRAMES):
        r.run(1)
        s = sample(r)
        if token_gone:
            modes.add(s["mode"])
        fr = s["frame"]
        token_gone = token_gone or s["token"] is None      # taken by the entry hook: Fusion's RAM is fresh
        in_room = (token_gone and s["mode"] == IN_GAME and s["area"] == a["area"] and s["room"] == a["room"])
        if in_room and "in_game" not in first:
            first["in_game"] = fr
        if in_room and s["sub1"] == SUB_DOOR_TRANSITION and "fade_in_start" not in first:
            first["fade_in_start"] = fr
            placed = s
        if "lit" not in first:
            p = os.path.join(outdir, "%s-f%03d.png" % (tag, fr - start))
            r.shot(p)
            power_on = cold_boot and fr - start <= 3
            if power_on and not black(p):
                ignored.append(fr - start)
            if black(p, SYNC_LINE + 1 if power_on else 0):
                os.remove(p)
            else:
                first["lit"] = fr
                lit_shot = os.path.relpath(p, C.projconfig.ROOT)
                if "fade_in_start" not in first:
                    nonblack_before_fadein.append(fr - start)
        if in_room and s["sub1"] == SUB_PLAYING and "playing" not in first:
            first["playing"] = fr
        if placed and s["sub1"] == SUB_PLAYING and s["x"] != placed["x"]:
            first["moved"] = fr
            res["moved_to_x"] = s["x"]
            break
    r.shot(os.path.join(outdir, "%s-controllable.png" % tag))
    res["first_frames_after_kernel_entry"] = {k: v - start for k, v in first.items()}
    res["lit_screenshot"] = lit_shot
    if cold_boot:
        res["power_on_frames_with_rows_0_to_%d_ignored" % SYNC_LINE] = ignored
    res["placed"] = {k: placed[k] for k in ("area", "room", "door", "x", "y", "pose", "dir", "event", "security",
                                            "energy")} if placed else None
    if not placed:
        problems.append("never reached the arrival room's fade-in")
    else:
        wants = dict((("area", a["area"]), ("room", a["room"]), ("door", a["door"]), ("x", exp["x"]),
                      ("y", exp["y"]), ("pose", exp["pose"]), ("dir", exp["dir"]), ("event", a["event"]),
                      ("security", a["security"])))
        wants.update(expect or {})
        for k, want in wants.items():
            if placed[k] != want:
                problems.append("%s is %r, expected %r" % (k, placed[k], want))
    if exp["room_of_door"] != a["room"]:
        problems.append("crossings/fusion.json: door %d lies in room %d, not %d" % (a["door"], exp["room_of_door"],
                                                                                    a["room"]))
    if nonblack_before_fadein:
        problems.append("non-black frames before the fade-in: %s" % nonblack_before_fadein)
    if "lit" in first and "fade_in_start" in first and first["lit"] < first["fade_in_start"]:
        problems.append("first lit frame comes before the fade-in")
    res["game_modes_seen"] = sorted(modes)
    if modes - {0, IN_GAME}:
        problems.append("left play during the arrival (game modes %s; 3 = pause/map, 6 = erase-saves prompt)"
                        % sorted(modes))
    if "moved" not in first:
        problems.append("hero did not respond to %s within %d frames" % (key, MAX_ARRIVAL_FRAMES))
    want_dx = 1 if key.startswith("RIGHT") else -1
    if "moved" in first and (res["moved_to_x"] - placed["x"]) * want_dx <= 0:
        problems.append("hero moved the wrong way")
    return res, problems


def walk_to_exit(r, outdir, tag, key, want_id, max_frames=240):
    """Hold `key` until the kernel token names an arrival. Returns facts and problems."""
    res, problems = {"key_held": key}, []
    r.keys(key)
    started = handover = None
    prev_shot = None
    for _ in range(max_frames):
        r.run(1)
        s = sample(r)
        if started is None and s["xing_exit"]:
            started = s["frame"]
            res["exit_started"] = {k: s[k] for k in ("frame", "area", "room", "door", "x", "y", "xing_exit")}
        if started is not None:
            p = os.path.join(outdir, "%s-exit-%03d.png" % (tag, s["frame"] - started))
            r.shot(p)
        if s["token"] is not None:
            handover = s["frame"]
            res["token_id"] = "0x%04X" % s["token"]
            break
        prev_shot = p if started is not None else None
    if started is None:
        problems.append("the exit hook never started a crossing")
        res["handover_frame"] = handover
        return res, problems, None
    if handover is None:
        problems.append("no kernel hand-over within %d frames" % max_frames)
        return res, problems, None
    res["handover_frame"] = handover
    res["frames_exit_start_to_handover"] = handover - started
    res["last_fusion_frame_black"] = bool(prev_shot) and black(prev_shot)
    res["handover_frame_black"] = black(os.path.join(outdir, "%s-exit-%03d.png" % (tag, handover - started)))
    if res["token_id"] != "0x%04X" % want_id:
        problems.append("hand-over to %s, expected 0x%04X" % (res["token_id"], want_id))
    if not res["last_fusion_frame_black"]:
        problems.append("the last Fusion frame before the hand-over is not black")
    if not res["handover_frame_black"]:
        problems.append("the hand-over frame is not black")
    return res, problems, handover


def walk_to_room(r, key, area, room, max_frames=600, shoot_every=None):
    """Hold `key` (pressing B every `shoot_every` frames if given) until Fusion is in-game in (area, room)."""
    r.keys(key)
    for i in range(max_frames // 5):
        if shoot_every and i % (shoot_every // 5) == 0:
            r.keys(key + "+B")
            r.run(3)
            r.keys(key)
            r.run(2)
        else:
            r.run(5)
        s = sample(r)
        if s["mode"] == IN_GAME and s["area"] == area and s["room"] == room and s["sub1"] == SUB_PLAYING:
            return s
        if s["token"] is not None:
            return s
    return sample(r)


def unit_ram_untouched(r):
    return all(r.read(a, 32) == 0 for a in range(UNIT_RAM[0], UNIT_RAM[1], 4))


# ---------------------------------------------------------------- checks

def _arrival_check(check, local, after):
    out = C.out_dir(check)
    arr, ex, links = fusion_crossings()
    a = arr[local]
    img, _ = C.build_variant("fusion-arrive-%d" % local, units="fusion", cold_boot_arrival="fusion:%d" % local)
    res = {"arrival": a["name"], "id": "0x%04X" % local}
    problems = []
    r = C.Runner(img, aos=False)
    try:
        key = "RIGHT" if expected_arrival(a)["dir"] == KEY_RIGHT else "LEFT"
        res["arrival_run"], p = observe_arrival(r, out, "arrive", 0, a, key, cold_boot=True)
        problems += p
        if not p:
            more, p2 = after(r, out, a, ex, links)
            res.update(more)
            problems += p2
        res["fail"] = r.fail
        if r.fail:
            problems.append("runner watchdog: %s" % r.fail)
    finally:
        res["report"] = r.close().get("result")
    res["problems"] = problems
    return not problems, res


def fusion_arrive_tube():
    def after(r, out, a, ex, links):
        target = link_target("s1-west-tube", links)
        if target is None:
            return {}, ["links.json links fusion/s1-west-tube to nothing"]
        res, problems, ho = walk_to_exit(r, out, "tube", "LEFT", resolve_id(target))
        more = {"exit_run": res, "exit_links_to": target}
        if ho is not None:
            r.keys("0x0")
            t, u = C.until_title_aria(r, 1500)
            more["aria_after_handover"] = {"title_frame_after_handover": None if t is None else t - (ho - 1),
                                           "unlock_frame_after_handover": None if u is None else u - (ho - 1)}
            if t is None:
                problems.append("Aria did not reach its title after the hand-over")
            r.shot(os.path.join(out, "aria-title.png"))
        return more, problems
    return _arrival_check("fusion-arrive-tube", 1, after)


def fusion_arrive_md():
    def after(r, out, a, ex, links):
        s = walk_to_room(r, "LEFT", 0, 6)
        r.shot(os.path.join(out, "md-room6.png"))
        more = {"unlisted_door": {k: s[k] for k in ("frame", "area", "room", "door", "xing_exit", "token")}}
        problems = []
        if not (s["area"] == 0 and s["room"] == 6 and s["door"] == 8):
            problems.append("walking left through unlisted door 0/3/d7 did not load room 6 through door 8: %r"
                            % more["unlisted_door"])
        if s["xing_exit"] or s["token"] is not None:
            problems.append("an unlisted door started a crossing")
        more["unit_ram_clear_after_arrival"] = unit_ram_untouched(r)
        if not more["unit_ram_clear_after_arrival"]:
            problems.append("the unit's RAM slice is not back to zero after the arrival (one-shot flags)")
        return more, problems
    return _arrival_check("fusion-arrive-md", 2, after)


def resolve_id(target):
    """Arrival id of '<engine>/<name>' from crossings/ (positional, crossings/README.md)."""
    eng, name = target.split("/")
    with open(os.path.join(C.projconfig.ROOT, "crossings", eng + ".json"), encoding="utf-8") as f:
        names = [x["name"] for x in json.load(f)["arrivals"]]
    return (0x8000 if eng == "aria" else 0) | (names.index(name) + 1)


def fusion_unlisted_doors():
    out = C.out_dir("fusion-unlisted-doors")
    arr, _, _ = fusion_crossings()
    a = arr[1]
    res, problems = {}, []
    # (a) the tube room's lockable hatch d105 -> room 20 (door 106)
    img, _ = C.build_variant("fusion-arrive-1", units="fusion", cold_boot_arrival="fusion:1")
    r = C.Runner(img, aos=False)
    try:
        r.run(40)
        s = walk_to_room(r, "RIGHT", 1, 20, max_frames=600, shoot_every=15)
        r.shot(os.path.join(out, "hatch-room20.png"))
        res["hatch"] = {k: s[k] for k in ("frame", "area", "room", "door", "xing_exit", "token")}
        if not (s["room"] == 20 and s["door"] == 106):
            problems.append("hatch 1/49/d105 did not lead to room 20 through door 106: %r" % res["hatch"])
        if s["xing_exit"] or s["token"] is not None:
            problems.append("the hatch started a crossing")
        res["hatch_unit_ram_clear"] = unit_ram_untouched(r)
        if not res["hatch_unit_ram_clear"]:
            problems.append("the unit's RAM slice is not zero after the hatch and room 20's load")
        res["hatch_fail"] = r.fail
    finally:
        res["hatch_report"] = r.close().get("result")
    # (b) the same tube with the exit list ignored -> vanilla area connection to Sector 3 room 38
    img, _ = C.build_variant("fusion-ignore-exits", units="fusion", cold_boot_arrival="fusion:1",
                             defines={"AOF_FUSION_TEST_IGNORE_EXITS": 1})
    r = C.Runner(img, aos=False)
    try:
        r.run(40)
        s = walk_to_room(r, "LEFT", 3, 38, max_frames=400)
        r.shot(os.path.join(out, "tube-vanilla-s3.png"))
        res["tube_vanilla"] = {k: s[k] for k in ("frame", "area", "room", "door", "x", "y", "xing_exit", "token")}
        if not (s["area"] == 3 and s["room"] == 38 and s["door"] == 86):
            problems.append("the unlisted tube did not lead to Sector 3 room 38 through door 86: %r"
                            % res["tube_vanilla"])
        if s["xing_exit"] or s["token"] is not None:
            problems.append("the ignored exit still started a crossing")
        # A vanilla area connection loads a whole new area (tilesets, maps): a cheap canary for the provisional RAM
        # slice 0x020334F0-0x020334FF (architecture 3.4). Not a whole-game watch (SP-08K).
        res["tube_unit_ram_clear"] = unit_ram_untouched(r)
        if not res["tube_unit_ram_clear"]:
            problems.append("the unit's RAM slice is not zero after a vanilla area load (Sector 3)")
        res["tube_fail"] = r.fail
    finally:
        res["tube_report"] = r.close().get("result")
    for k in ("hatch_fail", "tube_fail"):
        if res.get(k):
            problems.append("runner watchdog: %s" % res[k])
    res["problems"] = problems
    return not problems, res


def fusion_f2f_handover():
    """Exit the tube into each Fusion arrival through a real kernel hand-over, and measure."""
    out = C.out_dir("fusion-f2f-handover")
    arr, _, _ = fusion_crossings()
    res, problems = {}, []
    for local, a in sorted(arr.items()):
        tag = "to-%d" % local
        img, _ = C.build_variant("fusion-f2f-%d" % local, units="fusion", cold_boot_arrival="fusion:1",
                                 defines={"AOF_FUSION_TEST_EXIT_TARGET": local})
        r = C.Runner(img, aos=False)
        one = {"arrival": a["name"]}
        try:
            r.run(40)
            ex, p, ho = walk_to_exit(r, out, tag, "LEFT", local)
            one["exit_run"] = ex
            problems += ["%s: %s" % (tag, x) for x in p]
            exp = expected_arrival(a)
            one["kind"] = exp["kind"]
            if ho is not None and exp["kind"] == "elevator":
                # a ride-in: black until the fade-in, riding (pose 23) when the room fades in, stopped facing the
                # screen, then under control (fusion_elevator.py measures the rest of an elevator end)
                one["arrival_run"], p = E._arrive(r, out, tag, a, False)
                problems += ["%s: %s" % (tag, x) for x in p]
                s = sample(r)
                for k in ("area", "room", "event", "security"):
                    if s[k] != a[k]:
                        problems.append("%s: %s is %r, expected %r" % (tag, k, s[k], a[k]))
                if one["arrival_run"].get("placed", {}).get("door") != a["door"]:
                    problems.append("%s: arrived through door %r, expected %d"
                                    % (tag, one["arrival_run"].get("placed", {}).get("door"), a["door"]))
                x0 = s["x"]
                r.keys("RIGHT")
                r.run(40)
                r.keys("0x0")
                one["arrival_run"]["right_40_frames_x"] = [x0, r.read(*RAM["x"])]
                if r.read(*RAM["x"]) <= x0:
                    problems.append("%s: after the ride, holding RIGHT did not move Samus" % tag)
            elif ho is not None:
                key = "RIGHT" if exp["dir"] == KEY_RIGHT else "LEFT"
                if local == 2:
                    key += "+START+L+R"     # held through the crossing: no pause menu, no erase-saves prompt
                one["arrival_run"], p = observe_arrival(r, out, tag, ho - 1, a, key)
                problems += ["%s: %s" % (tag, x) for x in p]
            one["fail"] = r.fail
            if r.fail:
                problems.append("%s: runner watchdog: %s" % (tag, r.fail))
        finally:
            one["report"] = r.close().get("result")
        res[tag] = one
    res["problems"] = problems
    return not problems, res


def fusion_crossing_data():
    """crossings/fusion.json against the ROM's door tables (no emulator)."""
    p = fusion_doors.check(verify_roms.verified_rom("fusion"))
    return not p, {"problems": p}


def fusion_lead_example():
    """Both hook units (--units all): the lead's example walked both ways. Depends on the Aria track's unit too."""
    out = C.out_dir("fusion-lead-example")
    arr, _, links = fusion_crossings()
    img, _ = C.build_variant("all-arrive-1", units="all", cold_boot_arrival="fusion:1")
    res, problems = {}, []
    r = C.Runner(img, aos=False)
    try:
        res["fusion_arrival"], p = observe_arrival(r, out, "f1", 0, arr[1], "RIGHT", cold_boot=True)
        problems += ["fusion arrival: " + x for x in p]
        target = link_target("s1-west-tube", links)
        res["fusion_exit"], p, ho = walk_to_exit(r, out, "f1", "LEFT", resolve_id(target))
        problems += ["fusion exit: " + x for x in p]
        if ho is not None:
            # The Aria side, judged with the Aria track's own helpers: black until the Dance Hall fades in, no
            # front-end mode (logo, title, file select, intro), Soma controllable in the linked room.
            r.keys("0x0")
            rec = A.arrival_record(target.split("/")[1])
            frames = A.follow(r, out, "aria", ho - 1)
            lit, bad = A.black_until_lit(frames, allow_power_on_white=False)
            ctl = frames[-1] if frames and A.controllable(frames[-1], r) else None
            res["aria_arrival"] = {
                "first_lit_after_handover": frames[lit]["frame"] - (ho - 1) if lit is not None else None,
                "controllable_after_handover": ctl["frame"] - (ho - 1) if ctl else None,
                "room": ctl["room"] if ctl else None, "expected_room": "0x%08X" % A.image_room(rec["room"]),
                "not_black_before_fade_in": bad, "front_end_modes_seen_at": A.front_end_seen(frames)}
            aa = res["aria_arrival"]
            if lit is None or bad:
                problems.append("aria arrival: not black until the room fades in: %r" % bad)
            if aa["front_end_modes_seen_at"]:
                problems.append("aria arrival: a front-end mode ran at frames %r" % aa["front_end_modes_seen_at"])
            if ctl is None or aa["room"] != aa["expected_room"]:
                problems.append("aria arrival: Soma not controllable in %s (%r)" % (target, aa["room"]))
            r.shot(os.path.join(out, "aria-arrived.png"))
            r.keys("RIGHT")
            ho2 = None
            shots = []
            for _ in range(400):
                r.run(1)
                shots.append(os.path.join(out, "aria-exit-%04d.png" % r.frame()))
                r.shot(shots[-1])
                if len(shots) > 2:
                    os.remove(shots.pop(0))
                _, aid, ok = C.read_token(r)
                if ok and aid == 0x0001:
                    ho2 = r.frame()
                    break
            res["aria_exit_handover_frame"] = ho2
            if ho2 is None:
                problems.append("walking right in the Aria arrival room never handed over to fusion/s1-west-tube")
            elif not all(black(p) for p in shots):
                problems.append("aria exit: the last Aria frame or the hand-over frame is not black")
            else:
                res["frames_between_handovers"] = ho2 - ho
                res["fusion_arrival_again"], p = observe_arrival(r, out, "f2", ho2 - 1, arr[1], "RIGHT")
                problems += ["second fusion arrival: " + x for x in p]
        res["fail"] = r.fail
        if r.fail:
            problems.append("runner watchdog: %s" % r.fail)
    finally:
        res["report"] = r.close().get("result")
    res["problems"] = problems
    return not problems, res


def fusion_cold_boot():
    out = C.out_dir("fusion-cold-boot")
    # Without the kernel's save layer (stage "kernel save layer", docs/design/m1-shared-save.md): this check proves
    # that the Fusion unit leaves a cold boot exactly vanilla, and the save layer changes what a cold boot writes to
    # the save chip and hence Fusion's EWRAM mirror of it. The save layer's own cold boot is proved by save-baseline.
    img, _ = C.build_variant("fusion-noarrival", units="fusion", save_layer=False)
    res, problems = {}, []
    for tag, rom in (("vanilla", C.rom("fusion")), ("fusion-track", img)):
        d = os.path.join(out, tag)
        os.makedirs(d, exist_ok=True)
        r = C.Runner(rom, aos=False)
        try:
            blank = 0
            for _ in range(30):
                r.run(1)
                blank += 1 if r.read(0x04000000, 16) & 0x80 else 0
            res[tag + "_forced_blank_frames_in_first_30"] = blank
            r.run(570)
            res[tag + "_mode_at_600"] = r.read(C.F_MODE, 16)
            if tag == "fusion-track":
                res["unit_ram_untouched"] = unit_ram_untouched(r)
            r.checkpoint(d, "title")
            res[tag + "_fail"] = r.fail
        finally:
            res[tag + "_report"] = r.close().get("result")
    res["diff_vs_vanilla"] = C.diff_checkpoint(os.path.join(out, "vanilla"), os.path.join(out, "fusion-track"),
                                               "title", 0, ignore=[C.STACK_RESIDUE])
    # Since the front end (m1-fusion-track.md section 15) the unit patches four words of AgbMain's game-mode jump
    # table (0x08000278 + 4 * mode, modes 0, 2, 6, 7 in an image without the save layer); their hooks jump straight
    # to the vanilla cases. At frame 600 IWRAM 0x03000BE8 onwards holds a copy of ROM 0x08000104 onwards (VERIFIED: 130
    # words of the vanilla dump equal the vanilla ROM at that offset), so those four words show through as the hook
    # addresses. A word differing there is tolerated only when it is exactly the image's word at the mirrored ROM
    # address, that address is one of the patched table words, and vanilla's word is vanilla's ROM word there.
    tolerated = []
    iw = res["diff_vs_vanilla"].get("iwram", {})
    if iw.get("divergent_at"):
        with open(img, "rb") as f:
            image = f.read()
        with open(C.rom("fusion"), "rb") as f:
            vrom = f.read()
        dv = open(os.path.join(out, "vanilla", "title-iwram.bin"), "rb").read()
        dt = open(os.path.join(out, "fusion-track", "title-iwram.bin"), "rb").read()
        table = {0x08000278 + 4 * m for m in (0, 2, 6, 7)}
        for s in list(iw["divergent_at"]):
            a = int(s, 16) - 0x03000000
            rom_at = a - 0xBE8 + 0x104
            if (0x08000000 + rom_at in table and dt[a:a + 4] == image[rom_at:rom_at + 4]
                    and dv[a:a + 4] == vrom[rom_at:rom_at + 4]):
                tolerated.append(s)
                iw["divergent_at"].remove(s)
                iw["divergent"] -= 1
    res["iwram_words_tolerated_as_copies_of_patched_table_words"] = tolerated
    if not C.diff_clean(res["diff_vs_vanilla"]):
        problems.append("RAM or video memory differs from vanilla at frame 600")
    if res["fusion-track_forced_blank_frames_in_first_30"] != res["vanilla_forced_blank_frames_in_first_30"]:
        problems.append("boot forced-blank frames differ from vanilla")
    if res["fusion-track_mode_at_600"] != C.F_TITLE:
        problems.append("not on the title at frame 600")
    if not res.get("unit_ram_untouched"):
        problems.append("the unit's RAM slice 0x020334F0-0x020334FF was written on a cold boot")
    if res.get("fusion-track_fail"):
        problems.append("runner watchdog: %s" % res["fusion-track_fail"])
    res["problems"] = problems
    return not problems, res


CHECKS = {
    "fusion-crossing-data": fusion_crossing_data,
    "fusion-arrive-tube": fusion_arrive_tube,
    "fusion-arrive-md": fusion_arrive_md,
    "fusion-unlisted-doors": fusion_unlisted_doors,
    "fusion-f2f-handover": fusion_f2f_handover,
    "fusion-cold-boot": fusion_cold_boot,
    "fusion-lead-example": fusion_lead_example,
}
