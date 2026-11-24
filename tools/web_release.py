#!/usr/bin/env python3
"""The web page's release (round R3, W4; docs/design/m16-web-python.md 9).

    python3 tools/web_release.py [--allow-dirty]          (make web-release: make rando-bundle first)

Writes build/web/release/:
    <version>/       the page for this release, ready to upload: `make web-pack`'s site without web/dev/ (the
                     stand-in builder), with site.js filled in (the release's name, its source archive, where another
                     data version's release is), source.zip (`git archive` of the release commit, for the GPL) and
                     release.json (the commit, the data version, every file's SHA-256, the scan)
    index.html       the address without a version: sends the browser on to <version>/, the seed code kept
    aria-of-fusion-web-<version>.zip   those two, zipped
<version> is the generator's data tag, the four hex digits a seed code carries, so a code names the folder of the
release that made it: the page sends a code of another data version to ../<tag>/ (site.js releaseAddress). Cloudflare
Pages publishes one folder whole, so every release kept online must be in the folder uploaded (the lead's step).

The release's ROM scan: every file of the release, the members of each of our zips unpacked, and the code bundle's
binaries, against both vanilla ROMs by romscan's rules (32-byte windows at a 32-byte step; one-value windows; the
lead's two exemptions of 2026-11-22: the bundle's SIN table by name, windows made only of RAM, I/O and video
addresses). A window in any of our files refuses the release; Pyodide's files, known by the SHA-256s
third_party/pyodide/manifest.json pins, are reported only (the lead, 2026-11-23).
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile

_TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _TOOLS)
import projconfig  # noqa: E402
import web_pack  # noqa: E402
import web_pyodide  # noqa: E402
from rando.patch import bundle as bundlelib  # noqa: E402

ROOT = projconfig.ROOT
OUT = os.path.join(ROOT, "build", "web", "release")
SITE = os.path.join(ROOT, "build", "web", "site")
LEAVE_OUT = ("dev/",)              # the stand-in builder: for development only

SITE_JS = """/* The site's own facts for release %(version)s (commit %(commit)s), written by tools/web_release.py
   (docs/design/m16-web-python.md 9). Nothing here is sent anywhere. */
window.AOF_SITE = {
  // The source of this release (GPL-3.0-or-later): `git archive` of its commit, beside this page.
  source: "source.zip",
  release: %(release)s,
  // A seed code names its data version by four hex digits; each release is the folder of that name beside this one.
  releaseAddress: function (dataVersion) {
    var v = String(dataVersion || "").slice(0, 4).toLowerCase();
    return /^[0-9a-f]{4}$/.test(v) ? "../" + v + "/" : null;
  },
};
"""

INDEX = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Metroidvania: Aria of Fusion Randomizer</title>
<meta http-equiv="refresh" content="0; url=%(version)s/">
<script>location.replace("%(version)s/" + location.hash);</script>
</head>
<body>
<p><a href="%(version)s/">Metroidvania: Aria of Fusion Randomizer, release %(version)s</a></p>
</body>
</html>
"""


class ReleaseError(Exception):
    pass


def git(*args):
    return subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True, check=True).stdout


def release_files(site, version, commit, dirty):
    """{path in the version folder: bytes}."""
    out = {}
    for d, dirs, fs in os.walk(site):
        dirs.sort()
        for fn in sorted(fs):
            rel = os.path.relpath(os.path.join(d, fn), site).replace(os.sep, "/")
            if not rel.startswith(LEAVE_OUT):
                out[rel] = web_pack._read(os.path.join(d, fn))
    name = "%s (commit %s%s)" % (version, commit[:7], ", not committed" if dirty else "")
    out["site.js"] = (SITE_JS % {"version": version, "commit": commit[:7], "release": json.dumps(name)}).encode()
    out["source.zip"] = git("archive", "--format=zip", "--prefix=aria-of-fusion-%s/" % commit[:7], commit)
    return out


def scan_release(files, index, pins, roms):
    """(hits in our files, Pyodide's windows, address windows): every file, our zips' members, the bundle's blobs."""
    blobs, exempt, theirs = {"index.html": index}, {}, set()
    for rel, b in files.items():
        blobs[rel] = b
        if hashlib.sha256(b).hexdigest() in pins:
            theirs.add(rel)
            continue
        if rel.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                for m in z.infolist():
                    if not m.is_dir():
                        blobs[rel + ":" + m.filename] = z.read(m)
    bundle = json.loads(blobs["py/aof-py.zip:release/bundle.json"])
    for k, v in bundlelib.blobs(bundle).items():
        blobs["bundle " + k] = v
    for e in bundle.get("romscan_exempt", []):
        o = int(e["offset"], 16)
        exempt.setdefault("bundle unit " + e["unit"], []).append((o, o + int(e["bytes"])))
    found, skipped = web_pack.scan(blobs, roms, exempt)
    ours = {k: v for k, v in found.items() if k not in theirs}
    pyodide = web_pack.third_party_windows({k: v for k, v in found.items() if k in theirs}, blobs)
    return ours, pyodide, skipped, len(blobs), sum(len(b) for b in blobs.values())


PACK_KEYS = ("dataVersion", "bundle_sha256")    # release.json's keys that name the pack
PACK_FILE = "py/aof-py.zip"                     # our Python and the release's code bundle, packed


