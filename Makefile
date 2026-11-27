# Top-level build. Configuration (tool and ROM paths) comes from the environment and config.local.env;
# see config.example.env and tools/README.md. All outputs go to build/ (git-ignored).
#
#   make check-env     report Python, Arm toolchain, runner, relink list (+ optional armips, Node)
#   make verify-roms   check both ROMs by size and SHA-1
#   make aria-reloc    relocate Aria by ARIA_DELTA (build/aria/)
#   make combined      build the 32 MiB combined image (default build/combined.gba; see the variables below)
#   make demo          the lead's demo: build/demo/aria-of-fusion-demo.gba (both hook units and both hero units;
#                      power-on shows the kernel's new/continue screen, New asks SAMUS or SOMA; docs/design/m1-front-end.md and
#                      docs/design/m1-crossing-prototype.md)
#   make demo-mars     the same demo on MARS's base patch: build/demo/aria-of-fusion-demo-mars.gba (needs the local
#                      MARS patch, MARS_BASE_PATCH; docs/design/m1-mars-base.md). PICKUPS=seeds/samus-pickups.json
#                      adds the Samus playtest mode's pickups (docs/design/m7-samus-pickups.md); SOMA_PICKUPS=
#                      seeds/soma-pickups.json the Soma playtest mode's (docs/design/m8-soma-pickups.md)
#   make rando-bundle  the randomizer's code bundle (build/rando/bundle/bundle.json; docs/design/m14-patcher.md)
#   make rando SEED=N  seed N's image from the bundle with no compiler (build/rando/N/); rando-build: the build's way
#   make web-pyodide   fetch the pinned Pyodide files (third_party/pyodide/manifest.json) into build/web-pyodide/
#   make web-pack      the web page's files with our packed Python (build/web/site/; after rando-bundle; m16-web-python.md)
#   make web-equal     the page's worker under Node makes seeds 1-3 byte for byte as the command line does
#   make web-serve     preview the randomizer's web page at http://localhost:8000/ (WEB_PORT; docs/design/m16-web-page.md)
#   make fusion-bases  list the Fusion bases and whether each can be built here
#   make crossings     validate crossings/ and print the arrival ids
#   make guards        check every unit's patch guards against the ROMs
#   make test          unit tests, then the emulator checks (rebuilds `combined` first; about 5 minutes; the
#                      MARS checks are skipped, not failed, without the local MARS patch)
#   make test-unit     unit tests only (no ROMs or external tools needed)
#   make test-emu      emulator checks only (CHECKS="name ..." to run some; TEST_OUT=build/<x> for your own folder)
#                      JOBS=N runs N checks at once (needs EMU_SLOTS >= N in the local configuration)
#   make clean         remove the outputs of these targets (spike outputs in build/ are left alone)
#
# Variables for `make combined` (a variant per engine track: make combined UNITS=fusion OUT=build/fusion-track):
#   UNITS     hook units to apply: all (default), none, fusion, aria
#   OUT       output folder under build/ (default build)
#   ARRIVAL   cold-boot arrival, e.g. aria:0, fusion:1 or aria:dance-hall-03-23 (default: none). A test option: the
#             image then bypasses the screen and every power-on is a new adventure (rule D3)
#   START     start arrival of a new adventure (default: layout.json front_end.start_arrival, fusion:s1-west-tube)
#   SELECTOR  1: no screen; power-on runs the v0 selector (SELECT starts Aria) and rule D3 (default 0)
#   TESTHOOKS test-only units, e.g. fusion-to-aria (default: none)
#   SAVE_LAYER 1 (default): the kernel's save layer (docs/design/m1-shared-save.md); 0 leaves it out
#   BASE      the Fusion base: vanilla (default), mars (MARS's base patch) or mars-demo (that plus the demo seed);
#             docs/design/m1-mars-base.md
#   LINKS     the links file (default crossings/links.json; the demos use crossings/links-demo.json)

