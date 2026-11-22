#!/usr/bin/env python3
"""Build a seeded Fusion ROM with MARS's own per-seed patcher (mars-patcher, GPL-3.0, run in place).

    python3 tools/mars_seed.py show SEED.json           # the patch data MARS's patcher will be given (summary)
    python3 tools/mars_seed.py build SEED.json OUT.gba  # OUT must be inside build/
    python3 tools/mars_seed.py check ROM LINKS [SEED]   # every Fusion end LINKS uses still matches in ROM

A seed file (seeds/*.json) is this project's own short description:
    name, seed_hash          a label, and the 8 characters MARS shows as the seed hash
    placement                "vanilla": every item location keeps the item the original game has there. The list of
                             locations is read from the patcher's own data at build time; none of it is copied here.
    omit_major_sources       major locations left out of the patch data (the patcher's schema takes exactly 23 of the
                             24 it lists; one left out keeps the base patch's default)
    required_metroid_count   passed through
    fusion_bounds            optional {links, elevators, shortcuts, rng}: the Fusion ends the links file uses keep
                             their vanilla pairing (so they stay AREA_CONNECTION doors our exit hook sees); the
                             others are "vanilla" or "shuffle"d among themselves with rng. elevator_connections and
                             sector_shortcuts are generated from it and may then not be set under "mars".
    mars                     more top-level fields of MARS's patch data, passed through as they are (starting_items,
                             starting_location, door_locks, tank_increments, ...); the patcher validates them

What runs: the patcher is a pinned clone outside the repository's committed files (config key MARS_PATCHER, default
ref/mars-patcher-py); its Python packages come from .tools/mars-pydeps (tools/pydeps.py; `make mars-pydeps`); its
base patch is the same local m4rs.bps the "mars" Fusion base uses (config key MARS_BASE_PATCH), which the patcher
applies itself before writing the seed's data. Since R2 (lane P) the patcher runs in this process
(tools/rando/patch/mars.py seeded_base: MARS's patch_mf on the ROM in memory, the patch data validated first here),
with those two folders first on sys.path and no cache files written beside its sources; before, it ran as a child
Python. Nothing of the patcher, its data or its output is committed; outputs go under build/.
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projconfig  # noqa: E402
import pydeps  # noqa: E402

PATCHER_SRC = ("src",)
LOCATIONS = ("src", "mars_patcher", "mf", "data", "locations.json")
OWN_KEYS = {"comment", "name", "seed_hash", "placement", "omit_major_sources", "omit_comment",
            "required_metroid_count", "mars", "fusion_bounds"}
RESERVED_IN_MARS = {"seed_hash", "locations", "required_metroid_count"}
DERIVED_IN_MARS = {"elevator_connections", "sector_shortcuts"}
CONNECTIONS_PY = ("src", "mars_patcher", "mf", "connections.py")


class SeedError(RuntimeError):
    pass


def patcher_dir(cfg=None):
    cfg = cfg or projconfig.load()
    p = projconfig.path(cfg, "MARS_PATCHER")
    if not p or not os.path.isfile(os.path.join(p, *LOCATIONS)):
        raise SeedError("MARS's patcher (config key MARS_PATCHER) not found at %s"
                        % (os.path.relpath(p, projconfig.ROOT) if p else "(unset)"))
    return p


def load_seed(path):
    with open(path, encoding="utf-8") as f:
        seed = json.load(f)
    unknown = set(seed) - OWN_KEYS
    if unknown:
        raise SeedError("%s: unknown keys %s" % (path, ", ".join(sorted(unknown))))
    for k in ("name", "seed_hash", "placement", "required_metroid_count"):
        if k not in seed:
            raise SeedError("%s: missing %r" % (path, k))
    if seed["placement"] != "vanilla":
        raise SeedError("%s: placement %r is not supported (only \"vanilla\")" % (path, seed["placement"]))
    clash = RESERVED_IN_MARS & set(seed.get("mars", {}))
    if clash:
        raise SeedError("%s: 'mars' may not set %s" % (path, ", ".join(sorted(clash))))
    fb = seed.get("fusion_bounds")
    if fb is not None:
        both = DERIVED_IN_MARS & set(seed.get("mars", {}))
        if both:    # a seed describes each boundary once: from fusion_bounds, never also by hand
            raise SeedError("%s: 'mars' may not set %s when 'fusion_bounds' is given"
                            % (path, ", ".join(sorted(both))))
        unknown = set(fb) - {"comment", "links", "elevators", "shortcuts", "rng"}
        if unknown or "links" not in fb:
            raise SeedError("%s: fusion_bounds needs 'links' and takes only links, elevators, shortcuts, rng"
                            % path)
        for k in ("elevators", "shortcuts"):
            if fb.get(k, "vanilla") not in ("vanilla", "shuffle"):
                raise SeedError("%s: fusion_bounds.%s must be \"vanilla\" or \"shuffle\"" % (path, k))
    return seed


def patch_data(seed, cfg=None):
    """The dictionary MARS's patcher takes, built from our seed description and the patcher's own location list."""
    with open(os.path.join(patcher_dir(cfg), *LOCATIONS), encoding="utf-8") as f:
        loc = json.load(f)
    omit = set(seed.get("omit_major_sources", []))
    known = {m["source"] for m in loc["major_locations"]}
    if omit - known:
        raise SeedError("omit_major_sources names unknown locations: %s" % ", ".join(sorted(omit - known)))
    data = dict(seed.get("mars", {}))
    if seed.get("fusion_bounds") is not None:
        data.update(bounds_patch_data(seed["fusion_bounds"], mars_lists(cfg)))
    data["seed_hash"] = seed["seed_hash"]
    data["required_metroid_count"] = seed["required_metroid_count"]
    data["locations"] = {
        "major_locations": [{"source": m["source"], "item": m["original"], "jingle": "MAJOR"}
                            for m in loc["major_locations"] if m["source"] not in omit],
        "minor_locations": [{"area": m["area"], "room": m["room"], "block_x": m["block_x"], "block_y": m["block_y"],
                             "item": m["original"], "jingle": "MINOR"} for m in loc["minor_locations"]]}
    return data


# ---- Fusion boundaries in a seed (docs/design/m2-mars-seed-bounds.md) ----------------------------------------------
# A seed's "fusion_bounds" names a links file. Every Fusion end that file uses (as exit or arrival) is a crossing end;
# its elevator or tube keeps its vanilla pairing in MARS's data, so its door stays AREA_CONNECTION and our exit hook
# sees it. Only the ends no link uses go into MARS's shuffle. elevator_connections and sector_shortcuts are written
# from this, never by hand.

DOORS_PTRS = 0x0879B894        # vanilla sAreaDoorPointers; MARS's patcher uses the same fixed address
CONN_LITERAL = 0x0806945C      # vanilla literal holding the area-connection table's address; MARS rewrites it
VANILLA_CONN_COUNT = 34        # vanilla entries before the 0xFF terminator (the patcher's own count, 0x22)
MARS_SPARE_CONNS = 8           # entries the patcher reserves after them for new area connections
DOOR_STRIDE = 12
AREA_COUNT = 7
TYPE_AREA_CONNECTION = 1
CROSSINGS_FUSION = os.path.join("crossings", "fusion.json")


def mars_lists(cfg=None, rom=None):
    """The patcher's elevator and shortcut door lists, read from its source at build time (nothing copied here).
    tops/bottoms: {name: (area, door, in_area_connection_table)}; left/right: door per sector 1-6. With the vanilla
    ROM, also the vanilla shortcut pairing (left_vanilla[i]: the sector that sector i+1's left tube reaches)."""
    import ast
    path = os.path.join(patcher_dir(cfg), *CONNECTIONS_PY)
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    want = {"ELEVATOR_TOPS": "tops", "ELEVATOR_BOTTOMS": "bottoms",
            "SHORTCUT_LEFT_DOORS": "left", "SHORTCUT_RIGHT_DOORS": "right"}
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", None) in want:
            out[want[node.targets[0].id]] = ast.literal_eval(node.value)
    if set(out) != set(want.values()):
        raise SeedError("the patcher's connections.py no longer has %s" % ", ".join(sorted(set(want) - set(out))))
    if rom is None:
        rom_path = projconfig.path(cfg or projconfig.load(), "FUSION_ROM")
        if rom_path and os.path.isfile(rom_path):
            with open(rom_path, "rb") as f:
                rom = f.read()
    if rom is not None:
        out["left_vanilla"] = []
        for i, door in enumerate(out["left"]):
            dst = rom[_door_addr(rom, i + 1, door) - 0x08000000 + 6]
            if dst not in out["right"]:
                raise SeedError("vanilla left tube of sector %d leads to door %d, not a right tube" % (i + 1, dst))
            out["left_vanilla"].append(out["right"].index(dst) + 1)
    return out


def elevator_partner(name):
    """Vanilla pairing by the patcher's names: a top A_TO_B rides to the bottom B_TO_A; X_TOP to X_BOTTOM."""
    if name.endswith("_TOP"):
        return name[:-4] + "_BOTTOM"
    if name.endswith("_BOTTOM"):
        return name[:-7] + "_TOP"
    a, b = name.split("_TO_")
    return b + "_TO_" + a


def fusion_ends(root=None):
    """{end name: (area, room, door)} for every Fusion exit and arrival of crossings/fusion.json."""
    with open(os.path.join(root or projconfig.ROOT, CROSSINGS_FUSION), encoding="utf-8") as f:
        d = json.load(f)
    ends = {}
    for e in d["exits"] + d["arrivals"]:
        ends[e["name"]] = (e["area"], e["room"], e["door"])
    return ends


def linked_fusion_ends(links_path):
    """(exit names, arrival names) of the Fusion ends a links file uses."""
    with open(links_path, encoding="utf-8") as f:
        links = json.load(f)["links"]
    ex = {l["exit"].split("/", 1)[1] for l in links if l["exit"].startswith("fusion/")}
    ar = {l["arrival"].split("/", 1)[1] for l in links if l["arrival"].startswith("fusion/")}
    return ex, ar


def _links_path(fb):
    p = fb["links"]
    return p if os.path.isabs(p) else os.path.join(projconfig.ROOT, p)


def bounds_patch_data(fb, lists, ends=None, used=None):
    """MARS's elevator_connections and sector_shortcuts for a seed's fusion_bounds. Crossed boundaries keep their
    vanilla pairing (rule 2); the rest are left vanilla or shuffled among themselves (fb elevators/shortcuts, rng).
    Refuses a links file that crosses one end of a MARS-shuffled boundary but not the other (rule 1)."""
    import random
    ends = fusion_ends() if ends is None else ends
    if used is None:
        ex, ar = linked_fusion_ends(_links_path(fb))
        used = ex | ar
    missing = sorted(n for n in used if n not in ends)
    if missing:
        raise SeedError("links name Fusion ends not in %s: %s" % (CROSSINGS_FUSION, ", ".join(missing)))
    crossed = {(ends[n][0], ends[n][2]) for n in used}
    rng = random.Random(fb.get("rng", 0))
    out = {}

    tops, bottoms = lists["tops"], lists["bottoms"]
    x_top = {t for t, (a, d, _) in tops.items() if (a, d) in crossed}
    x_bot = {b for b, (a, d, _) in bottoms.items() if (a, d) in crossed}
    for n in sorted(x_top | x_bot):
        spec = tops.get(n) or bottoms[n]
        if not spec[2]:
            raise SeedError("elevator %s is not an area connection in vanilla; it cannot be a crossing" % n)
        p = elevator_partner(n)
        if p not in x_top | x_bot:
            raise SeedError("elevator %s crosses but its other end %s does not (rule 1: cross a boundary whole)"
                            % (n, p))
    free_t = sorted(set(tops) - x_top)
    free_b = sorted(set(bottoms) - x_bot)
    pair = {t: elevator_partner(t) for t in tops}
    if fb.get("elevators", "vanilla") == "shuffle":
        shuffled = list(free_b)
        rng.shuffle(shuffled)
        pair.update(zip(free_t, shuffled))
    if fb.get("elevators", "vanilla") == "shuffle":   # "vanilla": MARS's data leaves the elevators untouched
        out["elevator_connections"] = {"elevator_tops": dict(sorted(pair.items())),
                                       "elevator_bottoms": dict(sorted((b, t) for t, b in pair.items()))}

    if fb.get("shortcuts", "vanilla") == "shuffle":
        if "left_vanilla" not in lists:
            raise SeedError("shortcut shuffle needs the vanilla ROM (config key FUSION_ROM)")
        van = lists["left_vanilla"]
        x_left = {i + 1 for i, d in enumerate(lists["left"]) if (i + 1, d) in crossed}
        x_right = {i + 1 for i, d in enumerate(lists["right"]) if (i + 1, d) in crossed}
        for s in x_left:
            if van[s - 1] not in x_right:
                raise SeedError("sector %d's left tube crosses but its vanilla partner (sector %d's right tube) does "
                                "not (rule 1)" % (s, van[s - 1]))
        for s in x_right:
            if van.index(s) + 1 not in x_left:
                raise SeedError("sector %d's right tube crosses but its vanilla partner (sector %d's left tube) "
                                "does not (rule 1)" % (s, van.index(s) + 1))
        left = list(van)
        if fb.get("shortcuts", "vanilla") == "shuffle":
            fl = [s for s in range(1, 7) if s not in x_left]
            fr = [van[s - 1] for s in fl]
            for _ in range(1000):
                rng.shuffle(fr)
                if all(a != b for a, b in zip(fl, fr)):
                    break
            else:
                raise SeedError("no shortcut shuffle without a sector leading to itself")
            for a, b in zip(fl, fr):
                left[a - 1] = b
        right = [0] * 6
        for i, b in enumerate(left):
            right[b - 1] = i + 1
        out["sector_shortcuts"] = {"left_areas": left, "right_areas": right}
    return out


def _u32(rom, addr):
    o = addr - 0x08000000
    return int.from_bytes(rom[o:o + 4], "little")


def _door_addr(rom, area, door):
    return _u32(rom, DOORS_PTRS + 4 * area) + DOOR_STRIDE * door


def _doors(rom, area):
    """[(index, address, type byte, src room, (x0, x1, y0, y1), dst door)] up to the type-0 terminator."""
    out, addr = [], _u32(rom, DOORS_PTRS + 4 * area)
    for i in range(256):
        o = addr - 0x08000000
        r = rom[o:o + 9]
        if r[0] == 0:
            break
        out.append((i, addr, r[0], r[1], (r[2], r[3], r[4], r[5]), r[6]))
        addr += DOOR_STRIDE
    return out


def connection_table(rom):
    """(table address, [(src area, src door, dst area)]) read through the literal MARS rewrites, stopping at an 0xFF
    source area or after the patcher's 34 + 8 entries (a moved table has no terminator)."""
    addr = _u32(rom, CONN_LITERAL)
    out = []
    for i in range(VANILLA_CONN_COUNT + MARS_SPARE_CONNS):
        o = addr - 0x08000000 + 3 * i
        if rom[o] == 0xFF:
            break
        out.append(tuple(rom[o:o + 3]))
    return addr, out


def check_rom(rom, exits, arrivals, ends, expect=None, lists=None):
    """Prove every Fusion exit the links use is an AREA_CONNECTION door the exit hook will match, and every arrival's
    door exists in the named room. With expect (patch data) and lists, also that each elevator door carries the
    destination door MARS's data names. Returns (failures, report lines); lines give addresses and counts only."""
    fails, lines = [], []
    table_addr, table = connection_table(rom)
    lines.append("connection table at 0x%08X (literal at 0x%08X), %d entries read" % (table_addr, CONN_LITERAL,
                                                                                         len(table)))
    doors = {a: _doors(rom, a) for a in range(AREA_COUNT)}
    acs = [(a, d[0]) for a in doors for d in doors[a] if d[2] & 0x0F == TYPE_AREA_CONNECTION]
    lines.append("AREA_CONNECTION doors in the ROM: %d" % len(acs))
    for name in sorted(exits):
        area, room, door = ends[name]
        dl = doors[area]
        if door >= len(dl):
            fails.append("exit %s: area %d has %d doors, no door %d" % (name, area, len(dl), door))
            continue
        i, addr, typ, src, rect, dst = dl[door]
        bad = []
        if typ & 0x0F != TYPE_AREA_CONNECTION:
            bad.append("type %d, not AREA_CONNECTION" % (typ & 0x0F))
        if src != room:
            bad.append("source room %d, record says %d" % (src, room))
        # the hook takes the first AREA_CONNECTION door of the room whose box holds Samus: no earlier one may overlap
        for j, _, t2, s2, r2, _ in dl[:door]:
            if t2 & 0x0F == TYPE_AREA_CONNECTION and s2 == room and not (
                    r2[1] < rect[0] or rect[1] < r2[0] or r2[3] < rect[2] or rect[3] < r2[2]):
                bad.append("earlier area-connection door %d overlaps it" % j)
        hit = [k for k, (sa, sd, _) in enumerate(table) if (sa, sd) == (area, door)]
        lines.append("exit    %-16s door record 0x%08X  area %d room %d door %d  table entry %s  %s"
                     % (name, addr, area, room, door, hit[0] if hit else "none", "; ".join(bad) or "ok"))
        if bad:
            fails.append("exit %s: %s" % (name, "; ".join(bad)))
    for name in sorted(arrivals):
        area, room, door = ends[name]
        dl = doors[area]
        if door >= len(dl):
            fails.append("arrival %s: area %d has %d doors, no door %d" % (name, area, len(dl), door))
            continue
        _, addr, typ, src, _, _ = dl[door]
        ok = src == room
        lines.append("arrival %-16s door record 0x%08X  area %d room %d door %d  %s"
                     % (name, addr, area, room, door, "ok" if ok else "source room is %d" % src))
        if not ok:
            fails.append("arrival %s: door %d of area %d is in room %d, record says %d" % (name, door, area, src, room))
    # rule 1: no ordinary Fusion door may still lead into a crossing end (the one-way partner of port-mars-bounds 5)
    x_ends = {(ends[n][0], ends[n][2]) for n in exits}
    dst_area = {(sa, sd): da for sa, sd, da in table}
    into = 0
    for a in doors:
        for i, addr, typ, _, _, dst in doors[a]:
            if (a, i) in x_ends:
                continue
            da = dst_area.get((a, i)) if typ & 0x0F == TYPE_AREA_CONNECTION else a
            if (da, dst) in x_ends:
                into += 1
                fails.append("door %d of area %d (0x%08X) still leads into crossing end area %d door %d"
                             % (i, a, addr, da, dst))
    lines.append("ordinary doors leading into a crossing end: %d" % into)
    if expect and lists and "elevator_connections" in expect:
        n = 0
        for src_l, dst_l, key in ((lists["tops"], lists["bottoms"], "elevator_tops"),
                                  (lists["bottoms"], lists["tops"], "elevator_bottoms")):
            for s, d in expect["elevator_connections"][key].items():
                sa, sd, _ = src_l[s]
                da, dd, _ = dst_l[d]
                _, addr, typ, _, _, dst = doors[sa][sd]
                want_t = TYPE_AREA_CONNECTION if sa != da else 2
                if dst != dd or typ & 0x0F != want_t:
                    fails.append("elevator %s at 0x%08X: leads to door %d type %d, data says door %d type %d"
                                 % (s, addr, dst, typ & 0x0F, dd, want_t))
                n += 1
        lines.append("elevator doors matching the seed's elevator_connections: %d of %d checked"
                     % (n - sum(f.startswith("elevator ") for f in fails), n))
    return fails, lines


def check(rom_path, links_path, seed_path=None, cfg=None):
    """Command-line check: returns (failures, lines)."""
    with open(rom_path, "rb") as f:
        rom = f.read()
    ex, ar = linked_fusion_ends(links_path)
    ends = fusion_ends()
    missing = sorted(n for n in ex | ar if n not in ends)
    if missing:
        raise SeedError("links name Fusion ends not in %s: %s" % (CROSSINGS_FUSION, ", ".join(missing)))
    expect = lists = None
    if seed_path:
        seed = load_seed(seed_path)
        if seed.get("fusion_bounds"):
            lists = mars_lists(cfg)
            expect = bounds_patch_data(seed["fusion_bounds"], lists)
    fails, lines = check_rom(rom, ex, ar, ends, expect, lists)
    lines.append("links %s: %d Fusion exits, %d Fusion arrivals checked; %d failures"
                 % (os.path.relpath(links_path, projconfig.ROOT), len(ex), len(ar), len(fails)))
    return fails, lines


def importable(cfg=None):
    """Put MARS's patcher (the clone's src/) and its packages (.tools/mars-pydeps) first on sys.path, as the child
    process of before R2 had them. Returns the patcher's folder."""
    if not pydeps.installed():
        raise SeedError("the patcher's Python packages are not installed (.tools/mars-pydeps); with the lead's "
                        "approval run: make mars-pydeps")
    pdir = patcher_dir(cfg)
    for p in (os.path.join(pdir, *PATCHER_SRC), pydeps.target()):
        if p not in sys.path:
            sys.path.insert(0, p)
    return pdir


def seeded(data, cfg=None, validate=True):
    """MARS's patcher on the configured Fusion ROM and base patch with patch data `data`: the seeded ROM's bytes.

    R2 (lane P, docs/design/m14-patcher.md 5): it runs in this process (tools/rando/patch/mars.py seeded_base, the same
    function the patcher uses), no longer as a child; no .pyc is written beside the clone's sources. validate: check
    the data against MARS's schema first (jsonschema, from .tools/mars-pydeps); the patch path itself does not."""
    cfg = cfg or projconfig.load()
    base_patch = projconfig.path(cfg, "MARS_BASE_PATCH")
    if not base_patch or not os.path.isfile(base_patch):
        raise SeedError("the MARS base patch (config key MARS_BASE_PATCH) is missing")
    with open(projconfig.require(cfg, "FUSION_ROM"), "rb") as f:
        rom = f.read()
    with open(base_patch, "rb") as f:
        bp = f.read()
    importable(cfg)
    from rando.patch import PatchError
    from rando.patch import mars as mars_writes
    keep = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        if validate:
            try:
                from mars_patcher.patcher import validate_patch_data_mf
                validate_patch_data_mf(data)
            except Exception as e:  # noqa: BLE001 - jsonschema's ValidationError, or a missing package
                raise SeedError("MARS's schema refuses the patch data: %s" % str(e).splitlines()[0])
        return mars_writes.seeded_base(rom, bp, data)
    except PatchError as e:
        raise SeedError(str(e))
    finally:
        sys.dont_write_bytecode = keep


def build(seed_path, out_path, cfg=None):
    """Run the patcher; returns the seeded ROM's bytes (also written to out_path). Raises SeedError saying what is
    missing or what failed."""
    cfg = cfg or projconfig.load()
    out_path, seed_path = os.path.abspath(out_path), os.path.abspath(seed_path)
    if not projconfig.under_build(out_path):
        raise SeedError("refusing to write outside build/: %s" % out_path)
    seed = load_seed(seed_path)
    data = patch_data(seed, cfg)
    out = seeded(data, cfg)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(out)
    return out


def main(argv):
    try:
        if len(argv) == 2 and argv[0] == "show":
            seed = load_seed(argv[1])
            d = patch_data(seed)
            print("seed %s (%s): %d major and %d minor locations, placement %s"
                  % (seed["name"], seed["seed_hash"], len(d["locations"]["major_locations"]),
                     len(d["locations"]["minor_locations"]), seed["placement"]))
            for k in sorted(set(d) - {"locations"}):
                print("  %-24s %s" % (k, json.dumps(d[k])))
            return 0
        if len(argv) in (3, 4) and argv[0] == "check":
            fails, lines = check(argv[1], argv[2], argv[3] if len(argv) == 4 else None)
            print("\n".join(lines + ["FAIL " + f for f in fails] + ["check: %s" % ("FAIL" if fails else "ok")]))
            return 1 if fails else 0
        if len(argv) == 3 and argv[0] == "build":
            out = build(argv[1], argv[2])
            print("wrote %s (%d bytes, sha1 %s)" % (argv[2], len(out), hashlib.sha1(out).hexdigest()))
            return 0
    except SeedError as e:
        raise SystemExit("mars_seed: %s" % e)
    raise SystemExit(__doc__.split("\n\n")[1])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
