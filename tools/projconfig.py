"""Project configuration: where the external tools and inputs live.

Precedence for every key: environment variable > config.local.env (git-ignored) > built-in default.
Relative paths resolve against the repository root, so nothing absolute needs to be committed.
See config.example.env for the keys.
"""
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BUILD = os.path.join(ROOT, "build")
LOCAL_FILE = os.path.join(ROOT, "config.local.env")

DEFAULTS = {
    "FUSION_ROM": "roms/metroid-fusion-usa/Metroid Fusion (USA, Australia).gba",
    "ARIA_ROM": "roms/aria-of-sorrow-usa/Castlevania - Aria of Sorrow (USA).gba",
    "ARM_TOOLCHAIN_BIN": ".tools/arm-gnu-toolchain-14.3.rel1/bin",
    "GBA_RUNNER": "",
    "ARIA_RELINK_DATA": "third_party/fusecv-relink/relink-data.json",
    "ARMIPS": "",
    "NODE": "",
    "MARS_BASE_PATCH": "ref/mars-release-0.14.1/extracted/bin/m4rs.bps",
    "MARS_PATCHER": "ref/mars-patcher-py",
    "EMU_SLOTS": "1",
}

# What each key is for, used in error messages.
PURPOSE = {
    "FUSION_ROM": "clean Metroid Fusion (USA, Australia) ROM",
    "ARIA_ROM": "clean Castlevania: Aria of Sorrow (USA) ROM",
    "ARM_TOOLCHAIN_BIN": "Arm GNU toolchain bin/ directory (arm-none-eabi-*)",
    "GBA_RUNNER": "headless mGBA runner (aos-runner 1.1.0)",
    "ARIA_RELINK_DATA": "fusecv's relink-data.json (default: the copy in third_party/fusecv-relink/)",
    "ARMIPS": "armips assembler",
    "NODE": "Node.js",
    "MARS_BASE_PATCH": "MARS 0.14.1 release base patch m4rs.bps",
    "MARS_PATCHER": "MARS's per-seed patcher, a clone of mars-patcher at the commit THIRD-PARTY.md records",
    "EMU_SLOTS": "how many emulator sessions may run at once on this machine (default 1)",
}


def parse_env_file(path):
    """Read KEY=value lines. Blank lines and # comments are ignored; values are taken literally."""
    out = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                raise SystemExit("%s:%d: expected KEY=value" % (path, n))
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def load(env=None, local_file=LOCAL_FILE):
    """Return the merged configuration as {key: value}, values as strings ('' = unset)."""
    env = os.environ if env is None else env
    cfg = dict(DEFAULTS)
    for k, v in parse_env_file(local_file).items():
        if v:
            cfg[k] = v
    for k in DEFAULTS:
        if env.get(k):
            cfg[k] = env[k]
    return cfg


def path(cfg, key):
    """The configured path for key, absolute (resolved against ROOT), or None if unset."""
    v = cfg.get(key, "")
    if not v:
        return None
    v = os.path.expanduser(v)
    return v if os.path.isabs(v) else os.path.normpath(os.path.join(ROOT, v))


def require(cfg, key, kind="file"):
    """The configured path for key; exit with a clear message if unset or missing."""
    p = path(cfg, key)
    if not p:
        raise SystemExit("%s is not set (%s). Set it in config.local.env or the environment; "
                         "see config.example.env." % (key, PURPOSE.get(key, key)))
    ok = os.path.isdir(p) if kind == "dir" else os.path.isfile(p)
    if not ok:
        raise SystemExit("%s points to a missing %s: %s (%s)" % (key, kind, p, PURPOSE.get(key, key)))
    return p


def tool(cfg, name):
    """Absolute path of arm-none-eabi-<name> in the configured toolchain; exits if missing."""
    p = os.path.join(require(cfg, "ARM_TOOLCHAIN_BIN", "dir"), "arm-none-eabi-" + name)
    if not os.access(p, os.X_OK):
        raise SystemExit("toolchain program missing: %s (check ARM_TOOLCHAIN_BIN)" % p)
    return p


def under_build(p):
    """True if p lies inside build/ (generated output must never land anywhere else)."""
    rp = os.path.realpath(p)
    return rp == os.path.realpath(BUILD) or rp.startswith(os.path.realpath(BUILD) + os.sep)
