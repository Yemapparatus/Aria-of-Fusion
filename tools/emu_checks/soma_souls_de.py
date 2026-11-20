"""Round 5, lane O2d (docs/design/m8-soma-souls.md 34): Death's sickles on the station. src/soma/blues.c ("Death", the
familiars' shared moves, the drawer's turned objects), combat.c sc_blue_target.

soma-souls-de  vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA, Death (blue soul 24) owned and equipped in Aria's player block, his record written from it, a hand-over to
  s1-save-room and the walk to Sector 1 room 21 (he faces left). The room's sprite parked off the screen, Fusion's
  invincibility timer held.
  K  R for one frame, then 180 frames with no enemy on the screen. Aria (tools/spikes/soma-souls/blue_soul.py 24, the
     castle facing left and right, build/soma-combat/blue-24M/, blue-24Z/; the model tools/emu_checks/_familiar.py
     equals every sickle's every step of both runs, tools/spikes/soma-souls/familiar_model.py de): a sickle on frame 7
     and every 56 frames after, 32 px about his whole pixel and feet - 32 by chance, its angle and heading one draw,
     its flip another, song 0x96; growing and turning through its animation (26 counts), then with no enemy on its way
     (its heading turning spin / 16 a frame, its speed + 1/8 px to 2 px) until 16 px off the screen. Here: the main's
     count and every sickle's state, count, 16.16 place, angle, heading, scale, speed and flip the model's step from the
     frame before (the station's chance as blues.c computes it; at most three out); 0x96 on each sickle's first frame;
     MP every 6 frames from frame 5; its OAM entries on every frame the model's (each sickle's frame's parts, a 32 x 32
     one as halves, affine double size about its place, its angle and scale) and each entry's matrix Aria's for that
     sickle (25 the first drawn, the others two empty Fusion sprite slots'), both the frame before's; tiles and colours.
  C  R twice (away, then out again) with the room's sprite held 48 px in front of him: each sickle seeks it at the end
     of its animation (0x555 a frame toward it, 64 frames) as the model, its 16 x 16 box hits it: the first hit Aria's
     guardian worth for base 20 by lane R's rule (Slash, measured) through the unit's scale, a sprite once every 21
     frames (Aria's wait 20).
  O  R again: the main and every sickle gone at once.
  S  Round 6 (m8-soma-souls.md 50.2; the lead, 2026-11-20: "Death's Sickles. 7 if it's not too difficult"): called again
     with the room's sprite held 48 px in front of him and the main's count set to 1 before each of nine frames: a
     sickle on each of the first seven (seven out, the most Aria's sub_0802DD00 makes), none on the last two; then 40
     frames with seven out: every entry and matrix the model's (25 and six empty Fusion sprite slots' matrices, each
     a different one), and no lost frame (soma.c's frame count one more on every frame: the frame time with seven
     sickles seeking and hitting, the heaviest; baseline: the same count over 40 frames before the call). R again.
  D  Called again, then RIGHT through the hatch: the sickles out keep their places about him across the room change
     (within 4 px: a frame's flight; blues.c fam_door, a Reading).
soma-souls-de-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_DE_MUTATE), each must make the check fail:
  none      BLUES_MUT_NONE: the companions not built, R calls nothing (K fails).
  blind     BLUES_MUT_FAM_BLIND: no enemy is ever chosen (C fails).
  harmless  BLUES_MUT_FAM_HARMLESS: the sickles hurt nothing (C's hit fails).
  straight  BLUES_MUT_DE_STRAIGHT: on its way a sickle flies straight (K fails).
  nosongs   BLUES_MUT_NO_SONGS: the blue souls' songs not played (K's 0x96).
  nodoor    BLUES_MUT_FAM_NODOOR: their world places kept at a room change (D fails: off the screen, deleted).
  three     BLUES_MUT_DE_THREE: three at most, as in round 5 (S fails).
  heavy     BLUES_MUT_DE_HEAVY: each sickle's step costs about 30,000 cycles more (S's frame count fails: lost frames).
SOMA_DE_PROF=1 (a measurement, not a mutation): the image with SOMA_PROF (soma.c, life.c scanline stamps; test images
  only); S records the frame's spare lines (160 - the line the in-game frame's work ended on, life.c 0x03006D70) and
  the souls step's lines (soma.c PROF +4), with seven out and in the baseline.
"""
import json
import os
import struct

