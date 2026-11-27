/* Soma as the visitor in Fusion: every number of decision H4 in one place (docs/design/m3-soma-in-fusion.md 5).
 * Provisional, from port-soma-hud-menu.md section 3 as its verifier corrected it. All tunable; none is seed data yet. */
#ifndef SOMA_NUMBERS_H
#define SOMA_NUMBERS_H

/* A first visit with no valid record: Soma's own new-game HP and MP in Aria's terms. 320 VERIFIED in Aria by the
 * soma-fix stage (port-soma-all.md 2.4); 120 ASSUMED (the test unit's figure, not measured). */
#define SOMA_FRESH_HP 320
#define SOMA_FRESH_MP 120

/* Damage in: Fusion's contact damage (as Fusion measured it for Samus: after her suit, capped by her energy) is read
 * as an Aria ATK and Aria's own rule applied: damage = 2 x c x ATK - DEF, at least 1 (DamagePlayer, vanilla Aria
 * 0x08021654). c = SOMA_DMG_IN_NUM / SOMA_DMG_IN_DEN = 1.0. PROVISIONAL, for the lead. m8 47: DEF is his own, as Aria
 * computes it from his CON and what he wears (combat.c sc_bal); SOMA_DEF is now only a new Soma's (11, measured) and
 * the figure the soma-balance check's mutation puts back. m8 58: the figure is first read as an Aria ATK by the area
 * he is in (SOMA_DMG_IN_KNOTS, below); bosses' hits are not. */
#define SOMA_DMG_IN_NUM 1
#define SOMA_DMG_IN_DEN 1
#define SOMA_DEF 11

/* Damage out: what an attack of his is worth in Aria (m8 47: his ATK for a swing, Aria's rules with STR and INT for
 * his souls; combat.c) divided by K = 10 into Fusion health, the remainder carried per sprite slot. PROVISIONAL, for
 * the lead: a new Soma's Knife (ATK 15) is 1.5 a swing; a median regular enemy (9 health) takes 6 swings
 * (port-soma-hud-menu.md 3, which chose 10 for ATK 15). Since round 6 his weapon's hit is first scaled by
 * SOMA_SWING_NUM / SOMA_SWING_DEN (below): the Knife 2.2. */
#define SOMA_DMG_OUT_K 10

/* Lane R, round 6 (docs/design/m11-soma-elements.md 13; the lead, 2026-11-20: "The primary issue with damage scaling is
 * that Soma's red souls are too strong compared to his weapons. Leave the red soul strength where it is and scale up the
 * weapon a little"). His weapon's hit (a swing, a thrown weapon's shot: soma.c swing_hit) on a sprite that is no boss
 * is worth Aria's figure x NUM / DEN before SOMA_DMG_OUT_K: x 3 / 2 makes a new Soma's Knife 2.2 a swing (Samus's
 * plain beam is 2 a shot), Durandal 10.2 (the spear and her missile are 10) and Claimh Solais 16.3. His souls keep
 * SOMA_DMG_OUT_K alone; bosses keep BOSS_DMG_OUT_K alone (there a Knife swing is already about the spear: 12 against
 * 11.4 at level 10). PROVISIONAL: proposed by lane R for the lead to judge in play. */
#ifndef SOMA_SWING_NUM
#define SOMA_SWING_NUM 3
#endif
#ifndef SOMA_SWING_DEN
#define SOMA_SWING_DEN 2
#endif

/* m8 49 (moved from boss.c, lane B's B2): K against bosses and their Core-X (boss.c boss_k). PROVISIONAL, for the lead.
 * Lane B chose 4 to make his first red soul worth about Samus's missile (10, mf NORMAL_MISSILE_DAMAGE) with the soul's
 * multiplier (45) as its worth; with Aria's own rule (m8 47) the Winged Skeleton's spear is worth 19 for a new Soma, so
 * 2 keeps lane B's reason (9.5 a spear). The Knife is then 7.5 a swing against a boss (15 / 2): about one swing every
 * 30 frames against her beam's 2 a shot, near her uncharged rate (INFERRED, not measured). */
