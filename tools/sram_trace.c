/*
 * sram_trace: a minimal headless GBA driver (libmgba) whose purpose is an exact save-chip access trace.
 *
 * Promoted from the SRAM spike (tools/spikes/sram/sram_tracer.c) into the test suite; driven by tools/sram_trace.py,
 * which builds it, takes the machine-wide emulator lock and enforces the 60 s limit. Our own code
 * (GPL-3.0-or-later). It links libmgba (MPL-2.0) from the prebuilt SDK beside the configured GBA_RUNNER; nothing is
 * copied from the runner, only the public libmgba API is used. mGBA's built-in HLE BIOS is used.
 *
 * How the trace works: every CPU and DMA store goes through the ARMCore's memory function table
 * (cpu->memory.store8/16/32/storeMultiple). The tracer wraps those pointers and records every store whose address
 * lies in the cartridge SRAM window 0x0E000000-0x0FFFFFFF (frame, pc, lr, width, address, value, old byte), then
 * calls the original. This is the mechanism mGBA's own debugger uses for watchpoints, so nothing is sampled: a write
 * of the value already stored is still recorded. Loads are aggregated per load instruction.
 *
 * Protocol: one command per line on stdin, one JSON line per command on stdout.
 *   status                         {"frame":N}
 *   run N                          run N frames
 *   keys K                         hold keys K (A,B,SELECT,START,RIGHT,LEFT,UP,DOWN,R,L joined by '+'; none)
 *   press K HOLD RELEASE           hold K for HOLD frames, then nothing for RELEASE frames
 *   read ADDR BITS                 {"value":V}
 *   mem ADDR LEN PATH              write LEN bytes of the bus from ADDR to PATH (byte reads, not traced)
 *   write ADDR BITS VALUE          bus write (not traced)
 *   until MAXF ADDR BITS OP VALUE  run until [ADDR] OP VALUE (== != < <= > >= & !&), at most MAXF frames
 *   sram pattern SEED              fill all 32 KiB with the position-dependent pattern (tools/sram_trace.py)
 *   sram fill VALUE START LEN      fill bytes
 *   sram load PATH | save PATH     replace / write the 32 KiB SRAM image (not traced)
 *   reset                          power cycle; SRAM is kept, keys held stay held
 *   trace clear | save PATH | summary | reads   (reads: SRAM loads aggregated per load instruction)
 *   policy off | fusion | aria BASE  emulate the spike's proposed patches (research only; the checks never use it)
 *   policystats                    stores dropped / moved by the policy since it was set
 *   shot PATH                      the current frame as a 24-bit BMP
 *   prof N PATH                    N frames stepped; cycles per 16-byte block of code addresses to PATH
 *   access LO HI GATE VALUE | dump PATH   bytes of LO..HI-1 read and written while [GATE] == VALUE, and by whom
 *   quit
 * A hard wall-clock limit (default 60 s, --timeout) ends the process, so it can never keep the laptop busy.
 */
#include <mgba/flags.h>
#include <mgba/core/core.h>
#include <mgba/core/log.h>
#include <mgba/gba/core.h>
#include <mgba/internal/arm/arm.h>
#include <mgba/internal/gba/gba.h>
#include <mgba/internal/gba/savedata.h>
#include <mgba-util/vfs.h>

#include <fcntl.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define SRAM_SIZE 0x8000u
#define MAX_EVENTS 1000000u
#define CHAIN 4

struct Event {
	uint32_t frame, pc, lr, addr;
	uint32_t chain[CHAIN]; /* the first odd ROM words found on the stack: a heuristic call chain */
	uint8_t width, value, old, thumb;
};

/* prof: one block of the profile (the cycles at a 16-byte block of code addresses), sorted busiest first. */
struct profrow { uint32_t addr, cyc; };
static int profrow_cmp(const void* a, const void* b) {
	uint32_t x = ((const struct profrow*) a)->cyc, y = ((const struct profrow*) b)->cyc;
	return x < y ? 1 : x > y ? -1 : 0;
}

static struct mCore* core;
static struct GBA* gba;
static struct ARMCore* cpu;
static struct ARMMemory orig;
static struct Event* events;
static uint32_t nEvents, nDropped, frame;
static int tracing = 1;
static uint32_t heldKeys;
static color_t* video;
static unsigned vw, vh;

static uint8_t* sram(void) {
	return gba->memory.savedata.data;
}

static uint32_t instrPc(void) {
	/* the core's PC runs two instructions ahead of the instruction being executed */
	return (uint32_t) cpu->gprs[ARM_PC] - (cpu->executionMode == MODE_THUMB ? 4u : 8u);
}

/* Optional emulation of the proposed SRAM patches (docs/design/m1-sram-findings.md section 5), applied to byte
 * accesses inside the emulator only. It lets a round trip between the two engines run against the proposed layout
 * before any ROM patch exists; it is evidence for the layout, not for the patches' code.
 *   policy off
 *   policy fusion          firewall F1: stores outside Fusion's owned ranges are dropped
 *   policy aria BASE       A1-A4: Aria offsets in [0,0x1200) and [0x1AF8,0x1B00) move to BASE+offset; stores to
 *                          any other offset are dropped and loads of it return 0 (so the vanilla wipe's verify
 *                          passes, as the replacement SramInitialize would) */
