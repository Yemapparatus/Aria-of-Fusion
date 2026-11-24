"""Lane S of round R1: the save statue's dialogue (save, swap characters, or cancel) and the swap in place, in Aria
(docs/design/m14-swap.md; src/aria/swap.c, swap_hooks.s, crossing.c aria_swap_leave). Emulator only (mGBA 0.10.5, HLE
BIOS, through the save-chip tracer). Every frame is judged by adventure_play's rules (no title, logo, file select or
GAME OVER of either game shown); the swap's re-entry, every death and New are judged as crossings are (black from
the first dark frame to the lit room, within the budget); every chip store must pass the ownership rules.

swap-statue   The demo image (variant heroes-demo, exactly what `make demo` builds; image_sha1 in the summary). One
              session on a blank chip, real keys at the statue of the save room 00-36:
  A  FILE 1, NEW, SOMA; his walk to the statue (demo_world.soma_start_to_statue). UP: the dialogue is ours (the
     question's map cells on BG0, the statue's box child hidden, the cursor on Save); A: the statue's own save
     (save 1; the checkpoint names Soma, his record has his HP).
  B  UP, B: Cancel. Nothing is written to the chip, the hold is lifted, the statue's state is 0 again.
  C  Soma to Samus. UP; his HP set to a mark (55) while the dialogue is up; RIGHT, A (Swap): the darkening, then a
     re-entry into Aria judged as a crossing. Samus stands where he stood (her x within 4 px of his; same room), the
     visitor hook is hers, the live block's active hero is Samus and Soma's record holds 55; the checkpoint is as
     before (the save count 1, its block naming Soma).
  D  Her death in the castle (her energy written to 0): the restore brings back save 1, the last save before the swap:
     Soma at the statue with his saved HP, the active hero Soma.
  E  Soma to Samus again (HP mark 55), then her energy marks (maximum 150, energy 120); UP, A (Save): save 2. Its
     committed block names Samus, her record holds 150 of 150 (the statue fills her), and Soma's record his maximum
     (the statue's touch fills the other hero too: the lead, 2026-11-24; m15-swap-anywhere.md 12): both heroes.
  F  Samus to Soma. The Samus unit's copy of Soma's player block (what she puts back before every slot write) gets
     HP 1, as if the castle's slot held an older Soma than his record (after a visit to the station). UP, RIGHT, A:
     Soma stands where she stood, with HP 55 from his record (not 1); the active hero Soma; the checkpoint as before
     (save count 2).
  G  His death (Aria's own): the restore brings back save 2, the last save before the swap: Samus at the statue with
     150, the active hero Samus.
  H  Samus to Soma (HP 55 again), UP (the statue fills him), A: save 3. Its block names Soma with his filled HP, and
     Samus's record holds 150: both heroes.
swap-statue-never   The same walk on the image built with --swap-rule never: UP at the statue gives the statue's own
              prompt (no cell of ours, its box child shown), A saves as vanilla does.
swap-statue-mars    swap-statue on the MARS demo image (variant heroes-demo-mars-demo; `make demo-mars`).

Deliberate breakage (AOF_SWAP_MUTATE=NAME; each must fail swap-statue; results in m14-swap.md 6):
  no-dialogue   ARIA_MUT_SWAP_NO_DIALOGUE: the statue's own prompt always.
  same-hero     ARIA_MUT_SWAP_SAME_HERO: the swap re-enters with the same hero.
  commits       ARIA_MUT_SWAP_COMMITS: the swap also saves.
  no-apply      ARIA_MUT_SWAP_NO_APPLY: Soma's record is not applied when the swap re-enters Aria.
"""
import hashlib
import os

from . import _common as C
from . import demo_world as W
from . import frontend_common as F
from .adventure_play import MARS_DEMO_BASE, Session, choose, judge_window, launch, soma_dies, wait_screen
from .heroes_play import (A_HP_WORD, EQ_SWAP, HOOK, image as heroes_image, samus_dies_in_castle)

import sram_trace as T  # noqa: E402

