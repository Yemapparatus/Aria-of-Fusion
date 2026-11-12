# M4 The visiting heroes' sounds

> **After the integration (2026-11-11, `m3-heroes.md` section 7).** Three things below are no longer as written.
> (1) RAM: Samus's sound state is at EWRAM 0x0203F300-0x0203F3DF (0x0203F700 lay on `life.c`'s pause-screen tiles) and
> Soma's at IWRAM 0x030062C0-0x0300636F (0x03006180 lay on `life.c` and `combat.c`). (2) Her death is her own since
> samus-life, so Fusion's `SamusDying` asks for the stop and for her dying sound 0x8E through the gates;
> `sm_snd_death()` and the silence on player 6 are removed, and no voice of Soma's starts at her death (measured on a
> real zombie kill). The mutation `samus-cry` now brings the stage 3 death back through `life.c`'s test switch.
> Decision D2 no longer applies. Her dying sound is cut by the restore after about 227 frames. (3) With the weapons
> piece merged the check no longer copies the station's button assignments into her swap, and her bomb's explosion
> sound 0xDE starts in the castle; 0xD0 and 0xF2 are still world-dependent. The hashes "`m3-heroes.md` 7 records" are
> now in its section 9. The demo images, through the screen and a crossing, are covered for "a sound of the hero's
> was started" only (`heroes`, `heroes-mars`).

Status (2026-11-11, stage 4, the sound piece). Samus in the castle now makes her own Fusion sounds through Aria's
sound driver, and Soma on the station makes his own Aria sounds through Fusion's driver, each from the other game's
sound data where it lies in the image. Code: `src/samus/sound.c`, `src/soma/sound.c`, and the small hooks of
section 5. Check: `tools/emu_checks/hero_sound.py`. Scratch scripts: `tools/spikes/hero-sound/`.

**Nothing was heard by ear.** Every claim below is read from the sound drivers' own RAM, frame by frame, in mGBA
0.10.5 with its HLE BIOS through `tools/sram_trace.py`. The tracer has no audio output and the runner's usage line
lists none (VERIFIED: `tools/sram_trace.c` searched; the runner's `--help` read), so no audio file was written.
"Sounds as" below means: the same song header, started on the same frame (within 2), for as many frames, by the
driver's own start routine. Whether it sounds right is for the lead's ears. Nothing ran on hardware. Addresses are
vanilla. Read with `port-cross-sound.md` and `port-xsound-proto.md` (the research this builds on).

## 1. Results in one page

- **The fault, reproduced.** On the unchanged tree, Samus in 03-23 fired, jumped, morphed and laid a bomb: no Aria
  music player started anything in 634 frames (VERIFIED: `tools/spikes/hero-sound/aria_probe.py base-samus`, the eight
  players' header and status logged every frame; the only starts were Aria's music after she walked out). Her four
  gated Fusion wrappers returned at once (`m3-samus-in-aria.md` 3).
- **A second fault found on the way.** Her hurt pose does not call `SoundPlay`: it calls another wrapper (mf
  `music_wrappers.c` `unk_3b78`, Fusion 0x08003B78), which was **not gated**. Inside her swap it ran against Aria's
  RAM at Fusion's addresses: it tests and sets the byte at 0x030019D1 and calls Fusion's `InitTrack` on 0x03005470 or
  0x03005530, which in Aria are inside m4a's player and mixer state (0x030054F0 is Aria's mixer). VERIFIED by reading
  mf's source and the ROM's disassembly (`tools/spikes/hero-sound/thumb_dis.py fusion 0x08003B78 0x5C`); what it did
  to Aria's sound at each hit was not measured before the repair. It is gated now (section 5).
- **Samus in the castle** (`hero-sound-samus`, vanilla and MARS bases): for the same kit and the same keys, her beam,
  jump, missile arming, missile, Screw Attack, crouch, morph and bomb-set sounds start in Aria's driver with the
  same Fusion header as on the station, one frame after the station's frame (see 3.3), and the one-track ones last
  exactly as many frames. Her landing sound is the station's. A zombie's hit starts her hurt sound (13 frames, as on
  the station); her death starts her dying sound with all five tracks. VERIFIED.
- **Aria is untouched by it**: with her sounds on and off under the same keys for 1,108 frames in corridor 00-00, the
  music player's info block and its seven tracks are byte for byte the same on every frame, no music note lost its
  mixer channel, Aria's own effects started on the same frames on the same players, and the mixer's reverb byte
  never changed (her dying header carries the reverb bit). VERIFIED. Every chip store of the sessions is owned.
