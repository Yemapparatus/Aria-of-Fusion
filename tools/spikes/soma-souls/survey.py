#!/usr/bin/env python3
"""soma-souls spike (research only): the survey of m8-soma-souls.md 2-3. Every soul the station does not run yet, by
kind, with what it needs there and an estimate, in the order the canisters of seeds/soma-pickups.json are reached
(the seed's own order of the tank spots: the sector's first visit in vanilla Fusion, then the room; the Sector 4 data
room's canister among Sector 4's rooms by its room). The kinds are this lane's reading of Aria's soul tables
(tables.py: which routine each soul's record names, and its fields) and of Aria's own one-line description of each
soul, which is not copied here. Prints the table as Markdown and the totals; writes build/soma-souls/survey.md.

    python3 tools/spikes/soma-souls/survey.py
"""
import json
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import soma_pickups as SP  # noqa: E402

# Kinds, with an estimate in agent-weeks for one soul of the kind (the first of a shared Aria routine; a further soul
# of a routine already built costs the "more" figure).
KINDS = {
    "F": ("a figure in a rule the station has or one small rule; nothing drawn", 0.05, 0.02),
    "P": ("a projectile of a known shape: Aria's graphics, its motion measured, Fusion's missile or beam contact", 0.2, 0.1),
    "C": ("a companion with its own behaviour (seeks, follows, orbits, is summoned)", 0.4, 0.2),
    "B": ("his body or his move changes (punch, hop, hover, transform and rush)", 0.35, 0.15),
    "S": ("a new rule in the station for it (time, invisibility, enemy shots, hidden blocks, the whole screen)", 0.3, 0.15),
    "N": ("no meaning on the station today (shops, money, poison, curses, stone; INT, LCK): equipping it is harmless", 0.02, 0.02),
}
# soul -> (kind, Aria routine group or "", what it needs on the station). Groups are Aria's shared routines
# (tables.py), so their souls share one build.
G_SKEL = "Skill_Skeleton_ZombieSoldier_RockArmor_WaiterSkeleton_GiantSkeleton_BomberArmor_Use"
G_ARACH, G_BUTCH, G_WERE = "SkillArachneUse", "Skill_EvilButcher_Ripper_Use", "Skill_Werejaguar_Weretiger_Use"
G_DEVIL, G_STAT, G_FLAG = "Skill_Devil_Manticore_Curly_Use", "yellow stat routine", "yellow flag routine"
G_IMM = "Skill_PoisonWorm_Ectoplasm_Gargoyle_Use"
SOULS = {
    ("red soul", "Bat"): ("P", "", "sound waves straight ahead"),
    ("red soul", "Skeleton"): ("P", G_SKEL, "a bone on an arc (variant 3 of a shared thrower)"),
    ("red soul", "Merman"): ("P", "", "a water jet"),
    ("red soul", "Axe Armor"): ("P", "", "a spinning axe on an arc"),
    ("red soul", "Skull Archer"): ("P", "", "an arrow"),
    ("red soul", "Killer Fish"): ("C", "", "a fish that hunts in water only (the station's water rooms)"),
    ("red soul", "Blue Crow"): ("C", "", "crows that fly at enemies"),
    ("red soul", "Zombie Soldier"): ("P", G_SKEL, "a grenade on an arc and its blast (variant 5)"),
    ("red soul", "Ghost"): ("C", "", "a spirit that seeks enemies"),
    ("red soul", "Siren"): ("S", "", "a song over the screen's enemies, as Mandragora's scream"),
    ("red soul", "Tiny Devil"): ("C", "", "a blade vortex that goes to an enemy"),
    ("red soul", "Durga"): ("P", "", "thrown katanas"),
    ("red soul", "Rock Armor"): ("P", G_SKEL, "a boulder on an arc (variant 0)"),
    ("red soul", "Student Witch"): ("C", "", "a cat that runs along the floor"),
    ("red soul", "Arachne"): ("P", G_ARACH, "a web that holds an enemy (Fusion's freeze could hold it)"),
    ("red soul", "Fleaman"): ("B", "", "he hops about"),
    ("red soul", "Evil Butcher"): ("P", G_BUTCH, "thrown knives"),
    ("red soul", "Waiter Skeleton"): ("P", G_SKEL, "a dish on an arc (variant 1)"),
    ("red soul", "Altair"): ("C", "", "eagles that fly at enemies"),
    ("red soul", "Mudman"): ("P", G_ARACH, "mud (variant 7 of Arachne's)"),
    ("red soul", "Cockatrice"): ("P", "", "a beam (its stone: Fusion's freeze, or nothing)"),
    ("red soul", "Werewolf"): ("P", "", "a fountain of fire before him"),
    ("red soul", "Harpy"): ("P", "", "a spread of feathers"),
    ("red soul", "Une"): ("P", "", "mines left on the floor"),
    ("red soul", "Needles"): ("P", "", "mines thrown up that burst after a time"),
    ("red soul", "Man-Eater"): ("P", "", "a rippling laser"),
    ("red soul", "Ukoback"): ("P", "", "fire set in the air"),
    ("red soul", "Fish Head"): ("P", "", "fireballs"),
    ("red soul", "Disc Armor"): ("P", "", "a spinning disc"),
    ("red soul", "Nightmare"): ("C", "", "summoned creatures"),
    ("red soul", "Dryad"): ("C", "", "a plant that drains enemies"),
    ("red soul", "Ripper"): ("P", G_BUTCH, "a knife (Evil Butcher's routine)"),
    ("red soul", "Werejaguar"): ("B", G_WERE, "a straight punch with his body"),
    ("red soul", "Weretiger"): ("B", G_WERE, "an uppercut (Werejaguar's routine)"),
    ("red soul", "Biphron"): ("P", "", "a row of bursting fireballs"),
    ("red soul", "Beam Skeleton"): ("P", "", "a long beam"),
    ("red soul", "Skull Millione"): ("P", "", "a short claw strike before him"),
    ("red soul", "Giant Skeleton"): ("P", G_SKEL, "a giant skull (variant 4)"),
    ("red soul", "Gladiator"): ("P", "", "thrown wheels"),
    ("red soul", "Demon Lord"): ("P", "", "a barrage of shots"),
    ("red soul", "Flame Demon"): ("P", "", "a large flame (its own update routine)"),
    ("red soul", "Lightning Doll"): ("P", "", "lightning before him"),
    ("red soul", "Valkyrie"): ("C", "", "a summoned sword fighter"),
    ("red soul", "Bomber Armor"): ("S", G_SKEL, "a blast over the screen (variant 2): Mandragora's power-bomb rule"),
    ("red soul", "Red Minotaur"): ("B", "", "a large axe swung with him"),
    ("red soul", "Legion"): ("P", "", "an array of lasers"),
    ("red soul", "Balore"): ("B", "", "a giant fist with him"),
    ("red soul", "Killer Doll"): ("S", "", "a doll that acts on enemies"),
    ("red soul", "Nemesis"): ("S", "", "invisible to enemies: no contact damage"),
    ("red soul", "Killer Mantle"): ("N", "", "swaps enemies' HP and MP; Fusion's enemies have no MP"),
    ("red soul", "Kyoma Demon"): ("F", "", "his invincibility for a time (Fusion's timer)"),
    ("red soul", "Chronomage"): ("S", "", "time stopped: the station's sprites frozen"),
    ("blue soul", "Witch"): ("S", "", "a shield that sends back enemy shots (Fusion's secondary sprites)"),
    ("blue soul", "Final Guard"): ("C", "", "a guard that blocks attacks before him"),
    ("blue soul", "Great Armor"): ("F", "", "STR raised while held: his swing's ATK"),
    ("blue soul", "Catoblepas"): ("P", "", "a cloud breathed before him"),
    ("blue soul", "Bone Pillar"): ("C", "", "a pillar that breathes flame"),
    ("blue soul", "Cagnazzo"): ("C", "", "a fist that punches"),
    ("blue soul", "Big Golem"): ("C", "", "a fist that punches (as Cagnazzo)"),
    ("blue soul", "Shadow Knight"): ("C", "", "his shadow fighting beside him"),
    ("blue soul", "Creaking Skull"): ("C", "", "a skull fighting behind him"),
    ("blue soul", "Medusa Head"): ("B", "", "he stops in mid-air"),
    ("blue soul", "Persephone"): ("C", "", "an object that draws enemies' HP to him"),
    ("blue soul", "Alura Une"): ("F", "", "HP restored while held"),
    ("blue soul", "Devil"): ("B", G_DEVIL, "transformed, he rushes (variant 0)"),
    ("blue soul", "Manticore"): ("B", G_DEVIL, "transformed, he rushes (variant 1)"),
    ("blue soul", "Curly"): ("B", G_DEVIL, "transformed, he rushes (variant 2)"),
    ("blue soul", "Sky Fish"): ("F", "", "STR and LCK raised while he prays: ATK, and a pose"),
    ("blue soul", "Imp"): ("C", "", "a familiar"),
    ("blue soul", "Alastor"): ("C", "", "a familiar"),
    ("blue soul", "Death"): ("C", "", "sickles that fly about him"),
    ("yellow soul", "Zombie Officer"): ("F", G_FLAG, "a jump while hurt heals him"),
    ("yellow soul", "Iron Golem"): ("F", G_FLAG, "no flinch when hit"),
    ("yellow soul", "Dead Warrior"): ("S", G_FLAG, "a guard that sends back enemy shots"),
    ("yellow soul", "Peeping Eye"): ("S", G_FLAG, "hidden blocks shown (the station's breakable blocks drawn)"),
    ("yellow soul", "Succubus"): ("F", G_FLAG, "his swing's hits give him HP"),
    ("yellow soul", "Flesh Golem"): ("F", G_FLAG, "spoiled food on his page heals him"),
    ("yellow soul", "Tsuchinoko"): ("N", G_FLAG, "cheaper shops; the station has none"),
    ("yellow soul", "Giant Worm"): ("F", "", "HP restored while he stands still"),
    ("yellow soul", "Wooden Golem"): ("F", "", "his MP comes back faster"),
    ("yellow soul", "Zombie"): ("N", "", "stronger when poisoned; nothing poisons on the station"),
    ("yellow soul", "Lubicant"): ("F", "", "ATK grows as his HP falls"),
    ("yellow soul", "Headhunter"): ("F", "", "ATK grows with the souls he has"),
    ("yellow soul", "Basilisk"): ("F", "", "DEF up, ATK down"),
    ("yellow soul", "Erinys"): ("F", G_FLAG, "more experience from station kills"),
    ("yellow soul", "Mimic"): ("N", G_FLAG, "money when hurt; nothing to spend it on there"),
    ("yellow soul", "Arc Demon"): ("F", G_FLAG, "MP when hurt"),
    ("yellow soul", "Poison Worm"): ("N", G_IMM, "poison; none on the station"),
    ("yellow soul", "Ectoplasm"): ("N", G_IMM, "curses; none on the station"),
    ("yellow soul", "Gargoyle"): ("N", G_IMM, "stone; none on the station"),
}
for n, st in (("Skeleton Knight", "STR"), ("Minotaur", "STR"), ("Golem", "STR"), ("Triton", "STR"),
              ("White Dragon", "CON"), ("Quezlcoatl", "CON"), ("Gorgon", "CON"), ("Dead Crusader", "CON"),
              ("Red Crow", "INT"), ("Lilith", "INT"), ("Bael", "INT"), ("Stolas", "INT"),
              ("Ghost Dancer", "LCK"), ("Gremlin", "LCK")):
    SOULS[("yellow soul", n)] = (("F" if st in ("STR", "CON") else "N"), G_STAT,
                                 {"STR": "STR: his swing's ATK", "CON": "CON: his DEF (half)",
                                  "INT": "INT: no reading on the station yet",
                                  "LCK": "LCK: no reading on the station yet"}[st])


