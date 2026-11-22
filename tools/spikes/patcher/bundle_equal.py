#!/usr/bin/env python3
"""Lane P (R2) evidence for step 3: an image made from a code bundle with no compiler equals the build's.

    python3 tools/spikes/patcher/bundle_equal.py build/patcher/<dir>      # a build_combined.py --bundle output folder

Reads <dir>/bundle.json and <dir>/sources.json (the build's table texts), the ROMs, fusecv's relink list and the MARS
base patch from the configuration, runs tools/rando/patch/make.py make_image() with subprocess blocked, and compares
the result with <dir>/combined.gba byte for byte. Prints the first differing offsets if any.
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
import projconfig  # noqa: E402
from rando.patch import make  # noqa: E402


def main(argv):
    if len(argv) != 1:
        print(__doc__)
        return 1
    d = argv[0]
    cfg = projconfig.load()
    with open(os.path.join(d, "bundle.json")) as f:
        bundle = json.load(f)
    with open(os.path.join(d, "sources.json")) as f:
        sources = json.load(f)
    rd = lambda p: open(p, "rb").read()  # noqa: E731
    fusion, aria = rd(projconfig.require(cfg, "FUSION_ROM")), rd(projconfig.require(cfg, "ARIA_ROM"))
    relink = rd(projconfig.require(cfg, "ARIA_RELINK_DATA"))
    bp = projconfig.path(cfg, "MARS_BASE_PATCH")
    base_patch = rd(bp) if bp and os.path.isfile(bp) else None

    def blocked(*a, **k):
        raise AssertionError("subprocess on the patch path")
    with mock.patch.object(subprocess, "run", blocked), mock.patch.object(subprocess, "Popen", blocked):
        img = make.make_image(fusion, aria, bundle, relink, base_patch, sources)
    want = rd(os.path.join(d, "combined.gba"))
    diff = [i for i in range(0, len(want), 4096) if img[i:i + 4096] != want[i:i + 4096]]
    print("made %s, build %s: %s" % (hashlib.sha1(img).hexdigest(), hashlib.sha1(want).hexdigest(),
                                     "EQUAL" if bytes(img) == want else "DIFFERENT (pages %s)" % diff[:8]))
    return 0 if bytes(img) == want else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
