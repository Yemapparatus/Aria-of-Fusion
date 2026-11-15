#!/usr/bin/env python3
"""samus-castle spike: her projectile window straddles two of Aria's OBJ slots, and only one of them is Soma's.

Aria's OBJ VRAM allocator keeps 17 slot entries of 8 bytes at 0x02012FF0 (bit 0 of byte 0: in use) and gives each
slot a fixed tile base; a slot is sixteen tiles wide and four rows tall in the 32-tile-wide OBJ grid, so its tiles
are four strips of sixteen, not sixty-four in a row:

    slot 0 0x000  1 0x080  2 0x100  3 0x180   (Soma's four)
    slot 4 0x010  5 0x090  6 0x110  7 0x190   8 0x200  9 0x280  10 0x300  11 0x380
    slot 12 0x210  13 0x290  14 0x310  15 0x390

Her projectile window is sixty-four tiles in a row at PROJ_TILE (0x0C0), which is two whole rows of the grid:
0x0C0-0x0CF and 0x0E0-0x0EF are slot 1's (Soma's, safe), but 0x0D0-0x0DF and 0x0F0-0x0FF are **slot 5's**, which
is Aria's to hand out. This prints, for each room, which slots Aria holds and every OAM entry drawing from slot
5's strips.

    python3 tools/spikes/samus-castle/slot5.py [frames]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lib as L  # noqa: E402

OBJ_TAB = 0x02012FF0
BASES = [0x000, 0x080, 0x100, 0x180, 0x010, 0x090, 0x110, 0x190,
         0x200, 0x280, 0x300, 0x380, 0x210, 0x290, 0x310, 0x390]
OUT = os.path.join(L.OUT, "slot5")
ROOMS = [("00-05", (0, 5), (215, 300)), ("06-14", (6, 14), (160, 380)), ("06-10", (6, 10), (96, 160))]
PROJ_TILE = 0x310
PROJ_SLOT = 14
CROSSINGS = 0x0203DD00 + 0x80
WH = {0: [(1, 1), (2, 2), (4, 4), (8, 8)], 1: [(2, 1), (4, 1), (4, 2), (8, 4)],
      2: [(1, 2), (1, 4), (2, 4), (4, 8)]}


def fire(s, hero):
    """Every weapon fired in 00-05, and every OAM entry her projectile window draws, with its width in tiles:
    does any sprite's run of tiles cross a sixteen-tile column boundary? (If none does, the window can be
    sixteen wide -- one whole slot of Soma's -- instead of sixty-four in a row across two of Aria's.)"""
    t = s.t
    seen = {}
    L.give_kit(t)
    t.run(20)
    for keys, n in (("B", 6), ("none", 10)) * 6 + (("B", 60), ("none", 20)) * 2 + \
                   (("DOWN", 8), ("none", 4), ("B", 6), ("none", 14)) * 4 + \
                   (("R B", 6), ("none", 14)) * 6:
        t.keys(keys)
        for _ in range(n):
            t.run(1)
            for e in L.oam(t):
                if in_slot(e["tile"], PROJ_SLOT):
                    w, h = WH[e["shape"]][e["size"]] if e["shape"] in WH else (1, 1)
                    n16 = (e["tile"] - PROJ_TILE) & 15
                    seen[(e["tile"], w, h)] = {"aria tile": "0x%03X" % e["tile"],
                                               "fusion tile": "0x%03X" % (((e["tile"] - PROJ_TILE) & 15)
                                                                          + (((e["tile"] - PROJ_TILE) >> 5) << 4)
                                                                          + 0x80),
                                               "w": w, "h": h, "col in 16": n16,
                                               "crosses 16": n16 + w > 16}
    t.keys("none")
    return {"sprites": sorted(seen.values(), key=lambda d: d["aria tile"]),
            "crossings counted by the unit": t.read(CROSSINGS, 32)}


def strips(slot):
    """The four strips of sixteen tiles a slot owns."""
    b = BASES[slot]
    return [(b + r * 32, b + r * 32 + 15) for r in range(4)]


def in_slot(tile, slot):
    return any(a <= tile <= b for a, b in strips(slot))


REC = 0x0200FEC4          # cvaos: the allocator's records, 20 bytes a slot (its +4 is the sprite it holds)
HEAD = 0x02011072         # the head index of the chain


def records(t):
    d = t.mem(REC, 17 * 20)
    return [{"slot": i, "base": "0x%03X" % BASES[i] if i < 16 else "-", "rec": d[i * 20:i * 20 + 20].hex()}
            for i in range(17)]


def table(t):
    d = t.mem(OBJ_TAB, 17 * 8)
    return [{"slot": i, "base": "0x%03X" % BASES[i] if i < 16 else "-",
             "bytes": d[i * 8:i * 8 + 8].hex(), "used": bool(d[i * 8] & 1)} for i in range(17)]


def main():
    frames = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    os.makedirs(OUT, exist_ok=True)
    out = {}
    for hero in ("soma", "samus"):
        img, _ = L.build("slot5-" + hero, hero)
        s = L.Sess(img, OUT, hero)
        try:
            if not L.wait_play(s.t, hero == "samus"):
                out[hero] = {"error": "never reached play"}
                continue
            res = {}
            for name, room, at in ROOMS:
                if not L.goto(s, hero == "samus", room[0], room[1], at[0], at[1]):
                    res[name] = {"error": "never reached it"}
                    continue
                s.t.run(frames)
                tab = table(s.t)
                oam = L.oam(s.t)
                res[name] = {
                    "slots Aria holds": [e["slot"] for e in tab if e["used"]],
                    "table": [e for e in tab if e["used"]],
                    "entries drawing from slot 5": [e for e in oam if in_slot(e["tile"], 5)],
                    "entries drawing from slot 2": [e for e in oam if in_slot(e["tile"], 2)],
                    "entries drawing from slot 14": [e for e in oam if in_slot(e["tile"], 14)],
                    "her claim bits": s.t.read(0x0203B04D, 8),
                    "entries drawing from slot 1": [e for e in oam if in_slot(e["tile"], 1)],
                    "entries drawing from slot 11": [e for e in oam if in_slot(e["tile"], 11)],
                    "DISPCNT": "0x%04X" % s.t.read(0x04000000, 16),
                    "head": s.t.read(HEAD, 16),
                    "records": records(s.t),
                }
                s.shot(name)
                if hero == "samus" and name == "00-05":
                    res["her projectile sprites"] = fire(s, hero)
            out[hero] = res
        finally:
            s.close()
    L.dump(os.path.join(OUT, "slot5.json"), out)
    for hero, res in out.items():
        print("==", hero)
        if "error" in res:
            print("  ", res["error"]); continue
        for name, r in res.items():
            if name == "her projectile sprites":
                print("     HER PROJECTILE SPRITES: %d, crossings %d"
                      % (len(r["sprites"]), r["crossings counted by the unit"]))
                for d in r["sprites"]:
                    print("      ", d)
                continue
            if "error" in r:
                print("  %-6s %s" % (name, r["error"])); continue
            print("  %-6s DISPCNT %s  slots Aria holds %s" % (name, r["DISPCNT"], r["slots Aria holds"]))
            for rec in r["records"]:
                if rec["rec"] != "00" * 20:
                    print("     rec %2d base %s  %s" % (rec["slot"], rec["base"], rec["rec"]))
            print("     her claim bits 0x%02X" % (r.get("her claim bits") or 0))
            for which in ("slot 5", "slot 2", "slot 14", "slot 1", "slot 11"):
                es = r["entries drawing from %s" % which]
                print("     from %-7s %d entries: %s" % (which, len(es),
                      ", ".join("i%d t%03X p%d" % (e["i"], e["tile"], e["pal"]) for e in es[:10])))
    print("json:", os.path.join(OUT, "slot5.json"))


if __name__ == "__main__":
    main()
