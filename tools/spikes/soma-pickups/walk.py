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
DATA = ex(0, 23, 20, 16, 18, 70, 33, 21, 9, 12, 61) + [("cell", 9, 18), ("ride", "UP", 0, 60)] + ex(0, 13, 32, 39) \
    + [("padat", 7, 10, 0)]                     # the Quarantine Bay to the data room (as the soma-walk check)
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
    # P8 (round 3): the walker plans the climb by ledges (Arachnus's room from door 88, the double jump poked)
    "ledge": {"give": [(0x03006022, 8, 5)], "warp": (0, 88), "goals": [("cell", 52, 30)]},
    # P8: a new Soma by himself, keys only, from the ship through the data room and over the ledges into the arena
    "p8a": {"goals": QB + DATA + ex(0, 32, 13, 35, 10, 38) + [("cell", 52, 30)]},
    # P8: Arachnus fought as he comes in from above (the double jump poked): its fight, its core's shell, the core
    "arach": {"give": [(0x03006022, 8, 5)], "warp": (0, 88),
              "goals": [("cell", 52, 30), ("fight", 0x3A, 4000), ("shell", 0x1B, 2400), ("core", 1)]},
    # P8: Arachnus's reward given (Skeleton Blaze, a poke: he cannot win the fight, leg arach), out of the arena by
    # its left door (the slide) and through the Main Deck to the elevator down to Sector 1
    "mdout": {"give": [(0x03006022, 8, 5)], "pre": [("give", "slide")], "warp": (0, 88), "patience": 9000,
              "goals": [("cell", 52, 30), ("cell", 21, 30), ("mouth", 18, 26, -1)]
              + ex(0, 14, 21, 33, 70, 18, 16, 20, 23, 42, 40, 34, 24, 28)
              + [("ride", "DOWN", 1, 41)]},
    # P8: Sector 1 from its elevator to the Charge Core-X (slide and double jump poked)
    "s1": {"give": [(0x03006022, 8, 5)], "pre": [("give", "slide")], "warp": (0, 58), "patience": 9000,
           "goals": [("ride", "DOWN", 1, 41)] + ex(1, 2, 1, 11, 0, 3, 4, 5, 6, 33, 14, 9, 10, 40)},
    # P8: Sector 2 from its elevator: the security room (MARS's level 1, blue hatches), then the data room (Buer)
    "s2a": {"give": [(0x03006022, 8, 5)], "pre": [("give", "slide")], "warp": (0, 52), "patience": 9000,
            "goals": [("ride", "DOWN", 2, 29)] + ex(2, 2, 1, 37, 0, 4, 5, 26) + [("padat", 23, 20, 3)]
            + ex(2, 5, 4, 0, 3, 31, 8) + [("padat", 7, 10, 4)]},
    # P8: past 1/3's Geron (a room load into 1/4 through its door 11): 1/14's gate, the Charge Core-X's room 1/40
    "s1d8": {"give": [(0x03006022, 8, 5)], "pre": [("give", "slide")], "warp": (1, 11), "patience": 9000,
             "goals": ex(1, 5, 6, 33, 14, 9, 10, 40)},
    # P8: past 2/0's shot block at his feet (a room load into 2/4 through its door 11): the security room 2/26 and its
    # pad (MARS's level 1), then back through 2/0 to 2/3, 2/31 and the data room 2/8 (Buer)
    "s2c": {"give": [(0x03006022, 8, 5)], "pre": [("give", "slide")], "warp": (2, 11), "patience": 9000,
            "goals": [("door", 12), ("door", 60), ("padat", 23, 20, 3)] + ex(2, 5, 4, 0, 3, 31, 8)
            + [("padat", 7, 10, 4)]},
    # P8: from the Sector 2 data room (a room load, its door 19; blue hatches by a poke of MARS's security mask,
    # SamusUpgrades +0xD bit 1, what the security room gives) to
    # Zazabi: 2/0's one-block tunnel to 2/23 (the slide), 2/32, 2/19, 2/17, 2/18
    "s2b": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3)], "pre": [("give", "slide")], "warp": (2, 19),
            "patience": 9000, "goals": ex(2, 31, 3, 0, 23, 32, 19, 17, 18)},
    # P8: Sector 2 room 31's climb to the data room by ledges (m8-soma-pickups.md 13.3 7), the double jump poked
    "s2ledge": {"give": [(0x03006022, 8, 5)], "warp": (2, 16), "goals": ex(2, 8) + [("padat", 7, 10, 4)]},
    # the same with MARS's level 1 (blue hatches) given by a poke, as the security room 2/26 gives it
    "s2data": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3)], "warp": (2, 16),
               "goals": ex(2, 8) + [("padat", 7, 10, 4)]},
    # P8: a new Soma by himself as p8a, with the walker's patience at missile gates raised to 9,000 frames
    "p8self": {"patience": 9000, "goals": QB + DATA + ex(0, 32, 13, 35, 10, 38) + [("cell", 52, 30)]},
    "shaft": {"goals": ex(0, 3, 6, 7)},
    # P10 (round 4): past 1/14's gate (a room load into 1/9 through its door 88, the gate's west side): the Charge
    # Core-X's room 1/40, then 1/37 and what is beyond (the double jump and the slide poked)
    "p10s1g": {"give": [(0x03006022, 8, 5)], "pre": [("give", "slide")], "warp": (1, 88), "patience": 9000,
               "goals": ex(1, 10, 40, 37, 46, 42)},
    # P10: past 2/5's Zoros shaft (a room load into the security room 2/26 through its door 61): its pad (MARS's
    # level 1), and back down through 2/5, 2/4, 2/0 (the shot block at his feet) to 2/3, 2/31, the data room's pad
    "p10sec": {"give": [(0x03006022, 8, 5)], "pre": [("give", "slide")], "warp": (2, 61), "patience": 9000,
               "goals": [("padat", 23, 20, 3)] + ex(2, 5, 4, 0, 3, 31, 8) + [("padat", 7, 10, 4)]},
    # P10: past 2/0's tunnel door (a room load into Zazabi's approach 2/23 through its door 53), the double jump,
    # the slide and MARS's level 1 poked (0x0300131D = 3): 2/32, 2/19, 2/17 and Zazabi's room 2/18
    "p10zaz": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3)], "pre": [("give", "slide")], "warp": (2, ZAZ_DOOR),
               "patience": 9000, "goals": ex(2, 32, 19, 17, 18)},
    # P10: 2/0's other tunnel (a room load into 2/27 through its door 62): the Sector 2 hall beyond (2/28, 2/13)
    "p10s2d": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3)], "pre": [("give", "slide")], "warp": (2, 62),
               "patience": 9000, "goals": ex(2, 28, 13)},
    # P10: p10zaz again with his HP poked to 3000 (0x03006030), to see the route past the enemies, not their balance
    "p10zazhp": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3), (0x03006030, 16, 3000)], "pre": [("give", "slide")],
                 "warp": (2, ZAZ_DOOR), "patience": 9000, "goals": ex(2, 32, 19, 17, 18)},
    # P10: the whole of Sector 2 from its elevator as s2a, with his HP poked to 3000 (to see the route past the
    # enemies, not their balance): 2/0's shot block, then 2/3 (level 1 poked for the blue hatches), 2/31, the data room
    "p10s2ahp": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3), (0x03006030, 16, 3000)],
                 "pre": [("give", "slide")], "warp": (0, 52), "patience": 9000,
                 "goals": [("ride", "DOWN", 2, 29)] + ex(2, 2, 1, 37, 0, 3, 31, 8) + [("padat", 7, 10, 4)]},
    # P10: 2/0 itself (a room load through its door 2, the low west door from 2/3): its two one-block tunnels, to
    # 2/27 (door 32) and to Zazabi's approach 2/23 (door 3); the double jump, the slide and MARS's level 1 poked
    "p10s2e": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3)], "pre": [("give", "slide")], "warp": (2, 2),
               "patience": 9000, "goals": ex(2, 27, 28, 13)},
    "p10s2f": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3)], "pre": [("give", "slide")], "warp": (2, 2),
               "patience": 9000, "goals": ex(2, 23, 32)},
    # P10: the Sector 2 hall 2/13 (a room load through its door 31, from 2/28) on to Zazabi by the other way: 2/14,
    # 2/19 (its blue-lock door 42), 2/17, 2/18; the double jump, the slide, MARS's level 1 and HP 3000 poked
    "p10s2g": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3), (0x03006030, 16, 3000)], "pre": [("give", "slide")],
               "warp": (2, 31), "patience": 9000, "goals": ex(2, 14, 19, 17, 18)},
    # P11 (round 5, m8-soma-pickups.md 30): the ways tools/soma_logic.py finds (route), the double jump, the slide and
    # MARS's level 1 poked as in P10. Sector 1's Charge Core-X by 1/7 ... 1/37, not 1/14's gate: 1/6 through its
    # door 15 (from 1/5), then 1/12 through its door 27 (from 1/13)
    "p11s1a": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3)], "pre": [("give", "slide")], "warp": (1, 15),
               "patience": 9000, "goals": ex(1, 7, 8, 45, 13, 12)},
    "p11s1b": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3)], "pre": [("give", "slide")], "warp": (1, 27),
               "patience": 9000, "goals": ex(1, 16, 15, 35, 33, 38, 37, 40)},
    "p11s1bhp": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3), (0x03006030, 16, 3000)],
                 "pre": [("give", "slide")], "warp": (1, 27), "patience": 9000, "goals": ex(1, 16, 15, 35, 33, 38, 37, 40)},
    # P11: Sector 2's data room from 2/0 (door 2, from 2/3) with level 1, and its pad (MARS's bit 4: Buer)
    "p11s2d": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3), (0x03006030, 16, 3000)], "pre": [("give", "slide")],
               "warp": (2, 2), "patience": 9000, "goals": ex(2, 3, 31, 8) + [("padat", 7, 10, 4)]},
    # P11: 2/0's bomb-block tunnel (door 32) with Buer's wheels (buer_block), on to 2/27, 2/28 and 2/13
    "p11s2a": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3)], "pre": [("give", "slide"), ("give", "buer")],
               "warp": (2, 2), "patience": 9000, "goals": ex(2, 27, 28, 13)},
    "p11s2ahp": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3), (0x03006030, 16, 3000)],
                 "pre": [("give", "slide"), ("give", "buer")], "warp": (2, 2), "patience": 9000,
                 "goals": ex(2, 27, 28, 13)},
    # P11: 2/13 (door 31, from 2/28) by its bomb blocks (Buer) down to door 30, then the model's way to Zazabi: 2/14,
    # 2/19, 2/40, 2/39, 2/17, 2/18 (HP 3000 poked: the route, not the balance)
    # P11: round 4's Zoros shaft again on this image: 2/5 through its door 13 (from 2/4), on to the security room 2/26
    # through its upper door 60 (its door 58 is a level-1 hatch) and its pad (MARS's level 1, bit 3); HP 3000 poked
    "p11sec": {"give": [(0x03006022, 8, 5), (0x03006030, 16, 3000)], "pre": [("give", "slide")], "warp": (2, 13),
               "patience": 9000, "goals": [("door", 60), ("padat", 23, 20, 3)]},
    "p11zaz": {"give": [(0x03006022, 8, 5), (0x0300131D, 8, 3), (0x03006030, 16, 3000)],
               "pre": [("give", "slide"), ("give", "buer")], "warp": (2, 31), "patience": 9000,
               "goals": ex(2, 14, 19, 40, 39, 17, 18)},
    # P6r (round 6, m8-soma-pickups.md 42): Kicker Skeleton is his from New (abilities 0x09); with Malphas's double jump
    # poked (0x0D: back-dash, double jump, kick) the walker's kick_block breaks the beam blocks under his feet that
    # stopped round 4's and 5's walks. Level 1 and HP 3000 poked (the route, not the balance), the slide given.
    # 1/10's beam blocks under his feet (round 4's walk stopped there): a room load into 1/10 through its door 24 (from
    # 1/9), then 1/40 (the Charge Core-X's room)
    "r6s1": {"give": [(0x03006022, 8, 0x0D), (0x0300131D, 8, 3), (0x03006030, 16, 3000)], "pre": [("give", "slide")],
             "warp": (1, 24), "patience": 9000, "goals": ex(1, 40)},
    # The model's first way to Zazabi (the gather replayed, before the Giant Bat: 2/0, 2/27, 2/28, 2/13, 2/14, 2/19,
    # 2/40, 2/39, 2/17, 2/18), from 2/13 (its door 31, from 2/28) as round 5's p11zaz, Buer and the Slime given (as
    # r6s2c)
    "r6s2": {"give": [(0x03006022, 8, 0x0D), (0x0300131D, 8, 3), (0x03006030, 16, 3000), (0x0203E8DF, 8, 0x10),
                      (0x0203E81D, 8, 32), (0x03006205, 8, 32)],
             "pre": [("give", "slide"), ("give", "buer")], "warp": (2, 31), "patience": 9000,
             "goals": ex(2, 14, 19, 40, 39, 17, 18)},
    # the same from 2/19 (its door 42, from 2/14): the beam floors of 2/19 and 2/17 under his feet
    "r6s2b": {"give": [(0x03006022, 8, 0x0D), (0x0300131D, 8, 3), (0x03006030, 16, 3000)],
              "pre": [("give", "slide"), ("give", "buer")], "warp": (2, 42), "patience": 9000,
              "goals": ex(2, 40, 39, 17, 18)},
    # r6s2b with the Slime (red soul 31: the Main Deck data room's, his real missile) owned and equipped (his record's
    # +0x0D and combat.c struct Cmb +5 = 32; its owned nibble +0xCF high), for the Gadora at Zazabi's door
    "r6s2c": {"give": [(0x03006022, 8, 0x0D), (0x0300131D, 8, 3), (0x03006030, 16, 3000), (0x0203E8DF, 8, 0x10),
                       (0x0203E81D, 8, 32), (0x03006205, 8, 32)],
              "pre": [("give", "slide"), ("give", "buer")], "warp": (2, 42), "patience": 9000,
              "goals": ex(2, 40, 39, 17, 18)},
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