enum Policy { POLICY_OFF, POLICY_FUSION, POLICY_ARIA };
static enum Policy policy;
static uint32_t ariaBase;
static uint32_t nPolicyDropped, nPolicyMoved;

static const uint32_t FUSION_OWNED[][2] = {
	{ 0x0000, 0x0100 }, { 0x0200, 0x4A00 }, { 0x7000, 0x70C0 }, { 0x7100, 0x7180 }, { 0x7FE0, 0x7FF0 },
};

static int fusionOwned(uint32_t o) {
	for (size_t i = 0; i < sizeof(FUSION_OWNED) / sizeof(FUSION_OWNED[0]); ++i) {
		if (o >= FUSION_OWNED[i][0] && o < FUSION_OWNED[i][1]) return 1;
	}
	return 0;
}

static int ariaOwned(uint32_t o) {
	return o < 0x1200 || (o >= 0x1AF8 && o < 0x1B00);
}

/* Returns the bus address to use, or 0 when the access is dropped. */
static uint32_t policyMap(uint32_t addr) {
	if ((addr >> 24) < 0x0E || (addr >> 24) > 0x0F || policy == POLICY_OFF) return addr;
	uint32_t o = addr & 0x7FFF;
	if (addr & 0x00FF8000) return 0; /* outside the 32 KiB chip: never used by either game */
	if (policy == POLICY_FUSION) return fusionOwned(o) ? addr : 0;
	if (!ariaOwned(o)) return 0;
	return 0x0E000000u + ((ariaBase + o) & 0x7FFF);
}

/* "watch LO HI PATH" / "watch off": every store into LO..HI-1 (any region) is written to PATH as a line
 * "frame pc lr addr width value vcount" while the watch is on, up to WATCH_MAX lines; for finding which code writes a
 * variable, and (vcount, the scanline of the store; 2026-11-27) when: a store a game's main loop makes once a pass
 * times its frame's work (tools/spikes/f-castle-speed, docs/design/m5-samus-speed.md 11). Off by default: nothing
 * changes without it. */
#define WATCH_MAX 20000u
static uint32_t watchLo, watchHi, watchN;
static FILE* watchOut;
static void watchStore(uint32_t addr, uint32_t width, uint32_t value) {
	if (watchOut && addr >= watchLo && addr < watchHi && watchN < WATCH_MAX) {
		fprintf(watchOut, "%u 0x%08X 0x%08X 0x%08X %u 0x%X %u\n", frame, instrPc(), (uint32_t) cpu->gprs[ARM_LR], addr,
		        width, value, (unsigned) gba->video.vcount);
		++watchN;
	}
}

/* "access LO HI GATE VALUE" / "access dump PATH": which bytes of LO..HI-1 (at most 64 KiB) are read and which written,
 * by whom, while the 32-bit word at GATE holds VALUE (GATE 0: always); a byte's read and write masks are or-ed with
 * 0x01 for code in 0x08000000-0x087FFFFF, 0x02 in 0x08800000-0x08FFFFFF, 0x04 in 0x09000000-0x09FFFFFF, 0x08 in IWRAM,
 * 0x10 anywhere else, 0x20 a DMA transfer. The dump writes "ADDR READMASK WRITEMASK" for every byte touched and ends
 * the recording. For finding which of one engine's variables code run inside another engine touches (the Samus unit's
 * swap windows, docs/design/m5-samus-speed.md 11). Off by default: nothing changes without it. */
#define ACCESS_MAX 0x10000u
static uint32_t accLo, accHi, accGate, accValue;
static int accOn, accGateOn;   /* accGateOn: [GATE] == VALUE, kept by the store hook (a 32-bit store to GATE) */
static uint8_t accR[ACCESS_MAX], accW[ACCESS_MAX];
static uint8_t accWho(void) {
	if (gba->performingDMA) return 0x20;
	uint32_t pc = instrPc();
	if (pc >= 0x08000000u && pc < 0x08800000u) return 0x01;
	if (pc >= 0x08800000u && pc < 0x09000000u) return 0x02;
	if (pc >= 0x09000000u && pc < 0x0A000000u) return 0x04;
	if ((pc >> 24) == 0x03) return 0x08;
	return 0x10;
}
static void accMark(uint8_t* map, uint32_t a, uint32_t n) {
	if (!accOn || a + n <= accLo || a >= accHi) return;
	if (accGate && !accGateOn) return;
	uint8_t who = accWho();
	for (uint32_t k = 0; k < n; ++k)
		if (a + k >= accLo && a + k < accHi) map[a + k - accLo] |= who;
}
static void accMulti(uint8_t* map, uint32_t base, int mask, enum LSMDirection dir) {
	uint32_t n = 0;
	for (int i = 0; i < 16; ++i) n += (mask >> i) & 1;
	uint32_t a = base & ~3u;
	if (dir == LSM_IB) a += 4;
	else if (dir == LSM_DA) a -= 4 * (n - 1);
	else if (dir == LSM_DB) a -= 4 * n;
	accMark(map, a, 4 * n);
}

