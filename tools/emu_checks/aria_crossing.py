"""Aria track checks (M1 crossing prototype, stage 2): Aria's arrival (entry) hook and exit hook.

Design and results: docs/design/m1-aria-track.md. Every image here is built with --units aria (the Aria hook unit and
the kernel only), so the Fusion side of a crossing is Fusion's normal boot. Everything runs in the headless runner
(mGBA 0.10.5, HLE BIOS); nothing here says anything about hardware.

aria-arrive-0323      Power-on straight into arrival aria/dance-hall-03-23 (--cold-boot-arrival). Frame by frame until
aria-arrive-0000      Soma is controllable: the screen shows nothing but black (or, before Aria's main loop runs, the
                      white of the hardware's power-on forced blank, which no crossing has) until the room fades in;
                      Aria never enters its logo, title, file-select or intro modes; the room, Soma's screen position,
                      the camera and the facing equal a vanilla door entry through the same door; the new-game state
                      after the opening scenes is set (level 1, full HP, event flag 0x20, first red soul equipped);
                      holding LEFT walks Soma left. aria-arrive-0000 does the same for castle-corridor-00-00.
aria-loop-0323        A real crossing into each arrival point: a test variant (AOF_ARIA_TEST_EXIT_TARGET) sends Aria's
aria-loop-0000        listed exit to an Aria arrival instead of Fusion. Power-on into 03-23, walk right through door 1:
                      the exit hook calls kernel_handover with the expected id, Aria starts again and arrives. From
                      the door trigger to the fade-in every frame must be entirely black. Measures frames from the
                      hand-over to the first lit frame and to control.
aria-exit-fusion      The shipping link: walk right through 03-23 door 1. The token must name fusion/s1-west-tube
                      (0x0001) right after the hand-over, every frame from the door trigger until Fusion's own start-up
                      takes over must be black, and Fusion must then boot (no Fusion hook in this image) to its title.
aria-unlisted-door    Walk left through 03-23 door 0 (not an exit): the vanilla door transition to 03-13, no hand-over.
aria-vanilla-path     The aria image with no arrival (SELECT held at power-on, as the aria-boot check does) and vanilla
                      Aria follow the aria-route script (title, file select, new game, control, pause) plus a walk
                      through 00-00's door into 00-03 (an unlisted door through the patched door loader). Every step
                      must land on the same frame and RAM and video memory must match at control and after the door.
"""
import json
import os

from . import _common as C
from .handover import screen_colours

P = 0x020004E4                      # player entity (slot 0)
A_STAGE, A_MENU_SUB, A_PRIO = 0x02000011, 0x02000065, 0x0200001B
A_CAM_X, A_CAM_Y = 0x0200A09A, 0x0200A09E
A_EVENT_FLAGS, A_RED_SOUL, A_SOULS = 0x0200033C, 0x02013269, 0x0201331C
A_LEVEL, A_MAXHP = 0x02013279, 0x0201327E
TOKEN = 0x03007FF4
FUSION_S1_WEST_TUBE = 0x0001
GS_IN_GAME, GS_RESET = 4, 13
GS_FRONT_END = (0, 1, 2, 7, 12)     # Konami logo, title, file select, intro, licence logo (after the loop started)
MAXF = 400


def sx(v):
    return v - 0x10000 if v & 0x8000 else v


def tok_word(arrival):
    return C.token_check(arrival) | (arrival & 0xFF) << 8 | (arrival >> 8) << 16


def arrival_record(name):
    """The arrival's record (vanilla values from crossings/aria.json) with its local index and id."""
    with open(os.path.join(C.projconfig.ROOT, "crossings", "aria.json"), encoding="utf-8") as f:
        doc = json.load(f)
    for i, a in enumerate(doc["arrivals"], 1):
        if a["name"] == name:
            rec = {k: (int(v, 0) if isinstance(v, str) and v.startswith("0x") else v) for k, v in a.items()}
            rec["local"], rec["id"] = i, 0x8000 | i
            return rec
    raise RuntimeError("no Aria arrival %r" % name)


def image_room(vanilla_ptr):
    return C.layout.load().to_combined("aria", vanilla_ptr)


