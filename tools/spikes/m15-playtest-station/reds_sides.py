"""Lane PB (m15-playtest-station.md 2.3; the lead, 2026-11-22: "Yes, logically, but all souls should break em": the logic
counts as missiles only the red souls that reach a block from every side). Each red soul (Aria's equipped byte) thrown
against a missile block on each side of him in turn: the check soma-reds-missile's layouts `ahead` (a two-block wall
right before him), `above` (the row right over his head) and `below` (the floor beside him, before and behind).

    python3 tools/spikes/m15-playtest-station/reds_sides.py FIRST LAST     # M15_IMAGE: a prebuilt image

Output build/m15-sides/sides-FIRST-LAST.json and one line per soul.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
from emu_checks import _common as C  # noqa: E402
from emu_checks import soma_reds_missile as M  # noqa: E402
import projconfig  # noqa: E402


def main(argv):
    first, last = int(argv[1]), int(argv[2])
    out = os.path.join(projconfig.BUILD, "m15-sides")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    img = os.environ.get("M15_IMAGE")
    if not img:
        img, _ = C.build_variant("m15-sides", units="all", front_end=True, hero_screen=True, hero_units=True,
                                 test_hooks="hero-probe")
    probs = []
    res = M.session(img, os.path.join(out, "s%d" % first), range(first, last + 1),
                    lambda c, *a: c or probs.append(a), lambda s: list(M.SIDES))
    for s, r in sorted(res.items()):
        print(s, " ".join("%s:%d" % (g, len(r[g]["broken"])) for g in r), flush=True)
    with open(os.path.join(out, "sides-%d-%d.json" % (first, last)), "w") as f:
        json.dump({"res": res, "problems": probs}, f, indent=1, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
