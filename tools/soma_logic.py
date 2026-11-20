#!/usr/bin/env python3
"""The Soma mode's logic, its first rule (docs/design/m8-soma-bosses.md 9.2): Mega-X needs a heavy weapon before it.

    python3 tools/soma_logic.py check [SEED]     # the seed (default seeds/soma-pickups.json) against the rule

The lead (00-lead-directives.md, 2026-11-19, round 4): "Require a heavy weapon before Mega X", the first of the three
choices of m8-soma-bosses.md 8.3: a heavy weapon (Aria's class 1) is his charged beam, Mega-X is the Charge Beam's
boss, so the placement must give him one before Mega-X and the randomizer's logic must ask for it there. NEEDS is that
rule as data; `check` holds the seed to it and lists the rows that meet it.

"Before" is the story's deal (tools/soma_pickups.py, m8-soma-mode.md 3): the ability spots before the boss's in MARS's
list, and the other spots of the sectors the story visits before the boss's sector (Main Deck, Sectors 1, 2, 4, 3
before Sector 6). Each such row must also be reached inside its own room with his kit before the boss: a coarse model
promoted from tools/spikes/hero-gates/fusion_gates.py (port-hero-gates.md 6) walks the room's clipdata (read from the
image's Fusion base at run time; no byte of it is kept) from every door whose hatch his security level opens, a hero
two blocks tall who slides through one-block passages, with the blocks his souls break (m8-soma-mode.md 4). The route
between rooms is NOT modelled: lane P's walker measured that Sector 2 past room 0 is closed to him until the lead
decides the lidded pockets (m8-soma-pickups.md 17.5), so what `check` says of a row's route is ASSUMED from the story's
order, and the room's part INFERRED from the model.
"""
import os
import re
import struct
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fusion_base  # noqa: E402
import fusion_doors  # noqa: E402
import projconfig  # noqa: E402
import soma_pickups as SP  # noqa: E402

ROOM_PTRS = 0x0879B8BC                       # mf sAreaRoomEntryPointers (the same in MARS's bases)
ROOMS = [87, 54, 61, 39, 48, 52, 41]         # rooms per area (docs/research/01; tools/spikes/hero-gates)
ARIA_WEAPONS = 0x08505D3C                    # Aria's weapon records, 28 bytes: +8 class (port-soma-combat.md 2.1)
HEAVY = 1                                    # Aria's class 1, heavy: a charged beam to Fusion (soma.c swing_hit)

# The rule: a spot named here needs that before it (the lead, 2026-11-19).
NEEDS = {"Mega Core-X": "heavy weapon"}

# What breaks which block kind, by the souls of m8-soma-mode.md 3.1 and 4, and what each story spot gives him there
# (MAJOR order is the story's): the kit the model walks with once the spot is behind him.
GATE_SOULS = {"missile": [("red soul", 31)],            # Slime
              "bomb": [("blue soul", 4), ("red soul", 37)],  # Buer; Mandragora (a power bomb also breaks them)
              "pbomb": [("red soul", 37)],              # Mandragora
              "speed": [("blue soul", 3)],              # Black Panther
              "screw": [("blue soul", 6)],              # Giant Ghost
              "slide": [("ability soul", 1), ("blue soul", 2)],   # Skeleton Blaze; the Giant Bat's form
              "fly": [("blue soul", 2), ("ability soul", 4)]}     # the Giant Bat; Hippogryph
LEVELS = {"LEVEL_1": 1, "LEVEL_2": 2, "LEVEL_3": 3, "LEVEL_4": 4}


class LogicError(RuntimeError):
    pass


def _enum(path, enum):
    txt = open(path, encoding="utf-8").read()
    m = re.search(r"(?:MAKE_ENUM\(u16, %s\)|enum %s)\s*\{(.*?)\};" % (enum, enum), txt, re.S)
    out, v = {}, 0
    for line in m.group(1).split("\n"):
        line = line.split("//")[0].strip().rstrip(",")
        if not line:
            continue
        if "=" in line:
            name, val = [s.strip() for s in line.split("=", 1)]
            try:
                v = int(val, 0)
            except ValueError:
                continue
        else:
            name = line
        out[v] = name
        v += 1
    return out


def clip_names():
    """The clip values' names, parsed from the decomp's header at run time (ref/mf, read-only; nothing copied)."""
    p = os.path.join(projconfig.ROOT, "ref", "mf", "include", "constants", "clipdata.h")
    if not os.path.exists(p):
        raise LogicError("ref/mf is not there: the model reads the clip values' names from its clipdata.h")
    return _enum(p, "Clipdata")