STATE = 0x0203F2E8                     # aria_swap_state: +0 phase, +1 cursor, +2 fade, +3 swaps
BG0_MAP = 0x0600E000
Q_CELL = BG0_MAP + (5 * 32 + 5) * 2    # the question's first map cell (row 5, column 5)
Q_TILE = 0xE000 | (0x280 + 32 + 5)     # BG row 14, the glyph tile of text row 1, column 5
V_CELL = BG0_MAP + (5 * 32 + 10) * 2   # the statue's own question's first map cell (sub_08054280: row 5, column 10)
OBJECT1C_UPDATE = 0x0805474C           # Aria's save statue's update (vanilla address)
A_ENT, A_ENT_SIZE = 0x020004E4, 0x84   # Aria's entities
HOST_HP = 0x0203F400 + 0x1E            # the Samus unit's copy of Soma's block (VIS_HOST_BLOCK): his HP
VISITOR_MAGIC = 0x56495331
POS_TOL = 4                            # px between the outgoing hero's x and the incoming hero's
HP_MARK, E_MAX, E_MARK = 55, 150, 120

SAMUS_DIR = 0x02035800 + 0x1244 + 0x12  # her gSamusData.direction in the Samus unit's swap buffer (Fusion 0x03001256)

MUTATIONS = {"no-dialogue": {"ARIA_MUT_SWAP_NO_DIALOGUE": 1}, "same-hero": {"ARIA_MUT_SWAP_SAME_HERO": 1},
             "commits": {"ARIA_MUT_SWAP_COMMITS": 1}, "no-apply": {"ARIA_MUT_SWAP_NO_APPLY": 1},
             "retire": {"ARIA_MUT_SWAP_RETIRE": 1}, "no-heal": {"ARIA_MUT_SWAP_NO_HEAL": 1},
             "no-facing": {"ARIA_MUT_SWAP_NO_FACING": 1}}


