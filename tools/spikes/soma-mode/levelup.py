#!/usr/bin/env python3
"""soma-mode spike (research only): Aria's LEVEL UP sign, frame by frame (docs/design/m8-soma-engine-r3.md 8; first
measured in m8-soma-mode.md 50 with balance.py MODE=levelup).

The soma-combat lab's image: New as Soma, his experience one short of level 2 (EXP, default 83), Aria's room request
to 00-03 (its zombies), swings (RIGHT+B every 30 frames) until the sign's entity (draw routine cvaos sub_08045454)
exists; then KEYS (default "RIGHT": does he move while it shows?) held for AFTER frames (default 75). A row per frame from 30 frames
before the sign to its end: the sign's counter (+0x0D) and place, its OAM entry and its matrix (the entity's +0x58
bits 0-4), the sparkles (sub_080451F4 entities: place, speed, acceleration, counter), his place, animation and state,
the zombies' places, the damage numbers (sub_08042DE8 entities: place and value), Aria's music player 2 song id, the
byte EwramData +0xA074 and OBJ palette row 6. Writes build/soma-combat/levelup-<TAG>/levelup.json and pictures.

    python3 tools/spikes/soma-mode/levelup.py
    KEYS=none TAG=still python3 tools/spikes/soma-mode/levelup.py
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

P0, SLOT = 0x020004E4, 0x84
EW = 0x02000000
PB = L.ARIA_PLAYER
INFO2 = 0x03005420                  # Aria's music player 2's info (sound_probe.py)
SONGS = 0x0827CD38


def fn_addr(a):
    out = subprocess.check_output([sys.executable, os.path.join(L.TOOLS, "layout.py"), "aria", a], text=True)
    return int(re.findall(r"0x[0-9A-Fa-f]{8}", out)[-1], 16) | 1


def s32(b, o):
    return int.from_bytes(b[o:o + 4], "little", signed=True)


def oam_all(t):
    m = bytes(t.mem(0x07000000, 1024))
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(m[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 & 0x0300) == 0x0200:
            continue
        aff = (a0 >> 8) & 1
        out.append({"i": i, "x": a1 & 0x1FF, "y": a0 & 0xFF, "shape": a0 >> 14, "size": a1 >> 14, "aff": aff,
                    "dbl": (a0 >> 9) & 1 if aff else 0, "mat": (a1 >> 9) & 31 if aff else None,
                    "flip": (a1 >> 12) & 3 if not aff else None, "tile": a2 & 0x3FF, "prio": (a2 >> 10) & 3,
                    "pal": a2 >> 12, "mode": (a0 >> 10) & 3})
    return out


def main():
    tag = os.environ.get("TAG", "right")
    keys = os.environ.get("KEYS", "RIGHT")
    sign_fn, spark_fn, num_fn = fn_addr("0x08045454"), fn_addr("0x080451F4"), fn_addr("0x08042DE8")
    lab = L.Lab("levelup-" + tag, None, variant="lab-spear")
    t = lab.t
    img = open(lab.img, "rb").read()
    tab = SONGS + lab.delta - 0x08000000
    ids = {int.from_bytes(img[tab + 8 * i:tab + 8 * i + 4], "little"): i for i in range(495)}
    out = {"keys": keys}

    def row(f):
        ents = {}
        for e in range(0, 0xD0):
            b = bytes(t.mem(P0 + e * SLOT, SLOT))
            fn = int.from_bytes(b[4:8], "little")
            if fn in (sign_fn, spark_fn):
                ents.setdefault(fn, []).append((e, b))
            if int.from_bytes(b[0:4], "little") == num_fn and b[0x0D]:     # the numbers' update is at +0
                ents.setdefault(num_fn, []).append((e, b))
        sign = ents.get(sign_fn, [])
        r = {"f": f, "soma": lab.aria_row(), "song2": ids.get(t.read(INFO2, 32)), "st2": t.read(INFO2 + 4, 32),
             "a074": t.read(EW + 0xA074, 8), "oam": oam_all(t)}
        del r["soma"]["e"]
        if sign:
            e, b = sign[0]
            m = b[0x58] & 31
            r["sign"] = {"slot": e, "n": b[0x0D], "life": b[0x19], "x": s32(b, 0x40) / 65536.0,
                         "y": s32(b, 0x44) / 65536.0, "mat": m,
                         "m": [t.read(0x07000006 + 32 * m + 8 * j, 16) for j in range(4)]}
        r["sparks"] = [{"slot": e, "x": s32(b, 0x40) / 65536.0, "y": s32(b, 0x44) / 65536.0, "vx": s32(b, 0x48),
                        "vy": s32(b, 0x4C), "ax": s32(b, 0x50), "ay": s32(b, 0x54), "n": b[0x0D], "life": b[0x19],
                        "anim": b[0x65]} for e, b in ents.get(spark_fn, [])]
        r["nums"] = [{"slot": e, "n": b[0x0D], "x": s32(b, 0x40) / 65536.0, "y": s32(b, 0x44) / 65536.0,
                      "d": [x for x in b[0x18:0x23] if x != 12]} for e, b in ents.get(num_fn, [])]
        return r

    try:
        lab.new_soma()
        t.run(30)
        sys.path.insert(0, L.TOOLS)
        from emu_checks.crossing_progress import aria_room_request
        aria_room_request(t, 0, 3, 300, 159)
        t.run(30)
        for _ in range(300):
            t.run(2)
            if t.read(0x02000064, 8) == 1:
                break
        t.run(40)
        t.write(PB + 0x30, 32, int(os.environ.get("EXP", "83")))
        rows, seen, f = [], None, 0
        for i in range(1500):
            if seen is None:
                t.keys("RIGHT+B" if i % 30 < 2 else "none")
            else:
                t.keys(keys)
            t.run(1)
            f += 1
            r = row(f)
            rows.append(r)
            if seen is None:
                rows = rows[-30:]
                if "sign" in r:
                    seen = f
            if seen is not None and f - seen in (0, 2, 3, 4, 6, 8, 12, 16, 30, 54, 61, 62):
                t.shot(os.path.join(lab.out, "lv-%02d.png" % (f - seen)))
            if seen is not None and f - seen > int(os.environ.get("AFTER", "75")):
                break
        t.keys("none")
        out["seen"], out["rows"] = seen, rows
        out["pal6"] = bytes(t.mem(0x05000200 + 6 * 32, 32)).hex()
        out["level"] = t.read(PB + 0x1D, 8)
    finally:
        lab.close()
    lab.save("levelup.json", out)
    print("seen", out.get("seen"), "level", out.get("level"))
    for r in out.get("rows", []):
        s = r.get("sign")
        print(r["f"] - (out["seen"] or 0), "n", s and s["n"], "m", s and s["m"], "soma x %.2f anim %s st %s" % (
            r["soma"]["x"], r["soma"]["anim"], r["soma"]["state"]), "hp", r["soma"]["hp"], "song2", r["song2"], "a074", r["a074"],
            "sparks", len(r["sparks"]), "nums", [(n["n"], n["y"]) for n in r["nums"]])


if __name__ == "__main__":
    main()
