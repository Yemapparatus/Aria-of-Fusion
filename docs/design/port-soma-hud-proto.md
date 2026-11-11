# Prototype: Soma's HUD on the station

Date: 2026-11-11. Builds on `port-soma-hud-menu.md` section 1 ("What to build first", step 1). Test-only code: it is
built into an image only with `--test-hooks soma-hud`. Tags: **VERIFIED** (run or read this session, method given),
**INFERRED**, **ASSUMED**. Addresses are vanilla (Fusion USA `AMTE`). Everything ran in mGBA 0.10.5 (HLE BIOS)
through `tools/sram_trace.py`; nothing ran on hardware.

Files:
- `src/kernel/testhooks/soma-hud/` (test unit: `unit.json`, `patches.json`, `symbols.txt`, `hud.c`).
- `tools/spikes/soma-hud-proto/run.py` (`build`, `run`, `crops`; variants by `SOMA_HUD_VARIANT`: empty, `missiles`,
  `plain`).
- Outputs in `build/soma-hud-proto/` (git-ignored): `run*.json`, full-frame PNGs and 6x crops of the HUD
  (`*-hud4x.png`).

## What it does

- One patch: a guarded long jump (8 bytes, `ldr r3` / `bx r3` / literal) over the entry of `HudDraw` 0x08072768,
  to `shud_hud_draw` in the test-hook region. Guard on the vanilla base only (`"bases": ["vanilla"]`); MARS's bytes at
  this address differ (VERIFIED, `tools/patchspec.py guard ... --base mars` gives another hash), so a MARS build skips
  the patch.
- Mailbox in IWRAM 0x03007FE0 (the front-probe bytes; the two units cannot be combined): `[0]` flag, `[1]` state
  written by the hook, `[2..3]` HP (u16), `[4..5]` MP (u16).
- **Flag clear:** the hook re-does `HudDraw` exactly (`HudDrawEnergy`, `HudDrawMissiles(0)`, `HudDrawPowerBombs(0)`,
  `HudUpdateGfx`, `HudDrawOam`; ref/mf `src/hud.c`). On the first frame after the flag is cleared it first sets
  Fusion's digit caches (`gEnergyDigits`, `gMaxEnergyDigits`, `gMissileDigits`) to 0xFF, so Fusion's own
  compare-and-copy redraws the digits and the tank squares.
- **Flag set:** `HudUpdateGfx` runs as before (minimap, weapon highlight), then every frame:
  - HP: tank-square tiles 0x53-0x57 and 0x75-0x77 cleared; 4 digits written into OBJ tiles 0x71-0x74 from Fusion's
    `sEnergyDigitsGfx` (0x083E7F1C, read from the ROM at run time); leading zeros blank; clamped at 9999.
  - MP: tiles 0x78-0x79 built exactly as `HudDrawMissiles` builds them (4-pixel digits from `sAmmoDigitsGfx`
    0x083E7A9C, 10 = blank, never highlighted); clamped at 999.
  - OAM: slots 0-1 energy box, 2 the missile counter (always on), 3 minimap blink, 4 minimap; power-bomb counter
    off; `gNextOamSlot` = 5.
  - Fusion's `gEquipment` (Samus's record) is not read or written.
- Size: about 1 KiB of Thumb code (VERIFIED, `build/soma-hud-proto/img/units/soma-hud/soma-hud.bin`).

## What was run and what is on screen

Image: `build_combined.py --test-hooks soma-hud --cold-boot-arrival fusion:s1-west-tube`. Each session: reset, wait
for game mode 1 (in game, reached at frame 14), 60 more frames, screenshot, then for each (HP, MP) pair write the
mailbox, set the flag, run 4 frames, screenshot and read back OAM 0-5 and hashes of OBJ tiles 0x50-0x5B and
0x70-0x7B; finally clear the flag, run 4 frames, screenshot. Three sessions of about 10 s each.

Looked at by eye in the 6x crops (VERIFIED, `build/soma-hud-proto/*-hud4x.png`), room Sector 1 (SRX), Samus
standing by the left door:

