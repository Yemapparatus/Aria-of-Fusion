# M14 lane S: save rooms and the swap (round R1, 2026-11-21)

The lead's decisions are in `00-lead-directives.md`, the three entries of 2026-11-21. They say:

- a swap happens only in a save room, in either game;
- every save room gets a dialogue, save or swap characters, and the ship's dialogue adds return to the castle;
- the ship is a recharge room;
- save rooms stay usable in the escape and the finale;
- death returns to the most recent save;
- whether a swap is allowed is seed data.

This page:

1. measures what a swap needs in each engine (section 2);
2. chooses how to build it (section 3);
3. records what was built in Aria this round (section 4);
4. designs the Fusion half, the ship and the escape for the next round (section 5);
5. lists the checks and the breakages (section 6), the resources taken (section 7) and the lead's questions (section 8);
6. batch 2 (section 9): the lead's answers, the station swap, the statue kept, the facing;
7. batch 3, lane S2 (section 10): Fusion's prompt with three answers, the ship's prompt, the ship after the Omega and
   its save at the landing;
8. R2 batch 16, lane K (section 11): every full heal heals both heroes, no swap during an elevator ride, a block that
   never reforms in vanilla stays broken.

Everything ran in mGBA 0.10.5 with its HLE BIOS, through `tools/sram_trace.py`. Nothing ran on hardware. Addresses
are vanilla. Claims are tagged **VERIFIED** (measured or read here, with the method named), **INFERRED** or
**ASSUMED**.

## 1. Results in one page

- **The Aria half is built and checked.** At an Aria save statue, UP opens "Save, or swap characters?" with three
  boxes: Save, Swap and Cancel. Every statue is the same object, so every statue does this (INFERRED); 00-36's is the
  one checked.
  - Save is the statue's own save.
  - Cancel is the statue's own no.
  - Swap makes the other hero the one standing there, at the same x, with his or her own figures, in 26 frames from
    the press to the lit room.

  `swap-statue` checks both directions:
  - Soma to Samus, then her death: the restore brings back the save made before the swap.
  - Soma to Samus, then her save: that save records both heroes.
  - Samus to Soma: his record wins over the castle's copy of his block.
  - Samus to Soma, then his death: back to the save before the swap.
  - Samus to Soma, then his save: that save records both heroes.

  VERIFIED on both demo images, vanilla and MARS (section 6).
- **How it works.** The swap is an exit into the same room, through the kernel. It writes the outgoing hero's record
  and the engine's live copy as an exit does, makes the other hero active, and re-enters the engine with its resume
  entry at the spot where the hero stood. Both hero units already build their hero at every start of an engine, so
  the swap reuses exactly the code that builds a hero at an arrival. This is architecture AD-32's option (c), the
  same-room reload, done through the kernel. Section 3 explains why, from what was measured.
- **The swap rule is seed data.** It is one byte of the kernel, read only through `kernel_swap_rule()`: 0 never,
  1 save rooms, the default. `build_combined.py --swap-rule` sets it, and combined.json names its address for the
  patcher. With `never`, the statue is vanilla's. VERIFIED (`swap-statue-never`).
- **A swap commits nothing.** The checkpoint stays the last save, and a death after a swap returns to it. VERIFIED.
- **Not built this round:** Fusion's save station, the ship's three-way dialogue and saving during the escape. They
  are measured and designed in section 5. What forbids saving in Fusion's escape is found: `EventCheckWith_SaveDisabled`
  disables every save pad from the orbit change on (VERIFIED by reading and in the emulator). The Fusion patch sites
  are still to be asked.

## 2. What a swap needs: measured

### 2.1 The two heroes' state, through the kernel's hero record

- **The block holds who is active and one record per hero** (`m3-hero-kernel.md` 2): Samus's 0x30 bytes and Soma's
  0x1B0. Each engine's unit writes the record of the hero in play at every exit and every save, and reads it at
  every arrival. VERIFIED (read: `src/aria/crossing.c` `soma_native_store` / `_apply`, `src/fusion/crossing.c`
  `native_store` / `_apply`, `src/soma/hero.c`, `src/samus/samus.c` VISITOR_RECORD and her create).
- **`kernel_hero_set_active` existed and was never called** in a shipping path. It writes the block's hero-state row
  like any record write. A swap needs nothing more from the kernel's records. VERIFIED (read: `src/kernel/save.c`).
- **The visitor's host state (decision H2).**
  - While Samus is the castle's hero, Soma's player block is host scratch. The Samus unit copies it at her create
    and puts it back before every slot write (VISITOR_HOST).
  - While Soma is the station's hero, Samus's globals are left as at the arrival.
  - So an engine's live copy always holds its native hero as last left, and the visitor's truth is the record.
  VERIFIED (read; `m3-hero-kernel.md` 7.5).
- **The native hero's truth can be newer in his record than in the engine's slot.** Example: Soma's growth, HP and
  MP on the station (`src/soma/hero.c` `soma_hero_store`). That is why each arrival applies the record. A swap to
  the native hero must apply it too. VERIFIED (read). The check shows it fails without (`no-apply`, section 6).

### 2.2 The hero object, OBJ tiles and palettes

Read in `m3-heroes.md` section 6 and the units' code:

- **Aria.** Every player create picks its create through the create table (Samus unit patch 0x080149D8). The
  selector asks `kernel_hero_active()` **once per boot**.
  - Her resources: OBJ slots 10, 11 and 14, tiles 0x340-0x3FF, OBJ palette rows 1, 5, 15, 2, 3 (and 14 while
    something is frozen), Aria's music players 1-7, and IWRAM swap windows.
  - Soma's slots 0-3 are handed back to Aria once per arrival.
  - Room loads reserve OBJ slots only for the hero in play at the load. A create of the other hero in a loaded room
    drew from wrong tiles (AD-32, review M1).
  - VERIFIED (read).
- **Fusion.** Samus is Fusion's globals. Soma is the Soma unit's state at IWRAM 0x03006000 onwards, resolved **once
  per start-up of Fusion** (`soma_resolve`; Fusion's start-up clears that IWRAM).
  - His resources: tiles 0x00-0x6F, 0x80-0xBF and slot 7's tiles while a sign shows, OBJ palette rows 0-2, OAM
    matrices 24-31, Fusion's track groups 2, 3 and 7, and the hooks gated on his switch byte.
  - The note on his damage numbers says it directly: "not restored: fine while every return to Samus is a fresh
    start of Fusion, a swap in place would have to reload them".
  - VERIFIED (read).
- **So an in-place swap inside a running engine would have to:**
  - redo each unit's start-up (its resolve, its OBJ slot claims, its palette rows, its sound set-up, its HUD);
  - release the outgoing hero's tiles, rows, matrices, entities and projectiles;
  - restore what the outgoing hero borrowed from the host.

  None of this exists. Each unit was built on "the hero is fixed for the whole boot". INFERRED from the reads above.

### 2.3 Sounds, the HUD, the pause menu

- Each visitor's sounds, HUD and pause page are set up by its unit at the start of the boot:
  - the castle's Samus: her sound gates and Aria music players, her HUD counts and pause screen tiles;
  - the station's Soma: his HUD, his menu through Fusion's pause, his sounds through track groups 2, 3 and 7.

  The native hero's are the engine's own. VERIFIED (read: `m3-heroes.md` 6, `m4-sound.md`).
- A re-entry gets them all set up by the same code as at an arrival. VERIFIED for the HUD: the HP display shows 99 for
  her and 320 for him after each swap, in the check's screenshots `C-samus.png` and `A-2-saved.png`, which I looked
  at. Sounds were not listened to (the driver has no audio).

### 2.4 What each kind of save room does now

| Room | What it does (vanilla, and in our images before this round) | Source |
|---|---|---|
| **Aria's save statue** (special object 0x1C, `Object1CUpdate` 0x0805474C) | State 0: UP inside its box. It heals Soma (Samus is healed at the save, VISITOR_STATUE), takes the hold and calls `sub_08054280`, the prompt: "Save the game?", Yes, No, BG palette rows 13-14 loaded. State 1: its box child, the Yes and No boxes as OBJ in row 14. State 2: A on Yes saves (`sub_08012688` the spot, `sub_080135C0` the summary, `SaveData_SaveSlotToSram`, which hook A5 makes a kernel commit). B or No gives sound 0xF0 and state 3 closes. **After a save the statue goes to state 99 and retires** until the room is entered again. | cvaos asm `code_08050A3C.s`, VERIFIED by disassembling the vanilla ROM; the retirement measured with `tools/spikes/swap/statue_retire.py` (after the save the statue's entity is gone and six UP presses open nothing; out of the room and back, it is there and opens the dialogue) |
| **Fusion's save station** (PSPRITE_SAVE_PAD and its platform, mf `sprites_AI/save_pad.c`) | The platform sinks under her, locks her on the pad (SPOSE_ON_SAVE_PAD), and spawns the message banner type 0xC: "Save?" with a Yes/No cursor sprite at x 54 and 150. Yes: SPOSE_SAVING, the save (Sram_QuickSave, hook F4 makes it a kernel commit), banner 0xD "saved". No: she is released. **No refill.** | mf source, read, VERIFIED |
| **Fusion's ship** (PSPRITE_GUNSHIP, Main Deck room 0, mf `gunship.c`) | Under the ship: lock, pull up, **refill** energy, missiles and power bombs, then banner 0xC "Save?". Yes saves, then release. In the Samus playtest mode (group `samus-mode`) the refill step is replaced by the boarding and departure to the castle (`fusion-mode-gunship-refill`, 0x0801FE78). | mf source, read; `m7-samus-mode.md` 7, VERIFIED |
| **Save rooms at the escape** (Fusion) | Every one of the 34 save rooms (vanilla and MARS) holds its save pad in its default sprite list and has no event lists, so the pads are loaded at every event. **The gate is `EventCheckWith_SaveDisabled` (0x08060DC8, 48 B), which `SavePadInit` asks.** When it answers yes, the pad is drawn disabled and spawns no platform, so nothing takes the hero. It answers yes at the cooling unit's meltdown (events NAVIGATION_ROOM_LEAVING_ARC, WIDE_BEAM_ABILITY_RECOVERED), through the power outage (POWER_OUTAGE to SPACE_JUMP_ABILITY_RECOVERED), and **from the orbit change (event 103) on**. Measured: in 1/1 at event 103 Samus stands on the pad, it does not take her, no banner spawns, and A saves nothing (save count 0). With the event unchanged the same walk saves (save count 1). | The rooms: `tools/spikes/swap/save_rooms.py`, which reads the room tables from the ROMs, VERIFIED. The gate: mf `save_pad.c`, `event_checks.c`, read; `tools/spikes/swap/escape_save.py` on the demo image, VERIFIED (screenshot `build/swap/spike/escape-save/E103.png`, looked at) |

