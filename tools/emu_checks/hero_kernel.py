"""The kernel's side of "either hero in either world" (docs/design/m3-hero-kernel.md): the shared block on the save
chip, the hero API and the screen's hero question.

hero-kernel  One tracer session on a front-end image with both hook units, the hero question on, and the test unit
             hero-probe (src/kernel/testhooks/hero-probe: the front-end probe plus mailbox commands that call
             kernel_hero_state, _read, _write, _set_active and an exit that writes a record and hands over, from inside
             either engine). Blank chip (all 0x00). In order:
               A. The screen: an empty file names no hero. New asks WHICH HERO? with the cursor on SAMUS (the start
                  arrival fusion:s1-west-tube is in Fusion); DOWN puts it on SOMA, UP back; B goes back to the
                  actions (cursor on NEW); New again, DOWN, A: the hand-over carries Soma's start arrival
                  (aria:dance-hall-03-20). The directory says file 1 is active, an adventure, live bit 2 (shared block)
                  only, hero nibble 2 (Soma); the block says Soma active, no record valid, written by the kernel.
               B. In Aria: kernel_hero_state and kernel_hero_active say Soma, read from the live copy. Samus's record
                  reads invalid and comes back zero-filled. A Soma record written (pattern 1) reads back identical,
                  valid, and the chip's live block holds it (Python model, tools/savelayout.py).
               C. An exit from Aria that writes Soma's record (pattern 2) and hands over to fusion:s1-west-tube: in
                  Fusion the active hero is still Soma (a crossing keeps the hero) and Soma's record reads back
                  identical to what the exit wrote.
               D. In Fusion: Samus's record written (pattern 3), then a station save (the probe's save point: Fusion's
                  own save between kernel_save_commit_begin and kernel_save_commit): the checkpoint names the shared
                  block (committed bit 2) and its committed block equals the live one.
               E. After the save: Samus made active and Soma's record changed (pattern 4).
               F. Death (kernel_restore_entry): Continue in Fusion; the active hero is Soma again and the records are
                  patterns 2 (Soma) and 3 (Samus), the checkpoint's.
               G. Soft reset: the screen says FILE 1 SOMA (the checkpoint's hero).
               H. New on FILE 2 with SAMUS (the default): entry fusion:s1-west-tube, file 2 active, hero nibble 1,
                  Samus active, no record valid; FILE 1's checkpoint unchanged.
               I. Power cycle: the screen says FILE 1 SOMA, FILE 2 SAMUS; Continue FILE 1 restores patterns 2 and 3
                  with Soma active.
               J. Erase FILE 2: the directory and both of file 2's shared blocks are cleared (neither checks); FILE 1
                  unchanged.
               M. (verifier, 2026-11-11) Continue FILE 1; Samus made active in Fusion; an exit from Fusion that
                  writes her record (pattern 5) and hands over to Soma's start arrival: in Aria Samus is still active
                  and her record reads back; a statue save in Aria commits a block with Samus active and records 5
                  and 2; after a soft reset FILE 1 names SAMUS (the checkpoint's hero), not SOMA (chosen at New).
               K. Every store passes the ownership rules (the kernel stores only in its rows, through the writer
                  "kernel"); every chip load runs from RAM.
               L. A power cut at any store: the session's stores are replayed over the blank chip one at a time;
                  after each, (1) every file's checkpoint as a power-on would restore it (directory fields, the
                  committed copies and the committed shared block) is one the session had at a step boundary, and
                  (2) the hero calls read either a step-boundary state of the live block or, while a write is under
                  way, the file's checkpoint (the documented fallback).
hero-kernel-mars  The same on the MARS base.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import os

from . import _common as C
from . import frontend_common as F

import savelayout  # noqa: E402
import sram_trace as T  # noqa: E402

HBUF = 0x0203E800
CMD_HERO_STATE, CMD_HERO_READ, CMD_HERO_WRITE, CMD_HERO_ACTIVE, CMD_HERO_EXIT = 7, 8, 9, 10, 11
SAMUS, SOMA = 0, 1
SIZE = {SAMUS: 0x30, SOMA: 0x1B0}
GS_IN_GAME = 4


def pattern(seed, n):
    return bytes(((seed * 37 + i * 11) ^ (i >> 3)) & 0xFF or 0x5A for i in range(n))


def hero_image(name, **opts):
    return C.build_variant(name, units="all", front_end=True, test_hooks="hero-probe", hero_screen=True, **opts)


def hero_key(view):
    """What the hero calls see: (active, {hero: record}) without where it was read."""
    return (view["active"], tuple(sorted((h, bytes(r)) for h, r in view["records"].items())))


def ck_key(S, chip, f):
    ck = S.checkpoint(chip, f)
    if ck is None:
        return None
    best = S.parse_directory(S.recover(chip))[0]
    return (ck["flags"], ck["committed"], ck["saves"], tuple(sorted(ck["bytes"].items())),
            (best.get("heroes", 0) >> (4 * f)) & 0xF)


def ck_hero_key(S, chip, f, default):
    """The hero calls' view right after a Continue of file f from this chip (no live block: the committed one)."""
    chip = S.recover(chip)
    best = S.parse_directory(chip)[0]
    if not best:
        return None
    if best["shared_committed"][f]:
        a = S.shared_row(f, False)
        b = S.unpack_shared(chip[a:a + S.sb_used])
        if b:
            return hero_key({"active": b["active"], "records": {h: b["records"][h] for h in savelayout.HEROES
                                                                  if b["valid"][h]}})
    nib = (best.get("heroes", 0) >> (4 * f)) & 0xF
    return hero_key({"active": nib - 1 if nib in (1, 2) else default, "records": {}})


