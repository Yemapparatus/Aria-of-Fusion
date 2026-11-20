"""The SA-X's Soma (docs/design/m12-sax-soma.md; lane S of round 5; src/soma/mirror.c): while Soma is the hero the
SA-X boss's first phase is a Soma, recoloured, with the set he wears when the fight begins, moving as he moves; its
defeat is Fusion's own (the kneel, the monster, the Core-X).

Both checks build the Soma mode's image (make samus-mode's options: bare MARS base, both hero units, the mode's starts
and links; Soma's pickups off) and run one tracer session from a blank chip: New as SOMA, the castle's start (the
Broadsword, Aria's weapon 18, heavy, owned and equipped there), Mina's question, Yes, the release in the docking bay.
Then the test start: go mode set (MARS's PermanentUpgrades +3, the infant Metroids, raised to the count MARS's
MetroidCountPointer names: MARS's event 0x63, its room state for the Operations Deck), the Operations Deck loaded
through its top-left door (0/193, as soma_boss.warp loads a boss room), a walk RIGHT on the ledge (the SA-X's own
trigger: mf SaXBossWaitingToAppear), then he is put on the arena's floor (x 1100, y 1855) while the SA-X waits its 80
frames. A canary over EWRAM 0x02019E00-0x02019FFF (after struct Mir) is written there and read at the end.

soma-sax   His red soul is the start's (the Winged Skeleton's spear: the mirror's own copy of combat.c's spear).
  jump      Before the fight, his own jump on the floor (A held 20 frames): his vertical speeds (soma.c +0x10).
  appear    The SA-X sprite (0xC0) shows itself (pose 0x45) and the mirror takes it (struct Mh +1 = 1, its slot); its set
            is his (weapon 18, red soul 1) and its figures are his (combat.c struct Bal: ATK as his swing's worth, DEF,
            STR, INT; MP his maximum).
  drawn     Within 300 frames: eight or more OAM entries of the mirror's (struct Mh +0xA), Fusion's OAM naming OBJ tiles
            0x200-0x23F with palette row 8, and row 8 holding his colours recoloured red (every colour's red the
            largest of its three, and not his own colours); gSaXData.screenFlag 0 (the SA-X's own picture off).
  moves     The mirror's jump as it comes (A held 20 frames, struct Mir +0x27) has his vertical speeds, frame for frame,
            from the first frame gravity acts to the 14th (frames counted by Fusion's own counter: a frame its main loop
            missed moves nothing): Aria's jump and fall as soma.c has them.
  swing     He stands; the mirror walks to him and swings: his HP falls by what Fusion's own path charged (life.c
            struct Life: a hit counted, +2 the raw figure = the mirror's ATK, +4 the cost = 2 x ATK - DEF, Aria's
            DamagePlayer on the boss scale), and the mirror's count of swing hits is 1.
  soul      He keeps away from it; it throws its spear: his HP falls by 2 x the soul's figure - DEF, the figure Aria's
            (STR x 45 / 10 + INT / 4 + 6 x 45) / 16 for the mirror's STR and INT.
  fight     His HP set to 9999; the SA-X's health set to three of his swings (his ATK / BOSS_DMG_OUT_K each). He faces it
            and swings (the Broadsword) whenever it is within 40 px: its health falls to 0 within 3,000 frames. Fusion's
            8-bit frame counter missed no frame from the appearance to the defeat (two Somas swinging heavy weapons on
            the MARS base: m12-sax-soma.md 3).
  kneel     At 0 health the sprite's pose becomes 0x51-0x54 (Fusion's kneel and transformation), struct Mh +1 is 2, the
            mirror is drawn crouched (Aria's 9, then 2) with gSaXData.screenFlag 0.
  monster   Within 600 frames the SA-X monster (0xC1) is a primary sprite and the SA-X sprite is gone; struct Mh +1 is 0.
  corex     The monster's health set to one of his swings; he swings at it until it is 0; within 1,200 frames it is the
            Ice Beam Core-X (0xC2): Fusion's own phase 2 and core, as before.
  canary    EWRAM 0x02019E00-0x02019FFF unchanged.
soma-sax-souls   The same start with his red soul poked to the Skeleton (byte 3, combat.c Cmb +5) and his blue soul to
            Black Panther (byte 3, combat.c struct Guard +1) before the fight, and he is put at the arena's left end
            (x 400) instead:
  appear    The mirror's red soul is 3.
  blue      Its blue soul is 3; far from him it dashes toward him at 4 px a frame (soma.c DASH) for 8 frames running,
            Aria's 3 drawn (counted by Fusion's frames).
  soul      It throws the Skeleton's bone through lane O's own code (souls.c souls_red_begin and _step on the mirror's slot,
            struct Mh +0 the owner while they run): a slot of the mirror's holds lane O's kind; his HP falls by
            2 x figure - DEF (the Skeleton's multiplier from Aria's record); his own slots threw nothing.
Mutations (SOMA_SAX_MUTATE): old (SOMA_MUT_SAX_OLD: no mirror, Fusion's SA-X) fails appear; swing
(SOMA_MUT_MIRROR_SWING) fails swing; soul (SOMA_MUT_MIRROR_SOUL) fails soul, in both; float (SOMA_MUT_MIRROR_FLOAT: the
jump with a gravity of 1/8 px a frame per frame) fails moves; kneel (SOMA_MUT_MIRROR_NO_KNEEL: at 0 health it goes on)
fails kneel and monster; blue (SOMA_MUT_MIRROR_NO_BLUE: no dash) fails blue; draw (SOMA_MUT_MIRROR_NO_DRAW: no
entries of its own) fails drawn; figs (SOMA_MUT_MIRROR_FIGS: its hits worth Fusion's 99 for the SA-X) fails swing.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import soma_boss as B

import sram_trace as T  # noqa: E402

INFANT = 0x0300003B + 3                 # MARS PermanentUpgrades_InfantMetroids
METROID_COUNT_PTR = 0x087FF010          # MARS reserve_pointer MetroidCountPointer: total, required
SAX_DATA = 0x03001458                   # mf gSaXData: +0 screenFlag
OAM_HW = 0x07000000
PAL_OBJ = 0x05000200
F_FRAME8 = 0x03000BE5                   # gFrameCounter8Bit
MH, MIR = 0x03006C40, 0x02019C00        # mirror.c struct Mh, struct Mir
CANARY, CANARY_N = 0x02019E00, 0x200
SOMA_HP, SOMA_VY, S_ATTACK = 0x03006030, 0x03006010, 0x0300601A
LIFE = 0x03006180                       # life.c struct Life: +2 lastRaw, +4 lastCost, +6 hits
BAL = 0x030064D4                        # combat.c struct Bal: atk, def, str, intl
CMB = 0x03006200                        # combat.c struct Cmb: +5 the red soul, +0x28 his six struct Spear
SAX_BOSS, SAX_MONSTER, ICE_CORE = 0xC0, 0xC1, 0xC2
BROADSWORD = 18
JUMP_VY = -(0x4F400 >> 6)               # soma.c JUMP_VY: Aria's jump, 1/1024 px a frame
SKELETON = 3
SO_BONE_KINDS = range(0x10, 0x30)       # lane O's kinds (souls.c SO_*, reds.c K_*): any non-zero below the spear's
FLOOR = (1100, 1855)
FLOOR_FAR = (400, 1855)                 # soma-sax-souls: the arena's left end, far from where the mirror lands
MUT = {"old": "SOMA_MUT_SAX_OLD", "swing": "SOMA_MUT_MIRROR_SWING", "soul": "SOMA_MUT_MIRROR_SOUL",
       "float": "SOMA_MUT_MIRROR_FLOAT", "kneel": "SOMA_MUT_MIRROR_NO_KNEEL", "blue": "SOMA_MUT_MIRROR_NO_BLUE",
       "draw": "SOMA_MUT_MIRROR_NO_DRAW", "figs": "SOMA_MUT_MIRROR_FIGS"}
GUARD = 0x030061C4                      # combat.c struct Guard: +1 his blue soul
PANTHER = 3                             # Black Panther's equipped byte
DASH = 16                               # soma.c DASH: 4 px a frame, in sub-pixels


def mh(t):
    h = bytes(t.mem(MH, 16))
    return {"owner": h[0], "on": h[1], "slot": h[2], "soulOut": h[3], "frame": h[5], "drawn": h[0xA]}


def blue_step(t, want, r):
    """Black Panther worn: the mirror, far from him, dashes toward him at 4 px a frame (his dash: soma.c DASH),
    Aria's 3 drawn, and its MP falls by its upkeep."""
    m0 = mir(t)
    xs, seen, d0 = [], None, t.read(MIR + 0xC0, 16)
    for i in range(400):
        fc = t.read(F_FRAME8, 8)
        t.run(1)
        d = t.read(MIR + 0xC0, 16)
        if t.read(F_FRAME8, 8) == fc:
            continue                            # (a frame Fusion's main loop missed: nothing moved)
        if d > d0:
            xs.append((mir(t)["x"], t.read(MIR + 0x20, 8)))
            if len(xs) >= 8:
                seen = i
                break
        else:
            xs = []
        d0 = d
    steps = [abs(b[0] - a[0]) for a, b in zip(xs, xs[1:])]
    r["blue"] = {"after": seen, "xs": xs, "steps": steps, "dash_frames": t.read(MIR + 0xC0, 16),
                 "mp": [m0["mp"], mir(t)["mp"]], "blue": t.read(MIR + 6, 8)}
    want(t.read(MIR + 6, 8) == PANTHER and seen is not None and steps and all(x == DASH for x in steps)
         and all(a == 3 for _, a in xs[1:]),
         "blue: the mirror did not dash with Black Panther at his speed (4 px a frame, Aria's 3): %r", r["blue"])


