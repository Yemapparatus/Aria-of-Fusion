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
| `web/site.js` | The site's own facts, filled in by the lead or the release (W4): the source's address, the release's name, the address of the release that made a given data version |
| `web/dev/stub-worker.js` | The stand-in builder: answers every message with fixed data (a 32 MiB image of zeros); `index.html?worker=stub`. Not for a release |
| `web/art` -> `../art`, `web/LICENSE.txt` -> `../LICENSE` | Symbolic links, so the lead's picture and the licence text have one copy. A release must copy what they point to (`cp -rL`; W4) |
| `tools/rando/schema.py`, `python3 -m tools.rando schema` | The settings schema (section 3) |
| `tools/web_serve.py`, `make web-serve` | The local preview (section 6) |
| `tools/tests/test_web.py` | 11 unit tests (section 8) |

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
  `min_count`), `objects` (how an object setting is written), `presets`, `code_prefix`, `max_seed`.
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

GPL-3.0-or-later with the licence's full text (`LICENSE.txt`) and the source's address (`site.js` `source`, a
placeholder the lead fills in); then the credits from `THIRD-PARTY.md` for what the page carries: **fusecv** (the
relink list and the Aria logic, "full permission", not relicensed), **the MARS Team** (the base patch, the per-seed
patcher and its data under GPL-3.0; its item and door graphics CC-BY-SA-4.0 with the change the castle's renderings
make stated), **Randovania contributors** (the Fusion logic database, GPL-3.0), **Pyodide 0.27.8** (MPL-2.0, with
CPython under the PSF licence), and the two packages lane W2's pack ships for MARS's patcher, **typing-extensions
4.11.0** (PSF-2.0) and **frozendict 2.5.1** (LGPL-3.0-only, its source and licence text carried unchanged),
**LagoLunatic** (DSVEdit's enemy names, MIT), the lead's title picture; and the sources learned from. Last, that the project is not affiliated with Nintendo, Konami or the MARS Team, that the page carries no part of
either game, and that the ROMs are not sent anywhere. `test_credits_on_the_page` checks the names the lead asked for.
`THIRD-PARTY.md` lists all three (VERIFIED, read at 6170fb3: Pyodide and typing-extensions in W2's row, frozendict
in the row of MARS's patcher's packages, with the pack noted). Any package a later pack adds is credited here too.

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
- **Works offline once loaded** (`m14-web.md` W1's row): no service worker yet. It needs the release's whole file list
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
