/*
 * slot_watch (spike, samus-slot0): a headless libmgba driver that records, per load/store instruction (PC), every
 * access to Aria's player entity (slot 0, 0x020004E4, 0x84 bytes) and to the hero-select byte 0x02013266.
 * Same mechanism as tools/sram_trace.c (wraps the ARMCore memory function table); our own code, GPL-3.0-or-later.
 *
 * Aggregation key: (pc, offset, kind r/w, width, phase). offset 0x00-0x83 = slot 0 field, 0x100 = hero byte.
 * Protocol (stdin, one JSON line per reply):
 *   run N | keys K | press K HOLD REL | read ADDR BITS | write ADDR BITS V | until MAXF ADDR BITS OP V
 *   phase N        tag subsequent accesses with phase number N (0 = not recorded)
 *   dump PATH      CSV of the aggregate: phase,pc,lr,kind,width,offset,count,first,last
 *   shot PATH      BMP of the current frame
 *   quit
 */
#include <mgba/flags.h>
#include <mgba/core/core.h>
#include <mgba/core/log.h>
#include <mgba/gba/core.h>
#include <mgba/internal/arm/arm.h>
#include <mgba/internal/gba/gba.h>
#include <mgba-util/vfs.h>

#include <fcntl.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define SLOT0 0x020004E4u
#define SLOTLEN 0x84u
#define HERO 0x02013266u
#define NAGG (1u << 16)

struct Agg {
	uint32_t pc, lr, off, count, first, last;
	uint8_t kind, width, phase, used, ctx;
	uint32_t chain[6]; /* first odd ROM words on the stack at the first hit: a heuristic call chain */
};
/* Context of an access, from the stack: the entity loop (vanilla 0x08000B8E..) calls each entity's update through
 * the bx-r1 helper with return address 0x08000B9B and r4 = the entity, then a per-entity post step (0x080426B0) with
 * return 0x08000BA1. ctx 1 = inside slot 0's update, 2 = another entity's update, 3 = slot 0's post step,
 * 4 = another entity's post step, 0 = outside the entity loop (camera, rooms, HUD, menus, collision passes). */
static uint32_t RET_UPD = 0x08000B9B, RET_POST = 0x08000BA1, RET_LATE = 0x08000BFD, ENT = 0x020004E4;
/* ctx 5 / 6: slot 0's / another entity's second routine (+4), called by the ordered pass at 0x08000BE0 (return 0x08000BFD) */
static uint8_t ctxOf(void);
static struct Agg agg[NAGG];
static uint32_t nAgg, nOverflow;
static struct mCore* core;
static struct ARMCore* cpu;
static struct ARMMemory orig;
static uint32_t frame, heldKeys, phase;
static int tracing = 1;
static color_t* video;
static unsigned vw, vh;

static uint32_t instrPc(void) {
	return (uint32_t) cpu->gprs[ARM_PC] - (cpu->executionMode == MODE_THUMB ? 4u : 8u);
}

static void note(uint32_t a, int kind, int width) {
	if (!tracing || !phase) return;
	uint32_t off;
	if (a >= SLOT0 && a < SLOT0 + SLOTLEN) off = a - SLOT0;
	else if (a == HERO) off = 0x100;
	else if (a >= 0x03001A50u && a < 0x03001A58u) off = 0x200 + (a - 0x03001A50u); /* the player hurtbox rect read by the hit test 0x080417A0 */
	else return;
	uint32_t pc = instrPc();
	uint8_t ctx = ctxOf();
	uint32_t h = ((pc * 2654435761u) ^ (off * 40503u) ^ (kind << 7) ^ (width << 9) ^ (phase << 13) ^ (ctx << 20)) & (NAGG - 1);
	for (uint32_t i = 0; i < NAGG; ++i, h = (h + 1) & (NAGG - 1)) {
		struct Agg* g = &agg[h];
		if (g->used) {
			if (g->pc != pc || g->off != off || g->kind != kind || g->width != width || g->phase != phase || g->ctx != ctx) continue;
			++g->count;
			g->last = frame;
			return;
		}
		g->used = 1, g->pc = pc, g->off = off, g->kind = (uint8_t) kind, g->width = (uint8_t) width;
		g->phase = (uint8_t) phase, g->ctx = ctx, g->count = 1, g->first = g->last = frame;
		g->lr = (uint32_t) cpu->gprs[ARM_LR];
		{
			int t = tracing, n = 0;
			tracing = 0;
			uint32_t sp = (uint32_t) cpu->gprs[ARM_SP];
			for (int i = 0; i < 128 && n < 6; ++i) {
				uint32_t w = core->rawRead32(core, sp + 4u * i, -1);
				if ((w >> 24) == 0x08 && (w & 1)) g->chain[n++] = w;
			}
			tracing = t;
		}
		++nAgg;
		return;
	}
	++nOverflow;
}