def _mutation():
    m = os.environ.get("AOF_SWAP_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_SWAP_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def image(rule="save-rooms", base=None):
    m = _mutation()
    opts = dict(C.base_opts(base)) if base else {}
    opts.update(W.starts())
    tag = "" if rule == "save-rooms" else "-rule-" + rule
    if m:
        opts["defines"] = dict(MUTATIONS[m])
        tag += "-mut-" + m
    if not tag:
        return heroes_image(base)                   # what `make demo` (`make demo-mars`) builds, as heroes uses it
    return C.build_variant("swap-demo" + C.base_suffix(base) + tag, units="all", front_end=True, hero_screen=True,
                           hero_units=True, links=W.LINKS, swap_rule=rule, **opts)


def block(chip, live):
    S = F.S
    a = S.shared_row(0, live)
    return S.unpack_shared(chip[a:a + S.sb_used])


def facts(chip):
    """File 1's live and committed blocks and its directory record, in a few figures."""
    out = {}
    d = F.S.parse_directory(chip)[0]
    out["saves"] = d and d["saves"][0]
    for name, live in (("live", True), ("committed", False)):
        b = block(chip, live)
        if not b:
            out[name] = None
            continue
        rs = b["records"]
        sam = rs.get("samus") if b["valid"].get("samus") else None
        som = rs.get("soma") if b["valid"].get("soma") else None
        out[name] = {"active": ("samus", "soma")[b["active"]],
                     "samus_energy": sam and [int.from_bytes(sam[0x10:0x12], "little"),
                                              int.from_bytes(sam[0x12:0x14], "little")],
                     "soma_hp": som and int.from_bytes(som[0x10 + 0x1E:0x10 + 0x20], "little")}
    return out


def facing_left(t):
    """Soma: slot 0's +0x58 bit 6. Samus: her gSamusData.direction in the Samus unit's swap buffer (KEY_LEFT 0x20)."""
    if t.read(HOOK, 32) == VISITOR_MAGIC:
        return t.read(SAMUS_DIR, 16) == 0x20
    return bool(t.read(A_ENT + 0x58, 8) & 0x40)


def turn(p, key):
    """A tap of LEFT or RIGHT: the hero turns (and moves a pixel or two)."""
    p.press(key, 1, 20)


def at(t):
    """Who stands where in the castle."""
    return {"room": list(W.a_room(t)), "x": W.a_x(t), "samus": t.read(HOOK, 32) == VISITOR_MAGIC,
            "hp_word": t.read(A_HP_WORD, 16), "energy": [t.read(EQ_SWAP, 16), t.read(EQ_SWAP + 2, 16)],
            "left": facing_left(t)}


def statue(t):
    """The save statue's entity (its update is Object1CUpdate) and its box child (statue +0x35 is the child's slot),
    or (None, None)."""
    upd = C.layout.load().to_combined("aria", OBJECT1C_UPDATE) | 1
    for i in range(0x80):
        e = A_ENT + A_ENT_SIZE * i
        if t.read(e, 32) == upd:
            return e, A_ENT + A_ENT_SIZE * t.read(e + 0x35, 8)
    return None, None


def open_dialogue(p):
    """UP at the statue, then until its prompt (ours, or the statue's own) is up. Says whose it is: ours is our phase 1
    with our question's map cell and the statue's box child hidden; the statue's own has its question's cell (row 5,
    column 10) and its box child shown."""
    t = p.t
    p.press("UP", 4, 2)
    for _ in range(90):
        p.run(1)
        if t.read(STATE, 8) == 1 or t.read(Q_CELL, 16) != 0 or t.read(V_CELL, 16) != 0:
            break
    p.run(4)
    st, child = statue(t)
    shown = child is not None and not (t.read(child + 0x58, 8) & 0x20)
    return {"phase": t.read(STATE, 8), "cursor": t.read(STATE + 1, 8), "question_cell": "0x%04X" % t.read(Q_CELL, 16),
            "statue": st and "0x%08X" % st, "boxes_shown": shown, "vanilla_cell": "0x%04X" % t.read(V_CELL, 16),
            "ours": t.read(STATE, 8) == 1 and t.read(Q_CELL, 16) == Q_TILE and child is not None and not shown,
            "vanilla": t.read(STATE, 8) == 0 and t.read(V_CELL, 16) != 0 and shown}


def swap(p, what, P):
    """In the open dialogue: RIGHT to Swap, A; run to the lit room after the re-entry; judged as a crossing."""
    t = p.t
    p.press("RIGHT", 2, 3)
    cur = t.read(STATE + 1, 8)
    p.keys("A")
    rows = p.run(2)
    p.keys("none")
    more, _ = p.until(lambda r: r["token"] is not None, 60)
    rows += more
    more, _ = p.until(lambda r: r["lit"] and r["engine"] == "aria" and r["a_gs"] == 4, 400)
    rows += more
    f = judge_window(rows, "aria", "aria", what, P)
    f["cursor_on"] = cur
    f["entry_is_resume"] = f.get("entry") in ("0xFFFD", "0xFFFC")     # KERNEL_LOCAL_RESUME, _RESUME_LEFT
    if not f["entry_is_resume"]:
        P.append("%s: the re-entry is not one of Aria's resume entries (%r)" % (what, f.get("entry")))
    p.aria_ctl(300)
    p.run(20)
    return f


def save_here(p):
    """In the open dialogue, the cursor on Save: A, then A through the statue's own sequence."""
    t = p.t
    p.press("A", 4, 20)
    for _ in range(10):
        p.run(30)
        if t.read(C.A_LOCK, 8) != 0:
            p.press("A", 4, 20)
    p.run(60)


def swap_statue(rule="save-rooms", base=None):
    name = "swap-statue" + ("" if rule == "save-rooms" else "-" + rule) + C.base_suffix(base)
    na = C.base_unavailable(base)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation(), "rule": rule, "base": base}
    img, info = image(rule, base)
    with open(img, "rb") as fh:
        res["image_sha1"] = hashlib.sha1(fh.read()).hexdigest()
    res["swap_rule"] = info.get("swap_rule")

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    def shot(t, tag):
        t.shot(os.path.join(out, tag + ".png"))

    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t

    def body():
        # ---------------- A: New as Soma, the statue, our dialogue: Cancel, then the statue's own save
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        res["new"] = launch(p, "aria", "A New as Soma", P)
        p.aria_ctl(300)
        res["walk"] = W.soma_start_to_statue(p, P, "A")
        res["A_open"] = d = open_dialogue(p)
        shot(t, "A-1-dialogue")
        if rule == "never":
            want(d["vanilla"] and not d["ours"],
                 "never: not the statue's own prompt under the rule never: %r", d)
            save_here(p)
            res["A_saved"] = facts(t.sram())
            want(res["A_saved"]["saves"] == 1, "never: the statue's own prompt did not save: %r", res["A_saved"])
            return
        want(d["ours"] and d["cursor"] == 0, "A: UP at the statue did not open the dialogue on Save: %r", d)
        chip0 = t.sram()
        p.press("B", 3, 30)
        p.run(30)
        res["A_cancel"] = c = {"phase": t.read(STATE, 8), "lock": t.read(C.A_LOCK, 8), "chip_same": t.sram() == chip0,
                               "question_cell": "0x%04X" % t.read(Q_CELL, 16), "x": W.a_x(t)}
        want(c["phase"] == 0 and c["chip_same"] and (c["lock"] >> 2) == 0 and c["question_cell"] == "0x0000",
             "A: Cancel did not close the dialogue and leave everything as it was: %r", c)
        res["A_open2"] = d = open_dialogue(p)
        want(d["ours"], "A: the dialogue did not open again after Cancel: %r", d)
        save_here(p)
        res["A_saved"] = f = facts(t.sram())
        res["A_at"] = a0 = at(t)
        shot(t, "A-2-saved")
        want(f["saves"] == 1 and f["committed"] and f["committed"]["active"] == "soma"
             and f["committed"]["soma_hp"] == a0["hp_word"], "A: Save did not make save 1 naming Soma: %r", f)
        # ---------------- C: the statue still there after the save; Soma (facing left) -> Samus, nothing saved
        turn(p, "LEFT")
        res["C_open"] = d = open_dialogue(p)
        want(d["ours"], "C: after the save the statue offers no dialogue (it retired): %r", d)
        x_soma, left0 = W.a_x(t), facing_left(t)
        t.write(A_HP_WORD, 16, HP_MARK)
        res["C_swap"] = swap(p, "C Soma -> Samus", P)
        res["C_at"] = c = at(t)
        res["C"] = f = facts(t.sram())
        shot(t, "C-samus")
        want(left0 and c["samus"] and c["room"] == [0, 36] and abs(c["x"] - x_soma) <= POS_TOL and c["left"],
             "C: Samus does not stand where Soma stood (x %d), facing left as he did (%r): %r", x_soma, left0, c)
        want(f["live"] and f["live"]["active"] == "samus" and f["live"]["soma_hp"] == HP_MARK,
             "C: the live block does not name Samus with Soma's record at %d: %r", HP_MARK, f)
        want(f["saves"] == 1 and f["committed"] and f["committed"]["active"] == "soma",
             "C: the swap changed the checkpoint: %r", f)
        # ---------------- D: her death -> save 1, the last save before the swap
        res["D_death"] = samus_dies_in_castle(p, P, out, t.read(0x020004E4, 32), "D her death")
        p.aria_ctl(300)
        p.run(20)
        res["D_at"] = dd = at(t)
        res["D"] = f = facts(t.sram())
        shot(t, "D-after-death")
        want(not dd["samus"] and dd["room"] == [0, 36] and f["live"] and f["live"]["active"] == "soma"
             and dd["hp_word"] == a0["hp_word"] and f["saves"] == 1,
             "D: her death did not return to save 1 (Soma at the statue with HP %d): %r %r", a0["hp_word"], dd, f)
        # ---------------- E: Soma -> Samus, her save: both heroes in save 2
        res["E_open"] = open_dialogue(p)
        t.write(A_HP_WORD, 16, HP_MARK)
        res["E_swap"] = swap(p, "E Soma -> Samus", P)
        t.write(EQ_SWAP + 2, 16, E_MAX)
        t.write(EQ_SWAP, 16, E_MARK)
        p.run(4)
        res["E_open2"] = d = open_dialogue(p)
        want(d["ours"], "E: no dialogue for Samus: %r", d)
        save_here(p)
        res["E_at"] = at(t)
        res["E"] = f = facts(t.sram())
        shot(t, "E-saved")
        cm = f["committed"] or {}
        want(f["saves"] == 2 and cm.get("active") == "samus" and cm.get("samus_energy") == [E_MAX, E_MAX]
             and cm.get("soma_hp") == a0["hp_word"],
             "E: save 2 does not record both heroes (Samus %r, Soma healed to %d): %r", [E_MAX, E_MAX],
             a0["hp_word"], f)   # the lead, 2026-11-24: a save room heals both heroes (lane SW, m15 12): his 55 filled
        # ---------------- F: Samus -> Soma at the statue she just saved at; his record wins over the slot's block,
        # and the statue heals him: his HP is his maximum (his record holds 55, the castle's copy of his block 1)
        res["F_open"] = d = open_dialogue(p)
        want(d["ours"], "F: after her save the statue offers no dialogue (it retired): %r", d)
        x_samus = W.a_x(t)
        t.write(HOST_HP, 16, 1)
        res["F_swap"] = swap(p, "F Samus -> Soma", P)
        res["F_at"] = ff = at(t)
        res["F"] = f = facts(t.sram())
        shot(t, "F-soma")
        want(not ff["samus"] and ff["room"] == [0, 36] and abs(ff["x"] - x_samus) <= POS_TOL
             and ff["hp_word"] == a0["hp_word"],
             "F: Soma does not stand where she stood (x %d), healed from his record (HP %d): %r", x_samus,
             a0["hp_word"], ff)
        want(f["live"] and f["live"]["active"] == "soma" and f["saves"] == 2 and f["committed"]
             and f["committed"]["active"] == "samus", "F: the live block or the checkpoint is wrong: %r", f)
        # ---------------- G: his death -> save 2, the last save before the swap
        res["G_death"] = soma_dies(p, "G his death", P)
        p.aria_ctl(300)
        p.run(20)
        res["G_at"] = g = at(t)
        res["G"] = f = facts(t.sram())
        shot(t, "G-after-death")
        want(g["samus"] and g["room"] == [0, 36] and g["energy"][0] == E_MAX and f["live"]
             and f["live"]["active"] == "samus" and f["saves"] == 2,
             "G: his death did not return to save 2 (Samus at the statue with %d): %r %r", E_MAX, g, f)
        # ---------------- H: Samus (facing left) -> Soma, his save: both heroes in save 3
        turn(p, "LEFT")
        open_dialogue(p)
        left0 = facing_left(t)
        res["H_swap"] = swap(p, "H Samus -> Soma", P)
        res["H_turned"] = at(t)
        want(left0 and res["H_turned"]["left"] and not res["H_turned"]["samus"],
             "H: Soma does not face left as she did (%r): %r", left0, res["H_turned"])
        res["H_open"] = d = open_dialogue(p)
        want(d["ours"], "H: no dialogue for Soma after the swap: %r", d)
        save_here(p)
        res["H_at"] = h = at(t)
        res["H"] = f = facts(t.sram())
        shot(t, "H-saved")
        cm = f["committed"] or {}
        want(not h["samus"] and f["saves"] == 3 and cm.get("active") == "soma" and cm.get("soma_hp") == h["hp_word"]
             and h["hp_word"] > HP_MARK and cm.get("samus_energy") == [E_MAX, E_MAX],
             "H: save 3 does not record both heroes (Soma filled, Samus %r): %r %r", [E_MAX, E_MAX], h, f)

    try:
        body()
    finally:
        res["session"] = s.close()
        res["session"].pop("final", None)
    res["problems"] = P
    return not P, res


CHECKS = {"swap-statue": swap_statue, "swap-statue-never": lambda: swap_statue("never"),
          "swap-statue-mars": lambda: swap_statue(base=MARS_DEMO_BASE)}
