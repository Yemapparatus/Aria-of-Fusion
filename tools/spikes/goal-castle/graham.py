#!/usr/bin/env python3
"""goal-castle spike (round R2, lane GA; docs/design/m14-goal-castle.md): what Aria does when Graham is beaten, with
and without the true ending's three souls equipped. Soma (HERO=soma, the default) or Samus (HERO=samus) on the MARS
demo image, put in 09-04 by Aria's room request, A tapped through his scene (SCENE frames), his HP written to 1 and
the hero's fire tapped (B) until he is beaten, then FRAMES frames with A tapped every 8. Every EVERY frames: the game
mode, Aria's hold, the room, the hero's place, Graham's slots (enemy 0x6F) and their state, the scene entities
(special object 0x20) and the event and boss flag words that changed since the last line. Screenshots every SHOT
frames into build/goal-castle/graham-<tag>/.

    HERO=soma|samus SOULS=1 (Flame Demon, Giant Bat, Succubus written into the equipped bytes) SOULS=0x2C,2,7 (any)
    IMG=path (default: the samus_late check image of the MARS demo) TAG=name POKE=0xADDR:bits:value,... (before the fight)
"""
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
hero = 1 if E("HERO", "soma") == "soma" else 0
tag = E("TAG", "") or ("soma" if hero else "samus") + ("-souls" if E("SOULS") else "")
out = os.path.join(TOOLS, "..", "build", "goal-castle", "graham-" + tag)
os.makedirs(out, exist_ok=True)
C.set_out(os.path.join(TOOLS, "..", "build", "goal-castle"))
img = E("IMG") or SL.image("goal-spike", "mars-demo", "", {})
every, shot_every = int(E("EVERY", "30")), int(E("SHOT", "240"))
P = []
t, p = SL.castle(img, out, "g", P, hero)
EQ = 0x02013269                                         # gEwramData+0x1325C +0xD/+0xE/+0xF: red, blue, yellow
last = {}


def words():
    w = {}
    for a in range(0x0200033C, 0x0200035C, 4):
        w["ev%03X" % (a & 0xFFF)] = t.read(a, 32)
    w["boss37E"] = t.read(0x0200037E, 16)
    w["w378"] = t.read(0x02000378, 32)
    return w


def line(f):
    global last
    w = words()
    ch = " ".join("%s=%08X" % (k, v) for k, v in w.items() if last.get(k) != v)
    last = w
    L = C.layout.load()
    va = lambda a: "%08X" % (L.from_combined(a & ~1)[1] if 0x08000000 <= a < 0x0A000000 else a)  # noqa: E731
    g = [(e, t.read(SL.P0 + e * SL.SLOT + 0x0A, 8), SL.hp(t, SL.P0 + e * SL.SLOT),
          "h" + va(t.read(SL.P0 + e * SL.SLOT + 0x80, 32)) if E("HANDLERS") else "",
          "@%d,%d" % (AP.AC.sx(t.read(SL.P0 + e * SL.SLOT + 0x42, 16)), AP.AC.sx(t.read(SL.P0 + e * SL.SLOT + 0x46, 16)))
          if E("HANDLERS") else "")
         for e in SL.slots(t, lambda a: t.read(a + 0x36, 8) == SL.GRAHAM)]
    sc = SL.slots(t, lambda a: (t.read(a, 32) & ~1) == C.layout.load().to_combined("aria", 0x0805B510))
    print(f, "mode", t.read(0x02000064, 8), "hold", t.read(0x0200001B, 8), "room", W.a_room(t), "at", W.a_x(t),
          SL.room_y(t), "graham", g, "scenes", ["%02X" % s for s in sc], ch, flush=True)


