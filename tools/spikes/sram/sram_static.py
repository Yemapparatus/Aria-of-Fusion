#!/usr/bin/env python3
"""Static map of every save-chip access path in both ROMs, plus guard hashes for the proposed patch sites.

For each ROM (vanilla addresses throughout):
  literals   every Thumb `ldr rD,[pc,#imm]` whose literal word lies in 0x0E000000-0x0E00FFFF (site, literal, value)
  movs_lsls  every `movs rD,#imm` followed within 4 instructions by `lsls rX,rD,#sh` giving an SRAM address
  calls      every Thumb BL to a save-library routine (named below), with the containing function's start
             (nearest preceding `push {..., lr}`), and every load of the address of Aria's gReadSramFast /
             gVerifySramFast pointer cells (all of Aria's SRAM reads go through those pointers)
  guards     SHA-1 of the vanilla bytes at each proposed patch site (docs/design/m1-sram-findings.md section 5).
             Only hashes are written; no ROM bytes leave the ROM.

The scan decodes every halfword as Thumb, so it over-approximates (data can decode as an instruction). That is safe
for an inventory: a false site costs a look, a missed site would cost a stray write. The runtime traces
(fusion_sram.py, aria_sram.py) are the complement: they show which of these paths actually run and that every SRAM
store executes inside the library routine.

Run: python3 tools/spikes/sram/sram_static.py   (about 5 s; writes build/sram/static.json)
"""
import hashlib
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

CODE_END = 0x08100000

FUSION_FUNCS = {
    0x08000C28: "EraseSram_Unused", 0x08000C60: "EraseSram", 0x08000C98: "unk_c98 (header copies 0 and 2)",
    0x08000CD8: "unk_cd8 (header copy 1)", 0x08000CF0: "unk_cf0 (header copy 2)",
    0x08000D08: "WriteMostRecentFileToSram", 0x08000D34: "WriteMostRecentFileBackupToSram",
    0x08000D60: "ReadAllFilesToEwram", 0x08000D7C: "ReadMostRecentFileToEwram",
    0x08000DA8: "ReadSramHeaderToEwram", 0x08000DD4: "unk_dd4 (0x7000 most-recent block)",
    0x08000DEC: "unk_dec (0x7040 / 0x7080 language copies)", 0x08000E14: "unk_e14 (0x7FF0)",
    0x08000E2C: "unk_e2c (0x7800 demo record)", 0x08004BF0: "SramWriteUnchecked (SRAM reads via a stack copy)",
    0x08004C54: "SramWrite (the only SRAM store loop)", 0x08004CC4: "SramCheck",
    0x08004D28: "SramWriteChecked", 0x0807EEA4: "Sram_ReadAll", 0x0807EF28: "Sram_ReadHeader",
    0x0807FAE0: "SramTestFlash", 0x0807FB84: "unk_7fb84 (per-file validation)",
    0x0807F3AC: "Sram_QuickSave", 0x0807F0F8: "Sram_ProcessIntroSave", 0x0807F2B4: "Sram_ProcessEndingSave",
    0x08080744: "Sram_EraseFile", 0x080807EC: "Sram_CopyFile", 0x08080994: "Sram_SetCurrentFile",
    0x08080068: "SramWrite_MostRecentSaveFile", 0x080801D4: "SramWrite_Language",
}
ARIA_FUNCS = {
    0x080D81A4: "WriteSramFast (the only SRAM store loop)", 0x080D82C8: "WriteAndVerifySramFast",
    0x080D8230: "SetSramFastFunc", 0x08001004: "SramInitialize (wipe + magic)",
    0x08001094: "SramCheckInitialized (magic)", 0x080010E4: "SramLockSaveSlot", 0x08001124: "SramUnlockSaveSlot",
    0x08001164: "SramCheckSaveSlotUnlocked", 0x08012744: "SaveData_LoadSlotFromSram",
    0x080127F0: "sub_080127F0 (new/clear-data slot write)", 0x08012A08: "sub_08012A08 (file delete / relink)",
    0x08012E30: "sub_08012E30 (file copy)", 0x08013038: "sub_08013038 (soul trade, other file)",
    0x08013164: "sub_08013164 (soul trade)", 0x0801352C: "sub_0801352C (save current slot)",
    0x08013620: "SaveData_SaveSlotToSram", 0x08013698: "SaveData_ClearSlotInSram",
    0x08013700: "sub_08013700 (read slot header)", 0x08013788: "sub_08013788 (global word 0x1AF8)",
    0x080137B8: "sub_080137B8 (read global)", 0x080137FC: "sub_080137FC (game-clear flags + slot)",
    0x08013854: "sub_08013854 (read slot header)", 0x080138E8: "SaveData_SaveLanguage",
    0x0801391C: "SaveData_LoadLanguage",
}
ARIA_PTR_CELLS = {0x030052D4: "gReadSramFast", 0x030052D8: "gVerifySramFast"}

