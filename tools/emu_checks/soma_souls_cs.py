"""Round 5, lane O2c (docs/design/m8-soma-souls.md 27): Creaking Skull on the station. src/soma/blues.c ("Creaking
Skull" and the drawer's turned objects, cd_draw_rot) and its hooks in combat.c (guard_step, sc_draw, sc_transfer).

The model below is Aria's routines as read (SkillCreakingSkullUse 0x08030A24, its neck sub_08030754, its bite
sub_08030650, the matrices sub_0803E058 and sub_0803E968), run on the image's own tables. It is first held to Aria's
measured values (MODEL step: the constants below, from tools/spikes/soma-souls/blue_soul.py 14, the castle's 00-00:
--plan "R:3,none:40,B:3,none:150" --tag S facing left, build/soma-combat/blue-14S/), then the station is held to it.

soma-souls-cs  vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA, Creaking Skull (blue soul 14) owned and equipped in Aria's player block, his record written from it, a
  hand-over to s1-save-room and the walk to Sector 1 room 21 (he faces left). The room's sprite parked away, Fusion's
  invincibility timer held.
  K  R for one frame, then 70 frames: its state, record, count, scale and the three neck pieces' angles and places
     the model's frame by frame (from the call: growing 16 frames, then the waiting script); MP down on frames 11, 23,
     35; on frames 2-70 its entries in its slot's row the model's halves of the frame before (each piece's parts, a
     32 x 32 part as two 32 x 16 halves, affine double size, about the piece's place turned by its angle), the head's
     with matrix 25 and each piece's matrix Aria's (sub_0803E058) for its angle and scale; tiles the sheet's cells,
     the row Aria's colours.
  W  The room's sprite held at the head's place 40 frames while it waits: no hit (the waiting records have no bite).
  A  B for one frame with the sprite held at the head: the attacking script from the record index reached (as Aria),
     its records the model's, song 0x9B at the end of its record 3, the bite live 18 frames (records 5 and 6), one
     guardian hit on the sprite of Aria's worth for base 40.
  O  R again: gone at once.
  R  He turns right, R: the neck mirrored (the model facing right), and after he turns left again it stays on the right
     (Aria keeps the side of the call: measured, blue-14T).
soma-souls-cs-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

The station's frames are compared by its own count: a frame of the game's lag runs no step and repeats the row, so
rows equal to the one before are left out (every step changes the count, the state or the scale).

Mutations (SOMA_CS_MUTATE), each must make the check fail:
  none      BLUES_MUT_NONE: the companions not built, R calls nothing (K fails).
  idle      BLUES_MUT_CS_IDLE: it never attacks (A fails).
  harmless  BLUES_MUT_CS_HARMLESS: the bite hurts nothing (A fails).
  nosongs   BLUES_MUT_NO_SONGS: the blue souls' songs not played (A's 0x9B).
"""
import json
import os
import struct

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, ENEMY, F_X, F_Y, INVINC, SAVE_ROOM, TO_ROOM21, ROOM21
from . import frontend_common as F
from . import soma_elements as E
from .soma_souls_sk import oam, snd, songs, SND_STARTED, BLUE_INV, BLUE, G_ON, G_BLUE, S_MP, BG1X, BG1Y, BAL, W_FRAC, K
import layout  # noqa: E402

SKULL = 14
S_X, S_Y = 0x03006004, 0x03006008  # soma.c's state: his place, 1/1024 px
CD = 0x03006C00                   # blues.c struct Cd: +0 kind, +2 slot
CS = 0x03006C16                   # blues.c struct Cs (34 B)
CP = 0x03006E04                   # blues.c struct CsPos: 3 + 3 + 2 s32
# vanilla Aria (symbols.txt soma_a_cs_*, sa_aria_sine)
A_SPRITE, A_SHEET, A_PAL = 0x0823767C, 0x081E1974, 0x0820B674
A_REC, A_FRAMES, A_RADII, A_SINE = 0x080E1AA8, 0x080E1AF8, 0x080E1AFC, 0x080E0368
CS_BASE = 40
WAIT, ATTACK = [0, 1], [0, 2, 3, 4, 5, 6, 7, 0]
# Aria, measured (blue-14S, his place (172.25, 111), facing left, B on frame 43): the pieces' angles on frames 34 and
# 99, their places about his place on frame 16, the bite's on frames 99 and 100 (blue.json, rounded to 1/100 px).
ARIA_ANGLES = {34: (0xE060, 0x1F40, 0x5780), 99: (0x0A00, 0x63FA, 0xA14F)}
ARIA_PLACES = {16: ((-0.25, -20.0), (-17.22, -3.03), (-38.43, -24.24))}
ARIA_BITE = {99: (32.49, -9.85), 100: (10.13, -36.17)}
ARIA_LIVE = range(99, 117)        # its box live (+0x72 bit 1 clear) on these frames
MUT_DEFINES = {"none": "BLUES_MUT_NONE", "idle": "BLUES_MUT_CS_IDLE", "harmless": "BLUES_MUT_CS_HARMLESS",
               "nosongs": "BLUES_MUT_NO_SONGS"}


