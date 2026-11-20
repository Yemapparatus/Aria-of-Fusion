"""Round 5, the blue souls' lane (docs/design/m8-soma-souls.md 24): Big Golem, "Punches enemies", on the station.
src/soma/blues.c ("Big Golem" and the companion drawer) and its hooks in combat.c (guard_step, sc_draw, sc_transfer).

soma-souls-bg  vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA, Big Golem (blue soul 12) owned and equipped in Aria's player block, his record written from it, a hand-over to
  s1-save-room and the walk to Sector 1 room 21 (he faces left, as in Aria's measurement). The room's sprite parked
  away, Fusion's invincibility timer held.
  K  R for one frame, then 60 frames. Aria (blue_soul.py 12 --plan "R:3,none:40,B:3,none:60" --tag P, the castle's 00-00
     facing left, build/soma-combat/blue-12P/): the golem from the press frame, growing 32 frames (state 1), its
     animation 0 from its start, MP down on frames 11, 23, 35 ...; matrix 0 measured on frames 2-32: -0x1000000 /
     (0x1000 f) (to -256) across, 0x1000000 / (0x800 f) down; from then on its entries its frame's parts mirrored about
     his whole pixel + 12 and feet - 4 (behind him). Here: states 1 x 32 then 2, its frame animation 0's at its count
     (read from the image), MP on frames 11, 23, 35; hardware matrix 25 on frames 2-31 Aria's; on frames 34-59 its
     entries in its slot's row the frame before's parts (a 32-tall part as halves) mirrored about his whole pixel + 12
     and feet - 4; its tiles the sheet's cells and its row Aria's colours.
  A  The room's sprite held 50 px BEHIND him and 18 up (in the punch's boxes, 30 to 95 px behind), B for one frame.
     Aria: the punch on the press frame (animation 1, 64 frames), then waiting from animation 0's start. Here: by its
     own count (a lag frame of the game moves nothing), state 3 from the press frame for 64 counts, its frames
     animation 1's, then state 2 at animation 0's start; one guardian hit on the sprite of Aria's worth for base 30
     through the unit's scale (the lag frames are recorded: attack_lags).
  F  The same sprite 50 px in FRONT of him, B again (after the punch): no hit.
  O  R again: gone at once.
soma-souls-bg-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_BG_MUTATE), each must make the check fail:
  none   BLUES_MUT_NONE: the companions not built, R calls nothing (K fails).
  idle   BLUES_MUT_BG_IDLE: it never punches (A fails).
  front  BLUES_MUT_BG_FRONT: its punch in front of him, not behind (A and F fail).
  nosongs  BLUES_MUT_NO_SONGS: the blue souls' songs not played (round 5, m8-soma-souls.md 26: K's 0x1A6, A's 0xC5).
"""
import json
import os
import struct

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, ENEMY, F_X, F_Y, INVINC, SAVE_ROOM, TO_ROOM21, ROOM21
from . import frontend_common as F
from .soma_souls_sk import oam, snd, songs, SND_STARTED, BLUE_INV, BLUE, G_ON, G_BLUE, S_MP, BG1X, BG1Y, BAL, W_FRAC, K
from .soma_souls_bp import rects, BSprite
import layout  # noqa: E402

BIG_GOLEM = 12
S_X, S_Y = 0x03006004, 0x03006008  # soma.c's state: his place, 1/1024 px
CD = 0x03006C00                   # blues.c struct Cd: +0 kind, +2 slot
BG = 0x03006C16                   # blues.c struct Bg: +0 state, +1 t, +2 age, +3 frame
A_SPRITE, A_SHEET, A_PAL = 0x082677B8, 0x0825FB20, 0x082664BC   # vanilla Aria: its sprite, tiles, colours
BG_BASE = 30
MUT_DEFINES = {"none": "BLUES_MUT_NONE", "idle": "BLUES_MUT_BG_IDLE", "front": "BLUES_MUT_BG_FRONT",
               "nosongs": "BLUES_MUT_NO_SONGS"}


class GolemSprite(BSprite):
    """Aria's Big Golem sprite, read from the image."""

    def __init__(self, img, delta):
        self.b, self.d = img, delta
        self.frames = self.u32(A_SPRITE + delta + 4)
        self.anims = self.u32(A_SPRITE + delta + 12)


