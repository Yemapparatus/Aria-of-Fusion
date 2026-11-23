#!/usr/bin/env python3
"""goal-castle spike (lane GA): Julius's fight (05-06) and the way on to the Chaotic Realm, for either hero. HERO=samus
(default) or soma, on IMG (default: the samus_late check image). Aria's room request into 05-06 at x 60; A tapped for
SCENE frames (his talk); then FIGHT frames with the hero's fire tapped (B; Soma is stood beside him) while every
EVERY frames the hero's HP, Julius's HP and state, the boss flags and the room are printed; at HPAT his HP is written
to HPTO. Then STEPS (keys:frames,...) e.g. walking left into 05-14 and UP at the portal. Screenshots every SHOT frames.
Output: build/goal-castle/julius-<TAG>/."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import samus_late as SL  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402

E = os.environ.get
C.set_out(os.path.join(TOOLS, "..", "build", "goal-castle"))
hero = 1 if E("HERO", "samus") == "soma" else 0
out = os.path.join(TOOLS, "..", "build", "goal-castle", "julius-" + E("TAG", "x"))
os.makedirs(out, exist_ok=True)
img = E("IMG") or SL.image("goal-spike", "mars-demo", "", {})
every, shot = int(E("EVERY", "30")), int(E("SHOT", "300"))
HP_WORD = 0x0201327A
t, p = SL.castle(img, out, "j", [], hero)
f = 0


def jul():
    s = SL.slots(t, lambda a: t.read(a + 0x36, 8) == SL.JULIUS)
    return s[0] if s else None


def line(tag):
    j = jul()
    ja = SL.P0 + j * SL.SLOT if j is not None else None
    print(f, tag, "room", W.a_room(t), "hold", t.read(0x0200001B, 8), "hero", W.a_x(t), SL.room_y(t),
          "hp", t.read(HP_WORD, 16), "julius", (j, SL.hp(t, ja), t.read(ja + 0x0A, 8)) if ja else None,
          "boss37E %04X ev340 %08X ev344 %08X" % (t.read(0x0200037E, 16), t.read(0x02000340, 32),
                                                   t.read(0x02000344, 32)), flush=True)


def step(keys, n, tag, keep_hp=False, fire_beside=False):
    global f
    for i in range(n):
        if keep_hp and i % 20 == 0:
            t.write(HP_WORD, 16, 300 if hero == 1 else 99)
        if f == int(E("HPAT", "-1")) and jul() is not None:
            t.write(SL.P0 + jul() * SL.SLOT + 0x34, 16, int(E("HPTO", "1")))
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
    for w in [w for w in E("POKE", "").split(",") if w]:   # POKE=0xADDR:bits:orvalue,... OR-ed in before the room
        a, b, v = w.split(":")
        t.write(int(a, 0), int(b), t.read(int(a, 0), int(b)) | int(v, 0))
    room = E("ROOM", "05-06")
    aria_room_request(t, int(room[:2]), int(room[3:]), int(E("X", "60")), int(E("Y", "120")))
    p.run(40)
    step(E("WALK", "none"), int(E("WALKN", "0")), "walk", keep_hp=True)
    step("~A", int(E("SCENE", "640")), "scene", keep_hp=True)
    step(E("FIRE", "~B"), int(E("FIGHT", "600")), "fight", keep_hp=bool(E("KEEPHP")))
    for st in [s for s in E("STEPS", "").split(",") if s]:
        k, n = st.rsplit(":", 1)
        step(k, int(n), k, keep_hp=True)
    t.keys("none")
    t.shot(os.path.join(out, "end.png"))
finally:
    t.close()
