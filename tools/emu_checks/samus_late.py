"""What remained for Samus after the sixth report's repairs (the lead, 2026-11-16: "Frozen flame demon wings move with
screen", "Graham still only takes one hit before becoming undamageable", "Legion corpse spawns hurt Samus but can't
be damaged"; docs/design/m7-sixth-report.md 21).

samus-graham-mars-demo   Graham's fight (09-04; src/samus/weapons.c enemy_box, the flash rule). New as SAMUS, Aria's
  room request into 09-04 at x 40, RIGHT for 60 frames, A pressed through his scene (700 frames: the fight starts
  with a second Graham, enemy 0x6F with 1500 HP and a hit handler), then B tapped for 400 frames at him. Judged: his
  HP falls at least three times (Aria's own collision step lets every new attack of the player hit him: cvaos
  sub_080421AC remembers the ids of the last three attacks, +0x74-+0x76, read; measured 2026-11-16: 1500 -> 1492 in
  eight hits of 1, his defence 100).
Mutation: SAMUS_GRAHAM_MUTATE=flash (SM_MUT_FLASH_HOLDS): a set +0x2D holds her off for good, as before; one hit.

samus-corpses-mars-demo   Legion's corpses (07-37; weapons.c hit_live_body). New as SAMUS, put in 07-36 at x 20 and
  walked RIGHT into 07-37 for 420 frames, 500 frames with no key (Legion's intro and the start of his fight), then B
  tapped for 600 frames. Judged: a corpse (enemy 0x6C with 200 HP, made in slots 0x49-0xCF by EntityCreateInRange,
  read: cvaos sub_0809F410's maker) is in a slot past 0x48 and loses HP to her (measured: 200 -> 110).
Mutation: SAMUS_CORPSES_MUTATE=low (SM_MUT_LOW_SLOTS): the pass walks slots 0x1B-0x48 only, as before; none is hit.

samus-freeze-camera-mars-demo   A frozen Flame Demon (07-13; src/samus/freeze.c sm_frozen_update). New as SAMUS, Aria's
  room request into 07-13 at x 336 (48 px left of him), her beam (the demo's kit: the Ice Beam) fired three times
  RIGHT and three times UP, then LEFT for 60 frames (the camera follows) and 60 frames still. Judged: his parts (the
  body and eight wing parts, a child's +0x1C him) all frozen, the camera moved, and every frozen part keeps its room
  position (Aria moves a part placed from its parent only through its own update; the body, +0x59 bit 1 set, is moved
  by Aria's camera step, cvaos sub_08000F60).
Mutation: SAMUS_FREEZECAM_MUTATE=screen (SM_MUT_FROZEN_ON_SCREEN): the wing parts keep their place on the screen.

samus-gear-drop-mars-demo   A Clock Tower gear (06-04, its shape at 0x0201316C; the lead: "Vertical Gears in clock tower
  can be dropped down through - shouldn't be able to"; src/samus/samus.c GEAR_NO_DROP). Two sessions, New as SOMA
  (the yardstick) and New as SAMUS, each put on the gear's top (x 96) and then DOWN held with A pressed for 2 frames
  of every 12, 60 frames. Judged: Soma stays on the gear (his feet never below its centre, y 288: measured, its
  turning rim carries him down to 258); and so does she (Fusion's own drop through a one-way platform took her to
  y 388).
Mutation: SAMUS_GEARDROP_MUTATE=drop (SM_MUT_GEAR_DROP): Fusion is told of DOWN; she drops through.

samus-grand-cross-mars-demo   Julius's Grand Cross (05-06; the lead: "Julius's Grand Cross doesn't pull Samus";
  samus.c, the shape's push). Two sessions, New as SOMA (the yardstick) and New as SAMUS, each put in 05-06 at x 60 with
  Julius's HP written down to 1500 (his Grand Cross, state 8, comes then: measured) and her energy kept up, no key.
  Judged: in the frames Julius is in state 8, each is pulled to within 16 px of his x (measured: Soma 65 -> 156 in
  120 frames; she stood at 132).
Mutation: SAMUS_GRANDCROSS_MUTATE=none (SM_MUT_NO_SHAPE_PUSH): the shape's push is not asked; she is not pulled.

samus-julius-crouch-mars-demo   Julius's whip against a crouch (05-06; the lead: "Julius doesn't recognize when Samus
  is morphed or crouched. When Soma crouches, Julius does a crouching whip attack to counter"; samus.c idle_state).
  Julius's whip (cvaos sub_080D0334, his state 7, read) asks the hero's flags (sub_080212C8: slot 0 +0x10) and takes
  his crouching whip, animation 6, when bit 10 (0x400) is set, his standing one, 5, when not. Four sessions after his
  intro: Soma crouched (the yardstick), Samus crouched, Samus in the ball, Samus standing; each time Julius is put in
  his whip (+0x0A 7, +0x0B 0) and his animation (+0x6D) read 4 frames later. Judged: 6 for Soma crouched, her
  crouched and her in the ball, 5 for her standing.
Mutation: SAMUS_JULIUS_MUTATE=flag (SM_MUT_NO_CROUCH_FLAG): her crouch is not marked; Julius whips standing at her.

samus-freeze-axe-mars-demo   A frozen Minotaur's axe (the lead: "Red minotaur (and I assume regular ones too) axes aren't
  frozen when frozen with ice"; src/samus/freeze.c freeze_group). New as SAMUS (the demo's kit: the Ice Beam), one
  session: 02-07 48 px left of the Minotaur (enemy 0x15), then 08-07 48 px left of the Red Minotaur (0x58); each time
  one shot RIGHT and one UP (one keeps him alive: her beam of 2026-11-16 kills him in three). His axe is entities
  hung from him by +0x14 (the first's +0x14 him, the next's the first: measured). Judged: he is frozen, at least one
  entity hangs from him by +0x14, and every one of them is frozen.
Mutation: SAMUS_FREEZEAXE_MUTATE=owner (SM_MUT_FREEZE_NO_OWNER): +0x14 is not followed; his axe is not frozen.
samus-spark-hold-mars-demo   Her stored shinespark through a warp and a statue save (the lead: "Can we pause the
  shinespark timer when warping and saving?"; src/samus/samus.c, after Fusion's step). New as SAMUS, one session:
  warp room 01-12 visited, then warp room 00-01, the store (gSamusAnimationInfo.shinesparkTimer, Fusion's 180) written,
  UP on the warp point, LEFT and A on the warp map; then save room 00-14, walked to the statue, the store written
  again, UP and A through the save. Every frame the store, Aria's hold byte (0x0200001B) and state (0x02000064) are
  read (A is tapped only while Aria holds her: A on a free Samus with a store sparks it away). Judged, for each: the
  store falls in no frame that Aria held the player at both its ends (but one step from a value 4 modulo 16, Fusion's
  sound), Aria did hold her (else the rule is unjudged), and the store is left in the frame Aria lets her go.
Mutation: SAMUS_SPARKHOLD_MUTATE=runs (SM_MUT_SPARK_RUNS): the store runs down under the hold as before.
samus-boat-mars-demo   07-25's boat (the lead: "When walking into the tall room in Eastern Reservoir with the boat
  pushing puzzle, there's a weird clipdata in the doorway that partially blocks Samus" and "That same boat in the above
  room can't be pushed"; src/samus/samus.c shape_surface, boat_snapshot). New as SAMUS, one session. A: put in 07-25
  at x 60, LEFT for 150 frames (down beside the boat, on the low ground), then LEFT held with A held 20 frames of
  every 40 for 240 frames: she leaves through the left doorway into 07-23; then, 30 frames later, RIGHT for up to 400
  frames (the way into 07-23 takes about 200): she walks back in along the doorway's floor (her feet at y 412 or below while x is 0-31; the floor is 415) and on past x 48
  (the gear's circle was answered for every registered shape, and the boat's +0x18, its room x 80, made one about it
  that rose across the doorway: a ramp in it, answered while she stands or falls; measured with it: lifted to y 400
  and held at x 8-10). B: put in 07-25 again,
  the same 150 frames LEFT, then RIGHT for 200 frames: the boat (the room's shape at 0x0201316C, its x from +0x40)
  moves right at least 12 px, or slides off (its state, +0x0A, 2 or more; measured on Soma: 80 -> 98 in 80 frames).
Mutations: SAMUS_BOAT_MUTATE=circle (SM_MUT_ANY_SHAPE_CIRCLE): A fails; =air (SM_MUT_BOAT_AIR): B fails.
samus-pseudo-screw-mars-demo   Her pseudo Screw Attack (the lead: "spin jumping into an enemy with a full charge should
  do damage to that enemy. If the damage is enough to kill, Samus isn't damaged. If it's not enough, it's a trade";
  and 2026-11-18: "It should be equal in strength to the damage of one charged beam shot (whatever beam Samus
  currently has)"; src/samus/weapons.c sw_hit_pass, pseudo_damage). Three sessions, each New as SAMUS, her Screw
  Attack and Speed Booster taken off (suitMisc 0x75), in 03-05 (its one enemy, a Minotaur, enemy 0x15, defence 12, at
  x 96; 02-07's has other enemies about, and one of them took the spin): put at x 160, RIGHT tapped (she faces away),
  B held 90 frames (the charge; the shot it starts with flies away from him). C, the yardstick: his HP raised to
  12288, LEFT+B for a frame (she turns), B for 12, then let go: her charged shot hits him; what he lost is one charged
  shot's worth (measured with the demo's kit, every beam: 181). K: his HP set to that worth, then LEFT, A for 14
  frames, B still held, for up to 120 frames, until he is hit. T: the same with his HP raised to 12288.
  Judged: C hits; K, he dies (HP 0 or below, or his slot emptied) and her energy (Aria's HP word) is what it was; T,
  he loses exactly what C's charged shot took, she loses energy, and her pseudo hits counter (the weapons block's
  +0x2F4) moved in K and T.
Mutations: SAMUS_PSEUDO_MUTATE=none (SM_MUT_NO_PSEUDO_SCREW): no pseudo screw; K fails (he lives, she is hurt);
  =figure (SM_MUT_PSEUDO_FIGURE): MARS's pseudo screw figure, as before; T fails (890 against 181).
samus-chaos-statues-mars-demo   Chaos's statues lock her abilities while they cast (the lead, 2026-11-18: "Red statue:
  Samus can't charge her beam / Blue statue: Samus can't use Screw Attack or Space Jump / Yellow Statue: Samus can't
  use missiles"; src/samus/samus.c statue_lock). New as SAMUS (the demo's whole kit), Aria's room request into 11-20
  (Chaos's first phase) at x 120, A tapped through his scene (300 frames), then B held for 620 frames, her energy
  kept up (Aria's HP word every 40 frames). Every frame: which statues cast (slots 0x49-0x7F holding cvaos
  sub_080A2B90; a statue casts while its +0x0B is 10, 30 or 20 for its index +0x22 0 red, 1 blue, 2 yellow), her
  three equipment words (gEquipment +0x0A-+0x0C in her swap buffer) and her charge (gSamusData +0x0C). Judged: each
  colour cast on 10 frames or more; on every frame a colour cast and had cast the frame before, its bits (red the
  Charge Beam, blue the Space Jump and Screw Attack, yellow the four missile bits) are off, and on every frame it did
  neither they are as before the fight; her charge stays 0 while the red statue casts and reaches 64 when it does not;
  and after the statues have cast, a frame with none casting has her words as before the fight.
Mutation: SAMUS_STATUES_MUTATE=none (SM_MUT_NO_STATUE_LOCK): nothing is locked; fails.
samus-chaos-arrival-mars-demo   Her arrival in Chaos's second phase (the lead, 2026-11-18: "Samus spawns in to the Chaos
  Phase 2 too low into the floor"; src/samus/samus.c, the resync when the engine moves slot 0). Two sessions, New as
  SOMA (the yardstick) and New as SAMUS: Aria's room request into 11-20, A tapped through Chaos's scene (300 frames),
  30 frames, then Chaos's state (slot 0x1B +0x0A) set to 3, his own death sequence, which takes the hero into 11-22
  and puts slot 0 at (80, 208), inside the floor (its top y 192); the hero's HP word kept up. Judged after 90 frames
  in 11-22: both taken there, Soma on the floor (measured: 191), and her feet within 1 px of his.
Mutation: SAMUS_ARRIVAL_MUTATE=floor (SM_MUT_ARRIVE_IN_FLOOR): she stays where slot 0 was put (207); fails.
samus-dryad-seed-mars-demo   A Dryad's seeds (the lead, 2026-11-18: "Dryad was able to hit me with seeds and stun me
  and then hit me with more seeds while I was stunned, effectively stunlocking me. Should probably be invulnerable to
  seeds while actively being hit by them"; src/samus/samus.c seed_guard). Two sessions, New as SOMA (the yardstick)
  and New as SAMUS, each put by Aria's room request in 07-20 at x 250 (07-20's first Dryad, enemy 0x46, stands at
  x 320) and left without a key for 330 frames. Every frame: the hero's HP word, whether a seed (cvaos sub_080AE7E4)
  rides on the hero (its state 3), and her Fusion invincibility timer and pose. Judged: a seed rode on Soma and hit
  him four times or more (measured: six ticks, 16 frames apart, his state never a throw); a seed rode on her and hit
  her; and no hit landed on her while Fusion's invincibility from her last hit still ran.
Mutation: SAMUS_SEED_MUTATE=stunlock (SM_MUT_SEED_STUNLOCK): the seed hits her every 16 frames as before; fails.
samus-spark-ride-mars-demo   Her sideways shinespark over 07-20's first mound (the lead, 2026-11-18: "Samus bonks on the
  ledge at the start of the hallway leading to the waterfall", in 07-20, "a shinespark started horizontally in the
  warp room heading to the right"; src/samus/samus.c spark_ride). Two sessions, New as SOMA (the yardstick for the
  floor) and New as SAMUS, each put by Aria's room request in 07-20 at x 8 (its floor; the mound, 16 px of slopes,
  x 32-159, 24 px ahead), enemies' hits held off. Soma: RIGHT for 90 frames. She: her whole suit, a shinespark stored
  (Fusion's 180), A, RIGHT held until the spark's pose (0x24) and let go, 90 frames. Judged: her spark carries past
  x 200 with no bonk (pose 0x25); her height above the floor stays Fusion's 8 px (151 against Soma's 159) over the
  mound's top (135 against 143); past it she is back on Fusion's line (151), her line risen 16 at most and 0 again.
Mutation: SAMUS_SPARKRIDE_MUTATE=lands (SM_MUT_SPARK_LANDS): Fusion's landing ends the spark at x 62; fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .crossing_progress import aria_room_request

import sram_trace as T  # noqa: E402

P0, SLOT = 0x020004E4, 0x84
CAM_X, CAM_Y = 0x0200A09A, 0x0200A09E
GRAHAM, LEGION, FLAME_DEMON, JULIUS = 0x6F, 0x6C, 0x68, 0x6E


def image(name, base, mut, defines):
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut:
        opts["defines"] = {defines[mut]: 1}
    img, _ = C.build_variant(name + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    return img


def castle(img, out, tag, P, hero=0):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=120)
    p = AP.Play(t, P)
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    if hero == 1:
        H.new_game(p, 1, P, "New as SOMA")
    else:
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "ride")
        W.step_off_and_board(p, 0, P, "board")
        W.elevator_to_castle(p, P, "elevator")
    p.run(100)
    return t, p


def room_y(t):
    return AP.AC.sx(t.read(P0 + 0x46, 16)) + t.read(CAM_Y, 16)


def slots(t, pred):
    """The entity slots 0x1B-0xCF holding an update for which pred(address) holds."""
    return [e for e in range(0x1B, 0xD0) if t.read(P0 + e * SLOT, 32) and pred(P0 + e * SLOT)]


def hp(t, a):
    return AP.AC.sx(t.read(a + 0x34, 16))


def tap(t, keys, n, every=8):
    for i in range(n):
        t.keys(keys if i % every < 2 else "none")
        t.run(1)


def finish(check, out, res, P):
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def samus_graham(check="samus-graham-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_GRAHAM_MUTATE", "")
    img = image("graham-demo", base, mut, {"flash": "SM_MUT_FLASH_HOLDS"})
    res, P = {"mutation": mut or None, "base": base, "hp": []}, []
    t, p = castle(img, out, "S", P)
    try:
        aria_room_request(t, 9, 4, 40, 120)
        p.run(40)
        t.keys("RIGHT")
        p.run(60)
        tap(t, "A", 700)
        him = slots(t, lambda a: t.read(a + 0x36, 8) == GRAHAM and t.read(a + 0x80, 32))
        res["slots"] = ["%02X" % e for e in him]
        if him:
            a = P0 + him[0] * SLOT
            last = hp(t, a)
            res["hp"].append(last)
            for i in range(400):
                t.keys("B" if i % 8 < 2 else "none")
                t.run(1)
                if hp(t, a) != last:
                    last = hp(t, a)
                    res["hp"].append(last)
        t.keys("none")
        t.shot(os.path.join(out, "graham.png"))
    finally:
        t.close()
    falls = sum(1 for x, y in zip(res["hp"], res["hp"][1:]) if y < x)
    res["falls"] = falls
    if falls < 3:
        P.append("Graham's HP fell %d times under 400 frames of her fire: %r" % (falls, res))
    return finish(check, out, res, P)


def samus_corpses(check="samus-corpses-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_CORPSES_MUTATE", "")
    img = image("corpses-demo", base, mut, {"low": "SM_MUT_LOW_SLOTS"})
    res, P = {"mutation": mut or None, "base": base}, []
    t, p = castle(img, out, "S", P)
    seen = {}
    try:
        aria_room_request(t, 7, 36, 20, 120)
        p.run(40)
        t.keys("RIGHT")
        p.run(420)
        t.keys("none")
        p.run(500)
        res["room"] = list(W.a_room(t))
        for i in range(600):
            t.keys("B" if i % 8 < 2 else "none")
            t.run(1)
            if i % 4 == 0:
                for e in slots(t, lambda a: t.read(a + 0x36, 8) == LEGION and (a - P0) // SLOT > 0x48
                               and hp(t, a) > 0):
                    h = hp(t, P0 + e * SLOT)
                    seen[e] = min(seen.get(e, h), h)
        t.keys("none")
        t.shot(os.path.join(out, "corpses.png"))
    finally:
        t.close()
    res["corpses"] = {"%02X" % e: v for e, v in sorted(seen.items())}
    if not seen:
        P.append("no corpse of Legion's in a slot past 0x48: %r" % res)
    elif not any(v < 200 for v in seen.values()):
        P.append("no corpse lost HP to her fire: %r" % res["corpses"])
    return finish(check, out, res, P)


def samus_freeze_camera(check="samus-freeze-camera-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_FREEZECAM_MUTATE", "")
    img = image("freezecam-demo", base, mut, {"screen": "SM_MUT_FROZEN_ON_SCREEN"})
    res, P = {"mutation": mut or None, "base": base}, []
    t, p = castle(img, out, "S", P)

    def parts():
        body = {P0 + e * SLOT for e in slots(t, lambda a: t.read(a + 0x36, 8) == FLAME_DEMON)}
        return {e: (AP.AC.sx(t.read(P0 + e * SLOT + 0x42, 16)) + t.read(CAM_X, 16),
                    AP.AC.sx(t.read(P0 + e * SLOT + 0x46, 16)) + t.read(CAM_Y, 16))
                for e in slots(t, lambda a: a in body or t.read(a + 0x1C, 32) in body)}
    try:
        aria_room_request(t, 7, 13, 336, 100)          # (the request's y lands 48 px lower)
        p.run(40)
        t.keys("RIGHT")
        p.run(3)
        for keys in ("B", "B", "B", "UP+B", "UP+B", "UP+B"):
            t.keys(keys)
            p.run(2)
            t.keys("UP" if "UP" in keys else "none")
            p.run(14)
        rec = bytes(t.mem(0x0203D300, 40 * 6))
        frozen = {rec[i * 6 + 4] for i in range(40) if rec[i * 6 + 5]}
        a, cam0 = parts(), (t.read(CAM_X, 16), t.read(CAM_Y, 16))
        t.keys("LEFT")
        p.run(60)
        t.keys("none")
        p.run(60)
        b, cam1 = parts(), (t.read(CAM_X, 16), t.read(CAM_Y, 16))
        t.shot(os.path.join(out, "flame-demon.png"))
    finally:
        t.close()
    res.update({"parts": len(a), "frozen": sorted("%02X" % e for e in a if e in frozen), "camera": [cam0, cam1],
                "moved": {"%02X" % e: [a[e], b.get(e)] for e in a if b.get(e) != a[e]}})
    if not (len(a) >= 9 and all(e in frozen for e in a)):
        P.append("the Flame Demon was not frozen whole: %r" % res)
    elif cam0 == cam1:
        P.append("the camera did not move: %r" % res)
    elif res["moved"]:
        P.append("frozen parts moved in the room while the camera moved: %r" % res["moved"])
    return finish(check, out, res, P)


def gear_session(img, out, tag, hero, P):
    t, p = castle(img, out, tag, P, hero)
    ys = []
    try:
        aria_room_request(t, 6, 4, 96, 150)
        p.run(60)
        ys.append(room_y(t))
        for i in range(60):
            t.keys("DOWN+A" if i % 12 < 2 else "DOWN")
            t.run(1)
            ys.append(room_y(t))
        t.keys("none")
        t.shot(os.path.join(out, tag + "-gear.png"))
    finally:
        t.close()
    return {"y_first": ys[0], "y_max": max(ys), "y_last": ys[-1]}


def samus_gear_drop(check="samus-gear-drop-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_GEARDROP_MUTATE", "")
    img = image("geardrop-demo", base, mut, {"drop": "SM_MUT_GEAR_DROP"})
    res, P = {"mutation": mut or None, "base": base}, []
    n = res["N"] = gear_session(img, out, "N", 1, P)
    s = res["S"] = gear_session(img, out, "S", 0, P)
    limit = 288                                        # the gear's centre (y 288, radius 64): below it is through
                                                       # (Soma rides its turning rim down to 258, measured)
    if not (n["y_max"] <= limit):
        P.append("Soma, the yardstick, went down through the gear: %r" % n)
    if not (s["y_max"] <= limit):
        P.append("DOWN with A took her down through the gear (her feet to y %d, Soma's to %d): %r"
                 % (s["y_max"], n["y_max"], s))
    return finish(check, out, res, P)


def cross_session(img, out, tag, hero, P):
    t, p = castle(img, out, tag, P, hero)
    jul = P0 + 0x24 * SLOT
    res = {"pulled": []}
    try:
        aria_room_request(t, 5, 6, 60, 120)
        p.run(40)
        for f in range(1300):
            if f == 460:
                t.write(jul + 0x34, 16, 1500)          # Julius's HP down: his Grand Cross comes
            if f % 40 == 0:
                t.write(0x0201327A, 16, 300 if hero == 1 else 99)   # the hero's HP word kept up
            t.run(1)
            if t.read(jul, 32) and t.read(jul + 0x36, 8) == JULIUS and t.read(jul + 0x0A, 8) == 8:
                jx = AP.AC.sx(t.read(jul + 0x42, 16)) + t.read(CAM_X, 16)
                res["pulled"].append(abs(W.a_x(t) - jx))
        t.shot(os.path.join(out, tag + "-cross.png"))
    finally:
        t.close()
    res["frames"] = len(res["pulled"])
    res["nearest"] = min(res["pulled"]) if res["pulled"] else None
    res["pulled"] = res["pulled"][::20]
    return res


def samus_grand_cross(check="samus-grand-cross-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_GRANDCROSS_MUTATE", "")
    img = image("grandcross-demo", base, mut, {"none": "SM_MUT_NO_SHAPE_PUSH"})
    res, P = {"mutation": mut or None, "base": base}, []
    n = res["N"] = cross_session(img, out, "N", 1, P)
    s = res["S"] = cross_session(img, out, "S", 0, P)
    if not (n["frames"] and n["nearest"] is not None and n["nearest"] <= 16):
        P.append("Soma, the yardstick, was not pulled to Julius in his Grand Cross: %r" % n)
    if not (s["frames"] and s["nearest"] is not None and s["nearest"] <= 16):
        P.append("she was not pulled to Julius in his Grand Cross (nearest %r px; Soma %r): %r"
                 % (s["nearest"], n["nearest"], s))
    return finish(check, out, res, P)


def whip_session(img, out, tag, hero, keys, P):
    """After Julius's intro: the hero's keys (a list of (keys, frames)), then Julius put in his whip; his animation."""
    t, p = castle(img, out, tag, P, hero)
    jul = P0 + 0x24 * SLOT
    try:
        aria_room_request(t, 5, 6, 60, 120)
        for f in range(640):
            if f % 40 == 0:
                t.write(0x0201327A, 16, 300 if hero == 1 else 99)
            t.run(1)
        for k, n in keys:
            t.keys(k)
            t.run(n)
        flags = t.read(P0 + 0x10)
        t.write(jul + 0x0A, 8, 7)
        t.write(jul + 0x0B, 8, 0)
        t.write(jul + 0x0C, 8, 0)
        t.run(4)
        anim = t.read(jul + 0x6D, 8)
        t.shot(os.path.join(out, tag + "-whip.png"))
        t.keys("none")
    finally:
        t.close()
    return {"flags": "%08X" % flags, "anim": anim}


def samus_julius_crouch(check="samus-julius-crouch-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_JULIUS_MUTATE", "")
    img = image("juliuscrouch-demo", base, mut, {"flag": "SM_MUT_NO_CROUCH_FLAG"})
    res, P = {"mutation": mut or None, "base": base}, []
    res["N"] = whip_session(img, out, "N", 1, [("DOWN", 20)], P)
    res["S"] = whip_session(img, out, "S", 0, [("none", 4), ("DOWN", 20)], P)
    res["B"] = whip_session(img, out, "B", 0, [("none", 4), ("DOWN", 3), ("none", 6), ("DOWN", 3), ("none", 20)], P)
    res["U"] = whip_session(img, out, "U", 0, [("none", 20)], P)
    for k, want, what in (("N", 6, "Soma crouched (the yardstick)"), ("S", 6, "her crouched"),
                          ("B", 6, "her in the ball"), ("U", 5, "her standing")):
        if res[k]["anim"] != want:
            P.append("%s: Julius's whip took animation %r, %d wanted (%r)" % (what, res[k]["anim"], want, res[k]))
    return finish(check, out, res, P)


def axe_target(t, p, room, x, y, eid):
    aria_room_request(t, room[0], room[1], x, y)
    p.run(40)
    t.keys("RIGHT")
    p.run(3)
    for keys in ("B", "UP+B"):
        t.keys(keys)
        p.run(2)
        t.keys("UP" if "UP" in keys else "none")
        p.run(14)
    t.keys("none")
    rec = bytes(t.mem(0x0203D300, 40 * 6))
    frozen = {rec[i * 6 + 4] for i in range(40) if rec[i * 6 + 5]}
    him = next((e for e in range(0x1B, 0xD0) if t.read(P0 + e * SLOT, 32) and t.read(P0 + e * SLOT + 0x36, 8) == eid),
               None)
    hung, todo = [], [him] if him is not None else []
    while todo:
        m = P0 + todo.pop() * SLOT
        for e in range(0x1B, 0xD0):
            a = P0 + e * SLOT
            if t.read(a, 32) and t.read(a + 0x14, 32) == m and e not in hung:
                hung.append(e)
                todo.append(e)
    return {"room": list(W.a_room(t)), "him": him, "him_frozen": him in frozen,
            "hung": ["%02X" % e for e in hung], "hung_frozen": ["%02X" % e for e in hung if e in frozen]}


def samus_freeze_axe(check="samus-freeze-axe-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_FREEZEAXE_MUTATE", "")
    img = image("freezeaxe-demo", base, mut, {"owner": "SM_MUT_FREEZE_NO_OWNER"})
    res, P = {"mutation": mut or None, "base": base}, []
    t, p = castle(img, out, "S", P)
    try:
        res["minotaur"] = axe_target(t, p, (2, 7), 256, 140, 0x15)
        t.shot(os.path.join(out, "minotaur.png"))
        res["red_minotaur"] = axe_target(t, p, (8, 7), 176, 52, 0x58)
        t.shot(os.path.join(out, "red-minotaur.png"))
    finally:
        t.close()
    for k in ("minotaur", "red_minotaur"):
        r = res[k]
        if not (r["him_frozen"] and r["hung"] and r["hung_frozen"] == r["hung"]):
            P.append("%s: frozen %r, his axe's entities %r, of them frozen %r" % (k, r["him_frozen"], r["hung"],
                                                                                r["hung_frozen"]))
    return finish(check, out, res, P)


SPARK = 0x02035800 + (0x030012DC - 0x03000000)     # gSamusAnimationInfo.shinesparkTimer in her swap buffer
A_HOLD, A_STATE = 0x0200001B, 0x02000064


def spark_rows(t, n, keys_every=None):
    """n frames, one row a frame: (store, hold, state). keys_every=(key, period): the key held 2 frames of each
    period while Aria holds the player, for prompts (A on a free Samus with a store would spark it away)."""
    rows = []
    while len(rows) < n:
        m = min(n - len(rows), keys_every[1] if keys_every else n)
        if keys_every:
            t.keys(keys_every[0] if t.read(A_HOLD, 8) else "none")
            r, _ = t.frames(2, watch=((SPARK, 8), (A_HOLD, 8), (A_STATE, 8)))
            t.keys("none")
            r2, _ = t.frames(m - 2, watch=((SPARK, 8), (A_HOLD, 8), (A_STATE, 8))) if m > 2 else ([], 0)
            r += r2
        else:
            r, _ = t.frames(m, watch=((SPARK, 8), (A_HOLD, 8), (A_STATE, 8)))
        rows += [tuple(x["v"]) for x in r]
    return rows


def spark_judge(rows):
    """The falls of the store in frames held at both ends (but from a value 4 modulo 16), the held frames, and the
    store in the frame Aria let her go (after it she is free, and the store runs down as Fusion's does)."""
    falls = held = 0
    end = None
    for a, b in zip(rows, rows[1:]):
        if a[1] and b[1]:
            held += 1
            if b[0] < a[0] and (a[0] & 15) != 4:
                falls += a[0] - b[0]
        if a[1] and not b[1]:
            end = b[0]
    return {"falls": falls, "held": held, "end": end, "start": rows[0][0] if rows else None}


def samus_spark_hold(check="samus-spark-hold-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    from .samus_life import her_x
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_SPARKHOLD_MUTATE", "")
    img = image("sparkhold-demo", base, mut, {"runs": "SM_MUT_SPARK_RUNS"})
    res, P = {"mutation": mut or None, "base": base}, []
    t, p = castle(img, out, "S", P)
    try:
        aria_room_request(t, 1, 12, 120, 120)
        p.run(120)
        aria_room_request(t, 0, 1, 120, 120)
        p.run(120)
        t.write(SPARK, 8, 180)
        t.keys("UP")
        rows = spark_rows(t, 4)
        t.keys("none")
        rows += spark_rows(t, 60)
        for k in ("LEFT", "none"):
            t.keys(k)
            rows += spark_rows(t, 6)
        rows += spark_rows(t, 20)
        t.keys("A")
        rows += spark_rows(t, 4)
        t.keys("none")
        rows += spark_rows(t, 300)
        res["warp"] = dict(spark_judge(rows), room=list(W.a_room(t)))
        res["warp_rows"] = rows
        t.shot(os.path.join(out, "warp.png"))
        aria_room_request(t, 0, 14, 0x60, 0x80)
        p.run(160)
        t.keys("RIGHT")
        for _ in range(120):
            if her_x(t) >= 118:
                break
            t.run(1)
        t.keys("none")
        t.run(40)
        t.write(SPARK, 8, 180)
        t.keys("UP")
        rows = spark_rows(t, 4)
        t.keys("none")
        rows += spark_rows(t, 360, ("A", 30))
        res["save"] = dict(spark_judge(rows), room=list(W.a_room(t)))
        res["save_rows"] = rows
        t.shot(os.path.join(out, "save.png"))
    finally:
        t.close()
    for k in ("warp", "save"):
        r = res[k]
        if not r["held"]:
            P.append("%s: Aria never held her, so the store's hold is unjudged: %r" % (k, r))
        elif r["falls"] or not r["end"]:
            P.append("%s: her stored shinespark fell %d under Aria's hold (%d frames), %r left when it let her go"
                     % (k, r["falls"], r["held"], r["end"]))
    return finish(check, out, res, P)


def boat_state(t):
    b = t.read(0x0201316C)
    if not b:
        return None
    return {"x": AP.AC.sx(t.read(b + 0x42, 16)) + t.read(CAM_X, 16), "state": t.read(b + 0x0A, 8)}


def samus_boat(check="samus-boat-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_BOAT_MUTATE", "")
    img = image("boat-demo", base, mut, {"circle": "SM_MUT_ANY_SHAPE_CIRCLE", "air": "SM_MUT_BOAT_AIR"})
    res, P = {"mutation": mut or None, "base": base}, []
    t, p = castle(img, out, "S", P)
    try:
        aria_room_request(t, 7, 25, 60, 400)
        p.run(60)
        t.keys("LEFT")
        p.run(150)
        res["a_start"] = [W.a_x(t), room_y(t), list(W.a_room(t))]
        res["a_boat"] = boat_state(t)
        path = []
        for i in range(240):
            t.keys("LEFT+A" if i % 40 < 20 else "LEFT")
            p.run(1)
            if i % 10 == 9:
                path.append([W.a_x(t), room_y(t)] + list(W.a_room(t)))
            if W.a_room(t) == (7, 23):
                break
        t.keys("none")
        res["a_path"] = path
        res["a_room"] = list(W.a_room(t))
        p.run(30)
        back = []
        t.keys("RIGHT")
        for i in range(400):
            p.run(1)
            if W.a_room(t) == (7, 25):
                back.append([W.a_x(t), room_y(t)])
                if len(back) % 20 == 10:
                    t.shot(os.path.join(out, "a-in-%03d.png" % len(back)))
                if back[-1][0] >= 64:
                    break
        t.keys("none")
        res["a_back"] = back[::8] + back[-1:]
        res["a_back_door"] = sorted({y for x, y in back if 0 <= x < 32})
        res["a_back_end"] = back[-1] if back else None
        aria_room_request(t, 7, 25, 60, 400)
        p.run(60)
        t.keys("LEFT")
        p.run(150)
        t.keys("none")
        p.run(30)
        res["b_start"] = [W.a_x(t), room_y(t)]
        res["b_boat0"] = b0 = boat_state(t)
        seen = []
        t.keys("RIGHT")
        for i in range(20):
            p.run(10)
            seen.append(boat_state(t))
        t.keys("none")
        res["b_boat"] = seen
        t.shot(os.path.join(out, "b-push.png"))
    finally:
        t.close()
    if res["a_room"] != [7, 23]:
        P.append("A: she did not leave 07-25 through its left doorway: %r" % res["a_path"][-6:])
    elif not res["a_back_end"] or res["a_back_end"][0] < 48 or any(y < 412 for y in res["a_back_door"]):
        P.append("A: walking back in from 07-23 she was held or lifted in the doorway: her y there %r, she ended at %r"
                 % (res["a_back_door"], res["a_back_end"]))
    moved = [s for s in seen if s is None or s["state"] >= 2 or (b0 and s["x"] - b0["x"] >= 12)]
    if not b0 or not moved:
        P.append("B: the boat did not move under her push: from %r, %r" % (b0, seen[-3:]))
    return finish(check, out, res, P)


HER_HP, PSEUDO_HITS = 0x0201327A, 0x0203DFF4
SB_SUITMISC = 0x02035800 + (0x0300131C - 0x03000000)


W_LAST_ATTACK, W_LAST_TYPE = 0x0203DD3C, 0x0203DD30   # the weapons block's +0x3C (the attack of her last hit), +0x30


def pseudo_find(t, p):
    aria_room_request(t, 3, 5, 160, 140)
    p.run(40)
    t.write(SB_SUITMISC, 8, 0x75)
    t.keys("RIGHT")
    p.run(2)
    t.keys("B")
    p.run(90)
    return next((e for e in range(0x1B, 0xD0) if t.read(P0 + e * SLOT, 32) and t.read(P0 + e * SLOT + 0x36, 8) == 0x15),
                None)


def charged_run(t, p):
    """C: the yardstick, one charged shot of her beam into him (his HP raised so that it cannot kill)."""
    him = pseudo_find(t, p)
    if him is None:
        return {"him": None}
    a = P0 + him * SLOT
    t.write(a + 0x34, 16, 12288)
    r = {"him": "%02X" % him, "hp0": hp(t, a), "charged_fig": t.read(0x0203DD3A, 8), "beam_fig": t.read(0x0203DD39, 8)}
    t.keys("LEFT+B")                                   # turn to him, the charge held
    p.run(1)
    t.keys("B")
    p.run(12)
    t.keys("none")                                     # the charged shot
    hit_at = None
    for i in range(60):
        p.run(1)
        if hit_at is None and hp(t, a) < r["hp0"]:
            hit_at = i
            p.run(4)
            break
    r.update({"hit_at": hit_at, "hp1": hp(t, a), "attack": t.read(W_LAST_ATTACK, 16), "type": t.read(W_LAST_TYPE, 16)})
    r["lost"] = r["hp0"] - r["hp1"]
    return r


def pseudo_run(t, p, set_hp):
    him = pseudo_find(t, p)
    if him is None:
        return {"him": None}
    a = P0 + him * SLOT
    if set_hp:
        t.write(a + 0x34, 16, set_hp)
    r = {"him": "%02X" % him, "hp0": hp(t, a), "her0": t.read(HER_HP, 16), "pseudo0": t.read(PSEUDO_HITS, 8),
         "poses": []}
    t.keys("LEFT+A+B")
    hit_at = None
    for i in range(120):
        if i == 14:                                    # a lower jump: held longer she meets the ceiling and passes
            t.keys("LEFT+B")                           # over him (measured)
        p.run(1)
        r["poses"].append(t.read(0x02035800 + (0x03001245 - 0x03000000), 8))
        if i % 6 == 0:
            r.setdefault("path", []).append([W.a_x(t), room_y(t), AP.AC.sx(t.read(a + 0x42, 16)) + t.read(CAM_X, 16)])
        if hit_at is None and (not t.read(a, 32) or hp(t, a) < r["hp0"]):
            hit_at = i
            r["hp_hit"] = hp(t, a) if t.read(a, 32) else None
            r["attack"], r["type"] = t.read(W_LAST_ATTACK, 16), t.read(W_LAST_TYPE, 16)
        if hit_at is not None and i >= hit_at + 40:
            break
    t.keys("none")
    p.run(20)
    alive = bool(t.read(a, 32)) and t.read(a + 0x36, 8) == 0x15
    r.update({"hit_at": hit_at, "alive": alive and hp(t, a) > 0, "hp1": hp(t, a) if alive else None,
              "her1": t.read(HER_HP, 16), "pseudo1": t.read(PSEUDO_HITS, 8)})
    r["poses"] = sorted(set(r["poses"]))
    return r


def samus_pseudo_screw(check="samus-pseudo-screw-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_PSEUDO_MUTATE", "")
    img = image("pseudo-demo", base, mut, {"none": "SM_MUT_NO_PSEUDO_SCREW", "figure": "SM_MUT_PSEUDO_FIGURE"})
    res, P = {"mutation": mut or None, "base": base}, []
    for tag in ("C", "K", "T"):
        t, p = castle(img, out, tag, P)
        try:
            if tag == "C":
                res[tag] = charged_run(t, p)
            else:
                lost = res["C"].get("lost") or 0
                res[tag] = pseudo_run(t, p, 12288 if tag == "T" else max(1, lost))
            t.shot(os.path.join(out, tag + ".png"))
        finally:
            t.close()
    c, k, tr = res["C"], res["K"], res["T"]
    if not c.get("him") or c.get("hit_at") is None or not c.get("lost") or c["lost"] <= 0:
        P.append("C: her charged shot did not hit the Minotaur (no yardstick): %r" % c)
    if not k.get("him") or k.get("alive") or k.get("her1") != k.get("her0") or k.get("pseudo1") == k.get("pseudo0"):
        P.append("K: the spin with a full charge did not kill unhurt a Minotaur a charged shot kills: %r" % k)
    if (not tr.get("him") or not tr.get("alive") or tr.get("hp_hit") is None
            or tr.get("her1", 0) >= tr.get("her0", 0) or tr.get("pseudo1") == tr.get("pseudo0")):
        P.append("T: the spin into a Minotaur it cannot kill was not a trade: %r" % tr)
    elif c.get("lost") and tr["hp0"] - tr["hp_hit"] != c["lost"]:
        P.append("T: the spin took %d HP, one charged shot %d" % (tr["hp0"] - tr["hp_hit"], c["lost"]))
    return finish(check, out, res, P)


SB_WORDS = 0x02035800 + (0x0300131A - 0x03000000)   # gEquipment +0x0A beams, +0x0B weapons, +0x0C suits (swap buffer)
SB_CHARGE = 0x02035800 + (0x03001250 - 0x03000000)  # gSamusData.chargeBeamCounter (+0x0C)
LOCK = 0x0203D3F4                                   # samus.c LATE+4: the bits taken (3 bytes), +7 the colours casting
STATUE_STATE = {0: 10, 1: 30, 2: 20}                # a statue's +0x0B while its spell runs, by its index (+0x22)
LOCK_BITS = {0: (0, 0x01), 1: (2, 0x0C), 2: (1, 0x0F)}   # colour -> (word, bits): charge; SJ+SA; missiles


def samus_chaos_statues(check="samus-chaos-statues-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    import layout
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_STATUES_MUTATE", "")
    img = image("statues-demo", base, mut, {"none": "SM_MUT_NO_STATUE_LOCK"})
    upd = layout.load().to_combined("aria", 0x080A2B90) | 1          # cvaos sub_080A2B90, the statue
    res, P = {"mutation": mut or None, "base": base}, []
    t, p = castle(img, out, "S", P)
    rows = []
    try:
        aria_room_request(t, 11, 20, 120, 120)
        p.run(40)
        for i in range(300):                           # Chaos's scene
            t.keys("A" if i % 8 < 2 else "none")
            p.run(1)
        words0 = [t.read(SB_WORDS + w, 8) for w in range(3)]
        t.keys("B")                                    # her charge held through the fight
        for f in range(620):
            if f % 40 == 0:
                t.write(0x0201327A, 16, 99)            # her energy kept up
            p.run(1)
            casting = 0
            for e in range(0x49, 0x80):
                a = P0 + e * SLOT
                if t.read(a, 32) == upd:
                    k = t.read(a + 0x22, 8)
                    if k < 3 and t.read(a + 0x0B, 8) == STATUE_STATE[k]:
                        casting |= 1 << k
            rows.append((casting, [t.read(SB_WORDS + w, 8) for w in range(3)], t.read(SB_CHARGE, 8),
                         t.read(LOCK + 3, 8)))
            if f in (200, 260):
                t.shot(os.path.join(out, "f%03d.png" % f))
        t.keys("none")
        p.run(4)
        words1 = [t.read(SB_WORDS + w, 8) for w in range(3)]
    finally:
        t.close()
    res.update({"words0": words0, "words1": words1, "room": None})
    cast = {k: [i for i, r in enumerate(rows) if (r[0] >> k) & 1] for k in range(3)}
    res["cast_frames"] = {k: (len(v), v[:1] + v[-1:]) for k, v in cast.items()}
    wrong = []
    for i in range(1, len(rows)):
        for k, (w, bits) in LOCK_BITS.items():
            both = (rows[i][0] >> k) & 1 and (rows[i - 1][0] >> k) & 1
            neither = not (rows[i][0] >> k) & 1 and not (rows[i - 1][0] >> k) & 1
            have = rows[i][1][w] & bits & words0[w]
            if both and have:
                wrong.append((i, k, "on while casting", rows[i][1]))
            if neither and have != bits & words0[w]:
                wrong.append((i, k, "off while not casting", rows[i][1]))
    res["wrong"] = wrong[:12]
    red = [rows[i][2] for i in cast[0][1:]]
    other = [r[2] for r in rows if not r[0] & 1]
    res["charge_red_max"], res["charge_else_max"] = max(red or [None]), max(other or [None])
    for k, name in ((0, "red"), (1, "blue"), (2, "yellow")):
        if len(cast[k]) < 10:
            P.append("the %s statue (index %d) did not cast: %r" % (name, k, res["cast_frames"]))
    if wrong:
        P.append("her abilities did not follow the statues: %r" % wrong[:6])
    if not red or max(red) != 0 or not other or max(other) < 64:
        P.append("her charge under the red statue: max %r (and %r elsewhere, from 64 a full charge)"
                 % (res["charge_red_max"], res["charge_else_max"]))
    if not any(r[0] == 0 and r[1] == words0 for r in rows[max(cast[0] + cast[1] + cast[2] or [0]) // 2:]):
        P.append("her kit was not given back after the statues cast: %r" % words0)
    return finish(check, out, res, P)


CHAOS = P0 + 0x1B * SLOT                            # Chaos's first phase (EnemyChaosUpdate)


def arrival_session(img, out, tag, hero, P):
    t, p = castle(img, out, tag, P, hero)
    res = {"ys": []}
    try:
        aria_room_request(t, 11, 20, 120, 120)
        p.run(40)
        for i in range(300):                           # his scene
            t.keys("A" if i % 8 < 2 else "none")
            p.run(1)
        t.keys("none")
        p.run(30)
        res["chaos_id"] = t.read(CHAOS + 0x36, 8)
        t.write(CHAOS + 0x0B, 8, 0)
        t.write(CHAOS + 0x0A, 8, 3)                    # his own death sequence: it takes the hero into 11-22
        for f in range(900):
            if f % 40 == 0:
                t.write(0x0201327A, 16, 300 if hero == 1 else 99)
            p.run(1)
            if list(W.a_room(t)) == [11, 22]:
                res["ys"].append((W.a_x(t), room_y(t)))
                if len(res["ys"]) >= 90:
                    break
        res["room"] = list(W.a_room(t))
        t.shot(os.path.join(out, tag + ".png"))
    finally:
        t.close()
    ys = res.pop("ys")
    res["frames_22"] = len(ys)
    res["first"] = ys[:3]
    res["settled"] = ys[-1] if ys else None
    return res


def samus_chaos_arrival(check="samus-chaos-arrival-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_ARRIVAL_MUTATE", "")
    img = image("arrival-demo", base, mut, {"floor": "SM_MUT_ARRIVE_IN_FLOOR"})
    res, P = {"mutation": mut or None, "base": base}, []
    n = res["N"] = arrival_session(img, out, "N", 1, P)
    s = res["S"] = arrival_session(img, out, "S", 0, P)
    for k, r in (("N", n), ("S", s)):
        if r.get("room") != [11, 22] or r.get("frames_22", 0) < 60 or r.get("chaos_id") != 0x70:
            P.append("%s: not taken into Chaos's second phase (11-22): %r" % (k, r))
    if not P:
        if n["settled"][1] >= 192:
            P.append("N: Soma is not on 11-22's floor (its top y 192): %r" % n)
        if abs(s["settled"][1] - n["settled"][1]) > 1 or abs(s["settled"][0] - n["settled"][0]) > 1:
            P.append("S: her feet at %r, Soma's at %r" % (s["settled"], n["settled"]))
    return finish(check, out, res, P)


SB_POSE, SB_INV = 0x02036A45, 0x02036A49            # gSamusData.pose, .invincibilityTimer (her swap buffer)


def seed_session(img, out, tag, hero, seed_upd, P):
    t, p = castle(img, out, tag, P, hero)
    rows = []
    try:
        aria_room_request(t, 7, 20, 250, 140)          # beside 07-20's first Dryad (enemy 0x46 at x 320)
        for f in range(330):
            p.run(1)
            riding = 0
            for e in range(0x1B, 0x80):
                a = P0 + e * SLOT
                if t.read(a, 32) == seed_upd and t.read(a + 0x0A, 8) == 3:
                    riding = 1
                    break
            rows.append((t.read(0x0201327A, 16), riding, t.read(SB_INV, 8) if hero == 0 else 0,
                         t.read(SB_POSE, 8) if hero == 0 else t.read(P0 + 0x0A, 8)))
            if f == 200:
                t.shot(os.path.join(out, tag + ".png"))
    finally:
        t.close()
    hits = [i for i in range(1, len(rows)) if AP.AC.sx(rows[i][0]) < AP.AC.sx(rows[i - 1][0])]
    res = {"hp0": rows[0][0], "hp1": rows[-1][0], "hits": hits, "riding": sum(r[1] for r in rows),
           "hits_riding": [i for i in hits if rows[i][1] or rows[i - 1][1]],
           # a hit landing while Fusion's invincibility from the last hit still ran (the frame before)
           "hits_in_hold": [i for i in hits if rows[i - 1][2]],
           "states": sorted(set(r[3] for r in rows))}
    return res


def samus_dryad_seed(check="samus-dryad-seed-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    import layout
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_SEED_MUTATE", "")
    img = image("seed-demo", base, mut, {"stunlock": "SM_MUT_SEED_STUNLOCK"})
    seed_upd = layout.load().to_combined("aria", 0x080AE7E4) | 1      # cvaos sub_080AE7E4, a Dryad's seed
    res, P = {"mutation": mut or None, "base": base}, []
    n = res["N"] = seed_session(img, out, "N", 1, seed_upd, P)
    s = res["S"] = seed_session(img, out, "S", 0, seed_upd, P)
    if not n["riding"] or len(n["hits_riding"]) < 4:
        P.append("N: no seed rode on Soma and ticked (the yardstick): %r" % n)
    if not s["riding"] or not s["hits_riding"]:
        P.append("S: no seed rode on her and hit her: %r" % s)
    if s["hits_in_hold"]:
        P.append("S: seeds hit her while the last hit still held her (frames %r): %r" % (s["hits_in_hold"], s))
    return finish(check, out, res, P)


SB = 0x02035800 - 0x03000000          # her Fusion IWRAM, as it stands in the swap buffer outside her update
SPARK_RISE = 0x0203D3FF               # samus.c spark_ride: px her spark's line stands above Fusion's


def ride_session(img, out, tag, hero, P):
    """07-20 at x 8 (its floor; the mound of 1:4 slopes, x 32-159, 16 px high, is 24 px ahead). Soma: RIGHT held for
    90 frames. Samus: her whole suit, a shinespark stored (Fusion's 180), A, RIGHT held until the spark's pose (0x24,
    sideways) and then let go, as Fusion needs no key while it lasts; 90 frames. Every frame x, the room y of slot 0
    and her pose."""
    t, p = castle(img, out, tag, P, hero)
    rows = []
    try:
        aria_room_request(t, 7, 20, 8, 104)
        p.run(40)
        if hero == 0:
            t.write(SB + 0x0300131C, 8, 0x7F)
            t.keys("RIGHT")
            p.run(2)
            t.keys("none")
            p.run(12)
            t.write(SB + 0x030012DC, 8, 180)            # gSamusAnimationInfo.shinesparkTimer
            t.keys("A")
            p.run(1)
        t.keys("RIGHT")
        held = True
        for f in range(90):
            t.write(P0 + 0x1E, 8, 30)                   # no enemy's hit (07-20's Dryads) in the way
            p.run(1)
            pose = t.read(SB + 0x03001245, 8) if hero == 0 else 0
            if held and hero == 0 and pose == 0x24:
                t.keys("none")
                held = False
            rows.append((W.a_x(t), room_y(t), pose, t.read(SPARK_RISE, 8) if hero == 0 else 0))
            if f == 45:
                t.shot(os.path.join(out, "%s.png" % tag))
    finally:
        t.close()
    y0 = rows[0][1]
    top = [r[1] for r in rows if 96 <= r[0] <= 127]
    res = {"rows": rows, "y0": y0, "top": min(top) if top else None, "rise_max": max(r[3] for r in rows),
           "rise_after": [r[3] for r in rows if 176 <= r[0] <= 200], "after": [r[1] for r in rows if 176 <= r[0] <= 200]}
    if hero == 0:
        sp = [i for i, r in enumerate(rows) if r[2] == 0x24]
        res["spark_from"] = sp[0] if sp else None
        res["spark_to_x"] = max(r[0] for r in rows[sp[0]:] if r[2] == 0x24) if sp else None
        res["bonk_at"] = next((r[0] for r in rows if r[2] == 0x25), None)    # SPOSE_DELAY_AFTER_SHINESPARKING
    return res


def samus_spark_ride(check="samus-spark-ride-mars-demo", base="mars-demo"):
    """The bonk at 07-20's mound (the lead, 2026-11-18; src/samus/samus.c spark_ride)."""
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_SPARKRIDE_MUTATE", "")
    img = image("sparkride-demo", base, mut, {"lands": "SM_MUT_SPARK_LANDS"})
    res, P = {"mutation": mut or None, "base": base}, []
    n = res["N"] = ride_session(img, out, "N", 1, P)
    s = res["S"] = ride_session(img, out, "S", 0, P)
    if n["top"] is None or n["top"] > n["y0"] - 12:
        P.append("N: Soma did not walk over the mound's top (the yardstick): %r" % n)
    if s["spark_from"] is None or s["bonk_at"] is not None or (s["spark_to_x"] or 0) < 200:
        P.append("S: her sideways spark did not carry past the mound to x 200 (bonk at x %r, spark to x %r)"
                 % (s["bonk_at"], s["spark_to_x"]))
    elif s["top"] is None or n["top"] is None or n["y0"] - s["y0"] != 8 \
            or abs((n["top"] - s["top"]) - (n["y0"] - s["y0"])) > 1:
        P.append("S: her spark did not keep Fusion's 8 px over the mound as over the floor (her y on the floor %r, "
                 "on the top %r; Soma's %r, %r)" % (s["y0"], s["top"], n["y0"], n["top"]))
    elif not s["after"] or any(y != s["y0"] for y in s["after"]) or s["rise_max"] != 16 or any(s["rise_after"]):
        P.append("S: her spark did not come back down to Fusion's line past the mound (ys %r, risen %r of %r)"
                 % (s["after"], s["rise_after"], s["rise_max"]))
    return finish(check, out, res, P)


CHECKS = {"samus-spark-ride-mars-demo": samus_spark_ride, "samus-dryad-seed-mars-demo": samus_dryad_seed,"samus-chaos-arrival-mars-demo": samus_chaos_arrival, "samus-chaos-statues-mars-demo": samus_chaos_statues, "samus-pseudo-screw-mars-demo": samus_pseudo_screw, "samus-boat-mars-demo": samus_boat, "samus-spark-hold-mars-demo": samus_spark_hold,
          "samus-freeze-axe-mars-demo": samus_freeze_axe, "samus-julius-crouch-mars-demo": samus_julius_crouch, "samus-graham-mars-demo": samus_graham, "samus-corpses-mars-demo": samus_corpses,
          "samus-freeze-camera-mars-demo": samus_freeze_camera, "samus-gear-drop-mars-demo": samus_gear_drop,
          "samus-grand-cross-mars-demo": samus_grand_cross}
