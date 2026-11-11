#!/usr/bin/env python3
"""SP-05 samus-ram: turn the two RAM maps (run.py) into the tables of docs/design/port-samus-ram.md.

Reads build/samus-ram/fusion.map and aria.map (layout: ram_map.inc), names Fusion RAM from ref/mf (linker.ld IWRAM
and EWRAM symbols, EWRAM_BASE defines in include/), writes build/samus-ram/report.json and prints the tables.
Research only.
"""
import glob
import json
import os
import re
import struct
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT = os.path.join(ROOT, "build", "samus-ram")
MF = os.path.join(ROOT, "ref", "mf")
N_E, N_I = 0x40000, 0x8000
N = N_E + N_I
TAGS = {0: "samus", 1: "projectile", 2: "hud"}


def load(name):
    with open(os.path.join(OUT, name), "rb") as fh:
        d = fh.read()
    f = struct.unpack("<%dI" % N, d[:4 * N])
    r = struct.unpack("<%dI" % N, d[4 * N:8 * N])
    w = struct.unpack("<%dI" % N, d[8 * N:12 * N])
    return f, r, w


def addr(i):
    return 0x02000000 + i if i < N_E else 0x03000000 + (i - N_E)


def idx(a):
    return a - 0x02000000 if a < 0x03000000 else N_E + (a - 0x03000000)


def symbols():
    syms = {}
    ld = open(os.path.join(MF, "linker.ld")).read()
    blk = None
    for line in ld.splitlines():
        if "ewram (NOLOAD)" in line:
            blk = 0x02000000
        elif "iwram (NOLOAD)" in line:
            blk = 0x03000000
        elif line.strip().startswith("}"):
            blk = None
        m = re.search(r"\.\s*=\s*(0x[0-9a-fA-F]+);\s*(\w+)\s*=\s*\.;", line)
        if m and blk:
            syms[blk + int(m.group(1), 16)] = m.group(2)
        m = re.search(r"\.\s*=\s*(0x[0-9a-fA-F]+);\s*\*([^(]+)\(\.bss\)", line)
        if m and blk:
            syms[blk + int(m.group(1), 16)] = "libgcc:" + m.group(2)
    for h in glob.glob(os.path.join(MF, "include", "**", "*.h"), recursive=True):
        for m in re.finditer(r"#define\s+(\w+)\s+.*?EWRAM_BASE\s*\+\s*(0x[0-9a-fA-F]+)", open(h).read()):
            syms.setdefault(0x02000000 + int(m.group(2), 16), m.group(1))
    return syms


def group(bytes_set, starts):
    """{symbol start: [touched addrs]} for the given addresses, by the nearest symbol at or below."""
    out = {}
    import bisect
    for a in sorted(bytes_set):
        k = bisect.bisect_right(starts, a) - 1
        s = starts[k] if k >= 0 and (starts[k] >> 24) == (a >> 24) else (a & 0xFF000000)
        out.setdefault(s, []).append(a)
    return out


def runs(addrs):
    addrs = sorted(addrs)
    out = []
    for a in addrs:
        if out and a == out[-1][1]:
            out[-1][1] = a + 1
        else:
            out.append([a, a + 1])
    return out


