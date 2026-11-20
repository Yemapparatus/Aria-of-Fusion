"""Lane O2d of round 5 (docs/design/m8-soma-souls.md 32-34): a model of Aria's familiars (Imp, Alastor) and Death's
sickles, as read in cvaos (SkillImpUse, SkillAlastorUse, SkillDeathUse and sub_08030238, and the routines they call),
for the soma-souls-imp, -al and -de checks and the spike that compares it with Aria's measured runs
(tools/spikes/soma-souls/familiar_model.py). Every figure is Aria's 16.16 arithmetic; nothing here is ROM bytes (the
sine table is read from the image or ROM it is given).
"""
import math
import struct

SINE_ARIA = 0x080E0368            # cvaos sSineTable (src/soma/symbols.txt sa_aria_sine): 0x400 u16, a quarter sine


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def s32(v):
    v &= 0xFFFFFFFF
    return v - 0x100000000 if v & 0x80000000 else v


def tdiv(a, b):
    """C's integer division (toward zero)."""
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def trunc16(v):
    """Aria's whole pixel of a 16.16 value toward zero (a target's, sub_0806E43C)."""
    return -((-v) >> 16) if v < 0 else v >> 16


def _arctan(i):
    a = -((i * i) >> 14)
    b = ((0xA9 * a) >> 14) + 0x390
    b = ((b * a) >> 14) + 0x91C
    b = ((b * a) >> 14) + 0xFB6
    b = ((b * a) >> 14) + 0x16AA
    b = ((b * a) >> 14) + 0x2081
    b = ((b * a) >> 14) + 0x3651
    b = ((b * a) >> 14) + 0xA2F9
    return s16((i * b) >> 16)


def arctan2(x, y):
    """The GBA BIOS's ArcTan2 (svc 0xA) as the emulator's BIOS computes it (mGBA's high-level BIOS, whose figures are
    the BIOS's polynomial), 0x10000 a turn."""
    if not y:
        return 0 if x >= 0 else 0x8000
    if not x:
        return 0x4000 if y >= 0 else 0xC000
    if y >= 0:
        if x >= 0:
            if x >= y:
                return _arctan(tdiv(y << 14, x)) & 0xFFFF
        elif -x >= y:
            return (_arctan(tdiv(y << 14, x)) + 0x8000) & 0xFFFF
        return (0x4000 - _arctan(tdiv(x << 14, y))) & 0xFFFF
    if x <= 0:
        if -x > -y:
            return (_arctan(tdiv(y << 14, x)) + 0x8000) & 0xFFFF
    elif x >= -y:
        return (_arctan(tdiv(y << 14, x)) + 0x10000) & 0xFFFF
    return (0xC000 - _arctan(tdiv(x << 14, y))) & 0xFFFF


class Arith:
    """Aria's sine (cvaos sub_080009E4) from its table, and the familiars' moves."""

    def __init__(self, img, addr):
        o = addr - 0x08000000
        self.tbl = struct.unpack_from("<1024H", img, o)

    def sine(self, a):
        a = (a + 8) & 0xFFFF
        neg = a & 0x8000
        if neg:
            a -= 0x8000
        if a & 0x4000:
            v = self.tbl[(0x800F - a) >> 4] if (a & 0xFFFFBFF0) else 0x10000
        else:
            v = self.tbl[a >> 4]
        return -v if neg else v

    def toward(self, x, y, tx, ty, shift):
        """sub_0806E43C: (x, y, vx, vy, speed, angle) after a move toward (tx, ty)."""
        dx, dy = (x - tx) >> 16, (y - ty) >> 16
        a = arctan2(s16(trunc16(tx) - s16(x >> 16)), s16(trunc16(ty) - s16(y >> 16)))
        sp = (math.isqrt(dx * dx + dy * dy) << 16) >> shift
        nx = s32(x + (sp >> 8) * (self.sine(a + 0x4000) >> 8))
        ny = s32(y + (sp >> 8) * (self.sine(a) >> 8))
        return nx, ny, nx - x, ny - y, sp, a

    @staticmethod
    def dist(x, y, tx, ty):
        """sub_0806E3F8: the whole-pixel distance (each difference toward 0) << 16."""
        dx = (tx - x) >> 16 if tx - x >= 0 else -((x - tx) >> 16)
        dy = (ty - y) >> 16 if ty - y >= 0 else -((y - ty) >> 16)
        return math.isqrt(dx * dx + dy * dy) << 16

    def turn(self, x, y, tx, ty, head, step):
        """sub_0802D408 with Death's sickle's s16 heading: the heading turned by step toward (tx, ty)."""
        aim = arctan2(s16(trunc16(tx) - s16(x >> 16)), s16(trunc16(ty) - s16(y >> 16)))
        ang = s16(head)
        d = aim - ang
        if d > 0:
            ang = ang + step if d <= 0x7FFF else ang - step
        else:
            ang = ang - step if d >= -0x8000 else ang + step
        return ang & 0xFFFF


