/*
 * RAM access map for the samus-ram spike (SP-05). Included into ram_trace.c (a copy of tools/sram_trace.c) by
 * tools/spikes/samus-ram/mkdriver.py. Our own code, GPL-3.0-or-later.
 *
 * Every CPU or DMA access to EWRAM (0x02000000, 256 KiB) or IWRAM (0x03000000, 32 KiB) sets bits in a per-byte flag
 * word. The access is attributed to one context:
 *   dma    a DMA transfer is in progress (gba->memory.activeDMA >= 0)
 *   irq    the CPU is in IRQ mode, or the banked IRQ stack pointer is below its top (an interrupt is being served:
 *          the BIOS pushes six words on the IRQ stack before any handler runs, and both games' handlers switch to
 *          system mode only after that)
 *   tag t  PC, LR or any word on the live system stack (SP up to the configured top) lies in ROM range t
 *          (the first matching range wins, ranges are checked in the order they were given)
 *   other  everything else
 * Bits: tag t (0..7) read = 1<<(2t), write = 1<<(2t+1); bits 16/17 irq R/W, 18/19 dma R/W, 20/21 other R/W;
 * bit 26: an instruction at this byte made a RAM access (code running from RAM);
 * a DMA access also sets 22/23 (an interrupt was being served) or 24/25 (it was not).
 * For tags the PC of the first access per byte is kept (first reader and first writer separately).
 *
 * Commands (added to the tracer protocol):
 *   ram range TAG LO HI      add a ROM range for tag TAG (half-open)
 *   ram stacktop ADDR        top of the system stack to scan (default 0x03007E60)
 *   ram irqtop ADDR          top of the IRQ stack (default 0x03007FA0)
 *   ram clear                clear the map
 *   ram on | off             enable / disable marking
 *   ram save PATH            write the map: 0x48000 uint32 flags (EWRAM then IWRAM), then the same count of uint32
 *                            first-read PCs, then first-write PCs
 *   ram regs                 SP, banked IRQ SP, CPSR mode
 */
static void reply(const char* fmt, ...);
static struct ARMMemory orig;
#define RAM_E 0x40000u
#define RAM_I 0x8000u
#define RAM_N (RAM_E + RAM_I)
static uint32_t* ramFlags;
static uint32_t* ramFirstR;
static uint32_t* ramFirstW;
static int ramOn;
static uint32_t ramStackTop = 0x03007E60u, ramIrqTop = 0x03007FA0u;
struct RamRange {
	uint32_t lo, hi;
	int tag;
};
static struct RamRange ramRanges[32];
static int nRamRanges;

static int ramTagOf(uint32_t w) {
	for (int i = 0; i < nRamRanges; ++i) {
		if (w >= ramRanges[i].lo && w < ramRanges[i].hi) return ramRanges[i].tag;
	}
	return -1;
}

static int ramContext(void) {
	if (gba->memory.activeDMA >= 0) return 9;
	if (cpu->cpsr.priv == MODE_IRQ) return 8;
	if ((uint32_t) cpu->bankedRegisters[BANK_IRQ][0] < ramIrqTop && cpu->bankedRegisters[BANK_IRQ][0] >= 0x03000000) return 8;
	int t = ramTagOf(instrPc());
	if (t >= 0) return t;
	t = ramTagOf((uint32_t) cpu->gprs[ARM_LR] & ~1u);
	if (t >= 0) return t;
	uint32_t sp = (uint32_t) cpu->gprs[ARM_SP];
	if ((sp >> 24) == 0x03 && sp < ramStackTop) {
		const uint32_t* iw = (const uint32_t*) gba->memory.iwram;
		for (uint32_t a = sp & ~3u; a < ramStackTop; a += 4) {
			uint32_t w = iw[(a & (RAM_I - 1)) >> 2];
			if ((w >> 24) != 0x08 && (w >> 24) != 0x09) continue;
			t = ramTagOf(w & ~1u);
			if (t >= 0) return t;
		}
	}
	return 10;
}

static void ramMarkExec(void) {
	/* instruction fetches do not pass through the memory table: mark the PC of any RAM access that runs from RAM
	 * (bit 26 on the instruction's first byte), so code copied to IWRAM/EWRAM shows up as used */
	uint32_t pc = instrPc(), r = pc >> 24;
	if (r == 0x02) ramFlags[pc & (RAM_E - 1)] |= 1u << 26;
	else if (r == 0x03) ramFlags[RAM_E + (pc & (RAM_I - 1))] |= 1u << 26;
}