#ifndef BOSS_DMG_OUT_K
#define BOSS_DMG_OUT_K 2
#endif

/* Lane SX, batch 14 (the lead, 2026-11-26: "The Mimic Soma needs way more health and a bit less strength"; m14-sox.md
 * 13.1). PROVISIONAL, the lead's to confirm. The mirror's health when it takes the SA-X: MIMIC_HITS of his ordinary
 * swings on it (its own swing's figure, his, / BOSS_DMG_OUT_K), never less than Fusion's (350); measured before, with
 * the lead's playtest save (level 30, Death's Sickle): 350, four of his swings. Every hit of its own on him (its swing,
 * its souls, its body's touch) is worth MIMIC_STR_NUM / MIMIC_STR_DEN of its figure: 316 of his 668 HP a swing before
 * (three kill him), 216 now (four). */
#define MIMIC_HITS 14
#define MIMIC_STR_NUM 3
#define MIMIC_STR_DEN 4
/* Lane M, batch 16 (the lead, 2026-11-27: "A: 200-frame lockout"; m14-sox.md 15.6): once a freeze begins on the
 * mirror, none of his freezing attacks can begin or renew a freeze on it for MIMIC_FREEZE_LOCK frames (the SA-X's 80
 * frozen, then 120 free); they hurt it meanwhile as his other attacks do. */
#define MIMIC_FREEZE_LOCK 200
/* Since m8-soma-engine-r3 4 (E10) BOSS_DMG_OUT_K is his swings' and blue souls' scale against bosses only: his red souls
 * take from a boss's sprite what they take from any other (below), as Samus's missile does. */

/* m8-soma-engine-r3 4 (E10; the lead, 2026-11-18: "The red soul strength balancing is way too low. Make winged skeleton
 * the strength of a single regular missile and scale the other red soul strength from there"). PROVISIONAL, for the
 * lead. A red soul's hit takes, from any sprite weak to it (bosses' included), Aria's own figure for the soul (combat.c
 * red_worth: STR x m / 10 + INT / 4 + 6m, m its multiplier, the soul record's +0xA) over that figure for the Winged
 * Skeleton's spear (m 45) at SOMA_RED_AT_STR and SOMA_RED_AT_INT (a new Soma's: 45 + 2 + 270 = 317), times
 * SOMA_RED_MISSILE, what Samus's normal missile takes from a sprite weak to missiles (mf NORMAL_MISSILE_DAMAGE, passed
 * to ProjecileDealDamage by ProjectileNormalMissileHitSprite; MARS's MissileDamage is 10 too; measured 10 from Sector 1
 * room 21's Zebesian by the soma-redsouls check). The remainder is kept per sprite slot. For a new Soma (STR 10,
 * INT 11) a hit takes:
 *   Winged Skeleton's spear (45)  10.0    (Aria 19 a hit; the station took 1.9 before)
 *   Slime (140)                   31.0    (Aria 61; was 6.1), every 16 frames while it touches
 *   Mandragora (400)              88.4    (Aria 175; was 17.5), once a throw, from sprites weak to power bombs
 *   lane O's red souls (round 3, its branch), by the same rule: Bat (60) 13.3, Skeleton (75) 16.6, Merman (65) 14.4
 * so each is the spear's figure times the ratio of the multipliers, but for Aria's INT / 4 (Mandragora 88.4 against
 * 400 / 45 x 10 = 88.9). They grow with his STR and INT as in Aria: at STR 20, INT 41 the spear takes 11.7, Mandragora
 * 101.3. Reading, for the lead: the anchor is a new Soma, so that his levels still make his souls stronger; to keep
 * the spear at one missile whatever his level, the anchor would be his own STR and INT instead. */
#define SOMA_RED_MISSILE 10
#define SOMA_RED_AT_STR 10      /* a new Soma's STR and INT (cvaos sub_08033CAC; measured, m8-soma-mode.md 47) */
#define SOMA_RED_AT_INT 11

