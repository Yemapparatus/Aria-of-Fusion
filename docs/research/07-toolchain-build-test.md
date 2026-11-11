# 07 - Toolchain, build pipeline, patch distribution and automated testing

Research date: 2026-11-10. Evidence tags: **VERIFIED** (read in a source this session, URL given), **LIKELY** (consistent recollection or indirect evidence), **UNVERIFIED** (memory only).

## Bottom line

- **Both games already have armips-based patch ecosystems, so armips should be the patch assembler.** MARS (the Fusion randomizer base) is pure armips plus `make` and FLIPS. DSVEdit's Aria of Sorrow patches are armips files that use `.gba` and `.open "...", 08000000h`. VERIFIED (mars-fusion-asm README/Makefile, DSVEdit `asm/aos_starting_stats.asm`).
- **Write new code in C with stock `arm-none-eabi-gcc`, in Thumb, freestanding.** Link it with GNU `ld` against a per-game symbol linker script, objcopy it to a flat binary, and place it with armips (`.org` plus `.incbin`, with generated `.definelabel` includes). This is the CFRU pattern. armips' own `.importobj` handles only four ARM relocation types and never generates veneers, so treat it as the lighter alternative. VERIFIED (CFRU `scripts/build.py` and `insert.py`; armips `ArmElfRelocator.cpp`).
- **agbcc is not needed** for this project. You only need it to rebuild the Fusion decompilation byte-for-byte, which we might do once to harvest symbols. LIKELY.
- **Symbol sources are lopsided.** Fusion has a public, MIT-licensed decompilation (`metroidret/mf`, about 91% of functions decompiled) whose `linker.ld` pins RAM globals by name. MARS also ships `inc/*.inc` constant files and an `mf_u.sym`. Aria of Sorrow has no decompilation that I could find. Its best public symbol source is DSVEdit's `constants/aos_constants.rb` plus the lead's own randomizer. VERIFIED.
- **Combining two ROMs has a direct precedent: SMZ3 in Archipelago.** `worlds/smz3/Rom.py` MD5-checks two user ROMs, interleaves them into one buffer in `combine_smz3_rom()`, then applies a base IPS patch and a token file. We should copy this exactly: verify both hashes, build a deterministic "combined source" image, then apply one base patch plus a per-seed token file. VERIFIED.
- **BPS and xdelta each take one source file.** That single source can be our deterministic concatenation of the two verified ROMs (16 MiB, within the GBA's 32 MiB cart window). BPS `SourceCopy` actions can then move data without embedding any copyrighted bytes. LIKELY.
- **Hardest build problem: address space, not tooling.** Both retail engines assume they own `0x08000000` and fill most of an 8 MiB ROM: MARS free space starts at `0x0879ECC8`, and DSVEdit's AoS free space starts at `0x651170`. GBA ROM mirrors (`0x0A000000`, `0x0C000000`) map the same 32 MiB, so one game's absolute ROM pointers must be relocated. Its code also cannot `BL` into the other half if the distance exceeds Thumb BL's ±4 MiB range. Gbatek (VERIFIED) and MARS/DSVEdit addresses (VERIFIED); the conclusion is LIKELY.
- **Generator: Python 3.12.** That matches this machine, Archipelago (3.12.10 to below 3.14), Randovania and `mars-patcher`. Keep logic in a declarative data format that can be translated into Archipelago's new rule-builder objects (`Has`, `HasAll`, `CanReachRegion`, `And`, `Or`, serialisable with `to_dict()`) and Generic Entrance Randomizer groups. VERIFIED (AP docs).
- **Testing: the installed mGBA 0.10.5 has Lua scripting but no `--script` command-line flag.** That flag exists only in mGBA master (`ConfigController.cpp`, under `ENABLE_SCRIPTING`). Scripted runs therefore need either a source-built mGBA (master, run under `xvfb-run`), a small C harness against libmgba (Debian packages `libmgba-dev` 0.10.5), or `mgba-rom-test` (headless, but no Lua). VERIFIED.
- **Things to install:** `gcc-arm-none-eabi`, `binutils-arm-none-eabi`, armips (build from source with CMake, C++17), FLIPS, `gdb-multiarch`, `ninja-build`, `xvfb`, and a source build of mGBA. Python dependencies go in a venv: `pytest` and possibly `bsdiff4`. Nothing ARM-related is installed today.

---

## 1. How comparable projects are built

### MARS: Metroid Fusion randomizer (the closest relative)
- **Repositories.**
  - `https://github.com/MetroidAdvRandomizerSystem/mars-fusion-asm` holds the ASM. It is GPLv3, and the item and door graphics are CC-BY-SA-4.0. VERIFIED.
  - `https://github.com/MetroidAdvRandomizerSystem/mars-patcher` holds the Python patcher, GPL-3.0, which also supports Zero Mission. Randovania and an Archipelago APWorld (`StalledStorm/ArchipelagoMine`) use it. VERIFIED.
  - The old URL `.../mars-patches` returns 404.
- **Layout of mars-fusion-asm.** Top-level folders: `data/`, `docs/`, `inc/`, `src/`, `tools/`. Top-level files: `Makefile`, `metroid4.md5`, `mf_u.sym`. `src/` holds `main.s`, `debug.s` and the folders `a11y/`, `consistency/`, `nonlinear/`, `optimization/`, `physics/`, `qol/`, `randomizer/`. VERIFIED.
- **Build.**
  - Place a US ROM named `metroid4.gba` in the repo root and run `make`. The output is `bin/m4rs.gba`.
  - The Makefile checks the input against `metroid4.md5` (`af5040fc0f579800151ee2a683e2e5b5`).
  - `BUILD_TYPE` selects debug (which emits symbol files) or release. `QOL` toggles optional patches.
  - `make dist` makes a BPS of the main build and IPS files for the optional patches using `flips`.
  - armips must be built from source. The Windows binary is expected as `tools/armips-a8d71f0.exe`, a pinned commit. VERIFIED.
- **armips style (`src/main.s`).**
  - Setup: `.gba`, `.open BASEROM, OUTPUTROM, 08000000h`, `.table "data/text.tbl"`.
  - Includes: `inc/constants.inc`, `enums.inc`, `functions.inc`, `macros.inc`, `sprite-ids.inc`, `structs.inc`.
  - Free space is declared with `.defineregion EOF, PatcherFreeSpace - EOF, 0FFh`, where `EOF equ 0879ECC8h` and `PatcherFreeSpace equ 087D0000h`.
  - Other reserved regions: `DataFreeSpace 080F9A28h` (length 20318h, reclaimed audio space), `FreeIWRam 03005630h` (length 23D0h), `FutureReservedSpace 087F14E0h`, and `ReservedPatcherAddrs equ 087FF000h`. The last holds 20 `reserve_pointer` slots (for example `MinorLocationTablePointer` and `StartingLocationPointer`) that the Python patcher fills at generation time. VERIFIED.
- **Hook style (`src/randomizer/start-location.s`).** `.org 08064E38h` / `.area 24h` overwrites a vanilla span with `ldr r5,=SamusState` / `bl SetSamusExitPos` / `b 08064E5Ch` / `.pool`. The new function sits in an `.autoregion` block wrapped in `.func`/`.endfunc` and ends with `bx lr`. VERIFIED.
- **Helper functions.** `macros.inc` defines `readptr(pos)` as `readu32(BASEROM, pos & 0xFFFFFF)`. The assembly therefore reads the base ROM at build time, so the build needs the real ROM. VERIFIED.
- **Patcher.**
  - `mars_patcher/patching.py` implements BPS (`BpsDecoder.apply_patch(patch, source, ignore_checksum=False)`, with CRC32 checks) and IPS (`IpsDecoder`). VERIFIED.
  - `rom.py` validates by size (`0x800000`) and the header string at `0xA0` (`"METROID4USA\0AMTE"`), and rejects any region other than U. It does not hash the ROM. VERIFIED.
  - Input is a JSON document validated by `mf/data/schema.json`, with `locations.json` alongside. The ASM output goes in `src/mars_patcher/data/patches/mf_u/asm`, fetched by `pull-assembly-patches.py`. VERIFIED.

### SMZ3: Super Metroid + ALttP combo
- **ASM repository.** `https://github.com/tewtal/alttp_sm_combo_randomizer_rom` (MIT). VERIFIED.
- **The dummy-ROM trick.** `build.sh` creates two dummy ROMs filled with `00` and `FF`. It assembles `src/main.asm` onto both with `asar --no-title-check --symbols=wla`, then `create_ips.py 00.sfc ff.sfc zsm.ips` diffs them. The resulting IPS contains only bytes the patch actually writes, and no Nintendo bytes are ever needed to build it. VERIFIED. This only works when the assembly never reads the base ROM. MARS-style `readu32(BASEROM, ...)` breaks it.
- **Archipelago port** (`worlds/smz3/Rom.py`). VERIFIED.
  - `get_base_rom_bytes()` loads both ROMs and checks MD5 against `SMJUHASH = '21f3e98d...'` and `LTTPJPN10HASH = '03a63945...'`.
  - `combine_smz3_rom()` lays them into a 0x600000 buffer, bank by bank.
  - `SMZ3ProcedurePatch(APProcedurePatch, APTokenMixin)` runs `procedure = [("apply_basepatch", []), ("apply_tokens", ["token_data.bin"])]` and reads `data/zsm.ips`.

### OoTMM: Ocarina of Time + Majora's Mask
- **Repository.** `https://github.com/OoTMM/OoTMM` (MIT). It is a pnpm/Nx monorepo whose `packages/` contains `core`, `data`, `desktop`, `generator`, `gui`, `logic`, `tools`, `web-components` and `web`. VERIFIED.
- **Build requirements.** CMake, Ninja, the n64-ultra toolchain, Node 22 or newer, `scripts/setup.sh`, or a DevContainer. VERIFIED.
- **Generator package.** `@ootmm/generator` pairs a TypeScript CLI (`tsx ./lib/cli.ts`) with a `CMakeLists.txt` for the native payload. Its dependencies include `crc-32`, `jszip` and `yaz0`. VERIFIED.
- **ROM inputs.** Users supply `roms/oot.z64` and `roms/mm.z64` (big-endian; OoT U/J 1.0, MM U). The web generator at ootmm.com is "strongly" recommended. VERIFIED. That it patches entirely in the browser is LIKELY; I did not confirm it in source.

### Archipelago GBA world: Pokemon Emerald
- **World files.** `worlds/pokemon_emerald/data/` ships `base_patch.bsdiff4` and `extracted_data.json`. The JSON is auto-generated from the modified decomp build and supplies `misc_rom_addresses` and `misc_ram_addresses`, used by name, for example `data.rom_addresses["gArchipelagoOptions"]`. VERIFIED.
- **Patch class.** `PokemonEmeraldProcedurePatch(APProcedurePatch, APTokenMixin)` has `hash="605b89b6..."`, `patch_file_ending=".apemerald"`, and `procedure=[("apply_bsdiff4",["base_patch.bsdiff4"]),("apply_tokens",["token_data.bin"])]`. VERIFIED.
- **Client.** `BizHawkClient`, `system="GBA"`. It validates by reading 32 bytes at `0x108` of the `"ROM"` domain and expects an embedded name (`"pokemon emerald version / AP 5"`). Everything else goes through `"System Bus"`. VERIFIED.
- **Which fork builds the base patch.** I could not identify the exact pokeemerald fork in this session. UNVERIFIED.
- **Same pattern on Minish Cap.** `eternalcode0/Minish-AP-Rando-patches` uses ColorzCore plus `arm-none-eabi-gcc`, and `compile.py -a/-r/-d` emits a bsdiff base patch. VERIFIED.

### Fire Emblem GBA buildfiles: Event Assembler / ColorzCore / lyn
- **ColorzCore** is the rewrite of EA's `Core.exe`. StanHash's fork release 2024-05-05 is described as probably the last feature release of that branch. VERIFIED (search summary of the GitHub releases page).
- **lyn** (`https://github.com/StanHash/lyn`, GPL-3.0, CMake, C++20) turns relocatable ARM ELF objects into EA commands. Usage: `lyn [-nohook] <elf...>`. If an object defines a relative symbol with the same name as an absolute symbol in another ELF (the "reference" object), lyn emits a hook at the absolute address that jumps to the new code. This is automatic function replacement by name. VERIFIED.
- **FE-CHAX `wizardry.mk`.** VERIFIED.
  - `ARCH := -mcpu=arm7tdmi -mthumb -mthumb-interwork`
  - `CFLAGS := $(ARCH) $(INCFLAGS) -Wall -Wextra -Wno-unused -O2 -mtune=arm7tdmi -ffreestanding -mlong-calls`
  - `%.lyn.event: %.o $(LYN_REFERENCE)` runs `$(LYN) $< $(LYN_REFERENCE) > $@`, with `LYN_REFERENCE := Tools/CLib/reference/FE8U-20190316.o`.
- **FE-CLib** ships `include/gbafe.h` plus a `reference/` object. That object is a relocatable object whose only content is global absolute symbols, for example `gActiveUnit = 03004E50`. A utility script diffs two references with lyn to port code between them. VERIFIED.
- **SkillSystem_FE8** builds with `MAKE_HACK_full.cmd` / `MakeHack.sh` from `FE8_clean.gba`, ships `FE8_clean.sym`, and is CC0. VERIFIED.

### Decomp-based Pokemon hacks and CFRU (retail injection)
- **CFRU** (`Skeli789/Complete-Fire-Red-Upgrade`) is the clearest worked example of injecting C into a retail ROM. VERIFIED (`scripts/build.py`, `insert.py`, `make.py`).
  - **Compile.** `arm-none-eabi-gcc` with `-mthumb -mno-thumb-interwork -mcpu=arm7tdmi -mtune=arm7tdmi -mno-long-calls -march=armv4t -Wall -Wextra -Os -fira-loop-pressure -fipa-pta`.
  - **Link.** `ld BPRE.ld -T linker.ld -o build/linked.o *.o`. `BPRE.ld` is a symbol file of vanilla addresses. `make.py` rewrites line 4 of `linker.ld` to `rom : ORIGIN = (0x08000000 + OFFSET), LENGTH = 32M`, with `OFFSET_TO_PUT = 0x900000` by default.
  - **Flatten.** `objcopy -O binary` produces `build/output.bin`.
  - **Insert.** `insert.py` reads symbols with `arm-none-eabi-nm` (types `t` and `d`) after `objdump -t` to find `.text`, writes the binary at the offset, then processes `hooks`, `repoints`, `routinepointers` and `repointall` files.
  - **Hook format.** `symbol address register`. The stub is `LDR Rn,[PC,#0]; BX Rn` followed by a 4-byte literal (target `+0x08000001`). At a halfword-aligned address, two bytes of padding are added, for 8 or 10 bytes total.
  - **`repointall`.** Scans the original ROM for every 4-byte word equal to an old pointer and rewrites it. It is a heuristic; keep that in mind for our relocation problem.
  - **License.** CFRU's terms forbid commercial use and are not an open-source license. Copy the design, not the code.
- **pret decomps** (pokeemerald and similar) build matching ROMs with agbcc. `rh-hideout/pokeemerald-expansion` adds `make check`, a test system that runs in-ROM test cases. Whether it uses `mgba-rom-test` is UNVERIFIED.

### "Inject C into a retail ROM": the general recipe
1. **Symbols.** A file `<game>.ld` of `Name = 0x08xxxxxx;` lines, or a reference object, giving vanilla functions and globals. Vanilla Thumb function symbols must carry bit 0, or be declared as Thumb.
2. **Compile.** C to Thumb objects: `-mcpu=arm7tdmi -mthumb -ffreestanding -nostdlib -fno-builtin`, plus `-Os` or `-O2`.
3. **Link.** Link all objects with a linker script whose `rom` origin is a free-space address in the target ROM. Put mutable globals in a known-free RAM region (MARS uses `FreeIWRam 03005630h`, length 23D0h) or in space you reserve in EWRAM. Use `-T game.ld` so references to vanilla symbols resolve to absolute addresses.
4. **Flatten.** `objcopy -O binary` the result, and `nm` it to get the new symbols.
5. **Hook from armips.**
   - `.org vanillaAddr` / `.area N` / `bl NewFunc` or `ldr rX,=NewFunc+1` / `bx rX` / `.pool` / `.endarea`.
   - Pointer table edits: `.org table+4*i` / `.dw NewFunc+1`.
   - The binary goes in with `.org FreeSpace` / `.incbin "build/fusion_c.bin"`, and the addresses come from a generated `.definelabel` include.
6. **Alternative without GNU ld.** `.importobj "foo.o"` inside an armips `.autoregion` lets armips relocate and export the symbols itself.

## 2. Assemblers and compilers

### armips
- **Source.** `https://github.com/Kingcom/armips`, MIT. Latest tagged release v0.11.0; the README says copyright 2009 to 2020. Clone with `--recursive`, since the repo has submodules. Build with CMake (`mkdir build && cd build && cmake -DCMAKE_BUILD_TYPE=Release .. && cmake --build .`) and a C++17 compiler; Ninja is recommended. VERIFIED.
- **Version.** MARS pins commit `a8d71f0` and tells Unix users to build from source. Use master or that commit, not the 0.11 binary. LIKELY: `.defineregion` and `.autoregion` are newer than the old release tag, since the changelog does not list them under 0.11.
- **Key directives.** All VERIFIED in the README.
  - Setup and position: `.gba` (ARM7, defaults to Thumb), `.open old,new,0x08000000`, `.create`, `.close`, `.org` (memory address) versus `.orga` (file offset), `.headersize`.
  - Space checks: `.area size[,fill]` / `.endarea` errors if the content overflows. `.autoregion` / `.endautoregion` allocate into a declared `.region` or `.defineregion` block.
  - Code and data: `.arm` / `.thumb`, `.incbin file[,start,size]`, `.func` / `.endfunc`.
  - Symbols: `.definelabel name,value`, plus `.definearmlabel` / `.definethumblabel`.
  - Logic: `.if` / `.ifdef`, `.macro` / `.endmacro`, `.expfunc`, and read functions such as `readu32(file,pos)`.
  - Objects: `.importobj "x.o"` (ELF objects or static libraries, relocated to the current output position, all symbols exported) and `.importlib "x.a",ctor,dtor`.
- **Command line.** `-sym file` writes the NO$GBA/no$psx sym format (`80000010 main`). `-sym2` adds sizes. `-equ name value` and `-strequ` let one source tree build variants. VERIFIED.
- **Limits of `.importobj`** (`Archs/ARM/ArmElfRelocator.cpp`). VERIFIED.
  - Handled relocations: only `R_ARM_ABS32`/`R_ARM_TARGET1`, `R_ARM_THM_CALL`, `R_ARM_CALL` and `R_ARM_JUMP24`. Anything else fails with "Unknown ARM relocation type".
  - Interworking: without the `arm9` flag, which the GBA must not use because ARMv4T has no BLX, a Thumb-to-ARM call errors with "Cannot call ARM function from THUMB code without stub".
  - No veneers: an out-of-range branch errors with "Branch target out of range".
  - Practical consequences (LIKELY): compile everything as Thumb. Add `-fno-exceptions -fno-unwind-tables -fno-asynchronous-unwind-tables` to avoid `.ARM.exidx` `R_ARM_PREL31` relocations. Add `-fno-optimize-sibling-calls` if `R_ARM_THM_JUMP*` relocations appear. Use `-mlong-calls` for any call to the far half of a 16 MiB combined ROM.

### arm-none-eabi-gcc vs devkitARM
- **Distro toolchain.** Ubuntu ships `gcc-arm-none-eabi` 13.2 on noble (24.04), 14.2 on resolute (26.04) and 15.3 on 26.10. VERIFIED (packages.ubuntu.com). That is enough: we need no libgba, no crt0 and no newlib. libgcc is useful for division, since ARM7TDMI has no divide instruction; link `-lgcc`, or call the BIOS `Div` SWI. LIKELY.
- **devkitARM** comes from devkitPro pacman, via `install-devkitpro-pacman` from apt.devkitpro.org, under `/opt/devkitpro`. It adds `gba-dev` / grit, which helps for graphics conversion. The package name `gba-dev` is UNVERIFIED this session; the devkitPro wiki returned 403. Optional.
- **Recommended flags** (LIKELY; synthesised from FE-CHAX and CFRU, both VERIFIED):
  `-mcpu=arm7tdmi -mtune=arm7tdmi -mthumb -mthumb-interwork -mabi=aapcs -Os -ffreestanding -fno-builtin -nostdlib -fno-common -ffunction-sections -fdata-sections -fno-exceptions -fno-unwind-tables -fno-asynchronous-unwind-tables -Wall -Wextra -std=gnu11`.
  Add `-mlong-calls` when calling across games or into the other 8 MiB half. Link with `-nostdlib -T link_<game>.ld -T syms_<game>.ld --gc-sections -Map=build/<game>.map` plus `-lgcc`.
  `-mthumb-interwork` is cheap insurance for returns into vanilla ARM code; both FE-CHAX and MARS-style hooks return with `bx lr`. Put hot ARM code in IWRAM with `__attribute__((section(".iwram"), target("arm")))` only if needed, and then copy it in yourself.
- **agbcc** (`https://github.com/pret/agbcc`): GCC 2.95-era, used by pret and metroidret decomps for matching builds. VERIFIED that `metroidret/mf` requires agbcc and binutils. We need it only if we build the Fusion decomp to harvest `nm` output; new code should use modern GCC. Mixing agbcc and modern-GCC objects is possible but pointless here. LIKELY.

### Writing C against two retail engines
- **One C tree per engine.** Keep `src/c/fusion/` and `src/c/aos/`, each compiled with its own `-I include/<game>` (struct and enum headers) and linked against its own `syms_<game>.ld`. A `src/c/common/` library (randomizer item tables, shared save block, cross-game warp code, math) is compiled twice, or once into a region both halves reach, and must call only symbols both engines provide through a small adapter API (`game_give_item()`, `game_warp_to()`), implemented per engine.
- **Fusion symbols.** Three sources, all VERIFIED to exist:
  - The `metroidret/mf` decomp: MIT, `linker.ld` pins IWRAM and EWRAM globals by name, for example `gSpriteGfxBackup` and `gInterruptCodePointer` at IWRAM `0x7ffc`. Its README says "not shiftable" and to use the US ROM with SHA1 `ca33f4348c2c05dd330d37b97e2c5a69531dfe87`.
  - MARS `inc/*.inc` and `mf_u.sym`.
  - Recommended pipeline (LIKELY): a developer builds the decomp locally (agbcc), runs `arm-none-eabi-nm -n mf_us.elf`, and a script converts the output into `syms/fusion_u.ld` (`Name = 0x0806....;`) and `syms/fusion_u.inc` (`.definelabel`). Commit both, since they are addresses and names, not game data. Check the licence position of committing names derived from an MIT decomp: MIT allows it with attribution.
- **AoS symbols.** There is no decomp.
  - `DSVEdit/constants/aos_constants.rb` (USA) gives table addresses (`ENEMY_DNA_RAM_START_OFFSET = 0x080E9644`, `TEXT_LIST_START_OFFSET = 0x08506B38`), code pointers (`SPECIAL_OBJECT_CREATE_CODE_LIST = 0x084F0DF8`), and free space (`ROM_FREE_SPACE_START = 0x651170`, size `0x1AEE90`). VERIFIED.
  - Keep a hand-maintained `syms/aos_u.yaml` (name, address, type, Thumb or ARM, source or citation), and generate `.ld` and `.inc` from it so the C and armips sides cannot drift.
  - The lead's existing AoS randomizer is the other primary source.

## 3. Patch distribution (two user-supplied ROMs)

**Input identities.**
- Fusion (USA): 8 MiB, header `METROID4USA` / `AMTE`, MD5 `af5040fc0f579800151ee2a683e2e5b5`, SHA1 `ca33f4348c2c05dd330d37b97e2c5a69531dfe87`. VERIFIED (mars-fusion-asm `metroid4.md5`; metroidret README).
- AoS (USA): 8 MiB, game code `A2CE`, CRC32 `35536183`. VERIFIED (datacrystal). Get MD5 and SHA1 from the lead's dump or No-Intro. Note that the code is `A2CE`, not `A2VE`.

**Options.**
1. **Plain BPS or xdelta.** Each takes exactly one source. FLIPS and BPS verify source, target and patch CRC32 (`mars_patcher/patching.py`, VERIFIED). One patch against "Fusion ‖ AoS concatenated" works if the user first concatenates the two ROMs in a fixed order. Ordinary patcher UIs cannot do that step, so a custom front end is unavoidable. LIKELY.
2. **Custom patcher, recommended** (the SMZ3 and Archipelago model, VERIFIED above):
   - Read both ROMs and verify SHA1 (strip a 512-byte header if the size is off by 0x200, or just reject).
   - Build `combined = fusion + aos` (or a richer layout).
   - Apply a **base patch** (BPS, built from our build output against `combined`).
   - Apply **per-seed tokens**: an APTokenMixin-style list of WRITE/COPY/RLE operations, or a MARS-style JSON fed to a Python patcher that writes tables into reserved pointer slots like `ReservedPatcherAddrs 087FF000h`.
   - Recompute the header complement byte at `0xBD`.
   BPS `SourceCopy` lets the base patch relocate AoS data to new offsets without containing it.
3. **Archipelago container.** `worlds/Files.py` defines:
   - `APProcedurePatch` (zip plus `archipelago.json`, `procedure` list, `hash` written as `base_checksum`, single `get_source_data()`).
   - `APTokenTypes` (WRITE=0, COPY=1, RLE=2, AND_8=3, OR_8=4, XOR_8=5).
   - Built-in `apply_bsdiff4` and `apply_tokens`.

   VERIFIED. It has one source, but SMZ3 shows `get_source_data()` returning a combined buffer of two ROMs. Our patcher should emit the same operations, so a later APWorld can call the same core.
4. **Web generator** (OoTMM, SMZ3 at samus.link). Options for us: compile the Python core to WASM via Pyodide, or keep the patch-apply step small enough to port to TypeScript. Defer; a CLI plus a Python package comes first. LIKELY.

**Legal hygiene rules for the repo.**
- No `.gba`, no extracted graphics or text.
- `.gitignore` covers `roms/`, `build/` and `*.gba`.
- Assets the game needs are extracted at build or patch time from the user's ROM. `metroidret/mf` does exactly this with `tools/extractor.py` (VERIFIED in README).
- Release artifacts are only: the base patch (diff instructions plus our own code and art), symbol files, and generator code.
- The SMZ3 dummy-ROM trick (assemble onto `00` and `FF` fills, then diff) gives a patch that provably contains only written bytes. MARS uses `readu32(BASEROM, …)` at assemble time, so if we adopt MARS sources the base patch must be built on a machine with the ROM. That means the lead's machine or a self-hosted runner, never public CI with ROMs in secrets.
- **Licence choice.** Reusing MARS ASM (GPLv3), mars-patcher (GPL-3.0) or Randovania (GPL-3.0) makes the project GPLv3. armips, the Fusion decomp, Archipelago and OoTMM are MIT. VERIFIED licences.

## 4. Randomizer generator stack

- **Python 3.12, recommended.**
  - Archipelago requires Python ≥3.12.10 and <3.14 (VERIFIED, `docs/running from source.md`).
  - mars-patcher is Python and installs with `pip install -e .[tooling]` (VERIFIED).
  - Randovania requires each game's patcher to be a separate pip package that takes patcher JSON, input paths, output folder and a status callback, runs standalone from the CLI, and is described by a JSON Schema. Python is preferred; C, C++, Rust and Lua are "known to work well" (VERIFIED, `docs/New Game.md`).
- **TypeScript** (the OoTMM model) suits a browser-first product and one language for UI and logic, but it isolates us from Archipelago and mars-patcher. Not recommended initially.
- **Logic formats.**
  - **Randovania database.** Regions, then Areas (rooms), then Nodes (pickup, event, dock, teleporter, generic). One-way connections carry requirement trees (And/Or blocks; an empty And is trivial, an empty Or impossible), templates, and tricks rated Beginner to Ludicrous (VERIFIED, `docs/Database Format.md`). Randovania already has a `games/fusion` package with `logic_database` and `pickup_database` (VERIFIED). Its model of one game per player does not naturally host a two-game hybrid.
  - **Archipelago.** Regions, Entrances and Locations, with rules. The new `rule_builder` replaces lambdas with static `Rule` objects (`Has`, `HasAll`, `CanReachRegion`, `And`/`Or`, also `&`/`|`) attached by `self.set_rule`, serialisable through `to_dict()` (VERIFIED, `docs/rule builder.md`). Generic ER is `entrance_rando.randomize_entrances` called from `World.connect_entrances`, with `disconnect_entrance_for_randomization`, integer `randomization_group`s, coupled or decoupled modes, and explicit indirect conditions (VERIFIED). APWorlds are zips with an `archipelago.json` manifest (`game`, optional `minimum_ap_version`, `world_version`, `authors`) (VERIFIED).
  - **Recommended: a custom YAML/JSON graph.** Regions and rooms per game with doors as typed dock nodes, so the cross-game transitions are just docks in a shared randomization group. Requirement expressions should match the rule-builder vocabulary one to one, so an APWorld adapter becomes a mechanical translation. Seed the Fusion graph from Randovania's Fusion database (GPL-3.0; check compatibility) and the AoS graph from the lead's randomizer.

## 5. Testing and debugging

- **mGBA Lua scripting** (since 0.10, Lua only; VERIFIED in `mgba.io/docs/scripting.html`).
  - Globals: `emu`, `callbacks`, `console`, `util`, `C`, `socket`.
  - Memory: `emu:read8/16/32`, `write8/16/32`, `readRange`, and `emu.memory.{cart0,wram,iwram}` domains.
  - Input: `setKeys`, `addKey`, `clearKey(s)`, `getKeys`.
  - Savestates: `saveStateSlot/loadStateSlot/saveStateBuffer/loadStateBuffer/saveStateFile/loadStateFile`.
  - Execution and info: `runFrame`, `step`, `reset`, `currentFrame`, `getGameCode`, `checksum`, `screenshot`.
  - Callbacks: `frame`, `keysRead`, `reset`, `start`, `stop`, `shutdown`, `crashed`, `savedataUpdated`, `alarm`, `sleep`.
  - Breakpoints and watchpoints are not documented.
  - The docs page tracks the development API; check every call against 0.10.5. A forum report shows scripts written for 0.11-dev failing on 0.10. LIKELY risk.
- **Command line.** 0.10.x `src/feature/commandline.c` has `-b --bios`, `-c --cheats`, `-C`, `-d --debug`, `-g --gdb` (port 2345), `-l --log-level`, `-t --savestate`, `-p --patch` and `-s --frameskip`, but **no `--script`**. Master's Qt `ConfigController.cpp` adds `--script FILE` ("Run a script on start. Can be passed multiple times") under `ENABLE_SCRIPTING`. VERIFIED. So automated Lua runs need mGBA built from master: `xvfb-run mgba-qt rom.gba --script test.lua` with `SDL_AUDIODRIVER=dummy`. One third-party wrapper reports that `emu:quit()` is unreliable and kills the process from a watchdog. LIKELY.
- **mgba-rom-test.** Build mGBA with `-DBUILD_ROM_TEST=ON` (it is not shipped in releases). Run `mgba-rom-test -S 0x03 --log-level 15 rom.gba`: the run ends when the ROM executes `swi 0x03`. `--cheats` can inject a test selector, and ROM debug output goes through mGBA's debug registers at `0x04FFF...`. Lua is not available inside it. VERIFIED (mcejp blog). Good for in-ROM unit tests: a debug build with a test entry point.
- **libmgba bindings.** The Python bindings (`-DBUILD_PYTHON=ON`) are fragile; pygba's README says "MGBA PACKAGE IS CURRENTLY BROKEN". hanzi/libmgba-py is a fork used by pokebot-gen3. VERIFIED. Debian ships `libmgba-dev` 0.10.5 (VERIFIED). A roughly 200-line C harness linking libmgba (load ROM, run N frames, set keys, read bus, savestate, dump PNG) is the most robust headless option. The API names (`mCoreFind`, `core->loadROM`, `runFrame`, `setKeys`, `busRead32`) are LIKELY.
- **BizHawk 2.10** (`TASEmulators/BizHawk`). Linux via Mono (`EmuHawkMono.sh`, x86_64), mGBA as the GBA core, Lua 5.4, `--lua=` option, input-movie recording. VERIFIED. Archipelago's GBA clients (Emerald) talk to BizHawk through `worlds/_bizhawk`, so a future AP client implies BizHawk support. Its movie files make good input-replay regression tests. LIKELY.
- **Debugging.**
  - mGBA's GDB stub (`-g`, port 2345, works while paused since 0.10) with `gdb-multiarch` or `arm-none-eabi-gdb`, loading our linked ELF with `add-symbol-file build/fusion_c.elf`.
  - mGBA 0.10 added a debugger command to load an external symbol file. VERIFIED (0.10.0 changelog).
  - no$gba reads armips `-sym` output (VERIFIED format); it is Windows-only and needs Wine.
- **Automated smoke tests.** Plan, LIKELY. All use savestates captured once by a human, stored outside git because savestates contain RAM and possibly ROM-derived data.
  - Boot to the title screen of each half and check the expected game state byte.
  - Trigger a cross-game door and assert the new engine's room ID after N frames.
  - Item pickup: write the item ID, step, and assert the inventory bit.
  - Input-replay: a list of `(frame, keys)` played from a savestate, then compare RAM fields and a screenshot hash.
- **Logic validation.** Generator-side, no ROM needed.
  - Run AP-style generic tests: all-state reaches everything, empty-state reaches something, fill succeeds (AP `docs/tests.md`, VERIFIED).
  - Add a playthrough or sphere solver over every generated seed, and mass-generate, say, 1000 seeds in CI.
  - These run in public CI (GitHub Actions) because they need no ROM.
  - ROM tests run only on the lead's machine or a self-hosted runner.

## 6. Recommended repository layout and pipeline

```
/                      Makefile (top-level orchestration), pyproject.toml, LICENSE (GPLv3 if MARS reused)
roms/                  (gitignored) fusion_u.gba, aos_u.gba -- verified by tools/check_roms.py
syms/                  fusion_u.yaml, aos_u.yaml -> generated *.ld (GNU ld) and *.inc (armips .definelabel)
asm/fusion/            armips hooks & data edits for Fusion half (MARS-derived if adopted)
asm/aos/               armips hooks & data edits for AoS half
asm/combined/          layout: relocation of half B, header, shared vectors, cross-game trampolines
src/c/common/          engine-agnostic C (rando tables, shared save block, game-switch state machine)
src/c/fusion/          Soma-in-Fusion / Fusion-side C against fusion headers
src/c/aos/             Samus-in-AoS / AoS-side C against aos headers
include/{fusion,aos}/  structs/enums mirrored from decomp / DSVEdit / own RE
ld/                    link_fusion.ld, link_aos.ld (origins = free-space addresses)
tools/                 python: check_roms, extract_assets, gen_syms, relocate, make_bps, sym export
assets/src/            our own original art/text only (PNG/JSON); never ripped assets
randomizer/            python package: core, logic loader, fill, patch writer (token format), CLI
logic/{fusion,aos,links}/  YAML logic graphs + cross-game door definitions
tests/logic/           pytest: generic reachability + mass seed generation (public CI)
tests/emu/             Lua scripts + C libmgba harness + savestate manifests (local/self-hosted only)
docs/                  research, ADRs, symbol conventions
build/                 (gitignored) objects, maps, .sym, base patch, test ROMs
```

**Pipeline.**
1. `make check-roms` verifies hashes.
2. `make syms` turns YAML into `.ld` and `.inc`.
3. `make c` compiles with gcc, links with ld per half, runs objcopy, and exports symbols with `nm` into armips includes.
4. `make rom` builds the combined source and runs armips `main.s`, which `.open`s it and includes the asm folders plus `.incbin` of the C binaries, emitting a `-sym` file.
5. `make dist` runs flips to produce `base.bps` against the combined source.
6. `python -m randomizer --fusion X --aos Y --seed N` verifies, combines, applies `base.bps`, then applies tokens.

Reasons: keep each engine's code isolated, so symbol files cannot cross; keep relocation as its own explicit, testable stage; and give the per-seed writer one code path that AP, a CLI or a web front end can share.

**Linux setup.**
- apt: `gcc-arm-none-eabi binutils-arm-none-eabi gdb-multiarch cmake ninja-build xvfb lua5.4 libmgba-dev` (the last only if a harness links the system 0.10.5).
- Build from source: armips (`git clone --recursive`, CMake Release); FLIPS (`Alcaro/Flips`); mGBA master with `-DBUILD_ROM_TEST=ON` and scripting enabled.
- Python venv: `pytest`, `pyyaml`, `jsonschema`, and `bsdiff4` only if we emit AP-style bsdiff.
- Optional: devkitPro `gba-dev` for grit; agbcc plus the `metroidret/mf` checkout to regenerate Fusion symbols.

Everything above is a new install except python3, git, make, cmake, gcc, java and mGBA 0.10.5.

## What this means for the project

**Reusable.**
- armips patch conventions and source from MARS (GPLv3), including the reserved-pointer-table pattern for per-seed data.
- mars-patcher's BPS/IPS decoders and `schema.json` approach.
- SMZ3's two-ROM combine plus base patch plus tokens design, and its dummy-ROM IPS trick.
- CFRU's gcc → ld → objcopy → nm → hook pipeline, as a design.
- lyn's "same name means automatic hook" idea, worth reimplementing in our insert tool.
- Fusion decomp symbols; DSVEdit AoS constants.
- AP `APProcedurePatch`/`APTokenTypes` semantics, AP generic tests, rule builder and Generic ER.

**Hard problems.**
1. **Two engines in one 32 MiB address space.** Both expect `0x08000000`. One half must be relocated: every absolute pointer in its code literal pools and data tables must be found and fixed. Thumb `BL` reaches only ±4 MiB, so the relocated half's internal BLs stay valid only if the whole half moves together, which they do because they are relative. Absolute pointers are the problem. Fusion's decomp is not yet shiftable, AoS has no decomp, and a CFRU-style `repointall` scan is heuristic. This needs a dedicated research and design task before any tooling is final.
2. **RAM.** Both engines use the same 32 KiB IWRAM and 256 KiB EWRAM. Switching games means a controlled hand-off: save shared state, reinitialise the other engine, possibly a soft reset into its entry point. Free RAM for our code is scarce; MARS found only `0x23D0` bytes at `03005630h` in Fusion.
3. **Save type and header.** The combined ROM has one header, one save chip type and one boot entry, so a tiny boot selector is needed. Open question.
4. **Reproducible builds without ROMs in CI.**
5. **mGBA version split.** 0.10.5 is installed, but `--script` and newer Lua APIs need master.

**Next steps.**
1. Install the toolchain and build armips, FLIPS and mGBA master.
2. Get SHA1 and MD5 of the lead's AoS dump into `tools/check_roms.py`.
3. Prototype the build: a trivial C function hooked into each half, built via the pipeline above, booted in mGBA, with a Lua assert.
4. Spike the relocation question: place AoS at `0x08800000` and measure how many pointers a scan finds versus what crashes.
5. Draft the logic YAML schema mirroring AP rule-builder primitives.

## Open questions

- Which half should be relocated? Does any AoS or Fusion code compute ROM addresses arithmetically (bank-relative offsets, compressed-data pointers) in ways a scan misses? Needs reverse-engineering spikes.
- What save types do Fusion and AoS USA use, and can one save chip serve both? Check the ROM save-type strings on the lead's dump; another research topic covers this.
- Exact armips commit needed for `.defineregion`/`.autoregion`. Read the armips git log or simply use MARS's `a8d71f0`.
- Does mGBA master's Lua API differ from 0.10.5 for the calls we need? Test both.
- Which pokeemerald fork produces AP Emerald's `base_patch.bsdiff4`, and how is `extracted_data.json` generated? Ask in AP Discord or read the Emerald world's docs.
- Is ootmm.com's patching fully client-side? Read the `packages/web` source.
- Does Randovania's GPL-3.0 Fusion database licence fit our licence? Probably yes if we are GPLv3.
- Is there an AoS decomp effort I missed? I searched GitHub mirrors and the web without finding one; the lead may know.

## Sources

- https://github.com/MetroidAdvRandomizerSystem/mars-fusion-asm : MARS ASM README, layout, licence
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/Makefile : md5 check, flips dist, BUILD_TYPE
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/metroid4.md5 : Fusion U MD5
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/src/main.s : regions, reserved pointers, include structure
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/inc/macros.inc : macros, readu32(BASEROM)
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/src/randomizer/start-location.s : hook example
- https://github.com/MetroidAdvRandomizerSystem/mars-patcher (+ README, src tree, patching.py, rom.py, mf/data) : Python patcher
- https://raw.githubusercontent.com/metroidret/mf/HEAD/README.md and https://github.com/metroidret/mf : Fusion decomp status, SHA1, MIT
- https://raw.githubusercontent.com/metroidret/mf/main/linker.ld : decomp memory layout and pinned symbols
- https://github.com/Kingcom/armips, /releases, /master/Readme.md : armips directives, build, versions
- https://raw.githubusercontent.com/Kingcom/armips/master/Archs/ARM/ArmElfRelocator.cpp : supported relocations
- https://github.com/StanHash/lyn : lyn behaviour
- https://github.com/StanHash/FE-CHAX and /master/wizardry.mk : FE C flags and lyn rules
- https://github.com/StanHash/FE-CLib : reference objects for symbols
- https://github.com/FireEmblemUniverse/SkillSystem_FE8 : buildfile layout
- https://github.com/Skeli789/Complete-Fire-Red-Upgrade (+ scripts/make.py, build.py, insert.py) : C-injection pipeline
- https://github.com/tewtal/alttp_sm_combo_randomizer_rom and build.sh : SMZ3 ASM and dummy-ROM IPS build
- https://raw.githubusercontent.com/ArchipelagoMW/Archipelago/main/worlds/smz3/Rom.py : two-ROM combine in AP
- https://raw.githubusercontent.com/ArchipelagoMW/Archipelago/main/worlds/pokemon_emerald/rom.py, data.py, client.py, data/ tree : AP GBA world
- https://raw.githubusercontent.com/ArchipelagoMW/Archipelago/main/worlds/Files.py : APProcedurePatch and tokens
- AP docs: running from source.md, apworld specification.md, rule builder.md, entrance randomization.md, tests.md (raw.githubusercontent.com/ArchipelagoMW/Archipelago/main/docs/)
- https://github.com/OoTMM/OoTMM (+ packages tree, generator/package.json) : OoTMM structure
- https://github.com/randovania/randovania, docs/Database Format.md, docs/New Game.md, games/fusion tree : Randovania model
- https://gh.ali360.cloudns.ch/eternalcode0/Minish-AP-Rando-patches : GBA AP base patch via ColorzCore and gcc (mirror)
- https://github.com/LagoLunatic/DSVEdit constants/ and asm/aos_starting_stats.asm, constants/aos_constants.rb : AoS constants, armips usage
- https://datacrystal.tcrf.net/wiki/Castlevania:_Aria_of_Sorrow : AoS USA A2CE, CRC32, size
- https://problemkaputt.de/gbatek-gba-memory-map.htm : GBA memory map
- https://mgba.io/docs/scripting.html : Lua API
- https://mgba.io/2022/10/11/mgba-0.10.0 and https://mgba.io/2022/05/29/scripting/ : scripting history and limits
- https://mgba.io/downloads.html : 0.10.5 current stable
- https://raw.githubusercontent.com/mgba-emu/mgba/0.10/src/feature/commandline.c, master/src/feature/commandline.c, 0.10 and master src/platform/qt/ConfigController.cpp : CLI flags, --script only on master
- https://mcejp.github.io/2023/10/30/gba-benchmarking.html : mgba-rom-test build and use
- https://github.com/dvruette/pygba, https://github.com/hanzi/libmgba-py : Python bindings state
- https://github.com/TASEmulators/BizHawk : Linux, mGBA core, Lua
- https://packages.ubuntu.com/search?keywords=gcc-arm-none-eabi : toolchain versions per Ubuntu release
- https://github.com/pret/agbcc : agbcc repo
- Unreachable: devkitpro.org/wiki/devkitPro_pacman (HTTP 403); pypi.org/project/mars-patcher and pygba (JS-only error page); github.com/MetroidAdvRandomizerSystem/mars-patches (404); pret/agbcc README body not rendered.
