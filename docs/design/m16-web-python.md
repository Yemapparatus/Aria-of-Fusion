# M16: Python in the browser (round R3, lane W2, 2026-11-23)

Package W2 of `m14-web.md` (sections 3 and 4) and the first part of W3 (1): Pyodide in a web worker, our Python and
its data packed for it, the ROMs in and the image out, and the first byte-for-byte comparison with the command line,
headless under Node. The page itself is lane W1's (`m16-web-page.md`); the interface between the two is the
coordinating session's R3 notes, implemented as section 2 says. Downloads were approved by the lead ("Pyodide:
approved", 2026-11-21; R3 started 2026-11-23, `00-lead-directives.md`).

## 1. What is built

| File | What |
|---|---|
| `web/worker/rando-worker.js` | The web worker (section 2). Plain JavaScript; loads Pyodide and our pack from the page's own address |
| `web/py/aof_web.py` | Its Python side: `init`, `schema`, `decode`, `build`, each answering JSON text. A build does what `python3 -m tools.rando patch` does, in the same order with the same modules: `core.generate`, then `compose.patch_seed()` |
| `third_party/pyodide/manifest.json` | The Pyodide pin: one version, every file by size and SHA-256 (section 3) |
| `tools/web_pyodide.py`, `make web-pyodide` | Fetches exactly the pinned files into `build/web-pyodide/0.27.8/` and checks each |
| `tools/web_pack.py`, `make web-pack` | The site: `build/web/site/` = `web/` + `pyodide/` + `py/aof-py.zip` + `py/pack.json`; scanned against both ROMs and run once on its own (section 4) |
| `tools/web_equal.py`, `tools/web_equal_node.js`, `make web-equal` | The equality check under Node (section 5) |
| `tools/mars_vendor.py`, `third_party/mars/` | MARS's patcher and base patch for the page (section 9) |
| `tools/web_release.py`, `make web-release`; `tools/web_firefox.py`, `make web-firefox` | The release build (section 9) and the check in Firefox (section 8) |
| `tools/tests/test_web_python.py` | 11 unit tests, no ROMs: the pack's scan gives romscan's answer, the zip is the same bytes for the same files, the pack's data version is the repository's, the pin, and `aof_web`'s answers and errors on this Python |

`make web-pack` needs `make rando-bundle` first (the code bundle); `make web-equal` runs `web-pack` first. With the
site packed, W1's preview serves the whole page with the real worker: `python3 tools/web_serve.py --dir build/web/site`
(not tried in a browser, section 7).

## 2. The worker interface as built

R3's notes, and these details (W1's notes of 2026-11-23 taken in):

- `init` answers `{type: "ready", dataVersion, dataTag, generator, pyodide, seconds, wasmMemory}`. `dataVersion` is
  the generator's 16 hex digits, `dataTag` its first four (what a seed code carries).
- `schema` answers `tools/rando/schema.py` `settings_schema()` (W1's).
- `decode`: a code of this data version answers `{type: "decoded", settings, seed, dataVersion, dataTag}` with
  `dataVersion` this data version in full, so the page compares it with `ready`'s; a code of another data version is
  `{type: "error", kind: "version", version, dataVersion, text}`, both naming the code's four hex digits (a code carries
  no more). A mistyped code is `kind: "code"`.