def _q8s(v):
    return v >> 8 if v >= 0 else -((-v) >> 8)


def _amul(a, b):
    if not a or not b:
        return 0
    if a == 0x10000:
        return b
    if b == 0x10000:
        return a
    p = _q8s(a) * _q8s(b)
    if p < 0:
        p += 0xFF
    return (p >> 8) << 8


def _ainv(x):
    if x <= 0x400:
        return 0x7FFFFF
    if x == 0x10000:
        return 0x10000
    return tdiv(0x10000, _q8s(x)) << 8


def matrix(ar, rot, scale, mir):
    """Aria's OAM matrix of a turned entity (cvaos sub_0803E058, as blues.c cd_matrix ports it): (pa, pb, pc, pd)."""
    sn, cs, iv = ar.sine(rot), ar.sine(rot + 0x4000), _ainv(scale)
    pa, pb = _q8s(_amul(cs, iv)), _q8s(_amul(sn, iv))
    if mir:
        pa, pb = -pa, -pb
    return [s16(pa), s16(pb), s16(_q8s(_amul(-sn, iv))), s16(_q8s(_amul(cs, iv)))]


def forward(ar, rot, sc):
    """Aria's forward matrix of a turned entity (cvaos sub_0803E968, as blues.c cd_draw_rot ports it): 8.8 of the scale
    times 8.8 of the cosine and sine, exact at the four right angles."""
    rot &= 0xFFFF
    if rot == 0:
        return sc, 0, 0, sc
    if rot == 0x4000:
        return 0, -sc, sc, 0
    if rot == 0x8000:
        return -sc, 0, 0, -sc
    if rot == 0xC000:
        return 0, sc, -sc, 0
    sn, cs = ar.sine(rot), ar.sine(rot + 0x4000)
    return (sc >> 8) * (cs >> 8), ((-sn) >> 8) * (sc >> 8), (sc >> 8) * (sn >> 8), (cs >> 8) * (sc >> 8)


def mid_of(ar, fx, fy, rot, sc, mir, ox, oy):
    """The screen-world pixel of a part's middle (ox, oy about the entity, unmirrored) for a turned entity at 16.16
    (fx, fy): the floor of the place plus the forward matrix times the middle (mirrored: ox negated)."""
    m0, m1, m2, m3 = forward(ar, rot, sc)
    if mir:
        ox = -ox
    return (fx + m0 * ox + m1 * oy) >> 16, (fy + m2 * ox + m3 * oy) >> 16


def station_rand(frames, salt):
    """blues.c fam_rand: soma.c's frame count (u16) and a salt, mixed (reds.c's chance)."""
    h = (((frames & 0xFFFF) + 1) * 0x9E3779B1 + salt * 0x85EBCA77) & 0xFFFFFFFF
    h ^= h >> 15
    h = (h * 0x2C1B3C6D) & 0xFFFFFFFF
    h ^= h >> 12
    return h


IMP_LOOP = 61


