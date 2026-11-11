# M3 Either hero in either world: as built

Status (2026-11-11, stage 3 of the hero ports, integration). `make demo` and `make demo-mars` now build images in which
New asks SAMUS or SOMA and that hero plays both worlds: Samus walks from the station into the castle and is still
Samus there, Soma walks from the castle onto the station and is still Soma. The hero is chosen at New and kept; there
is no swap yet. This page says what is built, how it is tested and what does not work. The details live in:

- `m3-hero-kernel.md`: the kernel's hero block (active hero, one record per hero, live and committed copies in the
  checkpoint), the API and the hook duties (section 7).
- `m3-samus-in-aria.md`: the Samus unit (`src/samus`): Fusion's own Samus code run inside Aria.
- `m3-soma-in-fusion.md`: the Soma unit (`src/soma`): a new-code Soma in place of Samus's update in Fusion.
- `port-hero-records.md`: the record format (0x10-byte header with a CRC-16; Samus payload 0x20, Soma 0x1A0).
- `m1-crossing-prototype.md` part A: the play guide for the lead.

Everything here ran in mGBA 0.10.5 with its HLE BIOS, through `tools/sram_trace.py`. **Nothing has run on hardware.**
Claims are tagged VERIFIED (how), INFERRED or ASSUMED. Addresses are vanilla.

## 1. What the player gets

- Power-on shows the kernel's screen. NEW asks which hero (SAMUS or SOMA). VERIFIED (`heroes`, both bases).
- **Samus** starts in Sector 1's west tube room (`fusion:s1-west-tube`). **Soma** starts in the Dance Hall's `03-20`,
  beside the save room `03-21` (`aria:dance-hall-03-20`, layout.json `front_end.start_arrival_soma`).
