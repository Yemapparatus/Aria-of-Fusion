"""The element hit graphics (docs/design/m8-soma-mode.md 63; the lead, 2026-11-19: Rahab's Sword's ice puff, each
element its own graphic).

soma-fixes-1119f  The playtest image (as soma-fixes-1118 builds it). One tracer session on a blank chip: New as SOMA,
  Mina's question, Yes, the station, Sector 2 room 46 where he arrives, facing right; a Hornoad held at his chest
  (soma-fixes-1119b's element step), its health kept up. Round 5 (m11-soma-elements.md): moved from Main Deck room 8,
  where the station's enemies are now weak to Sword (Aria's rule then gives every Slash weapon Slash's effect); in Sector
  2 (weak to Fire) the index Aria's rule gives each weapon below is the weapon's own, as the step reads it.
  fx      For each element weapon (Aria's Laevatain 13 flame, Rahab's Sword 11 ice, Vjaya 16 thunder, Kaladbolg 15
          dark, Mystletain 10 holy) and two without one (the Knife 0, the Broadsword 18: the plain effect, n 0, Aria's
          for an enemy with no weak element; the lead: "I do want the plain and slash effects") one swing; from the frame the Hornoad's health falls, per frame, the station's OAM
          entries of the effect (palette row 8 + the free sprite graphics slot, tiles in that slot's columns 8-31) are
          compared with what Aria's own data in the ROM gives for that frame (read here, independently of
          src/soma/elemfx.c): the animation of entry n of 0x08526D0C (n by the weapon's elements, cvaos 0x0806B9C8), each
          sprite frame for its duration, its parts' sizes and places from the effect's point (mirrored by its flip), each
          entry's tiles in OBJ VRAM equal to the common sheet's cells, its flips, and the palette row's colours equal to
          Aria's OBJ row (entry n +1; 0x08209A40 + 32 per row from 6). The point is Aria's (cvaos sub_0806B658) from the
          blade's box (weapons.c struct Ws) and the Hornoad's on the hit's frame. Nothing is drawn after the animation.
          The format was measured against Aria in the castle for Slash and Thunder (tools/spikes/soma-mode/elem_fx.py).

Mutations (SOMA_FIXES_MUTATE, each a define of the unit; each must make the check fail):
  fx      SOMA_MUT_NO_ELEMENT_FX: no hit graphic, as before: fx fails.
  plain   SOMA_MUT_NO_PLAIN_FX: element hits only (n 2 or more): fx fails for the Knife and the Broadsword.
"""
import json
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import soma_walker as SW
from .soma_quarantine_bay import build_image
from .soma_fixes_1118 import SPRITES
from .soma_fixes_1119b import door_to, WEAPON, WEAPON_INV, W_WEAPON
from .soma_exp import C_spawn, HORNOAD

import sram_trace as T  # noqa: E402
import verify_roms  # noqa: E402

MUT_DEFINES = {"fx": "SOMA_MUT_NO_ELEMENT_FX", "plain": "SOMA_MUT_NO_PLAIN_FX"}
FX = 0x030066C8                         # elemfx.c struct Efx: two records of 12 B, +0x18 made
WS = 0x03006588                         # weapons.c struct Ws: +0 live, +4 l, r, t, b
B = 0x08000000
HIT_TABLE, FX_SPRITE, SHEET, ROWS = 0x08526D0C, 0x0820ED60, 0x081C15F8, 0x08209A40
WEAPONS = ((13, "flame"), (11, "ice"), (16, "thunder"), (15, "dark"), (10, "holy"), (0, "plain"),
           (18, "plain-heavy"))
SHAPES = {(0, 0): (8, 8), (0, 1): (16, 16), (1, 0): (16, 8), (2, 0): (8, 16)}


