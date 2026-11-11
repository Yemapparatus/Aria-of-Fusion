# Sound for a visiting hero (cross-sound)

Status: research, 2026-11-11, one-hour push. No game code changed. Scripts in `tools/spikes/cross-sound/`, outputs
in `build/cross-sound/`. Addresses are vanilla GBA bus addresses unless marked "combined".

## The answer in short

Each engine's own driver can play the other game's sound effects **as they sit in the other half of the combined
image**, with no copying of track data, voice groups or samples. Measured both ways in the emulator: Aria's driver
played Fusion's beam, hurt, morph, spin-jump (noise channel) and mid-air (wave channel) sounds from Fusion's half, and
Fusion's driver played Aria's swing, jump and voice sounds from Aria's relocated half. In each case the same samples
played, the length in frames was the same as in the native driver, and nothing crashed (VERIFIED, section 5).

So "map Fusion SFX ids to Aria ids first" (architecture section 5.1, risk K25) can be dropped. Play the real sounds.
What is needed is small:

1. a table per host of foreign sounds: header address, music player or group, and a priority on the host's scale;
2. a start call into the host driver that takes a header address instead of a song id;
3. new 8 + 4n byte header copies only where the priority must change (the header holds the priority);
4. one known difference: Fusion's voice type 0x20 (a reversed sample) plays forwards in Aria's driver;
5. (added by the verifier) a header whose reverb byte has bit 7 set changes the host mixer's global reverb, and the
   change stays after the sound ends. In Aria this is measured: Fusion's dying sound (0x8E, reverb byte 0xD0) set
   Aria's mixer reverb from 25 to 80 for the room's music too. Header copies must clear that byte. See "Independent
   verification".

The core result was re-measured during play, through each game's own call path, with the room's music running and
the mixer's PCM buffer compared against an identical run without the foreign sound (see "Independent
verification").

## 1. Formats

### Fusion (Nintendo MP2K format, driver rewritten in C)

- Sound request: `SoundPlay(id)` at 0x0800270C calls `InitTrack(sMusicTrackDataRom[e.group].pTrack, e.pHeader)`, where
  `e = sSoundDataEntries[id]` (ref/mf `src/audio_wrappers.c`). VERIFIED (source).
- `sMusicTrackDataRom` is at 0x080A8CDC (8 x 12 B: track RAM, variables RAM, max tracks, priority-check flag), and
  `sSoundDataEntries` is at 0x080A8D3C (8 B per id: header pointer, u16 group, u16 group). VERIFIED (read from
  `SoundPlay`'s literal pool in the ROM). The table has 745 ids. VERIFIED (script; it stops at the first non-ROM
  pointer).
- Song header: tracks, blocks, priority, reverb (1 B each), voice group pointer, then one pointer per track. This is
  the MP2K layout. VERIFIED (`InitTrack` asm in ref/mf `asm/audio_internal.s`, and `sound/tracks/*.s`).
- Voice (12 B) and DirectSound sample header (u16 type, u16 loop flag 0x4000, u32 frequency, u32 loop start,
  u32 size) are the same as MP2K. VERIFIED (ref/mf `include/structs/audio.h`, `AudioCommand_Voice`; the script
  decoded sample headers in both ROMs with the same layout and the same frequency value 10764288 for most samples).
- Track commands are the MP2K opcodes 0xB1-0xCF (ref/mf `include/constants/audio_engine.h`). Fusion treats MEMACC as a
  no-op, has a special 0xB6, and handles TEMPO and VOICE in the main loop. VERIFIED (source).
- Voice types Fusion uses, by count of songs: 0x00 530, 0x08 140, 0x04 99, 0x09 34, 0x20 26, 0x80 31, 0x01/0x02/0x03
  about 11 each, 0x0A 8, 0x40 2, 0x0B 1. **0x20 is Fusion's own type**: `UpdateMusic` starts a 0x20 channel at the
  sample's end (`unk_18 = size << 14`), so the sample plays backwards. VERIFIED (census by script; ref/mf
  `src/audio.c` lines 150-160).

### Aria (stock MP2K, `m4a`)

- Sound request: `PlaySong(id)` 0x080D7910, which calls `StartSong(id)` 0x080D73B8 for ids below 0x400. StartSong
  applies its own priority rule and calls `m4aSongNumStart` 0x080D9378, which calls `MPlayStart` 0x080D9A64.
  VERIFIED (cvaos `src/code_080D73B8.c` for the logic). The two m4a addresses are INFERRED from the BL targets in
  the ROM, which match the cvaos call structure.
