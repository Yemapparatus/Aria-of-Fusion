# Symphony of the Colors v1.0 by JonataGuitar, re-encoded for this project (the same colours)

`symphony-of-the-colors-v1.0-aof.bps` gives the clean Castlevania: Aria of Sorrow (USA) ROM JonataGuitar's palette
mod "Symphony of the Colors" v1.0. It is **our re-encoding** of JonataGuitar's BPS patch: applied to the clean ROM
it gives exactly the ROM the original gives (the same target CRC32, 00d0fddf, and the same bytes). Every run that is
already in the player's own ROM is copied from there instead of carried in the file, so the file holds no byte of
either game; the colours it carries are JonataGuitar's.

- **The colours are entirely JonataGuitar's work.** The readme that comes with the original credits JonataGuitar as
  the artist who overhauled all of the game's palettes. It also thanks **LagoLunatic** (DSVEdit), **sorrow** (help
  with animations DSVEdit could not show) and **Pehtronos** (a fix to some soul values).
- **Permission:** JonataGuitar's permission to share it, relayed by the project lead on 2026-11-23
  (`docs/design/00-lead-directives.md`: "there's permission to share yes"; "Yes, re-encode it").
- **Not relicensed** by this project: it stays JonataGuitar's work under JonataGuitar's terms.
- **Made by** `tools/palette_reencode.py` from the original (`<diamondsoul>/vendor/palettes/symphony-of-the-colors-v1.0.bps`,
  141,702 bytes, SHA-256 03de3b167f9b79a6688d6e5aca1f8562080e191a6a35bab24108c1238df59a2c, the lead's workspace;
  the original is not in this repository). The tool checks that the result is the original's and that no 32-byte
  window of either ROM is in the file.
- **Used by** the randomizer's "Castle palette" setting (`docs/design/m14-patcher.md` 13): applied to the clean Aria
  before its relocation.
