"""Integration, "progress survives a crossing" (stage 4 of the shared save): the lead's example with progress kept.

Design and results: docs/design/m1-shared-save.md section 16 and docs/design/m1-crossing-prototype.md part A.
Every session runs in the save-chip tracer (tools/sram_trace.py: mGBA 0.10.5 with its HLE BIOS, the machine-wide
emulator lock, a 60 s limit, every store to the chip with its PC); the chip is carried from one session to the next.
Each crossing is also screenshotted on every frame from the exit trigger to the arrival's first lit frame (tracer
screenshots, judged black when all 38,400 pixels are #000000), with the same per-crossing rules as
crossing-roundtrip-*: black only, within BLACK_BUDGET frames, no front-end mode, the hero responds to the held key.
Nothing here says anything about hardware.

crossing-progress     Committed saves first, then the demo image, then a power cycle:
                      S0  plain image (both units, no built-in arrival), blank chip: Fusion's own new game on file A
                          (a committed Fusion save; the save-survival route).
                      S1  plain image, SELECT: Aria's new game and a statue save on file 1 (a committed Aria save).
                      M   the demo image (power-on into fusion/s1-west-tube) over that chip, one session: Samus is fresh;
                          five cycles of [Samus's state changed (cycle 1 also by real play: through the hatch into
                          room 20 and back), LEFT into the tube -> crossing -> Soma (fresh on cycle 1, resumed after),
                          Soma's state changed by real play (LEFT through the ordinary door into 03-13 and back, the
                          red soul thrown: MP spent) and by pokes, RIGHT through 03-23 door 1 -> crossing -> Samus],
                          then one more crossing into the castle. Cycles 2 and 4 hold L+R through both crossings.
                          At every return the engine's whole save-relevant state equals its state when it left
                          (Fusion: fusion_save.SAVE_STATE plus world data, taken one frame after the exit trigger and
                          at the arrival's fade-in; Aria: both EWRAM areas a slot holds, at the exit trigger and at the
                          arrival's first main-loop pass, position fields and play time excluded, play time equal to
                          the live copy's); the poked values are there; Samus stands at the arrival door. The kernel
                          directory flags what was written. Over the whole session: every store owned and every chip
                          load from RAM (sram_trace.classify, which also proves the kernel rows hold exactly what the
                          kernel wrote), and the committed copies of both games (Fusion's main slots of files A and B,
                          Aria's magic, slots 0 and 2 and global word) byte-identical from start to end.
                      P   power cycle on M's chip (decision D3): a new adventure. Samus is fresh, the directory says
                          file 0 with nothing live, and the cold boot changed no Fusion or Aria row (the live copies
                          are forgotten, not erased); the first crossing gives a fresh Soma although slot 1 still holds
                          M's copy.
                      Q   plain image over P's chip: Fusion's own file select loads file A as S0 left it.
                      R   plain image over P's chip, SELECT: Aria's own file select loads file 1 in S1's save room.
crossing-native-save  The games' own saves as things stand (Aria's statue save is a save point since the Aria track's
                      hook A5; Fusion's station is not reachable here), test image (cold-boot arrival) over a blank
                      chip: Samus -> Soma (fresh) -> Soma is taken to the save room 0:14 by Aria's room-change request
                      (the save-survival route) and saves at the statue -> taken back to 03-23 -> Samus -> Soma.
                      Pinned facts (they describe today's behaviour, not a goal): the statue save writes Aria file 1's
                      committed slot 0 (the file of a cold-boot arrival) and makes the checkpoint (record: made in the
                      castle, both committed copies, 1 save); the crossing out of the castle then writes
                      the live copy as usual; the return resumes from the live copy, with the statue save's effects
                      and the exit's position; after a power cycle the demo starts a new adventure, and Aria's own file
                      select (plain image) loads the statue save in the save room. A Fusion save station is not
                      reachable from the tube room (docs/design/m1-shared-save.md section 16.6), so it is not run.
"""
import hashlib
import os

from . import _common as C
from . import aria_crossing as A
from . import aria_save as AS
from . import crossing_roundtrip as R
from . import fusion_save as FS
from .save_survival import (aria_load_file1, aria_new_game, aria_statue_save, aria_to_title, fusion_load_file_a,
                            fusion_new_game, fusion_sum_ok)

import sram_trace as T  # noqa: E402

