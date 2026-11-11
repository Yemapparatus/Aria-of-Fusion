#!/usr/bin/env python3
"""Fusion bases: which Fusion ROM the combined image is built on (layout.json "fusion_bases").

    python3 tools/fusion_base.py list              # the bases, and whether each one is available here
    python3 tools/fusion_base.py check [BASE ...]  # exit 1 unless every named base (default: all) is available
    python3 tools/fusion_base.py write BASE OUT    # write that base's Fusion ROM to OUT (inside build/ only)

"vanilla" is the verified Fusion ROM itself. Every other base is that ROM with a patch applied at build time: MARS's
release base patch m4rs.bps through tools/bps.py (patch format "bps"), or that patch plus a seed's data written by
MARS's own per-seed patcher through tools/mars_seed.py (format "mars-patcher"; the seed is a file in seeds/). The
patch is a local file named by a configuration key (config.example.env); it is never committed. It is accepted only if its SHA-1 is the one layout.json records, and the
patched ROM only if its size and SHA-1 are the recorded ones, so a different download, a different release or a
different ROM stops the build with a message instead of building on unknown bytes.

A base has a "family" (vanilla or mars) and build defines (AOF_FUSION_MARS=1 for the mars family) that the hook units
use to choose code paths; guards and engine symbols per base are data in each unit's patches.json and symbols.txt
(tools/patchspec.py, tools/units.py). A base may say "like": another base whose guards and symbols it uses (a seeded
MARS ROM has the code of the bare MARS base); like() gives that name, and every guard is still checked against the
base's own bytes. Prints hashes and sizes only, never ROM or patch bytes.
"""
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bps  # noqa: E402
import layout  # noqa: E402
import projconfig  # noqa: E402
import verify_roms  # noqa: E402

VANILLA = "vanilla"


class BaseError(RuntimeError):
    pass


def table(L=None):
    L = L or layout.load()
    fb = L.raw.get("fusion_bases") or {"default": VANILLA, "bases": {VANILLA: {"family": VANILLA}}}
    return fb


def names(L=None):
    return list(table(L)["bases"])


def default(L=None):
    return table(L).get("default", VANILLA)


def info(name, L=None):
    """The layout.json record of a base (with its name); BaseError if there is none."""
    bases = table(L)["bases"]
    if name not in bases:
        raise BaseError("unknown Fusion base %r (choose from %s)" % (name, ", ".join(bases)))
    rec = dict(bases[name], name=name)
    rec.setdefault("family", VANILLA if name == VANILLA else name)
    rec.setdefault("defines", {})
    rec.setdefault("like", name)
    if rec["like"] not in bases:
        raise BaseError("layout.json: Fusion base %r is like unknown base %r" % (name, rec["like"]))
    if name != VANILLA and not rec.get("patch"):
        raise BaseError("layout.json: Fusion base %r has no patch record" % name)
    return rec


def defines(name, L=None):
    """{NAME: int} build defines of a base (none for vanilla)."""
    return {k: int(v, 0) if isinstance(v, str) else int(v) for k, v in info(name, L)["defines"].items()}


def family(name, L=None):
    return info(name, L)["family"]


def like(name, L=None):
    """The base whose guards (patches.json) and base= symbol lines this base uses: itself unless it says "like"."""
    return info(name or default(L), L)["like"]


def data_names(L=None):
    """The bases that patches.json and symbols.txt may name: those that are not "like" another base."""
    return [n for n in names(L) if like(n, L) == n]


def patch_path(name, cfg=None, L=None):
    """Absolute path of the base's patch file from the configuration, or None (vanilla, or the key is unset)."""
    rec = info(name, L)
    if name == VANILLA:
        return None
    cfg = cfg or projconfig.load()
    return projconfig.path(cfg, rec["patch"]["config_key"])


