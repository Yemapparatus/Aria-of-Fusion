#!/usr/bin/env python3
"""samus-pickups spike (m7, research only): what an Aria room pickup is at run time, with either hero.

Cold-boot arrival into the castle (the hero units in), then Aria's room request into a room with pickups. Prints and
writes (build/samus-pickups/probe-<hero>-<room>.json): every entity of Aria's pickup pool (slots 0x49-0xCF) with its
update (vanilla address), state, +0x30 (the collected flag's index), +0x32, +0x36, its screen position; Aria's item
icon cache (cvaos unk_115C8: the icon id in each of 8 cells; unk_11DD8: its OBJ slot); the OAM entries at the
pickups' positions (tile, palette row); the OBJ slot table; and the collected flags (EWRAM 0x02000360).

    python3 tools/spikes/samus-pickups/probe.py [samus|soma] [SS-RR x y] [--defines K=V,...]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-castle"))
import lib as L  # noqa: E402
import layout  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-pickups")
P0, SLOT = 0x020004E4, 0x84
FLAGS = 0x02000360


def pool(t, delta):
    out = []
    cam = (t.read(L.CAM_X, 16), t.read(L.CAM_Y, 16))
    for e in range(0x49, 0xD0):
        d = t.mem(P0 + e * SLOT, SLOT)
        upd = int.from_bytes(d[0:4], "little")
        if not upd:
            continue
        out.append({"slot": "0x%02X" % e, "upd": "0x%08X" % ((upd & ~1) - delta if upd >= 0x08000000 else upd),
                    "draw": "0x%08X" % int.from_bytes(d[4:8], "little"), "state": d[0x0A], "b0b": d[0x0B],
                    "flag30": d[0x30] | d[0x31] << 8, "v32": d[0x32] | d[0x33] << 8, "kind36": d[0x36],
                    "x": L.sx(d[0x42] | d[0x43] << 8) + cam[0], "y": L.sx(d[0x46] | d[0x47] << 8) + cam[1],
                    "sx": L.sx(d[0x42] | d[0x43] << 8), "sy": L.sx(d[0x46] | d[0x47] << 8),
                    "b58": d[0x58], "b59": d[0x59], "b5a": d[0x5A], "b5c": d[0x5C], "b1c": d[0x1C],
                    "w18": "0x%08X" % int.from_bytes(d[0x18:0x1C], "little"),
                    "raw": d.hex()})
    return out


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    hero = a[0] if a else "samus"
    room = tuple(int(v) for v in (a[1] if len(a) > 1 else "00-05").split("-"))
    at = (int(a[2]), int(a[3])) if len(a) > 3 else (215, 300)
    defs = {}
    for x in sys.argv[1:]:
        if x.startswith("--defines="):
            for kv in x.split("=", 1)[1].split(","):
                k, v = kv.split("=")
                defs[k] = int(v, 0)
    img, info = L.build("probe-" + hero + ("-" + "-".join(sorted(defs)) if defs else ""), hero, base="mars-demo",
                        defines=defs or None)
    delta = layout.load().aria_delta
    s = L.Sess(img, OUT, "%s-%02d-%02d" % ((hero,) + room))
    t = s.t
    res = {}
    try:
        ok = L.wait_play(t, hero == "samus")
        res["arrived"] = ok
        res["entered"] = L.goto(s, hero == "samus", room[0], room[1], at[0], at[1])
        t.run(30)
        res["room"] = L.room(t)
        res["pool"] = pool(t, delta)
        res["icon_cache"] = list(t.mem(0x020115C8, 8))
        res["icon_cache_115D0"] = list(t.mem(0x020115D0, 8))
        res["icon_slot"] = t.read(0x02011DD8, 8)
        res["icon_flags"] = t.read(0x02011DD9, 8)
        res["slot_table"] = [list(t.mem(0x02012FF0 + 8 * i, 8)) for i in range(17)]
        res["flags"] = ["0x%08X" % t.read(FLAGS + 4 * i) for i in range(8)]
        res["oam"] = L.oam(t)
        res["objpal"] = [list(t.mem(0x05000200 + 32 * r, 32)) for r in range(16)]
        res["hero"] = L.hero_xy(t)
        s.shot("room")
    finally:
        s.close()
    os.makedirs(OUT, exist_ok=True)
    L.dump(os.path.join(OUT, "probe-%s-%02d-%02d.json" % ((hero,) + room)), res)
    print("room", res["room"], "entered", res.get("entered"), "hero", res["hero"])
    for p in res["pool"]:
        print(" pool", p["slot"], p["upd"], "state", p["state"], "flag", p["flag30"], "v32", p["v32"], "kind",
              p["kind36"], "at", (p["x"], p["y"]), "screen", (p["sx"], p["sy"]), "5a", p["b5a"], "5c", p["b5c"])
    print("icon cache", res["icon_cache"], "slot", res["icon_slot"], "flags", res["icon_flags"])
    print("flags", res["flags"])
    for p in res["pool"]:
        for e in res["oam"]:
            if abs(e["x"] - (p["sx"] & 0x1FF)) < 24 and abs(e["y"] - (p["sy"] & 0xFF)) < 40:
                print("  oam near", p["slot"], e)


if __name__ == "__main__":
    main()
