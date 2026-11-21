"""Aria's LEVEL UP sign on the station (docs/design/m8-soma-engine-r3.md 8): src/soma/combat.c lv_begin, sc_lv_frame,
lv_draw, lv_transfer; soma_gfx.c keeps his frame while the game stands still; sound.c SOMA_SND_LEVELUP.

soma-levelup            vanilla base. Image: front end with the hero question, the hero units and the test unit
                        hero-probe (as soma-exp). One tracer session, blank chip, under a minute:
  A (Aria, the reference) New with SOMA; Aria's room request to 00-03 (zombies); his experience one short of level 2;
             swings until the sign's entity (cvaos sub_08045454) exists (frame 0), then RIGHT held 75 frames. Per frame
             the hardware OAM: the word (the affine 32 x 16 entry in row 6), its place against his body cell (his
             pal-0 64 x 32 pair), its matrix; the sparkles (8 x 8 entries of sheet cell (5, 3) in row 6); his place;
             Aria's music player 2's song; the tiles and row 6's colours.
  S (station) That player block (experience one short of the next level) as his record, a hand-over to Sector 1's
             tube room; a Hornoad with 1 health at his chest, another as a witness further right; B until the first
             one dies and his level rises (frame 0: combat.c struct Lv +0 is 1), then RIGHT held 100 frames. The same
             readings, and Fusion's gPreventMovementTimer, the witness's place and animation counters.
  Wanted: the word on the same frames as Aria's (3 to 52, then every other frame to 60), at the same place against
  his body, with the same matrix on each; as many sparkles as Aria's on every frame, each at the distance from its
  start (his feet less 6 px) that Aria's rule gives for its age (1.5 px a frame less a 64th of that a frame, and a rise
  of 1/16 px a frame more every frame, 21 frames; Aria's own sparkles are held to the same rule); song 188 started on frame 0
  (among the songs started that frame: the killing hit's song, lane R's of round 5, starts on Aria's player 3 beside it,
  as in Aria; read from sound.c's header word of each group); he (RIGHT held) and the witness stand
  still on frames 2 to 60 and move again after; gPreventMovementTimer back to 0 and the sign gone from frame 60; the
  sign takes the highest sprite graphics slot no sprite of the room's set covers (counted here from Fusion's RAM and
  its graphics lengths) and no location banner shows from (round 6's batch), whose first tiles hold Aria's cells and whose OBJ row Aria's row 6 (as the castle's VRAM and
  palette held them); a canary on 0x0300648F intact, struct Lv zero before the kill.
soma-levelup-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_LEVELUP_MUTATE, each a build define), each must make the check fail:
  none    SOMA_MUT_LV_NONE: no sign (as before): the word, the sparkles, the song and the stop fail.
  nostop  SOMA_MUT_LV_NOSTOP: the sign, but nothing stands still: the stop fails.
"""
import json
import math
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, SPRITES, SOMA_HP, F_X, F_Y
from .soma_exp import C_spawn, TUBE_ROOM, HORNOAD

import layout  # noqa: E402

