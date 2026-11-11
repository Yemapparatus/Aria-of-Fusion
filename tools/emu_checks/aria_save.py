"""Aria track, progress across a crossing (stage 2 of "progress survives a crossing"): Aria's live copy.

Design and results: docs/design/m1-aria-track.md section 11. Leaving Aria through a crossing writes Soma's complete
state to the active file's live copy (Aria slot 2f + 1) and marks it valid in the kernel directory; an arrival with a
valid live copy resumes from it (position from the arrival record), otherwise starts the fresh game.

Every session runs in the save-chip tracer (tools/sram_trace.py: the emulator lock, a 60 s limit, every chip store
with its PC); the chip is carried from one session to the next. Emulator only (mGBA 0.10.5 with its HLE BIOS).

aria-save-resume   Over a chip where Aria file 1 holds a real statue save:
                   A  plain image (Aria unit, no built-in arrival), SELECT at power-on: new game, statue save in
                      the save room 0:14 (the save-survival route). Slot 0 now holds the committed save.
                   B  loop image (power-on into 03-23; a test define sends 03-23 door 1 to the arrival in Castle
                      Corridor 00-00, so the hand-over is the kernel's real one and no other engine runs): the
                      cold-boot arrival is fresh (D3: nothing live, new-game state); Soma uses his red soul (real MP
                      use), walks; then HP, MP, experience, gold, a soul count, an item, a map bit, an event flag, a
                      warp-room bit and the play time are poked. Walk right through door 1: the live copy on the chip
                      (slot 1) must equal Soma's state before the exit, and after the arrival Aria's whole save state
                      (both EWRAM areas a slot holds, 0x02000094-0x0200037F and 0x0201325C-0x020133EB) must equal it
                      again, apart from the position fields the arrival sets (Soma must stand in 00-00 where the
                      arrival record puts him, not in the room he left) and the play time, which must equal the
                      copy's. Between that set-up and the first controllable frame only MP may change (it regenerates
                      during the fade-in, as on every room entry). Directory: file 0 active, Aria's flag set. The
                      committed slot 0, all of Fusion's rows and the other Aria slots byte-identical to the end of A.
                   C  same image, power cycle: D3, the arrival is fresh again (directory: nothing live) although
                      slot 1 still holds B's copy. Then decision D5: Aria's currentSaveSlot is set to 2 (file 2), Soma
                      leaves: the directory's active file becomes 1, the copy goes to slot 3, slot 1 and the
                      committed slots are untouched, and the arrival resumes from slot 3 with currentSaveSlot 2.
                   D  plain image, SELECT: Aria's normal boot over C's chip. The live copies in slots 1 and 3 are
                      no longer flagged (power cycle), so the boot clears them before the title (vanilla's file
                      select would otherwise offer an odd slot as a suspend save and load it in place of the file's
                      own save); the file select then loads A's statue save, in A's save room. The committed slots
                      are unchanged.
                   E  loop image, power cycle, gold poked, walk out; at the hand-over the live copy on the chip is
                      damaged while the directory still flags it valid, twice: its lock bit set (the load refuses it
                      unread) and its room-entry position zeroed (the load reads it all, then refuses it). Both times
                      the arrival must start the fresh game, not a half-loaded one.
                   F  self-loop image (03-23 door 1 -> the 03-23 arrival) over C's chip, power cycle: two exits in a
                      row, the second with Aria's flag already set; both resume exactly. Every store is replayed over
                      the starting chip: whenever the directory a power-on would choose flags Aria's copy valid, the
                      copy must be complete and unlocked (the kernel order clear, write, mark; a power cut at any
                      store never resumes a torn copy).
                   Every store of A-C, E (up to the deliberate damage) and F must pass the ownership rules and every
                   chip load must run from RAM (sram_trace.classify).
aria-save-linked   The demo image (both hook units, power-on into fusion/s1-west-tube): Samus -> Soma (fresh) ->
                   pokes -> Samus -> Soma: the second arrival in the castle resumes Soma exactly as he left, through
                   a real Fusion start-up in between, with the Fusion unit as it is in the tree at that moment.
"""
import os

from . import _common as C
from . import aria_crossing as AC
from .save_survival import aria_to_title, aria_new_game, aria_statue_save, aria_load_file1