static uint8_t ctxOf(void) {
	uint32_t sp = (uint32_t) cpu->gprs[ARM_SP];
	int t = tracing;
	tracing = 0;
	uint8_t r = 0;
	/* the r4 of the loop is in a register while the update itself has not saved it yet: check r4 too */
	for (int i = 0; i < 400; ++i) {
		uint32_t w = core->rawRead32(core, sp + 4u * i, -1);
		if (w == RET_UPD || w == RET_POST || w == RET_LATE) {
			int mine = 0;
			for (int k = 1; k <= 8 && k <= i; ++k) if (core->rawRead32(core, sp + 4u * (i - k), -1) == ENT) mine = 1;
			if (i == 0 || !mine) mine = mine || (uint32_t) cpu->gprs[4] == ENT;
			r = w == RET_UPD ? (mine ? 1 : 2) : w == RET_POST ? (mine ? 3 : 4) : (mine ? 5 : 6);
			break;
		}
	}
	tracing = t;
	return r;
}

static uint32_t hL8(struct ARMCore* c, uint32_t a, int* cc) { note(a, 'r', 8); return orig.load8(c, a, cc); }
static uint32_t hL16(struct ARMCore* c, uint32_t a, int* cc) { note(a, 'r', 16); return orig.load16(c, a, cc); }
static uint32_t hL32(struct ARMCore* c, uint32_t a, int* cc) { note(a, 'r', 32); return orig.load32(c, a, cc); }
static void hS8(struct ARMCore* c, uint32_t a, int8_t v, int* cc) { note(a, 'w', 8); orig.store8(c, a, v, cc); }
static void hS16(struct ARMCore* c, uint32_t a, int16_t v, int* cc) { note(a, 'w', 16); orig.store16(c, a, v, cc); }
static void hS32(struct ARMCore* c, uint32_t a, int32_t v, int* cc) { note(a, 'w', 32); orig.store32(c, a, v, cc); }

static void multi(uint32_t base, int mask, enum LSMDirection dir, int kind) {
	int n = __builtin_popcount((unsigned) mask);
	uint32_t a = base & ~3u;
	if (dir & LSM_D) a -= 4u * (uint32_t) n;
	if (dir & LSM_B) a += (dir & LSM_D) ? 0 : 4;
	else if (dir & LSM_D) a += 4;
	for (int i = 0; i < n; ++i) note(a + 4u * (uint32_t) i, kind, 99);
}
static uint32_t hLM(struct ARMCore* c, uint32_t b, int m, enum LSMDirection d, int* cc) {
	multi(b, m, d, 'r');
	return orig.loadMultiple(c, b, m, d, cc);
}
static uint32_t hSM(struct ARMCore* c, uint32_t b, int m, enum LSMDirection d, int* cc) {
	multi(b, m, d, 'w');
	return orig.storeMultiple(c, b, m, d, cc);
}

static void install(void) {
	orig = cpu->memory;
	cpu->memory.load8 = hL8, cpu->memory.load16 = hL16, cpu->memory.load32 = hL32;
	cpu->memory.store8 = hS8, cpu->memory.store16 = hS16, cpu->memory.store32 = hS32;
	cpu->memory.loadMultiple = hLM, cpu->memory.storeMultiple = hSM;
}

