"""Round 5, lane O2d (docs/design/m8-soma-souls.md 32): Imp, the familiar that flies at enemies, on the station.
src/soma/blues.c ("Imp", the familiars' shared moves and the companion drawer), combat.c sc_blue_target.

soma-souls-imp  vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA, Imp (blue soul 22) owned and equipped in Aria's player block, his record written from it, a hand-over to
  s1-save-room and the walk to Sector 1 room 21 (he faces left). The room's sprite parked off the screen, Fusion's
  invincibility timer held.
  K  R for one frame, then 100 frames with no enemy on the screen. Aria (tools/spikes/soma-souls/blue_soul.py 22, the
     castle facing left and right, build/soma-combat/blue-22M/, blue-22Z/; the model tools/emu_checks/_familiar.py
     equals both runs on every frame, tools/spikes/soma-souls/familiar_model.py): song 0x19E; the familiar at his whole
     pixel and feet - 16, rising 0.25 px; home (his place, 40 px up) by 1/32 of its distance a frame, its flip by its
     move; the hover; a seek by chance with no enemy: back home with +0xD 128. Here: its state, +0xD, 16.16 place, flip
     and frame equal the model's step from the frame before on every frame (the station's chance computed from soma.c's
     frame count as blues.c does); song 0x19E on the press frame; MP on frames 19, 39, 59, 79; on frames 2-100 its
     entries in its slot's row the frame before's parts about its whole pixel (mirrored when its flip is set); tiles the
     sheet's cells and its row Aria's colours.
  C  The room's sprite held 64 px in front of him, a seek begun (its state 4 and +0xD 60 written: Aria's chance, 2 in 256
     a frame, forced): it chooses the sprite (the only one on the screen) and flies at a point 16 to 23 px over its
     origin by 1/16 of the distance a frame (the model, step by step); its box (its frame's, mirrored) hits the sprite
     once (a guardian's hit, base 15, Aria's wait 60) for Aria's worth by lane R's rule with Imp's elements (Slash and
     Dark, measured: +0x131C4 = 0x11 on the press frame) through the unit's scale.
  O  R again: state 6 for 16 frames where it is, its frame kept, drawn on the first and every other frame after, then
     gone (state 0, combat.c's G.on 0, the drawer free).
  D  Called again, then RIGHT through the hatch into the save room: across the room change its place about him is kept
     (within 4 px: its own move of the frame), and it stays within 64 px of him after (blues.c fam_door; a Reading:
     Aria's entities keep their place on the screen, not measured at a door).
soma-souls-imp-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_IMP_MUTATE), each must make the check fail:
  none      BLUES_MUT_NONE: the companions not built, R calls nothing (K fails).
  blind     BLUES_MUT_FAM_BLIND: no enemy is ever chosen (C fails).
  harmless  BLUES_MUT_FAM_HARMLESS: its box hurts nothing (C's hit fails).
  noblink   BLUES_MUT_IM_NOBLINK: drawn every frame as it goes (O fails).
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
from .soma_souls_bp import rects, BSprite
import layout  # noqa: E402

IMP = 22
S_X, S_Y, S_FRAMES = 0x03006004, 0x03006008, 0x0300601C   # soma.c: his place (1/1024 px), his frame count
CD = 0x03006C00                   # blues.c struct Cd: +0 kind, +2 slot
FS, FD = 0x03006C16, 0x03006C17   # blues.c: the familiar's state, its +0xD
IM = 0x03006C18                   # blues.c struct Im: x, y, vx, vy (16.16), t, frame, right, starts, target, off
A_SPRITE, A_SHEET, A_PAL = 0x08237AC4, 0x081E3180, 0x0820B6E0   # vanilla Aria: its sprite, tiles, colours
IM_BASE, ELEMENTS = 15, 0x11
ENEMY_SLOT = 1
MUT_DEFINES = {"none": "BLUES_MUT_NONE", "blind": "BLUES_MUT_FAM_BLIND", "harmless": "BLUES_MUT_FAM_HARMLESS",
               "noblink": "BLUES_MUT_IM_NOBLINK", "nosongs": "BLUES_MUT_NO_SONGS", "nodoor": "BLUES_MUT_FAM_NODOOR"}


class ImSprite(BSprite):
    """Aria's Imp sprite, read from the image."""

    def __init__(self, img, delta):
        self.b, self.d = img, delta
        self.frames = self.u32(A_SPRITE + delta + 4)
        self.anims = self.u32(A_SPRITE + delta + 12)


