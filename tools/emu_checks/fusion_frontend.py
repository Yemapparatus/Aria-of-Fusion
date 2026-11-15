"""Fusion track, front end: a station save is the adventure's checkpoint; death, soft reset and Continue go through the
kernel (docs/design/m1-fusion-track.md, section 15; the lead's decisions of 2026-11-11 in 00-lead-directives.md).

fusion-checkpoint   One tracer session (tools/sram_trace.py: mGBA 0.10.5 with its HLE BIOS, every store to the save
                    chip with its PC) on the front-end image with both hook units and the kernel's test unit front-probe
                    (used only for its hand-over command, a teleport between Fusion arrival points: no save station is
                    reachable on foot from the tube room). Blank chip. In order (FILE 1 = kernel file 0):
                      A  power-on, the screen, New on FILE 1: Samus fresh in the tube room (start arrival 0x0001).
                      B  death before any save (energy poked to 0; Fusion's own death sequence runs): the adventure
                         begins again at the start arrival, fresh; no checkpoint.
                      C  LEFT into the castle, Soma's gold poked to a marker (G1), RIGHT back: Aria's live copy L1.
                      D  probe hand-over to arrival 0x0003 (Sector 1 save room 19, test data), Samus's state poked
                         (fusion_save.poke_state), a jump onto the save pad, YES: Fusion's own save writes the main slot
                         between kernel_save_commit_begin and kernel_save_commit (patch fusion-save-commit = F4). The
                         record: a checkpoint made in Fusion (SAVED AT A STATION), both engines committed, one save;
                         Fusion's committed slot holds the poked state with a valid checksum; Aria's committed slot is
                         Aria's live copy L1 (the kernel's roll-forward); Fusion's own stores land in its committed slot
                         only; the kernel's copies land exactly in Aria's committed slot.
                      E  state changed (energy, missiles), Fusion's soft-reset chord: black only until the kernel's
                         screen (never Fusion's title or file select), no store; the screen opens on its own title
                         with the chord held (m6) and past it says SAVED AT A STATION, SAVES 1; Continue: entry 0x7FFE, black until Samus fades in standing on the save pad in room
                         19 with the saved state, not the changed one.
                      F  state changed again, death: Fusion's death sequence, then black only (never Fusion's game-over
                         screen), entry 0x7FFE, Samus back on the pad with the saved state.
                      G  L2 and the other hero: probe hand-over to the tube room, LEFT into the castle (Soma resumes
                         his restored live copy: gold G1), gold poked to G2, RIGHT back (Aria's live copy now L2):
                         after both crossings the checkpoint is unchanged at every store. Death in Fusion: Aria's live
                         copy is its committed copy again (L1, not L2); the restore continues Fusion on the pad; a probe
                         hand-over to the tube and LEFT into the castle: Soma has gold G1, the checkpoint's, not G2.
                    Proofs over the trace: every store owned and every chip load from RAM (sram_trace.classify); for
                    each window (B, D, E, F, G crossings, G death) the chip is rebuilt store by store and after every
                    store the checkpoint a power-on would find is the one before or the one after the window
                    (save_checkpoint.torn_check, which also requires FILE 2's checkpoint to stay unchanged); the
                    kernel-copy stores of each window land exactly in the slots that window copies into. Frames are
                    classified (all black / white / lit) at every death, soft reset and Continue, and Fusion's game mode
                    is read every frame. Measures what a save costs and how long Continue and a death take.
fusion-checkpoint-mars  The same on the image built on MARS's base patch (docs/design/m1-mars-base.md); skipped, not
                    failed, without the local MARS patch.

Mutations (AOF_TEST_MUTATE=<name>, run with their own --out): f-commit-off (the F4 site back to the base's bytes),
f-death-off (the game-over word back), f-softreset-off (the soft-reset word back), f-continue-off (fusion_continue
returns at once). Each must make fusion-checkpoint fail. Emulator only.
"""
import os
import struct
import subprocess

from . import _common as C
from . import frontend_common as F
from .fusion_save import poke_state
from .save_survival import fusion_sum_ok
from .save_checkpoint import torn_check, copy_offsets, aria_copy_ok, slot, span

import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