import sram_trace as T  # noqa: E402

TOKEN = 0x03007FF4
A_SLOTSEL = 0x02000428                  # currentSaveSlot
A_FILE_FLAGS = 0x020004CC
PART2 = (0x02000094, 0x02000380)        # slot pieces 2 and 3 in EWRAM
PLAYER = (0x0201325C, 0x020133EC)       # slot piece 1 (player block)
SLOT_LEN = 0x47C
# Fields a resume takes from the arrival record, not from the save (D2): current sector and room, room-entry camera
# and player position.
POSITION_FIELDS = [(0x0200009E, 0x020000A0), (0x02000334, 0x0200033C)]
TIMER = 0x020000AC
# Player block offsets (cvaos include/structs/ewram.h, struct EwramData_unk1325C)
HP, MP, MAXHP, MAXMP, EXP, GOLD = 0x0201327A, 0x0201327C, 0x0201327E, 0x02013280, 0x0201328C, 0x02013290
LEVEL, ITEMS, SOULS, RED_SOUL = 0x02013279, 0x02013294, 0x0201331C, 0x02013269
EVENT_FLAGS = 0x0200033C
GS_IN_GAME = 4
# The loop image's exit (03-23 door 1) leads to Castle Corridor 00-00 (arrival 0x8002), so the resumed Soma stands in
# a different room, with a different camera and position, from the one he left: the position comes from the arrival.
LOOP_TARGET = 0x8002
SELF_TARGET = 0x8001                    # the 03-23 arrival itself (session F)


def position_only(runs):
    """True when the save state changed across the crossing, outside the play time, only in the position fields, and
    did change there (the arrival's room differs from the room left)."""
    pos = [r for r in runs if not r.startswith("0x%08X" % TIMER)]
    return bool(pos) and all(excluded(int(r[:10], 16)) and excluded(int(r[11:], 16)) for r in pos)


def room_is(f, vanilla):
    return f["room"] == "0x%08X" % C.layout.load().to_combined("aria", vanilla)


def slot_chip(S, slot):
    o = S.aria_to_chip(0x10 + SLOT_LEN * slot)
    return o, o + SLOT_LEN


def read_bytes(t, lo, hi):
    return b"".join(t.read(a).to_bytes(4, "little") for a in range(lo, hi, 4))


def save_state(t):
    """The EWRAM a slot holds, in slot order: player block, then 0x02000094-0x0200037F (SaveData_SaveSlotToSram)."""
    return read_bytes(t, *PLAYER) + read_bytes(t, *PART2)


def state_addr(i):
    n = PLAYER[1] - PLAYER[0]
    return PLAYER[0] + i if i < n else PART2[0] + i - n


def excluded(a):
    return any(lo <= a < hi for lo, hi in POSITION_FIELDS) or TIMER <= a < TIMER + 4


def state_diff(x, y, skip_excluded=True):
    """Addresses (EWRAM) where two save states differ, as runs; the position fields and the timer are left out."""
    runs, cur = [], None
    for i in range(min(len(x), len(y))):
        a = state_addr(i)
        if x[i] != y[i] and not (skip_excluded and excluded(a)):
            if cur and cur[1] == a:
                cur[1] = a + 1
            else:
                cur = [a, a + 1]
                runs.append(cur)
    return ["0x%08X-0x%08X" % (lo, hi - 1) for lo, hi in runs]


def u32(b, off):
    return int.from_bytes(b[off:off + 4], "little")


def timer_of(state):
    return u32(state, (PLAYER[1] - PLAYER[0]) + TIMER - PART2[0])


def facts(t):
    return {"level": t.read(LEVEL, 8), "hp": t.read(HP, 16), "max_hp": t.read(MAXHP, 16), "mp": t.read(MP, 16),
            "max_mp": t.read(MAXMP, 16), "exp": t.read(EXP), "gold": t.read(GOLD), "red_soul": t.read(RED_SOUL, 8),
            "soul_counts_0_3": "0x%04X" % t.read(SOULS, 16), "item0": t.read(ITEMS, 8),
            "event_flag_0x20": bool(t.read(EVENT_FLAGS + 4) & 1), "timer": t.read(TIMER),
            "save_slot": t.read(A_SLOTSEL, 8), "file_flags": "0x%02X" % t.read(A_FILE_FLAGS, 8),
            "room": "0x%08X" % t.read(C.A_ROOM), "cur_sector_room": [t.read(0x0200009E, 8), t.read(0x0200009F, 8)],
            "player_px": [AC.sx(t.read(AC.P + 0x42, 16)), AC.sx(t.read(AC.P + 0x46, 16))],
            "camera": [t.read(AC.A_CAM_X, 16), t.read(AC.A_CAM_Y, 16)],
            "facing_left": bool(t.read(AC.P + 0x58, 8) & 0x40)}


