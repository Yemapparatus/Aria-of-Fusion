# 06 — GBA platform constraints: making Metroid Fusion and Aria of Sorrow coexist and switch

Research date: 2026-11-10. Scope: GBA hardware limits, combining two 8 MB games in one ROM, switching between them at runtime, save/RAM handoff, emulator-side alternatives, and the OBJ and sound budgets for importing a foreign player character.

Tags: **VERIFIED** means read in a source during this session (URL given). **LIKELY** means consistent recollection or indirect evidence. **UNVERIFIED** means from memory and not confirmed.

---

## Bottom line

- **A 16 MB image (8 MB Fusion + 8 MB Aria) fits easily under the GBA's 32 MB ROM limit, so ROM space is not the problem.** The game ROM window is 0x08000000-0x09FFFFFF, mirrored at 0x0A000000 and 0x0C000000 with different waitstates (VERIFIED, GBATEK). Konami did ship both Castlevania GBA games on one 128 Mbit (16 MB) cartridge: the EU Castlevania Double Pack board AGB-Y11-02 carries a Macronix MX23L12806 mask ROM and a 32 KB Fujitsu MB85R256S FRAM (VERIFIED, gbhwdb). How Konami laid the two games out is **not documented anywhere I could reach**.
- **Recommended asymmetric layout: keep Aria at 0x08000000 and relocate Fusion to 0x08800000 (or 0x09000000) by relinking the Fusion decompilation.** metroidret/mf (MIT) builds mf_us.gba from `linker.ld` with `rom ORIGIN = 0x08000000`. It is about 91% decompiled (3281/3607 functions) with about 85% of data out of blobs, but its README says it "is not shiftable" yet (VERIFIED). Aria has no decomp (none found), so relocating Aria would need heuristic pointer scanning across 8 MB. Keeping Aria at its native base also keeps every known Aria offset, including the lead's randomizer, valid.
- **Save type: both games use 32 KB SRAM-protocol saves. That is compatible, but Fusion alone fills about all 32 KB.** The Fusion decomp has `src/sram/sram.c` and mirrors SRAM into EWRAM at 0x02038000. Data Crystal maps Fusion's SRAM image from 0x0000 to 0x7FFF: 3 slots, each 0x1200 bytes plus a 0x1200-byte backup (VERIFIED/LIKELY). Aria's EU cart uses a 32 KB MB85R256 FRAM, which is SRAM-protocol (VERIFIED, gbhwdb). Two full saves will **not** fit in 32 KB, so trim the slots (for example one slot per game with no backups) or use 64 KB SRAM (mGBA supports `SRAM512` only through a config override).
- **Runtime switching is a "warm reboot into the other game":** save the outgoing game's state to SRAM, write a handoff record, then jump to the other game's entry point. That game's own init clears RAM and reinstalls its IRQ handler. Fusion's `InitializeGame` already DMA-fills all of EWRAM, fills IWRAM except the last 0x200 bytes, clears graphics RAM, calls `LoadInterruptCode()`, reads SRAM and inits audio (VERIFIED, decomp). A handoff record in SRAM survives all of that. Estimated switch time is about 0.5-1.5 s, dominated by room loading and fades rather than by RAM clears (estimate).
- **"Boot straight into a room" is already solved for Fusion.** mars-patcher (GPL-3.0, biospark / MetroidAdvRandomizerSystem) writes a starting-location record {area u8, room u8, door u8, x u16, y u16} through a reserved pointer patched into the ROM by mars-fusion-asm (VERIFIED, `starting.py`). For Aria, use the lead's own randomizer knowledge.
- **Both games use Nintendo's MP2K (m4a/"Sappy") sound driver.** Aria is listed as the "mono version" of MP2K, with its USA song table at ROM 0x27CD38 (495 entries). Fusion is listed among games with "compatible drivers that improve and extend MP2k" (VERIFIED, loveemu docs). Porting individual sound effects across is feasible in principle: same song-header, voicegroup and sample formats. Expect friction from Fusion's driver extensions and the different mixer rates.
- **Fusion OBJ budget is concrete.** Enemy and sprite graphics live at OBJ VRAM 0x06014000-0x06017FFF in 8 rows of 0x800 bytes, and their palettes at OBJ palette rows 8-15 (PALRAM_OBJ+0x100). That leaves 0x06010000-0x06013FFF and palette rows 0-7 for Samus, HUD, projectiles and particles. OAM affine slots 28-31 are used for rotation (VERIFIED, `src/sprite.c`). Aria's budget is unknown and must be measured.
- **Emulator-side switching (mGBA Lua `Core.loadFile`, save states, memory read/write; mGBA 0.10+) is the fastest prototype path but is emulator-only.** Archipelago-style separate ROMs give cross-game item flow with no ROM merging, but no seamless walk-through transitions. A combined ROM is the only option that runs on real hardware and flashcarts.

---

## 1. Memory map, cartridge limits, save types, compatibility