CYCLES = 5
L_R_CYCLES = (2, 4)                  # crossings with L+R held together with the direction
FILE_A_MAIN, FILE_B_MAIN, FILE_LEN = 0x0200, 0x2600, 0x1200
DEMO_ARRIVAL = R.DEMO_ARRIVAL
A_SECTOR_TABLE_LIT = 0x08001990      # VANILLA literal holding Aria's sector table address (save_survival)
A_ROOM_REQ = (0x020003F8, 0x020003FC, 0x02000400)
# Samus's missiles in a fresh game, per Fusion base: vanilla's new game gives 10; MARS's base patch without seed data
# gives its StartingItems default, 0 (ref/mars-fusion-asm src/nonlinear/common.s; docs/design/m1-mars-base.md).
FRESH_MISSILES = {"vanilla": 10, "mars": 0}
# State the MARS base keeps that vanilla's save layout holds differently (docs/design/m1-mars-base.md section 5):
# MARS replaces the per-area lists of collected tanks with one bit array of every minor location, saved whole
# (ref/mars-fusion-asm src/optimization/item-check.s: TanksCollected 0x02037200, SaveData_Size - 0xF80 bytes).
# Its own progress (major locations, story flags, X barriers, eye doors) lives in the 12 bytes from 0x030006AE that
# vanilla saves as sprite globals (MiscProgress, inc/structs.inc), already in fusion_save.SAVE_STATE.
EXTRA_SAVE_STATE = {"vanilla": (), "mars": (("MARS minor locations collected", 0x02037200, 0x280),)}
_RUN = {"extra": ()}


def bmp_black(path):
    """True if every pixel of the tracer's 24-bit BMP screenshot is #000000 (row padding is zero too)."""
    with open(path, "rb") as f:
        b = f.read()
    off = int.from_bytes(b[10:14], "little")
    return not b[off:].strip(b"\0")


class TRig(R.Rig):
    """crossing_roundtrip's Rig over a tracer session: the same per-frame sample, screenshots as BMP files judged by
    bmp_black, and an optional per-frame hook (the state captures)."""

    def __init__(self, t, out, tag):  # noqa: D107 - no runner here
        self.r, self.out, self.tag = t, out, tag
        self.L = C.layout.load()
        self.hook = None
        self.shots = {}
        self.shotdir = os.path.join(out, "tmp")
        os.makedirs(self.shotdir, exist_ok=True)

    def step(self, shoot=False):
        self.r.run(1)
        s = self.sample()
        if shoot:
            p = os.path.join(self.shotdir, "%s-%05d.bmp" % (self.tag, s["frame"]))
            self.r.cmd("shot %s" % p)
            s["black"] = bmp_black(p)
            self.shots[s["frame"]] = p
        if self.hook:
            self.hook(self, s)
        return s

    def keep_shots(self, res, name):
        """Keep the last lit, first black, hand-over and first lit frames of a crossing as PNG; delete the rest."""
        keep = {res.get(k): k for k in ("last_lit_frame", "first_black_frame", "handover_frame", "first_lit_frame")}
        for fr, p in self.shots.items():
            if fr in keep and fr is not None:
                T.bmp_to_png(p, os.path.join(self.out, "%s-%s-%05d.png" % (name, keep[fr].replace("_frame", ""), fr)))
            os.remove(p)
        self.shots = {}


class Capture:
    """Per-frame hook during one crossing: the leaving engine's save state just after the exit trigger, and the
    arriving engine's save state at the moment its arrival has been set up."""

    def __init__(self, src, tube):
        self.src, self.tube = src, tube
        self.trig = self.before = self.after = None
        self.ho = self.taken = self.left = False

    def __call__(self, rig, s):
        t = rig.r
        if s["token"] is not None:
            self.ho = True
        elif self.ho:
            self.taken = True
        if self.src == "fusion":
            # Fusion: one frame after the unit's exit flag is set (the fade has begun, the timer has stopped:
            # fusion_save.exit_tube takes it at the same moment)
            if self.trig is None and s["f_exit"]:
                self.trig = s["frame"]
            elif self.trig is not None and self.before is None:
                self.before = {"frame": s["frame"], "state": FS.snapshot(t, _RUN["extra"]), "sample": FS.sample(t)}
            # Aria: its start-up has replaced the old RAM (game mode leaves 4) and the arrival has been set up on the
            # first main-loop pass (game mode 4 again; aria_save.wait_resumed)
            if self.ho and self.after is None:
                if not self.left and s["a_gs"] != AS.GS_IN_GAME:
                    self.left = True
                elif self.left and s["a_gs"] == AS.GS_IN_GAME:
                    self.after = {"frame": s["frame"], "state": AS.save_state(t), "facts": AS.facts(t)}
        else:
            # Aria: the first frame in the door-transition menu state (the exit hook writes the copy 2 frames later)
            if self.trig is None and s["a_menu"] == 3:
                self.trig = s["frame"]
                self.before = {"frame": s["frame"], "state": AS.save_state(t), "facts": AS.facts(t)}
            # Fusion: in game in the arrival room, fading in, the unit's flag clear (fusion_save.wait_arrival)
            if self.taken and self.after is None and s["f_mode"] == FS.IN_GAME \
                    and s["f_sub1"] == FS.SUB_DOOR_TRANSITION and (s["f_area"], s["f_room"]) == self.tube[:2] \
                    and s["f_exit"] == 0:
                self.after = {"frame": s["frame"], "state": FS.snapshot(t, _RUN["extra"]), "sample": FS.sample(t)}