def placed_as(f, name):
    """Soma stands where the arrival record puts him (room, screen position, camera after the engine's clamping,
    facing), as the aria-arrive and aria-loop checks require of a fresh arrival."""
    rec = AC.arrival_record(name)
    return (room_is(f, rec["room"]) and f["player_px"] == [rec["x"], rec["y"]]
            and f["camera"] == AC.EXPECT[name]["cam"] and f["facing_left"] == bool(rec["facing"]))


def fresh(f):
    """The new-game state an arrival without a live copy sets up (m1-aria-track.md section 3)."""
    return (f["level"] == 1 and f["hp"] == f["max_hp"] > 0 and f["mp"] == f["max_mp"] and f["exp"] == 0
            and f["gold"] == 0 and f["event_flag_0x20"] and f["red_soul"] == 1 and f["file_flags"] == "0x08")


def controllable(t):
    """As the aria-* checks define it: game mode 4, menu state 1, input priority 0 (the upper 6 bits of 0x0200001B;
    the lower 2 are a key-repeat timer), a live player entity, HP > 0."""
    return (t.read(C.A_GS, 8) == GS_IN_GAME and t.read(C.A_MENU, 8) == 1 and (t.read(C.A_LOCK, 8) >> 2) == 0
            and t.read(C.A_PUPD) != 0 and t.read(HP, 16) > 0)


def wait_control(t, maxf=400):
    """Run frame by frame until Soma is controllable (an arrival; no input needed). Returns the frame or None."""
    start = t.frame()
    while t.frame() - start < maxf:
        if controllable(t):
            return t.frame()
        t.run(1)
    return None


def poke(t, gold=4321):
    """Distinctive state in every part of the slot. Returns what was set."""
    p = {}
    t.write(HP, 16, max(1, t.read(MAXHP, 16) - 17))
    t.write(MP, 16, max(0, t.read(MAXMP, 16) - 9))
    t.write(EXP, 32, 1234)
    t.write(GOLD, 32, gold)
    t.write(SOULS + 1, 8, (t.read(SOULS + 1, 8) & 0x0F) | 0x30)   # soul 3: count 3
    t.write(ITEMS, 8, 7)                                           # item 0: 7 owned
    t.write(0x02000200, 8, t.read(0x02000200, 8) | 0x81)           # two map bits (cvaos unk_B4, the map area)
    t.write(EVENT_FLAGS + 8, 32, t.read(EVENT_FLAGS + 8) | 0x00100400)  # two event flags (0x4A, 0x54)
    t.write(0x02000378, 8, t.read(0x02000378, 8) | 0x04)           # a warp-room bit (cvaos unk_378)
    t.write(TIMER, 32, 0x00123456)                                 # play time (frames), about 5.5 h
    for k, a, b in (("hp", HP, 16), ("mp", MP, 16), ("exp", EXP, 32), ("gold", GOLD, 32), ("timer", TIMER, 32)):
        p[k] = t.read(a, b)
    return p


def walk_out(t, arrival_id, key="RIGHT", maxf=200):
    """Hold `key` until the kernel's token names `arrival_id` (the exit hook has run: the live copy is written and the
    hand-over happened in that frame). Returns the frame or None."""
    t.keys(key)
    met, fr = t.until(maxf, TOKEN, 8, "==", C.token_check(arrival_id))
    t.keys("none")
    return fr if met else None


def wait_resumed(t, maxf=200):
    """After a hand-over into Aria: run until Aria's start-up has replaced the old RAM (game mode leaves 4) and the
    arrival has been set up on the first main-loop pass (game mode 4 again). At the end of that frame the slot areas
    hold exactly what the arrival put there, before the room is loaded or the player runs. Returns the frame."""
    if not t.until(maxf, C.A_GS, 8, "!=", GS_IN_GAME)[0]:
        return None
    met, fr = t.until(maxf, C.A_GS, 8, "==", GS_IN_GAME)
    return fr if met else None


