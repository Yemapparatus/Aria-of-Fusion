"""Round 5, the blue souls' lane (docs/design/m8-soma-souls.md 22): Bone Pillar, "Radiates flame", on the station.
src/soma/blues.c ("Bone Pillar" and the companion drawer) and its hooks in combat.c (guard_step, sc_draw, sc_transfer)
and souls.c (Final Guard's pose, struct Dk +4).

soma-souls-bp  vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA, Bone Pillar (blue soul 10) owned and equipped in Aria's player block, his record written from it, a hand-over
  to s1-save-room and the walk to Sector 1 room 21 (he faces left, as in Aria's measurement). The room's sprite parked
  away, Fusion's invincibility timer held.
  H  R held 50 frames (RIGHT held too on frames 10-19). Aria (tools/spikes/soma-souls/blue_soul.py 10 --plan
     "R:70,none:20", the castle's 00-00 facing left, build/soma-combat/blue-10H/): held on his feet, state 10 and
     animation 53 (Final Guard's pose), 1 MP every 2 frames from frame 1; the pillar 16 px in front of his whole pixel,
     28 over his feet, its frame 0, mirrored facing left; a flame from the pillar every 5 frames from the press, 25
     frames each, by turns of Catoblepas's table, on the measured paths below (75 places, three turns x 25 frames),
     its animation 0, box (-10, -10, 20, 20). Here: G.on 1 and his pose (struct Dk +4 = 2, animation 53) from the press
     frame; he does not move or turn with RIGHT held; MP down on frames 1, 3, 5 ...; on frames 2-49 its OAM entries in
     its slot's row are exactly the pillar's and each live flame's parts (frame by Aria's animation 0 at its age, read
     from the image; mirrored; a 32-tall part as halves) at the places of the frame before: the pillar's, and each
     flame's the pillar's plus Aria's measured offset for its turn and age (floored, as both games place a sprite); its
     tiles the sheet's cells and its row Aria's colours.
  F  The room's sprite held 30 px in front of him and 30 px up (in the flames' path) with R held 40 frames: hit by the
     flames once every 16 frames at most (Aria's wait 15), each hit Aria's guardian worth for base 20 through the unit's
     scale.
  O  R let go: G.on 0, his pose gone (struct Dk +4 0), the pillar and every flame gone at once (no entry in its row).
soma-souls-bp-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_BP_MUTATE), each must make the check fail:
  none      BLUES_MUT_NONE: the companions not built, R calls nothing (H fails).
  nopose    BLUES_MUT_BP_NOPOSE: he is not put in Final Guard's pose (H fails: animation, he turns).
  harmless  BLUES_MUT_BP_HARMLESS: the flames hurt nothing (F fails).
"""
import json
import os
import struct

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, ENEMY, F_X, F_Y, INVINC, SAVE_ROOM, TO_ROOM21, ROOM21
from . import frontend_common as F
from .soma_souls_sk import Sprite, oam, snd, songs, SND_STARTED, BLUE_INV, BLUE, G_ON, G_BLUE, S_MP, BG1X, BG1Y, BAL, W_FRAC, K
import layout  # noqa: E402

BONE_PILLAR = 10
S_X, S_Y = 0x03006004, 0x03006008  # soma.c's state: his place, 1/1024 px
ANIM = 0x03006070                 # soma_gfx.c struct Anim +0: the animation drawn
DK_ON = 0x030065DC                # souls.c struct Dk +4: 2 Final Guard's pose
DIR = 0x03001244 + 0x12           # Fusion's samus direction (his facing)
CD = 0x03006C00                   # blues.c struct Cd: +0 kind, +2 slot
BP = 0x03006C16                   # blues.c struct Bp: +0 state, +4 s16 pillar x, +6 s16 pillar y (world px)
A_SPRITE, A_SHEET, A_PAL = 0x082362B8, 0x081DC94C, 0x0820B50C   # vanilla Aria: its sprite, tiles, colours
BP_BASE, BP_EVERY, BP_LIFE = 20, 5, 25
MUT_DEFINES = {"none": "BLUES_MUT_NONE", "nopose": "BLUES_MUT_BP_NOPOSE", "harmless": "BLUES_MUT_BP_HARMLESS"}

