"""The Soma mode's ability spots (docs/design/m8-soma-pickups.md 10; src/soma/pickups.c, patch soma-pk-major): a data
room's download and a boss's Core-X give Soma the seed's soul or weapon into his record instead of Samus's upgrade,
while he is the hero; with Samus they give MARS's own.

soma-pickups-major   bare MARS base (the playtest image's), front end with the hero question, the hero units, the test
                     unit hero-probe and --soma-pickups seeds/soma-pickups.json. Two tracer sessions on a blank chip:
  soma   New with SOMA; his record written from Aria's own player block (HP 100, MP 10); the probe's hand-over to
         Sector 1's west tube room; then Fusion's own room load from a door of the Main Deck's data room (Main Deck
         room 39: gCurrentArea 0, gLastDoorUsed the door whose room is 39, gSubGameMode1 0); he walks LEFT and his
         position is written onto the data pad (the pad's own code then runs, as for Samus).
           The download: MARS's MajorLocations bit 0 set; his record gets the seed's thing for "Main Deck data room"
           (resolved here from the seed and Aria's string table in the image) and nothing else changes; Samus's
           gEquipment and PermanentUpgrades as before; the message box's lines are the thing's name and kind (the
           unit's text decoded, its lines replaced; a picture, S-1-pad-box.png); the box closes with A once MARS's
           timer has run and he walks again (RIGHT moves him); the chip's record holds the thing.
         Then a Core-X written into sprite slot 20 at his middle, pose "waiting at target" (no boss can be fought as
         Soma yet; lane B is on the bosses): first the Charge Core-X (sprite 0x56, Fusion's beam Core-X code), then
         Arachnus's (sprite 0x3F, the ability Core-X code). Each: the sprite's own collision with him starts the
         absorption, MARS's call there gives the spot's MajorLocations bit (2, then 1), his record gets the seed's
         thing for "Charge Core-X" (since round 6 the charged swing: bit 0 of his record's status byte +8, lane C,
         m13-charged-swing.md 6; Vjaya before), then "Arachnus" (an ability soul: its owned nibble and its switch at
         +0x13A, as Aria's own), nothing else of it changes, Samus's kit as before, the box's lines its name and kind
         (S-2-charge-box.png, S-3-arachnus-box.png), the chip's record holds it. The write trace is clean.
  samus  New with SAMUS, the same hand-over, door load and pad: MARS's own download (her gEquipment changes, the bit
         set), the unit gives him nothing (lane P's major counters: one call seen, nothing given).

Mutation (SOMA_PICKUPS_MAJOR_MUTATE=major, define SOMA_MUT_PK_MAJOR: his spots give MARS's item, as before P2):
must make the check fail.
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, F_X, F_Y, G_EQ, SPRITES, SPR
from .soma_pickups import box_model, box_text, SEED, PK, REC, SH, PERM

import savelayout  # noqa: E402
import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"major": "SOMA_MUT_PK_MAJOR"}
TUBE_ROOM = 0x0001                      # the probe's hand-over: s1-west-tube
F_AREA, F_ROOM, F_DOOR, F_SUB1 = 0x0300002C, 0x0300002D, 0x0300002E, 0x03000BE0   # mf gCurrentArea .. gSubGameMode1
DATA_AREA, DATA_ROOM = 0, 39            # the Main Deck's data room (MARS major location 0)
DOOR_IN_DATA_ROOM = 90                  # a Main Deck door whose room is 39 (read from the image, checked below)
AREA_DOORS = 0x0879B894                 # MARS AreaDoorsPtrs (mf_u.sym): per area, 12-byte doors (+1 the room)
PAD_X = 480                             # the data pad sprite's x (subpixels), as the room spawns it
MISC_MAJORS = 0x030006AC + 8            # MARS MiscProgress.MajorLocations (u32 bits by major-location number)
OFF = {"item": 0x38, "weapon": 0x58, "armor": 0x93}
NIB = {"red soul": (0xC0, 0), "blue soul": (0xF8, 0), "yellow soul": (0x112, 0), "ability soul": (0x136, 0)}
WORD = SP.WORDS
CORES = [("charge", 0x56, 2, "Charge Core-X"), ("arachnus", 0x3F, 1, "Arachnus")]   # sprite id, MARS number, spot
CORE_POSE, SSC_CORE_X_ABILITY, CORE_SLOT = 0x5E, 0x0C, 20


def expected_bytes(kind, n):
    """{record offset: added value} for one thing of that kind given to an empty count (as pickups.c give() does)."""
    if kind in OFF:
        return {0x10 + OFF[kind] + n: 1}
    if kind == "special":
        return {0x10 + 0x198: 1 << n}     # lane C, round 6: his record's status byte +8 (src/soma/charge.c)
    base = NIB[kind][0]
    if kind == "blue soul":
        n -= 1          # Aria's SoulInventory_GetSoulTotal: blue byte b at nibble b - 1 (m9-soma-menu.md 4), not b
    out = {0x10 + base + n // 2: 0x10 if n & 1 else 0x01}
    if kind == "ability soul":
        out[0x10 + 0x13A + n // 8] = out.get(0x10 + 0x13A + n // 8, 0) + (1 << (n & 7))
    return out


def door_ok(rom):
    p = int.from_bytes(rom[AREA_DOORS - 0x08000000 + 4 * DATA_AREA:][:4], "little") - 0x08000000
    d = rom[p + 12 * DOOR_IN_DATA_ROOM:p + 12 * DOOR_IN_DATA_ROOM + 12]
    return d[0] != 0 and d[1] == DATA_ROOM


def to_data_room(t):
    """Fusion's own room load from a door of the data room (as a door's touch leads to it), then until in play."""
    t.write(F_AREA, 8, DATA_AREA)
    t.write(F_DOOR, 8, DOOR_IN_DATA_ROOM)
    t.write(F_SUB1, 16, 0)
    for f in range(200):
        t.run(1)
        if f > 10 and t.read(F_SUB1, 16) == 2:
            break
    t.run(10)
    return t.read(F_AREA, 8), t.read(F_ROOM, 8)


def onto_pad(t):
    t.keys("LEFT")
    t.run(40)
    t.keys("none")
    for _ in range(3):
        t.write(F_X, 16, PAD_X)
        t.run(1)


def core_x(t, sid):
    """Sprite slot CORE_SLOT a Core-X at his middle: a copy of the slot of the data pad (a valid animation), then
    exists, on screen, not drawn; id, pose waiting at target, hitbox +-32 subpixels, Samus collision 'Core-X ability',
    its work bytes 0 and always active."""
    b = bytearray(t.mem(SPRITES + 1 * SPR, SPR))
    y, x = t.read(F_Y, 16) - 40, t.read(F_X, 16)
    b[0:2] = (0x0007).to_bytes(2, "little")
    b[2:4], b[4:6] = y.to_bytes(2, "little"), x.to_bytes(2, "little")
    for o, v in ((0x0A, -32), (0x0C, 32), (0x0E, -32), (0x10, 32)):
        b[o:o + 2] = (v & 0xFFFF).to_bytes(2, "little")
    b[0x1D], b[0x24], b[0x25], b[0x26] = sid, CORE_POSE, SSC_CORE_X_ABILITY, 0
    b[0x27] = b[0x28] = b[0x29] = 0x20
    b[0x2D:0x32] = bytes(5)                     # work0-work4: the idle drift's table offsets start at 0
    b[0x34] = 0x01                              # primary, always active (sprites that are not stand still while he
                                                # keeps the release's facing pose: measured in the playtest image)
    for i in range(0, SPR, 4):
        t.write(SPRITES + CORE_SLOT * SPR + i, 32, int.from_bytes(b[i:i + 4], "little"))


def box_cycle(t, bit, shot, res, key):
    """Frames until MARS's bit of the spot is set (the download or absorption), the message banner (sprite 0x21) up,
    then A every 40 frames until it is gone. Returns (given_at, box_seen_at, closed_at)."""
    given = seen = closed = None
    for f in range(1200):
        if given is None and t.read(MISC_MAJORS, 32) >> bit & 1:
            given = f
        up = any(t.read(SPRITES + i * SPR, 16) & 1 and t.read(SPRITES + i * SPR + 0x1D, 8) == 0x21 for i in range(24))
        if given is not None and up and seen is None:
            seen = f
        if seen is not None and f == seen + 60 and shot:
            t.shot(shot)
            res.setdefault("_text", {})[key] = box_text(t)  # the first page (round 4: name and description)
        if seen is not None and not up:
            closed = f
            break
        t.keys("A" if seen is not None and f % 40 == 20 else "none")
        t.run(1)
    t.keys("none")
    res[key] = {"given_at": given, "box_at": seen, "closed_at": closed}
    return given, seen, closed


def pk_state(t, r=None, key=None):
    pk = bytes(t.mem(PK, 0x80))
    return pk, ((r or {}).get("_text") or {}).get(key)


def chip_record(t, S):
    chip = bytes(t.sram())
    row = S.shared_row(0, True)
    blk = S.unpack_shared(chip[row:row + S.sb_used])
    return blk and blk["valid"]["soma"] and bytes(blk["records"]["soma"])


def give_step(t, want, S, out, tag, label, bit, thing, names, shot, r, start):
    """One spot: what MARS's call and the unit did, compared with what the seed says."""
    rec0 = bytes(t.mem(REC, 0x200))
    eq0, perm0 = bytes(t.mem(G_EQ, 16)), bytes(t.mem(PERM, 4))
    majors0 = t.read(PK + 8, 8)
    start()
    given, seen, closed = box_cycle(t, bit, os.path.join(out, shot), r, label)
    want(given is not None, "%s: MARS's MajorLocations bit %d never set", label, bit)
    want(seen is not None and closed is not None, "%s: the box did not come up and close (%r)", label, r[label])
    t.run(2)
    rec1 = bytes(t.mem(REC, 0x200))
    eq1, perm1 = bytes(t.mem(G_EQ, 16)), bytes(t.mem(PERM, 4))
    pk, text = pk_state(t, r, label)
    exp = expected_bytes(*thing)
    skip = set(range(0x10 + 0x1E, 0x10 + 0x22))                 # current HP and MP (the Core-X refills)
    diff = {i: (rec1[i] - rec0[i]) & 0xFF for i in range(0x10, 0x200) if rec0[i] != rec1[i] and i not in skip}
    r[label].update({"record_changed": {"+0x%X" % (i - 0x10): "%02x->%02x" % (rec0[i], rec1[i]) for i in diff},
                     "samus_kit": [eq0.hex() + "/" + perm0.hex(), eq1.hex() + "/" + perm1.hex()],
                     "text": text, "pk": pk[:12].hex()})
    want(diff == exp, "%s: his record changed %r, wanted %r (%s %s)", label, r[label]["record_changed"],
         {"+0x%X" % (i - 0x10): v for i, v in exp.items()}, thing[0], names[0])
    want(eq0[2:] == eq1[2:] and perm0 == perm1, "%s: Samus's kit changed: %r", label, r[label]["samus_kit"])
    want(text[:2] == names and pk[0] == 0, "%s: the box's text %r (pending %d), wanted %r", label, text, pk[0], names)
    want(pk[8] == majors0 + 1 and pk[9] == bit, "%s: the unit's major counters %s (wanted one more, number %d)",
         label, pk[8:12].hex(), bit)
    mrec = chip_record(t, S)
    want(mrec and all(mrec[i] == rec1[i] for i in exp), "%s: his record on the chip does not hold the thing", label)


