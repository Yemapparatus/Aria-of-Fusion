# Port prototype: Soma on the station, drawn and animated as himself

Date: 2026-11-11 (one-hour push). Test unit `src/kernel/testhooks/soma-hero/` (no default image includes it), spikes
`tools/spikes/soma-hero/`, outputs `build/soma-hero/` (git-ignored). Everything ran in mGBA 0.10.5 (HLE BIOS) through
`tools/sram_trace.py`; nothing on hardware. Addresses are vanilla (Fusion `AMTE`, Aria `A2CE`) unless labelled.
Tags: **VERIFIED** (run or read this session, method given), **INFERRED**, **ASSUMED**.

## Result

Soma walks, turns, stops, jumps, swings his short sword, crouches, is knocked back and blinks on the station, with
his own animations chosen from his own state, and no part of Samus is drawn in play or through doors. VERIFIED by
screenshots I looked at (sheets listed in section 4). Two things are wrong: there is no hurt animation (none found
in Aria in the time), and **Fusion's death sequence draws chopped-up copies of Soma's tiles and yellow shards**
(section 4.4).

## 1. What the unit is

A copy of `soma-proto` (movement, doors, hatch swing, damage, melee; `soma.c`) plus a renderer built from
`soma-gfx` (`soma_hero_gfx.c`). Neither original unit was edited.

| Piece | Change from the originals |
|---|---|
| `soma.c` | Copied from soma-proto. Swing lengthened from 16 to 24 frames (Aria's short-sword swing, measured); damage now 6 frames in (ASSUMED timing). New crouch byte at `0x03006022`: DOWN on the ground stops walking and sets it |
| `soma_hero_gfx.c` | Replaces `SamusDraw` (`0x0800C594`) and `TransferSamusGraphics` (`0x0800DF94`) whole, as soma-gfx does. Animation state at IWRAM `0x03006040` (same ASSUMED-free range soma-proto uses). Chooses an animation from soma.c's state (grounded, vertical speed, horizontal speed, knockback, attack, crouch, facing), steps it with Aria's own durations, copies the frame and the sword sheet, writes 2 or 3 OAM entries |
| `patches.json` | The five soma-proto word patches and the two soma-gfx long jumps, renamed `test-soma-hero-*`, same guards |

Soma is drawn even when the flag byte `0x03006000` is clear: the long jumps replace Samus's draw and transfer whole,
with no fall-through. That is a test-unit shortcut; the real thing needs a branch on the hero byte at the top of both
routines (port-soma-gfx.md section 4).

Reproduce (each run under 60 s):

```sh
python3 tools/build_combined.py --units all --cold-boot-arrival fusion:md-docking-hall --test-hooks soma-hero \
    --out-dir build/soma-hero/img-dock
python3 tools/spikes/soma-hero/run.py build/soma-hero/img-dock/combined.gba build/soma-hero/dock moves
python3 tools/spikes/soma-hero/run.py build/soma-hero/img-dock/combined.gba build/soma-hero/door door2
python3 tools/build_combined.py --units all --cold-boot-arrival fusion:s1-save-room --test-hooks soma-hero \
    --out-dir build/soma-hero/img-s1
python3 tools/spikes/soma-hero/run.py build/soma-hero/img-s1/combined.gba build/soma-hero/s1 s1
# Aria-side measurements (image with an Aria cold-boot arrival, e.g. build/soma-gfx/img-aria):
python3 tools/spikes/soma-hero/aria_anims.py IMAGE build/soma-hero/aria
python3 tools/spikes/soma-hero/aria_weapon.py IMAGE build/soma-hero/weapon
```

`sheet.py` makes the contact sheets.

## 2. Soma's animation numbers (measured in Aria)

`aria_anims.py` holds keys in Aria and logs the player entity's animation pointer (`0x020004E4 + 0x68`) against
Aria's list (vanilla `0x08639660`). VERIFIED for each row below. Entry durations are read from the list at run time.

| Move | Aria animation | Notes |
|---|---|---|
| Stand | 0 | loops (frames 12/13/14/13) |
| Walk start | 26 | 8 frames, then walk |
| Walk | 1 | loops, 17 entries |
| Turn | 24 | about 11 frames, then walk |
| Walk stop | 25 | 86 frames: stop plus settle into the idle stance |
| Jump take-off | 50 | about 16 frames |
| Rising | 12 | measured from frame 16 to 38 of a held jump |
| Falling and landing | 13 | its last entries (frames 15, 12, 13) are the landing settle; no separate landing animation was seen |
| Swing | 4 then 5 | 4 for 21 frames, then 5 (recovery, 21 frames) |
| Crouch | 9 (down), 2 (held), 10 (up) | |
| Hurt | not found | no enemy contact was set up in Aria in the time |

Note: in the combined image the animation list's pointers are already relinked to the Aria half (VERIFIED: the
entity pointer `0x08A2A7B8`, combined address, appears as stored in the list). The renderer reads them unchanged. A
first version that added `ARIA_DELTA` again drew nothing (frame number garbage) until fixed.

## 3. The sword

`aria_weapon.py` presses B in Aria and dumps the weapon block and OAM per frame. VERIFIED:
- Aria loads the starting short sword's whole 16 x 4 tile sheet once into OBJ tiles `0x310-0x37F`; it does not change
  during the swing. The sheet is the 2 KiB blob at vanilla `0x081AC550` (blob 4 of report 10's `0x081AA53C` list, after
  its 4-byte header), found by searching the image for the live VRAM tiles (offsets only are printed).
