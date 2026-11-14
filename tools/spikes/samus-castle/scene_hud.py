#!/usr/bin/env python3
"""samus-castle spike: what a removed story scene leaves behind (docs/design/m5-samus-castle.md 20).

The lead, 2026-11-14: "once I reached the room with Yoko's scene, the HUD graphics and music broke again".
Room 180 of the flat room list is Yoko Belnades' scene in the Clock Tower ("Hello, Soma."). Her in it, with a
picture of the screen before and after, and hashes of both palettes and of the BG tiles:

    python3 tools/spikes/samus-castle/scene_hud.py 180                      # the build as it is
    DEF=SM_MUT_KEEP_SCENES python3 tools/spikes/samus-castle/scene_hud.py 180   # the scene left to play

Measured (2026-11-14): with the scene left to play Aria takes the HUD down for it and puts it back when it ends;
with the unit removing the scene the HUD never comes back, and the picture shows it garbled. The damage is done
by the scene's own creation, before the unit can see it in a slot, so deleting it earlier cannot help -- what a
repair has to do is put back what the scene took down.
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C, adventure_play as AP, heroes_play as H, demo_world as W  # noqa: E402
import sram_trace as T  # noqa: E402

A_ROOM_REQ = (0x020003F8, 0x020003FC, 0x02000400)
ROOM_LIST = 0x0850E9AC
A_LOCK = 0x0200001B
SCENES_GONE = 0x0203F668
OUT = os.path.join(ROOT, "build", "samus-slopes")
rm = int(sys.argv[1])
DEF = os.environ.get("DEF")
opts = dict(C.base_opts("mars-demo"))
opts.update(W.starts())
if DEF:
    opts["defines"] = {DEF: 1}
img, _ = C.build_variant("yoko" + ("-" + DEF if DEF else ""), units="all", front_end=True,
                         hero_screen=True, hero_units=True, links=W.LINKS, **opts)
t = T.Tracer(img, os.path.join(OUT, "tmp-yoko"), timeout=60)
P = []
p = AP.Play(t, P)
L = C.layout.load()


def state(tag):
    objpal = hashlib.sha1(bytes(t.mem(0x05000200, 512))).hexdigest()[:8]
    bgpal = hashlib.sha1(bytes(t.mem(0x05000000, 512))).hexdigest()[:8]
    bgtiles = hashlib.sha1(bytes(t.mem(0x06000000, 0x2000))).hexdigest()[:8]
    print("%-16s OBJ palette %s  BG palette %s  BG tiles %s  hold %d  scenes removed %d"
          % (tag, objpal, bgpal, bgtiles, t.read(A_LOCK, 8), t.read(SCENES_GONE, 32)))
    return (objpal, bgpal, bgtiles)


try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, 0, P, "S")
    W.ride_in(p, P, "r")
    W.step_off_and_board(p, 0, P, "b")
    W.elevator_to_castle(p, P, "c")
    t.run(60)
    before = state("in the castle")
    t.shot(os.path.join(OUT, "yoko-before.png"))
    hdr = t.read(L.to_combined("aria", ROOM_LIST) + rm * 4)
    t.write(C.A_ROOM, 32, 0)
    t.write(A_ROOM_REQ[0], 32, hdr)
    t.write(A_ROOM_REQ[1], 32, 0)
    t.write(A_ROOM_REQ[2], 32, 120 | (120 << 16))
    t.write(C.A_MENU + 1, 8, 0)
    t.write(C.A_MENU, 8, 8)
    print("entered:", t.until(600, C.A_ROOM, 32, "==", hdr)[0])
    for _ in range(200):
        p.run(2)
        if t.read(C.A_MENU, 8) == 1:
            break
    t.run(200)
    state("in room %d" % rm)
    t.shot(os.path.join(OUT, "yoko-after.png"))
finally:
    t.close()
