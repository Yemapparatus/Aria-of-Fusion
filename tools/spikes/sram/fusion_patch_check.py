#!/usr/bin/env python3
"""Check the two byte-level Fusion boot patches on a scratch copy of the ROM (findings section 5.2, patches F2, F3).

The scratch ROM goes to build/sram/tmp/ (git-ignored) and is deleted at the end. Each site is guarded by the SHA-1 of
its vanilla bytes (sram_static.py PATCH_SITES); the script stops if a guard does not match. Replacement bytes are
assembled here from mnemonics:
  F2  0x0807FC0C  bl DmaTransfer; bl WriteMostRecentFileBackupToSram  ->  4 x `mov r8, r8` (Thumb nop, 0x46C0)
  F3  0x0807FCEE  cmp r5, #2  ->  cmp r5, #1   (Thumb `cmp rN, #imm8` = 0x2800 | N << 8 | imm8)

Then, over F5's input from fusion_sram.py (file A main = save S, file A backup = a different valid save S', foreign
bytes elsewhere), boot to the title with and without the patches and compare what happens to file A's backup slot
(the proposed live copy), to Fusion's EWRAM copy of it (0x02039400, what a kernel load would use) and to file C's
range (0x4A00-0x6DFF).

Run after fusion_sram.py: python3 tools/spikes/sram/fusion_patch_check.py   (about 3 s)
"""
import hashlib
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import sram_static as S  # noqa: E402

NOP = 0x46C0  # mov r8, r8


def thumb_cmp_imm(rn, imm):
    return 0x2800 | (rn << 8) | imm


def build_patched(out_path):
    with open(C.rom("fusion"), "rb") as f:
        rom = bytearray(f.read())
    want = {int(g["vanilla"], 16): g for g in S.guards() if g["game"] == "fusion"}
    for a, n in ((0x0807FC0C, 4), (0x0807FC10, 4), (0x0807FCEE, 2)):
        o = a - 0x08000000
        if hashlib.sha1(rom[o:o + n]).hexdigest() != want[a]["sha1"]:
            raise SystemExit("guard mismatch at 0x%08X" % a)
    struct.pack_into("<4H", rom, 0x0807FC0C - 0x08000000, NOP, NOP, NOP, NOP)
    struct.pack_into("<H", rom, 0x0807FCEE - 0x08000000, thumb_cmp_imm(5, 1))
    with open(out_path, "wb") as f:
        f.write(rom)
    return out_path


def boot(rom_path, image, name):
    t = C.Tracer(rom_path)
    try:
        t.sram_load_bytes(image, name + "-in.bin")
        t.cmd("reset")
        t.cmd("trace clear")
        t.run(1500)
        path = os.path.join(C.OUT, "fusion", name + ".csv")
        t.cmd("trace save %s" % path)
        mode = t.read(0x03000BDE, 16)
        # Fusion's EWRAM mirror of SRAM (0x02038000, mf EWRAM_SRAM): file A's backup buffer at mirror + 0x1400
        ew = b"".join(struct.pack("<I", t.read(0x02038000 + 0x1400 + 4 * i)) for i in range(0x1200 // 4))
        return t.sram_bytes(name + ".bin"), C.callers(path), mode, ew
    finally:
        t.close()


def main():
    f5_in_path = os.path.join(C.OUT, "tmp", "F5_live_at_backup-in.bin")
    if not os.path.isfile(f5_in_path):
        raise SystemExit("run fusion_sram.py first (needs %s)" % f5_in_path)
    with open(f5_in_path, "rb") as f:
        img = f.read()
    tmp_rom = os.path.join(C.OUT, "tmp", "fusion-f2f3.gba")
    build_patched(tmp_rom)
    res = {}
    try:
        for tag, rom in (("vanilla", C.rom("fusion")), ("patched_F2_F3", tmp_rom)):
            after, groups, mode, ew = boot(rom, img, "P_" + tag)
            res[tag] = {
                "game_mode": mode,
                "fileA_backup_kept": after[0x1400:0x2600] == img[0x1400:0x2600],
                "ewram_backup_buffer_is_live_copy": ew == img[0x1400:0x2600],
                "fileA_main_kept": after[0x0200:0x1400] == img[0x0200:0x1400],
                "fileC_range_kept": after[0x4A00:0x6E00] == img[0x4A00:0x6E00],
                "fileB_range_kept": after[0x2600:0x4A00] == img[0x2600:0x4A00],
                "bytes_changed": C.diff_ranges(img, after),
                "writes_by_caller": groups,
            }
            r = res[tag]
            print(tag, {k: v for k, v in r.items() if k not in ("writes_by_caller",)})
    finally:
        os.remove(tmp_rom)
    print("wrote", C.save_json(os.path.join("fusion", "patch_check.json"), res))


if __name__ == "__main__":
    main()
