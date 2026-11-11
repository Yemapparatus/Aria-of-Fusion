/* TEST ONLY. SP-18a of docs/design/port-hero-state.md: the native hero serializers, run by an emulator spike
 * (tools/spikes/hero-records/) from each engine's per-frame soft-reset check. Results: docs/design/port-hero-records.md.
 *
 * Mailbox: IWRAM 0x03007FE0-0x03007FEF (as front-probe's). The spike writes [4..7] the record buffer's address
 * (little-endian), then [0] a command; the hook runs it once, writes [8] a result (0 good; 1 wrong hero id, 2 wrong
 * version, 3 wrong payload size, 4 CRC differs, 5 wrong engine for this command), [9..10] the payload CRC it computed,
 * [14] the engine (0xF0 Fusion, 0xA0 Aria), last [15] = command | 0x80, and clears [0].
 *   1 TO_RECORD    serialize the running engine's native hero into the buffer
 *   2 FROM_RECORD  check the buffer's header and CRC, then write the hero back into the running engine
 *   3 CHECK        check the header and CRC only (a record carried in from the other engine, held unchanged)
 *
 * Record (all little-endian): 0x10-byte header: hero id (1 Samus, 2 Soma), version (1), payload size (2), CRC-16
 * CCITT of the payload (2), engine that wrote it (1), 9 reserved. Payloads as docs/design/port-hero-records.md. */

#define BOX ((volatile unsigned char *)0x03007FE0)

extern volatile short hr_gMainGameMode;
extern volatile unsigned char hr_gDisableSoftReset;
extern volatile unsigned short hr_gButtonInput;

#define GAME_MODE_SOFT_RESET 2
#define SOFTRESET_KEYS 0x000F

enum { CMD_TO = 1, CMD_FROM, CMD_CHECK };
enum { HERO_SAMUS = 1, HERO_SOMA = 2, REC_VERSION = 1, HDR = 0x10 };
enum { R_OK = 0, R_ID, R_VER, R_SIZE, R_CRC, R_ENGINE };

/* Fusion RAM (vanilla = combined; RAM is not relocated). mf include/structs/samus.h and globals. */
#define F_EQUIPMENT ((volatile unsigned char *)0x03001310)   /* gEquipment, 0x10 */
#define F_PERMANENT ((volatile unsigned char *)0x0300003B)   /* gNumberOfCollectedTanks; MARS PermanentUpgrades */
#define F_WEAPON_HL ((volatile unsigned char *)0x0300124C)   /* gSamusData.weaponHighlighted */
#define F_ABILITY_COUNT ((volatile unsigned char *)0x0300001B)
#define SAMUS_PAYLOAD 0x20

/* Aria EWRAM. cvaos include/structs/ewram.h struct EwramData_unk1325C. */
#define A_PLAYER ((volatile unsigned char *)0x0201325C)      /* player block, 0x190 */
#define A_PLAYER_SIZE 0x190
#define A_CURRENT_CHARACTER_OFS 0x0A                         /* 0x02013266, u8 (cvaos): Soma/Julius, left to the world */
#define SOMA_PAYLOAD (A_PLAYER_SIZE + 0x10)

static unsigned crc16(volatile const unsigned char *p, unsigned n)
{
    unsigned c = 0xFFFF, i, b;
    for (i = 0; i < n; i++) {
        c ^= (unsigned)p[i] << 8;
        for (b = 0; b < 8; b++)
            c = (c & 0x8000) ? ((c << 1) ^ 0x1021) & 0xFFFF : (c << 1) & 0xFFFF;
    }
    return c;
}

static volatile unsigned char *buffer(void)
{
    return (volatile unsigned char *)(BOX[4] | (unsigned)BOX[5] << 8 | (unsigned)BOX[6] << 16
                                      | (unsigned)BOX[7] << 24);
}

static void header(volatile unsigned char *r, unsigned hero, unsigned size, unsigned engine)
{
    unsigned i, c = crc16(r + HDR, size);
    r[0] = (unsigned char)hero;
    r[1] = REC_VERSION;
    r[2] = (unsigned char)size;
    r[3] = (unsigned char)(size >> 8);
    r[4] = (unsigned char)c;
    r[5] = (unsigned char)(c >> 8);
    r[6] = (unsigned char)engine;
    for (i = 7; i < HDR; i++)
        r[i] = 0;
    BOX[9] = (unsigned char)c;
    BOX[10] = (unsigned char)(c >> 8);
}

