# Samus's HUD in the castle: working prototype

Prototype for architecture milestone M5, built from `port-samus-hud-items.md` (sections 1 and 2) during the one-hour
push on 2026-11-11. Test-only code; it changes nothing in a normal build.

- Test unit: `src/kernel/testhooks/samus-hud/` (built only with `--test-hooks samus-hud`).
- Script: `tools/spikes/samus-hud-proto/run_hud.py` (`--phase hud`, `--phase hit`, `--phase hit --control`,
  `--phase death`, `--mp-cell`) and `mp_cells.py`. One tracer session per run, each under 60 s.
- Outputs (git-ignored): `build/samus-hud-proto/` (`result-*.json`, screenshots, `hud-corner-zoom.png`, the image in
  `img/`).
- Addresses are vanilla Aria USA (`A2CE`) unless marked. No ROM bytes in the unit, the script or this note (the
  patch guard is a SHA-1).
- Tags: **VERIFIED** (measured or read this session, method given), **INFERRED**, **ASSUMED**.

## Summary

1. **The HUD works.** With the flag set, Aria's HP number shows a value we choose (up to 4 digits seen: 1299), and a
   second number, the missile count, appears under the bars. With the flag clear, Aria's HUD is back to vanilla.
   VERIFIED by OAM read-back and screenshots.
2. **The HP-word proxy works for damage.** Energy 199 put in Aria's HP word; an enemy hit took it to 160, a second hit
   to 121. A control run with the flag clear took exactly the same damage on the same frame. So the hook leaves Aria's
   damage alone, and Aria's own damage path acts on her energy. VERIFIED.
3. **Death through the proxy.** Energy 20, one hit: the HP word went to 0 and Aria's game mode left play (0x02000064
   = 2); about 300 frames later play resumed in the arrival room with a fresh state. VERIFIED by RAM timeline. That
   mode 2 is Aria's game-over path is INFERRED; no screenshot was taken during it.
4. **MP bar off, in part.** Writing the MP bar's BG0 cells from the hook each frame holds against Aria's bar writer
   while MP is steady, and the missile count can sit on the emptied bar (section 2.4). But the bar stays empty after the
   flag is cleared, until MP changes. VERIFIED.
5. Not done: energy tanks, power bombs, icons, damage scaling (k), copying at swaps and crossings.

## 1. How the hook works

### 1.1 What Aria does (VERIFIED by reading cvaos `asm/code/code_08040A38.s`)

- `sub_080430B0` creates the HP display entity in slots 0x16-0x19. Update = `sub_0804306C` (through the literal at
  0x08043104), draw = `sub_08042E98`, position x 18, y 10.
- `sub_0804306C` (update), each frame: sets bit 4 of entity +0x59. Reads the s16 at EWRAM +0x404 (Aria's rolling HP
  counter; it rolls toward the HP word). If that differs from the cached value at +0x2C, it calls `sub_08042C78` and
  stores the value in the cache.
- `sub_08042C78(entity, value)` writes 11 digit codes into the entity (a sign slot and 10 digits, code 0x0C = blank,
  leading zeros blank). So the digit code supports up to 10 digits.
- `sub_08042E98` (draw) returns at once if bit 0x20 of EWRAM +0x42C is set (HUD hidden). Otherwise it draws one OBJ per
  non-blank digit (tile 128 + digit, 5 px apart), centred on the entity's x.

### 1.2 The patch

One patch, `test-samus-hud-aria-hud-number-update`: a long jump at 0x0804306C (8 bytes, through r3) to
`shud_update`. The routine is replaced whole. `shud_update` returns to Aria's caller through the untouched lr. The
literal 0x08043104 is not touched (the research note warns against it).

- **Flag clear:** `shud_update` repeats the vanilla routine exactly, and sets the draw pointer (entity +4) back to
  `sub_08042E98`. VERIFIED: draw pointer read back as the vanilla address (combined 0x08842E99) and the number showed
  Aria's HP.
- **Flag set:** the number's value comes from the mailbox (or the HP word, below). The draw pointer is set to
  `shud_draw`. That calls Aria's own draw for the energy. Then it saves the entity's digit codes and position, fills
  in the missile digits with `sub_08042C78`, moves the entity by the mailbox offsets, calls Aria's draw again, and
  restores everything. No new tiles, palettes or BG cells: the missile digits are Aria's own digit OBJ.