static void runFrames(uint32_t n) {
	for (uint32_t i = 0; i < n; ++i) {
		core->setKeys(core, heldKeys);
		core->runFrame(core);
		++frame;
	}
}

static int parseKeys(const char* s, uint32_t* out) {
	static const char* names[] = { "A", "B", "SELECT", "START", "RIGHT", "LEFT", "UP", "DOWN", "R", "L" };
	uint32_t k = 0;
	if (!strcmp(s, "none")) { *out = 0; return 1; }
	char buf[128];
	snprintf(buf, sizeof(buf), "%s", s);
	for (char* t = strtok(buf, "+"); t; t = strtok(NULL, "+")) {
		int f = 0;
		for (int i = 0; i < 10; ++i) if (!strcmp(t, names[i])) k |= 1u << i, f = 1;
		if (!f) return 0;
	}
	*out = k;
	return 1;
}

static uint32_t rd(uint32_t a, int bits) {
	int t = tracing;
	tracing = 0;
	uint32_t v = bits == 8 ? core->busRead8(core, a) : bits == 16 ? core->busRead16(core, a) : core->busRead32(core, a);
	tracing = t;
	return v;
}
static void wr(uint32_t a, int bits, uint32_t v) {
	int t = tracing;
	tracing = 0;
	if (bits == 8) core->busWrite8(core, a, (uint8_t) v);
	else if (bits == 16) core->busWrite16(core, a, (uint16_t) v);
	else core->busWrite32(core, a, v);
	tracing = t;
}
static int cond(uint32_t v, const char* op, uint32_t r) {
	if (!strcmp(op, "==")) return v == r;
	if (!strcmp(op, "!=")) return v != r;
	if (!strcmp(op, "<")) return v < r;
	if (!strcmp(op, ">")) return v > r;
	if (!strcmp(op, "&")) return (v & r) != 0;
	return 0;
}
static void reply(const char* fmt, ...) {
	va_list ap;
	va_start(ap, fmt);
	printf("{\"frame\":%u", frame);
	if (fmt && *fmt) { printf(","); vprintf(fmt, ap); }
	printf("}\n");
	fflush(stdout);
	va_end(ap);
}
static void shot(const char* path) {
	FILE* f = fopen(path, "wb");
	if (!f) return;
	uint32_t rowBytes = (vw * 3 + 3) & ~3u, size = 54 + rowBytes * vh;
	uint8_t h[54] = { 'B', 'M' };
	h[2] = size, h[3] = size >> 8, h[4] = size >> 16, h[5] = size >> 24;
	h[10] = 54, h[14] = 40, h[18] = vw, h[19] = vw >> 8, h[22] = vh, h[23] = vh >> 8, h[26] = 1, h[28] = 24;
	fwrite(h, 1, 54, f);
	uint8_t* row = calloc(rowBytes, 1);
	for (int y = (int) vh - 1; y >= 0; --y) {
		for (unsigned x = 0; x < vw; ++x) {
			color_t c = video[y * 256 + x];
			row[x * 3] = (c >> 16) & 0xFF, row[x * 3 + 1] = (c >> 8) & 0xFF, row[x * 3 + 2] = c & 0xFF;
		}
		fwrite(row, 1, rowBytes, f);
	}
	free(row);
	fclose(f);
}
static void dump(const char* path) {
	FILE* f = fopen(path, "w");
	if (!f) return;
	fprintf(f, "phase,ctx,pc,lr,kind,width,offset,count,first,last,chain\n");
	for (uint32_t i = 0; i < NAGG; ++i) {
		struct Agg* g = &agg[i];
		if (!g->used) continue;
		fprintf(f, "%u,%u,0x%08X,0x%08X,%c,%u,0x%03X,%u,%u,%u,", g->phase, g->ctx, g->pc, g->lr, g->kind, g->width, g->off,
		        g->count, g->first, g->last);
		for (int k = 0; k < 6 && g->chain[k]; ++k) fprintf(f, "%s0x%08X", k ? "|" : "", g->chain[k]);
		fprintf(f, "\n");
	}
	fclose(f);
}
static void quietLog(struct mLogger* l, int cat, enum mLogLevel lvl, const char* fmt, va_list ap) {
	(void) l, (void) cat, (void) lvl, (void) fmt, (void) ap;
}