| Shot | Energy box (x 0-63) | Missile counter (x 68-83) |
|---|---|---|
| Fusion, flag clear (new game) | "ENERGY", below it "99" | none (Samus has no missiles) |
| HP 1, MP 0 | "ENERGY", below it "1", right-aligned at x 32-39 | missile icon, below it "0" |
| HP 99, MP 80 | "ENERGY", "99" at x 24-39 | missile icon, "80" |
| HP 320, MP 250 | "ENERGY", "320" at x 16-39 | missile icon, "250" |
| HP 1234, MP 80 | "ENERGY", "1234" at x 8-39 | missile icon, "80" |
| HP 1234, MP 0 | "ENERGY", "1234" | missile icon, "0" |
| HP 9999, MP 999 (clamp test) | "ENERGY", "9999" | missile icon, "999" |
| flag cleared again | "ENERGY", "99", as at the start | none |

Every number shown is the number poked; digits are Fusion's own glyphs (white with dark outline in the energy box,
the ammo font in the counter). VERIFIED (screenshots read by eye; OAM read back matches the table in "What it does"
in every Soma shot: slot 2 at x 68, y 2, 16x16, tile 0x58, palette 3).

Checks against Fusion's own HUD:
- **Flag clear is vanilla.** An image built without the test unit (`SOMA_HUD_VARIANT=plain`), same arrival, same
  frame (74): the screenshot is byte-identical to the hooked image's first shot (VERIFIED, `cmp` of the two PNGs).
- **Return to Samus restores her HUD.** After the flag is cleared, OBJ tiles 0x50-0x5B and 0x70-0x7B hash the same
  as before the flag was first set, and OAM 0-4 is the same except the minimap blink tile (0xC5/0xC6, animated)
  (VERIFIED, `run.json` and `run-missiles.json`).
- **With missiles and power bombs owned** (`SOMA_HUD_VARIANT=missiles`: weapon bits 0x21 poked, missiles 37/50,
  power bombs 5/10, energy 25): Fusion shows "25", missile counter "37" and power-bomb counter "5"; Soma's HUD shows
  HP/MP in the box and missile counter and hides the power-bomb counter; after the flag is cleared "25", "37", "5"
  come back (VERIFIED, screenshots and tile hashes).
- `gEquipment.lowHealth` stays Samus's: 1 with energy 25, 0 with 99, through the Soma shots (VERIFIED, read back).
  That also means **Samus's low-energy alarm keeps sounding while Soma's HUD is up** if she was low (INFERRED: the
  alarm reads `lowHealth`; the sound was not checked).

## Not done or not checked

- Not tested across a door, room load, pause screen, map screen or a crossing: whether Fusion reloads the HUD tiles
  there and the Soma digits come back is ASSUMED (they are rewritten every frame while the flag is set, INFERRED
  safe).
- Not tested on the MARS base (patch skipped there).
- The labels still say "ENERGY" and show the missile icon: no "HP"/"MP" art yet.
- No caching: Soma mode rewrites 12 OBJ tiles (384 bytes) every frame by CPU. Cheap but not free; not measured.
- The digits sit one cell to the right of Fusion's (Fusion uses 0x71-0x72 for "99", Soma right-aligns to 0x74), so
  "99" moves 16 px right when the hero changes. A design choice, easy to change.

## What the real thing still needs

1. **The hero byte, not a test flag.** Read the hero from the kernel's hero state (`port-hero-state.md`) and HP/MP
   from Soma's live record on the station; clear Fusion's digit caches on every swap and crossing (done here for
   the Soma-to-Samus direction; the other direction redraws every frame).
2. **Labels.** About 4 new 8x8 tiles of our own art, palette 3: "HP" over the "ENERGY" label (tiles 0x50-0x52) and
   an "MP" icon over the missile icon (0x58-0x59). Restoring Samus's label needs its source in the ROM found (the
   label is loaded with the HUD graphics at room load; address not traced) or a copy saved before overwriting.
3. **Max HP / bars.** Aria shows HP and MP as bars with numbers. The bottom-right cells 0x75-0x77 and the top row
   0x53-0x57 are free in Soma mode: room for a 40-pixel HP bar (5 tiles) and, with one more 16x8 OBJ, an MP bar.
   Bars need a few tiles of our own art (fill levels); ASSUMED 8-16 tiles.
4. **Low-HP warning.** Soma's own flag (e.g. HP below a quarter of max): blink the digits by swapping to the
   highlighted ammo glyphs or a palette change; and suppress Samus's low-energy alarm while Soma is the hero, so the
   wrong hero's alarm never sounds (`gEquipment.lowHealth` must stay Samus's for when she returns: mute the alarm
   instead of clearing the flag).
5. **Caching** like Fusion's compare-and-copy, so tiles are written only when a digit changes.
6. **MARS base:** a second guard for `HudDraw` on MARS, after reading what MARS changes there.
