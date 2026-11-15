"""Aria track, save points and the front end (stage 2 of "save points, two files, and the front end"): Aria's statue
save makes the adventure's checkpoint, a death and Continue return to it, a soft reset and every route to Aria's own
title reach the kernel's screen, SLEEP is refused. Design and results: docs/design/m1-aria-track.md section 12.

Every session runs in the save-chip tracer (tools/sram_trace.py: the emulator lock, a 60 s limit, every chip store
with its PC); the chip is carried from one session to the next. Emulator only (mGBA 0.10.5 with its HLE BIOS).
"Death" below is Aria's own death sequence entered the way the player's death animation enters it: the in-game
sub-mode 0x02000064 := 2 (cvaos sub_0800C8C8: fade to black, clear the game, game mode 5). A death from a real enemy
hit was run once by hand (section 12.3), not here: when a zombie reaches Soma is not under the check's control.

aria-checkpoint   An Aria-only front-end image (the Aria unit, the screen at power-on, start arrival
                  aria:dance-hall-03-23; a test define sends 03-23 door 1 to the 00-00 arrival, so the crossing is the
                  kernel's real hand-over and no other engine runs). Blank chip (0xFF).
                  A  power-on, the screen, New on FILE 1: black only until Soma is lit in 03-23; fresh Soma.
                  B  death before any save: Aria's death fade, then (no GAME OVER, no title) the adventure begins again
                     at the start arrival: entry 0x8001, a fresh Soma, the record "adventure, no checkpoint".
                  C  Soma is taken to the save room 0:14 (Aria's room-change request, the save-survival route) with
                     gold 31337 and HP below maximum, and saves at the statue: one commit (record: checkpoint in the
                     castle, Aria's committed copy, 1 save), Aria's slot 0 = his saved state with HP healed, the
                     live slot untouched. Every store of the save is replayed: after each one the checkpoint a
                     power-on finds is the old one (none) or the new one, never a mixture.
                  D  gold 4242, HP down; back to 03-23, RIGHT through door 1 (a crossing into the 00-00 arrival): the
                     checkpoint is the same after every store of the crossing (L2), the live copy carries gold 4242
                     and the arrival resumes from it.
                  E  death in 00-00: entry 0xFFFE (continue in Aria): Soma in the save room at the statue with gold
                     31337 and full HP, his whole save state equal to the committed slot; the live copy made equal to
                     it by the kernel; the checkpoint unchanged.
                  F  gold 777, soft reset (A+B+SELECT held, then START): the kernel's screen (request "power-on"), the
                     held keys do nothing (it stays on its title, m6), no store; past the title it says SAVED IN THE
                     CASTLE / SAVES 1. Continue: entry 0xFFFE, Soma at the statue with gold 31337.
                  G  SLEEP from the pause menu (m5 39, the lead's "vanilla's one shot restore"): the "Pause the
                     game?" question opens, YES writes the file's live copy and the kernel's one-shot suspend, play
                     ends at the kernel's screen (which says SUSPENDED), Continue enters Aria with 0xFFFD and Soma
                     stands where he slept with the gold he had, the record's suspend is gone, and the Continue
                     after a soft reset is the checkpoint again (gold 31337, not the suspend's 909).
                  From each trigger (New, a death's game-over mode, Continue) to the lit room every frame is black and
                  Aria's game mode is never its logo, title, file select, intro or licence state (0, 1, 2, 7, 12),
                  and mode 5 (game over) lasts at most one frame, black. Frames measured: the save, the death and
                  Continue to control.
                  H  test variant with the gate's rule of before 2026-11-15 (AOF_ARIA_TEST_SLEEP_REFUSED), Continue,
                     SLEEP: refused with vanilla's message, no question, no store, play goes on.
                  Every store of A-H must pass the ownership rules; the kernel's copies only into the slots they copy.
aria-checkpoint-linked  The image a player gets (both hook units, the screen, start arrival fusion:s1-west-tube; the
                  Fusion unit as it is in the tree at that moment). New: Samus (energy marked 1) -> Soma, statue save:
                  Fusion's committed copy becomes its live copy (the checkpoint holds both heroes); Soma -> Samus
                  (energy marked 2, later than the checkpoint) -> Soma; death in the castle: Continue in the castle,
                  Fusion's live copy put back to the checkpoint's; Soma -> Samus: Samus has the checkpoint's energy,
                  not the later one. The checkpoint never changes at a crossing. Ownership.
"""
import os

from . import _common as C
from . import aria_crossing as AC
from . import aria_save as AS
from . import frontend_common as F
import savelayout as SL  # noqa: E402
from .crossing_progress import aria_room_request
from .save_survival import aria_statue_save

import sram_trace as T  # noqa: E402

START_ID = 0x8001                       # aria:dance-hall-03-23, the start arrival of the Aria-only image
LOOP_TARGET = 0x8002                    # 03-23 door 1 -> castle-corridor-00-00 (test define)
CONTINUE_ID = 0x8000 | F.LOCAL_CONTINUE
RESUME_ID = 0x8000 | F.LOCAL_RESUME     # m5 39: the entry that resumes Aria's one-shot suspend
A_SUB = 0x02000065
DEATH_SUBMODE = 2                       # in-game sub-mode of the death sequence (cvaos sub_0800C8C8)
GS_GAME_OVER = 5
GS_NATIVE_FRONT = (0, 1, 2, 7, 12)      # Konami logo, title, file select, intro, licence logo
SLEEP_QUESTION_CURSOR = 0x02000E60      # gEwramData + 0xE2C + 0x34: set to 0x95 only when "Pause the game?" opens
SAVE_ROOM_XY = (123, 143)               # Soma at the statue of 0:14 after the save (measured, section 12)


