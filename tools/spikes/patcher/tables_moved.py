#!/usr/bin/env python3
"""Lane P (R2) evidence for step 2: the code reads the same table bytes after the tables moved into the seed region.

    python3 tools/spikes/patcher/tables_moved.py build/patcher/variants/<before> build/patcher/variants/<after>

<before> holds variants built while the generated tables were still assembled into the units (cc13e67 or 9f8c748),
<after> the same variants built through the seed tables (tools/spikes/patcher/variants.py builds both). For every
unit of every variant and every label of every table it links (combined.json "seed" "linked" and "symbols"): the
bytes at the label's address in the unit before (its ELF, through nm) and at its seed-region address after, over the
label's span (to the next label of the table, or the table's end), must be equal. Also: every label the unit had
before it has after, and no unit still holds a copy of a table.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import layout  # noqa: E402
import projconfig  # noqa: E402


def nm(elf):
    out = {}
    for ln in subprocess.run([projconfig.tool(projconfig.load(), "nm"), elf], capture_output=True, text=True,
                             check=True).stdout.splitlines():
        p = ln.split()
        if len(p) == 3:
            out[p[2]] = (int(p[0], 16), p[1])
    return out


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 1
    L = layout.load()
    before, after = argv
    bad = checked = 0
    for v in sorted(os.listdir(after)):
        ja, jb = os.path.join(after, v, "combined.json"), os.path.join(before, v, "combined.json")
        if not (os.path.isfile(ja) and os.path.isfile(jb)):
            continue
        with open(ja) as f:
            ia = json.load(f)
        with open(jb) as f:
            ib = json.load(f)
        with open(os.path.join(after, v, "combined.gba"), "rb") as f:
            img_a = f.read()
        with open(os.path.join(before, v, "combined.gba"), "rb") as f:
            img_b = f.read()
        syms = {k: int(x, 16) for k, x in ia["seed"]["symbols"].items()}
        ends = {}
        for t in L.seed["tables"]:
            mine = sorted(a for a in syms.values() if t["start"] <= a < t["end"])
            o = L.offset(t["start"])
            data_end = t["start"] + 0x10 + int.from_bytes(img_a[o + 4:o + 8], "little")
            for i, a in enumerate(mine):
                ends[a] = mine[i + 1] if i + 1 < len(mine) else data_end
        for unit, tables in sorted(ia["seed"]["linked"].items()):
            old = nm(os.path.join(ROOT, ib["units"][unit]["elf"]))
            new = nm(os.path.join(ROOT, ia["units"][unit]["elf"]))
            for t in tables:
                lo, hi = L.seed_table(t)
                for name, a in sorted(syms.items()):
                    if not lo <= a < hi:
                        continue
                    if name not in old:
                        print("%s %s: %s is new (not in the unit before)" % (v, unit, name))
                        bad += 1
                        continue
                    ob, n = old[name][0], ends[a] - a
                    # a label given a capacity (asmtables.CAPACITY) is longer now: compare its span before
                    after_old = sorted(old[x][0] for x in syms if x in old and x != name and lo <= syms[x] < hi
                                       and old[x][0] >= ob)
                    if after_old:
                        n = min(n, after_old[0] - ob)
                    same = img_b[L.offset(ob):L.offset(ob) + n] == img_a[L.offset(a):L.offset(a) + n]
                    absolute = new.get(name, (None, ""))[1] == "A" and new[name][0] == a
                    checked += 1
                    if not (same and absolute):
                        bad += 1
                        print("%s %s: %s %s" % (v, unit, name, "bytes differ" if not same else "not linked there"))
            # every table label the unit had before is linked now
            for name, (a, kind) in old.items():
                if name in syms and name not in new:
                    print("%s %s: %s lost" % (v, unit, name))
                    bad += 1
    print("%d labels compared, %d bad" % (checked, bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
