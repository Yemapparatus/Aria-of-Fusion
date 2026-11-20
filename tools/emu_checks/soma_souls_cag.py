"""Round 5, the blue souls' lane (docs/design/m8-soma-souls.md 23): Cagnazzo, "Punches enemies", on the station.
src/soma/blues.c ("Cagnazzo" and the companion drawer) and its hooks in combat.c (guard_step, sc_draw, sc_transfer).

soma-souls-cag  vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA, Cagnazzo (blue soul 11) owned and equipped in Aria's player block, his record written from it, a hand-over to
  s1-save-room and the walk to Sector 1 room 21 (he faces left, as in Aria's measurement). The room's sprite parked
  away, Fusion's invincibility timer held.
  W  R for one frame, then 40 frames. Aria (lane O2's tools/spikes/soma-souls/blue_soul.py 11, the castle's 00-00
     facing left, build/soma-combat/blue-11/): the fist from the press frame at his whole pixel - 16 and his feet - 32,
     animation 0 (40 frames: 0, 12, 1, 2 ...) from the press frame, MP down on frame 11 and every 12 after. Here: its
     frame each frame animation 0's (read from the image), mirrored facing left; MP on frames 11, 23 and 35; on frames
     2-39 its entries in its slot's row the frame before's parts (a 32-tall part as halves) mirrored about his whole
     pixel - 16 and feet - 32; its tiles the sheet's cells and its row Aria's colours.
  P  The room's sprite held 35 px in front of him and 17 px up (inside the fist's box, which Aria's flip mirrors: 26 to
     45 px in front, 8 to 27 up) for 60 frames: hit once every 21 frames (Aria's wait 20), each for Aria's guardian
     worth for base 12 through the unit's scale.
  B  The same 35 px behind him: no hit.
  O  R again: gone at once (no entry in its row on the next frames).
soma-souls-cag-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_CAG_MUTATE), each must make the check fail:
  none  BLUES_MUT_NONE: the companions not built, R calls nothing (W fails).
  back  BLUES_MUT_CG_BACK: its box unmirrored (section 19's reading: over his own body; P fails).
"""
import json
import os
import struct

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, ENEMY, F_X, F_Y, INVINC, SAVE_ROOM, TO_ROOM21, ROOM21
from . import frontend_common as F
from .soma_souls_sk import Sprite, oam, snd, songs, SND_STARTED, BLUE_INV, BLUE, G_ON, G_BLUE, S_MP, BG1X, BG1Y, BAL, W_FRAC, K
from .soma_souls_bp import rects
import layout  # noqa: E402

CAGNAZZO = 11
S_X, S_Y = 0x03006004, 0x03006008  # soma.c's state: his place, 1/1024 px
CD = 0x03006C00                   # blues.c struct Cd: +0 kind, +2 slot
CG = 0x03006C16                   # blues.c struct Cg: +0 state, +1 t
A_SPRITE, A_SHEET, A_PAL = 0x082361A4, 0x081DC148, 0x0820B4E8   # vanilla Aria: its sprite, tiles, colours
CG_BASE, CG_COOL = 12, 21
MUT_DEFINES = {"none": "BLUES_MUT_NONE", "back": "BLUES_MUT_CG_BACK"}


class GSprite(Sprite):
    """Aria's Cagnazzo sprite, read from the image."""

    def __init__(self, img, delta):
        self.b, self.d = img, delta
        self.frames = self.u32(A_SPRITE + delta + 4)
        self.anims = self.u32(A_SPRITE + delta + 12)

    def parts_fl(self, f):
        fr = self.frames + 16 * f
        n, pp = self.b[fr + 5 - 0x08000000], self.u32(fr + 12)
        out = []
        for i in range(n):
            q = pp + 12 * i - 0x08000000
            x, y = struct.unpack_from("<bb", self.b, q)
            out.append((x, y, self.b[q + 4], self.b[q + 5], self.b[q + 6], self.b[q + 7], self.b[q + 10]))
        return out