from . import _common as C
from . import _familiar as M
from . import soma_visitor as V
from .soma_life import Play, ENEMY, F_X, F_Y, INVINC, SAVE_ROOM, TO_ROOM21, ROOM21
from . import frontend_common as F
from . import soma_elements as E
from .soma_souls_sk import oam, snd, songs, SND_STARTED, BLUE_INV, BLUE, G_ON, G_BLUE, S_MP, BG1X, BG1Y, BAL, W_FRAC, K
from .soma_souls_bp import BSprite
import layout  # noqa: E402

DEATH = 24
S_X, S_Y, S_FRAMES = 0x03006004, 0x03006008, 0x0300601C   # soma.c: his place (1/1024 px), his frame count
CD = 0x03006C00                   # blues.c struct Cd: +0 kind, +2 slot
FS, FD = 0x03006C16, 0x03006C17   # blues.c: Death's state, its count (+0xD)
SICKLES = (0x03006C18, 0x03006C2C, 0x03006E24, 0x03006EF0, 0x03006F04, 0x03006F18, 0x03006F2C)   # blues.c struct DeS
NS = len(SICKLES)                 # round 6: seven at once
DE_MADE = 0x03006E39              # blues.c: sickles made (diagnostic, wraps)
A_SPRITE, A_SHEET, A_PAL = 0x08237770, 0x081E2178, 0x0820B698   # vanilla Aria: its sprite, tiles, colours
DE_BASE, ELEMENTS = 20, 0x01
ENEMY_SLOT = 1
MUT_DEFINES = {"none": "BLUES_MUT_NONE", "blind": "BLUES_MUT_FAM_BLIND", "harmless": "BLUES_MUT_FAM_HARMLESS",
               "straight": "BLUES_MUT_DE_STRAIGHT", "nosongs": "BLUES_MUT_NO_SONGS", "nodoor": "BLUES_MUT_FAM_NODOOR",
               "three": "BLUES_MUT_DE_THREE", "heavy": "BLUES_MUT_DE_HEAVY"}
SKEYS = ("st", "age", "x", "y", "rot", "head", "right", "sc", "spd", "d", "tgt")


class DeSprite(BSprite):
    """Aria's Death sickle sprite, read from the image."""

    def __init__(self, img, delta):
        self.b, self.d = img, delta
        self.frames = self.u32(A_SPRITE + delta + 4)
        self.anims = self.u32(A_SPRITE + delta + 12)


def read_de(t):
    out = []
    for a in SICKLES:
        b = bytes(t.mem(a, 20))
        x, y, rot, head = struct.unpack_from("<iiHH", b, 0)
        out.append({"st": b[0xC], "right": b[0xD], "age": b[0xE], "sc": b[0xF], "spd": b[0x10], "d": b[0x11],
                    "tgt": b[0x12], "x": x, "y": y, "rot": rot, "head": head})
    return out


PROF, PROF_END = 0x030067F0, 0x03006D70    # under SOMA_PROF: soma.c's scanline counts, life.c's frame-end line


