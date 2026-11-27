/* Lane S, round 5 (docs/design/m12-sax-soma.md): a Soma in the SA-X's place.
 *
 * While Soma is the hero, the SA-X boss's first phase is a Soma (the mirror): his body's frames recoloured, the set he
 * wears when the fight begins (his weapon, his red soul, his figures), moving as he moves (his walk, his jumps and
 * their arcs, the back-dash, his swing and his throw), by an AI of its own (the lead, 2026-11-19: "Move like Soma").
 * Fusion's SA-X sprite still gives the fight its slot, its health and its hitbox, and its defeat path: at 0 health the
 * sprite's pose becomes 0x51 and Fusion's own SaXBoss runs from there on (mf sa_x_boss.c SaXBossKneelingInit, the
 * kneel of 2 + 2 seconds, SaXBossTransformingIntoMonster, the monster spawned in the same slot's place, then the
 * Core-X), with the mirror drawn kneeling until the monster comes.
 *
 * The hook: the primary sprites' AI table word of PSPRITE_SA_X_BOSS (0xC0; vanilla and MARS 0x0879A59C, the word
 * 0x0801B251 on both: patches.json "soma-sax-boss"). Samus as the hero: Fusion's SaXBoss, nothing else. Soma: Fusion's
 * SaXBoss for its set-up and its wait (poses below 0x45: hidden, MARS's go-mode test, the screen shake, the music);
 * from the frame it appears (pose 0x45) the mirror; at 0 health Fusion's again.
 *
 * Nothing of either game is copied: the mirror's numbers are soma.c's (measured in Aria), its pictures and data are
 * Aria's own read from the Aria half (soma_gfx.c's pages and animations, weapons.c's weapon tables), its red soul is
 * lane O's own code run on the mirror's slots (the interface below).
 *
 * Resources (m3-heroes.md 6): IWRAM 0x03006C40-0x03006C4F (struct Mh: the owner byte, on, the slot), EWRAM
 * 0x02019C00-0x02019DFF (struct Mir), OBJ tiles 0x200-0x23F (his body: the SA-X's own frame tiles) and 0x280-0x2FF
 * (the weapon's 16 x 4 sheet), OBJ rows 8 (his body) and 10 (the weapon), OAM matrix 23 (the heavy weapon), patch
 * site 0x0879A59C; only in the SA-X's room while the mirror is drawn. m12 12 (the second night): its Slime and
 * Mandragora in OBJ 0x300-0x30D, 0x320-0x32D with row 11 (lane S's own), its blue soul's picture (Buer's wheels,
 * Flying Armor's armour) in the SA-X's beam tiles 0x240-0x247, 0x260-0x267 with its beam row 9, its sounds on Fusion's
 * track group 5 (the SA-X's own). Round 6's third batch (m12 16): IWRAM 0x03006FC0-0x03006FDB (struct Mx: its
 * knockback's count, its set followed mid-fight, its gun, its Chronomage's slowdown of him, its hand-over to Fusion's
 * transformation), and the SA-X's own frames and colours copied for it while he is the hero (mirror_sax_frames). The
 * final playtest batch (m12 17): IWRAM 0x03006D34-0x03006D3F (struct Ma: its place against the screen, its tell).
 *
 * The red-soul interface (agreed with lane O, shared notes lane-S-sax-soma.md): the mirror's red soul is thrown with
 * lane O's entry points (souls.c souls_red_kind, _begin, _step, _draw, _transfer, _palette) on the mirror's own
 * struct Spear slots 4 and 5. Around each call lane O's owner record is set (reds.c reds_owner, m8-soma-souls.md 14.13;
 * switched to at round 5's integration, m12-sax-soma.md 8.1) and soma.c's S_X, S_Y hold the mirror's place; while it
 * is, combat.c sc_red_hits and sc_stone_hits hand the box to the record's hit (own_hit: mirror_red_hits, the box
 * against the hero), missile_box breaks nothing, and reds.c's kinds draw in the mirror's own tiles 0x300-0x31C and
 * 0x320-0x33C, row 11 and OAM matrices 17-22. MH.owner is still 0xA5 around the calls, now a marker for the checks. */

#include "numbers.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef signed short s16;
typedef signed char s8;
typedef int s32;
typedef unsigned u32;

/* ---- build defines (test images only) ----
 * SOMA_MUT_SAX_OLD          the mirror never comes: Fusion's SA-X as before (the soma-sax checks' first breakage)
 * SOMA_MUT_MIRROR_SWING     the mirror's swing hurts nothing
 * SOMA_MUT_MIRROR_SOUL      the mirror's red soul hurts nothing
 * SOMA_MUT_MIRROR_NO_KNEEL  at 0 health the mirror goes on (the defeat path never begins)
 * SOMA_MUT_MIRROR_FLOAT     the mirror's jump is the SA-X's arc, not Soma's (a gravity of 1/8 px a frame per frame)
 * SOMA_MUT_MIRROR_NO_BLUE   the mirror does not dash with Black Panther
 * SOMA_MUT_MIRROR_NO_DRAW   the mirror is not drawn (no OAM entries of its own)
 * SOMA_MUT_MIRROR_FIGS     its hits are worth Fusion's figure for the SA-X (99), not its own
 * SOMA_MUT_MIRROR_NO_SLIME  the mirror throws no Slime (refused, as before m12 12)
 * SOMA_MUT_MIRROR_NO_MANDRAGORA  the mirror throws no Mandragora (refused, as before m12 12)
 * SOMA_MUT_MIRROR_NO_BUER   the mirror never puts Buer's wheels out
 * SOMA_MUT_MIRROR_NO_ARMOR  Flying Armor does nothing for the mirror (no float)
 * SOMA_MUT_MIRROR_SILENT    the mirror starts no sound
 * SOMA_MUT_MIRROR_NO_KICK   the mirror never dive-kicks (round 6, m12 13.3)
 * SOMA_MUT_MIRROR_NO_STONE  its Catoblepas clouds petrify nothing (round 6, m12 14.1)
 * SOMA_MUT_MIRROR_NO_HEAL   its Alura Une and Persephone heal the SA-X nothing (round 6, m12 14.2)
 * Round 6's third batch (m12-sax-soma.md 16):
 * SOMA_MUT_MIRROR_KNOCK_OLD its hits push him by the hit box's middle and never past Aria's flinch on the ground (16.1)
 * SOMA_MUT_MIRROR_SET_FIXED its set stays the one he wore when the fight began (16.2)
 * SOMA_MUT_MIRROR_GUN_OLD   its gun (class 4) and whip (class 5) have no attack box (16.3)
 * SOMA_MUT_MIRROR_COCK_OLD  its Cockatrice hurts him and petrifies nothing (16.4)
 * SOMA_MUT_MIRROR_CHRONO_OLD  its Chronomage slows nothing (16.5)
 * SOMA_MUT_MIRROR_MORPH_OLD  crouched until the monster comes, no hand-over to Fusion's transformation (16.6)
 * SOMA_MUT_SAX_OMEGA_OLD    the SA-X's own frames are not copied while Soma is the hero (the Omega's cutscene, 16.7)
 * SOMA_MUT_MIRROR_COCK_NEAR  its Cockatrice beam Aria's own (not aimed at him) and thrown only within 40 px (16.10)
 * SOMA_MUT_MIRROR_CHRONO_NO_NEG  its Chronomage's clock shows no negative palettes (16.10)
 * The final playtest batch (m12-sax-soma.md 17):
 * SOMA_MUT_MIRROR_AIR_OLD   its rises are not kept under the screen's top, it attacks unseen, no tell before a dive
 * Lane M, batch 16 (m14-sox.md 15.1):
 * SOMA_MUT_MIRROR_THAW_SLOW  it thaws 1 a frame (Fusion's other sprites' rate, mf SpriteUtilUpdateFreezeTimer), not
 *                           the SA-X's 3 (mimic-freeze's breakage)
 * SOMA_MUT_MIRROR_NO_FREEZE_LOCK  no lockout: every freezing hit freezes it again or renews it, as before (mimic-freeze)
 * MIRROR_PROF               the frame's scanlines (VCOUNT at the end of the mirror's step and its draw) in struct Mir */

struct Spear {              /* combat.c struct Spear, 0x18 bytes */
    u8 on, right, age, drawn;
    s32 x, y, vy;
    s32 dx, dy;
};

struct Mh {                 /* at 0x03006C40 (IWRAM, lane S; cleared by Fusion's start-up) */
    u8 owner;               /* +0 0xA5 while the mirror's soul slots run lane O's code (a marker since round 5's
                             * integration: lane O's reds_owner carries the owner) */
    u8 on;                  /* +1 0 none; 1 the mirror runs the SA-X sprite; 2 its defeat path (Fusion's kneel) */
    u8 slot;                /* +2 the SA-X sprite's slot */
    u8 soulOut;             /* +3 a soul slot of the mirror's is out */
    u8 pending;             /* +4 the next SpriteUtilTakeDamageFromSprite of this slot is a hit of the mirror's */
    u8 frame;               /* +5 the frame drawn this frame (Aria's frame number) */
    u8 copied;              /* +6 the frame whose tiles are in OBJ 0x200-0x23F, 0xFF none */
    u8 sheet;               /* +7 1 the weapon's sheet is in OBJ 0x280-0x2FF (checked against VRAM each VBlank) */
    u16 fig;                /* +8 the pending hit's figure (Aria's worth) */
    u8 drawn;               /* +A OAM entries of the mirror last frame */
    u8 flash;               /* +B the body's blend toward white, 0..32 (hit flash, the transformation) */
    u8 frozen;              /* +C the frozen tint is on */
    u8 shared;              /* +D a soul of the mirror's out is drawn from his soul tiles and row 2 (the spear, souls.c's
                             * kinds; not its Slime or Mandragora, which have their own: m12 12; nor reds.c's kinds,
                             * which draw where lane O's owner record says since round 5's integration) */
    u8 act;                 /* +E lane SX, round R2 (m14-sox.md; sox.c): 0 none, 1 the steal's souls (room 13), 2 the
                             * SO-X at the Omega (room 63), 3 the souls flying back into him */
    u8 fzLock;              /* +F lane M, batch 16 (m14-sox.md 15.6): frames left in which no freeze may begin or be
                             * renewed on it (numbers.h MIMIC_FREEZE_LOCK from a freeze's first frame) */
};
#define MH (*(volatile struct Mh *)0x03006C40)
#define OWNER_MIRROR 0xA5

/* Lane O's owner record (reds.c struct RedOwner, m8-soma-souls.md 14.13): the same layout, 0x1C bytes. */
struct RedOwner {
    volatile struct Spear *sp0;                          /* +0 its six slots (struct Mir +0x100) */
    volatile u32 *mask;                                  /* +4 its six hit masks (OWN_MASK) */
    volatile u8 *side;                                   /* +8 16 B a slot of lane O's side state (OWN_SIDE) */
    u32 (*hit)(u32 k, s32 l, s32 r, s32 t, s32 b, u32 worth);   /* +C worth bit 31: Cockatrice's freeze */
    s16 tx, ty;                                          /* +10 the hero's middle, whole px (seekers aim there) */
    u16 tile0;                                           /* +14 reds.c's pictures' first tile */
    u8 mtx0, pal;                                        /* +16 OAM matrices mtx0 .. mtx0 + 5, the OBJ row */
    u8 soul, pad[3];                                     /* +18 the red soul the slots run */
};
extern void reds_owner(const struct RedOwner *o);
#define OWN_SIDE ((volatile u8 *)0x03006C60)    /* lane S's IWRAM: 6 x 16 B (m12-sax-soma.md 8.1) */
#define OWN_MASK ((volatile u32 *)0x03006CC0)   /* lane S's IWRAM: 6 x u32, bit 0 a box of its soul met him */
#define OWN_TILE0 0x300
#define OWN_MTX0 17
#define OWN_ROW 11
#define SO_R4 0x14              /* souls.c: kinds from here on are reds.c's (they draw where the owner says) */

struct Mir {                /* at 0x02019C00 (EWRAM, lane S), 0x200 bytes */
    u32 magic;              /* +00 MIR_MAGIC once set up this fight */
    u8 weapon, red, blue, yellow;   /* +04 the set he wore when the fight began */
    u8 cls, sub, abil, state;       /* +08 the weapon's class and record +0x16; his abilities (soma.c +0x22); AI */
    s32 x, y, vx, vy;       /* +0C +10 +14 +18 1/1024 px (soma.c's units) */
    s16 ay;                 /* +1C Aria's second vertical acceleration (soma.c MV.ay) */
    u8 grounded, right;     /* +1E +1F */
    u8 anim, entry, timer, pad; /* +20 the animation (soma_gfx.c's player); +23 a one-shot animation has ended */
    u8 lastAnim, djUsed, aHeld, holdA;  /* +24 ... the jump's A, frames A is held this jump */
    u8 t, n, kind, endAnim; /* +28 the attack clock (1 on the press .. n), its length, kind (1 swing ground, 2 air,
                             * 4 throw), the recovery animation (0xFE none) */
    u8 swAnim, hitHero, wait, react;    /* +2C the attack's animation; the swing met him; frames before the next
                                         * choice; the reaction time drawn for it */
    u8 knock, kk, bdT, dashes;          /* +30 frames of the hit reaction, its kind; back-dash frames left; count */
    s32 bdv;                /* +34 the back-dash's speed */
    u16 atk, def, str, intl;    /* +38 his figures when the fight began (combat.c struct Bal) */
    u16 mp, mpMax;          /* +40 the mirror's MP (his maximum when the fight began; Aria's regeneration) */
    u16 frames;             /* +44 frames run */
    u16 lastHp;             /* +46 the sprite's health last frame (a hit taken) */
    s16 reach, top, bot;    /* +48 the weapon's reach forward and its box's top and bottom over its swing (sub-px,
                             * from his feet), measured from Aria's data at the start */
    u16 rng;                /* +4E */
    /* counters for the checks */
    u16 swings, swingHits, throws, soulHits, jumps, backdashes, hitsTaken, heroDamage;   /* +50 */
    u16 lastFig, lastCost;  /* +60 the last hit's figure and what it cost him (life.c's L.lastCost after) */
    u16 copies, walkFrames; /* +64 */
    s16 boxL, boxR, boxT, boxB; /* +68 the swing's live box this frame (sub-px), 0 none */
    u8 boxOn, kneelSeen, monsterSeen, takeoverPose; /* +70 */
    u16 tookOver, defeatedAt;   /* +74 his frame count (soma.c +0x1C) when the mirror came and when it fell */
    u8 profStep, profDraw, profMaxStep, profMaxDraw;   /* +78 MIRROR_PROF: scanlines */
    u16 doubleJumps, airSwings; /* +7C */
    u8 pal[32];             /* +80 his 16 colours recoloured (row 8) */
    s32 saveX, saveY;       /* +A0 soma.c's S_X, S_Y while the mirror's soul slots run (own_begin) */
    s8 ang[6];              /* +A8 the spear's angle by slot, 1/256 turns (combat.c C.ang) */
    u8 hippoUsed, hippoT;   /* +AE the Hippogryph this flight; its frames left */
    u16 hippos, unders;     /* +B0 Hippogryph rises; frames spent walking out from under a ceiling */
    s16 outX;               /* +B4 where it walks to get out from under a ceiling (sub-px), 0 none */
    u8 refused[4];          /* +B6 throws refused: not his soul now or not built, MP, slots, tried */
    s16 near;               /* +BA the nearest its swing's box comes in front of it (sub-px) */
    u8 skyWait, kickPlan;   /* +BC frames before open_sky is searched again; round 6 (m12 13.3): a jump begun to
                             * dive-kick him (its double jump at the top, whatever his height) */
    u8 blueOn, blueDrain;   /* +BE its blue soul is on this frame; frames toward the next MP it costs */
    u16 dashFrames;         /* +C0 frames of Black Panther's dash */
    u8 dashNow, dashWas;    /* +C2 it dashes this frame, last frame (m12 12: the dash's song as a dash begins) */
    struct RedOwner own;                /* +C4 lane O's owner record for the mirror's soul slots (begin fills it; round
                                         * 5's integration, m12-sax-soma.md 8.1) */
    /* m12 12: its blue souls Buer (at +0x1E0) and Flying Armor, its Slime and Mandragora, its sounds */
    u8 buAge, buFar, armorOn, armorAct; /* +E0 frames out (the wheel's animation); frames he has been far; Flying
                                         * Armor held this frame; acting this frame (last frame's: Aria's float acts
                                         * the frame after the soul comes on) */
    u8 armorAge, armorDrain, blueCell, mdLeaf;  /* +E4 frames held (the armour's cell); frames toward the next MP;
                                         * the blue picture's cell now in OBJ 0x240 (0xFF none); the Mandragora leaf
                                         * drawn this frame (0 none) */
    u16 floatFrames, sndLater;          /* +E8 frames its fall was lightened; the song to start next frame */
    u16 sounds, sndLost;                /* +EC songs started; refused or lost to a busy group */
    u16 sndIds[4];                      /* +F0 the last songs started, the newest at sounds & 3 */
    u8 mdHit[2], mdRight, pad6;         /* +F8 the Mandragora of slot 4, 5 has hurt him; the facing of the one drawn */
    u16 slimeThrows, mdThrows;          /* +FC */
    struct Spear sp[6];     /* +100 the mirror's soul slots (only 4 and 5 used) */
    u16 trX[2][8], trY[2][8];           /* +190 the Slimes' trails (slots 4, 5): where each was drawn the 8 frames
                                         * before, world px, newest first (combat.c struct Trail) */
    u8 sndCopy[16];                     /* +1D0 the header copy its songs are started from (sound.c's rule) */
    u8 buOn, buRad, buRight, buDrain;   /* +1E0 Buer: 0 off, 1 out, 2 going; the radius, px; the angle rises; frames
                                         * toward the next MP */
    u16 buAng;                          /* +1E4 the first wheel's angle, 1/65536 turns (the second's 0x8000 on) */
    s16 buCy;                           /* +1E6 the centre above its feet, 1/256 px (negative) */
    s32 buWx[2], buWy[2];               /* +1E8 +1F0 the wheels' centres, Fusion sub-pixels */
    u16 buHits, buStarts;               /* +1F8 the wheels' hits on him; times put out */
    u8 dkMay, dkBounce, kicks, kickHits;    /* +1FC round 6 (m12 13.3), Kicker Skeleton's dive kick: may kick (a double
                                         * jump this flight, as Aria's flag bit 2); 1 it met him (the rebound at the end
                                         * of the next frame), 2 rebounded (no jump cut until it lands); kicks begun;
                                         * kicks that hurt him */
};
typedef char mir_size_is_0x200[sizeof(struct Mir) == 0x200 ? 1 : -1];
#define M (*(volatile struct Mir *)0x02019C00)
#define MIR_MAGIC 0x53524D53u   /* "SMRS" */

/* Round 6 (m12-sax-soma.md 14): the state of its Catoblepas, Alura Une and Persephone, and Soma's stone (below) */
struct Stone {              /* at 0x03006C58: Soma petrified (Aria's stone) */
    u8 on;                  /* +0 petrified */
    u8 n;                   /* +1 Aria's count: new presses still needed (15 at the start: 0x080E1338 [2]) */
    u8 starts, frees;       /* +2 +3 */
    u8 presses;             /* +4 presses counted, this stone */
    u8 hits;                /* +5 hits taken while petrified (life.c doubles them) */
    u16 frames;             /* +6 frames petrified, this stone */
};
#define STN (*(volatile struct Stone *)0x03006C58)
struct MCloud {             /* 12 B, souls.c struct Cloud's */
    u8 age, left, kind, pad;
    s16 x0, y0;
    s32 vx0;
};
struct MBlue {              /* at 0x03006CD8 */
    u8 brOn, brDrain, puff, made;   /* +0 it breathes; frames toward the next MP; frames to the next cloud; clouds */
    u8 brT, brWait, sheet, peState; /* +4 frames breathed; frames before it may breathe again; the blue soul whose sheet
                                     * is in OBJ 0x340 (0 none); Persephone: 0 away, 2 out, 3 going */
    u8 peT, peFade, peFrame, peBoxed;   /* +8 its frames out (animation), frames going, Aria's frame, box live */
    u8 peWait, auN, healFrac, auOn;     /* +C frames before its box may hurt him again; Alura Une's count; the heal's
                                         * remainder (Aria HP, under BOSS_DMG_OUT_K); Alura Une held */
    u16 peHits, heals;      /* +10 the maid's hits on him; heals given */
    u16 healed, clHits;     /* +14 SA-X health given back; clouds that hurt him */
    u16 maxHp;              /* +18 the SA-X's health when the mirror came: its most */
    u8 brStarts, peStarts;  /* +1A */
    u8 auStarts, peLast;    /* +1C; +1D the slot of Persephone's last hit, 0xFF none */
    u8 pad[2];
    struct MCloud c[5];     /* +20 (0x03006CF8) */
};
typedef char mblue_size[sizeof(struct MBlue) == 0x20 + 60 ? 1 : -1];
#define MB (*(volatile struct MBlue *)0x03006CD8)

/* Round 6's third batch (m12-sax-soma.md 16): the state of its knockback, its set followed mid-fight, its gun, its
 * Chronomage's slowdown of him and its hand-over to Fusion's transformation. IWRAM 0x03006FC0-0x03006FDF (lane S's
 * share of the pool, r6-ram.md; Fusion's start-up clears it). soma.c tests +0 (his time slowed) and soma_gfx.c +1 (this
 * frame is one his time skips) without a call. */
struct Mx {                 /* at 0x03006FC0 */
    u8 slowOn;              /* +0 his time runs slowed (its Chronomage's clock runs) */
    u8 skip;                /* +1 this frame his update and his animation's step were skipped */
    u16 slowLeft;           /* +2 frames of the slowdown left (Aria's 300: its Chronomage's count) */
    u16 heldNw;             /* +4 keys newly pressed on skipped frames, given to his next update */
    u16 slowRuns, slowSkips;    /* +6 +8 his updates run and skipped while slowed */
    u8 slowStarts;          /* +A */
    u8 phase;               /* +B frames since his last update while slowed */
    u8 bigKnocks;           /* +C its hits that knocked him back by Aria's quarter rule */
    u8 retakes;             /* +D sets taken mid-fight (his set changed) */
    u8 gun;                 /* +E its gun's shot: 0 flying (or none), 1 stopped by a wall, 2 stopped by him */
    u8 cockStones;          /* +F its Cockatrice petrified him */
    u16 lastAtk;            /* +10 his BAL_ATK when its set was taken (a change of it is a change of his figures) */
    u8 handed;              /* +12 its defeat: 0 its own picture; 1 Fusion's SA-X's transformation drawn (16.6) */
    u8 white;               /* +13 the blend toward white of the picture shown, 0..32 (its white-out, the SA-X's fade-in) */
    u16 saxCopies;          /* +14 the SA-X's own frames copied while Soma is the hero (16.7) */
    u8 knockDir;            /* +16 the last hit's side: 1 its hitting entity right of him (pushed left), 2 left */
    u8 gunHits;             /* +17 its gun's shots that met him */
    u16 handAt;             /* +18 his frame count at the hand-over */
    u8 pad[6];
};
typedef char mx_size[sizeof(struct Mx) == 0x20 ? 1 : -1];
#define MX (*(volatile struct Mx *)0x03006FC0)

/* The final playtest batch (m12-sax-soma.md 17): its place against the screen, and its tell before an attack from
 * above. IWRAM 0x03006D34-0x03006D3F (lane S's leftover after struct MBlue; Fusion's start-up clears it; begin()
 * clears it for each fight). */
struct Ma {                 /* at 0x03006D34 */
    u8 seen;                /* +0 frames its whole body has been on the screen, running (to 255) */
    u8 tell;                /* +1 frames of the tell left (0 none) */
    u8 tellKind;            /* +2 what follows the tell: 1 the dive kick to the left, 2 to the right, 3 the air swing */
    u8 lineOn;              /* +3 the line applies: from its first landing (its coming, Fusion's SA-X showing itself
                             * with his jump, is his jump whole: soma-sax's step moves) */
    u16 capped;             /* +4 frames a rise of its was stopped at the line (the screen's top less its body) */
    u8 tells;               /* +6 tells shown */
    u8 cuts;                /* +7 jumps it let go of early at the line (Aria's cut, as he lets go of A) */
    u8 held;                /* +8 air attacks it chose and did not begin: not on the screen long enough */
    u8 noRoom;              /* +9 Hippogryphs and second jumps not taken: no room under the line */
    u16 lineY;              /* +A the line this frame: the highest its feet may rise to (Fusion sub-pixels) */
};
typedef char ma_size[sizeof(struct Ma) == 12 ? 1 : -1];
#define MA (*(volatile struct Ma *)0x03006D34)

/* ---- Fusion ---- */
extern volatile u8 sa_gCurrentSprite[];
extern volatile u8 sa_gSpriteData[];
extern volatile u8 sa_gSamusData[];
extern volatile u8 sa_gSaXData[];
extern u16 sa_gOamData[];
extern volatile u16 sa_gBg1XPosition, sa_gBg1YPosition;
extern volatile s16 sa_gSubGameMode1;
extern volatile u8 sa_gBackgroundsData[];
extern void sa_SaXBoss(void);
extern void sa_SpriteUtilTakeDamageFromSprite(u32 kb, u32 slot, u32 mult);
extern u32 sa_ClipdataProcessForSamus(u16 y, u16 x);

