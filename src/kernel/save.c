/* save.c - the kernel's save layer: one 32 KiB save chip shared by both engines (docs/design/m1-shared-save.md).
 *
 * Three parts:
 *  1. Engine wrappers, reached through the kernel's guarded patches (src/kernel/patches.json, group "save"):
 *       ksram_fusion_write   F1: replaces Fusion's SramWrite (vanilla 0x08004C54). A firewall: stores only the
 *                            bytes that fall in Fusion's rows, drops the rest.
 *       ksram_aria_write     A1: replaces Aria's WriteSramFast (vanilla 0x080D81A4). Aria's view of the chip is
 *                            shifted by a constant into its window (AOF_SAVE_ARIA_BASE); offsets outside the
 *                            mapped ranges are dropped.
 *       ksram_aria_read      A2: what Aria's gReadSramFast cell points to instead of its RAM read core. Reads the
 *                            mapped ranges through that RAM core (0x030021E1), shifted; outside them reads zero.
 *       ksram_aria_verify    A3: the same for gVerifySramFast (RAM core 0x03002141); outside the mapped ranges
 *                            the expected bytes are compared with zero.
 *       ksram_aria_format    A4: replaces Aria's SramInitialize (vanilla 0x08001004): zero Aria's own rows and
 *                            write its magic (read from Aria's ROM at run time), as the vanilla wipe does for the
 *                            whole chip.
 *  2. The kernel directory: a 32-byte record at two chip offsets (primary and backup), see dir_* below.
 *  3. The API for the engine units (kernel.h) and the cold-boot rule (ksave_cold_boot, called by kernel_boot).
 *
 * The kernel has no RAM of its own: everything here lives on the caller's stack. Chip reads run from RAM (a loop
 * copied to the stack, or Aria's own RAM cores); chip writes run from ROM (save_core.s). Byte accesses only.
 * Addresses in comments are vanilla. */
#include "kernel.h"
#include "aof_save_layout.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#define CHIP_END (AOF_SAVE_CHIP + AOF_SAVE_CHIP_SIZE)

/* save_core.s */
extern void ksram_kernel_copy(const u8 *src, volatile u8 *dst, u32 n);
extern void ksram_fusion_copy(const u8 *src, volatile u8 *dst, u32 n);
extern void ksram_aria_copy(const u8 *src, volatile u8 *dst, u32 n);
extern void ksram_aria_fill(volatile u8 *dst, u32 value, u32 n);
extern void ksram_wait_sram(void);
extern const u16 ksram_read_tmpl[], ksram_read_tmpl_end[];

/* Engine addresses (src/kernel/symbols.txt; Aria ROM addresses translated by the build). */
extern const u8 aria_read_sram_core[];    /* Aria's RAM copy of ReadSramFast_Core, Thumb (value 0x030021E1) */
extern const u8 aria_verify_sram_core[];  /* Aria's RAM copy of VerifySramFast_Core, Thumb (value 0x03002141) */
extern const u8 aria_sram_magic[];        /* Aria's 16-byte save magic in ROM (vanilla 0x084F0B18) */
extern u8 *const aria_ewram_data_ptr[];   /* ROM word holding gEwramData (vanilla 0x084F0B14) */
#define ARIA_MAGIC_LEN 16u
#define ARIA_WIPE_BUF 0x133F4u             /* gEwramData->unk_133F4, the 0x1000-byte buffer SramInitialize uses */
#define ARIA_WIPE_BUF_LEN 0x1000u

typedef void (*read_fn)(const volatile u8 *src, u8 *dst, u32 n);
typedef u32 (*verify_fn)(const u8 *src, const volatile u8 *dst, u32 n);

static const u32 fusion_ranges[AOF_SAVE_FUSION_RANGES][2] = {AOF_SAVE_FUSION_RANGE_LIST};
static const u32 aria_ranges[AOF_SAVE_ARIA_RANGES][2] = {AOF_SAVE_ARIA_RANGE_LIST};