def crossing(rig, key, src, arrival, name, problems, after_trigger=None):
    """One crossing with the state captures. Returns (crossing facts, Capture)."""
    cap = Capture(src, FS.TUBE)
    rig.hook = cap
    try:
        x, p = R.cross(rig, key, src, arrival["id"], arrival, after_trigger=after_trigger)
    finally:
        rig.hook = None
    rig.keep_shots(x, name)
    for k in ("io_at_response",):
        x.pop(k, None)
    problems += ["%s: %s" % (name, m) for m in p]
    if cap.before is None or cap.after is None:
        problems.append("%s: state not captured (before %s, after %s)" % (name, cap.before is not None,
                                                                         cap.after is not None))
    return x, cap


def fusion_poke(t, c, base=None):
    """Distinctive Samus state for cycle c, different every cycle, in fields Fusion's save holds. On the MARS base
    also MARS's own progress: major locations and story flags (MiscProgress +8, +0xC) and a minor-location bit."""
    if C.base_like(base) == "mars":
        t.write(0x030006B4, 32, 0x00010001 << c)          # MiscProgress major locations
        t.write(0x030006B8, 16, 0x0100 | c)               # MiscProgress story flags
        t.write(0x02037200 + 8 * c, 32, 0x80000001 | (c << 8))   # a minor location collected
    v = {"max_energy": 99 + 100 * c, "energy": 99 + 100 * c - 11 * c, "max_missiles": 10 + 10 * c,
         "missiles": 3 + 10 * c, "max_power_bombs": c + 2, "power_bombs": c, "beams": (1 << c) - 1,
         "map_word": 0x00F0F00F ^ (c * 0x01010101)}
    for addr, bits, val in ((FS.MAXEN, 16, v["max_energy"]), (FS.ENERGY, 16, v["energy"]),
                            (FS.MAXMISS, 16, v["max_missiles"]), (FS.MISSILES, 16, v["missiles"]),
                            (FS.MAXPB, 8, v["max_power_bombs"]), (FS.PB, 8, v["power_bombs"]),
                            (FS.BEAMS, 8, v["beams"]), (FS.MINIMAP + 0x40 + 4 * c, 32, v["map_word"])):
        t.write(addr, bits, val)
    return v


def aria_poke(t, c):
    """Distinctive Soma state for cycle c, different every cycle, in every part of the slot (not the play time)."""
    t.write(AS.HP, 16, max(1, t.read(AS.MAXHP, 16) - 13 * c))
    t.write(AS.EXP, 32, 100 * c + 7)
    t.write(AS.GOLD, 32, 1000 * c + 23)
    t.write(AS.SOULS + 1, 8, (t.read(AS.SOULS + 1, 8) & 0x0F) | (c << 4))      # soul 3: count c
    t.write(AS.ITEMS, 8, c)                                                    # item 0: c owned
    t.write(0x02000200 + c, 8, t.read(0x02000200 + c, 8) | 0x81)               # map bits (cvaos unk_B4)
    t.write(AS.EVENT_FLAGS + 8, 32, t.read(AS.EVENT_FLAGS + 8) | (1 << (10 + c)))  # an event flag
    return {"hp": t.read(AS.HP, 16), "exp": t.read(AS.EXP), "gold": t.read(AS.GOLD),
            "soul_counts_0_3": "0x%04X" % t.read(AS.SOULS, 16), "item0": t.read(AS.ITEMS, 8)}


def aria_play(rig, room_0313, room_0323, problems, tag):
    """Real play in the castle: LEFT through the ordinary door into 03-13, RIGHT back into 03-23, the red soul
    thrown (MP spent). Returns facts."""
    t = rig.r
    f = {}
    d1, _ = R.walk_aria(rig, "LEFT", room_0313)
    d2, _ = R.walk_aria(rig, "RIGHT", room_0323)
    f["ordinary_door_frames"] = [d1, d2]
    if d1 is None or d2 is None:
        problems.append("%s: the ordinary door 03-23 <-> 03-13 did not work (%r)" % (tag, f))
        return f
    t.keys("none")
    t.run(8)
    mp0 = t.read(AS.MP, 16)
    t.keys("UP+B")
    t.run(3)
    t.keys("none")
    t.run(40)
    f["mp_spent_by_the_red_soul"] = mp0 - t.read(AS.MP, 16)
    if f["mp_spent_by_the_red_soul"] <= 0:
        problems.append("%s: the red soul spent no MP (%r)" % (tag, f))
    return f


def committed_rows(S):
    """Chip ranges of both games' committed copies (D1): Fusion main slots of files A and B; Aria magic, slot 0
    (with its lock byte), slot 2, global word and language."""
    s0, s2 = AS.slot_chip(S, 0), AS.slot_chip(S, 2)
    magic = S.aria_to_chip(0)
    glob = S.aria_to_chip(0x1AF8)
    return {"fusion file A main": (FILE_A_MAIN, FILE_A_MAIN + FILE_LEN),
            "fusion file B main": (FILE_B_MAIN, FILE_B_MAIN + FILE_LEN),
            "aria magic": (magic, magic + 0x10), "aria slot 0 (file 1)": s0, "aria slot 2 (file 2)": s2,
            "aria global word and language": (glob, glob + 8)}


