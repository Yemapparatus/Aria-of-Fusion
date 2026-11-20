"""The Quarantine Bay's tank in the Soma mode (docs/design/m8-soma-pickups.md 12; src/soma/pickups.c soma_pk_room_tanks,
patch soma-pk-room): the double jump (Malphas) the lead placed there is taken by a new game's Soma on his first visit,
and his double jump works after it.

soma-quarantine-bay   The playtest image (as make samus-mode and the soma-mode check build it: bare MARS base, the hero
                      units, the front end with the hero question, --samus-mode, both modes' pickups). One tracer
                      session on a blank chip, about 40 s:
  journey   New as SOMA, the castle's opening skipped (A, START), Mina's question, Yes: Fusion's own release under
            the ship (as the soma-mode check judges it), a RIGHT tap; he is the hero there with what the seed's
            `start` switches on alone (the Soma unit's abilities 0x09 since 2026-11-20: the back-dash and Kicker
            Skeleton's kick, tools/soma_pickups.py start_abilities; no double jump).
  room      Fusion's own room load from door 167 of the Main Deck (read from the image: Main Deck room 71's only
            door), as a door's touch leads to it. The room is Main Deck room 71; its loaded clipdata holds the tank of
            the generator's add (combined.json soma_pickups.room_adds: clip 0x62, the room's first tank) at the
            seed's block (6, 9), its BG1 a tank picture (MARS's 0x40-0x5F range), lane P's add counter 1. On the bare
            base the room's own data has air there (m8-soma-pickups.md 12, measured by the generator).
  before    Two jumps where he stands: A held 10 frames; then A held 10 frames, let go, A again at frame 16. No
            double jump (the Soma unit's djUsed stays 0) and the same top for both.
  walk      LEFT held, A at each wall: he walks to the tank on his own (the room's two pillars jumped); round 5
            (m8-soma-pickups.md 32: a canister breaks by a hit) three frames standing in its block do not take it,
            then B: his swing takes it, the box's lines are Malphas's (the unit's text decoded; picture 2-box.png), the
            box closes with A, MARS's collected flag removes the block (clip 0 after); his record: Malphas's owned
            nibble (+0x137 low nibble) 0 -> 1 and its switch (+0x13A bit 2) set, nothing else of his souls (the
            byte's high nibble, Kicker Skeleton's from New since 2026-11-20, as it was); his
            abilities then have bit 2 (double jump); the chip's record holds both.
  again     The room loaded again from its door: the tank is not there (MARS's collected bit removes the add: clip 0).
  after     There, the two jumps again: the second press now lifts him (djUsed 1) at least 12 px higher than the
            single jump. (Made at the door, as before, away from the room's Hornoad: by the tank a first run's second
            jump did not leave the ground.)
Mutation (SOMA_QB_MUTATE=room, define SOMA_MUT_PK_ROOM: the bare base's room as before the piece, nothing added): no
tank, no Malphas, no double jump; must make the check fail.
"""
import json
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import heroes_play as H
from . import samus_mode as M
from .soma_pickups import box_model, box_text, SEED, PK, REC

import savelayout  # noqa: E402
import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"room": "SOMA_MUT_PK_ROOM"}
F_X, F_Y = 0x0300125A, 0x0300125C                 # mf gSamusData x, y (sub-pixels; the unit keeps his there)
F_AREA, F_ROOM, F_DOOR, F_SUB1 = 0x0300002C, 0x0300002D, 0x0300002E, 0x03000BE0
LAYERS = 0x03000084                               # MARS LevelLayers: per layer u32 data, u16 stride (BG1 +8, clip +0x18)
LAST_TANK = 0x03004FA4                            # MARS LastTankCollected
AREA_DOORS = 0x0879B894                           # MARS AreaDoorsPtrs: 12-byte doors, +1 the room
SPRITES, SPR = 0x03000140, 0x38
ABIL, DJ_USED = 0x03006022, 0x03006025            # soma.c state +0x22 abilities, +0x25 double jump spent
QB_AREA, QB_ROOM, QB_DOOR, QB_X, QB_Y = 0, 71, 167, 6, 9
MALPHAS = 2                                       # ability soul 2 (the seed's Quarantine Bay row)
TANK_BLOCK = (6, 9)                               # the seed's block of it (Main Deck room 71)


def block(t, layer, x, y):
    data, stride = t.read(LAYERS + layer, 32), t.read(LAYERS + layer + 4, 16)
    return t.read(data + 2 * (y * stride + x), 16)


def door_room(rom, area, door):
    p = struct.unpack_from("<I", rom, AREA_DOORS - 0x08000000 + 4 * area)[0] - 0x08000000
    d = rom[p + 12 * door:p + 12 * door + 12]
    return d[1] if d[0] else None


def load_room_from(t, area, door):
    """Fusion's own room load from a door of the room (as a door's touch leads to it), until in play."""
    t.write(F_AREA, 8, area)
    t.write(F_DOOR, 8, door)
    t.write(F_SUB1, 16, 0)
    for f in range(240):
        t.run(1)
        if f > 10 and t.read(F_SUB1, 16) == 2:
            break
    t.run(10)
    return [t.read(F_AREA, 8), t.read(F_ROOM, 8)]