# Expected camera after a door entry: the door record's camera with y + 48, clamped to the room (measured on vanilla
# door entries: 04-03 d1 -> 03-23 (0,0) -> (0,48); 00-03 d0 -> 00-00 (272,512) -> (272,560)).
EXPECT = {"dance-hall-03-23": {"cam": [0, 48]}, "castle-corridor-00-00": {"cam": [272, 560]}}


def status(r):
    return {"frame": r.frame(), "gs": r.read(C.A_GS, 8), "stage": r.read(A_STAGE, 8), "menu": r.read(C.A_MENU, 8),
            "menu_sub": r.read(A_MENU_SUB, 8), "input_priority": r.read(A_PRIO, 8) >> 2,
            "room": "0x%08X" % r.read(C.A_ROOM), "aria_frame": r.read(C.A_FRAME),
            "player_px": [sx(r.read(P + 0x42, 16)), sx(r.read(P + 0x46, 16))],
            "camera": [r.read(A_CAM_X, 16), r.read(A_CAM_Y, 16)], "facing_left": bool(r.read(P + 0x58, 8) & 0x40),
            "hp": r.read(C.A_HP, 16), "dispcnt": "0x%04X" % r.read(0x04000000, 16),
            "token": "0x%06X" % (r.read(TOKEN) & 0xFFFFFF)}


def controllable(s, r):
    return (s["gs"] == GS_IN_GAME and s["menu"] == 1 and s["input_priority"] == 0 and r.read(C.A_PUPD) != 0
            and s["hp"] > 0)


def screen(r, path):
    r.shot(path)
    cols = screen_colours(path)
    return {"black": cols == {"#000000": 38400}, "white": cols == {"#ffffff": 38400}, "colours": len(cols)}


def follow(r, outdir, tag, start, until_control=True, maxf=MAXF):
    """Run frame by frame from the current frame; screenshot each frame. Stops once Soma has been controllable for
    one frame (or after maxf frames). Returns the per-frame list."""
    frames = []
    for i in range(maxf):
        r.run(1)
        s = status(r)
        s.update(screen(r, os.path.join(outdir, "%s-%04d.png" % (tag, s["frame"]))))
        frames.append(s)
        if until_control and controllable(s, r):
            break
    return frames


def black_until_lit(frames, allow_power_on_white):
    """(index of the first lit frame, offending frames). The first lit frame is the first that is neither entirely
    black nor entirely white; it must already be in game mode 4 with Aria's main loop running. Before it every frame
    must be entirely black. With allow_power_on_white (cold boot only), a run of entirely white frames is allowed at
    the very start: the hardware's power-on DISPCNT has forced blank set until Aria's first main-loop pass writes
    DISPCNT (its effect is visible one frame later), a state no crossing has (the hand-over leaves DISPCNT = 0).
    White after the first black frame is an offence."""
    bad, seen_black = [], False
    for i, f in enumerate(frames):
        if f["black"]:
            seen_black = True
            continue
        if f["white"]:
            if allow_power_on_white and not seen_black and f["aria_frame"] <= 1:
                continue
            bad.append({"frame": f["frame"], "gs": f["gs"], "white": True, "dispcnt": f["dispcnt"]})
            continue
        if not (f["gs"] == GS_IN_GAME and f["aria_frame"] > 0):
            bad.append({"frame": f["frame"], "gs": f["gs"], "colours": f["colours"], "dispcnt": f["dispcnt"]})
        return i, bad
    return None, bad


def front_end_seen(frames):
    """Frames where Aria's main loop ran a front-end mode (logo, title, file select, intro)."""
    return [f["frame"] for f in frames if f["aria_frame"] > 0 and f["gs"] in GS_FRONT_END]


def walk(r, key, frames=30):
    x0 = sx(r.read(P + 0x42, 16)) + r.read(A_CAM_X, 16)
    r.keys(key)
    r.run(frames)
    r.keys("0x0")
    r.run(10)
    return sx(r.read(P + 0x42, 16)) + r.read(A_CAM_X, 16) - x0