- `gMPlayTable` is at 0x0827CCD8 (8 players) and `gSongTable` is at 0x0827CD38 (495 ids, 8 B each: header, ms, me).
  VERIFIED (cvaos `sound/*.inc`; the script reads them).
- Header, voice and sample formats are stock MP2K and match Fusion's. VERIFIED (same decoder on both ROMs).
- Voice types Aria uses: 0x08 350, 0x00 57, 0x80 24, 0x01/0x02/0x03 one each. It uses no command that Fusion's driver
  lacks. TUNE (36 songs) and LFO/MOD are present in Fusion's command table. VERIFIED (census by script; the Fusion
  command table is in ref/mf `src/data/audio.c`).

### Can one driver read the other's data where it sits?

- Pointers: Fusion's half is at its vanilla base, and Aria's half was relocated with every pointer fixed. A Fusion
  header's pointers (voice group, tracks, samples) are therefore valid in the combined image, and so are a relocated
  Aria header's (for example, swing 0xC9 has its header at combined 0x08B998E8 and its sample at combined 0x08BAB158).
  VERIFIED (emulator, section 5).
- Fusion data in Aria's driver: every type Fusion uses is handled by stock MP2K except 0x20. Aria's mixer tests only
  bits 0x80/0x40/0x07 of the type when a note starts and 0x08 in the mixer, so 0x20 plays as a forward, pitched
  DirectSound sample. VERIFIED twice by the verifier: by reading the mixer (ref/cvaos `asm/m4a0.s`, the ARM loop at
  0x080D88BC tests only `type & 8`; there is no reverse or compressed path, unlike later MP2K versions where 0x10 is
  reverse and 0x20 compressed), and in the emulator during play: the type-32 channel's current pointer moved
  forwards from the sample's start (0x0811ACB0 header, pointer 0x0811AD6F then 0x0811AE1F, remaining count 236
  then 60). In Fusion, 0x20 is Fusion's own reversed type: its mixer (ref/mf `asm/sound_code.s`, `cmp r4, #0x20`)
  has a separate path, and `src/audio.c` starts it at the sample's end. VERIFIED (source and asm read). Both drivers
  treat 0x20 as pitched, so only the direction differs. Nobody listened. This affects morph ball (0x80) and one of
  the two voices of jump (0x7E).
- Aria data in Fusion's driver: every type and command Aria uses is handled. VERIFIED (census plus emulator).
- **Track count.** Aria's `MPlayStart` clamps a song to the player's track count. Fusion's `InitTrack` does **not**
  read `maxAmountOfTracks`: it zero-fills `0x50 x tracks` bytes of track variables. A foreign song with more tracks
  than the group holds would overwrite the RAM that follows. VERIFIED (asm read; offset 5 is never loaded; re-read
  by the verifier: `BitFill` of `0x50 * header[0]` bytes, then an init loop over `header[0]` tracks, in ref/mf
  `asm/audio_internal.s` 0x080045A8; Aria's clamp re-read in ref/cvaos `src/m4a.c` `MPlayStart`). Every
  sound listed in section 3 has one track, except Samus dying (5 tracks). Not exercised in the emulator.
- **Reverb byte (added by the verifier).** Header byte 3 is the reverb. Aria's `MPlayStart` calls
  `m4aSoundMode(reverb)` when bit 7 is set, which sets the whole mixer's reverb; Fusion's `InitTrack` calls
  `DoSoundAction(reverb)` in the same case, which sets `gMusicInfo.reverb` (marked unused in ref/mf). VERIFIED
  (source and asm). 181 of Fusion's 745 headers and 44 of Aria's 495 have bit 7 set; among section 3's sounds only
  Fusion's dying (0xD0). VERIFIED (verifier's own table read). Measured in Aria during play: playing Fusion's dying
  header through `PlaySong` changed the mixer reverb from 25 to 80, and it was still 80 110 frames later. VERIFIED
  (emulator). The author's RAM-poke runs skip this step of `MPlayStart`, so they could not see it. Effect in Fusion:
  INFERRED none audible (field marked unused); not measured.
