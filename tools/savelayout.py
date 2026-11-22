#!/usr/bin/env python3
"""The shared save-chip layout (layout.json "save"): rows, owners, the Aria window and the kernel directory.

Library use:
    import savelayout
    S = savelayout.load()
    S.owner(0x4A10)                -> "aria"
    S.ranges("fusion")             -> [(0x0000, 0x0100), (0x0200, 0x4A00), ...]   merged, half-open
    S.aria_to_chip(0x0010)         -> 0x4A10   (None for an Aria offset outside its window)
    S.parse_directory(chip_bytes)  -> (chosen record or None, primary or None, backup or None)
    S.recover(chip_bytes)          -> the chip after the kernel's power-on recovery of an interrupted commit
    S.checkpoint(chip_bytes, f)    -> what file f's checkpoint is (record fields and the committed bytes)
    S.hero_view(chip_bytes, f)     -> who the hero of file f is and both hero records, as the kernel reads them

Command line:
    python3 tools/savelayout.py show            # the row table
    python3 tools/savelayout.py dir FILE.sav    # decode both directory copies of a 32 KiB chip image
    python3 tools/savelayout.py heroes FILE.sav # decode both files' shared blocks (who the hero is, the records)

The build turns this section into aof_save_layout.h and aof_save_layout.inc (header()) for the kernel unit. The
directory format here and in src/kernel/save.c must agree; tools/tests/test_save.py checks the Python side and the
emulator checks save-directory and save-checkpoint check the kernel against it. The record is format 2 (layout
version 2; docs/design/m1-front-end.md, "The directory"); a version-1 record (yesterday's images) is not valid.
"""
import json
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout  # noqa: E402

OWNERS = ("fusion", "aria", "kernel", "unused")
ENGINES = ("fusion", "aria")          # engine index 0, 1 (bit 1 << engine in the per-file bytes)
# Directory record, format 2 (docs/design/m1-front-end.md, "The directory"). Little-endian.
#   magic, version, size, seq, active, files, pending, reserved0, live[2], flags[2], committed[2], reserved1,
#   saves[2], sum
REC_FMT = "<IHHIBBBBBBBBBBHHHI"
REC_SIZE = struct.calcsize(REC_FMT)   # 32
SUM_SALT = 0x5AA5C33C
LIVE_FUSION, LIVE_ARIA = 1, 2         # bit (1 << engine) of a file's live and committed bytes
SHARED = 4                            # bit 2 of the same bytes: the shared block's copy (docs/design/m3-hero-kernel.md)
HEROES = ("samus", "soma")            # hero 0, 1 (each the native hero of engine 0, 1)
HERO_FLAG_VALID = (1, 2)              # hero-state byte 2: bit 0 Samus's record valid, bit 1 Soma's
FOREIGN_FLAG_VALID = 4                # --one-pool images: bit 2 the foreign record valid (m14-foreign-items.md)
SB_HDR_FMT = "<IIHHI"                 # crc32 of 0x04..used, magic, version, used, seq (then 16 reserved bytes, 0)
WRITER_KERNEL = 0xFF                  # hero-state byte 1 (engine that wrote the block): 0 Fusion, 1 Aria, 0xFF kernel
FILE_ADVENTURE, FILE_CHECKPOINT, FILE_CK_ARIA = 1, 2, 4   # a file's flags byte
FILE_SUSPEND, FILE_SU_ARIA = 8, 0x10                      # a one-shot suspend, and the engine it was made in (m5 39)
PENDING_ROLLBACK, PENDING_FORWARD = 1, 2                  # pending byte: phase in bits 0-1, file bit 2, engine bit 3


def pending_byte(phase, file, engine):
    return phase | (file << 2) | (engine << 3)


def pending_parts(p):
    """(phase, file, engine) of a pending byte; phase 0 = nothing pending."""
    return p & 3, (p >> 2) & 1, (p >> 3) & 1


def _int(v):
    return int(v, 0) if isinstance(v, str) else int(v)


