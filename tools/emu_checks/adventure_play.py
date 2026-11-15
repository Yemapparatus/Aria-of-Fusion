"""Integration (stage 3 of "save points, two files, and the front end"): the whole adventure on the image `make demo`
builds, played through the kernel's screen, both heroes, a castle save, deaths, soft resets, power cycles and the
second file. Design and results: docs/design/m1-front-end.md section 17; the play guide is part A of
docs/design/m1-crossing-prototype.md.

Every session runs in the save-chip tracer (tools/sram_trace.py: mGBA 0.10.5 with its HLE BIOS, the machine-wide
emulator lock, a 60 s limit, every chip store with its PC); a power cycle is the end of one session and a new one
over the chip it left. **Every emulated frame** goes through the tracer's `frames` command, which reports for each
frame the number of non-black and white pixels and a set of RAM words (Play below), and every frame is judged:
    - no front end of either game is ever shown: a lit frame while Fusion runs (its IRQ vector 0x03000BE8 is
      installed) must not be in Fusion's title, erase menu, file select or intro, ending, credits, demo or debug mode,
      and Fusion's game-over mode may be lit only on its first frame (the white end of Fusion's own death sequence);
      a lit frame while Aria runs must not be in Aria's logo, title, file select, intro or licence mode, and Aria's
      game-over mode must be black and must never have drawn GAME OVER (its stage stays 0);
    - every crossing (the exit trigger to the arrival's first lit frame) is black from the outgoing room's last lit
      frame on, the next lit frame is the arrival room in play in the target engine, and the black lasts at most
      BLACK_BUDGET frames; the kernel's screen never shows during a crossing, a death or a Continue;
    - a death, a Continue and a New show only black between the trigger and the room.
Proofs over each session's trace: every store owned and every chip load from RAM (sram_trace.classify); each window
(save, crossing, death, Continue, New, power-on) replayed store by store (save_checkpoint.torn_check: the checkpoint
a power-on finds after every store is the old one or the new one, a crossing, death or Continue never changes it,
the other file's checkpoint never changes); the kernel's copies land exactly in the slots each window copies into.
"Death" is each engine's own death sequence entered as its player death enters it: Aria's in-game sub-mode 2 (as
aria-checkpoint), Fusion's energy 0 (as fusion-checkpoint). Hero state is changed by play (the red soul's MP) and by
RAM pokes (crossing_progress.fusion_poke / aria_poke, mark c), so each mark is recognisable.

adventure       The demo image as it was before the hero units and stage 4's demo world (both units, the screen, no
                hero question, crossings/links-statue-loop.json: the links `make demo` used until then), blank chip.
                P1  power on: the screen, FILE 1 and FILE 2 EMPTY, no store. New on FILE 1: entry 0x0001, Samus fresh
                    in the tube room. Samus mark 1; LEFT: crossing into 03-23, a fresh Soma; Soma mark 1 and the red
                    soul; LEFT through 03-23's west door: crossing into 03-20 (Soma resumes mark 1); RIGHT into the save
                    room 03-21, to the statue, UP: Aria's own save makes the checkpoint (castle; both engines
                    committed, Fusion's committed copy = Samus's live copy of mark 1, Aria's = Soma's state).
                    Soma mark 2; LEFT out of the save room: crossing to Samus (mark 1 resumed); Samus mark 2; LEFT into
                    03-23 (Soma mark 2 resumed). Death as Soma: Continue at the statue (entry 0xFFFE), Soma as of the
                    save; LEFT out: Samus as of the save (mark 1, the whole save state compared with her state when
                    she left before the save). Samus mark 3, Fusion's soft reset: the screen (SAVED IN THE CASTLE,
                    SAVES 1); Continue: Soma and Samus as of the save again. Back to the statue (Soma mark 3): a second
                    save (SAVES 2) with the first one backed up and Samus rolled forward.
                P2  power off and on over P1's chip: the screen (SAVES 2), no store; Continue: Soma as of the second
                    save. Aria's soft reset; DOWN, New on FILE 2: Samus and Soma fresh, a save on FILE 2 (mark 4),
                    death: back at FILE 2's statue; FILE 1's checkpoint unchanged after every store. Aria's soft reset:
                    both files SAVED IN THE CASTLE; Erase FILE 2 (asks, NO first; YES): FILE 2 EMPTY, FILE 1's
                    checkpoint unchanged; Continue FILE 1: Soma as of FILE 1's second save.
                P3  power cuts, each a power-on over a chip cut at one store of P1's trace (the stores before it done,
                    the one at the cut done too: a byte is either old or new): in the middle of Aria's own write of
                    the second save; after Aria's last store and before the kernel's record write; in the middle of
                    the kernel's roll-forward copy of Samus's slot; in the middle of the death's restore. What the
                    screen says and whom Continue brings back is compared with the model (savelayout.checkpoint).
adventure-mars  P1 and P2 on the MARS demo (`make demo-mars`, byte for byte); skipped without the MARS patch.
adventure-station  The mirror with the save on the station side. The demo's Fusion side has no save point a player can
                reach (none on foot from the tube room on either base), so this check uses the Fusion track's test
                data: arrival 0x0003 (Sector 1 save room 19) reached with the front-probe test unit's hand-over (a
                teleport; the image is the demo plus that unit). New, Samus mark 1, LEFT (Soma mark 1), RIGHT back,
                hand-over to the save room, a station save (both committed); Samus mark 2, the tube, Soma resumes
                mark 1, Soma mark 2, back; death as Samus: Continue on the save pad as of the save; LEFT: Soma as of
                the save; Aria's soft reset: the screen (SAVED AT A STATION); Continue: Samus on the pad. Power off and
                on: Continue: Samus on the pad as of the save.
Mutations (each run with its own --out, docs/design/m1-front-end.md section 17): AOF_TEST_MUTATE=a-gameover-off (Aria's
game-over word back to vanilla), f-softreset-off, f-softreset-off,f-title-off (Fusion's title shown), k-copy-off, k-recover-off, check:adventure-default-links (the
default links: no way to the statue), check:adventure-budget-10 (a 10-frame crossing budget) for adventure;
f-death-off for adventure-station.
Emulator only. Nothing here says anything about hardware.
"""
import hashlib
import os

from . import _common as C
from . import aria_crossing as AC
from . import aria_save as AS
from . import frontend_common as F
from . import fusion_save as FS
from .crossing_progress import EXTRA_SAVE_STATE, aria_poke, aria_room_request, fusion_poke  # noqa: F401
from .save_checkpoint import aria_copy_ok, copy_offsets, span, torn_check

import savelayout  # noqa: E402
import sram_trace as T  # noqa: E402

# The demo's links of before stage 4 (the statue loop: tube room, 03-23, 03-20, the save room 03-21). The demos now use
# crossings/links-demo.json (docs/design/m4-demo-world.md; walked by heroes_play); these checks are about the front
# end and the checkpoint, and keep the links they were written on.
DEMO_LINKS = "crossings/links-statue-loop.json"
BLACK_BUDGET = 60                     # frames of black a crossing may show (the lead's "about one second")
F_VEC = 0x03000BE8                    # Fusion's IRQ handler (IWRAM copy of its ROM code), at 0x03007FFC
A_VECS = (0x03003CD0, 0x088000FC)     # Aria's IRQ handler in IWRAM, and its start-up's handler in (image) ROM
F_FORBID = {0: "title", 6: "erase menu", 7: "file select / intro", 9: "ending", 11: "credits", 12: "demo",
            14: "debug"}
