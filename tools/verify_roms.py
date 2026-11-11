#!/usr/bin/env python3
"""Check both clean ROMs by size and SHA-1 against layout.json.  Usage: python3 tools/verify_roms.py

Exit status 0 if both match, 1 otherwise. Prints hashes only, never ROM bytes.
Other tools call `verified_rom(game)` to get a ROM's bytes after the same check.
"""
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout  # noqa: E402
import projconfig  # noqa: E402

KEYS = {"fusion": "FUSION_ROM", "aria": "ARIA_ROM"}


def check(game, cfg=None, L=None):
    """Return (ok, message, path)."""
    cfg = cfg or projconfig.load()
    L = L or layout.load()
    g = L.games[game]
    p = projconfig.path(cfg, KEYS[game])
    if not p or not os.path.isfile(p):
        return False, "%s: missing ROM at %s (set %s)" % (game, p, KEYS[game]), p
    with open(p, "rb") as f:
        data = f.read()
    sha = hashlib.sha1(data).hexdigest()
    if len(data) != g["rom_size"]:
        return False, "%s: size %d, expected %d (%s)" % (game, len(data), g["rom_size"], p), p
    if sha != g["rom_sha1"]:
        return False, "%s: SHA-1 %s, expected %s (%s)" % (game, sha, g["rom_sha1"], p), p
    return True, "%s: OK  %d bytes  sha1 %s" % (game, len(data), sha), p


def verified_rom(game, cfg=None, L=None):
    """The ROM's bytes, or exit with the reason it is not the expected dump."""
    ok, msg, p = check(game, cfg, L)
    if not ok:
        raise SystemExit("ROM check failed: " + msg)
    with open(p, "rb") as f:
        return f.read()


def main():
    cfg, L = projconfig.load(), layout.load()
    bad = 0
    for game in ("fusion", "aria"):
        ok, msg, _ = check(game, cfg, L)
        print(msg)
        bad += not ok
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
