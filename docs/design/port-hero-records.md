# Hero records, measured (SP-18a)

Step SP-18a of `port-hero-state.md`: the two native hero records, written and read by real code inside each engine and
round-tripped in mGBA 0.10.5 (HLE BIOS). Test only; nothing here is in the shipping build.

- Code: `src/kernel/testhooks/hero-rec/` (test unit, built only with `--test-hooks hero-rec`):
  `fusion_samus_to_record`, `fusion_samus_from_record`, `aria_soma_to_record`, `aria_soma_from_record`, called from
  each engine's per-frame soft-reset check (same sites and guards as `front-probe`, so the two cannot be combined).
- Spike: `tools/spikes/hero-records/roundtrip.py`. Outputs in `build/hero-records/` (`result-*.json`, `soma.rec`,
  `samus.rec`, screenshots, the two images).
- Images: `--units all --test-hooks hero-rec`, cold-boot arrival `fusion:s1-west-tube` (Fusion session) or
  `aria:dance-hall-03-23` (Aria sessions). Fusion base: unmodified Fusion, **not MARS** (MARS not tested).

## Result in one line

Both records round-trip byte for byte, a damaged record is refused and writes nothing, the loaders leave the world
bytes alone, and each engine's code holds and checks the other hero's record unchanged for 120 frames. VERIFIED (three
tracer sessions, `build/hero-records/result-aria-fusion-aria-samus.json`; an earlier Aria run gave the same verdicts).

## Record format as built

Header 0x10 bytes, little-endian: hero id (1 Samus, 2 Soma), version 1, payload size (u16), CRC-16 (CCITT, init
0xFFFF, poly 0x1021) of the payload, engine that wrote it (0xF0 Fusion, 0xA0 Aria), 9 reserved zero bytes. This is the
header of `port-hero-state.md` section 6 with the CRC and engine codes made concrete.

**Samus, 0x30 bytes** (payload 0x20 at +0x10):

| Rec. offset | Size | Field | RAM (vanilla) | Load rule as built |
|---|---|---|---|---|
| 0x10 | 0x10 | `gEquipment` | 0x03001310 | +0x0..+0xC written back; +0xD (security) and +0xE (maps) ignored; +0xF `lowHealth` = energy < 30 (mf `hud.c`) |
| 0x20 | 3 | `gNumberOfCollectedTanks` bytes 0-2 (MARS `PermanentUpgrades`) | 0x0300003B | written back |
| 0x23 | 1 | `weaponHighlighted` | 0x0300124C | written back (but see below: the game rewrites it every frame) |
| 0x24 | 1 | ability count | 0x0300001B | written back |
| 0x25 | 0xB | status (none) and reserved | | zero |

**Soma, 0x1B0 bytes** (payload 0x1A0 at +0x10):

| Rec. offset | Size | Field | RAM | Load rule as built |
|---|---|---|---|---|
| 0x010 | 0x190 | player block | 0x0201325C | written back except +0x0A `currentCharacter` |
| 0x1A0 | 0x10 | status | location not measured | written as zero, ignored on load |

## What was run

Per engine, one tracer session (each under 60 s): reach gameplay (Fusion game mode 1 at frame 74; Aria game state 4
at frame 38), check that the buffer at EWRAM 0x0203E800 keeps a written pattern for 60 frames, poke a distinctive
hero, serialize, change the hero, deserialize, compare.

