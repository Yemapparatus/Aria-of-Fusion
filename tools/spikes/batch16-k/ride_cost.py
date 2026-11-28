#!/usr/bin/env python3
"""batch16-k spike (research only; lane I's report of 2026-11-27: soma-panel-mars-demo's rides differ by a frame with
lane K's blocks.c). soma-panel's image on a base (its build, plus a define), each hero's New ride into 1/41 (soma_panel
ride()); prints the frames each hero spends in the riding pose. The ride ends in a room load, so a room load that
misses a VBlank shows as one frame more.

    python3 tools/spikes/batch16-k/ride_cost.py mars-demo [DEFINE ...]
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import soma_panel as SP  # noqa: E402


def main():
    base = sys.argv[1] if sys.argv[1] != "vanilla" else None
    defs = sys.argv[2:]
    tag = "-".join(d.lower() for d in defs)
    out = os.path.join(ROOT, "build", "batch16-k", "ride-cost", (base or "vanilla") + ("-" + tag if tag else ""))
    os.makedirs(out, exist_ok=True)
    img, _ = C.build_variant("ride-cost" + C.base_suffix(base) + ("-" + tag if tag else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, test_hooks="hero-probe",
                             defines={d: 1 for d in defs} or None, **C.base_opts(base))
    res = {"base": base, "defines": defs}
    for hero in ("samus", "soma"):
        entry, rows = SP.ride(img, out, hero)
        res[hero] = len([r for r in rows if r["pose"] == SP.RIDE])
    print(json.dumps(res))


if __name__ == "__main__":
    main()