def rows_changed(a, b, rows):
    return sorted(k for k, (lo, hi) in rows.items() if a[lo:hi] != b[lo:hi])


class Chain:
    """Tracer sessions with the chip carried; each session's ownership verdict is kept."""

    def __init__(self, out):
        self.out = out
        self.S = C.savelayout.load()
        self.owners, self.problems = {}, []

    def run(self, tag, img, info, chip, body, keys=None):
        t = T.Tracer(img, os.path.join(self.out, "tmp"))
        try:
            t.sram_load(chip)
            if keys:
                t.keys(keys)
            t.cmd("reset")
            t.clear_trace()
            f = body(t)
            path = os.path.join(self.out, tag + ".csv")
            f["stores_traced"] = t.save_trace(path)
            reads = t.reads()
            after = t.sram()
            t.shot(os.path.join(self.out, tag + "-end.png"))
            f["frames"] = t.frame()
        finally:
            t.close()
        with open(os.path.join(self.out, tag + ".sav"), "wb") as fh:
            fh.write(after)
        own = T.classify(path, T.writers(info), self.S, chip, after, reads)
        self.owners[tag] = {k: own.get(k) for k in ("stores", "violations", "first_violations", "by_writer",
                                                    "kernel_rows_differ_from_kernel_writes",
                                                    "bytes_changed_without_a_traced_store", "changed_by_owner",
                                                    "load_pcs", "loads_from_rom", "ok")}
        if own["ok"]:
            os.remove(path)
        else:
            self.problems.append("%s: ownership %r" % (tag, own["first_violations"][:3] or self.owners[tag]))
        return f, after


def committed_saves(X, plain, pinfo):
    """S0 and S1: a committed Fusion file A and a committed Aria file 1 on a blank chip. Returns (facts, chip)."""
    res = {}

    def body_s0(t):
        ok = fusion_new_game(t)
        return {"in_play": ok, "area": t.read(FS.AREA, 8), "room": t.read(FS.ROOM, 8),
                "energy": t.read(FS.ENERGY, 16)}
    res["S0"], chip = X.run("S0-fusion-new-game", plain, pinfo, b"\xff" * T.SRAM_SIZE, body_s0)
    res["S0"]["file_a_checksum_ok"] = fusion_sum_ok(chip[FILE_A_MAIN:FILE_A_MAIN + FILE_LEN])
    if not (res["S0"]["in_play"] and res["S0"]["file_a_checksum_ok"]):
        X.problems.append("S0: no committed Fusion file A (%r)" % res["S0"])

    def body_s1(t):
        t.run(30)
        t.keys("none")
        f = {"title": aria_to_title(t), "control": aria_new_game(t)}
        f.update(aria_statue_save(t))
        f["room"] = "0x%08X" % f["room"]
        return f
    res["S1"], chip = X.run("S1-aria-statue-save", plain, pinfo, chip, body_s1, keys="SELECT")
    s0 = AS.slot_chip(X.S, 0)
    if not (res["S1"]["title"] and res["S1"]["control"] and res["S1"]["entered"] and res["S1"]["control_after"]
            and chip[s0[0]:s0[1]] != bytes(AS.SLOT_LEN)):
        X.problems.append("S1: no committed Aria file 1 (%r)" % res["S1"])
    return res, chip


def directory(S, t):
    return S.parse_directory(t.sram())[0]