PYTHON ?= python3
UNITS ?= all
OUT ?= build
ARRIVAL ?=
START ?=
SELECTOR ?= 0
TESTHOOKS ?=
SAVE_LAYER ?= 1
BASE ?= vanilla
DEMO_MARS_BASE ?= mars-demo
LINKS ?=
DEMO_LINKS = crossings/links-demo.json
# Where New begins in the demos: layout.json front_end.demo_start_arrival_samus / _soma (one source; the heroes checks
# read the same two).
DEMO_STARTS = $(shell $(PYTHON) -c "import json; f = json.load(open('layout.json'))['front_end']; print('--start-arrival-samus', f['demo_start_arrival_samus'], '--start-arrival-soma', f['demo_start_arrival_soma'], '--soma-start', f['demo_soma_start'])")
CHECKS ?=
TEST_OUT ?= build/test
JOBS ?=
# the Samus playtest mode's pickups (a seeds/ file; empty: none, and the image is what it was)
PICKUPS ?=
# the Soma playtest mode's pickups (a seeds/ file; empty: none, and the image is what it was)
SOMA_PICKUPS ?=

.PHONY: all check-env verify-roms aria-reloc combined demo demo-mars samus-mode sox-playtest sox-playtest-mode rando-bundle rando rando-build web-serve mars-pydeps fusion-bases crossings guards test test-unit \
	test-emu clean

all: combined

check-env:
	$(PYTHON) tools/check_env.py

verify-roms:
	$(PYTHON) tools/verify_roms.py

aria-reloc:
	$(PYTHON) tools/reloc_aria.py

combined: aria-reloc
	$(PYTHON) tools/build_combined.py --units $(UNITS) --out-dir $(OUT) \
		$(if $(ARRIVAL),--cold-boot-arrival $(ARRIVAL)) $(if $(TESTHOOKS),--test-hooks $(TESTHOOKS)) \
		$(if $(filter 0,$(SAVE_LAYER)),--no-save-layer) $(if $(filter-out vanilla,$(BASE)),--fusion-base $(BASE)) \
		$(if $(START),--start-arrival $(START)) $(if $(filter 1,$(SELECTOR)),--boot-selector) \
		$(if $(LINKS),--links $(LINKS))

# The demo powers on to the kernel's new/continue screen; New asks which hero (docs/design/m3-heroes.md) and that hero
# plays both worlds (both hero units, --hero-units). Since stage 4 (docs/design/m4-demo-world.md) Samus begins in
# Sector 1's elevator room and Soma in the castle's first room (layout.json front_end.demo_start_arrival_samus /
# _soma, read below), and the links are crossings/links-demo.json: Sector 1's elevator, ridden up, is the castle's
# transition room 00-04, and 00-04's left door rides down into Sector 1. It is byte for byte the image the heroes
# checks test (variant heroes-demo): compare the SHA-1 printed here with `image_sha1` in
# build/test/heroes/summary.json. The adventure checks test the links of before stage 4
# (crossings/links-statue-loop.json) without the hero units and the hero question.
demo: aria-reloc
	$(PYTHON) tools/build_combined.py --units all --hero-units --links $(DEMO_LINKS) $(DEMO_STARTS) --out-dir build/demo
	cp build/demo/combined.gba build/demo/aria-of-fusion-demo.gba
	@$(PYTHON) -c "import hashlib; print('demo image: build/demo/aria-of-fusion-demo.gba, SHA-1', hashlib.sha1(open('build/demo/aria-of-fusion-demo.gba', 'rb').read()).hexdigest())"
	@echo "how to play it: docs/design/m1-crossing-prototype.md, part A"