static inline u32 is_chip(u32 a)
{
    return (a >> 25) == (AOF_SAVE_CHIP >> 25);    /* 0x0E000000-0x0FFFFFFF, mirrors included */
}

static void plain_copy(const u8 *src, u8 *dst, u32 n)
{
    while (n--)
        *dst++ = *src++;
}

/* ------------------------------------------------------------------ reading the chip from RAM */

/* Copy n bytes from chip offset `off` to dst, with the read loop running in a stack copy. */
static void chip_read(u32 off, u8 *dst, u32 n)
{
    u16 code[16];
    const u16 *s = ksram_read_tmpl;
    u16 *d = code;
    while (s < ksram_read_tmpl_end)
        *d++ = *s++;
    __asm__ volatile("" ::: "memory");
    ksram_wait_sram();
    ((read_fn)((u32)code | 1u))((const volatile u8 *)(AOF_SAVE_CHIP + off), dst, n);
}

/* ------------------------------------------------------------------ 1. engine wrappers */

/* F1. void SramWrite(u8 *src, u8 *dest, u32 size) (mf src/sram/sram.c). Only the parts of [dest, dest + size) that
 * lie in Fusion's rows are stored; everything else is dropped. A destination outside the save chip is copied
 * plainly, as vanilla would (Fusion never does this). */
void ksram_fusion_write(const u8 *src, u8 *dst, u32 n)
{
    u32 a = (u32)dst, end, i;
    if (!is_chip(a)) {
        plain_copy(src, dst, n);
        return;
    }
    a -= AOF_SAVE_CHIP;                  /* an offset at or above the chip size (a mirror) matches no range */
    end = a + n;
    if (end < a || end > AOF_SAVE_CHIP_SIZE)
        end = AOF_SAVE_CHIP_SIZE;
    for (i = 0; i < AOF_SAVE_FUSION_RANGES; i++) {
        u32 lo = fusion_ranges[i][0], hi = fusion_ranges[i][1];
        if (lo < a)
            lo = a;
        if (hi > end)
            hi = end;
        if (lo < hi)
            ksram_fusion_copy(src + (lo - a), (volatile u8 *)(AOF_SAVE_CHIP + lo), hi - lo);
    }
}

/* One piece of Aria's view: [o, end) all mapped (phys = o + AOF_SAVE_ARIA_BASE) or all unmapped. Returns end. */
static u32 aria_piece(u32 o, u32 limit, u32 *mapped)
{
    u32 i, end = limit;
    for (i = 0; i < AOF_SAVE_ARIA_RANGES; i++) {
        u32 lo = aria_ranges[i][0], hi = aria_ranges[i][1];
        if (o >= lo && o < hi) {
            *mapped = 1;
            return hi < limit ? hi : limit;
        }
        if (lo > o && lo < end)
            end = lo;
    }
    *mapped = 0;
    return end;
}

/* A1. void WriteSramFast(const u8 *src, u8 *dst, u32 size) (cvaos src/agb_sram.c). */
void ksram_aria_write(const u8 *src, u8 *dst, u32 n)
{
    u32 o, end;
    if (!is_chip((u32)dst)) {
        plain_copy(src, dst, n);
        return;
    }
    o = (u32)dst - AOF_SAVE_CHIP;
    end = o + n;
    if (end < o || end > AOF_SAVE_CHIP_SIZE)
        end = AOF_SAVE_CHIP_SIZE;        /* nothing of Aria's view lies past the chip size */
    while (o < end) {
        u32 mapped, e = aria_piece(o, end, &mapped);
        if (mapped)
            ksram_aria_copy(src, (volatile u8 *)(AOF_SAVE_CHIP + AOF_SAVE_ARIA_BASE + o), e - o);
        src += e - o;
        o = e;
    }
}