def imp_step(ar, s, home, rnd, target=None):
    """One frame of Imp (states 2-6) from s (a dict: state, d, x, y, vx, vy, right, t, tgt, off), his home (16.16) and
    rnd(salt) the frame's chance; target(slot) gives (x, y, alive) of a sprite (16.16) and choose() the nearest slot + 1.
    Returns the new dict (its frame's count t included)."""
    s = dict(s)
    hx, hy = home
    st = s["state"]
    if st == 2:
        if not (rnd(22) & 0xFF):
            s["state"] = 4
        else:
            s["x"], s["y"], s["vx"], s["vy"], sp, s["ang"] = ar.toward(s["x"], s["y"], hx, hy, 5)
            s["right"] = 1 if s["vx"] >= 0 else 0
            if sp <= 0x7FFF:
                s["state"] = 3
    elif st == 3:
        if (rnd(22) & 0xFF) <= 1:
            s["state"] = 4
        else:
            s["d"] = (s["d"] + 1) & 0xFF
            s["vx"] = tdiv(ar.sine(s["d"] << 8), 4)
            s["vy"] = tdiv(ar.sine((s["d"] << 9) + 0xC000), 4)
            s["x"] += s["vx"]
            s["y"] += s["vy"]
            if ar.dist(s["x"], s["y"], hx, hy) > 0x300000:
                s["state"] = 2
    elif st in (4, 5):
        go = True
        if st == 4:
            s["tgt"] = target("choose", s) if target else 0
            if not s["tgt"]:
                s["state"], s["d"], go = 2, 0x80, False
            else:
                s["off"] = -((rnd(23) & 7) + 0x10)
                s["state"] = 5
        if go:
            s["d"] = (s["d"] - 1) & 0xFF
            tx, ty, alive = target(s["tgt"], s) if target else (0, 0, False)
            if not alive or not s["d"]:
                s["state"] = 2
            else:
                s["x"], s["y"], s["vx"], s["vy"], sp, s["ang"] = ar.toward(s["x"], s["y"], tx, ty + (s["off"] << 16), 4)
                s["right"] = 1 if s["vx"] >= 0 else 0
                if sp <= 0x3FFF:
                    s["state"] = 2
    elif st == 6:
        if not s["d"]:
            s["state"] = 0
            return s
        s["d"] -= 1
    if s["state"] != 6:
        s["t"] = s["t"] + 1
    return s


DE_ANIM_END = 25                  # Death's sickle: its animation 0 (26 frames) ends on its 25th count


def de_sickle_step(ar, s, target=None, choose=None):
    """One frame of a Death sickle after its first (states 1-3) from s (st, age, x, y, rot, head, right, sc (0x2000
    steps), spd (0x2000 steps), d, tgt): sub_08030238's cases 1-3, Aria's arithmetic. target(t) gives (x, y, alive) of
    a target (16.16), choose(s) the nearest one (slot + 1, 0 none) from the sickle's whole pixel. The caller decides
    whether it left the screen."""
    s = dict(s)
    spin = 0x900 if s["right"] else -0x900
    st = s["st"]
    if st == 1:
        s["age"] += 1
        if s["sc"] * 0x2000 <= 0xFFFF:
            s["sc"] += 1
        s["rot"] = (s["rot"] + spin) & 0xFFFF
        if s["age"] == DE_ANIM_END:
            s["tgt"] = choose(s) if choose else 0
            s["st"] = 2 if s["tgt"] else 3
            s["d"] = 0x40
        return s
    if s["spd"] * 0x2000 <= 0x1FFFF:
        s["spd"] += 1
    sp = s["spd"] * 0x2000
    if st == 2:
        tx, ty, alive = target(s["tgt"]) if target else (0, 0, False)
        s["head"] = ar.turn(s["x"], s["y"], tx, ty, s["head"], 0x555)
    else:
        s["head"] = (s["head"] + ((spin + 0xF if spin < 0 else spin) >> 4)) & 0xFFFF
    s["rot"] = (s["rot"] + spin) & 0xFFFF
    vx = (ar.sine(s16(s["head"]) + 0x4000) >> 8) * (sp >> 8)
    vy = (ar.sine(s16(s["head"])) >> 8) * (sp >> 8)
    s["x"] = s32(s["x"] + min(vx, 0x80000))
    s["y"] = s32(s["y"] + min(vy, 0x80000))
    if st == 2:
        s["d"] = (s["d"] - 1) & 0xFF
        _, _, alive = target(s["tgt"]) if target else (0, 0, False)
        if not alive or not s["d"]:
            s["st"] = 3
    return s


def de_off(x, y):
    """sub_0806D128(e, 1): a whole pixel (on the screen) more than 16 px off the screen."""
    return x < -16 or x > 256 or y < -16 or y > 176