def crossing_progress(check="crossing-progress", base=None):
    """base: the Fusion base of every image (None = the default, vanilla; m1-mars-base.md runs it on mars)."""
    out = C.out_dir(check)
    X = Chain(out)
    S, P = X.S, X.problems
    fa, aa, lp = R.lead_pair()
    if lp:
        return False, {"problems": lp}
    room_0323, room_0313 = A.image_room(aa["room"]), A.image_room(R.ROOM_0313)
    sfx, opts = C.base_suffix(base), C.base_opts(base)
    fresh_missiles = FRESH_MISSILES[base or "vanilla"]
    _RUN["extra"] = EXTRA_SAVE_STATE[base or "vanilla"]
    plain, pinfo = C.build_variant("progress-plain" + sfx, units="all", **opts)
    demo, dinfo = C.build_variant("xing-start-fusion" + sfx, units="all", cold_boot_arrival=DEMO_ARRIVAL, **opts)
    res = {"save_layer": [pinfo["save_layer"], dinfo["save_layer"]], "fusion_base": base or "vanilla"}
    with open(demo, "rb") as f:
        res["image_sha1"] = hashlib.sha1(f.read()).hexdigest()

    pre, chip0 = committed_saves(X, plain, pinfo)
    res.update(pre)
    if P:
        res["ownership"], res["problems"] = X.owners, P
        return False, res
    committed = committed_rows(S)

    # ---- M: the five cycles on the demo image
    def body_m(t):
        rig = TRig(t, out, "m")
        m = {"cycles": []}
        first, p = R.arrive_cold(rig, "fusion", fa, "RIGHT")
        first.pop("io_at_response", None)
        m["power_on"] = dict(first, state=FS.sample(t), directory=directory(S, t))
        st = m["power_on"]["state"]
        if p or (st["energy"], st["max_energy"], st["event"]) != (99, 99, 0):
            P.append("M power-on: Samus not fresh, or no response (%r, %r)" % (p, st))
        if m["power_on"]["directory"] != {**m["power_on"]["directory"], "active": 0, "live": [0, 0]}:
            P.append("M power-on: the directory is not 'file 0, nothing live' (D3): %r" % m["power_on"]["directory"])
        aria_left = None                  # Soma's state at the last exit from the castle
        for c in range(1, CYCLES + 2):
            if P:
                break
            cy = {"cycle": c}
            m["cycles"].append(cy)
            lr = "+L+R" if c in L_R_CYCLES else ""
            # Samus's state changes
            if c == 1:
                cy["fusion_real_play"] = {"room20": FS.walk_room(t, "RIGHT", 1, 20)}
                cy["fusion_real_play"]["back_in_49"] = FS.walk_room(t, "LEFT", 1, 49)
                if not all(cy["fusion_real_play"].values()):
                    P.append("cycle 1: the walk to room 20 and back failed")
                    break
                t.keys("LEFT")
                t.run(40)
                t.keys("none")
            if c <= CYCLES:
                cy["fusion_poked"] = fusion_poke(t, c, base)
            t.run(2)
            # Fusion -> Aria
            x, cap = crossing(rig, "LEFT" + lr, "fusion", aa, "c%d-F2A" % c, P)
            cy["fusion_to_aria"] = x
            if cap.before is None or cap.after is None:
                break
            cy["fusion_left_with"] = cap.before["sample"]
            fusion_left = cap.before
            cy["directory_in_castle"] = directory(S, t)
            arr = cap.after
            cy["aria_arrived_with"] = arr["facts"]
            if aria_left is None:
                ctl = AS.facts(t)
                cy["aria_fresh"] = AS.fresh(ctl)
                if not cy["aria_fresh"]:
                    P.append("cycle %d: the first arrival in the castle is not a fresh Soma: %r" % (c, ctl))
            else:
                d = AS.state_diff(aria_left["state"], arr["state"])
                live = t.sram()
                s1 = AS.slot_chip(S, 1)
                cy["aria_state_differences"] = d
                cy["aria_live_copy_vs_exit_state"] = AS.state_diff(aria_left["state"], live[s1[0]:s1[1]])
                tm = {"at_exit": AS.timer_of(aria_left["state"]), "live_copy": AS.timer_of(live[s1[0]:s1[1]]),
                      "resumed": AS.timer_of(arr["state"])}
                cy["aria_play_time"] = tm
                cy["aria_resumed_flag"] = arr["facts"]["file_flags"]
                if d or cy["aria_live_copy_vs_exit_state"]:
                    P.append("cycle %d: Soma's state not carried across (%r, live copy %r)"
                             % (c, d, cy["aria_live_copy_vs_exit_state"]))
                if not (tm["resumed"] == tm["live_copy"] and 0 <= tm["live_copy"] - tm["at_exit"] <= 3):
                    P.append("cycle %d: Soma's play time not carried (%r)" % (c, tm))
                if arr["facts"]["gold"] != aria_left["facts"]["gold"] or arr["facts"]["file_flags"] != "0x10":
                    P.append("cycle %d: Soma not resumed with his poked gold (%r)" % (c, arr["facts"]))
            dr = cy["directory_in_castle"]
            want = 1 if c == 1 else 3
            if not (dr and dr["active"] == 0 and dr["live"] == [want, 0]):
                P.append("cycle %d: directory in the castle %r, expected file 0 live %d" % (c, dr, want))
            if c > CYCLES or P:
                break
            # Soma's state changes: real play and pokes
            cy["aria_real_play"] = aria_play(rig, room_0313, room_0323, P, "cycle %d" % c)
            cy["aria_poked"] = aria_poke(t, c)
            t.run(2)
            if P:
                break
            # Aria -> Fusion
            x, cap = crossing(rig, "RIGHT" + lr, "aria", fa, "c%d-A2F" % c, P)
            cy["aria_to_fusion"] = x
            if cap.before is None or cap.after is None:
                break
            aria_left = cap.before
            cy["aria_left_with"] = {k: aria_left["facts"][k] for k in ("hp", "mp", "exp", "gold", "timer")}
            arr = cap.after
            d = FS.state_diff(fusion_left["state"], arr["state"])
            cy["fusion_state_regions_compared"] = len(fusion_left["state"])
            cy["fusion_state_differences"] = d
            cy["fusion_returned_with"] = arr["sample"]
            cy["directory_in_station"] = directory(S, t)
            if d:
                P.append("cycle %d: Samus's state not carried across: %s" % (c, d))
            if not FS.placed_at_door(arr["sample"]):
                P.append("cycle %d: Samus not placed at the arrival door: %r" % (c, arr["sample"]))
            if arr["sample"]["energy"] != cy["fusion_poked"]["energy"]:
                P.append("cycle %d: Samus's poked energy not there after the return (%r)" % (c, arr["sample"]))
            if C.base_like(base) == "mars":
                got = {"major": t.read(0x030006B4), "story": t.read(0x030006B8, 16),
                       "minor": t.read(0x02037200 + 8 * c)}
                cy["mars_progress_after_return"] = {k: "0x%08X" % v for k, v in got.items()}
                if got != {"major": (0x00010001 << c) & 0xFFFFFFFF, "story": 0x0100 | c,
                           "minor": 0x80000001 | (c << 8)}:
                    P.append("cycle %d: MARS's poked progress not there after the return (%r)" % (c, got))
            dr = cy["directory_in_station"]
            if not (dr and dr["active"] == 0 and dr["live"] == [3, 0]):
                P.append("cycle %d: directory in the station %r, expected file 0 live 3" % (c, dr))
        t.keys("none")
        t.run(20)
        return m
    m, chip_m = X.run("M-five-cycles", demo, dinfo, chip0, body_m)
    m["committed_rows_changed"] = rows_changed(chip0, chip_m, committed)
    if m["committed_rows_changed"]:
        P.append("M: committed copies changed: %r" % m["committed_rows_changed"])
    if len(m.get("cycles", [])) != CYCLES + 1:
        P.append("M: only %d of %d cycles ran" % (len(m.get("cycles", [])), CYCLES + 1))
    # in-game time carries over and rises from cycle to cycle in both engines (gInGameTimer is hours, minutes,
    # seconds, frames in that byte order; Aria's play time is a frame count)
    cyc = m.get("cycles", [])
    m["fusion_timer_at_each_exit"] = [int.from_bytes(cy["fusion_left_with"]["timer"].to_bytes(4, "little"), "big")
                                      for cy in cyc if "fusion_left_with" in cy]
    m["aria_play_time_at_each_exit"] = [cy["aria_left_with"]["timer"] for cy in cyc if "aria_left_with" in cy]
    for k in ("fusion_timer_at_each_exit", "aria_play_time_at_each_exit"):
        v = m[k]
        if len(v) < CYCLES or any(b <= a for a, b in zip(v, v[1:])):
            P.append("M: %s does not rise from cycle to cycle: %r" % (k, v))
    res["M"] = m
    res["M_summary"] = summarise(m)

    # ---- P: power off and on again on the same chip (D3)
    def body_p(t):
        f = {}
        arr = FS.wait_arrival(t, FS.TUBE[0], FS.TUBE[1])
        f["fade_in_frame"] = arr
        f["samus"] = FS.sample(t)
        f["directory"] = directory(S, t)
        f["chip_before_any_crossing"] = t.sram()
        t.run(30)
        t.keys("LEFT")
        f["to_castle"] = t.until(400, C.A_GS, 8, "==", AS.GS_IN_GAME)[0]
        t.keys("none")
        f["control"] = AS.wait_control(t)
        f["soma"] = AS.facts(t)
        f["directory_in_castle"] = directory(S, t)
        t.run(20)
        return f
    p, chip_p = X.run("P-power-cycle", demo, dinfo, chip_m, body_p)
    cb = p.pop("chip_before_any_crossing")
    p["rows_changed_by_the_cold_boot"] = [o for o in ("fusion", "aria")
                                          if any(cb[lo:hi] != chip_m[lo:hi] for lo, hi in S.ranges(o)
                                                 if not (lo < 0x0100 or 0x7000 <= lo))]
    p["slot1_still_holds_M_copy"] = chip_m[AS.slot_chip(S, 1)[0]:AS.slot_chip(S, 1)[1]] == \
        cb[AS.slot_chip(S, 1)[0]:AS.slot_chip(S, 1)[1]]
    p["committed_rows_changed"] = rows_changed(chip0, chip_p, committed)
    res["P"] = p
    sm = p["samus"]
    if not (p["fade_in_frame"]
            and (sm["energy"], sm["max_energy"], sm["event"], sm["missiles"]) == (99, 99, 0, fresh_missiles)):
        P.append("P: Samus is not fresh after a power cycle: %r" % sm)
    if not (p["directory"] and p["directory"]["active"] == 0 and p["directory"]["live"] == [0, 0]):
        P.append("P: the cold boot did not reset the directory: %r" % p["directory"])
    if not (p["to_castle"] and p["control"] and AS.fresh(p["soma"])):
        P.append("P: Soma is not fresh at the first crossing after a power cycle: %r" % p["soma"])
    if p["rows_changed_by_the_cold_boot"] or not p["slot1_still_holds_M_copy"] or p["committed_rows_changed"]:
        P.append("P: the cold boot changed save rows (%r), or committed rows changed (%r)"
                 % (p["rows_changed_by_the_cold_boot"], p["committed_rows_changed"]))

    # ---- Q, R: the games' own file selects load the committed saves of S0 and S1
    def body_q(t):
        ok, info = fusion_load_file_a(t)
        return {"in_play": ok, "file_a_info_exists_status": info, "area": t.read(FS.AREA, 8),
                "room": t.read(FS.ROOM, 8), "energy": t.read(FS.ENERGY, 16), "max_energy": t.read(FS.MAXEN, 16)}
    q, _ = X.run("Q-fusion-file-select", plain, pinfo, chip_p, body_q)
    res["Q"] = q
    s0 = res["S0"]
    if not (q["in_play"] and (q["area"], q["room"], q["energy"]) == (s0["area"], s0["room"], s0["energy"])
            and q["file_a_info_exists_status"] == [1, 0]):
        P.append("Q: Fusion's file select did not load S0's file A (%r)" % q)

    def body_r(t):
        t.run(30)
        t.keys("none")
        f = {"title": aria_to_title(t), "control": aria_load_file1(t)}
        f.update({"room": "0x%08X" % t.read(C.A_ROOM), "gold": t.read(AS.GOLD), "level": t.read(AS.LEVEL, 8)})
        return f
    r, _ = X.run("R-aria-file-select", plain, pinfo, chip_p, body_r, keys="SELECT")
    res["R"] = r
    if not (r["title"] and r["control"] and r["room"] == res["S1"]["room"] and r["gold"] == 0):
        P.append("R: Aria's file select did not load S1's statue save (%r)" % r)

    res["ownership"] = X.owners
    res["problems"] = P
    return not P and all(res["save_layer"]), res