class SaveLayout:
    def __init__(self, data, one_pool=False):
        self.raw = data
        self.chip_base = _int(data["chip_base"])
        self.chip_size = _int(data["chip_size"])
        self.version = int(data["layout_version"])
        self.files = int(data["files"])
        d = data["directory"]
        self.dir_primary, self.dir_backup = _int(d["primary"]), _int(d["backup"])
        self.dir_size, self.dir_magic = _int(d["record_size"]), _int(d["magic"])
        w = data["aria_window"]
        self.aria_base = _int(w["base"])
        self.aria_mapped = [(_int(a), _int(b)) for a, b in w["mapped"]]
        self.rows = [dict(r, start=_int(r["start"]), end=_int(r["end"])) for r in data["rows"]]
        sl = data["slots"]
        self.slot_size = {e: _int(sl[e]["size"]) for e in ENGINES}
        self.committed_slots = {e: [_int(x) for x in sl[e]["committed"]] for e in ENGINES}
        self.live_slots = {e: [_int(x) for x in sl[e]["live"]] for e in ENGINES}
        self.aria_lock = _int(sl["aria"]["lock_byte"])
        sb = data["shared_block"]
        self.sb_committed = [_int(x) for x in sb["committed"]]
        self.sb_live = [_int(x) for x in sb["live"]]
        self.sb_row, self.sb_used = _int(sb["row_size"]), _int(sb["used"])
        self.sb_magic, self.sb_version = _int(sb["magic"]), int(sb["version"])
        self.sb_state = _int(sb["hero_state"])
        self.sb_records = {h: (_int(sb["records"][h][0]), _int(sb["records"][h][1])) for h in HEROES}
        # m14 (docs/design/m14-foreign-items.md): an image built with --one-pool has a version 2 block whose used part
        # also holds the foreign record (id 2 to the kernel, valid bit FOREIGN_FLAG_VALID). The model of such an
        # image is load(one_pool=True); every other image's is the default.
        # Round R2 (lane D, R2-ram.md): version 3 adds two rows without a valid flag (all zero = nothing): drops_taken
        # (a bit per drop slot, docs/design/m14-drops.md) and world (lanes GA and GF's flags; byte 0: bit 0 Graham
        # defeated, bit 1 the destruct sequence begun, bit 2 the ship has flown to the castle after the Omega, bit 3
        # the mimic beaten; kernel_world_flags / kernel_world_set). One copy kept by the integration (R2 batch 1).
        op = sb.get("one_pool")
        self.sb_one_pool = None if op is None else (int(op["version"]), _int(op["used"]),
                                                    (_int(op["foreign"][0]), _int(op["foreign"][1])))
        self.sb_one_pool_rows = {}
        for k in ("drops_taken", "world"):
            if op is not None and k in op:
                self.sb_one_pool_rows[k] = (_int(op[k][0]), _int(op[k][1]))
        self.one_pool = bool(one_pool)
        self.sb_foreign = None
        self.sb_drops = self.sb_world = None
        if one_pool:
            if op is None:
                raise ValueError("shared_block has no one_pool part")
            self.sb_version, self.sb_used, self.sb_foreign = self.sb_one_pool
            self.sb_drops = self.sb_one_pool_rows.get("drops_taken")
            self.sb_world = self.sb_one_pool_rows.get("world")
        self.check()

    def check(self):
        prev = 0
        for r in self.rows:
            if r["start"] != prev or r["end"] <= r["start"]:
                raise ValueError("save rows must tile the chip in order; gap or overlap at 0x%04X" % r["start"])
            if r["owner"] not in OWNERS:
                raise ValueError("save row 0x%04X: unknown owner %r" % (r["start"], r["owner"]))
            prev = r["end"]
        if prev != self.chip_size:
            raise ValueError("save rows end at 0x%04X, not at the chip size" % prev)
        if self.dir_size != REC_SIZE:
            raise ValueError("directory record_size must be %d" % REC_SIZE)
        for off in (self.dir_primary, self.dir_backup):
            if self.owner(off) != "kernel" or self.owner(off + REC_SIZE - 1) != "kernel":
                raise ValueError("directory copy at 0x%04X is not in a kernel row" % off)
        for a, b in self.aria_mapped:
            for o in range(a, b):
                if self.owner(self.aria_base + o) != "aria":
                    raise ValueError("Aria offset 0x%04X maps to chip 0x%04X, not an Aria row" % (o, self.aria_base + o))
        aria_rows = sum(r["end"] - r["start"] for r in self.rows if r["owner"] == "aria")
        if aria_rows != sum(b - a for a, b in self.aria_mapped):
            raise ValueError("every Aria row must be reachable through the Aria window")
        for e in ENGINES:
            slots = self.committed_slots[e] + self.live_slots[e]
            if len(self.committed_slots[e]) != self.files or len(self.live_slots[e]) != self.files:
                raise ValueError("slots.%s: one committed and one live slot per file" % e)
            for a in slots:
                for o in (a, a + self.slot_size[e] - 1):
                    if self.owner(o) != e:
                        raise ValueError("slots.%s: slot at 0x%04X is not inside %s's rows" % (e, a, e))
            spans = sorted((a, a + self.slot_size[e]) for a in slots)
            if any(spans[i][1] > spans[i + 1][0] for i in range(len(spans) - 1)):
                raise ValueError("slots.%s: slots overlap" % e)
        for a in self.sb_committed + self.sb_live:
            for o in range(a, a + self.sb_row):
                if self.owner(o) != "kernel":
                    raise ValueError("shared_block: row at 0x%04X is not inside kernel rows" % a)
        if len(self.sb_committed) != self.files or len(self.sb_live) != self.files:
            raise ValueError("shared_block: one committed and one live row per file")
        ends = [self.sb_state + 0x20] + [o + n for o, n in self.sb_records.values()]
        if self.sb_foreign:
            ends.append(sum(self.sb_foreign))
            if any(o < sum(self.sb_foreign) and self.sb_foreign[0] < o + n for o, n in self.sb_records.values()):
                raise ValueError("shared_block: the foreign record overlaps a hero record")
        parts = sorted(list(self.sb_records.values()) + [(self.sb_state, 0x20)]
                       + [p for p in (self.sb_foreign, self.sb_drops, self.sb_world) if p])
        for (a, n), (b, _) in zip(parts, parts[1:]):
            if a + n > b:
                raise ValueError("shared_block: parts overlap at 0x%X" % b)
        ends += [o + n for o, n in parts]
        if self.sb_state < 0x20 or max(ends) > self.sb_used or self.sb_used > self.sb_row or self.sb_used % 4:
            raise ValueError("shared_block: parts do not fit the used size, or the used size the row")
        if self.aria_lock != self.committed_slots["aria"][0]:
            raise ValueError("slots.aria.lock_byte must be the first byte of file 1's committed slot (Aria offset 0x10)")

    def owner(self, off):
        for r in self.rows:
            if r["start"] <= off < r["end"]:
                return r["owner"]
        return None

    def row(self, off):
        for r in self.rows:
            if r["start"] <= off < r["end"]:
                return r
        return None

    def ranges(self, owner):
        """Merged half-open chip ranges of one owner."""
        out = []
        for r in self.rows:
            if r["owner"] != owner:
                continue
            if out and out[-1][1] == r["start"]:
                out[-1] = (out[-1][0], r["end"])
            else:
                out.append((r["start"], r["end"]))
        return out

    def slot(self, engine, file, live):
        """(chip offset, size) of an engine's committed or live copy of a file; engine is 0/1 or a name."""
        e = ENGINES[engine] if isinstance(engine, int) else engine
        return (self.live_slots if live else self.committed_slots)[e][file], self.slot_size[e]

    def copy_targets(self):
        """Chip offsets a kernel-copy store may land on: every slot of both games (and Aria's lock byte, which is
        the first byte of file 1's committed slot)."""
        out = set()
        for e in ENGINES:
            for a in self.committed_slots[e] + self.live_slots[e]:
                out.update(range(a, a + self.slot_size[e]))
        out.add(self.aria_lock)
        return out

    def aria_to_chip(self, o):
        for a, b in self.aria_mapped:
            if a <= o < b:
                return self.aria_base + o
        return None

    # ---------------------------------------------------------------- the directory record

    def pack_directory(self, seq, active=0, live=(0, 0), flags=(0, 0), committed=(0, 0), saves=(0, 0), pending=0,
                       heroes=0, shared_live=(0, 0), shared_committed=(0, 0)):
        """live and committed are the per-file bytes (the engines' bits; bit 2 may be given here too); shared_live and
        shared_committed (0/1 per file) add bit 2."""
        lv = [live[f] | (SHARED if shared_live[f] else 0) for f in (0, 1)]
        cm = [committed[f] | (SHARED if shared_committed[f] else 0) for f in (0, 1)]
        body = struct.pack(REC_FMT, self.dir_magic, self.version, REC_SIZE, seq & 0xFFFFFFFF, active, self.files,
                           pending, heroes, lv[0], lv[1], flags[0], flags[1], cm[0], cm[1], 0,
                           saves[0], saves[1], 0)
        return body[:-4] + struct.pack("<I", checksum(body))

    def unpack_directory(self, rec):
        """A dict for a valid record, or None (wrong magic, version, size, file count or checksum).
        Keys: seq, active, live [2], flags [2], committed [2], saves [2], pending, heroes (byte 0x0F: file f's hero
        chosen at New in bits 4f..4f+3, as hero + 1; 0 = not recorded), shared_live [2], shared_committed [2].
        live and committed hold the engines' bits only (bit 1 << engine), as before the shared block; bit 2 of the
        same bytes (the shared block's copy, docs/design/m3-hero-kernel.md) is reported as shared_live and
        shared_committed (0 or 1 per file)."""
        if len(rec) < REC_SIZE:
            return None
        rec = bytes(rec[:REC_SIZE])
        (magic, ver, size, seq, active, files, pending, heroes, l0, l1, f0, f1, c0, c1, _, s0, s1,
         s) = struct.unpack(REC_FMT, rec)
        if (magic != self.dir_magic or ver != self.version or size != REC_SIZE or files != self.files
                or active >= self.files or s != checksum(rec)):
            return None
        return {"seq": seq, "active": active, "live": [l0 & 3, l1 & 3], "flags": [f0, f1], "committed": [c0 & 3, c1 & 3],
                "saves": [s0, s1], "pending": pending, "heroes": heroes,
                "shared_live": [l0 >> 2 & 1, l1 >> 2 & 1], "shared_committed": [c0 >> 2 & 1, c1 >> 2 & 1]}

    def parse_directory(self, chip):
        """(chosen record or None, primary or None, backup or None). The kernel uses the valid copy with the higher
        sequence number (wrap-around compare); on a tie the primary."""
        p = self.unpack_directory(chip[self.dir_primary:self.dir_primary + REC_SIZE])
        b = self.unpack_directory(chip[self.dir_backup:self.dir_backup + REC_SIZE])
        if p and b:
            best = b if seq_newer(b["seq"], p["seq"]) else p
        else:
            best = p or b
        return best, p, b

    # ---------------------------------------------------------------- the kernel's commit and recovery, as a model

    def copy_slot(self, chip, engine, file, to_live):
        """What the kernel's slot copy (src/kernel/save.c copy_slot) leaves on `chip` (a bytearray): engine's
        committed copy of `file` to its live copy (to_live) or back. For Aria, the lock bit of the destination slot
        in the lock byte is set and cleared around the copy, and the first byte copied is the source's first byte as
        it was before the lock, exactly as Aria's own load-then-save of that slot would leave them."""
        src, n = self.slot(engine, file, not to_live)
        dst, _ = self.slot(engine, file, to_live)
        first = chip[src]
        if ENGINES[engine] == "aria":
            dslot = (dst - self.aria_lock) // n
            chip[self.aria_lock] |= 1 << dslot
        chip[dst] = first
        chip[dst + 1:dst + n] = chip[src + 1:src + n]
        if ENGINES[engine] == "aria":
            chip[self.aria_lock] &= ~(1 << dslot) & 0xFF
        return chip

    def recover(self, chip):
        """The chip after the kernel's recovery (src/kernel/save.c ksave_recover) of an interrupted commit: a
        pending roll-back copies the saving engine's live copy (its backup of the old committed copy) back over its
        committed copy; a pending roll-forward copies the other engine's live copy over its committed copy; then the
        record is written again without the pending mark (sequence + 1, the other copy first). Returns a new
        bytearray; a chip with no valid record or nothing pending is returned unchanged."""
        chip = bytearray(chip)
        best, p, b = self.parse_directory(chip)
        if not best or not best["pending"]:
            return chip
        phase, f, x = pending_parts(best["pending"])
        if phase == PENDING_ROLLBACK and best["committed"][f] & (1 << x):
            self.copy_slot(chip, x, f, False)
        elif phase == PENDING_FORWARD:
            if best["committed"][f] & (1 << (1 - x)):
                self.copy_slot(chip, 1 - x, f, False)
            if best["shared_committed"][f] and best["shared_live"][f]:
                self.copy_shared(chip, f, False)
        self.write_directory(chip, dict(best, pending=0), from_backup=bool(b and (not p or seq_newer(b["seq"], p["seq"]))),
                             primary_ok=p is not None, backup_ok=b is not None)
        return chip

    def write_directory(self, chip, rec, from_backup, primary_ok, backup_ok):
        """dir_put: sequence + 1, the copy not in use first (both in order when neither was valid)."""
        new = self.pack_directory(rec["seq"] + 1, rec["active"], rec["live"], rec["flags"], rec["committed"],
                                  rec["saves"], rec["pending"], rec.get("heroes", 0), rec.get("shared_live", (0, 0)),
                                  rec.get("shared_committed", (0, 0)))
        first, second = (self.dir_primary, self.dir_backup) if from_backup else (self.dir_backup, self.dir_primary)
        if not (primary_ok or backup_ok):
            first, second = self.dir_primary, self.dir_backup
        for o in (first, second):
            chip[o:o + REC_SIZE] = new
        return chip

    def checkpoint(self, chip, f, mask_lock_bits=True):
        """File f's checkpoint as a power-on would use it, after recovery: (flags, committed bits, saves, and the
        bytes of every committed copy the record names), or None without a valid record. With mask_lock_bits, the
        lock bits of the other Aria slots (bits 1-3 of the lock byte, which is also the first byte of file 1's Aria
        committed copy) are ignored: Aria's own slot writes set and clear them there."""
        chip = self.recover(chip)
        best = self.parse_directory(chip)[0]
        if not best:
            return None
        out = {"flags": best["flags"][f], "committed": best["committed"][f], "saves": best["saves"][f], "bytes": {}}
        for e in range(2):
            if best["committed"][f] & (1 << e):
                a, n = self.slot(e, f, False)
                data = bytearray(chip[a:a + n])
                if mask_lock_bits and a == self.aria_lock:
                    data[0] &= 0xF1
                out["bytes"][ENGINES[e]] = bytes(data)
        if best["shared_committed"][f]:
            a = self.sb_committed[f]
            out["bytes"]["shared"] = bytes(chip[a:a + self.sb_used])
        return out

    # ---------------------------------------------------------------- the shared block (who the hero is)

    def shared_row(self, f, live):
        return (self.sb_live if live else self.sb_committed)[f]

    def copy_shared(self, chip, f, to_live):
        """The kernel's shared-block copy (src/kernel/save.c copy_shared): the used part of file f's committed row to
        its live row (to_live) or back."""
        src, dst = self.shared_row(f, not to_live), self.shared_row(f, to_live)
        chip[dst:dst + self.sb_used] = chip[src:src + self.sb_used]
        return chip

    def pack_shared(self, active, flags=0, seq=0, writer=WRITER_KERNEL, records=None):
        """A block of `used` bytes: header (CRC-32 over 0x04..used), hero state, the records (bytes or None)."""
        body = bytearray(self.sb_used)
        body[self.sb_state] = active
        body[self.sb_state + 1] = writer
        body[self.sb_state + 2] = flags
        rows = {"foreign": self.sb_foreign, "drops_taken": self.sb_drops, "world": self.sb_world}
        for h, data in (records or {}).items():
            o, n = rows[h] if h in rows else self.sb_records[h]
            body[o:o + n] = bytes(data)[:n].ljust(n, b"\0")
        body[0:16] = struct.pack(SB_HDR_FMT, 0, self.sb_magic, self.sb_version, self.sb_used, seq & 0xFFFFFFFF)
        body[0:4] = struct.pack("<I", zlib.crc32(bytes(body[4:])) & 0xFFFFFFFF)
        return bytes(body)

    def unpack_shared(self, block):
        """A dict for a valid block (magic, version, used size, CRC), else None. Keys: seq, active, writer, flags,
        records {hero: bytes}, valid {hero: bool}."""
        block = bytes(block[:self.sb_used])
        if len(block) < self.sb_used:
            return None
        crc, magic, ver, used, seq = struct.unpack_from(SB_HDR_FMT, block)
        if (magic != self.sb_magic or ver != self.sb_version or used != self.sb_used
                or crc != zlib.crc32(block[4:]) & 0xFFFFFFFF or block[self.sb_state] > 1):
            return None
        st = block[self.sb_state:self.sb_state + 0x20]
        out = {"seq": seq, "active": st[0], "writer": st[1], "flags": st[2],
               "valid": {h: bool(st[2] & HERO_FLAG_VALID[i]) for i, h in enumerate(HEROES)},
               "records": {h: block[o:o + n] for h, (o, n) in self.sb_records.items()}}
        if self.sb_foreign:
            o, n = self.sb_foreign
            out["valid"]["foreign"] = bool(st[2] & FOREIGN_FLAG_VALID)
            out["records"]["foreign"] = block[o:o + n]
        for k, p in (("drops_taken", self.sb_drops), ("world", self.sb_world)):
            if p:
                out[k] = block[p[0]:p[0] + p[1]]
        return out

    def world_flags(self, chip, f):
        """World flags byte 0 of file f as kernel_world_flags reads it (the block hero_view picks), or 0 with no block
        or no world row (images without --one-pool)."""
        if not self.sb_world:
            return 0
        v = self.hero_view(chip, f)
        if v["source"] == "none":
            return 0
        a = self.shared_row(f, v["source"] == "live")
        return self.unpack_shared(chip[a:a + self.sb_used])["world"][0]

    def set_world_flags(self, chip, f, bits):
        """A copy of chip with bits ORed into file f's live block's world byte 0 and the block resealed (its CRC), as
        kernel_world_set leaves it when the live block is already valid; for checks that stand in for another lane's
        writer. Needs a valid live block."""
        chip = bytearray(chip)
        a = self.shared_row(f, True)
        if not self.sb_world or self.unpack_shared(chip[a:a + self.sb_used]) is None:
            raise ValueError("no valid live block with a world row in file %d" % (f + 1))
        chip[a + self.sb_world[0]] |= bits & 0xFF
        chip[a:a + 4] = struct.pack("<I", zlib.crc32(bytes(chip[a + 4:a + self.sb_used])) & 0xFFFFFFFF)
        return bytes(chip)

    def hero_view(self, chip, f, default_hero=0):
        """What the kernel's hero calls read for file f (src/kernel/save.c sb_source): the live block if directory
        bit 2 says it is valid and it checks; else the committed block, the same way; else no block, and the hero is
        the one recorded at New in the directory (byte 0x0F), else default_hero. Returns {"source": "live" |
        "committed" | "none", "active": hero, "valid": {hero: bool}, "records": {hero: bytes, only valid ones}}."""
        best = self.parse_directory(chip)[0]
        if best:
            for src, live in (("live", True), ("committed", False)):
                if (best["shared_live"] if live else best["shared_committed"])[f]:
                    a = self.shared_row(f, live)
                    b = self.unpack_shared(chip[a:a + self.sb_used])
                    if b:
                        return {"source": src, "active": b["active"], "valid": b["valid"],
                                "records": {h: b["records"][h] for h in HEROES if b["valid"][h]}}
            nib = (best.get("heroes", 0) >> (4 * f)) & 0xF
            if nib in (1, 2):
                default_hero = nib - 1
        return {"source": "none", "active": default_hero, "valid": {h: False for h in HEROES}, "records": {}}

    # ---------------------------------------------------------------- generated header for the kernel

    def header(self, asm=False):
        defs = [("AOF_SAVE_CHIP", self.chip_base), ("AOF_SAVE_CHIP_SIZE", self.chip_size),
                ("AOF_SAVE_VERSION", self.version), ("AOF_SAVE_FILES", self.files),
                ("AOF_SAVE_DIR_PRIMARY", self.dir_primary), ("AOF_SAVE_DIR_BACKUP", self.dir_backup),
                ("AOF_SAVE_DIR_SIZE", REC_SIZE), ("AOF_SAVE_DIR_MAGIC", self.dir_magic),
                ("AOF_SAVE_DIR_SUM_SALT", SUM_SALT), ("AOF_SAVE_ARIA_BASE", self.aria_base)]
        for e, tag in (("fusion", "FUSION"), ("aria", "ARIA")):
            for f in range(self.files):
                defs.append(("AOF_SAVE_%s_COMMITTED_%d" % (tag, f), self.committed_slots[e][f]))
                defs.append(("AOF_SAVE_%s_LIVE_%d" % (tag, f), self.live_slots[e][f]))
            defs.append(("AOF_SAVE_%s_SLOT_SIZE" % tag, self.slot_size[e]))
        defs.append(("AOF_SAVE_ARIA_LOCK", self.aria_lock))
        for f in range(self.files):
            defs.append(("AOF_SAVE_SHARED_COMMITTED_%d" % f, self.sb_committed[f]))
            defs.append(("AOF_SAVE_SHARED_LIVE_%d" % f, self.sb_live[f]))
        defs += [("AOF_SAVE_SHARED_USED", self.sb_used), ("AOF_SAVE_SHARED_MAGIC", self.sb_magic),
                 ("AOF_SAVE_SHARED_VERSION", self.sb_version), ("AOF_SAVE_SHARED_STATE", self.sb_state)]
        for h in HEROES:
            defs.append(("AOF_SAVE_SHARED_%s_OFF" % h.upper(), self.sb_records[h][0]))
            defs.append(("AOF_SAVE_SHARED_%s_SIZE" % h.upper(), self.sb_records[h][1]))
        if self.sb_one_pool:                # m14: the --one-pool block (save.c picks it under AOF_ONE_POOL)
            v, u, (fo, fn) = self.sb_one_pool
            defs += [("AOF_SAVE_SHARED_VERSION_ONE_POOL", v), ("AOF_SAVE_SHARED_USED_ONE_POOL", u),
                     ("AOF_SAVE_SHARED_FOREIGN_OFF", fo), ("AOF_SAVE_SHARED_FOREIGN_SIZE", fn)]
            for k, tag in (("drops_taken", "DROPS"), ("world", "WORLD")):    # R2: block version 3 (R2-ram.md)
                if k in self.sb_one_pool_rows:
                    o, n = self.sb_one_pool_rows[k]
                    defs += [("AOF_SAVE_SHARED_%s_OFF" % tag, o), ("AOF_SAVE_SHARED_%s_SIZE" % tag, n)]
        fus = self.ranges("fusion")
        defs.append(("AOF_SAVE_FUSION_RANGES", len(fus)))
        defs.append(("AOF_SAVE_ARIA_RANGES", len(self.aria_mapped)))
        if asm:
            lines = ["@ Generated by tools/build_combined.py from layout.json \"save\". Do not edit."]
            lines += [".equ %s, 0x%X" % kv for kv in defs]
            return "\n".join(lines) + "\n"
        lines = ["/* Generated by tools/build_combined.py from layout.json \"save\". Do not edit. */",
                 "#ifndef AOF_SAVE_LAYOUT_H", "#define AOF_SAVE_LAYOUT_H"]
        lines += ["#define %s 0x%Xu" % kv for kv in defs]
        lines.append("/* Fusion's rows, merged, as {start, end} chip offsets (half-open). */")
        lines.append("#define AOF_SAVE_FUSION_RANGE_LIST " + ", ".join("{0x%04Xu, 0x%04Xu}" % r for r in fus))
        lines.append("/* Aria offsets mapped to chip offset AOF_SAVE_ARIA_BASE + o (half-open). */")
        lines.append("#define AOF_SAVE_ARIA_RANGE_LIST " + ", ".join("{0x%04Xu, 0x%04Xu}" % r
                                                                      for r in self.aria_mapped))
        lines.append("#endif")
        return "\n".join(lines) + "\n"