def session(img_path, out, want, delta):
    img = open(img_path, "rb").read()
    spr = GolemSprite(img, delta)
    wait_seq, punch_seq = spr.anim(0), spr.anim(1)
    p = Play(img_path, out, "tmp-bg")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        inv = V.ARIA_PLAYER + BLUE_INV + (BIG_GOLEM - 1) // 2
        t.write(inv, 8, t.read(inv, 8) | (1 << (4 * ((BIG_GOLEM - 1) & 1))))
        t.write(V.ARIA_PLAYER + BLUE, 8, BIG_GOLEM)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "not in room 21 (room %d)", t.read(F.F_ROOM, 8))
        r["blue"] = t.read(G_BLUE, 8)
        want(r["blue"] == BIG_GOLEM, "the unit read blue soul %d", r["blue"])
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
            ents, _ = oam(t)
            raw = bytes(t.mem(0x07000000, 1024))
            mtx = [struct.unpack_from("<h", raw, (25 * 4 + j) * 8 + 6)[0] for j in range(4)]
            bg = bytes(t.mem(BG, 4))
            px, py = t.read(S_X, 32) >> 10, t.read(S_Y, 32) >> 10
            rows.append({"f": f, "on": t.read(G_ON, 8), "state": bg[0], "t": bg[1], "frame": bg[3],
                         "slot": t.read(CD + 2, 8), "mp": t.read(S_MP, 16), "mtx": mtx,
                         "x0": px - (t.read(BG1X, 16) >> 2), "y0": py - (t.read(BG1Y, 16) >> 2), "ents": ents,
                         "snd": snd(t)})
        t.keys("none")
        r["songs"] = songs(rows, n0)
        want(r["songs"][:1] == [(0, 0x1A6)], "K: not Aria's song 0x1A6 on the press frame: %r", r["songs"])
        slot = rows[-1]["slot"]
        r["slot"] = slot
        want(slot, "no free sprite graphics slot found for its pictures")
        row = 8 + slot - 1 if slot else -1
        r["states"] = [x["state"] for x in rows]
        r["frames"] = [x["frame"] for x in rows]
        want(r["states"] == [1] * 32 + [2] * 28, "K: its states %r (1 x 32 then 2 expected)", r["states"])
        want(r["frames"] == wait_seq[:60], "K: its frames %r, not animation 0's %r", r["frames"], wait_seq[:60])
        drops = [x["f"] for i, x in enumerate(rows) if x["mp"] < (rows[i - 1]["mp"] if i else mp0)]
        r["mp_drops"] = drops
        want(all(f in drops for f in (11, 23, 35)), "K: MP fell on frames %r (11, 23 and 35 expected)", drops)
        bad = []
        for x in rows[2:32]:
            f = x["f"]
            wm = [-(0x1000000 // min(0x1000 * f, 0x10000)), 0, 0, 0x1000000 // (0x800 * f)]
            if x["mtx"] != wm:
                bad.append((f, x["mtx"], wm))
        r["mtx_bad"] = bad
        want(not bad, "K: matrix 25 is not Aria's on frames %r", bad[:3])
        bad = []
        for x in rows[34:60]:
            prev = rows[x["f"] - 1]
            exp = sorted(e[:4] for e in rects(spr, prev["frame"], prev["x0"] + 12, prev["y0"] - 4))
            got = sorted((e["x"], e["y"], e["w"], e["h"]) for e in x["ents"] if e["row"] == row)
            if got != exp:
                bad.append((x["f"], got, exp))
        r["oam_bad"] = bad[:3]
        want(not bad, "K: on %d frames its entries are not Aria's parts behind him (first %r)", len(bad), bad[:1])
        ents, _ = oam(t)
        mine = [e for e in ents if e["row"] == row]
        exp = rects(spr, rows[-1]["frame"], rows[-1]["x0"] + 12, rows[-1]["y0"] - 4)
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

        def punch(dx, n):
            """The room's sprite held dx px behind him (negative: in front) and 18 up, B for one frame, n frames."""
            intl = t.read(BAL + 6, 16)
            frac0 = t.read(W_FRAC + 1, 8)
            hits0, dealt0 = t.read(BAL + 0x0A, 8), t.read(BAL + 8, 16)
            att = []
            n0 = t.read(SND_STARTED, 16)
            for f in range(n):
                px, py = t.read(F_X, 16), t.read(F_Y, 16)
                face = 1 if t.read(0x03001244 + 0x12, 16) & 0x10 else -1
                top, bot = struct.unpack("<hh", bytes(t.mem(ENEMY + 0x0A, 4)))
                left, right = struct.unpack("<hh", bytes(t.mem(ENEMY + 0x0E, 4)))
                t.write(ENEMY + 4, 16, (px - face * dx * 4 - (left + right) // 2) & 0xFFFF)
                t.write(ENEMY + 2, 16, (py - 18 * 4 - (top + bot) // 2) & 0xFFFF)
                t.write(INVINC, 8, 40)
                t.keys("B" if f == 0 else "none")
                t.run(1)
                bg = bytes(t.mem(BG, 4))
                att.append({"f": f, "state": bg[0], "t": bg[1], "frame": bg[3], "snd": snd(t),
                            "hits": t.read(BAL + 0x0A, 8) - hits0, "dealt": t.read(BAL + 8, 16) - dealt0})
            t.keys("none")
            return att, intl, frac0
        # A: behind him
        att, intl, frac0 = punch(50, 70)
        # by its own count (a frame the game lags, nothing of it moves: the tracer's frames are not the game's)
        steps = [(x["state"], x["t"], x["frame"]) for i, x in enumerate(att)
                 if not i or (x["state"], x["t"]) != (att[i - 1]["state"], att[i - 1]["t"])]
        r["attack_lags"] = len(att) - len(steps)
        pun = [x["t"] for x in att if x["state"] == 3 and x["snd"][1] == 0xC5]
        r["punch_song_t"] = pun[:1]
        want(pun[:1] == [22], "A: Aria's 0xC5 not at the punch's count 22 (its animation's 5th entry): %r", pun[:3])
        r["attack_steps"] = steps[:66]
        want([s_[:2] for s_ in steps[:65]] == [(3, k) for k in range(64)] + [(2, 0)],
             "A: its states and counts from the press %r (3 for 64 frames, then 2 at 0)", r["attack_steps"])
        want([s_[2] for s_ in steps[:64]] == punch_seq[:64] and steps[64][2] == wait_seq[0],
             "A: its frames %r, not animation 1's", [s_[2] for s_ in steps[:66]])
        r["hits"], r["dealt"] = att[-1]["hits"], att[-1]["dealt"]
        r["hit_at"] = [x["f"] for i, x in enumerate(att) if x["hits"] > (att[i - 1]["hits"] if i else 0)]
        worth = BG_BASE + (BG_BASE >> 3) * (intl >> 1)
        r["want_dealt"] = (worth + frac0) // K
        want(r["hits"] == 1, "A: %d guardian hits on the sprite behind him in one punch (1 expected)", r["hits"])
        want(r["dealt"] == r["want_dealt"], "A: it dealt %d, not Aria's guardian worth %d (INT %d) / %d = %d",
             r["dealt"], worth, intl, K, r["want_dealt"])
        t.shot(os.path.join(out, "A.png"))
        # F: in front of him
        att, _, _ = punch(-50, 70)
        r["front_hits"] = att[-1]["hits"]
        r["front_states"] = sorted(set(x["state"] for x in att))
        want(3 in r["front_states"] and r["front_hits"] == 0, "F: the punch hit a sprite in front of him (%d hits; "
             "states %r)", r["front_hits"], r["front_states"])
        # O: R again
        t.keys("R")
        t.run(1)
        t.keys("none")
        gone = []
        for f in range(4):
            park()
            t.run(1)
            ents, _ = oam(t)
            gone.append((t.read(G_ON, 8), t.read(BG, 8), t.read(CD, 8), len([e for e in ents if e["row"] == row])))
        r["gone"] = gone
        want(all(g[:3] == (0, 0, 0) for g in gone) and gone[-1][3] == 0, "O: not gone at once: %r", gone)
    finally:
        t.close()
    return r


def soma_souls_bg(check="soma-souls-bg", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_BG_MUTATE", "")
    name = "soma-souls-bg" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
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


CHECKS = {"soma-souls-bg": soma_souls_bg,
          "soma-souls-bg-mars-demo": lambda: soma_souls_bg("soma-souls-bg-mars-demo", "mars-demo")}
