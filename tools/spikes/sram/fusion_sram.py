#!/usr/bin/env python3
"""Fusion SRAM experiments for docs/design/m1-sram-findings.md (section 2).

Every store into SRAM is recorded by sram_tracer (store pc, caller lr, frame, offset, value, previous byte). Each
scenario writes build/sram/fusion/<name>.csv (the raw trace) and contributes to build/sram/fusion/results.json.

  F1 cold-foreign   power-on over SRAM filled with a pattern (no byte 0x00 or 0xFF), 1500 frames
  F2 new-game       same session: title, file A, new game, intro until Samus is controllable (+120 frames)
  F3 soft-reset     same session: A+B+START+SELECT in play, 900 frames
  F4 valid-A        power-on over: Fusion's own bytes from F3 kept (header copies, file A main, 0x7000-0x70BF,
                    0x7100-0x717F, 0x7FE0-0x7FEF); every other byte (file A backup included) patterned; 1500 frames
  F5 live-at-backup power-on over F4's input, but file A's backup slot holds a *different valid* save (two words
                    changed so the checksum still holds), 1500 frames
  F6 main-bad       power-on over F4's input with file A's main slot patterned and its backup slot valid, 1500 frames
  F7 lr-boot        power-on with L+R held (F4's input): the erase prompt's game mode; no keys pressed afterwards

Run: python3 tools/spikes/sram/fusion_sram.py   (about 10 s; one tracer at a time)
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

OUT = os.path.join(C.OUT, "fusion")
F_MODE, F_SUB1 = 0x03000BDE, 0x03000BE0
FILE = 0x1200
A_MAIN, A_BACKUP = 0x0200, 0x1400
FUSION_KEEP = [(0x0000, 0x0100), (A_MAIN, A_MAIN + FILE), (0x7000, 0x70C0), (0x7100, 0x7180), (0x7FE0, 0x7FF0)]

# Callers named from the mf decomp (ref/mf src/sram_misc.c @brief offsets, asm/disasm_0x0807e678.s) and checked by
# disassembly: the lr of the store loop identifies the routine that called SramWrite (0x08004C54).
LR_NAMES = {
    "0x08000C4D": "EraseSram_Unused (0x08000C28)",
    "0x08000C87": "EraseSram (0x08000C60)",
    "0x08000D25": "WriteMostRecentFileToSram (0x08000D08)",
    "0x08000D51": "WriteMostRecentFileBackupToSram (0x08000D34)",
    "0x08004D49": "SramWriteChecked (0x08004D28); see chain for its caller",
}


def keep_mask():
    m = bytearray(C.SRAM_SIZE)
    for a, b in FUSION_KEEP:
        for i in range(a, b):
            m[i] = 1
    return m


def overlay(base, seed, mask):
    p = C.pattern(seed)
    return bytes(base[i] if mask[i] else p[i] for i in range(C.SRAM_SIZE))


def alt_valid_copy(file_bytes):
    """Same save with word 0x40 +1 and word 0x44 -1: different bytes, same 32-bit sum, so Fusion's check passes."""
    b = bytearray(file_bytes)
    w0, w1 = struct.unpack_from("<II", b, 0x40)
    struct.pack_into("<II", b, 0x40, (w0 + 1) & 0xFFFFFFFF, (w1 - 1) & 0xFFFFFFFF)
    return bytes(b)