def check_arrival_state(res, rec, ctl, r):
    """Room, position, camera, facing and the new-game state at the first controllable frame."""
    exp = EXPECT[rec["name"]]
    res["at_control"] = ctl
    res["state"] = {"event_flag_0x20": bool(r.read(A_EVENT_FLAGS + 4) & 1), "red_soul": r.read(A_RED_SOUL, 8),
                    "soul0_count": r.read(A_SOULS, 8) & 0xF, "level": r.read(A_LEVEL, 8),
                    "hp": r.read(C.A_HP, 16), "max_hp": r.read(A_MAXHP, 16),
                    "cur_sector_room": [r.read(0x0200009E, 8), r.read(0x0200009F, 8)]}
    # Background music (m4a player 0 at IWRAM 0x03005360: song header, status; bit 31 = paused). Recorded only:
    # a transition room (03-23) starts no song in vanilla either; 00-00 starts Castle Corridor's.
    res["bgm"] = {"song_header": "0x%08X" % r.read(0x03005360), "status": "0x%08X" % r.read(0x03005364)}
    st = res["state"]
    res["asserts"] = {
        "room": ctl["room"] == "0x%08X" % image_room(rec["room"]),
        "position": ctl["player_px"] == [rec["x"], rec["y"]],
        "camera": ctl["camera"] == exp["cam"],
        "facing": ctl["facing_left"] == bool(rec["facing"]),
        "cur_sector_room": st["cur_sector_room"] == [rec["cur_sector"], rec["cur_room"]],
        "new_game_state": (st["event_flag_0x20"] and st["red_soul"] == 1 and st["soul0_count"] == 1
                           and st["level"] == 1 and st["hp"] == st["max_hp"] > 0),
    }


# ---------------------------------------------------------------- cold-boot arrivals

def arrive_check(name, tag):
    out = C.out_dir("aria-arrive-" + tag)
    rec = arrival_record(name)
    img, _ = C.build_variant("aria-arrive-" + tag, units="aria", cold_boot_arrival="aria:%s" % name)
    r = C.Runner(img, aos=False)
    res = {"arrival": "0x%04X %s" % (rec["id"], name)}
    try:
        frames = follow(r, out, "f", 0)
        lit, bad = black_until_lit(frames, allow_power_on_white=True)
        ctl = frames[-1] if frames and controllable(frames[-1], r) else None
        res["frames_logged"] = len(frames)
        res["power_on_white_frames"] = sum(1 for f in frames if f["white"])
        res["not_black_before_fade_in"] = bad
        res["front_end_modes_seen_at"] = front_end_seen(frames)
        res["first_lit_frame"] = frames[lit]["frame"] if lit is not None else None
        res["first_controllable_frame"] = ctl["frame"] if ctl else None
        res["measured_from"] = "power-on = kernel entry (cold-boot arrival)"
        if ctl:
            check_arrival_state(res, rec, ctl, r)
            r.shot(os.path.join(out, "control.png"))
            res["walk_left_px"] = walk(r, "LEFT")
            r.shot(os.path.join(out, "after-left.png"))
            res["asserts"]["responds_to_input"] = res["walk_left_px"] <= -8
        res["fail"] = r.fail
    finally:
        res["report"] = r.close().get("result")
    ok = (ctl is not None and lit is not None and not bad and not res["front_end_modes_seen_at"]
          and all(res["asserts"].values()) and not res["fail"])
    return ok, res


def arrive_0323():
    return arrive_check("dance-hall-03-23", "0323")


def arrive_0000():
    return arrive_check("castle-corridor-00-00", "0000")


# ---------------------------------------------------------------- crossings through the exit hook

def to_exit(r):
    """From power-on into 03-23: run until controllable, then hold RIGHT. Returns the frame of the door trigger
    (menu state 3) or None."""
    if not r.until(MAXF, C.A_MENU, 8, "==", 1)[0]:
        return None
    r.run(5)
    r.keys("RIGHT")
    met, fr = r.until(120, C.A_MENU, 8, "==", 3)
    return fr if met else None


