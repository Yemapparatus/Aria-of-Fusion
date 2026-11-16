# M7: the playtest mode's pickups, as built (2026-11-15)

The lead's request (`00-lead-directives.md`, "a playtest mode for Samus in the castle", 2026-11-15, night): every
Aria pickup becomes a Fusion pickup, her upgrades placed along vanilla Aria's progression. The placement table the lead
approved is `m7-samus-mode.md` section 4. This is the pickups piece of that mode (`m7-samus-mode.md` 5 and 6); the
journey (start, boarding, departure, arrival, the way back) and freezing are built by the other two streams.

Claims are tagged VERIFIED (measured or read in this session, how said), INFERRED or ASSUMED.

## 1. How to build it

```sh
python3 tools/samus_pickups.py check                    # the seed against the user's Aria ROM
make demo-mars PICKUPS=seeds/samus-pickups.json         # the MARS demo with the mode's pickups
python3 tools/build_combined.py ... --hero-units --fusion-base mars-demo --samus-pickups seeds/samus-pickups.json
python3 tools/test_emu.py samus-pickups-mars-demo       # the check (about a minute; three sessions)
```

- **The option is the seed file.** `build_combined.py --samus-pickups SEED` (library: `samus_pickups=`) needs the hero
  units and a MARS base; it defines `SM_PICKUPS`, adds a generated table to the Samus unit and applies the two patches
  whose `"define"` names it. `seeds/samus-pickups.json` is the approved table written out (`tools/samus_pickups.py
  gen`, from the rules that `tools/spikes/samus-mode/placement.py` proposed; `table` prints it back as the markdown of
  `m7-samus-mode.md` 4, identical: VERIFIED by diff). Each row names a pickup by room and position; the build reads
  its collected flag from the ROM, so the committed file holds no ROM bytes.
- **Without the option nothing changed.** `make demo` is `5e1b8a17eb915bf87033f32417ec31fa96fdea03` and `make
  demo-mars` `bc2f4dfdd73ac170af1fa4ed73097df911885c0a` before and after this work, and `make combined` stayed
  `49256db699d9ba900d35676e864902941dce8ead` (VERIFIED, SHA-1 printed by the targets): every line of new code is under
  `#ifdef SM_PICKUPS` / `.ifdef SM_PICKUPS`, and `tools/patchspec.py` leaves a patch with `"define"` out of an image
  without it (its guard is still checked on every base by `make guards`).
- With the option the MARS demo is `a2f1073b2a9023805e770f7ebe68a57749f8f6a3` (VERIFIED, the same way).

## 2. What Aria does with a room pickup (read, then measured)

- **Created by the room.** A room pickup is a room entity of type 4. Aria's room-entity create (cvaos `sub_0800F1FC`,
  case 4) tests the pickup's collected flag, bit `+0x30` of the words at EWRAM `0x02000360`, and if it is clear calls
  `sub_08044054(x, y, subtype, value, 1)` for subtypes 1-4 (money, consumable, weapon, armour) or `sub_08044980` for
  5 and up (a soul canister), then writes the flag's index into the entity it gets back. VERIFIED (read).
- **The flag is a bit index.** VERIFIED: Aria's own pickup with flag 71 in 00-00, taken by Samus on the image without
  the option, set bit 7 of the word at `0x02000368` (71 = 64 + 7), and the handler's tail (`sub_080441F8`,
  `0x08044508`) sets `1 << (flag & 31)` in word `flag >> 5`. This corrects nothing: `research/04` said so.
- **Its icon is cached.** `sub_08044054` takes one of eight cells of Aria's item-icon cache (cvaos `unk_115C8`, ids,
  and `unk_115D8`, the tiles: cell n at `+0x40 n` for its top row and `+0x200 + 0x40 n` for its bottom row) with
  `sub_0801232C`, and `sub_08012210` uploads the cache once a frame to **OBJ tiles 0x1C0-0x1CF and 0x1E0-0x1EF**;
  `sub_080124F4(entity, cell, palette)` sets the entity's frame to that cell. VERIFIED: in 00-05 Aria's own pickup is
  drawn from tile 0x1C0 (cell 0) in **palette row 6**, and every consumable, weapon and armour of the item tables
  names palette 6 (read from the ROM; Aria's icons run to id 180, so ids 0xF0 and up are never Aria's).