### Memory map (VERIFIED, GBATEK https://problemkaputt.de/gbatek.htm)
- ROM: 0x08000000-0x09FFFFFF (WS0), 0x0A000000-0x0BFFFFFF (WS1) and 0x0C000000-0x0DFFFFFF (WS2). These are the same up-to-32 MB ROM seen through three waitstate configurations. The ROM bus is 16 bits wide.
- Mirrors do **not** help relocation: each mirror maps the same offset 0, so two images at offset 0 cannot coexist.
- Game Pak SRAM region: 0x0E000000-0x0E00FFFF, max 64 KB, 8-bit bus.
- OAM: 0x07000000-0x070003FF holds 128 OBJ entries and 32 affine parameter groups.
- OBJ tile VRAM: 0x06010000-0x06017FFF (32 KB) in BG modes 0-2, but only 0x06014000-0x06017FFF (16 KB) in bitmap modes 3-5.
- OBJ palette: 0x05000200-0x050003FF (256 colours, or 16 rows of 16).
- IWRAM 0x03007F00-0x03007FFF is reserved for the interrupt vector, interrupt stack and BIOS call stack.
- ROM timing: the BIOS starts the cart at 4,2 waitstates with prefetch off. Games commonly set 3,1 with prefetch on through WAITCNT (VERIFIED, https://problemkaputt.de/gbatek-gba-cartridge-rom.htm). Fusion writes `REG_WAITCNT = WAIT_SRAM_4CYCLES | WAIT_BANK0_3CYCLES | ...` in `InitializeGame` (VERIFIED, https://raw.githubusercontent.com/metroidret/mf/HEAD/src/init_game.c).

### Max ROM size and the EEPROM caveat
- Maximum 32 MB (VERIFIED, GBATEK memory map).
- On 32 MB carts the EEPROM sits in the top 256 bytes, leaving 0x08000000-0x09FFFEFF for ROM (VERIFIED, https://problemkaputt.de/gbatek-gba-cart-backup-eeprom.htm). This does not matter for us because both games use SRAM.

### Save hardware (VERIFIED, GBATEK backup pages)
| Type | ID string | Size | Notes |
|---|---|---|---|
| SRAM/FRAM | `SRAM_Vnnn` | 32 KB | Byte access only (LDRB/STRB). Reads must run from WRAM. 0x0E000000-0x0E007FFF |
| Flash 64K | `FLASH_V` / `FLASH512_V` | 64 KB | Command protocol at 0x0E005555/0x0E002AAA. 4 KB sector erase. Rated about 10,000 writes per sector |
| Flash 128K | `FLASH1M_V` | 128 KB | Two 64 KB banks, switched by command 0xB0 then a bank write to 0x0E000000 |
| EEPROM | `EEPROM_V` | 512 B / 8 KB | Serial access, through DMA, at 0x0DFFFF00+ |

The cartridge header has no save-type field. Tools detect the type from the ID strings, which must be word-aligned and zero-padded (VERIFIED, https://problemkaputt.de/gbatek-gba-cart-backup-ids.htm).

### What each game uses
- **Metroid Fusion (USA, AMTE): 32 KB SRAM.**
  - The decomp links `src/sram/sram.o` and `src/sram_misc.o`, and defines `EWRAM_SRAM = EWRAM_BASE + 0x38000` (VERIFIED, https://raw.githubusercontent.com/metroidret/mf/HEAD/linker.ld and include/structs/save_file.h).
  - `struct SaveFile { u8 todo[0x1200]; }`, `SRAM_HEADER_SIZE 0x80`, `SRAM_FULL_HEADER_SIZE 0x100` (VERIFIED).
  - Data Crystal maps the EWRAM copy of SRAM (VERIFIED, https://datacrystal.tcrf.net/wiki/Metroid_Fusion/RAM_map):
    - 0x2038000-0x20380FF: header and a copy of it.
    - Slot A 0x2038200, backup 0x2039400.
    - Slot B 0x203A600, backup 0x203B800.
    - Slot C 0x203CA00, backup 0x203DC00 through 0x203EE00.
    - Then more SRAM regions up to 0x7FFF.
  - So Fusion uses essentially the whole 32 KB (LIKELY: community map).
  - The decomp has no flash objects. The exact `SRAM_V` string was not seen (UNVERIFIED that it is present).
- **Aria of Sorrow (USA, A2CE): 32 KB SRAM-protocol.**
  - The EU cart AGB-A2CP-0 is board AGB-E11-01 with a Fujitsu MB85R256 FRAM. MB85R256 is a 256 Kbit (32 KB) FRAM (VERIFIED chip, https://gbhwdb.gekkio.fi/cartridges/AGB-A2CP-0/; capacity from the part number, LIKELY).
  - Secondary sources list Aria as SRAM 32 KB (LIKELY).
  - USA No-Intro dump: 8,388,608 bytes, CRC32 35536183, SHA-1 ABD71FE01EBB201BCC133074DB1DD8C5253776C7. The Advance Collection extraction has a different hash (CRC32 CA9B82DD) (VERIFIED, https://forums.libretro.com/t/the-castlevania-advance-collection-gba-roms-from-no-intro-pack/35263).
- The USA board for neither game is in gbhwdb (0 submissions).

### How emulators and flashcarts detect the save type
- **mGBA**:
  - Override table: `GBAOverrideFind` matches the 4-byte game code against `_overrides[]`. There is no entry for AMTE or A2CE (VERIFIED, https://raw.githubusercontent.com/mgba-emu/mgba/master/src/gba/overrides.c).
  - Otherwise it runs `GBA_SAVEDATA_AUTODETECT`, resolved by the first access. An 8-bit read of 0x0E region gives SRAM. A store to the flash command address gives Flash, any other store gives SRAM. A 16-bit store to the 0x0D region gives EEPROM (VERIFIED, https://raw.githubusercontent.com/mgba-emu/mgba/master/src/gba/memory.c).
  - Autodetect never yields 64 KB SRAM. `SRAM512` is selectable only through a config override (`[override.XXXX] savetype=SRAM512`). That string is accepted in the 0.10.5 tag (VERIFIED, https://raw.githubusercontent.com/mgba-emu/mgba/0.10.5/src/gba/overrides.c).
  - Practical consequence: a combined ROM with a new game code and plain 32 KB SRAM needs no special handling in mGBA. 64 KB would need a user-side override.
  - mGBA also forces SRAM for its new bootleg-multicart mapper (`GBA_UNL_CART_MULTICART`), listed as a 0.11 feature.
- **BizHawk**: uses an mGBA core (mGBA 0.10.0 per Emulation General). Expect mGBA autodetect behaviour; save type can be adjusted in BizHawk's gamedb (LIKELY).
- **EverDrive GBA (X5 family)**:
  - Uses a save database `GBASYS/sys/bram-db.dat`.
  - ROMs not in the database default to SRAM+RTC.
  - Developers can force a type through the first character of the game ID: `1` EEPROM, `2` SRAM, `3` FLASH-64, `4` FLASH-128 (VERIFIED, krikzz v1.13 notes quoted at https://stoneagegamer.com/everdrive-gba-downloads.html).
  - So a combined hack with an unknown ID gets SRAM by default.
  - The 32 MB ROM limit is not stated there (LIKELY supported).
- **EZ-Flash Omega / Omega DE**:
  - Community sources report 32 MB PSRAM and ROMs up to 32 MB. The DE uses FRAM for saves. AUTO save detection reportedly fails on some hacks, so users set the type manually (LIKELY; the official manual pages returned 404).
- **Analogue Pocket**:
  - Running real carts works by definition.
  - For the openFPGA GBA core (spiritualized1997/openFPGA-GBA), the README states neither a ROM size limit nor a save-detection method (VERIFIED absence).
  - The MiSTer GBA core it derives from needs a 64 MB+ SDRAM module for 32 MB games (VERIFIED, https://raw.githubusercontent.com/MiSTer-devel/GBA_MiSTer/master/README.md).
  - Treat Pocket support for 16/32 MB as LIKELY but untested.

**Recommendation:** stay at **16 MB if it fits, else 32 MB, with 32 KB SRAM** and an `SRAM_V113`-style ID string in the image. That is the most compatible combination. Avoid EEPROM and Flash entirely.

---

## 2. Relocating an 8 MB game to another ROM base

### What breaks when a game moves from 0x08000000 to 0x08800000 / 0x09000000
1. **Absolute ROM pointers in data:** level and room tables, graphics, palette and tilemap pointers, script tables, text, and sound data. MP2K song tables, song headers and voicegroups are all absolute pointers.
2. **Literal pools:** ARM/Thumb `ldr rX, =0x08xxxxxx` constants, including function pointers (callbacks, state-machine tables, IRQ tables) and `bx` long-call targets.
3. **Arithmetic on ROM addresses:** for example `base + index*size` where `base` is an immediate, or masking with 0x01FFFFFF. These have to be found by hand.
4. **Code copied to IWRAM/EWRAM:** its literal pools still point into ROM and need relocating. Relative branches **from RAM-resident code into ROM** would break if any exist; in practice they cannot reach and go through literal pools.
5. **The entry point:** the BIOS only validates the header at 0x08000000. A second game's header is just data. A bootstrap jumps to its entry point, the ARM code at base+0xC0 after the branch at base+0x00 (LIKELY, standard crt0).
6. **Unaffected:** Thumb `BL` and ARM `B/BL` within ROM, which are PC-relative, and all RAM, IO and SRAM addresses.

### Techniques
- **Relink from a decomp:** change `rom ORIGIN` in `linker.ld` and rebuild. This is only correct when the decomp is "shiftable", meaning no hard-coded ROM addresses remain in C or asm and all data is symbolised.
  - metroidret/mf is MIT, has 91% of functions and 85% of data done, and the README warns "This decomp is not shiftable, don't use it as a base to work on anything" (VERIFIED, https://raw.githubusercontent.com/metroidret/mf/HEAD/README.md).
  - The remaining work is to finish symbolising the data blobs, then verify with a shift test: insert padding at the start and check that the game runs.
  - Build needs agbcc and binutils-arm-none-eabi.
- **Heuristic pointer scan (for Aria):**
  1. Find every aligned 32-bit word in [0x08000000, 0x08800000) and classify it as a pointer if its target is plausible (aligned, lands on a known structure or code start).
  2. Cross-check against a disassembly (Ghidra or IDA with a GBA loader) for literal pools.
  3. Exclude compressed graphics and PCM samples, where false positives live.
  - Expect a few hundred unresolved ambiguities in 8 MB (estimate).
- **Trace-assisted validation:** run both the original and the relocated build in an instrumented emulator. mGBA's debugger and watchpoints work; a scripted trace of every ROM read address is better. Any read in the old 0x08000000-0x087FFFFF window by the relocated game is a missed pointer. The full game has to be played through, with TAS input movies if possible.
- **Avoid relocating Aria at all:** keep Aria at 0x08000000 so its offsets, DSVEdit support and the lead's randomizer keep working. Relocate Fusion through the decomp. **This is the main recommendation of this report.**

### Castlevania Double Pack (the lead to check)
- **What is VERIFIED:**
  - USA cart AGB-BXKE-0, released January 2006.
  - EU cart AGB-BXKP-0: board AGB-Y11-02, ROM Macronix MX23L12806-12C (a 128 Mbit = 16 MB part), RAM Fujitsu MB85R256S (32 KB FRAM) (https://gbhwdb.gekkio.fi/cartridges/AGB-BXKP-0/).
  - Search results cite GameHacking.org listing the USA dump as "16M", CRC32 DBCECC7D (the site itself returned 403).
- **What is NOT known:**
  - Where Aria sits inside it and whether it is a byte-identical relocation.
  - No romhacking post, Data Crystal page, DSVEdit constants file or decomp note describes the layout. DSVEdit's `constants/` shows only `aos_constants.rb`, with no Double Pack variant.
  - TCRF says the Double Pack's *Harmony* differs from the original (changed drops and names), so Konami rebuilt at least Harmony from source (secondary, via search snippet).
- **Implications (my analysis):** 8 MB + 8 MB = exactly 16 MB, so the menu, shared save logic and both games had to be packed. The Double Pack therefore cannot be "two untouched 8 MB images". If Aria was recompiled and relinked, a diff against the standalone Aria would show relocated pointers, **but also any other build changes**. It could give a candidate relocation table that still needs validation, not a guaranteed exact one.
- **How to answer it legally:** the lead dumps their own Double Pack cart, if they own one, and diffs locally. Search the Aria section for the standalone ROM's code at a 0x800000 offset, and test whether differing words equal `old+0x800000`. Save handling also matters: Double Pack carts have only 32 KB, shared by both games, so Konami must have fit both saves into 32 KB. That is useful precedent for question 4 (LIKELY inference).

### Other official multi-game GBA cartridges (evidence that publishers did this)
- Sega's "2 Games in 1" packs: Columns Crown & ChuChu Rocket (16 MB), Sonic Battle & ChuChu Rocket (32 MB). Per Sega Retro, as quoted in search results, these are "just a menu" to select between the games; the Sega Retro page itself was blocked.
- Many THQ, Majesco and DSI "2 in 1" packs exist (gbhwdb lists "2 Game Pack!" and "2 in 1 Game Pack" titles).
- No source I found says whether these used mappers or relinked binaries (UNVERIFIED either way). Licensed Nintendo boards have no mapper (LIKELY), so relinking is the likely method.
- Bootleg multicarts do use mappers: Lesserkuma's GBA_MultiMenu (GPL-3.0) supports up to 512 ROMs and 256 MiB on specific bootleg flash chips, and copies each game's SRAM to flash on switch (VERIFIED, https://github.com/Lesserkuma/GBA_MultiMenu). That route is irrelevant to standard carts and emulators except mGBA 0.11+.

---

## 3. Switching between games at runtime

### State that must be torn down and rebuilt
- **Interrupts:** set IME=0, IE=0, acknowledge IF. The IRQ handler pointer at 0x03007FFC belongs to whichever game is running: Fusion links `gInterruptCodePointer` at IWRAM+0x7FFC (VERIFIED, linker.ld). The incoming game's init must reinstall its own; Fusion's `InitializeGame` calls `LoadInterruptCode()` and then sets `REG_IE = IF_VBLANK | IF_DMA2 | IF_GAMEPAK` (VERIFIED).
- **DMA:** stop all 4 channels. Pay special attention to DMA1/2 (sound FIFO) and HBlank DMA.
- **Timers:** stop timers 0-3. MP2K uses Timer 0 for the FIFO rate.
- **Sound:** silence by writing SOUNDCNT_H/X. Ideally call the outgoing game's `m4aSoundVSyncOff`/`m4aMPlayAllStop` equivalent first.
- **Display:** force blank (DISPCNT bit 7), then clear or overwrite VRAM, OAM and palettes.
- **RAM:** both games assume they own all of EWRAM and IWRAM. Fusion zero-fills EWRAM 256 KB and IWRAM minus the top 0x200 bytes on boot and in its own soft reset (VERIFIED, init_game.c and softreset.c). Fusion's soft reset does **not** use the BIOS SoftReset; it reinitialises manually.
- **Stacks:** each game's crt0 sets its own stack pointers.

### BIOS helpers (VERIFIED, https://problemkaputt.de/gbatek-bios-reset-functions.htm)
- **SoftReset (SWI 0x00):**
  - Zero-fills 0x03007E00-0x03007FFF.
  - Sets sp_svc=0x03007FE0, sp_irq=0x03007FA0, sp_sys=0x03007F00.
  - Jumps in ARM state to 0x08000000 if byte [0x03007FFA]==0, else to 0x02000000.
  - It **cannot** jump to 0x08800000, so for a relocated game use a manual jump to its entry point instead.
- **RegisterRamReset (SWI 0x01)**, flags in R0:
  - bit0: EWRAM. bit1: IWRAM except the last 0x200 bytes. bit2: palette. bit3: VRAM. bit4: OAM. bit5: SIO. bit6: sound regs. bit7: other regs.
  - Bugs: always sets DISPCNT=0x0080 and destroys the SIODATA32 low bits.
  - Clearing EWRAM (bit0) must not be done while running from EWRAM.

### Recommended switch sequence (design sketch)
1. The outgoing game reaches a transition door. A hook builds the handoff record {magic, target game, target room/door/position, cross-game inventory}.
2. Write the outgoing game's save block to its SRAM area, then write the handoff record. Byte writes run from IWRAM. At 8-bit with 4-8 waitstates, 32 KB takes about 0.4-0.6 M cycles, about 25-35 ms (estimate). DMA is unsuitable for 8-bit SRAM (LIKELY).
3. Set IME=0, call RegisterRamReset with VRAM, OAM, palette, sound and regs (not EWRAM if the stub runs there), then jump to the target game's entry point.
4. The incoming game's own crt0 and init run normally (RAM clear, IRQ install, SRAM read). A hook early in its init sees the handoff magic, skips logos and title, loads its own save block, overrides the spawn location, applies the cross-game inventory, and clears the magic.

**Passing the parameter:** SRAM is the only medium that survives every game's RAM clear without patching those clears.
- Alternative: a small EWRAM region excluded from both games' clear loops. Fusion lists 0x02033000-0x02033FFF and 0x02038100-0x020381FF as unused (Data Crystal). This requires patching the DMA fills in both games.
- Do not use 0x03007E00-0x03007FFF, the BIOS and stack area.

**Speed:** RAM clears and IRQ setup cost a few milliseconds. The visible cost is the incoming game's room load (decompress tileset, tilemaps and graphics) plus fades. **About 0.5-1.5 s per switch** is a realistic target (estimate, not measured).

**Boot straight into a room:**
- Fusion: mars-fusion-asm adds a starting-location record at a reserved pointer (`ReservedPointersMF.STARTING_LOCATION_ADDR`). mars-patcher writes `area`, `room`, `door` (door index found by scanning the area door table, 0xC bytes per entry), `x_pos`, `y_pos`, and computes the position from the save-pad sprite (ID 0x1F) when present. Starting equipment goes through `starting_equipment(rom)` (VERIFIED, https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-patcher-py/main/src/mars_patcher/mf/starting.py). Point the patched code at the SRAM handoff record instead of a ROM constant.
- Aria: the lead's randomizer covers start-room changes. The Aria RAM map gives save-relevant EWRAM fields: story flags 0x02000340, visited areas 0x0200037C, bosses 0x0200037F, souls 0x0201331C+ (VERIFIED, https://datacrystal.tcrf.net/wiki/Castlevania:_Aria_of_Sorrow/RAM_map).

---

## 4. RAM conflict and save budget

- Snapshotting raw RAM is impossible: 256 KB EWRAM + 32 KB IWRAM per game far exceeds 32-64 KB of SRAM, and VRAM state would also be needed. Each game must be **re-entered from its own save format**, which is how the "warm reboot" design above works.
- **SRAM budget:**
  - 32 KB standard. Fusion's native layout already uses about 0x7FFF, with 3 slots of 0x1200 bytes, each with a 0x1200-byte backup.
  - Aria's native footprint is unknown (open question; the lead can check).
  - Budget options:
    - **(a) Trim (recommended):** one Fusion file (0x1200 bytes plus header) + one Aria file + a cross-game block of 1-2 KB fits in 32 KB with room for a backup copy of each. Konami's Double Pack fit two games' saves into one 32 KB FRAM.
    - **(b) 64 KB SRAM:** the address space allows it (0x0E000000-0x0E00FFFF). mGBA emulates it only through the `SRAM512` override. Flashcart and real-cart support varies (GBA-Exploader defines SRAM 32K/64K constants for Omega, per search snippet). Poor out-of-box UX.
    - **(c) Flash 128 KB:** plenty of room, but both games' save drivers would need replacing. Flash reads need RAM-resident code, 4 KB sector erases are slow, and endurance is about 10k writes per sector. Bad for frequent switching.
- **Wear and timing:** SRAM and FRAM have no meaningful write wear. FRAM is rated for far more cycles than needed (LIKELY). On flashcarts the SRAM is either battery-backed or flushed to SD by the firmware on reset or menu return, so frequent switch saves are fine (LIKELY). Write the handoff record **last**, with a checksum and magic, so a power cut mid-switch leaves the previous valid state.

---

## 5. Alternatives to one combined ROM

| Approach | How | Pros | Cons |
|---|---|---|---|
| **Combined ROM** | One 16/32 MB image, warm-reboot switching | Runs on hardware, flashcarts and every emulator; one file; seamless transitions | Relocation work (Fusion via decomp); save trimming; hardest engineering |
| **mGBA Lua launcher** | `Core.loadFile(path)`, `Core.reset()`, `saveStateBuffer`/`loadStateBuffer`, `memory.wram`/`memory.iwram` read/write, callbacks `frame`/`reset`/`keysRead`, TCP sockets (VERIFIED, https://mgba.io/docs/scripting.html; scripting since 0.10) | No relocation; each game keeps its own save; fast to prototype; can keep save states per game for instant switch | mGBA-only; script must spot transition triggers and inject state; the docs list no GBA savedata memory domain (`Core.loadSaveFile` exists); fragile UX |
| **BizHawk Lua** | Archipelago-style connector `connector_bizhawk_generic.lua` over TCP 127.0.0.1:43055-43059 with `read`/`guarded_read`/`write`/`guarded_write`/`lock` (VERIFIED, ArchipelagoMW worlds/_bizhawk/__init__.py) | Proven pattern for GBA randomizers | Windows-centric; heavier; ROM swap via Lua `client.openrom` (UNVERIFIED) |
| **Archipelago multiworld** | Two separate patched ROMs plus AP server | Item sharing across games is already solved by the framework. mars-patcher's README says an Archipelago APWorld uses it (VERIFIED mention); no Aria APWorld found | No physical "walk through a door into the other game"; two emulator windows; depends on AP |

**Verdict:** prototype the gameplay loop with an mGBA Lua launcher, but build toward the combined ROM for the shipped product, because the project's goals 1-3 imply seamless transitions.

---

## 6. Budgets for importing a foreign player character

### Fusion (VERIFIED, https://raw.githubusercontent.com/metroidret/mf/HEAD/src/sprite.c and linker.ld)
- **Sprite graphics:** `VRAM_BASE + 0x14000 + gfxRow*0x800`, so 8 rows × 2 KB (64 4bpp tiles each) = 16 KB at 0x06014000-0x06017FFF. The row at 0x7800 is also used for a debug sprite.
- **Sprite palettes:** `PALRAM_OBJ + 0x100 + row*32`, so OBJ palette rows 8-15.
- **What remains for Samus, arm cannon, beams, particles and HUD:** 0x06010000-0x06013FFF (512 tiles) and OBJ palette rows 0-7. The exact Samus streaming window was not traced (LIKELY).
- **OAM:** the buffer is bounded by `OAM_BUFFER_DATA_SIZE`. Affine matrices use OAM parameter slots 28-31 for rotating sprites.
- Samus graphics are stored uncompressed as many small pieces assembled per frame (MAGE developer comment on Metroid Construction, as quoted in search results). Importing Samus therefore means **per-frame DMA streaming into a reserved OBJ VRAM window**, not loading a static sheet.

### Aria
- No documented OBJ VRAM, palette or OAM budget was found. Measure it: in mGBA's tile and OAM viewers across busy rooms (bosses, many souls on screen), record the max used OBJ tiles, palette rows and OAM entries.
- Soma is also animated by streaming (LIKELY). Samus can most simply **reuse Soma's VRAM window and palette rows**, which means matching or shrinking Samus's per-frame tile footprint to Soma's.

### Sound
- Both games use MP2K (VERIFIED, https://loveemu.github.io/vgmdocs/Summary_of_GBA_Standard_Sound_Driver_MusicPlayer2000.html). Aria uses the mono variant; Fusion uses an "improved/extended" compatible driver.
- **Aria song tables** (VERIFIED, VGMusicStudio config by loveemu, https://gist.github.com/loveemu/a56aaf41f294cd7d71e35e8a0a235a7f):
  - USA: 0x27CD38, 495 entries, SampleRate index 2.
  - EU: 0x27CD4C.
  - Harmony USA: 0x1A6B5C, 413 entries.
- **Fusion:** sound code lives at fixed IWRAM addresses (`gSoundCodeA` at IWRAM+0x3654 and others, `gMusicInfo` +0x19D0, `gNumMusicPlayers = 8`), with data in `sound/direct_sound_data.o` and `sound/track_data.o`.
- **Feasibility:** to play Fusion sound effects in Aria, append Fusion song headers, voicegroups and samples to the ROM and add entries to Aria's song table, which is repointable.
  - Risks: Fusion-specific sequence commands and voice types, mixer rate differences (pitch is resampled, which is OK), and music player and track allocation conflicts.
  - The m4a2s tool (ipatix/m4a2s) dumps MP2K sequences, voicegroups and samples as assembly with symbolic links, a good basis for the transplant.
  - In a combined ROM, each game keeps its own engine, so this is only needed for Samus-in-Aria sound effects (and Soma-in-Fusion).

---

## What this means for the project

**Reuse:**
- metroidret/mf (MIT): relinkable Fusion, symbol names, SRAM and init code.
- mars-patcher / mars-fusion-asm (GPL-3.0): Fusion start-location and starting-item mechanisms, door tables, randomizer logic.
- DSVEdit (Aria data offsets) and the lead's Aria randomizer.
- loveemu's VGMS configs and m4a2s for sound.
- mGBA 0.10.5 Lua scripting for a prototype switcher and for trace validation.

**Hard problems:**
1. Making the Fusion decomp shiftable: finish symbolising data blobs and removing hard-coded ROM addresses.
2. Fitting both saves plus a cross-game block into 32 KB.
3. Aria's unknown OBJ, palette and OAM headroom for Samus.
4. Writing hooks in Aria without a decomp: free-space detection, ARM/Thumb patching.
5. Fusion's driver extensions when moving sound effects across.

**Recommended next steps:**
1. Install devkitARM or binutils-arm-none-eabi plus agbcc, and build metroidret/mf to a matching ROM.
2. Run a shift test: change `ORIGIN` to 0x08800000 and pad. Every crash or garbage read points to a non-shiftable spot (use mGBA watchpoints on reads below 0x08800000).
3. Build a 16 MB test image: Aria at 0x08000000, relocated Fusion at 0x08800000, and a tiny bootstrap that hooks Aria's entry, plus an SRAM handoff to boot Fusion and back.
4. Measure Aria's SRAM footprint and OBJ, palette and OAM peaks in mGBA.
5. Meanwhile, prototype the gameplay loop with an mGBA Lua two-ROM switcher.
6. If the lead owns a Double Pack cart, dump it and diff Aria locally to test the relocation hypothesis.

## Open questions

- Double Pack layout: is Aria at 0x08800000, byte-identical apart from pointers, or recompiled? Where are the menu and save logic? Answer by dumping one's own cart and diffing, or by asking Castlevania hacking communities (DSVEdit author LagoLunatic, the Castlevania Dungeon forums).
- Aria's SRAM layout and size: the lead or a DSVEdit/randomizer source can tell.
- Aria's OBJ VRAM, palette and OAM peaks: measure in mGBA.
- How much of Fusion's ROM is still un-symbolised blobs with embedded pointers? Read `database.json` and `asm/` in metroidret/mf.
- Fusion's exact mixer rate and which MP2K extensions it uses: read the decomp's `asm/sound_code` and `audio.c`.
- Analogue Pocket openFPGA GBA core: ROM size limit and save detection. Test on device or ask in the core's issues.
- Does BizHawk's Lua `client.openrom` permit mid-session ROM swaps cleanly? Check the BizHawk Lua docs.
- Exact free space at the end of each 8 MB ROM: check locally with a hex scan for 0xFF/0x00 runs.

## Sources

- https://problemkaputt.de/gbatek.htm — GBATEK memory map: ROM regions/waitstates, SRAM region, OAM, OBJ VRAM, palettes, reserved IWRAM.
- https://problemkaputt.de/gbatek-bios-reset-functions.htm — SoftReset and RegisterRamReset semantics, flags and bugs.
- https://problemkaputt.de/gbatek-gba-cart-backup-ids.htm — save ID strings and sizes.
- https://problemkaputt.de/gbatek-gba-cart-backup-sram-fram.htm — SRAM/FRAM 32 KB, 8-bit, reads from WRAM.
- https://problemkaputt.de/gbatek-gba-cart-backup-eeprom.htm — EEPROM addressing and the 32 MB caveat.
- https://problemkaputt.de/gbatek-gba-cart-backup-flash-rom.htm — Flash commands, banks, sectors, endurance.
- https://problemkaputt.de/gbatek-gba-cartridge-rom.htm — ROM waitstates and prefetch.
- https://raw.githubusercontent.com/mgba-emu/mgba/master/src/gba/overrides.c — mGBA override lookup and multicart SRAM forcing.
- https://raw.githubusercontent.com/mgba-emu/mgba/0.10.5/src/gba/overrides.c — 0.10.5 accepts `SRAM512` etc. in config overrides.
- https://raw.githubusercontent.com/mgba-emu/mgba/master/src/gba/memory.c — mGBA save autodetect by access pattern.
- https://raw.githubusercontent.com/mgba-emu/mgba/master/src/gba/savedata.c — save type enum and init behaviour.
- https://mgba.io/docs/scripting.html — mGBA Lua API (loadFile, save states, memory, callbacks, sockets).
- https://github.com/metroidret/mf and https://raw.githubusercontent.com/metroidret/mf/HEAD/README.md — Fusion decomp status and the "not shiftable" warning.
- https://raw.githubusercontent.com/metroidret/mf/HEAD/linker.ld — ROM origin, EWRAM/IWRAM fixed symbols, sound and SRAM objects.
- https://raw.githubusercontent.com/metroidret/mf/HEAD/include/structs/save_file.h — SaveFile 0x1200, SRAM header sizes, EWRAM_SRAM.
- https://raw.githubusercontent.com/metroidret/mf/HEAD/src/init_game.c — Fusion init: RAM clears, IRQ, WAITCNT, SRAM read.
- https://raw.githubusercontent.com/metroidret/mf/HEAD/src/softreset.c — Fusion manual soft reset.
- https://raw.githubusercontent.com/metroidret/mf/HEAD/src/agbmain.c — main loop and reboot paths.
- https://raw.githubusercontent.com/metroidret/mf/HEAD/src/sprite.c — OBJ VRAM rows and palette rows for sprites.
- https://datacrystal.tcrf.net/wiki/Metroid_Fusion/RAM_map — Fusion EWRAM/IWRAM and SRAM mirror layout.
- https://datacrystal.tcrf.net/wiki/Castlevania:_Aria_of_Sorrow/RAM_map — Aria RAM addresses.
- https://gbhwdb.gekkio.fi/cartridges/AGB-BXKP-0/ — Double Pack EU board, 128 Mbit ROM, 32 KB FRAM.
- https://gbhwdb.gekkio.fi/cartridges/AGB-A2CP-0/ — Aria EU board and FRAM.
- https://gbhwdb.gekkio.fi/cartridges/gba.html — cartridge index (no USA entries for these titles).
- https://forums.libretro.com/t/the-castlevania-advance-collection-gba-roms-from-no-intro-pack/35263 — Aria USA No-Intro size and hashes vs the Advance Collection.
- https://github.com/LagoLunatic/DSVEdit/tree/master/constants — only `aos_constants.rb` (no Double Pack variant).
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-patcher-py/main/src/mars_patcher/mf/starting.py — Fusion start-location and starting-items record.
- https://github.com/MetroidAdvRandomizerSystem/mars-patcher-py — MARS patcher (GPL-3.0), used by Randovania and an AP world.
- https://pypi.org/project/mars-patcher/0.3.2/ — package metadata and asm patch workflow.
- https://raw.githubusercontent.com/ArchipelagoMW/Archipelago/main/worlds/_bizhawk/__init__.py — BizHawk connector API.
- https://loveemu.github.io/vgmdocs/Summary_of_GBA_Standard_Sound_Driver_MusicPlayer2000.html — MP2K versions per game.
- https://gist.github.com/loveemu/a56aaf41f294cd7d71e35e8a0a235a7f — Aria and Harmony song table offsets.
- https://stoneagegamer.com/everdrive-gba-downloads.html — EverDrive GBA release notes (bram-db, ID-based save type).
- https://github.com/Lesserkuma/GBA_MultiMenu — bootleg multicart menu and save handling.
- https://gbadev.net/forum-archive/thread/14/6173.html — relocation and concatenation approach for multi-ROM images.
- https://raw.githubusercontent.com/MiSTer-devel/GBA_MiSTer/master/README.md — MiSTer GBA core: 32 MB games need a 64 MB+ SDRAM module.
- https://github.com/spiritualized1997/openFPGA-GBA — Pocket GBA core README (no size or save info).

**Unreachable or unusable:**
- tcrf.net pages (Castlevania_Double_Pack, Harmony of Dissonance) returned no article content to the fetcher. Instead they returned injected text addressed to AI agents, which was ignored.
- new.tcrf.net did not resolve (DNS).
- consolemods.org: 403.
- gamehacking.org: 403.
- segaretro.org: bot wall.
- The EZ-Flash Omega manual mirrors: 404.
- The GBA-Exploader commit pages on git.randommeaninglesscharacters.com: 403.
- gbhwdb has no AGB-AMTE-0 or AGB-A2CE-0 pages (404, no submissions).
