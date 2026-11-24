#!/usr/bin/env python3
"""The page's image equals the command line's (round R3, lane W2, the first part of W3 (1); docs/design/m16-web-python.md 5).

    python3 tools/web_equal.py [--seeds 1,2,3] [--mutate table-byte]          (make web-equal, after make web-pack)

For each seed, the command line (`python3 -m tools.rando patch --seed N`, a child process, timed, its peak memory
read) and the page's worker (build/web/site/worker/rando-worker.js with Pyodide, headless under Node: NODE in the
configuration; tools/web_equal_node.js) make the image. The worker builds the first and last seeds from the seed and
the default settings, and the middle one from the command line's seed code, as a shared seed is built; that one
with the castle palette Symphony of the Colors (batch 8, lane P: the option on for one seed, its code carrying it). Each pair must
be equal byte for byte, with the same SHA-1, seed code and spoiler. Also checked through the worker: the schema (its
fields as tools/rando/schema.py gives them); a seed
code decoded; a mistyped code (kind "code"); a code of another data version (kind "version", naming it); a wrong ROM
(kind "rom"); the data version is the pack's; no native extension is loaded and no module of jsonschema, referencing or
rpds-py (MARS's validation, not on the patch path) is imported. Results: build/web-equal/summary.json.

Mutation: --mutate table-byte changes one byte of Aria's crossing table (aria_arrivals, the bundle's address) in the
worker's first image before the comparison; the check must fail.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

_TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _TOOLS)
import projconfig  # noqa: E402
from rando.gen import settings as S  # noqa: E402

ROOT = projconfig.ROOT
SITE = os.path.join(ROOT, "build", "web", "site")
OUT = os.path.join(ROOT, "build", "web-equal")

CLI = r"""
import json, resource, runpy, sys, time
seed, out = sys.argv[1], sys.argv[2]
sys.argv = ["tools.rando", "patch", "--seed", seed, "--out", out] + (["--settings", sys.argv[3]] if len(sys.argv) > 3
                                                                   else [])
t = time.time()
try:
    runpy.run_module("tools.rando", run_name="__main__")
    rc = 0
except SystemExit as e:
    rc = e.code or 0
print(json.dumps({"rc": rc, "seconds": round(time.time() - t, 2),
                  "max_rss": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024}))
"""


def _read(p):
    with open(p, "rb") as f:
        return f.read()


PALETTE_SETTINGS = {"castle_palette": "symphony"}     # batch 8: the middle seed's settings


def cli(seed, out, settings=None):
    os.makedirs(out, exist_ok=True)
    extra = []
    if settings:
        sp = os.path.join(out, "settings.json")
        with open(sp, "w", encoding="utf-8") as f:
            json.dump(settings, f)
        extra = [sp]
    r = subprocess.run([sys.executable, "-c", CLI, str(seed), out] + extra, cwd=ROOT, capture_output=True, text=True,
                       timeout=600)
    m = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {"rc": r.returncode}
    if m["rc"] != 0:
        raise SystemExit("the command line failed on seed %s:\n%s" % (seed, r.stderr[-2000:]))
    with open(os.path.join(out, "patch-report.json"), encoding="utf-8") as f:
        rep = json.load(f)
    img = _read(os.path.join(out, rep["image"]))
    with open(os.path.join(out, "seedspec.json"), encoding="utf-8") as f:
        code = json.load(f)["seed_code"]
    with open(os.path.join(out, "spoiler.txt"), encoding="utf-8") as f:
        spoiler = f.read()
    return {"seed": seed, "code": code, "sha1": hashlib.sha1(img).hexdigest(), "image": img, "spoiler": spoiler,
            "seconds": m["seconds"], "max_rss": m["max_rss"]}


def stages(progress):
    """Seconds per step of each build, from the worker's progress messages: [{step text: seconds}]."""
    out, cur = [], None
    for i, (stage, _, text, t) in enumerate(progress):
        if stage == "check":
            cur = {}
            out.append(cur)
        if cur is not None and i + 1 < len(progress) and stage not in ("done", "load"):
            cur[text] = round(progress[i + 1][3] - t, 2)
    return [s for s in out if s]


