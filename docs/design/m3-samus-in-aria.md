# M3 Samus in Aria: Samus as a real hero in the castle (stage 2 of "either hero in either world")

> **Superseded in part by stage 4 (2026-11-11).** Her weapons, her death, her figures on the HUD and the pause screen,
> what she collects, statues and her sounds are now as `m4-samus-weapons.md`, `m4-samus-life.md` and `m4-sound.md`
> describe; her slot height is Soma's (`Y_OFF` 0, `m3-heroes.md` 7.2), and the unit has ten guarded patches. Sections
> 4 and 7 below describe the unit before that. The map of what the unit uses today is `m3-heroes.md` section 6.

The shipping Samus unit (`src/samus`) makes Samus the player inside Aria whenever the kernel's active hero is Samus,
from the first frame of an arrival, a Continue or a restore. It is the test unit `samus-all` (left unchanged under
`src/kernel/testhooks/samus-all`, `port-samus-all.md`) moved into the shipping image behind the kernel's hero byte,
with her own state carried in her record, Soma's state protected in Aria's save, the numbers of decision H4, and its
Fusion patches gated so that an image that also runs Fusion keeps Fusion's own Samus. It is built only with
`build_combined.py --hero-units` (the Makefile targets do not pass it yet: that is the integration stage's call).

Everything here ran in mGBA 0.10.5 with its HLE BIOS through `tools/sram_trace.py` and `tools/test_emu.py`; nothing
ran on hardware.

Read with: `m3-hero-kernel.md` (the kernel contract, section 7), `port-samus-all.md` (the test unit this copies),
`port-hero-records.md` (her record), `port-samus-hud-items.md` (the H4 scales).

## 1. Results in one page

- With Samus the active hero, Aria's player slot runs her update from the first frame in play, at a New, a crossing
  arrival, and after a death's restore. VERIFIED (`samus-in-aria` A, B, D; vanilla and MARS bases).
- A first visit starts her from 99 of 99 energy and nothing else; a later arrival applies her record. VERIFIED
  (`samus-in-aria` A and B: energy 57 and missiles 7 of 10 set before a crossing come back byte for byte in
  gEquipment 0x00-0x0C after the arrival in a different room through the kernel's real hand-over).
- Her record is written at every exit (after Aria's live slot write, before the live mark) and at every statue save
  (before `kernel_save_commit_begin`). VERIFIED (B: the live block holds a valid Samus record with her equipment; C:
  the checkpoint's block names Samus, with her energy at the save).
- Soma's player block in Aria's save is exactly as he was left (decision H2): gold set to 4242 while she played is
  gone after the crossing, and after the statue save and the death the block is as at the start. World state is
  saved and resumed as today (an event flag set while she played survives the crossing). VERIFIED (B, C, D).
- A statue save with her is one kernel commit; a death from a real zombie hit ends in Aria's own death, game over is
  replaced by the kernel's restore, and she is back at the statue with her energy and Soma's block as of the save.
  VERIFIED (C, D; screenshots `build/samus-ship/test/samus-in-aria/C-saved.png`, `D-hit.png`, `D-restored.png`, looked
  at: Samus standing at the glowing statue after the restore).
- The Julius byte 0x02013266 stays 0 throughout. VERIFIED (A, B, D).
- With Soma chosen, the image with the hero units plays exactly as the image without them for 300 frames of the same
  inputs (player block, slot 0 position, Aria's frame counter). VERIFIED (`samus-native-soma`).
- Fusion's own Samus is unchanged by the unit's Fusion patches: 240 + 214 frames of inputs from sector 1 leave
  gSamusData, gEquipment and Fusion's frame counter identical with and without the hero units, on vanilla and MARS.
  VERIFIED (`samus-native-fusion`, `samus-native-fusion-mars`).
- The save chip's write trace is clean in every new scenario. VERIFIED (`samus-in-aria` and `-mars`: ownership OK).
  On the way, this found and fixed a real fault of the test unit: her death pose called Fusion's "stop every sound"
  routine inside her swap, which, with Fusion's sound state absent, **stored into the save chip** (offsets 0x04F9 and
  0x0521). Two more of Fusion's sound wrappers are now gated (section 3).
- Each new check fails under a deliberate breakage (section 8). VERIFIED.
- All earlier emulator checks still pass (section 8.3).

## 2. What the shipping unit does (src/samus)

| File | What |
|---|---|
| `samus.c` | the test unit's code (her update, swap, OAM placement, tile copies, collision bridge, shots), renamed `sm_*`, plus the parts marked "m3:" below |
| `hook.s` | the per-frame draw hook and the gates of six Fusion routines (two sound wrappers as before, two more sound wrappers, two collision routines) |
| `patches.json` | eight guarded patches, section 3 |
| `symbols.txt` | every engine address it names, with its engine; the Fusion lines hold on all three bases (section 6) |

Size: 6096 bytes at 0x09020000 (`samus_unit`, 64 KiB). VERIFIED (build info).

**Who plays (H1, H3).** The create-table selector (the test unit's design: the literal at Aria 0x080149D8 points to a
two-entry table whose entry 0 chooses) now asks `kernel_hero_active()` once per boot of Aria, at the first player
create, and keeps the answer (and her record from `kernel_hero_read`) in the unit's RAM for the rest of the boot.
Every arrival, Continue and restore is a new boot of Aria, whose start-up clears EWRAM, so "once per boot" is "once
per arrival". Soma: the original entry 0 runs (the Aria unit's arrival wrapper), nothing else of the unit runs except
the per-frame draw hook's early return. Samus: slot 0 gets `sm_update`. The Julius byte is never written (H3); I did
not look for a reader of it that would make H3 wrong, and none showed in the checks.

**Her state.** Her first update in play (the room is loaded, Aria's arrival slot load and stat recompute are done):
Soma's player block (0x190 bytes at 0x0201325C) is copied once per boot to the unit's RAM; her buffers are cleared;
`SamusInit` runs in her swap; then her record is applied (`gEquipment` 0x00-0x0C, the three bytes at 0x0300003B,
weaponHighlighted, the ability count; security level and maps are Fusion's world and stay as SamusInit leaves them,
as `fusion_samus_from_record` does), or, with no valid record, the fresh state. **Fresh**, my choice: 99 of 99 energy
and nothing else. SamusInit's own empty equipment has 10 of 10 missiles (measured), which is not how a Fusion game
starts (ASSUMED from the game: missiles come from the first download). On the MARS base a seed may start Samus with
items; inside Aria the unit cannot know them (the seed's start state is Fusion-side data): listed in section 7.

**The visitor hook.** The Aria hook unit cannot link against the hero units (units link only against the kernel), so
the Samus unit registers itself at run time: at her create it writes {0x56495331, `sm_visitor_event`} to EWRAM
0x0203F7F0 (`aria_visitor_hook` in `src/aria/symbols.txt`), which Aria's start-up zeroes at every boot. The Aria unit
calls it, only when that word holds the magic, with:
- 1 (host): put Soma's player block back as it was at her arrival, before an Aria slot write;
- 2 (record): serialize her record from her swap buffer and `kernel_hero_write(ARIA, SAMUS, rec)`.

**While she plays.** Soma's HP word (0x0201327A) stands for her energy in his units: 2 x energy, at most his max HP,
at least 1 while she has energy. Aria's own `DamagePlayer` lowers it against the hurtbox she publishes; the drop,
scaled back (k = 0.5), comes off her energy with Fusion's hurt pose. A hit that takes the word to 0 is a lethal hit in
Aria's own terms (DamagePlayer has already entered Aria's death), and she has 0 energy; at 0 energy her update hands
slot 0 to Soma's own update (vanilla 0x0801B0D8), which runs the death, game over and, through the Aria unit, the
kernel's restore. The HUD therefore shows 2 x her energy as an HP bar (it is Soma's HUD).

**Her shots (H4).** Before the enemy's own hit handler runs (as in the test unit), the enemy's HP is lowered by
Fusion's damage for the projectile type x 17 - 1, never below 1; the handler then takes its own >= 1 and runs the
enemy's death itself. Aria's DEF step is thereby skipped for the scaled part (the study's suggestion for late enemies).
Her shots now hit Aria's enemies by default (the test unit had this off unless asked).

## 3. Hooks, sites and reasons

| Site (vanilla) | Unit | What | Why |
|---|---|---|---|
| Aria 0x0803DB6C (cvaos sub_0803DB6C, the first call of AgbMain's loop body), longjump r3 | samus | draws her OAM into Aria's OAM (returns at once unless slot 0 runs her update) | once a frame in VBlank, right after SoftResetCheck. Moved off SoftResetCheck 0x08000950 (the test unit's site): the test unit `hero-probe` patches that site, and the other hero agent's `soma-visitor` checks build `hero-probe` with `--hero-units`, so the build stopped on the overlap (measured in the full run, section 8.3) |
| Aria 0x080149D8, word | samus | the create-table literal -> the unit's table | the selector (H3); the Julius byte stays 0 |
| Fusion 0x0800270C SoundPlay, 0x08002738 SoundStop | samus | gated: return inside her swap, else the displaced instructions and resume | Fusion's sound state is not in her swap |
| Fusion 0x08002774 (stop every sound), 0x080027A8 (mf audio_wrappers.c 27a8) | samus | gated the same way (new) | measured: her death pose reached 0x08002774 inside her swap and stored into the save chip |
| Fusion 0x0800A4E0 SamusCheckCollisionAtPosition, 0x08068B1C ClipdataProcessForSamus | samus | gated (new): Aria's cells inside her swap, else the displaced instructions and Fusion's own routine | the test unit replaced them unconditionally, which an image running Fusion cannot have |
| `aria_leave` (src/aria/crossing.c) | aria | visitor host before `kernel_save_clear_live`; visitor record after the live slot write, before `kernel_save_mark_live` | contract 7.2, decision H2 |
| `aria_native_save` (statue commit) | aria | visitor record, then visitor host, before `kernel_save_commit_begin` | contract 7.3, H2 |

The gate test is the test unit's: a magic word ("UMAS") at EWRAM 0x0203B0BC that her update sets only between its
swap-in and swap-out, with IME 0. All six Fusion patches are whole-function or exact-length guards; the hashes are the
same on vanilla, mars and mars-demo (`python3 tools/patchspec.py guard fusion ADDR LEN --base B`, all three, and
`patchspec.py check`: ok on every base). Each patch lists `"bases": ["vanilla", "mars"]` (mars-demo is "like" mars).

Without `--hero-units`, `AOF_HERO_UNITS` is 0 and the two Aria call sites compile to nothing.

## 4. What a visitor Samus can and cannot do in the castle, as built

| | |
|---|---|
| Moves | Fusion's own (walk, jump, morph, roll) as in `port-samus-all.md`; 1:1 slopes still float; she stops at the right wall of 03-21 (not investigated) |
| Doors, crossings | Aria's doors and the kernel's crossings; she arrives where the arrival record puts the native hero; Aria's door rooms are tall enough for her standing |
| Combat | her beams and missiles hit any enemy through its +0x80 handler, scaled (s = 3 since 2026-11-13, `m5-samus-castle.md` 7), the weapon's own damage taken from the engine in play (MARS's rules on a MARS base, section 8); only zombies were tried; bosses and multi-part enemies may expect a weapon entity |
| Damage | Aria's DamagePlayer, scaled into her energy (k = 0.5); no suits applied |
| Pickups, experience, gold, souls, level-ups | Aria gives them to Soma's block in RAM, and the block is put back at the next exit or statue save: **all are lost**, while the world bit that says "taken" is kept, so a pickup she takes is gone for good. Left so (H4: switching each off needs its own hook); for the randomizer's logic (H6) |
| Saving | a statue save is a commit; she is not healed by it (Soma's healing is undone with his block). My choice: Fusion's save stations do not heal either (ASSUMED) |
| Dying | Aria's own death, drawn as Soma's death (his frames); then the kernel's restore |
| Pause menu, soft reset | not checked in this stage. The test unit reported that START opens Aria's menu with Soma's pages; the soft reset goes to the kernel's screen through the Aria unit's guard as for Soma (INFERRED, not run with her) |
| Sound | none of Fusion's; Aria's world sounds play |

## 5. Costs per frame

Her update: 57 scanlines standing, 84 while shooting, at most 185 on her first frame (the buffer clears and
SamusInit). VERIFIED (control block +0x08/+0x0A read in a probe run, `build/samus-ship/probe/`). Interrupts are off
for the swap part of that, as in the test unit (40-75 scanlines a frame, 144-161 on the first frame: `port-samus-all.md`,
not re-measured). One `kernel_hero_active` and one `kernel_hero_read` per boot, at her create (not timed); one
`kernel_hero_write` per exit and statue save, inside the fade (not timed; INFERRED a few milliseconds,
`m3-hero-kernel.md`).

RAM: her buffers as the test unit (EWRAM 0x02035800-0x0203DC60, ASSUMED free, unchanged); new: 0x0203F400-0x0203F5FF
(Soma's saved block, her record, state words) and the hook word 0x0203F7F0, inside the kernel front end's area
0x0203F000-0x0203FFFF that only the front end uses while no engine runs and that vanilla Aria never uses
(`m1-aria-track.md` 12; the Aria unit's adventure word 0x0203F7FC is the same case).

## 6. Fusion addresses on the three bases

The unit's Fusion symbols are the test unit's (Samus's routines, the projectile routines, the sound and collision
sites and their resume points and pool words). The six patched sites were checked by guard hash on each base (same
bytes). The Samus and projectile routines it calls were not hashed one by one: INFERRED unchanged on MARS because
`samus-in-aria-mars` and `samus-native-fusion-mars` pass and the test unit's verifier ran it on mars. No `base=` line
was needed.

## 7. Still wrong or missing

1. **Soma's record is not written by Aria, and Aria does not apply it** (contract 7.1 and 7.2 for the native hero).
   The Soma-in-Fusion unit needs Aria to write Soma's record at every exit and statue save while Soma is the hero, and
   Aria should override Soma's block from a valid record at an arrival. Not built here: I kept the native path byte
   for byte as today. The integration stage should add it in `src/aria/crossing.c` (the record format and serializer
   are `port-hero-records.md` / `testhooks/hero-rec`).
2. Fusion's own hook unit does not yet apply Samus's record at a Fusion arrival (`fusion_samus_from_record`), so her
   energy carried out of the castle is not her energy on the station yet. Not my files.
3. Her death is drawn as Soma's.
4. Pickups, experience, gold and souls she collects are lost (section 4).
5. The HUD shows Soma's bars (her energy x 2 as HP, Soma's MP).
6. A single hit bigger than Soma's max HP kills her through Aria's death even if she had energy left (the word is
   capped at his max HP). INFERRED from the code; not run.
7. A death not from an Aria hit (her energy set to 0 any other way) enters Soma's update with HP 0 without Aria's
   death flags; the unit sets them as DamagePlayer does (0x0200042C bit 0x10, sub_08021E50(7), sub_0800C5A8(0)), but
   in the one run of that path (energy written to 0 by the check) Soma then stood at HP 0 in the save room and no
   death followed: **that path does not work**. Not reachable in play as built (only an Aria hit lowers her energy).
   Verifier: step D's zombie hit is in fact the 1-point case (energy 1, the word 2 -> 1, which DamagePlayer does not
   treat as lethal), so D runs her own death path with the hit still pending for Soma's update, and that works;
   repeating DamagePlayer's last step (bit 0 of 0x0200A074) does not make the no-pending-hit case work (both
   measured, section 11).
8. MARS seeds that start Samus with items: a first visit in the castle gives her 99 energy and nothing else.
9. Faults carried from the test unit: 1:1 slopes, 03-21's right wall, slot B never released, her shot tiles overlap
   slots A and E unclaimed, interrupts off 40-75 scanlines a frame, pause shows Soma's pages, she is silent.
10. The pause menu and the soft reset with her as the hero were not run in this stage. (Verifier: both now run in
    `samus-in-aria-edges`, section 11.)

## 8. Checks (`tools/emu_checks/samus_in_aria.py`)

| Check | What | Time (not measured; each finishes well inside the tracer's 58 s limit) |
|---|---|---|
| `samus-in-aria` | the steps A-E of the module docstring on an Aria-only front-end image (hero units, the question, both heroes start at `aria:dance-hall-03-23`, door 1 of 03-23 sent to the 00-00 arrival by `AOF_ARIA_TEST_EXIT_TARGET`): New as Samus fresh; a crossing out and back into a different boundary end with the whole record and Soma's block checked; a statue save; a real zombie death and the restore; the hit scale; ownership | about 15 s |
| `samus-in-aria-mars` | the same on the MARS base | about 15 s |
| `samus-native-soma` | SOMA chosen: Soma's own update, the hook word 0, and 300 frames identical to the image without hero units | about 10 s |
| `samus-native-fusion`, `-mars` | Fusion's own Samus identical with and without the unit's Fusion patches | about 10 s |

The comparisons with "the vanilla game": `samus-native-*` compare the image with the hero units against the same
image without them (which the earlier checks compare with vanilla). The record checks compare the engine's RAM before
an exit with the engine's RAM after the arrival, through the chip, and the chip's block is decoded by the separate
Python model; Soma's block is compared with Aria's own new-game block.

### 8.1 Mutations (`AOF_SAMUS_MUTATE=<name> python3 tools/test_emu.py --out build/samus-ship/mut-<name> <check>`)

The check patches a copy of its built image under its own output folder (no source is touched).

| Mutation | Breaks | Check | Result |
|---|---|---|---|
| `visitor-off` | `sm_visitor_event` returns at once | `samus-in-aria` | FAIL: no Samus record in the live block, she arrives fresh, Soma's gold 4242 kept, checkpoint without her energy |
| `kernel-samus` | `kernel_hero_active` always answers Samus | `samus-native-soma` | FAIL: Samus plays with SOMA chosen; block, position and frame counter differ |
| `gate-open` | the collision gate always takes the Aria path | `samus-native-fusion` | FAIL: gSamusData and Fusion's frame counter differ |

VERIFIED (2026-11-11, `build/samus-ship/mut-*`).

### 8.2 During development

The first version of `samus-in-aria` failed on ownership (section 1: Fusion's stop-every-sound routine storing into
the chip at her death); the gates of section 3 fixed it. That is how the fault was found.

### 8.3 The earlier checks

`python3 tools/test_emu.py --out build/samus-ship/all --jobs 6` (every auto-discovered check, 75 at the time,
including the other hero agent's new `soma-native*` and `soma-visitor*`): 72 PASS, 3 FAIL. The three failures were
`soma-visitor`, `-mars`, `-mars-demo`, which did not build: their image combines `--hero-units` with the test unit
`hero-probe`, which patches Aria 0x08000950, where this unit's draw hook then was. I moved the draw hook to
0x0803DB6C (section 3) and re-ran those three and my five checks on the final source into `build/samus-ship/final`:
all 8 PASS. `make test-unit`: 164 tests OK; `patchspec.py check`: every guard ok on every base. VERIFIED
(2026-11-11). The 72 that passed were not re-run after the move: the move changes only images built with
`--hero-units`, and among those only `soma-visitor*` and mine exist, all re-run.

## 9. Contract for integration

- Build with `--hero-units` to get both hero units; the Samus unit acts only when the kernel's active hero is Samus
  and Aria runs. `make combined` / `make demo` do not pass it yet.
- The Aria unit's visitor hook word (EWRAM 0x0203F7F0, {0x56495331, function}) is the only coupling between
  `src/aria` and `src/samus`; events 1 (host block back) and 2 (record to the kernel). Another visitor unit in Aria
  could use the same word.
- Her record: `port-hero-records.md`, writer byte 0xA0 (Aria).
- Not to be combined with the test units that patch the same sites (samus-all, samus-proto, samus-hero, samus-moves,
  samus-slopes, samus-gfx, samus-dummy: the create-table literal and the Fusion sound and collision routines; xsound
  where it patches Fusion's sound wrappers): the build stops on an overlap. `hero-probe` and `front-probe` (Aria
  0x08000950) can be built with it since the draw hook moved to 0x0803DB6C.
- The Soma unit, if it patches any of Fusion's sound wrappers 0x0800270C-0x080027E7 or the two collision routines,
  overlaps this unit and the build will stop: to be settled between the two units.

## 10. What other documents should now say (not my files)

- `README.md`: Samus can be the hero in the castle with `--hero-units` (`docs/design/m3-samus-in-aria.md`); the fault
  list of samus-all is superseded for the shipping unit by section 7 here.
- `CLAUDE.md`: the emulator check count grows by five (`samus-in-aria`, `-mars`, `samus-native-soma`,
  `samus-native-fusion`, `-mars`).
- `docs/README.md`: index this document.
- `architecture.md`: the hero units section should name the visitor hook word and the EWRAM 0x0203F400-0x0203F5FF
  use.
- `port-samus-all.md`: the test unit's death path also reached Fusion's 0x08002774 inside her swap (a chip store);
  the shipping unit gates it.

## 11. Independent verification (verifier, 2026-11-11)

Everything below ran in mGBA 0.10.5 with its HLE BIOS through `tools/sram_trace.py` and `tools/test_emu.py`, into
`build/samus-ship-verify/`; nothing ran on hardware.

**Re-run of the author's claims.** The eight checks of section 8 pass; each of the three mutations of 8.1 fails as
described (visitor-off: no Samus record, arrives fresh, gold 4242 kept; kernel-samus: Samus plays with SOMA chosen;
gate-open: Fusion's own Samus broken, frame counter 12 against 436). `make test-unit` 164 OK; every guard of
`src/samus/patches.json` is ok on vanilla, mars and mars-demo (`patchspec.py check`, and `patchspec.py guard` per
base by hand). VERIFIED. Screenshots A-D looked at: Samus standing in 03-23, 00-00 and at the save-room statue.

**Disassembly of the built image.** The six Fusion sites and the Aria draw-hook site were read with objdump (Thumb):
each gate re-does exactly the displaced instructions of the plain image (0x0800270C, 0x08002738, 0x08002774,
0x080027A8, 0x0800A4E0, 0x08068B1C), pool words are read from their ROM addresses, the 4-byte literal of each
`ldr r3, [pc]` patch is word aligned, the stack is balanced on both paths of every gate, and the registers the gates
use are free at those entries. VERIFIED (read). The draw hook runs where SoftResetCheck's hook ran before (the next
call of the same loop), so its timing is the test unit's; its VCOUNT was not measured. ASSUMED same as before.

**Fault found and repaired: the Soma unit's switch byte inside her update.** With `--hero-units` both hero units are
in the image. The Soma unit replaces five words of Fusion's Samus function-pointer table and SamusDraw,
TransferSamusGraphics and HudDraw with hooks that run Soma whenever IWRAM 0x03006000 is non-zero. Her Aria update runs
that same Fusion code, and 0x03006000 is outside her swap window; in Aria it is a byte of m4a's PCM mixing buffer
(gSoundInfo 0x030054F0, ident "Smsh" read; buffer from +0x350, 9 x 176 bytes per channel in use; 0x03006000 is
right-channel sample 400). In the runs here that byte was 0 in every sampled frame (Aria's mixer wrote little in
these rooms), so the checks never saw it, but any non-zero sample there hands her update to Soma's code: with the byte
forced to 0x40 before each frame, 60 frames of LEFT moved her to x 840 instead of 576, her sprite was garbled, and
Soma's state was written over Aria's sound buffer (0x03006001.. non-zero). VERIFIED (measured). Repair in
`samus.c` `sm_update`: inside the swap (interrupts off) the byte is saved to VIS8(6), held at 0, and given back
before the swap out. Test switch CTL+0xBB bit4 leaves it out. New check `samus-soma-flag` passes, and fails with
`AOF_SAMUS_MUTATE=soma-flag` (x 840 against 576). VERIFIED.

**States the author did not try** (`tools/emu_checks/samus_edges.py`, check `samus-in-aria-edges`, also `-mars` and
`-mars-demo`; all pass):
- Pause menu (START) and back (B): her update stops under the menu (Aria's menu byte 6) and resumes, energy and
  Soma's block unchanged. Screenshot looked at: Soma's status page (HP 198/320 = her 99 energy x 2).
- A hit (HP word -40) and at once RIGHT held through door 1 and on for 60 frames after the arrival: the live record
  holds her energy after the hit (79), Aria's live slot holds Soma's own HP 320 and gold 0 (not the word and not the
  4242 she picked up), and she arrives as the player with 79 energy. Fails under `visitor-off` (live slot HP 158,
  gold 4242, no record). VERIFIED.
- Statue save, Aria's soft reset (A+B+SELECT, START): the kernel's screen; Continue on FILE 1: Samus at the statue
  with her energy at the save. VERIFIED (screenshot looked at).
- Second session from that chip: FILE 2 New with SOMA plays Soma (his own update, hook word 0, FILE 1's checkpoint
  unchanged); soft reset, FILE 1 Continue: Samus again with her saved energy. VERIFIED.
- Every store of both sessions passes the ownership rules. VERIFIED.
- `samus-in-aria`, `samus-in-aria-edges` and `samus-native-fusion` also pass on the mars-demo base (new names
  `samus-in-aria-mars-demo`, `samus-in-aria-edges-mars-demo`, `samus-native-fusion-mars-demo`). VERIFIED.

**Fault found, not repaired (not this stage's files): her state does not cross from the station into the castle.**
In an image with both hook units, the screen and `--hero-units`, New with SAMUS: Samus in the tube with her energy set
to 77 of 199 walks LEFT into the castle and arrives with 99 of 99 and no missiles: the kernel's block holds no Samus
record (`valid samus False`), because `src/fusion` never calls `kernel_hero_write` for Samus at an exit or a save
(it only writes Soma's record, `src/soma/hero.c`). Back on the station she has 77 of 199 again (Fusion's own slot)
and the castle's change (55) is gone. So "either hero in either world" for Samus fails at every Fusion-to-Aria
crossing today: whichever record the castle last wrote (or none) wins over everything she did on the station.
VERIFIED (run, scratch script; not a check). The Fusion hook unit must write her record at every exit (after its live
slot, before the live mark) and every save station (before kernel_save_commit_begin), and apply it at an arrival.

**Checked and found right:** the death routines the unit calls twice after a lethal Aria hit (sub_08021E50(7) and
sub_0800C5A8(0)) only clear bits and store a constant, so the second call is harmless (cvaos read). The Fusion gate
magic word 0x0203B0BC reads 0xFFFFFFFF while Fusion runs as its own engine (measured once). All 81 discovered
emulator checks passed after the repair (`build/samus-ship-verify/all.log`), including the other agent's soma-visitor
checks. VERIFIED.

**Weak spots in the checks, left as they are:** `samus-in-aria` C records whether Aria's committed slot holds Soma's
block but does not assert it (it is true in every run); D compares only the first 0x1E bytes of the block plus gold.
`samus-in-aria-edges` H covers the live slot directly.