- A crossing keeps the hero (rule of the lead's directive). VERIFIED both ways for both heroes on both demo images
  (`heroes`, `heroes-mars`: the Samus unit's visitor word is set in the castle; the Soma unit's switch byte is set on
  the station).
- **The hero's state crosses with the hero** (section 3): Samus's energy, missiles, power bombs, beam, missile, suit and
  misc bits, her permanent-upgrade bytes, the highlighted weapon and the ability count; Soma's HP and MP. VERIFIED by
  `heroes` with marks set in one world and read in the other, both directions, both heroes, both bases; on
  `mars-demo` the castle Samus has all of the seed's status bits (gEquipment +0x0A..+0x0C = 31, 63, 127).
- The host world's own hero is not touched while the visitor plays (H2): Aria's slot keeps Soma as he was when Samus
  arrived; Fusion's slot keeps Samus. VERIFIED by `samus-in-aria` (step B) and `soma-visitor` on their own images, not
  re-run on the demo image by me.
- Statue saves, death, soft reset, Continue and a power cycle work for whichever hero is in play, through the kernel's
  checkpoint. VERIFIED on both demo images by `heroes`: Samus saves at the castle statue as the visitor, the castle
  world changes, she walks out, dies on the station (Fusion's own death), and the kernel's restore puts Samus at the
  statue with her energy as saved; Aria's soft reset and Continue give the same. Soma saves at the statue, visits the
  station, dies in the castle: Soma at the statue with his HP as saved; after a power cycle, Continue gives the same.
  A death of the visitor in the other world (Samus killed by castle enemies, Soma on the station) is covered by the
  units' own checks (`samus-in-aria` D, `soma-visitor`) on test images, not on the demo images.

## 2. The demo's links (unchanged) and each hero's route

`crossings/links-demo.json` is unchanged; the same four links serve both heroes:

| Exit | Arrival |
|---|---|
| `fusion/s1-west-tube` (the tube) | `aria/dance-hall-03-23` |
| `aria/dance-hall-03-23` (its right door) | `fusion/s1-west-tube` |
| `aria/dance-hall-03-23-west` (its left door) | `aria/dance-hall-03-20` |
| `aria/save-room-03-21` (its only door) | `fusion/s1-west-tube` |

- **Samus**: tube room, LEFT into the tube, `03-23` (castle), LEFT through its west door, `03-20`, RIGHT into the save
  room, the statue, LEFT out of the save room, back in the tube room. VERIFIED by `heroes` (walked, statue reached).
- **Soma**: `03-20`, RIGHT into the save room, the statue, LEFT out: the station's tube room; LEFT into the tube:
  `03-23` and on as Samus's route. VERIFIED by `heroes` (walked both crossings).

Why no change: each hero, starting in his or her own world, can walk to a boundary, cross, play in the other world,
reach the castle statue, and come back, with these links. **Soma on the station cannot leave the tube room**: its other
ways need Morph Ball, Screw Attack and Space Jump or a security level (`m2-boundary-facts.md`, s1-west-tube row;
Soma's figures there are Samus's needs translated, not measured), and no Fusion save station is reachable from it on
either base (`m1-crossing-prototype.md` A.2). So his station visit is the tube room only, and his save is the castle
statue, before or after the visit. Samus on `mars-demo` has every ability and might reach a station save beyond the
tube room; that was not walked (ASSUMED reachable, not checked). A link to a station save room for her is the obvious
next addition, once a walk proves it. Decision for the lead: whether to add one.

## 3. The native records (the integration repair)

The engine stages left one gap that defeated the point of the build: each engine wrote the **visitor's** record, but
neither wrote its **own** hero's record. Measured before the repair (`heroes` with `AOF_HEROES_MUTATE=no-records`,
which compiles the repair out): Samus arrived in the castle with 99/99 energy and nothing else, whatever she had on
the station (on `mars-demo`: no beams, missiles or suits), and her castle energy was lost when she walked back; Soma
arrived on the station with 320/120 every time and his station HP was lost when he walked back. VERIFIED.

The repair, in the two hook units (kernel contract `m3-hero-kernel.md` 7.1-7.3), compiled in only with `--hero-units`:

- `src/fusion/crossing.c` `native_store`: while Samus is the hero (no Soma store word at 0x03006124, and
  `kernel_hero_active()` says Samus), her record (format of the `hero-rec` test unit's `fusion_samus_to_record`,
  writer 0xF0) goes to `kernel_hero_write` at an exit (after the backup slot is written, before
  `kernel_save_mark_live`) and at a station save (stage 2, before `kernel_save_commit_begin`). `native_apply`: at a
  fresh arrival (`fusion_arrival_pose`, after SamusInit) and a resumed arrival (`fusion_resume_place`), if Samus is the
  hero and her record checks, gEquipment +0x00..+0x0C, the three bytes at 0x0300003B, weaponHighlighted and the
  ability count come from it; security level and downloaded maps stay the world's. Same RAM on all three bases
  (port-hero-records.md); `heroes` passes on vanilla and on `mars-demo`; `mars` alone was not run with it (INFERRED
  the same: the code reads RAM only and calls no base-specific routine).
- `src/aria/crossing.c` `soma_native_store`: while Soma is the hero (no visitor registered at 0x0203F7F0), his record
  (player block 0x0201325C, 0x190 bytes, plus 0x10 zeros, writer 0xA0) goes to `kernel_hero_write` at an exit (after
  the live slot write, before `kernel_save_mark_live`) and at a statue (before `kernel_save_commit_begin`).
  `soma_native_apply`: at an arrival (in `aria_player_init`, before his entity is made), if Soma is the hero and his
  record checks, his current HP (+0x1E) and MP (+0x20) come from it, capped by the block's maxima. Nothing else of the
  block: the station changes only those two (the Soma unit writes only them), and the rest is the slot's.
- `AOF_NO_NATIVE_RECORD` (a test define, never in a shipping build) compiles both out.

Cost: the arrival now makes two or three kernel calls (each reads and CRC-checks the hero block on the chip), which
moves the first lit frame after New by one frame (20 to 21, measured by `soma-native` before its repair). The three
comparison checks that prove the hero units leave the native hero byte for byte as without them (`soma-native`,
`soma-native-mars`, `samus-native-soma`, `samus-native-fusion` and its bases) now build their hero-units image with
`AOF_NO_NATIVE_RECORD`, so they still prove what they were written for; the records themselves are proved by `heroes`
against what each game itself holds. Stack: `kernel_hero_write` about 430 bytes plus a 0x30 (Fusion) or 0x1B0 (Aria)
record on the stack; it ran without fault in every check (INFERRED adequate; not measured against the stack limit).

## 4. Checks

| Check | What it proves | Fails when broken |
|---|---|---|
| `heroes` | On the image `make demo` builds (same SHA-1 d8c8c5ca... since the verifier's repair, 7726c195... before it; summary `image_sha1`; three tracer sessions, about 3,200 frames). Session S: New as Samus, station kit marked, crossing, castle Samus has that kit; castle energy marked, west door, save room, out, station Samus has it; in again, statue save as Samus (checkpoint's block names Samus, her record holds the saved energy), castle change, out (station has it), Fusion's death on the station, restore: Samus at the statue with the saved energy; Aria's soft reset, Continue: the same. Session M: New as Soma, statue save (his record in the checkpoint), HP marked, save room, out, station Soma has it; station HP marked, tube, castle HP word has it; Aria's death: Soma at the statue with the saved HP. Session M2: power cycle on M's chip, Continue: the same. Every frame judged as `adventure` (no front end of either game, GAME OVER black, black only at crossings within 60 frames); every chip store owned in every session. | `AOF_HEROES_MUTATE=no-records`: six assertions fail (kit into the castle, energy back, energy after the save, Soma's record in the save, HP onto the station, HP back), VERIFIED, `build/heroes-mut/`. The save/death/Continue assertions for Samus still pass under it: her visitor record is the Samus unit's, not the repair's. |
| `heroes-mars` | The same on `make demo-mars` (Fusion base `mars-demo`, SHA-1 8ce5122b... since the verifier's repair, 415c990b... before it). | Same mutation, same six failures (VERIFIED). `AOF_HEROES_MUTATE=proj-pal-7` (both checks): the HUD-row assertion fails, and the mutated images are byte for byte the demos as they were before the verifier's repair (SHA-1 7726c195..., 415c990b...), VERIFIED. |

Black at the crossings measured by `heroes`: 18 to 31 frames each (budget 60). The `heroes` check is the only
whole-image check of the hero units on the demo images; the per-unit checks remain the deeper ones.

## 5. What does not work, or was not done

Integration (this stage):
- **Not done in `heroes`** (parts of the task's whole-adventure scenario): FILE 2 with the other hero and file 1
  untouched by it; a hit taken and a shot fired by the visitor; the visitor's own death in the other world (Samus by
  castle enemies, Soma on the station); a power cycle in the Samus session; a station save (none reachable); Samus
  walking past the tube room on `mars-demo`; the screen's file line (recorded in the summary, not judged: the summary
  parser shows only FILE 2's lines, so FILE 1's line, which names the hero, was not read). The units' own checks cover
  the visitor's death and hits on test images (`samus-in-aria`, `soma-visitor`).
- Soma's saved HP equals his fresh HP (320; the statue heals him), so his after-death and Continue assertions tell the
  statue from his start room by the room, not by the HP.
- **No station save in the demo** for either hero (section 2).
- The task asked for the hero records to roll back with the checkpoint: they do by the kernel's design (VERIFIED by
  `hero-kernel` on probe data); not run through the native records on the demo image.

Samus in the castle (from `m3-samus-in-aria.md`, not re-measured here unless said):
- Her shots use the scale s = 17, hits on her k = 1/2; Soma's HUD shows her energy, not his.
- Her death is drawn as Soma's. A hit at or above Soma's max HP kills her whatever her energy.
- Pickups, gold, XP and souls she collects in the castle are discarded (their world bits are kept): a boss soul taken
  by Samus is gone for Soma.
- Statues do not heal her. A MARS seed's starting items are only hers once she has been on the station (she always is,
  in the demo: she starts there).