/* m8 49: the damage a boss or its Core-X does to him (life.c, by boss.c boss_sprite): its Fusion figure x NUM / DEN
 * before his own rule (2 x figure - DEF). PROVISIONAL, for the lead: 1 / 1, no boss factor. Measured standing still
 * against Samus in the same fights (tools/spikes/soma-bosses/drive.py, the MARS mode image; m8-soma-mode.md 49): the
 * Charge Core-X's touch and shot cost her 15 and 30 of 99 energy, him 19 and 49 of 320 HP, and he lasted about 750
 * frames where she lasted about 370; Zazabi cost her 99 inside its grab after about 1,550 frames, him 59 a touch (its
 * grab is dropped for him) and he lasted about 1,165. On the two fights he already lasts about as long as she does,
 * so no factor is proposed until the lead has played them. */
#define BOSS_DMG_IN_NUM 1
#define BOSS_DMG_IN_DEN 1

/* The thrown soul's MP cost (soma.c soul_throw). */
#define SOMA_SOUL_MP 5

/* Moves granted to the visitor (soma.c SomaState +0x22: bit 0 back-dash, bit 1 slide, bit 2 double jump). Back-dash and
 * slide are Soma's own moves from the start of Aria (ASSUMED from the game; the soma-fix stage could not start either
 * in its Aria runs, port-soma-all.md 2.4, so this is not measured). The slide is what lets him through Fusion's
 * one-block (16 px) passages: an arrival there starts crouched (14 px) and only a slide moves him. Double jump is a
 * soul (Malphas) and is not granted: the record's soul bits are not read yet. */
#define SOMA_VISITOR_ABILITIES 0x03
/* m8 (the lead, 2026-11-17, the Soma mode: "Free back dash, no free slide"): in the playtest mode's image the visitor
 * is given the back-dash only; the slide comes from his record (Skeleton Blaze, ability soul 1), so it is to him what
 * the Morph Ball is to Samus (docs/design/m8-soma-mode.md 3.1). Other images keep both. */
#define SOMA_MODE_ABILITIES 0x01
/* Lane PB (docs/design/m15-playtest-station.md 1; the lead, 2026-11-22: "Soma should not have slide on the station by
 * default, and air slide should be linked to it"): the Soma mode's station rules hold in the randomizer's images too
 * (the one item pool, AOF_ONE_POOL), whose Soma owns only what the seed gives him: the back-dash given and the slide
 * from his record (hero.c), his slide begun in the air with it, and the Buer hop (soma.c). Until R2 they were built
 * into the playtest mode's images only (AOF_SAMUS_MODE), so a randomizer Soma slid from New and had neither of the
 * other two. Lane X2's slide out of a passage he is stuck in (soma.c passage_stuck) holds in every image. */
#define SOMA_OWN_MOVES (AOF_SAMUS_MODE || AOF_ONE_POOL)

/* ---- soma-life (docs/design/m4-soma-life.md): his life on the station. One block. ----
 * Refills: Fusion's energy read as HP and its missiles as MP. An X gives Samus 10 energy (yellow) or 2 missiles
 * (green), a red X 500 and 100, a recharge pad 10 a step (mf x_parasite_util.c, sprite_util.c). x3 and x4 keep the
 * share of a fresh hero's figure about equal (10 of her 99 energy is 30 of his 320 HP; 2 of her 10 missiles is 8 of
 * his MP). ASSUMED acceptable; a decision for the lead. Capped by the maxima of his record. */
#define SOMA_REFILL_HP_NUM 3
#define SOMA_REFILL_HP_DEN 1
#define SOMA_REFILL_MP_NUM 4
#define SOMA_REFILL_MP_DEN 1
/* An absorbed X's energy as HP (the lead, 2026-11-18: "Yellow X give 30HP currently, it should be 10"): one HP an
 * energy unit, so a yellow X gives 10 HP (a red X 500, a Core-X 400, both capped by his maximum). Its missiles stay
 * SOMA_REFILL_MP_NUM MP each; the recharge pads keep SOMA_REFILL_HP_NUM. */