## 3. How the swap is built, and why

**Chosen: a re-entry in place through the kernel** (AD-32 (c)). The steps:

1. The hero's spot is recorded as the statue's own save records it.
2. The outgoing hero's record and the engine's live copy are written as an exit writes them.
3. `kernel_hero_set_active(other)`.
4. `kernel_handover(KERNEL_ARRIVAL(engine, KERNEL_LOCAL_RESUME))`.

The engine starts as at a resume. It loads the live copy at that spot, and the incoming hero is built by the arrival
code.

Why, from section 2:

- **Both hero units are built around "once per boot".** Each start-up already reads the active hero and builds that
  hero with every resource right: tiles, palettes, sounds, HUD, records. A re-entry gets all of that by construction.
  An in-place swap would need a teardown and a second start-up in every unit, which is the riskiest code of the
  project (2.2), for a feature that happens only in a save room.
- **Save rooms are quiet.** No enemy, no boss, no scene runs in one. AD-32's objection to the reload (it respawns
  enemies, so not mid-boss) does not apply. ASSUMED for every save room, VERIFIED for 00-36.
- **It is one body.** At no time are two heroes in the world. The engine change is the same invisible plumbing as a
  crossing. The player sees the picture darken over 16 frames, then about 9 black frames, then the other hero
  standing where the first stood. VERIFIED (26-27 frames from the A press to the lit room, every swap of
  `swap-statue`).
- **It costs one kernel API call that already existed** and an entry kind that already existed (Aria's resume,
  `m5-samus-castle.md` 39). No new chip row, no kernel RAM.

**Against it:**

- It is a fade, not a transformation on screen. 4.3's design had a 20-frame swirl with the hero visible. That is the
  lead's question 1 (section 8).
- **The incoming hero always faces right**, the resume's own facing, whichever way the outgoing hero faced. VERIFIED
  (`tools/spikes/swap/facing.py`: four swaps, outgoing left, left, right, right; incoming right every time, at the
  same x). Carrying the facing over needs a byte that survives the re-entry: the kernel block's reserved bytes, or a
  second resume entry id. Both are kernel changes, left for the lead's question 1.
- In Fusion, a resume entry does not exist yet. It is the Fusion half's first piece (5.1).

## 4. Built in Aria (round R1)

Files: `src/aria/swap.c` (the dialogue), `src/aria/swap_hooks.s` (the three entries), `src/aria/crossing.c`
(`aria_swap_leave`; the resume applies Soma's record), `src/kernel/swap.c` (the rule), `tools/build_combined.py`
(`--swap-rule`).

- **The dialogue.**
  - **How it opens.** The statue's prompt (`sub_08054280`) is replaced while the rule allows a swap and the boot is
    the kernel's adventure. It loads the same palette rows as the statue's prompt.
  - **How it is drawn.** The question "Save, or swap characters?" (138 px in Aria's font) sits in a 20-cell box over
    three 6-cell boxes: Save, Swap and Cancel. They are drawn as the Samus playtest mode's question is drawn
    (`m7-samus-mode.md` 8.2): Aria's own text engine writes into the statue's glyph area 0x06005000, and BG0 cells
    use palette row 14 (red) for the highlighted option and row 13 (dark) for the others. The text engine's state is
    put back afterwards.
  - **The statue's boxes stay hidden** while ours is up: its state 1 is skipped.
  - **Keys.** LEFT and RIGHT move with sound 0xF1, A answers, B is Cancel. The cursor starts on Save, where the
    statue's own starts (on Yes), so UP then A saves exactly as before. VERIFIED: `heroes`, `heroes-mars` and every
    other check that saves at a statue in an image with the hero units pass unchanged.
  - **Save** enters the statue's own yes path (0x08054A0E): the summary, the save, its commit, "saved".
  - **Cancel** enters its own no path (0x08054AD8).
  - Screenshot: `build/swap/t2/swap-statue/A-1-dialogue.png`, looked at.
- **The swap** (`aria_swap_leave`, after the 16-frame darkening). The steps, in order:
  1. `sub_08012688` and `sub_080135C0`: the spot and the summary, as the statue's save records them.
  2. VISITOR_STATUE: a leaving Samus is healed as the statue heals whoever uses it (Reading).
  3. VISITOR_HOST: Soma's block is put back.
  4. Aria's live copy is written, past hook A5, so nothing is committed.
  5. The outgoing hero's record.
  6. `kernel_save_mark_live`.
  7. `kernel_hero_set_active(other)`.
  8. The hand-over with `KERNEL_LOCAL_RESUME`.

  If the live copy cannot be written, the swap is not made and the last save is restored, as after a death.
  Measured: the incoming hero stands at exactly the outgoing hero's x (117 in 00-36, every swap of both directions).
- **The resume applies Soma's record.** `aria_resume_suspend` sets the stage byte to `ARRIVAL_MARK` with local 0, so
  `aria_player_init` applies his record as at an arrival, but no facing. After SLEEP this changes nothing, because
  SLEEP wrote his record from the same block. Without it, a swap to Soma gives him the castle slot's block instead of
  his record: the `no-apply` breakage fails the check at F with HP 1 instead of 55.
- **The rule.**
  - `kernel_swap_rule_byte` holds the value and `kernel_swap_rule()` reads it volatile, so the image's byte is what
    counts. (Since round R2, lane P, the byte is the seed region's header byte `AOF_SEED_HEADER_SWAP_RULE`,
    0x097E0009, and `kernel_swap_rule_byte` is gone: `m14-patcher.md` 2.)
  - combined.json `"swap_rule": {"rule", "value", "address"}`.
  - The images built with the hero units default to save-rooms, so both demos and the Samus playtest mode now have
    the dialogue.
  - The patcher of R2 may move the byte into its seed tables by changing `src/kernel/swap.c` alone.

## 5. Designed for the next round: Fusion, the ship, the escape (batch 2 built part of it: section 9)

### 5.1 Fusion's resume entry (no patch site)

`fusion_arrive` takes `KERNEL_LOCAL_RESUME` today only as "unknown", which sends a front-end image to the kernel's
screen. VERIFIED (read). The design is a branch beside `fusion_continue` that loads the **live** copy the way
`fusion_continue` loads the committed one: `fusion_load_live`, `Sram_CheckLoadSaveFile`, `gIsLoadingFile` = 1, and
no door placement. The room load then keeps the saved room and position, and a save pad takes her in its "loading a
save" pose. Then the native record is applied (`native_apply`, Samus's kit from her record, as an arrival does).
Soma resolves himself at the start-up as always. INFERRED from `fusion_continue` and `fusion_resume_place`. To
build and check.

### 5.2 The station's dialogue

Fusion's own question is the message banner type 0xC: an OBJ banner whose text `TextDrawMessageBanner` draws into
the banner's graphics slot, and a Yes/No cursor sprite (SSPRITE_SAVE_YES_NO_CURSOR) at x 54 and 150. The save
platform reads the answer from the banner's work2. VERIFIED (read: mf `message_banner.c`, `save_pad.c`). Two ways:

- **(a) One banner with three answers: Save, Swap, Cancel.** It matches Aria's dialogue. It needs our text in the
  banner (a hook on `TextDrawMessageBanner` for type 0xC, or on the text lookup) and a third cursor position (a hook
  in `SaveYesNoCursor`). The Soma unit already draws its own text in Fusion's banner on the MARS bases
  (`soma-pk-banner`, `soma-pk-message`), so the mechanism is known there.
- **(b) Fusion's own Yes/No, asked twice.** "Save?", then on No, "Swap characters?". It needs only the text of the
  second banner. It looks exactly like Fusion, but it is two questions, not one dialogue.

Recommended: (a), so that both worlds offer the same three answers. The lead's question 3.

Candidate sites for (a), from mf's source (addresses from its `@brief` lines, to be confirmed by disassembly and
guarded per base before they are asked for):

- `TextDrawMessageBanner` (0x080797D0): stages 4 and 5 take the text from `sMessageTextPointers[language][21 + id]`.
  Our text for id 0xC goes there, in Fusion's character codes (the Soma unit's `pickups.c` `fcode` already converts
  ASCII to them). MARS's `RenderMessage` (MARS address 0x08079654, `TextDrawLocationTextCharacters`) is already the
  Soma unit's site `soma-pk-message`, so the hook must be in the caller.