# Aria, measured (blue_soul.py 10, build/soma-combat/blue-10H/): each flame's place less the pillar's, facing left, for
# its age 0-24, by its turn of the table (the flames made on frames 0, 5 and 10 of the run). Positions only.
FLAME_PATHS = {
    0: [(-1.516, 1.156), (-3.047, 2.219), (-4.594, 3.188), (-6.156, 4.062), (-7.734, 4.844), (-9.328, 5.531),
        (-10.938, 6.125), (-12.562, 6.625), (-14.203, 7.031), (-15.859, 7.344), (-17.531, 7.562), (-19.219, 7.688),
        (-20.922, 7.719), (-22.641, 7.656), (-24.375, 7.5), (-26.125, 7.25), (-27.891, 6.906), (-29.672, 6.469),
        (-31.469, 5.938), (-33.281, 5.312), (-35.109, 4.594), (-36.953, 3.781), (-38.812, 2.875), (-40.688, 1.875),
        (-42.578, 0.781)],
    1: [(-1.516, 1.031), (-3.047, 1.969), (-4.594, 2.812), (-6.156, 3.562), (-7.734, 4.219), (-9.328, 4.781),
        (-10.938, 5.25), (-12.562, 5.625), (-14.203, 5.906), (-15.859, 6.094), (-17.531, 6.188), (-19.219, 6.188),
        (-20.922, 6.094), (-22.641, 5.906), (-24.375, 5.625), (-26.125, 5.25), (-27.891, 4.781), (-29.672, 4.219),
        (-31.469, 3.562), (-33.281, 2.812), (-35.109, 1.969), (-36.953, 1.031), (-38.812, 0.0), (-40.688, -1.125),
        (-42.578, -2.344)],
    2: [(-1.516, 1.281), (-3.047, 2.469), (-4.594, 3.562), (-6.156, 4.562), (-7.734, 5.469), (-9.328, 6.281),
        (-10.938, 7.0), (-12.562, 7.625), (-14.203, 8.156), (-15.859, 8.594), (-17.531, 8.938), (-19.219, 9.188),
        (-20.922, 9.344), (-22.641, 9.406), (-24.375, 9.375), (-26.125, 9.25), (-27.891, 9.031), (-29.672, 8.719),
        (-31.469, 8.312), (-33.281, 7.812), (-35.109, 7.219), (-36.953, 6.531), (-38.812, 5.75), (-40.688, 4.875),
        (-42.578, 3.906)],
}


class BSprite(Sprite):
    """Aria's Bone Pillar sprite, read from the image."""

    def __init__(self, img, delta):
        self.b, self.d = img, delta
        self.frames = self.u32(A_SPRITE + delta + 4)
        self.anims = self.u32(A_SPRITE + delta + 12)

    def parts_fl(self, f):
        """Frame f's parts with Aria's flips (+10: bit 0 vertical, bit 1 horizontal)."""
        fr = self.frames + 16 * f
        n, pp = self.b[fr + 5 - 0x08000000], self.u32(fr + 12)
        out = []
        for i in range(n):
            q = pp + 12 * i - 0x08000000
            x, y = struct.unpack_from("<bb", self.b, q)
            out.append((x, y, self.b[q + 4], self.b[q + 5], self.b[q + 6], self.b[q + 7], self.b[q + 10]))
        return out


def rects(spr, fr, x0, y0, mirror=True):
    """The station's entries for Aria's frame fr at (x0, y0) on screen, mirrored: (x, y, w, h, sheet x, sheet y)."""
    out = []
    for x, y, sx, sy, w, h, fl in spr.parts_fl(fr):
        xx = x0 - (x + w) if mirror else x0 + x
        if h == 32:
            vf = fl & 1
            out += [(xx, y0 + y, w, 16, sx, sy + (16 if vf else 0)), (xx, y0 + y + 16, w, 16, sx, sy + (0 if vf else 16))]
        else:
            out.append((xx, y0 + y, w, h, sx, sy))
    return out


