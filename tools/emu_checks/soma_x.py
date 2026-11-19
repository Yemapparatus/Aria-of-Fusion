"""X parasites with Soma as the hero (docs/design/m8-soma-x.md; lane X of round 3, the lead's playtest notes of
2026-11-18: "Enemies don't seem to drop green X, they should sometimes"; "The red X that came out of the eye door Gadora
was grey").

soma-x-kind        vanilla base. Image: front end with the hero question, the hero units and the test unit hero-probe
                   (as soma-exp). Two tracer sessions, each under a minute, blank chip; both hand over to Sector 1's
                   west tube room (room 49) and take a step right.
  K  New with SOMA (his record from Aria's own player block). For each case, 12 times: a Hornoad is put beside him
     (Fusion's own AI sets it up), killed (health 0, the dying pose ProjectileDealDamage leaves; Fusion's own death
     and X code then run) and the X it turns into is read (its samusCollision: 0x0F yellow, 0x10 green, 0x11 red),
     then taken away. Each Hornoad has a place of its own and a few frames pass between kills, so the 1-in-1024
     roll differs (mf SpriteUpdateRandomNumber adds the sprite's x + y to the frame counters). His HP and MP are
     poked just before each kill, and Samus's kit with them, set against him (her figures alone would choose the
     other way):
       full      HP his maximum, MP 0; her kit: energy full, no missiles (the Soma mode's own new game). Every X not
                 red is green: Fusion's yellow band turns green when energy is full and missiles are not (mf
                 SpriteUtilCheckEnergyFullAndMissilesNotFull), and its green band stays green.
       mp-full   HP half, MP his maximum; her kit: energy full, missiles 0 of 10 with the launcher. Every X not red is
                 yellow (the green band turns yellow when missiles are full and energy is not).
       both-low  HP half, MP 0; her kit as in full. The yellow band stays yellow: at least one yellow (the control
                 that shows the yellow band is in the samples of full).
       shares    HP his maximum - 2, MP 0: less than one of her energy units (3 HP, the refill rule's share) is
                 missing, so his HP reads as full: every X not red is green.
       shares-3  HP his maximum - 3, MP 0: one unit missing, not full: at least one yellow.
     After every kill Samus's gEquipment is byte for byte as poked (the choice reads his figures, it never keeps
     them in hers). Before the cases, one Hornoad at his chest (health 1) is killed by his own swing (Fusion's
     ProjectileDealDamage, as soma-exp) with the full case's figures: its X is green (or red). Lane X's IWRAM reserve
     (0x03006800-0x0300683F) is all zero at the arrival; its unused tail (0x03006828-0x0300683F) holds a pattern
     written then to the end (a canary); the hook's count of kinds chosen on his figures is at least the X made.
  S  The yardstick, the same image with SAMUS chosen at New, Fusion's own rule on her own figures:
       full      energy full, missiles 0 of 10 with the launcher: every X not red is green (as K full);
       mp-full   energy half, missiles 10 of 10: every X not red is yellow (as K mp-full);
       both-low  energy half, missiles 0 of 10: at least one yellow (as K both-low);
       none      energy full, no missiles (her kit in the Soma mode): every X not red is yellow. Before lane X this
                 was what Soma got whatever his MP: the lead's "don't seem to drop green X".
soma-x-kind-mars   The same on the bare MARS base (the playtest image's; skipped without the MARS patch). MARS raises
                   the Hornoad's red share to 12 in 1024 and adds a guaranteed red X for a Samus with full energy and
                   missiles, power bombs owned and none left; the Soma rule gives him no power bombs.

Mutations (SOMA_X_MUTATE, each a build define), each must make its check fail:
  hers      soma-x-kind: the X's kind is chosen on Samus's figures as before (SOMA_MUT_X_KIND_HERS): K full gives
            yellow.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .samus_freeze import spawn
from .soma_life import Play, SPRITES, SPR, F_X, F_Y, G_EQ

MUT_DEFINES = {"hers": "SOMA_MUT_X_KIND_HERS"}
TUBE_ROOM = 0x0001                # fusion:s1-west-tube, Sector 1 room 49 (as soma-exp)
HORNOAD = 0x12                    # mf PSPRITE_HORNOAD
X_ID = 0x38                       # mf PSPRITE_X_PARASITE
YELLOW, GREEN, RED = 0x0F, 0x10, 0x11       # mf SSC_YELLOW_X_PARASITE_SPAWN_ON_ROOM_LOAD, SSC_GREEN_, SSC_RED_
NAMES = {YELLOW: "yellow", GREEN: "green", RED: "red"}
SOMA_ON, SOMA_HP, SOMA_MP = 0x03006000, 0x03006030, 0x03006032
SH = 0x03006120                   # hero.c SomaHero: +8 max HP, +0xA max MP
STATS = 0x082E4D4C                # Fusion's sPrimarySpriteStats (vanilla address; the same in the MARS bases)
XL = 0x03006800                   # xpar.c struct XLane (lane X's reserve 0x03006800-0x0300683F)
CANARY, CANARY_N = 0x03006828, 0x18
N = 12                            # kills a case
MISSILE_BITS = 0x0F               # mf MBF_ANY_MISSILE (MARS reads bit 0 alone)


def her_kit(t, energy, max_energy, missiles, max_missiles, launcher):
    t.write(G_EQ, 16, energy)
    t.write(G_EQ + 2, 16, max_energy)
    t.write(G_EQ + 4, 16, missiles)
    t.write(G_EQ + 6, 16, max_missiles)
    w = t.read(G_EQ + 0x0B, 8) & ~MISSILE_BITS & 0xFF
    t.write(G_EQ + 0x0B, 8, w | (1 if launcher else 0))


def stats(t, sid):
    a = STATS + 14 * sid
    return {"yellow": t.read(a + 8, 16), "green": t.read(a + 10, 16), "red": t.read(a + 12, 16)}


def kills(t, setup, n, eq_watch):
    """n Hornoads killed beside him; the kind of each X. setup() pokes the case's figures before each kill. eq_watch:
    Samus's gEquipment must be as setup left it after the kill (returns the kills where it was not)."""
    out, eq_bad = [], []
    for k in range(n):
        x, y = t.read(F_X, 16), t.read(F_Y, 16)
        # clear of his body (its touch must not change his HP); a place of its own each kill, since Fusion's roll
        # (mf SpriteUpdateRandomNumber) adds the sprite's position to the frame counters
        slot = spawn(t, HORNOAD, y - 40 * 4, x + (40 + 5 * k) * 4)
        if slot is None:
            out.append("no-slot")
            continue
        a = SPRITES + slot * SPR
        t.run(4)                                    # Fusion's own init (pose 0)
        setup()
        eq0 = bytes(t.mem(G_EQ, 0x10))
        t.write(a + 0x14, 16, 0)
        t.write(a + 0x24, 8, 0x57)                  # SPRITE_POSE_DYING_INIT, as ProjectileDealDamage leaves a kill
        kind = None
        for _ in range(160):
            t.run(1)
            if not t.read(a, 16) & 1:
                break
            if t.read(a + 0x1D, 8) == X_ID and t.read(a + 0x24, 8) in (0x5C, 0x5D):
                kind = t.read(a + 0x25, 8)
                break
        out.append(NAMES.get(kind, kind))
        if eq_watch and bytes(t.mem(G_EQ, 0x10)) != eq0:
            eq_bad.append(k)
        t.write(a, 16, 0)                           # the X taken away before it reaches him
        t.run(3 + (k * 5) % 11)
    return out, eq_bad