def main():
    ff, fr, fw = load("fusion.map")
    af, _, _ = load("aria.map")
    syms = symbols()
    starts = sorted(syms)

    def size_of(s):
        import bisect
        k = bisect.bisect_right(starts, s)
        nxt = starts[k] if k < len(starts) else None
        if nxt is None or (nxt >> 24) != (s >> 24):
            return None
        return nxt - s

    TAGMASK = 0x3F
    samus = {addr(i) for i in range(N) if ff[i] & TAGMASK}
    stack_lo = 0x03007C00
    stack = {a for a in samus if 0x03007C00 <= a < 0x03008000}
    data = samus - stack
    groups = group(data, starts)
    rows = []
    for s, aa in sorted(groups.items()):
        bits = 0
        for a in aa:
            bits |= ff[idx(a)]
        who = sorted({TAGS[t] for t in range(3) if bits & (3 << (2 * t))})
        wr = any(ff[idx(a)] & 0x2A for a in aa)
        aria = [a for a in aa if af[idx(a)]]
        aria_sym_range = [a for a in range(min(aa), max(aa) + 1) if af[idx(a)]]
        firstpc = sorted({fw[idx(a)] or fr[idx(a)] for a in aa})[:3]
        rows.append({"start": "0x%08X" % s, "name": syms.get(s, "?"), "size": size_of(s),
                     "touched": len(aa), "lo": "0x%08X" % min(aa), "hi": "0x%08X" % (max(aa) + 1),
                     "by": who, "written": wr,
                     "aria_bytes_in_span": len(aria_sym_range), "aria_same_bytes": len(aria),
                     "irq_fusion": sum(1 for a in aa if ff[idx(a)] & 0x30000),
                     "pcs": ["0x%08X" % p for p in firstpc]})
    span_runs = runs(data)
    # Fusion IRQ context: what the VBlank/HBlank handlers touch, by symbol
    firq = {addr(i) for i in range(N) if ff[i] & 0x30000 and not (0x03007C00 <= addr(i) < 0x03008000)}
    firq_groups = {("0x%08X" % s) + " " + syms.get(s, "?"): len(v) for s, v in sorted(group(firq, starts).items())}
    airq = {addr(i) for i in range(N) if af[i] & 0x30000}
    adma = {addr(i) for i in range(N) if af[i] & 0xC0000}
    aany = {addr(i) for i in range(N) if af[i]}
    aw = {addr(i) for i in range(N) if af[i] & 0x2AAAAA}
    # Aria's interrupt-time access inside the Samus data span
    hit_irq = sorted(a for a in data if a in airq)
    hit_dma = sorted(a for a in data if a in adma)
    # free EWRAM in Aria over this run: runs of >= 1 KiB never accessed
    free = [r for r in runs({a for a in range(0x02000000, 0x02040000) if a not in aany}) if r[1] - r[0] >= 0x400]
    rep = {
        "samus_data_bytes": len(data), "samus_stack_bytes": len(stack),
        "samus_by_region": {"ewram": sum(1 for a in data if a < 0x03000000),
                            "iwram": sum(1 for a in data if a >= 0x03000000)},
        "groups": rows,
        "samus_runs": [["0x%08X" % a, "0x%08X" % b] for a, b in span_runs],
        "fusion_irq_groups": firq_groups,
        "aria_irq_runs": [["0x%08X" % a, "0x%08X" % b] for a, b in runs(airq)],
        "aria_dma_runs": [["0x%08X" % a, "0x%08X" % b] for a, b in runs(adma)],
        "aria_irq_in_samus_data": [["0x%08X" % a, "0x%08X" % b] for a, b in runs(hit_irq)],
        "aria_dma_in_samus_data": [["0x%08X" % a, "0x%08X" % b] for a, b in runs(hit_dma)],
        "aria_accessed_bytes": {"ewram": sum(1 for a in aany if a < 0x03000000),
                                "iwram": sum(1 for a in aany if a >= 0x03000000)},
        "aria_written_bytes": {"ewram": sum(1 for a in aw if a < 0x03000000),
                               "iwram": sum(1 for a in aw if a >= 0x03000000)},
        "aria_untouched_ewram_runs_1k": [["0x%08X" % a, "0x%08X" % b, b - a] for a, b in free],
        "aria_iwram_runs": [["0x%08X" % a, "0x%08X" % b] for a, b in runs({a for a in aany if a >= 0x03000000})],
    }
    with open(os.path.join(OUT, "report.json"), "w") as fh:
        json.dump(rep, fh, indent=1)
    if "-q" not in sys.argv:
        print("samus data bytes %d (ewram %d, iwram %d), stack bytes %d" % (
            len(data), rep["samus_by_region"]["ewram"], rep["samus_by_region"]["iwram"], len(stack)))
        for r in rows:
            print("%s %-34s size=%-6s touched=%-5d %s-%s %-24s W=%d aria_span=%d aria_same=%d firq=%d %s" % (
                r["start"], r["name"], r["size"], r["touched"], r["lo"], r["hi"], ",".join(r["by"]), r["written"],
                r["aria_bytes_in_span"], r["aria_same_bytes"], r["irq_fusion"], " ".join(r["pcs"])))