- Mixer rate: both run at 10512 Hz with the same pitch convention. Fusion's init action 0x0193F600 decodes to
  6 DirectSound channels, volume 15, rate index 3 (176 samples per frame, 10512 Hz). Aria's
  `DEFAULT_SOUND_MODE` is 8 channels at 10512 Hz, and the emulator read 8 channels at the title. VERIFIED for Aria's
  8 (emulator). Fusion's 6 is INFERRED (decoded constant). Aria can change rate through `AudioCommand`, which was not
  checked during gameplay.

## 2. Players, channels, priority

| | Aria (stock m4a) | Fusion |
|---|---|---|
| Players or groups | 8 players. Tracks: 7, 5, 1, 1, 1, 1, 1, 1 | 8 groups. Tracks: 10, 10, 2, 2, 2, 2, 3, 1 |
| Ids per player or group | 126, 67, 61, 68, 29, 88, 50, 6 | 210, 0, 85, 38, 52, 238, 77, 45 |
| Mixer channels | 8 DirectSound (+ the 4 GB channels, ASSUMED) | 6 DirectSound (+ the 4 GB channels, ASSUMED); the channel array has 11 entries |
| Driver priority check | `checkSongPriority` = 0 on all players, so `MPlayStart` always restarts | flag 1 on groups 1, 2, 4, 5, 7 |
| Game-level rule | `StartSong`: start if the playing header's priority <= the new one, or the player is idle | `InitTrack`: on a checked group, skip if current > new |
| Priority scale | SFX headers 40-100 | SFX headers 128-255 |

All rows were VERIFIED by script from the ROM tables, except the channel counts (see above) and the rules (read in
source and asm).

Where to play a visiting hero's sounds: on **the slots the native hero uses**, because the native hero is not there
(one body). In Aria, Soma's sounds use players 2 (swing), 4 (jump, hit), 5 (landing) and 6 (voice). In Fusion,
Samus's sounds use groups 2 (movement, hurt) and 3 (weapons). Aria's player 7 (6 ids) and Fusion's group 7 (1 track)
are the least used and fit sounds with no native counterpart. INFERRED.

Priority: a Fusion header played by Aria keeps its priority byte (128-255). On Aria's shared players that byte blocks
Aria's own effects (40-100) until the sound ends. An Aria header played by Fusion (40-60) loses to every Fusion sound
on a checked group. The fix is a header copy with a rescaled priority (section 4).

## 3. The sounds each hero needs first

### Samus in the castle (Fusion ids, played by Aria's driver)

Ids come from ref/mf `include/constants/audio.h` and the `SoundPlay` call sites (`fusion_sound_calls.py`). Header,
group and voice types were read by `cross_sound.py`.

| Id | Use | Group | Header | Tracks | Prio | Voice types |
|---|---|---|---|---|---|---|
| 0xC8 | normal beam | 3 | 0x0827D2B4 | 1 | 195 | 0x08 |
| 0xCA | charge beam | 3 | 0x0827D30C | 1 | 195 | 0x08 |
| 0xCE | missile | 3 | 0x0827D438 | 1 | 195 | 0x00 |
| 0xDD | bomb set | 3 | 0x0827D9D4 | 1 | 180 | 0x08 |
| 0x88 | Samus hurt | 2 | 0x0827C9F0 | 1 | 128 | 0x08 |
| 0x7E | jump (not slowed) | 2 | 0x0827C8AC | 1 | 164 | 0x08, **0x20** |
| 0x71 | spin jump start | 2 | 0x0827C700 | 1 | 163 | 0x04 (noise) |
| 0x7F | mid-air (`SamusMidAir`) | 2 | 0x0827C8D8 | 1 | 164 | 0x03 (wave) |
| 0x81 | landing (`SamusStanding`) | 2 | 0x0827C914 | 1 | 161 | 0x04 |
| 0x80 | morph ball | 2 | 0x0827C8F4 | 1 | 164 | **0x20** |
| 0x64, 0x65 | running steps | 2 | 0x0827C358, 0x0827C374 | 1 | 161 | 0x08 |
| 0x91 | weapon highlight | 3 | 0x0827CDAC | 1 | 161 | 0x08 |
| 0x8E | dying | 0 | 0x0827CD60 | **5** | 255 | 0x00, 0x08, 0x20 |

The use labels for 0x7E, 0x71, 0x7F, 0x81 and 0x80 are INFERRED from the function that calls them. Nobody listened.

### Soma in the station (Aria ids, played by Fusion's driver; headers at vanilla address, add 0x00800000 in the combined image)

