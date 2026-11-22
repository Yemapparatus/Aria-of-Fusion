#!/usr/bin/env python3
"""goal-castle spike (lane GA): Chaos's fight and what follows it (the lead, 2026-11-16: "Game crashes after beating
Chaos"; now the seed's end). HERO=samus (default) or soma, on IMG. Aria's room request into 11-20 (Chaos's first
phase) at x 120, A tapped through his scene (300 frames), then his state written to 3 (his own death sequence, which
takes the hero into 11-22, his second phase: samus_late's samus-chaos-arrival does the same). In the second phase,
every 8 frames every entity with a hit handler and HP above 1 has its HP written to HPTO (default 1) while the hero
fires (FIRE keys, tapped), for FIGHT frames; then STEPS. Every EVERY frames: the game mode, the room, the hero, the
live slots with HP (id, HP, state), and whether the CPU still runs code in ROM (the PC). Screenshots every SHOT frames.
Output: build/goal-castle/chaos-<TAG>/."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import samus_late as SL  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402

E = os.environ.get
C.set_out(os.path.join(TOOLS, "..", "build", "goal-castle"))
hero = 1 if E("HERO", "samus") == "soma" else 0
out = os.path.join(TOOLS, "..", "build", "goal-castle", "chaos-" + E("TAG", "x"))
os.makedirs(out, exist_ok=True)
img = E("IMG") or SL.image("goal-spike", "mars-demo", "", {})
every, shot = int(E("EVERY", "60")), int(E("SHOT", "300"))
HP_WORD = 0x0201327A
t, p = SL.castle(img, out, "c", [], hero)
f = 0


def live():
    return [(e, t.read(SL.P0 + e * SL.SLOT + 0x36, 8), SL.hp(t, SL.P0 + e * SL.SLOT), t.read(SL.P0 + e * SL.SLOT + 0x0A, 8))
            for e in SL.slots(t, lambda a: t.read(a + 0x80, 32) and SL.hp(t, a) > 0)]


def line(tag):
    if E("TRACE") and int(E("TRACE").split("-")[0]) <= f <= int(E("TRACE").split("-")[1]):
        print(f, "sub %d/%d" % (t.read(0x02000064, 8), t.read(0x02000065, 8)), "req %08X %08X %08X" % tuple(
            t.read(a, 32) for a in (0x020003F8, 0x020003FC, 0x02000400)), "slot0 x %08X y %08X" % (
            t.read(SL.P0 + 0x40, 32), t.read(SL.P0 + 0x44, 32)), "cam %d,%d" % (t.read(SL.CAM_X, 16),
            t.read(SL.CAM_Y, 16)), "room", W.a_room(t), "s0 upd %08X st %02X/%02X fl %08X hold %X 42C %08X" % (t.read(SL.P0, 32), t.read(SL.P0 + 0x0A, 8), t.read(SL.P0 + 0x0B, 8), t.read(SL.P0 + 0x10, 32), t.read(0x0200001B, 8), t.read(0x0200042C, 32)), flush=True)
        return
    print(f, tag, "mode", t.read(0x02000064, 8), "gm", t.read(0x0200000C, 8), "room", W.a_room(t), "hold",
          t.read(0x0200001B, 8), "hero", W.a_x(t), SL.room_y(t), "hp", t.read(HP_WORD, 16), "live", live()[:8],
          "boss37E %04X" % t.read(0x0200037E, 16), flush=True)


def step(keys, n, tag, fight=False):
    global f
    for i in range(n):
        if i % 20 == 0:
            t.write(HP_WORD, 16, 300 if hero == 1 else 99)
        if fight and i % 8 == 0:
            for e, eid, hp, st in live():
                if hp > int(E("HPTO", "1")):
                    t.write(SL.P0 + e * SL.SLOT + 0x34, 16, int(E("HPTO", "1")))
        k = keys
        if "~" in keys:
            hold, tap = keys.split("~")
            k = "+".join([x for x in hold.split("+") if x] + ([tap] if i % 8 < 2 else [])) or "none"
        t.keys(k)
        p.run(1)
        f += 1
        if f % every == 0:
            line(tag)
        if f % shot == 0:
            t.shot(os.path.join(out, "f%05d.png" % f))


try:
    aria_room_request(t, 11, 20, 120, 120)
    p.run(40)
    step("~A", 300, "scene")
    step("none", 30, "wait")
    t.write(SL.P0 + 0x1B * SL.SLOT + 0x0B, 8, 0)
    t.write(SL.P0 + 0x1B * SL.SLOT + 0x0A, 8, 3)
    for _ in range(30):
        step("none", 30, "phase2")
        if list(W.a_room(t)) == [11, 22]:
            break
    step("none", 120, "phase2")
    if E("KILL2"):                                      # his second phase's core (slot 0x1C) put where its hit
        c = SL.P0 + 0x1C * SL.SLOT                      # handler sub_080A4C0C puts it at a lethal hit: state 3
        print("core", t.read(c + 0x36, 8), SL.hp(t, c), flush=True)
        t.write(c + 0x34, 16, 0)
        t.write(c + 0x0D, 8, 0x78)
        t.write(c + 0x15, 8, 0)
        t.write(c + 0x0B, 8, 0)
        t.write(c + 0x0A, 8, 3)
    for st in [s for s in E("FIRE", "~B,UP~B,R~B").split(",") if s]:
        step(st, int(E("FIGHT", "300")), "fight " + st, fight=True)
    for st in [s for s in E("STEPS", "~A:1200").split(",") if s]:
        k, n = st.rsplit(":", 1)
        step(k, int(n), k)
    t.keys("none")
    t.shot(os.path.join(out, "end.png"))
finally:
    t.close()