def regen_only(loaded, at_control):
    """The differences between the state the arrival set up and the state at the first controllable frame: during
    the room's fade-in the player already runs and MP regenerates (vanilla behaviour on every room entry), and
    nothing else may change. Returns (ok, MP gained, other differences)."""
    other = [r for r in state_diff(loaded, at_control) if r != "0x%08X-0x%08X" % (MP, MP)]
    off = MP - PLAYER[0]
    gain = int.from_bytes(at_control[off:off + 2], "little") - int.from_bytes(loaded[off:off + 2], "little")
    return (not other and 0 <= gain <= 2), gain, other


def directory(S, chip):
    return S.parse_directory(chip)[0]


def chip_ranges_changed(a, b, ranges):
    return [("0x%04X" % lo, "0x%04X" % hi) for lo, hi in ranges if a[lo:hi] != b[lo:hi]]


class Sessions:
    def __init__(self, out):
        self.out = out
        self.S = C.savelayout.load()
        self.owners = {}
        self.problems = []

    def run(self, tag, img, info, chip, body, keys=None, classify_upto=None, replay=None):
        t = T.Tracer(img, os.path.join(self.out, "tmp"))
        try:
            t.sram_load(chip)
            if keys:
                t.keys(keys)
            t.cmd("reset")
            t.clear_trace()
            ctx = {}
            f = body(t, ctx)
            path = os.path.join(self.out, tag + ".csv")
            t.save_trace(path)
            reads = t.reads()
            after = ctx.get("chip_before_damage") or t.sram()
            final = t.sram()
            t.shot(os.path.join(self.out, tag + "-end.png"))
        finally:
            t.close()
        with open(os.path.join(self.out, tag + ".sav"), "wb") as fh:
            fh.write(final)
        events = T.read_trace(path)
        if ctx.get("damage_frame") is not None:
            events = [e for e in events if e["frame"] <= ctx["damage_frame"]]
        if replay:
            f["replay"] = replay(events, chip)
        own = T.classify(events, T.writers(info), self.S, chip, after, reads)
        self.owners[tag] = {k: own.get(k) for k in ("violations", "first_violations", "by_writer",
                                                    "kernel_rows_differ_from_kernel_writes",
                                                    "bytes_changed_without_a_traced_store", "loads_from_rom", "ok")}
        if own["ok"]:
            os.remove(path)
        else:
            self.problems.append("%s: ownership %r" % (tag, own["first_violations"][:3] or own))
        return f, final


