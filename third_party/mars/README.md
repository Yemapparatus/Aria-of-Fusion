# MARS (Metroid Advance Randomizer System): what the web page carries

By **the MARS Team**. Not relicensed by this project.

- `mars_patcher/`: the `.py` and `.json` files of MARS's per-seed patcher, `mars-patcher-py` @ 3a250c8
  (`src/mars_patcher/`), unchanged. GPL-3.0 (`LICENSE`, the clone's own file; MARS's README says "GPLv3").
- `m4rs.bps`: MARS's release base patch 0.14.1 (from its release archive `Randomizer.Patches.zip`), unchanged. It holds
  MARS's code (GPL-3.0) and MARS's item and door graphics (**CC-BY-SA-4.0**: attribution to the MARS Team, shared
  under the same licence).
- `MANIFEST.json`: each file's SHA-256 and the scan.

Copied on the lead's word of 2026-11-21 ("We should just use it as much as we need, with credit of course";
`docs/design/00-lead-directives.md`) by `tools/mars_vendor.py`, which scans every file against both vanilla ROMs first
(32-byte windows at a 32-byte step, romscan's rules): no window of either game was found. The web page's patch path
(`tools/web_pack.py`, `make web-release`) takes MARS from here; the command-line build still uses the clone and the
local base patch named by `MARS_PATCHER` and `MARS_BASE_PATCH`.
