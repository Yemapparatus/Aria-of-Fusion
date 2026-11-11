# Top-level build. Configuration (tool and ROM paths) comes from the environment and config.local.env;
# see config.example.env and tools/README.md. All outputs go to build/ (git-ignored).
#
#   make check-env     report Python, Arm toolchain, runner, relink list (+ optional armips, Node)
#   make verify-roms   check both ROMs by size and SHA-1
#   make aria-reloc    relocate Aria by ARIA_DELTA (build/aria/)
#   make combined      build the 32 MiB combined image (build/combined.gba)
#   make test          unit tests, then the emulator checks (rebuilds `combined` first, about 1 s)
#   make test-unit     unit tests only (no ROMs or external tools needed)
#   make test-emu      emulator checks only
#   make clean         remove the outputs of these targets (spike outputs in build/ are left alone)

PYTHON ?= python3

.PHONY: all check-env verify-roms aria-reloc combined test test-unit test-emu clean

all: combined

check-env:
	$(PYTHON) tools/check_env.py

verify-roms:
	$(PYTHON) tools/verify_roms.py

aria-reloc:
	$(PYTHON) tools/reloc_aria.py

combined: aria-reloc
	$(PYTHON) tools/build_combined.py

test-unit:
	$(PYTHON) -m unittest discover -s tools/tests -v

test-emu: combined
	$(PYTHON) tools/test_emu.py

test: test-unit test-emu

clean:
	rm -rf build/aria build/kernel build/test build/combined.gba build/combined.json
