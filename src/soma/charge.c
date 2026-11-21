/* charge.c - Lane C, round 6: Soma's charged swing, the lead's charge beam for him (docs/design/m13-charged-swing.md;
 * the lead, 2026-11-20: "Let's try the charged swing ... Same charge time as Fusion / Same multiplier as Fusion / No MP
 * cost / Works in air and crouched, as Fusion / Try Fusion charge glow and sound / Use variant B1 on next playtest").
 *
 * Holding B charges; letting go with a full charge swings once more as Fusion's charged beam: soma.c swing_hit gives
 * that swing the charged beam's weakness and multiplies its worth by 3 (the lead, 2026-11-20, after round 6: "Let's
 * go with 3x on all": every sprite, bosses included, every weapon class, heavy weapons included; Fusion's own ratio,
 * measured below, is 5). Measured on Samus first
 * (tools/spikes/charged-swing/samus_charge.py, vanilla and the MARS demo base the same; m13 2):
 *  - the counter is mf gSamusData.chargeBeamCounter's rule (mf samus.c SamusCheckShooting): 1 on B's press frame, one
 *    more each frame B is held, full at 64 (CHARGE_BEAM_THRESHOLD: the 64th frame held, measured), and from 79
 *    (CHARGE_BEAM_MAX_THRESHOLD) back to 64;
 *  - the multiplier: the Charge Beam's shot does 2 a part uncharged and 10 a part charged (mf projectile.c
 *    ProjectileChargeBeamHitSprite and ProjectileChargedChargeBeamHitSprite, read; measured on a Hornoad): 5, which
 *    the lead then set to 3 for him;
 *  - the sounds (Fusion's track group 3): the charging sound 0xE1 from the frame the counter reaches 16
 *    (CHARGE_BEAM_START_THRESHOLD), stopped if B is let go before full; the charged sound 0xE2 the frame after full and
 *    every 16 frames after; the charged shot's 0xED on the frame B is let go (mf particle.c ParticleChargingBeam);
 *  - the glow: from full, her palette steps through four of mf sSamusPal_ChargingChargeBeam_BothRows (0, 1, 2 and 1
 *    again), 4 frames each, by (counter - 64) >> 2 (mf samus.c SamusUpdatePalette).
 *
 * His own choices (m13 3), where Fusion's beam has no counterpart:
 *  - **The ordinary swing is not delayed.** A press of B swings at once, as before; the same press starts the count,
 *    as Fusion's press both fires and starts the counter. So a held B is an ordinary swing followed, once full and let
 *    go, by the charged one.
 *  - **Let go before full, nothing.** Fusion fires a second uncharged shot when B is let go past 0.4 of the charge;
 *    for him that would be a second swing on every press held longer than 26 frames. Aria swings on the press only.
 *  - **UP+B starts no charge** (the red soul's keys, as Fusion's missile keys charge no beam); B held counts as
 *    Fusion's does, a fresh press or not, once UP is let go.
 *  - **A full charge let go while he cannot swing** (a swing or throw still running, a knockback, a slide) is kept and
 *    swings on his first frame that can, as Fusion's charged shot asked for during a hurt pose is fired after it.
 *  - **The charge counts** wherever his frame reads keys as himself: standing, walking, in the air, crouched, in a
 *    slide or back-dash, during a swing or throw, in a knockback (Fusion counts in her hurt poses), on a ladder or a
 *    ledge. **It is dropped** where Fusion drops hers (her morph ball, a pose lock, a freeze, a grab, a ride): Samus's
 *    code carrying his body (an elevator, a pad, a save), a freeze, Zazabi's or Yakuza's grab, the Omega Metroid's
 *    swipe hold, the Giant Bat's flight, his death, and Samus becoming the hero. A frame whose keys are withheld (the
 *    first frame after a pause, Catoblepas's breath, the Omega's hold frames) neither counts nor lets go.
 *  - **A door**: a charge of 16 or more is full on the other side, as Fusion's SamusInit makes hers.
 *  - **The glow** is the four steps of Fusion's, at Fusion's times, on his body's and his weapon's rows: his colours
 *    blended towards one colour by a strength a step, the colour and strengths the least-squares fit of her four
 *    palettes against her own (31, 16, 17 and 8, 17, 21, 17 of 32; tools/spikes/charged-swing/glow_fit.py). His
 *    palette is not hers, so hers cannot be copied; the hurt flash and the other effects win over it, as hers do.
 *  - **B1**: he has the charged swing only once he holds it: bit 0 of his record's status byte +8 (record +0x1A8;
 *    the castle keeps it, src/aria/doppel.c), given by the Charge Core-X's spot (pickups.c, kind 8).
 *
 * RAM: IWRAM 0x03006E60-0x03006E7F, lane C's round-6 range (the coordinating session's r6-ram.md; m3-heroes.md 6).
 * Test defines (each one check's breakage, never in a shipping build): SOMA_CHG_MUT_TIME (full at 60), SOMA_CHG_MUT_MUL
 * (the multiplier 1), SOMA_CHG_MUT_NO_AIR (no count in the air), SOMA_CHG_MUT_NO_CROUCH (no count crouched),
 * SOMA_CHG_MUT_NO_GLOW, SOMA_CHG_MUT_NO_SOUND, SOMA_CHG_MUT_ALWAYS (no item needed), SOMA_CHG_MUT_NO_GIVE (the pickup
 * gives nothing), SOMA_CHG_MUT_PRESS_ONLY (only a fresh press starts a count); soma.c's SOMA_CHG_MUT_PLAIN (the
 * charged swing hits as a plain beam), SOMA_CHG_MUT_HEAVY_CHARGED (a heavy weapon's swing is charged, as before
 * 2026-11-21), SOMA_CHG_MUT_MEGAX_ANY (any swing hurts Mega-X, as before 2026-11-21). */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#define KEY_B 0x0002
