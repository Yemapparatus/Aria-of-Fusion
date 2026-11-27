"""Spike (lane I, R2 batch 4; docs/design/m14-integration.md 8): does any frame of Samus's on the station use OBJ
tile 0x3F, the tile lane CP's compass takes while she is the hero (docs/design/m15-compass.md 6)?

On each MARS base (mars: the compass check's composition, its seed's compass table written; mars-demo: `make
demo-mars`'s options), New as Samus, then a run of her poses on the floor she starts on: running both ways, a
standing and a running jump, a spin jump, crouching, the morph ball and back, firing level, up and diagonally (R, L),
aiming down in the air. Every frame: each OAM entry that is shown (not hidden or disabled), its tiles worked out from
its shape, size and the OBJ mapping (DISPCNT bit 6), and every entry naming tile 0x3F that is not the compass's own
(8 x 8 at x 100, y 10, row 3) is reported. It also prints which tiles of 0x00-0x3F her entries named over the run, to
show the poses were reached, and how many frames had the compass entry.

    cd tools && python3 spikes/integration-r2/compass_tile.py [mars|mars-demo ...]
Results: build/integration-r2/compass-tile/<base>/result.json.
"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import compass as CP  # noqa: E402
from emu_checks.soma_life import Play  # noqa: E402
import projconfig  # noqa: E402

OAM, DISPCNT = 0x07000000, 0x04000000
SIZES = {0: [(8, 8), (16, 16), (32, 32), (64, 64)], 1: [(16, 8), (32, 8), (32, 16), (64, 32)],
         2: [(8, 16), (8, 32), (16, 32), (32, 64)]}
TILE = 0x3F
POSES = [("none", 60), ("RIGHT", 50), ("LEFT", 50), ("none", 20), ("A", 40), ("none", 30), ("RIGHT A", 45),
         ("RIGHT", 10), ("none", 30), ("LEFT A", 15), ("LEFT", 40), ("none", 30), ("DOWN", 8), ("none", 20),
         ("DOWN", 8), ("none", 20), ("RIGHT", 30), ("UP", 8), ("none", 10), ("UP", 8), ("none", 20), ("B", 6),
         ("none", 10), ("UP B", 10), ("none", 10), ("R", 20), ("R B", 10), ("L", 20), ("L B", 10), ("none", 10),
         ("A", 20), ("DOWN B", 15), ("none", 30), ("RIGHT A", 20), ("RIGHT R", 20), ("none", 30)]


def tiles_of(a0, a1, a2, one_d):
    shape, size = a0 >> 14, a1 >> 14
    if shape == 3:
        return []
    w, h = SIZES[shape][size]
    t0, bpp8 = a2 & 0x3FF, bool(a0 & 0x2000)
    step = 2 if bpp8 else 1
    cols, rows = w // 8, h // 8
    out = []
    for r in range(rows):
        for c in range(cols):
            out.append((t0 + (r * cols + c) * step) if one_d else (t0 + r * 32 + c * step))
    return out


def frame_entries(t):
    oam = bytes(t.mem(OAM, 1024))
    one_d = bool(t.read(DISPCNT, 16) & 0x40)
    out = []
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", oam, 8 * i)
        if a0 & 0x300 == 0x200:          # disabled
            continue
        out.append((i, a0, a1, a2, tiles_of(a0, a1, a2, one_d)))
    return out, one_d


def is_compass(a0, a1, a2):
    return (a0 & 0xFF, a1 & 0x1FF, a2 & 0x3FF, a2 >> 12, a0 >> 14, a1 >> 14) == (CP.OBJ_Y, CP.OBJ_X, TILE, 3, 0, 0)


def run(base):
    out = os.path.join(projconfig.BUILD, "integration-r2", "compass-tile", base)
    C.set_out(out)
    if base == "mars":
        path, spec, _, _ = CP.seedspec(C.out_dir("seed"))
        img, info = C.build_variant("compass-tile-mars", units="all", front_end=True, hero_screen=True,
                                    hero_units=True, samus_pickups="seeds/samus-pickups.json",
                                    soma_pickups="seeds/soma-pickups.json", one_pool=True, seed_tables=path,
                                    fusion_base="mars")
    else:
        from emu_checks import demo_world as W
        img, info = C.build_variant("compass-tile-mars-demo", units="all", front_end=True, hero_screen=True,
                                    hero_units=True, links=W.LINKS, fusion_base="mars-demo", **W.starts())
    p = Play(img, out, "tmp")
    t = p.t
    res = {"base": base, "hits": [], "frames": 0, "compass_frames": 0, "her_tiles_low": set(), "mapping_1d": None}
    try:
        aid = p.new(soma=False)
        res["new"] = aid
        res["lit"] = p.fusion_lit()
        t.run(240)                       # past the ship's release or the elevator's ride
        for k, n in POSES:
            t.keys(k)
            for _ in range(n):
                t.run(1)
                ents, one_d = frame_entries(t)
                res["mapping_1d"] = one_d
                res["frames"] += 1
                for i, a0, a1, a2, tl in ents:
                    if is_compass(a0, a1, a2):
                        res["compass_frames"] += 1
                        continue
                    res["her_tiles_low"].update(x for x in tl if x < 0x40)
                    if TILE in tl:
                        res["hits"].append({"frame": res["frames"], "keys": k, "entry": i,
                                            "attr": "%04X %04X %04X" % (a0, a1, a2)})
            t.shot(os.path.join(out, "pose-%02d.png" % POSES.index((k, n))))
        t.keys("none")
    finally:
        t.close()
    res["her_tiles_low"] = sorted(res["her_tiles_low"])
    res["max_low_tile"] = max(res["her_tiles_low"]) if res["her_tiles_low"] else None
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1)
    return res


if __name__ == "__main__":
    for b in sys.argv[1:] or ["mars", "mars-demo"]:
        r = run(b)
        print(b, "frames", r["frames"], "compass frames", r["compass_frames"], "1D", r["mapping_1d"], "hits",
              len(r["hits"]), "max tile of 0x00-0x3F named", r["max_low_tile"] if r["max_low_tile"] is None
              else "0x%02X" % r["max_low_tile"], r["hits"][:3])