if __name__ == "__main__" and "--overlay" not in sys.argv:
    main()


# ---- part 2: the overlay (the swap set) against vanilla Aria's use from control on (aria-vanilla.map)
SWAP = [  # Samus-private Fusion IWRAM, by symbol spans of ref/mf linker.ld (half-open)
    ("gCurrentPowerBomb", 0x03000110, 0x03000124),
    ("gSaXVision", 0x030007A7, 0x030007C0),
    ("gParticleEffects", 0x030007F8, 0x030008B8),
    ("HUD: gMissileHighlightStatus..gAmmoDigitsGfx", 0x030008C4, 0x03000954),
    ("gProjectileData..gArmCannonX", 0x03000960, 0x03000B84),
    ("gPoseLock..gButtonAssignments (gSamusData, gEquipment, physics, 64 positions)", 0x03001243, 0x03001458),
    ("gSaXData", 0x03001458, 0x0300147C),
    ("gSamusUseYVelocityForX", 0x03004810, 0x03004812),
    ("gSamusPalette..gUnk_3004d8c", 0x03004D28, 0x03004D90),
]


def overlay(path="aria-vanilla.map"):
    av, _, _ = load(path)
    ff, _, _ = load("fusion.map")
    out = []
    for name, lo, hi in SWAP:
        rng = range(idx(lo), idx(hi))
        out.append({
            "name": name, "lo": "0x%08X" % lo, "hi": "0x%08X" % hi, "size": hi - lo,
            "samus_touched": sum(1 for i in rng if ff[i] & 0x3F),
            "fusion_other_readers": sum(1 for i in rng if ff[i] & 0x100000),
            "fusion_irq": sum(1 for i in rng if ff[i] & 0x30000),
            "aria_any": sum(1 for i in rng if av[i]),
            "aria_written": sum(1 for i in rng if av[i] & 0x2AAAAA),
            "aria_irq": sum(1 for i in rng if av[i] & 0x30000),
            "aria_irq_runs": [["0x%08X" % a, "0x%08X" % b] for a, b in runs({addr(i) for i in rng if av[i] & 0x30000})],
            "aria_dma": sum(1 for i in rng if av[i] & 0xC0000),
        })
    return out


def free_ranges(path="aria-vanilla.map", minlen=0x400):
    av, _, _ = load(path)
    ff, _, _ = load("fusion.map")
    res = {}
    for lbl, lo, hi in (("ewram", 0x02000000, 0x02040000), ("iwram", 0x03000000, 0x03008000)):
        never_w = runs({a for a in range(lo, hi) if not av[idx(a)] & 0x2AAAAA})
        never_any = runs({a for a in range(lo, hi) if not av[idx(a)]})
        res[lbl + "_never_written"] = [["0x%08X" % a, "0x%08X" % b, b - a] for a, b in never_w if b - a >= minlen]
        res[lbl + "_never_accessed"] = [["0x%08X" % a, "0x%08X" % b, b - a] for a, b in never_any if b - a >= minlen]
        res[lbl + "_never_accessed_aria_or_fusion"] = [
            ["0x%08X" % a, "0x%08X" % b, b - a] for a, b in
            runs({a for a in range(lo, hi) if not av[idx(a)] and not ff[idx(a)]}) if b - a >= minlen]
    return res


if __name__ == "__main__" and "--overlay" in sys.argv:
    ov = overlay()
    fr = free_ranges()
    with open(os.path.join(OUT, "overlay.json"), "w") as fh:
        json.dump({"swap": ov, "free": fr}, fh, indent=1)
    tot = sum(o["size"] for o in ov)
    for o in ov:
        print("%s-%s %5d samus=%-4d f_other=%-4d f_irq=%-3d aria_any=%-4d aria_w=%-4d aria_irq=%-3d aria_dma=%-4d %s %s"
              % (o["lo"], o["hi"], o["size"], o["samus_touched"], o["fusion_other_readers"], o["fusion_irq"],
                 o["aria_any"], o["aria_written"], o["aria_irq"], o["aria_dma"], o["name"], o["aria_irq_runs"][:4]))
    print("total swap bytes", tot)
    print(json.dumps(fr, indent=0)[:3000])