static void record(uint32_t addr, uint32_t width, uint32_t value) {
	watchStore(addr, width, value);
	if (width != 99) accMark(accW, addr, width / 8);
	if (accOn && accGate && (addr & ~3u) == accGate)
		accGateOn = width == 32 ? value == accValue : 0;   /* a narrower store to the gate word: off (none is made) */
	if (!tracing || (addr >> 24) < 0x0E || (addr >> 24) > 0x0F) {
		return;
	}
	if (nEvents >= MAX_EVENTS) {
		++nDropped;
		return;
	}
	struct Event* e = &events[nEvents++];
	e->frame = frame;
	e->pc = instrPc();
	e->lr = (uint32_t) cpu->gprs[ARM_LR];
	e->addr = addr;
	e->width = (uint8_t) width;
	e->value = (uint8_t) value;
	e->old = sram() ? sram()[addr & (SRAM_SIZE - 1)] : 0xFF;
	e->thumb = cpu->executionMode == MODE_THUMB;
	uint32_t sp = (uint32_t) cpu->gprs[ARM_SP];
	int n = 0;
	memset(e->chain, 0, sizeof(e->chain));
	for (int i = 0; i < 48 && n < CHAIN; ++i) {
		uint32_t w = core->rawRead32(core, sp + 4u * i, -1);
		if ((w >> 24) == 0x08 && (w & 1)) {
			e->chain[n++] = w;
		}
	}
}

/* SRAM reads, aggregated per load instruction (a full log would be too large: Fusion reads all 32 KiB at boot). */
#define READ_SLOTS 4096
struct ReadAgg {
	uint32_t pc, count, lo, hi, first, last;
};
static struct ReadAgg reads[READ_SLOTS];
static uint32_t nReadPcs;

static void recordRead(uint32_t addr) {
	if (!tracing || (addr >> 24) < 0x0E || (addr >> 24) > 0x0F) {
		return;
	}
	uint32_t pc = instrPc(), o = addr & (SRAM_SIZE - 1);
	uint32_t h = (pc >> 1) * 2654435761u % READ_SLOTS;
	for (uint32_t i = 0; i < READ_SLOTS; ++i, h = (h + 1) % READ_SLOTS) {
		struct ReadAgg* r = &reads[h];
		if (r->count && r->pc != pc) continue;
		if (!r->count) {
			r->pc = pc, r->lo = r->hi = o, r->first = frame;
			++nReadPcs;
		}
		++r->count;
		if (o < r->lo) r->lo = o;
		if (o > r->hi) r->hi = o;
		r->last = frame;
		return;
	}
}

static uint32_t hookLoad8(struct ARMCore* c, uint32_t a, int* cc) {
	recordRead(a);
	accMark(accR, a, 1);
	if (policy != POLICY_OFF && (a >> 24) >= 0x0E && (a >> 24) <= 0x0F) {
		uint32_t m = policyMap(a);
		if (!m) return 0;
		return orig.load8(c, m, cc);
	}
	return orig.load8(c, a, cc);
}

static uint32_t hookLoad16(struct ARMCore* c, uint32_t a, int* cc) {
	recordRead(a);
	accMark(accR, a & ~1u, 2);
	return orig.load16(c, a, cc);
}

static uint32_t hookLoad32(struct ARMCore* c, uint32_t a, int* cc) {
	recordRead(a);
	accMark(accR, a & ~3u, 4);
	return orig.load32(c, a, cc);
}

static uint32_t hookLoadMultiple(struct ARMCore* c, uint32_t base, int mask, enum LSMDirection dir, int* cc) {
	accMulti(accR, base, mask, dir);
	return orig.loadMultiple(c, base, mask, dir, cc);
}

static void readSummary(void) {
	printf("{\"frame\":%u,\"read_pcs\":[", frame);
	int first = 1;
	for (uint32_t i = 0; i < READ_SLOTS; ++i) {
		struct ReadAgg* r = &reads[i];
		if (!r->count) continue;
		printf("%s{\"pc\":\"0x%08X\",\"reads\":%u,\"lo\":\"0x%04X\",\"hi\":\"0x%04X\",\"frames\":[%u,%u]}",
		       first ? "" : ",", r->pc, r->count, r->lo, r->hi, r->first, r->last);
		first = 0;
	}
	printf("]}\n");
	fflush(stdout);
}

static void hookStore8(struct ARMCore* c, uint32_t a, int8_t v, int* cc) {
	record(a, 8, (uint8_t) v);
	if (policy != POLICY_OFF && (a >> 24) >= 0x0E && (a >> 24) <= 0x0F) {
		uint32_t m = policyMap(a);
		if (!m) {
			++nPolicyDropped;
			return;
		}
		if (m != a) ++nPolicyMoved;
		orig.store8(c, m, v, cc);
		return;
	}
	orig.store8(c, a, v, cc);
}

