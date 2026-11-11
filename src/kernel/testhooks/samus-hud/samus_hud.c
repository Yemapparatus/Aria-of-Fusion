/* TEST ONLY. Samus's HUD in the castle (docs/design/port-samus-hud-proto.md).
 *
 * Replaces Aria's HP-display update (vanilla 0x0804306C), which the HUD entity (slot 0x16..0x19) runs once a frame.
 * Mailbox, EWRAM 0x0203FF00 (top of EWRAM; the spike checks it stays zero in vanilla play):
 *   +0 u8  flag: 0 = vanilla HUD, 1 = Samus HUD
 *   +1 u8  source of the big number: 0 = mailbox +2, 1 = Aria's HP word 0x0201327A (the HP-word proxy),
 *          2 = Aria's own rolling HUD counter (EWRAM +0x404)
 *   +2 u16 energy   +4 u16 missiles   +6 s8 missile x offset (px, from the HP number)   +7 s8 y offset
 *   +8 u32 update count   +12 u32 Samus-draw count
 *   +16 u16 BG0 map cell value: when non-zero and the flag is set, written to BG0 row 2 columns 4-11 (the MP bar)
 *       each update (experiment: does it hold against Aria's bar writer?)
 * Flag clear: the vanilla routine exactly (entity +0x59 |= 4; if the s16 at EWRAM +0x404 differs from the cached
 * value at +0x2C, rebuild the digits and cache it), and the draw pointer is put back to vanilla. */
#define BOX ((volatile unsigned char *)0x0203FF00)
#define U16(o) (*(volatile unsigned short *)(BOX + (o)))
#define U32(o) (*(volatile unsigned int *)(BOX + (o)))

typedef unsigned char u8;
extern void shud_set_digits(u8 *e, int value);
extern void shud_draw_digits(u8 *e);
extern unsigned int shud_ewram_ptr;
extern volatile short shud_hp;

void shud_draw(u8 *e);

#define I32(o) (*(int *)(e + (o)))

void shud_update(u8 *e)
{
    int v;
    e[0x59] |= 4;
    U32(8) += 1;
    if (BOX[0] == 1) {
        u8 src = BOX[1];
        if (src == 1)
            v = shud_hp;
        else if (src == 2)
            v = *(volatile short *)(shud_ewram_ptr + 0x404);
        else
            v = U16(2);
        I32(4) = (int)shud_draw;
        if (U16(16)) {
            unsigned int sb = (*(volatile unsigned short *)0x04000008 >> 8) & 0x1F;
            volatile unsigned short *m = (volatile unsigned short *)(0x06000000 + sb * 0x800) + 2 * 32;
            int c;
            for (c = 4; c <= 11; c++)
                m[c] = U16(16);
        }
    } else {
        v = *(volatile short *)(shud_ewram_ptr + 0x404);
        I32(4) = (int)shud_draw_digits;
    }
    if (v != I32(0x2C)) {
        shud_set_digits(e, v);
        I32(0x2C) = v;
    }
}

/* The draw: Aria's own number draw for the energy, then the same routine again for the missile count, from a
 * temporary digit set at another position. The entity's digit codes (+0x10..+0x2B), position and +0x65 are restored. */
void shud_draw(u8 *e)
{
    u8 save[0x1C];
    int i, x, y;
    shud_draw_digits(e);
    if (BOX[0] != 1)
        return;
    U32(12) += 1;
    for (i = 0; i < 0x1C; i++)
        save[i] = e[0x10 + i];
    x = I32(0x40);
    y = I32(0x44);
    shud_set_digits(e, U16(4));
    I32(0x40) = x + ((int)(signed char)BOX[6] << 16);
    I32(0x44) = y + ((int)(signed char)BOX[7] << 16);
    shud_draw_digits(e);
    I32(0x40) = x;
    I32(0x44) = y;
    for (i = 0; i < 0x1C; i++)
        e[0x10 + i] = save[i];
}