- Fusion's sounds are stubbed: she is silent in the castle (from the unit's documents; channel state not measured by me).
- 1:1 slopes, the 03-21 wall, overlapping projectile tiles; IME off for 40-75 scanlines of her update.
- **Repaired by the verifier:** Aria's HP number box was unreadable while she played. Cause, VERIFIED by reading OAM
  and OBJ palette RAM in 03-23: Aria's HUD draws the HP digits with OAM entries 0-2 in OBJ palette row 7, and the
  Samus unit loaded her beam palette into row 7 (`PROJ_PAL`, "ASSUMED free" in port-samus-moves.md; it is not). Her
  beam palette now goes to row 15 (`src/samus/samus.c`, `SAMUS_PROJ_PAL`), which was empty and unused by OAM in
  03-20, 03-21 and 03-23 (sampled, Soma native); ASSUMED free in other rooms. Her shots are drawn in Fusion's power
  beam colours from row 15 (screenshot looked at); the HP box reads her figure (zoomed). After a crossing the box counts
  down from Soma's HP to hers over a second or two (Aria's own display animation). `heroes` now asserts that row 7
  with Samus in 03-23 equals Aria's own row 7 with Soma in 03-23.
- Aria's pause menu (START; B closes it, as for Soma) opens while she plays and shows Soma's portrait, level and
  figures, with HP twice her energy. Its EQUIP, ITEM USE and SOULSET pages act on Soma's data; not tried (a potion she
  uses may be lost to Soma: ASSUMED, not measured).
- In `03-23` she stands at the right edge, arm cannon out, just after the crossing; on `mars-demo` her suit is drawn in
  the seed's suit colours.

Soma on the station (from `m3-soma-in-fusion.md`):
- Only his HP and MP cross; his level, souls and equipment are the castle's (they cannot change on the station).
- A pickup he touches changes Samus's gEquipment through Fusion's code (against H2; not re-run).
- His death draws garbage; no hurt animation; borrowed animations; his palette ignores Fusion's fades.
- Damage in is measured as Samus's energy drop (capped by her energy, reduced by her suit). No Aria sounds, no double
  jump, max HP/MP not used as caps on the station.
- Fusion's status screen in the pause menu shows Samus's data.
- He cannot leave the tube room (section 2).
- Seen: on the station he is drawn in his white coat at the tube's mouth, his own HUD (HP, MP) at top left, Fusion's
  minimap and area banner unchanged (`heroes-mars` M-2 screenshot). Back in the castle Aria's HP box shows the HP the
  station left him (60, zoomed and read).
