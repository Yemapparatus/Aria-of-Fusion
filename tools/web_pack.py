#!/usr/bin/env python3
"""Pack our Python and its data for the web page's worker (round R3, lane W2; docs/design/m16-web-python.md).

    python3 tools/web_pack.py [--bundle FILE] [--out DIR] [--no-selftest]          (make web-pack)

Writes DIR (default build/web/site/): the page's files as a release serves them.
    web/'s files (the page, lane W1's; worker/rando-worker.js), except web/py/, which goes into the zip
    pyodide/        Pyodide's pinned files (make web-pyodide; third_party/pyodide/manifest.json)
    py/aof-py.zip   what the worker unpacks at /aof, in the repository's own layout (so every module finds its files
                    as on the command line, and the generator's data version is the same): tools/rando/ (every .py and
                    .json), the tools/ modules its patch path imports (TOOLS), the generator's data files
                    (tools/rando/gen/data.py FILES) and fusecv's relink list with their README files, web/py/
                    (aof_web.py), site-packages/ (MARS's patcher, its .py and .json files; frozendict), release/bundle.json
                    (the code bundle, make rando-bundle) and release/m4rs.bps (MARS's base patch)
    py/pack.json    the zip's SHA-256 (the worker checks it), each packed file's, the data version, the scan, the self-test

Checks, each stopping the pack (no py/ is left behind):
  1. No ROM bytes: web/'s files, every packed file, the bundle's binaries (with the bundle's own exemptions) and the
     zip are scanned against both vanilla ROMs by the patcher's rules (tools/rando/patch/romscan.py: 32-byte windows
     at a 32-byte step, found anywhere in the ROM; one-value windows skipped; windows made only of RAM, I/O and video
     addresses skipped and listed: the lead's two exemptions of 2026-11-22). The same rules, one pass per ROM. Pyodide's files
     are scanned in the same pass and what is found is reported by kind (pack.json scan.pyodide_windows), not refused:
     its published release has generic tables (fill, ramps) that some ROM windows equal (m16-web-python.md 4).
  2. Nothing missing: the packed Python builds seed 1 in a separate Python with only the pack, the standard library
     and Pyodide's typing_extensions wheel on its path (python3 -I -S). Its SHA-1 is recorded.
Mutation: AOF_WEB_PACK_MUTATE=plant puts 32 bytes of the Aria ROM into a packed file; check 1 must stop the pack.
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
import pydeps  # noqa: E402
import web_pyodide  # noqa: E402
from rando.gen import data as gen_data  # noqa: E402
from rando.patch import bundle as bundlelib  # noqa: E402
from rando.patch import romscan  # noqa: E402

ROOT = projconfig.ROOT
DEFAULT_BUNDLE = os.path.join("build", "rando", "bundle", "bundle.json")
DEFAULT_OUT = os.path.join("build", "web", "site")
# The tools/ modules the patch path imports at module level (tools/rando/patch/*.py and tools/rando/gen/*.py through
# compose.py, make.py and crossing_ends.py); the self-test (check 2) finds any that is missing
TOOLS = ("aria_doors", "bps", "crossings", "layout", "projconfig", "reloc_aria", "samus_pickups", "soma_pickups",
         "verify_roms", "world_links")
# Other data our Python reads (besides tools/rando/gen/data.py FILES), and the README files that credit what we pack
DATA = ("third_party/fusecv-relink/relink-data.json", "third_party/fusecv-relink/README.md",
        "third_party/fuse-logic/README.md", "third_party/randovania-fusion/README.md",
        # batch 8: the castle palette (our re-encoding of JonataGuitar's recolour; tools/rando/patch/palette.py)
        "third_party/symphony-of-the-colors/symphony-of-the-colors-v1.0-aof.bps",
        "third_party/symphony-of-the-colors/README.md")
MARS_KEEP = (".py", ".json")    # MARS's patcher: its code and the data it reads (not its pictures, palettes, binaries)
ZIP_DATE = (1980, 1, 1, 0, 0, 0)
SELFTEST_SEED = 1


class PackError(Exception):
    pass


def _rel(p):
    return os.path.relpath(p, ROOT)


def _read(p):
    with open(p, "rb") as f:
        return f.read()


def _tree(src, dest, keep):
    """{dest/relpath: bytes} for the files under src whose names end with one of keep (no caches)."""
    out = {}
    for d, dirs, files in os.walk(src):
        dirs[:] = sorted(x for x in dirs if x != "__pycache__")
        for fn in sorted(files):
            if fn.endswith(keep):
                p = os.path.join(d, fn)
                out[dest + "/" + os.path.relpath(p, src).replace(os.sep, "/")] = _read(p)
    return out


def data_of(files):
    """The generator's data version of the packed files (tools/rando/gen/data.py: the data files and the
    placement-deciding sources, every .py file directly in SOURCE_DIRS and SOURCE_FILES)."""
    src = {p: b for p, b in files.items() if p in gen_data.SOURCE_FILES or
           (p.endswith(".py") and p.rsplit("/", 1)[0] in gen_data.SOURCE_DIRS)}
    return gen_data.Data({k: files[rel].decode("utf-8") for k, rel in gen_data.FILES.items()}, src)


def gather(bundle_path, cfg):
    """{path in the zip: bytes}: everything the worker's Python needs, at the repository's own paths."""
    files =_tree(os.path.join(ROOT, "tools", "rando"), "tools/rando", (".py", ".json"))
    for m in TOOLS:
        files["tools/%s.py" % m] = _read(os.path.join(_TOOLS, m + ".py"))
    for rel in list(gen_data.FILES.values()) + list(DATA):
        files[rel] = _read(os.path.join(ROOT, rel))
    files.update(_tree(os.path.join(ROOT, "web", "py"), "web/py", (".py",)))
    mars = projconfig.path(cfg, "MARS_PATCHER")
    if not mars or not os.path.isdir(os.path.join(mars, "src", "mars_patcher")):
        raise PackError("MARS's patcher (config key MARS_PATCHER) is not at %s" % mars)
    files.update(_tree(os.path.join(mars, "src", "mars_patcher"), "site-packages/mars_patcher", MARS_KEEP))
    files["site-packages/mars_patcher.LICENSE"] = _read(os.path.join(mars, "LICENSE"))
    deps = pydeps.target()
    if not pydeps.installed():
        raise PackError("frozendict is not installed (.tools/mars-pydeps; make mars-pydeps, with the lead's approval)")
    files.update(_tree(os.path.join(deps, "frozendict"), "site-packages/frozendict", (".py",)))
    files["site-packages/frozendict.LICENSE"] = _read(os.path.join(deps, "frozendict-2.5.1.dist-info", "licenses",
                                                                   "LICENSE.txt"))
    if not os.path.isfile(bundle_path):
        raise PackError("no code bundle at %s: run `make rando-bundle` first" % _rel(bundle_path))
    files["release/bundle.json"] = _read(bundle_path)
    bp = projconfig.path(cfg, "MARS_BASE_PATCH")
    if not bp or not os.path.isfile(bp):
        raise PackError("MARS's base patch (config key MARS_BASE_PATCH) is missing")
    files["release/m4rs.bps"] = _read(bp)
    want = json.loads(files["release/bundle.json"])["fusion_base"].get("patch_sha1")
    if hashlib.sha1(files["release/m4rs.bps"]).hexdigest() != want:
        raise PackError("MARS's base patch is not the one the bundle was built on (SHA-1 %s)" % want)
    return files


def zip_bytes(files):
    """A zip of files, the same bytes for the same files (sorted names, one date, one mode)."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name in sorted(files):
            zi = zipfile.ZipInfo(name, date_time=ZIP_DATE)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, files[name], compresslevel=9)
    return buf.getvalue()


