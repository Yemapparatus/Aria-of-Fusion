"""Lane O2 of round 4 (docs/design/m8-soma-souls.md 9): Shadow Knight, his shadow fighting beside him, on the station.
src/soma/souls.c ("Shadow Knight") and its hooks in combat.c (guard_step, sc_draw, sc_transfer, sc_blue_box,
sc_free_gfx_slot); since round 5 its pictures are blues.c's companion drawer's (m8-soma-souls.md 20), which this check
proves for every companion it draws.

soma-souls-sk     vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA, Shadow Knight (blue soul 13) owned and equipped in Aria's player block, his record written from it, a
  hand-over to s1-save-room and the walk to Sector 1 room 21 (as soma-life; he faces left, as in the Aria
  measurement). The room's sprite parked away, Fusion's invincibility timer held (nothing may hurt him).
  K  R for one frame, then 60 frames. Aria (tools/spikes/soma-souls/blue_soul.py, the castle's 00-00): the knight from
     the press frame, growing 32 frames, its waiting animation (1) from its start; MP down by one on the 12th, 24th and
     36th frames; its OAM matrix on frame f of the growth (1/16 x f in x, 1/32 x f in y): 0x1000000 / (0x1000 f) and
     0x1000000 / (0x800 f); from then on its OAM entries are exactly its sprite frame's parts about his whole pixel and
     feet (the frame before's: every unscaled frame of two Aria runs, 173 frames). Here: the unit's knight state 1 on
     frames 0-31, 2 from 32; its sprite frame each frame Aria's animation 1 read from the image; MP; hardware matrix 25
     on frames 1-31 Aria's figures; on frames 34-59 its entries in its slot's row equal the parts (a 32-tall part as two
     32 x 16 halves) of the frame before, about his whole pixel and feet on screen; their tiles the sheet's cells and the
     row Aria's 16 colours (read from the image).
  A  The sprite put 40 px in front of him and 32 px up (inside the knight's frame 7 and 8 box, 16 to 56 px in front,
     24 to 40 up), B for one frame. Aria: the knight attacks on the press frame (animation 0, 53 frames: its frames as
     read), then waits from its loop's start. Here: state 3 from the press frame for 53 frames, its frames animation 0's,
     then state 2 at frame 0 of animation 1; one guardian hit on the sprite (combat.c's blue-soul count) of Aria's
     guardian worth 35 + 4 x INT / 2 through the unit's scale.
  X  (round 4's integration, m8-soma-mode.md 65.7) A Hornoad held at his chest (the room's Zebesian takes nothing from
     a swing), B: his blade hurts it, but no element or
     plain hit effect (elemfx.c, m8-soma-mode.md 63, 64) is made while the knight is out, and its row keeps its colours:
     the effects take the same slot and row, and stand aside while it holds them.
  O  R again: the knight gone at once (no entry in its row on the next frames).
soma-souls-sk-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_SK_MUTATE), each must make the check fail:
  none  SOULS_MUT_SK_NONE: R calls nothing (K fails).
  idle  SOULS_MUT_SK_IDLE: it never attacks (A fails).
  back  SOULS_MUT_SK_BACK: its box behind him (A's hit fails).
  over  SOMA_MUT_FX_OVER_KNIGHT: the hit effects begin while the knight is out (X fails).
"""
import json
import os
import struct

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, ENEMY, F_X, F_Y, INVINC, SAVE_ROOM, TO_ROOM21, ROOM21, SPRITES
from . import frontend_common as F
from . import soma_elements as E
from .soma_exp import C_spawn, HORNOAD
import layout  # noqa: E402

BLUE_INV, BLUE = 0xF8, 0x0E       # player block: blueSoulInventory (nibbles, byte b at b - 1), equippedBlueSoul
SK_SOUL = 13
G_ON, G_BLUE = 0x030061C4, 0x030061C5     # combat.c struct Guard
SK = 0x030065C2                   # souls.c struct Sk: +0 state, +1 t, +2 age, +3 frame, +7 attacks
CD = 0x03006C00                   # round 5: blues.c struct Cd, the companion drawer the knight is drawn by: +2 its slot
S_X, S_Y, S_MP = 0x03006004, 0x03006008, 0x03006032
BG1X, BG1Y = 0x03001228, 0x0300122A
BAL = 0x030064D4                  # combat.c struct Bal: +6 INT, +8 u16 blue souls' Fusion damage, +A their hits
W_FRAC = 0x03006048               # combat.c W_FRAC: per sprite slot, the damage fraction carried
SPR_SLOT = 1                      # the room's sprite (soma_life ENEMY)
A_SPRITE, A_SHEET, A_PAL = 0x0823717C, 0x081DF160, 0x0820B5C0   # vanilla Aria: its sprite, tiles, colours
SK_BASE, K = 35, 10
MUT_DEFINES = {"none": "SOULS_MUT_SK_NONE", "idle": "SOULS_MUT_SK_IDLE", "back": "SOULS_MUT_SK_BACK",
               "over": "SOMA_MUT_FX_OVER_KNIGHT"}