def loop_check(name, tag):
    out = C.out_dir("aria-loop-" + tag)
    rec = arrival_record(name)
    img, _ = C.build_variant("aria-loop-" + tag, units="aria", cold_boot_arrival="aria:dance-hall-03-23",
                             defines={"AOF_ARIA_TEST_EXIT_TARGET": rec["id"]})
    r = C.Runner(img, aos=False)
    res = {"arrival": "0x%04X %s" % (rec["id"], name)}
    ctl = lit = None
    bad = []
    try:
        trig = to_exit(r)
        res["door_trigger_frame"] = trig
        if trig is not None:
            frames = follow(r, out, "g", trig)
            r.keys("0x0")
            # the hand-over: the first frame whose token names the arrival
            ho = next((f for f in frames if f["token"] == "0x%06X" % tok_word(rec["id"])), None)
            res["handover_frame"] = ho["frame"] if ho else None
            res["token_at_handover"] = ho["token"] if ho else None
            lit, bad = black_until_lit(frames, allow_power_on_white=False)
            ctl = frames[-1] if frames and controllable(frames[-1], r) else None
            res["not_black_before_fade_in"] = bad
            res["front_end_modes_seen_at"] = front_end_seen([f for f in frames if ho and f["frame"] > ho["frame"]])
            res["first_lit_frame"] = frames[lit]["frame"] if lit is not None else None
            res["first_controllable_frame"] = ctl["frame"] if ctl else None
            if ho and lit is not None and ctl:
                res["frames_handover_to_lit"] = frames[lit]["frame"] - ho["frame"]
                res["frames_handover_to_control"] = ctl["frame"] - ho["frame"]
                res["frames_trigger_to_lit"] = frames[lit]["frame"] - trig
                res["frames_trigger_to_control"] = ctl["frame"] - trig
                res["handover_frame_note"] = ("the token is sampled at each frame end: the hand-over (kernel entry) "
                                              "ran during handover_frame")
            if ctl:
                check_arrival_state(res, rec, ctl, r)
                r.shot(os.path.join(out, "control.png"))
                res["walk_left_px"] = walk(r, "LEFT")
                res["asserts"]["responds_to_input"] = res["walk_left_px"] <= -8
                res["asserts"]["token_cleared"] = (r.read(TOKEN) & 0xFFFFFF) != tok_word(rec["id"])
        res["fail"] = r.fail
    finally:
        res["report"] = r.close().get("result")
    ok = (ctl is not None and lit is not None and not bad and res.get("handover_frame") is not None
          and not res.get("front_end_modes_seen_at") and all(res["asserts"].values()) and not res["fail"])
    return ok, res


def loop_0323():
    return loop_check("dance-hall-03-23", "0323")


def loop_0000():
    return loop_check("castle-corridor-00-00", "0000")


def exit_fusion():
    out = C.out_dir("aria-exit-fusion")
    img, _ = C.build_variant("aria-exit-fusion", units="aria", cold_boot_arrival="aria:dance-hall-03-23")
    r = C.Runner(img, aos=False)
    res = {}
    ok = False
    try:
        trig = to_exit(r)
        res["door_trigger_frame"] = trig
        if trig is not None:
            frames = []
            ho = None
            for _ in range(40):
                r.run(1)
                f = {"frame": r.frame(), "token": "0x%06X" % (r.read(TOKEN) & 0xFFFFFF),
                     "fusion_mode": r.read(C.F_MODE, 16), "dispcnt": "0x%04X" % r.read(0x04000000, 16)}
                f.update(screen(r, os.path.join(out, "x-%04d.png" % f["frame"])))
                frames.append(f)
                if ho is None and f["token"] == "0x%06X" % tok_word(FUSION_S1_WEST_TUBE):
                    ho = f
                    break
            r.keys("0x0")
            res["handover_frame"] = ho["frame"] if ho else None
            res["token_at_handover"] = ho["token"] if ho else None
            res["frames_trigger_to_handover"] = ho["frame"] - trig if ho else None
            # From the frame after the trigger to the frame before the hand-over: Aria's own black. The hand-over
            # frame itself already shows Fusion's start-up (its forced blank is white on the frame it starts in).
            res["not_black_trigger_to_handover"] = [f["frame"] for f in frames[:-1] if not f["black"]]
            res["handover_frame_screen"] = {k: frames[-1][k] for k in ("black", "white", "colours")} if ho else None
            # Fusion's own start-up (no Fusion hook in this image): it must reach its title (game mode 0 with the
            # frame counter running), as from power-on. Its first frames are forced blank (white): finding 5.1 of
            # docs/design/m1-crossing-prototype.md, the Fusion track's to fix.
            r.run(600)
            res["fusion_mode_after_600"] = r.read(C.F_MODE, 16)
            res["fusion_frame_counter_after_600"] = r.read(C.F_FRAME16, 16)
            r.shot(os.path.join(out, "fusion-600.png"))
            ok = (ho is not None and not res["not_black_trigger_to_handover"]
                  and res["fusion_mode_after_600"] == C.F_TITLE and res["fusion_frame_counter_after_600"] > 0)
        res["fail"] = r.fail
        ok = ok and not r.fail
    finally:
        res["report"] = r.close().get("result")
    return ok, res


