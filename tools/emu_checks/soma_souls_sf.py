"""Round 6, lane O2 (docs/design/m8-soma-souls.md 50.3): Sky Fish, his prayer and its timed STR rise, on the station.
src/soma/blues.c ("Sky Fish"), souls.c (struct Dk +4 = 4: a soul holds his pose; the swing's ATK), combat.c (SF_STR
in the red souls' and the kick's STR), soma_gfx.c (the pose hook: Aria's player animation SOUL_POSE - 1).

The lead, 2026-11-20: "Sky Fish doesn't cost all his MP, it's just very expensive/second. Luck hardly works in vanilla
Aria, so disregard it". Aria (SkillSkyFishUse 0x0802F1A4, read; tools/spikes/soma-souls/blue_soul.py 21 --plan
"R:200,none:300" --mem 020131EE:12 --tag S and --plan "R:50,LEFT:30,none:260" --tag L, the castle's 00-00 facing left,
build/soma-combat/blue-21S/, blue-21L/): R held on the ground, 1 MP a frame from the frame after the press; his
animation 25 on the press frame and the next, 9 (he kneels) to frame 16, 52 (he prays) from 17; song 0x99 on the
press, 0x1A8 as he prays, 0x95 at the prayer's counts 0, 60 ...; his STR + (frames prayed >> 1) every frame, to 150 at
300 frames; let go: the rise held 241 frames (to frame E + 240), animation 10 on E + 1, a walk from E + 2.

soma-souls-sf  vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA, Sky Fish (blue soul 21) owned and equipped, his record written from it, a hand-over to s1-save-room and the
  walk to Sector 1 room 21 (he faces left). The room's sprite parked away, Fusion's invincibility timer held.
  D0 a Hornoad (spawned; the room's Zebesian is not weak to his uncharged swing) held before him, B: its health's fall
     from his swing (no rise).
  A  in the air (A held), R pressed: nothing (no prayer, no MP, no pose).
  K  R held 100 frames with 200 MP (LEFT too on frames 40-49): Sky Fish's state, his pose (SOUL_POSE) and the animation soma_gfx.c
     draws (25, 25, 9 x 15, then 52), struct Dk +4 = 4 throughout, MP one a frame from frame 1 (a regeneration tick
     allowed), STR + max(0, f - 17) >> 1 (SF_STR), the songs 0x99 (0), 0x1A8 (17), 0x95 (18, 78), his place still.
  E  let go, LEFT held: state 5 with 240 to run and the rise of the 82 frames prayed (41) on that frame, his pose 52
     still; 10 on the next (struct Dk +4 back to 0); his first step two frames after (as Aria's L: frame 53 = E + 3).
  D1 the swing again during the rise: its damage more than D0's (his ATK + 41).
  R  the rise: SF_STR 41 to frame E + 240, 0 and Sky Fish gone on E + 241 (the game's frames: soma.c's count).
  H  R held again 30 frames (the kneel and 13 of prayer), then a Hornoad on him with his invincibility let run out:
     his knockback (set after
     his update, so seen by Sky Fish on the next frame) ends the prayer with its rise (state 5), his pose and struct Dk
     +4 cleared (the knockback's own animation).
  C  R held 330 frames with 400 MP (his maximum 400): the prayer counts to 300 (frame 317), the state-4 frame 318
     (no MP after it), the rise 150; MP taken on frames 1 to 318 only.
  P  (round 6's playtest batch, 51.3) in K, its picture every frame: Aria's frames of its own sprite (animation 1 from
     frame 1 while he kneels, animation 0 while he prays), each part as the drawer's pieces (a 64-wide part as two
     32-wide ones), mirrored about his whole pixel and feet; its row Aria's colours.
  U  (51.3) after the rise: Alura Une worn (combat.c's G.blue 17), his HP 100: R held 30 frames: its flower drawn from
     the frame after the press, at full size (frames 17-29) Aria's frame 0 16 px behind him and 26 up, mirrored, every
     entry affine with matrix 25; its row its colours; let go: drawn that frame, gone the next (Aria's).
soma-souls-sf-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_SF_MUTATE), each must make the check fail:
  none     BLUES_MUT_NONE: the companions not built, R calls nothing (K fails).
  norise   BLUES_MUT_SF_NORISE: the prayer raises nothing (K's STR, E, D1, R fail).
  nolock   BLUES_MUT_SF_NOLOCK: a hit does not end the prayer (H fails).
  nopose   SOMA_GFX_MUT_NO_SOUL_POSE: soma_gfx.c draws no soul's pose (K's drawn animations fail).
  nosongs  BLUES_MUT_NO_SONGS: the blue souls' songs not played (K's songs fail).
  pic      BLUES_MUT_SF_NOPIC: its picture not drawn, as before (P fails).
  aupic    BLUES_MUT_AU_NOPIC: Alura Une's flower not drawn, as before (U fails).
"""
import json
import os
import struct

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, ENEMY, F_X, F_Y, INVINC, SAVE_ROOM, TO_ROOM21, ROOM21, ANIM, SPRITES
from .soma_exp import C_spawn, HORNOAD
from . import frontend_common as F
from .soma_souls_sk import snd, songs, oam, SND_STARTED, BLUE_INV, BLUE, G_ON, G_BLUE, S_MP, W_FRAC, BG1X, BG1Y
import layout  # noqa: E402

