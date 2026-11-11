# 12. diamondsoul: toolchain, emulator automation and test infrastructure

Research report for the Fusion x Aria of Sorrow combined-randomizer project (bootstrap phase).
Source tree studied (read-only): `<diamondsoul>` (below: `DS/`).
Tags: **VERIFIED** = read in a file or measured in this session; **INFERRED** = my reading, not proven.

Naming trap: in diamondsoul, "**Fuse**" means fusecv's *Aria of Sorrow Randomizer 2* (a JavaScript web randomizer),
not Metroid Fusion (`DS/README.md:3`, `:112`). Nothing in diamondsoul supports Metroid Fusion. The only Fusion
mentions are the name of the JB-X mod, which refers to the SA-X (`DS/README.md:55`, `DS/docs/re/diamond/jbx.md:4`).
VERIFIED.

---

## Bottom line

* **Native tools are local, pinned and not on PATH** (VERIFIED). They live in `DS/.tools/`, which is git-ignored (`DS/.gitignore:4`):
  * Node **v22.23.3**: `DS/.tools/node/bin/node`, an official prebuilt; `DS/.tools/SHASUMS256.txt` is nodejs.org's checksum list;
  * **armips v0.11.0**: `DS/.tools/armips/v0.11.0/linux-x64/armips`, built from source at a pinned commit;
  * headless runner **aos-runner 1.1.0**, linked to **libmgba 0.10.5**: `DS/.tools/mgba/0.10.5/linux-x64/bin/aos-runner-1.1.0`, built from source at a pinned commit.

  `DS/tools/tool-paths.mjs` is the single source of these paths.
* **Assembly** (VERIFIED). Patches are armips Thumb source fragments in `DS/src-asm/diamond/<module>/`.
  * `DS/tools/build-diamond.mjs` wraps each fragment in a generated main file and assembles it **4 times**, at shifted ROM, RAM and slot bases.
  * Diffing the four outputs gives the relocations. Each module becomes a JSON **byte template with relocation holes** (`src/engines/diamond/templates/<m>.json`).
  * A TypeScript engine (`DS/src/engines/diamond/template.ts`) fills the holes and writes the bytes into the ROM buffer. The browser never assembles.