F_GAME_OVER = 8
A_FORBID = {0: "Konami logo", 1: "title", 2: "file select", 7: "intro", 12: "licence logo"}
A_GAME_OVER = 5
A_SUB = 0x02000065
ARRIVAL_0320 = 0x8003                 # aria/dance-hall-03-20 (links-statue-loop: 03-23 west door ->)
START, CONTINUE_A, CONTINUE_F = 0x0001, 0x8000 | F.LOCAL_CONTINUE, F.LOCAL_CONTINUE
SAVE_ROOM = (3, 21)
# The Fusion base `make demo-mars` builds on (Makefile DEMO_MARS_BASE): MARS with the demo seed, so adventure-mars
# tests the image the lead plays.
MARS_DEMO_BASE = "mars-demo"
WATCH = [("vec", 0x03007FFC, 32), ("f_mode", F.F_MODE, 16), ("a_gs", C.A_GS, 8), ("a_stage", AC.A_STAGE, 8),
         ("a_frame", C.A_FRAME, 32), ("kfront", F.KFRONT_RAM, 32), ("a_menu", C.A_MENU, 8), ("f_sub", FS.SUB1, 16),
         ("f_room", FS.ROOM, 8), ("a_room", C.A_ROOM, 32), ("tok", F.TOKEN, 32), ("f_exit", FS.XING_EXIT, 32)]
NAMES = [w[0] for w in WATCH]


def engine_of(r):
    if r["kfront"] == F.KFRONT_MAGIC:
        return "screen"
    if r["vec"] in A_VECS:
        return "aria"
    if r["vec"] == F_VEC:
        return "fusion"
    return "kernel"


def token_of(r):
    c, lo, hi = r["tok"] & 0xFF, (r["tok"] >> 8) & 0xFF, (r["tok"] >> 16) & 0xFF
    aid = lo | hi << 8
    return aid if c == C.token_check(aid) and aid not in (0, 0xFFFF) else None


class Play:
    """A tracer session where every frame is run through `frames` and judged. log: every frame's row."""

    def __init__(self, t, problems):
        self.t, self.P = t, problems
        self.log, self.violations = [], []
        self.prev = None

    # -- running
    def step(self, n, stop=None):
        rows, met = self.t.frames(n, [(a, b) for _, a, b in WATCH], stop)
        out = []
        for x in rows:
            r = dict(zip(NAMES, x["v"]))
            r["frame"], r["lit"], r["white"] = x["frame"], x["lit"], x["white"]
            r["engine"] = engine_of(r)
            r["token"] = token_of(r)
            self._judge(r)
            out.append(r)
        self.log.extend(out)
        return out, met

    def run(self, n):
        return self.step(n)[0]

    def keys(self, k):
        self.t.keys(k)

    def press(self, k, hold=3, release=6):
        self.t.keys(k)
        rows = self.run(hold)
        self.t.keys("none")
        return rows + self.run(release)

    def until(self, pred, maxf):
        """Frame by frame until pred(row) holds; (rows, the row that met it or None)."""
        rows = []
        for _ in range(maxf):
            r = self.run(1)[0]
            rows.append(r)
            if pred(r):
                return rows, r
        return rows, None

    def frame(self):
        return self.log[-1]["frame"] if self.log else 0

    # -- the per-frame rules
    def _judge(self, r):
        e, prev = r["engine"], self.prev
        bad = None
        if e == "fusion" and r["lit"]:
            if r["f_mode"] in F_FORBID:
                bad = "Fusion's %s shown" % F_FORBID[r["f_mode"]]
            elif r["f_mode"] == F_GAME_OVER and prev and prev["engine"] == "fusion" and prev["f_mode"] == F_GAME_OVER:
                bad = "Fusion's game-over screen shown"
        if e == "aria" and r["a_frame"] > 0:
            if r["a_gs"] in A_FORBID and r["lit"]:
                bad = "Aria's %s shown" % A_FORBID[r["a_gs"]]
            elif r["a_gs"] == A_GAME_OVER and (r["a_stage"] != 0 or r["lit"]):
                bad = "Aria's GAME OVER drawn or shown (stage %d, %d lit pixels)" % (r["a_stage"], r["lit"])
        if bad:
            self.violations.append((r["frame"], bad))
        self.prev = r

    # -- state of the heroes
    def aria_ctl(self, maxf=600):
        rows, r = self.until(lambda r: AS.controllable(self.t), maxf)
        return r and r["frame"]

    def fusion_playing(self, maxf=600):
        rows, r = self.until(lambda r: r["engine"] == "fusion" and r["f_mode"] == 1 and r["f_sub"] == 2, maxf)
        return r and r["frame"]


def judge_window(rows, start_engine, dst, what, P, allow_screen=False):
    """A trigger-to-room window (a crossing, a death, a Continue, New): from the first black frame on, every frame is
    black until the first lit frame after the hand-over, which must be dst in play; the black lasts at most
    BLACK_BUDGET frames for a crossing. Returns the facts."""
    ho = next((i for i, r in enumerate(rows) if r["token"] is not None), None)
    f = {"frames": len(rows), "entry": None if ho is None else "0x%04X" % rows[ho]["token"]}
    if ho is None:
        P.append("%s: no hand-over" % what)
        return f
    lit_after = next((i for i in range(ho, len(rows)) if rows[i]["lit"] and rows[i]["engine"] != "screen"), None)
    b0 = next((i for i in range(0, ho + 1) if rows[i]["lit"] == 0), None)
    if lit_after is None or b0 is None:
        P.append("%s: no black or no lit room afterwards (black %r, lit %r)" % (what, b0, lit_after))
        return f
    lit = rows[lit_after]
    f.update({"first_black": rows[b0]["frame"], "handover": rows[ho]["frame"], "first_lit": lit["frame"],
              "black_frames": lit_after - b0, "trigger_to_first_lit": lit_after + 1})
    nonblack = [r["frame"] for r in rows[b0:lit_after] if r["lit"]]
    if nonblack:
        P.append("%s: lit frames inside the black: %r" % (what, nonblack[:5]))
    ok_dst = (lit["engine"] == "fusion" and lit["f_mode"] == 1) if dst == "fusion" else \
        (lit["engine"] == "aria" and lit["a_gs"] == AS.GS_IN_GAME)
    if not ok_dst:
        P.append("%s: the first lit frame is not %s in play (%r)" % (what, dst, {k: lit[k] for k in (
            "engine", "f_mode", "a_gs", "lit")}))
    budget = 10 if C.check_mutation("adventure-budget-10") else BLACK_BUDGET
    if start_engine is not None and f["black_frames"] > budget:
        P.append("%s: %d black frames, over the budget of %d" % (what, f["black_frames"], budget))
    if not allow_screen and any(r["engine"] == "screen" for r in rows[ho:]):
        P.append("%s: the kernel's screen showed" % what)
    return f