- Sound: not measured by this stage (no channel-state reads were made); the units' documents say Fusion's sounds are
  stubbed in the castle and Aria's are absent on the station.

Kernel (from `m3-hero-kernel.md`): the file line names the checkpoint's active hero; the time of `kernel_hero_write`
is not measured (INFERRED a few milliseconds).

## 6. What other documents should now say (not edited by this stage)

- `README.md`: the demo asks SAMUS or SOMA at New, and that hero plays both worlds; her kit and his HP and MP cross with
  them; `make demo` and `make demo-mars` build with `--hero-units`; `src/samus` and `src/soma` are the hero units.
- `CLAUDE.md`: list `src/samus` and `src/soma` under "Where things live"; `make test` runs 164 unit tests and 86
  emulator checks.
- `docs/README.md`: index `m3-heroes.md`, `m3-hero-kernel.md`, `m3-samus-in-aria.md`, `m3-soma-in-fusion.md`.
- `architecture.md`: the hook units now write and apply their native hero's record (this page, section 3); the define
  `AOF_NO_NATIVE_RECORD` is test-only.

## 7. Independent verification (2026-11-11)

Run by the verifier in mGBA 0.10.5 with its HLE BIOS through `tools/sram_trace.py`; nothing on hardware. Probe scripts
were kept outside the repository; their outputs and screenshots are in `build/verify-heroes/`.

- `make clean; make test JOBS=6`: 164 unit tests OK, 86 of 86 emulator checks PASS, before any repair. VERIFIED.
- `make demo`, `make demo-mars` equalled the `heroes` images (SHA-1 7726c195..., 415c990b...). After the repair below:
  d8c8c5ca6d7ec80b6a5d6e7988b8a5768b5556d7 and 8ce5122b38545609382dce794ae8a55a0af3de33, again equal to `heroes` and
  `heroes-mars` `image_sha1`. VERIFIED.
- Without the hero units the native-record code adds nothing: the demo built without `--hero-units` and without the
  hero question is byte-identical with and without `AOF_NO_NATIVE_RECORD` (vanilla c1d439fa..., mars-demo
  b357cf22...), and equal to `adventure` and `adventure-mars` `image_sha1`. VERIFIED. Not compared with commit 5f21362's
  demo (c1083484...): the hero kernel changed the kernel since then by design, so the images differ.
- `AOF_HEROES_MUTATE=no-records`: six failures per base, as the author says. VERIFIED.
- Repair: the HP-digit palette row (section 5). `heroes` and `heroes-mars` pass; `proj-pal-7` makes them fail.
  The Samus unit's own checks (`samus-in-aria*`, `samus-in-aria-edges*`, `samus-soma-flag`, `samus-native-*`) pass
  after it. VERIFIED.
- Played beyond `heroes` (both bases unless said): missiles 7/9 set on the station reached the castle and came back;
  on `mars-demo` her status bytes 31, 63, 127 both ways. Fusion's pause map as Samus and as Soma opens and closes.
  Aria's pause menu opens with Samus; START does not close it, B does, the same as with Soma. A crossing with START
  and B pressed during its fade: 31 black frames, Samus the castle hero, menu closed. 03-23's right door as Samus:
  back to the tube room, kit kept. Fusion's soft reset as Samus (no save yet): the screen, FILE 1 `SAMUS`, `CONTINUE
  STARTS AGAIN`; after a power cycle, Continue starts Samus again at 99 energy, no Soma switch. Fusion's soft reset as
  Soma on the station after a statue save: Continue puts Soma at the statue, HP 320, no Samus hook. FILE 2 New as Soma
  beside a FILE 1 Samus adventure: file 1's hero record byte for byte unchanged; the screen then reads `FILE 1 SAMUS`
  and `FILE 2 SOMA, SAVED IN THE CASTLE, SAVES 1`. Soma's MP crosses (33 left the castle, 35 on the station: the Soma
  unit regenerates MP; 21 left the station, 22 in the castle). Every session: no front end of either game, black only
  at crossings (16 to 31 frames), every chip store owned. VERIFIED.
- Speed: Samus in 03-23, Aria's frame counter advanced 120 in 120 emulated frames standing and 60 in 60 walking; Soma on
  the station, Fusion's counter 300 in 300 walking and 300 in 300 firing. Full speed in these rooms. They are not busy
  rooms; no busy room is reachable in the demo. VERIFIED for these rooms only.
- Stack: Aria's System stack reached 0x03007B4C during Soma's statue save (948 bytes below 0x03007F00; 364 in plain
  play), with zeros in most of 0x03007000-0x03007B4C. Measured by painting free stack words and reading them back.
  INFERRED adequate.
