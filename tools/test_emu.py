#!/usr/bin/env python3
"""Emulator checks for the combined image (headless runner, one run at a time).

    python3 tools/test_emu.py [--out DIR] [CHECK ...]      (default: every discovered check)
    python3 tools/test_emu.py --list

Checks live in tools/emu_checks/: every module there (not starting with "_") contributes a CHECKS dict, so each
track adds its own file. Each check builds the image variants it needs under <out>/images/ and writes screenshots,
dumps and summary.json to <out>/<check>/. --out defaults to build/test; use your own folder (inside build/) when
someone else may be running checks at the same time. Every runner session is killed after 60 s of wall time.
--jobs N runs the checks in N processes at once; it only helps when the configuration allows that many emulator
sessions (EMU_SLOTS, default 1).

A check may return ok = None: it could not run here (e.g. the MARS checks without the local MARS patch). It is
printed as SKIP with the reason and does not fail the run; its summary.json says why.
"""
import argparse
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emu  # noqa: E402
import emu_checks  # noqa: E402
import projconfig  # noqa: E402
import verify_roms  # noqa: E402
from emu_checks import _common  # noqa: E402


def run_jobs(out, names, jobs):
    """Run the checks in `jobs` child processes, each with its own image folder (<out>/images-j<i>), so no two
    build the same variant into the same place. Results stay in <out>/<check>/. Lines are printed as they come."""
    import subprocess
    import threading
    groups = [names[i::jobs] for i in range(jobs)]
    lock = threading.Lock()
    codes = [None] * jobs

    def run(i):
        cmd = [sys.executable, os.path.abspath(__file__), "--out", out,
               "--images-dir", os.path.join(out, "images-j%d" % i)] + groups[i]
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in p.stdout:
            with lock:
                sys.stdout.write(line)
                sys.stdout.flush()
        codes[i] = p.wait()

    threads = [threading.Thread(target=run, args=(i,)) for i in range(jobs)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return 1 if any(codes) else 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=os.path.join(projconfig.BUILD, "test"))
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--jobs", type=int, default=1,
                    help="run the checks in this many processes at once (each needs a free emulator slot: "
                         "EMU_SLOTS in the configuration)")
    ap.add_argument("--images-dir", default=None, help=argparse.SUPPRESS)
    ap.add_argument("checks", nargs="*")
    a = ap.parse_args(argv)
    checks = emu_checks.discover()
    if a.list:
        for n, (mod, fn) in checks.items():
            print("%-24s %s" % (n, mod))
        return 0
    if not projconfig.under_build(a.out):
        raise SystemExit("--out must be inside build/")
    names = a.checks or list(checks)
    for n in names:
        if n not in checks:
            raise SystemExit("unknown check %r (choose from %s)" % (n, ", ".join(checks)))
    projconfig.require(projconfig.load(), "GBA_RUNNER")
    for game in ("fusion", "aria"):
        verify_roms.verified_rom(game)
    if a.jobs > 1 and len(names) > 1:
        return run_jobs(a.out, names, min(a.jobs, len(names)))
    _common.set_out(a.out)
    if a.images_dir:
        if not projconfig.under_build(a.images_dir):
            raise SystemExit("--images-dir must be inside build/")
        _common.set_images(a.images_dir)
    failed, skipped = [], []
    for n in names:
        # Start from an empty output dir: a run that dies before a checkpoint must not be diffed against
        # dumps left over from an earlier run (that would report a clean diff for a run that never got there).
        d = os.path.join(a.out, n)
        shutil.rmtree(d, ignore_errors=True)
        try:
            ok, res = checks[n][1]()
        except (emu.RunnerError, RuntimeError) as e:
            ok, res = False, {"error": str(e)}
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "summary.json"), "w") as f:
            json.dump(res, f, indent=1)
        if ok is None:
            skipped.append(n)
            print("SKIP %s  (%s)" % (n, res.get("skipped", "no reason given")))
            continue
        print("%s %s  (details: %s)" % ("PASS" if ok else "FAIL", n,
                                        os.path.relpath(os.path.join(d, "summary.json"), projconfig.ROOT)))
        if not ok:
            failed.append(n)
    if skipped:
        print("%d check(s) skipped: %s" % (len(skipped), ", ".join(skipped)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
