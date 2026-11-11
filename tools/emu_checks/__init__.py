"""Emulator checks, discovered by tools/test_emu.py.

Every module here whose name does not start with "_" is imported, and its CHECKS dict ({"check-name": function})
is merged into the list `python3 tools/test_emu.py` runs (in module-name order, then dict order). A check function
takes no arguments and returns (ok, result_dict); the runner writes result_dict to <out>/<check>/summary.json.
Shared helpers are in _common.py. To add checks, add a module (for example fusion_track.py) with its own CHECKS.
"""
import importlib
import os
import pkgutil


def discover():
    """{check name: (module name, function)} in run order. Duplicate names are an error."""
    checks = {}
    here = os.path.dirname(os.path.abspath(__file__))
    for m in sorted(pkgutil.iter_modules([here]), key=lambda m: m.name):
        if m.name.startswith("_"):
            continue
        mod = importlib.import_module("emu_checks." + m.name)
        for name, fn in getattr(mod, "CHECKS", {}).items():
            if name in checks:
                raise SystemExit("emu check %r is defined in both %s and %s" % (name, checks[name][0], m.name))
            checks[name] = (m.name, fn)
    return checks