# ---- Fusion RAM (src/fusion/symbols.txt; mf linker.ld) ----
MODE, SUB1, AREA, ROOM = 0x03000BDE, 0x03000BE0, 0x0300002C, 0x0300002D
X, Y, POSE = 0x0300125A, 0x0300125C, 0x03001245
EVENT, ENERGY, MAXEN, MISSILES = 0x03000B87, 0x03001310, 0x03001312, 0x03001314
PMT, FRAME16 = 0x03001348, 0x03000002          # gPreventMovementTimer, gFrameCounter16Bit (+1 per main-loop pass)
IN_GAME, SOFT_RESET, GAME_OVER = 1, 2, 8
TITLE_LIKE = (0, 6, 7)                          # title, erase-all-saves menu, file select / intro
SUB_PLAYING = 2
SPOSE_ON_SAVE_PAD = 32
SAVE_ROOM, SAVE_ARRIVAL, PAD_X = 19, 0x0003, 672    # crossings/fusion.json arrival 3; the pad sprite's x (sub-pixels)
TUBE_ROOM = 49
# Aria (Aria track's own checks: aria_save.py; read only here): gold, a field of the save slot's player block.
A_GOLD = 0x02013290
GOLD_1, GOLD_2 = 1111, 2222
# Save format (fusion_save.LIVE_COPY_FIELDS): gEquipment at file offset 0xC4 (energy, max energy, missiles, ...).
EQUIP_OFF = 0xC4

POKED = {"energy": 345, "max_energy": 399, "missiles": 42, "event": 5}


def fstate(t):
    return {"frame": t.frame(), "mode": t.read(MODE, 16), "sub": t.read(SUB1, 16), "area": t.read(AREA, 8),
            "room": t.read(ROOM, 8), "x": t.read(X, 16), "y": t.read(Y, 16), "pose": t.read(POSE, 8),
            "energy": t.read(ENERGY, 16), "max_energy": t.read(MAXEN, 16), "missiles": t.read(MISSILES, 16),
            "event": t.read(EVENT, 8)}


def has_saved_state(s):
    return all(s[k] == v for k, v in POKED.items())


def committed_fusion_values(b):
    en, mx, mi = struct.unpack_from("<HHH", b, EQUIP_OFF)
    return {"energy": en, "max_energy": mx, "missiles": mi, "event": b[0x21], "checksum_ok": fusion_sum_ok(b)}


def watch(t, maxf, until, key=None):
    """Step frame by frame until until(t) is true. Every frame: Fusion's game mode, the screen class (black, white,
    lit), the pending token. Returns a dict with the per-frame log condensed into runs and the frame `until` held."""
    log, runs, prev = [], [], None
    if key:
        t.keys(key)
    met = None
    for _ in range(maxf):
        t.run(1)
        c, aid, ok = F.token(t)
        cls = F.frame_class(t.pixels())[0]
        row = (t.read(MODE, 16), cls, ("0x%04X" % aid) if ok and aid else None)
        log.append((t.frame(),) + row)
        if row != prev:
            runs.append([t.frame()] + list(row))
            prev = row
        if until(t):
            met = t.frame()
            break
    if key:
        t.keys("none")
    return {"met": met, "log": log, "runs": runs}


def judge_to_black(w, first_mode, problems, tag):
    """From the frame after Fusion's game mode first reads `first_mode` (the death's mode 8, the soft reset's 2) to the
    end of the watch (the frame the watch stopped at excluded: the entered room's first lit frame, or the kernel's
    screen), every frame must be black, and the kernel must have an entry pending or its screen up within 5 frames
    (the hook runs on Fusion's next main-loop pass; Fusion's RAM keeps reading the mode until something else starts).
    Fusion's title, erase-menu and file-select modes must never be read with anything on screen."""
    log = w["log"]
    idx = [i for i, r in enumerate(log) if r[1] == first_mode]
    out = {"first": log[idx[0]][0] if idx else None}
    if not idx:
        problems.append("%s: Fusion never reached game mode %d" % (tag, first_mode))
        return out
    bad = [r for r in log if r[1] in TITLE_LIKE and r[2] != "black" and r[0] != w["met"]]
    if bad:
        problems.append("%s: Fusion's title, erase menu or file select was shown (%r)" % (tag, bad[:3]))
    after = [r for r in log[idx[0] + 1:] if r[0] != w["met"]]
    nonblack = [r for r in after if r[2] != "black"]
    out["nonblack_after_mode"] = nonblack[:5]
    out["black_frames_after_mode"] = sum(1 for r in after if r[2] == "black")
    if nonblack:
        problems.append("%s: a frame that is not black after the hook: %r" % (tag, nonblack[:3]))
    tok = [r[0] for r in log[idx[0]:] if r[3]]
    out["frames_mode_to_kernel"] = (tok[0] - log[idx[0]][0]) if tok else None
    if first_mode == GAME_OVER and (not tok or tok[0] - log[idx[0]][0] > 5):
        problems.append("%s: no kernel entry within 5 frames of game mode %d: Fusion's own handler ran"
                        % (tag, first_mode))
    if w["met"] is None:
        problems.append("%s: the watch ended before the next room or the screen" % tag)
    return out