class Session:
    """Bookkeeping for one tracer session: windows by frame range, judged after the session."""

    def __init__(self, out, tag, img, info, chip, P):
        self.out, self.tag, self.img, self.info, self.chip0, self.P = out, tag, img, info, chip, P
        self.windows = []          # (name, frame from, frame to, chip before, chip after, file, kind, copies)
        self.t = None

    def open(self, keys=None):
        self.t = T.Tracer(self.img, os.path.join(self.out, "tmp"))
        self.t.sram_load(self.chip0)
        if keys:
            self.t.keys(keys)
        self.t.cmd("reset")
        self.t.clear_trace()
        self.play = Play(self.t, self.P)
        return self.play

    def window(self, name, f0, chip0, kind, f=0, copies=frozenset()):
        """kind: "change" (the checkpoint must change: a save), "same" (it must not), "any"."""
        self.windows.append([name, f0, self.play.frame(), chip0, self.t.sram(), f, kind, copies])

    def close(self):
        t = self.t
        path = os.path.join(self.out, self.tag + ".csv")
        n = t.save_trace(path)
        reads = t.reads()
        final = t.sram()
        t.shot(os.path.join(self.out, self.tag + "-end.png"))
        t.close()
        events = T.read_trace(path)
        W = T.writers(self.info)
        own = T.classify(events, W, F.S, self.chip0, final, reads)
        res = {"stores": n, "frames": self.play.frame(), "frames_judged": len(self.play.log),
               "violations": self.play.violations[:20], "ownership": {k: own.get(k) for k in (
                   "violations", "first_violations", "by_writer", "loads_from_rom", "ok")}}
        if self.play.violations:
            self.P.append("%s: %d frames broke the rules, first %r" % (self.tag, len(self.play.violations),
                                                                      self.play.violations[:3]))
        if res["frames_judged"] != res["frames"]:
            self.P.append("%s: %d frames emulated but %d judged" % (self.tag, res["frames"], res["frames_judged"]))
        if not own["ok"]:
            self.P.append("%s: ownership %r" % (self.tag, own["first_violations"][:3] or own.get("loads_from_rom")))
        res["windows"] = {}
        for name, f0, f1, c0, c1, fl, kind, copies in self.windows:
            ev = [e for e in events if f0 <= e["frame"] < f1]
            offs = copy_offsets(ev, W)
            if kind == "first-record":
                # a blank chip has no record: the first one (both files) cannot be judged as "old or new"
                res["windows"][name] = {"frames": [f0, f1], "stores": len(ev), "kernel_copy": span(offs),
                                        "record_before": F.S.parse_directory(c0)[0] is not None}
                if set(offs) != set(copies):
                    self.P.append("%s %s: kernel-copy stores %r" % (self.tag, name, span(offs)))
                continue
            tc = torn_check(ev, c0, c1, fl)
            res["windows"][name] = {"frames": [f0, f1], "torn": tc, "kernel_copy": span(offs)}
            if tc["bad"] or not tc["replay_ends_at_the_real_chip"]:
                self.P.append("%s %s: %d stores leave a checkpoint that is neither the old nor the new one (or the "
                              "replay does not end at the chip): %r" % (self.tag, name, tc["bad"], tc["first_bad"]))
            if kind == "same" and tc["old_differs_from_new"]:
                self.P.append("%s %s: the checkpoint changed" % (self.tag, name))
            if kind == "change" and not tc["old_differs_from_new"]:
                self.P.append("%s %s: the checkpoint did not change" % (self.tag, name))
            if set(offs) != set(copies):
                self.P.append("%s %s: kernel-copy stores %r, expected %r" % (self.tag, name, span(offs),
                                                                            span(sorted(copies))))
        res["events"] = events
        res["final"] = final
        with open(os.path.join(self.out, self.tag + ".sav"), "wb") as fh:
            fh.write(final)
        if own["ok"]:
            os.remove(path)
        return res


def rng(s):
    return set(range(s[0], s[0] + s[1]))


def restore_copies(f):
    """What a restore (death, Continue) copies into: both live slots of file f and Aria's lock byte."""
    S = F.S
    return frozenset(rng(S.slot(0, f, True)) | rng(S.slot(1, f, True)) | {S.aria_lock})


def screen_files(p):
    """The screen's two file blocks as text: {1: [lines], 2: [lines]}."""
    rows, _ = F.screen(p.t)
    out, cur = {}, None
    for line in rows:
        s = line.strip().lstrip(">").strip()
        if s in ("FILE 1", "FILE 2"):
            cur = int(s[5])
            out[cur] = []
        elif cur and s and not s.startswith("A:") and "ERASED" not in s:
            out[cur].append(s)
    return out, rows


class Heroes:
    """The state the check expects of each hero, and the means to compare."""

    def __init__(self, base, S):
        self.base, self.S = base, S
        self.extra = EXTRA_SAVE_STATE.get(C.base_like(base), ())

    def samus_snapshot(self, t):
        # On the MARS family the per-area tank lists of vanilla's save do not exist: MARS's own saved array is in
        # self.extra (EXTRA_SAVE_STATE), and the vanilla count bytes mean something else there.
        return FS.snapshot(t, self.extra, vanilla_tanks=C.base_like(self.base) != "mars")

    def soma_vs_slot(self, t, chip, f):
        """Soma's save state in RAM against Aria's committed slot of file f: the differing ranges outside the play
        time (and the position fields, compared separately)."""
        a, n = self.S.slot(1, f, False)
        return AS.state_diff(AS.save_state(t), chip[a:a + n])


# ---------------------------------------------------------------- the play steps

def pass_title(p):
    """m6: on from the title to the files with START, every key released first. The level it was on."""
    st = F.state(p.t)
    if st and st["level"] == "title":
        p.keys("none")
        p.run(2)
        p.press("START", 2, 3)
        p.until(lambda _: (F.state(p.t) or {}).get("level") == "files", 60)
        p.run(2)
    return st and st["level"]


def wait_screen(p, maxf=200):
    """Until the screen is up, then on past the title to the files (m6: START, every key released first)."""
    rows, r = p.until(lambda r: r["engine"] == "screen", maxf)
    p.run(3)
    if r:
        pass_title(p)
    return r and r["frame"]


def choose(p, *keys):
    for k in keys:
        p.press(k, 2, 4)


def launch(p, dst, what, P, key="A", maxf=700):
    """Press `key` on the screen (the choice that launches), then run to the room lit in dst; judged."""
    p.keys(key)
    rows = p.run(2)
    p.keys("none")
    more, _ = p.until(lambda r: r["token"] is not None, 60)
    rows += more
    more, _ = p.until(lambda r: r["lit"] and r["engine"] == dst and (
        r["f_mode"] == 1 if dst == "fusion" else r["a_gs"] == AS.GS_IN_GAME), maxf)
    rows += more
    return judge_window(rows, None, dst, what, P, allow_screen=True)


