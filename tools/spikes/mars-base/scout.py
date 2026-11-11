#!/usr/bin/env python3
"""Scout: what does MARS's base patch do to the Fusion sites this project patches and calls?

    python3 tools/spikes/mars-base/scout.py [PATCH]

Applies the MARS release base patch (default: ref/mars-release-0.14.1/extracted/bin/m4rs.bps, a git-ignored local
download) to the user's Fusion ROM with tools/bps.py, writes the result to build/mars-base/fusion-mars.gba
(git-ignored) and reports, without printing any game byte:
  * how much of the ROM the patch changes, and where its added data ends (how much of Fusion's 8 MiB it leaves free);
  * for every Fusion patch site in src/*/patches.json: whether the bytes our guard covers are unchanged by MARS;
  * for every Fusion ROM symbol in src/*/symbols.txt: whether the 32 bytes at that address are unchanged by MARS
    (a changed function may still behave the same: this only says where to look).
Results: build/mars-base/scout.json. Evidence for the MARS-base step of the roadmap, not part of the build.
"""
import glob
import hashlib
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import bps  # noqa: E402
import projconfig  # noqa: E402
import verify_roms  # noqa: E402

BASE = 0x08000000
DEFAULT_PATCH = os.path.join(ROOT, "ref", "mars-release-0.14.1", "extracted", "bin", "m4rs.bps")


def changed_ranges(a, b, gap=16):
    """Ranges [start, end) where a and b differ, merging ranges closer than `gap` bytes."""
    out, i, n = [], 0, len(a)
    while i < n:
        if a[i] != b[i]:
            j = i + 1
            last = i
            while j < n and j - last <= gap:
                if a[j] != b[j]:
                    last = j
                j += 1
            out.append((i, last + 1))
            i = last + 1
        else:
            # skip equal stretches quickly
            k = i + 4096
            if a[i:k] == b[i:k]:
                i = k
            else:
                i += 1
    return out


def main():
    patch_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PATCH
    if not os.path.isfile(patch_path):
        raise SystemExit("MARS base patch not found: %s" % os.path.relpath(patch_path, ROOT))
    cfg = projconfig.load()
    vanilla = verify_roms.verified_rom("fusion", cfg)
    with open(patch_path, "rb") as f:
        patch = f.read()
    mars = bps.apply(patch, vanilla)
    out_dir = os.path.join(projconfig.BUILD, "mars-base")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "fusion-mars.gba"), "wb") as f:
        f.write(mars)

    ranges = changed_ranges(vanilla, mars)
    changed = sum(1 for x, y in zip(vanilla, mars) if x != y)
    # Where does used data end? Trailing fill is 0xFF or 0x00 in both images.
    def used_end(rom):
        i = len(rom)
        fill = rom[-1]
        while i > 0 and rom[i - 1] == fill:
            i -= 1
        return i

    sites = []
    for pj in sorted(glob.glob(os.path.join(ROOT, "src", "**", "patches.json"), recursive=True)):
        unit = os.path.relpath(os.path.dirname(pj), os.path.join(ROOT, "src"))
        with open(pj, encoding="utf-8") as f:
            spec = json.load(f)
        default_engine = "fusion" if unit.startswith("fusion") else ("aria" if unit.startswith("aria") else None)
        for p in spec.get("patches", []):
            engine = p.get("engine", default_engine)
            if engine != "fusion":
                continue
            at = int(p["at"], 0) - BASE
            g = p.get("guard") or (p.get("guards") or {}).get("mars")
            n = int(g["len"])
            gm = (p.get("guards") or {}).get("mars")
            sites.append({"unit": unit, "name": p["name"], "at": p["at"], "guard_len": n,
                          "bases": p.get("bases") or "all",
                          "guard_matches_vanilla": ("guard" in p and hashlib.sha1(vanilla[at:at + n]).hexdigest()
                                                    == p["guard"]["sha1"]),
                          "mars_guard_matches_mars": (None if gm is None else
                                                      hashlib.sha1(mars[at:at + n]).hexdigest() == gm["sha1"]),
                          "unchanged_by_mars": vanilla[at:at + n] == mars[at:at + n],
                          "bytes_changed": sum(1 for i in range(n) if vanilla[at + i] != mars[at + i])})

    symbols = []
    for sf in sorted(glob.glob(os.path.join(ROOT, "src", "**", "symbols.txt"), recursive=True)):
        unit = os.path.relpath(os.path.dirname(sf), os.path.join(ROOT, "src"))
        if unit.startswith("aria"):
            continue
        with open(sf, encoding="utf-8") as f:
            for line in f:
                line = line.split("#", 1)[0].split()
                if len(line) < 3:
                    continue
                name, addr, kind = line[0], line[1], line[2]
                if len(line) > 3 and line[3] == "aria":
                    continue
                try:
                    a = int(addr, 0)
                except ValueError:
                    continue
                if not (BASE <= a < BASE + len(vanilla)):
                    continue
                o = (a & ~1) - BASE
                symbols.append({"unit": unit, "name": name, "at": "0x%08X" % a, "kind": kind,
                                "first_32_bytes_unchanged_by_mars": vanilla[o:o + 32] == mars[o:o + 32]})

    res = {"patch": os.path.relpath(patch_path, ROOT), "patch_sha1": hashlib.sha1(patch).hexdigest(),
           "mars_image_sha1": hashlib.sha1(mars).hexdigest(), "size": len(mars),
           "bytes_changed": changed, "changed_ranges": len(ranges),
           "changed_ranges_below_vanilla_end": sum(1 for s, e in ranges if s < used_end(vanilla)),
           "vanilla_used_end": "0x%08X" % (BASE + used_end(vanilla)),
           "mars_used_end": "0x%08X" % (BASE + used_end(mars)),
           "mars_free_at_end": len(mars) - used_end(mars),
           "largest_ranges": [{"at": "0x%08X" % (BASE + s), "len": e - s}
                              for s, e in sorted(ranges, key=lambda r: r[0] - r[1])[:12]],
           "patch_sites": sites, "symbols": symbols}
    with open(os.path.join(out_dir, "scout.json"), "w") as f:
        json.dump(res, f, indent=1)
    print("bytes changed: %d in %d ranges (%d of them inside vanilla's used area)"
          % (changed, len(ranges), res["changed_ranges_below_vanilla_end"]))
    print("used area ends: vanilla %s, MARS %s; free at the end of MARS's 8 MiB: %d bytes"
          % (res["vanilla_used_end"], res["mars_used_end"], res["mars_free_at_end"]))
    print("patch sites:")
    for s in sites:
        print("  %-28s %s len %-2d %-26s bases %s" % (s["name"], s["at"], s["guard_len"],
              "unchanged" if s["unchanged_by_mars"] else "CHANGED by MARS (%d bytes)" % s["bytes_changed"],
              s["bases"]))
    moved = [s for s in symbols if not s["first_32_bytes_unchanged_by_mars"]]
    print("symbols: %d checked, %d differ in their first 32 bytes:" % (len(symbols), len(moved)))
    for s in moved:
        print("  %-36s %s %s (%s)" % (s["name"], s["at"], s["kind"], s["unit"]))
    functions(vanilla, mars, sites, symbols, out_dir)