#define CS sa_gCurrentSprite
#define CS16(o) (*(volatile u16 *)(sa_gCurrentSprite + (o)))
#define SPR(i) (sa_gSpriteData + (u32)(i) * 0x38)
#define ST_EXISTS 1
#define ST_ONSCREEN 2
#define ST_NOT_DRAWN 4
#define ST_FACING_RIGHT (1 << 9)
#define ST_HIDDEN (1 << 13)
#define ST_IGNORE_PROJ (1 << 15)
#define SP_IMMUNE_PROJ (1 << 6)
#define PSPRITE_SA_X_BOSS 0xC0
#define POSE_APPEAR 0x45        /* SaXBossWaitingToAppear sets 0x45 when it shows itself (mf sa_x_boss.c) */
#define POSE_KNEEL_INIT 0x51
#define POSE_AFTER 0x55
#define SAX_SCREEN (sa_gSaXData[0])      /* gSaXData.screenFlag: 0 not present (SaXUpdateGraphicsAndDraw draws none) */
#define KEY_RIGHT 0x10
#define KEY_LEFT 0x20
#define HERO_X (*(volatile u16 *)(sa_gSamusData + 0x16))
#define HERO_Y (*(volatile u16 *)(sa_gSamusData + 0x18))
#define HERO_DIR (*(volatile u16 *)(sa_gSamusData + 0x12))
#define HERO_INV (sa_gSamusData[5])
#define HERO_POSE (sa_gSamusData[1])
#define HERO_DL (*(volatile s16 *)(sa_gSamusData + 0x24))
#define HERO_DT (*(volatile s16 *)(sa_gSamusData + 0x26))
#define HERO_DR (*(volatile s16 *)(sa_gSamusData + 0x28))
#define HERO_DB (*(volatile s16 *)(sa_gSamusData + 0x2A))
#define SPOSE_DYING 0x3E

/* ---- the Soma unit ---- */
#define SOMA_ON (*(volatile u8 *)0x03006000)
#define S_X (*(volatile s32 *)0x03006004)
#define S_Y (*(volatile s32 *)0x03006008)
#define S_ABIL (*(volatile u8 *)0x03006022)
#define S_FRAMES (*(volatile u16 *)0x0300601C)
#define S_VY (*(volatile s32 *)0x03006010)      /* soma.c SomaState +0x10: his vertical speed (the final batch, m12 17) */
#define S_DYING (*(volatile u8 *)0x03006039)
#define W_WEAPON (*(volatile u8 *)0x03006040)
#define RED_SOUL (*(volatile u8 *)0x03006205)       /* combat.c Cmb +5 */
#define BLUE_SOUL (*(volatile u8 *)0x030061C5)      /* combat.c struct Guard +1 */
#define YELLOW_SOUL (*(volatile u8 *)0x03006390)    /* soma.c struct Water +0 */
#define BAL_ATK (*(volatile u16 *)0x030064D4)       /* combat.c struct Bal */
#define BAL_DEF (*(volatile u16 *)0x030064D6)
#define BAL_STR (*(volatile u16 *)0x030064D8)
#define BAL_INT (*(volatile u16 *)0x030064DA)
#define SH_MAXMP (*(volatile u16 *)0x0300612A)
#define SH_MAXHP (*(volatile u16 *)0x03006128)       /* hero.c: his most HP (round 6's third batch: Aria's quarter) */
#define L_LASTCOST (*(volatile u16 *)0x03006184)    /* life.c struct Life +4: the last hit's HP cost (read back) */

extern const u8 sa_aria_soma_pages[];
extern const u16 sa_aria_soma_palette[];
extern const u32 sa_aria_anim_list[];
extern const u8 sa_aria_weapons[];
extern const u8 *const sa_aria_weapon_gfx[];
extern const u8 *const sa_aria_weapon_sprites[];
extern const u16 sa_aria_weapon_palettes[];
extern const u16 sa_aria_sine[];
extern const u8 sa_aria_heavy_life[];
extern const u8 sa_aria_swing_tables[];
extern const u16 sa_aria_attack_kinds[];
extern const u8 sa_aria_red_souls[];
extern u32 souls_swing_atk(u32 atk);
extern u32 souls_yellow_stat(u32 e, u32 stat);
extern u32 souls_red_kind(u32 soul);
extern void souls_red_begin(volatile struct Spear *sp, u32 soul, s32 hx, s32 hy);
extern void souls_red_step(u32 k, volatile struct Spear *sp);
extern u32 souls_red_draw(u32 k, volatile struct Spear *sp0, u32 slot, u32 prio);
extern u32 souls_red_transfer(u32 soul, volatile struct Spear *sp0);
extern const u16 *souls_red_palette(u32 soul);
extern u32 sc_spear_active(void);

/* ---- soma.c's numbers (measured in Aria; soma.c) ---- */
#define WALK      (6 << 8)
#define JUMP_VY   (-(0x4F400 >> 6))
#define GRAVITY   (0x3A00 >> 6)
#define GRAVITY_FALL (0x1A00 >> 6)
#define FALL_MAX  (0x60000 >> 6)
#define CUT_VY    (-(0x4000 >> 6))
#define AY_CUT    (-(0x2000 >> 6))
#define AY_GROUND (-(0x1000 >> 6))
#define AY_STEP   (0x400 >> 6)
#define AY_MAX    (0x1000 >> 6)
#define AY_FLOAT  (0x800 >> 6)
#define DJ_VY     (-4224)
#define BD_V      3680
#define BD_DEC    160
#define BD_T      27
#define KNOCK_VX  (0x18000 >> 6)
#define KNOCK_VY  (-(0x20000 >> 6))
#define HALF_W    (6 * 4)
#define HEIGHT    (28 * 4)
#define SOMA_FEET_DROP 15
#define ABIL_DOUBLE 4           /* soma.c S.abil bit 2 */
#define ABIL_HIPPO 0x10         /* soma.c S.abil bit 4 */
#define ABIL_KICK 8             /* soma.c S.abil bit 3: Kicker Skeleton (ability soul 3; souls.c souls_dk_try) */
/* Round 6 (m12-sax-soma.md 13.3): its dive kick, souls.c's numbers (Aria's, measured: m8-soma-souls.md 10) */
#define DK_VY 4992              /* 4.875 px a frame down */
#define DK_AY 128               /* its second acceleration, 0.125 */
#define DK_VX 4096              /* 4 px a frame across */
#define DK_FAST 1024            /* animation 38 over 1 px a frame across, else 39 */
#define DK_BOUNCE_VY (-3584 + 232)  /* the rebound: -3.5, and that frame's gravity */
#define DK_BOUNCE_AY (-128)
#define AN_KICK_FAST 38
#define AN_KICK_SLOW 39
#define KK_KICK_LAND 5          /* struct Mir +0x31: its hard landing (soma.c's knockback landing, KK 5) */
/* Its blue soul: Black Panther's dash (combat.c's byte and upkeep, soma.c's speed, measured in Aria there), 4 px a frame
 * in place of the walk's 1.5, Aria's 3 looping, 1 MP every 30 frames. Buer and Flying Armor: below (m12 12); the
 * other blue souls do nothing for the mirror (m12-sax-soma.md 9). */
#define BLUE_BLACK_PANTHER 3
#define DASH (16 << 8)
#define PANTHER_DRAIN 30
#define AN_DASH 3
#define HIPPO_VY  (-10240)      /* soma.c: 10 px/f up on the press frame, then ordinary gravity */
#define HIPPO_T   45
#define AN_HIPPO  36

/* The Winged Skeleton's spear, combat.c's own red soul (not in lane O's entry points): flown by combat.c's numbers
 * (measured in Aria, tools/spikes/soma-combat/spear.py), drawn as combat.c draws it. The mirror's slot holds it with
 * on = SP_FLY (flying) or SP_STUCK_ON (stopped in the ground), so that lane O's code never steps it. */
#define SOUL_WINGED_SKELETON 1
#define PX(n) ((s32)((n) * 1024))
#define SP_FRONT PX(12)
#define SP_UP PX(27)
#define SP_VX PX(4)
#define SP_VY0 (-PX(1))
#define SP_G 128
#define SP_STOP_BELOW 5
#define SP_TIP 14
#define SP_STUCK 34
#define SP_MAX_FLIGHT 180
#define SP_ANGLE0 (-7)
#define SP_HALF_W 14
#define SP_HALF_H 4
#define SP_FLY 0xE1
#define SP_STUCK_ON 0xE2
#define SP_TILE 0x80
#define SP_PAL_ROW 2
extern const u8 sa_aria_wskel_sheet[];

/* m12 12: the Slime and Mandragora, combat.c's own red souls (not in lane O's entry points), flown and drawn as combat.c
 * has them (Aria's, measured there: m8 23, 25, 36, 39), on the mirror's slots with on = SL_ON_M and MD_ON_M; drawn from
 * the mirror's own soul tiles MS_TILE (0x300-0x31C, 0x320-0x33C, lane S's in r5-ram.md) and row MS_ROW 11, so the
 * mirror may throw them whatever soul he wears. They break nothing and hurt him only (mirror_red_hits). */
#define SOUL_SLIME 32
#define SOUL_MANDRAGORA 38
#define SL_ON_M 0xE3
#define MD_ON_M 0xE4
#define SL_FRONT PX(12)
#define SL_UP PX(26)
#define SL_HALF 4
#define SL_LIFE 256
#define SL_SPEED PX(3)          /* 3 px a frame */
#define SL_OFF 64
#define MD_FRONT PX(16)
#define MD_UP PX(26)
#define MD_HALF 64
#define MD_SCREAM 28
#define MD_LIFE 71
#define MD_COST 50              /* the lead, 2026-11-20 ("Mandragora is too expensive, make it cost 50MP instead") */
#define MS_TILE 0x300
#define MS_ROW 11
#define MSL_TILE MS_TILE        /* the Slime's head cells 0x300, 0x301; its trail's larger 0x320, 0x321 */
#define MSLT_TILE (MS_TILE + 2) /* the trail's smaller two: 0x302, 0x322 */
#define MMD_LEAF (MS_TILE + 4)  /* Mandragora's leaf cell, 32 x 32 as two 32 x 16 halves: 0x304-0x30B, 0x324-0x32B */
#define MMD_STALK (MS_TILE + 12)    /* its stalk: 0x30C, 0x30D, 0x32C, 0x32D */
extern const u8 sa_aria_slime_tile[];
extern const u16 sa_aria_slime_palette[];
extern const u8 sa_aria_mandragora_sheet[];
extern const u16 sa_aria_mandragora_palette[];

/* m12 12: its blue soul, Buer's wheels and Flying Armor's float, by combat.c's and soma.c's rules (measured in Aria
 * there: m8 24, 31, 37, 40), drawn from the SA-X's own beam tiles MB_TILE (0x240-0x27F, unused while the SA-X's AI does
 * not run: m12 3.1) with the SA-X's beam row MB_ROW 9. One blue soul is worn, so one picture at a time. */
#define BLUE_FLYING_ARMOR 1
#define BLUE_BUER 4
#define BU_RAD 28
#define BU_TURN 0x200
#define BU_DRAIN 12
#define BU_HALF 10
#define BUER_BASE 12            /* combat.c: Aria's touch is 12 + 1 x INT / 2 (blue_worth) */
#define BU_NEAR (96 * 4)        /* the AI: the wheels come out when he is within 96 px ... */
#define BU_FAR (160 * 4)        /* ... and go after a second farther than 160 px */
#define FLOAT_LIFT (0x2800 >> 6)    /* soma.c: 0.15625 px/f off its fall before the gravity */
#define ARMOR_DRAIN 12
#define MB_TILE 0x240
#define MB_ROW 9
extern const u8 sa_aria_buer_sheet[];
extern const u16 sa_aria_buer_palette[];
extern const u8 sa_aria_armor_sheet[];
extern const u16 sa_aria_armor_palette[];

/* m12 12: its sounds, as sound.c starts his (Aria's songs through Fusion's InitTrack from a header copy, the priority
 * on Fusion's scale, his volume held), on Fusion's track group 5: the group of the SA-X's own sounds (Fusion's sound
 * entries 600-609, mf SOUND_SA_X_*, all name group 5: read from the ROM), which nothing else uses in its room while the
 * SA-X's AI does not run, so the mirror's sounds never cut his (groups 2, 3, 4, 6, 7). Not his voice (his own). */
extern const u32 sa_a_gSongTable[];
extern const u32 sa_f_sMusicTrackDataRom[];
extern void sa_f_InitTrack(void *track, const u8 *header);
#define MSND_GROUP 5
#define SONG_JUMP 185u
#define SONG_LAND 187u
#define SONG_HIT 179u
#define SONG_BACKDASH 169u
#define SONG_HIPPO 186u
#define SONG_DASH 154u
#define SONG_MANDRAGORA 223u
#define SONG_BUER 421u
#define SONG_BUER2 146u

/* Aria's animations (soma_gfx.c's list, measured in Aria) */
enum { AN_STAND = 0, AN_WALK = 1, AN_CROUCH = 2, AN_JUMP_MOVING = 11, AN_RISE = 12, AN_FALL = 13, AN_HURT = 14,
       AN_KNOCK_BACK = 17, AN_KNOCK_LAND = 19, AN_DOUBLE = 20, AN_BACKDASH = 21, AN_THROW = 22, AN_TURN = 24,
       AN_STOP = 25, AN_START = 26, AN_TAKEOFF = 50, AN_CROUCH_DOWN = 9, AN_STAND_UP = 10 };

/* AI states */
enum { MS_GROUND = 0, MS_AIR = 1, MS_ATTACK = 2, MS_BACKDASH = 3, MS_HURT = 4, MS_FROZEN = 5, MS_KICK = 6,
       MS_TELL = 8 };           /* (7 is MS_BREATH, round 6) MS_TELL: the final playtest batch's tell (m12 17) */

/* ---- The final playtest batch (m12-sax-soma.md 17): it stays on the screen, and its attacks from above show first ----
 * The lead, 2026-11-21: "Mimic Soma has a habit of flying up really high offscreen and then dropping directly on the
 * player with an attack without warning, doing pretty unavoidable damage. Curb this behavior please". Measured
 * (tools/spikes/sax-soma/air_reach.py): with him on the arena's floor the screen's top is 111.75 px over his feet; its
 * Hippogryph after its double jump rose ~216 px and left it up to 189 px over the screen's top for 55-76 frames; its
 * kick plan's jump and double jump (79-85 px) put its head at the top edge, from where its kick met him 7-8 frames
 * later; its air swing began as it fell onto him whenever he came into its box. So:
 * - the line: its feet never rise above the screen's top (gBg1YPosition) plus its body (BODY_TOP, its tallest picture
 *   over its feet, measured 36 px) plus CAP_MARGIN: a jump is let go of there (Aria's cut, as he lets go of A), a rise it
 *   cannot let go of (the Hippogryph, a kick's rebound, a knockback) stops there as at a ceiling (move_y);
 * - its double jump and Hippogryph only with room under the line (DJ_ROOM, HIPPO_ROOM);
 * - it begins no attack until its whole body has been on the screen SEEN_MIN frames running;
 * - an attack from above (its dive kick; an air swing begun with its feet over his head) is shown first: it holds still in
 *   the air for TELL_T frames in the attack's first picture (the kick's leg out, the swing's weapon raised), its kick's
 *   side chosen then, and then the attack goes as Aria's. */
#define BODY_TOP (36 * 4)       /* its tallest picture over its feet (sub-px; measured, the kick's and the rise's) */
#define CAP_MARGIN (4 * 4)      /* its head kept at least this far under the screen's top */
#define SCREEN_W (240 * 4)
#define SCREEN_H (160 * 4)
#define SEEN_MIN 16             /* frames its whole body is on the screen before it may begin an attack */
#define TELL_T 16               /* frames it holds still before an attack from above (his own kick lands in 12-13) */
#define DJ_ROOM (16 * 4)        /* its second jump only with this much room under the line */
#define HIPPO_ROOM (48 * 4)     /* its Hippogryph only with this much room under the line */
#ifdef SOMA_MUT_MIRROR_AIR_OLD
#define AIR_CURB 0
#else
#define AIR_CURB 1
#endif

#define VRAM_OBJ ((volatile u32 *)0x06010000)
#define PAL_OBJ ((volatile u16 *)0x05000200)
#define BODY_TILE 0x200         /* the SA-X's own frame tiles: rows 16 and 17 */
#define SHEET_TILE 0x280        /* rows 20-23, columns 0-15: the weapon's 16 x 4 sheet */
#define BODY_ROW 8
#define WEAPON_ROW 10
#define HEAVY_MATRIX 23

static u32 rd16(const u8 *p) { return p[0] | p[1] << 8; }
static const u8 *rdp(const u8 *p) { return (const u8 *)(p[0] | p[1] << 8 | p[2] << 16 | (u32)p[3] << 24); }
static const u8 *rec_of(u32 w) { return sa_aria_weapons + (w < 59 ? w : 0) * 28; }

static u32 rnd(void)
{
    M.rng = (u16)(M.rng * 25173u + 13849u);
    return M.rng >> 8;
}

static s32 sine16(s32 a);

/* ---- its sounds (m12 12): sound.c's play() for the mirror, on Fusion's group 5 ---- */
static u32 snd_prio(u32 a)
{
    u32 p;
    if (a < 40)
        a = 40;
    if (a > 100)
        a = 100;
    p = 128 + (a - 40) * 127 / 60;
    return p > 255 ? 255 : p;
}

static void snd(u32 id)
{
#ifndef SOMA_MUT_MIRROR_SILENT
    const u8 *h;
    u8 *track, *c = (u8 *)M.sndCopy;
    u32 cap, n, prio, i;
    if (!id || id >= 495) {
        M.sndLost++;
        return;
    }
    h = (const u8 *)sa_a_gSongTable[id * 2];
    track = (u8 *)sa_f_sMusicTrackDataRom[MSND_GROUP * 3];
    cap = sa_f_sMusicTrackDataRom[MSND_GROUP * 3 + 2] & 0xFFFF;
    n = h[0];
    prio = snd_prio(h[2]);
    /* sound.c's tests: never more tracks than the group holds; InitTrack's own refusals made first, so that the copy a
     * playing song was started from is not written over */
    if (!n || n > cap || n > 2 || track[0x1C] || (track[0x1E] & 1)
        || ((track[0] & 2) && track[0x1D] && track[3] > prio)) {
        M.sndLost++;
        return;
    }
    for (i = 0; i < 8 + 4 * n; i++)
        c[i] = h[i];
    c[2] = (u8)prio;
    c[3] = (u8)(h[3] & 0x7F);
    sa_f_InitTrack(track, c);
    M.sounds++;
    M.sndIds[M.sounds & 3] = (u16)id;
#else
    (void)id;
#endif
}

/* Lane SX, round R2 (sox.c): one of Aria's songs as the mirror's (its group 5 and its header copy, struct Mir +0x1D0),
 * for the steal's and the return's souls (struct Mir is idle then: after the mirror's monster, and at the Omega the
 * SO-X's own). */
void mirror_song(u32 id)
{
    snd(id);
}

/* A song on the next frame (Aria's soul entities start theirs in their first update: sound.c's rule). */
static void snd_later(u32 id)
{
    if (M.sndLater)
        snd(M.sndLater);
    M.sndLater = (u16)id;
}

/* Once a mirror's frame: the song waiting, and his volume (sound.c vol_hold: numbers.h SOMA_SND_VOL) on group 5's
 * tracks while they play the mirror's copy. */
static void snd_frame(void)
{
    u8 *track = (u8 *)sa_f_sMusicTrackDataRom[MSND_GROUP * 3], *v;
    u32 i, n;
    if (M.sndLater) {
        u32 id = M.sndLater;
        M.sndLater = 0;
        snd(id);
    }
    if (*(u8 *volatile *)(track + 0x10) != (u8 *)M.sndCopy || !(track[0] & 2))
        return;
    n = track[1];
    v = *(u8 *volatile *)(track + 0x18);
    for (i = 0; i < n; i++, v += 0x50)
        if (v[5] != SOMA_SND_VOL) {
            v[5] = SOMA_SND_VOL;
            v[0] |= 4;
        }
}

/* ---- the room ---- */
/* soma.c's own answer (soma_clip_kind: air and solid from Fusion's tables, the rest through Fusion's
 * ClipdataProcessForSamus): the same as his body's tests, at a fraction of the cost. */
extern u32 soma_clip_kind(s32 ysub, s32 xsub);
static u32 solid(s32 ysub, s32 xsub)
{
    s32 h = *(volatile u16 *)(sa_gBackgroundsData + 0x1E);
    if (ysub < 0 || xsub < 0 || (ysub >> 6) >= h)
        return 1;
    return soma_clip_kind(ysub, xsub);
}

/* His box's side at x (sub-pixels) meets a wall between his feet and his head. */
static u32 wall_at(s32 xs, s32 ys)
{
    return solid(ys - 1, xs) || solid(ys - HEIGHT / 2, xs) || solid(ys - HEIGHT + 1, xs);
}

static u32 floor_at(s32 xs, s32 ys)
{
    return solid(ys, xs - HALF_W + 1) || solid(ys, xs + HALF_W - 1);
}

/* ---- the animation (soma_gfx.c's player, for the mirror) ---- */
static const u8 *anim_ptr(u32 n) { return (const u8 *)sa_aria_anim_list[n]; }
static u32 anim_count(u32 n) { const u8 *a = anim_ptr(n); return a[0] | a[1] << 8; }
static u32 anim_len(u32 n)
{
    const u8 *p = anim_ptr(n);
    u32 cnt = p[0] | p[1] << 8, i, s = 0;
    for (i = 0; i < cnt; i++)
        s += p[4 + 4 * i + 1];
    return s > 250 ? 250 : s;
}
static u32 anim_done(void)
{
    if (M.entry < anim_count(M.anim))
        return 0;
    return M.anim == AN_START || M.anim == AN_TAKEOFF || M.pad;
}
static void play(u32 n)
{
    if (M.anim == n)
        return;
    M.anim = (u8)n;
    M.entry = 0;
    M.timer = 0;
    M.pad = 0;
}
static void step_anim(void)
{
    const u8 *p = anim_ptr(M.anim);
    u32 n = p[0] | p[1] << 8, e;
    if (!n)
        return;
    if (M.entry >= n) {
        M.entry = (u8)((M.anim == AN_STAND || M.anim == AN_WALK || M.anim == AN_CROUCH || M.anim == AN_DASH) ? 0 : n);
        M.pad = 1;
    }
    e = M.entry < n ? M.entry : n - 1;
    MH.frame = p[4 + 4 * e];
    if (M.entry < n && ++M.timer >= p[4 + 4 * e + 1]) {
        M.timer = 0;
        M.entry++;
    }
}

/* ---- his weapon (Aria's data, as weapons.c reads it) ---- */
static u32 sw_anim_of(u32 stance)
{
    const u8 *rec = rec_of(M.weapon);
    u32 cls = rec[8], sub = rec[0x16], i = cls * 3 + sub, a;
    static const u8 off[3] = { 0x00, 0x30, 0x18 };
    a = i < 18 ? sa_aria_swing_tables[off[stance] + i] : 0xFF;
    return a == 0xFF ? sa_aria_swing_tables[off[stance] + 1] : a;
}
static u32 sw_end_of(void)
{
    u32 cls = rec_of(M.weapon)[8];
    return sa_aria_swing_tables[0x12 + (cls < 6 ? cls : 0)];
}

/* The weapon's animation's entries: total length, and the entry at row r. */
static const u8 *w_anim(u32 *cnt, u32 *tot)
{
    const u8 *rec = rec_of(M.weapon), *sp = sa_aria_weapon_sprites[rec[0x13]], *an;
    u32 i;
    an = rdp(rdp(sp + 12) + 4 * rec[0x14]);
    *cnt = rd16(an);
    for (i = 0, *tot = 0; i < *cnt; i++)
        *tot += an[4 + 4 * i + 1];
    return an;
}

/* The attack box at row r (frames since the press) for his feet (x, y: sub-pixels), facing left or not: weapons.c
 * sw_box's rule for the mirror's own weapon. Returns 1 with the box in l, r, t, b (sub-pixels).
 * Round 6's third batch (m12-sax-soma.md 16.3; the lead, 2026-11-21: "The Mimic's weapon didn't work when I used the
 * handgun"): the gun (class 4) and the whip (class 5, Valmanway) had no box here. Now as weapons.c sw_box has them for
 * him: the gun's shot (cvaos sub_08022A54) a fixed box {-8, -4, 16, 8} live from row 2, 8 px in front of it and 28 above
 * its feet, moving on 8 px a frame from row 3, stopped by the first wall at its place (MX.gun 1) or by him (2), gone at
 * row total - 1; the whip by the rule of classes 0, 2 and 3 (its animation's frames' boxes), as his. */
static u32 w_box(u32 r, s32 x, s32 y, u32 left, s32 *bl, s32 *br, s32 *bt, s32 *bb)
{
    const u8 *rec = rec_of(M.weapon), *sp = sa_aria_weapon_sprites[rec[0x13]], *an, *fr, *hb;
    u32 cls = rec[8], cnt, tot, e, acc;
    s32 ex, ey, bx, by, bw, bh, x0;
    an = w_anim(&cnt, &tot);
#ifdef SOMA_MUT_MIRROR_GUN_OLD
    if (cls == 4 || cls == 5)
        return 0;
#endif
    if (cls == 4) {
        s32 g = 8 + (r >= 3 ? 8 * ((s32)r - 2) : 0);
        if (r == 0)
            MX.gun = 0;
        if (r + 1 >= tot || MX.gun)
            return 0;
        ex = x + (left ? -g : g) * 4;
        ey = y - 28 * 4;
        if (solid(ey, ex)) {
            MX.gun = 1;
            return 0;
        }
        if (r < 2)
            return 0;
        bx = -8; by = -4; bw = 16; bh = 8;
        x0 = left ? -bx - bw + 1 : bx;
        *bl = ex + 4 * x0;
        *br = ex + 4 * (x0 + bw - 1) + 3;
        *bt = ey + 4 * by;
        *bb = ey + 4 * (by + bh - 1) + 3;
        return 1;
    }
    if (cls == 1) {
        u32 b16 = rec[0x16], t = r + 1, per = b16 == 0 ? 5 : 4;
        s32 off = (s32)(t / per + 1);
        if (t >= sa_aria_heavy_life[b16])
            return 0;
        if (off > 3)
            off = 3;
        ex = x + (left ? -off : off) * 4;
        ey = y - 25 * 4;
    } else {
        if (r + 1 >= tot)
            return 0;
        ex = x;
        ey = y;
    }
    for (e = 0, acc = 0; e < cnt; e++) {
        acc += an[4 + 4 * e + 1];
        if (r < acc)
            break;
    }
    if (e >= cnt)
        e = cnt - 1;
    while (e > 0 && an[4 + 4 * e] == an[4 + 4 * (e - 1)])
        e--;
    if (e == 0)
        return 0;
    fr = rdp(sp + 4) + 16 * an[4 + 4 * e];
    if (!fr[4])
        return 0;
    hb = rdp(fr + 8);
    bx = (s8)hb[0]; by = (s8)hb[1]; bw = hb[2]; bh = hb[3];
    if (bw <= 1 || bh <= 1)
        return 0;
    x0 = left ? -bx - bw + 1 : bx;
    *bl = ex + 4 * x0;
    *br = ex + 4 * (x0 + bw - 1) + 3;
    *bt = ey + 4 * by;
    *bb = ey + 4 * (by + bh - 1) + 3;
    return 1;
}

