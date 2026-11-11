#!/usr/bin/env python3
"""build_reloc.py - combined-rom spike: build a test image with Aria of Sorrow moved up by DELTA.

Run isolated (standard library only):

  python3 -I tools/spikes/combined-rom/build_reloc.py ARIA.gba --delta 0x800000 \
      --sites f1|f3|all|none|oracle=PATH --out OUT.gba [--size 16|32]

Image layout:
  0x08000000 + [0, 0xC0)    Aria's own 0xC0-byte header (logo, title, code, complement), with the entry word
                            kept as `b 0x080000C0`
  0x080000C0                ARM `ldr pc,[pc,#-4]` + .word ARIA_BASE+0xC0   (entry stub into Aria's own crt0)
  rest of [0, DELTA)        poison: every halfword is 0xDExx (Thumb undefined, and as ARM a CDP = undefined),
                            and each word encodes (offset >> 7), so a stray copy of poison into RAM tells where
                            it was read from (128-byte granularity): word = 0xDE00DE00 | (k >> 8) << 16 | (k & 0xFF)
  [DELTA, DELTA + 8 MiB)    Aria, with every selected pointer site rewritten v -> v + DELTA
  rest                      0xFF

Pointer-site sources:
  oracle=PATH  a site list (hex bus addresses, one per line), read in place. Used here ONLY as a local
               measurement oracle; nothing derived from it is written except the image itself, which the
               caller must place outside the project tree and delete after the run.
  f1 / f3      tools/romfacts.py's "strict" / "strided" filters (aligned sites only)
  all          every aligned word whose value is in [0x08000000, 0x08000000 + used)
  none         no relocation at all (negative control)

Prints one JSON line with counts. Never prints ROM bytes.
"""
import argparse
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))  # tools/ (our own romfacts.py)
import romfacts as rf  # noqa: E402

ROM_BASE = 0x08000000


