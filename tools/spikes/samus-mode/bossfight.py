#!/usr/bin/env python3
"""samus-mode spike (2026-11-16, the lead: "Graham still only takes one hit before becoming undamageable", "Legion
corpse spawns hurt Samus but can't be damaged"). Samus on the MARS demo image put in a castle room by Aria's room
request, A pressed through any scene (SCENE frames), then STEPS of keys ("KEYS:n,..."; a key set with "~" pressed for 2
frames of every 8, e.g. "LEFT~B:120"). Every EVERY frames: Aria's hold and game state, her room and place, and every
entity slot 0x1B-0x7F that has HP or a hit handler: slot, id (+0x36), HP (+0x34), +0x72, +0x73, +0x0A state, place
(world), update and handler addresses (vanilla Aria). Her hit counters: weapons.c's enemy hits (WPN+0x90/+0x94).
    ROOM=09-04 AT=x,y SCENE=600 STEPS=... EVERY=10 SHOTS=f,... SLOTS=0x1B-0x7F ONLY=0x1E,... ALL=1 (slots with no HP
    and no handler too) SKIP=a0809E888,... (update addresses left out) POKEAT=frame:0xADDR:bits:value,... (writes)
    WPN=1 (her MARS damages and the last hit's attack and defence) STOREWATCH=0xLO:0xHI (the tracer's store watch on
    that range for the whole run, to watch.txt)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402,F401
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

E = os.environ.get
room = E("ROOM", "09-04")
sec, rm = int(room[:2]), int(room[3:])
at = [int(v) for v in E("AT", "40,120").split(",")]
every = int(E("EVERY", "10"))
shots = [int(v) for v in E("SHOTS", "").split(",") if v]
lo, hi = [int(v, 0) for v in E("SLOTS", "0x1B-0x7F").split("-")]
only = [int(v, 0) for v in E("ONLY", "").split(",") if v]
img = E("IMG") or os.path.join(TOOLS, "..", "build", "demo-mars", "combined.gba")
out = os.path.join(TOOLS, "..", "build", "samus-mode", "boss-%s%s" % (room, E("TAG", "")))
os.makedirs(out, exist_ok=True)
L = layout.load()
ENT = lambda s: 0x020004E4 + 0x84 * s  # noqa: E731
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
P = []
p = AP.Play(t, P)


def va(a):
    if 0x08000000 <= a < 0x0A000000:
        g, v = L.from_combined(a & ~1)
        return "%s%08X" % ((g or "x")[0], v)
    return "%08X" % a


def ents():
    cx, cy = t.read(0x0200A09A, 16), t.read(0x0200A09E, 16)
    res = []
    for s in only or range(lo, hi + 1):
        e = ENT(s)
        upd = t.read(e, 32)
        if not upd:
            continue
        hp, hnd = AP.AC.sx(t.read(e + 0x34, 16)), t.read(e + 0x80, 32)
        if hp <= 0 and not hnd and not E("ALL"):
            continue
        if va(upd) in E("SKIP", "").split(","):
            continue
        x = AP.AC.sx(t.read(e + 0x42, 16)) + cx
        yy = AP.AC.sx(t.read(e + 0x46, 16)) + cy
        res.append("%02X:id%02X hp%d f72=%X f2D=%X def%d hb%02X st%X @%d,%d u%s h%s" % (
            s, t.read(e + 0x36, 8), hp, t.read(e + 0x72, 8), t.read(e + 0x2D, 8), t.read(e + 0x3D, 8),
            t.read(e + 0x73, 8), t.read(e + 0x0A, 8), x, yy, va(upd), va(hnd)))
    return res


def line(f):
    if E("READ"):                                      # READ=0xADDR:bits,...: printed with every line
        print(f, "read", " ".join("%s=%X" % (a, t.read(int(a, 0), int(b))) for a, b in
                                  (w.split(":") for w in E("READ").split(","))), flush=True)
    if E("WPN"):                                       # her MARS damages: beam, charged, missile; last attack
        print(f, "mars beam %d charged %d missile %d last attack %d def %d" % (
            t.read(0x0203DD39, 8), t.read(0x0203DD3A, 8), t.read(0x0203DD3B, 8), t.read(0x0203DD3C, 16),
            t.read(0x0203DD3E, 8)), flush=True)
    print(f, "hold", t.read(0x0200001B, 8), "state", t.read(0x02000064, 8), "room", W.a_room(t), "at", W.a_x(t),
          AP.AC.sx(t.read(W.A_P0 + 0x46, 16)) + t.read(0x0200A09E, 16), "|", " ; ".join(ents()), flush=True)


try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    if E("HERO") == "soma":                            # HERO=soma: Aria's own hero, the yardstick
        H.new_game(p, 1, P, "New")
    else:
        H.new_game(p, 0, P, "New")
        W.ride_in(p, P, "r")
        W.step_off_and_board(p, 0, P, "b")
        W.elevator_to_castle(p, P, "c")
    p.run(100)
    aria_room_request(t, sec, rm, at[0], at[1])
    p.run(40)
    f = 0
    if E("STOREWATCH"):                                # STOREWATCH=0xLO:0xHI: the code storing there, to watch.txt
        lo_, hi_ = E("STOREWATCH").split(":")
        t.cmd("watch %s %s %s" % (lo_, hi_, os.path.join(out, "watch.txt")))
    for i in range(int(E("SCENE", "0"))):
        t.keys("A" if i % 8 < 2 else "none")
        p.run(1)
        f += 1
        if f % (every * 3) == 0:
            line(f)
    for step in [s for s in E("STEPS", "").split(",") if s]:
        k, n = step.rsplit(":", 1)
        for i in range(int(n)):
            if "~" in k:
                hold, tap = k.split("~")
                ks = [x for x in hold.split("+") if x] + ([tap] if i % 8 < 2 else [])
                t.keys("+".join(ks) or "none")
            else:
                t.keys(k)
            p.run(1)
            f += 1
            if E("WATCHAT"):                           # WATCHAT=on:off:0xLO:0xHI: the store watch for frames on-off
                on_, off_, lo_, hi_ = E("WATCHAT").split(":")
                if f == int(on_):
                    t.cmd("watch %s %s %s" % (lo_, hi_, os.path.join(out, "watch.txt")))
                elif f == int(off_):
                    t.cmd("watch off")
            for w in [w for w in E("POKEAT", "").split(",") if w]:   # POKEAT=frame:0xADDR:bits:value,...
                fr, a, b, v = w.split(":")
                if int(fr) == f:
                    t.write(int(a, 0), int(b), int(v, 0))
            if f % every == 0:
                line(f)
            if f in shots:
                t.shot(os.path.join(out, "f%04d.png" % f))
    t.keys("none")
    if E("STOREWATCH"):
        t.cmd("watch off")
finally:
    t.close()