- **Soma on the station** (`hero-sound-soma`, vanilla and MARS): his swing, attack voice, jump, landing, the hit
  sound with his hurt voice, and at his death the hit sound with his death voice are Aria's own headers, started in
  Fusion's driver on the frame of the action, each exactly as long as in the castle (15, 12, 14, 11, 19, 14 and 46
  frames). Samus's dying sound no longer plays at his death. VERIFIED.
- **The native hero is unchanged** (`hero-sound-native`, vanilla and MARS): with Soma in the castle the whole of
  Aria's driver RAM, its PCM buffer included, is the same on all 432 frames with and without the hero units; with
  Samus on the station Fusion's driver state is the same on all 248 frames and the PCM it plays from the 8th frame
  on (section 4.3 says what the first frames show). VERIFIED.
- Each check fails under a deliberate breakage (section 6). VERIFIED.
- **Not working or not verified** (section 7): her bomb never explodes and her shots hit nothing in 03-23, so the
  explosion and impact sounds never were asked for (the weapons piece); her missiles need the button assignments
  set; songs that change tempo run about 5 % longer in Aria's driver; Soma's attack-voice rule is a design value;
  the reversed sample type plays forwards; nobody listened.

## 2. What plays what, as measured in each hero's own world

Read from each game's own table in the user's ROMs (`tools/spikes/hero-sound/tables.py`, `aria_players.py`) and
from the driver during play. VERIFIED unless said.

Samus on the station (image without the hero units, cold-boot arrival `fusion:s1-west-tube` and
`fusion:s1-save-room`; Fusion's track groups 2 to 6 logged every frame):

| Key or event | Fusion id | Group | Tracks | Frames |
|---|---|---|---|---|
| B: beam | 0xC8 | 3 | 1 | 33 |
| A: jump | 0x71 | 2 | 1 | 3 |
| landing | 0x74 | 2 | 1 | 5 |
| R: missiles armed | 0x91 | 3 | 1 | 6 (cut by the shot) |
| R+B: missile fire, thrust | 0xCE, 0xCF | 3, 2 | 1, 1 | 14, 53 |
| run, then A: Screw Attack | 0x70 | 2 | 2 | cut at 9 by the landing (low ceiling) |
| footsteps | 0x64, 0x65 | 2 | 1 | 3 |
| DOWN: crouch; DOWN: morph | 0x81, 0x7F | 2 | 1 | 3, 16 |
| B in the ball: bomb set | 0xDD | 3 | 1 | 4 |
| the bomb goes off | 0xDE | 4 | 2 | 41 |
| UP: unmorph | 0x80 | 2 | 1 | 4 |
| a sprite hits her | 0x88 | on music group 1 | 1 | 13 |
| low energy | 0x8D every 16 frames | music group 1 | 1 | 16 |
| her death | 0x8E | 0 | 5 | 230 |

The names are mf's (`include/constants/audio.h`) where it has one, else the pose function that calls it (INFERRED
names; the ids and frames are measured). The hurt sound and the low-energy beep do not go through `SoundPlay`.

Soma in the castle (image without the hero units, cold-boot arrivals `aria:dance-hall-03-23` and
`aria:castle-corridor-00-00`; Aria's players 1 to 7 logged every frame):

| Key or event | Aria song | Player | Frames |
|---|---|---|---|
| B: swing (weapon 0, the knife; weapon record +0x18) | 201 | 2 | 15, two frames after the key |
| his attack voice, at some swings only (2 of 12) | 402, 403 or 404 | 6 | 12 or 20 |
| A: jump | 185 | 4 | 14 |
| landing | 187 | 5 | 11 |
| a zombie's hit | 179, then one frame later his voice 411 | 4, 6 | 19, 14 |
| the killing hit | 179, then one frame later his voice 407 | 4, 6 | 19, 46 |

`port-cross-sound.md` guessed 408 for the hurt voice and 402 at every swing: both corrected here by measurement.

## 3. Samus in the castle

### 3.1 How a sound gets to Aria's driver

Her update runs Fusion's own Samus and projectile code inside the swap, and that code asks for sounds through
Fusion's wrappers. Each wrapper is gated in `src/samus/hook.s`: inside her swap it now calls a request routine of
`sound.c` instead of returning (or, for 0x08003B78, instead of running). A request is only written down (a queue
of eight, `op << 12 | id`): Aria's music players lie at IWRAM 0x030052E0-0x030054EF, three of them wholly and one
partly inside her swap window 0x03005300-0x030053FF, so nothing of Aria's driver may run there (VERIFIED:
`gMPlayTable` read from the ROM). `sm_update` calls `sm_snd_frame()` right after the swap is undone; it starts each sound with Aria's own
`MPlayStart` (0x080D9A64) and stops with `MPlayStop` (0x080D9B48, found by disassembly: the function after
`MPlayStart`, the shape of cvaos `MPlayStop`). The sound's header and track group come from Fusion's own table
(`sSoundDataEntries` 0x080A8D3C) at run time; no table of ours.

