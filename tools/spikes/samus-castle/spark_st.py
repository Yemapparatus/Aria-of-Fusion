#!/usr/bin/env python3
"""Samus's sideways shinespark at a slope on the station, where she is native (m3-heroes.md section 5, the lead's
decision of 2026-11-12: her spark at stairs as at the station's slopes). The demo image (BASE=mars-demo or empty for the
vanilla demo; on MARS the stored-spark timer is not at mf's address), New as SAMUS, the ride into 1/41, steps
("KEYS:N", "poke:V" stores a spark in gSamusAnimationInfo.shinesparkTimer 0x030012DC, "shot:NAME"). Measured with
    V=1 python3 tools/spikes/samus-castle/spark_st.py "LEFT:60,none:30,RIGHT:36,none:80,poke:180,RIGHT+A:2,RIGHT:70"
(from the bottom of 1/41's bowl: the spark meets the rising side and becomes a run at 5 px/frame up it)."""
import os, sys
sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
from emu_checks import _common as C, demo_world as W, adventure_play as AP, heroes_play as H
import sram_trace as T
out = os.path.join("build", "spark"); os.makedirs(out, exist_ok=True); C.set_out(out)
opts = dict(C.base_opts(os.environ.get("BASE") or None)); opts.update(W.starts())
img, _ = C.build_variant("spark-" + (os.environ.get("BASE") or "vanilla"), units="all", front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
SD = 0x03001244
def s16(v): return v - 0x10000 if v & 0x8000 else v
t = T.Tracer(img, os.path.join(out, "tmp-st"), timeout=60); P = []
p = AP.Play(t, P)
def st(): return (t.read(SD + 0x16, 16), t.read(SD + 0x18, 16), s16(t.read(SD + 0x1A, 16)), s16(t.read(SD + 0x1C, 16)), t.read(SD + 1, 8), t.read(SD + 3, 8))
try:
    t.sram_load(b"\xff" * T.SRAM_SIZE); t.cmd("reset"); t.clear_trace()
    H.new_game(p, 0, P, "N"); W.ride_in(p, P, "r")
    p.press("RIGHT", 2, 10)
    plan = sys.argv[1].split(",")
    for step in plan:
        k, n = step.split(":")
        if k == "poke":
            t.write(0x030012DC, 8, int(n)); continue
        if k == "shot":
            t.shot(os.path.join(out, "st-%s.png" % n)); continue
        t.keys(k)
        last = None
        for i in range(int(n)):
            t.run(1); s = st()
            if s != last and os.environ.get("V"): print(k, i, s)
            last = s
        print("after", step, "x,y,vx,vy,pose,forced", st())
finally:
    t.close()
