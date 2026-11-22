"""The castle's swing classes on the station as Aria swings them (docs/design/m8-soma-weapons.md, lane W, piece W2).

The reference is the game: the same Soma swings the same weapon in the castle (Aria's own code, room 03-23) and on the
station (the Soma unit), in one tracer session on one image (front end with the hero question, both hero units, the
test unit hero-probe for the hand-overs). Nothing Aria does is written down in the check: every assertion compares the
station's frames with the castle's, or both with Aria's own rule applied to each world's own state.

soma-swing (vanilla Fusion base), soma-swing-mars-demo (the MARS demo base; skipped without it):

A. Ground and crouched swings, facing left, frame by frame from the press for 50 frames: his animation (Aria: the
   player entity's animation pointer, as an index in Aria's list; station: the animation the unit draws), the length of
   the attack state, and the weapon's attack box relative to his place, as Aria's overlap test reads it (the weapon
   entity's box in the IWRAM box table 0x03001A58, live while its collision byte +0x72 has bit 1 clear, mirrored when
   the entity is flipped; cvaos sub_08041688) and as the unit computes it (weapons.c struct Ws, Fusion sub-pixels
   relative to the place it used). One weapon of each swing class the placed weapons need, and the three classes the
   unit had before: Short Sword (class 0, +0x16 1), Whip Sword (0, 0), Mystletain (0, 2), Hammer (1, 0), Bamboo Sword
   (1, 2), Rapier (2, 1), Lance (2, 0), Cestus (3, the fist), Handgun (4, the gun: its shot's box flies 8 px a frame);
   crouched: Whip Sword, Hammer, Rapier, Handgun.
B. Swings begun in the air (6 frames after the jump), on the station in Sector 1's save room (a whole jump fits there):
   compared as in A up to the frame before either world lands (the fall itself is not the same in the two worlds,
   m4-soma-combat.md 2.3). Then the landing, each world against Aria's rule applied to its own state: a weapon whose
   record has +0x10 bit 0x2000 (Whip Sword, Hammer) goes on with the ground animation at the same entry and tick, and
   the attack state ends when that animation's entries run out; the others end on landing (Bamboo Sword; Mystletain's
   and Cestus's swings are shorter than the jump and are compared in the air only).

soma-swing-reach (vanilla Fusion base), soma-swing-reach-mars-demo (the MARS demo base): whether his standing slash reaches a low enemy (m8-soma-mode.md 20), by effect
in both worlds, with the Knife. In the castle a Zombie of the Castle Corridor (cvaos EnemyZombieUpdate), standing and
live, is held on the floor 20 px in front of him, its animation held (so its own box is never rewritten) and its hurt
box written to 8 px wide and H px tall above the floor; on the station a Hornoad is held the same way (frozen, so that
its AI does not move it within the frame) with its hitbox written to the same H. For H = 15 standing, 15 crouched, 22 standing and 23 standing: did the swing take health? The
station must answer as the castle does (in Aria: no, yes, no, yes; the standing slash's lowest row is 23 px up).

Mutations (SOMA_SWING_MUTATE, a build define of the unit; the check must fail):
  classes   SW_MUT=3: the unit's swing table before W2 (three classes by class only; fist and gun as the sword).
  low       SW_MUT=4: every box 12 px lower than Aria's (soma-swing; soma-swing-reach: the low enemy is hit standing).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import frontend_common as F
import layout

GS_IN_GAME = 4
ENT = 0x020004E4                  # Aria's player entity
WEAPON_ENT = 0x0201311C           # cvaos gEwramData->unk_13110.unk_1311C[0]: his weapon entity, 0 none
BOXES = 0x03001A58                # Aria's box table: 8 B by an entity's +0x73: attack box x, y, w, h, then hurt box
ANIM_LIST = 0x08639660            # Aria's animation list (vanilla address; read in the image's Aria half)
ARIA_PLAYER = 0x0201325C
A_WEAPON, A_WEAPON_INV = ARIA_PLAYER + 0x0C, ARIA_PLAYER + 0x58
HBUF = 0x0203E800
CMD_HERO_WRITE, CMD_HERO_EXIT = 9, 11
SOMA, NO_HERO = 1, 5
SOMA_S, W_WEAPON, CMB, WS = 0x03006000, 0x03006040, 0x03006200, 0x03006588
CASTLE, TUBE, SAVE_ROOM = 0x8001, 0x0001, 0x0003
PAYLOAD = 0x1A0
FRAMES = 56
SHORT, WHIP, MYST, HAMMER, BAMBOO, RAPIER, LANCE, CESTUS, GUN = 3, 5, 10, 34, 27, 40, 45, 50, 55
GROUND = [(w, "ground") for w in (SHORT, WHIP, MYST, HAMMER, BAMBOO, RAPIER, LANCE, CESTUS, GUN)] + \
         [(w, "crouch") for w in (WHIP, HAMMER, RAPIER, GUN)]
AIR = [(w, "air") for w in (WHIP, HAMMER, BAMBOO, MYST, CESTUS)]
MUTATIONS = {"classes": 3, "low": 4}
WEAPONS_REC = 0x08505D3C


def crc16(b):
    c = 0xFFFF
    for x in b:
        c ^= x << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return c


def soma_record(block, engine=0xA0):
    p = bytearray(block[:0x190]) + bytes(0x10)
    c = crc16(p)
    return bytes([2, 1]) + PAYLOAD.to_bytes(2, "little") + c.to_bytes(2, "little") + bytes([engine]) + bytes(9) + bytes(p)


def aria_frame(t, ptrs):
    e = t.mem(ENT, 0x84)
    px, py = struct.unpack_from("<hh", e, 0x42)[0], struct.unpack_from("<h", e, 0x46)[0]
    a = int.from_bytes(e[0x68:0x6C], "little")
    row = {"state": e[0x0A], "anim": ptrs.index(a) if a in ptrs else None, "entry": e[0x6E], "tick": e[0x6F],
           "y": py, "box": None}
    wp = t.read(WEAPON_ENT, 32)
    if 0x02000000 <= wp < 0x02040000:
        w = t.mem(wp, 0x84)
        if not w[0x72] & 2:
            bx, by, bw, bh = struct.unpack_from("<bbBB", t.mem(BOXES + 8 * w[0x73], 4))
            ex, ey = struct.unpack_from("<h", w, 0x42)[0], struct.unpack_from("<h", w, 0x46)[0]
            if bw > 1 and bh > 1:
                x0 = ex - bx - bw + 1 if w[0x58] & 0x40 else ex + bx
                row["box"] = [x0 - px, x0 + bw - 1 - px, ey + by - py, ey + by + bh - 1 - py]
    return row


STEP_IN = int(os.environ.get("SWING_STEP_IN", "14"))   # frames RIGHT in the save room before the air runs


def station_frame(t):
    s = t.mem(SOMA_S, 0x80)
    c = t.mem(CMB, 8)
    ws = t.mem(WS, 0x14)
    row = {"kind": c[0], "anim_c": c[1], "n": c[3], "t": c[4], "anim": s[0x70], "entry": s[0x71], "tick": s[0x72],
           "attacking": 1 <= c[0] <= 3 and 1 <= c[4] <= c[3], "grounded": s[2], "box": None}
    if ws[0]:
        l, r, tp, b = struct.unpack_from("<hhhh", ws, 4)
        ox, oy = struct.unpack_from("<HH", ws, 0x10)
        row["box"] = [(l - ox) // 4, (r - 3 - ox) // 4, (tp - oy) // 4, (b - 3 - oy) // 4]
    return row


def swing(t, world, stance, ptrs):
    rows = []
    if stance == "crouch":
        t.keys("DOWN")
        t.run(30)
    elif stance == "air":
        t.keys("A")
        t.run(6)
    else:
        t.run(2)
    press = {"ground": "B", "crouch": "DOWN+B", "air": "A+B"}[stance]
    hold = {"ground": "none", "crouch": "DOWN", "air": "none"}[stance]   # (A let go: a short jump lands mid-swing)
    for f in range(FRAMES):
        t.keys(press if f < 2 else hold)
        t.run(1)
        rows.append(aria_frame(t, ptrs) if world == "aria" else station_frame(t))
    t.keys("none")
    t.run(60)
    return rows


def anim_durations(rom, delta, n):
    a = int.from_bytes(rom[ANIM_LIST + delta - 0x08000000 + 4 * n:][:4], "little") - 0x08000000
    cnt = rom[a] | rom[a + 1] << 8
    return [rom[a + 5 + 4 * i] for i in range(cnt)]


def land_end(durs, L, entry, tick):
    """Aria's rule (cvaos 0x0801C4D4, measured): on the landing frame L the ground animation takes over at the entry and
    tick of the frame before and ticks on; the attack state ends on the first frame after its entries run out."""
    if entry >= len(durs):
        return L
    rem = max(durs[entry] - tick, 1) + sum(durs[entry + 1:])
    return L + rem


def soma_swing(check="soma-swing", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SWING_MUTATE", "")
    if mut and mut not in MUTATIONS:
        raise ValueError("SOMA_SWING_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    name = "soma-swing" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    try:
        img, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                    test_hooks="hero-probe", defines={"SW_MUT": MUTATIONS[mut]} if mut else None,
                                    **C.base_opts(base))
    except Exception as e:      # noqa: BLE001
        if "hero-probe" in str(e) and "src/samus" in str(e) and "overlaps" in str(e):
            return None, {"skipped": "hero-probe cannot be built beside this src/samus: %s" % e}
        raise
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []
    rom = open(img, "rb").read()
    delta = layout.load().aria_delta

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    def exit_to(to):
        for i, a in enumerate((NO_HERO, to & 0xFF, to >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, CMD_HERO_EXIT)
        return F.catch_entry(t, 60)

    def to_station(block, arrival, step):
        rec = soma_record(bytes(block))
        for i in range(0, len(rec), 4):
            t.write(HBUF + i, 32, int.from_bytes(rec[i:i + 4], "little"))
        ok, box = F.probe(t, CMD_HERO_WRITE, SOMA)
        aid = exit_to(arrival)
        lit = None
        for f in range(400):
            t.run(1)
            if t.read(F.F_MODE, 16) == 1 and F.frame_class(t.pixels())[0] != "black":
                lit = f
                break
        t.run(40)
        if step:
            t.keys("RIGHT")         # away from the tube's mouth (LEFT there is the exit)
            t.run(40)
            t.keys("none")
        t.run(30)
        return ok and box[4] == 1 and aid == arrival and lit is not None and t.read(SOMA_S, 8) == 1

    t = F.tracer(img, out)
    aria, station = {}, {}
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        F.wait_screen(t)
        F.key(t, "A")
        F.key(t, "A")
        F.key(t, "DOWN")
        t.keys("A")
        F.catch_entry(t, 40)
        t.keys("none")
        met, _ = t.until(600, F.A_GS, 8, "==", GS_IN_GAME)
        want(met, "Aria never reached play")
        t.run(20)
        lst = t.mem(ANIM_LIST + delta, 4 * 128)
        ptrs = [int.from_bytes(lst[i:i + 4], "little") for i in range(0, len(lst), 4)]
        aid = exit_to(CASTLE)
        t.run(5)
        met, _ = t.until(600, F.A_GS, 8, "==", GS_IN_GAME)
        want(aid == CASTLE and met, "no hand-over to the castle room 03-23")
        calm = 0
        for _ in range(1500):
            calm = calm + 1 if t.read(F.A_GS, 8) == GS_IN_GAME and t.mem(ENT, 0x84)[0x0A] == 0 else 0
            if calm >= 90:
                break
            t.run(1)
        want(calm >= 90, "Soma never stood still in 03-23 after the hand-over")
        # ---- the castle: 40 frames to the left (never right: 03-23's right door is the crossing to the station), a
        # warm-up swing, then each run: the weapon in his hands, a 3-frame tap left, the swing
        t.keys("LEFT")
        t.run(40)
        t.keys("none")
        t.run(30)
        for k, (w, stance) in enumerate([(0, "ground")] + GROUND + AIR):
            for _ in range(10):
                t.write(A_WEAPON_INV + w, 8, 1)
                t.write(A_WEAPON, 8, w)
                t.run(3)
                if t.read(A_WEAPON, 8) == w:
                    break
            want(t.read(A_WEAPON, 8) == w and t.read(F.A_GS, 8) == GS_IN_GAME, "castle: weapon %d not in his hands", w)
            t.keys("LEFT")
            t.run(3)
            t.keys("none")
            t.run(40)
            rows = swing(t, "aria", stance, ptrs)
            if k:
                aria[(w, stance)] = rows
        block = bytearray(t.mem(ARIA_PLAYER, 0x190))
        block[0x0C] = GROUND[0][0]
        block[0x58 + GROUND[0][0]] = 1
        t.shot(os.path.join(out, "A-castle-end.png"))

        # ---- the station: the tube room for the ground and crouched runs, the save room for the air runs
        want(to_station(block, TUBE, True), "no station arrival as Soma (tube room)")
        want(t.read(W_WEAPON, 8) == GROUND[0][0], "the weapon from his record is %d, not %d", t.read(W_WEAPON, 8),
             GROUND[0][0])
        for w, stance in GROUND:
            t.write(W_WEAPON, 8, w)
            t.keys("RIGHT")
            t.run(6)
            t.keys("none")
            t.run(20)
            t.keys("LEFT")
            t.run(3)
            t.keys("none")
            t.run(40)
            station[(w, stance)] = swing(t, "fusion", stance, None)
        t.shot(os.path.join(out, "B-tube-end.png"))
        want(to_station(block, SAVE_ROOM, False), "no station arrival as Soma (save room)")
        for w, stance in AIR:
            if w == BAMBOO:     # 2026-11-19: an air swing acts at all three points of its front, and the beam's
                t.keys("RIGHT")  # action opens a hatch as her beam does: Bamboo's at the arrival's place opened the
                t.run(STEP_IN)  # left one. Further right the Hammer's first frame is a lag frame on the MARS demo
                t.keys("none")  # base with the old swing as well (measured): the step comes after the Hammer.
                t.run(20)
            t.write(W_WEAPON, 8, w)
            t.keys("LEFT")
            t.run(3)
            t.keys("none")
            t.run(40)
            station[(w, stance)] = swing(t, "fusion", stance, None)
        t.shot(os.path.join(out, "B-save-end.png"))
    finally:
        t.close()

    # ---- the comparison
    cmp = {}
    anims_seen = set()
    for key in GROUND + AIR:
        a, s = aria[key], station[key]
        w, stance = key
        label = "%d %s" % key
        flags = rom[WEAPONS_REC + delta - 0x08000000 + 28 * w + 0x10:][:4]
        n_a = next((i for i, r in enumerate(a) if r["state"] != 1), FRAMES)
        n_s = next((i for i, r in enumerate(s) if not r["attacking"]), FRAMES)
        anims_seen.update(r["anim"] for r in a[:n_a])
        c = {"aria_N": n_a, "station_N": n_s, "aria_anim": a[0]["anim"], "station_anim": s[0]["anim"],
             "aria_box_frames": sum(1 for r in a[:n_a] if r["box"]),
             "station_box_frames": sum(1 for r in s[:n_s] if r["box"])}
        want(c["aria_box_frames"] >= 5, "%s: Aria's weapon box was live on only %d frames (the reference is not a swing)",
             label, c["aria_box_frames"])
        if stance != "air":
            until = max(n_a, n_s) + 1
            bad_anim = [i for i in range(min(until, FRAMES)) if a[i]["anim"] != s[i]["anim"]]
            bad_box = [i for i in range(min(until, FRAMES)) if a[i]["box"] != s[i]["box"]]
            want(n_a == n_s, "%s: the attack state lasts %d frames on the station, %d in the castle", label, n_s, n_a)
            want(not bad_anim, "%s: his animation differs on frames %r (castle %r, station %r)", label, bad_anim[:5],
                 [a[i]["anim"] for i in bad_anim[:3]], [s[i]["anim"] for i in bad_anim[:3]])
            want(not bad_box, "%s: the weapon's box differs on %d frames, first %r (castle %r, station %r)", label,
                 len(bad_box), bad_box[:5], a[bad_box[0]]["box"] if bad_box else None,
                 s[bad_box[0]]["box"] if bad_box else None)
            c.update(frames_anim_differ=bad_anim, frames_box_differ=bad_box)
        else:
            la = next((i for i in range(1, FRAMES) if a[i]["anim"] != a[0]["anim"] or a[i]["state"] != 1), FRAMES)
            ls = next((i for i in range(1, FRAMES) if s[i]["kind"] != 2), FRAMES)
            until = min(la, ls)
            bad_anim = [i for i in range(until) if a[i]["anim"] != s[i]["anim"]]
            bad_box = [i for i in range(until) if a[i]["box"] != s[i]["box"]]
            want(until >= 8, "%s: only %d frames in the air in both worlds", label, until)
            want(not bad_anim, "%s: his animation in the air differs on frames %r (castle %r, station %r)", label,
                 bad_anim[:5], [a[i]["anim"] for i in bad_anim[:3]], [s[i]["anim"] for i in bad_anim[:3]])
            want(not bad_box, "%s: the weapon's box in the air differs on %d frames, first %r (castle %r, station %r)",
                 label, len(bad_box), bad_box[:5], a[bad_box[0]]["box"] if bad_box else None,
                 s[bad_box[0]]["box"] if bad_box else None)
            goes_on = bool(flags[1] & 0x20)
            c.update(air_frames_compared=until, aria_landing=la, station_landing=ls, goes_on=goes_on)
            ground_anim_a = a[la]["anim"] if la < FRAMES else None
            if goes_on:
                durs = anim_durations(rom, delta, ground_anim_a) if ground_anim_a is not None else []
                end_a = land_end(durs, la, a[la - 1]["entry"], a[la - 1]["tick"])
                sg = s[ls]["anim"] if ls < FRAMES else None
                end_s = land_end(anim_durations(rom, delta, sg), ls, s[ls - 1]["entry"], s[ls - 1]["tick"]) \
                    if sg is not None else None
                c.update(aria_end=n_a, aria_rule_end=end_a, station_end=n_s, station_rule_end=end_s,
                         aria_ground_anim=ground_anim_a, station_ground_anim=sg)
                want(la < n_a and end_a == n_a, "%s: the castle's landing does not follow the rule (landed %d, ended %d, "
                     "rule %r): the reference is not what the check was written for", label, la, n_a, end_a)
                want(ls < n_s and end_s == n_s, "%s: on the station the swing that landed on frame %d ended on %d, "
                     "Aria's rule says %r", label, ls, n_s, end_s)
                want(sg == ground_anim_a and s[ls]["entry"] in (s[ls - 1]["entry"], s[ls - 1]["entry"] + 1),
                     "%s: after landing the station shows animation %r entry %r (castle %r)", label, sg,
                     s[ls]["entry"], ground_anim_a)
            else:
                # (a swing shorter than the jump ends in the air in either world: nothing to see at the landing)
                c.update(aria_end=n_a, station_end=n_s)
                if w == BAMBOO:
                    want(la == n_a and ls == n_s and n_a < sum(anim_durations(rom, delta, a[0]["anim"])),
                         "%s: the swing did not end on landing (castle landed %d, ended %d; station landed %d, ended %d)",
                         label, la, n_a, ls, n_s)
        if stance == "air":
            c["rows"] = {"aria": [[r["anim"], r["entry"], r["tick"], r["state"], r["y"]] for r in a],
                         "station": [[r["anim"], r["entry"], r["tick"], r["kind"], r["t"], r["n"]] for r in s]}
        cmp[label] = c
    want({57, 54, 60, 63, 69} <= anims_seen, "the castle's swings did not use the classes' animations 57, 54, 60, 63 "
         "and 69 (seen %r): the reference is not what the check was written for", sorted(a for a in anims_seen if a))
    res["compare"] = cmp
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


ZOMBIE_UPDATE = 0x0807A9ED       # cvaos EnemyZombieUpdate (Thumb), in the image's Aria half
SPRITES, SPR = 0x03000140, 0x38   # mf gSpriteData
F_X, F_Y = 0x0300125A, 0x0300125C
HORNOAD = 0x12
REACH = [(15, "ground"), (15, "crouch"), (22, "ground"), (23, "ground")]
DIST = 20
# Valmanway's whip (2026-11-21, m8-soma-weapons.md 20): the enemy's near edge at its box's farthest column (its frames'
# boxes run 12 to 35 px in front of him) and one pixel beyond: (H, stance, the enemy's place from him, Aria's weapon)
VALMANWAY = 58
SPRITES_LIST = 0x084F117C         # Aria's weapon sprites' list (cvaos sUnk_084F117C), in the image's Aria half
WHIP_REACH =[(30, "ground", 41, VALMANWAY), (30, "ground", 42, VALMANWAY)]
BAL_ATK = 0x030064D4              # combat.c struct Bal +0: his ATK (the whip's hits then take health on the station)
WHIP_MUT = {"whip": "SOMA_MUT_WHIP_SWING"}


def soma_swing_reach(check="soma-swing-reach", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SWING_MUTATE", "")
    if mut and mut not in MUTATIONS and mut not in WHIP_MUT:
        raise ValueError("SOMA_SWING_MUTATE must be one of %s" % ", ".join(list(MUTATIONS) + list(WHIP_MUT)))
    name = "soma-swing" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    defines = {"SW_MUT": MUTATIONS[mut]} if mut in MUTATIONS else {WHIP_MUT[mut]: 1} if mut else None
    img, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                test_hooks="hero-probe", defines=defines, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []
    delta = layout.load().aria_delta

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    def exit_to(to):
        for i, a in enumerate((NO_HERO, to & 0xFF, to >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, CMD_HERO_EXIT)
        return F.catch_entry(t, 60)

    def swing_keys(stance, f):
        if stance == "crouch":
            return "DOWN+B" if f < 2 else "DOWN"
        return "B" if f < 2 else "none"

    castle, station = {}, {}
    t = F.tracer(img, out)
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        F.wait_screen(t)
        F.key(t, "A")
        F.key(t, "A")
        F.key(t, "DOWN")
        t.keys("A")
        F.catch_entry(t, 40)
        t.keys("none")
        met, _ = t.until(600, F.A_GS, 8, "==", GS_IN_GAME)
        want(met, "Aria never reached play")
        t.run(20)
        aid = exit_to(0x8002)                  # aria:castle-corridor-00-00
        t.run(5)
        met, _ = t.until(600, F.A_GS, 8, "==", GS_IN_GAME)
        want(aid == 0x8002 and met, "no hand-over to the Castle Corridor 00-00")
        t.run(60)
        want(t.read(A_WEAPON, 8) == 0, "castle: his weapon is %d, not the Knife", t.read(A_WEAPON, 8))
        for f in range(60):                     # a warm-up swing (the first B after a hand-over is often not taken)
            t.keys("B" if f < 2 else "none")
            t.run(1)
        # ---- the castle: walk right until a Zombie stands live in front of him
        base_e = None
        for f in range(900):
            t.keys("RIGHT")
            t.run(1)
            px = struct.unpack_from("<h", t.mem(ENT, 0x84), 0x42)[0]
            for i in range(3, 64):
                b = t.mem(ENT + i * 0x84, 0x84)
                if int.from_bytes(b[0:4], "little") == ZOMBIE_UPDATE + delta and b[0x70] and not b[0x72] & 2 \
                        and 0 < struct.unpack_from("<h", b, 0x42)[0] - px < 120:
                    base_e = ENT + i * 0x84
                    break
            if base_e:
                break
        t.keys("none")
        want(base_e is not None, "castle: no live Zombie came in front of him in 900 frames")
        res["castle_walk_frames"] = f
        if base_e:
            hp0 = t.mem(base_e, 0x84)[0x34]
            res["zombie_health"] = hp0

            def pin(h, dist=DIST):
                e0 = t.mem(ENT, 0x84)
                px, py = struct.unpack_from("<h", e0, 0x42)[0], struct.unpack_from("<h", e0, 0x46)[0]
                t.write(base_e + 0x42, 16, (px + dist) & 0xFFFF)
                t.write(base_e + 0x46, 16, py & 0xFFFF)
                t.write(base_e + 0x6F, 8, 0)
                bi = t.mem(base_e, 0x84)[0x73]
                t.write(BOXES + 8 * bi + 4, 32, (-6 & 0xFF) | (-h & 0xFF) << 8 | 8 << 16 | h << 24)

            for h, stance in REACH:
                for f in range(60):
                    pin(h)
                    t.write(base_e + 0x34, 8, hp0)
                    t.keys("DOWN" if stance == "crouch" and f > 20 else "none")
                    t.run(1)
                live = not t.mem(base_e, 0x84)[0x72] & 2
                for f in range(40):
                    pin(h)
                    t.keys(swing_keys(stance, f))
                    t.run(1)
                    if f == 8:
                        t.shot(os.path.join(out, "A-castle-%d-%s.png" % (h, stance)))
                castle[(h, stance)] = {"hit": t.mem(base_e, 0x84)[0x34] < hp0, "live": live}
                t.keys("none")
            # Valmanway's whip (m8-soma-weapons.md 20): the frames its hits come on, his state, and the Zombie's place
            # from him in whole pixels after each frame (it steps toward him within a frame however it is pinned before
            # it, so the castle is held to Aria's rule over its own places, and the station, whose Hornoad stays where
            # it is put, to the same rule at its place)
            for h, stance, dist, w in WHIP_REACH:
                for f in range(60):
                    pin(h, dist)
                    t.write(base_e + 0x34, 16, 999)
                    if f < 30:
                        t.write(A_WEAPON_INV + w, 8, 1)
                        t.write(A_WEAPON, 8, w)
                    t.run(1)
                hp, hits, states, dz = 999, [], [], []
                for f in range(40):
                    pin(h, dist)
                    t.keys(swing_keys(stance, f))
                    t.run(1)
                    e = t.mem(base_e, 0x84)
                    v = e[0x34] | e[0x35] << 8
                    if v < hp:
                        hits.append(f)
                    hp = v
                    e0 = t.mem(ENT, 0x84)
                    states.append(e0[0x0A])
                    wp = t.read(WEAPON_ENT, 32)
                    wlive = 0x02000000 <= wp < 0x02040000 and not t.mem(wp, 0x74)[0x72] & 2
                    # (whole pixels, as Aria's overlap test reads them: the Zombie and him after the frame)
                    dz.append([struct.unpack_from("<h", e, 0x42)[0] - struct.unpack_from("<h", e0, 0x42)[0],
                               int(wlive)])
                castle[(h, stance, dist)] = {"hits": hits, "states": sorted(set(states)),
                                             "weapon": t.read(A_WEAPON, 8), "live": not e[0x72] & 2, "dz": dz}
                t.keys("none")
                t.run(30)
        # ---- the station: the tube room, a Hornoad held the same way
        block = bytearray(t.mem(ARIA_PLAYER, 0x190))
        block[0x0C] = 0                         # the Knife in his hands (the castle's last runs held Valmanway)
        block[0x58 + VALMANWAY] = 1
        rec = soma_record(bytes(block))
        for i in range(0, len(rec), 4):
            t.write(HBUF + i, 32, int.from_bytes(rec[i:i + 4], "little"))
        ok, box = F.probe(t, CMD_HERO_WRITE, SOMA)
        aid = exit_to(TUBE)
        lit = None
        for f in range(400):
            t.run(1)
            if t.read(F.F_MODE, 16) == 1 and F.frame_class(t.pixels())[0] != "black":
                lit = f
                break
        t.run(40)
        t.keys("RIGHT")                         # away from the tube's mouth, facing right as in the castle
        t.run(40)
        t.keys("none")
        t.run(30)
        want(ok and box[4] == 1 and aid == TUBE and lit is not None and t.read(SOMA_S, 8) == 1,
             "no station arrival as Soma")
        from .samus_freeze import spawn
        so = t.mem(SOMA_S, 0x10)
        x, y = struct.unpack_from("<i", so, 4)[0] >> 8, struct.unpack_from("<i", so, 8)[0] >> 8
        y += 1                                  # his place is the row above the floor's first; a sprite stands on it
        res["station_place"] = [x, y - 1]
        slot = spawn(t, HORNOAD, y, x + DIST * 4)
        want(slot is not None, "station: no free sprite slot for the Hornoad")
        if slot is not None:
            a = SPRITES + slot * SPR
            t.run(4)

            def hold(h, dist=DIST):
                t.write(a + 0x32, 8, 0xFF)                      # frozen: its AI does not run, so it does not move
                t.write(a + 2, 16, y)
                t.write(a + 4, 16, x + dist * 4)
                t.write(a + 0x0A, 16, (-4 * h) & 0xFFFF)        # hitboxTop, Bottom, Left, Right (sub-pixels)
                t.write(a + 0x0C, 16, 0)
                t.write(a + 0x0E, 16, (-24) & 0xFFFF)
                t.write(a + 0x10, 16, 4)
                t.write(0x03006030, 16, 300)                    # his health: its touch must not matter

            for h, stance in REACH:
                for f in range(60):
                    hold(h)
                    t.write(a + 0x14, 16, 100)
                    t.write(W_WEAPON + 8 + slot, 8, 9)  # the slot's remainder of ATK / K (soma.c W.frac): a touch takes 1
                    t.keys("DOWN" if stance == "crouch" and f > 20 else "none")
                    t.run(1)
                rows = []
                for f in range(40):
                    hold(h)
                    t.keys(swing_keys(stance, f))
                    t.run(1)
                    if f == 8:
                        t.shot(os.path.join(out, "B-station-%d-%s.png" % (h, stance)))
                    sp, ws = t.mem(a, SPR), t.mem(WS, 0x14)
                    so = t.mem(SOMA_S, 0x30)
                    rows.append([f, so[3], so[0x23], t.mem(CMB, 5).hex(), ws[0], list(struct.unpack_from("<hhhh", ws, 4)),
                                 list(struct.unpack_from("<HH", ws, 0x10)), sp[0:2].hex(), struct.unpack_from("<HH", sp, 2),
                                 list(struct.unpack_from("<hhhh", sp, 0x0A)), struct.unpack_from("<H", sp, 0x14)[0],
                                 sp[0x2C], sp[0x24]])
                station[(h, stance)] = {"hit": t.read(a + 0x14, 16) < 100,
                                        "exists": bool(t.read(a, 16) & 1), "rows": rows}
                t.keys("none")
            # Valmanway's whip: his ATK raised (struct Bal) so that every hit takes health
            for h, stance, dist, w in WHIP_REACH:
                t.write(W_WEAPON, 8, w)
                for f in range(60):
                    hold(h, dist)
                    t.write(a + 0x14, 16, 999)
                    t.write(BAL_ATK, 16, 200)
                    t.run(1)
                hp, hits, kinds = 999, [], []
                for f in range(40):
                    hold(h, dist)
                    t.keys(swing_keys(stance, f))
                    t.run(1)
                    v = t.read(a + 0x14, 16)
                    if v < hp:
                        hits.append(f)
                    hp = v
                    kinds.append(t.read(CMB, 8))
                station[(h, stance, dist)] = {"hits": hits, "attack_kinds": sorted(set(kinds)),
                                              "weapon": t.read(W_WEAPON, 8), "exists": bool(t.read(a, 16) & 1)}
                t.keys("none")
                t.run(30)
    finally:
        t.close()
    # Aria's rule for the whip (cvaos sub_08041688, read: whole pixels, inclusive), with its reach from Aria's data: the
    # first and last columns its frames' boxes cover in front of him, and the record's re-hit wait (+0x17, + 1)
    rom = open(img, "rb").read()
    u32 = lambda a: struct.unpack_from("<I", rom, a - 0x08000000)[0]
    wrec = WEAPONS_REC + delta + 28 * VALMANWAY
    sp = u32(SPRITES_LIST + delta + 4 * rom[wrec - 0x08000000 + 0x13])
    cols = []
    for fr in range(struct.unpack_from("<H", rom, sp - 0x08000000)[0]):
        e = u32(sp + 4) + 16 * fr
        if rom[e + 4 - 0x08000000]:
            bx_, _, bw_, _ = struct.unpack_from("<bbBB", rom, u32(e + 8) - 0x08000000)
            cols += [bx_, bx_ + bw_ - 1]
    near_col, far_col, wait = min(cols), max(cols), rom[wrec - 0x08000000 + 0x17] + 1
    res["whip_rule"] = {"columns": [near_col, far_col], "wait": wait}

    def whip_rule(rows):
        """The frames Aria's rule hits on: the box live, the enemy's 8 columns (its place - 6 to + 1) meeting the
        box's, then not again until the wait has run out."""
        hits, left = [], 0
        for f, (dz, live) in enumerate(rows):
            if left:
                left -= 1
            if live and not left and dz - 6 <= far_col and dz + 1 >= near_col:
                hits.append(f)
                left = wait
        return hits

    for k in WHIP_REACH:
        key = k[:3]
        c, s = castle.get(key), station.get(key)
        label = "Valmanway, the enemy %d px in front" % k[2]
        res[label] = {"castle": c, "station": s}
        want(c is not None and c["live"] and c["weapon"] == k[3], "castle %s: no live Zombie or not the whip: %r",
             label, c)
        want(s is not None and s["exists"] and s["weapon"] == k[3], "station %s: no Hornoad or not the whip: %r",
             label, s)
        if c and s:
            # the castle: its hits are the rule's over the Zombie's own places (it steps toward him within a frame)
            want(c["hits"] == whip_rule(c["dz"]), "castle %s: the whip hit on %r, Aria's rule over the Zombie's places "
                 "gives %r (the reference is not what the check was written for)", label, c["hits"], whip_rule(c["dz"]))
            # the station: its Hornoad held at k[2] whole pixels, the box live on the castle's frames
            st_want = whip_rule([[k[2], live] for _, live in c["dz"]])
            want(s["hits"] == st_want, "station %s: the whip hit on frames %r, Aria's rule gives %r", label, s["hits"],
                 st_want)
            want(c["states"] == [0], "%s: his state in the castle was %r during the whip, not 0 alone (the reference "
                 "is not what the check was written for)", label, c["states"])
            want(s["attack_kinds"] == [0], "%s: the station's attack state ran during the whip (combat.c struct Cmb "
                 "+0 %r): Aria's whip leaves him free", label, s["attack_kinds"])
    near, far = [station.get(k[:3], {}).get("hits") for k in WHIP_REACH]
    want(far_col == WHIP_REACH[0][2] - 6 and near is not None and len(near) == 2 and far == [],
         "the whip's reach: its last column %d (the near enemy's first is %d); the station hit %r there and %r a pixel "
         "beyond (expected two hits, then none)", far_col, WHIP_REACH[0][2] - 6, near, far)
    for k in REACH:
        c, s = castle.get(k), station.get(k)
        label = "%d px %s" % k
        res[label] = {"castle": c, "station": s}
        want(c is not None and c["live"], "castle %s: no live Zombie to swing at", label)
        want(s is not None and s["exists"], "station %s: no Hornoad to swing at", label)
        if c and s:
            want(c["hit"] == s["hit"], "%s: the castle's slash %s, the station's %s", label,
                 "hit" if c["hit"] else "missed", "hit" if s["hit"] else "missed")
    want([castle.get(k, {}).get("hit") for k in REACH] == [False, True, False, True],
         "castle: the slash hit %r for %r (expected no, yes, no, yes: the reference is not what the check was written "
         "for)", [castle.get(k, {}).get("hit") for k in REACH], REACH)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-swing": soma_swing, "soma-swing-reach": soma_swing_reach,
          "soma-swing-reach-mars-demo": lambda: soma_swing_reach("soma-swing-reach-mars-demo", "mars-demo"),
          "soma-swing-mars-demo": lambda: soma_swing("soma-swing-mars-demo", "mars-demo")}