try:
    for w in [w for w in E("POKE", "").split(",") if w]:
        a, b, v = w.split(":")
        t.write(int(a, 0), int(b), int(v, 0))
    aria_room_request(t, 9, 4, 40, 120)
    p.run(40)
    if E("SOULS"):
        s = [0x2C, 2, 7] if E("SOULS") == "1" else [int(v, 0) for v in E("SOULS").split(",")]
        for i, v in enumerate(s):
            t.write(EQ + i, 8, v)
    t.keys("RIGHT")
    p.run(60)
    f = 0
    for i in range(int(E("SCENE", "700"))):
        t.keys("A" if i % 8 < 2 else "none")
        p.run(1)
        f += 1
        if f % every == 0:
            line(f)
    him = SL.slots(t, lambda a: t.read(a + 0x36, 8) == SL.GRAHAM and t.read(a + 0x80, 32))
    print("graham slots", him, flush=True)
    fire = int(E("FIRE", "100000"))
    target = form1 = False
    form2_at = 0
    for i in range(int(E("FRAMES", "2400"))):
        t.write(0x0201327A, 16, 300 if hero == 1 else 99)    # the hero's HP word kept up
        if i < fire and i % 8 == 0:
            # a live target: a Graham slot with a hit handler and HP above 0 (the first form's dying state 5 and
            # the second form's parts at 0 HP are not); its HP is written down to 1, and the hero fires only then
            live = [e for e in SL.slots(t, lambda a: t.read(a + 0x36, 8) == SL.GRAHAM and t.read(a + 0x80, 32))
                    if SL.hp(t, SL.P0 + e * SL.SLOT) > 0 and t.read(SL.P0 + e * SL.SLOT + 0x0A, 8) != 5]
            for e in live:
                if SL.hp(t, SL.P0 + e * SL.SLOT) > 1:
                    t.write(SL.P0 + e * SL.SLOT + 0x34, 16, int(E("HPTO", "1")))
            target = bool(live)
            if E("FORM2KILL"):                         # the second form's body (hit handler sub_080D5E6C) put in its
                for e in live:                         # handler's lethal branch, state 0xF0, once it fights (state 2)
                    a = SL.P0 + e * SL.SLOT
                    if (t.read(a + 0x80, 32) & ~1) == C.layout.load().to_combined("aria", 0x080D5E6C) and \
                            t.read(a + 0x0A, 8) == 2:
                        t.write(a + 0x34, 16, 0)
                        t.write(a + 0x0A, 8, 0xF0)
                        t.write(a + 0x0B, 8, 0)
                        t.write(a + 0x0C, 8, 0)
                        print("form 2 put in state 0xF0 at", f, flush=True)
                    if (t.read(a + 0x80, 32) & ~1) == C.layout.load().to_combined("aria", 0x080D5E44) and \
                            f > form2_at + 200 and form2_at:   # its core (sub_080D5E44): state 0xE0, +0x3E bit 1
                        t.write(a + 0x34, 16, 0)
                        t.write(a + 0x0A, 8, 0xE0)
                        t.write(a + 0x0B, 8, 0)
                        t.write(a + 0x0C, 8, 0)
                        t.write(a + 0x3E, 8, t.read(a + 0x3E, 8) | 2)
                        print("form 2's core put in state 0xE0 at", f, flush=True)
                    if (t.read(a + 0x80, 32) & ~1) == C.layout.load().to_combined("aria", 0x080D5E6C) and not form2_at:
                        form2_at = f
            form1 = bool(live) and all(t.read(SL.P0 + e * SL.SLOT + 0x80, 32) & ~1 ==
                                       C.layout.load().to_combined("aria", 0x080D4C98) for e in live)
        aims = ["B"] if form1 else E("AIM", "B").split(",")   # AIM=B,UP+B,R+B: the second form's fire keys, in turn
        k = aims[(i // 64) % len(aims)] if target else "A"
        tapn = int(E("TAPEVERY", "8")) if k == "A" and f >= int(E("SLOWFROM", "0")) else 8
        t.keys(k if i % tapn < 2 else "none")
        p.run(1)
        f += 1
        if f % every == 0:
            line(f)
        if f % shot_every == 0:
            t.shot(os.path.join(out, "f%05d.png" % f))
    t.keys("none")
    if E("WORLD"):                                      # WORLD=1: the world byte of file 1's live and committed block
        import savelayout
        S, chip = savelayout.load(one_pool=True), t.sram()
        print("world live %02X committed %02X" % tuple(chip[S.shared_row(0, lv) + 0x2A0] for lv in (True, False)),
              "blocks", [S.unpack_shared(chip[S.shared_row(0, lv):S.shared_row(0, lv) + S.sb_used]) is not None
                         for lv in (True, False)], flush=True)
finally:
    t.close()