def scan(blobs, roms, exempt=None):
    """romscan.scan's answer for many blobs with one pass over each ROM: (hits, skipped), each {blob: {rom:
    [offsets]}}. The same rules as romscan.found: WINDOW-byte windows at a WINDOW-byte step, each looked for at every
    offset of the ROM; one-value windows and exempt ranges not looked for; address-only windows found go to skipped."""
    W = romscan.WINDOW
    want = {}
    for name, b in blobs.items():
        ex = (exempt or {}).get(name, ())
        for o in range(0, len(b) - W + 1, W):
            if any(lo < o + W and o < hi for lo, hi in ex):
                continue
            w = bytes(b[o:o + W])
            if w.count(w[0]) == W:
                continue
            want.setdefault(w, []).append((name, o))
    hits, skipped = {}, {}
    for rname, rom in roms.items():
        rom = bytes(rom)
        seen = set()
        for i in range(len(rom) - W + 1):
            w = rom[i:i + W]
            if w in want:
                seen.add(w)
        for w in seen:
            out = skipped if romscan.addresses_only(w) else hits
            for name, o in want[w]:
                out.setdefault(name, {}).setdefault(rname, []).append(o)
    for d in (hits, skipped):
        for per in d.values():
            for offs in per.values():
                offs.sort()
    return hits, skipped


def window_kind(w):
    """What a window is, for the report on Pyodide's windows: "few values" (three byte values or fewer), "ramp8",
    "ramp16", "ramp32" (an arithmetic sequence of bytes, half-words or words: identity and index tables), or
    "other"."""
    if len(set(w)) <= 3:
        return "few values"
    for size in (1, 2, 4):
        v = [int.from_bytes(w[i:i + size], "little") for i in range(0, len(w), size)]
        if all((v[i] - v[0]) % (1 << 8 * size) == i * (v[1] - v[0]) % (1 << 8 * size) for i in range(len(v))):
            return "ramp%d" % (8 * size)
    return "other"