class Aria:
    """Aria's tables, read from the image."""

    def __init__(self, img, delta):
        self.b, self.d = img, delta
        self.sine = [self.u16(A_SINE + 2 * i) for i in range(0x400)]
        self.radii = [struct.unpack_from("<h", img, A_RADII + delta + 2 * k - 0x08000000)[0] for k in range(3)]
        self.frames = [img[A_FRAMES + delta + k - 0x08000000] for k in range(3)]
        self.spr_frames = self.u32(A_SPRITE + delta + 4, raw=True)

    def u16(self, a):
        return struct.unpack_from("<H", self.b, a + self.d - 0x08000000)[0]

    def u32(self, a, raw=False):
        return struct.unpack_from("<I", self.b, a - (0 if raw else -self.d) - 0x08000000)[0]

    def rec(self, i):
        a = A_REC + 10 * i
        return self.u16(a), self.u16(a + 2), [self.u16(a + 4 + 2 * k) for k in range(3)]

    def sin(self, a):
        a = (a + 8) & 0xFFFF
        neg = a & 0x8000
        if neg:
            a -= 0x8000
        if a & 0x4000:
            v = self.sine[(0x800F - a) >> 4] if (a & 0xFFFFBFF0) else 0x10000
        else:
            v = self.sine[a >> 4]
        return -v if neg else v

    def parts(self, f):
        """Frame f's parts: (x, y, sheet x, sheet y, w, h)."""
        fr = self.spr_frames + 16 * f - 0x08000000
        n, pp = self.b[fr + 5], struct.unpack_from("<I", self.b, fr + 12)[0] - 0x08000000
        return [struct.unpack_from("<bb", self.b, pp + 12 * i) + tuple(self.b[pp + 12 * i + 4:pp + 12 * i + 8])
                for i in range(n)]


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def tdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


class Model:
    """Aria's Creaking Skull, a frame at a time: step(his whole x, his feet y, his weapon's attack this frame)."""

    def __init__(self, A, right):
        self.A, self.right = A, right
        self.state, self.b, self.d, self.atk, self.allow, self.bite, self.sd, self.rec, self.scale = 1, 0, 0, 0, 0, 0, 0, 0, 0
        self.nk = [{"a": A.rec(0)[2][k], "step": 0, "n": 0, "st": 1} for k in range(3)]
        self.song = False
        self.pos, self.bpos = None, None

    def dir(self, a):
        return (-a if self.right else a - 0x8000) & 0xFFFF

    def step(self, hx, hy, swing):
        A, newrec, self.song = self.A, 0, False
        if self.allow and swing:
            self.atk, self.state, self.allow = 1, 3, 0
        s = self.state
        if s == 1:
            if self.scale <= 0xFFFF:
                self.scale += 0x1000
            else:
                self.state = 2
        elif s == 2:
            self.atk, self.state, self.allow = 0, 3, 1
        if s == 3:
            sc = ATTACK if self.atk else WAIT
            if self.b >= len(sc):
                self.state, self.b = 2, 0
            else:
                self.rec, newrec = sc[self.b], 1
                cnt, bite, _ = A.rec(self.rec)
                self.d, self.bite, self.state, s = cnt - 1, bite, 4, 4
        if s == 4:
            if self.d:
                self.d -= 1
            else:
                self.song = bool(self.atk and self.b == 3)
                self.state, self.b = 3, self.b + 1
        cnt, _, ang = A.rec(self.rec)
        pos = []
        for k, p in enumerate(self.nk):
            if p["st"] and newrec:
                p["st"] = 2
            if p["st"] == 2:
                p["step"], p["n"], p["st"] = tdiv(s16(ang[k] - p["a"]), cnt), cnt, 3
            if p["st"] == 3:
                p["a"] = (p["a"] + p["step"]) & 0xFFFF
                if p["n"]:
                    p["n"] -= 1
                else:
                    p["a"], p["st"] = ang[k], 1
            if k == 0:
                pos.append((hx << 16, (hy - 20) << 16))
            else:
                r = (A.radii[k] * self.scale) >> 16
                a = self.dir(self.nk[k - 1]["a"])
                pos.append((pos[k - 1][0] + r * A.sin(a + 0x4000), pos[k - 1][1] + r * A.sin(a)))
        self.pos, self.bpos = pos, None
        if self.bite:
            self.sd += 1
            r = 0x30 if self.sd & 1 else 0x10
            a = self.dir(self.nk[2]["a"])
            self.bpos = (pos[2][0] + r * A.sin(a + 0x4000), pos[2][1] + r * A.sin(a))
        return self.key()

    def key(self):
        return (self.state, self.b, self.d, self.rec, self.scale, tuple(p["a"] for p in self.nk))