/* At the fight's start: how far the swing reaches in front of him and how high, over all its rows: the boxes of the
 * animation's frames (w_box's rule, each frame once, the heavy weapon's forward step at its most), not row by row
 * (that took 39 scanlines on the mirror's first frame: tools/spikes/sax-soma/frametime.py). */
static void w_reach(void)
{
    const u8 *rec = rec_of(M.weapon), *sp = sa_aria_weapon_sprites[rec[0x13]], *an, *fr, *hb;
    u32 cls = rec[8], cnt, tot, e;
    s32 best = 0, top = 0, bot = -HEIGHT, near = 0x7FFF, ex = 0, ey = 0;
    an = w_anim(&cnt, &tot);
    if (cls == 1) {
        ex = 3 * 4;
        ey = -25 * 4;
    }
#ifndef SOMA_MUT_MIRROR_GUN_OLD
    if (cls == 4 && tot > 4) {
        /* round 6's third batch (m12 16.3): the gun's shot's reach, its farthest box (row total - 2) less a frame's
         * flight, so that the shot meets him before it is gone; its box 28 px up, 8 px high */
        M.reach = (s16)((8 * ((s32)tot - 5) + 7) * 4);
        M.near = 0;
        M.top = (s16)(-32 * 4);
        M.bot = (s16)(-25 * 4 + 3);
        return;
    }
#endif
    for (e = 1; e < cnt; e++) {
        s32 bx, by, bw, bh, l, r;
        if (an[4 + 4 * e] == an[4 + 4 * (e - 1)] || cls == 4
#ifdef SOMA_MUT_MIRROR_GUN_OLD
            || cls == 5
#endif
            )
            continue;
        fr = rdp(sp + 4) + 16 * an[4 + 4 * e];
        if (!fr[4])
            continue;
        hb = rdp(fr + 8);
        bx = (s8)hb[0]; by = (s8)hb[1]; bw = hb[2]; bh = hb[3];
        if (bw <= 1 || bh <= 1)
            continue;
        l = ex + 4 * bx;
        r = ex + 4 * (bx + bw - 1) + 3;
        if (r > best)
            best = r;
        if (l < near)
            near = l;
        if (ey + 4 * by < top)
            top = ey + 4 * by;
        if (ey + 4 * (by + bh - 1) + 3 > bot)
            bot = ey + 4 * (by + bh - 1) + 3;
    }
    M.reach = (s16)(best ? best : 24 * 4);
    M.near = (s16)(near == 0x7FFF ? 0 : near);
    M.top = (s16)top;
    M.bot = (s16)bot;
}

/* ---- the mirror's colours: his 16, recoloured (the lead: "maybe recolored to red or black") ---- */
static void recolour(void)
{
    u32 i;
    volatile u16 *pal = (volatile u16 *)M.pal;
    for (i = 0; i < 16; i++) {
        u32 c = sa_aria_soma_palette[i], r = c & 31, g = (c >> 5) & 31, b = (c >> 10) & 31;
        u32 l = (r * 77 + g * 150 + b * 29) >> 8;           /* luminance, 0..31 */
        u32 nr = l + (l >> 2), ng = l >> 2, nb = (l >> 2) + (l >> 3);
        if (nr > 31)
            nr = 31;
        pal[i] = (u16)(nr | ng << 5 | nb << 10);
    }
    pal[0] = sa_aria_soma_palette[0];
}

static u32 own_hit(u32 k, s32 l, s32 r, s32 t, s32 b, u32 worth);

/* ---- the fight's start: the set he wears ---- */
static void begin(void)
{
    const u8 *rec;
    u32 i;
    volatile u8 *p = (volatile u8 *)&M;
    for (i = 0; i < sizeof(struct Mir); i++)
        p[i] = 0;
    M.weapon = W_WEAPON < 59 ? W_WEAPON : 0;
    M.red = RED_SOUL;
    M.blue = BLUE_SOUL;
    M.yellow = YELLOW_SOUL;
    rec = rec_of(M.weapon);
    M.cls = rec[8];
    M.sub = rec[0x16];
    M.abil = S_ABIL;
    M.atk = (u16)(souls_swing_atk(BAL_ATK) * sa_aria_attack_kinds[3] / 16);
    M.def = BAL_DEF;
    M.str = BAL_STR;
    M.intl = BAL_INT;
    {                                   /* round 6's third batch (m12 16): struct Mx, but the slowdown he may be in */
        volatile u8 *q = (volatile u8 *)&MX;
        for (i = 0x0C; i < sizeof(struct Mx); i++)
            q[i] = 0;
        MX.lastAtk = BAL_ATK;
    }
    M.mpMax = M.mp = SH_MAXMP ? SH_MAXMP : SOMA_FRESH_MP;
    M.x = (s32)CS16(4) << 8;
    M.y = (s32)CS16(2) << 8;
    M.right = (u8)(HERO_X > CS16(4));
    M.vy = JUMP_VY;                     /* it comes in with his jump, toward him */
    M.vx = M.right ? WALK : -WALK;
    M.ay = 0;
    M.grounded = 0;
    M.aHeld = 1;
    M.holdA = 20;                       /* its entry: his jump with A held 20 frames (the soma-sax check's moves) */
    M.state = MS_AIR;
    M.anim = 0xFF;
    M.rng = (u16)(S_FRAMES * 0x9E37u + 1);
    M.wait = 30;
    M.tookOver = S_FRAMES;
    M.takeoverPose = CS[0x24];
    M.magic = MIR_MAGIC;
    M.blueCell = 0xFF;
    {                                   /* round 6 (m12 14): struct MBlue */
        volatile u8 *q = (volatile u8 *)&MB;
        for (i = 0; i < sizeof(struct MBlue); i++)
            q[i] = 0;
        for (i = 0; i < 5; i++)
            MB.c[i].age = 0xFF;
#ifndef SOMA_MUT_MIMIC_OLD          /* soma-sax-mimic's breakage: Fusion's health and its full figures, as before */
        {   /* lane SX, batch 14 (numbers.h MIMIC_HITS; m14-sox.md 13.1): its health, MIMIC_HITS of his swings on it */
            u32 h = (u32)M.atk / BOSS_DMG_OUT_K * MIMIC_HITS;
            if (h > 0xFFFF)
                h = 0xFFFF;
            if (h > CS16(0x14))
                CS16(0x14) = (u16)h;
        }
#endif
        MB.maxHp = CS16(0x14);
    }
    snd(SONG_JUMP);                     /* m12 12: it comes in with his jump, and its song */
    {                                   /* the final playtest batch (m12 17): struct Ma */
        volatile u8 *q = (volatile u8 *)&MA;
        for (i = 0; i < sizeof(struct Ma); i++)
            q[i] = 0;
    }
    recolour();
    w_reach();
    MH.copied = 0xFF;
    MH.sheet = 0;
    MH.flash = 0;
    MH.soulOut = 0;
    MH.pending = 0;
    {
        for (i = 0; i < 6; i++)
            OWN_MASK[i] = 0;
        for (i = 0; i < 6 * 16; i++)
            OWN_SIDE[i] = 0;
        M.own.sp0 = M.sp;
        M.own.mask = OWN_MASK;
        M.own.side = OWN_SIDE;
        M.own.hit = own_hit;
        M.own.tile0 = OWN_TILE0;
        M.own.mtx0 = OWN_MTX0;
        M.own.pal = OWN_ROW;
        M.own.soul = M.red;
    }
}

/* ---- hits on the hero, through Fusion's own sprite-to-hero path ---- */
static u32 hero_box_meets(s32 l, s32 r, s32 t, s32 b)
{
    s32 hx = HERO_X, hy = HERO_Y;
    if (hx + HERO_DL > r || hx + HERO_DR < l || hy + HERO_DT > b || hy + HERO_DB < t)
        return 0;
    return 1;
}

/* A hit of the mirror's worth fig (Aria's figure for that attack of his) on the hero: as Fusion's sprite contact
 * hurts Samus (mf SpriteUtilSamusAndSpriteCollision, SSC_HURTS_SAMUS): only while he is not invincible, turned to face
 * the hit, through SpriteUtilTakeDamageFromSprite(TRUE, slot, 1). life.c (soma_take_damage) asks mirror_raw for the
 * figure; the SA-X is a boss (boss.c), so it costs him 2 x fig - DEF (Aria's DamagePlayer, the boss scale).
 * Round 6's third batch (m12-sax-soma.md 16.1): ax is the x (sub-pixels) of the entity that hits him, as Aria's hit
 * record carries it (cvaos sub_08021654: +8, the hitting entity's +0x40; read): for its swing and its kick the mirror's
 * own place, for a thrown soul, a wheel, a cloud or the maid the box's middle (their own place). Aria's hurt state
 * (code_08014548.s 0x0801B7A8, read; measured, tools/spikes/sax-soma/aria_bighit.py) pushes him left when that x is
 * greater than his, else right; he faces it here (Fusion's contact code's rule), and soma.c pushes him away from the side
 * he faces. Before, the box's middle decided for every hit, and a blade whose box reached past him turned him the wrong
 * way: pushed toward the mirror (the lead, 2026-11-21: "Mimic Soma's sword attacks don't seem to knock back
 * correctly"). */
static u32 hurt_hero_at(s32 l, s32 r, s32 t, s32 b, u32 fig, s32 ax)
{
    if (HERO_INV || HERO_POSE == SPOSE_DYING || S_DYING || !SOMA_ON)
        return 0;
    if (!hero_box_meets(l, r, t, b))
        return 0;
#ifdef SOMA_MUT_MIRROR_KNOCK_OLD
    ax = (l + r) / 2;
    HERO_DIR = (u16)(ax >= (s32)HERO_X ? KEY_RIGHT : KEY_LEFT);
#else
    HERO_DIR = (u16)(ax > (s32)HERO_X ? KEY_RIGHT : KEY_LEFT);
#endif
    MX.knockDir = (u8)(ax > (s32)HERO_X ? 1 : 2);
    MH.pending = 1;
    MH.fig = (u16)(fig ? fig : 1);
    sa_SpriteUtilTakeDamageFromSprite(1, MH.slot, 1);
    MH.pending = 0;
    M.lastFig = (u16)fig;
    M.lastCost = L_LASTCOST;
    M.heroDamage = (u16)(M.heroDamage + L_LASTCOST);
    return 1;
}
static u32 hurt_hero(s32 l, s32 r, s32 t, s32 b, u32 fig)
{
    return hurt_hero_at(l, r, t, b, fig, (l + r) / 2);
}

/* soma.c soma_set_pose, at a hurt on the ground, while a hit of the mirror's is being made (struct Mh +4): Aria's rule
 * (cvaos sub_08021654, read): a hit whose cost is more than a quarter of his most HP is a "big" one (its kind 1), and
 * his hurt state then throws him as a hit in mid-air does (state 13: 1.5 px a frame away, 2 up, animation 17 or 16),
 * not the flinch (state 12) of an ordinary hit on the ground. Measured in the castle (aria_bighit.py: a zombie's 7 HP
 * with his maximum 20: thrown 29.5 px back, 20 frames in the air, then 19 for 28 frames and 10 for 6, as the m5 air
 * knockback). Only the mirror's hits here (life.c's last cost is this hit's, his maximum soma.c's): whether every hit on
 * the station should follow the rule is a question for the lead (m12 16.9). */
u32 mirror_knock(void)
{
#ifdef SOMA_MUT_MIRROR_KNOCK_OLD
    return 0;
#endif
    if (MH.on != 1 || !MH.pending || M.magic != MIR_MAGIC)
        return 0;
    if ((u32)L_LASTCOST <= (u32)(SH_MAXHP >> 2))
        return 0;
    MX.bigKnocks++;
    return 1;
}

/* life.c soma_take_damage: what a hit of sprite slot `slot` is worth. The mirror's swing and soul: their own figure
 * (hurt_hero); its body's touch (Fusion's own contact path): its ATK, as Aria's enemies hurt by their attack. Any other
 * sprite: Fusion's figure as before. */
/* Lane SX, batch 14 (numbers.h MIMIC_STR_NUM, MIMIC_STR_DEN; m14-sox.md 13.1): every hit of its own on him, a little
 * less than his figure. */
static u32 mimic_fig(u32 f)
{
#ifndef SOMA_MUT_MIMIC_OLD
    f = f * MIMIC_STR_NUM / MIMIC_STR_DEN;
#endif
    return f ? f : 1;
}

u32 mirror_raw(u32 slot, u32 raw)
{
    if (MH.on != 1 || slot != MH.slot || M.magic != MIR_MAGIC)
        return raw;
#ifdef SOMA_MUT_MIRROR_FIGS
    return raw;
#endif
    if (MH.pending)
        return mimic_fig(MH.fig);
    M.lastFig = M.atk;
    return mimic_fig(M.atk);
}

/* Lane O's interface: a red soul's box while MH.owner is the mirror (combat.c sc_red_hits, sc_stone_hits). The soul's
 * figure is Aria's for the mirror's STR and INT (sub_08021530: (STR x m / 10 + INT / 4 + 6m) / 16, m the soul's
 * multiplier, record +0xA). Returns the hits made (1 or 0). */
static void stone_begin(void);
u32 mirror_red_hits(u32 k, s32 l, s32 r, s32 t, s32 b, u32 freeze)
{
    const u8 *rec = sa_aria_red_souls + (u32)(M.red < 0x38 ? M.red : 0) * 16;
    u32 m = rec[10] | rec[11] << 8, fig;
    (void)k;
#ifdef SOMA_MUT_MIRROR_SOUL
    return 0;
#endif
    fig = ((u32)M.str * m / 10 + (M.intl >> 2) + m * 6) / 16;
    if (hurt_hero(l, r, t, b, fig)) {
        M.soulHits++;
#ifndef SOMA_MUT_MIRROR_COCK_OLD
        /* Round 6's third batch (m12-sax-soma.md 16.4; the lead, 2026-11-21: "The Mimic's Cockatrice should freeze Soma
         * like petrify does in Aria"): a stone box (souls.c's Cockatrice beam, through combat.c sc_stone_hits and lane
         * O's owner record: worth bit 31) petrifies him as its Catoblepas does (m12 14.1: Aria's stone, set after the
         * hit's cost, as Aria's hurt routine sets it) */
        if (freeze && !STN.on) {
            stone_begin();
            if (STN.on)
                MX.cockStones++;
        }
#else
        (void)freeze;
#endif
        return 1;
    }
    return 0;
}

/* ---- the soul slots: lane O's code on the mirror's slots ---- */
/* Round 5's integration (m12-sax-soma.md 8.1): lane O's owner record in place of lane S's owner byte. The record's
 * hit: the box against the hero; a hit sets bit 0 of the slot's mask (the arrow, the seekers and the web stop on it). */
static u32 own_hit(u32 k, s32 l, s32 r, s32 t, s32 b, u32 worth)
{
    u32 n = mirror_red_hits(k, l, r, t, b, worth >> 31);
    if (n && k < 6)
        OWN_MASK[k] |= 1;
    return n;
}
static void own_set(void)
{
    M.own.soul = M.red;                 /* (its soul as it is now: soma-sax-slime's axe step changes it mid-fight) */
    M.own.tx = (s16)(HERO_X >> 2);
    M.own.ty = (s16)((HERO_Y + (HERO_DT + HERO_DB) / 2) >> 2);
    reds_owner((const struct RedOwner *)&M.own);
}
static void own_begin(void)
{
    M.saveX = S_X;
    M.saveY = S_Y;
    S_X = M.x;
    S_Y = M.y;
    MH.owner = OWNER_MIRROR;
    own_set();
}
static void own_end(void)
{
    reds_owner(0);
    MH.owner = 0;
    S_X = M.saveX;
    S_Y = M.saveY;
}

/* boss.c boss_any_weapon: every weapon of his hurts the mirror (as Mega-X: a swing counts as the charged beam the SA-X
 * is weak to on MARS, a red soul as a missile). */
u32 mirror_any_weapon(u32 slot)
{
    return MH.on == 1 && slot == MH.slot && M.magic == MIR_MAGIC;
}

/* Lane M, batch 16 (the lead, 2026-11-27: "prevent the cheese win"; chose "A: 200-frame lockout"; m14-sox.md 15.6):
 * combat.c attack_box and soma.c swing_hit ask before a freezing hit freezes sprite `slot`. 0 = it is the mirror and
 * its lockout runs (struct Mh +0xF, set in ai_frame on a freeze's first frame): the hit hurts it unfrozen, as his other
 * attacks do. Fusion's SA-X (Samus the hero) is never asked about: MH.on is 0 then. */
u32 mirror_freeze_ok(u32 slot)
{
#ifdef SOMA_MUT_MIRROR_NO_FREEZE_LOCK
    (void)slot;
    return 1;
#else
    return !(MH.on == 1 && slot == MH.slot && MH.fzLock);
#endif
}

/* ---- Round 6 (m12-sax-soma.md 13): the SA-X's monster and its Core-X with Soma ----
 * The lead, 2026-11-20: "SA-X Monster should only be damaged by charged weapon strikes, Core X should only be damaged
 * by red souls". Fusion's own rules, measured with Samus (tools/spikes/sax-soma/samus_monster.py, m12 13.1): the
 * monster (PSPRITE_SA_X_MONSTER 0xC1, 600 health) is weak to the charged beam alone (her plain beam and every missile
 * take nothing), and the Ice Beam Core-X (PSPRITE_ICE_BEAM_CORE_X 0xC2) is hurt only through its eye
 * (SSPRITE_ICE_BEAM_CORE_X_EYE 0x76, 240 health, weak to missiles; her beams, charged or not, take nothing from it
 * and only make the shell 0x75 send out X parasites). So for him: his swing hurts the monster only when it is a
 * charged strike (lane C's soma_charged_strike: the charged swing, or a heavy weapon's swing), no soul of his hurts the
 * monster, no swing of his hurts the Core-X, and of his souls only a red soul (combat.c attack_box's ON_MISSILE) hurts
 * it. Both are on the bosses' scale (boss.c boss_id). The rule is explicit here rather than left to Fusion's weakness
 * table, so that it holds whatever a base's table says. RAM: struct SaxRule, IWRAM 0x03006C50-0x03006C57 (lane S's
 * round-5 leftover 0x03006C50-0x03006C5F; Fusion's start-up clears it): counters for the checks.
 * Test defines (each the soma-sax-monster check's breakage): SOMA_MUT_SAX_RULE_OLD (no rule: Fusion's weakness alone,
 * as before round 6: a blue soul, the dive kick and a guardian hurt both), SOMA_MUT_SAX_ANY_SWING (every swing of his
 * hurts the monster), SOMA_MUT_SAX_CORE_NO_RED (no red soul hurts the Core-X either); boss.c's SOMA_MUT_SAX_SCALE_OLD
 * (both on the common scale). */
struct SaxRule {            /* at 0x03006C50 */
    u16 swingRefused;       /* +0 swings that met the monster or the Core-X and the rule refused */
    u16 swingTaken;         /* +2 charged strikes the rule let through to the monster */
    u16 soulRefused;        /* +4 soul hits on either that the rule refused (a weakness of Fusion's would have taken) */
    u16 redTaken;           /* +6 red soul hits it let through to the Core-X */
};
#define SR (*(volatile struct SaxRule *)0x03006C50)
#define SAXR_MONSTER 1
#define SAXR_CORE 2
#define WEAK_CHARGE_BEAM 1      /* mf WEAKNESS_CHARGE_BEAM */
#define WEAK_BEAM 2             /* mf WEAKNESS_BEAM_BOMBS */
extern u32 soma_charged_strike(void);

/* 0 the sprite in this slot is neither; SAXR_MONSTER the SA-X's monster or one of its parts; SAXR_CORE its Ice Beam
 * Core-X, shell or eye (a secondary sprite answers for its primary, SpriteData +0x23). */
u32 mirror_sax_rule(u32 slot)
{
    volatile u8 *s = SPR(slot < 24 ? slot : 0);
    u32 id = s[0x1D];
    if (s[0x34] & 0x80)                     /* SP_SECONDARY */
        id = SPR(s[0x23] < 24 ? s[0x23] : 0)[0x1D];
    return id == 0xC1 ? SAXR_MONSTER : id == 0xC2 ? SAXR_CORE : 0;
}

/* soma.c swing_hit: the weakness his swing meets in this slot (the counters as the rule decides, whatever a test
 * define then returns). */
u32 mirror_sax_swing(u32 slot, u32 weak)
{
    u32 r = mirror_sax_rule(slot), out;
    if (!r)
        return weak;
    if (r == SAXR_MONSTER && soma_charged_strike()) {
        SR.swingTaken++;
        out = weak | WEAK_CHARGE_BEAM;
    } else {
        SR.swingRefused++;
        out = 0;
    }
#ifdef SOMA_MUT_SAX_RULE_OLD
    out = weak;
#endif
#ifdef SOMA_MUT_SAX_ANY_SWING
    if (r == SAXR_MONSTER)
        out = weak | WEAK_CHARGE_BEAM | WEAK_BEAM;
#endif
    return out;
}

/* combat.c attack_box: a soul's hit on this slot, which Fusion's weakness would take, is allowed (red: a red soul's). */
u32 mirror_sax_soul(u32 slot, u32 red)
{
    u32 r = mirror_sax_rule(slot), out;
    if (!r)
        return 1;
    if (r == SAXR_CORE && red) {
        SR.redTaken++;
        out = 1;
    } else {
        SR.soulRefused++;
        out = 0;
    }
#ifdef SOMA_MUT_SAX_RULE_OLD
    out = 1;
#endif
#ifdef SOMA_MUT_SAX_CORE_NO_RED
    if (r == SAXR_CORE)
        out = 0;
#endif
    return out;
}

/* soma_gfx.c: a soul of the mirror's out is drawn from his soul tiles and row 2 (his row 2 colours are wanted). */
u32 mirror_soul_out(void)
{
    return MH.on && MH.shared;
}

u32 mirror_red_hits(u32 k, s32 l, s32 r, s32 t, s32 b, u32 freeze);

/* One frame of the mirror's spear in slot k (combat.c sc_souls_step's spear, for the mirror). */
static void spear_step(u32 k, volatile struct Spear *sp)
{
    s32 cx, cy, tip;
    if (sp->on == SP_STUCK_ON) {
        if (++sp->age > SP_STUCK)
            sp->on = 0;
        else if (sp->age < SP_STUCK)
            mirror_red_hits(k, (sp->x >> 8) - SP_HALF_W * 4, (sp->x >> 8) + SP_HALF_W * 4,
                            (sp->y >> 8) - SP_HALF_H * 4, (sp->y >> 8) + SP_HALF_H * 4, 0);
        return;
    }
    if (!sp->drawn) {
        sp->drawn = 1;
        sp->dx = sp->x;
        sp->dy = sp->y;
        M.ang[k] = SP_ANGLE0;
        return;
    }
    sp->vy += SP_G;
    sp->y += sp->vy;
    sp->x += sp->right ? SP_VX : -SP_VX;
    cx = sp->x >> 8;
    cy = sp->y >> 8;
    tip = cx + (sp->right ? SP_TIP * 4 : -SP_TIP * 4);
    if (++sp->age > SP_MAX_FLIGHT || cx < 0 || cx >= (s32)(*(volatile u16 *)(sa_gBackgroundsData + 0x1C)) * 64
        || cy < 0) {
        sp->on = 0;
        return;
    }
    mirror_red_hits(k, cx - SP_HALF_W * 4, cx + SP_HALF_W * 4, cy - SP_HALF_H * 4, cy + SP_HALF_H * 4, 0);
    sp->dx = sp->x;
    sp->dy = sp->y;
    if (M.ang[k] < 64)
        M.ang[k]++;
    if (solid(cy + SP_STOP_BELOW * 4, cx) || solid(cy, tip)) {
        sp->on = SP_STUCK_ON;
        sp->age = 0;
    }
}

/* m12 12: one frame of the mirror's Slime in slot k (combat.c slime_step's rule, Aria's: 3 px a frame at its angle, a
 * floor or ceiling 4 px ahead turns the angle to -angle, a wall to 0x8000 - angle; 256 frames; gone off the room or
 * 64 px off the screen), its trail kept in struct Mir. It breaks nothing; its box (8 x 8 px) hurts him. */