def aria_save_resume():
    out = C.out_dir("aria-save-resume")
    X = Sessions(out)
    S = X.S
    plain, pinfo = C.build_variant("aria-save-plain", units="aria")
    loop, linfo = C.build_variant("aria-save-loop", units="aria", cold_boot_arrival="aria:dance-hall-03-23",
                                  defines={"AOF_ARIA_TEST_EXIT_TARGET": LOOP_TARGET})
    res = {}
    P = X.problems
    s0, s1, s2, s3 = (slot_chip(S, i) for i in range(4))
    aria_rows = S.ranges("aria")

    # A: a real statue save in file 1 (committed slot 0)
    def body_a(t, ctx):
        t.run(30)
        t.keys("none")
        f = {"title": aria_to_title(t), "control": aria_new_game(t)}
        f.update(aria_statue_save(t))
        f["room"] = "0x%08X" % f["room"]
        return f
    fa, chip_a = X.run("A-statue-save", plain, pinfo, b"\xff" * T.SRAM_SIZE, body_a, keys="SELECT")
    fa["slot0_written"] = chip_a[s0[0]:s0[1]] != bytes(SLOT_LEN)
    fa["directory"] = directory(S, chip_a)
    res["A"] = fa
    if not (fa["title"] and fa["control"] and fa["entered"] and fa["control_after"] and fa["slot0_written"]):
        P.append("A: no statue save in slot 0 (%r)" % fa)

    # B: fresh cold-boot arrival, real play and pokes, exit, resume, compare
    def body_b(t, ctx):
        f = {"control_1": wait_control(t)}
        f["directory_at_arrival"] = directory(S, t.sram())
        f["arrival_1"] = facts(t)
        mp0 = t.read(MP, 16)
        t.keys("UP+B")                    # the red soul (soul 0, the opening's): real MP use
        t.run(3)
        t.keys("none")
        t.run(40)
        f["mp_used_by_play"] = mp0 - t.read(MP, 16)
        t.keys("LEFT")
        t.run(20)
        t.keys("none")
        t.run(10)
        f["poked"] = poke(t)
        t.run(2)
        before = save_state(t)
        f["before_frame"] = t.frame()
        f["handover_frame"] = walk_out(t, LOOP_TARGET)
        chip = t.sram()
        ctx["live_copy"] = chip[s1[0]:s1[1]]
        f["directory_after_exit"] = directory(S, chip)
        f["resumed_frame"] = wait_resumed(t)
        loaded = save_state(t)
        f["control_2"] = wait_control(t)
        after = save_state(t)
        f["arrival_2"] = facts(t)
        live = ctx["live_copy"]
        f["live_copy_vs_before"] = state_diff(before, live)
        f["resumed_vs_before"] = state_diff(before, loaded)
        f["resumed_vs_live_copy_all_fields"] = state_diff(live, loaded, False)
        f["position_fields_set_by_arrival"] = state_diff(before, loaded, False)
        f["fade_in_ok"], f["fade_in_mp_regen"], f["fade_in_other_changes"] = regen_only(loaded, after)
        f["timer"] = {"before": timer_of(before), "live_copy": timer_of(live), "resumed": timer_of(loaded),
                      "at_control": timer_of(after)}
        t.run(30)
        return f
    fb, chip_b = X.run("B-leave-and-resume", loop, linfo, chip_a, body_b)
    fb["committed_and_other_rows_changed"] = chip_ranges_changed(chip_a, chip_b, [(r[0], r[1]) for r in
                                                                                    [(aria_rows[0][0], s1[0]),
                                                                                     (s1[1], aria_rows[0][1]),
                                                                                     aria_rows[1]]])
    fb["fusion_rows_changed"] = chip_ranges_changed(chip_a, chip_b, S.ranges("fusion"))
    fb["directory_end"] = directory(S, chip_b)
    res["B"] = fb
    tm = fb["timer"]
    b_ok = (fb["control_1"] and fb["control_2"] and fb["handover_frame"] and fresh(fb["arrival_1"])
            and fb["directory_at_arrival"]["live"] == [0, 0] and fb["mp_used_by_play"] > 0
            and not fb["live_copy_vs_before"] and not fb["resumed_vs_before"]
            and fb["resumed_frame"] and fb["fade_in_ok"]
            and 0 <= tm["live_copy"] - tm["before"] <= fb["handover_frame"] - fb["before_frame"]
            and tm["resumed"] == tm["live_copy"] and 0 <= tm["at_control"] - tm["resumed"] <= 60
            and fb["directory_after_exit"] == {**fb["directory_after_exit"], "active": 0, "live": [2, 0]}
            and fb["arrival_2"]["save_slot"] == 0 and fb["arrival_2"]["file_flags"] == "0x10"
            and placed_as(fb["arrival_2"], "castle-corridor-00-00") and fb["arrival_2"]["cur_sector_room"] == [0, 0]
            and placed_as(fb["arrival_1"], "dance-hall-03-23")
            and position_only(fb["position_fields_set_by_arrival"])
            and not fb["committed_and_other_rows_changed"] and not fb["fusion_rows_changed"])
    if not b_ok:
        P.append("B: leave and resume did not carry Soma's state exactly (see B)")

    # C: power cycle = new adventure (D3); then file 2 carried into the crossing (D5)
    def body_c(t, ctx):
        f = {"control_1": wait_control(t)}
        f["directory_at_arrival"] = directory(S, t.sram())
        f["arrival_1"] = facts(t)
        t.write(A_SLOTSEL, 8, 2)
        f["poked"] = poke(t, gold=777)
        t.run(2)
        before = save_state(t)
        f["handover_frame"] = walk_out(t, LOOP_TARGET)
        chip = t.sram()
        f["directory_after_exit"] = directory(S, chip)
        f["live_copy_file2_vs_before"] = state_diff(before, chip[s3[0]:s3[1]])
        f["resumed_frame"] = wait_resumed(t)
        loaded = save_state(t)
        f["control_2"] = wait_control(t)
        f["arrival_2"] = facts(t)
        f["resumed_vs_before"] = state_diff(before, loaded)
        f["fade_in_ok"], f["fade_in_mp_regen"], f["fade_in_other_changes"] = regen_only(loaded, save_state(t))
        t.run(30)
        return f
    fc, chip_c = X.run("C-cold-boot-and-file-2", loop, linfo, chip_b, body_c)
    fc["slot1_unchanged"] = chip_b[s1[0]:s1[1]] == chip_c[s1[0]:s1[1]]
    fc["committed_slots_unchanged"] = (chip_a[s0[0]:s0[1]] == chip_c[s0[0]:s0[1]]
                                       and chip_a[s2[0]:s2[1]] == chip_c[s2[0]:s2[1]])
    fc["fusion_rows_changed"] = chip_ranges_changed(chip_a, chip_c, S.ranges("fusion"))
    res["C"] = fc
    c_ok = (fc["control_1"] and fc["control_2"] and fc["handover_frame"] and fresh(fc["arrival_1"])
            and fc["directory_at_arrival"]["live"] == [0, 0] and fc["arrival_1"]["save_slot"] == 0
            and fc["directory_after_exit"]["active"] == 1 and fc["directory_after_exit"]["live"] == [0, 2]
            and not fc["live_copy_file2_vs_before"] and not fc["resumed_vs_before"] and fc["fade_in_ok"]
            and fc["arrival_2"]["save_slot"] == 2 and fc["arrival_2"]["gold"] == 777
            and placed_as(fc["arrival_2"], "castle-corridor-00-00")
            and fc["slot1_unchanged"] and fc["committed_slots_unchanged"] and not fc["fusion_rows_changed"])
    if not c_ok:
        P.append("C: D3 (cold boot forgets) or D5 (file 2 carried) failed (see C)")

    # D: Aria's own file select over the chip with live copies in slots 1 and 3 (recorded, see section 11)
    def body_d(t, ctx):
        t.run(30)
        t.keys("none")
        f = {"title": aria_to_title(t)}
        for _ in range(40):
            if t.read(C.A_GS, 8) == 2:
                break
            t.press("A", 4, 30)
        t.run(60)
        f["file_select_slot_at_start"] = t.read(A_SLOTSEL, 8)
        f["control"] = aria_load_file1(t)
        f["loaded"] = facts(t)
        return f
    fd, chip_d = X.run("D-own-file-select", plain, pinfo, chip_c, body_d, keys="SELECT")
    fd["chip_changed"] = chip_ranges_changed(chip_c, chip_d, [(0, T.SRAM_SIZE)])
    fd["aria_slots_changed"] = [i for i in range(4) if chip_c[slot_chip(S, i)[0]:slot_chip(S, i)[1]]
                                != chip_d[slot_chip(S, i)[0]:slot_chip(S, i)[1]]]
    fd["live_slots_cleared"] = all(chip_d[o[0]:o[1]] == bytes(SLOT_LEN) for o in (s1, s3))
    fd["committed_slots_unchanged"] = all(chip_a[o[0]:o[1]] == chip_d[o[0]:o[1]] for o in (s0, s2))
    fd["directory"] = directory(S, chip_d)
    res["D"] = fd
    # The normal boot hides the live copies the directory no longer flags (both, after the power cycle), so the file
    # select loads the statue save of A, not a crossing state.
    if not (fd["title"] and fd["control"] and fd["loaded"]["room"] == fa["room"] and fd["loaded"]["gold"] == 0
            and fd["aria_slots_changed"] == [1, 3] and fd["live_slots_cleared"] and fd["committed_slots_unchanged"]):
        P.append("D: Aria's own file select did not load file 1's statue save (%r)" % fd)

    # E: a damaged live copy that the directory still flags valid -> the fresh game. Two kinds of damage: the slot's
    # lock bit set (the load refuses before reading anything), and the copy's room-entry position zeroed (the load
    # reads the whole slot, then refuses it: the slot areas must be cleared again, or the loaded level would stop the
    # new-game set-up).
    lock = S.aria_to_chip(0x10)
    entry_pos = s1[0] + 0x190 + 0x20 + (0x338 - 0xB4)       # unk_338 / unk_33A inside slot piece 3

    def body_e(kind):
        def body(t, ctx):
            f = {"control_1": wait_control(t)}
            f["poked"] = poke(t, gold=999)
            t.run(2)
            f["handover_frame"] = walk_out(t, LOOP_TARGET)
            chip = t.sram()
            f["directory_after_exit"] = directory(S, chip)
            ctx["chip_before_damage"] = chip
            ctx["damage_frame"] = t.frame()
            if kind == "locked":
                t.cmd("sram fill %d %d 1" % (chip[lock] | 0x02, lock))
            else:
                t.cmd("sram fill 0 %d 4" % entry_pos)
            f["control_2"] = wait_control(t)
            f["arrival_2"] = facts(t)
            t.run(30)
            return f
        return body
    for kind in ("locked", "no-entry-position"):
        fe, _ = X.run("E-damaged-copy-" + kind, loop, linfo, chip_c, body_e(kind))
        res["E-" + kind] = fe
        if not (fe["control_1"] and fe["control_2"] and fe["directory_after_exit"]["live"] == [2, 0]
                and fresh(fe["arrival_2"]) and fe["arrival_2"]["save_slot"] == 0):
            P.append("E (%s): a damaged live copy did not fall back to the fresh game (%r)" % (kind, fe))

    # F: two exits in a row, the second with Aria's flag already set (the case where the kernel order "clear, write,
    # mark" matters), over a self-loop image (03-23 door 1 -> the 03-23 arrival). Every store of the session is
    # replayed over the starting chip: at no store may the directory a power-on would read flag Aria's live copy
    # valid while that copy is not the complete one that was flagged (a power cut there would resume a torn copy).
    selfloop, sinfo = C.build_variant("aria-save-selfloop", units="aria", cold_boot_arrival="aria:dance-hall-03-23",
                                      defines={"AOF_ARIA_TEST_EXIT_TARGET": SELF_TARGET})

    def body_f(t, ctx):
        f = {"control_1": wait_control(t)}
        f["legs"] = []
        for gold in (555, 666):
            leg = {}
            t.write(GOLD, 32, gold)
            t.run(2)
            before = save_state(t)
            leg["directory_before_exit"] = directory(S, t.sram())
            leg["handover_frame"] = walk_out(t, SELF_TARGET)
            leg["resumed_frame"] = wait_resumed(t)
            loaded = save_state(t)
            leg["control"] = wait_control(t)
            leg["resumed_vs_before"] = state_diff(before, loaded)
            leg["gold"] = t.read(GOLD)
            f["legs"].append(leg)
        t.run(10)
        return f
    ff, _ = X.run("F-two-exits", selfloop, sinfo, chip_c, body_f, replay=torn_copy_never_flagged(S))
    res["F"] = ff
    legs = ff["legs"]
    if not (ff["control_1"] and all(lg["handover_frame"] and lg["control"] and not lg["resumed_vs_before"]
                                    for lg in legs)
            and [lg["gold"] for lg in legs] == [555, 666]
            and legs[1]["directory_before_exit"]["live"][0] & 2
            and [m[2] for m in ff["replay"]["marked_at"]].count(0) == 2 and not ff["replay"]["violations"]):
        P.append("F: two exits in a row, or the torn-copy replay, failed (see F)")

    res["ownership"] = X.owners
    res["problems"] = P
    return not P and pinfo["save_layer"] and linfo["save_layer"], res


