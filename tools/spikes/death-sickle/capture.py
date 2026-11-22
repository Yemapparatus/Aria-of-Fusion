#!/usr/bin/env python3
"""Spike (research only): Death's Sickle swung frame by frame in the castle and on the station, standing, crouched and
in the air, beside the other heavy weapons (docs/design/m8-soma-weapons.md 19; the lead's note of 2026-11-21).

    python3 tools/spikes/death-sickle/capture.py [vanilla|mars-demo] [TAG]
        DEFINES="SW_X=1" adds unit defines to the image; RUNS="39g 39c 39a 26g" chooses the runs (weapon and g ground,
        c crouched, a in the air; default: Death's Sickle's three and the heavy weapons the check does not swing).

The image, the hand-overs and the swing are the check soma-weapon-gfx's (and soma-swing's jump for the air: A held 6
frames, then A+B, A let go); the air runs on the station are in Sector 1's save room, as soma-swing's. Per frame from
the press, each world's weapon picture rasterized from OAM, OBJ VRAM and palette RAM relative to his body
(soma_weapon_gfx.frame), the number of entries, and on the station weapons.c's struct Wd (+3 pieces, +7 pieces left
out). Writes build/death-sickle/<base><TAG>/: capture.json, a screenshot of every frame 0-27 of Death's Sickle's runs
in each world (<world>-<run>-<frame>.png) and the two weapon pictures side by side, enlarged
(pic-<run>-<frame>.png: castle left, station right, his body's cell outlined).
"""
import json
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
from emu_checks import soma_weapon_gfx as G  # noqa: E402

SAVE_ROOM = 0x0003
WEAPON_ENT = 0x0201311C           # his weapon entity's pointer (soma_swing.py), 0 none
FRAMES = 40
SHOTS = 28
DEFAULT = "39g 39c 39a 26g 36g 29g 35g 37g 38g"
SHOTS_ALL = bool(os.environ.get("SHOTS_ALL"))
AIR_STEP = int(os.environ.get("AIR_STEP", "0"))      # frames RIGHT in the save room before each air run


def parse(runs):
    return [(int(r[:-1]), {"g": "ground", "c": "crouch", "a": "air", "r": "right"}[r[-1]]) for r in runs.split()]


def swing(t, world, stance, out, tag, shots):
    rows = []
    if stance == "crouch":
        t.keys("DOWN")
        t.run(30)
    elif stance == "air":
        t.keys("A")
        t.run(6)
    else:
        t.run(2)
    press = {"ground": "B", "crouch": "DOWN+B", "air": "A+B", "right": "B"}[stance]
    hold = {"ground": "none", "crouch": "DOWN", "air": "none", "right": "none"}[stance]
    for f in range(FRAMES):
        t.keys(press if f < 2 else hold)
        t.run(1)
        r = G.frame(t, world)
        r["px"] = {"%d,%d" % k: v for k, v in r["px"].items()}
        ents = G.oam(t.mem(G.OAM, 1024))
        body = [o for o in ents if (o["tile"] == 0x390 if world == "aria" else
                                    o["tile"] == 0 and o["shape"] == 1 and o["size"] == 3 and not o["affine"])]
        wpn = [o for o in ents if (0x200 <= o["tile"] < 0x390 if world == "aria" else 0x10 <= o["tile"] < 0x40)
               and o["pal"] == 1]
        if body:
            r["ents"] = [(o["x"] - body[0]["x"], o["y"] - body[0]["y"], o["tile"], o.get("m")) for o in wpn]
            r["body"] = (body[0]["x"], body[0]["y"])
        if world == "aria":     # his place and the weapon entity's, 16.16 (x at +0x40, y at +0x44)
            pe = t.mem(G.ENT, 0x48)
            r["his"] = list(struct.unpack_from("<ii", pe, 0x40))
            wp = t.read(WEAPON_ENT, 32)
            if 0x02000000 <= wp < 0x02040000:
                r["wpn"] = list(struct.unpack_from("<ii", t.mem(wp, 0x48), 0x40))
        if world == "fusion":
            wd = bytes(t.mem(G.WD, 8))
            r["wd_n"], r["wd_dropped"] = wd[3], wd[7]
            # SW_PROF images: the scanlines of the last heavy draw since the V-blank began (weapons.c PROF)
            r["prof"] = [(v - 160) % 228 for v in bytes(t.mem(0x030065B0, 7))]
        if shots and f < SHOTS:
            t.shot(os.path.join(out, "%s-%s-%02d.png" % (world, tag, f)))
        rows.append(r)
    t.keys("none")
    t.run(60)
    return rows