def rom(name=None, cfg=None, L=None):
    """The Fusion ROM of a base, as bytes. Raises BaseError saying exactly what is missing or wrong."""
    L = L or layout.load()
    cfg = cfg or projconfig.load()
    name = name or default(L)
    rec = info(name, L)
    if name == VANILLA:
        return verify_roms.verified_rom("fusion", cfg, L)
    pr = rec["patch"]
    key = pr["config_key"]
    p = projconfig.path(cfg, key)
    if not p or not os.path.isfile(p):
        raise BaseError("Fusion base %r needs the %s (config key %s), not found at %s. Set %s in "
                        "config.local.env or the environment (config.example.env); the vanilla base does not need it."
                        % (name, projconfig.PURPOSE.get(key, "base patch"), key,
                           os.path.relpath(p, projconfig.ROOT) if p else "(unset)", key))
    with open(p, "rb") as f:
        patch = f.read()
    sha = hashlib.sha1(patch).hexdigest()
    if sha != pr["file_sha1"]:
        raise BaseError("Fusion base %r: %s has SHA-1 %s, layout.json expects %s (a different file or release)"
                        % (name, key, sha, pr["file_sha1"]))
    fmt = pr.get("format", "bps")
    vanilla = verify_roms.verified_rom("fusion", cfg, L)
    if fmt == "bps":
        try:
            out = bps.apply(patch, vanilla)
        except bps.BpsError as e:
            raise BaseError("Fusion base %r: %s does not apply: %s" % (name, key, e))
    elif fmt == "mars-patcher":
        import mars_seed
        seed = os.path.join(projconfig.ROOT, pr["seed"])
        # One output file per process: several builds may run at the same time (checks in parallel).
        out_path = os.path.join(projconfig.BUILD, "mars-seed", name, "fusion-%d.gba" % os.getpid())
        try:
            out = mars_seed.build(seed, out_path, cfg)
        except (mars_seed.SeedError, OSError, ValueError) as e:
            raise BaseError("Fusion base %r: %s" % (name, e))
        finally:
            for leftover in (out_path, os.path.splitext(out_path)[0] + ".patch-data.json"):
                try:
                    os.remove(leftover)
                except OSError:
                    pass
    else:
        raise BaseError("Fusion base %r: patch format %r is not supported" % (name, fmt))
    sha = hashlib.sha1(out).hexdigest()
    if len(out) != int(pr["result_size"]) or sha != pr["result_sha1"]:
        raise BaseError("Fusion base %r: the patched ROM is %d bytes with SHA-1 %s, layout.json expects %d bytes "
                        "with %s%s" % (name, len(out), sha, int(pr["result_size"]), pr["result_sha1"],
                                       " (if the seed file was changed on purpose, record the new SHA-1 in "
                                       "layout.json)" if fmt == "mars-patcher" else ""))
    if len(out) != L.games["fusion"]["size"]:
        raise BaseError("Fusion base %r does not fit Fusion's region" % name)
    return out


def status(name, cfg=None, L=None):
    """(available, message) for one base, without raising."""
    try:
        r = rom(name, cfg, L)
    except BaseError as e:
        return False, str(e)
    except SystemExit as e:         # verify_roms: the Fusion ROM itself is missing or wrong
        return False, str(e)
    return True, "%s: OK  %d bytes  sha1 %s" % (name, len(r), hashlib.sha1(r).hexdigest())


def main(argv):
    L = layout.load()
    if argv[:1] == ["list"] or not argv:
        for n in names(L):
            ok, msg = status(n, L=L)
            print("%-10s %-8s family %-8s %s" % (n, "ok" if ok else "missing", family(n, L),
                                                "(default)" if n == default(L) else ""))
            if not ok:
                print("         " + msg)
        return 0
    if argv[0] == "check":
        bad = 0
        for n in argv[1:] or names(L):
            ok, msg = status(n, L=L)
            print(msg)
            bad += not ok
        return 1 if bad else 0
    if argv[0] == "write" and len(argv) == 3:
        if not projconfig.under_build(argv[2]):
            raise SystemExit("refusing to write outside build/: %s" % argv[2])
        try:
            data = rom(argv[1], L=L)
        except BaseError as e:
            raise SystemExit("fusion_base: %s" % e)
        os.makedirs(os.path.dirname(os.path.abspath(argv[2])), exist_ok=True)
        with open(argv[2], "wb") as f:
            f.write(data)
        print("wrote %s (%d bytes, sha1 %s)" % (argv[2], len(data), hashlib.sha1(data).hexdigest()))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
