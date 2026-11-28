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

samus-graham-core-mars-demo   Her missiles on Graham's last phase (lane GA, batch 14; the lead, 2026-11-26: "MIssiles
  don't seem to do damage to Graham phase 3"; weapons.c enemy_box). New as SAMUS (the demo's whole kit), 09-04, his
  scene; his first form's HP written to 1 and her beam until his second form stands; his two hands put down (state
  0xF0, HP 0, as goal-graham does), so that his core (the part with the hit handler, cvaos sub_080D5E44) is what is
  left; RIGHT for 34 frames (she stands under the core, x 109); then missiles fired straight up (UP and R held, B
  every 12 frames) for 240 frames, her energy and missiles kept up. Judged: the core's HP falls, by at least three of
  her missile hits on it (the hit pass's last hit a missile type, 10-14, against its defence); and his body (enemy
  0x6F with no hit handler, update vanilla 0x080D5DF4, which covers the core) keeps its HP, as Aria's own attacks
  leave it (it has no handler to take a hit).
Mutation: SAMUS_GRAHAM_CORE_MUTATE=shield (SM_MUT_SHOT_SHIELD): the body stops her missiles again; the core keeps its
  HP; fails.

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
samus-chaos-statues-mars-demo   Chaos's statues lock her abilities while they live (the lead, 2026-11-18: "Red statue:
  Samus can't charge her beam / Blue statue: Samus can't use Screw Attack or Space Jump / Yellow Statue: Samus can't
  use missiles"; 2026-11-26: "The Chaos phase 1 statues didn't properly take Samus's abilities like we discussed",
  "Remove the missile drain effect of the yellow statue. Just disable missile use while the statue lives";
  src/samus/samus.c statue_lock, life.c life_pull). New as SAMUS (the demo's whole kit), Aria's room request into
  11-20 (Chaos's first phase) at x 120, A tapped through his scene (300 frames), her energy kept up throughout. A statue
  is a slot 0x49-0x7F holding cvaos sub_080A2B90, its index +0x22 (0 red, 1 blue, 2 yellow); it lives while its HP is
  above 0; it casts while its +0x0B is 10, 30 or 20 for its index.
  A  B held for 620 frames; every frame which statues live and which cast, her three equipment words (gEquipment
     +0x0A-+0x0C in her swap buffer), her charge (gSamusData +0x0C) and her missile count (gEquipment +4). Judged:
     each colour cast on 10 frames or more (the yellow spell, which takes a point of the MP word a frame, ran); on
     every frame a colour lived and had lived the frame before its bits (red the Charge Beam, blue the Space Jump and
     Screw Attack, yellow the four missile bits) are off, cast or not; her charge stays 0 (the red statue lives).
  B  R held, B every 12 frames, 120 frames: no missile of hers is alive on any frame (her projectile types 10-14); and
     her missile count after B is the one before A (the yellow spell's drain falls in A or in B, by its timing).
  C  the red statue beaten: its HP written to 1 (the others' kept at 3000) and her beam tapped until it no longer lives
     (at most 1200 frames), then 40 frames: the Charge Beam bit as before the fight, the blue's and the yellow's bits
     still off; B held for 120 frames: her charge reaches 64.
samus-chaos-orbs-mars-demo   Chaos's small orbs (lane GA, batch 14; the lead, 2026-11-26: "Chaos mini-orbs were really
  hard to hit when shooting with a fully upgraded beam"; weapons.c high_live). The red statue's spell makes three shots
  (update cvaos sub_080A33B8, hit handler sub_080A3504, HP 0, +0x72 bit 2 clear: Aria lets the player reach them) in
  slots past 0x48. New as SAMUS (the demo's whole kit), 11-20, his scene; then 700 frames of L held and B every 8
  (her beam diagonally up), her energy kept up. Judged: the orbs were there (their slot-frames), and at least three
  of her hits (the hit pass's count, the last hit's slot, CTL+0x47) were on an orb.
Mutation: SAMUS_ORBS_MUTATE=hponly (SM_MUT_HIGH_HP_ONLY): past 0x48 the pass takes only entities with HP, as before;
  no hit on an orb; fails.
samus-chaos2-orbs-mars-demo   Chaos's small homing orbs in his second phase (lane GA, batch 14; the lead, 2026-11-26:
  "I was talking about the small blue homing orbs on Chaos phase 2"; weapons.c sw_hit_pass, the shot's box). The
  orbs (update cvaos sub_080A537C, HP 600, a hit handler) have a 6 x 6 box. New as SAMUS (the demo's whole kit),
  11-20, his scene, his first phase's own death sequence into 11-22 (as samus-chaos-arrival), 120 frames; her energy
  and missiles kept up and his core's and pods' HP (cvaos sub_080A6ED4, sub_080A4E80) kept at 3000, so that her hits
  on them do not pace his fight. Then three tries (up to six, a try without an orb in reach within 900 frames or
  without her missile not counted): an orb out and in reach (+0x72 bit 2 clear); she faces right and fires one
  missile level (R held, B); the orb is held, a frame at a time, 24 px ahead of the missile's box with its top row
  two rows above the bottom row of the missile's box (from the missile's own box, +0x16-+0x1C, and the orb's hitbox
  entry), so that the two boxes share two rows while the missile's centre stays above the orb's box. Judged: every
  try's missile hits that orb (the hit pass's count and last slot; measured 3 of 3).
  (Until 2026-11-27, R2 lane F: 1200 frames of her beam diagonally up at the homing orbs, at least 3 hits wanted. That
  hung on the frame: m1's own code with a delay loop of 50 or 800 iterations added to her update scored 0, of 150 or
  400 iterations 7 or 9; and stretches from several places let the point test hit 6 to 12 times. The held orb asks
  the same question of her hit pass, box against box, whatever the timing; docs/design/m5-samus-speed.md 11.6.)
Mutation: SAMUS_CHAOS2_MUTATE=point (SM_MUT_SHOT_POINT): a shot reaches only what its centre point lies in, as
  before; no try's missile hits its orb (measured 0 of 3); fails.
Mutations (SAMUS_STATUES_MUTATE): =none (SM_MUT_NO_STATUE_LOCK): nothing is locked; fails A, B and C. =casting
  (SM_MUT_LOCK_WHILE_CASTING): locked only while a statue casts, as before 2026-11-26; fails A and C. =drains
  (SM_MUT_YELLOW_DRAINS): the yellow spell takes her missiles, as before (10 to 0, measured); fails the count.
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
samus-door-boost-mars-demo   Her Speed Booster run and a stored shinespark through an area door (the lead, 2026-11-18:
  "Can you make it so Shinespark charge and speed booster persist when going through area transition doors?";
  src/samus/samus.c, the wait under Aria's hold in sm_update). The wooden door of 00-05, beside the transition room
  00-04, holds the hero while it opens (188 frames, no update of the hero) and closes (40 frames, no keys); going out
  of 00-05 the hold begins as the hero reaches it. Three sessions, New as SAMUS, her whole suit:
  in     00-04 at x 40, her run put in place (as samus-waterfall's B), RIGHT 330 frames into 00-05;
  out    00-05 at x 90, the same run LEFT, 110 frames into 00-04 (no longer: 00-04's left edge is the crossing);
  store  00-04 at x 200, a shinespark stored with 60 frames left, RIGHT 330 frames into 00-05.
  Judged: in and out, her run waited under the hold (the unit's count, EWRAM 0x0203D3FE, 30 frames or more), no skid
  (mf SPOSE_SKIDDING, 0x1F), and on the first ten frames in the next room after the holds she runs (pose 3) at the
  boost's cap (+-160) with the counter running; store, the stored spark is still there then (measured: 35 frames).
Mutations: SAMUS_DOORBOOST_MUTATE=ends (SM_MUT_BOOST_ENDS_IN_HOLD): her frames run with no keys under the hold, as
before: the run ends (in: standing at x 72; out: -90, the counter 0); in and out fail. =spark (SM_MUT_SPARK_RUNS, the
store counting down under any hold, as before section 16 of m7-sixth-report.md): 0 left; store fails.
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


WPN = 0x0203DD00                                    # weapons.c's block: +0x1C hits, +0x30 type, +0x3E defence


def samus_graham_core(check="samus-graham-core-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    import layout
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_GRAHAM_CORE_MUTATE", "")
    img = image("graham-core-demo", base, mut, {"shield": "SM_MUT_SHOT_SHIELD"})
    L = layout.load()
    f1, hand, core, body = (L.to_combined("aria", a) for a in (0x080D4C98, 0x080D5E6C, 0x080D5E44, 0x080D5DF4))
    res, P = {"mutation": mut or None, "base": base}, []
    t, p = castle(img, out, "S", P)

    def part(pred):
        s = slots(t, lambda a: t.read(a + 0x36, 8) == GRAHAM and pred(a))
        return P0 + s[0] * SLOT if s else None

    try:
        aria_room_request(t, 9, 4, 40, 120)
        p.run(40)
        t.keys("RIGHT")
        p.run(60)
        tap(t, "A", 700)
        for i in range(1500):                          # his first form: HP 1 and her beam
            t.write(0x0201327A, 16, 99)
            a1 = part(lambda a: t.read(a + 0x80, 32) & ~1 == f1 and hp(t, a) > 0)
            if a1 is None and part(lambda a: t.read(a + 0x80, 32) & ~1 == core):
                break
            if a1 is not None and hp(t, a1) > 1:
                t.write(a1 + 0x34, 16, 1)
            t.keys("B" if i % 8 < 2 else "A" if i % 8 == 4 else "none")
            t.run(1)
        for e in slots(t, lambda a: t.read(a + 0x36, 8) == GRAHAM and t.read(a + 0x80, 32) & ~1 == hand):
            for o, b, v in ((0x34, 16, 0), (0x0A, 8, 0xF0), (0x0B, 8, 0), (0x0C, 8, 0)):
                t.write(P0 + e * SLOT + o, b, v)
        for i in range(34):
            t.write(0x0201327A, 16, 99)
            t.keys("RIGHT")
            t.run(1)
        t.keys("none")
        t.run(10)
        ac, ab = part(lambda a: t.read(a + 0x80, 32) & ~1 == core), part(lambda a: t.read(a, 32) & ~1 == body)
        res["her"] = [W.a_x(t), room_y(t)]
        res["core_hp0"], res["body_hp0"] = (hp(t, ac) if ac else None), (hp(t, ab) if ab else None)
        cdef = t.read(ac + 0x3D, 8) if ac else None
        hits = {}
        for i in range(240):
            t.write(0x0201327A, 16, 99)
            t.write(0x0201327C, 16, 99)                # her missiles (Aria's MP word, life.c)
            t.keys("UP+R+B" if i % 12 < 2 else "UP+R")
            n = t.read(WPN + 0x1C, 32)
            t.run(1)
            if t.read(WPN + 0x1C, 32) != n:
                k = "%d/d%d" % (t.read(WPN + 0x30, 16), t.read(WPN + 0x3E, 8))
                hits[k] = hits.get(k, 0) + 1
        t.keys("none")
        res["hits"] = hits
        res["core_hp1"], res["body_hp1"] = (hp(t, ac) if ac else None), (hp(t, ab) if ab else None)
        res["core_missile_hits"] = sum(v for k, v in hits.items()
                                       if 10 <= int(k.split("/")[0]) <= 14 and int(k.split("/d")[1]) == cdef)
        t.shot(os.path.join(out, "core.png"))
    finally:
        t.close()
    if res.get("core_hp0") is None or res.get("body_hp0") is None:
        P.append("his second form's core or body was not found: %r" % res)
    else:
        if res["core_missile_hits"] < 3 or res["core_hp1"] >= res["core_hp0"]:
            P.append("her missiles fired up at Graham's core did not hurt it: %r" % res)
        if res["body_hp1"] != res["body_hp0"]:
            P.append("his body's HP changed under her missiles (Aria's own attacks leave it): %r" % res)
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


SB_MISSILES = 0x02035800 + (0x03001314 - 0x03000000)  # gEquipment.currentMissiles (+4), her swap buffer
SB_PROJ = 0x02035800 + 0x960                         # her projectiles (weapons.c SAMUS_BUF + 0x960), 16 of 0x20


def samus_chaos_statues(check="samus-chaos-statues-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    import layout
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_STATUES_MUTATE", "")
    img = image("statues-demo", base, mut, {"none": "SM_MUT_NO_STATUE_LOCK", "casting": "SM_MUT_LOCK_WHILE_CASTING",
                                            "drains": "SM_MUT_YELLOW_DRAINS"})
    upd = layout.load().to_combined("aria", 0x080A2B90) | 1          # cvaos sub_080A2B90, the statue
    res, P = {"mutation": mut or None, "base": base}, []
    t, p = castle(img, out, "S", P)
    rows = []

    def statues():
        """{index: slot address} of the statues in their slots."""
        out_ = {}
        for e in range(0x49, 0x80):
            a = P0 + e * SLOT
            if t.read(a, 32) == upd and t.read(a + 0x22, 8) < 3:
                out_[t.read(a + 0x22, 8)] = a
        return out_

    def words():
        return [t.read(SB_WORDS + w, 8) for w in range(3)]

    try:
        words0 = words()                               # her kit before his room (his statues live from his scene on)
        aria_room_request(t, 11, 20, 120, 120)
        p.run(40)
        for i in range(300):                           # Chaos's scene
            t.keys("A" if i % 8 < 2 else "none")
            p.run(1)
        miss0 = t.read(SB_MISSILES, 16)
        # ---- A: B held (her charge), every frame which statues live and cast, her words, charge and missiles
        t.keys("B")
        for f in range(620):
            if f % 40 == 0:
                t.write(0x0201327A, 16, 99)            # her energy kept up
            p.run(1)
            alive = casting = 0
            for k, a in statues().items():
                if hp(t, a) > 0:
                    alive |= 1 << k
                if t.read(a + 0x0B, 8) == STATUE_STATE[k]:
                    casting |= 1 << k
            rows.append((alive, casting, words(), t.read(SB_CHARGE, 8), t.read(SB_MISSILES, 16)))
            if f in (200, 260):
                t.shot(os.path.join(out, "f%03d.png" % f))
        t.keys("none")
        p.run(4)
        res["A"] = {"missiles_before": miss0, "missiles_after": t.read(SB_MISSILES, 16)}
        # ---- B: missiles asked for
        fired, mb0 = 0, t.read(SB_MISSILES, 16)
        for f in range(120):
            if f % 40 == 0:
                t.write(0x0201327A, 16, 99)
            t.keys("R+B" if f % 12 < 2 else "R")
            p.run(1)
            fired += sum(1 for k in range(16) if t.read(SB_PROJ + k * 0x20, 8) & 1
                         and 10 <= t.read(SB_PROJ + k * 0x20 + 0x0F, 8) <= 14)
        t.keys("none")
        p.run(4)
        res["B"] = {"missile_frames": fired, "missiles_before": mb0, "missiles_after": t.read(SB_MISSILES, 16)}
        # ---- C: the red statue beaten (the others kept at their HP), then her words and her charge
        st = statues()
        res["C"] = {"red_found": 0 in st}
        if 0 in st:
            t.write(st[0] + 0x34, 16, 1)
            gone_at = None
            for f in range(1200):
                if f % 40 == 0:
                    t.write(0x0201327A, 16, 99)
                for k, a in statues().items():
                    if k and hp(t, a) > 0:
                        t.write(a + 0x34, 16, 3000)
                t.keys("B" if f % 8 < 2 else "none")
                p.run(1)
                s0 = statues().get(0)
                if s0 is None or hp(t, s0) <= 0:
                    gone_at = f
                    break
            t.keys("none")
            p.run(40)
            alive = sum(1 << k for k, a in statues().items() if hp(t, a) > 0)
            wc = words()
            t.keys("B")
            ch = 0
            for f in range(120):
                p.run(1)
                ch = max(ch, t.read(SB_CHARGE, 8))
            t.keys("none")
            res["C"].update({"gone_at": gone_at, "alive": alive, "words": wc, "charge_max": ch})
            t.shot(os.path.join(out, "C.png"))
    finally:
        t.close()
    res["words0"] = words0
    cast = {k: [i for i, r in enumerate(rows) if (r[1] >> k) & 1] for k in range(3)}
    res["cast_frames"] = {k: (len(v), v[:1] + v[-1:]) for k, v in cast.items()}
    res["alive_frames"] = {k: sum(1 for r in rows if (r[0] >> k) & 1) for k in range(3)}
    wrong = []
    for i in range(1, len(rows)):
        for k, (w, bits) in LOCK_BITS.items():
            if (rows[i][0] >> k) & 1 and (rows[i - 1][0] >> k) & 1 and rows[i][2][w] & bits & words0[w]:
                wrong.append((i, k, "on while its statue lives", rows[i][2], "casting" if (rows[i][1] >> k) & 1
                              else "not casting"))
    res["wrong"] = wrong[:12]
    res["charge_max_A"] = max(r[3] for r in rows) if rows else None
    for k, name in ((0, "red"), (1, "blue"), (2, "yellow")):
        if len(cast[k]) < 10:
            P.append("A: the %s statue (index %d) did not cast: %r" % (name, k, res["cast_frames"]))
        if res["alive_frames"][k] < len(rows) - 2:
            P.append("A: the %s statue did not live through the phase: %r" % (name, res["alive_frames"]))
    if wrong:
        P.append("A: her abilities were on while their statues lived: %r" % wrong[:6])
    if res["charge_max_A"] != 0:
        P.append("A: her charge reached %r while the red statue lived" % res["charge_max_A"])
    if res["B"]["missiles_after"] != res["A"]["missiles_before"]:
        P.append("A, B: her missiles went from %d to %d while the yellow statue lived (it cast on %d frames of A)"
                 % (res["A"]["missiles_before"], res["B"]["missiles_after"], len(cast[2])))
    if res["B"]["missile_frames"]:
        P.append("B: she fired missiles while the yellow statue lived: %r" % res["B"])
    c = res["C"]
    if not c.get("red_found") or c.get("gone_at") is None:
        P.append("C: the red statue was not beaten: %r" % c)
    else:
        w = c["words"]
        if c["alive"] != 6:
            P.append("C: not the blue and the yellow statue alone alive after the red one fell: %r" % c)
        if (w[0] & 1) != (words0[0] & 1):
            P.append("C: her Charge Beam was not given back when the red statue fell: %r (before %r)" % (w, words0))
        if w[2] & 0x0C & words0[2] or w[1] & 0x0F & words0[1]:
            P.append("C: the blue's or the yellow's abilities came back with the red's: %r" % w)
        if c["charge_max"] < 64:
            P.append("C: her charge after the red statue fell: %r (64 a full charge)" % c["charge_max"])
    return finish(check, out, res, P)


def samus_chaos_orbs(check="samus-chaos-orbs-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    import layout
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_ORBS_MUTATE", "")
    img = image("orbs-demo", base, mut, {"hponly": "SM_MUT_HIGH_HP_ONLY"})
    orb = layout.load().to_combined("aria", 0x080A33B8) | 1             # cvaos sub_080A33B8, the red spell's shots
    res, P = {"mutation": mut or None, "base": base, "orb_slot_frames": 0, "hits": 0, "orb_hits": 0}, []
    t, p = castle(img, out, "S", P)
    try:
        aria_room_request(t, 11, 20, 120, 120)
        p.run(40)
        for i in range(300):                           # Chaos's scene
            t.keys("A" if i % 8 < 2 else "none")
            p.run(1)
        for f in range(700):
            if f % 40 == 0:
                t.write(0x0201327A, 16, 99)
            t.keys("L+B" if f % 8 < 2 else "L")
            n = t.read(WPN + 0x1C, 32)
            p.run(1)
            d = t.read(WPN + 0x1C, 32) - n
            if d:
                res["hits"] += d
                if t.read(P0 + t.read(0x0203B000 + 0x47, 8) * SLOT, 32) == orb:
                    res["orb_hits"] += d
            res["orb_slot_frames"] += sum(1 for e in range(0x49, 0xD0) if t.read(P0 + e * SLOT, 32) == orb)
            if f == 350:
                t.shot(os.path.join(out, "f350.png"))
        t.keys("none")
    finally:
        t.close()
    if res["orb_slot_frames"] < 100:
        P.append("the red statue's small orbs were not there: %r" % res)
    elif res["orb_hits"] < 3:
        P.append("her beam hit the small orbs %d times: %r" % (res["orb_hits"], res))
    return finish(check, out, res, P)


CHAOS = P0 + 0x1B * SLOT                            # Chaos's first phase (EnemyChaosUpdate)


def samus_chaos2_orbs(check="samus-chaos2-orbs-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    import layout
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_CHAOS2_MUTATE", "")
    img = image("chaos2-demo", base, mut, {"point": "SM_MUT_SHOT_POINT"})
    L = layout.load()
    orb = L.to_combined("aria", 0x080A537C) | 1                       # cvaos sub_080A537C, the small homing orbs
    keep = {L.to_combined("aria", a) | 1 for a in (0x080A6ED4, 0x080A4E80)}   # his second phase's core and pods
    res, P = {"mutation": mut or None, "base": base, "trials": []}, []
    t, p = castle(img, out, "S", P)

    def slots():
        d = t.mem(P0, 0xD0 * SLOT)
        return [(e, int.from_bytes(d[e * SLOT:e * SLOT + 4], "little"), d[e * SLOT + 0x72],
                 int.from_bytes(d[e * SLOT + 0x34:e * SLOT + 0x36], "little", signed=True)) for e in range(0x1B, 0xD0)]

    def tend(sl):
        """Her energy up (a death would restore her to the station), his core's and pods' HP at 3000."""
        t.write(0x0201327A, 16, 99)
        t.write(0x0201327C, 16, 99)                    # her missiles (Aria's MP word, life.c)
        for e, u, g, h in sl:
            if u in keep and h > 0:
                t.write(P0 + e * SLOT + 0x34, 16, 3000)

    def trial():
        for i in range(900):                           # an orb out of the core and in reach (+0x72 bit 2 clear)
            sl = slots()
            if i % 8 == 0:
                tend(sl)
            cand = [e for e, u, g, h in sl if e >= 0x49 and u == orb and not g & 4 and h > 0]
            if cand:
                break
            p.run(1)
        else:
            return {"orb": None}
        e = cand[0]
        a = P0 + e * SLOT
        hb = t.mem(HITBOX_TABLE + 8 * t.read(a + 0x73, 8) + 4, 4)
        b0, b1, w, h = (hb[0] ^ 0x80) - 0x80, (hb[1] ^ 0x80) - 0x80, hb[2], hb[3]
        flip = t.read(a + 0x58, 8)
        t.keys("RIGHT")                                # face right, missiles armed (R), one missile fired level
        p.run(1)
        t.keys("R")
        p.run(6)
        t.keys("R+B")
        p.run(2)
        t.keys("R")
        k = None
        for _ in range(20):
            d = t.mem(SB_PROJ, 0x200)
            ks = [i for i in range(16) if d[i * 0x20] & 1 and 10 <= d[i * 0x20 + 0x0F] <= 14]
            if ks:
                k = ks[0]
                break
            p.run(1)
        if k is None:
            t.keys("none")
            return {"orb": e, "missile": None}
        q = d[k * 0x20:(k + 1) * 0x20]

        def s16(o):
            v = q[o] | q[o + 1] << 8
            return v - 0x10000 if v & 0x8000 else v
        px, py = (q[0x0A] | q[0x0B] << 8) // 4 - 64, (q[0x08] | q[0x09] << 8) // 4
        top, bottom, left, right = s16(0x16) // 4, s16(0x18) // 4, s16(0x1A) // 4, s16(0x1C) // 4
        # the orb's box: its top row 2 px above the missile box's bottom row, so the two boxes share two rows
        # whatever the missile's own height, and the missile's centre stays above the orb's box; 24 px ahead of it
        y0, x0 = py + bottom - 1, px + right + 24
        r = {"orb": e, "missile": k, "box": [left, top, right, bottom], "orb_box": [b0, b1, w, h],
             "centre_clear": y0 > py, "hit": False}
        ex = (x0 + w - 1 + b0) if flip & 0x40 else (x0 - b0)
        ey = (y0 + h - 1 + b1) if flip & 0x80 else (y0 - b1)
        for f in range(40):                            # the orb held there, a frame at a time, until the missile ends
            cx, cy = t.read(CAM_X, 16), t.read(CAM_Y, 16)
            t.write(a + 0x40, 32, ((ex - cx) << 16) & 0xFFFFFFFF)
            t.write(a + 0x44, 32, ((ey - cy) << 16) & 0xFFFFFFFF)
            t.write(0x0201327A, 16, 99)
            n = t.read(WPN + 0x1C, 32)
            p.run(1)
            if t.read(WPN + 0x1C, 32) != n and t.read(0x0203B000 + 0x47, 8) == e:
                r["hit"] = True
                break
            if not t.read(SB_PROJ + k * 0x20, 8) & 1:
                break
        r["frames"] = f + 1
        t.keys("none")
        p.run(20)
        return r

    try:
        aria_room_request(t, 11, 20, 120, 120)
        p.run(40)
        for i in range(300):                           # his scene
            t.keys("A" if i % 8 < 2 else "none")
            p.run(1)
        t.keys("none")
        t.write(CHAOS + 0x0B, 8, 0)
        t.write(CHAOS + 0x0A, 8, 3)                    # his own death sequence: it takes the hero into 11-22
        for i in range(900):
            if i % 40 == 0:
                t.write(0x0201327A, 16, 99)
            p.run(1)
            if list(W.a_room(t)) == [11, 22]:
                break
        res["room"] = list(W.a_room(t))
        p.run(120)
        for _ in range(2 * ORB_TRIALS):               # a try without an orb in reach or a missile is not counted
            res["trials"].append(trial())
            if len(res["trials"]) == 1:
                t.shot(os.path.join(out, "trial1.png"))
            if sum(1 for r in res["trials"] if r.get("missile") is not None and r.get("centre_clear")) >= ORB_TRIALS:
                break
    finally:
        t.close()
    tr = res["trials"]
    res["hits"] = sum(1 for r in tr if r.get("hit"))
    res["tried"] = sum(1 for r in tr if r.get("missile") is not None and r.get("centre_clear"))
    if res["room"] != [11, 22] or res["tried"] < ORB_TRIALS:
        P.append("his second phase's small orbs or her missiles were not there to try: %r" % res)
    elif res["hits"] < ORB_TRIALS:
        P.append("her missile's box met an orb's box in %d of %d tries (all wanted): %r" % (res["hits"], ORB_TRIALS,
                                                                                         res))
    return finish(check, out, res, P)


HITBOX_TABLE = 0x03001A58                             # cvaos: Aria's hitbox table, 8 B an entry, +4 the hurt box
ORB_TRIALS = 3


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
SD = SB + 0x03001244                  # gSamusData: +1 pose, +6 speedboosting counter, +0x1A x velocity
STORE = SB + 0x030012DC               # gSamusAnimationInfo.shinesparkTimer: the stored shinespark
HOLD_WAITS = 0x0203D3FE               # samus.c: frames her run waited under Aria's hold
EVENTS = 0x0200042C                   # Aria's events word (bits 0x101 while the wooden door holds the hero)


def door_session(img, out, tag, P, mode):
    """00-05's wooden door (the area door beside the transition room 00-04). in: put in 00-04 at x 40, RIGHT; once
    Fusion has her running, her Speed Booster run put in place (run counter 160, speed 0xA0, as samus-waterfall's B);
    RIGHT held 330 frames, into 00-05 (the door holds her while it opens, 188 frames, and while it closes, 40). out: put
    in 00-05 at x 90 on the mound by the door, the same run LEFT, 110 frames, into 00-04 (the hold begins as she reaches
    the door; not longer: 00-04's left edge is the crossing to the station, and the castle's RAM is not hers there). store: put in 00-04 at x 200, a shinespark stored with 60 frames left, RIGHT held 330 frames, into
    00-05. Every frame: room, x, pose, speed, the boost counter, the store, Aria's events bits and hold."""
    t, p = castle(img, out, tag, P)
    rows = []
    way = "LEFT" if mode == "out" else "RIGHT"
    try:
        aria_room_request(t, 0, 5 if mode == "out" else 4, *((90, 360) if mode == "out" else
                                                                   (200, 64) if mode == "store" else (40, 64)))
        p.run(60)
        t.write(SB + 0x0300131C, 8, 0x7F)
        w0 = t.read(HOLD_WAITS, 16)
        if mode == "store":
            t.write(STORE, 8, 60)
        else:
            t.keys(way)
            p.run(4)
            for _ in range(20):
                if t.read(SD + 1, 8) == 3:                 # mf SPOSE_RUNNING
                    break
                p.run(1)
            p.run(2)
            t.write(SD + 0x0F, 8, 160)
            t.write(SD + 0x1A, 16, 0xA0 if way == "RIGHT" else 0x10000 - 0xA0)
        t.keys(way)
        for f in range(110 if mode == "out" else 330):
            p.run(1)
            rows.append((list(W.a_room(t)), W.a_x(t), t.read(SD + 1, 8), AP.AC.sx(t.read(SD + 0x1A, 16)),
                         t.read(SD + 6, 8), t.read(STORE, 8), t.read(EVENTS, 32) & 0x101, t.read(0x0200001B, 8) & 0xFC))
        waits = (t.read(HOLD_WAITS, 16) - w0) & 0xFFFF
    finally:
        t.close()
    dest = [0, 4] if mode == "out" else [0, 5]
    there = [i for i, r in enumerate(rows) if r[0] == dest]
    held = [i for i in there if rows[i][6] or rows[i][7]]
    free = [i for i in there if i > (held[-1] if held else -1)]    # in the room, Aria's holds over
    after = [rows[i] for i in free[:10]]
    return {"waits": waits, "arrived": bool(there), "held_frames": len(held), "after": after,
            "skids": sum(1 for r in rows if r[2] == 0x1F),             # mf SPOSE_SKIDDING
            "store_left": after[0][5] if after else None, "rows": rows}


def samus_door_boost(check="samus-door-boost-mars-demo", base="mars-demo"):
    """Her Speed Booster run and a stored shinespark through an area door (the lead, 2026-11-18)."""
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_DOORBOOST_MUTATE", "")
    img = image("doorboost-demo", base, mut, {"ends": "SM_MUT_BOOST_ENDS_IN_HOLD", "spark": "SM_MUT_SPARK_RUNS"})
    res, P = {"mutation": mut or None, "base": base}, []
    for mode in ("in", "out"):
        r = res[mode] = door_session(img, out, mode, P, mode)
        sign = 1 if mode == "in" else -1
        ok = (r["arrived"] and r["after"] and r["skids"] == 0
              and all(a[2] == 3 and a[3] == sign * 160 and a[4] for a in r["after"]))
        ok = ok and r["waits"] >= 30 and (mode == "out" or r["held_frames"] >= 30)
        if not ok:
            P.append("%s: her Speed Booster run did not go on through the door (waits %r, held %r, skids %r, first "
                     "frames after the hold %r)" % (mode, r["waits"], r["held_frames"], r["skids"], r["after"][:3]))
    r = res["store"] = door_session(img, out, "store", P, "store")
    if not (r["arrived"] and r["held_frames"] >= 30 and (r["store_left"] or 0) > 0):
        P.append("store: her stored shinespark (60 frames at the start) did not last through the door (left %r, held "
                 "%r)" % (r["store_left"], r["held_frames"]))
    for k in ("in", "out", "store"):
        res[k].pop("rows")
    return finish(check, out, res, P)


CHECKS = {"samus-door-boost-mars-demo": samus_door_boost, "samus-dryad-seed-mars-demo": samus_dryad_seed, "samus-chaos-arrival-mars-demo": samus_chaos_arrival, "samus-chaos-statues-mars-demo": samus_chaos_statues, "samus-chaos-orbs-mars-demo": samus_chaos_orbs, "samus-chaos2-orbs-mars-demo": samus_chaos2_orbs, "samus-pseudo-screw-mars-demo": samus_pseudo_screw, "samus-boat-mars-demo": samus_boat, "samus-spark-hold-mars-demo": samus_spark_hold,
          "samus-freeze-axe-mars-demo": samus_freeze_axe, "samus-julius-crouch-mars-demo": samus_julius_crouch, "samus-graham-mars-demo": samus_graham, "samus-graham-core-mars-demo": samus_graham_core, "samus-corpses-mars-demo": samus_corpses,
          "samus-freeze-camera-mars-demo": samus_freeze_camera, "samus-gear-drop-mars-demo": samus_gear_drop,
          "samus-grand-cross-mars-demo": samus_grand_cross}
