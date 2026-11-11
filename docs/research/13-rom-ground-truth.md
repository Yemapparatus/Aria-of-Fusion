# 13 - ROM ground truth (static analysis of A2CE and AMTE)

Scope: facts measured directly from the two ROM dumps, plus the pointer-site list that ships with the
diamondsoul project (Fuse's own relink data), which is used here as ground truth to calibrate the
heuristics. Every number below was produced by `tools/romfacts.py` or by a short ad-hoc `python3 -I`
check during this session, unless tagged INFERRED.

Reproduce (about 7 s, standard library only, reads the ROMs, writes nothing):

```
cd <project root>
python3 -I tools/romfacts.py \
  "roms/aria-of-sorrow-usa/Castlevania - Aria of Sorrow (USA).gba" \
  "roms/metroid-fusion-usa/Metroid Fusion (USA, Australia).gba" \
  --truth A2CE=<diamondsoul>/research/fuse-data/addrlist-b.txt
```

Tags: **VERIFIED** = measured or read in a file. **INFERRED** = interpretation of measured data.

Note on the Fusion zip the user offered (`~/Downloads/Metroid Fusion (USA, Australia).zip`): its single
member has CRC32 0x6C75479C and 8,388,608 bytes, identical to the ROM already in `roms/` (VERIFIED, read
with `zipfile`, nothing extracted).

---

## Bottom line

* Both ROMs are 8 MiB, carry a valid header, and boot through the **same Nintendo AGB crt0** (ARM `b`
  at 0x08000000 to 0x080000C0, IRQ/System stacks, IRQ vector at 0x03007FFC, `bx` to a Thumb main). Main:
  Aria 0x080001F4, Fusion 0x08000230. Both later copy their IRQ handler to IWRAM. (VERIFIED)
* **Used data:** Aria 0x6511E8 bytes (6.32 MiB; the last non-zero byte is at 0x651163, but vanilla
  zero-filled objects run to 0x086511E8 and code points at them). Fusion 0x79ECC8 bytes (7.62 MiB,
  followed by 0xFF). Together that is 14,614,192 bytes = 13.94 MiB. (VERIFIED)
* **A 16 MiB combined ROM fits** but leaves only about 2.06 MiB of free space, split into an Aria tail
  (1,764,888 B) and a Fusion tail (398,136 B). In a Fuse-randomized Aria, Fuse claims nearly all of
  the Aria tail (0x08651200-0x087ABFFF). **A 32 MiB ROM** leaves 18.06 MiB free. (VERIFIED arithmetic;
  the Fuse claim comes from diamondsoul docs)
* **Relocation:** every branch is PC-relative, so moving a whole game only needs its **absolute ROM
  pointers** fixed. For Aria an exact list already exists: Fuse's `addrlist-b.txt`, with 36,384 sites
  (34,837 aligned and 1,547 unaligned). My scanner finds 100% of them among its candidates. For Fusion
  no list exists. A structural scan accepts 46,922 to 47,927 words, and the INFERRED real count is
  about 45k to 54k. (VERIFIED/INFERRED as marked in section 4)
* **Sound:** Aria uses MP2K/m4a (21 "Smsh" ident literals and 13 literals of the SOUND_INFO_PTR slot
  0x03007FF0). Fusion has **no** Smsh and no 0x03007FF0. It does have MP2K-format data (an 8-byte
  song table at 0x080A8D3C, song headers and PCM wave headers) and two m4a-specific constants.
  This points to an **MP2K-derived driver with a modified runtime**. (VERIFIED evidence, INFERRED
  conclusion)
* **Both saves are SRAM.** Aria uses `SRAM_F_V102` and Fusion uses `SRAM_V112`, so emulator
  save-type detection agrees. Fusion's literals reach up to 0x0E007FE0, so it uses about the whole
  32 KiB. Two saves then do not fit in one standard 32 KiB SRAM without remapping one of them.
  (VERIFIED literals, INFERRED consequence)
* No header self-checks, ROM checksum loops anchored at 0x08000000, or ROM-mirror (0x0A/0x0C) accesses
  were found in reached code. (VERIFIED for reached code, which is 78-87% of each code block)

---

## 1. Identity

| Field | Aria of Sorrow | Metroid Fusion |
|---|---|---|
| File size | 8,388,608 (8 MiB) | 8,388,608 (8 MiB) |
| CRC32 | 35536183 | 6C75479C |
| MD5 | e7470df4d241f73060d14437011b90ce | af5040fc0f579800151ee2a683e2e5b5 |
| SHA-1 | abd71fe01ebb201bcc133074db1dd8c5253776c7 | ca33f4348c2c05dd330d37b97e2c5a69531dfe87 |
| SHA-256 | 910f88d3701e6c9f99c0d63660c14c61d8b79b0c17bfd7b35a15185be36430a5 | a56ce3d7f8f3f4f4d0468d421fff5dd3ee3aec99a58244377e43aae769dc3fe8 |
| Entry word @0x00 | EA00002E (`b 0x080000C0`) | EA00002E (`b 0x080000C0`) |
| Title @0xA0 | `CASTLEVANIA2` | `METROID4USA` |
| Game code @0xAC | A2CE | AMTE |
| Maker @0xB0 | A4 (Konami) | 01 (Nintendo) |
| 0xB2 fixed / unit / device / version | 96 / 00 / 00 / 0 | 96 / 00 / 00 / 0 |
| Complement @0xBD | 0x84 (calc 0x84, OK) | 0x98 (calc 0x98, OK) |
| Logo 0x04-0x9F CRC32 | D0BEB55E | D0BEB55E (identical) |
| 0xB5-0xBB, 0xBE-0xBF | zero | zero |

All rows VERIFIED (`romfacts.py` section 1).

**Save / library id strings** (VERIFIED):
* Aria: `SRAM_F_V102` at 0x0827B224. This is Nintendo's AGB SRAM library, "fast" variant, v1.02
  (INFERRED from the naming convention).
* Fusion: `SRAM_V112` at 0x08289970 (AGB SRAM library v1.12). Fusion also has game-level save magic
  strings at 0x085821E8: `Met4AGB_BackUp01`, `SAVE_END`, `MetroidEpisode4A`, `NIPPONVerE004`,
  `AGBMetroid_USVerE004`, and at 0x08582288: `SELECTSAVENUMBER`, `DATA_SEL_SAVE`, `KEY_LANGUAGE`.
* No EEPROM_V, FLASH_V or FLASH512/1M_V strings, and no SIIRTC_V (RTC) string, in either ROM.

**Toolchain / library strings:**
* Neither ROM has a compiler version string. A keyword scan for GCC, gcc, libgcc, newlib, AGB and
  Copyright found only coincidental byte runs, such as "GCC35S" at 0x085857F7 in Fusion, which sits
  inside compressed-looking data. (VERIFIED)
* Aria keeps C assert-style source paths: `../graph/dr_objhit.h` at 0x080E202C and others, about 40 of
  them, many of the form `../../graph/dr_objhit.h` between 0x081184xx and 0x08119204. It also keeps
  `../../lt_inline.h` (0x08118DC0) and a debug menu string `DEBUG MODE --usr04531--` (0x080E28AC).
  (VERIFIED)
* Fusion keeps staff-roll text such as "SOUND DIRECTOR" and "ENGINEERING DEBUG" around 0x0874C485.
  (VERIFIED)
* Sound driver strings are covered in section 6. The toolchain evidence that does exist is structural:
  both crt0s are the Nintendo AGB SDK crt0 (byte-identical for the first 24 bytes at 0xC0), and Aria
  links Nintendo's m4a library. (VERIFIED bytes, INFERRED attribution)

---

## 2. Free-space map

Runs of a single byte value (0x00 or 0xFF) of at least 4,096 bytes (VERIFIED, section 2 of the script):

**Aria** (pad byte 0x00):

| Start | End (incl.) | Size | Kind |
|---|---|---|---|
| 0x08261289 | 0x08262394 | 0x110C (4.3 KiB) | interior, **real data** |
| 0x0826D65C | 0x0826E85C | 0x1201 (4.5 KiB) | interior, **real data** |
| 0x082787A0 | 0x082799A0 | 0x1201 (4.5 KiB) | interior, **real data** |
| 0x08651164 | 0x087FFFFF | 0x1AEE9C (1,765,020 B) | end padding |

* The interior runs are referenced. Code literals at 0x080141B0/0x080142CC and 0x0801416C/0x08014258
  point at 0x0826E85C and 0x082799A0. Other words point inside the first run, for example a pointer to
  0x08262394 from 0x08118768. These runs are blank buffers or graphics: **not free**. (VERIFIED)
* **The end padding is not all free.** Fuse's relink list contains 7 code literals (at 0x080DE874,
  0x080DE8A0, 0x080DECE0, 0x080DED54, 0x080DEDA8, 0x080DEDAC and 0x080DEDB0) whose values 0x08651164,
  0x08651168 and 0x0865116C point past the last non-zero byte. They are zero-initialised vanilla
  objects. Fuse treats vanilla data as ending at **0x086511E8**: see `ReplaceLink$GameConfig` in
  <diamondsoul>/docs/re/fuse-patches.md lines 21 and 49, and
  <diamondsoul>/docs/RELINK.md line 68. (VERIFIED)
