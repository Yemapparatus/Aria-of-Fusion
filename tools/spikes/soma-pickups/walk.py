#!/usr/bin/env python3
"""soma-pickups spike (research only; docs/design/m8-soma-pickups.md 13): the first slice walked as Soma with real keys
in the built playtest image (`make samus-mode`: build/samus-mode/aria-of-fusion-samus-mode.gba), leg by leg.

    python3 tools/spikes/soma-pickups/walk.py LEG [LEG ...]       # `list` prints the legs

Each leg is one tracer session (about a minute at most): New as SOMA on a blank chip, the castle's opening skipped,
Mina's "Go to the station?", Yes, Fusion's release under the ship; then the leg's goals walked by the walker
(tools/emu_checks/soma_walker.py: the goal kinds, how it plans and steers). A leg that starts past a block begins with
the walk to the Quarantine Bay (Malphas taken there by keys) and then a room load through a door ("warp") and, where
the block was a pickup he could not reach, its things written into his record ("give"): both are pokes, and every one
is a block written down in the document. Output: build/soma-pickups/walk/<leg>/ (a picture per room, log.json, and
blocked-A-R.txt / .png where a goal had no way).
"""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks.soma_walker import ex, run_leg  # noqa: E402


ZAZ_DOOR = 53                     # Sector 2 door 53: room 23's door from room 0 (read from the MARS base)
QB = ex(0, 3, 6, 7, 18, 16, 20, 23, 71) + [("tank", 6, 9)]
LEGS = {
    # the ship to the Quarantine Bay (lane B's room order), and Malphas
    "qb": {"goals": ex(0, 3, 6, 7, 18, 16) + [("pad",)] + ex(0, 20, 23, 71) + [("tank", 6, 9)]},
    "data": {"goals": ex(0, 3, 6, 7, 18, 16, 20, 23, 71) + [("tank", 6, 9)] + ex(0, 23, 20, 16, 18, 70, 33, 21, 9, 12, 61)
             + [("cell", 9, 18), ("ride", "UP", 0, 60)] + ex(0, 13, 32, 39) + [("padat", 7, 10, 0)]},
    # from the data room (a room load through its door 90, after the Quarantine Bay walked for Malphas)
    "arachnus": {"pre": QB, "warp": (0, 90), "goals": ex(0, 32, 13, 35, 10, 38)},
    "arachnus-b": {"pre": QB, "warp": (0, 90), "goals": ex(0, 32, 13, 60) + [("ride", "DOWN", 0, 61)]
                   + ex(0, 12, 9, 21, 14, 38)},
    "sector1": {"pre": QB, "warp": (0, 90), "goals": ex(0, 32, 13, 60) + [("ride", "DOWN", 0, 61)]
                + ex(0, 12, 9, 21, 33, 70, 18, 7, 47, 46, 31, 43, 24, 28)
                + [("ride", "DOWN", 1, 41)] + ex(1, 2, 1, 11, 0, 3, 4, 5, 6, 33, 38, 37, 40)},
    "s1b": {"pre": QB, "goals": ex(0, 23, 42, 40, 34, 24, 28) + [("ride", "DOWN", 1, 41)]
            + ex(1, 2, 1, 11, 0, 3, 4, 5, 6, 33, 38, 37, 40)},
    "s1c": {"pre": QB + [("give", "slide")], "goals": ex(0, 23, 42, 40, 34, 24, 28) + [("ride", "DOWN", 1, 41)]
             + ex(1, 2, 1, 11, 0, 3, 4, 5, 6, 33, 38, 37, 40)},
    "s2": {"pre": QB + [("give", "slide")], "goals": ex(0, 23, 42, 40, 34, 24, 25) + [("ride", "DOWN", 2, 29)]
           + ex(2, 2, 1, 37, 0, 3, 31, 8) + [("padat", 7, 10, 4)]},
    # past the 2/0 block (a room load into 2/3 through its door 9, from 2/0): the data room, then Zazabi
    "s2b": {"pre": QB + [("give", "slide")], "warp": (2, 9), "goals": ex(2, 31, 8) + [("padat", 7, 10, 4)]
            + ex(2, 31, 3, 0, 23, 32, 19, 17, 18)},
    "s2c": {"warp": (2, 9), "goals": ex(2, 31)},
    "d18": {"pre": QB, "warp": (0, 39), "goals": ex(0, 70)},
    # past the 1/3 Geron (a room load into 1/4 through its door 11): the stabilizer's hatch, the Charge Core-X's room
    "s1d": {"pre": QB + [("give", "slide")], "warp": (1, 11), "goals": ex(1, 5, 6, 33, 14, 9, 10, 40)},
    # past 2/0's low shot block (a room load into 2/23 through the door from 2/0): Zazabi's room
    "zaz": {"pre": QB + [("give", "slide")], "warp": (2, ZAZ_DOOR), "goals": ex(2, 32, 19, 17, 18)},
    "r10": {"pre": QB, "warp": (0, 84), "goals": ex(0, 38) + [("cell", 52, 30)]},
    "nav": {"goals": ex(0, 3, 6, 7, 18, 16) + [("pad",)]},
    "shaft": {"goals": ex(0, 3, 6, 7)},
}


def main():
    names = sys.argv[1:]
    if not names or names == ["list"]:
        for k, v in LEGS.items():
            print(k, v)
        return
    img = os.environ.get("IMG") or os.path.join(ROOT, "build", "samus-mode", "aria-of-fusion-samus-mode.gba")
    for name in names:
        out = os.path.join(ROOT, "build", "soma-pickups", "walk", name)
        os.makedirs(out, exist_ok=True)
        for f in os.listdir(out):
            if f.endswith((".png", ".txt", ".json")):
                os.remove(os.path.join(out, f))
        log = run_leg(name, LEGS[name], img, out, timeout=int(os.environ.get("TIMEOUT", "110")))
        print(name, "end", log.get("end"), log.get("error"), "seconds", log["seconds"])


if __name__ == "__main__":
    main()
