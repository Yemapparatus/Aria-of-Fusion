#!/usr/bin/env python3
"""List SoundPlay(...) calls in the Fusion decomp with the enclosing function and the
preceding comment/condition line, to name the sounds Samus uses. Reads ref/mf only."""
import re, sys, pathlib
root = pathlib.Path(__file__).resolve().parents[3]
files = sys.argv[1:] or ["src/samus.c", "src/projectile.c"]
fn_re = re.compile(r'^[A-Za-z_][\w\s\*]*\s\**(\w+)\(.*\)\s*$')
for f in files:
    lines = (root / "ref/mf" / f).read_text(errors="replace").splitlines()
    cur = "?"
    for i, l in enumerate(lines):
        m = fn_re.match(l)
        if m and not l.startswith(("if", "else", "return")):
            cur = m.group(1)
        for s in re.findall(r'SoundPlay\w*\((SOUND_\w+)', l):
            ctx = lines[i-1].strip() if i else ""
            print(f"{f}:{i+1}\t{s}\t{cur}\t{ctx[:70]}")
