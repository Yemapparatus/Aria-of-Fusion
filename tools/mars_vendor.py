#!/usr/bin/env python3
"""Copy what the web page needs of MARS into third_party/mars/ (round R3, W4; docs/design/m16-web-python.md 9).

    python3 tools/mars_vendor.py            copy, scan, write third_party/mars/MANIFEST.json
    python3 tools/mars_vendor.py check      the copy against its manifest (SHA-256 of every file)

The lead allows MARS's code and data to be copied as far as the project needs, credited, under third_party/mars/
(2026-11-21), each file scanned against both ROMs first. What is copied is what the page's patch path uses: MARS's
patcher's .py and .json files (from the clone named by MARS_PATCHER, mars-patcher-py @ 3a250c8; not its pictures,
palettes or binaries, which that path does not read), its LICENSE, and the release base patch m4rs.bps 0.14.1 (from
MARS_BASE_PATCH, refused unless its SHA-1 is layout.json's). Each file is scanned by romscan's rules (32-byte windows
at a 32-byte step, one-value and address-only windows skipped) against both vanilla ROMs; one window found stops the
copy and nothing is written.
"""
import hashlib
import json
import os
import shutil
import sys

_TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _TOOLS)
import projconfig  # noqa: E402
import web_pack  # noqa: E402

DEST = os.path.join(projconfig.ROOT, "third_party", "mars")
MANIFEST = os.path.join(DEST, "MANIFEST.json")
SOURCE_COMMIT = "3a250c8"          # THIRD-PARTY.md: mars-patcher-py @ 3a250c8
BASE_PATCH = "m4rs.bps"


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def gather(cfg):
    mars = projconfig.path(cfg, "MARS_PATCHER")
    src = os.path.join(mars or "", "src", "mars_patcher")
    if not os.path.isdir(src):
        raise SystemExit("MARS's patcher (config key MARS_PATCHER) is not at %s" % mars)
    head = os.path.join(mars, ".git", "HEAD")
    if os.path.isfile(head):
        with open(head, encoding="ascii") as f:
            h = f.read().strip()
        if h.startswith("ref: ") and os.path.isfile(os.path.join(mars, ".git", h[5:])):
            with open(os.path.join(mars, ".git", h[5:]), encoding="ascii") as f:
                h = f.read().strip()
        if not h.startswith(SOURCE_COMMIT):
            raise SystemExit("the clone is at %s, not mars-patcher-py @ %s" % (h, SOURCE_COMMIT))
    files = web_pack._tree(src, "mars_patcher", web_pack.MARS_KEEP)
    files["LICENSE"] = web_pack._read(os.path.join(mars, "LICENSE"))
    bp = projconfig.path(cfg, "MARS_BASE_PATCH")
    if not bp or not os.path.isfile(bp):
        raise SystemExit("MARS's base patch (config key MARS_BASE_PATCH) is missing")
    files[BASE_PATCH] = web_pack._read(bp)
    with open(os.path.join(projconfig.ROOT, "layout.json"), encoding="utf-8") as f:
        want = json.load(f)["fusion_bases"]["bases"]["mars"]["patch"]["file_sha1"]
    if hashlib.sha1(files[BASE_PATCH]).hexdigest() != want:
        raise SystemExit("the base patch is not MARS 0.14.1's (SHA-1 %s expected)" % want)
    return files


def vendor():
    cfg = projconfig.load()
    files = gather(cfg)
    roms = {"fusion": web_pack._read(projconfig.require(cfg, "FUSION_ROM")),
            "aria": web_pack._read(projconfig.require(cfg, "ARIA_ROM"))}
    hits, skipped = web_pack.scan(files, roms)
    if hits:
        raise SystemExit("ROM bytes in MARS's files: %s" % ", ".join(sorted(hits)))
    keep = {"README.md"}
    if os.path.isdir(DEST):
        for name in os.listdir(DEST):
            if name not in keep:
                p = os.path.join(DEST, name)
                shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    for name, data in files.items():
        p = os.path.join(DEST, *name.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)
    doc = {"comment": "What tools/mars_vendor.py copied from MARS (mars-patcher-py @ %s and the release base patch "
                      "m4rs.bps 0.14.1), each file scanned against both vanilla ROMs by romscan's rules first: "
                      "no window found. See README.md." % SOURCE_COMMIT,
           "source": {"mars-patcher-py": SOURCE_COMMIT, "m4rs.bps": "MARS release 0.14.1 (Randomizer.Patches.zip)"},
           "scan": {"roms": sorted(roms), "window": 32, "hits": 0, "address_windows": skipped},
           "files": {k: _sha(v) for k, v in sorted(files.items())}}
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
        f.write("\n")
    print("third_party/mars: %d files, %d bytes, no ROM window" % (len(files), sum(len(v) for v in files.values())))


def files():
    """{path under third_party/mars: bytes} of the copy, checked against MANIFEST.json."""
    with open(MANIFEST, encoding="utf-8") as f:
        want = json.load(f)["files"]
    out = {}
    for name, sha in want.items():
        b = web_pack._read(os.path.join(DEST, *name.split("/")))
        if _sha(b) != sha:
            raise SystemExit("third_party/mars/%s differs from its manifest" % name)
        out[name] = b
    return out


def main(argv):
    if argv == ["check"]:
        print("third_party/mars: %d files match the manifest" % len(files()))
        return 0
    if argv:
        raise SystemExit(__doc__.split("\n\n")[1])
    vendor()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