def seq_newer(a, b):
    """True if sequence number a is newer than b (32-bit wrap-around)."""
    return 0 < ((a - b) & 0xFFFFFFFF) < 0x80000000


def checksum(rec):
    """Sum of the first seven little-endian words, XOR the salt."""
    return (sum(struct.unpack_from("<7I", rec)) ^ SUM_SALT) & 0xFFFFFFFF


def load(path=layout.MANIFEST, one_pool=False):
    with open(path, encoding="utf-8") as f:
        return SaveLayout(json.load(f)["save"], one_pool=one_pool)


def main(argv):
    S = load()
    if argv[:1] == ["show"]:
        for r in S.rows:
            print("0x%04X-0x%04X  %-6s  0x%04X  %s" % (r["start"], r["end"] - 1, r["owner"], r["end"] - r["start"],
                                                      r["name"]))
        for o in OWNERS:
            print("%-6s %d bytes" % (o, sum(b - a for a, b in S.ranges(o))))
        return 0
    if len(argv) == 2 and argv[0] == "dir":
        with open(argv[1], "rb") as f:
            chip = f.read()
        best, p, b = S.parse_directory(chip)
        print(json.dumps({"chosen": best, "primary": p, "backup": b}, indent=1))
        return 0
    if len(argv) == 2 and argv[0] == "heroes":
        with open(argv[1], "rb") as f:
            chip = f.read()
        out = {}
        for fi in range(S.files):
            v = S.hero_view(chip, fi)
            v["records"] = {h: r.hex() for h, r in v["records"].items()}
            v["active"] = HEROES[v["active"]]
            out["file %d" % (fi + 1)] = v
        print(json.dumps(out, indent=1))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