SKY_FISH = 21
S_X, S_Y, S_KNOCK, S_FRAMES = 0x03006004, 0x03006008, 0x03006003, 0x0300601C
SH_MAXMP = 0x0300612A
SF = 0x03006C16                   # blues.c struct Sf: +0 state, +1 d, +2 u16 c, +4 prayed, +5 t, +6 stand
SOUL_POSE, SF_STR = 0x03006EE0, 0x03006EE2
DK_ON = 0x030065DC                # souls.c struct Dk +4: 4 a soul holds his pose
SF_SPRITE, SF_PAL, AU_SPRITE, AU_PAL = 0x08236868, 0x0820B554, 0x082368A8, 0x0820B578   # vanilla Aria (51.3)
SOMA_HP, SH_MAXHP, CD = 0x03006030, 0x03006128, 0x03006C00
MUT_DEFINES = {"pic": "BLUES_MUT_SF_NOPIC", "aupic": "BLUES_MUT_AU_NOPIC",
               "none": "BLUES_MUT_NONE", "norise": "BLUES_MUT_SF_NORISE", "nolock": "BLUES_MUT_SF_NOLOCK",
               "nopose": "SOMA_GFX_MUT_NO_SOUL_POSE", "nosongs": "BLUES_MUT_NO_SONGS"}


