#!/usr/bin/env python3
"""romfacts.py - static ground-truth facts about GBA ROM images.

Standard library only. Run isolated:

    python3 -I tools/romfacts.py ROM.gba [ROM2.gba ...] [--truth A2CE=addrlist.txt] [--min-run 4096]

Prints, per ROM:
  1. identity   header fields, CRC32/MD5/SHA-1, save-type ids, toolchain/library strings
  2. free space every run of 0x00 / 0xFF >= --min-run bytes, end-of-ROM padding
  3. code map   coarse Thumb / ARM code-region estimate (4 KiB blocks)
  4. pointers   census of words that look like ROM pointers (aligned, unaligned, mirrors,
                past-the-end), literal-pool vs data split, coincidence estimate, and,
                with --truth CODE=FILE (one hex address per line, e.g. Fuse's
                addrlist-b.txt for A2CE), precision/recall of each filter
  5. boot       hand-rolled ARM/Thumb decode of the entry branch, crt0 and main
  6. sound      MP2K fingerprints (Smsh, SoundInfo pointer slot, wave/song headers)
  7. misc       SRAM/Flash address literals, IO literals, header self-references, SWI use

Nothing is written to disk. ROM bytes are never printed beyond a few header bytes.
"""

import argparse
import hashlib
import re
import struct
import sys
import zlib
from bisect import bisect_right
from collections import Counter

ROM_BASE = 0x08000000
KB = 1024


# --------------------------------------------------------------------------- helpers

def u16(b, o):
    return b[o] | (b[o + 1] << 8)


def u32(b, o):
    return b[o] | (b[o + 1] << 8) | (b[o + 2] << 16) | (b[o + 3] << 24)


def sx(v, bits):
    m = 1 << (bits - 1)
    return (v ^ m) - m


def hx(v):
    return "0x%08X" % v


def ranges_from_sorted(offsets, gap):
    """Merge sorted offsets into [start, end) ranges where consecutive items are < gap apart."""
    out = []
    for o in offsets:
        if out and o - out[-1][1] < gap:
            out[-1][1] = o + 1
        else:
            out.append([o, o + 1])
    return out


class IntervalSet:
    """Sorted, merged, half-open intervals with O(log n) membership."""

    def __init__(self, ivs):
        ivs = sorted(ivs)
        merged = []
        for s, e in ivs:
            if merged and s <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], e)
            else:
                merged.append([s, e])
        self.iv = merged
        self.starts = [s for s, _ in merged]

    def __contains__(self, x):
        i = bisect_right(self.starts, x) - 1
        return i >= 0 and x < self.iv[i][1]

    def total(self):
        return sum(e - s for s, e in self.iv)


# --------------------------------------------------------------------------- 1. identity

SAVE_RE = re.compile(rb"(SRAM_F_V\d{3}|SRAM_V\d{3}|EEPROM_V\d{3}|FLASH_V\d{3}|FLASH512_V\d{3}|FLASH1M_V\d{3}|SIIRTC_V\d{3})")
KEYWORDS = re.compile(
    rb"(AGB|Nintendo|NINTENDO|GCC|gcc|libgcc|newlib|m4a|M4A|MusicPlayer|Sappy|Krawall|GAX|Copyright|COPYRIGHT|"
    rb"KONAMI|Konami|DEBUG|[Aa]ssert|\.c\b|\.h\b|\.s\b|SDK|SRAM|FLASH|EEPROM|BackUp|SAVE|Ver[A-Z0-9]|SOUND)")


def header(rom):
    h = {}
    h["entry_word"] = u32(rom, 0)
    h["title"] = rom[0xA0:0xAC].rstrip(b"\0").decode("ascii", "replace")
    h["game_code"] = rom[0xAC:0xB0].decode("ascii", "replace")
    h["maker"] = rom[0xB0:0xB2].decode("ascii", "replace")
    h["fixed_96"] = rom[0xB2]
    h["unit"] = rom[0xB3]
    h["device"] = rom[0xB4]
    h["reserved_b5_bb_zero"] = all(x == 0 for x in rom[0xB5:0xBC])
    h["version"] = rom[0xBC]
    h["complement"] = rom[0xBD]
    chk = 0
    for i in range(0xA0, 0xBD):
        chk = (chk - rom[i]) & 0xFF
    h["complement_calc"] = (chk - 0x19) & 0xFF
    h["logo_crc32"] = zlib.crc32(rom[4:0xA0]) & 0xFFFFFFFF
    h["reserved_be_bf"] = u16(rom, 0xBE)
    return h


def strings(rom, used, minlen=6):
    out = []
    for m in re.finditer(rb"[\x20-\x7e]{%d,}" % minlen, rom[:used]):
        s = m.group()
        if KEYWORDS.search(s):
            out.append((m.start(), s))
    return out


# --------------------------------------------------------------------------- 2. free space

def pad_runs(rom, minrun):
    runs = []
    for byte in (0x00, 0xFF):
        pat = re.compile(re.escape(bytes([byte])) + b"{%d,}" % minrun)
        for m in pat.finditer(rom):
            runs.append((m.start(), m.end() - m.start(), byte))
    runs.sort()
    return runs


def used_size(rom):
    pad = rom[-1]
    end = len(rom)
    while end > 0 and rom[end - 1] == pad:
        end -= 1
    return end, pad


# --------------------------------------------------------------------------- 3. code map

def thumb_bl_target(rom, o):
    hi, lo = u16(rom, o), u16(rom, o + 2)
    if (hi & 0xF800) != 0xF000 or (lo & 0xF800) != 0xF800:
        return None
    off = (sx(hi & 0x7FF, 11) << 12) | ((lo & 0x7FF) << 1)
    return o + 4 + off