def canisters():
    seed = json.load(open(os.path.join(ROOT, "seeds", "soma-pickups.json")))
    rows = [r for r in seed["spots"] if any(k in SOULS or (k[0], k[1]) in SOULS for k in map(tuple, r["gets"]))]
    return sorted(rows, key=lambda r: (SP.VISIT[r["area"]], r["room"]))


def main():
    rows, seen, done = canisters(), set(), set()
    out = ["| # | Canister | Soul | Kind | Station needs | aw |", "|---|---|---|---|---|---|"]
    per_kind, aw_kind = Counter(), defaultdict(float)
    for n, r in enumerate(rows, 1):
        for kind, name in r["gets"]:
            k = (kind, name)
            if k not in SOULS:
                continue
            seen.add(k)
            cls, group, need = SOULS[k]
            more = group and group in done
            aw = KINDS[cls][2 if more else 1]
            if group:
                done.add(group)
            built = group == G_STAT and cls == "F"
            per_kind[cls] += 1
            aw_kind[cls] += 0 if built else aw
            out.append("| %d | %s | %s (%s) | %s | %s%s | %s |" % (
                n, SP.where(r).replace(" (", ", ").rstrip(")"), name, kind.split()[0], cls, need,
                "; shares Aria's routine with the souls above" if more else "", "built" if built else "%.2f" % aw))
    missing = sorted(set(SOULS) - seen)
    out.append("")
    out.append("| Kind | What it is | Souls | aw |")
    out.append("|---|---|---|---|")
    for c, (what, _, _) in KINDS.items():
        out.append("| %s | %s | %d | %.1f |" % (c, what, per_kind[c], aw_kind[c]))
    out.append("| all | | %d | %.1f |" % (sum(per_kind.values()), sum(aw_kind.values())))
    by_colour = Counter(k[0] for k in seen)
    text = "\n".join(out) + "\n"
    os.makedirs(os.path.join(ROOT, "build", "soma-souls"), exist_ok=True)
    open(os.path.join(ROOT, "build", "soma-souls", "survey.md"), "w").write(text)
    print(text)
    print("canisters", len(rows), "souls", len(seen), dict(by_colour), "not in a canister:", missing)


if __name__ == "__main__":
    main()
