"""Lane O, round 6 (docs/design/m8-soma-souls.md 41.5 and 41.7): the Biphron's hits as Aria's and the blasts' Fusion
explosion, in soma-reds5c's session (Sector 1 room 21, he faces left; the ground Zebesian of sprite slot 1 kept where
a part says, frozen, its health held at 500 or more).

soma-reds6       vanilla base; the soma-life image (hero units, hero-probe).
  B  Biphron (41.5): the floor made whole before him (as soma-reds5d B), the Zebesian kept 70 px before him on the
     floor, where Aria's Minotaur stood when measured (tools/spikes/soma-souls/nemesis_aria.py: 5 hits of 29, 13 frames
     apart). It is hit again every 13 frames while the fires touch it, at least four times (the Zebesian's box is
     smaller than the Minotaur's: the count is recorded, the spacing is Aria's).
  X  Zombie Soldier's grenade (41.7; Bomber Armor's bomb since round 6's playtest batch is Fusion's own Power Bomb,
     soma-reds-thrower 2, 42.2), on a whole floor: on the frame the blast goes off (80, Aria's) Fusion's
     particle table holds a new effect 0x0D (its super missile explosion with no sound or shake) at the middle of the
     blast's box (the slot's x, its y less 10, in sub-pixels), and Fusion's OAM shows its entries in row 3 within the
     two frames after; Aria's 0xD7 is the last song started that frame.
  R  Red Minotaur (41.8), the room's set as loaded (Sector 1 room 21): MP 150; the axe's angle Aria's rule on every frame
     0-97 and Aria's measured angle on its sample frames, its hit's middle (the point 26 px above his whole pixel + 80 px
     along the angle) within 1/64 px of Aria's measured, its matrix on the sample frames within 2% of Aria's; out frames
     0-97, gone on 98; the sprite kept at Aria's frame-40 hit place hit once. R1 the slot: struct Mino +0 the
     second-highest slot the set leaves free (else the highest), eight OAM entries in its palette row 8 + slot with its
     tiles, the slot's 64 tiles the sheet's cells, the row the soul's colours; the slot let go (+0 back to 0) after it.
     R2 the owner test: the bonk pieces put on that slot for the throw's frame: the axe takes the highest instead (with
     two free; none with one). R3 no slot free (the set made to take all eight for the throw's frame): +0 0, seven
     entries in row 2 from the red souls' tiles (the sheet's cells), the half left out the one nearest the point.
soma-reds6-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_REDS6_MUTATE), each must make the check fail:
  biphonce  REDS_MUT_BIPH_ONCE: one hit a sprite a Biphron, as before (B fails).
  noboom    REDS_MUT_TH_NO_EXPLOSION: no explosion (X fails).
  noslot    REDS_MUT_MINO_NO_SLOT: the axe never takes a slot (R1 fails).
  drophead  REDS_MUT_MINO_DROP_HEAD: drawn partly, the half farthest from the point is left out (R3 fails).
"""
import json
import os

from . import _common as C
from .soma_souls_red import hold_him, him, ENEMY
from .soma_reds5 import throw
from .soma_reds5c import keep_at, floor_value, Cells, wait_still, session as session_c, sheet_tiles
from .soma_souls_red import gfx_entry, keep_on, s16
from .soma_reds import sine16, SINE

MUTS = {"biphonce": "REDS_MUT_BIPH_ONCE", "noboom": "REDS_MUT_TH_NO_EXPLOSION", "noslot": "REDS_MUT_MINO_NO_SLOT",
        "drophead": "REDS_MUT_MINO_DROP_HEAD"}
BIPHRON, ZOMBIE, BOMBER = 37, 9, 47
K_BIPHRON, K_THROW = 0x30, 0x18
PARTICLES = 0x030007F8            # mf gParticleEffects[16], 12 B: status, anim counter, effect, stage, frames, -, u16 frame,
                                  # u16 y, u16 x