# The MARS demo: the same links on the seeded MARS base (DEMO_MARS_BASE = mars-demo: MARS's base patch plus the seed
# seeds/demo-open.json, written by MARS's own patcher; needs `make mars-pydeps` once), with both hero units. Byte for
# byte the image heroes-mars tests (variant heroes-demo-mars-demo): compare with `image_sha1` in
# build/test/heroes-mars/summary.json. adventure-mars and mars-open test it without the hero units. The mars-* checks of mars_base.py test the bare MARS base (BASE=mars) with
# the default links and the cold-boot arrival instead (variant xing-start-fusion-mars).
demo-mars: aria-reloc
	$(PYTHON) tools/build_combined.py --units all --hero-units --links $(DEMO_LINKS) $(DEMO_STARTS) --fusion-base $(DEMO_MARS_BASE) --out-dir build/demo-mars \
		$(if $(PICKUPS),--samus-pickups $(PICKUPS)) $(if $(SOMA_PICKUPS),--soma-pickups $(SOMA_PICKUPS))
	mkdir -p build/demo
	cp build/demo-mars/combined.gba build/demo/aria-of-fusion-demo-mars.gba
	@$(PYTHON) -c "import hashlib; print('MARS demo image: build/demo/aria-of-fusion-demo-mars.gba, SHA-1', hashlib.sha1(open('build/demo/aria-of-fusion-demo-mars.gba', 'rb').read()).hexdigest())"
	@echo "how to play it: docs/design/m1-crossing-prototype.md, part A, and docs/design/m1-mars-base.md, section 10"

# The Samus playtest mode (docs/design/m7-samus-mode.md; layout.json samus_mode): New as Samus starts under her ship
# in the docking bay; boarding it plays the ship's departure and hands over to the castle's start with Mina and
# Arikado; Mina's or Arikado's talk offers the way back; every castle room pickup is the Fusion item of the approved
# table (seeds/samus-pickups.json, docs/design/m7-samus-pickups.md); and New as Soma is the Soma mode, every station
# tank spot one of Aria's things while he is the hero (seeds/soma-pickups.json, docs/design/m8-soma-pickups.md). Bare
# MARS base (a new game with nothing), both hero units, the mode's own links (none) and starts.
SAMUS_PICKUPS ?= seeds/samus-pickups.json
SAMUS_MODE_ARGS = --units all --hero-units --samus-mode --fusion-base mars --links crossings/links-samus-mode.json \
	--start-arrival-samus fusion:md-docking-bay-ship --start-arrival-soma aria:castle-start-00-00 \
	--samus-pickups $(SAMUS_PICKUPS) --soma-pickups seeds/soma-pickups.json
samus-mode: aria-reloc
	$(PYTHON) tools/build_combined.py $(SAMUS_MODE_ARGS) --out-dir build/samus-mode
	cp build/samus-mode/combined.gba build/samus-mode/aria-of-fusion-samus-mode.gba
	@$(PYTHON) -c "import hashlib; print('Samus mode image: build/samus-mode/aria-of-fusion-samus-mode.gba, SHA-1', hashlib.sha1(open('build/samus-mode/aria-of-fusion-samus-mode.gba', 'rb').read()).hexdigest())"
	@echo "how to play it: docs/design/m7-samus-mode.md"

# The SO-X ending's playtest (lane SX, docs/design/m14-sox.md 11): `make demo-mars`'s image, unchanged, under a name of
# its own, and beside it a go-mode save made on it by a real station save (tools/gomode_save.py --demo): Continue puts
# Soma in the Operations Deck's save room (Main Deck room 44), level 30, every soul, SOX_SOULS equipped (red, blue,
# yellow: Aria's equipped bytes; Valkyrie, Black Panther, Succubus). Emulator sessions: about two minutes.
SOX_SOULS ?= 46,3,7
sox-playtest: demo-mars
	mkdir -p build/sox-playtest
	$(PYTHON) tools/gomode_save.py --demo --souls $(SOX_SOULS) --out build/sox-playtest/aria-of-fusion-sox.sav
	cp build/demo/aria-of-fusion-demo-mars.gba build/sox-playtest/aria-of-fusion-sox.gba
	cd build/sox-playtest && rm -f aria-of-fusion-sox.zip && zip -q aria-of-fusion-sox.zip aria-of-fusion-sox.gba aria-of-fusion-sox.sav
	@$(PYTHON) -c "import hashlib; [print(p, 'SHA-1', hashlib.sha1(open(p, 'rb').read()).hexdigest()) for p in ('build/sox-playtest/aria-of-fusion-sox.gba', 'build/sox-playtest/aria-of-fusion-sox.sav')]"
	@echo "how to play it: docs/design/m14-sox.md, section 11"