#define SOMA_X_HP_NUM 1

/* The room's own damage (heat, cold, lava, acid): HP per tick, at the tick rate Fusion uses for a Samus with no suit
 * (life.c hazard_step). Samus loses 1 energy of 99 a tick; 3 of 320 kills a fresh Soma in the same time. Her suits
 * do not protect him (decision, m4-soma-life.md 5). */
#define SOMA_HAZARD_HP 3

/* Being hurt, measured in Aria (tools/spikes/soma-life/aria_measure.py, castle corridor 00-00, a zombie's touch,
 * twice): the hurt animation (list index 14) lasts 27 frames, he is not moved (his x changes by 0.5 px and comes
 * back), and the next hit landed 50 frames after the first with the enemy standing on him. So: 27 frames without
 * control, no push, 50 frames of invincibility (an upper bound of Aria's). SOMA_HURT_PUSH 1 gives back the push this
 * unit had before (1.5 px/f for 16 frames with a hop: the study's figure, never measured in Aria). */
#define SOMA_FLINCH_FRAMES 27
#define SOMA_IFRAMES 50
#define SOMA_HURT_PUSH 0
/* Lane O2 (m8-soma-souls.md 8): with Iron Golem a hit sets 30 frames (Aria +0x78 = 0x1E, read at 0x0801B536); the
 * zombie of 00-00 touched him again 30 frames after the first touch (tools/spikes/soma-souls/o2_hits.py), 50 without. */
#define SOMA_IG_IFRAMES 30

/* m5 (docs/design/m5-station.md, the lead's rule of 2026-11-12: the station copies the castle). Aria's hit in mid-air,
 * measured (tools/spikes/station/aria_hits.py, five hits by contact in 00-03 and 00-05). Values in soma.c's units
 * (1024 per px). On the frame after the hit he is thrown away from the enemy at 1.5 px/frame and up at 2.0 px/frame
 * (soma.c KNOCK_VX, KNOCK_VY); in the air the sideways speed falls by 1/128 px each frame. Animation 17 when the push
 * is backwards (the enemy in front of him), 16 when it is forwards (from behind). On landing animation 19 for 28
 * frames while the sideways speed falls by 0.1875 px each frame to rest, then animation 10 for 6 frames; then he
 * stands. No control from the hit to the standing frame (ASSUMED: the measurement pressed nothing). On the ground he
 * is not pushed: the walking speed he had runs out at 0.5 px each frame (1.5, 1.0, 0.5, 0) under the flinch. */
#define SOMA_KNOCK_AIR_DEC 8            /* 1/128 px/frame */
#define SOMA_KNOCK_LAND_DEC 192         /* 0.1875 px/frame */
#define SOMA_KNOCK_LAND_FRAMES 28       /* animation 19 */
#define SOMA_KNOCK_RISE_FRAMES 6        /* animation 10 */
#define SOMA_FLINCH_DEC 512             /* 0.5 px/frame */

/* m5 (the lead's play report: "Soma's moves in the station seem quite loud compared to Samus"). Measured on the MARS
 * demo (2026-11-12): his jump and hers play at the same channel volume on Fusion's driver (68 and 65 of Fusion's
 * scale, both envelopes 255, master volume 15; his is 67/65 in Aria too), but Aria's recordings are hotter: his jump
 * sample has an RMS of 64.1 against her 25.8 (peaks 120 and 122). His sounds on the station play at this track volume
 * (Fusion's own control, mf audio_wrappers.c unk_2d90: 0x40 = as recorded): 25/64 = 0.39 makes his jump as loud as
 * hers (68 x 64.1 x 0.39 = 65 x 25.8 x 1.0). One figure for all his sounds, so their balance among themselves is
 * Aria's; only the jumps were compared. */