def stand_on_pad(t, maxf=400):
    """Room 19 (entered through door 40 at x 288): walk right to x 590, jump onto the save platform (it floats above
    the pad at x 672, top about y 593) and stay until Samus sinks into the pad (pose 32) and the save question is up
    (gPreventMovementTimer set by the banner). Returns the frame the question is up, or None."""
    t.keys("RIGHT")
    for _ in range(200):
        t.run(1)
        if t.read(X, 16) >= 590:
            break
    t.keys("none")
    t.run(10)
    for i in range(70):
        x = t.read(X, 16)
        t.keys("A+RIGHT" if 5 < i < 40 and x < PAD_X else "A")
        t.run(1)
    t.keys("none")
    met, _ = t.until(maxf, POSE, 8, "==", SPOSE_ON_SAVE_PAD)
    if not met:
        return None
    met, fr = t.until(200, PMT, 16, "!=", 0)
    return fr if met else None


def until_playing(t):
    return t.read(MODE, 16) == IN_GAME and t.read(SUB1, 16) == SUB_PLAYING


def until_room_lit(t):
    """Fusion in game, fading a room in or playing (not dying, sub-mode 5), and the frame is lit."""
    return t.read(MODE, 16) == IN_GAME and t.read(SUB1, 16) in (1, 2) and F.frame_class(t.pixels())[0] == "lit"


def first_move(t, maxf=300):
    """From a Continue's fade-in: wait until Samus is in play (sub-mode 2) and out of the "loading a save" pose (61),
    then hold RIGHT (a new press) until her x changes. Returns (frame out of the pose, frame she moved) or Nones."""
    out_of_pose = None
    for _ in range(maxf):
        t.run(1)
        if until_playing(t) and t.read(POSE, 8) != 61:
            out_of_pose = t.frame()
            break
    if out_of_pose is None:
        return None, None
    x0 = t.read(X, 16)
    t.keys("RIGHT")
    mv = None
    for _ in range(maxf):
        t.run(1)
        if t.read(X, 16) != x0:
            mv = t.frame()
            break
    t.keys("none")
    return out_of_pose, mv


