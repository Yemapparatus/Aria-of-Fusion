"""The Charge Core-X and Zazabi with Soma in the Soma mode (docs/design/m8-soma-bosses.md 5; src/soma/boss.c boss_k and
boss_attack, called from soma.c swing_hit and combat.c spear_hits).

Both checks build the Soma mode's image (make samus-mode: bare MARS base, both hero units, the mode's starts, links and
pickups) and run one tracer session from a blank chip: New as SOMA, the castle's start, Mina's question, Yes, the
release in the docking bay (0/0). The boss's room is then loaded by a poke through one of its doors (gCurrentArea,
gLastDoorUsed, gSubGameMode1 = loading a room, as a door does): the route there is not his yet.

soma-boss-charge   Sector 1 room 40, through its door 82 (the right side).
  ball      He walks LEFT to the Chozo statue (x 500) and swings at it: its fake ball (1 HP) breaks and the statue
            becomes the Charge Beam Core-X (sprite 0x56) within 300 frames.
  eye       Its eye (secondary 0x29, 33 HP, weak to missiles only) is fought (3,000 frames at most) with his red soul (the Winged Skeleton's
            spear) on the room's flat floor: range_bot throws while the open eye is 100-360 sub-pixels ahead and
            walks on under the core when it comes nearer (round 5: every choice from where he and the eye are, not
            kite's cadence, which hung on frame timing), his MP refilled when it runs out and his HP set to 9999 (a
            level-1 Soma's survival there is the lead's balance, m8-soma-mode.md 49). The eye
            dies with him alive; every spear that landed took what Samus's normal missile takes, numbers.h
            SOMA_RED_MISSILE (10), from the boss's sprite as from any other (lane E's E10, m8-soma-engine-r3.md 4: a new
            Soma's spear is one missile; before it, Aria's 19 / BOSS_DMG_OUT_K 2) (his souls' Fusion damage counted by
            combat.c, and boss.c's count of boss hits, agree). The eye's health is first set to what three spears
            take (30;
            28 for E7's 19 / K 2, 33 for lane B's K 4 and the soul's multiplier as its worth); three landed.
  absorb    The Core-X goes to its target and waits (pose 0x5E). From the platform under it he jumps: it is absorbed
            (pose 0x5F), Samus's Charge Beam bit is set (gEquipment +0xA bit 0, what the spot gives today), and after
            MARS's message (A pressed) RIGHT moves him again.
  Mutation: SOMA_BOSS_MUTATE=red (SOMA_MUT_RED_OLD: the red souls' rule before E10, Aria's 19 / K 2) fails eye: the
            spears take 9 and 10 by turns (28 in three) and the eye outlives the fight's frames. SOMA_BOSS_MUTATE=k
            (SOMA_MUT_BOSS_K: bosses on the common scale, K 10) still fails eye, but only by boss.c's count of boss
            hits (0): since E10 a red soul takes the missile's figure from bosses and others alike (under k the three
            spears still took 30 in the same 1,178 frames), and K matters only to his swings and blue souls against
            bosses.

soma-boss-zazabi   Sector 2 room 18, through its door 40 (the left side). Malphas's double jump is given by a poke of
his ability flags (the placement gives it at the Quarantine Bay; lane P), and his HP is set to 9999 (the fight measures
his damage, not his survival: m8-soma-bosses.md 5.2).
  wall      From the door, RIGHT and a double jump: over the corridor's 4-block wall (64 px; one jump of his reaches
            52) and down into the arena (y 1343).
  fight     Zazabi (sprite 0x4B, 100 HP) forms. While it falls with its mouth to be hit (pose 0x1B or 0x1C, work3 0,
            mf ZazabiEnableProjectilesToPassThrough's window) he gets under it and swings as the open mouth comes
            down; otherwise he keeps 3 blocks away. Since m8 59 Zazabi grabs him as it grabs Samus: while held he is
            given Buer and presses R (only Buer frees him), and Buer is taken away when he is spat out. Zazabi dies
            within 9,000 frames, every one of its health steps was 10 (ZAZABI_DAMAGE_RECEIVED), and boss.c counted ten
            hits.
  core      Its Core-X (sprite 0x44, the High Jump core) comes in its shell (secondary 0x5E, 40 HP, weak to missiles):
            his spears break it (each that lands takes Samus's missile's 10, m8-soma-engine-r3.md 4), MP
            refilled when it runs out.
  absorb    The core waits at its target; from under it one jump of his absorbs it (pose 0x5F), Samus's High Jump bit
            is set (gEquipment +0xC bit 0), and after MARS's message RIGHT moves him again.
  Mutation: SOMA_BOSS_MUTATE=zazabi (SOMA_MUT_ZAZABI: his attacks pass through Zazabi as before the repair) fails
            fight.
Round 3 (m8-soma-bosses.md 8): the bosses after Zazabi, in the playtest image (Soma's pickups too, so that the
absorbed Core-X gives the spot's thing; the seed's thing is read from lane P's tables and must be exactly what his
record gains). HP 9999 once each fight starts; Malphas's double jump poked (the Quarantine Bay's). The bot (spear_bot)
throws his red soul when a spear thrown now would meet the target on its course.

soma-boss-serris   Sector 4 room 42 through door 26. On the third platform Serris comes; the bot from the platform;
            Serris dies; every health step but the last 4 or more (the boss scale: Fusion's stun timer 17) and each
            followed by its immune bit (its speed-boosting phase, as after Samus's missile); it hurt him; the Speed
            Booster Core-X's shell (50) broken by spears; a jump from the platform's end absorbs the core: Black
            Panther in his record, the box, MARS bit 6; he moves after.
            Mutation SOMA_BOSS_MUTATE=r3 (SOMA_MUT_BOSS_R3: Serris off boss.c's list): steps of 1-2, no reaction
            (lane B's measurement, before lane E's E10). Since E10 (merged in round 3's integration) a red soul takes
            Samus's missile's 10 from any sprite, so the mutation's steps are 10 and Serris reacts; it fails by
            boss.c's count of boss hits (0), which the fight now also wants to cover every step.
soma-boss-megax    Sector 6 room 13 through door 25, the Broadsword (heavy: a charged beam to Fusion) equipped in the
            castle before the trip. Over the platforms the Varia Core-X comes; facing Mega-X he keeps swinging; Mega-X
            dies, steps 4 or more, each followed by its immune bit; the shell (180) broken by spears; onto the middle
            block by the double jump, a jump under the core absorbs it: Galamoth, MARS bit 9; he moves after.
            Mutation SOMA_BOSS_MUTATE=k: 3 a swing, no reaction, Mega-X outlives 9,000 frames.
soma-boss-wide     Sector 3 room 25 through door 50. Down to the scientist; his swings make it the Wide Core-X; the
            eye (150) killed by spears, steps 4 or more; the core absorbed by a double jump from the floor: Hrunting
            and (since 2026-11-19, m8-soma-mode.md 62) Mandragora, MARS bit 0xC; he moves after. The boiler's control
            pad lies under the core's target (mf misc_pad.c): once the core is gone and the meltdown can be stopped, a
            hero who lands and stands still on it is taken by it (Fusion's pose 0x36) as Samus is, and the cooling
            unit's message follows. Lane PB, batch 14: his grab 12 px lower absorbs the core a frame earlier and 6.5 px
            lower in the jump (frame 18 at y 1146, before frame 19 at 1120), so he lands 2 frames sooner and the pad
            takes him on frame 29 after the box, before the check's RIGHT on frame 30 (before batch 14: frame 31, so
            RIGHT came first and a moving hero is not taken). So the check waits 60 frames with no key; if the pad
            takes him, A every 40 frames closes its message, and then he moves.
            Mutation
            SOMA_BOSS_MUTATE=k: steps of 1-2 (lane B, before E10); since E10
            the spears take 10 on either scale and the mutation fails by boss.c's count of boss hits (0).
Round 4 (m8-soma-bosses.md 9), the same image and set-up, the Broadsword equipped in the castle:
soma-boss-yakuza   Main Deck room 86 through door 3, down to the arena's floor; Yakuza comes. Phase 1 (health set to
            500 + two of his hits - 1 at its first open mouth): under the open mouth a jump, the double jump and a heavy
            swing; every hit 4 or more, the stun timer 16 or 15 the frame after (STUN17; Samus's missile's 16,
            measured), its eye opened (mf YakuzaPartEyeIdle), boss.c counting them; it hurt him; its legs fall.
            Phase 2 (health set to two hits): swings timed to its fall (9.10); it dies. The Space Jump Core-X's shell
            (set to 30) broken by spears; a double jump from under the core absorbs it: Hippogryph, the box, MARS bit
            14; he moves after.
soma-boss-nettori  Sector 2 room 22 through door 51, put on the pillar before Nettori (the hall's Samus Eater pits hold
            him: m8-soma-bosses.md 9.4). Health set to three of his hits: heavy swings, each 4 or more with the timer
            16 or 15 after, boss.c counting them; it hurt him; it dies. The Plasma Core-X's eye (set to 50) killed by
            spears; under the core, a double jump: Joyeuse, the box, MARS bit 15; he moves after.
            Mutation SOMA_BOSS_MUTATE=r4 (SOMA_MUT_BOSS_R4: both off boss.c's list): 3 a hit, timer 8 or 7, no eye.
soma-boss-yakuza, step grab (9.10; the lead: "Hold, wiggle free"), before phase 1: under Yakuza with jumps until its
            legs grab him; Fusion's pose GRABBED_BY_YAKUZA kept, his place under Yakuza's each frame, lifted; LEFT and
            RIGHT pressed in turn every 4 frames free him in 50-70 frames (Samus: 61, measured) with 45 or more
            frames of invincibility, Yakuza letting go. Grabbed again and left alone: lifted, held high, slammed
            (300 frames or more; Samus 336), the slam a hurt of 30 HP or more at the floor; soma.c struct Yg reads two
            grabs, one wiggle, one slam. Mutation grab (SOMA_MUT_YAKUZA_GRAB_DROP: the request dropped, as before).
soma-boss-charge, step xspawn (9.3): once the Core-X forms, his Knife at its shell (which it cannot hurt) sends out an
            X parasite where the shell is, as each shot of Samus's beam does (measured). Mutation corex
            (SOMA_MUT_CORE_X_NO_X).
soma-boss-megax, step place (9.2; since round 6's playtest batch, m8-soma-pickups.md 45, the lead: "Yes, charged
            swing only"): tools/soma_logic.py finds the charged swing before Mega-X (through the rooms from his start)
            and only at the Charge Core-X's spot, whose seed row gives it; nothing is taken here (its taking:
            soma-charge-pickup). Mutation place (an image from a seed with every charged swing the logic gathers
            before Mega-X traded for Vjaya). (Until then the step took a heavy weapon.) Its fight also wants no hit made by the any-weapon rule (m8-soma-mode.md 58): the heavy weapon's
            own rule makes them. Mutation heavy (SOMA_MUT_HEAVY_BEAM: a heavy weapon is a plain beam) fails it, and
            yakuza and nettori.
Since 2026-11-21 (lane C, m13-charged-swing.md 12; the lead: "Only the charged shot should act as charge damage for
            charge weak enemies", "Yes, charged swing only") the charge-weak bosses (Mega-X, Yakuza, Nettori,
            Nightmare's generator and eye, Ridley, B.O.X. 2) take only his charged swing: their fights run inside
            _charged.py's charged filter (B held, a full charge let go where the bot swings; the item given), Yakuza's
            phase-1 health in charged hits; mutation heavy is SOMA_CHG_MUT_PLAIN (the charged swing a plain beam).
Round 5 (m8-soma-bosses.md 10), the same image and set-up, the Broadsword equipped in the castle:
soma-boss-nightmare  Sector 5 room 20 through door 58; RIGHT: Nightmare rises and opens its generator (set to 480 + one
            hit - 1: his first hit turns its gravity on, Nightmare's pose 0x3B; then to two hits), the eye (three
            hits); every hit 4 or more with the stun timer 16 or 15 after, boss.c counting; it hurt him; the Gravity
            Suit Core-X's shell to spears, the core absorbed: Skula, MARS bit 0x10.
soma-boss-ridley   Sector 1 room 27 through door 58, LEFT to the floor: the frozen body becomes Ridley (health set to
            two hits); the Screw Attack Core-X: the Giant Ghost, MARS bit 0x14.
soma-boss-box2     Sector 6 room 16 through door 31: B.O.X. 2's centre (three hits); its brain's Wave Beam Core-X, the
            eye to spears: the Copper Plate, MARS bit 0x13.
soma-boss-omega    Main Deck room 63 through door 145, the event set to 0x68 first (the room sets 0x69): to the husk and
            back, the Omega comes; immune: his swings refused, its health kept; swipe: his HP and Fusion's energy 1, he
            kneels in Fusion's pose 0x3F, the SA-X comes and dies (0x6A), its X frees him; absorb: a double jump, 0x6B,
            his HP and MP to his maxima, the Omega no longer immune; fight: three hits, 0x6C. soma-boss-omega-vanilla:
            the same on the vanilla base (no pickups: the Samus playtest pickups are MARS's).
            Mutations r5 (SOMA_MUT_BOSS_R5: the four off boss.c's list), omega (SOMA_MUT_OMEGA_SWIPE), early
            (SOMA_MUT_OMEGA_EARLY).
soma-boss-nightmare-gravity  (10.10, the lead: "Slow soma, but not make thrown souls fall") Nightmare's room, his
            double jump off: off, while Nightmare rises, his walk (6 sub-pixels a frame) and one jump; on, the
            generator's health set under 4/5 so that it starts its gravity itself (gSamusPhysics.slowed 0x80): his
            walk half (3), his vertical move at most 6 a frame, his jump 0.6 to 0.9 of off's; throw: a red soul thrown
            (MP spent) and no Fusion projectile out, so nothing of his is a missile the gravity makes fall; end: the
            generator's health set to 0 in its spinning pose (0x1A), it dies, Fusion clears the flag, his walk 6
            again. Mutation gravity (SOMA_MUT_NM_GRAVITY_NONE: the flag moves nothing of his) fails on.
The third playtest batch (m8-soma-bosses.md 13), steps added to soma-boss-omega (and -vanilla):
  on MARS he walks into room 63 from room 4 by its door 4 with the music sub-event at 0x9B, so that Fusion's own door
            transition starts the countdown (MARS open-escape.s); slot 7's tiles and row 15 are kept as Fusion put
            them at the room's load (its escape sheet: the timer, the gunship's beam).
  throw     after the first swipe: his air knockback given her throw's speeds (boss.c struct Fin: one throw, Fusion's
            sideways speed negative), his own hurt picture in the air (KK 2 or 3), then (the lead: "Kneel at once")
            his crouch on the landing frame with no landing picture and Fusion's pose 0x3F the frame after, within 45
            frames of the swipe; his place unchanged while the Omega waits for the SA-X (its push moved him nothing:
            at the wall, as Samus). Mutations throw (SOMA_MUT_OMEGA_THROW_OLD: his own knockback, the slide) and land
            (SOMA_MUT_OMEGA_LAND_PICTURE: 3417783's landing picture before the kneel).
  slash     after the fight, every swipe after the X took exactly 100 of his HP. Mutation slash
            (SOMA_MUT_OMEGA_SLASH_OLD: 45 each, the drain rule).
  escape    at each of his hits and every 60 frames of the fight, slot 7 and row 15 as Fusion put them, his element
            effects dropped (no free slot); on MARS the countdown running and drawn. Mutation escape
            (SOMA_MUT_ESCAPE_SLOT_FREE: slot 7 free during an escape, as before).
  ship      after 0x6C: the gunship comes, he walks under it, its beam drawn from slot 7 (OAM tiles outside row 15),
            slot 7 as Fusion put it on those frames, and Fusion's ending begins (game mode 9). Mutation escape.
The final playtest batch (m8-soma-bosses.md 14), a step added to soma-boss-omega (and -vanilla, and soma-boss-escape):
  straight  after absorb (the lead: "The Omega Metroid's weak point is quite hard to hit with most weapons, open the
            hitbox a bit so that straight weapons like Rahab's Sword are more viable"): Rahab's Sword (Aria's weapon 11,
            class 0) equipped and swung standing on the floor where omega_bot stands (within 170 sub-pixels of the
            Omega's x, facing it, no jump or crouch); two hits land on the weak point (the primary, the torso) within
            1,200 frames, each with his feet on the floor and his box's top below the torso's own bottom (boss.c struct
            Ob: met through the opening, OMEGA_OPEN_DOWN 80 sub-pixels below it), and its health falls; then his own
            weapon again. Mutation obox (SOMA_MUT_OMEGA_BOX_OLD: the torso's own box, as before): no standing swing
            meets it.
soma-boss-escape  (13.3, 13.4) soma-boss-omega's story with Claimh Solais (Aria's weapon 25), whose Holy effect is
            four columns wide: the beam's own tiles (0x3CB, 0x3CD, 0x3D2) untouched. Mutation escape: its effect
            overwrites 0x3CB (measured).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from ._charged import charged, LEAD_MULT   # lane C, 2026-11-21: a charge-weak boss takes only his charged swing
from . import adventure_play as AP
from . import heroes_play as H
from . import samus_mode as SM

import sram_trace as T  # noqa: E402

F_X, F_Y, F_POSE, F_DIR = 0x0300125A, 0x0300125C, 0x03001245, 0x03001256
AREA, ROOM, DOOR = 0x0300002C, 0x0300002D, 0x0300002E
F_MODE, F_SUB = 0x03000BDE, 0x03000BE0
DOOR_POS, DOOR_OFFSET = 0x03004E0C, 0x03004E38          # mf gDoorPositionStart, gSamusDoorPositionOffset
SPRITES = 0x03000140                                     # mf gSpriteData[24], 0x38 each
EQUIP = 0x03001310                                       # mf gEquipment: +0xA beamStatus, +0xC suitMisc
SOMA_ON, SOMA_ABIL, SOMA_HP, SOMA_MP = 0x03006000, 0x03006022, 0x03006030, 0x03006032
SOUL_DEALT = 0x0300620E                                  # combat.c struct Cmb +0xE
BOSS = 0x03006480                                        # boss.c struct Boss: +4 zHits, +6 zMissed, +8 bossHits
GUARD, SOMA_MP = 0x030061C4, 0x03006032                  # combat.c struct Guard (+0 on, +1 blue soul); his MP
ZAZ = 0x03006790                                         # soma.c struct Zaz +0: Zazabi holds him (m8 59)
SOMA_DROPPED = 0x0300603A                                # soma.c SomaState +0x3A: pose requests his unit dropped
FX_ANY_WEAPON = 0x030066B6                               # boss.c struct Fx +2: Mega-X hits made by the any-weapon rule
FX_SHELL_STUNS = 0x030066BE                              # boss.c struct Fx +A: Core-X shells his attacks met (their X)
SUB_LOADING_ROOM, SUB_PLAYING = 3, 2
POSE_ABSORBED, POSE_RESTING = 0x5F, 0x5E
CHARGE_CORE, CHARGE_EYE, CHARGE_SHELL = 0x56, 0x29, 0x28
CHARGE_FLOOR = (800, 1630)                               # room 1/40: the flat floor (row 27's top, blocks 12-25)
XP = 0x32                                                # mf PSPRITE_X_PARASITE_CORE_X_OR_PARASITE
ZAZABI, ZAZABI_PART, HJ_CORE, HJ_SHELL = 0x4B, 0x5A, 0x44, 0x5E


def sprites(t):
    d = t.mem(SPRITES, 24 * 0x38)
    out = []
    for i in range(24):
        s = d[i * 0x38:(i + 1) * 0x38]
        if not s[0] & 1:
            continue
        out.append({"i": i, "id": s[0x1D], "sec": bool(s[0x34] & 0x80), "pose": s[0x24], "w3": s[0x30],
                    "slot0": s[0x1E], "x": s[4] | s[5] << 8, "y": s[2] | s[3] << 8, "hp": s[0x14] | s[0x15] << 8,
                    "st": s[0] | s[1] << 8, "pr": s[0x34], "isft": s[0x2C] & 0x7F})
    return out


def find(t, sid, sec=False, **kw):
    for s in sprites(t):
        if s["id"] == sid and s["sec"] == sec and all(s[k] == v for k, v in kw.items()):
            return s
    return None


def to_station(t, p, P, want, weapon=None):
    """weapon (round 3): an index of Aria's weapon table, owned and equipped in his player block in the castle before
    Mina's question (cvaos ewram unk_1325C: +0x0C the equipped weapon, +0x58 + n its count), so that his record, and
    the unit's figures at the arrival (m8-soma-mode.md 47), have it."""
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    H.new_game(p, 1, P, "New as SOMA")
    for _ in range(400):
        t.run(1)
        if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and t.read(C.A_LOCK, 8):
            break
    t.run(30)
    for _ in range(30):
        p.press("A", 4, 12)
    p.press("START", 4, 20)
    if weapon is not None:
        t.write(ARIA_PLAYER + 0x58 + weapon, 8, 1)
        t.write(ARIA_PLAYER + 0x0C, 8, weapon)
    SM.talk(p, SM.MINA_X)
    SM.go_yes(p, P, "yes")
    rel = SM.release(t)
    want(rel["room"] == [0, 0] and t.read(SOMA_ON, 8), "not at the station as Soma: %r", rel)


def numbers_k(name):
    import re
    h = open(os.path.join(C.projconfig.ROOT, "src", "soma", "numbers.h")).read()
    return int(re.search(r"#define %s (\d+)" % name, h).group(1))


def warp(t, area, door):
    """Load area's room through its door, as Fusion's door code does; the room reached."""
    t.write(AREA, 8, area)
    t.write(DOOR, 8, door)
    t.write(DOOR_POS, 16, 0)
    t.write(DOOR_OFFSET, 16, 0)
    t.write(F_SUB, 16, SUB_LOADING_ROOM)
    for _ in range(400):
        t.run(1)
        if t.read(F_SUB, 16) == SUB_PLAYING and t.read(AREA, 8) == area:
            break
    t.run(10)
    return [t.read(AREA, 8), t.read(ROOM, 8)]


def to_x(t, x, maxf=400, hop=False):
    """Walk to x. hop (round 4's integration, m8-soma-mode.md 65): jump on when the walk has not moved him for 6
    frames, as out of the dip at the Charge Core-X statue's foot, where a bot that lags less now ends."""
    last, still = None, 0
    for _ in range(maxf):
        cur = t.read(F_X, 16)
        if abs(cur - x) <= 8:
            break
        d = "RIGHT" if cur < x else "LEFT"
        still = still + 1 if cur == last else 0
        last = cur
        if hop and still >= 6:
            hold(t, d + "+A", 14)
            still = 0
            continue
        t.keys(d)
        t.run(1)
    t.keys("none")


def hold(t, keys, n):
    t.keys(keys)
    t.run(n)
    t.keys("none")


