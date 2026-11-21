"""Lane R, round 5's second part: what turns Samus's shots away turns his attacks away, and the Ripper (the lead's notes
of 2026-11-20, 00-lead-directives.md "the lead's notes from playing round 4"; docs/design/m11-soma-elements.md 8, 9;
src/soma/boss.c boss_shielded, boss_turned; combat.c attack_box, ghost_screw).

Fusion's facts each step stands on were read in mf (ref/mf, not copied): every beam and missile handler stops the shot
at the first sprite it meets and hurts it only when weak to it (projectile.c); the shells' weaknesses (sprite_data.c):
the Moto's front (SSPRITE_MOTO_FRONT 0x0B) is weak to the charged beam and missiles but not to the plain beam, the
Moto's body (0x18) to the plain beam; Arachnus's shell (SSPRITE_ARACHNUS_SHELL 0x15), the stabilizers' fans
(0x2C-0x30) and covers, and Nettori's plasma beam (SSPRITE_NETTORI_PLASMA_BEAM 0x53) to nothing; the stabilizer's
parasite (0x2B) to the charged beam and missiles; the Ripper (0x88) only to the speed booster and screw attack (and
freezing). The hitboxes and draw orders the placements use are the sprites' own, read in RAM after their init.

One tracer session (the soma-life image with the hero-probe test unit): New with SOMA, his record (the weapons used
owned), a hand-over to Sector 1's save room. He is held where he arrived (HP, place). Each sprite is put by the check
in Fusion's sprite RAM as mf SpriteSpawnPrimary / SpriteSpawnSecondary leaves one (its own AI sets it up) and held
where the step puts it (position, facing, health) every frame.

Steps:
  moto       a Moto (0x18) in front of him, its front toward him: Durandal (a plain beam to Fusion) leaves the Moto's
             body and front as they were, the front hid the body (struct El +0x18, +0x19 its slot) and answered (its stun
             timer set: El +0x17); its back toward him: the swing hurts the body.
  arachnus   Arachnus (0x3A), its shell (on its back) toward him: Durandal leaves it as it was, the shell hid it and
             answered; its front toward him (he turns): hurt.
  stabfan    a stabilizer whose fan faces him (0x2C: open to the right): Claimh Solais's charged swing (the parasite is
             weak to the charged beam alone, which since 2026-11-21 only his charged swing is: lane C, B held 70 frames
             and let go; a heavy weapon's swing before) leaves the parasite as it was, the fan hid it.
  stabopen   one open toward him (0x2F: open to the left): the parasite is hurt.
  stabdown   one open downward (0x2D), from the side at the parasite's height: the fan and its lower cover together
             hide it (neither alone covers its height).
  plasma     Nettori's plasma beam between him and a Hornoad (0x12, weak to the plain beam): the Winged Skeleton's spear
             (a red soul, thrown) and Durandal leave the Hornoad as it was; without the beam both hurt it.
  order      the plasma beam (drawn at 3) leading the Hornoad by less than a beam's step: the Hornoad drawn behind it
             (draw order 6) is hidden, drawn in front (2) is hurt (Fusion's loop meets the sprites a shot touches in
             one frame in draw order).
  ripper     a Ripper in front of him: Buer's wheels (a blue soul) leave it as it was (round 4: they killed it), and the
             Giant Ghost out, his body touching it kills it (El +0x1A).
soma-shells-mars-demo: the same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_SHELLS_MUTATE; each a define of the unit and must make its steps fail):
  old      SOMA_MUT_SHELLS_OLD: armour alone hides, one shield covering its height, the box's own way (as before):
           moto, arachnus, stabfan, stabdown, plasma, order.
  one      SOMA_MUT_SHELLS_ONE: one shield must cover the height (stabdown).
  noorder  SOMA_MUT_SHELLS_NO_ORDER: the draw order not asked (order).
  nostun   SOMA_MUT_SHELLS_NO_STUN: a sprite he cannot hurt does not answer (moto, arachnus).
  ripper   SOMA_MUT_RIPPER_ANY: any soul hurts a Ripper (ripper).
  ghost    SOMA_MUT_GHOST_NO_SCREW: his body kills nothing (ripper).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, SAVE_ROOM
from ._charged import REC_CHG
from .soma_elements import (Rig, SPRITES, EL, W_DURANDAL, W_CLAIMH, R_WEAPON, R_WINV, W_WEAPON, R_RED, R_BLUE, CMB,
                            GUARD, SPEAR0, SOUL_SPEAR, BLUE_BUER, HORNOAD, RIPPER)

MOTO, ARACHNUS, STAB_R, STAB_D, STAB_L, PARASITE, PLASMA = 0x18, 0x3A, 0x2C, 0x2D, 0x2F, 0x2B, 0x53
MOTO_FRONT, SHELL = 0x0B, 0x15
BLUE_GHOST = 6
USED = (W_DURANDAL, W_CLAIMH)
X_FLIP = 0x40
MUTS = {"old": "SOMA_MUT_SHELLS_OLD", "one": "SOMA_MUT_SHELLS_ONE", "noorder": "SOMA_MUT_SHELLS_NO_ORDER",
        "nostun": "SOMA_MUT_SHELLS_NO_STUN", "ripper": "SOMA_MUT_RIPPER_ANY", "ghost": "SOMA_MUT_GHOST_NO_SCREW",
        "hitsound": "SOMA_SND_MUT_HIT_ELEMENT_ONLY"}


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


class Shells(Rig):
    def __init__(self, *a):
        super().__init__(*a)
        self.held = {}                                  # slot -> (x, y, flip or None, draw order or None)

    # -- sprites --
    def put(self, sid, y, x, secondary=False):
        t = self.t
        for i in range(24):
            if t.read(SPRITES + i * 0x38, 16) & 1:
                continue
            b = SPRITES + i * 0x38
            for o in range(0, 0x38, 4):
                t.write(b + o, 32, 0)
            t.write(b + 0x02, 16, y & 0xFFFF)
            t.write(b + 0x04, 16, x & 0xFFFF)
            t.write(b + 0x1D, 8, sid)
            t.write(b + 0x21, 8, 2)
            t.write(b + 0x22, 8, 4)
            t.write(b + 0x23, 8, i)
            t.write(b + 0x26, 8, 1)
            t.write(b + 0x2A, 8, 0x20)
            if secondary:
                t.write(b + 0x34, 8, 0x80)
            t.write(b, 16, 0x0007)
            return i
        return None

    def spr(self, i):
        t, b = self.t, SPRITES + i * 0x38
        y, x = t.read(b + 2, 16), t.read(b + 4, 16)
        return {"slot": i, "status": t.read(b, 16), "id": t.read(b + 0x1D, 8), "sec": bool(t.read(b + 0x34, 8) & 0x80),
                "prim": t.read(b + 0x23, 8), "x": x, "y": y, "hp": t.read(b + 0x14, 16), "pose": t.read(b + 0x24, 8),
                "draw": t.read(b + 0x22, 8), "isft": t.read(b + 0x2C, 8), "props": t.read(b + 0x34, 8),
                "box": (x + s16(t.read(b + 0x0E, 16)), x + s16(t.read(b + 0x10, 16)),
                        y + s16(t.read(b + 0x0A, 16)), y + s16(t.read(b + 0x0C, 16)))}

    def group(self, prim):
        """The sprite and every sprite that names it its primary (its parts, a stabilizer's parasite)."""
        return [self.spr(i) for i in range(24) if self.t.read(SPRITES + i * 0x38, 16) & 1
                and (i == prim or self.t.read(SPRITES + i * 0x38 + 0x23, 8) == prim)]

    def clear(self):
        for i in range(24):
            if self.t.read(SPRITES + i * 0x38, 16) & 1:
                self.t.write(SPRITES + i * 0x38, 16, 0)
        self.held = {}
        self.slot = None

    def hold(self, i, x, y, flip=None, draw=None):
        self.held[i] = (x, y, flip, draw)

    def hold_group(self, prim, x, y, flip=None):
        """Every part held at its offset from the sprite, which is put at x, y (Fusion sub-pixels): the parts' own code
        places them from the sprite a frame late, so all are written before each frame."""
        g = self.group(prim)
        p0 = next(q for q in g if q["slot"] == prim)
        for q in g:
            self.hold(q["slot"], x + q["x"] - p0["x"], y + q["y"] - p0["y"], flip if q["slot"] == prim else None)
        return g

    def tick(self, n=1):
        t = self.t
        for _ in range(n):
            for i, (x, y, flip, draw) in self.held.items():
                b = SPRITES + i * 0x38
                if not t.read(b, 16) & 1:
                    continue
                t.write(b + 4, 16, x & 0xFFFF)
                t.write(b + 2, 16, y & 0xFFFF)
                if flip is not None:
                    st = t.read(b, 16)
                    t.write(b, 16, (st | X_FLIP) if flip else (st & ~X_FLIP))
                if draw is not None:
                    t.write(b + 0x22, 8, draw)
            self.hold_him(True)
            t.run(1)

    def health(self, i, hp):
        self.t.write(SPRITES + i * 0x38 + 0x14, 16, hp)

    def weapon(self, w):
        t = self.t
        t.write(R_WINV + w, 8, 1)
        t.write(R_WEAPON, 8, w)
        t.write(W_WEAPON, 8, w)

    def el(self):
        t = self.t
        return {"turned": t.read(EL + 0x17, 8), "hides": t.read(EL + 0x18, 8), "last": t.read(EL + 0x19, 8),
                "screws": t.read(EL + 0x1A, 8)}

    def act(self, keys, frames, watch, hold_keys=3):
        """Press keys (held hold_keys frames), run frames, report each watched slot's health lost, its stun timer's
        highest, whether it still exists, and struct El's counters' change."""
        t = self.t
        e0 = self.el()
        h0 = {i: t.read(SPRITES + i * 0x38 + 0x14, 16) for i in watch}
        isft = {i: 0 for i in watch}
        alive = {i: True for i in watch}
        low = dict(h0)
        dying = {i: False for i in watch}
        t.keys(keys)
        for f in range(frames):
            if f == hold_keys:
                t.keys("none")
            self.tick()
            for i in watch:
                b = SPRITES + i * 0x38
                isft[i] = max(isft[i], t.read(b + 0x2C, 8) & 0x7F)
                if not t.read(b, 16) & 1:
                    alive[i] = False
                else:
                    low[i] = min(low[i], t.read(b + 0x14, 16))
                    dying[i] = dying[i] or bool(t.read(b + 0x34, 8) & 0x10)      # SP_DESTROYED
        t.keys("none")
        e1 = self.el()
        return {"took": {i: h0[i] - t.read(SPRITES + i * 0x38 + 0x14, 16) for i in watch}, "isft": isft,
                "lowest": low, "destroyed": dying,
                "alive": alive, "el": {k: (e1[k] - e0[k]) & 0xFF for k in e1 if k != "last"}, "last": e1["last"]}

    def turn(self, right):
        """He faces right (True) or left: the direction pressed two frames (his place held)."""
        if self.right == right:
            return
        self.t.keys("RIGHT" if right else "LEFT")
        self.tick(2)
        self.t.keys("none")
        self.tick(6)
        self.right = right


# Where his attacks reach, measured with him in Sector 1's save room facing right (x 288, feet at y 575; Fusion
# sub-pixels; weapons.c's live box, struct Ws +4): Durandal's first live box x 300-459, y 447-478 (its frames 5-13);
# Claimh Solais's x 340-499, y 383-574 (frames 9-13); the spear flies from x 336 at y 450-464. Every placement is
# relative to his place and facing (D), so the steps hold wherever he arrives.
SWORD_Y, HEAVY_Y = 462 - 575, 478 - 575            # the middle of those boxes, from his feet


def spawn_group(r, sid, n=20):
    x, y = r.here
    s = r.put(sid, y - 400, x)                      # out of his way while it sets itself up
    r.hold(s, x, y - 400)
    r.tick(n)
    return s


def fx(r, d):
    """x d sub-pixels in front of him, the way he faces."""
    return r.here[0] + (d if r.right else -d)


def step_moto(r, res):
    r.clear()
    r.weapon(W_DURANDAL)
    r.turn(True)
    y0 = r.here[1]
    m = spawn_group(r, MOTO)
    g = r.group(m)
    fr = [q for q in g if q["id"] == MOTO_FRONT]
    r.want(len(fr) == 1, "moto: no front made: %r", g)
    if not fr:
        return
    f = fr[0]["slot"]
    # facing him (no X_FLIP: its front 44 sub-pixels before it, toward him): the front's near edge 42 sub-pixels in
    # front of him, the body behind it; the Moto's middle at the sword's height (its box 80 tall above its feet)
    r.hold(m, fx(r, 42 + 76), y0 + SWORD_Y + 40, flip=False)
    r.tick(3)
    r.hold_group(m, fx(r, 42 + 76), y0 + SWORD_Y + 40, flip=False)
    r.health(m, 400)
    r.tick(3)
    res["moto-sprites"] = [r.spr(m), r.spr(f)]
    a = r.act("B", 40, (m, f))
    res["moto-front"] = a
    r.want(a["took"][m] == 0, "moto: the body took %d through its front", a["took"][m])
    r.want(a["took"][f] == 0, "moto: the front took %d from a plain beam", a["took"][f])
    r.want(a["el"]["hides"] >= 1 and a["last"] == f, "moto: the front hid nothing: %r", a)
    r.want(a["isft"][f] >= 1 and a["el"]["turned"] >= 1, "moto: the front did not answer: %r", a)
    r.tick(40)
    # its back toward him (X_FLIP: its front behind it): the body's near edge 42 sub-pixels in front of him
    r.hold(m, fx(r, 42 + 28), y0 + SWORD_Y + 40, flip=True)
    r.tick(3)
    r.hold_group(m, fx(r, 42 + 28), y0 + SWORD_Y + 40, flip=True)
    r.tick(3)
    res["moto-sprites-back"] = [r.spr(m), r.spr(f)]
    a = r.act("B", 40, (m, f))
    res["moto-back"] = a
    r.want(a["took"][m] > 0, "moto: its back toward him, the body took nothing: %r", a)


def step_arachnus(r, res):
    r.clear()
    r.weapon(W_DURANDAL)
    r.turn(True)
    y0 = r.here[1]
    s = spawn_group(r, ARACHNUS)
    g = r.group(s)
    sh = [q for q in g if q["id"] == SHELL]
    r.want(len(sh) == 1, "arachnus: no shell made: %r", g)
    if not sh:
        return
    shell = sh[0]["slot"]
    res["arachnus-made"] = g
    # Arachnus faces right (its init's X_FLIP) and its shell is on its back: standing to his right, the shell is
    # nearest him. The shell's near edge 32 sub-pixels in front of him; its body's middle at the sword's height.
    back = sh[0]["x"] - sh[0]["box"][0]
    r.hold_group(s, fx(r, 32 + back), y0 + SWORD_Y + 64, flip=True)
    r.health(s, 400)
    r.tick(3)
    res["arachnus-sprites"] = [r.spr(s), r.spr(shell)]
    a = r.act("B", 40, (s, shell))
    res["arachnus-back"] = a
    r.want(a["took"][s] == 0, "arachnus: the body took %d through its shell", a["took"][s])
    r.want(a["el"]["hides"] >= 1 and a["last"] == shell, "arachnus: the shell hid nothing: %r", a)
    r.want(a["isft"][shell] >= 1, "arachnus: the shell did not answer: %r", a)
    r.tick(40)
    # its front toward him: he turns left, Arachnus to his left still facing right (its body's far reach nearest him)
    body = r.spr(s)
    reach = body["box"][1] - body["x"]
    r.turn(False)
    r.hold_group(s, fx(r, 32 + reach), y0 + SWORD_Y + 64, flip=True)
    r.tick(3)
    res["arachnus-sprites-front"] = [r.spr(s), r.spr(shell)]
    a = r.act("B", 40, (s,))
    res["arachnus-front"] = a
    r.want(a["took"][s] > 0, "arachnus: its front toward him, it took nothing: %r", a)
    r.turn(True)


def stabilizer(r, sid, tag, edge):
    """A stabilizer `sid` to his right, held with its parasite's middle at the heavy blade's height and the edge that
    `edge(fan, parasite)` picks 52 sub-pixels in front of him. Returns (fan, parasite) slots."""
    r.clear()
    y0 = r.here[1]
    s = spawn_group(r, sid)
    g = r.group(s)
    ps = [q for q in g if q["id"] == PARASITE]
    r.want(len(ps) == 1, "%s: no parasite made: %r", tag, g)
    if len(ps) != 1:
        return None, None
    fan, par = next(q for q in g if q["slot"] == s), ps[0]
    mid = (par["box"][2] + par["box"][3]) // 2 - fan["y"]
    r.hold_group(s, fx(r, 52 + fan["x"] - edge(fan, par)), y0 + HEAVY_Y - mid)
    r.tick(3)
    return s, par["slot"]


def step_stab(r, res):
    r.weapon(W_CLAIMH)
    r.turn(True)
    near = (lambda f, q: min(f["box"][0], q["box"][0]))
    for sid, tag, hidden in ((STAB_R, "stabfan", True), (STAB_L, "stabopen", False), (STAB_D, "stabdown", True)):
        s, p = stabilizer(r, sid, tag, near)
        if s is None:
            continue
        res[tag + "-sprites"] = r.group(s)
        r.health(p, 400)
        t = r.t
        t.write(REC_CHG, 8, t.read(REC_CHG, 8) | 1)        # lane C: his charged swing (the item), B held, let go
        a = r.act("B", 120, (p,), hold_keys=70)
        res[tag] = a
        if hidden:
            r.want(a["took"][p] == 0, "%s: the parasite took %d through the stabilizer", tag, a["took"][p])
            r.want(a["el"]["hides"] >= 1, "%s: nothing hid it: %r", tag, a)
        else:
            r.want(a["took"][p] > 0, "%s: the parasite in the opening took nothing: %r", tag, a)
        r.tick(20)


def beam_and_hornoad(r, lead, draw=None, beam=True):
    """A Hornoad (weak to the plain beam) to his right at the sword's height and, if beam, Nettori's plasma beam
    before it, the beam's near edge 32 sub-pixels in front of him and `lead` sub-pixels before the Hornoad's."""
    r.clear()
    y0 = r.here[1]
    h = spawn_group(r, HORNOAD, 12)
    hs = r.spr(h)
    near, top = hs["box"][0] - hs["x"], hs["box"][2] - hs["y"]
    # its top 38 sub-pixels above the sword's middle: the 64 tall Hornoad's part in each of Durandal's boxes lies within
    # the beam's 56 (the beam at the sword's middle), so that only the beam decides
    hy = y0 + SWORD_Y - 38 - top
    r.hold(h, fx(r, 32 + lead - near), hy, draw=draw)
    b = None
    if beam:
        b = r.put(PLASMA, y0 + SWORD_Y, fx(r, 32), secondary=True)
        r.hold(b, fx(r, 32), y0 + SWORD_Y)
        r.tick(3)
        bs = r.spr(b)
        r.hold(b, fx(r, 32 + bs["x"] - bs["box"][0]), y0 + SWORD_Y)
    r.health(h, 400)
    r.tick(3)
    return h, b


def step_plasma(r, res):
    r.turn(True)
    for w, keys, tag in ((W_DURANDAL, "B", "sword"), (None, "UP+B", "spear")):
        if w is not None:
            r.weapon(w)
        else:
            r.t.write(R_RED, 8, SOUL_SPEAR)
            r.t.write(CMB + 5, 8, SOUL_SPEAR)
        h, b = beam_and_hornoad(r, 40)
        res["plasma-%s-sprites" % tag] = [r.spr(h), r.spr(b)]
        a = r.act(keys, 50, (h,))
        res["plasma-" + tag] = a
        r.want(a["took"][h] == 0, "plasma: the Hornoad took %d through the beam (%s)", a["took"][h], tag)
        r.want(a["el"]["hides"] >= 1, "plasma: the beam hid nothing (%s): %r", tag, a)
        for k in range(6):
            r.t.write(SPEAR0 + 0x18 * k, 8, 0)
        r.tick(30)
        h, _ = beam_and_hornoad(r, 40, beam=False)
        a = r.act(keys, 50, (h,))
        res["plasma-%s-none" % tag] = a
        r.want(a["took"][h] > 0, "plasma: with no beam the Hornoad took nothing (%s): %r", tag, a)
        for k in range(6):
            r.t.write(SPEAR0 + 0x18 * k, 8, 0)
        r.tick(30)


def step_order(r, res):
    r.weapon(W_DURANDAL)
    r.turn(True)
    for draw, hidden in ((6, True), (2, False)):
        h, b = beam_and_hornoad(r, 12, draw=draw)
        res["order-%d-sprites" % draw] = [r.spr(h), r.spr(b)]
        a = r.act("B", 40, (h,))
        res["order-%d" % draw] = a
        if hidden:
            r.want(a["took"][h] == 0, "order: drawn behind the beam (6), within a step, the Hornoad took %d",
                   a["took"][h])
        else:
            r.want(a["took"][h] > 0, "order: drawn in front of the beam (2), within a step, it took nothing: %r", a)
        r.tick(30)


def step_ripper(r, res):
    t = r.t
    r.turn(True)
    r.clear()
    x, y = r.here
    # Buer's wheels about him, the Ripper where they pass (28 px in front, 20 above his feet: soma_elements' Buer step)
    rp = spawn_group(r, RIPPER, 10)
    r.hold(rp, fx(r, 28 * 4), y - 20 * 4)
    r.tick(3)
    t.write(R_BLUE, 8, BLUE_BUER)
    t.write(GUARD + 1, 8, BLUE_BUER)
    t.write(GUARD, 8, 0)
    r.tick(1)
    a = r.act("R", 160, (rp,))
    res["ripper-buer"] = a
    r.want(a["alive"][rp] and a["lowest"][rp] == 1 and not a["destroyed"][rp], "ripper: Buer's wheels hurt the Ripper: "
           "%r", a)
    r.want(a["el"]["turned"] >= 1, "ripper: the wheels never met the Ripper: %r", a)
    t.keys("R")
    r.tick(3)
    t.keys("none")
    r.tick(10)
    # the Giant Ghost: out with R, then the Ripper put on his body
    t.write(R_BLUE, 8, BLUE_GHOST)
    t.write(GUARD + 1, 8, BLUE_GHOST)
    t.write(GUARD, 8, 0)
    r.hold(rp, fx(r, 60 * 4), y - 12 * 4)
    r.tick(4)
    t.keys("R")
    r.tick(3)
    t.keys("none")
    r.tick(10)
    r.hold(rp, x, y - 12 * 4)
    a = r.act("none", 20, (rp,))
    res["ripper-ghost"] = a
    r.want(a["lowest"][rp] == 0 or a["destroyed"][rp] or not a["alive"][rp], "ripper: his body with the ghost out did "
           "not kill it: %r", a)
    r.want(a["el"]["screws"] == 1, "ripper: his Screw Attack counted %d kills", a["el"]["screws"])
    t.keys("R")
    r.tick(3)
    t.keys("none")
    r.tick(10)
    t.write(R_BLUE, 8, 0)
    t.write(GUARD + 1, 8, 0)
    t.write(GUARD, 8, 0)


SND = 0x030062C0                                    # sound.c: +16 * g group g's header copy, +0xA3 lost
FUSION_GROUPS = 0x080A8CDC                          # mf sMusicTrackDataRom: 8 x 12 B, +0 the group's track RAM


def step_hitsound(r, res):
    """The lead, 2026-11-20: "The sound effect of a sword (like the ice puff) should be on hit, not on kill". Sector 1
    (weak to Sword): Durandal (Slash) on a Hornoad with 400 health: the hit has index 1 (Slash's), Aria's song for it
    (entry 1 of its hit sounds: 158) starts on the frame of the hit on Fusion's group 4 (Aria's player 3) and plays on,
    and the Hornoad lives."""
    t = r.t
    with open(C.rom("fusion"), "rb") as fh:
        fr = fh.read()
    track = struct.unpack_from("<I", fr, FUSION_GROUPS - 0x08000000 + 12 * 4)[0]
    copy = SND + 16 * 4
    r.weapon(W_DURANDAL)
    r.turn(True)
    h, _ = beam_and_hornoad(r, 40, beam=False)
    a0, lost0 = t.read(EL + 0x16, 8), t.read(SND + 0xA3, 8)
    hp0 = t.read(SPRITES + h * 0x38 + 0x14, 16)
    rows = []
    t.keys("B")
    for f in range(40):
        if f == 3:
            t.keys("none")
        r.tick()
        rows.append({"f": f, "hp": t.read(SPRITES + h * 0x38 + 0x14, 16), "asks": (t.read(EL + 0x16, 8) - a0) & 0xFF,
                     "asked": t.read(EL + 0x14, 16),
                     "mine": t.read(track + 0x10, 32) == copy and bool(t.read(track, 8) & 2)})
    hit = next((x for x in rows if x["hp"] != hp0), None)
    res["hitsound"] = {"hit": hit, "lost": (t.read(SND + 0xA3, 8) - lost0) & 0xFF,
                       "mine": [x["f"] for x in rows if x["mine"]]}
    r.want(hit is not None and hit["hp"] > 0, "hitsound: no hit that leaves the Hornoad alive: %r", res["hitsound"])
    if hit is None:
        return
    want = r.A.song(1)
    r.want(hit["asked"] == want and hit["asks"] == 1, "hitsound: the hit asked for song %d (%d asks), Aria's of index "
           "1 is %d", hit["asked"], hit["asks"], want)
    playing = [x for x in rows[hit["f"]:hit["f"] + 10] if x["mine"]]
    r.want(len(playing) == 10, "hitsound: song %d did not play on group 4 for the 10 frames from the hit: %r", want,
           res["hitsound"])


def session(img, out, want, base):
    p = Play(img, out, "tmp-shells")
    t = p.t
    r = Shells(p, base, want, out)
    res = {}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        for w in USED:
            block[0x58 + w] = 1
        want(p.put_record(bytes(block), 300, 400) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        for _ in range(60):
            r.hold_him()
            t.run(1)
        r.here = (t.read(0x0300125A, 16), t.read(0x0300125C, 16))
        r.right = bool(t.read(0x03001256, 16) & 0x10)
        res["here"] = r.here
        res["right"] = r.right
        for st in (step_moto, step_arachnus, step_stab, step_plasma, step_order, step_ripper, step_hitsound):
            try:
                st(r, res)
            except Exception as ex:  # noqa: BLE001
                want(False, "%s stopped: %r", st.__name__, ex)
        r.clear()
    except Exception as ex:  # noqa: BLE001
        want(False, "the session stopped: %r", ex)
    finally:
        t.close()
    return res


def soma_shells(check="soma-shells", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SHELLS_MUTATE", "")
    name = check + ("-mut-" + mut if mut else "")
    defines = {"SOMA_EL_TEST": 1}
    if mut in MUTS:
        defines[MUTS[mut]] = 1
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defines, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res.update(session(img, out, want, base))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-shells": soma_shells,
          "soma-shells-mars-demo": lambda: soma_shells("soma-shells-mars-demo", "mars-demo")}
