"""Fusion track, shared-save stage: Samus's progress survives a crossing (docs/design/m1-fusion-track.md, section 14).

Every session runs in the save-chip tracer (tools/sram_trace.py: mGBA 0.10.5 with its HLE BIOS, the machine-wide
emulator lock, 60 s per session), which records every store to the chip with its PC, so the checks see both the game
state in RAM and every byte written to the chip. Nothing here says anything about hardware.

fusion-save-resume   Fusion only (--units fusion), the exit sent back into Fusion (AOF_FUSION_TEST_EXIT_TARGET), so
                     the result does not depend on the Aria unit. Two sessions, the chip carried:
                     S0  the plain image over a patterned chip: Fusion's own new game on file A until Samus is in play,
                         which gives a committed Fusion save (file A main, checksum valid).
                     S1  the test image over S0's chip, power-on into the S1 west tube:
                       a  the cold-boot arrival is a fresh game although file A holds a committed save, and the kernel
                          directory says nothing is live;
                       b  state set by real play (a walk through the hatch into room 20 and back: in-game time, map
                          tiles) and by poking RAM (energy and tanks, missiles, power bombs, a beam bit, a suit bit,
                          the event counter, a map bit, a never-reform block count, a sprite global);
                       c  LEFT into the tube: crossing, then Fusion resumes. Every save-relevant RAM region (the list
                          SAVE_STATE, everything Fusion's save holds except what an arrival must set: room, position,
                          camera, Samus's pose and motion, music) is equal before the exit and after the return; Samus
                          stands at the arrival door; the live copy is valid and flagged; the committed copy (file A
                          main) and every row of the chip not Fusion's live copy, own boot rows or the kernel
                          directory are byte-identical to S1's start;
                       d  a second crossing at once: the two live copies differ only in the fields listed in
                          LIVE_COPY_MAY_DIFFER (time, Samus's motion, camera, checksum);
                       e  power cycle (D3) while Fusion's live copy of file 0 is flagged: the cold-boot arrival is
                          fresh again, the directory says file 0 and nothing live, and no Fusion file row changed (the
                          live copies are forgotten, not erased);
                       f  decision D5: gMostRecentSaveFile poked to 1 (as Fusion's file select sets it for file B),
                          then a crossing: the active file becomes 1, the live copy goes to file B's backup slot, file
                          A's rows do not change, and the state survives; then 2 (file C): the active file stays 1;
                          then 0 again: file A active, its Fusion flag set;
                       g  Fusion's soft reset (it does not reach the kernel), then Fusion's own file select loads file
                          A: exactly file 0's live flags are cleared (fusion_file_select_load), and play continues from
                          the committed copy, not from the live one.
                     Every store of S0 and S1 is owned and every chip load runs from RAM (sram_trace.classify).
fusion-save-linked   Both units (--units all, the Aria unit as it is), over a patterned chip: power-on into the tube,
                     four round trips (LEFT into the tube -> Soma in Dance Hall 03-23 -> RIGHT through its door ->
                     Samus in the tube room). Round trip 1 lets Aria's first start-up format its rows. Before round
                     trip 2 the state is poked; after each normal round trip the state comparison of S1 c holds and
                     Samus stands at the door. Round trip 3: while Soma plays, one byte of Fusion's live copy is
                     changed on the chip; Fusion must start a fresh game and clear its flag. Round trip 4 carries the
                     fresh state again. Fusion's committed rows and Aria's committed rows (magic, slots 0 and 2, global
                     word; not the lock byte) are byte-identical over round trip 2. Ownership as above. Aria's own live
                     copy is the Aria track's (reported, not judged).
"""
import os
import struct

from . import _common as C
from .save_survival import fusion_new_game, fusion_load_file_a, fusion_sum_ok

import sram_trace as T  # noqa: E402

# ---- Fusion RAM (mf linker.ld; src/fusion/symbols.txt) ----
MODE, SUB1, AREA, ROOM, DOOR = 0x03000BDE, 0x03000BE0, 0x0300002C, 0x0300002D, 0x0300002E
X, Y, POSE, DIR = 0x0300125A, 0x0300125C, 0x03001245, 0x03001256
EVENT, ENERGY, MAXEN, MISSILES, MAXMISS = 0x03000B87, 0x03001310, 0x03001312, 0x03001314, 0x03001316
PB, MAXPB, BEAMS, SUIT = 0x03001318, 0x03001319, 0x0300131A, 0x0300131C
TIMER, MOSTRECENT, LOADING = 0x03000138, 0x03000B8D, 0x03000B8B
MINIMAP, NEVER_REFORM_COUNT, STABILIZERS = 0x02037C00, 0x03000033, 0x030006AE
XING_EXIT, UNIT_RAM = 0x020334F0, (0x020334F0, 0x02033500)
IN_GAME, SUB_DOOR_TRANSITION, SUB_PLAYING = 1, 1, 2
SPOSE_STANDING, KEY_RIGHT = 0, 0x10
TUBE = (1, 49, 107)                 # crossings/fusion.json arrival 1, s1-west-tube (area, room, door)
TUBE_XY = (224, 575)                # where Fusion's own door load places Samus for that door (fusion-arrive-tube)
FILE_A_MAIN, FILE_A_LIVE, FILE_B_MAIN, FILE_B_LIVE, FILE_LEN = 0x0200, 0x1400, 0x2600, 0x3800, 0x1200