def swing_kill(t, setup):
    """One Hornoad killed by his own swing (as soma-exp: at his chest, health 1, B until it dies; Fusion's
    ProjectileDealDamage): the kind of its X. setup() is re-poked every frame (its touch must not move his HP)."""
    x, y = t.read(F_X, 16), t.read(F_Y, 16)
    slot = spawn(t, HORNOAD, y - 24 * 4, x + 8 * 4)
    if slot is None:
        return "no-slot"
    a = SPRITES + slot * SPR
    t.run(4)
    t.write(a + 0x14, 16, 1)
    kind = None
    for k in range(8):
        t.keys("B")
        for i in range(30):
            if i == 4:
                t.keys("none")
            if t.read(a + 0x14, 16) != 0 and t.read(a + 0x24, 8) < 0x57:
                t.write(a + 4, 16, x + 8 * 4)
                t.write(a + 2, 16, y - 24 * 4)
            setup()
            t.run(1)
            if t.read(a + 0x1D, 8) == X_ID and t.read(a + 0x24, 8) in (0x5C, 0x5D):
                kind = t.read(a + 0x25, 8)
                break
        if kind is not None:
            break
    t.keys("none")
    for _ in range(160):
        if kind is not None or not t.read(a, 16) & 1:
            break
        setup()
        t.run(1)
        if t.read(a + 0x1D, 8) == X_ID and t.read(a + 0x24, 8) in (0x5C, 0x5D):
            kind = t.read(a + 0x25, 8)
    t.write(a, 16, 0)
    t.run(4)
    return NAMES.get(kind, kind)


def not_red(ks):
    return [k for k in ks if k != "red"]