def read_im(t):
    b = bytes(t.mem(IM, 0x18))
    x, y, vx, vy = struct.unpack_from("<iiii", b, 0)
    return {"state": t.read(FS, 8), "d": t.read(FD, 8), "x": x, "y": y, "vx": vx, "vy": vy, "t": b[0x10],
            "frame": b[0x11], "right": b[0x12], "starts": b[0x13], "tgt": b[0x14], "off": struct.unpack("b", b[0x15:0x16])[0]}


def session(img_path, out, want, delta):
    img = open(img_path, "rb").read()
    spr = ImSprite(img, delta)
    seq = spr.anim(0)
    ar = M.Arith(img, M.SINE_ARIA + delta)
    p = Play(img_path, out, "tmp-imp")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        inv = V.ARIA_PLAYER + BLUE_INV + (IMP - 1) // 2
        t.write(inv, 8, t.read(inv, 8) | (1 << (4 * ((IMP - 1) & 1))))
        t.write(V.ARIA_PLAYER + BLUE, 8, IMP)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "not in room 21 (room %d)", t.read(F.F_ROOM, 8))
        r["blue"] = t.read(G_BLUE, 8)
        want(r["blue"] == IMP, "the unit read blue soul %d", r["blue"])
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
        r["sprites"] = p.sprites()
        rows = []

        def frame(key, tag, poke=None):
            place()
            if poke:
                poke()
            ex, ey = t.read(ENEMY + 4, 16), t.read(ENEMY + 2, 16)
            t.keys(key)
            t.run(1)
            ents, _ = oam(t)
            im = read_im(t)
            bgx, bgy = t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2
            row = {"tag": tag, "on": t.read(G_ON, 8), "kind": t.read(CD, 8), "slot": t.read(CD + 2, 8), "im": im,
                   "room": (t.read(0x0300002C, 8), t.read(F.F_ROOM, 8)),
                   "sx": t.read(S_X, 32), "sy": t.read(S_Y, 32), "frames": t.read(S_FRAMES, 16), "bgx": bgx,
                   "bgy": bgy, "mp": t.read(S_MP, 16), "hits": t.read(BAL + 0x0A, 8), "dealt": t.read(BAL + 8, 16),
                   "ents": ents, "snd": snd(t), "enemy": (ex, ey), "enemy_after": (t.read(ENEMY + 4, 16),
                                                                                 t.read(ENEMY + 2, 16))}
            rows.append(row)
            return row

        def model_check(rr, tag, enemy_on):
            """Each step from the frame before (rr[0] is the first step's before), the station's chance."""
            bad = []
            for i in range(1, len(rr)):
                a, b = rr[i - 1], rr[i]
                s = dict(a["im"])
                home = (b["sx"] << 6, (b["sy"] << 6) - (40 << 16))

                def rnd(salt, fr=b["frames"]):
                    return M.station_rand(fr, salt)

                def target(tt, s_, b=b):
                    if tt == "choose":
                        if not enemy_on:
                            return 0
                        return ENEMY_SLOT + 1
                    if tt != ENEMY_SLOT + 1:
                        return 0, 0, False
                    ex, ey = b["enemy"]
                    return ex << 14, ey << 14, True
                s2 = M.imp_step(ar, s, home, rnd, target)
                got = tuple(b["im"][k] for k in ("state", "d", "x", "y", "right"))
                exp = tuple(s2[k] for k in ("state", "d", "x", "y", "right"))
                if s2["state"] == 5 or a["im"]["state"] == 4:
                    got += (b["im"]["tgt"], b["im"]["off"])
                    exp += (s2["tgt"], s2["off"])
                if got != exp:
                    bad.append((tag, i, got, exp))
                if b["im"]["frame"] != seq[b["im"]["t"] % M.IMP_LOOP] and b["im"]["state"] != 6:
                    bad.append((tag, i, "frame", b["im"]["frame"], seq[b["im"]["t"] % M.IMP_LOOP]))
            return bad

        # K: R, then 100 frames with no enemy on the screen
        mp0, n0 = t.read(S_MP, 16), t.read(SND_STARTED, 16)
        pre = frame(None, "-")
        k_rows = [frame("R", "K")] + [frame(None, "K") for _ in range(100)]
        r["songs"] = songs(k_rows, n0)
        want(r["songs"][:1] == [(0, 0x19E)], "K: not Aria's song 0x19E on the press frame: %r", r["songs"])
        f0 = k_rows[0]["im"]
        r["first"] = f0
        want(f0["state"] == 2 and f0["x"] == (k_rows[0]["sx"] >> 10) << 16
             and f0["y"] == (((k_rows[0]["sy"] >> 10) - 16) << 16) - 0x4000,
             "K: frame 0 not Aria's (state 2, his whole pixel, feet - 16.25): %r", f0)
        bad = model_check(k_rows, "K", False)
        r["k_states"] = sorted({x["im"]["state"] for x in k_rows})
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
        bad = []
        for i in range(2, len(k_rows)):
            prev, x = k_rows[i - 1], k_rows[i]
            im = prev["im"]
            exp = sorted(e[:4] for e in rects(spr, im["frame"], (im["x"] >> 16) - prev["bgx"],
                                              (im["y"] >> 16) - prev["bgy"], mirror=bool(im["right"])))
            got = sorted((e["x"], e["y"], e["w"], e["h"]) for e in x["ents"] if e["row"] == row)
            if got != exp:
                bad.append((i, got, exp))
        r["oam_bad"] = bad[:3]
        want(not bad, "K: on %d frames its entries are not Aria's parts about it (first %r)", len(bad), bad[:1])
        x = k_rows[-1]
        im = k_rows[-2]["im"]
        exp = rects(spr, im["frame"], (im["x"] >> 16) - k_rows[-2]["bgx"], (im["y"] >> 16) - k_rows[-2]["bgy"],
                    mirror=bool(im["right"]))
        tiles_bad, mine = 0, [e for e in x["ents"] if e["row"] == row]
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
        # C: the sprite 64 px in front of him, a seek begun
        hold["in"] = True
        frame(None, "-")
        intl = t.read(BAL + 6, 16)
        frac0 = t.read(W_FRAC + ENEMY_SLOT, 8)
        hits0, dealt0 = t.read(BAL + 0x0A, 8), t.read(BAL + 8, 16)

        def seek():
            t.write(FS, 8, 4)
            t.write(FD, 8, 60)
        c_rows = [rows[-1]]
        c_rows[0] = dict(c_rows[0])
        c_rows[0]["im"] = dict(c_rows[0]["im"], state=4, d=60)
        c_rows += [frame(None, "C", seek)] + [frame(None, "C") for _ in range(69)]
        bad = model_check(c_rows, "C", True)
        r["c_bad"] = bad[:4]
        want(not bad, "C: %d steps differ from the model (first %r)", len(bad), bad[:1])
        r["c_states"] = [x["im"]["state"] for x in c_rows[1:]]
        r["target"] = c_rows[1]["im"]["tgt"]
        want(r["target"] == ENEMY_SLOT + 1, "C: it chose sprite %d (slot %d expected)", r["target"] - 1, ENEMY_SLOT)
        want(5 in r["c_states"], "C: it never flew at the sprite: states %r", r["c_states"][:10])
        r["hits"] = t.read(BAL + 0x0A, 8) - hits0
        r["dealt"] = t.read(BAL + 8, 16) - dealt0
        hit_at = [i for i in range(1, len(c_rows)) if c_rows[i]["hits"] != c_rows[i - 1]["hits"]]
        r["hit_at"] = hit_at
        worth = IM_BASE + (IM_BASE >> 3) * (intl >> 1)
        ew, er = E.table(t.read(0x0300002C, 8), t.read(ENEMY + 0x1D, 8))
        worth = E.rule(worth, ELEMENTS, ew, er)[0]
        r["want_dealt"] = (worth + frac0) // K
        want(r["hits"] == 1, "C: %d guardian hits on the sprite in 70 frames (1 expected: Aria's wait 60)", r["hits"])
        want(r["dealt"] == r["want_dealt"], "C: it dealt %d, not Aria's guardian worth %d (INT %d) / %d = %d",
             r["dealt"], worth, intl, K, r["want_dealt"])
        t.shot(os.path.join(out, "C.png"))
        # O: R again
        hold["in"] = False
        o_rows = [frame("R", "O")] + [frame(None, "O") for _ in range(19)]
        r["o_states"] = [x["im"]["state"] for x in o_rows]
        r["o_d"] = [x["im"]["d"] for x in o_rows]
        want(r["o_states"] == [6] * 16 + [0] * 4, "O: its states %r (6 for 16 frames, then gone)", r["o_states"])
        still = {(x["im"]["x"], x["im"]["y"], x["im"]["frame"]) for x in o_rows[:16]}
        want(len(still) == 1, "O: it moved or changed frame as it went: %r", sorted(still)[:3])
        seen = []
        for i in range(1, 18):
            prev, x = o_rows[i - 1], o_rows[i]
            im = prev["im"]
            got = sorted((e["x"], e["y"], e["w"], e["h"]) for e in x["ents"] if e["row"] == row)
            exp = sorted(e[:4] for e in rects(spr, im["frame"], (im["x"] >> 16) - prev["bgx"],
                                              (im["y"] >> 16) - prev["bgy"], mirror=bool(im["right"])))
            seen.append(1 if got and got == exp else 0 if not got else -1)
        r["fade_seen"] = seen
        want(seen == [1, 0] * 8 + [0], "O: drawn %r (on the first and every other frame after)", seen)
        want(o_rows[-1]["kind"] == 0 and o_rows[-1]["on"] == 0, "O: not gone after its 16 frames")
        # D: called again, then RIGHT through the hatch into the save room: its place kept about him (a Reading)
        d_rows = [frame("R", "D")] + [frame(None, "D") for _ in range(40)]
        hold["none"] = True
        for k in range(260):                    # to the hatch, a swing at it (it opens as TO_ROOM21's B), through
            d_rows.append(frame("B" if 100 <= k < 104 else None if 104 <= k < 130 else "RIGHT", "D"))
            if d_rows[-1]["room"] != d_rows[0]["room"]:
                break
        d_rows += [frame(None, "D") for _ in range(30)]
        ch = [i for i in range(1, len(d_rows)) if d_rows[i]["room"] != d_rows[i - 1]["room"]]
        r["door"] = ch
        want(len(ch) == 1, "D: room changes at %r (one expected)", ch)

        def off(x):
            return ((x["im"]["x"] >> 16) - (x["sx"] >> 10), (x["im"]["y"] >> 16) - (x["sy"] >> 10))
        if ch:
            i = ch[0]
            r["door_offsets"] = [(d_rows[k]["room"], d_rows[k]["im"]["state"], off(d_rows[k]))
                                 for k in range(max(0, i - 3), min(len(d_rows), i + 4))]
            a = off(d_rows[i - 1])
            jump = [off(x) for x in d_rows[i:i + 8] if abs(off(x)[0] - a[0]) > 4 or abs(off(x)[1] - a[1]) > 4]
            want(not jump, "D: its place about him jumped at the room change: %r to %r", a, jump[:1])
            far = [k for k in range(i, len(d_rows)) if max(abs(v) for v in off(d_rows[k])) > 64]
            want(not far, "D: more than 64 px from him after the door on %d frames", len(far))
            want(all(x["im"]["state"] for x in d_rows[i:]), "D: it went away at the door")
    finally:
        t.close()
    return r


def soma_souls_imp(check="soma-souls-imp", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_IMP_MUTATE", "")
    name = "soma-souls-imp" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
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


CHECKS = {"soma-souls-imp": soma_souls_imp,
          "soma-souls-imp-mars-demo": lambda: soma_souls_imp("soma-souls-imp-mars-demo", "mars-demo")}