Which Aria player (a design choice; decision D1): by Fusion's track group, on the players Soma's own effects use,
since he is not there.

| Fusion group (what) | Aria player (Soma's use) |
|---|---|
| 2 her movement | 4 (his jump and the hit sound) |
| 3 her weapons | 2 (his swing) |
| 4 explosions and impacts | 5 (his landing) |
| 5 | 6 |
| 6, 7 | 7 |
| the hurt-pose wrapper (hurt, low energy) | 6 (his voice) |
| any sound of two or more tracks, and group 0 (her dying sound, 5 tracks) | 1 (Aria's five-track effect player) |

Players 2 to 7 hold one track; `MPlayStart` would drop the rest, and a two-track sound cannot be split over two
players because the tempo command is in the first track only (VERIFIED by scanning the tracks: every multi-track
sound of hers has TEMPO in track 0 alone).

The header copy: 8 + 4n bytes in RAM, one buffer per player, with the priority byte put on Aria's scale
(`40 + (p - 128) * 60 / 127`, the prototype's map) and bit 7 of the reverb byte cleared; voice group, tracks and
samples are used where they lie. VERIFIED by the check for every sound started: the copy's voice-group and track
pointers equal the ROM header's, priority 40-100, no reverb bit; the mixer's reverb stayed 25 through her death,
whose header has reverb 0xD0.

Priority between two of her sounds is Fusion's rule (a priority-checked group refuses a lower one, the others always
restart); against an Aria effect on the same player it is Aria's `StartSong` rule with the rescaled byte. Seen in
the check: one footstep (0x64) refused while the landing sound (0x74) played, as Fusion's group 2 would.

### 3.2 Her hurt and her death

- A hit: Aria itself plays its hit sound 179 on player 4 (unchanged, VERIFIED on the frame before hers); her hurt
  pose asks for 0x88 through the newly gated wrapper and it starts on player 6 the frame of the energy loss, 13
  frames, as on the station. Soma's hurt voice does not play while she is hit (it never did: it comes from his
  update; measured on the unchanged tree).
- Her death: her code no longer runs (slot 0 goes to Soma's update for Aria's own death), so `sm_update` calls
  `sm_snd_death()`: her sounds stop and 0x8E starts on player 1 with all five tracks (241 frames).
- **Soma's death cry at her death, repaired.** Measured before the repair: Soma's update then played his death voice
  (song 407, player 6) two frames later. `sm_snd_death()` now starts a song of silence on player 6 (one track of
  waits built in RAM, priority 100, 96 frames), so Aria's own `StartSong` refuses the cry by its own rule. No Aria
  code is patched. VERIFIED: no song 400-440 starts at her death; Aria's hit sound 179 still does. Decision D2.
- Aria's music keeps playing through her death until Aria's own game over (Fusion stops its music; the castle's
  music is the castle's). Decision D3.

### 3.3 Measured against the station

`hero-sound-samus`, same kit (99 energy, 10 missiles, missiles and bombs, morph ball and Screw Attack) and the same
keys in both worlds (mirrored: each arrival faces into its room). Frames are counted from each key.

| Key | Station | Castle |
|---|---|---|
| beam | 0xC8 at +1, 33 frames | 0xC8 at +2, 33 frames |
| jump | 0x71 at +1, 3 | 0x71 at +2, 3 |
| landing | 0x74 (8 frames after the jump: low ceiling) | 0x74 (21 frames after) |
| arm missiles | 0x91 at +1 | 0x91 at +2 |
| missile | 0xCE and 0xCF at +1, 14 and 53 | 0xCE and 0xCF at +2, 14 and 53 |
| Screw Attack | 0x70 at +4 | 0x70 at +5, 15 frames, again 16 frames later |
| crouch, morph | 0x81, 0x7F at +1, 3 and 16 | 0x81, 0x7F at +2, 3 and 16 |
| bomb set | 0xDD at +1, 4 | 0xDD at +2, 4 |
| hurt | 0x88, 13 | 0x88, 13 |
| death | 0x8E, 230 | 0x8E, 241 |

The one frame: the request is made on the same frame of her update in both worlds (the request log of the check
says so), and Aria's player shows its track as running one frame after `MPlayStart`, where Fusion's group shows it
at once. INFERRED from the two drivers' start routines; whether the first sample is mixed a frame later was not
measured.

## 4. Soma on the station

### 4.1 How

`soma.c` calls `soma_snd(event)` on the frame of the action (a swing starts, a jump, a landing after a fall, a hit
taken) and `soma_snd_frame()` once a frame. Each sound is an Aria song id; header and Aria player come from Aria's
own `gSongTable` (0x0827CD38) at run time, and it is started with Fusion's own `InitTrack` (0x080045A8) on the group
that does the same job for Samus: Aria player 2 (swing) to group 3 (her weapons), players 4 and 5 (jump, hit,
landing) to group 2 (her movement), player 6 (voice) to group 7 (Fusion's voice group). Decision D4.

The header copy: RAM, one buffer per group, priority on Fusion's scale (`128 + (a - 40) * 127 / 60`), reverb bit
cleared. The track count is guarded before `InitTrack` (it zero-fills 0x50 bytes per track and never reads the
group's capacity): more tracks than the group holds, or more than two, is refused. `InitTrack`'s own refusals
(group busy, lower priority on a checked group) are tested first, so a playing sound's copy is never written over.

His swing: the weapon record's sound (+0x18) at every swing, and one of his attack voices 402-404 on every sixth
swing starting with the first. **The every-sixth rule is a design value** (ASSUMED): Aria's own rule was not read;
in the castle 2 of 12 swings had a voice. Decision D5.

His death: Fusion's death runs on Samus's code, whose handler (mf `SamusDying`) stops every sound on its first
frame and plays her dying sound on its second, counting in `gSamusData.lastWallTouchedMidAir`. On that second frame
`soma_snd_frame()` moves the counter on itself, so her sound is never started, and starts the hit sound and, a frame
later, his death voice, as Aria does. The station's music stops as at any death there (Fusion's rule). The routine
`SamusDying` has the same bytes on vanilla and MARS (guard hash compared), and the check passes on both.

### 4.2 Measured against the castle

`hero-sound-soma`, frames from the key or from the first sound of a hit:

| Action | Castle | Station |
|---|---|---|
| first swing | 201 and a voice at +2; 15 and 12 frames | 201 and voice 402 at +1; 15 and 12 |
| second swing | 201 at +2 | 201 at +1 |
| jump | 185 at +2, 14 | 185 at +1, 14 |
| landing | 187, 11 | 187, 11 |
| hit | 179, 411 one frame later; 19 and 14 | the same; 19 and 14 |
| death | 179, 407 one frame later; 19 and 46 | the same; 19 and 46 |

The same on the MARS base. His sounds start one frame earlier after the key than in the castle (Aria's Soma reacts
to B and A a frame later than `soma.c` does, or its driver shows the start a frame later: not separated).

Known difference: his landing and the hit sound share Fusion's group 2, which checks priority, so a landing within
the 19 frames of a hit sound is refused (twice in the check's run; in Aria they are on two players and both play).

### 4.3 The native hero

`hero-sound-native`: (1) Soma in corridor 00-00, 432 frames of swing, jump and walking among zombies: all of Aria's
driver RAM (the eight players, the mixer with its channels and PCM buffer, 0x030052E0-0x0300649F, and the tracks
0x03002260-0x030027FF) hashed every frame, equal with and without the hero units. (2) Samus on the station, 248
frames of beam, jump and walking with her low-energy beep sounding 16 times (the wrapper the unit now gates):
Fusion's driver state (gMusicInfo's header, the mixer channels, PSG and track variables up to 0x0300480F, the eight
track groups) equal on every frame, and the PCM buffers it plays equal from the 8th frame on. On the vanilla base
the first two frames' PCM differs in 3 bytes: samples mixed during the start-up, when the image with the hero units
spends one kernel call more (INFERRED cause; `m3-soma-in-fusion.md` 7). On MARS no frame differs. The 32-bit mixing
scratch buffer is left out: it is half written when the emulator's frame ends and differs in a few words at the
mixer's position of that instant (measured).

## 5. Hooks, sites, RAM

| Site | Unit | What |
|---|---|---|
| Fusion 0x08003B78 (mf `unk_3b78`), asm, whole-function guard 92 bytes, same hash on vanilla and mars | samus (`patches.json` `samus-fusion-voicesound`) | new gate `sm_voicesound_gate`: inside her swap the id is written down; else the displaced push, two shifts and pool load are re-done and the routine resumes at 0x08003B80 |
| gates of 0x0800270C, 0x08002738, 0x08002774 (`hook.s`) | samus | unchanged patches; inside her swap they now call `sm_snd_request`, `sm_snd_stop_request`, `sm_snd_stopall_request` instead of returning. 0x080027A8 still returns |
| `sm_update` (`samus.c`) | samus | two marked lines: `sm_snd_frame()` after the swap is undone; `sm_snd_death()` in her death branch |
| `soma.c` | soma | five marked lines: `soma_snd_frame()` after the switch test of `soma_update`; `soma_snd(0)` in `swing_start`, `(1)` at the jump, `(2)` at a landing after a fall, `(3)` at the knockback |

No patch of Aria's code and none of Fusion's driver. New symbols are one block at the end of each `symbols.txt`.

RAM: Samus's sound state EWRAM 0x0203F700-0x0203F7DF (queue, counters, a 16-entry request log, the header copies;
the kernel front end's area, cleared by Aria's start-up, as the unit's other state). Soma's IWRAM
0x03006180-0x0300623F (copies, counters; beyond the unit's 0x03006000-0x0300613F, ASSUMED free on the same evidence,
cleared by Fusion's start-up). Unit sizes as built: samus 7,600 bytes, soma 8,916.

Cost: a request is a few stores; a start is one header copy and one driver call. Not timed.

## 6. Checks and their mutations

`tools/emu_checks/hero_sound.py` (its docstring lists the steps): `hero-sound-samus`, `hero-sound-soma`,
`hero-sound-native`, each also `-mars`. About 20 s each. What they compare with: the hero's own game in an image
without the hero units, measured in the same run; header addresses are named through each game's own table read
from the ROM. On the MARS base the station's death reference for Samus did not come (the sprite did not hit her a
second time in 400 frames; not looked into), so `hero-sound-samus-mars` judges her dying sound's start and tracks
but not its length.

| `AOF_HERO_SOUND_MUTATE=` | Breaks | Check | Result |
|---|---|---|---|
| `samus-wrong` | every sound of hers plays the next table entry | `hero-sound-samus` | FAIL, 13 problems (beam: station 0xC8, castle 0xC9, ...) |
| `samus-mute` | no request is taken (as before this stage) | `hero-sound-samus` | FAIL, 12 problems (castle silent for every key) |
| `samus-cry` | the silence at her death is left out | `hero-sound-samus` | FAIL, 1 problem (D: Soma's voice 407 on player 6 two frames after her death) |
| `soma-wrong` | every sound of his plays the next song | `hero-sound-soma` | FAIL, 6 problems (swing 202 for 201, ...) |
| `soma-mute` | no sound of his | `hero-sound-soma` | FAIL, 7 problems (station silent; Samus's dying sound back) |
| `gate-voice` | the new gate always takes the castle path (image patched) | `hero-sound-native` | FAIL: the station's beep gone (0 against 16), driver state differs on 247 of 248 frames |
| `kernel-samus` | the kernel always answers Samus (image patched) | `hero-sound-native` | FAIL: Aria's driver differs on 432 of 432 frames |

VERIFIED (2026-11-11, `build/hero-sound/mut-*`).

The whole suite after the change (`python3 tools/test_emu.py --jobs 3 --out build/test-all`): 92 PASS, 0 FAIL, 0
SKIP: the 86 earlier checks, among them `samus-native-soma`, `samus-native-fusion` (and `-mars`, `-mars-demo`),
`soma-native`, `soma-native-mars`, `heroes` and `heroes-mars`, and the six new ones. `make test-unit`: 164 OK.
`make guards`: every guard ok on every base. The images without the hero units are byte for byte as before
(`adventure` c1d439fa..., `adventure-mars` b357cf22..., the hashes `m3-heroes.md` 7 records); the two demo images
change (the hero units are in them): `heroes` d50726ab..., `heroes-mars` 7ccbc6b8... VERIFIED.

Screenshots looked at (`build/hero-sound/t6/hero-sound-samus/`, `t5/hero-sound-soma/`): `C-beam.png` Samus at the
right edge of 03-23 with her shot in flight; `C-spin.png` her Screw Attack ball in 03-23; `H-hit.png` Samus in her
hurt pose in corridor 00-00 (Aria's "Short Sword" pickup banner is up: she had walked over the room's item);
`D-death.png` Samus at HP 1 at the killing hit; `D-dying.png` black (Aria's game over, as the adventure checks
require); `S-station-swing-jump.png` Soma in the save room with his HP 320 and MP 120; `S-station-death.png`
Fusion's death screen with Soma in the middle and the stray piece at his feet (the known fault). A screenshot shows
nothing about sound.

## 7. Not done, wrong, or not verified

1. **Nobody listened.** Volume balance, the priority maps and whether the sounds are pleasant are unjudged.
2. **Her bomb never goes off in the castle and her shots hit nothing in 03-23**, so the bomb explosion (0xDE), the
   missile explosion (0xD0) and the beam impact (0xF2) were never asked for by her code there (the request log of
   the check shows none). The sound path for them is the same as for the others (0xDE has two tracks and goes to
   player 1) but is NOT VERIFIED. This is the weapons piece's fault to repair; when the bomb explodes the sound
   should come with it.
3. **Her missiles**: Fusion arms them through `gButtonAssignments` (0x03001450), which is zero in her swap, so R
   arms nothing in play. The check copies the station's eight bytes there; then R arms (0x91) and R+B fires with
   both sounds. For the weapons piece: initialise those bytes in her swap.
4. **Songs with a tempo command run longer in Aria's driver**: her dying sound 241 frames against 230 (4.8 %). The
   one-track effects, which have none, are frame for frame equal. INFERRED: the two drivers count tempo
   differently; not investigated. Her Screw Attack sound (two tracks, tempo) could not be compared for length (the
   station's was cut by the landing).
5. Fusion's reversed sample type 0x20 plays forwards in Aria's driver (`port-cross-sound.md`): her morph sound.
   Unchanged, unheard.
6. Soma's attack-voice rule (every sixth swing) is a design value. His double jump, slide and back-dash have no
   sound (their Aria ids were not measured). His thrown soul still makes Fusion's missile sounds (the weapons
   piece).
7. Her looping sounds (speed booster) stop only when her own code stops them; under Aria's pause menu her update
   does not run. Not tried.
8. Aria's per-player volume state (`gMPlayVolume`, which `StartSong` resets) is not touched (its address is not
   known); ASSUMED harmless: the effect players are not faded by Aria in play.
9. Her sounds take mixer channels like any Aria effect (8 DirectSound channels). In the 1,108 frames compared no
   music note lost its channel; a busier room was not tried.
10. Not run on the demo images through the screen and a crossing (`heroes`, `heroes-mars` exercise the units but
    judge no sound); the checks here use cold-boot arrivals with the hero named at build time.
11. `hero-sound-samus-mars`: no station death reference (section 6).

## 8. Decisions made here (the lead may overrule)

- D1 The player map of 3.1 (her sounds on Soma's players; multi-track sounds on player 1).
- D2 Soma's death cry is silenced at her death by a higher-priority silent song on player 6 for 96 frames.
- D3 The castle's music plays on through her death; her "stop every sound" stops only her own sounds.
- D4 The group map of 4.1 (his voice on Fusion's voice group 7).
- D5 His attack voice on every sixth swing, cycling 402, 403, 404.
- D6 Priorities are rescaled linearly between the two games' scales (the prototype's maps).
- D7 The header copies are in RAM (the prototype's shortcut), not written into the image at build time.
- D8 Samus's hurt sound on player 6 (Soma's voice player), not on a music player as Fusion does.

## 9. What other documents should now say (not edited here)

- `m3-heroes.md` 5: "she is silent in the castle" and "No Aria sounds" are repaired; point here. Add: the hurt-pose
  wrapper 0x08003B78 is gated; the Samus unit has nine guarded patches.
- `m3-samus-in-aria.md` 3: add the 0x08003B78 gate and that three gates now pass requests to `sound.c`; 5: RAM
  0x0203F700-0x0203F7DF. `m3-soma-in-fusion.md` 2: RAM 0x03006180-0x0300623F; 4: the Sound row.
- `port-cross-sound.md` 3: Soma's hurt voice is 411 (not 408), death voice 407, attack voice 402-404 at some swings.
- `README.md`, `CLAUDE.md`: six more emulator checks (`hero-sound-*`); `docs/README.md`: index this page.
- `architecture.md` 5.1 / K25: sounds are played from the other game's data, not mapped to the host's ids.