# Proposed patch sites: (game, vanilla address, length, kind, purpose). Section 5 of the findings document.
PATCH_SITES = [
    ("fusion", 0x08004C54, 8, "function entry -> ldr r3,=k; bx r3", "SramWrite: kernel write firewall (every Fusion store)"),
    ("fusion", 0x0807FC0C, 4, "bl DmaTransfer -> 2 x nop", "unk_7fb84 status 0: keep the live copy in EWRAM"),
    ("fusion", 0x0807FC10, 4, "bl WriteMostRecentFileBackupToSram -> 2 x nop",
     "unk_7fb84 status 0: no boot-time overwrite of the live copy in SRAM"),
    ("fusion", 0x0807FCEE, 2, "cmp r5,#2 -> cmp r5,#1", "unk_7fb84: validate files A and B only"),
    ("fusion", 0x0807F3AC, 8, "function entry -> ldr r3,=k; bx r3", "Sram_QuickSave: native-save commit hook"),
    ("aria", 0x080D81A4, 8, "function entry -> ldr r3,=k; bx r3", "WriteSramFast: base shift + write firewall"),
    ("aria", 0x080D8280, 4, "literal word (RAM address)", "SetSramFastFunc: gReadSramFast -> kernel read wrapper"),
    ("aria", 0x080D82BC, 4, "literal word (RAM address)", "SetSramFastFunc: gVerifySramFast -> kernel verify wrapper"),
    ("aria", 0x08001004, 8, "function entry -> ldr r3,=k; bx r3", "SramInitialize: format Aria's own offsets only"),
    ("aria", 0x08013620, 8, "function entry -> ldr r3,=k; bx r3", "SaveData_SaveSlotToSram: native-save commit hook"),
]


def load(game):
    with open(C.rom(game), "rb") as f:
        return f.read()


def hw(rom, a):
    o = a - 0x08000000
    return struct.unpack_from("<H", rom, o)[0]


def word(rom, a):
    o = a - 0x08000000
    return struct.unpack_from("<I", rom, o)[0] if 0 <= o <= len(rom) - 4 else None


def func_start(rom, a, limit=0x2000):
    """Nearest preceding `push {..., lr}` (0xB5xx): a heuristic function start."""
    x = a & ~1
    while x > a - limit:
        if (hw(rom, x) & 0xFF00) == 0xB500:
            return x
        x -= 2
    return None