def fusion_sum_ok(file_bytes):
    words = struct.unpack("<%dI" % (FILE // 4), file_bytes)
    s = sum(words) & 0xFFFFFFFF
    return words[4] == s and words[5] == (~s & 0xFFFFFFFF)


def scenario(t, name, before, frames=None, note=""):
    path = os.path.join(OUT, name + ".csv")
    t.cmd("trace save %s" % path)
    after = t.sram_bytes(name + ".bin")
    with open(os.path.join(OUT, name + ".sav"), "wb") as f:
        f.write(after)
    reads = t.cmd("trace reads")["read_pcs"]
    groups = C.callers(path)
    for g in groups:
        g["caller"] = LR_NAMES.get(g["lr"], "?")
    res = {"note": note, "frame": t.frame(), "game_mode": t.read(F_MODE, 16), "sub_mode": t.read(F_SUB1, 16),
           "writes_by_caller": groups, "reads_by_pc": reads, "bytes_changed": C.diff_ranges(before, after)}
    C.shot(t, "fusion-" + name)
    t.cmd("trace clear")
    return res, after


def boot_from(image, name, frames=1500, keys=None, note=""):
    t = C.Tracer(C.rom("fusion"))
    try:
        t.sram_load_bytes(image, name + "-in.bin")
        if keys:
            t.keys(keys)
        t.cmd("reset")
        t.cmd("trace clear")
        t.run(60 if keys else frames)
        if keys:
            t.keys("none")
            t.run(frames - 60)
        return scenario(t, name, image, note=note)
    finally:
        t.close()


def main():
    os.makedirs(OUT, exist_ok=True)
    results = {}
    # F1-F3 in one session
    t = C.Tracer(C.rom("fusion"))
    try:
        t.cmd("sram pattern 1")
        img = t.sram_bytes("f1-in.bin")
        t.cmd("reset")
        t.cmd("trace clear")
        t.run(1500)
        results["F1_cold_foreign"], img = scenario(t, "F1_cold_foreign", img, note="power-on over full pattern")
        for k in ["START"] + ["A"] * 5:
            t.press(k, 4, 60)
        while t.frame() < 45000:
            if t.read(F_MODE, 16) == 1 and t.read(F_SUB1, 16) == 2:
                break
            t.press("A", 2, 8)
        t.run(120)
        results["F2_new_game"], img = scenario(t, "F2_new_game", img, note="file A, new game, intro to control")
        t.keys("A+B+START+SELECT")
        t.run(10)
        t.keys("none")
        t.run(900)
        results["F3_soft_reset"], img = scenario(t, "F3_soft_reset", img, note="A+B+START+SELECT in play")
    finally:
        t.close()
    valid = img
    results["valid_file_A_checksum_ok"] = fusion_sum_ok(valid[A_MAIN:A_MAIN + FILE])
    mask = keep_mask()
    f4_in = overlay(valid, 2, mask)
    results["F4_valid_A"], _ = boot_from(f4_in, "F4_valid_A", note="Fusion bytes kept, all else patterned")

    alt = alt_valid_copy(valid[A_MAIN:A_MAIN + FILE])
    results["alt_copy_checksum_ok"] = fusion_sum_ok(alt)
    f5_in = bytearray(f4_in)
    f5_in[A_BACKUP:A_BACKUP + FILE] = alt
    results["F5_live_at_backup"], f5_out = boot_from(bytes(f5_in), "F5_live_at_backup",
                                                     note="file A backup = different valid save")
    results["F5_backup_kept"] = f5_out[A_BACKUP:A_BACKUP + FILE] == alt
    results["F5_backup_now_equals_main"] = f5_out[A_BACKUP:A_BACKUP + FILE] == valid[A_MAIN:A_MAIN + FILE]

    f6_in = bytearray(f4_in)
    f6_in[A_BACKUP:A_BACKUP + FILE] = valid[A_MAIN:A_MAIN + FILE]
    f6_in[A_MAIN:A_MAIN + FILE] = C.pattern(3)[A_MAIN:A_MAIN + FILE]
    results["F6_main_bad"], f6_out = boot_from(bytes(f6_in), "F6_main_bad", note="file A main patterned, backup valid")
    results["F6_main_unchanged_in_sram"] = f6_out[A_MAIN:A_MAIN + FILE] == bytes(f6_in[A_MAIN:A_MAIN + FILE])

    results["F7_lr_boot"], _ = boot_from(f4_in, "F7_lr_boot", frames=600, keys="L+R", note="L+R held 60 frames")
    path = C.save_json(os.path.join("fusion", "results.json"), results)
    for k, v in results.items():
        if isinstance(v, dict):
            print(k, "mode", v["game_mode"], "changed", v["bytes_changed"][:12])
            for g in v["writes_by_caller"]:
                print("   W", g["lr"], g["chain"][:34], g["caller"][:30], g["writes"], g["frames"], g["ranges"][:6], "changed", g["changed_bytes"])
            for r in v["reads_by_pc"]:
                print("   R", r)
        else:
            print(k, v)
    print("wrote", path)


if __name__ == "__main__":
    main()
