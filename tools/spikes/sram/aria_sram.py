#!/usr/bin/env python3
"""Aria of Sorrow SRAM experiments for docs/design/m1-sram-findings.md (section 3).

Every store into SRAM is recorded by sram_tracer (store pc, caller lr, a heuristic call chain from the stack, frame,
offset, value, previous byte); SRAM loads are aggregated per load instruction. Outputs: build/sram/aria/<name>.csv,
<name>.sav, results.json, and screenshots in build/sram/shots/.

  A1 cold-foreign   power-on over SRAM filled with a pattern (no 0x00 / 0xFF byte), to the title
  A2 magic-foreign  power-on over: the 16-byte magic from A1 kept, every other byte patterned, to the title
                    (foreign bytes inside Aria's own slots: what boot alone does to them)
  A3 new-game       new session over A1's result (Aria's own wipe and magic) with every byte from 0x1B00 up
                    patterned (foreign data outside Aria's window): title, new game on file 1, until controllable
  A4 statue-save    same session: teleport to the save room 0:14 (the diamondsoul test procedure), save at the statue
  A5 soft-reset     same session: SELECT+START, then A+B added (Aria's chord), back to the title
  A6 reboot-load    power-on over A5's SRAM with every byte from 0x1B00 up re-patterned, to the title, then load
                    file 1 and play until controllable

Run: python3 tools/spikes/sram/aria_sram.py   (about 15 s; one tracer at a time)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

OUT = os.path.join(C.OUT, "aria")
A_GS, A_LOCK, A_MENU, A_ROOM, A_HP, A_PUPD = 0x02000010, 0x0200001B, 0x02000064, 0x02000088, 0x0201327A, 0x020004E4
A_SAVESLOT = 0x02000428  # currentSaveSlot (cvaos struct EwramData_unk60 at 0x02000060, field +0x3C8)
SECTOR_TABLE_PTR = 0x08001990  # vanilla literal holding the sector table address (aria_route.py, diamondsoul)
SLOT0, STRIDE = 0x10, 0x47C
GLOBAL = 0x10 + 6 * STRIDE  # 0x1AF8

# Return addresses seen as the first chain entry after WriteAndVerifySramFast's (0x080D82E9), named from the cvaos
# decomp (src/code_08001004.c, src/code_08012744.c, src/main.c) and the disassembly.
CHAIN_NAMES = {
    "0x0800103B": "SramInitialize 0x08001004 (wipe loop)",
    "0x08001073": "SramInitialize 0x08001004 (magic write)",
    "0x08001113": "SramLockSaveSlot 0x080010E4",
    "0x08001153": "SramUnlockSaveSlot 0x08001124",
    "0x08013905": "SaveData_SaveLanguage 0x080138E8",
}


def in_control(t):
    return (t.read(A_GS, 8) == 4 and t.read(A_MENU, 8) == 1 and t.read(A_LOCK, 8) == 0
            and t.read(A_PUPD) != 0 and t.read(A_HP, 16) > 0)


def wait_control(t, maxf=12000):
    spent = 0
    while spent < maxf:
        if in_control(t):
            t.run(60)
            if in_control(t):
                return True
            continue
        t.press("B", 4, 30) if t.read(A_MENU, 8) == 6 else t.press("A", 2, 10)
        spent += 34
    return False


def to_title(t):
    met, _ = t.until(3000, A_GS, 8, "==", 1)
    t.until(3000, A_LOCK, 8, "==", 0)
    t.run(120)
    return met


def new_game(t):
    for _ in range(40):
        if t.read(A_GS, 8) == 2:
            break
        t.press("A", 4, 30)
    t.press("A", 4, 40)
    t.press("A", 4, 40)
    for _ in range(6):
        t.press("START", 4, 40)
        if t.until(300, A_GS, 8, "==", 4)[0]:
            break
        t.press("A", 4, 40)
    return wait_control(t)


def load_file1(t):
    for _ in range(40):
        if t.read(A_GS, 8) == 2:
            break
        t.press("A", 4, 30)
    t.run(60)
    t.press("A", 4, 40)  # file list
    t.press("A", 4, 40)  # file 1
    t.until(900, A_GS, 8, "==", 4)
    return wait_control(t)


def statue_save(t):
    sect = t.read(SECTOR_TABLE_PTR)
    ptr = t.read(t.read(sect + 0 * 4) + 14 * 4)
    t.write(0x020003F8, 32, ptr)
    t.write(0x020003FC, 32, 0)
    t.write(0x02000400, 32, 0x60 | (0x80 << 16))
    t.write(A_MENU + 1, 8, 0)
    t.write(A_MENU, 8, 8)
    entered, _ = t.until(600, A_ROOM, 32, "==", ptr)
    wait_control(t, 1200)
    t.keys("RIGHT")
    t.run(16)
    t.keys("none")
    t.run(30)
    t.press("UP", 4, 20)
    for _ in range(12):
        t.run(30)
        if t.read(A_LOCK, 8) != 0:
            t.press("A", 4, 20)
    ok = wait_control(t, 1200)
    return {"room_ptr": "0x%08X" % ptr, "entered": entered, "control_after": ok}


def scenario(t, name, before, extra=None):
    path = os.path.join(OUT, name + ".csv")
    t.cmd("trace save %s" % path)
    reads = t.cmd("trace reads")["read_pcs"]
    after = t.sram_bytes(name + ".bin")
    with open(os.path.join(OUT, name + ".sav"), "wb") as f:
        f.write(after)
    groups = C.callers(path)
    for g in groups:
        first = (g["chain"].split("|") + ["", ""])[1]
        g["caller"] = CHAIN_NAMES.get(first, "?")
    res = {"frame": t.frame(), "game_state": t.read(A_GS, 8), "save_slot_var": t.read(A_SAVESLOT, 8),
           "writes_by_caller": groups, "reads_by_pc": reads, "bytes_changed": C.diff_ranges(before, after)}
    if extra:
        res.update(extra)
    C.shot(t, "aria-" + name)
    t.cmd("trace clear")
    return res, after


def main():
    os.makedirs(OUT, exist_ok=True)
    results = {}
    t = C.Tracer(C.rom("aria"))
    try:
        t.cmd("sram pattern 1")
        img = t.sram_bytes("a1-in.bin")
        t.cmd("reset")
        t.cmd("trace clear")
        to_title(t)
        results["A1_cold_foreign"], a1 = scenario(t, "A1_cold_foreign", img)
    finally:
        t.close()

    a2_in = bytearray(C.pattern(2))
    a2_in[0:16] = a1[0:16]
    t = C.Tracer(C.rom("aria"))
    try:
        t.sram_load_bytes(bytes(a2_in), "a2-in.bin")
        t.cmd("reset")
        t.cmd("trace clear")
        to_title(t)
        results["A2_magic_foreign"], img = scenario(t, "A2_magic_foreign", bytes(a2_in))
    finally:
        t.close()

    a3_in = bytearray(a1)
    a3_in[0x1B00:] = C.pattern(4)[0x1B00:]
    img = bytes(a3_in)
    t = C.Tracer(C.rom("aria"))
    try:
        t.sram_load_bytes(img, "a3-in.bin")
        t.cmd("reset")
        t.cmd("trace clear")
        to_title(t)
        t.cmd("trace clear")
        ok = new_game(t)
        results["A3_new_game"], img = scenario(t, "A3_new_game", img, {"control": ok})
        st = statue_save(t)
        results["A4_statue_save"], img = scenario(t, "A4_statue_save", img, st)
        # SoftResetCheck (vanilla 0x08000950) ignores the chord when all four keys are new in one frame
        t.keys("SELECT+START")
        t.run(4)
        t.keys("A+B+START+SELECT")
        t.run(6)
        t.keys("none")
        to_title(t)
        results["A5_soft_reset"], img = scenario(t, "A5_soft_reset", img)
    finally:
        t.close()

    keep = bytearray(C.SRAM_SIZE)
    for a, b in ((0, GLOBAL + 8),):
        for i in range(a, b):
            keep[i] = 1
    p3 = C.pattern(3)
    a6_in = bytes(img[i] if keep[i] else p3[i] for i in range(C.SRAM_SIZE))
    t = C.Tracer(C.rom("aria"))
    try:
        t.sram_load_bytes(a6_in, "a6-in.bin")
        t.cmd("reset")
        t.cmd("trace clear")
        to_title(t)
        ok = load_file1(t)
        results["A6_reboot_load"], _ = scenario(t, "A6_reboot_load", a6_in, {"control": ok})
    finally:
        t.close()

    path = C.save_json(os.path.join("aria", "results.json"), results)
    for k, v in results.items():
        extra = {x: v[x] for x in ("control", "entered", "control_after", "room_ptr") if x in v}
        print(k, "gs", v["game_state"], "slotvar", v["save_slot_var"], extra, "changed", v["bytes_changed"][:10])
        for g in v["writes_by_caller"]:
            print("   W", g["chain"][:45], g["caller"][:36], g["writes"], g["frames"], g["ranges"][:6],
                  "chg", g["changed_bytes"])
        for r in v["reads_by_pc"]:
            print("   R", r)
    print("wrote", path)


if __name__ == "__main__":
    main()