def session(img_path, out, want, delta):
    img = open(img_path, "rb").read()
    spr = GSprite(img, delta)
    loop = spr.anim(0)
    p = Play(img_path, out, "tmp-cag")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        inv = V.ARIA_PLAYER + BLUE_INV + (CAGNAZZO - 1) // 2
        t.write(inv, 8, t.read(inv, 8) | (1 << (4 * ((CAGNAZZO - 1) & 1))))
        t.write(V.ARIA_PLAYER + BLUE, 8, CAGNAZZO)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "not in room 21 (room %d)", t.read(F.F_ROOM, 8))
        r["blue"] = t.read(G_BLUE, 8)
        want(r["blue"] == CAGNAZZO, "the unit read blue soul %d", r["blue"])
        t.write(ENEMY + 0x14, 16, 2000)

        def park():
            t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
            t.write(ENEMY + 2, 16, t.read(F_Y, 16))
            t.write(INVINC, 8, 40)
        for _ in range(20):
            park()
            t.run(1)
        # W: R for one frame
        mp0 = t.read(S_MP, 16)
        n0 = t.read(SND_STARTED, 16)
        rows = []
        for f in range(40):
            park()
            t.keys("R" if f == 0 else "none")
            t.run(1)
            ents, _ = oam(t)
            px, py = t.read(S_X, 32) >> 10, t.read(S_Y, 32) >> 10
            rows.append({"f": f, "on": t.read(G_ON, 8), "state": t.read(CG, 8), "t": t.read(CG + 1, 8),
                         "slot": t.read(CD + 2, 8), "mp": t.read(S_MP, 16),
                         "x0": px - (t.read(BG1X, 16) >> 2), "y0": py - (t.read(BG1Y, 16) >> 2), "ents": ents,
                         "snd": snd(t)})
        t.keys("none")
        r["songs"] = songs(rows, n0)
        want(r["songs"][:1] == [(0, 0x1AA)], "W: not Aria's song 0x1AA on the press frame: %r", r["songs"])
        slot = rows[-1]["slot"]
        r["slot"] = slot
        want(slot, "no free sprite graphics slot found for its pictures")
        row = 8 + slot - 1 if slot else -1
        r["ts"] = [x["t"] for x in rows]
        want(all(x["on"] == 1 and x["state"] == 1 for x in rows) and r["ts"] == list(range(40)),
             "W: not out from the press frame with its count from 0 (%r)", r["ts"][:8])
        drops = [x["f"] for i, x in enumerate(rows) if x["mp"] < (rows[i - 1]["mp"] if i else mp0)]
        r["mp_drops"] = drops
        want(all(f in drops for f in (11, 23, 35)), "W: MP fell on frames %r (11, 23 and 35 expected)", drops)
        bad = []
        for x in rows[2:40]:
            prev = rows[x["f"] - 1]
            exp = sorted(e[:4] for e in rects(spr, loop[prev["f"] % len(loop)], prev["x0"] - 16, prev["y0"] - 32))
            got = sorted((e["x"], e["y"], e["w"], e["h"]) for e in x["ents"] if e["row"] == row)
            if got != exp:
                bad.append((x["f"], got, exp))
        r["oam_bad"] = bad[:3]
        want(not bad, "W: on %d frames its entries are not Aria's parts (first %r)", len(bad), bad[:1])
        ents, _ = oam(t)
        mine = [e for e in ents if e["row"] == row]
        exp = rects(spr, loop[rows[-1]["f"] % len(loop)], rows[-1]["x0"] - 16, rows[-1]["y0"] - 32)
        tiles_bad = 0
        for e in mine:
            m = [w for w in exp if w[:4] == (e["x"], e["y"], e["w"], e["h"])]
            if not m:
                continue
            sx, sy = m[0][4], m[0][5]
            for rr in range(e["h"] // 8):
                for cc in range(e["w"] // 8):
                    got = bytes(t.mem(0x06010000 + (e["tile"] + 32 * rr + cc) * 32, 32))
                    a = A_SHEET + delta + ((sy // 8 + rr) * 16 + sx // 8 + cc) * 32 - 0x08000000
                    if got != img[a:a + 32]:
                        tiles_bad += 1
        r["tiles_bad"] = tiles_bad
        want(mine and tiles_bad == 0, "W: %d of its tiles are not the sheet's cells", tiles_bad)
        pal = bytes(t.mem(0x05000200 + 32 * row, 32)) if slot else b""
        a = A_PAL + delta - 0x08000000
        want(pal == img[a:a + 32], "W: its row %d does not hold its colours", row)

        def hold(dx, n):
            intl = t.read(BAL + 6, 16)
            frac0 = t.read(W_FRAC + 1, 8)
            hits0, dealt0 = t.read(BAL + 0x0A, 8), t.read(BAL + 8, 16)
            hist = []
            for f in range(n):
                px, py = t.read(F_X, 16), t.read(F_Y, 16)
                top, bot = struct.unpack("<hh", bytes(t.mem(ENEMY + 0x0A, 4)))
                left, right = struct.unpack("<hh", bytes(t.mem(ENEMY + 0x0E, 4)))
                t.write(ENEMY + 4, 16, (px - dx * 4 - (left + right) // 2) & 0xFFFF)
                t.write(ENEMY + 2, 16, (py - 17 * 4 - (top + bot) // 2) & 0xFFFF)
                t.write(INVINC, 8, 40)
                t.run(1)
                hist.append((f, t.read(BAL + 0x0A, 8) - hits0, t.read(BAL + 8, 16) - dealt0))
            frames = [h[0] for i, h in enumerate(hist) if h[1] > (hist[i - 1][1] if i else 0)]
            return frames, hist[-1][1], hist[-1][2], intl, frac0
        # P: in front
        frames, hits, dealt, intl, frac0 = hold(35, 60)
        worth = CG_BASE + (CG_BASE >> 3) * (intl >> 1)
        r["p"] = {"frames": frames, "hits": hits, "dealt": dealt, "worth": worth}
        want(len(frames) >= 2 and all(b - a == CG_COOL for a, b in zip(frames, frames[1:])),
             "P: the fist hit the sprite in front on frames %r (every %d expected)", frames, CG_COOL)
        want(dealt == (worth * hits + frac0) // K, "P: %d hits dealt %d, not Aria's guardian worth %d (INT %d) each",
             hits, dealt, worth, intl)
        t.shot(os.path.join(out, "P.png"))
        # B: behind
        frames, hits, dealt, _, _ = hold(-35, 30)
        r["b"] = {"frames": frames, "hits": hits}
        want(hits == 0, "B: the fist hit a sprite behind him (%d hits)", hits)
        # O: R again
        t.keys("R")
        t.run(1)
        t.keys("none")
        gone = []
        for f in range(4):
            park()
            t.run(1)
            ents, _ = oam(t)
            gone.append((t.read(G_ON, 8), t.read(CG, 8), t.read(CD, 8), len([e for e in ents if e["row"] == row])))
        r["gone"] = gone
        want(all(g[:3] == (0, 0, 0) for g in gone) and gone[-1][3] == 0, "O: not gone at once: %r", gone)
    finally:
        t.close()
    return r


def soma_souls_cag(check="soma-souls-cag", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_CAG_MUTATE", "")
    name = "soma-souls-cag" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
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


CHECKS = {"soma-souls-cag": soma_souls_cag,
          "soma-souls-cag-mars-demo": lambda: soma_souls_cag("soma-souls-cag-mars-demo", "mars-demo")}