def torn_copy_never_flagged(S):
    """A replay over the traced stores (see session F). Returns a function (events, starting chip) -> report.

    The chip is rebuilt store by store. Whenever the directory a power-on would choose (savelayout.parse_directory)
    flags Aria (bit 2) for its active file f, slot 2f + 1 must be exactly the copy it held when the flag was set, and
    that slot's lock bit (Aria offset 0x0010, bit 2f + 1) must be clear. A store that breaks this is a moment where a
    power cut would leave a torn or stale copy flagged valid. "marked_at" lists each store after which the chosen
    directory newly flags a file: session F expects exactly two for file 0 (its two exits). The cold boot's own
    directory rewrite can show C's old file-1 flag again for a few stores (one copy torn, the other still the old
    one); its slot 3 is untouched then, so that is no torn copy, and the kernel's power-cut rule covers it."""
    lock = S.aria_to_chip(0x10)

    def flagged(chip):
        d = S.parse_directory(chip)[0]
        if d and d["active"] < 2 and d["live"][d["active"]] & 2:
            return d["active"]
        return None

    def replay(events, start):
        chip = bytearray(start)
        snap, marks, viol, mark_at = None, 0, [], []
        state = flagged(chip)
        if state is not None:
            o = slot_chip(S, 2 * state + 1)
            snap = (state, bytes(chip[o[0]:o[1]]))
        for e in events:
            chip[e["offset"]] = e["value"]
            f = flagged(chip)
            if f is None:
                snap = None
                continue
            o = slot_chip(S, 2 * f + 1)
            if snap is None or snap[0] != f:
                snap = (f, bytes(chip[o[0]:o[1]]))
                marks += 1
                mark_at.append([e["frame"], "0x%04X" % e["offset"], f])
            if bytes(chip[o[0]:o[1]]) != snap[1] or chip[lock] & (1 << (2 * f + 1)):
                if len(viol) < 8:
                    viol.append({"frame": e["frame"], "offset": "0x%04X" % e["offset"], "file": f})
        return {"stores": len(events), "marks": marks, "marked_at": mark_at, "violations": viol}
    return replay