def png(path, w, h, rgb):
    raw = b"".join(b"\x00" + bytes(rgb[y * w * 3:(y + 1) * w * 3]) for y in range(h))

    def chunk(k, d):
        return struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d) & 0xFFFFFFFF)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
                 chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def side_by_side(path, pics, scale=3):
    x0, y0, W, H = -48, -72, 160, 144
    rgb = bytearray([40, 40, 48] * (W * len(pics) * H))
    for k, px in enumerate(pics):
        for key, v in px.items():
            x, y = map(int, key.split(","))
            if 0 <= x - x0 < W and 0 <= y - y0 < H:
                o = ((y - y0) * W * len(pics) + k * W + x - x0) * 3
                rgb[o:o + 3] = bytes([(v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3])
        for q in range(64):
            for (x, y) in ((q, 0), (q, 63), (0, q), (63, q)):
                o = ((y - y0) * W * len(pics) + k * W + x - x0) * 3
                if rgb[o:o + 3] == bytes([40, 40, 48]):
                    rgb[o:o + 3] = bytes([90, 90, 100])
    WW = W * len(pics)
    big = bytearray()
    for y in range(H * scale):
        row = rgb[(y // scale) * WW * 3:(y // scale + 1) * WW * 3]
        big += b"".join(row[x * 3:x * 3 + 3] * scale for x in range(WW))
    png(path, WW * scale, H * scale, big)


def main():
    base = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "vanilla" else None
    tag = sys.argv[2] if len(sys.argv) > 2 else ""
    runs = parse(os.environ.get("RUNS", DEFAULT))
    defines = {}
    for d in os.environ.get("DEFINES", "").split():
        k, _, v = d.partition("=")
        defines[k] = int(v, 0) if v else 1
    out = os.path.join(ROOT, "build", "death-sickle", (base or "vanilla") + tag)
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(out, "test"))
    img, _ = C.build_variant("death-sickle" + C.base_suffix(base) + tag, units="all", front_end=True,
                             hero_screen=True, hero_units=True, test_hooks="hero-probe", defines=defines or None,
                             **C.base_opts(base))
    aria, station = {}, {}
    t = F.tracer(img, out)

    def exit_to(to):
        for i, a in enumerate((G.NO_HERO, to & 0xFF, to >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, G.CMD_HERO_EXIT)
        return F.catch_entry(t, 60)

    def to_station(block, arrival, step):
        rec = G.soma_record(bytes(block))
        for i in range(0, len(rec), 4):
            t.write(G.HBUF + i, 32, int.from_bytes(rec[i:i + 4], "little"))
        F.probe(t, G.CMD_HERO_WRITE, G.SOMA)
        exit_to(arrival)
        for f in range(400):
            t.run(1)
            if t.read(F.F_MODE, 16) == 1 and F.frame_class(t.pixels())[0] != "black":
                break
        t.run(40)
        if step:
            t.keys("RIGHT")
            t.run(40)
            t.keys("none")
        t.run(30)

    def label(w, stance):
        return "%d%s" % (w, stance[0])

    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        F.wait_screen(t)
        F.key(t, "A")
        F.key(t, "A")
        F.key(t, "DOWN")
        t.keys("A")
        F.catch_entry(t, 40)
        t.keys("none")
        t.until(600, F.A_GS, 8, "==", G.GS_IN_GAME)
        t.run(20)
        exit_to(G.CASTLE)
        t.run(5)
        t.until(600, F.A_GS, 8, "==", G.GS_IN_GAME)
        calm = 0
        for _ in range(1500):
            calm = calm + 1 if t.read(F.A_GS, 8) == G.GS_IN_GAME and t.mem(G.ENT, 0x84)[0x0A] == 0 else 0
            if calm >= 90:
                break
            t.run(1)
        t.keys("LEFT")
        t.run(40)
        t.keys("none")
        t.run(30)
        for k, (w, stance) in enumerate([(0, "ground")] + runs):
            for _ in range(10):
                t.write(G.A_WEAPON_INV + w, 8, 1)
                t.write(G.A_WEAPON, 8, w)
                t.run(3)
                if t.read(G.A_WEAPON, 8) == w:
                    break
            t.keys("RIGHT" if stance == "right" else "LEFT")
            t.run(3)
            t.keys("none")
            t.run(40)
            rows = swing(t, "aria", stance, out, label(w, stance), w == 39 or SHOTS_ALL)
            if k:
                aria[label(w, stance)] = rows
        block = bytearray(t.mem(G.ARIA_PLAYER, 0x190))
        block[0x0C] = runs[0][0]
        block[0x58 + runs[0][0]] = 1
        to_station(block, G.TUBE, True)
        for w, stance in runs:
            if stance == "air":
                continue
            t.write(G.W_WEAPON, 8, w)
            t.keys("RIGHT")
            t.run(6)
            t.keys("none")
            t.run(20)
            if stance != "right":       # (facing right: the step right has turned him)
                t.keys("LEFT")
                t.run(3)
                t.keys("none")
            t.run(40)
            station[label(w, stance)] = swing(t, "fusion", stance, out, label(w, stance), w == 39 or SHOTS_ALL)
        if any(s == "air" for _, s in runs):
            to_station(block, SAVE_ROOM, False)
            for w, stance in runs:
                if stance != "air":
                    continue
                t.write(G.W_WEAPON, 8, w)
                if AIR_STEP:            # away from the screen's left edge (where a turned entry's place is negative)
                    t.keys("RIGHT")
                    t.run(AIR_STEP)
                    t.keys("none")
                    t.run(20)
                t.keys("LEFT")
                t.run(3)
                t.keys("none")
                t.run(40)
                station[label(w, stance)] = swing(t, "fusion", stance, out, label(w, stance), w == 39 or SHOTS_ALL)
    finally:
        t.close()

    res = {}
    for w, stance in runs:
        lb = label(w, stance)
        a, s = aria[lb], station[lb]
        bad = [f for f in range(FRAMES) if a[f]["px"] != s[f]["px"]]
        res[lb] = {"frames_differ": bad, "aria_drawn": sum(1 for r in a if r["px"]),
                   "station_drawn": sum(1 for r in s if r["px"]),
                   "aria_entries": max(r["n"] for r in a), "station_entries": max(r["n"] for r in s),
                   "station_dropped": max(r["wd_dropped"] for r in s) - min(r["wd_dropped"] for r in s),
                   "pixels": [(len(a[f]["px"]), len(s[f]["px"])) for f in range(FRAMES)],
                   "only_aria": [len(set(a[f]["px"]) - set(s[f]["px"])) for f in range(FRAMES)],
                   "only_station": [len(set(s[f]["px"]) - set(a[f]["px"])) for f in range(FRAMES)],
                   "colour_differs": [sum(1 for q in set(a[f]["px"]) & set(s[f]["px"]) if a[f]["px"][q] != s[f]["px"][q])
                                      for f in range(FRAMES)]}
        print("%-5s Aria drew %2d frames (entries up to %d), station %2d (entries up to %d, pieces left out %d); "
              "frames differ %d: %r" % (lb, res[lb]["aria_drawn"], res[lb]["aria_entries"], res[lb]["station_drawn"],
                                        res[lb]["station_entries"], res[lb]["station_dropped"], len(bad), bad[:12]))
        if "SW_PROF" in os.environ.get("DEFINES", ""):
            ends = [r["prof"][6] for r in s[1:26] if r["px"]]
            print("      SW_PROF: the heavy draw's end, lines after the V-blank began: most %d, by frame %r" % (
                max(ends) if ends else -1, ends))
        if bad:
            f = bad[0]
            print("      first: frame %d, Aria %d pixels, station %d; only Aria's %d, only the station's %d, colour %d"
                  % (f, len(a[f]["px"]), len(s[f]["px"]), res[lb]["only_aria"][f], res[lb]["only_station"][f],
                     res[lb]["colour_differs"][f]))
        if w == 39:
            for f in range(SHOTS):
                side_by_side(os.path.join(out, "pic-%s-%02d.png" % (lb, f)), [a[f]["px"], s[f]["px"]])
    with open(os.path.join(out, "capture.json"), "w") as fh:
        json.dump({"runs": res, "aria": aria, "station": station}, fh)


if __name__ == "__main__":
    main()
