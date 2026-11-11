"""Checkpoints: commit at a save point, restore at a death or Continue, and power cuts in the middle of either
(docs/design/m1-front-end.md, "The checkpoint model" and "Proofs").

save-checkpoint  One tracer session on the front-end image with the test unit front-probe (src/kernel/testhooks/
                 front-probe), which plays the part of the engine hooks the engine tracks will add: a save point is
                 the engine's own save code writing its committed copy between kernel_save_commit_begin and
                 kernel_save_commit; a death is kernel_restore_entry. Blank chip. In order (file 1):
                   A  New on FILE 1; Samus in the tube room. SAVE in Fusion: the first checkpoint, made in Fusion,
                      with Fusion's committed copy only (Aria has no live copy yet).
                   B  LEFT into the tube: the crossing, Soma fresh in 03-23 (Fusion's live copy written). SAVE in
                      Aria: the kernel makes Fusion's committed copy equal to Fusion's live copy (the roll-forward
                      journal); checkpoint 2, made in Aria, both committed. Fusion's committed slot must now equal
                      its live slot byte for byte.
                   C  DEATH in Aria: every live copy := its committed copy (Aria's with its lock protocol), then the
                      hand-over continues Aria (entry 0x8000 | 0x7FFE). Both live slots must equal the committed
                      slots byte for byte (Aria: the first byte as Aria's own load-then-save leaves it) and the
                      committed slots must be unchanged since B: commit then restore brings back exactly the
                      committed bytes.
                      ACCEPT in Aria: Aria's own SaveData_LoadSlotFromSram loads both slots.
                   D  HANDOVER into Fusion's arrival 1 (the tube room): Samus resumes from her (restored) live copy;
                      ACCEPT in Fusion: Fusion's own test (unk_7fdb0) passes both slots. SAVE in Fusion with a backup:
                      begin copies Fusion's committed copy into its live slot (the roll-back journal), Fusion writes
                      its committed copy, the kernel makes Aria's committed copy from Aria's live copy; checkpoint 3,
                      made in Fusion.
                   E  Power cycle: the screen shows FILE 1 SAVED AT A STATION, SAVES 3; Continue restores and
                      continues Fusion (entry 0x7FFE).
                   F  (Fusion's entry hook does not know 0x7FFE yet, so play resumes through arrival 1, from the
                      restored live copy.) LEFT into the castle, SAVE in Aria with a backup: begin copies Aria's
                      committed slot 0 (whose first byte is Aria's lock byte) into its live slot 1, Aria writes slot
                      0, the kernel rolls Fusion's live copy forward; checkpoint 4, made in Aria.
                   G  The second file (kernel file 1: Fusion 0x2600/0x3800, Aria slots 2 and 3, lock bits 2 and 3).
                      Power cycle, DOWN, A, A: New on FILE 2. G1 SAVE in Fusion; LEFT; G2 SAVE in Aria (Fusion rolled
                      forward). G2x: a save point that begins and never ends (SAVE with [1] = 1, a hook breaking the
                      contract), then RIGHT back to the station: the exit's kernel_save_clear_live must roll the open
                      commit back before Aria's exit overwrites the backup, so file 2 keeps checkpoint 2. G3 DEATH (in
                      Fusion): the restore continues Aria (0xFFFE) with file 2's copies; Aria loads slots 2 and 3.
                      FILE 1's checkpoint must be unchanged from F to the end of G (Fusion's start-ups included).
                   H  Aria's own soft reset (A+B+SELECT, then START; BIOS SoftReset) from Aria's title: the screen
                      (request "power-on"), FILE 2 under the cursor, the held A ignored, no store.
                 Proofs over the trace:
                   - ownership: every store from a known writer into its own rows; "kernel-copy" stores only into the
                     slot each step copies into (and Aria's lock byte); every chip load from RAM;
                   - torn writes: for each window A-G3, the chip is rebuilt store by store from the chip before it;
                     after every store, the checkpoint a power-on would find (savelayout.checkpoint: the record after
                     the kernel's recovery, and the bytes of every committed copy it names) must be the one before
                     the window or the one after it, never anything else, the other file's checkpoint must not
                     change, and the directory must always parse;
                   - real power cuts: four chips from that replay (window D, in the middle of Fusion's own write and
                     in the middle of the kernel's copy of Aria's slot; window F, in the middle of Aria's own write of
                     slot 0 and of the kernel's copy of Fusion's slot) are loaded into the emulator and powered on:
                     the kernel's recovery must leave exactly the chip the Python model predicts, and the screen must
                     show the checkpoint before (roll-back) or after (roll-forward).
save-checkpoint-mars  The same on the image built on MARS's base patch (docs/design/m1-mars-base.md); skipped, not
                 failed, without the local MARS patch.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import frontend_common as F

import sram_trace as T  # noqa: E402

FILE = 0


def slot(chip, engine, live, f=FILE):
    a, n = F.S.slot(engine, f, live)
    return bytes(chip[a:a + n])


def aria_copy_ok(src, dst, dst_is_slot0):
    """dst is what the kernel's copy of src must leave: the same bytes, with the first byte as Aria's own
    load-then-save leaves it (slot 0's first byte is the lock byte: its own lock bit ends clear)."""
    first = src[0] & 0xFE if dst_is_slot0 else src[0]
    return dst[1:] == src[1:] and dst[0] == first


def replay(events, chip0):
    """The chip after each store (a generator of (index, chip)); the chip is a bytearray changed in place."""
    chip = bytearray(chip0)
    for i, e in enumerate(events):
        if e["width"] == 8:
            chip[e["offset"]] = e["value"]
        yield i, chip


def torn_check(events, chip0, chip1, f=FILE):
    """Replay a window's stores over chip0: after every store, the checkpoint of file f a power-on would find must be
    the one of chip0 or of chip1, the other file's checkpoint must be the one of chip0 (a window never changes the
    other file), and the directory must parse. Returns a summary."""
    old, new = F.S.checkpoint(chip0, f), F.S.checkpoint(chip1, f)
    other = F.S.checkpoint(chip0, 1 - f)
    bad, kinds, last = [], {"old": 0, "new": 0}, None
    for i, chip in replay(events, chip0):
        if F.S.parse_directory(chip)[0] is None and F.S.parse_directory(chip0)[0] is not None:
            bad.append((i, "no valid directory"))
            continue
        v = F.S.checkpoint(chip, f)
        if v == old:
            kinds["old"] += 1
        elif v == new:
            kinds["new"] += 1
        else:
            bad.append((i, "a checkpoint that is neither the old nor the new one"))
        if F.S.checkpoint(chip, 1 - f) != other:
            bad.append((i, "the other file's checkpoint changed"))
        last = chip
    consistent = last is None or bytes(last) == bytes(chip1)
    return {"stores": len(events), "after_store_is_old": kinds["old"], "after_store_is_new": kinds["new"],
            "bad": len(bad), "first_bad": bad[:5], "replay_ends_at_the_real_chip": consistent,
            "old_differs_from_new": old != new}


def copy_offsets(events, W):
    return sorted({e["offset"] for e in events if W.get(e["pc"]) == "kernel-copy"})


def span(offs):
    return ["0x%04X" % offs[0], "0x%04X" % offs[-1], len(offs)] if offs else None


def save_checkpoint(base=None):
    name = "save-checkpoint" + C.base_suffix(base)
    missing = C.base_missing(base)
    if missing:
        return None, {"skipped": missing}
    out = C.out_dir(name)
    img, info = F.image("front-probe" + C.base_suffix(base), probe=True, **C.base_opts(base))
    W = T.writers(info)
    S = F.S
    res, problems, win = {}, [], {}
    marks = []                       # (window name, first event, last event + 1, chip before, chip after)

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    tracefile = os.path.join(out, "trace.csv")

    def n_events():
        n = t.save_trace(tracefile)
        return n

    def window(name, fn):
        """Run fn() (which makes the kernel act) and record the window's events and chips."""
        c0, e0 = t.sram(), n_events()
        r = fn()
        c1, e1 = t.sram(), n_events()
        marks.append((name, e0, e1, c0, c1))
        return r, c0, c1

    t = F.tracer(img, out)
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        t.clear_trace()
        F.wait_screen(t)
        F.key(t, "A")
        t.keys("A")
        aid = F.catch_entry(t, 40)
        t.keys("none")
        want(aid == F.START, "A: New entered %r", aid)
        t.until(240, F.F_MODE, 16, "==", 1)
        t.run(40)
        want(F.fusion_in_room(t), "A: Samus not in play in room 49")
        # A. first checkpoint, in Fusion
        (ok, box), c0, c1 = window("A", lambda: F.probe(t, F.CMD_SAVE))
        d = win["A"] = {"probe": box[4:6], "directory": S.parse_directory(c1)[0]}
        want(ok and box[4] == 1, "A: the save did not commit: %r", box)
        want(d["directory"]["flags"][0] == 3 and d["directory"]["committed"][0] == 1 and d["directory"]["saves"][0] == 1,
             "A: directory %r", d["directory"])
        # B. cross into the castle, save there
        t.keys("LEFT")
        met, _ = t.until(600, F.A_GS, 8, "==", 4)
        t.keys("none")
        t.run(60)
        want(met, "B: no arrival in the castle")
        dB = S.parse_directory(t.sram())[0]
        want(dB["live"][0] == 1, "B: Fusion's live copy is not flagged after the crossing: %r", dB)
        (ok, box), c0, c1 = window("B", lambda: F.probe(t, F.CMD_SAVE))
        d = win["B"] = {"probe": box[4:6], "directory": S.parse_directory(c1)[0]}
        want(ok and box[4] == 1, "B: the save did not commit: %r", box)
        want(d["directory"]["flags"][0] == 7 and d["directory"]["committed"][0] == 3 and d["directory"]["saves"][0] == 2
             and d["directory"]["pending"] == 0, "B: directory %r", d["directory"])
        want(slot(c1, 0, False) == slot(c1, 0, True), "B: Fusion's committed copy is not its live copy")
        want(slot(c1, 0, True) == slot(c0, 0, True), "B: the commit changed Fusion's live copy")
        committed_B = {"fusion": slot(c1, 0, False), "aria": slot(c1, 1, False)}
        # C. death in the castle
        t.write(F.BOX, 8, F.CMD_DEATH)
        c0, e0 = t.sram(), n_events()
        aid = F.catch_entry(t, 40)
        c1, e1 = t.sram(), n_events()
        marks.append(("C", e0, e1, c0, c1))
        d = win["C"] = {"entry": None if aid is None else "0x%04X" % aid, "directory": S.parse_directory(c1)[0]}
        want(aid == 0x8000 | F.LOCAL_CONTINUE, "C: the death continued %r, expected Aria 0xFFFE", aid)
        want(d["directory"]["live"][0] == 3 and d["directory"]["committed"][0] == 3, "C: directory %r", d["directory"])
        want(slot(c1, 0, True) == committed_B["fusion"], "C: Fusion's live copy is not the committed copy")
        want(aria_copy_ok(slot(c0, 1, False), slot(c1, 1, True), False), "C: Aria's live copy is not the committed copy")
        want(slot(c1, 0, False) == committed_B["fusion"] and slot(c1, 1, False)[1:] == committed_B["aria"][1:]
             and slot(c1, 1, False)[0] & 0xF1 == committed_B["aria"][0] & 0xF1,
             "C: the restore changed a committed copy")
        want(c1[S.aria_lock] & 0x0F == c0[S.aria_lock] & 0x0D, "C: Aria's lock bit of slot 1 not left clear")
        met, _ = t.until(300, C.A_FRAME, 32, ">=", 30)
        ok, box = F.probe(t, F.CMD_ACCEPT)
        win["C"]["aria_accepts"] = box[4:6]
        want(ok and box[4] == 1 and box[5] == 1, "C: Aria does not load its committed and live slots: %r", box[4:6])
        # D. into Fusion, accept, save with a backup
        ok, box = F.probe(t, F.CMD_HANDOVER, 0x01, 0x00)
        t.until(300, F.F_MODE, 16, "==", 1)
        t.run(40)
        want(F.fusion_in_room(t), "D: Samus is not in play in the tube room")
        ok, box = F.probe(t, F.CMD_ACCEPT)
        win["D_fusion_accepts"] = box[4:6]
        want(ok and box[4] == 0 and box[5] == 0, "D: Fusion's own test fails a slot: %r", box[4:6])
        (ok, box), c0, c1 = window("D", lambda: F.probe(t, F.CMD_SAVE))
        d = win["D"] = {"probe": box[4:6], "directory": S.parse_directory(c1)[0]}
        want(ok and box[4] == 1, "D: the save did not commit: %r", box)
        want(d["directory"]["flags"][0] == 3 and d["directory"]["committed"][0] == 3 and d["directory"]["saves"][0] == 3,
             "D: directory %r", d["directory"])
        want(slot(c1, 0, True) == slot(c0, 0, False), "D: begin did not back up Fusion's committed copy")
        want(aria_copy_ok(slot(c0, 1, True), slot(c1, 1, False), True), "D: Aria's committed copy is not its live copy")
        # E. power cycle, the screen, Continue
        t.cmd("reset")
        F.wait_screen(t)
        rows, _ = F.screen(t)
        t.pixels(os.path.join(out, "screen-saved.png"))
        win["E_rows"] = rows[4:11]
        want(rows[4].strip() == "> FILE 1" and rows[5].strip() == "SAVED AT A STATION" and rows[6].strip() == "SAVES 3",
             "E: the screen says %r", rows[4:11])
        F.key(t, "A")
        t.keys("A")
        c0, e0 = t.sram(), n_events()
        aid = F.catch_entry(t, 40)
        t.keys("none")
        c1, e1 = t.sram(), n_events()
        marks.append(("E", e0, e1, c0, c1))
        win["E_entry"] = None if aid is None else "0x%04X" % aid
        want(aid == F.LOCAL_CONTINUE, "E: Continue entered %r, expected Fusion 0x7FFE", aid)
        want(slot(c1, 0, True) == slot(c1, 0, False), "E: Fusion's live copy is not the committed copy")
        want(aria_copy_ok(slot(c1, 1, False), slot(c1, 1, True), False), "E: Aria's live copy is not the committed copy")
        # Today's Fusion entry hook does not know the continue entry yet (it runs Fusion's title), so play resumes
        # through the tube room's arrival, from the live copy the restore made (as in D)
        t.run(30)
        ok, box = F.probe(t, F.CMD_HANDOVER, 0x01, 0x00)
        t.until(300, F.F_MODE, 16, "==", 1)
        t.run(40)
        want(F.fusion_in_room(t), "F: Samus is not in play in the tube room")
        # F. cross into the castle, save there again: Aria now has a committed copy to back up (the roll-back
        # journal of Aria's slot 0, whose first byte is Aria's lock byte), and Fusion's live copy is rolled forward
        t.keys("LEFT")
        met, _ = t.until(600, F.A_GS, 8, "==", 4)
        t.keys("none")
        t.run(60)
        want(met, "F: no arrival in the castle")
        (ok, box), c0, c1 = window("F", lambda: F.probe(t, F.CMD_SAVE))
        d = win["F"] = {"probe": box[4:6], "directory": S.parse_directory(c1)[0]}
        want(ok and box[4] == 1, "F: the save did not commit: %r", box)
        want(d["directory"]["flags"][0] == 7 and d["directory"]["committed"][0] == 3 and d["directory"]["saves"][0] == 4
             and d["directory"]["pending"] == 0, "F: directory %r", d["directory"])
        want(aria_copy_ok(slot(c0, 1, False), slot(c1, 1, True), False), "F: begin did not back up Aria's committed copy")
        want(slot(c1, 0, False) == slot(c1, 0, True), "F: Fusion's committed copy is not its live copy")
        file1_after_F = S.checkpoint(c1, 0)
        # G. the second file: New on FILE 2, a save in Fusion, a crossing, a save in Aria, an open commit and the
        # crossing back (G2x), a death in Fusion that continues Aria. Every copy goes to
        # file 2's slots (Fusion 0x2600/0x3800, Aria slots 2 and 3 with lock bits 2 and 3); file 1's checkpoint must
        # not change at any store (torn_check)
        t.cmd("reset")
        F.wait_screen(t)
        F.key(t, "DOWN")
        F.key(t, "A")
        F.key(t, "A")
        aid = F.catch_entry(t, 40)
        want(aid == F.START, "G: New on FILE 2 entered %r", aid)
        t.until(300, F.F_MODE, 16, "==", 1)
        t.run(40)
        want(F.fusion_in_room(t), "G: Samus not in play after New on FILE 2")
        (ok, box), c0, c1 = window("G1", lambda: F.probe(t, F.CMD_SAVE))
        d = win["G1"] = {"probe": box[4:6], "directory": S.parse_directory(c1)[0]}
        want(ok and box[4] == 1, "G1: the save did not commit: %r", box)
        want(d["directory"]["active"] == 1 and d["directory"]["flags"][1] == 3 and d["directory"]["committed"][1] == 1
             and d["directory"]["saves"][1] == 1 and d["directory"]["flags"][0] == 7
             and d["directory"]["saves"][0] == 4, "G1: directory %r", d["directory"])
        t.keys("LEFT")
        met, _ = t.until(600, F.A_GS, 8, "==", 4)
        t.keys("none")
        t.run(60)
        want(met, "G2: no arrival in the castle")
        (ok, box), c0, c1 = window("G2", lambda: F.probe(t, F.CMD_SAVE))
        d = win["G2"] = {"probe": box[4:6], "directory": S.parse_directory(c1)[0]}
        want(ok and box[4] == 1, "G2: the save did not commit: %r", box)
        want(d["directory"]["flags"][1] == 7 and d["directory"]["committed"][1] == 3 and d["directory"]["saves"][1] == 2,
             "G2: directory %r", d["directory"])
        want(slot(c1, 0, False, 1) == slot(c1, 0, True, 1), "G2: Fusion's committed copy of file 2 is not its live copy")
        committed_G = {"fusion": slot(c1, 0, False, 1), "aria": slot(c1, 1, False, 1)}
        ck_G2 = S.checkpoint(c1, 1)
        # G2x. a save point that begins a commit and never ends it (a hook that breaks the contract), then the
        # crossing back to the station: the exit's clear of Aria's live flag must roll the open commit back before
        # Aria's exit overwrites the backup in its live slot, so file 2's checkpoint stays checkpoint 2
        ok, box = F.probe(t, F.CMD_SAVE, 1)
        dx = S.parse_directory(t.sram())[0]
        want(ok and dx["pending"] == (1 | 1 << 2 | 1 << 3), "G2x: begin left pending %r", dx["pending"])
        t.keys("RIGHT")
        met, _ = t.until(600, F.F_MODE, 16, "==", 1)
        t.run(40)
        t.keys("none")
        cx = t.sram()
        dx = S.parse_directory(cx)[0]
        win["G2x"] = {"directory": dx, "in_fusion": met}
        want(met and dx["pending"] == 0 and dx["live"][1] == 3 and S.checkpoint(cx, 1) == ck_G2,
             "G2x: an open commit was not rolled back at the crossing: %r", dx)
        t.write(F.BOX, 8, F.CMD_DEATH)
        c0, e0 = t.sram(), n_events()
        aid = F.catch_entry(t, 40)
        c1, e1 = t.sram(), n_events()
        marks.append(("G3", e0, e1, c0, c1))
        win["G3"] = {"entry": None if aid is None else "0x%04X" % aid, "directory": S.parse_directory(c1)[0]}
        want(aid == 0x8000 | F.LOCAL_CONTINUE, "G3: the death (in Fusion) continued %r, expected Aria 0xFFFE", aid)
        want(slot(c1, 0, True, 1) == committed_G["fusion"], "G3: Fusion's live copy of file 2 is not the committed copy")
        want(aria_copy_ok(slot(c0, 1, False, 1), slot(c1, 1, True, 1), False),
             "G3: Aria's live copy of file 2 is not the committed copy")
        want(slot(c1, 1, False, 1) == committed_G["aria"], "G3: the restore changed Aria's committed copy of file 2")
        want(c1[S.aria_lock] & 0x0C == 0, "G3: Aria's lock bits of slots 2 and 3 not left clear")
        want(S.checkpoint(c1, 0) == file1_after_F, "G: FILE 1's checkpoint changed while FILE 2 was played")
        met, _ = t.until(300, C.A_FRAME, 32, ">=", 30)
        ok, box = F.probe(t, F.CMD_ACCEPT)
        win["G3"]["aria_accepts"] = box[4:6]
        want(ok and box[4] == 1 and box[5] == 1, "G3: Aria does not load slots 2 and 3: %r", box[4:6])
        # H. Aria's own soft reset (A+B+SELECT, then START: BIOS SoftReset to the cartridge entry) on a front-end image
        # reaches the kernel's screen through kernel_boot, with the chord still held, and stores nothing
        e0 = n_events()
        t.keys("A+B+SELECT")
        t.run(3)
        t.keys("A+B+START+SELECT")
        up = F.wait_screen(t, 300)
        st = F.state(t)
        t.run(10)
        st2 = F.state(t)
        t.keys("none")
        e1 = n_events()
        rows, _ = F.screen(t)
        win["H"] = {"screen_up": up is not None, "request": st and st["request"], "stores": e1 - e0,
                    "rows": rows[4:12], "level_after_held": st2 and st2["level"]}
        want(up is not None and st and st["request"] == 1 and e1 == e0 and st2 and st2["level"] == "files"
             and rows[4].strip() == "FILE 1" and rows[8].strip() == "> FILE 2",
             "H: Aria's soft reset did not reach the screen cleanly: %r", win["H"])
        reads = t.reads()
        # real power cuts: window D in the middle of Fusion's own write (roll-back) and of the kernel's copy of Aria's
        # slot (roll-forward); window F in the middle of Aria's own write of slot 0 (roll-back through Aria's lock
        # byte) and of the copy of Fusion's slot (roll-forward)
        events = T.read_trace(tracefile)
        fc_rng = (S.slot(0, FILE, False)[0], S.slot(0, FILE, False)[0] + S.slot_size["fusion"])
        ac_rng = (S.slot(1, FILE, False)[0], S.slot(1, FILE, False)[0] + S.slot_size["aria"])
        plan = [("D", "in_fusion_own_write", "fusion", fc_rng, 2, "SAVED IN THE CASTLE"),
                ("D", "in_copy_of_aria", "kernel-copy", ac_rng, 3, "SAVED AT A STATION"),
                ("F", "F_in_aria_own_write", "aria", ac_rng, 3, "SAVED AT A STATION"),
                ("F", "F_in_copy_of_fusion", "kernel-copy", fc_rng, 4, "SAVED IN THE CASTLE")]
        cuts, recoveries = {}, []
        for wname, tag, writer, (lo, hi), exp_saves, exp_text in plan:
            name, e0, e1, c0, c1 = [m for m in marks if m[0] == wname][0]
            ev = events[e0:e1]
            idx = [i for i, e in enumerate(ev) if W.get(e["pc"]) == writer and lo <= e["offset"] < hi]
            if not idx:
                problems.append("%s: no stores of the kind %s to cut in" % (wname, tag))
                continue
            k = idx[len(idx) // 2]
            chip = bytearray(c0)
            for e in ev[:k + 1]:
                chip[e["offset"]] = e["value"]
            want_chip = S.recover(chip)
            r0 = n_events()
            t.sram_load(bytes(chip))
            t.cmd("reset")
            up = F.wait_screen(t)
            got = t.sram()
            recoveries.append((tag, r0, n_events(), bytes(chip), got))
            rows, _ = F.screen(t)
            diff = [o for o in range(0x8000) if got[o] != want_chip[o]]
            view = S.checkpoint(got, FILE)
            old = S.checkpoint(c0, FILE)
            cuts[tag] = {"after_store": k, "of": len(ev), "screen_up": up is not None, "rows": rows[4:7],
                         "bytes_differing_from_model": len(diff), "first_diff": ["0x%04X" % o for o in diff[:6]],
                         "saves": view["saves"] if view else None,
                         "pending_before": S.parse_directory(chip)[0]["pending"]}
            want(up is not None and not diff, "cut %s: the kernel's recovery differs from the model in %d bytes",
                 tag, len(diff))
            want(view and view["saves"] == exp_saves
                 and view == (old if old["saves"] == exp_saves else S.checkpoint(c1, FILE)),
                 "cut %s: the checkpoint after recovery is not checkpoint %d", tag, exp_saves)
            want(rows[5].strip() == exp_text and rows[6].strip() == "SAVES %d" % exp_saves,
                 "cut %s: the screen says %r", tag, rows[4:7])
        res["power_cuts"] = cuts
        # a power cut during the recovery itself: replay the recovery's own stores; after every one, a power-on must
        # still find the checkpoint the recovery is settling to (recovery is idempotent)
        events = T.read_trace(tracefile)
        rec = res["recovery_torn"] = {}
        for tag, r0, r1, chip, got in recoveries:
            ev = events[r0:r1]
            tc = rec[tag] = torn_check(ev, chip, got)
            want(ev and tc["bad"] == 0 and tc["replay_ends_at_the_real_chip"] and not tc["old_differs_from_new"],
                 "cut %s: a cut during the recovery (%d stores) leaves another checkpoint: %r", tag, len(ev),
                 tc["first_bad"])
        n_events()
    finally:
        t.close()
    events = T.read_trace(tracefile)
    own = T.classify(events, W, S, reads=reads)
    res["ownership"] = {k: own[k] for k in ("stores", "violations", "by_writer", "first_violations", "ok",
                                            "loads_from_rom")}
    want(own["ok"], "ownership: %r %r", own["first_violations"][:3], own.get("loads_from_rom"))
    # what each window's kernel-copy stores touched
    fl, fc = S.slot(0, FILE, True), S.slot(0, FILE, False)
    al, ac = S.slot(1, FILE, True), S.slot(1, FILE, False)
    fl2, fc2 = S.slot(0, 1, True), S.slot(0, 1, False)
    al2, ac2 = S.slot(1, 1, True), S.slot(1, 1, False)
    rng = lambda a: set(range(a[0], a[0] + a[1]))  # noqa: E731
    exact = {"A": set(), "B": rng(fc), "C": rng(fl) | rng(al) | {S.aria_lock}, "D": rng(fl) | rng(ac),
             "E": rng(fl) | rng(al) | {S.aria_lock}, "F": rng(al) | {S.aria_lock} | rng(fc),
             "G1": set(), "G2": rng(fc2), "G3": rng(fl2) | rng(al2) | {S.aria_lock}}
    allowed = exact
    window_file = {"G1": 1, "G2": 1, "G3": 1}
    torn, copies = {}, {}
    for name, e0, e1, c0, c1 in marks:
        ev = events[e0:e1]
        offs = copy_offsets(ev, W)
        copies[name] = span(offs)
        want(set(offs) <= allowed[name], "%s: kernel-copy stored outside the slots it copies into", name)
        if name in exact:
            want(set(offs) == exact[name], "%s: kernel-copy did not write exactly the destination slots", name)
        tc = torn[name] = torn_check(ev, c0, c1, window_file.get(name, FILE))
        want(tc["bad"] == 0, "%s: %d stores leave a checkpoint that is neither the old nor the new: %r", name,
             tc["bad"], tc["first_bad"])
        want(tc["replay_ends_at_the_real_chip"], "%s: the replay does not end at the chip read back", name)
    res["windows"] = win
    res["kernel_copy_stores"] = copies
    res["torn_writes"] = torn
    res["problems"] = problems
    with open(os.path.join(out, "windows.json"), "w") as f:
        json.dump({"windows": win, "torn": torn}, f, indent=1, default=str)
    return not problems, res


CHECKS = {"save-checkpoint": save_checkpoint, "save-checkpoint-mars": lambda: save_checkpoint("mars")}
