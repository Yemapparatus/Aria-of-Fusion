#!/usr/bin/env python3
"""Load, validate and print crossings/boundary-facts.json: what every boundary end asks of a hero.

  python3 tools/boundary_facts.py check     validate; every end in crossings/fusion.json and aria.json has a row
  python3 tools/boundary_facts.py table     one line per end
  python3 tools/boundary_facts.py counts    ends open both ways with nothing, per hero and world; areas with none

Exit status 1 on a validation error. The table is built by tools/spikes/bounds-facts/make_facts.py.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
FACTS = ROOT / "crossings" / "boundary-facts.json"
CROSSINGS = [ROOT / "crossings" / "fusion.json", ROOT / "crossings" / "aria.json"]

HEROES = ("samus", "soma")
DIRS = ("arrive", "leave")
EVIDENCE = ("emulator", "model", "reading")
WORDS = ("unknown", "disputed", "impossible")
KINDS = ("elevator", "tube", "passage", "transition room", "neighbour door", "area door", "test point", "alias")


def load(path=FACTS):
    with open(path) as f:
        return json.load(f)


def crossing_names(paths=CROSSINGS):
    names = set()
    for p in paths:
        d = json.load(open(p))
        for key in ("arrivals", "exits"):
            names.update(e["name"] for e in d[key])
    return names


def _check_need(where, n, errs):
    if not isinstance(n, dict):
        errs.append(f"{where}: not an object")
        return
    v = n.get("needs")
    if isinstance(v, str):
        if v not in WORDS:
            errs.append(f"{where}: needs word {v!r} not in {WORDS}")
    elif isinstance(v, list):
        for x in v:
            if isinstance(x, list):
                if not x or not all(isinstance(y, str) for y in x):
                    errs.append(f"{where}: bad alternative set {x!r}")
            elif not isinstance(x, str):
                errs.append(f"{where}: bad need {x!r}")
    else:
        errs.append(f"{where}: needs missing or of wrong type")
    if n.get("evidence") not in EVIDENCE:
        errs.append(f"{where}: evidence {n.get('evidence')!r} not in {EVIDENCE}")
    if not n.get("source"):
        errs.append(f"{where}: no source document")


def validate(doc, names=None):
    """Return a list of error strings (empty when the table is valid)."""
    errs = []
    ends = doc.get("ends")
    if not isinstance(ends, dict):
        return ["no 'ends' object"]
    for name, r in ends.items():
        kind = r.get("kind")
        if kind not in KINDS:
            errs.append(f"{name}: kind {kind!r} not in {KINDS}")
            continue
        if r.get("world") not in ("fusion", "aria"):
            errs.append(f"{name}: world {r.get('world')!r}")
        if kind == "alias":
            if r.get("alias_of") not in ends or ends[r["alias_of"]].get("kind") in ("alias", "test point"):
                errs.append(f"{name}: alias_of {r.get('alias_of')!r} is not a boundary row")
            continue
        if kind == "test point":
            continue
        if not (isinstance(r.get("areas"), list) and len(r["areas"]) == 2):
            errs.append(f"{name}: areas must name two areas")
        if not r.get("facing"):
            errs.append(f"{name}: no facing")
        for h in HEROES:
            for d in DIRS:
                _check_need(f"{name}.{h}.{d}", r.get(h, {}).get(d), errs)
    if names is not None:
        for n in sorted(names - set(ends)):
            errs.append(f"{n}: named in crossings/*.json but has no row")
    return errs


def boundary_rows(doc):
    return {n: r for n, r in doc["ends"].items() if r["kind"] not in ("alias", "test point")}


def is_open(n):
    return n["needs"] == []


def fmt(n):
    v = n["needs"]
    if isinstance(v, str):
        s = v
    elif not v:
        s = "-"
    else:
        s = " | ".join("+".join(x) if isinstance(x, list) else x for x in v) if any(
            isinstance(x, list) for x in v) else "+".join(v)
    return f"{s} [{n['evidence'][0]}]"


def counts(doc):
    rows = boundary_rows(doc)
    out = {}
    for world in ("fusion", "aria"):
        wr = {n: r for n, r in rows.items() if r["world"] == world}
        out[world] = {"ends": len(wr)}
        for h in HEROES:
            both = sorted(n for n, r in wr.items() if is_open(r[h]["arrive"]) and is_open(r[h]["leave"]))
            arrive = sorted(n for n, r in wr.items() if is_open(r[h]["arrive"]))
            areas = sorted({a for r in wr.values() for a in r["areas"][:1]})
            # An end belongs to its own area (the first one named), the area the hero walks into.
            open_areas = {wr[n]["areas"][0] for n in both}
            out[world][h] = {"open_both_ways": len(both), "open_arriving": len(arrive), "ends": both,
                             "areas_with_none": sorted(set(areas) - open_areas)}
    return out


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "check"
    doc = load()
    errs = validate(doc, crossing_names())
    if cmd == "check":
        for e in errs:
            print("ERROR", e)
        print(f"{len(doc['ends'])} rows, {len(boundary_rows(doc))} boundary ends, {len(errs)} errors")
        return 1 if errs else 0
    if cmd == "table":
        print(f"{'end':24} {'kind':10} {'face':12} {'Samus arrive':26} {'Samus leave':26} {'Soma arrive':26} "
              f"{'Soma leave':26} !")
        for n, r in boundary_rows(doc).items():
            print(f"{n:24} {r['kind'][:10]:10} {r['facing'][:12]:12} "
                  + " ".join(f"{fmt(r[h][d])[:26]:26}" for h in HEROES for d in DIRS)
                  + (" *" if r.get("disagreement") else ""))
        return 1 if errs else 0
    if cmd == "counts":
        print(json.dumps(counts(doc), indent=1))
        return 1 if errs else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
