"""R2 batch 16, lane K: every full heal heals both heroes to full (the lead, 2026-11-27: "Any heal, like a save or Orb in
the castle or a recharge room or Core-X in the station should heal both characters back to full"; docs/design/m14-swap.md
11). "Full" is each hero's own: Samus's energy, missiles and power bombs; Soma's HP and MP. Emulator only (mGBA 0.10.5,
HLE BIOS, through the save-chip tracer); every frame judged by adventure_play's rules, every swap as a crossing.

The other hero's state is read where it lives: the kernel's hero record on the chip's live block (Samus's gEquipment
figures; Soma's block +0x1E HP, +0x20 MP, +0x22, +0x24 their maxima), or, for Samus while Soma plays on the station,
Fusion's gEquipment (src/soma/life.c heal_other). The image: the MARS demo with the swap rule "anywhere" (New as Soma
in the castle's 00-00, New as Samus riding into 1/41); the demo's links join 00-04's left door and 1/41's elevator.

heal-both
  HB1 the castle's statue, both ways (the 2026-11-24 halves, measured in both directions): New as SOMA; the menu's Swap
      (Samus, her first record), her energy, missiles and power bombs set low, Swap back: her record low. 00-14, his
      walk to the statue, its touch (the prompt): her record full. His HP and MP set low, Swap: Samus at the statue,
      its touch: his record full.
  HB2 the station's recharge room, both ways: New as SOMA, his HP and MP low, Swap: Samus; 00-04, its left door, the
      ride into 1/41; Sector 1's recharge room 1/11 through its door, her walk onto the pad, its fill: his record full.
      Off the pad, L's Swap: Soma; her figures (gEquipment) low; his walk onto the pad: her figures full.
  HB3 a Core-X absorbed by SOMA: New as SAMUS, L's Swap: Soma; her figures low, his HP and MP low; the Charge Beam
      Core-X (1/40 through door 82: the statue's ball broken by his swings, the eye's health 0, the core at rest), his
      body put on it: absorbed; his HP and MP full (vanilla gives a Core-X's 400 energy as HP only up to it) and her
      figures full.
  HB4 a Core-X absorbed by SAMUS: New as SOMA, his HP and MP low, Swap: Samus; across to 1/41; 1/40, the ball broken by
      her shots, the eye's health 0, her body put on the core: absorbed; her figures full (vanilla's Core-X gives 400
      energy, 50 missiles, 10 power bombs: with her figures set below their maxima by more than that, not full) and
      his record full.
  HB5 the boss orb touched by SOMA: New as SOMA, Swap: Samus, her energy low and her power bombs 0 of 5, Swap back:
      her record low; 00-10, Creaking Skull's body left 1 HP and struck until it dies, its orb waited for; his HP and
      MP low; he is put on the orb until its touch: his HP and MP full (Aria's own restore) and her record full.
  HB6 the boss orb touched by SAMUS: New as SOMA, his HP and MP low, Swap: Samus; the same fight; her energy low and
      power bombs 0 of 5; her touch: her figures full, power bombs included (Aria's restore fills only her energy and
      missiles, through its HP and MP words), and his record full.
Breakages (AOF_HEAL_BOTH_MUTATE=NAME): core-x-half (SOMA_MUT_CORE_X_HALF: a Core-X gives what it gave) fails HB3 and
HB4; no-heal-other (ARIA_MUT_NO_HEAL_OTHER) fails HB1 and HB5, HB6's other hero; soma-no-heal-other
(SOMA_MUT_NO_HEAL_OTHER) fails HB2, HB3 and HB4's other hero; orb-no-heal (ARIA_MUT_ORB_NO_HEAL: the orb's own restore
only) fails HB5 and HB6.
"""
import os

from . import _common as C
from . import demo_world as W
from . import soma_boss as B
from . import statue_twice as ST
from . import swap_menu as M
from . import swap_statue as S
from .adventure_play import MARS_DEMO_BASE, Session, choose, launch, wait_screen
from .crossing_progress import aria_room_request
from .heroes_play import A_HP_WORD, A_MP_WORD, EQ_FUSION, EQ_SWAP, SOMA_SWITCH

import sram_trace as T  # noqa: E402

