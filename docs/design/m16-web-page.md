# M16: the randomizer's web page (round R3, lane W1, 2026-11-23)

The page of `m14-web.md` (package W1): the player's two ROMs checked in the browser, the settings drawn from the
generator's own schema, the seed field, the build with progress, the downloads, the seed code in the address, the
licence and credits page, the title art and the remembered ROMs. Lane W2 builds the worker that runs our Python
(Pyodide) at the same time; until it lands, the page is tried against a stand-in (`web/dev/stub-worker.js`). The
lanes and the worker interface are the coordinating session's R3 notes; section 4 says how the page uses it.

## 1. What is built

| File | What |
|---|---|
| `web/index.html`, `web/app.js`, `web/style.css` | The page. Plain HTML, CSS and JavaScript, no framework, no build step. Three steps (ROMs, settings, build), then "How to play" |
| `web/about.html` | The licence and credits page (section 5) |
| `web/site.js` | The site's own facts, filled in by the release (W4): the release's source archive, the release's name, the address of the release that made a given data version |
| `web/dev/stub-worker.js` | The stand-in builder: answers every message with fixed data (a 32 MiB image of zeros); `index.html?worker=stub`. Not for a release |
| `web/art` -> `../art`, `web/LICENSE.txt` -> `../LICENSE` | Symbolic links, so the lead's picture and the licence text have one copy. A release must copy what they point to (`cp -rL`; W4) |
| `tools/rando/schema.py`, `python3 -m tools.rando schema` | The settings schema (section 3) |
| `tools/web_serve.py`, `make web-serve` | The local preview (section 6) |
| `web/heroes.html` | The two heroes: each hero's equivalents in the other world and what else is good to know (section 11) |
| `tools/tests/test_web.py` | 26 unit tests (sections 5, 8 and 11) |

## 2. The ROM checks

Each picked file is checked in the page before anything else, with Web Crypto's SHA-1 against the hashes `make
verify-roms` checks (`layout.json` `games`, written in `web/app.js` `ROMS`; `test_rom_hashes_match_layout` keeps them
equal). A file that is not the clean dump is named in plain words, from what its first 192 bytes and its size say:

| The file | The page says |
|---|---|
| a zip, 7-Zip, RAR or gzip archive | unpack it first and pick the .gba inside |
| the other game's clean dump | it is moved into its own box, and this box asks again |
| the other game, not clean | "This is Castlevania: Aria of Sorrow (USA version), not Metroid Fusion. It belongs in the other box, but it is not the clean dump either." |
| the right game, another region (the game code's last letter) | "This is the Japanese version of Metroid Fusion. The randomizer needs the USA version (game code AMTE)." |
| the right game and region, the wrong size | a bad or trimmed dump, or a modified ROM |
| the right game, region and size, a later revision byte | the revision, and that the first release is needed |
| the right game, region and size, another SHA-1 | "a modified ROM (a patch, a hack or another randomizer applied) or a bad dump", with the clean SHA-1 |
| a randomizer image (game code `AOFE`) | not the original game |
| another GBA game | its header's title and game code |
| no GBA header | not a GBA ROM, with its size |

VERIFIED (run in the desktop app's browser pane, 2026-11-23, with files made in the page, none a game's): each row's
message for a synthetic file, the other game's file moved to its box, both boxes accepted when the expected hashes were
set to the synthetic files' (page memory only); Web Crypto's SHA-1 of 8 MiB of zeros equals Python's
(`5fde1cce...`). NOT run: the real ROMs in the page (the pane's file picker cannot be driven; the comparison itself is
the verified part). ASSUMED: the region letters (E USA, P Europe, J Japan, and the rest of `REGIONS`) as GBA game codes
use them.

**Remembered ROMs** (the lead, 2026-11-21: "Sure", when the player ticks the box, off by default): ticking writes a flag
in `localStorage` and both files into IndexedDB (`aof-randomizer`); nothing is written while it is unticked, and
unticking deletes both. On the next visit the files are read back and checked again. VERIFIED (run): tick, reload,
both files back and checked; untick, the database and the flag gone.

## 3. The settings schema (`python3 -m tools.rando schema`)

The page builds its whole form from the schema the worker returns, so a new setting needs a line in
`tools/rando/schema.py` and no page code. `test_every_setting_described` fails when a key of `gen/settings.py`
`DEFAULTS` (or of one of its object settings) has no field.

- **What it holds:** `defaults` (the generator's `DEFAULTS`), `sections`, `fields` (each: `key`, `path`, `section`,
  `label`, `kind`, `default` or `default_by`, optional `help`, `advanced`, `choices`, `min`, `max`, `optional`,
  `min_count`, `total`), `objects` (how an object setting is written), `presets`, `code_prefix`, `max_seed`.
  `total` (lane V, 2026-11-27; on the Metroid count only): `{add, add_at_zero, text}`. The page shows `text` under the
  field with `{n}` replaced by the value plus `add`, or by `add_at_zero` when the value is 0. For the Metroid count it
  reads "Needed in all: 6" for 5 scattered: the vampire Metroid behind Graham comes on top (`m14-vampire-metroid.md`).
  `test_metroids_in_all` checks every value against the generator's `settings.metroids_needed`.
  `max_seed` (2^63 - 1) is a decimal string, which the page reads with `BigInt`: `JSON.parse` would round it to 2^63
  (lane W2's note, 2026-11-23). Every number in the schema is below 2^53 (`test_numbers_exact_in_a_browser`).
- **Kinds:** `choice`, `multi`, `int`, `bool`, `names` (a comma-separated list), `json` (for experts), `const`.
  `default_by` makes a default follow another field: a crossing preset decides its groups and pairing.
- **Shown:** the crossing preset and pairing, the Metroid count, the Chaos Ring, the heroes offered, the swap rule and
  the compass. Under "More options": the door groups, the doors kept as they are, the crossings' own seed, each hero's
  start items and the logic options (JSON).
- **Not in `gen/`:** the data version hashes every `.py` file directly in `gen/` and `logic/` (`gen/data.py`
  `SOURCE_DIRS`); labels decide no placement, so the schema lives beside them and leaves every seed code as it was.
  VERIFIED (read): the data version's sources list.
- **One object for one choice.** The generator replaces top-level settings whole and seeds its random streams from
  the settings' text (`gen/core.py` `_stream`, VERIFIED by reading), so `{"version": 1, "preset": "default"}` gives
  other seeds than the default object `{"version": 1, "preset": "default", "pairing": "cross-first"}`. The page
  therefore writes an object setting by one rule (`schema.py` `normalise`, mirrored line for line in `web/app.js`):
  when every field has its default's value it sends the default object as it is; otherwise the `const` fields and
  only the fields that differ from what the others imply (`partial`, the crossings), or every field (the start items,
  which `settings.check()` needs whole). A seed code decoded from the address is never rewritten (section 4).
  VERIFIED: Python by `test_normalise` and `test_presets_resolve_and_are_canonical`; the page in the browser, the same
  cases (preset Mixed and back to Standard gives the defaults exactly; crossing preset "all" gives `{version 1,
  preset "all"}`; pairing "any" on the default preset gives `{version 1, pairing "any"}`, as Python does; back again,
  the defaults exactly).
- **The presets** (a Reading, question 1): Standard (the defaults), Mixed crossings (`sectors`), Everything shuffled
  (`all`), Items only (`vanilla`). The page shows "Custom" when the form matches none.

## 4. The worker, as the page uses it

The page starts `worker/rando-worker.js` (W2's) on load, or `dev/stub-worker.js` with `?worker=stub`, and uses the
R3 interface: `init` -> `ready` (shown in the footer: generator and data version), `schema`, `decode`, `build`,
`progress` and `error` at any time. Details W2 can rely on:

- **The schema:** the page expects `{type: "schema", schema}` with `schema` equal to
  `tools.rando.schema.settings_schema()`.
- **A build sends** either `code` (when the form still shows a code decoded from the address or just built, unchanged)
  or `settings` (full, by section 3's rule) and `seed`. The seed is always present: when the field is empty the page
  draws one below 2^53 itself, so it is exact in JavaScript and Python. A typed seed up to 2^63 - 1 (`MAX_SEED`) above
  2^53 is sent as a BigInt.
- **ROM bytes:** read fresh from the picked files at each build and transferred; the page keeps only the file
  handles, so it holds no copy of either ROM between builds.
- **`done`:** `image` is wrapped in a Blob at once (an object URL for the download link), `filename` is used when
  given (longer than 180 characters: the name prefix and the code's first 40 characters, for a code that carries a
  link table), the spoiler is saved as `Metroidvania - Aria of Fusion Randomizer <code> spoiler.txt`; `code` goes into
  the address after `#` (`history.replaceState`, so no reload and no new history entry); `seed` (a number or a BigInt)
  and `sha1` are shown.