#define SOMA_SND_VOL 25

/* m8 experience (docs/design/m8-soma-mode.md 20; the lead's decision 8: "from each Fusion enemy's health, scaled to
 * vanilla Aria's curve, tuned after a first play"). A station enemy he kills gives its spawn health in Fusion's stat
 * table times SOMA_EXP_PER16[Fusion area] / 16, at least 1. Provisional, from tools/spikes/soma-mode/exp_scale.py:
 * for each area, the castle's experience (every non-boss enemy placed, once) over the area's own enemy health, the
 * station's areas in vanilla Fusion's order against the castle's in vanilla Aria's: Main Deck = Castle Corridor,
 * Sector 1 = Chapel and Study, Sector 2 = Dance Hall and Inner Quarters, Sector 4 = Floating Garden and Clock Tower,
 * Sector 3 = Underground Reservoir, Sector 6 = the Arena and the Top Floor, Sector 5 = the Forbidden Area and the
 * Chaotic Realm. So an area cleared once gives about what its castle areas give. Indexed by Fusion's area number. */
#define SOMA_EXP_PER16 { 10, 12, 45, 206, 41, 255, 941 }
#define SOMA_F_SPRITES 207      /* Fusion's primary sprite ids (mf PSPRITE_END) */

/* m8-soma-mode.md 58 (the lead, 2026-11-19: "Damage scaling for enemies seems to be off. Some enemies hit really hard,
 * some hit for almost nothing. Need more balance and to respond to Soma's defense values"). PROVISIONAL, for the lead.
 * Fusion's contact figures hardly grow from area to area (the median enemy kind 42 to 63 everywhere) and spread from 3
 * to 120 inside one area, where Aria's enemies' ATK grows by area (the Corridor's median 14, the late castle's 52) and
 * spreads less; 2 x figure - DEF (above) cost a new Soma 19 to 181 in the Main Deck (the Corridor's enemies: 1 to 43).
 * Now a sprite's figure (life.c soma_damage_in) is read as an Aria ATK by its area: the area's lowest, median and
 * highest figure (the enemy kinds placed there, tools/spikes/soma-mode/notes_1119c.py damage) map onto the lowest,
 * median and highest ATK of the castle areas it stands for (SOMA_EXP_PER16's pairs: Main Deck = Castle Corridor,
 * Sector 1 = Chapel and Study, ...), straight lines between, proportional below the lowest and above the highest; then
 * Aria's own rule 2 x ATK - DEF, at least 1. Per Fusion area: F low, F median, F high, ATK low, ATK median, ATK high.
 * Bosses keep BOSS_DMG_IN (2 x figure - DEF). */
#define SOMA_DMG_IN_KNOTS { { 15, 63, 96, 6, 14, 27 }, { 4, 42, 100, 6, 17, 32 }, { 8, 44, 86, 13, 25, 53 }, \
                            { 28, 50, 78, 6, 42, 65 }, { 10, 45, 120, 19, 34, 65 }, { 3, 53, 120, 12, 52, 85 }, \
                            { 3, 48, 60, 28, 52, 75 } }
/* m8-soma-mode.md 58: what sprites take from Fusion's energy themselves (the blue X's drain, 3 a frame for 23 frames;
 * Zazabi's and Yakuza's constant damage) is summed while it goes on and charged to him by the rule above as one hit,
 * a part each frame; a gap of this many frames ends the sum. */
#define SOMA_DRAIN_GAP 16

/* Lane P, round 5 (m8-soma-pickups.md 32; the lead, 2026-11-20: canisters break by a hit, not by touch): in images
 * built with --soma-pickups every call of the unit to Fusion's ClipdataProcess goes through pickups.c soma_pk_clip,
 * which lets one of his hits on a standing canister break it and then makes the call. Every file that calls it
 * includes this header (reds.c and souls.c since round 5). */
#ifdef SOMA_PICKUPS
#define sa_ClipdataProcess soma_pk_clip
#endif

#endif
