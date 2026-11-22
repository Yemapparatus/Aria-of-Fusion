"""The Soma mode's pickups in the playtest image itself (docs/design/m8-soma-pickups.md 12; src/soma/pickups.c): the
gaps round 1 left for lane P, each judged on the image make samus-mode builds, reached as a player reaches the
station (New as SOMA, Mina's question, Yes).

soma-pickups-playtest   The playtest image's options (as soma-quarantine-bay and soma-mode build it). One tracer session
                        on a blank chip, about 40 s; after the journey (soma_quarantine_bay.journey) each spot's room is
                        reached by Fusion's own room load from one of its doors (read from the image):
  hidden    Main Deck room 45 (door 102), the hidden tank at block (4, 6) (MARS's list: hidden; the seed's Short
            Sword): its clip is the hidden tank's (0x64) at the load. He walks LEFT and jumps up the two steps to
            stand beside it; three B swings there reveal it (since 2026-11-19 a swing acts with the beam's
            action at all three points of its front, and Fusion's TANK_WEAKNESS is beam, bomb, missile and power
            bomb, mf block.c, read: as her beam does; m8-soma-mode.md 56); its clip is put back to 0x64 for the
            spear. Back on the floor below (x >= 110
            px), a jump with UP+B thrown when his feet are 130 px or higher (the Winged Skeleton's spear, the soul a
            new game's Soma has; combat.c runs its tip through ClipdataProcess with the missile's action): the block
            is revealed (clip no longer 0x64). Then LEFT with jumps: he takes it, the box reads "Short Sword" /
            "Weapon", his record's Short Sword count (+0x58 + 3) goes 0 -> 1.
  start     (2026-11-18, m8-soma-pickups.md 18: "Grave keeper won't be a pickup, soma will start with it by default";
            2026-11-20, 38: "Start Soma with Kicker Skeleton for now") the seed's `start` is Grave Keeper and Kicker
            Skeleton, and at the station after the journey his record holds both owned once and switched on (+0x136
            low nibble 1, +0x137 high nibble 1, +0x13A bits 0 and 3), from New: written by the Aria unit after Aria's
            new game; his abilities on the station are those two (0x09).
  first     (2026-11-18, m8-soma-pickups.md 14) Main Deck room 35 (door 78), the first canister of the deal, at block
            (14, 65) (his position written into the block, as the slice spike does): its four souls (Bat, Skeleton,
            Merman, Zombie Officer since Grave Keeper left the canisters) named in the box in the seed's order, their
            owned nibbles set and nothing else of his record changed.
  canister  Sector 3 room 35 (door 79), a canister of five souls at block (15, 86). The box names them in the seed's
            order on two lines and counts the ones that did not fit (" +N", P3); all five owned nibbles set, nothing
            else. (Until 2026-11-18 this step took Main Deck room 69's canister, then Sector 5 room 50's while it
            held five souls with Grave Keeper, then Sector 1 room 52's, whose names all fit since round 4's box.)
  core-x    The Main Deck's data room (door 90), LEFT 40 frames, then the ability Core-X written at him (as the
            soma-pickups-major check and the slice spike poke it: no boss is fought here), Arachnus's (sprite 0x3F,
            MARS number 1) and then Zazabi's (0x44, number 5): each sets MARS's bit, the box's first page reads the
            seed's thing and its description (round 4, tools/soma_pickups.py box_pages), his record changes in that thing's
            bytes only (Skeleton Blaze's nibble and switch; the Giant Bat's nibble). Round 6's playtest batches
            (m8-soma-pickups.md 46, 49): then Yakuza's (0x47, number 14): Hippogryph, its description Aria's own,
            "Perform a high jump by pressing L in lid-jump." (the lead, 2026-11-21, of its "lid-jump": "That's funny.
            In that case leave it"), Hippogryph's nibble and switch.
  extra     (round 6's third batch, m8-soma-pickups.md 50: "Add the Hard Mode and Boss Rush items and Chaos Ring to the
            ... rando pool") Sector 2 room 50 by a door of it (read from the image), its Power Bomb Tank spot at block
            (3, 7), which gives the first of the pool's additions (soma_pickups.extra_things: Kaiser Knuckle, Aria's
            Hard Mode pickup of castle room 02-00) in place of a surplus Mana Prism: he stands on it, his touch takes it,
            the box's first page is the seed's thing and its description, and his record's Kaiser Knuckle count
            (+0x58 + 51) goes 0 -> 1, nothing else.
Mutations (SOMA_PLAYTEST_MUTATE): four (SOMA_MUT_PK_FOUR: names cut at two lines with no count, as round 1) fails
canister; major (SOMA_MUT_PK_MAJOR: his ability spots give MARS's item) fails core-x; samus (SOMA_MUT_PK_SAMUS: his
tank spots give MARS's item) fails hidden, first and canister; gk (the image built with the table as before the
lead's note, Grave Keeper in the first canister and no `start`: tools/soma_pickups.py placement(grave_keeper_out=False),
seed_doc(start=[])) fails start and first; kick (the image built with the seed as before the lead's decision of
2026-11-20: Kicker Skeleton in Sector 4 room 15's canister, `start` Grave Keeper alone: placement(kicker_start=False),
seed_doc(start=[GRAVE_KEEPER])) fails start; hippo (SOMA_MUT_TEXT_HIPPOGRYPH_MID: the batch's "mid-jump") fails core-x;
extras (the image built with the seed as before the lead's note of 2026-11-21: placement(extras=False), the spot's
Mana Prism) fails extra.
"""
import json
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import soma_quarantine_bay as Q
from .soma_pickups import box_model, box_text, SEED, PK, REC, strike
from .soma_pickups_major import core_x, MISC_MAJORS, SPRITES, SPR, expected_bytes