# ---------------------------------------------------------------- frame-by-frame watching

def frame_rec(t, px=False):
    c, aid, ok = C.read_token(t)
    r = {"frame": t.frame(), "gs": t.read(C.A_GS, 8), "stage": t.read(AC.A_STAGE, 8), "menu": t.read(C.A_MENU, 8),
         "aria_frame": t.read(C.A_FRAME),
         "token": aid if ok and aid not in (0, 0xFFFF) else None,
         "kfront": t.read(F.KFRONT_RAM) == F.KFRONT_MAGIC}
    if px:
        r["px"] = F.frame_class(t.pixels())[0]
    return r


def watch(t, stop, maxf, px_from=None):
    """Run frame by frame until stop(rec) or maxf frames; px_from(rec) says from which frame on screenshots are
    classified (black / white / lit). Returns the records."""
    recs, px_on = [], px_from is None
    for _ in range(maxf):
        t.run(1)
        r = frame_rec(t)
        if not px_on and px_from(r):
            px_on = True
        if px_on:
            r["px"] = F.frame_class(t.pixels())[0]
        recs.append(r)
        if stop(r):
            break
    return recs


def judge_path(recs, what):
    """The frames between a trigger and the lit room: no native front-end mode, never the kernel's screen (unless
    `what` allows it), game over at most one frame and black, black until the first lit frame and Soma controllable
    after it. Returns (facts, problems)."""
    p = []
    # Aria's start-up zeroes EWRAM, so its game-mode byte reads 0 until the first main-loop pass: a mode counts as
    # run only once Aria's frame counter is running (as aria_crossing.front_end_seen)
    modes = sorted(set(r["gs"] for r in recs if r["aria_frame"] > 0))
    lit = next((i for i, r in enumerate(recs) if r.get("px") == "lit"), None)
    go = [r for r in recs if r["gs"] == GS_GAME_OVER]
    f = {"frames": len(recs), "modes_seen": modes, "game_over_frames": len(go),
         "game_over_stages": sorted(set(r["stage"] for r in go)),
         "first_lit": None if lit is None else recs[lit]["frame"], "tokens": sorted(set(
             "0x%04X" % r["token"] for r in recs if r["token"] is not None))}
    if any(m in GS_NATIVE_FRONT for m in modes):
        p.append("%s: Aria's own front end ran (modes %r)" % (what, modes))
    # the screen's state block stays in RAM, switched off, from a choice on it until the kernel's launch clears it
    tok = next((i for i, r in enumerate(recs) if r["token"] is not None), 0)
    if any(r["kfront"] for r in recs[tok:]):
        p.append("%s: the kernel's screen showed" % what)
    # game over may stay the recorded mode while the kernel's restore runs (Aria's RAM is untouched then), but its
    # stage 0, which draws GAME OVER, must never have run, and the screen must stay black
    if any(r["stage"] != 0 for r in go) or any(r.get("px") != "black" for r in go if "px" in r):
        p.append("%s: GAME OVER was drawn or the screen was not black in game over (%r)" % (what, f["game_over_stages"]))
    if lit is None:
        p.append("%s: never lit" % what)
    else:
        bad = [r["frame"] for r in recs[:lit] if "px" in r and r["px"] != "black"]
        if bad:
            p.append("%s: frames before the lit room are not black: %r" % (what, bad[:5]))
    return f, p


def lit_and_control(t, recs, maxf=200):
    """After watch() stopped at the first lit frame: run until Soma is controllable. Returns the frame."""
    return AS.wait_control(t, maxf)


def die(t):
    """Enter Aria's own death sequence (in-game sub-mode 2, stage 0), as the player's death animation does."""
    t.write(A_SUB, 8, 0)
    t.write(C.A_MENU, 8, DEATH_SUBMODE)


def death_to_play(t, what, P, maxf=700):
    """Die, then watch until the room is lit again. Screenshots from the first frame of game over on (the death fade
    before it is Aria's own sequence). Returns (facts, records)."""
    f0 = t.frame()
    die(t)
    recs = watch(t, lambda r: r.get("px") == "lit" and r["gs"] == AS.GS_IN_GAME, maxf,
                 px_from=lambda r: r["gs"] != AS.GS_IN_GAME or r["token"] is not None)
    f, p = judge_path([r for r in recs if "px" in r], what)
    fade = [r for r in recs if r["gs"] == AS.GS_IN_GAME and r["menu"] == DEATH_SUBMODE]
    f["death_fade_frames"] = len(fade)
    go = next((r["frame"] for r in recs if r["gs"] == GS_GAME_OVER), None)
    f["game_over_frame"] = go
    ctl = AS.wait_control(t, 200)
    f["controllable_frame"] = ctl
    if go is not None and ctl is not None:
        f["game_over_to_control"] = ctl - go
        f["trigger_to_control"] = ctl - f0
    if go is None:
        p.append("%s: game over was never entered" % what)
    if ctl is None:
        p.append("%s: Soma not controllable afterwards" % what)
    P += p
    return f, recs