def de_new(ar, x, y, r16, right):
    """A sickle made at whole pixel (x, y) with Aria's draws (its angle and heading r16, its flip), after its first
    frame (states 0 and 1)."""
    spin = 0x900 if right else -0x900
    return {"st": 1, "age": 0, "x": x << 16, "y": y << 16, "rot": (r16 + spin) & 0xFFFF, "head": r16 & 0xFFFF,
            "right": 1 if right else 0, "sc": 1, "spd": 0, "d": 0, "tgt": 0}


def al_box(ar, rot):
    """Alastor's box middle about it, whole px (SkillAlastorUse's end, state 5): 16 px along rot - 0x4000, each toward
    0; Aria's mirrored box (its flip negates x, sub_080415A8 mirrors it back) lands at the same place."""
    a = (rot - 0x4000) & 0xFFFF
    c = ar.sine(s16(a) + 0x4000) << 4
    sn = ar.sine(s16(a)) << 4
    return trunc16(c), trunc16(sn)


def al_step(ar, s, home, rnd, target=None):
    """One frame of Alastor (states 1-6) from s (state, d, x, y, vx, vy, rot, spin, scale, right, tgt, off, boxon, bx,
    by); returns the new dict (state 0: deleted)."""
    s = dict(s)
    hx, hy = home
    st = s["state"]
    if st == 1:
        s["rot"] = (s["rot"] + s["spin"]) & 0xFFFF
        if s["scale"] > 0xFFFF:
            s["state"] = 2
        else:
            s["scale"] += 0x1000
    elif st == 2:
        s["boxon"] = 0
        if not (rnd(22) & 0x7F):
            s["state"] = 4
        else:
            s["x"], s["y"], s["vx"], s["vy"], sp, s["ang"] = ar.toward(s["x"], s["y"], hx, hy, 5)
            s["d"] = (s["d"] + 1) & 0xFF
            v = ar.sine(s["d"] << 9)
            v = (v + 0x1FF) >> 9 if v < 0 else v >> 9
            r2 = s["rot"] + v
            if s["vx"] >= 0:
                if not s16(r2) > 0x1FFF:
                    r2 += s["vx"] >> 8
            elif not s16(r2) <= -0x2000:
                r2 += (s["vx"] + 0xFF) >> 8
            s["rot"] = r2 & 0xFFFF
            if sp <= 0x7FFF:
                s["state"] = 3
    elif st == 3:
        s["boxon"] = 0
        if (rnd(22) & 0x7F) <= 1:
            s["state"] = 4
        else:
            s["d"] = (s["d"] + 1) & 0xFF
            s["vy"] = tdiv(ar.sine((s["d"] << 8) + 0x4000), 4)
            s["vx"] = tdiv(s["vx"] * 63, 64)
            s["vx"] = min(s["vx"], 0x20000)
            s["vy"] = min(s["vy"], 0x20000)
            s["x"] += s["vx"]
            s["y"] += s["vy"]
            if ar.dist(s["x"], s["y"], hx, hy) > 0x300000:
                s["state"] = 2
    elif st in (4, 5):
        go = True
        if st == 4:
            s["tgt"] = target("choose", s) if target else 0
            if not s["tgt"]:
                s["state"], s["d"], go = 2, 0x80, False
            else:
                s["off"] = -(rnd(23) & 0xF)
                s["state"] = 5
        if go:
            s["boxon"] = 1
            s["d"] = (s["d"] - 1) & 0xFF
            tx, ty, alive = target(s["tgt"], s) if target else (0, 0, False)
            if not alive or not s["d"]:
                s["state"] = 2
            else:
                s["x"], s["y"], s["vx"], s["vy"], sp, s["ang"] = ar.toward(s["x"], s["y"], tx, ty + (s["off"] << 16), 5)
                v = s["vx"]
                v = (v + 0x3F) >> 6 if v < 0 else v >> 6
                s["rot"] = (s["rot"] + v + (s["spin"] << 2)) & 0xFFFF
                if sp <= 0x1FFF:
                    s["state"] = 2
    elif st == 6:
        s["rot"] = (s["rot"] + (s["spin"] << 4)) & 0xFFFF
        if s["scale"] <= 0:
            s["state"] = 0
            return s
        s["scale"] -= 0x1000
    if s["state"] == 5:
        s["bx"], s["by"] = al_box(ar, s["rot"])
    return s
