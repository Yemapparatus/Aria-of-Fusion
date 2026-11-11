#!/usr/bin/env python3
"""Build a seeded Fusion ROM with MARS's own per-seed patcher (mars-patcher, GPL-3.0, run in place).

    python3 tools/mars_seed.py show SEED.json           # the patch data MARS's patcher will be given (summary)
    python3 tools/mars_seed.py build SEED.json OUT.gba  # OUT must be inside build/

A seed file (seeds/*.json) is this project's own short description:
    name, seed_hash          a label, and the 8 characters MARS shows as the seed hash
    placement                "vanilla": every item location keeps the item the original game has there. The list of
                             locations is read from the patcher's own data at build time; none of it is copied here.
    omit_major_sources       major locations left out of the patch data (the patcher's schema takes exactly 23 of the
                             24 it lists; one left out keeps the base patch's default)
    required_metroid_count   passed through
    mars                     more top-level fields of MARS's patch data, passed through as they are (starting_items,
                             starting_location, door_locks, tank_increments, ...); the patcher validates them

What runs: the patcher is a pinned clone outside the repository's committed files (config key MARS_PATCHER, default
ref/mars-patcher-py); its Python packages come from .tools/mars-pydeps (tools/pydeps.py; `make mars-pydeps`); its
base patch is the same local m4rs.bps the "mars" Fusion base uses (config key MARS_BASE_PATCH), which the patcher
applies itself before writing the seed's data. The patcher runs in a child Python started with -I -B, so it sees only
those two folders and writes no cache files beside its sources. Nothing of the patcher, its data or its output is
committed; outputs go under build/.
"""
import hashlib
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projconfig  # noqa: E402
import pydeps  # noqa: E402

PATCHER_SRC = ("src",)
LOCATIONS = ("src", "mars_patcher", "mf", "data", "locations.json")
OWN_KEYS = {"comment", "name", "seed_hash", "placement", "omit_major_sources", "omit_comment",
            "required_metroid_count", "mars"}
RESERVED_IN_MARS = {"seed_hash", "locations", "required_metroid_count"}


class SeedError(RuntimeError):
    pass


def patcher_dir(cfg=None):
    cfg = cfg or projconfig.load()
    p = projconfig.path(cfg, "MARS_PATCHER")
    if not p or not os.path.isfile(os.path.join(p, *LOCATIONS)):
        raise SeedError("MARS's patcher (config key MARS_PATCHER) not found at %s"
                        % (os.path.relpath(p, projconfig.ROOT) if p else "(unset)"))
    return p


def load_seed(path):
    with open(path, encoding="utf-8") as f:
        seed = json.load(f)
    unknown = set(seed) - OWN_KEYS
    if unknown:
        raise SeedError("%s: unknown keys %s" % (path, ", ".join(sorted(unknown))))
    for k in ("name", "seed_hash", "placement", "required_metroid_count"):
        if k not in seed:
            raise SeedError("%s: missing %r" % (path, k))
    if seed["placement"] != "vanilla":
        raise SeedError("%s: placement %r is not supported (only \"vanilla\")" % (path, seed["placement"]))
    clash = RESERVED_IN_MARS & set(seed.get("mars", {}))
    if clash:
        raise SeedError("%s: 'mars' may not set %s" % (path, ", ".join(sorted(clash))))
    return seed


def patch_data(seed, cfg=None):
    """The dictionary MARS's patcher takes, built from our seed description and the patcher's own location list."""
    with open(os.path.join(patcher_dir(cfg), *LOCATIONS), encoding="utf-8") as f:
        loc = json.load(f)
    omit = set(seed.get("omit_major_sources", []))
    known = {m["source"] for m in loc["major_locations"]}
    if omit - known:
        raise SeedError("omit_major_sources names unknown locations: %s" % ", ".join(sorted(omit - known)))
    data = dict(seed.get("mars", {}))
    data["seed_hash"] = seed["seed_hash"]
    data["required_metroid_count"] = seed["required_metroid_count"]
    data["locations"] = {
        "major_locations": [{"source": m["source"], "item": m["original"], "jingle": "MAJOR"}
                            for m in loc["major_locations"] if m["source"] not in omit],
        "minor_locations": [{"area": m["area"], "room": m["room"], "block_x": m["block_x"], "block_y": m["block_y"],
                             "item": m["original"], "jingle": "MINOR"} for m in loc["minor_locations"]]}
    return data