#define KEY_UP 0x0040

#ifdef SOMA_CHG_MUT_TIME
#define CHG_FULL 60u
#else
#define CHG_FULL 64u        /* mf CHARGE_BEAM_THRESHOLD, CONVERT_SECONDS(1 + 1/15) */
#endif
#define CHG_MAX (CHG_FULL + 15u)   /* mf CHARGE_BEAM_MAX_THRESHOLD: + CONVERT_SECONDS(.25) */
#define CHG_START 16u       /* mf CHARGE_BEAM_START_THRESHOLD: the charging particle and sound */
#ifdef SOMA_CHG_MUT_MUL
#define CHG_MUL 1u
#else
#define CHG_MUL 3u          /* the lead, 2026-11-20: "Let's go with 3x on all" (Fusion's own part: 10 against 2, x5) */
#endif
#define SND_CHARGING 0xE1u  /* mf SOUND_CHARGE_BEAM_CHARGING */
#define SND_CHARGED 0xE2u   /* mf SOUND_CHARGE_BEAM_CHARGED */
#define SND_FIRE 0xEDu      /* mf SOUND_CHARGED_CHARGE_BEAM_FIRE */
#define GLOW_TO 0x461Fu     /* RGB15 (31, 16, 17): the fit's colour */

extern void sa_SoundPlay(u16 sound);
extern void sa_SoundStop(u16 sound);

#define SH_RECVALID (*(volatile u8 *)0x03006122)        /* hero.c SomaHero +2 */
#define REC ((volatile u8 *)0x0203E800)                  /* hero.c: his record */
#define R_CHG (0x10 + 0x190 + 8)                         /* the record's status byte +8: bit 0 the charged swing */
#define S_GROUNDED (*(volatile u8 *)0x03006002)          /* soma.c struct SomaState +2 */
#define S_MOVE (*(volatile u8 *)0x03006023)              /* soma.c struct SomaState +0x23: 1 crouched */

