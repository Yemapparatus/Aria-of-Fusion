"""The Soma mode's pickups in the playtest image itself (docs/design/m8-soma-pickups.md 12; src/soma/pickups.c): the
gaps round 1 left for lane P, each judged on the image make samus-mode builds, reached as a player reaches the
station (New as SOMA, Mina's question, Yes).

soma-pickups-playtest   The playtest image's options (as soma-quarantine-bay and soma-mode build it). One tracer session
                        on a blank chip, about 40 s; after the journey (soma_quarantine_bay.journey) each spot's room is
                        reached by Fusion's own room load from one of its doors (read from the image):
  hidden    Main Deck room 45 (door 102), the hidden tank at block (4, 6) (MARS's list: hidden; the seed's Short
            Sword): its clip is the hidden tank's (0x64) at the load. He walks LEFT and jumps up the two steps to
            stand beside it; three B swings there leave it hidden (his sword has no block action: Fusion's
            TANK_WEAKNESS is beam, bomb, missile and power bomb, mf block.c, read). Back on the floor below (x >= 110
            px), a jump with UP+B thrown when his feet are 130 px or higher (the Winged Skeleton's spear, the soul a
            new game's Soma has; combat.c runs its tip through ClipdataProcess with the missile's action): the block
            is revealed (clip no longer 0x64). Then LEFT with jumps: he takes it, the box reads "Short Sword" /
            "Weapon", his record's Short Sword count (+0x58 + 3) goes 0 -> 1.
  canister  Main Deck room 69 (door 162), the canister of five souls at block (29, 29) (his position written into
            the block, as the slice spike does: it lies far up the room): the box's first line "Killer Fish, Dead
            Warrior", its second "Blue Crow, Peeping Eye +1" (the fifth counted, P3), all five owned nibbles set.
  core-x    The Main Deck's data room (door 90), LEFT 40 frames, then the ability Core-X written at him (as the
            soma-pickups-major check and the slice spike poke it: no boss is fought here), Arachnus's (sprite 0x3F,
            MARS number 1) and then Zazabi's (0x44, number 5): each sets MARS's bit, the box reads the seed's thing
            and kind (Skeleton Blaze / Ability soul; Giant Bat / Blue soul), his record changes in that thing's
            bytes only (Skeleton Blaze's nibble and switch; the Giant Bat's nibble).
Mutations (SOMA_PLAYTEST_MUTATE): four (SOMA_MUT_PK_FOUR: names cut at two lines with no count, as round 1) fails
canister; major (SOMA_MUT_PK_MAJOR: his ability spots give MARS's item) fails core-x; samus (SOMA_MUT_PK_SAMUS: his
tank spots give MARS's item) fails hidden and canister.
"""
import json
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import soma_quarantine_bay as Q
from .soma_pickups import decode, SEED, PK, REC
from .soma_pickups_major import core_x, MISC_MAJORS, SPRITES, SPR, expected_bytes

import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"four": "SOMA_MUT_PK_FOUR", "major": "SOMA_MUT_PK_MAJOR", "samus": "SOMA_MUT_PK_SAMUS"}
S_MP = 0x03006032
HIDDEN = (45, 102, 4, 6)                 # room, a door of it, the block
CANISTER = (69, 162, 29, 29)
DATA_ROOM, DATA_DOOR = 39, 90
CORES = [(0x3F, 1, "Arachnus"), (0x44, 5, "Zazabi")]
WORD = {"item": "Item", "weapon": "Weapon", "armor": "Armor", "red soul": "Red soul", "blue soul": "Blue soul",
        "yellow soul": "Yellow soul", "ability soul": "Ability soul"}


def doors_ok(rom):
    p = struct.unpack_from("<I", rom, Q.AREA_DOORS - 0x08000000)[0] - 0x08000000
    return all(rom[p + 12 * d] and rom[p + 12 * d + 1] == r
               for r, d in ((HIDDEN[0], HIDDEN[1]), (CANISTER[0], CANISTER[1]), (DATA_ROOM, DATA_DOOR)))


