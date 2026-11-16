#!/usr/bin/env python3
"""samus-pickups spike (m7, research only): the mode's pickups at run time. A cold-boot arrival of Samus into the
castle on an image built with --samus-pickups (MARS demo base), Aria's room request into ROOM at (x, y), then what the
pool, the icon cache, OAM and her figures say, frame by frame for N frames. Writes build/samus-pickups/probe2-*.json.

    python3 tools/spikes/samus-pickups/probe2.py SS-RR x y [frames] [--soma] [--plain]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-castle"))
import lib as L  # noqa: E402
import build_combined  # noqa: E402
import layout  # noqa: E402
from probe import pool, OUT  # noqa: E402

PK = 0x0203DCC0


def build(hero, plain):
    d = os.path.join(OUT, "images", "probe2-%s%s" % (hero, "-plain" if plain else ""))
    info = build_combined.build(out_dir=d, units="aria", cold_boot_arrival="aria:castle-corridor-00-00",
                                cold_boot_hero=hero, hero_units=True, front_end=False, hero_screen=False,
                                fusion_base="mars-demo", samus_pickups=None if plain else "seeds/samus-pickups.json")
    return os.path.join(d, "combined.gba"), info


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    room = tuple(int(v) for v in a[0].split("-"))
    at = (int(a[1]), int(a[2]))
    n = int(a[3]) if len(a) > 3 else 60
    hero = "soma" if "--soma" in sys.argv else "samus"
    img, info = build(hero, "--plain" in sys.argv)
    delta = layout.load().aria_delta
    s = L.Sess(img, OUT, "p2-%s-%02d-%02d" % ((hero,) + room))
    t = s.t
    res = {"frames": []}
    try:
        res["arrived"] = L.wait_play(t, hero == "samus")
        res["before"] = L.her(t) if hero == "samus" else {}
        res["entered"] = L.goto(s, hero == "samus", room[0], room[1], at[0], at[1])
        hold = [x for x in sys.argv[1:] if x.startswith("--hold=")]
        hx, hy = (int(v) for v in hold[0].split("=")[1].split(",")) if hold else (None, None)
        for k in range(n):
            if hx is not None and k < 12:
                t.write(L.SD + 0x16, 16, (hx + 64) * 4)
                t.write(L.SD + 0x18, 16, hy * 4)
            fr = {"k": k, "pool": [(p["slot"], p["upd"], p["state"], p["flag30"], p["x"], p["y"], p["b10"] if "b10" in p else None)
                                   for p in pool(t, delta)],
                  "icons": list(t.mem(0x020115C8, 8)), "pk": t.mem(PK, 0x24).hex(),
                  "flags": ["%08X" % t.read(0x02000360 + 4 * i) for i in range(5)]}
            if hero == "samus":
                fr["her"] = L.her(t)
            res["frames"].append(fr)
            if k in (0, 2, n // 2, n - 1):
                s.shot("f%03d" % k)
            t.run(1)
        res["oam"] = L.oam(t)
        res["objpal14"] = t.mem(0x05000200 + 32 * 14, 32).hex()
        res["iconvram"] = t.mem(0x06013800, 0x40).hex()
        res["perm"] = t.mem(L.SB + 0x3B, 3).hex()
        res["box"] = [t.read(0x02000420, 16), t.read(0x02000423, 8)]
        res["snd"] = t.mem(0x0203F300, 0x20).hex()
        res["bgm_status"] = "%08X" % t.read(0x03005360 + 4)
        res["p1_status"] = "%08X" % t.read(0x030053E0 + 4)
        s.shot("end")
    finally:
        s.close()
    L.dump(os.path.join(OUT, "probe2-%s-%02d-%02d.json" % ((hero,) + room)), res)
    print("arrived", res["arrived"], "entered", res["entered"])
    f0, fl = res["frames"][0], res["frames"][-1]
    print("first pool", f0["pool"]); print("last pool", fl["pool"])
    print("icons first", f0["icons"], "last", fl["icons"])
    print("pk first", f0["pk"]); print("pk last ", fl["pk"])
    print("flags first", f0["flags"], "last", fl["flags"])
    if hero == "samus":
        print("her before", res["before"]); print("her first", f0["her"]); print("her last", fl["her"])
    print("perm", res["perm"], "box", res["box"], "bgm", res["bgm_status"], "p1", res["p1_status"])
    print("oam pal14", [e for e in res["oam"] if e["pal"] == 14])


if __name__ == "__main__":
    main()
