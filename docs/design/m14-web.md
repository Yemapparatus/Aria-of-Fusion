# M14: the randomizer's web page, planned (2026-11-21)

The lead: "The final product will be a randomizer webpage that's sharable with the community", then "Yes, plan it"
(`00-lead-directives.md`, 2026-11-21). This plans that page. It lands as its own round (R3) after the patcher (R2,
`m14-randomizer.md` 3), and the patcher is shaped for it in R2 (section 4, package W0).

## 1. What the page does

1. The player opens the page and picks their own dumps of Metroid Fusion (USA) and Aria of Sorrow (USA). The page
   checks each by SHA-1, the same hashes `make verify-roms` checks, and names a wrong file in plain words (another
   region, a modified ROM, a bad dump).
2. The player chooses settings: a preset (the default goal and the default crossings) or the options one by one (the
   crossing options, the swap rule, the Metroid count, the rest of the generator's settings). They enter a seed or
   leave it random.
3. The page builds the image in the browser and offers `Metroidvania - Aria of Fusion Randomizer <seed code>.gba` and
   the spoiler log to download.
4. **A seed code** (settings plus seed plus the data version, a short string) is shown and put in the page's address
   after `#`. Opening that address on another computer, with that person's own ROMs, gives the same image byte for byte.
   That is how the community shares seeds and races them: no image, ROM or patch file changes hands.

The hero is chosen on the image's own new/continue screen as now (the lead, 2026-11-21), not on the page.

## 2. The rules it keeps

- **The ROMs never leave the player's computer.** The page is a static site with no server of ours behind it. The
  files are read in the browser and the image is built there. Nothing the player picks is sent anywhere. The `#` part
  of an address is not sent to the host either, so even the seed code stays in the browser.
- **The page carries no byte of Nintendo's or Konami's.** It ships our own code and data, and the credited outside
  sources the lead has cleared (section 6). A check proves this on every release (W3).
- **The page makes no claim to be Nintendo's, Konami's or the MARS Team's.** It uses the games' names only to say
  which ROMs it needs, uses no logos, and says the project is unaffiliated. A licence page gives the GPL-3.0 text, a
  link to the source, `THIRD-PARTY.md`'s credits and the MARS art's CC-BY-SA-4.0 attribution.
- **Same input, same output.** A seed code names a data version. Each release stays online at its own versioned
  address, so an old seed code keeps building its old image.

## 3. How it is built (the design)

```text
 player's two ROMs ─┐
 settings + seed ───┼─► [web worker: Python in the browser (Pyodide)]
                    │      tools/rando: generator ─► SeedSpec + spoiler
                    │      patcher: the ROMs ─► relocated Aria + the Fusion base ─► our code bundle
                    │               ─► the seed's tables ─► the header ─► image
                    └─► download .gba and spoiler; the seed code in the address
```

- **Python in the browser.** The generator and the patcher are Python. Pyodide runs Python 3 in the browser as
  WebAssembly, in a web worker so the page stays responsive. The same Python files run on the command line and on the
  page, so there is one implementation and the command-line image can be compared with the page's image byte for byte.
  The lanes of R1 were told to keep the generator to the standard library, with no subprocess or native extension
  (2026-11-21).
- **No compiler in the browser.** Our GBA code (the kernel, the hook units, both hero units) is compiled once per
  release, at our build, and shipped as a code bundle with its link addresses. It is our own code, under GPL-3.0.
  Everything that changes per seed is data written into fixed tables (W0).
- **What comes from the player's ROMs** is computed in the browser at patch time, as the build does now:
  - Aria's relocation with fusecv's relink list (`tools/reloc_aria.py`);
  - the Fusion base with MARS's base patch (`tools/bps.py`);
  - every guarded patch, its SHA-1 checked against the player's bytes as now;
  - the graphics our build draws from the games (MARS's item pictures in the castle, the Soma unit's reads, the rest
    in `m3-heroes.md` 6).
- **Size.** The image is 32 MiB. The page holds the two ROMs (8 MiB Aria, 8 MiB Fusion) and the image in memory at
  once (about 48 MiB). INFERRED to be within any current desktop browser; phones to be measured in W3.

## 4. The work

| Package | What | When |
|---|---|---|
| **W0 The patcher, shaped for the page** | (a) **Seed data out of the compiled code.** Today each build writes `crossings_<engine>.s`, `soma_start_aria.s`, `samus_pickups.s` and `soma_pickups.s` and assembles them into the units, and the pickup modes are compile-time defines (`SM_PICKUPS`, `SOMA_PICKUPS`) (VERIFIED, `tools/build_combined.py` lines 324-384 at 53cb484). They become fixed-size tables in a seed region of `layout.json`, which the patcher writes and the code reads, with the modes as bytes in the table. (b) **One code bundle per release:** the units linked once, with their addresses; the patcher places them. (c) **The image assembled in pure Python** without subprocess. Today `units.py` (the compiler), `mars_seed.py` (MARS's patcher run in a child Python), `patchspec.py` and `world_links.py` call subprocess (VERIFIED, imports read 2026-11-21); the patcher's path must not. (d) **MARS's per-seed patcher in the browser:** it is Python (`mars-patcher-py`), but one of its packages, rpds-py, is a Rust extension (VERIFIED, `THIRD-PARTY.md`; whether Pyodide provides it is ASSUMED unknown, to check). If not, the Fusion half's per-seed writes are done by our own patcher from SeedSpec. | R2, part of P (about 1-2 aw more, ASSUMED) |
| **W1 The page** | The static site: the ROM pickers and their checks; presets and the settings (generated from the generator's settings schema, so a new setting needs no page code); the seed field; build progress; the downloads; the seed code in the address; the licence and credits page; works offline once loaded. Plain HTML, CSS and JavaScript, with no framework. | R3 (about 1-1.5 aw, ASSUMED) |
| **W2 Python in the browser** | Pyodide in a web worker; our Python (`tools/rando`, the patcher) and the logic data packed for it; the ROM bytes passed in and the image handed back without copies where possible; errors shown in plain words. | R3 (about 1-1.5 aw, ASSUMED) |
| **W3 Checks** | (1) **The page's image equals the command line's**, byte for byte, for a set of seeds, run headless under Node (diamondsoul's prebuilt Node binary, run in place as CLAUDE.md allows) with Pyodide. Mutation: change one table byte on one side and see it fail. (2) **No ROM bytes in the release**: every file of the page scanned against both ROMs in 32-byte windows (runs of a single byte value exempt). Mutation: plant 32 bytes of a ROM in a bundle file and see it fail. (3) A seed code round-trips; an old version's code is refused with a pointer to that version's address. (4) The built image passes the emulator checks the command-line image passes (`make test` on it). (5) The page measured in a desktop browser and on a phone (memory and time to build). | R3 (about 1 aw, ASSUMED) |
| **W4 Release** | Versioned addresses; Cloudflare Pages (the lead, 2026-11-21); the release build that gathers the code bundle, the logic data and the page; a short "how to play" page. | R3 (about 0.5 aw, ASSUMED) |

R3 in all: about 3.5-4.5 aw (ASSUMED, judgement), plus W0 inside R2.

## 5. Order

1. **R1 (running):** the generator and logic kept pure Python (done by message, 2026-11-21).
2. **R2:** the patcher with W0. Every image is built through the seed tables, including `make samus-mode` and the
   checks' images. The vanilla-based `make demo` image must stay byte-identical, as CLAUDE.md requires, or the
   change is recorded with the lead's OK.
3. **R3:** W1-W4, and the first seeds played from the page.

## 6. The lead's answers and what is still open

Answered (2026-11-21, `00-lead-directives.md`):

- **fusecv's work on the page:** "Fuse gives full permission, and he'll be credited on the public site". The page
  carries the relink list and the randomizer logic, with fusecv credited on the page itself (W1's credits page).
- **Hosting: Cloudflare Pages**, as for the lead's last project. A static site fits it. Its published limit of 25 MiB
  per file is above anything the page carries: Pyodide's largest file is about 10 MB (ASSUMED from Cloudflare's and
  Pyodide's published figures; re-checked at W4). Pyodide's files are hosted with the page, not loaded from a
  third-party server, so each release's address keeps working as it is.
- **Pyodide: approved** ("Sounds good"): its release files, and Node's package of it for the W3 checks, are downloaded
  when R3 starts, pinned and recorded in `THIRD-PARTY.md`.

- **MARS on the page** (the lead: "Why do our rules forbid it if GPL allows it with credit? We should just use it as
  much as we need, with credit of course"): MARS's base patch, its per-seed patcher and its data may be carried by the
  page and copied into the repository as far as needed, under `third_party/mars/`, with the MARS Team credited in
  `THIRD-PARTY.md` and on the page. The rule against it was a cautious choice of the session that built the MARS demo
  on 2026-11-11, not the lead's. Our code is GPL-3.0-or-later and MARS's README says "GPLv3" without "only" or "or
  later"; either way the page as a whole is distributed under GPL-3.0 (INFERRED from the licences' terms). The
  no-ROM-bytes rule still holds: the base patch's literal bytes (116,648 bytes in 14,962 runs) were scanned against
  vanilla Fusion on 2026-11-21, and no run of 63 bytes or more is the ROM's (VERIFIED: every 32-byte window at a
  32-byte step in the runs, fill excluded, searched in the ROM; 686 windows, none found). Each MARS file copied later is
  scanned the same way first.
- **Remembering ROMs: yes**, in the browser's own storage, only when the player ticks the box (off by default).
- **The title art on the page: yes**, the lead's picture from `art/`.

Nothing is open for the page now.

## 7. Round R3 as started (2026-11-23)

The lead: "Start with the lean work for now" (weekly usage at 81%, its reset on 2026-11-25). Two lanes from m1 at
694599f, each a background agent in its own worktree: **W1** the page (`m16-web-page.md`) and **W2** Python in the
browser with the first byte-for-byte comparison under Node (`m16-web-python.md`). W3's remaining checks and W4's
release follow after the reset. The worker interface both lanes code to is in the coordinating session's shared notes
(`R3.md`): a dedicated worker answering `init`, `schema`, `decode` and `build`, with `progress` and `error` messages
and the ROMs and the image passed as transferred ArrayBuffers. Pyodide is fetched by a pinned, hashed script into
`build/`, not committed. Publishing on Cloudflare Pages is the lead's own step (their account).

**The dev site, tried in a browser (2026-11-23, the coordinating session, m1 9aab24d).** `make web-pack` built
`build/web/site/` (25 files, 15.4 MB; no ROM window in our files; the pack's self-test gave seed 1 c8fcb996). Served on
127.0.0.1 and opened in the desktop app's own browser (Chromium), with the two ROMs fed to the pickers from this
machine by a local test harness (scratchpad only): both ROMs were named "the clean dump"; the builder loaded (data
version 3c06e835a98f8bc6); seed 1 with the Standard preset built in 11.0 s to AOF1-4OKLNtSprtVRMk42MFOKBQA, SHA-1
c8fcb996, the command line's image byte for byte; the code went into the address, and reloading that address filled
the seed and settings back in (VERIFIED). Not run: another browser, a phone, other presets. The site zipped for the
lead's dev preview is 7.2 MB, its largest file Pyodide's 10.1 MB wasm (within Cloudflare Pages' 25 MiB per file).