# Everything Fusion's save holds (SramWrite_ToEwram 0x0807F450 and SramWrite_WorldData 0x0807FEA4, read in mf
# asm/disasm_0x0807e678.s), as RAM regions, minus what an arrival sets by design: gCurrentArea/Room/LastDoorUsed,
# gMinimapX/Y (from the position), gCamera and the BG positions, gSamusData / animation / echo / environmental effects
# (position, pose, motion), the music words of gMusicInfo (the arrival room's track) and
# gDisableDrawingSamusAndScrollingFlag (an arrival always draws Samus). Never-reform blocks and collected tanks: the
# parts the save holds (per area, count * 3 and count * 4 bytes, rounded up to words; area a > 0 at slot a + 1).
SAVE_STATE = [("gGameCompletion", 0x03000014, 4), ("gAbilityCount", 0x0300001B, 1),
              ("gSecurityHatchLevelBackup", 0x0300001D, 1), ("gNumberOfNeverReformBlocks", 0x03000033, 8),
              ("gNumberOfCollectedTanks", 0x0300003B, 8), ("byte_0300004D", 0x0300004D, 1),
              ("gSoundEventCounter", 0x03000060, 2), ("gPreviousSoundEvent", 0x03000062, 2),
              ("gInGameTimer", 0x03000138, 4), ("sprite globals (stabilizers .. gWaterLowered)", 0x030006AE, 12),
              ("gEventCounter", 0x03000B87, 1), ("gPreviousNavigationConversation", 0x03000B88, 1),
              ("gPreviousCutscene", 0x03000B89, 1), ("byte_03000B90", 0x03000B90, 1),
              ("gEquipment", 0x03001310, 16), ("gPreventMovementTimer", 0x03001348, 2),
              ("gVisitedMinimapTiles", 0x02037C00, 0x380)]
# Bytes of the 0x1200-byte save format that may differ between two live copies written by two crossings out of the
# same door a few frames apart: checksum, area/room/door, gMinimapX/Y, camera and BG positions, gSamusData,
# animation, echo and environmental effects, the in-game timer, the music words.
LIVE_COPY_MAY_DIFFER = [("checksum", 0x10, 8), ("area/room/door", 0x1D, 3), ("gMinimapX/Y", 0x24, 2),
                        ("gCamera + BG positions", 0x2C, 0x24), ("gSamusData .. environmental effects", 0x60, 0x64),
                        ("gInGameTimer", 0xE4, 4), ("music", 0xE8, 8)]
LIVE_COPY_FIELDS = [("magic", 0x00, 16), ("gGameCompletion", 0x18, 4), ("byte_03000B90", 0x1C, 1),
                    ("gAbilityCount", 0x20, 1), ("gEventCounter", 0x21, 1), ("previous navigation/cutscene", 0x22, 2),
                    ("sound events, 0300004D, security backup", 0x26, 6), ("never-reform/tank counts", 0x50, 16),
                    ("gEquipment", 0xC4, 16), ("gPreventMovementTimer", 0xD4, 2), ("drawing flag", 0xD6, 2),
                    ("sprite globals", 0xD8, 12), ("end marker", 0xF0, 8), ("world data", 0x300, 0xF00)]


def world_regions(t, vanilla_tanks=True):
    """(name, address, length) of the never-reform blocks and collected tanks the save holds, from the counts.
    vanilla_tanks=False leaves the per-area tank lists out: MARS replaces them with one bit array of every minor
    location (its TanksCollected, saved whole; pass that as an extra region), and the vanilla count bytes and list
    addresses then mean something else."""
    out = []
    for a in range(8):
        n = t.read(NEVER_REFORM_COUNT + a, 8) * 3
        n = (n + 3) & ~3
        slot = a if a == 0 else a + 1
        if n:
            out.append(("gNeverReformBlocks[%d]" % a, 0x02036000 + (slot << 9), n))
        n = t.read(NEVER_REFORM_COUNT + 8 + a, 8) * 4 if vanilla_tanks else 0
        if n:
            out.append(("gCollectedTanks[%d]" % a, 0x02037200 + (slot << 8), n))
    return out