Mailbox (EWRAM 0x0203FF00, the last 256 bytes of EWRAM):

| Offset | Size | Meaning |
|---|---|---|
| +0 | u8 | flag: 0 vanilla, 1 Samus HUD |
| +1 | u8 | source of the big number: 0 = mailbox +2; 1 = the HP word 0x0201327A (the proxy); 2 = Aria's rolling counter |
| +2 | u16 | energy (source 0) |
| +4 | u16 | missiles |
| +6, +7 | s8 | missile number offset from the HP number, in pixels (the script uses x +57, y +10) |
| +8, +12 | u32 | counts of update and Samus-draw calls (for the check) |
| +16 | u16 | experiment: when non-zero, written to BG0 row 2 columns 4-11 (the MP bar) on every update with the flag set |

Whether 0x0203FF00 is free in all of Aria is ASSUMED. VERIFIED only that it read zero in this room after 96 frames.

## 2. Results

### 2.1 HUD values (VERIFIED: `run_hud.py --phase hud`, `result-hud.json`)

Cold-boot arrival `aria:dance-hall-03-23`, in play at frame 36. OAM digits read back (tile 128 + d) and screenshots
looked at (enlarged corner: `hud-corner-zoom.png`).

| Step | OAM digits, row y 6 | OAM digits, row y 16 | What is on screen |
|---|---|---|---|
| Vanilla | 320 | none | "320" in the blue circle, red HP bar and green MP bar full |
| Flag, energy 99, missiles 0 | 99 | 0 | "99" in the circle; a small "0" below the bars, about x 70 |
| Flag, 199, 10 | 199 | 10 | "199" in the circle; "10" below the bars |
| Flag, 1299, 255 | 1299 (x 4, 9, 14, 19) | 255 (x 63, 68, 73) | "1299" fills the circle; the 4th digit reaches its right rim. "255" below the bars |
| Flag cleared | 320 | none | Vanilla again |

- BG0 rows 0-4, columns 0-12: no cell changed in any of these steps (read back and compared with vanilla). So the
  bars are untouched, as intended for this step.
- All digit OBJ: palette 7, priority 0, the same as Aria's HP number.
- The missile number sits on the bottom edge of the HUD frame, under the green MP bar. It is readable. It does **not**
  replace the MP bar: the bar is still drawn.