def chord_reset(t):
    """Aria's soft reset: A+B+SELECT held, then START (SoftResetCheck ignores the chord when all four are new in one
    frame). Leaves the keys held. Returns the frame of the START press."""
    t.keys("A+B+SELECT")
    t.run(3)
    t.keys("A+B+START+SELECT")
    return t.frame()


def slot_bytes(chip, S, k):
    o = AS.slot_chip(S, k)
    return chip[o[0]:o[1]]


def gold_in_slot(chip, S, k):
    o = AS.slot_chip(S, k)[0] + (AS.GOLD - AS.PLAYER[0])
    return int.from_bytes(chip[o:o + 4], "little")


def same_checkpoint(S, f):
    """A replay over traced stores: (events, start chip) -> the checkpoints found after each store, as a sorted list
    of distinct values (repr), and the number of stores. f = the file."""
    def replay(events, start):
        chip = bytearray(start)
        seen, order = {}, []
        k0 = repr(S.checkpoint(bytes(chip), f))
        seen[k0] = 0
        order.append(k0)
        for e in events:
            chip[e["offset"]] = e["value"]
            k = repr(S.checkpoint(bytes(chip), f))
            if k not in seen:
                seen[k] = e["frame"]
                order.append(k)
        return {"stores": len(events), "distinct": len(order), "order": order}
    return replay


def store_frames(events, info):
    """Per writer: the number of chip stores and the frames they fall in (the cost of a save, in frames)."""
    w = T.writers(info)
    by = {}
    for e in events:
        k = w.get(e["pc"], "0x%08X" % e["pc"])
        d = by.setdefault(k, {"stores": 0, "frames": set()})
        d["stores"] += 1
        d["frames"].add(e["frame"])
    allf = sorted({e["frame"] for e in events})
    return {"by_writer": {k: {"stores": v["stores"], "frames": sorted(v["frames"])} for k, v in by.items()},
            "frames_with_stores": allf}


def copy_ranges(events, info):
    """The chip ranges the kernel's copy writer stored into, merged, as ["0xLLLL-0xHHHH"] (inclusive)."""
    offs = sorted(kernel_copy_offsets(events, info))
    out = []
    for o in offs:
        if out and out[-1][1] == o - 1:
            out[-1][1] = o
        else:
            out.append([o, o])
    return ["0x%04X-0x%04X" % (a, b) for a, b in out]


def expect_ranges(S, parts):
    """Expected copy ranges: parts = [(engine, file, live)], plus Aria's lock byte when an Aria slot is copied."""
    offs = set()
    for e, f, live in parts:
        a, n = S.slot(e, f, live)
        offs.update(range(a, a + n))
        if e == 1:
            offs.add(S.aria_lock)
    return copy_ranges([{"offset": o, "pc": "x"} for o in offs], {"__expect__": True})


def window_events(path, f0, f1):
    return [e for e in T.read_trace(path) if f0 <= e["frame"] <= f1]


class Run:
    """One tracer session with the chip carried in and out; ownership judged on the whole trace."""

    def __init__(self, out, S, owners, problems):
        self.out, self.S, self.owners, self.P = out, S, owners, problems

    def __call__(self, tag, img, info, chip, body, keys=None):
        t = T.Tracer(img, os.path.join(self.out, "tmp"))
        ctx = {"tag": tag}
        try:
            t.sram_load(chip)
            if keys:
                t.keys(keys)
            t.cmd("reset")
            t.clear_trace()
            ctx["path"] = os.path.join(self.out, tag + ".csv")
            ctx["t"] = t
            f = body(t, ctx)
            t.save_trace(ctx["path"])
            reads = t.reads()
            final = t.sram()
            t.shot(os.path.join(self.out, tag + "-end.png"))
        finally:
            t.close()
        events = T.read_trace(ctx["path"])
        for name, fn in ctx.get("replays", []):
            f[name] = fn(events)
        own = T.classify(events, T.writers(info), self.S, chip, final, reads)
        self.owners[tag] = {k: own.get(k) for k in ("violations", "first_violations", "by_writer",
                                                    "kernel_rows_differ_from_kernel_writes",
                                                    "bytes_changed_without_a_traced_store", "loads_from_rom", "ok")}
        f["kernel_copy_targets"] = sorted({"0x%04X" % (e["offset"] & ~0xFF) for e in events
                                          if T.writers(info).get(e["pc"]) == "kernel-copy"})[:40]
        if own["ok"]:
            os.remove(ctx["path"])
        else:
            self.P.append("%s: ownership %r" % (tag, own["first_violations"][:3] or own))
        with open(os.path.join(self.out, tag + ".sav"), "wb") as fh:
            fh.write(final)
        return f, final


def snap_chip(t):
    return t.sram()


def kernel_copy_offsets(events, info):
    if info.get("__expect__"):
        return {e["offset"] for e in events}
    w = T.writers(info)
    return {e["offset"] for e in events if w.get(e["pc"]) == "kernel-copy"}


# ---------------------------------------------------------------- aria-checkpoint