* **Safely usable at the end of vanilla Aria:** 0x086511E8-0x087FFFFF = **1,764,888 B (0x1AEE18)**.
  From 0x08651200 (4-KiB-friendly alignment) it is 1,764,864 B. (VERIFIED)
* **In a Fuse-randomized Aria**, Fuse writes fixed addresses throughout 0x08651200-0x087ABFFF (26
  regions plus an allocator; fuse-patches.md section 3, lines 47-86). The Shanoa/QoL patch reportedly
  starts at 0x087AC000 (same file, line 84). Fuse leaves only the 24-byte gap 0x086511E8-0x086511FF and
  0x087AC000-0x087FFFFF (344,064 B, minus whatever the QoL patch uses). (VERIFIED from docs, not from
  ROM)

**Fusion** (pad byte 0xFF):

| Start | End (incl.) | Size | Kind |
|---|---|---|---|
| 0x082F025D | 0x082F1277 | 0x101B (4.0 KiB) | interior 0x00 run inside data, treat as **real data** |
| 0x0879ECC8 | 0x087FFFFF | 0x61338 (398,136 B) | end padding (0xFF) |

* No word in Fusion points into 0x0879ECC8-0x0879FCC8 (the first 4 KiB past the end), and no literal
  pool word points past the end. (VERIFIED: `past_used_first_4KiB 0`, `lits past used []`)
