# Port: drawing Soma in Fusion

Status: prototype works in the emulator (2026-11-11, one-hour push). Test unit `src/kernel/testhooks/soma-gfx/`,
spikes `tools/spikes/soma-gfx/`, outputs `build/soma-gfx/`. Everything ran in mGBA 0.10.5 (HLE BIOS) through the
tracer; nothing on hardware. Addresses are vanilla (Fusion `AMTE`, Aria `A2CE`) unless labelled.

## Result in one paragraph

With Fusion in play in the Main Deck docking hall, Soma is drawn where Samus stands, read at run time from the Aria
half of the image (vanilla address + `ARIA_DELTA`), with his own palette, facing the way she faces, standing when she
stands and running his walk cycle when she runs. His feet land on the same pixel row as hers (row 143 for both,
measured by screenshot difference). He goes behind Fusion's foreground mesh exactly as Samus does, and the HUD is
intact. The prototype is a cosmetic skin only: Samus's poses, physics, beam and hitbox are unchanged, and only the
stand and walk animations are mapped. VERIFIED (screenshots looked at: `build/soma-gfx/fusion-dock/z_stand.png`,
`z_runR2.png`, `z_runL1.png`, and the 12-frame cycle `build/soma-gfx/strip/walk_strip.png`).

## 1. Facts

### 1.1 How Aria stores and draws Soma

| Fact | Value | Tag |
|---|---|---|
| Create | `0x08014628` loads the gfx list `0x080E11D4`, palette `0x082097D4` into OBJ row 0, sprite `0x080E11C4`, draw function `0x08021494` (cvaos `src/code/code_08014548.c`) | VERIFIED (read cvaos) |
| Draw | `0x08021494` adds a per-frame offset to the position and calls the generic sprite draw `0x0803B9D0`; the sprite's frame never changes | VERIFIED (cvaos asm) |
| OAM | Always two parts, each 64 x 32 (shape horizontal, size 3): tile `0x390` on top, tile `0x398` 32 px below; palette 0; priority 2; facing left sets H-flip on both | VERIFIED (OAM dump, `aria_dump.py`) |
| Animation | DSVEdit's note is right: Aria animates Soma by **replacing the tiles** in his fixed OBJ block, not by changing OAM | VERIFIED (OAM stays the same while the VRAM block changes) |
| Pages | 37 pages from `0x081604A8`, stride `0x2004`: a 4-byte header (`00 04 10 10`) and 8 KiB of raw 4bpp tiles. Each page is a 128 x 128 px sheet, 16 tiles wide (a tile row is `0x200` bytes), holding **four 64 x 64 frames** | VERIFIED (DMA queue sources, below) |
| Frame n | page `n >> 2`; source = page + 4 + `(n & 1) * 0x100` + `((n >> 1) & 1) * 0x1000`. Copied as 8 rows of 8 tiles (256 B each, source stride `0x200`): rows 0-3 to the top part's VRAM rows, rows 4-7 to the bottom part's | VERIFIED: Aria's IWRAM DMA queue at `0x030034B8` (16-byte entries: source, destination, flags, length `0x100`) held these 8 copies to `0x06017200`, `0x06017600`, `0x06017A00`, `0x06017E00`, `0x06017300`, ... for five sampled frames (indices 13, 69, 70, 7, 99, 8) |
| 2 KiB blobs | 46 x 2 KiB from `0x081AA53C`, stride `0x804` (report 10). Which frame numbers use them, and their layout, were not checked | ASSUMED (frames 148-193, 8 tiles wide) |
| Animation list | `0x08639660`: pointers to animations; 0 = stand `0x0822A7B8`, 1 = walk `0x0822A7CC` | VERIFIED (entity `+0x68` changed between these while standing and walking) |
| Animation format | `{u16 count, u16 flags}`, then `count` x `{u8 frame, u8 duration, u16 flags}`. Stand: frames 12/13/14/13, durations 30/11/11/11. Walk: 17 entries alternating two pages (7, 99, 8, 100, ...) | INFERRED (format read from bytes; the frames it gives drew correctly in Fusion) |
| Palette | 16 colours at `0x082097D8` (after a 4-byte header at `0x082097D4`), into OBJ row 0 | VERIFIED (OBJ row 0 in Aria equals these 32 bytes) |
| Tiles per frame | 64 tiles (2 KiB) reserved and copied every new frame; much of it transparent | VERIFIED |
| Weapon | Separate sprite. Starting short sword: **one OAM entry per frame, at most 4 tiles visible**, drawn from the weapon block at tiles `0x310`-`0x37F` (slot E, 64 tiles), **palette 1**; the swing lasts 24 frames | VERIFIED (`aria_attack.py`) for that weapon only. Larger weapons and the other slots: not measured |
| Souls | Red souls are entities with their own graphics loaded on demand (`0x080E13BC` list, report 10). Tile and palette use: not measured | ASSUMED |