def kite(t, target, frames, lo=100, hi=260, refill=False):
    """Fight the sprite target() returns with his red soul: face it, back-dash (L) when nearer than lo, throw (UP+B)
    when between lo and hi. Ends when target() returns None; the frames it took, or None."""
    for i in range(frames):
        tg = target()
        if tg is None:
            t.keys("none")
            return i
        if refill and t.read(SOMA_MP, 16) < 12:
            t.write(SOMA_MP, 16, 80)
        kk = "none"
        if i % 2 == 0:
            dx = tg["x"] - t.read(F_X, 16)
            face_r = bool(t.read(F_DIR, 16) & 0x10)
            if face_r != (dx > 0):
                kk = "RIGHT" if dx > 0 else "LEFT"
            elif abs(dx) < lo:
                kk = "L"
            elif abs(dx) <= hi and (i // 2) % 6 == 0:
                kk = "UP+B"
        t.keys(kk)
        t.run(1)
    t.keys("none")
    return None


def absorb(t, want, tag, r):
    """Jump at the waiting core (already under it): absorbed, then A until RIGHT moves him."""
    hold(t, "A", 24)
    seen = None
    for i in range(60):
        c = [s for s in sprites(t) if s["pose"] == POSE_ABSORBED and not s["sec"]]
        if c:
            seen = i
            break
        t.run(1)
    r[tag + "_absorbed_after"] = seen
    want(seen is not None, "%s: the jump did not absorb the core: %r", tag, sprites(t))
    t.run(120)
    for i in range(60):
        hold(t, "A", 3)
        t.run(9)
        x0 = t.read(F_X, 16)
        hold(t, "RIGHT", 6)
        if t.read(F_MODE, 16) == 1 and abs(t.read(F_X, 16) - x0) >= 4:
            r[tag + "_free_after"] = i + 1
            break
    want(r.get(tag + "_free_after") is not None, "%s: MARS's message did not free him", tag)


def x_from_shell(t, want, core_id, shell_id, frames=240):
    """Round 4 (m8-soma-bosses.md 9.3): his weapon (B 3 frames in 12, facing the core) at a Core-X's shell, which it
    cannot hurt, until an X parasite (0x32) comes out of the shell, as one comes out at each shot of Samus's beam
    (measured: six in 90 frames at the Charge Core-X; his Knife before this piece, none in 600). Facts."""
    old = {s["i"] for s in sprites(t) if s["id"] == XP and not s["sec"]}
    st0 = t.read(FX_SHELL_STUNS, 16)
    res = {"after": None}
    for i in range(frames):
        core = find(t, core_id)
        x = t.read(F_X, 16)
        kk = "none"
        if core and (core["x"] > x) != bool(t.read(F_DIR, 16) & 0x10) and abs(core["x"] - x) > 8:
            kk = "RIGHT" if core["x"] > x else "LEFT"
        elif i % 12 < 3:
            kk = "B"
        t.keys(kk)
        t.run(1)
        new = [s for s in sprites(t) if s["id"] == XP and not s["sec"] and s["i"] not in old]
        if new:
            sh = find(t, shell_id, True) or {"x": -9999, "y": -9999}
            res.update(after=i + 1, x_at=[new[0]["x"], new[0]["y"]], shell=[sh["x"], sh["y"]])
            break
    t.keys("none")
    res["shell_stuns"] = t.read(FX_SHELL_STUNS, 16) - st0
    want(res["after"] is not None and res["shell_stuns"] > 0
         and abs(res["x_at"][0] - res["shell"][0]) <= 32 and abs(res["x_at"][1] - res["shell"][1]) <= 32,
         "xspawn: his weapon at the Core-X's shell sent out no X parasite, as Samus's beam does: %r", res)
    return res


def charge(t, want, r, out):
    r["room"] = warp(t, 1, 82)
    want(r["room"] == [1, 40], "the warp did not reach Sector 1 room 40: %r", r["room"])
    hold(t, "LEFT", 4)
    to_x(t, 500)
    formed = None
    for i in range(300):
        hold(t, "B" if i % 12 < 3 else "none", 1)
        if find(t, CHARGE_CORE):
            formed = i
            break
    r["formed_after"] = formed
    want(formed is not None, "ball: the statue did not become the Charge Beam Core-X: %r", sprites(t))
    t.run(150)
    t.write(SOMA_HP, 16, 9999)      # m8 49: the fight measures his damage on the boss scale, not his survival
    r["souls"] = core_x_souls(t, want)
    r["xspawn"] = x_from_shell(t, want, CHARGE_CORE, CHARGE_SHELL)
    to_x(t, 1100, hop=True)         # round 5: onto the flat floor (out of the pit where the ball broke), where
                                    # range_bot fights (CHARGE_FLOOR)
    # m8-soma-engine-r3 4 (lane E's E10): a new Soma's spear (STR 10, INT 11) takes what Samus's normal missile takes,
    # numbers.h SOMA_RED_MISSILE, from a boss's sprite as from any other. The eye's health is set to what three
    # landed spears take (30)
    worth, k = numbers_k("SOMA_RED_MISSILE"), 1
    eye = find(t, CHARGE_EYE, True)
    if eye:
        t.write(SPRITES + eye["i"] * 0x38 + 0x14, 16, min(33, worth * 3 // k))
    d0, b0, hp0 = t.read(SOUL_DEALT, 16), t.read(BOSS + 8, 16), t.read(SOMA_HP, 16)

    def charge_eye():
        """Round 5 (m8-soma-engine-r5.md 2.2): the eye while it lives; shut (status bit 15) spears pass it."""
        e = find(t, CHARGE_EYE, True)
        if e is None or not e["hp"]:
            return None
        return dict(e, shut=bool(e["st"] & 0x8000))
    # Round 5: range_bot (by the places read each frame) instead of kite's fixed cadence, which was tuned to the
    # frames lost to his tile copy and missed with them given back (round 4's 8.5: twice in 3,000 frames once the
    # copy went by DMA).
    took, throws = range_bot(t, charge_eye, 3000, CHARGE_FLOOR)
    e = r["eye"] = {"frames": took, "throws": throws, "dealt": t.read(SOUL_DEALT, 16) - d0,
                    "boss_hits": t.read(BOSS + 8, 16) - b0, "hp": [hp0, t.read(SOMA_HP, 16)],
                    "core": find(t, CHARGE_CORE)}
    t.shot(os.path.join(out, "charge-1-eye.png"))
    want(took is not None and e["hp"][1] > 0, "eye: the eye outlived the fight or killed him: %r", e)
    e["spear_worth"], e["k"] = worth, k
    e["rule"] = worth * e["boss_hits"] // k            # (a remainder left in the slot before may add one)
    want(e["boss_hits"] == 3 and e["dealt"] in (e["rule"], e["rule"] + 1),
         "eye: the spears did not take Samus's missile's %d (/ %d) each: %r", worth, k, e)
    rest = None
    for i in range(600):
        t.run(1)
        c = find(t, CHARGE_CORE)
        if c and c["pose"] == POSE_RESTING:
            rest = c
            break
    want(rest is not None, "absorb: the core did not go to its target: %r", sprites(t))
    if rest is None:
        return
    to_x(t, rest["x"], 600, hop=True)
    t.run(4)
    beam0 = t.read(EQUIP + 0xA, 8)
    absorb(t, want, "charge", r)
    r["beam_status"] = [beam0, t.read(EQUIP + 0xA, 8)]
    t.shot(os.path.join(out, "charge-2-absorbed.png"))
    want(r["beam_status"][1] & 1 and not beam0 & 1, "absorb: the Charge Beam bit was not set: %r", r["beam_status"])


ARACHNUS = 0x3A                         # mf PSPRITE_ARACHNUS
A_ROLLING, A_BONKING = 0x3A, 0x3C       # mf ARACHNUS_POSE_ROLLING, _BONKING
NOTCH = (3100, 1690)                    # Main Deck room 38: in the air beside the left wall's notch (block 47, row 24)
SHAKE_X = 0x030000F4                    # mf gScreenShakeX (+0 timer)
LAD = 0x030061E0                        # soma.c struct Ladder: +0 kind (4 a ledge), +6 why he last let go (8 a shake)
P_HANGING = 0x18                        # mf SPOSE_HANGING_ON_LEDGE


def arachnus(t, want, r, out):
    """Step rumble (round 6's batch, m8-soma-bosses.md 12.1; the lead, 2026-11-21: "When Arachnus rolls into the wall,
    the rumble should knock Soma off the ledge grab"). Arachnus's arena (Main Deck room 38, loaded through door 88); he
    is put in the air beside the left wall's notch with LEFT held and grabs its ledge. Measured with Samus there:
    Arachnus forms, rolls at a hero hanging on a ledge (mf ArachnusDetermineAttack, once its own count has run down:
    about 4,100 frames), bonks on the wall (ScreenShakeStartHorizontal(40, 0x81)) and she lets go the frame after
    (SamusHangingOnLedge: the shake's timer 30 or more), falling to the floor. Wanted the same of him: Fusion's pose
    0x18 while he hangs (what Arachnus asks), the roll and the bonk, him off the ledge (struct Ladder +6 why 8) within
    2 frames of the bonk, and on the floor within 60. Mutation rumble (SOMA_MUT_LEDGE_RUMBLE_OLD): he stays on the
    ledge through the shake."""
    from .soma_fixes_1119b import door_to
    r["room"] = warp(t, 0, door_to(0, 38))
    want(r["room"] == [0, 38], "the warp did not reach Main Deck room 38: %r", r["room"])
    t.write(F_X, 16, NOTCH[0])
    t.write(F_Y, 16, NOTCH[1])
    t.write(SOMA_S + 4, 32, NOTCH[0] << 8)
    t.write(SOMA_S + 8, 32, NOTCH[1] << 8)
    t.write(SOMA_S + 0x10, 32, 0)
    t.write(SOMA_S + 2, 8, 0)
    a = {"hang": None, "pose": None, "formed": None, "rolled": None, "bonk": None, "let": None, "floor": None}
    t.keys("LEFT")
    for i in range(6000):
        t.write(SOMA_HP, 16, 9999)
        t.run(1)
        lad, fp = t.read(LAD, 8), t.read(F_POSE, 8)
        if a["hang"] is None and lad == 4:
            a["hang"], a["pose"] = i, fp
        ar = find(t, ARACHNUS)
        if ar and a["formed"] is None:
            a["formed"] = i
        if ar and ar["pose"] == A_ROLLING and a["rolled"] is None:
            a["rolled"] = i
            a["hanging_at_roll"] = [lad, "%02X" % fp]
        if ar and ar["pose"] == A_BONKING and a["bonk"] is None:
            a["bonk"], a["shake"] = i, t.read(SHAKE_X, 8)
        if a["bonk"] is not None and a["let"] is None and lad != 4:
            a["let"], a["why"] = i - a["bonk"], t.read(LAD + 6, 8)
        if a["let"] is not None and t.read(0x03006002, 8):
            a["floor"] = i - a["bonk"]
            break
        if a["bonk"] is not None and i - a["bonk"] > 90:
            break
        if a["hang"] is None and i > 120:
            break
    t.keys("none")
    a["b6"] = t.read(B6, 8)
    r["rumble"] = a
    t.shot(os.path.join(out, "arachnus-1-rumble.png"))
    want(a["hang"] is not None and a["pose"] == P_HANGING,
         "rumble: he did not grab the notch's ledge (with Fusion's pose 0x18, as Samus's): %r", a)
    want(a["rolled"] is not None and a["bonk"] is not None and a.get("shake", 0) >= 30,
         "rumble: Arachnus did not roll at him on the ledge and bonk (the shake's timer 30 or more): %r", a)
    want(a["let"] is not None and a["let"] <= 2 and a.get("why") == 8 and a["floor"] is not None and a["floor"] <= 60,
         "rumble: the shake did not knock him off the ledge as Samus (the frame after) onto the floor: %r", a)


BOXES = {3: ("box", 0x62, 0x31, 300), 6: ("box2", 0x55, 0x6C, 500)}   # area: (tag, primary, part, the centre's health)
BOX_FLOOR = 1343                        # both rooms' floor (Sector 3 room 23, Sector 6 room 16: his feet, measured)
DK_MAY = 0x030065E3                     # souls.c struct Dk +0xB: the kick allowed (Aria's bit 2: a double jump)
CHG = 0x03006E60                        # charge.c struct Chg: +0 the count (64 full), +6 swings
REC_CHG = 0x0203E800 + 0x10 + 0x190 + 8     # his record's status byte +8, bit 0: the charged swing (charge.c)
KNIFE_W = 0
GUARD_BUER = 4


def put_at(t, x, y):
    t.write(F_X, 16, x)
    t.write(F_Y, 16, y)
    t.write(SOMA_S + 4, 32, x << 8)
    t.write(SOMA_S + 8, 32, y << 8)
    t.write(SOMA_S + 0x10, 32, 0)


def box_parts(t, area):
    _, pid, part, _ = BOXES[area]
    out = {"box": None}
    for s in sprites(t):
        if s["id"] == pid and not s["sec"]:
            out["box"] = s
        elif s["id"] == part and s["sec"] and s["slot0"] in (0, 2, 6):
            s["hb"] = hitbox(t, s)
            out[s["slot0"]] = s
    return out


def box_ready(t, area, frames=900, room_l=448):
    """The centre open to hits (not immune, no flash), B.O.X. standing on the floor (its left cover's bottom within a
    block of his feet there) and its left cover far enough from the room's left door to stand beside it."""
    for i in range(frames):
        t.write(SOMA_HP, 16, 9999)
        p = box_parts(t, area)
        c, c0 = p.get(6), p.get(0)
        if (c and c0 and p["box"] and not c["pr"] & 0x40 and not c["isft"] and c["hp"]
                and BOX_FLOOR - c0["hb"][3] <= 64 and c0["hb"][0] - 40 > room_l):
            return p
        t.run(1)
    return None


BOX_COVER_DMG = {3: 45, 6: 90}          # mf sSecondarySpriteStats: SSPRITE_BOX_PART 45, SSPRITE_BOX_2_PART 90 (read)


def box_touch(t, area):
    """Once ready, he is put 10 px left of its left cover (immune, SSC_HURTS_SAMUS) with Fusion's invincibility 0 and
    walks into it: the first fall of his HP and life.c's raw figure for it (struct Life +2)."""
    p = box_ready(t, area)
    if p is None:
        return None
    t.write(SOMA_HP, 16, 9999)
    put_at(t, p[0]["hb"][0] - 40, BOX_FLOOR)
    t.write(F_INV, 8, 0)
    for f in range(240):                # into it, as a player who walks into it (it moves: toward where it is now)
        c0 = box_parts(t, area).get(0)
        t.keys("RIGHT" if not c0 or (c0["hb"][0] + c0["hb"][1]) // 2 > pos(t)[0] else "LEFT")
        t.write(F_INV, 8, 0)
        t.run(1)
        hp = t.read(SOMA_HP, 16)
        if hp < 9999:
            t.keys("none")
            return {"cost": 9999 - hp, "raw": t.read(0x03006182, 16), "frame": f, "at": list(pos(t))}
    t.keys("none")
    return {"cost": None, "at": list(pos(t)), "cover": box_parts(t, area).get(0, {}).get("hb")}


def box_swing(t, area, charged):
    """One swing put beside the left cover each frame (his x 40 sub-pixels left of it, on the floor, facing it): charged
    (B held until charge.c's count is full, then let go) or plain (B pressed). The centre's health before and after."""
    p = box_ready(t, area)
    if p is None:
        return None
    hp0, b0, n0 = p[6]["hp"], t.read(B6 + 0xF, 8), t.read(CHG + 6, 8)
    held = 0
    for f in range(160):
        p = box_parts(t, area)
        if not p.get(0):
            break
        put_at(t, p[0]["hb"][0] - 40, BOX_FLOOR)
        t.write(F_DIR, 16, 0x10)
        t.write(F_INV, 8, 60)           # (its touch would knock him away from his place)
        t.write(SOMA_HP, 16, 9999)
        if charged and held >= 0:
            if t.read(CHG, 8) >= 64:
                held = -1
                t.keys("none")          # let go: the charged swing
            else:
                held += 1
                t.keys("B")
        else:
            t.keys("B" if f < 2 else "none")
        t.run(1)
        if held < 0 or not charged:
            held -= 1
            if held < -40:
                break
    t.keys("none")
    c = box_parts(t, area).get(6)
    return {"hp": [hp0, c and c["hp"]], "took": hp0 - (c["hp"] if c else 0), "charged_hits": t.read(B6 + 0xF, 8) - b0,
            "charged_swings": (t.read(CHG + 6, 8) - n0) & 0xFF, "weapon": t.read(0x03006040, 8)}


def box_kicks(t, area, want_hits=10, tries=40):
    """Dive kicks aimed at the left cover's top (his feet 24 px over the covers' tops, 18 px left of the cover: the
    kick's box meets the cover, not the centre's own box), the double jump and the kick ability given, until want_hits
    hit the centre. Each: the centre's health before and after, what struct B6 says the kick took."""
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 0x0C)
    hits, misses = [], 0
    for k in range(tries):
        p = box_ready(t, area, room_l=0)
        if p is None:
            break
        hp0 = p[6]["hp"]
        cov, cen = p[0]["hb"], p[6]["hb"]
        x0, y0 = cov[0] - 72, min(cov[2], cen[2]) - 96
        put_at(t, x0, y0)
        t.write(SOMA_S + 2, 8, 0)
        t.write(SOMA_S + 3, 8, 0)
        t.write(F_INV, 8, 120)          # (its touch would knock him back and end the kick)
        t.write(F_DIR, 16, 0x10)
        t.run(1)
        put_at(t, x0, y0)
        t.write(DK_MAY, 8, 1)
        t.keys("RIGHT+DOWN+A")
        t.run(1)
        t.keys("RIGHT")
        for f in range(20):
            t.run(1)
        t.keys("none")
        c = box_parts(t, area).get(6)
        hp1 = c["hp"] if c else 0
        if hp1 < hp0:
            hits.append([k, hp0, hp1, t.read(B6 + 0x10, 16)])
        else:
            misses += 1
        if len(hits) >= want_hits or hp1 == 0:
            break
        t.run(30)
    return {"hits": hits, "misses": misses, "kicks_counted": t.read(B6 + 0xE, 8)}


def box_above(t, area, frames=150):
    """Buer's wheels out while he is held 8 px over the left cover's top and 14 px left of it: the wheels' boxes (28 px
    from him, 20 px across: combat.c guard_step) come down onto the cover's top and never onto the centre's own box (16
    px further right, 3 px lower), so only the opening from above lets them reach the centre. Its health before and
    after; struct B6 +0xD."""
    keep = {"blue": t.read(REC + 0x10 + 0x0E, 8), "guard": t.read(GUARD + 1, 8),
            "own": t.read(REC + 0x10 + 0xF8 + GUARD_BUER // 2, 8)}
    t.write(REC + 0x10 + 0xF8 + GUARD_BUER // 2, 8, keep["own"] | (1 << (4 * (GUARD_BUER & 1))))
    t.write(REC + 0x10 + 0x0E, 8, GUARD_BUER)
    t.write(GUARD + 1, 8, GUARD_BUER)
    t.write(GUARD, 8, 0)
    p = box_ready(t, area, room_l=0)
    a = {"hp0": p and p[6]["hp"], "above0": t.read(B6 + 0xD, 8)}
    for f in range(frames):
        p = box_parts(t, area)
        if not p.get(0):
            break
        cov = p[0]["hb"]
        put_at(t, cov[0] - 56, cov[2] - 32)
        t.write(SOMA_S + 2, 8, 0)
        t.write(F_INV, 8, 60)
        t.write(SOMA_MP, 16, 80)
        t.keys("R" if f < 2 else "none")
        t.run(1)
    t.keys("R")
    t.run(2)
    t.keys("none")
    c = box_parts(t, area).get(6)
    a.update(hp1=c and c["hp"], above=t.read(B6 + 0xD, 8) - a["above0"])
    t.write(REC + 0x10 + 0x0E, 8, keep["blue"])
    t.write(GUARD + 1, 8, keep["guard"])
    t.write(REC + 0x10 + 0xF8 + GUARD_BUER // 2, 8, keep["own"])
    t.write(GUARD, 8, 0)
    return a


def boxes(t, want, r, out):
    """Steps charged, above and kick (round 6's batch, m8-soma-bosses.md 12.3; the lead, 2026-11-21: "Widen the opening
    for the hitbox from above, and make a special case for Dive-Kick", "make it so 10 Divekicks kill them", "BOX and XBOX
    should be hittable with a charged weapon swing (if it's an overhead swing weapon ...)"), on B.O.X. (Sector 3 room 23,
    gEventCounter at its rumble, 39) and then X-B.O.X. (B.O.X. 2, Sector 6 room 16). On each, once it is out:
    charged: standing beside its left cover facing it, the Broadsword's charged swing (Aria's class 1, overhead) hits the
    centre through the cover (its figure, more than 3); its plain swing there takes nothing (the beam: not a weakness),
    nor the Knife's charged swing (a sword: the cover hides the centre from the side, as from Samus's shots).
    above: Buer's wheels out with him held over the left cover: their boxes reach the centre's opening from above (not
    the centre's own box): it takes their hits. kick: the centre's health set back to its spawn figure, dive kicks aimed
    at the left cover's top (the wider opening): every hit a tenth of its health (30, 50) and the tenth hit kills it.
    Mutation box (SOMA_MUT_BOX_OLD: the centre's own box, hidden from the side, as before): the charged Broadsword, the
    wheels and the kicks at the cover take nothing.
    scale (the second small batch, 12.9; the lead, of B.O.X. joining boss.c's list: "Sounds fine for now"), first on
    each: walked into its left cover, his HP falls by the boss rule's 2 x the cover's damage - DEF (45 and 90: 79 and 169
    at DEF 11), and the charged Broadsword's hit is his ATK over the bosses' K times the charged multiplier (45), the
    same on both. Mutation boxscale (SOMA_MUT_BOX_COMMON: B.O.X. on the common scale): its hit 13, its touch 57."""
    from .soma_fixes_1119b import door_to, WEAPON, WEAPON_INV, W_WEAPON
    t.write(REC_CHG, 8, t.read(REC_CHG, 8) | 1)
    for area in (3, 6):
        tag, pid, part, health = BOXES[area]
        b = r[tag] = {}
        if area == 3:
            t.write(EVENT, 8, 39)
            b["room"] = warp(t, 3, door_to(3, 23))
            hold(t, "LEFT", 4)          # (out of the warp's facing pose)
            put_at(t, 1000, BOX_FLOOR)  # (within 8 blocks to its left: mf BoxWaitingToEmerge comes out at him)
        else:
            b["room"] = warp(t, 6, 31)
            hold(t, "RIGHT", 40)
        want(b["room"] == [area, 23 if area == 3 else 16], "%s: not in its room: %r", tag, b["room"])
        b["touch"] = box_touch(t, area)
        b["heavy"] = box_swing(t, area, True)
        b["plain"] = box_swing(t, area, False)
        t.write(WEAPON_INV + KNIFE_W, 8, 1)
        t.write(WEAPON, 8, KNIFE_W)
        t.write(W_WEAPON, 8, KNIFE_W)
        b["knife"] = box_swing(t, area, True)
        t.write(WEAPON, 8, BROADSWORD)
        t.write(W_WEAPON, 8, BROADSWORD)
        b["above"] = box_above(t, area)
        p = box_parts(t, area)
        if p.get(6):
            t.write(SPRITES + p[6]["i"] * 0x38 + 0x14, 16, health)
        b["kick"] = box_kicks(t, area)
        c = box_parts(t, area).get(6)
        b["centre_after"] = c and c["hp"]
        t.shot(os.path.join(out, "%s-kicks.png" % tag))
        h, pl, kn = b["heavy"] or {}, b["plain"] or {}, b["knife"] or {}
        want(h.get("charged_swings") and h.get("took", 0) > 3 and h.get("charged_hits") == 1,
             "%s charged: the Broadsword's charged swing beside its cover did not hit the centre: %r", tag, h)
        # the second small batch (12.9; the lead: "Sounds fine for now"): B.O.X. on boss.c's list as X-B.O.X.: the same
        # charged hit (his ATK over the bosses' K, times the charged swing's multiplier) and a cover's touch by the boss
        # rule (2 x its damage - DEF)
        b["scale"] = {"want_hit": his_hit(t) * LEAD_MULT, "want_touch": 2 * BOX_COVER_DMG[area] - t.read(BAL_DEF, 16)}
        want(h.get("took") == b["scale"]["want_hit"] and (b["touch"] or {}).get("cost") == b["scale"]["want_touch"],
             "%s scale: its hit or its touch is not on the bosses' scale: %r", tag, [h, b["touch"], b["scale"]])
        want(pl and pl["took"] == 0 and kn.get("charged_swings") and kn["took"] == 0,
             "%s charged: a plain swing or a sword's charged swing from the side hurt the centre: %r", tag, [pl, kn])
        a = b["above"]
        want(a["hp1"] is not None and a["hp0"] and a["hp1"] < a["hp0"] and a["above"] > 0,
             "%s above: Buer's wheels over the cover did not reach the centre through the opening: %r", tag, a)
        k = b["kick"]
        want(len(k["hits"]) == 10 and all(x[1] - x[2] == health // 10 for x in k["hits"]) and b["centre_after"] in (0, None)
             and k["kicks_counted"] >= 10,
             "%s kick: ten dive kicks at the cover's top did not each take a tenth (%d) and kill it: %r", tag,
             health // 10, b)


boxes.weapon = 18                      # BROADSWORD (defined further down)


CMB_SOUL = 0x03006205                   # combat.c struct Cmb +5: the red soul equipped (Aria's equipped byte)
CMB_THROWN = 0x03006209                 # combat.c struct Cmb +9: souls thrown
BLUE_BUER, RED_MANDRAGORA = 4, 38       # Aria's equipped bytes: Buer (blue), Mandragora (red)


def core_x_souls(t, want):
    """Step souls (round 6's batch, m8-soma-bosses.md 12.2; the lead, 2026-11-21: "Buer and Mandragora (as bomb analogs)
    should not be able to damage Core-X. Only red souls"). With the Charge Core-X on him (its eye 33, weak to missiles
    only): Buer equipped, its wheels out (R once) for 300 frames, then Mandragora thrown three times (UP+B, 240 frames
    apart: its life and its blast); his MP kept
    up. The eye's health unchanged and boss.c's refusals counted (struct B6 +0xA); the red soul's spears then take it in
    the fight below (step eye). Measured before the repair: Buer's wheels killed the eye in 593 frames (8 or 9 a touch);
    Mandragora took nothing (the power bomb's weakness alone). Mutation souls (SOMA_MUT_COREX_ANY_SOUL): every soul hurts
    a Core-X, as before: the wheels hurt the eye."""
    keep = {"red": t.read(REC + 0x10 + 0x0D, 8), "soul": t.read(CMB_SOUL, 8), "blue": t.read(REC + 0x10 + 0x0E, 8),
            "guard": t.read(GUARD + 1, 8), "own": t.read(REC + 0x10 + 0xF8 + BLUE_BUER // 2, 8)}
    eye = find(t, CHARGE_EYE, True)
    s = {"eye0": eye and eye["hp"], "refused0": t.read(B6 + 0xA, 16), "kept": keep}
    t.write(REC + 0x10 + 0xF8 + BLUE_BUER // 2, 8, keep["own"] | (1 << (4 * (BLUE_BUER & 1))))
    t.write(REC + 0x10 + 0x0E, 8, BLUE_BUER)
    t.write(GUARD + 1, 8, BLUE_BUER)
    t.write(GUARD, 8, 0)
    on = 0
    for i in range(300):
        t.write(SOMA_MP, 16, 80)
        t.keys("R" if i < 2 else "none")
        t.run(1)
        on += t.read(GUARD, 8) == 1
    t.keys("R")
    t.run(2)
    t.keys("none")
    t.run(20)
    e = find(t, CHARGE_EYE, True)
    s.update(wheels_frames=on, eye_buer=e and e["hp"], refused_buer=t.read(B6 + 0xA, 16) - s["refused0"])
    t.write(REC + 0x10 + 0x0D, 8, RED_MANDRAGORA)
    t.write(CMB_SOUL, 8, RED_MANDRAGORA)
    th0 = t.read(CMB_THROWN, 8)
    for i in range(3):
        for k in range(20):         # (pressed again until it goes: the core's touch may have him in a knockback)
            n = t.read(CMB_THROWN, 8)
            t.write(SOMA_MP, 16, 80)
            hold(t, "UP+B", 2)
            t.run(10)
            if t.read(CMB_THROWN, 8) != n:
                break
        t.run(240)                  # (its life and Fusion's Power Bomb explosion after it: one out at a time)
    e = find(t, CHARGE_EYE, True)
    s.update(thrown=(t.read(CMB_THROWN, 8) - th0) & 0xFF, eye_mandragora=e and e["hp"],
             refused=t.read(B6 + 0xA, 16) - s["refused0"])
    t.write(REC + 0x10 + 0x0D, 8, keep["red"])
    t.write(CMB_SOUL, 8, keep["soul"])
    t.write(REC + 0x10 + 0x0E, 8, keep["blue"])
    t.write(GUARD + 1, 8, keep["guard"])
    t.write(REC + 0x10 + 0xF8 + BLUE_BUER // 2, 8, keep["own"])
    t.write(SOMA_MP, 16, 80)
    want(s["wheels_frames"] >= 250 and s["eye_buer"] == s["eye0"] and s["refused_buer"] > 0,
         "souls: Buer's wheels hurt the Core-X's eye (or never met it): %r", s)
    want(s["thrown"] >= 2 and s["eye_mandragora"] == s["eye0"],
         "souls: Mandragora hurt the Core-X's eye (or was not thrown): %r", s)
    return s


def zazabi(t, want, r, out):
    r["room"] = warp(t, 2, 40)
    want(r["room"] == [2, 18], "the warp did not reach Sector 2 room 18: %r", r["room"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)          # Malphas's double jump (SomaState +0x22 bit 2)
    hold(t, "RIGHT", 10)
    to_x(t, 330)
    hold(t, "RIGHT+A", 20)
    hold(t, "RIGHT", 1)
    hold(t, "RIGHT+A", 24)
    hold(t, "RIGHT", 80)
    r["landed"] = [t.read(F_X, 16), t.read(F_Y, 16)]
    want(r["landed"][1] == 1343 and r["landed"][0] > 600, "wall: he did not get over into the arena: %r", r["landed"])
    t.write(SOMA_HP, 16, 9999)
    formed = None
    for i in range(400):
        t.run(1)
        if find(t, ZAZABI):
            formed = i
            break
    want(formed is not None, "fight: Zazabi did not form: %r", sprites(t))
    steps, last, h0 = [], None, t.read(BOSS + 4, 16)
    died = None
    grabs, held = 0, False
    for i in range(9000):
        z = find(t, ZAZABI)
        if z is None or z["hp"] == 0:
            died = i
            break
        if last is None or z["hp"] > last:     # (it forms with 1 before its 100)
            last = z["hp"]
        elif z["hp"] < last:
            steps.append(last - z["hp"])
            last = z["hp"]
        x = t.read(F_X, 16)
        y = t.read(F_Y, 16)
        kk = "none"
        if t.read(ZAZ, 8):
            # m8 59 (the lead, 2026-11-19): Zazabi grabs him as it grabs Samus, and only Buer frees him: Buer given and
            # R pressed while held; taken away again once he is spat out (below), so the fight is his swings' alone
            grabs += 1 if not held else 0
            held = True
            t.write(REC + 0x10 + 0xF8 + 2, 8, t.read(REC + 0x10 + 0xF8 + 2, 8) | 1)
            t.write(REC + 0x10 + 0x0E, 8, 4)
            t.write(GUARD + 1, 8, 4)
            t.write(SOMA_MP, 16, 200)
            t.keys("R" if i % 8 == 0 else "none")
            t.run(1)
            continue
        if held:
            held = False
            t.write(REC + 0x10 + 0x0E, 8, 0)
            t.write(GUARD + 1, 8, 0)
            t.write(GUARD, 8, 0)
        if z["pose"] in (0x1B, 0x1C) and z["w3"] == 0:
            if abs(z["x"] - x) > 24:
                kk = "RIGHT" if z["x"] > x else "LEFT"
            m = find(t, ZAZABI_PART, True, slot0=0)
            if m and m["y"] >= y - 240 and i % 4 == 0:
                kk = "B" if kk == "none" else kk + "+B"
        elif abs(z["x"] - x) < 192:
            kk = "LEFT" if z["x"] > x else "RIGHT"
            if x < 600 or x > 1700:
                kk = "RIGHT" if x < 600 else "LEFT"
        t.keys(kk)
        t.run(1)
    t.keys("none")
    if last and died is not None:
        steps.append(last)
    f = r["fight"] = {"frames": died, "steps": steps, "his_hits": t.read(BOSS + 4, 16) - h0, "grabs": grabs,
                      "outside_window": t.read(BOSS + 6, 16), "hp_lost": 9999 - t.read(SOMA_HP, 16)}
    t.shot(os.path.join(out, "zazabi-1-fight.png"))
    want(died is not None and f["his_hits"] == 10 and all(s == 10 for s in steps),
         "fight: Zazabi did not die by ten hits of 10 from him: %r", f)
    if died is None:
        return
    shell = None
    for i in range(600):
        t.run(1)
        shell = find(t, HJ_SHELL, True)
        if shell:
            break
    want(shell is not None, "core: the High Jump Core-X's shell did not come: %r", sprites(t))
    d0 = t.read(SOUL_DEALT, 16)
    took = kite(t, lambda: (find(t, HJ_SHELL, True) if (find(t, HJ_SHELL, True) or {}).get("hp") else None), 3000,
                refill=True)
    c = r["core"] = {"frames": took, "dealt": t.read(SOUL_DEALT, 16) - d0}
    want(took is not None and c["dealt"] >= 40, "core: his spears did not break the shell: %r", c)
    rest = None
    for i in range(900):
        t.run(1)
        k = find(t, HJ_CORE)
        if k and k["pose"] == POSE_RESTING:
            rest = k
            break
    want(rest is not None, "absorb: the core did not go to its target: %r", sprites(t))
    if rest is None:
        return
    to_x(t, rest["x"])
    t.run(4)
    misc0 = t.read(EQUIP + 0xC, 8)
    absorb(t, want, "zazabi", r)
    r["suit_misc"] = [misc0, t.read(EQUIP + 0xC, 8)]
    t.shot(os.path.join(out, "zazabi-2-absorbed.png"))
    want(r["suit_misc"][1] & 1 and not misc0 & 1, "absorb: the High Jump bit was not set: %r", r["suit_misc"])


# ---------------------------------------------------------------- round 3 (m8-soma-bosses.md 8): the bosses after Zazabi

PK_SEED = "seeds/soma-pickups.json"
MAJORS = 0x030006AC + 8                 # MARS MiscProgress.MajorLocations
REC = 0x0203E800                        # hero.c's record buffer (Aria's player block from +0x10)
SOMA_DEF = 0x030064D6                   # combat.c struct Bal +2: his DEF (m8-soma-mode.md 47)
SERRIS, SB_CORE, SB_SHELL = 0xA6, 0x45, 0x5F
SERRIS_DYING = (0x47, 0x48, 0x49, 0x4A) # mf SERRIS_POSE_DYING_INIT .. TURNING_INTO_X: its death
SERRIS_PLATFORM = (2140, 2276)          # room 4/42's third platform (blocks 33-35, row 11; feet at y 703), less 7 px a
                                        # side: Serris comes when he stands there (mf SerrisGetCurrentSamusPlatform)
MAJOR_SERRIS = 6                        # MARS MajorLocation_Serris


def pos(t):
    return t.read(F_X, 16), t.read(F_Y, 16)


def spear_path(x, y, right, n=40):
    """Where his spear will be (combat.c sc_soul_throw, sc_souls_step), in Fusion sub-pixels: from the whole pixel he
    stands on, 12 px in front and 27 px up; it stands still on the throw's frame, then moves 4 px a frame forward with a
    fall speed of -1 px a frame growing by 1/8 px each frame. (frames after the press, x, y)."""
    sx, sy, vy = (x // 4) * 4 + (48 if right else -48), (y // 4) * 4 - 108, -4.0
    out = []
    for f in range(1, n + 1):
        vy += 0.5
        sy += vy
        sx += 16 if right else -16
        out.append((f + 1, sx, sy))
    return out


def aim(t, tg, prev, right):
    """Would a spear thrown now, facing right (or not), meet the sprite tg, its last frame's move kept up? Its box
    (14 x 4 px half-sizes) against the sprite's hitbox, taken as a boss's +-10 px."""
    x, y = t.read(F_X, 16), t.read(F_Y, 16)
    vx, vy = (tg["x"] - prev["x"], tg["y"] - prev["y"]) if prev and prev["i"] == tg["i"] else (0, 0)
    if abs(vx) > 64 or abs(vy) > 64:            # a jump (Serris back at its spawn point): no prediction
        vx = vy = 0
    for f, sx, sy in spear_path(x, y, right):
        if abs(sx - (tg["x"] + vx * f)) < 90 and abs(sy - (tg["y"] + vy * f)) < 50:
            return f
    return None


def spear_bot(t, target, frames, keep=None, refill=True, room=None, near=120):
    """A player's way with a fast boss: throw the red soul (UP+B, a fresh press) whenever a spear thrown now would meet
    target() (a sprite dict, or None once the fight is over), turning to it first; with keep=(lo, hi) he walks back
    between those x when he strays (a platform). With room=(lo, hi), the floor's ends, a target that sits on him (a
    Core-X follows him at his height; nearer than `near` sub-pixels across) is left by a back-dash away from it, or,
    with a wall at his back, by walking under it to the other side. His MP refilled when it runs out (refill).
    Returns (frames taken or None, throws)."""
    prev, held, throws, cross = None, False, 0, 0
    for i in range(frames):
        tg = target()
        if tg is None:
            t.keys("none")
            return i, throws
        if refill and t.read(SOMA_MP, 16) < 12:
            t.write(SOMA_MP, 16, 80)
        x = t.read(F_X, 16)
        right = bool(t.read(F_DIR, 16) & 0x10)
        kk = "none"
        dx = tg["x"] - x
        if cross:
            cross -= 1
            kk = "RIGHT" if cross_r else "LEFT"
        elif keep and not keep[0] <= x <= keep[1]:
            kk = "RIGHT" if x < keep[0] else "LEFT"
        elif room and abs(dx) < near and tg["x"] > -1000 and i % 2 == 0:
            if (dx > 0) != right:
                kk = "RIGHT" if dx > 0 else "LEFT"
            elif room[0] + 160 < x < room[1] - 160:
                kk = "L"                                    # the back-dash, away from what he faces
            else:
                cross, cross_r = 60, dx > 0                 # a wall behind him: under it to the other side
        elif not held:
            want_r = tg["x"] > x
            if aim(t, tg, prev, want_r) is not None:
                kk = "UP+B" if want_r == right else ("RIGHT" if want_r else "LEFT")
        held = kk == "UP+B"
        throws += held
        t.keys(kk)
        t.run(1)
        prev = tg
    t.keys("none")
    return None, throws


def range_bot(t, target, frames, floor, lo=100, window=(100, 360), every=12, turn_at=110, refill=True):
    """Round 5 (m8-soma-engine-r5.md 2.2): a slow follower that comes to sit on him, whose weak point his spear meets
    from a few blocks off but not from under it (the Charge Core-X: on him its eye sinks to his knees, under the
    spear; measured, a spear thrown with the eye 100-360 sub-pixels ahead and 73 above his feet meets it). He faces it
    and throws (UP+B, a fresh press, at most once in `every` frames) while it is within window ahead; once it is
    nearer than lo he walks on under it until it is turn_at behind him, and turns. He stays on floor = (x from, x
    to) (the room's flat part: off it the core's height differs). A target with "shut" set is not thrown at. Every
    choice is made from where he and the target are this frame, none from frame counts. Returns (frames taken or
    None, throws)."""
    held, throws, cross, last = False, 0, None, -999
    for i in range(frames):
        tg = target()
        if tg is None:
            t.keys("none")
            return i, throws
        if refill and t.read(SOMA_MP, 16) < 12:
            t.write(SOMA_MP, 16, 80)
        x = t.read(F_X, 16)
        right = bool(t.read(F_DIR, 16) & 0x10)
        dx = tg["x"] - x
        kk = "none"
        if cross is None and abs(dx) < lo:
            cross = dx > 0                                  # under it, the way it is
        if cross is not None:
            passed = dx < 0 if cross else dx > 0
            if (passed and abs(dx) >= turn_at) or (x >= floor[1] if cross else x <= floor[0]):
                cross = None
            else:
                kk = "RIGHT" if cross else "LEFT"
        if cross is None:
            if (dx > 0) != right:
                kk = "RIGHT" if dx > 0 else "LEFT"
            elif not held and not tg.get("shut") and window[0] <= abs(dx) <= window[1] and i - last >= every:
                kk = "UP+B"
                last = i
        held = kk == "UP+B"
        throws += held
        t.keys(kk)
        t.run(1)
    t.keys("none")
    return None, throws


def watch_health(t, sid, rec, sec=False):
    """A target() wrapper's bookkeeping: each fall of the sprite's health (the steps) and whether, within 40 frames,
    it turned immune to projectiles (properties bit 6, a boss's reaction to a missile)."""
    s = find(t, sid, sec)
    if s is None:
        return None
    f = t.frame()
    if rec.get("last") is not None and s["hp"] < rec["last"]:
        rec["steps"].append({"took": rec["last"] - s["hp"], "f": f, "isft": s["isft"], "immune_after": None})
    for st in rec["steps"]:
        if st["immune_after"] is None and s["pr"] & 0x40 and f - st["f"] <= 40:
            st["immune_after"] = f - st["f"]
    rec["last"] = s["hp"]
    return s


def soma_hits(t, rec):
    """His HP's falls (the damage he took), for the record: each fall with his DEF."""
    hp = t.read(SOMA_HP, 16)
    if rec.get("hp") is not None and hp < rec["hp"]:
        rec.setdefault("falls", []).append(rec["hp"] - hp)
    rec["hp"] = hp


def spot_thing(spot):
    """The seed's things at a major spot (lane P's tables): [(kind, index)], the box's first page, the bytes they add.
    Since round 4 (m8-soma-pickups.md 23) the page is lane P's model: one thing's name and its description's first
    line; several (the Wide Core-X's Hrunting and Mandragora since 2026-11-19, m8-soma-mode.md 62) their names."""
    from . import soma_pickups_major as PM
    import soma_pickups as SP  # noqa: E402
    seed = SP.load(PK_SEED)
    aria = SP.aria_rom()
    gets, nm = SP.resolve_gets(seed, aria), SP.names(aria)
    k = [i for i, s in enumerate(seed["spots"]) if s.get("spot") == spot]
    things = gets[k[0]]
    adds = {}
    for t in things:
        for o, v in PM.expected_bytes(*t).items():
            adds[o] = adds.get(o, 0) + v
    lines = PM.box_model(things)[0]                    # lane P, round 4: the box's first page (its model,
    return things, lines, adds                          # tools/soma_pickups.py box_pages; m8-soma-pickups.md 23)


def given(t, want, r, tag, spot, bit, exp):
    """After the absorption: MARS's bit, the box, and his record changed by exactly the spot's thing (lane P's rule,
    m8-soma-pickups.md 10)."""
    from . import soma_pickups_major as PM
    rec0 = r.pop("_rec0")
    t.run(2)
    rec1 = bytes(t.mem(REC, 0x200))
    pk, text = PM.pk_state(t, r, "box")                  # lane P, round 4: the first page, read while it showed
    text = text or []
    skip = set(range(0x10 + 0x1E, 0x10 + 0x22))            # current HP and MP (the Core-X refills them)
    diff = {i: (rec1[i] - rec0[i]) & 0xFF for i in range(0x10, 0x200) if rec0[i] != rec1[i] and i not in skip}
    r[tag + "_given"] = {"major_bit": bool(t.read(MAJORS, 32) >> bit & 1), "text": text[:2],
                         "record_changed": {"+0x%X" % (i - 0x10): "%02x->%02x" % (rec0[i], rec1[i]) for i in diff}}
    want(r[tag + "_given"]["major_bit"], "%s: MARS's MajorLocations bit %d was not set", tag, bit)
    want(diff == exp[2], "%s: his record changed %r, wanted the spot's %r (%r)", tag, r[tag + "_given"]["record_changed"],
         {"+0x%X" % (i - 0x10): v for i, v in exp[2].items()}, exp[0])
    want(text[:2] == exp[1], "%s: the box said %r, wanted %r", tag, text[:2], exp[1])


def serris(t, want, r, out):
    exp = spot_thing("Serris")
    r["spot"] = exp[1]
    r["room"] = warp(t, 4, 26)
    want(r["room"] == [4, 42], "the warp did not reach Sector 4 room 42: %r", r["room"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)          # Malphas's double jump (the Quarantine Bay's, lane P)
    hold(t, "LEFT", 10)
    to_x(t, 2208)
    started = None
    for i in range(300):
        t.run(1)
        z = find(t, SERRIS)
        if z and z["pose"] not in (0x55, 0x56):
            started = i
            break
    r["started_after"] = started
    want(started is not None, "start: Serris did not come with him on the third platform: %r", find(t, SERRIS))
    me = {"hp": None}
    t.write(SOMA_HP, 16, 9999)          # m8 49: the fight measures what each does to the other, not his survival
    hh = {"steps": [], "last": None}
    b0, d0 = t.read(BOSS + 8, 16), t.read(SOUL_DEALT, 16)

    def head():
        soma_hits(t, me)
        s = watch_health(t, SERRIS, hh)
        if s is None or s["hp"] == 0 or s["pose"] in SERRIS_DYING:
            return None
        if s["st"] & 0x8000 or s["pr"] & 0x40:        # under the floor, or immune (its speed-boosting phase)
            return dict(s, x=-9999)
        return s

    took, throws = spear_bot(t, head, 9000, keep=SERRIS_PLATFORM)
    f = r["fight"] = {"frames": took, "throws": throws, "steps": hh["steps"],
                      "boss_hits": t.read(BOSS + 8, 16) - b0, "dealt": t.read(SOUL_DEALT, 16) - d0,
                      "his_falls": me.get("falls", []), "his_def": t.read(SOMA_DEF, 16), "at": list(pos(t))}
    t.shot(os.path.join(out, "serris-1-fight.png"))
    want(took is not None, "fight: Serris outlived 9,000 frames of his spears: %r", f)
    want(f["steps"] and all(st["took"] >= 4 for st in f["steps"][:-1]),
         "fight: a spear took less than 4 (the boss scale; Fusion's stun timer 17 wants more than 3): %r", f["steps"])
    want(f["steps"] and all(st["immune_after"] is not None for st in f["steps"][:-1]),
         "fight: Serris did not react to a hit (immune, its speed-boosting phase) as to a missile: %r", f["steps"])
    # the integration of round 3: since lane E's E10 a red soul takes the missile's figure (10) from any sprite, so the
    # steps above hold with Serris on boss.c's list or off it; boss.c's own count says the list took it
    want(f["steps"] and f["boss_hits"] >= len(f["steps"]),
         "fight: boss.c did not count his hits on Serris as a boss's (its list): %r", f)
    want(f["his_falls"], "fight: Serris never hurt him")
    if took is None:
        return
    shell = None
    for i in range(400):
        t.run(1)
        shell = find(t, SB_SHELL, True)
        if shell:
            break
    want(shell is not None, "core: the Speed Booster Core-X's shell did not come: %r", sprites(t))
    d1 = t.read(SOUL_DEALT, 16)
    took, throws = spear_bot(t, lambda: (find(t, SB_SHELL, True) if (find(t, SB_SHELL, True) or {}).get("hp")
                                         else None), 4000)
    c = r["core"] = {"frames": took, "throws": throws, "dealt": t.read(SOUL_DEALT, 16) - d1, "at": list(pos(t))}
    want(took is not None and c["dealt"] >= 50, "core: his spears did not break the shell (50): %r", c)
    if took is None:
        return
    rest = None
    for i in range(900):
        t.run(1)
        k = find(t, SB_CORE)
        if k and k["pose"] == POSE_RESTING:
            rest = k
            break
    r["rest"] = rest and [rest["x"], rest["y"]]
    want(rest is not None, "absorb: the core did not go to its target: %r", sprites(t))
    if rest is None:
        return
    # The core waits over the gap left of the third platform (the Serris blocks' place), 80 px over the platform's
    # top: from the platform's left end a jump to the left with the double jump, steered under it.
    to_x(t, SERRIS_PLATFORM[0])
    t.run(4)
    r["_rec0"] = bytes(t.mem(REC, 0x200))
    r["absorb"] = absorb_jump(t, rest["x"], "LEFT")
    want(r["absorb"]["absorbed_after"] is not None, "absorb: the jump did not reach the core: %r", r["absorb"])
    from . import soma_pickups_major as PM
    PM.box_cycle(t, MAJOR_SERRIS, os.path.join(out, "serris-2-box.png"), r, "box")
    given(t, want, r, "serris", "Serris", MAJOR_SERRIS, exp)
    r["free"] = free_after(t)
    want(r["free"], "absorb: after the box he does not move: %r", r["free"])


def free_after(t):
    """After the message: in play, and RIGHT (or LEFT) moves him. The x moved, or None."""
    t.run(30)
    for kk in ("RIGHT", "LEFT"):
        x0 = t.read(F_X, 16)
        hold(t, kk, 12)
        if t.read(F_MODE, 16) == 1 and abs(t.read(F_X, 16) - x0) >= 4:
            return [kk, t.read(F_X, 16) - x0]
    return None


ARIA_PLAYER = 0x0201325C                # Soma's player block in the castle (cvaos ewram unk_1325C)
BROADSWORD = 18                         # Aria's weapon 18 (class 1, heavy): the placement's Sector 2 room 9
VARIA, MEGA_X, MEGA_SHIELD, VARIA_SHELL = 0x46, 0x78, 0x4A, 0x60
MAJOR_MEGA = 9                          # MARS MajorLocation_MegaCoreX


def swing_bot(t, target, frames, reach=1024):
    """His weapon against a big flying boss: face target() (a sprite dict, or None once the fight is over) and swing
    (B, 3 frames in 12, as a player keeps swinging) while it is within reach sub-pixels. Returns frames taken or
    None."""
    for i in range(frames):
        tg = target()
        if tg is None:
            t.keys("none")
            return i
        x, y = pos(t)
        right = bool(t.read(F_DIR, 16) & 0x10)
        kk = "none"
        if (tg["x"] > x) != right:
            kk = "RIGHT" if tg["x"] > x else "LEFT"
        elif abs(tg["x"] - x) < reach and abs(tg["y"] - (y - 56)) < reach and i % 12 < 3:
            kk = "B"
        t.keys(kk)
        t.run(1)
    t.keys("none")
    return None




def heavy_spot(t, want, out):
    """Round 6's playtest batch (m8-soma-pickups.md 45; the lead, 2026-11-21: "Yes, charged swing only"): Mega-X takes
    only the charged swing, so tools/soma_logic.py asks for it, not a heavy weapon (round 4's rule, "Require a heavy
    weapon before Mega X", and round 5's walk through the rooms, m8-soma-pickups.md 29). The step wants the logic to
    find the charged swing before Mega-X and only there: at the Charge Core-X's spot, whose seed row gives
    ["special", "Charged Swing"] (B1, where MARS places the Charge Beam). Its taking there is soma-charge-pickup's (lane
    C); nothing is taken here (until round 6 this step took a heavy weapon at its tank spot)."""
    import soma_logic as SL
    import soma_pickups as SP
    seed = SP.load(os.environ.get("SOMA_BOSS_SEED") or PK_SEED)
    aria = SP.aria_rom()
    gets = SP.resolve_gets(seed, aria)
    res = {}
    try:
        logic = SL.check(seed, aria=aria)
        res["logic"] = [list(x) for x in logic["Mega Core-X"][1]]
    except SL.LogicError as e:
        res["logic"] = str(e)
    rows = [x[0] - 1 for x in res["logic"]] if isinstance(res["logic"], list) else []
    res["spots"] = [seed["spots"][k].get("spot") for k in rows]
    want(rows and res["spots"] == ["Charge Core-X"] and gets[rows[0]] == [SL.CHARGED_SWING],
         "place: tools/soma_logic.py does not find the charged swing at the Charge Core-X before Mega-X: %r", res)
    return res


def megax(t, want, r, out):
    exp = spot_thing("Mega Core-X")
    r["spot"] = exp[1]
    r["place"] = heavy_spot(t, want, out)
    r["room"] = warp(t, 6, 25)
    want(r["room"] == [6, 13], "the warp did not reach Sector 6 room 13: %r", r["room"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)          # Malphas's double jump (the Quarantine Bay's, lane P)
    r["weapon"] = {"record": t.read(REC + 0x10 + 0x0C, 8), "his_atk": t.read(0x030064D4, 16)}
    want(r["weapon"]["record"] == BROADSWORD, "his record does not wear the Broadsword: %r", r["weapon"])
    # From the left door's ledge (row 21) over the room's platforms (blocks 9-11, then 15-18, then 22-24): the
    # Varia Core-X comes when he is within 4 blocks of it either way (mf VariaSuitAbilityWaitingToSpawn).
    to_x(t, 350)
    came = None
    for x0, x1 in ((9, 11), (15, 18), (22, 24)):
        jump_to(t, x0 * 64 + 12, (x1 + 1) * 64 - 12)
        v = find(t, VARIA)
        if v and v["pose"] != 0x37:
            came = list(pos(t))
            break
    for i in range(120):
        v = find(t, VARIA)
        if came or (v and v["pose"] != 0x37):
            came = came or list(pos(t))
            break
        t.run(1)
    r["came_at"] = came
    want(came is not None, "start: the Varia Core-X did not come: %r", find(t, VARIA))
    me = {"hp": None}
    t.write(SOMA_HP, 16, 9999)
    hh = {"steps": [], "last": None}
    b0, w0, k0 = t.read(BOSS + 8, 16), t.read(0x03006066, 16), t.read(0x03006069, 8)
    a0 = t.read(FX_ANY_WEAPON, 16)

    def body():
        soma_hits(t, me)
        s = watch_health(t, MEGA_X, hh, True)
        if s is None:
            hh["last"] = None
        return None if s is None or s["hp"] == 0 else s

    for i in range(200):                    # it grows to its size first (mf VariaSuitAbilitySpawning)
        m = find(t, MEGA_X, True)
        if m and m["st"] & 0x8000 == 0:
            break
        t.run(1)
    with charged(t):            # (lane C, 2026-11-21: his charged swings; the bot's B lets a full charge go)
        took = swing_bot(t, body, 9000)
    f = r["fight"] = {"frames": took, "steps": hh["steps"], "boss_hits": t.read(BOSS + 8, 16) - b0,
                      "swing_dealt": t.read(0x03006066, 16) - w0, "kills": t.read(0x03006069, 8) - k0,
                      "his_falls": me.get("falls", []), "at": list(pos(t)),
                      "any_weapon_hits": t.read(FX_ANY_WEAPON, 16) - a0}
    t.shot(os.path.join(out, "megax-1-fight.png"))
    want(took is not None, "fight: Mega-X outlived 9,000 frames of his heavy swings: %r", f)
    want(f["steps"] and all(st["took"] >= 4 for st in f["steps"][:-1]),
         "fight: a heavy swing took less than 4 (the boss scale): %r", f["steps"])
    want(f["steps"] and all(st["immune_after"] is not None for st in f["steps"][:-1]),
         "fight: Mega-X did not react to a hit (immune for 60 frames) as to a charged shot: %r", f["steps"])
    want(f["his_falls"], "fight: Mega-X and its shields never hurt him")
    # B5 (round 4): the heavy weapon's own rule (soma.c swing_hit: a heavy weapon is a charged beam) makes these hits;
    # since m8-soma-mode.md 58 any weapon also hurts Mega-X (boss.c boss_any_weapon, counted at Fx +2), so without this
    # the fight would pass with the heavy rule broken (SOMA_MUT_HEAVY_BEAM: the Broadsword a plain beam)
    want(f["any_weapon_hits"] == 0 and f["steps"],
         "fight: his Broadsword hurt Mega-X only by the any-weapon rule, not as a heavy weapon (a charged beam): %r", f)
    if took is None:
        return
    shell = None
    for i in range(600):
        t.run(1)
        shell = find(t, VARIA_SHELL, True)
        if shell and not shell["st"] & 0x8000:
            break
        shell = None
    want(shell is not None, "core: the Varia Core-X's shell did not open to his attacks: %r", sprites(t))
    d1, hs = t.read(SOUL_DEALT, 16), {"steps": [], "last": None}
    took, throws = spear_bot(t, lambda: ((lambda s: None if s is None or s["hp"] == 0 else
                                          (dict(s, x=-9999) if s["pr"] & 0x40 else s))
                                         (watch_health(t, VARIA_SHELL, hs, True))),
                             9000)
    c = r["core"] = {"frames": took, "throws": throws, "dealt": t.read(SOUL_DEALT, 16) - d1, "steps": len(hs["steps"]),
                     "at": list(pos(t))}
    want(took is not None and c["dealt"] >= 180, "core: his spears did not break the shell (180): %r", c)
    if took is None:
        return
    rest = None
    for i in range(900):
        t.run(1)
        k = find(t, VARIA)
        if k and k["pose"] == POSE_RESTING:
            rest = k
            break
    r["rest"] = rest and [rest["x"], rest["y"]]
    want(rest is not None, "absorb: the core did not go to its target: %r", sprites(t))
    if rest is None:
        return
    # Under it: the middle block (15-18, row 21, its top at y 1344) is the floor below the target, 64 px over the pit's
    # floor: from beside it a jump and the double jump onto it; then from under the core a jump with the double jump.
    r["onto"] = onto_block(t, 15, 18, 1344)
    want(r["onto"]["y"] == 1343, "absorb: he did not get onto the block under the core: %r", r["onto"])
    walk_under(t, rest["x"])
    r["_rec0"] = bytes(t.mem(REC, 0x200))
    r["absorb"] = absorb_jump(t, rest["x"], None)
    want(r["absorb"]["absorbed_after"] is not None, "absorb: the jump did not reach the core: %r", r["absorb"])
    from . import soma_pickups_major as PM
    PM.box_cycle(t, MAJOR_MEGA, os.path.join(out, "megax-2-box.png"), r, "box")
    given(t, want, r, "megax", "Mega-X", MAJOR_MEGA, exp)
    r["free"] = free_after(t)
    want(r["free"], "absorb: after the box he does not move: %r", r["free"])


megax.weapon = BROADSWORD

SCIENTIST, WIDE_CORE, WIDE_EYE = 0x53, 0x57, 0x55
MAJOR_WIDE = 0xC                        # MARS MajorLocation_WideCoreX
WIDE_PIT = (192, 959)                   # room 3/25's lower floor (blocks 3-14, row 21's top at y 1344)


def wide(t, want, r, out):
    exp = spot_thing("Wide Core-X")
    r["spot"] = exp[1]
    r["room"] = warp(t, 3, 50)
    want(r["room"] == [3, 25], "the warp did not reach Sector 3 room 25: %r", r["room"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)          # Malphas's double jump (the Quarantine Bay's, lane P)
    hold(t, "LEFT", 200)                # from the right door down the ledges into the room's lower part
    to_x(t, 640)
    sc = find(t, SCIENTIST)
    want(sc is not None and pos(t)[1] == 1343, "the scientist is not there, or he is not on its floor: %r %r", sc,
         pos(t))
    # mf scientist.c: hit (its stun timer 5 or more), the scientist turns, then becomes the Wide Core-X.
    formed = None
    for i in range(400):
        hold(t, "B" if i % 12 < 3 else "none", 1)
        if find(t, WIDE_CORE):
            formed = i
            break
    r["formed_after"] = formed
    want(formed is not None, "start: his swing did not turn the scientist into the Wide Core-X: %r", sprites(t))
    if formed is None:
        return
    me = {"hp": None}
    t.write(SOMA_HP, 16, 9999)
    hh = {"steps": [], "last": None}
    b0, d0 = t.read(BOSS + 8, 16), t.read(SOUL_DEALT, 16)

    def eye():
        soma_hits(t, me)
        e = watch_health(t, WIDE_EYE, hh, True)
        if e is None or e["hp"] == 0:
            return None if (e is None and hh["last"] is not None) or (e and e["hp"] == 0) else dict(
                find(t, WIDE_CORE) or {"i": 99, "x": -9999, "y": 0}, x=-9999)
        if e["st"] & 0x8000:                        # closed: projectiles pass it
            return dict(e, x=-9999) if abs(e["x"] - pos(t)[0]) >= 120 else e
        return e

    took, throws = spear_bot(t, eye, 9000, room=WIDE_PIT)
    f = r["fight"] = {"frames": took, "throws": throws, "steps": hh["steps"], "boss_hits": t.read(BOSS + 8, 16) - b0,
                      "dealt": t.read(SOUL_DEALT, 16) - d0, "his_falls": me.get("falls", []), "at": list(pos(t))}
    t.shot(os.path.join(out, "wide-1-fight.png"))
    want(took is not None, "fight: the eye outlived 9,000 frames of his spears: %r", dict(f, steps=len(f["steps"])))
    want(f["dealt"] >= 150 and all(st["took"] >= 4 for st in f["steps"][:-1]),
         "fight: the eye did not take 150 by spears on the boss scale: %r", f)
    # the integration of round 3: with lane E's E10 the spears take 10 a hit on either scale; boss.c's own count says
    # the eye was on the boss scale
    want(f["steps"] and f["boss_hits"] >= len(f["steps"]),
         "fight: boss.c did not count his hits on the eye as a boss's: %r", dict(f, steps=len(f["steps"])))
    want(f["his_falls"], "fight: the Wide Core-X never hurt him")
    if took is None:
        return
    rest = None
    for i in range(900):
        t.run(1)
        k = find(t, WIDE_CORE)
        if k and k["pose"] == POSE_RESTING:
            rest = k
            break
    r["rest"] = rest and [rest["x"], rest["y"]]
    want(rest is not None, "absorb: the core did not go to its target: %r", sprites(t))
    if rest is None:
        return
    walk_under(t, rest["x"])
    r["_rec0"] = bytes(t.mem(REC, 0x200))
    r["absorb"] = absorb_jump(t, rest["x"], None)
    want(r["absorb"]["absorbed_after"] is not None, "absorb: the jump did not reach the core: %r", r["absorb"])
    from . import soma_pickups_major as PM
    PM.box_cycle(t, MAJOR_WIDE, os.path.join(out, "wide-2-box.png"), r, "box")
    given(t, want, r, "wide", "Wide Core-X", MAJOR_WIDE, exp)
    r["pad"] = boiler_pad(t)
    want(r["pad"]["taken"] is None or r["pad"]["closed"] is not None,
         "absorb: the boiler pad took him and its message did not close: %r", r["pad"])
    r["free"] = free_after(t)
    want(r["free"], "absorb: after the box he does not move: %r", r["free"])


BOILER_PAD = 0x66                       # mf PSPRITE_BOILER_CONTROL_PAD (Sector 3 room 25, under the core's target)
P_NAV_PAD = 0x36                        # mf SPOSE_ON_NAVIGATION_PAD
BANNER = 0x21                           # mf PSPRITE_MESSAGE_BANNER


def boiler_pad(t, wait=60):
    """Lane PB, batch 14: after the Wide Core-X's box, with no key: the boiler's control pad under the core's target
    takes a hero standing still on it (mf misc_pad.c: Fusion's pose 0x36) once the core is gone and the meltdown can be
    stopped, and its message (the cooling unit) follows, as for Samus. Waits `wait` frames for that; if it takes him,
    A every 40 frames until the message is gone. Facts: the frames he was taken, the banner seen, closed; the pad there."""
    res = {"pad": any(s["id"] == BOILER_PAD for s in sprites(t)), "taken": None, "banner": None, "closed": None}
    for f in range(wait + 900):
        if res["taken"] is None and t.read(F_POSE, 8) == P_NAV_PAD:
            res["taken"] = f
        up = any(s["id"] == BANNER for s in sprites(t))
        if up and res["banner"] is None and res["taken"] is not None:
            res["banner"] = f
        if res["banner"] is not None and not up:
            res["closed"] = f
            break
        if res["taken"] is None and f >= wait:
            break
        t.keys("A" if res["banner"] is not None and f % 40 == 20 else "none")
        t.run(1)
    t.keys("none")
    return res


# ---------------------------------------------------------------- round 4 (m8-soma-bosses.md 9): Yakuza and Nettori

YAKUZA, YAKUZA_PART, SJ_CORE, SJ_SHELL = 0x51, 0x64, 0x47, 0x61
Y_WINDOW = (0x31, 0x32, 0x1B, 0x1C)     # mf yakuza.c: opening its mouth, opened (immune again from 0x1D)
Y_PHASE2 = (0x23, 0x24)                 # its second phase: legless, bouncing on the floor
Y_FLOOR = (128, 1088)                   # room 0/86's arena floor: blocks 2-16, row 31 (feet at y 1983)
MAJOR_YAKUZA = 14                       # MARS MajorLocation_Yakuza
NETTORI, PLASMA_CORE, PLASMA_EYE = 0x54, 0x58, 0x57
MAJOR_NETTORI = 15                      # MARS MajorLocation_Nettori
NETTORI_PILLAR = (1010, 1279)           # room 2/22: the two-block pillar before Nettori (blocks 15-16, row 20)


# A hit of more than 3 sets a sprite's stun timer to 17 (mf ProjecileDealDamage), one of 3 to 9. Fusion counts it down
# once a frame in SpriteUpdate (mf sprite.c, read); the frame after a hit of his reads 16 or, at times in the same
# fight, 15 (measured in phase 1 of soma-boss-yakuza under different timings; a hit of 3 reads 8 or 7 the same way).
# Round 4's integration (m8-soma-mode.md 65.5): 15 when no lag frame falls between his hit and the read.
STUN17 = (15, 16)


def his_hit(t):
    """What one landed heavy swing of his takes from a boss: his ATK (combat.c struct Bal +0) over the boss scale."""
    return t.read(0x030064D4, 16) // numbers_k("BOSS_DMG_OUT_K")


def step_watch(t, sid, rec, extra=None):
    """Each fall of the sprite's health: what it took, the stun timer the frame after (Fusion's ProjecileDealDamage
    gives 17 to a hit of more than 3, 9 to one of 3, so 16 or 8 is read the frame after), and extra() of that frame
    (a reaction). Returns the sprite or None."""
    s = find(t, sid)
    if s is None:
        return None
    p = rec.get("pending")
    if p is not None:
        p["isft_after"] = s["isft"]
        if extra:
            p["reaction"] = extra(s)
        rec["pending"] = None
    if rec.get("last") is not None and s["hp"] < rec["last"]:
        st = {"took": rec["last"] - s["hp"], "f": t.frame(), "pose": s["pose"]}
        rec["steps"].append(st)
        rec["pending"] = st
    rec["last"] = s["hp"]
    return s


def yakuza_eye_open(t):
    """Yakuza's eye (its part 0x64, room slot 0) drawn: mf YakuzaPartEyeIdle shows it when the primary's stun timer
    is 16, the answer to a hit of more than 3 (otherwise only at random in its idle poses 7 and 9)."""
    e = find(t, YAKUZA_PART, True, slot0=0)
    return bool(e and not e["st"] & 4)


def yakuza2_bot(t, target, frames):
    """Yakuza's second phase (mf YakuzaPhase2, read; measured): it bounces, rising spun and immune (its box 2 blocks
    each way), then falls hittable (its box 2 blocks over its middle, 1 under and 1 each side) toward the hero at its
    bounce, 1 to 16 sub-pixels a frame across; it bounces at the floor (its middle 127 over his feet) or, at random,
    from up to 5 blocks over it. His standing heavy swing's box comes live 4 frames after B and reaches about 230 over
    his feet, so a hit wants it falling below about 1,690 (his feet 1,983) with the blade already out. He stands,
    faces it, and presses B (a fresh press, not during a swing) as it falls toward that window: its middle less than
    420 over his feet, in front of him within 160 across where it will be 5 frames on; the blade is out for the 16
    frames after. Far from it, he walks closer. Returns the frames taken or None. (Until round 4's grab step the bot
    swung only once it was low; the step moved the fight's timing and that bot then went 4,000 frames without a hit:
    m8-soma-bosses.md 9.10.)"""
    prev = None
    for i in range(frames):
        tg = target()
        if tg is None:
            t.keys("none")
            return i
        x, y = pos(t)
        right = bool(t.read(F_DIR, 16) & 0x10)
        vx = tg["x"] - prev["x"] if prev else 0
        falling = prev is not None and tg["y"] > prev["y"]
        prev = tg
        ahead = tg["x"] + 5 * vx - x
        swinging = t.read(0x03006000 + 0x1A, 8)          # SomaState +0x1A: attack frames left
        kk = []
        if swinging:
            pass
        elif (ahead > 0) != right and abs(ahead) > 24:
            kk.append("RIGHT" if ahead > 0 else "LEFT")
        elif not tg["pr"] & 0x40 and falling and abs(ahead) < 160 and y - tg["y"] < 420:
            if i % 2 == 0:
                kk.append("B")
        elif abs(tg["x"] - x) > 260 and not falling:
            kk.append("RIGHT" if tg["x"] > x else "LEFT")
        t.keys("+".join(kk) or "none")
        t.run(1)
    t.keys("none")
    return None


YG = 0x030066E8                         # soma.c struct Yg (m8-soma-mode.md 65.12): +0 held, +1 grabs, +2 wiggled free, +3 slams, +4 count
F_INV = 0x03001249                      # mf gSamusData.invincibilityTimer
P_GRABBED_Y = 0x40                      # mf SPOSE_GRABBED_BY_YAKUZA
Y_HELD = (0x28, 0x2A, 0x2C, 0x2E)       # mf yakuza.c: grabbed, pulling up, holding high, slamming
Y_LETGO = (0x2F, 0x30)                  # releasing


def wiggle(i, every=4):
    """Fusion's escape from Yakuza (mf SamusGrabbedByYakuza): LEFT and RIGHT pressed in turn, one every `every`."""
    return ("LEFT" if (i // every) % 2 else "RIGHT") if i % every == 0 else "none"


def yakuza_grabbed(t, frames=1500):
    """Under Yakuza with A (a jump every 30 frames) until its legs grab: Yakuza's own grab poses (0x27, then 0x28), or
    the request dropped by his unit (SomaState +0x3A dropped requests, +0x3B the last: 0x40), where Yakuza goes 0x27,
    0x28 and 0x2F inside one sprite update. The frames taken or None."""
    d0 = t.read(SOMA_DROPPED, 8)
    for i in range(frames):
        y = find(t, YAKUZA)
        if (y and y["pose"] in (0x27, 0x28)) or (t.read(SOMA_DROPPED, 8) != d0
                                               and t.read(SOMA_DROPPED + 1, 8) == P_GRABBED_Y):
            t.keys("none")
            return i
        x = pos(t)[0]
        kk = []
        if y and abs(y["x"] - x) > 8:
            kk.append("RIGHT" if y["x"] > x else "LEFT")
        elif i % 30 < 12:
            kk.append("A")
        t.keys("+".join(kk) or "none")
        t.run(1)
    t.keys("none")
    return None


def yakuza_hold(t, keys, frames):
    """Held by Yakuza: keys(i) each frame for up to `frames` while Fusion's pose is GRABBED_BY_YAKUZA. Each frame: his
    place against Yakuza's (its x, 3 blocks, 192, under it: mf YakuzaUpdateGrabbedSamus) and Yakuza's poses; the frame
    he was let go, with the invincibility, his HP and Yakuza's pose the frame after."""
    h = {"held": 0, "off": [], "poses": [], "hp0": t.read(SOMA_HP, 16), "top": 9999}
    y = find(t, YAKUZA)
    for i in range(frames):
        y0 = y                          # it writes his place, then moves itself: its place the frame before
        t.keys(keys(i))
        t.run(1)
        y = find(t, YAKUZA)
        if y and (not h["poses"] or h["poses"][-1] != "%02X" % y["pose"]):
            h["poses"].append("%02X" % y["pose"])
        x, my = pos(t)
        if t.read(F_POSE, 8) != P_GRABBED_Y:
            hp1 = t.read(SOMA_HP, 16)
            t.keys("none")
            t.run(1)
            y = find(t, YAKUZA)
            h.update(freed_at=i, inv=t.read(F_INV, 8), hp_before=h.get("hp_held"), hp_at=hp1,
                     hp_after=t.read(SOMA_HP, 16), yakuza_after=y["pose"] if y else None, at=[x, my])
            return h
        h["hp_held"] = t.read(SOMA_HP, 16)
        h["held"] += 1
        h["top"] = min(h["top"], my)
        if y0 and (x != y0["x"] or my != y0["y"] + 192) and len(h["off"]) < 6:
            h["off"].append([i, x, my, y0["x"], y0["y"]])
    t.keys("none")
    h["freed_at"] = None
    return h


def yakuza_grab(t, want, r):
    """Step grab (the lead, 2026-11-19: "Hold, wiggle free"; m8-soma-bosses.md 9.10). Grabbed once and wiggled free as
    Samus (presses every 4 frames: she is let go 61 frames after the grab, measured), then grabbed again and left:
    lifted, held high and slammed as Samus (336 frames, 150 energy and a hurt). Under SOMA_MUT_YAKUZA_GRAB_DROP his
    unit drops the request and Yakuza lets go at once."""
    g = r["grab"] = {"yg0": list(t.mem(YG, 4))}
    g["grabbed_after"] = yakuza_grabbed(t)
    want(g["grabbed_after"] is not None, "grab: Yakuza's legs did not grab him in 1,500 frames: %r", find(t, YAKUZA))
    if g["grabbed_after"] is None:
        return
    w = g["wiggle"] = yakuza_hold(t, wiggle, 200)
    want(w["held"] >= 30 and "2A" in w["poses"] and not w["off"],
         "grab: Yakuza did not hold him (Fusion's pose 0x40 kept, his place under its own) and lift him: %r", w)
    want(w["freed_at"] is not None and 50 <= w["freed_at"] <= 70,
         "grab: his wiggle (a press every 4 frames) did not free him as Samus's does (61 frames): %r", w)
    want(w.get("inv", 0) >= 45 and w.get("yakuza_after") in Y_LETGO,
         "grab: freed without Samus's 48 frames of invincibility, or Yakuza did not let go: %r", w)
    for i in range(400):                 # it lets go (0x2F, 0x30), lands (9, 0xA) and grabs again from pose 1 on
        t.run(1)
        y = find(t, YAKUZA)
        if y and y["pose"] not in Y_LETGO + (9, 0x0A):
            break
    g["regrabbed_after"] = yakuza_grabbed(t)
    want(g["regrabbed_after"] is not None, "grab: no second grab: %r", find(t, YAKUZA))
    if g["regrabbed_after"] is None:
        return
    s = g["slam"] = yakuza_hold(t, lambda i: "none", 600)
    yg = g["yg"] = list(t.mem(YG, 4))
    want(s["freed_at"] is not None and s["held"] >= 300 and all(p in s["poses"] for p in ("2A", "2C", "2E"))
         and not s["off"], "grab: left alone, Yakuza did not lift, hold and slam him as Samus (336 frames): %r", s)
    want((s.get("hp_before") or 0) - s.get("hp_at", 0) >= 30 and s.get("at", [0, 0])[1] > s["top"] + 600,
         "grab: the slam did not hurt him at the floor: %r", s)
    want(yg[1] - g["yg0"][1] == 2 and yg[2] - g["yg0"][2] == 1 and yg[3] - g["yg0"][3] == 1 and yg[0] == 0,
         "grab: soma.c struct Yg does not read two grabs, one wiggle, one slam: %r", g)
    if s["freed_at"] is not None:
        yakuza_slam(t, want, g, s)


SOMA_S = 0x03006000                     # soma.c struct SomaState
B6 = 0x03006F80                         # boss.c struct B6 (round 6's batch): +3 slamT, +4 slams, +5 control given back,
                                        # +6 u16 the slam's cost, +8 u16 its raw energy
SOMA_KNOCK, SOMA_KK = 0x03006003, 0x0300603E     # SomaState +3 (0xFF, 0xFE: an air knockback), +0x3E (4: its landing)
BAL_DEF = 0x030064D6                    # combat.c struct Bal +2: his DEF
YAKUZA_SLAM = 5 * 30                    # mf SpriteUtilTakeDamageFromYakuzaSlamming: 5 x Yakuza's damage (30); Samus 150
SLAM_HURT = 19                          # measured (Samus): Yakuza's letting go to her mid-air pose (her control)
SLAM_REGRAB_SAMUS = 317                 # measured (Samus, left alone): Yakuza's letting go to its next grab of her


def yakuza_slam(t, want, g, s):
    """Step slam (round 6's batch, m8-soma-bosses.md 12.4; the lead, 2026-11-21: "The Yakuza slam didn't seem to do
    damage, also I kinda got stunlocked and instantly got grabbed again after being slammed ... Compare to Fusion").
    Measured with Samus: the slam takes 150 energy (5 x Yakuza's 30, against 30 for its touch), her hurt pose throws
    her 27 px and her control comes back 19 frames after Yakuza lets go, her invincibility then 47 (48 held through the
    pose). Here, from yakuza_hold's frame after the letting go: his cost of the slam is the boss rule's for 150 (2 x 150
    - DEF, as Yakuza's touch and fire), his knockback ends (his control) by frame 21 with no landing lock, Fusion's
    invincibility then 45 or more; then (the second small batch, 12.9; the lead: "Yakuza grab: Match to Fusion") left
    alone where it threw him he is not grabbed again before frame 317 (Samus's, measured), his box taking her height
    while Yakuza can grab (struct B6 +0x16). Mutation slam (SOMA_MUT_YAKUZA_SLAM_OLD): the slam on the drain's rule
    (about 48) and Aria's knockback (control back 56 frames after, measured). Mutation reach
    (SOMA_MUT_YAKUZA_REACH_OWN: his own 28 px box for its grab): grabbed again 83 frames after."""
    b6 = list(t.mem(B6, 0x0A))
    sl = g["slam_r6"] = {"b6": b6, "cost": b6[6] | b6[7] << 8, "raw": b6[8] | b6[9] << 8, "def": t.read(BAL_DEF, 16),
                         "hp_fall": (s.get("hp_before") or 0) - s.get("hp_at", 0)}
    sl["rule"] = 2 * YAKUZA_SLAM - sl["def"]
    ctl = None
    for i in range(2, 80):              # (yakuza_hold returned one frame after the letting go)
        if t.read(SOMA_KNOCK, 8) == 0:
            ctl = i
            break
        t.run(1)
    sl.update(control_at=ctl, inv=t.read(F_INV, 8), kk=t.read(SOMA_KK, 8), at=list(pos(t)))
    want(sl["raw"] == YAKUZA_SLAM and sl["cost"] == sl["rule"] and sl["hp_fall"] >= sl["rule"],
         "slam: it did not cost him the boss rule's 2 x 150 - DEF (as Yakuza's other hits): %r", sl)
    want(ctl is not None and ctl <= SLAM_HURT + 2 and sl["inv"] >= 45,
         "slam: his control did not come back as Samus's (19 frames after, 48 frames of invincibility): %r", sl)
    # (the second small batch, 12.9; the lead: "Yakuza grab: Match to Fusion"): left where the slam threw him, Samus is
    # grabbed again 317 frames after the letting go (measured); he not sooner. Before, his 28 px box was caught 83 on.
    regrab, tall0 = None, t.read(B6 + 0x16, 16)
    t.keys("none")
    for i in range(ctl or 0, SLAM_REGRAB_SAMUS):
        t.run(1)
        if t.read(F_POSE, 8) == P_GRABBED_Y:
            regrab = i
            break
    sl.update(regrabbed=regrab, at_end=list(pos(t)), tall_frames=t.read(B6 + 0x16, 16) - tall0)
    want(regrab is None and sl["tall_frames"] > 0,
         "slam: left alone he was grabbed again %r frames after the slam, sooner than Samus (317): %r", regrab, sl)
    if regrab is not None:              # (wiggle free, so that the steps after this one start as before)
        yakuza_hold(t, wiggle, 200)


def yakuza(t, want, r, out):
    exp = spot_thing("Yakuza")
    r["spot"] = exp[1]
    r["room"] = warp(t, 0, 3)
    want(r["room"] == [0, 86], "the warp did not reach Main Deck room 86: %r", r["room"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)          # Malphas's double jump (the Quarantine Bay's, lane P)
    r["weapon"] = {"record": t.read(REC + 0x10 + 0x0C, 8), "his_atk": t.read(0x030064D4, 16)}
    want(r["weapon"]["record"] == BROADSWORD, "his record does not wear the Broadsword: %r", r["weapon"])
    hold(t, "LEFT", 150)                # from door 3 down the ledges to the arena's floor
    r["floor"] = list(pos(t))
    want(r["floor"][1] == 1983, "he did not reach the arena's floor (y 1983): %r", r["floor"])
    came = None
    for i in range(300):                # mf YakuzaWaitingToAppear: the hero below 28 blocks
        y = find(t, YAKUZA)
        if y and y["pose"] not in (0x37, 0x38):
            came = i
            break
        t.run(1)
    r["came_after"] = came
    want(came is not None, "start: Yakuza did not come: %r", find(t, YAKUZA))
    if came is None:
        return
    dmg = his_hit(t)
    t.write(SOMA_HP, 16, 9999)          # m8 49: the fight measures what each does to the other, not his survival
    yakuza_grab(t, want, r)
    t.write(SOMA_HP, 16, 9999)
    me, hh = {"hp": None}, {"steps": [], "last": None}
    b0, d0 = t.read(BOSS + 8, 16), t.read(SOMA_DROPPED, 16) & 0xFF
    # Phase 1: Yakuza clings to the ceiling and opens its mouth (not immune from pose 0x31 to 0x1D) about 100 px over
    # his head; Samus shoots up into it (measured: her missile 10, stun timer 16 after, about seven a mouth). His way:
    # under it, a jump, the double jump at its top and a heavy swing over his head. It ends when the health is under
    # half (500) as a mouth closes (mf YakuzaOpeningMouth case 6), so the health is set to two of his hits over that.
    jump_t, cross, cross_r, set1, phase2 = -1, 0, False, False, None
    chg = charged(t)                # lane C, 2026-11-21: Yakuza is charge-weak: his charged swings (B held, let go)
    chg.__enter__()
    for i in range(6000):
        soma_hits(t, me)
        y = step_watch(t, YAKUZA, hh, lambda s: yakuza_eye_open(t))
        if y is None:
            break
        if y["pose"] in Y_PHASE2:
            phase2 = i
            break
        win = y["pose"] in Y_WINDOW and not y["pr"] & 0x40
        if win and not set1:
            # (lane C, 2026-11-21: his hits are charged swings now, worth LEAD_MULT ordinary ones: two of them)
            t.write(SPRITES + y["i"] * 0x38 + 0x14, 16, 500 + 2 * dmg * LEAD_MULT - 1)
            hh["last"], set1 = 500 + 2 * dmg * LEAD_MULT - 1, True
        x = pos(t)[0]
        kk = []
        if t.read(F_POSE, 8) == P_GRABBED_Y:    # caught by its legs after all: wiggle free (step grab's rule)
            jump_t, cross = -1, 0
            kk.append(wiggle(i))
        elif jump_t >= 0:
            jump_t += 1
            if abs(y["x"] - x) > 16:
                kk.append("RIGHT" if y["x"] > x else "LEFT")
            if jump_t < 14 or 18 <= jump_t < 34:
                kk.append("A")
            if 20 <= jump_t < 25:
                kk.append("B")
            if jump_t > 30 and t.read(0x03006002, 8):
                jump_t = -1
        elif win:
            if abs(y["x"] - x) > 16:
                kk.append("RIGHT" if y["x"] > x else "LEFT")
            elif t.read(0x03006002, 8):
                jump_t = 0
                kk.append("A")
        elif cross:
            cross -= 1
            kk.append("RIGHT" if cross_r else "LEFT")
        elif abs(y["x"] - x) < 192:     # keep out from under it: its grab (below) and its legs
            if x < Y_FLOOR[0] + 96 or x > Y_FLOOR[1] - 96:
                cross, cross_r = 90, x < 600
            else:
                kk.append("LEFT" if y["x"] > x else "RIGHT")
        t.keys("+".join(kk) or "none")
        t.run(1)
    chg.__exit__()
    t.keys("none")
    r["phase1_charged"] = {"lets": chg.lets, "count": t.read(0x03006E60, 8), "swings": t.read(0x03006E66, 8)}
    p1 = r["phase1"] = {"frames": phase2, "steps": hh["steps"], "boss_hits": t.read(BOSS + 8, 16) - b0,
                        "his_hit": dmg, "his_falls": me.get("falls", [])[:12],
                        "grabs_dropped": ((t.read(SOMA_DROPPED, 16) & 0xFF) - d0) & 0xFF}
    t.shot(os.path.join(out, "yakuza-1-phase1.png"))
    want(phase2 is not None, "phase 1: Yakuza did not lose its legs within 6,000 frames of his jumps: %r", p1)
    want(len(p1["steps"]) >= 2 and all(st["took"] >= 4 and st.get("isft_after") in STUN17 for st in p1["steps"]),
         "phase 1: a hit took less than 4 or did not set the stun timer 17 (the boss scale): %r", p1["steps"])
    want(p1["steps"] and all(st.get("reaction") for st in p1["steps"]),
         "phase 1: Yakuza's eye did not open at a hit, as at Samus's missile: %r", p1["steps"])
    want(p1["boss_hits"] >= len(p1["steps"]), "phase 1: boss.c did not count his hits as a boss's: %r", p1)
    want(p1["his_falls"], "phase 1: Yakuza never hurt him")
    if phase2 is None:
        return
    # Phase 2: legless, it bounces on the floor, spinning (immune) as it rises; he swings at it as it comes down. Its
    # health (500 now) is set to two of his hits.
    y = find(t, YAKUZA)
    t.write(SPRITES + y["i"] * 0x38 + 0x14, 16, 2 * dmg)
    h2 = {"steps": [], "last": 2 * dmg}
    b1 = t.read(BOSS + 8, 16)

    def body():
        soma_hits(t, me)
        s = step_watch(t, YAKUZA, h2)
        if s is None or s["hp"] == 0 or s["pose"] not in Y_PHASE2:
            return None
        return s

    with charged(t):            # (lane C, 2026-11-21: his charged swings; the bot's B lets a full charge go)
        took = yakuza2_bot(t, body, 4000)
    p2 = r["phase2"] = {"frames": took, "steps": h2["steps"], "boss_hits": t.read(BOSS + 8, 16) - b1,
                        "pose": "%02X" % ((find(t, YAKUZA) or {}).get("pose") or 0)}
    t.shot(os.path.join(out, "yakuza-2-phase2.png"))
    # dead: mf YakuzaPhase2DyingInit puts its health back to 1 for its death (poses 0x47-0x4A), then the Core-X
    want(took is not None and (int(p2["pose"], 16) in (0x47, 0x48, 0x49, 0x4A) or find(t, SJ_CORE) is not None),
         "phase 2: Yakuza outlived 4,000 frames of his swings: %r", p2)
    want(p2["steps"] and all(st["took"] >= 4 and st.get("isft_after") in STUN17 for st in p2["steps"][:-1]),
         "phase 2: a hit took less than 4 or did not set the stun timer 17: %r", p2["steps"])
    want(p2["boss_hits"] >= len(p2["steps"]), "phase 2: boss.c did not count his hits as a boss's: %r", p2)
    # Its Core-X: the Space Jump core (0x47) in its shell (secondary 0x61, 240 HP, weak to missiles); his spears. The
    # shell's health is set to three spears (30): Mega-X's shell (180) showed the spears' rate on a full one.
    shell = None
    for i in range(900):
        t.run(1)
        shell = find(t, SJ_SHELL, True)
        if shell and not shell["st"] & 0x8000:
            break
        shell = None
    want(shell is not None, "core: the Space Jump Core-X's shell did not come: %r", sprites(t))
    if shell is None:
        return
    t.write(SPRITES + shell["i"] * 0x38 + 0x14, 16, 30)
    d1, hs = t.read(SOUL_DEALT, 16), {"steps": [], "last": None}
    took, throws = spear_bot(t, lambda: ((lambda s: None if s is None or s["hp"] == 0 else
                                          (dict(s, x=-9999) if s["pr"] & 0x40 else s))
                                         (watch_health(t, SJ_SHELL, hs, True))), 6000, room=Y_FLOOR)
    c = r["core"] = {"frames": took, "throws": throws, "dealt": t.read(SOUL_DEALT, 16) - d1, "at": list(pos(t))}
    want(took is not None and c["dealt"] >= 30, "core: his spears did not break the shell: %r", c)
    if took is None:
        return
    rest = None
    for i in range(900):
        t.run(1)
        k = find(t, SJ_CORE)
        if k and k["pose"] == POSE_RESTING:
            rest = k
            break
    r["rest"] = rest and [rest["x"], rest["y"]]
    want(rest is not None, "absorb: the core did not go to its target: %r", sprites(t))
    if rest is None:
        return
    walk_under(t, rest["x"])
    r["_rec0"] = bytes(t.mem(REC, 0x200))
    r["absorb"] = absorb_jump(t, rest["x"], None)
    want(r["absorb"]["absorbed_after"] is not None, "absorb: the jump did not reach the core: %r", r["absorb"])
    from . import soma_pickups_major as PM
    PM.box_cycle(t, MAJOR_YAKUZA, os.path.join(out, "yakuza-3-box.png"), r, "box")
    given(t, want, r, "yakuza", "Yakuza", MAJOR_YAKUZA, exp)
    r["free"] = free_after(t)
    want(r["free"], "absorb: after the box he does not move: %r", r["free"])


yakuza.weapon = BROADSWORD


def nettori(t, want, r, out):
    exp = spot_thing("Nettori")
    r["spot"] = exp[1]
    r["room"] = warp(t, 2, 51)
    want(r["room"] == [2, 22], "the warp did not reach Sector 2 room 22: %r", r["room"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)          # Malphas's double jump (the Quarantine Bay's, lane P)
    r["weapon"] = {"record": t.read(REC + 0x10 + 0x0C, 8), "his_atk": t.read(0x030064D4, 16)}
    want(r["weapon"]["record"] == BROADSWORD, "his record does not wear the Broadsword: %r", r["weapon"])
    hold(t, "RIGHT", 40)                # from door 51 down the shaft onto the hall's first pillar
    t.run(60)
    r["first_pillar"] = list(pos(t))
    # The hall's floor is three pillars over three pits, each with a Samus Eater (0x27) that pulls the hero to its
    # middle; that pull moves Fusion's position under him, which re-seeds his own and zeroes his speeds every frame, so
    # he cannot jump out of a pit (m8-soma-bosses.md 9.4, for lane E). He is put on the pillar before Nettori.
    t.write(F_X, 16, NETTORI_PILLAR[0])
    t.write(F_Y, 16, NETTORI_PILLAR[1])
    t.run(30)
    n = find(t, NETTORI)
    want(n is not None and n["hp"] == 2000 and pos(t)[1] == NETTORI_PILLAR[1],
         "start: Nettori (2,000) is not there, or he is not on the pillar before it: %r %r", n, pos(t))
    if n is None:
        return
    dmg = his_hit(t)
    t.write(SOMA_HP, 16, 9999)
    # Nettori stands at the hall's right end (its back to the wall it takes away when it dies) and is hit wherever its
    # tall body is; Samus: her missile 10, stun timer 16 after (measured). He faces it and swings (the Broadsword, a
    # charged beam to it). Its health is set to three of his hits.
    t.write(SPRITES + n["i"] * 0x38 + 0x14, 16, 3 * dmg)
    me, hh = {"hp": None}, {"steps": [], "last": 3 * dmg}
    b0 = t.read(BOSS + 8, 16)

    def body():
        soma_hits(t, me)
        s = step_watch(t, NETTORI, hh)
        return None if s is None or s["hp"] == 0 else s

    with charged(t):            # (lane C, 2026-11-21: his charged swings; the bot's B lets a full charge go)
        took = swing_bot(t, body, 3000, reach=200)
    f = r["fight"] = {"frames": took, "steps": hh["steps"], "boss_hits": t.read(BOSS + 8, 16) - b0, "his_hit": dmg,
                      "his_falls": me.get("falls", [])[:12]}
    t.shot(os.path.join(out, "nettori-1-fight.png"))
    want(took is not None, "fight: Nettori outlived 3,000 frames of his heavy swings: %r", f)
    want(f["steps"] and all(st["took"] >= 4 and st.get("isft_after") in STUN17 for st in f["steps"][:-1]),
         "fight: a hit took less than 4 or did not set the stun timer 17 (the boss scale): %r", f["steps"])
    want(f["boss_hits"] >= len(f["steps"]), "fight: boss.c did not count his hits as a boss's: %r", f)
    want(f["his_falls"], "fight: Nettori never hurt him")
    if took is None:
        return
    # Its Core-X: the Plasma Beam core (0x58), its eye (secondary 0x57, 200 HP, weak to missiles, passed by
    # projectiles while closed): his spears. The eye's health is set to five spears (50).
    eye0 = None
    for i in range(900):
        t.run(1)
        eye0 = find(t, PLASMA_EYE, True)
        if eye0:
            break
    want(eye0 is not None, "core: the Plasma Core-X did not come: %r", sprites(t))
    if eye0 is None:
        return
    t.run(20)                           # its own start-up gives it its 200 first
    eye0 = find(t, PLASMA_EYE, True) or eye0
    t.write(SPRITES + eye0["i"] * 0x38 + 0x14, 16, 50)
    he = {"steps": [], "last": None}
    d1, b1 = t.read(SOUL_DEALT, 16), t.read(BOSS + 8, 16)

    def eye():
        soma_hits(t, me)
        e = watch_health(t, PLASMA_EYE, he, True)
        if e is None or e["hp"] == 0:
            return None if (e is None and he["last"] is not None) or (e and e["hp"] == 0) else dict(
                find(t, PLASMA_CORE) or {"i": 99, "x": -9999, "y": 0}, x=-9999)
        if e["st"] & 0x8000:                        # closed: projectiles pass it
            return dict(e, x=-9999) if abs(e["x"] - pos(t)[0]) >= 120 else e
        return e

    took, throws = spear_bot(t, eye, 6000, room=(160, 1080))
    c = r["core"] = {"frames": took, "throws": throws, "steps": len(he["steps"]),
                     "dealt": t.read(SOUL_DEALT, 16) - d1, "boss_hits": t.read(BOSS + 8, 16) - b1,
                     "at": list(pos(t))}
    t.shot(os.path.join(out, "nettori-2-core.png"))
    want(took is not None and c["dealt"] >= 50, "core: his spears did not kill the eye: %r", c)
    if took is None:
        return
    rest = None
    for i in range(900):
        t.run(1)
        k = find(t, PLASMA_CORE)
        if k and k["pose"] == POSE_RESTING:
            rest = k
            break
    r["rest"] = rest and [rest["x"], rest["y"]]
    want(rest is not None, "absorb: the core did not go to its target: %r", sprites(t))
    if rest is None:
        return
    walk_under(t, rest["x"])
    r["_rec0"] = bytes(t.mem(REC, 0x200))
    r["absorb"] = absorb_jump(t, rest["x"], None)
    want(r["absorb"]["absorbed_after"] is not None, "absorb: the jump did not reach the core: %r", r["absorb"])
    from . import soma_pickups_major as PM
    PM.box_cycle(t, MAJOR_NETTORI, os.path.join(out, "nettori-3-box.png"), r, "box")
    given(t, want, r, "nettori", "Nettori", MAJOR_NETTORI, exp)
    r["free"] = free_after(t)
    want(r["free"], "absorb: after the box he does not move: %r", r["free"])


nettori.weapon = BROADSWORD


def jump_to(t, lo, hi):
    """A jump (A held 24 frames) steered to land between x lo and hi; until he stands again."""
    air, still, py = 0, 0, pos(t)[1]
    for i in range(160):
        x = pos(t)[0]
        d = "RIGHT" if x < lo else ("LEFT" if x > hi else None)
        t.keys("+".join(([d] if d else []) + (["A"] if i < 24 else [])) or "none")
        t.run(1)
        y = pos(t)[1]
        air += y != py
        still = still + 1 if y == py else 0
        py = y
        if air and still >= 3:
            break
    t.keys("none")
    t.run(4)


def onto_block(t, b0, b1, top):
    """From the floor beside blocks b0-b1 (whose top is at y top, about 64 px over him) onto them, as a player does:
    1.25 blocks from the nearer end, a jump straight up (A 14 frames), let go, and the double jump toward the blocks
    (Malphas; 4.125 px a frame) held; measured in Mega-X's room (m8-soma-bosses.md 8.2). Facts of the climb."""
    x = pos(t)[0]
    left = abs(x - b0 * 64) < abs(x - (b1 + 1) * 64)
    to_x(t, b0 * 64 - 80 if left else (b1 + 1) * 64 + 80)
    toward = "RIGHT" if left else "LEFT"
    for kk, n in (("A", 14), ("none", 4), (toward + "+A", 16), (toward, 30), ("none", 10)):
        hold(t, kk, n)
    x, y = pos(t)
    return {"x": x, "y": y}


def walk_under(t, cx):
    """Walk (and jump down or up a ledge if need be) until his x is within 8 of cx."""
    for _ in range(4):
        to_x(t, cx)
        if abs(pos(t)[0] - cx) <= 8:
            return
        jump_to(t, cx - 16, cx + 16)


def absorb_jump(t, cx, away):
    """A jump (A held 12 frames), let go, the second jump (Malphas) held, steering toward x cx; until the core is
    absorbed (a primary in pose 0x5F) or he lands again. Facts of the jump."""
    res = {"from": list(pos(t)), "absorbed_after": None}
    top = pos(t)[1]
    for i in range(120):
        x, y = pos(t)
        top = min(top, y)
        d = "LEFT" if x > cx + 8 else ("RIGHT" if x < cx - 8 else None)
        a = i < 12 or 15 <= i < 30
        t.keys("+".join(([d] if d else []) + (["A"] if a else [])) or "none")
        t.run(1)
        if any(s["pose"] == POSE_ABSORBED and not s["sec"] for s in sprites(t)):
            res["absorbed_after"] = i + 1
            break
        if i > 20 and t.read(0x03006002, 8):          # soma.c SomaState +2: on the ground again
            break
    t.keys("none")
    res["top_y"], res["at"] = top, list(pos(t))
    return res


def place_mutation(out):
    """The `place` mutation (round 6's playtest batch): the seed with every charged swing the logic's walk gathers before
    Mega-X (and the story's deal) traded for Vjaya (the Charge Core-X's thing before B1): the rule of tools/soma_logic.py
    ("charged swing only") broken. Written into the check's folder; its path."""
    import fusion_base
    import soma_logic as SL
    import soma_pickups as SP
    seed = SP.load(PK_SEED)
    aria = SP.aria_rom()
    gets = SP.resolve_gets(seed, aria)
    (walked, _, _, _, _), _ = SL.before(SL.station(fusion_base.rom("mars")), seed, aria, "Mega Core-X")
    for k in sorted(set(SL.story_before(seed["spots"], "Mega Core-X")) | walked):
        if SL.CHARGED_SWING in gets[k]:
            sp = seed["spots"][k]
            sp["gets"] = [["weapon", "Vjaya"] if g[0] == "special" else g for g in sp["gets"]]
    path = os.path.join(out, "seed-place.json")
    with open(path, "w") as f:
        json.dump(seed, f, indent=1)
    return path


# ---- Round 5 (m8-soma-bosses.md 10): Nightmare, Ridley, B.O.X. 2 and its Wave Core-X, the Omega Metroid ----
NIGHTMARE, NM_PART, NM_GEN, NM_EYE = 0xCE, 0x80, 9, 2   # mf PSPRITE_NIGHTMARE, SSPRITE_NIGHTMARE_PART, roomSlots
GRAV_CORE, GRAV_SHELL = 0x48, 0x62                      # its Core-X (Gravity Suit) and the shell
RIDLEY, SCREW_CORE, SCREW_SHELL = 0xCB, 0x49, 0x63      # Ridley, its Core-X (Screw Attack), the shell
BOX2, BOX2_PART, BOX2_CENTER = 0x55, 0x6C, 6            # B.O.X. 2, its parts, the centre's roomSlot
WAVE_CORE, WAVE_SHELL, WAVE_EYE = 0x59, 0x58, 0x59      # its brain's Wave Beam Core-X (primary; shell and eye
                                                        # secondaries)
OMEGA, OMEGA_HUSK, SAX_OMEGA, ICE_X = 0xC3, 0x4C, 0xC9, 0x4D
MAJOR_NIGHTMARE, MAJOR_XBOX, MAJOR_RIDLEY = 0x10, 0x13, 0x14   # MARS MajorLocation_Nightmare, _XBox, _Ridley
EVENT = 0x03000B87                      # mf gEventCounter (MARS CurrEvent)
POSE_LOCK = 0x03001243                  # mf gPoseLock: 0x80 while the Omega's swipe holds the hero
OM = 0x03006D60                         # boss.c struct Om: +0 swipes, +1 lowered, +2 held, +3 holds, +4 frees, +5 healed
W_BLOCKED = 0x03006062                  # soma.c WeapState +0x22: hits his weapon's target refused (+0x24 the slot)
SH_MAXHP, SH_MAXMP = 0x03006128, 0x0300612A     # hero.c: his record's maxima
P_HIT_BY_OMEGA = 0x3F                   # mf SPOSE_HIT_BY_OMEGA_METROID
NM_FLOOR = (256, 1087)                  # room 5/20: blocks 4-17, row 21's top at y 1344 (feet 1343)
RD_FLOOR = (128, 1087)                  # room 1/27: blocks 2-16, feet 1343
BX_FLOOR = (512, 1727)                  # room 6/16's arena floor (blocks 8-26), feet 1343
OM_FLOOR = (256, 2047)                  # room 0/63: blocks 4-31, feet 703


def hitbox(t, s):
    """The sprite's hitbox (l, r, t, b), Fusion sub-pixels (SpriteData +0x0A top, +0x0C bottom, +0x0E left, +0x10
    right, signed)."""
    d = t.mem(SPRITES + s["i"] * 0x38 + 0x0A, 8)
    v = [int.from_bytes(d[k:k + 2], "little", signed=True) for k in (0, 2, 4, 6)]
    return s["x"] + v[2], s["x"] + v[3], s["y"] + v[0], s["y"] + v[1]


def part_watch(t, sid, slot0, rec, extra=None):
    """step_watch for a secondary sprite (a boss's part, by its roomSlot)."""
    s = find(t, sid, True, slot0=slot0)
    if s is None:
        return None
    p = rec.get("pending")
    if p is not None:
        p["isft_after"] = s["isft"]
        if extra:
            p["reaction"] = extra(s)
        rec["pending"] = None
    if rec.get("last") is not None and s["hp"] < rec["last"]:
        st = {"took": rec["last"] - s["hp"], "f": t.frame(), "pose": s["pose"]}
        rec["steps"].append(st)
        rec["pending"] = st
    rec["last"] = s["hp"]
    return s


def under_bot(t, target, frames, side=40, jump=False):
    """His weapon at a boss's part over his head: stand a little to one side of target()'s hitbox (a sprite dict, or
    None once it is over), face it and swing (B, 3 frames in 12); with jump, when the box is out of a standing swing's
    reach (its bottom more than 240 sub-pixels over his feet), a jump and the double jump with a swing at the top of
    each. Returns the frames it took, or None."""
    jump_t = -1
    for i in range(frames):
        tg = target()
        if tg is None:
            t.keys("none")
            return i
        x, y = pos(t)
        l, rr, tp, bt = hitbox(t, tg)
        cx = (l + rr) // 2
        right = bool(t.read(F_DIR, 16) & 0x10)
        kk = []
        if jump_t >= 0:
            jump_t += 1
            kk += ["A"] if jump_t < 14 or 18 <= jump_t < 34 else []
            kk += ["B"] if jump_t in (12, 13, 30, 31) else []
            if jump_t > 36 and t.read(0x03006002, 8):
                jump_t = -1
        else:
            want_x = cx - side if x < cx else cx + side
            if abs(want_x - x) > 24:
                kk.append("RIGHT" if want_x > x else "LEFT")
            elif (cx > x) != right and abs(cx - x) > 8:
                kk.append("RIGHT" if cx > x else "LEFT")
            elif jump and bt < y - 240 and t.read(0x03006002, 8):
                jump_t = 0
                kk.append("A")
            elif i % 12 < 3:
                kk.append("B")
        t.keys("+".join(kk) or "none")
        t.run(1)
    t.keys("none")
    return None


def core_x(t, want, r, out, tag, core_id, shell_id, room, spot, major, exp, shell_hp=30):
    """An ability Core-X after its boss (as soma-boss-yakuza's): its shell (secondary shell_id, weak to missiles) set
    to three of his spears and broken by them; the core goes to its target; from under it a double jump absorbs it;
    MARS's bit, the box and his record changed by the spot's thing; he moves after."""
    shell = None
    for i in range(1500):
        t.run(1)
        shell = find(t, shell_id, True)
        if shell and not shell["st"] & 0x8000:
            break
        shell = None
    want(shell is not None, "core: the Core-X's shell (%02X) did not come: %r", shell_id, sprites(t))
    if shell is None:
        return
    t.write(SPRITES + shell["i"] * 0x38 + 0x14, 16, shell_hp)
    d1, hs = t.read(SOUL_DEALT, 16), {"steps": [], "last": None}
    took, throws = spear_bot(t, lambda: ((lambda s: None if s is None or s["hp"] == 0 else
                                          (dict(s, x=-9999) if s["pr"] & 0x40 else s))
                                         (watch_health(t, shell_id, hs, True))), 6000, room=room)
    c = r["core"] = {"frames": took, "throws": throws, "dealt": t.read(SOUL_DEALT, 16) - d1, "at": list(pos(t))}
    want(took is not None and c["dealt"] >= shell_hp, "core: his spears did not break the shell: %r", c)
    if took is None:
        return
    rest = None
    for i in range(1200):
        t.run(1)
        k = find(t, core_id)
        if k and k["pose"] == POSE_RESTING:
            rest = k
            break
    r["rest"] = rest and [rest["x"], rest["y"]]
    want(rest is not None, "absorb: the core did not go to its target: %r", sprites(t))
    if rest is None:
        return
    walk_under(t, rest["x"])
    r["_rec0"] = bytes(t.mem(REC, 0x200))
    r["absorb"] = absorb_jump(t, rest["x"], None)
    want(r["absorb"]["absorbed_after"] is not None, "absorb: the jump did not reach the core: %r", r["absorb"])
    from . import soma_pickups_major as PM
    PM.box_cycle(t, major, os.path.join(out, tag + "-3-box.png"), r, "box")
    given(t, want, r, tag, spot, major, exp)
    r["free"] = free_after(t)
    want(r["free"], "absorb: after the box he does not move: %r", r["free"])


def boss_steps(want, tag, f, last_exempt=True):
    """The boss scale's marks on a fight's record: every hit 4 or more with the stun timer 16 or 15 the frame after
    (Fusion's 17 for a hit of more than 3; a hit of 3 gives 9), and boss.c counting each."""
    st = f["steps"][:-1] if last_exempt else f["steps"]
    want(f["steps"] and all(x["took"] >= 4 for x in f["steps"]) and all(x.get("isft_after") in STUN17 for x in st),
         "%s: a hit took less than 4 or did not set the stun timer 17 (the boss scale): %r", tag, f["steps"])
    want(f["boss_hits"] >= len(f["steps"]), "%s: boss.c did not count his hits as a boss's: %r", tag, f)


def nightmare(t, want, r, out):
    exp = spot_thing("Nightmare")
    r["spot"] = exp[1]
    r["room"] = warp(t, 5, 58)
    want(r["room"] == [5, 20], "the warp did not reach Sector 5 room 20: %r", r["room"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)          # Malphas's double jump (the Quarantine Bay's, lane P)
    r["weapon"] = {"record": t.read(REC + 0x10 + 0x0C, 8), "his_atk": t.read(0x030064D4, 16)}
    want(r["weapon"]["record"] == BROADSWORD, "his record does not wear the Broadsword: %r", r["weapon"])
    # Nightmare waits below the floor until the hero walks in (mf NightmareWaitingToAppear, its AI runs once it is in
    # view), then rises a 64th of a block a frame to 16 blocks (NightmareAppearing) and opens its generator (part 9,
    # 600 HP, weak to the charged beam and missiles: mf sSecondarySpriteStats; IGNORE_PROJECTILES cleared at its pose
    # 0x3A). Measured with Samus: her missile 10 a hit, the stun timer 16 the frame after.
    hold(t, "RIGHT", 60)
    came = None
    for i in range(0, 1500, 10):
        n = find(t, NIGHTMARE)
        if n and n["pose"] == 0x3A:
            came = i
            break
        t.run(10)
    r["rose_after"] = came
    gen = find(t, NM_PART, True, slot0=NM_GEN)
    want(came is not None and gen is not None and not gen["st"] & 0x8000,
         "start: Nightmare did not rise and open its generator: %r %r", find(t, NIGHTMARE), gen)
    if came is None or gen is None:
        return
    dmg = his_hit(t)
    t.write(SOMA_HP, 16, 9999)          # m8 49: the fight measures what each does to the other, not his survival
    # Phase 1 to 2: the generator's health under 4/5 of 600 turns its gravity on (mf NightmarePartGenerator: Samus
    # slowed, missiles falling; Nightmare's pose 0x3B). It is set to 480 + one hit - 1, so his first hit does that,
    # then to two hits more.
    t.write(SPRITES + gen["i"] * 0x38 + 0x14, 16, 480 + dmg - 1)
    me, hh, b0 = {"hp": None}, {"steps": [], "last": 480 + dmg - 1}, t.read(BOSS + 8, 16)
    st = {"phase2": None, "set2": False}

    def generator():
        soma_hits(t, me)
        g = part_watch(t, NM_PART, NM_GEN, hh, lambda s: (find(t, NIGHTMARE) or {}).get("pose"))
        if g is None or g["hp"] == 0:
            return None
        n = find(t, NIGHTMARE)
        if st["phase2"] is None and n and n["pose"] != 0x3A:
            st["phase2"] = t.frame()
        if st["phase2"] is not None and not st["set2"]:
            t.write(SPRITES + g["i"] * 0x38 + 0x14, 16, 2 * dmg)
            hh["last"], st["set2"] = 2 * dmg, True
        return g

    with charged(t):            # (lane C, 2026-11-21: his charged swings; the bot's B lets a full charge go)
        took = under_bot(t, generator, 4000, jump=True)
    f = r["generator"] = {"frames": took, "steps": hh["steps"], "boss_hits": t.read(BOSS + 8, 16) - b0,
                          "his_hit": dmg, "phase2_at_hit": bool(hh["steps"]) and hh["steps"][0].get("reaction"),
                          "his_falls": me.get("falls", [])[:12]}
    t.shot(os.path.join(out, "nightmare-1-generator.png"))
    want(took is not None, "generator: it outlived 4,000 frames of his heavy swings: %r", f)
    boss_steps(want, "generator", f)
    want(st["phase2"] is not None and f["phase2_at_hit"] == 0x3B,
         "generator: his first hit did not turn its gravity on (Nightmare's pose 0x3B): %r", f)
    if took is None:
        return
    # Phase 3: the mask goes and the eye (part 2) shows with Nightmare's health (1,200), weak as the generator; the
    # face sags at 2/3 and 1/3 and Nightmare dies at 0 (mf NightmarePartEye). Its health is set to three hits.
    eye = None
    for i in range(0, 2400, 5):
        eye = find(t, NM_PART, True, slot0=NM_EYE)
        if eye and not eye["st"] & 0x2000 and eye["pose"] == 0x18:
            break
        eye = None
        t.run(5)
    want(eye is not None, "eye: Nightmare's eye did not show: %r", sprites(t))
    if eye is None:
        return
    t.write(SPRITES + eye["i"] * 0x38 + 0x14, 16, 3 * dmg)
    he, b1 = {"steps": [], "last": 3 * dmg}, t.read(BOSS + 8, 16)

    def the_eye():
        soma_hits(t, me)
        e = part_watch(t, NM_PART, NM_EYE, he)
        return None if e is None or e["hp"] == 0 else e

    with charged(t):            # (lane C, 2026-11-21: his charged swings; the bot's B lets a full charge go)
        took = under_bot(t, the_eye, 4000, jump=True)
    f = r["eye"] = {"frames": took, "steps": he["steps"], "boss_hits": t.read(BOSS + 8, 16) - b1,
                    "his_falls": me.get("falls", [])[:12]}
    t.shot(os.path.join(out, "nightmare-2-eye.png"))
    want(took is not None, "eye: it outlived 4,000 frames of his heavy swings: %r", f)
    boss_steps(want, "eye", f)
    want(f["his_falls"], "fight: Nightmare never hurt him")
    if took is None:
        return
    core_x(t, want, r, out, "nightmare", GRAV_CORE, GRAV_SHELL, NM_FLOOR, "Nightmare", MAJOR_NIGHTMARE, exp)


nightmare.weapon = BROADSWORD


SLOWED = 0x03001330                     # mf gSamusPhysics.slowed (linker.ld): 0x80 while Nightmare's gravity is on
PROJ = 0x03000960                       # mf gProjectileData[16], 0x20 each, +0 status (bit 0: exists)


def nm_moves(t, jump=True):
    """His walk and one jump in Nightmare's room, his HP kept full: to the floor's left end (x <= 320), still 20
    frames, RIGHT 40 frames (x each frame), still 20, A held 45 frames (y each frame) until he lands. The largest move
    a frame (Fusion sub-pixels; a lag frame moves nothing), the jump's height and its largest vertical move."""
    def step(keys, n=1):
        t.keys(keys)
        for _ in range(n):
            t.write(SOMA_HP, 16, 9999)
            t.run(1)
    for _ in range(600):
        if pos(t)[0] <= 320:
            break
        step("LEFT")
    step("none", 20)
    x0, xs = pos(t)[0], []
    for _ in range(40):
        step("RIGHT")
        xs.append(pos(t)[0])
    step("none", 20)
    m = {"x0": x0, "walk": max(b - a for a, b in zip([x0] + xs, xs)), "walked": xs[-1] - x0,
         "slowed": t.read(SLOWED, 8), "hurts0": t.read(0x03006019, 8)}
    if not jump:
        return m
    y1, ys = pos(t)[1], []
    for i in range(240):
        step("A" if i < 45 else "none")
        ys.append(pos(t)[1])
        if i > 5 and t.read(0x03006002, 8):
            break
    step("none", 20)                    # (a press on the landing frame is lost)
    dy = [a - b for a, b in zip([y1] + ys, ys)]
    m.update(height=y1 - min(ys), vmax=max(abs(v) for v in dy), air=len(ys),
             hurt=(t.read(0x03006019, 8) - m.pop("hurts0")) & 0xFF)       # soma.c S.hurts: knockbacks taken
    return m


def nightmare_gravity(t, want, r, out):
    r["room"] = warp(t, 5, 58)
    want(r["room"] == [5, 20], "the warp did not reach Sector 5 room 20: %r", r["room"])
    abil = t.read(SOMA_ABIL, 8)
    t.write(SOMA_ABIL, 8, abil & ~4)            # Malphas's double jump off: one jump measured
    hold(t, "RIGHT", 60)
    # Off: while Nightmare rises from below the floor (870 frames), out of its reach.
    o = r["off"] = nm_moves(t)
    want(o["slowed"] == 0 and o["walk"] == 6 and o["vmax"] >= 16 and o["height"] >= 180,
         "off: his walk or jump is not his own before the gravity (walk 6, a jump of 52 px): %r", o)
    came = None
    for i in range(0, 1500, 10):
        n = find(t, NIGHTMARE)
        if n and n["pose"] == 0x3A:
            came = i
            break
        t.write(SOMA_HP, 16, 9999)
        t.run(10)
    gen = find(t, NM_PART, True, slot0=NM_GEN)
    want(came is not None and gen is not None, "start: Nightmare did not rise and open its generator: %r %r",
         find(t, NIGHTMARE), gen)
    if came is None or gen is None:
        return
    # On: its health under 4/5 of 600, the generator starts the gravity itself (mf NightmarePartGenerator: slowed 0x80,
    # Nightmare's pose 0x3B). Samus there (measured): her run 12 to 6 sub-pixels a frame, her vertical move at most 6
    # (16 off), her jump 283 to 216.
    t.write(SPRITES + gen["i"] * 0x38 + 0x14, 16, 470)
    for i in range(120):
        if t.read(SLOWED, 8) == 0x80:
            break
        t.run(1)
    want(t.read(SLOWED, 8) == 0x80, "on: the generator did not start its gravity: %r", find(t, NM_PART, True,
                                                                                          slot0=NM_GEN))
    o = r["on"] = nm_moves(t)
    ratio = r["height_ratio"] = round(o.get("height", 0) / max(1, r["off"].get("height", 1)), 3)
    want(o["slowed"] == 0x80 and o["walk"] == r["off"]["walk"] // 2 and o["vmax"] <= 6 and 0.6 <= ratio <= 0.9,
         "on: Nightmare's gravity did not slow him as Fusion slows Samus (walk half, vertical move at most 6, the jump "
         "0.6 to 0.9 of off's): %r", r)
    # Throw: his red soul is combat.c's own, not a Fusion projectile, so the gravity's falling (mf
    # NightmareMakeMissilesFall, every missile in MARS) has nothing of his to move (the lead: not his souls).
    t.write(SOMA_MP, 16, 80)
    mp0, out_n, c0 = t.read(SOMA_MP, 16), 0, t.mem(0x03006205, 6)
    for tries in range(3):              # on the ground and out of a knockback (Nightmare's touch), a fresh UP+B
        for i in range(120):
            if t.read(0x03006002, 8) and not t.read(0x03006003, 8):
                break
            t.write(SOMA_HP, 16, 9999)
            t.run(1)
        t.keys("UP+B")
        t.run(4)
        t.keys("none")
        for i in range(40):
            t.write(SOMA_HP, 16, 9999)
            out_n += sum(1 for k in range(16) if t.read(PROJ + k * 0x20, 8) & 1)
            t.run(1)
        if t.read(0x03006209, 8) != c0[4]:
            break
    c1 = t.mem(0x03006205, 6)
    th = r["throw"] = {"mp_spent": mp0 - t.read(SOMA_MP, 16), "fusion_projectile_frames": out_n,
                       "slowed": t.read(SLOWED, 8), "soul": c0[0], "thrown": c1[4] - c0[4], "refused": c1[5] - c0[5],
                       "grounded": t.read(0x03006002, 8)}
    want(th["mp_spent"] > 0 and out_n == 0, "throw: no red soul thrown, or a Fusion projectile out: %r", th)
    # End: the generator's health set to 0, which it reads itself in its spinning pose (0x1A) and dies (mf
    # NightmarePartGenerator; soma-boss-nightmare fights it down under the gravity with his swings); in its spin-down
    # Fusion clears the flag, and his walk is his own again.
    for i in range(600):
        gen = find(t, NM_PART, True, slot0=NM_GEN)
        if gen is None or gen["pose"] == 0x1A:
            break
        t.write(SOMA_HP, 16, 9999)
        t.run(1)
    if gen:
        t.write(SPRITES + gen["i"] * 0x38 + 0x14, 16, 0)
    took = gen and gen["pose"] == 0x1A and i
    cleared = None
    for i in range(0, 1200, 10):
        if t.read(SLOWED, 8) == 0:
            cleared = i
            break
        t.write(SOMA_HP, 16, 9999)
        t.run(10)
    e = r["end"] = {"spinning_after": took, "cleared_after": cleared, "gen": find(t, NM_PART, True, slot0=NM_GEN)}
    e.update(nm_moves(t, jump=False))
    t.shot(os.path.join(out, "nightmare-gravity-end.png"))
    want(took is not None and took is not False and cleared is not None and e["walk"] == r["off"]["walk"],
         "end: the generator did not spin (0x1A) or die, or the flag stayed, or his walk did not come back: %r", e)


def ridley(t, want, r, out):
    exp = spot_thing("Ridley")
    r["spot"] = exp[1]
    r["room"] = warp(t, 1, 58)
    want(r["room"] == [1, 27], "the warp did not reach Sector 1 room 27: %r", r["room"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)
    r["weapon"] = {"record": t.read(REC + 0x10 + 0x0C, 8), "his_atk": t.read(0x030064D4, 16)}
    want(r["weapon"]["record"] == BROADSWORD, "his record does not wear the Broadsword: %r", r["weapon"])
    t.write(SOMA_HP, 16, 9999)
    me = {"hp": None}
    # Off the door's ledge to the floor: the frozen body (mf ridley_pre_spawn.c, sprite 0xCC) opens its eye when the
    # hero is within 5 blocks to its right and becomes Ridley (4,500 HP, weak to the charged beam and missiles).
    hold(t, "LEFT", 70)
    came = None
    for i in range(0, 900, 2):
        soma_hits(t, me)
        rd = find(t, RIDLEY)
        if rd and not rd["st"] & 0x8000:
            came = i
            break
        t.run(2)
    r["came_after"] = came
    want(came is not None, "start: Ridley did not come: %r", sprites(t))
    if came is None:
        return
    ridley_flinch(t, want, r)
    t.write(SOMA_HP, 16, 9999)
    dmg = his_hit(t)
    rd = find(t, RIDLEY)
    # Samus: her missile 10 a hit, the stun timer 16 after (measured). Ridley rises from where it formed, then flies;
    # his heavy swing reaches it as it comes down on him. Its health is set to two of his hits.
    t.write(SPRITES + rd["i"] * 0x38 + 0x14, 16, 2 * dmg)
    hh, b0 = {"steps": [], "last": 2 * dmg}, t.read(BOSS + 8, 16)

    def body():
        soma_hits(t, me)
        s = step_watch(t, RIDLEY, hh)
        return None if s is None or s["hp"] == 0 else s

    with charged(t):            # (lane C, 2026-11-21: his charged swings; the bot's B lets a full charge go)
        took = under_bot(t, body, 2000, side=56, jump=True)  # (measured: 66 frames; the mutation's 3 a hit never)
    f = r["fight"] = {"frames": took, "steps": hh["steps"], "boss_hits": t.read(BOSS + 8, 16) - b0, "his_hit": dmg,
                      "his_falls": me.get("falls", [])[:12]}
    t.shot(os.path.join(out, "ridley-1-fight.png"))
    want(took is not None, "fight: Ridley outlived 2,000 frames of his heavy swings: %r", f)
    boss_steps(want, "fight", f)
    want(f["his_falls"], "fight: Ridley never hurt him")
    if took is None:
        return
    core_x(t, want, r, out, "ridley", SCREW_CORE, SCREW_SHELL, RD_FLOOR, "Ridley", MAJOR_RIDLEY, exp)


ridley.weapon = BROADSWORD

SSC_CLAW_GRABBED = 0x1B                 # mf SSC_RIDLEY_CLAW_GRABBED: Ridley's samusCollision while its claw holds the hero
BOSS_WORK5 = 0x030007F6                 # mf gBossWork5 (u16): Ridley's damage since its last scream; over 500 it screams
RIDLEY_HURT = 16                        # measured (Samus): her hurt pose begun at the grab, to her mid-air pose


def ridley_claw(t):
    rd = find(t, RIDLEY)
    return rd and t.read(SPRITES + rd["i"] * 0x38 + 0x25, 8) == SSC_CLAW_GRABBED


def ridley_flinch(t, want, r):
    """Step flinch (round 6's batch, m8-soma-bosses.md 12.5; the lead, 2026-11-21: "I had a softlock when Ridley grabbed
    Soma, he got like grabbed in a flinching animation and wasn't taking damage but also couldn't move and Ridley
    wouldn't let him go"). A jump every 45 frames until Ridley's claw holds him; on the grab's first frame his air
    knockback begins as if a hit had come the frame before (SomaState +3 0xFF, +0x3E 2, not grounded; Fusion's
    invincibility 30). Samus (measured, her hurt pose set at the grab): the pose ends 16 frames in and the claw hurts
    her every 30 frames. Wanted: his knockback ends by frame 18 under the claw, the claw then hurts him twice in 120
    frames, and his way out is hers: with Ridley's count since its last scream set to 499 (gBossWork5, standing for the
    500 his hits would add), his charged swing while held hurts Ridley, it screams and drops him within 600 frames.
    Mutation ridley (SOMA_MUT_RIDLEY_FLINCH_HOLD): held without damage or control, as the lead found (measured: 1,500
    frames, his HP untouched)."""
    f = r["flinch"] = {}
    grab = None
    for i in range(1500):
        t.write(SOMA_HP, 16, 9999)
        t.keys("A" if i % 45 < 20 else "none")
        t.run(1)
        if ridley_claw(t):
            grab = i
            break
    t.keys("none")
    f["grab_after"] = grab
    want(grab is not None, "flinch: Ridley's claw did not take him in 1,500 frames of jumps: %r", find(t, RIDLEY))
    if grab is None:
        return
    t.write(SOMA_S + 3, 8, 0xFF)
    t.write(SOMA_S + 0x3E, 8, 2)
    t.write(SOMA_S + 2, 8, 0)
    t.write(F_INV, 8, 30)
    hp, end, falls, held = t.read(SOMA_HP, 16), None, [], 0
    for i in range(120):
        t.run(1)
        held += bool(ridley_claw(t))
        if end is None and t.read(SOMA_KNOCK, 8) == 0:
            end = i + 1
        h = t.read(SOMA_HP, 16)
        if h < hp:
            falls.append([i + 1, hp - h])
        hp = h
    f.update(knock_end=end, falls=falls, held=held, b6=list(t.mem(B6, 3)))
    want(end is not None and end <= RIDLEY_HURT + 2 and held >= 100,
         "flinch: under the claw his knockback did not end as Samus's hurt pose (16 frames): %r", f)
    want(len(falls) >= 2, "flinch: the claw did not hurt him every 30 frames once the knockback ended: %r", f)
    rd = find(t, RIDLEY)
    hp0, freed = rd and rd["hp"], None
    t.write(BOSS_WORK5, 16, 499)
    with charged(t):
        for i in range(600):
            t.write(SOMA_HP, 16, 9999)
            rd = find(t, RIDLEY)
            x = pos(t)[0]
            t.keys(("RIGHT" if rd and rd["x"] > x else "LEFT") + "+B")
            t.run(1)
            if not ridley_claw(t):
                freed = i
                break
    t.keys("none")
    rd = find(t, RIDLEY)
    f.update(freed_after=freed, ridley_hp=[hp0, rd and rd["hp"]])
    want(freed is not None and rd and hp0 and rd["hp"] < hp0,
         "flinch: held, his charged swing did not hurt Ridley into its scream, which drops him: %r", f)
    t.run(90)


def box2(t, want, r, out):
    exp = spot_thing("Wave Core-X")
    r["spot"] = exp[1]
    r["room"] = warp(t, 6, 31)
    want(r["room"] == [6, 16], "the warp did not reach Sector 6 room 16: %r", r["room"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)
    r["weapon"] = {"record": t.read(REC + 0x10 + 0x0C, 8), "his_atk": t.read(0x030064D4, 16)}
    want(r["weapon"]["record"] == BROADSWORD, "his record does not wear the Broadsword: %r", r["weapon"])
    t.write(SOMA_HP, 16, 9999)
    # B.O.X. 2 (mf box_2.c): its legs and centre (SSPRITE_BOX_2_PART, 500 HP each, weak to the charged beam and
    # missiles), its front leg covers immune; its centre's death ends it (Box2PartCenter), and its brain rises and
    # becomes the Wave Beam Core-X. Samus: her missile 10 on the centre, the stun timer 16 after (measured). The
    # centre's health is set to three of his hits.
    c = None
    for i in range(60):
        c = find(t, BOX2_PART, True, slot0=BOX2_CENTER)
        if c:
            break
        t.run(1)
    want(c is not None, "start: B.O.X. 2's centre is not there: %r", sprites(t))
    if c is None:
        return
    dmg = his_hit(t)
    t.write(SPRITES + c["i"] * 0x38 + 0x14, 16, 3 * dmg)
    me, hh, b0 = {"hp": None}, {"steps": [], "last": 3 * dmg}, t.read(BOSS + 8, 16)

    def centre():
        soma_hits(t, me)
        s = part_watch(t, BOX2_PART, BOX2_CENTER, hh)
        if s is None or s["hp"] == 0 or s["st"] & 0x2000:
            return None
        return dict(s, x=-9999) if s["pr"] & 0x40 else s

    with charged(t) as chg:     # (lane C, 2026-11-21: his charged swings; the bot's B lets a full charge go)
        took = under_bot(t, centre, 4000, side=72)
    r["fight_charged"] = {"lets": chg.lets, "swings": t.read(0x03006E66, 8)}
    f = r["fight"] = {"frames": took, "steps": hh["steps"], "boss_hits": t.read(BOSS + 8, 16) - b0, "his_hit": dmg,
                      "his_falls": me.get("falls", [])[:12]}
    t.shot(os.path.join(out, "box2-1-fight.png"))
    want(took is not None, "fight: B.O.X. 2 outlived 4,000 frames of his heavy swings: %r", f)
    boss_steps(want, "fight", f)
    if took is None:
        return
    # Its brain becomes the Wave Beam Core-X (0x59): its eye (secondary 0x59, 170 HP, weak to missiles, passed by
    # projectiles while closed) and shell (0x58, which sends out an X at his weapon, round 4). The eye's health is set
    # to three of his spears.
    eye0 = None
    for i in range(0, 3000, 5):
        eye0 = find(t, WAVE_EYE, True)
        if eye0 and find(t, WAVE_CORE):
            break
        eye0 = None
        t.run(5)
    want(eye0 is not None, "core: the Wave Core-X did not come: %r", sprites(t))
    if eye0 is None:
        return
    t.run(20)
    eye0 = find(t, WAVE_EYE, True) or eye0
    t.write(SPRITES + eye0["i"] * 0x38 + 0x14, 16, 30)
    he = {"steps": [], "last": None}
    d1, b1 = t.read(SOUL_DEALT, 16), t.read(BOSS + 8, 16)

    def eye():
        soma_hits(t, me)
        e = watch_health(t, WAVE_EYE, he, True)
        if e is None or e["hp"] == 0:
            return None if (e is None and he["last"] is not None) or (e and e["hp"] == 0) else dict(
                find(t, WAVE_CORE) or {"i": 99, "x": -9999, "y": 0}, x=-9999)
        if e["st"] & 0x8000:                        # closed: projectiles pass it
            return dict(e, x=-9999) if abs(e["x"] - pos(t)[0]) >= 120 else e
        return e

    took, throws = spear_bot(t, eye, 6000, room=BX_FLOOR)
    c = r["core"] = {"frames": took, "throws": throws, "steps": len(he["steps"]),
                     "dealt": t.read(SOUL_DEALT, 16) - d1, "boss_hits": t.read(BOSS + 8, 16) - b1}
    t.shot(os.path.join(out, "box2-2-core.png"))
    want(took is not None and c["dealt"] >= 30, "core: his spears did not kill the Wave Core-X's eye: %r", c)
    if took is None:
        return
    rest = None
    for i in range(1200):
        t.run(1)
        k = find(t, WAVE_CORE)
        if k and k["pose"] == POSE_RESTING:
            rest = k
            break
    r["rest"] = rest and [rest["x"], rest["y"]]
    want(rest is not None, "absorb: the core did not go to its target: %r", sprites(t))
    if rest is None:
        return
    walk_under(t, rest["x"])
    r["_rec0"] = bytes(t.mem(REC, 0x200))
    r["absorb"] = absorb_jump(t, rest["x"], None)
    want(r["absorb"]["absorbed_after"] is not None, "absorb: the jump did not reach the core: %r", r["absorb"])
    from . import soma_pickups_major as PM
    PM.box_cycle(t, MAJOR_XBOX, os.path.join(out, "box2-3-box.png"), r, "box")
    given(t, want, r, "box2", "Wave Core-X", MAJOR_XBOX, exp)
    r["free"] = free_after(t)
    want(r["free"], "absorb: after the box he does not move: %r", r["free"])


box2.weapon = BROADSWORD


def omega_bot(t, target, frames, near=170):
    """His weapon at the Omega: walk to within `near` sub-pixels of its x, face it and swing (B, 3 frames in 12), as
    a player keeps at it between its swipes. Returns the frames it took, or None."""
    for i in range(frames):
        tg = target()
        if tg is None:
            t.keys("none")
            return i
        x = pos(t)[0]
        right = bool(t.read(F_DIR, 16) & 0x10)
        kk = []
        if (tg["x"] > x) != right:
            kk.append("RIGHT" if tg["x"] > x else "LEFT")
        elif abs(tg["x"] - x) > near:
            kk.append("RIGHT" if tg["x"] > x else "LEFT")
        elif i % 12 < 3:
            kk.append("B")
        t.keys("+".join(kk) or "none")
        t.run(1)
    t.keys("none")
    return None


FIN = 0x03006FE0                        # boss.c struct Fin (13): +0 the throw's state, +2 s16 Fusion's sideways speed,
                                        # +4 throws, +5 landings, +6 landX, +8 slashes, +0xA the last, +0xC slot answers
EFX_DROPPED = 0x030066E1                # elemfx.c struct Efx +0x19: hits that found no record or no free slot
ESC_STATUS = 0x030008D7                 # mf gEscapeStatus (1 while the countdown runs)
SUBEVENT = 0x03000060                   # mf gSoundEventCounter (MARS CurrSubEvent)
SLOT7, ROW15 = 0x06010000 + 0x3C0 * 32, 0x05000200 + 15 * 32     # OBJ tiles 0x3C0-0x3FF, OBJ palette row 15
GUNSHIP_END, MODE_ENDING = 0xC4, 9      # mf PSPRITE_GUNSHIP_END, GAME_MODE_ENDING
OMEGA_SLASH = 100                       # 13.2: the lead's figure for a slash after the X


def oam_slot7(t):
    """The hardware OAM's entries drawn from sprite graphics slot 7 (tiles 0x3C0-0x3FF): (tile, palette row)."""
    d = t.mem(0x07000000, 0x400)
    out = []
    for i in range(128):
        a0, a2 = d[8 * i] | d[8 * i + 1] << 8, d[8 * i + 4] | d[8 * i + 5] << 8
        if (a0 & 0x300) != 0x200 and 0x3C0 <= (a2 & 0x3FF) < 0x400:
            out.append((a2 & 0x3FF, a2 >> 12))
    return out


RAHAB = 11                              # Aria's weapon 11, Rahab's Sword (class 0, a straight sword; Slash and Water)
OB = 0x03006F98                         # boss.c struct Ob (m8-soma-bosses.md 14): +0 hits wholly below the torso's own
                                        # box, +1 hits on it, +2 s16 the last hit's attack top, +4 s16 the torso's own
                                        # bottom then, +6 s16 the bottom his attacks met
OMEGA_OPEN_DOWN = 80                    # boss.c: the opening below the torso's own bottom, sub-pixels (1.25 blocks)
OMEGA_FEET = 703                        # room 0/63: his feet on the arena's floor (OM_FLOOR)


def equip(t, w):
    """Aria's weapon w in his hands now: owned and equipped in his record, and in the unit's weapon selector."""
    t.write(REC + 0x10 + 0x58 + w, 8, 1)
    t.write(REC + 0x10 + 0x0C, 8, w)
    t.write(0x03006040, 8, w)


def straight(t, want, r, slot7_ok, weapon):
    """m8-soma-bosses.md 14, step straight (the lead, 2026-11-21: "The Omega Metroid's weak point is quite hard to hit
    with most weapons, open the hitbox a bit so that straight weapons like Rahab's Sword are more viable"). Measured
    before (the spike omega_box.py): the weak point (the primary, the torso) has its bottom 43 to 47 px over the floor
    and a straight weapon's standing swing tops out at 33 px (Rahab's Sword), so from the floor no swing of it met the
    box (0 of 9). Wanted, with Rahab's Sword, standing where omega_bot stands (on the floor in front of the Omega, within
    170 sub-pixels of its x, facing it; no jump, no crouch): two hits on the weak point within 1,200 frames, each with
    his feet on the floor, not crouched, and his box's top below the torso's own bottom (boss.c struct Ob: met through
    the opening alone), the bottom met OMEGA_OPEN_DOWN below the torso's own. Then his own weapon again for the fight.
    Returns the HP each swipe met in the step took (the slash step's, which wants 100 of every one after the X)."""
    equip(t, RAHAB)
    t.write(SOMA_HP, 16, 9999)
    t.run(2)
    ob0, om0 = t.mem(OB, 8), find(t, OMEGA)
    st = r["straight"] = {"weapon": RAHAB, "hits": [], "frames": None, "health": om0 and om0["hp"]}
    costs, seen = [], {"swipes": t.read(OM, 8), "landed": ob0[1]}

    def note():
        if t.read(SOMA_HP, 16) < 2000:
            t.write(SOMA_HP, 16, 9999)
        n = t.read(OM, 8)
        if n != seen["swipes"]:             # a swipe met him (as the fight's body counts them for the slash step)
            o = t.mem(OM + 0xC, 4)
            costs.append((o[0] | o[1] << 8) - (o[2] | o[3] << 8))
            seen["swipes"] = n

    def target():
        note()
        ob = t.mem(OB, 8)
        if ob[1] != seen["landed"]:         # a hit of his landed on the weak point this frame (boss.c boss_open_hit)
            seen["landed"] = ob[1]
            sm = t.mem(0x03006000, 0x24)
            om = find(t, OMEGA)
            top, own, opened = (int.from_bytes(ob[k:k + 2], "little", signed=True) for k in (2, 4, 6))
            st["hits"].append({"f": t.frame(), "grounded": sm[2], "move": sm[0x23],
                               "top_px": (OMEGA_FEET - top) // 4, "own_bottom_px": (OMEGA_FEET - own) // 4,
                               "opened_px": (OMEGA_FEET - opened) // 4, "open_down": opened - own,
                               "from_x": om and om["x"] - pos(t)[0]})
            slot7_ok("straight")            # 13.3: Rahab's Water effect is dropped too, slot 7 kept
            if len(st["hits"]) >= 2:
                return None
        return find(t, OMEGA)

    st["frames"] = omega_bot(t, target, 1200)
    ob, om = t.mem(OB, 8), find(t, OMEGA)
    st.update(below=ob[0] - ob0[0], landed=ob[1] - ob0[1], swipes=len(costs), health_after=om and om["hp"])
    hits = st["hits"]
    want(len(hits) >= 2 and all(h["grounded"] == 1 and h["move"] == 0 for h in hits)
         and st["below"] == st["landed"] == len(hits) and om is not None and om["hp"] < st["health"]
         and all(h["top_px"] < h["own_bottom_px"] and h["open_down"] == OMEGA_OPEN_DOWN for h in hits),
         "straight: Rahab's Sword swung standing on the floor did not land twice on the Omega's weak point through "
         "the opening below its box (1,200 frames): %r", st)
    # His own weapon again (his ATK, combat.c struct Bal, follows it for his_hit). After this step the fight may end
    # before a swipe comes (measured: 316 frames and none), so he waits in front of the Omega, not swinging, until one
    # meets him, for the slash step (every swipe after the X takes 100).
    equip(t, weapon)
    for i in range(900):
        note()
        if costs and i >= 10:
            break
        om = find(t, OMEGA)
        x = pos(t)[0]
        right = bool(t.read(F_DIR, 16) & 0x10)
        kk = "none"
        if om and ((om["x"] > x) != right or abs(om["x"] - x) > 170):
            kk = "RIGHT" if om["x"] > x else "LEFT"
        t.keys(kk)
        t.run(1)
    t.keys("none")
    note()
    st["swipe_wait"] = i
    want(costs, "slash: no swipe of the Omega met him after its X in 900 frames: %r", st)
    return costs


def omega(t, want, r, out, weapon=None):
    """The Omega Metroid as in MARS (boss.c boss_omega_swipe, soma.c omega_frame; m8-soma-bosses.md 10.4); since the
    third playtest batch (13) his throw, the slashes' 100 HP, the escape's slot 7 (its timer, the gunship's beam); since
    the final batch (14) a straight weapon's standing swing at its weak point (straight)."""
    # The story's event when the hero reaches the ship's room (the SA-X's defeat and the orbit change behind it):
    # entering Main Deck room 63 then sets 0x69 (EVENT_ENTERED_SHIP_ROOM), as Fusion's room trigger does (measured),
    # and the Omega's sequence can advance it.
    t.write(EVENT, 8, 0x68)
    if r.get("base") != "vanilla":
        # 13.3: MARS shows the countdown only from the Omega's room (open-escape.s): its music sub-event 0x9B there,
        # met by Fusion's own door transition (PlayRoomMusicTrack, music.s case 9Bh), calls EscapeStart. So he walks
        # in: room 4 by its door 4, RIGHT through it (door 4 leads to door 145).
        t.write(SUBEVENT, 16, 0x9B)
        warp(t, 0, 4)
        for i in range(600):
            if t.read(ROOM, 8) == 63 and t.read(F_SUB, 16) == SUB_PLAYING:
                break
            hold(t, "RIGHT", 1)
        t.run(10)
        r["room"] = [t.read(AREA, 8), t.read(ROOM, 8)]
    else:
        r["room"] = warp(t, 0, 145)
    r["event_in"] = t.read(EVENT, 8)
    # Fusion's escape sheet in slot 7 as Fusion put it there at the room's load (EscapeCheckReloadGraphics; EscapeStart
    # on MARS): what the escape step compares with.
    t.run(30)
    esc0 = {"sheet": bytes(t.mem(SLOT7, 0x800)), "row15": bytes(t.mem(ROW15, 32))}
    r["escape_in"] = {"status": t.read(ESC_STATUS, 8), "digits": len([e for e in oam_slot7(t) if e[1] == 15])}
    if r.get("base") != "vanilla":
        want(r["escape_in"]["status"] == 1 and r["escape_in"]["digits"] >= 6,
             "escape: the countdown did not start in the Omega's room (MARS's sub-event 0x9B): %r", r["escape_in"])
    esc = r["escape"] = {"checks": 0, "spoilt": [], "bad": {}}

    def slot7_ok(tag):
        """Slot 7 and row 15 against Fusion's own copy; the tiles (0x3C0 + k) that differ now."""
        esc["checks"] += 1
        sh, rw = bytes(t.mem(SLOT7, 0x800)), bytes(t.mem(ROW15, 32))
        bad = [0x3C0 + k for k in range(64) if sh[32 * k:32 * k + 32] != esc0["sheet"][32 * k:32 * k + 32]]
        if bad or rw != esc0["row15"]:
            esc["bad"][tag] = esc["bad"].get(tag, 0) + 1
            if len(esc["spoilt"]) < 8 or tag == "ship" and esc["bad"][tag] == 1:
                esc["spoilt"].append({"at": tag, "f": t.frame(), "tiles": ["%X" % k for k in bad][:12],
                                      "row15": rw != esc0["row15"]})
        return bad
    want(r["room"] == [0, 63] and r["event_in"] == 0x69, "the warp did not reach Main Deck room 63 at event 0x69: %r",
         r)
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)
    r["weapon"] = {"record": t.read(REC + 0x10 + 0x0C, 8), "his_atk": t.read(0x030064D4, 16)}
    want(r["weapon"]["record"] == (weapon or BROADSWORD), "his record does not wear the weapon given: %r", r["weapon"])
    t.write(SOMA_HP, 16, t.read(SH_MAXHP, 16))
    # The husk by the ship wakes when the hero reaches it and walks back 10 blocks (mf OmegaMetroidHuskWaitingForSamus);
    # the Omega comes out (it leaves pose 0x37).
    husk = find(t, OMEGA_HUSK)
    for i in range(600):
        husk = find(t, OMEGA_HUSK)
        if husk is None or husk["pose"] != 1 or husk["x"] - pos(t)[0] <= 200:
            break
        hold(t, "RIGHT", 1)
    for i in range(600):
        husk = find(t, OMEGA_HUSK)
        om = find(t, OMEGA)
        if om and om["pose"] != 0x37:
            break
        hold(t, "LEFT", 1)
    om = find(t, OMEGA)
    want(om is not None and om["pose"] != 0x37, "start: the Omega Metroid did not come: %r", sprites(t))
    if om is None:
        return
    # Before the event the Omega is immune (mf OmegaMetroidInit; OmegaMetroidKilledSaX clears it at 0x6B): his swings
    # at it until its first swipe meets him do nothing.
    hp0, bh0, ws = om["hp"], t.read(BOSS + 8, 16), {"lowered": None, "refused": 0}
    mine = {s["i"] for s in sprites(t) if s["id"] == OMEGA or (s["sec"] and s["id"] == 0x70)}   # it and its parts

    def before():
        if t.read(POSE_LOCK, 8) & 0x80:
            return None
        bl = t.read(W_BLOCKED, 8)
        if bl != ws.get("bl") and ws.get("bl") is not None and t.read(0x03006064, 8) in mine:
            ws["refused"] += 1                      # his weapon met it, or a part of it, and was refused (immune)
        ws["bl"] = bl
        return find(t, OMEGA)

    took = omega_bot(t, before, 1500)
    lowered, blocked_on = took, ws["refused"]
    om = find(t, OMEGA)
    im = r["immune"] = {"frames": lowered, "health": om and om["hp"], "was": hp0,
                        "refused": blocked_on, "boss_hits": t.read(BOSS + 8, 16) - bh0}
    want(om is not None and om["hp"] == hp0 and im["boss_hits"] == 0 and blocked_on >= 1,
         "immune: before its X is absorbed his swings hurt the Omega, or never met it: %r", im)
    want(lowered is not None, "swipe: the Omega's swipe never met him in 1,500 frames: %r", im)
    if lowered is None:
        return
    # The swipe: his HP and Fusion's energy to 1 (as hers), thrown, then kneeling in Fusion's pose 0x3F while the lock
    # holds; the Omega waits (its poses 7, 8) for the SA-X, which comes, is killed (0x6A) and leaves the X; the X
    # reaching its target frees him (the lock 0); a double jump absorbs it (0x6B): his HP and MP to his maxima, and
    # the Omega's immunity goes.
    t.run(1)
    sw = r["swipe"] = {"hp": t.read(SOMA_HP, 16), "energy": t.read(EQUIP, 16), "lowered": t.read(OM + 1, 8),
                       "maxhp": t.read(SH_MAXHP, 16)}
    want(sw["hp"] == 1 and sw["energy"] == 1 and sw["lowered"] == 1,
         "swipe: his HP and Fusion's energy were not set to 1 (as Samus's energy): %r", sw)
    held = sax = killed = freed = None
    path, x_hold = [], set()                # 13.1: his place and state each frame from the swipe to the kneel
    for i in range(0, 2400):
        p, lock, ev = t.read(F_POSE, 8), t.read(POSE_LOCK, 8), t.read(EVENT, 8)
        if held is None and p == P_HIT_BY_OMEGA and lock & 0x80:
            held = i
        if held is None:
            sm = t.mem(0x03006000, 0x40)
            path.append({"x": pos(t)[0], "y": pos(t)[1], "gr": sm[2], "knock": sm[3], "kk": sm[0x3E],
                         "mv": sm[0x23]})
        elif freed is None and lock & 0x80 and sax is None:
            x_hold.add(pos(t)[0])           # while the Omega waits for the SA-X (mf OmegaMetroidWaitingForSaX's push)
        if sax is None and find(t, SAX_OMEGA):
            sax = i
        if killed is None and ev >= 0x6A:
            killed = i
        if held is not None and freed is None and not lock & 0x80:
            freed = i
            break
        t.run(1)
    om = find(t, OMEGA)
    sw.update(held=held, sax=sax, killed=killed, freed=freed, omega_pose=om and om["pose"],
              holds=t.read(OM + 3, 8), hp_held=t.read(SOMA_HP, 16), dead=bool(t.read(0x03006039, 8)))
    t.shot(os.path.join(out, "omega-1-held.png"))
    want(held is not None and held < 200, "swipe: he did not kneel in Fusion's pose 0x3F under the lock: %r", sw)
    want(sax is not None and killed is not None, "swipe: the SA-X did not come and die (event 0x6A): %r", sw)
    want(freed is not None and freed > (killed or 0), "swipe: the X did not free him after the SA-X: %r", sw)
    # 13.1, step throw (the lead: "Soma does a weird slide to the back of the room after he gets hit by the Omega for all
    # his HP but 1"; answered 2026-11-21: "Kneel at once"). Measured with Samus: thrown in her hurt pose at the contact
    # code's sideways speed and her hurt's upward one, 128 px to the arena's left wall in 14 frames, landing straight into
    # her kneel 34 frames after the swipe; the Omega's wait for the SA-X (mf OmegaMetroidWaitingForSaX) pushes the hero
    # 2 px a frame until a wall is a quarter block behind, which moves her nothing. Wanted of him: his throw given her
    # speeds (boss.c struct Fin: one throw, Fusion's sideways speed negative), drawn in his own hurt picture (Aria's air
    # knockback, KK 2 or 3) until he lands; on the landing frame his crouch drawn and no landing picture (no frame of
    # KK 4 counting down), Fusion's pose 0x3F under the lock the frame after, the kneel within 45 frames of the swipe;
    # his place unchanged while the Omega waits: the push found him at the wall, as her.
    fin = t.mem(FIN, 8)
    land = next((k for k, q in enumerate(path) if k and q["gr"]), None)
    th = r["throw"] = {"throws": fin[4], "fusion_vx": int.from_bytes(fin[2:4], "little", signed=True),
                       "landings": fin[5], "from": path and path[0]["x"], "kneel_x": path and path[-1]["x"],
                       "landed_after": land, "held_after": held,
                       "air_kinds": sorted({q["kk"] for q in path[1:land] if not q["gr"]}),
                       "landing_crouched": land is not None and path[land]["mv"] == 1,
                       "landing_picture": [q["knock"] for q in path[land or 0:] if q["kk"] == 4 and q["knock"]],
                       "x_while_held": sorted(x_hold)}
    th["px"] = path and (th["from"] - th["kneel_x"]) // 4
    want(th["throws"] == 1 and th["fusion_vx"] < 0 and th["landings"] == 1,
         "throw: his knockback was not given her throw's speeds (Fusion's sideways speed): %r", th)
    want(land is not None and th["air_kinds"] and set(th["air_kinds"]) <= {2, 3},
         "throw: not his hurt picture in the air until he landed: %r", th)
    want(land is not None and held is not None and th["landing_crouched"] and not th["landing_picture"]
         and held - land <= 1 and held <= 45,
         "throw: he did not kneel the moment he landed, as Samus (a landing picture first, or late): %r", th)
    want(len(th["x_while_held"]) == 1,
         "throw: the Omega's wait pushed him along the floor (he was not at the wall, as Samus is): %r", th)
    if freed is None:
        return
    x_rest = None
    for i in range(600):
        if t.read(EVENT, 8) >= 0x6B:
            break                       # lane SX, round R2 (m14-sox.md 5.4): the SO-X's souls flew back into him
        ix = find(t, ICE_X)
        if ix and ix["pose"] == POSE_RESTING:
            x_rest = ix
            break
        t.run(1)
    if t.read(EVENT, 8) >= 0x6B and x_rest is None:
        # with Soma the SA-X's place is the SO-X's: it bursts into his souls, which fly back into him and do what
        # Fusion's X does when absorbed (event 0x6B, the lock cleared); no X is left to jump into
        ab = r["absorb"] = {"by": "the SO-X's souls (m14-sox.md 5.4)", "ice_x": find(t, ICE_X)}
        want(ab["ice_x"] is None, "absorb: Fusion's X was left after the SO-X's souls: %r", ab)
    else:
        want(x_rest is not None, "absorb: the X did not wait: %r", sprites(t))
        if x_rest is None:
            return
        walk_under(t, x_rest["x"])
        ab = r["absorb"] = absorb_jump(t, x_rest["x"], None)
    for i in range(600):                # the absorption, and then his update again (boss.c OM +5, healed)
        if t.read(EVENT, 8) >= 0x6B and t.read(OM + 5, 8):
            break
        t.run(1)
    ab["frames_to_heal"] = i
    ab.update(event=t.read(EVENT, 8), hp=t.read(SOMA_HP, 16), mp=t.read(SOMA_MP, 16), maxhp=t.read(SH_MAXHP, 16),
              maxmp=t.read(SH_MAXMP, 16), healed=t.read(OM + 5, 8))
    want(ab["event"] == 0x6B, "absorb: the X was not absorbed (event 0x6B): %r", ab)
    want(ab["hp"] == ab["maxhp"] and ab["mp"] == ab["maxmp"],
         "absorb: his HP and MP did not go to his maxima, as her energy and missiles: %r", ab)
    vuln = None
    for i in range(400):
        om = find(t, OMEGA)
        if om and not om["pr"] & 0x40:
            vuln = i
            break
        t.run(1)
    ab["vulnerable_after"] = vuln
    want(vuln is not None, "absorb: the Omega stayed immune after its X was absorbed: %r", om)
    if vuln is None:
        return
    pre_costs = straight(t, want, r, slot7_ok, weapon or BROADSWORD)
    om = find(t, OMEGA)
    if om is None:
        return
    # The fight: his weapons hurt it now (its weakness is the beam's). Samus's beam on it set the stun timer 17 at a
    # hit of more than 3, on whose 16 it plays its hurt sound, and it walks back after 300 (mf
    # OmegaMetroidUpdateHealthThreshold). Its health is set to three of his hits.
    dmg = his_hit(t)
    t.write(SOMA_HP, 16, 9999)
    t.write(SPRITES + om["i"] * 0x38 + 0x14, 16, 3 * dmg)
    me, hh, b0, s0 = {"hp": None}, {"steps": [], "last": 3 * dmg}, t.read(BOSS + 8, 16), t.read(OM, 8)
    sl = {"n": t.read(OM, 8), "costs": pre_costs, "fx0": t.read(EFX_DROPPED, 8), "timer": [], "i": 0}

    def body():
        soma_hits(t, me)
        n = t.read(OM, 8)
        if n != sl["n"]:                    # a swipe met him (boss.c OM +0): what it took (OM +0xC before, +0xE after)
            o = t.mem(OM + 0xC, 4)
            sl["costs"].append((o[0] | o[1] << 8) - (o[2] | o[3] << 8))
            sl["n"] = n
        if t.read(SOMA_HP, 16) < 2000:
            t.write(SOMA_HP, 16, 9999)
        k = len(hh["steps"])
        s = step_watch(t, OMEGA, hh)
        sl["i"] += 1
        if len(hh["steps"]) != k or sl["i"] % 60 == 0:
            slot7_ok("fight")               # at each of his hits (an element effect would begin now) and now and then
        if sl["i"] == 30:
            sl["timer"] = [t.read(ESC_STATUS, 8), len([e for e in oam_slot7(t) if e[1] == 15])]
        return None if s is None or s["hp"] == 0 else s

    took = omega_bot(t, body, 6000)
    f = r["fight"] = {"frames": took, "steps": hh["steps"], "boss_hits": t.read(BOSS + 8, 16) - b0, "his_hit": dmg,
                      "his_falls": me.get("falls", [])[:12], "swipes_after": t.read(OM, 8) - s0,
                      "frees": t.read(OM + 4, 8)}
    for i in range(120):
        if t.read(EVENT, 8) >= 0x6C:
            break
        t.run(1)
    f["event"] = t.read(EVENT, 8)
    t.shot(os.path.join(out, "omega-2-fight.png"))
    want(took is not None and f["event"] == 0x6C, "fight: the Omega outlived 6,000 frames of his swings: %r", f)
    boss_steps(want, "fight", f)
    # 13.2, step slash (the lead: "The Omega should always do 100HP of damage per slash during the regular fight
    # portion"): every swipe after the X took exactly 100 of his HP (boss.c struct Fin counts them).
    fin = t.mem(FIN + 8, 4)
    sh = r["slash"] = {"costs": sl["costs"], "counted": fin[0] | fin[1] << 8, "last": fin[2] | fin[3] << 8}
    want(sh["costs"] and all(c == OMEGA_SLASH for c in sh["costs"]) and sh["counted"] == len(sh["costs"]),
         "slash: a swipe after the X did not take exactly %d of his HP: %r", OMEGA_SLASH, sh)
    # 13.3, step escape (the lead: "The Timer graphic looks messed up in the final boss"): Fusion's escape sheet in
    # slot 7 and row 15 kept as Fusion put it, at each of his hits and through the fight (his pictures find no free
    # slot here: the element effects are dropped); on MARS the countdown ran meanwhile, drawn from it.
    slot7_ok("fight end")
    esc.update(dropped=t.read(EFX_DROPPED, 8) - sl["fx0"], timer=sl["timer"])
    want(not esc["spoilt"] and esc["dropped"] >= 1,
         "escape: his pictures wrote into the escape's slot 7 (its timer, the ship's beam), or no hit met it: %r", esc)
    if r.get("base") != "vanilla":
        want(sl["timer"] and sl["timer"][0] == 1 and sl["timer"][1] >= 6,
             "escape: the countdown was not running and drawn during the fight: %r", esc)
    ship(t, want, r, out, slot7_ok)


def ship(t, want, r, out, slot7_ok):
    """13.4, step ship (the lead: "The warp tunnel graphic of the ship looked a little wrong"). After the Omega's death
    its gunship comes (mf OmegaMetroidDying3 loads it into slots 0-6 and rows 8-14; GUNSHIP_END) and its beam takes the
    hero up; the beam is drawn from slot 7's escape sheet (measured with Samus: OAM tiles 0x3CB and 0x3CD in the
    gunship's row 10), and his pictures (the LEVEL UP sign of his kill, an effect) were drawn there. Wanted: under the
    ship, its beam drawn from slot 7, the sheet as Fusion put it on every frame of it, and Fusion's ending begins."""
    sp = r["ship"] = {"came": None, "beam_frames": 0, "ending": None, "mode": None, "beam_tiles": [], "beam_spoilt": []}
    for i in range(2400):
        if t.read(SOMA_HP, 16) < 2000:
            t.write(SOMA_HP, 16, 9999)
        g = find(t, GUNSHIP_END)
        if g and sp["came"] is None:
            sp["came"] = i
        kk = "none"
        if g and g["pose"] >= 0x1A and abs(g["x"] - pos(t)[0]) > 8:
            kk = "RIGHT" if g["x"] > pos(t)[0] else "LEFT"
        t.keys(kk)
        t.run(1)
        if t.read(F_MODE, 16) != 1:
            sp["ending"], sp["mode"] = i, t.read(F_MODE, 16)
            break
        beam = g and i % 4 == 0 and sorted({e[0] for e in oam_slot7(t) if e[1] != 15})
        if beam:
            sp["beam_frames"] += 1
            if sp["beam_frames"] % 5 == 1:
                bad = slot7_ok("ship")
                sp["beam_tiles"] = sorted(set(sp["beam_tiles"]) | set(beam))
                sp["beam_spoilt"] = sorted(set(sp["beam_spoilt"]) | (set(bad) & set(beam)))
            if sp["beam_frames"] == 8:
                t.shot(os.path.join(out, "omega-3-beam.png"))
    t.keys("none")
    sp["spoilt_frames"] = r["escape"]["bad"].get("ship", 0)
    sp["beam_tiles"] = ["%X" % k for k in sp["beam_tiles"]]
    sp["beam_spoilt"] = ["%X" % k for k in sp["beam_spoilt"]]
    want(sp["came"] is not None and sp["beam_frames"] >= 3 and not sp["spoilt_frames"] and sp["mode"] == MODE_ENDING,
         "ship: the gunship's beam (slot 7) was not drawn from Fusion's sheet, or the ending did not begin: %r %r",
         sp, r["escape"])


omega.weapon = BROADSWORD
CLAIMH = 25                             # Aria's weapon 25, Claimh Solais (heavy, Holy): the widest hit effect measured


def omega_holy(t, want, r, out):
    """soma-boss-escape (m8-soma-bosses.md 13.3, 13.4): omega's story with Claimh Solais, the strongest weapon a
    level-30 Soma with every weapon wears (tools/gomode_save.py --equip best, as in the lead's go-mode save). Its Holy
    hit effect is four columns wide (two at once take columns 8-11 and 20-23 of slot 7, measured), so before the repair
    it wrote over the gunship's beam's own tiles (0x3CB), which the Broadsword's plain effect (two columns) misses."""
    omega(t, want, r, out, weapon=CLAIMH)
    sp = r.get("ship") or {}
    want(sp.get("beam_tiles") and not sp.get("beam_spoilt"),
         "ship: the gunship's beam was drawn from tiles of slot 7 his pictures had written: %r", sp)


omega_holy.weapon = CLAIMH


def run(check, which, mut_define, pickups=False, base="mars"):
    """pickups (round 3): the playtest image as make samus-mode builds it, Soma's pickups too, so that a Core-X gives
    the spot's soul or weapon (m8-soma-pickups.md 10). base (round 5): the Fusion half's base; on vanilla the mode's
    image without the Samus playtest pickups (MARS's figures) and without his."""
    if base != "vanilla" and C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_BOSS_MUTATE", "")
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts(base))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True))
    if base != "vanilla":
        opts["samus_pickups"] = "seeds/samus-pickups.json"
    if pickups:
        opts["soma_pickups"] = PK_SEED
    os.environ.pop("SOMA_BOSS_SEED", None)
    if pickups and mut == "place":
        opts["soma_pickups"] = os.environ["SOMA_BOSS_SEED"] = place_mutation(out)
    defines = {mut_define[mut]: 1} if mut in mut_define else None
    img, _ = C.build_variant("soma-boss" + ("-" + base if base != "mars" else "") + ("-pk" if pickups else "")
                             + ("-mut-" + mut if defines or mut == "place"
                                                                          and pickups else ""),
                             units="all", front_end=True, hero_screen=True, hero_units=True, links=sm["links"],
                             defines=defines, **opts)
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    P = []
    p = AP.Play(t, P)
    try:
        to_station(t, p, P, want, weapon=getattr(which, "weapon", None))
        which(t, want, res, out)
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


MUT = {"k": "SOMA_MUT_BOSS_K", "zazabi": "SOMA_MUT_ZAZABI", "r3": "SOMA_MUT_BOSS_R3", "heavy": "SOMA_CHG_MUT_PLAIN",
       "red": "SOMA_MUT_RED_OLD", "r4": "SOMA_MUT_BOSS_R4", "corex": "SOMA_MUT_CORE_X_NO_X",
       "grab": "SOMA_MUT_YAKUZA_GRAB_DROP", "r5": "SOMA_MUT_BOSS_R5", "omega": "SOMA_MUT_OMEGA_SWIPE",
       "early": "SOMA_MUT_OMEGA_EARLY", "gravity": "SOMA_MUT_NM_GRAVITY_NONE",
       # round 6's batch (m8-soma-bosses.md 12)
       "rumble": "SOMA_MUT_LEDGE_RUMBLE_OLD", "souls": "SOMA_MUT_COREX_ANY_SOUL", "slam": "SOMA_MUT_YAKUZA_SLAM_OLD",
       "ridley": "SOMA_MUT_RIDLEY_FLINCH_HOLD", "box": "SOMA_MUT_BOX_OLD",
       # round 6's second small batch (m8-soma-bosses.md 12.9)
       "reach": "SOMA_MUT_YAKUZA_REACH_OWN", "boxscale": "SOMA_MUT_BOX_COMMON",
       # the third playtest batch (m8-soma-bosses.md 13)
       "throw": "SOMA_MUT_OMEGA_THROW_OLD", "slash": "SOMA_MUT_OMEGA_SLASH_OLD", "escape": "SOMA_MUT_ESCAPE_SLOT_FREE",
       "land": "SOMA_MUT_OMEGA_LAND_PICTURE",
       # the final playtest batch (m8-soma-bosses.md 14)
       "obox": "SOMA_MUT_OMEGA_BOX_OLD",
       # lane PB, batch 14 (m15-playtest-station.md 10)
       "corereach": "SOMA_MUT_CORE_REACH_NONE",
       # lane SX, batch 14 (m14-sox.md 13.3)
       "ridleywall": "SOMA_MUT_RIDLEY_WALL",
       # lane SX, batch 15 (m14-sox.md 14.2)
       "fxkeep": "SOMA_MUT_YAKUZA_FX_NO_RESTORE", "fxnone": "SOMA_MUT_YAKUZA_FX_NONE"}


# ---- lane SX, batch 14 (the lead, 2026-11-26: "Ridley let me go after grabbing me (Soma) and I zipped through the wall
# and out of bounds"; m14-sox.md 13.3) ----
CLIP_BG, CLIP_TCP, CLIP_TYPES = 0x03000084, 0x03004DDC, 0x083BF5C0   # gBackgroundsData, gTilemapAndClipPointers,
                                                                    # sClipdataTilemapCollisionTypes (as soma.c reads)
BODY_HW, BODY_H = 24, 112               # soma.c HALF_W, HEIGHT: his body 12 x 28 px about his feet (sub-pixels)
RW_PILLAR = (992, 552)                  # room 27's pillar (column 15, rows 5-9): his body all inside it
RW_EDGE = (968, 552)                    # its left side: his body half in it
RW_CLEAR_X = 936                        # the most a body left of the pillar may reach (its right side 959)
RW_FLOOR_Y = 1343                       # the arena's floor (row 21's top less one)
RW_INSIDE = (128 + BODY_HW, 1088 - BODY_HW)     # the arena between its walls (columns 2-16)


def clip_kind(t, ys, xs, cache):
    """soma.c soma_clip_kind's air (0) and solid (1), read from Fusion's tables; other kinds as they are."""
    w, h = t.read(CLIP_BG + 0x1C, 16), t.read(CLIP_BG + 0x1E, 16)
    if xs < 0 or (xs >> 6) >= w or (ys >> 6) >= h:
        return 1
    if ys < 0:
        return 0
    k = (ys >> 6) * w + (xs >> 6)
    if k not in cache:
        c = t.read(t.read(CLIP_BG + 0x18, 32) + 2 * k, 16)
        cache[k] = t.read(CLIP_TYPES + (c & 0x7FFF), 8) if c & 0x8000 else t.read(t.read(CLIP_TCP + 4, 32) + c, 8)
    return cache[k]


def body_solid(t, x, y, cache):
    """How many of his body's seven probes (soma.c body_solid's) are in solid tiles."""
    pts = [(y - 1, x - BODY_HW + 1), (y - 1, x + BODY_HW - 1), (y - BODY_H // 2, x - BODY_HW + 1),
           (y - BODY_H // 2, x + BODY_HW - 1), (y - BODY_H + 1, x - BODY_HW + 1), (y - BODY_H + 1, x + BODY_HW - 1),
           (y - BODY_H // 2, x)]
    return sum(1 for a, b in pts if clip_kind(t, a, b, cache) == 1)


def rw_case(t, want, r, name, place):
    """He is put at `place` (in the air, Ridley living); the frame after, his body must be clear of solid tiles and
    left of the pillar (toward the room's middle, not into the pocket behind it); then he must land on the arena's
    floor between its walls, in room 27."""
    cache = {}
    t.write(F_X, 16, place[0])
    t.write(F_Y, 16, place[1])
    t.run(1)
    x, y = pos(t)
    c = r[name] = {"put": list(place), "put_solid": body_solid(t, place[0], place[1], cache), "next": [x, y],
                   "next_solid": body_solid(t, x, y, cache), "solid_frames": 0}
    land = None
    for i in range(300):
        t.write(SOMA_HP, 16, 9999)
        t.run(1)
        x, y = pos(t)
        c["solid_frames"] += body_solid(t, x, y, cache) > 0
        if land is None and y == RW_FLOOR_Y:
            land = i
            break
    c.update(landed_after=land, end=[x, y], room=[t.read(AREA, 8), t.read(ROOM, 8)])
    want(c["put_solid"] == (7 if place == RW_PILLAR else 4),
         "%s: the place put is not %s the wall (the yardstick): %r", name,
         "all inside" if place == RW_PILLAR else "half into", c)
    want(c["next_solid"] == 0 and c["next"][0] <= RW_CLEAR_X,
         "%s: the frame after, his body was not clear of the walls on the room's side of the pillar: %r", name, c)
    want(land is not None and RW_INSIDE[0] <= x <= RW_INSIDE[1] and c["room"] == [1, 27] and not c["solid_frames"],
         "%s: he did not fall clear to the arena's floor between its walls: %r", name, c)


def ridley_wall(t, want, r, out):
    """soma-ridley-wall: Sector 1 room 27, Ridley come; jumps (a charge held) until its claw holds him; Ridley's count
    since its last scream at 499 and his charged swing let go: it screams and lets him go. On the frame it lets go he
    is put inside the room's pillar, as the claw can leave him (case P); later, free with Ridley living, half into its
    left side (case E). Each: the frame after, his body clear of solid tiles, on the room's side of the pillar; then
    on the arena's floor between its walls. Mutation ridleywall (SOMA_MUT_RIDLEY_WALL) fails both."""
    r["room"] = warp(t, 1, 58)
    want(r["room"] == [1, 27], "the warp did not reach Sector 1 room 27: %r", r["room"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)
    t.write(REC_CHG, 8, t.read(REC_CHG, 8) | 1)     # (the charged swing: what makes Ridley scream while it holds him)
    t.write(SOMA_HP, 16, 9999)
    hold(t, "LEFT", 70)
    came = None
    for i in range(0, 900, 2):
        rd = find(t, RIDLEY)
        if rd and not rd["st"] & 0x8000:
            came = i
            break
        t.run(2)
    want(came is not None, "start: Ridley did not come: %r", sprites(t))
    if came is None:
        return
    grab = None
    for i in range(1500):
        t.write(SOMA_HP, 16, 9999)
        t.keys("A+B" if i % 45 < 20 else "B")      # a charge held: ready under the claw
        t.run(1)
        if ridley_claw(t):
            grab = i
            break
    r["grab_after"] = grab
    want(grab is not None, "grab: Ridley's claw did not take him in 1,500 frames of jumps: %r", find(t, RIDLEY))
    if grab is None:
        t.keys("none")
        return
    let = None
    for i in range(400):
        t.write(SOMA_HP, 16, 9999)
        if t.read(0x03006E60, 8) >= 64:             # charge.c struct Chg +0: full
            t.write(BOSS_WORK5, 16, 499)
            t.keys("none")
            t.run(1)
            break
        t.keys("B")
        t.run(1)
    for i in range(120):
        if not ridley_claw(t):
            let = i
            break
        t.write(SOMA_HP, 16, 9999)
        t.run(1)
    r["let_go_after"] = let
    want(let is not None, "release: Ridley did not let him go after his charged swing: %r", find(t, RIDLEY))
    if let is None:
        return
    t.shot(os.path.join(out, "ridley-wall-0-let-go.png"))
    rw_case(t, want, r, "P", RW_PILLAR)
    t.shot(os.path.join(out, "ridley-wall-1-pillar.png"))
    want(find(t, RIDLEY) is not None, "E: Ridley no longer lives (the rule's time)")
    rw_case(t, want, r, "E", RW_EDGE)
    t.shot(os.path.join(out, "ridley-wall-2-edge.png"))


ridley_wall.weapon = BROADSWORD


# ---- lane SX, batch 15 (the lead, 2026-11-26: Yakuza "stays weak to fire ... and its fire hit effect is drawn";
# m14-sox.md 14.2; granted in R2-ram.md: OBJ tiles 0x148-0x15F, 0x168-0x17F and palette row 13, in room 86 only) ----
YFX_TILES = list(range(0x148, 0x160)) + list(range(0x168, 0x180))
COMMON_GFX = 0x083E419C                 # mf sCommonSpritesGfx (symbols.txt, both bases): OBJ tile 0x40 on
YFX_ROW, YFX_PLACE = 13, 9              # elemfx.c YK_ROW, G_YAKUZA (struct Fx +0xA)
EFX = 0x030066C8                        # elemfx.c struct Efx: two struct Fx of 12 B (+0 on, +1 n, +0xA gslot)
PARTICLES, PE_FIRE_BEAM = 0x030007F8, 43   # mf gParticleEffects[16] (12 B), PE_FIRE_BEAM (its shown frame: tile 0x16A)
YFX_FIRST = set(range(0x148, 0x154)) | set(range(0x168, 0x174))   # the first effect's place (columns 8-19)
LAEVATAIN = 13                          # Aria's weapon 13: Flame


def yfx_wrong(t, rom):
    """The granted tiles that differ from Fusion's own copy (sCommonSpritesGfx), as hex tile numbers."""
    v = bytes(t.mem(0x06010000 + 32 * 0x140, 32 * 0x40))
    return ["0x%03X" % k for k in YFX_TILES if v[32 * (k - 0x140):32 * (k - 0x140 + 1)]
            != rom[32 * (k - 0x40):32 * (k - 0x40 + 1)]]


def yfx_effects(t):
    b = bytes(t.mem(EFX, 0x1C))
    return [{"on": b[12 * k], "n": b[12 * k + 1], "place": b[12 * k + 0xA]} for k in range(2)]


def yfx_entries(t):
    """Shown OAM entries drawing from the granted tiles: (tile, row)."""
    raw, out = bytes(t.mem(0x07000000, 1024)), []
    for i in range(128):
        a0, a1, a2 = (raw[8 * i] | raw[8 * i + 1] << 8, raw[8 * i + 2] | raw[8 * i + 3] << 8,
                      raw[8 * i + 4] | raw[8 * i + 5] << 8)
        if (a0 & 0x300) != 0x200 and (a2 & 0x3FF) in YFX_TILES:
            out.append(((a2 & 0x3FF), a2 >> 12))
    return out


def splash(t, rom, out, name):
    """A common sprite drawn from those tiles just after: Fusion's fire beam particle (as ParticleSet makes it) by him,
    whose shown frames draw tile 0x16A, in the first effect's place; over 40 frames its entries naming the granted
    tiles, and every granted tile against Fusion's own copy then (byte for byte: what any common sprite drawn from them
    shows). (Its frame 0, tile 0x169, which the effect writes, is never shown: a timer of 1 passes it, mf
    ParticleUpdateAnimation.)"""
    a = None
    for i in range(16):
        if not t.read(PARTICLES + 12 * i, 8):
            a = PARTICLES + 12 * i
            x, y = pos(t)
            for off, bits, v in ((0, 8, 1), (1, 8, 0), (2, 8, PE_FIRE_BEAM), (3, 8, 0), (4, 8, 0), (6, 16, 0),
                                 (8, 16, y - 32), (10, 16, x + 64)):
                t.write(a + off, bits, v)
            break
    seen, wrong, shot = [], [], False
    for i in range(40):
        t.write(SOMA_HP, 16, 9999)
        t.run(1)
        e = yfx_entries(t)
        if e:
            seen += e
            wrong += yfx_wrong(t, rom)
            if not shot:
                t.shot(os.path.join(out, "yakuza-fx-%s-splash.png" % name))
                shot = True
    return {"entries": sorted(set(seen))[:8], "first_place": sorted({k for k, _ in seen} & YFX_FIRST),
            "wrong": sorted(set(wrong))[:8]}


def yakuza_fx(t, want, r, out):
    """soma-yakuza-fx: Main Deck room 86 with Laevatain (Flame) worn; Yakuza comes. Its fire hit effect is drawn in the
    granted place (elemfx.c G_YAKUZA: OBJ tiles 0x148-0x15F and 0x168-0x17F, palette row 13), and every one of those
    tiles is Fusion's own common sprite tile again (sCommonSpritesGfx, byte for byte) A when the effect ends, and B when
    he leaves the room while one is out (a door into Main Deck room 44); after each, Fusion's fire beam particle,
    drawn from the first place's tiles, draws them as its own. Mutations fxkeep (SOMA_MUT_YAKUZA_FX_NO_RESTORE) and fxnone
    (SOMA_MUT_YAKUZA_FX_NONE) fail it."""
    import fusion_base
    rom = fusion_base.rom("mars")[COMMON_GFX - 0x08000000:][:14 * 32 * 32]
    r["room"] = warp(t, 0, 3)
    want(r["room"] == [0, 86], "the warp did not reach Main Deck room 86: %r", r["room"])
    t.write(SOMA_ABIL, 8, t.read(SOMA_ABIL, 8) | 4)
    r["weapon"] = t.read(REC + 0x10 + 0x0C, 8)
    hold(t, "LEFT", 150)
    came = None
    for i in range(300):
        y = find(t, YAKUZA)
        if y and y["pose"] not in (0x37, 0x38):
            came = i
            break
        t.run(1)
    want(came is not None and r["weapon"] == LAEVATAIN, "start: Yakuza did not come, or not Laevatain: %r", r)
    if came is None:
        return
    r["before_wrong"] = yfx_wrong(t, rom)
    want(not r["before_wrong"], "yardstick: the granted tiles are not Fusion's common sprites before any hit: %r",
         r["before_wrong"])

    def hit_bot(maxf):
        """The phase-1 bot of soma-boss-yakuza (charged swings into its open mouth) until an effect is out."""
        jump_t, cross, cross_r = -1, 0, False
        with charged(t):
            for i in range(maxf):
                t.write(SOMA_HP, 16, 9999)
                if any(e["on"] for e in yfx_effects(t)):
                    t.keys("none")
                    return i
                y = find(t, YAKUZA)
                if y is None:
                    return None
                win = y["pose"] in Y_WINDOW and not y["pr"] & 0x40
                x = pos(t)[0]
                kk = []
                if t.read(F_POSE, 8) == P_GRABBED_Y:
                    jump_t, cross = -1, 0
                    kk.append(wiggle(i))
                elif jump_t >= 0:
                    jump_t += 1
                    if abs(y["x"] - x) > 16:
                        kk.append("RIGHT" if y["x"] > x else "LEFT")
                    if jump_t < 14 or 18 <= jump_t < 34:
                        kk.append("A")
                    if 20 <= jump_t < 25:
                        kk.append("B")
                    if jump_t > 30 and t.read(0x03006002, 8):
                        jump_t = -1
                elif win:
                    if abs(y["x"] - x) > 16:
                        kk.append("RIGHT" if y["x"] > x else "LEFT")
                    elif t.read(0x03006002, 8):
                        jump_t = 0
                        kk.append("A")
                elif cross:
                    cross -= 1
                    kk.append("RIGHT" if cross_r else "LEFT")
                elif abs(y["x"] - x) < 192:
                    if x < Y_FLOOR[0] + 96 or x > Y_FLOOR[1] - 96:
                        cross, cross_r = 90, x < 600
                    else:
                        kk.append("LEFT" if y["x"] > x else "RIGHT")
                t.keys("+".join(kk) or "none")
                t.run(1)
        return None

    # A: a hit's effect, drawn in the place, then its end
    a = r["A"] = {"after": hit_bot(4000)}
    want(a["after"] is not None, "A: no hit effect of his on Yakuza in 4,000 frames: %r", yfx_effects(t))
    if a["after"] is None:
        return
    a["effects"] = yfx_effects(t)
    drawn, rows, shot, end = 0, set(), False, None
    for i in range(120):
        t.write(SOMA_HP, 16, 9999)
        t.write(F_INV, 8, 30)
        t.run(1)
        e = yfx_entries(t)
        if e:
            drawn += 1
            rows |= {rw for _, rw in e}
            if not shot:
                t.shot(os.path.join(out, "yakuza-fx-A-drawn.png"))
                shot = True
        if not any(x["on"] for x in yfx_effects(t)):
            end = i
            break
    t.run(2)
    a.update(drawn_frames=drawn, rows=sorted(rows), ended_after=end, wrong_after=yfx_wrong(t, rom))
    want(a["effects"][0]["place"] == YFX_PLACE and a["effects"][0]["n"] == 2 and drawn >= 4 and rows == {YFX_ROW},
         "A: the fire effect (n 2) was not drawn from the granted tiles with row 13 (place 9): %r", a)
    want(end is not None and not a["wrong_after"],
         "A: when the effect ended, the granted tiles were not Fusion's common sprites again: %r", a)
    a["splash"] = splash(t, rom, out, "A")
    want(a["splash"]["first_place"] and not a["splash"]["wrong"],
         "A: the fire beam particle after it did not draw the first place's tiles as Fusion's own: %r", a["splash"])
    # B: the next hit's effect, and a door while it is out
    b = r["B"] = {"after": hit_bot(4000)}
    want(b["after"] is not None, "B: no second hit effect of his on Yakuza in 4,000 frames: %r", yfx_effects(t))
    if b["after"] is None:
        return
    t.run(2)
    b["effects"] = yfx_effects(t)
    b["wrong_out"] = yfx_wrong(t, rom)                  # (the effect's frame in the tiles: the yardstick of the room change)
    b["room"] = warp(t, 0, 192)
    t.run(4)
    b.update(effects_after=yfx_effects(t), wrong_after=yfx_wrong(t, rom))
    want(b["effects"][0]["place"] == YFX_PLACE and b["wrong_out"] and b["room"] == [0, 44],
         "B: no effect out in the place (its tiles written) before the door into room 44: %r", b)
    want(not any(x["on"] for x in b["effects_after"]) and not b["wrong_after"],
         "B: after the door the granted tiles were not Fusion's common sprites again: %r", b)
    b["splash"] = splash(t, rom, out, "B")
    want(b["splash"]["first_place"] and not b["splash"]["wrong"],
         "B: the fire beam particle in room 44 did not draw the first place's tiles as Fusion's own: %r", b["splash"])


yakuza_fx.weapon = LAEVATAIN


def soma_boss_charge(check="soma-boss-charge"):
    return run(check, charge, MUT)


CORE_FLOOR_Y = 1727                     # room 1/40: his feet on the platform under the core's target (row 27's top)
CORE_TOP_K = 112                        # soma.c HEIGHT: his box's top over his feet, sub-pixels
CORE_HALF = 32                          # the waiting core's box, half a block each way (mf beam_core_x.c)


def core_reach(t, want, r, out):
    """soma-core-reach (lane PB, batch 14; m15-playtest-station.md 10; the lead, 2026-11-26: "Several Core-X become
    grabbable at a point slightly too high in the air for Soma to reach without any height upgrades. Make the grab
    point a little lower"). Six of the station's Core-X targets are 96 px over the floor under them (core_rest.py:
    Arachnus's, Yakuza's, Nettori's among them); a freed core waits within 6 sub-pixels of its target and bobs 0 to 18
    under it (mf sCoreXIdleYSpeed, read). The Charge Beam Core-X (Sector 1 room 40, door 82): the statue's ball broken
    by swings, then the eye's health 0 (its own update frees the core then, pose 0x5C, as Samus's missiles do); the
    core goes to its target and waits (pose 0x5E). Two plain jumps of his (A held 40 frames, no ability soul on) from the
    platform under it, the core's place written first:
      high   112 px over his feet: not absorbed (the grab comes lower by a little: CORE_REACH, 12 px);
      worst  97.5 px over his feet (a 96 px target's highest waiting place, its arrival 6 sub-pixels up): absorbed
             (pose 0x5F) within the jump.
    Each records his feet's highest place and the core's lowest. Mutation corereach (SOMA_MUT_CORE_REACH_NONE: his own
    box for a waiting core, as before): worst is not absorbed."""
    r["room"] = warp(t, 1, 82)
    want(r["room"] == [1, 40], "the warp did not reach Sector 1 room 40: %r", r["room"])
    hold(t, "LEFT", 4)
    to_x(t, 500)
    formed = None
    for i in range(300):
        hold(t, "B" if i % 12 < 3 else "none", 1)
        if find(t, CHARGE_CORE):
            formed = i
            break
    want(formed is not None, "ball: the statue did not become the Charge Beam Core-X: %r", sprites(t))
    t.run(60)
    eye = find(t, CHARGE_EYE, True)
    want(eye is not None, "the Charge Core-X's eye is not there: %r", sprites(t))
    if eye is None:
        return
    t.write(SPRITES + eye["i"] * 0x38 + 0x14, 16, 0)
    rest = None
    for i in range(900):
        t.write(SOMA_HP, 16, 9999)
        t.run(1)
        c = find(t, CHARGE_CORE)
        if c and c["pose"] == POSE_RESTING:
            rest = c
            break
    r["rest"] = rest
    want(rest is not None, "the core did not go to its target: %r", sprites(t))
    if rest is None:
        return
    t.run(30)

    def jump(tag, height):
        c = find(t, CHARGE_CORE)
        t.write(SPRITES + c["i"] * 0x38 + 2, 16, CORE_FLOOR_Y + 1 - height)
        put_at(t, c["x"], CORE_FLOOR_Y)
        t.run(8)
        y0 = t.read(F_Y, 16)
        feet, core_low, got = y0, None, None
        t.keys("A")
        for f in range(70):
            if f == 40:
                t.keys("none")
            t.run(1)
            feet = min(feet, t.read(F_Y, 16))
            c = find(t, CHARGE_CORE)
            if c is None:
                break
            core_low = c["y"] if core_low is None else max(core_low, c["y"])
            if c["pose"] == POSE_ABSORBED:
                got = f
                break
        t.keys("none")
        j = r[tag] = {"core_over_feet_px": height / 4.0, "feet_rise_px": (y0 - feet) / 4.0, "absorbed_on": got,
                      "his_top_px": (y0 - feet + CORE_TOP_K) / 4.0,
                      "core_bottom_px": None if core_low is None else (y0 - core_low - CORE_HALF) / 4.0}
        t.shot(os.path.join(out, "core-reach-%s.png" % tag))
        t.run(20)
        return j

    hi = jump("high", 448)
    want(hi["absorbed_on"] is None, "high: a plain jump took a core 112 px over his feet: %r", hi)
    worst = jump("worst", 390)
    want(worst["absorbed_on"] is not None, "worst: a plain jump did not take a core 97.5 px over his feet: %r", worst)


def soma_core_reach(check="soma-core-reach"):
    return run(check, core_reach, MUT)


def soma_boss_zazabi(check="soma-boss-zazabi"):
    return run(check, zazabi, MUT)


def soma_boss_serris(check="soma-boss-serris"):
    return run(check, serris, MUT, pickups=True)


def soma_boss_megax(check="soma-boss-megax"):
    return run(check, megax, MUT, pickups=True)


def soma_boss_wide(check="soma-boss-wide"):
    return run(check, wide, MUT, pickups=True)


def soma_boss_yakuza(check="soma-boss-yakuza"):
    return run(check, yakuza, MUT, pickups=True)


def soma_boss_nettori(check="soma-boss-nettori"):
    return run(check, nettori, MUT, pickups=True)


def soma_boss_nightmare(check="soma-boss-nightmare"):
    return run(check, nightmare, MUT, pickups=True)


def soma_boss_nightmare_gravity(check="soma-boss-nightmare-gravity"):
    return run(check, nightmare_gravity, MUT, pickups=True)


def soma_boss_ridley(check="soma-boss-ridley"):
    return run(check, ridley, MUT, pickups=True)


def soma_boss_box2(check="soma-boss-box2"):
    return run(check, box2, MUT, pickups=True)


def soma_boss_omega(check="soma-boss-omega"):
    return run(check, omega, MUT)


def soma_boss_omega_vanilla(check="soma-boss-omega-vanilla"):
    return run(check, omega, MUT, base="vanilla")


def soma_boss_escape(check="soma-boss-escape"):
    return run(check, omega_holy, MUT)


def soma_boss_arachnus(check="soma-boss-arachnus"):
    return run(check, arachnus, MUT)


def soma_boss_box(check="soma-boss-box"):
    return run(check, boxes, MUT)


CHECKS = {"soma-boss-charge": soma_boss_charge, "soma-boss-zazabi": soma_boss_zazabi,
          "soma-boss-serris": soma_boss_serris, "soma-boss-megax": soma_boss_megax,
          "soma-boss-wide": soma_boss_wide, "soma-boss-yakuza": soma_boss_yakuza,
          "soma-boss-nettori": soma_boss_nettori, "soma-boss-nightmare": soma_boss_nightmare,
          "soma-boss-ridley": soma_boss_ridley, "soma-boss-box2": soma_boss_box2, "soma-boss-omega": soma_boss_omega,
          "soma-boss-omega-vanilla": soma_boss_omega_vanilla,
          "soma-boss-nightmare-gravity": soma_boss_nightmare_gravity, "soma-boss-arachnus": soma_boss_arachnus,
          "soma-boss-box": soma_boss_box, "soma-boss-escape": soma_boss_escape,
          "soma-core-reach": soma_core_reach,
          "soma-ridley-wall": lambda check="soma-ridley-wall": run(check, ridley_wall, MUT, pickups=True),
          "soma-yakuza-fx": lambda check="soma-yakuza-fx": run(check, yakuza_fx, MUT, pickups=True)}