def mir(t):
    m = bytes(t.mem(MIR, 0x190))
    u16 = lambda o: m[o] | m[o + 1] << 8
    s32 = lambda o: struct.unpack_from("<i", m, o)[0]
    return {"magic": struct.unpack_from("<I", m, 0)[0], "weapon": m[4], "red": m[5], "state": m[0xB],
            "x": s32(0xC) >> 8, "y": s32(0x10) >> 8, "vx": s32(0x14), "vy": s32(0x18), "grounded": m[0x1E],
            "anim": m[0x20], "holdA": m[0x27], "t": m[0x28], "kind": m[0x2A], "atk": u16(0x38), "def": u16(0x3A),
            "str": u16(0x3C), "intl": u16(0x3E), "mp": u16(0x40), "mpMax": u16(0x42), "reach": u16(0x48),
            "swings": u16(0x50), "swingHits": u16(0x52), "throws": u16(0x54), "soulHits": u16(0x56),
            "jumps": u16(0x58), "hitsTaken": u16(0x5C), "lastFig": u16(0x60), "lastCost": u16(0x62),
            "pal": list(struct.unpack_from("<16H", m, 0x80)), "slots": [m[0x100 + 0x18 * k] for k in range(6)],
            "refused": list(m[0xB6:0xBA]), "near": struct.unpack_from("<h", m, 0xBA)[0]}