### 1.2 What Fusion gives Samus

| Fact | Value | Tag |
|---|---|---|
| OBJ mapping | 2D (32 tiles per row) | VERIFIED (the prototype's 2D placement renders correctly) |
| Tiles | Block `0x00`-`0x7F` (rows 0-3). `TransferSamusGraphics` (`0x0800DF94`) DMAs body to tile 0 and 32, legs to 20 and 52, arm cannon to 64 and 96, in VBlank (`VBlankCodeInGame`), plus SA-X to tiles `0x200`/`0x220` | VERIFIED (mf `src/in_game.c`) |
| Tiles actually used | Measured: tiles 0, 2-4, 20, 22-24, 64, 66, 68; body/legs transfers 64-160 B each | VERIFIED (`samus_budget.py`, standing, running, jumping, shooting) |
| HUD in her block | The energy display uses tiles `0x50`/`0x54` (row 2, columns 16-23) with palette 3 | VERIFIED (OAM dump) |
| Palette | `gSamusPalette` copied to OBJ rows from 0, `gSamusPaletteLength` = 64 B: **rows 0 and 1**. Her OAM uses rows 0 and 1 | VERIFIED (read `0x03004D88`; OAM dump) |
| OAM | `SamusDraw` (`0x0800C594`) writes from `gNextOamSlot`, clamped to 106; up to 9 entries measured; priority 2, or 1 when `gSamusOnTopOfBackgrounds`, 0 when dying. Runs in the game loop after `SpriteDrawAll` | VERIFIED (mf `src/samus.c`, `src/in_game.c`; OAM dump) |
| Position | `gSamusData` `0x03001244`: pose `+1`, direction `+0x12` (`0x10` right, `0x20` left), x `+0x16`, y `+0x18`, in 1/4 px; camera `gBg1X/YPosition` `0x03001228`/`0x0300122A` | VERIFIED (read at run time) |

## 2. The prototype (test unit `soma-gfx`)

Two guarded long jumps replace whole functions (test only; no default image includes the unit):

- `TransferSamusGraphics` 0x0800DF94 -> `sgfx_transfer`: chooses the frame (stand animation, or walk when Samus's pose
  is running, timed by `gFrameCounter16Bit`), copies its 8 rows from the Aria half into tiles `0x00-0x0F` of rows
  0-3 (top part at tile 0, bottom part at tile 8), and Soma's 16 colours into OBJ row 0. SA-X is not transferred.
- `SamusDraw` 0x0800C594 -> `sgfx_draw`: two 64 x 32 OAM entries at Samus's position (frame centred on her x, frame
  bottom 15 px below her y + 2 so the feet match), H-flip when she faces left, her priority rule, palette 0.

Reproduce:

```sh
python3 tools/build_combined.py --units all --cold-boot-arrival fusion:md-docking-hall --test-hooks soma-gfx \
    --out-dir build/soma-gfx/img-proto-dock
python3 tools/spikes/soma-gfx/fusion_run.py build/soma-gfx/img-proto-dock/combined.gba build/soma-gfx/fusion-dock
python3 tools/spikes/soma-gfx/walk_strip.py build/soma-gfx/img-proto-dock/combined.gba build/soma-gfx/strip
```

Spikes: `aria_dump.py` (Aria OAM, entity, VRAM block per frame), `find_src.py` (finds the DMA queue),
`match_frames.py` (first, wrong, contiguous-chunk hypothesis; kept as a record), `samus_budget.py` (Samus's OAM,
tiles and palette per frame), `aria_attack.py` (weapon swing), `zoom.py` (crop and enlarge a screenshot).

