"""Round 5, lane O2d (docs/design/m8-soma-souls.md 33): Alastor, the sword that spins at enemies, on the station.
src/soma/blues.c ("Alastor", the familiars' shared moves, the drawer's turned objects), combat.c sc_blue_target.

soma-souls-al  vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA, Alastor (blue soul 23) owned and equipped in Aria's player block, his record written from it, a hand-over to
  s1-save-room and the walk to Sector 1 room 21 (he faces left). The room's sprite parked off the screen, Fusion's
  invincibility timer held.
  K  R for one frame, then 100 frames with no enemy on the screen. Aria (tools/spikes/soma-souls/blue_soul.py 23, the
     castle facing left and right, build/soma-combat/blue-23M/, blue-23Z/; the model tools/emu_checks/_familiar.py
     equals both runs on every step, its matrix on every frame and its box, tools/spikes/soma-souls/familiar_model.py
     al): song 0x19E; the sword at his whole pixel and feet - 16, its flip the opposite of his, growing 16 frames
     spinning by 0x100 (-0x100 facing left), then home and the hover, leaning with its move. Here: its state, +0xD,
     16.16 place, angle, scale and box flag the model's step from the frame before on every frame (the station's
     chance as blues.c computes it); song 0x19E; MP on frames 19, 39, 59, 79; its OAM entries on frames 2-100 the
     model's halves (each 32 x 16 half of its two 32 x 32 parts, affine double size, its middle the floor of its place
     plus Aria's forward matrix times the half's middle) and hardware matrix 25 Aria's (sub_0803E058) for its angle,
     scale and flip, both the frame before's; tiles the sheet's cells and its row Aria's colours.
  C  The room's sprite held 64 px in front of him, a seek begun (its state 4 and +0xD 60 written: Aria's chance, 2 in 128
     a frame, forced): it chooses the sprite and spins at a point 0 to 15 px over its origin (the model, step by step,
     its box 20 x 20 at its point, live from the seek to the frame it ends); one hit of Aria's guardian worth for base 25
     by lane R's rule with Alastor's elements (Slash, measured) through the unit's scale.
  O  R again: state 6, shrinking 16 frames spinning 16 x the spin (the model), then gone.
  F  Called facing right: its flip set (the opposite of his) and its spin +0x100, 20 frames the model's.
  D  Then RIGHT through the hatch (as soma-souls-imp's D): its place about him kept across the room change (within 4
     px for 8 frames; blues.c fam_door, a Reading).
soma-souls-al-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_AL_MUTATE), each must make the check fail:
  none      BLUES_MUT_NONE: the companions not built, R calls nothing (K fails).
  blind     BLUES_MUT_FAM_BLIND: no enemy is ever chosen (C fails).
  harmless  BLUES_MUT_FAM_HARMLESS: its box hurts nothing (C's hit fails).
  sameflip  BLUES_MUT_AL_SAMEFLIP: its flip his own, not the opposite (K's matrix and F fail).
  nosongs   BLUES_MUT_NO_SONGS: the blue souls' songs not played (K's 0x19E).
  nodoor    BLUES_MUT_FAM_NODOOR: its world place kept at a room change (D fails).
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
import layout  # noqa: E402

ALASTOR = 23
S_X, S_Y, S_FRAMES = 0x03006004, 0x03006008, 0x0300601C   # soma.c: his place (1/1024 px), his frame count
CD = 0x03006C00                   # blues.c struct Cd: +0 kind, +2 slot
FS, FD = 0x03006C16, 0x03006C17   # blues.c: the familiar's state, its +0xD
AL = 0x03006C18                   # blues.c struct Al: x, y, vx, vy, scale, rot, spin, right, starts, target, off, bx, by
A_SHEET, A_PAL = 0x081E3984, 0x0820B704   # vanilla Aria: its tiles (sheet, after the header), colours
AL_BASE, ELEMENTS = 25, 0x01
ENEMY_SLOT = 1
# its frame 0's halves: (sheet x, sheet y, the half's middle about it): parts (-16, -31) at (32, 0), (-16, -1) at (0, 0)
HALVES = [(32, 0, 0, -23), (32, 16, 0, -7), (0, 0, 0, 7), (0, 16, 0, 23)]
MUT_DEFINES = {"none": "BLUES_MUT_NONE", "blind": "BLUES_MUT_FAM_BLIND", "harmless": "BLUES_MUT_FAM_HARMLESS",
               "sameflip": "BLUES_MUT_AL_SAMEFLIP", "nosongs": "BLUES_MUT_NO_SONGS", "nodoor": "BLUES_MUT_FAM_NODOOR"}
KEYS = ("state", "d", "x", "y", "rot", "scale", "boxon")


def read_al(t):
    b = bytes(t.mem(AL, 0x20))
    x, y, vx, vy, sc, rot, spin = struct.unpack_from("<iiiiiHh", b, 0)
    return {"state": t.read(FS, 8), "d": t.read(FD, 8), "x": x, "y": y, "vx": vx, "vy": vy, "scale": sc, "rot": rot,
            "spin": spin, "right": b[0x18], "starts": b[0x19], "tgt": b[0x1A],
            "off": struct.unpack("b", b[0x1B:0x1C])[0], "bx": struct.unpack("b", b[0x1C:0x1D])[0],
            "by": struct.unpack("b", b[0x1D:0x1E])[0], "boxon": b[0x1E]}


def session(img_path, out, want, delta):
    img = open(img_path, "rb").read()
    ar = M.Arith(img, M.SINE_ARIA + delta)
    p = Play(img_path, out, "tmp-al")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        inv = V.ARIA_PLAYER + BLUE_INV + (ALASTOR - 1) // 2
        t.write(inv, 8, t.read(inv, 8) | (1 << (4 * ((ALASTOR - 1) & 1))))
        t.write(V.ARIA_PLAYER + BLUE, 8, ALASTOR)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "not in room 21 (room %d)", t.read(F.F_ROOM, 8))
        r["blue"] = t.read(G_BLUE, 8)
        want(r["blue"] == ALASTOR, "the unit read blue soul %d", r["blue"])
        t.write(ENEMY + 0x14, 16, 2000)
        hold = {"in": False, "none": False}

        def place():
            if hold["none"]:
                return                          # (D: another room; its sprites are its own)
            if hold["in"]:
                face = 1 if t.read(0x03001244 + 0x12, 16) & 0x10 else -1
                t.write(ENEMY + 4, 16, (t.read(F_X, 16) + face * 64 * 4) & 0xFFFF)
                t.write(ENEMY + 2, 16, t.read(F_Y, 16))
            else:
                t.write(ENEMY + 4, 16, t.read(F_X, 16) + 320 * 4)
                t.write(ENEMY + 2, 16, t.read(F_Y, 16))
            t.write(INVINC, 8, 40)
        for _ in range(20):
            place()
            t.run(1)
        rows = []

        def frame(key, tag, poke=None):
            place()
            if poke:
                poke()
            ex, ey = t.read(ENEMY + 4, 16), t.read(ENEMY + 2, 16)
            t.keys(key)
            t.run(1)
            ents, mtx = oam(t)
            bgx, bgy = t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2
            row = {"tag": tag, "on": t.read(G_ON, 8), "kind": t.read(CD, 8), "slot": t.read(CD + 2, 8),
                   "room": (t.read(0x0300002C, 8), t.read(F.F_ROOM, 8)), "al": read_al(t), "sx": t.read(S_X, 32), "sy": t.read(S_Y, 32), "frames": t.read(S_FRAMES, 16),
                   "bgx": bgx, "bgy": bgy, "mp": t.read(S_MP, 16), "hits": t.read(BAL + 0x0A, 8),
                   "dealt": t.read(BAL + 8, 16), "ents": ents, "mtx": mtx, "snd": snd(t), "enemy": (ex, ey)}
            rows.append(row)
            return row

        def model_check(rr, tag, enemy_on):
            bad = []
            for i in range(1, len(rr)):
                a, b = rr[i - 1], rr[i]
                s = dict(a["al"])
                home = (b["sx"] << 6, (b["sy"] << 6) - (40 << 16))

                def rnd(salt, fr=b["frames"]):
                    return M.station_rand(fr, salt)

                def target(tt, s_, b=b):
                    if tt == "choose":
                        return ENEMY_SLOT + 1 if enemy_on else 0
                    if tt != ENEMY_SLOT + 1:
                        return 0, 0, False
                    ex, ey = b["enemy"]
                    return ex << 14, ey << 14, True
                if b["al"]["state"] == 6 and a["al"]["state"] < 6:
                    s["state"] = 6                  # R again (blues_step): state 6 before its step
                s2 = M.al_step(ar, s, home, rnd, target)
                got = tuple(b["al"][k] for k in KEYS)
                exp = tuple(s2.get(k, 0) for k in KEYS)
                if s2["state"] == 0:
                    got, exp = got[:1], exp[:1]
                if s2["state"] == 5:
                    got += (b["al"]["tgt"], b["al"]["off"], b["al"]["bx"], b["al"]["by"])
                    exp += (s2["tgt"], s2["off"], s2["bx"], s2["by"])
                if got != exp:
                    bad.append((tag, i, got, exp))
            return bad

        def oam_check(rr, row):
            """Its entries (the frame before's place, angle and scale) and matrix 25, frame by frame."""
            bad = []
            for i in range(2, len(rr)):
                prev, x = rr[i - 1], rr[i]
                al = prev["al"]
                got = sorted((e["x"], e["y"], e["w"], e["h"]) for e in x["ents"] if e["row"] == row)
                if not al["state"] or al["scale"] <= 0:
                    exp = []
                else:
                    exp = []
                    for _, _, ox, oy in HALVES:
                        mx, my = M.mid_of(ar, al["x"], al["y"], al["rot"], al["scale"], al["right"], ox, oy)
                        exp.append((mx - prev["bgx"] - 32, my - prev["bgy"] - 16, 32, 16))
                    exp = sorted(e for e in exp if -128 < e[0] < 240 and -64 < e[1] < 160)
                if got != exp:
                    bad.append((i, "entries", got, exp))
                elif exp:
                    m = M.matrix(ar, al["rot"], al["scale"], al["right"])
                    if x["mtx"] != m:
                        bad.append((i, "matrix", x["mtx"], m))
            return bad

        # K: R, then 100 frames with no enemy on the screen
        mp0, n0 = t.read(S_MP, 16), t.read(SND_STARTED, 16)
        frame(None, "-")
        k_rows = [frame("R", "K")] + [frame(None, "K") for _ in range(100)]
        r["songs"] = songs(k_rows, n0)
        want(r["songs"][:1] == [(0, 0x19E)], "K: not Aria's song 0x19E on the press frame: %r", r["songs"])
        f0 = k_rows[0]["al"]
        r["first"] = f0
        want(f0["state"] == 1 and f0["x"] == (k_rows[0]["sx"] >> 10) << 16
             and f0["y"] == ((k_rows[0]["sy"] >> 10) - 16) << 16 and f0["rot"] == 0xFF00 and f0["spin"] == -0x100
             and f0["scale"] == 0x1000 and f0["right"] == 0,
             "K: frame 0 not Aria's (state 1 at his whole pixel, feet - 16, angle -0x100, scale 0x1000, its flip "
             "the opposite of his facing left): %r", f0)
        bad = model_check(k_rows, "K", False)
        r["k_states"] = sorted({x["al"]["state"] for x in k_rows})
        r["k_bad"] = bad[:4]
        want(not bad, "K: %d steps differ from the model (first %r)", len(bad), bad[:1])
        want(3 in r["k_states"], "K: it never hovered: states %r", r["k_states"])
        drops = [i for i, x in enumerate(k_rows) if x["mp"] < (k_rows[i - 1]["mp"] if i else mp0)]
        r["mp_drops"] = drops
        want(drops[:4] == [19, 39, 59, 79], "K: MP fell on frames %r (19, 39, 59, 79 expected)", drops[:6])
        slot = k_rows[-1]["slot"]
        r["slot"] = slot
        want(slot, "no free sprite graphics slot found for its pictures")
        row = 8 + slot - 1 if slot else -1
        bad = oam_check(k_rows, row)
        r["oam_bad"] = bad[:3]
        want(not bad, "K: on %d frames its entries or matrix are not the model's (first %r)", len(bad), bad[:1])
        # tiles: each half's 4 x 2 tiles the sheet's cell
        x = k_rows[-1]
        mine = sorted((e for e in x["ents"] if e["row"] == row), key=lambda e: e["tile"])
        tiles_bad, cells = 0, sorted({(sx, sy) for sx, sy, _, _ in HALVES})
        have = sorted({e["tile"] for e in mine})
        want(len(have) == 4, "K: its entries use %d cells (4 halves expected): %r", len(have), have)
        for e in mine:
            ok = False
            for sx, sy in cells:
                good = True
                for rr_ in range(2):
                    for cc in range(4):
                        got = bytes(t.mem(0x06010000 + (e["tile"] + 32 * rr_ + cc) * 32, 32))
                        a = A_SHEET + delta + ((sy // 8 + rr_) * 16 + sx // 8 + cc) * 32 - 0x08000000
                        if got != img[a:a + 32]:
                            good = False
                ok = ok or good
            tiles_bad += 0 if ok else 1
        r["tiles_bad"] = tiles_bad
        want(mine and tiles_bad == 0, "K: %d of its halves are not the sheet's cells", tiles_bad)
        pal = bytes(t.mem(0x05000200 + 32 * row, 32)) if slot else b""
        a = A_PAL + delta - 0x08000000
        want(pal == img[a:a + 32], "K: its row %d does not hold its colours", row)
        # C: the sprite 64 px in front of him, a seek begun
        hold["in"] = True
        frame(None, "-")
        intl = t.read(BAL + 6, 16)
        frac0 = t.read(W_FRAC + ENEMY_SLOT, 8)
        hits0, dealt0 = t.read(BAL + 0x0A, 8), t.read(BAL + 8, 16)

        def seek():
            t.write(FS, 8, 4)
            t.write(FD, 8, 60)
        c0 = dict(rows[-1])
        c0["al"] = dict(c0["al"], state=4, d=60)
        c_rows = [c0, frame(None, "C", seek)] + [frame(None, "C") for _ in range(69)]
        bad = model_check(c_rows, "C", True)
        r["c_bad"] = bad[:4]
        want(not bad, "C: %d steps differ from the model (first %r)", len(bad), bad[:1])
        r["c_states"] = [x["al"]["state"] for x in c_rows[1:]]
        r["target"] = c_rows[1]["al"]["tgt"]
        want(r["target"] == ENEMY_SLOT + 1, "C: it chose sprite %d (slot %d expected)", r["target"] - 1, ENEMY_SLOT)
        want(5 in r["c_states"], "C: it never flew at the sprite: states %r", r["c_states"][:10])
        bad = oam_check(c_rows[1:], row)
        want(not bad, "C: on %d frames its entries or matrix are not the model's (first %r)", len(bad), bad[:1])
        r["hits"] = t.read(BAL + 0x0A, 8) - hits0
        r["dealt"] = t.read(BAL + 8, 16) - dealt0
        r["hit_at"] = [i for i in range(1, len(c_rows)) if c_rows[i]["hits"] != c_rows[i - 1]["hits"]]
        worth = AL_BASE + (AL_BASE >> 3) * (intl >> 1)
        ew, er = E.table(t.read(0x0300002C, 8), t.read(ENEMY + 0x1D, 8))
        worth = E.rule(worth, ELEMENTS, ew, er)[0]
        r["want_dealt"] = (worth + frac0) // K
        want(r["hits"] == 1, "C: %d guardian hits on the sprite in 70 frames (1 expected: Aria's wait 60)", r["hits"])
        want(r["dealt"] == r["want_dealt"], "C: it dealt %d, not Aria's guardian worth %d (INT %d) / %d = %d",
             r["dealt"], worth, intl, K, r["want_dealt"])
        t.shot(os.path.join(out, "C.png"))
        # O: R again
        hold["in"] = False
        o_rows = [rows[-1], frame("R", "O")] + [frame(None, "O") for _ in range(19)]
        bad = model_check(o_rows, "O", False)
        r["o_states"] = [x["al"]["state"] for x in o_rows[1:]]
        want(not bad, "O: %d steps differ from the model (first %r)", len(bad), bad[:1])
        want(r["o_states"] == [6] * 16 + [0] * 4, "O: its states %r (6 for 16 frames, then gone)", r["o_states"])
        bad = oam_check(o_rows, row)
        want(not bad, "O: on %d frames its entries are not the model's (first %r)", len(bad), bad[:1])
        want(o_rows[-1]["kind"] == 0 and o_rows[-1]["on"] == 0, "O: not gone after its 16 frames")
        # F: called facing right
        for _ in range(3):
            frame("RIGHT", "-")
        for _ in range(15):
            frame(None, "-")
        f_rows = [frame("R", "F")] + [frame(None, "F") for _ in range(20)]
        f0 = f_rows[0]["al"]
        r["right_first"] = f0
        want(f0["state"] == 1 and f0["right"] == 1 and f0["spin"] == 0x100 and f0["rot"] == 0x100,
             "F: called facing right, not Aria's (its flip set, the opposite of his; spin 0x100): %r", f0)
        bad = model_check(f_rows, "F", False) + oam_check(f_rows, row)
        want(not bad, "F: %d steps or frames differ from the model (first %r)", len(bad), bad[:1])
        # D: on through the hatch to his right (as soma-souls-imp's D): its place about him kept
        d_rows = f_rows[-1:] + [frame(None, "D") for _ in range(20)]
        hold["none"] = True
        for k in range(260):
            d_rows.append(frame("B" if 100 <= k < 104 else None if 104 <= k < 130 else "RIGHT", "D"))
            if d_rows[-1]["room"] != d_rows[0]["room"]:
                break
        d_rows += [frame(None, "D") for _ in range(30)]
        ch = [i for i in range(1, len(d_rows)) if d_rows[i]["room"] != d_rows[i - 1]["room"]]
        r["door"] = ch
        want(len(ch) == 1, "D: room changes at %r (one expected)", ch)

        def off(x):
            return ((x["al"]["x"] >> 16) - (x["sx"] >> 10), (x["al"]["y"] >> 16) - (x["sy"] >> 10))
        if ch:
            i = ch[0]
            a = off(d_rows[i - 1])
            jump = [off(x) for x in d_rows[i:i + 8] if abs(off(x)[0] - a[0]) > 4 or abs(off(x)[1] - a[1]) > 4]
            want(not jump, "D: its place about him jumped at the room change: %r to %r", a, jump[:1])
            want(all(x["al"]["state"] for x in d_rows[i:]), "D: it went away at the door")
    finally:
        t.close()
    return r


def soma_souls_al(check="soma-souls-al", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_AL_MUTATE", "")
    name = "soma-souls-al" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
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


CHECKS = {"soma-souls-al": soma_souls_al,
          "soma-souls-al-mars-demo": lambda: soma_souls_al("soma-souls-al-mars-demo", "mars-demo")}