def q8s(v):
    return v >> 8 if v >= 0 else -((-v) >> 8)


def amul(a, b):
    if not a or not b:
        return 0
    if a == 0x10000:
        return b
    if b == 0x10000:
        return a
    p = q8s(a) * q8s(b)
    if p < 0:
        p += 0xFF
    return (p >> 8) << 8


def matrix(A, rot, sc, mir):
    """Aria's OAM matrix (sub_0803E058, read) for a turn rot at scale sc (16.16), its first row negated mirrored."""
    sn, cs = A.sin(rot), A.sin(rot + 0x4000)
    iv = 0x7FFFFF if sc <= 0x400 else 0x10000 if sc == 0x10000 else int(0x10000 / q8s(sc)) << 8
    pa, pb = q8s(amul(cs, iv)), q8s(amul(sn, iv))
    if mir:
        pa, pb = -pa, -pb
    return [pa, pb, q8s(amul(-sn, iv)), q8s(amul(cs, iv))]


def halves(A, k, rot, sc, fx, fy, mir, bgx, bgy):
    """The station's entries for neck piece k: each part's halves, double size, (x, y, sheet x, sheet y)."""
    sn, cs = A.sin(rot), A.sin(rot + 0x4000)
    if rot in (0, 0x4000, 0x8000, 0xC000):
        m = {0: (sc, 0, 0, sc), 0x4000: (0, -sc, sc, 0), 0x8000: (-sc, 0, 0, -sc), 0xC000: (0, sc, -sc, 0)}[rot]
    else:
        m = ((sc >> 8) * (cs >> 8), ((-sn) >> 8) * (sc >> 8), (sc >> 8) * (sn >> 8), (cs >> 8) * (sc >> 8))
    out = []
    for x, y, sx, sy, w, h in A.parts(A.frames[k]):
        for half in (0, 16):
            ox, oy = x + 16, y + half + 8
            if mir:
                ox = -ox
            cx = (fx + m[0] * ox + m[1] * oy) >> 16
            cy = (fy + m[2] * ox + m[3] * oy) >> 16
            out.append((cx - bgx - 32, cy - bgy - 16, sx, sy + half))
    return out


def model_vs_aria(A, want):
    """MODEL: the model on Aria's own run (blue-14S) gives Aria's measured angles, places and bite."""
    m = Model(A, False)
    got = {}
    for f in range(130):
        m.step(172, 111, f == 43)
        if f in ARIA_ANGLES:
            want(tuple(p["a"] for p in m.nk) == ARIA_ANGLES[f], "MODEL: frame %d angles %r, Aria's %r", f,
                 [hex(p["a"]) for p in m.nk], [hex(a) for a in ARIA_ANGLES[f]])
        if f in ARIA_PLACES:
            pl = tuple((round(x / 65536.0 - 172.25, 2), round(y / 65536.0 - 111, 2)) for x, y in m.pos)
            want(pl == ARIA_PLACES[f], "MODEL: frame %d places %r, Aria's %r", f, pl, ARIA_PLACES[f])
        if f in ARIA_BITE:
            b = m.bpos and (round(m.bpos[0] / 65536.0 - 172.25, 2), round(m.bpos[1] / 65536.0 - 111, 2))
            want(b == ARIA_BITE[f], "MODEL: frame %d bite %r, Aria's %r", f, b, ARIA_BITE[f])
        got[f] = m.bpos is not None
    live = [f for f in range(130) if got[f]]
    want(live == list(ARIA_LIVE), "MODEL: the bite live on %r, Aria's 99-116", live)