/* A2. gReadSramFast(const u8 *src, u8 *dst, u32 size): src in Aria's view of the chip. */
void ksram_aria_read(const u8 *src, u8 *dst, u32 n)
{
    u32 o = (u32)src - AOF_SAVE_CHIP, end = o + n;
    if (!is_chip((u32)src)) {
        ((read_fn)(u32)aria_read_sram_core)((const volatile u8 *)src, dst, n);
        return;
    }
    while (o < end) {
        u32 mapped, e = aria_piece(o, end < AOF_SAVE_CHIP_SIZE ? end : AOF_SAVE_CHIP_SIZE, &mapped);
        if (o >= AOF_SAVE_CHIP_SIZE)
            e = end, mapped = 0;
        if (mapped)
            ((read_fn)(u32)aria_read_sram_core)((const volatile u8 *)(AOF_SAVE_CHIP + AOF_SAVE_ARIA_BASE + o), dst,
                                                e - o);
        else
            for (u32 k = 0; k < e - o; k++)
                dst[k] = 0;
        dst += e - o;
        o = e;
    }
}

/* A3. gVerifySramFast(const u8 *src, u8 *dst, u32 size): 0 if the chip (Aria's view) holds src, else the Aria-view
 * address of the first difference. Unmapped offsets read as zero. */
u32 ksram_aria_verify(const u8 *src, const u8 *dst, u32 n)
{
    u32 o = (u32)dst - AOF_SAVE_CHIP, end = o + n;
    if (!is_chip((u32)dst))
        return ((verify_fn)(u32)aria_verify_sram_core)(src, (const volatile u8 *)dst, n);
    while (o < end) {
        u32 mapped, e = aria_piece(o, end < AOF_SAVE_CHIP_SIZE ? end : AOF_SAVE_CHIP_SIZE, &mapped);
        if (o >= AOF_SAVE_CHIP_SIZE)
            e = end, mapped = 0;
        if (mapped) {
            u32 bad = ((verify_fn)(u32)aria_verify_sram_core)(
                src, (const volatile u8 *)(AOF_SAVE_CHIP + AOF_SAVE_ARIA_BASE + o), e - o);
            if (bad)
                return bad - AOF_SAVE_ARIA_BASE;
        } else {
            for (u32 k = 0; k < e - o; k++)
                if (src[k])
                    return AOF_SAVE_CHIP + o + k;
        }
        src += e - o;
        o = e;
    }
    return 0;
}

/* A4. u32 SramInitialize(void) (cvaos src/code_08001004.c). Vanilla zero-fills its EWRAM buffer, writes it over the
 * whole chip in 0x1000-byte chunks with verify, then writes the magic from that buffer. Here: the same EWRAM buffer
 * state (zeros, magic in its first 16 bytes), Aria's rows zeroed, the magic written; nothing else on the chip is
 * touched. Returns 0 (success), as vanilla does when every write verified. */
u32 ksram_aria_format(void)
{
    u8 *buf = aria_ewram_data_ptr[0] + ARIA_WIPE_BUF;
    u32 i;
    for (i = 0; i < ARIA_WIPE_BUF_LEN; i += 4)    /* word-aligned buffer (vanilla fills it with a 32-bit DMA) */
        *(u32 *)(buf + i) = 0;
    for (i = 0; i < ARIA_MAGIC_LEN; i++)
        buf[i] = aria_sram_magic[i];
    for (i = 0; i < AOF_SAVE_ARIA_RANGES; i++)
        ksram_aria_fill((volatile u8 *)(AOF_SAVE_CHIP + AOF_SAVE_ARIA_BASE + aria_ranges[i][0]), 0,
                        aria_ranges[i][1] - aria_ranges[i][0]);
    ksram_aria_copy(buf, (volatile u8 *)(AOF_SAVE_CHIP + AOF_SAVE_ARIA_BASE), ARIA_MAGIC_LEN);
    return 0;
}

/* ------------------------------------------------------------------ 2. the directory */