| Id | Use | Player | Header | Prio | How the use is known |
|---|---|---|---|---|---|
| 201 (0xC9) | swing, most short swords (16 weapons) | 2 | 0x083998E8 | 50 | weapon table +0x18, and the emulator trace of B |
| 199 (0xC7) | swing, 21 weapons | 2 | 0x083998B0 | 50 | weapon table +0x18 |
| 0xC2-0xCC, 0x160, 0x161 | the other swing sounds | 2 | see `report.json` | 50-55 | weapon table +0x18 |
| 402 (0x192) | Soma voice on attack | 6 | 0x0827E5BC | 45 | emulator trace (B) |
| 185 (0xB9) | jump | 4 | 0x08399728 | 50 | emulator trace (A); 6 call sites in Soma's code |
| 187 (0xBB) | landing | 5 | 0x08399760 | 40 | emulator trace |
| 306 (0x132) | landing variant | 5 | 0x08483A24 | 100 | emulator trace (second jump) |
| 408 (0x198) | voice, probably hurt | 6 | 0x0827E664 | 45 | call site 0x080218B8, just after `DamagePlayer` 0x08021654 |
| 179 (0xB3), 315 (0x13B) | hit, probably hurt | 4 | 0x08399684, 0x0848BA38 | 60, 50 | call sites 0x0802185E and 0x08021774 in the same range |
| 405, 406, 407, 409, 411, 427 | other Soma voices | 6 | 0x0827E610 ... | 45-60 | call sites 0x0801B020-0x0801C9EE in Soma's code |

The trace rows are VERIFIED (`soma_sounds.py`, vanilla Aria: a new header on that player in the frames after the
key press). The weapon-table rows are VERIFIED (table read; layout from DSVEdit via diamondsoul `aos-kb.md`). The
hurt rows are INFERRED: they are call sites inside an address range, and Soma was not damaged during the run. All
Soma sounds listed have 1 track and voice type 0x08. Player 6 (ids 400-440, 487-494) looks like the voice bank
(INFERRED).

## 4. Design: a foreign-sound table per host

One small table per host engine, generated at build time from the ROMs (it contains addresses and small numbers,
no ROM bytes), linked into that engine's hook unit:

```
struct ForeignSound { u32 header; u8 slot; u8 priority; u8 tracks; u8 flags; };  // 8 B per entry
```