def session(img_path, out, want, delta, prof=False):
    img = open(img_path, "rb").read()
    spr = DeSprite(img, delta)
    seq = spr.anim(0)
    ar = M.Arith(img, M.SINE_ARIA + delta)
    p = Play(img_path, out, "tmp-de")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        inv = V.ARIA_PLAYER + BLUE_INV + (DEATH - 1) // 2
        t.write(inv, 8, t.read(inv, 8) | (1 << (4 * ((DEATH - 1) & 1))))
        t.write(V.ARIA_PLAYER + BLUE, 8, DEATH)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "not in room 21 (room %d)", t.read(F.F_ROOM, 8))
        r["blue"] = t.read(G_BLUE, 8)
        want(r["blue"] == DEATH, "the unit read blue soul %d", r["blue"])
        t.write(ENEMY + 0x14, 16, 2000)
        hold = {"in": False, "none": False}

        def place():
            if hold["none"]:
                return                          # (D: another room; its sprites are its own)
            if hold["in"]:
                face = 1 if t.read(0x03001244 + 0x12, 16) & 0x10 else -1
                t.write(ENEMY + 4, 16, (t.read(F_X, 16) + face * 48 * 4) & 0xFFFF)
                t.write(ENEMY + 2, 16, t.read(F_Y, 16))
            else:
                t.write(ENEMY + 4, 16, t.read(F_X, 16) + 320 * 4)
                t.write(ENEMY + 2, 16, t.read(F_Y, 16))
            t.write(INVINC, 8, 40)
        for _ in range(20):
            place()
            t.run(1)
        rows = []

        def frame(key, tag):
            place()
            ex, ey = t.read(ENEMY + 4, 16), t.read(ENEMY + 2, 16)
            mp0 = t.read(S_MP, 16)
            t.keys(key)
            t.run(1)
            ents, _ = oam(t)
            raw = bytes(t.mem(0x07000000, 1024))
            bgx, bgy = t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2
            row = {"tag": tag, "on": t.read(G_ON, 8), "kind": t.read(CD, 8), "slot": t.read(CD + 2, 8),
                   "room": (t.read(0x0300002C, 8), t.read(F.F_ROOM, 8)),
                   "main": (t.read(FS, 8), t.read(FD, 8)), "de": read_de(t), "sx": t.read(S_X, 32),
                   "sy": t.read(S_Y, 32), "frames": t.read(S_FRAMES, 16), "bgx": bgx, "bgy": bgy,
                   "mp_before": mp0, "mp": t.read(S_MP, 16), "hits": t.read(BAL + 0x0A, 8),
                   "dealt": t.read(BAL + 8, 16), "ents": ents, "snd": snd(t), "enemy": (ex, ey),
                   "mtx": {m: [struct.unpack_from("<h", raw, (m * 4 + j) * 8 + 6)[0] for j in range(4)]
                           for m in range(32)}}
            if prof:
                row["prof"] = (t.read(PROF_END, 8), t.read(PROF + 4, 8))
            rows.append(row)
            return row

        def model_check(rr, tag, enemy_on):
            """The station's frame (blues.c death_step): the sickles out step (and leave the screen), then the main's
            count makes one in the lowest free place; each against the model."""
            bad = []
            for i in range(1, len(rr)):
                a, b = rr[i - 1], rr[i]

                def target(tt, b=b):
                    if tt != ENEMY_SLOT + 1:
                        return 0, 0, False
                    ex, ey = b["enemy"]
                    return ex << 14, ey << 14, True

                def choose(s_):
                    return ENEMY_SLOT + 1 if enemy_on else 0

                def gone(s_):
                    return M.de_off((s_["x"] >> 16) - b["bgx"], (s_["y"] >> 16) - b["bgy"])
                exp = []
                for s in a["de"]:
                    if not s["st"]:
                        exp.append(dict(s))
                        continue
                    s2 = M.de_sickle_step(ar, s, target, choose)
                    if gone(s2):
                        s2["st"] = 0
                    exp.append(s2)
                d = (a["main"][1] - 1) & 0xFF
                made = None
                if not d:
                    d = 0x38
                    free = [k for k in range(NS) if not exp[k]["st"]]
                    if free:
                        k = free[0]
                        rnd = (lambda salt, fr=b["frames"]: M.station_rand(fr, salt))
                        x = (b["sx"] >> 10) + (rnd(24) & 0x3F) - 32
                        y = (b["sy"] >> 10) - 32 + (rnd(25) & 0x3F) - 32
                        exp[k] = M.de_new(ar, x, y, rnd(26) & 0xFFFF, rnd(27) & 1)
                        if gone(exp[k]):
                            exp[k]["st"] = 0
                        made = k
                if b["main"] != (1, d):
                    bad.append((tag, i, "main", b["main"], (1, d)))
                for k in range(NS):
                    if not exp[k]["st"] and not b["de"][k]["st"]:
                        continue
                    got = tuple(b["de"][k][q] for q in SKEYS)
                    want_ = tuple(exp[k][q] for q in SKEYS)
                    if got != want_:
                        bad.append((tag, i, k, got, want_))
                b["made"] = made
            return bad

        def oam_check(rr, row):
            """Each frame's entries in its row: every sickle of the frame before (in its order) drawn turned, and each
            entry's matrix that sickle's."""
            bad = []
            for i in range(2, len(rr)):
                prev, x = rr[i - 1], rr[i]
                exp = []
                n = 0
                for s in prev["de"]:
                    if not s["st"]:
                        continue
                    fr = seq[min(s["age"], M.DE_ANIM_END)]
                    m = M.matrix(ar, s["rot"], s["sc"] << 13, s["right"])
                    for px, py, _, _, w, h, _ in spr.parts_fl(fr):
                        halves = [(py, 16), (py + 16, 16)] if h == 32 else [(py, h)]
                        for hy, hh in halves:
                            mx, my = M.mid_of(ar, s["x"], s["y"], s["rot"], s["sc"] << 13, s["right"],
                                              px + w // 2, hy + hh // 2)
                            e = (mx - prev["bgx"] - w, my - prev["bgy"] - hh, w, hh)
                            if -128 < e[0] < 240 and -64 < e[1] < 160:
                                exp.append((e, n, tuple(m)))
                    n += 1
                got = sorted(((e["x"], e["y"], e["w"], e["h"]), tuple(x["mtx"][e["mtx"]]) if e["mtx"] is not None
                              else None) for e in x["ents"] if e["row"] == row)
                want_ = sorted((e, m) for e, _, m in exp)
                if got != want_:
                    bad.append((i, got, want_))
                firsts = [e for e in x["ents"] if e["row"] == row]
                if exp and firsts and not any(e["mtx"] == 25 for e in firsts):
                    bad.append((i, "no entry turned with matrix 25"))
            return bad

        # K: R, then 180 frames with no enemy on the screen
        n0 = t.read(SND_STARTED, 16)
        frame(None, "-")
        k_rows = [frame("R", "K")] + [frame(None, "K") for _ in range(180)]
        r["first"] = k_rows[0]["main"]
        want(k_rows[0]["main"] == (1, 7) and k_rows[0]["kind"],
             "K: the press frame not Aria's (out, its count 8 - 1): %r", k_rows[0]["main"])
        bad = model_check(k_rows, "K", False)
        r["k_bad"] = bad[:4]
        want(not bad, "K: %d steps differ from the model (first %r)", len(bad), bad[:1])
        r["made"] = [i for i, x in enumerate(k_rows) if x.get("made") is not None]
        want(r["made"][:3] == [7, 63, 119], "K: sickles made on frames %r (7, 63, 119 expected)", r["made"])
        r["k_states"] = sorted({s["st"] for x in k_rows for s in x["de"]})
        want(3 in r["k_states"], "K: no sickle went on its way: states %r", r["k_states"])
        r["songs"] = songs(k_rows, n0)
        want([f for f, sid in r["songs"] if sid == 0x96][:3] == [7, 63, 119],
             "K: Aria's 0x96 not on the sickles' first frames: %r", r["songs"])
        drops = [i for i, x in enumerate(k_rows) if x["mp"] < x["mp_before"]]
        r["mp_drops"] = drops[:5]
        want(drops[:4] == [5, 11, 17, 23], "K: MP fell on frames %r (5, 11, 17, 23 expected)", drops[:6])
        slot = k_rows[-1]["slot"]
        r["slot"] = slot
        want(slot, "no free sprite graphics slot found for its pictures")
        row = 8 + slot - 1 if slot else -1
        bad = oam_check(k_rows, row)
        r["oam_bad"] = bad[:2]
        want(not bad, "K: on %d frames its entries or matrices are not the model's (first %r)", len(bad), bad[:1])
        # tiles: the entries of a frame with a grown sickle against the sheet's cells
        # (each entry of the last frame against the cells of the frames its sickles showed; the tiles are read now)
        tiles_bad, checked = 0, 0
        prev, x = k_rows[-2], k_rows[-1]
        cells = []
        for s in prev["de"]:
            if s["st"]:
                for px, py, sx, sy, w, h, _ in spr.parts_fl(seq[min(s["age"], M.DE_ANIM_END)]):
                    cells += [(sx, sy, w, 16), (sx, sy + 16, w, 16)] if h == 32 else [(sx, sy, w, h)]
        for e in x["ents"]:
            if e["row"] != row:
                continue
            ok = False
            for sx, sy, w, h in cells:
                if (w, h) != (e["w"], e["h"]):
                    continue
                good = True
                for rr_ in range(h // 8):
                    for cc in range(w // 8):
                        a = A_SHEET + delta + ((sy // 8 + rr_) * 16 + sx // 8 + cc) * 32 - 0x08000000
                        if bytes(t.mem(0x06010000 + (e["tile"] + 32 * rr_ + cc) * 32, 32)) != img[a:a + 32]:
                            good = False
                ok = ok or good
            checked += 1
            tiles_bad += 0 if ok else 1
        r["tiles"] = (checked, tiles_bad)
        want(checked and tiles_bad == 0, "K: %d of %d entries' tiles are not the sheet's cells", tiles_bad, checked)
        pal = bytes(t.mem(0x05000200 + 32 * row, 32)) if slot else b""
        a = A_PAL + delta - 0x08000000
        want(pal == img[a:a + 32], "K: its row %d does not hold its colours", row)
        # C: R twice with the sprite held 48 px in front of him
        hold["in"] = True
        frame("R", "-")
        frame(None, "-")
        intl = t.read(BAL + 6, 16)
        frac0 = t.read(W_FRAC + ENEMY_SLOT, 8)
        hits0, dealt0 = t.read(BAL + 0x0A, 8), t.read(BAL + 8, 16)
        c_rows = [frame("R", "C")] + [frame(None, "C") for _ in range(119)]
        bad = model_check(c_rows, "C", True)
        r["c_bad"] = bad[:4]
        want(not bad, "C: %d steps differ from the model (first %r)", len(bad), bad[:1])
        r["c_states"] = sorted({s["st"] for x in c_rows for s in x["de"]})
        r["targets"] = sorted({s["tgt"] for x in c_rows for s in x["de"] if s["st"] == 2})
        want(r["targets"] == [ENEMY_SLOT + 1], "C: the sickles sought %r (slot %d + 1 expected)", r["targets"],
             ENEMY_SLOT)
        bad = oam_check(c_rows, row)
        want(not bad, "C: on %d frames its entries or matrices are not the model's (first %r)", len(bad), bad[:1])
        hit_at = [i for i in range(1, len(c_rows)) if c_rows[i]["hits"] != c_rows[i - 1]["hits"]]
        r["hit_at"] = hit_at
        worth = DE_BASE + (DE_BASE >> 3) * (intl >> 1)
        ew, er = E.table(t.read(0x0300002C, 8), t.read(ENEMY + 0x1D, 8))
        worth = E.rule(worth, ELEMENTS, ew, er)[0]
        r["want_first"] = (worth + frac0) // K
        r["first_dealt"] = c_rows[hit_at[0]]["dealt"] - c_rows[hit_at[0] - 1]["dealt"] if hit_at else None
        want(hit_at, "C: the sickles never hit the sprite")
        want(r["first_dealt"] == r["want_first"], "C: its first hit dealt %r, not Aria's guardian worth %d (INT %d) "
             "/ %d = %d", r["first_dealt"], worth, intl, K, r["want_first"])
        gaps = [b - a for a, b in zip(hit_at, hit_at[1:])]
        r["gaps"] = gaps
        want(all(g >= 21 for g in gaps), "C: hits closer than Aria's wait 20 allows: %r", gaps)
        t.shot(os.path.join(out, "C.png"))
        # O: R again
        hold["in"] = False
        o_rows = [frame("R", "O")] + [frame(None, "O") for _ in range(3)]
        r["gone"] = [(x["main"][0], [s["st"] for s in x["de"]], x["kind"], x["on"],
                      len([e for e in x["ents"] if e["row"] == row])) for x in o_rows]
        want(all(g[0] == 0 and g[1] == [0] * NS and g[2] == 0 and g[3] == 0 for g in r["gone"])
             and r["gone"][-1][4] == 0, "O: not gone at once: %r", r["gone"])
        # S: seven at once (round 6)
        hold["in"] = True
        base_rows = [frame(None, "-") for _ in range(40)]
        r["s_base_lost"] = sum(1 for a, b in zip(base_rows, base_rows[1:]) if (b["frames"] - a["frames"]) & 0xFFFF != 1)
        made0 = t.read(DE_MADE, 8)
        s_rows = [frame("R", "S")]
        for _ in range(9):
            t.write(FD, 8, 1)
            s_rows.append(frame(None, "S"))
        r["s_out"] = [sum(1 for q in x["de"] if q["st"]) for x in s_rows]
        r["s_made"] = (t.read(DE_MADE, 8) - made0) & 0xFF
        want(r["s_out"][1:] == [1, 2, 3, 4, 5, 6, 7, 7, 7] and r["s_made"] == 7,
             "S: sickles out %r, made %d (one a frame to seven, then none)", r["s_out"], r["s_made"])
        s2 = [s_rows[-1]] + [frame(None, "S") for _ in range(40)]
        r["s_counts"] = [sum(1 for q in x["de"] if q["st"]) for x in s2]
        want(min(r["s_counts"]) == 7, "S: not seven out through the 40 frames: %r", r["s_counts"])
        lost = [i for i in range(1, len(s2)) if (s2[i]["frames"] - s2[i - 1]["frames"]) & 0xFFFF != 1]
        r["s_lost"] = lost
        want(not lost and not r["s_base_lost"], "S: frames lost with seven sickles out at %r (baseline %d)", lost,
             r["s_base_lost"])
        bad = oam_check(s2, row)
        r["s_oam_bad"] = bad[:2]
        want(not bad, "S: on %d frames its entries or matrices are not the model's (first %r)", len(bad), bad[:1])
        mtxs = sorted({e["mtx"] for e in s2[-1]["ents"] if e["row"] == row})
        r["s_mtx"] = mtxs
        want(len(mtxs) == 7 and 25 in mtxs, "S: the seven sickles' matrices %r (25 and six others expected)", mtxs)
        r["s_states"] = sorted({q["st"] for x in s2 for q in x["de"]})
        if prof:
            def spare(rr):
                sp = sorted(160 - x["prof"][0] for x in rr if x["prof"][0] < 160)
                lines = [x["prof"][1] for x in rr]
                return {"spare_mean": round(sum(sp) / max(1, len(sp)), 1), "spare_min": sp[0] if sp else None,
                        "souls_mean": round(sum(lines) / max(1, len(lines)), 1), "souls_max": max(lines)}
            r["s_prof"] = {"base": spare(base_rows), "seven": spare(s2[1:])}
        t.shot(os.path.join(out, "S.png"))
        frame("R", "-")
        hold["in"] = False
        for _ in range(3):
            frame(None, "-")
        # D: called again, then RIGHT through the hatch (as soma-souls-imp's D): the sickles out keep their places
        # about him across the room change (those still on the screen), seeking ones on their way
        d_rows = [frame("R", "D")] + [frame(None, "D") for _ in range(10)]
        hold["none"] = True
        for k in range(260):
            d_rows.append(frame("B" if 100 <= k < 104 else None if 104 <= k < 130 else "RIGHT", "D"))
            if d_rows[-1]["room"] != d_rows[0]["room"]:
                break
        d_rows += [frame(None, "D") for _ in range(10)]
        ch = [i for i in range(1, len(d_rows)) if d_rows[i]["room"] != d_rows[i - 1]["room"]]
        r["door"] = ch
        want(len(ch) == 1, "D: room changes at %r (one expected)", ch)
        if ch:
            i = ch[0]

            def offs(x):
                return [((s["x"] >> 16) - (x["sx"] >> 10), (s["y"] >> 16) - (x["sy"] >> 10)) if s["st"] else None
                        for s in x["de"]]
            a = offs(d_rows[i - 1])
            # the first frame after the door whose sickles moved (the station's step ran again)
            after = [x for x in d_rows[i:] if [s["st"] and (s["x"], s["y"]) for s in x["de"]]
                     != [s["st"] and (s["x"], s["y"]) for s in d_rows[i - 1]["de"]]]
            r["door_sickles"] = (a, offs(after[0]) if after else None)
            want(any(a), "D: no sickle out at the door")
            if after:
                b = offs(after[0])
                bad = [(p_, q) for p_, q in zip(a, b) if p_ and q and (abs(p_[0] - q[0]) > 4 or abs(p_[1] - q[1]) > 4)]
                want(not bad and any(q for p_, q in zip(a, b) if p_), "D: the sickles' places about him not kept at "
                     "the door: %r to %r", a, b)
    finally:
        t.close()
    return r


def soma_souls_de(check="soma-souls-de", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_DE_MUTATE", "")
    prof = bool(os.environ.get("SOMA_DE_PROF"))
    name = "soma-souls-de" + C.base_suffix(base) + ("-mut-" + mut if mut else "") + ("-prof" if prof else "")
    defs = dict({MUT_DEFINES[mut]: 1} if mut else {}, **({"SOMA_PROF": 1} if prof else {}))
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defs or None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["run"] = session(img, out, want, layout.load().aria_delta, prof)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-souls-de": soma_souls_de,
          "soma-souls-de-mars-demo": lambda: soma_souls_de("soma-souls-de-mars-demo", "mars-demo")}
