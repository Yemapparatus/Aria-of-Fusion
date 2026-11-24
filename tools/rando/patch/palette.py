"""The castle palette setting (batch 8, lane P; docs/design/m14-patcher.md 13): a recolour applied to the clean Aria
before its relocation. Cosmetic: it decides nothing of the seed's placement (tools/rando/gen/settings.py COSMETIC).

    PALETTES                       {setting value: its facts}: "aria" (Aria's own, the default) and "symphony"
    recolour(aria, value, files)   the clean Aria with the recolour (bytes); files: {value: the patch file's bytes}
    credit(value)                  the line the spoiler and the page give it (None for Aria's own)

The patch is our re-encoding of JonataGuitar's "Symphony of the Colors" v1.0 (third_party/symphony-of-the-colors/,
tools/palette_reencode.py): applied by tools/bps.py, which checks the source's, the target's and its own CRC32s.
Soma's colours on the station follow it: the Soma unit reads his palette from the image's Aria.
"""
import hashlib
import os
import sys
import zlib

_TOOLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import bps  # noqa: E402

from . import PatchError  # noqa: E402

DEFAULT = "aria"
PALETTES = {
    "aria": {"label": "Aria's own", "file": None},
    "symphony": {"label": "Symphony of the Colors v1.0 by JonataGuitar",
                 "file": "third_party/symphony-of-the-colors/symphony-of-the-colors-v1.0-aof.bps",
                 "credit": "Symphony of the Colors v1.0 by JonataGuitar, re-encoded for this project (the same "
                           "colours)",
                 "target_crc32": 0x00D0FDDF},
}


def value_of(spec):
    return (spec.get("settings") or {}).get("castle_palette", DEFAULT)


def credit(value):
    return PALETTES[value].get("credit")


def recolour(aria, value, files=None):
    """The clean Aria with recolour `value`; Aria's own needs no file."""
    if value not in PALETTES:
        raise PatchError("unknown castle palette %r (have %s)" % (value, ", ".join(PALETTES)))
    if PALETTES[value]["file"] is None:
        return bytes(aria)
    patch = (files or {}).get(value)
    if patch is None:
        raise PatchError("the castle palette %s needs its patch file (%s)" % (value, PALETTES[value]["file"]))
    try:
        out = bytes(bps.apply(patch, aria))
    except bps.BpsError as e:
        raise PatchError("the castle palette %s does not apply: %s" % (value, e))
    if zlib.crc32(out) & 0xFFFFFFFF != PALETTES[value]["target_crc32"]:
        raise PatchError("the castle palette %s gives another ROM than its author's" % value)
    return out


def read_files(root):
    """{value: bytes} of every palette's file under the repository (or the web pack's) root; missing ones left out."""
    out = {}
    for v, p in PALETTES.items():
        if p["file"] and os.path.isfile(os.path.join(root, p["file"])):
            with open(os.path.join(root, p["file"]), "rb") as f:
                out[v] = f.read()
    return out


def sha256(data):
    return hashlib.sha256(data).hexdigest()