def unlisted_door():
    out = C.out_dir("aria-unlisted-door")
    img, _ = C.build_variant("aria-exit-fusion", units="aria", cold_boot_arrival="aria:dance-hall-03-23")
    r = C.Runner(img, aos=False)
    res = {}
    ok = False
    try:
        if r.until(MAXF, C.A_MENU, 8, "==", 1)[0]:
            r.run(5)
            r.keys("LEFT")
            met, trig = r.until(200, C.A_MENU, 8, "==", 3)
            met2, back = r.until(60, C.A_MENU, 8, "==", 1)
            r.keys("0x0")
            r.run(30)
            s = status(r)
            r.shot(os.path.join(out, "in-0313.png"))
            want = "0x%08X" % image_room(0x085147D0)   # 03-13 Dance Hall
            res.update({"trigger_frame": trig, "back_in_play_frame": back,
                        "menu3_frames": (back - trig) if met and met2 else None, "after": s, "expected_room": want})
            ok = (met and met2 and s["room"] == want and s["token"] == "0x000000" and 11 <= back - trig <= 15
                  and controllable(s, r))
        res["fail"] = r.fail
        ok = ok and not r.fail
    finally:
        res["report"] = r.close().get("result")
    return ok, res


# ---------------------------------------------------------------- the vanilla path is unchanged

def drive_new_game(rom, outdir, aos):
    """SELECT held 30 frames (the combined image's Aria selector; vanilla gets the same keys), then the aria-route
    script up to the pause menu, then RIGHT through 00-00's only door into 00-03. Condition-driven only."""
    os.makedirs(outdir, exist_ok=True)
    r = C.Runner(rom, aos=aos)
    steps, err = {}, None

    L = C.layout.load()

    def mark(name):
        room = r.read(C.A_ROOM)
        game, van = L.from_combined(room) if room >= 0x08800000 else ("aria", room)
        steps[name] = {"frame": r.frame(), "gs": r.read(C.A_GS, 8), "menu": r.read(C.A_MENU, 8),
                       "room_vanilla": "0x%08X" % van}

    def in_control():
        return (r.read(C.A_GS, 8) == 4 and r.read(C.A_MENU, 8) == 1 and (r.read(A_PRIO, 8) >> 2) == 0
                and r.read(C.A_PUPD) != 0 and r.read(C.A_HP, 16) > 0)

    try:
        r.keys("SELECT")
        r.run(30)
        r.keys("0x0")
        if not r.until(3000, C.A_GS, 8, "==", 1)[0]:
            raise RuntimeError("title never reached")
        r.until(3000, C.A_LOCK, 8, "==", 0)
        r.run(120)
        mark("title")
        for _ in range(40):
            if r.read(C.A_GS, 8) == 2 or r.fail:
                break
            r.press("A", 4, 30)
        if r.read(C.A_GS, 8) != 2:
            raise RuntimeError("file select never reached")
        mark("file_select")
        r.press("A", 4, 40)
        r.press("A", 4, 40)
        for _ in range(6):
            r.press("START", 4, 40)
            if r.until(300, C.A_GS, 8, "==", 4)[0] or r.fail:
                break
            r.press("A", 4, 40)
        if r.read(C.A_GS, 8) != 4:
            raise RuntimeError("in-game never reached")
        mark("in_game")
        spent = 0
        while not r.fail:
            if in_control():
                r.run(60)
                if in_control():
                    break
                continue
            if spent > 12000:
                raise RuntimeError("never controllable")
            r.press("B", 4, 30) if r.read(C.A_MENU, 8) == 6 else r.press("A", 2, 10)
            spent += 12
        mark("control")
        r.checkpoint(outdir, "control")
        r.press("START", 4, 90)
        r.press("B", 4, 60)
        mark("after_pause")
        r.keys("RIGHT")
        if not r.until(1500, C.A_MENU, 8, "==", 3)[0]:
            raise RuntimeError("00-00 door never triggered")
        mark("door_trigger")
        r.until(120, C.A_MENU, 8, "==", 1)
        r.keys("0x0")
        mark("door_done")
        r.run(60)
        r.checkpoint(outdir, "door")
        mark("after_door")
    except (RuntimeError, C.RunnerError) as e:
        err = str(e)
    fail = r.fail
    rep = r.close().get("result")
    return {"steps": steps, "error": err, "fail": fail, "result": rep}