* **Safely usable at the end of Fusion:** 0x0879ECC8-0x087FFFFF = **398,136 B**. From 0x0879ED00 it is
  398,080 B. (VERIFIED)

---

## 3. Size budget

| Quantity | Bytes | MiB |
|---|---|---|
| Aria used (to Fuse's data end 0x6511E8) | 6,623,720 | 6.317 |
| Fusion used (0x79ECC8) | 7,990,472 | 7.620 |
| Sum | 14,614,192 | 13.937 |
| 16 MiB minus sum | 2,163,024 | 2.063 |
| 32 MiB minus sum | 18,940,240 | 18.063 |

(VERIFIED arithmetic)

* **16 MiB, one game per 8 MiB half:** this is the simplest layout because neither game is compacted.
  Free space is the two tails: 1,764,888 B after Aria and 398,136 B after Fusion. If Fuse's output is
  used for Aria, the Aria tail is mostly Fuse's (section 2), so new Samus/Soma code and assets would
  share about 2 MiB with Fuse. Fuse's largest region, DoubleChaos at 0x08651200-0x086FEFFF (0xADE00 B),
  is only written with `chaos=Double`, and its allocator (0x9D000 B) used at most 0x314 B across 136
  traced configurations (fuse-patches.md lines 53 and 78). The real slack is therefore larger than
  it looks, but it lies at Fuse-controlled addresses. (INFERRED)
* Compacting (packing Fusion directly after Aria at 0x086511E8 or 0x08652000) gains nothing. The
  free total is the same 2.06 MiB, only gathered at the end. (INFERRED)
* **32 MiB:** about 18 MiB is free and every layout choice is easy. The GBA cartridge window
  0x08000000-0x09FFFFFF is exactly 32 MiB. Placing a game at 0x09000000 changes the top byte of its
  pointers from 0x08 to 0x09 (see section 7). (INFERRED)
* Room needed for new player characters: two complete gameplay engines (Samus physics, beams, suits;
  Soma weapons and the soul system) plus cross-game graphics, palettes and sound. These assets will be
  re-encoded for the host engine's VRAM and OAM conventions. A 2 MiB budget is tight; 16 MiB of
  headroom is not. **Recommendation for design: plan for 32 MiB** unless an emulator or flashcart
  target rules it out. (INFERRED)

---

## 4. Pointer census

Definitions:
* Candidate = word value in [0x08000000, 0x08000000 + used).
* Control window = values in [0x09000000, 0x09000000 + used). No real pointer can have such a value
  in an 8 MiB game, so the count measures coincidences.
* Location classes:
  * lit: the word is loaded by a reached Thumb `ldr rX,[pc,#]` or an ARM pc-relative ldr.
  * code: inside reached instruction bytes.
  * blob: inside an LZ77/RLE stream or PCM wave whose header sits at some candidate's target.
  * data: anything else.

| Measure | Aria | Fusion |
|---|---|---|
| Aligned candidates | **45,613** | **55,954** |
| of which odd value (Thumb fn ptr shape) | 5,068 | 6,288 |
| of which 4-aligned value | 38,168 | 33,138 |
| Unaligned candidates (offset % 4 != 0) | 41,295 | 44,327 |
| of which at offset % 4 == 2 | 7,102 | 9,185 |
| Control window 0x09xxxxxx (coincidences) | 4,366 | 6,187 |
| Same-span 0x0A mirror / 0x0C mirror | 4,722 / 4,617 | 5,843 / 6,105 |
| Values past used end, below 8 MiB | 194 (7 real, see 2) | 30 (none in literal pools) |
| Candidates located in the main code block | 10,328 | 16,234 |
| loaded by ldr-pc (lit) | 7,049 | 4,407 |
| Thumb switch-table entries (in code block) | 2,894 | 11,698 |
| in reached instruction bytes (code) | 172 | 74 |
| inside blobs | 4,622 | 6,680 |
| data | 33,770 | 44,793 |
| Control-window hits by class lit / code / blob / data | 0 / 40 / 3,980 / 346 | 0 / 36 / 5,153 / 998 |
| LZ77 streams found at pointer targets (compressed bytes) | 474 (1,304,953) | 388 (2,111,721) |
| RLE streams | 2 (308) | 0 |
| PCM wave headers (bytes incl. samples) | 385 (2,403,263) | 385 (1,762,059) |
| **F1 "strict" accepted** | 30,489 | 46,922 |
| **F3 "strided" accepted** | 35,901 | 47,927 |

All VERIFIED. That both ROMs have 385 wave headers is a coincidence: the two sets differ in addresses
and content hashes.

**Calibration against ground truth (Aria).** The truth is
`<diamondsoul>/research/fuse-data/addrlist-b.txt`, 36,384 sorted hex
addresses. Fuse uses it to rebase every vanilla ROM pointer when relinking. It is described in
<diamondsoul>/docs/re/fuse-patches.md lines 409-415, which says
"10 231 in code literal pools, 26 153 in data". The companion list `addrlist-a.txt` holds 22,896 Thumb
BL sites. (VERIFIED: file read, counts match the doc.)

| Check | Result |
|---|---|
| Truth aligned / unaligned | 34,837 / 1,547 (unaligned by offset mod 4: 1 = 528, 2 = 539, 3 = 480) |
| Truth sites whose value is outside [0x08000000, 0x08651164) | 7 (the zero-tail objects, section 2) |
| Aligned truth sites found among candidates | 34,830 of 34,837 (all except those 7) |
| Unaligned truth sites found among unaligned candidates | 1,547 of 1,547. The other 39,748 unaligned candidates (96%) are coincidences |
| Class lit: in truth / not | 7,019 / 30 |
| Class blob: in truth / not | 5 / 4,617, so blobs are about 99.9% coincidences |
| Class data: in truth / not | 27,711 / 6,059 |
| Truth sites in Fuse's code chunk [0x080000C0, 0x080E0334) | 10,231. My lit + switch-table total is 9,943 |
| Truth values that target the code chunk (function/case pointers) | 5,384 |
| **F1**: TP / FP / FN | 29,857 / 632 / 4,980, so precision 97.9%, recall 85.7% |
| **F3**: TP / FP / FN | 32,987 / 2,914 / 1,850, so precision 91.9%, recall 94.7% |

All VERIFIED (script section 4 with `--truth`).

How the filters work:
* **F1** accepts:
  * literal-pool words;
  * data words with another candidate at most 8 bytes away;
  * isolated odd values whose target-1 is a reached Thumb function entry;
  * isolated even values that start a detected blob or song header, or that some literal pool also
    loads.
* **F3** = F1 plus data words in a constant-stride run (stride 4-32, at least 3 elements) whose values
  are at least half distinct and span less than 1 MiB. This catches arrays of structs that each hold
  one pointer, for example a 12-byte stride at 0x08523018.

Where the false positives are (VERIFIED by sampling; interpretation INFERRED):
* 6,517 of the 10,783 non-truth aligned candidates lie in 0x08200000-0x082FFFFF, mostly
  0x08200000-0x0825FFFF. They are 12-byte records whose bytes happen to read as 0x0808xxxx/0x0810xxxx
  (for example 0x08080828, 0x08101010): small byte quadruples in hitbox/animation-style records, not
  pointers.
* The 0x09 control window predicts only 346 coincidences in the data class, against about 6,000
  observed. Byte 0x08 is far more common in structured data than 0x09, so **a uniform-byte estimate
  under-counts false positives about 17x in structured data**. In blobs the estimate is about right:
  3,980 control hits against 4,617 observed false positives.

**Literal pools against data tables.** In Aria about 10.2k sites (28%) are in code: about 7.0k
`ldr`-pc literals and about 2.9k switch-table entries. About 26.2k (72%) are in data. Fusion has fewer
ROM-pointer literals in code (about 4.4k) but far more switch-table entries (11.7k). Outside the code
block and blobs it has about 33k data-region candidates. (VERIFIED counts; Fusion's split is INFERRED, since its data
side has no ground truth.)

**Estimated real Fusion pointers:** applying Aria's precision and recall to Fusion's F1 and F3 counts
gives roughly 45,900-53,600 aligned sites. Add an unknown number of unaligned sites: Aria has 1,547,
from packed structs. Fusion's 11.7k switch-table words are certain, which shifts the estimate toward
the low end. (INFERRED)

**Mirror and past-the-end use:** no reached literal pool holds a ROM-mirror address.
* Aria's 21 literals in 0x0A000000-0x0DFFFFFF are packed byte constants such as 0x0A0AFBFB and
  0x0C0CFAFA.
* Fusion has one literal in that range, 0x0A4334A0.
* No literal lies in 0x09xxxxxx except 7 in Aria shaped like 0x09FE20F8, which are constants.

Past-the-end literal use is limited to Aria's 7 zero-tail pointers. (VERIFIED)

**Proposed method to separate real pointers from coincidences** (for the Fusion relocation tool; Aria
can use Fuse's list directly):
1. **Code side (exact).** Recursive-descent Thumb disassembly from main. Seed it with BL targets, odd
   literal values, and odd data words that land on `push {..,lr}`. Follow GCC switch tables
   (`ldr rX,=table ... mov pc,rX`). Every ldr-pc literal and switch-table word with a ROM value is a
   pointer. Scan ARM routines for pc-relative ldr. `romfacts.py` `Descent` implements this and covers
   86.7% (Aria) and 78.0% (Fusion) of the main code block. Remaining gap: functions reached only
   through RAM-resident tables.
2. **Mask blobs.** Decode every LZ77 (0x10), RLE (0x30) and Huffman stream and every MP2K wave/song
   structure that a pointer reaches. Treat pointer-shaped words inside them as data. This is safe:
   on Aria, 5 of 4,622 blob hits were real.
3. **Data side.** Accept runs, strided arrays and validated targets (F1/F3). Keep the rejected set as
   a "doubt" list.
4. **Dynamic confirmation.** Run Fusion in an emulator with a 32-bit ROM-read hook. Log every word read
   from ROM whose value is in the ROM range and is later used as a load, DMA source or branch address.
   Drive it with long input movies (100% item runs, all rooms). Union this with steps 1-3. Any doubt
   word never read dynamically stays unrelocated.
5. **Differential test.** Build the relocated image (game at 0x08800000), replay the same movies on
   the original and the relocated ROM, and compare RAM/VRAM/OAM each frame. Any divergence points at a
   missed or wrong site. Use Aria plus Fuse's list as the positive control for the harness itself.
6. Prefer an existing decompilation's relocation data for Fusion if one is usable offline (open
   question).

---

## 5. Boot path

Hand-decoded by `romfacts.py` (`arm_decode`/`thumb_decode`). (VERIFIED)

| Step | Aria | Fusion |
|---|---|---|
| 0x08000000 | `b 0x080000C0` | `b 0x080000C0` |
| 0x080000C0 | `mov r0,#0x12; msr cpsr_fc,r0` (IRQ mode) | same |
| IRQ stack | `ldr sp,=0x03007FA0` (0x080000C8) | `ldr sp,=0x03007FA0` |
| 0x080000CC | `mov r0,#0x1F; msr cpsr_fc,r0` (System mode) | same |
| User/System stack | `ldr sp,=0x03007F00` (0x080000D4) | `ldr sp,=0x03007E60` |
| IRQ vector install | `ldr r1,=0x03007FFC; add r0,pc,#0x18; str r0,[r1]`, handler **0x080000FC** (ARM, in ROM) | same sequence, handler **0x08000104** |
| Main | `ldr r1,=0x080001F5; mov lr,pc; bx r1`, **AgbMain = 0x080001F4 (Thumb)**, pointer literal at 0x080001EC | `ldr r1,=0x08000231`, **main = 0x08000230 (Thumb)** |
| After main returns | `b 0x080000C0` (0x080000F0) | same |
| IRQ handler moved to IWRAM | Thumb code at 0x08000848: DMA3 src 0x080000FC, dst **0x03003CD0**, ctl 0x84000220 (32-bit, 0x220 words), then `[0x03007FFC] = 0x03003CD0` (literals 0x08000898-0x080008A4) | function 0x08000AAC: `bl 0x08002F1C` (copy helper, r0=3), src 0x08000104, dst **0x03000BE8**, size arg 0x200, then `[0x03007FFC] = 0x03000BE8` (literals 0x08000AD0-0x08000AD8) |

* The SVC stack is not set: the BIOS default stays. No BSS clearing in crt0; the game's main does it.
  (VERIFIED, crt0 only)
* Aria's main starts `ldr r0,=0x084F0B14; ldr r0,[r0]` and calls 0x08000804 and 0x080006CC. Fusion's
  main calls 0x08000798, 0x08000A2C and 0x080008B4 and reads IWRAM state at
  0x03000BE5/0x03000002/0x03000BDE. (VERIFIED decode)
* **Code-block extent:**
  * Aria 0x080000C0-0x080DFFD8 by descent coverage. Fuse uses 0x080000C0-0x080E0334 (RELINK.md line
    68).
  * Fusion 0x080000C0-about 0x080A54C4. The last reached instruction before the song table at
    0x080A8D3C is at 0x080A54C4. The script's coverage rule ends the block at 0x080A3ED6.
  (VERIFIED/INFERRED boundary)
* **ARM-mode code in ROM:**
  * both ROMs: crt0 + IRQ handler (0x080000C0-0x08000200);
  * Aria 0x08043100-0x08043B00 (APCS-frame ARM function, probably copied to IWRAM) and 0x080D8900
    (m4a mixer loop);
  * Fusion 0x08003E00-0x08004500 (mixer).
  Other 256-byte "ARM-like" hits in data, such as 0x08265A00 and 0x084F5600, are noise. (VERIFIED
  decode of the three named ranges; roles INFERRED)

---

## 6. Sound engine fingerprint

| Evidence | Aria | Fusion |
|---|---|---|
| "Smsh" (0x68736D53, m4a SoundInfo ident) occurrences | 21, all 4-aligned literal-pool words at 0x080D8738-0x080DA520 (12 reached by descent) | **0** |
| Literal 0x03007FF0 (m4a SOUND_INFO_PTR slot) | 13 at 0x080D8734-0x080D9E84 | **0** |
| Literal 0x00044940 (280896 CPU cycles per frame, used by m4a sample-rate setup) | 1 at 0x080D985C | 1 at 0x08002704 |
| Literal 0x84400004 (FIFO DMA restart control) | 3 at 0x080D8CE0, 0x080D9790, 0x080D99A8 | 4 at 0x080026D0, 0x08003108, 0x08003180, 0x080A5690 |
| MP2K song table `{song header *, u16 ms, u16 me}` | **0x0827CD38**, 495 entries, 162 consecutive strictly verified headers, 8 ldr-pc refs (e.g. 0x080D7404) | **0x080A8D3C**, 745 entries by the loose rule (117 strictly verified), 23 ldr-pc refs (from 0x08002734) |
| m4a MusicPlayer table (12-byte RAM-pointer entries) right before the song table | 8 entries | 0 (none adjacent) |
| Song headers at pointer targets (strict check) | 403 | 664 |
| PCM wave headers at pointer targets | 385 | 385 |
| ARM mixer routine in ROM | 0x080D8900 area | 0x08003E00-0x08004500 |
| BIOS sound SWIs in reached code | none seen | `swi 0x1F` (MidiKey2Freq) x1, `swi 0x19` (SoundBias) x2 at 0x08004BB8-0x08004BC6 |

All VERIFIED.

* **Aria: MP2K (m4a) confirmed.** The Smsh ident, the 0x03007FF0 slot, the m4a constants, the
  MusicPlayer and song tables, and an ARM mixer all cluster at 0x080D7000-0x080DA600. (INFERRED
  library location from the literal cluster)
* **Fusion: MP2K data formats, modified driver.** Song table layout, song headers whose track pointers
  lead to MP2K command bytes (>= 0x80), wave headers, and two m4a constants are all present. The m4a
  ident/slot mechanism is absent. The driver lives at about 0x08001xxx-0x08004Exx (song-table refs from
  0x08002734, mixer at 0x08003E00). Tools that understand Sappy/MP2K data should read Fusion's music
  data. Code written against m4a's API (`m4aSongNumStart` and similar) will not exist in Fusion under
  the same contract. (INFERRED)
* Consequence for cross-game audio: both games use MP2K-shaped songs and voicegroups, so moving songs
  or sound effects between games is a data-format port, not a codec port. The two drivers would not
  run at the same time; each game owns the sound hardware while it runs. (INFERRED)

---

## 7. Other facts that matter for a combined ROM

**SRAM** (aligned words in [0x0E000000, 0x0E010000); "literal" = loaded by a reached ldr-pc; VERIFIED):
* Aria: 536 aligned words in range (almost all coincidences). **49 literal sites** with only 5 distinct
  values: 0x0E000010 (x16), 0x0E0001A0 (x18), 0x0E0001C0 (x10), 0x0E001AF8 (x3), 0x0E001AFC (x2).
  Highest literal is 0x0E001AFC.
* Fusion: 667 aligned words in range. **9 literal sites**, 7 distinct values: 0x0E000080, 0x0E000200,
  0x0E001400, 0x0E007000, 0x0E007100 (x3), 0x0E007800, 0x0E007FE0. Highest literal is 0x0E007FE0.
* INFERRED: Fusion lays data out across the whole 32 KiB, and Aria's footprint starts low; its upper
  bound is not proven statically. A combined save needs one game's SRAM base remapped. The few literal
  sites make this a small patch: 49 and 9 sites, plus the save library's own address arguments.

**Header / checksum checks** (VERIFIED for reached code):
* No ldr-pc literal points into the header range 0x08000000-0x080000BF in either ROM.
* The value 0x08000000 never appears as a literal: its 42 (Aria) and 46 (Fusion) occurrences are all
  in data.
* No hard-coded game-code checks or ROM-base-anchored checksum loops were found.
* Fuse's ChecksumDisplay writes a table and code in Fuse free space (fuse-patches.md line 58); it is
  not a vanilla check.

**SWIs reached** (VERIFIED):
* Aria: `swi 0x01` RegisterRamReset then `swi 0x00` **SoftReset** back to back at
  0x080D814A/0x080D814C (the only `01 DF 00 DF` pair in the first MiB). Also 0x04, 0x05, 0x06 x2,
  0x08, 0x0A, 0x0B, 0x0E, 0x11, and 7 x `swi 0xAB` at 0x080DFE3A-0x080E02B4 (0xAB is the Thumb
  semihosting call: leftover debug-print stubs, INFERRED).
* Fusion: 0x02, 0x03, 0x07 x2, 0x0B, 0x0C, 0x11, 0x12, 0x19 x2, 0x1F. There is **no**
  SoftReset/RegisterRamReset pair in reached code or anywhere in the first MiB.
* SoftReset restarts at 0x08000000 (or 0x02000000, per the flag at 0x03007FFA). In a combined ROM it
  restarts whatever sits at the ROM base, not necessarily the calling game. (INFERRED)

**IO / IWRAM literals** (VERIFIED, all aligned / ldr-pc):
* Aria: IE 11/3, IME 9/9, WAITCNT 9/8, DMA3SAD 195/180, 0x03007FF8 (BIOS IF mirror) 4/4,
  0x03007FFC 2/2.
* Fusion: IE 42/39, IME 40/37, WAITCNT 4/4, DMA3SAD 356/344, 0x03007FFC 2/2.
* Both programs write WAITCNT themselves (INFERRED: each sets its own ROM wait states). The settings
  should be compared before mixing code from one game into the other.

**Address-class tests:** a search for `lsr rX,#24; cmp rX,#imm` found 6 (Aria) and 11 (Fusion) sites
with imm 8 in the first MiB. Most `lsr #24` uses are byte extraction, so this is not evidence of
ROM-range checks. It has to be reviewed if a game is placed at 0x09xxxxxx. (VERIFIED counts,
INFERRED meaning)

---

## What this means for a combined ROM

1. **Layout choice.** 16 MiB works with both games at their own 8 MiB halves (0x08000000 and
   0x08800000). Only 2.06 MiB is free, and with Fuse most of it is Fuse's. 32 MiB removes the space
   problem. In either case one game must move off 0x08000000. Keeping a moved game inside
   0x08xxxxxx (base 0x08800000) keeps the top pointer byte at 0x08, which avoids any `>>24 == 8` style
   checks.
2. **Which game moves.**
   * *Move Aria:* its complete pointer list exists (36,384 sites, plus the 7 zero-tail ones, which are
     included). But Fuse writes code and pointers at fixed 0x0865xxxx-0x087Axxxx addresses and assumes
     base 0x08000000. Fuse's output would need relocating too: its writes are catalogued in
     <diamondsoul>/docs/re/fuse-patches.md section 4 and
     `docs/re/fuse-rom-usage.json`.
   * *Move Fusion:* Aria and Fuse stay byte-for-byte native. A Fusion pointer list has to be built
     (section 4 method, about 45-54k sites).
   Both are feasible; this is the main architectural decision these facts feed. (INFERRED)
3. **Only absolute pointers need fixing.** Thumb BL (22,896 sites in Aria), conditional branches and
   the crt0 `b` are PC-relative and survive a whole-block move. The crt0's `ldr r1,=main` literal, the
   IRQ handler source literal and the ARM routines' literal pools are absolute and must be in the
   list. For Aria they are (for example 0x080001EC). (VERIFIED for Aria list membership of
   0x080001EC; INFERRED in general)
4. **Switching games at runtime = soft reboot into the other game's crt0.** The two games clash in
   IWRAM:
   * stacks 0x03007F00 / 0x03007E60;
   * IRQ handlers at 0x03003CD0 / 0x03000BE8;
   * m4a's 0x03007FF0 slot in Aria.
   Each game expects to own all RAM and the sound hardware. A switch has to wipe RAM, run the target
   game's crt0 at its own base (+0xC0), and pass persistent cross-game state through SRAM or a RAM
   window that neither game touches (open question). Aria's SoftReset at 0x080D814C must be redirected
   if Aria is not at the ROM base.
5. **One header.** The combined ROM keeps one header and one game code. Emulator override databases
   key on the game code, but both games are SRAM and declare it with an `SRAM_` library string, so
   save detection is consistent either way.
6. **Saves.** Fusion appears to use about the full 32 KiB. The design must budget SRAM explicitly:
   remap one game, compress, or use 64 KiB SRAM if the targets support it.
7. **Audio porting** between the games is MP2K data to MP2K data. Engines stay separate.

---

## Open questions

1. Aria's real SRAM footprint: its highest literal is 0x0E001AFC, but slot stride and offsets are
   computed at runtime. Measure it dynamically (write a save, diff the .sav).
2. Is there an offline-usable Fusion decompilation or symbol map that would give exact relocations?
   Not checked; no network was used.
3. Fusion's data-side pointer count is only estimated (45-54k). It needs the dynamic confirmation in
   section 4, steps 4-5.
4. The 6,000 non-truth "data" candidates in Aria (mostly 0x08200000-0x0825FFFF) look like byte
   records, but some could be real pointers that Fuse's list omits. Fuse's list is proven sufficient
   only for the relinks Fuse performs.
5. Which IWRAM/EWRAM ranges each game leaves untouched (for a cross-game state mailbox): needs a
   RAM-usage trace.
6. Descent coverage gaps: 13% of Aria's and 22% of Fusion's main code block were not reached
   (functions reachable only through RAM tables). These hold unknown extra literal pools, and Fusion's
   soft-reset path probably lives there.
7. Target platform limits: whether the chosen emulators and flashcarts support 32 MiB images and
   64 KiB SRAM.