struct Chg {                /* at 0x03006E60 */
    u8 n;                   /* +0 the charge (Fusion's counter); 0 none */
    u8 pend;                /* +1 a full charge let go: the next swing he can start is the charged one */
    u8 on;                  /* +2 the swing running is the charged swing */
    u8 full;                /* +3 the charged sound's count: 16 the frame the charge is full, then 1 .. 16 */
    u8 go;                  /* +4 this frame's attack tests see a press of B (soma.c: a pending charged swing) */
    u8 have;                /* +5 he holds the charged swing (his record), this frame */
    u8 swings;              /* +6 charged swings started */
    u8 early;               /* +7 charges let go before full */
    u8 drops;               /* +8 charges dropped by a state that keeps none */
    u8 doors;               /* +9 charges made full by a door */
    u8 hits;                /* +A sprites a charged swing hurt */
    u8 gives;               /* +B charged swings given by a pickup */
    u16 lastWorth;          /* +C the last charged hit's worth before the multiplier */
    u16 lastDmg;            /* +E its worth after it */
    u8 snd[3];              /* +10 sounds started: charging, charged, the charged swing's */
    u8 withheld;            /* +13 frames whose keys were withheld while a charge was held */
    u8 lastN;               /* +14 the charge at the last let-go */
    u8 stance;              /* +15 the last charged swing's stance (0 ground, 1 air, 2 crouched) */
};
#define CH (*(volatile struct Chg *)0x03006E60)

static u32 owned(void)
{
#ifdef SOMA_CHG_MUT_ALWAYS
    return 1;
#else
    return SH_RECVALID && (REC[R_CHG] & 1);
#endif
}

/* The charge ends where it is: the charging sound stops if it is sounding (Fusion's particle stops it below full). */
static void end_charge(void)
{
#ifndef SOMA_CHG_MUT_NO_SOUND
    if (CH.n >= CHG_START && CH.n < CHG_FULL)
        sa_SoundStop((u16)SND_CHARGING);
#endif
    CH.n = 0;
    CH.full = 0;
}

/* A state that keeps no charge (soma.c: a ride, a grab, the Omega's hold, a freeze, the bat, his death, Samus the
 * hero). Nothing to do when there is none, so it costs nothing while Samus plays. */
void soma_chg_drop(void)
{
    if (CH.n || CH.pend) {
        end_charge();
        CH.pend = 0;
        CH.drops++;
    }
    if (CH.go)
        CH.go = 0;
}

/* soma.c, at a room load that keeps his speed (a door): Fusion's SamusInit makes a charge of 16 or more full. */
void soma_chg_door(void)
{
    if (CH.n >= CHG_START && CH.n < CHG_FULL) {
        CH.n = (u8)CHG_FULL;
        CH.full = 0;
        CH.doors++;
    }
}

/* One frame of his update, once its keys are known (soma.c soma_update, before any attack test). keys: 1 if the
 * frame read the keys (0: withheld). Returns 1 when this frame's attack tests are to see a press of B (a full charge
 * let go now or before), which soma.c adds to its newly pressed keys. */