- `header`: the foreign header's **combined** address (Fusion's as is; Aria's plus ARIA_DELTA through
  `tools/layout.py`). When the priority must change, point it instead at a header copy (8 + 4n bytes, made at build
  time from the ROM and written into the image, never committed): same voice group and track pointers, new priority
  byte. A copy is also needed when the reverb byte has bit 7 set (Fusion's dying, section 1): clear it, or the host's
  global reverb changes for good.
- `slot`: Aria player or Fusion group. Default: the slot the native hero uses for the same job (section 2).
- Host start call:
  - Aria: `MPlayStart(gMPlayTable[slot].info, header)` (0x080D9A64), behind the same check `StartSong` makes
    (current priority <= new, or idle). Do not go through `PlaySong`/`gSongTable`: those are id-based ROM tables.
  - Fusion: `InitTrack(sMusicTrackDataRom[slot].pTrack, header)` (0x080045A8). The build must assert
    `tracks <= maxAmountOfTracks` for the slot, because `InitTrack` does not clamp.
- Callers: Samus code in Aria (option (d) runs Fusion's own Samus code) reaches `SoundPlay(id)`. Its hook replaces
  the id lookup with `ForeignSound[id]` while in Aria. That is about 90 call sites, but one function: hook
  `SoundPlay` 0x0800270C once and leave the call sites alone. INFERRED from the review-samus-in-aria R4 count. Soma
  code in Fusion calls one new-code `cross_sound_play(id)` that reads Aria's id from its table.
- Rescale priorities: map Fusion 128-255 to Aria 40-100 and the reverse, keeping the order within each game. The exact
  map is a design value. ASSUMED that a linear map is good enough.
- Type 0x20: either accept forward playback, or generate reversed sample copies at build time into free space in the
  image (two samples of 264 and 411 bytes for jump and morph) with voice-group copies pointing at them. Only a
  listening test decides.
- Nothing needs re-pointing in track or sample data, and nothing needs copying apart from the optional header and
  voice-group copies above.

## 5. Measurements (emulator, about 10 s each)

Method: `aria_plays_fusion.py` / `fusion_plays_aria.py` boot an image and reach the title (Aria by SELECT at the v0
selector, Fusion with no keys, 700 frames). They then do by RAM writes exactly what `MPlayStart` (Aria player 7) or
`InitTrack` (Fusion group 7) does for a chosen header, and they log each frame's track state and every mixer channel
owned by that player or group. Image: a copy of `build/aria-save/combined.gba` (selector boot, SHA-1 prefix
840b069b221c) in `build/cross-sound/selector-snapshot.gba`. No source, image or hook was changed.

| Run | Driver | Header (combined) | Result |
|---|---|---|---|
| control-vanilla-aria | Aria (vanilla ROM) | 0x083998E8 swing | sample 0x083AB158 on a channel for 12 frames, track ended |
| combined-fusion-beam | Aria | 0x0827D2B4 Fusion beam | all 4 Fusion samples (0x0812B614 ... 0x0812D674) played in turn, track ended at frame 32 |
| control-fusion-beam | Fusion | 0x0827D2B4 | same 4 samples, ended at frame 32 |
| combined-fusion-hurt | Aria | 0x0827C9F0 | sample 0x0811B124, 9 frames, ended |
| combined-fusion-morph | Aria | 0x0827C8F4 | type-0x20 channel with 0x0811ACB0, 2 frames, ended |
| combined-fusion-spinjump | Aria | 0x0827C700 | CGB channel type 4 (noise) owned by the player, ended |
| combined-fusion-midair | Aria | 0x0827C8D8 | CGB type 3 (wave, Fusion wave data), 10 frames, ended |
| combined-fusion-dying | Aria | 0x0827CD60 | first of 5 tracks played (player 7 has 1 track): clamped as expected, no fault |
| combined-aria-swing | Fusion | 0x08B998E8 | Aria sample at combined 0x08BAB158, 12 frames (as vanilla), ended |
| combined-aria-jump / control-aria-jump | Fusion / Aria | 0x08B99728 / 0x08399728 | 11 frames in both, same sample |
| combined-aria-voice402 | Fusion | 0x08A7E5BC | Aria sample at combined 0x08AE99E8, 11 frames, ended |

Every run ended with runner result "ok" and no watchdog failure. VERIFIED (JSON in `build/cross-sound/emu-*.json`,
screenshots beside them). The verifier re-ran `fusion_plays_aria.py` for swing (same result: 12 frames, sample
0x08BAB158) and `cross_sound.py` (same tables). The dying row's "no fault" holds for the RAM pokes only: the real
`MPlayStart` also applies the header's reverb byte (section 1). Not measured by the author: audio output; behaviour
during play; Aria's mixer rate after an `AudioCommand` rate change; the reversed-sample difference. The verifier has
since measured the PCM buffer during play and the direction of type 0x20 in Aria (next section); listening and the
rate change remain open.

## Independent verification (2026-11-11, second agent)

Method, different from the author's: no RAM pokes. In a copy of the image under `build/verify-cross-sound/` (never
committed), one entry of the host's own id table was pointed at a foreign header, and the hero then pressed the key
that plays that id during play, so the game's own call path ran (Aria `PlaySong` -> `StartSong` -> `MPlayStart`,
Fusion `SoundPlay` -> `InitTrack`). Each run was repeated on the unpatched image with identical inputs. Every frame
the host mixer's PCM buffer was dumped (Aria `SoundMixerState` +0x350, Fusion `gMusicInfo` +0xBC4, 2 x 1584 B
each) together with the busy channels. Scripts: `verify_aria_gameplay.py`, `verify_fusion_gameplay.py`,
`verify_compare.py`. Outputs: `build/verify-cross-sound/`.

| Run | Host, room, music | Patched entry | Result |
|---|---|---|---|
| aria-foreign | Aria, first castle room after aria-route's way into control; music player 0 busy (status 7) | id 201 (Soma's swing) -> Fusion beam 0x0827D2B4 | PCM identical to the control run up to the B press, different from the next frame; Fusion's 4 beam samples on channels 3-5 until frame 32 after the press; the music's 3 channels kept running and player 0 stayed at status 7; PCM identical again 55 frames after the press (reverb tail) |
| aria-foreign20 | same | id 201 -> Fusion morph 0x0827C8F4 (type 0x20) | type-32 channel with 0x0811ACB0, current pointer moving forwards, 2 frames; PCM differs, then matches again |
| aria-foreigndie | same | id 201 -> Fusion dying 0x0827CD60 (5 tracks, reverb 0xD0) | mixer reverb 25 -> 80, still 80 after 110 frames; no fault |
| fusion-foreign | Fusion, cold-boot arrival `fusion:s1-west-tube` (own build), Samus in control, group 0 music playing | Fusion id 0xC8 (beam, group 3) -> Aria swing, combined 0x08B998E8 | PCM identical up to the B press, then different; Aria's swing sample (0x08BAB158 combined) on a group-3 channel for 12 frames, as in vanilla Aria; the music channel kept running |