# Aria's InitializeGame copies 0x880 bytes from 0x080000FC (_intr_main, cvaos asm/crt0.s) to IWRAM 0x03003CD0
# (gIntrMainBuffer, cvaos include/structs/main.h): the interrupt handler and, after it, whatever ROM follows. Patch
# sites inside 0x080000FC-0x0800097B therefore show up in that IWRAM copy as data (only the handler at its start is
# executed there). These words are excused, and only these.
INTR_COPY_SRC, INTR_COPY_DST, INTR_COPY_LEN = 0x080000FC, 0x03003CD0, 0x880


def intr_copy_ignores(info):
    out = []
    for p in info.get("patches", []):
        if p.get("engine") != "aria":
            continue
        at, n = int(p["vanilla_at"], 16), p["bytes"]
        lo, hi = max(at, INTR_COPY_SRC), min(at + n, INTR_COPY_SRC + INTR_COPY_LEN)
        if lo < hi:
            a = INTR_COPY_DST + (lo - INTR_COPY_SRC)
            out.append((a & ~3, (INTR_COPY_DST + (hi - INTR_COPY_SRC) + 3) & ~3))
    return out


def vanilla_path():
    out = C.out_dir("aria-vanilla-path")
    # Without the kernel's save layer (docs/design/m1-shared-save.md): this check proves the Aria unit leaves
    # Aria's vanilla path unchanged; the save layer by design changes gReadSramFast / gVerifySramFast and Aria's
    # first-boot format time. Its own effect on Aria's start-up is proved by save-baseline.
    img, info = C.build_variant("aria-vanilla-path", units="aria", save_layer=False)
    L = C.layout.load()
    excused = intr_copy_ignores(info)
    res = {"vanilla": drive_new_game(C.rom("aria"), os.path.join(out, "vanilla"), True),
           "aria_unit": drive_new_game(img, os.path.join(out, "aria-unit"), False),
           "excused_iwram_copies_of_patched_rom": ["0x%08X-0x%08X" % r for r in excused]}
    res["diff"] = {cp: C.diff_checkpoint(os.path.join(out, "vanilla"), os.path.join(out, "aria-unit"), cp,
                                         L.aria_delta, ignore=[C.STACK_RESIDUE] + excused)
                   for cp in ("control", "door")}
    v, a = res["vanilla"], res["aria_unit"]
    ok = (not v["error"] and not a["error"] and not v["fail"] and not a["fail"] and v["steps"] == a["steps"]
          and "after_door" in a["steps"] and a["steps"]["door_done"]["room_vanilla"] == "0x0850F15C"
          and all(C.diff_clean(d) for d in res["diff"].values()))
    return ok, res


CHECKS = {"aria-arrive-0323": arrive_0323, "aria-arrive-0000": arrive_0000, "aria-loop-0323": loop_0323,
          "aria-loop-0000": loop_0000, "aria-exit-fusion": exit_fusion, "aria-unlisted-door": unlisted_door,
          "aria-vanilla-path": vanilla_path}