# The child: runs inside `python3 -I -B`, with only the two folders it is given on sys.path.
CHILD = r"""
import json, os, sys
pydeps_dir, src_dir, asm_dir, rom_path, out_path, data_path = sys.argv[1:7]
sys.path[:0] = [pydeps_dir, src_dir]
import mars_patcher.mf.misc_patches as mp
from mars_patcher.patcher import patch
_orig = mp._get_patch_path
mp._get_patch_path = lambda rom, sub, name: os.path.join(asm_dir, name) if sub == "asm" else _orig(rom, sub, name)
with open(data_path, encoding="utf-8") as f:
    data = json.load(f)
steps = []
patch(rom_path, out_path, data, lambda message, progress: steps.append(message))
print(json.dumps({"steps": steps}))
"""


def build(seed_path, out_path, cfg=None):
    """Run the patcher; returns the seeded ROM's bytes. Raises SeedError saying what is missing or what failed."""
    cfg = cfg or projconfig.load()
    out_path, seed_path = os.path.abspath(out_path), os.path.abspath(seed_path)
    if not projconfig.under_build(out_path):
        raise SeedError("refusing to write outside build/: %s" % out_path)
    if not pydeps.installed():
        raise SeedError("the patcher's Python packages are not installed (.tools/mars-pydeps); with the lead's "
                        "approval run: make mars-pydeps")
    pdir = patcher_dir(cfg)
    base_patch = projconfig.path(cfg, "MARS_BASE_PATCH")
    if not base_patch or not os.path.isfile(base_patch):
        raise SeedError("the MARS base patch (config key MARS_BASE_PATCH) is missing")
    rom = projconfig.require(cfg, "FUSION_ROM")
    seed = load_seed(seed_path)
    data = patch_data(seed, cfg)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    data_path = os.path.splitext(out_path)[0] + ".patch-data.json"
    with open(data_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    cmd = [sys.executable, "-I", "-B", "-c", CHILD, pydeps.target(), os.path.join(pdir, *PATCHER_SRC),
           os.path.dirname(base_patch), rom, out_path, data_path]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, cwd=projconfig.BUILD)
    if r.returncode != 0:
        tail = "\n".join(r.stderr.strip().splitlines()[-6:])
        raise SeedError("MARS's patcher failed on %s:\n%s" % (os.path.relpath(seed_path, projconfig.ROOT), tail))
    with open(out_path, "rb") as f:
        return f.read()


def main(argv):
    try:
        if len(argv) == 2 and argv[0] == "show":
            seed = load_seed(argv[1])
            d = patch_data(seed)
            print("seed %s (%s): %d major and %d minor locations, placement %s"
                  % (seed["name"], seed["seed_hash"], len(d["locations"]["major_locations"]),
                     len(d["locations"]["minor_locations"]), seed["placement"]))
            for k in sorted(set(d) - {"locations"}):
                print("  %-24s %s" % (k, json.dumps(d[k])))
            return 0
        if len(argv) == 3 and argv[0] == "build":
            out = build(argv[1], argv[2])
            print("wrote %s (%d bytes, sha1 %s)" % (argv[2], len(out), hashlib.sha1(out).hexdigest()))
            return 0
    except SeedError as e:
        raise SystemExit("mars_seed: %s" % e)
    raise SystemExit(__doc__.split("\n\n")[1])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
