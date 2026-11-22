# MARS data (copied with the lead's permission)

The MARS Team's Metroid Advance Randomizer System. Copied here under the lead's rule of 2026-11-21 (MARS's code and
data may be used and copied as far as the project needs, credited, not relicensed: GPL-3.0; its art CC-BY-SA-4.0).
See `THIRD-PARTY.md`.

| File | What | Source |
|---|---|---|
| `mf-locations.json` | MARS's location list for Fusion: the 24 major locations (by `source`) and 103 minor locations (area, room, block), each with its vanilla item. The combined randomizer's stub graph (`tools/rando/gen/stub.py`) reads it, and SeedSpec names the Fusion half's locations as MARS's patcher does (`docs/design/m14-seedspec.md`). | `mars-patcher-py` @ 3a250c8, `src/mars_patcher/mf/data/locations.json`, byte-identical (SHA-256 1089477788dd53d1e3f86eef03e1828ce4d1f5af0b035064f313e871cb20ce40) |

Scanned against both ROMs before it was committed (every aligned 16-byte chunk looked for in each ROM): no chunk
found in either. It holds names and small numbers only. Credit: the MARS Team.