def soma_session(img, info, out, want, S, things, names):
    p = Play(img, out, "tmp-soma")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(bytes(block), 100, 10) is not None, "the probe could not write his record")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in Sector 1's tube room (%r)", aid)
        want(t.read(SH + 2, 8) == 1 and t.read(0x03006000, 8) == 1, "Soma not the hero with a valid record")
        r["room"] = to_data_room(t)
        want(r["room"] == (DATA_AREA, DATA_ROOM), "not in the Main Deck's data room: %r", r["room"])
        want(not any(t.mem(PK, 0x80)), "lane P's RAM is not zero in the data room")
        t.shot(os.path.join(out, "S-0-data-room.png"))
        give_step(t, want, S, out, "soma", "pad", 0, things["Main Deck data room"], names["Main Deck data room"],
                  "S-1-pad-box.png", r, lambda: onto_pad(t))
        x0 = t.read(F_X, 16)
        t.keys("RIGHT")
        t.run(30)
        t.keys("none")
        r["walks_after"] = (x0, t.read(F_X, 16))
        want(r["walks_after"][1] > x0 + 32, "he does not walk after the download's box: %r", r["walks_after"])
        for k, (label, sid, bit, spot) in enumerate(CORES):
            give_step(t, want, S, out, "soma", label, bit, things[spot], names[spot],
                      "S-%d-%s-box.png" % (k + 2, label), r, lambda sid=sid: core_x(t, sid))
            t.run(30)
        abil = t.read(0x03006022, 8)
        r["abilities"] = abil
        want(abil & 2, "Skeleton Blaze's slide not among his abilities after Arachnus (%#x)", abil)
        path = os.path.join(out, "trace-soma.csv")
        t.save_trace(path)
        own = T.classify(T.read_trace(path), T.writers(info), S, reads=t.reads())
        r["save_chip"] = {k: own.get(k) for k in ("stores", "violations", "ok")}
        want(own.get("ok"), "save-chip ownership: %r", r["save_chip"])
    finally:
        t.close()
    return r