def tube_to_castle(p, what, P, cap=None):
    """Samus in the tube room: LEFT until Soma's room is lit (released then, so he stays in 03-23). cap: take Samus's
    snapshot one frame after the exit trigger."""
    t = p.t
    p.keys("LEFT")
    rows, r = p.until(lambda r: r["engine"] == "fusion" and (r["f_exit"] >> 16) == 1, 400)
    snap = None
    if r is not None:
        rows += p.run(1)
        if cap:
            snap = cap(t)
    more, r = p.until(lambda r: r["lit"] and r["engine"] == "aria" and r["a_gs"] == AS.GS_IN_GAME, 300)
    rows += more
    p.keys("none")
    f = judge_window(rows, "fusion", "aria", what, P)
    f["control"] = p.aria_ctl()
    return f, snap


def castle_to_tube(p, key, what, P, cap=None):
    """Soma at an exit (03-23 door 1 with RIGHT, the save room's door with LEFT): hold until Samus's room is lit;
    cap: Samus's snapshot at the arrival's first room load (fading in, before the timer runs)."""
    t = p.t
    p.keys(key)
    rows, r = p.until(lambda r: r["token"] is not None, 400)
    more, r = p.until(lambda r: r["engine"] == "fusion" and r["f_mode"] == 1 and r["f_sub"] == FS.SUB_DOOR_TRANSITION
                      and r["f_room"] == FS.TUBE[1] and r["f_exit"] == 0, 300)
    rows += more
    snap = cap(t) if (cap and r is not None) else None
    more, _ = p.until(lambda r: r["lit"] and r["engine"] == "fusion", 200)
    rows += more
    p.keys("none")
    f = judge_window(rows, "aria", "fusion", what, P)
    f["playing"] = p.fusion_playing()
    p.run(10)
    return f, snap


def west_door(p, what, P):
    """Soma in 03-23: LEFT through its west door (links-statue-loop: a crossing into 03-20); released at the lit
    room."""
    p.keys("LEFT")
    rows, _ = p.until(lambda r: r["token"] is not None, 400)
    more, _ = p.until(lambda r: r["engine"] == "aria" and r["a_frame"] > 0 and r["a_gs"] == AS.GS_IN_GAME
                      and r["lit"], 300)
    rows += more
    p.keys("none")
    f = judge_window(rows, "aria", "aria", what, P)
    f["control"] = p.aria_ctl()
    f["room"] = AS.facts(p.t)["cur_sector_room"]
    return f


def to_statue(p, P, what):
    """From 03-20 (right edge): RIGHT through the ordinary door into the save room 03-21, on to the statue."""
    t = p.t
    p.keys("RIGHT")
    p.until(lambda r: r["a_menu"] == 3, 200)
    p.until(lambda r: r["a_menu"] == 1, 200)
    rows, r = p.until(lambda r: AC.sx(t.read(AC.P + 0x42, 16)) >= 116, 300)
    p.keys("none")
    p.run(15)
    ok = r is not None and AS.facts(t)["cur_sector_room"] == list(SAVE_ROOM)
    if not ok:
        P.append("%s: Soma did not reach the statue (%r)" % (what, AS.facts(t)))
    return ok


def statue_save(p):
    """At the statue: UP, then A through Aria's own save prompts, until Soma can move again."""
    t = p.t
    p.press("UP", 4, 20)
    for _ in range(12):
        p.run(30)
        if t.read(C.A_LOCK, 8) != 0:
            p.press("A", 4, 20)
    return p.aria_ctl(1200)


def soma_dies(p, what, P, dst="aria", maxf=900):
    """Aria's own death sequence (sub-mode 2), then black until the room is lit (dst)."""
    t = p.t
    t.write(A_SUB, 8, 0)
    t.write(C.A_MENU, 8, 2)
    rows, _ = p.until(lambda r: r["engine"] == "aria" and r["a_gs"] == A_GAME_OVER, 600)
    go = len(rows)
    more, _ = p.until(lambda r: r["token"] is not None, 60)
    rows += more
    more, _ = p.until(lambda r: r["lit"] and r["engine"] == dst and (
        r["a_gs"] == AS.GS_IN_GAME if dst == "aria" else r["f_mode"] == 1), maxf)
    rows += more
    f = judge_window(rows[go - 1:], None, dst, what, P)
    f["death_sequence_frames"] = go
    return f


def samus_dies(p, what, P, dst="fusion"):
    t = p.t
    t.write(FS.ENERGY, 16, 0)
    rows, _ = p.until(lambda r: r["engine"] == "fusion" and r["f_mode"] == F_GAME_OVER, 600)
    go = len(rows)
    more, _ = p.until(lambda r: r["token"] is not None, 60)
    rows += more
    more, _ = p.until(lambda r: r["lit"] and r["engine"] == dst and (
        r["a_gs"] == AS.GS_IN_GAME if dst == "aria" else r["f_mode"] == 1), 900)
    rows += more
    f = judge_window(rows[go:], None, dst, what, P)
    f["death_sequence_frames"] = go
    return f


def soft_reset(p, engine, what, P):
    """The engine's own soft-reset chord until the kernel's screen; every frame from the chord on black until it. The
    screen must open on its title (m6), which is then passed to the files."""
    if engine == "aria":
        p.keys("A+B+SELECT")
        p.run(3)
    p.keys("A+B+START+SELECT")
    rows, r = p.until(lambda r: r["engine"] == "screen" and r["lit"], 200)
    p.keys("none")
    rows += p.run(6)
    st = F.state(p.t)
    # from the frame after the chord's first frame to the screen: black (the last game frame may still be lit)
    n = next((i for i, x in enumerate(rows) if x["engine"] == "screen"), None)
    lit = [x["frame"] for x in rows[2:n] if x["lit"]] if n else ["never"]
    f = {"screen_after": None if n is None else n, "request": st and st["request"]}
    if r is None or lit:
        P.append("%s: no clean way to the screen (lit %r)" % (what, lit[:5]))
    f["opened_on"] = pass_title(p)               # m6: the title, which the chord held through it did not pass
    if f["opened_on"] != "title":
        P.append("%s: the screen opened on %r, not the title" % (what, f["opened_on"]))
    return f


# ---------------------------------------------------------------- the adventure (sessions P1, P2, P3)