def load_room(t):
    return load_room_from(t, QB_AREA, QB_DOOR)


def build_image(check, mut, defines, base, seed=SEED):
    """The playtest image (the options of make samus-mode, as the soma-mode check builds it), with a mutation (a
    define, or another seed file: soma-pickups-playtest's gk)."""
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts(base))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json", soma_pickups=seed))
    if mut in defines:
        opts["defines"] = {defines[mut]: 1}
    return C.build_variant(check + ("-mut-" + mut if mut else ""), units="all", front_end=True, hero_screen=True,
                           hero_units=True, links=sm["links"], **opts)


def journey(t, p, P, want, seed=SEED):
    """New as SOMA on a blank chip, the castle's opening skipped (A, START), Mina's question, Yes, Fusion's release
    under the ship, a RIGHT tap: he is the hero at the station with the abilities the image's seed (`seed`) gives a new
    Soma from New and no other: the back-dash (Grave Keeper) and, since 2026-11-20, Kicker Skeleton's dive kick
    (tools/soma_pickups.py start_abilities, m8-soma-pickups.md 38); no double jump."""
    res = {}
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, 1, P, "New as SOMA")
    for _ in range(200):
        t.run(1)
    for _ in range(30):
        p.press("A", 4, 12)
    p.press("START", 4, 20)
    q = M.talk(p, M.MINA_X)
    want(q.get("presses") is not None, "Mina's question did not open: %r", q)
    M.go_yes(p, P, "yes")
    rel = res["release"] = M.release(t)
    want(M.released(rel), "no release under the ship: %r", rel)
    t.keys("RIGHT")
    t.run(2)
    t.keys("none")
    t.run(20)
    res.update(soma=t.read(0x03006000, 8), abilities=t.read(ABIL, 8), start=SP.start_abilities(SP.load(seed)))
    want(res["soma"] == 1 and res["abilities"] == res["start"] and not res["abilities"] & 4,
         "not Soma with his seed's abilities from New only: %r", res)
    return res


