"""The lead's decisions of 2026-11-19 after the fourth notes (docs/design/m8-soma-mode.md 59): the advanced red souls
hurt Super Missile Gerons, Mandragora hurts as a power bomb, Zazabi grabs Soma and only Buer frees him.

soma-fixes-1119d  The playtest image (as soma-fixes-1118 builds it). One tracer session on a blank chip: New as SOMA,
  Mina's question, Yes, the station (soma_walker.to_station).
  mandragora  Main Deck room 8: a Hornoad (weak to power bombs) spawned at his chest, held there, health 400; his red
              soul poked to Aria's 38 (Mandragora), MP 200, UP+B: it loses exactly 50 once (Fusion's power bomb, mf
              ProjectilePowerBombDealDamage), not its red-soul worth.
  super       The same room: a Super Missile Geron (sprite 0x78; weak to super missiles, not missiles) spawned 80 px in
              front of him and held, health 90; the Winged Skeleton's spear thrown (UP+B) and, from the frame after
              the throw, while it flies, his red soul poked to Balore (Aria's 50, one of the lead's 17): the spear's hit takes from the Geron. None of the 17
              is thrown on the station yet, so the spear carries the rule here: combat.c's red_weak is the one path
              every red soul's hit takes.
  zazabi      Sector 2 room 18 as soma-boss-zazabi walks there: he waits below Zazabi (HP kept up) until it grabs him
              (struct Zaz +0, Fusion's pose 0x3C); held 150 frames: his HP fell (life.c's drain rule, m8-soma-mode.md
              58, charges Zazabi's eating) and Samus's energy did not (put back each frame: at most 1 low on the frame
              read); Buer given, R: spat out within 60 frames (Zaz +2) into the air knockback; Buer taken away, HP 7, a
              second grab: his death (Fusion's pose 0x3E) within 120 frames, Zaz +0 clear.

Mutations (SOMA_FIXES_MUTATE, each a define of the unit; each must make the check fail):
  super   SOMA_MUT_NO_SUPER_SOULS: no red soul carries the super-missile weakness: super fails.
  pb      SOMA_MUT_MANDRAGORA_RED: Mandragora's red-soul worth, as before: mandragora fails.
  grab    SOMA_MUT_NO_ZAZABI_GRAB: the grab is dropped, as before: zazabi fails.
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import soma_walker as SW
from . import soma_boss as B
from .soma_quarantine_bay import build_image
from .soma_fixes_1118 import walk_to, SPRITES
from .soma_fixes_1119b import door_to
from .soma_exp import C_spawn, HORNOAD

import sram_trace as T  # noqa: E402

MUT_DEFINES = {"super": "SOMA_MUT_NO_SUPER_SOULS", "pb": "SOMA_MUT_MANDRAGORA_RED",
               "grab": "SOMA_MUT_NO_ZAZABI_GRAB"}
REC = 0x0203E800
PB = REC + 0x10
C_SOUL = 0x03006205                      # combat.c struct Cmb +5: the red soul (Aria's byte)
SOMA_HP, SOMA_MP = 0x03006030, 0x03006032
ZG = 0x03006790                          # soma.c struct Zaz
ENERGY = 0x03001310                      # gEquipment.currentEnergy
GERON_SUPER = 0x78                       # mf PSPRITE_GERON_SUPER_MISSILE_1
BALORE, MANDRAGORA, WINGED = 50, 38, 1


def press(t, k, n):
    t.keys(k)
    t.run(2)
    t.keys("none")
    t.run(n)


def held(t, sid, dx, dy, hp, frames, keys=None, during=None):
    """A sprite spawned dx, dy px from his feet and held there (its touch kept off him); after 10 frames of its own
    init its health is set to hp, then `keys` pressed for 3 frames and `frames` run; returns its health after each.
    `during(f)` runs before each of those frames."""
    x, y = t.read(SW.F_X, 16), t.read(SW.F_Y, 16)
    slot = C_spawn(t, sid, y - dy * 4, x + dx * 4)
    if slot is None:
        return None
    a = SPRITES + slot * 0x38

    def keep():
        t.write(a, 16, t.read(a, 16) | 1)            # (kept in being: its own AI may want another place)
        t.write(a + 4, 16, x + dx * 4)
        t.write(a + 2, 16, y - dy * 4)
        t.write(a + 0x26, 8, 8)
    for f in range(10):
        keep()
        t.write(a + 0x14, 16, hp)
        t.run(1)
    hs = []
    for f in range(frames):
        keep()
        if keys and f == 0:
            t.keys(keys)
        if keys and f == 3:
            t.keys("none")
        if during:
            during(f)
        t.run(1)
        hs.append(t.read(a + 0x14, 16))
    t.write(a, 16, 0)
    t.run(2)
    return hs


def zg(t):
    b = t.mem(ZG, 8)
    return {"on": b[0], "grabs": b[1], "spits": b[2], "drains": b[3], "frames": b[6] | b[7] << 8}


def session(img, out, want):
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P, r = [], {}
    p = AP.Play(t, P)
    try:
        SW.to_station(t, p, P)
        SW.warp(t, 0, door_to(0, 8))
        t.run(30)
        walk_to(t, 8)
        t.keys("RIGHT")
        t.run(1)
        t.keys("none")
        t.run(10)

        # mandragora
        t.write(C_SOUL, 8, MANDRAGORA)
        t.write(SOMA_MP, 16, 200)
        hs = held(t, HORNOAD, 40, 20, 400, 80, keys="UP+B")
        r["mandragora"] = m = {"health": hs and sorted(set(hs), reverse=True)}
        want(hs is not None and hs[-1] == 350 and min(hs) == 350,
             "mandragora: the Hornoad did not lose exactly 50 once: %r", m)
        t.run(160)                                   # (Lane O3: its Power Bomb explosion ends before the next part)

        # super
        t.write(PB + 0x0D, 8, WINGED)
        t.write(C_SOUL, 8, WINGED)
        t.write(SOMA_MP, 16, 200)
        t.run(5)

        def to_balore(f):
            if f == 1:                               # the spear is out (thrown as the Winged Skeleton's)
                t.write(C_SOUL, 8, BALORE)
                for k in range(6):                   # (lane O3, m8-soma-souls.md 40.4: a slot steps as the soul it
                    t.write(0x03006DC4 + k, 8, BALORE)   # was thrown with, combat.c SLOT_SOUL: Balore's too)
        hs = held(t, GERON_SUPER, 80, 20, 90, 60, keys="UP+B", during=to_balore)
        r["super"] = s = {"health": hs and sorted(set(hs), reverse=True)}
        want(hs is not None and hs[-1] < 90, "super: the spear with Balore did not hurt the Super Missile Geron: %r", s)
        t.write(C_SOUL, 8, WINGED)
        t.run(30)

        # zazabi
        B.warp(t, 2, 40)
        t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | 4)
        B.hold(t, "RIGHT", 10)
        B.to_x(t, 330)
        B.hold(t, "RIGHT+A", 20)
        B.hold(t, "RIGHT", 1)
        B.hold(t, "RIGHT+A", 24)
        B.hold(t, "RIGHT", 80)
        z = r["zazabi"] = {}
        for phase in ("buer", "eaten"):
            grabbed = None
            for i in range(3000):
                zs = B.find(t, B.ZAZABI)
                x = t.read(SW.F_X, 16)
                k = "none"
                if zs and abs(zs["x"] - x) > 16:
                    k = "RIGHT" if zs["x"] > x else "LEFT"
                t.keys(k)
                t.write(SOMA_HP, 16, 300)
                t.run(1)
                if zg(t)["on"]:
                    grabbed = i
                    break
            t.keys("none")
            q = z[phase] = {"grabbed_after": grabbed, "pose": t.read(B.F_POSE, 8), "zg": zg(t)}
            if grabbed is None:
                break
            e0, d0 = t.read(ENERGY, 16), zg(t)["drains"]
            t.run(150)
            q["held"] = {"hp": t.read(SOMA_HP, 16), "drains": zg(t)["drains"] - d0, "energy": [e0, t.read(ENERGY, 16)],
                         "pose": t.read(B.F_POSE, 8)}
            t.shot(os.path.join(out, "Z-%s-held.png" % phase))
            if phase == "buer":
                t.write(PB + 0xF8 + 2, 8, t.read(PB + 0xF8 + 2, 8) | 1)     # Buer (blue 4) owned
                t.write(PB + 0x0E, 8, 4)
                t.write(0x030061C5, 8, 4)
                t.write(SOMA_MP, 16, 200)
                press(t, "R", 0)
                freed = None
                for f in range(60):
                    t.run(1)
                    if not zg(t)["on"]:
                        freed = f
                        break
                q["freed_after"] = freed
                q["after"] = {"zg": zg(t), "knock": t.read(0x03006003, 8), "pose": t.read(B.F_POSE, 8)}
                t.run(40)
                t.write(PB + 0x0E, 8, 0)
                t.write(0x030061C5, 8, 0)
                t.write(0x030061C4, 8, 0)
                t.run(60)
            else:
                t.write(SOMA_HP, 16, 7)
                died = None
                for f in range(120):
                    t.run(1)
                    if t.read(B.F_POSE, 8) == 0x3E:
                        died = f
                        break
                q["died_after"] = died
                q["after"] = {"zg": zg(t), "hp": t.read(SOMA_HP, 16)}
                t.shot(os.path.join(out, "Z-eaten-dying.png"))
        bq, eq = z.get("buer", {}), z.get("eaten", {})
        want(bq.get("grabbed_after") is not None and bq.get("pose") == 0x3C, "zazabi: Zazabi did not grab him: %r", z)
        h = bq.get("held", {})
        want(h and h["hp"] < 300 and h["energy"][1] >= h["energy"][0] - 1 and h["pose"] == 0x3C,
             "zazabi: held, the eating is not taken from his HP: %r", h)
        want(bq.get("freed_after") is not None and bq["after"]["zg"]["spits"] >= 1, "zazabi: Buer did not free him: %r",
             bq)
        want(eq.get("grabbed_after") is not None and eq.get("died_after") is not None and not eq["after"]["zg"]["on"],
             "zazabi: eaten without Buer he did not die: %r", eq)
    finally:
        t.close()
    return r


def soma_fixes_1119d(check="soma-fixes-1119d", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_FIXES_MUTATE", "")
    img, info = build_image(check, mut, MUT_DEFINES, base)
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["F"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-fixes-1119d": soma_fixes_1119d}
