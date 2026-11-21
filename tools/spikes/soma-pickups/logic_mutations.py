#!/usr/bin/env python3
"""Lane P, round 6 (m8-soma-pickups.md 39, 40, 44): the logic's round-6 rules broken one at a time, each run against
tools/tests/test_soma_logic.py; every mutation must make at least one test fail.

    python3 tools/spikes/soma-pickups/logic_mutations.py [NAME ...]     (default: all)

  mantle    Killer Mantle kills no Powamp (powamp_killed without the kit's 'mantle')
  nowall    a Powamp is no wall (POWAMP_UP 0)
  above     the cape meets a Powamp from above its foot too (MANTLE_ROWS -2..2)
  nocharge  the charged swing is not his charge beam (CHARGED_SWING another thing)
  slipfloor an unfrozen Powamp is a floor again (the walk's `slip` dropped: round 6's first build)
  noplatform a frozen Powamp is no platform (its cells `slip` as if unfrozen)
  norest    Cockatrice never freezes a Powamp at rest (powamp_frozen_at_rest False)

No ROMs needed; nothing written.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "tests"))

import soma_logic as L  # noqa: E402

ORIG = L.powamp_killed
ORIG_WALK = L._walk


def _no_mantle(rm, kit, p, cells, upright):
    return ORIG(rm, dict(kit, mantle=False), p, cells, upright)


def _slip_floor(rm, kit, starts, gates, wall, slip=frozenset()):
    return ORIG_WALK(rm, kit, starts, gates, wall)


def _no_platform(rm, kit, starts, gates, wall, slip=frozenset()):
    return ORIG_WALK(rm, kit, starts, gates, wall, wall)


MUTS = {"mantle": ("powamp_killed", _no_mantle), "nowall": ("POWAMP_UP", 0), "above": ("MANTLE_ROWS", (-2, 2)),
        "nocharge": ("CHARGED_SWING", ("special", 99)), "slipfloor": ("_walk", _slip_floor),
        "noplatform": ("_walk", _no_platform), "norest": ("powamp_frozen_at_rest", lambda kit, p, upright: False)}


def run(name):
    attr, value = MUTS[name]
    keep = getattr(L, attr)
    setattr(L, attr, value)
    try:
        import test_soma_logic as T
        suite = unittest.defaultTestLoader.loadTestsFromModule(T)
        with open(os.devnull, "w") as sink:
            r = unittest.TextTestRunner(stream=sink).run(suite)
    finally:
        setattr(L, attr, keep)
    failed = [t.id().rsplit(".", 1)[-1] for t, _ in r.failures + r.errors]
    return r.testsRun, failed


def main(argv):
    bad = 0
    for name in argv[1:] or list(MUTS):
        n, failed = run(name)
        print("%-9s %d tests, %d fail: %s" % (name, n, len(failed), ", ".join(failed) or "NONE (the mutation survives)"))
        bad += not failed
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