def scan(game, funcs, ptr_cells=None):
    rom = load(game)
    end = min(CODE_END, 0x08000000 + len(rom))
    lits, movs, calls, ptrs = [], [], [], []
    for a in range(0x08000000 + 0xC0, end - 4, 2):
        h = hw(rom, a)
        if (h & 0xF800) == 0x4800:  # ldr rD, [pc, #imm8*4]
            la = ((a + 4) & ~3) + (h & 0xFF) * 4
            v = word(rom, la)
            if v is not None and 0x0E000000 <= v < 0x0E010000:
                lits.append({"site": "0x%08X" % a, "literal_at": "0x%08X" % la, "value": "0x%08X" % v,
                             "function": "0x%08X" % (func_start(rom, a) or 0)})
            if ptr_cells and v in ptr_cells:
                ptrs.append({"site": "0x%08X" % a, "cell": ptr_cells[v], "function": "0x%08X" % (func_start(rom, a) or 0)})
        if (h & 0xF800) == 0x2000:  # movs rD, #imm8
            rd, imm = (h >> 8) & 7, h & 0xFF
            for k in range(1, 5):
                h2 = hw(rom, a + 2 * k)
                if (h2 & 0xF800) == 0x0000 and ((h2 >> 3) & 7) == rd:  # lsls rX, rD, #sh
                    v = imm << ((h2 >> 6) & 31)
                    if 0x0E000000 <= v < 0x0E010000:
                        movs.append({"site": "0x%08X" % a, "lsls_at": "0x%08X" % (a + 2 * k), "value": "0x%08X" % v,
                                     "function": "0x%08X" % (func_start(rom, a) or 0)})
                    break
        if (h & 0xF800) == 0xF000:  # BL prefix
            h2 = hw(rom, a + 2)
            if (h2 & 0xF800) == 0xF800:
                off = ((h & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
                if off & 0x400000:
                    off -= 0x800000
                tgt = a + 4 + off
                if tgt in funcs:
                    fs = func_start(rom, a)
                    calls.append({"site": "0x%08X" % a, "target": "0x%08X" % tgt, "target_name": funcs[tgt],
                                  "caller_function": "0x%08X" % (fs or 0),
                                  "caller_name": funcs.get(fs, "")})
    return {"literals": lits, "movs_lsls": movs, "calls": calls, "pointer_cell_loads": ptrs}


def guards():
    roms = {g: load(g) for g in ("fusion", "aria")}
    out = []
    for game, a, n, kind, purpose in PATCH_SITES:
        o = a - 0x08000000
        out.append({"game": game, "vanilla": "0x%08X" % a, "len": n, "kind": kind, "purpose": purpose,
                    "sha1": hashlib.sha1(roms[game][o:o + n]).hexdigest()})
    return out


def proposed(guard_list):
    """The patch list in the shape of src/*/patches.json (name, engine, at, kind, guard), for an implementer to merge.
    'to' names a kernel routine that does not exist yet."""
    names = {
        0x08004C54: ("fusion-sram-write-firewall", "longjump", "r3", "ksram_fusion_write"),
        0x0807FC0C: ("fusion-boot-keep-live-ewram", "nop", None, None),
        0x0807FC10: ("fusion-boot-keep-live-sram", "nop", None, None),
        0x0807FCEE: ("fusion-boot-validate-two-files", "imm", None, None),
        0x0807F3AC: ("fusion-native-save-commit", "longjump", "r3", "ksram_fusion_quicksave"),
        0x080D81A4: ("aria-sram-write-shift-firewall", "longjump", "r3", "ksram_aria_write"),
        0x080D8280: ("aria-sram-read-shift", "word", None, "ksram_aria_read"),
        0x080D82BC: ("aria-sram-verify-shift", "word", None, "ksram_aria_verify"),
        0x08001004: ("aria-sram-format-own", "longjump", "r3", "ksram_aria_format"),
        0x08013620: ("aria-native-save-commit", "longjump", "r3", "ksram_aria_save_slot"),
    }
    out = []
    for g in guard_list:
        a = int(g["vanilla"], 16)
        name, kind, reg, to = names[a]
        e = {"name": name, "engine": g["game"], "at": g["vanilla"], "kind": kind,
             "guard": {"len": g["len"], "sha1": g["sha1"]}, "why": g["purpose"], "status": "proposed, not built"}
        if reg:
            e["reg"] = reg
        if to:
            e["to"] = to
        out.append(e)
    return out


def main():
    res = {"fusion": scan("fusion", FUSION_FUNCS), "aria": scan("aria", ARIA_FUNCS, ARIA_PTR_CELLS),
           "patch_site_guards": guards()}
    path = C.save_json("static.json", res)
    C.save_json("proposed-patches.json", proposed(res["patch_site_guards"]))
    for g in ("fusion", "aria"):
        r = res[g]
        print(g, "literals", len(r["literals"]), "movs/lsls", len(r["movs_lsls"]), "calls", len(r["calls"]),
              "pointer-cell loads", len(r["pointer_cell_loads"]))
    print("wrote", path)


if __name__ == "__main__":
    main()
