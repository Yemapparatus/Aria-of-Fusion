#!/usr/bin/env python3
"""Adversarial tests of the soma-hud test unit (docs/design/port-soma-hud-proto.md).

    python3 tools/spikes/test-soma-hud/t.py <mode>     modes: digits missiles toggle equiv scen dying mars
Images (build them first, all under build/test-soma-hud/):
    img        build_combined.py --test-hooks soma-hud --cold-boot-arrival fusion:s1-west-tube
    img-plain  same without --test-hooks
    img-mars   same as img with --fusion-base mars
Outputs: build/test-soma-hud/<mode>.json and PNGs. Expected glyphs are computed from the ROM in emulator memory at run
time; no ROM bytes are written to any file.
"""
import hashlib
import json
import os
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "test-soma-hud")
F_MODE = 0x03000BDE
BOX = 0x03007FE0
OAMBUF, NEXT = 0x03000DE8, 0x030011EE
ENERGY, WEAPONS, LOWHP = 0x03001310, 0x0300131B, 0x0300131F
POSE = 0x03001245
OBJ = 0x06010000
EDIG, ADIG = 0x083E7F1C, 0x083E7A9C


def h(b):
    return hashlib.sha1(b).hexdigest()[:10]


def oam(t, n=8):
    b = t.mem(OAMBUF, n * 8)
    return [list(struct.unpack_from("<HHH", b, i * 8)) for i in range(n)]


def hudtiles(t):
    return t.mem(OBJ + 0x50 * 32, 0x30 * 32)


def start(img, tag):
    t = T.Tracer(os.path.join(OUT, img, "combined.gba"), os.path.join(OUT, "tmp-" + tag), timeout=58)
    t.cmd("reset")
    _, met = t.frames(900, [(F_MODE, 16)], (F_MODE, 16, "==", 1))
    t.run(60)
    return t, bool(met)


def setbox(t, flag, hp=None, mp=None):
    if hp is not None:
        t.write(BOX + 2, 16, hp)
    if mp is not None:
        t.write(BOX + 4, 16, mp)
    t.write(BOX, 8, flag)