/* The record (docs/design/m1-shared-save.md section 3; tools/savelayout.py packs the same format). */
struct dir {
    u32 magic;          /* AOF_SAVE_DIR_MAGIC */
    u16 version;        /* AOF_SAVE_VERSION (layout version) */
    u16 size;           /* AOF_SAVE_DIR_SIZE */
    u32 seq;            /* +1 on every write; the newer valid copy wins (wrap-around compare) */
    u8 active;          /* active adventure file, 0..AOF_SAVE_FILES-1 */
    u8 files;           /* AOF_SAVE_FILES */
    u16 reserved0;      /* 0 */
    u8 live[2];         /* per file: bit (1 << engine) = that engine's live copy is valid */
    u8 reserved1[10];   /* 0 */
    u32 sum;            /* sum of words 0..6, XOR AOF_SAVE_DIR_SUM_SALT */
};
_Static_assert(sizeof(struct dir) == AOF_SAVE_DIR_SIZE, "directory record size");
_Static_assert(AOF_SAVE_FILES == 2, "the record holds two files");

#define DIR_PRIMARY_OK 1u
#define DIR_BACKUP_OK 2u
#define DIR_SAME 4u         /* both valid and byte-identical */
#define DIR_FROM_BACKUP 8u  /* the chosen record is the backup */

static u32 dir_sum(const struct dir *d)
{
    const u32 *w = (const u32 *)d;
    u32 s = 0, i;
    for (i = 0; i < 7; i++)
        s += w[i];
    return s ^ AOF_SAVE_DIR_SUM_SALT;
}

static u32 dir_ok(const struct dir *d)
{
    return d->magic == AOF_SAVE_DIR_MAGIC && d->version == AOF_SAVE_VERSION && d->size == AOF_SAVE_DIR_SIZE
           && d->files == AOF_SAVE_FILES && d->active < AOF_SAVE_FILES && d->sum == dir_sum(d);
}

static void dir_empty(struct dir *d, u32 seq)
{
    u8 *b = (u8 *)d;
    u32 i;
    for (i = 0; i < sizeof(*d); i++)
        b[i] = 0;
    d->magic = AOF_SAVE_DIR_MAGIC;
    d->version = AOF_SAVE_VERSION;
    d->size = AOF_SAVE_DIR_SIZE;
    d->files = AOF_SAVE_FILES;
    d->seq = seq;
}

/* Read both copies; *d = the one to use (an empty record with seq 0 when neither is valid). Returns DIR_* bits. */
static u32 dir_get(struct dir *d)
{
    struct dir p, b;
    u32 st = 0, i;
    chip_read(AOF_SAVE_DIR_PRIMARY, (u8 *)&p, sizeof(p));
    chip_read(AOF_SAVE_DIR_BACKUP, (u8 *)&b, sizeof(b));
    if (dir_ok(&p))
        st |= DIR_PRIMARY_OK;
    if (dir_ok(&b))
        st |= DIR_BACKUP_OK;
    if (st == (DIR_PRIMARY_OK | DIR_BACKUP_OK)) {
        const u8 *x = (const u8 *)&p, *y = (const u8 *)&b;
        st |= DIR_SAME;
        for (i = 0; i < sizeof(p); i++)
            if (x[i] != y[i])
                st &= ~DIR_SAME;
        if ((u32)(b.seq - p.seq) - 1u < 0x7FFFFFFFu)   /* backup strictly newer */
            st |= DIR_FROM_BACKUP;
    } else if (st == DIR_BACKUP_OK) {
        st |= DIR_FROM_BACKUP;
    }
    if (st & DIR_FROM_BACKUP)
        *d = b;
    else if (st & DIR_PRIMARY_OK)
        *d = p;
    else
        dir_empty(d, 0);
    return st;
}

/* Write *d as the next record to both copies: the copy not in use first, then the other, so a write torn at any
 * point leaves at least one valid copy (the old one or the new one). */
