# M3 Either hero in either world: as built

Status (2026-11-11, after the integration of stage 4). `make demo` and `make demo-mars` build images in which New asks
SAMUS or SOMA and that hero plays both worlds. Stage 4 gave the demo a world both heroes can roam (one link at the
worlds' own boundaries, a save on each side) and repaired the faults the lead reported after playing: Samus's missiles,
bombs, power bombs and Screw Attack work in the castle; Soma's swing holds him, his red soul is a soul and his MP is
his own. Each visiting hero now dies his or her own death, shows his or her own figures and makes his or her own
sounds. The hero is chosen at New and kept; there is no swap yet. This page says what is built, how it was tested
after the merge, and what does not work. **Three verifiers then played the merged demo and found faults no check had
caught; the worst, still open, is that the castle runs at about half speed while Samus fires among enemies**
(section 5, "Found by the verification"; section 7.6). The details live in:

- `m3-hero-kernel.md`: the kernel's hero block (active hero, one record per hero, live and committed copies in the
  checkpoint), the API and the hook duties (section 7).
- `m3-samus-in-aria.md`, `m3-soma-in-fusion.md`: the two hero units as stage 3 built them. Where they disagree with
  the stage 4 documents below, those win.
- `m4-demo-world.md` (the demo's links, starts and routes; `m4-survey-castle.md`, `m4-survey-station.md` behind it),
  `m4-samus-weapons.md`, `m4-samus-life.md`, `m4-soma-combat.md`, `m4-soma-life.md`, `m4-sound.md`: the six pieces of
  stage 4, each written on its own branch before the merge. Each carries a short note at its top saying what the
  integration changed.
- `port-hero-records.md`: the record format (0x10-byte header with a CRC-16; Samus payload 0x20, Soma 0x1A0).
- `m1-crossing-prototype.md` part A.1: the play guide for the lead.

Everything here ran in mGBA 0.10.5 with its HLE BIOS, through `tools/sram_trace.py`. **Nothing has run on hardware,
and nobody has listened to anything**: the emulator drivers have no audio output, so every statement about sound is
read from the sound drivers' RAM. Claims are tagged VERIFIED (how), INFERRED or ASSUMED. Addresses are vanilla.

## 1. What the player gets

- Power-on shows the kernel's screen. NEW asks which hero (SAMUS or SOMA). VERIFIED (`heroes`, `heroes-mars`).
- **Samus** rides Sector 1's elevator into its elevator room 1/41 (`fusion:md-s1-elev-s1`). **Soma** stands in the
  castle's first room `00-00` (`aria:castle-corridor-00-00`). The starts are `layout.json` `front_end`
  `demo_start_arrival_samus` and `_soma`.
- A crossing keeps the hero, and the hero's state crosses with the hero: Samus's energy, missiles, power bombs, beams,
  missiles, suits, her permanent-upgrade bytes, the highlighted weapon and the ability count; Soma's HP and MP, and
  now the weapon and red soul equipped in his record. VERIFIED both ways for both heroes on both demo images
  (`heroes`, `heroes-mars`: marks set in one world and read in the other).
- A save at the station's pad or at the castle's statue, death, soft reset, Continue and a power cycle work for
  whichever hero is in play. A statue fills Samus's energy, missiles and power bombs. VERIFIED on both demo images.
- **Samus in the castle** fires her whole kit (section 1.1), is drawn with her arm cannon, takes half of Aria's
  damage from her own energy, through a defence of her own that her suits raise, is hurt by Aria's spikes
  (2026-11-13), dies Fusion's own
  death, and what she collects (gold, items, souls, experience) stays in Soma's block. The HUD shows her energy as
  the number, her missiles as the lower bar, and her missile and power-bomb counts
  under the bars; the pause screen says SAMUS with her figures, her kit in place of Soma's stats (switchable there)
  and her own sprite as a portrait, facing you in the suit she wears, read from the Fusion half (2026-11-13).
- **Soma on the station** swings, throws the Winged Skeleton's spear and regains MP as in the castle, flinches as in
  the castle, dies with Aria's own death frames, is hurt by the hit's own figure and by the room's heat or cold, and
  is refilled by X parasites and recharge pads up to his record's maxima. A tank he touches goes to Samus's kit.
- **Both can now walk both ways.** Samus can walk back out of the castle from the statue: the wooden door beside the
  transition room opens for her from inside (an integration repair, section 7.2). VERIFIED on both demo images.

### 1.1 The lead's reported faults (2026-11-11), one by one

"Repaired" means: the cause was found, the unit was changed, a check compares the result with what the hero's own
game does and fails when the repair is taken out (section 4), and the check passes after the merge on the images named.

| The lead's words | State | What was measured after the merge |
|---|---|---|
| "power bombs and missiles seemed unfireable" | **Repaired** | Cause: Fusion's button assignments were all zero in her swap, so R armed nothing. On the image `make demo-mars` builds, in the castle's save room, with real keys (`heroes-mars`): R then B fires a diffusion missile (type 13; type 10 on the vanilla demo, where the check first writes her a kit, because New gives her only the beam there), her count goes 10 to 9 and the HUD's word follows; R then B in the ball lays a power bomb, count 10 to 9, the blast starts 128 frames after the check's mark (140 after laying in `samus-weapons`, Fusion's own figure) and lasts 124. `samus-weapons-mars-demo` compares frames to appear, type, distance a frame and every drawn tile and palette row with the same weapon on the station. VERIFIED. |
| "Bombs were corrupted and non effective" | **Repaired** | Cause: Fusion's common sprite sheet and its palette rows were never brought to Aria, its particle step never ran, and the hit step knew no explosion. A bomb is drawn from its own tiles, goes off on the station's frame (80), throws her up (the bomb jump) and hurts a zombie within 16 px (`samus-weapons*`). On the demo image the bomb is laid and gone again after its time (`heroes*`). VERIFIED. |
| "Screw attack appeared but with funky graphics, but didn't seem to deal damage" | **Repaired, with a figure of our own** | Cause: her arm cannon strips were read from the wrong fields and her second palette row was never loaded; contact hurt her and not the enemy. The strips in VRAM equal the bytes Fusion's own graphics record names on every compared frame and the palette row equals the station's; contact hurt a zombie with no hit on her in the pose (`samus-weapons*`). The pose is reached with real keys on the demo image (`heroes*`). VERIFIED. The damage of a contact (850 a contact, at most once per 8 frames per enemy) is a provisional figure, not Fusion's rule (Fusion kills weak enemies outright and does nothing to bosses): a decision for the lead. |
| "Samus's weapons don't function in the castle except for the Beam" | **Repaired** for missiles, bombs, power bombs, the Screw Attack and the charged shot with its flare. **Open**: Speed Booster and shinespark contact, the wide, wave and ice shots one by one, super and ice missiles (same code path, INFERRED, not run); ice does not freeze; the power bomb's blast is a brightened screen, not Fusion's growing ellipse. |
| "Soma has no end lag when swiping the knife while walking, he continues walking in a funky kinda moonwalk" | **Repaired** | Cause: the unit moved him 1.5 px on every frame of a swing. Now the walk slides to rest (Aria's 0.25 px a frame less), he stands until the swing is over and walks again the frame Aria does. `soma-combat` compares displacement, body tiles and the blade's entry with Aria's own Soma on every frame of 14 Knife blocks (and timing for Broadsword and Spear), on vanilla and mars-demo. On the demo image: 6.75 px in the 29 frames after B with LEFT held (5.25 px of slide and one frame of walk before the press counted), then 12 px in the next 8 (`heroes*`). VERIFIED. |
| "Trying to fire a red soul in the station fired a missile instead" | **Repaired for the soul a new Soma has; open for every other soul** | UP+B threw Fusion's missile and spent one of Samus's. Now the red soul of his record is thrown: the Winged Skeleton's spear, with Aria's graphics, cost and flight, compared with Aria frame by frame (`soma-combat*`). On the demo image: a spear on screen for 19 frames, no projectile of Fusion's, Samus's missiles 10 before and after (`heroes*`). VERIFIED. Any other red soul, or none, does nothing and costs nothing. The spear was never run against a Fusion enemy, block or hatch (INFERRED working). |
| "his MP count still corresponded to missiles" | **Repaired** | The number fell 5 a missile and never came back. Now a throw costs Aria's 12 MP and MP comes back 1 every 64 frames up to his maximum, the period measured in the castle in the same run; the HUD changes with his MP and not with Samus's missile count (`soma-combat*`). On the demo image: MP 80 to 69 across a throw (12 off, 1 back), the HUD's mailbox 69 (`heroes*`). VERIFIED. |

The two provisional rules of the directive (Readings, not the lead's words) as built:
- *Nothing a hero collects is lost.* In the castle, what Samus collects stays in Soma's block and is written with
  Aria's slot; hearts refill her missiles and potions her energy. On the station, a tank Soma touches changes Samus's
  kit through Fusion's own code and her record is written at his exit or save; X parasites and recharge pads refill
  him. VERIFIED by `samus-life` (F) and `soma-life` (R), each with stand-ins: words written as the game's code writes
  them, a poked pickup, a stand-in recharge pad. The verification then met real ones (section 7.6): Soma a real
  recharge room, a real yellow X and a real power bomb tank (it went to Samus's kit and her record); Samus a real
  level-up (Soma's maxima rose, hers did not), a Potion from ITEM USE (her energy 40 to 99) and, in the
  orchestrator's own run, a Merman's soul from a kill (Aria's own soul box, then Soma's). **Still collected by nobody:
  a heart, gold or an item as Samus (she cannot break a candle: section 5), a green or red X as Soma.**
- *The screen shows her own figures.* VERIFIED by `samus-life` (A, B) and looked at (section 7.4). The pause screen's
  SOUL SET, EQUIP, ITEM USE and ABILITY pages were opened by the verification (clean; they act on Soma's data);
  CONFIG and ENEMY were not.

## 2. The demo's links and each hero's route

`crossings/links-demo.json` (`"rules": "world"`) has one boundary, both ways:

| Exit | Arrival |
|---|---|
| `fusion/md-s1-elev-s1` (Sector 1's elevator, ridden UP from room 1/41) | `aria/bound-00-04-left` (the castle's transition room `00-04`, left edge) |
| `aria/bound-00-04-left` (`00-04`'s left door) | `fusion/md-s1-elev-s1` (the ride down into 1/41) |

`python3 tools/world_links.py check crossings/links-demo.json` passes with one orphan warning (the Main Deck end of
that elevator is unlinked). The links of before stage 4 are kept as `crossings/links-statue-loop.json` for the
`adventure*`, `mars-open` and `samus-weapons*` checks.

- **Samus**: 1/41, RIGHT through the navigation room 1/2 to the save room 1/1 and its pad; back, onto the platform,
  UP: `00-04`; RIGHT into `00-05` (the wooden door opens as she comes in), through the pool, the save room `00-36`
  and its statue; **back** (the verification's route; the integration's keys arrived from one starting pixel only):
  LEFT into `00-05`, a short hop over the low wall at the top of the steps, LEFT along the pool's floor, a jump out at
  its left wall, LEFT against the wooden door, which opens and walks her into `00-04`; LEFT out of its door: the ride
  down into 1/41. VERIFIED by `heroes` and `heroes-mars`, walked with real keys from New, twice (after the statue's
  save and after a restore).
- **Soma**: `00-00`, `00-03`, `00-05` (down to its lower floor), `00-36` and the statue; back through `00-05`'s wooden
  door into `00-04` and out: 1/41; the navigation pad jumped; the pad of 1/1; back, a jump onto the platform, UP: the
  castle. VERIFIED the same way.

Black at the crossings, deaths and Continues of both checks: 17 to 31 frames each (the budget is 60).

## 3. The native records

Unchanged since stage 3. Each engine's hook unit writes its own hero's record at an exit and at a save and applies it
at an arrival (`src/fusion/crossing.c` `native_store` / `native_apply`; `src/aria/crossing.c` `soma_native_store` /
`soma_native_apply`; compiled out by the test define `AOF_NO_NATIVE_RECORD`). Stage 4 added two writers of the same
records: a castle statue first heals her (`VISITOR_STATUE`, called before `VISITOR_RECORD`, `src/aria/crossing.c`), and
the Soma unit writes **Samus's** record at his station exit or save when he changed her kit or it was already valid
(`src/soma/life.c` `soma_life_store`, the same format as `native_store`, writer byte 0xF0). The records roll back with
the checkpoint: after a statue save on the demo image Samus fired a missile and a power bomb, died in the castle, and
stood at the statue with 10 and 10 again. VERIFIED (`heroes`, `heroes-mars`).

## 4. Checks

`make test`: 164 unit tests and 115 emulator checks (86 before stage 4, 102 after the integration, 106 with the
verification's two new checks on two bases, then on 2026-11-12 `soma-knock`, `soma-hatch-mars-demo`,
`samus-door-hit-mars-demo`, `soma-abilities-mars-demo`, `soma-moves-mars-demo`, `samus-candles-mars-demo`, `samus-damage-mars-demo`, `samus-stairs-mars-demo` and `samus-speed-mars-demo`). The stage 4 checks, all on vanilla and at least one MARS base, each with
a mutation that was run again after the merge (sections 7.3 and 7.6):

| Check | What it proves | Compared with |
|---|---|---|
| `heroes`, `heroes-mars` | On exactly the images `make demo` and `make demo-mars` build (`image_sha1` in the summary). Session S (Samus): New, station save, the castle and back, Fusion's death and the restore on the pad, the castle again, statue save (it fills her), soft reset, Continue; then **her arsenal in the castle with real keys, her own death there and the save's figures back, her walk back from the statue through the wooden door and onto the station**. S2: power cycle, Continue. Session M (Soma): New, statue save, onto the station, **his swing held on the ground, his red soul for his own MP**, station save, the castle, Aria's death and the restore on the station's pad, **his death on the station (the room made cold by a poke) with Aria's death frames and the restore**. M2: power cycle, Continue. Every frame judged (no front end of either game, GAME OVER black); every chip store owned. The steps in bold are the integration's. Since 2026-11-15 also what she owns (MARS's PermanentUpgrades) is the same after the soft reset's Continue, her death and the power cycle's Continue as at the statue save; mutation `no-owned`. | Marks carried across; the kernel's records on the chip; Aria's own HUD palette row. |
| `samus-weapons`, `samus-weapons-mars-demo` | Missile, charged shot, bomb, power bomb, Screw Attack: timing, types, counts, every drawn tile and palette row; each weapon hurts zombies; full speed; no entry dropped. Built on the links of before stage 4 (its rooms are the tube room and `03-23`). | The same weapon used by the same Samus on the station in the same session. |
| `samus-life`, `-mars`, `-mars-demo` | Her death frame for frame, her HUD and pause screen, the hit scale, what she collects, the statue. | Fusion's own death on the station; Aria's HUD for Soma at the same figure; a zombie's hit on Soma in an image without the hero units. |
| `soma-combat`, `soma-combat-mars-demo` | Swing (displacement, body tiles, blade), the spear (entry, matrix, pixels, colours), MP cost and regeneration, nothing of Samus's armed or fired. | Aria's own Soma in the castle, measured first in the same session. |
| `soma-life`, `-mars`, `-mars-demo` | The hit's own damage, the flinch, the death (now killed in the middle of a swing), refills, Samus's kit in her record. | Fusion's stat table read from the ROM; Samus in the same room; on vanilla Aria's own hurt and death frames. |
| `samus-walls-mars-demo` (2026-11-13) | At 00-35's breakable wall: her beam takes it in the same four hits as Soma's swings (one HP each, the last at HP 0), one hit a shot and at least three frames apart, each hit putting the same debris into Aria's pool as his, opening the same boxes of Aria's box bitmap and setting the same broken-wall bit; the unit counts one wall. Mutations `none` and `burst` fail it. | Aria's own Soma breaking the same wall in the same image. |
| `samus-breakables-mars-demo` (2026-11-13) | The castle's other breakables, in the two rooms the lead named: 00-05's soul canister (a pickup, gated on its own update) and one of its wall torches, then one of 09-10's large candles. Each is walked up to and attacked until it breaks; the entities her breaks leave in Aria's pool are the same kinds his leave, and the unit counts them. Mutation `none` fails it. | Aria's own Soma breaking all three in the same image. |
| `samus-water-mars-demo` (2026-11-13) | In 00-05's pool: without the Gravity Suit her feet rest within 6 px of floating Soma's and clear of the floor, landing sinks her 3 to 14 px and she returns, she walks and jumps from the water; with the suit she rests on the floor where Soma with Skula does. Mutation `none` fails it. Since 2026-11-15 also Fusion's underwater physics (`m5-samus-water.md` 5): slowed on the water without the suit, with exactly Fusion's underwater set, never slowed with it, no Fusion water effect; mutation `noslow`. | Aria's own Soma in the same pool in the same run, floating and with Skula equipped; for the physics, the land set Fusion's own routine wrote in 00-04 in the same run. |
| `samus-speed-mars-demo` (2026-11-12) | In 00-03 Aria at full speed while she stands and at least 55 % (beams) and 60 % (missiles) while she fires; each cut's own cost (Fusion's projectile step, her HUD counts, the swap, the cell lookups); the swap's short path leaves Aria's sprite buffers exact on every swap of a phase; her count entries as Aria's routines make them. Mutation `old` fails it. | Aria's own frame counter; Aria's own digit routines in the same session (test switch); Aria's own frame-start pattern. |
| `samus-cells-mars-demo` (2026-11-15) | Her cell reader gives Aria's own lookup's byte and flips for every cell of fourteen rooms and the two cells around each; flipped slopes and the block bitmap are met; her play's lookups go through it. Mutations `noflip`, `noblocks`, `own`. | Aria's own routine (cvaos sub_08001A00), called on the same cell in the same frame. |
| `samus-stairs-mars-demo` (2026-11-12) | Up and down `00-00`'s stairs her feet are Soma's at each x, with no mid-air frame, no step back and her full speed; her shinespark into them ends into a run at the station's speed that carries on past their top. Mutation `nosnap` fails it. | Soma on the same stairs in the same image; Fusion's own spark at 1/41's slope, measured in the same check. |
| `samus-damage-mars-demo` (2026-11-12) | Aria's damage number for her hit is the HP it took (51 for her MARS beam), not 1. Mutation `one` fails it. | Soma's own hit in the same image: his number is the HP his hit takes. |
| `samus-candles-mars-demo` (2026-11-12) | Her beam breaks the candle of `00-03` (twice) and the money at full missiles is collected. Mutation `none` fails it. | Soma breaking the same candle natively in the same image. |
| `soma-moves-mars-demo` (2026-11-12) | His back-dash, slide and Hippogryph on the station: each frame's speed, the animations and their lengths, the sound, the back-dash's jump, the slide not cancelled, the afterimages. Mutation `old` fails it. | Vanilla Aria of Sorrow itself, every ability soul given, measured first in the same run. |
| `soma-abilities-mars-demo` (2026-11-12) | New as SOMA on the demo image holds the 100% start's souls, and Aria's own back-dash and double jump work with them; New as SAMUS leaves Soma's block as Aria's new game; on the station his double jump comes from his record and he climbs out of room 1/0. Mutations `grant-only`, `no-start`. | The data file's bytes; Aria's own engine in the castle; the room's geometry (the survey's trap). |
| `samus-door-hit-mars-demo` (2026-11-12) | On the `make demo-mars` image: Samus through `00-06`'s right-hand door into `00-09` and back is not hit, stays in the room she entered, and on the first frame of each room her hurtbox is on her slot. Mutation `stale` fails it. | Soma, the native player, through the same door in the same image (his box and no hit). |
| `soma-hatch-mars-demo` (2026-11-12) | Soma stopped inside a closing hatch by real keys, and put inside one: never lifted, out by the nearer side of the shut hatch, then free to walk. Mutation `lift` (the old landing code) fails it. | Samus put inside the same closing hatch in the same image (from 975 she leaves left, from 1000 right). |
| `soma-knock` (2026-11-12) | A hit in mid-air: Aria's knockback frame by frame (animation, sideways and first vertical speeds, the landing's animations, lengths and slowing), facing kept; from behind animation 16 and pushed forwards. On the ground: the walk runs out, no push. Mutation `air-flinch` (the old flinch everywhere) fails it. | Aria's own Soma hit in mid-air and on the ground in `00-03`, measured first in the same run; the hit from behind against the measurement recorded in `m5-station.md`. |
| `hero-sound-samus`, `-mars`; `hero-sound-soma`, `-mars`; `hero-sound-native`, `-mars` | Each visitor's sounds start with the hero's own headers on the host driver, on the frames and for the lengths the hero's own world has; the host's music and effects are byte for byte undisturbed; the native hero's driver RAM is identical with and without the hero units. | The station (for her) and the castle (for him) without hero units. |

| `samus-events`, `samus-events-mars-demo` (verification) | On the demo images from New: while Aria holds its hero at `00-05`'s wooden door she is drawn on every frame and no entry of Soma's is shown; the saving of the verifier's speed repair (her update's mean cost, judged; the speed itself is recorded, not judged, because it is not yet full). | The image as stage 4 was merged; the unit's own test switch. |
| `soma-carried`, `soma-carried-mars-demo` (verification) | On the demo images from New: Soma stands (not falls) through an elevator ride and on a pad; a pad that takes him mid-swing ends the swing; UP+B on the platform fires nothing of Samus's; no walking on the spot through a door. | Aria's own standing Soma in the same session; Fusion's own Samus through the same door. |

The stage 3 checks (`samus-in-aria*`, `samus-in-aria-edges*`, `samus-native-*`, `samus-soma-flag`, `soma-visitor*`,
`soma-elevator*`, `soma-native*`) all pass; `samus_in_aria.py`, `samus_edges.py` and `soma_visitor.py` were changed by
the builders to the new rules (gold kept, 40 off the word is 40 energy, the statue heals her, MP regenerates).

## 5. What does not work, or was not done

**Not run at all, by anyone:** hardware; a real BIOS; sound by ear; bosses and multi-part enemies against either
visitor; the bare `mars` base with the new demo world (the unit checks on `mars` pass; the `heroes` checks run on
vanilla and `mars-demo`); busy rooms for speed; FILE 2 with the other hero in `heroes`.

**Repaired 2026-11-13: "Samus can't break hidden walls in the castle"** (the lead's second report). A breakable wall
is a special object with HP 3 whose solid boxes live in Aria's box bitmap; her weapons now take one HP a hit with
Aria's own sound and run its own break path on the fourth (one pass over the room's slots for candles and walls together), so the same boxes open and the same broken-wall bit is set
(`m5-samus-walls.md`; check `samus-walls-mars-demo`, mutation `none`). VERIFIED on 00-35's wall; the other 17 are
INFERRED from the same hitbox rule. Soul canisters are a different entity and are still not broken.

**Repaired 2026-11-13: "No water collision or gravity suit interactions"** (the lead's second report; the rule of the
same day). Aria's water measured on its own hero first, then built into the collision bridge: without the Gravity Suit
she rests on a line 22 px under the surface (9 px of her above it, as Soma's head is), sinks 8 px when she lands on it
and rises back, walks and jumps from it; with the suit water is air to her and she walks the pool's floor, where Soma
with Skula walks. `m5-samus-water.md`; check `samus-water-mars-demo`, mutation `none`. VERIFIED. Not done there:
Fusion's own underwater physics (slowed movement) are not switched on, there is no splash or sound, and a jump within
about 10 px of 00-05's one-way platform edge is cut short by that platform (found, not repaired).

**Repaired 2026-11-13: "Samus's damage values still have no stat scaling and don't seem to respond to enemy Def
stats"** (the lead's third report). Her hit handed Aria an attack computed backwards from the damage it wanted, which
cancelled the enemy's defence out exactly; it now hands over her weapon's own attack and lets Aria's own step take the
defence off (`m5-samus-castle.md` 6). Measured: attack 51 takes 50 from a defence of 1 and 1 from a defence of 100.
Check `samus-damage-mars-demo`, mutations `one` and `nodef`. VERIFIED.

**Repaired 2026-11-13: her shots pass through the castle's walls** (the lead's rule: Wave through, the rest stop,
the hit still counting). Her projectiles ask a third clipdata routine (`ClipdataProcess`, 0x08068BC0) that was not
gated, so they saw air everywhere; gating it was the whole fix for the stopping, which the lead confirmed in play
("Wave beam passes through, but contacts the wall when disabled") and a per-shot measurement then showed (with Wave
her beams leave the room, without it they end at the wall's face). The claim the same day that they still did not
stop was a bad measurement: one number over a whole phase, which caught Wave shots still in flight from the phase
before. What was really missing was the second half of the rule, since a stopped shot dies in the frame it arrives
and the pass looks once a frame: a wall now counts its sources with a margin of one frame's flight, so a stopped shot
takes its HP too (four hits with Wave cleared, as Soma's swings). `m5-samus-walls.md` section 5; check
`samus-walls-mars-demo` session W.

**Repaired 2026-11-13: soul canisters, wall torches and the Top Floor's large candles** (the lead's third report,
"Samus still can't break canisters" and "couldn't break some larger candle types in Top Floor", and their fourth,
"Flames in merman room by canister still not breakable"). A canister is a room entity of type 4, a pickup, so it sits
in Aria's pool of slots 0x49-0xCF and not in the room-entity slots the breakable pass walks: its own update is gated
instead (`samus-aria-canister`). Torches are special object 15 (357 of them in 74 rooms) and the large candles object
14 (374 in 144 rooms); both ask the same drop routine a candle does, and both are branches of the one pass now
(`m5-samus-walls.md` 6). Check `samus-breakables-mars-demo`, mutation `none`. VERIFIED.

**Repaired 2026-11-13: "Breakable walls break now but there's no sound of them cracking or any indication that the
initial hits do anything"** (the lead's fourth report). One shot took all four of a wall's HP, a hit a frame, so its
three cracks fell inside four frames; a hit is now counted once per shot, per blast and per contact, and each hit
makes Aria's own debris (`m5-samus-walls.md` 7). Measured: her hits land on frames 13, 18 and 24 where they used to
land on 13, 14 and 15. Check `samus-walls-mars-demo`, mutations `none` and `burst`. VERIFIED.

**Repaired 2026-11-13: "Soma's level and stats under her name" and a first "access to Samus's pause menu from
castle"** (the lead's second report, piece 5 of their order; they asked for the pause menu next on 2026-11-13). The
status page's four stat rows and the ATT and DEF beside them are Soma's and say nothing about her; while she plays
they now hold twelve of her own abilities, three letters each, from Fusion's own equipment words, with dashes for
what is switched off (`m4-samus-life.md` 5). Her level and EXP stay Aria's: one level is the party's (decision H2).
A marker of ours walks the twelve with LEFT and RIGHT and **SELECT switches the one under it** on or off, which
Fusion's own menu cannot do in play (its status screen only draws; the toggles are in its debug menu).
Check `samus-life-mars-demo` B (it pokes a mix of her words, reads the rows off the page and switches two abilities
off with SELECT), mutation `no-menu`. VERIFIED.

**Repaired 2026-11-15: "Samus still falls through when she tries to walk on" the vertical gears** (the lead's
report on the image of 9d94e36). Fusion takes a hero standing on a one-way surface to be *inside* it, and asks
for mid-air, when the row one sub-pixel above her feet answers one-way as well (mf
`SamusCheckWalkingSidesCollision`, read). The pixel of grace added above every surface the day before was
therefore the fault: every frame she walked on the gear took her off the ground, and a one-way surface is landed
on only by crossing its top, so she slid down the inside of the gear and out of the bottom. The grace is gone,
and what it was for -- her foot edges reading air on a convex arc -- is answered where Aria answers it, at her
centre, the one x its own hero asks about (`m5-samus-castle.md` 29). Measured: she walks 75 px and 63 px across
the gear with **0** frames off the ground and her feet **0.00 px** off the circle, and she sinks 0.0 px walking
along a Garden platform. Check `samus-shape-mars-demo` (walks, mutations `grace` and `edges`) and
`samus-plats-mars-demo` session D (mutation `grace`). VERIFIED.

**Repaired 2026-11-15: "sometimes they don't damage if entering while spinning"** (the lead, of Aria's spikes,
on the image of 6bfaab0). Her hit pass holds Aria's invulnerability counter of the player (slot 0 +0x1E) at 2
while she is Screw Attacking, shinesparking or boosting, so that Aria does not take her contact with the enemies
those poses hurt -- and the spike's hit goes to the same `DamagePlayer`, which refuses while the counter is up.
Measured on room 159's spike floor: twelve hits made due while she was Screw Attacking cost her **80** energy,
where the repair costs 40 an hit. `weapons.c` now says at WPN+0x3F that the counter it raised is its own (it
never lowers a longer count, which is Aria's own invulnerability from a real hit), and `spike_check` puts the
counter back to what was under it for the hazard's own call. Check `samus-spikes-mars-demo` (the fourth probe),
mutation `screw`. VERIFIED.

**Repaired 2026-11-15: "Garden platforms still moderately intangible", "a short hop on the platform while the
platform is travelling up" and "Samus's feet are too low on the bell compared to Soma's"** (the lead, two
reports). Two faults, both about Fusion's one rule for landing on a one-way surface -- it lands only by
**crossing** the surface's top, where Aria holds a hero whose feet are in the object's own window however they
got there. A platform rising into her is no crossing, so a short hop on one ended with her sinking through all
twelve pixels of it (four of six taps of A, measured in 05-01); and the bridge's answer for an air point, which
is what Fusion re-probes to place her, skipped the cells a standable object hangs in, so a real fall onto one
answered the top of Fusion's own 16 px block -- on the Chapel's bell that is **ten pixels inside it**, where
Aria's own hero stands on its top. The second showed only with the Gravity Suit, which is why every earlier
measurement missed it. `plat_catch` supplies the crossing and the air point's walk no longer skips a box.
Checks `samus-plats-mars-demo` (the bell fall in N and S, session D's hops and its walk), mutations `nocatch`,
`skip` and `grace`. VERIFIED.

**Repaired 2026-11-15: petrification** (the lead: "I also want to get petrification working as well"; and the
older "the cockatrice attack doesn't paralyse Samus"). Aria sets a status bit of its own (0x02013270 bit 2) and a
counter (0x02013276, 15 from the table at 0x080E1338) when a gaze lands; its hero's update turns that into his
stone state and its status step takes the buttons pressed off the counter. life.c put Soma's ailments back on
every hit, so the bit lasted one frame for her, and both halves of Aria's own handling are in his update. Now the
ailments stand while she plays, she is given no keys while the bit is set, she is greyed in the two rows her body
is drawn with, and `stone_check` runs Aria's own rule for ending it (the same mask and counter, its own song) --
not Aria's step itself, which also regenerates MP, which is her missile count. Measured in 06-10: mashing frees
her in 26 frames and Aria's own hero in 26. Check `samus-stone-mars-demo`, mutations `none` and `wipe`.
VERIFIED. m5 37.

**Repaired 2026-11-15: the 16 px hole in 06-10's floor** (m5 17's open repair). Aria's own hero crosses it on a
foot 12 px wide; her footing is decided under her centre, and Fusion's own foot edges land half a pixel inside a
hole of two of Aria's cells. The one answer Fusion gets for the probe under her feet is widened to x +- 8, her
own half-width rounded out; `floor_solid_px` is untouched. Measured: she crosses to x 242.5 with 0.00 px of dip
where Aria's own hero crosses with 0.00. Check `samus-shape-mars-demo` (both heroes walked at the hole),
mutation `nofoot`. VERIFIED. m5 38.

**Repaired 2026-11-15: each enemy's own hitbox** (the lead, of the 16 x 32 box every entity was given:
"Yes, I've noticed that and it does seem important"; it is also the lead's older "Weird interaction with Graham
hitbox. He was hurtable right when his fight started, but then not after"). What the player's attack may reach
is the entity's own box, the second four bytes of its entry at 0x03001A58 + 8 * ent[0x73], laid out from
+0x42/+0x46 and mirrored by +0x58 bits 6 and 7 (cvaos sub_08041BDC through sub_080417A0, read). Measured: 00-10's
240 HP enemy is 44 x 52 where she could reach a 16 px column of it, 00-05's flyers are 4 x 4 where she could hit
them from 28 px away, 00-09's sits 15 px below the box it was given, and Death's scythe is 16 x 16 at its own
place -- she had never been able to touch it. New check `samus-boxes-mars-demo` (every live enemy's box against
Aria's own, and a beam at a height only its own box holds), mutation `box16`; `samus-bosses-mars-demo` now judges
that her fire takes HP off Death's scythe. Graham's own fight was not reached, so his case is inferred from the
mechanism, not measured. VERIFIED. m5 36.

**Repaired 2026-11-15 by the lead's decision ("Let her grab them"): "Yatsustsuna check in Corridor didn't allow
a Samus ledge grab"**. Fusion grabs a ledge only where the block carries its solid flag, which a one-way block
never does in either engine, and the castle's thin walkways and perches are mostly that kind: measured, 11 of 12
drops past 00-05's full-block ledge grabbed it and 0 of 9 past its solid-topped one. `ledge_catch` asks Fusion's
own four questions again after its collision with Aria's one-way **terrain** counted as solid (never a standable
object, the shape or the water's line) and sets the pose Fusion would have set. Check `samus-ledge-mars-demo`,
mutation `oneway`. VERIFIED. m5 33 and 35.

**Repaired 2026-11-15: "his body was vulnerable during phase 1 when only the scythe should be vulnerable until
phase 2"** (the lead, of Death). Aria's collision step, which every enemy update calls, skips an entity before
any box is tested when its byte +0x72 has bit 2 set (vanilla 0x080421AC, read); nothing of ours read that bit,
so her shots hit whatever had HP. Measured in room 157 with his fight running: his body holds the bit for the
whole first phase and his scythe drops it after his entrance, and firing upward under him used to take 34 hits
and 92 HP off his 2444 -- which is also why he had no second phase (`m5-samus-castle.md` 30, 28.3). Her hit pass
now reads the bit. Check `samus-bosses-mars-demo` (his first phase, mutation `any`). VERIFIED. Still ASSUMED
there: the 16 x 32 px box the pass uses for every enemy, where Aria gives each its own.

**Repaired 2026-11-15, the lead's six "Yes" of the evening** (`m5-samus-castle.md` 41-45): her shot graphics now
follow a beam or missile picked up in the middle of a room (41; `samus-beam` also read the wrong tiles since
section 25 moved them, and reads hers again); poison drains her energy (one each 15 frames of Aria's own 600-frame
clock, never her last) and curse takes her missile button for as long as Aria's curse lasts, and both now end --
before, nothing counted them down for her (42, check `samus-ailments-mars-demo`); Aria's own splash and its sound
when she goes into and out of water (42.3); she hangs 34.75 px below every ledge's top, as Fusion hangs her from
its own, where Aria's 8 px cells left her 8 px off on an off-grid ledge (44). **Measured, not repaired:** the
slowdown running with the full beam fired every 4 frames among enemies (74 % in 00-03, 68 % in 00-06; 100 % with no
enemies or no firing; 43); the railings, where Aria draws its own hero's weapon behind them too (45); grabs that
let go at once, not reproduced in sector 0's 87 measured grabs (44). Fusion's underwater slowing stays off, by the
lead's decision of 2026-11-13 (42.4).

**The lead's three answers of 2026-11-15, night** ("Same as Soma", "Fusion's underwater physics", "Yes"): the
railings stay as Aria draws its own hero's weapon (closed); curse blocking power bombs is confirmed; and **Fusion's
underwater physics are on in Aria's water**: the water question of Fusion's physics routine is answered from Aria's
water cells inside her swap, so without the Gravity Suit she is slowed exactly as in Fusion's water and with it she
is not; Fusion's own splash and bubbles stay off, Aria's splash is hers (`m5-samus-water.md` 5, check
`samus-water-mars-demo`, mutation `noslow`). The heroes walk to the statue now jumps out of 00-05's pool with A held
when she is slowed. VERIFIED.

**The slowdown pass, 2026-11-15, night** (`m5-samus-speed.md` 10): running and firing her full beam at its fastest,
00-03 went from 72 % to 85 % (mean of three entries) and her update while firing is about 8 scanlines cheaper in every
room. Cut: Aria's cells read directly instead of through Aria's routine (about 550 cycles a call; check
`samus-cells-mars-demo`, every cell of fourteen rooms identical), the hit pass's and breakables pass's slot walks and
box loop from IWRAM, the swap's refill from IWRAM. **Not repaired:** among 00-06's skeletons she is still at about
70 % while firing that fast (Soma at 100 %); what is left is the swap and Fusion's own projectile and movement code
(10.5 lists what each further cut would take). VERIFIED.

**Repaired 2026-11-15 by the lead's decision ("vanila's one shot restore from room entry"): "No functioning
suspend feature".** SLEEP is allowed in the adventure again: it writes the file's live copy, where vanilla keeps
its own suspend, the kernel records a one-shot suspend (directory flags bit 3, and bit 4 for the engine), play
ends at the kernel's screen, which reads SUSPENDED, and Continue consumes the record and enters the engine with
the new entry kind 0x7FFD, which loads that live copy. The checkpoint is untouched: a death after a resume, or
the next Continue, is the checkpoint as before. Check `aria-checkpoint` sessions G and H. VERIFIED. m5 39,
m1-front-end.md 2 and 5, m1-aria-track.md 12.9 (withdrawn). The paragraph below is what stood until then.

**Found, not repaired (2026-11-13): "No functioning suspend feature".** Aria's own suspend is the SLEEP entry of the
pause menu, and this image refuses it on purpose: the slot it writes is the save layer's live copy, and it returns to
the title (`src/aria/patches.json` "sleep-refused", `m1-aria-track.md` 11.1). Measured against plain vanilla Aria the
same day (`tools/spikes/samus-menu/sleep_vanilla.py`): vanilla refuses it too in the first room, but with its own
message, "Cannot save until you have saved once in a save room", where ours says "It is not possible to pause at this
time" for either hero. Giving it back means deciding what a suspend is in the adventure (a checkpoint anywhere, or a
one-shot resume the kernel consumes as vanilla's is): a question for the lead.

**The lead's third and fourth play reports (2026-11-13)**, on the images of 50e5532 and of ca15d8a, in
`00-lead-directives.md` (its two newest sections). Still open from them: Graham can be hurt by her only as his fight
starts; whether the Top Floor's "very large triple candle" is one of the object 14s now broken
(`m5-samus-walls.md` 6, Not covered). Soma on the station: Hippogryph does not stop at ceilings and gets no refresh
in mid-air (repaired 2026-11-17, `m8-soma-mode.md` 42); only Winged Skeleton of the red souls works there, no blue and no yellow soul (Skeleton and Succubus
tried); each hero's own pause menu in the other world is wanted (piece 5).

**The lead's second play report (2026-11-12)** lists 20 more faults and requests, in the lead's words, in
`00-lead-directives.md` (its newest section); they are not yet sorted into the list below. Taken up so far:
- **Repaired 2026-11-12: "Odd physics with hatch movement, I moved too quickly after a hatch and got trapped between
  and softlocked"** (Soma on the station). Reproduced on the MARS demo with real keys: the hatch he comes through
  closes over about 12 frames after the room appears and its blocks stay passable until it is shut; walking back at
  once (RIGHT for 51 frames from the room change into Sector 1 room 21, then nothing) stops him at x 967, inside it.
  When it shut, his landing code lifted him out of the solid block upwards, up to 16 px a frame, on through the wall
  above, to y 575: he walked inside the room's walls (looked at). Samus with the same keys never reaches the hatch
  in time (her start is slower and her arrival 3 px further in); put inside it she is never lifted and leaves by the
  nearer side of the block (measured: from x 975 she walks out left, from 1000 she is pushed out right, through the
  door). Now his body's middle inside a solid block puts him just outside it on the nearer side at the same height
  (`soma.c`; Samus's code is untouched). Check `soma-hatch-mars-demo` (the real-key case, Soma and Samus each put at
  1000, Samus at 975; mutation `lift` fails it). VERIFIED. Walking or dashing into a closing hatch while still
  moving was never a trap (his wall probe pushes him out; a back-dash carries him through the door): measured.
  Not done: the vanilla and bare `mars` bases were not run for this (the unit's other checks were, all bases); a
  vertical hatch or a shut hatch against a wall on both sides was not met.
- **Repaired 2026-11-12: "Samus seems to take damage and be knocked back immediately upon entering the transition,
  even though there's no enemy there"** (Samus in the castle). Reproduced on the `make demo-mars` image: New as Samus,
  the real ride into `00-04`, `00-06` by Aria's room request, RIGHT into `00-09`. On the first frame in `00-09`, still
  in Aria's room change (state 3), Aria's HP word fell 99 to 90 (Aria's red "9" drawn at her place) and her unit gave
  Fusion's knockback the next frame. Cause, measured: Aria's enemies run on through a room change and test the player
  hurtbox (IWRAM 0x03001A50); her update returns early while the game is not in play, so her box stayed on the screen
  place she had at the right edge of `00-06` (x 237 to 249), which in `00-09` is the armour figure standing on the
  right of the first screen. Native Soma, same image and keys: his box moves with his slot on that frame (x -3 to 9)
  and he is not hit. Now her update has Aria's own routine put the box on slot 0 on the frames it returns early
  (`samus.c`). Suspects ruled out: enemy slots left over from the old room (the new room's were in place), her HP word
  put back at the arrival and read as a drop (the drop was Aria's own damage, the put-back flag clear). Check
  `samus-door-hit-mars-demo` (both ways through the `00-06`/`00-09` door, Soma as the yardstick; mutation `stale`
  fails it). VERIFIED. Item 5 below is INFERRED to be this fault at `00-09` (same door, first lit frame, the same 9
  energy); her arrival 1 to 3 px inside a door is unchanged. Other doors were not walked for this; the repair is not
  door-specific.
- **Measured 2026-11-12, no fault of ours in the castle: "Soma's backdash in the castle is pretty broken too. There's
  no sound, you can't jump cancel it, and the animation is missing something".** Plain vanilla Aria of Sorrow (the
  user's ROM, New, the opening played) against the `make demo-mars` image (New as SOMA), Soma in `00-00` at x 200
  facing right, the same keys (`tools/spikes/backdash/`). A new Soma has **no back-dash at all, in vanilla too**: Aria's
  ground back-dash needs ability soul 0 (owned in the low nibble of 0x02013392, switched on by bit 0 of 0x02013396), a
  new game has every ability byte 0, and L (the ability button, 0x0200 in both) does nothing; tried from a stand, held
  20 frames, with a direction, and every 160 frames along `00-00`, `00-03`, `00-05` in both images. With that soul
  given in both (a poke), the back-dash is the same in both, frame by frame, in five trials (from a stand; A at frames
  3, 8 and 14; straight after a walk): 43.1 px back, animation 21 for 27 frames, the same sample on the dash
  (0x0838A970), A cancels it into a jump on the frame pressed, and the same afterimage trail (looked at side by side,
  `build/backdash/side-by-side.png`). Only the room's other actors differ (vanilla's opening leaves its own). VERIFIED.
  **Reading (not confirmed):** the three faults the lead names are the station's back-dash (granted to the visitor,
  `SOMA_VISITOR_ABILITIES`): it draws the walk stop instead of Aria's animation 21 and its trail, has no sound (below,
  "Soma on the station"), and ignores A until it ends (`soma.c` back-dash branch). Not repaired; the measured figures
  above are its yardstick.
- **Built 2026-11-12: "We'll test the rest of Soma's movement abilities once we get a 100% Soma to test".** New as
  SOMA in both demo images now starts with every soul owned once (55 bullet, 24 guardian, 35 enchanted, 6 ability) and
  every ability soul switched on. Data only: `seeds/soma-demo-100.json`, turned by `tools/build_combined.py
  --soma-start` into byte writes on his player block that the Aria unit applies after Aria's own new game, only when
  Soma is that game's hero (`layout.json` `front_end.demo_soma_start`; the Makefile's demo targets and the demo checks
  pass it, so `make demo` and the `heroes` checks still build the same image). Level, HP, MP, items and equipment stay
  Aria's new game (a Reading: the souls are what the lead asked to test). On the station his ability souls are read
  from his record as Aria reads them (owned nibble and switched-on bit, `hero.c`), on top of the visitor's granted
  back-dash and slide. Check `soma-abilities-mars-demo`: his block holds every byte of the data file and Aria's own
  back-dash (43.1 px) and double jump (two rises) work in the castle; New as SAMUS leaves Soma's block as Aria's new
  game; on the station, with his real record, he walks off the ledge of room 1/0 onto the platform 4 blocks below
  (where the survey caught him), climbs back with the double jump (up to y 484, the ledge is at 575), opens the hatch
  and walks out into 1/11 (looked at). Mutations `grant-only` (the station ignores the record) and `no-start` fail
  it. VERIFIED, MARS demo; the vanilla demo builds from the same data (not run there). Test arrival
  `s1-room0-ledge-test` appended to `crossings/fusion.json` (and its test-point row in `boundary-facts.json`). The
  `heroes` and `soma-carried` checks replay a castle route planned for a Soma without abilities: they now switch his
  ability souls off first (a poke, as Aria's soul menu can), so their routes and the station grant are as before.
  `make demo` and `make demo-mars` still build the images those checks test (SHA-1 equal).
  **The ability souls on the station, for the lead's testing** (Aria's bits 0-5; soul names INFERRED from DSVEdit's
  order, `feasibility-soma-in-fusion.md`):
  | Bit | Ability (soul) | On the station |
  |---|---|---|
  | 0 | ground back-dash (Grave Keeper) | works as Aria's since 2026-11-12 (below), granted to every visitor |
  | 1 | slide (Skeleton Blaze) | works as Aria's since 2026-11-12 (below), granted to every visitor (his way through one-block passages) |
  | 2 | double jump (Malphas) | **works from his record** (built here); its height is the study's figure (Aria's not measured), no sound |
  | 3 | (Kicker Skeleton) | not built: does nothing |
  | 4 | high jump (Hippogryph) | works as Aria's since 2026-11-12 (below), from his record |
  | 5 | (Galamoth) | not built: does nothing |
  Guardian and enchanted souls do nothing on the station; of the bullet souls only the Winged Skeleton's spear is built
  (unchanged, "Soma on the station" below). A Soma without the souls keeps the granted back-dash and slide (a decision
  for the lead: Aria gives a new Soma neither, measured above).
- **Built 2026-11-12: the station's back-dash, slide and Hippogryph copy Aria's** (the lead: "If you're working on the
  station backdash, it might be efficient to focus on the slide and hippogryph as well"; the blue movement souls are
  later). Measured first in plain vanilla Aria, every ability soul given (`tools/spikes/backdash/moves.py`; the song
  ids through Aria's music players): **back-dash** (L) 3.59375 px/frame on the press frame, 0.15625 less a frame (43.1
  px), animation 21 for 27 frames, Aria's song 169, A on any frame jumps out of it keeping its speed, which then runs
  out at 0.25 px a frame in the air; **slide** (DOWN+A) 3.125 px/frame, 0.09375 less a frame (53.6 px), animation 31
  for 33 frames, then crouched (DOWN held) or 10 for 6 frames, song 189, nothing cancels it (A with or without DOWN, a
  direction, L: tried); **Hippogryph** (ability soul 4: L in the air, or UP+L on the ground) 10 px/frame up on the
  press frame, then ordinary gravity (up to 216 px), animation 36 for 45 frames, then 12, song 186; **afterimages**
  on the back-dash and the Hippogryph (not the slide): copies of his body as it is now, one on even frames and two on
  odd ones, at places he stood 6 - frame/4 (down to 0) and 2 more frames back (a rule fitted to Aria's OAM, INFERRED,
  not Aria's code). The station now does all of this (`soma.c`, `soma_gfx.c`, `sound.c`; Hippogryph read from his
  record, `hero.c`; state at 0x03006140, section 6). Check `soma-moves-mars-demo`, Aria measured in the same run:
  every frame's speed of the six trials equal, the animations and their lengths equal, the sound on the press frame
  equal, the back-dash's jump on the frame pressed, the slide not cancelled, the afterimages within 2 px or a third
  of a frame's travel on frames 1-23 (0 frames off; mutation `old` fails it on 19 counts). Looked at: the back-dash
  with its afterimage on the station beside Aria's. Not the same as Aria, known: the station's OAM shows a frame after
  its state (Fusion's order, as for every picture of his); from frame 24 of a trail Aria keeps one copy a frame or two
  back where ours lies on him; Hippogryph is ASSUMED once a flight (Aria's flag read, not tried twice); steering
  during the Hippogryph and walking during the back-dash were not measured in Aria (the station steers in the air as
  in any jump, and ignores directions during the back-dash).
  **Repaired the same day, at the lead's word: the jump cut.** Letting A go while rising cut his rise to 1 px/frame on
  the station (ASSUMED since stage 2); Aria cuts it to 0.25 px/frame, then the frame's gravity (measured: -2.234 to
  -0.023 on the frame A is let go). Now the station's (`soma.c` CUT_VY): every jump of his that is let go early. And
  rising, Aria's animation 11 gives way to 50 on the frame his horizontal speed runs out (three back-dash jumps:
  frames 16, 18, 20); the station kept 11 to the top, now it switches too (`soma_gfx.c`; the other way, a direction
  pressed while rising with 50, was not measured and is not done). `soma-moves-mars-demo` compares the jump's
  vertical speed up to and including the cut frame and the switch (a back-dash jump with A on its 4th and its 15th
  frame); mutation `old-cut` fails it.
- **Repaired 2026-11-12 (the lead's order, piece 1): his fall at the top of a jump.** Measured in vanilla Aria
  (`tools/spikes/backdash/fall.py`: a held jump, jumps let go after 1, 6 and 12 frames, a double jump) and Aria's jump
  code read (cvaos 0x080193A8-0x080193FE): gravity 0.2266 px/f^2 while his vertical speed is under 0.125, 0.1016 once
  it is above; a second acceleration (Aria's player entity +0x54) added once the speed is above -0.25, growing 1/64 a
  frame up to 0.0625 (so the fall settles at 0.164 a frame); letting A go while rising sets it to -0.125 (with the cut
  to -0.25), holding A between -1.75 and 0.125 lowers it 1/32 a frame to -0.125 (a float at the top); 0 at a jump,
  -1/16 on the ground and at a knockback. The double jump starts at -4.125 px/f (the station had the study's -4.1).
  Animations: out of a rising one Aria shows 12 once he falls at 0.25 px/f (the station did at 0), and a double jump
  rises with its own animation 20. All now the station's (`soma.c`, `soma_gfx.c`; state at 0x03006174, section 6);
  the double jump also comes back on the ground, not only at a jump. VERIFIED by `soma-moves-mars-demo` (four jumps:
  the vertical speed on every frame until landing and the animations equal to Aria's in the same run; the back-dash
  jumps' animations now in full) and `soma-knock` (the knockback's flight: every common air frame's vertical speed
  equal, it was the first 8); mutation `old-fall` fails all four jumps. The rule as a whole is INFERRED: it reproduces
  every measured frame, but the second acceleration's own update was measured, not read. Not done: the station still
  moves him on the frame a speed is set (Aria from the next), so he lands a frame earlier from the same speeds; his
  terminal speed is still the ASSUMED 6 px/f; a walk off a ledge and the Hippogryph's fall follow the rule but were not
  measured.
- **Piece 2 (2026-11-12): "Movement directly following unpausing had Soma briefly slide across the ground".** Measured
  in vanilla Aria: Soma walking, paused (its menu), the direction let go, the menu closed: he slides 5.25 px to rest
  (1.5 px/frame, 0.25 less a frame) with the walk-stop animation, exactly as the station did. **Aria's own behaviour.**
  One frame differed: Aria's first frame back reads no key (with a direction held he slides one frame more, then turns
  or restarts); the station read it at once. Now it does not either (`soma.c`: a gap in Fusion's frame counter between
  his updates, without Fusion having moved him). Found with it and repaired: Aria's walk stop (25) holds its last
  frame about 87 frames and a walk starts from it at once (25, 26, 1); the station let it run out, so a walk started
  within about 1.5 s of stopping was drawn in the stop pose (`soma_gfx.c`). `soma-moves-mars-demo` compares the first
  10 frames back from a pause (speed and animation) with Aria's; mutation `unpause-keys` fails it.
- **Piece 2 (2026-11-12): "Soma's moves in the station seem quite loud compared to Samus".** Measured on the MARS demo:
  his jump and hers play at the same channel volume on Fusion's driver (68 and 65, envelopes 255, master volume 15; his
  is 67/65 in Aria too), but Aria's recordings are hotter: his jump sample's RMS is 64.1, hers 25.8 (peaks 120 and
  122). VERIFIED. His sounds on the station now play at 25/64 of their track volume through Fusion's own per-track
  volume (`sound.c`, `numbers.h` SOMA_SND_VOL; mf `unk_2d90` sets the same byte), which makes his jump as loud as hers
  (1667 against 1678: channel volume x envelope x RMS, `soma-moves-mars-demo` session Y, within 15 %); mutation `loud`
  fails it (4361). One figure for all his sounds, so their balance among themselves is Aria's; only the jumps were
  compared; nobody listened.
- **Piece 3 (2026-11-12), measured, nothing of ours: "Samus knockback in the castle seems unusual. She receives
  knockback in the air, but the horizontal momentum seems to be cancelled early. Is that regular Fusion behavior or
  something you did?"** It is Fusion's own. On the station, where she is native (Sector 1 room 21, the room's sprite
  against her in mid-air): 1.5 px/frame away from the sprite for the 14 frames of her hurt pose (17), 19.5 px in all,
  then her horizontal speed is 0 at once, still in the air, unless a direction is held. In the castle (the vanilla
  demo, a zombie of `00-03` hitting her mid-jump): the same 1.5 px/frame for 13 moves, the same 19.5 px, the same stop
  in the air; the castle shows the first step on the hit frame itself, one frame earlier. VERIFIED
  (`tools/spikes/samus-castle/knockback.py`). On the MARS demo her spinning jump has the Screw Attack and kills a
  zombie on contact, so she is hit only out of a spin.
- **Piece 4, first part (2026-11-12): "Soul canisters and candles can't be broken" (Samus in the castle).** Built from
  the repair pass's draft (`src/samus/candles.c`, called after her hit pass): a candle her beam, missile, flare, bomb,
  power bomb blast or damaging pose (Screw Attack, shinespark, Speed Booster) reaches is broken as Aria breaks one
  (cvaos `sub_08045EE0`/`sub_08045F9C` read; the same Aria routines called with the same arguments, the entity's kind
  +0x36 and value +0x32): its drop (a heart below full MP, money at full MP, an item), sound 0xA2, then Aria's own
  update runs the flame and removes it. Her MP word is her missile count, so a heart is a missile refill and money
  goes to Soma's gold. Check `samus-candles-mars-demo` (the demo image, the candle of `00-03`, her beam straight up):
  broken twice, the money at full missiles collected (Aria's "$1" banner, looked at), and Soma breaks the same candle
  natively in the same image; mutation `none` fails it. VERIFIED. Not established: what a heart gives her (it drifts as
  it falls; one frame of +1 was seen, which may be Aria's MP regeneration, below); "soul canisters": no other
  breakable kind was found on the demo's route, so the lead's word is read as the candles (a **Reading**). Found on the
  way, not repaired: Aria's MP regeneration (1 point every 64 frames) also runs while she plays, and through the MP
  word it gives her a missile every 64 frames in the castle.
- **Piece 4 (2026-11-12): "All damage values read as 1 when attacking enemies".** Cause, read and measured: her hit
  took the scaled damage less 1 off the enemy's HP itself, then called the enemy's own hit handler with attack type 0,
  whose multiplier in Aria's table (0x080E1320) is 0; Aria's damage step (cvaos `sub_0806B7D8`: ((attack - D/2) x
  (256 - D)) >> 8, at least 1, D the enemy's +0x3D) then dealt 1, and Aria's number shows what that step deals. Now
  the handler deals her whole damage: attack type 3 is Soma's STR word (0x020131EE) x 16 / 16, so that word holds, for
  the call only, the attack for which Aria's own step gives her damage (`weapons.c` hit_enemy). Check
  `samus-damage-mars-demo`: her beam's hit took 51 HP (3 x 17) and Aria showed 51; Soma's swing took 17 and showed 17
  (the yardstick, which also proves the reading of the number's digits); mutation `one` fails it (took 18, showed 1).
  VERIFIED. Not looked at: an enemy with weaknesses or resistances (the record carries no element, as before), hard
  mode (Aria scales attack type 3 by 0.8 there, so her damage would be 0.8 of the figure).
- **Piece 4: "Strange collision with stairs, stairs also cancel a shinespark" (2026-11-12, `samus.c` stair_snap).**
  The lead chose the floor snap (directives: her feet follow Aria's floor under her centre after her physics, within a
  step; a stair cell no wall to a sideways move), with her shinespark as at the station's slopes.
  - **The station's rule, measured first** (`tools/spikes/samus-castle/spark_st.py`, room 1/41's bowl, vanilla and
    MARS demos alike): a sideways spark along the flat bottom meets the rising side and ends into a run at 5 px/frame
    (vx 160, the Speed Booster's) up the slope and on; a spark started on the slope itself ends. VERIFIED.
  - **What was wrong** (`spark_c.py` and a walk, `00-00`'s stairs: 1:4 slope cells over solid blocks, rising 8 px every
    32 px from x 288 to 415): not only the spark. Even a plain run up the stairs went mid-air for one frame at each
    32 px junction (x 311, 343, 375), landed standing and lost all its speed. Cause (read in mf `samus.c`, confirmed
    by a per-frame log): at a junction her front foot edge is inside the solid block under the next run of stair
    cells; Fusion takes that for a step, lifts her to the edge's height with no slope, and its run-off-a-ledge test
    (`unk_b3c8`) then finds air under her centre. Her feet rode 1 px above Soma's on most frames; going down, Fusion's
    step-down alignment (end of `SamusCheckWalkingSidesCollision`) threw her 5.5 to 8 px back at each junction,
    because the bridge reports Aria's 8 px cells where Fusion assumes 16 px blocks. The spark became the same run and
    met the same fault at x 343. VERIFIED (logs).
  - **Built** (three rules, all while she stands on the ground, Fusion's STANDING_GROUND): before and after Fusion's
    collision her feet go to Aria's surface under her centre when it is within 8 px up or down (before: her previous
    y moves too, so Fusion takes the frame as the sideways move it is); a probe under her centre finds Aria's floor
    within 8 px below it (`sm_check_collision_at`), which stops the false run-off-a-ledge; and while she runs with her
    speed kept, Fusion's collision does not move her backwards (a wall sets her speed to 0 and still stops her).
    Control bytes `CTL+0xD0` to `+0xEB` count what each rule did (section 6). Further than 8 px is a wall or a drop
    and Fusion's own handling stays; so a ledge of 8 px or less is now stepped down at once, not fallen from.
  - **Check `samus-stairs-mars-demo`**: up and down `00-00`'s stairs her feet (slot 0's room y) equal Soma's at the
    same x on every compared frame (40 up, 32 down), no mid-air frame, no backward move, her full run speed (96)
    throughout; Fusion's own spark on the station ends into a run at 160 up 1/41's slope (measured in the same check);
    hers meets the stairs at x 315 and runs on at 160 on the ground past their top. Mutation `nosnap` (Fusion's probes
    alone) fails it: 3 mid-air frames, feet off on 54 frames, three steps back going down, the spark's run stopped at
    x 348. VERIFIED.
  - Also measured, not in the check (probe runs, judged against Aria's surface from the ROM cells): `00-05`'s 1:1
    slope (x 64 to 95) up and down, 0 px on all 104 ground frames; standing still on the stairs, no jitter; a jump on
    the stairs lands back on Aria's surface; a spark started on the stairs runs until the stairs rise to its height
    (24 px) and ends, as on the station's slopes. Her collision step costs up to 26 scanlines (23 without the rules).
    VERIFIED. Not run: 00-00's long 1:1 ramp (x 352 to 447; Aria's room request would not put her on it), ceilings
    over stairs, the morph ball on stairs, a spark down stairs.
  - Found, not repaired: after some test room requests (`aria_room_request`, used only by checks and probes) she
    stands 16 px into the floor (`00-00` at x 440, the same without the rules). Not seen through a real door; cause
    not looked at.

**Found by the verification by playing, and not repaired (what the lead will meet; section 7.6):**
1. **Slow motion when Samus fights in the castle.** Aria's own frame counter against emulated frames, three zombies
   in `00-03`: 96 to 98 % before stage 4, about 50 % now whenever a shot or its effect is alive (beam, missile or
   charged shot); in `00-05` on the demo's route 63 to 97 % depending on the weapon; walking through `00-06` (five
   skeletons) without firing 70 to 85 %. Soma is at 100 % in the same rooms. Stage 4 caused it (her update costs up to
   118 scanlines of 228 with nine beam parts alive, the draw hook 34 while an effect is drawn, the two HUD counts
   about 20 more in a busy room, the swap 35 on every frame). VERIFIED (`m4-samus-weapons.md` 11.2); the
   orchestrator's own run measured 100 % only where no enemy was near. Needs a performance pass of its own.
   **2026-11-12:** measured again, not repaired: `m5-samus-speed.md` (the swap 35 scanlines, Fusion's projectile code
   20 to 35, the draw hook 24 to 37 under effects, her two HUD counts 14) with the remaining cuts in order.
   **2026-11-12, the lead's piece 4 ("Noticeable slowdown"): four cuts in, not finished** (`m5-samus-speed.md` section
   7): a per-update cache of Aria's cells, Fusion's sprite test gated inside her swap (a new guarded patch,
   `samus-fusion-hitsprite`), her HUD counts drawn by the draw hook, a swap that does not save and copy back Aria's
   cleared sprite buffers. Standing and walking now at 100 % (00-06: 93 to 100 %), the pool of 00-05 at 70 to 100 %,
   fighting in 00-03 at 61 to 79 % (was 50 %). Check `samus-speed-mars-demo`, mutation `old`. VERIFIED. Left: the draw
   hook's handling of her effects (about 20 of its 26 to 32 under fire) and her projectiles in Fusion's code.
   **Third pass the same day ("Keep cutting"; `m5-samus-speed.md` section 8):** a profiler in the tracer, and eight
   more cuts (the swap skips Fusion's sprite table and her unused OAM, the candle and hit passes, a second gate,
   `samus-fusion-blockaction`, her effects drawn as blocks, the placement's loops). 00-05 now 99 to 100 % whatever she
   fires, 00-03 93 to 99 % except her fastest beam (every 15 frames with its ice trails), 80 to 83 %. VERIFIED.
   **2026-11-13 ("Look for free IWRAM"; `m5-samus-speed.md` section 9):** Aria leaves 0x03006004 up to its stack free
   (newlib's heap, which nothing in the game allocates from: read from the ROM; never accessed in the earlier RAM
   maps). Her two drawing loops now run from IWRAM 0x03006400-0x03006CD3 as ARM code, copied in after each boot and
   guarded by sentinels (the cartridge copies run if the range is ever found taken). Her fastest beam 93.8 %, missiles
   100 %. Check `samus-speed-mars-demo` (frames from IWRAM, three disturbances), mutations `rom` and `old`. VERIFIED.
2. **Repaired 2026-11-12** (her body is on row 1 now: `m5-samus-castle.md`; LEVEL UP and the splashes looked at; the
   soul ring not seen). Was: **Aria's effects in her suit's colours.** Her body uses OBJ palette row 6, which Aria also draws with: every
   splash of `00-05`'s pool is dark red, LEVEL UP is a black bar with dark red squares, and the ring of a soul being
   absorbed is drawn black (all looked at).
3. **Repaired 2026-11-12** (the lead's order, piece 4; below). Was: **She cannot break a candle** (no heart, no gold for her: a statue is her only refill in the castle).
4. **The railing of `00-04`**, the room every crossing arrives in, hides her ball, her bombs and shots fired upwards. **Measured 2026-11-13** (`tools/spikes/samus-castle/railing.py`): in that room Aria's four layers have priorities 0, 1, 2, 3, and **every** entry of hers (body, ball, bomb, beam) is given priority 2, which is the priority her placement takes from Soma's own entries. A sprite is behind a layer of lower priority, so BG0 and BG1 draw in front of all of it. Her body being behind the railing is therefore Aria's own treatment of the player; what is missing is what Aria gives Soma's **weapon** entries in the same room, which the placement does not look at. Next step: read his weapon's own entries there (the probe's Soma half did not reach the room: it returned no entries) and give her projectiles and effects that priority instead of his body's.
5. **Repaired 2026-11-12 at `00-09`, INFERRED the same fault** (the stale hurtbox above). Was: **An enemy beside a castle door knocks her back through it** (`00-06` into `00-09`: she arrives 1 to 3 px inside
   the room, Soma 7 or 8).
6. **Repaired 2026-11-12 for a Soma with Malphas's soul switched on** (his double jump is read from his record; the
   demos' New as SOMA has it; `soma-abilities-mars-demo` climbs out). A Soma without it is still caught, as decided.
   Was: **Soma cannot climb back out of Sector 1's room 1/0**, two doors past his save pad (the step is 4 blocks, his
   jump 3.4); only a death or a soft reset returns him. The survey's model said otherwise.
7. **Repaired 2026-11-12** (it lands on 1/41's platform: `m5-station.md`). Was: **MARS's "Warp to start?"** (START, L, Yes on the MARS demo) puts either hero in the Main Deck's docking bay,
   outside the demo world.
8. **Navigation pads seize either hero** who stands on their middle (Samus too); on the vanilla demo Fusion's opening
   briefing then plays for about 42 s of pressing A, every time.
9. **Repaired 2026-11-12** (the hit reaction: `m5-station.md`, check `soma-knock`). A hit in mid-air is now Aria's
   knockback (thrown away from the enemy and up, animation 17, or 16 from behind; on landing 19 and then 10; no
   control until he stands) and on the ground the flinch lets his walk run out as Aria does (1.5, 1.0, 0.5 px); both
   compared frame by frame with Aria's own Soma measured in the same run, VERIFIED. **An enemy Soma stands in** still
   hits him again after each period of invincibility: that is Aria's own behaviour and stays (the lead's rule, no push
   of our own). **UP+B with no red soul** swings in Aria and, since 2026-11-17, on the station (`m8-soma-mode.md` 45).
10. Soma does not flash when he absorbs an X; a blast brightens the HUD's frame.

Samus in the castle:
- **Weapons.** Not run: Speed Booster and shinespark contact; wide, wave and ice shots, super and ice missiles, the
  charged diffusion missile (INFERRED from the shared code). Ice does not freeze. The blast is a brightened screen
  with Fusion's timing and hit box; a room that blends layers in play loses that for the two seconds. Damage figures
  are vanilla Fusion's constants scaled by 17 (MARS's own damage rules were not read); the diffusion flake's 10 and
  the contact figure are ours. Only zombies were hit; the enemy's box is an ASSUMED 16 x 32 px. A blast or shot
  continues at its room coordinates if she walks through a door during it.
- **Her sprites keep Soma's priority**, so Aria's foreground hides them where it would hide him (the railing of
  `03-23` covers half a bomb: looked at). Her body's palette row 6 is used by Aria's own sprites in 5 of 15 sampled
  rooms, and her shot tiles share Aria's slot A with an enemy in `08-02` (both older faults, not repaired).
- **Life.** Real pickups, hearts, money bags, souls, kills, level-ups and potions were not run (stand-ins only). A
  level-up while she plays raises Soma's maxima, not hers. She is immune to Aria's ailments. Aria damage that does not
  pass `DamagePlayer` would lower her energy unscaled (not looked for). Her death was run in `03-23`, the zombie
  corridor and the save rooms only: not in a scrolling room, at a room edge, in a boss room or during a door.
- **HUD and pause screen.** The counts have no icon or label; energy is one number, not tanks; the pause screen keeps
  Soma's level and EXP under the name SAMUS and its labels still say HP and MP. (Repaired since: his stats are her
  kit and she can switch an ability there, and the panel holds her portrait, `m4-samus-life.md` 5.) What she owns is
  read from MARS's own record but **her kernel record does not carry it**, so after a death, a Continue or a cold
  boot the page falls back to showing all twelve abilities. After a power bomb's blast the HUD's frame is brightened
  with the picture (looked at).
- **Sound.** Her dying sound is cut after about 227 frames by the restore (241 in Aria's driver, 230 on the station).
  Songs with a tempo command run about 5 % longer in Aria's driver. The castle's music plays through her death. Her
  morph sound plays forwards (type 0x20). Looping sounds under Aria's pause menu and mixer-channel pressure in a busy
  room were not tried. Her bomb explosion sound (0xDE) now starts in the castle (measured after the merge); the
  missile explosion (0xD0) and beam impact (0xF2) sounds were not seen (her shots hit nothing in that check's room).
- **Movement** (older): 1:1 slopes, the `03-21` wall, the wall at the top of `00-05`'s right-hand steps that a short
  hop does not clear, sinking in `00-05`'s pool. Her update costs up to 122 scanlines of 228 among zombies
  (`samus-weapons-mars-demo`), interrupts off for most of it. The check's "full speed" (936 frames in 936) was
  measured in the empty room `03-23`, not among the zombies: see item 1 above.

Soma on the station:
- **Combat.** Only one red soul is built. Guardian, passive and ability souls do nothing. Blades are drawn only for the
  Knife's graphics (Knife, Baselard); other weapons swing with the right animation and timing and hit, with no blade
  shown. The spear's hit box is ASSUMED from the drawing and its strength is a stand-in (4.5 Fusion health a hit). A
  heavy or thrust swing that lands in mid-air keeps the air animation. His jump cut and his fall are Aria's since
  2026-11-12 (above).
  Slide, back-dash and Hippogryph draw Aria's own animations since 2026-11-12. All of his horizontal movement now starts one frame after the key and
  ends with a 3.75 px slide, as in Aria: this changes the feel of his walking everywhere.
- **Life.** His palette does not follow Fusion's fades (not started). A real recharge room, the ship, a real tank or
  ability pickup, green and red X and a Core-X were not met. A real heated, cold, lava or acid room was not walked
  (the room's damage is proved by a poked room byte, and that is also how `heroes` kills him). Damage routines
  outside the hook (SA-X ice beam, Zazabi, Yakuza, blue X) still use the old measure. The hit reactions were measured
  in Aria on zombies and bats by contact only (not a projectile, skeleton, merman or armoured enemy). A hit from
  behind on the ground was not measured in Aria: the station still turns him to face the enemy there (Fusion's contact
  code does) and plays the flinch. A hit during a slide or back-dash lets that speed run out at the walk's 0.5 px a
  frame (not measured in Aria). The knockback's flight uses the station's own fall, so from its apex it differs from
  Aria's (the fault above, "his fall is faster at the top"): the vertical speeds differ from the 9th air frame on,
  although a run hit from about Aria's height gave the same 27 air frames as Aria (VERIFIED, an earlier run of
  `soma-knock` with the hit 8 frames into the jump). He lies about 2 px off Aria's place when dead. A death in mid-air leaves him in the air.
  One touch of the test room's sprite costs 177 of his 320 HP: a decision for the lead.
- **Sound.** His attack-voice rule (every sixth swing) is a design value. A landing within 19 frames of a hit sound is
  refused. No sounds for double jump or the spear (back-dash, slide and Hippogryph have Aria's since 2026-11-12).
- **World.** Navigation pads seize him if he walks over their middle (on the vanilla demo the briefing ends after
  about 42 s of pressing A: measured by the verification). The platform of 1/41 is reached only from the flat floor to its right. Fusion's pause status screen shows
  Samus's data. The double jump comes from his record since 2026-11-12 (Malphas owned and switched on).

The world: one boundary only; the Main Deck end of Sector 1's elevator is an orphan; nothing was walked beyond the
routes of section 2 (`m4-demo-world.md` sections 4 and 7).

## 6. What the hero units use (the map after stage 4)

One place for what `src/samus` and `src/soma` claim, so that the next piece does not take it twice. "ASSUMED free"
ranges rest on the evidence named; nothing here was re-measured by the integration except where section 7 says so.

**Patch sites** (guarded; `make guards`: 281 guards ok on vanilla, mars and mars-demo, 2026-11-12). No two overlap.
The freeze (2026-11-15, `m7-samus-freeze.md`) takes none: a frozen enemy's update pointer (entity +0) is the unit's
`sm_frozen_update` while it is frozen.

| Unit | Engine | Sites |
|---|---|---|
| `src/samus` (12) | Aria | 0x080149D8 (create table word), 0x0802173C (DamagePlayer, 8 B: the hit scale), 0x0803DB6C (the frame's draw hook, 8 B) |
| `src/samus`, only with `SM_PICKUPS` (2026-11-15, `m7-samus-pickups.md`) | Aria | 0x0804405C (sub_08044054, the pickup create, after its prologue, 8 B), 0x08041434 (sub_08041434, a text id to its string, 8 B); `"define": "SM_PICKUPS"`, so they are in the playtest mode's image only |
| | Fusion | the sound gates 0x0800270C, 0x08002738, 0x08002774, 0x080027A8, 0x08003B78 (whole functions, 44 to 92 B); the collision gates 0x0800A4E0, 0x08068B1C (16 B each); the sprite-test gate 0x08082888 (ProjectileCheckHittingSprite, 8 B, 2026-11-12, `m5-samus-speed.md` 7); the block-action gate 0x0806B424 (BlockApplyClipdataAction, 8 B, `m5-samus-speed.md` 8); SamusUpdatePhysics's water question, the call at 0x08004E7C (8 B, 2026-11-15, `m5-samus-water.md` 5) |
| `src/aria` (the Samus playtest mode's way back, group `samus-mode`, 2026-11-15) | Aria | 0x0805B598 (Object20Update's call of the scene script, 8 B; guard 18 B to 0x0805B5A9), `m7-samus-mode.md` 8 |
| `src/fusion` (the same, its return arrival) | Fusion | 0x0801FC6C (GunshipInit's test of gIsLoadingFile, 8 B; guard 36 B to 0x0801FC8F, every base), `m7-samus-mode.md` 8.4 |
| `src/soma` (15) | Fusion | MARS bases only (m8, 2026-11-17): MARS address 0x0808DF30 (MARS's status update, his page); 0x0800C594 (SamusDraw), 0x0800DF94 (TransferSamusGraphics), 0x08072768 (HUD draw), 0x0800FE18 (TakeDamageFromSprite), 0x08012340, 0x0801236C, 0x08012398, 0x080123C4 (the four refills), 8 B each; six words of the Samus function table 0x0828FD00-0x0828FD18 |
| `src/soma` (m8 lane B, 2026-11-17, `m8-soma-bosses.md` 3) | Fusion | 0x0802A0B8 (NavPadDetectSamus, 8 B, every base: a pad takes him only when he stops; `soma-pad-detect`) |
| `src/soma`, only with `SOMA_PICKUPS` (m8 lane P, 2026-11-17, `m8-soma-pickups.md`) | Fusion | MARS bases only: MARS address 0x0806C3D8 (the tank touch's call of ObtainMinorLocation, `soma-pk-tank`), MARS address 0x08079654 (RenderMessage, `soma-pk-message`), MARS address 0x08083BAC (ObtainMajorLocation, `soma-pk-major`), MARS address 0x0806CE40 (RemoveCollectedTanks, `soma-pk-room`: the Quarantine Bay's tank written into the loaded room, round 2 P3, `m8-soma-pickups.md` 12), 8 B each; `"define": "SOMA_PICKUPS"`, so they are in the playtest mode's image only |
| `src/fusion` (m8 lane P, round 2, 2026-11-17, `m8-soma-pickups.md` 12.5) | Fusion | MARS bases only, every image on them: MARS address 0x0806C3CE (the tank touch's slot lookup, 10 B, `fusion-mars-tank-index`, `tank_index.c`), ending where `soma-pk-tank` begins (0x0806C3D8): the two chain, no overlap (the integration's script over all 77 sites of `src/*/patches.json`, 2026-11-17) |
| `src/soma` (m8 lanes W and O, round 2) | Fusion | none (lane W's swing and drawing and lane O's `souls.c` run from the unit's existing hooks) |
| `src/soma`, only with `SOMA_PICKUPS` (m8 lane P, round 3, 2026-11-18, `m8-soma-pickups.md` 15) | Fusion | MARS bases only: MARS address 0x08069AD8 (MARS's UpdateTankAnimation, where the tank frame's copy is aimed, 8 B, `soma-pk-anim`: a slot that shows his picture is drawn by `pickups.c`, MARS's copy skipped) |
| `src/soma`, only with `SOMA_PICKUPS` (m8 lane P, round 4, 2026-11-19, `m8-soma-pickups.md` 22) | Fusion | MARS bases only: MARS address 0x08087A04 (MARS's CheckEvent, 8 B, `soma-pk-event`: event 0x3A, Sector 5's Kagos, answered from his souls while he is the hero) |
| `src/soma`, only with `SOMA_PICKUPS` (m8 lane P, round 4, 2026-11-19, `m8-soma-pickups.md` 23) | Fusion | MARS bases only: 0x0802ACDC (Fusion's MessageBanner at the end of each pose's update, 8 B, `soma-pk-banner`: his box's fill and its description pages; the same bytes on every base) |
| `src/soma`, only with `SOMA_PICKUPS` (m8 lane P, round 5, 2026-11-20, `m8-soma-pickups.md` 32) | Fusion | MARS bases only: 0x0806C3B0 (the tank touch's `bl MinimapCheckIsTileVisited; cmp; beq`, 8 B, `soma-pk-touch`: his touch does not take a standing canister of his; the same bytes on every base). `soma-pk-event` (above) answers event 0x42 too (`m8-soma-pickups.md` 34) |
| `src/fusion` (m8 lane P, round 4, 2026-11-19, `m8-soma-pickups.md` 21) | Fusion | MARS bases only, every image on them: MARS address 0x08104D10 (MARS's RevealTank, its slot from the clip behaviour, 8 B, `fusion-mars-reveal-slot`, `tank_index.c`) |
| `src/soma` (m8 lane X, round 3, 2026-11-18, `m8-soma-x.md` 1) | Fusion | 0x080617C4 (XParasiteDetermineColor, 8 B, every base: with his switch set, the X's kind is chosen on his HP and MP; `soma-x-kind`). The integration of round 3: the 79 sites of `src/*/patches.json` do not overlap by engine, base, address and guard length (a script), and `make guards` gives 321 ok |
| `src/soma` (m8 lanes E, B and O, round 3) | Fusion | none |
| `src/soma` (2026-11-19, `m8-soma-mode.md` 60) | Fusion | two words, every base: 0x0828FD14 (the Samus function table's low-health alarm, `soma-low-health`) and 0x0879A46C (the primary sprites' AI table, the blue X's entry, `soma-blue-x`) |
| `src/aria` (lane D, round 4, 2026-11-19, `m10-doppelganger.md`) | Aria | 0x0800C1E8 (GameModeInGameUpdate's SELECT test in play, 8 B, guard 10, `doppel-select`), the words 0x085254C0 and 0x085254DC (the pause menu's SOULSET entries of its init and update tables, `doppel-soulset-init`, `doppel-soulset-update`); `"define": "AOF_HERO_UNITS"`, so only in images with the hero units. `src/soma` takes no site (calls in `soma.c` and `amenu.c`) |
| `src/soma` (round 5, lane B, 2026-11-19, `m8-soma-bosses.md` 10.4) | Fusion | 0x08010028 (SpriteUtilTakeDamageFromOmegaMetroidSwiping, 8 B, every base, the same guard: with his switch set the Omega's swipe is MARS's rule for him; else Fusion's own through `boss_orig.s`; `soma-omega-swipe`). Six symbols (`symbols.txt`, lane B round 5). No OBJ tiles or palette row |
| `src/soma` (lane S, round 5, 2026-11-19, `m12-sax-soma.md`) | Fusion | the word 0x0879A59C, every base (the primary sprites' AI table entry of PSPRITE_SA_X_BOSS 0xC0, 0x0801B251 on vanilla and MARS, `soma-sax-boss` -> `mirror.c` `soma_sax_boss`: Fusion's SaXBoss while Samus is the hero, and for the set-up, the wait and the defeat path while Soma is) |
| `src/fusion` (lane S, round 6's playtest batch, 2026-11-21, `m12-sax-soma.md` 15) | Fusion | MARS bases, the playtest images only (group samus-mode): five literal-pool words, 4 B each, holding the address of MARS's RequiredMetroidCount (MARS addresses 0x08087B98 CheckEvent's case 0x63, 0x08081544 @CheckSaxShouldSpawn, 0x08083DD0, 0x08079718, 0x0807E700; `fusion-mars-req-metroids-*` -> `gomode.c` `fusion_required_metroids_none`, a 0): go mode with no infant Metroid; the same bytes on mars and mars-demo |
| `src/fusion`, `src/aria` (lane GF, round R2, 2026-11-22, `m14-goal-station.md`; RAM granted in R2-ram.md) | Fusion, Aria | Two new patch sites, MARS bases, `"define": "AOF_GOAL_SEED"` (images made from a SeedSpec; `m14-goal-station.md` 2.1): `fusion-mars-total-metroids-message`, the word at MARS address 0x08083DCC (MARS's TotalMetroidCount literal in common.s, now the seed table `station_goal` +2), and `fusion-goal-item-text`, a longjump at 0x080798E0 (TextDisplayMessage's entry, 8 bytes, r3: "Defeat Graham." while he is still to be beaten). The five words of the row above now name `fusion_goal_required` (the two go-mode reads, 0x08087B98 and 0x08081544) and `fusion_goal_shown` (the three displays) and carry `"define": "AOF_GOAL_FUSION"` instead of group samus-mode (every image made from a seed, and the playtest mode's, on a MARS base); `fusion-mode-gunship-release` (Fusion 0x0801FC6C) and `mode-scene-script` (Aria 0x0805B598) carry `"define": "AOF_WAY_BACK"` (every image with `--ship-depart` or `--samus-mode`) instead of group samus-mode. RAM: Fusion EWRAM 0x020334F9 `fusion_goal_required` (go mode's count: the seed's required Metroids, 0xFF until Graham is defeated) and 0x020334FA `fusion_goal_shown` (the count the displays show), in the Fusion unit's own slice 0x020334F0-0x020334FF (symbols.txt; Fusion's start-up zero-fills it), set at every Fusion entry; the departure's byte 0x03006370 gains bit 3 (the flight's scene seen). The save chip's world flags (shared block v3 +0x2A0, `--one-pool` images) bits 1, 2 and 3 through `kernel_world_set`; the statues (`src/aria/swap.c`) read bits 2 and 3. No OBJ tile, palette row or kernel RAM |
| `src/soma` (round 6, lane O, 2026-11-20, `m8-soma-souls.md` 41) | Fusion | 0x0800E84C and 0x0800E870 (mf SpriteUpdate's AI calls of a secondary and a primary sprite, 8 B each, every base: the whole routine's 0x2D4 bytes are equal on vanilla, mars and mars-demo; `soma-ai-sec`, `soma-ai-pri` -> `sight_orig.s` -> `sight.c` `soma_ai_call` while struct Sight +0 is set, else the AI as Fusion calls it). No OBJ tile or palette row of his |
| `src/aria` (lane M2, round 5, 2026-11-20, `m10-doppelganger.md` 10) | Aria | the words 0x085254C4 and 0x085254E0 (the pause menu's EQUIP entries of its init and update tables, `doppel-equip-init`, `doppel-equip-update`) and 0x08042E98 (sub_08042E98, the HP display's draw, 8 B, guard 10, long jump through r3, `doppel-hud`: the set's mark beside the HUD); `"define": "AOF_HERO_UNITS"`. `src/soma` takes no site (calls in `hud.c`, `amenu.c`, `combat.c`) |
| `src/aria` (lane S, round R1, 2026-11-21, `m14-swap.md` 4; granted in R1-ram.md) | Aria | 0x08054280 (sub_08054280, the save statue's prompt, 8 B, guard 12, long jump through r3, `swap-statue-prompt`: "Save, or swap characters?" while the seed's swap rule allows) and the words 0x0805477C, 0x08054780 and (batch 2, 2026-11-22) 0x08054904 (Object1CUpdate's jump table, entries 1, 2 and 99, `swap-statue-case1`, `swap-statue-case2`, `swap-statue-case99`: the statue kept after a save); `"define": "AOF_HERO_UNITS"`. No OBJ tile or palette row: BG0 cells in the statue's own glyph area (0x06005000-0x060067FF) and BG rows 13-14, as `m7-samus-mode.md` 8; the statue's OBJ boxes (row 14) stay hidden while it is up |
| `src/fusion` (lane S, round R1 batch 2, 2026-11-22, `m14-swap.md` 9.2; granted in R1-ram.md) | Fusion | 0x0801F68C (SavePlatformSpawnSavePrompt's read of the "Save?" banner's answer, 8 B, guard 12, long jump through r1, `swap-station-answer`, every base: the same bytes); `"define": "AOF_HERO_UNITS"`, `"group": "save"`. Lane S2 (R1, 2026-11-22, `m14-swap.md` 10; granted 2026-11-22): 0x080797D0 (TextDrawMessageBanner's entry, 8 B, guard 16, long jump through r3, `swap-prompt-text`), 0x0802ACEC (SaveYesNoCursor's entry, 8 B, guard 56 with its literal at 0x0802AD20, r3, `swap-prompt-cursor`), 0x0801FEC0 (GunshipSavePrompt's entry, 8 B, guard 104: the whole routine, r1, `swap-ship-prompt`, the routine written out in `swap.c`); each the same bytes on every base, `"define": "AOF_HERO_UNITS"`, `"group": "save"`. Lane S2 also removed `fusion-mode-gunship-refill` (0x0801FE78: the refill is vanilla's again, the departure is the prompt's third answer) and moved `fusion-mode-ending` (0x0800029C) from group `samus-mode` to `"define": "AOF_SHIP_DEPART"`. IWRAM 0x03006FDC-0x03006FDF (its row below). No OBJ tile or palette row |
| `src/samus` (lane D, round R2, 2026-11-22, `m14-drops.md`; granted in R2-ram.md) | Aria | 0x08068488 (sub_080683BC, the enemy's death, at its soul roll, 8 B, r3, `drops-kill`), 0x080D7310 (sub_080D7308, a boss's soul, 8 B, r4, `drops-boss`), 0x080448F0 (the soul canister's break, its call of sub_0804459C, 8 B, r4, `drops-canister`), all `"define": "AOF_ONE_POOL"`. Since 2026-11-22 (drops by kind) `drops-kill`'s gate also hands Aria's own item roll back at 0x080685C4 (its item made) and 0x080685FC (money and hearts): addresses it jumps to, no new site. R2's 0x0800EF98 (`soma-box`) and 0x0800E708 (`soma-soul-banner`) are given back (2026-11-22: no "Soma: " prefix, the lead): Aria's own bytes again. No OBJ tile or palette row |
| `src/aria` (lane GA, round R2, 2026-11-22, `m14-goal-castle.md` 6; the coordinating session's brief: GA owns `src/aria`'s goal code and the Samus unit's boss code) | Aria | `"define": "AOF_GOAL"` (`--goal`): 0x08041462 (sub_08041434's tail, the string table's read, 10 B, guard 14, long jump through r0, `goal-text`; its entry's 8 B stay the Samus unit's `samus-pickups-text`), 0x080D4CEC (sub_080D4C98, the soul comparison of Graham's first form, 8 B, guard 36 to the resume at 0x080D4D0E, r0, `goal-graham-souls`). Since lane HD (2026-11-26, granted by the coordinating session): `goal-text` names `"define": "AOF_ARIA_TEXT"` (the goal or the ship), the same site and guard, and also serves Hammer's lines in 05-07 (`src/aria/text.c`, `m14-ship-garden.md` 8). No new site for the seal: it runs from the HP display's hook (`doppel-hud`, `doppel.s`, under `.if AOF_GOAL`). No RAM: the seal writes Aria's own block bitmap (gEwramData+0xF0C0) and +0xA074 in 05-05 and 05-07 only. The landing's hold (`swap.c`, every image with the landing) calls SetPlayerInput (0x080009A0, a symbol, no site). The Samus unit's ending hold (`samus.c`, no RAM, no site) |
| `src/soma` (lane SX, round R2, 2026-11-22, `m14-sox.md`; granted in R2-ram.md) | Fusion | the words 0x0879A5A4 (PrimarySpriteAiPtrs[0xC2], the Ice Beam Core-X, 0x0802EAA1 on vanilla, mars and mars-demo; `sox-core-x` -> `sox.c` `sox_core_x`: Fusion's BeamCoreX, for Soma the steal) and 0x0879A5C0 (PrimarySpriteAiPtrs[0xC9], the SA-X (omega), 0x0801B9A1; `sox-omega-sax` -> `mirror.c` `soma_sox_omega`: Fusion's SaXOmega for Samus, the SO-X for Soma). OBJ tiles and rows only then and there: room 13 0x380-0x3FF with rows 14-15 during the steal; room 63 0x200-0x27F with rows 8-9 while the SA-X sprite lives with Soma as the hero (`sox-steal`, `sox-omega` check that nothing else names them then) |
| `src/aria` (lane K, R2 batch 16, 2026-11-27, `m14-swap.md` 11.1; granted in R2-ram.md) | Aria | 0x080D6DE4 (sub_080D6B0C, the boss orb's touch: `bl sub_080213BC` and two moves, 8 B, guard 8, long jump through r3, `orb-heal-both`, `"define": "AOF_HERO_UNITS"`; `swap_hooks.s` `aria_orb_heal_hook`, `crossing.c` `aria_orb_heal`): Aria's restore, then Samus in play to full, then the other hero's record. No RAM, OBJ tile or palette row. The same batch's never-reform list fix: Fusion unit EWRAM 0x020334FC `fusion_nr_pending` (set by a swap's re-entry, cleared by the next ordinary room load's tidy-up; `blocks.c`), on the coordinating session's word of 2026-11-27; its Core-X fill and elevator refusal take nothing new. |
| `src/aria`, `src/fusion`, `src/soma` (lane SW, R2 playtest, 2026-11-22, `m15-swap-anywhere.md`; granted in R2-ram.md) | Aria, Fusion | Aria, `"define": "AOF_HERO_UNITS"`: the words 0x080477A4, 0x080477A8 and 0x080477B8 (entries 2, 3 and 7 of the pause menu page machine's jump table, sub_08047764's at 0x0804779C: `menu-swap-case2`, `-case3`, `-case7`, `menu_swap.s`). Fusion, every base, `"define": "AOF_HERO_UNITS"`, group save: 0x08077500 (EasySleepMenuInit, 8 B, guard 32 to its literal, `menu-swap-sleep-init`) and 0x0807ED20 (EasySleepMenuSubroutine, 8 B, `menu-swap-sleep-keys`). `src/soma` takes no site (amenu.c, marked, calls `swapmenu.c`) |

**RAM, the Samus unit (in Aria).** EWRAM, ASSUMED free in vanilla Aria (`m1-aria-track.md` 12.4 for
0x0203F000-0x0203F7FF; the unit's older buffers on the samus-all study's evidence); Aria's start-up zeroes EWRAM.

| Range | Use | File |
|---|---|---|
| 0x02030000-0x020353FF | Aria's IWRAM windows while her swap is in | `samus.c` |
| 0x02035800-0x0203AE2F | her Fusion IWRAM (the swap buffer) | `samus.c` |
| 0x0203B000-0x0203B0FF | control block and test switches (the verification added +0xC4 the room her list was built in, +0xC8 frames drawn through a hold, +0xCC to +0xCE the draw hook's cost; test switch +0xBB bit 3; 2026-11-12 +0xD0 to +0xEB the stairs rules' state and counters, stair_snap; +0xEC/+0xF0 the cell cache's counters, +0xF4 to +0xFF the swap's short path and its test switch; 2026-11-13 +0x6C
to +0x77 her IWRAM code: test switch, this frame's choice, disturbed frames, copies, frames run; 2026-11-13 +0x4C bit0 Soma's OBJ slots handed back, +0x4D her slot claims, +0x50 u32 the hand-backs, `obj_slots`; 2026-11-27 +0xF4 bit 1 this swap's full windows, `m5-samus-speed.md` 11) | `samus.c` |
| 0x0203B100-0x0203D2FF | zeroed clipdata and tables Fusion's code is pointed at | `samus.c` |
| 0x0203D300-0x0203D3EF | the freeze's records, 40 x 6 bytes (2026-11-16, `m7-samus-freeze.md`, an enemy frozen whole) | `freeze.c` |
| 0x0203D3F0-0x0203D3FF | the late block (2026-11-18, `m7-sixth-report.md` 26 on): +0 her run's water band this update, +2 u16 updates she stood on it; +4..+6 the bits Chaos's statues took from her three equipment words, +7 the colours casting, +8 u16 frames locked (27); +0x0A u16 arrivals lifted out of solid ground (28); +0x0C u16 frames a Dryad's seed was held off (29); +0x0E u16 frames her run waited under Aria's hold (33; +0x0E/+0x0F were section 31's, undone) | `samus.c` |
| 0x0203D400-0x0203DC1F | Aria's tiles kept around Fusion's loaders (once per boot), then around the flare's | `samus.c`, `weapons.c` |
| 0x0203DC20-0x0203DC27 | the Forbidden Area's chests: the slot marked, chests opened, her sources counted (2026-11-16, `m7-sixth-report.md` 12) | `candles.c` |
| 0x0203DC28-0x0203DC2B | which repaired objects the room holds (2026-11-16, `m7-sixth-report.md` 15): the bits, frames to the next walk, the room | `samus.c` |
| 0x0203DC2C-0x0203DC2D | frames a ceiling spike above her head was taken (2026-11-16, `m7-sixth-report.md` 18) | `samus.c` |
| 0x0203DC2E-0x0203DC3F | her hit pass's high slots (2026-11-16, `m7-sixth-report.md` 21): 17 bytes a bit a slot 0x49-0xCF holding an entity with HP, then how many | `weapons.c` |
| 0x0203DC40-0x0203DC5F | her beam palette row | `samus.c` |
| 0x0203DC60-0x0203DC8F | her cell reader (2026-11-15, `m5-samus-speed.md` 10): +0 test switch (bit 0 Aria's routine always, bit 1 the sweep), +4 lookups handed to Aria's routine, +8 cells compared, +0xC differing, +0x10 the sweep's next cell, +0x14 its room's metadata, +0x18 rooms swept, +0x1C the last difference, +0x20 flipped slopes, +0x24 bitmap blocks, +0x28 cells in the bitmap's mode, +0x2C the last read's kind | `samus.c` |
| 0x0203DC90-0x0203DCBF | the freeze (2026-11-15, `m7-samus-freeze.md`; assigned by `m7-samus-mode.md` 6): +0 test switch, +1 records in use, +2 freezes, +4 thaws, +6 kills while frozen, +8 boss refusals, +0x0A frames a frozen box was in her bridge, +0x0C/+0x0D the frozen boxes' first index and count in her standable list (read by `samus.c` `plat_top` and `frozen_push`), +0x0E bursts made by a hit, +0x0F hits kept at 1 HP, +0x10 five records of 6 bytes (the enemy's own update, its slot, its timer), +0x2E refused for want of a record, +0x2F thawed because she was not playing | `freeze.c` |
| 0x0203DCC0-0x0203DCE4 | the playtest mode's pickups (2026-11-15, only with `SM_PICKUPS`; `m7-samus-pickups.md` 5): +0 test switches, +1 the hand-back running, +2 the jingle's state, +3 the animation frame, +4 to +0x24 counters and stamps (`pickups.c` header); +0x25-+0x27 unused | `pickups.c` |
| 0x0203DCE8-0x0203DCFF | (R1 lane F, 2026-11-21, only with `SM_PICKUPS` and `--one-pool`; granted, `R1-ram.md`; `m14-foreign-items.md` 4.2) the foreign pickups in the castle: +0x28 her drain done this boot, +0x29 her items Soma took, +0x2A Metroids taken, +0x2B the last id, +0x2C her drains, +0x2D foreign-record writes, +0x2E u16 the last box's id, +0x30 frames her rows were filled for Soma; +0x31-+0x3F (passed to R2 lane D with F's files, R2-ram.md): the drops' diagnostics, +0x31 the last enemy, +0x32 the slot rolled last, +0x33 the result, +0x34 u16 rolls, +0x36 u16 things made, +0x38 u16 Samus items made, +0x3A u16 given, +0x3C u16 copies refused, +0x3E u8 boss drops, +0x3F u8 item rolls of ours (2026-11-22; it counted R2's "Soma: " texts before) (`m14-drops.md`) | `pickups.c`, `drops.c` |
| 0x0203DD00-0x0203DFFF | the weapons block (blast, counters, the 32 tile cells at +0x40, her OAM list at +0x100 after the split; the verification added +0x38 the frame's enemy list and test switch +0x2F bit 4; +0x80 sprites of hers whose tiles crossed a sixteen-column seam of her windows, body or projectile, 2026-11-14, m5 25 and 28; **+0x3F** the contact protection it put on Aria's invulnerability counter, read and cleared by `samus.c` `spike_check`, and **+0x84/+0x88/+0x8A** the box her hit pass is using for one chosen enemy slot, for the samus-boxes check, 2026-11-15, m5 32 and 36); 2026-11-16 (`m7-sixth-report.md` 21): **+0x98** the pass's tick, **+0x99** the high slots' walk, **+0xA0-+0xFF** and **+0x280-+0x2D4** the tick of her last hit on each slot 0x1B-0xCF, **+0x2E0-+0x2EF** the power bomb blast's mask for slots 0x5B-0xCF; **+0x2F0** (`samus.c`, 2026-11-16, `m7-sixth-report.md` 22) drops through a gear turned into jumps, **+0x2F2** u16 frames a shape's push moved her; `m7-sixth-report.md` 23: **+0x2F4** frames her pseudo Screw Attack hit something, **+0x2F6** Aria's hold of the frame before (`samus.c` `SPARK_HELD`, written by her draw hook), **+0x2F8** u32 07-25's boat while it is the room's shape, **+0x2FC** u16 frames she pushed it | `weapons.c` |
| 0x0203F2F0-0x0203F2FF | (not the Samus unit's: the Aria unit's, lane D, round 4, 2026-11-19, `m10-doppelganger.md` 4) `struct Dg`, Soma's other set in the castle: +0 0xD6 once his record was read this boot, +1 he is the hero of this boot, +2 the set he wears, +3..+8 the other set, +9..+D counters, +E EQUIP-page swaps (lane M2, round 5, 2026-11-20); +F his record's status byte +8 as the boot read it (lane C, round 6, `m13-charged-swing.md` 6: bit 0 the charged swing; the struct's padding until then), written back at every store; read from and written into his record's status area; its bit 0 is also set by the Samus unit when either hero takes the Charged Swing at a castle pickup (R2 lane D, 2026-11-22, one item pool, `m14-drops.md` 4; the store ORs it into his record while she plays) | `src/aria/doppel.c`, `src/samus/pickups.c` (bit 0 of +F) |
| 0x0203F2B8-0x0203F2E7 | **Free** since 2026-11-22 (R2 lane D's composed "Soma: <Aria's text>", granted in R2-ram.md, given back when the lead dropped the prefix; nothing else uses it: searched in `src/` and `tools/`, `m14-drops.md` 7) | (none) |
| 0x0203F2B8-0x0203F2BF | (not the Samus unit's: the Aria unit's, lane CP, the playtest batch after R2, 2026-11-22, `m15-compass.md` 6; granted (R2-ram.md): the first 8 of the 48 B lanes D and PA released) the castle compass's last drawing: +0 the number drawn plus 1, +1 the colours (fill, edge << 4), +2 (lane C, batch 16, granted 2026-11-27) the place drawn (0 tiles 0x39-0x3A, 1 tiles 0x3E1-0x3E2 over an affine sky), +4 the xor of the two tiles' 16 words as drawn | `src/aria/compass.c` |
| 0x0203F2E8-0x0203F2EF | (not the Samus unit's: the Aria unit's, lane S, round R1, 2026-11-21, `m14-swap.md` 4; granted in R1-ram.md) `aria_swap_state`, the save statue's dialogue: +0 phase (0 closed, 1 up, 2 darkening for a swap), +1 cursor (Save, Swap, Cancel), +2 the darkening's frames (lane S2: also the landing question's frame count), +3 swaps begun this boot, +4 the incoming hero faces left (batch 2); lane S2 (R1, 2026-11-22, `m14-swap.md` 10, lane S's spare bytes): +5 the ship's landing question (0 none or answered, 1 pending, 2 up, 3 darkening for its swap; the HUD hook in `doppel.s` calls `aria_landing_frame` only while it is not 0), +6 its cursor (0 Swap, 1 Stay; since lane S of batch 16 the index of the answer: Save, Swap and, at the ship's beam, Cancel), +7 the frame counter's low byte it last ran on; zero at every boot | `src/aria/swap.c`, `crossing.c` |
| 0x0203F2A8-0x0203F2B7 | (not the Samus unit's: the Aria unit's, lane X2, 2026-11-26, `m14-ship-garden.md`; granted in R2-ram.md) `aria_ship_state`, the castle's ship in 05-07: +0 the landed mark, +2 phase, +3 timer, +4 flags, +5 the frame's key, +6 the ship's feet, +8 compositions, +A touches, +C the tiles' signature; zero at every boot. With it, in 05-07 only while the ship is drawn: Aria's OBJ slots 8-9 (tiles 0x200-0x20F and 0x280-0x28F and the rows below) marked in use, OBJ palette rows 12-13, shadow OAM entries 124-127. Lane S of batch 16 (`m14-ship-garden.md` 9.4; granted in R2-ram.md, 2026-11-27): the full-size ship takes OBJ slot 10 as well (tiles 0x300-0x30F and the rows below) and shadow OAM entries 98-127 (the cockpit 98-101, the beam's bars 102-113, the body 114-127; Aria's own entries measured up to 87, never 98-127, `ship_stress.py`); +6 is the ship's origin (Fusion's point under the hatch), +A the beam's takes, +4 bit 0x20 "this code holds the hero" (the pause shut, gEwramData+0xA074 bit 1 cleared, set again when it lets go). CP's compass follows at 0x0203F2B8. Batch 15 (2026-11-26, granted in R2-ram.md): +4 bit 0x10 is "Hammer made this visit"; Hammer in 05-07 is Aria's own special object 0x20 (scene 26), whose graphics Aria allocates in OBJ slots 6-7 (tiles 0x110-0x11F and 0x190-0x19F with the rows below) with OBJ palette row 11; patch site `hammer-shop-pool` (0x080673C8, 8 B, guard 42, long jump through r3, `"define": "AOF_SHIP_DEPART"`; `hammer.s`) | `src/aria/ship.c`, `hammer.s` |
| 0x0203F300-0x0203F3DF | sound: request queue, counters, header copies (**moved by the integration** from 0x0203F700); since 2026-11-16 (`m7-sixth-report.md` 20) also the spare bytes: 0x0203F35C-0x0203F35D the PSG channels that played her tracks (bits 0-3), 0x0203F35E the group of her sound on player 1, 0x0203F35F her noise note's LFO phase, byte 12 of each of players 2-7's copy buffers its sound's group, 0x0203F36D-0x0203F36F the LFO's step, the player's tick, vibrato on | `sound.c` |
| Aria's SoundInfo +0x28 (IWRAM, through 0x03007FF0) | the PSG step's pointer: `sm_snd_mixer` put in place of Aria's `CgbSound` (which it calls) whenever the pointer holds `CgbSound` (2026-11-16, `m7-sixth-report.md` 20) | `sound.c` |
| 0x0203F3E0-0x0203F3FF | the speed cost counters (2026-11-12) | `speed.c` |
| 0x0203F400-0x0203F5FF | Soma's block as she found it, her record, state words | `samus.c` |
| 0x0203F600-0x0203F63F | life: state, kept tiles (+0x26 the kit's cursor; +0x27 the defence her last hit was taken through; +0x28 spike hits, +0x2C the attack a spike hands Aria, +0x30 its timer, +0x31 and +0x32 the cells under her feet, +0x33 what a hazard is to cost, 2026-11-13; +0x34 the gear floor's 16.16 remainder, +0x38 this frame's push, +0x3C frames carried, 2026-11-14) | `life.c`, `samus.c` |
| 0x0203F640-0x0203F68B | Aria's standable objects (2026-11-14, m5 sections 14, 19, 24): four boxes of four s16 (left, top, right, bottom in Aria room pixels), +0x20 how many, +0x24 frames one was answered, +0x28 scenes deleted and +0x2C holds lifted (m5 21), +0x30 the entity she stands on and +0x34 frames it named one (m5 24); +0x38 crossings the catch supplied, +0x3C ledge grabs the unit added, +0x40 frames a petrification held her, +0x44 the foot's answers and +0x48 stones she broke out of (2026-11-15, m5 34, 35, 37 and 38) | `samus.c` |
| 0x0203F68C-0x0203F68F | the wrecking ball: her sources already counted (2026-11-16, `m7-sixth-report.md` 11) | `candles.c` |
| 0x0203F690-0x0203F697 | Fusion's underwater physics (2026-11-15, `m5-samus-water.md` 5): +0 u32 questions answered water, +4 u32 updates Fusion's physics ran slowed | `samus.c` |
| 0x0203F698-0x0203F69F | the waterfall's push (2026-11-16, `m7-sixth-report.md` 3): +0 u16 throws, +2 test switch, +3 bit 0 she was last outside the zone on its far side (2026-11-18, `m7-sixth-report.md` 34), +4 u16 frames inside a push zone; +6 u16 the Study heads wrapped (`m7-sixth-report.md` 5) | `samus.c` |
| 0x0203F6A0-0x0203F75F | life: the pause screen's six tiles | `life.c` |
| 0x0203F760-0x0203F79F | the cache of Aria's cells for one update (2026-11-12, 16 words) | `samus.c` |
| 0x0203F7A0-0x0203F7AF | candles (2026-11-12) and walls (2026-11-13): test switches, the last break's weapon, candles broken, last slot and drop, then +0x0A the wall weapon, +0x0C walls broken, +0x0E hits | `candles.c` |
| 0x0203F7B0-0x0203F7BF | her HUD counts handed to the draw hook (2026-11-12) | `life.c` |
| 0x0203F7C0-0x0203F7D7 | water (2026-11-13): test switch, the line's state and depth, its sink and speed, her fall and the line's row, counters | `samus.c` |
| 0x0203F7D8-0x0203F7DF | the breakables' record (2026-11-13): the sources that have taken a wall's HP and which wall, canisters broken, torches and large candles broken | `candles.c` |
| 0x0203F7E0-0x0203F7ED | 2026-11-15 (m5 41-44): +0/+1 the beams and weapons her shot tiles were loaded for, +2 u16 the loads a change of kit asked for; +4 u16 energy poison took, +6 u16 frames the curse refused her missile button; +8 she was in water last update, +9/+0A splashes in and out; +0B she hung last update, +0C u16 hangs moved onto Aria's ledges | `samus.c` |
| 0x0203F7EE-0x0203F7EF | the Study's crates: the slots of at most two (2026-11-16, `m7-sixth-report.md` 6) | `samus.c` |
| 0x0203F7F0-0x0203F7F7 | the Aria unit's visitor hook word (hers to write) | `src/aria` |
| 0x0203F7F8-0x0203F7FB | (not the Samus unit's: the Aria unit's, the Samus playtest mode only, 2026-11-15) the way back's question: phase, cursor, frame counter, the scene's slot (`m7-samus-mode.md` 8) | `src/aria/mode.c` |

IWRAM in Aria: the swap windows 0x03000000-0x03000BFF, 0x03000DE8-0x030014FF, 0x03004810-0x03004813,
0x03004D00-0x03004DFF and 0x03005300-0x030053FF, swapped in and out around her update, and the byte 0x03006000 held
at 0 inside it; and (2026-11-13) her IWRAM code, 0x03006400-0x03006FFF (unit.json "iwram"; the image 2,260 bytes from
0x03006400, sentinel words at both ends, copied in only over an all-zero range: `m5-samus-speed.md` 9; 2,924 bytes
since 2026-11-15, with the hit pass's and breakables pass's walks, the box loop and the swap's refill:
`m5-samus-speed.md` 10). Aria RAM she writes while she plays: four words and the ailments of Soma's block (0x02013270-0x02013281),
the HUD's shown figures 0x02000404-0x0200040B once per boot, the HP display entity's draw pointer, the OBJ slot
table's entry B, the OBJ palette buffer's rows below, the OAM shadow; at her death 0x02000064/65 and bit 0x10 of
0x0200042C. Hardware: BLDCNT and BLDY during a blast and during her death (the blast lets go first: section 7.2).

**OBJ tiles and palette rows, Samus in Aria.**

| What | Where |
|---|---|
| Her body and arm cannon (Fusion tiles 0x00-0x7F) | Aria tiles 0x380-0x3FF; within them 0x3C8-0x3CA and 0x3E8-0x3E9 take her dying hair, and 0x3D0-0x3DF and 0x3F0-0x3FF are the 32 single-tile cells for bombs, power bombs and effects (Fusion's HUD part of the window) |
| Beam, missile and flare graphics (Fusion 0x80-0xBF) | Aria tiles 0x340-0x37F |
| Aria's OBJ VRAM slots (table 0x02012FF0, 17 of them, bit 0 in use) | hers are 10, 11 and 14 (tiles 0x300-0x37F and 0x380-0x38F and the rows below), claimed by `obj_slots` while she plays; slot 15 (0x390...) is Aria's own, for the frame Soma's animation step uploads. Soma's slots 0-3 are handed back to Aria once per arrival, so a boss's run of eight consecutive slots still fits (`m5-samus-castle.md` 11, 2026-11-13) |
| Aria tiles she borrows and gives back | 0x80-0xBF once per boot; 0x94-0x9B and 0xB4-0xBB around the flare; 0x48-0x4A and 0x68-0x69 around her dying hair |
| The playtest mode's items (2026-11-15, only with `SM_PICKUPS`) | no tiles of their own: free cells of Aria's item-icon cache (cvaos unk_115C8/unk_115D8, OBJ tiles 0x1C0-0x1CF and 0x1E0-0x1EF), taken as Aria's own room pickups take them (id 0xF0 + cell), with MARS's item graphics in them (`m7-samus-pickups.md` 3) |
| OBJ palette rows | 1 her body (Fusion row 0; it was 6 until 2026-11-12, which is Aria's effects row), 5 her second row (Fusion row 1: arm cannon, Screw Attack, the dying pose's second row), 15 her beam row (Fusion row 2), 2 and 3 the common sheet's rows (Fusion rows 3 and 4), and (2026-11-15, `m7-samus-freeze.md`) 14 Fusion's frozen row while any enemy is frozen. Row 7 is Aria's HUD digits and must stay Aria's (`heroes` asserts it). Free rows left: none of the five the survey found (2, 3, 5, 14, 15). The playtest mode's items (only with `SM_PICKUPS`) take no row: each is drawn in her row 2 or 3 as those rows are, its colours mapped at build time to that row's nearest (the lead's session's decision of 2026-11-15; row 14 stays with freezing; `m7-samus-pickups.md` 3) |
| OBJ palette row 13 (lane V, R2 batch 16, 2026-11-27; granted in R2-ram.md) | The vampire Metroid (`src/samus/pickups.c` `vamp_row`, `--one-pool` only): in room 09-00 only, while it stands there untaken, row 13 (Aria's graphics slot 5's, 8 + slot) holds its exact colours (`sm_pk_vampire_pal`, `tools/samus_pickups.py` `VAMPIRE_COLOURS` over MARS's palette 1), written into Aria's base copy (0x02011DDC), made copy (0x020121DC) and the hardware, and its entity is drawn with it (+0x5A bits 3-6). Taken only while slot 5 is free in Aria's OBJ slot table (0x02012FF0) and row 13's base colours are zero or its own; else its row-2 map that frame and row 13 left alone. Zeroed again at its take and when one of our items updates in another room. Measured free in 09-00 for both heroes, with Soma's red souls (Skeleton, Axe Armor, Killer Doll), Imp and Death, and an Aria canister broken there (`tools/spikes/vampire-metroid/rows.py`; `m14-vampire-metroid.md` 5.2). No RAM, tile or site |
| Pause screen (BG) | BG1 tiles 0x57-0x5A (the name), 0x62-0x63 (PB), 0x64 (the kit's cursor marker), the eighteen stat-label tiles 0x54-0x56, 0x5F-0x61, 0x68-0x6D and 0x74-0x79 (the kit's letters), and the portrait's upper 36 tiles 0x6E-0x73, 0x7A-0x85, 0x88-0x8D, 0x94-0x99, 0x9D-0xA2, which hold her own sprite (2026-11-13); cells of rows 1-8; BG0 cells of row 4. The tiles above 0xA5 belong to the menu's other pages and are not ours. |
| Pause screen (BG palette) | **Row 14** while the status page is up: the page's panel colour at index 1 and her live palette (mf `gSamusPalette`) at 2-15, so her portrait wears the suit she wears (2026-11-13). No cell of any page of the menu and no cell of a room names rows 5, 9, 11 or 14 (measured, `tools/spikes/samus-menu/palette.py`); the menu loads all sixteen rows when it opens and the room loads them all again when it closes, so the row is ours only while the page is there. |
| Aria's music players | 1 (any sound of two or more tracks, her dying sound), 2, 4, 5, 6, 7 |
| The way back's question (the Aria unit, the Samus playtest mode only, 2026-11-15; `m7-samus-mode.md` 8) | While it is up in 00-00: BG0 glyph tiles 0x06005000-0x060067FF (the save statue's area) and BG0 map cells of rows 5-6 (columns 6-23) and 8-9 (8-12, 17-21), zeroed when it closes; BG rows 13 and 14 as every room holds them (the statue's text palette), not written. No OBJ tile or row. Aria's own save statue draws its Yes/No boxes in **OBJ row 14** (measured in 00-14), so row 14 is not free of Aria entries in a save room |
| The pause menu's SWAP (the Aria unit, lane SW, R2 playtest, 2026-11-22, `m15-swap-anywhere.md` 3; either hero) | While the menu's main page shows: BG0 tiles 0x1F0-0x1F5 (VRAM 0x06007E00-0x06007EBF; the label, composed from the menu's own letters), BG0 map row 19 columns 2-7, BG1 map row 19 columns 0-8 (the frame's bottom border made an interior row); the menu's cursor byte gEwramData+0x25553 takes 7 (SWAP). Batch 14 (2026-11-26, granted; `m15-swap-anywhere.md` 14): WARP shares row 19 (the same tiles recomposed), the cursor byte takes 8 (WARP) and 9 (WARP's question). No RAM, no OBJ tile or row; the room's graphics come back as the menu closes, as always |

**RAM, the Soma unit (in Fusion).** IWRAM, ASSUMED free (the soma-in-fusion study's canary over
0x03005630-0x03007BFF stayed intact in vanilla; MARS allocates about 0x170 bytes from 0x03005630); Fusion's start-up
clears it.

| Range | Use | File |
|---|---|---|
| 0x03006000-0x0300603F | his state (switch byte at +0, HP +0x30, MP +0x32) | `soma.c` |
| 0x03006040-0x0300606A | weapon state | `soma.c` |
| 0x03006070-0x0300607F | drawing state | `soma_gfx.c` |
| 0x03006080-0x0300611F | Fusion's HUD label tiles, kept | `hud.c` |
| 0x03006120-0x0300612F | who he is, his record's maxima, the store word 0x03006124 | `hero.c` |
| 0x03006130-0x03006137 | the HUD mailbox | `hud.c` |
| 0x03006138-0x0300613F | (m8, 2026-11-17) his status page: the pause screen's DISPCNT copy and BG0CNT from before it, the drawn byte, pages shown. Retired 2026-11-19 with the page (`m9-soma-menu.md` 8): used only in images built with `SOMA_MUT_OLD_PAGE` (a check's breakage), unused in every other | `menu.c` |
| 0x03006180-0x030061BF | life (used to +0x29: the dying counter moved here by the integration) | `life.c` |
| 0x030061C0-0x030061C1 | (m8, 2026-11-17) his page's item row: the item shown, items used. Retired with the page as the row above | `menu.c` |
| 0x030061C4-0x030061DF | (m8, 2026-11-17) Buer's wheels: on, blue soul, radius, drain, angle, centre, the wheels drawn | `combat.c` |
| 0x030061E0-0x030061EB | (m8, 2026-11-17, lane E's reserve) ladders: the kind he holds, frames on it, the climb's cycle and still frames, grabs, lets go and how, frames drawn, pixels moved, the direction held (round 4: on a wall ladder or a ledge, the facing to turn back to after an attack, `m8-soma-engine-r4.md` 9), pull-ups; 0x030061EC-0x030061F3 the pictures (next row); 0x030061F4-0x030061FF unused (a canary in `soma-ladder`) | `soma.c`, `soma_gfx.c` |
| 0x030061EC-0x030061F3 | (m8 35-37, 2026-11-17, lane E's reserve, round 2) `struct Pic`, the souls' pictures: frames the Giant Ghost or Flying Armor has been out, frames of the ghost's leaving left, u16 ghost or armour frames drawn, u16 Mandragora frames drawn, the leaf cell for the VBlank's copy, its facing | `combat.c` |
| 0x03006380-0x03006389 | (m8 29, 2026-11-17, lane E's reserve) the Giant Bat's flight: its phase for the drawing (changing, flying, changing back), frames in it, a direction held, flights begun and ended, how the last end put him, frames flown, frames stopped by a face. Its switch and MP upkeep are `struct Guard`'s (0x030061C4, blue byte 2); drawn from his own frames (Aria's 27-30): no OBJ tiles or palette row; 0x0300638A-0x030063FF unused | `soma.c`, `combat.c`, `soma_gfx.c` |
| 0x0300638C-0x0300638F | (m8 30, 2026-11-17, lane E's reserve) Black Panther's dash: dashing this frame (Aria's 3 drawn), faster than a walk since a dash (Aria's 25 drawn), frames dashed. Its switch (R held) and MP upkeep are `struct Guard`'s (0x030061C4, blue byte 3); no OBJ tiles, palette row or patch site; 0x0300638A-0x0300638B unused | `soma.c`, `combat.c`, `soma_gfx.c` |
| 0x03006390-0x03006397 | (m8 32, 2026-11-17, lane E's reserve) water: the yellow soul and Galamoth read from his record (`sc_resolve`), his body's and head's probes in a liquid at the last ordinary frame, standing on water's surface (Undine), falls quartered, frames sunk. No OBJ tiles, palette row or patch site; 0x03006398-0x030063DB the Slime's trail (next row); 0x030063DC-0x030063FF unused (soma-panther's canary covers it) | `soma.c`, `combat.c`, `life.c` |
| 0x03006398-0x030063DB | (m8 39, 2026-11-17, lane E's reserve, round 2) `struct Trail`: for at most two Slimes the spear each belongs to, then the head's world places of the 8 frames before (u16 x[2][8], y[2][8]) | `combat.c` |
| 0x030063DC-0x030063F3 | (m8 48, 2026-11-17, lane E's reserve, round 2) a byte per Fusion sprite slot: frames before a blue soul's touch (Buer's wheels, the dash) may hurt that sprite again (25 after a touch); 0x030063F4-0x030063FF unused (soma-panther's canary) | `combat.c` |
| 0x03006490-0x030064C3 | (m8 40, 2026-11-17, lane E's reserve, round 2) `struct Flames`: Buer's flames' colour map (16 B), the wheels' frame count, flames made, four flames (world x, y, frames) | `combat.c` |
| 0x030064C4-0x030064CF | (m8 41, 2026-11-17, lane E's reserve, round 2) `struct Pull`: the pull-up onto a wall ladder's top: s16 start x, y, end x, y (Fusion sub-pixels), its step, pull-ups made | `soma.c`, `soma_gfx.c` |
| 0x030064D0-0x030064DF | (m8 42-45, 2026-11-17, lane E's reserve, round 2) `struct Fault`: +0 frames left of the Hippogryph held at a ceiling (Aria's state 6), +1 such stops, +2 refreshes in mid-air, +3 UP+B refusals that swing; +4..+F `struct Bal` (m8 47, 48): u16 his ATK, DEF, STR, INT as Aria computes them, u16 Fusion damage by Buer's wheels, the dash and Mandragora, u8 their hits, u8 times computed | `soma.c`, `soma_gfx.c`, `combat.c` |
| 0x030064E0-0x030064FF | (m8 46, 2026-11-17, lane E's reserve, round 2) `struct Nums`: three damage numbers (s16 x, s16 y in half pixels, u16 figure, u8 age), +0x18 their two row-3 colours, +0x1A numbers made, +0x1B the next to replace | `combat.c` |
| 0x03006400-0x0300647F | (m8 lane P, 2026-11-17, only with `SOMA_PICKUPS`; all of lane P's reserve, `m8-soma-pickups.md`) `struct Pk`: the message pending, counters, MARS's minor index (+6), the index used (+7), majors given, the last message number, major calls, fallbacks (+8 to +0xB), tanks written into a loaded room and its room (+0xC, +0xD, round 2 P3), the box's page and first thing (+0xE, +0xF, round 4); +0x10-+0x1F lane F's (next row); `text`, 48 u16 from +0x20 to the end, unused since round 4 (his text is in EWRAM 0x0201AE80). Same addresses as the Samus unit's IWRAM code in Aria, which is Aria's IWRAM, not Fusion's (INFERRED no clash: each engine clears IWRAM at start-up) | `pickups.c` |
| 0x03006410-0x0300641F | (R1 lane F, 2026-11-21, only with `SOMA_PICKUPS` and `--one-pool`; granted, `R1-ram.md`; `m14-foreign-items.md` 4.1) `struct Fg` inside `struct Pk`: the box's owner (+0), +1 and +2 **free** since 2026-11-22 (R2 lane D: they held the first thing of the station's "Soma: " box, dropped by the lead; nothing reads them), spots set for him, Samus items he took, drains, the last id of her item's name box, its lines, foreign-record writes, the last spot, things drained (+3 to +0xA); +0xE, +0xF written by the Fusion unit's drain (`src/fusion/crossing.c`, calls and the last read's result) | `pickups.c`, `crossing.c` |
| 0x03006480-0x03006489 | (m8 lane B, 2026-11-17; lane B's reserve 0x03006480-0x030064FF, a canary over it intact, `m8-soma-bosses.md`) `struct Boss`: u16 pads seen, u16 pads refused, u16 Zazabi's hits, u16 its missed attacks, u16 boss hits | `boss.c` |
| 0x0300648A-0x0300648E | (m8 lane E, round 3, 2026-11-18, `m8-soma-engine-r3.md` 8; lane E's round-2 reserve) `struct Lv`: +0 the LEVEL UP sign's frame count, +1 its sparkles' seed, +2 signs begun, +3 frames the station stood still for one, +4 the sprite graphics slot its pictures take, plus one; 0x0300648F unused (`soma-levelup`'s canary) | `combat.c`, `soma_gfx.c` |
| 0x03006200-0x030062BF | combat: the attack state, the spears (round 2, lane W: `struct Cmb` +7 is `C_KEEP`, a swing in the air that landed goes on with the ground animation at the same entry and tick, `combat.c` `sc_landed` and `soma_gfx.c` `choose`) | `combat.c`, `soma_gfx.c` |
| 0x03006540-0x03006587 | (m8 lane W, round 2, 2026-11-17, `m8-soma-weapons.md`; lane W's reserve 0x03006540-0x030065BF) `struct Wd`: the weapon drawn (on, weapon, kind, pieces, sprite frame, row, ready, dropped), counters, the palette shown, what the tiles must hold and hold (+0x10, +0x14), the piece list (+0x18), the first OAM slot, the unpacked parts' sheets and places (+0x3C to +0x47) | `weapons.c` |
| 0x03006588-0x0300659B | (m8 lane W, round 2, W2) `struct Ws`: +0 the box live, +1 its row, +2 the gun's shot (flying, stopped by a wall or an enemy), +3 the frame, +4..+0xB the weapon's attack box (s16 left, right, top, bottom, Fusion sub-pixels; read by `soma.c` `swing_hit`), +0xC frames live, +0xE/+0xF landings that went on, +0x10 his place it was computed for | `weapons.c`, `soma.c` |
| 0x0300659C-0x030065AB | (2026-11-19, `m8-soma-weapons.md` 18; lane W's reserve) `struct Wc`, the heavy weapon's time: +0 u32 key[2] the turned picture the buffer's columns 0-7 and 8-15 hold, +8 u8 gen[2] each unpacked field's unpacks, +A the last heavy frame ran from IWRAM, +B parts unpacked ahead of a swing, +C u16 turns not made again, +E copies of the IWRAM code made, +F frames (a heavy draw or an unpack ahead) that found the IWRAM range foreign; 0x030065AC-0x030065AF unused; 0x030065B0-0x030065B6 `SW_PROF`'s scanlines (spike images only); 0x030065B7 unused; 0x030065B8-0x030065BF (2026-11-21, `m8-soma-weapons.md` 20) `struct Wv`, Valmanway's whip: +0 its clock, +1 crouched when it began, +2 facing left when it began, +3 begun this frame, +4 whips begun, +5 presses refused while one was out, +6 u16 frames out | `weapons.c` |
| 0x030065C0-0x030065FF | (round 4, lane O2, 2026-11-19, `m8-soma-souls.md` 8 on; the first half of lane O's round-2 reserve) `struct O2`: +0 hits Iron Golem kept from moving him, +1 air knockbacks Zombie Officer ended; +2..+0x13 `struct Sk`, Shadow Knight (`m8-soma-souls.md` 9: state, its animation's frame count, age, Aria frame, the frame its tiles hold, its sprite slot + 1, G.starts at its call, attacks, facing, drawn this frame, the room its tiles were copied in, frames drawn, boxes put, the room its slot was chosen in); +0x14 Medusa Head holds him, +0x15 Final Guard's blocks (round 5, `m8-soma-souls.md` 18); +0x16 beam blocks the dive kick met (10.1); +0x17 Alura Une's count (17); +0x18..+0x23 `struct Dk`, the dive kick (`m8-soma-souls.md` 10: the sprites met, kicking, the rebound due, no direction at its start, kicks, rebounds, landings, after a rebound); +0x24..+0x28 the yellow soul's kind (Wooden Golem 1, Giant Worm 2), their counts, the soul they count for, gifts (`m8-soma-souls.md` 11); +0x29..+0x2B the yellow soul's figures kind and stat amounts, +0x2C u16 the flag soul's bits >> 16 (round 5, `m8-soma-souls.md` 15), +0x2E u16 his CON with what he wears, +0x30 u16 his souls collected (`m8-soma-souls.md` 13); +0x32..+0x35 the frame's work (Succubus due, Peeping Eye worn) and the flag souls' counts (round 5, 15), +0x36..+0x3B Peeping Eye's scan (16), +0x3C..+0x3D Alura Une's start and heals (17), +0x3E s16 Medusa Head's kept fall speed (18): the struct is full (the section of each says what it takes) | `souls.c`, `soma.c` |
| 0x03006600-0x0300663F | (round 5, lane O, 2026-11-19, `m8-soma-souls.md` 14; lane O's claim for the red souls) per spear slot k (`combat.c` `struct Cmb` +0x28): 0x03006600 + 8k its trail, eight frames of whole-pixel moves (a nibble each way, newest first); 0x03006630 + 2k u16 the 16.16 fraction of its place below 1/1024 px (6 bits x, 6 bits y); 0x03006638 u32 the sprite slots that exist this frame and 0x0300663C u16 his frame count + 1 when taken (`aria_box`'s test; **moved by lane O3, round 5**, to 0x03006DCC and 0x03006DD0: the u32 lay over the fractions of slots 4 and 5, 0x03006638-0x0300663B); 0x0300663C-0x0300663F unused since | `reds.c` |
| 0x03006660-0x0300666C | (m8 lane P, round 3, 2026-11-18, only with `SOMA_PICKUPS`; lane P's reserve 0x03006660-0x0300669F) `struct Px`: his pictures at the station's item spots to +0x0B (`m8-soma-pickups.md` 15), +0x0C the slots of the canisters broken in the room (16); 0x0300666D-0x0300669F unused (the canary of 0x03006670-0x0300669F in lane P's checks) | `pickups.c` |
| 0x030066A0-0x030066A2 | (m8 55, 2026-11-18, from lane B's unused reserve) `struct Hop`, the Buer hop: +0 on, +1 off the ground since it began, +2 hops begun | `soma.c` |
| 0x030066A3 | (lane B's reserve, round 3) unused | |
| 0x030066A4-0x030066B3 | (2026-11-19, `m8-soma-mode.md` 58; from lane B's unused reserve) `struct Drain`: what sprites take from Fusion's energy themselves (the blue X's drain), summed and charged to him: +0 u16 energy taken so far, +2 u16 HP charged for it, +4 u16 her energy after his last ordinary frame (the mark compared each frame and put back), +6 u16 his frame count when energy was last taken, +8 u16 parts charged, +0xA u16 the last drain's whole cost; +0xC-+0xF unused | `life.c` |
| 0x030066B4-0x030066C7 | (2026-11-19, `m8-soma-mode.md` 58) `struct Fx`: +0 u16 frames an attack met a sprite a nearer armoured one hid, +2 u16 hits on Mega-X or its shields a heavy weapon would not have made, +4 u16 blue X stopped, +6 u16 ClipdataProcess calls for the blade's own box, +8 the last hiding sprite's slot, +9 the slot it hid, +0xA u16 Core-X shells his attacks met and could not hurt (round 4, `m8-soma-bosses.md` 9.3: their X), +0xC s16[4] the blade's box `swing_clip` last went over | `boss.c`, `soma.c` |
| 0x030066C8-0x030066E5 | (2026-11-19, `m8-soma-mode.md` 63) `struct Efx`, the element hit graphics: two records of 12 B (+0 on, +1 the element, +2 the flip, +3 the sprite frame, +4/+6 s16 the place in world pixels, +8 its clock, +9 the frame whose tiles are in VRAM, +0xA the sprite graphics slot plus one, +0xB the room), +0x18 made, +0x19 dropped, +0x1A OAM entries last frame, +0x1B frames copied, +0x1C the last element | `elemfx.c` |
| 0x030066E6-0x030066E7 | (lane B's reserve, round 3) unused | |
| 0x030066E8-0x030066EF | (round 4, 2026-11-19, `m8-soma-bosses.md` 9.10; lane B's reserve; at 0x030066C8 on lane B's branch, which struct Efx takes here: moved by round 4's integration, `m8-soma-mode.md` 65.12) `struct Yg`, Yakuza's grab: +0 held, +1 grabs, +2 wiggled free, +3 let go by the slam (or his death), +4 Fusion's wiggle counter, +5 presses this hold, +6 u16 frames this hold | `soma.c` |
| 0x030066F0-0x030066FF | (lane B's reserve, round 3) unused | |
| 0x03006700-0x0300675B | (2026-11-19, `m8-soma-mode.md` 61; lane O's round-3 reserve) `struct Breath`, Catoblepas: +0 he breathes, +1 frames toward the next MP, +2 frames to the next cloud, +3 clouds made, +4 his pose's frames after the end, +5 breaths begun, +6 u16 cloud boxes put to the sprites, +8 u16 sprites frozen by either soul (combat.c `sc_freeze`), +0xA u16 frames clouds were drawn, +0xC the five cells drawn (for the VBlank's copy), +0x11 clouds drawn, +0x12 u16 breaths ended, +0x14 six clouds of 12 bytes (age, facing, speed index, place made, first speed). Lane O's red souls (the Bat, the bone, the Merman, Cockatrice) keep their state in `combat.c`'s spear slots (`struct Cmb`, kinds 0x10-0x13; the Merman's drops' bits at a slot's +0xC) | `souls.c`, `combat.c`, `soma.c`, `soma_gfx.c` |
| 0x0300675C-0x0300677F | (round 5, lane O, 2026-11-19, `m8-soma-souls.md` 14; lane O's round-3 reserve) per spear slot k: 0x0300675C + 4k u32 its pictures' frame numbers of the last eight frames (a nibble each, newest first); 0x03006774 + k its target (Fusion's sprite slot + 1, 0 none); 0x0300677A the red soul `souls_red_kind` last answered, +1 its kind, +2 u16 a check (`souls.c`: the kind kept, asked every frame); 0x0300677E-0x0300677F unused | `reds.c`, `souls.c` |
| 0x03006780-0x0300678F | (m9, 2026-11-19, from lane W's unused round-3 reserve) `struct Am`, his menu: +0 the flag that START opened it (0xA5 only: the RAM is not cleared at boot), +1 its step, +2 menus opened, +4 the DISPCNT its V-blank writes, +6 the fade, +7 the page, +8 frames shown, +A his record changed, +B items used, +C to +F the list cursor, slot, list open, main cursor. While the menu is up its working state is in Fusion's `gNonGameplayRam` (0x03001484, 1344 B), which the pause screen owns then (`m9-soma-menu.md` 2); there `struct Wk` grew by the four icon cells and a V-blank count (round 4, lane M, `m9-soma-menu.md` 7). While the menu is up all of OBJ VRAM is its (backed up as Fusion's pause does), with Aria's item icons in OBJ tiles 0x1C0-0x1C7 and 0x1E0-0x1E7, and OBJ palette rows 6 (the icons', Aria's) and 10-14; the room gets them back as it reloads | `amenu.c` |
| (none new) | Lane SW, R2 playtest, 2026-11-22 (`m15-swap-anywhere.md` 4): his menu's SWAP and Samus's pause prompt. His menu: BG0 tiles 0x1F0-0x1F5 (the label) and map row 16 columns 2-7 while its main page shows; one byte more in `struct Wk` (`swap`, in gNonGameplayRam, the menu's own while it is up; batch 14, granted: also its values 0x10 WARP shown, 0x20 WARP's question, 2 the warp chosen, MARS bases only). Samus's pause (the Fusion unit): the L dialogue's own BG0 tiles 0x300-0x33F and the answer groups 0x35C-0x35F, 0x37C-0x37F, 0x39C-0x39F, 0x3BC-0x3BF, map rows 4-5 and 8-9 (VRAM 0x0600C000) while it shows; its answer is the cursor's x (gNonGameplayRam+0x3A). No other RAM, OBJ tile or row | `swapmenu.c`, `amenu.c`; `src/fusion/menu_swap.c` |
| 0x020334FB (Fusion EWRAM, the Fusion unit's slice) | Lane SW, 2026-11-24 (`m15-swap-anywhere.md` 13; granted, R2-ram.md): the station's L+R hold count (frames held, 0xFF spent until L or R is let go), written by the Soma unit's HudDraw (either hero). The castle's count is `aria_swap_state` +2 while no dialogue or landing is up | `swapmenu.c` |
| 0x03006790-0x03006797 | (m8 59, 2026-11-19, from lane W's round-3 reserve) `struct Zaz`, Zazabi's grab: +0 held, +1 grabs, +2 spits, +3 drains turned into HP, +4 Samus's energy kept while held, +6 frames held | `soma.c` |
| 0x03006798-0x030067A7 | (lane D, round 4, 2026-11-19, `m10-doppelganger.md` 5; from lane W's round-3 reserve, moved there from 0x03006A00, which the heavy weapon's IWRAM code takes) `struct Dg`: +0 SELECT swaps, +1 UP+SELECT maps, +2 page swaps, +3 bytes emptied, +4 SELECTs that swapped nothing; +5 EQUIP-page swaps (lane M2, round 5, 2026-11-20, `m10-doppelganger.md` 10); +6..+F unused. His sets themselves are in REC (his record's status area, payload +0x190..+0x197), not here | `doppel.c` |
| 0x03006E60-0x03006E75 | (lane C, round 6, 2026-11-20, `m13-charged-swing.md` 8; lane C's round-6 range 0x03006E60-0x03006E7F, the coordinating session's `r6-ram.md`) `struct Chg`, the charged swing: +0 the count (Fusion's chargeBeamCounter rule), +1 a full charge let go waiting for a swing, +2 the swing running is the charged one, +3 the charged sound's count, +4 this frame's press of B is the let-go's (`soma.c` `CHG_GO`), +5 he holds it, +6..+0xB counters, +0xC u16 the last charged worth, +0xE u16 times 5, +0x10..+0x12 sounds started, +0x13 withheld frames, +0x14 the count at the last let-go, +0x15 the last charged stance. 0x03006E76-0x03006E7F unused | `charge.c` |
| 0x03006E80-0x03006E8F | (round 6's playtest batch, lane E, 2026-11-21, `m8-soma-engine-r6.md` 9-15; lane E's range 0x03006E80-0x03006E9F, the shared notes' `r6-ram.md`, on the same ASSUMED basis as the rows above; in Aria the same addresses are the Samus unit's IWRAM code, so nothing may touch it there) `struct E6`: +0 s32 the speed he met the floor with at his last landing (`souls.c` reads it: a dive kick's landing faster than 6568 is hard, Aria's 9 kick frames), +4 hard landings the Giant Bat cut short, +5 mid-air slides before a one-tile opening, +6 DOWN+A in mid-air with no opening ahead, +7 frames Undine's surface lifted him, +8 Mandragora thrown in a one-tile gap (+4..+8 diagnostic). 0x03006E90-0x03006E9F: `weapons.c`'s `struct Wt` since 2026-11-21 (next row) | `soma.c`, `souls.c` |
| 0x03006E90-0x03006E9F | (the final playtest batch, lane W, 2026-11-21, `m8-soma-weapons.md` 19; lane E's unused 16 bytes, given for this batch by the coordinating session, on the same ASSUMED basis; in Aria the same addresses are the Samus unit's IWRAM code, so nothing may touch it there) `struct Wt`: +0 u32 the sheet of the part unpacked in the third field, +4 its place, +6 that field's unpacks, +7 the packed picture's tiles, +8 u16[3] each part's tiles that hold a pixel, +E frames drawn packed, +F tiles or entries left out (Death's Sickle's three parts) | `weapons.c` |
| 0x03006F80-0x03006F97 | (round 6's playtest batch, lane B, 2026-11-21, `m8-soma-bosses.md` 12; lane B's range of the batch 0x03006F80-0x03006F9F, the coordinating session's `r6-ram.md` "playtest batch", on the same ASSUMED basis as the rows above; in Aria the same addresses hold the Samus unit's IWRAM code, so nothing may touch it there) `struct B6`: +0 ledges let go at a shake, +1 air knockbacks Ridley's claw ended, +2 frames of the present one under the claw, +3 frames since Yakuza's slam while its knockback runs, +4 slams charged by the boss rule, +5 controls given back after one, +6 u16 the last slam's cost, +8 u16 its raw energy, +0xA u16 hits a Core-X's shell or eye refused, +0xC the slot of the last, +0xD B.O.X. centre hits from above, +0xE dive kicks that hit a centre, +0xF charged overhead swings that hit one, +0x10 u16 the last kick's damage, +0x12 the attack being tested (combat.c, soma.c), +0x13 frames an attack met a centre's opening, +0x14 u16 frames a centre stayed hidden, +0x16 u16 frames his box took Samus's height while Yakuza could grab (12.9). 0x03006F98-0x03006F9F: the next row; lane B's round-5 0x03006D79 and 0x03006D7D-0x03006D7F still unused | `boss.c`, `soma.c`, `combat.c` |
| 0x03006F98-0x03006F9F | (the final playtest batch, lane B, 2026-11-21, `m8-soma-bosses.md` 14; the unused end of lane B's batch range 0x03006F80-0x03006F9F, given for it by the coordinating session, on the same ASSUMED basis as the rows above; in Aria the same addresses hold the Samus unit's IWRAM code, so nothing may touch it there) `struct Ob`, counters for the checks of the Omega's opened weak point: +0 his hits on it whose attack box lay wholly below the torso's own box, +1 his hits on it in all, +2 s16 the attack box's top at the last, +4 s16 the torso's own bottom then, +6 s16 the bottom his attacks met then. No patch site, symbol, OBJ tile or palette row | `boss.c` (written from `soma.c` `swing_hit` and `combat.c` `attack_box`) |
| 0x03006FE0-0x03006FEF | (the third playtest batch, lane B, 2026-11-21, `m8-soma-bosses.md` 13; lane B's range of the batch for the final sequence 0x03006FE0-0x03006FFF, the shared notes' `r6-ram.md`, on the same ASSUMED-free basis as the rows above; in Aria the same addresses are the Samus unit's IWRAM code, so nothing may touch them there) `struct Fin`: +0 the Omega's throw (1 asked by its swipe, 2 thrown; back to 0 when he lands kneeling), +1 in the air at the swipe, +2 s16 Fusion's sideways speed the contact code gave, +4 throws, +5 landings, +6 u16 the landing's x, +8 u16 slashes after the X (100 HP each), +0xA u16 the last one's cost, +0xC u16 free-slot questions answered while an escape held slot 7, +0xE the escape (EventCheckOn_Escape) last read; 0x03006FF0-0x03006FFF unused. No patch site; one symbol (`sa_EventCheckOn_Escape`, 0x08060EEC, every base) | `boss.c`, `soma.c`, `combat.c` |
| 0x03006F60-0x03006F77 | (round 6's playtest batches, lane O2, 2026-11-21; the batch's range from the coordinating session, `r6-ram.md`, on the same ASSUMED basis) the Witch's bolts 1 and 2 (12 B each, packed: x, y 1/256 px, vx, vy; `m8-soma-souls.md` 51.7); 0x03006F78-0x03006F7F unused | `blues.c` |
| 0x03006EE0-0x03006F3F | (round 6, lane O2, 2026-11-20; given by the coordinating session, the shared notes' `r6-ram.md`, on the same ASSUMED basis as the rows above; in Aria the same addresses hold the Samus unit's IWRAM code, so nothing may touch it there) +0 `SOUL_POSE`: Aria's player animation + 1 a blue soul holds him in (0 none; `blues.c` writes it, `soma_gfx.c`'s pose hook reads it, `souls.c` clears it at a hit; `m8-soma-souls.md` 50.5; the hook adopted by lane E, round 6, `m8-soma-engine-r6.md` 4: a hand-over leaves it 0, VERIFIED); +1 `BLUE_MET`: the sprites with health the souls' attacks have hit (`combat.c` `attack_box`, wraps; Persephone, 50.1); +2 `SF_STR`: Sky Fish's STR rise now (`blues.c`; read by `souls.c` `souls_swing_atk` and `combat.c` `red_worth` and the kick; 50.3); +3 `CD_FB` and +4 `CD_FB_CELLS` (round 6's playtest batch: a companion drawn in the red souls' tiles where no slot is free, `m8-soma-souls.md` 51.1); +5 `AU_T` and +6 `AU_STARTS` (Alura Une's flower, 51.3); +7 `YF_INT` (the yellow stat soul's INT) and +8 `SOULS_INT_LAST` (diagnostic; 51.5); +9..+0xF unused; +0x10..+0x5F Death's fourth to seventh sickles (four `struct DeS`, 20 B each; 50.2) | `blues.c`, `combat.c`, `souls.c`, `soma_gfx.c` |
| 0x03006E40-0x03006E47 | (lane M2, round 5, 2026-11-20, `m10-doppelganger.md` 10.1; from its round-5 range 0x03006E40-0x03006E5F, the coordinating session's `r5-ram.md`) the Doppelganger's mark beside his HUD: +0 the set drawn plus 1, +1 the label colours it was drawn in, +4 the xor of OBJ tile 0x7A's words as drawn (the glyph is drawn again only when one differs). 0x03006E48-0x03006E5F unused | `hud.c` |
| 0x03006E48-0x03006E4B | (lane PT, 2026-11-21, `m8-soma-souls.md` 43.4; granted in `R1-ram.md`) `struct Gr`, the Giant Ghost's repel: +0 its bolts flying (bit k bolt k), +1 shots repelled, +2 u16 frames its box was live. 0x03006E4C-0x03006E5F unused | `blues.c`, `combat.c` |
| 0x030067A8-0x030067BF | (lane PT, 2026-11-21, `m8-soma-souls.md` 43.4; lane W's old reserve, granted in the coordinating session's `R1-ram.md`) the Giant Ghost's two bolts, 12 bytes each from 0x030067A8 and 0x030067B4 (as the shield's `struct WiBolt`: x, y in 1/256 px, its speed) | `blues.c` |
| 0x030067C0-0x030067C3 | (m8 lane E, round 3, 2026-11-18, `m8-soma-engine-r3.md` 1; lane E's reserve 0x030067C0-0x030067FF) `struct Bdc`: +0 Aria's back-dash flag, +1 swings cancelled into a back-dash, +2 swings or throws begun out of one, +3 the attack clock at the last cancel | `soma.c` |
| 0x030067C4-0x030067C7 | (lane E, round 3, `m8-soma-engine-r3.md` 2) `struct Door`: the area and room Fusion last placed him in, room changes seen, souls a room change ended | `combat.c` |
| 0x030067C8-0x030067E1 | (lane E, round 3, `m8-soma-engine-r3.md` 3) the red souls' wait: a byte per Fusion sprite slot (24 B, frames before a red soul meets that slot again; the Slime's 16), +0x18 frames before every wait has run out, +0x19 the Slime's hits | `combat.c` |
| 0x030067E2-0x030067E3 | (lane E, round 3, `m8-soma-engine-r3.md` 5) `struct Up`: +0 the holding-up count (bits 0-2), UP counted this frame (bit 6), the pose (bit 7); +1 the low byte of his frame count when +0 was written | `soma.c`, `soma_gfx.c` |
| 0x030067E4-0x030067FF | (lane E's round-3 reserve) unused in the shipped images: the canary of `soma-bdcancel` and `soma-uppose`. Round 4 (`m8-soma-engine-r4.md` 8): 0x030067F0-0x030067FF holds `SOMA_PROF`'s scanline counts in the images that define it only (`soma-cost`, the spike `nova_lag.py`), never in those two checks' images. Round 5 (`m8-soma-engine-r5.md` 2.1): its byte +0xE (0x030067FE, the one not in use) holds his tile copy's most scanlines | `soma.c`, `soma_gfx.c` (test define) |
| 0x03006D80-0x03006D8F | (lane E's round-5 range 0x03006D80-0x03006D9F, given by the coordinating session; `r5-ram.md`) struct Bonk, the Hippogryph's bonk pieces (`m8-soma-engine-r5.md` 11): on, age, gone, slot, his place, seed, room, counters. 0x03006D90-0x03006D9F unused | `bonk.c` |
| 0x03006DD4-0x03006DDB | (round 5, lane O5, 2026-11-20, `m8-soma-souls.md` 40.29; in lane O's round-5 range after lane O3's 0x03006DC4-0x03006DD1) `struct Body`, the red souls that move him (Werejaguar, Weretiger, Balore): +0 the use type while the pose and the frame after run, +1 the pounce's start, +2 the lunge's attack clock, +3 frames with no damage left, +4 Fusion's invincibility timer is the count's (no flash), +5 thrown, +6 lunges, +7 poses a landing ended. 0x03006DD2-0x03006DD3 and 0x03006DDC-0x03006DFF unused | `soma.c`, `soma_gfx.c` |
| 0x03006EA0-0x03006EBF | (round 6, lane O, 2026-11-20, `m8-soma-souls.md` 41; lane O's round-6 range 0x03006EA0-0x03006EDF, the coordinating session's `r6-ram.md`, on the ASSUMED basis of the rows above; in Aria the same addresses hold the Samus unit's IWRAM code, so nothing may touch it there) `struct Sight`, what the station's enemies see: +0 this frame's bits (1 the dish's or doll's place, 2 his place hidden, 4 time stopped; `sight_orig.s` tests the byte), +1 the bits the souls set during the frame, +2/+4 the draw place, +6 the palettes negative, +7 the music held, +8/+A/+C u16 AI calls drawn, hidden, not run, +E/+F the negative's area and room, +0x10/+0x12 the draw place set this frame, +0x14 u16 Killer Mantle's kills, +0x16/+0x17 negatives and holds begun, +0x18 the last sprite id redirected, +0x19 the last Killer Mantle killed, +0x1A the held music's group and its +0x1E bit 1. 0x03006EC0-0x03006EDF unused; lane O's 0x03006DDC-0x03006DFF still unused | `sight.c`, `reds.c`, `combat.c` |
| 0x03006EC0-0x03006ECB | (round 6, lane O, 2026-11-20, `m8-soma-souls.md` 41.8; lane O's round-6 range) `struct Mino`, Red Minotaur's axe: +0 the sprite graphics slot it holds plus one (0 none: drawn partly; `combat.c` `lv_free_slot` passes it over and `sc_gfx_slot_held` reports it, cleared when no axe of his is out), +1 the slot its tiles were copied into, +2/+3 the room the slot was chosen in, +4/+6 u16 frames drawn in a slot and partly, +8 the half left out, +9 axes thrown, +0xA OAM entries last frame. 0x03006ECC-0x03006EDF unused | `reds.c`, `combat.c` |
| 0x03006F40-0x03006F5F | (round 6's playtest batch, 2026-11-21, `m8-soma-souls.md` 42; lane O's batch range, the coordinating session's `r6-ram.md`, on the ASSUMED basis of the rows above; in Aria the same addresses hold the Samus unit's IWRAM code, so nothing may touch it there) +0 `PB_WAS`: Fusion's Power Bomb explosion ran last frame (lane O, 42.2); +1..+6 `CURRY`, a byte per spear slot k < 6: the frames the Waiter Skeleton's dish has rested + 1, 0 not resting (lane O-c, 42.10). 0x03006F47-0x03006F5F unused | `combat.c`, `reds.c` |
| 0x03006800-0x03006827 | (m8 lane X, round 3, 2026-11-18, `m8-soma-x.md`; lane X's reserve 0x03006800-0x0300683F) `struct XLane`: +0 OBJ row 2 borrowed by a soul, +1 times given back, +2 u16 X kinds chosen on his figures, +4/+6 u16 the energy and missiles last read, +8 u16[16] Fusion's row 2 kept while a soul borrows it; 0x03006828-0x0300683F unused (the soma-x checks' canary). Nothing of the unit may touch it with his switch clear: in Aria the same addresses hold Samus's IWRAM code (lane X found it, `m8-soma-x.md` 2.3) | `xpar.c`, `soma_gfx.c` |
| 0x03006840-0x03006BFF | (2026-11-19, `m8-soma-weapons.md` 18) **code**: the Soma unit's IWRAM code (`unit.json` "iwram", `weapons_iw.s`: a heavy weapon's turn and unpack as ARM; the image 0x03006840-0x03006A3B, 508 bytes, sentinel words at both ends; since 2026-11-21 with the packed turn of Death's Sickle's parts, `m8-soma-weapons.md` 19, 0x03006840-0x03006BDB, 924 bytes), copied in by `weapons.c` `sw_iw_ready` when the range reads all zero, used only while both sentinels read right. In Fusion only: Fusion's start-up clears IWRAM below 0x03007E00; in Aria the Samus unit's IWRAM code (0x03006400-0x03006FFF) takes the same addresses, after Aria's start-up cleared them. ASSUMED free on the soma-in-fusion canary (0x03005630-0x03007BFF) and MARS's allocations from 0x03005630 (about 0x170 bytes); `soma-weapon-gfx` asserts the range was never found foreign | `weapons.c`, `weapons_iw.s` |
| 0x03006C00-0x03006C3F | (round 5, lane O2, 2026-11-20; given by the coordinating session, the shared notes' `r5-ram.md`: round 5's lanes each have a range in 0x03006C00-0x03006FFF, above the unit's IWRAM code, on the same ASSUMED basis as the rows above; in Aria the same addresses hold the Samus unit's IWRAM code, so nothing may touch it there) for the blue souls' companions (`m8-soma-souls.md` 19); since 2026-11-20 (the blue souls' lane, continuing lane O2): +0..+0x15 `struct Cd`, the companion drawer (`m8-soma-souls.md` 20: the companion out, affine, slot + 1, drawn this frame, the rooms its slot and tiles were taken in, the frames drawn and copied (u32 bits), scale x and y, frames drawn, the MP count); from +0x16 the companion's own state, one at a time (+0 nonzero while out): Witch's `struct Wi` +0x16..+0x29 (21), Bone Pillar's `struct Bp` +0x16..+0x3F (22), Cagnazzo's `struct Cg` +0x16..+0x1B (23), Big Golem's `struct Bg` +0x16..+0x1F (24); (lane O2c) Creaking Skull's `struct Cs` +0x16..+0x37 (27), Persephone's `struct Pe` +0x16..+0x21 (28); (lane O2d) the familiars' state and +0xD at +0x16, +0x17 and their 16.16 words word-aligned from +0x18: Imp's `struct Im` +0x18..+0x2F (32), Alastor's `struct Al` +0x18..+0x37 (33), Death's state and count at +0x16, +0x17 and two `struct DeS` sickles +0x18..+0x3F (34) | `blues.c` |
| 0x03006C40-0x03006C4F | (round 5, lane S, `m12-sax-soma.md`; from lane S's round-5 reserve 0x03006C40-0x03006D3F, the coordinating session's note `r5-ram.md`: above the unit's IWRAM code, Fusion's start-up clears it; 0x03006C60-0x03006CBF reserved, next row) `struct Mh`, the SA-X's Soma (the mirror): +0 the red-soul interface's owner byte (0xA5 while the mirror's soul slots run lane O's code; `combat.c` `sc_red_hits`, `sc_stone_hits` and `missile_box` in `souls.c` and `reds.c` read it), +1 the mirror on (1) or its defeat path (2), +2 the SA-X sprite's slot, +3 a soul of its out, +4/+8 a hit of its pending and its figure, +5 its frame, +6 the frame its tiles hold, +7 its weapon's sheet in VRAM, +A its OAM entries, +B its flash, +C frozen, +E the SO-X's act (lane SX), +F the freeze lockout's frames left (lane M, batch 16, `m14-sox.md` 15.6; granted in R2-ram.md) | `mirror.c`, `combat.c`, `souls.c`, `reds.c` |
| 0x03006C60-0x03006CBF | (round 5, lane S, `m12-sax-soma.md` 8.1; used since round 5's integration switched the mirror to lane O's `reds_owner`, `m8-soma-mode.md` 67) the mirror's own copy of lane O's per-slot side state of its round-5 red souls (16 B a slot for slots 0-5: +0 trail 2 x u32, +8 picture frames u32, +0xC 16.16 fraction u16, +0xE target u8, +0xF spare), given to lane O's code by a pointer in its owner record; 0x03006C50-0x03006C5F: next row | `mirror.c` (lane O's `reds.c` through the pointer) |
| 0x03006C50-0x03006C57 | (round 6, lane S, `m12-sax-soma.md` 13.2; from lane S's round-5 leftover) `struct SaxRule`, the counters of the rule for the SA-X's monster and Core-X: +0 swings that met either and were refused, +2 charged strikes let through to the monster, +4 soul hits refused, +6 red soul hits let through to the Core-X | `mirror.c` (called from `soma.c` `swing_hit`, `combat.c` `attack_box`) |
| 0x03006C58-0x03006C5F | (round 6, lane S, `m12-sax-soma.md` 14.1) `struct Stone`: Soma petrified by the mirror's Catoblepas (Aria's stone): +0 on, +1 the presses still needed (15 at the start), +2 starts, +3 frees, +4 presses, +5 hits taken meanwhile, +6 frames | `mirror.c`; `soma.c` `soma_update` and `life.c` `soma_take_damage` test +0 |
| 0x03006CC0-0x03006CD7 | (round 5, lane S, `m12-sax-soma.md` 8.1; used since round 5's integration, `m8-soma-mode.md` 67) the mirror's six u32 hit masks for lane O's owner record (+4: bit 0 set when a box of its soul meets him; the arrow, seekers and the web stop on it); 0x03006CD8-0x03006D3F: next row | `mirror.c` (lane O's `reds.c` through the pointer) |
| 0x03006CD8-0x03006D33 | (round 6, lane S, `m12-sax-soma.md` 14) `struct MBlue`, the mirror's Catoblepas (its breath, +0x20 its five clouds, 12 B each), Alura Une and Persephone (their state, the heal's remainder, counters, +0x18 the SA-X's most health); cleared when the mirror comes; 0x03006D34-0x03006D3F: next row | `mirror.c` |
| 0x03006D34-0x03006D3F | (the final playtest batch, lane S, 2026-11-21, `m12-sax-soma.md` 17; lane S's leftover after `struct MBlue`) `struct Ma`, the mirror against the screen: +0 frames its whole body has been on the screen, +1 its tell's frames left, +2 what follows the tell (1 the kick left, 2 right, 3 the air swing), +3 the line applies (from its first landing), +4 u16 frames a rise was stopped at the line, +6 tells, +7 jumps let go of at the line, +8 air attacks held back (not seen long enough), +9 second jumps and Hippogryphs refused for room, +0xA u16 the line (the highest its feet may rise to, Fusion sub-pixels); cleared when the mirror comes | `mirror.c` |
| 0x03006D40-0x03006D5F | (round 5, lane R, 2026-11-19, `m11-soma-elements.md`; lane R's round-5 range from the coordinating session) `struct El`, the enemy elements: +0 the last hit's effect index, +1 its kind (weak, resisted), +2/+4 u16 the last sprite's weak and resisted elements, +6 its owner's sprite id, +7 the area, +8/+9 hits on a weakness and resisted hits, +A curse bonuses, +B Milican's freezes, +C/+D the checks' stand-in slot and owner id (images built with `SOMA_EL_TEST` only), +E the last multiplier, +F a Curse met, +0x10 u16 the attack in hand's elements (for `boss.c` boss_attack), +0x12 Zazabi's hits through the rule; +0x13 unused; +0x14 u16 the hit song asked last, +0x16 hits that asked (`sound.c`); (2026-11-20, `m11-soma-elements.md` 8-9) +0x17 sprites his attacks met and could not hurt (their stun timer set, `boss.c` boss_turned), +0x18 targets a shield that is not armour hid, +0x19 that shield's slot (`boss.c` boss_shielded), +0x1A sprites his Screw Attack (the Giant Ghost's body) killed (`combat.c` screw_touch); (round 6, `m11-soma-elements.md` 14) +0x1B sprites Black Panther's dash killed (`combat.c` sc_panther_blocks); +0x1C-+0x1F unused; the table is ROM | `elements.c`, `boss.c`, `combat.c`, `sound.c` |
| 0x03006E00-0x03006E3F | (round 5, the blue souls' lane continuing lane O2, 2026-11-20; given by the coordinating session, the shared notes' `r5-ram.md`, on the same ASSUMED basis as the row above; no round-5 branch names anything in 0x03006E00-0x03006EFF, checked by the coordinating session; in Aria the same addresses hold the Samus unit's IWRAM code, so nothing may touch it there) reserved for the blue souls' companions' own state beyond `struct Cd` +0x16..+0x3F (`m8-soma-souls.md` 25: Creaking Skull's pieces, Death's sickles, the familiars); +0..+1 Great Armor's song count and the call it counts from (`m8-soma-souls.md` 26); +2..+3 unused; (lane O2c, `m8-soma-souls.md` 27) +4..+0x23 `struct CsPos`, Creaking Skull's pieces' and bite's 16.16 places; (lane O2d, `m8-soma-souls.md` 34) +0x24..+0x37 Death's third sickle (`struct DeS`), +0x38 the call it counts from, +0x39 sickles made; +0x3A..+0x3F the familiars' last room and his whole pixel then (`fam_door`) | `blues.c` |
| 0x030062C0-0x0300636F | sound: header copies, counters (**moved by the integration** from 0x03006180) | `sound.c` |
| 0x03006370 | (not the Soma unit's: the Fusion unit's, the Samus playtest mode only, 2026-11-15; since R1 lane S2 every image with AOF_SHIP_DEPART) the ship's departure: bits 0-1 0 nothing, 1 leaving, 3 the scene's ships seen, 2 handed over; bit 3 (R2 lane GF) the flight's scene seen; bit 2 (lane S2) the flight after the Omega, which hands over to the landing's arrival | `src/fusion/crossing.c` |
| 0x03006371-0x0300637F | (not the Soma unit's: the Fusion unit's, the Samus playtest mode only, 2026-11-15; given to the way back; since R2 lane GF every image with AOF_WAY_BACK) 0x03006371 the return arrival's request: 1 = the next GunshipInit gives the new game's release (`m7-samus-mode.md` 8.4); 0x03006372-0x0300637F unused | `src/fusion/crossing.c`, `hooks.s` |
| 0x03006140-0x03006175 | the moves (2026-11-12): afterimage kind and frame, the Hippogryph rise, 12 places of his for the afterimages, Aria's second vertical acceleration (+0x34) | `soma.c`, `soma_gfx.c` |
| 0x03006176-0x03006177 | (m8, 2026-11-17, the Soma mode) the mid-air slide: its flag, slides begun in the air | `soma.c` |
| 0x03006178-0x0300617F | (m8, 2026-11-17) experience from station kills: the growth flag the store keeps, levels gained, the last award, kills, the last sprite id and area | `hero.c` |
| 0x03006D60-0x03006D6F | (round 5, lane B, 2026-11-19, `m8-soma-bosses.md` 10.4; lane B's round-5 range 0x03006D60-0x03006D7F, `r5-ram.md`) `struct Om`, the Omega Metroid's swipe: +0 swipes, +1 swipes before its X (his HP to 1), +2 held kneeling, +3 holds, +4 holds ended, +5 HP and MP given back at the X, +6 Samus's wiggle counter, +7 the event at the last swipe, +8 u16 her second counter (180 frees him), +A u16 frames held, +C u16 his HP before the last swipe, +E after it; 0x03006D70-0x03006D7F: the next row | `boss.c`, `soma.c` |
| 0x03006D70-0x03006D7C | (round 5, lane B, 2026-11-20, `m8-soma-bosses.md` 11; lane B's round-5 range) 0x03006D7A u16 the HP his HUD last drew, 0x03006D7C u8 1 = drawn and not overwritten since (`hud.c` `draw_hp`); 0x03006D70-0x03006D78 the scanline stamps of `SOMA_PROF` (test images only): +0 the in-game frame's last line, +1 frames, +2 HudDraw's first, +3 SamusUpdateGraphics's, +4 SamusDraw's, +5-+8 inside his HUD; 0x03006D79, 0x03006D7D-0x03006D7F unused | `hud.c`, `life.c`, `soma_gfx.c` |
| 0x03006FA0-0x03006FBC | (round 6's playtest batch, lane R, 2026-11-21, `m11-soma-elements.md` 16; lane R's range 0x03006FA0-0x03006FBF, given by the coordinating session from the shared notes' `r6-ram.md` pool, on the same ASSUMED-free basis: above the Soma unit's IWRAM code, Fusion's start-up clears it; in Aria the same addresses are the Samus unit's IWRAM code, so nothing may touch them there) `WWAIT`, 24 bytes: per sprite slot, frames before his swing meets it again (Aria's weapon record +0x17 + 1, counted down by `swing_step`); `WMET` u32 at +0x18: the slots whose wait ran out this swing; (the second small batch, `m11-soma-elements.md` 20) `WREHIT` at +0x1C: the slot `swing_hit` tests is met again (no charged hit); +0x1D-+0x1F unused | `soma.c` |
| 0x03006FC0-0x03006FDB | (round 6's third batch, lane S, 2026-11-21, `m12-sax-soma.md` 16; lane S's range of the batch 0x03006FC0-0x03006FDF, the coordinating session's `r6-ram.md` pool, on the same ASSUMED-free basis: above the Soma unit's IWRAM code, Fusion's start-up clears it; in Aria the same addresses are the Samus unit's IWRAM code, so nothing may touch them there) `struct Mx`: +0 his time slowed (the mirror's Chronomage; `soma.c` `soma_update` tests it), +1 this frame his update and animation skipped (`soma_gfx.c` `sa_hero_draw` tests it), +2 u16 frames of the slowdown left, +4 u16 keys newly pressed on skipped frames, +6/+8 u16 updates run and skipped, +0xA slowdowns begun, +0xB frames since his last update, +0xC hits that threw him by Aria's quarter rule, +0xD sets taken mid-fight, +0xE its gun's shot (0 flying, 1 a wall, 2 him), +0xF its Cockatrice's stones, +0x10 u16 his ATK when its set was taken, +0x12 its transformation handed to Fusion's SA-X, +0x13 the white blend 0-32, +0x14 u16 the SA-X's own frames copied while he is the hero, +0x16 the last hit's side, +0x17 gun shots that met him, +0x18 u16 his frame count at the hand-over; +0x1A-+0x1F unused (0x03006FDC-0x03006FDF lane S's still, used since round R1 batch 2 by `src/fusion/swap.c`: +0 a swap's fade, +1 the kind of "Save data?" prompt shown (lane S2: 0 Fusion's own, 1 the station's, 2-4 the ship's; it was the test answer), +2 swaps begun, +3 Samus the hero of a fresh MARS arrival (crossing.c); 0x03006D34-0x03006D3F taken by the final playtest batch's `struct Ma`, its own row) | `mirror.c`; `soma.c` (+0), `soma_gfx.c` (+1) |

EWRAM 0x0203E800 (Fusion's) is his record buffer, used inside one call. EWRAM 0x02018000-0x02019BFF (m8 lane W,
round 2, `weapons.c`): the heavy weapon's turned picture (1 KiB) and two unpacked weapon parts (3 KiB each); since
2026-11-21 (`m8-soma-weapons.md` 19) the picture 0x02018000-0x020183FF, a spare tile 0x02018400-0x0201841F and three
unpacked parts side by side 0x02018420-0x02019B9F (0x02019BA0-0x02019BFF unused), inside
the range `port-ram-watch.md` measured free, 0x02018000-0x0201AFFF (ASSUMED still free on every route: measured
there, not re-measured by the integration); nothing else in `src/` names it (the integration's grep, 2026-11-17). EWRAM
0x0201A000-0x0201AFFF (m8 lane P, round 3, only with `SOMA_PICKUPS`, `pickups.c` `struct Cb` to 0x0201AE5B, a canary
over 0x0201AE80-0x0201AFFF in `soma-canister-break`): a broken canister's sequence (its tiles prepared at the room's
load, its souls), in the same measured-free range after lane W's; nothing else in `src/` names it (the integration's
grep, 2026-11-18). EWRAM 0x02019C00-0x02019DFF (round 5, lane S, `m12-sax-soma.md`, `mirror.c` `struct Mir`): the SA-X's Soma, its set, place, figures, AI, counters, lane O's owner record for its soul slots (+0xC4, 0x1C B, round 5's integration) and its six soul slots (and, round 5 night, its Buer, Flying Armor, Slime trails and its sounds' header copy; round 6, its dive kick's state at +0xBD and +0x1FC-+0x1FF, two pads before; all inside the same 0x200 bytes), set up when the mirror comes (cleared then); in the same measured-free range, between lane W's and lane P's; 0x02019E00-0x02019FBF (lane SX, round R2, 2026-11-22, `m14-sox.md`; granted in R2-ram.md): `sox.c` `struct Sox`, the souls of the steal and of the return (0x198 bytes used; batch 16, lane M: +0x2B, a pad
before, counts the Lightning Dolls the return gave, `m14-sox.md` 15.3; no new RAM); `struct Mir` is also the SO-X's state at the Omega (the mirror is over by then); 0x02019FC0-0x02019FFF the `soma-sax` checks' canary (moved there from 0x02019E00 by lane SX). IWRAM of lane S's, lane SX's since R2: `struct Mh` +0xE (0x03006C4E, its padding) the act, +1 set to 3 while an act runs (only `soma_gfx.c`'s two hooks test it non-zero; every other wants 1); `struct Mx` +0/+1 set during the steal (his update skipped: the stun). His record: status byte +8 bit 1, his souls taken (bit 0 the charged swing). Fusion RAM he writes (round 6, lane O, `sight.c`): gSamusData's x and y during a chosen sprite's AI call, put back after it; while Chronomage's clock is out Fusion's EWRAM palettes 1 and 3 (0x02035000-0x020353FF and 0x02035800-0x02035BFF: the negative, and the colours as they were) and gColorFading +4 (the V-blank transfer), and around the music's hold gMusicInfo +0x20 and the TrackData +0x1C and +0x1E of groups 0-3 and 6, each put back. Fusion RAM he writes: Samus's position, pose
and velocities as before; her equipment only through Fusion's own pickup code, and her first 12 bytes of
`gEquipment` while Fusion chooses an X's kind on his figures, given back at once (lane X, round 3);
`gSamusAnimationInfo` +0 at his death; `gPreventMovementTimer` (0x03001348) while the LEVEL UP sign stands the world
still (lane E, round 3) and while a broken canister's souls fly to him (lane P, round 3), and the canister box
sprite's pose (+0x24) while it is held.

**OBJ tiles and palette rows, Soma in Fusion.** His 64 x 64 cell: tiles 0x00-0x0F, 0x20-0x2F, 0x40-0x4F, 0x60-0x6F.
The weapon (round 2, lane W, `weapons.c`): 0x10-0x1F and 0x30-0x3F, the tiles of the weapon's frame drawn, copied
when the frame changes (they were the short sword's sheet before). The spear: 0x80-0x83 and 0xA0-0xA3; the Slime (m8 23, 39): 0x84-0x85, 0xA4-0xA5, 0x9A and 0xBA (its head's two cells and its trail's four); Buer's wheels (m8 24, 40): 0x86-0x87 and 0xA6-0xA7, its flames 0x9B, 0xBB and 0xBC; the Giant Ghost and Flying Armor (m8 35, 37): 0x88-0x8F and 0xA8-0xAF; Mandragora (m8 36): 0x90-0x99 and 0xB0-0xB9 (and, while Samus's code carries him in the elevator pose, the
elevator's floor panel in 0x90-0x95 and 0xB0-0xB5: m8 43, souls are cleared for a ride); the damage numbers (m8 46):
0x9D-0x9F and 0xBD-0xBF, the last of lane E's tiles, measured free of anyone else's entries while he plays and copied every frame they show (Samus's beam tiles; not restored: fine
while every return to Samus is a fresh start of Fusion, a swap in place would have to reload them). OBJ palette rows
0 (his), 1 (the weapon in his hands, its own colours: lane W, round 2), 2 (the spear, while one is out), all through Fusion's Samus palette buffer. OAM matrices 25 (the ghost growing and shrinking, m8 35) and 26-31. (Round 6, lane O, `m8-soma-souls.md` 41.8, with the coordinating session's OK) Red Minotaur's axe, while it is out: a whole sprite graphics slot the room's set leaves free (OBJ tiles 0x200 + 0x40 slot to + 0x3F and palette row 8 + slot), the second-highest such slot when there are two or more, else the highest, only one `combat.c` `sc_gfx_slot_held` says nobody holds (the blue companions and Shadow Knight, the LEVEL UP sign, the bonk pieces, a broken canister, and every slot in the SA-X's room where lane S's mirror and the monster take 0x200-0x3FF and rows 8-12); the other users of the free slot are given another (`lv_free_slot` passes the axe's over). With none, seven of its eight halves in the red souls' tiles and row 2.
Fusion's track groups 2, 3 and 7.

Round 3 (2026-11-18), added by the integration from the lanes' notes:
- **Lane O's red souls** take tiles inside the spear's and Mandragora's, time-shared because one red soul is equipped
  at a time: the Skeleton's bone 0x80-0x81 and 0xA0-0xA1, the Bat's cell 0x90-0x97 and 0xB0-0xB7, the Merman's mouth
  0x90-0x91 and 0xB0-0xB1 and its drops 0x92-0x95; row 2; the bone's OAM matrix is 31 - slot, as the spear's.
- **Cockatrice and Catoblepas** (2026-11-19, `m8-soma-mode.md` 61): Cockatrice's beam 0x90-0x93 and 0xB0-0xB3 and its
  eye 0x94-0x95 and 0xB4-0xB5 (inside the red souls' time-shared range), OAM matrix 31 - slot; Catoblepas's clouds
  0x80-0x95 and 0xA0-0xB5 (three 16 x 16 places and two 32 x 32 ones as 32 x 16 halves), only while no red soul is
  out; both row 2. The damage numbers' 0x9D-0x9F and 0xBD-0xBF are left alone.
- **Row 2 is given back**: the first frame no soul borrows it, Fusion's own colours are written back (lane X, X2), so
  a red X drawn from it after a soul is gone shows Fusion's red. While a soul is out a red X still shows the soul's
  colours (`m8-soma-x.md` 2).
- **The element hit graphics** (2026-11-19, `m8-soma-mode.md` 63): columns 8-31 of the two tile rows of the LEVEL UP
  sign's slot (the highest sprite graphics slot the room's set leaves free: slot 7, tiles 0x3C8-0x3DF and 0x3E8-0x3FF,
  in most rooms) and that slot's palette row (Aria's row 6, 7 or 8 written there), only while an effect is out (at most
  40 frames after a hit; since `m8-soma-mode.md` 64 every hit of his blade makes one); none while the sign shows a row other than its own or while a broken canister's pictures are
  out (`elemfx.c`). OAM entries in front of his parts, priority one over his.
  **Yakuza's room** (lane SX, batch 15, `m14-sox.md` 14.2; granted by the coordinating session, R2-ram.md): in Main
  Deck room 86 (no slot free there), a hit on Yakuza draws its effect in **OBJ tiles 0x148-0x15F and 0x168-0x17F**
  (columns 8-31 of tile rows 10-11, Fusion's common sprites) with **OBJ palette row 13**, only while such an effect is
  out; each of its 24 tiles is written back from `sCommonSpritesGfx` (ROM, `symbols.txt`) when it ends or the room
  changes.
- **The Hippogryph's bonk pieces** (round 5, lane E, `m8-soma-engine-r5.md` 11; `bonk.c`): column 5 of the first tile
  row of the LEVEL UP sign's slot (slot 7: tile 0x3C5, in most rooms; one 8 x 8 cell, the five pieces share it) and that
  slot's palette row (Aria's row 6 written there, as the sign and the row-6 hit effects write it), only for the second
  or so the pieces fall after a bonk; none while the slot is held (a broken canister, Shadow Knight) or a hit effect of
  another row is out. Up to five OAM entries at his priority.
- **The LEVEL UP sign** (lane E): the first five tiles of the highest sprite graphics slot the room's set leaves free
  (slot 7, tiles 0x3C0-0x3C4 and 0x3E0-0x3E3, in most rooms) and that slot's palette row (8 + slot), only while the
  sign shows (about 1 s); OAM matrix 24.
- **A broken canister** (lane P, only with `SOMA_PICKUPS`): tiles 0x3C0-0x3FF and row 15 (sprite slot 7, Fusion's
  unused debug sprite's), and 0x380-0x3BF and row 14 when the room's set leaves slot 6 free, only from the touch to
  the box's release (MARS's box loads its own graphics there right after); OAM entries up to 100, before his body.
  The sign and the canister share slot 7 at different times (INFERRED: each stops the world, so no kill raises a
  level during a canister's sequence and no canister is touched while the sign shows; not checked). Lane E counted
  17 of Fusion's 130 sprite sets that reach slot 7; the sign's free-slot test reads the set, the canister's checks
  only the slot's index (for lane P). **Since round 4 (lane P, P9, `m8-soma-pickups.md` 19)** the canister's test counts the
  graphics lengths too and takes the two highest free slots (7 and 6 in 20 of 25 canister rooms; slot 1 and row 9 in
  Main Deck room 35; slot 7 alone in Sector 3 room 19; none, so no break, in Main Deck room 69 and Sector 4 rooms 6
  and 28).
- **Fusion's location banner** (round 6's playtest batch, lane E, `m8-soma-engine-r6.md` 14): a room's or an area's name
  (sprite slot 0, PSPRITE_AREA_BANNER) shows from the set's slot when the room's set has the banner, else Fusion copies
  its tiles and colours into graphics slot 7 (tiles 0x3C0-0x3FF, OBJ palette row 15; mf `LocationTextLoadGfx`), a slot
  the set leaves free. While it shows from a slot, that slot is not free to his pictures: `combat.c` `lv_free_slot` skips
  it and `sc_gfx_slot_held` names it (7); the element hit effects, the LEVEL UP sign and the bonk pieces that hold it
  stand aside (`sc_slot_banner`).
- **Fusion's escape sheet** (the third playtest batch, lane B, `m8-soma-bosses.md` 13.3, 13.4): while an escape is on
  (Fusion's `EventCheckOn_Escape`: the boiler meltdown, the restricted lab, the orbit change; on MARS the last only in the
  Omega's room), Fusion keeps its escape sheet in graphics slot 7 (tiles 0x3C0-0x3FF, OBJ palette row 15; mf
  `EscapeStart`, `EscapeCheckReloadGraphics` at each room load): the timer's digits, and in the Omega's room the gunship's
  beam (tiles 0x3CB, 0x3CD, 0x3D2 in the gunship's row 10). Slot 7 is then never free to his pictures: `combat.c`
  `gs_set_free` takes `boss.c` `boss_fusion_slots`'s bit 7, so the LEVEL UP sign, the element hit effects, the bonk
  pieces, the blue companions, Shadow Knight and Red Minotaur's axe choose another slot or none (in the Omega's room,
  whose set leaves no other, none); a companion that held it when the escape began chooses again (`blues.c`,
  `combat.c` `sc_slot_fusion`). Nothing claimed.
- **Fusion's boss sheets loaded at run time** (lane PT, 2026-11-21, `m8-soma-souls.md` 43.2; the lead: "Red Minotaur
  messed up Ridley's graphics during his fight when used"): Ridley's sheet (all eight graphics slots, tiles
  0x200-0x3FF, and OBJ rows 8-15; mf `RidleyPreSpawnTurningIntoRidley`) and Zazabi's and Arachnus's (their Core-X's
  "Loads 8 graphics rows") come in beyond the room's set, which held only the frozen body or the Core-X. While one of
  them is there, or the sprite turning into it, `boss.c` `boss_fusion_slots` answers every slot, so `gs_set_free` gives
  none: Red Minotaur's axe is drawn partly (his tiles 0x80-0x9B, row 2), and the LEVEL UP sign, the element hit
  graphics, the bonk pieces, the companions and Shadow Knight have no picture there; an axe already in a slot when the
  sheet comes in is drawn partly from that frame. Nothing claimed.
- **Shadow Knight** (round 4, lane O2, `m8-soma-souls.md` 9): while it is drawn, the room's highest free sprite
  graphics slot (the LEVEL UP sign's `lv_free_slot`: tiles 0x200 + 0x40 x slot, 64 of them; slot 7, 0x3C0-0x3FF, in
  most rooms) and its palette row (8 + slot); not drawn while the sign or a broken canister holds that slot. OAM matrix
  25 (the Giant Ghost's) during its 32 frames of growth. The element hit graphics (`m8-soma-mode.md` 63), which take columns 8-31 of the same slot
  and its row, stand aside while the knight is out (round 4's integration, `m8-soma-mode.md` 65.7).
- **The blue souls' companions** (round 5, the blue souls' lane continuing lane O2, `m8-soma-souls.md` 20, 21):
  `blues.c`'s drawer takes the same slot, its tiles and row as Shadow Knight above (the knight is drawn by it since),
  for whichever companion is out (Witch's shield 16 of the 64 tiles, Bone Pillar's pillar and flames 60, Cagnazzo's
  fist at most 20, Big Golem 60), copied by DMA 3 in the V-blank, and OAM matrix 25 while one grows or shrinks;
  the element hit graphics stand aside while any is out. No patch site.
- **Creaking Skull's neck** (round 5, lane O2c, `m8-soma-souls.md` 27): the drawer's slot (all 64 tiles) and row, its
  pieces drawn turned (affine double size): the head with OAM matrix 25, the two other pieces with the matrices of the
  two highest Fusion sprite slots that hold no sprite that frame (Fusion's `SpriteDraw` turns a sprite with its own
  slot's matrix, 0-23; only 0-16 in Main Deck room 13, lane S's 17-23 there). No patch site.
- **Imp** (round 5, lane O2d, `m8-soma-souls.md` 32): the drawer's slot (18 of its 64 tiles) and row. No OAM matrix,
  no patch site.
- **Alastor** (round 5, lane O2d, `m8-soma-souls.md` 33): the drawer's slot (32 of its 64 tiles) and row, drawn turned
  (affine double size) with OAM matrix 25 while it is out. No patch site.
- **Death's sickles** (round 5, lane O2d, `m8-soma-souls.md` 34): the drawer's slot (up to all 64 tiles) and row, up to
  three sickles drawn turned (affine double size): the first with OAM matrix 25, the others with the matrices of the
  two highest Fusion sprite slots that hold no sprite that frame (as Creaking Skull's neck). No patch site. **Round 6**
  (lane O2, 50.2): up to **seven** at once, the others with the matrices of the **six** highest empty Fusion sprite
  slots (in Sector 1 room 21 measured: 18-23; Main Deck room 13 only 0-16, lane S's mirror); a sickle with no free
  matrix is not drawn that frame. The drawer's slot and row as before (seven sickles show seven frames at most).
- **A companion where no slot is free** (round 6's playtest batch, lane O2, `m8-soma-souls.md` 51.1): the red souls'
  tiles 0x80-0x9C and 0xA0-0xBC and OBJ row 2 (its colours through `soma_gfx.c`'s row-2 path), only while no red soul
  is out (`combat.c sc_red_tiles_free`); a red soul thrown takes them back at once.
- **Sky Fish, Devil, Manticore and Curly** (round 6, lane O2, `m8-soma-souls.md` 50.3, 50.4): no OBJ tiles, row, OAM
  matrix or patch site of their own; his body drawn by `soma_gfx.c` with Aria's player animations (9, 52, 10, 25;
  32-35, 42-44, 75-77) through the pose hook (`SOUL_POSE`, 50.5); `souls.c` struct Dk +4 = 4 (`DK_POSE`) while a soul
  holds his pose (no control), the state in `struct Cd` +0x16 (`struct Sf`, `struct Dv`).
- **His canisters drawn whole** (lane P, round 4, P12, only with `SOMA_PICKUPS`, `m8-soma-pickups.md` 25): IWRAM
  0x03006500-0x0300651F (`struct Cn`, lane P's round-2 reserve; 0x03006520-0x0300653F still free); eight OBJ tiles of
  the **lowest** sprite graphics slot the room's set leaves free (its tiles 0x200 + 0x40 slot to + 3 and + 32 to + 35)
  and that slot's palette row (8 + slot), in a room with a canister spot while it stands; OAM entries before his body's.
  It shares a slot with the LEVEL UP sign or Shadow Knight (both the highest free) only where the set leaves one slot
  (Main Deck 35: slot 1; Sector 3 room 19: slot 7): not measured together. Round 5 (`m8-soma-pickups.md` 28): there
  the **LEVEL UP sign stands aside** while the canister stands (`struct Cn` +0x0D `held`, the pad byte until now;
  `soma_pk_can_slot`; combat.c `lv_aside`): no tiles, row or OAM of the sign's; nothing new claimed. Shadow Knight and
  the element hit graphics keep the slot as built (the lead). **Batch 16, lane G** (`m14-foreign-items.md` 15): every
  canister of the room stands in that one slot (five OAM entries each), and the soul's tiles are there twice: four
  more OBJ tiles of the same slot (+ 4, + 5, + 36, + 37) for a second kind's colours on four more indices of the same
  row. No other tile, row, RAM or patch site. The spare BG row of MARS's alternate tank metatiles (P6, `struct Px`
  +4) is now shared with MARS's items of that row in the room (theirs kept, ours on the free indices): no new row.
- **A canister broken by his hit; the box's small text; a hit's deferred steps** (lane P, round 5, only with
  `SOMA_PICKUPS`, `m8-soma-pickups.md` 32, 36): IWRAM 0x03006520-0x03006534 (`struct Ht`, the rest of lane P's
  round-2 reserve; 0x03006535-0x0300653F unused). No OBJ tiles or palette rows; the box's small rows are drawn into
  Fusion's own line buffers (EWRAM 0x02000000-0x02000FFF, as MARS's RenderMessage draws). Hooks: `numbers.h` renames
  the unit's `sa_ClipdataProcess` calls to `soma_pk_clip` (`reds.c` and `souls.c` now include `numbers.h`); `soma.c`
  `soma_update` calls `soma_pk_step` before `sc_tick` (marked lane P).
- **A canister broken by Samus's hit** (R2 lane D, 2026-11-22, only with `SOMA_PICKUPS` and `--one-pool`;
  `m14-drops.md` 4): the same `struct Ht`, `struct Cn` and `struct Cb` as his (one hero is in play at a time), `struct
  Ht` +2 values 7-9 new. No new RAM, OBJ tiles, palette rows or sites. Hooks: `soma.c` `soma_update`'s Samus branch
  calls `soma_pk_step_her` before `sa_SamusUpdate`; `soma_gfx.c` `sa_hero_draw`'s Samus branch calls
  `soma_pk_draw_her` before `sa_SamusDraw_orig` (the canister and the break's entries from `gNextOamSlot`, then
  hers; marked lane D). **Both hooks also run in the castle** (the Samus unit's `sm_update` runs Fusion's own
  `SamusDraw` inside its IWRAM swap), where 0x03006500-0x0300667F is the Samus unit's IWRAM code and 0x0201A000 Aria's
  EWRAM: every path of hers asks `on_station()` (`REG_IME != 0`; the castle's swap runs with the interrupts off) and
  does nothing in the castle (measured: without it her castle stopped within a second, `m14-drops.md` 4).
- **His pickup box** (lane P, round 4, only with `SOMA_PICKUPS`, `m8-soma-pickups.md` 23): every box's text in EWRAM
  0x0201AE80-0x0201AF7F (lane P's, after `struct Cb`; 0x0201AF80-0x0201AFFF the checks' canary; `struct Pk`'s text
  at 0x03006410 is unused since), and colour 15 of the box's own OBJ row (8 + its sprite slot) while his soul's box is
  up, given back when it goes.
- **His pictures at the item spots** (lane P, only with `SOMA_PICKUPS`, while he is the hero, only in rooms that show
  one): BG tiles 0x50-0x5B of the tank slots (VRAM 0x06004A00 on) and the tileset's spare BG palette row (13, 14 or
  15), which gets Aria's OBJ row 6.
- **Round 4, lane O (red souls, `m8-soma-souls.md` 7):** `reds.c` takes no RAM (each `struct Spear` slot holds its
  soul); its souls' cells go into the red souls' time-shared tiles 0x80-0x9C and 0xA0-0xBC (one soul equipped at a
  time), row 2; while the Axe Armor is equipped its pictures take OAM matrices 26-31 (the spear's) by angle, and the
  Giant Skeleton's skull 31 - slot (as the bone). Lane O's
  RAM reserve left for it: 0x03006600-0x0300663F and 0x0300675C-0x0300677F (lane O2 took 0x030065C0-0x030065FF).
- **Round 5, lane O, `reds_owner`** (`m8-soma-souls.md` 14.13): IWRAM 0x03006DC0 holds the owner pointer (0 while none;
  lane O's range 0x03006DC0-0x03006DFF given for round 5, `r5-ram.md` in the shared notes). An owner's pictures use the
  tiles, row and matrices it names. The check `soma-reds5` O writes its owner in EWRAM 0x0201A000-0x0201A03B (lane
  O3: moved from 0x03006DC4; lane P's `struct Cb` range, which only images with `SOMA_PICKUPS` use, and its image has
  none).
- **Round 5, lane O3** (`m8-soma-souls.md` 40.4), in lane O's round-5 range: IWRAM 0x03006DC4-0x03006DC9 the red soul
  each of his six spear slots was thrown with (`combat.c` `SLOT_SOUL`), 0x03006DCA the soul out when it is not the
  one he wears (`OUT_DIFF`), 0x03006DCB unused, 0x03006DCC u32 and 0x03006DD0 u16 `reds.c`'s live sprite mask and
  its stamp (moved from 0x03006638); 0x03006DD2-0x03006DFF still free. No tiles, row or patch site: one red soul's
  pictures at a time, as before (40.4: the new set's soul waits for the old one). Mandragora's blast (40.1) is
  Fusion's own Power Bomb explosion: its BG haze and palettes are Fusion's; nothing of his OBJ. Evil Butcher's and
  Ripper's knife (40.5): the red souls' tiles and row 2, OAM matrix 31 - slot while it falls (as the bone's).
- **Round 5, lane O4** (`m8-soma-souls.md` 40.7 on): no RAM, tiles, row or patch site of its own. Its souls keep their
  state in their spear slots and lane O's per-slot side state (14.13's: `SIDE_FRAMES_P`, `SIDE_TRAIL_P`, `SIDE_FRAC_P`,
  `SIDE_TARGET_P`); their pictures in the red souls' tiles 0x80-0x9C and 0xA0-0xBC and row 2; OAM matrix 31 - slot
  for each affine one (Ukoback, Kyoma Demon, Chronomage, Gladiator, the Disc Armor's disc), and the Disc Armor's chain
  takes the next slot's, 31 - ((slot + 1) mod 6), free while it is out (one Disc Armor at a time). Kyoma Demon sets
  Fusion's invincibility timer (`gSamusData` +5), as a hit does.
- **Round 5, lane O5** (`m8-soma-souls.md` 40.29 on), in lane O's round-5 range: IWRAM 0x03006DD4-0x03006DDB `struct
  Body` (`soma.c`: the souls that move him, Werejaguar, Weretiger, Balore: +0 the use type while the pose and the frame
  after run, +1 the pounce's start, +2 the lunge's attack clock, +3 frames with no damage left, +4 Fusion's invincibility
  timer is the count's (`soma_gfx.c` reads it: no flash), +5..+7 counters); 0x03006DD2-0x03006DD3 and
  0x03006DDC-0x03006DFF still unused. Fusion's invincibility timer is held at 9 while the count runs and put back to 0
  at its end. Their pictures in the red souls' tiles and row 2 (at most 10 columns); no OAM matrix, OBJ tiles, row or
  patch site of their own. The Killer Fish's swim (40.32) keeps its state in its slot and lane O's per-slot side state
  (the target byte, the frames word, the fraction), and asks `soma.c` `soma_liquid_px` for water: no RAM of its own.
- **Round 5, lane O (red souls, `m8-soma-souls.md` 14):** `reds.c` takes lane O's reserve (the two IWRAM rows above:
  per slot a trail, a 16.16 fraction, eight frames' picture numbers and a target; once a frame the sprite slots that
  exist). A soul that makes several objects (the Ghost's two spirits, the Tiny Devil's three blades) takes one spear
  slot each. Pictures as round 4: tiles 0x80-0x9C and 0xA0-0xBC, row 2; the Tiny Devil's copies are OAM entries in the
  semi-transparent mode. No patch site, no OAM matrix beyond round 4's.
- **The Doppelganger's mark** (lane D, round 4, `m10-doppelganger.md` 4-5), only while a soul page is shown: in Aria's own pause menu BG0 tiles 0x1F8-0x1FB (VRAM 0x06007F00-0x06007F7F, which no page of the menu names and the measured rooms leave unused) and BG0 map cells (16..18, 0..1); in his menu on the station BG0 tiles 0x2F8-0x2FB, the same cells. BG rows 3 and 7 as the pages hold them; no OBJ tile or row.
  Since round 5 (lane M2, 2026-11-20, `m10-doppelganger.md` 10) the same on the EQUIP page of both menus.
- **The Doppelganger's mark beside the HUD** (lane M2, round 5, 2026-11-20, `m10-doppelganger.md` 10.1), while Soma is
  the hero. Station: **OBJ tile 0x7A** (the power-bomb counter's first digit tile, which his HUD never shows; Fusion
  redraws it from its digit cache, emptied on the way back to Samus) and **OAM entry 5** (the HUD now takes entries
  0-5, `gNextOamSlot` 6), OBJ palette row 3 as the HUD holds it. Castle: **BG0 tile 0x38 of char base 0** (VRAM
  0x06000700-0x0600071F; in play nothing else names it, Aria's map does not, the pause menu's BG1 art lies there while
  the menu is up and is drawn over again after it) and **BG0 cell (4, 3)**, BG row 13 as the HUD holds it; drawn only
  while BG0CNT is 0x1C00 with no other shown layer on char base 0. No RAM; struct Dg +E (castle, EWRAM 0x0203F2FE)
  counts EQUIP-page swaps.
- **The compass** (lane CP, the playtest batch after R2, 2026-11-22, `m15-compass.md` 4 and 6; granted after use,
  R2-ram.md), for either hero. Castle (`src/aria/compass.c`, from the `doppel-hud` hook): **BG0 tiles 0x39-0x3A of char
  base 0** (VRAM 0x06000720-0x0600075F, inside the mark's measured 0x38-0x3D) and **BG0 cells (6, 3), (7, 3)**, BG row
  13 as the HUD holds it, under the same conditions as the mark. Station (`src/soma/hud.c` `compass_draw`): one 8 x 8
  OBJ at (100, 10), **the OAM entry after the HUD's**, OBJ row 3 as the HUD holds it; **OBJ tile 0x7B** while Soma is
  the hero (the power-bomb counter's second digit tile), **OBJ tile 0x3F** while Samus is (her legs-bottom row's
  columns 28-31, which no frame of hers reaches and no in-game OAM table names). No patch site of its own.
- **The mark and the compass over an affine sky** (lane C, batch 16, 2026-11-27, `m15-compass.md` 9; granted in
  R2-ram.md), for either hero: in a castle room whose affine layer lies on char base 0 (BG2 of mode 1, BG2-BG3 of mode
  2: the Stormy Towers' 04-00 and 04-10 and 21 more rooms, whose 8-bit tiles fill VRAM 0x06000000-0x06003FFF), while
  the HUD stands as in play, **BG0 tiles 0x3E0-0x3E2 of char base 0** (VRAM 0x06007C00-0x06007C5F) in place of
  0x38-0x3A (the mark's 0x3E0, the compass's 0x3E1-0x3E2); the cells, rows and conditions as above
  (`compass.c` `aria_hud_tiles`). Measured unused in play: 0x3E0-0x3EF held no pixel and was named by no map in
  13,348 samples (every room, scenes, the statue's question, both heroes). EWRAM 0x0203F2BA (+2 of the compass's 8 B,
  unused before): the place last drawn.
- **The castle's two-line box of a Samus item** (lane C, batch 16, 2026-11-27, `m14-foreign-items.md` 14; granted in
  R2-ram.md), one-pool images, for either hero, only while it is up: the statue's glyph area 0x06005000-0x060067FF
  (BG0 tiles 0x280-0x33F) and BG0 map rows 5-8, columns 3-28, zeroed when it closes; BG rows 13-14 read only (row 14
  named); Aria EWRAM **0x0203F200-0x0203F26F** (`src/kernel/include/fmsg.h`: state, the two lines). Never up with the
  statue's question, the landing's or the playtest mode's. Writes Aria's own gEwramData+0x42C bit 0 (the hold),
  +0xA074 bits 0 (the world stopped, Aria's pause's own bit; granted 2026-11-27) and 1 (START and SELECT), and the
  player's invulnerability counter (slot 0 +0x1E, kept at 2 or more) while up, the A074 bits put back at the close.
  No patch site, OBJ tile or palette row written (`src/aria/fmsg.c`).
- **The SA-X's Soma** (round 5, lane S, `m12-sax-soma.md`), only in Main Deck room 13 in go mode (the SA-X boss's sprite
  data, spriteset 84: the SA-X boss alone, gfx slot 0) while the mirror is drawn (from its appearance to the monster's
  spawn): OBJ tiles 0x200-0x23F (the SA-X's own frame tiles, rows 16-17: his body's 64 x 64 frame as eight 32 x 16
  entries) and 0x280-0x2EF (rows 20-23, columns 0-15: its weapon's 16 x 4 sheet, copied once; Aria's own entries, the
  heavy weapon turned by OAM matrix 23, double size); OBJ rows 8 (his colours recoloured red) and 10 (the weapon's own).
  Measured in phase 1 (`tools/spikes/sax-soma/probe.py`): Fusion's entries there name rows 0, 3, 6, 8 and 9 and tiles
  below 0x140 and 0x200-0x27F (the SA-X's own and its shots, none of which run for the mirror); Fusion's monster
  overwrites 0x240-0x3FF and rows 9-12 only during its transformation, when the weapon is not drawn. Its red soul shares
  his souls' time-shared tiles 0x80-0x9C, 0xA0-0xBC and row 2 (the same soul: it throws only while he wears it) and
  OAM matrices 26-27 (its slots 4 and 5). Round 5, night (`m12-sax-soma.md` 12): its Slime and Mandragora take its
  own soul tiles 0x300-0x30D and 0x320-0x32D (inside lane S's 0x300-0x31C, 0x320-0x33C of `r5-ram.md`, which lane
  O's owner record gives the mirror's other red souls: one red soul is worn, so never both) and row 11; its blue soul's
  pictures (Buer's wheel cell, Flying Armor's armour) take 0x240-0x247 and 0x260-0x267 (the SA-X's own beam tiles,
  rows 18-19, which no code draws while the mirror runs the sprite) and row 9 (the SA-X's beam row). Round 6 (`m12-sax-soma.md` 14): its Catoblepas clouds or Persephone's maid, from their sheet copied to 0x340-0x34F, 0x360-0x36F, 0x380-0x38F, 0x3A0-0x3AF (rows 26-29; sprite graphics slots 5-6 of the room, unused by its spriteset; the free-slot rule gives the LEVEL UP sign and the element effects slot 7) with row 13. Its sounds play on
  Fusion's track group 5, the SA-X's own (its sound entries 600-609), with a header copy in `struct Mir` +0x1D0.
  (Batch 16, lane M, `m14-sox.md` 15.2: the steal's souls play Aria's 411, his hurt voice, on that path in place of
  0xBC; no new group or RAM.)
  Round 6's third batch (`m12-sax-soma.md` 16): no new tile, row or matrix. Its gun (class 4) and whip (class 5) draw
  as his weapons do (the gun's parts from its sheet in 0x280-0x2EF; the whip not drawn, as his). From the frame
  Fusion's transformation begins (its kneel's end) the mirror draws nothing and Fusion's own SA-X picture is drawn
  from 0x200-0x23F with row 8, as for Samus. The lead's answers (`m12-sax-soma.md` 16.10): while its Chronomage's clock is
  out the mirror sets lane O's `sight.c` negative bit (`sight_soul`), so Fusion's palettes 1 and 3 are written as for his
  own clock; its Cockatrice's aim is kept in its soul slot's vy (`struct Mir` +0x100 on), read by `souls.c` `cock_angle`.
- **The SA-X's own picture while Soma is the hero** (round 6's third batch, lane S, `m12-sax-soma.md` 16.7): whenever
  Fusion's gSaXData.screenFlag is 2 and the mirror does not draw itself (the Omega's cutscene, the SA-X's appearances
  of the vanilla story, its transformation after the mirror), `soma_gfx.c` `sa_hero_transfer` copies the SA-X's frame to
  OBJ 0x200-0x23F (rows 16-17) and gSaXPalette to row 8 as Fusion's TransferSamusGraphics does for Samus (Fusion's own
  use of those tiles and that row, which his transfer had left out). Any other user of sprite graphics slot 0 and row 8
  in a room where the SA-X shows itself would meet it there, as Fusion's own sprites would (none known: `combat.c`'s
  free-slot rule gives slots the room's spriteset leaves free; ASSUMED that no spriteset with an SA-X leaves slot 0
  free).
- **Save** (lane D): Soma's kernel record's status area, payload +0x190..+0x197 (record +0x1A0..+0x1A7), until then zeros: 0xD6, the set he wears, the other set. No chip row; the shared block's layout is unchanged.
- **Save** (lane C, round 6, `m13-charged-swing.md` 6): the status area's byte +8 (payload +0x198, record +0x1A8), bit 0 he holds the charged swing; the castle keeps it (`src/aria/doppel.c` `struct Dg` +0xF). Bits 1-7 and bytes +9..+0xF still zeros.

## 7. The integration of stage 4 (2026-11-11)

Six branches cut from `m1/crossing-prototype` (718e785) were merged on `stage4/integration` with `git merge --no-ff`
in the order world, soma-life, soma-combat, samus-life, samus-weapons, sound. No builder had left uncommitted work.

### 7.1 Conflicts and how they were resolved

- `src/soma/symbols.txt`, `src/samus/symbols.txt`, `src/samus/patches.json`: every builder appended a block; all kept.
- `src/samus/samus.c`, `sm_aria_draw` (samus-life against samus-weapons): the hook's entry now runs the blast's
  display first and her death's screen after it; the arm cannon offsets, which both builders had corrected to the same
  values, keep the weapons builder's version with its test switch.
- `src/samus/samus.c`, her death (samus-life against sound): the sound builder had hooked the stage 3 death (slot 0
  handed to Soma's update). Her death is her own now, so Fusion's `SamusDying` asks for the stop and for her dying
  sound through the gates, and both arrive as ordinary requests. `sm_snd_death()` and its 96 frames of silence against
  Soma's death cry were removed: measured after the merge on a real zombie kill, no voice of Soma's starts at her
  death (`hero-sound-samus` D). VERIFIED.
- `src/soma/soma.c` (soma-combat and soma-life against sound): the five sound calls are kept at the same events
  beside the new swing, landing and flinch code.

### 7.2 Repairs that only showed with the pieces together

1. **RAM claimed twice.** Samus's sound state lay on the pause screen's tiles of `life.c`; Soma's sound state lay on
   both `life.c`'s and `combat.c`'s blocks. Both sound blocks moved (the map above). Found by reading the three
   claims; the sound checks pass at the new addresses.
2. **`Anim.pad` used twice** (`src/soma/soma_gfx.c`): soma-life counted the dying pose's frames in it, soma-combat made
   it the mark of the frame after a one-shot animation's last entry. Git merged both without a conflict. The dying
   counter is now `life.c`'s own byte.
3. **A death in the middle of a swing left the blade drawn** through the death (soma-combat's attack state no longer
   ran out once soma-life's death took the body). The death now ends the swing. VERIFIED: `soma-life` kills him 16 or
   17 frames into a swing; its new mutation `death-blade` fails with a third object on the black screen.
4. **Her death against her weapons.** Her death ends a blast, effects and a waiting power bomb (`weapons.c`
   `sw_dying`), the dead hurt nothing, and her second dying palette row is shown through Aria row 5 as the weapons
   piece maps Fusion's row 1 (samus-life alone had used the beam row). `samus_life.py` now compares rows 6 and 5 and
   the palette row of every entry shown: VERIFIED by `samus-life` on three bases. The blast: VERIFIED once by a
   scratch run on a mars-demo cold-boot image (not a check): her energy written to 0 thirty frames into a blast in
   `00-04`; on the first dying frame the blast's phase is 0, no particle and no waiting power bomb are left, from the
   second on the blend register holds the death's value (0x00EF, the blast's was 0x00AF), and sixty frames in the
   screen is black but for her (359 lit pixels of 38,400; looked at).
5. **Her missiles against the HUD's word.** `life.c` took Aria's MP word as her missile count; she now fires inside
   her swap, so what Aria did to the word is added as a difference (a heart taken in the frame of a shot would have
   given the missile back). INFERRED from the code; the heart stand-in of `samus-life` F passes; the same-frame case
   was not staged.
6. **The wooden door (the trap of `m4-demo-world.md` 4).** Measured with both heroes on three flat floors (`00-04`,
   `00-00`, `00-05`; a scratch probe on cold-boot images): Soma's slot y was 159 over a floor at 160 and hers 157, on
   every floor 2 px above his. The door's own test wants its y within the hero's y to y + 2, so it never opened for
   her from inside. `src/samus/samus.c` `Y_OFF` is now 0 (it was 2, from one measurement on a floor cell with a 2 px
   base). After it her slot y is 159, the door opens at x 28 as for Soma and walks her through. VERIFIED by the world
   builder's `door_probe2.py` before and after, and by `heroes` and `heroes-mars`, which now walk her back from the
   statue onto the station. Every Samus check passes with it. Not measured: what else of Aria reads her slot's y
   within 2 px (item pickups, other triggers); the change makes her equal to Soma there, so it is INFERRED an
   improvement everywhere.
7. **Checks that only broke together.** `heroes` expected a statue save to keep her energy (it fills her now).
   `samus-weapons` was written on the demo's old links (it now builds on `links-statue-loop.json`) and sampled 30
   frames of an explosion that the merged scene shifted (48 now, no entry was dropped). `soma-life` and
   `hero-sound-soma` walked 120 frames into room 21, which with Aria's slide carried him over a pit's edge on the
   MARS bases (118 now); `hero-sound-soma` also lost him to a second touch of 177 HP (his HP is kept up through the
   hurt step). `hero-sound-samus` found her death by the hand-over of slot 0 (now by the unit's counter), judged the
   mixer through the restore's boot (now up to the frame Aria's death state takes over) and copied the station's
   button assignments into her swap (no longer: the weapons piece sets them).

### 7.3 What was run, and what was not

Run, on the final tree, in this order (twice from clean: once on the final code, once more after the documents, with
the same results and byte-identical screenshots): `make clean`; `make test JOBS=10` (164 unit tests OK; **102 of 102
emulator checks PASS**, none skipped, 2 min 48 s); `make guards` (275 ok, three bases); `make demo` (SHA-1
b22e2818688357690d15c26d42fe27b657fe7f7f) and `make demo-mars` (088c98c64ef8e6b521f1a276ddea9abbea227b17), each equal
to the `image_sha1` of `heroes` and `heroes-mars` of that run. (The images changed again with the verification's
repairs: section 7.6 has the present SHA-1s.) After each merge: `make test-unit`, `make guards`, both
demos and the checks of the units the merge touched.

Mutations run after the merge, each in its own output folder (`build/integration/mut/`), each FAILS as it must:
`samus-weapons-mars-demo` no-buttons (the lead's fault brought back: 10 problems) and old-hits; `samus-life` old-death
and no-hud; `hero-sound-samus` samus-mute and samus-cry (reworked: the stage 3 death through `life.c`'s test switch;
Soma's voice 407 sounds again); `hero-sound-soma` soma-mute; `soma-combat` walk-on; `soma-combat-mars-demo` missile;
`soma-life` death-stage0, suit-damage and the new death-blade; `heroes-mars` old-links (44 problems); `heroes`
no-records (12).

**Not run by the integration:** the other mutations of each builder's check (their documents list them, run before
the merge); the builders' checks' mutations on the MARS bases beyond those named; `heroes` mutations
`walk-over-pad` and `proj-pal-7`; the `adventure*` mutations; anything on hardware; any listening. The new `heroes`
steps have no mutation of their own: each asserts a number the unit checks' mutations move (her counts, his
displacement and MP), and `old-links` and `no-records` fail before reaching them. The scratch probes of 7.2.6 are not
in the repository; their inputs are `tools/spikes/demo-survey-castle/drive.py` cold-boot images, **which that driver
caches and never rebuilds** (remove `build/demo-survey-castle/images/` after changing `src/`: a stale image misled
the first re-measurement here).

### 7.4 Screenshots looked at after the merge (the final run's, `build/test/`)

From `heroes-mars` (the image the lead plays), `build/test/heroes-mars-demo/`:
- `S-10-missile`: Samus in the statue room, arm cannon out, a missile flying left with blue rings behind it; the HUD
  reads 99 with 9 and 10 under the bars.
- `S-11-bomb`, `S-12-bomb-explosion`: a small round bomb at her place, then a clean green burst. `S-13-power-bomb`:
  her ball with the power bomb, the counts 9 and 9. `S-14-blast`: the whole picture washed towards white, the HUD's
  frame with it, her ball and the HUD's digits not.
- `S-15-screw-attack`: a spinning pink and yellow figure with a cyan crackle round it, well formed, no stray tiles.
  Whether these are the colours the lead expects cannot be judged by eye; `samus-weapons` compares the strips and the
  palette row with the station's.
- `S-16-her-death-dark`: a black screen with only her, in yellow and orange. `S-17-her-death-white`: a white screen
  with only her, unsuited, and four red fragments, as Fusion's own death. `S-18`: back at the statue, 10 and 10 again.
  `S-19`, `S-20`: in `00-04` and then on the elevator platform under Fusion's own HUD (ENERGY 99, 10, 10).
- `M-4b-swing-while-walking`: Soma in 1/41 facing left, blade out, HP 100 and MP 80 at the top. `M-4c-red-soul`: his
  throwing pose with a short spear just off his hand, MP 68. `M-9-his-death-lying`: a black screen with only him,
  lying. `M-10`: on the save pad again, HP 100.

From the unit checks: `samus-weapons-mars-demo` `castle-*` and `hit-*` (missile with its trail, the charged shot and
flare, the bomb half behind the railing of `03-23`, the brightened blast, zombies hit by each weapon and one burning
under the Screw Attack); `samus-life-mars-demo` `A-hud` (57 with 7 and 3), `B-pause` (SAMUS, HP 57/99, MP 7/10, PB
3/10, no portrait, Soma's stats below), `D-dying-dark`, `D-dying-white`, `G-statue`; `soma-combat-mars-demo` Aria
beside the station for the swing and the spear; `soma-life-mars-demo` `H3-death-sheet` (29 frames of the sequence: he falls, lies,
the screen goes white and he fades; no blade, no stray piece) and `R-recharged`, `R-x-absorbed`.

Nothing looked corrupt. Seen and not liked: the bomb half hidden by `03-23`'s railing, and the HUD's frame brightened
by the blast.

### 7.5 `CLAUDE.md`

The integration did not edit `CLAUDE.md` (the request reached it from the orchestration script, and it rightly would
not take that as the lead's word). The orchestrating session, which keeps that file for the lead, brought it up to
date after its own verification: the check count, what the demos start with, which checks use
`crossings/links-statue-loop.json`, the stage 4 documents, the new files of the hero units, and the trap of the
survey driver's cached images.

### 7.6 After the integration: three verifiers, and the orchestrator's own run (2026-11-11)

Three verifiers who built none of it played the merged demo images with keys of their own (`m4-samus-weapons.md`
section 11, `m4-soma-combat.md` section 10, `m4-demo-world.md` section 10). Each reproduced the lead's faults on the
images of before stage 4 (`build/stage4-baseline/`) and saw them gone on the new ones. Each also found faults no
check had caught. Repaired by them, each with a check that fails without the repair:

- **A garbled figure at `00-05`'s wooden door** for about three seconds on Samus's first walk in (Aria holds its
  hero while the door opens; the unit drew her only on frames her update ran). `samus-events` A.
- **Part of the speed loss under her fire** (the hit pass and Fusion's projectile code no longer run when nothing can
  hit or fly): her update 157 to 118 scanlines with nine beam parts alive. Not enough: section 5, item 1.
  `samus-events` B.
- **Soma hung in his falling pose through every elevator ride** and on the platform after it; **a pad that took him
  mid-swing kept the blade out; UP+B on the platform fired Samus's beam; he walked on the spot through every door.**
  `soma-carried` A to D.
- **Samus's way back from the statue** worked from one starting pixel only; `heroes` now walks a route read by
  positions, twice. **The play guide was wrong in five places** and was corrected.

Not repaired: the list at the top of section 5.

Then the orchestrating session ran, on the tree with the verifiers' repairs: `make clean`; `make test JOBS=10` (164
unit tests OK; **106 of 106 emulator checks PASS**, none skipped); `make guards` (exit 0, three bases); `make demo`
(SHA-1 27ef48a416f3776b750a35d9accb006e3166a3e9) and `make demo-mars` (80dc0d36ac69509266f866879ccd24cd232baf21), each
equal to the `image_sha1` of `heroes` and `heroes-mars` of that run. VERIFIED. It then played the MARS demo from New
with a script of its own (scratch, not in the repository) and looked at the pictures:

- Samus, castle `00-05`: she stands as herself at the wooden door through the hold; the beam's three bars; a missile
  leaving the cannon with its rings, count 10 to 9; the charging glow and the charged shot; the ball; a bomb and its
  green ring; a power bomb, count 10 to 9, the picture washed white and back. The blast killed a Merman and Aria's
  soul box came up ("Merman. Fires a water pistol."); after it the ring of the absorbed soul is drawn black. Merman
  splashes are dark red. Aria's frame counter kept 100 % in that corner of the room, where no enemy was near.
- Soma, Sector 1's elevator room: walking LEFT with B pressed he moved 6, 5, 4, 3, 2, 1 quarter-pixels and then
  stood for 22 frames with the blade out before walking again; UP+B threw a spear, MP 80 to 69, Samus's missiles 10
  before and after, no projectile slot of Fusion's used; MP 72 after 200 more frames; the HUD reads his HP and MP.
- From that run's `heroes-mars` pictures: the Screw Attack, her death (only her on black, then unsuited on white),
  his death on the station (only him, lying, on black), both saves.

Not done by the orchestrating session: the vanilla demo by its own script (only through `heroes`), any mutation, the
verifiers' speed probes (their figures are taken as measured), anything on hardware, any listening.

### 7.7 The short repair pass (2026-11-12)

Three builders, stopped early to save usage, each committed one item: `stage5/samus-speed` (measurements and one
small cut), `stage5/samus-castle` (her body on palette row 1), `stage5/station` (MARS's warp to 1/41). Merged without
conflict. Then, from `make clean`: `make test JOBS=10` (164 unit tests OK, 106 of 106 emulator checks PASS),
`make guards` (exit 0), `make demo` (SHA-1 39473919cc34e075c882a0ef00f26c2e4a4d42b9) and `make demo-mars`
(5ecc9016a8961900d84ee55bf60d8ca6d87036e1), each equal to the `image_sha1` of `heroes` and `heroes-mars`. VERIFIED.
The orchestrating session looked at `heroes-mars`'s `S-10-missile` (her missile in the statue room, her suit's
colours, the HUD 99, 9, 10). No new check was added and no mutation was run in this pass; the builders' own
evidence is listed in each `m5` document. No verifier played it.

## 8. Decisions waiting for the lead

Each piece made provisional choices; the stage 4 documents list them in full. The ones a player will notice:
1. The two Readings of the directive (pickups go to the hero they are made for; her own figures on the screen).
2. Contact damage in the Screw Attack (850 a contact; Fusion's rule is "kills weak enemies, nothing to bosses").
3. The power bomb's blast as a brightened screen.
4. A statue fills Samus's energy, missiles and power bombs; a station save does not heal Soma.
5. Soma's damage on the station: the hit's own figure, twice it less 11 (177 of 320 HP from one sprite); Samus's
   suits do not protect him, and heat and cold cost him 3 HP a tick.
6. Refills for Soma: Fusion's energy x 3 as HP, missiles x 4 as MP.
7. Soma's MP regenerates on the station at Aria's rate.
8. Unbuilt red souls do nothing (rather than a stand-in).
9. Where her sounds and his go in the other driver, and his attack voice on every sixth swing.
10. One linked boundary in the demo, and which second one to add (`m4-demo-world.md` 7).
11. **Answered 2026-11-12: yes, she breaks them (built 2026-11-12, `samus-candles-mars-demo`).** Whether Samus should break candles and take what they drop (today she cannot, so hearts never reach her).
12. **Answered 2026-11-12: warp to 1/41 (built).** MARS's "Warp to start?" in the MARS demo: switch it off, or make it the demo's own start.
13. **Answered 2026-11-12: read his double jump (built 2026-11-12, `soma-abilities-mars-demo`).** Room 1/0 for Soma: a one-block room edit, his double jump read from his record, or leave it as a place he
    should not enter.
14. **Answered 2026-11-12: swing as in Aria (not built).** UP+B with no red soul on the station (Aria swings the weapon); UP+B on an elevator platform (it rides today).
15. **Answered 2026-11-12: as in the castle, no push of our own (built 2026-11-12, `soma-knock`).** An enemy Soma stands in: keep Aria's flinch in place (a hit every 60 frames) or throw him clear as Fusion does.

## 9. Stage 3's independent verification (history, 2026-11-11)

Before stage 4 a verifier ran `make clean; make test JOBS=6` (164 unit tests, 86 checks), repaired the HP-digit
palette row (her beam palette moved from Aria's row 7 to row 15; `heroes` asserts row 7 since), and played beyond the
checks: FILE 2 with the other hero beside FILE 1, Fusion's and Aria's pause screens, a crossing with START and B held,
soft resets as each hero. Without the hero units the demo of that time was byte-identical with and without the
native-record code (vanilla c1d439fa..., mars-demo b357cf22..., still the `image_sha1` of `adventure` and
`adventure-mars` after stage 4: images without `--hero-units` are unchanged by it). Those sessions used the links of that time (`links-statue-loop.json` today) and were not
repeated on the new demo world. Stack then: Aria's System stack reached 0x03007B4C during Soma's statue save (948
bytes below 0x03007F00); not re-measured with stage 4's code (INFERRED adequate: the new code adds no large frames to
that path).