def functions(vanilla, mars, sites, symbols, out_dir):
    """Whole-function view (added for docs/design/m1-mars-base.md): for every Fusion code address we patch or name,
    the vanilla function that contains it (extents from the function starts in ref/mars-fusion-asm/mf_u.sym, the
    next start ends a function) and how many of its bytes MARS changes. Writes build/mars-base/functions.json."""
    import re
    sym = os.path.join(ROOT, "ref", "mars-fusion-asm", "mf_u.sym")
    if not os.path.isfile(sym):
        print("functions: %s not found, skipped" % os.path.relpath(sym, ROOT))
        return
    starts = []
    with open(sym, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r"^([0-9A-Fa-f]{8}) (\S+)", line)
            if m and not m.group(2).startswith(".") and 0x08000000 <= int(m.group(1), 16) < 0x080A8000:
                starts.append((int(m.group(1), 16), m.group(2)))
    starts.sort()

    def containing(a):
        lo = [x for x in starts if x[0] <= a]
        if not lo:
            return None
        s0 = lo[-1]
        hi = [x[0] for x in starts if x[0] > s0[0]]
        return s0[0], (hi[0] if hi else s0[0] + 4), s0[1]

    rows = []
    for what, a in ([("site " + s["name"], int(s["at"], 16)) for s in sites]
                    + [("symbol " + s["name"], int(s["at"], 16)) for s in symbols if s["kind"] != "data"]):
        c = containing(a & ~1)
        if not c:
            continue
        lo, hi, name = c
        changed = [o for o in range(lo - BASE, hi - BASE) if vanilla[o] != mars[o]]
        rows.append({"what": what, "at": "0x%08X" % a, "function": name, "range": ["0x%08X" % lo, "0x%08X" % hi],
                     "bytes_changed_by_mars": len(changed),
                     "first_change": "0x%08X" % (BASE + changed[0]) if changed else None})
    with open(os.path.join(out_dir, "functions.json"), "w") as f:
        json.dump(rows, f, indent=1)
    print("functions containing our sites and code symbols that MARS changes (mf_u.sym extents):")
    for r in rows:
        if r["bytes_changed_by_mars"]:
            print("  %-40s %s in %s %s-%s: %d bytes, first %s" % (r["what"], r["at"], r["function"], r["range"][0],
                                                                 r["range"][1], r["bytes_changed_by_mars"],
                                                                 r["first_change"]))


if __name__ == "__main__":
    main()