BLK = 0x0201325C                       # Soma's player block in the castle: +0x1E HP, +0x20 MP, +0x22, +0x24 maxima
SOMA_HP, SOMA_MP, SH_MAXHP, SH_MAXMP = 0x03006030, 0x03006032, 0x03006128, 0x0300612A   # his figures on the station
INVINCIBLE = 0x03001249
S1_RECHARGE = (1, 11)
CORE_ROOM, CORE_DOOR = (1, 40), 82
MUTATIONS = {"core-x-half": "SOMA_MUT_CORE_X_HALF", "no-heal-other": "ARIA_MUT_NO_HEAL_OTHER",
             "soma-no-heal-other": "SOMA_MUT_NO_HEAL_OTHER", "orb-no-heal": "ARIA_MUT_ORB_NO_HEAL"}
A_ENT, A_ENT_SZ = 0x020004E4, 0x84     # Aria's entities (slot 0 the hero)
ORB_UPDATE = 0x080D7378                # cvaos sub_080D7378: the boss orb's second update (its entity +4)
SKULL_BODY = 0x21                      # Creaking Skull's body (00-10), as samus-skull-bones finds it


def _sx(v):
    return v - 0x10000 if v & 0x8000 else v


def orb_step(p, res, tag, low):
    """00-10: Creaking Skull's body left 1 HP and struck by the hero placed beside it until it dies (the hero's HP word
    kept up meanwhile, so no hit of the fight matters); the boss orb waited for (its entity's +4 update); the figures set
    low (low()); the hero put on the orb every frame until its touch (+0xB set; at most 600 frames). Returns the frame of
    the touch, or None."""
    t = p.t
    aria_room_request(t, 0, 10, 60, 150)
    p.run(240)
    body = next((i for i in range(0x1B, 0xD0) if t.read(A_ENT + A_ENT_SZ * i, 32)
                 and t.read(A_ENT + A_ENT_SZ * i + 0x36, 8) == SKULL_BODY
                 and _sx(t.read(A_ENT + A_ENT_SZ * i + 0x34, 16)) > 0), None)
    res[tag + "_body"] = body
    if body is None:
        return None
    e = A_ENT + A_ENT_SZ * body
    t.write(e + 0x34, 16, 1)
    dead = None
    for k in range(400):
        t.write(A_ENT + 0x40, 32, t.read(e + 0x40, 32) - (24 << 16))
        t.write(A_ENT + 0x44, 32, t.read(e + 0x44, 32))
        t.write(A_HP_WORD, 16, t.read(A_HP_WORD + 4, 16))
        p.keys("B" if k % 16 < 2 else "RIGHT" if k % 16 == 4 else "none")
        p.run(1)
        if _sx(t.read(e + 0x34, 16)) <= 0 or t.read(e, 32) == 0:
            dead = k
            break
    p.keys("none")
    res[tag + "_skull_dead"] = dead
    upd = C.layout.load().to_combined("aria", ORB_UPDATE) | 1
    orb = None
    for k in range(600):
        t.write(A_HP_WORD, 16, t.read(A_HP_WORD + 4, 16))
        p.run(1)
        orb = next((i for i in range(0x40, 0xD0) if t.read(A_ENT + A_ENT_SZ * i + 4, 32) == upd), None)
        if orb is not None:
            break
    res[tag + "_orb"] = orb
    if orb is None:
        return None
    p.run(30)
    low()
    o = A_ENT + A_ENT_SZ * orb
    for k in range(600):
        if t.read(o + 4, 32) == upd and t.read(o + 0xB, 8):
            p.run(30)
            return k
        t.write(A_ENT + 0x40, 32, t.read(o + 0x40, 32))
        t.write(A_ENT + 0x44, 32, t.read(o + 0x44, 32))
        p.run(1)
    return None