- Four digits fit but are tight: the circle is drawn for three. 2099 (Samus's maximum) will look the same as 1299.

### 2.2 The proxy under an enemy hit (VERIFIED: `--phase hit`, `result-hit.json`; control `result-hit-control.json`)

- Set: HP word 0x0201327A = 199, max HP 0x0201327E = 199, flag 1, source 1 (the number shows the HP word), missiles 10.
- Soma walked left. Room exit at about frame 261 (one door fade), then into the next room, where a large purple
  axe-swinging enemy stands (screenshot `06-proxy-after-hit.png`; enemy not identified by id).
- Frame 710: HP word 199 to 160 (39 damage). The HUD showed "160" in the same frame, the missile row still "10". The
  HP bar shrank (BG0 row 1 columns 10-11 changed). Sixty frames later, standing still: 121 (a second hit of 39).
- Control, flag clear, same inputs: the same hit on frame 710, 199 to 160, then 121. The vanilla HUD showed the
  rolling counter (179 one frame after the hit, then catching up).
- So the damage is Aria's own `DamagePlayer` (0x08021654) result. Our hook does not touch it (it only reads the HP word).
  INFERRED that the 39 equals 2·ATK − DEF for this enemy and Soma's level-1 DEF; not checked against the enemy table.

### 2.3 Death through the proxy (VERIFIED: `--phase death`, `result-death.json` timeline)

- Energy 20, the same walk. RAM timeline (frame, Aria game mode 0x02000064, HP word, flag):
  - 106: mode 1, HP 20, flag 1.
  - 261-280: mode 3 then 1 (the door fade).
  - 710: mode 2, HP 0 (the hit; HP clamped at 0 and Aria left play).
  - 1007: mode 1, HP 320, flag 0 (play resumed with a fresh state; the mailbox was zeroed).
- Screenshot `08-death-240f.png` (frame 1310): Soma stands in the arrival room, dance hall 03-23, HP number "320",
  full bars, no Samus numbers.
- INFERRED: mode 2 is Aria's game-over path, and the restart at 1007 is the image's death handling (kernel restore or
  cold-boot arrival). No screenshot was taken during mode 2, so what the game-over screen showed is not established.

### 2.4 Hiding the MP bar (VERIFIED: `mp_cells.py`, `mp_cells.json`; `run_hud.py --phase hud --mp-cell 53776 --dy 3`)

- The MP bar is BG0 row 2, columns 4-11 (screen block 28). With MP full every cell holds the same full-segment value.
- Aria rewrites these cells while the MP display is changing: a cell poked to 0 was back one frame later while MP was
  refilling from 0. MP refills (0 to 1 in 33 frames here).
- With mailbox +16 = 53776 (palette 13, tile 528, the value a refilling segment showed; read from VRAM, not from ROM),
  the 8 cells held through every flag-set step. On screen the green bar is gone and the row shows a grey, empty bar;
  "255" (dy 3, OAM row y 9) sits on it, on the right half of the frame (`03-samus-e1299-m255-mpcell-dy3.png`,
  enlarged in `hud-corner-zoom-mpcell.png`).
- **Fault:** after the flag is cleared the cells stay grey (`04-flag-cleared-mpcell-dy3.png`: "320" is back, the MP
  bar stays empty) until the MP value changes. INFERRED: Aria's bar writer redraws only when its displayed MP value
  changes. The real thing must force a redraw at the swap back to Soma (find the writer's cached value, or rewrite the
  full cells itself).
- Whether 528 is the right "empty" tile at every MP maximum is not checked.

## 3. What the real thing still needs

1. **MP bar off for Samus, cleanly.** The overwrite works while she is the hero (2.4) but leaves the bar empty after
   a swap back. Find Aria's bar writer (not located) and gate it on the hero, or force its redraw at the swap.
2. **Energy tanks.** The research note proposes tank squares on the HP-bar row. That needs about 6-8 BG tiles, and the
   free tiles near 520-588 are not measured.
3. **Power bombs** and icons for missiles and power bombs (2 OBJ tiles or BG tiles).
4. **The number to show.** Fusion shows energy in the current tank (2 digits) plus tank squares; this prototype shows
   the full energy. Pick one. Source 2 (Aria's rolling counter) rolls slowly; source 1 (the HP word) is instant.
5. **Damage scale k.** Now Samus takes Soma's full damage (39 from this enemy, against 99 energy per tank). The
   research note's convert hook in `DamagePlayer` (default k 0.5) is not built.
6. **Copy at swaps and crossings.** Energy and max energy into the HP words when she becomes the hero, back to
   `gEquipment` when she leaves; Soma's HP saved and restored the same way. Not built.
7. **Max HP readers.** Aria code that reads max HP for Soma's formulas (hard mode, level growth) would read her max
   energy. Not checked.
8. **Death look.** Samus's death goes through Aria's death mode today. A Samus death pose is a polish item.
9. **Mailbox to real state.** The flag must come from the hero byte of the swap service, and missiles from her
   `gEquipment` copy. The test mailbox at 0x0203FF00 is not a home for real state.
10. **Hook placement.** The real hook can stay at 0x0804306C (one site, no shared literal). It conflicts with any
    other unit that patches 0x0804306C (none in `src/` today, checked with grep).

## What was run and what was not

- Run: 8 tracer sessions on the combined image (Aria unit, cold-boot arrival dance-hall 03-23, `samus-hud`), each
  under 60 s, one at a time. Plus one earlier run whose hit phase walked right: at frame 151 the mailbox read 0xFFFFFFFF and the HP word 0.
  INFERRED: Soma walked through the room's right-hand crossing and the engine handed over. Its results were
  discarded and the script now walks left.
- Not run: `make test`; any other room; MARS base; a swap or a crossing with the flag set; Fusion's side.
