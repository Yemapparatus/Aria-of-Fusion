"""Samus HUD prototype driver (docs/design/port-samus-hud-proto.md). Builds a test image (Aria unit, cold-boot
arrival dance-hall 03-23, test unit samus-hud) under build/samus-hud-proto/, runs it in the tracer (one session,
< 60 s): vanilla HUD first, then the Samus HUD with several energy and missile values, then the HP-word proxy
under an enemy hit. Writes build/samus-hud-proto/result.json and screenshots; records only RAM values, BG0 cell
numbers and OAM attributes (no ROM bytes).

    python3 tools/spikes/samus-hud-proto/run_hud.py [--phase hud|hit|all]
"""
import argparse
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build_combined  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-hud-proto")
BOX = 0x0203FF00
A_MENU, A_FRAME = 0x02000064, 0x02000000
HP, HPMAX, ROLL = 0x0201327A, 0x0201327E, 0x02000404
P = 0x020004E4
HUD_SLOTS = [P + i * 0x84 for i in range(0x16, 0x1A)]


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def hud_entity(t):
    for a in HUD_SLOTS:
        if t.read(a) & ~1 == 0x0884306C:
            return a
    return None


def oam_corner(t):
    oam = t.mem(0x07000000, 0x400)
    out = []
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", oam, i * 8)
        if (a0 >> 8) & 3 == 2:
            continue
        x, y = a1 & 0x1FF, a0 & 0xFF
        if x < 120 and y < 40:
            out.append({"i": i, "x": x, "y": y, "tile": a2 & 0x3FF, "pal": a2 >> 12, "prio": (a2 >> 10) & 3})
    return out


def bg0_rows(t):
    bgcnt = t.read(0x04000008, 16)
    m = t.mem(0x06000000 + ((bgcnt >> 8) & 0x1F) * 0x800, 64 * 5)
    return [[struct.unpack_from("<H", m, (r * 32 + c) * 2)[0] for c in range(13)] for r in range(5)]


def digits_of(o):
    """The OAM digits read left to right, by row, as text (tile 128+d = d)."""
    rows = {}
    for e in sorted(o, key=lambda e: (e["y"], e["x"])):
        if 128 <= e["tile"] <= 137:
            rows.setdefault(e["y"], []).append(str(e["tile"] - 128))
    return {str(y): "".join(v) for y, v in rows.items()}