import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"four": "SOMA_MUT_PK_FOUR", "major": "SOMA_MUT_PK_MAJOR", "samus": "SOMA_MUT_PK_SAMUS",
               "hippo": "SOMA_MUT_TEXT_HIPPOGRYPH_MID"}
S_MP = 0x03006032
HIDDEN = (45, 102, 4, 6)                 # room, a door of it, the block
FIRST = (0, 35, 78, 14, 65)              # area, room, a door of it, the block: the deal's first canister
CANISTER = (3, 35, 79, 15, 86)           # five souls whose names do not all fit (round 4: pixel widths; Sector 1
                                         # room 52's, here until then, all fit now)
DATA_ROOM, DATA_DOOR = 39, 90
CORES = [(0x3F, 1, "Arachnus"), (0x44, 5, "Zazabi"), (0x47, 14, "Yakuza")]   # Yakuza: round 6's batch
EXTRA = (2, 50, 3, 7)                    # area, room, block: the first addition's spot (Kaiser Knuckle; round 6's third)
WORD = SP.WORDS


def doors_ok(rom):
    p = struct.unpack_from("<I", rom, Q.AREA_DOORS - 0x08000000)[0] - 0x08000000
    return all(rom[p + 12 * d] and rom[p + 12 * d + 1] == r
               for r, d in ((HIDDEN[0], HIDDEN[1]), (DATA_ROOM, DATA_DOOR))) and all(
        Q.door_room(rom, a, d) == r for a, r, d, _, _ in (FIRST, CANISTER))


def text(t):
    return box_text(t)


def take(t, maxf, keys, shot):
    """keys(f) each frame until MARS's touch (LastTankCollected), then the box (pictured): (touched at, closed after,
    text)."""
    for f in range(maxf):
        if t.read(Q.LAST_TANK, 16):
            t.keys("none")
            closed, txt = Q.box(t, shot)
            return f, closed, txt
        t.keys(keys(f))
        t.run(1)
    t.keys("none")
    return None, None, None


def rec(t):
    return bytes(t.mem(REC + 0x10, 0x190))


def diff(a, b, skip=range(0x1E, 0x22)):
    return {"+0x%X" % i: "%02x->%02x" % (a[i], b[i]) for i in range(len(a)) if a[i] != b[i] and i not in skip}


def want_bytes(things):
    out = {}
    for kind, n in things:
        for off, v in expected_bytes(kind, n).items():
            out[off - 0x10] = out.get(off - 0x10, 0) + v
    return out