def checkpoint_session(base=None):
    name = "fusion-checkpoint" + C.base_suffix(base)
    missing = C.base_missing(base)
    if missing:
        return None, {"skipped": missing}
    out = C.out_dir(name)
    img, info = F.image("fusion-fe-probe" + C.base_suffix(base), probe=True, **C.base_opts(base))
    W = T.writers(info)
    S = F.S
    res, problems, win, meas = {"image_sha1": None}, [], {}, {}
    marks = []
    tracefile = os.path.join(out, "trace.csv")

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    def n_events():
        return t.save_trace(tracefile)

    def mark(nm, c0, e0):
        marks.append((nm, e0, n_events(), c0, t.sram()))

    t = F.tracer(img, out)
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        t.clear_trace()
        # A. New on FILE 1
        F.wait_screen(t)
        F.key(t, "A")
        t.keys("A")
        aid = F.catch_entry(t, 40)
        t.keys("none")
        want(aid == F.START, "A: New entered %r", aid)
        t.until(240, MODE, 16, "==", IN_GAME)
        t.run(40)
        s = win["A"] = fstate(t)
        want(s["room"] == TUBE_ROOM and s["energy"] == 99, "A: Samus not fresh in the tube room: %r", s)

        # B. death before any save: the start arrival again, fresh
        c0, e0 = t.sram(), n_events()
        t.write(ENERGY, 16, 0)
        f0 = t.frame()
        w = watch(t, 600, lambda t: until_room_lit(t) and t.frame() > f0 + 60)
        mark("B", c0, e0)
        b = win["B"] = judge_to_black(w, GAME_OVER, problems, "B")
        ent = [r for r in w["log"] if r[3]]
        b["entry"] = ent[0][3] if ent else None
        b["runs"] = w["runs"]
        t.run(30)
        b["after"] = fstate(t)
        b["directory"] = S.parse_directory(t.sram())[0]
        want(b["entry"] == "0x%04X" % F.START, "B: the death before a save entered %r, not the start arrival",
             b["entry"])
        want(b["after"]["room"] == TUBE_ROOM and b["after"]["energy"] == 99 and b["after"]["mode"] == IN_GAME,
             "B: not a fresh start in the tube room: %r", b["after"])
        want(b["directory"]["flags"][0] == 1 and b["directory"]["saves"][0] == 0,
             "B: directory after the death %r", b["directory"])

        # C. into the castle and back: Aria's live copy L1 (gold G1)
        t.keys("LEFT")
        met, _ = t.until(600, F.A_GS, 8, "==", 4)
        t.keys("none")
        t.run(60)
        want(met, "C: no arrival in the castle")
        t.write(A_GOLD, 32, GOLD_1)
        t.keys("RIGHT")
        met, _ = t.until(600, MODE, 16, "==", IN_GAME)
        t.run(40)
        t.keys("none")
        chip_c = t.sram()
        L1 = slot(chip_c, 1, True)
        dC = S.parse_directory(chip_c)[0]
        win["C"] = {"directory": dC, "state": fstate(t)}
        want(met and dC["live"][0] == 3, "C: after the round trip both live copies are not flagged: %r", dC)

        # D. the save room, poked state, a real station save
        F.probe(t, F.CMD_HANDOVER, SAVE_ARRIVAL & 0xFF, SAVE_ARRIVAL >> 8)
        met, _ = t.until(300, ROOM, 8, "==", SAVE_ROOM)
        t.until(200, SUB1, 16, "==", SUB_PLAYING)
        t.run(20)
        want(met, "D: the hand-over did not reach the save room")
        win["D_poked"] = poke_state(t)
        q = stand_on_pad(t)
        want(q is not None, "D: Samus did not get onto the save pad (state %r)", fstate(t))
        t.run(30)
        c0, e0 = t.sram(), n_events()
        before = S.parse_directory(c0)[0]
        fc0 = t.read(FRAME16, 16)
        t.press("A", 2, 0)
        pressed = t.frame()
        saved_at, lag = None, 0
        for _ in range(30):
            t.run(1)
            d = S.parse_directory(t.sram())[0]
            if saved_at is None and d["saves"][0] == before["saves"][0] + 1:
                saved_at = t.frame()
        fc1 = t.read(FRAME16, 16)
        lag = (t.frame() - pressed + 2) - ((fc1 - fc0) & 0xFFFF)
        mark("D", c0, e0)
        c1 = t.sram()
        d = win["D"] = {"directory": S.parse_directory(c1)[0], "committed_fusion": committed_fusion_values(
            slot(c1, 0, False)), "fusion_live_flag_after": None}
        meas["save_A_press_to_checkpoint_frames"] = None if saved_at is None else saved_at - pressed
        meas["save_main_loop_frames_lost"] = lag
        dd = d["directory"]
        want(saved_at is not None, "D: the save made no checkpoint within 30 frames")
        want(dd["flags"][0] == 3 and dd["committed"][0] == 3 and dd["saves"][0] == 1 and dd["pending"] == 0
             and dd["live"][0] == 2, "D: directory after the save %r", dd)
        cf = d["committed_fusion"]
        want(cf["checksum_ok"] and all(cf[k] == POKED[k] for k in POKED),
             "D: Fusion's committed copy does not hold the saved state: %r", cf)
        want(aria_copy_ok(L1, slot(c1, 1, False), True), "D: Aria's committed copy is not its live copy L1")
        events = T.read_trace(tracefile)
        ev = events[marks[-1][1]:marks[-1][2]]
        fz = sorted({e["offset"] for e in ev if W.get(e["pc"]) == "fusion"})
        lo, n = S.slot(0, 0, False)
        d["fusion_store_span"] = span(fz)
        want(fz and all(lo <= o < lo + n for o in fz), "D: Fusion's save stored outside its committed slot: %r",
             span(fz))
        # let the "saved" message finish; take note of when Samus can move again
        t.run(120)
        for _ in range(8):
            t.press("A", 2, 10)
        win["D_after"] = fstate(t)

        # E. changed state, soft reset, the screen, Continue
        t.write(ENERGY, 16, 111)
        t.write(MISSILES, 16, 7)
        c0, e0 = t.sram(), n_events()
        w = watch(t, 200, lambda t: F.state(t) is not None, key="A+B+START+SELECT")
        st = F.state(t)
        t.run(2)
        opened_on = (F.state(t) or {}).get("level")      # m6: the title, which the held chord must not pass
        F.pass_title(t)
        rows, _ = F.screen(t)
        t.pixels(os.path.join(out, "screen-after-reset.png"))
        e_ = win["E"] = judge_to_black(w, SOFT_RESET, problems, "E")
        want(e_.get("first") is not None and w["met"] is not None and w["met"] - e_["first"] <= 10,
             "E: the screen was not up within 10 frames of the soft reset (%r, %r)", e_.get("first"), w["met"])
        e_.update({"screen": rows[4:8], "request": st and st["request"], "runs": w["runs"],
                   "stores": n_events() - e0, "opened_on": opened_on})
        want(opened_on == "title", "E: the screen opened on %r, not its title", opened_on)
        want(st is not None, "E: the soft reset did not reach the kernel's screen")
        want(e_["stores"] == 0, "E: %d stores between the soft reset and the screen", e_["stores"])
        want(rows[5].strip() == "SAVED AT A STATION" and rows[6].strip() == "SAVES 1", "E: the screen says %r",
             rows[4:8])
        t.run(10)
        F.key(t, "A")
        st = F.state(t)
        e_["options"] = st and st["options"]
        want(st and st["options"] and st["options"][0] == "CONTINUE", "E: the file's options are %r",
             st and st["options"])
        c0, e0 = t.sram(), n_events()
        F.key(t, "A", 2, 0)
        k0 = t.frame()
        w = watch(t, 300, until_room_lit)
        mark("E", c0, e0)
        ent = [r for r in w["log"] if r[3]]
        e_["entry"] = ent[0][3] if ent else None
        e_["continue_runs"] = w["runs"]
        lit = w["met"]
        nonblack = [r for r in w["log"] if r[2] != "black" and r[0] != lit]
        want(not nonblack, "E: a frame that is not black between Continue and the room: %r", nonblack[:3])
        want(e_["entry"] == "0x%04X" % F.LOCAL_CONTINUE, "E: Continue entered %r, not Fusion 0x7FFE", e_["entry"])
        s = e_["continued"] = fstate(t)
        want(s["room"] == SAVE_ROOM and s["x"] == PAD_X and has_saved_state(s),
             "E: Continue did not bring Samus back on the save pad with the saved state: %r", s)
        meas["continue_A_to_first_lit_frame"] = None if lit is None else lit - k0
        free, mv = first_move(t)
        e_["pose_after_loading"] = t.read(POSE, 8)
        meas["continue_A_to_in_play_out_of_loading_pose"] = None if free is None else free - k0
        meas["continue_A_to_hero_moving"] = None if mv is None else mv - k0
        want(mv is not None, "E: Samus did not move after Continue")
        t.run(20)

        # F. changed state, death: back on the pad with the saved state
        t.write(ENERGY, 16, 222)
        t.write(MISSILES, 16, 9)
        t.run(5)
        c0, e0 = t.sram(), n_events()
        t.write(ENERGY, 16, 0)
        f0 = t.frame()
        w = watch(t, 700, lambda t: until_room_lit(t) and t.frame() > f0 + 60)
        mark("F", c0, e0)
        f_ = win["F"] = judge_to_black(w, GAME_OVER, problems, "F")
        ent = [r for r in w["log"] if r[3]]
        f_["entry"] = ent[0][3] if ent else None
        f_["runs"] = w["runs"]
        meas["death_energy_0_to_game_over_mode"] = None if f_["first"] is None else f_["first"] - f0
        meas["death_hook_to_first_lit_frame"] = None if (w["met"] is None or f_["first"] is None) else \
            w["met"] - f_["first"]
        free, mv = first_move(t)
        meas["death_hook_to_in_play_out_of_loading_pose"] = None if (free is None or f_["first"] is None) else \
            free - f_["first"]
        meas["death_hook_to_hero_moving"] = None if (mv is None or f_["first"] is None) else mv - f_["first"]
        s = f_["continued"] = fstate(t)
        want(f_["entry"] == "0x%04X" % F.LOCAL_CONTINUE, "F: the death entered %r, not Fusion 0x7FFE", f_["entry"])
        want(s["room"] == SAVE_ROOM and has_saved_state(s), "F: the death did not restore the saved state: %r", s)
        t.pixels(os.path.join(out, "after-death.png"))

        # G. L2, and the other hero as of the checkpoint
        ck = S.checkpoint(t.sram(), 0)
        F.probe(t, F.CMD_HANDOVER, 0x01, 0x00)
        met, _ = t.until(300, ROOM, 8, "==", TUBE_ROOM)
        t.until(200, SUB1, 16, "==", SUB_PLAYING)
        t.run(20)
        want(met, "G: the hand-over did not reach the tube room")
        c0, e0 = t.sram(), n_events()
        t.keys("LEFT")
        met, _ = t.until(600, F.A_GS, 8, "==", 4)
        t.keys("none")
        t.run(60)
        g = win["G"] = {"in_castle": bool(met), "gold_on_arrival": t.read(A_GOLD, 32)}
        t.write(A_GOLD, 32, GOLD_2)
        t.keys("RIGHT")
        met, _ = t.until(600, MODE, 16, "==", IN_GAME)
        t.run(40)
        t.keys("none")
        mark("G-crossings", c0, e0)
        chip_g = t.sram()
        L2 = slot(chip_g, 1, True)
        g["checkpoint_unchanged_by_crossings"] = S.checkpoint(chip_g, 0) == ck
        g["aria_live_changed"] = L2 != L1
        want(g["gold_on_arrival"] == GOLD_1, "G: Soma did not resume the restored copy (gold %r)", g["gold_on_arrival"])
        want(g["checkpoint_unchanged_by_crossings"], "G: a crossing changed the checkpoint")
        want(g["aria_live_changed"], "G: Aria's live copy did not change, so the test proves nothing")
        c0, e0 = t.sram(), n_events()
        t.write(ENERGY, 16, 0)
        f0 = t.frame()
        w = watch(t, 700, lambda t: until_room_lit(t) and t.frame() > f0 + 60)
        mark("G-death", c0, e0)
        gd = judge_to_black(w, GAME_OVER, problems, "G death")
        c1 = t.sram()
        g["death"] = gd
        want(aria_copy_ok(slot(c1, 1, False), slot(c1, 1, True), False) and slot(c1, 1, True)[1:] != L2[1:],
             "G: after the death Aria's live copy is not its committed copy (L1)")
        t.until(200, SUB1, 16, "==", SUB_PLAYING)
        t.run(20)
        F.probe(t, F.CMD_HANDOVER, 0x01, 0x00)
        t.until(300, ROOM, 8, "==", TUBE_ROOM)
        t.until(200, SUB1, 16, "==", SUB_PLAYING)
        t.run(20)
        t.keys("LEFT")
        met, _ = t.until(600, F.A_GS, 8, "==", 4)
        t.keys("none")
        t.run(60)
        g["gold_after_death_and_crossing"] = t.read(A_GOLD, 32)
        want(met and g["gold_after_death_and_crossing"] == GOLD_1,
             "G: after the death a crossing found Soma with gold %r, not the checkpoint's %d",
             g["gold_after_death_and_crossing"], GOLD_1)
        g["directory_end"] = S.parse_directory(t.sram())[0]
        reads = t.reads()
        n_events()
    finally:
        t.close()

    events = T.read_trace(tracefile)
    own = T.classify(events, W, S, reads=reads)
    res["ownership"] = {k: own[k] for k in ("stores", "violations", "by_writer", "first_violations", "ok",
                                            "loads_from_rom")}
    want(own["ok"], "ownership: %r %r", own["first_violations"][:3], own.get("loads_from_rom"))
    fl, fc, al, ac = S.slot(0, 0, True), S.slot(0, 0, False), S.slot(1, 0, True), S.slot(1, 0, False)
    rng = lambda a: set(range(a[0], a[0] + a[1]))  # noqa: E731
    restore = rng(fl) | rng(al) | {S.aria_lock}
    exact = {"B": set(), "D": rng(ac), "E": restore, "F": restore, "G-crossings": set(), "G-death": restore}
    torn, copies = {}, {}
    for nm, e0, e1, c0, c1 in marks:
        ev = events[e0:e1]
        offs = copy_offsets(ev, W)
        copies[nm] = span(offs)
        want(set(offs) == exact[nm], "%s: kernel-copy stores %r, not exactly the slots this step copies into", nm,
             span(offs))
        tc = torn[nm] = torn_check(ev, c0, c1, 0)
        want(tc["bad"] == 0, "%s: %d stores leave a checkpoint that is neither the old nor the new: %r", nm,
             tc["bad"], tc["first_bad"])
        want(tc["replay_ends_at_the_real_chip"], "%s: the replay does not end at the chip read back", nm)
        if nm in ("E", "F", "G-crossings", "G-death"):
            want(not tc["old_differs_from_new"], "%s: the checkpoint changed (a restore or a crossing must not)", nm)
    want(torn.get("D", {}).get("old_differs_from_new"), "D: the save did not change the checkpoint")
    res.update({"windows": win, "measurements": meas, "kernel_copy_stores": copies, "torn_writes": torn,
                "mutations": info.get("mutations"), "problems": problems})
    with open(img, "rb") as f:
        import hashlib
        res["image_sha1"] = hashlib.sha1(f.read()).hexdigest()
    return not problems, res