def scanner_sets(rom):
    """Aligned candidate offsets, and the F1 / F3 accepted sets, exactly as romfacts.pointer_census builds them."""
    used, _ = rf.used_size(rom)
    b = rf.boot(rom)
    arm_r = []
    for o in range(0, used - 255, 256):
        ws = struct.unpack_from("<64I", rom, o)
        if sum(1 for w in ws if (w >> 28) == 0xE) >= 40:
            arm_r.append((o, o + 256))
    if b["entry"]:
        arm_r.append((b["entry"] - ROM_BASE, b["entry"] - ROM_BASE + 0x40))
    arm_r = rf.IntervalSet(arm_r).iv
    words_all = struct.unpack_from("<%dI" % (used // 4), rom, 0)
    odd_ptrs = [w - ROM_BASE for w in words_all if (w & 1) and ROM_BASE <= w < ROM_BASE + used]
    seeds = [b["main"] - 1 - ROM_BASE] if b["main"] and b["main"] & 1 else []
    d = rf.Descent(rom, used, seeds, odd_ptrs)
    lit = set(d.lits) | rf.arm_pc_literals(rom, used, arm_r)
    codebytes = d.code
    for s_, e in arm_r:
        codebytes[s_:e] = b"\x01" * (e - s_)
    funcs = d.funcs

    lo, hi = ROM_BASE, ROM_BASE + used
    n = used // 4
    words = struct.unpack_from("<%dI" % (len(rom) // 4), rom, 0)
    aligned = [i * 4 for i in range(n) if lo <= words[i] < hi]
    targets = sorted(set(words[o // 4] - ROM_BASE for o in aligned))
    lz, rle, wav, songs = rf.scan_blobs(rom, used, targets)
    blob = rf.IntervalSet(lz + rle + wav)
    blob_starts = set(s for s, _ in lz + rle + wav) | set(songs)

    def where(o):
        if o in lit:
            return "lit"
        if codebytes[o] or codebytes[o + 3]:
            return "code"
        if o in blob:
            return "blob"
        return "data"

    cls = {o: where(o) for o in aligned}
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
    litvals = set(words[o // 4] for o in aligned if cls[o] == "lit")

    def target_ok(v):
        t = v - ROM_BASE
        if v & 1:
            return (t - 1) in funcs
        return t in blob_starts or v in litvals

    strict = set()
    for o in aligned:
        c = cls[o]
        if c == "lit" or (c == "data" and (run_of[o] >= 2 or target_ok(words[o // 4]))):
            strict.add(o)
    dset = set(data_al)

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
    strided = strict | set(o for o in data_al if o not in strict and stride_ok(o))
    return set(aligned), strict, strided


def poison_word(off):
    k = (off >> 7) & 0xFFFF
    return 0xDE00DE00 | ((k >> 8) << 16) | (k & 0xFF)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("aria")
    ap.add_argument("--delta", type=lambda s: int(s, 0), required=True)
    ap.add_argument("--sites", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", type=int, default=0, help="image size in MiB (default: 16 for delta 8 MiB, else 32)")
    ap.add_argument("--extra", help="file of extra site addresses (hex, one per line) found by dynamic fix-up")
    ap.add_argument("--drop", help="file of site addresses to remove from the set (false positives)")
    a = ap.parse_args()

    rom = open(a.aria, "rb").read()
    assert len(rom) == 0x800000 and rom[0xAC:0xB0] == b"A2CE", "expects the 8 MiB Aria of Sorrow (USA) image"
    D = a.delta
    assert D % 0x800000 == 0 and D >= 0x800000
    size = (a.size or (16 if D == 0x800000 else 32)) << 20
    assert D + len(rom) <= size

    if a.sites.startswith("oracle="):
        sites = set()
        with open(a.sites[7:]) as f:
            for line in f:
                line = line.strip()
                if line:
                    sites.add(int(line, 16) - ROM_BASE)
        kind = "oracle"
    elif a.sites in ("f1", "f3", "all"):
        al, f1, f3 = scanner_sets(rom)
        sites = {"f1": f1, "f3": f3, "all": al}[a.sites]
        kind = a.sites
    elif a.sites == "none":
        sites, kind = set(), "none"
    else:
        sys.exit("unknown --sites")

    def readlist(p):
        out = set()
        for line in open(p):
            line = line.split("#")[0].strip()
            if line:
                out.add(int(line, 16) - ROM_BASE)
        return out
    n_extra = n_drop = 0
    if a.extra:
        ex = readlist(a.extra)
        n_extra = len(ex - sites)
        sites = sites | ex
    if a.drop:
        dr = readlist(a.drop)
        n_drop = len(dr & sites)
        sites = sites - dr

    img = bytearray(b"\xFF" * size)
    aria = bytearray(rom)
    moved = skipped = 0
    for o in sorted(sites):
        v = struct.unpack_from("<I", aria, o)[0]
        if ROM_BASE <= v < ROM_BASE + 0x800000:
            struct.pack_into("<I", aria, o, v + D)
            moved += 1
        else:
            skipped += 1
    img[D:D + len(aria)] = aria
    # poison the low window
    pw = b"".join(struct.pack("<I", poison_word(o)) for o in range(0, 0x10000, 4))
    for base in range(0, D, 0x10000):
        # recompute per 64 KiB block so the encoded offset stays exact
        img[base:base + 0x10000] = b"".join(struct.pack("<I", poison_word(base + o)) for o in range(0, 0x10000, 4)) \
            if base else pw
    # header + entry stub
    img[0:0xC0] = rom[0:0xC0]                       # entry word is `b 0x080000C0` already
    struct.pack_into("<II", img, 0xC0, 0xE51FF004, ROM_BASE + D + 0xC0)   # ldr pc,[pc,#-4] ; .word target
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "wb") as f:
        f.write(img)
    print(json.dumps({"out": a.out, "kind": kind, "delta": hex(D), "size_MiB": size >> 20,
                      "sites": len(sites), "extra_added": n_extra, "dropped": n_drop, "rewritten": moved, "skipped_out_of_range": skipped,
                      "aligned": sum(1 for o in sites if o % 4 == 0), "unaligned": sum(1 for o in sites if o % 4)}))


if __name__ == "__main__":
    main()
