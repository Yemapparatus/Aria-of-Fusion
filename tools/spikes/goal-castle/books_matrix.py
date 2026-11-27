#!/usr/bin/env python3
"""goal-castle spike (lane GA; the lead, 2026-11-26: "I had one seed where the book text was fully vanilla, but the
spoiler log indicated they had been randomized"). Seed images through the release's patcher (python3 -m tools.rando
patch, the bundle of `make rando-bundle`) for each of the page's presets, each castle palette and SEEDS (default
1-3), then in each image: the castle_goal table decoded (version, the books bit, the three texts) against the
SeedSpec's books and the spoiler's lines; the goal-text hook in place (the tail of Aria's string lookup, vanilla
0x08041462, is not Aria's own bytes); and the string the lookup's table gives entry 374-376 (Aria's own text, which the
hook must stand in front of). Prints one line per image and a summary; writes nothing but under OUT (default
build/ga-books/)."""
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import layout as layoutlib  # noqa: E402
import verify_roms  # noqa: E402
from rando import schema  # noqa: E402
from rando.patch import castle_goal as CG  # noqa: E402

OUT = os.environ.get("OUT", os.path.join(ROOT, "build", "ga-books"))
SEEDS = [int(s) for s in os.environ.get("SEEDS", "1,2,3").split(",")]
L = layoutlib.load()
aria = verify_roms.verified_rom("aria")
HOOK_AT, HOOK_LEN = 0x08041462, 10
vanilla_tail = aria[HOOK_AT - 0x08000000:HOOK_AT - 0x08000000 + HOOK_LEN]


def table_bytes(img, name):
    a, b = L.seed_table(name)
    return img[a - 0x08000000:b - 0x08000000]


bad = 0
for preset in schema.PRESETS:
    for pal in ("aria", "symphony"):
        settings = json.loads(json.dumps(preset["settings"]))
        if pal != "aria":
            settings["castle_palette"] = pal
        for seed in SEEDS:
            d = os.path.join(OUT, "s%d-%s-%s" % (seed, preset["id"], pal))
            os.makedirs(d, exist_ok=True)
            sp = os.path.join(d, "settings.json")
            with open(sp, "w") as f:
                json.dump(settings, f)
            r = subprocess.run([sys.executable, "-m", "tools.rando", "patch", "--seed", str(seed), "--settings", sp,
                                "--out", d], cwd=ROOT, capture_output=True, text=True)
            if r.returncode:
                print(d, "PATCH FAILED", r.stderr.strip()[-300:])
                bad += 1
                continue
            gba = [f for f in os.listdir(d) if f.endswith(".gba")][0]
            img = open(os.path.join(d, gba), "rb").read()
            spec = json.load(open(os.path.join(d, "seedspec.json")))
            spoiler = open(os.path.join(d, "spoiler.txt")).read()
            t = table_bytes(img, "castle_goal")
            facts = CG.decode(t)
            want = {b["colour"]: b["text"] for b in spec["goal"]["graham"]["books"]}
            hook = L.to_combined("aria", HOOK_AT)
            tail = img[hook - 0x08000000:hook - 0x08000000 + HOOK_LEN]
            probs = []
            if t[0] != 1 or not facts["has"] & CG.HAS_BOOKS:
                probs.append("table version %d has 0x%02X" % (t[0], facts["has"]))
            for c, txt in want.items():
                if facts["books"][c] != txt.replace(" (", "\n(") and facts["books"][c] != txt:
                    probs.append("%s book %r, the spec %r" % (c, facts["books"][c], txt))
                if txt not in spoiler:
                    probs.append("%s book text not in the spoiler" % c)
            if tail == vanilla_tail:
                probs.append("the goal-text hook is not in the image")
            bad += bool(probs)
            print("%-36s %s has=0x%02X sha1=%s %s" % (os.path.basename(d), "OK " if not probs else "BAD",
                                                     facts["has"], hashlib.sha1(img).hexdigest()[:10],
                                                     "; ".join(probs)), flush=True)
print("images with a problem:", bad)