def samus_session(img, out, want):
    p = Play(img, out, "tmp-samus")
    t = p.t
    r = {}
    try:
        aid = p.new(soma=False)
        want(aid is not None and p.fusion_lit(), "New as Samus did not reach the station (%r)", aid)
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit() and t.read(0x03006000, 8) == 0, "Samus not in Sector 1's tube room")
        r["room"] = to_data_room(t)
        want(r["room"] == (DATA_AREA, DATA_ROOM), "not in the Main Deck's data room: %r", r["room"])
        eq0 = bytes(t.mem(G_EQ, 16))
        onto_pad(t)
        given, seen, closed = box_cycle(t, 0, None, r, "pad")
        want(given is not None and closed is not None, "her download: %r", r["pad"])
        eq1 = bytes(t.mem(G_EQ, 16))
        r["samus_kit"] = [eq0.hex(), eq1.hex()]
        want(eq0[2:] != eq1[2:], "MARS's download gave her nothing: %r", r["samus_kit"])
        pk = bytes(t.mem(PK, 0x10))
        r["pk"] = pk.hex()
        want(pk[0] == 0 and pk[8] == 0 and pk[10] == 1 and pk[11] == 0,
             "lane P's RAM while Samus played: %s (wanted one major call, nothing given)", pk.hex())
    finally:
        t.close()
    return r