# The same save on the Soma playtest mode's image (`make samus-mode`, unchanged; m14-sox.md 11.1), whose ship plays
# the flight after the Omega (the station falling) and lands in the castle's 05-07.
sox-playtest-mode: samus-mode
	mkdir -p build/sox-playtest-mode
	$(PYTHON) tools/gomode_save.py --souls $(SOX_SOULS) --out build/sox-playtest-mode/aria-of-fusion-sox-mode.sav
	cp build/samus-mode/aria-of-fusion-samus-mode.gba build/sox-playtest-mode/aria-of-fusion-sox-mode.gba
	cd build/sox-playtest-mode && rm -f aria-of-fusion-sox-mode.zip && zip -q aria-of-fusion-sox-mode.zip aria-of-fusion-sox-mode.gba aria-of-fusion-sox-mode.sav
	@$(PYTHON) -c "import hashlib; [print(p, 'SHA-1', hashlib.sha1(open(p, 'rb').read()).hexdigest()) for p in ('build/sox-playtest-mode/aria-of-fusion-sox-mode.gba', 'build/sox-playtest-mode/aria-of-fusion-sox-mode.sav')]"
	@echo "how to play it: docs/design/m14-sox.md, section 11.1"

# A randomized Samus mode (tools/samus_random.py, docs/design/m7-samus-mode.md 10): SEED=n writes
# seeds/samus-random-n.json, logically beatable by Fuse's item logic with Samus's equivalents, and builds its image.
SEED ?= 1
samus-random: aria-reloc
	$(PYTHON) tools/samus_random.py $(SEED)
	$(PYTHON) tools/build_combined.py $(subst $(SAMUS_PICKUPS),seeds/samus-random-$(SEED).json,$(SAMUS_MODE_ARGS)) --out-dir build/samus-random-$(SEED)
	cp build/samus-random-$(SEED)/combined.gba build/samus-random-$(SEED)/aria-of-fusion-samus-random-$(SEED).gba
	@$(PYTHON) -c "import hashlib; p='build/samus-random-$(SEED)/aria-of-fusion-samus-random-$(SEED).gba'; print('Samus random image:', p, 'SHA-1', hashlib.sha1(open(p, 'rb').read()).hexdigest())"

# The combined randomizer (round R2, lane P; docs/design/m14-patcher.md). rando-bundle compiles our code once in the
# randomizer image's composition (build_combined.py RANDO_OPTIONS) and writes the release's code bundle
# build/rando/bundle/bundle.json, scanned against both ROMs (about 2 minutes). rando makes seed SEED's image from it
# with no compiler (python3 -m tools.rando patch: the generator, MARS's per-seed writes, the tables, the header):
# build/rando/<SEED>/Metroidvania - Aria of Fusion Randomizer <code>.gba, its spoiler and patch-report.json.
# rando-build makes the same image the build's way (compiled), for comparison: build/rando/<SEED>/build/combined.gba.
rando-bundle: aria-reloc
	$(PYTHON) tools/build_combined.py --rando --bundle --out-dir build/rando/bundle

