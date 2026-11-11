#!/usr/bin/env python3
"""Fetch the pinned Python packages that MARS's per-seed patcher needs (standard library only).

    python3 tools/pydeps.py status     what is pinned and whether it is installed
    python3 tools/pydeps.py install    download the pinned wheels from PyPI and unpack them (asks nothing: run it only
                                       with the lead's approval; `make mars-pydeps` is the same)

The pins are in third_party/mars-patcher-pydeps/wheels.json: one wheel file per package, by name, size and SHA-256.
install() asks PyPI's JSON API where that exact file is, downloads it into build/pydeps/, and refuses it unless size
and SHA-256 match the pin; only then is it unpacked into the target folder (.tools/mars-pydeps/, git-ignored), which
is emptied first. Nothing else is downloaded: there is no dependency resolution, so a package that is not pinned is
never fetched. Nothing from these packages is committed or built into an image.
"""
import hashlib
import json
import os
import shutil
import sys
import urllib.request
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projconfig  # noqa: E402

PINS = os.path.join(projconfig.ROOT, "third_party", "mars-patcher-pydeps", "wheels.json")
AGENT = "python-wheel-fetch"
STAMP = "installed.json"


def pins():
    with open(PINS, encoding="utf-8") as f:
        return json.load(f)


def target(p=None):
    return os.path.normpath(os.path.join(projconfig.ROOT, (p or pins())["target"]))


def installed(p=None):
    """True if the target folder holds exactly the pinned wheels (by the stamp install() writes)."""
    p = p or pins()
    try:
        with open(os.path.join(target(p), STAMP), encoding="utf-8") as f:
            got = json.load(f)
    except (OSError, ValueError):
        return False
    return got == {w["file"]: w["sha256"] for w in p["wheels"]}


def _get(url, limit):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise SystemExit("refusing %s: larger than expected" % url)
    return data


def _unpack(wheel_path, dest):
    with zipfile.ZipFile(wheel_path) as z:
        for m in z.infolist():
            name = m.filename
            if name.startswith("/") or ".." in name.split("/") or "\\" in name:
                raise SystemExit("refusing %s: unsafe member name %r" % (os.path.basename(wheel_path), name))
        z.extractall(dest)


def install():
    p = pins()
    cache = os.path.join(projconfig.BUILD, "pydeps")
    os.makedirs(cache, exist_ok=True)
    fetched = []
    for w in p["wheels"]:
        path = os.path.join(cache, w["file"])
        if not (os.path.isfile(path) and hashlib.sha256(open(path, "rb").read()).hexdigest() == w["sha256"]):
            meta = json.loads(_get("https://pypi.org/pypi/%s/%s/json" % (w["name"], w["version"]), 4 << 20))
            urls = [u["url"] for u in meta["urls"] if u["filename"] == w["file"]]
            if len(urls) != 1 or not urls[0].startswith("https://files.pythonhosted.org/"):
                raise SystemExit("%s %s: PyPI does not list the pinned file %s" % (w["name"], w["version"], w["file"]))
            data = _get(urls[0], w["size"])
            sha = hashlib.sha256(data).hexdigest()
            if len(data) != w["size"] or sha != w["sha256"]:
                raise SystemExit("%s: downloaded file does not match the pin (size %d, sha256 %s)"
                                 % (w["file"], len(data), sha))
            with open(path, "wb") as f:
                f.write(data)
        fetched.append(path)
    dest = target(p)
    if os.path.realpath(dest) == os.path.realpath(projconfig.ROOT) or not os.path.realpath(dest).startswith(
            os.path.realpath(os.path.join(projconfig.ROOT, ".tools")) + os.sep):
        raise SystemExit("refusing to install outside .tools/: %s" % dest)
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    for path in fetched:
        _unpack(path, dest)
    with open(os.path.join(dest, STAMP), "w", encoding="utf-8") as f:
        json.dump({w["file"]: w["sha256"] for w in p["wheels"]}, f, indent=1)
    print("installed %d packages (%d bytes of wheels) into %s"
          % (len(fetched), sum(w["size"] for w in p["wheels"]), os.path.relpath(dest, projconfig.ROOT)))


def main(argv):
    if argv == ["install"]:
        install()
        return 0
    if argv == ["status"]:
        p = pins()
        for w in p["wheels"]:
            print("%-26s %-10s %-14s %s" % (w["name"], w["version"], w["licence"], w["file"]))
        print("target: %s (%s)" % (os.path.relpath(target(p), projconfig.ROOT),
                                   "installed" if installed(p) else "not installed: make mars-pydeps"))
        return 0 if installed(p) else 1
    raise SystemExit(__doc__.split("\n\n")[1])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