static void hookStore16(struct ARMCore* c, uint32_t a, int16_t v, int* cc) {
	record(a, 16, (uint16_t) v);
	orig.store16(c, a, v, cc);
}

static void hookStore32(struct ARMCore* c, uint32_t a, int32_t v, int* cc) {
	record(a, 32, (uint32_t) v);
	orig.store32(c, a, v, cc);
}

static uint32_t hookStoreMultiple(struct ARMCore* c, uint32_t base, int mask, enum LSMDirection dir, int* cc) {
	accMulti(accW, base, mask, dir);
	if ((base >> 24) == 0x0E || (base >> 24) == 0x0F) {
		record(base, 99, (uint32_t) mask); /* width 99 marks an STM; the trace keeps the base only */
	}
	return orig.storeMultiple(c, base, mask, dir, cc);
}

static void installHooks(void) {
	if (cpu->memory.store8 != hookStore8) {
		orig = cpu->memory;
		cpu->memory.store8 = hookStore8;
		cpu->memory.store16 = hookStore16;
		cpu->memory.store32 = hookStore32;
		cpu->memory.storeMultiple = hookStoreMultiple;
		cpu->memory.load8 = hookLoad8;
		cpu->memory.load16 = hookLoad16;
		cpu->memory.load32 = hookLoad32;
		cpu->memory.loadMultiple = hookLoadMultiple;
	}
}

/* "audio start PATH" / "audio stop": every output sample mGBA mixes (left, right, 16 bits each, raw at mGBA's own
 * sample rate) is appended to PATH while recording, through the core's AV stream. Nothing changes when no recording
 * is running (no stream is set). Used by spikes that compare what the two engines sound like. */
static FILE* audioOut;
static uint32_t audioSamples;
static void audioFrame(struct mAVStream* st, int16_t left, int16_t right) {
	(void) st;
	int16_t lr[2] = { left, right };
	if (audioOut) {
		fwrite(lr, sizeof(lr), 1, audioOut);
		++audioSamples;
	}
}
static struct mAVStream audioStream = { .postAudioFrame = audioFrame };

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
	if (!strcmp(s, "none") || !strcmp(s, "0x0") || !strcmp(s, "0")) {
		*out = 0;
		return 1;
	}
	char buf[128];
	snprintf(buf, sizeof(buf), "%s", s);
	for (char* t = strtok(buf, "+"); t; t = strtok(NULL, "+")) {
		int found = 0;
		for (int i = 0; i < 10; ++i) {
			if (!strcmp(t, names[i])) {
				k |= 1u << i;
				found = 1;
			}
		}
		if (!found) {
			return 0;
		}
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
	if (bits == 8) {
		core->busWrite8(core, a, (uint8_t) v);
	} else if (bits == 16) {
		core->busWrite16(core, a, (uint16_t) v);
	} else {
		core->busWrite32(core, a, v);
	}
	tracing = t;
}

static int cond(uint32_t v, const char* op, uint32_t r) {
	if (!strcmp(op, "==")) return v == r;
	if (!strcmp(op, "!=")) return v != r;
	if (!strcmp(op, "<")) return v < r;
	if (!strcmp(op, "<=")) return v <= r;
	if (!strcmp(op, ">")) return v > r;
	if (!strcmp(op, ">=")) return v >= r;
	if (!strcmp(op, "&")) return (v & r) != 0;
	if (!strcmp(op, "!&")) return (v & r) == 0;
	return 0;
}

/* Must match pattern() in tools/sram_trace.py. Never 0xFF and never 0x00, so neither an erase to 0xFF nor
 * a zero fill can leave a byte looking untouched. */
static uint8_t patternByte(uint32_t seed, uint32_t o) {
	uint32_t x = (o * 2654435761u) ^ (seed * 0x9E3779B9u) ^ (o >> 7);
	x ^= x >> 15;
	uint8_t b = (uint8_t) (x % 253u) + 1u; /* 1..253 */
	return b;
}

static void reply(const char* fmt, ...) {
	va_list ap;
	va_start(ap, fmt);
	printf("{\"frame\":%u", frame);
	if (fmt && *fmt) {
		printf(",");
		vprintf(fmt, ap);
	}
	printf("}\n");
	fflush(stdout);
	va_end(ap);
}

static void writeBmp(const char* path) {
	FILE* f = fopen(path, "wb");
	if (!f) {
		return;
	}
	uint32_t rowBytes = (vw * 3 + 3) & ~3u, size = 54 + rowBytes * vh;
	uint8_t h[54] = { 'B', 'M' };
	h[2] = size, h[3] = size >> 8, h[4] = size >> 16, h[5] = size >> 24;
	h[10] = 54, h[14] = 40;
	h[18] = vw, h[19] = vw >> 8, h[22] = vh, h[23] = vh >> 8;
	h[26] = 1, h[28] = 24;
	fwrite(h, 1, 54, f);
	uint8_t* row = calloc(rowBytes, 1);
	for (int y = (int) vh - 1; y >= 0; --y) {
		for (unsigned x = 0; x < vw; ++x) {
			color_t c = video[y * 256 + x];
			row[x * 3 + 0] = (c >> 16) & 0xFF;
			row[x * 3 + 1] = (c >> 8) & 0xFF;
			row[x * 3 + 2] = c & 0xFF;
		}
		fwrite(row, 1, rowBytes, f);
	}
	free(row);
	fclose(f);
}

