#!/usr/bin/env python3
"""Combined-image layout (reads layout.json) and vanilla <-> combined address translation.

Library use:
    import layout
    L = layout.load()
    L.to_combined("aria", 0x08002B54)   -> 0x08802B54
    L.from_combined(0x08802B54)         -> ("aria", 0x08002B54)

Command line:
    python3 tools/layout.py aria 0x08002B54     # vanilla -> combined
    python3 tools/layout.py which 0x08802B54    # combined -> (game, vanilla)
    python3 tools/layout.py show                # print the region table

Only cartridge-ROM addresses move. Each game keeps its own RAM, I/O and SRAM addresses when it runs, so
addresses outside the GBA ROM window (0x08000000-0x09FFFFFF and its wait-state mirrors) pass through unchanged.
"""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MANIFEST = os.path.join(ROOT, "layout.json")

ROM_WINDOW = (0x08000000, 0x0A000000)  # WS0; the WS1/WS2 mirrors (0x0A.., 0x0C..) are not translated


def _int(v):
    return int(v, 0) if isinstance(v, str) else int(v)


class Layout:
    def __init__(self, data):
        self.raw = data
        self.image_base = _int(data["image"]["base"])
        self.image_size = _int(data["image"]["size"])
        self.fill = _int(data["image"]["fill"])
        self.aria_delta = _int(data["ARIA_DELTA"])
        self.new_code_base = _int(data["new_code_base"])
        self.games = {}
        for k, g in data["games"].items():
            self.games[k] = dict(g, vanilla_base=_int(g["vanilla_base"]), base=_int(g["base"]),
                                 size=_int(g["size"]))
        self.regions = [dict(r, start=_int(r["start"]), end=_int(r["end"])) for r in data["regions"]]
        self.boot_selector = dict(data["boot_selector"], address=_int(data["boot_selector"]["address"]))
        self.relink = data["aria_relink_data"]
        sd = data.get("seed")
        self.seed = None if sd is None else {
            "region": sd["region"],
            "ranges": [dict(r, start=_int(r["start"]), end=_int(r["end"])) for r in sd.get("ranges", [])],
            "tables": [dict(t, start=_int(t["start"]), end=_int(t["end"])) for t in sd.get("tables", [])]}
        self.check()

    def check(self):
        """Internal consistency; raises ValueError. Cheap, so every load runs it."""
        end = self.image_base + self.image_size
        prev = self.image_base
        for r in sorted(self.regions, key=lambda r: r["start"]):
            if r["start"] < prev:
                raise ValueError("region %s overlaps its predecessor" % r["name"])
            if not (self.image_base <= r["start"] < r["end"] <= end):
                raise ValueError("region %s lies outside the image" % r["name"])
            prev = r["end"]
        a = self.games["aria"]
        if a["base"] - a["vanilla_base"] != self.aria_delta:
            raise ValueError("ARIA_DELTA does not match the Aria base")
        if self.games["fusion"]["base"] != self.games["fusion"]["vanilla_base"]:
            raise ValueError("Fusion must stay at its vanilla base (MARS is pinned there)")
        for k, g in self.games.items():
            if g["base"] + g["size"] > end:
                raise ValueError("%s does not fit in the image" % k)
        if self.region_at(self.new_code_base)["start"] != self.new_code_base:
            raise ValueError("new_code_base must start a region")
        if self.seed is not None:
            self.check_seed()

    def check_seed(self):
        """The seed region's ranges and tables (layout.json "seed"): ranges and tables inside the region, neither
        overlapping its kind, each table inside a range of its own owner, names unique C-identifier words."""
        reg = next((r for r in self.regions if r["name"] == self.seed["region"]), None)
        if reg is None:
            raise ValueError("seed: no region %r" % self.seed["region"])
        for kind in ("ranges", "tables"):
            prev = reg["start"]
            for t in sorted(self.seed[kind], key=lambda t: t["start"]):
                what = "seed %s %s" % (kind[:-1], t.get("name") or "0x%08X" % t["start"])
                if not (reg["start"] <= t["start"] < t["end"] <= reg["end"]):
                    raise ValueError("%s lies outside region %s" % (what, reg["name"]))
                if t["start"] < prev:
                    raise ValueError("%s overlaps its predecessor" % what)
                prev = t["end"]
        names = set()
        for t in self.seed["tables"]:
            n = t.get("name", "")
            if not n or not all(c.islower() or c.isdigit() or c == "_" for c in n) or not n[0].islower():
                raise ValueError("seed table %r: the name must be lower-case letters, digits and _" % n)
            if n in names:
                raise ValueError("seed table %r is listed twice" % n)
            names.add(n)
            if not any(r["owner"] == t.get("owner") and r["start"] <= t["start"] and t["end"] <= r["end"]
                       for r in self.seed["ranges"]):
                raise ValueError("seed table %s is not inside a range of its owner %r" % (n, t.get("owner")))

    def seed_table(self, name):
        """(start, end) bus addresses of the seed table `name` (layout.json "seed")."""
        for t in (self.seed or {}).get("tables", []):
            if t["name"] == name:
                return t["start"], t["end"]
        raise ValueError("layout.json has no seed table %r" % name)

    def seed_defines(self):
        """{AOF_SEED_REGION, AOF_SEED_REGION_SIZE, AOF_SEED_<NAME>, AOF_SEED_<NAME>_SIZE}: the build defines every unit
        gets, so code never hard-codes a table's address."""
        if self.seed is None:
            return {}
        reg = next(r for r in self.regions if r["name"] == self.seed["region"])
        out = {"AOF_SEED_REGION": reg["start"], "AOF_SEED_REGION_SIZE": reg["end"] - reg["start"]}
        for t in self.seed["tables"]:
            for k, v in (("AOF_SEED_" + t["name"].upper(), t["start"]),
                         ("AOF_SEED_%s_SIZE" % t["name"].upper(), t["end"] - t["start"])):
                if k in out:
                    raise ValueError("seed table %s: define %s is made twice (rename the table)" % (t["name"], k))
                out[k] = v
        return out

    def delta(self, game):
        g = self.games[game]
        return g["base"] - g["vanilla_base"]

    def to_combined(self, game, addr):
        """Vanilla bus address of `game` -> bus address in the combined image."""
        if game not in self.games:
            raise ValueError("unknown game %r (expected one of %s)" % (game, ", ".join(self.games)))
        if not (ROM_WINDOW[0] <= addr < ROM_WINDOW[1]):
            return addr  # RAM, I/O, SRAM, BIOS: unchanged
        g = self.games[game]
        if not (g["vanilla_base"] <= addr < g["vanilla_base"] + g["size"]):
            raise ValueError("0x%08X is outside vanilla %s's ROM" % (addr, game))
        return addr + self.delta(game)

    def from_combined(self, addr):
        """Combined bus address -> (game, vanilla address); game is None for new-code space."""
        if not (ROM_WINDOW[0] <= addr < ROM_WINDOW[1]):
            return (None, addr)
        for k, g in self.games.items():
            if g["base"] <= addr < g["base"] + g["size"]:
                return (k, addr - self.delta(k))
        return (None, addr)

    def offset(self, addr):
        """Combined bus address -> file offset in the image."""
        o = addr - self.image_base
        if not (0 <= o < self.image_size):
            raise ValueError("0x%08X is outside the image" % addr)
        return o

    def region_at(self, addr):
        for r in self.regions:
            if r["start"] <= addr < r["end"]:
                return r
        raise ValueError("0x%08X is in no region" % addr)


def load(path=MANIFEST):
    with open(path, encoding="utf-8") as f:
        return Layout(json.load(f))


def main(argv):
    L = load()
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "show":
        print("image 0x%08X + 0x%X, ARIA_DELTA 0x%08X" % (L.image_base, L.image_size, L.aria_delta))
        for r in L.regions:
            print("  0x%08X-0x%08X  %-15s %s" % (r["start"], r["end"], r["name"], r.get("note", "")))
        return 0
    if argv[0] == "which":
        for a in argv[1:]:
            g, v = L.from_combined(int(a, 0))
            print("0x%08X -> %s 0x%08X" % (int(a, 0), g or "new/none", v))
        return 0
    game = argv[0]
    for a in argv[1:]:
        print("0x%08X" % L.to_combined(game, int(a, 0)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