def jumps(t):
    """A single jump (A 10 frames) and a jump with a second press (A 10 frames, let go, A at frame 16): the top of
    each (px above where he stood) and the unit's double-jump flag."""
    out = []
    for second in (False, True):
        y0, top, dj = t.read(F_Y, 16), None, 0
        t.keys("A")
        for f in range(80):
            if f == 10:
                t.keys("none")
            if second and f == 16:
                t.keys("A")
            if second and f == 22:
                t.keys("none")
            t.run(1)
            y = t.read(F_Y, 16)
            top = y if top is None or y < top else top
            dj |= t.read(DJ_USED, 8)
        t.keys("none")
        t.run(40)
        out.append({"rise_px": (y0 - top) // 4, "dj": dj, "back": t.read(F_Y, 16) == y0})
    return out


def walk_to_tank(t, maxf=900, spot_x=None, on=None):
    """LEFT (A at a wall) to the tank. Round 5 (m8-soma-pickups.md 32: a canister breaks by a hit, not a touch): with
    spot_x (its block), once his middle has been in that block for three frames he stops and swings (B); `on` gets
    the frames he stood in it before the swing (its touch must not take it then)."""
    lastx, still, trail, inside = None, 0, [], 0
    for f in range(maxf):
        if t.read(LAST_TANK, 16):
            t.keys("none")
            return f, trail
        x = t.read(F_X, 16)
        still = still + 1 if x == lastx else 0
        lastx = x
        if spot_x is not None and x // 64 == spot_x:
            inside += 1
            if inside >= 3:
                if on is not None and not on:
                    on.append(inside)
                t.keys("B" if f % 20 < 2 else "none")
                t.run(1)
                continue
        t.keys("LEFT+A" if still >= 4 and f % 30 < 14 else "LEFT")
        t.run(1)
        if f % 30 == 0:
            trail.append([f, x // 4, t.read(F_Y, 16) // 4])
    t.keys("none")
    return None, trail


def box(t, shot):
    """From the touch: the box pictured and the unit's text read 40 frames on, A every 40 frames until MARS's touch
    has ended. Returns (frames, the text's lines)."""
    text = None
    for f in range(700):
        if f == 40:
            t.shot(shot)
            text = box_text(t)
        if f > 40 and not t.read(LAST_TANK, 16):
            t.keys("none")
            return f, text
        t.keys("A" if f % 40 == 20 else "none")
        t.run(1)
    t.keys("none")
    return None, text


def chip_record(t, S):
    chip = bytes(t.sram())
    row = S.shared_row(0, True)
    blk = S.unpack_shared(chip[row:row + S.sb_used])
    return blk and blk["valid"]["soma"] and bytes(blk["records"]["soma"])


def soma_quarantine_bay(check="soma-quarantine-bay", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_QB_MUTATE", "")
    img, info = build_image(check, mut, MUT_DEFINES, base)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    rom = open(img, "rb").read()
    adds = [a for a in (info.get("soma_pickups") or {}).get("room_adds", [])
            if (a["area"], a["room"], a["x"], a["y"]) == (QB_AREA, QB_ROOM, QB_X, QB_Y)]
    res["room_add"] = adds
    want(len(adds) == 1, "the build wrote no add for the Quarantine Bay: %r", info.get("soma_pickups"))
    want(door_room(rom, QB_AREA, QB_DOOR) == QB_ROOM, "door %d of the Main Deck is not in room %d", QB_DOOR, QB_ROOM)
    seed = SP.load(SEED)
    row = [s for s in seed["spots"] if (s["area"], s["room"], s.get("x"), s.get("y")) == (QB_AREA, QB_ROOM, QB_X, QB_Y)]
    want(len(row) == 1 and row[0]["gets"] == [["ability soul", "Malphas"]], "the seed's Quarantine Bay row: %r", row)
    if P:
        res["problems"] = P
        return False, res
    S = savelayout.load()
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=100)
    p = AP.Play(t, P)
    try:
        res["journey"] = journey(t, p, P, want)

        room = res["room"] = {"loaded": load_room(t)}
        room.update(clip=block(t, 0x18, QB_X, QB_Y), bg1=block(t, 0x08, QB_X, QB_Y), pk=bytes(t.mem(PK, 0x10)).hex())
        t.shot(os.path.join(out, "1-room.png"))
        want(room["loaded"] == [QB_AREA, QB_ROOM], "not in the Quarantine Bay: %r", room["loaded"])
        want(room["clip"] == int(adds[0]["clip"], 16), "no tank in the loaded room at (6, 9): clip %#x", room["clip"])
        want(0x40 <= room["bg1"] < 0x60, "no tank picture at (6, 9): BG1 %#x", room["bg1"])
        want(t.read(PK + 0x0C, 8) == 1 and t.read(PK + 0x0D, 8) == QB_ROOM, "lane P's add counter: %s", room["pk"])

        b = res["before"] = jumps(t)
        want(b[0]["dj"] == 0 and b[1]["dj"] == 0 and b[0]["rise_px"] == b[1]["rise_px"] and b[0]["rise_px"] > 0,
             "a double jump before Malphas: %r", b)

        rec0 = bytes(t.mem(REC + 0x10, 0x190))
        on = []
        touched, trail = walk_to_tank(t, spot_x=TANK_BLOCK[0], on=on)
        w = res["walk"] = {"touched_at": touched, "trail": trail, "on_before_swing": on}
        want(touched is not None, "he did not reach the tank walking LEFT: %r", trail[-4:])
        want(bool(on), "he took the tank before standing on it three frames (round 5: its touch must not take it)")
        if touched is not None:
            w["closed_after"], w["text"] = box(t, os.path.join(out, "2-box.png"))
            t.run(10)
            want((w["text"] or [])[:2] == box_model([("ability soul", MALPHAS)])[0], "the box's lines: %r", w["text"])
            want(w["closed_after"] is not None, "the box did not close")
        rec1 = bytes(t.mem(REC + 0x10, 0x190))
        souls = range(0xC0, 0x13C)
        w["souls_changed"] = {"+0x%X" % i: "%02x->%02x" % (rec0[i], rec1[i]) for i in souls if rec0[i] != rec1[i]}
        want(w["souls_changed"] == {"+0x137": "%02x->%02x" % (rec0[0x137], rec0[0x137] | 1),
                                    "+0x13A": "%02x->%02x" % (rec0[0x13A], rec0[0x13A] | 4)}
             and not rec0[0x137] & 0x0F and not rec0[0x13A] & 4,
             "his souls changed %r, wanted Malphas's nibble and switch", w["souls_changed"])
        w["clip_after"] = block(t, 0x18, QB_X, QB_Y)
        w["abilities"] = t.read(ABIL, 8)
        want(w["clip_after"] == 0, "the tank is still in the room: clip %#x", w["clip_after"])
        want(w["abilities"] & 4, "no double jump among his abilities: %#x", w["abilities"])
        mrec = chip_record(t, S)
        want(mrec and mrec[0x10 + 0x137] & 0x0F and mrec[0x10 + 0x13A] & 4, "the chip's record lacks Malphas")
        t.run(30)

        g = res["again"] = {"loaded": load_room(t)}
        g["clip"] = block(t, 0x18, QB_X, QB_Y)
        want(g["loaded"] == [QB_AREA, QB_ROOM] and g["clip"] == 0, "the tank came back on a new load: %r", g)

        a = res["after"] = jumps(t)                  # where the jumps before were made (the room's door)
        want(a[0]["dj"] == 0 and a[1]["dj"] == 1 and a[1]["rise_px"] >= a[0]["rise_px"] + 12,
             "no double jump after Malphas: %r", a)
        t.shot(os.path.join(out, "3-after.png"))
    finally:
        t.close()
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"soma-quarantine-bay": soma_quarantine_bay}