def aria_checkpoint():
    out = C.out_dir("aria-checkpoint")
    S = C.savelayout.load()
    owners, P = {}, []
    run = Run(out, S, owners, P)
    img, info = C.build_variant("aria-ck", units="aria", front_end=True, start_arrival="aria:dance-hall-03-23",
                                defines={"AOF_ARIA_TEST_EXIT_TARGET": LOOP_TARGET})
    res = {"boot": info.get("boot"), "start_arrival": info.get("start_arrival")}
    rec03 = AC.arrival_record("dance-hall-03-23")
    room_0323 = AC.image_room(rec03["room"])
    s0, s1 = AS.slot_chip(S, 0), AS.slot_chip(S, 1)

    def body(t, ctx):
        f = {}
        # A: the screen, New on FILE 1
        f["screen_frames"] = F.wait_screen(t)
        F.key(t, "A")
        t.keys("A")
        recs = watch(t, lambda r: r.get("px") == "lit" and r["gs"] == AS.GS_IN_GAME, 200)
        t.keys("none")
        fa, p = judge_path(recs, "A (New)")
        P.extend(p)
        fa["control"] = AS.wait_control(t)
        fa["soma"] = AS.facts(t)
        fa["directory"] = F.directory(t)
        f["A"] = fa
        if fa["tokens"] != ["0x%04X" % START_ID] or not AS.fresh(fa["soma"]) \
                or fa["directory"]["flags"][0] != 1 or fa["directory"]["saves"][0] != 0:
            P.append("A: New did not start a fresh adventure at the start arrival (%r)" % fa)
        # B: death before any save
        t.write(AS.GOLD, 32, 55)
        fb, _ = death_to_play(t, "B (death before a save)", P)
        fb["soma"] = AS.facts(t)
        fb["directory"] = F.directory(t)
        f["B"] = fb
        if fb["tokens"] != ["0x%04X" % START_ID] or not AS.fresh(fb["soma"]) \
                or not AS.placed_as(fb["soma"], "dance-hall-03-23") \
                or fb["directory"]["flags"][0] != 1 or fb["directory"]["committed"][0] != 0:
            P.append("B: a death before the first save did not begin the adventure again (%r)" % fb)
        # C: the statue save
        t.write(AS.GOLD, 32, 31337)
        t.write(AS.HP, 16, 100)
        t.write(AS.EXP, 32, 4321)
        c0 = t.sram()
        e0 = t.frame()
        sv = aria_statue_save(t)
        c1 = t.sram()
        fc = {"save": {"entered": sv["entered"], "control_after": sv["control_after"]}}
        fc["state"] = AS.facts(t)
        ram = AS.save_state(t)
        fc["slot0_vs_ram"] = AS.state_diff(ram, slot_bytes(c1, S, 0), skip_excluded=False)
        fc["slot0_gold"] = gold_in_slot(c1, S, 0)
        fc["slot1_unchanged"] = slot_bytes(c0, S, 1) == slot_bytes(c1, S, 1)
        fc["directory"] = S.parse_directory(c1)[0]
        fc["checkpoint_before"] = S.checkpoint(c0, 0) is not None and S.checkpoint(c0, 0)["flags"]
        ctx["save_window"] = (e0, t.frame(), c0)
        f["C"] = fc
        d = fc["directory"]
        timer_only = all(AS.TIMER <= int(r[:10], 16) and int(r[11:], 16) < AS.TIMER + 4 for r in fc["slot0_vs_ram"])
        if not (sv["entered"] and sv["control_after"] and fc["state"]["hp"] == fc["state"]["max_hp"]
                and fc["slot0_gold"] == 31337 and timer_only
                and fc["slot1_unchanged"] and d["flags"][0] == 7 and d["committed"][0] == 2
                and d["saves"][0] == 1 and d["pending"] == 0 and d["live"][0] == 0):
            P.append("C: the statue save did not make the checkpoint (%r)" % fc)
        ck_saved = S.checkpoint(c1, 0)
        # D: change, a crossing (03-23 door 1 -> the 00-00 arrival)
        aria_room_request(t, 3, 23, 0x60, 0x80)
        fd = {"back_in_0323": t.until(600, C.A_ROOM, 32, "==", room_0323)[0]}
        fd["control"] = AS.wait_control(t, 600)
        t.write(AS.GOLD, 32, 4242)
        t.write(AS.HP, 16, 50)
        d0, cd0 = t.frame(), t.sram()
        fd["handover"] = AS.walk_out(t, LOOP_TARGET)
        fd["resumed"] = AS.wait_resumed(t)
        fd["control_2"] = AS.wait_control(t)
        cd1 = t.sram()
        fd["soma"] = AS.facts(t)
        fd["live_gold"] = gold_in_slot(cd1, S, 1)
        fd["directory"] = S.parse_directory(cd1)[0]
        fd["checkpoint_unchanged"] = S.checkpoint(cd1, 0) == ck_saved
        ctx["cross_window"] = (d0, t.frame(), cd0)
        f["D"] = fd
        if not (fd["back_in_0323"] and fd["control"] and fd["handover"] and fd["control_2"]
                and fd["soma"]["gold"] == 4242 and fd["live_gold"] == 4242 and fd["directory"]["live"][0] == 2
                and fd["checkpoint_unchanged"] and AS.placed_as(fd["soma"], "castle-corridor-00-00")):
            P.append("D: the crossing changed the checkpoint or did not carry Soma (%r)" % fd)
        # E: death after the save -> continue at the statue
        ce0 = t.sram()
        w0 = t.frame()
        fe, _ = death_to_play(t, "E (death after the save)", P)
        ctx["E_window"] = (w0, t.frame())
        ce1 = t.sram()
        fe["soma"] = AS.facts(t)
        fe["directory"] = S.parse_directory(ce1)[0]
        fe["checkpoint_unchanged"] = S.checkpoint(ce1, 0) == ck_saved
        fe["live_equals_committed"] = slot_bytes(ce1, S, 1)[1:] == slot_bytes(ce1, S, 0)[1:]
        fe["slot0_unchanged"] = slot_bytes(ce1, S, 0)[1:] == slot_bytes(ce0, S, 0)[1:]
        f["E"] = fe
        fe["placed"] = fe["soma"]["player_px"] == list(SAVE_ROOM_XY) and fe["soma"]["room"] == "0x%08X" % sv["room"]
        if not (fe["tokens"] == ["0x%04X" % CONTINUE_ID] and fe["soma"]["gold"] == 31337
                and fe["soma"]["hp"] == fe["soma"]["max_hp"] and fe["soma"]["exp"] == 4321 and fe["placed"]
                and fe["soma"]["file_flags"] == "0x10" and fe["soma"]["save_slot"] == 0
                and fe["checkpoint_unchanged"] and fe["live_equals_committed"] and fe["slot0_unchanged"]
                and fe["directory"]["live"][0] == 2):
            P.append("E: a death did not continue from the checkpoint (%r)" % fe)
        # F: soft reset -> the screen; Continue
        t.write(AS.GOLD, 32, 777)
        cf0 = t.sram()
        fr = chord_reset(t)
        up = F.wait_screen(t, 300, title=True)  # m6: the chord still held, the screen must stay on the title
        st = F.state(t)
        t.run(10)
        st2 = F.state(t)
        t.keys("none")
        t.run(4)
        F.pass_title(t)
        rows, _ = F.screen(t)
        cf1 = t.sram()
        ff = {"screen_up_frames": up, "request": st and st["request"], "level_with_keys_held": st2 and st2["level"],
              "rows": rows[4:8], "chip_unchanged": cf0 == cf1}
        t.pixels(os.path.join(out, "F-screen.png"))
        F.key(t, "A")
        ff["options"] = (F.state(t) or {}).get("options")
        w0 = t.frame()
        F.key(t, "A")
        recs = watch(t, lambda r: r.get("px") == "lit" and r["gs"] == AS.GS_IN_GAME, 200)
        ctx["F_window"] = (w0, t.frame())
        fc2, p = judge_path(recs, "F (Continue)")
        P.extend(p)
        ff.update(fc2)
        ff["control"] = AS.wait_control(t)
        if ff["control"] is not None and recs:
            ff["continue_to_control"] = ff["control"] - recs[0]["frame"] + 1
        ff["soma"] = AS.facts(t)
        f["F"] = ff
        if not (up is not None and st and st["request"] == 1 and st2 and st2["level"] == "title"
                and ff["chip_unchanged"] and rows[4].strip() == "> FILE 1" and rows[5].strip() == "SAVED IN THE CASTLE"
                and rows[6].strip() == "SAVES 1" and ff["options"] and ff["options"][0] == "CONTINUE"
                and ff["tokens"] == ["0x%04X" % CONTINUE_ID] and ff["soma"]["gold"] == 31337
                and ff["soma"]["player_px"] == list(SAVE_ROOM_XY)):
            P.append("F: soft reset or Continue failed (%r)" % ff)
        # G: SLEEP suspends (m5 39, the lead's "vanilla's one shot restore"): the question opens, YES writes the
        # file's live copy and the kernel's record, play ends at the kernel's screen, Continue resumes it once,
        # and the Continue after that is the checkpoint again.
        t.write(AS.GOLD, 32, 909)               # a figure of its own: the suspend holds it, the checkpoint does not
        t.run(2)
        cg0 = t.sram()
        q0 = t.read(SLEEP_QUESTION_CURSOR, 16)
        t.press("START", 3, 30)
        for _ in range(4):
            t.press("DOWN", 3, 12)
        t.press("A", 3, 30)
        fg = {"question_cursor": [q0, t.read(SLEEP_QUESTION_CURSOR, 16)],
              "gold before": AS.facts(t).get("gold")}
        t.pixels(os.path.join(out, "G-sleep.png"))
        t.press("LEFT", 3, 20)                  # the hand starts on NO; LEFT moves it to YES
        t.press("A", 3, 40)
        fg["screen_frames"] = F.wait_screen(t, 600)
        rows, _ = F.screen(t)
        fg["rows"] = [r.strip() for r in rows[4:7]]
        d = F.directory(t)
        fg["directory"] = d
        fg["suspended"] = bool(d["flags"][0] & SL.FILE_SUSPEND) and bool(d["flags"][0] & SL.FILE_SU_ARIA)
        fg["chip_changed"] = cg0 != t.sram()
        t.pixels(os.path.join(out, "G-screen.png"))
        F.key(t, "A")                           # the file's actions
        fg["options"] = (F.state(t) or {}).get("options")
        F.key(t, "A")                           # Continue: the suspend, once
        fg["entry"] = F.catch_entry(t, 40)
        fg["control"] = AS.wait_control(t)
        fg["soma"] = AS.facts(t)
        fg["suspend_after"] = bool(F.directory(t)["flags"][0] & SL.FILE_SUSPEND)
        chord_reset(t)                          # and the next Continue is the checkpoint again
        fg["screen_again"] = F.wait_screen(t, 600)
        t.keys("none")                          # chord_reset leaves the chord held; the screen acts on a key going down
        t.run(20)
        fg["state_again"] = F.state(t)
        F.key(t, "A")
        fg["options_again"] = (F.state(t) or {}).get("options")
        F.key(t, "A")
        fg["entry_again"] = F.catch_entry(t, 60)
        fg["control_again"] = AS.wait_control(t)
        fg["soma_again"] = AS.facts(t)
        f["G"] = fg
        if not (fg["question_cursor"][1] == 0x95 and fg["screen_frames"] and fg["chip_changed"]
                and fg["suspended"] and fg["rows"][1] == "SUSPENDED"
                and fg["entry"] == RESUME_ID and fg["control"] and not fg["suspend_after"]
                and fg["soma"]["gold"] == 909 and fg["gold before"] == 909
                and fg["entry_again"] == CONTINUE_ID and fg["control_again"]
                and fg["soma_again"]["gold"] == 31337):
            P.append("G: SLEEP did not suspend, resume once and leave the checkpoint behind it (%r)" % fg)
        # I: the backstop. Every vanilla route to Aria's title (game over, the end of the credits, SLEEP) passes game
        # mode 0 (Konami logo); entering it the way those routes do (the mode byte with stage 0) must reach the
        # kernel's screen, with nothing of Aria's logo or title shown
        ci0 = t.sram()
        t.write(AC.A_STAGE, 8, 0)
        t.write(C.A_GS, 8, 0)
        recs = watch(t, lambda r: t.read(F.KFRONT_RAM) == F.KFRONT_MAGIC, 120)
        t.run(2)
        st = F.state(t)
        fi = {"frames": len(recs), "px": sorted(set(r.get("px") for r in recs[:-1])),
              "konami_stages": sorted(set(r["stage"] for r in recs if r["gs"] == 0)),
              "modes": sorted(set(r["gs"] for r in recs)), "request": st and st["request"],
              "chip_unchanged": ci0 == t.sram()}
        t.pixels(os.path.join(out, "I-screen.png"))
        f["I"] = fi
        if not (st and st["request"] == 2 and fi["px"] == ["black"] and fi["konami_stages"] in ([0], [])
                and set(fi["modes"]) <= {0} and fi["chip_unchanged"]):
            P.append("I: a route to Aria's title did not reach the kernel's screen cleanly (%r)" % fi)
        ctx["windows"] = {"E": ctx.get("E_window"), "F": ctx.get("F_window")}
        return f

    def replays(ctx):
        out_r = []
        e0, e1, c0 = ctx["save_window"]
        out_r.append(("C_replay", lambda ev, a=e0, b=e1, c=c0: same_checkpoint(S, 0)(
            [e for e in ev if a <= e["frame"] <= b], c)))
        out_r.append(("C_cost", lambda ev, a=e0, b=e1: store_frames([e for e in ev if a <= e["frame"] <= b], info)))
        for k in ("E", "F"):
            a, b = ctx[k + "_window"]
            out_r.append((k + "_kernel_copy", lambda ev, a=a, b=b: copy_ranges([e for e in ev if a <= e["frame"] <= b],
                                                                               info)))
        d0, d1, cd0 = ctx["cross_window"]
        out_r.append(("D_replay", lambda ev, a=d0, b=d1, c=cd0: same_checkpoint(S, 0)(
            [e for e in ev if a <= e["frame"] <= b], c)))
        return out_r

    def body_main(t, ctx):
        f = body(t, ctx)
        ctx["replays"] = replays(ctx)
        return f
    f, chip = run("checkpoint", img, info, b"\xff" * T.SRAM_SIZE, body_main)
    res["main"] = f
    cr, dr = f.get("C_replay", {}), f.get("D_replay", {})
    if cr.get("distinct") != 2:
        P.append("C: the save's stores give %r distinct checkpoints, expected the old and the new" % cr.get("distinct"))
    if dr.get("distinct") != 1:
        P.append("D: the crossing's stores change the checkpoint (%r distinct)" % dr.get("distinct"))
    for k in ("C_replay", "D_replay"):
        if k in f:
            f[k].pop("order", None)
    # the kernel's copies land exactly in the slots they copy: none at the save (Aria had no committed copy to back
    # up and Fusion no live copy to roll forward), Aria's live slot 1 and the lock byte at the death and at Continue
    want_restore = expect_ranges(S, [(1, 0, True)])
    if (f.get("C_cost") or {}).get("by_writer", {}).get("kernel-copy"):
        P.append("C: the kernel copied a slot at a save with nothing to back up or roll forward")
    for k in ("E_kernel_copy", "F_kernel_copy"):
        if f.get(k) != want_restore:
            P.append("%s: the kernel's copies went to %r, expected %r" % (k, f.get(k), want_restore))

    # H: the vanilla SLEEP rule (test define): the native-save hook refuses the odd slot itself
    himg, hinfo = C.build_variant("aria-ck-sleep", units="aria", front_end=True, start_arrival="aria:dance-hall-03-23",
                                  defines={"AOF_ARIA_TEST_EXIT_TARGET": LOOP_TARGET, "AOF_ARIA_TEST_SLEEP_REFUSED": 1})

    def body_h(t, ctx):
        h = {"screen": F.wait_screen(t)}
        F.key(t, "A")
        F.key(t, "A")
        h["entry"] = F.catch_entry(t, 40)
        h["control"] = AS.wait_control(t)
        c0 = t.sram()
        q0 = t.read(SLEEP_QUESTION_CURSOR, 16)
        t.press("START", 3, 30)
        for _ in range(4):
            t.press("DOWN", 3, 12)
        t.press("A", 3, 40)
        h["question_cursor"] = [q0, t.read(SLEEP_QUESTION_CURSOR, 16)]
        t.pixels(os.path.join(out, "H-refused.png"))
        modes = set()
        for _ in range(4):
            t.press("A", 3, 30)
            modes.add(t.read(C.A_GS, 8))
        t.press("B", 3, 30)
        t.press("B", 3, 30)
        t.run(60)
        modes.add(t.read(C.A_GS, 8))
        h["modes"] = sorted(modes)
        h["chip_unchanged"] = c0 == t.sram()
        h["control_after"] = AS.wait_control(t, 300)
        return h
    h, _ = run("H-sleep-native-rule", himg, hinfo, chip, body_h)
    res["H"] = h
    if not (h["entry"] == CONTINUE_ID and h["question_cursor"][1] != 0x95 and h["modes"] == [AS.GS_IN_GAME]
            and h["chip_unchanged"] and h["control_after"]):
        P.append("H: with the gate's old rule SLEEP was not refused cleanly (%r)" % h)
    res["ownership"] = owners
    res["problems"] = P
    return not P and info["save_layer"], res


