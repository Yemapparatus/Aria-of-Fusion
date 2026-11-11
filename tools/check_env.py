#!/usr/bin/env python3
"""Report the build environment: Python, the Arm toolchain, the headless runner, the relink list, and the
optional MARS base patch, armips and Node.  Usage: python3 tools/check_env.py

Exit status 1 if anything required is missing. Required: Python >= 3.8, arm-none-eabi-{as,ld,objcopy,gcc},
GBA_RUNNER (for `make test`), ARIA_RELINK_DATA (for `make combined`). ROMs are checked by `make verify-roms`.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projconfig  # noqa: E402


def first_line(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    except OSError as e:
        return None, str(e)
    out = (r.stdout or r.stderr).strip().splitlines()
    return r.returncode, out[0] if out else ""


def main():
    cfg = projconfig.load()
    problems = []

    def row(name, status, detail):
        print("%-22s %-8s %s" % (name, status, detail))

    print("config: %s" % ("config.local.env + environment" if os.path.exists(projconfig.LOCAL_FILE)
                          else "environment only (no config.local.env; see config.example.env)"))

    v = sys.version_info
    if v >= (3, 8):
        row("python3", "ok", sys.version.split()[0])
    else:
        row("python3", "MISSING", "%d.%d is too old; need >= 3.8" % v[:2])
        problems.append("python3")

    tbin = projconfig.path(cfg, "ARM_TOOLCHAIN_BIN")
    for prog in ("as", "ld", "objcopy", "gcc"):
        exe = os.path.join(tbin or "", "arm-none-eabi-" + prog)
        if tbin and os.access(exe, os.X_OK):
            rc, line = first_line([exe, "--version"])
            row("arm-none-eabi-" + prog, "ok" if rc == 0 else "BROKEN", line)
            if rc != 0:
                problems.append(prog)
        else:
            row("arm-none-eabi-" + prog, "MISSING", "%s (set ARM_TOOLCHAIN_BIN)" % exe)
            problems.append(prog)

    runner = projconfig.path(cfg, "GBA_RUNNER")
    if runner and os.access(runner, os.X_OK):
        rc, line = first_line([runner, "--version"])
        row("GBA_RUNNER", "ok" if rc == 0 else "BROKEN", line)
        if rc != 0:
            problems.append("GBA_RUNNER")
    else:
        row("GBA_RUNNER", "MISSING", "%s (set GBA_RUNNER; needed by make test)" % (runner or "unset"))
        problems.append("GBA_RUNNER")

    relink = projconfig.path(cfg, "ARIA_RELINK_DATA")
    if relink and os.path.isfile(relink):
        row("ARIA_RELINK_DATA", "ok", "%s (%d bytes; identity checked by make combined)"
            % (relink, os.path.getsize(relink)))
    else:
        row("ARIA_RELINK_DATA", "MISSING", "%s (set ARIA_RELINK_DATA; needed by make combined)" % (relink or "unset"))
        problems.append("ARIA_RELINK_DATA")

    # Optional: the MARS base patch (only the Fusion base "mars" needs it; vanilla builds and their checks do not).
    import fusion_base
    mp = projconfig.path(cfg, "MARS_BASE_PATCH")
    ok, msg = fusion_base.status("mars", cfg)
    if ok:
        row("MARS_BASE_PATCH", "ok", "%s (SHA-1 and patched ROM match layout.json; make demo-mars, mars-* checks)"
            % os.path.relpath(mp, projconfig.ROOT))
    else:
        row("MARS_BASE_PATCH", "optional", "%s: %s" % (os.path.relpath(mp, projconfig.ROOT) if mp else "unset",
                                                       "missing" if not (mp and os.path.isfile(mp)) else msg))
        print("%-22s %-8s %s" % ("", "", "without it: make demo-mars stops, the mars-* checks are skipped"))

    # Optional: MARS's per-seed patcher and its Python packages (only the seeded Fusion base "mars-demo" needs them).
    import mars_seed
    import pydeps
    try:
        row("MARS_PATCHER", "ok", os.path.relpath(mars_seed.patcher_dir(cfg), projconfig.ROOT))
    except mars_seed.SeedError as e:
        row("MARS_PATCHER", "optional", str(e))
    if pydeps.installed():
        row("mars-pydeps", "ok", "%s (the pinned wheels of third_party/mars-patcher-pydeps/wheels.json)"
            % os.path.relpath(pydeps.target(), projconfig.ROOT))
    else:
        row("mars-pydeps", "optional", "not installed; with the lead's approval: make mars-pydeps")
    ok, msg = fusion_base.status("mars-demo", cfg)
    row("base mars-demo", "ok" if ok else "optional",
        "the seeded MARS ROM builds and matches layout.json (make demo-mars, adventure-mars, mars-open)" if ok
        else "not available here: make demo-mars stops, adventure-mars and mars-open are skipped")

    for key, args in (("ARMIPS", []), ("NODE", ["--version"])):
        p = projconfig.path(cfg, key)
        if p and os.access(p, os.X_OK):
            _, line = first_line([p] + args)
            row(key, "ok", line)
        else:
            row(key, "optional", "%s (not used by any target yet)" % (p or "unset"))

    if problems:
        print("\nmissing or broken: %s" % ", ".join(problems))
        return 1
    print("\nenvironment ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