- The palette (OBJ row 1) is 16 colours at vanilla `0x082098BC`.
- One OAM entry per step, 24 frames: `0x310` 16x16 (frame 0), `0x352` 32x8 (1-2), `0x312` 32x8 (3-5), `0x332` 32x8
  (6-11), `0x350` 16x8 (12-16), `0x370` 16x8 (17-23), with offsets from Soma's top part measured facing left; the unit
  mirrors them facing right.

The unit copies columns 0-7 of the sheet into Fusion OBJ tiles `0x18-0x1F`, `0x38-0x3F`, `0x58-0x5F`, `0x78-0x7F`
and the palette into OBJ row 1, and draws the step's entry with palette 1.

## 4. Screenshots, looked at

### 4.1 Moves, Main Deck docking hall (`build/soma-hero/dock/sheet-moves.png`, single shots `moves-NN-*.png`)

| Shot | Right | Wrong |
|---|---|---|
| stand | Soma's idle stance, feet on the floor line, own colours, behind the foreground as Samus | none seen |
| walk start, walk (left) | lean-in frame, then the walk cycle, facing left | none seen |
| turn | turn frame with the coat swinging | the turn plays on every direction change, even mid-step; Aria's exact trigger not checked |
| walk right, stop, stand | walk facing right; stop frame; stand | after 40 frames he is still in the 86-frame stop animation (Aria does the same, INFERRED from its length) |
| take-off, rising, falling | take-off frame, then a spinning frame in the air | the "rising" shot (frame 18) already shows animation 13 (falling): with soma-proto's jump the apex comes earlier than Aria's take-off length, so animation 12 is barely seen |
| landed | stance | none seen |
| swing 2/6/12/18/23 (`sheet-swing.png`, facing right) | lunge frames of animation 4; at frame 12 a long blade sticks out in front of him at hand height | at frames 2 and 6 the blade piece shows behind him (it is Aria's wind-up piece, mirrored; placement not compared against Aria pixel for pixel); at frames 18-23 the small end pieces are hard to see against the coat |
| crouch down, crouch, stand up | crouching frames, feet on the floor | none seen |

Feet: the single 15 px drop from soma-gfx holds for every frame looked at (stand, walk, swing, crouch). Aria's
per-frame position offset (entity `+0x24/+0x25`) is still not applied. INFERRED harmless for these animations.

### 4.2 Door (`build/soma-hero/door/sheet-door.png`, `sheet-door3.png`)

Walking right out of the docking hall (room 3) into room 0: during the fade only Soma's edge at the door shows,
fading with the room; nothing of Samus. In room 0 (the hangar with Samus's ship) he walks right with the walk cycle,
in his colours, in front of the ship. VERIFIED by looking. The fade to the new room took longer than 60 frames.

### 4.3 Save room hatch, enemy, hurt (`build/soma-hero/s1/sheet-s1.png`, `sheet-s1b.png`)

Sector 1 save room (room 19): he turns left, swings at the closed hatch (lunge frame visible), the hatch opens and he
walks into room 21. In room 21 a Zebesian is moved onto him by the test: energy 99 to 5, knockback, animation 13 as a
stand-in hurt pose, and blinking (4 frames on, 4 off) while invincible. The Zebesian, the hatches, the save pad and the
HUD keep their own colours and tiles. No Samus piece appears at any point.

Wrong: no hurt animation; in the hurt shots he overlaps the Zebesian. Invincibility drops by 2 a frame (soma.c and
Fusion both count it down; inherited from soma-proto), so the i-frames last about 30 frames, not 60.

### 4.4 Death (`s1-15` to `s1-20` in `sheet-s1b.png`) - wrong

A second contact at 5 energy kills him. soma.c hands the body back to Samus's code (soma-proto's choice) and Fusion's
death runs: the screen goes black, then white. On it, Soma's frame is drawn several times, chopped and offset, plus
yellow shards. The OAM count climbs from 18 to 126. INFERRED: Fusion's death draws Samus's suit-break pieces with
tiles from her `0x00-0x7F` block and palette rows 0-1, which now hold Soma and the sword. This needs Soma's own death
(Aria's) or at least hiding those pieces.

## 5. Budget

Measured in the docking hall, rooms 19 and 21 (Zebesian, two hatches, save pad) and through the door (`run.py` logs
every OAM entry that uses tiles below `0x80`, and the non-empty OBJ palette rows). VERIFIED:
- OAM: Soma 2 entries, plus 1 during the swing (Samus used up to 9). Totals seen: 6-28 entries in play.
- OBJ tiles: only Soma (`0x00-0x0F` and the three rows under them), the sword (`0x18-0x1F` and rows under them) and
  the HUD's `0x50`/`0x54` (palette 3) used tiles below `0x80` in every sampled frame, play and door. No clash seen.
- Palettes: Soma row 0, sword row 1, HUD row 3. Rows 0-7 and 15 are non-empty in the docking hall; the Zebesian and
  hatches drew in their own colours. Not checked: rooms where sprites use rows 1-2 (review N6), SA-X rooms.
- Transfer: 2 KiB of Soma plus 1 KiB of sword copied by CPU loop every call, from ROM. VBlank time not measured. It
  should copy only on a frame change and use DMA3.

## 6. Not done or not checked

- Hurt animation in Aria (needs an Aria room with an enemy); death animation; Soma's own death.
- Fall-through to Samus when the flag is clear (needs a trampoline with the displaced instructions as mnemonics).
- Samus's beam, missiles and particles: not fired (B swings), so not checked; landing dust and other effects did not
  appear in the shots. Any effect sprite Fusion spawns for Samus (water splash, damage spark) was not provoked.
- Other weapons and souls; the sword's damage box still is soma-proto's 24 x 20 px box, not Aria's hitbox.
- MARS bases, SA-X rooms, slopes, morph-ball-sized passages (passage arrivals are in morph-ball pose; Soma has none).
