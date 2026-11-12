"""The palette row of candles (and so of the soul's particles, which take the soul entity's row: cvaos 0x08044792):
entity +0x5A bits 3-6, in 00-03 and 00-05, with either hero."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L
hero = sys.argv[1]
img = os.path.join(L.OUT, "images", "pre-%s" % hero, "combined.gba")
s = L.Sess(img, os.path.join(L.OUT, "candlepal"), hero)
t = s.t
try:
    L.wait_play(t, hero == "samus")
    for (sec, rm) in ((0, 3), (0, 5), (0, 0)):
        L.goto(s, hero == "samus", sec, rm, 215, 150)
        t.run(30)
        for e in L.entities(t):
            if e["hp"] <= 0:
                b = t.read(L.P0 + e["slot"] * 0x84 + 0x5A, 8)
                print(hero, "%02d-%02d" % (sec, rm), "slot", e["slot"], "upd %08X" % e["upd"], "at", e["x"], e["y"],
                      "pal", (b >> 3) & 15, "kind", e["kind36"])
finally:
    s.close()
