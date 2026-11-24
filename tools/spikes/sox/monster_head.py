#!/usr/bin/env python3
"""Lane SX, the lead's note of 2026-11-22 (00-lead-directives.md, 2c4d5cd): "The second phase monster gets some odd
graphics at the top of its head when hit". docs/design/m14-sox.md 12.2.

    python3 tools/spikes/sox/monster_head.py [TAG]

One tracer session on sox.py's image (the playtest mode's options, the MARS base): soma-sax-monster's start (New as
Soma with Durandal, go mode, the Operations Deck, the mirror; its health 0, Fusion's monster), the charged swing given.
Then, before any hit and on the frames of each of his charged swings' hits on the monster: the screen, OBJ tiles
0x200-0x3FF, the OBJ palette rows, OAM and elemfx.c's struct Efx. Written to build/sox/monster-head/TAG/: the pictures,
and result.json with, for each hit frame, the tiles and rows changed since "before", the effect's graphics slot, and
every OAM entry that draws from a changed tile or row (its screen place, the monster's box beside it).
Emulator only (mGBA through tools/sram_trace.py).
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
from emu_checks import soma_sax as S  # noqa: E402
from emu_checks import sox as X  # noqa: E402

OAM_HW, PAL_OBJ, VRAM_T200 = 0x07000000, 0x05000200, 0x06014000
FX = 0x030066C8                         # elemfx.c struct Efx: two struct Fx of 12 B (+0 on, +0xA gslot)
SIZES = {(0, 0): (1, 1), (0, 1): (2, 2), (0, 2): (4, 4), (0, 3): (8, 8), (1, 0): (2, 1), (1, 1): (4, 1),
         (1, 2): (4, 2), (1, 3): (8, 4), (2, 0): (1, 2), (2, 1): (1, 4), (2, 2): (2, 4), (2, 3): (4, 8)}


def oam_all(t):
    raw = bytes(t.mem(OAM_HW, 1024))
    out = []
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", raw, 8 * i)
        if (a0 & 0x300) == 0x200:
            continue
        w, h = SIZES.get((a0 >> 14, a1 >> 14), (1, 1))
        tile = a2 & 0x3FF
        tiles = [tile + r * 32 + c for r in range(h) for c in range(w)]       # 2D mapping (Fusion's)
        out.append({"i": i, "x": a1 & 0x1FF, "y": a0 & 0xFF, "w": w, "h": h, "tile": tile, "row": a2 >> 12,
                    "prio": (a2 >> 10) & 3, "tiles": tiles})
    return out


def fx(t):
    b = bytes(t.mem(FX, 0x1D))
    return {"e": [{"on": b[12 * k], "n": b[12 * k + 1], "t": b[12 * k + 8], "gslot": b[12 * k + 0xA]}
                  for k in range(2)], "made": b[0x18], "dropped": b[0x19]}


def png(path, w, h, rgb):
    import zlib
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += rgb[3 * w * y:3 * w * (y + 1)]

    def chunk(k, d):
        c = struct.pack(">I", len(d)) + k + d
        return c + struct.pack(">I", zlib.crc32(k + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def crop(path, px, x0, y0, cw, ch, k=3):
    """An enlarged crop (k times) of the frame px = (w, h, rgb); grey outside the screen."""
    w, h, rgb = px
    out = bytearray()
    for y in range(ch * k):
        sy = y0 + y // k
        for x in range(cw * k):
            sx = x0 + x // k
            out += rgb[3 * (w * sy + sx):3 * (w * sy + sx) + 3] if 0 <= sx < w and 0 <= sy < h else b"\x40\x40\x40"
    png(path, cw * k, ch * k, out)


def near(oam, mx, my, r=48):
    return [{k: e[k] for k in ("i", "x", "y", "w", "h", "tile", "row", "prio")} for e in oam
            if abs(((e["x"] + 4 * e["w"]) & 0x1FF) - mx) < r + 32 and abs(((e["y"] + 4 * e["h"]) & 0xFF) - my) < r + 32]


def snap(t, out, tag):
    px = t.pixels(os.path.join(out, tag + ".png"))
    m = B.find(t, S.SAX_MONSTER)
    cam = [t.read(0x03001228, 16), t.read(0x0300122A, 16)]
    o = oam_all(t)
    sc = m and [(m["x"] - cam[0]) // 4, (m["y"] - cam[1]) // 4]
    if sc:
        crop(os.path.join(out, tag + "-zoom.png"), px, sc[0] - 80, sc[1] - 150, 160, 160)
    return {"tiles": bytes(t.mem(VRAM_T200, 0x200 * 32)), "pal": bytes(t.mem(PAL_OBJ, 512)), "oam": o,
            "fx": fx(t), "monster": m, "cam": cam, "screen": sc, "near": sc and near(o, sc[0], sc[1])}


def diff(a, b):
    tiles = [0x200 + k for k in range(0x200) if a["tiles"][32 * k:32 * k + 32] != b["tiles"][32 * k:32 * k + 32]]
    rows = [r for r in range(16) if a["pal"][32 * r:32 * r + 32] != b["pal"][32 * r:32 * r + 32]]
    ts = set(tiles)
    ents = [{k: e[k] for k in ("i", "x", "y", "w", "h", "tile", "row")} | {"changed_tiles": sorted(ts & set(e["tiles"]))}
            for e in b["oam"] if (ts & set(e["tiles"])) or (e["row"] in rows)]
    return {"tiles_changed": tiles, "rows_changed": rows, "entries": ents}


def main(argv):
    tag = argv[0] if argv else "now"
    out = os.path.join(ROOT, "build", "sox", "monster-head", tag)
    os.makedirs(out, exist_ok=True)
    img = X.image("sox-monster-head", "")
    res, problems = {"tag": tag, "image": img}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        S.to_fight(t, p, P, want, res, weapon=S.DURANDAL)
        S.appear(t, want, res, weapon=S.DURANDAL)
        t.write(S.REC_CHG, 8, t.read(S.REC_CHG, 8) | 1)
        s = S.sax(t)
        t.write(B.SPRITES + 0x38 * s["i"] + 0x14, 16, 0)
        S.monster(t, want, res)
        t.run(90)
        mon = lambda: B.find(t, S.SAX_MONSTER)
        rig = S.rig_for(t, mon, 24 * 4, floor=True)
        for i in range(30):
            S.keep(t)
            rig()
            t.run(1)
        before = snap(t, out, "before")
        res["before"] = {k: before[k] for k in ("fx", "monster", "cam", "screen", "near")}
        hits, last_hp, seen, pre = [], mon()["hp"], 0, before
        for i in range(1200):
            S.keep(t)
            m = mon()
            if not m or len(hits) >= 2:
                break
            rig()
            t.keys("B" if i % 80 < 70 else "none")
            if i % 80 >= 68:
                pre = snap(t, out, "pre%d" % len(hits))     # the frame before the hit, when it comes
            t.run(1)
            m = mon()
            f = fx(t)
            on = any(e["on"] for e in f["e"])
            if m and (m["hp"] < last_hp or (on and not seen)):
                seen = 1
                h = {"frame": i, "hp": [last_hp, m["hp"]], "shots": {}}
                for k, wait in enumerate((0, 2, 6, 12)):
                    if wait:
                        t.keys("none")
                        t.run(wait - (0, 2, 6, 12)[k - 1])
                    sn = snap(t, out, "hit%d-%02d" % (len(hits), wait))
                    h["shots"][wait] = {k: sn[k] for k in ("fx", "monster", "cam", "screen", "near")} | diff(before, sn)
                    h["shots"][wait]["vs_pre"] = diff(pre, sn)
                hits.append(h)
                last_hp = mon()["hp"] if mon() else 0
                seen = 0
            elif m:
                last_hp = m["hp"]
        t.keys("none")
        res["hits"] = hits
        # after: the effects ended, the monster on the floor again (as in "before"); what of its tiles is still changed
        used, aft = set(), None
        for i in range(900):
            S.keep(t)
            t.write(B.F_X, 16, S.FLOOR_FAR[0])          # he stands away: no more hits
            t.write(B.F_Y, 16, S.FLOOR_FAR[1])
            t.run(1)
            for e in oam_all(t):
                if e["row"] == 8:
                    used.update(e["tiles"])
            m = mon()
            if i > 120 and m and m["y"] >= before["monster"]["y"] - 4 and not any(e["on"] for e in fx(t)["e"]):
                aft = snap(t, out, "after")
                break
        m = mon()
        res["monster_gfx_slot"] = m and t.read(B.SPRITES + 0x38 * m["i"] + 0x1F, 8)
        res["monster_tiles"] = [hex(min(used)), hex(max(used)), len(used)] if used else None
        if aft:
            d = diff(before, aft)
            res["after"] = {k: aft[k] for k in ("fx", "monster", "screen")} | {
                "tiles_changed": [hex(x) for x in d["tiles_changed"]], "rows_changed": d["rows_changed"],
                "changed_tiles_the_monster_draws": [hex(x) for x in sorted(set(d["tiles_changed"]) & used)]}
        print("monster gfx slot", res["monster_gfx_slot"], "tiles drawn (row 8)", res["monster_tiles"])
        print("after:", res.get("after", {}).get("tiles_changed"), "of them drawn by the monster:",
              res.get("after", {}).get("changed_tiles_the_monster_draws"))
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    for h in hits:
        for w, sh in h["shots"].items():
            print("hit frame %d +%s: hp %r fx %r monster at %r; vs before: tiles %d rows %r entries %d; vs the frame "
                  "before the hit: tiles %r rows %r" % (
                      h["frame"], w, h["hp"], [(e["on"], e["gslot"]) for e in sh["fx"]["e"]], sh["screen"],
                      len(sh["tiles_changed"]), sh["rows_changed"], len(sh["entries"]),
                      [hex(x) for x in sh["vs_pre"]["tiles_changed"]][:12], sh["vs_pre"]["rows_changed"]))
    print("problems:", problems)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
