#!/usr/bin/env python3
"""Lane P, round 6's third batch (m8-soma-pickups.md 50; the lead, 2026-11-21: "Add the Hard Mode and Boss Rush items
and Chaos Ring to the 100% file and to the rando pool. The Chaos Ring should be very rare"): the pool's new rules
broken one at a time, each run against tools/tests/test_soma_pickups.py; every mutation must make at least one test
fail.

    python3 tools/spikes/soma-pickups/pool_mutations.py [NAME ...]     (default: all)

  noextras    the additions take no spot (extras_in changes nothing)
  chaosfirst  the Chaos Ring is placed in every seed, as a common addition (the draw ignored)
  commonchaos the Chaos Ring is common (CHAOS_RING_CHANCE 1/2)
  idoff       Aria's global item ids read without their 1 (global_thing off by one)
  oldseed     the playtest seed as before the note (its eight spots' MP items kept)

No ROMs needed; nothing written.
"""
import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "tests"))

import soma_pickups as S  # noqa: E402

ORIG_IN, ORIG_LOAD = S.extras_in, S.load


def _chaos_first(out, rows, things, chaos):
    return ORIG_IN(out, rows, things, True)


def _id_off(i):
    if not 0 <= i <= 0x87:
        raise S.PickupsError("no thing has Aria's global item id %d" % i)
    return ("item", i) if i <= 0x1F else ("weapon", i - 0x20) if i <= 0x5A else ("armor", i - 0x5B)


def _old_seed(path=None):
    seed = copy.deepcopy(ORIG_LOAD(path))
    new = {("weapon", "Kaiser Knuckle"), ("weapon", "Death's Sickle"), ("armor", "Death's Robe"),
           ("weapon", "Silver Gun"), ("armor", "Tear Of Blood"), ("weapon", "Excalibur"), ("weapon", "Positron Rifle"),
           ("weapon", "Valmanway")}
    for r in seed["spots"]:
        r["gets"] = [["item", "Mana Prism"] if tuple(g) in new else g for g in r["gets"]]
    return seed


MUTS = {"noextras": ("extras_in", lambda out, rows, things, chaos: []), "chaosfirst": ("extras_in", _chaos_first),
        "commonchaos": ("CHAOS_RING_CHANCE", 1 / 2), "idoff": ("global_thing", _id_off), "oldseed": ("load", _old_seed)}


def run(name):
    attr, value = MUTS[name]
    keep = getattr(S, attr)
    setattr(S, attr, value)
    try:
        import test_soma_pickups as T
        suite = unittest.defaultTestLoader.loadTestsFromModule(T)
        with open(os.devnull, "w") as sink:
            r = unittest.TextTestRunner(stream=sink).run(suite)
    finally:
        setattr(S, attr, keep)
    failed = [t.id().rsplit(".", 1)[-1] for t, _ in r.failures + r.errors]
    return r.testsRun, failed


def main(argv):
    bad = 0
    for name in argv[1:] or list(MUTS):
        n, failed = run(name)
        print("%-11s %d tests, %d fail: %s" % (name, n, len(failed), ", ".join(failed) or "NONE (the mutation survives)"))
        bad += not failed
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