static void slime_step(u32 k, volatile struct Spear *sp)
{
    u32 a = (u32)sp->vy & 0xFFFF, life = (u32)sp->vy >> 16, hit = 0, i = k - 4, j;
    s32 vx = (SL_SPEED >> 4) * sine16((s32)(a + 0x4000)) >> 12, vy = (SL_SPEED >> 4) * sine16((s32)a) >> 12;
    s32 cx, cy, py, px;
    if (!sp->drawn) {
        sp->drawn = 1;
        sp->dx = sp->x;
        sp->dy = sp->y;
        for (j = 0; j < 8; j++) {
            M.trX[i][j] = (u16)((sp->x >> 8) >> 2);
            M.trY[i][j] = (u16)((sp->y >> 8) >> 2);
        }
        return;
    }
    for (j = 7; j > 0; j--) {                   /* the place drawn last frame joins the trail */
        M.trX[i][j] = M.trX[i][j - 1];
        M.trY[i][j] = M.trY[i][j - 1];
    }
    M.trX[i][0] = (u16)((sp->dx >> 8) >> 2);
    M.trY[i][0] = (u16)((sp->dy >> 8) >> 2);
    sp->x += vx;
    sp->y += vy;
    cx = sp->x >> 8;
    cy = sp->y >> 8;
    if (--life == 0 || cx < 0 || cy < 0 || cx >= (s32)(*(volatile u16 *)(sa_gBackgroundsData + 0x1C)) * 64
        || cy >= (s32)(*(volatile u16 *)(sa_gBackgroundsData + 0x1E)) * 64) {
        sp->on = 0;
        return;
    }
    {
        s32 sx = (cx >> 2) - (sa_gBg1XPosition >> 2), sy = (cy >> 2) - (sa_gBg1YPosition >> 2);
        if (sx < -SL_OFF || sx > 240 + SL_OFF || sy < -SL_OFF || sy > 160 + SL_OFF) {
            sp->on = 0;
            return;
        }
    }
    py = vy >= 0 ? cy + SL_HALF * 4 : cy - SL_HALF * 4;
    if (solid(py, cx)) {
        sp->y -= vy;
        hit = 2;
    }
    if (vx) {
        px = vx < 0 ? cx - SL_HALF * 4 : cx + SL_HALF * 4;
        if (solid(cy, px)) {
            sp->x -= vx;
            if (!hit)
                hit = 1;
        }
    }
    if (hit)
        a = (hit == 1 ? 0x8000 - a : 0x10000 - a) & 0xFFFF;
    sp->vy = (s32)(life << 16 | a);
    cx = sp->x >> 8;
    cy = sp->y >> 8;
    mirror_red_hits(k, cx - SL_HALF * 4, cx + SL_HALF * 4, cy - SL_HALF * 4, cy + SL_HALF * 4, 0);
    sp->dx = sp->x;
    sp->dy = sp->y;
}

/* m12 12: the scream's reach about its centre (sub-pixels). Aria's own box, 128 x 128 px (combat.c MD_HALF). The lead
 * gave his Mandragora the whole screen on 2026-11-20 (lane O builds it); for the mirror's it is a question for the lead
 * (m12-sax-soma.md 9): the whole screen could not be dodged. */
static void md_area(s32 cx, s32 cy, s32 *l, s32 *r, s32 *t, s32 *b)
{
    *l = cx - MD_HALF * 4;
    *r = cx + MD_HALF * 4;
    *t = cy - MD_HALF * 4;
    *b = cy + MD_HALF * 4;
}

/* m12 12: one frame of the mirror's Mandragora (combat.c mandragora_step's rule, Aria's: it stands where made, screams
 * for 28 frames, is gone at 71): its scream hurts him once a throw while he is in its reach. It breaks nothing. */
static void md_step(u32 k, volatile struct Spear *sp)
{
    s32 l, r, t, b;
    if (++sp->age >= MD_LIFE) {
        sp->on = 0;
        return;
    }
    sp->drawn = 1;
    sp->dx = sp->x;
    sp->dy = sp->y;
    if (sp->age > MD_SCREAM || M.mdHit[k - 4])
        return;
    md_area(sp->x >> 8, sp->y >> 8, &l, &r, &t, &b);
    if (mirror_red_hits(k, l, r, t, b, 0))
        M.mdHit[k - 4] = 1;
}

static void souls_step(void)
{
    u32 k, out = 0, shared = 0;
    if (!MH.soulOut)
        return;
    own_begin();
    for (k = 4; k < 6; k++)
        if (M.sp[k].on) {
            u32 on = M.sp[k].on;
            if (on == SP_FLY || on == SP_STUCK_ON)
                spear_step(k, &M.sp[k]);
            else if (on == SL_ON_M)
                slime_step(k, &M.sp[k]);
            else if (on == MD_ON_M)
                md_step(k, &M.sp[k]);
            else
                souls_red_step(k, &M.sp[k]);
            if (M.sp[k].on) {
                out = 1;
                if (on == SP_FLY || on == SP_STUCK_ON || on < SO_R4)
                    shared = 1;     /* (reds.c's kinds draw where the owner record says: not his tiles) */
            }
        }
    own_end();
    MH.soulOut = (u8)out;
    MH.shared = (u8)shared;
}

static void souls_clear(void)
{
    u32 k;
    for (k = 0; k < 6; k++)
        M.sp[k].on = 0;
    MH.soulOut = 0;
    MH.shared = 0;
    M.buOn = 0;
    M.armorOn = 0;
    M.armorAct = 0;
}

/* ---- its blue soul (m12 12) ---- */
/* Buer (combat.c guard_step's rule, Aria's): the radius grows 1 px a frame to 28 (shrinks 2 when going), the centre at
 * its x rises from 16 to 20 px above its feet at 0.25 px a frame, the wheels turn 0x200 a frame (the way it faced as
 * they came out), 1 MP every 12 frames; each wheel's 20 x 20 px box hurts him by Aria's figure for Buer's touch
 * (12 + 1 x INT / 2: combat.c blue_worth). They break nothing. */
static void buer_step(void)
{
    s32 cx, cy;
    u32 k;
    if (!M.buOn)
        return;
    if (M.buAge < 255)
        M.buAge++;
    if (M.buOn == 1) {
        if (++M.buDrain >= BU_DRAIN) {
            M.buDrain = 0;
            if (M.mp <= 1) {
                M.mp = 0;
                M.buOn = 2;
            } else {
                M.mp--;
            }
        }
        if (M.buRad < BU_RAD)
            M.buRad++;
        if (M.buCy > -20 * 256)
            M.buCy -= 64;
    } else {
        if (M.buRad <= 2) {
            M.buOn = 0;
            return;
        }
        M.buRad -= 2;
    }
    cx = (M.x >> 10) << 2;
    cy = ((M.y >> 10) << 2) + (M.buCy >> 6);
    for (k = 0; k < 2; k++) {
        s32 a = (s32)((u32)M.buAng + k * 0x8000u), wx, wy;
        wx = cx + (((s32)M.buRad * 4 * sine16(a + 0x4000)) >> 16);
        wy = cy + (((s32)M.buRad * 4 * sine16(a)) >> 16);
        M.buWx[k] = wx;
        M.buWy[k] = wy;
        if (hurt_hero(wx - BU_HALF * 4, wx + BU_HALF * 4, wy - BU_HALF * 4, wy + BU_HALF * 4,
                      BUER_BASE + (BUER_BASE >> 3) * (M.intl >> 1)))
            M.buHits++;
    }
    M.buAng = (u16)(M.buAng + (M.buRight ? BU_TURN : -BU_TURN));
}

static s32 rd32s(const u8 *p) { return (s32)(p[0] | p[1] << 8 | p[2] << 16 | (u32)p[3] << 24); }

/* ---- Round 6, the lead's answers (2026-11-20; m12-sax-soma.md 14): the mirror's Catoblepas, Alura Une, Persephone ----
 * "Freeze Soma", "Yes" (heal the SA-X). Readings: the mirror's Catoblepas petrifies him as Aria petrifies its player
 * (measured and read: tools/spikes/sax-soma/aria_stone.py, m12 14.1): held where he is, Aria's animation 73 or 74 by
 * bit 1 of the count, 15 new presses of A, B or a direction free him, a hit costs him twice meanwhile; its Alura Une and
 * Persephone heal the SA-X's health by Aria's figures (10 HP every 17 frames; 5 HP a hit) on the scale its damage
 * takes (BOSS_DMG_OUT_K: a remainder kept). Their pictures (the clouds, the maid; Alura Une's flower is not drawn, as
 * his) are Aria's sprites drawn from their 16-tile-wide sheets copied to OBJ 0x340-0x34F, 0x360-..., 0x380-...,
 * 0x3A0-0x3AF (rows 26-29: sprite graphics slots 5 and 6 of the SA-X's room, which only the SA-X's slot 0 is loaded
 * for; the free-slot rule gives the LEVEL UP sign and the element effects slot 7) with row 13 (slot 5's).
 * RAM (lane S's leftovers): struct Stone IWRAM 0x03006C58-0x03006C5F, struct MBlue 0x03006CD8-0x03006CF7, its five
 * clouds 0x03006CF8-0x03006D33. Test defines: SOMA_MUT_MIRROR_NO_STONE (its clouds hurt and petrify nothing),
 * SOMA_MUT_MIRROR_NO_HEAL (Alura Une and Persephone give the SA-X nothing). */
#define SOUL_CATOBLEPAS 9
#define SOUL_PERSEPHONE 16
#define SOUL_ALURA_UNE 17
#define MS_BREATH 7             /* its state while it breathes (Catoblepas) */
#define AN_BREATH 53            /* Aria's animation (soma_gfx.c: his breath's) */
#define CATO_FRONT 16           /* souls.c's numbers (Aria's, m8-soma-mode.md 61) */
#define CATO_UP 28
#define CATO_PUFF 5
#define CATO_LIFE 25
#define CATO_VX 0x18000
#define CATO_AX 0x400
#define CATO_VY 0x8000
#define CATO_AY 0x200
#define CATO_BASE 10            /* combat.c CATO_BASE: a blue soul's touch, 10 + 10 / 8 x INT / 2 */
#define CATO_MP_EVERY 4         /* its record +4 15: 1 MP every 60 / 15 frames */
#define CATO_MOST 45            /* the AI: a breath lasts at most this many frames */
#define STONE_COUNT 15          /* Aria's 0x080E1338 [2] (read): presses to break free */
#define AN_STONE_A 73           /* Aria's petrified frames: 73 while bit 1 of the count is set, else 74 (measured) */
#define AN_STONE_B 74
#define SONG_STONED 0x198       /* Aria's songs for it (code_080211F0.c, read): petrified 0x198 and 177 (the table's), */
#define SONG_STONED2 177
#define SONG_WIGGLE 0xB0        /* a press with an odd count left, */
#define SONG_FREED 0xAF         /* free */
#define AU_HEAL 10              /* Alura Une: 10 HP when its count passes 15 (souls.c, measured in Aria) */
#define AU_EVERY 15
#define AU_SONG 0x140
#define PE_BASE 10              /* Persephone (blues.c, Aria's): the guardians' base, a hit once every 21 frames, */
#define PE_COOL 21
#define PE_HEAL 5               /* 5 HP a hit, */
#define PE_LOOP 32              /* animation 0's four frames of 8, */
#define PE_FADE 16              /* 16 frames drawn every other frame as it goes, */
#define PE_SONG 0x9C            /* its song */
#define PE_MP_EVERY 4           /* its record +4 15: 1 MP every 4 frames */
#define SOUL_POSE (*(volatile u8 *)0x03006EE0)  /* lane O2's pose hook (soma_gfx.c): Aria animation + 1, 0 none */
extern const u8 soma_a_cato_sheet[], soma_a_cato_sprite[], soma_a_cato_vy[];
extern const u16 soma_a_cato_palette[];
extern const u8 soma_a_pe_sheet[], soma_a_pe_sprite[];
extern const u16 soma_a_pe_palette[];
extern void soma_snd_song(u32 id);      /* sound.c: an Aria song on his groups (his own sounds) */

/* Aria's sprite data (souls.c's reading): +4 the frames, 16 B each (+5 the parts' count, +8 a pointer to its box: s8 x,
 * s8 y, w, h; +12 a pointer to the parts, 12 B each); +12 the animations, a pointer each to a u16 count and from +4
 * four bytes an entry (the frame, frames shown). */
static u32 bs_anim_frame(const u8 *sprite, u32 t, u32 loop)
{
    const u8 *an = rdp(rdp(sprite + 12));
    u32 n = rd16(an), i, tot = 0;
    for (i = 0; i < n; i++)
        tot += an[4 + 4 * i + 1];
    if (!n || !tot)
        return 0;
    if (loop)
        t %= tot;
    for (i = 0; i < n; i++) {
        u32 d = an[4 + 4 * i + 1];
        if (t < d)
            return an[4 + 4 * i];
        t -= d;
    }
    return an[4 + 4 * (n - 1)];
}

/* The SA-X's health the heal goes to, by Aria's figure `hp` on the scale its damage takes. */
static void heal_sax(u32 hp)
{
    u32 h = CS16(0x14), d;
#ifdef SOMA_MUT_MIRROR_NO_HEAL
    return;
#endif
    if (!h || h >= MB.maxHp)
        return;
    d = MB.healFrac + hp;
    MB.healFrac = (u8)(d % BOSS_DMG_OUT_K);
    d /= BOSS_DMG_OUT_K;
    if (h + d > MB.maxHp)
        d = MB.maxHp - h;
    CS16(0x14) = (u16)(h + d);
    M.lastHp = (u16)(h + d);            /* (not a hit taken) */
    MB.healed = (u16)(MB.healed + d);
    MB.heals++;
}

/* ---- Catoblepas: its breath and clouds (souls.c souls_cato_step's rules, from the mirror's place) ---- */
static void cato_end(void)
{
    u32 i;
    MB.brOn = 0;
    for (i = 0; i < 5; i++)
        MB.c[i].age = 0xFF;
}

static s32 mcl_x(volatile struct MCloud *c)
{
    s32 m = (s32)c->age + 1, ax = c->left ? -CATO_AX : CATO_AX;
    return ((s32)c->x0 << 16) + m * c->vx0 + ax * (m * (m + 1) / 2);
}

static s32 mcl_y(volatile struct MCloud *c)
{
    s32 m = (s32)c->age + 1, vy = (s32)rd32s(soma_a_cato_vy + 4 * c->kind) + CATO_VY;
    return ((s32)c->y0 << 16) + m * vy + CATO_AY * (m * (m + 1) / 2);
}

/* soma.c: he is petrified now (the first cloud's hit, after its damage, as Aria's hurt routine sets the stone after the
 * hit's cost). */
static void stone_begin(void)
{
#ifdef SOMA_MUT_MIRROR_NO_STONE
    return;
#endif
    if (STN.on || S_DYING || !SOMA_ON)
        return;
    STN.on = 1;
    STN.n = STONE_COUNT;
    STN.presses = 0;
    STN.hits = 0;
    STN.frames = 0;
    STN.starts++;
    soma_snd_song(SONG_STONED);
    soma_snd_song(SONG_STONED2);
}

/* One frame of its breath (state MS_BREATH): it stands, 1 MP every 4 frames, a cloud every 5 frames 16 px before it and
 * 28 px up, each moving by souls.c's figures for 25 frames; a cloud's 20 x 20 box that meets him hurts him by Aria's
 * blue touch (10 + 10 / 8 x INT / 2) and petrifies him. It ends once he is petrified, after CATO_MOST frames, or
 * without MP: the clouds end with it (as his). */
static void breath_frame(void)
{
    u32 i;
    M.vx = 0;
    play(AN_BREATH);
    MB.brT++;
    if (++MB.brDrain >= CATO_MP_EVERY) {
        MB.brDrain = 0;
        if (M.mp)
            M.mp--;
    }
    for (i = 0; i < 5; i++)
        if (MB.c[i].age != 0xFF && ++MB.c[i].age >= CATO_LIFE)
            MB.c[i].age = 0xFF;
    if (MB.puff == 0) {
        for (i = 0; i < 5 && MB.c[i].age != 0xFF; i++)
            ;
        if (i < 5) {
            volatile struct MCloud *c = &MB.c[i];
            c->age = 0;
            c->left = (u8)!M.right;
            c->kind = (u8)(MB.made % 3);
            c->x0 = (s16)((M.x >> 10) + (M.right ? CATO_FRONT : -CATO_FRONT));
            c->y0 = (s16)((M.y >> 10) - CATO_UP);
            c->vx0 = M.right ? CATO_VX : -CATO_VX;
        }
        MB.made++;
        MB.puff = CATO_PUFF;
    }
    MB.puff--;
    for (i = 0; i < 5; i++)
        if (MB.c[i].age != 0xFF) {
            s32 x = mcl_x(&MB.c[i]) >> 16, y = mcl_y(&MB.c[i]) >> 16;
            if (!STN.on && hurt_hero((x - 10) * 4, (x + 10) * 4, (y - 10) * 4, (y + 10) * 4,
                                     CATO_BASE + (CATO_BASE >> 3) * (M.intl >> 1))) {
                MB.clHits++;
                stone_begin();
            }
        }
    if (STN.on || MB.brT >= CATO_MOST || !M.mp) {
        cato_end();
        M.state = MS_GROUND;
        M.wait = (u8)(20 + (rnd() & 15));
        MB.brWait = 90;
    }
}

/* decide_ground: a breath when he stands before it within the clouds' reach, level with it, and is not petrified. */
static u32 breath_wanted(s32 dx, s32 dy)
{
    s32 adx = dx < 0 ? -dx : dx;
    if (M.blue != SOUL_CATOBLEPAS || !M.mp || MB.brWait || STN.on)
        return 0;
    if ((dx > 0) != (M.right != 0) || adx < 12 * 4 || adx > 80 * 4 || dy < -40 * 4 || dy > 24 * 4)
        return 0;
    if (rnd() & 3)
        return 0;
    MB.brOn = 1;
    MB.brT = 0;
    MB.brDrain = 0;
    MB.puff = 0;
    MB.made = 0;
    MB.brStarts++;
    M.state = MS_BREATH;
    return 1;
}

/* ---- Alura Une and Persephone: held, they heal the SA-X ---- */
static void alura_frame(s32 adx)
{
    u32 h = CS16(0x14);
    if (M.blue != SOUL_ALURA_UNE)
        return;
    /* the AI: held (as Aria keeps it: while its health is under its most) when he is more than 64 px away */
    if (!MB.auOn) {
        if (M.mp && h && h < MB.maxHp && adx > 64 * 4 && M.state != MS_HURT && (rnd() & 7) == 0) {
            MB.auOn = 1;
            MB.auN = 0;
            MB.auStarts++;
        }
        return;
    }
    if (!M.mp || !h || h >= MB.maxHp || adx < 40 * 4 || M.state == MS_HURT) {
        MB.auOn = 0;
        return;
    }
    M.mp--;                             /* 1 MP a frame (its record +4 60) */
    if (MB.auN++ <= AU_EVERY)
        return;
    MB.auN = 0;
    heal_sax(AU_HEAL);
    snd(AU_SONG);
}

static void persephone_frame(s32 dx, s32 dy)
{
    s32 adx = dx < 0 ? -dx : dx;
    if (M.blue != SOUL_PERSEPHONE)
        return;
    if (MB.peWait)
        MB.peWait--;
    if (MB.peState == 0) {
        /* the AI: called when he stands before it where its box reaches (16 to 32 px before it, 8 to 24 up), level */
        if (M.mp && M.grounded && (M.state == MS_GROUND) && (dx > 0) == (M.right != 0) && adx >= 8 * 4
            && adx <= 40 * 4 && dy > -32 * 4 && dy < 16 * 4 && (rnd() & 3) == 0) {
            MB.peState = 2;
            MB.peT = 0;
            MB.peBoxed = 0;
            MB.peFrame = (u8)bs_anim_frame(soma_a_pe_sprite, 0, 1);
            MB.peStarts++;
            snd(PE_SONG);
        }
        return;
    }
    if (MB.peState == 2) {
        u32 f;
        if (!M.mp || adx > 56 * 4 || M.state == MS_HURT || MB.peT >= 120) {
            MB.peState = 3;
            MB.peFade = 0;
        } else {
            if ((MB.peT & (PE_MP_EVERY - 1)) == PE_MP_EVERY - 1 && M.mp)
                M.mp--;
            MB.peT++;
            f = bs_anim_frame(soma_a_pe_sprite, MB.peT, 1);
            if (f != MB.peFrame)
                MB.peBoxed = 1;                 /* Aria sets its box at its first change of frame */
            MB.peFrame = (u8)f;
        }
    } else if (MB.peState == 3) {
        if (++MB.peFade >= PE_FADE) {
            MB.peState = 0;
            return;
        }
    }
    if (MB.peBoxed && !MB.peWait) {
        const u8 *fr = rdp(soma_a_pe_sprite + 4) + 16 * MB.peFrame, *bx = rdp(fr + 8);
        s32 l = (s8)bx[0], r = (s8)bx[0] + bx[2], t = (M.y >> 10) + (s8)bx[1], b = t + bx[3], x = M.x >> 10;
        if (!M.right) {
            s32 m = -r;
            r = -l;
            l = m;
        }
        if (hurt_hero((x + l) << 2, (x + r) << 2, t << 2, b << 2, PE_BASE + (PE_BASE >> 3) * (M.intl >> 1))) {
            MB.peHits++;
            MB.peWait = PE_COOL;
            heal_sax(PE_HEAL);              /* Aria's handler: 5 HP for an enemy body its box meets: his */
        }
    }
}

/* soma.c soma_update, while petrified (struct Stone +0): Aria's stone for him. nw: the keys newly pressed this frame.
 * Returns 1 while his keys are withheld (this frame too on the frame he breaks free, as Aria's state 15 runs one more
 * frame). Drawn in Aria's animation 73 or 74 (lane O2's pose hook). Ends at his death or out of the SA-X's room. */
u32 mirror_stone_frame(u32 nw)
{
    u32 k = nw & 0xF3, n = 0;
    if (S_DYING || *(volatile u8 *)0x0300002C != 0 || *(volatile u8 *)0x0300002D != 13) {
        STN.on = 0;
        SOUL_POSE = 0;
        return 0;
    }
    for (; k; k &= k - 1)
        n++;                            /* each of A, B and the four directions newly pressed takes 1 off */
    STN.frames++;
    if (n) {
        STN.presses = (u8)(STN.presses + n);
        if (STN.n > n) {
            STN.n = (u8)(STN.n - n);
            if (STN.n & 1)
                soma_snd_song(SONG_WIGGLE);
        } else {
            STN.n = 0;
            STN.on = 0;
            STN.frees++;
            SOUL_POSE = 0;
            soma_snd_song(SONG_FREED);
            return 1;
        }
    }
    SOUL_POSE = (u8)(((STN.n & 2) ? AN_STONE_A : AN_STONE_B) + 1);
    return 1;
}

/* life.c soma_take_damage: a hit while petrified costs twice (Aria's sub_08021654, read). */
u32 mirror_stone_cost(u32 cost)
{
    if (!STN.on)
        return cost;
    STN.hits++;
    return cost * 2;
}

/* The AI's blue soul each frame (Black Panther's dash is chosen in decide_ground): Buer comes out when he is near and
 * goes after a second of his being far; Flying Armor is held while the mirror falls toward him from more than 48 px
 * away (his float for the gaps, m8 31), 1 MP every 12 frames held, acting from the frame after (soma.c's rule). */
static void blue_frame(void)
{
    s32 dx = (s32)HERO_X - (M.x >> 8), adx = dx < 0 ? -dx : dx;
    M.armorAct = M.armorOn;
#ifndef SOMA_MUT_MIRROR_NO_BUER
    if (M.blue == BLUE_BUER) {
        if (!M.buOn && M.mp && adx < BU_NEAR && M.state != MS_HURT && (rnd() & 7) == 0) {
            M.buOn = 1;
            M.buRad = 0;
            M.buDrain = 0;
            M.buAng = 0;
            M.buCy = -16 * 256;
            M.buRight = M.right;
            M.buAge = 0;
            M.buFar = 0;
            M.buStarts++;
            snd(SONG_BUER);
            snd_later(SONG_BUER2);
        } else if (M.buOn == 1) {
            M.buFar = (u8)(adx > BU_FAR ? M.buFar + 1 : 0);
            if (M.buFar >= 60)
                M.buOn = 2;
        }
    }
#endif
    buer_step();
    alura_frame(adx);                   /* round 6 (m12 14.2) */
    persephone_frame(dx, (s32)HERO_Y - (M.y >> 8));
#ifndef SOMA_MUT_MIRROR_NO_ARMOR
    if (M.blue == BLUE_FLYING_ARMOR) {
        if (M.mp && !M.grounded && M.vy > 0 && adx > 48 * 4 && (M.state == MS_AIR || M.state == MS_ATTACK)) {
            if (!M.armorOn) {
                M.armorOn = 1;
                M.armorAge = 0;
                M.armorDrain = 0;
            }
            if (M.armorAge < 255)
                M.armorAge++;
            if (++M.armorDrain >= ARMOR_DRAIN) {
                M.armorDrain = 0;
                M.mp--;
            }
        } else {
            M.armorOn = 0;
        }
    }
#endif
}

/* ---- Round 6's third batch (m12-sax-soma.md 16.5): its Chronomage slows his time ----
 * The lead, 2026-11-21: "The Mimic's Chronomage didn't freeze me. A full freeze feels unfair so let's go with a slowdown
 * instead". Its Chronomage is lane O's reds.c kind (K_CHRONO) on the mirror's slot: the clock above the mirror, its 300
 * frames and its sounds; with the owner record set, reds.c's stop of the station's sprites does not run (reds.c
 * chr_step: `if (!OWN)`), so nothing happened to him. Aria's Chronomage stops the time of everything but its user for
 * 300 frames (SkillChronomageUse's count, gEwramData + 0x4BE: read). **Reading:** for the mirror's, his own time runs
 * at half for those 300 frames: soma.c's update (his moves, his swing and charge, his thrown souls, his knockback) runs
 * on one frame of two, and soma_gfx.c steps his animation on the same frames; a key newly pressed on a skipped frame is
 * given to his next update, so no press is lost. So every move keeps its shape and reach (a jump's arc, a swing's box,
 * a dash's length) and takes twice as long; what is not his (Fusion's invincibility timer, the mirror, its souls, the
 * room's own damage) runs at full speed. The factor: MIRROR_SLOW_OF frames for each one his time runs (2: half).
 * Half is the one factor that keeps every move of his exactly (no fraction of a frame to carry), and it leaves him
 * able to do everything he could, which a freeze did not; 3 (a third) would be harsher, a 2-of-3 step milder (for the
 * lead to judge in play). It ends with its count, the mirror's defeat, his death or his leaving the room. */
