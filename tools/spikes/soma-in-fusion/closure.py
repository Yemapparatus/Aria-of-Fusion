"""Static call-graph closure of Soma's code in Aria (USA), to size a "guest runtime".

Function boundaries: Xanthus's Ghidra export as extracted by diamondsoul (DS/docs/re/diamond/aos-symbols.json), read in
place; only addresses and sizes are used. Edges: Thumb BL, plus odd ldr-pc literals that hit a function start
(CallFuncInRn / pointer stores), plus one level of ROM tables of function pointers reached from a literal.
No Fuse data is read.

Usage: python3 -I closure.py [--detail]
"""
import bisect
import collections
import json
import os
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
ROM = open(ROOT + "/roms/aria-of-sorrow-usa/Castlevania - Aria of Sorrow (USA).gba", "rb").read()
SYM = json.load(open(os.environ["DIAMONDSOUL_DIR"] + "/docs/re/diamond/aos-symbols.json"))
CODE_END = 0x080E0334


def w32(a):
    return struct.unpack_from("<I", ROM, a - 0x08000000)[0]


def h16(a):
    return struct.unpack_from("<H", ROM, a - 0x08000000)[0]


funcs = {}
for f in SYM["functions"]:
    a = int(f["addr"], 16)
    if f["mode"] != "thumb":
        continue
    rngs = [(int(x, 16), int(y, 16)) for x, y in f.get("ranges", [[f["addr"], f["end"]]])]
    funcs[a] = {"name": f.get("label") or f["name"], "size": f["size"], "ranges": rngs}
starts = sorted(funcs)


def owner(a):
    i = bisect.bisect_right(starts, a) - 1
    if i < 0:
        return None
    s = starts[i]
    for x, y in funcs[s]["ranges"]:
        if x <= a <= y:
            return s
    return None


def scan(fa):
    """Return (callees, literals) of one function."""
    callees, lits = set(), []
    for x, y in funcs[fa]["ranges"]:
        a = x
        while a <= y - 1:
            ins = h16(a)
            if ins & 0xF800 == 0xF000 and a + 2 <= y:
                nxt = h16(a + 2)
                if nxt & 0xF800 == 0xF800:
                    off = ((ins & 0x7FF) << 12) | ((nxt & 0x7FF) << 1)
                    if off & 0x400000:
                        off -= 0x800000
                    callees.add(a + 4 + off)
                    a += 4
                    continue
            if ins & 0xF800 == 0x4800:
                la = ((a + 4) & ~3) + (ins & 0xFF) * 4
                if la - 0x08000000 + 4 <= len(ROM):
                    lits.append(w32(la))
            a += 2
    return callees, lits


def fptr_table(addr, maxn=128):
    out = []
    a = addr
    while len(out) < maxn and a < 0x08800000:
        v = w32(a)
        if v & 1 and (v - 1) in funcs:
            out.append(v - 1)
            a += 4
        else:
            break
    return out


ROOTS = {
    "soma_create": 0x08014628, "soma_update": 0x0801B0D8, "init_player_entity": 0x0801487C,
    "weapon_1h": 0x080221CC, "weapon_2h": 0x080224BC, "weapon_gun": 0x08022A54, "weapon_valmanway": 0x08022DEC,
}
red = [w32(0x080E1598 + 16 * i) for i in range(1, 0x38)]
blue = [w32(0x080E192C + 12 * i) for i in range(1, 0x19)]
yellow = [w32(0x080E1B08 + 12 * i) for i in range(1, 0x24)]
soul_roots = {v - 1 for v in red + blue + yellow if v & 1 and (v - 1) in funcs}

# Engine-service boundary (do not descend; these are what an adapter would have to provide or what is shared).
BANDS = [
    (0x08000000, 0x08001980, "core/entity"), (0x08001980, 0x08002300, "collision"),
    (0x08002300, 0x0800F000, "boot/menus/misc"), (0x0800F000, 0x08014548, "rooms/doors/save"),
    (0x08014548, 0x08021530, "player (Soma/Julius)"), (0x08021530, 0x08024000, "player damage/weapons"),
    (0x08024000, 0x08032444, "soul skills"), (0x08032444, 0x08038A38, "souls/levelling (C in cvaos)"),
    (0x08038A38, 0x0803A000, "misc"), (0x0803A000, 0x08040000, "gfx/sprite/palette"),
    (0x08040000, 0x08042000, "text"), (0x08042000, 0x08043000, "hit system"),
    (0x08043000, 0x0804C000, "HUD/menus/particles/items"), (0x0804C000, 0x080D7000, "enemies/objects"),
    (0x080D7000, 0x080E0334, "sound/libc/veneers"),
]


def band(a):
    for x, y, n in BANDS:
        if x <= a < y:
            return n
    return "?"


def closure(roots, stop_bands=()):
    seen, todo = set(), list(roots)
    lit_ram, lit_rom, ext = collections.Counter(), set(), collections.Counter()
    while todo:
        f = todo.pop()
        if f in seen or f not in funcs:
            continue
        if band(f) in stop_bands and f not in roots:
            ext[f] += 1
            continue
        seen.add(f)
        callees, lits = scan(f)
        for c in callees:
            if c in funcs:
                todo.append(c)
        for v in lits:
            if 0x02000000 <= v < 0x04000000:
                lit_ram[v >> 12 << 12] += 1
            elif 0x08000000 <= v < 0x08800000:
                if v & 1 and (v - 1) in funcs:
                    todo.append(v - 1)
                elif v >= CODE_END:
                    lit_rom.add(v)
                    for t in fptr_table(v):
                        todo.append(t)
    return seen, lit_ram, lit_rom, ext


SERVICE = ("core/entity", "collision", "gfx/sprite/palette", "text", "hit system", "sound/libc/veneers",
           "rooms/doors/save", "enemies/objects", "boot/menus/misc", "HUD/menus/particles/items", "misc")
allroots = set(ROOTS.values()) | soul_roots
res = {}
for label, roots, stop in (
        ("movement_only", {0x08014628, 0x0801B0D8}, SERVICE),
        ("soma_full_stop_at_services", allroots, SERVICE),
        ("soma_full_transitive", allroots, ()),
):
    seen, lr, lrom, ext = closure(roots, stop)
    by = collections.Counter()
    for f in seen:
        by[band(f)] += funcs[f]["size"]
    exts = collections.Counter()
    for f in ext:
        exts[band(f)] += 1
    res[label] = {"functions": len(seen), "bytes": sum(funcs[f]["size"] for f in seen),
                  "bytes_by_band": dict(by.most_common()), "service_entry_points_by_band": dict(exts.most_common()),
                  "rom_data_literals": len(lrom), "ram_literal_pages_4k": len(lr),
                  "ram_literal_hits_by_region": {k: sum(v for p, v in lr.items() if p >> 24 == k) for k in (2, 3)}}
    if "--detail" in sys.argv and label == "soma_full_stop_at_services":
        res[label]["service_entry_points"] = sorted("%08X %s" % (f, funcs[f]["name"]) for f in ext)
res["soul_roots"] = {"red": len([v for v in red if v & 1]), "blue": len([v for v in blue if v & 1]),
                     "yellow": len([v for v in yellow if v & 1]), "distinct_functions": len(soul_roots)}
print(json.dumps(res, indent=1))