def pack_differs(prev, doc):
    """What of the pack differs between the release.json already in a version folder (prev) and this release's
    (doc): the data version, the code bundle (its SHA-256) and the packed Python (py/aof-py.zip, by its SHA-256).
    [] when all three are byte-identical: only the page's own files (html, js, css, the service worker, site.js,
    source.zip) may differ, and the folder may be rebuilt, since its seed codes still build the same images (the
    coordinating session, R2 batch 12: a page fix under the same data tag). Anything else is refused."""
    out = [k for k in PACK_KEYS if prev.get(k) != doc.get(k)]
    if (prev.get("files") or {}).get(PACK_FILE) != (doc.get("files") or {}).get(PACK_FILE):
        out.append(PACK_FILE)
    return out


def release(allow_dirty=False):
    t0 = time.time()
    dirty = bool(git("status", "--porcelain", "--untracked-files=no").strip())
    if dirty and not allow_dirty:
        raise ReleaseError("the tree has changes not committed: a release is made from a commit (its source.zip is "
                           "that commit); commit first, or --allow-dirty for a trial")
    commit = git("rev-parse", "HEAD").decode().strip()
    info = web_pack.pack(os.path.join(ROOT, web_pack.DEFAULT_BUNDLE), SITE)
    version = info["dataTag"]
    files = release_files(SITE, version, commit, dirty)
    index = (INDEX % {"version": version}).encode()
    pm = web_pyodide.manifest()
    pins = {v["sha256"] for v in pm["core"].values()} | {p["sha256"] for p in pm["packages"]}
    cfg = projconfig.load()
    roms = {"fusion": web_pack._read(projconfig.require(cfg, "FUSION_ROM")),
            "aria": web_pack._read(projconfig.require(cfg, "ARIA_ROM"))}
    if os.environ.get("AOF_WEB_RELEASE_MUTATE") == "plant":       # the mutation: 32 of Aria's bytes in a page file
        files["style.css"] = files["style.css"] + b" " * (-len(files["style.css"]) % 32) + roms["aria"][0x100000:
                                                                                                    0x100020]
    t1 = time.time()
    ours, pyodide, skipped, nblobs, nbytes = scan_release(files, index, pins, roms)
    t_scan = time.time() - t1
    if ours:
        first = sorted(ours)[0]
        raise ReleaseError("ROM bytes in the release: %d file(s), first %s (%s)" % (
            len(ours), first, ", ".join("%s at 0x%X" % (r, o[0]) for r, o in sorted(ours[first].items()))))
    doc = {"format": "aof-web-release", "version": 1, "release": version, "commit": commit, "dirty": dirty,
           "dataVersion": info["dataVersion"], "dataTag": version, "generator": info["generator"],
           "pyodide": info["pyodide"], "bundle_sha256": info["bundle_sha256"],
           "selftest": {k: info["selftest"][k] for k in ("sha1", "code")} if info["selftest"] else None,
           "files": {k: hashlib.sha256(v).hexdigest() for k, v in sorted(files.items())},
           "scan": {"roms": sorted(roms), "blobs": nblobs, "bytes": nbytes, "hits": 0, "seconds": round(t_scan, 1),
                    "pyodide_windows": pyodide,
                    "address_windows": {k: v for k, v in skipped.items() if not k.startswith("pyodide/")}}}
    files["release.json"] = (json.dumps(doc, indent=1) + "\n").encode()
    vdir = os.path.join(OUT, version)
    old = os.path.join(vdir, "release.json")
    page_changed = None
    if os.path.isfile(old):            # a release already here under this tag: it must make the same images
        with open(old, encoding="utf-8") as f:
            prev = json.load(f)
        differs = pack_differs(prev, doc)
        if differs:
            raise ReleaseError("release %s (commit %s) is already in %s, and this one's pack differs (%s): its seed "
                               "codes would build other images here. Old codes must keep their images "
                               "(m16-web-python.md 10, question 2); only the page's own files may change under a tag" % (
                                   version, prev["commit"][:7], os.path.relpath(vdir, ROOT), ", ".join(differs)))
        page_changed = sorted(k for k, h in doc["files"].items() if prev.get("files", {}).get(k) != h)
    shutil.rmtree(vdir, ignore_errors=True)
    for rel, b in files.items():
        p = os.path.join(vdir, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(b)
    with open(os.path.join(OUT, "index.html"), "wb") as f:
        f.write(index)
    zipped = web_pack.zip_bytes(dict({"index.html": index}, **{version + "/" + k: v for k, v in files.items()}))
    zpath = os.path.join(OUT, "aria-of-fusion-web-%s.zip" % version)
    with open(zpath, "wb") as f:
        f.write(zipped)
    size = sum(len(b) for b in files.values())
    if page_changed is not None:
        print("web release %s rebuilt over the release of commit %s: the same pack; the page's files changed: %s" % (
            version, prev["commit"][:7], ", ".join(page_changed) or "none"))
    print("web release %s (commit %s%s): %s, %d files, %.1f MB; %s, %.1f MB; largest file %s (%.1f MB); no ROM window "
          "in our files (%d blobs, %.1f MB, %.1f s); Pyodide's windows reported; %.1f s in all" % (
              version, commit[:7], ", not committed" if dirty else "", os.path.relpath(vdir, ROOT), len(files),
              size / 1e6, os.path.relpath(zpath, ROOT), len(zipped) / 1e6, max(files, key=lambda k: len(files[k])),
              max(len(b) for b in files.values()) / 1e6, nblobs, nbytes / 1e6, t_scan, time.time() - t0))
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--allow-dirty", action="store_true")
    a = ap.parse_args(argv)
    try:
        release(a.allow_dirty)
    except (ReleaseError, web_pack.PackError) as e:
        print("web release refused: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