class Aria:
    """Aria's effect data, read from the user's ROM (nothing written)."""

    def __init__(self):
        self.r = verify_roms.verified_rom("aria")

    def u8(self, a):
        return self.r[a - B]

    def u16(self, a):
        return struct.unpack_from("<H", self.r, a - B)[0]

    def u32(self, a):
        return struct.unpack_from("<I", self.r, a - B)[0]

    def element(self, weapon):
        el = self.u16(0x08505D3C + 28 * weapon + 0x10) & 0x3F
        if el & 0x20:
            return 6
        for b in range(4, 0, -1):
            if el & (1 << b):
                return b + 1
        return 0

    def anim(self, n):
        an = self.u32(self.u32(FX_SPRITE + 12) + 4 * self.u8(HIT_TABLE + 4 * n))
        return [(self.u8(an + 4 + 4 * i), self.u8(an + 5 + 4 * i)) for i in range(self.u16(an))]

    def parts(self, f):
        fr = self.u32(FX_SPRITE + 4) + 16 * f
        p0 = self.u32(fr + 12)
        out = []
        for i in range(self.u8(fr + 5)):
            p = p0 + 12 * i
            sx = self.u8(p)
            sy = self.u8(p + 1)
            out.append({"x": sx - 256 if sx & 0x80 else sx, "y": sy - 256 if sy & 0x80 else sy, "tx": self.u8(p + 4),
                        "ty": self.u8(p + 5), "w": self.u8(p + 6), "h": self.u8(p + 7), "fl": self.u8(p + 10)})
        return out

    def cell(self, tx, ty):
        o = SHEET - B + ty * 0x200 + tx * 32
        return bytes(self.r[o:o + 32])

    def row(self, n):
        o = ROWS - B + 32 * (self.u8(HIT_TABLE + 4 * n + 1) - 6)
        return bytes(self.r[o:o + 32])


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def entries(t, gslot):
    """The effect's entries in the hardware OAM: palette row 8 + slot, tiles in the slot's columns 8-31."""
    tile0 = 0x200 + 0x40 * (gslot - 1)
    oam = bytes(t.mem(0x07000000, 1024))
    out = []
    for k in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", oam, 8 * k)
        if (a0 >> 8) & 3 == 2 or a2 >> 12 != 7 + gslot:
            continue
        tile = a2 & 0x3FF
        if not tile0 + 8 <= tile < tile0 + 32:
            continue
        w, h = SHAPES.get(((a0 >> 14) & 3, (a1 >> 14) & 3), (0, 0))
        x = a1 & 0x1FF
        tl = [bytes(t.mem(0x06010000 + 32 * (tile + 32 * rr + cc), 32)) for rr in range(h // 8) for cc in range(w // 8)]
        out.append({"x": x - 512 if x >= 240 + 16 else x, "y": (a0 & 0xFF) - 256 if (a0 & 0xFF) >= 160 + 16 else
                    a0 & 0xFF, "w": w, "h": h, "hf": (a1 >> 12) & 1, "vf": (a1 >> 13) & 1, "tile": tile, "tiles": tl})
    return out


def tiles_ok(t, A, e, p):
    """The entry's tiles in OBJ VRAM (2D, 32 a row), as read on its frame, equal the part's cells of the common
    sheet."""
    want = [A.cell(p["tx"] // 8 + cc, p["ty"] // 8 + rr) for rr in range(p["h"] // 8) for cc in range(p["w"] // 8)]
    return e["tiles"] == want


def fx(t, out, want):
    A = Aria()
    r = {}
    t.keys("RIGHT")
    t.run(1)
    t.keys("none")
    t.run(10)
    x, y = t.read(SW.F_X, 16), t.read(SW.F_Y, 16)
    slot = C_spawn(t, HORNOAD, y - 24 * 4, x + 8 * 4)
    want(slot is not None, "fx: no free sprite slot for the Hornoad")
    if slot is None:
        return r
    a = SPRITES + slot * 0x38

    def place(hp=None):
        t.write(a + 4, 16, x + 8 * 4)
        t.write(a + 2, 16, y - 24 * 4)
        t.write(a + 0x26, 8, 8)
        if hp is not None:
            t.write(a + 0x14, 16, hp)
    for _ in range(30):
        place(400)
        t.run(1)
    for w, name in WEAPONS:
        n = A.element(w)
        anim = A.anim(n)
        frames = [f for f, d in anim for _ in range(d)]
        t.write(WEAPON_INV + w, 8, 1)
        t.write(WEAPON, 8, w)
        t.write(W_WEAPON, 8, w)
        for _ in range(40):
            place(400)
            t.run(1)
        made0 = t.read(FX + 0x18, 8)
        t.keys("B")
        hit, rows, prev_hp, box, again = None, [], t.read(a + 0x14, 16), None, None
        for i in range(30 + len(frames) + 10):
            place()
            t.run(1)
            if i == 2:
                t.keys("none")
            hp = t.read(a + 0x14, 16)
            if hit is not None and again is None and hp < prev_hp:
                again = i                           # round 6's batch: a multi-hit weapon's next hit (Vjaya's, 7 on)
            if hit is None and hp < prev_hp:
                hit = i
                ws = bytes(t.mem(WS, 12))           # the box of this frame, the hit's
                box = [s16(struct.unpack_from("<H", ws, 4 + 2 * j)[0]) for j in range(4)]
                sp = bytes(t.mem(a, 0x38))
                hb = [s16(struct.unpack_from("<H", sp, k)[0]) for k in (0xA, 0xC, 0xE, 0x10)]
                spy, spx = y - 24 * 4, x + 8 * 4    # where it was held when the swing met it (its AI moves it after)
                rec = bytes(t.mem(FX, 12))
            prev_hp = hp
            if hit is not None and name == "ice" and i == hit + 8:
                t.shot(os.path.join(out, "fx-ice.png"))     # the puff, its 16 x 16 frame
            if hit is not None:
                g = rec[0xA] if rec[0] else 0
                rows.append({"i": i - hit, "e": entries(t, g) if g else [], "g": g})
        res = {"n": n, "hit": hit, "made": t.read(FX + 0x18, 8) - made0, "frames": len(frames), "again": again}
        if again is not None:
            # round 6's batch (m11-soma-elements.md 16): the weapon hits again (Aria's re-hit wait, as Aria's own swing
            # does) and that hit draws its own effect from the frame after: one hit's effect is compared up to there
            rows = [row for row in rows if row["i"] - 1 < again - hit]
        r[name] = res
        place(400)
        if hit is None or not rows or not rows[0]["g"]:
            want(False, "fx %s: no effect at the hit: %r", name, res)
            continue
        flip, ex, ey, g = rec[2], s16(struct.unpack_from("<H", rec, 4)[0]), s16(struct.unpack_from("<H", rec, 6)[0]), \
            rec[0xA]
        # Aria's point (cvaos sub_0806B658) from the blade's box and the Hornoad's, sub-pixels
        l, rr_, tp, bt = box
        el, er, et, eb = spx + hb[2], spx + hb[3], spy + hb[0], spy + hb[1]
        px = rr_ - (rr_ - el) // 2 if l < el else l + (er - l) // 2
        py = tp + (bt - tp) // 2
        px, py = min(max(px, el), er), min(max(py, et), eb)
        res["point"] = {"unit": [ex, ey], "aria_rule": [px >> 2, py >> 2]}
        want([ex, ey] == [px >> 2, py >> 2], "fx %s: the effect's point %r, Aria's rule %r", name, [ex, ey],
             [px >> 2, py >> 2])
        scroll = (t.read(0x03001228, 16) >> 2, t.read(0x0300122A, 16) >> 2)
        bad = []
        # OAM drawn in a frame reaches the hardware OAM read after the next: the effect shows from the frame after the
        # health falls, with the hit's damage number (Aria's effect and number show on one frame, measured)
        for row in rows:
            k = row["i"] - 1
            if k < 0:
                if row["e"]:
                    bad.append((k, "drawn before the hit's frame"))
                continue
            if k >= len(frames):
                if row["e"]:
                    bad.append((k, "drawn after the animation"))
                continue
            want_parts = A.parts(frames[k])
            got = row["e"]
            if len(got) != len(want_parts):
                bad.append((k, "entries %d, Aria's parts %d" % (len(got), len(want_parts))))
                continue
            for e, p in zip(got, want_parts):
                sx = ex - scroll[0] + (-p["x"] - p["w"] if flip else p["x"])
                sy = ey - scroll[1] + p["y"]
                if (e["w"], e["h"]) != (p["w"], p["h"]) or (e["x"], e["y"]) != (sx, sy) \
                        or e["hf"] != (flip ^ ((p["fl"] >> 1) & 1)) or e["vf"] != (p["fl"] & 1) \
                        or not tiles_ok(t, A, e, p):
                    which = [(c, r_) for r_ in range(16) for c in range(16) if A.cell(c, r_) == e["tiles"][0]][:2]
                    bad.append((k, "entry %r, Aria's part %r at %r; its first tile is cell %r" % (
                        dict(e, tiles=len(e["tiles"])), p, (sx, sy), which)))
        pal = bytes(t.mem(0x05000200 + 32 * (7 + g), 32))
        res.update({"bad": bad[:6], "nbad": len(bad), "palette_aria": pal == A.row(n), "flip": flip})
        want(not bad and res["palette_aria"],
             "fx %s (element %d): the effect is not Aria's on %d frames (palette Aria's: %r): %r", name, n, len(bad),
             res["palette_aria"], bad[:3])
    t.write(a, 16, 0)
    t.write(WEAPON, 8, 0)
    t.write(W_WEAPON, 8, 0)
    t.run(10)
    return r


def session(img, out, want):
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=110)
    P, r = [], {}
    p = AP.Play(t, P)
    try:
        SW.to_station(t, p, P)
        SW.warp(t, 2, door_to(2, 46))
        t.run(30)
        r["room"] = "%d/%d" % (t.read(SW.AREA, 8), t.read(SW.ROOM, 8))
        want(r["room"] == "2/46", "not in Sector 2 room 46: %r", r["room"])
        r["fx"] = fx(t, out, want)
    finally:
        t.close()
    return r


def soma_fixes_1119f(check="soma-fixes-1119f", base="mars"):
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


CHECKS = {"soma-fixes-1119f": soma_fixes_1119f}