Known prototype shortcuts: the animation clock is global (no restart on a pose change); arm cannon, beams and
missiles still use Samus's rows and look wrong against Soma; morph ball, jumping, crouch and every other pose still
show the stand frame; `SamusDraw`'s slope and environmental-effect handling is dropped; SA-X graphics are not
transferred, so this unit must not be used in rooms with SA-X.

## 3. What does not fit

- **Tile budget.** Soma needs a 16 x 4 tile block (64 tiles) per frame against Samus's measured use of about 10-25
  tiles; it fits inside her `0x00-0x7F` block only by taking columns 0-15 of all four rows, which displaces the arm
  cannon (rows 2-3) and leaves the HUD tiles at `0x50`-`0x57` alone. VERIFIED that this coexists with the HUD in the
  docking hall. Free room for a weapon: columns 24-31 of rows 0-3 (32 tiles) if Samus's legs area (columns 16-23 of
  rows 0-1 and the HUD's columns) stay clear. INFERRED; which other Fusion systems use tiles `0x10`-`0x1F` and
  `0x30`-`0x7F` (beams, particles) was not audited.
- **Transfer size.** 2 KiB per animation frame change against Samus's 0.2-0.6 KiB. The prototype copies every frame
  with a CPU loop from ROM; it should only copy on a frame change and use DMA3 as Aria does (8 x 256 B). Frame
  cost: not measured. INFERRED small (2 KiB once per 3-30 frames is far under a VBlank's budget).
- **Palette rows.** Soma's body needs one row (0). His weapon needs a second (Aria row 1, which Samus also owns).
  Fusion's other OBJ rows belong to the HUD (row 3, measured), SA-X (row 8, mf) and room sprites; whether rows 1-2 are
  free while Soma is the hero is not checked (review N6 still open).
- **Priority.** Samus's rule (2, or 1 on top of backgrounds) works for Soma unchanged. VERIFIED: he passes behind
  the docking hall's foreground mesh as she does.
- **OAM count.** Soma's body is 2 entries plus 1 for the starting sword, against Samus's up to 9. No problem. VERIFIED
  for those cases.
- **Weapons and souls.** The sword swing is a separate sprite of up to 4 visible tiles from a 64-tile block with its
  own palette (VERIFIED for one weapon). Bigger weapons, red-soul projectiles and their graphics loads were not
  measured; they are entities with on-demand graphics in Aria and need their own tile and palette slots in Fusion.
- **Feet offset.** The 15 px drop was measured on one standing frame. Aria applies a per-frame offset in its draw
  function (`0x08021494` adds entity bytes `+0x24`/`+0x25` to the position); the real port must apply it per frame.

## 4. Design for the real thing

1. A Fusion-side Soma renderer in the `soma_in_fusion` region, entered from the same two sites when the hero byte
   says Soma (a branch at the top of `SamusDraw` and `TransferSamusGraphics`, falling through to Samus's code
   otherwise), so the swap is a byte change plus one forced transfer.
2. Frames from Soma's own animation state, not from Samus's pose: Soma's update (or the cosmetic proxy's pose map,
   review A1) sets an animation number; the renderer reads Aria's animation list `0x08639660` + `ARIA_DELTA` in
   place, keeps its own frame and timer, and applies Aria's per-frame position offset.
3. VRAM: Soma's 64-tile block at columns 0-15 of tiles `0x00-0x7F` (as the prototype), copied by an 8-entry DMA
   only on frame change; weapon block at columns 24-31 after an audit of Fusion's use of that block.
4. Palettes: row 0 for Soma, one row for the weapon (row 1, after Samus's row-1 users are known); the kernel's swap
   reloads both and restores Samus's on the way back.
5. Souls: give each soul effect a graphics descriptor read from Aria's tables in place and load it into a reserved
   Fusion sprite graphics slot on use; measure peak tiles per soul before choosing the slot size.
6. Gate: a test that draws every one of Soma's animations in a Fusion room and compares his lowest pixel with the
   floor, plus a VBlank-time measurement.

## Not checked

The 46 2 KiB blobs; animations other than stand and walk; any weapon other than the starting sword; soul effects;
frame cost; Fusion's other users of OBJ tiles `0x10-0x7F` and palette rows 1-2; MARS base images; SA-X rooms.