def kind_of(name):
    """'solid', 'air', a breakable gate ('shot', 'bomb', 'missile', 'pbomb', 'speed', 'screw') or a hatch's level
    ('hatch1'..'hatch4'; grey and white hatches are air) for one clip value's name."""
    if name is None:
        return "solid"
    for key, kind in (("SCREW_ATTACK", "screw"), ("SPEEDBOOST", "speed"), ("POWER_BOMB_BLOCK", "pbomb"),
                      ("BOMB_CHAIN", "bomb"), ("BOMB_BLOCK", "bomb"), ("MISSILE_BLOCK", "missile"),
                      ("SHOT_BLOCK", "shot"), ("BLUE_DOOR", "hatch1"), ("GREEN_DOOR", "hatch2"),
                      ("YELLOW_DOOR", "hatch3"), ("RED_DOOR", "hatch4")):
        if key in name:
            return kind
    if "DOOR" in name or "TANK" in name or "CRUMBLE" in name:
        return "air"
    if ("SOLID" in name and "UNUSED" not in name) or ("SLOPE" in name) or name == "CLIPDATA_PASS_THROUGH_BOTTOM":
        return "solid"
    return "air"


def rooms(rom):
    names = clip_names()
    out = {}
    for a in range(7):
        for r in range(ROOMS[a]):
            _, _, (w, h, grid) = SP.room_layer(rom, a, r, 0x14)
            out[(a, r)] = {"w": w, "h": h, "k": [kind_of(names.get(v)) for v in grid]}
    return out


def walk(rm, kit, starts):
    """The foot cells reached from `starts` in one room: two blocks tall upright, one sliding (kit 'slide'); a jump of
    four blocks (six with Malphas's double jump, any height with flight); breakables passed as the kit allows."""
    w, h, k = rm["w"], rm["h"], rm["k"]
    jump = 99 if kit.get("fly") else (6 if kit.get("dj") else 4)

    def free(x, y):
        if not (0 <= x < w and 0 <= y < h):
            return False
        c = k[y * w + x]
        if c == "air" or c == "shot":
            return True
        if c.startswith("hatch"):
            return int(c[5]) <= kit.get("level", 0)
        return bool(kit.get(c))

    def fits(x, y, low):
        return free(x, y) and (low or free(x, y - 1))

    seen, q, cells = set(), deque(), set()
    for (x, y) in starts:
        for low in (False, True):
            if fits(x, y, low) and (not low or kit.get("slide")):
                s = (x, y, low, jump)
                seen.add(s)
                q.append(s)
    while q:
        x, y, low, bud = q.popleft()
        cells.add((x, y))
        ground = not free(x, y + 1)
        if ground:
            bud = jump if not low else 0
        nxt = [(x - 1, y, low, bud), (x + 1, y, low, bud), (x, y + 1, low, 0 if not ground else bud)]
        if bud > 0:
            nxt.append((x, y - 1, low, bud - 1))
        if kit.get("slide"):
            nxt.append((x, y, not low, bud))
        for s in nxt:
            if s not in seen and fits(s[0], s[1], s[2]) and (not s[2] or kit.get("slide")):
                seen.add(s)
                q.append(s)
    return cells


def door_cells(d, rm):
    xs = range(max(0, d["x"][0] - 1), min(rm["w"], d["x"][1] + 2))
    return {(x, y) for x in xs for y in range(d["y"][0], d["y"][1] + 1)}


def story_index(spot):
    names = [m[2] if m else None for m in SP.MAJOR_IDS]
    if spot not in names:
        raise LogicError("%s is not a story spot" % spot)
    return names.index(spot), names


def kit_before(spots, gets, start, spot):
    """The kit once every story spot before `spot` (MARS's list order) is behind him, with the Quarantine Bay's spot
    (Malphas, on the way to Arachnus) and what he owns from New (`start`): which gates his souls break, Malphas's
    double jump, and the security level (MARS's levels 1-4 sit in its list among the story spots). gets[k] are row
    k's things as (kind, index)."""
    upto, names = story_index(spot)
    level = sum(1 for i, m in enumerate(SP.MAJOR_IDS) if m is None and i < upto)
    owned = set(start)
    for k, s in enumerate(spots):
        if (s.get("spot") and s["spot"] in names[:upto]) or ((s["area"], s["room"]) == SP.QUARANTINE_BAY and "x" in s):
            owned |= set(gets[k])
    kit = {g: any(x in owned for x in v) for g, v in GATE_SOULS.items()}
    kit["dj"] = ("ability soul", 2) in owned       # Malphas
    kit["level"] = level
    return kit


