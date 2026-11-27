"""Faults of m8-soma-mode.md section 6 and round 1 on the station (docs/design/m8-soma-mode.md 44 to 46): UP+B that
throws nothing swings his weapon as in Aria; his thrown soul passes sprites Fusion's projectiles pass (hidden, or
ignoring projectiles: the Charge Core-X's closed eye); Aria's damage numbers over what he hits. src/soma/soma.c (UP+B,
the hit's call), src/soma/combat.c (sc_soul_throw, spear_hits, sc_deal_damage and the numbers).

soma-faults           vanilla base; the soma-life image (hero units, the test unit hero-probe).
  U  (one tracer session per case) New with SOMA; his record written from Aria's own player block with the red soul
     byte and MP set; a hand-over to the save room (s1-save-room, arrival 0x0003); UP+B. Aria, measured in the castle
     (tools/spikes/soma-mode/upb.py, the room of 0x8001): with no red soul, and with the Winged Skeleton and MP 0 (its
     cost is 12), UP+B is his ordinary swing (state 1, animation 4 standing; 8 in the air) and costs nothing; with
     MP 12 and 13 the spear is thrown. On the station: no soul and MP 0 start the ground swing (combat.c's attack
     state kind 1 on the press frame, the swing's animation 4), MP unchanged; MP 80 throws (kind 4, MP 68). A red soul
     the unit did not have did nothing (Red Minotaur until round 6, Weretiger until lane O5, Ukoback until lane O4, the
     Bat until lane O's round 3); since round 6 every red soul is built, and the byte 56, one past Aria's last, is read
     as no soul (combat.c sc_resolve): the ground swing at no cost, as with none.
  F  (round 5, docs/design/m8-soma-engine-r5.md 3.2 and 3.3; one tracer session) UP+B again at the soul's limit, for
     the Merman (byte 4, one at once: its five drops), the Axe Armor (byte 5: its record allows three, but Aria counts
     the axe and its two trail copies) and the Bomber Armor (byte 47: two, but Aria counts 2 to 4 for one bomb on its
     frames 4-52). The castle first, the reference: New with SOMA, room 00-03 (as
     soma-slimehits), the soul equipped with MP 400; UP+B throws it (MP down by its cost); once his state is 0 again
     and it is still out (Aria's count of red soul entities, EwramData +0x131BE, not 0), UP+B again: his state 1 (the
     attack) within 3 frames and MP not lower (measured: the same for Mandragora and the Skeleton's three bones; a press
     during that swing does nothing; tools/spikes/soma-mode/upb_again.py). Then the station for each: his record with
     the soul and MP 200 (F_MP: at least two throws' worth of each, so that the count refuses, not MP), the save
     room; UP+B throws (combat.c's kind 4, the soul's MP on the station: its record's, but Bomber Armor's 50 since lane
     PB's batch 14, the lead 2026-11-26; the castle's reference keeps Aria's 80, measured as MP down); once the attack has ended (kind 0) with its slot still out (struct Spear +0:
     0x12, 0x14, 0x18), UP+B again: kind 1 (the ground swing) on the press frame, MP not lower, still one out.
  S  New with SOMA, the Winged Skeleton and MP 80; the save room, the left hatch, Sector 1 room 21 (soma-life's walk).
     Its sprite in slot 1 is kept on the spear's centre every frame after UP+B, with its status bit HIDDEN (1 << 13),
     then IGNORE_PROJECTILES (1 << 15) set, then neither: Fusion's projectiles skip a sprite with either bit (mf
     ProjectileCheckHittingSprite's test, (status & (EXISTS | HIDDEN | IGNORE_PROJECTILES)) == EXISTS, read). The
     spear takes nothing from it in the first two throws and something in the third (its health and combat.c's soul
     damage count agree).
  N  (the same session) another spear, the sprite kept on it. Round 4 (the lead, 2026-11-19: "Remove visible damage
     numbers"; docs/design/m8-soma-engine-r4.md 3): its hit takes health and makes no damage number: combat.c's count
     of numbers made (struct Nums +0x1A) stays, and no hardware OAM entry of the numbers' tiles (palette row 3, lane E's
     tiles 0x9D-0x9E, 0xBD-0xBE, 0x9F, 0xBF) shows in the 27 frames after the hit. Under the mutation `num` the
     numbers of m8-soma-mode.md 46 come back and are judged as they were built (Aria's figures: the number rises 0.5 px
     a frame, is hidden on its 22nd, 24th and 26th frames and is gone after its 27th, cvaos sub_08042DE8, read; its
     tiles Aria's digits): the yardstick that the part still sees a number when there is one.
soma-faults-mars-demo The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_FAULTS_MUTATE): upb (SOMA_MUT_UPB_NONE: UP+B that throws nothing does nothing, as before) fails U;
full (SOMA_MUT_UPB_FULL_NONE: at the soul's limit UP+B does nothing, round 3's reading of the Merman) and count
(SOMA_MUT_COUNT_THROWS: a throw counts one against the limit, so a second axe and a second bomb are thrown) fail F;
skip (SOMA_MUT_SPEAR_ALL: the spear hits every sprite, as before) fails S; num (SOMA_MUT_NUMBERS: the numbers of
m8-soma-mode.md 46, as before round 4) fails N.
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, F_X, F_Y, INVINC, TO_ROOM21, SAVE_ROOM, ROOM21
from . import frontend_common as F

SOMA_S = 0x03006000
SOMA_MP = 0x03006032
CMB = 0x03006200                  # combat.c struct Cmb: +0 kind, +1 anim, +4 t, +0xA refused, +0xE soulDealt
SPEAR0 = CMB + 0x28               # struct Spear sp[0]: +0 on, +4 x, +8 y (sub-pixels << 8)
ANIM = 0x03006070
ENEMY = 0x03000140 + 0x38         # Fusion sprite slot 1
NUMS = 0x030064E0                 # combat.c struct Nums: 3 x 8 (+4 val, +6 age), +0x18 colours, +0x1A made
NUM_TILES = {0x9D, 0x9E, 0xBD, 0xBE, 0x9F, 0xBF}
DIGITS = 0x081C1DF8               # vanilla Aria: the damage number's digit tiles (0x20 apart)
VISIBLE = 27 - 3                  # Aria: 27 frames, hidden on its 22nd, 24th and 26th
OUT_N = [None]
HIDDEN, IGNORE = 1 << 13, 1 << 15
MUTS = {"upb": "SOMA_MUT_UPB_NONE", "skip": "SOMA_MUT_SPEAR_ALL", "num": "SOMA_MUT_NUMBERS",
        "full": "SOMA_MUT_UPB_FULL_NONE", "count": "SOMA_MUT_COUNT_THROWS"}
MERMAN = 4                        # Aria's equipped red soul byte of the Merman (one at once: its five drops)
# Part F's souls: (name, Aria's equipped byte, struct Spear +0 on the station, MP cost on the station). The Merman's
# record allows one at once; the Axe Armor's three, but Aria counts the axe and its two trail copies; the Bomber Armor's
# two, but Aria counts 2 to 4 entities for one bomb on its frames 4-52 (m8-soma-engine-r5.md 3.3). Bomber Armor costs
# 50 on the station since lane PB's batch 14 (combat.c sc_red_cost; its record and the castle 80).
F_SOULS = (("merman", MERMAN, 0x12, 14), ("axe", 5, 0x14, 22), ("bomber", 47, 0x18, 50))
F_MP = 200                        # his MP on the station for part F: more than two throws of each (the limit, not MP)
A_ENT, A_COUNT = 0x020004E4, 0x020131BE   # Aria's player entity (+0x0A state), its count of red soul entities


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def record(p, soul, mp):
    t = p.t
    block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
    block[0x0D] = soul
    if soul:
        block[0xC0 + soul - 1] = 1
    return p.put_record(bytes(block), 100, mp)


def session_u(img, out, want, soul, mp, label):
    p = Play(img, out, "tmp-u")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        want(record(p, soul, mp) is not None, "U %s: the probe could not write his record", label)
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "U %s: no lit Fusion frame", label)
        t.keys("LEFT")
        t.run(2)
        t.keys("none")
        t.run(40)
        mp0 = t.read(SOMA_MP, 16)
        t.keys("UP+B")
        t.run(1)
        r["press"] = {"kind": t.read(CMB, 8), "anim": t.read(CMB + 1, 8), "t": t.read(CMB + 4, 8)}
        t.run(1)
        t.keys("none")
        anims = []
        for _ in range(30):
            t.run(1)
            anims.append(t.read(ANIM, 8))
        r["anims"] = sorted(set(anims))
        r["mp"] = (mp0, t.read(SOMA_MP, 16))
        r["refused"] = t.read(CMB + 0x0A, 8)
    finally:
        t.close()
    return r


def session_f(img, out, want):
    """F (round 5): UP+B again at a soul's limit, the castle (Aria's own) then the station, for each of F_SOULS."""
    from .soma_slimehits import castle_room
    p = Play(img, out, "tmp-f")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        castle_room(t)
        for name, byte, _kind, _cost in F_SOULS:
            t.write(V.ARIA_PLAYER + 0xC0 + byte - 1, 8, 1)
            t.write(V.ARIA_PLAYER + 0x0D, 8, byte)
            t.write(V.ARIA_PLAYER + 0x20, 16, 400)
            for _ in range(200):                # what the soul before left out is gone
                t.run(1)
                if not t.read(A_COUNT, 8) and t.read(A_ENT + 0x0A, 8) == 0:
                    break
            rows, again, mp0 = [], None, t.read(V.ARIA_PLAYER + 0x20, 16)
            for f in range(70):
                state, n = t.read(A_ENT + 0x0A, 8), t.read(A_COUNT, 8)
                if again is None and f >= 4 and state == 0 and n:
                    again = f
                press = f < 3 or (again is not None and again <= f < again + 3)
                t.keys("UP+B" if press else "none")
                t.run(1)
                rows.append((f, int(press), t.read(A_ENT + 0x0A, 8), t.read(V.ARIA_PLAYER + 0x20, 16),
                             t.read(A_COUNT, 8)))
                if again is not None and f >= again + 8:
                    break
            t.keys("none")
            r["castle-" + name] = {"rows": rows, "again": again, "mp0": mp0}
        for name, byte, kind, cost in F_SOULS:
            want(record(p, byte, F_MP) is not None, "F %s: the probe could not write his record", name)
            p.exit_to(SAVE_ROOM)
            want(p.fusion_lit(), "F %s: no lit Fusion frame", name)
            t.keys("LEFT")
            t.run(2)
            t.keys("none")
            t.run(40)
            rows, again, mp0 = [], None, t.read(SOMA_MP, 16)
            for f in range(70):
                k, on = t.read(CMB, 8), t.read(SPEAR0, 8)
                if again is None and f >= 4 and k == 0 and on:
                    again = f
                press = f < 2 or (again is not None and again <= f < again + 2)
                t.keys("UP+B" if press else "none")
                t.run(1)
                rows.append((f, int(press), t.read(CMB, 8), t.read(SOMA_MP, 16),
                             [t.read(SPEAR0 + 0x18 * i, 8) for i in range(6)]))
                if again is not None and f >= again + 8:
                    break
            t.keys("none")
            r["station-" + name] = {"rows": rows, "again": again, "mp0": mp0}
            p.exit_to(0x8001)                       # back to the castle: his record is written from Aria's block
            p.wait_aria()
    finally:
        t.close()
    return r


def judge_f(f, want):
    for name, byte, kind, cost in F_SOULS:
        c = f.get("castle-" + name, {})
        rows, a = c.get("rows", []), c.get("again")
        thrown = rows and any(x[3] < c["mp0"] for x in rows[:6]) and len(rows) > 5 and rows[5][4] > 0
        want(thrown and a is not None,
             "F castle %s: not thrown, or gone before his state was 0 again (the reference is not what the check was "
             "written for): %r", name, rows[:12])
        if thrown and a is not None:
            after = rows[a:a + 3]
            want(any(x[2] == 1 for x in after) and after[-1][3] >= rows[a - 1][3],
                 "F castle %s: UP+B at the soul's limit was not the ordinary swing (state 1, MP kept; the reference): "
                 "%r", name, rows[a - 1:a + 4])
        s = f.get("station-" + name, {})
        rows, a = s.get("rows", []), s.get("again")
        want(rows and rows[0][2] == 4 and s["mp0"] - rows[2][3] in (cost - 1, cost) and kind in rows[1][4],
             "F station %s: not thrown (kind 4, its %d MP, its slot %#x) from MP %r: %r", name, cost, kind,
             s.get("mp0"), rows[:4])
        want(a is not None, "F station %s: the attack had not ended with it still out: %r", name, rows[:40])
        if a is not None:
            q = rows[a]
            want(q[2] == 1 and q[3] >= rows[a - 1][3] and q[4].count(kind) == 1,
                 "F station %s: UP+B at the soul's limit was not his ground swing (kind 1 on the press frame, MP kept, "
                 "still one out), as in the castle: %r", name, rows[a - 1:a + 3])


def session_s(img, out, want):
    OUT_N[0] = out
    p = Play(img, out, "tmp-s")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        want(record(p, 1, 80) is not None, "S: the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "S: no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA_S, 8) == 1, "S: not Soma in room 21 (room %d)",
             t.read(F.F_ROOM, 8))
        t.write(ENEMY + 0x14, 16, 999)              # its health: never killed here
        r["enemy_id"] = t.read(ENEMY + 0x1D, 8)
        for label, bits in (("hidden", HIDDEN), ("ignore", IGNORE), ("plain", 0)):
            for k in range(6):                      # the spears of the throw before are put away (combat.c's own
                t.write(SPEAR0 + 0x18 * k, 8, 0)    # struct), so this one is in slot 0 and never one too many
            k = 0
            sp = SPEAR0
            t.write(SOMA_MP, 16, 80)
            t.write(ENEMY + 0x14, 16, 999)
            h0, d0 = t.read(ENEMY + 0x14, 16), t.read(CMB + 0x0E, 16)
            t.keys("UP+B")
            met = 0
            for f in range(40):
                if f == 1:
                    r.setdefault("press", {})[label] = {"kind": t.read(CMB, 8), "knock": t.read(SOMA_S + 3, 8),
                                                         "hp": t.read(SOMA_S + 0x30, 16), "g": t.read(SOMA_S + 2, 8)}
                if f == 2:
                    t.keys("none")
                t.write(SOMA_S + 0x30, 16, 100)     # his HP kept (the sprite's touch is not what is measured)
                t.write(INVINC, 8, 60)
                if t.read(sp, 8) == 1 and f >= 6:
                    sy, sx = t.read(sp + 8, 32) >> 8, t.read(sp + 4, 32) >> 8
                    top, bot = s16(t.read(ENEMY + 0x0A, 16)), s16(t.read(ENEMY + 0x0C, 16))
                    lf, rt = s16(t.read(ENEMY + 0x0E, 16)), s16(t.read(ENEMY + 0x10, 16))
                    t.write(ENEMY + 2, 16, (sy - (top + bot) // 2) & 0xFFFF)
                    t.write(ENEMY + 4, 16, (sx - (lf + rt) // 2) & 0xFFFF)
                    met += 1
                st = t.read(ENEMY, 16)
                t.write(ENEMY, 16, (st & ~(HIDDEN | IGNORE)) | bits)
                t.run(1)
            for kk in range(6):                     # round 4 (E15): a stuck spear hurts on; it goes before the bits
                t.write(SPEAR0 + 0x18 * kk, 8, 0)   # are cleared, so that only the throw under them is judged
            t.write(ENEMY, 16, t.read(ENEMY, 16) & ~(HIDDEN | IGNORE))
            for _ in range(10):
                t.write(SOMA_S + 0x30, 16, 100)
                t.write(INVINC, 8, 60)
                t.run(1)
            r[label] = {"slot": k, "status": t.read(ENEMY, 16), "id": t.read(ENEMY + 0x1D, 8), "met_frames": met, "health": (h0, t.read(ENEMY + 0x14, 16)),
                        "dealt": t.read(CMB + 0x0E, 16) - d0}
        t.shot(os.path.join(out, "S-end.png"))
        r["N"] = part_n(t)
    finally:
        t.close()
    return r


def compose(digit_tiles, val, c_out, c_in):
    """The two tiles of a number as nums_transfer puts them together from Aria's digit tiles."""
    ds = [int(ch) for ch in str(val)]
    rows = []
    for row in range(8):
        px = [0] * 16
        for i, dg in enumerate(ds):
            for c in range(2, 7):
                b = digit_tiles[dg * 32 + row * 4 + (c >> 1)]
                v = b >> 4 if c & 1 else b & 15
                if v:
                    px[5 * i + c - 2] = c_out if v == 0xC else c_in
        rows.append(px)
    out = b""
    for half in (0, 1):
        for row in range(8):
            w = 0
            for c in range(8):
                w |= rows[row][8 * half + c] << (4 * c)
            out += w.to_bytes(4, "little")
    return out