def kind_session(img, out, want, hero):
    p = Play(img, out, "tmp-" + hero)
    t = p.t
    r = {}
    try:
        if hero == "soma":
            p.new()
            p.wait_aria()
            want(p.put_record(bytes(t.mem(V.ARIA_PLAYER, 0x190)), 100, 10) is not None,
                 "K: the probe could not write his record")
        else:
            p.new(soma=False)
            want(p.fusion_lit(), "S: no lit Fusion frame after New with SAMUS")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "%s: no arrival in the tube room (%r)", hero, aid)
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(10)
        r["on"] = t.read(SOMA_ON, 8)
        want(r["on"] == (1 if hero == "soma" else 0), "%s: the Soma switch is %r", hero, r["on"])
        r["hornoad_thresholds"] = stats(t, HORNOAD)
        if hero == "soma":
            r["reserve_at_arrival"] = bytes(t.mem(XL, 0x40)).hex()
            want(bytes(t.mem(XL, 0x40)) == bytes(0x40), "K: lane X's reserve is not clear at the arrival: %s",
                 r["reserve_at_arrival"])
            for i in range(CANARY_N):
                t.write(CANARY + i, 8, 0xA5 ^ i)
        me = t.read(G_EQ + 2, 16) or 99
        if hero == "soma":
            mh, mm = t.read(SH + 8, 16), t.read(SH + 10, 16)
            r["his_maxima"] = [mh, mm]

            def case(hp, mp, kit):
                def setup():
                    t.write(SOMA_HP, 16, hp)
                    t.write(SOMA_MP, 16, mp)
                    her_kit(t, *kit)
                return setup
            none = (me, me, 0, 0, False)                  # her kit in the Soma mode: energy full, no missiles
            cases = [("full", case(mh, 0, none)),
                     ("mp-full", case(mh // 2, mm, (me, me, 0, 10, True))),
                     ("both-low", case(mh // 2, 0, none)),
                     ("shares", case(mh - 2, 0, none)),
                     ("shares-3", case(mh - 3, 0, none))]
        else:
            def case(kit):
                return lambda: her_kit(t, *kit)
            cases = [("full", case((me, me, 0, 10, True))),
                     ("mp-full", case((me // 2, me, 10, 10, True))),
                     ("both-low", case((me // 2, me, 0, 10, True))),
                     ("none", case((me, me, 0, 0, False)))]
        r["cases"] = {}
        if hero == "soma":
            r["swing_kill_full"] = swing_kill(t, cases[0][1])
            want(r["swing_kill_full"] in ("green", "red"), "K: the Hornoad his swing killed (HP full, MP 0) gave %r",
                 r["swing_kill_full"])
        for name, setup in cases:
            ks, eq_bad = kills(t, setup, N, hero == "soma")
            r["cases"][name] = {"kinds": ks, "her_kit_changed_at": eq_bad,
                                "count": {k: ks.count(k) for k in sorted(set(map(str, ks)))}}
            want(not eq_bad, "%s %s: Samus's gEquipment changed by kills %r", hero, name, eq_bad)
            want(all(k in ("yellow", "green", "red") for k in ks), "%s %s: a kill gave no X: %r", hero, name, ks)
        t.shot(os.path.join(out, hero + "-end.png"))
        if hero == "soma":
            n_x = sum(len(c["kinds"]) for c in r["cases"].values()) + 1
            r["xlane"] = {"kinds_chosen_on_his_figures": t.read(XL + 2, 16), "xs_made": n_x,
                          "reserve_at_end": bytes(t.mem(XL, 0x40)).hex()}
            want(r["xlane"]["kinds_chosen_on_his_figures"] >= n_x, "K: the hook chose %d kinds for %d X",
                 r["xlane"]["kinds_chosen_on_his_figures"], n_x)
            want(bytes(t.mem(CANARY, CANARY_N)) == bytes(0xA5 ^ i for i in range(CANARY_N)),
                 "K: the canary at 0x03006828-0x0300683F was written by someone: %s", r["xlane"]["reserve_at_end"])
    finally:
        t.close()
    return r


def judge_kinds(res, want):
    for who in ("K", "S"):
        cs = res.get(who, {}).get("cases", {})
        g = lambda n: not_red(cs.get(n, {}).get("kinds", []))
        want(g("full") and all(k == "green" for k in g("full")), "%s full: not every X green: %r", who, g("full"))
        want(g("mp-full") and all(k == "yellow" for k in g("mp-full")), "%s mp-full: not every X yellow: %r", who,
             g("mp-full"))
        want("yellow" in g("both-low"), "%s both-low: no yellow (the control): %r", who, g("both-low"))
    k = res.get("K", {}).get("cases", {})
    want(all(x == "green" for x in not_red(k.get("shares", {}).get("kinds", []) or ["-"])),
         "K shares: his HP 2 under the maximum does not read as full: %r", k.get("shares"))
    want("yellow" in not_red(k.get("shares-3", {}).get("kinds", [])),
         "K shares-3: his HP 3 under the maximum reads as full: %r", k.get("shares-3"))
    s = res.get("S", {}).get("cases", {})
    want(s.get("none") and all(x == "yellow" for x in not_red(s["none"]["kinds"])),
         "S none: Samus with no missiles got a green X: %r", s.get("none"))


def soma_x_kind(check="soma-x-kind", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_X_MUTATE", "")
    img, info = C.build_variant("soma-x-kind" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                                front_end=True, hero_screen=True, hero_units=True, test_hooks="hero-probe",
                                defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["K"] = kind_session(img, out, want, "soma")
    res["S"] = kind_session(img, out, want, "samus")
    judge_kinds(res, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-x-kind": soma_x_kind,
          "soma-x-kind-mars": lambda: soma_x_kind("soma-x-kind-mars", "mars")}
