"""The image from the player's two ROMs, the release's code bundle and a seed, in pure Python (round R2, lane P,
steps 3-6; docs/design/m14-patcher.md).

    make_image(fusion, aria, bundle, relink, base_patch, sources, seedspec=None, fusion_base=None) -> bytearray

fusion, aria: the player's dumps (checked by SHA-1 against the bundle's layout.json, the hashes `make verify-roms`
checks); bundle: the bundle's parsed JSON (bundle.py); relink: fusecv's relink list, its file's bytes (checked by
SHA-256); base_patch: MARS's base patch m4rs.bps, its bytes (checked by SHA-1), for a bundle on a MARS base; sources:
the seed tables' texts (asmtables.py); seedspec: the SeedSpec, if the image has a seed; fusion_base: the Fusion base
already made (MARS's per-seed writes, mars.py), else made here from base_patch alone.

What runs: tools/bps.py (the base patch), tools/reloc_aria.py (the relocation), image.place() (the units, the
patches, each guard checked against the player's bytes, the header), the seed writers. No compiler, no subprocess, no
file: everything comes in as arguments. The labels the seed tables give must lie where the bundle's units were linked
(bundle "seed_symbols"), or the image is refused.
"""
import hashlib
import os
import sys

_TOOLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import bps  # noqa: E402  (tools/bps.py: pure, standard library)
import reloc_aria  # noqa: E402  (tools/reloc_aria.py: relocate and parse_relink are pure)

from . import PatchError, make_spec, write_all  # noqa: E402
from . import asmtables, image  # noqa: E402
from . import bundle as bundlelib  # noqa: E402

GAMES = {"fusion": "Metroid Fusion (USA)", "aria": "Castlevania: Aria of Sorrow (USA)"}


def _int(v):
    return int(v, 0) if isinstance(v, str) else int(v)


def check_rom(game, data, layout):
    """PatchError in plain words unless data is the dump the project is built for."""
    g = layout["games"][game]
    if len(data) != _int(g["rom_size"]):
        raise PatchError("the %s file is %d bytes; a dump of %s is %d bytes" % (game, len(data), GAMES[game],
                                                                               _int(g["rom_size"])))
    if hashlib.sha1(data).hexdigest() != g["rom_sha1"]:
        raise PatchError("the %s file is not a clean dump of %s (its SHA-1 is %s, expected %s): another region, a "
                         "modified ROM or a bad dump" % (game, GAMES[game], hashlib.sha1(data).hexdigest(),
                                                         g["rom_sha1"]))


def base_rom(fusion, base_patch, meta):
    """The bundle's Fusion base without a seed's writes: vanilla, or MARS's base patch applied (checked both ways)."""
    fb = meta["fusion_base"]
    if fb["family"] == "vanilla":
        return bytes(fusion)
    if base_patch is None or hashlib.sha1(base_patch).hexdigest() != fb["patch_sha1"]:
        raise PatchError("MARS's base patch m4rs.bps is missing or not the expected file (SHA-1 %s)"
                         % fb["patch_sha1"])
    try:
        return bytes(bps.apply(base_patch, fusion))
    except bps.BpsError as e:
        raise PatchError("MARS's base patch does not apply: %s" % e)


def relocated_aria(aria, relink, layout):
    try:
        sites = reloc_aria.parse_relink(relink, layout["aria_relink_data"])
        return bytes(reloc_aria.relocate(aria, sites, _int(layout["ARIA_DELTA"])))
    except reloc_aria.RelinkError as e:
        raise PatchError("the Aria relocation: %s" % e)


def make_image(fusion, aria, bundle, relink, base_patch, sources, seedspec=None, fusion_base=None, aria_writes=(),
               aria_look=None):
    """aria_writes: [(vanilla Aria address, bytes)], a seed's writes into Aria's data (compose.castle_writes).
    aria_look: the clean Aria with the seed's castle palette (palette.recolour; batch 8), relocated in place of the clean
    one; every guard is still checked against the player's clean bytes."""
    parts, meta = bundlelib.load(bundle)
    L = meta["layout"]
    check_rom("fusion", fusion, L)
    check_rom("aria", aria, L)
    fb = base_rom(fusion, base_patch, meta) if fusion_base is None else bytes(fusion_base)
    if fusion_base is None and seedspec is None and hashlib.sha1(fb).hexdigest() != meta["fusion_base"]["rom_sha1"]:
        raise PatchError("the Fusion base is not the bundle's (SHA-1 %s)" % meta["fusion_base"]["rom_sha1"])
    img = image.place(parts, fb, relocated_aria(aria if aria_look is None else aria_look, relink, L), aria, L)
    image.write_aria(img, aria_writes, L, parts["patches"])
    linked = {s: _int(a) for s, a in meta["seed_symbols"].items()}
    got = {s: a for t in asmtables.symbols(L, sources).values() for s, a in t.items()}
    moved = sorted(s for s in set(linked) | set(got) if linked.get(s) != got.get(s))
    if moved:
        raise PatchError("the seed tables' labels %s are not where the bundle's code reads them (%s): a seed this "
                         "bundle cannot hold" % (", ".join(moved[:6]), ", ".join(
                             "%s 0x%08X/%s" % (s, linked[s], "0x%08X" % got[s] if s in got else "none")
                             for s in moved[:3] if s in linked)))
    im = dict(meta["composition"]["image"])
    if seedspec is not None:
        im["swap_rule"] = seedspec["swap_rule"]
    write_all(img, make_spec(seedspec, im, sources), L)
    return img