def exp_hp(edig, hp):
    hp = min(hp, 9999)
    d = [hp // 1000, hp // 100 % 10, hp // 10 % 10, hp % 10]
    out, lead = b"", True
    for i in range(4):
        if d[i] or i == 3:
            lead = False
        out += bytes(32) if lead else edig[d[i] * 32:(d[i] + 1) * 32]
    return out


def exp_mp(adig, mp):
    mp = min(mp, 999)
    hh, tt, oo = mp // 100, mp // 10 % 10, mp % 10
    if hh == 0:
        hh = 10
        if tt == 0:
            tt = 10
    a, b = bytearray(), bytearray()
    for r in range(8):
        a += adig[hh * 32 + r * 4:hh * 32 + r * 4 + 2] + adig[tt * 32 + r * 4:tt * 32 + r * 4 + 2]
        b += adig[oo * 32 + r * 4:oo * 32 + r * 4 + 2] + adig[0x160 + r * 4:0x160 + r * 4 + 2]
    return bytes(a + b)


def digits():
    t, ok = start("img", "digits")
    res = {"in_game": ok, "hp_bad": [], "mp_bad": [], "other_bad": []}
    edig, adig = t.mem(EDIG, 320), t.mem(ADIG, 0x180)
    try:
        base = hudtiles(t)
        for hp in [0, 1, 9, 10, 99, 100, 999, 1000, 9999, 10000, 65535, 1001, 909]:
            setbox(t, 1, hp, 5)
            t.run(2)
            g = t.mem(OBJ + 0x71 * 32, 4 * 32)
            if g != exp_hp(edig, hp):
                res["hp_bad"].append(hp)
            z = t.mem(OBJ + 0x53 * 32, 5 * 32) + t.mem(OBJ + 0x75 * 32, 3 * 32)
            if any(z):
                res["other_bad"].append(("tanks_not_clear", hp))
        for mp in list(range(0, 1000)) + [1000, 65535]:
            t.write(BOX + 4, 16, mp)
            t.run(1)
            g = t.mem(OBJ + 0x78 * 32, 64)
            if g != exp_mp(adig, mp):
                res["mp_bad"].append(mp)
        res["oam_soma"] = oam(t)
        res["next_soma"] = t.read(NEXT, 8)
        t.shot(os.path.join(OUT, "digits-last.png"))
        setbox(t, 0)
        t.run(4)
        res["restored_tiles_equal"] = hudtiles(t) == base
        res["mode_end"] = t.read(F_MODE, 16)
    finally:
        t.close()
    return res


def missiles():
    IMGV = os.environ.get("TSH_IMG", "img")
    t, ok = start(IMGV, "missiles-" + IMGV)
    _setbox = setbox if IMGV == "img" else (lambda *a: None)
    res = {"in_game": ok}
    try:
        t.write(WEAPONS, 8, t.read(WEAPONS, 8) | 0x21)
        t.write(ENERGY + 4, 16, 37)
        t.write(ENERGY + 6, 16, 50)
        t.write(ENERGY + 8, 8, 5)
        t.write(ENERGY + 9, 8, 10)
        t.run(4)
        res["fusion_oam"], res["fusion_next"] = oam(t), t.read(NEXT, 8)
        base = hudtiles(t)
        t.shot(os.path.join(OUT, "missiles-fusion.png"))
        _setbox(t, 1, 1234, 567)
        t.run(4)
        res["soma_oam"], res["soma_next"] = oam(t), t.read(NEXT, 8)
        hw = t.mem(0x07000000, 64)
        res["hw_oam"] = [list(struct.unpack_from("<HHH", hw, i * 8)) for i in range(8)]
        t.shot(os.path.join(OUT, "missiles-soma.png"))
        # arm missiles (R) while Soma's HUD is up: does Samus's highlight leak into Soma's counter?
        t.keys("R")
        t.run(6)
        res["soma_R_tiles58"] = h(t.mem(OBJ + 0x58 * 32, 64))
        t.shot(os.path.join(OUT, "missiles-soma-R.png"))
        t.keys("none")
        t.run(6)
        res["soma_noR_tiles58"] = h(t.mem(OBJ + 0x58 * 32, 64))
        _setbox(t, 0)
        t.run(4)
        now = hudtiles(t)
        res["restored_tiles_equal"] = now == base
        res["restored_tile_diffs"] = ["0x%02X" % (0x50 + i) for i in range(0x30) if now[i*32:i*32+32] != base[i*32:i*32+32]]
        res["missile_counts"] = [t.read(ENERGY + 4, 16), t.read(ENERGY + 8, 8)]
        t.run(30)
        now = hudtiles(t)
        res["restored_tile_diffs_30f_later"] = ["0x%02X" % (0x50 + i) for i in range(0x30) if now[i*32:i*32+32] != base[i*32:i*32+32]]
        res["restored_oam"] = oam(t)
        t.shot(os.path.join(OUT, "missiles-back.png"))
    finally:
        t.close()
    return res


def toggle():
    t, ok = start("img", "toggle")
    res = {"in_game": ok}
    try:
        base, boam = hudtiles(t), oam(t)
        t.write(BOX + 2, 16, 4321)
        t.write(BOX + 4, 16, 876)
        bad = 0
        for i in range(600):
            t.write(BOX, 8, (i & 1) ^ 1)
            t.run(1)
            st = t.read(BOX + 1, 8)
            if st != ((i & 1) ^ 1):
                bad += 1
        res["state_mismatch_frames"] = bad
        t.write(BOX, 8, 0)
        t.run(4)
        res["restored_tiles_equal"] = hudtiles(t) == base
        o = oam(t)
        res["oam_diff_slots"] = [i for i in range(5) if o[i] != boam[i]]
        res["mode_end"] = t.read(F_MODE, 16)
        t.shot(os.path.join(OUT, "toggle-end.png"))
    finally:
        t.close()
    return res


def equiv():
    res = {}
    keys = [("none", 30), ("LEFT", 40), ("none", 10), ("RIGHT", 60), ("A", 20), ("none", 40), ("LEFT", 120),
            ("none", 120)]
    for img in ["img", "img-plain"]:
        t, ok = start(img, "equiv-" + img)
        r = {"in_game": ok, "steps": []}
        try:
            for k, n in keys:
                t.keys(k)
                t.run(n)
                png = os.path.join(OUT, "equiv-%s-%d.png" % (img, t.frame()))
                t.shot(png)
                with open(png, "rb") as f:
                    ph = h(f.read())
                r["steps"].append({"frame": t.frame(), "png": ph, "oam": h(t.mem(0x07000000, 1024)),
                                   "objvram": h(t.mem(OBJ, 0x8000)), "iwram_no_box": h(t.mem(0x03000000, 0x7FE0))})
        finally:
            t.close()
        res[img] = r
    a, b = res["img"]["steps"], res["img-plain"]["steps"]
    res["diff"] = [{k: (x[k] == y[k]) for k in x} for x, y in zip(a, b)]
    return res


def scen():
    """Flag set, then walk left through the door, pause, unpause, take a hit (hurt request)."""
    t, ok = start("img", "scen")
    res = {"in_game": ok, "steps": []}
    try:
        setbox(t, 1, 777, 66)
        t.run(2)

        def note(tag):
            t.shot(os.path.join(OUT, "scen-%s.png" % tag))
            res["steps"].append({"tag": tag, "frame": t.frame(), "mode": t.read(F_MODE, 16),
                                 "box": list(t.mem(BOX, 6)), "oam": oam(t, 6),
                                 "hp_tiles_ok": None, "pose": t.read(POSE, 8)})
        edig, adig = t.mem(EDIG, 320), t.mem(ADIG, 0x180)

        def chk():
            res["steps"][-1]["hp_tiles_ok"] = t.mem(OBJ + 0x71 * 32, 128) == exp_hp(edig, 777)
            res["steps"][-1]["mp_tiles_ok"] = t.mem(OBJ + 0x78 * 32, 64) == exp_mp(adig, 66)
        note("start"); chk()
        for i in range(10):
            t.keys("RIGHT")
            t.run(20)
            t.press("B", 2, 3)
            note("right%d" % i); chk()
        t.keys("none")
        t.run(60)
        note("after-door"); chk()
        t.press("START", 4, 60)
        note("paused"); chk()
        t.press("START", 4, 90)
        note("unpaused"); chk()
        t.write(POSE, 8, 69)      # SPOSE_HURT_REQUEST with energy left
        t.run(30)
        note("hurt"); chk()
        res["energy_after_hurt"] = t.read(ENERGY, 16)
    finally:
        t.close()
    return res


def dying():
    t, ok = start("img", "dying")
    res = {"in_game": ok, "steps": []}
    try:
        setbox(t, 1, 0, 0)
        t.run(2)
        t.write(ENERGY, 16, 0)
        t.write(POSE, 8, 69)
        for i in range(14):
            t.run(30)
            png = os.path.join(OUT, "dying-%02d.png" % i)
            t.shot(png)
            res["steps"].append({"frame": t.frame(), "mode": t.read(F_MODE, 16), "pose": t.read(POSE, 8),
                                 "box": list(t.mem(BOX, 2)), "pc": t.read(0x03007FFC, 32)})
    finally:
        t.close()
    return res


def mars():
    t, ok = start("img-mars", "mars")
    res = {"in_game": ok}
    try:
        setbox(t, 1, 1234, 567)
        t.run(4)
        res["box"] = list(t.mem(BOX, 6))
        res["oam"] = oam(t, 6)
        t.shot(os.path.join(OUT, "mars-flag.png"))
    finally:
        t.close()
    return res


if __name__ == "__main__":
    m = sys.argv[1]
    r = globals()[m]()
    if os.environ.get("TSH_IMG"):
        m += "-" + os.environ["TSH_IMG"]
    with open(os.path.join(OUT, m + ".json"), "w") as f:
        json.dump(r, f, indent=1)
    print(json.dumps(r)[:3000])