def hero_kernel(check="hero-kernel", base=None):
    """base: the Fusion base (None = vanilla; "mars" for hero-kernel-mars)."""
    out = C.out_dir(check)
    img, info = hero_image("hero-probe" + C.base_suffix(base), **C.base_opts(base))
    S = savelayout.load()
    W = T.writers(info)
    starts = {h: int(v, 16) for h, v in info["heroes"]["start_arrival"].items()}
    default = savelayout.HEROES.index(info["heroes"]["default"])
    res, problems, steps = {"heroes": info["heroes"]}, [], {}
    marks = []          # chips at step boundaries

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    def st():
        return F.state(t) or {"level": None, "file": None, "cursor": None, "options": []}

    def mark(tag):
        marks.append((tag, bytes(t.sram())))

    def put_buf(data):
        for i in range(0, len(data), 4):
            t.write(HBUF + i, 32, int.from_bytes(data[i:i + 4], "little"))

    def hero_state():
        ok, box = F.probe(t, CMD_HERO_STATE)
        return {"ok": ok, "active": box[4], "valid": box[5], "source": box[6], "writer": box[7],
                "kernel_hero_active": box[8], "engine": box[14]}

    def hero_read(h):
        ok, box = F.probe(t, CMD_HERO_READ, h)
        return ok and box[4], bytes(t.mem(HBUF, SIZE[h]))

    def hero_write(h, data):
        put_buf(data)
        ok, box = F.probe(t, CMD_HERO_WRITE, h)
        return ok and box[4] == 1

    def view(f):
        return S.hero_view(t.sram(), f, default)

    def wait_aria(maxf=600):
        met, _ = t.until(maxf, F.A_GS, 8, "==", GS_IN_GAME)
        t.run(20)
        return met

    def wait_fusion(maxf=600):
        met, _ = t.until(maxf, F.F_MODE, 16, "==", 1)
        t.run(30)
        return met

    def launch(tag):
        aid = F.catch_entry(t, 40)
        steps[tag + "_entry"] = None if aid is None else "0x%04X" % aid
        return aid

    def file_line(rows, f):
        return rows[4 + 4 * f].strip().lstrip(">").split()

    p1, p2, p3, p4 = pattern(1, SIZE[SOMA]), pattern(2, SIZE[SOMA]), pattern(3, SIZE[SAMUS]), pattern(4, SIZE[SOMA])
    t = F.tracer(img, out)
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        t.clear_trace()
        mark("blank")
        F.wait_screen(t)
        # A. the screen's question
        rows, _ = F.screen(t)
        want(file_line(rows, 0) == ["FILE", "1"], "A: an empty file names a hero: %r", rows[4])
        F.key(t, "A")
        F.key(t, "A")
        s = st()
        rows, _ = F.screen(t)
        steps["A_question"] = {"state": s, "rows": rows[12:17]}
        t.pixels(os.path.join(out, "question.png"))
        want(s["level"] == "hero" and s["cursor"] == SAMUS, "A: New did not ask with the cursor on SAMUS: %r", s)
        want(rows[13].strip() == "WHICH HERO?" and rows[14].strip() == "> SAMUS" and rows[15].strip() == "SOMA",
             "A: the question reads %r", rows[13:16])
        F.key(t, "DOWN")
        want(st()["cursor"] == SOMA, "A: DOWN did not move to SOMA")
        F.key(t, "UP")
        want(st()["cursor"] == SAMUS, "A: UP did not move back to SAMUS")
        F.key(t, "B")
        s = st()
        want(s["level"] == "actions" and s["cursor"] == 0 and s["options"] == ["NEW"], "A: B went to %r", s)
        want(F.directory(t) is None, "A: the screen wrote the chip before New was chosen")
        F.key(t, "A")
        F.key(t, "DOWN")
        t.keys("A")
        aid = launch("A")
        t.keys("none")
        want(aid == starts["soma"], "A: New with SOMA entered %r, not Soma's start arrival 0x%04X", aid, starts["soma"])
        d = F.directory(t)
        steps["A_directory"] = d
        want(d and d["active"] == 0 and d["flags"] == [1, 0] and d["live"] == [0, 0] and d["committed"] == [0, 0]
             and d["shared_live"] == [1, 0] and d["heroes"] == 0x02, "A: directory %r", d)
        v = view(0)
        want(v["source"] == "live" and v["active"] == SOMA and not v["records"], "A: the block says %r", v)
        mark("A")
        # B. in Aria
        want(wait_aria(), "B: Aria is not in play")
        hs = steps["B_state"] = hero_state()
        want(hs["ok"] and hs["engine"] == 0xA0 and hs["active"] == SOMA and hs["kernel_hero_active"] == SOMA
             and hs["source"] == 1 and hs["valid"] == 0 and hs["writer"] == 0xFF, "B: hero state %r", hs)
        put_buf(b"\xEE" * SIZE[SAMUS])
        ok, buf = hero_read(SAMUS)
        want(ok == 0 and buf == bytes(SIZE[SAMUS]), "B: Samus's record reads %r / not zero-filled", ok)
        want(hero_write(SOMA, p1), "B: kernel_hero_write refused")
        put_buf(bytes(SIZE[SOMA]))
        ok, buf = hero_read(SOMA)
        want(ok == 1 and buf == p1, "B: Soma's record does not read back identical (valid %r)", ok)
        v = view(0)
        want(v["source"] == "live" and v["records"].get("soma") == p1 and v["active"] == SOMA,
             "B: the chip's live block %r", {k: v[k] for k in ("source", "active")})
        hs = hero_state()
        want(hs["valid"] == 2 and hs["writer"] == 1, "B: after the write, hero state %r", hs)
        mark("B")
        # C. an exit that writes Soma's record, into Fusion
        put_buf(p2)
        fus = starts["samus"]
        t.write(F.BOX + 1, 8, SOMA)
        t.write(F.BOX + 2, 8, fus & 0xFF)
        t.write(F.BOX + 3, 8, fus >> 8)
        t.write(F.BOX, 8, CMD_HERO_EXIT)
        aid = launch("C")
        want(aid == fus, "C: the exit handed over to %r", aid)
        want(wait_fusion(), "C: Fusion is not in play")
        hs = steps["C_state"] = hero_state()
        want(hs["engine"] == 0xF0 and hs["active"] == SOMA and hs["source"] == 1, "C: in Fusion, hero state %r", hs)
        ok, buf = hero_read(SOMA)
        want(ok == 1 and buf == p2, "C: the record the exit wrote does not read back identical at the arrival")
        mark("C")
        # D. Samus's record, then a station save
        want(hero_write(SAMUS, p3), "D: kernel_hero_write (Samus) refused")
        ok, box = F.probe(t, F.CMD_SAVE, 0, maxf=200)
        want(ok and box[4] == 1, "D: the save did not commit: %r", box[4:6])
        chip = t.sram()
        d = S.parse_directory(chip)[0]
        steps["D_directory"] = d
        want(d and d["shared_committed"][0] and d["flags"][0] == 3, "D: directory after the save %r", d)
        ck = S.checkpoint(chip, 0)
        want(ck and ck["bytes"].get("shared") == bytes(chip[0x6000:0x6000 + S.sb_used]),
             "D: the committed block is not the live one")
        mark("D")
        # E. changes after the save
        ok, box = F.probe(t, CMD_HERO_ACTIVE, SAMUS)
        want(ok and box[4] == 1, "E: kernel_hero_set_active refused")
        mark("E1")
        want(hero_write(SOMA, p4), "E: kernel_hero_write refused")
        v = view(0)
        want(v["active"] == SAMUS and v["records"].get("soma") == p4 and v["records"].get("samus") == p3,
             "E: the live block after the changes says active %r", v["active"])
        mark("E")
        # F. death
        ok, box = F.probe(t, F.CMD_DEATH, maxf=5)
        aid = launch("F")
        want(aid == (0 << 15) | F.LOCAL_CONTINUE, "F: a death entered %r, not Continue in Fusion", aid)
        want(wait_fusion(), "F: Fusion is not in play after the death")
        hs = steps["F_state"] = hero_state()
        want(hs["active"] == SOMA and hs["valid"] == 3 and hs["source"] == 1, "F: hero state after the death %r", hs)
        ok1, b1 = hero_read(SOMA)
        ok0, b0 = hero_read(SAMUS)
        want(ok1 == 1 and b1 == p2 and ok0 == 1 and b0 == p3, "F: the records after the death are not the "
             "checkpoint's (Soma %s, Samus %s)", b1 == p2, b0 == p3)
        mark("F")
        # G. soft reset: the screen names the hero
        t.write(F.BOX, 8, F.CMD_RESET)
        F.wait_screen(t, 120)
        rows, _ = F.screen(t)
        steps["G_rows"] = rows[3:11]
        t.pixels(os.path.join(out, "files.png"))
        want(file_line(rows, 0) == ["FILE", "1", "SOMA"] and file_line(rows, 1) == ["FILE", "2"],
             "G: the file lines say %r / %r", rows[4], rows[8])
        ck1 = ck_key(S, t.sram(), 0)
        # H. New on FILE 2 with Samus
        F.key(t, "DOWN")
        F.key(t, "A")
        F.key(t, "A")
        want(st()["level"] == "hero" and st()["cursor"] == SAMUS, "H: the question on FILE 2: %r", st())
        t.keys("A")
        aid = launch("H")
        t.keys("none")
        want(aid == starts["samus"], "H: New with SAMUS entered %r", aid)
        d = F.directory(t)
        steps["H_directory"] = d
        want(d and d["active"] == 1 and d["flags"][1] == 1 and d["live"][1] == 0 and d["shared_live"][1] == 1 and (d["heroes"] >> 4) == 1
             and (d["heroes"] & 0xF) == 2, "H: directory %r", d)
        want(ck_key(S, t.sram(), 0) == ck1, "H: New on FILE 2 changed FILE 1's checkpoint")
        want(wait_fusion(), "H: Fusion is not in play")
        hs = hero_state()
        want(hs["active"] == SAMUS and hs["valid"] == 0, "H: hero state %r", hs)
        mark("H")
        # I. power cycle, Continue FILE 1
        t.cmd("reset")
        F.wait_screen(t, 200)
        rows, _ = F.screen(t)
        steps["I_rows"] = rows[3:11]
        want(file_line(rows, 0) == ["FILE", "1", "SOMA"] and file_line(rows, 1) == ["FILE", "2", "SAMUS"],
             "I: after a power cycle the file lines say %r / %r", rows[4], rows[8])
        if st()["file"] != 0:
            F.key(t, "UP")
        F.key(t, "A")
        t.keys("A")
        aid = launch("I")
        t.keys("none")
        want(aid == F.LOCAL_CONTINUE, "I: Continue FILE 1 entered %r", aid)
        want(wait_fusion(), "I: Fusion is not in play")
        hs = hero_state()
        ok1, b1 = hero_read(SOMA)
        ok0, b0 = hero_read(SAMUS)
        want(hs["active"] == SOMA and ok1 == 1 and b1 == p2 and ok0 == 1 and b0 == p3,
             "I: after a power cycle and Continue: %r", hs)
        mark("I")
        # J. Erase FILE 2
        t.write(F.BOX, 8, F.CMD_RESET)
        F.wait_screen(t, 120)
        F.key(t, "DOWN")
        F.key(t, "A")
        F.key(t, "DOWN")
        F.key(t, "DOWN")
        F.key(t, "A")
        F.key(t, "RIGHT")
        F.key(t, "A")
        chip = t.sram()
        d = S.parse_directory(chip)[0]
        steps["J_directory"] = d
        want(d and d["flags"][1] == 0 and d["live"][1] == 0 and d["committed"][1] == 0 and (d["heroes"] >> 4) == 0
             and d["shared_live"][1] == 0 and d["shared_committed"][1] == 0,
             "J: directory after Erase %r", d)
        want(S.unpack_shared(chip[0x6500:0x6500 + S.sb_used]) is None
             and S.unpack_shared(chip[0x6900:0x6900 + S.sb_used]) is None, "J: a block of FILE 2 still checks")
        want(ck_key(S, chip, 0) == ck1, "J: Erase of FILE 2 changed FILE 1's checkpoint")
        rows, _ = F.screen(t)
        want(file_line(rows, 1) == ["FILE", "2"], "J: FILE 2's line says %r", rows[8])
        mark("J")
        # M. (added by the verifier) Fusion to Aria: Continue FILE 1 (Fusion, Soma active), make Samus active, an
        #    exit from Fusion that writes Samus's record and hands over to Soma's start arrival; in Aria Samus is still
        #    active and her record reads back; a statue save in Aria; the screen then names the checkpoint's hero
        #    (SAMUS), not the hero chosen at New (SOMA, whose nibble stays), and Continue resumes her.
        p5 = pattern(5, SIZE[SAMUS])
        if st()["file"] != 0:
            F.key(t, "UP")
        F.key(t, "A")
        t.keys("A")
        aid = launch("M")
        t.keys("none")
        want(aid == F.LOCAL_CONTINUE, "M: Continue FILE 1 entered %r", aid)
        want(wait_fusion(), "M: Fusion is not in play")
        ok, box = F.probe(t, CMD_HERO_ACTIVE, SAMUS)
        want(ok and box[4] == 1, "M: kernel_hero_set_active refused")
        mark("M1")
        put_buf(p5)
        aria = starts["soma"]
        t.write(F.BOX + 1, 8, SAMUS)
        t.write(F.BOX + 2, 8, aria & 0xFF)
        t.write(F.BOX + 3, 8, aria >> 8)
        t.write(F.BOX, 8, CMD_HERO_EXIT)
        aid = launch("M")
        want(aid == aria, "M: the exit from Fusion handed over to %r", aid)
        want(wait_aria(), "M: Aria is not in play")
        hs = steps["M_state"] = hero_state()
        want(hs["engine"] == 0xA0 and hs["active"] == SAMUS and hs["source"] == 1 and hs["writer"] == 0,
             "M: in Aria, hero state %r", hs)
        put_buf(bytes(SIZE[SAMUS]))
        ok, buf = hero_read(SAMUS)
        want(ok == 1 and buf == p5, "M: Samus's record written at the Fusion exit does not read back in Aria")
        mark("M2")
        ok, box = F.probe(t, F.CMD_SAVE, 0, maxf=300)
        want(ok and box[4] == 1, "M: the statue save in Aria did not commit: %r", box[4:6])
        chip = t.sram()
        d = S.parse_directory(chip)[0]
        steps["M_directory"] = d
        want(d and d["shared_committed"][0] and d["flags"][0] == 7 and (d["heroes"] & 0xF) == 2,
             "M: directory after the Aria save %r", d)
        b = S.unpack_shared(chip[0x5C00:0x5C00 + S.sb_used])
        want(b and b["active"] == SAMUS and b["valid"][savelayout.HEROES[SAMUS]] and
             bytes(b["records"][savelayout.HEROES[SAMUS]]) == p5 and bytes(b["records"][savelayout.HEROES[SOMA]]) == p2,
             "M: the committed block after the Aria save is not Samus active with records p5 and p2")
        mark("M3")
        t.write(F.BOX, 8, F.CMD_RESET)
        F.wait_screen(t, 120)
        rows, _ = F.screen(t)
        steps["M_rows"] = rows[3:11]
        t.pixels(os.path.join(out, "files-m.png"))
        want(file_line(rows, 0) == ["FILE", "1", "SAMUS"],
             "M: the file line names %r, not the checkpoint's hero SAMUS", rows[4])
        trace = os.path.join(out, "trace.csv")
        t.save_trace(trace)
        reads = t.reads()
    finally:
        t.close()
    events = T.read_trace(trace)
    own = T.classify(events, W, S, reads=reads)
    res["ownership"] = {k: own[k] for k in ("stores", "violations", "by_writer", "first_violations", "ok")}
    want(own["ok"], "K: ownership: %r", own["first_violations"][:3])
    # L. power cuts
    cks = [set(), set()]
    lives = [set(), set()]
    for _, chip in marks:
        for f in (0, 1):
            cks[f].add(ck_key(S, chip, f))
            lives[f].add(hero_key(S.hero_view(chip, f, default)))
    chip = bytearray(marks[0][1])
    bad_ck, bad_live, n = [], [], 0
    for i, e in enumerate(events):
        if e["width"] != 8:
            continue
        chip[e["offset"]] = e["value"]
        n += 1
        for f in (0, 1):
            k = ck_key(S, chip, f)
            if k not in cks[f]:
                bad_ck.append((i, f, "0x%04X" % e["offset"]))
            hv = hero_key(S.hero_view(chip, f, default))
            if hv not in lives[f] and hv != ck_hero_key(S, chip, f, default):
                bad_live.append((i, f, "0x%04X" % e["offset"]))
    res["power_cuts"] = {"stores": n, "checkpoint_neither": len(bad_ck), "first_checkpoint_neither": bad_ck[:5],
                         "hero_view_neither": len(bad_live), "first_hero_view_neither": bad_live[:5]}
    want(not bad_ck, "L: %d stores leave a checkpoint that is none of the session's: %r", len(bad_ck), bad_ck[:3])
    want(not bad_live, "L: %d stores leave a hero view that is neither a step's nor the checkpoint's: %r",
         len(bad_live), bad_live[:3])
    res["steps"] = steps
    res["problems"] = problems
    return not problems, res


CHECKS = {"hero-kernel": hero_kernel,
          "hero-kernel-mars": lambda: hero_kernel("hero-kernel-mars", "mars")}