def third_party_windows(found, blobs):
    """Pyodide's windows found in a ROM, by file and kind (a report, not a stop: Pyodide's files are its published
    release, pinned by SHA-256, and these windows are generic tables; m16-web-python.md 4)."""
    out = {}
    for name, per in sorted(found.items()):
        kinds, distinct = {}, set()
        for offs in per.values():
            for o in offs:
                w = blobs[name][o:o + romscan.WINDOW]
                distinct.add(w)
        for w in distinct:
            k = window_kind(w)
            kinds[k] = kinds.get(k, 0) + 1
        out[name] = {"windows": sum(len(o) for o in per.values()), "distinct": len(distinct),
                     "by_rom": {r: len(o) for r, o in sorted(per.items())}, "kinds": dict(sorted(kinds.items()))}
    return out


def scan_blobs(files, zipped, pyodide_dir, bundle, web=None):
    """The blobs check 1 scans, by name, and the bundle's exemptions."""
    blobs = {"site/" + k: v for k, v in (web or {}).items()}
    blobs.update({"py/aof-py.zip:" + k: v for k, v in files.items()})
    blobs["py/aof-py.zip"] = zipped
    for k, v in bundlelib.blobs(bundle).items():
        blobs["release/bundle.json " + k] = v
    for fn in sorted(os.listdir(pyodide_dir)):
        if fn != web_pyodide.STAMP:
            blobs["pyodide/" + fn] = _read(os.path.join(pyodide_dir, fn))
    exempt = {}
    for e in bundle.get("romscan_exempt", []):
        o = int(e["offset"], 16)
        exempt.setdefault("release/bundle.json unit " + e["unit"], []).append((o, o + int(e["bytes"])))
    return blobs, exempt


SELFTEST = r"""
import hashlib, json, sys, time
stage, fusion, aria, seed = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
sys.path[:0] = [stage + "/web/py"] + sys.argv[5:]
import aof_web
t = time.time()
info = json.loads(aof_web.init(stage))
img, out = aof_web.build(open(fusion, "rb").read(), open(aria, "rb").read(), seed=seed)
out = json.loads(out)
used = sorted(m.__file__[len(stage) + 1:] for m in list(sys.modules.values())
              if getattr(m, "__file__", None) and m.__file__.startswith(stage + "/"))
outside = sorted(m.__name__ for m in list(sys.modules.values()) if getattr(m, "__file__", None)
                 and not m.__file__.startswith(stage + "/") and not m.__file__.startswith(sys.base_prefix)
                 and not m.__file__.endswith(".whl/typing_extensions.py"))
print(json.dumps({"ok": out["ok"], "error": out.get("error"), "sha1": out.get("sha1"), "code": out.get("code"),
                  "dataVersion": info["dataVersion"], "seconds": round(time.time() - t, 2), "modules": len(used),
                  "outside": outside}))
"""