/* Per-PC summary: write count and the coalesced address ranges each store instruction touched. */
static int cmpEv(const void* a, const void* b) {
	const struct Event* x = a;
	const struct Event* y = b;
	if (x->pc != y->pc) return x->pc < y->pc ? -1 : 1;
	if (x->addr != y->addr) return x->addr < y->addr ? -1 : 1;
	return 0;
}

static void summary(void) {
	struct Event* s = malloc(sizeof(*s) * (nEvents ? nEvents : 1));
	memcpy(s, events, sizeof(*s) * nEvents);
	qsort(s, nEvents, sizeof(*s), cmpEv);
	printf("{\"frame\":%u,\"events\":%u,\"dropped\":%u,\"pcs\":[", frame, nEvents, nDropped);
	uint32_t i = 0;
	int firstPc = 1;
	while (i < nEvents) {
		uint32_t pc = s[i].pc, j = i;
		while (j < nEvents && s[j].pc == pc) ++j;
		uint32_t fmin = 0xFFFFFFFF, fmax = 0;
		for (uint32_t k = i; k < j; ++k) {
			if (s[k].frame < fmin) fmin = s[k].frame;
			if (s[k].frame > fmax) fmax = s[k].frame;
		}
		printf("%s{\"pc\":\"0x%08X\",\"width\":%u,\"writes\":%u,\"frames\":[%u,%u],\"ranges\":[", firstPc ? "" : ",",
		       pc, s[i].width, j - i, fmin, fmax);
		firstPc = 0;
		uint32_t lo = s[i].addr & (SRAM_SIZE - 1), hi = lo;
		int firstR = 1;
		for (uint32_t k = i + 1; k <= j; ++k) {
			uint32_t a = k < j ? (s[k].addr & (SRAM_SIZE - 1)) : 0xFFFFFFFF;
			if (k < j && (a == hi || a == hi + 1)) {
				hi = a;
				continue;
			}
			printf("%s[\"0x%04X\",\"0x%04X\"]", firstR ? "" : ",", lo, hi);
			firstR = 0;
			lo = hi = a;
		}
		printf("]}");
		i = j;
	}
	printf("]}\n");
	fflush(stdout);
	free(s);
}

static void saveTrace(const char* path) {
	FILE* f = fopen(path, "w");
	if (!f) {
		return;
	}
	fprintf(f, "frame,pc,lr,thumb,width,offset,value,old,chain\n");
	for (uint32_t i = 0; i < nEvents; ++i) {
		struct Event* e = &events[i];
		fprintf(f, "%u,0x%08X,0x%08X,%u,%u,0x%04X,0x%02X,0x%02X,", e->frame, e->pc, e->lr, e->thumb, e->width,
		        e->addr & (SRAM_SIZE - 1), e->value, e->old);
		for (int k = 0; k < CHAIN && e->chain[k]; ++k) fprintf(f, "%s0x%08X", k ? "|" : "", e->chain[k]);
		fprintf(f, "\n");
	}
	fclose(f);
}

/* The text after the first n whitespace-separated tokens (paths may contain spaces). */
static const char* rest(const char* raw, int n) {
	const char* p = raw;
	for (int i = 0; i < n; ++i) {
		while (*p == ' ' || *p == '\t') ++p;
		while (*p && *p != ' ' && *p != '\t') ++p;
	}
	while (*p == ' ' || *p == '\t') ++p;
	return p;
}

static void quietLog(struct mLogger* l, int cat, enum mLogLevel lvl, const char* fmt, va_list ap) {
	(void) l, (void) cat, (void) lvl, (void) fmt, (void) ap;
}