int main(int argc, char** argv) {
	if (argc < 2) return 1;
	alarm(argc > 2 ? (unsigned) atoi(argv[2]) : 60);
	if (argc > 3) { /* Aria's code delta in a combined image (layout.json); the return addresses move with it */
		uint32_t d = (uint32_t) strtoul(argv[3], NULL, 0);
		RET_UPD += d, RET_POST += d, RET_LATE += d;
	}
	static struct mLogger logger = { .log = quietLog };
	mLogSetDefaultLogger(&logger);
	core = GBACoreCreate();
	core->init(core);
	mCoreInitConfig(core, NULL);
	core->desiredVideoDimensions(core, &vw, &vh);
	video = calloc(256 * 256, sizeof(color_t));
	core->setVideoBuffer(core, video, 256);
	struct VFile* vf = VFileOpen(argv[1], O_RDONLY);
	if (!vf || !core->loadROM(core, vf)) { fprintf(stderr, "cannot load ROM\n"); return 1; }
	cpu = core->cpu;
	core->reset(core);
	install();
	printf("{\"ready\":1}\n");
	fflush(stdout);
	char line[1024], raw[1024];
	while (fgets(line, sizeof(line), stdin)) {
		line[strcspn(line, "\r\n")] = 0;
		memcpy(raw, line, sizeof(raw));
		char* av[16];
		int ac = 0;
		for (char* t = strtok(line, " \t"); t && ac < 16; t = strtok(NULL, " \t")) av[ac++] = t;
		if (!ac) continue;
		const char* c = av[0];
		if (!strcmp(c, "quit")) { reply("\"bye\":1"); break; }
		else if (!strcmp(c, "reset")) { core->setKeys(core, heldKeys); core->reset(core); reply(""); }
		else if (!strcmp(c, "status")) reply("\"aggs\":%u,\"overflow\":%u", nAgg, nOverflow);
		else if (!strcmp(c, "run") && ac >= 2) { runFrames((uint32_t) strtoul(av[1], NULL, 0)); reply(""); }
		else if (!strcmp(c, "keys") && ac >= 2) { parseKeys(av[1], &heldKeys); reply(""); }
		else if (!strcmp(c, "press") && ac >= 4) {
			uint32_t k = 0;
			parseKeys(av[1], &k);
			heldKeys = k;
			runFrames((uint32_t) strtoul(av[2], NULL, 0));
			heldKeys = 0;
			runFrames((uint32_t) strtoul(av[3], NULL, 0));
			reply("");
		} else if (!strcmp(c, "read") && ac >= 3) reply("\"value\":%u", rd((uint32_t) strtoul(av[1], NULL, 0), atoi(av[2])));
		else if (!strcmp(c, "write") && ac >= 4) { wr((uint32_t) strtoul(av[1], NULL, 0), atoi(av[2]), (uint32_t) strtoul(av[3], NULL, 0)); reply(""); }
		else if (!strcmp(c, "until") && ac >= 6) {
			uint32_t maxf = (uint32_t) strtoul(av[1], NULL, 0), a = (uint32_t) strtoul(av[2], NULL, 0);
			int bits = atoi(av[3]);
			uint32_t r = (uint32_t) strtoul(av[5], NULL, 0);
			int met = cond(rd(a, bits), av[4], r);
			for (uint32_t i = 0; i < maxf && !met; ++i) { runFrames(1); met = cond(rd(a, bits), av[4], r); }
			reply("\"met\":%s", met ? "true" : "false");
		} else if (!strcmp(c, "phase") && ac >= 2) { phase = (uint32_t) atoi(av[1]); reply(""); }
		else if (!strcmp(c, "dump") && ac >= 2) { dump(raw + 5); reply(""); }
		else if (!strcmp(c, "shot") && ac >= 2) { shot(raw + 5); reply(""); }
		else reply("\"error\":\"bad command\"");
	}
	return 0;
}
