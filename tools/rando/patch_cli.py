"""`python3 -m tools.rando patch`: the player's two ROMs and a seed (a seed code, or settings and a seed) to the image
and its spoiler (round R2, lane P, step 6; docs/design/m14-patcher.md 6).

    python3 -m tools.rando patch [--fusion FUSION.gba] [--aria ARIA.gba] (--code CODE | --seed N [--settings FILE])
                                 [--bundle build/rando/bundle/bundle.json] [--out DIR]
    (the ROMs default to the configuration's FUSION_ROM and ARIA_ROM; `make rando SEED=N`)

Writes into DIR (default build/rando/<seed>/): "Metroidvania - Aria of Fusion Randomizer <seed code>.gba", spoiler.txt,
seedspec.json and patch-report.json (what of the seed the image does not hold yet). The release's code bundle is made
once by `make rando-bundle`; fusecv's relink list, MARS's base patch and MARS's patcher come from the configuration
(ARIA_RELINK_DATA, MARS_BASE_PATCH, MARS_PATCHER; config.example.env) unless given. What runs is
tools/rando/patch/compose.py patch_seed(): no compiler and no subprocess.
"""
import hashlib
import json
import os
import sys

_TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import mars_seed  # noqa: E402
import projconfig  # noqa: E402

from .patch import PatchError  # noqa: E402
from .patch import compose  # noqa: E402

NAME = "Metroidvania - Aria of Fusion Randomizer %s.gba"
DEFAULT_BUNDLE = os.path.join("build", "rando", "bundle", "bundle.json")


def add_arguments(p):
    p.add_argument("--fusion", default=None, help="your dump of Metroid Fusion (USA) (default: FUSION_ROM)")
    p.add_argument("--aria", default=None, help="your dump of Castlevania: Aria of Sorrow (USA) (default: ARIA_ROM)")
    p.add_argument("--bundle", default=None, help="the release's code bundle (default %s)" % DEFAULT_BUNDLE)
    p.add_argument("--relink", default=None, help="fusecv's relink list (default: the configuration's)")
    p.add_argument("--base-patch", default=None, help="MARS's base patch m4rs.bps (default: the configuration's)")


def _read(path, what):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError as e:
        raise PatchError("cannot read %s %s: %s" % (what, path, e.strerror))


def patch(a, result, seed, cfg=None):
    """result: the generator's (spec, spoiler, code). Returns the output folder."""
    cfg = cfg or projconfig.load()
    spec = json.loads(result.spec_json())          # what a SeedSpec file holds, as the build reads it
    fusion = _read(a.fusion or projconfig.require(cfg, "FUSION_ROM"), "the Fusion ROM")
    aria = _read(a.aria or projconfig.require(cfg, "ARIA_ROM"), "the Aria ROM")
    bundle_path = a.bundle or os.path.join(projconfig.ROOT, DEFAULT_BUNDLE)
    if not os.path.isfile(bundle_path):
        raise PatchError("no code bundle at %s: run `make rando-bundle` first" % os.path.relpath(bundle_path))
    with open(bundle_path, encoding="utf-8") as f:
        bundle = json.load(f)
    relink = _read(a.relink or projconfig.require(cfg, "ARIA_RELINK_DATA"), "fusecv's relink list")
    bp = a.base_patch or projconfig.path(cfg, "MARS_BASE_PATCH")
    if not bp or not os.path.isfile(bp):
        raise PatchError("MARS's base patch (config key MARS_BASE_PATCH) is missing")
    base_patch = _read(bp, "MARS's base patch")
    try:
        mars_seed.importable(cfg)
    except mars_seed.SeedError as e:
        raise PatchError(str(e))
    keep = sys.dont_write_bytecode
    sys.dont_write_bytecode = True                 # nothing written beside MARS's sources
    try:
        from .patch import palette
        img, report = compose.patch_seed(fusion, aria, bundle, relink, base_patch, spec,
                                         palette.read_files(projconfig.ROOT))
    finally:
        sys.dont_write_bytecode = keep
    out = a.out or os.path.join(projconfig.ROOT, "build", "rando", str(seed))
    os.makedirs(out, exist_ok=True)
    name = NAME % result.code
    with open(os.path.join(out, name), "wb") as f:
        f.write(img)
    with open(os.path.join(out, "spoiler.txt"), "w", encoding="utf-8") as f:
        f.write(result.spoiler)
    with open(os.path.join(out, "seedspec.json"), "w", encoding="utf-8") as f:
        f.write(result.spec_json())
    report = dict(report, image=name, sha1=hashlib.sha1(img).hexdigest(), bundle=os.path.relpath(bundle_path))
    with open(os.path.join(out, "patch-report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
    print("seed %d (%s): %s, SHA-1 %s; %d of the seed's locations not held yet (patch-report.json)"
          % (seed, result.code, os.path.join(out, name), report["sha1"], len(report["unsupported"])))
    return out