def snap(t, tag, base_bg=None):
    o = oam_corner(t)
    bg = bg0_rows(t)
    r = {"tag": tag, "frame": t.frame(), "menu": t.read(A_MENU, 8), "hp": s16(t.read(HP, 16)),
         "hpmax": t.read(HPMAX, 16), "roll": s16(t.read(ROLL, 16)), "box_updates": t.read(BOX + 8),
         "box_draws": t.read(BOX + 12), "oam_corner": o, "oam_digits_by_row": digits_of(o)}
    e = hud_entity(t)
    r["hud_entity"] = hex(e) if e else None
    if e:
        r["hud_cached_value"] = t.read(e + 0x2C)
        r["hud_draw_ptr"] = hex(t.read(e + 4))
    if base_bg is not None:
        r["bg0_cells_changed_vs_vanilla"] = [[c, rr] for rr in range(5) for c in range(13)
                                             if bg[rr][c] != base_bg[rr][c]]
    t.shot(os.path.join(OUT, "%s.png" % tag))
    return r, bg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="all")
    ap.add_argument("--mp-cell", type=int, default=0, help="hud phase: BG0 cell value written over the MP bar")
    ap.add_argument("--dy", type=int, default=10, help="missile number y offset from the HP number")
    ap.add_argument("--control", action="store_true", help="hit phase with the flag clear (vanilla HUD), same HP")
    a = ap.parse_args()
    d = os.path.join(OUT, "img")
    build_combined.build(units="aria", out_dir=d, cold_boot_arrival="aria:dance-hall-03-23",
                         test_hooks=("samus-hud",))
    rom = os.path.join(d, "combined.gba")
    res = {"snaps": []}
    t = T.Tracer(rom, os.path.join(OUT, "scratch"), timeout=58)
    try:
        met, fr = t.until(1500, A_MENU, 8, "==", 1)
        res["in_play_frame"] = fr if met else None
        t.run(60)
        res["box_nonzero_before"] = sum(1 for b in t.mem(BOX, 16)[:8] if b)
        s, base_bg = snap(t, "00-vanilla")
        res["snaps"].append(s)
        res["bg0_vanilla_rows"] = base_bg
        if a.phase in ("hud", "all"):
            t.write(BOX + 6, 8, 57)
            t.write(BOX + 7, 8, a.dy & 0xFF)
            t.write(BOX + 1, 8, 0)
            t.write(BOX + 16, 16, a.mp_cell)
            for i, (en, mi) in enumerate(((99, 0), (199, 10), (1299, 255))):
                t.write(BOX + 2, 16, en)
                t.write(BOX + 4, 16, mi)
                t.write(BOX + 0, 8, 1)
                t.run(10)
                s, _ = snap(t, "%02d-samus-e%d-m%d%s" % (i + 1, en, mi, ("-mpcell-dy%d" % a.dy) if a.mp_cell else ""), base_bg)
                res["snaps"].append(s)
            t.write(BOX + 0, 8, 0)
            t.run(10)
            s, _ = snap(t, "04-flag-cleared" + (("-mpcell-dy%d" % a.dy) if a.mp_cell else ""), base_bg)
            res["snaps"].append(s)
        if a.phase in ("hit", "all", "death"):
            e0 = 20 if a.phase == "death" else 199
            # HP-word proxy: energy 199 lives in Aria's HP words; the number shows the HP word directly.
            t.write(BOX + 6, 8, 57)
            t.write(BOX + 7, 8, 10)
            t.write(HPMAX, 16, 199)
            t.write(HP, 16, e0)
            t.write(BOX + 4, 16, 10)
            t.write(BOX + 1, 8, 1)
            t.write(BOX + 0, 8, 0 if a.control else 1)
            pre = "c" if a.control else ("d" if a.phase == "death" else "")
            t.run(5)
            s, _ = snap(t, pre + ("05-proxy-%d" % e0), base_bg)
            res["snaps"].append(s)
            # Walk to find an enemy: right, then left. Stop at the first HP drop.
            hits = []
            last = s16(t.read(HP, 16))
            # Right leads out of the room through the crossing (first run: the engine handed over, EWRAM cleared);
            # walk left, jumping now and then, and stop at the first change of the HP word.
            res["hp_words_after_write"] = [t.read(a, 16) for a in (0x0201327A, 0x0201327C, 0x0201327E, 0x02013280)]
            res["rooms_entered"] = 0
            for k in (["LEFT"] * 8 + ["LEFT+A"]) * 12:
                t.keys(k)
                for _ in range(4):
                    t.run(5)
                    hp = s16(t.read(HP, 16))
                    res.setdefault("timeline", []).append([t.frame(), t.read(A_MENU, 8), hp, t.read(BOX, 8),
                                                           t.read(BOX + 8)])
                    if t.read(A_MENU, 8) != 1:
                        t.keys(None)
                        met, fr = t.until(400, A_MENU, 8, "==", 1)
                        res["rooms_entered"] += 1
                        if not met:
                            hits.append({"frame": t.frame(), "left_play": True})
                            break
                        last = s16(t.read(HP, 16))
                        t.keys(k)
                    if hp != last:
                        hits.append({"frame": t.frame(), "from": last, "to": hp, "dmg": last - hp,
                                     "soma_x": s16(t.read(P + 0x42, 16)), "keys": k})
                        last = hp
                if hits:
                    break
            t.keys(None)
            res["hits"] = hits
            t.run(3)
            s, _ = snap(t, pre + "06-proxy-after-hit", base_bg)
            res["snaps"].append(s)
            t.run(60)
            s, _ = snap(t, pre + "07-proxy-after-hit-60f", base_bg)
            res["snaps"].append(s)
            if a.phase == "death":
                t.run(240)
                res["after_death_240f"] = {"menu": t.read(A_MENU, 8), "hp": s16(t.read(HP, 16)),
                                           "frame": t.frame()}
                s, _ = snap(t, "08-death-240f", base_bg)
                res["snaps"].append(s)
    finally:
        try:
            t.close()
        except Exception as ex:  # noqa: BLE001
            res["close_error"] = str(ex)
    name = "result-%s%s%s.json" % (a.phase, "-control" if a.control else "", ("-mpcell-dy%d" % a.dy) if a.mp_cell else "")
    with open(os.path.join(OUT, name), "w") as f:
        json.dump(res, f, indent=1)
    for s in res["snaps"]:
        print(s["tag"], s["hp"], s["roll"], s.get("hud_cached_value"), s["oam_digits_by_row"],
              s.get("bg0_cells_changed_vs_vanilla"), s["box_updates"], s["box_draws"])
    print("hits", res.get("hits"), "in_play", res.get("in_play_frame"), res.get("box_nonzero_before"))


if __name__ == "__main__":
    main()