* **No C toolchain for ARM exists on this machine** (VERIFIED). There is no `arm-none-eabi-*`, no clang, and no objdump with ARM support. diamondsoul is pure armips plus hand-written Thumb. Its notes record the Arm GNU Toolchain 15.2.rel1 as the fallback it never installed (`DS/docs/re/diamond/toolchain.md:19-25`).
* **Emulator automation is a custom C harness, not Lua** (VERIFIED).
  * `DS/tools/emu/aos-runner.c` (2,699 lines, the lead's own code) links a static, frontend-less libmgba (`LIBMGBA_ONLY`, GBA core only, no Lua or scripting, no zlib or png).
  * It reads a line-based command protocol on stdin (or a script file) and prints one JSON line per command.
  * `DS/tools/emu/run.mjs` (`AosEmu` class) drives it from Node.
  * No window and no display are needed.
* **The runner works on the Metroid Fusion ROM unchanged with `--no-aos`** (VERIFIED, measured this session).
  * 1800 frames from power-on ran in 0.7 s wall time (report: 2,627 fps), result `ok`, no watchdog failure.
  * The PNG at frame 1800 shows Fusion's intro art.
  * Fusion waits with SWI `0x02` (Halt), about 10 per frame, where AoS calls `VBlankIntrWait` once per frame. The hang criterion still worked because it counts Halt too.
* **Tests** (VERIFIED). vitest 2.1.9 runs 59-68 test files. They are always started through `npm run check:*` (`DS/tools/check/check.mjs`), which adds:
  * machine-wide lock-file slots (`DS/tools/lib/slots.mjs`);
  * a content-hashed snapshot of the tree;
  * tiers (quick / full / exhaustive);
  * a frozen test inventory (G1);
  * caches outside the repo.

  On this Linux machine `check:full` takes 2-4 min with `--workers 8` (`DS/RELEASE-STATUS.md:40`, `:316`). The full emulator matrix takes 4.1 min with `--jobs 6` (`DS/RELEASE-STATUS.md:320`).
* **RE tools are all Node and Thumb-only** (VERIFIED).
  * `DS/tools/re/thumb-disasm.js` covers all 19 Thumb formats. It has **no ARM-mode (32-bit) decoding**.
  * `DS/tools/re/diamond/rom-query.mjs` offers `dis`, `fn`, `bl` xrefs, literal search, pointer search and symbol search.
  * Two small Thumb interpreters exist: `DS/tests/helpers/thumb-model.ts` and `DS/tools/re/diamond/proto/rm-sim.mjs`.
  * Every symbol and address table is AoS-specific.
* **Reuse** (INFERRED plan).
  * Call armips and the runner binary from their current paths, or copy them; both are self-contained ELF files.
  * Copy `aos-runner.c` + `CMakeLists.txt` and rebuild against the kept SDK (`DS/.tools/mgba/0.10.5/linux-x64/sdk`, `libmgba.a` + 152 headers). This needs no network, using the local gcc 13.3 / cmake 3.28.
  * The new project then has its own runner with game-neutral and Fusion probes.
* **The GUI mGBA with Lua is installed as a Flatpak** (VERIFIED): `io.mgba.mGBA 0.10.5`, user install. It is the only Lua-capable mGBA here. The four Lua monitors in `DS/tools/re/diamond/emu/*.lua` say "NOT YET RUN". The headless runner cannot run Lua.

---

## 1. Assembly patches: how they are written, assembled and applied

### 1.1 Tools and provenance (VERIFIED)

| Tool | Path | Version | How obtained |
|---|---|---|---|
| armips (Linux) | `DS/.tools/armips/v0.11.0/linux-x64/armips` (1,468,568 B, ELF x86-64, dynamically linked, not stripped) | banner `armips assembler v0.11.0 (Oct 25 2026 21:52:31) by Kingcom` | Built from source by `DS/tools/re/diamond/armips-build.mjs`: `git clone --depth 1 --branch v0.11.0 https://github.com/Kingcom/armips.git`, pinned commit `156f78f6bccfc07498578ac491ce7fe2a1e807a6`, tree `40c4f9b3…`. Built with `cmake -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS=-include limits -DCMAKE_POLICY_VERSION_MINIMUM=3.5`, then `cmake --build --target armips-bin`, GCC 13.3.0. sha256 `1d960956…3325`. Record: `DS/.tools/armips/v0.11.0/linux-x64/BUILD-INFO.json`. Licence MIT (`LICENSE.armips-MIT.txt` beside it) |
| armips (Windows, legacy) | `DS/.tools/armips/v0.11.0/armips.exe` | 0.11.0 release build | Official release asset `armips-v0.11.0-windows-x86.7z`, the user's own download (`DS/docs/re/diamond/toolchain.md:27-40`) |
| Thumb disassembler | `DS/tools/re/thumb-disasm.js` (190 lines) | own code | Hand-written ARMv4T **Thumb** decoder, no dependencies |

The `-include limits` flag works around GCC 13 no longer including `<limits>` transitively. armips's `Core/ExpressionFunctions.cpp` uses `std::numeric_limits` without including it (`DS/docs/re/diamond/toolchain.md:51-54`).

`--check` re-verifies the hash, the pin and the banner: `node DS/tools/re/diamond/armips-build.mjs --check`.

armips usage (from running it; VERIFIED): `armips [-temp F] [-sym F] [-sym2 F] [-root DIR] [-equ NAME VAL] [-strequ NAME VAL] [-definelabel NAME VAL] [-erroronwarning] <main.asm>`.

### 1.2 File layout (VERIFIED)

```
DS/src-asm/diamond/
  inc/ds_vanilla.inc     vanilla AoS RAM/ROM labels (.definelabel), "checked against the clean USA ROM" (97 lines)
  inc/ds_core.inc        runtime-core RAM layout, boss-context offsets, calling conventions (87 lines)
  core/                  core.asm + module.json ("exports": [ds_hook_table, ds_call_r0..r3, ds_dispatch, ds_prng, ds_spawn, ...])
  _example/              example.asm + module.json: minimal module, built only by tests/diamond-templates.test.ts
  gym/ chaosDvd/ swarms/ enemySpeed/ ...   one directory per mod (21 dirs), each with module.json + <main>.asm
DS/src/engines/diamond/layout.json        allocation map: ROM block 0x087B0000-0x087CFFFF, RAM 0x0203F000-0x0203F7FF,
                                           per-module slots, vanilla sites, BL trampolines, owned ranges
DS/src/engines/diamond/templates/*.json   generated, checked-in templates (20 files)
```

`module.json` schema, from the header comment of `DS/tools/build-diamond.mjs:24-26`:

```
{ "module": "<id in layout.json>", "main": "<file>.asm", "hook": "<frame-hook label>"?, "exports": [...]? (core only), "description": "..." }
```

### 1.3 Source conventions (VERIFIED, `DS/docs/re/diamond/toolchain.md:64-81`, `DS/src-asm/diamond/inc/ds_core.inc:6-15`)

* A module source is a **fragment**. The build has already included `.gba`, `.thumb`, `.erroronwarning on`, `inc/ds_vanilla.inc`, the generated `_ds_layout.inc`, `inc/ds_core.inc` and the core-export labels.
* Each output is one `.create OUT_<NAME>, <addr> … .close` block. `<addr>` must be one of `DS_SLOT_<M>[+n]`, `DS_SITE_<NAME>`, `DS_TRAMP_<NAME>`, `DS_OWNED_<NAME>[+n]` or a number.
* `OUT_EXPECT_<NAME>` blocks hold the vanilla bytes that the engine checks before patching a site.
* Every code block gets `.area <SIZE>` … `.endarea`.
* Use `.definelabel` for addresses that code uses and `equ` for addresses that directives need. armips 0.11 `.create`/`.org` cannot see `.definelabel` labels and reports "Undefined label".
* **BL range.** Thumb BL reaches ±4 MiB, so code at `0x087B0000` cannot BL vanilla code at `0x080000C0`-`0x080E0334`.
  * To call vanilla code: `ldr r1,=Func|1` then `bl ds_call_r1`, where `ds_call_r1` is just `bx r1`.
  * To enter custom code from vanilla code, use one of: a hijacked function pointer; an 8-byte `ldr rX,=target ; bx rX ; .word` stub (this is how Fuse does it); or a BL to a trampoline in a BL-reachable free pool.
* Frame hooks preserve r4-r11 and sp, and may clobber r0-r3 and r12.
* All DiamondSoul code hangs off one per-frame dispatcher. It is installed by swapping the HP-display entity's update pointer at ROM `0x08043104`.

### 1.4 Assembly: exact invocation (VERIFIED, `DS/tools/build-diamond.mjs:353-394`)

For each module and each build tag A/B/C/D, the build:

1. writes `_ds_layout.inc` (generated `equ` lines from `layout.json`) and `_ds_exports.inc` (`.definelabel` of the core exports) into a temp dir;
2. copies the asm tree there;
3. writes `_main_<tag>.asm`:
   ```
   .gba
   .thumb
   .erroronwarning on
   .include "inc/ds_vanilla.inc"
   .include "_ds_layout.inc"
   .include "inc/ds_core.inc"
   .include "_ds_exports.inc"
   .include "<module dir>/<main>.asm"
   ```
4. runs (`execFileSync`, cwd = temp dir):
   ```
   armips _main_<tag>.asm -equ DS_ROM_BASE 0x087B0000 -equ DS_RAM_BASE 0x0203F000 \
          -strequ OUT_<NAME1> _o_<tag>_<NAME1>.bin  [-strequ OUT_<NAMEn> ...] -sym2 _sym_<tag>.sym
   ```

The four builds use these bases (`BASES`, `:83-88`):

| Build | ROM base | RAM base | Slot shift |
|---|---|---|---|
| A | `0x087B0000` | `0x0203F000` | none |
| B | +0x1000 | `0x0203F000` | none |
| C | `0x087B0000` | +0x100 | none |
| D | `0x087B0000` | `0x0203F000` | only this module's slots move by +0x2000 |

The diff then classifies every byte that differs between builds:

| What moved | Becomes |
|---|---|
| a word that moves with the ROM base | `{u32(ds:<module>.<label>[+0xN][|1])}` |
| a word that moves with the RAM base | `{u32(dsram+0xN)}` |
| a BL whose bytes change | `{bl(<target>)}` |
| anything else | abort: "unexplained difference" |

Finally a **self-check** re-instantiates every template for A-D with the engine's resolver and compares the result byte for byte with armips's output.

Commands (`DS/package.json` scripts; `DS/docs/TESTING.md` section 8):

```
node tools/build-diamond.mjs                 # build all modules, write changed templates   (npm run ds:build)
node tools/build-diamond.mjs --check         # rebuild in memory, compare with checked-in    (npm run ds:check)
node tools/build-diamond.mjs --check-hashes  # sourceSha256 / contentSha256 only
node tools/build-diamond.mjs --module <id> [--keep <dir>]   # one module; --keep writes build-A .bin, .sym2, listings
node tools/re/diamond/ds-alloc-check.mjs [--rom <clean>]    # allocation-map checks                (npm run ds:alloc)
```

An older single-file prototype path is `DS/tools/re/diamond/asm-build.mjs <src.asm> --out <dir> [--rom <clean> --patched <out.gba>]`. It does three builds (A/B/C) and can write a patched test ROM directly. It refuses when the target free space is not zero (`DS/docs/re/diamond/toolchain.md:83-96`).

### 1.5 Application to the ROM (VERIFIED)

* Template JSON fields: `format`, `module`, `layoutVersion`, `sourceSha256`, `contentSha256`, `assembler`, `frameHook {index,label}`, `exports`, `symbols {label: "0xOFF"}`, `templates {name: {site, len, holes, hex}}` and `expect {name: {site, len, hex}}`.
  * `site` is either `"DS+0xNNNN"` (offset from the DS base) or a fixed `"0x08XXXXXX"`.
  * `hex` is literal hex with `{…}` holes. Shape: `DS/src/engines/diamond/templates/core.json`; types: `DS/src/engines/diamond/template.ts:7-43`.
* `DS/src/engines/diamond/engine.ts` (462 lines) and `template.ts` (111 lines) apply the templates:
  1. resolve the holes;
  2. check the `expect` bytes at vanilla sites;
  3. write into an in-memory ROM `Uint8Array`, after Fuse and the QoL patcher.
* Per-mod options are written into each module's option block through its `symbols` (`api.writeSymbol`, see the `_example` comment).
* Tests and emulator scripts reach this TypeScript code through Vite's SSR loader. One reason given: "vite-node hangs in this environment" (`DS/tools/verify/diamond/run.mjs:2-4`).

### 1.6 Minimal worked example from the tree (VERIFIED)

`DS/src-asm/diamond/_example/example.asm` (57 lines, the lead's own code). Short excerpt:

```asm
.create OUT_EXPECT_EXAMPLESITE, DS_SITE_EXAMPLESITE
  mov  r0, 0x7F                         ; what the clean ROM holds here
.close
.create OUT_EXAMPLE_SITE, DS_SITE_EXAMPLESITE
  mov  r0, 0x3F                         ; the patch
.close
.create OUT_EXAMPLE_CODE, DS_SLOT_EXAMPLE
.area DS_SLOT_EXAMPLE_SIZE
ex_frame:
  push {r4, lr}
  ldr  r4, =DS_RAM_EXAMPLE              ; -> {u32(dsram+0x...)}
  ...
  bl   ds_prng                          ; -> {bl(ds:core.ds_prng)}
  ldr  r1, =PlaySound                   ; vanilla call through a core veneer
  bl   ds_call_r1
  ...
.endarea
.close
```

Its `module.json` is `{"module":"example","main":"example.asm","hook":"ex_frame",…}`.

`DS/tests/diamond-templates.test.ts` copies this module into a temp tree with a temporary layout entry and checks every relocation kind.

The earliest end-to-end proof is the hello-world hook `DS/tools/re/diamond/asm/hello_hook.asm`, documented in `DS/docs/re/diamond/toolchain.md:98-130`:

* Outputs: a 4-byte pointer swap at `0x08043104` plus 124 bytes at `0x087B0000`. The patched ROM differs from clean in 99 bytes.
* Emulator check: the counter at `0x0203F000` advanced exactly 120 in 120 in-game frames, and holding L+R refilled HP (`DS/docs/EMULATOR-TESTS.md:434-440`).

### 1.7 Measured this session (VERIFIED)

A 0x14-byte Thumb snippet assembled in the scratchpad with this command:

```
DS/.tools/armips/v0.11.0/linux-x64/armips t.asm -sym2 t.sym
```

* The source used `.gba`, `.thumb`, `.create "out.bin", 0x08800000`, `.area`, `.pool` and a forward `.definelabel`.
* Result: exit 0, a correct `.sym2`, and `thumb-disasm.js` decoded it back.
* Nothing was written in diamondsoul.

---

## 2. Emulator automation

### 2.1 Binary and build (VERIFIED)

| Item | Value |
|---|---|
| Runner | `DS/.tools/mgba/0.10.5/linux-x64/bin/aos-runner-1.1.0` (1,296,000 B, sha256 `01405252…a010`) |
| `--version` | `{"runner":"aos-runner","runnerVersion":"1.1.0","mgba":"0.10.5","gitCommit":"26b7884b…","png":false,"features":["render","readmulti","step","nostatus","trace","runnerstate"]}` |
| Library | `DS/.tools/mgba/0.10.5/linux-x64/sdk/lib/libmgba.a` (1,683,864 B, sha256 `f948621b…`) plus `sdk/include/` (152 headers, including `mgba/internal/arm`, `mgba/internal/gba`) |
| mGBA source | `git clone --depth 1 --branch 0.10.5 https://github.com/mgba-emu/mgba.git`, pinned commit `26b7884bc25a5933960f3cdcd98bac1ae14d42e2`, tree `0a66ab61…`; the clone is deleted after the build |
| Config | `LIBMGBA_ONLY` (DISABLE_DEPS: no Qt/SDL/GL/zlib/libpng/SQLite/**Lua**/FFmpeg; no debugger, GDB stub or scripting), `M_CORE_GB=OFF`, static, Release; GCC 13.3.0, CMake 3.28.3 |
| Records | `DS/.tools/mgba/0.10.5/linux-x64/BUILD-INFO.json` (pins, sha256, source hashes of `aos-runner.c` / `CMakeLists.txt`) |
| Licence | mGBA MPL-2.0 (`LICENSE.mGBA-MPL-2.0.txt` beside it); `aos-runner.c` is the project's own code |
| Build tool | `DS/tools/emu/build.mjs` (needs network for the full build; `--runner-only [--install-as <ver>]` rebuilds against the kept SDK, about 10 s); `DS/tools/emu/CMakeLists.txt` (modes `-DAOS_MGBA_SOURCE_DIR=` / `-DAOS_MGBA_SDK_DIR=`) |
| Windows leftovers | `DS/.tools/mgba/0.10.5/bin/aos-runner.exe` (1.0.0) and `aos-runner-1.1.0.exe`, `sdk/lib/mgba.lib`; unusable on Linux |

Runner versioning: every change to `aos-runner.c` bumps `RUNNER_VERSION` and installs under a **new** filename. `RUNNER_BUILD` in `tools/tool-paths.mjs` is switched only after the runner passes `runner-ab.mjs`, `watchdog-selftest` and `render-selftest`. A running process therefore keeps the runner it loaded (`DS/docs/EMULATOR-TESTS.md:32-40`).

### 2.2 What the runner never does (VERIFIED, `DS/docs/EMULATOR-TESTS.md:120-128`)

* It does not read `config.ini`.
* It does not search for a BIOS: mGBA's HLE BIOS is used unless `--bios` is given.
* It does not write a `.sav`: save memory stays in RAM.
* It autoloads no patches or cheats.
* It writes only the files that commands name.

### 2.3 Protocol (VERIFIED, `DS/docs/EMULATOR-TESTS.md:130-206`, `DS/tools/emu/aos-runner.c:1-27`)

```
aos-runner --rom <file.gba> (--stdin | --script <file>) [--bios <file>] [--hang-frames K] [--no-aos] [--log all] [--quiet]
```

Output framing:

* The first line is `{"type":"ready",…}`: ROM size, CRC32, title, code, `hle`.
* Each command produces exactly one `{"type":"reply","id":n,…}`.
* The last line is always `{"type":"report",…}`.
* Exit codes: 0 ok, 2 watchdog failure, 1 usage error.

Keys are written `A B SELECT START RIGHT LEFT UP DOWN R L`, joined with `+`, or as a `0x` mask.

Commands:

| Group | Commands |
|---|---|
| Frames and input | `run N [nostatus] [norender]`, `step K\|= N [ADDR LEN]…` (keys + frames + reads in one round trip), `keys K`, `press K [hold] [release]`, `timeline F K`, `until MAX ADDR 8\|16\|32 OP VALUE` |
| Memory | `read`, `readbytes`, `readmulti` (up to 0x40000 B per region), `write`, `writebytes`, `fill`, `dump ADDR LEN PATH` |
| Output and tracing | `screenshot PATH [force]`, `shotat F PATH`, `watch`, `canary`/`uncanary`, `trace file/add/count/flush/report/clear` (per-frame sampling to a binary file) |
| State | `savestate`/`loadstate` (raw mGBA state with save memory), `runnerstate save\|load`, `reset` |
| Config | `config hang\|stuck-pc\|stop-on-fail\|allow-reset\|allow-ewram-exec\|aos\|log\|fail-shot\|render always\|lazy\|off\|frame\|booted` |
| Other | `mailbox CMD A0 A1 A2 [WAIT]` (DiamondSoul debug mailbox at `0x0203F0F0`), `clearfail`, `status`, `report`, `echo`, `quit` |

Watchdog (after every frame; `DS/docs/EMULATOR-TESTS.md:210-234`):

* `crash`: illegal opcode, jump to unmapped memory, CPU Stop, or PC outside BIOS/IWRAM/ROM.
* `hang`: no VBlankIntrWait/IntrWait/Halt SWI for K frames (default K=180), **or** the AoS frame counter `0x02000000` stalled, **or** the same non-BIOS PC for K frames.
* `reset`: SoftReset or RegisterRamReset SWI, or the frame counter going back.
* `canary`: a watched byte changed.

`node tools/emu/run.mjs watchdog-selftest` injects one fault per case to prove the detectors.

**AoS-specific parts.**

* `aos-runner.c:59-90` hard-codes about 30 AoS RAM addresses: frame counter, game state, player entity `0x020004E4`, HP `0x0201327A`, entity slots and more. They feed the `status` block, the frame-counter hang criterion and the slot high-water marks.
* `--no-aos` / `config aos 0` turns these off.
* Everything else (the protocol, the watchdog SWI and PC criteria, memory I/O, savestates, screenshots) is game-neutral. VERIFIED by the Fusion run in 2.7.

### 2.4 Node driver and how a test boots, feeds input, reads and asserts (VERIFIED)

`DS/tools/emu/run.mjs` (890 lines) provides the following.

**Driver API.**

* `AosEmu.start({rom, outDir, render, sampling})`:
  1. takes a machine-wide `emu` slot (`DS/tools/emu/emu-slot.mjs`; lock files under `os.tmpdir()/aos-slots`);
  2. spawns the runner with `--stdin`;
  3. parses the JSON replies.
* Methods: `cmd`, `batch`, `run`, `runNoStatus`, `press`, `until`, `read`, `readBytes`, `readMulti`, `step`, `screenshot`, `canary`, `status`, `saveState`, `loadState`, `setRender`, `withRender`, `traceStart`/`traceAdd`/`traceCount`/`readTrace`, `mailbox`, `report`, `close`, `kill`.
* `AOS` is a frozen RAM map (`run.mjs:50`). `pngStateToRaw` converts GUI PNG savestates (`run.mjs:155`).

**Condition-driven AoS flow** (`DS/tools/emu/scripts/aos-flow.mjs`). These helpers wait on RAM state, not fixed frame counts:

* `bootToTitle`, `startNewGame`, `waitForControl`, `newGameToControl(emu, {reuse})`, `controlCheck`, `teleport({sector, room, x, y})`, `armDsRamCanary`, `inControl`, `roomPointer`.
* The comment at `aos-flow.mjs:1-7` lists the game-state values.

**CLI.**

```
node tools/emu/run.mjs <scenario> [--rom F] [--out DIR] [--report F.json] [--save-state F] [--hang-frames K]
```

* Scenarios: `boot-to-title`, `new-game`, `control-check [--ds-canary]`, `hello-hook`, `gym <boss>`, `watchdog-selftest`, `timeline <file.json>`, `render-selftest`, `list`.
* `--rom` defaults to `$AOS_ROM`. `--out` defaults to `$AOS_EMU_OUT` or `<tmp>/aos-emu`.

**Matrix.**

```
node tools/emu/smoke.mjs --rom A --rom B [--scenario S…] [--jobs N] --out DIR
node tools/emu/check-matrix.mjs   # via npm run check:matrix -- [--matrices all,ruleset,chaos] [--mods] [--jobs N] [--tier quick|full]
```

**Timeline JSON alternative.** Example: `DS/tools/emu/scripts/examples/boot-title.timeline.json`. Fields: `frames`, `timeline {frame: keys}`, `screenshots`, `watches`, `loadState`, `expect`. The docs call timelines brittle (`DS/docs/EMULATOR-TESTS.md:285`).

**Assertions.** Scenario scripts return JSON with `pass` / `checks` built from RAM reads. vitest files (`DS/tests/diamond-*.test.ts`) call the same exported functions with `expect(...)`. They run only when the runner and `AOS_ROM` exist; otherwise they skip.

**Debug mailbox for in-ROM test hooks.** The harness writes the args and then the command byte last. The ROM's frame hook runs the command and clears the byte. The result block is at `0x0203F0F8` (`DS/docs/EMULATOR-TESTS.md:309-345`). This is how the "boss gym" teleports and sets loadouts in test builds.

### 2.5 Timings (VERIFIED from docs unless marked measured)

| What | Time |
|---|---|
| Runner speed | 550-1500 fps with rendering on Windows. Walking test: always 284-357 / lazy 378-571 / off 564-631 fps on a loaded machine (`DS/docs/EMULATOR-TESTS.md:419`, `:890`) |
| AoS boot | title input accepted at about frame 1500. New game reaches control at about frame 4059-4119 (`:299`, `:420`) |
| First smoke matrix | 9 cells in 37 s (`:417-418`) |
| Linux full rebuild of libmgba + runner | 14 s; armips build 12 s (`:71`, `DS/docs/re/diamond/toolchain.md:59`) |
| vitest emulator suites (Windows, 2026-10-21) | 335 tests, 15.6 min wall with speed-ups vs 34.5 min reference (`DS/docs/EMULATOR-TESTS.md:982-994`) |
| Linux `check:full` incl. emulator tests | 2.0 min (`--workers 8`, 1213 tests) to 4.2 min (1332 tests) (`DS/RELEASE-STATUS.md:316`, `:40`) |
| Linux `check:matrix -- --tier full` | 129/129 in 4.1 min with `--jobs 6` (`DS/RELEASE-STATUS.md:320`) |
| **Measured this session: Fusion** | 1800 frames + 2 screenshots in **0.70 s wall** (report `fps: 2627.1`, render `always`) |

### 2.6 Savestates (VERIFIED, `DS/docs/EMULATOR-TESTS.md:390-402`, `:923-940`, `:1078-1092`, `:1211+`)

* `savestate` / `loadstate` use mGBA's raw format (core state + extdata with save memory and RTC). The GUI can load them.
* The GUI's own PNG states (`.ss1`) are converted in Node by `pngStateToRaw`, which inflates the `gbAs`/`gbAx` chunks. This was verified only against a synthesized PNG state, never one the GUI saved.
* `runnerstate save|load` stores the runner's own bookkeeping (frame number, watchdog counters, events, video buffer). A run branched from a saved state then reports the same totals as a run from power-on.
* Three speed-up mechanisms use savestates:
  * **Boot reuse**: `newGameToControl({reuse:true})`. Gym fight 10.7 s → 2.4 s.
  * **Persistent post-boot states** in `~/.cache/aos-diamondsoul-cache/emu-state`.
  * **Fight-start state cache** (quick tier only) in `emu-fight`.

  Each was proven equivalent by a kept script (`boot-reuse-check.mjs`, `emu-cache-check.mjs`, `fight-states-check.mjs`).
* The cache root is `AOS_CACHE_DIR`, else `$XDG_CACHE_HOME/aos-diamondsoul-cache`, else `~/.cache/aos-diamondsoul-cache`. It is never inside the repo (`DS/tools/lib/cache-root.mjs:1-15`).

### 2.7 Metroid Fusion compatibility, measured this session (VERIFIED)

Command (outputs in the scratchpad only):

```
DS/.tools/mgba/0.10.5/linux-x64/bin/aos-runner-1.1.0 --rom "<new root>/roms/metroid-fusion-usa/Metroid Fusion (USA, Australia).gba" \
    --script fus.txt --no-aos
# fus.txt: run 600 / screenshot … / readbytes 0x03000000 16 / run 1200 nostatus / screenshot … / report / quit
```

Results:

* `ready`: `size 8388608, crc32 0x6C75479C, title METROID4USA, code AGB-AMTE, hle true`.
* Report: `result ok`, 1800 frames, 2627 fps.
* SWI counts: `0x02` (Halt) 17,429, `0x0C` 1, `0x11` 1, `0x12` 10, `0x1F` 40.
* Status at frame 600: PC `0x000001C0` (in the BIOS Halt loop), `pcSameFrames 575`. This was not flagged, because the stuck-PC criterion ignores BIOS PCs.
* The PNG at frame 1800 shows Fusion's intro artwork (Samus).

Consequence: a Fusion-aware runner should add its own frame-counter and status probes. The generic Halt-based hang criterion already works.

### 2.8 GUI mGBA and Lua (VERIFIED)

* `flatpak list` shows `io.mgba.mGBA 0.10.5` (user install); there is no `mgba` on PATH.
* `DS/tools/re/diamond/emu/{ds-boss-test,ds-chaos-monitor,ds-sw-monitor,ds-vram-watch}.lua` are read-only monitors for mGBA 0.10+ scripting (Tools > Scripting). Each header says "NOT YET RUN in mGBA".
* The headless runner has no scripting, by design.

---

## 3. Reverse-engineering tools (`DS/tools/re`, `DS/tools/re/diamond`, `DS/tools/emu`)

All of these are Node scripts. Run them with `DS/.tools/node/bin/node`. VERIFIED from their header comments.

| Tool | What it does | Invocation |
|---|---|---|
| `tools/re/thumb-disasm.js` | ARMv4T **Thumb-only** disassembler (all 19 formats), literal-pool annotation, labels and relocs via API. Measured: the CLI prints `=?` for a pool word beyond the given length | `node tools/re/thumb-disasm.js <file> <fileOffsetHex> <lengthHex> [baseAddrHex]`; API `disasm(bytes, base, {literalPools, labels, relocs, readWord})` |
| `tools/re/elf-dump.js` | ARM ELF32 `.o` / `.tar` dumper: sections, symbols, ARM relocation names, `.comment` `#ident` relinker commands, Thumb disassembly (written for Fuse's relink objects) | `node tools/re/elf-dump.js <file.o\|file.tar> [--json] [--no-disasm]` |
| `tools/re/diamond/rom-query.mjs` | ROM queries with Ghidra labels from `docs/re/diamond/aos-symbols.json` | `node tools/re/diamond/rom-query.mjs dis <addr> [len] \| fn <addr\|name> \| bl <target> \| lit <value> [mask] \| ptr <target> \| imm <imm8> [op] \| sym <regex>`; ROM from `--rom`, `$AOS_ROM` or `.dev-rom-path` |
| `tools/re/diamond/rom-facts.mjs` | Verifies knowledge-base facts against the ROM (identity, key pointers, function prologues, enemy table, every room's entities and doors, BL xrefs, padding runs, EWRAM literal histogram); writes `docs/re/diamond/rom-facts.json` (addresses and counts only) | `node tools/re/diamond/rom-facts.mjs` |
| `tools/re/diamond/free-space-audit.mjs` | Builds `docs/re/diamond/free-space.json`: ROM padding minus everything Fuse or the QoL can write, plus RAM conventions | run after rom-facts |
| `tools/re/diamond/hook-registry.mjs`, `ds-taken.mjs` | Builds `docs/re/diamond/taken-hooks.json`: every vanilla site Fuse or the QoL writes, classified, plus conflict checks | `node tools/re/diamond/hook-registry.mjs [--out …]` |
| `tools/re/diamond/ds-alloc-check.mjs` | Allocation-map lint: overlaps, Fuse/QoL collisions, BL reach of trampolines, bounds; with `--rom`, the expected vanilla bytes at sites and a zero DS block | `npm run ds:alloc` / `node … [--rom <clean>]` |
| `tools/re/diamond/boss-scan.mjs` | Static Thumb sweep of a boss's code region with register tracking: calls of interest, EWRAM field R/W, code pointers | `node … [--rom] [--json] [boss…]` |
| `tools/re/diamond/ghidra-extract.mjs` | Streams a third-party Ghidra XML export (116 MB) into `docs/re/diamond/aos-symbols.json` | `node … [--xml] [--out] [--check]` |
| `tools/re/diamond/asm-build.mjs`, `armips-build.mjs` | See section 1 | |
| `tools/re/diamond/proto/rm-sim.mjs`, `sw-sim.mjs` | Unit tests of assembled prototypes in a **minimal Thumb interpreter** with stubbed vanilla functions | `node … --rom <test.gba> --sym <x.sym2>` |
| `tests/helpers/thumb-model.ts` | Larger Thumb interpreter for vitest: ROM + sparse RAM, stand-ins for game calls, sp logging, allowed-range enforcement | imported by `tests/diamond-*.test.ts` |
| `tools/re/fuse-*.js`, `qol-*.js`, `golden-*.js`, `combo-oracle.js`, `relink-oracle.js` (+ `tools/re/cache/*.cjs`) | RE and oracles of the **AoS** Fuse web randomizer and the CopperSoul QoL patcher (headless jsdom runs, write maps, golden outputs). Not relevant to Fusion | e.g. `node tools/re/fuse-headless.js --preset CopperSoul2026 --engine direct` |
| `tools/emu/scripts/*.mjs` (about 80 files) | Scenario, smoke and probe scripts per mod. Probes that read OAM/VRAM/palette every frame (`*-gfx.mjs`), lag counting, slot census, `dbt2-spike*.mjs` (an EWRAM call stub to call vanilla functions between frames) | `node tools/emu/scripts/<x>.mjs --out <dir> …` |
| `tools/verify/**` | Round verifiers: `diamond/emu-skeptic.mjs` (random soak, pause, death, softreset, room transitions; fails on watchdog or canary damage), `diamond/emu-tour.mjs` (teleport to every room, random input), probes, byte matrices | `node tools/verify/diamond/emu-skeptic.mjs --rom <gba> --out <dir> [--scenarios …]`; `.ts` ones via `node tools/verify/diamond/run.mjs <script.ts>` |
| `tools/speedup/*` | Benchmarks and prototypes behind `docs/speedup/PLAN.md` (`emu-bench*.mjs`, `process-slot.mjs`) | |

What is not there (VERIFIED by absence):

* no ARM-mode (32-bit) disassembler;
* no tracer at instruction level, since the runner has no CPU-step or breakpoint command;
* no watchpoint on memory access: `watch` samples after each frame, it does not trap on access;
* no GDB stub, because the debugger is compiled out;
* no Ghidra install. `java` exists; only the third-party XML export was used.

---

## 4. Verification and release gating

### 4.1 `check:*` commands (VERIFIED, `DS/docs/TESTING.md`, `DS/tools/check/*.mjs`)

| Command | Checks | Typical (Linux) |
|---|---|---|
| `npm run check:quick` | Tests selected by change impact (`tools/check/impact.mjs`, path rules plus computed links; no git, a content-hash stamp instead) at the quick tier without the emulator; `tsc --noEmit`; `build-diamond --check-hashes` or `--check`; `ds-alloc-check`. Prints the emulator matrices due | 0.1-1.5 min |
| `npm run check:mod -- <mod>` | That mod's tests, shared DS files and the emulator at the quick tier | about 1 min |
| `npm run check:full` | Whole suite at the frozen full tier, then G1: every test ID in `tests/inventory/full-tier.json` must have run | 2-4 min with `--workers 8` |
| `npm run check:reference` | `check:full` with `AOS_REFERENCE=1`, `AOS_CACHE=off`: every speed-up and cache off | longer |
| `npm run check:matrix` | Emulator matrices: all-mods (8 baselines x 12 boss fights), ruleset (3 seeds), Chaos smokes; builds ROMs into a temp work dir, deletes ROMs afterwards | 4.1 min with `--jobs 6` |
| `check:status`, `check:cache` | Slots, snapshots, stamps, cache size; clearing | instant |

Every command ends with one result line, for example `check:full PASS state=<hash> … G1 ok n/n …`. It writes JSON to `AOS_CHECK_RESULTS` (default `os.tmpdir()/aos-check-results`).

Exit codes: 0 pass, 1 fail, 2 setup error. Setup errors include less than 3 GB of free disk.

The infrastructure underneath:

* **Slots.** `tools/lib/slots.mjs` is a lock-file counting semaphore with three pools: `cpu` (3), `emu` (1) and `emu-file`. It recovers stale locks.
* **Snapshots.** `tools/check/snapshot.mjs` copies the tree to `os.tmpdir()/aos-snap/<state>`. `node_modules` and `.tools` are attached as symlinks, created with type `'junction'`, which Node ignores on Linux.
* **vitest config.** `vite.config.ts:271-287` sets `pool: 'forks'`, `testTimeout: 600_000` and the setup files `tests/setup/emu-lane.ts` and `fuse-v8-cache.ts`. A custom sequencer (`tests/setup/lane-sequencer.ts`) runs emulator test files one at a time while other files run in parallel.
* **Tiers.** `tests/tier.ts` and `tools/emu/tier.mjs`.

### 4.2 Assembly and template gates (VERIFIED)

* `build-diamond --check`: a fresh 4-build assembly must equal the checked-in templates byte for byte.
* `--check-hashes`: `sourceSha256` / `contentSha256` must match.
* `ds-alloc-check`: the allocation-map invariants listed in section 3.

### 4.3 Release gating (VERIFIED)

* `node tools/check-public-release.mjs`: the guard for `npm run build:public`. It refuses until every third-party component in `vendor/PERMISSIONS.json` has a recorded permission. With `--repo <dir> [--json]` it lists private paths that may not be published.
* `node tools/release/scan-dist.mjs <project root>`: a static scan of `dist-public/`. It checks third-party files byte-exact, no source maps or ROMs, and no windows of ROM bytes (it reads the clean ROM from `AOS_ROM` or `.dev-rom-path`). It prints counts and names only.
* `tools/release/patchlib.py`: an exact-string edit helper that asserts the match count and LF-only line endings.
* Hand-off and round rules in `DS/docs/TESTING.md:59-104`:
  * implementers run `check:quick`/`check:mod`;
  * every round ends with one green `check:full`;
  * a hand-off adds `check:reference`.

  Since 2026-11-10 the owner relaxed this to "size the check to the change".
* Agent workflow reports are archived as `docs/build-reports/*.md`, `docs/diamond-build-reports/*.md` (rounds r2-r8, verify-1..3) and `docs/verify-reports/*.md`.

### 4.4 `.dev-rom-path` (VERIFIED)

* A git-ignored, one-line file holding the absolute path of the user's clean AoS USA ROM, outside the repo (a `~/Downloads/...` path). Tools use it as the fallback for `AOS_ROM`: `rom-query.mjs`, `ds-alloc-check.mjs`, `scan-dist.mjs`.
* `DS/HANDOFF.md` step 4 says the project never contains ROM bytes.
* `.claude/launch.json` (also git-ignored) defines two preview servers (vite dev on 5173, preview of `dist-public` on 4173), both run with `DS/.tools/node/bin/node`.
* There is no `.claude/settings*.json`.

---

## 5. Reuse plan for the new project

### 5.1 Use directly from the current location (no copy; diamondsoul stays untouched) (INFERRED, low risk)

| Item | Path | Note |
|---|---|---|
| armips v0.11.0 | `DS/.tools/armips/v0.11.0/linux-x64/armips` | Self-contained ELF, MIT licence. Verified working this session |
| Node 22.23.3 | `DS/.tools/node/bin/node` (+ `npm`) | Official prebuilt; checksums in `DS/.tools/SHASUMS256.txt`. No system Node on PATH |
| Headless runner 1.1.0 | `DS/.tools/mgba/0.10.5/linux-x64/bin/aos-runner-1.1.0` | Works on Fusion with `--no-aos` (measured). The AoS status probes are meaningless on Fusion and on a combined ROM |
| GUI mGBA with Lua | `flatpak run io.mgba.mGBA` | For human play-tests and Lua monitors; needs a display |

Risk: a later rebuild or cleanup in diamondsoul could move these. Pin by sha256: armips `1d960956…3325`, runner `01405252…a010`.

### 5.2 Copy into the new project (INFERRED plan; all are the lead's own code unless noted)

* **Runner source**: `DS/tools/emu/aos-runner.c` + `DS/tools/emu/CMakeLists.txt`, as the base of a **game-agnostic runner** with these changes:
  * a probe table per game, chosen by the ROM code (`AMTE` / `A2CE`) or by the running game in a combined ROM;
  * a frame-counter address per game;
  * the AoS slot and status block made optional.

  Build it offline against the kept SDK: `cmake -DAOS_MGBA_SDK_DIR=DS/.tools/mgba/0.10.5/linux-x64/sdk …`, using local gcc 13.3.0 and cmake 3.28.3. The SDK's `libmgba.a` is MPL-2.0. Copy it (and its licence) into the new project's own git-ignored `.tools/`.
* **Node driver**: `DS/tools/emu/run.mjs` (the protocol client, `pngStateToRaw`, batching) and `DS/tools/emu/emu-slot.mjs`. The constants `AOS`, `DS_MAILBOX_COMMANDS` and `DS_BOSSES` are AoS-specific.
* **Flow pattern**: `DS/tools/emu/scripts/aos-flow.mjs`, the condition-driven pattern of waiting on RAM rather than frame counts. Reuse it for AoS. Fusion needs its own flow (title → file select → new game → control).
* **Assembly pipeline**: `DS/tools/build-diamond.mjs` (multi-base diff into templates, with a self-check) and `DS/src/engines/diamond/template.ts`. They are assembler-agnostic. The base constants (`0x087B0000`, `0x0203F000`) and `layout.json` must be redefined per game, and for a combined ROM per game half.
* **Infrastructure**: `DS/tools/lib/slots.mjs`, `DS/tools/lib/cache-root.mjs`, `DS/tools/check/*`, `DS/tests/setup/emu-lane.ts`. Useful if several agents test in parallel, but heavyweight. Adopt `slots.mjs` and the one-result-line convention first.
* **Thumb tools**: `DS/tools/re/thumb-disasm.js`, `DS/tests/helpers/thumb-model.ts`. These are game-agnostic Thumb tools.
* **ELF dumper**: `DS/tools/re/elf-dump.js`, for inspecting ARM `.o` files once a C compiler exists.
* **Build scripts for the tools themselves**: `DS/tools/re/diamond/armips-build.mjs` and `DS/tools/emu/build.mjs`, as pinned-source rebuild recipes. They need the network for the clone; the commit and tree pins are inside them.
* Do **not** copy `aos-symbols.json`, `rom-facts.json` or other ROM-derived docs into a public repo without checking their provenance (they come from third-party and ROM data). That is outside this topic.

### 5.3 Missing for the new project (VERIFIED absent on this machine)

| Need | Status | Options (not installed; network needs approval) |
|---|---|---|
| ARM C compiler for ARM7TDMI (Samus and Soma player code is large; C is likely wanted) | **absent**: no `arm-none-eabi-gcc`, no clang | Arm GNU Toolchain (diamondsoul notes 15.2.rel1; flags proposed in `DS/docs/re/diamond/toolchain.md:23-25`: `-mthumb -mcpu=arm7tdmi -Os -ffreestanding -fno-builtin -mlong-calls`, link at two bases and diff), or devkitARM. Building gcc from source without network is not possible |
| ARM linker or objcopy | absent | same toolchain |
| ARM-mode disassembler | absent: `thumb-disasm.js` is Thumb-only; host `objdump` has no ARM target | binutils (arm-none-eabi-objdump), or extend `thumb-disasm.js` |
| Instruction trace, breakpoints, memory-access watchpoints | absent in the runner: libmgba was built without the debugger (`DISABLE_DEPS`, no debugger or GDB stub) | Rebuild libmgba with the debugger enabled. This needs the mGBA source, and the clone was deleted (network needed), or the GUI mGBA's debugger and GDB stub |
| Lua scripting headless | absent by design | Flatpak GUI mGBA only; or implement the needed hooks in C in the runner |
| Fusion RAM map, symbols, free space | none in diamondsoul | other research tasks |
| Support for two games in one ROM | none | runner probes per game; template bases per game; a combined-ROM layout file |
| Python packages | no pip | Write tools in Node (as diamondsoul does) or stdlib Python |

---

## 6. Pitfalls and environment quirks recorded in diamondsoul

All VERIFIED with their sources.

* **No display needed, no sandbox issues for the runner.** It is a console program without a frontend (`DS/docs/EMULATOR-TESTS.md:1-6`). The GUI mGBA is a Flatpak (`io.mgba.mGBA`): it needs a display, and file access is subject to Flatpak's sandbox (INFERRED, standard Flatpak behaviour; not documented in diamondsoul).
* **Origin on Windows.** The project moved to Linux on 2026-10-25 (`DS/HANDOFF.md`, `DS/RELEASE-STATUS.md:310-331`). Many docs still say `%TEMP%`, `%LOCALAPPDATA%`, `.exe`, MAX_PATH or 8.3 paths. On Linux these map to `os.tmpdir()`, `~/.cache`, and no suffix. Linux-only fixes were needed in `vite.config.ts` and two tests. A port slip (re-exporting `ARMIPS` without a local binding) was caught by `check:full`.
* **Windows MAX_PATH** broke armips, MSBuild and Python on long paths. The workarounds are short work dirs and armips writing short names; they are harmless on Linux.
* **armips quirks.**
  * `.create`/`.org` cannot use `.definelabel` labels.
  * GCC ≥ 13 needs `-include limits` to build armips.
  * CMake 4 needs `-DCMAKE_POLICY_VERSION_MINIMUM=3.5`.
* **Thumb BL range of ±4 MiB.** Code placed far up in the ROM needs veneers or trampolines. This matters even more in a combined 32 MiB ROM.
* **Timing and flakiness.**
  * A game frame can straddle the runner's frame boundary (a lag frame): read state 2 frames after an event.
  * Hit-stop, message boxes, boss intros and the pause menu freeze the game's frame hook. A soul-get box keeps the input lock at 0, so bots must press A when the tick counter stalls.
  * Title input is ignored until about frame 1500, so frame-exact timelines are brittle; prefer condition-driven waits.
  * God mode does not survive one hit above max HP.

  (`DS/docs/EMULATOR-TESTS.md:285`, `:377-388`)
* **vitest flakiness.**
  * There is a known vitest RPC timeout in `fuse.test.ts` with 3-4 workers under load. Rerun the file alone; a `G1 SHRANK` with 0 failures means a worker died (`DS/RELEASE-STATUS.md:18`, `:41`, `:149`; `DS/docs/TESTING.md:73-76`).
  * "vite-node hangs in this environment", so TypeScript is run through Vite's SSR loader (`DS/tools/verify/diamond/run.mjs:2-4`).
* **Emulator fidelity limits.**
  * Only the HLE BIOS has been used; a real BIOS was never tested.
  * No sound.
  * PNG GUI-state conversion was never tested with a real GUI-saved state.
  * Screenshots are uncompressed-deflate PNGs of about 115 KB (no zlib).
  * Real save/load cycles were never run.
  * Bots prove "boots, runs, no crash"; humans prove beatability.

  (`DS/docs/EMULATOR-TESTS.md:808-821`)
* **Resource discipline.**
  * One emulator at a time machine-wide by default (`AOS_EMU_SLOTS=1`).
  * An emu-slot wait gives up after 480 s, below vitest's 600 s timeout.
  * The disk floor is 3 GB.
  * The owner's rule: one heavy run at a time, and ask before more than about 20 min of CPU (`DS/HANDOFF.md` section 5).
* **Runner build.** A rebuilt runner always gets a new versioned filename, because snapshots attach `.tools` live (`DS/docs/TESTING.md:218-221`).
* **AoS clean-ROM noise.** Every frame logs `Bad memory Store8: 0x00000000`, `Bad BIOS Load16` and `Invalid video register 0x04E`. These are vanilla behaviour and only counted (`DS/docs/EMULATOR-TESTS.md:207-208`).
* **Fusion-specific observation** (this session): idle waiting runs in the BIOS Halt loop. The stuck-PC criterion skips BIOS PCs and the Halt SWI resets the hang counter, so neither fires falsely.

---

## What this means for the new project

1. **Tools.** Day one needs no network: armips, the headless runner and Node can be called from `DS/.tools` immediately. Record the sha256 values and plan a copy into the new project's own git-ignored `.tools/` (copying binaries out of diamondsoul only reads it).
2. **Emulator harness.** Fork `aos-runner.c` into a dual-game runner. It already handles any GBA ROM up to 32 MiB (the PC-in-ROM check is `(pc & 0x01FFFFFF) < romSize`, `aos-runner.c:1002`).
   * Add per-game probe sets and a "which game is active" probe for the combined ROM.
   * Rebuild offline against `DS/.tools/mgba/0.10.5/linux-x64/sdk` in about 10 s.
   * The JSON protocol, `run.mjs`, savestates, watchdog and canaries carry over unchanged.
3. **Patch pipeline.** Keep armips and the multi-base-diff template idea for small hooks. For the large new player-character code (Samus in AoS, Soma in Fusion), a C toolchain (`arm-none-eabi-gcc`) is the main missing piece. Getting it needs the user's approval for a download of about 300 MB. Without it, everything must be hand-written Thumb assembly.
4. **Debugging gap.** No headless instruction tracer, breakpoints or access watchpoints exist. Choose one:
   * rebuild libmgba with its debugger (needs the mGBA source again);
   * add a per-instruction hook in the runner (`aos-runner.c` already installs CPU hooks for illegal-opcode detection; INFERRED feasible);
   * use the Flatpak GUI's debugger or GDB stub.
5. **Test process.** diamondsoul's check-tier, slot and snapshot machinery solves multi-agent contention. Its essentials are worth adopting early: a machine-wide emulator slot, a single result line, a frozen test inventory. Its size is optional.
6. **Fusion probes.** Fusion's waiting pattern (Halt about 10 per frame) differs from AoS (`VBlankIntrWait` once per frame). Any frame-counter-based hang detection must use Fusion's own frame counter, whose address comes from other research.

## Open questions

* How was `DS/.tools/node` (v22.23.3 Linux) obtained on this machine? `SHASUMS256.txt` matches nodejs.org's release file, but there is no local record of the linux-x64 tarball's hash check. INFERRED: an official tarball.
* Is the Flatpak mGBA allowed for agent use (it needs a display), and do the four Lua scripts actually run on 0.10.5? They are marked "NOT YET RUN".
* Will the user approve downloading an ARM GNU toolchain or devkitARM, and which version? This decides whether the player code is written in C.
* Should the new project depend on `DS/.tools` paths, or own copies? Ownership and licences: armips MIT, libmgba MPL-2.0, the runner and scripts are the lead's own code with no LICENSE file in diamondsoul.
* Is a debugger-enabled libmgba needed, for traces and watchpoints during Fusion and AoS player-code RE? If so, the mGBA 0.10.5 source must be fetched again.
* Has the PNG GUI-savestate conversion ever been checked against a state saved by the Flatpak GUI? It was not, per `DS/docs/EMULATOR-TESTS.md:401`.