- **`decoded`:** fills the form and the seed field; `settings` are taken as they are. When its `dataVersion` differs
  from `ready`'s, the page warns that the image may differ and links the release `site.js` names for it.
- **`error`:** shown in plain words, with `kind` in front; for `kind: "version"` the page reads the data version from
  `version` (or `dataVersion`) and links that release's address from `site.js`; for `internal` it adds that the fault
  is the page's, not the player's files. A worker that fails to start (no `worker/rando-worker.js` yet) gives one
  notice at the top and a disabled build button. VERIFIED (run, the stub): each of these paths.

## 5. The licence and credits page (`web/about.html`)

GPL-3.0-or-later with the licence's full text (`LICENSE.txt`), the public source repository's address
(https://github.com/Yemapparatus/Aria-of-Fusion, the lead, 2026-11-28; every page's footer links it as "Source code",
`test_source_code_link`) and, in a release, the release's own `source.zip` (`site.js` `source`); then the credits from
`THIRD-PARTY.md` for what the page carries: **fusecv** (the relink list and the Aria logic, "full permission", not
relicensed), **the MARS Team** (the base patch, the per-seed patcher and its data under GPL-3.0; its item and door
graphics CC-BY-SA-4.0 with the change the castle's renderings make stated), **Randovania contributors** (the Fusion
logic database, GPL-3.0), **Pyodide 0.27.8** (MPL-2.0, with CPython under the PSF licence), and the two packages lane
W2's pack ships for MARS's patcher, **typing-extensions 4.11.0** (PSF-2.0) and **frozendict 2.5.1** (LGPL-3.0-only,
its source and licence text carried unchanged), **LagoLunatic** (DSVEdit's enemy names, MIT), the lead's title
picture; and the sources learned from. Last, that the project is not affiliated with Nintendo, Konami or the MARS
Team, that the page carries no part of either game, and that the ROMs are not sent anywhere.
`test_credits_on_the_page` checks the names the lead asked for. `THIRD-PARTY.md` lists all three (VERIFIED, read at
6170fb3: Pyodide and typing-extensions in W2's row, frozendict in the row of MARS's patcher's packages, with the pack
noted). Any package a later pack adds is credited here too.

The title art: `art/title-source.webp` (the lead's picture), cropped by CSS above its own PRESS START
(`art/title.json` `press_start_box` starts at y 134 of 160).

## 6. The local preview: `make web-serve`

`tools/web_serve.py`: Python's http.server on 127.0.0.1 only (port `WEB_PORT`, default 8000), serving `web/`, plus
`/dev/schema.json`, the schema made live (reloaded on each request) for the stub. `http://localhost:8000/?worker=stub`
gives a working page without Python in the browser. A `file://` address cannot work: browsers give Web Crypto and
workers only to a secure address or localhost (the page says so). VERIFIED (run): the page, the art, the licence, the
live schema served; `worker/rando-worker.js` 404 until W2's lands.

## 7. Memory and phones

The design keeps the page's own share low: the ROMs are file handles (no bytes kept), each build reads them and
transfers both buffers to the worker, the image comes back transferred and is wrapped in a Blob, and the previous
image and spoiler are released before the next build starts. INFERRED: the page's peak is the two transferred ROMs
plus one 32 MiB image; the worker's share (Pyodide's heap with its own copies) is W2's to measure, both on a phone in
W3. VERIFIED (run): at 375 x 812 (the pane's phone size) the page has no horizontal scroll (scroll width 375) and every
control is usable; at desktop size the column is 46 rem wide.

## 8. Checks

- **Unit tests** (`tools/tests/test_web.py`, in `make test-unit`): the CLI prints the schema; every setting described;
  the defaults and choices are the generator's (swap rules, Chaos Ring chances, crossing presets, pairings, groups,
  each preset's groups and pairing); the presets resolve and are written by section 3's rule; `normalise`; the page's
  ROM hashes equal `layout.json`'s; the image name is the patcher's; the credits; nothing loaded from another host.
  Mutations (VERIFIED, run in memory, nothing written): a setting added to `DEFAULTS` without a field, a hash changed in
  `app.js`, fusecv dropped from `about.html`, a CDN script in `index.html`, a preset written `{"preset": "sectors",
  "pairing": "any"}`, `max_seed` sent as a number: each fails its test, and the first passes again once undone.
- **In the browser** (the desktop app's pane, with the stub; VERIFIED, run): section 2's table; a build with the
  defaults and seed 12345 (the code in the address, the downloads named, 33,554,432 bytes and its SHA-1 shown); an
  address with a code filling the form (crossing preset Mixed, three Metroids, seed 777) and the build sending that
  code unchanged; one setting changed clearing the address, the build sending settings and seed and a new code going in;
  a version error and an unreadable code; a Metroid count of 25 refused and the build button held; the remembered ROMs.
- `make test-unit` in this lane's worktree (VERIFIED, run, 2026-11-23, at 81e2e48: W2's 6170fb3 merged, the two fixes
  of section 3 and 5), the ROMs, the toolchain, MARS's files and `.tools/mars-pydeps` linked in from the main checkout:
  431 tests, one expected failure, one skipped, one failure. The failure is `test_mars_seed`'s
  `test_pins_are_complete_and_target_is_under_tools`, which asks that `.tools/mars-pydeps` resolve inside the tree; the
  link resolves to the main checkout. With the link moved aside it passes. (At 34f8dba, without the ROMs: 420 tests,
  five errors, all five reading the Aria ROM.)
- `make web-equal` (lane W2's, `m16-web-python.md`) in this worktree at 81e2e48 (VERIFIED, run; the bundle built here
  by `make rando-bundle`, W2's two pinned Pyodide downloads copied from its worktree and checked by SHA-256 by `make
  web-pyodide`, nothing downloaded): PASS. Seeds 1-3 from the worker under Node equal the command line's (5cf55388,
  1ebb0038, ddaed1c7; seed 2 from its code).

## 9. Not done

- The real builder: lane W2's worker. The page has run only against the stub.
- ~~**Works offline once loaded**~~: built since, section 12. (Was: no service worker yet. It needs the release's whole file list
  (Pyodide's included) and each release at its own address, so it fits W4 (question 4).
- The real ROMs in the page, and the page on a real phone (W3).
- The "How to play" text is written from the design documents, not from playing the page's image: the swap's buttons
  (`m15-swap-anywhere.md`), the goal (`m14-randomizer.md` 6) and "a flashcart that runs 32 MiB images" (CLAUDE.md's
  target) are ASSUMED to read right for a player.

## 10. Questions for the lead

1. **The presets.** Standard (the defaults), Mixed crossings, Everything shuffled, Items only (no door changes: the
   ship and Mina's or Arikado's way back join the worlds). **Recommendation:** these four; add a "Soma alone" or
   "no swaps" preset only once one has been played.
2. **The wording:** the page's name "Metroidvania: Aria of Fusion Randomizer", its first line ("Metroid Fusion and
   Castlevania: Aria of Sorrow joined into one GBA image and one randomized world"), the eight lines of "How to play"
   and the credits. **Recommendation:** read them on the preview (`make web-serve`) and correct anything; the page
   avoids every word the design rules forbid for a crossing.
3. **The source's address** for the licence page (`web/site.js` `source`): which public address will hold the source?
   **Recommendation:** the repository's public page, filled in at the release (W4).
4. **Offline use.** **Recommendation:** a service worker in W4, caching the release's own file list, per versioned
   address.
5. **Expert settings on the page:** the door groups, the doors kept as they are, the crossings' seed, the start items
   and the logic options (JSON) sit under "More options". **Recommendation:** keep them there (the CLI's users and
   racers may want them); remove the logic options if they confuse players.

## 11. The two heroes page (`web/heroes.html`, 2026-11-23)

The lead (`00-lead-directives.md`, "2026-11-23: the page's section on each hero's equivalent abilities"): an instruction
section on each hero's equivalent abilities in the other world, from the lead's list, with any other important change
added. Built as its own page, linked from "How to play" and the footer: "Soma on the station" (a table of what the
station asks of Samus and what Soma uses, then his moves), "Samus in the castle" (the same the other way, then her
moves), and "Also good to know". Every line was checked against the build before it went on the page; where the
lead's line and the build differ, the page says what the build does and the difference is in 11.2.

### 11.1 Each line and its source (VERIFIED by reading at this lane's head, merged with m1 at 3e83cb5)

| Line on the page | Source |
|---|---|
| The station table (Missiles ... Gravity Suit) | `tools/rando/logic/data/capabilities.json` `tables.soma@fusion`, made by `make_caps.py` from `tools/soma_logic.py`; names from `tools/rando/gen/data/pool.json`. `test_station_table_is_the_logics` compares every listed cell with it. Varia, Wide and Plasma are `true` there |
| Ledge grab | `m8-soma-mode.md` 52; `src/soma/soma.c` `ledge_grab`; check `soma-ledge` |
| Missile blocks: every red soul with a hit; Mandragora and Bomber Armor reveal only; four with no hit | `tools/soma_logic.py` comment above `NO_HIT_SOULS`, `MISSILE_SOULS`, `POWER_BOMB_SOULS`; `m15-playtest-station.md` 2.2, 2.3; check `soma-reds-missile`; the lead, 2026-11-23 |
| Super Missiles: 17 red souls and Shadow Knight; power bombs and the Giant Ghost kill those Gerons | `src/soma/combat.c` `SUPER_SOULS` (equipped bytes, index + 1) and the Shadow Knight note (`sc_blue_box`); `capabilities.json` `Can Kill Purple Geron`; `m11-soma-elements.md` 18 (the ghost kills both Gerons) |
| Core-X: red souls only | `src/soma/combat.c` `boss_core_x_soul` call (not Mandragora's or Bomber Armor's blast, no blue soul, no kick); `m8-soma-bosses.md` 12.2 |
| Charged Swing: hold B, the Charge Beam's weakness, station only, Mega Core-X takes nothing else, the logic first | `m13-charged-swing.md` 1, 12, 13; `m14-drops.md` (its box: works only on the station); `capabilities.json` `events` `VariaCore-X` needs it |
| Ice: Catoblepas's clouds, Cockatrice's beam | `tools/soma_logic.py` `GATE_SOULS["freeze"]`; `combat.c` `ON_FREEZE` |
| Wave gates: any soul, either side, not the power bombs' blast, no weapon through; the logic's twelve | `src/soma/combat.c` comment above `ON_WAVE` and the gate switch branch (`SOMA_MUT_PB_GATE`); `tools/soma_logic.py` `WAVE`, `WAVE_BUILT` |
| Buer: bomb blocks, DOWN and R hop | `GATE_SOULS["bomb"]`; `m15-playtest-station.md` 1 (check `soma-own-moves`: "DOWN, R with Buer one hop") |
| Slide only with Skeleton Blaze; DOWN+A in the air before a one-block opening | `m15-playtest-station.md` 1; `src/soma/soma.c` `air_opening` and the DOWN+A branch (`m8-soma-engine-r6.md` 10) |
| Black Panther: Speed Booster blocks beside him; kills only Rippers | `GATE_SOULS["speed"]`; `combat.c` comment above `screw_touch` |
| Hippogryph: a Speed Booster block from below | `GATE_SOULS["speed_below"]` |
| Mandragora, Bomber Armor: the station's own Power Bomb | `tools/soma_logic.py` `GATE_SOULS` comment (lane O's 97931ab) |
| Giant Ghost: kills on touch what the Screw Attack kills, turns shots away once grown, breaks its blocks | `m11-soma-elements.md` 18; `combat.c` `sc_ghost_late` comment (`blues_ghost_repel`) |
| B.O.X., X-B.O.X.: the dive kick first, ten kicks | `capabilities.json` `events` (Kicker Skeleton and Malphas); `m8-soma-bosses.md` 12.3 |
| Killer Mantle: a Powamp at once | `GATE_SOULS["mantle"]` |
| Skula: water, Panther and the Giant Bat under water | `m8-soma-mode.md` 32; `m8-soma-engine-r5.md` 7; `m8-soma-engine-r6.md` 13 |
| Undine: the surface; nothing needs it | `m8-soma-mode.md` 32; not in `capabilities.json` |
| The castle table | `tools/samus_random.py` `EQUIV` (Fuse's codes), which `make_caps.py` reads |
| Freezing in the castle; bosses do not freeze | `m7-samus-freeze.md` (`src/samus/freeze.c`; check `samus-freeze-mars-demo`) |
| The seven bosses and every contact of hers; the four that take it | `m15-playtest-castle.md` 3, 3.1 (`src/samus/weapons.c` `BOSS_ID0` 0x6A-0x70; check `samus-screw-bosses`) |
| Stairs, area doors, the spark at a slope | `00-lead-directives.md` 2026-11-12 (stairs); `m7-sixth-report.md` 32, 33 (check `samus-door-boost-mars-demo`) |
| Running on water | `m7-sixth-report.md` 26 |
| The waterfall | `m7-sixth-report.md` 25 (check `samus-waterfall-mars-demo`) |
| No levels; her kills give Soma experience | `00-lead-directives.md` "No levels for Samus" and 2026-11-22 (experience) |
| SOUL SET for Graham | `m3-heroes.md` 1 (the pages act on Soma's data); `m14-goal-castle.md` 2 (INFERRED: her menu was not driven) |
| Swapping and its refusals | `m15-swap-anywhere.md` (the menus, section 5) |
| One item pool; shared keycards, Metroids, books | `m14-seedspec.md` 10 (answers 3, 8); `test_foreign_items_go_to_their_owner` |
| Drops | `m14-drops.md` (the lead's decisions, drops by kind) |
| Compass | `m15-compass.md`; `gen/settings.py` |
| The goal | `m14-randomizer.md` 6; `m14-goal-castle.md` 1; `m14-goal-station.md` 6 (checks `goal-gomode`, `goal-graham`) |
| The SO-X | `m14-sox.md` 1; `00-lead-directives.md` 2026-11-22 (the seven answers) |
| The finale's rules; the point of no return | `00-lead-directives.md` 2026-11-21 (no saving) and 2026-11-22 (no swap); `m14-goal-station.md` (`goal-mimic`, `goal-flight`); `test_point_of_no_return` |
| One-block passages | `tools/world_links.py` `GROUPS["passage"]` (in preset `all` only); `m14-crossings.md` 8.8 (check `x-passage-stuck`) |
| Crossings both ways | `m14-crossings.md` 8 (lane X2: every crossing two-way) |

`make test-unit` at this head (VERIFIED, run): 433 tests, one expected failure, one skipped, one failure, `test_mars_seed`'s
pin test, from this worktree's `.tools/mars-pydeps` link (section 8); with the link removed `test_mars_seed` passes (22 of 22).
`test_exists_and_is_linked` and `test_station_table_is_the_logics` (`tools/tests/test_web.py` `HeroesPage`); mutations
(VERIFIED, run in memory): a soul added to the Missiles cell, Shadow Knight dropped from the Super Missiles cell, the
link dropped from "How to play": each fails. At 375 px wide the page has no horizontal scroll (VERIFIED, the pane).

### 11.2 Where the lead's list and the build differ (not put on the page as the lead wrote them)

1. **"All red souls break missile blocks."** In play every red soul whose hit meets the block breaks it, except
   Mandragora and Bomber Armor (they reveal it, the lead's rule of 2026-11-23), and Killer Doll, Nemesis, Kyoma Demon
   and Chronomage, which have no hit at all. The logic counts only Bat, Tiny Devil, Disc Armor, Slime and Giant
   Skeleton.
2. **"Any red soul that phases through walls can serve as Wave Beam."** In play any soul of his (blue and yellow too)
   hits a wave gate's switch from either side, except the power bombs' blast. The logic's Wave Beam is the lead's own
   list of twelve (2026-11-19), one of them blue (Creaking Skull).
3. **"High strength red souls break Super Missile Gerons."** The seventeen red souls of `SUPER_SOULS` and the blue
   Shadow Knight; the logic also lets Mandragora, Bomber Armor and the Giant Ghost kill those Gerons (Fusion's Power
   Bomb and Screw Attack do).
4. **"Slide allows Morph Ball checks", "press A in front of one tile gaps".** The slide needs Skeleton Blaze (or the
   Giant Bat's form, for the logic's Morph Ball); the air slide is DOWN+A, not A, and only before a one-tile-tall
   opening right ahead at his height.
5. **"The Logic will always give the player Dive Kick before BOX or XBOX."** The logic asks for Kicker Skeleton and
   Malphas together (the kick needs his double jump).
6. **"Giant Ghost grants the same invulnerability as Screw Attack."** Built: it kills on touch what her Screw Attack
   kills and, once grown, turns shots away; nothing found that makes him immune to what the ghost cannot kill. The page
   says what is built.
7. **"Screw Attack does not do damage to Headhunter, Death, Legion, Balore, Graham, Julius, or Chaos."** The same seven
   (Aria's ids 0x6A-0x70), and wider than the line: they are also immune to her Speed Booster, shinespark and charged
   spin, and their touch hurts her while she screws (the lead's answer 8 of 2026-11-22).
8. **"Stairs and ledges have been modified to maintain the boost."** Found for stairs (her feet follow Aria's floor; a
   stair is no wall to her) and the area doors (a run and a stored spark wait through them); nothing found for ledges,
   so the page does not mention ledges.
9. **The charged swing works on the station only** (its box says so): the lead's line does not say where it works.

### 11.3 Questions for the lead

6. **The differences of 11.2:** is each the game as you want it, or should the build change? **Recommendation:** keep
   the build (each is a decision of yours or a measured rule) and keep the page saying what is built.
7. **Samus's SOUL SET for Graham** is inferred from the design, not driven by a check. **Recommendation:** a check
   that equips the three souls through her menu (W3).

### 11.4 The lead's notes on the page (2026-11-23, `00-lead-directives.md` 51266aa and 714599e)

- **Accordions.** Every settings group but the preset is a `<details>` accordion (`app.js` `syncGroups`), closed by
  default and opened where a value in it (or in its "More options") differs from the preset last chosen; choosing a
  preset or loading a code closes the rest; a group the player opened stays open. VERIFIED (run, the stub): all closed
  at start and after Mixed and Standard; three Metroids opens "Goal and items" alone; a code with preset `all` and the
  compass off opens Crossings (and its More options) and Display.
- **What a seed may require, what merely works** (heroes.html). Missile blocks: the 44 red souls beyond the logic's
  five that break one in play (`tools/soma_logic.py` `HIT_SOULS` less `POWER_BOMB_SOULS` and `MISSILE_SOULS`; Skeleton
  among them; test `test_missile_blocks_in_play`). Ice: Milican's Sword's stone freezes too (`src/soma/soma.c`, the
  petrify element; the logic leaves it out, `GATE_SOULS["freeze"]` comment; test `test_freeze_in_play`). Wave gates:
  any soul attack in play, the twelve in the logic. Hippogryph's strike from below and Killer Mantle's kills are not in
  the combined logic's table (`capabilities.json`), so they are marked as working, never required. Super Missiles:
  play and the logic agree (`SUPER_SOULS`).
- **Catoblepas in mid-air** (`m8-soma-engine-r5.md` 8, check `soma-stone` step `air`). **The air slide stands in for
  the mid-air morph** (the slide line).
- **Killer Mantle's list:** Gold Space Pirates, Kagos, Rippers, Namihe, Fune, Gerubus, Powamps, the primary sprites
  only (`src/soma/sight.c` `MANTLE_IDS` and its comment; test `test_killer_mantle_list`).
- **Galamoth and the Gravity Suit.** As built (`src/soma/life.c`, the hazard rates; `m8-soma-mode.md` 33): on the
  station, Soma with Galamoth switched on takes no heat or cold damage and less lava and acid damage (Fusion's Varia
  rates); with Galamoth and Skula, no lava damage and a quarter of the acid's (Fusion's Gravity rates); Skula alone
  protects from nothing. This is on the page. **Not as the lead wrote it:** "Galamoth grants temperature resistance in
  the castle": the protection is on the station, for Soma; nothing in `src/samus/` handles heat, lava or acid in the
  castle (searched), and in the castle Galamoth's gate is time-stopping, which Samus meets with the Ice Beam. Left off
  the page.
- **No mimic, no SO-X** on the site (index, heroes, about, the schema's swap help): the fight is the SA-X; the rules are
  worded "from the SA-X's defeat" and "Soma after the SA-X". Test `test_no_mimic_on_the_site`.
- **The starting hero** (the lead, 714599e: the game keeps its choice at New; the page gives none): the schema's
  `starts` field is `hidden`, the page skips hidden fields and keeps the default (both heroes); "How to play" still
  says New lets you pick Samus or Soma. Test `test_starting_heroes_hidden`. The "Display" group has room for the
  coming recolour option.
- `make test-unit` (VERIFIED, run at this head): 438 tests OK, one skipped, one expected failure.

### 11.5 The credits section (the lead, 2026-11-23, bc5a4dd)

"Add a credits section on the bottom for MARS/Randovania, Fusecv, JonataGuitar, and a disclaimer that this project was
made with coding assistance from Claude Opus 5.5, but is heavily human tested." Built: a short "Credits" section at the
end of `index.html` and of `heroes.html`, above the footer: the MARS Team (the base patch and per-seed patcher, its art
CC-BY-SA-4.0), Randovania (the Fusion logic), fusecv (Aria of Sorrow Randomizer 2's logic and the relink list),
JonataGuitar ("Symphony of the Colors" v1.0, the castle's palette option, lane P's), each linked to its entry on
`about.html` (`#credit-mars`, `#credit-randovania`, `#credit-fusecv`, `#credit-jonataguitar`); "Made with coding
assistance from Claude Opus 5.5, and heavily tested by people."; and "Not affiliated with Nintendo, Konami or the MARS
Team", linked to the full credits. `about.html` gains JonataGuitar's entry (shared with JonataGuitar's permission, as
the lead relayed it; not relicensed) and the same line on Claude Opus 5.5. Test `CreditsSection.test_section_and_names`.

### 11.6 "Read before playing" (the lead, 2026-11-23)

"make the "The two heroes" link say "Read before playing" and make it bigger and more prominent". Built: a call-out
(`.callout`, the accent colour, 1.35 rem bold, full width) at the top of the page, under the title and above step 1,
reading "Read before playing" with a one-line description, linking to `heroes.html`; the links in "How to play" and the
footer say "Read before playing" too. `heroes.html` keeps its title, "The two heroes". VERIFIED (run, the pane at 375 x
812): no horizontal scroll; dark mode dark text on the amber accent, light mode white on the darker accent. Test
`HeroesPage.test_exists_and_is_linked` (the call-out before step 1, its wording, the How to play link).

### 11.7 Three wording changes (the lead, 2026-11-23, b808056)

- The note that Soma cannot use his red, blue and yellow souls after the SA-X is gone from `heroes.html` ("it will be
  obvious, and this spoils the surprise"); the plain rules stay (no swap from the SA-X's defeat until the Omega, no
  save from the destruct sequence until the Omega). `test_no_mimic_on_the_site` refuses the note's words on the site.
- The credit line on `index.html`, `heroes.html` and `about.html`: "Made with coding assistance from Claude Opus 5.5,
  and human tested." (`CreditsSection`).
- Hippogryph: "A seed may require it: a Speed Booster block struck from straight below needs Hippogryph's jump" (the
  lead's rule; lane D adds it to the logic). The station table has no row for it yet; when lane D's
  `capabilities.json` gains one, a `data-logic` row added to the table is checked by `test_station_table_is_the_logics`.

## 12. Offline use (`web/sw.js`, 2026-11-23)

The lead started the rest of R3 ("ideally, but not a huge priority"). `web/sw.js`, a service worker registered by
`app.js` (`navigator.serviceWorker.register("sw.js")`, one line, so lane W2's release build merges easily):

- **Install:** reads `py/pack.json` (no-store) and opens the cache `aof:<scope>:<dataVersion>`; puts in it the page
  (`index.html`, `app.js`, `style.css`, `site.js`, `about.html`, `heroes.html`, `LICENSE.txt`, the title art), the
  builder (`worker/rando-worker.js`), the pack (`py/pack.json`, the zip `pack.zip.path` names), Pyodide's core files and
  the wheel of each package `pack.pyodide.packages` names (its file name from `pyodide-lock.json`). Missing files are
  skipped, so the development tree (no pack) installs too, as version `dev`.
- **Activate:** removes the older caches of its own scope only (another release's folder on the same host keeps its
  own), then takes control of the open page.
- **Fetch:** same-origin GETs in its scope. A release's files never change, so they are served from the cache first
  and fetched (and kept) when missing; with version `dev` the network comes first and the cache only stands in when it
  fails, so editing `web/` is never hidden by a stale copy.
- **Never a ROM:** the page reads the player's files and never fetches a ROM; the worker also lets any request for a
  `.gba`, `.agb`, `.bin` or `.sav` path pass uncached. Remembered ROMs stay in IndexedDB, only when ticked.

**Tested** (VERIFIED, run 2026-11-23 at this lane's head merged with m1 24f22e1; `make web-pack`: data version
d0d23c097562b4ce, the pack's self-test seed 1 fcbf7cae):

- **The desktop app's browser pane cannot run it:** registering failed there ("An unknown error occurred when fetching
  the script"; the server never saw the request), so the pane gives no service workers.
- **Headless Firefox** (this machine's `/usr/bin/firefox`, a scratch profile, driven over WebDriver BiDi by a scratch
  Node script with diamondsoul's Node): the packed site served by `tools/web_serve.py --dir build/web/site` on
  localhost. First load: the builder ready, the page controlled, one cache `aof:http://localhost:8731/:d0d23c097562b4ce`
  holding 19 files (the page's 9, the builder, `pack.json` and the zip, Pyodide's 6 core files and the
  typing-extensions wheel). Then the site's server stopped (`curl` to it failing) and **Firefox restarted** on the same
  profile: the page loaded from the cache, the builder was ready in 4.5 s, the two ROMs (fed from a scratch harness on
  another local port, so outside the worker's scope) were named "the clean dump", and **seed 1 built offline in
  22.6 s: AOF1-6GGLNtSprtVRSjFIMVKKBQA, SHA-1 fcbf7cae**, the pack's self-test (the command line's patch path) byte for
  byte; no cache held a ROM.
- Not tested: a new release replacing the cache (a second data version), Chromium (the pane refuses), a phone.

Test `OfflineUse.test_registered_versioned_no_roms` (the registration, the versioned and scoped cache, the ROM
pass-through, the pre-cached files).

### 11.8 Switching Samus's abilities off in the castle (the lead, 2026-11-24)

"Include info in the "please read" about how to switch off Samus's abilities in the castle." As built (VERIFIED by
reading `src/samus/life.c`, the kit page, no build guard; `m4-samus-life.md`, measured there): in the castle START opens
Aria's status page, where her twelve abilities stand in place of Soma's stats (CHG WID PLA WAV, ICE SUP IMS DIF, VAR
GRA, SPJ SCR; dashes when off); LEFT and RIGHT move a marker, SELECT switches the marked one, only an ability she owns
(`KIT_OWNED`); her record carries the choice across a crossing. On `heroes.html` under "Samus in the castle". "Hold L
and R to swap" waits for lane SW's feature in m1.

### 12.1 The links under Cloudflare Pages (2026-11-24; the lead: "None of the links on the site seem to work anymore")

**Cause** (the coordinating session's hypothesis, confirmed in part): Cloudflare Pages answers `x.html` with a 308 to
`x` (its "pretty URLs") and `index.html` with one to `./`. Version 1 of `sw.js` filled its cache with `cache.add`,
which follows those redirects and keeps the response marked "redirected", and it answered every request of a release,
pages included, from the cache first. Chromium refuses a redirected response as the answer to a navigation (a network
error), so every link to `heroes.html`, `about.html` or `index.html` failed. Firefox lets such a response pass (its
document takes the final address), which is why the local runs passed. VERIFIED (run, headless Firefox 160 on release
7139 at 5c0788c, under a Pages-like server): with version 1's two rules put back (`WEB_FIREFOX_MUTATE=sw-v1`) the cache
held six redirected responses (`/r/heroes.html`, `/r/index.html`, `/r/heroes`, `/r/`, `/r/about.html`, `/r/about`);
the links themselves still worked in Firefox. NOT run: Chromium (none on this machine; the desktop app's browser pane
refuses service workers), so the failure itself was not seen here.

**Fix** (`sw.js` version 2):
- a page (a navigation) goes to the network first, its redirects followed by the browser; the cache answers only when
  the network fails, trying the page's other address too (`x.html` / `x`, `dir/` / `dir/index.html`), then
  `index.html`;
- nothing marked redirected is stored or served: it is copied into a fresh `Response` first (`plain`), kept under the
  address asked for and under the final one;
- the cache name carries the worker's version (`aof:<scope>:v2:<dataVersion>`), so activating version 2 deletes
  version 1's cache of the same scope; `skipWaiting` and `clients.claim` as before.

**Check** (`make web-firefox`, `tools/web_firefox.py` `links_check`, also `--links-only`): the release served under
`/r/` by a server that answers as Pages does (`/x.html` a 308 to `/x`, `/x` from `x.html`, `/dir/` from
`dir/index.html`), headless Firefox, the service worker installed and in control; then no cached response may be
redirected, and in a frame: `/r/index.html`, Read before playing, Back to the randomizer, the MARS Team's credit
anchor, Back, Licence and credits, `source.zip` (a zip, 8 MB), the licence's text, and `/r/heroes` typed. VERIFIED: 10
of 10 steps pass; the breakage `sw-v1` fails it (the six redirected responses). The whole `make web-firefox` passes
(seed 1 ab37e455, the command line's).

**What the lead does after uploading the fixed release:**
- **A new release folder** (another data version) gets a fresh service worker: nothing to do.
- **The same folder (7139 or 49a8) uploaded again:** open the folder's own address (`.../7139/`, not
  `.../7139/index.html`), wait a few seconds, reload once. The browser checks `sw.js` on every visit, installs version
  2, which takes over at once and deletes version 1's cache.
- **If a link still fails:** clear the site's data once (Chrome: the icon left of the address, Site settings, Delete
  data; or DevTools, Application, Clear site data), then reload. An older folder that is not uploaded again keeps its
  version 1 worker until its data is cleared.

**Where the error page comes from** (the coordinating session's question: "which URL the error page is at, and
whether the SW or the server produces it"). The Pages-like server now records every answer (`links.json` `served`) and
the check fails on any 4xx or 5xx for the site's own addresses. VERIFIED (run, both the fixed worker and the breakage):
it answered only 200s and 308s under `/r/`: each `x.html` a 308, each pretty address (`/r/heroes`, `/r/about`, `/r/`)
a 200; no 404 at a pretty URL. So under Pages' rules the server makes no error page for any of the site's links, and
the error page the lead sees is the browser's: with version 1, Chromium refuses the cached redirected response that
answers the click, at the clicked address (`.../7139/heroes.html`, `.../7139/about.html`, `.../7139/index.html`).
INFERRED (Chromium not run here). Not checked: real Cloudflare Pages itself (for example an address without the
folder's trailing slash).

`make test-unit` (VERIFIED, run at this head): 457 tests, one failure, `test_mars_seed`'s pin test, from this
worktree's `.tools/mars-pydeps` link for `make web-release`; the link removed, `test_mars_seed` passes.

## 13. How to play: the compass, travelling, the warps (the lead, 2026-11-26)

"Add info about the compass to the how to play section"; "Add info about how to go between the station and the castle
with mina and the ship"; "also the new warps once built" (the coordinating session's reading of the same day).
`index.html` How to play gains three parts (`id` `how-compass`, `how-travel`, `how-warp`; test `HowToPlay`):

- **The compass:** the number beside the hero's HP in either world (`m15-compass.md` 1, 4); per area, a castle area or
  a station sector, the Underground Cemetery its own (`m15-compass.md` 2.3); it counts the places still holding a
  progression item or a soul in a canister, by what each holds in this seed. **The rule is lane D's of batch 14** (the
  lead: "Ensure that the compass only goes down when progression items or soul canisters are picked up"): written as
  the lead decided it, to be checked against D's result before release.
- **Travelling** (VERIFIED by reading): the ship in the docking bay refills and asks "Save, or swap characters?" with
  Save, Swap and To castle, To castle flying to the castle's start; with the swap rule "never", "Save, or go to the
  castle?" (`m14-swap.md` 10.2, check `ship-prompt`); Mina's or Arikado's "Return to the station?" at the end of their
  talk in the castle's start, for either hero, Yes to the docking bay under the ship (`m7-samus-mode.md` 8,
  `m8-soma-mode.md` section 1, `m14-goal-station.md` 6, check `goal-way-back`); neither offered from the destruct
  sequence (`goal-way-back` X, `ship-prompt` D). The doors between the worlds lead back the same way (`m14-crossings.md` 8).
- **The warps: lane SW's work of batch 14, as the lead decided** (the directive's Readings, confirmed by the lead
  through the coordinating session, 2026-11-26): the castle's warp to start is a pause-menu entry beside SWAP, for
  either hero, going to the castle's first room; Soma's warp to start on the station goes where Samus's goes, without
  swapping; Samus's own is the L prompt "Warp, or swap characters?" (`m15-swap-anywhere.md`). Not yet seen built here:
  the coordinating session checks the text against SW's result before the release.

**A warp loses what was not saved** (the lead, 2026-11-26, relayed: "Warp to start loses anything not done since the
last save"): the warp part now says that each of the three warps goes back to the last save as a death does, sets the
hero down at the start of the world warped from (the castle's first room, or the station's start), saves nothing, and
keeps the hero. Written as the lead decided it; not yet seen built here (lane SW's).

Checks at 0e4ed7f (VERIFIED, run 2026-11-26): `make test-unit` 460 OK (one skipped, one expected failure); `make web-equal`
PASS; `make web-firefox` PASS (the links under a Pages-like server, 10 of 10; seed 1 ab37e455, the command line's).