- `build` answers `{type: "done", image, spoiler, code, seed, sha1, filename, stats: {seconds, wasmMemory, report}}`.
  `seed` may be a number or, above 2^53, its digits as text (both ways; `aof_web` takes either). Without a seed and
  without a code a seed is drawn from 0 to 2^32 - 1 (W1's page always sends one).
- `progress` messages: `stage` is `load`, `check`, `generate`, `patch` or `done`; `fraction` is of the whole init or
  build. The patch path's steps are reported by wrapping its functions for the build's duration (`aof_web._Stages`:
  the calls and their order unchanged; the equality check proves the bytes are).
- Errors: `kind` `rom` (the ROM checks of `make.check_rom`, against the bundle's `layout.json` hashes, run before
  anything else), `code` (a code or settings that do not read), `version`, `internal` (anything else, with the last
  line of Python's message). Messages are handled one at a time; any message starts the init if it has not run, and a
  failed init can be tried again.
- The worker checks the zip against `pack.json`'s SHA-256 (Web Crypto) and the data version against the pack's, so a
  page whose files come from two releases says so instead of building.

**ROM bytes in and the image out (item 3).** The page transfers both ROM ArrayBuffers (the check sees them detached
in the sender after posting: VERIFIED, `transferred_in` in `summary.json`). Python takes one copy of each into its
memory (`JsProxy.to_bytes()`; the patcher needs `bytes` there). The image, a `bytearray` in Python's memory, is copied
once into an ArrayBuffer of its own (`getBuffer("u8")`, `data.slice()`, released at once) and that is transferred to
the page. So each ROM and the image are copied once, the least the WebAssembly memory allows (INFERRED: the page's
buffers cannot be Python's memory, and Python cannot work on memory outside its own).

## 3. Pyodide

- **Version 0.27.8**, Python **3.12.7** (VERIFIED, `pyodide-lock.json` and `sys.version` in the worker). Chosen for
  the command line's Python, 3.12 (the lead's laptop runs 3.12.3): the same minor version on both sides of the
  comparison. Newer lines exist (0.29.5 with Python 3.13; 314.0.8 with Python 3.14, published 2026-11-13, under two
  weeks old). **Reading:** move the page to a newer Pyodide together with the command line's Python, and re-run
  `make web-equal` when doing so.
- **What is fetched** (VERIFIED, run): npm's package of the release, `pyodide-0.27.8.tgz`, 5,898,782 bytes (its
  SHA-512 equals the registry's published integrity, its SHA-1 the registry's shasum); from it the core the page
  serves: `pyodide.js`, `pyodide.asm.js`, `pyodide.asm.wasm` (10,105,545 bytes), `python_stdlib.zip` (2,360,738),
  `pyodide-lock.json`, `package.json`; and one package of the release, `typing_extensions-4.11.0-py3-none-any.whl`,
  from Pyodide's release host, its SHA-256 the lock file's. 13.9 MB served in all. The same files run the page and the
  Node check: there is no separate Node download.
- **What our path needs of it:** the core and typing-extensions only (MARS's patcher imports it for annotations).
  Pyodide's packages jsonschema, referencing and rpds-py are not fetched and not needed (section 6).
- MPL-2.0; recorded in `THIRD-PARTY.md`. W1's credits page names Pyodide (VERIFIED, `web/about.html`). It does not
  yet name the two small packages the page also ships: **frozendict** 2.5.1 (LGPL-3.0-only, Marco Sulla; MARS's
  patcher imports it) and **typing-extensions** 4.11.0 (PSF-2.0); a note for W1.

## 4. The pack (item 2)

`build/web/site/py/aof-py.zip`, 1,054,094 bytes, 150 files, unpacked by the worker at `/aof` in the repository's own
layout, so every module finds its files as on the command line and the generator's data version is computed from the
same bytes (VERIFIED: the self-test's and the worker's data version `2e13375b40925b09` equal `load_dir()`'s):

| In the zip | From |
|---|---|
| `tools/rando/` (46 files: every `.py` and `.json`) | the repository. All of `gen/` and `logic/` must be there byte for byte: the data version hashes every `.py` file directly in them |
| `tools/` `aria_doors`, `bps`, `crossings`, `layout`, `projconfig`, `reloc_aria`, `samus_pickups`, `soma_pickups`, `verify_roms`, `world_links` | the repository: what the patch path and the generator import (VERIFIED by a trace of the command line, and by the self-test below) |
| `crossings/fusion.json`, `crossings/aria.json`, `third_party/` (the two logic graphs, fusecv's relink list, their README files) | the repository (the generator's `data.py` `FILES`; the relocation) |
| `web/py/aof_web.py` | the repository |
| `site-packages/mars_patcher/` (76 files: its `.py` and `.json`; not its pictures, palettes or binaries, which our path does not read) and its licence | `third_party/mars/` since W4 (before, the clone named by `MARS_PATCHER`; `mars-patcher-py` @ 3a250c8) |
| `site-packages/frozendict/` (its `.py`) and its licence | `.tools/mars-pydeps/` (frozendict 2.5.1, pure Python) |
| `release/bundle.json` | `make rando-bundle` (SHA-256 recorded in `pack.json`) |
| `release/m4rs.bps` | `third_party/mars/m4rs.bps` since W4, refused unless its SHA-1 is the bundle's |

The zip is the same bytes for the same files (sorted, one date, one mode). `pack.json` holds each file's SHA-256.

**No ROM bytes** (VERIFIED, run): web/'s files (W1's page, its art and licence), every file in the zip, the zip, the
bundle's binaries and Pyodide's files, 297 blobs and 19.4 MB, scanned against both vanilla ROMs by romscan's rules
(32-byte windows at a 32-byte step found anywhere in the ROM; one-value windows skipped; the lead's two exemptions of
2026-11-22: the bundle's `SIN` table by name, windows made only of RAM, I/O and video addresses) in one pass over each
ROM (`web_pack.scan`, tested to give `romscan.scan`'s answer), about 4-7 s:

- **Ours: nothing.** One address-only window is listed (the Fusion unit's `fusion_arrive` pool, the bundle's own
  record).
- **Pyodide's `pyodide.asm.wasm`: 1,484 windows (301 distinct) occur in a ROM** (1,160 in Aria, 324 in Fusion), and
  155 more are address-only. By kind: 251 hold three byte values or fewer (zeros with a flag byte, `00 10` repeated),
  42 are counting sequences of bytes, half-words or words (identity and index tables), and 8 others, read one by one:
  powers of two as words, powers of ten as doubles (1000.0, 10000.0, ...), and one mostly zero. Generic tables a C
  library carries, not the games' data (INFERRED from their content). The pack reports them in `pack.json`
  (`scan.pyodide_windows`) and does not stop on them: question 1.

**Mutation** (VERIFIED, run): `AOF_WEB_PACK_MUTATE=plant` (32 bytes of the Aria ROM appended at a 32-byte step to a
packed data file) stops the pack: "ROM bytes in what the page would ship: ... tools/rando/gen/data/patcher.json (aria
at 0x460)".

**Self-test** (VERIFIED, run): the staged pack builds seed 1 in `python3 -I -S` with only the pack, the standard
library and Pyodide's typing-extensions wheel on its path: SHA-1 `5cf55388`, the command line's, 98 packed modules
used, nothing imported from outside. A module missing from `TOOLS` stops the pack here.

## 5. The first equality check (W3 (1), early)

`make web-equal` (`tools/web_equal.py`): for seeds 1, 2 and 3, the command line (`python3 -m tools.rando patch --seed
N`, a child process) and the worker, run unchanged in a Node worker thread with the few browser things Node lacks
(`self`, `self.location`, `postMessage`, `importScripts`, `fetch` of the site's own files; `tools/web_equal_node.js`).
The worker builds seeds 1 and 3 from the seed with the default settings, seed 2 from the command line's seed code.
Also checked through the worker: the schema is W1's; seed 1's code decodes; a mistyped code is `code`; a code of
another data version is `version`, naming it; a 16-byte "ROM" is `rom`.

VERIFIED (run at this lane's head, the merged tree with W1's f33ecf4; data version `2e13375b40925b09`):

| Seed | SHA-1 (both) | Seed code | Command line | Worker |
|---|---|---|---|---|
| 1 | `5cf55388248915fafbb138e1ecb52e114e9aebd2` | `AOF1-4K2LNtSprtVRMko1NFaKBQA` | 4.3 s, peak 154 MiB | 10.7 s |
| 2 (from its code) | `1ebb0038e9aadf3b9bcddab31859c6bf0a15a21c` | `AOF1-P3CLNtKprtVRMko1NFaKBQA` | 4.2 s | 10.2 s |
| 3 | `ddaed1c7e8df5f8e957b25274e6f7985cac71e3b` | `AOF1-VeaLNtaprtVRMko1NFaKBQA` | 4.2 s | 10.0 s |

Byte for byte equal, with equal spoilers and file names.

- **Time:** the worker's init (Pyodide, the pack, the imports) 2.1 s; a build 10-11 s, of which placing the items
  6.0-6.4 s, MARS's writes 2.0-2.2 s, the tables 0.1 s, the image 1.6-1.7 s. About 2.4 times the command line. Earlier
  runs, with other lanes busy on the laptop, took 17-19 s a build (worker) and 7-8 s (command line).
- **Memory:** Python's WebAssembly memory 154 MiB after the first build and 185 MiB after the second (it only grows,
  so that is the peak); the Node process 498 MiB at its peak (Node, its engine and Pyodide together). The command line
  peaks at 153-155 MiB. A browser tab should need about the WebAssembly memory plus the page's copies of the ROMs and
  the image, about 250 MiB (INFERRED, not measured in a browser).
- **Mutation** (VERIFIED, run): `--mutate table-byte` changes one byte of `aria_arrivals` (0x097E1114) in the
  worker's image of seed 1: "seed 1: the worker's image differs from the command line's (SHA-1 8cfacf11, 5cf55388;
  first pages 0x097E1000)", exit 1.

## 6. Native extensions on our path (item 5)

None (VERIFIED, run). In the worker after three builds: no module whose file is a native library, no module of
`rpds`, `jsonschema` or `referencing` imported, and Pyodide's loaded packages are typing-extensions alone. The command
line's own trace (`python3 -m tools.rando patch --seed 1` with every import and file open recorded) agrees: outside
CPython's own standard library modules (`_hashlib`, `_json`, `_bz2`, `_lzma`, `_ssl`, the last three only through
`patch_cli.py`'s import of `mars_seed` and its `pydeps`, which the worker does not import: the same trace of
`aof_web` under CPython loads `_hashlib` and `_json` alone), it loads only pure Python.
MARS's patcher is called at `patch_mf()`, below its schema validation, as lane P found (`m14-patcher.md` 5).

## 7. Not done

- **No phone was available.** Memory in a phone-sized window was measured in desktop Firefox only (section 8).
- Only default settings were compared, in Node for seeds 1-3 and in Firefox for seed 1. Other presets and options,
  and more seeds, are left for a fuller W3 (1).
- Offline use after the first load is lane W1's (a service worker).
- The emulator suite was not run on the page's image: its SHA-1 is the command line's (W3 (5): the same SHA-1 is
  enough), and the command line's image of a seed is what `rando-equal` and `rando-boot` check.

## 8. W3: the checks (2026-11-23, after the lead's "the held work started now")

| Check | How | Result |
|---|---|---|
| (1) A real browser | `make web-firefox` (`tools/web_firefox.py`): the release's folder served on 127.0.0.1 with a harness under `/__harness/` that is never part of the site (a page that starts the site's own worker and loads its `site.js`, and two addresses that hand it this machine's ROMs); Firefox 160 (`/usr/bin/firefox`) headless with a fresh profile whose network services are switched off (`user.js`) | VERIFIED, run three times: seed 1 with the default settings built in 12.8 s after a 2.5 s init on the clean release (24.2-24.9 s and 4.7-5.0 s in two earlier runs while the laptop was busy), SHA-1 `fcbf7cae`, the command line's at this head; the ROMs transferred. The coordinating session's run in the desktop app's Chromium pane is `m14-web.md` 7 |
| (2) Memory, phone-sized | The same run with the window at 390 x 844 (`MOZ_HEADLESS_WIDTH`, `_HEIGHT`; Firefox made it 500 x 758, its narrowest); the resident memory of Firefox's processes sampled every 0.25 s | VERIFIED: Python's WebAssembly memory 154 MiB after the build; Firefox's 10 processes at most 1,218-1,282 MiB together, the largest (the page's content process, the worker in it) 524-531 MiB. **No phone was available**, so no phone was measured; a phone's browser needs at least the WebAssembly memory plus the page's copies of the ROMs and the image (INFERRED, about 250 MiB) |
| (3) The release's ROM scan | `make web-release` (section 9): every shipped file, the members of each of our zips (the pack, `source.zip`) unpacked, and the bundle's binaries, against both vanilla ROMs by romscan's rules with the lead's exemptions; our files refused on any window, Pyodide's files (known by the SHA-256s the pin gives) reported only (the lead, 2026-11-23) | VERIFIED: 1,639 blobs, 48.5 MB, about 12 s: no window in our files; Pyodide's wasm reported as in section 4. Mutation `AOF_WEB_RELEASE_MUTATE=plant` (32 of Aria's bytes in `style.css`): "web release refused: ROM bytes in the release: 1 file(s), first style.css (aria at 0x19E0)" |
| (4) An old data version's code | In Firefox, through the release's own worker and `site.js`: a code with data tag `0000` | VERIFIED: a `version` error naming `0000`, and the page's pointer `../0000/`, that release's folder beside this one. Also under Node (`make web-equal`) |
| (5) The page's image passes what the command line's passes | The same SHA-1: `make web-equal` (Node, seeds 1-3) and `make web-firefox` (Firefox, seed 1) | VERIFIED (section 5's table is of 694599f): at data version `d0d23c097562b4ce` seeds 1, 2 (from its code) and 3 gave `fcbf7cae`, `d25a1c6c`, `1825b636` under Node, the command line's, 11.1-11.6 s a build, and seed 1 `fcbf7cae` in Firefox; at `55a9e3cc74197ee9` (the bundle in the version, section 10) `34fab88b`, `cec7237e`, `8cdd1516` under Node, the command line's |

## 9. W4: the release build

`make web-release` (`tools/web_release.py`; it rebuilds the code bundle and packs the site first) writes
`build/web/release/`:

- `<version>/`: the release, where `<version>` is the data tag, the four hex digits a seed code carries, so a code of
  another release names that release's folder and the page points it to `../<tag>/`. It holds the packed site without
  `web/dev/` (W1's stand-in builder), `site.js` filled in (the release's name and commit; `source` the archive beside
  it, which `about.html` links; `releaseAddress`), `source.zip` (`git archive` of the release commit, refused while the
  tree has changes not committed, for the GPL) and `release.json` (commit, data version, bundle SHA-256, seed 1's
  SHA-1 from the pack's self-test, every file's SHA-256, the scan).
- `index.html`: the address without a version, sending the browser on to the newest folder with the seed code kept.
- `aria-of-fusion-web-<version>.zip`: those two, zipped.

**MARS from `third_party/mars/`** (copied on the lead's word of 2026-11-21, `tools/mars_vendor.py`): the patcher's
76 `.py` and `.json` files, its `LICENSE` and `m4rs.bps` 0.14.1, 78 files, 0.8 MB, each scanned against both vanilla
ROMs before it was written (VERIFIED: no window), with their SHA-256s in `MANIFEST.json`, credited in its `README.md`,
`THIRD-PARTY.md` and `about.html`. The pack checks them against the manifest. frozendict still comes from
`.tools/mars-pydeps/` (pinned by `wheels.json`).

**A release already in the folder under the same tag must make the same images:** the build refuses when
`<version>/release.json` names another data version (a tag collision) or another code bundle (question 2).

Measured (VERIFIED, the trial run at 24f22e1 plus this lane's tools, data version `d0d23c097562b4ce`): `d0d2/`, 22
files, 23.2 MB (Pyodide 13.9 MB, `source.zip` 7.7 MB, the pack 1.2 MB); the zip 14.7 MB; largest file
`pyodide.asm.wasm`, 10.1 MB (Cloudflare Pages takes 25 MiB a file and 20,000 files, ASSUMED from its published limits).
The clean run, from commit 26d7699: `d0d2/`, 22 files, 23.6 MB; the zip 15.1 MB; 1,722 blobs scanned, no window in our
files. Rebuilt from commit 21930ee once the data version covered the bundle (section 10): **`55a9/`** (data version
`55a9e3cc74197ee9`), 22 files, 23.6 MB, the zip 15.1 MB, no window in our files; seed 1 is now
`AOF1-t9qLNtSprtVRMjVNtFSKBQA`, SHA-1 `34fab88b`. `d0d2/` was never published and is removed.

**The lead's step:** upload `build/web/release/` to Cloudflare Pages (AriaofFusion.pages.dev): its `index.html` and
every version folder to keep online. Pages publishes one folder whole, so the folders of earlier releases must be
put back beside the new one before each upload (unzip the earlier releases' zips into it).

## 10. Questions for the lead

1. ~~Pyodide's generic tables~~: answered 2026-11-23 (reported, not refused; built in section 8 (3)).
2. ~~The data version and the code bundle~~: decided by the coordinating session, 2026-11-23 ("yes"). **Built**
   (commit 21930ee): `gen/data.py` hashes every `.py` file of `tools/rando/patch`, the `tools/` modules the patch path
   imports (`PATCH_FILES`: `aria_doors`, `bps`, `crossings`, `layout`, `projconfig`, `reloc_aria`, `samus_pickups`,
   `soma_pickups`, `verify_roms`) and the code bundle's SHA-256 (`load_dir(bundle_sha256=...)`; the command line passes
   the bundle it patches with, or the default one if it is built; the page the one it ships; without one, the version
   without it). The page's API is unchanged. Every seed code changed once (seed 1: `AOF1-t9qLNtSprtVRMjVNtFSKBQA`).
   Unit tests `DataVersionTest` (`tests/test_web_python.py`); mutation `AOF_RANDO_MUTATE=bundle_unhashed` fails
   `test_bundle_byte_changes_the_version` (VERIFIED, run). Not covered: MARS's patcher, pinned by commit (3a250c8) and
   copied with a manifest; its base patch is in the bundle's `fusion_base.patch_sha1`, so it is.
3. **CLAUDE.md still says the MARS base patch is "never committed, no byte of it in any committed file"**; since
   this round `third_party/mars/m4rs.bps` is committed (scanned, on the 2026-11-21 directive and the coordinating
   session's brief). The lead or the coordinating session should update that line; lanes may not edit CLAUDE.md.