MUT_DEFINES = {"none": "SOMA_MUT_LV_NONE", "nostop": "SOMA_MUT_LV_NOSTOP"}
SPR = 0x38
P0, SLOT = 0x020004E4, 0x84         # Aria's entities (the player first)
EW = 0x02000000
INFO2 = 0x03005420                  # Aria's music player 2's info (its song header first)
SONGS = 0x0827CD38                  # cvaos gSongTable
SIGN_DRAW = 0x08045454              # cvaos sub_08045454 (the sign's draw routine, entity +4)
SPARK_DRAW = 0x080451F4             # cvaos sub_080451F4 (a sparkle's)
LV = 0x0300648A                     # combat.c struct Lv: +0 n, +1 seed, +2 shown, +3 stops, +4 slot + 1; +5 free (canary)
SET_IDS, SET_SLOTS = 0x03000680, 0x0300068F    # mf gSpritesetSpriteIds, gSpritesetSpriteGfxSlots
GFX_LEN = 0x082E4A50                # mf sSpritesGraphicsLength (u32 by sprite id - 0x10)
PMT = 0x03001348                    # mf gPreventMovementTimer
SND_STARTED, SND_LAST = 0x030062C0 + 0xA0, 0x030062C0 + 0xA6
SND_SRC = 0x030062C0 + 0x80         # sound.c SRC(g): the Aria header each of Fusion's 8 groups last got from him
SOMA_X = 0x03006004                 # soma.c S.x (1/1024 px)
WORD_TILE = 0x081C2778              # vanilla Aria: the word's cells (sheet (8, 12..15)); the second row 0x200 on
SPARK_TILE = 0x081C2058             # sheet cell (5, 3)
ROW6 = 0x08209A40                   # Aria's OBJ row 6
SONG_LEVELUP = 188
TAIL = 75


def need(x):
    return x * (x + 1) * (3 * x + 8)