def life(t):
    d = bytes(t.mem(LIFE, 8))
    return {"raw": d[2] | d[3] << 8, "cost": d[4] | d[5] << 8, "hits": d[6]}


def bal(t):
    return struct.unpack("<4H", bytes(t.mem(BAL, 8)))


def sax(t):
    return B.find(t, SAX_BOSS)


def oam(t):
    raw = bytes(t.mem(OAM_HW, 1024))
    out = []
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", raw, 8 * i)
        if (a0 & 0x300) == 0x200:
            continue
        out.append({"tile": a2 & 0x3FF, "pal": a2 >> 12, "y": a0 & 0xFF, "x": a1 & 0x1FF})
    return out


def missed(t, f0, frames):
    """Frames Fusion's main loop missed: emulator frames run minus the 8-bit counter's steps."""
    return frames - ((t.read(F_FRAME8, 8) - f0) & 0xFF) if frames < 256 else None


def to_fight(t, p, P, want, r, red=None, weapon=BROADSWORD, blue=None, floor=FLOOR):
    """The test start: his record, go mode, the Operations Deck, the trigger, the floor; his jump recorded first."""
    B.to_station(t, p, P, want, weapon=weapon)
    if red is not None:
        t.write(CMB + 5, 8, red)                # combat.c Cmb +5: his red soul (lane O's checks do the same)
    if blue is not None:
        t.write(GUARD + 1, 8, blue)             # combat.c struct Guard +1: his blue soul
    ptr = t.read(METROID_COUNT_PTR, 32)
    need = t.read(ptr + 1, 8)
    t.write(INFANT, 8, need)
    r["gomode"] = {"required": need, "total": t.read(ptr, 8)}
    r["room"] = B.warp(t, 0, 193)
    want(r["room"] == [0, 13], "the warp did not reach the Operations Deck (0/13): %r", r["room"])
    s = sax(t)
    want(s is not None and s["pose"] == 0x42, "no SA-X boss waiting in go mode: %r", B.sprites(t))
    t.write(CANARY, 32, 0)
    for i in range(CANARY_N // 4):
        t.write(CANARY + 4 * i, 32, 0xC0DE0000 | i)
    trig = None
    for i in range(120):
        B.hold(t, "RIGHT", 1)
        s = sax(t)
        if s and t.read(B.SPRITES + 0x38 * s["i"] + 0x2E, 8):     # work1: the SA-X's countdown to appear
            trig = i
            break
    r["trigger_after"] = trig
    want(trig is not None, "walking the ledge did not wake the SA-X: %r", sax(t))
    t.write(B.F_X, 16, floor[0])
    t.write(B.F_Y, 16, floor[1])
    t.run(4)
    # his own jump, before the SA-X shows itself (it waits 80 frames from the trigger)
    vy = []
    t.keys("A")
    for i in range(22):
        fc = t.read(F_FRAME8, 8)
        t.run(1)
        if t.read(F_FRAME8, 8) != fc:           # (a frame Fusion's main loop missed changes nothing: not counted)
            vy.append(struct.unpack("<i", bytes(t.mem(SOMA_VY, 4)))[0])
        if i == 19:
            t.keys("none")
    t.keys("none")
    r["his_jump_vy"] = vy


def appear(t, want, r):
    on = None
    vy = []
    for i in range(300):
        fc = t.read(F_FRAME8, 8)
        t.run(1)
        h = mh(t)
        if h["on"] == 1 and on is None:
            on = i
        if on is not None and t.read(F_FRAME8, 8) != fc:
            vy.append(mir(t)["vy"])
            if len(vy) >= 22:
                break
    r["appear_after"] = on
    want(on is not None, "appear: the mirror did not take the SA-X sprite: %r %r", mh(t), sax(t))
    if on is None:
        return False
    m = mir(t)
    a, d, s, i = bal(t)
    r["mirror_set"] = {k: m[k] for k in ("weapon", "red", "atk", "def", "str", "intl", "mp", "mpMax", "reach")}
    r["his_bal"] = [a, d, s, i]
    r["mirror_jump_vy"] = vy
    want(m["weapon"] == BROADSWORD and m["red"] == t.read(CMB + 5, 8),
         "appear: the mirror's set is not his: %r (his red %d)", r["mirror_set"], t.read(CMB + 5, 8))
    want(m["atk"] >= a and m["def"] == d and m["str"] == s and m["intl"] == i,
         "appear: the mirror's figures are not his: %r against %r", r["mirror_set"], r["his_bal"])
    return True


def drawn(t, want, r, out):
    seen = None
    for i in range(300):
        t.run(1)
        h = mh(t)
        ents = [e for e in oam(t) if 0x200 <= e["tile"] < 0x240 and e["pal"] == 8]
        if h["drawn"] >= 8 and len(ents) >= 8:
            seen = i
            break
    r["drawn_after"] = seen
    pal = list(struct.unpack("<16H", bytes(t.mem(PAL_OBJ + 8 * 32, 32))))
    rgb = [(c & 31, (c >> 5) & 31, (c >> 10) & 31) for c in pal[1:]]
    r["row8"] = pal
    t.shot(os.path.join(out, "drawn.png"))
    want(seen is not None, "drawn: no mirror's entries in OBJ tiles 0x200-0x23F with row 8: %r", mh(t))
    want(all(c[0] >= c[1] and c[0] >= c[2] for c in rgb) and any(c[0] > c[1] + 4 for c in rgb),
         "drawn: row 8 does not hold his colours recoloured red: %r", pal)
    want(t.read(SAX_DATA, 8) == 0, "drawn: the SA-X's own picture is on (gSaXData.screenFlag %d)",
         t.read(SAX_DATA, 8))


def moves(want, r):
    """From the first frame gravity acts (the first speed above the jump's own), 14 frames, his and the mirror's."""
    def tail(v):
        i = 0
        while i < len(v) and v[i] <= JUMP_VY:
            i += 1
        return v[i:i + 14]
    a, b = tail(r.get("his_jump_vy", [])), tail(r.get("mirror_jump_vy", []))
    r["moves"] = {"his": a, "mirror": b}
    want(len(a) == 14 and a == b, "moves: the mirror's jump is not his: %r", r["moves"])


def stand_until(t, want, r, key, frames, keep_away=False):
    """He stands (facing it); the mirror comes. keep_away: he walks away while it is nearer than 64 px. Returns the
    frame the mirror's count `key` rose, with his HP and life.c's record around it."""
    m0 = mir(t)[key]
    for i in range(frames):
        s = sax(t)
        kk = "none"
        if s:
            dx = s["x"] - t.read(B.F_X, 16)
            if keep_away and abs(dx) < 64 * 4:
                kk = "LEFT" if dx > 0 else "RIGHT"
        hp0, l0 = t.read(SOMA_HP, 16), life(t)
        t.keys(kk)
        t.run(1)
        m = mir(t)
        if m[key] > m0:
            t.keys("none")
            return {"after": i, "hp0": hp0, "hp1": t.read(SOMA_HP, 16), "life0": l0, "life1": life(t), "mir": {
                k: m[k] for k in ("atk", "lastFig", "lastCost", "swingHits", "soulHits", "slots")}}
    t.keys("none")
    return None


def hit_ok(want, r, tag, res, fig, d):
    want(res is not None, "%s: no hit of the mirror's on him", tag)
    if res is None:
        return
    cost = max(1, 2 * fig - d)
    r[tag] = dict(res, fig=fig, def_=d, want_cost=cost)
    want(res["life1"]["hits"] == (res["life0"]["hits"] + 1) & 0xFF and res["life1"]["raw"] == fig
         and res["life1"]["cost"] == cost and res["hp0"] - res["hp1"] == cost,
         "%s: not Fusion's path with the mirror's figure (raw %d, cost 2 x %d - %d = %d): %r",
         tag, fig, fig, d, cost, res)


def fight(t, want, r):
    t.write(SOMA_HP, 16, 9999)
    a = bal(t)[0]
    k = B.numbers_k("BOSS_DMG_OUT_K")
    s = sax(t)
    want(s is not None, "fight: no SA-X sprite")
    if s is None:
        return False
    hp = 3 * (a // k) or 3
    t.write(B.SPRITES + 0x38 * s["i"] + 0x14, 16, hp)
    r["fight_health"] = hp
    f0, n, done = t.read(F_FRAME8, 8), 0, None
    lags = 0
    for i in range(3000):
        s = sax(t)
        if not s or s["hp"] == 0 or mh(t)["on"] != 1:
            done = i
            break
        x = t.read(B.F_X, 16)
        dx = s["x"] - x
        face = bool(t.read(B.F_DIR, 16) & 0x10)
        if face != (dx > 0):
            kk = "RIGHT" if dx > 0 else "LEFT"
        elif abs(dx) > 40 * 4:
            kk = "RIGHT" if dx > 0 else "LEFT"
        else:
            kk = "B" if i % 16 < 2 else "none"
        fa = t.read(F_FRAME8, 8)
        t.keys(kk)
        t.run(1)
        lags += ((t.read(F_FRAME8, 8) - fa) & 0xFF) != 1
        n += 1
    t.keys("none")
    r["fight"] = {"frames": done, "missed_frames": lags, "mirror": {k: v for k, v in mir(t).items() if k != "pal"}}
    want(done is not None, "fight: the SA-X's Soma outlived 3,000 frames: %r", sax(t))
    want(lags == 0, "fight: Fusion missed %d frames with two Somas swinging", lags)
    return done is not None


def kneel(t, want, r, out):
    rows = []
    shot = False
    for i in range(240):
        t.run(1)
        s = sax(t)
        h = mh(t)
        m = mir(t)
        rows.append({"pose": s["pose"] if s else None, "on": h["on"], "drawn": h["drawn"], "anim": m["anim"],
                     "screen": t.read(SAX_DATA, 8)})
        if s and 0x52 <= s["pose"] and not shot and i > 30:
            t.shot(os.path.join(out, "kneel.png"))
            shot = True
    r["kneel_rows"] = rows[:6] + rows[-3:]
    good = [x for x in rows if x["pose"] is not None and 0x51 <= x["pose"] <= 0x54 and x["on"] == 2
            and x["drawn"] >= 8 and x["anim"] in (2, 9) and x["screen"] == 0]
    want(len(good) >= 200, "kneel: the defeat path did not show the mirror kneeling (%d of 240 frames): %r",
         len(good), r["kneel_rows"])


def monster(t, want, r):
    seen = None
    for i in range(600):
        t.run(1)
        if B.find(t, SAX_MONSTER) and not sax(t):
            seen = i
            break
    r["monster_after"] = seen
    r["mh_after"] = mh(t)
    want(seen is not None and mh(t)["on"] == 0, "monster: no SA-X monster after the kneel: %r", B.sprites(t))
    return seen is not None


def corex(t, want, r, out):
    mon = B.find(t, SAX_MONSTER)
    a = bal(t)[0]
    one = max(1, a // B.numbers_k("SOMA_DMG_OUT_K"))
    t.write(B.SPRITES + 0x38 * mon["i"] + 0x14, 16, one)
    t.write(SOMA_HP, 16, 9999)
    done = None
    for i in range(1200):
        if B.find(t, ICE_CORE):
            done = i
            break
        m = B.find(t, SAX_MONSTER)
        kk = "none"
        if m and m["hp"]:
            x = t.read(B.F_X, 16)
            dx = m["x"] - x
            face = bool(t.read(B.F_DIR, 16) & 0x10)
            if face != (dx > 0) or abs(dx) > 48 * 4:
                kk = "RIGHT" if dx > 0 else "LEFT"
            else:
                kk = "B" if i % 16 < 2 else "none"
        t.keys(kk)
        t.run(1)
    t.keys("none")
    r["corex_after"] = done
    t.run(30)
    t.shot(os.path.join(out, "corex.png"))
    want(done is not None, "corex: the monster did not become the Ice Beam Core-X: %r", B.sprites(t))


def run(check, souls=False):
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SAX_MUTATE", "")
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    defines = {MUT[mut]: 1} if mut in MUT else None
    img, _ = C.build_variant("soma-sax" + ("-mut-" + mut if defines else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"], defines=defines, **opts)
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        to_fight(t, p, P, want, res, red=SKELETON if souls else None, blue=PANTHER if souls else None,
                 floor=FLOOR_FAR if souls else FLOOR)
        if not problems and appear(t, want, res):
            a, d, s_, i_ = bal(t)
            if souls:
                blue_step(t, want, res)
                rec = res.get("mirror_set", {})
                want(rec.get("red") == SKELETON, "appear: the mirror's red soul is not the Skeleton: %r", rec)
                m = mir(t)
                fig = (m["str"] * mult_of(t, SKELETON) // 10 + m["intl"] // 4 + mult_of(t, SKELETON) * 6) // 16
                his0 = bytes(t.mem(CMB + 0x28, 6 * 0x18))[::0x18]
                res2 = stand_until(t, want, res, "soulHits", 1500, keep_away=True)
                hit_ok(want, res, "soul", res2, fig, m["def"])
                if res2:
                    want(any(k in SO_BONE_KINDS for k in res2["mir"]["slots"][4:]) or res2["mir"]["soulHits"],
                         "soul: no slot of the mirror's held lane O's kind: %r", res2["mir"]["slots"])
                his1 = bytes(t.mem(CMB + 0x28, 6 * 0x18))[::0x18]
                res["his_slots"] = [list(his0), list(his1)]
                want(not any(his1), "soul: his own slots threw something: %r", list(his1))
            else:
                drawn(t, want, res, out)
                moves(want, res)
                t.write(SOMA_HP, 16, 9999)
                m = mir(t)
                hit_ok(want, res, "swing", stand_until(t, want, res, "swingHits", 1500), m["atk"], m["def"])
                fig = (m["str"] * 45 // 10 + m["intl"] // 4 + 45 * 6) // 16
                hit_ok(want, res, "soul", stand_until(t, want, res, "soulHits", 2000, keep_away=True), fig,
                       m["def"])
                if fight(t, want, res):
                    kneel(t, want, res, out)
                    if monster(t, want, res):
                        corex(t, want, res, out)
                cn = [t.read(CANARY + 4 * i, 32) for i in range(CANARY_N // 4)]
                res["canary_bad"] = [i for i, v in enumerate(cn) if v != (0xC0DE0000 | i)]
                want(not res["canary_bad"], "canary: EWRAM after struct Mir was written: %r", res["canary_bad"][:8])
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


def mult_of(t, soul):
    """The soul's multiplier from Aria's red soul record (+0xA) in the image (combat.c sa_aria_red_souls)."""
    import layout
    a = layout.load().to_combined("aria", 0x080E1598) + 16 * soul + 10
    return t.read(a, 16)


def soma_sax(check="soma-sax"):
    return run(check)


def soma_sax_souls(check="soma-sax-souls"):
    return run(check, souls=True)


CHECKS = {"soma-sax": soma_sax, "soma-sax-souls": soma_sax_souls}
