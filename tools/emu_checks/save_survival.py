"""Save layer: both games' own saves survive each other's start-up and crossings, and still load.

save-survival   Five tracer sessions in a row, the chip carried from one to the next (each well under 60 s):
                A  plain image (both hook units, no built-in arrival), blank chip (0xFF): Fusion's normal boot, new
                   game on file A through the intro until Samus is controllable. Fusion writes file A (checksum
                   checked) and its most-recent-file block.
                B  same image, SELECT held: Aria's normal boot over that chip (its first start-up formats Aria's
                   rows), new game on file 1, then a statue save in the save room 0:14 (the SRAM spike's route:
                   the room is entered by setting Aria's room-change request, then Soma walks to the statue).
                   Fusion's rows must be byte-identical to the end of A; Aria's slot 0 now holds the save.
                C  the demo image (power-on into fusion/s1-west-tube) over that chip: three round trips over the
                   linked pair (six crossings, three Fusion and three Aria start-ups). Fusion's committed copies
                   (the main slots of files A and B; not the backup slots, Fusion's live copies, which every
                   crossing out of Fusion writes) and Aria's rows (magic, the committed slots 0
                   and 2, global word and language; not the live-copy slots 1 and 3, which every crossing out of
                   Aria writes) must be byte-identical to the end of B.
                D  plain image over C's chip: Fusion's own title and file select load file A; Samus must be in play
                   in the area and room she was in at the end of A, with A's energy.
                E  plain image over C's chip, SELECT: Aria's own file select loads file 1; Soma must be controllable
                   in the save room of B.
                Every store of every session must pass the ownership rules, and every load of the chip must come
                from code in RAM (sram_trace.classify).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import os
import struct

from . import _common as C

import sram_trace as T  # noqa: E402

# Fusion (mf decomp)
F_MODE, F_SUB1, F_AREA, F_ROOM = 0x03000BDE, 0x03000BE0, 0x0300002C, 0x0300002D
F_ENERGY = 0x03001310             # gEquipment.currentEnergy (u16; mf include/structs/samus.h, gEquipment 0x03001310)
FILE_A, FILE_LEN = 0x0200, 0x1200
F_FILE_INFO = 0x03000B94          # gSaveFilesInfo[0] (20 bytes per file): +0 exists, +1 corruption status (0 = main
                                  # valid); set by the boot-time validation 0x0807FB84 (its literal 0x0807FC1C)
# Aria (cvaos, DS EMULATOR-TESTS; as in tools/spikes/sram/aria_sram.py)
A_SECTOR_TABLE_LIT = 0x08001990    # VANILLA literal holding the sector table address
A_ROOM_REQ = (0x020003F8, 0x020003FC, 0x02000400)


def fusion_sum_ok(b):
    words = struct.unpack("<%dI" % (FILE_LEN // 4), b)
    s = sum(words) & 0xFFFFFFFF
    return words[4] == s and words[5] == (~s & 0xFFFFFFFF)


# ---------------------------------------------------------------- Fusion

def fusion_in_play(t):
    return t.read(F_MODE, 16) == 1 and t.read(F_SUB1, 16) == 2


def fusion_new_game(t, limit=30000):
    """Title -> file A -> new game -> intro, pressing A, until Samus is in play (the spike's route)."""
    t.run(240)
    for k in ["START"] + ["A"] * 5:
        t.press(k, 4, 60)
    while t.frame() < limit and not fusion_in_play(t):
        t.press("A", 2, 8)
    ok = fusion_in_play(t)
    t.run(120)
    return ok


def fusion_load_file_a(t, limit=9000):
    """Title -> file select -> file A -> START, pressing A through the briefing until Samus is in play. Returns
    (in play, gSaveFilesInfo[0] exists and status bytes as the boot-time validation left them)."""
    t.run(240)
    info = [t.read(F_FILE_INFO, 8), t.read(F_FILE_INFO + 1, 8)]
    start = t.frame()
    t.press("START", 4, 60)
    while t.frame() - start < limit and not fusion_in_play(t):
        t.press("A", 4, 40)
    ok = fusion_in_play(t)
    t.run(60)
    return ok, info


# ---------------------------------------------------------------- Aria

def aria_in_control(t):
    return (t.read(C.A_GS, 8) == 4 and t.read(C.A_MENU, 8) == 1 and t.read(C.A_LOCK, 8) == 0
            and t.read(C.A_PUPD) != 0 and t.read(C.A_HP, 16) > 0)


def aria_wait_control(t, maxf=12000):
    spent = 0
    while spent < maxf:
        if aria_in_control(t):
            t.run(60)
            if aria_in_control(t):
                return True
            continue
        t.press("B", 4, 30) if t.read(C.A_MENU, 8) == 6 else t.press("A", 2, 10)
        spent += 34
    return False


def aria_to_title(t):
    met, _ = t.until(3000, C.A_GS, 8, "==", 1)
    t.until(3000, C.A_LOCK, 8, "==", 0)
    t.run(120)
    return met


def aria_new_game(t):
    for _ in range(40):
        if t.read(C.A_GS, 8) == 2:
            break
        t.press("A", 4, 30)
    t.press("A", 4, 40)
    t.press("A", 4, 40)
    for _ in range(6):
        t.press("START", 4, 40)
        if t.until(300, C.A_GS, 8, "==", 4)[0]:
            break
        t.press("A", 4, 40)
    return aria_wait_control(t)


def aria_load_file1(t):
    for _ in range(40):
        if t.read(C.A_GS, 8) == 2:
            break
        t.press("A", 4, 30)
    t.run(60)
    t.press("A", 4, 40)
    t.press("A", 4, 40)
    t.until(900, C.A_GS, 8, "==", 4)
    return aria_wait_control(t)


def aria_statue_save(t):
    L = C.layout.load()
    sect = t.read(L.to_combined("aria", A_SECTOR_TABLE_LIT))
    ptr = t.read(t.read(sect) + 14 * 4)            # sector 0, room 14: the save room the spike uses
    t.write(A_ROOM_REQ[0], 32, ptr)
    t.write(A_ROOM_REQ[1], 32, 0)
    t.write(A_ROOM_REQ[2], 32, 0x60 | (0x80 << 16))
    t.write(C.A_MENU + 1, 8, 0)
    t.write(C.A_MENU, 8, 8)
    entered, _ = t.until(600, C.A_ROOM, 32, "==", ptr)
    aria_wait_control(t, 1200)
    t.keys("RIGHT")
    t.run(16)
    t.keys("none")
    t.run(30)
    t.press("UP", 4, 20)
    for _ in range(12):
        t.run(30)
        if t.read(C.A_LOCK, 8) != 0:
            t.press("A", 4, 20)
    ok = aria_wait_control(t, 1200)
    return {"room": ptr, "entered": entered, "control_after": ok}


# ---------------------------------------------------------------- the check

def _minus(r, holes):
    """The range r = (lo, hi) without the given holes, as a list of ranges."""
    out = [r]
    for hlo, hhi in holes:
        out = [p for lo, hi in out for p in ((lo, min(hi, hlo)), (max(lo, hhi), hi)) if p[0] < p[1]]
    return out


def rows(S, owner):
    return S.ranges(owner)


def same(a, b, ranges):
    return [("0x%04X" % lo, "0x%04X" % hi) for lo, hi in ranges if a[lo:hi] != b[lo:hi]]


def save_survival():
    out = C.out_dir("save-survival")
    S = C.savelayout.load()
    plain, pinfo = C.build_variant("save-plain", units="all")
    demo, dinfo = C.build_variant("save-demo", units="all", cold_boot_arrival="fusion:s1-west-tube")
    res, problems = {}, []
    owners = {}

    def run(tag, img, info, chip, body, keys=None):
        t = T.Tracer(img, os.path.join(out, "tmp"))
        try:
            t.sram_load(chip)
            if keys:
                t.keys(keys)
            t.cmd("reset")
            t.clear_trace()
            facts = body(t)
            path = os.path.join(out, tag + ".csv")
            t.save_trace(path)
            reads = t.reads()
            after = t.sram()
            t.shot(os.path.join(out, tag + "-end.png"))
        finally:
            t.close()
        with open(os.path.join(out, tag + ".sav"), "wb") as f:
            f.write(after)
        own = T.classify(path, T.writers(info), S, chip, after, reads)
        owners[tag] = {k: own[k] for k in ("violations", "first_violations", "by_writer",
                                           "kernel_rows_differ_from_kernel_writes",
                                           "bytes_changed_without_a_traced_store", "loads_from_rom", "ok")}
        if own["ok"]:
            os.remove(path)
        else:
            problems.append("%s: ownership violations %r" % (tag, own["first_violations"][:3]))
        return facts, after

    # A: Fusion new game on file A
    def body_a(t):
        ok = fusion_new_game(t)
        return {"in_play": ok, "area": t.read(F_AREA, 8), "room": t.read(F_ROOM, 8), "energy": t.read(F_ENERGY, 16),
                "frame": t.frame()}
    fa, chip_a = run("A-fusion-new-game", plain, pinfo, b"\xff" * T.SRAM_SIZE, body_a)
    fa["file_a_checksum_ok"] = fusion_sum_ok(chip_a[FILE_A:FILE_A + FILE_LEN])
    res["A"] = fa
    if not (fa["in_play"] and fa["file_a_checksum_ok"]):
        problems.append("A: no valid Fusion file A after the new game (%r)" % fa)

    # B: Aria new game and statue save
    def body_b(t):
        t.run(30)
        t.keys("none")
        f = {"title": aria_to_title(t), "control": aria_new_game(t)}
        f.update(aria_statue_save(t))
        f["frame"] = t.frame()
        return f
    fb, chip_b = run("B-aria-statue-save", plain, pinfo, chip_a, body_b, keys="SELECT")
    fb["fusion_rows_changed"] = same(chip_a, chip_b, rows(S, "fusion"))
    fb["aria_slot0_written"] = chip_b[0x4A10:0x4E8C] != bytes(0x47C)
    fb["room"] = "0x%08X" % fb["room"]
    res["B"] = fb
    if not (fb["title"] and fb["control"] and fb["entered"] and fb["control_after"] and fb["aria_slot0_written"]):
        problems.append("B: no Aria statue save (%r)" % fb)
    if fb["fusion_rows_changed"]:
        problems.append("B: Aria's start-up or save changed Fusion's rows %r" % fb["fusion_rows_changed"])

    # C: six crossings over the linked pair
    from .save_ownership import cross_linked
    fc, chip_c = run("C-crossings", demo, dinfo, chip_b, lambda t: {"legs": cross_linked(t)})
    # Fusion's live copies (the backup slots of files A and B, chip 0x1400-0x25FF and 0x3800-0x49FF) are written by
    # every crossing out of Fusion since the Fusion track's stage 2 (docs/design/m1-fusion-track.md section 14); the
    # committed copies (the main slots) must stay byte-identical.
    file_rows = [(0x0200, 0x1400), (0x2600, 0x3800)]
    fc["fusion_files_changed"] = same(chip_b, chip_c, file_rows)
    # Aria's live copies (slots 1 and 3, chip 0x4E8C-0x5307 and 0x5784-0x5BFF) are written by every crossing out of
    # Aria since the Aria track's stage 2 (docs/design/m1-aria-track.md section 11); every other Aria row (magic, the
    # committed slots 0 and 2, global word and language) must stay byte-identical.
    aria_live = [(S.aria_to_chip(0x10 + 0x47C * k), S.aria_to_chip(0x10 + 0x47C * k) + 0x47C) for k in (1, 3)]
    fc["aria_rows_changed"] = same(chip_b, chip_c, [p for lo, hi in rows(S, "aria")
                                                     for p in _minus((lo, hi), aria_live)])
    fc["fusion_rows_changed_elsewhere"] = same(chip_b, chip_c, [r for r in rows(S, "fusion") if r[0] < 0x0200
                                                                or r[0] >= 0x4A00])
    res["C"] = fc
    if not all(x["ok"] for x in fc["legs"]):
        problems.append("C: a crossing failed %r" % fc["legs"])
    if fc["fusion_files_changed"] or fc["aria_rows_changed"]:
        problems.append("C: crossings changed saved data: Fusion files %r, Aria rows %r"
                        % (fc["fusion_files_changed"], fc["aria_rows_changed"]))

    # D: Fusion loads file A from its own file select
    def body_d(t):
        f0 = t.frame()
        ok, info = fusion_load_file_a(t)
        return {"in_play": ok, "frames_to_play": t.frame() - f0, "area": t.read(F_AREA, 8), "room": t.read(F_ROOM, 8),
                "energy": t.read(F_ENERGY, 16), "file_a_info_exists_status": info}
    fd, chip_d = run("D-fusion-load", plain, pinfo, chip_c, body_d)
    res["D"] = fd
    # A loaded file: Fusion's start-up found file A valid (exists 1, status 0: the file select shows it), and play
    # starts after the loaded file's briefing, well before a new game's intro would end (about 16,700 frames in A).
    if not (fd["in_play"] and (fd["area"], fd["room"], fd["energy"]) == (fa["area"], fa["room"], fa["energy"])
            and fd["file_a_info_exists_status"] == [1, 0] and fd["frames_to_play"] < 10000):
        problems.append("D: Fusion did not load file A where it was saved (%r vs %r)" % (fd, fa))

    # E: Aria loads file 1 from its own file select
    def body_e(t):
        t.run(30)
        t.keys("none")
        f = {"title": aria_to_title(t), "control": aria_load_file1(t)}
        f["room"] = "0x%08X" % t.read(C.A_ROOM)
        return f
    fe, _ = run("E-aria-load", plain, pinfo, chip_c, body_e, keys="SELECT")
    res["E"] = fe
    if not (fe["title"] and fe["control"] and fe["room"] == fb["room"]):
        problems.append("E: Aria did not load file 1 in the save room (%r, saved in %s)" % (fe, fb["room"]))
    res["ownership"] = owners
    res["problems"] = problems
    return not problems and pinfo["save_layer"] and dinfo["save_layer"], res


CHECKS = {"save-survival": save_survival}
