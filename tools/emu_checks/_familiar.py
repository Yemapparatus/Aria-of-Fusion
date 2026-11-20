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
