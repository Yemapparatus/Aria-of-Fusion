#!/usr/bin/env python3
"""Census of MARS patch sites, read from MARS's source and checked against the patched ROM.

    python3 tools/fusion_base.py write mars build/samus-mars/mars.gba     # once
    python3 tools/spikes/samus-mars/census.py [--samus]

Reads ref/mars-fusion-asm (MARS source, the commit the release base patch was built from) in main.s include order and
records, for every `.org` whose address it can resolve, the file, line, address, the `.area` size that follows (if
any) and the vanilla function that contains the address (MARS's own mf_u.sym). It then diffs the vanilla Fusion ROM
against build/samus-mars/mars.gba and assigns every run of changed bytes to the source site that covers it, or to
MARS's free-space regions (DataFreeSpace, the end-of-file region, the patcher's reserved space).

It also lists every RAM address each source file names (literal 02/03xxxxxx values and RAM symbols from MARS's inc/
files) so a reader can see which RAM a patch touches.

Prints addresses, sizes and counts only, never ROM or patch bytes. Output: build/samus-mars/census.json.
Static evidence for docs/design/port-samus-mars.md; not part of the build.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import verify_roms  # noqa: E402

MARS = os.path.join(ROOT, "ref", "mars-fusion-asm")
OUT = os.path.join(ROOT, "build", "samus-mars")
BASE = 0x08000000

# Free-space regions MARS declares in src/main.s (VERIFIED by reading main.s at commit 32a9896).
REGIONS = [
    ("DataFreeSpace (freed audio sample, autoregion code/data)", 0x080F9A28, 0x080F9A28 + 0x20318),
    ("EOF free space (autoregion code/data)", 0x0879ECC8, 0x087D0000),
    ("Patcher free space (per-seed data, not in base patch)", 0x087D0000, 0x087F0000),
    ("Credits music space", 0x087F0000, 0x087F14E0),
    ("Future reserved space", 0x087F14E0, 0x087FF000),
    ("Reserved patcher pointers", 0x087FF000, 0x08800000),
]

# Files that carry Samus's own code or state (weapons, equipment, suits, damage, HUD, pickups, save of her state).
# Chosen by reading each file's header comment and its .org targets; see port-samus-mars.md section 2.
SAMUS_FILES = {
    "src/optimization/item-check.s", "src/optimization/power-bomb-explosion.s", "src/physics/instant-morph.s",
    "src/physics/bomb-jump.s", "src/physics/single-walljump.s", "src/qol/aim-lock.s", "src/qol/screw-unbonk.s",
    "src/qol/ice-beam-volume.s", "src/a11y/secondary-weapon-toggle.s", "src/nonlinear/common.s",
    "src/nonlinear/hud-edits.s", "src/nonlinear/beam-stacking.s", "src/nonlinear/missile-stacking.s",
    "src/nonlinear/main-missiles.s", "src/nonlinear/split-suits.s", "src/nonlinear/bombless-pbs.s",
    "src/nonlinear/unique_speedbooster_weakness.s", "src/nonlinear/new-game-init.s", "src/nonlinear/item-select.s",
    "src/nonlinear/major-completion.s", "src/nonlinear/security-unlock.s", "src/nonlinear/messages.s",
    "src/randomizer/tank-majors.s", "src/randomizer/menu-edits.s", "src/nonlinear/nerf-geron-weakness.s",
    "src/qol/sax-softlock.s", "src/nonlinear/demos.s", "src/nonlinear/misc-progress.s",
    "src/qol/fast-elevators.s",  # added by the independent verification: elevator speed in Samus code
}


def load_symbols():
    """name -> address from mf_u.sym and every `NAME equ <number>` in inc/ and src/main.s."""
    syms = {}
    with open(os.path.join(MARS, "mf_u.sym"), encoding="latin-1") as f:
        for line in f:
            m = re.match(r"^([0-9A-Fa-f]{8}) ([A-Za-z_][\w]*)\s*$", line)
            if m:
                syms.setdefault(m.group(2), int(m.group(1), 16))
    exprs = {}
    for p in glob.glob(os.path.join(MARS, "inc", "*.inc")) + [os.path.join(MARS, "src", "main.s")]:
        with open(p, encoding="latin-1") as f:
            for line in f:
                m = re.match(r"^\s*([A-Za-z_@][\w@]*)\s+equ\s+([^;]+)", line)
                if m:
                    exprs[m.group(1)] = m.group(2).strip()
    # reserve_pointer labels: 4-byte slots from ReservedPatcherAddrs in main.s order
    with open(os.path.join(MARS, "src", "main.s"), encoding="latin-1") as f:
        names = re.findall(r"^reserve_pointer\s+(\w+)", f.read(), re.M)
    for i, n in enumerate(names):
        syms[n] = 0x087FF000 + 4 * i
    for _ in range(6):  # resolve chains
        for k, e in exprs.items():
            v = evaluate(e, syms)
            if v is not None:
                syms[k] = v
    return syms


def _num(tok):
    if re.fullmatch(r"[0-9][0-9A-Fa-f]*[hH]", tok):
        return int(tok[:-1], 16)
    if re.fullmatch(r"0[xX][0-9A-Fa-f]+", tok):
        return int(tok, 16)
    if re.fullmatch(r"[0-9]+", tok):
        return int(tok)
    return None


def evaluate(expr, syms):
    expr = expr.split(";")[0].strip()
    out = []
    for tok in re.findall(r"[A-Za-z_@][\w@.]*|[0-9][0-9A-Fa-fxXhH]*|<<|>>|[-+*/()|&~]|\S", expr):
        n = _num(tok)
        if n is not None:
            out.append(str(n))
        elif tok in syms:
            out.append(str(syms[tok]))
        elif re.fullmatch(r"<<|>>|[-+*/()|&~]", tok):
            out.append("//" if tok == "/" else tok)
        else:
            return None
    try:
        return int(eval(" ".join(out), {"__builtins__": {}}))  # arithmetic on numbers only
    except Exception:
        return None


def include_order():
    """Source files in main.s include order, release flags (DEBUG 0, QOL 1, optional patches off)."""
    flags = {"DEBUG": 0, "QOL": 1, "MISSILES_WITHOUT_MAINS": 0, "UNHIDDEN_MAP": 0, "UNHIDDEN_MAP_DOORS": 0,
             "NERF_GERON_WEAKNESS": 0}
    order = []

    def walk(rel, active=True):
        stack = []
        with open(os.path.join(MARS, rel), encoding="latin-1") as f:
            for line in f:
                s = line.split(";")[0].strip()
                m = re.match(r"\.if\s+(!?)(\w+)$", s)
                if m:
                    v = flags.get(m.group(2))
                    on = (not v) if m.group(1) else bool(v) if v is not None else True
                    stack.append(on)
                    continue
                if s.startswith(".if"):
                    stack.append(True)
                    continue
                if s == ".else" and stack:
                    stack[-1] = not stack[-1]
                    continue
                if s == ".endif" and stack:
                    stack.pop()
                    continue
                m = re.match(r'\.include\s+"([^"]+)"', s)
                if m and m.group(1).startswith("src/"):
                    on = active and all(stack)
                    order.append((m.group(1), on))
                    walk(m.group(1), on)
    walk("src/main.s")
    return order


FREED = []
RAM_RE = re.compile(r"\b0?(0[23][0-9A-Fa-f]{6})h\b")


def scan_file(rel, syms, ram_names):
    sites, ram = [], set()
    headersize = BASE
    cur = None
    with open(os.path.join(MARS, rel), encoding="latin-1") as f:
        lines = f.readlines()
    for i, line in enumerate(lines, 1):
        s = line.split(";")[0].strip()
        if not s:
            continue
        for m in RAM_RE.finditer(s):
            ram.add("0x" + m.group(1).upper())
        for tok in re.findall(r"[A-Za-z_][\w]*", s):
            if tok in ram_names:
                ram.add(tok)
        m = re.match(r"\.headersize\s+(.+)", s)
        if m:
            headersize = evaluate(m.group(1), syms) or BASE
            continue
        m = re.match(r"\.org\s+(.+)", s)
        if m:
            a = evaluate(m.group(1), syms)
            cur = {"file": rel, "line": i, "expr": m.group(1).strip(), "addr": a, "area": None,
                   "rom": headersize == BASE}
            sites.append(cur)
            continue
        m = re.match(r"\.defineregion\s+([^,]+),\s*([^,]+)", s)
        if m:
            a, n = evaluate(m.group(1), syms), evaluate(m.group(2), syms)
            if a is not None and n is not None and rel != "src/main.s":
                FREED.append(("freed vanilla space reused by autoregions (" + rel + ")", a, a + n))
            continue
        m = re.match(r"\.(?:area|region)\s+([^,]+)", s)
        if m and cur is not None and cur["area"] is None and sites and sites[-1] is cur:
            cur["area"] = evaluate(m.group(1), syms)
            continue
        if s.startswith(".autoregion"):
            cur = None
    return sites, sorted(ram)


def func_index(syms_file):
    funcs = []
    with open(syms_file, encoding="latin-1") as f:
        for line in f:
            m = re.match(r"^(08[0-9A-Fa-f]{6}) ([A-Za-z_]\w*)\s*$", line)
            if m:
                funcs.append((int(m.group(1), 16), m.group(2)))
    funcs.sort()
    return funcs


def containing(funcs, addr):
    lo, hi = 0, len(funcs)
    while lo < hi:
        mid = (lo + hi) // 2
        if funcs[mid][0] <= addr:
            lo = mid + 1
        else:
            hi = mid
    return funcs[lo - 1][1] if lo else None


def diff_runs(a, b, gap=8):
    runs, start, last = [], None, None
    n = min(len(a), len(b))
    i = 0
    while i < n:
        if a[i] != b[i]:
            if start is None:
                start = i
            elif i - last > gap:
                runs.append((start, last + 1))
                start = i
            last = i
        i += 1
    if start is not None:
        runs.append((start, last + 1))
    return runs


def main():
    samus_only = "--samus" in sys.argv
    syms = load_symbols()
    ram_names = {k for k, v in syms.items() if 0x02000000 <= v < 0x04000000 and not k.startswith("@")}
    funcs = func_index(os.path.join(MARS, "mf_u.sym"))
    order = include_order()
    all_sites, file_ram = [], {}
    for rel, on in order:
        if not os.path.isfile(os.path.join(MARS, rel)):
            continue
        sites, ram = scan_file(rel, syms, ram_names)
        for s in sites:
            s["assembled"] = on
        all_sites += sites
        file_ram[rel] = ram

    rom_sites = [s for s in all_sites if s["rom"] and s["addr"] is not None and s["assembled"]
                 and BASE <= s["addr"] < BASE + 0x800000]
    unresolved = [s for s in all_sites if s["addr"] is None]

    ok, msg, vpath = verify_roms.check("fusion")
    if not ok:
        sys.exit(msg)
    mpath = os.path.join(OUT, "mars.gba")
    if not os.path.isfile(mpath):
        sys.exit("missing %s: run python3 tools/fusion_base.py write mars build/samus-mars/mars.gba" % mpath)
    with open(vpath, "rb") as f:
        van = f.read()
    with open(mpath, "rb") as f:
        mar = f.read()
    van = van + b"\xff" * (len(mar) - len(van)) if len(van) < len(mar) else van
    runs = diff_runs(van, mar)

    # Site coverage: [addr, addr + area) or, with no area, up to the next site / 0x400 bytes.
    starts = sorted(s["addr"] for s in rom_sites)
    for s in rom_sites:
        a = s["addr"]
        if s["area"]:
            s["end"] = a + s["area"]
        else:
            nxt = [x for x in starts if x > a]
            s["end"] = min(nxt[0] if nxt else a + 0x400, a + 0x400)
        s["function"] = containing(funcs, a)
        s["changed_bytes"] = sum(1 for i in range(a - BASE, s["end"] - BASE) if van[i] != mar[i])

    run_rows = []
    for r0, r1 in runs:
        a0, a1 = r0 + BASE, r1 + BASE
        owner = [s for s in rom_sites if s["addr"] < a1 and s["end"] > a0]
        region = next((n for n, lo, hi in REGIONS + FREED if lo <= a0 < hi), None)
        nchg = sum(1 for i in range(r0, r1) if van[i] != mar[i])
        near = None
        if not owner and not region:
            prev = [s for s in rom_sites if s["addr"] <= a0 and not s["area"] and a0 - s["addr"] < 0x1000]
            if prev:
                p = max(prev, key=lambda s: s["addr"])
                near = "%s:%d" % (p["file"], p["line"])
        run_rows.append({"start": "0x%08X" % a0, "end": "0x%08X" % a1, "changed": nchg,
                         "sites": sorted({"%s:%d" % (s["file"], s["line"]) for s in owner}),
                         "after_site_without_area": near,
                         "region": region, "function": None if region else containing(funcs, a0)})

    unexplained = [r for r in run_rows if not r["sites"] and not r["region"] and not r["after_site_without_area"]]
    print("runs attributed to the nearest preceding site that has no .area (heuristic): %d, %d bytes"
          % (sum(1 for r in run_rows if r["after_site_without_area"]),
             sum(r["changed"] for r in run_rows if r["after_site_without_area"])))
    no_change = [s for s in rom_sites if s["changed_bytes"] == 0]
    per_file = {}
    for s in rom_sites:
        pf = per_file.setdefault(s["file"], {"sites": 0, "changed": 0, "functions": set()})
        pf["sites"] += 1
        pf["changed"] += s["changed_bytes"]
        if s["function"]:
            pf["functions"].add(s["function"])

    total_changed = sum(r["changed"] for r in run_rows)
    by_region = {}
    for r in run_rows:
        k = r["region"] or ("explained by .org sites" if r["sites"] else "unexplained")
        by_region[k] = by_region.get(k, 0) + r["changed"]

    print("MARS source: %d .org lines, %d resolved ROM sites assembled, %d unresolved expressions"
          % (len(all_sites), len(rom_sites), len(unresolved)))
    print("diff vanilla -> MARS: %d changed bytes in %d runs (gap<=8 merged)" % (total_changed, len(run_rows)))
    for k, v in sorted(by_region.items(), key=lambda kv: -kv[1]):
        print("  %-60s %8d bytes" % (k, v))
    print("sites whose covered bytes do not differ: %d" % len(no_change))
    print("unexplained runs (outside every site and region): %d, %d bytes"
          % (len(unexplained), sum(r["changed"] for r in unexplained)))
    for r in unexplained[:40]:
        print("   %s-%s %5d  in %s" % (r["start"], r["end"], r["changed"], r["function"]))
    print()
    files = [f for f in per_file if (f in SAMUS_FILES or not samus_only)]
    print("%-46s %5s %7s  vanilla functions touched" % ("file", "sites", "changed"))
    for f in sorted(files):
        pf = per_file[f]
        fl = sorted(pf["functions"])
        print("%-46s %5d %7d  %s" % (f, pf["sites"], pf["changed"], ", ".join(fl[:8]) + (" ..." if len(fl) > 8 else "")))
    if samus_only:
        print()
        print("Samus files with no resolved ROM site (free-space or hooks via symbols only):",
              ", ".join(sorted(f for f in SAMUS_FILES if f not in per_file)))

    # Literal-pool references (word-aligned 32-bit values) to MARS's RAM, vanilla vs MARS: shows which addresses
    # MARS's code really uses. Free-pool addresses follow the .skip sizes in inc/structs.inc.
    import struct
    pool = [("StoredRevealedTiles", 0x03005630), ("ItemJingleFlag", 0x03005730), ("ReloadWeaponGfxFlag", 0x03005731),
            ("ExcessEnergyFlag", 0x03005732), ("MaxEnergyDigitsGfxWRAM", 0x03005734),
            ("RevealedTilesCode (if allocated)", 0x03005794), ("PermanentUpgrades", 0x0300003B),
            ("ScrewAttackWJFlag", 0x03000001), ("MiscProgress", 0x030006AC), ("UpgradeLookup", 0x03001800),
            ("OriginalHatchTypes", 0x030000E0), ("TanksCollected", 0x02037200), ("SamusUpgrades", 0x03001310)]

    def refs(b, w):
        p, n, i = struct.pack("<I", w), 0, -1
        while True:
            i = b.find(p, i + 1)
            if i < 0:
                return n
            n += i % 4 == 0

    print("\nliteral-pool references to RAM (vanilla, MARS):")
    pool_rows = {}
    for name, w in pool:
        pool_rows[name] = [refs(van, w), refs(mar, w)]
        print("  %-34s 0x%08X  %4d %4d" % (name, w, pool_rows[name][0], pool_rows[name][1]))

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "samus-sites.md"), "w") as f:
        for fn in sorted(SAMUS_FILES):
            rows = sorted((s for s in rom_sites if s["file"] == fn), key=lambda s: s["addr"])
            if not rows:
                continue
            f.write("### %s\n" % fn)
            for s in rows:
                f.write("- `0x%08X`-`0x%08X` %s (line %d, area %s, %d changed)\n"
                        % (s["addr"], s["end"], s["function"], s["line"], hex(s["area"]) if s["area"] else "-",
                           s["changed_bytes"]))
    for s in all_sites:
        for k in ("addr", "end"):
            if isinstance(s.get(k), int):
                s[k] = "0x%08X" % s[k]
    with open(os.path.join(OUT, "census.json"), "w") as f:
        json.dump({"sites": all_sites, "runs": run_rows, "file_ram": file_ram,
                   "per_file": {k: dict(v, functions=sorted(v["functions"])) for k, v in per_file.items()},
                   "by_region": by_region, "samus_files": sorted(SAMUS_FILES)}, f, indent=1)
    print("\nwrote build/samus-mars/census.json")


if __name__ == "__main__":
    main()
