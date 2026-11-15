"""Every path through the kernel's new/continue screen, the reset entry and a death before the first save
(docs/design/m1-front-end.md, "The screen" and "Entry kinds").

frontend-menu  One tracer session on the front-end image with the test unit front-probe (src/kernel/testhooks/
               front-probe), which runs kernel_reset_entry ("soft reset") and kernel_restore_entry ("death") from
               inside an engine when the check asks, in place of the engine hooks the engine tracks will add. Blank
               chip (all 0x00). In order:
                 1. the screen (past the title): DOWN puts the cursor on FILE 2, UP back on FILE 1; B at the top
                    level goes back to the title and START comes back to FILE 1 (m6); A on an empty file offers NEW
                    only; B goes back.
                 2. New on FILE 2: the hand-over carries the start arrival (0x0001), the directory says file 2 is
                    active and holds an adventure with no checkpoint, Samus is in play in room 49.
                 3. Death before the first save (restore entry): the adventure begins again at the start arrival;
                    the directory still says "file 2, an adventure, no checkpoint"; Samus is in play again.
                 4. Soft reset (reset entry) in play, with A held through it: every frame from the reset to the screen
                    is black (apart from Samus's last frame); the screen opens on the title and the held A does
                    nothing there (m6); released, START shows FILE 2 NOT SAVED YET with the cursor on it; then A
                    offers CONTINUE, NEW, ERASE.
                 5. Continue without a checkpoint: begins again at the start arrival, nothing else changes.
                 6. Reset; New on FILE 2 (which holds an adventure) asks first, with the cursor on NO; B goes back to
                    the actions; A on NO goes back too; the d-pad held moves the cursor with repeat (from CONTINUE to
                    ERASE after about 26 frames).
                 7. Erase asks first (NO first); RIGHT moves to YES, LEFT back, RIGHT again; A erases: the screen is
                    back at the files with FILE 2 EMPTY and a note, and the directory says file 2 is empty.
                 8. New on FILE 1 (UP, A, A): file 1 becomes the active adventure.
               Every store of the session passes the ownership rules and every chip load runs from RAM.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import os

from . import _common as C
from . import frontend_common as F

import sram_trace as T  # noqa: E402


def frontend_menu():
    out = C.out_dir("frontend-menu")
    img, info = F.image("front-probe", probe=True)
    W = T.writers(info)
    res, problems, steps = {}, [], {}

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    def in_play(tag, maxf=240):
        met, _ = t.until(maxf, F.F_MODE, 16, "==", 1)
        t.run(30)
        ok = met and F.fusion_in_room(t)
        want(ok, "%s: Samus is not in play in room 49", tag)
        return ok

    def launch_and_catch(tag):
        aid = F.catch_entry(t, 40)
        steps[tag + "_entry"] = None if aid is None else "0x%04X" % aid
        return aid

    def st():
        """The screen's state, or an empty one when the screen is not running (a step launched an engine)."""
        return F.state(t) or {"level": None, "file": None, "cursor": None, "confirm": None, "options": []}

    t = F.tracer(img, out)
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        t.clear_trace()
        F.wait_screen(t)
        # 1. moving around
        F.key(t, "DOWN")
        s = st()
        want(s["file"] == 1 and s["level"] == "files", "1: DOWN did not move to FILE 2: %r", s)
        F.key(t, "UP")
        s = st()
        want(s["file"] == 0 and s["level"] == "files", "1: UP at the top level: %r", s)
        F.key(t, "B")                       # m6: back to the title, and START comes back
        s = st()
        want(s["level"] == "title", "1: B at the top level did not go back to the title: %r", s)
        F.key(t, "START")
        s = st()
        want(s["file"] == 0 and s["level"] == "files", "1: START on the title did not come back to FILE 1: %r", s)
        F.key(t, "A")
        s = st()
        want(s["level"] == "actions" and s["options"] == ["NEW"], "1: an empty file offers %r", s["options"])
        F.key(t, "B")
        s = st()
        want(s["level"] == "files", "1: B did not go back")
        steps["1"] = s
        # 2. New on FILE 2
        F.key(t, "DOWN")
        F.key(t, "A")
        t.keys("A")
        aid = launch_and_catch("2")
        t.keys("none")
        want(aid == F.START, "2: New handed over to %r", aid)
        in_play("2")
        d = steps["2_directory"] = F.directory(t)
        want(d and d["active"] == 1 and d["flags"] == [0, 1] and d["committed"] == [0, 0] and d["saves"] == [0, 0],
             "2: directory %r", d)
        # 3. death before the first save
        ok, box = F.probe(t, F.CMD_DEATH, maxf=5)
        aid = launch_and_catch("3")
        want(aid == F.START, "3: a death before the first save entered %r, not the start arrival", aid)
        in_play("3")
        d = steps["3_directory"] = F.directory(t)
        want(d and d["active"] == 1 and d["flags"] == [0, 1] and d["committed"] == [0, 0] and d["live"] == [0, 0],
             "3: directory %r", d)
        # 4. soft reset with A held through it
        t.keys("A")
        t.write(F.BOX, 8, F.CMD_RESET)
        frames = []
        for i in range(30):
            t.run(1)
            cls = F.frame_class(t.pixels())[0]
            up = t.read(F.KFRONT_RAM + 0x0F, 8)
            frames.append("screen" if up else cls)
            if up:
                break
        steps["4_frames"] = frames
        lit = [i for i, c in enumerate(frames) if c == "lit"]
        want(frames and frames[-1] == "screen", "4: the screen did not come up after the reset: %r", frames)
        want(not lit or lit == [0], "4: lit frames other than Samus's last one before the screen: %r", frames)
        t.run(10)
        s = st()
        want(s["level"] == "title" and s["file"] == 1, "4: with A held, the screen is at %r on file %r",
             s["level"], s["file"])
        t.keys("none")
        t.run(2)
        want(F.pass_title(t), "4: START did not go on from the title")
        rows, _ = F.screen(t)
        t.pixels(os.path.join(out, "after-reset.png"))
        steps["4_rows"] = rows
        want(rows[8].strip() == "> FILE 2" and rows[9].strip() == "NOT SAVED YET" and rows[5].strip() == "EMPTY",
             "4: the screen says %r", rows[4:11])
        F.key(t, "A")
        s = st()
        want(s["options"] == ["CONTINUE", "NEW", "ERASE"] and s["cursor"] == 0, "4: a file with an adventure offers %r",
             s["options"])
        t.pixels(os.path.join(out, "actions.png"))
        # 5. Continue without a checkpoint
        seq = F.directory(t)["seq"]
        t.keys("A")
        aid = launch_and_catch("5")
        t.keys("none")
        want(aid == F.START, "5: Continue without a checkpoint entered %r", aid)
        in_play("5")
        d = steps["5_directory"] = F.directory(t)
        want(d and d["active"] == 1 and d["flags"] == [0, 1] and d["committed"] == [0, 0] and d["seq"] > seq,
             "5: directory %r", d)
        # 6. New over an adventure asks first; B and NO go back; the d-pad repeats
        F.probe(t, F.CMD_RESET, maxf=3)
        F.wait_screen(t)
        F.key(t, "A")
        F.key(t, "DOWN")
        F.key(t, "A")
        s = st()
        rows, _ = F.screen(t)
        t.pixels(os.path.join(out, "confirm-new.png"))
        want(s["level"] == "confirm" and s["confirm"] == 2 and s["cursor"] == 0,
             "6: New over an adventure did not ask (cursor on NO): %r", s)
        want(rows[13].strip() == "NEW ADVENTURE IN FILE 2?", "6: the question reads %r", rows[13])
        F.key(t, "B")
        s = st()
        want(s["level"] == "actions" and s["cursor"] == 1, "6: B from the question: %r", s)
        F.key(t, "A")
        F.key(t, "A")                       # NO
        s = st()
        want(s["level"] == "actions" and s["cursor"] == 1, "6: NO from the question: %r", s)
        F.key(t, "UP")
        t.keys("DOWN")
        t.run(1)
        c1 = st()["cursor"]
        t.run(30)
        c2 = st()["cursor"]
        t.keys("none")
        t.run(2)
        steps["6_repeat"] = [c1, c2]
        want(c1 == 1 and c2 == 2, "6: holding DOWN moved the cursor %r (expected 1 at once, 2 by repeat)", [c1, c2])
        d6 = F.directory(t)
        want(d6["flags"] == [0, 1], "6: answering NO changed the directory: %r", d6)
        # 7. Erase: asks, NO first; YES erases
        F.key(t, "A")
        s = st()
        rows, _ = F.screen(t)
        t.pixels(os.path.join(out, "confirm-erase.png"))
        want(s["level"] == "confirm" and s["confirm"] == 3 and s["cursor"] == 0, "7: Erase did not ask: %r", s)
        want(rows[13].strip() == "ERASE FILE 2?", "7: the question reads %r", rows[13])
        F.key(t, "RIGHT")
        F.key(t, "LEFT")
        c = st()["cursor"]
        F.key(t, "RIGHT")
        want(c == 0 and st()["cursor"] == 1, "7: LEFT/RIGHT do not move between NO and YES")
        F.key(t, "A")
        s = st()
        rows, _ = F.screen(t)
        t.pixels(os.path.join(out, "erased.png"))
        d = steps["7_directory"] = F.directory(t)
        want(s["level"] == "files" and rows[9].strip() == "EMPTY" and rows[12].strip() == "FILE 2 ERASED",
             "7: after Erase the screen says %r", rows[4:13])
        want(d and d["flags"] == [0, 0] and d["committed"] == [0, 0] and d["live"] == [0, 0], "7: directory %r", d)
        # 8. New on FILE 1
        F.key(t, "UP")
        F.key(t, "A")
        t.keys("A")
        aid = launch_and_catch("8")
        t.keys("none")
        want(aid == F.START, "8: New on file 1 entered %r", aid)
        in_play("8")
        d = steps["8_directory"] = F.directory(t)
        want(d and d["active"] == 0 and d["flags"] == [1, 0], "8: directory %r", d)
        trace = os.path.join(out, "trace.csv")
        t.save_trace(trace)
        reads = t.reads()
    finally:
        t.close()
    own = T.classify(T.read_trace(trace), W, F.S, reads=reads)
    res["ownership"] = {k: own[k] for k in ("stores", "violations", "by_writer", "first_violations", "ok")}
    want(own["ok"], "ownership: %r", own["first_violations"][:3])
    res["steps"] = steps
    res["problems"] = problems
    return not problems, res


CHECKS = {"frontend-menu": frontend_menu}
