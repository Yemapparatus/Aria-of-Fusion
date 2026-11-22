#!/usr/bin/env python3
"""Lane P (R2) evidence for step 5: MARS's per-seed writes on the path the patcher uses need no rpds-py.

    python3 tools/spikes/patcher/mars_no_rpds.py

Blocks the imports of jsonschema, referencing and rpds (the chain to rpds-py, a Rust extension) and every subprocess
call, puts MARS's patcher (config MARS_PATCHER, src/) and frozendict (.tools/mars-pydeps) on sys.path, and runs
tools/rando/patch/mars.py seeded_base() with the patch data of seeds/demo-open.json (tools/mars_seed.py patch_data):
the result must be the mars-demo base layout.json records (the same bytes MARS's own patcher wrote as a child
process with validation, before R2). Prints the modules of the patcher's packages that were imported.
"""
import hashlib
import json
import os
import subprocess
import sys
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import mars_seed  # noqa: E402
import projconfig  # noqa: E402


def main():
    for m in ("jsonschema", "referencing", "rpds"):
        sys.modules[m] = None          # an import of any of them now raises ImportError
    cfg = projconfig.load()
    data = mars_seed.patch_data(mars_seed.load_seed(os.path.join(ROOT, "seeds", "demo-open.json")), cfg)
    mars_seed.importable(cfg)
    with open(projconfig.require(cfg, "FUSION_ROM"), "rb") as f:
        rom = f.read()
    with open(projconfig.path(cfg, "MARS_BASE_PATCH"), "rb") as f:
        bp = f.read()
    from rando.patch import mars

    def blocked(*a, **k):
        raise AssertionError("subprocess on the patch path")
    sys.dont_write_bytecode = True
    with mock.patch.object(subprocess, "run", blocked), mock.patch.object(subprocess, "Popen", blocked):
        out = mars.seeded_base(rom, bp, data)
    with open(os.path.join(ROOT, "layout.json")) as f:
        want = json.load(f)["fusion_bases"]["bases"]["mars-demo"]["patch"]["result_sha1"]
    got = hashlib.sha1(out).hexdigest()
    third = sorted({n.split(".")[0] for n in sys.modules if sys.modules[n] is not None}
                   & {"frozendict", "typing_extensions", "attr", "attrs", "jsonschema", "referencing", "rpds"})
    print("seeded base %s, layout.json mars-demo %s: %s; imported from the packages: %s"
          % (got, want, "EQUAL" if got == want else "DIFFERENT", ", ".join(third)))
    return 0 if got == want else 1


if __name__ == "__main__":
    sys.exit(main())