int main(int argc, char** argv) {
	const char* romPath = NULL;
	unsigned timeout = 60;
	for (int i = 1; i < argc; ++i) {
		if (!strcmp(argv[i], "--rom") && i + 1 < argc) {
			romPath = argv[++i];
		} else if (!strcmp(argv[i], "--timeout") && i + 1 < argc) {
			timeout = (unsigned) strtoul(argv[++i], NULL, 0);
		}
	}
	if (!romPath) {
		fprintf(stderr, "usage: sram_tracer --rom ROM [--timeout S] < commands\n");
		return 1;
	}
	alarm(timeout); /* SIGALRM's default action ends the process */
	static struct mLogger logger = { .log = quietLog };
	mLogSetDefaultLogger(&logger);
	events = malloc(sizeof(struct Event) * MAX_EVENTS);
	core = GBACoreCreate();
	if (!core || !core->init(core)) {
		fprintf(stderr, "cannot create core\n");
		return 1;
	}
	mCoreInitConfig(core, NULL);
	core->desiredVideoDimensions(core, &vw, &vh);
	video = calloc(256 * 256, sizeof(color_t));
	core->setVideoBuffer(core, video, 256);
	struct VFile* vf = VFileOpen(romPath, O_RDONLY);
	if (!vf || !core->loadROM(core, vf)) {
		fprintf(stderr, "cannot load ROM\n");
		return 1;
	}
	gba = core->board;
	cpu = core->cpu;
	core->reset(core);
	GBASavedataForceType(&gba->memory.savedata, SAVEDATA_SRAM); /* 32 KiB SRAM, as both games declare */
	memset(sram(), 0xFF, SRAM_SIZE);
	installHooks();
	printf("{\"ready\":1,\"tracer\":\"sram_tracer 1\"}\n");
	fflush(stdout);

	char line[1024], raw[1024];
	while (fgets(line, sizeof(line), stdin)) {
		line[strcspn(line, "\r\n")] = 0;
		memcpy(raw, line, sizeof(raw));
		char* av[16];
		int ac = 0;
		for (char* t = strtok(line, " \t\r\n"); t && ac < 16; t = strtok(NULL, " \t\r\n")) av[ac++] = t;
		if (!ac) continue;
		const char* c = av[0];
		if (!strcmp(c, "quit")) {
			reply("\"bye\":1");
			break;
		} else if (!strcmp(c, "status")) {
			reply("");
		} else if (!strcmp(c, "run") && ac >= 2) {
			runFrames((uint32_t) strtoul(av[1], NULL, 0));
			reply("");
		} else if (!strcmp(c, "keys") && ac >= 2) {
			if (!parseKeys(av[1], &heldKeys)) { reply("\"error\":\"bad keys\""); continue; }
			reply("");
		} else if (!strcmp(c, "press") && ac >= 4) {
			uint32_t k;
			if (!parseKeys(av[1], &k)) { reply("\"error\":\"bad keys\""); continue; }
			heldKeys = k;
			runFrames((uint32_t) strtoul(av[2], NULL, 0));
			heldKeys = 0;
			runFrames((uint32_t) strtoul(av[3], NULL, 0));
			reply("");
		} else if (!strcmp(c, "read") && ac >= 3) {
			reply("\"value\":%u", rd((uint32_t) strtoul(av[1], NULL, 0), atoi(av[2])));
		} else if (!strcmp(c, "mem") && ac >= 4) {
			uint32_t a = (uint32_t) strtoul(av[1], NULL, 0), n = (uint32_t) strtoul(av[2], NULL, 0);
			FILE* f = fopen(rest(raw, 3), "wb");
			uint32_t put = 0;
			if (f) {
				for (; put < n; ++put) fputc((int) rd(a + put, 8), f);
				fclose(f);
			}
			reply("\"bytes\":%u", put);
		} else if (!strcmp(c, "write") && ac >= 4) {
			wr((uint32_t) strtoul(av[1], NULL, 0), atoi(av[2]), (uint32_t) strtoul(av[3], NULL, 0));
			reply("");
		} else if (!strcmp(c, "prof") && ac >= 3) {
			/* prof N PATH: run N frames one instruction at a time (the held keys as for run) and write the cycles
			 * spent at each 16-byte block of code addresses ("ADDR CYCLES" lines, the busiest first; every block
			 * that ran, since 2026-11-15: it was the top 400, about a third of a busy frame), for finding where a
			 * frame goes. Cycles are the core's own count across one step (an event processed inside a step counts
			 * as 1). */
			uint32_t nf = (uint32_t) strtoul(av[1], NULL, 0);
			static uint32_t* hist;
			static uint32_t* other;
			const uint32_t nb = 0x02000000u >> 4;   /* ROM 0x08000000-0x09FFFFFF */
			if (!hist) hist = calloc(nb, sizeof *hist);
			if (!other) other = calloc(0x10000, sizeof *other);   /* other regions: (addr >> 24) << 12 | (addr & 0xFFF0) >> 4 */
			if (!hist || !other) { reply("\"error\":\"no memory\""); continue; }
			memset(hist, 0, nb * sizeof *hist);
			memset(other, 0, 0x10000 * sizeof *other);
			uint32_t f0 = core->frameCounter(core);
			uint64_t total = 0;
			core->setKeys(core, heldKeys);
			while (core->frameCounter(core) - f0 < nf) {
				uint32_t pc = instrPc();
				int32_t c0 = cpu->cycles;
				core->step(core);
				int32_t d = cpu->cycles - c0;
				if (d <= 0 || d > 200) d = 1;
				if (pc >= 0x08000000u && pc < 0x0A000000u) hist[(pc - 0x08000000u) >> 4] += (uint32_t) d;
				else other[((pc >> 24) & 0xF) << 12 | ((pc & 0xFFF0u) >> 4)] += (uint32_t) d;
				total += (uint64_t) d;
			}
			frame += nf;
			FILE* f = fopen(rest(raw, 2), "w");
			uint32_t put = 0, n = 0;
			for (uint32_t i = 0; i < nb; ++i) n += hist[i] != 0;
			for (uint32_t i = 0; i < 0x10000; ++i) n += other[i] != 0;
			struct profrow* rows = n ? malloc(n * sizeof *rows) : NULL;
			if (f && (rows || !n)) {
				for (uint32_t i = 0; i < nb; ++i)
					if (hist[i]) { rows[put].addr = 0x08000000u + (i << 4); rows[put].cyc = hist[i]; ++put; }
				for (uint32_t i = 0; i < 0x10000; ++i)
					if (other[i]) { rows[put].addr = ((i >> 12) << 24) | ((i & 0xFFFu) << 4); rows[put].cyc = other[i]; ++put; }
				qsort(rows, put, sizeof *rows, profrow_cmp);
				for (uint32_t i = 0; i < put; ++i) fprintf(f, "0x%08X %u\n", rows[i].addr, rows[i].cyc);
			}
			if (f) fclose(f);
			free(rows);
			reply("\"blocks\":%u,\"cycles\":%llu", put, (unsigned long long) total);
		} else if (!strcmp(c, "until") && ac >= 6) {
			uint32_t maxf = (uint32_t) strtoul(av[1], NULL, 0), a = (uint32_t) strtoul(av[2], NULL, 0);
			int bits = atoi(av[3]);
			uint32_t ref = (uint32_t) strtoul(av[5], NULL, 0);
			int met = cond(rd(a, bits), av[4], ref);
			for (uint32_t i = 0; i < maxf && !met; ++i) {
				runFrames(1);
				met = cond(rd(a, bits), av[4], ref);
			}
			reply("\"met\":%s", met ? "true" : "false");
		} else if (!strcmp(c, "sram") && ac >= 3) {
			if (!strcmp(av[1], "pattern")) {
				uint32_t seed = (uint32_t) strtoul(av[2], NULL, 0);
				for (uint32_t o = 0; o < SRAM_SIZE; ++o) sram()[o] = patternByte(seed, o);
				reply("");
			} else if (!strcmp(av[1], "fill") && ac >= 5) {
				uint32_t v = (uint32_t) strtoul(av[2], NULL, 0), s = (uint32_t) strtoul(av[3], NULL, 0);
				uint32_t n = (uint32_t) strtoul(av[4], NULL, 0);
				for (uint32_t o = s; o < s + n && o < SRAM_SIZE; ++o) sram()[o] = (uint8_t) v;
				reply("");
			} else if (!strcmp(av[1], "load")) {
				FILE* f = fopen(rest(raw, 2), "rb");
				size_t got = f ? fread(sram(), 1, SRAM_SIZE, f) : 0;
				if (f) fclose(f);
				reply("\"loaded\":%zu", got);
			} else if (!strcmp(av[1], "save")) {
				FILE* f = fopen(rest(raw, 2), "wb");
				size_t put = f ? fwrite(sram(), 1, SRAM_SIZE, f) : 0;
				if (f) fclose(f);
				reply("\"saved\":%zu", put);
			} else {
				reply("\"error\":\"bad sram command\"");
			}
		} else if (!strcmp(c, "reset")) {
			core->reset(core);
			installHooks();
			reply("\"type\":%d", (int) gba->memory.savedata.type);
		} else if (!strcmp(c, "trace") && ac >= 2) {
			if (!strcmp(av[1], "clear")) {
				nEvents = nDropped = 0;
				memset(reads, 0, sizeof(reads));
				nReadPcs = 0;
				reply("");
			} else if (!strcmp(av[1], "save") && ac >= 3) {
				saveTrace(rest(raw, 2));
				reply("\"events\":%u,\"dropped\":%u", nEvents, nDropped);
			} else if (!strcmp(av[1], "summary")) {
				summary();
			} else if (!strcmp(av[1], "reads")) {
				readSummary();
			} else {
				reply("\"error\":\"bad trace command\"");
			}
		} else if (!strcmp(c, "policy") && ac >= 2) {
			if (!strcmp(av[1], "off")) policy = POLICY_OFF;
			else if (!strcmp(av[1], "fusion")) policy = POLICY_FUSION;
			else if (!strcmp(av[1], "aria") && ac >= 3) {
				policy = POLICY_ARIA;
				ariaBase = (uint32_t) strtoul(av[2], NULL, 0);
			} else { reply("\"error\":\"bad policy\""); continue; }
			nPolicyDropped = nPolicyMoved = 0;
			reply("\"policy\":%d", (int) policy);
		} else if (!strcmp(c, "policystats")) {
			reply("\"dropped\":%u,\"moved\":%u", nPolicyDropped, nPolicyMoved);
		} else if (!strcmp(c, "watch") && ac >= 2) {
			if (!strcmp(av[1], "off")) {
				if (watchOut) fclose(watchOut);
				watchOut = NULL;
				reply("\"lines\":%u", watchN);
			} else if (ac >= 4) {
				if (watchOut) fclose(watchOut);
				watchLo = (uint32_t) strtoul(av[1], NULL, 0);
				watchHi = (uint32_t) strtoul(av[2], NULL, 0);
				watchN = 0;
				watchOut = fopen(rest(raw, 3), "w");
				reply("\"watching\":%s", watchOut ? "true" : "false");
			} else { reply("\"error\":\"bad watch\""); }
		} else if (!strcmp(c, "access") && ac >= 2) {
			if (!strcmp(av[1], "dump") && ac >= 3) {
				FILE* f = fopen(rest(raw, 2), "w");
				uint32_t put = 0;
				for (uint32_t i = 0; f && i < accHi - accLo; ++i)
					if (accR[i] || accW[i]) { fprintf(f, "0x%08X %u %u\n", accLo + i, accR[i], accW[i]); ++put; }
				if (f) fclose(f);
				accOn = 0;
				reply("\"bytes\":%u", put);
			} else if (ac >= 5) {
				accLo = (uint32_t) strtoul(av[1], NULL, 0);
				accHi = (uint32_t) strtoul(av[2], NULL, 0);
				if (accHi - accLo > ACCESS_MAX) accHi = accLo + ACCESS_MAX;
				accGate = (uint32_t) strtoul(av[3], NULL, 0);
				accGateOn = accGate && core->rawRead32(core, accGate, -1) == (uint32_t) strtoul(av[4], NULL, 0);
				accValue = (uint32_t) strtoul(av[4], NULL, 0);
				memset(accR, 0, sizeof accR);
				memset(accW, 0, sizeof accW);
				accOn = 1;
				reply("");
			} else { reply("\"error\":\"bad access\""); }
		} else if (!strcmp(c, "audio") && ac >= 2) {
			if (!strcmp(av[1], "start") && ac >= 3) {
				if (audioOut) fclose(audioOut);
				audioOut = fopen(rest(raw, 2), "wb");
				audioSamples = 0;
				core->setAVStream(core, audioOut ? &audioStream : NULL);
				reply("\"recording\":%s,\"frame\":%u", audioOut ? "true" : "false", frame);
			} else if (!strcmp(av[1], "stop")) {
				core->setAVStream(core, NULL);
				if (audioOut) fclose(audioOut);
				audioOut = NULL;
				reply("\"samples\":%u,\"frame\":%u,\"interval\":%d", audioSamples, frame,
				      (int) gba->audio.sampleInterval);
			} else { reply("\"error\":\"bad audio\""); }
		} else if (!strcmp(c, "shot") && ac >= 2) {
			writeBmp(rest(raw, 1));
			reply("");
		} else if (!strcmp(c, "frames") && ac >= 3) {
			/* frames N ADDR:BITS[,ADDR:BITS...]|- [ADDR BITS OP VALUE]: run up to N frames one at a time. After each
			 * frame, one row: the frame number, the number of pixels of that frame that are not black (#000000), the
			 * number that are white (#FFFFFF), then the value at each address. Stops after the first frame at which
			 * the optional condition holds. Lets a check watch every frame without a round trip per frame. */
			uint32_t n = (uint32_t) strtoul(av[1], NULL, 0), wa[24];
			int wb[24], nw = 0;
			if (strcmp(av[2], "-")) {
				char buf[512];
				snprintf(buf, sizeof(buf), "%s", av[2]);
				for (char* p = buf; p && *p && nw < 24;) {
					char* comma = strchr(p, ',');
					if (comma) *comma = 0;
					char* colon = strchr(p, ':');
					wa[nw] = (uint32_t) strtoul(p, NULL, 0);
					wb[nw++] = colon ? atoi(colon + 1) : 32;
					p = comma ? comma + 1 : NULL;
				}
			}
			int stop = ac >= 7;
			uint32_t sa = stop ? (uint32_t) strtoul(av[3], NULL, 0) : 0, sv = stop ? (uint32_t) strtoul(av[6], NULL, 0) : 0;
			int sb = stop ? atoi(av[4]) : 32, met = 0;
			printf("{\"frame\":%u,\"rows\":[", frame);
			for (uint32_t i = 0; i < n && !met; ++i) {
				runFrames(1);
				uint32_t lit = 0, white = 0;
				for (unsigned y = 0; y < vh; ++y) {
					for (unsigned x = 0; x < vw; ++x) {
						uint32_t px = (uint32_t) video[y * 256 + x] & 0xFFFFFF;
						lit += px != 0;
						white += px == 0xFFFFFF;
					}
				}
				printf("%s[%u,%u,%u", i ? "," : "", frame, lit, white);
				for (int k = 0; k < nw; ++k) printf(",%u", rd(wa[k], wb[k]));
				printf("]");
				met = stop && cond(rd(sa, sb), av[5], sv);
			}
			printf("],\"met\":%s,\"end\":%u}\n", met ? "true" : "false", frame);
			fflush(stdout);
		} else {
			reply("\"error\":\"unknown command\"");
		}
	}
	core->deinit(core);
	return 0;
}