# ---------------------------------------------------------------- aria-checkpoint-linked

def fusion_marks(t, c):
    """Distinctive Samus energy for mark c (the field every Fusion save holds)."""
    from . import fusion_save as FS
    t.write(FS.MAXEN, 16, 99 + 100 * c)
    t.write(FS.ENERGY, 16, 90 + 100 * c)
    return {"energy": 90 + 100 * c, "max_energy": 99 + 100 * c}


def aria_checkpoint_linked(base=None):
    from . import fusion_save as FS
    missing = C.base_missing(base)
    if missing:
        return None, {"skipped": missing}
    name = "aria-checkpoint-linked" + C.base_suffix(base)
    out = C.out_dir(name)
    S = C.savelayout.load()
    owners, P = {}, []
    run = Run(out, S, owners, P)
    img, info = F.image("aria-ck-linked" + C.base_suffix(base), **C.base_opts(base))
    res = {"boot": info.get("boot"), "start_arrival": info.get("start_arrival")}
    room_0323 = AC.image_room(AC.arrival_record("dance-hall-03-23")["room"])
    fc_slot, fl_slot = S.slot(0, 0, False), S.slot(0, 0, True)

    def fslot(chip, live):
        a, n = fl_slot if live else fc_slot
        return chip[a:a + n]

    def to_aria(t):
        t.keys("LEFT")
        met = t.until(600, C.A_GS, 8, "==", AS.GS_IN_GAME)[0]
        t.keys("none")
        return met and AS.wait_control(t)

    def to_fusion(t):
        AS.wait_control(t, 300)
        t.keys("RIGHT")
        met = t.until(600, F.F_MODE, 16, "==", 1)[0]
        arr = FS.wait_arrival(t, FS.TUBE[0], FS.TUBE[1]) if met else None
        t.keys("none")
        t.run(60)
        return arr

    def body(t, ctx):
        f = {"screen": F.wait_screen(t)}
        F.key(t, "A")
        t.keys("A")
        f["entry"] = F.catch_entry(t, 40)
        t.keys("none")
        t.until(300, F.F_MODE, 16, "==", 1)
        t.run(60)
        f["samus_in_tube"] = F.fusion_in_room(t)
        # a death in the castle before the first save: the adventure begins again at its start (Samus in the tube)
        f["to_castle_0"] = to_aria(t)
        f0 = t.frame()
        die(t)
        recs = watch(t, lambda r: r["token"] is not None, 600,
                     px_from=lambda r: r["gs"] != AS.GS_IN_GAME or r["token"] is not None)
        f["death_before_save"] = {"token": recs[-1]["token"] if recs else None, "frames": len(recs),
                                  "game_over_stages": sorted(set(r["stage"] for r in recs if r["gs"] == GS_GAME_OVER)),
                                  "px_after_fade": sorted(set(r["px"] for r in recs if "px" in r))}
        f["death_before_save"]["samus_back"] = FS.wait_arrival(t, FS.TUBE[0], FS.TUBE[1]) is not None
        t.run(60)
        f["death_before_save"]["samus_energy"] = FS.sample(t)["energy"]
        f["death_before_save"]["directory"] = S.parse_directory(t.sram())[0]
        f["mark1"] = fusion_marks(t, 1)
        t.run(2)
        f["to_castle_1"] = to_aria(t)
        c_before_save = t.sram()
        f["dir_before_save"] = S.parse_directory(c_before_save)[0]
        w0 = t.frame()
        sv = aria_statue_save(t)
        c1 = t.sram()
        ctx["replays"] = [("save_replay", lambda ev, a=w0, b=t.frame(), c=c_before_save: same_checkpoint(S, 0)(
                              [e for e in ev if a <= e["frame"] <= b], c)),
                          ("save_cost", lambda ev, a=w0, b=t.frame(): store_frames(
                              [e for e in ev if a <= e["frame"] <= b], info)),
                          ("save_kernel_copy", lambda ev, a=w0, b=t.frame(): copy_ranges(
                              [e for e in ev if a <= e["frame"] <= b], info))]
        f["save"] = {"entered": sv["entered"], "control_after": sv["control_after"]}
        f["dir_after_save"] = S.parse_directory(c1)[0]
        f["fusion_committed_is_live"] = fslot(c1, False) == fslot(c_before_save, True)
        f["fusion_live_untouched"] = fslot(c1, True) == fslot(c_before_save, True)
        ck = S.checkpoint(c1, 0)
        # Soma -> Samus (later state) -> Soma: the checkpoint does not change at a crossing
        aria_room_request(t, 3, 23, 0x60, 0x80)
        t.until(600, C.A_ROOM, 32, "==", room_0323)
        f["to_station"] = to_fusion(t) is not None
        f["samus_after_save"] = FS.sample(t)["energy"]
        f["mark2"] = fusion_marks(t, 2)
        t.run(2)
        f["to_castle_2"] = to_aria(t)
        c2 = t.sram()
        f["checkpoint_unchanged_by_crossings"] = S.checkpoint(c2, 0) == ck
        f["fusion_live_is_mark2"] = fslot(c2, True) != fslot(c1, False)
        # death in the castle
        w0 = t.frame()
        fdth, _ = death_to_play(t, "linked death", P)
        ctx["replays"].append(("death_kernel_copy", lambda ev, a=w0, b=t.frame(): copy_ranges(
            [e for e in ev if a <= e["frame"] <= b], info)))
        f["death"] = fdth
        c3 = t.sram()
        f["dir_after_death"] = S.parse_directory(c3)[0]
        f["fusion_live_reset_to_checkpoint"] = fslot(c3, True) == fslot(c1, False)
        f["soma_after_death"] = AS.facts(t)
        f["checkpoint_unchanged_by_death"] = S.checkpoint(c3, 0) == ck
        # Soma -> Samus: the checkpoint's Samus
        aria_room_request(t, 3, 23, 0x60, 0x80)
        t.until(600, C.A_ROOM, 32, "==", room_0323)
        f["to_station_2"] = to_fusion(t) is not None
        f["samus_energy_after_death"] = FS.sample(t)["energy"]
        f["checkpoint_end_unchanged"] = S.checkpoint(t.sram(), 0) == ck
        # Fusion's own soft reset is the Fusion track's; Aria's soft reset in this image, with the whole chord still
        # held for half a second at the screen (yesterday's review: START held could reach a title)
        to_aria(t)
        c0 = t.sram()
        chord_reset(t)
        up = F.wait_screen(t, 300, title=True)  # m6: with the chord held the screen must stay on the title
        st = F.state(t)
        t.run(30)
        st2 = F.state(t)
        f["soft_reset"] = {"screen_up": up, "request": st and st["request"], "level_held": st2 and st2["level"],
                           "frames_shown_held": st2 and st2["frames"], "aria_mode": t.read(C.A_GS, 8),
                           "fusion_mode": t.read(F.F_MODE, 16), "token": C.read_token(t)[1],
                           "chip_unchanged": c0 == t.sram()}
        t.keys("none")
        t.run(5)
        return f
    f, _ = run("linked", img, info, b"\xff" * T.SRAM_SIZE, body)
    res["session"] = f
    d = f.get("dir_after_save") or {}
    db = f.get("death_before_save") or {}
    sr = f.get("soft_reset") or {}
    ok = (f.get("entry") == F.START and f.get("samus_in_tube") and f.get("to_castle_0")
          and db.get("token") == F.START and db.get("game_over_stages") in ([0], []) and db.get("px_after_fade") == [
              "black"] and db.get("samus_back") and db.get("samus_energy") == 99
          and (db.get("directory") or {}).get("flags", [0])[0] == 1
          and sr.get("screen_up") is not None and sr.get("request") == 1 and sr.get("level_held") == "title"
          and sr.get("chip_unchanged") and f.get("to_castle_1")
          and f["save"]["entered"] and f["save"]["control_after"]
          and d.get("flags", [0])[0] == 7 and d.get("committed", [0])[0] == 3 and d.get("saves", [0])[0] == 1
          and f["fusion_committed_is_live"] and f["fusion_live_untouched"]
          and f.get("to_station") and f.get("samus_after_save") == f["mark1"]["energy"]
          and f.get("to_castle_2") and f["checkpoint_unchanged_by_crossings"] and f["fusion_live_is_mark2"]
          and f["death"].get("tokens") == ["0x%04X" % CONTINUE_ID] and f["fusion_live_reset_to_checkpoint"]
          and f["checkpoint_unchanged_by_death"] and f["soma_after_death"]["player_px"] == list(SAVE_ROOM_XY)
          and f.get("to_station_2") and f.get("samus_energy_after_death") == f["mark1"]["energy"]
          and f["checkpoint_end_unchanged"])
    if not ok:
        P.append("linked: the checkpoint did not hold both heroes (see session)")
    if (f.get("save_replay") or {}).get("distinct") != 2:
        P.append("linked: the save's stores give %r distinct checkpoints, expected the old and the new"
                 % (f.get("save_replay") or {}).get("distinct"))
    (f.get("save_replay") or {}).pop("order", None)
    if f.get("save_kernel_copy") != expect_ranges(S, [(0, 0, False)]):
        P.append("linked: the save's kernel copies went to %r, expected Fusion's committed slot only"
                 % f.get("save_kernel_copy"))
    if f.get("death_kernel_copy") != expect_ranges(S, [(0, 0, True), (1, 0, True)]):
        P.append("linked: the death's kernel copies went to %r, expected both live slots" % f.get("death_kernel_copy"))
    res["ownership"] = owners
    res["problems"] = P
    return not P and info["save_layer"], res


CHECKS = {"aria-checkpoint": aria_checkpoint, "aria-checkpoint-linked": aria_checkpoint_linked,
          "aria-checkpoint-linked-mars": lambda: aria_checkpoint_linked("mars")}