static void dir_put(struct dir *d, u32 st)
{
    d->seq += 1;
    d->reserved0 = 0;
    for (u32 i = 0; i < sizeof(d->reserved1); i++)
        d->reserved1[i] = 0;
    d->sum = dir_sum(d);
    u32 first = (st & DIR_FROM_BACKUP) ? AOF_SAVE_DIR_PRIMARY : AOF_SAVE_DIR_BACKUP;
    u32 second = (st & DIR_FROM_BACKUP) ? AOF_SAVE_DIR_BACKUP : AOF_SAVE_DIR_PRIMARY;
    if (!(st & (DIR_PRIMARY_OK | DIR_BACKUP_OK))) {
        first = AOF_SAVE_DIR_PRIMARY;
        second = AOF_SAVE_DIR_BACKUP;
    }
    ksram_kernel_copy((const u8 *)d, (volatile u8 *)(AOF_SAVE_CHIP + first), sizeof(*d));
    ksram_kernel_copy((const u8 *)d, (volatile u8 *)(AOF_SAVE_CHIP + second), sizeof(*d));
}

static u32 healthy(u32 st)
{
    return (st & DIR_SAME) != 0;
}

/* ------------------------------------------------------------------ 3. API (kernel.h) */

unsigned kernel_save_active_file(void)
{
    struct dir d;
    dir_get(&d);
    return d.active;
}

unsigned kernel_save_set_active_file(unsigned file)
{
    struct dir d;
    u32 st;
    if (file >= AOF_SAVE_FILES)
        return 0;
    st = dir_get(&d);
    if (d.active != file || !healthy(st)) {
        d.active = (u8)file;
        dir_put(&d, st);
    }
    return 1;
}

unsigned kernel_save_live_valid(unsigned engine)
{
    struct dir d;
    if (engine > KERNEL_ENGINE_ARIA)
        return 0;
    dir_get(&d);
    return (d.live[d.active] >> engine) & 1u;
}

static void set_live(unsigned engine, u32 on)
{
    struct dir d;
    u32 st, v;
    if (engine > KERNEL_ENGINE_ARIA)
        return;
    st = dir_get(&d);
    v = on ? (d.live[d.active] | (1u << engine)) : (d.live[d.active] & ~(1u << engine));
    if (v != d.live[d.active] || !healthy(st)) {
        d.live[d.active] = (u8)v;
        dir_put(&d, st);
    }
}

void kernel_save_mark_live(unsigned engine)
{
    set_live(engine, 1);
}

void kernel_save_clear_live(unsigned engine)
{
    set_live(engine, 0);
}

unsigned kernel_save_invalidate_file(unsigned file)
{
    struct dir d;
    u32 st;
    if (file >= AOF_SAVE_FILES)
        return 0;
    st = dir_get(&d);
    if (d.live[file] || !healthy(st)) {
        d.live[file] = 0;
        dir_put(&d, st);
    }
    return 1;
}

unsigned kernel_save_dir_state(void)
{
    struct dir d;
    return dir_get(&d) & (DIR_PRIMARY_OK | DIR_BACKUP_OK | DIR_SAME);
}

/* D3, the cold-boot rule. Called by kernel_boot (boot.s) at power-on and after a BIOS soft reset, never on a
 * hand-over (kernel_handover enters the engine's crt0 directly). A new adventure: active file 0, every live copy
 * invalid. A blank, foreign or corrupt directory becomes a valid empty one; a damaged copy is repaired. Writes only
 * when something changes, so a cold boot over a healthy, empty directory touches nothing. */
void ksave_cold_boot(void)
{
    struct dir d;
    u32 st = dir_get(&d);
    if (healthy(st) && d.active == 0 && d.live[0] == 0 && d.live[1] == 0)
        return;
    d.active = 0;
    d.live[0] = d.live[1] = 0;
    dir_put(&d, st);
}