# The bundle as a file (the integration, R2 batch 6, on the coordinating session's word): rando and web-pack depend on
# it, so neither can use a bundle older than its inputs (src, tools without its spikes, tests and emulator checks,
# crossings, seeds, art, text (Hammer's lines, lane HD), third_party, layout.json, this Makefile, config.local.env); it
# is rebuilt only when one of them is newer. rando-bundle above always rebuilds. A failed build leaves no bundle.json
# behind.
RANDO_BUNDLE := build/rando/bundle/bundle.json
RANDO_BUNDLE_INPUTS := $(shell find src tools crossings seeds art text third_party -type f -not -path '*/__pycache__/*' \
	-not -path 'tools/spikes/*' -not -path 'tools/tests/*' -not -path 'tools/emu_checks/*') layout.json Makefile \
	$(wildcard config.local.env)

$(RANDO_BUNDLE): $(RANDO_BUNDLE_INPUTS)
	$(PYTHON) tools/reloc_aria.py
	$(PYTHON) tools/build_combined.py --rando --bundle --out-dir build/rando/bundle || { rm -f $@; exit 1; }

rando: $(RANDO_BUNDLE)
	$(PYTHON) -m tools.rando patch --seed $(SEED)

rando-build: aria-reloc
	$(PYTHON) -m tools.rando generate --seed $(SEED)
	$(PYTHON) tools/build_combined.py --rando --seedspec build/rando/$(SEED)/seedspec.json --out-dir build/rando/$(SEED)/build

# The web page's Python (round R3, lane W2; docs/design/m16-web-python.md). web-pyodide downloads the pinned Pyodide
# release files (approved by the lead, 2026-11-21) once and checks them by SHA-256. web-pack gathers the page's files
# into build/web/site/: web/, Pyodide, and our Python, its data, MARS's patcher, the code bundle (make rando-bundle
# first) and MARS's base patch in one zip, scanned against both ROMs and run once on its own (about 15 s). web-equal
# runs the page's worker headless under Node (NODE) and compares seeds 1-3 with the command line's (about 90 s).
.PHONY: web-pyodide web-pack web-equal
web-pyodide:
	$(PYTHON) tools/web_pyodide.py fetch

web-pack: web-pyodide $(RANDO_BUNDLE)
	$(PYTHON) tools/web_pack.py

web-equal: web-pack
	$(PYTHON) tools/web_equal.py

# The release (R3, W4; m16-web-python.md 9): the bundle rebuilt, the site packed, then build/web/release/<version>/
# (the data tag) with site.js filled in and source.zip (git archive of HEAD; refused if the tree has changes), every
# shipped file scanned (ours refused on any ROM window, Pyodide's pinned files reported), and a zip to upload.
# web-firefox: that release's worker in headless Firefox (/usr/bin/firefox), seed 1 against the command line's.
.PHONY: web-release web-firefox
web-release: rando-bundle web-pyodide
	$(PYTHON) tools/web_release.py

web-firefox:
	$(PYTHON) tools/web_firefox.py

# The randomizer's web page served from web/ on 127.0.0.1 (Python's http.server; tools/web_serve.py). Add ?worker=stub
# to the address for the stand-in builder, web/dev/stub-worker.js.
WEB_PORT ?= 8000
web-serve:
	$(PYTHON) tools/web_serve.py --port $(WEB_PORT)

fusion-bases:
	$(PYTHON) tools/fusion_base.py list

# The Python packages MARS's per-seed patcher needs (third_party/mars-patcher-pydeps/wheels.json): downloads the
# pinned wheels from PyPI into .tools/mars-pydeps/. Run it only with the lead's approval; nothing else downloads.
mars-pydeps:
	$(PYTHON) tools/pydeps.py install

crossings:
	$(PYTHON) tools/crossings.py check

guards:
	$(PYTHON) tools/patchspec.py check

test-unit:
	$(PYTHON) -m unittest discover -s tools/tests -v

test-emu: combined
	$(PYTHON) tools/test_emu.py --out $(TEST_OUT) $(if $(JOBS),--jobs $(JOBS)) $(CHECKS)

test: test-unit test-emu

clean:
	rm -rf build/aria build/kernel build/units build/gen build/test build/demo build/demo-mars build/combined.gba \
		build/combined.json
