"""The generator's command line (see tools/rando/gen/__init__.py). Writes SEEDSPEC and the spoiler into OUT (default
build/rando/<seed>/): seedspec.json and spoiler.txt. `schema` prints the settings schema for the web page."""
import argparse
import json
import os
import sys

from .gen import core
from .gen import data as D
from .gen import settings as S


def load_settings(path):
    if not path:
        return {}
    with open(path, encoding="utf-8") as f:
        s = json.load(f)
    c = s.get("crossings")
    if isinstance(c, dict) and c.get("mode") == "links" and "path" in c:   # a links file: its links, embedded
        p = c["path"] if os.path.isabs(c["path"]) else os.path.join(os.path.dirname(os.path.abspath(path)), c["path"])
        if not os.path.exists(p):
            p = os.path.join(D.repo_root(), c["path"])
        with open(p, encoding="utf-8") as f:
            s["crossings"] = {"mode": "links", "links": [{"exit": l["exit"], "arrival": l["arrival"]}
                                                         for l in json.load(f)["links"]]}
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m tools.rando", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate", help="write a seed's SeedSpec and spoiler")
    g.add_argument("--seed", type=int)
    g.add_argument("--code", help="a seed code (gives the seed and the settings)")
    g.add_argument("--settings", help="a settings JSON file (only what differs from the defaults)")
    g.add_argument("--out", help="output directory (default build/rando/<seed>)")
    g.add_argument("--bundle", help="the release's code bundle, part of the data version (default %s, if it is "
                                    "there)" % D.DEFAULT_BUNDLE)
    pt = sub.add_parser("patch", help="the image and its spoiler from your two ROMs and a seed (R2 lane P; "
                                      "docs/design/m14-patcher.md 6)")
    pt.add_argument("--seed", type=int)
    pt.add_argument("--code", help="a seed code (gives the seed and the settings)")
    pt.add_argument("--settings", help="a settings JSON file (only what differs from the defaults)")
    pt.add_argument("--out", help="output directory (default build/rando/<seed>)")
    from . import patch_cli
    patch_cli.add_arguments(pt)
    c = sub.add_parser("code", help="print the seed code for a seed and settings")
    c.add_argument("--seed", type=int, required=True)
    c.add_argument("--settings")
    c.add_argument("--bundle", help="the release's code bundle, part of the data version (default %s, if it is "
                                    "there)" % D.DEFAULT_BUNDLE)
    sub.add_parser("schema", help="print the settings schema the web page builds its form from (JSON; "
                                  "docs/design/m16-web-page.md 3)")
    a = ap.parse_args(argv)
    if a.cmd == "schema":
        from . import schema
        print(schema.schema_json())
        return 0
    # the data version covers the code bundle the image is made with (gen/data.py): the one given, else the default
    data = D.load_dir(bundle_sha256=D.bundle_hash(a.bundle or os.path.join(D.repo_root(), D.DEFAULT_BUNDLE)))
    try:
        if a.cmd == "code":
            print(S.encode(a.seed, S.resolve(load_settings(a.settings)), data.tag))
            return 0
        if a.code:
            if a.seed is not None or a.settings:
                ap.error("--code gives the seed and the settings; leave out --seed and --settings")
            seed, settings, tag = S.decode(a.code)
            if tag != data.tag:
                print("warning: the code was made with data %s, this is %s: the seed may differ" % (tag, data.tag),
                      file=sys.stderr)
        elif a.seed is None:
            ap.error("--seed or --code is needed")
        else:
            seed, settings = a.seed, load_settings(a.settings)
        r = core.generate(settings, seed, data)
    except (S.SettingsError, ValueError, RuntimeError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    if a.cmd == "patch":
        from .patch import PatchError
        try:
            patch_cli.patch(a, r, seed)
        except PatchError as e:
            print("error: %s" % e, file=sys.stderr)
            return 1
        return 0
    out = a.out or os.path.join(D.repo_root(), "build", "rando", str(seed))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "seedspec.json"), "w", encoding="utf-8") as f:
        f.write(r.spec_json())
    with open(os.path.join(out, "spoiler.txt"), "w", encoding="utf-8") as f:
        f.write(r.spoiler)
    beat = ", ".join("%s: %s" % (h, "beatable" if rep["beatable"] else "NOT beatable") for h, rep in r.report.items())
    print("seed %d (%s): %s -> %s" % (seed, r.code, beat, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
