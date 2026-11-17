/* Lane B of the Soma mode (docs/design/m8-soma-bosses.md): the story's pads and bosses with Soma as the hero.
 *
 * The pads (m8-soma-bosses.md 3). Fusion's navigation, data, security, operations-room and recharge pads all ask
 * NavPadDetectSamus (vanilla 0x0802A0B8, mf navigation_pad.c; the same bytes on MARS) whether the hero stands on
 * them: feet exactly one sub-pixel above the pad's y and x within a block of its middle. A pad that sees a hero there
 * on two calls in a row (its idle, then after its 16-frame press animation) takes the body. Samus runs at up to 12
 * sub-pixels a frame and is past the two-block window before the press ends; Soma walks at 6 and was taken every
 * time he walked across one (m4-survey-station.md 4; measured again in the Soma mode, m8-soma-bosses.md 2). So with
 * the switch set the pad sees him only while he stands still: his horizontal speed (SomaState +0x0C) is 0. A hero
 * who stops on a pad is taken as Samus is; one who walks on is not; one who walks off a pad after its conversation
 * releases it at once, as Samus does. With the switch clear the vanilla rule is unchanged.
 *
 * State: struct Boss at IWRAM 0x03006480-0x030064FF (lane B's range, m8-orchestration.md 3; a canary over it stayed
 * intact from the docking bay to Arachnus on the MARS base, m8-soma-bosses.md 3). */
typedef unsigned char u8;
typedef unsigned short u16;
typedef int s32;
typedef unsigned u32;

struct Boss {               /* at 0x03006480 */
    u16 padSeen;            /* +00 calls that found him on a pad, standing */
    u16 padRefused;         /* +02 calls that found him on a pad, moving, and answered no */
};
#define B (*(volatile struct Boss *)0x03006480)

#define SOMA_ON (*(volatile u8 *)0x03006000)
#define SOMA_VX (*(volatile s32 *)0x0300600C)

extern volatile u8 sa_gSamusData[];
extern volatile u8 sa_gCurrentSprite[];

#define SAMUS_X (*(volatile u16 *)(sa_gSamusData + 0x16))
#define SAMUS_Y (*(volatile u16 *)(sa_gSamusData + 0x18))
#define SPRITE_Y (*(volatile u16 *)(sa_gCurrentSprite + 2))
#define SPRITE_X (*(volatile u16 *)(sa_gCurrentSprite + 4))
#define BLOCK 64

/* NavPadDetectSamus, reached by a longjump at its entry (patches.json "soma-pad-detect"); returns to its caller. */
u8 boss_pad_detect(void)
{
    u16 sy = SAMUS_Y, sx = SAMUS_X, py = SPRITE_Y, px = SPRITE_X;
    if (sy != (u16)(py - 1) || !((s32)px - BLOCK < (s32)sx && (s32)px + BLOCK > (s32)sx))
        return 0;
    if (SOMA_ON) {
#ifndef SOMA_MUT_PAD_WALK       /* the soma-pads check's deliberate breakage: pads take him as they take Samus */
        if (SOMA_VX != 0) {
            B.padRefused++;
            return 0;
        }
#endif
        B.padSeen++;
    }
    return 1;
}
