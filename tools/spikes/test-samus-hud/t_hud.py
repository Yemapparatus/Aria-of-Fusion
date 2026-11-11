"""Adversarial test of the samus-hud test unit (docs/design/port-samus-hud-proto.md).
Images: build/test-samus-hud/img (with the unit) and img-ctl (without), both Aria unit, cold-boot arrival
dance-hall 03-23. Records RAM values, OAM attributes and BG0 cell numbers only (no ROM bytes).

    python3 tools/spikes/test-samus-hud/t_hud.py sweep|ident|menus
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "test-samus-hud")
BOX = 0x0203FF00
A_MENU = 0x02000064
HP = 0x0201327A
P = 0x020004E4
HUD_SLOTS = [P + i * 0x84 for i in range(0x16, 0x1A)]


def oam_digits(t):
    oam = t.mem(0x07000000, 0x400)
    rows = {}
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", oam, i * 8)
        if (a0 >> 8) & 3 == 2:
            continue
        x, y = a1 & 0x1FF, a0 & 0xFF
        if 128 <= (a2 & 0x3FF) <= 137 and y < 60:
            rows.setdefault(y, []).append((x, str((a2 & 0x3FF) - 128)))
    return {str(y): "".join(d for _, d in sorted(v)) for y, v in sorted(rows.items())}, oam


def bg0(t):
    bgcnt = t.read(0x04000008, 16)
    return t.mem(0x06000000 + ((bgcnt >> 8) & 0x1F) * 0x800, 0x800)


def hud_entity(t):
    for a in HUD_SLOTS:
        if t.read(a) & ~1 == 0x0884306C:
            return a
    return None


def tracer(img):
    return T.Tracer(os.path.join(OUT, img, "combined.gba"), os.path.join(OUT, "scratch"), timeout=58)


def start(t):
    met, fr = t.until(1500, A_MENU, 8, "==", 1)
    t.run(60)
    return fr


def sweep():
    res = {}
    t = tracer("img")
    try:
        res["in_play"] = start(t)
        t.write(BOX + 6, 8, 57)
        t.write(BOX + 7, 8, 10)
        t.write(BOX + 0, 8, 1)
        en = {}
        for v in (0, 1, 9, 10, 99, 100, 999, 1000, 9999, 32767, 32768, 65535):
            t.write(BOX + 2, 16, v)
            t.write(BOX + 4, 16, 7)
            t.run(3)
            en[str(v)], _ = oam_digits(t)
            if v in (0, 9999, 65535):
                t.shot(os.path.join(OUT, "sweep-e%d.png" % v))
        res["energy"] = en
        mi = {}
        bad = []
        for v in list(range(0, 256)) + [999, 1000, 65535]:
            t.write(BOX + 2, 16, 50)
            t.write(BOX + 4, 16, v)
            t.run(2)
            d, _ = oam_digits(t)
            mi[str(v)] = d
            if d.get("16") != str(v):
                bad.append([v, d])
        res["missiles_mismatch"] = bad
        res["missiles_sample"] = {k: mi[k] for k in ("0", "1", "9", "10", "99", "100", "255", "999", "1000", "65535")}
        t.shot(os.path.join(OUT, "sweep-m65535.png"))
        # toggle the flag every frame for 600 frames
        u0, d0 = t.read(BOX + 8), t.read(BOX + 12)
        for i in range(600):
            t.write(BOX, 8, i & 1)
            t.run(1)
        res["toggle"] = {"updates": t.read(BOX + 8) - u0, "samus_draws": t.read(BOX + 12) - d0,
                         "menu": t.read(A_MENU, 8), "frame": t.frame()}
        t.write(BOX, 8, 0)
        t.run(5)
        res["after_toggle_digits"], _ = oam_digits(t)
        e = hud_entity(t)
        res["after_toggle_draw_ptr"] = hex(t.read(e + 4)) if e else None
        t.shot(os.path.join(OUT, "after-toggle.png"))
    finally:
        t.close()
    json.dump(res, open(os.path.join(OUT, "sweep.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "energy"}, indent=0)[:3000])
    print(json.dumps(res["energy"]))


def ident_one(img):
    """Same script on both images, flag never set: snapshot OAM, BG0, HUD entity, mailbox at fixed points."""
    t = tracer(img)
    snaps = []
    try:
        start(t)
        seq = [("idle", None, 30), ("walkL", "LEFT", 40), ("idle2", None, 20), ("pause", "START", 0),
               ("pause_wait", None, 60), ("unpause", "START", 0), ("unpause_wait", None, 60),
               ("select", "SELECT", 0), ("select_wait", None, 60), ("select_back", "B", 0), ("back_wait", None, 60)]
        for tag, k, n in seq:
            if n == 0:
                t.press(k, 4, 30)
            else:
                t.keys(k)
                t.run(n)
                t.keys(None)
            _, oam = oam_digits(t)
            e = hud_entity(t)
            snaps.append({"tag": tag, "frame": t.frame(), "menu": t.read(A_MENU, 8),
                          "oam": oam.hex(), "bg0": bg0(t).hex(), "box": t.mem(BOX, 16).hex(),
                          "ent": t.mem(e, 0x84).hex() if e else None, "hp": t.read(HP, 16)})
            if tag in ("pause_wait", "select_wait"):
                t.shot(os.path.join(OUT, "ident-%s-%s.png" % (img, tag)))
    finally:
        t.close()
    return snaps


def ident():
    a = ident_one("img-ctl")
    b = ident_one("img")
    rep = []
    for x, y in zip(a, b):
        r = {"tag": x["tag"], "frames": [x["frame"], y["frame"]], "menu": [x["menu"], y["menu"]]}
        for k in ("oam", "bg0", "ent", "box"):
            if x[k] != y[k]:
                xa, ya = bytes.fromhex(x[k] or ""), bytes.fromhex(y[k] or "")
                r[k + "_diff_offsets"] = [i for i in range(min(len(xa), len(ya))) if xa[i] != ya[i]][:40]
        r["box_ctl"], r["box_test"] = x["box"], y["box"]
        rep.append(r)
    json.dump(rep, open(os.path.join(OUT, "ident.json"), "w"), indent=1)
    for r in rep:
        print(r)


def menus():
    res = []
    t = tracer("img")
    try:
        start(t)
        t.write(BOX + 6, 8, 57)
        t.write(BOX + 7, 8, 10)
        t.write(BOX + 2, 16, 1234)
        t.write(BOX + 4, 16, 42)
        t.write(BOX + 0, 8, 1)
        t.run(5)
        for tag, k in (("pause", "START"), ("unpause", "START"), ("select", "SELECT"), ("select_back", "B")):
            t.press(k, 4, 30)
            t.run(40)
            d, _ = oam_digits(t)
            res.append({"tag": tag, "frame": t.frame(), "menu": t.read(A_MENU, 8), "digits": d,
                        "box": t.mem(BOX, 16).hex()})
            t.shot(os.path.join(OUT, "menus-%s.png" % tag))
    finally:
        t.close()
    json.dump(res, open(os.path.join(OUT, "menus.json"), "w"), indent=1)
    for r in res:
        print(r)


if __name__ == "__main__":
    {"sweep": sweep, "ident": ident, "menus": menus}[sys.argv[1]]()
