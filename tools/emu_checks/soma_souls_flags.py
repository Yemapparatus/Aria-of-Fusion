"""Lane O2 of round 4 (docs/design/m8-soma-souls.md 8): the yellow souls that set a flag, on the station. Iron Golem
and Zombie Officer (the second canister's yellow souls); src/soma/souls.c "Lane O2" and its two hooks in soma.c.

soma-souls-flags     vanilla base; the soma-life image (hero units, the test unit hero-probe). Three tracer sessions,
  one per yellow soul equipped (none; Iron Golem; Zombie Officer). Each: New with SOMA, the soul owned and equipped in
  Aria's player block, his record written from it, a hand-over to s1-save-room and the walk to Sector 1 room 21 (as
  soma-life). The unit must read the soul from his record.
  G  The room's sprite put on him while he stands, every frame for 70 frames: the frame of each touch that cost HP.
     Aria (measured, tools/spikes/soma-souls/o2_hits.py, the zombie of the castle's 00-00 kept on him): the second
     touch 50 frames after the first with no soul, 30 with Iron Golem; with Iron Golem no flinch (state 0 all along),
     without it 27 frames of flinch. Here: his knock counter (soma.c S.knock) and the frames between touches must be
     those: none and Zombie Officer flinch (and, here, 60: m8-soma-souls.md 8), Iron Golem 0 and 30.
  A  The sprite parked away until no invincibility is left, a jump (A held 6 frames), then the sprite on him until it
     touches him in the air; A let go. With no soul and with Iron Golem, A is pressed again on the 7th frame after the
     touch. Aria (o2_hits.py): with no soul the air knockback (state 13) runs on; with Iron Golem there is none (state
     0: he goes on rising and falling); with Zombie Officer A on that frame ends the knockback: vertical speed 0.227,
     0.344, 0.477, 0.625, 0.789 px a frame on that frame and the next four, and the jump's sound (0xB9). Here: none's
     knock is the air knockback (0xFE) on every frame to the 12th; Iron Golem's never set, his vertical speed not set
     to the knockback's -2.0; Zombie Officer's 0 from the 7th frame, his vertical speed Aria's five figures (1/1024 px:
     232, 352, 488, 640, 808), and a song asked of sound.c on that frame (185, or refused while the touch's sound plays).
soma-souls-flags-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_FLAGS_MUTATE), each must make the check fail:
  ig   SOULS_MUT_IG_NONE: Iron Golem does nothing (G and A of the Iron Golem session fail).
  zo   SOULS_MUT_ZO_NONE: Zombie Officer does nothing (A of the Zombie Officer session fails).
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, SOMA, SOMA_KNOCK, SOMA_HP, LIFE, ENEMY, F_X, F_Y, INVINC, SAVE_ROOM, TO_ROOM21, ROOM21
from . import frontend_common as F

YELLOW_INV = 0x112                # player block: yellowSoulInventory, a nibble per soul
WTR = 0x03006390                  # soma.c struct Water: +0 the yellow soul equipped (combat.c sc_resolve)
O2 = 0x030065C0                   # souls.c struct O2: +0 Iron Golem's kept hits, +1 Zombie Officer's recoveries
S_VY, S_GROUNDED = SOMA + 0x10, SOMA + 2
SND_LAST = 0x030062C0 + 0xA6      # sound.c SND_LAST: the last Aria song id started
SND_STARTED, SND_LOST = 0x030062C0 + 0xA0, 0x030062C0 + 0xA3    # sound.c: songs started (u16), refused by the group
KNOCK_AIR, KNOCK_START = 0xFE, 0xFF
KNOCK_VY = -(0x20000 >> 6)        # soma.c KNOCK_VY
ZO_VY = (232, 352, 488, 640, 808)  # Aria's 0.227, 0.344, 0.477, 0.625, 0.789 (o2_hits.py), in 1/1024 px
SOULS = (("none", None), ("Iron Golem", 3), ("Zombie Officer", 2))
PRESS = 6                         # A on the 7th frame after the air touch (o2_hits.py --press 6)
MUT_DEFINES = {"ig": "SOULS_MUT_IG_NONE", "zo": "SOULS_MUT_ZO_NONE"}


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def park(t, frames):
    for _ in range(frames):
        t.write(ENEMY + 4, 16, t.read(F_X, 16) + 80 * 4)
        t.write(ENEMY + 2, 16, t.read(F_Y, 16))
        t.write(INVINC, 8, 40)
        t.run(1)


def session(img, out, want, tag, soul):
    p = Play(img, out, "tmp-%s" % tag.replace(" ", "-").lower())
    t = p.t
    r = {"soul": soul}
    try:
        p.new()
        p.wait_aria()
        if soul is not None:
            inv = V.ARIA_PLAYER + YELLOW_INV + soul // 2
            t.write(inv, 8, t.read(inv, 8) | (1 << (4 * (soul & 1))))
            t.write(V.ARIA_PLAYER + 0x0F, 8, soul + 1)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 20) is not None, "%s: the probe could not write his record", tag)
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "%s: no lit Fusion frame", tag)
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "%s: not in room 21 (room %d)", tag, t.read(F.F_ROOM, 8))
        r["unit_yellow"] = t.read(WTR, 8)
        want(r["unit_yellow"] == (soul + 1 if soul is not None else 0), "%s: the unit read yellow byte %d", tag,
             r["unit_yellow"])
        t.write(ENEMY + 0x14, 16, 2000)
        park(t, 30)
        t.write(INVINC, 8, 0)
        # G: the sprite on him while he stands
        hits0, hp0 = t.read(LIFE + 6, 8), t.read(SOMA_HP, 16)
        g = []
        for f in range(70):
            p.enemy_onto_hero()
            t.run(1)
            g.append({"f": f, "hits": t.read(LIFE + 6, 8) - hits0, "knock": t.read(SOMA_KNOCK, 8),
                      "inv": t.read(INVINC, 8), "hp": t.read(SOMA_HP, 16)})
        touch = [x["f"] for i, x in enumerate(g) if x["hits"] > (g[i - 1]["hits"] if i else 0)]
        r["g_touch"] = touch
        r["g_gap"] = touch[1] - touch[0] if len(touch) > 1 else None
        r["g_knock"] = [x["knock"] for x in g[touch[0]:touch[0] + 30]] if touch else []
        r["g_hp_lost"] = hp0 - g[-1]["hp"]
        r["ig_kept"] = t.read(O2, 8)
        t.write(ENEMY + 4, 16, t.read(F_X, 16) + 80 * 4)
        # A: a jump, the sprite on him in the air
        park(t, 70)
        t.write(INVINC, 8, 0)
        t.keys("A")
        t.run(6)
        hits0 = t.read(LIFE + 6, 8)
        hit = None
        for f in range(30):
            p.enemy_onto_hero()
            t.run(1)
            if t.read(LIFE + 6, 8) != hits0:
                hit = f
                break
        r["a_hit_after"] = hit
        want(hit is not None, "%s: the sprite did not touch him in the air", tag)
        r["a_grounded_at_hit"] = t.read(S_GROUNDED, 8)
        want(r["a_grounded_at_hit"] == 0, "%s: he was on the ground at the air touch", tag)
        t.keys("none")
        a = []
        for f in range(14):
            t.write(ENEMY + 4, 16, t.read(F_X, 16) + 80 * 4)
            t.keys("A" if f == PRESS else "none")
            t.run(1)
            a.append({"f": f, "knock": t.read(SOMA_KNOCK, 8), "vy": s32(t.read(S_VY, 32)),
                      "snd": t.read(SND_LAST, 16), "grounded": t.read(S_GROUNDED, 8),
                      "snd_n": t.read(SND_STARTED, 16) + t.read(SND_LOST, 8)})
        t.keys("none")
        r["a"] = a
        r["zo_ups"] = t.read(O2 + 1, 8)
        t.shot(os.path.join(out, "A-%s.png" % tag.replace(" ", "-").lower()))
    finally:
        t.close()
    return r


def soma_souls_flags(check="soma-souls-flags", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_FLAGS_MUTATE", "")
    name = "soma-souls-flags" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={MUT_DEFINES[mut]: 1} if mut else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    for tag, soul in SOULS:
        res[tag] = session(img, out, want, tag, soul)
    for tag, soul in SOULS:
        r = res[tag]
        ig = tag == "Iron Golem"
        want(len(r["g_touch"]) >= 2, "%s: G: the sprite touched him %d times in 70 frames", tag, len(r["g_touch"]))
        # Aria: 30 with Iron Golem, 50 without. Without the soul the station lets the next touch through after 60
        # (m8-soma-souls.md 8: Fusion holds its timer while her pose is SPOSE_GETTING_HURT; lane E's), so only Iron
        # Golem's figure is compared with Aria's, the others must be longer.
        want(r["g_gap"] == 30 if ig else (r["g_gap"] or 0) > 30,
             "%s: G: the second touch came %s frames after the first (Aria: %s)", tag, r["g_gap"],
             30 if ig else 50)
        if ig:
            want(not any(r["g_knock"]), "%s: G: the touch flinched him (knock %r)", tag, r["g_knock"][:8])
            want(r["ig_kept"] >= 2, "%s: Iron Golem kept %d hits", tag, r["ig_kept"])
        else:
            want(r["g_knock"] and r["g_knock"][0] > 0, "%s: G: no flinch at the touch (knock %r)", tag,
                 r["g_knock"][:8])
            want(r["ig_kept"] == 0, "%s: Iron Golem kept %d hits with another soul", tag, r["ig_kept"])
        want(r["g_hp_lost"] > 0, "%s: G: the touches cost no HP", tag)
        a = r["a"]
        if tag == "none":
            want(all(x["knock"] == KNOCK_AIR for x in a[1:12] if not x["grounded"]),
                 "%s: A: the air knockback did not run on through A (%r)", tag, [x["knock"] for x in a[:12]])
            want(a[0]["knock"] in (KNOCK_START, KNOCK_AIR), "%s: A: no air knockback at the touch (%r)", tag,
                 a[0]["knock"])
        elif ig:
            want(not any(x["knock"] for x in a), "%s: A: a knockback in the air (%r)", tag, [x["knock"] for x in a])
            want(all(x["vy"] != KNOCK_VY + 232 for x in a[:2]), "%s: A: his vertical speed was the knockback's", tag)
        else:
            want(all(x["knock"] == KNOCK_AIR for x in a[1:PRESS]), "%s: A: no air knockback before A (%r)", tag,
                 [x["knock"] for x in a[:PRESS]])
            want(all(x["knock"] == 0 for x in a[PRESS:]), "%s: A: A on frame %d did not end the knockback (%r)", tag,
                 PRESS, [x["knock"] for x in a])
            got = tuple(x["vy"] for x in a[PRESS:PRESS + 5])
            want(got == ZO_VY, "%s: A: vertical speed %r from the press, not Aria's %r", tag, got, ZO_VY)
            # the jump's song asked for on that frame: started, or refused by Fusion's InitTrack rule while the
            # touch's own sound (179, the same group) still plays, as for any jump made that soon after a hit
            want(a[PRESS]["snd"] == 185 or a[PRESS]["snd_n"] == a[PRESS - 1]["snd_n"] + 1,
                 "%s: A: no sound asked for at the press (last %d)", tag, a[PRESS]["snd"])
            want(r["zo_ups"] == 1, "%s: Zombie Officer counted %d recoveries", tag, r["zo_ups"])
        if tag != "Zombie Officer":
            want(r["zo_ups"] == 0, "%s: Zombie Officer recovered %d times with another soul", tag, r["zo_ups"])
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-souls-flags": soma_souls_flags,
          "soma-souls-flags-mars-demo": lambda: soma_souls_flags("soma-souls-flags-mars-demo", "mars-demo")}
