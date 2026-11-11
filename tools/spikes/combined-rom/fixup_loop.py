#!/usr/bin/env python3
"""fixup_loop.py - combined-rom spike: oracle-free "scanner + poison window + dynamic fix-up" iteration.

  python3 -I tools/spikes/combined-rom/fixup_loop.py ARIA.gba --kind f3 --iters 4 --work build/combined-rom/fixup-f3

Each iteration: build the +8 MiB image from the scanner set plus extra.txt, drive it (drive.py, diff against the
vanilla reference run in build/combined-rom/vanilla), then harvest evidence from the RAM dumps of the last
checkpoint reached:
  * stale old-window values: words in [0x08000000, 0x08800000) that are not byte-pattern data (some byte >= 0x40)
    and, when a vanilla dump of the same checkpoint exists, are equal in both runs (not relocated);
  * every ROM word (any alignment) whose value equals such a stale value and that is not yet in the set is added
    to extra.txt.
Stops when the flow completes with zero divergence, when no new site is found, or after --iters. Uses NO oracle.
"""
import argparse
import json
import os
import re
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import build_reloc as br  # noqa: E402

ROM_BASE = 0x08000000


def bytey(v):
    return all(((v >> s) & 0xFF) < 0x40 for s in (0, 8, 16))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("aria")
    ap.add_argument("--kind", default="f3")
    ap.add_argument("--iters", type=int, default=4)
    ap.add_argument("--work", required=True)
    ap.add_argument("--ref", default="build/combined-rom/vanilla")
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    rom = open(a.aria, "rb").read()
    al, f1, f3 = br.scanner_sets(rom)
    base = {"f1": f1, "f3": f3, "all": al}[a.kind]
    extra_p = os.path.join(a.work, "extra.txt")
    extra = set()
    if os.path.exists(extra_p):
        extra = {int(x, 16) - ROM_BASE for x in open(extra_p).read().split()}
    py = sys.executable
    for it in range(a.iters):
        with open(extra_p, "w") as f:
            f.write("".join("%08X\n" % (ROM_BASE + o) for o in sorted(extra)))
        img = os.path.join(a.work, "img.gba")
        subprocess.run([py, "-I", os.path.join(HERE, "build_reloc.py"), a.aria, "--delta", "0x800000", "--sites", a.kind,
                        "--extra", extra_p, "--out", img], check=True, stdout=subprocess.DEVNULL)
        run = os.path.join(a.work, "run%d" % it)
        out = subprocess.run([py, "-I", os.path.join(HERE, "drive.py"), img, "--delta", "0x800000", "--out", run,
                              "--ref", a.ref, "--label", "%s-it%d" % (a.kind, it)], capture_output=True, text=True,
                             timeout=120)
        d = json.loads(out.stdout.strip().splitlines()[-1])
        steps = d["steps"]
        last = "tour" if "tour" in steps else ("control" if "control" in steps else "abort")
        div = None
        if d.get("diff") and last in ("tour", "control"):
            dd = d["diff"][last]
            div = {k: (v["divergent"] if "divergent" in v else v.get("differing_bytes")) for k, v in dd.items()
                   if isinstance(v, dict)}
        # harvest evidence from every checkpoint reached
        refsteps = json.load(open(os.path.join(a.ref, "summary.json")))["steps"]
        stale, ranges = set(), set()
        for cp in ("control", "tour", "abort"):
            if cp not in steps:
                continue
            same_frame = cp in refsteps and refsteps[cp]["frame"] == steps[cp]["frame"]
            for rn, ad in (("ewram", 0x02000000), ("iwram", 0x03000000)):
                fb = os.path.join(run, "%s-%s.bin" % (cp, rn))
                if not os.path.exists(fb):
                    continue
                b = open(fb, "rb").read()
                wb = struct.unpack("<%dI" % (len(b) // 4), b)
                wa = None
                if same_frame:
                    wa = struct.unpack("<%dI" % (len(b) // 4), open(os.path.join(a.ref, "%s-%s.bin" % (cp, rn)), "rb").read())
                for i, v in enumerate(wb):
                    if ROM_BASE <= v < ROM_BASE + 0x651200 and not bytey(v) and (wa is None or wa[i] == v):
                        stale.add(v)
                    if (v & 0xFF00FF00) == 0xDE00DE00:   # poison copied into RAM: decode its 128-byte source block
                        k = (((v >> 16) & 0xFF) << 8) | (v & 0xFF)
                        ranges.add(k * 128)
        new = set()
        for v in stale:
            for m in re.finditer(re.escape(struct.pack("<I", v)), rom):
                o = m.start()
                if o not in base and o not in extra:
                    new.add(o)
        if ranges:
            # pointers whose value lies in a poisoned block that was read (128-byte granularity, block and the one before)
            words = struct.unpack("<%dI" % (len(rom) // 4), rom)
            want = set()
            for r0 in ranges:
                want.add(r0 >> 7)
                want.add((r0 >> 7) - 1)
            for i, v in enumerate(words):
                if ROM_BASE <= v < ROM_BASE + 0x651200 and ((v - ROM_BASE) >> 7) in want and 4 * i not in base \
                        and 4 * i not in extra:
                    new.add(4 * i)
        print(json.dumps({"iter": it, "result": d["result"], "frames": d["frames"],
                          "reached": [k for k in steps if k != "tour_rooms"],
                          "rooms_entered": sum(r["entered"] for r in steps.get("tour_rooms", [])),
                          "divergence": div, "stale_values": len(stale), "poison_blocks": len(ranges), "new_sites": len(new)}))
        sys.stdout.flush()
        if not new:
            break
        extra |= new
    with open(extra_p, "w") as f:
        f.write("".join("%08X\n" % (ROM_BASE + o) for o in sorted(extra)))


if __name__ == "__main__":
    main()