def session(img_path, out, want, delta):
    img = open(img_path, "rb").read()
    A = Aria(img, delta)
    model_vs_aria(A, want)
    p = Play(img_path, out, "tmp-cs")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        inv = V.ARIA_PLAYER + BLUE_INV + (SKULL - 1) // 2
        t.write(inv, 8, t.read(inv, 8) | (1 << (4 * ((SKULL - 1) & 1))))
        t.write(V.ARIA_PLAYER + BLUE, 8, SKULL)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "not in room 21 (room %d)", t.read(F.F_ROOM, 8))
        r["blue"] = t.read(G_BLUE, 8)
        want(r["blue"] == SKULL, "the unit read blue soul %d", r["blue"])
        t.write(ENEMY + 0x14, 16, 2000)
        hold = {"at": None}

        def place():
            """The room's sprite: parked away, or held at the head's place (hold["at"])."""
            if hold["at"] is None:
                t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
                t.write(ENEMY + 2, 16, t.read(F_Y, 16))
            else:
                hx, hy = struct.unpack("<ii", bytes(t.mem(CP + 8, 4)) + bytes(t.mem(CP + 20, 4)))
                top, bot = struct.unpack("<hh", bytes(t.mem(ENEMY + 0x0A, 4)))
                left, right = struct.unpack("<hh", bytes(t.mem(ENEMY + 0x0E, 4)))
                t.write(ENEMY + 4, 16, (((hx >> 16) * 4) - (left + right) // 2) & 0xFFFF)
                t.write(ENEMY + 2, 16, (((hy >> 16) * 4) - (top + bot) // 2) & 0xFFFF)
            t.write(INVINC, 8, 40)
        for _ in range(20):
            place()
            t.run(1)
        rows = []

        def frame(key, tag):
            place()
            t.keys(key)
            t.run(1)
            ents, _ = oam(t)
            raw = bytes(t.mem(0x07000000, 1024))
            cs = bytes(t.mem(CS, 0x22))
            cp = struct.unpack("<8i", bytes(t.mem(CP, 32)))
            row = {"tag": tag, "key": key, "on": t.read(G_ON, 8), "kind": t.read(CD, 8), "slot": t.read(CD + 2, 8),
                   "state": cs[0], "b": cs[1], "d": cs[2], "atk": cs[3], "bite": cs[5], "right": cs[7], "rec": cs[8],
                   "scale": struct.unpack_from("<I", cs, 0xC)[0],
                   "ang": tuple(struct.unpack_from("<H", cs, 0x10 + 6 * k)[0] for k in range(3)),
                   "pos": [(cp[k], cp[3 + k]) for k in range(3)], "bpos": (cp[6], cp[7]),
                   "hx": t.read(S_X, 32) >> 10, "hy": t.read(S_Y, 32) >> 10, "mp": t.read(S_MP, 16),
                   "bgx": t.read(BG1X, 16) >> 2, "bgy": t.read(BG1Y, 16) >> 2, "ents": ents, "snd": snd(t),
                   "mtx": {m: [struct.unpack_from("<h", raw, (m * 4 + j) * 8 + 6)[0] for j in range(4)]
                           for m in range(32)},
                   "hits": t.read(BAL + 0x0A, 8), "dealt": t.read(BAL + 8, 16)}
            rows.append(row)
            return row
        # K: R for one frame, 70 frames
        mp0 = t.read(S_MP, 16)
        n0 = t.read(SND_STARTED, 16)
        for f in range(71):
            frame("R" if f == 0 else None, "K")
        k_rows = rows[:]
        slot = k_rows[-1]["slot"]
        r["slot"] = slot
        want(slot, "no free sprite graphics slot found for its pictures")
        row_pal = 8 + slot - 1 if slot else -1
        drops = [x for i, x in enumerate(k_rows) if x["mp"] < (k_rows[i - 1]["mp"] if i else mp0)]
        r["mp_drops"] = [k_rows.index(x) for x in drops]
        want(all(f in r["mp_drops"] for f in (11, 23, 35)), "K: MP fell on frames %r (11, 23 and 35 expected)",
             r["mp_drops"])
        # K's pictures: the entries of frames 2-70 against the frame before's state (the OAM shows the frame before's)
        bad, mbad = [], []
        for i in range(2, len(k_rows)):
            prev, x = k_rows[i - 1], k_rows[i]
            if prev["state"] == 0:
                continue
            exp, mats = [], {}
            for k in range(3):
                rot = prev["ang"][k]
                exp += [e + (k,) for e in halves(A, k, rot, prev["scale"], prev["pos"][k][0], prev["pos"][k][1], False,
                                                 prev["bgx"], prev["bgy"])]
                mats[k] = matrix(A, rot, prev["scale"], False)
            got = [e for e in x["ents"] if e["row"] == row_pal]
            gotk = sorted((e["x"], e["y"]) for e in got)
            if gotk != sorted((e[0], e[1]) for e in exp) or not all(e["affine"] and e["w"] == 32 and e["h"] == 16
                                                                     for e in got):
                bad.append((i, gotk, sorted((e[0], e[1]) for e in exp)))
                continue
            for k in range(3):
                ms = {e["mtx"] for e in got for w in exp if w[4] == k and (e["x"], e["y"]) == w[:2]}
                if len(ms) != 1 or (k == 2 and ms != {25}) or x["mtx"][ms.pop()] != mats[k]:
                    mbad.append((i, k))
        r["oam_bad"], r["mtx_bad"] = bad[:3], mbad[:5]
        want(not bad, "K: on %d frames its entries are not the model's halves (first %r)", len(bad), bad[:1])
        want(not mbad, "K: on %d frames a piece's matrix is not Aria's (first %r)", len(mbad), mbad[:3])
        # tiles and colours
        last, x = k_rows[-2], k_rows[-1]
        exp = []
        for k in range(3):
            exp += halves(A, k, last["ang"][k], last["scale"], last["pos"][k][0], last["pos"][k][1], False,
                          last["bgx"], last["bgy"])
        tiles_bad = 0
        mine = [e for e in x["ents"] if e["row"] == row_pal]
        for e in mine:
            m = [w for w in exp if w[:2] == (e["x"], e["y"])]
            if not m:
                continue
            sx, sy = m[0][2], m[0][3]
            for rr in range(2):
                for cc in range(4):
                    got = bytes(t.mem(0x06010000 + (e["tile"] + 32 * rr + cc) * 32, 32))
                    a = A_SHEET + delta + ((sy // 8 + rr) * 16 + sx // 8 + cc) * 32 - 0x08000000
                    if got != img[a:a + 32]:
                        tiles_bad += 1
        r["tiles_bad"] = tiles_bad
        want(mine and tiles_bad == 0, "K: %d of its tiles are not the sheet's cells", tiles_bad)
        pal = bytes(t.mem(0x05000200 + 32 * row_pal, 32)) if slot else b""
        a = A_PAL + delta - 0x08000000
        want(pal == img[a:a + 32], "K: its row %d does not hold its colours", row_pal)
        # W: the sprite at the head while it waits
        hold["at"] = "head"
        hits0 = t.read(BAL + 0x0A, 8)
        for f in range(40):
            frame(None, "W")
        r["wait_hits"] = t.read(BAL + 0x0A, 8) - hits0
        want(r["wait_hits"] == 0, "W: %d hits while it waits (its waiting records have no bite)", r["wait_hits"])
        # A: B with the sprite at the head
        intl = t.read(BAL + 6, 16)
        frac0 = t.read(W_FRAC + 1, 8)
        hits0, dealt0 = t.read(BAL + 0x0A, 8), t.read(BAL + 8, 16)
        n_a = t.read(SND_STARTED, 16)
        a0 = len(rows)
        for f in range(160):
            frame("B" if f == 0 else None, "A")
        att = rows[a0:]
        r["songs"] = songs(att, n_a)
        r["hits"] = t.read(BAL + 0x0A, 8) - hits0
        r["dealt"] = t.read(BAL + 8, 16) - dealt0
        worth = CS_BASE + (CS_BASE >> 3) * (intl >> 1)
        # its hit goes through combat.c sc_blue_box with Creaking Skull's elements (lane R's elements.c BLUE_EL[14]: none,
        # read), by the lead's table and Aria's rule (as soma-souls-witch)
        ew, er = E.table(t.read(0x0300002C, 8), t.read(ENEMY + 0x1D, 8))
        worth = E.rule(worth, 0, ew, er)[0]
        r["want_dealt"] = (worth + frac0) // K
        want(r["hits"] == 1, "A: %d guardian hits on the sprite at the head in one attack (1 expected)", r["hits"])
        want(r["dealt"] == r["want_dealt"], "A: it dealt %d, not Aria's guardian worth %d (INT %d) / %d = %d",
             r["dealt"], worth, intl, K, r["want_dealt"])
        t.shot(os.path.join(out, "A.png"))
        # O: R again
        hold["at"] = None
        frame("R", "O")
        gone = [(x["on"], x["state"], x["kind"], len([e for e in x["ents"] if e["row"] == row_pal]))
                for x in (frame(None, "O") for _ in range(3))]
        r["gone"] = gone
        want(all(g[:3] == (0, 0, 0) for g in gone) and gone[-1][3] == 0, "O: not gone at once: %r", gone)
        # R: facing right, then a turn left
        for f in range(3):
            frame("RIGHT", "-")
        for f in range(5):
            frame(None, "-")
        r0 = len(rows)
        frame("R", "R")
        for f in range(25):
            frame(None, "R")
        for f in range(2):
            frame("LEFT", "R")
        for f in range(12):
            frame(None, "R")
        rr_rows = rows[r0:]
        r["right_flags"] = sorted({x["right"] for x in rr_rows})
        want(r["right_flags"] == [1], "R: its side is not the call's (right) after his turn: %r", r["right_flags"])
        frame("R", "-")
    finally:
        t.close()
    # the states against the model, by the station's own count (lag frames repeat a row: left out)
    for name, seg, right in (("K/W/A", [x for x in rows if x["tag"] in "KWA"], False),
                             ("R", [x for x in rows if x["tag"] == "R"], True)):
        mdl, prev, n, first_bad, live = Model(A, right), None, 0, None, 0
        for x in seg:
            key = (x["state"], x["b"], x["d"], x["rec"], x["scale"], x["ang"], x["hx"])
            if key == prev:
                continue
            prev = key
            mk = mdl.step(x["hx"], x["hy"], x["key"] == "B")
            n += 1
            live += mdl.bpos is not None
            # its places about the first piece's (the step reads his place before his own move of the frame: his place
            # itself is the drawer's, read when drawn)
            p0, m0 = x["pos"][0], mdl.pos[0]
            rel = [(px - p0[0], py - p0[1]) for px, py in x["pos"]] + (
                [(x["bpos"][0] - p0[0], x["bpos"][1] - p0[1])] if mdl.bpos is not None else [])
            mrel = [(px - m0[0], py - m0[1]) for px, py in mdl.pos] + (
                [(mdl.bpos[0] - m0[0], mdl.bpos[1] - m0[1])] if mdl.bpos is not None else [])
            if first_bad is None and (key[:6] != mk or rel != mrel or abs((p0[0] >> 16) - x["hx"]) > 2):
                first_bad = (n, key[:6], mk)
        r["model_" + name] = {"steps": n, "first_bad": first_bad, "bite_steps": live}
        want(first_bad is None, "%s: the station differs from the model at step %r", name, first_bad)
        if name == "K/W/A":
            want(live == 18, "A: the bite live on %d steps (Aria's 18)", live)
            want(len([s_ for s_ in r["songs"] if s_[1] == 0x9B]) == 1, "A: songs %r (Aria's 0x9B once, at its record "
                 "3's end)", r["songs"])
    return r


def soma_souls_cs(check="soma-souls-cs", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_CS_MUTATE", "")
    name = "soma-souls-cs" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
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


CHECKS = {"soma-souls-cs": soma_souls_cs,
          "soma-souls-cs-mars-demo": lambda: soma_souls_cs("soma-souls-cs-mars-demo", "mars-demo")}