All runs: runner result "ok", no watchdog failure. VERIFIED (emulator, `build/verify-cross-sound/*/log.json` and
`compare.json`).

What this confirms: the central conclusion (each driver plays the other game's sounds from where they sit, beside
its own music, through its own start path). The header addresses, priorities, track counts and group capacities in
sections 2-3 for the ids checked (Fusion 0xC8, 0x80, 0x7E, 0x88, 0x8E; Aria 185, 201, 402; Fusion groups 0-7) were
re-read by the verifier's own script and match. The InitTrack track-count hazard was re-read in asm and holds.

What changed in this document: Aria's handling of type 0x20 went from INFERRED to VERIFIED (asm and emulator); the
reverb-byte side effect was added (sections "The answer in short", 1 and 4); section 5's "not measured" list was
updated.

What remains unproven: nobody listened, so "sounds right" is not shown; PCM difference proves the sound is mixed, not
that it is correct audio. Only one sound per direction went through the real path in play (beam in Aria, swing in
Fusion), plus morph and dying in Aria; jump, voice and the rest are still only RAM-poke results. The A press in the
Aria run did not start id 185 (the PCM was identical in both runs, and the channel played was an Aria sample), so
`soma_sounds.py`'s jump = 185 mapping was not reproduced in this room; not investigated. The track-count overflow in
Fusion was not provoked in the emulator. The reverb change in Fusion was not measured. Aria's mixer rate after an
`AudioCommand` change was not checked.

## 6. Scripts

- `cross_sound.py [ARIA_ID ...]`: decodes both sound tables, the listed sounds and a voice-type and command census.
  Writes `build/cross-sound/report.json`.
- `fusion_sound_calls.py`: `SoundPlay` call sites in ref/mf with the calling function.
- `aria_song_calls.py [ID ...]`: static list of `PlaySong`/`StartSong` call sites in Aria with a constant id.
  791 sites, in `build/cross-sound/aria-song-calls.txt`.
- `soma_sounds.py`: vanilla Aria run that reports which ids Soma's actions start.
- `aria_plays_fusion.py IMAGE HEADER aos|noaos LABEL` and `fusion_plays_aria.py IMAGE HEADER LABEL`: the
  measurements above.
- `verify_aria_gameplay.py IMAGE native|foreign|foreign20|foreigndie`, `verify_fusion_gameplay.py IMAGE
  native|foreign` (IMAGE: a `--cold-boot-arrival fusion:s1-west-tube` build) and `verify_compare.py DIR_NATIVE
  DIR_FOREIGN`: the verifier's in-play runs. Outputs in `build/verify-cross-sound/`.

## What to build first

1. Promote `cross_sound.py`'s table reader into `tools/` as a generator: from a list of (host, foreign id, slot,
   priority) rows in a data file, emit the `ForeignSound` table and any header copies at build time, with the
   `tracks <= slot capacity` assertion for Fusion hosts.
2. Aria host: a hook-unit function `xs_play(entry)` that applies `StartSong`'s priority rule and calls `MPlayStart`
   0x080D9A64. Test it with an emulator check that repeats `combined-fusion-beam` through the function instead of
   RAM writes.
3. Fusion host: `xs_play(entry)` calling `InitTrack` 0x080045A8. Same check, with Aria swing 201.
4. Hook Fusion's `SoundPlay` 0x0800270C so that it uses the foreign table while Samus is in Aria (for option (d)),
   and give Soma's new code in Fusion a `cross_sound_play(aria_id)`.
5. Fill the two first-dozen tables from section 3, then run a listening session with the lead: the priority map,
   and whether forward playback of type 0x20 (jump, morph) is acceptable or needs reversed copies.
6. Pin down Soma's hurt sounds (408, 179, 315) with a short trace in which Soma takes a hit (the `soma_sounds.py`
   run walked into the next room without damage).