def selftest(stage, cfg, wheel):
    """Check 2: seed 1 built by the packed Python alone (python3 -I -S: no site-packages, no user path)."""
    r = subprocess.run([sys.executable, "-I", "-S", "-c", SELFTEST, stage, projconfig.require(cfg, "FUSION_ROM"),
                        projconfig.require(cfg, "ARIA_ROM"), str(SELFTEST_SEED), wheel],
                       capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise PackError("the packed Python does not run on its own:\n%s" % r.stderr[-2000:])
    res = json.loads(r.stdout.strip().splitlines()[-1])
    if not res["ok"]:
        raise PackError("the packed Python did not build seed %d: %s" % (SELFTEST_SEED, res["error"]))
    if res["outside"]:
        raise PackError("the packed Python imported modules from outside the pack: %s" % ", ".join(res["outside"]))
    return res


def web_files():
    """{path in the site: bytes}: web/'s files but web/py/ (packed in the zip), following web/'s links (web/art,
    web/LICENSE.txt name the repository's own)."""
    web = os.path.join(ROOT, "web")
    out = {}
    for d, dirs, fs in os.walk(web, followlinks=True):
        dirs[:] = sorted(x for x in dirs if x != "__pycache__" and not (d == web and x == "py"))
        for fn in sorted(fs):
            src = os.path.join(d, fn)
            out[os.path.relpath(src, web).replace(os.sep, "/")] = _read(src)
    return out


def site_files(out, pyodide_dir, web):
    """web/'s files and Pyodide's into the site."""
    for rel, data in web.items():
        dst = os.path.join(out, *rel.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as f:
            f.write(data)
    os.makedirs(os.path.join(out, "pyodide"))
    for fn in sorted(os.listdir(pyodide_dir)):
        if fn != web_pyodide.STAMP:
            shutil.copyfile(os.path.join(pyodide_dir, fn), os.path.join(out, "pyodide", fn))


def pack(bundle_path, out, do_selftest=True):
    cfg = projconfig.load()
    pm = web_pyodide.manifest()
    if not web_pyodide.fetched(pm):
        raise PackError("Pyodide %s is not fetched: make web-pyodide" % pm["version"])
    pyodide_dir = web_pyodide.target(pm)
    t0 = time.time()
    files = gather(bundle_path, cfg)
    if os.environ.get("AOF_WEB_PACK_MUTATE") == "plant":      # the mutation: 32 of Aria's bytes in a packed file
        with open(projconfig.require(cfg, "ARIA_ROM"), "rb") as f:
            f.seek(0x100000)
            planted = f.read(32)
        k = "tools/rando/gen/data/patcher.json"
        files[k] = files[k] + b" " * (-len(files[k]) % 32) + planted
    zipped = zip_bytes(files)
    bundle = json.loads(files["release/bundle.json"])
    roms = {"fusion": _read(projconfig.require(cfg, "FUSION_ROM")), "aria": _read(projconfig.require(cfg, "ARIA_ROM"))}
    web = web_files()
    blobs, exempt = scan_blobs(files, zipped, pyodide_dir, bundle, web)
    t1 = time.time()
    found, skipped = scan(blobs, roms, exempt)
    t_scan = time.time() - t1
    hits = {k: v for k, v in found.items() if not k.startswith("pyodide/")}
    pyodide_windows = third_party_windows({k: v for k, v in found.items() if k.startswith("pyodide/")}, blobs)
    if hits:
        first = sorted(hits)[0]
        raise PackError("ROM bytes in what the page would ship: %d file(s), first %s (%s)" % (
            len(hits), first, ", ".join("%s at 0x%X" % (r, o[0]) for r, o in sorted(hits[first].items()))))
    out = os.path.abspath(out)
    if not out.startswith(projconfig.BUILD + os.sep):
        raise PackError("refusing to write outside build/: %s" % out)
    stage = os.path.join(os.path.dirname(out), "stage")
    for d in (out, stage):
        shutil.rmtree(d, ignore_errors=True)
    for name, data in files.items():
        p = os.path.join(stage, *name.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)
    st = None
    if do_selftest:
        wheel = os.path.join(pyodide_dir, pm["packages"][0]["file"])
        st = selftest(stage, cfg, wheel)
    site_files(out, pyodide_dir, web)
    os.makedirs(os.path.join(out, "py"))
    with open(os.path.join(out, "py", "aof-py.zip"), "wb") as f:
        f.write(zipped)
    data = data_of(files)
    if st and st["dataVersion"] != data.version:
        raise PackError("the packed Python's data version %s is not the pack's %s" % (st["dataVersion"], data.version))
    info = {"format": "aof-web-pack", "version": 1,
            "pyodide": {"version": pm["version"], "python": pm["python"], "packages": [p["name"] for p in
                                                                                     pm["packages"]]},
            "dataVersion": data.version, "dataTag": data.tag, "generator": gen_data.GENERATOR,
            "zip": {"path": "py/aof-py.zip", "size": len(zipped), "sha256": hashlib.sha256(zipped).hexdigest(),
                    "root": "/aof"},
            "files": {k: hashlib.sha256(v).hexdigest() for k, v in sorted(files.items())},
            "bundle_sha256": hashlib.sha256(files["release/bundle.json"]).hexdigest(),
            "scan": {"roms": sorted(roms), "blobs": len(blobs), "bytes": sum(len(b) for b in blobs.values()),
                     "window": romscan.WINDOW, "hits": 0, "address_windows": skipped,
                     "exempt": bundle.get("romscan_exempt", []), "seconds": round(t_scan, 1),
                     "pyodide_windows": pyodide_windows},
            "selftest": st}
    with open(os.path.join(out, "py", "pack.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1)
    print("web pack: %s (%d files, zip %d bytes, SHA-256 %s); data version %s; no ROM window in %d blobs (%d bytes, "
          "%.1f s); self-test seed %d %s (%.1f s); %.1f s in all"
          % (_rel(out), len(files), len(zipped), info["zip"]["sha256"][:16], data.version, len(blobs),
             info["scan"]["bytes"], t_scan, SELFTEST_SEED, st["sha1"][:8] if st else "skipped",
             st["seconds"] if st else 0, time.time() - t0))
    return info


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--bundle", default=os.path.join(ROOT, DEFAULT_BUNDLE))
    ap.add_argument("--out", default=os.path.join(ROOT, DEFAULT_OUT))
    ap.add_argument("--no-selftest", action="store_true")
    a = ap.parse_args(argv)
    try:
        pack(a.bundle, a.out, not a.no_selftest)
    except PackError as e:
        print("web pack refused: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
