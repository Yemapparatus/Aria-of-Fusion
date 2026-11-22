#!/usr/bin/env python3
"""Spike helper: build the capture's image only (to see the unit compile and where its IWRAM image ends).

    python3 tools/spikes/death-sickle/build_only.py [vanilla|mars-demo]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from emu_checks import _common as C  # noqa: E402

base = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "vanilla" else None
defines = {}
for d in os.environ.get("DEFINES", "").split():
    k, _, v = d.partition("=")
    defines[k] = int(v, 0) if v else 1
C.set_out(os.path.join(ROOT, "build", "death-sickle", "build-only"))
img, info = C.build_variant("build" + C.base_suffix(base), units="all", front_end=True, hero_screen=True,
                            hero_units=True, test_hooks="hero-probe", defines=defines or None, **C.base_opts(base))
print(img)
for k, v in sorted(info.items()):
    if "iwram" in k.lower() or k in ("sha1",):
        print(k, v)
