#!/usr/bin/env python3
"""Samus's knockback in mid-air: on the station, where she is native, and in the castle (docs/design/m3-heroes.md
section 5, the lead's question "Is that regular Fusion behavior or something you did?").

    python3 tools/spikes/samus-castle/knockback.py station         (from the repository root)
    BASE=vanilla python3 tools/spikes/samus-castle/knockback.py castle

station: the soma-life image, New as SAMUS into Sector 1 room 21, a standing jump, the room's sprite put on her right
until it hits. castle: the demo image (BASE=vanilla: her kit has no Screw Attack, whose spin kills zombies on contact),
New as SAMUS, the real ride into 00-04, 00-03 by Aria's room request, RIGHT with A taps until a zombie hits her.
Per frame: her Fusion x and velocities (her own gSamusData; in the castle in her swap buffer), pose, energy.
Output: build/sknock/<which>.json."""
import json, os, sys
sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
from emu_checks import _common as C, frontend_common as F, demo_world as W, adventure_play as AP, heroes_play as H
from emu_checks import soma_life as L
from emu_checks.crossing_progress import aria_room_request
import sram_trace as T
which = sys.argv[1]
out = os.path.join("build", "sknock"); os.makedirs(out, exist_ok=True); C.set_out(out)
def s16(v): return v - 0x10000 if v & 0x8000 else v
rows = []
if which == "station":
    img, _ = C.build_variant("sknock-st", units="all", front_end=True, hero_screen=True, hero_units=True, test_hooks="hero-probe")
    p = L.Play(img, out, "tmp-st"); t = p.t
    SD = 0x03001244
    try:
        L.samus_to_room21(p, lambda c, m, *a: None if c else print("WANT", m % a), "st")
        t.write(L.ENEMY + 4, 16, (t.read(L.F_X, 16) + 400) & 0xFFFF)
        print("start x", t.read(SD + 0x16, 16), "dir", hex(t.read(SD + 0x12, 16)))
        t.keys("A")
        for f in range(60):
            if f < 30 and f >= 4 and not any(r.get("hit") for r in rows):
                t.write(L.ENEMY + 4, 16, (t.read(L.F_X, 16) + 40) & 0xFFFF)
                t.write(L.ENEMY + 2, 16, t.read(L.F_Y, 16) + 1)
            else:
                t.write(L.ENEMY + 4, 16, (t.read(L.F_X, 16) + 400) & 0xFFFF)
            if f == 20: t.keys("none")
            t.run(1)
            r = {"f": f, "x": t.read(SD + 0x16, 16), "vx": s16(t.read(SD + 0x1A, 16)), "vy": s16(t.read(SD + 0x1C, 16)),
                 "pose": t.read(SD + 1, 8), "inv": t.read(SD + 5, 8), "en": t.read(L.G_EQ, 16)}
            r["hit"] = len(rows) > 0 and r["en"] < rows[0]["en"]
            rows.append(r)
    finally:
        t.close()
else:
    opts = dict(C.base_opts(os.environ.get("BASE") or None)); opts.update(W.starts())
    img, _ = C.build_variant("sknock-castle", units="all", front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    t = T.Tracer(img, os.path.join(out, "tmp-c"), timeout=60); P = []
    p = AP.Play(t, P)
    SB = 0x02035800; SD = SB + 0x1244; EQ = SB + 0x1310; P0 = 0x020004E4
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE); t.cmd("reset"); t.clear_trace()
        H.new_game(p, 0, P, "New"); W.ride_in(p, P, "ride"); W.step_off_and_board(p, 0, P, "board"); W.elevator_to_castle(p, P, "castle")
        aria_room_request(t, 0, 3, 300, 159); p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(0x02000064, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1: break
        p.run(40)
        # a live enemy slot to move onto her
        slot = None
        for e in range(0x1B, 0x49):
            a = P0 + e * 0x84
            if t.read(a, 32) and s16(t.read(a + 0x34, 16)) > 0: slot = a; break
        print("enemy slot", hex(slot) if slot else None, "P", P[-2:])
        en0 = t.read(EQ, 16)
        print("start x", t.read(SD + 0x16, 16), "energy", en0)
        hit_at = None
        for f in range(900):
            if hit_at is None:
                t.keys("RIGHT+A" if f % 24 < 18 else "RIGHT")
            elif f == hit_at + 1:
                t.keys("none")
            t.run(1)
            r = {"f": f, "x": t.read(SD + 0x16, 16), "vx": s16(t.read(SD + 0x1A, 16)), "vy": s16(t.read(SD + 0x1C, 16)),
                 "pose": t.read(SD + 1, 8), "inv": t.read(SD + 5, 8), "en": t.read(EQ, 16), "room": t.read(0x0200009E, 16)}
            r["hit"] = r["en"] < en0
            rows.append(r)
            if hit_at is None and r["hit"]:
                hit_at = f
            if hit_at is not None and f > hit_at + 40:
                break
    finally:
        t.close()
json.dump(rows, open(os.path.join(out, which + ".json"), "w"))
h = next((i for i, r in enumerate(rows) if r["hit"]), None)
print(which, "hit at", h)
for r in rows[(h or 0) - 2:(h or 0) + 34]:
    print("  ", r)