- `SaveYesNoCursor`: a third x for the cursor and LEFT/RIGHT over three places.
- `SavePlatformSpawnSavePrompt` (0x0801F628) and `GunshipSavePrompt` (0x0801FEC0): the answer read from the banner's
  work2, with a third value for Swap (and Castle on the ship).
- `GunshipRefill` (0x0801FE78): already the Samus playtest mode's site `fusion-mode-gunship-refill`. The ship's design
  (5.3) changes what that hook does, so no new site is needed there.
- `EventCheckWith_SaveDisabled` (0x08060DC8, 48 B, the same bytes on the three bases): the escape (5.4).

The swap then darkens the picture (Fusion's own `ColorFadingStart(COLOR_FADING_BLACK)`, as `fusion_leave` does). It
writes the live copy and the records in `fusion_store_live`'s order, calls `kernel_hero_set_active`, and hands over
with `KERNEL_LOCAL_RESUME`. RAM: Fusion IWRAM 0x03006FDC-0x03006FDF is confirmed for this (coordinating session,
R1). The patch sites are to be asked after the cursor and text hooks are measured.

### 5.3 The ship: a recharge room with save, swap characters, or return to the castle

- **The recharge is vanilla's.** `GunshipRefill` fills energy, missiles and power bombs, then asks "Save?". VERIFIED
  (read).
- **The dialogue replaces the question.** It is the station's dialogue (5.2) with a third answer, "Castle", which
  runs the existing departure of the Samus playtest mode: `fusion_mode_board`, the ending's ship leaving, and the
  hand-over to the castle's start. Its patch `fusion-mode-gunship-refill` sits at 0x0801FE78, the refill's own
  entry, so the refill is skipped there today.
- **Rebuilt for the randomizer:** refill first, then the dialogue. Then Save is the ship's own save path (pose 0x3B,
  "saved"), Swap is 5.2's swap, and Castle is the departure.
- **What the return path needs.** The randomizer image is not the playtest mode, so the departure, the return
  arrival and Arikado's "Return to the station?" must leave group `samus-mode` (or the randomizer images must carry
  it). That is integration work for lane I.
- **After the destruct sequence** the ship flies to the room before Julius instead (`m14-randomizer.md` 6, R2's goal
  work). The dialogue's third answer then leads there.

### 5.4 Saving and swapping during the escape and the finale

- **Fusion.** The gate is `EventCheckWith_SaveDisabled` (2.4, VERIFIED): from the orbit change on, every save pad is
  disabled. The design is one guarded patch over that function (0x08060DC8). With the seed's option on, it answers
  no from event 103 on, and its other cases stay as they are.
  - **Reading:** the lead named the escape and the finale, not the cooling unit's meltdown or the power outage, so
    those stay as vanilla.
  - The function's 48 bytes are the same on vanilla, mars and mars-demo (the three guards compared with
    `patchspec.py guard`, VERIFIED). Whether MARS asks its own event code (CheckEvent) about saving anywhere else was
    not read.
  - The swap during the escape is the same swap. The escape timer is Fusion state (`gEscapeStatus`, the timer's
    digits and its particle). Whether a resume or a Continue brings a running timer back is the next measurement.
    Fusion never had a save in the escape before, so its save file may not hold the timer (ASSUMED: it does not; then
    the timer must be carried, or the escape restarted, which is the lead's question 7).
- **Aria's finale.** The statues after Julius and the Chaotic Realm's three are ordinary statues. The dialogue is
  there whenever the rule allows (ASSUMED; those rooms were not visited). Nothing in this round forbids them.

## 6. Checks and breakages

`swap-statue` runs on exactly the `make demo` image (variant heroes-demo; image_sha1 in the summary). It is one
tracer session on a blank chip of about 5,000 frames, which takes about 20 s:

- A: New as Soma, his walk to 00-36's statue. The dialogue is ours: our phase, our question cell, the statue's box
  child hidden, the cursor on Save. B cancels with no chip store and the hold lifted. Save makes save 1.
- C: Soma to Samus, x unchanged. The live block names Samus with Soma's record at the poked 55; the checkpoint is
  unchanged.
- D: her death. Save 1 comes back: Soma, HP 320, active Soma.
- E: Soma to Samus, then her save. Save 2 records Samus with 150 of 150 and Soma with 55.
- F: Samus to Soma with the castle's copy of his HP poked to 1. He has 55 from his record, x unchanged, and save 2
  is unchanged.
- G: his death. Save 2 comes back: Samus with 150.
- H: Samus to Soma, then his save. Save 3 records Soma with his filled HP and Samus with 150.

Every frame of the session is judged (no front end of either game shown), every swap, death and New is judged as a
crossing (black only, within 60 frames), and every chip store must be owned. PASS (`build/swap/t3`). VERIFIED.

`swap-statue-mars`: the same session on the MARS demo image (`make demo-mars`, variant heroes-demo-mars-demo). PASS
(`build/swap/mars`). VERIFIED.

`swap-statue-never`: the same image built with `--swap-rule never`. The statue's own prompt opens (its question
cell, its boxes shown, our phase 0) and saves. PASS. VERIFIED.

Breakages (`AOF_SWAP_MUTATE=NAME python3 tools/test_emu.py --out build/swap/mut-NAME swap-statue`), each run, each
FAIL. VERIFIED:

| Breakage | What it breaks | Fails |
|---|---|---|
| `no-dialogue` (`ARIA_MUT_SWAP_NO_DIALOGUE`) | the statue's own prompt always | A (no dialogue), and every later step |
| `same-hero` (`ARIA_MUT_SWAP_SAME_HERO`) | the swap re-enters with the same hero | C (Soma still there), E, F, G, H |
| `commits` (`ARIA_MUT_SWAP_COMMITS`) | the swap also saves | C (the checkpoint changed, save count 2), D (the death returns to the swap), E-H (the save counts) |
| `no-apply` (`ARIA_MUT_SWAP_NO_APPLY`) | the resume does not apply Soma's record | F only (HP 1 instead of 55) |

**The suite.** `make test JOBS=6` at b6411ae (the code of this page): 271 unit tests OK, 372 emulator checks PASS (the
370 earlier ones, `swap-statue` and `swap-statue-never`). `swap-statue-mars` was added afterwards and passes with the
other two in `build/swap/final`. So every earlier check that saves at a statue in an image with the hero units
(`heroes`, `heroes-mars` and the others) passes with the dialogue in place. VERIFIED.

Not covered:

- the bare `mars` base (the statue's code is Aria's and the same on every Fusion base: INFERRED);
- FILE 2;
- facing (measured by the spike `facing.py`, not judged: always right);
- any statue but 00-36's;
- a power cut during the swap's writes (the live copy and the block use the same journalled routines as an exit:
  INFERRED, not replayed).