#define SOUL_COCKATRICE 22      /* Aria's equipped byte (soma_stone.py) */
#define SOUL_CHRONOMAGE 55
#define SO_COCK 0x13            /* souls.c's kind for Cockatrice's beam */
#define K_CHRONO 0x33           /* reds.c's kind for Chronomage (souls_red_kind) */
#define CHR_STOP 300            /* reds.c CHR_STOP, Aria's 0x4BE count */
#ifndef MIRROR_SLOW_OF
#define MIRROR_SLOW_OF 2
#endif
static void slow_begin(void)
{
#ifdef SOMA_MUT_MIRROR_CHRONO_OLD
    return;
#endif
    MX.slowLeft = CHR_STOP;
    MX.phase = 0;
    MX.heldNw = 0;
    MX.skip = 0;
    MX.slowStarts++;
    MX.slowOn = 1;
}
static void slow_end(void)
{
    MX.slowOn = 0;
    MX.skip = 0;
    MX.slowLeft = 0;
}

/* soma.c soma_update, while struct Mx +0 is set (after his stone): nw the keys newly pressed this frame. Returns
 * 0x10000 on a frame his time skips (soma.c returns at once: nothing of his moves), else the keys newly pressed for
 * this update (with those of the frames skipped since his last). */
u32 mirror_slow_frame(u32 nw)
{
    if (MH.act == 1) {                  /* lane SX, round R2 (sox.c): the core X holds him while it takes his souls */
        MX.skip = 1;
        return 0x10000;
    }
    if (!MX.slowLeft || S_DYING || MH.on != 1 || *(volatile u8 *)0x0300002C != 0
        || *(volatile u8 *)0x0300002D != 13) {
        nw |= MX.heldNw;
        MX.heldNw = 0;
        slow_end();
        return nw & 0xFFFF;
    }
    MX.slowLeft--;
    if (++MX.phase < MIRROR_SLOW_OF) {
        MX.heldNw = (u16)(MX.heldNw | nw);
        MX.skip = 1;
        MX.slowSkips++;
        return 0x10000;
    }
    MX.phase = 0;
    MX.skip = 0;
    MX.slowRuns++;
    nw |= MX.heldNw;
    MX.heldNw = 0;
    return nw & 0xFFFF;
}

/* ---- The lead's answers of 2026-11-21 (m12-sax-soma.md 16.10): its Cockatrice gets more reach ----
 * "More reach" (Reading: it throws from further off than Aria's short downward beam allows, the beam aimed at him).
 * Aria's beam (souls.c, measured there) starts 8 px before its user and 26 px above its feet at 0x2800 (56 degrees
 * down) and turns 64 a frame upward for its 32 frames; its 16 x 16 box is at one of eight points 32 px apart along it
 * each frame (232 px to the last box's end). For the mirror's the whole sweep is turned so that the beam points at his
 * middle at the sweep's middle (age 15: Aria's angle 0x2400): the turn is put in the slot's vy (0 for his own beam,
 * souls_red_begin), which souls.c cock_angle adds (one marked line). Its points, boxes, sweep, life and picture stay
 * Aria's. The AI throws it when he is before it within COCK_REACH px (its other red souls' range) and up to 64 px above
 * or below, at a distance where one of the eight points meets his middle within COCK_SLACK px (the points are 32 px
 * apart and his body 12 px wide: between two points a level beam can pass him by). */
#define COCK_REACH 150
#define COCK_SLACK 10
#define COCK_MID_ANGLE 0x2400   /* souls.c COCK_A0 - COCK_TURN x 16: Aria's angle at the sweep's middle */
static u32 isqrt(u32 v)
{
    u32 r = 0, b = 1u << 30;
    while (b > v)
        b >>= 2;
    while (b) {
        if (v >= r + b) {
            v -= r + b;
            r = (r >> 1) + b;
        } else {
            r >>= 1;
        }
        b >>= 2;
    }
    return r;
}

/* From the beam's start to his middle, in whole px, facing its way: ahead (> 0 before it) and down (> 0 below). */
static void cock_to_him(s32 *ax, s32 *dy)
{
    s32 ox = (M.x >> 10) + (M.right ? 8 : -8), oy = (M.y >> 10) - 26;
    s32 hx = (s32)HERO_X >> 2, hy = ((s32)HERO_Y + (HERO_DT + HERO_DB) / 2) >> 2;
    *ax = M.right ? hx - ox : ox - hx;
    *dy = hy - oy;
}

/* The AI: is he where the aimed beam's points meet him? */
static u32 cock_lined_up(void)
{
    s32 ax, dy, d, n, best = 0x7FFF;
    cock_to_him(&ax, &dy);
    if (ax <= 0 || ax > COCK_REACH || dy < -64 || dy > 64)
        return 0;
    d = (s32)isqrt((u32)(ax * ax + dy * dy));
    for (n = 0; n < 8; n++) {
        s32 e = d - 32 * n;
        if (e < 0)
            e = -e;
        if (e < best)
            best = e;
    }
    return best <= COCK_SLACK;
}

/* The turn that points the beam at him at the sweep's middle: Aria's angle (0x10000 a turn, y down) of the line from its
 * start to his middle, found by halving (the cross product's sign), less the middle's own angle. */
static s32 cock_aim(void)
{
    s32 ax, dy, lo = -0x4000, hi = 0x4000;
    cock_to_him(&ax, &dy);
    if (ax <= 0)
        return 0;
    while (hi - lo > 16) {
        s32 mid = (lo + hi) / 2;
        if (ax * sine16(mid) - dy * sine16(mid + 0x4000) < 0)    /* (at most 150 x 0x10000: no overflow) */
            lo = mid;
        else
            hi = mid;
    }
    return (lo + hi) / 2 - COCK_MID_ANGLE;
}

/* The throw: lane O's soul from the mirror's whole pixel, as combat.c sc_soul_throw throws his. Only a soul of lane
 * O's kinds (souls.c souls_red_kind). Since round 5's integration the owner record gives reds.c's kinds the mirror's
 * own soul, tiles, row and matrices, so they are thrown whatever he wears now; the spear and souls.c's own kinds (the
 * Bat, the bone, the Merman, Cockatrice) still draw in his tiles and row 2, so they are thrown only while he wears
 * the same red soul (m12-sax-soma.md 8.1). */
static u32 throw_soul(void)
{
    const u8 *rec = sa_aria_red_souls + (u32)M.red * 16;
    u32 cost = rd16(rec + 6), most = rec[8], k, out = 0, slot = 6;
    u32 spear = M.red == SOUL_WINGED_SKELETON, slime = M.red == SOUL_SLIME, md = M.red == SOUL_MANDRAGORA;
    u32 kind = M.red && M.red < 0x38 ? souls_red_kind(M.red) : 0;
    M.refused[3]++;
#ifdef SOMA_MUT_MIRROR_NO_SLIME
    slime = 0;
#endif
#ifdef SOMA_MUT_MIRROR_NO_MANDRAGORA
    md = 0;
#endif
    /* (the Slime and Mandragora have the mirror's own tiles and row, and so have lane O's reds.c kinds through the owner
     * record: thrown whatever he wears; the spear and souls.c's own kinds are drawn from his, so only while he wears
     * the same soul) */
    if (!M.red || M.red >= 0x38
        || (!slime && !md && (!(spear || kind) || (kind < SO_R4 && RED_SOUL != M.red)))) {
        M.refused[0]++;
        return 0;
    }
    if (md)
        cost = MD_COST;
    if (kind == K_CHRONO && MX.slowLeft) {
        M.refused[0]++;                 /* round 6's third batch: its clock runs already (m12 16.5) */
        return 0;
    }
    if (most > 2)
        most = 2;
    for (k = 4; k < 6; k++) {
        if (M.sp[k].on)
            out++;
        else if (slot == 6)
            slot = k;
    }
    if (M.mp < cost) {
        M.refused[1]++;
        return 0;
    }
    if (out >= most || slot == 6) {
        M.refused[2]++;
        return 0;
    }
    M.mp = (u16)(M.mp - cost);
    M.sp[slot].right = M.right;
    if (spear) {
        volatile struct Spear *sp = &M.sp[slot];
        sp->x = ((M.x >> 10) << 10) + (M.right ? SP_FRONT : -SP_FRONT);
        sp->y = ((M.y >> 10) << 10) - SP_UP;
        sp->vy = SP_VY0;
        sp->age = 0;
        sp->drawn = 0;
        sp->on = SP_FLY;
        MH.shared = 1;
    } else if (slime) {
        /* combat.c sc_soul_throw's Slime: 12 px in front, 26 above its feet, the angle 0x1000 + a random 0 to 0x3FF */
        volatile struct Spear *sp = &M.sp[slot];
        u32 a = 0x1000 + ((rnd() << 2) & 0x3FF);
        sp->x = ((M.x >> 10) << 10) + (M.right ? SL_FRONT : -SL_FRONT);
        sp->y = ((M.y >> 10) << 10) - SL_UP;
        sp->vy = (s32)((u32)SL_LIFE << 16 | (M.right ? a : 0x8000 - a));
        sp->age = 0;
        sp->drawn = 0;
        sp->on = SL_ON_M;
        M.slimeThrows++;
    } else if (md) {
        /* combat.c's Mandragora: 16 px in front, 26 above its feet; its song the frame after (Aria's 0xDF) */
        volatile struct Spear *sp = &M.sp[slot];
        sp->x = ((M.x >> 10) << 10) + (M.right ? MD_FRONT : -MD_FRONT);
        sp->y = ((M.y >> 10) << 10) - MD_UP;
        sp->age = 0;
        sp->drawn = 0;
        sp->on = MD_ON_M;
        M.mdHit[slot - 4] = 0;
        M.mdThrows++;
        snd_later(SONG_MANDRAGORA);
    } else {
        OWN_MASK[slot] = 0;                 /* (as sc_soul_throw clears his slot's mask) */
        own_begin();
        souls_red_begin(&M.sp[slot], M.red, (M.x >> 10) << 10, (M.y >> 10) << 10);
        own_end();
        if (kind < SO_R4)
            MH.shared = 1;              /* (souls.c's kinds draw from his tiles and row 2) */
        if (kind == K_CHRONO)
            slow_begin();               /* round 6's third batch (m12 16.5): its clock slows his time */
#ifndef SOMA_MUT_MIRROR_COCK_NEAR
        if (kind == SO_COCK)
            M.sp[slot].vy = cock_aim(); /* the lead's answers (m12 16.10): the beam aimed at him (souls.c cock_angle) */
#endif
    }
    MH.soulOut = 1;
    M.throws++;
    return 1;
}

/* ---- attacks ---- */
static void attack_begin(u32 kind)
{
    M.kind = (u8)kind;
    M.t = 1;
    M.hitHero = 0;
    if (kind == 4) {
        M.swAnim = AN_THROW;
        M.endAnim = 0xFE;
    } else {
        M.swAnim = (u8)sw_anim_of(kind == 2 ? 1 : 0);
        M.endAnim = kind == 2 ? 0xFE : (u8)sw_end_of();
        M.swings++;
        if (kind == 2)
            M.airSwings++;
        snd(rd16(rec_of(M.weapon) + 0x18));    /* m12 12: the weapon's swing song (sound.c: record +0x18) */
    }
    M.n = (u8)anim_len(M.swAnim);
    if (M.n < 4)
        M.n = 4;
    M.state = MS_ATTACK;
}

/* One frame of the swing's box: the hero in it is hurt (once a swing). */
static void swing_frame(void)
{
    s32 l, r, t, b;
    M.boxOn = 0;
    if (M.kind == 4 || !M.t || M.t > M.n)
        return;
    if (!w_box((u32)M.t - 1u, M.x >> 8, M.y >> 8, !M.right, &l, &r, &t, &b))
        return;
    M.boxOn = 1;
    M.boxL = (s16)l;
    M.boxR = (s16)r;
    M.boxT = (s16)t;
    M.boxB = (s16)b;
#ifndef SOMA_MUT_MIRROR_SWING
    if (!M.hitHero && hurt_hero_at(l, r, t, b, M.atk, M.x >> 8)) {  /* (round 6's third batch: the mirror hits) */
        M.hitHero = 1;
        M.swingHits++;
        if (M.cls == 4) {
            MX.gun = 2;                 /* its shot stops at him (weapons.c sw_gun_hit's rule) */
            MX.gunHits++;
        }
    }
#endif
}

/* ---- movement: soma.c's rules ---- */
static void move_x(void)
{
    s32 nx = M.x + M.vx, xs = nx >> 8, ys = M.y >> 8;
    if (M.vx > 0 && wall_at(xs + HALF_W, ys)) {
        nx = ((((xs + HALF_W) >> 6) << 6) - HALF_W - 1) << 8;
        M.vx = 0;
    } else if (M.vx < 0 && wall_at(xs - HALF_W, ys)) {
        nx = (((((xs - HALF_W) >> 6) + 1) << 6) + HALF_W) << 8;
        M.vx = 0;
    }
    M.x = nx;
}

/* Aria's fall (soma.c): gravity 0.2266 px/f^2 under 0.125 px/f, 0.1016 above, the second acceleration from -0.25 on;
 * A let go while rising cuts to -0.25; A held near the top floats. */
static void move_y(void)
{
    s32 v0, ny, ys, xs = M.x >> 8;
    if (!M.grounded) {
        if (M.aHeld) {
            if (M.vy >= -1792 && M.vy <= 128) {
                s32 a = M.ay - AY_FLOAT;
                M.ay = (s16)(a < AY_CUT ? AY_CUT : a);
            }
        } else if (M.vy < CUT_VY && M.dkBounce != 2) {    /* (round 6: a kick's rebound is not cut, as Aria's) */
            M.vy = CUT_VY;
            M.ay = AY_CUT;
        }
        if (M.armorAct && M.vy > FLOAT_LIFT) {
            M.vy -= FLOAT_LIFT;         /* m12 12: Flying Armor, before the gravity (soma.c's rule, Aria's) */
            M.floatFrames++;
        }
        v0 = M.vy;
#ifdef SOMA_MUT_MIRROR_FLOAT
        M.vy += 128;
#else
        M.vy += v0 < 128 ? GRAVITY : GRAVITY_FALL;
        if (v0 > -256) {
            s32 a = M.ay;
            M.vy += a;
            M.ay = (s16)(a + AY_STEP > AY_MAX ? AY_MAX : a + AY_STEP);
        }
#endif
        if (M.vy > FALL_MAX)
            M.vy = FALL_MAX;
    }
    ny = M.y + M.vy;
    ys = ny >> 8;
    if (M.vy < 0) {
        if (AIR_CURB && MA.lineOn && ys < (s32)MA.lineY) {
            /* the final playtest batch (m12 17): the line is its ceiling. A rise it cannot let go of (the Hippogryph,
             * a kick's rebound, a knockback) stops there; already over it (the screen moved down), it rises no more */
            ny = (M.y >> 8) < (s32)MA.lineY ? M.y : (s32)MA.lineY << 8;
            ys = ny >> 8;
            M.vy = 0;
            M.hippoT = 0;
            MA.capped++;
        }
        if (solid(ys - HEIGHT, xs - HALF_W + 1) || solid(ys - HEIGHT, xs + HALF_W - 1)) {
            ys = (((ys - HEIGHT) >> 6) + 1) * 64 + HEIGHT;
            ny = ys << 8;
            M.vy = 0;
        }
        M.grounded = 0;
    } else if (floor_at(xs, ys)) {
        ny = (ys & ~63) << 8;
        if (!M.grounded && M.state == MS_AIR && M.kind != 2)
            play(AN_FALL);
        if (!M.grounded && M.vy > GRAVITY)
            snd(SONG_LAND);             /* m12 12: his landing's song, as soma.c plays it */
        M.grounded = 1;
        M.vy = 0;
        M.ay = AY_GROUND;
        M.djUsed = 0;
        M.hippoUsed = 0;
        M.hippoT = 0;
        M.dkMay = 0;                    /* round 6: Aria's flag bit 2 and the rebound's bit 3 end on landing */
        M.kickPlan = 0;
        if (M.dkBounce == 2)
            M.dkBounce = 0;
    } else {
        M.grounded = 0;
    }
    M.y = ny;
}

static void face_hero(void)
{
    u32 r = (s32)HERO_X > (M.x >> 8);
    if (r != M.right) {
        M.right = (u8)r;
        if (M.grounded && M.state == MS_GROUND)
            play(AN_TURN);
    }
}

static void jump(void)
{
    M.vy = JUMP_VY;
    M.ay = 0;
    M.grounded = 0;
    M.aHeld = 1;
    M.holdA = (u8)(14 + (rnd() & 15));
    M.state = MS_AIR;
    M.jumps++;
    play(M.vx ? AN_JUMP_MOVING : AN_TAKEOFF);
    snd(SONG_JUMP);                     /* m12 12: his jump's song (sound.c SONG_JUMP) */
}

/* A ceiling within a jump's height over his head at x (sub-pixels): a jump from here meets it. */
static u32 roof_at(s32 xs, s32 ys)
{
    s32 h;
    for (h = HEIGHT + 4 * 4; h <= HEIGHT + 48 * 4; h += 8 * 4)
        if (solid(ys - h, xs))
            return 1;
    return 0;
}

/* The nearest place, toward the hero first, where nothing is over his head (8 blocks each way at most); 0 none. */
static s32 open_sky(s32 xs, s32 ys, s32 toward)
{
    s32 d, side;
    for (d = 16 * 4; d <= 8 * 64; d += 8 * 4)
        for (side = 0; side < 2; side++) {
            s32 x = xs + ((side == 0) == (toward > 0) ? d : -d);
            if (x < HALF_W || wall_at(x, ys) || !floor_at(x, ys))
                continue;
            if (!roof_at(x, ys))
                return x;
        }
    return 0;
}

/* ---- the AI: what Soma would do, with a reaction time ---- */
/* ---- Round 6 (m12-sax-soma.md 13.3): Kicker Skeleton's dive kick for the mirror (souls.c's, Aria's) ---- */
/* Would a kick begun now meet him? Its path (4 px a frame across, 4.875 px a frame down and growing) runs about 0.65 px
 * across for each px down: him below by more than 16 px (dy, sub-px, to his middle) and across by 0.4 to 1 of that. */
static u32 kick_lines_up(s32 dx, s32 dy)
{
    s32 adx = dx < 0 ? -dx : dx;
    return dy > 16 * 4 && adx * 10 >= dy * 4 && adx <= dy;
}

static void kick_begin(u32 right)
{
    M.state = MS_KICK;
    M.right = (u8)right;
    M.vx = right ? DK_VX : -DK_VX;
    M.vy = DK_VY;
    M.ay = DK_AY;
    M.aHeld = 0;
    M.holdA = 0;
    M.dkBounce = 0;
    M.kickPlan = 0;
    M.kind = 0;
    M.t = 0;
    M.boxOn = 0;
    M.kicks++;
    play(AN_KICK_FAST);
}

/* After its move, each frame of the kick (souls.c souls_dk_after's order): the landing (Aria's hard landing: soma.c's
 * knockback landing, 28 frames, then standing up), else the rebound at the end of the frame after it met him (-3.273
 * px a frame, -0.125, its double jump back, his jump's song; no cut until it lands), else the kick's box (Aria's, by
 * its animation: 38 [6, -8, 20, 16], 39 [-6, -4, 12, 16] px about its feet facing right) against him, worth Aria's
 * attack kind 2 for its STR (sub_08021530: STR x 8 / 16, its yellow soul's STR in, as combat.c sc_kick_box). */
static void kick_after(void)
{
    s32 x = M.x >> 10, y = M.y >> 10, bx, by, bw, l;
    u32 fig;
    if (M.grounded) {
        M.state = MS_HURT;
        M.kk = KK_KICK_LAND;
        M.knock = 28;
        M.dkBounce = 0;
        M.vx = M.vx > 192 ? M.vx - 192 : M.vx < -192 ? M.vx + 192 : 0;
        play(AN_KNOCK_LAND);
        return;
    }
    if (M.dkBounce == 1) {
        M.dkBounce = 2;
        M.state = MS_AIR;
        M.djUsed = 0;
        M.dkMay = 0;
        M.vy = DK_BOUNCE_VY;
        M.ay = DK_BOUNCE_AY;
        snd(SONG_JUMP);
        return;
    }
    if (M.vx > DK_FAST || M.vx < -DK_FAST) {
        bx = 6;
        by = -8;
        bw = 20;
    } else {
        bx = -6;
        by = -4;
        bw = 12;
    }
    l = M.right ? bx : -(bx + bw);
    fig = (M.str + souls_yellow_stat(M.yellow, 0)) * sa_aria_attack_kinds[2] / 16;
    if (hurt_hero_at((x + l) << 2, (x + l + bw) << 2, (y + by) << 2, (y + by + 16) << 2, fig, M.x >> 8)) {
        M.dkBounce = 1;
        M.kickHits++;
    }
}

/* ---- The final playtest batch (m12-sax-soma.md 17): the screen ---- */
/* Each frame: the line (the highest its feet may rise to: the screen's top plus its body and the margin) and how long
 * its whole body has been on the screen (its head under the top, its feet over the bottom, its middle between the
 * sides). The line applies from its first landing. */
static void screen_frame(void)
{
    s32 top = (s32)sa_gBg1YPosition, left = (s32)sa_gBg1XPosition, feet = M.y >> 8, x = M.x >> 8;
    MA.lineY = (u16)(top + BODY_TOP + CAP_MARGIN);
    if (M.grounded)
        MA.lineOn = 1;
    if (feet - BODY_TOP >= top && feet <= top + SCREEN_H && x >= left && x <= left + SCREEN_W) {
        if (MA.seen < 255)
            MA.seen++;
    } else {
        MA.seen = 0;
    }
}

/* It may begin an attack: its whole body on the screen SEEN_MIN frames running. */
static u32 seen_ok(void)
{
    return !AIR_CURB || MA.seen >= SEEN_MIN;
}

/* Room under the line for a rise (sub-pixels; a great deal when the line does not apply). */
static s32 room(void)
{
    return AIR_CURB && MA.lineOn ? (M.y >> 8) - (s32)MA.lineY : 0x7FFF;
}

/* An attack from above shown first: it holds still in the air in the attack's first picture for TELL_T frames (kind 1
 * the kick to the left, 2 to the right: its leg out; 3 the air swing: the swing's first picture, the weapon's row 0
 * drawn), then the attack goes as Aria's (tell_frame). */
static void tell_begin(u32 kind)
{
    M.state = MS_TELL;
    MA.tell = TELL_T;
    MA.tellKind = (u8)kind;
    if (MA.tells < 255)
        MA.tells++;
    M.vx = 0;
    M.vy = 0;
    M.ay = 0;
    M.aHeld = 0;
    M.holdA = 0;
    if (kind == 3) {
        M.kind = 2;
        M.t = 1;
        M.n = 1;
        M.boxOn = 0;
        play(sw_anim_of(1));
    } else {
        M.right = (u8)(kind == 2);
        play(AN_KICK_FAST);
    }
}

static void tell_frame(void)
{
    M.vx = 0;
    M.vy = 0;
    M.ay = 0;
    M.entry = 0;                        /* (the first picture held) */
    M.timer = 0;
    if (MA.tell && --MA.tell)
        return;
    if (MA.tellKind == 3)
        attack_begin(2);
    else
        kick_begin(MA.tellKind == 2);
}