def read_bytes(t, addr, n):
    b = bytearray()
    for o in range(0, n, 4):
        b += struct.pack("<I", t.read(addr + o, 32) & 0xFFFFFFFF)
    return bytes(b[:n])


def read_region(t, addr, n):
    if addr % 4 == 0 and n % 4 == 0:
        return read_bytes(t, addr, n)
    return bytes(t.read(addr + i, 8) for i in range(n))


def snapshot(t, extra=(), vanilla_tanks=True):
    """extra: more (name, address, length) regions, e.g. the MARS base's own saved state (mars_base.MARS_SAVE_STATE).
    vanilla_tanks: see world_regions()."""
    regs = SAVE_STATE + list(extra) + world_regions(t, vanilla_tanks)
    return {"%s@0x%08X" % (nm, a): read_region(t, a, n).hex() for nm, a, n in regs}


def state_diff(before, after):
    return sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))


def sample(t):
    return {k: t.read(a, b) for k, (a, b) in {
        "mode": (MODE, 16), "sub1": (SUB1, 16), "area": (AREA, 8), "room": (ROOM, 8), "door": (DOOR, 8), "x": (X, 16),
        "y": (Y, 16), "pose": (POSE, 8), "dir": (DIR, 16), "event": (EVENT, 8), "energy": (ENERGY, 16),
        "max_energy": (MAXEN, 16), "missiles": (MISSILES, 16), "beams": (BEAMS, 8), "timer": (TIMER, 32),
        "file": (MOSTRECENT, 8), "loading": (LOADING, 8), "xing_exit": (XING_EXIT, 32)}.items()}


def in_play(t):
    return t.read(MODE, 16) == IN_GAME and t.read(SUB1, 16) == SUB_PLAYING


def unit_ram_clear(t):
    return all(t.read(a, 32) == 0 for a in range(UNIT_RAM[0], UNIT_RAM[1], 4))


def directory(S, chip):
    return S.parse_directory(chip)[0]


def wait_arrival(t, area, room, maxf=400):
    """Step until Fusion is in game in (area, room) and fading in (the arrival's first room load is done, the timer
    has not run). Returns the frame or None."""
    for _ in range(maxf):
        t.run(1)
        if (t.read(MODE, 16) == IN_GAME and t.read(SUB1, 16) == SUB_DOOR_TRANSITION and t.read(AREA, 8) == area
                and t.read(ROOM, 8) == room and t.read(XING_EXIT, 32) == 0):
            return t.frame()
    return None


def exit_tube(t, maxf=300):
    """Hold LEFT until the exit hook starts a crossing; one frame later (the fade has begun, the timer has stopped,
    nothing the save holds changes any more) take the state snapshot. Returns (frame, snapshot, sample) or Nones."""
    t.keys("LEFT")
    for _ in range(maxf):
        t.run(1)
        if t.read(XING_EXIT, 32) >> 16 == 1:
            t.run(1)
            t.keys("none")
            return t.frame(), snapshot(t), sample(t)
    t.keys("none")
    return None, None, None


