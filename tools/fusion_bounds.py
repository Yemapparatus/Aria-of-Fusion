#!/usr/bin/env python3
"""Fusion's horizontal sector boundaries as crossing ends (docs/design/m2-boundaries-fusion.md). Reads the user's ROM;
prints numbers and names only, never ROM bytes.

    python3 tools/fusion_bounds.py list            # the 20 horizontal ends: name, area/room/door, side, partner
    python3 tools/fusion_bounds.py append          # append an arrival and an exit record for every end not yet in
                                                   # crossings/fusion.json (matched by area/room/door; never reorders)
    python3 tools/fusion_bounds.py links PATH      # write a TEST links file that chains the ends: the exit of end k
                                                   # goes to the arrival of end k+1 (the last to the first)

Source: sAreaConnections (vanilla 0x083C8B90, mf src/data/connection_data.c): 3-byte records (source area, door,
destination area), ending at 0xFF. The partner door is the source door's dstDoor in the destination area's door list
(tools/fusion_doors.py). An end is horizontal when its trigger box is one block wide: a sector tube when it is two or
more blocks high, a one-block passage when it is one block high. Elevators (three blocks wide, one high) are not
listed here. The side comes from the sign of the door's xExit: positive = the door is at the room's left edge and
Samus walks right into the room.

Names: "<lo>-<hi>-<kind>-<side>", where lo/hi are the two areas in id order (md, s1-s6), kind is "tube" or
"passage", side is the area this end lies in. A second connection between the same two areas gets "-b" after the
kind. The record for Sector 1 room 49 door 107 already exists under the name "s1-west-tube" (the lead's example) and
is not appended again; its systematic name would be "s1-s3-tube-s1".
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fusion_doors  # noqa: E402
import projconfig  # noqa: E402
import verify_roms  # noqa: E402

AREA_CONNECTIONS = 0x083C8B90
AREA_TAG = ["md", "s1", "s2", "s3", "s4", "s5", "s6"]
FUSION_JSON = os.path.join(projconfig.ROOT, "crossings", "fusion.json")


def connections(rom):
    o, out = AREA_CONNECTIONS - 0x08000000, []
    while rom[o] != 0xFF:
        out.append((rom[o], rom[o + 1], rom[o + 2]))
        o += 3
    return out


def ends(rom):
    """The horizontal ends, each as a dict, in a stable order (by connection pair, then the lower area's side)."""
    tables = {a: fusion_doors.doors(rom, a) for a in range(fusion_doors.AREAS)}
    pairs = {}
    for sa, sd, da in connections(rom):
        if sa >= fusion_doors.AREAS or da >= fusion_doors.AREAS:
            continue
        d = tables[sa][sd]
        w, h = d["x"][1] - d["x"][0] + 1, d["y"][1] - d["y"][0] + 1
        if w != 1:
            continue                                  # an elevator
        kind = "tube" if h >= 2 else "passage"
        key = tuple(sorted([(sa, sd), (da, d["dst_door"])]))
        pairs[key] = kind
    out, seen = [], {}
    for key in sorted(pairs, key=lambda k: (k[0][0], k[1][0], k[0][1])):
        kind = pairs[key]
        (la, ld), (ha, hd) = key
        base = "%s-%s-%s" % (AREA_TAG[la], AREA_TAG[ha], kind)
        n = seen.get(base, 0)
        seen[base] = n + 1
        stem = base + ("-" + "abcdefgh"[n] if n else "")
        for (a, di), (pa, pd) in (((la, ld), (ha, hd)), ((ha, hd), (la, ld))):
            d = tables[a][di]
            out.append({"name": "%s-%s" % (stem, AREA_TAG[a]), "kind": kind, "area": a, "room": d["room"],
                        "door": di, "edge": "left" if d["exit"][0] > 0 else "right",
                        "walk_in": "RIGHT" if d["exit"][0] > 0 else "LEFT",
                        "trigger_blocks": {"x": d["x"], "y": d["y"]}, "arrive_xy": d["arrive_xy"],
                        "partner": {"area": pa, "room": tables[pa][pd]["room"], "door": pd}})
    return out


def records(e):
    side = "left" if e["edge"] == "left" else "right"
    p = e["partner"]
    what = "sector tube" if e["kind"] == "tube" else "one-block passage (16 px high)"
    arr = {"name": e["name"], "comment": "Horizontal boundary (tools/fusion_bounds.py): %s, area %d room %d, entering "
           "through door %d at the room's %s edge, walking %s. Vanilla partner %d/%d/d%d."
           % (what, e["area"], e["room"], e["door"], side, e["walk_in"].lower(), p["area"], p["room"], p["door"]),
           "area": e["area"], "room": e["room"], "door": e["door"], "event": 0, "security": 0}
    ex = {"name": e["name"], "comment": "Horizontal boundary (tools/fusion_bounds.py): leaving area %d room %d through "
          "%s door %d (AREA_CONNECTION; vanilla destination %d/%d/d%d)."
          % (e["area"], e["room"], what, e["door"], p["area"], p["room"], p["door"]),
          "area": e["area"], "room": e["room"], "door": e["door"]}
    return arr, ex


def _key(r):
    return (r["area"], r["room"], r["door"])


def append(rom):
    """Append missing records at the end of the lists. Re-reads the file right before writing; changes nothing else."""
    es = ends(rom)
    with open(FUSION_JSON, encoding="utf-8") as f:
        text = f.read()
    d = json.loads(text)
    have_a = {_key(a) for a in d["arrivals"]}
    have_x = {_key(x) for x in d["exits"]}
    new_a, new_x = [], []
    for e in es:
        a, x = records(e)
        if _key(a) not in have_a:
            new_a.append(a)
        if _key(x) not in have_x:
            new_x.append(x)
    if not new_a and not new_x:
        print("crossings/fusion.json: all %d horizontal ends present" % len(es))
        return 0
    # Splice into the text so nothing already there is reformatted: before the closing "]" of each list.
    text = _splice(text, "arrivals", new_a, d["arrivals"])
    text = _splice(text, "exits", new_x, d["exits"])
    json.loads(text)                                  # still valid JSON
    with open(FUSION_JSON, "w", encoding="utf-8") as f:
        f.write(text)
    print("appended %d arrivals, %d exits" % (len(new_a), len(new_x)))
    return 0


def _splice(text, listname, recs, existing):
    if not recs:
        return text
    start = text.index('"%s"' % listname)
    i = text.index("[", start)
    depth, j = 0, i
    while True:                                       # find the matching "]" (strings hold no brackets here)
        c = text[j]
        if c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                break
        j += 1
    body = text[:j].rstrip()
    lines = []
    for r in recs:
        head = {k: r[k] for k in ("name", "comment")}
        rest = {k: v for k, v in r.items() if k not in head}
        lines.append("    " + json.dumps(head)[:-1] + ",\n     " + json.dumps(rest)[1:])
    sep = ",\n" if existing else "\n"
    return body + sep + ",\n".join(lines) + "\n  " + text[j:]


def chain_links(rom, path, names=None):
    """A test links file: exit of end k -> arrival of end k+1 (cyclic), over the given end names (default: all)."""
    es = [e for e in ends(rom) if names is None or e["name"] in names]
    with open(FUSION_JSON, encoding="utf-8") as f:
        d = json.load(f)
    byk = {_key(a): a["name"] for a in d["arrivals"]}
    bykx = {_key(x): x["name"] for x in d["exits"]}
    links = []
    for i, e in enumerate(es):
        n = es[(i + 1) % len(es)]
        links.append({"exit": "fusion/" + bykx[_key(e)], "arrival": "fusion/" + byk[_key(n)]})
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"comment": "TEST links (tools/fusion_bounds.py links); not the game's.", "links": links}, f,
                  indent=1)
    return links


def main(argv):
    rom = verify_roms.verified_rom("fusion")
    if argv[:1] == ["list"]:
        for e in ends(rom):
            print(json.dumps(e))
        return 0
    if argv[:1] == ["append"]:
        return append(rom)
    if argv[:1] == ["links"] and len(argv) == 2:
        chain_links(rom, argv[1])
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