| Check | Samus in Fusion | Soma in Aria |
|---|---|---|
| Buffer 0x0203E800 untouched by the game for 60 frames | yes | yes |
| Record equals live state at serialize time (every byte) | yes (22 hero bytes) | yes (0x190 bytes) |
| Bytes changed between serialize and load | 15 | 22 |
| Live state after load equals live state at serialize (every hero byte) | **yes, no difference** | **yes, no difference** |
| Same after 60 more frames | yes | one byte: MP +1 (natural MP regeneration) |
| World bytes the record carries but the loader must not write | +0xD, +0xE kept (record held other values, CRC fixed) | `currentCharacter` kept (record held another value, CRC fixed) |
| Other RAM written in the load frame (EWRAM + IWRAM below the stacks, minus a plain frame's changes) | inconclusive: ~900 IWRAM bytes differ, OAM and sprite buffers redrawn after the suit and beam change | **none** |
| Aria pieces 2-3 (0x02000094-0x0200037F) over the test | not applicable | one byte, 0x020000AC: play time |
| Record with one payload byte flipped | refused (result 4, CRC), wrote nothing | refused (result 4), wrote nothing |

All VERIFIED by the spike's reads. The Fusion "other RAM" row is not evidence of a stray write: the load changes
suit and beam bits, and the game redraws its sprites from them the same frame. That the loader writes only the
listed addresses is INFERRED from its source (`herorec.c`: every store goes to the fixed bases above or the
mailbox), not measured.

Both games kept running after the round trip: the screenshots show Fusion's HUD with 2 tanks + 91 energy and 120
missiles (the restored 0x0123 and 0x0078) and Aria's HUD with HP 444 (VERIFIED by viewing
`build/hero-records/fusion-after-roundtrip.png` and `aria-after-roundtrip.png`).

## Cross test (the case the design is for)

- Soma's record, read out of Aria (`build/hero-records/soma.rec`), written into Fusion RAM at 0x0203E800: Fusion's
  hook ran the record check (header and CRC, by Fusion-side code) at once and after 120 frames: both pass, CRC equal to
  the one Aria computed, and all 0x1B0 bytes unchanged. VERIFIED.
- Samus's record from Fusion (`samus.rec`) into Aria RAM at 0x0203E800: the same, passes before and after 120 frames,
  0x30 bytes unchanged. VERIFIED.
- Limits: the buffer address is the spike's choice, not the kernel's mirror (that lives in kernel RAM, not yet
  built); a hand-over between the two was not made with a record in RAM (two sessions, not one crossing). INFERRED that
  the kernel mirror behaves the same, since the record format holds no pointers and no engine-specific encoding.

## Fields that did not round-trip, and why

None of the record's bytes failed to round-trip. Two fields do not hold what the document expects:

1. **`weaponHighlighted` is transient.** Poked to 2, it was 0 two frames later; poked to 1 and serialized in the same
   frame, the record held 1, the live byte was 0 again afterwards. VERIFIED. mf `samus.c` line 1378 sets it from the
   held input every frame (VERIFIED by reading). **Correction:** drop it from Samus's record (keep the byte reserved).
   It is not save state.
2. **`suitMiscStatus` bit 7 (`SMF_SA_X_SUIT`, mf constants) was set by the game.** Poked to 0x3B, it read 0xBB two
   frames later. VERIFIED. Why the game sets it was not investigated. The record stores what the game holds, so the
   round trip is exact, but a seed's start record should not invent bit 7 and the loader may need to mask it when the
   record comes from elsewhere. ASSUMED harmless until read.

Other corrections to `port-hero-state.md`:

3. **`currentCharacter` is a u8** at 0x02013266 (cvaos `ewram.h`; VERIFIED by reading), followed by `unk_13267`.
   The loader skips only the one byte; `unk_13267` stays with Soma's block.
4. **Soma's 16 status bytes are empty.** The location of poison, curse and petrify was not measured here; the record
   writes zeros and the loader ignores them. A swap therefore still cures statuses (review-character-swap M2). Open.
5. **Calculated stats are not recomputed.** The loader writes the block only; Aria's derived stats (0x020131EE..) were
   not checked after the load. The round trip changed stats back to equal values, so this did not show. A real arrival
   must run Aria's stats update after the load (INFERRED). Not tested.
6. **Vanilla base only.** On unmodified Fusion, bytes 0x0300003B-0x0300003D are tank counters, not
   `PermanentUpgrades`; the record carries them unchanged either way. MARS was not built or run.

## Not done

- MARS base; a real crossing carrying a record; the kernel mirror and CRC over the shared block; stats recalculation
  in Aria; status bytes; a Fusion-side proof that the loader stores nowhere else (only source reading).
