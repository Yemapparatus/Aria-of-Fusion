#!/usr/bin/env python3
"""The shared save-chip layout (layout.json "save"): rows, owners, the Aria window and the kernel directory.

Library use:
    import savelayout
    S = savelayout.load()
    S.owner(0x4A10)                -> "aria"
    S.ranges("fusion")             -> [(0x0000, 0x0100), (0x0200, 0x4A00), ...]   merged, half-open
    S.aria_to_chip(0x0010)         -> 0x4A10   (None for an Aria offset outside its window)
    S.parse_directory(chip_bytes)  -> the record the kernel would use, or None

Command line:
    python3 tools/savelayout.py show            # the row table
    python3 tools/savelayout.py dir FILE.sav    # decode both directory copies of a 32 KiB chip image

The build turns this section into aof_save_layout.h and aof_save_layout.inc (header()) for the kernel unit. The
directory format here and in src/kernel/save.c must agree; tools/tests/test_save.py checks the Python side and the
emulator check save-directory checks the kernel against it.
"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout  # noqa: E402

OWNERS = ("fusion", "aria", "kernel", "unused")
# Directory record (docs/design/m1-shared-save.md section 3). Little-endian.
REC_FMT = "<IHHIBBHBB10sI"           # magic, version, size, seq, active, files, reserved, live0, live1, reserved, sum
REC_SIZE = struct.calcsize(REC_FMT)   # 32
SUM_SALT = 0x5AA5C33C
LIVE_FUSION, LIVE_ARIA = 1, 2         # bit (1 << engine) of a file's live flags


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

    def aria_to_chip(self, o):
        for a, b in self.aria_mapped:
            if a <= o < b:
                return self.aria_base + o
        return None

    # ---------------------------------------------------------------- the directory record

    def pack_directory(self, seq, active=0, live=(0, 0)):
        body = struct.pack(REC_FMT, self.dir_magic, self.version, REC_SIZE, seq & 0xFFFFFFFF, active, self.files, 0,
                           live[0], live[1], bytes(10), 0)
        return body[:-4] + struct.pack("<I", checksum(body))

    def unpack_directory(self, rec):
        """A dict for a valid record, or None (wrong magic, version, size, file count or checksum)."""
        if len(rec) < REC_SIZE:
            return None
        rec = bytes(rec[:REC_SIZE])
        magic, ver, size, seq, active, files, _, l0, l1, _, s = struct.unpack(REC_FMT, rec)
        if (magic != self.dir_magic or ver != self.version or size != REC_SIZE or files != self.files
                or active >= self.files or s != checksum(rec)):
            return None
        return {"seq": seq, "active": active, "live": [l0, l1]}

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

    # ---------------------------------------------------------------- generated header for the kernel

    def header(self, asm=False):
        defs = [("AOF_SAVE_CHIP", self.chip_base), ("AOF_SAVE_CHIP_SIZE", self.chip_size),
                ("AOF_SAVE_VERSION", self.version), ("AOF_SAVE_FILES", self.files),
                ("AOF_SAVE_DIR_PRIMARY", self.dir_primary), ("AOF_SAVE_DIR_BACKUP", self.dir_backup),
                ("AOF_SAVE_DIR_SIZE", REC_SIZE), ("AOF_SAVE_DIR_MAGIC", self.dir_magic),
                ("AOF_SAVE_DIR_SUM_SALT", SUM_SALT), ("AOF_SAVE_ARIA_BASE", self.aria_base)]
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