def part_n(t):
    """N: his spear meets the sprite (Fusion's Zebesian takes nothing from a swing: no beam weakness); the number made,
    drawn and moved as Aria's."""
    n = {}
    t.write(ENEMY + 0x14, 16, 999)
    for k in range(6):
        t.write(SPEAR0 + 0x18 * k, 8, 0)
    for _ in range(60):                     # the numbers of part S run out, and the sprite's hurt flash
        t.write(SOMA_S + 0x30, 16, 100)
        t.write(INVINC, 8, 60)              # its touch is not what is measured: Fusion's invincibility timer kept
        t.run(1)
    t.write(SOMA_MP, 16, 80)
    made0 = t.read(NUMS + 0x1A, 8)
    t.keys("UP+B")
    rows, hit = [], None
    for f in range(70):
        if f == 2:
            t.keys("none")
        t.write(SOMA_S + 0x30, 16, 100)
        t.write(INVINC, 8, 60)
        if t.read(SPEAR0, 8) == 1 and f >= 6 and hit is None:
            sy, sx = t.read(SPEAR0 + 8, 32) >> 8, t.read(SPEAR0 + 4, 32) >> 8
            top, bot = s16(t.read(ENEMY + 0x0A, 16)), s16(t.read(ENEMY + 0x0C, 16))
            lf, rt = s16(t.read(ENEMY + 0x0E, 16)), s16(t.read(ENEMY + 0x10, 16))
            t.write(ENEMY + 2, 16, (sy - (top + bot) // 2) & 0xFFFF)
            t.write(ENEMY + 4, 16, (sx - (lf + rt) // 2) & 0xFFFF)
        h = t.read(ENEMY + 0x14, 16)
        t.run(1)
        h2 = t.read(ENEMY + 0x14, 16)
        if hit is None and h2 < h:
            hit = {"f": f, "drop": h - h2, "made": t.read(NUMS + 0x1A, 8) - made0,
                   "num": [t.read(NUMS + 8 * k + 4, 16) for k in range(3)],
                   "colours": (t.read(NUMS + 0x18, 8), t.read(NUMS + 0x19, 8))}
        m = bytes(t.mem(0x07000000, 1024))
        ents = []
        for i in range(128):
            a0, a1, a2 = (int.from_bytes(m[i * 8 + q:i * 8 + q + 2], "little") for q in (0, 2, 4))
            if (a0 & 0x300) != 0x200 and (a2 & 0x3FF) in NUM_TILES and (a2 >> 12) == 3:
                ents.append((a0 & 0xFF, a1 & 0x1FF, a2 & 0x3FF))
        rows.append(ents)
        if hit is not None and f == hit["f"] + 3:
            n["tiles"] = bytes(t.mem(0x06010000 + 0x9D * 32, 64)).hex()
            t.shot(os.path.join(OUT_N[0], "N-number.png"))
    n["hit"], n["rows"] = hit, rows
    return n


def digits_from_image(CC, img):
    """Aria's ten digit tiles, read from the image (the Aria half, through layout.json)."""
    delta = CC.layout.load().aria_delta
    data = open(img, "rb").read()
    o = DIGITS + delta - 0x08000000
    return data[o:o + 0x140]


def soma_faults(check="soma-faults", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_FAULTS_MUTATE", "")
    name = "soma-faults" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUTS[mut]: 1} if mut in MUTS else None,
                             **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    u = {}
    # lane O, round 3: the Bat (2) is built now (souls.c); lane O4 built Ukoback (28), lane O5 Weretiger (36, 40.30), and
    # round 6 Red Minotaur (48, the last red soul, m8-soma-souls.md 41.8): no red soul is left unbuilt. The step now
    # throws the byte 56, one past Aria's last red soul, which combat.c sc_resolve reads as no soul (s < 0x38): his
    # ground swing at no cost, as with none
    for label, soul, mp in (("none", 0, 80), ("nomp", 1, 0), ("throw", 1, 80), ("pastlast", 56, 80)):
        u[label] = session_u(img, out, want, soul, mp, label)
    res["U"] = u
    res["F"] = session_f(img, out, want)
    judge_f(res["F"], want)
    for label in ("none", "nomp", "pastlast"):
        q = u[label]
        want(q["press"]["kind"] == 1 and q["press"]["t"] == 1 and 4 in q["anims"] and q["mp"][1] >= q["mp"][0],
             "U %s: UP+B is not his ground swing as in Aria (kind 1 on the press frame, animation 4, no MP): %r",
             label, q)
    q = u["throw"]
    want(q["press"]["kind"] == 4 and q["mp"][0] - q["mp"][1] in (11, 12), "U throw: the spear was not thrown: %r", q)

    s = res["S"] = session_s(img, out, want)
    for label in ("hidden", "ignore"):
        q = s.get(label, {})
        want(q.get("met_frames", 0) >= 5 and q.get("dealt") == 0 and q["health"][0] == q["health"][1],
             "S %s: the spear took something from a sprite Fusion's projectiles pass: %r", label, q)
    q = s.get("plain", {})
    want(q.get("met_frames", 0) >= 5 and q.get("dealt", 0) > 0 and q["health"][0] - q["health"][1] == q["dealt"],
         "S plain: the spear took nothing from the sprite (the yardstick): %r", q)
    nn = s.get("N", {})
    hit = nn.get("hit")
    shown = [i for i, e in enumerate(nn.get("rows", [])[hit["f"]:hit["f"] + 30]) if e] if hit else []
    res["N_entries"] = shown
    want(hit and hit["drop"] > 0 and hit["made"] == 0 and not shown,
         "N: his hit made a damage number on the station (made %r, numbers' OAM entries on frames %r after it): %r",
         hit and hit["made"], shown, hit)
    if mut == "num" and hit and hit["drop"] in hit["num"]:     # the numbers as built in m8 46 (the yardstick)
        after = nn["rows"][hit["f"]:]
        shown = [i for i, e in enumerate(after) if len(e) == 2]
        res["N_shown"] = shown
        want(len(shown) == VISIBLE and shown[0] <= 1,
             "N: the number is not shown as Aria's (%d frames from the hit, hidden on its 22nd, 24th, 26th): %r",
             VISIBLE, shown)
        if len(shown) >= 21:
            y0, y20 = after[shown[0]][0][0], after[shown[0] + 20][0][0] if len(after[shown[0] + 20]) == 2 else None
            want(y20 is not None and (y0 - y20) & 0xFF == 10, "N: it does not rise 0.5 px a frame: %r, %r", y0, y20)
        from . import _common as CC
        dt = digits_from_image(CC, img)
        exp = compose(dt, hit["drop"], *hit["colours"])
        res["N_tiles_match"] = nn.get("tiles") == exp.hex()
        want(res["N_tiles_match"], "N: the number's tiles are not Aria's digits of %d", hit["drop"])
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-faults": soma_faults,
          "soma-faults-mars-demo": lambda: soma_faults("soma-faults-mars-demo", "mars-demo")}