def _mutation():
    m = os.environ.get("AOF_HEAL_BOTH_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_HEAL_BOTH_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def image():
    m = _mutation()
    opts = dict(C.base_opts(MARS_DEMO_BASE))
    opts.update(W.starts())
    if m:
        opts["defines"] = {MUTATIONS[m]: 1}
    return C.build_variant("heal-both" + C.base_suffix(MARS_DEMO_BASE) + ("-mut-" + m if m else ""), units="all",
                           front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, swap_rule="anywhere",
                           **opts)


def records(t):
    """The live block's records: Samus's [energy, max, missiles, max, power bombs, max], Soma's [HP, MP, max HP,
    max MP] (None when not valid)."""
    b = S.block(t.sram(), True)
    out = {"samus": None, "soma": None}
    if not b:
        return out
    sam, som = b["records"].get("samus"), b["records"].get("soma")
    if sam and b["valid"].get("samus"):
        q = sam[0x10:]
        out["samus"] = [int.from_bytes(q[0:2], "little"), int.from_bytes(q[2:4], "little"),
                        int.from_bytes(q[4:6], "little"), int.from_bytes(q[6:8], "little"), q[8], q[9]]
    if som and b["valid"].get("soma"):
        q = som[0x10:]
        out["soma"] = [int.from_bytes(q[o:o + 2], "little") for o in (0x1E, 0x20, 0x22, 0x24)]
    return out


def samus_full(f):
    return f is not None and f[0] == f[1] and f[2] == f[3] and f[4] == f[5]


def samus_low(f):
    return f is not None and f[0] < f[1] and (f[3] == 0 or f[2] < f[3]) and (f[5] == 0 or f[4] < f[5])


def soma_full(f):
    return f is not None and f[0] == f[2] and f[1] == f[3]


def soma_low(f):
    return f is not None and f[0] < f[2] and f[1] < f[3]


def eq(t):
    """Fusion's gEquipment figures, as samus records them."""
    return [t.read(EQ_FUSION, 16), t.read(EQ_FUSION + 2, 16), t.read(EQ_FUSION + 4, 16), t.read(EQ_FUSION + 6, 16),
            t.read(EQ_FUSION + 8, 8), t.read(EQ_FUSION + 9, 8)]


def eq_low(t, big=False):
    """Samus's figures (Fusion's gEquipment) below their maxima; big: the maxima raised first (999 energy, 200 missiles,
    50 power bombs), so that a vanilla Core-X's 400, 50 and 10 do not make them full."""
    if big:
        t.write(EQ_FUSION + 2, 16, 999)
        t.write(EQ_FUSION + 6, 16, 200)
        t.write(EQ_FUSION + 9, 8, 50)
    t.write(EQ_FUSION, 16, 1)
    t.write(EQ_FUSION + 4, 16, 0)
    t.write(EQ_FUSION + 8, 8, 0)


def soma_station_low(t, big=False):
    """His HP and MP on the station low; big: his maxima raised first (2000, 500), past a vanilla Core-X's gift."""
    if big:
        t.write(SH_MAXHP, 16, 2000)
        t.write(SH_MAXMP, 16, 500)
    t.write(SOMA_HP, 16, 100)
    t.write(SOMA_MP, 16, 1)


def castle_soma_low(t):
    t.write(BLK + 0x1E, 16, 50)
    t.write(BLK + 0x20, 16, 3)


def castle_samus_low(t):
    """Samus playing in the castle: her figures in the Samus unit's swap buffer (gEquipment), as swap-menu-castle marks
    her energy (Aria's HP word is not written: the unit takes a change there as a hit). A fresh Samus in the castle
    has no missiles or power bombs (her first record there: measured 99/99, 0/0, 0/0), so only what she has is
    lowered."""
    t.write(EQ_SWAP, 16, 30)
    if t.read(EQ_SWAP + 6, 16):
        t.write(EQ_SWAP + 4, 16, 0)
    if t.read(EQ_SWAP + 9, 8):
        t.write(EQ_SWAP + 8, 8, 0)


def menu_swap_castle(p, P, what):
    M.aria_menu_onto_swap(p)
    M.press_a_swap(p, P, what, "aria")
    p.run(20)


def to_pad(p):
    t = p.t
    px = M.pad_x(t)
    if px is not None:
        for _ in range(300):
            x = t.read(W.F_X, 16)
            if abs(x - px) <= 8:
                break
            p.keys("RIGHT" if x < px else "LEFT")
            p.run(1)
        p.keys("none")
    p.run(600)
    return px


def hold(p, keys, n):
    p.keys(keys)
    p.run(n)
    p.keys("none")


def to_x(p, x, maxf=400):
    """Walk to x (soma_boss.to_x, its frames judged)."""
    t = p.t
    for _ in range(maxf):
        cur = t.read(W.F_X, 16)
        if abs(cur - x) <= 8:
            break
        p.keys("RIGHT" if cur < x else "LEFT")
        p.run(1)
    p.keys("none")


def core_x(p, soma, res, tag):
    """1/40 through door 82: the ball broken (his swings or her shots), the eye's health 0, the core at rest, the
    hero's body put on it. Returns whether it was absorbed."""
    t = p.t
    res[tag + "_room"] = M.warp(p, CORE_ROOM[0], CORE_DOOR)
    p.fusion_playing(300)
    p.run(10)
    hold(p, "LEFT", 4)
    to_x(p, 500)
    formed = None
    for i in range(400):
        t.write(INVINCIBLE, 8, 60)
        hold(p, "B" if i % 12 < 3 else "none", 1)
        if B.find(t, B.CHARGE_CORE):
            formed = i
            break
    res[tag + "_formed"] = formed
    p.run(60)
    eye = B.find(t, B.CHARGE_EYE, True)
    if eye is None:
        res[tag + "_sprites"] = B.sprites(t)
        return False
    t.write(B.SPRITES + eye["i"] * 0x38 + 0x14, 16, 0)
    rest = None
    for i in range(900):
        t.write(INVINCIBLE, 8, 60)
        p.run(1)
        c = B.find(t, B.CHARGE_CORE)
        if c and c["pose"] == B.POSE_RESTING:
            rest = c
            break
    if rest is None:
        res[tag + "_sprites"] = B.sprites(t)
        return False
    p.run(20)
    return rest


def absorb(p, soma, before_hook):
    """As soma-core-reach: the resting core's place written 50 px over the platform under its target (1/40, row 27's
    top), the hero put on the platform under it, the figures set (before_hook), then a plain jump (A held 40 frames).
    Returns the frame of the jump the core was absorbed on (pose 0x5F), or None."""
    t = p.t
    c = B.find(t, B.CHARGE_CORE)
    t.write(B.SPRITES + c["i"] * 0x38 + 2, 16, B.CORE_FLOOR_Y + 1 - 200)
    if soma:
        B.put_at(t, c["x"], B.CORE_FLOOR_Y)
    else:
        t.write(W.F_X, 16, c["x"])
        t.write(W.F_Y, 16, B.CORE_FLOOR_Y)
        t.write(0x0300125E, 16, 0)
        t.write(0x03001260, 16, 0)
    p.run(8)
    before_hook()
    got = None
    t.keys("A")
    for f in range(90):
        if f == 40:
            t.keys("none")
        p.run(1)
        c = B.find(t, B.CHARGE_CORE)
        if c is None or c["pose"] == B.POSE_ABSORBED:
            got = f
            break
    t.keys("none")
    p.run(60)
    return got


def heal_both():
    name = "heal-both"
    na = C.base_unavailable(MARS_DEMO_BASE)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation()}

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    img, info = image()

    def session(tag):
        s = Session(out, tag, img, info, b"\xff" * T.SRAM_SIZE, P)
        return s, s.open()

    def closed(s, tag):
        r = s.close()
        res[tag + "_session"] = {k: r.get(k) for k in ("frames", "violations")}

    # ---------------- HB1: the castle's statue, both ways
    s, p = session("HB1")
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        res["HB1_new"] = launch(p, "aria", "HB1 New as Soma", P)
        p.aria_ctl(300)
        p.run(20)
        menu_swap_castle(p, P, "HB1 Soma -> Samus")
        castle_samus_low(t)
        p.run(4)
        menu_swap_castle(p, P, "HB1 Samus -> Soma")
        res["HB1_her_low"] = r0 = records(t)
        castle_soma_low(t)
        ptr = aria_room_request(t, 0, 14, 0x60, 0x80)
        p.until(lambda r: r["a_room"] == ptr, 600)
        p.aria_ctl(1200)
        p.run(30)
        ST.walk_to_statue(p)
        res["HB1_open_soma"] = M.SS_open(p)
        res["HB1_her_after"] = r1 = records(t)
        p.press("B", 3, 30)
        p.aria_ctl(300)
        want(samus_low(r0["samus"]) and samus_full(r1["samus"]),
             "HB1: Soma at the statue did not fill Samus's record (low %r, after %r)", r0["samus"], r1["samus"])
        castle_soma_low(t)
        p.run(4)
        menu_swap_castle(p, P, "HB1 Soma -> Samus at the statue")
        res["HB1_his_low"] = r2 = records(t)
        res["HB1_open_samus"] = M.SS_open(p)
        res["HB1_his_after"] = r3 = records(t)
        p.press("B", 3, 30)
        want(soma_low(r2["soma"]) and soma_full(r3["soma"]),
             "HB1: Samus at the statue did not fill Soma's record (low %r, after %r)", r2["soma"], r3["soma"])
    finally:
        closed(s, "HB1")

    # ---------------- HB2: the station's recharge room, both ways
    s, p = session("HB2")
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        res["HB2_new"] = launch(p, "aria", "HB2 New as Soma", P)
        p.aria_ctl(300)
        p.run(20)
        castle_soma_low(t)
        p.run(4)
        menu_swap_castle(p, P, "HB2 Soma -> Samus")
        res["HB2_his_low"] = r0 = records(t)
        ptr = aria_room_request(t, 0, 4, 0x30, 111)
        p.until(lambda r: r["a_room"] == ptr, 600)
        p.aria_ctl(1200)
        p.run(20)
        res["HB2_cross"] = W.door_to_station(p, P, "HB2 to the station")
        res["HB2_room"] = M.warp(p, S1_RECHARGE[0], M.door_into(t, *S1_RECHARGE))
        p.fusion_playing(300)
        p.run(30)
        res["HB2_pad_x"] = to_pad(p)
        res["HB2_his_after"] = r1 = records(t)
        t.shot(os.path.join(out, "HB2-samus-pad.png"))
        want(res["HB2_room"] == list(S1_RECHARGE) and soma_low(r0["soma"]) and soma_full(r1["soma"]),
             "HB2: Samus's recharge did not fill Soma's record (room %r, low %r, after %r)", res["HB2_room"],
             r0["soma"], r1["soma"])
        p.keys("LEFT")
        p.run(40)
        p.keys("none")
        p.run(30)
        # her figures set while she plays (while he plays, her energy is his unit's damage channel): a fresh Samus from
        # the castle has no missiles or power bombs, so their maxima are raised first (20, 5)
        t.write(EQ_FUSION + 6, 16, 20)
        t.write(EQ_FUSION + 9, 8, 5)
        t.write(EQ_FUSION, 16, 30)
        t.write(EQ_FUSION + 4, 16, 2)
        t.write(EQ_FUSION + 8, 8, 0)
        p.run(4)
        M.open_l(p)
        p.press("LEFT", 2, 8)
        M.press_a_swap(p, P, "HB2 Samus -> Soma", "fusion")
        p.run(4)
        res["HB2_her_low"] = e0 = eq(t)
        to_pad(p)
        res["HB2_her_after"] = e1 = eq(t)
        t.shot(os.path.join(out, "HB2-soma-pad.png"))
        want(bool(t.read(SOMA_SWITCH, 8)) and samus_low(e0) and samus_full(e1),
             "HB2: Soma's recharge did not fill Samus's figures (low %r, after %r)", e0, e1)
    finally:
        closed(s, "HB2")

    # ---------------- HB3: a Core-X absorbed by Soma
    s, p = session("HB3")
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "UP")
        res["HB3_new"] = launch(p, "fusion", "HB3 New as Samus", P)
        W.ride_in(p, P, "HB3")
        p.run(20)
        M.open_l(p)
        p.press("LEFT", 2, 8)
        M.press_a_swap(p, P, "HB3 Samus -> Soma", "fusion")
        rest = core_x(p, True, res, "HB3")
        got = None
        if rest:
            def low():
                eq_low(t, big=True)
                soma_station_low(t, big=True)
                res["HB3_low"] = {"samus": eq(t), "soma": [t.read(a, 16) for a in (SOMA_HP, SOMA_MP, SH_MAXHP,
                                                                                    SH_MAXMP)]}
            got = absorb(p, True, low)
        res["HB3_absorbed"] = got
        res["HB3_after"] = a = {"samus": eq(t), "soma": [t.read(x, 16) for x in (SOMA_HP, SOMA_MP, SH_MAXHP, SH_MAXMP)]}
        t.shot(os.path.join(out, "HB3-absorbed.png"))
        want(rest and got is not None, "HB3: the Charge Beam Core-X was not absorbed by Soma: %r", res)
        want(soma_full(a["soma"]) and samus_full(a["samus"]),
             "HB3: after his Core-X, his HP and MP or her figures are not full: %r (before %r)", a, res.get("HB3_low"))
    finally:
        closed(s, "HB3")

    # ---------------- HB4: a Core-X absorbed by Samus
    s, p = session("HB4")
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        res["HB4_new"] = launch(p, "aria", "HB4 New as Soma", P)
        p.aria_ctl(300)
        p.run(20)
        castle_soma_low(t)
        p.run(4)
        menu_swap_castle(p, P, "HB4 Soma -> Samus")
        ptr = aria_room_request(t, 0, 4, 0x30, 111)
        p.until(lambda r: r["a_room"] == ptr, 600)
        p.aria_ctl(1200)
        p.run(20)
        res["HB4_cross"] = W.door_to_station(p, P, "HB4 to the station")
        rest = core_x(p, False, res, "HB4")
        got = None
        if rest:
            def low():
                eq_low(t, big=True)
                res["HB4_low"] = {"samus": eq(t), "soma": records(t)["soma"]}
            got = absorb(p, False, low)
        res["HB4_absorbed"] = got
        res["HB4_after"] = a = {"samus": eq(t), "soma": records(t)["soma"]}
        t.shot(os.path.join(out, "HB4-absorbed.png"))
        want(rest and got is not None, "HB4: the Charge Beam Core-X was not absorbed by Samus: %r", res)
        want(samus_full(a["samus"]) and soma_full(a["soma"]) and soma_low((res.get("HB4_low") or {}).get("soma")),
             "HB4: after her Core-X, her figures or his record are not full: %r (before %r)", a, res.get("HB4_low"))
    finally:
        closed(s, "HB4")

    # ---------------- HB5, HB6: the boss orb (Creaking Skull's, 00-10), touched by each hero
    for tag, soma in (("HB5", True), ("HB6", False)):
        s, p = session(tag)
        t = p.t
        try:
            wait_screen(p)
            choose(p, "A", "A", "DOWN")
            res[tag + "_new"] = launch(p, "aria", tag + " New as Soma", P)
            p.aria_ctl(300)
            p.run(20)
            if soma:
                menu_swap_castle(p, P, tag + " Soma -> Samus")
                samus_orb_low(t)
                p.run(4)
                menu_swap_castle(p, P, tag + " Samus -> Soma")
            else:
                castle_soma_low(t)
                p.run(4)
                menu_swap_castle(p, P, tag + " Soma -> Samus")
            res[tag + "_records_low"] = r0 = records(t)

            def low(soma=soma):
                if soma:
                    castle_soma_low(t)
                else:
                    samus_orb_low(t)
                res[tag + "_low"] = here(t, soma)
            got = orb_step(p, res, tag, low)
            res[tag + "_touch"] = got
            res[tag + "_after"] = a = here(t, soma)
            res[tag + "_records_after"] = r1 = records(t)
            t.shot(os.path.join(out, tag + "-orb.png"))
            want(got is not None, "%s: the boss orb was not touched: %r", tag, {k: v for k, v in res.items()
                                                                                if k.startswith(tag)})
            if soma:
                want(soma_full(a) and samus_low(r0["samus"]) and samus_full(r1["samus"]),
                     "%s: Soma at the orb: his HP and MP %r, Samus's record %r -> %r (not both full)", tag, a,
                     r0["samus"], r1["samus"])
            else:
                want(samus_full(a) and soma_low(r0["soma"]) and soma_full(r1["soma"]),
                     "%s: Samus at the orb: her figures %r (power bombs included), Soma's record %r -> %r (not both "
                     "full)", tag, a, r0["soma"], r1["soma"])
        finally:
            closed(s, tag)
    res["problems"] = P
    return not P, res


def samus_orb_low(t):
    """Samus playing in the castle: her energy low and power bombs given (5) but none left, in the Samus unit's swap
    buffer (her missiles stay as they are: Aria's MP word carries them)."""
    t.write(EQ_SWAP, 16, 30)
    t.write(EQ_SWAP + 9, 8, 5)
    t.write(EQ_SWAP + 8, 8, 0)


def here(t, soma):
    """The hero in play in the castle: Soma's [HP, MP, max HP, max MP] or Samus's gEquipment figures (swap buffer)."""
    if soma:
        return [t.read(BLK + o, 16) for o in (0x1E, 0x20, 0x22, 0x24)]
    return [t.read(EQ_SWAP, 16), t.read(EQ_SWAP + 2, 16), t.read(EQ_SWAP + 4, 16), t.read(EQ_SWAP + 6, 16),
            t.read(EQ_SWAP + 8, 8), t.read(EQ_SWAP + 9, 8)]


CHECKS = {"heal-both": heal_both}