def code_map(rom, used, block=4096):
    """Per-block Thumb / ARM likelihood.

    Thumb score = (valid BL pairs + push{lr} + pop{pc} + bx lr) per halfword.
    ARM score   = fraction of aligned words whose condition nibble is AL (0xE).
    """
    thumb_blocks, arm_blocks = [], []
    hws = struct.unpack_from("<%dH" % (used // 2), rom, 0)
    for b0 in range(0, used - block + 1, block):
        i0, i1 = b0 // 2, (b0 + block) // 2
        n = 0
        for i in range(i0, i1 - 1):
            h = hws[i]
            if h == 0x4770 or (h & 0xFF00) in (0xB500, 0xBD00) :
                n += 1
            elif (h & 0xF800) == 0xF000 and (hws[i + 1] & 0xF800) == 0xF800:
                t = thumb_bl_target(rom, i * 2)
                if 0 <= t < used:
                    n += 1
        thumb_blocks.append(n / (block / 2))
        words = struct.unpack_from("<%dI" % (block // 4), rom, b0)
        arm_blocks.append(sum(1 for w in words if (w >> 28) == 0xE and w != 0xFFFFFFFF) / (block / 4))
    return thumb_blocks, arm_blocks


class Descent:
    """Recursive-descent Thumb disassembly (ARMv4T: no BLX).

    Seeds: main, every BL target found in reached code, every odd ROM value found in a
    reached literal pool, and every odd ROM word anywhere whose target starts with
    `push {.., lr}`. Flow ends at b, bx, pop {pc}, mov/add pc, undefined or swi-less garbage.
    Results: code (bytearray, 1 = instruction byte), lits (offsets of literal-pool words
    loaded by ldr-pc), funcs (entry offsets), swis (Counter of Thumb SWI numbers).
    """

    def __init__(self, rom, used, seeds, data_odd_ptrs):
        self.rom, self.used = rom, used
        self.code = bytearray(used)
        self.litbytes = bytearray(used)
        self.lits = set()
        self.funcs = set()
        self.swis = Counter()
        self.bad_bl = 0
        self.jt_words = set()
        q = list(seeds)
        for v in data_odd_ptrs:
            t = v - 1
            if 0 <= t < used - 1 and rom[t + 1] in (0xB4, 0xB5):
                q.append(t)
        while q:
            f = q.pop()
            if f in self.funcs or not (0 <= f < used - 1) or f & 1:
                continue
            self.funcs.add(f)
            self._walk(f, q)

    def _walk(self, f, q):
        rom, used, code = self.rom, self.used, self.code
        stack = [f]
        last_lit = None
        while stack:
            p = stack.pop()
            last_lit = None
            while 0 <= p < used - 1 and not code[p] and not self.litbytes[p]:
                h = rom[p] | (rom[p + 1] << 8)
                if (h & 0xF800) == 0xF000:
                    if p + 4 > used or (rom[p + 3] & 0xF8) != 0xF8:
                        self.bad_bl += 1
                        break
                    code[p] = code[p + 1] = code[p + 2] = code[p + 3] = 1
                    q.append(thumb_bl_target(rom, p))
                    p += 4
                    continue
                code[p] = code[p + 1] = 1
                if (h & 0xF800) == 0xE000:                       # b
                    stack.append(p + 4 + (sx(h & 0x7FF, 11) << 1))
                    break
                if (h & 0xF000) == 0xD000:
                    c = (h >> 8) & 0xF
                    if c == 0xF:                                  # swi
                        self.swis[h & 0xFF] += 1
                        p += 2
                        continue
                    if c == 0xE:                                  # undefined
                        break
                    stack.append(p + 4 + (sx(h & 0xFF, 8) << 1))
                    p += 2
                    continue
                if (h & 0xFF87) in (0x4687, 0x4487) and last_lit is not None:
                    # GCC switch: ldr rX,=table ... ldr r0,[r0] ; mov pc,r0  -> follow the case table
                    self._jump_table(last_lit, p, stack)
                    break
                if (h & 0xFF00) == 0x4700 or (h & 0xFF87) in (0x4687, 0x4487) or (h & 0xFF00) == 0xBD00:
                    break                                         # bx / mov pc / add pc / pop {pc}
                if (h & 0xF800) == 0x4800:                        # ldr rd,[pc,#imm]
                    a = ((p + 4) & ~3) + (h & 0xFF) * 4
                    if a + 4 <= used:
                        self.lits.add(a)
                        self.litbytes[a:a + 4] = b"\x01\x01\x01\x01"
                        v = u32(rom, a)
                        last_lit = v
                        if (v & 1) and ROM_BASE <= v < ROM_BASE + used:
                            q.append(v - 1 - ROM_BASE)
                p += 2

    def _jump_table(self, v, p, stack):
        rom, used = self.rom, self.used
        t = v - ROM_BASE
        if v & 3 or not (0 <= t < used - 4):
            return
        for k in range(512):
            a = t + 4 * k
            if a + 4 > used or self.code[a]:
                break
            c = u32(rom, a) - ROM_BASE
            if c & 1 or not (p - 0x10000 <= c <= p + 0x10000) or not (0 <= c < used):
                break
            self.litbytes[a:a + 4] = b"\x01\x01\x01\x01"
            self.jt_words.add(a)
            stack.append(c)

    def ranges(self, gap=64):
        rs = []
        c = self.code
        i, n = 0, len(c)
        while i < n:
            j = c.find(1, i)
            if j < 0:
                break
            k = c.find(0, j)
            if k < 0:
                k = n
            if rs and j - rs[-1][1] < gap:
                rs[-1][1] = k
            else:
                rs.append([j, k])
            i = k
        return rs


def blocks_to_ranges(scores, thr, block=4096, min_len=1):
    rs = []
    for i, s in enumerate(scores):
        if s >= thr:
            if rs and rs[-1][1] == i * block:
                rs[-1][1] = (i + 1) * block
            else:
                rs.append([i * block, (i + 1) * block])
    return [r for r in rs if (r[1] - r[0]) // block >= min_len]


# --------------------------------------------------------------------------- 4. pointers

def lz77_extent(rom, t, used, maxout=0x80000):
    """If rom[t:] is a valid BIOS LZ77 (type 0x10) stream, return its compressed length."""
    if t + 4 > used or rom[t] != 0x10:
        return None
    size = u32(rom, t) >> 8
    if size < 16 or size > maxout:
        return None
    p, out = t + 4, 0
    while out < size:
        if p >= used:
            return None
        flags = rom[p]
        p += 1
        for bit in range(8):
            if out >= size:
                break
            if flags & (0x80 >> bit):
                if p + 2 > used:
                    return None
                b0, b1 = rom[p], rom[p + 1]
                p += 2
                disp = ((b0 & 0xF) << 8 | b1) + 1
                ln = (b0 >> 4) + 3
                if disp > out:
                    return None
                out += ln
            else:
                p += 1
                out += 1
    return p - t


def rle_extent(rom, t, used, maxout=0x80000):
    if t + 4 > used or rom[t] != 0x30:
        return None
    size = u32(rom, t) >> 8
    if size < 16 or size > maxout:
        return None
    p, out = t + 4, 0
    while out < size:
        if p >= used:
            return None
        f = rom[p]
        p += 1
        if f & 0x80:
            out += (f & 0x7F) + 3
            p += 1
        else:
            out += (f & 0x7F) + 1
            p += (f & 0x7F) + 1
    if out != size:
        return None
    return p - t


def wave_extent(rom, t, used):
    """MP2K / AGB 8-bit PCM wave header: u16 type(0) u16 flags(0|0x4000) u32 freq u32 loop u32 size."""
    if t % 4 or t + 16 > used:
        return None
    typ, flags, freq, loop, size = struct.unpack_from("<HHIII", rom, t)
    if typ != 0 or flags not in (0, 0x4000):
        return None
    if not (1000 * 1024 <= freq <= 60000 * 1024):
        return None
    if not (16 <= size <= 0x200000) or loop > size or t + 16 + size > used:
        return None
    return 16 + size


def mp2k_song_header(rom, t, used):
    """MP2K song header: u8 tracks(1..16) u8 blocks u8 prio u8 reverb, u32 voicegroup, u32 track[n]."""
    if t % 4 or t + 8 > used:
        return False
    n = rom[t]
    if not (1 <= n <= 16) or t + 8 + 4 * n > used:
        return False
    vg = u32(rom, t + 4)
    if not (ROM_BASE <= vg < ROM_BASE + used):
        return False
    for k in range(n):
        p = u32(rom, t + 8 + 4 * k)
        if not (ROM_BASE <= p < ROM_BASE + used):
            return False
        # MP2K tracks usually start with a command byte >= 0x80 (e.g. KEYSH 0xBC, TEMPO 0xBB, VOICE 0xBD)
        if rom[p - ROM_BASE] < 0x80:
            return False
    return True


def arm_pc_literals(rom, used, arm_ranges):
    """Words referenced by ARM `ldr rd,[pc,#+-imm]` inside the given ARM ranges."""
    lit = set()
    for s, e in arm_ranges:
        for o in range(s, min(e, used) - 3, 4):
            w = u32(rom, o)
            if (w & 0x0F7F0000) == 0x051F0000 and (w >> 28) != 0xF:
                imm = w & 0xFFF
                lit.add(o + 8 + (imm if w & (1 << 23) else -imm))
    return lit


def scan_blobs(rom, used, targets):
    """Compressed streams, PCM waves and MP2K song headers that start at a pointer target."""
    lz, rle, wav, songs = [], [], [], []
    for t in targets:
        e = lz77_extent(rom, t, used)
        if e:
            lz.append((t, t + e))
            continue
        e = rle_extent(rom, t, used)
        if e:
            rle.append((t, t + e))
            continue
        e = wave_extent(rom, t, used)
        if e:
            wav.append((t, t + e))
            continue
        if mp2k_song_header(rom, t, used):
            songs.append(t)
    return lz, rle, wav, songs


def pointer_census(rom, used, codebytes, lit, funcs, truth=None):
    """codebytes: bytearray(used), 1 = byte of a reached instruction (Thumb descent + ARM ranges)."""
    lo, hi = ROM_BASE, ROM_BASE + used
    n = used // 4
    words = struct.unpack_from("<%dI" % (len(rom) // 4), rom, 0)
    res = {}
    aligned = [i * 4 for i in range(n) if lo <= words[i] < hi]
    res["aligned"] = len(aligned)
    res["aligned_odd_value"] = sum(1 for o in aligned if words[o // 4] & 1)
    res["aligned_4aligned_value"] = sum(1 for o in aligned if words[o // 4] % 4 == 0)

    # unaligned: overlapping regex on the byte form; third byte bounded by used size
    top = (used - 1) >> 16
    pat = re.compile(rb"(?s)(?=(..[\x00-" + re.escape(bytes([top])) + rb"]\x08))")
    un = [m.start() for m in pat.finditer(rom, 0, used) if m.start() % 4]
    un = [o for o in un if lo <= u32(rom, o) < hi]
    res["unaligned"] = len(un)
    res["unaligned_at_2mod4"] = sum(1 for o in un if o % 4 == 2)

    def cnt(a, b):
        return sum(1 for i in range(n) if a <= words[i] < b)
    res["mirror_0A_same_span"] = cnt(0x0A000000, 0x0A000000 + used)
    res["mirror_0C_same_span"] = cnt(0x0C000000, 0x0C000000 + used)
    res["control_09_same_span"] = cnt(0x09000000, 0x09000000 + used)
    res["past_used_below_8MiB"] = cnt(hi, ROM_BASE + len(rom))
    res["past_used_first_4KiB"] = cnt(hi, hi + 4096)
    res["8MiB_to_0A000000"] = cnt(ROM_BASE + len(rom), 0x0A000000)

    # blobs reachable from candidate pointers
    targets = sorted(set(words[o // 4] - ROM_BASE for o in aligned))
    lz, rle, wav, songs = scan_blobs(rom, used, targets)
    blob = IntervalSet(lz + rle + wav)
    blob_starts = set(s for s, _ in lz + rle + wav)
    res["lz77_streams"] = len(lz)
    res["lz77_bytes"] = IntervalSet(lz).total()
    res["rle_streams"] = len(rle)
    res["rle_bytes"] = IntervalSet(rle).total()
    res["pcm_wave_headers"] = len(wav)
    res["pcm_wave_bytes"] = IntervalSet(wav).total()
    res["mp2k_song_headers"] = len(songs)
    res["blob_bytes_total"] = blob.total()

    def where(o):
        if o in lit:
            return "lit"
        if codebytes[o] or codebytes[o + 3]:
            return "code"
        if o in blob:
            return "blob"
        return "data"

    cls = {o: where(o) for o in aligned}
    for k in ("lit", "code", "blob", "data"):
        res["cand_" + k] = sum(1 for v in cls.values() if v == k)
    # control window: same location classes for values in [0x09000000, +used) -> expected coincidences
    ctrl = [i * 4 for i in range(n) if 0x09000000 <= words[i] < 0x09000000 + used]
    cc = Counter(where(o) for o in ctrl)
    for k in ("lit", "code", "blob", "data"):
        res["control09_" + k] = cc[k]

    # tables: runs of data-class candidates at most 8 bytes apart
    data_al = [o for o in aligned if cls[o] == "data"]
    runs, cur = [], []
    for o in data_al:
        if cur and o - cur[-1] <= 8:
            cur.append(o)
        else:
            if cur:
                runs.append(cur)
            cur = [o]
    if cur:
        runs.append(cur)
    run_of = {}
    for r in runs:
        for o in r:
            run_of[o] = len(r)
    res["data_isolated"] = sum(1 for o in data_al if run_of[o] == 1)
    res["data_runs_ge2"] = sum(1 for r in runs if len(r) >= 2)
    res["data_in_runs_ge2"] = sum(len(r) for r in runs if len(r) >= 2)

    # F1 ("strict"): literal-pool words; data words in a run (<= 8 bytes apart); isolated odd
    # values that are a reached Thumb function entry + 1; isolated even values that are the start
    # of a detected blob / song header or are also loaded by some literal pool.
    blob_starts |= set(songs)
    litvals = set(words[o // 4] for o in aligned if cls[o] == "lit")

    def target_ok(v):
        t = v - ROM_BASE
        if v & 1:
            return (t - 1) in funcs
        return t in blob_starts or v in litvals

    strict = []
    for o in aligned:
        c = cls[o]
        if c == "lit":
            strict.append(o)
        elif c == "data" and (run_of[o] >= 2 or target_ok(words[o // 4])):
            strict.append(o)
    # F3 ("strided"): F1 plus data words in a constant-stride run (stride 4..32, >= 3 elements)
    # whose values are at least half distinct and span < 1 MiB (arrays of structs holding a pointer)
    dset = set(data_al)
    sset = set(strict)

    def stride_ok(o):
        for st_ in range(4, 36, 4):
            a_ = o
            while a_ - st_ in dset:
                a_ -= st_
            e_ = o
            while e_ + st_ in dset:
                e_ += st_
            k = (e_ - a_) // st_ + 1
            if k >= 3:
                vals = [words[(a_ + j * st_) // 4] for j in range(k)]
                if len(set(vals)) * 2 >= k and max(vals) - min(vals) < 0x100000:
                    return True
        return False
    strided = sset | set(o for o in data_al if o not in sset and stride_ok(o))
    res["F1_strict_accepted"] = len(strict)
    res["F3_strided_accepted"] = len(strided)
    res["thumb_funcs_found"] = len(funcs)
    res["thumb_code_bytes"] = sum(codebytes)

    if truth is not None:
        T = truth
        Tal = {o for o in T if o % 4 == 0}
        Tun = {o for o in T if o % 4}
        A, U, S = set(aligned), set(un), set(strict)
        tv = {}
        tv["truth_total"] = len(T)
        tv["truth_aligned"] = len(Tal)
        tv["truth_unaligned"] = len(Tun)
        tv["truth_value_outside_used"] = sum(1 for o in T if not (lo <= u32(rom, o) < hi))
        tv["aligned_cand_in_truth"] = len(A & Tal)
        tv["aligned_cand_not_in_truth"] = len(A - Tal)
        tv["unaligned_cand_in_truth"] = len(U & Tun)
        tv["unaligned_cand_not_in_truth"] = len(U - Tun)
        for k in ("lit", "code", "blob", "data"):
            tv["%s_in/not_in_truth" % k] = "%d / %d" % (
                sum(1 for o in A if cls[o] == k and o in Tal), sum(1 for o in A if cls[o] == k and o not in Tal))
        tv["data_isolated_in/not"] = "%d / %d" % (
            sum(1 for o in data_al if run_of[o] == 1 and o in Tal), sum(1 for o in data_al if run_of[o] == 1 and o not in Tal))
        tv["F1 TP / FP / FN"] = "%d / %d / %d" % (len(S & Tal), len(S - Tal), len(Tal - S))
        S3 = strided
        tv["F3 TP / FP / FN"] = "%d / %d / %d" % (len(S3 & Tal), len(S3 - Tal), len(Tal - S3))
        tv["FN_examples"] = [hx(ROM_BASE + o) for o in sorted(Tal - S)[:6]]
        tv["FP_examples"] = [hx(ROM_BASE + o) for o in sorted(S - Tal)[:6]]
        tv["truth_in_thumb_code_bytes"] = sum(1 for o in T if o < used and codebytes[o])
        tv["truth_in_fuse_code_chunk"] = sum(1 for o in T if 0xC0 <= o < 0xE0334)
        tv["truth_targets_in_fuse_code_chunk"] = sum(1 for o in T if 0xC0 <= u32(rom, o) - ROM_BASE < 0xE0334)
        res["truth"] = tv
    return res, songs


# --------------------------------------------------------------------------- 5. boot decode

DP = ["and", "eor", "sub", "rsb", "add", "adc", "sbc", "rsc", "tst", "teq", "cmp", "cmn", "orr", "mov", "bic", "mvn"]
COND = ["eq", "ne", "cs", "cc", "mi", "pl", "vs", "vc", "hi", "ls", "ge", "lt", "gt", "le", "", "nv"]


def reg(n):
    return {13: "sp", 14: "lr", 15: "pc"}.get(n, "r%d" % n)


def arm_decode(rom, o):
    """Tiny ARM decoder covering what a crt0 uses. Returns (text, literal_value_or_None)."""
    w = u32(rom, o)
    pc = ROM_BASE + o
    c = COND[w >> 28]
    if (w >> 25) & 7 == 5:
        t = pc + 8 + (sx(w & 0xFFFFFF, 24) << 2)
        return ("b%s%s %s" % ("l" if w & (1 << 24) else "", c, hx(t))), None
    if (w & 0x0FFFFFF0) == 0x012FFF10:
        return "bx%s %s" % (c, reg(w & 0xF)), None
    if (w & 0x0FB0F000) == 0x0320F000:
        imm = w & 0xFF
        rot = ((w >> 8) & 0xF) * 2
        v = ((imm >> rot) | (imm << (32 - rot))) & 0xFFFFFFFF
        return "msr%s %s_%s, #0x%X" % (c, "spsr" if w & (1 << 22) else "cpsr", "f" * ((w >> 19) & 1) + "c" * ((w >> 16) & 1), v), None
    if (w & 0x0FB0FFF0) == 0x0120F000:
        return "msr%s %s_%s, %s" % (c, "spsr" if w & (1 << 22) else "cpsr", "f" * ((w >> 19) & 1) + "c" * ((w >> 16) & 1), reg(w & 0xF)), None
    if (w >> 26) & 3 == 0 and not ((w & 0x0FC000F0) == 0x00000090):
        op = (w >> 21) & 0xF
        rn, rd = (w >> 16) & 0xF, (w >> 12) & 0xF
        if w & (1 << 25):
            imm = w & 0xFF
            rot = ((w >> 8) & 0xF) * 2
            v = ((imm >> rot) | (imm << (32 - rot))) & 0xFFFFFFFF
            op2 = "#0x%X" % v
            if op == 4 and rn == 15:
                return "add%s %s, pc, #0x%X  ; =%s" % (c, reg(rd), v, hx(pc + 8 + v)), None
        else:
            sh = (w >> 7) & 0x1F
            st = ["lsl", "lsr", "asr", "ror"][(w >> 5) & 3]
            op2 = reg(w & 0xF) + ((", %s #%d" % (st, sh)) if sh and not (w & 0x10) else "")
        s = "s" if (w & (1 << 20)) and op < 8 or (op >= 12 and w & (1 << 20)) else ""
        if op in (13, 15):
            return "%s%s%s %s, %s" % (DP[op], c, s, reg(rd), op2), None
        if 8 <= op <= 11:
            return "%s%s %s, %s" % (DP[op], c, reg(rn), op2), None
        return "%s%s%s %s, %s, %s" % (DP[op], c, s, reg(rd), reg(rn), op2), None
    if (w >> 26) & 3 == 1:
        L = w & (1 << 20)
        rn, rd = (w >> 16) & 0xF, (w >> 12) & 0xF
        if not (w & (1 << 25)):
            imm = w & 0xFFF
            if not (w & (1 << 23)):
                imm = -imm
            b = "b" if w & (1 << 22) else ""
            if rn == 15 and L:
                a = pc + 8 + imm
                v = u32(rom, a - ROM_BASE)
                return "ldr%s%s %s, [pc, #%d]  ; =%s" % (c, b, reg(rd), imm, hx(v)), v
            return "%s%s%s %s, [%s, #%d]" % ("ldr" if L else "str", c, b, reg(rd), reg(rn), imm), None
    if (w >> 25) & 7 == 4:
        rl = [reg(i) for i in range(16) if w & (1 << i)]
        return "%s%s %s%s, {%s}" % ("ldm" if w & (1 << 20) else "stm", c, reg((w >> 16) & 0xF),
                                  "!" if w & (1 << 21) else "", ", ".join(rl)), None
    if (w >> 24) & 0xF == 0xF:
        return "swi%s 0x%X" % (c, w & 0xFFFFFF), None
    return ".word 0x%08X" % w, None


def thumb_decode(rom, o):
    h = u16(rom, o)
    pc = ROM_BASE + o
    if (h & 0xF800) == 0xF000:
        t = thumb_bl_target(rom, o)
        return "bl %s" % hx(ROM_BASE + t), 4
    if (h & 0xF800) == 0x4800:
        a = ((pc + 4) & ~3) + (h & 0xFF) * 4
        return "ldr r%d, [pc, #%d]  ; =%s" % ((h >> 8) & 7, (h & 0xFF) * 4, hx(u32(rom, a - ROM_BASE))), 2
    if (h & 0xFE00) in (0xB400, 0xBC00):
        rl = ["r%d" % i for i in range(8) if h & (1 << i)]
        if h & 0x100:
            rl.append("lr" if (h & 0xFE00) == 0xB400 else "pc")
        return "%s {%s}" % ("push" if (h & 0xFE00) == 0xB400 else "pop", ", ".join(rl)), 2
    if (h & 0xFF87) == 0x4700:
        return "bx %s" % reg((h >> 3) & 0xF), 2
    if (h & 0xE000) == 0x2000:
        return "%s r%d, #%d" % (["mov", "cmp", "add", "sub"][(h >> 11) & 3], (h >> 8) & 7, h & 0xFF), 2
    if (h & 0xF000) == 0xD000 and (h >> 8) & 0xF < 0xE:
        return "b%s %s" % (COND[(h >> 8) & 0xF], hx(pc + 4 + (sx(h & 0xFF, 8) << 1))), 2
    if (h & 0xFF00) == 0xDF00:
        return "swi 0x%X" % (h & 0xFF), 2
    if (h & 0xF800) == 0xE000:
        return "b %s" % hx(pc + 4 + (sx(h & 0x7FF, 11) << 1)), 2
    if (h & 0xE000) == 0x6000 or (h & 0xF000) == 0x8000:
        return "ldr/str (imm) 0x%04X" % h, 2
    return ".hword 0x%04X" % h, 2


def boot(rom):
    lines = []
    w0 = u32(rom, 0)
    txt, _ = arm_decode(rom, 0)
    lines.append("%s: %s" % (hx(ROM_BASE), txt))
    entry = None
    if (w0 >> 25) & 7 == 5:
        entry = 8 + (sx(w0 & 0xFFFFFF, 24) << 2)
    info = {"entry": ROM_BASE + entry if entry is not None else None, "main": None, "lines": lines}
    if entry is None:
        return info
    o = entry
    regs = {}
    bx_target = None
    for _ in range(24):
        txt, lit = arm_decode(rom, o)
        lines.append("%s: %s" % (hx(ROM_BASE + o), txt))
        w = u32(rom, o)
        if lit is not None:
            regs[(w >> 12) & 0xF] = lit
        if (w & 0x0FFFFFF0) == 0x012FFF10:
            r = w & 0xF
            if r in regs and bx_target is None:
                bx_target = regs[r]
        if (w >> 25) & 7 == 5 and (w >> 24) & 1 == 0 and (w >> 28) == 0xE:
            break  # unconditional b: end of crt0 loop
        o += 4
    info["main"] = bx_target
    if bx_target and ROM_BASE <= bx_target < ROM_BASE + len(rom):
        t = (bx_target & ~1) - ROM_BASE
        lines.append("-- main (%s mode) --" % ("Thumb" if bx_target & 1 else "ARM"))
        if bx_target & 1:
            for _ in range(20):
                txt, n = thumb_decode(rom, t)
                lines.append("%s: %s" % (hx(ROM_BASE + t), txt))
                t += n
        else:
            for _ in range(12):
                txt, _ = arm_decode(rom, t)
                lines.append("%s: %s" % (hx(ROM_BASE + t), txt))
                t += 4
    return info


# --------------------------------------------------------------------------- 6/7. literals

IO_NAMES = {
    0x04000000: "DISPCNT/IO base", 0x04000080: "SOUNDCNT_L", 0x04000082: "SOUNDCNT_H", 0x04000084: "SOUNDCNT_X",
    0x04000088: "SOUNDBIAS", 0x040000A0: "FIFO_A", 0x040000A4: "FIFO_B", 0x040000BC: "DMA1SAD",
    0x040000C8: "DMA2SAD", 0x040000C6: "DMA1CNT_H", 0x040000D2: "DMA2CNT_H", 0x040000D4: "DMA3SAD",
    0x04000100: "TM0CNT_L", 0x04000102: "TM0CNT_H", 0x04000104: "TM1CNT_L", 0x04000200: "IE",
    0x04000202: "IF", 0x04000204: "WAITCNT", 0x04000208: "IME", 0x04000300: "POSTFLG/HALTCNT",
    0x03007FFC: "IRQ handler ptr (BIOS)", 0x03007FF8: "BIOS IF mirror", 0x03007FF0: "MP2K SoundInfo ptr slot",
    0x03007FFA: "SoftReset flag", 0x03007F00: "sp_usr (std crt0)", 0x03007FA0: "sp_irq (std crt0)",
    0x03007FE0: "sp_svc (std crt0)", 0x03007E60: "sp_usr alt",
    0x68736D53: "'Smsh' MP2K SoundInfo ident", 0x68736D54: "'Tmsh' (Smsh+1, MP2K busy ident)",
    0x68736D55: "'Umsh'", 0x0E000000: "SRAM base", 0x0E005555: "Flash cmd addr 1",
    0x0E002AAA: "Flash cmd addr 2", 0x0D000000: "EEPROM", 0x080000A0: "header title",
    0x080000AC: "header game code", 0x080000B0: "header maker", 0x080000BC: "header version",
    0x080000C0: "crt0 / post-header", 0x08000000: "ROM base", 0x09FFFFFF: "end of WS0",
    0x0A000000: "WS1 base", 0x0C000000: "WS2 base", 0x080000C4: "crt0+4",
}


def literal_census(rom, used, lit_set):
    words = struct.unpack_from("<%dI" % (used // 4), rom, 0)
    c_all, c_lit = Counter(), Counter()
    sram_all = sram_lit = 0
    sram_vals = Counter()
    for i, w in enumerate(words):
        if w in IO_NAMES:
            c_all[w] += 1
            if i * 4 in lit_set:
                c_lit[w] += 1
        if 0x0E000000 <= w < 0x0E010000:
            sram_all += 1
            if i * 4 in lit_set:
                sram_lit += 1
                sram_vals[w] += 1
    return c_all, c_lit, sram_all, sram_lit, sram_vals


def arm_swis(rom, arm_ranges, used):
    ar = Counter()
    for s_, e in arm_ranges:
        for o in range(s_, min(e, used) - 3, 4):
            w = u32(rom, o)
            if (w & 0x0F000000) == 0x0F000000 and (w >> 28) == 0xE:
                ar[(w >> 16) & 0xFF] += 1
    return ar


def find_song_table(rom, used, songs):
    """Longest run of 8-byte {song header ptr, u16, u16} entries pointing at detected song headers,
    extended with the looser rule (ROM pointer, both u16 < 32). Returns (start, count) or None."""
    S = set(songs)
    best = (0, 0)
    o = 0
    while o < used - 8:
        if u32(rom, o) - ROM_BASE in S:
            e = o
            while e < used - 8 and u32(rom, e) - ROM_BASE in S:
                e += 8
            if (e - o) // 8 > best[0]:
                best = ((e - o) // 8, o)
            o = e
        else:
            o += 4
    if not best[0]:
        return None

    def loose(p):
        v, a, b_ = struct.unpack_from("<IHH", rom, p)
        return ROM_BASE <= v < ROM_BASE + used and a < 32 and b_ < 32
    s_ = best[1]
    while s_ >= 8 and loose(s_ - 8):
        s_ -= 8
    e = best[1]
    while e < used - 8 and loose(e):
        e += 8
    return s_, (e - s_) // 8, best[0]


def player_table_before(rom, start):
    """m4a gMPlayTable entries (12 bytes: RAM ptr, RAM ptr, u32) immediately before the song table."""
    n, p = 0, start - 12
    while p >= 0:
        a, b_, c = struct.unpack_from("<III", rom, p)
        if 0x02000000 <= a < 0x03008000 and 0x02000000 <= b_ < 0x03008000 and c < 0x10000:
            n += 1
            p -= 12
        else:
            break
    return n


# --------------------------------------------------------------------------- driver

def load_truth(path):
    s = set()
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                s.add(int(line, 16) - ROM_BASE)
    return s


def report(path, args, truths):
    rom = open(path, "rb").read()
    P = print
    P("=" * 78)
    P("ROM: %s" % path)
    P("=" * 78)
    h = header(rom)
    used, pad = used_size(rom)
    P("\n## 1. identity")
    P("size              %d bytes (%.2f MiB)" % (len(rom), len(rom) / KB / KB))
    P("CRC32             %08X" % (zlib.crc32(rom) & 0xFFFFFFFF))
    P("MD5               %s" % hashlib.md5(rom).hexdigest())
    P("SHA-1             %s" % hashlib.sha1(rom).hexdigest())
    P("SHA-256           %s" % hashlib.sha256(rom).hexdigest())
    P("entry word        %08X" % h["entry_word"])
    P("title             %r" % h["title"])
    P("game code         %s   maker %s   fixed(0x96)=%02X unit=%02X device=%02X version=%d" % (
        h["game_code"], h["maker"], h["fixed_96"], h["unit"], h["device"], h["version"]))
    P("complement        %02X (calculated %02X) %s" % (h["complement"], h["complement_calc"],
                                                     "OK" if h["complement"] == h["complement_calc"] else "MISMATCH"))
    P("logo crc32        %08X   reserved B5-BB zero: %s   BE-BF: %04X" % (h["logo_crc32"], h["reserved_b5_bb_zero"], h["reserved_be_bf"]))
    saves = [(m.start(), m.group().decode()) for m in SAVE_RE.finditer(rom)]
    P("save id strings   %s" % ", ".join("%s @%s" % (s, hx(ROM_BASE + o)) for o, s in saves))
    smsh = [m.start() for m in re.finditer(b"Smsh", rom)]
    P("'Smsh' count      %d (4-aligned %d)" % (len(smsh), sum(1 for o in smsh if o % 4 == 0)))
    st = strings(rom, used)
    P("keyword strings   %d (showing up to %d)" % (len(st), args.max_strings))
    for o, s in st[: args.max_strings]:
        P("   %s  %s" % (hx(ROM_BASE + o), s[:70].decode("ascii")))

    P("\n## 2. free space (runs of 0x00 / 0xFF >= %d bytes)" % args.min_run)
    P("used size         0x%X (%d bytes, %.3f MiB); trailing pad byte 0x%02X, %d bytes (%.1f KiB)" % (
        used, used, used / KB / KB, pad, len(rom) - used, (len(rom) - used) / KB))
    runs = pad_runs(rom, args.min_run)
    interior = [(s, n, b) for s, n, b in runs if s + n < len(rom)]
    tot = Counter()
    for s, n, b in runs:
        tot[b] += n
    P("runs              %d (0x00: %d bytes, 0xFF: %d bytes); interior (not touching end): %d, %d bytes" % (
        len(runs), tot[0], tot[0xFF], len(interior), sum(n for _, n, _ in interior)))
    for s, n, b in runs:
        tag = "END PAD" if s + n == len(rom) else "interior"
        P("   %s-%s  0x%06X (%6.1f KiB) fill %02X  %s" % (hx(ROM_BASE + s), hx(ROM_BASE + s + n - 1), n, n / KB, b, tag))

    P("\n## 3. code map")
    b = boot(rom)
    tb, ab = code_map(rom, used)
    thumb_r = blocks_to_ranges(tb, args.thumb_thr)
    P("heuristic Thumb-like 4 KiB blocks (score >= %.3f): %d blocks in %d ranges; first range %s-%s" % (
        args.thumb_thr, sum(1 for x in tb if x >= args.thumb_thr), len(thumb_r),
        hx(ROM_BASE + thumb_r[0][0]), hx(ROM_BASE + thumb_r[0][1])))
    # ARM: 256-byte blocks with >= 40 of 64 words carrying the AL condition, plus crt0
    arm_r = []
    for o in range(0, used - 255, 256):
        ws = struct.unpack_from("<64I", rom, o)
        if sum(1 for w in ws if (w >> 28) == 0xE) >= 40:
            arm_r.append((o, o + 256))
    if b["entry"]:
        arm_r.append((b["entry"] - ROM_BASE, b["entry"] - ROM_BASE + 0x40))
    arm_r = IntervalSet(arm_r).iv
    P("ARM-like 256-byte blocks (+crt0): %d ranges, %d bytes" % (len(arm_r), sum(e - s_ for s_, e in arm_r)))
    for s_, e in arm_r[:12]:
        P("   %s-%s  %d bytes" % (hx(ROM_BASE + s_), hx(ROM_BASE + e), e - s_))
    words_all = struct.unpack_from("<%dI" % (used // 4), rom, 0)
    odd_ptrs = [w - ROM_BASE for w in words_all if (w & 1) and ROM_BASE <= w < ROM_BASE + used]
    seeds = [b["main"] - 1 - ROM_BASE] if b["main"] and b["main"] & 1 else []
    d = Descent(rom, used, seeds, [v + ROM_BASE - ROM_BASE for v in odd_ptrs])
    lit = set(d.lits) | arm_pc_literals(rom, used, arm_r)
    codebytes = d.code
    for s_, e in arm_r:
        codebytes[s_:e] = b"\x01" * (e - s_)
    cr = d.ranges(gap=256)
    big = [r for r in cr if r[1] - r[0] >= 4096]
    P("Thumb recursive descent: %d functions, %d instruction bytes, %d ldr-pc literal words, %d switch-table words, %d bad BL" % (
        len(d.funcs), sum(d.code), len(d.lits), len(d.jt_words), d.bad_bl))
    P("   code hull %s-%s; %d ranges (gap<256 merged), %d of them >= 4 KiB:" % (
        hx(ROM_BASE + cr[0][0]), hx(ROM_BASE + cr[-1][1]), len(cr), len(big)))
    for s_, e in big[:20]:
        P("      %s-%s  %6.1f KiB" % (hx(ROM_BASE + s_), hx(ROM_BASE + e), (e - s_) / KB))
    cov = [sum(d.code[i:i + 4096]) / 4096 for i in range(0, used, 4096)]
    last = 0
    while last + 4 < len(cov) and any(c > 0.3 for c in cov[last + 1:last + 5]):
        last += 1
    main_end = (last + 1) * 4096
    while main_end > 0 and not d.code[main_end - 1]:
        main_end -= 1
    P("   main code block (ends before 4 consecutive 4 KiB blocks with < 30%% descent coverage): %s-%s (%.1f KiB), coverage %.1f%%" % (
        hx(ROM_BASE), hx(ROM_BASE + main_end), main_end / KB, 100.0 * sum(d.code[:main_end]) / main_end))
    P("   reached code bytes beyond it: %d in %d functions (true outliers or false seeds)" % (
        sum(d.code[main_end:]), sum(1 for f in d.funcs if f >= main_end)))

    P("\n## 4. pointer census (values in [0x08000000, 0x%08X))" % (ROM_BASE + used))
    truth = truths.get(h["game_code"])
    pcres, songs = pointer_census(rom, used, codebytes, lit, d.funcs, truth)
    pcres["cand_located_in_main_code_block"] = sum(
        1 for i in range(main_end // 4) if ROM_BASE <= words_all[i] < ROM_BASE + used)
    pcres["cand_that_are_switch_table_words"] = sum(
        1 for o in d.jt_words if ROM_BASE <= u32(rom, o) < ROM_BASE + used)
    for k, v in pcres.items():
        if k != "truth":
            P("   %-30s %s" % (k, v))
    if truth is not None:
        P("   -- validation against truth list (%s) --" % h["game_code"])
        for k, v in pcres["truth"].items():
            P("   %-30s %s" % (k, v))

    P("\n## 5. boot path")
    for line in b["lines"]:
        P("   " + line)

    P("\n## 6. sound fingerprint")
    c_all, c_lit, sram_all, sram_lit, sram_vals = literal_census(rom, used, lit)
    for w, nm in ((0x68736D53, "Smsh ident"), (0x03007FF0, "SOUND_INFO_PTR slot"), (0x00044940, "280896 cycles/frame"),
                  (0x84400004, "FIFO DMA restart ctl"), (0x040000A0, "FIFO_A"), (0x040000A4, "FIFO_B")):
        lits_n = sum(1 for o in lit if o + 4 <= used and u32(rom, o) == w)
        P("   literal %s (%s): %d" % (hx(w), nm, lits_n))
    st = find_song_table(rom, used, songs)
    if st:
        s_, cnt_, strict_n = st
        refs = sum(1 for o in lit if o + 4 <= used and u32(rom, o) == ROM_BASE + s_)
        P("   MP2K-style song table %s: %d entries (%d with strictly verified headers); ldr-pc refs to start: %d" % (
            hx(ROM_BASE + s_), cnt_, strict_n, refs))
        P("   MusicPlayer table entries (12 B, RAM ptrs) directly before it: %d" % player_table_before(rom, s_))

    P("\n## 7. misc literal census (ldr-pc literal words only, plus all aligned words)")
    for w in sorted(IO_NAMES):
        if c_all[w]:
            P("   %s %-32s all=%-5d lit=%d" % (hx(w), IO_NAMES[w], c_all[w], c_lit[w]))
    P("   SRAM-range words [0x0E000000,0x0E010000): all aligned=%d, ldr-pc literals=%d, distinct literal values=%d" % (
        sram_all, sram_lit, len(sram_vals)))
    for v, n_ in sram_vals.most_common(12):
        P("      %s x%d" % (hx(v), n_))
    hdr = sorted((o, u32(rom, o)) for o in lit if o + 4 <= used and ROM_BASE <= u32(rom, o) < ROM_BASE + 0xC0)
    P("   literals pointing into the header [0x08000000,0x080000C0): %s" % ", ".join("%s->%s" % (hx(ROM_BASE + o), hx(v)) for o, v in hdr))
    P("   Thumb SWI (reached code only): %s" % ", ".join("0x%02X:%d" % kv for kv in sorted(d.swis.items())))
    P("   ARM SWI (ARM ranges): %s" % ", ".join("0x%02X:%d" % kv for kv in sorted(arm_swis(rom, arm_r, used).items())))
    P("")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("roms", nargs="+")
    ap.add_argument("--truth", action="append", default=[], metavar="CODE=FILE",
                    help="known pointer-site list (hex addresses, one per line) for the ROM with this game code")
    ap.add_argument("--min-run", type=int, default=4096)
    ap.add_argument("--max-strings", type=int, default=40)
    ap.add_argument("--thumb-thr", type=float, default=0.02)
    args = ap.parse_args()
    truths = {}
    for t in args.truth:
        code, _, path = t.partition("=")
        truths[code] = load_truth(path)
    for p in args.roms:
        report(p, args, truths)


if __name__ == "__main__":
    sys.exit(main())
