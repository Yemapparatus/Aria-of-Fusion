"""A candle's hit record (+0x70..+0x7F) and its hitbox entry (0x03001A58 + 8 * (+0x73)), with the camera."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L
img = os.path.join(L.OUT, "images", "pre-soma", "combined.gba")
s = L.Sess(img, os.path.join(L.OUT, "candlebox"), "soma")
t = s.t
try:
    L.wait_play(t, False)
    L.goto(s, False, 0, 3, 215, 150)
    for k in range(3):
        t.run(20)
        cam = (t.read(L.CAM_X, 16), t.read(L.CAM_Y, 16))
        for e in L.entities(t):
            if e["upd"] & 0xFFFFFF == 0x845EE1:
                d = t.mem(L.P0 + e["slot"] * 0x84 + 0x70, 0x10)
                idx = d[3]
                hb = t.mem(0x03001A58 + idx * 8, 8)
                print("cam", cam, "candle", e["x"], e["y"], "scr", e["x"] - cam[0], e["y"] - cam[1], "rec", d.hex(),
                      "hb", idx, list(hb))
        hp = t.mem(0x03001A50, 8)
        print("player hurtbox 0x03001A50", list(hp), "player", L.hero_xy(t))
finally:
    s.close()