PE_EXPLOSION = 0x0D
BLAST = 80
ARIA_BIPH = {"hits": 5, "gap": 13}


def particles(t):
    b = bytes(t.mem(PARTICLES, 12 * 16))
    return [{"i": i, "status": b[12 * i], "effect": b[12 * i + 2], "y": int.from_bytes(b[12 * i + 8:12 * i + 10], "little"),
             "x": int.from_bytes(b[12 * i + 10:12 * i + 12], "little")} for i in range(16) if b[12 * i]]


def part_b(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    cells = Cells(t)
    fv = floor_value(t)
    frow = (hy + 8) // 16
    cells.put([(c, frow) for c in range((hx - 200) // 16, hx // 16 + 2)], fv)
    cells.put([(c, frow - j) for c in range((hx - 200) // 16, (hx - 16) // 16) for j in (1, 2)], 0)   # (no wall)
    _, _, mp0, rows = throw(p, BIPHRON, 120, 116, keep_at(t, -70, -14))
    cells.back()
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    hits = [f for f, h in dealt]
    gaps = [b - a for a, b in zip(hits, hits[1:])]
    r["B"] = {"dealt": dealt, "gaps": gaps, "aria": ARIA_BIPH}
    want(len(hits) >= 4 and all(g == ARIA_BIPH["gap"] for g in gaps),
         "B: the sprite 70 px before him not hit again every 13 frames (Aria's: 5 hits, 13 apart): %r", r["B"])
    wait_still(t, 60)
    return r


def part_x(p, img, want):
    """The blast's explosion, frame by frame (the throw driven here so the particle table is read each frame)."""
    from .soma_souls_red import clear_slots, CMB, SOMA_MP
    from .soma_reds5 import SND_LAST
    from .soma_reds5 import slots
    t = p.t
    r = {}
    hx, hy = him(t)
    cells = Cells(t)
    fv = floor_value(t)
    frow = (hy + 8) // 16
    cells.put([(c, frow) for c in range((hx - 200) // 16, hx // 16 + 2)], fv)        # (a whole floor before him)
    cells.put([(c, frow - j) for c in range((hx - 200) // 16, (hx - 16) // 16) for j in (1, 2)], 0)
    for soul in (ZOMBIE,):                              # (round 6's batch: Bomber Armor's is a Power Bomb, 42.2)
        clear_slots(t)
        t.write(CMB + 5, 8, soul)
        t.write(SOMA_MP, 16, 120)
        keep = keep_at(t, 100, -100)
        for _ in range(4):
            hold_him(t)
            keep()
            t.run(1)
        p0 = {(q["i"], q["effect"], q["x"], q["y"]) for q in particles(t)}
        t.keys("UP+B")
        found, oam3, snd, place = None, [], None, None
        for f in range(BLAST + 8):
            if f == 2:
                t.keys("none")
            hold_him(t)
            keep()
            t.run(1)
            sl = next((s for s in slots(t) if s["on"] == K_THROW), None)
            if sl is not None:
                place = ((sl["x"] >> 10) * 4, ((sl["y"] >> 10) - 10) * 4, f)
            new = [q for q in particles(t) if (q["i"], q["effect"], q["x"], q["y"]) not in p0 and q["effect"] == PE_EXPLOSION]
            if new and found is None:
                found = (f, new[0]["x"], new[0]["y"], place)
                snd = t.read(SND_LAST, 16)
            if found is not None and f <= found[0] + 2:
                oam = bytes(t.mem(0x07000000, 1024))
                oam3.append(sum(1 for i in range(128) if (oam[8 * i + 1] & 3) != 2
                                and (int.from_bytes(oam[8 * i + 4:8 * i + 6], "little") >> 12) == 3
                                and 0xE0 <= (int.from_bytes(oam[8 * i + 4:8 * i + 6], "little") & 0x3FF) < 0x140))
        r[soul] = {"found": found, "snd": snd and hex(snd), "oam3": oam3}
        want(found is not None and found[0] == BLAST and found[3] is not None and (found[1], found[2]) == found[3][:2],
             "X %d: no Fusion explosion (0x0D) at the blast's middle on frame %d: %r", soul, BLAST, r[soul])
        want(snd == 0xD7, "X %d: not Aria's 0xD7 the frame the blast goes off: %r", soul, snd)
        want(any(oam3), "X %d: no OAM entry of the explosion (row 3, its tiles) after it: %r", soul, oam3)
        wait_still(t, 40)
    cells.back()
    wait_still(t, 20)
    return r


# ---- R: Red Minotaur (41.8) ----
MINO, K_MINO, MINO_GFX = 48, 0x3C, 5
MINO_S = 0x03006EC0               # reds.c struct Mino: +0 slot + 1, +4 u16 frames slotted, +6 partly, +8 dropped, +A halves
SIDE_TRAIL = 0x03006600           # per slot k: +8k the angle (u16) and turn (s16)
SET_IDS, SET_SLOTS = 0x03000680, 0x0300068F
GFX_LEN = 0x082E4A50              # mf sSpritesGraphicsLength (u32 by sprite id - 0x10; the same place on MARS)
BK_ON, BK_SLOT = 0x03006D80, 0x03006D83
SOUL_GFX = 0x080E13BC             # vanilla Aria: soul graphics, 12 B (+8 its sprite)
# Aria, measured (red_soul.py "Red Minotaur", thrown left, MP raised): the axe's angle (+0x2C) on sample frames, its hit's
# middle relative to his whole pixel, the axe's matrix; out frames 0-97
MINO_ANG = {0: 51200, 1: 53184, 2: 55104, 15: 8704, 16: 9728, 17: 10688, 40: 15104, 79: 10752, 80: 7680, 81: 4544,
            90: 47616, 96: 38400, 97: 37312}
MINO_HIT = {0: (-78.462, -41.607), 1: (-74.097, -56.16), 16: (64.257, -73.655), 40: (79.398, -35.792),
            79: (68.618, -67.128), 90: (-79.133, -14.262)}
MINO_MTX = {1: [-392, 2008, 2008, 392], 2: [-384, 948, 948, 384], 16: [-85, -94, -94, 85], 40: [-9, -127, -127, 9],
            80: [-65, -109, -109, 65], 90: [-11, 290, 290, 11]}
MINO_LAST = 97


def mino_rule(n):
    """Aria's angle on frames 0 .. n-1, thrown left (SkillRedMinotaurUse, read)."""
    a, v, acc, sc, st, d, out = 0xC000, 0x800, -0x40, 0, 1, 80, []
    for _ in range(n):
        if st <= 2:
            if st == 1:
                if sc > 0x1FFFF:
                    st = 2
                else:
                    sc += 0x2000
            a, v = (a + v) & 0xFFFF, v + acc
            if d:
                d -= 1
            else:
                st = 3
        else:
            a, v = (a + v) & 0xFFFF, v - 2 * acc
            if sc > 0:
                sc -= 0x2000
            else:
                st = 4
        out.append(a)
    return out


def set_free(t, img):
    used = 0
    for i in range(15):
        sid, first = t.read(SET_IDS + i, 8), t.read(SET_SLOTS + i, 8) & 7
        if sid == 0x10 or sid < 0x10:
            continue
        n = (int.from_bytes(img[GFX_LEN - 0x08000000 + 4 * (sid - 0x10):][:4], "little") + 0x7FF) >> 11
        for sl in range(first, min(first + n, 8)):
            used |= 1 << sl
    return [sl for sl in range(7, -1, -1) if not used >> sl & 1]      # highest first


def mino_parts(img, delta):
    """Entry 5's frame 0: each part's (x, y) offset (signed bytes), from the image."""
    spr = int.from_bytes(img[SOUL_GFX + delta - 0x08000000 + 12 * MINO_GFX + 8:][:4], "little") - 0x08000000
    fr = int.from_bytes(img[spr + 4:][:4], "little") - 0x08000000
    np_, parts = img[fr + 5], int.from_bytes(img[fr + 12:][:4], "little") - 0x08000000
    sb = lambda v: v - 256 if v > 127 else v  # noqa: E731
    return [(sb(img[parts + 12 * i]), sb(img[parts + 12 * i + 1])) for i in range(np_)]


def oam_row(t, row):
    oam = bytes(t.mem(0x07000000, 1024))
    out = []
    for i in range(128):
        a0, a2 = int.from_bytes(oam[8 * i:8 * i + 2], "little"), int.from_bytes(oam[8 * i + 4:8 * i + 6], "little")
        if (a0 >> 8) & 3 == 2 or (a2 >> 12) != row:
            continue
        out.append(a2 & 0x3FF)
    return out


def mino_throw(p, img, want, name, before=None, after_press=None, frames=100):
    """One axe, thrown left; per frame its slot state, angle, Mino, OAM rows, its matrix. before(): on the throw's
    frame only (put back by after_press() after it)."""
    from .soma_souls_red import clear_slots, CMB, SOMA_MP
    from .soma_reds5 import slots
    t = p.t
    clear_slots(t)
    t.write(CMB + 5, 8, MINO)
    t.write(SOMA_MP, 16, 200)
    park = keep_at(t, 200, 0)                           # (out of the axe's sweep: 80 + 32 px about the point)
    for _ in range(4):
        hold_him(t)
        park()
        t.run(1)
    hx, hy = him(t)
    mp0 = t.read(SOMA_MP, 16)
    rows = []
    t.keys("UP+B")
    for f in range(frames):
        if f == 2:
            t.keys("none")
        hold_him(t)
        if 30 <= f <= 60:
            keep_on(t, int((hx + MINO_HIT[40][0]) * 4), int((hy + MINO_HIT[40][1]) * 4))
            t.write(ENEMY + 0x32, 8, 30)
            t.write(ENEMY + 0x2C, 8, 0)
            t.write(ENEMY + 0x14, 16, 2000)              # (no kill: a kill's LEVEL UP would stand the world still)
        else:
            park()
        if f == 0 and before:
            before()
        h0 = t.read(ENEMY + 0x14, 16)
        t.run(1)
        if f == 1 and after_press:
            after_press()
        sl = next((k for k, s in enumerate(slots(t)) if s["on"] == K_MINO), None)
        m = bytes(t.mem(MINO_S, 12))
        mtx = None
        if sl is not None:
            mt = bytes(t.mem(0x07000000, 1024))
            i = 31 - sl
            mtx = [s16(int.from_bytes(mt[32 * i + o:32 * i + o + 2], "little")) for o in (6, 14, 22, 30)]
        rows.append({"f": f, "k": sl, "ang": t.read(SIDE_TRAIL + 8 * sl, 16) if sl is not None else None,
                     "mino": m.hex(), "slot": m[0], "dropped": m[8], "halves": m[10], "mtx": mtx,
                     "hit": h0 - t.read(ENEMY + 0x14, 16), "mp": t.read(SOMA_MP, 16),
                     "row2": oam_row(t, 2), "rows": {r: oam_row(t, r) for r in range(8, 16)}})
    return hx, hy, mp0, rows


def mino_common(p, img, want, name, hx, hy, mp0, rows):
    tab = SINE + p.delta - 0x08000000
    sine = lambda a: sine16(lambda i: int.from_bytes(img[tab + 2 * i:tab + 2 * i + 2], "little"), a)  # noqa: E731
    r = {}
    want(mp0 - rows[1]["mp"] in (150, 149), "%s: UP+B did not throw for 150 MP: %r", name, (mp0, rows[1]["mp"]))
    on = [q["f"] for q in rows if q["k"] is not None]
    r["frames"] = (min(on, default=None), max(on, default=None))
    want(on and min(on) == 0 and max(on) == MINO_LAST and on == list(range(MINO_LAST + 1)),
         "%s: the axe not out frames 0-%d: %r", name, MINO_LAST, r["frames"])
    rule = mino_rule(MINO_LAST + 1)
    bad = [q["f"] for q in rows if q["k"] is not None and q["ang"] != rule[q["f"]]]
    want(not bad and all(rule[f] == a for f, a in MINO_ANG.items()),
         "%s: its angle not Aria's rule (or the rule not Aria's measured): %r", name, bad[:3])
    hits = {f: (sine(rule[f]) * 80 / 65536.0, sine(rule[f] - 0x4000) * 80 / 65536.0 - 26) for f in MINO_HIT}
    r["hit_places"] = {f: (round(x, 3), round(y, 3)) for f, (x, y) in hits.items()}
    want(all(abs(hits[f][0] - x) <= 1 / 64 and abs(hits[f][1] - y) <= 1 / 64 for f, (x, y) in MINO_HIT.items()),
         "%s: its hit's middle not Aria's measured: %r", name, r["hit_places"])
    mbad = []
    for f, want_m in MINO_MTX.items():
        got = rows[f]["mtx"]
        if got is None or any(abs(g - w_) > max(3, abs(w_) // 50) for g, w_ in zip(got, want_m)):
            mbad.append((f, got, want_m))
    r["mtx_bad"] = mbad
    want(not mbad, "%s: its matrix not Aria's (within 2%%): %r", name, mbad[:2])
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    r["dealt"] = dealt
    want(len(dealt) == 1 and 30 <= dealt[0][0] <= 60, "%s: the sprite at its frame-40 hit place not hit once: %r", name, dealt)
    return r


def part_r(p, img, want):
    t = p.t
    res = {}
    cells = sheet_tiles(img, p.delta, MINO_GFX)
    pal = img[gfx_entry(img, p.delta, MINO_GFX, 1):][:32]
    free = set_free(t, img)
    res["free"] = free
    want(free, "R: no slot free in room 21 (the slot path cannot be shown here): %r", free)
    exp = (free[1] if len(free) >= 2 else free[0]) if free else None
    # R1: the slot
    hx, hy, mp0, rows = mino_throw(p, img, want, "R1")
    r = res["R1"] = mino_common(p, img, want, "R1", hx, hy, mp0, rows)
    r["slot"] = rows[1]["slot"]
    want(exp is not None and rows[1]["slot"] == exp + 1, "R1: the axe not in the second-highest free slot (else the "
         "highest): %r of %r", rows[1]["slot"], free)
    if exp is not None:
        row, base = 8 + exp, 0x200 + 0x40 * exp
        n = [len(q["rows"][row]) for q in rows[20:24]]
        tiles_ok = all(base <= tl < base + 0x40 for q in rows[20:24] for tl in q["rows"][row])
        r["entries"] = n
        hv = [q["halves"] for q in rows[20:24]]
        r["halves"] = hv
        want(n == hv and min(n) >= 4 and tiles_ok, "R1: the halves drawn (on the screen of eight) not all in row %d with "
             "the slot's tiles: %r", row, (n, hv))
        want(rows[60]["slot"] == exp + 1, "R1: the slot not held through the swing")
        want(rows[-1]["slot"] == 0, "R1: the slot not let go after the axe: %r", rows[-1]["slot"])
    wait_still(t, 30)
    # the slot's tiles and colours, read while an axe is out (thrown again, looked at on frame 20)
    if exp is not None:
        base, row = 0x200 + 0x40 * exp, 8 + exp
        seen = {}

        def look():
            seen["tiles"] = [bytes(t.mem(0x06010000 + 32 * (base + c), 32)) for c in range(0x40)]
            seen["pal"] = bytes(t.mem(0x05000200 + 32 * row, 32))
        from .soma_souls_red import clear_slots, CMB, SOMA_MP
        clear_slots(t)
        t.write(CMB + 5, 8, MINO)
        t.write(SOMA_MP, 16, 200)
        for _ in range(4):
            hold_him(t)
            t.run(1)
        t.keys("UP+B")
        for f in range(24):
            if f == 2:
                t.keys("none")
            hold_him(t)
            t.run(1)
        look()
        bad = [c for c, b in enumerate(seen["tiles"]) if b not in cells]
        r["tiles_bad"] = bad[:4]
        want(not bad, "R1: tiles of the slot not the axe's sheet cells: %r", bad[:4])
        want(seen["pal"] == pal, "R1: palette row %d not the soul's colours", row)
        for _ in range(100):
            hold_him(t)
            t.run(1)
        wait_still(t, 20)
    # R2: the owner test (the bonk pieces on the slot the axe would take, for the throw's frame)
    if exp is not None:
        def before():
            t.write(BK_SLOT, 8, exp + 1)
            t.write(BK_ON, 8, 1)

        def after():
            t.write(BK_ON, 8, 0)
        _, _, _, rows = mino_throw(p, img, want, "R2", before, after)
        want2 = (free[0] + 1) if len(free) >= 2 else 0
        res["R2"] = {"slot": rows[1]["slot"], "want": want2}
        want(rows[1]["slot"] == want2, "R2: the axe took a slot the bonk pieces held (or not the other): %r", res["R2"])
        wait_still(t, 30)
    # R3: no slot free: the set made to take all eight for the throw's frame
    keep = bytes(t.mem(SET_IDS, 30))

    def fill():
        for i in range(15):
            t.write(SET_IDS + i, 8, 0x73 if i < 8 else 0x10)
            t.write(SET_SLOTS + i, 8, i if i < 8 else 0)

    def back():
        for i in range(30):
            t.write(SET_IDS + i, 8, keep[i])
    hx, hy, mp0, rows = mino_throw(p, img, want, "R3", fill, back)
    r = res["R3"] = mino_common(p, img, want, "R3", hx, hy, mp0, rows)
    parts = mino_parts(img, p.delta)
    halves = [(abs(x + 16) + abs(y + 16 + (8 if j & 1 else -8))) for x, y in parts for j in (0, 1)]
    near = min(range(len(halves)), key=lambda j: (halves[j], j))
    r.update({"slot": rows[1]["slot"], "dropped": rows[20]["dropped"], "near": near, "parts": parts,
              "row2": [len(q["row2"]) for q in rows[20:24]]})
    want(rows[1]["slot"] == 0, "R3: the axe took a slot with none free: %r", rows[1]["slot"])
    want(rows[20]["dropped"] == near, "R3: the half left out not the one nearest the point: %r", (rows[20]["dropped"], near))
    r["halves"] = [q["halves"] for q in rows[20:24]]
    want(all(4 <= q["halves"] <= 7 and sum(1 for tl in q["row2"] if 0x80 <= tl < 0x9C) == q["halves"]
             for q in rows[20:24]), "R3: its halves (seven at most) not in row 2 from the red souls' tiles: %r",
         (r["row2"], r["halves"]))
    wait_still(t, 30)
    return res


PARTS = [("B", part_b), ("X", part_x), ("R", part_r)]


def soma_reds6(check="soma-reds6", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_REDS6_MUTATE", "")
    name = "soma-reds6" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    defs = {MUTS[mut]: 1} if mut in MUTS else {}
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defs or None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    parts = os.environ.get("SOMA_REDS6_PARTS", "")
    res.update(session_c(img, out, want, parts.split(",") if parts else None, PARTS))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-reds6": soma_reds6,
          "soma-reds6-mars-demo": lambda: soma_reds6("soma-reds6-mars-demo", "mars-demo")}