static unsigned check(volatile const unsigned char *r, unsigned hero, unsigned size)
{
    unsigned c;
    if (r[0] != hero)
        return R_ID;
    if (r[1] != REC_VERSION)
        return R_VER;
    if ((r[2] | (unsigned)r[3] << 8) != size)
        return R_SIZE;
    c = crc16(r + HDR, size);
    BOX[9] = (unsigned char)c;
    BOX[10] = (unsigned char)(c >> 8);
    if ((r[4] | (unsigned)r[5] << 8) != c)
        return R_CRC;
    return R_OK;
}

/* ---------------------------------------------------------------- Samus (runs inside Fusion) */

void fusion_samus_to_record(volatile unsigned char *r)
{
    volatile unsigned char *p = r + HDR;
    unsigned i;
    for (i = 0; i < 0x10; i++)
        p[i] = F_EQUIPMENT[i];
    for (i = 0; i < 3; i++)
        p[0x10 + i] = F_PERMANENT[i];
    p[0x13] = *F_WEAPON_HL;
    p[0x14] = *F_ABILITY_COUNT;
    for (i = 0x15; i < SAMUS_PAYLOAD; i++)   /* status flags (none in Fusion) and reserved */
        p[i] = 0;
    header(r, HERO_SAMUS, SAMUS_PAYLOAD, 0xF0);
}

int fusion_samus_from_record(volatile const unsigned char *r)
{
    volatile const unsigned char *p = r + HDR;
    unsigned i, e = check(r, HERO_SAMUS, SAMUS_PAYLOAD);
    if (e)
        return (int)e;
    for (i = 0; i < 0x0D; i++)               /* +0xD security level and +0xE downloaded maps are the world's */
        F_EQUIPMENT[i] = p[i];
    F_EQUIPMENT[0x0F] = (unsigned char)((p[0] | (unsigned)p[1] << 8) < 30);   /* lowHealth, as mf hud.c */
    for (i = 0; i < 3; i++)
        F_PERMANENT[i] = p[0x10 + i];
    *F_WEAPON_HL = p[0x13];
    *F_ABILITY_COUNT = p[0x14];
    return R_OK;
}

/* ---------------------------------------------------------------- Soma (runs inside Aria) */

void aria_soma_to_record(volatile unsigned char *r)
{
    volatile unsigned char *p = r + HDR;
    unsigned i;
    for (i = 0; i < A_PLAYER_SIZE; i++)
        p[i] = A_PLAYER[i];
    for (i = A_PLAYER_SIZE; i < SOMA_PAYLOAD; i++)   /* status: location not measured; written as zero */
        p[i] = 0;
    header(r, HERO_SOMA, SOMA_PAYLOAD, 0xA0);
}

int aria_soma_from_record(volatile const unsigned char *r)
{
    volatile const unsigned char *p = r + HDR;
    unsigned i, e = check(r, HERO_SOMA, SOMA_PAYLOAD);
    if (e)
        return (int)e;
    for (i = 0; i < A_PLAYER_SIZE; i++)
        if (i != A_CURRENT_CHARACTER_OFS)
            A_PLAYER[i] = p[i];
    return R_OK;
}

/* ---------------------------------------------------------------- per-frame command hooks */

static void done(unsigned cmd, unsigned result, unsigned engine_tag)
{
    BOX[8] = (unsigned char)result;
    BOX[14] = (unsigned char)engine_tag;
    BOX[0] = 0;
    BOX[15] = (unsigned char)(cmd | 0x80);
}

static unsigned run(unsigned cmd, int fusion)
{
    volatile unsigned char *r = buffer();
    if (cmd == CMD_TO) {
        if (fusion)
            fusion_samus_to_record(r);
        else
            aria_soma_to_record(r);
        return R_OK;
    }
    if (cmd == CMD_FROM)
        return fusion ? (unsigned)fusion_samus_from_record(r) : (unsigned)aria_soma_from_record(r);
    if (cmd == CMD_CHECK) {
        if (r[0] == HERO_SAMUS)
            return check(r, HERO_SAMUS, SAMUS_PAYLOAD);
        return check(r, HERO_SOMA, SOMA_PAYLOAD);
    }
    return R_ENGINE;
}

void herorec_fusion_softreset_check(void)
{
    unsigned cmd = BOX[0];
    if (cmd)
        done(cmd, run(cmd, 1), 0xF0);
    if (hr_gMainGameMode != GAME_MODE_SOFT_RESET && !hr_gDisableSoftReset
        && (hr_gButtonInput & SOFTRESET_KEYS) == SOFTRESET_KEYS)
        hr_gMainGameMode = GAME_MODE_SOFT_RESET;
}

void herorec_aria_step(void)
{
    unsigned cmd = BOX[0];
    if (cmd)
        done(cmd, run(cmd, 0), 0xA0);
}