## 7. Resources taken (granted by the coordinating session, R1-ram.md)

| What | Where | Note |
|---|---|---|
| Patch site, Aria | 0x08054280 longjump, 8 B (guard 12) | `swap-statue-prompt`, define AOF_HERO_UNITS |
| Patch site, Aria | 0x0805477C word | `swap-statue-case1` (Object1CUpdate's jump table, entry 1) |
| Patch site, Aria | 0x08054780 word | `swap-statue-case2` (entry 2) |
| Aria EWRAM | 0x0203F2E8-0x0203F2EF | `aria_swap_state` |
| VRAM while the dialogue is up | BG0 glyph tiles 0x06005000-0x060067FF, BG0 cells of rows 5-6 and 8-9 | the statue's own area; zeroed when it closes |
| ROM data | `kernel_swap_rule_byte` (kernel unit); since R2 the seed region's header byte 0x097E0009 (`m14-patcher.md` 2) | the seed's swap rule |
| Fusion IWRAM (confirmed, not used yet) | 0x03006FDC-0x03006FDF | the station's dialogue, next round |

No OBJ tile, no OBJ palette row, no save-chip row and no kernel RAM is taken.

## 8. Questions for the lead (answered 2026-11-21: section 9.1)

1. **The look of a swap.** The picture darkens over about a quarter second, stays black for about 9 frames, and the
   other hero stands in the same place: about 0.45 s in all. Is a fade fine, or should the change be seen on screen
   (the hero changing in place, architecture 4.3)? An on-screen change is much more work in both engines (2.2).
   As built, the incoming hero always faces right. Keeping the outgoing hero's facing is a small kernel addition:
   should it be made?
2. **Save, then swap.** Aria's statue retires after a save, as vanilla's does, so to swap after saving the player
   leaves the room and comes back. Keep that, or keep the statue usable after a save?
3. **Fusion's dialogue.** One banner with three answers (Save, Swap, Cancel; on the ship Save, Swap, Castle), as
   Aria's, or Fusion's own Yes/No asked twice ("Save?", then "Swap characters?")? Recommended: the three answers.
4. **The wording.** "Save, or swap characters?" with Save, Swap and Cancel. Is that right?
5. **Swapping to a hero not met yet.** New as Samus gives a level-1 Soma at the first statue, and New as Soma a
   99-energy Samus at the first station. Allow it from the start (as built), or only once the other hero has been
   met, for example when the other world has been entered?
6. **The statue's healing.** A hero who swaps out at a statue is healed as by a save (Soma is healed by touching it in
   vanilla). The incoming hero is not, and UP again heals him or her. Is that right?
7. **A save during Fusion's escape.** Fusion's own save file may not hold the escape's timer: a Continue or a death
   would then bring the escape back without its countdown. Should the timer restart at its full time after a death or
   a Continue during the escape, or continue from where it was? (To be measured before building; 5.4.) Saving stays
   off during the cooling unit's meltdown and the power outage, as in vanilla (Reading).

## 9. Batch 2 (2026-11-22): the lead's answers, the station swap, and what changed in Aria

### 9.1 The lead's answers (`00-lead-directives.md`, 2026-11-21, relayed by the coordinating session)

1. "Fade is fine, keep the facing": the outgoing hero's facing is carried across the swap (9.3).
2. "Keep swap available": the statue keeps offering the dialogue after a save; saving again may stay as vanilla (9.3).
3. "One prompt with 3 answers" at Fusion's save stations and at the ship (Save / Swap / Cancel; at the ship Save /
   Swap / Return to castle): designed in 9.5, not built; its sites are asked.
4. The wording stands.
5. A swap before the other hero has been met: allowed, as built.
6. "Heal whoever stands there": at a statue the incoming hero is healed too (9.3); Fusion's stations still do not heal.
7. Option B: **no save and no swap from the destruct sequence (event 103) until the Omega is defeated**, at every
   station and at the gunship. That is Fusion's own rule (`EventCheckWith_SaveDisabled`, 2.4), so the escape gate of
   5.4 is **not built** and its grant is released. **MARS's countdown starts in the Omega room** (the lead), and that
   is kept: no timer behaviour is built. (My reading of vanilla's code, that the countdown starts at the Operations
   Room through banner 11's pop-up and `EscapeStart`, was not measured; the lead's statement is about MARS, and the
   question no longer needs it.) New: **boarding the gunship after the Omega offers a swap and commits a save**, whose
   position is the arrival the departure leads to, so that a death in the castle finale returns there (9.5).
   The castle's save rooms, the Chaotic Realm's included, stay on throughout.

### 9.2 Fusion: the station swap (built)

- **The answer.** Site `swap-station-answer` (0x0801F68C, granted): SavePlatformSpawnSavePrompt's read of the closed
  "Save?" banner goes through `fusion_station_answer` (src/fusion/swap.c): Save (the vanilla yes path, 0x0801F694),
  Cancel (the no path, 0x0801F6C0) or Swap. Fusion's own banner saves on Yes before the platform reads the answer
  (SaveYesNoCursor calls Sram_QuickSave on A), so Swap is a No whose answer is Swap. Until the three-answer prompt
  is built, the Swap answer is reached only in test images (`FUSION_TEST_STATION_ANSWER`: the check writes it).
- **The swap.** Fusion's own exit path: `fusion_xing_exit` = the resume entry, the black fade (`ColorFadingStart`),
  InGameHandler's case 0, `fusion_leave`, which now sets the other hero active after `fusion_store_live` when the
  target is the resume entry (no crossing ever is). Nothing is committed.