static void decide_ground(void)
{
    s32 hx = HERO_X, hy = HERO_Y, mx = M.x >> 8, my = M.y >> 8, dx = hx - mx, adx = dx < 0 ? -dx : dx;
    s32 dy = hy - my;
    u32 inReach = adx <= M.reach - 8 && hy + HERO_DT <= my + M.bot && hy + HERO_DB >= my + M.top;
    face_hero();
    if (M.wait) {
        M.wait--;
        M.vx = 0;
        return;
    }
    if (inReach && adx + HALF_W < M.near) {
        /* nearer than the swing's box comes: a step back first (his back-dash, or a walk away) */
        if (M.abil & 1) {
            M.state = MS_BACKDASH;
            M.bdv = M.right ? -BD_V : BD_V;
            M.bdT = BD_T;
            M.backdashes++;
            play(AN_BACKDASH);
            snd(SONG_BACKDASH);
        } else {
            M.vx = dx > 0 ? -WALK : WALK;
        }
        return;
    }
    if (seen_ok() && breath_wanted(dx, dy))     /* (the final playtest batch, m12 17: no attack unseen) */
        return;                         /* round 6 (m12 14.1): Catoblepas */
    if (M.red == SOUL_MANDRAGORA && M.mp >= MD_COST && (rnd() & 3) == 0) {
        /* m12 12: Mandragora when he stands in its scream's reach (made 16 px in front, 26 px above its feet) */
        s32 cx = mx + (M.right ? 16 * 4 : -16 * 4), cy = my - 26 * 4, l, r, t, b;
        md_area(cx, cy, &l, &r, &t, &b);
        if (hx + HERO_DR >= l + 8 * 4 && hx + HERO_DL <= r - 8 * 4 && hy + HERO_DB >= t && hy + HERO_DT <= b
            && seen_ok() && throw_soul()) {
            attack_begin(4);
            M.vx = 0;
            return;
        }
    }
#ifdef SOMA_MUT_MIRROR_COCK_NEAR
    if (M.red == SOUL_COCKATRICE && (dx > 0) == (M.right != 0) && adx <= 40 * 4 && dy > -16 * 4 && dy < 16 * 4
        && (rnd() & 3) == 0 && seen_ok() && throw_soul()) {
#else
    if (M.red == SOUL_COCKATRICE && (dx > 0) == (M.right != 0) && (rnd() & 3) == 0 && cock_lined_up()
        && seen_ok() && throw_soul()) {
#endif
        /* round 6's third batch (m12 16.4): Cockatrice's beam (souls.c: from 8 px before it and 26 up, 56 to 45 degrees
         * down) meets a body level with it only up to about 45 px before it: thrown at him there. The lead's answers
         * (m12 16.10, "More reach"): aimed at him, thrown where its points meet him, up to COCK_REACH px */
        attack_begin(4);
        M.vx = 0;
        return;
    }
    if (inReach && seen_ok()) {
        attack_begin(1);
        M.vx = 0;
        return;
    }
    if (adx < 12 * 4 && (M.abil & 1) && (rnd() & 3) == 0) {
        /* too near: his back-dash (soma.c, Aria's 3.59 px on the press frame, 0.156 less a frame) */
        M.state = MS_BACKDASH;
        M.bdv = M.right ? -BD_V : BD_V;
        M.bdT = BD_T;
        M.backdashes++;
        play(AN_BACKDASH);
        snd(SONG_BACKDASH);
        return;
    }
    if (dy < -20 * 4 && adx < 48 * 4) {
        /* he is above: a jump toward him, from a place with nothing over the mirror's head */
        if (M.outX && ((M.outX > mx) ? mx >= M.outX - 8 : mx <= M.outX + 8))
            M.outX = 0;
        if (M.outX || (!M.skyWait && roof_at(mx, my))) {
            if (!M.outX) {
                M.outX = (s16)open_sky(mx, my, dx);
                if (!M.outX)
                    M.skyWait = 32;         /* none near: not searched again for half a second */
            }
            if (M.outX) {
                M.vx = M.outX > mx ? WALK : -WALK;
                M.right = (u8)(M.vx > 0);
                M.unders++;
                if (M.anim != AN_WALK && M.anim != AN_START)
                    play(AN_START);
                else if (M.anim == AN_START && anim_done())
                    play(AN_WALK);
                return;
            }
        } else {
            jump();
            M.vx = dx > 0 ? WALK : -WALK;
            return;
        }
    }
    M.outX = 0;
#ifndef SOMA_MUT_MIRROR_NO_KICK
    if ((M.abil & (ABIL_KICK | ABIL_DOUBLE)) == (ABIL_KICK | ABIL_DOUBLE) && adx > 64 * 4 && adx < 140 * 4
        && dy > -24 * 4 && dy < 24 * 4 && (rnd() & 7) == 0 && !roof_at(mx, my)) {
        /* round 6 (m12 13.3): a jump toward him to dive-kick him from above (its double jump at the top) */
        jump();
        M.vx = dx > 0 ? WALK : -WALK;
        M.kickPlan = 1;
        return;
    }
#endif
    if (M.red != SOUL_MANDRAGORA && M.red != SOUL_COCKATRICE  /* (Cockatrice: its own test above, m12 16.10) */
        && adx > M.reach - 8 && adx < 150 * 4 && dy > -24 * 4 && dy < 24 * 4
        && (rnd() & 7) == 0 && seen_ok() && throw_soul()) {
        attack_begin(4);
        M.vx = 0;
        return;
    }
    /* walk toward him (Black Panther's dash when he is far and its MP allows); a wall in the way is jumped */
    M.vx = dx > 0 ? WALK : -WALK;
#ifndef SOMA_MUT_MIRROR_NO_BLUE
    if (M.blue == BLUE_BLACK_PANTHER && adx > 64 * 4 && M.mp) {
#else
    if (0) {
#endif
        M.vx = dx > 0 ? DASH : -DASH;
        M.blueOn = 1;
        M.dashFrames++;
        M.dashNow = 1;
        if (!M.dashWas)
            snd_later(SONG_DASH);       /* m12 12: Aria's 0x9A the frame after a dash begins (sound.c) */
        play(AN_DASH);
        if (wall_at((M.x >> 8) + (dx > 0 ? HALF_W + 4 : -HALF_W - 4), M.y >> 8))
            jump();
        return;
    }
    if (wall_at((M.x >> 8) + (dx > 0 ? HALF_W + 4 : -HALF_W - 4), M.y >> 8)) {
        jump();
        return;
    }
    M.walkFrames++;
    if (M.anim != AN_WALK && M.anim != AN_START && M.anim != AN_TURN)
        play(AN_START);
    else if ((M.anim == AN_START || M.anim == AN_TURN) && anim_done())
        play(AN_WALK);
}

static void decide_air(void)
{
    s32 hx = HERO_X, hy = HERO_Y, mx = M.x >> 8, my = M.y >> 8, dx = hx - mx, adx = dx < 0 ? -dx : dx;
    /* steer toward him, as he steers his jump (with Black Panther's speed while it dashes) */
    if (adx > 8)
        M.vx = dx > 0 ? (M.blueOn && M.blue == BLUE_BLACK_PANTHER ? DASH : WALK)
                      : (M.blueOn && M.blue == BLUE_BLACK_PANTHER ? -DASH : -WALK);
    else
        M.vx = 0;
    if (M.holdA)
        M.holdA--;
    else if (!M.hippoT)
        M.aHeld = 0;
    if (M.aHeld && !M.hippoT && M.vy < 0 && room() < 0x7FFF && ((M.y + M.vy) >> 8) < (s32)MA.lineY) {
        M.aHeld = 0;                    /* the final playtest batch (m12 17): at the line it lets go of A (Aria's cut,
                                         * as he does for a lower jump) */
        M.holdA = 0;
        if (MA.cuts < 255)
            MA.cuts++;
    }
    /* Malphas: the second jump near the top when he is still above (the final playtest batch: with room for it) */
    if ((M.abil & ABIL_DOUBLE) && !M.djUsed && M.vy >= -512 && (hy + HERO_DB < my - 8 * 4 || M.kickPlan)
        && room() < DJ_ROOM && MA.noRoom < 255)
        MA.noRoom++;
    if ((M.abil & ABIL_DOUBLE) && !M.djUsed && M.vy >= -512 && (hy + HERO_DB < my - 8 * 4 || M.kickPlan)
        && room() >= DJ_ROOM) {
        M.vy = DJ_VY;
        M.ay = 0;
        M.djUsed = 1;
        M.dkMay = 1;                    /* round 6: the dive kick from here on (Aria's sub_080190E0 sets bit 2) */
        M.aHeld = 1;
        M.holdA = 12;
        M.doubleJumps++;
        play(AN_DOUBLE);
        return;
    }
    /* the Hippogryph (UP+L in the air): a rise of 10 px a frame, once a flight, when he is still well above */
    if ((M.abil & ABIL_HIPPO) && !M.hippoUsed && (M.djUsed || !(M.abil & ABIL_DOUBLE)) && M.vy >= -512
        && hy + HERO_DB < my - 24 * 4 && room() < HIPPO_ROOM && MA.noRoom < 255)
        MA.noRoom++;                    /* (the final playtest batch, m12 17: no room under the line for its rise) */
    if ((M.abil & ABIL_HIPPO) && !M.hippoUsed && (M.djUsed || !(M.abil & ABIL_DOUBLE)) && M.vy >= -512
        && hy + HERO_DB < my - 24 * 4 && room() >= HIPPO_ROOM && (!AIR_CURB || S_VY <= 0)) {
        /* (the final playtest batch: not while he comes down: the screen follows him and would leave it above) */
        M.vy = HIPPO_VY;
        M.ay = 0;
        M.hippoUsed = 1;
        M.hippoT = HIPPO_T;
        M.dkMay = 0;                    /* round 6: Aria's mask clears bit 2 too (soma.c DK_MAY) */
        M.aHeld = 1;
        M.holdA = 0;
        M.hippos++;
        play(AN_HIPPO);
        snd(SONG_HIPPO);
        return;
    }
    if (M.hippoT) {
        M.hippoT--;
        play(AN_HIPPO);
        return;
    }
#ifndef SOMA_MUT_MIRROR_NO_KICK
    /* round 6 (m12 13.3): Kicker Skeleton's dive kick, after its double jump, when its path meets him below */
    if ((M.abil & ABIL_KICK) && M.dkMay && M.vy >= -512 && kick_lines_up(dx, hy + HERO_DT / 2 - my)
        && (rnd() & 1) == 0) {
        if (!seen_ok()) {
            if (MA.held < 255)
                MA.held++;              /* (the final playtest batch, m12 17: not seen long enough) */
        } else if (AIR_CURB) {
            tell_begin(dx > 0 ? 2 : 1); /* the final playtest batch (m12 17): a dive is shown first */
            return;
        } else {
            kick_begin(dx > 0);
            return;
        }
    }
#endif
    if (adx <= M.reach - 4 && hy + HERO_DT <= my + M.bot + 16 && hy + HERO_DB >= my + M.top - 16 && !M.wait
        && (rnd() & 3) == 0) {
        if (!seen_ok()) {
            if (MA.held < 255)
                MA.held++;
        } else {
            face_hero();
            if (AIR_CURB && my < hy + HERO_DT)
                tell_begin(3);          /* its feet over his head: an attack from above, shown first (m12 17) */
            else
                attack_begin(2);
            return;
        }
    }
    if (M.wait)
        M.wait--;
    if (M.djUsed && M.vy < 0)
        play(AN_DOUBLE);
    else if (M.vy >= 256 || (M.vy >= 0 && M.anim != AN_TAKEOFF && M.anim != AN_JUMP_MOVING && M.anim != AN_DOUBLE))
        play(AN_RISE);
    else if (M.anim != AN_TAKEOFF && M.anim != AN_JUMP_MOVING && M.anim != AN_DOUBLE)
        play(AN_TAKEOFF);
}

static void hit_taken(void)
{
    /* Fusion's ProjecileDealDamage set the stun timer 17 on a hit of more than 3: his own hit reaction, Aria's (soma.c
     * soma_set_pose): a flinch on the ground (27 frames, the walk running out), the knockback in the air */
    M.hitsTaken++;
    snd(SONG_HIT);                      /* m12 12: the hit's song (not his voice) */
    if (MB.brOn)
        cato_end();                     /* round 6: a hit ends the breath and its clouds (as his) */
    MA.tell = 0;                        /* the final playtest batch (m12 17): and a tell */
    M.kind = 0;
    M.t = 0;
    M.boxOn = 0;
    if (M.grounded) {
        M.knock = SOMA_FLINCH_FRAMES;
        M.kk = 0;
        play(AN_HURT);
    } else {
        M.knock = 0xFF;
        M.kk = 2;
        M.vx = (s32)HERO_X > (M.x >> 8) ? -KNOCK_VX : KNOCK_VX;
        M.vy = KNOCK_VY;
        M.ay = AY_GROUND;
        M.aHeld = 0;
        play(AN_KNOCK_BACK);
    }
    M.state = MS_HURT;
    MH.flash = 20;
}

/* ---- Round 6's third batch (m12-sax-soma.md 16.2): its set follows his, mid-fight ----
 * The lead, 2026-11-21: "Mimic Soma needs to be able to switch weapons and souls mid fight. If the player swaps weapons
 * or Souls, Mimic Soma should as well". His menu's close and the Doppelganger's swap both end in combat.c sc_resolve,
 * which writes the bytes begin() read (his weapon, red, blue and yellow soul) and his figures (sc_bal); his ability
 * souls switched on are soma.c's +0x22. Each frame of the fight, when any of them differs from what the mirror wears,
 * it takes the new set at once, as begin() took the first: its weapon (its class, swing, reach; the sheet copied again
 * in the next V-blank and its colours with it), its red soul (its soul slots of the old one end, as lane O's step ends
 * his of a soul he no longer wears), its blue soul (Buer's wheels, Flying Armor, Catoblepas's breath, Persephone and
 * Alura Une of the old one end; the new one's picture copied in), its yellow soul, its abilities and its figures. A
 * swing or throw in progress ends (its blade is the old weapon's). Its MP stays its own. */
static void take_set(void)
{
    u32 w = W_WEAPON < 59 ? W_WEAPON : 0, wch = w != M.weapon, rch = RED_SOUL != M.red, bch = BLUE_SOUL != M.blue, k;
    const u8 *rec;
    if (!wch && !rch && !bch && YELLOW_SOUL == M.yellow && S_ABIL == M.abil && BAL_ATK == MX.lastAtk
        && BAL_DEF == M.def && BAL_STR == M.str && BAL_INT == M.intl)
        return;
#ifdef SOMA_MUT_MIRROR_SET_FIXED
    return;
#endif
    MX.retakes++;
    if (wch) {
        M.weapon = (u8)w;
        rec = rec_of(M.weapon);
        M.cls = rec[8];
        M.sub = rec[0x16];
        MH.sheet = 0;                   /* (the new sheet in OBJ 0x280 on, at the next V-blank) */
        MX.gun = 0;
        w_reach();
    }
    if ((wch || rch) && M.state == MS_ATTACK) {
        M.t = 0;
        M.kind = 0;
        M.boxOn = 0;
        M.state = M.grounded ? MS_GROUND : MS_AIR;
        M.wait = 8;
    }
    if (rch) {
        M.red = RED_SOUL;
        for (k = 4; k < 6; k++)
            M.sp[k].on = 0;
        MH.soulOut = 0;
        MH.shared = 0;
        M.own.soul = M.red;
    }
    if (bch) {
        M.blue = BLUE_SOUL;
        M.buOn = 0;
        M.armorOn = 0;
        M.armorAct = 0;
        M.blueOn = 0;
        M.blueCell = 0xFF;
        if (MB.brOn) {
            cato_end();
            if (M.state == MS_BREATH)
                M.state = M.grounded ? MS_GROUND : MS_AIR;
        }
        MB.peState = 0;
        MB.auOn = 0;
        MB.sheet = 0;
    }
    M.yellow = YELLOW_SOUL;
    M.abil = S_ABIL;
    M.atk = (u16)(souls_swing_atk(BAL_ATK) * sa_aria_attack_kinds[3] / 16);
    MX.lastAtk = BAL_ATK;
    M.def = BAL_DEF;
    M.str = BAL_STR;
    M.intl = BAL_INT;
}

static void ai_frame(void)
{
    u32 isft = CS[0x2C] & 0x7F, hp = CS16(0x14);
    M.frames++;
    screen_frame();                     /* the final playtest batch (m12 17) */
    take_set();                         /* round 6's third batch (m12 16.2) */
    M.dashWas = M.dashNow;
    M.dashNow = 0;
    snd_frame();
    if (M.skyWait)
        M.skyWait--;
    if ((M.frames & 63) == 0 && M.mp < M.mpMax)
        M.mp++;                         /* Aria's MP: 1 every 64 frames (combat.c sc_mp_regen) */
    if (MH.flash)
        MH.flash--;
    /* the lockout (batch 16, mirror_freeze_ok): counted down every frame, begun on a freeze's first frame */
    if (MH.fzLock)
        MH.fzLock--;
    if (CS[0x32] && !MH.frozen && !MH.fzLock)
        MH.fzLock = MIMIC_FREEZE_LOCK;
    /* frozen (his Ice Missile souls, Fusion's freeze): as the SA-X thaws (mf SaXUpdateFreezeTimer: 3 a frame) */
    if (CS[0x32]) {
#ifndef SOMA_MUT_MIRROR_THAW_SLOW
        CS[0x32] = (u8)(CS[0x32] > 3 ? CS[0x32] - 3 : 0);
#else
        CS[0x32]--;
#endif
        MH.frozen = 1;
        M.lastHp = (u16)hp;
        return;
    }
    MH.frozen = 0;
    if (M.blueOn) {                     /* its blue soul's upkeep (combat.c's rates) */
        if (++M.blueDrain >= PANTHER_DRAIN) {
            M.blueDrain = 0;
            if (M.mp)
                M.mp--;
        }
        if (M.blue != BLUE_BLACK_PANTHER || M.grounded)
            M.blueOn = 0;               /* (the dash's speed is kept through a jump begun in it, as his) */
        else
            M.dashNow = 1;
    }
    if (hp < M.lastHp && isft >= 15 && (M.state != MS_HURT || M.kk == KK_KICK_LAND))
        hit_taken();
    M.lastHp = (u16)hp;

    switch (M.state) {
    case MS_HURT:
        if (M.kk == 0) {
            M.vx = M.vx > 512 ? M.vx - 512 : M.vx < -512 ? M.vx + 512 : 0;
            if (!--M.knock) {
                M.state = MS_GROUND;
                M.wait = (u8)(6 + (rnd() & 15));
            }
        } else if (M.knock == 0xFF) {
            M.vx = M.vx > 8 ? M.vx - 8 : M.vx < -8 ? M.vx + 8 : 0;
            if (M.grounded) {
                M.knock = 28;
                play(AN_KNOCK_LAND);
            }
        } else {
            M.vx = M.vx > 192 ? M.vx - 192 : M.vx < -192 ? M.vx + 192 : 0;
            if (!--M.knock) {
                M.state = MS_GROUND;
                M.wait = (u8)(4 + (rnd() & 7));
                play(AN_STAND_UP);
            }
        }
        break;
    case MS_BACKDASH:
        M.vx = M.bdv;
        M.bdv = M.bdv > BD_DEC ? M.bdv - BD_DEC : M.bdv < -BD_DEC ? M.bdv + BD_DEC : 0;
        if (!--M.bdT) {
            M.state = MS_GROUND;
            M.vx = 0;
            M.wait = (u8)(rnd() & 15);
        }
        break;
    case MS_ATTACK:
        if (M.kind != 2 || M.grounded)
            M.vx = M.vx > 256 ? M.vx - 256 : M.vx < -256 ? M.vx + 256 : 0;
        if (M.kind == 2 && M.grounded) {
            M.t = (u8)(M.n + 1);        /* an air swing that lands is over (the sword's rule; combat.c sc_landed) */
        }
        if (M.t <= M.n)
            play(M.swAnim);
        else if (M.endAnim != 0xFE)
            play(M.endAnim);
        swing_frame();
        if (++M.t > M.n + 1) {
            M.t = 0;
            M.kind = 0;
            M.boxOn = 0;
            M.state = M.grounded ? MS_GROUND : MS_AIR;
            M.react = (u8)(14 + (rnd() & 31));
            M.wait = M.react;
        }
        break;
    case MS_AIR:
        decide_air();
        break;
    case MS_KICK:
        play(M.vx > DK_FAST || M.vx < -DK_FAST ? AN_KICK_FAST : AN_KICK_SLOW);
        break;
    case MS_TELL:
        tell_frame();                   /* the final playtest batch (m12 17) */
        break;
    case MS_BREATH:
        breath_frame();                 /* round 6 (m12 14.1) */
        break;
    default:
        if (!M.grounded) {
            M.state = MS_AIR;
            M.aHeld = 0;
            break;
        }
        if (M.anim == AN_FALL && !anim_done() && M.wait) {
            M.wait--;
            M.vx = 0;
            break;
        }
        decide_ground();
        if (M.state == MS_GROUND && !M.vx) {
            /* standing: a one-shot (the turn, the landing, standing up, a swing's recovery, the walk's stop) plays out,
             * then the stand, as soma_gfx.c chooses for him */
            u32 a = M.anim, busy = a != AN_STAND && a != AN_WALK && a != AN_START && !anim_done();
            if (a == AN_WALK || a == AN_START)
                play(AN_STOP);
            else if (!busy)
                play(AN_STAND);
        }
        break;
    }
    if (M.state == MS_ATTACK && M.kind == 2) {
        /* an air swing steers as his does */
        s32 dx = (s32)HERO_X - (M.x >> 8);
        M.vx = dx > 8 ? WALK : dx < -8 ? -WALK : 0;
        if (M.holdA)
            M.holdA--;
        else
            M.aHeld = 0;
    }
    blue_frame();                       /* m12 12: Buer, Flying Armor */
    if (M.state != MS_TELL) {           /* (the final playtest batch, m12 17: still in the air for its tell) */
        move_x();
        move_y();
    }
    if (M.state == MS_KICK)
        kick_after();                   /* round 6 (m12 13.3) */
    if (M.state == MS_AIR && M.grounded) {
        M.state = MS_GROUND;
        if (!M.wait)
            M.wait = (u8)(rnd() & 7);
    }
    souls_step();
}

/* ---- Round 6's third batch (m12-sax-soma.md 16.6): from its kneel into Fusion's own transformation ----
 * The lead, 2026-11-21: "The transition from Mimic Soma to Monster second phase could be smoother". Measured
 * (tools/spikes/sax-soma/transition.py, both heroes): Fusion's SA-X kneels 120 frames (pose 0x52, work1), then its
 * picture plays the transformation (gSaXData.pose 12, frames 0-33 over 150 frames: the SA-X rises and the monster grows
 * out of it, its last frames in the monster's own colours) and the monster is spawned on its last frame, so its first
 * frame follows the picture's last. The mirror stayed a crouched Soma, flashing, for those 150 frames, and the monster
 * then stood where it had been from one frame to the next. Now the mirror whitens over the kneel's last MORPH_WHITE
 * frames (its colours blended to white), and on the frame Fusion's transformation begins Fusion's own SA-X picture takes
 * its place (gSaXData.screenFlag left as Fusion sets it; its frames and colours copied by mirror_sax_frames, as
 * TransferSamusGraphics copies them for Samus), white at first and its own colours back over 16 frames: the mimic shows
 * what it was and becomes the monster as the SA-X does with Samus. */
#define SAX_POSE_TRANSFORMING 12        /* mf SA_X_POSE_TRANSFORMING_INTO_MONSTER (gSaXData.pose; measured 12) */
#define MORPH_WHITE 12
static void morph_frame(void)
{
#ifndef SOMA_MUT_MIRROR_MORPH_OLD
    u32 w1 = CS[0x2E];
    if (!MX.handed && (sa_gSaXData[1] == SAX_POSE_TRANSFORMING || CS[0x24] >= 0x53)) {
        MX.handed = 1;
        MX.white = 32;
        MX.handAt = S_FRAMES;
    }
    if (MX.handed) {
        MX.white = (u8)(MX.white > 2 ? MX.white - 2 : 0);
        return;                         /* (Fusion's SA-X draws itself) */
    }
    MX.white = (u8)(CS[0x24] == 0x52 && w1 && w1 <= MORPH_WHITE ? (MORPH_WHITE + 1 - w1) * 32 / MORPH_WHITE : 0);
#endif
    SAX_SCREEN = 0;                     /* the SA-X's own kneeling picture is not drawn: the mirror kneels */
}

/* DMA 3, halfwords (as Fusion's DMA3_COPY_16) */
static void dma16(const void *src, volatile void *dst, u32 halves)
{
    *(volatile u32 *)0x040000D4 = (u32)src;
    *(volatile u32 *)0x040000D8 = (u32)dst;
    *(volatile u32 *)0x040000DC = 0x80000000u | halves;
}

static u16 blend(u16 c, u16 to, u32 k);

/* ---- Round 6's third batch (m12-sax-soma.md 16.7): the SA-X's own picture while Soma is the hero ----
 * The lead, 2026-11-21: "The SAX graphic is broken in the Omega cutscene". Fusion's TransferSamusGraphics copies, after
 * Samus's frame, the SA-X's (gSaXData.pTopGfx and pBottomGfx, their lengths, to OBJ tiles 0x200 and 0x220: rows 16 and
 * 17) and, when it updates the palette, gSaXPalette to OBJ row 8, whenever gSaXData.screenFlag is 2 (on the screen) (mf
 * in_game.c, read). The Soma unit replaces that routine while he is the hero (soma_gfx.c sa_hero_transfer) and copied
 * only his own, so every SA-X Fusion draws with Soma (the Omega's cutscene, the SA-X's appearances of the vanilla
 * story) was drawn from whatever those tiles held: measured (tools/spikes/sax-soma/omega_sax.py), in the Omega's
 * cutscene OBJ 0x200 held none of its 512 frames' pictures with Soma, and 454 with Samus (the rest a frame late: the
 * V-blank copies the frame the main loop chose before). Now sa_hero_transfer calls this when screenFlag is 2 and the
 * mirror does not draw itself (struct Mh +1 0, or its transformation handed to Fusion's, 16.6): the same copies. */
extern const u16 sa_gSaXPalette[];
void mirror_sax_frames(u32 update_palette)
{
    volatile u8 *d = sa_gSaXData;
    const u16 *top = *(const u16 *const volatile *)(d + 0x14), *bot = *(const u16 *const volatile *)(d + 0x18);
    u32 lt = *(volatile u16 *)(d + 0x1C), lb = *(volatile u16 *)(d + 0x1E), i;
#ifdef SOMA_MUT_SAX_OMEGA_OLD
    return;
#endif
    if (d[0] != 2 || MH.on == 1 || (MH.on == 2 && !MX.handed))
        return;
    if (lt && top)
        dma16(top, VRAM_OBJ + BODY_TILE * 8, lt / 2);
    if (lb && bot)
        dma16(bot, VRAM_OBJ + (BODY_TILE + 32) * 8, lb / 2);
    if (update_palette)
        for (i = 0; i < 16; i++) {
            u16 c = sa_gSaXPalette[i];
            PAL_OBJ[BODY_ROW * 16 + i] = (i && MH.on == 2 && MX.white) ? blend(c, 0x7FFF, MX.white) : c;
        }
    MX.saxCopies++;
}

/* The lead's answers of 2026-11-21 (m12-sax-soma.md 16.10, "Yes"): its Chronomage also shows Aria's negative palettes.
 * Lane O's sight.c makes them for his (its SG_NEG bit, set by reds.c chr_step while his clock is out, taken by
 * sight_update at the end of his souls' step: every BG row and OBJ rows 4, 5 and 7-15 their negative through Fusion's
 * faded-palette path, put back in the same room); reds.c sets nothing for another owner's clock, so the mirror sets the
 * same bit each of its frames while its own clock is out (from its throw to the clock's going, as his), and sight.c
 * does the rest. Its music hold and its stop of the sprites are not the mirror's (it is its time, not his, that runs;
 * the lead asked for the palettes). */
#define SG_NEG 8                /* sight.c */
extern void sight_soul(u32 bit, s32 x, s32 y);

/* ---- the hook ---- */
void soma_sax_boss(void)
{
    u32 pose;
#ifdef MIRROR_PROF
    u32 v0 = *(volatile u16 *)0x04000006;
#endif
#ifdef SOMA_MUT_SAX_OLD
    sa_SaXBoss();
    return;
#endif
    pose = CS[0x24];
    if (!SOMA_ON) {
        if (MH.on == 1) {
            /* the hero changed to Samus mid-fight: the SA-X's own AI takes the sprite back from a fall */
            CS[0x24] = 0x43;
            MH.on = 0;
            souls_clear();
        }
        sa_SaXBoss();
        return;
    }
    if (MH.on != 1 || M.magic != MIR_MAGIC || MH.slot != CS[0x23]) {
        if (pose < POSE_APPEAR || pose >= POSE_KNEEL_INIT) {
            if (pose < POSE_APPEAR)
                MH.on = 0;
            sa_SaXBoss();
            if (pose >= POSE_KNEEL_INIT && MH.on == 2)
                morph_frame();          /* the mirror kneels; round 6's third batch: then Fusion's transformation */
            if (CS[0x24] >= POSE_AFTER || !(CS16(0) & ST_EXISTS))
                MH.on = 0;
            return;
        }
        MH.slot = CS[0x23];
        begin();
        MH.on = 1;
    }
    /* the mirror's frame */
    CS16(0) = (u16)((CS16(0) & ~(ST_HIDDEN | ST_IGNORE_PROJ)) | ST_NOT_DRAWN);
    CS[0x34] &= (u8)~SP_IMMUNE_PROJ;
#ifndef SOMA_MUT_MIRROR_NO_KNEEL
    if (CS16(0x14) == 0) {
        /* defeated: Fusion's own path from here (mf SaxBossFallingFromKnockback: health 0 on the ground, pose 0x51) */
        MH.on = 2;
        cato_end();                     /* round 6 (m12 14): its clouds, maid and flower end with it */
        MB.peState = 0;
        MB.auOn = 0;
        M.defeatedAt = S_FRAMES;
        M.kneelSeen = 1;
        M.kind = 0;
        M.t = 0;
        M.boxOn = 0;
        souls_clear();
        if (!M.grounded) {
            /* (it kneels where it lands: Fusion's kneel keeps the sprite's place) */
            s32 xs = M.x >> 8, ys = M.y >> 8;
            while (ys < 0x7FFF && !floor_at(xs, ys))
                ys++;
            M.y = (ys & ~63) << 8;
            M.grounded = 1;
        }
        CS16(2) = (u16)(M.y >> 8);
        CS16(4) = (u16)(M.x >> 8);
        CS[0x24] = POSE_KNEEL_INIT;
        play(AN_CROUCH_DOWN);
        sa_SaXBoss();
        SAX_SCREEN = 0;
        return;
    }
#endif
    ai_frame();
#ifndef SOMA_MUT_MIRROR_CHRONO_NO_NEG
    if (M.sp[4].on == K_CHRONO || M.sp[5].on == K_CHRONO)
        sight_soul(SG_NEG, 0, 0);       /* the lead's answers (m12 16.10): Aria's negative while its clock is out */
#endif
    CS16(2) = (u16)(M.y >> 8);
    CS16(4) = (u16)(M.x >> 8);
    if (M.right)
        CS16(0) |= ST_FACING_RIGHT;
    else
        CS16(0) &= ~ST_FACING_RIGHT;
    SAX_SCREEN = 0;                     /* gSaXData: nothing of the SA-X's own drawing */
#ifdef MIRROR_PROF
    {
        u32 n = (*(volatile u16 *)0x04000006 + 228 - v0) % 228;
        M.profStep = (u8)n;
        if (n > M.profMaxStep)
            M.profMaxStep = (u8)n;
    }
#endif
}

/* ---- the drawing (soma_gfx.c sa_hero_draw, after his own) ---- */
static u32 put(u32 slot, s32 x, s32 y, u32 shape, u32 size, u32 tile, u32 hf, u32 vf, u32 prio, u32 row)
{
    u16 *o;
    if (slot >= 128 || x <= -64 || x >= 240 || y <= -64 || y >= 160)
        return slot;
    o = sa_gOamData + 4 * slot;
    o[0] = (u16)((y & 0xFF) | (shape << 14));
    o[1] = (u16)((x & 0x1FF) | (hf << 12) | (vf << 13) | (size << 14));
    o[2] = (u16)(tile | (prio << 10) | (row << 12));
    return slot + 1;
}

static u32 shape_size(u32 w8, u32 h8, u32 *shape)
{
    if (w8 == h8) {
        *shape = 0;
        return w8 >= 8 ? 3 : w8 >= 4 ? 2 : w8 >= 2 ? 1 : 0;
    }
    if (w8 > h8) {
        *shape = 1;
        return w8 == 2 ? 0 : (w8 == 4 && h8 == 1) ? 1 : (w8 == 4) ? 2 : 3;
    }
    *shape = 2;
    return h8 == 2 ? 0 : (h8 == 4 && w8 == 1) ? 1 : (h8 == 4) ? 2 : 3;
}

static s32 sine16(s32 a)
{
    u32 v, neg;
    a = (a + 8) & 0xFFFF;
    neg = a & 0x8000;
    if (neg)
        a -= 0x8000;
    if (a & 0x4000)
        v = (a & 0xFFFFBFF0) ? sa_aria_sine[(0x800F - a) >> 4] : 0x10000;
    else
        v = sa_aria_sine[a >> 4];
    return neg ? -(s32)v : (s32)v;
}
static s32 q8(s32 v) { return v >= 0 ? v >> 8 : -((-v) >> 8); }
static s32 trunc16(s32 v) { return v >= 0 ? v >> 16 : -((-v) >> 16); }

/* The weapon as Aria draws it, from its sheet in OBJ 0x280 on (weapons.c sw_draw's rule, Aria's own entries: each part
 * one OAM entry from the sheet's tiles; the heavy weapon's 32 x 32 parts turned by an OAM matrix). Death's Sickle
 * (2026-11-21, m8-soma-weapons.md 19, the lead's "The Death Sickle sprite looks wrong"): every part of a heavy frame
 * is drawn (its three; the first two only before, so its blade was missing), and without double size, as Aria's
 * entries are (a turned part's corners outside its 32 x 32 box are cut, as Aria cuts them; double size showed them). */
static u32 draw_weapon(u32 slot, s32 bx, s32 by, u32 left, u32 prio)
{
    const u8 *rec = rec_of(M.weapon), *sp = sa_aria_weapon_sprites[rec[0x13]], *an, *fr, *parts;
    u32 cnt, tot, r, f, i, acc, np, cls = rec[8];
    /* (lane W, 2026-11-21, m8-soma-weapons.md 20: the whip, class 5, drawn as his, by the rule of classes 0, 2, 3) */
#ifdef SOMA_MUT_MIRROR_WHIP_HIDDEN      /* the soma-sax-weapons check's breakage: the whip not drawn, as before */
    if (cls == 5)
        return slot;
#endif
    if (M.kind == 4 || !M.t || M.t > M.n || !MH.sheet)
        return slot;
    r = M.t - 1u;
    an = w_anim(&cnt, &tot);
    f = an[4 + 4 * (cnt - 1)];
    for (i = 0, acc = 0; i < cnt; i++) {
        acc += an[4 + 4 * i + 1];
        if (r < acc) {
            f = an[4 + 4 * i];
            break;
        }
    }
    fr = rdp(sp + 4) + 16 * f;
    np = fr[5];
    parts = rdp(fr + 12);
    if (cls != 1) {
        s32 ey = by + 47, ex = bx + 32;
        if (r + 1 >= tot)
            return slot;
        for (i = 0; i < np && slot < 128; i++) {
            const u8 *p = parts + 12 * i;
            s32 px = (s8)p[0], py = (s8)p[1];
            u32 tx = p[4] >> 3, ty = p[5] >> 3, w8 = p[6] >> 3, h8 = p[7] >> 3, fl = p[10], shape, size;
            u32 hf = (left ? 1u : 0u) ^ ((fl >> 1) & 1), vf = fl & 1;
            s32 x = left ? -px - (s32)(w8 * 8) : px;
            if (!w8 || !h8 || tx + w8 > 16 || ty + h8 > 4)
                continue;
            size = shape_size(w8, h8, &shape);
            slot = put(slot, ex + x, ey + py, shape, size, SHEET_TILE + ty * 32 + tx, hf, vf, prio, WEAPON_ROW);
        }
        return slot;
    } else {
        u32 b16 = rec[0x16], t = r + 1, last = b16 == 0 ? 16 : 12, per = b16 == 0 ? 5 : 4;
        s32 step = b16 == 0 ? 0x980 : 0xCC0, ang, off, sn, cs, m0, m1, m2, m3, ex, ey, pa, pb, pc, pd;
        if (t >= sa_aria_heavy_life[b16])
            return slot;
        ang = -0x3000 + (s32)(t < last - 1 ? t : last - 1) * step;
        off = (s32)(t / per + 1);
        if (off > 3)
            off = 3;
        if (left) {
            ang = -ang;
            off = -off;
        }
        sn = sine16(ang);
        cs = sine16(ang + 0x4000);
        pa = q8(cs);
        pb = q8(sn);
        pc = q8(-sn);
        pd = q8(cs);
        if (left) {
            pa = -pa;
            pb = -pb;
        }
        m0 = cs >> 8;
        m1 = (-sn) >> 8;
        m2 = sn >> 8;
        m3 = cs >> 8;
        sa_gOamData[(HEAVY_MATRIX * 4 + 0) * 4 + 3] = (u16)pa;
        sa_gOamData[(HEAVY_MATRIX * 4 + 1) * 4 + 3] = (u16)pb;
        sa_gOamData[(HEAVY_MATRIX * 4 + 2) * 4 + 3] = (u16)pc;
        sa_gOamData[(HEAVY_MATRIX * 4 + 3) * 4 + 3] = (u16)pd;
        ex = (bx + 32 + off) << 16;
        ey = (by + 47 - 25) << 16;
#ifdef SOMA_MUT_MIRROR_TWO_PARTS
#define MIRROR_HEAVY_PARTS 2        /* the mutation: as before 2026-11-21 (the first two parts only) */
#else
#define MIRROR_HEAVY_PARTS 8
#endif
        for (i = 0; i < np && i < MIRROR_HEAVY_PARTS && slot < 128; i++) {
            const u8 *p = parts + 12 * i;
            s32 px = (s8)p[0], py = (s8)p[1], w = p[6], h = p[7], vx, vy, X, Y;
            s32 x = left ? -px - w : px;
            u16 *o;
            if (w != 32 || h != 32 || (p[4] >> 3) + 4 > 16 || (p[5] >> 3) + 4 > 4)
                continue;
            vx = (x << 16) + (w << 15);
            vy = (py << 16) + (h << 15);
            X = trunc16(m0 * (vx >> 8) + m1 * (vy >> 8) - (w << 15) + ex);
            Y = trunc16(m2 * (vx >> 8) + m3 * (vy >> 8) - (h << 15) + ey);
            if (X <= -32 || X >= 240 || Y <= -32 || Y >= 160)
                continue;
            o = sa_gOamData + 4 * slot;
            o[0] = (u16)((Y & 0xFF) | 0x100);                          /* affine, square (no double size: Aria's) */
            o[1] = (u16)((X & 0x1FF) | (HEAVY_MATRIX << 9) | (2u << 14)); /* 32 x 32 */
            o[2] = (u16)((SHEET_TILE + (p[5] >> 3) * 32 + (p[4] >> 3)) | (prio << 10) | (WEAPON_ROW << 12));
            slot++;
        }
        return slot;
    }
}

/* combat.c's spear drawing (the quarter sine in 8.8 of combat.c's SIN table, computed: floor(256 sin)), matrix 31 - k */
static s32 sin256(s32 a)
{
    s32 v = sine16(a * 256) >> 8;     /* 1/256 turns to Aria's 0x10000 a turn; 16.16 to 8.8 */
    return v;
}
static u32 spear_draw(u32 k, volatile struct Spear *sp, u32 slot, u32 prio)
{
    s32 x, y, a = M.ang[k], sn, cs;
    u32 idx = 31 - k, j;
    s32 m[4];
    u16 *o;
    if (!sp->drawn || slot >= 128)
        return slot;
    if (sp->on == SP_STUCK_ON && sp->age >= 2 && !(sp->age & 1))
        return slot;
    x = ((sp->dx >> 8) >> 2) - (sa_gBg1XPosition >> 2) - 32;
    y = ((sp->dy >> 8) >> 2) - (sa_gBg1YPosition >> 2) - 16;
    if (x <= -64 || x >= 240 || y <= -32 || y >= 160)
        return slot;
    sn = sin256(a);
    cs = sin256(64 - (a < 0 ? -a : a));
    m[0] = sp->right ? cs : -cs;
    m[1] = sn;
    m[2] = sp->right ? -sn : sn;
    m[3] = cs;
    for (j = 0; j < 4; j++)
        sa_gOamData[(idx * 4 + j) * 4 + 3] = (u16)m[j];
    o = sa_gOamData + 4 * slot;
    o[0] = (u16)((y & 0xFF) | 0x300 | (1u << 14));
    o[1] = (u16)((x & 0x1FF) | (idx << 9) | (2u << 14));
    o[2] = (u16)(SP_TILE | (prio << 10) | (SP_PAL_ROW << 12));
    return slot + 1;
}

/* m12 12: the Slime as combat.c draws it (Aria's, m8 23, 39): its head, an 8 x 8 cell 4 px left of and above its place,
 * its two cells by turns every 10 frames, and its trail of 8 cells at the head's places of the 8 frames before (the
 * newest two the largest); flipped when thrown left. From the mirror's tiles and row. */
static u32 slime_draw(u32 k, volatile struct Spear *sp, u32 slot, u32 prio)
{
    static const u8 DOT[8] = { 32, 32, 33, 33, 2, 2, 34, 34 };     /* from MS_TILE (combat.c's DOT) */
    s32 cx = ((sp->dx >> 8) >> 2) - (sa_gBg1XPosition >> 2), cy = ((sp->dy >> 8) >> 2) - (sa_gBg1YPosition >> 2);
    u32 age = SL_LIFE - ((u32)sp->vy >> 16), fl = sp->right ? 0 : 1, j, i = k - 4;
    if (!sp->drawn)
        return slot;
    slot = put(slot, cx - 4, cy - 4, 0, 0, MSL_TILE + ((age / 10) & 1), fl, 0, prio, MS_ROW);
    for (j = 0; j < 8; j++)
        slot = put(slot, (s32)M.trX[i][j] - (sa_gBg1XPosition >> 2) - 4,
                   (s32)M.trY[i][j] - (sa_gBg1YPosition >> 2) - 4, 0, 0, MS_TILE + DOT[j], fl, 0, prio, MS_ROW);
    return slot;
}

/* m12 12: Mandragora's picture frame by frame, combat.c's MD_PIC and MD_LEAF_RC (measured in Aria: m8 36,
 * tools/spikes/soma-mode/mandragora_frames.py; keep the two alike): bit 0 the stalk's phase, bits 1-3 the leaf cell, 0x80
 * nothing shown. Leaf cells: the sheet's row, column, size. */
static const u8 MMD_PIC[72] = {
    0x80, 0x00, 0x00, 0x00, 0x01, 0x01, 0x01, 0x00, 0x00, 0x00, 0x03, 0x03, 0x03, 0x04, 0x04, 0x04, 0x07, 0x07,
    0x07, 0x08, 0x08, 0x07, 0x07, 0x08, 0x08, 0x04, 0x04, 0x0B, 0x0B, 0x08, 0x08, 0x0B, 0x0B, 0x0D, 0x0D, 0x0E,
    0x0E, 0x0B, 0x0B, 0x08, 0x08, 0x0B, 0x0B, 0x0D, 0x0D, 0x0E, 0x0E, 0x0B, 0x0B, 0x08, 0x08, 0x0B, 0x0B, 0x0D,
    0x0D, 0x0E, 0x0E, 0x0B, 0x0B, 0x08, 0x08, 0x0B, 0x0B, 0x80, 0x0D, 0x80, 0x0E, 0x80, 0x0B, 0x80, 0x08, 0x80,
};
static const u8 MMD_LEAF_RC[8][3] = {
    {0, 0, 0}, {2, 10, 16}, {0, 10, 16}, {0, 8, 16}, {0, 4, 32}, {0, 0, 32}, {0, 12, 32}, {0, 12, 32},
};
#define MMDL_DIAG_A 6
#define MMDL_DIAG_B 7

/* m12 12: one Mandragora as combat.c md_draw draws it (Aria's): the 16 px stalk in front of its leaf cell four times,
 * mirrored about the centre (the diagonal frames twice). From the mirror's tiles and row; behind the mirror. */
static u32 md_draw(volatile struct Spear *sp, u32 slot, u32 prio)
{
    static const s8 Q[4][3] = { {-1, -1, 0}, {0, -1, 1}, {-1, 0, 2}, {0, 0, 3} };
    u32 f = sp->age, c = f < sizeof MMD_PIC ? MMD_PIC[f] : 0x80, k, ph, n, kk;
    s32 ex, ey;
    if (!sp->drawn || (c & 0x80))
        return slot;
    k = (c >> 1) & 7;
    ph = c & 1;
    M.mdLeaf = (u8)(k ? k : 1);
    M.mdRight = sp->right;
    ex = ((sp->dx >> 8) >> 2) - (sa_gBg1XPosition >> 2);
    ey = ((sp->dy >> 8) >> 2) - (sa_gBg1YPosition >> 2);
    slot = put(slot, ex - 8, ey - 16 + (s32)ph, 2, 0, MMD_STALK, 1, 0, prio, MS_ROW);
    slot = put(slot, ex, ey - 16 + (s32)ph, 2, 0, MMD_STALK, 0, 0, prio, MS_ROW);
    slot = put(slot, ex - 8, ey - (s32)ph, 2, 0, MMD_STALK + 1, 1, 0, prio, MS_ROW);
    slot = put(slot, ex, ey - (s32)ph, 2, 0, MMD_STALK + 1, 0, 0, prio, MS_ROW);
    if (!k)
        return slot;
    kk = k;
    if (sp->right && (k == MMDL_DIAG_A || k == MMDL_DIAG_B))
        kk = MMDL_DIAG_A + MMDL_DIAG_B - k;
    for (n = 0; n < 4; n++) {
        u32 fl = (u32)Q[n][2], hf = fl & 1, vf = (fl >> 1) & 1;
        if (kk == MMDL_DIAG_A && n != 1 && n != 2)
            continue;
        if (kk == MMDL_DIAG_B && n != 0 && n != 3)
            continue;
        if (MMD_LEAF_RC[k][2] == 32) {
            s32 x = ex + 32 * Q[n][0], y = ey + 32 * Q[n][1];
            slot = put(slot, x, y + (vf ? 16 : 0), 1, 2, MMD_LEAF, hf, vf, prio, MS_ROW);
            slot = put(slot, x, y + (vf ? 0 : 16), 1, 2, MMD_LEAF + 4, hf, vf, prio, MS_ROW);
        } else {
            slot = put(slot, ex + 16 * Q[n][0], ey + 16 * Q[n][1], 0, 1, MMD_LEAF, hf, vf, prio, MS_ROW);
        }
    }
    return slot;
}

/* m12 12: its blue soul's picture: Flying Armor's 32 x 32 armour in front of it (combat.c armor_draw: its two cells by
 * turns every 10 frames held, at its body's top-left + 4 px, or + 28 px facing left, 1 px higher on the second cell);
 * Buer's two 16 x 16 wheels about their centres (combat.c sc_draw). Buer's flames are not drawn for the mirror. */
static u32 armor_cell(void)
{
    return M.armorAge ? ((M.armorAge - 1u) / 10) & 1 : 0;
}
static u32 armor_draw(u32 slot, s32 bx, s32 by, u32 left, u32 prio)
{
    s32 x = bx + (left ? 28 : 4), y = by - 1 - (s32)armor_cell();
    if (!M.armorOn || M.blue != BLUE_FLYING_ARMOR)
        return slot;
    slot = put(slot, x, y, 1, 2, MB_TILE, left, 0, prio, MB_ROW);
    return put(slot, x, y + 16, 1, 2, MB_TILE + 4, left, 0, prio, MB_ROW);
}
static u32 wheels_draw(u32 slot, u32 prio)
{
    u32 k;
    if (!M.buOn || M.blue != BLUE_BUER)
        return slot;
    for (k = 0; k < 2; k++)
        slot = put(slot, (M.buWx[k] >> 2) - (sa_gBg1XPosition >> 2) - 8, (M.buWy[k] >> 2) - (sa_gBg1YPosition >> 2) - 8,
                   0, 1, MB_TILE, 0, 0, prio, MB_ROW);
    return slot;
}

/* Round 6 (m12 14): one frame of an Aria sprite drawn from its sheet in OBJ 0x340 on (sheet tile (x, y) at 0x340 +
 * 32 y + x) with row 13, at world px (wx, wy), mirrored when left. */
#define BS_TILE 0x340
#define BS_ROW 13
static u32 bs_draw(u32 slot, const u8 *sprite, u32 f, s32 wx, s32 wy, u32 left, u32 prio)
{
    const u8 *fr = rdp(sprite + 4) + 16 * f, *parts = rdp(fr + 12);
    u32 np = fr[5], i;
    s32 cx = sa_gBg1XPosition >> 2, cy = sa_gBg1YPosition >> 2;
    for (i = 0; i < np; i++) {
        const u8 *q = parts + 12 * i;
        s32 px = (s8)q[0], py = (s8)q[1];
        u32 w = q[6], h = q[7], vf = q[10] & 1, hf = (q[10] >> 1) & 1, shape, size;
        size = shape_size(w >> 3, h >> 3, &shape);
        if (left) {
            px = -px - (s32)w;
            hf ^= 1;
        }
        slot = put(slot, wx + px - cx, wy + py - cy, shape, size, BS_TILE + (u32)(q[5] >> 3) * 32 + (q[4] >> 3), hf,
                   vf, prio, BS_ROW);
    }
    return slot;
}

/* Its Catoblepas clouds (the cloud sprite's animation 0 by each one's age) or its Persephone (the maid at its feet, drawn
 * every other frame as it goes). */
static u32 blues_draw(u32 slot, u32 prio)
{
    u32 i;
    if (M.blue == SOUL_CATOBLEPAS && MB.brOn) {
        for (i = 0; i < 5; i++)
            if (MB.c[i].age != 0xFF) {
                volatile struct MCloud *c = &MB.c[i];
                slot = bs_draw(slot, soma_a_cato_sprite, bs_anim_frame(soma_a_cato_sprite, c->age, 0),
                               mcl_x(c) >> 16, mcl_y(c) >> 16, c->left, prio);
            }
    } else if (M.blue == SOUL_PERSEPHONE && MB.peState && !(MB.peState == 3 && (MB.peFade & 1))) {
        slot = bs_draw(slot, soma_a_pe_sprite, MB.peFrame, M.x >> 10, M.y >> 10, !M.right, prio);
    }
    return slot;
}

static u32 sox_any_draw(u32 slot, u32 prio);       /* lane SX, round R2: below */
static void sox_any_transfer(void);

u32 mirror_draw(u32 slot, u32 prio)
{
    volatile u8 *s;
    s32 x, y, k;
    u32 left, kneel, first = slot;
#ifdef MIRROR_PROF
    u32 v0 = *(volatile u16 *)0x04000006;
#endif
    if (MH.act)
        return sox_any_draw(slot, prio);   /* lane SX, round R2 (m14-sox.md): the steal, the SO-X, the return */
    if (!MH.on || M.magic != MIR_MAGIC)
        return slot;
#ifdef SOMA_MUT_MIRROR_NO_DRAW
    return slot;
#endif
    s = SPR(MH.slot);
    if (!(*(volatile u16 *)s & ST_EXISTS) || s[0x1D] != PSPRITE_SA_X_BOSS) {
        MH.on = 0;
        return slot;
    }
    kneel = MH.on == 2;
    if (kneel) {
        u32 pose = s[0x24];
        if (pose >= POSE_AFTER)
            return slot;
        if (MX.handed) {
            MH.drawn = 0;
            return slot;                /* round 6's third batch (m12 16.6): Fusion's SA-X shows its transformation */
        }
        if (M.anim != AN_CROUCH_DOWN && M.anim != AN_CROUCH)
            play(AN_CROUCH_DOWN);
        else if (M.anim == AN_CROUCH_DOWN && anim_done())
            play(AN_CROUCH);
        /* the transformation (Fusion's SA-X: its picture flashes before the monster comes, mf SaXUpdateGraphicsAndDraw
         * frames 24-33): the mirror's colours flash every 4 frames from the kneel's second half */
        if (pose >= 0x53 || (pose == 0x52 && s[0x2E] == 0))
            MH.flash = (u8)(((M.frames++ >> 2) & 1) ? 26 : 0);
        M.x = (s32)*(volatile u16 *)(s + 4) << 8;
        M.y = (s32)*(volatile u16 *)(s + 2) << 8;
    }
    if (sa_gSubGameMode1 == 2)
        step_anim();
    left = !M.right;
    x = (M.x >> 10) - (sa_gBg1XPosition >> 2) - 32;
    y = (M.y >> 10) - (sa_gBg1YPosition >> 2) + 2 - 64 + SOMA_FEET_DROP;
    M.mdLeaf = 0;                       /* m12 12: set again below while a Mandragora shows (the VBlank's copy) */
    if (!kneel) {
        slot = draw_weapon(slot, x, y, left, prio);
        slot = armor_draw(slot, x, y, left, prio);      /* m12 12 */
    }
    for (k = 0; k < 4 && slot + 2 <= 128; k++) {
        u32 ta = BODY_TILE + 8 * (u32)k;
        slot = put(slot, x + (left ? 32 : 0), y + 16 * k, 1, 2, ta, left, 0, prio, BODY_ROW);
        slot = put(slot, x + (left ? 0 : 32), y + 16 * k, 1, 2, ta + 4, left, 0, prio, BODY_ROW);
    }
    if (!kneel) {
        slot = wheels_draw(slot, prio);                 /* m12 12 */
        slot = blues_draw(slot, prio);                  /* round 6 (m12 14) */
    }
    if (MH.soulOut && !kneel) {
        u32 kk;
        own_begin();
        for (kk = 4; kk < 6; kk++) {
            volatile struct Spear *sp = &M.sp[kk];
            if (!sp->on)
                continue;
            if (sp->on == SP_FLY || sp->on == SP_STUCK_ON)
                slot = spear_draw(kk, sp, slot, prio);
            else if (sp->on == SL_ON_M)
                slot = slime_draw(kk, sp, slot, prio);  /* m12 12 */
            else if (sp->on == MD_ON_M)
                slot = md_draw(sp, slot, prio);         /* m12 12 */
            else
                slot = souls_red_draw(kk, M.sp, slot, prio);
        }
        own_end();
    }
    MH.drawn = (u8)(slot - first);
#ifdef MIRROR_PROF
    {
        u32 n = (*(volatile u16 *)0x04000006 + 228 - v0) % 228;
        M.profDraw = (u8)n;
        if (n > M.profMaxDraw)
            M.profMaxDraw = (u8)n;
    }
#endif
    return slot;
}

/* ---- VBlank (soma_gfx.c sa_hero_transfer): the tiles and colours ---- */
static const u32 *frame_src(u32 n)
{
    return (const u32 *)(sa_aria_soma_pages + (n >> 2) * 0x2004 + 4 + (n & 1) * 0x100 + ((n >> 1) & 1) * 0x1000);
}

static u16 blend(u16 c, u16 to, u32 k)
{
    u32 out = 0, sh;
    for (sh = 0; sh < 15; sh += 5) {
        s32 a = (c >> sh) & 31, b = (to >> sh) & 31;
        out |= (u32)(a + (((b - a) * (s32)k) >> 5)) << sh;
    }
    return (u16)out;
}

/* DMA 3, words (as the body's rows) */
static void dma32(const void *src, volatile void *dst, u32 words)
{
    *(volatile u32 *)0x040000D4 = (u32)src;
    *(volatile u32 *)0x040000D8 = (u32)dst;
    *(volatile u32 *)0x040000DC = 0x84000000u | words;
}

/* m12 12: the tiles and colours of its own pictures: the Slime's six cells or Mandragora's leaf and stalk (OBJ 0x300 on,
 * row 11), Buer's wheel cell of the frame (combat.c: the sheet's 8 cells, 4 frames each) or the armour's cell (OBJ 0x240
 * on, row 9). */
static void own_transfer(void)
{
    u32 r, i, k, slime = 0, md = 0;
    for (k = 4; k < 6; k++) {
        slime |= M.sp[k].on == SL_ON_M;
        md |= M.sp[k].on == MD_ON_M;
    }
    if (slime) {
        static const u16 CELLS[6][2] = { {0x000, MSL_TILE}, {0x020, MSL_TILE + 1}, {0x200, MSL_TILE + 32},
                                         {0x220, MSL_TILE + 33}, {0x400, MSLT_TILE}, {0x420, MSLT_TILE + 32} };
        for (r = 0; r < 6; r++)
            dma32(sa_aria_slime_tile + CELLS[r][0], VRAM_OBJ + CELLS[r][1] * 8, 8);
        for (i = 0; i < 16; i++)
            PAL_OBJ[MS_ROW * 16 + i] = sa_aria_slime_palette[i];
    } else if (md && M.mdLeaf) {
        u32 lk = M.mdLeaf < 8 ? M.mdLeaf : 1, n = MMD_LEAF_RC[lk][2] / 8;
        for (r = 0; r < n; r++)
            dma32(sa_aria_mandragora_sheet + (MMD_LEAF_RC[lk][0] + r) * 0x200 + MMD_LEAF_RC[lk][1] * 0x20,
                  VRAM_OBJ + (MMD_LEAF + (r & 2) * 2 + 32 * (r & 1)) * 8, n * 8);
        for (r = 0; r < 2; r++) {
            dma32(sa_aria_mandragora_sheet + (2 + r) * 0x200 + 9 * 0x20, VRAM_OBJ + (MMD_STALK + 32 * r) * 8, 8);
            dma32(sa_aria_mandragora_sheet + (2 + r) * 0x200 + 8 * 0x20, VRAM_OBJ + (MMD_STALK + 1 + 32 * r) * 8, 8);
        }
        for (i = 0; i < 16; i++)
            PAL_OBJ[MS_ROW * 16 + i] = sa_aria_mandragora_palette[i];
    }
    if (M.blue == SOUL_CATOBLEPAS || M.blue == SOUL_PERSEPHONE) {
        /* round 6 (m12 14): its sheet (four rows of 16 tiles) in OBJ 0x340 on, again every 64 frames; its colours */
        const u8 *sh = M.blue == SOUL_CATOBLEPAS ? soma_a_cato_sheet : soma_a_pe_sheet;
        const u16 *pl = M.blue == SOUL_CATOBLEPAS ? soma_a_cato_palette : soma_a_pe_palette;
        if (MB.sheet != M.blue || (M.frames & 63) == 0) {
            for (r = 0; r < 4; r++)
                dma32(sh + r * 0x200, VRAM_OBJ + (BS_TILE + 32 * r) * 8, 0x200 / 4);
            MB.sheet = M.blue;
        }
        for (i = 0; i < 16; i++)
            PAL_OBJ[BS_ROW * 16 + i] = pl[i];
    }
    if (M.buOn && M.blue == BLUE_BUER) {
        const u8 *cell = sa_aria_buer_sheet + 0x40 * ((M.buAge ? M.buAge - 1u : 0u) / 4 & 7);
        for (r = 0; r < 2; r++)
            dma32(cell + r * 0x200, VRAM_OBJ + (MB_TILE + 32 * r) * 8, 16);
        for (i = 0; i < 16; i++)
            PAL_OBJ[MB_ROW * 16 + i] = sa_aria_buer_palette[i];
        M.blueCell = 0xFF;
    } else if (M.armorOn && M.blue == BLUE_FLYING_ARMOR) {
        u32 c = armor_cell();
        const u8 *src = sa_aria_armor_sheet + c * 0x80;
        if (M.blueCell != c || VRAM_OBJ[MB_TILE * 8] != ((const u32 *)src)[0]) {
            for (r = 0; r < 4; r++)
                dma32(src + r * 0x200, VRAM_OBJ + (MB_TILE + (r & 2) * 2 + 32 * (r & 1)) * 8, 32);
            M.blueCell = (u8)c;
        }
        for (i = 0; i < 16; i++)
            PAL_OBJ[MB_ROW * 16 + i] = sa_aria_armor_palette[i];
    }
}

void mirror_transfer(void)
{
    u32 n, r, i, ok;
    const u32 *src;
    volatile u16 *pal = (volatile u16 *)M.pal;
    if (MH.act) {
        sox_any_transfer();             /* lane SX, round R2 (m14-sox.md) */
        return;
    }
    if (!MH.on || M.magic != MIR_MAGIC || (MH.on == 2 && MX.handed))
        return;
    n = MH.frame;
    src = frame_src(n);
    /* his frame: row r (8 px) of the 64 x 64 picture to tile row 16 + (r & 1), columns 8 (r >> 1) .. + 7; copied when
     * the frame changes or the tiles were overwritten (the first word of each row compared, as soma_gfx.c does) */
    ok = MH.copied == n;
    for (r = 0; ok && r < 8; r++)
        ok = VRAM_OBJ[(BODY_TILE + 32 * (r & 1) + 8 * (r >> 1)) * 8] == src[r * (0x200 / 4)];
    if (!ok) {
        for (r = 0; r < 8; r++) {
            *(volatile u32 *)0x040000D4 = (u32)(src + r * (0x200 / 4));
            *(volatile u32 *)0x040000D8 = (u32)(VRAM_OBJ + (BODY_TILE + 32 * (r & 1) + 8 * (r >> 1)) * 8);
            *(volatile u32 *)0x040000DC = 0x84000000u | (0x100 / 4);
        }
        MH.copied = (u8)n;
        M.copies++;
    }
    /* the weapon's sheet, once (and again if a room's load overwrote it) */
    if (MH.on == 1) {
        const u8 *rec = rec_of(M.weapon);
        const u32 *sheet = (const u32 *)(sa_aria_weapon_gfx[rec[0x12]] + 4);
        if (!MH.sheet || VRAM_OBJ[SHEET_TILE * 8] != sheet[0] || VRAM_OBJ[(SHEET_TILE + 96) * 8 + 8] != sheet[0x600 / 4 + 8]) {
            for (r = 0; r < 4; r++) {
                *(volatile u32 *)0x040000D4 = (u32)(sheet + r * (0x200 / 4));
                *(volatile u32 *)0x040000D8 = (u32)(VRAM_OBJ + (SHEET_TILE + 32 * r) * 8);
                *(volatile u32 *)0x040000DC = 0x84000000u | (0x200 / 4);
            }
            MH.sheet = 1;
        }
        for (i = 0; i < 16; i++)
            PAL_OBJ[WEAPON_ROW * 16 + i] = sa_aria_weapon_palettes[rec[0x15] * 16 + i];
    }
    for (i = 0; i < 16; i++) {
        u16 c = pal[i];
        if (i && MH.frozen)
            c = blend(c, 0x7F94, 18);
        else if (i && MX.white && MH.on == 2)
            c = blend(c, 0x7FFF, MX.white);         /* round 6's third batch (m12 16.6): its white-out */
        else if (i && MH.flash)
            c = blend(c, 0x7FFF, MH.flash > 20 ? 20 : MH.flash);
        PAL_OBJ[BODY_ROW * 16 + i] = c;
    }
    if (MH.on == 1)
        own_transfer();                 /* m12 12 */
    if (MH.soulOut && MH.on == 1 && M.red && M.red < 0x38 && souls_red_kind(M.red) >= SO_R4) {
        /* reds.c's kinds: their tiles at OWN_TILE0 and their colours in row 11, through the owner record */
        const u16 *p = souls_red_palette(M.red);
        own_set();
        souls_red_transfer(M.red, M.sp);
        reds_owner(0);
        if (p)
            for (i = 0; i < 16; i++)
                PAL_OBJ[OWN_ROW * 16 + i] = p[i];
    } else if (MH.shared && MH.on == 1 && !sc_spear_active()) {
        if (M.red == SOUL_WINGED_SKELETON) {
            for (r = 0; r < 2; r++)
                for (i = 0; i < 4 * 8; i++)
                    VRAM_OBJ[(SP_TILE + 32 * r) * 8 + i] =
                        ((const u32 *)(sa_aria_wskel_sheet + (r + 1) * 0x200 + 12 * 0x20))[i];
        } else {
            souls_red_transfer(M.red, M.sp);
        }
    }
}

/* ---- Lane SX, round R2 (docs/design/m14-sox.md 5.3, 5.4): the SO-X at the Omega ----
 * The AI table entry of PSPRITE_SA_X_OMEGA_CUTSCENE (0xC9, patch sox-omega-sax). While Samus is the hero: Fusion's
 * SaXOmega (the lead, 2026-11-22: no swap between the mimic and the Omega, so the hero of one is the hero of the
 * other). While Soma is: the sprite is the SO-X, his body recoloured as the mirror's, in OBJ 0x200-0x23F and row 8 (the SA-X's own), with
 * Fusion's poses and their timing (mf sa_x_omega.c, read), which the Omega reacts to (mf omega_metroid.c: it screams at
 * pose 0x45, steps back and sets work4 0x1A, swipes and sets 0x47):
 *   0x59 made from the X (its place 1.125 blocks lower), 0x5A forming (16 frames, white fading, as the mosaic's 16),
 *   0x16 falling (Aria's gravity), 8 standing 24 frames, 0x40 walking 30 frames toward the Omega, 0x42 16 frames,
 *   0x44 Lightning Doll thrown (Aria's throw; reds.c's doll through lane O's owner record, its tiles 0x240-0x27C and
 *   row 9, its hit nothing), 0x45, 0x46 (work4 26: it walks forward 25 frames; then every 40 frames, the first after
 *   50, another doll), 0x47/0x48 swiped: thrown back 4 px a frame in his knockback picture until it lands, 0x4A white
 *   for 8 frames (event 0x6A, as Fusion's revert), then 0x4B: its body gone, 13 souls leave its middle and fly into him
 *   (sox.c); when the last is in, what Fusion's X does when it is absorbed: the pose lock cleared (soma.c omega_frame
 *   stands him up), the event 0x6B (the Omega's immunity ends, his HP and MP back), the music faded; his souls are his
 *   again (sox.c, the bit cleared) and the sprite goes. */
extern void sa_SaXOmega(void);
extern u32 sa_EventCheckAdvance(u32 event);
extern void sa_FadeMusic(u32 timer);
extern void sa_SpriteUtilHealSamusOfOneTank(void);
extern volatile u8 sa_gPoseLock;
#define SOX_HEAL_FRAMES 42          /* the X's frames of IceBeamAbilityGettingAbsorbed: workY 20, then 1.0 to 0.3125 by 1/32 */
extern void sox_return_begin(s32 x, s32 y, u32 slot);
extern u32 sox_return_step(void);
extern u32 sox_draw(u32 slot, u32 prio);
extern void sox_vblank(void);
#define SOX_ACT_BODY 2
#define SOX_ACT_RETURN 3
#define SOUL_LIGHTNING_DOLL 45      /* Aria's red soul byte 45 (SkillLightningDollUse; reds.c K_DOLL, m8-soma-souls.md 14.10) */
#define SOX_DOLL_TILE 0x240         /* OBJ rows 18-19 (0x240-0x25C, 0x260-0x27C): the SA-X's beam tiles (m14-sox.md 4) */
#define SOX_DOLL_ROW 9              /* the SA-X's beam's row */
#define SOX_DOLL_MTX 17
#define SOX_FORM 16                 /* Fusion's mosaic count (X_PARASITE_MOSAIC_MAX_INDEX) */
#define SOX_DROP 72                 /* SaXOmegaInit: 1.125 blocks lower than the X (sub-pixels) */
#define SOX_SWIPE_VX (4 << 10)      /* SaXOmegaHitByOmega: a quarter block a frame */
#define SOX_WHITE 8
#define EVENT_SA_X_KILLED 0x6A      /* mf EVENT_SA_X_KILLED_BY_OMEGA_METROID (MARS the same) */
#define EVENT_ICE_BEAM 0x6B         /* EVENT_ICE_BEAM_ABILITY_RECOVERED (MARS Event_SaxAbsorbed) */

static u32 sox_doll_hit(u32 k, s32 l, s32 r, s32 t, s32 b, u32 worth)
{
    (void)k, (void)l, (void)r, (void)t, (void)b, (void)worth;
    return 0;                       /* the Omega is immune until 0x6B, as against the SA-X's beam; he is not its target */
}

static void sox_begin(void)
{
    volatile u8 *p = (volatile u8 *)&M;
    u32 i;
    for (i = 0; i < sizeof(struct Mir); i++)
        p[i] = 0;
    M.weapon = W_WEAPON < 59 ? W_WEAPON : 0;
    M.red = SOUL_LIGHTNING_DOLL;
    M.x = (s32)CS16(4) << 8;
    M.y = (s32)(CS16(2) + SOX_DROP) << 8;
    M.right = (u8)(HERO_X < CS16(4));   /* away from him (SpriteUtilMakeSpriteFaceAwayFromSamusDirection): the Omega */
    M.anim = 0xFF;
    play(AN_FALL);
    M.rng = (u16)(S_FRAMES * 0x9E37u + 1);
    M.magic = MIR_MAGIC;
    recolour();
    for (i = 0; i < 6; i++)
        OWN_MASK[i] = 0;
    for (i = 0; i < 6 * 16; i++)
        OWN_SIDE[i] = 0;
    M.own.sp0 = M.sp;
    M.own.mask = OWN_MASK;
    M.own.side = OWN_SIDE;
    M.own.hit = sox_doll_hit;
    M.own.tile0 = SOX_DOLL_TILE;
    M.own.mtx0 = SOX_DOLL_MTX;
    M.own.pal = SOX_DOLL_ROW;
    M.own.soul = M.red;
    MH.copied = 0xFF;
    MH.soulOut = 0;
    MH.shared = 0;
    MH.flash = 32;
    MH.slot = CS[0x23];
    MH.act = SOX_ACT_BODY;
    MH.on = 3;                          /* (soma_gfx.c's hooks call mirror_draw and mirror_transfer while it is not 0) */
    CS16(0) |= ST_NOT_DRAWN;           /* Fusion draws nothing of it; the SA-X's picture stays off */
    CS16(0x14) = 0;
    CS[0x25] = 0;                       /* samusCollision: none (SaXOmegaInit) */
    SAX_SCREEN = 0;
}

static void sox_throw(void)
{
    u32 k = M.sp[4].on ? 5 : 4;
    if (M.sp[k].on)
        return;
    OWN_MASK[k] = 0;
    M.sp[k].right = M.right;
    own_begin();
    souls_red_begin(&M.sp[k], M.red, (M.x >> 10) << 10, (M.y >> 10) << 10);
    own_end();
    MH.soulOut = 1;
    M.throws++;
    M.kind = 4;
    play(AN_THROW);
}

/* Its throw's picture; 1 while it plays. */
static u32 sox_throwing(void)
{
    if (M.kind != 4)
        return 0;
    if (!anim_done())
        return 1;
    M.kind = 0;
    play(AN_STAND);
    return 0;
}

static void sox_walk(void)
{
    s32 nx = M.x + (M.right ? WALK : -WALK), xs = nx >> 8, ys = M.y >> 8;
    if (!wall_at(xs + (M.right ? HALF_W : -HALF_W), ys))
        M.x = nx;
    M.walkFrames++;
    if (M.anim != AN_WALK && M.anim != AN_START)
        play(AN_START);
    else if (M.anim == AN_START && anim_done())
        play(AN_WALK);
}

static void sox_fall(void)
{
    s32 xs = M.x >> 8, ys;
    M.vy += M.vy < 128 ? GRAVITY : GRAVITY_FALL;
    if (M.vy > FALL_MAX)
        M.vy = FALL_MAX;
    ys = (M.y + M.vy) >> 8;
    if (M.vy >= 0 && floor_at(xs, ys)) {
        M.y = (ys & ~63) << 8;
        M.vy = 0;
        M.grounded = 1;
    } else {
        M.y += M.vy;
        M.grounded = 0;
    }
}

void soma_sox_omega(void)
{
    u32 pose = CS[0x24];
    if (!SOMA_ON) {
        sa_SaXOmega();
        return;
    }
#if defined(SOX_MUT_OMEGA_OLD) || defined(SOX_OMEGA_OFF)
    /* SOX_MUT_OMEGA_OLD: the sox-omega check's breakage, Fusion's SA-X and its X as before; SOX_OMEGA_OFF: the image
     * soma-sax-omega builds to keep checking m12-sax-soma.md 16.7's path (Fusion's own SA-X drawn while he is the
     * hero, mirror_sax_frames), which the SO-X otherwise takes the place of at the Omega */
    sa_SaXOmega();
    return;
#endif
    CS[0x26] = 1;                       /* ignoreSamusCollisionTimer (SaXOmega's first line) */
    if (pose == 0x59) {
        sox_begin();
        CS[0x24] = pose = 0x5A;
        CS[0x2E] = SOX_FORM;
    } else if (MH.act != SOX_ACT_BODY && MH.act != SOX_ACT_RETURN) {
        CS16(0) = 0;                    /* a start-up met it half-way (a death, a Continue): nothing to resume */
        return;
    }
    M.frames++;
    switch (pose) {
    case 0x5A:                          /* forming (Fusion's mosaic: 16 frames) */
        MH.flash = (u8)(2 * CS[0x2E]);
        if (--CS[0x2E] == 0) {
            MH.flash = 0;
            CS[0x24] = 0x16;
        }
        break;
    case 0x16:                          /* falling */
        play(AN_FALL);
        sox_fall();
        if (M.grounded) {
            play(AN_STAND);
            CS[0x24] = 8;
            CS[0x2E] = 24;
        }
        break;
    case 8:                             /* standing */
        if (--CS[0x2E] == 0) {
            CS[0x24] = 0x40;
            CS[0x2E] = 30;
        }
        break;
    case 0x40:                          /* walking in */
        sox_walk();
        if (--CS[0x2E] == 0) {
            play(AN_STAND);
            CS[0x24] = 0x42;
            CS[0x2E] = 16;
        }
        break;
    case 0x42:
        if (--CS[0x2E] == 0) {
            sox_throw();
            CS[0x24] = 0x44;
        }
        break;
    case 0x44:                          /* its first doll: when the throw's picture ends, 0x45 (the Omega screams) */
        if (!sox_throwing())
            CS[0x24] = 0x45;
        break;
    case 0x45:
        CS[0x24] = 0x46;
        CS[0x2E] = 50;
        CS[0x31] = 0;
        /* fall through */
    case 0x46:
        sox_throwing();
        if (CS[0x31] == 26) {           /* the Omega stepped back: walk on, once the throw is over */
            if (M.kind != 4) {
                sox_walk();
                CS[0x31]--;
            }
        } else if (CS[0x31]) {
            sox_walk();
            if (--CS[0x31] == 0) {
                play(AN_STAND);
                CS[0x2E] = 7;
            }
        } else if (M.kind != 4 && --CS[0x2E] == 0) {
            CS[0x2E] = 40;
            sox_throw();
        }
        break;
    case 0x47:                          /* swiped (the Omega set it) */
        souls_clear();
        M.kind = 0;
        M.vx = M.right ? -SOX_SWIPE_VX : SOX_SWIPE_VX;
        M.vy = KNOCK_VY;
        play(AN_KNOCK_BACK);
        CS[0x24] = 0x48;
        CS[0x2E] = 0;
        /* fall through */
    case 0x48: {
        s32 nx = M.x + M.vx;
        if (!wall_at((nx >> 8) + (M.vx < 0 ? -HALF_W : HALF_W), M.y >> 8))
            M.x = nx;
        sox_fall();
        if ((M.grounded && ++CS[0x2E] > 2) || M.frames > 2000) {
            CS[0x24] = 0x4A;
            CS[0x2E] = SOX_WHITE;
            sa_EventCheckAdvance(EVENT_SA_X_KILLED);    /* as Fusion's revert (SaXOmegaRevertingToXInit) */
        }
        break;
    }
    case 0x4A:                          /* white, then it bursts */
        MH.flash = 32;
        if (--CS[0x2E] == 0) {
            souls_clear();
            MH.soulOut = 0;
            CS[0x24] = 0x4B;
            sox_return_begin((M.x >> 10) << 16, ((M.y >> 10) - 16) << 16, CS[0x23]);
        }
        break;
    case 0x4B:                          /* its souls fly back into him */
        if (!sox_return_step()) {
            u32 k;
            sa_gPoseLock = 0;           /* the X's arrival (IceBeamAbilityGoingToTarget): he is freed */
            sa_EventCheckAdvance(EVENT_ICE_BEAM);        /* its absorption (IceBeamAbilityWaiting) */
            sa_FadeMusic(0);
            /* and its heal (IceBeamAbilityGettingAbsorbed: one tank a frame while it shrinks, 20 + 22 frames): Fusion's
             * energy full again, without which the Omega's hold counts no frees (soma.c omega_frame, OMEGA_LOW) */
#ifndef SOX_MUT_NO_HEAL                 /* the sox-omega check's breakage: no heal (the Omega's later holds never free him) */
            for (k = 0; k < SOX_HEAL_FRAMES; k++)
                sa_SpriteUtilHealSamusOfOneTank();
#else
            (void)k;
#endif
            MH.act = 0;
            MH.on = 0;
            M.magic = 0;
            CS16(0) = 0;
        }
        break;
    default:
        break;
    }
    if (MH.act == SOX_ACT_BODY && MH.soulOut)
        souls_step();
    CS16(2) = (u16)(M.y >> 8);
    CS16(4) = (u16)(M.x >> 8);
    SAX_SCREEN = 0;
}

static u32 sox_body_draw(u32 slot, u32 prio)
{
    s32 x, y, k;
    u32 left;
    if (M.magic != MIR_MAGIC)
        return slot;
    if (sa_gSubGameMode1 == 2)
        step_anim();
    left = !M.right;
    x = (M.x >> 10) - (sa_gBg1XPosition >> 2) - 32;
    y = (M.y >> 10) - (sa_gBg1YPosition >> 2) + 2 - 64 + SOMA_FEET_DROP;
    for (k = 0; k < 4 && slot + 2 <= 128; k++) {
        u32 ta = BODY_TILE + 8 * (u32)k;
        slot = put(slot, x + (left ? 32 : 0), y + 16 * k, 1, 2, ta, left, 0, prio, BODY_ROW);
        slot = put(slot, x + (left ? 0 : 32), y + 16 * k, 1, 2, ta + 4, left, 0, prio, BODY_ROW);
    }
    if (MH.soulOut) {
        own_begin();
        for (k = 4; k < 6; k++)
            if (M.sp[k].on)
                slot = souls_red_draw((u32)k, M.sp, slot, prio);
        own_end();
    }
    return slot;
}

static u32 sox_any_draw(u32 slot, u32 prio)
{
    u32 first = slot;
    if (MH.act == SOX_ACT_BODY)
        slot = sox_body_draw(slot, prio);
    slot = sox_draw(slot, prio);
    MH.drawn = (u8)(slot - first);
    return slot;
}

/* VBlank: the SO-X's frame (rows 16-17 of OBJ, as the mirror's), its colours in row 8, its doll's tiles and colours
 * (row 9); or the souls' rows (sox.c). */
static void sox_any_transfer(void)
{
    u32 r, i, n, ok;
    const u32 *src;
    volatile u16 *pal = (volatile u16 *)M.pal;
    if (MH.act != SOX_ACT_BODY || M.magic != MIR_MAGIC) {
        sox_vblank();
        return;
    }
    n = MH.frame;
    src = frame_src(n);
    ok = MH.copied == n;
    for (r = 0; ok && r < 8; r++)
        ok = VRAM_OBJ[(BODY_TILE + 32 * (r & 1) + 8 * (r >> 1)) * 8] == src[r * (0x200 / 4)];
    if (!ok) {
        for (r = 0; r < 8; r++)
            dma32(src + r * (0x200 / 4), VRAM_OBJ + (BODY_TILE + 32 * (r & 1) + 8 * (r >> 1)) * 8, 0x100 / 4);
        MH.copied = (u8)n;
        M.copies++;
    }
    for (i = 0; i < 16; i++) {
        u16 c = pal[i];
        if (i && MH.flash)
            c = blend(c, 0x7FFF, MH.flash > 32 ? 32 : MH.flash);
        PAL_OBJ[BODY_ROW * 16 + i] = c;
    }
    if (MH.soulOut) {
        const u16 *p = souls_red_palette(M.red);
        own_set();
        souls_red_transfer(M.red, M.sp);
        reds_owner(0);
        if (p)
            for (i = 0; i < 16; i++)
                PAL_OBJ[SOX_DOLL_ROW * 16 + i] = p[i];
    }
}