def text(t):
    return decode([t.read(PK + 0x10 + 2 * i, 16) for i in range(56)])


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


def hidden_step(t, out, want, things):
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
    want(r["clip_after_swings"] == 0x64, "his swings revealed the hidden tank (clip %#x)", r["clip_after_swings"])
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
    want(thrown is not None and r["mp"][1] < mp0, "no spear thrown in the jump: %r", r)
    want(r["clip_after_throw"] != 0x64, "the spear did not reveal the hidden tank")
    rec0 = rec(t)
    r["touched"], r["closed"], r["text"] = take(t, 240, lambda f: "LEFT+A" if 30 <= f % 70 < 44 else "LEFT",
                                                     os.path.join(out, "1-hidden-box.png"))
    t.run(10)
    r["record"] = diff(rec0, rec(t))
    exp = want_bytes(things)
    want(r["touched"] is not None and r["closed"] is not None, "the revealed tank was not taken: %r", r)
    want((r["text"] or [])[:2] == ["Short Sword", "Weapon"], "the hidden tank's box: %r", r["text"])
    want({int(k, 16): int(v[-2:], 16) - int(v[:2], 16) for k, v in r["record"].items()} == exp,
         "the hidden tank changed his record %r", r["record"])
    return r


def canister_step(t, out, want, things, names):
    r = {"loaded": Q.load_room_from(t, 0, CANISTER[1])}
    want(r["loaded"] == [0, CANISTER[0]], "not in room 69: %r", r["loaded"])
    rec0 = rec(t)
    for _ in range(3):
        t.write(Q.F_X, 16, CANISTER[2] * 64 + 32)
        t.write(Q.F_Y, 16, (CANISTER[3] + 1) * 64 - 1)
        t.run(1)
    r["touched"], r["closed"], r["text"] = take(t, 120, lambda f: "none", os.path.join(out, "2-canister-box.png"))
    t.run(10)
    r["record"] = diff(rec0, rec(t))
    line1 = ", ".join(names[:2])
    line2 = ", ".join(names[2:4]) + " +%d" % (len(names) - 4)
    want(r["touched"] is not None and r["closed"] is not None, "the canister was not taken: %r", r)
    want((r["text"] or [])[:2] == [line1, line2], "the canister's box %r, wanted %r", r["text"], [line1, line2])
    want({int(k, 16): int(v[-2:], 16) - int(v[:2], 16) for k, v in r["record"].items()} == want_bytes(things),
         "the canister changed his record %r", r["record"])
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
    img, info = Q.build_image(check, mut, MUT_DEFINES, base)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    rom = open(img, "rb").read()
    want(doors_ok(rom), "a door of rooms 45, 69 or 39 is not where this check reads it")
    seed = SP.load(SEED)
    aria = SP.aria_rom()
    gets = SP.resolve_gets(seed, aria)
    nm = SP.names(aria)

    def row(**kw):
        k = [i for i, s in enumerate(seed["spots"]) if all(s.get(a) == v for a, v in kw.items())]
        want(len(k) == 1, "the seed row %r", kw)
        return gets[k[0]] if k else []
    hid = row(area=0, room=HIDDEN[0], x=HIDDEN[2], y=HIDDEN[3])
    can = row(area=0, room=CANISTER[0], x=CANISTER[2], y=CANISTER[3])
    cores = {spot: row(spot=spot) for _, _, spot in CORES}
    want(len(can) == 5, "the room 69 canister is not five souls: %r", can)
    if P:
        res["problems"] = P
        return False, res
    core_names = {s: [nm[c[0][0]][c[0][1]], WORD[c[0][0]]] for s, c in cores.items()}
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=100)
    p = AP.Play(t, P)
    try:
        res["journey"] = Q.journey(t, p, P, want)
        res["hidden"] = hidden_step(t, out, want, hid)
        res["canister"] = canister_step(t, out, want, can, [nm[k][i] for k, i in can])
        res["core_x"] = core_step(t, out, want, cores, core_names)
    finally:
        t.close()
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"soma-pickups-playtest": soma_pickups_playtest}