def story_before(spots, spot):
    """Row indexes the story's deal reaches before `spot`: the ability rows before it in MARS's list, and every
    other row of a sector the story visits before the spot's sector (soma_pickups.VISIT)."""
    upto, names = story_index(spot)
    boss = next(s for s in spots if s.get("spot") == spot)
    out = []
    for k, s in enumerate(spots):
        if s is boss:
            continue
        if s.get("spot") and s["spot"] in names:
            if names.index(s["spot"]) < upto:
                out.append(k)
        elif SP.VISIT[s["area"]] < SP.VISIT[boss["area"]]:
            out.append(k)
    return out


def meets(spots, gets, heavy, rows, room_ok):
    """The rows of `rows` that hold a heavy weapon (an index of `heavy`) and whose own room his kit reaches
    (room_ok(row) true). [(row index, weapon index)]."""
    return [(k, n) for k in rows for kind, n in gets[k] if kind == "weapon" and n in heavy and room_ok(k)]


def heavy_weapons(aria):
    """Aria's weapon indexes of the heavy class, read from the user's Aria ROM."""
    base = ARIA_WEAPONS - 0x08000000
    return {i for i in range(59) if aria[base + 28 * i + 8] == HEAVY}


def spot_reached(s, cells):
    c = cells.get((s["area"], s["room"]))
    if not c:
        return False
    return "x" not in s or (s["x"], s["y"]) in c or (s["x"], s["y"] + 1) in c     # his feet or his head on it


def room_reached(model, rom, s, kit):
    """Is the row's place reached inside its own room, from any door whose hatch his level opens? (Its tank's block,
    or the block under it for his head; an ability or event spot: anywhere in the room.)"""
    rm = model[(s["area"], s["room"])]
    starts = set()
    for d in fusion_doors.doors(rom, s["area"]):
        if d["room"] != s["room"]:
            continue
        cells = door_cells(d, rm)
        shut = [c for c in cells if rm["k"][c[1] * rm["w"] + c[0]].startswith("hatch")
                and int(rm["k"][c[1] * rm["w"] + c[0]][5]) > kit.get("level", 0)]
        if not shut:
            starts |= cells
    got = walk(rm, kit, starts)
    return bool(got) and ("x" not in s or (s["x"], s["y"]) in got or (s["x"], s["y"] + 1) in got)


def check(seed=None, fusion=None, aria=None):
    """The rule against the seed: for each spot of NEEDS, a heavy weapon at a row the story's deal reaches before it,
    whose own room his kit before it reaches. Returns {spot: (kit, [(row number, weapon name, where)])}; LogicError
    if a rule is not met."""
    seed = seed or SP.load()
    aria = aria or SP.aria_rom()
    fusion = fusion or fusion_base.rom("mars")
    model = rooms(fusion)
    heavy = heavy_weapons(aria)
    nm = SP.names(aria)
    gets = SP.resolve_gets(seed, aria)
    start = SP.resolve_start(seed, aria)
    spots = seed["spots"]
    out = {}
    for spot, need in NEEDS.items():
        kit = kit_before(spots, gets, start, spot)
        rows = story_before(spots, spot)
        ok = meets(spots, gets, heavy, rows, lambda k: room_reached(model, fusion, spots[k], kit))
        if not ok:
            raise LogicError("%s needs a %s before it: none is placed where the story's deal reaches before it and "
                             "his kit then reaches inside the room (%r)" % (spot, need, kit))
        out[spot] = (kit, [(k + 1, nm["weapon"][n], SP.where(spots[k])) for k, n in ok])
    return out


def main(argv):
    if len(argv) < 2 or argv[1] != "check":
        print(__doc__)
        return 2
    seed = SP.load(argv[2] if len(argv) > 2 else None)
    try:
        res = check(seed)
    except LogicError as e:
        print("FAIL", e)
        return 1
    for spot, (kit, rows) in res.items():
        print("OK %s needs a %s; the kit before it: %s" % (spot, NEEDS[spot], kit))
        for r in rows:
            print("   row %d %s (%s)" % r)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