# ---------------------------------------------------------------- deliberate breakage

def _unit_symbol(info, unit, sym):
    nm = projconfig.tool(projconfig.load(), "nm")
    elf = os.path.join(projconfig.ROOT, info["units"][unit]["elf"])
    for line in subprocess.run([nm, elf], capture_output=True, text=True, check=True).stdout.splitlines():
        p = line.split()
        if len(p) == 3 and p[2] == sym:
            return int(p[0], 16) & ~1
    raise RuntimeError("mutation: %s not in unit %s" % (sym, unit))


@C.mutation("f-commit-off", "Fusion images with the save layer: the F4 site (Sram_QuickSave, 0x0807F3AC) back to the "
            "base's bytes: a station save writes Fusion's slots as vanilla, with no kernel commit")
def _m_commit(img, info, base, fb):
    if not info.get("save_layer"):
        return "not applied"
    C._restore_base_bytes(img, base, fb, 0x0807F3AC, 8)
    return "0x0807F3AC: 8 bytes of the %s base restored" % base


@C.mutation("f-death-off", "Fusion images with the save layer: AgbMain's game-over jump-table word (0x08000298) back "
            "to the base's: a death shows Fusion's game-over screen")
def _m_death(img, info, base, fb):
    if not info.get("save_layer"):
        return "not applied"
    C._restore_base_bytes(img, base, fb, 0x08000298, 4)
    return "0x08000298: 4 bytes of the %s base restored" % base


@C.mutation("f-softreset-off", "AgbMain's soft-reset jump-table word (0x08000280) back to the base's: the chord runs "
            "Fusion's SoftReset and its title")
def _m_reset(img, info, base, fb):
    C._restore_base_bytes(img, base, fb, 0x08000280, 4)
    return "0x08000280: 4 bytes of the %s base restored" % base


@C.mutation("f-continue-off", "fusion_continue returns at once (bx lr): an entry 0x7FFE leaves Fusion at its title")
def _m_continue(img, info, base, fb):
    if "fusion" not in info["units"]:
        return "not applied (no Fusion unit)"
    a = _unit_symbol(info, "fusion", "fusion_continue")
    img[a - 0x08000000:a - 0x08000000 + 2] = (0x4770).to_bytes(2, "little")
    return "fusion_continue (0x%08X): bx lr" % a


CHECKS = {"fusion-checkpoint": checkpoint_session,
          "fusion-checkpoint-mars": lambda: checkpoint_session("mars")}