def soma_pickups_major(check="soma-pickups-major", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_PICKUPS_MAJOR_MUTATE", "")
    name = check + ("-mut-" + mut if mut else "")
    img, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                test_hooks="hero-probe", soma_pickups=SEED,
                                defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    rom = open(img, "rb").read()
    want(door_ok(rom), "door %d of the Main Deck is not in room %d", DOOR_IN_DATA_ROOM, DATA_ROOM)
    seed = SP.load(SEED)
    aria = SP.aria_rom()
    gets = SP.resolve_gets(seed, aria)
    nm = SP.names(aria)
    things, names = {}, {}
    for spot in ("Main Deck data room", "Charge Core-X", "Arachnus"):
        k = [i for i, s in enumerate(seed["spots"]) if s.get("spot") == spot]
        want(len(k) == 1 and len(gets[k[0]]) == 1, "the seed's %s row is not one thing", spot)
        if problems:
            break
        things[spot] = gets[k[0]][0]
        names[spot] = box_model([things[spot]])[0]          # round 4: the name and its description
    if problems:
        res["problems"] = problems
        return False, res
    res["spots"] = {s: names[s] for s in names}
    res["soma"] = soma_session(img, info, out, want, savelayout.load(), things, names)
    res["samus"] = samus_session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-pickups-major": soma_pickups_major}
