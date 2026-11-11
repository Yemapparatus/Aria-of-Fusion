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

Command line:
    python3 tools/savelayout.py show            # the row table
    python3 tools/savelayout.py dir FILE.sav    # decode both directory copies of a 32 KiB chip image

The build turns this section into aof_save_layout.h and aof_save_layout.inc (header()) for the kernel unit. The
directory format here and in src/kernel/save.c must agree; tools/tests/test_save.py checks the Python side and the
emulator checks save-directory and save-checkpoint check the kernel against it. The record is format 2 (layout
version 2; docs/design/m1-front-end.md, "The directory"); a version-1 record (yesterday's images) is not valid.
"""
import json
import os
import struct
import sys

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
FILE_ADVENTURE, FILE_CHECKPOINT, FILE_CK_ARIA = 1, 2, 4   # a file's flags byte
PENDING_ROLLBACK, PENDING_FORWARD = 1, 2                  # pending byte: phase in bits 0-1, file bit 2, engine bit 3


def pending_byte(phase, file, engine):
    return phase | (file << 2) | (engine << 3)


def pending_parts(p):
    """(phase, file, engine) of a pending byte; phase 0 = nothing pending."""
    return p & 3, (p >> 2) & 1, (p >> 3) & 1


def _int(v):
    return int(v, 0) if isinstance(v, str) else int(v)


class SaveLayout:
    def __init__(self, data):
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

    def pack_directory(self, seq, active=0, live=(0, 0), flags=(0, 0), committed=(0, 0), saves=(0, 0), pending=0):
        body = struct.pack(REC_FMT, self.dir_magic, self.version, REC_SIZE, seq & 0xFFFFFFFF, active, self.files,
                           pending, 0, live[0], live[1], flags[0], flags[1], committed[0], committed[1], 0,
                           saves[0], saves[1], 0)
        return body[:-4] + struct.pack("<I", checksum(body))

    def unpack_directory(self, rec):
        """A dict for a valid record, or None (wrong magic, version, size, file count or checksum).
        Keys: seq, active, live [2], flags [2], committed [2], saves [2], pending."""
        if len(rec) < REC_SIZE:
            return None
        rec = bytes(rec[:REC_SIZE])
        (magic, ver, size, seq, active, files, pending, _, l0, l1, f0, f1, c0, c1, _, s0, s1,
         s) = struct.unpack(REC_FMT, rec)
        if (magic != self.dir_magic or ver != self.version or size != REC_SIZE or files != self.files
                or active >= self.files or s != checksum(rec)):
            return None
        return {"seq": seq, "active": active, "live": [l0, l1], "flags": [f0, f1], "committed": [c0, c1],
                "saves": [s0, s1], "pending": pending}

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
        elif phase == PENDING_FORWARD and best["committed"][f] & (1 << (1 - x)):
            self.copy_slot(chip, 1 - x, f, False)
        self.write_directory(chip, dict(best, pending=0), from_backup=bool(b and (not p or seq_newer(b["seq"], p["seq"]))),
                             primary_ok=p is not None, backup_ok=b is not None)
        return chip

    def write_directory(self, chip, rec, from_backup, primary_ok, backup_ok):
        """dir_put: sequence + 1, the copy not in use first (both in order when neither was valid)."""
        new = self.pack_directory(rec["seq"] + 1, rec["active"], rec["live"], rec["flags"], rec["committed"],
                                  rec["saves"], rec["pending"])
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
        return out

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


def load(path=layout.MANIFEST):
    with open(path, encoding="utf-8") as f:
        return SaveLayout(json.load(f)["save"])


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
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