def summarise(m):
    """Frame counts of every crossing, by direction."""
    out = {}
    for leg in ("fusion_to_aria", "aria_to_fusion"):
        rows = [(cy["cycle"], cy[leg]) for cy in m.get("cycles", []) if leg in cy and "frames" in cy[leg]]
        out[leg] = {"black": [f["frames"]["black"] for _, f in rows],
                    "trigger_to_response": [f["frames"]["trigger_to_response"] for _, f in rows],
                    "with_L_R": [c in L_R_CYCLES for c, _ in rows]}
    return out


# ---------------------------------------------------------------- native saves as things stand

def aria_room_request(t, sector, room, x, y):
    """Take Soma to (sector, room) at room position (x, y) through Aria's room-change request (the SRAM spike's
    route; save_survival.aria_statue_save does the same for the save room). Returns the image room pointer."""
    L = C.layout.load()
    sect = t.read(L.to_combined("aria", A_SECTOR_TABLE_LIT))
    ptr = t.read(t.read(sect + sector * 4) + room * 4)
    t.write(A_ROOM_REQ[0], 32, ptr)
    t.write(A_ROOM_REQ[1], 32, 0)
    t.write(A_ROOM_REQ[2], 32, x | (y << 16))
    t.write(C.A_MENU + 1, 8, 0)
    t.write(C.A_MENU, 8, 8)
    return ptr