def walk_room(t, key, area, room, maxf=900, shoot=True):
    """Hold `key`, shooting every 15 frames, until Fusion is in play in (area, room)."""
    for i in range(maxf // 5):
        t.keys(key + ("+B" if shoot and i % 3 == 0 else ""))
        t.run(5)
        if in_play(t) and t.read(AREA, 8) == area and t.read(ROOM, 8) == room:
            t.keys("none")
            return True
    t.keys("none")
    return False


def poke_state(t):
    """Distinctive values, different from a new game's, in fields Fusion's save holds."""
    for addr, bits, val in ((MAXEN, 16, 399), (ENERGY, 16, 345), (MAXMISS, 16, 50), (MISSILES, 16, 42),
                            (MAXPB, 8, 9), (PB, 8, 7), (BEAMS, 8, 0x01), (SUIT, 8, 0x10), (EVENT, 8, 5),
                            (MINIMAP + 0x40, 32, 0x00F0F00F), (STABILIZERS, 16, 0x15),
                            # world data of Sector 2 (area 3, not loaded here): two never-reform blocks and one
                            # collected tank, in a room number no room has (0xFE), so no room load acts on them
                            (NEVER_REFORM_COUNT + 3, 8, 2), (0x02036800, 32, 0x0201FE01), (0x02036804, 32, 0x0403FE02),
                            (NEVER_REFORM_COUNT + 8 + 3, 8, 1), (0x02037600, 32, 0x070605FE)):
        t.write(addr, bits, val)
    return {"max_energy": 399, "energy": 345, "max_missiles": 50, "missiles": 42, "max_power_bombs": 9,
            "power_bombs": 7, "beams": "0x01", "suit": "0x10", "event": 5, "map_word_0x02037C40": "0x00F0F00F",
            "gAtmosphericStabilizersOnline": "0x15", "never_reform_blocks_area3": 2, "collected_tanks_area3": 1}


def placed_at_door(s):
    return (s["area"], s["room"], s["door"]) == TUBE and (s["x"], s["y"]) == TUBE_XY and s["pose"] == SPOSE_STANDING \
        and s["dir"] == KEY_RIGHT


def live_copy_diff(a, b):
    """Byte ranges of the save format where two live copies differ, outside LIVE_COPY_MAY_DIFFER."""
    ok = bytearray(FILE_LEN)
    for _, off, n in LIVE_COPY_MAY_DIFFER:
        ok[off:off + n] = b"\x01" * n
    bad = [o for o in range(FILE_LEN) if a[o] != b[o] and not ok[o]]
    named = sorted({nm for nm, off, n in LIVE_COPY_FIELDS for o in bad if off <= o < off + n})
    allowed = sorted({nm for nm, off, n in LIVE_COPY_MAY_DIFFER for o in range(FILE_LEN)
                      if a[o] != b[o] and off <= o < off + n})
    return bad, named, allowed


def rows_changed(a, b, ranges):
    return [("0x%04X" % lo, "0x%04X" % hi) for lo, hi in ranges if a[lo:hi] != b[lo:hi]]


def not_fusion_live_or_boot(S):
    """Chip ranges an arrival or a crossing out of Fusion must never change: every row except Fusion's live copies
    (file A and B backups), Fusion's boot-time rows (header copies, most-recent-file block and language, flash test)
    and the kernel directory copies."""
    may = [(0x0000, 0x0100), (FILE_A_LIVE, FILE_A_LIVE + FILE_LEN), (FILE_B_LIVE, FILE_B_LIVE + FILE_LEN),
           (0x7000, 0x70C0), (0x7100, 0x7180), (0x7FE0, 0x7FF0), (S.dir_primary, S.dir_primary + 0x100),
           (S.dir_backup, S.dir_backup + 0x100)]
    out, lo = [], None
    for o in range(T.SRAM_SIZE + 1):
        keep = o < T.SRAM_SIZE and not any(a <= o < b for a, b in may)
        if keep and lo is None:
            lo = o
        elif not keep and lo is not None:
            out.append((lo, o))
            lo = None
    return out


class Session:
    """One tracer session with its ownership verdict."""

    def __init__(self, img, info, chip, out, tag, keys=None):
        self.info, self.chip0, self.out, self.tag = info, chip, out, tag
        self.t = T.Tracer(img, os.path.join(out, "tmp"))
        self.t.sram_load(chip)
        if keys:
            self.t.keys(keys)
        self.t.cmd("reset")
        self.t.clear_trace()

    def finish(self, S):
        t = self.t
        try:
            path = os.path.join(self.out, self.tag + ".csv")
            t.save_trace(path)
            reads = t.reads()
            after = t.sram()
            t.shot(os.path.join(self.out, self.tag + "-end.png"))
        finally:
            t.close()
        with open(os.path.join(self.out, self.tag + ".sav"), "wb") as f:
            f.write(after)
        own = T.classify(path, T.writers(self.info), S, self.chip0, after, reads)
        if own["ok"]:
            os.remove(path)
        keep = {k: own[k] for k in ("violations", "first_violations", "by_writer",
                                    "kernel_rows_differ_from_kernel_writes", "bytes_changed_without_a_traced_store",
                                    "loads_from_rom", "ok")}
        return after, keep

    def abort(self):
        try:
            self.t.close()
        except Exception:  # noqa: BLE001 - best effort while a failure is being reported
            pass


def crossing(t, problems, tag):
    """Exit through the tube and resume in it (Fusion -> Fusion). Returns facts."""
    f = {}
    fr, before, s0 = exit_tube(t)
    if fr is None:
        problems.append("%s: the exit hook never started a crossing" % tag)
        return f
    f["exit_frame"], f["state_at_exit"] = fr, s0
    arr = wait_arrival(t, TUBE[0], TUBE[1])
    if arr is None:
        problems.append("%s: Fusion did not come back into the tube room" % tag)
        return f
    s1 = sample(t)
    after = snapshot(t)
    f["frames_exit_to_fade_in"] = arr - fr
    f["state_after_return"] = s1
    f["save_state_regions_compared"] = len(before)
    f["save_state_differences"] = state_diff(before, after)
    f["unit_ram_clear"] = None
    if f["save_state_differences"]:
        problems.append("%s: state not carried across the crossing: %s" % (tag, f["save_state_differences"]))
    if not placed_at_door(s1):
        problems.append("%s: Samus not placed at the arrival door, standing, facing right: %r" % (tag, s1))
    t.run(30)
    f["in_play_after"] = in_play(t)
    f["unit_ram_clear"] = unit_ram_clear(t)
    if not f["in_play_after"]:
        problems.append("%s: not in play 30 frames after the fade-in" % tag)
    if not f["unit_ram_clear"]:
        problems.append("%s: the unit's one-shot RAM flags are not back to zero" % tag)
    return f


# ---------------------------------------------------------------- the checks

def fusion_save_resume():
    out = C.out_dir("fusion-save-resume")
    S = C.savelayout.load()
    plain, pinfo = C.build_variant("fusion-save-plain", units="fusion")
    f2f, finfo = C.build_variant("fusion-save-f2f", units="fusion", cold_boot_arrival="fusion:1",
                                 defines={"AOF_FUSION_TEST_EXIT_TARGET": 1})
    res, problems = {"save_layer": [pinfo["save_layer"], finfo["save_layer"]]}, []

    # S0: a committed Fusion save on file A, made by Fusion's own new game
    s = Session(plain, pinfo, T.pattern(21), out, "S0-new-game")
    try:
        ok = fusion_new_game(s.t)
        res["S0"] = {"in_play": ok, "frame": s.t.frame(), "energy": s.t.read(ENERGY, 16)}
    except Exception:
        s.abort()
        raise
    chip0, res["S0"]["ownership"] = s.finish(S)
    res["S0"]["file_a_checksum_ok"] = fusion_sum_ok(chip0[FILE_A_MAIN:FILE_A_MAIN + FILE_LEN])
    if not (ok and res["S0"]["file_a_checksum_ok"] and res["S0"]["ownership"]["ok"]):
        problems.append("S0: no committed Fusion file A, or ownership violations (%r)" % res["S0"])
        res["problems"] = problems
        return False, res

    # S1
    s = Session(f2f, finfo, chip0, out, "S1")
    t = s.t
    r = res["S1"] = {}
    try:
        # a. the cold-boot arrival is fresh
        arr = wait_arrival(t, TUBE[0], TUBE[1])
        a = r["a_cold_boot_arrival"] = {"fade_in_frame": arr, "state": sample(t),
                                        "directory": directory(S, t.sram())}
        if arr is None or a["state"]["energy"] != 99 or a["state"]["event"] != 0 or a["state"]["loading"] != 0:
            problems.append("a: the cold-boot arrival is not a fresh game: %r" % a)
        if a["directory"] is None or a["directory"]["live"] != [0, 0] or a["directory"]["active"] != 0:
            problems.append("a: after a cold boot the directory is not 'file 0, nothing live': %r" % a["directory"])
        t.run(20)

        # b. real play (room 20 and back) and poked state
        b = r["b_play"] = {"timer_before": t.read(TIMER, 32)}
        b["room20"] = walk_room(t, "RIGHT", 1, 20)
        b["back_in_49"] = walk_room(t, "LEFT", 1, 49) if b["room20"] else False
        if not (b["room20"] and b["back_in_49"]):
            problems.append("b: the walk to room 20 and back failed (%r)" % b)
        b["timer_after_play"] = t.read(TIMER, 32)
        b["poked"] = poke_state(t)
        chip_b = t.sram()

        # c. the crossing and the return
        c = r["c_crossing"] = crossing(t, problems, "c")
        chip_c = t.sram()
        live1 = chip_c[FILE_A_LIVE:FILE_A_LIVE + FILE_LEN]
        c["live_copy_checksum_ok"] = fusion_sum_ok(live1)
        c["directory"] = directory(S, chip_c)
        c["rows_changed_that_must_not"] = rows_changed(chip_b, chip_c, not_fusion_live_or_boot(S))
        c["committed_file_a_identical_to_S0"] = chip_c[FILE_A_MAIN:FILE_A_MAIN + FILE_LEN] == \
            chip0[FILE_A_MAIN:FILE_A_MAIN + FILE_LEN]
        c["file_b_rows_identical"] = chip_c[FILE_B_MAIN:FILE_B_LIVE + FILE_LEN] == \
            chip0[FILE_B_MAIN:FILE_B_LIVE + FILE_LEN]
        c["most_recent_file"] = t.read(MOSTRECENT, 8)
        if not c["live_copy_checksum_ok"]:
            problems.append("c: file A's live copy (backup slot) has no valid checksum")
        if not (c["directory"] and c["directory"]["active"] == 0 and c["directory"]["live"][0] & 1):
            problems.append("c: the directory does not flag Fusion's live copy of file 0: %r" % c["directory"])
        if c["rows_changed_that_must_not"] or not c["committed_file_a_identical_to_S0"] or not c["file_b_rows_identical"]:
            problems.append("c: rows changed that a crossing must not change: %r" % c["rows_changed_that_must_not"])
        if c["most_recent_file"] != 0:
            problems.append("c: gMostRecentSaveFile is %r after the arrival, not the active file 0" % c["most_recent_file"])

        # d. a second crossing at once: the two live copies agree except time, motion, camera
        d = r["d_second_crossing"] = crossing(t, problems, "d")
        chip_d = t.sram()
        live2 = chip_d[FILE_A_LIVE:FILE_A_LIVE + FILE_LEN]
        bad, named, allowed = live_copy_diff(live1, live2)
        d["live_copies_differ_outside_allowed"] = ["0x%03X" % o for o in bad[:16]]
        d["fields_differing_outside_allowed"] = named
        d["allowed_fields_that_differ"] = allowed
        t1, t2 = struct.unpack_from("<I", live1, 0xE4)[0], struct.unpack_from("<I", live2, 0xE4)[0]
        d["timer_words"] = ["0x%08X" % t1, "0x%08X" % t2]
        if bad:
            problems.append("d: the second live copy differs from the first in %s (offsets %s)"
                            % (named, d["live_copies_differ_outside_allowed"]))
        if not fusion_sum_ok(live2):
            problems.append("d: the second live copy has no valid checksum")

        # e. power cycle (D3) with Fusion's live copy of file 0 flagged (c, d): a new adventure; the live copies are
        #    forgotten, not erased
        g = r["e_power_cycle"] = {"directory_before": directory(S, t.sram())}
        before_reset = t.sram()
        t.cmd("reset")
        arr = wait_arrival(t, TUBE[0], TUBE[1])
        chip_g = t.sram()
        g.update({"fade_in_frame": arr, "state": sample(t), "directory": directory(S, chip_g),
                  "fusion_file_rows_changed": rows_changed(before_reset, chip_g, [(FILE_A_MAIN, FILE_B_LIVE + FILE_LEN)])})
        if not (g["directory_before"] and g["directory_before"]["live"][0] & 1):
            problems.append("e: nothing was flagged before the power cycle, so D3 is not tested: %r"
                            % g["directory_before"])
        if arr is None or g["state"]["energy"] != 99 or g["state"]["max_energy"] != 99 or g["state"]["event"] != 0:
            problems.append("e: the arrival after a power cycle is not fresh: %r" % g["state"])
        if not (g["directory"] and g["directory"]["active"] == 0 and g["directory"]["live"] == [0, 0]):
            problems.append("e: a power cycle did not reset the directory: %r" % g["directory"])
        if g["fusion_file_rows_changed"]:
            problems.append("e: a cold boot changed Fusion's file rows %r" % g["fusion_file_rows_changed"])
        t.run(60)

        # f. decision D5: Fusion's own file index is carried into the crossing (as Fusion's file select sets it)
        f = r["f_file_index"] = {}
        t.write(MOSTRECENT, 8, 1)
        chip_f0 = t.sram()
        f["to_file_b"] = crossing(t, problems, "f/B")
        chip_f1 = t.sram()
        f["directory_after_b"] = directory(S, chip_f1)
        f["file_b_live_checksum_ok"] = fusion_sum_ok(chip_f1[FILE_B_LIVE:FILE_B_LIVE + FILE_LEN])
        f["file_a_rows_unchanged"] = chip_f1[FILE_A_MAIN:FILE_A_LIVE + FILE_LEN] == \
            chip_f0[FILE_A_MAIN:FILE_A_LIVE + FILE_LEN]
        f["most_recent_after_b"] = t.read(MOSTRECENT, 8)
        if not (f["directory_after_b"] and f["directory_after_b"]["active"] == 1
                and f["directory_after_b"]["live"][1] & 1):
            problems.append("f: file B did not become the active file with Fusion's live copy flagged: %r"
                            % f["directory_after_b"])
        if not (f["file_b_live_checksum_ok"] and f["file_a_rows_unchanged"] and f["most_recent_after_b"] == 1):
            problems.append("f: file B's live copy not written alone, or the file in use is not B (%r)" % f)
        t.write(MOSTRECENT, 8, 2)
        f["from_file_c"] = crossing(t, problems, "f/C")
        f["directory_after_c"] = directory(S, t.sram())
        f["most_recent_after_c"] = t.read(MOSTRECENT, 8)
        if not (f["directory_after_c"] and f["directory_after_c"]["active"] == 1 and f["most_recent_after_c"] == 1):
            problems.append("f: a file-C game did not stay on the active file 1: %r" % f["directory_after_c"])
        t.write(MOSTRECENT, 8, 0)
        f["back_to_file_a"] = crossing(t, problems, "f/A")
        f["directory_after_a"] = directory(S, t.sram())
        if not (f["directory_after_a"] and f["directory_after_a"]["active"] == 0
                and f["directory_after_a"]["live"][0] & 1):
            problems.append("f: back on file A, Fusion's live copy of file 0 is not flagged: %r"
                            % f["directory_after_a"])

        # g. Fusion's soft reset (it never reaches the kernel), then its own file select loads file A (the most recent
        #    file): a new adventure for file 0, so both live flags of file 0 are cleared (fusion_file_select_load), and
        #    play continues from the committed copy, not from the live one
        e = r["g_file_select"] = {}
        t.press("A+B+START+SELECT", 6, 60)
        e["mode_after_soft_reset"] = t.read(MODE, 16)
        e["directory_after_soft_reset"] = directory(S, t.sram())
        ok, info = fusion_load_file_a(t)
        e.update({"in_play": ok, "file_info_exists_status": info, "state": sample(t),
                  "directory": directory(S, t.sram())})
        if not ok:
            problems.append("g: Fusion's file select did not load file A after its soft reset")
        if not (e["directory_after_soft_reset"] and e["directory_after_soft_reset"]["live"][0] & 1):
            problems.append("g: the flag of file 0 was not set before the file select, so the test proves nothing")
        if not (e["directory"] and e["directory"]["live"][0] == 0 and e["directory"]["live"][1] & 1):
            problems.append("g: loading file A from Fusion's file select did not clear exactly file 0's flags: %r"
                            % e["directory"])
        if e["state"]["energy"] != res["S0"]["energy"] or e["state"]["max_energy"] == 399:
            problems.append("g: the file select loaded something other than the committed copy: %r" % e["state"])
        t.run(30)
    except Exception:
        s.abort()
        raise
    _, r["ownership"] = s.finish(S)
    if not r["ownership"]["ok"]:
        problems.append("S1: ownership violations %r" % r["ownership"]["first_violations"][:3])
    res["problems"] = problems
    return not problems and all(res["save_layer"]), res


def linked_round_trip(t, problems, tag, in_aria=None):
    """Samus LEFT into the tube -> Soma in Dance Hall 03-23 (LEFT held) -> RIGHT through its door -> Samus back in
    the tube room. Compares the save state before the exit with the state at the return's fade-in. `in_aria` runs
    while Soma is in play (the test's chance to damage Fusion's live copy); then the return must be a fresh game."""
    r = {}
    fr, before, _ = exit_tube(t)
    r["exit_frame"] = fr
    if fr is None:
        problems.append("%s: the exit hook never started a crossing" % tag)
        return r
    t.keys("LEFT")
    a, _ = t.until(400, C.A_GS, 8, "==", 4)
    b, afr = t.until(200, C.A_MENU, 8, "==", 1)
    r["aria_leg"] = {"in_game": bool(a and b), "frame": afr, "room": "0x%08X" % t.read(C.A_ROOM)}
    if not r["aria_leg"]["in_game"]:
        problems.append("%s: Soma never came into play in the Aria arrival room (%r)" % (tag, r["aria_leg"]))
    t.run(20)
    if in_aria:
        r["in_aria"] = in_aria(t)
    t.keys("RIGHT")
    back = wait_arrival(t, TUBE[0], TUBE[1], 600)
    t.keys("none")
    r["fusion_fade_in_frame"] = back
    if back is None:
        problems.append("%s: never came back into the tube room from Aria" % tag)
        return r
    after = snapshot(t)
    r["state_after_return"] = sample(t)
    r["save_state_regions_compared"] = len(before)
    r["save_state_differences"] = state_diff(before, after)
    if in_aria:
        st = r["state_after_return"]
        if (st["energy"], st["max_energy"], st["event"], st["missiles"]) != (99, 99, 0, 10):
            problems.append("%s: a damaged live copy was resumed instead of a fresh game: %r" % (tag, st))
    elif r["save_state_differences"]:
        problems.append("%s: state not carried across Fusion -> Aria -> Fusion: %s"
                        % (tag, r["save_state_differences"]))
    if not placed_at_door(r["state_after_return"]):
        problems.append("%s: Samus not placed at the arrival door: %r" % (tag, r["state_after_return"]))
    t.run(30)
    r["in_play_after"] = in_play(t)
    if not r["in_play_after"]:
        problems.append("%s: not in play 30 frames after the fade-in" % tag)
    return r


def fusion_save_linked():
    out = C.out_dir("fusion-save-linked")
    S = C.savelayout.load()
    demo, info = C.build_variant("fusion-save-demo", units="all", cold_boot_arrival="fusion:1")
    res, problems = {"save_layer": info["save_layer"]}, []
    s = Session(demo, info, T.pattern(22), out, "linked")
    t = s.t
    try:
        res["arrival_fade_in_frame"] = wait_arrival(t, TUBE[0], TUBE[1])
        t.run(30)
        # Round trip 1 also lets Aria's first start-up format its rows, so round trip 2 starts from a formatted chip.
        res["round_trip_1"] = linked_round_trip(t, problems, "round trip 1")
        res["poked"] = poke_state(t)
        t.run(2)
        chip_b = t.sram()
        res["round_trip_2"] = linked_round_trip(t, problems, "round trip 2")
        chip_c = t.sram()
        res["directory"] = directory(S, chip_c)

        # Round trip 3: while Soma plays, one byte of Fusion's live copy is changed on the chip (the event counter's
        # byte; its checksum then fails). Fusion must not resume it: a fresh game, and Fusion's flag cleared.
        def damage(t):
            v = t.sram()[FILE_A_LIVE + 0x21] ^ 0x5A
            t.cmd("sram fill 0x%X 0x%X 1" % (v, FILE_A_LIVE + 0x21))
            return {"offset": "0x%04X" % (FILE_A_LIVE + 0x21), "new_value": v}
        res["round_trip_3_damaged"] = linked_round_trip(t, problems, "round trip 3 (damaged live copy)", damage)
        res["directory_after_damaged_arrival"] = directory(S, t.sram())
        if not (res["directory_after_damaged_arrival"] and not res["directory_after_damaged_arrival"]["live"][0] & 1):
            problems.append("round trip 3: Fusion's flag still set after its live copy failed validation: %r"
                            % res["directory_after_damaged_arrival"])
        # Round trip 4: the next exit rewrites the whole live copy (so every chip byte that changed has a traced
        # store), and the fresh game's state is carried again.
        res["round_trip_4"] = linked_round_trip(t, problems, "round trip 4")
        aria_committed = [(0x4A00, 0x4A10), (0x4A11, 0x4E8C), (0x5308, 0x5784), (0x64F8, 0x6500)]
        res["fusion_committed_rows_changed"] = rows_changed(chip_b, chip_c, [(FILE_A_MAIN, FILE_A_LIVE),
                                                                             (FILE_B_MAIN, FILE_B_LIVE + FILE_LEN)])
        res["aria_committed_rows_changed (lock byte 0x4A10 excluded)"] = rows_changed(chip_b, chip_c, aria_committed)
        res["aria_live_rows_changed (the Aria track's, not judged)"] = rows_changed(chip_b, chip_c,
                                                                                   [(0x4E8C, 0x5308), (0x5784, 0x5C00)])
        res["fusion_live_copy_checksum_ok"] = fusion_sum_ok(chip_c[FILE_A_LIVE:FILE_A_LIVE + FILE_LEN])
        if res["fusion_committed_rows_changed"] or res["aria_committed_rows_changed (lock byte 0x4A10 excluded)"]:
            problems.append("committed rows changed: Fusion %r, Aria %r"
                            % (res["fusion_committed_rows_changed"],
                               res["aria_committed_rows_changed (lock byte 0x4A10 excluded)"]))
        if not (res["directory"] and res["directory"]["live"][0] & 1 and res["fusion_live_copy_checksum_ok"]):
            problems.append("Fusion's live copy of file 0 is not valid and flagged: %r" % res["directory"])
    except Exception:
        s.abort()
        raise
    _, res["ownership"] = s.finish(S)
    if not res["ownership"]["ok"]:
        problems.append("ownership violations %r" % res["ownership"]["first_violations"][:3])
    res["problems"] = problems
    return not problems and info["save_layer"], res


CHECKS = {"fusion-save-resume": fusion_save_resume, "fusion-save-linked": fusion_save_linked}