class Spr:
    """An Aria sprite read from the image (frames +4: 16 B each, +5 parts, +12 parts' 12-byte records; animations +12)."""

    def __init__(self, img, a, delta):
        self.b, self.d = img, delta
        self.frames, self.anims = self.u32(a + delta + 4), self.u32(a + delta + 12)

    def u32(self, a):
        return struct.unpack_from("<I", self.b, a - 0x08000000)[0]

    def anim_frame(self, n, t):
        p = self.u32(self.anims + 4 * n)
        cnt = struct.unpack_from("<H", self.b, p - 0x08000000)[0]
        e = [(self.b[p + 4 + 4 * i - 0x08000000], self.b[p + 5 + 4 * i - 0x08000000]) for i in range(cnt)]
        for f, dur in e:
            if t < dur:
                return f
            t -= dur
        return e[-1][0]

    def pieces(self, f):
        """blues.c cd_layout's pieces of frame f: (x, y, w, h), a part wider than 32 as 32-wide pieces, a 32-tall one
        as halves, each placed by the part's flips."""
        fr = self.frames + 16 * f - 0x08000000
        n, parts, out = self.b[fr + 5], self.u32(self.frames + 16 * f + 12), []
        for i in range(n):
            q = self.b[parts - 0x08000000 + 12 * i:parts - 0x08000000 + 12 * i + 12]
            x, y = struct.unpack("bb", q[0:2])
            w, h, fl = q[6], q[7], (q[10] >> 1 & 1) | (q[10] & 1) << 1
            halves, cols = (2 if h == 32 else 1), (w // 32 if w > 32 else 1)
            pw, hh = w // cols, h // halves
            for kx in range(cols):
                for k in range(halves):
                    out.append((x + ((cols - 1 - kx) if fl & 1 else kx) * pw,
                                y + ((halves - 1 - k) if fl & 2 else k) * hh, pw, hh))
        return out


def placed(pcs, x0, y0, mirror):
    return sorted(((-(x + w) if mirror else x) + x0, y + y0, w, h) for x, y, w, h in pcs)


def session(img_path, out, want, delta):
    img = open(img_path, "rb").read()
    sfs, aus = Spr(img, SF_SPRITE, delta), Spr(img, AU_SPRITE, delta)
    p = Play(img_path, out, "tmp-sf")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        inv = V.ARIA_PLAYER + BLUE_INV + (SKY_FISH - 1) // 2
        t.write(inv, 8, t.read(inv, 8) | (1 << (4 * ((SKY_FISH - 1) & 1))))
        t.write(V.ARIA_PLAYER + BLUE, 8, SKY_FISH)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "not in room 21 (room %d)", t.read(F.F_ROOM, 8))
        r["blue"] = t.read(G_BLUE, 8)
        want(r["blue"] == SKY_FISH, "the unit read blue soul %d", r["blue"])
        t.write(ENEMY + 0x14, 16, 2000)
        hold = {"at": None, "inv": True, "spr": ENEMY, "hornoad": None, "harm": False}

        def place():
            for a in (ENEMY, hold["hornoad"]):
                if a is None:
                    continue
                if hold["at"] is not None and a == hold["spr"]:
                    fwd, up = hold["at"]
                    face = 1 if t.read(0x03001244 + 0x12, 16) & 0x10 else -1
                    top, bot = struct.unpack("<hh", bytes(t.mem(a + 0x0A, 4)))
                    left, right = struct.unpack("<hh", bytes(t.mem(a + 0x0E, 4)))
                    t.write(a + 4, 16, (t.read(F_X, 16) + face * fwd * 4 - (left + right) // 2) & 0xFFFF)
                    t.write(a + 2, 16, (t.read(F_Y, 16) - up * 4 - (top + bot) // 2) & 0xFFFF)
                else:
                    t.write(a + 4, 16, t.read(F_X, 16) + 160 * 4)
                    t.write(a + 2, 16, t.read(F_Y, 16))
                if a != ENEMY and not hold["harm"]:
                    t.write(a + 0x26, 8, 8)             # (its touch does not reach him)
            if hold["inv"]:
                t.write(INVINC, 8, 40)

        def frame(key, tag):
            place()
            mp0 = t.read(S_MP, 16)
            t.keys(key)
            t.run(1)
            sf = bytes(t.mem(SF, 8))
            row = {"tag": tag, "on": t.read(G_ON, 8), "state": sf[0], "d": sf[1], "c": sf[2] | sf[3] << 8,
                   "pose": t.read(SOUL_POSE, 8), "drawn": t.read(ANIM, 8), "dk": t.read(DK_ON, 8),
                   "str": t.read(SF_STR, 8), "mp_before": mp0, "mp": t.read(S_MP, 16), "x": t.read(S_X, 32),
                   "knock": t.read(S_KNOCK, 8), "snd": snd(t), "hp": t.read(ENEMY + 0x14, 16),
                   "cmb": t.read(0x03006200, 8), "frames": t.read(S_FRAMES, 16),
                   "slot": t.read(CD + 2, 8), "kind": t.read(CD, 8), "ents": oam(t)[0],
                   "x0": (t.read(S_X, 32) >> 10) - (t.read(BG1X, 16) >> 2),
                   "y0": (t.read(S_Y, 32) >> 10) - (t.read(BG1Y, 16) >> 2),
                   "right": bool(t.read(0x03001244 + 0x12, 16) & 0x10)}
            if hold["hornoad"] is not None:
                a = hold["hornoad"]
                row["hh"] = (t.read(a + 0x14, 16), t.read(a, 16), t.read(a + 0x1D, 8), t.read(a + 0x24, 8))
            return row

        def idle(n, key=None):
            t.keys(key)
            for _ in range(n):
                place()
                t.run(1)

        def hornoad(at):
            """A Hornoad spawned (mf SpriteSpawnPrimary's way), set up by Fusion over 4 frames, then held at `at`."""
            slot = C_spawn(t, HORNOAD, t.read(F_Y, 16) - 24 * 4, t.read(F_X, 16) + 160 * 4)
            want(slot is not None, "no free sprite slot for the Hornoad")
            hold["hornoad"] = SPRITES + (slot if slot is not None else 23) * 0x38
            for _ in range(4):
                frame(None, "-")
            hold["at"], hold["spr"] = at, hold["hornoad"]
            for _ in range(4):
                frame(None, "-")
            return hold["hornoad"]

        def hornoad_gone():
            if t.read(hold["hornoad"] + 0x1D, 8) == HORNOAD:
                t.write(hold["hornoad"], 16, 0)         # (unless Fusion removed it and gave its slot to another)
            hold["at"], hold["spr"], hold["hornoad"], hold["harm"] = None, ENEMY, None, False

        def swing(tag):
            """A Hornoad (the room's Zebesian is not weak to an uncharged swing) before him, B: its health's fall (the
            fraction carried for its slot cleared first)."""
            a = hornoad((10, 20))
            t.write(a + 0x14, 16, 2000)
            t.write(W_FRAC + (a - SPRITES) // 0x38, 8, 0)
            rows = [frame("B", tag) for _ in range(5)] + [frame(None, tag) for _ in range(36)]
            # its health's fall while the slot holds it (on the MARS base Fusion may remove it after the hit)
            d = 2000 - min([x["hh"][0] for x in rows if x["hh"][2] == HORNOAD and x["hh"][1] & 1] or [2000])
            hornoad_gone()
            return d, rows

        for _ in range(20):
            place()
            t.run(1)
        # D0: his swing with no rise
        r["d0"], _ = swing("D0")
        want(r["d0"] > 0, "D0: his swing did not hurt the sprite")
        # A: R in the air does nothing
        mp_a = t.read(S_MP, 16)
        a_rows = [frame("A", "A") for _ in range(3)] + [frame("A+R", "A") for _ in range(4)] + \
            [frame("A", "A") for _ in range(3)]
        idle(70)
        r["a"] = [(x["state"], x["pose"], x["dk"]) for x in a_rows]
        want(all(q == (0, 0, 0) for q in r["a"]) and t.read(S_MP, 16) >= mp_a,
             "A: R in the air began something: %r (MP %d to %d)", r["a"], mp_a, t.read(S_MP, 16))
        for _ in range(10):
            frame(None, "-")
        # K: R held 100 frames, LEFT too on frames 40-49 (200 MP, his maximum 200: more than the 99 it takes)
        t.write(SH_MAXMP, 16, 200)
        t.write(S_MP, 16, 200)
        for _ in range(3):
            frame(None, "-")
        n0 = t.read(SND_STARTED, 16)
        x0 = t.read(S_X, 32)
        k_rows = [frame("R+LEFT" if 40 <= i < 50 else "R", "K") for i in range(100)]
        states = [x["state"] for x in k_rows]
        want(states == [1] * 17 + [2] * 83, "K: its states %r (1 to frame 16, then 2)", states)
        poses = [x["pose"] - 1 for x in k_rows]
        want(poses == [25, 25] + [9] * 15 + [52] * 83, "K: his poses %r (Aria's 25, 25, 9 x 15, then 52)", poses)
        bad = [(i, x["drawn"], x["pose"] - 1) for i, x in enumerate(k_rows) if x["drawn"] != x["pose"] - 1]
        r["drawn_bad"] = bad[:4]
        want(not bad, "K: soma_gfx.c drew %d other animations (first %r)", len(bad), bad[:2])
        want(all(x["dk"] == 4 for x in k_rows), "K: struct Dk +4 not 4 throughout: %r", sorted({x["dk"] for x in k_rows}))
        drops = [x["mp_before"] - x["mp"] for x in k_rows]
        r["mp_drops"] = drops
        want(drops[0] <= 0 and all(d in (0, 1) for d in drops[1:]) and drops[1:].count(1) >= 97,
             "K: MP fell %r (none on the press, one a frame after)", drops)
        strs = [x["str"] for x in k_rows]
        want(strs == [max(0, i - 17) >> 1 for i in range(100)], "K: his STR's rise %r (max(0, f - 17) >> 1)", strs)
        r["songs"] = songs(k_rows, n0)
        want(r["songs"] == [(0, 0x99), (17, 0x1A8), (18, 0x95), (78, 0x95)],
             "K: songs %r (0x99 at 0, 0x1A8 at 17, 0x95 at 18 and 78)", r["songs"])
        # P (51.3): its picture: animation 1 while he kneels (from frame 1), 0 while he prays, Aria's frames
        row = 8 + k_rows[-1]["slot"] - 1 if k_rows[-1]["slot"] else -1
        bad = []
        for i in range(1, 100):
            x, pv = k_rows[i], k_rows[i - 1]                # (drawn from the frame before's state, as Aria draws it)
            f = sfs.anim_frame(1, i - 1) if i - 1 < 17 else sfs.anim_frame(0, (i - 1 - 17) % 74)
            exp = placed(sfs.pieces(f), pv["x0"], pv["y0"], not pv["right"])
            got = sorted((e["x"], e["y"], e["w"], e["h"]) for e in x["ents"] if e["row"] == row)
            if got != exp:
                bad.append((i, f, got[:3], exp[:3]))
        r["pic_bad"] = bad[:2]
        want(row >= 0 and not bad, "P: on %d frames its picture is not Aria's frame (first %r)", len(bad), bad[:1])
        a = SF_PAL + delta - 0x08000000
        want(row >= 0 and bytes(t.mem(0x05000200 + 32 * row, 32)) == img[a:a + 32], "P: its row does not hold its colours")
        moved = [i for i, x in enumerate(k_rows) if x["x"] != x0]
        want(not moved, "K: he moved on frames %r (no control while he prays)", moved[:5])
        t.shot(os.path.join(out, "K.png"))
        # E: let go, LEFT held
        e_rows = [frame("LEFT", "E") for _ in range(12)]
        e0 = e_rows[0]
        r["e0"] = {q: e0[q] for q in ("state", "d", "c", "str", "pose", "dk")}
        want((e0["state"], e0["d"], e0["c"], e0["str"], e0["pose"] - 1, e0["dk"]) == (5, 240, 82, 41, 52, 4),
             "E: the let-go frame %r (state 5, 240 to run, 82 prayed, rise 41, pose 52, Dk 4)", r["e0"])
        e1 = e_rows[1]
        want((e1["pose"] - 1, e1["drawn"], e1["dk"]) == (10, 10, 0), "E: the next frame's pose %r, drawn %d, Dk %d "
             "(10, 10, 0 expected)", e1["pose"] - 1, e1["drawn"], e1["dk"])
        step = [j for j, x in enumerate(e_rows) if x["x"] != e0["x"]]
        r["e_first_step"] = step[:1]
        want(step[:1] == [3], "E: his first step on frame E + %r (E + 3 as Aria's walk, frame 53 of L)", step[:1])
        want(all(x["pose"] == 0 for x in e_rows[2:]) and all(x["str"] == 41 for x in e_rows),
             "E: after: pose %r, rise %r", [x["pose"] for x in e_rows[2:]], [x["str"] for x in e_rows])
        # D1: the swing during the rise
        r["d1"], d1_rows = swing("D1")
        want(r["d1"] > r["d0"], "D1: his swing during the rise dealt %d, not more than %d without it", r["d1"], r["d0"])
        # R: the rise's end, 241 of the game's frames from E (soma.c's frame count: a lag frame is not one of them)
        fe = e0["frames"]
        while (t.read(S_FRAMES, 16) - fe) & 0xFFFF < 237:
            idle(1)
        tail = [frame(None, "R") for _ in range(6)]
        r["r_tail"] = [((x["frames"] - fe) & 0xFFFF, x["state"], x["str"]) for x in tail]
        want(all((st, sv) == ((5, 41) if gf <= 240 else (0, 0)) for gf, st, sv in r["r_tail"])
             and any(gf == 241 for gf, _, _ in r["r_tail"]),
             "R: the rise's last frames %r (41 to E + 240, gone on E + 241)", r["r_tail"])
        # H: a hit ends the prayer at once
        for _ in range(4):
            frame(None, "-")
        t.write(S_MP, 16, 80)
        hold["harm"] = True
        a = hornoad(None)                               # (spawned and parked first: R stays held from here)
        h_rows = [frame("R", "H") for _ in range(30)]
        hold["at"], hold["spr"] = (0, 12), a
        h_rows += [frame("R", "H") for _ in range(8)]
        hold["inv"] = False
        t.write(INVINC, 8, 0)
        h_rows += [frame("R", "H") for _ in range(12)]
        hold["inv"] = True
        hornoad_gone()
        hit = [i for i, x in enumerate(h_rows) if x["knock"]]
        r["h_hit"] = hit[:1]
        want(hit, "H: the sprite never hurt him")
        r["h_states"] = [q["state"] for q in h_rows]
        if hit:
            want(h_rows[hit[0] - 1]["state"] == 2 and h_rows[hit[0]]["state"] == 2,
                 "H: not praying when the hit came: %r", [q["state"] for q in h_rows[:hit[0] + 1]])
            x = h_rows[min(hit[0] + 1, len(h_rows) - 1)]   # (the knockback is set after his update: seen the next)
            r["h"] = {q: x[q] for q in ("state", "c", "str", "pose", "dk", "drawn")}
            want(x["state"] == 5 and x["str"] == x["c"] >> 1 and x["c"] and x["pose"] == 0 and x["dk"] == 0,
                 "H: on the hit's frame %r (state 5, its rise, pose and Dk cleared)", r["h"])
            want(all(q["state"] in (0, 5) for q in h_rows[hit[0] + 1:]), "H: the prayer went on after the hit: %r",
                 [q["state"] for q in h_rows[hit[0]:]])
        idle(260)
        # C: the 300-frame cap
        t.write(SH_MAXMP, 16, 400)
        t.write(S_MP, 16, 400)
        for _ in range(3):
            frame(None, "-")
        want(t.read(SF, 8) == 0, "C: Sky Fish still out before the cap's run (state %d)", t.read(SF, 8))
        mpc = t.read(S_MP, 16)
        c_rows = [frame("R", "C")]
        fc = c_rows[0]["frames"]
        while (t.read(S_FRAMES, 16) - fc) & 0xFFFF < 312:
            idle(1, "R")
        while (t.read(S_FRAMES, 16) - fc) & 0xFFFF < 329:
            c_rows.append(frame("R", "C"))
        at = {(x["frames"] - fc) & 0xFFFF: x for x in c_rows}       # by the game's frames from the press
        r["c"] = {f: (at[f]["state"], at[f]["c"], at[f]["d"], at[f]["str"], at[f]["mp"]) for f in (316, 317, 318, 319)}
        want((at[317]["state"], at[317]["c"]) == (2, 300) and (at[318]["state"], at[318]["d"], at[318]["str"])
             == (5, 241, 150) and (at[319]["d"], at[319]["str"]) == (240, 150),
             "C: the cap %r (frame 317 praying at 300; 318 state 5, 241, rise 150; 319 240)", r["c"])
        r["c_mp"] = (mpc, at[318]["mp"], at[329]["mp"])
        want(310 <= mpc - at[318]["mp"] <= 318 and at[329]["mp"] >= at[318]["mp"],
             "C: MP %r (318 taken by frame 318, a few back by regeneration; none after)", r["c_mp"])
        t.keys("none")
        # U (51.3): Alura Une's flower, held with his HP under its maximum
        idle(250)
        t.write(G_BLUE, 8, 17)
        t.write(S_MP, 16, 80)
        t.write(SOMA_HP, 16, 100)
        idle(4)
        u_rows = [frame("R", "U") for _ in range(30)]
        u_let = frame(None, "U")                        # (Aria still draws it on the let-go frame: blue-17F frame 70)
        u_off = frame(None, "U")
        r["u_kind"] = [x["kind"] for x in u_rows[:3]]
        urow = 8 + u_rows[-1]["slot"] - 1 if u_rows[-1]["slot"] else -1
        mine = [[e for e in x["ents"] if e["row"] == urow] for x in u_rows]
        r["u_drawn"] = [len(m) for m in mine]
        want(not mine[0] and all(mine[1:]), "U: the flower drawn %r (from the frame after the press)", r["u_drawn"])
        bad = []
        r["u_pos"] = [(x["x0"], x["y0"], x["right"]) for x in u_rows[14:18]]
        for i in range(17, 30):
            pv = u_rows[i - 1]
            exp = placed(aus.pieces(0), pv["x0"] + (-16 if pv["right"] else 16), pv["y0"] - 26, not pv["right"])
            got = sorted((e["x"], e["y"], e["w"], e["h"]) for e in mine[i])
            if got != exp or not all(e["affine"] and e["mtx"] == 25 for e in mine[i]):
                bad.append((i, got[:2], exp[:2]))
        r["u_bad"] = bad[:2]
        want(not bad, "U: on %d full-size frames the flower is not Aria's frame 0 behind him, affine (first %r)",
             len(bad), bad[:1])
        a = AU_PAL + delta - 0x08000000
        want(urow >= 0 and bytes(t.mem(0x05000200 + 32 * urow, 32)) == img[a:a + 32], "U: its row lacks its colours")
        want([e for e in u_let["ents"] if e["row"] == urow] and not [e for e in u_off["ents"] if e["row"] == urow]
             and u_off["kind"] == 0, "U: the flower not drawn on the let-go frame and gone the next (Aria's 70, 71)")
        t.keys("none")
    finally:
        t.close()
    return r


def soma_souls_sf(check="soma-souls-sf", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SF_MUTATE", "")
    name = "soma-souls-sf" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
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


CHECKS = {"soma-souls-sf": soma_souls_sf,
          "soma-souls-sf-mars-demo": lambda: soma_souls_sf("soma-souls-sf-mars-demo", "mars-demo")}