- **The resume entry** (`fusion_resume_swap`, src/fusion/crossing.c): the live copy loaded as `fusion_continue` loads
  the committed one (`fusion_load_live`, `Sram_CheckLoadSaveFile`, so the room load keeps the saved position: the
  incoming hero stands on the pad in Fusion's loading pose), then Samus's record (`native_apply`; SamusInit leaves a
  loaded file's equipment alone, mf samus.c). Soma resolves himself at the start-up as always.
- **Measured** (`swap-station`, `swap-station-mars`; VERIFIED): Samus to Soma and Soma to Samus on 1/1's pad, the same
  x (608), entry 0x7FFD, black 21-22 frames, 34-35 frames from the A press to the lit room; her death and his death
  each return to the last save before the swap; her record wins over Fusion's slot (her missiles in the slot changed,
  the Soma unit kept from rewriting her record: she has her record's figure); the next save names the hero who made
  it and keeps the other's record. Facing: Fusion's saved state keeps the hero's direction; a hero on a pad faces the
  screen, so Fusion needs no facing entry (INFERRED from the saved gSamusData, not judged).
- **Known gap (not lane S's rule):** a Soma who has never been in the castle has no record (the Soma unit cannot build
  an Aria player block on the station: m3-soma-in-fusion.md 4), so a station save names him as the hero but keeps no
  figure of his; his record appears at his first castle exit or save. A swap to him before he has met the castle
  (allowed, answer 5) makes this reachable early.

### 9.3 Aria: the statue kept, the facing, the incoming hero healed (built)

- **Kept after a save.** Site `swap-statue-case99` (0x08054904, Object1CUpdate's entry 99, granted): with the swap rule
  on, `aria_swap_keep` does vanilla case 99's steps without +0x59 bit 3 and puts the statue back to state 0: UP opens
  the dialogue again (and Save saves again). VERIFIED (`swap-statue` C and F: the dialogue right after a save).
  (The playtest batch after R2, lane PA: the kept statue is now reset as its create leaves it, and the dialogue leaves
  the statue's own text window, so a second save and the room's tiles are right: `m15-playtest-castle.md` 1.)
- **The facing.** A new kernel entry id, `KERNEL_LOCAL_RESUME_LEFT` (0x7FFC; layout.json front_end.local_resume_left;
  token.s, handover.s and build_combined.py accept it): as `KERNEL_LOCAL_RESUME`, the incoming hero facing left. The
  Aria swap hands over to it when the outgoing hero faces left (Soma: slot 0 +0x58 bit 6; Samus: her gSamusData
  direction in the Samus unit's buffer); the resume parks the flag in `aria_swap_state` +4 and `aria_player_init` sets
  slot 0's facing at the create, which Samus's create takes as well. No RAM, no chip byte. VERIFIED (`swap-statue` C:
  Soma facing left to Samus facing left; H: Samus facing left to Soma facing left).
- **The incoming hero healed** (`swap_heal`, crossing.c): before the re-entry the incoming hero's record is healed
  (Soma: HP and MP to their maxima; Samus: energy, missiles and power bombs to their maxima, as `sm_life_statue`), and
  the re-entry applies it. A record that is not valid is left alone (a fresh hero is full). VERIFIED (`swap-statue`
  F: his record 55, the castle's copy of his block 1, after the swap 320, his maximum).

### 9.4 MARS: her record on a fresh arrival (lane I's finding, fixed)

New as Soma, a statue swap to Samus, then her first crossing onto the station: Fusion's first room of the adventure,
a fresh MARS arrival (MARS's start-location step, `fusion_mars_exit_pos`), took her record only in one-pool images
(lane F). Reproduced on the old code: the station's Samus had the seed's new-game kit (99 of 99, missiles 10 of 10)
instead of her record's (maximum 150, missiles 20 of 25). Fixed: her record is applied on every fresh MARS arrival
when Samus is the hero. VERIFIED (`swap-first-station-mars`; its breakage `no-first-apply`, the old code, fails it).

A first version applied it unconditionally there (as the one-pool images do). Then even Soma's arrival paid a kernel
read inside the room load, and his elevator ride in `soma-panel-mars-demo` came one frame later than Samus's (276 and
275 frames), which that check compares frame by frame: it failed in the full suite. So whether Samus is the hero is
asked once in `fusion_arrive`, during the start-up (IWRAM 0x03006FDF, lane S's), and the room load reads the record
only for her. Then `soma-panel-mars-demo` and `swap-first-station-mars` both pass (VERIFIED). The start-up question
is part of the native record, so `AOF_NO_NATIVE_RECORD` (the native checks' images) compiles it out; without that the
four native MARS checks' frames moved (they failed in the suite at b7c6a4a and pass at 55fe78e). The one-pool images keep
lane F's unconditional call. SHA-1: `make samus-mode` b2925e7d..., `make demo-mars` 5193be2f... (without the fix:
9a042799... and 7e586c37...).

### 9.5 Designed, not built: the three-answer prompt and the ship (built by lane S2: section 10, which wins where they differ)

- **The prompt** (answer 3), sites asked: `TextDrawMessageBanner`'s entry (0x080797D0): for message 0xC at stages 4
  and 5, while the prompt is on, our two lines through Fusion's own `TextDrawLocationTextCharacters` (Fusion's codes:
  the x tags 0x80nn and 0x83nn as message 0xC uses them, 0xFE00 a line's end, 0xFF00 the end, 0x041F its question
  mark; letters as the Soma unit's `fcode`); `SaveYesNoCursor`'s entry (0x0802ACEC): in its answering pose, a cursor
  over three places (the text x - 10, as vanilla's 54 and 150 for Yes at 64 and No at 160), Save as vanilla's Yes
  (Sram_QuickSave), Swap and the third answer as the banner's work2 2 and 3; `fusion_station_answer` then maps 2 to
  Swap. One function (`station_question`) changes; the swap does not.
- **The ship**, site asked: `GunshipSavePrompt` (0x0801FEC0) reads the same banner: 1 save, 2 swap, 3 the departure
  (the Samus playtest mode's code, `fusion_mode_board`). Before the destruct sequence the ship refills (vanilla's
  GunshipRefill; the mode's hook at 0x0801FE78 moves the departure to the third answer) and asks. After the Omega
  (event 0x6C on): the boarding commits a save and offers the swap, then departs. The commit's position must be the
  castle arrival the departure leads to (a commit made in Fusion would Continue onto the ship, which the finale
  closes), so the design is an arrival-record field `commit` (crossings/aria.json), which `aria_arrive` acts on with a
  statue-like commit after the arrival is set up: data only, asked of the coordinating session.

### 9.6 Checks and breakages added in batch 2 (each breakage run, each FAIL; VERIFIED)

| Check | Breakage | Fails at |
|---|---|---|
| `swap-statue` (extended), `swap-statue-mars` | `retire` (ARIA_MUT_SWAP_RETIRE) | C: no dialogue after the save |
| | `no-heal` (ARIA_MUT_SWAP_NO_HEAL) | F: HP 55, not 320 |
| | `no-facing` (ARIA_MUT_SWAP_NO_FACING) | C and H: the incoming hero faces right |
| `swap-station`, `swap-station-mars` | `same-hero` (FUSION_MUT_SWAP_SAME_HERO) | B onwards |
| | `no-apply` (FUSION_MUT_SWAP_NO_APPLY) | E: the slot's missiles, not her record's |
| `swap-first-station-mars` | `no-first-apply` (FUSION_MUT_MARS_FIRST_NO_APPLY) | her first arrival: the seed's new-game kit |

Resources added in batch 2 (granted, R1-ram.md): Fusion site 0x0801F68C; Aria site 0x08054904; the kernel entry id
0x7FFC (no RAM); Fusion IWRAM 0x03006FDC-0x03006FDF now used (+0 a swap's fade, +1 the test answer, +2 swaps begun).
The escape gate's site (0x08060DC8) is released.

## 10. Batch 3 (lane S2, 2026-11-22): the prompt with three answers, the ship, and the ship after the Omega

Files: `src/fusion/swap.c`, `swap_hooks.s`, `crossing.c`, `hooks.s`, `patches.json`, `symbols.txt`; `src/aria/swap.c`,
`crossing.c`, `doppel.s`; `crossings/aria.json`, `layout.json` (`ship`), `tools/build_combined.py` (`--ship-depart`),
`tools/crossings.py` (field defaults; no link to an arrival that commits). Checks `swap-station` (rewritten),
`ship-prompt`, `ship-landing` (`tools/emu_checks/ship_swap.py`). Spikes `tools/spikes/swap/prompt_look.py`,
`ship_probe.py`, `landing_probe.py`.

### 10.1 Fusion's save station: "Save, or swap characters?" (the lead, answer 3: "One prompt with 3 answers")

- **What the player sees.** Fusion's own banner, two lines: "Save, or swap characters?" over "Save", "Swap" and
  "Cancel", with Fusion's own cursor. LEFT and RIGHT move it (Fusion's sound 0x1FA, no wrap, as Fusion's Yes/No), A
  answers (0x1FB), B is Cancel. The cursor starts on Save, where Fusion's starts (Yes), so A saves as before: every
  check that saves at a station passes unchanged (VERIFIED, the suite, 10.5). Screenshot `build/test/swap-station/
  P-prompt.png`, looked at.
- **How it is drawn.** At `TextDrawMessageBanner`'s entry (0x080797D0): for message 0xC, its stage 7 decides the
  prompt's kind (`prompt_kind`: a station or the ship, the swap rule, whether the image has the departure) into STATE
  +1; stages 5 and 4 draw our two lines through Fusion's own `TextDrawLocationTextCharacters` (0x08079654; MARS's
  `RenderMessage` at the same address on the MARS bases, which reads the same codes: VERIFIED by reading MARS's
  `nonlinear/messages.s` and on screen). Letters are the Soma unit's `fcode`; places are x tags (0x83nn).
- **Measured** (`ship_probe.py look`, pixel rows of the banner's second line; VERIFIED): Fusion's letters are 8 px
  wide here and the line is 224 px (28 letters); a text x shows at screen x + 9, the cursor's arrow at its x - 2 to x +
  5. Vanilla's rule (cursor = text x - 10) leaves 14 px between the arrow and its answer, so with three answers the
  arrow stood nearer the answer before it. Built: the cursor at text x - 6, the answers 22 to 32 px apart and centred.
  The station's places: cursor x 20, 84, 148.
- **The answers.** Save is vanilla's Yes exactly (`Sram_QuickSave(0)` through hook F4, the cursor's own stages finish
  the save: the kernel's commit). Swap and Cancel go into the banner's work2 (2 and 0), which `fusion_station_answer`
  (lane S's site) reads: Swap is lane S's swap, unchanged. Lane S's test answer (`FUSION_TEST_STATION_ANSWER`) is gone;
  the check presses the real keys, which is also how it picks each answer.
- **The swap rule "never"**: the station's prompt is Fusion's own Yes/No (as Aria's statue is its own).

### 10.2 The ship (the lead: "a recharge room ... with an option to save, swap characters, or return to the castle")

- **Before the destruct sequence.** Fusion's own refill runs again (`fusion-mode-gunship-refill`, which put the
  departure in its place, is removed), then the same banner asks "Save, or swap characters?" over "Save", "Swap" and
  "To castle". `GunshipSavePrompt` (0x0801FEC0) is written out in C (`fusion_gunship_save_prompt`): vanilla's two
  answers as vanilla, plus Swap (the station's swap; the incoming hero stands under the ship: VERIFIED, `ship_probe.py
  swap` and `ship-prompt` B) and "To castle" (the playtest mode's departure, `fusion_ship_depart`, its scene and
  hand-over as before). Places: cursor x 14, 69, 124.
- **Reading (for the lead): "To castle"**, not "Return to castle": with Save and Swap, "Return to castle" (16 letters,
  128 px) does not fit the banner's 224 px line (measured: it was cut to "Return to cast"). In an image without the
  departure (both demos) the ship's third answer is Cancel; with the swap rule "never", the ship asks "Save, or go to the
  castle?" over Save and To castle.
- **From the destruct sequence until the Omega is defeated** (events 0x67-0x6B: no save, no swap, the lead's option B).
  Measured (`ship_probe.py window`): with the event set to 0x67 the docking bay's ship still takes her, refills and asks
  Fusion's own "Save data?" (Fusion's save gate, `EventCheckWith_SaveDisabled`, covers the save pads only). So "Fusion's
  own rule" does not cover the ship, and the ship's routine now offers nothing there: the banner the refill spawned is
  ended the frame after its spawn, before its pop-up draws anything (its first 8 frames draw nothing, mf
  `MessageBannerPopUp`), and she is let go as after vanilla's No (the ship's navigation screen). VERIFIED (`ship-prompt`
  D: no cursor, no banner frame, no save). Whether the docking bay's ship is reachable at all in the real escape (its
  room's state at those events) was not measured; the gate holds either way.
- **After a Save at the ship** Fusion shows the ship's navigation screen (pause screen flag 3, vanilla's); on the bare
  MARS base its text runs about 1,400 frames with A pressed every 6 frames before she is let go (measured, `ship_probe.py
  save`). That is vanilla's behaviour, now reachable in the playtest mode.

### 10.3 The ship after the Omega (option B: "give the player an option to swap characters when they get in the ship after beating the Omega, and treat that moment as a save")

- **Finding** (VERIFIED by reading mf `sprite_pointers.c` and `disasm_0x08056140.s`): the ship that takes the hero up
  in the Omega's room is another sprite, `PSPRITE_GUNSHIP_END` (`GunshipEnd*`, 0x08056A48; its boarding sets event 0x6D),
  with no save prompt; its take-off starts the final-escape fade into the ending. Its graphics fill OBJ slots 0-6 and the
  escape's sheet slot 7 (`m8-soma-bosses.md` 13.3-13.4), so no banner can be shown there. The granted site 0x0801FEC0 is
  never reached after the Omega.
- **Decided** (the coordinating session, 2026-11-22, option A; to be told to the lead): the question is asked where the
  flight lands, and the save is made after it, with the hero chosen.
- **The flight.** The ending's jump-table hook (`fusion-mode-ending`, the departure's) takes the ending's first frame
  with the Omega defeated (event >= 0x6C) and no departure under way: the live copy and the records are written there
  (the game's state is still play's), and the departure's scene runs (the ship-leaving shots, the station's sprites
  removed, as the departure's: Reading, the lead approved those shots for the departure; showing the station fall is a
  small change if wanted). It hands over to `layout.json` `ship.landing_arrival`, `aria/ship-landing` (0x8025), whose
  record has `"commit": 1` (`crossings/README.md`). Its place is the departure's (`castle-start-00-00`'s values); R2 moves
  it to the room before Julius by changing that record alone.
- **The landing.** (Since lane S of batch 16, 2026-11-27, the question is the docking bay's, "Save, or swap
  characters?" over Save and Swap, the cursor on Save: `m14-ship-garden.md` 9.2.) Once the hero is in play (30 frames),
  "Swap characters?" opens over "Swap" and "Stay", drawn as the statue's dialogue (BG0 text in the statue's glyph area), the cursor on Stay, the hero held (`gEwramData+0x42C` bit 0:
  measured, RIGHT held 20 frames moved him 0 px); A answers after 10 frames; B does nothing (it is the save).
  - **Stay**: the save, with the hero standing there, healed (the ship is a recharge room: Reading), through
    `aria_native_save` (the kernel's commit, as a statue's). Its spot is the arrival record's (sector, room, camera,
    position), not the statue's routine's: measured (`landing_probe.py`), a save whose spot `sub_08012688` recorded in
    00-00 came back from a death with the hero outside the room's bounds, a door transition that never ended (that
    routine takes 0x30 off the camera's y only in some rooms, the statue rooms among them). With the record's spot the
    restore is in play. VERIFIED (`ship-landing` X; its mutation `statuespot` fails X).
  - **Swap**: the statue's swap (`swap_leave_to`), re-entering through the landing's arrival with the other hero, who
    is asked again (built: "ask first, then commit", the coordinator's first choice, not the fallback). Nothing is
    committed until Stay.
- **The departure out of group samus-mode** (the coordinator: the randomizer's images need it). A define
  `AOF_SHIP_DEPART` (`build_combined.py --ship-depart`; `--samus-mode` implies it; it needs the hero units and the save
  layer) now gates the departure's C code and `fusion-mode-ending`; `layout.json` `ship` names both arrivals
  (`samus_mode.depart_arrival` moved there). Mina's and Arikado's way back to the station and the ship's release stay in
  group `samus-mode`: a randomizer image that wants them still needs lane I's integration.
- **Cost.** Nothing new runs while a hero stands or walks elsewhere: the Fusion hooks run only while a "Save data?"
  banner or its cursor exists or the ship asks; the castle's HUD hook tests one byte (`aria_swap_state` +5) before it
  calls the landing's code, which is non-zero only from the landing's arrival until its answer. `soma-cost` and
  `soma-cost-mars-demo`: 10.5.

### 10.4 Checks and breakages (each breakage run, each FAIL; VERIFIED)

| Check | What | Breakage | Fails at |
|---|---|---|---|
| `swap-station`, `-mars` | the station's prompt: kind 1, three places, no wrap; Cancel by its answer and by B writes nothing; then lane S's steps with the real keys | `vanilla-prompt` (FUSION_MUT_PROMPT_VANILLA) | P (kind 0, places 54 and 150) and every swap |
| | | `swap-cancels` (FUSION_MUT_PROMPT_SWAP_IS_CANCEL) | B onwards (no hand-over) |
| `ship-prompt` | A the ship's prompt (kind 2, three places); B Swap: Soma under the ship, nothing saved; C "To castle": an ordinary arrival, no question, no save; D the destruct sequence's window: no prompt, no save, let go | `vanilla` (FUSION_MUT_PROMPT_VANILLA) | A, B |
| | | `nodepart` (FUSION_MUT_NO_DEPART) | C, D |
| | | `ordinary` (ARIA_MUT_COMMIT_ORDINARY: every arrival asks and saves) | C (the question at the ordinary arrival, the save made), D |
| | | `window` (FUSION_MUT_SHIP_WINDOW) | D (the prompt in the window) |
| `ship-landing` | soma-boss-omega's story; F the flight to 0x8025; L the question on Stay, held; S Swap: Samus there through 0x8025, asked again; K Stay: save 1 naming Samus, the hold lifted; X her death: back at the landing in play, not asked | `noflight` (FUSION_MUT_OMEGA_NO_FLIGHT) | F and every later step |
| | | `nocommit` (ARIA_MUT_LANDING_NO_COMMIT) | K, X |
| | | `statuespot` (ARIA_MUT_LANDING_STATUE_SPOT) | X (the door transition that never ends) |
| unit `test_links.CommitArrivalTest` | a field's default; a link to an arrival with commit refused; the repository's landing commits, its departure does not, no other arrival commits | the link guard removed | `test_link_to_commit_refused` |

`samus-mode` and `soma-mode` now answer the ship's prompt with "To castle" (`samus_mode.board_and_depart`); both pass.
Ordinary crossings never commit: `crossing-progress` and `save-ownership` pass (10.5), and `ship-prompt` C with its
breakage `ordinary` shows the check sees a commit at an arrival.

Not covered: FILE 2; the vanilla-based ship (the ship's checks run on MARS; the routine's bytes are the same on every
base); the landing in a room other than 00-00 (R2's); a power cut during the landing's save (the statue's journalled
routines: INFERRED); the post-Omega flight in the Samus playtest mode followed by Mina's way back to the station (the
live copy is the post-Omega station's: not played).

### 10.5 Resources, the suite, the images

Resources (granted 2026-11-22, R1-ram.md): Fusion sites 0x080797D0, 0x0802ACEC, 0x0801FEC0; the appended arrival
`aria/ship-landing`. Used without a new grant: lane S's own RAM (Fusion IWRAM 0x03006FDC +1 now the prompt's kind;
Aria EWRAM `aria_swap_state` +5..+7, its spare bytes, and +2 shared with the statue's darkening); the departure's byte
0x03006370 gains bit 2. Released: `fusion-mode-gunship-refill` (0x0801FE78). No OBJ tile, palette row, chip row or
kernel RAM. Rows in `m3-heroes.md` 6.

**The suite** (`make test JOBS=6` at 037176b, the code of this section; VERIFIED): 277 unit tests OK, 380 emulator
checks PASS (lane S's 378 and `ship-prompt`, `ship-landing`), none failing. `soma-cost` (vanilla base): Soma standing
8.92 lines a frame on average (10 at most), walking 10.23 (11); `soma-cost-mars-demo`: standing 8.98 (10), walking 10.12
(11), under its 9.00 budget. Images: `make samus-mode` 175ae906a8cc8722991688f3b5564e58762bcde5, `make demo-mars`
345b08dbf51144385ae68041063dca909d60764c, `make demo` 0e698f26d3ff7080731a41b1b72935da3c1b60d7.

Open for the lead (not built): a Soma who has never been in the castle has no record (9.2's known gap); whether each
hero's starting items go into that hero's first record at New. The wording "To castle" (10.2).

## 11. R2 batch 16, lane K (2026-11-27): heals for both heroes, no swap on an elevator ride, never-reform blocks kept

The lead's three bullets of 2026-11-27 marked lane K (`00-lead-directives.md`, "playtest notes on release 344b"): "Any
heal, like a save or Orb in the castle or a recharge room or Core-X in the station should heal both characters back to
full"; "I swapped characters mid elevator ride and got stuck, so forbid that"; "Missile block guarding min--fridge
re-formed when I went to exit. Ensure blocks that are supposed to stay broken do so". Spikes in
`tools/spikes/batch16-k/`, their outputs under `build/batch16-k/`. Images: the MARS demo with the swap rule
"anywhere" (as the swap checks'), and the lead's seed (`make rando-bundle`, `python3 -m tools.rando patch --code ...`;
SHA-1 a92e4f97897e6d0b97bc04aafdda4d628fb790c8 at m1 43eaa87).

### 11.1 Every full heal heals both heroes

- **The halves of 2026-11-24 work, both ways, in both worlds.** Measured by the new check `heal-both`: Soma at
  00-14's statue fills Samus's record (energy 30 to 99; a Samus fresh in the castle has no missiles or power bombs:
  her first record there is 99/99, 0/0, 0/0); Samus at the statue fills Soma's (HP 50 to 320, MP 3 to 80); Samus on
  1/11's pad fills Soma's record (50/3 to 320/80); Soma on it fills Samus's figures (30/99, 2/20, 0/5 to full).
  VERIFIED. Every recharge pad of the station is the energy-and-ammunition kind (PSPRITE 0x2A, 11 rooms, the vanilla
  ROM and the lead's seed alike: `pad_census.py`), whose step calls the energy, missile and power-bomb refills in turn
  (mf `recharge_pad.c`), so both of the other hero's figures are reached (VERIFIED: read, and the runs above). No
  defect was found in these halves; the lead's note is read as their widening to the orb and the Core-X. A Soma who
  has never been in the castle still has no record to fill (9.2's gap, unchanged: he comes fresh, so full).
- **A Core-X (built).** `src/soma/life.c` `core_x_full`, from the existing refill hook (`soma_refill_samus`, the
  longjump at SpriteUtilRefillSamus 0x080123C4, which runs for either hero): after the absorption's own refill, the
  hero in play to full (Samus's energy, missiles and power bombs, the low-health flag off; Soma's HP and MP to his
  record's maxima) and the other hero (`heal_other`: Soma's record, or Samus's gEquipment while he plays). A Core-X is
  told by its refill's figures: every Core-X absorption calls the routine with 400, 50, 10 (mf `core_x.c`,
  `beam_core_x.c`; the SA-X's Ice Beam Core-X is a beam Core-X) and no X parasite does (500/100/10, 0/2/0, 10/0/0);
  no MARS source names the routine (VERIFIED: grep of `ref/mf` and `ref/mars-fusion-asm`). The SO-X's X at the Omega
  is `soma.c` `omega_frame`'s call with 1000, 1000, 0, the only caller with those (grep): counted as a Core-X (the
  directive's **Reading**: "the Mimic's and SO-X's Core-X count as Core-X"); not run here (INFERRED). Measured with
  the breakage `core-x-half` (vanilla's gift): Samus 1 to 401 energy, missiles and power bombs untouched without
  their weapon bits; Soma HP 100 to 448, MP 1 to 202. Now everything to its maximum (999, 200, 50 for her raised
  maxima; 2000, 500 for his). VERIFIED (`heal-both` HB3, HB4). No new site or RAM.
- **The boss orb (built after the grant of 2026-11-27).** Create_BossOrb (cvaos sub_080D6EF8; the directive's
  0x080D6F18 lies inside it) makes an entity whose main update, sub_080D6B0C, calls sub_080213BC at vanilla
  0x080D6DE4 when the hero touches it: Aria's own full restore of HP and MP (VERIFIED: read in cvaos; measured with
  `orb_probe.py` in 00-10 after Creaking Skull: Soma 30/3 to 332/85, his maxima, at the touch; with Samus 30 to 99
  energy through Aria's HP word, her power bombs untouched). The routine also runs at New and at a load
  (sub_08012744's setup) and at the statue (Object1CUpdate), so the orb's call, not the routine, is hooked: patch
  `orb-heal-both` (a long jump of 8 bytes through r3 at 0x080D6DE4, `"define": "AOF_HERO_UNITS"`; `swap_hooks.s`
  `aria_orb_heal_hook`, `crossing.c` `aria_orb_heal`) makes that restore, then fills Samus in play as a statue fills
  her (VISITOR_STATUE: her power bombs too) and the other hero's record (`aria_heal_other`), re-does the two moves it
  displaced and resumes at 0x080D6DEC. VERIFIED (`heal-both` HB5, HB6).
- **The SO-X's X at the Omega**, run once (`sox-omega`, which now records both heroes after it): Soma 320/80 of
  320/80, Samus's figures 99/99 with no missiles or power bombs, so both full; he was not low before it, so the run
  does not tell the fill from vanilla's (VERIFIED as far as that).

### 11.2 No swap during an elevator ride

- **Reproduced** (`elev_probe.py`, before the fix): Fusion's pause opens during a ride (`ProcessPauseButtonPress`
  refuses the pads' poses, not SPOSE_USING_ELEVATOR) and the swap was offered and made. Samus's L Swap riding down
  into 1/41: Soma fell through the shaft (pose 4) and out of its top's crossing into the castle. L and R held while
  Soma rode up: Samus stood in the shaft's middle (y 703; the platform is at 1023), off the elevator, which carries no
  one any more: stuck (`build/batch16-k/elev/soma-up-lr/end.png`). VERIFIED.
- **The refusal** (`src/fusion/menu_swap.c` `refusal`, `src/soma/swapmenu.c` `soma_swap_refusal`, a new value R_RIDE
  each): while gSamusData.pose (0x03001245) is SPOSE_USING_ELEVATOR (0x17), which Fusion's code holds from the press
  on the platform to the stop on the other (an arrival's ride-in too), for either hero (his body is Samus's code's
  while it rides). The feedback is the station's other refusals', as 05-14's wall refusal is the castle's: his SWAP
  dark with "Cannot swap characters now.", A does nothing; her L gives MARS's own dialogue (no Swap); L and R held do
  nothing. The warp to start is not refused (its own rule, `m15-swap-anywhere.md` 14.2). No new site or RAM.
- **The logic** (`tools/rando/logic/world.py` `_swap_windows`: `ride`, in `no_swap`): a ride is one Elevator edge and
  its platforms take a swap; the nodes passed only mid-ride, those of an area whose every node is an Elevator edge's
  end, do not: the Main Elevator Shaft's two nodes (rooms 34 and 43). Unit test `test_no_swap_during_an_elevator_ride`
  (Soma, kept from riding into the shaft himself, never reaches it by a swap; its breakage
  `AOF_RANDO_MUTATE=ride_swap` fails it: he does). VERIFIED. The change moves the data version, so a seed code made
  with 344b gives another seed (as any logic change does).

### 11.3 A block that never reforms in vanilla stays broken

- **The block.** The Mini-Fridge (5/14, Randovania's name) is entered from the Flooded Tower (5/45) through a
  morph-ball tunnel (doors 68 and 69); its mouth, tile (3, 27) of 5/45, is ClipdataTile 0x54,
  CLIPDATA_MISSILE_BLOCK_NEVER_REFORM, in the vanilla ROM and in the lead's seed image (`nr_census.py`). VERIFIED.
  Vanilla: broken, it is appended to the area's never-reform list (mf `block.c` BlockStoreSingleNeverReformBlock),
  which every room load clears to air and the save keeps: it stays broken (read; measured in our image with no swap
  and with a swap in the Mini-Fridge on a clean list: `blocks-stay` B1, B2).
- **Why ours differed.** Not the swap's keeping itself but its cleanup (`src/fusion/blocks.c`, batch 14): taking a
  swap's marker and entries out, it moved the later entries down and wrote one 0xFF end, leaving the swap's old
  entries behind it. Fusion appends a block at the first entry whose room is 0xFF and writes no new end, and saves only
  the count's entries (SramWrite_WorldData: count x 3 bytes rounded up to 4; SramRead_WorldData fills the lists with
  0xFF and reads that back: read in mf's disassembly). So after a swap in a room with broken blocks and a door, the
  next never-reform block took the old end and the old entries joined the list past its count; the block after them
  lay past the count, and the next store (a swap, a crossing, a station save) dropped it. Reproduced (`nr_probe.py
  drift`): 5/45's crumble row broken, a swap there, a door, 5/0's missile block stored, then the Mini-Fridge's: count
  2 with eight entries; a swap in the Mini-Fridge; back in 5/45 the block is 0x0054 again. That store also loaded a
  partial entry {45, 8, 0xFF} (the rounding to 4 bytes): an entry with y 0xFF makes its room's load write air far past
  the clipdata (INFERRED from BlockRemoveNeverReformBlocks: index = y x width + x).
- **The fix**, for every never-reform block (one list holds them all): the cleanup fills the entries a marker's run
  vacated with 0xFF (past them the list already ended in 0xFF: the keeping writes its end after its run), so nothing
  but 0xFF follows the kept entries, and sets the count to them; the keeping sets the count to the list's own length;
  the count and the list agree at every store. A save made before the fix keeps whatever it lost (INFERRED).
- **Its cost** (corrected the same day, lane I's measure): the first version filled every area's list to its full
  length at every ordinary room load (about 4 KB of byte loads), which pushed a room load past a VBlank: 16 checks a
  frame late (Fusion's frame counter first ticking at 20 instead of 19 from a cold boot, rides a frame longer, soul MP
  ticks late). The second walked each list only to its end and filled only the vacated entries (15 of the 16 passed),
  but Soma's ride on the MARS demo still ended a frame late (`soma-panel-mars-demo`: Samus 275, Soma 276 frames in the
  riding pose). Now an ordinary room load does no list work at all unless a swap has just loaded a copy with markers:
  markers reach the lists only through a swap (its keeping just before the hand-over, its re-entry loading them back;
  every other copy Fusion loads was stored after a cleanup), so the swap's re-entry (`crossing.c` `fusion_resume_swap`)
  sets a byte, `fusion_nr_pending` (Fusion unit EWRAM 0x020334FC, zero at every start-up; taken on the coordinating
  session's word, 2026-11-27), and the first ordinary room load after it tidies the lists and clears it
  (`blocks.c` `fusion_swap_blocks_room_load`, called from `hooks.s` in place of the cleanup); stores still tidy every
  time. Measured with `ride_cost.py` on soma-panel's MARS-demo image: Samus 275, Soma 275 frames, as with batch 14's
  walk at every room load (FUSION_MUT_NR_OLD_CLEANUP, also 275 and 275). VERIFIED (`soma-panel-mars-demo`,
  `soma-panel`, `samus-native-fusion-mars-demo`, `soma-native-mars`, `swap-blocks`, `blocks-stay` PASS; its breakage
  still FAILS on B3; earlier the same day `samus-native-fusion`, `soma-native`, `soma-reds5`, `hero-sound-native`).
- **Check** `blocks-stay` (`tools/emu_checks/blocks_stay.py`): B1 the block shot with a missile, the Mini-Fridge, back:
  air; B2 the same with a swap in the Mini-Fridge and one back in the tower; B3 the lead's case: a swap with 5/45's
  crumble row broken (a marker and six entries), a door (the list empty again), 5/0's missile block and the tower's
  shot, a swap in the Mini-Fridge, back: both still air, the list exactly {0.16.14, 45.3.27} with 0xFF after it.

### 11.4 Checks and breakages (each breakage run on its check, each FAIL; VERIFIED 2026-11-27)

| Check | Breakage | Fails |
|---|---|---|
| `blocks-stay` | `AOF_BLOCKS_STAY_MUTATE=old-cleanup` (FUSION_MUT_NR_OLD_CLEANUP: batch 14's cleanup) | B3: the Mini-Fridge's block back (0x0054) |
| `swap-ride` | `AOF_SWAP_RIDE_MUTATE=ride-fusion` (FUSION_MUT_RIDE_SWAP) | R1 down, R2 up: her dialogue offers Swap mid-ride |
| `swap-ride` | `AOF_SWAP_RIDE_MUTATE=ride-soma` (SOMA_MUT_RIDE_SWAP) | R1-R4: L+R and his SWAP swap mid-ride; the incoming hero falls (y 378, pose 4) or stands in the shaft (y 703) and the next ride never starts |
| `heal-both` | `AOF_HEAL_BOTH_MUTATE=core-x-half` (SOMA_MUT_CORE_X_HALF) | HB3 (his HP 448 of 2000, her missiles 0 of 200), HB4 (her energy 401 of 999, his record 50/3) |
| `heal-both` | `no-heal-other` (ARIA_MUT_NO_HEAL_OTHER) | HB1, both ways |
| `heal-both` | `soma-no-heal-other` (SOMA_MUT_NO_HEAL_OTHER) | HB2 both ways, HB3 and HB4's other hero |
| `heal-both` | `orb-no-heal` (ARIA_MUT_ORB_NO_HEAL: the orb's own restore only) | HB5 (Samus's record stays 30/99, power bombs 0/5), HB6 (her power bombs 0/5, Soma's record 50/3) |

`heal-both` HB5, HB6 (the orb, after the grant): Creaking Skull in 00-10 left 1 HP and struck until it dies, its orb
waited for, the hero put on it until its touch. HB5 Soma: his 50/3 to 332/85 (Aria's own), Samus's record 30/99 and
0/5 power bombs to full. HB6 Samus: her 30/99 and 0/5 power bombs to full, Soma's record 50/3 to 320/80. PASS.

`swap-ride`: each hero rides down (New's ride-in to 1/41) and up (through the shaft's top: a crossing into the castle
in the demo's links) and asks mid-ride, by turns from the menu and by L and R; on the platform after the ride the
swap is offered again; every ride ends where it should, with the same hero.

**Runs** (VERIFIED, 2026-11-27, `--jobs 4`): the three new checks and the checks nearest the changes PASS, 27 in all:
`blocks-stay`, `swap-ride`, `heal-both`, `swap-blocks`, `swap-lr`, `swap-heal`, the five `swap-menu-*`, `warp-start`,
`swap-station-mars`, `swap-first-station-mars`, `ship-prompt`, `ship-landing`, `ship-garden-refill-samus`, `-soma`,
`soma-life-mars-demo`, `soma-pickups-major`, `soma-core-reach`, `soma-boss-charge` (Core-X absorptions by Soma),
`x-elevators-samus-mars-demo`, `-soma-mars-demo`, `soma-elevator-mars-demo`, `fusion-elevator-mars` (rides and
elevator arrivals), `soma-cost-mars-demo`. `make test-unit`: 493 tests OK (1 expected failure). The full suite was not
run (lane I's). After the orb (the same day): `heal-both` PASS (HB1-HB6), `sox-omega` PASS, `make guards` all ok
(`orb-heal-both` among them), `make test-unit` 493 OK (1 expected failure). Images with the orb and the cost fix of
11.3: `make demo` a7686bcfb2bb7617af14461a2a7681d61541c13e, `make demo-mars` b5db4442ea7fd267fdcc966ee8d63d8eb1ef8cff
(`blocks-stay`, `swap-ride`, `heal-both` PASS on them; `blocks-stay`'s breakage still FAILS).

### 11.5 Resources

One patch site, granted by the coordinating session on 2026-11-27 (R2-ram.md): Aria 0x080D6DE4, `orb-heal-both`
(row in `m3-heroes.md` 6). Nothing else: no RAM, OBJ tile, palette row or chip row. The SO-X's X at the Omega is told
by its figures (1000, 1000, 0) in `soma.c` `omega_frame`, which lane M left as it was (its changes are in `sox.c`).