def adventure(base=None):
    name = "adventure" + C.base_suffix(base)
    na = C.base_unavailable(base)
    if na:
        return na
    out = C.out_dir(name)
    S = F.S
    P, res = [], {}
    links = "crossings/links.json" if C.check_mutation("adventure-default-links") else DEMO_LINKS
    img, info = C.build_variant("adventure-demo" + C.base_suffix(base) + ("-default-links" if links != DEMO_LINKS
                                                                          else ""),
                                units="all", front_end=True, links=links, **C.base_opts(base))
    with open(img, "rb") as fh:
        res["image_sha1"] = hashlib.sha1(fh.read()).hexdigest()
    res["links"] = info.get("links")
    H = Heroes(base, S)
    fl0, fc0, al0, ac0 = S.slot(0, 0, True), S.slot(0, 0, False), S.slot(1, 0, True), S.slot(1, 0, False)
    keep = {}

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    def soma_as_saved(p, chip, f, tag, px):
        d = H.soma_vs_slot(p.t, chip, f)
        timer_only = all(AS.excluded(int(x[:10], 16)) for x in d)
        fa = AS.facts(p.t)
        ok = timer_only and fa["player_px"] == px and fa["cur_sector_room"] == list(SAVE_ROOM)
        want(ok, "%s: Soma is not as of the save (differs %r, at %r %r)", tag, d[:5], fa["cur_sector_room"],
             fa["player_px"])
        return {"differs_outside_time_and_position": [x for x in d if not AS.excluded(int(x[:10], 16))],
                "gold": fa["gold"], "px": fa["player_px"], "room": fa["cur_sector_room"]}

    # ---------------- P1
    s1 = Session(out, "P1", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s1.open()
    t = p.t
    r1 = res["P1"] = {}
    try:
        c = t.sram()
        r1["screen_up"] = wait_screen(p)
        files, rows = screen_files(p)
        r1["screen"] = files
        want(files.get(1) == ["EMPTY"] and files.get(2) == ["EMPTY"], "P1: the first screen says %r", rows)
        s1.window("power-on", 0, c, "same")
        # New on FILE 1
        choose(p, "A")
        want((F.state(t) or {}).get("options") == ["NEW"], "P1: an empty file does not offer NEW only")
        c, f0 = t.sram(), p.frame()
        r1["new"] = launch(p, "fusion", "P1 New", P)
        want(r1["new"]["entry"] == "0x%04X" % START, "P1: New entered %r", r1["new"]["entry"])
        p.fusion_playing()
        p.run(20)
        r1["samus_new"] = FS.sample(t)
        s1.window("new", f0, c, "first-record")
        want(S.parse_directory(t.sram())[0]["flags"][0] == 1, "P1: New did not make an adventure in FILE 1")
        # Samus mark 1, crossing into the castle
        r1["samus_mark1"] = fusion_poke(t, 1, base)
        p.run(2)
        c, f0 = t.sram(), p.frame()
        r1["x1"], samus_left = tube_to_castle(p, "P1 tube -> 03-23", P, H.samus_snapshot)
        s1.window("crossing-1", f0, c, "same")
        r1["soma_fresh"] = AS.facts(t)
        want(AS.fresh(r1["soma_fresh"]), "P1: Soma is not fresh at the first crossing: %r", r1["soma_fresh"])
        # Soma mark 1 and the red soul
        r1["soma_mark1"] = aria_poke(t, 1)
        mp0 = t.read(AS.MP, 16)
        p.keys("UP+B")
        p.run(3)
        p.keys("none")
        p.run(40)
        r1["mp_spent"] = mp0 - t.read(AS.MP, 16)
        want(r1["mp_spent"] > 0, "P1: the red soul spent no MP")
        # the west door: into 03-20; the save room; the statue save
        c, f0 = t.sram(), p.frame()
        r1["x2"] = west_door(p, "P1 03-23 west -> 03-20", P)
        s1.window("crossing-2", f0, c, "same")
        want(r1["x2"]["entry"] == "0x%04X" % ARRIVAL_0320 and r1["x2"]["room"] == [3, 20],
             "P1: the west door did not lead into 03-20: %r", r1["x2"])
        want(t.read(AS.GOLD) == r1["soma_mark1"]["gold"], "P1: Soma did not resume mark 1 in 03-20")
        to_statue(p, P, "P1")
        c, f0 = t.sram(), p.frame()
        r1["save1_control"] = statue_save(p)
        c1 = t.sram()
        s1.window("save-1", f0, c, "change", copies=frozenset(rng(fc0)))
        d = S.parse_directory(c1)[0]
        r1["save1_directory"] = d
        want(d["flags"][0] == 7 and d["committed"][0] == 3 and d["saves"][0] == 1 and d["pending"] == 0,
             "P1: the statue save did not make the checkpoint: %r", d)
        want(c1[fc0[0]:fc0[0] + fc0[1]] == c[fl0[0]:fl0[0] + fl0[1]],
             "P1: Fusion's committed copy is not Samus's live copy")
        statue_px = AS.facts(t)["player_px"]
        r1["statue_px"] = statue_px
        r1["after_save1"] = soma_as_saved(p, c1, 0, "P1 save 1", statue_px)
        keep["ck1"] = S.checkpoint(c1, 0)
        # change both: Soma mark 2, out to Samus (mark 1 resumed), Samus mark 2, back to the castle (mark 2 resumed)
        r1["soma_mark2"] = aria_poke(t, 2)
        c, f0 = t.sram(), p.frame()
        r1["x3"], _ = castle_to_tube(p, "LEFT", "P1 save room -> tube", P)
        s1.window("crossing-3", f0, c, "same")
        r1["samus_back"] = FS.sample(t)
        want(r1["samus_back"]["energy"] == r1["samus_mark1"]["energy"], "P1: Samus did not resume mark 1")
        r1["samus_mark2"] = fusion_poke(t, 2, base)
        p.run(2)
        c, f0 = t.sram(), p.frame()
        r1["x4"], _ = tube_to_castle(p, "P1 tube -> 03-23 (2)", P)
        s1.window("crossing-4", f0, c, "same")
        want(t.read(AS.GOLD) == r1["soma_mark2"]["gold"], "P1: Soma did not resume mark 2")
        # death as Soma
        c, f0 = t.sram(), p.frame()
        r1["death"] = soma_dies(p, "P1 death (Soma)", P)
        p.aria_ctl()
        p.run(10)
        cd = t.sram()
        s1.window("death", f0, c, "same", copies=restore_copies(0))
        keep["death_window"] = (f0, p.frame(), c)
        want(r1["death"]["entry"] == "0x%04X" % CONTINUE_A, "P1: the death entered %r", r1["death"]["entry"])
        r1["after_death"] = soma_as_saved(p, cd, 0, "P1 death", statue_px)
        want(r1["after_death"]["gold"] == r1["soma_mark1"]["gold"], "P1: Soma's gold after the death %r",
             r1["after_death"]["gold"])
        # Samus as of the save
        c, f0 = t.sram(), p.frame()
        r1["x5"], samus_now = castle_to_tube(p, "LEFT", "P1 save room -> tube after the death", P, H.samus_snapshot)
        s1.window("crossing-5", f0, c, "same")
        r1["samus_after_death_differs"] = FS.state_diff(samus_left, samus_now) if samus_now else ["not captured"]
        want(not r1["samus_after_death_differs"], "P1: Samus after the death is not as of the save: %r",
             r1["samus_after_death_differs"])
        # Samus mark 3, Fusion's soft reset, the screen, Continue
        fusion_poke(t, 3, base)
        p.run(2)
        c, f0 = t.sram(), p.frame()
        r1["reset_fusion"] = soft_reset(p, "fusion", "P1 Fusion soft reset", P)
        s1.window("soft-reset", f0, c, "same")
        want(c == t.sram(), "P1: the soft reset stored to the chip")
        files, rows = screen_files(p)
        r1["screen_after_reset"] = files
        want(files.get(1) == ["SAVED IN THE CASTLE", "SAVES 1"], "P1: the screen after the reset says %r", rows)
        choose(p, "A")
        want((F.state(t) or {}).get("options", [None])[0] == "CONTINUE", "P1: no CONTINUE offered")
        c, f0 = t.sram(), p.frame()
        r1["continue"] = launch(p, "aria", "P1 Continue", P)
        p.aria_ctl()
        p.run(10)
        s1.window("continue", f0, c, "same", copies=restore_copies(0))
        want(r1["continue"]["entry"] == "0x%04X" % CONTINUE_A, "P1: Continue entered %r", r1["continue"]["entry"])
        r1["after_continue"] = soma_as_saved(p, t.sram(), 0, "P1 Continue", statue_px)
        c, f0 = t.sram(), p.frame()
        r1["x6"], samus_now = castle_to_tube(p, "LEFT", "P1 save room -> tube after Continue", P, H.samus_snapshot)
        s1.window("crossing-6", f0, c, "same")
        r1["samus_after_continue_differs"] = FS.state_diff(samus_left, samus_now) if samus_now else ["not captured"]
        want(not r1["samus_after_continue_differs"], "P1: Samus after Continue is not as of the save: %r",
             r1["samus_after_continue_differs"])
        # back to the statue: a second save with a backup of the first and Samus rolled forward
        c, f0 = t.sram(), p.frame()
        r1["x7"], _ = tube_to_castle(p, "P1 tube -> 03-23 (3)", P)
        r1["x8"] = west_door(p, "P1 03-23 west -> 03-20 (2)", P)
        s1.window("crossing-7-8", f0, c, "same")
        to_statue(p, P, "P1 (2)")
        r1["soma_mark3"] = aria_poke(t, 3)
        c, f0 = t.sram(), p.frame()
        r1["save2_control"] = statue_save(p)
        c2 = t.sram()
        s1.window("save-2", f0, c, "change", copies=frozenset(rng(al0) | {S.aria_lock} | rng(fc0)))
        keep["save2_window"] = (f0, p.frame(), c)
        d = S.parse_directory(c2)[0]
        r1["save2_directory"] = d
        want(d["flags"][0] == 7 and d["saves"][0] == 2 and d["pending"] == 0, "P1: the second save: %r", d)
        r1["after_save2"] = soma_as_saved(p, c2, 0, "P1 save 2", statue_px)
        keep["ck2"] = S.checkpoint(c2, 0)
    finally:
        r1["session"] = s1.close()
    ev1 = r1["session"].pop("events")
    chip1 = r1["session"].pop("final")

    # ---------------- P2: power off and on, the second file, Erase
    s2 = Session(out, "P2", img, info, chip1, P)
    p = s2.open()
    t = p.t
    r2 = res["P2"] = {}
    try:
        c = t.sram()
        wait_screen(p)
        files, rows = screen_files(p)
        r2["screen"] = files
        want(files.get(1) == ["SAVED IN THE CASTLE", "SAVES 2"] and files.get(2) == ["EMPTY"],
             "P2: the screen at power-on says %r", rows)
        want(c == t.sram(), "P2: the power-on stored to the chip")
        s2.window("power-on", 0, c, "same")
        choose(p, "A")
        c, f0 = t.sram(), p.frame()
        r2["continue"] = launch(p, "aria", "P2 Continue", P)
        p.aria_ctl()
        p.run(10)
        s2.window("continue", f0, c, "same", copies=restore_copies(0))
        r2["after_continue"] = soma_as_saved(p, t.sram(), 0, "P2 Continue", r1.get("statue_px"))
        want(r2["after_continue"]["gold"] == r1.get("soma_mark3", {}).get("gold"), "P2: Soma's gold %r",
             r2["after_continue"]["gold"])
        # a second adventure on FILE 2
        c, f0 = t.sram(), p.frame()
        r2["reset_aria"] = soft_reset(p, "aria", "P2 Aria soft reset", P)
        s2.window("soft-reset", f0, c, "same")
        choose(p, "DOWN", "A")
        st = F.state(t) or {}
        want(st.get("file") == 1 and st.get("options") == ["NEW"], "P2: FILE 2 does not offer NEW: %r", st)
        c, f0 = t.sram(), p.frame()
        r2["new2"] = launch(p, "fusion", "P2 New on FILE 2", P)
        p.fusion_playing()
        p.run(20)
        s2.window("new-2", f0, c, "any", f=1)
        d = S.parse_directory(t.sram())[0]
        want(d["active"] == 1 and d["flags"][1] == 1, "P2: New on FILE 2 gave %r", d)
        r2["samus_new2"] = FS.sample(t)
        want(r2["samus_new2"]["energy"] == r1.get("samus_new", {}).get("energy"), "P2: Samus is not fresh on FILE 2")
        fusion_poke(t, 4, base)
        p.run(2)
        c, f0 = t.sram(), p.frame()
        r2["x1"], _ = tube_to_castle(p, "P2 tube -> 03-23", P)
        want(AS.fresh(AS.facts(t)), "P2: Soma is not fresh on FILE 2")
        r2["soma_mark4"] = aria_poke(t, 4)
        r2["x2"] = west_door(p, "P2 03-23 west -> 03-20", P)
        s2.window("crossings-2", f0, c, "same", f=1)
        to_statue(p, P, "P2")
        c, f0 = t.sram(), p.frame()
        statue_save(p)
        c3 = t.sram()
        fc1 = S.slot(0, 1, False)
        s2.window("save-file2", f0, c, "change", f=1, copies=frozenset(rng(fc1)))
        d = S.parse_directory(c3)[0]
        r2["save_directory"] = d
        want(d["flags"][1] == 7 and d["saves"][1] == 1 and d["flags"][0] == 7 and d["saves"][0] == 2,
             "P2: FILE 2's save: %r", d)
        want(S.checkpoint(c3, 0) == keep.get("ck2"), "P2: FILE 1's checkpoint changed with FILE 2's save")
        aria_poke(t, 5)
        c, f0 = t.sram(), p.frame()
        r2["death"] = soma_dies(p, "P2 death on FILE 2", P)
        p.aria_ctl()
        p.run(10)
        s2.window("death-file2", f0, c, "same", f=1, copies=restore_copies(1))
        r2["after_death"] = soma_as_saved(p, t.sram(), 1, "P2 death on FILE 2", r1.get("statue_px"))
        want(r2["after_death"]["gold"] == r2["soma_mark4"]["gold"], "P2: FILE 2's Soma after the death")
        # Aria's soft reset; Erase FILE 2
        c, f0 = t.sram(), p.frame()
        r2["reset_aria_2"] = soft_reset(p, "aria", "P2 Aria soft reset (2)", P)
        files, rows = screen_files(p)
        r2["screen_two_files"] = files
        want(files.get(1) == ["SAVED IN THE CASTLE", "SAVES 2"] and files.get(2) == ["SAVED IN THE CASTLE",
                                                                                     "SAVES 1"],
             "P2: the screen with two adventures says %r", rows)
        choose(p, "DOWN", "A", "DOWN", "DOWN")
        st = F.state(t) or {}
        want(st.get("options") == ["CONTINUE", "NEW", "ERASE"] and st.get("cursor") == 2,
             "P2: not on ERASE: %r", st)
        choose(p, "A")
        st = F.state(t) or {}
        r2["erase_question"] = {"level": st.get("level"), "cursor": st.get("cursor")}
        want(st.get("level") == "confirm" and st.get("cursor") == 0, "P2: Erase does not ask with NO first: %r", st)
        choose(p, "RIGHT", "A")
        p.run(4)
        files, rows = screen_files(p)
        r2["screen_after_erase"] = files
        ce = t.sram()
        s2.window("erase", f0, c, "change", f=1)
        d = S.parse_directory(ce)[0]
        want(files.get(2) == ["EMPTY"] and d["flags"][1] == 0 and any("ERASED" in x for x in rows),
             "P2: FILE 2 not erased: %r %r", rows, d)
        want(S.checkpoint(ce, 0) == keep.get("ck2"), "P2: FILE 1's checkpoint changed with the erase")
        choose(p, "UP", "A")
        c, f0 = t.sram(), p.frame()
        r2["continue_file1"] = launch(p, "aria", "P2 Continue FILE 1 after the erase", P)
        p.aria_ctl()
        p.run(10)
        s2.window("continue-file1", f0, c, "same", copies=restore_copies(0))
        r2["after_continue_file1"] = soma_as_saved(p, t.sram(), 0, "P2 Continue FILE 1", r1.get("statue_px"))
        want(r2["after_continue_file1"]["gold"] == r1.get("soma_mark3", {}).get("gold"),
             "P2: FILE 1's Soma after the erase of FILE 2")
    finally:
        r2["session"] = s2.close()
    r2["session"].pop("events")
    r2["session"].pop("final")

    # ---------------- P3: power cuts (vanilla only)
    if base in (None, "vanilla"):
        res["P3"] = power_cuts(out, img, info, ev1, keep, r1.get("statue_px"), P)
    res["problems"] = P
    return not P and info["save_layer"], res


def cut_chip(chip0, events, k):
    """The chip after stores 0..k of events over chip0 (a cut right after store k)."""
    chip = bytearray(chip0)
    for e in events[:k + 1]:
        chip[e["offset"]] = e["value"]
    return bytes(chip)


def power_cuts(out, img, info, events, keep, statue_px, P):
    """Power-ons over chips cut inside P1's second save and its death's restore."""
    S, W = F.S, T.writers(info)
    res = {}
    f0, f1, c0 = keep["save2_window"]
    ev = [e for e in events if f0 <= e["frame"] < f1]
    aria_i = [i for i, e in enumerate(ev) if W.get(e["pc"]) == "aria"]
    kcopy_i = [i for i, e in enumerate(ev) if W.get(e["pc"]) == "kernel-copy"
               and S.slot(0, 0, False)[0] <= e["offset"] < S.slot(0, 0, False)[0] + S.slot(0, 0, False)[1]]
    kern_after_aria = [i for i, e in enumerate(ev) if W.get(e["pc"]) == "kernel" and aria_i and i > aria_i[-1]]
    cuts = {}
    if aria_i:
        cuts["save: in the middle of Aria's own write"] = aria_i[len(aria_i) // 2]
        if kern_after_aria:
            cuts["save: after Aria's last store, before the kernel's record write"] = kern_after_aria[0] - 1
    if kcopy_i:
        cuts["save: in the middle of the kernel's roll-forward of Samus's slot"] = kcopy_i[len(kcopy_i) // 2]
    d0, d1, dc0 = keep["death_window"]
    dev = [e for e in events if d0 <= e["frame"] < d1]
    dk = [i for i, e in enumerate(dev) if W.get(e["pc"]) == "kernel-copy"]
    if not (aria_i and kern_after_aria and kcopy_i and dk):
        P.append("P3: the trace does not have the stores to cut at (%d Aria, %d kernel after, %d copy, %d restore)"
                 % (len(aria_i), len(kern_after_aria), len(kcopy_i), len(dk)))
    plan = [(k, c0, ev, i) for k, i in cuts.items()]
    if dk:
        plan.append(("death: in the middle of the kernel's restore copies", dc0, dev, dk[len(dk) // 2]))
    for label, chip0, evs, i in plan:
        chip = cut_chip(chip0, evs, i)
        model = S.checkpoint(chip, 0)
        expect = "the second save" if model == keep["ck2"] else ("the first save" if model == keep["ck1"] else "?")
        r = {"store": i, "of": len(evs), "pending_at_cut": (S.parse_directory(chip)[0] or {}).get("pending"),
             "model": expect}
        pr = []
        sess = Session(out, "P3-%d" % len(res), img, info, chip, pr)
        p = sess.open()
        t = p.t
        try:
            wait_screen(p)
            files, rows = screen_files(p)
            r["screen"] = files.get(1)
            r["chip_matches_model"] = S.recover(chip) == bytearray(t.sram())
            choose(p, "A")
            launch(p, "aria", "P3 Continue", pr)
            p.aria_ctl()
            p.run(10)
            fa = AS.facts(t)
            r["gold"], r["px"] = fa["gold"], fa["player_px"]
            a, n = S.slot(1, 0, False)
            r["soma_differs"] = [x for x in AS.state_diff(AS.save_state(t), t.sram()[a:a + n])
                                 if not AS.excluded(int(x[:10], 16))]
        finally:
            sr = sess.close()
        sr.pop("events")
        sr.pop("final")
        r["ownership_ok"] = sr["ownership"]["ok"]
        P.extend("P3 %s: %s" % (label, m) for m in pr)
        want_saves = 2 if expect == "the second save" else 1
        if not (expect != "?" and r["chip_matches_model"] and r["screen"] == ["SAVED IN THE CASTLE",
                                                                             "SAVES %d" % want_saves]
                and not r["soma_differs"] and r["px"] == statue_px):
            P.append("P3 %s: %r" % (label, r))
        res[label] = r
    return res


# ---------------------------------------------------------------- the station mirror (test data)

def stand_on_pad(p, pad_x, pmt, pose_on_pad, maxf=400):
    """fusion_frontend.stand_on_pad with every frame through Play: room 19, walk right to x 590, jump onto the save
    platform and wait until Samus sinks into the pad and the save question is up. Returns the frame or None."""
    t = p.t
    p.keys("RIGHT")
    p.until(lambda r: t.read(FS.X, 16) >= 590, 200)
    p.keys("none")
    p.run(10)
    for i in range(70):
        x = t.read(FS.X, 16)
        p.keys("A+RIGHT" if 5 < i < 40 and x < pad_x else "A")
        p.run(1)
    p.keys("none")
    _, r = p.until(lambda r: t.read(FS.POSE, 8) == pose_on_pad, maxf)
    if r is None:
        return None
    _, r = p.until(lambda r: t.read(pmt, 16) != 0, 200)
    return r and r["frame"]

def adventure_station():
    out = C.out_dir("adventure-station")
    from .fusion_frontend import PAD_X, PMT, SPOSE_ON_SAVE_PAD, SAVE_ROOM as F_SAVE_ROOM
    S = F.S
    P, res = [], {}
    img, info = C.build_variant("adventure-demo-probe", units="all", front_end=True, links=DEMO_LINKS,
                                test_hooks="front-probe")
    fc0, ac0, al0 = S.slot(0, 0, False), S.slot(1, 0, False), S.slot(1, 0, True)

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    def handover(p, arrival, room):
        t = p.t
        for i, a in enumerate((arrival & 0xFF, arrival >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, F.CMD_HANDOVER)
        p.until(lambda r: r["engine"] == "fusion" and r["f_mode"] == 1 and r["f_room"] == room and r["f_sub"] == 2,
                400)
        p.run(20)

    def samus_state(t):
        return {k: FS.sample(t)[k] for k in ("room", "x", "energy", "max_energy", "missiles")}

    s1 = Session(out, "M1", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s1.open()
    t = p.t
    r = res["M1"] = {}
    try:
        wait_screen(p)
        choose(p, "A")
        r["new"] = launch(p, "fusion", "M1 New", P)
        p.fusion_playing()
        p.run(20)
        fusion_poke(t, 1)
        p.run(2)
        r["x1"], _ = tube_to_castle(p, "M1 tube -> 03-23", P)
        r["soma_mark1"] = aria_poke(t, 1)
        r["x2"], _ = castle_to_tube(p, "RIGHT", "M1 03-23 -> tube", P)
        handover(p, 0x0003, F_SAVE_ROOM)
        # a resumed arrival is a file load (gIsLoadingFile): the pad's platform starts lowered, as after loading a
        # save there, and rises once Samus has been off it for 120 frames (mf SavePlatformIdleAfterPrompt)
        p.run(150)
        r["pad"] = stand_on_pad(p, PAD_X, PMT, SPOSE_ON_SAVE_PAD)
        want(r["pad"] is not None, "M1: Samus did not get onto the save pad")
        p.run(30)
        c, f0 = t.sram(), p.frame()
        p.press("A", 2, 30)
        p.run(150)
        for _ in range(8):
            p.press("A", 2, 10)
        cs = t.sram()
        s1.window("station-save", f0, c, "change", copies=frozenset(rng(ac0)))
        d = S.parse_directory(cs)[0]
        r["save_directory"] = d
        want(d["flags"][0] == 3 and d["committed"][0] == 3 and d["saves"][0] == 1, "M1: the station save: %r", d)
        saved = samus_state(t)
        r["saved"] = saved
        fusion_poke(t, 2)
        handover(p, 0x0001, FS.TUBE[1])
        c, f0 = t.sram(), p.frame()
        r["x3"], _ = tube_to_castle(p, "M1 tube -> 03-23 (2)", P)
        want(t.read(AS.GOLD) == r["soma_mark1"]["gold"], "M1: Soma did not resume mark 1")
        aria_poke(t, 2)
        r["x4"], _ = castle_to_tube(p, "RIGHT", "M1 03-23 -> tube (2)", P)
        s1.window("crossings", f0, c, "same")
        c, f0 = t.sram(), p.frame()
        r["death"] = samus_dies(p, "M1 death (Samus)", P)
        p.fusion_playing(700)
        p.run(10)
        s1.window("death", f0, c, "same", copies=restore_copies(0))
        want(r["death"]["entry"] == "0x%04X" % CONTINUE_F, "M1: the death entered %r", r["death"]["entry"])
        r["after_death"] = samus_state(t)
        want(r["after_death"] == saved, "M1: Samus after the death %r, saved %r", r["after_death"], saved)
        handover(p, 0x0001, FS.TUBE[1])
        r["x5"], _ = tube_to_castle(p, "M1 tube -> 03-23 (3)", P)
        r["soma_after_death_gold"] = t.read(AS.GOLD)
        want(r["soma_after_death_gold"] == r["soma_mark1"]["gold"], "M1: Soma after the death is not as of the save")
        c, f0 = t.sram(), p.frame()
        r["reset"] = soft_reset(p, "aria", "M1 Aria soft reset", P)
        files, rows = screen_files(p)
        r["screen"] = files
        want(files.get(1) == ["SAVED AT A STATION", "SAVES 1"], "M1: the screen says %r", rows)
        choose(p, "A")
        r["continue"] = launch(p, "fusion", "M1 Continue", P)
        p.fusion_playing(700)
        p.run(10)
        s1.window("reset-continue", f0, c, "same", copies=restore_copies(0))
        r["after_continue"] = samus_state(t)
        want(r["after_continue"] == saved and r["after_continue"]["x"] == PAD_X, "M1: Continue gave %r",
             r["after_continue"])
    finally:
        r["session"] = s1.close()
    r["session"].pop("events")
    chip = r["session"].pop("final")
    s2 = Session(out, "M2", img, info, chip, P)
    p = s2.open()
    t = p.t
    r2 = res["M2"] = {}
    try:
        wait_screen(p)
        files, rows = screen_files(p)
        r2["screen"] = files
        want(files.get(1) == ["SAVED AT A STATION", "SAVES 1"], "M2: the screen at power-on says %r", rows)
        choose(p, "A")
        r2["continue"] = launch(p, "fusion", "M2 Continue", P)
        p.fusion_playing(700)
        p.run(10)
        r2["after_continue"] = samus_state(t)
        want(r2["after_continue"] == r.get("saved"), "M2: Continue after the power cycle gave %r", r2["after_continue"])
    finally:
        r2["session"] = s2.close()
    r2["session"].pop("events")
    r2["session"].pop("final")
    res["problems"] = P
    return not P and info["save_layer"], res


# ---------------------------------------------------------------- deliberate breakage

@C.mutation("a-gameover-off", "images with the Aria unit and the save layer: Aria's game-mode word for mode 5 (game "
            "over, vanilla 0x08000538) back to the relocated vanilla word: a death draws Aria's GAME OVER")
def _m_a_gameover(img, info, base, fb):
    if "aria" not in info["units"] or not info.get("save_layer"):
        return "not applied"
    import projconfig
    L = C.layout.load()
    a = L.to_combined("aria", 0x08000538)
    b = L.to_combined("aria", 0x08000000)
    with open(os.path.join(projconfig.BUILD, "aria", "aria-relocated.bin"), "rb") as f:
        rel = f.read()
    img[a - 0x08000000:a - 0x08000000 + 4] = rel[a - b:a - b + 4]
    return "0x%08X (vanilla 0x08000538): the relocated vanilla word restored" % a


@C.mutation("f-title-off", "AgbMain's title jump-table word (0x08000278) back to the base's: Fusion's title is no "
            "longer sent to the kernel's screen (with f-softreset-off the chord then shows Fusion's title)")
def _m_f_title(img, info, base, fb):
    C._restore_base_bytes(img, base, fb, 0x08000278, 4)
    return "0x08000278: 4 bytes of the %s base restored" % base


CHECKS = {"adventure": adventure, "adventure-mars": lambda: adventure(MARS_DEMO_BASE),
          "adventure-station": adventure_station}