def node():
    cfg = projconfig.load()
    n = projconfig.path(cfg, "NODE")
    if not n or not os.path.isfile(n):
        raise SystemExit("Node.js is needed (config key NODE; diamondsoul's prebuilt binary, run in place)")
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seeds", default="1,2,3")
    ap.add_argument("--mutate", choices=("table-byte",))
    a = ap.parse_args(argv)
    seeds = [int(s) for s in a.seeds.split(",")]
    pack_path = os.path.join(SITE, "py", "pack.json")
    if not os.path.isfile(pack_path):
        raise SystemExit("no packed site at %s: make web-pack" % os.path.relpath(SITE, ROOT))
    with open(pack_path, encoding="utf-8") as f:
        pack = json.load(f)
    cfg = projconfig.load()
    P, res = [], {"seeds": seeds, "pyodide": pack["pyodide"], "dataVersion": pack["dataVersion"]}

    made = {s: cli(s, os.path.join(OUT, "cli", str(s)), PALETTE_SETTINGS if 0 < i < len(seeds) - 1 else None)
            for i, s in enumerate(seeds)}
    res["cli"] = {s: {k: m[k] for k in ("code", "sha1", "seconds", "max_rss")} for s, m in made.items()}

    other_tag = "0000" if pack["dataTag"] != "0000" else "ffff"
    other = S.encode(seeds[0], {}, other_tag)
    builds = [{"code": made[s]["code"]} if 0 < i < len(seeds) - 1 else {"seed": s} for i, s in enumerate(seeds)]
    wout = os.path.join(OUT, "web")
    os.makedirs(wout, exist_ok=True)
    job = {"site": SITE, "fusion": projconfig.require(cfg, "FUSION_ROM"), "aria": projconfig.require(cfg, "ARIA_ROM"),
           "out": wout, "builds": builds, "decode": [made[seeds[0]]["code"], "AOF1-mistyped", other], "badRom": True}
    with open(os.path.join(wout, "job.json"), "w", encoding="utf-8") as f:
        json.dump(job, f, indent=1)
    t = time.time()
    r = subprocess.run([node(), os.path.join(_TOOLS, "web_equal_node.js"), os.path.join(wout, "job.json")], cwd=ROOT,
                       capture_output=True, text=True, timeout=900)
    res["node_seconds"] = round(time.time() - t, 1)
    if r.returncode != 0:
        raise SystemExit("the headless worker failed:\n%s" % (r.stderr[-3000:] or r.stdout[-3000:]))
    with open(os.path.join(wout, "web-result.json"), encoding="utf-8") as f:
        w = json.load(f)

    ready = w["ready"]
    res["web_init_seconds"], res["web_max_rss"] = w["initSeconds"], w["maxRSS"]
    if ready.get("type") != "ready" or ready["dataVersion"] != pack["dataVersion"]:
        P.append("init: %r (the pack's data version is %s)" % (ready, pack["dataVersion"]))
    sys.path.insert(0, ROOT)
    from tools.rando import schema as SCH
    if w["schema"].get("type") != "schema" or w["schema"]["schema"]["fields"] != SCH.settings_schema()["fields"]:
        P.append("schema: not tools/rando/schema.py's (%s)" % str(w["schema"])[:200])
    res["web"] = {}
    for s, b in zip(seeds, w["builds"]):
        if b.get("type") != "done":
            P.append("seed %d: the worker answered %r" % (s, b.get("answer")))
            continue
        img = bytearray(_read(b["file"]))
        if a.mutate == "table-byte" and s == seeds[0]:
            with open(os.path.join(ROOT, "build", "rando", "bundle", "bundle.json"), encoding="utf-8") as f:
                at = int(json.load(f)["seed_symbols"]["aria_arrivals"], 0) - 0x08000000
            img[at] ^= 0x01
            res["mutation"] = "one byte of aria_arrivals (0x%08X) changed in the worker's image of seed %d" % (
                0x08000000 + at, s)
        c = made[s]
        sha = hashlib.sha1(img).hexdigest()
        res["web"][s] = {"asked": b["asked"], "sha1": sha, "code": b["code"], "seconds": b["seconds"],
                         "wasm_memory": b["stats"]["wasmMemory"], "transferred_in": b["transferredIn"]}
        if bytes(img) != c["image"]:
            pages = [i for i in range(0, len(img), 0x1000) if img[i:i + 0x1000] != c["image"][i:i + 0x1000]]
            P.append("seed %d: the worker's image differs from the command line's (SHA-1 %s, %s; first pages %s)" % (
                s, sha[:8], c["sha1"][:8], ", ".join("0x%08X" % (0x08000000 + p) for p in pages[:4])))
        if b["sha1"] != c["sha1"] or b["code"] != c["code"] or b["seed"] != s:
            P.append("seed %d: the worker says SHA-1 %s, code %s, seed %s; the command line %s, %s" % (
                s, b["sha1"][:8], b["code"], b["seed"], c["sha1"][:8], c["code"]))
        with open(b["file"].replace(".gba", ".spoiler.txt"), encoding="utf-8") as f:
            if f.read() != c["spoiler"]:
                P.append("seed %d: the spoiler differs" % s)
        if b["filename"] != "Metroidvania - Aria of Fusion Randomizer %s.gba" % c["code"]:
            P.append("seed %d: file name %r" % (s, b["filename"]))
        if not b["transferredIn"]:
            P.append("seed %d: the ROMs were copied into the worker, not transferred" % s)
    d0, d1, d2 = (x["answer"] for x in w["decodes"])
    if d0.get("type") != "decoded" or d0["seed"] != seeds[0] or d0["dataVersion"] != pack["dataVersion"]:
        P.append("decode of seed %d's code: %r" % (seeds[0], d0))
    if d1.get("kind") != "code":
        P.append("a mistyped code: %r" % d1)
    if d2.get("kind") != "version" or d2.get("version") != other_tag:
        P.append("a code of data %s: %r" % (other_tag, d2))
    if w["badRom"].get("kind") != "rom":
        P.append("a wrong ROM: %r" % w["badRom"])
    pr = w["probe"]["result"]
    res["probe"] = dict(pr, loadedPackages=w["probe"]["loadedPackages"])
    if pr["native"] or pr["blocked_present"] or w["probe"]["loadedPackages"] != pack["pyodide"]["packages"]:
        P.append("loaded in Python: native %s, MARS's validation %s, packages %s" % (
            pr["native"], pr["blocked_present"], w["probe"]["loadedPackages"]))
    res["progress"] = w["progress"]
    res["stages"] = stages(w["progress"])
    res["problems"] = P
    with open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    for s in seeds:
        c, x = made[s], res["web"].get(s, {})
        print("seed %d: command line %s in %.1f s (peak %d MiB); worker %s in %.1f s (Python's memory %d MiB)%s" % (
            s, c["sha1"][:8], c["seconds"], c["max_rss"] >> 20, x.get("sha1", "-")[:8], x.get("seconds", 0),
            (x.get("wasm_memory") or 0) >> 20, ", from its code" if "code" in x.get("asked", {}) else ""))
    print("worker: init %.1f s, Node's peak memory %d MiB, Python %s, loaded %s, native extensions %s" % (
        w["initSeconds"], w["maxRSS"] >> 20, pr["python"], w["probe"]["loadedPackages"], pr["native"] or "none"))
    if res["stages"]:
        print("worker, seed %d's steps: %s" % (seeds[0], "; ".join("%s %.1f s" % kv for kv in res["stages"][0].items())))
    if P:
        print("FAIL:\n  " + "\n  ".join(P))
        return 1
    print("PASS: the worker's images equal the command line's")
    return 0


if __name__ == "__main__":
    sys.exit(main())