- **Its touch is in its own update.** The item update (`sub_08043DD0`) begins with `sub_080421AC(buffer, entity)`,
  which calls the `+0x7C` handler of each of two overlapping entities (contact type `0xB` set by `sub_0804277C`, the
  box by `sub_08042884`); then it falls as an item falls (`+0x4C` 16.16, `0x2000` a frame up to `0x40000`, the floor
  from `sub_08001D94`). VERIFIED (read; and measured: without that call an entity set up the same way was never
  taken). That fall is why Aria's room pickups rest 7 px below the room data's y (measured in 00-00 and 00-05).
- **Its name box.** The handler shows the item's name with `sub_0800EF98(text id)`, which `sub_0800E0E8` draws from
  `sub_08041434(id)`, a pointer table at `0x08506B38` by language. Aria's strings are a two-byte head, the ASCII
  letters, `0x06 0x0A` and a zero. VERIFIED (read; the layout read from three item names).

## 3. What the mode does (`src/samus/pickups.c`, `pickups_hook.s`)

While she is the hero (the player slot runs her update), in the mode's image:

- **Made instead of Aria's.** A gate at `0x0804405C`, after `sub_08044054`'s prologue, asks `sm_pk_create` when the
  fifth argument is 1: an entity of ours in Aria's pickup pool (`0x49-0xCF`, the range Aria's own call names) is
  returned through the routine's own epilogue, and the caller writes the flag into it. Its first update looks the
  flag up in the table; a flag the table does not name, or Soma as the player, hands it back: Aria's own create is
  called with the same arguments (the gate lets it through) and ours is removed. VERIFIED: the castle's other room
  entities that call the same routine with 1 (five of type 5, one of type 6: 02-00, 06-19, 06-23, 08-16, 09-01,
  11-00) have no flag in common with the table (read from the ROM), so they stay Aria's. The hand-back itself was
  **not exercised** by a run: in play it is reached only by those six, which the castle makes only under conditions
  the check does not set up.
- **A soul canister.** She breaks it as before (`candles.c` `sm_canister_hit`); in the mode its Fusion item comes out
  instead of the soul (`sm_pk_from_canister`). **Reading:** the item appears where the canister stood and falls to
  its floor, and she takes it by touching it, like every other Fusion item here; it is not flown into her as Aria
  flies a soul to Soma (to be confirmed by the lead).
- **Drawn as that Fusion item, in Aria's own icon cache.** No OBJ tile is taken that Aria's own room pickups would not
  have used: each item takes a free cell of the cache as Aria's would (id `0xF0 + cell`), its tiles are MARS's own
  item graphics (`@TankTiles` of the MARS base, in the image's untranslated Fusion half: 512 bytes an item, four
  frames of 2 x 2 tiles in the order TL, TR, BL, BR, `ref/mars-fusion-asm/docs/item-graphics.md`), stepped every 5
  frames as MARS's `UpdateTankAnimation` steps them, and drawn by Aria's own sprite routine with the cell's frame.
  The build finds `@TankTiles` in `UpdateTankAnimation`'s pool (after `DMA3SAD`, before `0x06004A00`):
  `0x08104DCC` in the MARS base (VERIFIED, read at build time; the unit test covers the search). VERIFIED in the
  check: the tiles in OBJ VRAM at each item's cell are one of the four frames of that item through its colour map,
  an OAM entry draws the cell in the row the build chose for it, and every pixel's colour as drawn is within that
  item's largest error (below) of MARS's own colour for it.
