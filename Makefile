# Top-level build. Configuration (tool and ROM paths) comes from the environment and config.local.env;
# see config.example.env and tools/README.md. All outputs go to build/ (git-ignored).
#
#   make check-env     report Python, Arm toolchain, runner, relink list (+ optional armips, Node)
#   make verify-roms   check both ROMs by size and SHA-1
#   make aria-reloc    relocate Aria by ARIA_DELTA (build/aria/)
#   make combined      build the 32 MiB combined image (default build/combined.gba; see the variables below)
#   make demo          the lead's demo: build/demo/aria-of-fusion-demo.gba (both hook units, power-on straight into
#                      Sector 1's west tube room; steps at the top of docs/design/m1-crossing-prototype.md)
#   make demo-mars     the same demo on MARS's base patch: build/demo/aria-of-fusion-demo-mars.gba (needs the local
#                      MARS patch, MARS_BASE_PATCH; docs/design/m1-mars-base.md)
#   make fusion-bases  list the Fusion bases and whether each can be built here
#   make crossings     validate crossings/ and print the arrival ids
#   make guards        check every unit's patch guards against the ROMs
#   make test          unit tests, then the emulator checks (rebuilds `combined` first; about 3.5 minutes; the
#                      mars-* checks are skipped, not failed, without the local MARS patch)
#   make test-unit     unit tests only (no ROMs or external tools needed)
#   make test-emu      emulator checks only (CHECKS="name ..." to run some; TEST_OUT=build/<x> for your own folder)
#   make clean         remove the outputs of these targets (spike outputs in build/ are left alone)
#
# Variables for `make combined` (a variant per engine track: make combined UNITS=fusion OUT=build/fusion-track):
#   UNITS     hook units to apply: all (default), none, fusion, aria
#   OUT       output folder under build/ (default build)
#   ARRIVAL   cold-boot arrival, e.g. aria:0, fusion:1 or aria:dance-hall-03-23 (default: none)
#   TESTHOOKS test-only units, e.g. fusion-to-aria (default: none)
#   SAVE_LAYER 1 (default): the kernel's save layer (docs/design/m1-shared-save.md); 0 leaves it out
#   BASE      the Fusion base: vanilla (default) or mars (MARS's base patch; docs/design/m1-mars-base.md)

PYTHON ?= python3
UNITS ?= all
OUT ?= build
ARRIVAL ?=
TESTHOOKS ?=
SAVE_LAYER ?= 1
BASE ?= vanilla
CHECKS ?=
TEST_OUT ?= build/test

.PHONY: all check-env verify-roms aria-reloc combined demo demo-mars fusion-bases crossings guards test test-unit \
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
		$(if $(filter 0,$(SAVE_LAYER)),--no-save-layer) $(if $(filter-out vanilla,$(BASE)),--fusion-base $(BASE))

# The demo arrival must stay the one the integration checks test (DEMO_ARRIVAL in
# tools/emu_checks/crossing_roundtrip.py, used by crossing-roundtrip-fusion, crossing-held-keys, crossing-progress and
# crossing-native-save), so they cover exactly this image: compare the SHA-1 printed here with `image_sha1` in
# build/test/crossing-progress/summary.json.
demo: aria-reloc
	$(PYTHON) tools/build_combined.py --units all --out-dir build/demo --cold-boot-arrival fusion:s1-west-tube
	cp build/demo/combined.gba build/demo/aria-of-fusion-demo.gba
	@$(PYTHON) -c "import hashlib; print('demo image: build/demo/aria-of-fusion-demo.gba, SHA-1', hashlib.sha1(open('build/demo/aria-of-fusion-demo.gba', 'rb').read()).hexdigest())"
	@echo "how to play it: docs/design/m1-crossing-prototype.md, A.1 (it starts a NEW adventure at every power-on)"

# The MARS demo: the image mars-roundtrip, mars-arrival, mars-held-keys and mars-station test (variant
# xing-start-fusion-mars, the same options), byte for byte: compare the SHA-1 printed here with `image_sha1` in
# build/test/mars-roundtrip/summary.json.
demo-mars: aria-reloc
	$(PYTHON) tools/build_combined.py --units all --fusion-base mars --out-dir build/demo-mars \
		--cold-boot-arrival fusion:s1-west-tube
	mkdir -p build/demo
	cp build/demo-mars/combined.gba build/demo/aria-of-fusion-demo-mars.gba
	@$(PYTHON) -c "import hashlib; print('MARS demo image: build/demo/aria-of-fusion-demo-mars.gba, SHA-1', hashlib.sha1(open('build/demo/aria-of-fusion-demo-mars.gba', 'rb').read()).hexdigest())"
	@echo "how to play it: docs/design/m1-mars-base.md, section 10 (it starts a NEW adventure at every power-on)"

fusion-bases:
	$(PYTHON) tools/fusion_base.py list

crossings:
	$(PYTHON) tools/crossings.py check

guards:
	$(PYTHON) tools/patchspec.py check

test-unit:
	$(PYTHON) -m unittest discover -s tools/tests -v

test-emu: combined
	$(PYTHON) tools/test_emu.py --out $(TEST_OUT) $(CHECKS)

test: test-unit test-emu

clean:
	rm -rf build/aria build/kernel build/units build/gen build/test build/demo build/demo-mars build/combined.gba \
		build/combined.json
