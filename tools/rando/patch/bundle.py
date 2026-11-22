"""The one code bundle (round R2, lane P, step 3; docs/design/m14-patcher.md 4; m14-web.md W0 (b)).

Our GBA code is compiled and linked once per release, by tools/build_combined.py with the randomizer image's
composition and bundle=True. The bundle is the parts tools/rando/patch/image.py place() takes (the units' binaries
at their addresses, the title art, every guarded patch's bytes with its guard, the entry), the addresses the units were
linked with for the seed tables' labels, and what the patcher needs to check and compose a seed's image (layout.json,
the release's crossing records, the ROMs' and the MARS base patch's hashes, the composition). It holds our own code
and data only: no byte of either game (tools/rando/patch/romscan.py checks that). Patching places it with no compiler.

    {"format": "aof-bundle", "version": 1, "layout", "composition", "roms", "fusion_base", "defines",
     "seed_symbols": {label: address}, "release": {"crossings": {"fusion", "aria"}},
     "parts": {"units": [{"name", "base", "data"}], "art", "patches": [...], "entry", "title", "game_code"}}
Binary fields are base64 text, so the bundle is one JSON file the web page can fetch.
"""
import base64
import hashlib

from . import PatchError

FORMAT, VERSION = "aof-bundle", 1


def _b64(b):
    return base64.b64encode(bytes(b)).decode("ascii")


def _unb64(s):
    return base64.b64decode(s.encode("ascii"), validate=True)


def dump(parts, meta):
    """The bundle as a JSON-ready dict from place()'s parts and the build's facts (meta: the other keys)."""
    p = {"units": [{"name": u["name"], "base": "0x%08X" % u["base"], "data": _b64(u["data"]),
                    "sha1": hashlib.sha1(u["data"]).hexdigest()} for u in parts["units"]],
         "art": None if not parts.get("art") else {"base": "0x%08X" % parts["art"]["base"],
                                                   "data": _b64(parts["art"]["data"])},
         "patches": [{"name": x["name"], "engine": x["engine"], "at": "0x%08X" % x["at"],
                      "image_at": "0x%08X" % x["image_at"], "guard": dict(x["guard"]), "data": x["data"].hex()}
                     for x in parts["patches"]],
         "entry": "0x%08X" % parts["entry"]}
    for k in ("title", "game_code"):
        if parts.get(k) is not None:
            p[k] = parts[k]
    out = {"format": FORMAT, "version": VERSION}
    out.update(meta)
    out["parts"] = p
    return out


def load(d):
    """(parts for place(), the bundle dict) from a bundle dict; PatchError if it is not one."""
    if d.get("format") != FORMAT or d.get("version") != VERSION:
        raise PatchError("not a code bundle of version %d (format %r, version %r)" % (VERSION, d.get("format"),
                                                                                      d.get("version")))
    p = d["parts"]
    units = []
    for u in p["units"]:
        data = _unb64(u["data"])
        if hashlib.sha1(data).hexdigest() != u["sha1"]:
            raise PatchError("bundle: unit %s is damaged (its SHA-1 differs)" % u["name"])
        units.append({"name": u["name"], "base": int(u["base"], 16), "data": data})
    parts = {"units": units,
             "art": None if not p.get("art") else {"base": int(p["art"]["base"], 16), "data": _unb64(p["art"]["data"])},
             "patches": [{"name": x["name"], "engine": x["engine"], "at": int(x["at"], 16),
                          "image_at": int(x["image_at"], 16), "guard": x["guard"], "data": bytes.fromhex(x["data"])}
                         for x in p["patches"]],
             "entry": int(p["entry"], 16)}
    for k in ("title", "game_code"):
        if k in p:
            parts[k] = p[k]
    return parts, d


def blobs(d):
    """Every binary of a bundle dict, by name (for the scan against the ROMs)."""
    parts, _ = load(d)
    out = {"unit " + u["name"]: u["data"] for u in parts["units"]}
    if parts["art"]:
        out["art"] = parts["art"]["data"]
    for x in parts["patches"]:
        out["patch " + x["name"]] = x["data"]
    return out