- **Colours: in her own common-sheet rows, through a map.** MARS draws an item with one of two palettes
  (`TankPalettes` in `tank-majors.s`): palette 0, Fusion's common BG row 0 (`CommonBGPalette 0x0840805C`, the same in
  vanilla and MARS: VERIFIED), for 17 of the 21 items of the table including all three tanks; palette 1, its own
  `AltTankPal` (tileset 08's row 13, `0x0846F134 + 0x1A0`), for Super Missiles, Speed Booster, Plasma Beam and
  Diffusion Missiles. **The items have no OBJ palette row of their own** (the lead's session's decision of
  2026-11-15: row 14 stays with freezing, which loads Fusion's frozen palette there whenever anything is frozen, and
  frozen enemies and items will often share the screen). They are drawn in her common-sheet rows, **Aria rows 2 and
  3**, which `weapons.c` `sw_palettes` fills every frame she is drawn with Fusion's common OBJ rows 3 and 4
  (`sCommonSpritesPal` rows 1 and 2, `0x083E40DC` + 32 and + 64). For each item the build maps its 16 colour indices
  to the nearest colours (Euclidean distance in 5-bit RGB units, 0 to 53.7) of each of the two rows and keeps the row
  whose largest error over the colours the item's four frames use is smaller (then the smaller mean); the unit
  writes the item's tiles through that map and draws it in that row. Everything is read from the image's Fusion half
  at build time; nothing is copied. The errors (VERIFIED, computed by the build from the MARS demo ROM; the check
  judges six items' drawn colours against them, pixel by pixel):

| Item | MARS palette | Her row | Largest error | Mean | Its worst colour (MARS -> drawn) |
|---|---|---|---|---|---|
| Missiles | 0 | 2 | 11.7 | 5.8 | (16, 2, 2) -> (8, 8, 8) |
| Morph Ball | 0 | 2 | 10.6 | 7.6 | (0, 0, 0) -> (4, 4, 9) |
| Charge Beam | 0 | 3 | 11.4 | 7.7 | (22, 22, 30) -> (15, 31, 31) |
| Bombs | 0 | 2 | 6.8 | 4.2 | (23, 1, 16) -> (20, 0, 22) |
| Hi-Jump | 0 | 2 | 11.7 | 6.5 | (16, 2, 2) -> (8, 8, 8) |
| Speed Booster | 1 | 2 | 10.6 | 6.4 | (0, 0, 0) -> (4, 4, 9) |
| Super Missiles | 1 | 2 | 10.6 | 5.7 | (0, 0, 0) -> (4, 4, 9) |
| Varia Suit | 0 | 3 | 11.4 | 7.7 | (22, 22, 30) -> (15, 31, 31) |
| Ice Missiles | 0 | 2 | 11.7 | 6.7 | (16, 2, 2) -> (8, 8, 8) |
| Wide Beam | 0 | 3 | 11.4 | 7.7 | (22, 22, 30) -> (15, 31, 31) |
| Power Bombs | 0 | 2 | 10.6 | 6.0 | (0, 0, 0) -> (4, 4, 9) |
| Space Jump | 0 | 2 | 10.6 | 5.3 | (0, 0, 0) -> (4, 4, 9) |
| Plasma Beam | 1 | 2 | 10.6 | 6.4 | (0, 0, 0) -> (4, 4, 9) |
| Gravity Suit | 0 | 2 | 10.6 | 6.4 | (0, 0, 0) -> (4, 4, 9) |
| Diffusion Missiles | 1 | 2 | 15.5 | 8.0 | (2, 27, 31) -> (2, 31, 16) |
| Wave Beam | 0 | 2 | 11.7 | 6.5 | (16, 2, 2) -> (8, 8, 8) |
| Screw Attack | 0 | 2 | 11.7 | 6.9 | (16, 2, 2) -> (8, 8, 8) |
| Ice Beam | 0 | 3 | 11.4 | 7.8 | (22, 22, 30) -> (15, 31, 31) |
| Missile Tank | 0 | 2 | 10.6 | 6.0 | (0, 0, 0) -> (4, 4, 9) |
| Energy Tank | 0 | 2 | 10.6 | 6.3 | (0, 0, 0) -> (4, 4, 9) |
| Power Bomb Tank | 0 | 2 | 10.6 | 6.3 | (0, 0, 0) -> (4, 4, 9) |

  **Seen** (screenshots `build/samus-pickups/gallery.png` and the check's, 2026-11-15): the Missiles keep their
  magenta tip, the Wide Beam its blue body and yellow W, the Power Bombs their magenta and white, the Plasma Beam its
  green P. **The Energy Tank pays most:** row 2 has no blues, so its blue capsule becomes grey-green and its outline
  Fusion's dark navy (errors 7 to 9 on the blues, inside its recorded largest error, which is the black outline);
  row 3 has the blues but no greys and loses on the rim. Black outlines are drawn in that dark navy (4, 4, 9) by
  every item in row 2. The choice is a define, kept to revisit it: `SM_PK_OWN_ROW` (a row number) draws the items in
  a row of their own with MARS's exact palettes (palette 1 loaded only in the rooms of its four items while they are
  there, an item of the other palette in that row's nearest colours); built and checked before this decision (commit
  `7f99d1d`), not the default, and the check now judges the default only.
- **Collected on touch, by Aria's own contact rule.** The entity is set up as `sub_08044054` sets up an item
  (`+0x5C = 0x13`, contact type `0xB`, a 16 x 16 box at -8, -8), its update calls `sub_080421AC` first as Aria's does,
  and falls as Aria's does, so it rests where Aria's own would (VERIFIED: 00-05's missile tank at y 255, as Aria's).
- **What it gives: MARS's own figures** (`life.c` `sm_life_pickup`, after `ObtainUpgrade`, `IncrementMissileCount`
  and `IncrementPBCount` in `ref/mars-fusion-asm/src/nonlinear/common.s`, read): a missile tank adds TankIncrements[0]
  to her missiles and their maximum (at most 999); an energy tank adds [1] to her maximum energy (at most 9999) and
  fills her energy to it; a power bomb tank adds [2] to both power bomb counts (at most 99); an upgrade sets its bit in
  `gEquipment` (`MajorUpgradeInfo`'s word and bit) and in MARS's `PermanentUpgrades` (Fusion IWRAM `0x0300003B`), so
  her pause page shows it owned; Missiles add [3] and Power Bombs [4] as well. The figures are read at run time
  through MARS's `TankIncrementsPointer` (`0x087FF00C`), so a seed that changes them is followed: in this seed 5, 100,
  2, 10, 10 (VERIFIED, read from the image; MARS's defaults in `common.s`). As `sm_life_statue` does, Aria's words are
  taken first and written again after, so Aria's HUD shows the new figures.
- **Fusion's own sounds, through her bridge.** Fusion's message banner plays the item jingle (`MUSIC_ITEM_JINGLE`,
  0x10) for an ability and the message pop-up (0x14) for a tank (mf `message_banner.c` `MessageBannerPopUp`; MARS's
  `DetermineJingle` in `messages.s` keeps the split: read). The mode asks her bridge (`sound.c`) for the same two.
  Fusion pauses its own music for the jingle (mf `unk_38a8`), so Aria's music player 0 is paused with Aria's own
  command (`PlaySong(MUSIC_PLAYER_STOP(0))`, `0x1030`) and continued (`MUSIC_PLAYER_RESUME(0)`, `0x1038`) once the
  jingle no longer plays. Measured: the jingle plays about 416 frames. **Not as Fusion:** the jingle has 7 tracks
  and the bridge plays every sound of two or more tracks on Aria's five-track effect player (player 1), so two of
  them are not heard (VERIFIED, the header read: 7 tracks; Aria's player 1 holds 5). Aria's music player 0 has the 7
  tracks but holds the paused music.
- **A box naming the item.** Aria's own item box (`sub_0800EF98`) with a text id of ours, `0x7F00 +` MARS's upgrade
  id; a gate at `sub_08041434`'s entry answers ids `0x7F00-0x7F1F` with the names in `pickups.c`, in Aria's string
  layout. Seen: "Energy Tank" in Aria's box (screenshot).
- **Aria's flag is set** as `sub_080441F8` sets it, so the item never comes back (VERIFIED by the check, and its
  `noflag` mutation fails it).

**Two things learned on the way, for whoever touches Aria entities next:** Aria's sprite draw (`sub_0803AC40`) takes
an entity's `+0x0F` as a blink period and `+0x0E` as its counter (the first build marked a canister's item at `+0x0F`,
and it was drawn one frame in two); and Aria's `MPlayStart` leaves a player's status word at 0 until its driver's
next tick, so "is it playing" is false on the frame a sound starts (the first build therefore continued the music the
frame it paused it).

## 4. The check: `samus-pickups-mars-demo`

`tools/emu_checks/samus_pickups.py`; three tracer sessions on cold-boot arrivals into 00-00 on the MARS demo base, so
she starts from Fusion's empty new game (99 of 99 energy, nothing else, PermanentUpgrades 0, 0, 0). It places her on
an item by holding her Fusion position on it for 14 frames; the touch itself is Aria's contact test.

| Session | What | Measured (2026-11-15) |
|---|---|---|
| M, the mode's image, Samus | 00-05: the missile tank (flag 17), the energy tank (64) and the canister (1) | both pickups Fusion items in cache cells 0 and 1, drawn in row 2 (holding Fusion's common OBJ row 3), their VRAM tiles a frame of MARS's item through its map, drawn colours at most 10.6 from MARS's; the canister Aria's |
| | the missile tank, touched | missiles 0/0 -> 5/5, MP word 5; flag 17 set; box id `0x7F18`; pop-up 0x14 on player 1 |
| | the energy tank | energy 99/99 -> 199/199, HP words 199/199; flag 64 set; box `0x7F19` |
| | the canister, broken by her beam (12 frames) | a Fusion item with flag 1 where it stood, drawn (OAM in row 2, colours at most 11.7 from MARS's); touched: weapons 0 -> 0x01, PermanentUpgrades +1 0 -> 0x01, missiles 5/5 -> 15/15; jingle 0x10 with Aria's music paused, continued after about 416 frames |
| | 01-06: the Wide Beam (flag 42) | drawn in row 3, colours at most 11.4 from MARS's; beams 0 -> 0x02, PermanentUpgrades +0 0 -> 0x02; her pause page's first row blank before, `WID` after (`samus_life.pause_page`) |
| | 06-09: the Plasma Beam (flag 31, a palette-1 item), not taken | drawn in row 2, colours at most 10.6 from MARS's |
| | 05-04: a money bag's spot (flag 155) | drawn in row 2, colours at most 10.6 from MARS's; power bombs 0/0 -> 2/2 |
| | 00-05 again, after 01-06 and 05-04 | flags 1, 17 and 64 set, none of the three made again, no canister |
| S, the mode's image, Soma | 00-05, 01-06, 05-04 | every room pickup Aria's own (its update Aria's), the unit made none |
| P, the image without the option, Samus | the same rooms | every room pickup Aria's own, the unit made none |

Mutations (`SAMUS_PICKUPS_MUTATE`), each run and each failing the check (VERIFIED): `noflag` (`SM_PK_MUT_NO_FLAG`,
the flag not set when an item is taken): 9 problems, the five flags unset and 00-05's three items back; `aria`
(`SM_PK_MUT_ARIA`, every room pickup left Aria's): 10 problems.

## 5. Resources taken (added to `m3-heroes.md` section 6)

| What | Where |
|---|---|
| EWRAM | `0x0203DCC0-0x0203DCFF` (given to this stream, `m7-samus-mode.md` 6): test switches, the jingle's state, counters (`pickups.c` header) |
| Patch sites (Aria, only with `SM_PICKUPS`) | `0x0804405C` (`sub_08044054` after its prologue, 8 B, r4), `0x08041434` (`sub_08041434`'s entry, 8 B, r3) |
| OBJ tiles | none of their own: cells of Aria's item-icon cache (tiles `0x1C0-0x1CF`, `0x1E0-0x1EF`), taken as Aria's own pickups take them |
| OBJ palette rows | none of their own (the lead's session's decision): her common-sheet rows 2 and 3, as they are; `SM_PK_OWN_ROW` would give them one |
| Entity fields of ours | `+0x0A` state (bit 0 set up, bit 7 from a canister), `+0x0C` the frame shown (`SM_PK_OWN_ROW`: bit 7, drawn for a row holding palette 1); Aria's `+0x10` (cell), `+0x30`, `+0x32`, `+0x36` as Aria's items use them |

## 6. Not done, not run, open

- **The items' exact colours while nothing is frozen** (the lead's session's optional refinement: their exact
  palette in row 14 whenever freezing is not using it) is **not built**: it needs a "nothing is frozen" signal from
  the freezing stream, whose code is on another branch. With that signal it is small: the own-row path and both sets
  of maps exist, and the run-time choice would switch an item's tiles and row the way the own-row path already
  switches palettes per room.
- **Seen in the castle: 7 of the 21 items.** The check judges the tiles of five (missile, energy and power bomb tank,
  Missiles, Wide Beam) and the Plasma Beam byte for byte; `tools/spikes/samus-pickups/gallery.py`, which visits one room of each kind, put
  five on the screen (Energy Tank, Missiles, Wide Beam, Power Bombs, Plasma Beam) and then stopped at the Study's first
  room, where a story scene holds her; the boss room 00-16 (Charge Beam) was not reached either. Every item's tiles
  come from the same code with MARS's own index.
- **Her pause page before her first upgrade.** `life.c` shows all twelve abilities when PermanentUpgrades is all zero
  (`KIT_OWNED`'s fallback, kept for records written before the record carried those bytes), which is exactly the
  mode's start: until her first upgrade the page shows twelve she does not own. Not changed here (it is the life
  code's rule); a one-line change once every record carries the bytes.
- **Not as Fusion:** two of the jingle's seven tracks (above); the box is Aria's, and the game goes on while it is up,
  where Fusion stops for its message.
- **Not run:** `make test` with the option on other checks (the mode's image is checked only by this check); the
  hand-back path (above); a death or a crossing with an item on the screen; the journey's own start and arrival (the
  other stream's), so the check starts from a cold-boot arrival into 00-00 rather than from the mode's New.

## 7. The 08-00 canister: the Screw Attack and the Giant Bat soul (2026-11-16)

The lead confirmed (`00-lead-directives.md`, sixth play report, `e870ae6`) that the canister of 08-00 (Giant Bat's,
after Balore) gives her both the Screw Attack and the Giant Bat soul, and after playing: "Giant Bat did not spawn from
the canister after Balore in addition to Screw Attack" (it had not been built). A seed row may now carry
`"soul": true` (only on a soul canister's row, `tools/samus_pickups.py` refuses it elsewhere); the generated table
marks it with bit 7. When she takes such a canister's item, `pickups.c` `sm_pk_touch` lets the canister's own soul out
at the item through Aria's own routine (`sub_0804459C`, the canister's kind and value), with no collected flag (the
item's is set by the take); it flies to her and Aria absorbs it as it absorbs a soul for Soma, its message included.

`samus-pickups-mars-demo` gains an 08-00 step. VERIFIED (2026-11-16): broken from the pillar it stands on, its item is
the Screw Attack (22), taking it lets one soul out and Aria's soul inventory changes (two bytes, 0x02013264 and
0x02013354) within 43 frames. Mutation `nosoul` (`SM_PK_MUT_NO_SOUL`): no soul, no change; fails. Not checked here:
Graham's true-ending test against that soul once equipped (the lead's rule: equipped, as for Soma).