def oam(t):
    m = bytes(t.mem(0x07000000, 1024))
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(m[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 & 0x0300) == 0x0200:
            continue
        aff = (a0 >> 8) & 1
        x, y = a1 & 0x1FF, a0 & 0xFF
        out.append({"i": i, "x": x - 512 if x >= 256 else x, "y": y - 256 if y >= 160 else y, "shape": a0 >> 14,
                    "size": a1 >> 14, "aff": aff, "mat": (a1 >> 9) & 31 if aff else None, "tile": a2 & 0x3FF,
                    "pal": a2 >> 12})
    mats = [[int.from_bytes(m[(4 * k + j) * 8 + 6:(4 * k + j) * 8 + 8], "little") for j in range(4)] for k in range(32)]
    return out, mats


def frame_view(t, world, body_tile, word_tile, spark_tile, pal):
    """The word, the sparkles and his body cell in the hardware OAM after this frame."""
    es, mats = oam(t)
    body = [e for e in es if e["tile"] == body_tile and e["shape"] == 1 and e["size"] == 3 and e["pal"] == 0]
    word = [e for e in es if e["aff"] and e["tile"] == word_tile and e["shape"] == 1 and e["size"] == 2
            and e["pal"] == pal]
    sparks = [(e["x"], e["y"]) for e in es if not e["aff"] and e["tile"] == spark_tile and e["shape"] == 0
              and e["size"] == 0 and e["pal"] == pal]
    r = {"body": (body[0]["x"], body[0]["y"]) if body else None, "sparks": sparks}
    if word:
        w = word[0]
        r["word"] = (w["x"], w["y"])
        r["mat"] = mats[w["mat"]]
    return r


def radius(k):
    """Aria's sparkle after k updates (cvaos sub_08045270: 1.5 px a frame, less a 64th of that every frame)."""
    k = min(k, 21)
    return (98304 * k - 1536 * k * (k - 1) // 2) / 65536.0


def ages(f):
    """The updates each sparkle shown on frame f has had (made on frames 2, 4 .. 38; shown 2 to 22 frames after)."""
    return [min(f - 1 - c, 21) for c in range(2, 39, 2) if c + 2 <= f <= c + 22]


def fits(d, k):
    """A sparkle k updates old at d (screen px from its start): its rise taken out (1/16 px a frame each frame,
    cvaos sub_080451F4), its distance must be the rule's within 2 px (the OAM's whole pixels)."""
    return abs(math.hypot(d[0], d[1] + 0x1000 * k * (k - 1) / 2 / 65536.0) - radius(k)) <= 2.0


def sparks_ok(view, frac):
    """Every sparkle shown matched to one age of the frame's, each fitting Aria's rule (a bipartite matching)."""
    if view["body"] is None:
        return None
    sx, sy = view["body"][0] + 32 + frac, view["body"][1] + 41
    ds = [(x + 4 - sx, y + 4 - sy) for x, y in view["sparks"]]
    ks = ages(view["f"])
    if len(ds) != len(ks):
        return False, ds, ks
    match = {}

    def aug(i, seen):
        for j, k in enumerate(ks):
            if j not in seen and fits(ds[i], k):
                seen.add(j)
                if j not in match or aug(match[j], seen):
                    match[j] = i
                    return True
        return False
    ok = all(aug(i, set()) for i in range(len(ds)))
    return ok, [(round(a, 1), round(b, 1)) for a, b in ds], ks


def castle(p, out, want, img, delta):
    t = p.t
    sign_fn, spark_fn = SIGN_DRAW + delta | 1, SPARK_DRAW + delta | 1
    tab = SONGS + delta - 0x08000000
    ids = {int.from_bytes(img[tab + 8 * i:tab + 8 * i + 4], "little"): i for i in range(495)}
    from .crossing_progress import aria_room_request
    aria_room_request(t, 0, 3, 300, 159)
    t.run(30)
    for _ in range(300):
        t.run(2)
        if t.read(0x02000064, 8) == 1:
            break
    t.run(40)
    pb = V.ARIA_PLAYER
    t.write(pb + 0x30, 32, need(2) - 1)
    rows, seen = [], None
    for i in range(1200):
        t.keys("RIGHT+B" if seen is None and i % 30 < 2 else ("RIGHT" if seen is not None else "none"))
        t.run(1)
        if seen is None:
            if any(int.from_bytes(bytes(t.mem(P0 + e * SLOT + 4, 4)), "little") == sign_fn for e in range(0x10, 0x30)):
                seen = i
            else:
                continue
        f = i - seen
        v = frame_view(t, "aria", 0x390, 0x10C, 0xA3, 6)
        v["f"] = f
        e = bytes(t.mem(P0, 0x48))
        v["x"] = int.from_bytes(e[0x40:0x44], "little", signed=True)
        v["song"] = ids.get(t.read(INFO2, 32))
        ents = []
        for k in range(0x49, 0xD0):
            b = bytes(t.mem(P0 + k * SLOT, 0x58))
            if int.from_bytes(b[4:8], "little") == spark_fn:
                ents.append((k, int.from_bytes(b[0x40:0x44], "little", signed=True),
                             int.from_bytes(b[0x44:0x48], "little", signed=True),
                             int.from_bytes(b[0x48:0x4C], "little", signed=True),
                             int.from_bytes(b[0x4C:0x50], "little", signed=True), b[0x0D]))
        v["spark_ents"] = ents
        v["cam"] = [t.read(0x0200A098, 32), t.read(0x0200A09C, 32)]
        if f == 10:
            vram = bytes(t.mem(0x06010000, 0x8000))
            v["tiles"] = [vram[(0x10C + c + 32 * r) * 32:(0x10C + c + 32 * r) * 32 + 32].hex()
                          for r in range(2) for c in range(4)] + [vram[0xA3 * 32:0xA4 * 32].hex()]
            v["row6"] = bytes(t.mem(0x05000200 + 6 * 32, 32)).hex()
            t.shot(os.path.join(out, "A-10.png"))
        rows.append(v)
        if f >= TAIL:
            break
    t.keys("none")
    want(seen is not None, "A: no LEVEL UP sign in the castle")
    return rows, seen


def station(p, out, want, img, delta, block):
    t = p.t
    tab = SONGS + delta - 0x08000000
    song_ids = {int.from_bytes(img[tab + 8 * i:tab + 8 * i + 4], "little"): i for i in range(495)}

    def srcs():
        return [int.from_bytes(bytes(t.mem(SND_SRC + 4 * g, 4)), "little") for g in range(8)]
    lvl = block[0x1D]
    block = bytearray(block)
    block[0x30:0x34] = (need(lvl + 1) - 1).to_bytes(4, "little")
    want(p.put_record(bytes(block), 300, 80) is not None, "S: the probe could not write his record")
    aid = p.exit_to(TUBE_ROOM)
    want(aid == TUBE_ROOM and p.fusion_lit(), "S: no arrival in the tube room (%r)", aid)
    t.keys("RIGHT")
    t.run(8)
    t.keys("none")
    t.run(10)
    lv0 = list(t.mem(LV, 6))
    t.write(LV + 5, 8, 0x5A)
    x, y = t.read(F_X, 16), t.read(F_Y, 16)
    a1 = C_spawn(t, HORNOAD, y - 24 * 4, x + 8 * 4)
    a2 = C_spawn(t, HORNOAD, y - 4, x + 90 * 4)
    want(a1 is not None and a2 is not None, "S: no free sprite slots for the Hornoads (%r, %r)", a1, a2)
    if a1 is None or a2 is None:
        return [], None, lv0
    h1, h2 = SPRITES + a1 * SPR, SPRITES + a2 * SPR
    t.run(4)
    t.write(h1 + 0x14, 16, 1)
    rows, seen, n0 = [], None, t.read(SND_STARTED, 16)
    src0 = srcs()
    for i in range(400 + TAIL + 25):
        if seen is None:
            t.keys("B" if i % 30 < 2 else "none")
            if t.read(h1 + 0x14, 16):
                t.write(h1 + 4, 16, x + 8 * 4)
                t.write(h1 + 2, 16, y - 24 * 4)
        else:
            t.keys("RIGHT")
        t.write(h2 + 0x26, 8, 8)                    # the witness's touch must not reach him
        t.write(SOMA_HP, 16, 300)
        t.run(1)
        src1 = srcs()
        started = [song_ids.get(b) for a, b in zip(src0, src1) if a != b]
        src0 = src1
        if seen is None:
            if t.read(LV, 8) == 1:
                seen = i
            else:
                continue
        f = i - seen
        if f == 0:
            slot = t.read(LV + 4, 8) - 1
            ids, slots = list(t.mem(SET_IDS, 15)), list(t.mem(SET_SLOTS, 15))
            used = set()
            for sid, sl in zip(ids, slots):
                if sid >= 0x11:
                    n = (int.from_bytes(img[GFX_LEN - 0x08000000 + 4 * (sid - 0x10):][:4], "little") + 0x7FF) >> 11
                    used.update(range(sl & 7, min(8, (sl & 7) + n)))
            # round 6's batch (m8-soma-engine-r6.md 14): nor the slot Fusion's location banner shows from (sprite slot
            # 0, PSPRITE_AREA_BANNER 0x1D, its graphics slot at +0x1F), while it shows
            sp0 = bytes(t.mem(SPRITES, 0x38))
            if (sp0[0] & 1) and sp0[0x1D] == 0x1D:
                used.add(sp0[0x1F])
            free = max([s_ for s_ in range(8) if s_ not in used], default=-1)
            want(slot == free, "S: the sign took sprite slot %d; the highest the room's set (and a location banner) "
                 "leaves free is %d", slot, free)
            tile0 = 0x200 + 0x40 * slot
        v = frame_view(t, "station", 0x000, tile0, tile0 + 4, 8 + slot)
        v["slot"] = slot
        v["f"] = f
        v["x"] = t.read(SOMA_X, 32)
        v["n"] = t.read(LV, 8)
        v["pmt"] = t.read(PMT, 16)
        w = bytes(t.mem(h2, SPR))
        v["witness"] = [w[2:6].hex(), w[0x16:0x18].hex(), w[0x1C], w[0x24]]
        v["song"] = t.read(SND_LAST, 16) if t.read(SND_STARTED, 16) != n0 else None
        v["songs"] = started                        # every group's song started this frame (round 5's integration:
        n0 = t.read(SND_STARTED, 16)                # the kill's own hit song, lane R's, starts beside it on player 3)
        if f == 10:
            vram = bytes(t.mem(0x06010000, 0x8000))
            v["tiles"] = [vram[(tile0 + c + 32 * r) * 32:(tile0 + c + 32 * r) * 32 + 32].hex()
                          for r in range(2) for c in range(4)] + [vram[(tile0 + 4) * 32:(tile0 + 5) * 32].hex()]
            v["row15"] = bytes(t.mem(0x05000200 + (8 + slot) * 32, 32)).hex()
            t.shot(os.path.join(out, "S-10.png"))
        if f in (3, 6, 16, 30):
            t.shot(os.path.join(out, "S-%02d.png" % f))
        rows.append(v)
        if f >= TAIL + 25:              # (the swing the kill came from runs on after the stop before he can walk)
            break
    t.keys("none")
    want(seen is not None, "S: no sign on the station (struct Lv +0 never 1 in %d frames of swings)", 400)
    lv1 = list(t.mem(LV, 6))
    return rows, seen, lv0 + lv1


def compare(A, S, img, delta, want, r):
    rd = lambda a, n: img[a + delta - 0x08000000:a + delta - 0x08000000 + n]
    aw = [v["f"] for v in A if "word" in v]
    sw = [v["f"] for v in S if "word" in v]
    r["word_frames"] = {"aria": aw, "station": sw}
    want(aw == [f for f in range(3, 61) if f <= 52 or f % 2 == 0], "A: Aria's word frames are not the measured ones: %r",
         aw)
    want(sw == aw, "S: the word on frames %r, Aria's %r", sw, aw)
    aplace = {v["f"]: (v["word"][0] - v["body"][0], v["word"][1] - v["body"][1]) for v in A if "word" in v and v["body"]}
    splace = {v["f"]: (v["word"][0] - v["body"][0], v["word"][1] - v["body"][1]) for v in S if "word" in v and v["body"]}
    bad = [(f, splace.get(f), p) for f, p in aplace.items() if f in splace and splace[f] != p]
    r["word_place"] = {"aria": sorted(set(aplace.values())), "station": sorted(set(splace.values()))}
    want(splace and not bad, "S: the word's place against his body differs: %r", bad[:4])
    amat = {v["f"]: v["mat"] for v in A if "word" in v}
    smat = {v["f"]: v["mat"] for v in S if "word" in v}
    bad = [(f, smat.get(f), m) for f, m in amat.items() if f in smat and smat[f] != m]
    r["matrices"] = {f: amat[f] for f in sorted(amat) if f <= 18}
    want(smat and not bad, "S: the word's matrix differs on %d frames: %r", len(bad), bad[:4])
    an = [len(v["sparks"]) for v in A if v["f"] <= 62]
    sn = [len(v["sparks"]) for v in S if v["f"] <= 62]
    r["spark_counts"] = {"aria": an, "station": sn}
    want(sn == an, "S: sparkles a frame %r, Aria's %r", sn, an)
    for name, rows in (("A", A), ("S", S)):
        badr = []
        for v in rows:
            if not v["sparks"] or v["f"] > 62:
                continue
            fx = ((v["x"] & 0xFFFF) / 65536.0) if name == "A" else ((v["x"] & 1023) / 1024.0)
            ok = sparks_ok(v, fx)
            if ok is None or not ok[0]:
                badr.append((v["f"], ok and ok[1], ok and ok[2]))
        r["spark_rule_" + name] = badr[:3]
        want(not badr, "%s: sparkles off Aria's rule on %d frames: %r", name, len(badr), badr[:2])
    want(A and A[0]["song"] == SONG_LEVELUP, "A: Aria's song on frame 0 was %r", A and A[0]["song"])
    want(S and SONG_LEVELUP in S[0]["songs"], "S: the songs started on frame 0 were %r (last %r)",
         S and S[0]["songs"], S and S[0]["song"])
    # the stop: he (RIGHT held) and, on the station, the witness stand still on frames 2 to 60
    ax = [v["x"] for v in A if 2 <= v["f"] <= 60]
    want(ax and len(set(ax)) == 1, "A: Aria's Soma moved during the stop (the reference)")
    sx = [v["x"] for v in S if 2 <= v["f"] <= 60]
    after = [v["x"] for v in S if v["f"] >= 61]
    ws = [tuple(map(str, v["witness"])) for v in S if 2 <= v["f"] <= 60]
    wa = [tuple(map(str, v["witness"])) for v in S if v["f"] >= 61]
    r["stop"] = {"his_x_still": len(set(sx)) == 1, "his_x_after": len(set(after)) > 1 or (after and after[0] != sx[-1]),
                 "witness_still": len(set(ws)) == 1, "witness_after": bool(wa) and len(set(wa + ws[-1:])) > 1,
                 "pmt": [v["pmt"] for v in S if v["f"] in (1, 2, 59, 60, 61)]}
    want(sx and len(set(sx)) == 1, "S: he moved during the stop (RIGHT held): %r", sorted(set(sx))[:4])
    want(r["stop"]["his_x_after"], "S: he did not move again after the sign")
    want(ws and len(set(ws)) == 1, "S: the witness moved during the stop")
    want(r["stop"]["witness_after"], "S: the witness did not move again after the sign")
    want(all(v["pmt"] == 0 and v["n"] == 0 for v in S if v["f"] >= 60), "S: the stop or the sign outlasted frame 60: %r",
         [(v["f"], v["pmt"], v["n"]) for v in S if v["f"] >= 60][:3])
    # the pictures: Aria's own cells and colours
    at = next((v for v in A if "tiles" in v), None)
    st = next((v for v in S if "tiles" in v), None)
    rom_tiles = [rd(WORD_TILE + 0x200 * r_ + 0x20 * c, 32).hex() for r_ in range(2) for c in range(4)] + \
        [rd(SPARK_TILE, 32).hex()]
    want(at and at["tiles"] == rom_tiles, "A: Aria's VRAM does not hold the cells read (the reference)")
    want(st and st["tiles"] == rom_tiles, "S: the slot's first tiles do not hold Aria's cells")
    want(at and st and st["row15"] == at["row6"] == rd(ROW6, 32).hex(), "S: the slot's OBJ row is not Aria's row 6")


def soma_levelup(check="soma-levelup", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_LEVELUP_MUTATE", "")
    name = "soma-levelup" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img_path, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                     test_hooks="hero-probe",
                                     defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None, **C.base_opts(base))
    img = open(img_path, "rb").read()
    delta = layout.load().aria_delta
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    p = Play(img_path, out, "tmp-lv")
    try:
        p.new()
        p.wait_aria()
        A, aseen = castle(p, out, want, img, delta)
        block = bytes(p.t.mem(V.ARIA_PLAYER, 0x190))
        S, sseen, lv = station(p, out, want, img, delta, block)
    finally:
        p.t.close()
    res["seen"] = {"aria": aseen, "station": sseen}
    res["lv_before_after"] = lv
    want(lv[:6] == [0, 0, 0, 0, 0, 0], "S: struct Lv was not zero before his first kill: %r", lv[:6])
    want(len(lv) == 12 and lv[11] == 0x5A, "S: the canary on 0x0300648F changed: %r", lv)
    want(len(lv) == 12 and lv[6 + 3] == 59, "S: the station stood still %r frames, Aria 59 (2 to 60)",
         lv[9] if len(lv) == 12 else None)
    if A and S:
        compare(A, S, img, delta, want, res)
    res["A"] = A
    res["S"] = S
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=0, default=str)
    return not problems, {k: v for k, v in res.items() if k not in ("A", "S")}


CHECKS = {"soma-levelup": soma_levelup,
          "soma-levelup-mars-demo": lambda: soma_levelup("soma-levelup-mars-demo", "mars-demo")}