def hidden_step(t, out, want, things, revealed=None):
    r = {"loaded": Q.load_room_from(t, 0, HIDDEN[1])}
    bx, by = HIDDEN[2], HIDDEN[3]
    r["clip_at_load"] = Q.block(t, 0x18, bx, by)
    want(r["loaded"] == [0, HIDDEN[0]] and r["clip_at_load"] == 0x64, "room 45's hidden tank at the load: %r", r)
    for _ in range(2):                                   # up the two steps beside it
        t.keys("LEFT")
        t.run(60)
        t.keys("LEFT+A")
        t.run(14)
        t.keys("LEFT")
        t.run(30)
    t.keys("none")
    t.run(20)
    r["beside"] = [t.read(Q.F_X, 16) // 4, t.read(Q.F_Y, 16) // 4]
    for _ in range(3):
        t.keys("B")
        t.run(4)
        t.keys("none")
        t.run(36)
    r["clip_after_swings"] = Q.block(t, 0x18, bx, by)
    want(r["clip_after_swings"] != 0x64, "his swings left the hidden tank hidden (clip %#x)", r["clip_after_swings"])
    data, stride = t.read(Q.LAYERS + 0x18, 32), t.read(Q.LAYERS + 0x18 + 4, 16)
    t.write(data + 2 * (by * stride + bx), 16, 0x64)     # hidden again, for the spear below
    t.keys("RIGHT")
    t.run(20)
    t.keys("none")
    t.run(10)
    t.keys("LEFT")
    t.run(1)
    t.keys("none")
    t.run(10)
    r["throw_from"] = [t.read(Q.F_X, 16) // 4, t.read(Q.F_Y, 16) // 4]
    want(r["throw_from"][0] >= 110, "not far enough from the step to throw: %r", r["throw_from"])
    mp0, thrown = t.read(S_MP, 16), None
    t.keys("A")
    for f in range(70):
        if thrown is None and f > 2 and t.read(Q.F_Y, 16) // 4 <= 130:
            t.keys("A+UP+B")
            thrown = f
        elif thrown is not None and f == thrown + 3:
            t.keys("none")
        t.run(1)
    t.keys("none")
    t.run(30)
    r["thrown_at"], r["mp"] = thrown, [mp0, t.read(S_MP, 16)]
    r["clip_after_throw"] = Q.block(t, 0x18, bx, by)
    t.shot(os.path.join(out, "1-hidden-revealed.png"))
    if revealed:                                         # soma-pickup-pictures judges the revealed tank's picture
        revealed(t)
    want(thrown is not None and r["mp"][1] < mp0, "no spear thrown in the jump: %r", r)
    want(r["clip_after_throw"] != 0x64, "the spear did not reveal the hidden tank")
    rec0 = rec(t)
    r["touched"], r["closed"], r["text"] = take(t, 240, lambda f: "LEFT+A" if 30 <= f % 70 < 44 else "LEFT",
                                                     os.path.join(out, "1-hidden-box.png"))
    t.run(10)
    r["record"] = diff(rec0, rec(t))
    exp = want_bytes(things)
    want(r["touched"] is not None and r["closed"] is not None, "the revealed tank was not taken: %r", r)
    want((r["text"] or [])[:2] == box_model(things)[0], "the hidden tank's box: %r", r["text"])
    want({int(k, 16): int(v[-2:], 16) - int(v[:2], 16) for k, v in r["record"].items()} == exp,
         "the hidden tank changed his record %r", r["record"])
    return r


def door_into(rom, area, room):
    """A door of the area whose room is `room` (Fusion's door table, read from the image)."""
    return next((d for d in range(256) if Q.door_room(rom, area, d) == room), None)


def extra_step(t, out, want, rom, things):
    area, room, x, y = EXTRA
    r = {"loaded": Q.load_room_from(t, area, door_into(rom, area, room))}
    want(r["loaded"] == [area, room], "extra: not in room %d/%d: %r", area, room, r["loaded"])
    rec0 = rec(t)
    r["strike"] = strike(t, x, y, on=20, swing=False)
    r["touched"], r["closed"], r["text"] = take(t, 120, lambda f: "none", os.path.join(out, "4-extra-box.png"))
    t.run(10)
    r["record"] = diff(rec0, rec(t))
    want(r["touched"] is not None and r["closed"] is not None, "extra: the spot was not taken: %r", r)
    want((r["text"] or [])[:2] == box_model(things)[0], "extra: the box %r, wanted %r", r["text"], box_model(things)[0])
    want({int(k, 16): int(v[-2:], 16) - int(v[:2], 16) for k, v in r["record"].items()} == want_bytes(things),
         "extra: the spot changed his record %r", r["record"])
    return r


def box_names(lines, names):
    """The box's two lines as a canister's: the names listed in order, then " +N" for the ones that did not fit."""
    joined, more = ", ".join(lines), 0
    if " +" in joined:
        joined, n = joined.rsplit(" +", 1)
        more = int(n) if n.isdigit() else -1
    listed = joined.split(", ")
    return listed == names[:len(listed)] and len(listed) + more == len(names) and (more == 0) == (len(listed) == len(names))


def canister_step(t, out, want, spot, things, names, tag):
    area, room, door, x, y = spot
    r = {"loaded": Q.load_room_from(t, area, door)}
    want(r["loaded"] == [area, room], "%s: not in room %d/%d: %r", tag, area, room, r["loaded"])
    rec0 = rec(t)
    r["strike"] = strike(t, x, y)                 # round 5: on it (the touch refused), then his swing
    want(not r["strike"]["touched"] and r["strike"]["refused"] > 0, "%s: taken by his touch, or the touch not "
         "refused: %r", tag, r["strike"])
    r["touched"], r["closed"], r["text"] = take(t, 120, lambda f: "none", os.path.join(out, "2-%s-box.png" % tag))
    t.run(10)
    r["record"] = diff(rec0, rec(t))
    r["names"] = names
    want(r["touched"] is not None and r["closed"] is not None, "%s: the canister was not taken: %r", tag, r)
    want(box_names((r["text"] or [])[:2], names), "%s: the canister's box %r does not list %r", tag, r["text"], names)
    want({int(k, 16): int(v[-2:], 16) - int(v[:2], 16) for k, v in r["record"].items()} == want_bytes(things),
         "%s: the canister changed his record %r", tag, r["record"])
    return r


def core_step(t, out, want, seed_things, seed_names):
    r = {"loaded": Q.load_room_from(t, 0, DATA_DOOR)}
    want(r["loaded"] == [0, DATA_ROOM], "not in the data room: %r", r["loaded"])
    t.keys("LEFT")
    t.run(40)
    t.keys("none")
    t.run(5)
    for sid, bit, spot in CORES:
        e = r[spot] = {}
        rec0 = rec(t)
        core_x(t, sid)
        given = seen = None
        for f in range(700):
            if given is None and t.read(MISC_MAJORS, 32) >> bit & 1:
                given = f
            up = any(t.read(SPRITES + i * SPR, 16) & 1 and t.read(SPRITES + i * SPR + 0x1D, 8) == 0x21
                     for i in range(24))
            if given is not None and up and seen is None:
                seen = f
            if seen is not None and f == seen + 40:
                e["text"] = text(t)
                t.shot(os.path.join(out, "3-%s-box.png" % spot.lower()))
            if seen is not None and not up:
                e["closed"] = f
                break
            t.keys("A" if seen is not None and f % 40 == 20 else "none")
            t.run(1)
        t.keys("none")
        t.run(30)
        e.update(given=given, box=seen, record=diff(rec0, rec(t)))
        want(given is not None and seen is not None and e.get("closed"), "%s's Core-X: %r", spot, e)
        want((e.get("text") or [])[:2] == seed_names[spot], "%s's box %r, wanted %r", spot, e.get("text"),
             seed_names[spot])
        want({int(k, 16): int(v[-2:], 16) - int(v[:2], 16) for k, v in e["record"].items()}
             == want_bytes(seed_things[spot]), "%s's Core-X changed his record %r", spot, e["record"])
    return r


def soma_pickups_playtest(check="soma-pickups-playtest", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_PLAYTEST_MUTATE", "")
    seed_file = SEED
    if mut == "gk":                          # the table as before the lead's note of 2026-11-18
        seed_file = os.path.join(out, "seed-mut-gk.json")
        with open(seed_file, "w", encoding="utf-8") as f:
            json.dump(SP.seed_doc(SP.placement(grave_keeper_out=False, kicker_start=False), start=[]), f, indent=1)
    if mut == "kick":                        # the seed as before the lead's decision of 2026-11-20
        seed_file = os.path.join(out, "seed-mut-kick.json")
        with open(seed_file, "w", encoding="utf-8") as f:
            json.dump(SP.seed_doc(SP.placement(kicker_start=False), start=[SP.GRAVE_KEEPER]), f, indent=1)
    if mut == "extras":                      # the seed as before the lead's note of 2026-11-21
        seed_file = os.path.join(out, "seed-mut-extras.json")
        with open(seed_file, "w", encoding="utf-8") as f:
            json.dump(SP.seed_doc(SP.placement(extras=False)), f, indent=1)
    img, info = Q.build_image(check, mut, MUT_DEFINES, base, seed=seed_file)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    rom = open(img, "rb").read()
    want(doors_ok(rom), "a door of Main Deck rooms 45, 35 or 39 or Sector 3 room 35 is not where this check reads it")
    seed = SP.load(SEED)
    aria = SP.aria_rom()
    gets = SP.resolve_gets(seed, aria)
    nm = SP.names(aria)

    def row(**kw):
        k = [i for i, s in enumerate(seed["spots"]) if all(s.get(a) == v for a, v in kw.items())]
        want(len(k) == 1, "the seed row %r", kw)
        return gets[k[0]] if k else []
    hid = row(area=0, room=HIDDEN[0], x=HIDDEN[2], y=HIDDEN[3])
    first = row(area=FIRST[0], room=FIRST[1], x=FIRST[3], y=FIRST[4])
    can = row(area=CANISTER[0], room=CANISTER[1], x=CANISTER[3], y=CANISTER[4])
    cores = {spot: row(spot=spot) for _, _, spot in CORES}
    extra = row(area=EXTRA[0], room=EXTRA[1], x=EXTRA[2], y=EXTRA[3])
    want(extra == [SP.extra_things()[0][0]], "the seed's Sector 2 room 50 spot is not the first addition: %r", extra)
    want(len(first) == 4 and SP.GRAVE_KEEPER not in first, "the first canister is not four souls without Grave Keeper: %r",
         first)
    want(len(can) == 5 and SP.GRAVE_KEEPER not in can, "the canister is not five souls without Grave Keeper: %r", can)
    want(seed.get("start") == [["ability soul", nm["ability soul"][n]] for _, n in (SP.GRAVE_KEEPER, SP.KICKER_SKELETON)],
         "the seed's start is not Grave Keeper and Kicker Skeleton: %r", seed.get("start"))
    if P:
        res["problems"] = P
        return False, res
    core_names = {s: box_model(c)[0] for s, c in cores.items()}       # round 4: the name and its description
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=100)
    p = AP.Play(t, P)
    try:
        res["journey"] = Q.journey(t, p, P, want, seed=seed_file)
        r0 = rec(t)
        res["start"] = {"grave_keeper": {"owned": r0[0x136] & 0x0F, "on": r0[0x13A] & 1},
                        "kicker_skeleton": {"owned": r0[0x137] >> 4, "on": r0[0x13A] >> 3 & 1},
                        "abilities": res["journey"].get("abilities")}
        want(res["start"] == {"grave_keeper": {"owned": 1, "on": 1}, "kicker_skeleton": {"owned": 1, "on": 1},
                              "abilities": 0x09},
             "start: his record at the station does not hold Grave Keeper and Kicker Skeleton owned and switched on "
             "from New, or his abilities are not those two (0x09): %r", res["start"])
        res["hidden"] = hidden_step(t, out, want, hid)
        res["first"] = canister_step(t, out, want, FIRST, first, [nm[k][i] for k, i in first], "first")
        res["canister"] = canister_step(t, out, want, CANISTER, can, [nm[k][i] for k, i in can], "canister")
        res["core_x"] = core_step(t, out, want, cores, core_names)
        res["extra"] = extra_step(t, out, want, rom, extra)
    finally:
        t.close()
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"soma-pickups-playtest": soma_pickups_playtest}