EFX_MADE = 0x030066E0             # elemfx.c struct Efx +0x18: effects made (m8-soma-mode.md 63)
SIZES = {0: [(8, 8), (16, 16), (32, 32), (64, 64)], 1: [(16, 8), (32, 8), (32, 16), (64, 32)],
         2: [(8, 16), (8, 32), (16, 32), (32, 64)]}


class Sprite:
    """Aria's Shadow Knight sprite, read from the image (its pointers are the image's own)."""

    def __init__(self, img, delta):
        self.b = img
        self.d = delta
        self.frames = self.u32(A_SPRITE + delta + 4)
        self.anims = self.u32(A_SPRITE + delta + 12)

    def u32(self, a):
        return struct.unpack_from("<I", self.b, a - 0x08000000)[0]

    def parts(self, f):
        fr = self.frames + 16 * f
        n, pp = self.b[fr + 5 - 0x08000000], self.u32(fr + 12)
        out = []
        for i in range(n):
            q = pp + 12 * i - 0x08000000
            x, y = struct.unpack_from("<bb", self.b, q)
            out.append((x, y, self.b[q + 4], self.b[q + 5], self.b[q + 6], self.b[q + 7]))
        return out

    def anim(self, a):
        p = self.u32(self.anims + 4 * a) - 0x08000000
        n = struct.unpack_from("<H", self.b, p)[0]
        seq = []
        for i in range(n):
            seq += [self.b[p + 4 + 4 * i]] * self.b[p + 5 + 4 * i]
        return seq


SND_STARTED, SND_LAST = 0x03006360, 0x03006366   # sound.c: songs started (u16), the last id started


def snd(t):
    return t.read(SND_STARTED, 16), t.read(SND_LAST, 16)


def songs(rows, n0):
    """(frame, id) of each song sound.c started in the rows (their "snd"), a frame's last one (m8-soma-souls.md 26)."""
    out, prev = [], n0
    for f, x in enumerate(rows):
        if x["snd"][0] != prev:
            out.append((f, x["snd"][1]))
        prev = x["snd"][0]
    return out


def oam(t):
    raw = bytes(t.mem(0x07000000, 1024))
    out = []
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", raw, 8 * i)
        if (a0 & 0x300) == 0x200:
            continue                                   # hidden
        y, x = a0 & 0xFF, a1 & 0x1FF
        y = y - 256 if y >= 160 else y
        x = x - 512 if x >= 256 else x
        w, h = SIZES[a0 >> 14][a1 >> 14]
        out.append({"i": i, "x": x, "y": y, "w": w, "h": h, "tile": a2 & 0x3FF, "row": a2 >> 12,
                    "affine": bool(a0 & 0x100), "mtx": (a1 >> 9) & 31 if a0 & 0x100 else None,
                    "hf": bool(a1 & 0x1000) and not a0 & 0x100})
    mtx = [struct.unpack_from("<h", raw, (25 * 4 + j) * 8 + 6)[0] for j in range(4)]
    return out, mtx


def want_rects(spr, fr, x0, y0):
    """The station's entries for Aria's frame fr facing left: its parts about (x0, y0), a 32-tall part as halves."""
    out = []
    for x, y, sx, sy, w, h in spr.parts(fr):
        if h == 32:
            out += [(x0 + x, y0 + y, w, 16, sx, sy), (x0 + x, y0 + y + 16, w, 16, sx, sy + 16)]
        else:
            out.append((x0 + x, y0 + y, w, h, sx, sy))
    return sorted(out)


