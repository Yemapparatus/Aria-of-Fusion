#!/usr/bin/env python3
"""samus-mode spike (m7, a proposal for the lead): Fusion pickups for the castle's 115 room pickups (pickups.py's
build/samus-mode/pickups.json), by three rules (docs/design/m7-samus-mode.md section 4):

1. The ten soul canisters are vanilla Aria's movement souls; each gets the Fusion upgrade that does the same job for
   her where there is one (MAJORS_AT_CANISTERS).
2. The other eight upgrades go to equipment spots, area by area, in the order Fusion gives them (MAJORS_ELSEWHERE).
3. Tanks fill the rest: an energy tank where armour was (up to 20), a power bomb tank at a consumable or money spot
   from the area of Power Bombs on, a missile tank everywhere else.

    python3 tools/spikes/samus-mode/placement.py            # the markdown table and the totals
Writes build/samus-mode/placement.json."""
import json
import os
from collections import Counter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
rows = json.load(open(os.path.join(ROOT, "build", "samus-mode", "pickups.json")))

AREA = {0: "Castle Corridor", 1: "Chapel", 2: "Study", 3: "Dance Hall", 4: "Inner Quarters", 5: "Floating Garden",
        6: "Clock Tower", 7: "Underground Reservoir", 8: "The Arena", 9: "Top Floor", 10: "Forbidden Area",
        11: "Chaotic Realm"}   # DSVEdit's order of the twelve sectors (INFERRED; checked against rooms we know)
SOULS = {(6, 1): "Flying Armor (float)", (6, 2): "Giant Bat (flight)", (6, 3): "Black Panther (dash)",
         (7, 1): "Undine (walk on water)", (7, 2): "Skula (walk under water)", (8, 1): "Gravekeeper (back-dash)",
         (8, 2): "Skeleton Blaze (slide)", (8, 3): "Malphas (double jump)", (8, 5): "Hippogryph (high jump)",
         (8, 6): "Galamoth (time stop)"}
KIND = {1: "money", 2: "consumable", 3: "weapon", 4: "armour or accessory", 6: "blue soul", 7: "yellow soul",
        8: "grey soul"}
# rule 1: canister room -> her upgrade (the job it does for Soma, and hers)
MAJORS_AT_CANISTERS = {"00-05": "Missiles", "00-16": "Charge Beam", "02-05": "Hi-Jump", "03-10": "Morph Ball",
                       "04-10": "Bombs", "06-17": "Gravity Suit", "07-22": "Ice Beam", "08-00": "Screw Attack",
                       "09-00": "Speed Booster", "09-06": "Space Jump"}
# rule 2: (room, x, y) -> upgrade, Fusion's own order along Aria's areas
MAJORS_ELSEWHERE = {("01-06", None): "Wide Beam", ("02-08", None): "Super Missiles", ("03-16", None): "Varia Suit",
                    ("04-00", 3): "Ice Missiles", ("05-03", None): "Power Bombs", ("06-09", None): "Plasma Beam",
                    ("07-24", None): "Diffusion Missiles", ("09-02", None): "Wave Beam"}
PB_FROM_AREA = 5          # the area where Power Bombs are (rule 3)
ENERGY_TANKS = 20

out, energy = [], 0
for r in rows:
    sec, room = int(r["room"][:2]), r["room"]
    was = SOULS.get((r["subtype"], r["item"])) or "%s %d" % (KIND[r["subtype"]], r["item"])
    gets = None
    if r["subtype"] in (6, 7, 8):
        gets = MAJORS_AT_CANISTERS[room]
    for (rm, sub), m in MAJORS_ELSEWHERE.items():
        if rm == room and (sub is None or sub == r["subtype"]) and r["subtype"] in (2, 3, 4) and m not in [
                o["gets"] for o in out]:
            gets = m
    if gets is None:
        if r["subtype"] == 4 and energy < ENERGY_TANKS:
            gets, energy = "Energy Tank", energy + 1
        elif r["subtype"] in (1, 2) and sec >= PB_FROM_AREA:
            gets = "Power Bomb Tank"
        else:
            gets = "Missile Tank"
    out.append({"room": room, "area": AREA[sec], "x": r["x"], "y": r["y"], "flag": r["flag"], "was": was,
                "gets": gets})
json.dump(out, open(os.path.join(ROOT, "build", "samus-mode", "placement.json"), "w"), indent=1)
print("| Room | Area | x, y | Was | Becomes |")
print("|---|---|---|---|---|")
for o in out:
    print("| %s | %s | %d, %d | %s | %s |" % (o["room"], o["area"], o["x"], o["y"], o["was"],
                                             "**%s**" % o["gets"] if "Tank" not in o["gets"] else o["gets"]))
print()
print("totals:", dict(Counter(o["gets"] if "Tank" in o["gets"] else "upgrades" for o in out)),
      "upgrades:", sum(1 for o in out if "Tank" not in o["gets"]))