u32 soma_chg_frame(u32 in, u32 nw, u32 keys)
{
    CH.go = 0;
    CH.have = (u8)owned();
    if (!CH.have) {
        if (CH.n || CH.pend)
            soma_chg_drop();
        return 0;
    }
    if (!keys) {
        if (CH.n)
            CH.withheld++;
        return CH.pend ? (CH.go = 1) : 0;
    }
    if ((nw & KEY_B) && !(in & KEY_UP)) {
        /* the press: as if charged for one frame (mf SamusCheckShooting); the press swings as before */
        if (CH.n >= CHG_START && CH.n < CHG_FULL)
            end_charge();
        CH.n = 1;
        CH.full = 0;
#ifndef SOMA_CHG_MUT_PRESS_ONLY     /* the soma-charge check's breakage: only a press starts a count, as before */
    } else if ((in & KEY_B) && (CH.n || !(in & KEY_UP))) {
#else
    } else if ((in & KEY_B) && CH.n) {
#endif
        /* held: one more, from 0 too (Fusion counts while B is held, pressed afresh or not: a press his frame did not
         * see, B held into a frame of his, counts on; lane C, 2026-11-21, after the boss checks' bots met it). Held
         * with UP from 0 (the throw's keys), nothing until UP is let go, as Fusion's missile keys charge no beam. */
#ifdef SOMA_CHG_MUT_NO_AIR
        if (!S_GROUNDED)
            return CH.pend ? (CH.go = 1) : 0;
#endif
#ifdef SOMA_CHG_MUT_NO_CROUCH
        if (S_MOVE == 1)
            return CH.pend ? (CH.go = 1) : 0;
#endif
        if (CH.n < CHG_MAX) {
            CH.n++;
        } else {
            CH.n = (u8)CHG_FULL;        /* Fusion's 79 -> 64: the glow's cycle */
        }
#ifndef SOMA_CHG_MUT_NO_SOUND
        if (CH.n == CHG_START) {
            sa_SoundPlay((u16)SND_CHARGING);
            CH.snd[0]++;
        }
#endif
    } else if (CH.n && !(in & KEY_B)) {
        /* let go */
        CH.lastN = CH.n;
        if (CH.n >= CHG_FULL) {
            CH.pend = 1;
            CH.n = 0;
            CH.full = 0;
        } else {
            end_charge();
            CH.early++;
        }
    }
    /* the charged sound: the frame after full, then every 16 frames (the particle's own count: CH.full runs 16 on the
     * frame the charge is full, then 1, 2 .. 16, 1 ..; the sound on each 1) */
    if (CH.n >= CHG_FULL) {
        if (!CH.full) {
            CH.full = 16;
        } else {
            CH.full = (u8)((CH.full & 15) + 1);
#ifndef SOMA_CHG_MUT_NO_SOUND
            if (CH.full == 1) {
                sa_SoundPlay((u16)SND_CHARGED);
                CH.snd[1]++;
            }
#endif
        }
    }
    return CH.pend ? (CH.go = 1) : 0;
}

/* soma.c swing_start: is the swing starting now the charged one? Takes the pending charge. */
u32 soma_chg_take(u32 stance)
{
    CH.on = 0;
    if (!CH.pend)
        return 0;
    CH.pend = 0;
    CH.on = 1;
    CH.go = 0;
    CH.swings++;
    CH.stance = (u8)stance;
#ifndef SOMA_CHG_MUT_NO_SOUND
    CH.snd[2]++;
#endif
    return 1;
}

/* sound.c: the charged swing's sound in place of the weapon's (Fusion's charged shot), 0 in a mutation that has none. */
u32 soma_chg_fire_sound(void)
{
#ifdef SOMA_CHG_MUT_NO_SOUND
    return 0;
#else
    return SND_FIRE;
#endif
}

/* soma.c swing_step: the swing ended (its clock is 0). */
void soma_chg_swing_over(void)
{
    CH.on = 0;
}

/* soma.c swing_hit: the swing running is the charged swing. */
u32 soma_chg_on(void)
{
    return CH.on;
}

/* soma.c swing_hit: a charged hit's worth (Aria's figure after the elements, before the scale). */
u32 soma_chg_worth(u32 d)
{
    if (!CH.on)
        return d;
    CH.hits++;
    CH.lastWorth = (u16)d;
    d *= CHG_MUL;
    CH.lastDmg = (u16)d;
    return d;
}

/* soma_gfx.c: the glow's strength (of 32) on his body's and weapon's rows this frame, 0 none; *to its colour. */
u32 soma_chg_glow(u16 *to)
{
#ifdef SOMA_CHG_MUT_NO_GLOW
    (void)to;
    return 0;
#else
    static const u8 STEP[4] = {8, 17, 21, 17};
    if (CH.n < CHG_FULL)
        return 0;
    *to = (u16)GLOW_TO;
    return STEP[((CH.n - CHG_FULL) >> 2) & 3];
#endif
}

/* pickups.c give(), kind 8 (the seed's "special" things), index 0: the charged swing, into his record. */
void soma_chg_give(u32 i)
{
#ifndef SOMA_CHG_MUT_NO_GIVE
    if (i == 0)
        REC[R_CHG] |= 1;
#endif
    CH.gives++;
}
