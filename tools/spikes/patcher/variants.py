#!/usr/bin/env python3
"""Lane P (R2) evidence: build a fixed set of image variants with one tree's tools/build_combined.py, and compare two
such sets outside the seed region (docs/design/m14-patcher.md).

    python3 tools/spikes/patcher/variants.py build --root TREE --out build/patcher/variants/<name>
    python3 tools/spikes/patcher/variants.py compare build/patcher/variants/<a> build/patcher/variants/<b>

TREE is a checkout of the repository (this one, or `git archive <commit>` unpacked under build/ with roms/, ref/,
.tools/, config.local.env and build/aria/aria-relocated.bin linked or copied in). The variants are the Makefile's
images and the build options the emulator checks use (cold-boot arrivals, test hooks, no save layer, the selector,
the bases, the pickup tables, the one pool, the swap rule, the ship). `compare` prints, per variant, whether the two
images are equal outside layout.json's seed region (of the tree it runs in), whether the first set's region is all
fill, and what the second set's header holds.
"""
import hashlib
import importlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))

DEMO_FE = {"start_arrival_samus": "fusion:md-s1-elev-s1", "start_arrival_soma": "aria:castle-corridor-00-00",
           "soma_start": "seeds/soma-demo-100.json"}
SAMUS_MODE = {"units": "all", "hero_units": True, "samus_mode": True, "fusion_base": "mars",
              "links": "crossings/links-samus-mode.json", "start_arrival_samus": "fusion:md-docking-bay-ship",
              "start_arrival_soma": "aria:castle-start-00-00", "samus_pickups": "seeds/samus-pickups.json",
              "soma_pickups": "seeds/soma-pickups.json"}
VARIANTS = {
    "combined": {},
    "demo": dict(DEMO_FE, hero_units=True, links="crossings/links-demo.json"),
    "demo-mars": dict(DEMO_FE, hero_units=True, links="crossings/links-demo.json", fusion_base="mars-demo"),
    "demo-mars-pickups": dict(DEMO_FE, hero_units=True, links="crossings/links-demo.json", fusion_base="mars-demo",
                              samus_pickups="seeds/samus-pickups.json", soma_pickups="seeds/soma-pickups.json"),
    "samus-mode": SAMUS_MODE,
    "samus-mode-one-pool": dict(SAMUS_MODE, one_pool=True),
    "nosave": {"save_layer": False},
    "selector": {"front_end": False, "hero_screen": False},
    "arrival-aria0": {"cold_boot_arrival": "aria:0", "front_end": False, "hero_screen": False},
    "arrival-fusion1-hooks": {"cold_boot_arrival": "fusion:1", "test_hooks": "fusion-to-aria", "front_end": False,
                              "hero_screen": False},
    "units-none": {"units": "none", "front_end": False},
    "units-fusion": {"units": "fusion"},
    "units-aria": {"units": "aria"},
    "mars-arrival": {"fusion_base": "mars", "cold_boot_arrival": "fusion:s1-west-tube", "front_end": False,
                     "hero_screen": False},
    "heroes-never": {"hero_units": True, "swap_rule": "never", "links": "crossings/links-demo.json"},
    "heroes-ship": {"hero_units": True, "ship_depart": True, "fusion_base": "mars"},
    "statue-loop": {"links": "crossings/links-statue-loop.json"},
}


def build(root, out):
    sys.path.insert(0, os.path.join(root, "tools"))
    bc = importlib.import_module("build_combined")
    out = os.path.abspath(out)
    res = {}
    for name, opts in VARIANTS.items():
        d = os.path.join(out, name)
        try:
            bc.build(out_dir=d, **opts)
            with open(os.path.join(d, "combined.gba"), "rb") as f:
                res[name] = hashlib.sha1(f.read()).hexdigest()
        except (bc.BuildError, SystemExit) as e:
            res[name] = "error: %s" % e
        print("%-24s %s" % (name, res[name]), flush=True)
    with open(os.path.join(out, "sha1.json"), "w") as f:
        json.dump(res, f, indent=1)


def compare(a, b):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import layout
    from rando.patch import header
    L = layout.load()
    r0, r1 = (next((r["start"], r["end"]) for r in L.regions if r["name"] == L.seed["region"]))
    o0, o1 = L.offset(r0), L.offset(r1 - 1) + 1
    h0, h1 = L.seed_table("header")
    bad = 0
    for name in VARIANTS:
        pa, pb = (os.path.join(x, name, "combined.gba") for x in (a, b))
        if not (os.path.isfile(pa) and os.path.isfile(pb)):
            print("%-24s missing" % name)
            bad += 1
            continue
        with open(pa, "rb") as f:
            ia = f.read()
        with open(pb, "rb") as f:
            ib = f.read()
        same = len(ia) == len(ib) and ia[:o0] == ib[:o0] and ia[o1:] == ib[o1:]
        fill_a = ia[o0:o1] == bytes([L.fill]) * (o1 - o0)
        written = [i for i in range(o0, o1) if ib[i] != L.fill]
        outside_header = [i for i in written if not L.offset(h0) <= i < L.offset(h1 - 1) + 1]
        try:
            hdr = header.decode(ib[L.offset(h0):L.offset(h1 - 1) + 1])
        except Exception as e:  # noqa: BLE001 - evidence script: report any decoding failure
            hdr = "no header (%s)" % e
        ok = same and fill_a and not outside_header
        bad += not ok
        print("%-24s outside the region %s; first set's region all fill: %s; second set: %d bytes written, %d outside"
              " the header; header %s" % (name, "EQUAL" if same else "DIFFERENT", fill_a, len(written),
                                          len(outside_header), hdr))
    print("%d of %d variants differ" % (bad, len(VARIANTS)) if bad else "all %d variants equal outside the seed region"
          % len(VARIANTS))
    return 1 if bad else 0


def main(argv):
    if len(argv) >= 1 and argv[0] == "build" and "--root" in argv and "--out" in argv:
        build(argv[argv.index("--root") + 1], argv[argv.index("--out") + 1])
        return 0
    if len(argv) == 3 and argv[0] == "compare":
        return compare(argv[1], argv[2])
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