static void ramMark(uint32_t a, uint32_t n, int write) {
	if (!ramOn) return;
	ramMarkExec();
	uint32_t region = a >> 24, base;
	if (region == 0x02) base = a & (RAM_E - 1);
	else if (region == 0x03) base = RAM_E + (a & (RAM_I - 1));
	else return;
	int ctx = ramContext();
	uint32_t bit = (ctx < 8 ? 1u << (2 * ctx) : 1u << (16 + 2 * (ctx - 8))) << (write ? 1 : 0);
	if (ctx == 9) { /* DMA: also say whether an interrupt was being served (bits 22/23) or not (bits 24/25) */
		int inIrq = cpu->cpsr.priv == MODE_IRQ ||
		            ((uint32_t) cpu->bankedRegisters[BANK_IRQ][0] < ramIrqTop && cpu->bankedRegisters[BANK_IRQ][0] >= 0x03000000);
		bit |= (inIrq ? 1u << 22 : 1u << 24) << (write ? 1 : 0);
	}
	uint32_t pc = instrPc();
	for (uint32_t i = 0; i < n; ++i) {
		uint32_t o = base + i;
		if (o >= RAM_N) break;
		ramFlags[o] |= bit;
		if (ctx < 8) {
			uint32_t* f = write ? ramFirstW : ramFirstR;
			if (!f[o]) f[o] = pc;
		}
	}
}

static void ramMarkMultiple(uint32_t base, int mask, enum LSMDirection dir, int write) {
	if (!ramOn) return;
	uint32_t region = base >> 24;
	if (region != 0x02 && region != 0x03) return;
	int n = __builtin_popcount(mask & 0xFFFF);
	uint32_t start;
	switch (dir) {
	case LSM_IA: start = base; break;
	case LSM_IB: start = base + 4; break;
	case LSM_DA: start = base - 4 * (n - 1); break;
	default: start = base - 4 * n; break;
	}
	ramMark(start & ~3u, 4u * n, write);
}

static uint32_t hookLoadMultiple(struct ARMCore* c, uint32_t base, int mask, enum LSMDirection dir, int* cc) {
	ramMarkMultiple(base, mask, dir, 0);
	return orig.loadMultiple(c, base, mask, dir, cc);
}

static void ramInit(void) {
	ramFlags = calloc(RAM_N, 4);
	ramFirstR = calloc(RAM_N, 4);
	ramFirstW = calloc(RAM_N, 4);
}

/* returns 1 when the command was handled */
static int ramCommand(int ac, char** av) {
	if (ac < 2 || strcmp(av[0], "ram")) return 0;
	if (!strcmp(av[1], "range") && ac >= 5 && nRamRanges < 32) {
		ramRanges[nRamRanges].tag = atoi(av[2]);
		ramRanges[nRamRanges].lo = (uint32_t) strtoul(av[3], NULL, 0);
		ramRanges[nRamRanges].hi = (uint32_t) strtoul(av[4], NULL, 0);
		++nRamRanges;
		reply("\"ranges\":%d", nRamRanges);
	} else if (!strcmp(av[1], "stacktop") && ac >= 3) {
		ramStackTop = (uint32_t) strtoul(av[2], NULL, 0);
		reply("");
	} else if (!strcmp(av[1], "irqtop") && ac >= 3) {
		ramIrqTop = (uint32_t) strtoul(av[2], NULL, 0);
		reply("");
	} else if (!strcmp(av[1], "clear")) {
		memset(ramFlags, 0, RAM_N * 4);
		memset(ramFirstR, 0, RAM_N * 4);
		memset(ramFirstW, 0, RAM_N * 4);
		reply("");
	} else if (!strcmp(av[1], "on")) {
		ramOn = 1;
		reply("");
	} else if (!strcmp(av[1], "off")) {
		ramOn = 0;
		reply("");
	} else if (!strcmp(av[1], "save") && ac >= 3) {
		FILE* f = fopen(av[2], "wb");
		if (!f) {
			reply("\"error\":\"cannot write\"");
			return 1;
		}
		fwrite(ramFlags, 4, RAM_N, f);
		fwrite(ramFirstR, 4, RAM_N, f);
		fwrite(ramFirstW, 4, RAM_N, f);
		fclose(f);
		reply("");
	} else if (!strcmp(av[1], "regs")) {
		reply("\"sp\":%u,\"sp_irq\":%u,\"mode\":%u,\"pc\":%u", (uint32_t) cpu->gprs[ARM_SP],
		      (uint32_t) cpu->bankedRegisters[BANK_IRQ][0], (unsigned) cpu->cpsr.priv, instrPc());
	} else {
		reply("\"error\":\"bad ram command\"");
	}
	return 1;
}