def aria_save_linked():
    """Samus -> Soma (fresh) -> pokes -> Samus -> Soma (resumed), through the real Fusion start-up."""
    out = C.out_dir("aria-save-linked")
    X = Sessions(out)
    S = X.S
    demo, dinfo = C.build_variant("aria-save-demo", units="all", cold_boot_arrival="fusion:s1-west-tube")
    s1 = slot_chip(S, 1)

    def body(t, ctx):
        f = {}
        t.run(60)
        t.keys("LEFT")
        f["to_aria_1"] = t.until(400, C.A_GS, 8, "==", GS_IN_GAME)[0]
        t.keys("none")
        f["control_1"] = wait_control(t)
        f["arrival_1"] = facts(t)
        f["poked"] = poke(t)
        t.run(2)
        before = save_state(t)
        f["handover_frame"] = walk_out(t, 0x0001)
        live = t.sram()[s1[0]:s1[1]]
        f["fusion_in_play"] = t.until(400, C.F_MODE, 16, "==", 1)[0]
        t.run(60)
        f["fusion_area_room"] = [t.read(0x0300002C, 8), t.read(0x0300002D, 8)]
        f["directory_in_fusion"] = directory(S, t.sram())
        f["to_aria_2"] = walk_out(t, 0x8001, key="LEFT", maxf=400)
        f["resumed_frame"] = wait_resumed(t)
        loaded = save_state(t)
        f["control_2"] = wait_control(t)
        f["arrival_2"] = facts(t)
        f["live_copy_vs_before"] = state_diff(before, live)
        f["resumed_vs_before"] = state_diff(before, loaded)
        f["fade_in_ok"], f["fade_in_mp_regen"], f["fade_in_other_changes"] = regen_only(loaded, save_state(t))
        t.run(30)
        return f
    f, chip = X.run("linked", demo, dinfo, b"\xff" * T.SRAM_SIZE, body)
    f["directory_end"] = directory(S, chip)
    ok = (f["to_aria_1"] and f["control_1"] and fresh(f["arrival_1"]) and f["handover_frame"]
          and f["fusion_in_play"] and f["to_aria_2"] and f["resumed_frame"] and f["control_2"]
          and not f["live_copy_vs_before"]
          and not f["resumed_vs_before"] and f["fade_in_ok"] and f["arrival_2"]["gold"] == f["poked"]["gold"]
          and placed_as(f["arrival_2"], "dance-hall-03-23")
          and f["directory_in_fusion"]["live"][0] & 2 and not X.problems)
    return bool(ok) and dinfo["save_layer"], {"session": f, "ownership": X.owners, "problems": X.problems}


CHECKS = {"aria-save-resume": aria_save_resume, "aria-save-linked": aria_save_linked}