def crossing_native_save():
    out = C.out_dir("crossing-native-save")
    X = Chain(out)
    S, P = X.S, X.problems
    fa, aa, lp = R.lead_pair()
    if lp:
        return False, {"problems": lp}
    room_0323 = A.image_room(aa["room"])
    plain, pinfo = C.build_variant("progress-plain", units="all")
    demo, dinfo = C.build_variant("xing-start-fusion", units="all", cold_boot_arrival=DEMO_ARRIVAL)
    s0, s1 = AS.slot_chip(S, 0), AS.slot_chip(S, 1)
    res = {"save_layer": [pinfo["save_layer"], dinfo["save_layer"]]}

    def body_n(t):
        f = {}
        rig = TRig(t, out, "n")
        first, p = R.arrive_cold(rig, "fusion", fa, "RIGHT")
        P.extend("power-on: " + m for m in p)
        x, cap = crossing(rig, "LEFT", "fusion", aa, "n-F2A-1", P)
        f["to_castle_1"] = {"black": x.get("frames", {}).get("black")}
        f["soma_fresh"] = AS.fresh(AS.facts(t))
        t.keys("none")
        t.write(AS.GOLD, 32, 31337)                     # a mark that must reach the statue save
        chip_a = t.sram()
        # the statue save
        sv = aria_statue_save(t)
        sv["room"] = "0x%08X" % sv["room"]
        f["statue_save"] = sv
        chip_b = t.sram()
        f["slots_written_by_the_statue_save"] = [k for k in range(4) if chip_a[slice(*AS.slot_chip(S, k))]
                                                 != chip_b[slice(*AS.slot_chip(S, k))]]
        f["lock_byte_after"] = "0x%02X" % chip_b[S.aria_to_chip(0x10)]
        f["directory_after_statue_save"] = S.parse_directory(chip_b)[0]
        f["slot0_gold"] = int.from_bytes(chip_b[s0[0] + (AS.GOLD - AS.PLAYER[0]):][:4], "little")
        f["slot0_save_slot_ok"] = chip_b[s0[0]:s0[1]] != bytes(AS.SLOT_LEN)
        # back to 03-23 and out through door 1
        aria_room_request(t, 3, 23, 0x60, 0x80)
        f["back_in_0323"] = t.until(600, C.A_ROOM, 32, "==", room_0323)[0]
        f["control_in_0323"] = AS.wait_control(t, 600)
        t.write(AS.GOLD, 32, 4242)                      # changed after the statue save: only the live copy has it
        t.keys("RIGHT")
        t.run(60)
        x, cap = crossing(rig, "RIGHT", "aria", fa, "n-A2F", P)
        f["to_station"] = {"black": x.get("frames", {}).get("black")}
        chip_c = t.sram()
        f["slot0_unchanged_by_the_crossing"] = chip_b[s0[0]:s0[1]] == chip_c[s0[0]:s0[1]]
        f["slot1_gold"] = int.from_bytes(chip_c[s1[0] + (AS.GOLD - AS.PLAYER[0]):][:4], "little")
        f["directory_in_station"] = S.parse_directory(chip_c)[0]
        t.run(30)
        x, cap = crossing(rig, "LEFT", "fusion", aa, "n-F2A-2", P)
        f["to_castle_2"] = {"black": x.get("frames", {}).get("black")}
        f["soma_resumed"] = cap.after["facts"] if cap.after else None
        t.keys("none")
        t.run(20)
        return f
    n, chip_n = X.run("N-statue-save-and-cross", demo, dinfo, b"\xff" * T.SRAM_SIZE, body_n)
    res["N"] = n

    def body_power(t):
        arr = FS.wait_arrival(t, FS.TUBE[0], FS.TUBE[1])
        f = {"samus_fresh": arr is not None and FS.sample(t)["max_energy"] == 99, "directory": directory(S, t)}
        t.run(30)
        t.keys("LEFT")
        t.until(400, C.A_GS, 8, "==", AS.GS_IN_GAME)
        t.keys("none")
        f["control"] = AS.wait_control(t)
        f["soma"] = AS.facts(t)
        return f
    pw, chip_pw = X.run("O-power-cycle", demo, dinfo, chip_n, body_power)
    res["O"] = pw

    def body_r(t):
        t.run(30)
        t.keys("none")
        f = {"title": aria_to_title(t), "control": aria_load_file1(t)}
        f.update({"room": "0x%08X" % t.read(C.A_ROOM), "gold": t.read(AS.GOLD)})
        return f
    r, _ = X.run("R-aria-file-select", plain, pinfo, chip_pw, body_r, keys="SELECT")
    res["R"] = r

    sv = n.get("statue_save", {})
    pinned = {
        "the statue save took place": bool(sv.get("entered") and sv.get("control_after")),
        "it wrote Aria slot 0 (file 1, committed), not the live copy": n.get("slots_written_by_the_statue_save") == [0],
        "slot 0 holds the statue-save gold 31337": n.get("slot0_gold") == 31337,
        # since the Aria track's native-save hook A5 (m1-aria-track.md section 12): the statue save is a save point
        # of the adventure. The record gains a checkpoint made in the castle, with Aria's committed copy and Fusion's
        # (its live copy rolled forward), and the live flags stay as they were
        "the statue save made the checkpoint (A5): in the castle, both committed copies, 1 save":
            {k: (n.get("directory_after_statue_save") or {}).get(k) for k in ("live", "flags", "committed", "saves")}
            == {"live": [1, 0], "flags": [7, 0], "committed": [3, 0], "saves": [1, 0]},
        "the crossing wrote the live copy (gold 4242), not slot 0": n.get("slot0_unchanged_by_the_crossing") is True
        and n.get("slot1_gold") == 4242,
        "the return resumed from the live copy (gold 4242)": (n.get("soma_resumed") or {}).get("gold") == 4242,
        "after a power cycle Samus and Soma are fresh": pw.get("samus_fresh") is True
        and AS.fresh(pw.get("soma", {}) or {"level": 0}),
        "Aria's own file select loads the statue save in the save room (gold 31337)":
            r.get("control") is True and r.get("room") == sv.get("room") and r.get("gold") == 31337,
        "every crossing black within the budget": all(
            (n.get(k) or {}).get("black") is not None and n[k]["black"] <= R.BLACK_BUDGET
            for k in ("to_castle_1", "to_station", "to_castle_2")),
    }
    res["pinned_facts"] = pinned
    for k, v in pinned.items():
        if not v:
            P.append("not as documented: " + k)
    res["ownership"] = X.owners
    res["problems"] = P
    return not P and all(res["save_layer"]), res


CHECKS = {"crossing-progress": crossing_progress, "crossing-native-save": crossing_native_save}