def session(img_path, out, want, delta):
    img = open(img_path, "rb").read()
    spr = BSprite(img, delta)
    flame_seq = spr.anim(0)
    p = Play(img_path, out, "tmp-bp")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        inv = V.ARIA_PLAYER + BLUE_INV + (BONE_PILLAR - 1) // 2
        t.write(inv, 8, t.read(inv, 8) | (1 << (4 * ((BONE_PILLAR - 1) & 1))))
        t.write(V.ARIA_PLAYER + BLUE, 8, BONE_PILLAR)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "not in room 21 (room %d)", t.read(F.F_ROOM, 8))
        r["blue"] = t.read(G_BLUE, 8)
        want(r["blue"] == BONE_PILLAR, "the unit read blue soul %d", r["blue"])
        t.write(ENEMY + 0x14, 16, 2000)

        def park():
            t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
            t.write(ENEMY + 2, 16, t.read(F_Y, 16))
            t.write(INVINC, 8, 40)
        for _ in range(20):
            park()
            t.run(1)
        # H: R held 50 frames (RIGHT too on frames 10-19)
        mp0, x_start, dir0 = t.read(S_MP, 16), t.read(S_X, 32), t.read(DIR, 16)
        n0 = t.read(SND_STARTED, 16)
        rows = []
        for f in range(50):
            park()
            t.keys("R+RIGHT" if 10 <= f < 20 else "R")
            t.run(1)
            ents, _ = oam(t)
            bgx, bgy = t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2
            rows.append({"f": f, "on": t.read(G_ON, 8), "dk": t.read(DK_ON, 8), "anim": t.read(ANIM, 8),
                         "mp": t.read(S_MP, 16), "x": t.read(S_X, 32), "dir": t.read(DIR, 16),
                         "state": t.read(BP, 8), "slot": t.read(CD + 2, 8),
                         "pil": struct.unpack("<hh", bytes(t.mem(BP + 4, 4))), "bg": (bgx, bgy), "ents": ents,
                         "snd": snd(t)})
        r["songs"] = songs(rows, n0)
        want([x for x in r["songs"] if x[1] == 0x91] == [(0, 0x91), (25, 0x91)],
             "H: Aria's 0x91 not with the first of each five flames (frames 0, 25): %r", r["songs"])
        slot = rows[-1]["slot"]
        r["slot"] = slot
        want(slot, "no free sprite graphics slot found for its pictures")
        row = 8 + slot - 1 if slot else -1
        r["on"] = [x["on"] for x in rows]
        r["pose"] = [(x["dk"], x["anim"]) for x in rows]
        want(all(x["on"] == 1 and x["state"] == 1 for x in rows), "H: not out on every frame held (%r)", r["on"])
        want(all(x["dk"] == 2 for x in rows) and all(x["anim"] == 53 for x in rows[1:]),
             "H: not Final Guard's pose (struct Dk +4, animation): %r", r["pose"][:12])
        r["moved"] = [x["x"] - x_start for x in rows if x["x"] != x_start][:3]
        r["turned"] = [x["f"] for x in rows if x["dir"] != dir0][:3]
        want(not r["moved"] and not r["turned"], "H: he moved %r or turned on frames %r with RIGHT held", r["moved"],
             r["turned"])
        drops = [x["f"] for i, x in enumerate(rows) if x["mp"] < (rows[i - 1]["mp"] if i else mp0)]
        r["mp_drops"] = drops
        want(drops[:10] == list(range(1, 20, 2)), "H: MP fell on frames %r (1, 3, 5 ... expected)", drops[:12])
        bad, shown = [], 0
        for x in rows[2:50]:
            prev = rows[x["f"] - 1]
            pf = prev["f"]
            px, py = prev["pil"]
            bgx, bgy = prev["bg"]
            exp = rects(spr, 0, px - bgx, py - bgy)
            for k in range(0, pf + 1, BP_EVERY):
                age = pf - k
                if age >= BP_LIFE:
                    continue
                dx, dy = FLAME_PATHS[(k // BP_EVERY) % 3][age]
                fx, fy = int((px * 1000 + round(dx * 1000)) // 1000), int((py * 1000 + round(dy * 1000)) // 1000)
                exp += rects(spr, flame_seq[age] if age < len(flame_seq) else flame_seq[-1], fx - bgx, fy - bgy)
            exp = sorted(e[:4] for e in exp if -64 < e[0] < 240 and -64 < e[1] < 160)
            got = sorted((e["x"], e["y"], e["w"], e["h"]) for e in x["ents"] if e["row"] == row)
            shown = max(shown, len(got))
            if got != exp:
                bad.append((x["f"], got, exp))
        r["oam_bad"] = bad[:2]
        r["most_entries"] = shown
        want(not bad, "H: on %d frames its entries are not the pillar's and the flames' (first %r)", len(bad), bad[:1])
        # its tiles and colours, from the last frame's entries
        last = rows[-1]
        ents, _ = oam(t)
        mine = [e for e in ents if e["row"] == row]
        cells = {}
        px, py = last["pil"]
        bgx, bgy = last["bg"]
        allexp = rects(spr, 0, px - bgx, py - bgy)
        for k in range(0, last["f"] + 1, BP_EVERY):
            age = last["f"] - k
            if age < BP_LIFE:
                dx, dy = FLAME_PATHS[(k // BP_EVERY) % 3][age]
                fx, fy = int((px * 1000 + round(dx * 1000)) // 1000), int((py * 1000 + round(dy * 1000)) // 1000)
                allexp += rects(spr, flame_seq[min(age, len(flame_seq) - 1)], fx - bgx, fy - bgy)
        tiles_bad = 0
        for e in mine:
            m = [w for w in allexp if w[:4] == (e["x"], e["y"], e["w"], e["h"])]
            if not m:
                continue
            sx, sy = m[0][4], m[0][5]
            for rr in range(e["h"] // 8):
                for cc in range(e["w"] // 8):
                    got = bytes(t.mem(0x06010000 + (e["tile"] + 32 * rr + cc) * 32, 32))
                    a = A_SHEET + delta + ((sy // 8 + rr) * 16 + sx // 8 + cc) * 32 - 0x08000000
                    if got != img[a:a + 32]:
                        cells[(sx, sy)] = cells.get((sx, sy), 0) + 1
                        tiles_bad += 1
        r["tiles_bad"] = tiles_bad
        want(mine and tiles_bad == 0, "H: %d of its tiles are not the sheet's cells (%r)", tiles_bad, cells)
        pal = bytes(t.mem(0x05000200 + 32 * row, 32)) if slot else b""
        a = A_PAL + delta - 0x08000000
        want(pal == img[a:a + 32], "H: its row %d does not hold its colours", row)
        # F: the room's sprite in the flames' path
        t.keys("none")
        t.run(2)
        for _ in range(6):
            park()
            t.run(1)
        intl = t.read(BAL + 6, 16)
        frac0 = t.read(W_FRAC + 1, 8)
        hits0, dealt0 = t.read(BAL + 0x0A, 8), t.read(BAL + 8, 16)
        hist = []
        for f in range(40):
            px, py = t.read(F_X, 16), t.read(F_Y, 16)
            top, bot = struct.unpack("<hh", bytes(t.mem(ENEMY + 0x0A, 4)))
            left, right = struct.unpack("<hh", bytes(t.mem(ENEMY + 0x0E, 4)))
            t.write(ENEMY + 4, 16, (px - 30 * 4 - (left + right) // 2) & 0xFFFF)
            t.write(ENEMY + 2, 16, (py - 30 * 4 - (top + bot) // 2) & 0xFFFF)
            t.write(INVINC, 8, 40)
            t.keys("R")
            t.run(1)
            hist.append((f, t.read(BAL + 0x0A, 8) - hits0, t.read(BAL + 8, 16) - dealt0))
        hit_frames = [h[0] for i, h in enumerate(hist) if h[1] > (hist[i - 1][1] if i else 0)]
        r["hit_frames"] = hit_frames
        r["hits"], r["dealt"] = hist[-1][1], hist[-1][2]
        worth = BP_BASE + (BP_BASE >> 3) * (intl >> 1)
        r["worth"] = worth
        want(len(hit_frames) >= 2 and all(b - a >= 16 for a, b in zip(hit_frames, hit_frames[1:])),
             "F: the flames hit the sprite on frames %r (twice or more, 16 frames apart at least)", hit_frames)
        want(r["dealt"] == (worth * r["hits"] + frac0) // K, "F: %d hits dealt %d, not Aria's guardian worth %d (INT %d) "
             "each through the scale (%d)", r["hits"], r["dealt"], worth, intl, (worth * r["hits"] + frac0) // K)
        t.shot(os.path.join(out, "F.png"))
        # O: R let go
        t.keys("none")
        gone = []
        for f in range(4):
            park()
            t.run(1)
            ents, _ = oam(t)
            gone.append((t.read(G_ON, 8), t.read(DK_ON, 8), t.read(BP, 8), t.read(CD, 8),
                         len([e for e in ents if e["row"] == row])))
        r["gone"] = gone
        want(gone[0][:4] == (0, 0, 0, 0) and gone[-1][4] == 0, "O: not gone at once: %r", gone)
    finally:
        t.close()
    return r


def soma_souls_bp(check="soma-souls-bp", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_BP_MUTATE", "")
    name = "soma-souls-bp" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={MUT_DEFINES[mut]: 1} if mut else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["run"] = session(img, out, want, layout.load().aria_delta)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-souls-bp": soma_souls_bp,
          "soma-souls-bp-mars-demo": lambda: soma_souls_bp("soma-souls-bp-mars-demo", "mars-demo")}
