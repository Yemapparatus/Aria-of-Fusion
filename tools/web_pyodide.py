#!/usr/bin/env python3
"""Fetch the pinned Pyodide release files for the web page (round R3, lane W2; docs/design/m16-web-python.md).

    python3 tools/web_pyodide.py fetch     download what third_party/pyodide/manifest.json pins (make web-pyodide)
    python3 tools/web_pyodide.py status    whether build/web-pyodide/<version>/ holds exactly the pinned files

The pin (third_party/pyodide/manifest.json) names one archive (npm's package of the release: the core files the page
serves, and the same files Node loads for the headless check) and the release's packages our patch path imports, each
by URL, size and SHA-256. fetch() downloads each into build/web-pyodide/download/ unless a file with that SHA-256 is
already there, refuses any whose size or SHA-256 differs, and only then writes the pinned core files and packages into
build/web-pyodide/<version>/ (emptied first), each checked again against its own SHA-256. Nothing else is downloaded
and nothing of Pyodide is committed. Approved by the lead (2026-11-21, "Pyodide: approved"; R3 started 2026-11-23).
"""
import hashlib
import io
import json
import os
import shutil
import sys
import tarfile
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projconfig  # noqa: E402

MANIFEST = os.path.join(projconfig.ROOT, "third_party", "pyodide", "manifest.json")
CACHE = os.path.join(projconfig.BUILD, "web-pyodide", "download")
AGENT = "release-file-fetch"
STAMP = "fetched.json"
ARCHIVE_PREFIX = "package/"      # npm's tarballs hold the package under package/


def manifest():
    with open(MANIFEST, encoding="utf-8") as f:
        return json.load(f)


def target(m=None):
    """build/web-pyodide/<version>/: the core files and the packages' wheels, as the page serves them."""
    return os.path.join(projconfig.BUILD, "web-pyodide", (m or manifest())["version"])


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _stamp(m):
    return {"version": m["version"], "core": {k: v["sha256"] for k, v in sorted(m["core"].items())},
            "packages": {p["file"]: p["sha256"] for p in m["packages"]}}


def fetched(m=None):
    """True if target() holds exactly the pinned files (by the stamp fetch() writes and each file's SHA-256)."""
    m = m or manifest()
    d = target(m)
    try:
        with open(os.path.join(d, STAMP), encoding="utf-8") as f:
            if json.load(f) != _stamp(m):
                return False
    except (OSError, ValueError):
        return False
    want = dict((k, v["sha256"]) for k, v in m["core"].items())
    want.update((p["file"], p["sha256"]) for p in m["packages"])
    for name, sha in want.items():
        try:
            with open(os.path.join(d, name), "rb") as f:
                if _sha(f.read()) != sha:
                    return False
        except OSError:
            return False
    return True


def _get(url, size):
    if not url.startswith("https://"):
        raise SystemExit("refusing %s: not https" % url)
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read(size + 1)
    if len(data) != size:
        raise SystemExit("refusing %s: %d bytes, the pin says %d" % (url, len(data), size))
    return data


def _download(url, size, sha, name):
    """The pinned file's bytes: from the cache if it holds them, else downloaded and checked."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if os.path.isfile(path):
        with open(path, "rb") as f:
            data = f.read()
        if _sha(data) == sha:
            return data
    data = _get(url, size)
    if _sha(data) != sha:
        raise SystemExit("refusing %s: SHA-256 %s, the pin says %s" % (url, _sha(data), sha))
    with open(path, "wb") as f:
        f.write(data)
    return data


def fetch():
    m = manifest()
    a = m["archive"]
    tgz = _download(a["url"], a["size"], a["sha256"], os.path.basename(a["url"]))
    core = {}
    with tarfile.open(fileobj=io.BytesIO(tgz), mode="r:gz") as t:
        for name, pin in m["core"].items():
            member = t.getmember(ARCHIVE_PREFIX + name)
            if not member.isfile():
                raise SystemExit("refusing the archive: %s is not a plain file" % name)
            data = t.extractfile(member).read()
            if len(data) != pin["size"] or _sha(data) != pin["sha256"]:
                raise SystemExit("refusing the archive's %s: size %d, SHA-256 %s; the pin says %d, %s"
                                 % (name, len(data), _sha(data), pin["size"], pin["sha256"]))
            core[name] = data
    pkgs = {p["file"]: _download(p["url"], p["size"], p["sha256"], p["file"]) for p in m["packages"]}
    dest = target(m)
    if not os.path.realpath(dest).startswith(os.path.realpath(projconfig.BUILD) + os.sep):
        raise SystemExit("refusing to write outside build/: %s" % dest)
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    for name, data in list(core.items()) + list(pkgs.items()):
        with open(os.path.join(dest, name), "wb") as f:
            f.write(data)
    with open(os.path.join(dest, STAMP), "w", encoding="utf-8") as f:
        json.dump(_stamp(m), f, indent=1)
    total = sum(len(d) for d in core.values()) + sum(len(d) for d in pkgs.values())
    print("Pyodide %s (Python %s, %s): %d files, %d bytes, each checked by SHA-256 -> %s"
          % (m["version"], m["python"], m["licence"], len(core) + len(pkgs), total,
             os.path.relpath(dest, projconfig.ROOT)))


def main(argv):
    if argv == ["fetch"]:
        m = manifest()
        if fetched(m):
            print("Pyodide %s: already fetched and checked (%s)" % (m["version"],
                                                                     os.path.relpath(target(m), projconfig.ROOT)))
            return 0
        fetch()
        return 0 if fetched() else 1
    if argv == ["status"]:
        m = manifest()
        ok = fetched(m)
        print("Pyodide %s (Python %s): %s" % (m["version"], m["python"], "fetched and checked" if ok
                                              else "not fetched: make web-pyodide"))
        return 0 if ok else 1
    raise SystemExit(__doc__.split("\n\n")[1])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