def session(img_path, out, want, delta, mut):
    img = open(img_path, "rb").read()
    spr = Sprite(img, delta)
    wait_seq, attack_seq = spr.anim(1), spr.anim(0)
    p = Play(img_path, out, "tmp-sk")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        inv = V.ARIA_PLAYER + BLUE_INV + (SK_SOUL - 1) // 2
        t.write(inv, 8, t.read(inv, 8) | (1 << (4 * ((SK_SOUL - 1) & 1))))
        t.write(V.ARIA_PLAYER + BLUE, 8, SK_SOUL)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "not in room 21 (room %d)", t.read(F.F_ROOM, 8))
        r["blue"] = t.read(G_BLUE, 8)
        want(r["blue"] == SK_SOUL, "the unit read blue soul %d", r["blue"])
        t.write(ENEMY + 0x14, 16, 2000)

        def park():
            t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
            t.write(ENEMY + 2, 16, t.read(F_Y, 16))
            t.write(INVINC, 8, 40)
        for _ in range(20):
            park()
            t.run(1)
        # K: R for one frame
        mp0 = t.read(S_MP, 16)
        n0 = t.read(SND_STARTED, 16)
        rows = []
        for f in range(60):
            park()
            t.keys("R" if f == 0 else "none")
            t.run(1)
            sk = bytes(t.mem(SK, 0x12))
            ents, mtx = oam(t)
            px, py = t.read(S_X, 32) >> 10, t.read(S_Y, 32) >> 10
            rows.append({"f": f, "on": t.read(G_ON, 8), "state": sk[0], "t": sk[1], "frame": sk[3], "slot": t.read(CD + 2, 8),
                         "mp": t.read(S_MP, 16), "mtx": mtx, "x0": px - (t.read(BG1X, 16) >> 2),
                         "y0": py - (t.read(BG1Y, 16) >> 2), "ents": ents, "snd": snd(t)})
        t.keys("none")
        r["mp0"] = mp0
        r["songs"] = songs(rows, n0)
        want(r["songs"][:1] == [(0, 0x1A6)], "K: not Aria's song 0x1A6 on the press frame (round 5): %r", r["songs"])
        slot = rows[-1]["slot"]
        r["slot"] = slot
        want(slot, "no free sprite graphics slot found for its pictures")
        row = 8 + slot - 1 if slot else -1
        r["states"] = [x["state"] for x in rows]
        r["frames"] = [x["frame"] for x in rows]
        want(r["states"] == [1] * 32 + [2] * 28, "K: its states %r (1 x 32 then 2 expected)", r["states"])
        want(r["frames"] == wait_seq[:60], "K: its frames %r, not animation 1's %r", r["frames"], wait_seq[:60])
        drops = [x["f"] for i, x in enumerate(rows) if x["mp"] < (rows[i - 1]["mp"] if i else mp0)]
        r["mp_drops"] = drops
        want(all(f in drops for f in (11, 23, 35)), "K: MP fell on frames %r (11, 23 and 35 expected)", drops)
        bad = []
        for x in rows[1:32]:
            f = x["f"]
            want_m = [0x1000000 // min(0x1000 * f, 0x10000), 0, 0, 0x1000000 // (0x800 * f)]
            if x["mtx"] != want_m:
                bad.append((f, x["mtx"], want_m))
        r["mtx_bad"] = bad
        want(not bad, "K: matrix 25 is not Aria's on frames %r", bad[:3])
        grow = [e for e in rows[10]["ents"] if e["row"] == row]
        want(grow and all(e["affine"] and e["mtx"] == 25 for e in grow), "K: growing, its entries are not affine with "
             "matrix 25 (%r)", grow[:2])
        bad = []
        for x in rows[34:60]:
            got = sorted((e["x"], e["y"], e["w"], e["h"]) for e in x["ents"] if e["row"] == row)
            prev = rows[x["f"] - 1]
            exp = [w[:4] for w in want_rects(spr, prev["frame"], prev["x0"], prev["y0"])]
            if got != exp:
                bad.append((x["f"], got, exp))
        r["oam_bad"] = bad[:3]
        want(not bad, "K: on %d frames its entries are not Aria's parts (first %r)", len(bad), bad[:1])
        # its tiles and colours, read once more now
        ents, _ = oam(t)
        mine = [e for e in ents if e["row"] == row]
        exp = want_rects(spr, t.read(SK + 3, 8), rows[-1]["x0"], rows[-1]["y0"])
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
        want(mine and tiles_bad == 0, "K: %d of its tiles are not the sheet's cells", tiles_bad)
        pal = bytes(t.mem(0x05000200 + 32 * row, 32)) if slot else b""
        a = A_PAL + delta - 0x08000000
        want(pal == img[a:a + 32], "K: its row %d does not hold its colours", row)
        # A: the sprite in front of him, B
        hits0, dealt0 = t.read(BAL + 0x0A, 8), t.read(BAL + 8, 16)
        intl = t.read(BAL + 6, 16)
        frac0 = t.read(W_FRAC + SPR_SLOT, 8)
        r["intl"] = intl
        att = []
        for f in range(70):
            px, py = t.read(F_X, 16), t.read(F_Y, 16)
            face = 1 if t.read(0x03001244 + 0x12, 16) & 0x10 else -1
            top, bot = struct.unpack("<hh", bytes(t.mem(ENEMY + 0x0A, 4)))
            left, right = struct.unpack("<hh", bytes(t.mem(ENEMY + 0x0E, 4)))
            t.write(ENEMY + 4, 16, (px + face * 40 * 4 - (left + right) // 2) & 0xFFFF)
            t.write(ENEMY + 2, 16, (py - 32 * 4 - (top + bot) // 2) & 0xFFFF)
            t.write(INVINC, 8, 40)
            t.keys("B" if f == 0 else "none")
            t.run(1)
            sk = bytes(t.mem(SK, 0x12))
            att.append({"f": f, "state": sk[0], "t": sk[1], "frame": sk[3], "hits": t.read(BAL + 0x0A, 8) - hits0,
                        "dealt": t.read(BAL + 8, 16) - dealt0})
        t.keys("none")
        r["attack_states"] = [x["state"] for x in att]
        r["attack_frames"] = [x["frame"] for x in att]
        want([x["state"] for x in att[:53]] == [3] * 53 and att[53]["state"] == 2,
             "A: its states from the press %r (3 x 53, then 2)", r["attack_states"][:60])
        want([x["frame"] for x in att[:53]] == attack_seq[:53] and att[53]["frame"] == wait_seq[0],
             "A: its frames %r, not animation 0's", r["attack_frames"][:56])
        r["hits"], r["dealt"] = att[-1]["hits"], att[-1]["dealt"]
        worth = SK_BASE + (SK_BASE >> 3) * (intl >> 1)
        # round 5 (m11-soma-elements.md): Shadow Knight's Slash (measured in Aria) by the lead's table and Aria's rule
        ew, er = E.table(t.read(0x0300002C, 8), t.read(ENEMY + 0x1D, 8))
        worth = E.rule(worth, E.BLUE_EL[13], ew, er)[0]
        r["want_dealt"] = (worth + frac0) // K
        want(r["hits"] == 1, "A: %d guardian hits on the sprite in one attack (1 expected)", r["hits"])
        want(r["dealt"] == r["want_dealt"], "A: it dealt %d, not Aria's guardian worth %d (INT %d) / %d = %d",
             r["dealt"], worth, intl, K, r["want_dealt"])
        t.shot(os.path.join(out, "A.png"))
        # X (round 4's integration, m8-soma-mode.md 65.7): a Hornoad held at his chest (the room's Zebesian takes
        # nothing from a swing), B: his blade hurts it, and no element or plain hit effect (elemfx.c) is made while the
        # knight is out (it holds the slot's tiles and row)
        px, py = t.read(F_X, 16), t.read(F_Y, 16)
        face = 1 if t.read(0x03001244 + 0x12, 16) & 0x10 else -1
        hx, hy = (px + face * 8 * 4) & 0xFFFF, (py - 24 * 4) & 0xFFFF
        hs = C_spawn(t, HORNOAD, hy, hx)
        want(hs is not None, "X: no free sprite slot for the Hornoad")
        if hs is not None:
            ha = SPRITES + hs * 0x38

            def hold_h(hp=None):
                park()
                t.write(ha + 4, 16, hx)
                t.write(ha + 2, 16, hy)
                t.write(ha + 0x26, 8, 8)
                if hp is not None:
                    t.write(ha + 0x14, 16, hp)
            for _ in range(30):
                hold_h(400)
                t.run(1)
            made0, h0, blue0 = t.read(EFX_MADE, 8), t.read(ha + 0x14, 16), t.read(BAL + 8, 16)
            for f in range(30):
                hold_h()
                t.keys("B" if f < 3 else "none")
                t.run(1)
            t.keys("none")
            r["x_blade"] = (h0 - t.read(ha + 0x14, 16)) - (t.read(BAL + 8, 16) - blue0)
            r["x_made"] = (t.read(EFX_MADE, 8) - made0) & 0xFF
            want(r["x_blade"] > 0, "X: his blade did not hurt the Hornoad at his chest (%d beside the knight's)",
                 r["x_blade"])
            want(r["x_made"] == 0, "X: %d hit effects made while the knight is out", r["x_made"])
            pal = bytes(t.mem(0x05000200 + 32 * row, 32)) if slot else b""
            a = A_PAL + delta - 0x08000000
            want(pal == img[a:a + 32], "X: its row %d no longer holds its colours after his hit", row)
            for o in range(0, 0x38, 4):
                t.write(ha + o, 32, 0)              # the Hornoad gone again
        # O: R again
        t.keys("R")
        t.run(1)
        t.keys("none")
        gone = []
        for f in range(4):
            t.run(1)
            ents, _ = oam(t)
            gone.append((t.read(G_ON, 8), t.read(SK, 8), len([e for e in ents if e["row"] == row])))
        r["gone"] = gone
        want(all(g[0] == 0 and g[1] == 0 for g in gone) and gone[-1][2] == 0, "O: not gone at once: %r", gone)
    finally:
        t.close()
    return r


def soma_souls_sk(check="soma-souls-sk", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SK_MUTATE", "")
    name = "soma-souls-sk" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={MUT_DEFINES[mut]: 1} if mut else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["run"] = session(img, out, want, layout.load().aria_delta, mut)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-souls-sk": soma_souls_sk,
          "soma-souls-sk-mars-demo": lambda: soma_souls_sk("soma-souls-sk-mars-demo", "mars-demo")}
