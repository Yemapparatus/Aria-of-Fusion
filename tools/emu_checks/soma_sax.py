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
frames. A canary over EWRAM 0x02019FC0-0x02019FFF (after struct Mir and lane SX's struct Sox, 0x02019E00-0x02019FBF, R2)
is written there and read at the end.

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
  sounds    (m12 12) Its first song (as it came) was his jump's, 185; on the frame its next swing begins, Fusion's track
            group 5 (the SA-X's own: sound entry 600's group in the image is 5) plays the mirror's header copy
            (struct Mir +0x1D0), whose track pointers are the Broadsword's swing song's (Aria's record +0x18, the
            header from Aria's song table in the image), and the newest song it started is that one.
  soul      He keeps away from it; it throws its spear: his HP falls by 2 x the soul's figure - DEF, the figure Aria's
            (STR x 45 / 10 + INT / 4 + 6 x 45) / 16 for the mirror's STR and INT.
  fight     His HP set to 9999; the SA-X's health set to three of his swings (his ATK / BOSS_DMG_OUT_K each). He faces it
            and swings (the Broadsword) whenever it is within 40 px: its health falls to 0 within 3,000 frames. Fusion's
            8-bit frame counter missed no frame from the appearance to the defeat (two Somas swinging heavy weapons on
            the MARS base: m12-sax-soma.md 3).
  kneel     At 0 health the sprite's pose becomes 0x51-0x54 (Fusion's kneel and transformation), struct Mh +1 is 2, the
            mirror is drawn crouched (Aria's 9, then 2) with gSaXData.screenFlag 0.
  monster   Within 600 frames the SA-X monster (0xC1) is a primary sprite and the SA-X sprite is gone; struct Mh +1 is 0.
  corex     The monster's health set to one of his swings; he swings at it until it is 0 (charged swings since
            2026-11-21: lane C, tools/emu_checks/_charged.py; the monster takes only those, lane S's rule); within
            1,200 frames it is the Ice Beam Core-X (0xC2): Fusion's own phase 2 and core, as before.
  canary    EWRAM 0x02019FC0-0x02019FFF unchanged (lane SX, R2: the part of the old canary its struct Sox leaves).
soma-sax-souls   The same start with his red soul poked to the Skeleton (byte 3, combat.c Cmb +5) and his blue soul to
            Black Panther (byte 3, combat.c struct Guard +1) before the fight, and he is put at the arena's left end
            (x 400) instead:
  appear    The mirror's red soul is 3.
  blue      Its blue soul is 3; far from him it dashes toward him at 4 px a frame (soma.c DASH) for 8 frames running,
            Aria's 3 drawn (counted by Fusion's frames).
  soul      It throws the Skeleton's bone through lane O's own code (souls.c souls_red_begin and _step on the mirror's slot,
            struct Mh +0 the owner while they run): a slot of the mirror's holds lane O's kind; his HP falls by
            2 x figure - DEF (the Skeleton's multiplier from Aria's record); his own slots threw nothing.
soma-sax-slime   (m12 12) The same start, his red soul the Slime (32), his blue soul Buer (4), he at the arena's left end:
  appear    The mirror's souls are 32 and 4.
  buer      Near him its wheels come out: radius 28 reached, two entries from OBJ 0x240 with row 9; a wheel hurts him
            through Fusion's path with Aria's figure for Buer's touch, 12 + (12 >> 3) x (INT >> 1), cost 2 x fig - DEF.
  slime     It throws its Slime (slot on 0xE3): its steps 3 px a frame (12 Fusion sub-pixels, the median), drawn from OBJ
            0x300/0x301 with row 11; it hurts him with Aria's figure for the Slime's multiplier.
  axe       (for the integration's reds_owner switch) His red soul and the mirror's poked to Axe Armor (5), the mirror's
            slots emptied and MP filled: it throws reds.c's axe (a slot holds K_AXE 0x14), which hurts him with Aria's
            figure for Axe Armor's multiplier (his invincibility held at 0).
soma-sax-mandragora   (m12 12) The same start, his red soul Mandragora (38), blue soul Flying Armor (1), on the floor:
  appear    The mirror's souls are 38 and 1.
  armor     As it comes it falls far from him: Flying Armor holds its fall (floatFrames 10 or more, its vertical speed
            growing by 8/1024 px a frame for 8 Fusion frames running: Aria's 1/128 px, m8 31), the armour drawn from
            OBJ 0x240/0x244 with row 9.
  mandragora  Near him it throws Mandragora (slot on 0xE4) for 50 MP (the lead's), drawn (its stalk, OBJ 0x30C/0x30D,
            row 11); its scream hurts him once with Aria's figure for Mandragora's multiplier (his invincibility timer held
            at 0 for the step, so that the one scream its MP allows is not lost to a swing's invincibility).
Mutations (SOMA_SAX_MUTATE): old (SOMA_MUT_SAX_OLD: no mirror, Fusion's SA-X) fails appear; swing
(SOMA_MUT_MIRROR_SWING) fails swing; soul (SOMA_MUT_MIRROR_SOUL) fails soul, in both; float (SOMA_MUT_MIRROR_FLOAT: the
jump with a gravity of 1/8 px a frame per frame) fails moves; kneel (SOMA_MUT_MIRROR_NO_KNEEL: at 0 health it goes on)
fails kneel and monster; blue (SOMA_MUT_MIRROR_NO_BLUE: no dash) fails blue; draw (SOMA_MUT_MIRROR_NO_DRAW: no
entries of its own) fails drawn; figs (SOMA_MUT_MIRROR_FIGS: its hits worth Fusion's 99 for the SA-X) fails swing;
silent (SOMA_MUT_MIRROR_SILENT) fails sounds; buer (SOMA_MUT_MIRROR_NO_BUER) fails buer; slime (SOMA_MUT_MIRROR_NO_SLIME)
fails slime; soul fails slime and axe (soma-sax-slime); armor (SOMA_MUT_MIRROR_NO_ARMOR) fails armor; mandragora
(SOMA_MUT_MIRROR_NO_MANDRAGORA) fails mandragora; owner (REDS_MUT_OWNER_IGNORED: lane O's owner record never seen, so
the mirror's reds.c soul hits the station's sprites, not him; round 5's integration, m8-soma-mode.md 67) fails axe.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import soma_boss as B
from . import soma_elements as E
from ._charged import charged       # lane C, 2026-11-21: his charged swing for a bot (B held, let go when full)

import sram_trace as T  # noqa: E402

INFANT = 0x0300003B + 3                 # MARS PermanentUpgrades_InfantMetroids
METROID_COUNT_PTR = 0x087FF010          # MARS reserve_pointer MetroidCountPointer: total, required
SAX_DATA = 0x03001458                   # mf gSaXData: +0 screenFlag
OAM_HW = 0x07000000
PAL_OBJ = 0x05000200
F_FRAME8 = 0x03000BE5                   # gFrameCounter8Bit
MH, MIR = 0x03006C40, 0x02019C00        # mirror.c struct Mh, struct Mir
MX = 0x03006FC0                         # mirror.c struct Mx (round 6's third batch, m12 16)
CANARY, CANARY_N = 0x02019FC0, 0x40        # lane SX, R2: past struct Sox (0x02019E00-0x02019FBF, sox.c)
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
       "draw": "SOMA_MUT_MIRROR_NO_DRAW", "figs": "SOMA_MUT_MIRROR_FIGS", "slime": "SOMA_MUT_MIRROR_NO_SLIME",
       "mandragora": "SOMA_MUT_MIRROR_NO_MANDRAGORA", "buer": "SOMA_MUT_MIRROR_NO_BUER",
       "armor": "SOMA_MUT_MIRROR_NO_ARMOR", "silent": "SOMA_MUT_MIRROR_SILENT",
       "owner": "REDS_MUT_OWNER_IGNORED"}      # round 5's integration: lane O's owner record never seen (reds.c)
GUARD = 0x030061C4                      # combat.c struct Guard: +1 his blue soul
PANTHER = 3                             # Black Panther's equipped byte
DASH = 16                               # soma.c DASH: 4 px a frame, in sub-pixels
# m12 12: the Slime and Mandragora (combat.c's own red souls), Buer and Flying Armor, the mirror's sounds
SLIME, MANDRAGORA = 32, 38              # their equipped bytes (combat.c SOUL_SLIME, SOUL_MANDRAGORA)
BUER, FLYING_ARMOR = 4, 1               # combat.c SOUL_BUER, SOUL_FLYING_ARMOR
SL_ON, MD_ON = 0xE3, 0xE4               # mirror.c SL_ON_M, MD_ON_M
MD_COST = 50                            # the lead, 2026-11-20
MS_TILE, MS_ROW, MB_TILE, MB_ROW = 0x300, 11, 0x240, 9      # mirror.c: its soul tiles and row, its blue soul's
SND_COPY = MIR + 0x1D0                  # struct Mir +0x1D0: the header copy its songs are started from
F_TRACKS = 0x080A8CDC                   # mf sMusicTrackDataRom (Fusion): 8 x 12 B, +0 the group's TrackData
F_SOUND_ENTRIES = 0x080A8D3C            # mf sSoundDataEntries (sound/sound_entries.s, after it): 8 B, +4 u16 group
SOUND_SA_X_WALK_FOOTSTEP = 600          # mf SOUND_SA_X_* 600-609
A_SONGS = 0x0827CD38                    # cvaos gSongTable (sound.c sa_a_gSongTable): 8 B, +0 the header
A_WEAPONS = 0x08505D3C                  # Aria's weapon records (sa_aria_weapons): 28 B, +0x18 u16 the swing's song
SONG_JUMP = 185
HERO_INV = 0x03001244 + 5               # mf gSamusData.invincibilityTimer
AXE, K_AXE = 5, 0x14                    # Axe Armor's equipped byte; reds.c K_AXE (a reds.c kind: lane O's owner record)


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
    m = bytes(t.mem(MIR, 0x200))
    u16 = lambda o: m[o] | m[o + 1] << 8
    s32 = lambda o: struct.unpack_from("<i", m, o)[0]
    return {"magic": struct.unpack_from("<I", m, 0)[0], "weapon": m[4], "red": m[5], "state": m[0xB],
            "x": s32(0xC) >> 8, "y": s32(0x10) >> 8, "vx": s32(0x14), "vy": s32(0x18), "grounded": m[0x1E],
            "anim": m[0x20], "holdA": m[0x27], "t": m[0x28], "kind": m[0x2A], "atk": u16(0x38), "def": u16(0x3A),
            "str": u16(0x3C), "intl": u16(0x3E), "mp": u16(0x40), "mpMax": u16(0x42), "reach": u16(0x48),
            "swings": u16(0x50), "swingHits": u16(0x52), "throws": u16(0x54), "soulHits": u16(0x56),
            "jumps": u16(0x58), "hitsTaken": u16(0x5C), "lastFig": u16(0x60), "lastCost": u16(0x62),
            "pal": list(struct.unpack_from("<16H", m, 0x80)), "slots": [m[0x100 + 0x18 * k] for k in range(6)],
            "refused": list(m[0xB6:0xBA]), "near": struct.unpack_from("<h", m, 0xBA)[0], "blue": m[6],
            "buOn": m[0x1E0], "buRad": m[0x1E1], "buHits": u16(0x1F8), "buStarts": u16(0x1FA), "armorOn": m[0xE2],
            "armorAct": m[0xE3], "floatFrames": u16(0xE8), "sounds": u16(0xEC), "sndLost": u16(0xEE),
            "sndIds": [u16(0xF0 + 2 * i) for i in range(4)], "mdHit": list(m[0xF8:0xFA]), "slimeThrows": u16(0xFC),
            "mdThrows": u16(0xFE), "frames": u16(0x44), "abil": m[0xA], "yellow": m[7], "ay": struct.unpack_from("<h", m, 0x1C)[0],
            "kickPlan": m[0xBD], "dkMay": m[0x1FC], "dkBounce": m[0x1FD], "kicks": m[0x1FE], "kickHits": m[0x1FF],
            "sp": [{"on": m[0x100 + 0x18 * k], "x": s32(0x104 + 0x18 * k) >> 8, "y": s32(0x108 + 0x18 * k) >> 8}
                   for k in range(4, 6)]}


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


def to_fight(t, p, P, want, r, red=None, weapon=BROADSWORD, blue=None, floor=FLOOR, abil=0, poke=True):
    """The test start: his record, go mode, the Operations Deck, the trigger, the floor; his jump recorded first.
    abil (m12 13.3): ability bits added to his (soma.c SomaState +0x22), which the mirror copies when it comes.
    poke=False (m12 15): go mode is not poked (no infant Metroid): the image's own rule must bring it."""
    B.to_station(t, p, P, want, weapon=weapon)
    if abil:
        t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | abil)
    if red is not None:
        t.write(CMB + 5, 8, red)                # combat.c Cmb +5: his red soul (lane O's checks do the same)
    if blue is not None:
        t.write(GUARD + 1, 8, blue)             # combat.c struct Guard +1: his blue soul
    ptr = t.read(METROID_COUNT_PTR, 32)
    need = t.read(ptr + 1, 8)
    if poke:
        t.write(INFANT, 8, need)
    r["gomode"] = {"required": need, "total": t.read(ptr, 8), "infants": t.read(INFANT, 8), "poked": poke}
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


def appear(t, want, r, weapon=BROADSWORD):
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
    r["appear_sounds"] = {"sounds": m["sounds"], "first": m["sndIds"][1], "lost": m["sndLost"]}
    a, d, s, i = bal(t)
    r["mirror_set"] = {k: m[k] for k in ("weapon", "red", "atk", "def", "str", "intl", "mp", "mpMax", "reach")}
    r["his_bal"] = [a, d, s, i]
    r["mirror_jump_vy"] = vy
    want(m["weapon"] == weapon and m["red"] == t.read(CMB + 5, 8),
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


def stand_until(t, want, r, key, frames, keep_away=False, each=None, vulnerable=False):
    """He stands (facing it); the mirror comes. keep_away: he walks away while it is nearer than 64 px. Returns the
    frame the mirror's count `key` rose, with his HP and life.c's record around it. each(t, m0, m1): after each frame,
    with struct Mir before and after it (only frames Fusion's main loop ran). vulnerable: his invincibility timer is
    held at 0 (each attack of the mirror's finds him open)."""
    m0 = mir(t)[key]
    for i in range(frames):
        s = sax(t)
        kk = "none"
        if s:
            dx = s["x"] - t.read(B.F_X, 16)
            if keep_away and abs(dx) < 64 * 4:
                kk = "LEFT" if dx > 0 else "RIGHT"
        if vulnerable:
            t.write(HERO_INV, 8, 0)
        hp0, l0 = t.read(SOMA_HP, 16), life(t)
        fc = t.read(F_FRAME8, 8) if each else 0
        mb = mir(t) if each else None
        t.keys(kk)
        t.run(1)
        m = mir(t)
        if each and t.read(F_FRAME8, 8) != fc:
            each(t, mb, m)
        if m[key] > m0:
            t.keys("none")
            return {"after": i, "hp0": hp0, "hp1": t.read(SOMA_HP, 16), "life0": l0, "life1": life(t), "mir": {
                k: m[k] for k in ("atk", "lastFig", "lastCost", "swingHits", "soulHits", "slots")}}
    t.keys("none")
    return None


def mimic_fig(fig):
    """Lane SX, batch 14 (numbers.h MIMIC_STR_NUM / MIMIC_STR_DEN; m14-sox.md 13.1): what a hit of the mirror's of
    figure `fig` is worth on him (life.c's raw figure): a little less than his own figure, at least 1."""
    f = (fig or 1) * B.numbers_k("MIMIC_STR_NUM") // B.numbers_k("MIMIC_STR_DEN")
    return f or 1


def hit_ok(want, r, tag, res, fig, d):
    want(res is not None, "%s: no hit of the mirror's on him", tag)
    if res is None:
        return
    fig0, fig = fig, mimic_fig(fig)
    cost = max(1, 2 * fig - d)
    r[tag] = dict(res, fig=fig, fig_his=fig0, def_=d, want_cost=cost)
    want(res["life1"]["hits"] == (res["life0"]["hits"] + 1) & 0xFF and res["life1"]["raw"] == fig
         and res["life1"]["cost"] == cost and res["hp0"] - res["hp1"] == cost,
         "%s: not Fusion's path with the mirror's figure (raw %d, cost 2 x %d - %d = %d): %r",
         tag, fig, fig, d, cost, res)


def addr(game, a):
    import layout
    return layout.load().to_combined(game, a)


def group5(t):
    """Fusion's track group 5 (the SA-X's own sounds): its TrackData, the header it plays, playing."""
    tr = t.read(addr("fusion", F_TRACKS) + 12 * 5, 32)
    return {"track": tr, "header": t.read(tr + 0x10, 32), "playing": bool(t.read(tr, 8) & 2)}


def sounds(t, want, r):
    """m12 12: its first song (at its coming) is his jump's; on the frame its next swing begins, Fusion's group 5 plays
    the mirror's header copy (struct Mir +0x1D0), whose tracks are the weapon's swing song's (Aria's record +0x18, its
    header from Aria's song table in the image); group 5 is the SA-X's own (sound entry 600's, read in the image)."""
    grp = t.read(addr("fusion", F_SOUND_ENTRIES) + 8 * SOUND_SA_X_WALK_FOOTSTEP + 4, 16)
    wid = t.read(addr("aria", A_WEAPONS) + 28 * BROADSWORD + 0x18, 16)
    hdr = t.read(addr("aria", A_SONGS) + 8 * wid, 32)
    n = t.read(hdr, 8)
    tracks = bytes(t.mem(hdr + 8, 4 * n))
    m0, seen = mir(t), None
    for i in range(1500):
        t.keys("none")
        t.run(1)
        m = mir(t)
        if m["swings"] > m0["swings"]:
            g = group5(t)
            seen = {"after": i, "group5": g, "ids": m["sndIds"], "sounds": m["sounds"],
                    "newest": m["sndIds"][m["sounds"] & 3], "copy_ok": bytes(t.mem(SND_COPY + 8, 4 * n)) == tracks,
                    "lost": m["sndLost"]}
            break
    r["sounds"] = {"sa_x_group": grp, "swing_song": wid, "tracks": n, "at_appear": r.get("appear_sounds"),
                   "swing": seen}
    want(grp == 5, "sounds: the SA-X's sound entry 600 is not on group 5 in this image: %r", grp)
    ap = r.get("appear_sounds") or {}
    want(ap.get("sounds", 0) >= 1 and ap.get("first") == SONG_JUMP,
         "sounds: the mirror's coming started no jump song (%d): %r", SONG_JUMP, ap)
    want(seen is not None and seen["newest"] == wid and seen["group5"]["header"] == SND_COPY
         and seen["group5"]["playing"] and seen["copy_ok"],
         "sounds: the mirror's swing did not start the weapon's song %d on group 5 from its copy: %r", wid, seen)


def oam_count(t, tiles, row):
    return len([e for e in oam(t) if e["tile"] in tiles and e["pal"] == row])


def buer(t, want, r):
    """m12 12: Buer worn: the mirror puts its wheels out near him; they grow to 28 px and are drawn (OBJ 0x240, row 9,
    two entries); a wheel hurts him through Fusion's path with Aria's figure for Buer's touch, 12 + 1 x INT / 2 (combat.c
    blue_worth), 2 x figure - DEF."""
    m = mir(t)
    fig = 12 + (12 >> 3) * (m["intl"] >> 1)
    seen = {"rad": 0, "wheels": 0}

    def each(t, a, b):
        seen["rad"] = max(seen["rad"], b["buRad"])
        if b["buOn"]:
            seen["wheels"] = max(seen["wheels"], oam_count(t, (MB_TILE,), MB_ROW))
    t.write(SOMA_HP, 16, 9999)
    res = stand_until(t, want, r, "buHits", 1500, each=each)
    hit_ok(want, r, "buer", res, fig, m["def"])
    m1 = mir(t)
    r["buer_seen"] = dict(seen, starts=m1["buStarts"], blue=m1["blue"])
    want(m1["blue"] == BUER and m1["buStarts"] >= 1 and seen["rad"] == 28 and seen["wheels"] >= 2,
         "buer: the wheels did not come out at 28 px and drawn from OBJ 0x240 row 9: %r", r["buer_seen"])


def slime(t, want, r):
    """m12 12: the Slime worn: the mirror throws it (struct Mir slot on = 0xE3); it moves 3 px a frame (Aria's, combat.c
    slime_step) and is drawn from OBJ 0x300/0x301 with row 11; it hurts him by Aria's figure for the Slime's multiplier,
    2 x figure - DEF."""
    m = mir(t)
    mult = mult_of(t, SLIME)
    fig = (m["str"] * mult // 10 + m["intl"] // 4 + mult * 6) // 16
    seen = {"steps": [], "drawn": 0}

    def each(t, a, b):
        for k in range(2):
            if a["sp"][k]["on"] == SL_ON and b["sp"][k]["on"] == SL_ON:
                dx, dy = b["sp"][k]["x"] - a["sp"][k]["x"], b["sp"][k]["y"] - a["sp"][k]["y"]
                if dx or dy:
                    seen["steps"].append(round((dx * dx + dy * dy) ** 0.5, 2))
        if any(sp["on"] == SL_ON for sp in b["sp"]):
            seen["drawn"] = max(seen["drawn"], oam_count(t, (MS_TILE, MS_TILE + 1), MS_ROW))
    t.write(SOMA_HP, 16, 9999)
    # (round 6's third batch, m12 16.1: a Slime's hit costs a new Soma 111 of his 320, more than a quarter, so since then
    # it throws him back as Aria does; two in the buer step left him against the arena's left wall with the mirror's MP
    # spent on Buer, where it only swung. So he is put 100 px before it on the open floor and its MP filled: test
    # shortcuts, as the axe step's)
    mx = mir(t)
    t.write(B.F_X, 16, mx["x"] + 400 if mx["x"] < MIDDLE else mx["x"] - 400)
    t.write(B.F_Y, 16, FLOOR[1])
    t.write(MIR + 0x40, 16, mx["mpMax"])
    res = stand_until(t, want, r, "soulHits", 2000, keep_away=True, each=each)
    hit_ok(want, r, "slime", res, fig, m["def"])
    st = sorted(seen["steps"])
    med = st[len(st) // 2] if st else None
    r["slime_seen"] = {"throws": mir(t)["slimeThrows"], "median_step": med, "steps": seen["steps"][:24],
                       "drawn": seen["drawn"], "mult": mult}
    want(mir(t)["slimeThrows"] >= 1 and med is not None and abs(med - 12) <= 0.5 and seen["drawn"] >= 1,
         "slime: no Slime of the mirror's moving 3 px a frame (12 sub-px) drawn from OBJ 0x300 row 11: %r",
         r["slime_seen"])


def axe(t, want, r):
    """Lane I's request (the integration's reds_owner switch: a reds.c kind thrown by the mirror had not run): his red
    soul and the mirror's set to Axe Armor (5) mid-fight, the mirror's soul slots emptied and its MP filled (test
    shortcuts: the slime step's Slimes and MP), and the two put on the arena's floor 50 px apart (wherever the slime
    step left them); it throws its axe (a slot of the mirror's holds reds.c's K_AXE, 0x14), which hurts him by Aria's
    figure for Axe Armor's multiplier, 2 x figure - DEF (his invincibility held at 0)."""
    t.write(B.F_X, 16, FLOOR[0])
    t.write(B.F_Y, 16, FLOOR[1])
    t.write(MIR + 0xC, 32, (FLOOR[0] + 200) << 8)       # struct Mir x, y, vy (1/1024 px)
    t.write(MIR + 0x10, 32, (FLOOR[1] + 1) << 8)
    t.write(MIR + 0x18, 32, 0)
    t.write(CMB + 5, 8, AXE)
    t.write(MIR + 5, 8, AXE)
    # (round 6's third batch, m12 16.2: his blue soul taken off, and the mirror's with it, since its set follows his: with
    # his invincibility held at 0 Buer's wheels would hit him every frame, and the step's 1,500 frames outlast his HP)
    t.write(GUARD + 1, 8, 0)
    for k in (4, 5):
        t.write(MIR + 0x100 + 0x18 * k, 8, 0)
    m = mir(t)
    t.write(MIR + 0x40, 16, m["mpMax"])
    mult = mult_of(t, AXE)
    fig = (m["str"] * mult // 10 + m["intl"] // 4 + mult * 6) // 16
    kinds = set()

    def each(t, a, b):
        kinds.update(sp["on"] for sp in b["sp"] if sp["on"])
    t.write(SOMA_HP, 16, 9999)
    res = stand_until(t, want, r, "soulHits", 1500, keep_away=True, each=each, vulnerable=True)
    hit_ok(want, r, "axe", res, fig, m["def"])
    r["axe_seen"] = {"kinds": sorted(kinds), "mult": mult, "throws": mir(t)["throws"]}
    want(K_AXE in kinds, "axe: no slot of the mirror's held reds.c's Axe Armor (0x14): %r", r["axe_seen"])


def armor(t, want, r):
    """m12 12: Flying Armor worn: falling far from him (more than 48 px) the mirror floats as he does with it (soma.c,
    Aria's: 0.15625 px/f off the fall before the gravity): its fall grows by 1/128 px a frame (8 in 1/1024 px) frame
    after frame, as m8 31 measured in Aria; the armour is drawn (OBJ 0x240, 0x244 with row 9)."""
    rows, drawn = [], 0
    for i in range(600):
        fc = t.read(F_FRAME8, 8)
        t.run(1)
        if t.read(F_FRAME8, 8) == fc:
            continue
        m = mir(t)
        if m["armorOn"]:
            drawn = max(drawn, oam_count(t, (MB_TILE, MB_TILE + 4), MB_ROW))
        rows.append((m["vy"], m["armorAct"]))
        if m["grounded"] and len(rows) > 10:
            break
    incs = [b[0] - a[0] for a, b in zip(rows, rows[1:]) if a[1] and b[1]]
    run = best = 0
    for d in incs:
        run = run + 1 if d == 8 else 0
        best = max(best, run)
    m = mir(t)
    r["armor"] = {"float_frames": m["floatFrames"], "run_of_8": best, "incs": incs[:40], "drawn": drawn,
                  "blue": m["blue"]}
    want(m["blue"] == FLYING_ARMOR and m["floatFrames"] >= 10 and best >= 8 and drawn >= 2,
         "armor: the mirror's fall did not float as his (1/128 px a frame more, 8 frames running) with the armour "
         "drawn: %r", r["armor"])


def mandragora(t, want, r):
    """m12 12: Mandragora worn: near him the mirror throws it (slot on = 0xE4) for 50 MP (the lead's, 2026-11-20); its
    picture is drawn (its stalk, OBJ 0x30C, row 11); its scream hurts him once by Aria's figure for Mandragora's
    multiplier, 2 x figure - DEF. His invincibility timer is held at 0 meanwhile: the mirror has MP for one scream in
    the step, and a swing's hit just before it would otherwise leave him invincible through its 28 frames."""
    m = mir(t)
    mult = mult_of(t, MANDRAGORA)
    fig = (m["str"] * mult // 10 + m["intl"] // 4 + mult * 6) // 16
    seen = {"cost": None, "drawn": 0, "trace": []}

    def each(t, a, b):
        if len(seen["trace"]) < 64 and b["frames"] % 8 == 0:
            seen["trace"].append((b["x"], b["y"], b["vy"], b["grounded"], b["state"], b["armorAct"]))
        if b["mdThrows"] > a["mdThrows"] and seen["cost"] is None:
            seen["cost"] = a["mp"] - b["mp"]
        if any(sp["on"] == MD_ON for sp in b["sp"]):
            seen["drawn"] = max(seen["drawn"], oam_count(t, (MS_TILE + 12, MS_TILE + 13), MS_ROW))
    t.write(SOMA_HP, 16, 9999)
    res = stand_until(t, want, r, "soulHits", 1500, each=each, vulnerable=True)
    hit_ok(want, r, "mandragora", res, fig, m["def"])
    for i in range(16):                 # (the scream hurts on its first frames; its picture shows from the next)
        a = mir(t)
        t.run(1)
        each(t, a, mir(t))
    m1 = mir(t)
    r["mandragora_seen"] = dict(seen, throws=m1["mdThrows"], mult=mult, mp=[m["mp"], m1["mp"]],
                                refused=m1["refused"], mirror_xy=[m1["x"], m1["y"]], state=m1["state"],
                                his_xy=[t.read(B.F_X, 16), t.read(B.F_Y, 16)], swings=m1["swings"])
    want(mir(t)["mdThrows"] >= 1 and seen["cost"] == MD_COST and seen["drawn"] >= 2,
         "mandragora: no Mandragora of the mirror's for 50 MP drawn from OBJ 0x30C row 11: %r",
         {k: v for k, v in r["mandragora_seen"].items() if k != "trace"})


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
                     "screen": t.read(SAX_DATA, 8), "sdpose": t.read(SAX_DATA + 1, 8)})
        if s and 0x52 <= s["pose"] and not shot and i > 30:
            t.shot(os.path.join(out, "kneel.png"))
            shot = True
    r["kneel_rows"] = rows[:6] + rows[-3:]
    # (round 6's third batch, m12 16.6: the mirror kneels until Fusion's transformation begins, gSaXData.pose 12; from
    # then on Fusion's own SA-X picture plays it and the mirror draws nothing)
    pre = [x for x in rows if x["pose"] is not None and 0x51 <= x["pose"] <= 0x54 and x["sdpose"] != 12]
    post = [x for x in rows if x["pose"] is not None and 0x51 <= x["pose"] <= 0x54 and x["sdpose"] == 12]
    good = [x for x in pre if x["on"] == 2 and x["drawn"] >= 8 and x["anim"] in (2, 9) and x["screen"] == 0]
    r["kneel_counts"] = {"pre": len(pre), "good": len(good), "post": len(post),
                         "post_drawn": len([x for x in post if x["drawn"]])}
    want(len(good) >= 100 and len(pre) - len(good) <= 3 and len(post) >= 1
         and not any(x["drawn"] or x["on"] != 2 for x in post),
         "kneel: the defeat path did not show the mirror kneeling until Fusion's transformation, then nothing of its "
         "own: %r %r", r["kneel_counts"], r["kneel_rows"])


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
    """The monster's health set to one of his swings; he ends it with the charged swing (his record given it: since
    round 6 the monster takes only a charged strike, m12 13, and in the playtest batch the charged swing alone, lane C)
    beside it; within 1,500 frames it is the Ice Beam Core-X (0xC2): Fusion's own phase 2 and core."""
    t.write(REC_CHG, 8, t.read(REC_CHG, 8) | 1)
    mon = lambda: B.find(t, SAX_MONSTER)
    m = mon()
    a = bal(t)[0]
    one = max(1, a // B.numbers_k("SOMA_DMG_OUT_K"))
    t.write(B.SPRITES + 0x38 * m["i"] + 0x14, 16, one)
    t.write(SOMA_HP, 16, 9999)
    rig = rig_for(t, mon, 24 * 4, floor=True)
    done = None
    for i in range(1500):
        keep(t)
        if B.find(t, ICE_CORE):
            done = i
            break
        m = mon()
        if m and m["hp"]:
            rig()
            t.keys("B" if i % 80 < 70 else "none")
        else:
            t.keys("none")
        t.run(1)
    t.keys("none")
    r["corex_after"] = done
    t.run(30)
    t.shot(os.path.join(out, "corex.png"))
    want(done is not None, "corex: the monster did not become the Ice Beam Core-X: %r", B.sprites(t))


# ---- Round 6 (m12-sax-soma.md 13): the monster and its Core-X with Soma (soma-sax-monster) ----
DURANDAL = 12                           # Aria's weapon 12: a sword (class 0), no heavy weapon
W_WEAPON = 0x03006040                   # soma.c WeapState +0: the weapon he swings
REC_WEAPON, REC_OWNS = 0x0203E800 + 0x10 + 0x0C, 0x0203E800 + 0x10 + 0x58   # his record: worn weapon, weapon counts
HOME = FLOOR                            # m12 13: where he stands for the Core-X's steps
MIDDLE = FLOOR[0]                       # the arena's middle (its floor runs from about x 400 to past the SA-X's 1696)
ICE_SHELL, ICE_EYE = 0x75, 0x76         # mf SSPRITE_ICE_BEAM_CORE_X_SHELL, _EYE
SR = 0x03006C50                         # mirror.c struct SaxRule: swingRefused, swingTaken, soulRefused, redTaken
CHG = 0x03006E60                        # charge.c struct Chg: +0 the count, +2 the charged swing runs, +6 swings
REC_CHG = 0x0203E800 + 0x10 + 0x190 + 8     # his record's status byte +8: bit 0 the charged swing (charge.c R_CHG)
from .soma_charge import LEAD_MULT as CHARGED_MUL   # lane C's multiplier for his charged swing: 3 since the lead's
                                                     # "3x on all" (2026-11-20; Fusion's own, measured, is 5; m13)
W_ATK, W_FRAC = 0x03006042, 0x03006048  # soma.c WeapState +2 his swing's worth, +8 the remainder by slot
EL_TURNED = 0x03006D57                  # elements.c struct El +0x17: sprites his attacks met and could not hurt
GUARD_ON = GUARD                        # combat.c struct Guard +0: the blue soul out
MONSTER_TOUCH = 50                      # Fusion's monster's contact figure (mf sprite_data.c, read in both ROMs: 50)
MMUT = {"rule": "SOMA_MUT_SAX_RULE_OLD", "swing": "SOMA_MUT_SAX_ANY_SWING", "scale": "SOMA_MUT_SAX_SCALE_OLD",
        "nored": "SOMA_MUT_SAX_CORE_NO_RED"}
MUT.update(MMUT)
MUT["kick"] = "SOMA_MUT_MIRROR_NO_KICK"
MUT["heavy"] = "SOMA_CHG_MUT_HEAVY_CHARGED"     # lane C, 2026-11-21: heavy swings charged, as before (fails mheavy)
# m12 13.3: the mirror's dive kick (Kicker Skeleton), souls.c's numbers (Aria's, m8-soma-souls.md 10)
ABIL_DOUBLE, ABIL_KICK = 4, 8           # soma.c SomaState +0x22: Malphas's double jump, Kicker Skeleton's kick
MS_KICK = 6                             # mirror.c's state while it kicks
DK_VX, DK_VY, DK_BOUNCE_VY = 4096, 4992, -3584 + 232    # 1/1024 px a frame: 4 across, 4.875 down; the rebound
AN_KICK_FAST = 38
A_ATTACK_KINDS = 0x080E1320             # Aria's attack kinds' multipliers, u16 16ths (sub_08021530): [2] the kick


def srule(t):
    return dict(zip(("swingRefused", "swingTaken", "soulRefused", "redTaken"),
                    struct.unpack("<4H", bytes(t.mem(SR, 8)))))


def keep(t, inv=True):
    """Each frame of a rig: his HP, MP and (inv) Fusion's invincibility timer held, so that the sprite's touch neither
    hurts him nor knocks him away (the rule is what is measured, not his survival)."""
    t.write(SOMA_HP, 16, 9999)
    t.write(B.SOMA_MP, 16, 80)
    if inv:
        t.write(HERO_INV, 8, 30)


def hittable(s):
    return s is not None and s["hp"] > 0 and not s["st"] & 0x8000 and not s["pr"] & 0x40


def rig_for(t, find, dx, dy=0, floor=False):
    """A rig: him held dx sub-pixels before the sprite find() returns, on the arena's middle side of it (decided once,
    so that no turn's press cuts a held B), his feet dy below its y, or at its feet on the floor at most (floor). He
    is turned to it here, before any strike. Each call writes his place again (soma.c re-seeds him there) and returns
    the sprite."""
    s = find()
    st = {"right": (s["x"] > MIDDLE) if s else True}

    def rig():
        q = find()
        if q is None:
            return None
        t.write(B.F_X, 16, q["x"] - dx if st["right"] else q["x"] + dx)
        t.write(B.F_Y, 16, min(q["y"], FLOOR[1]) if floor else q["y"] + dy)
        return q
    rig()
    if bool(t.read(B.F_DIR, 16) & 0x10) != st["right"]:
        t.keys("RIGHT" if st["right"] else "LEFT")
        t.run(1)
        t.keys("none")
        rig()
    return rig


def wait_hittable(t, find, frames=600, rig=None):
    for i in range(frames):
        keep(t)
        if rig:
            rig()
        if hittable(find()):
            return i
        t.run(1)
    return None


def strike(t, rig, keys_seq, find=None):
    """Frames of keys (one key string a frame), the rig run before each, his HP, MP and invincibility held. With
    find: each fall of that sprite's health, with the charged swing's flag (charge.c struct Chg +2) after it."""
    falls = []
    for kk in keys_seq:
        keep(t)
        rig()
        hb = hp_of(t, find) if find else None
        t.keys(kk)
        t.run(1)
        ha = hp_of(t, find) if find else None
        if hb is not None and ha is not None and ha < hb:
            falls.append({"took": hb - ha, "charged_on": t.read(CHG + 2, 8)})
    t.keys("none")
    return falls


def hp_of(t, find):
    s = find()
    return s["hp"] if s else None


def snap(t, r, tag):
    r.setdefault("snaps", {})[tag] = {"me": [t.read(B.F_X, 16), t.read(B.F_Y, 16)], "spr": [
        (q["i"], "%02X%s" % (q["id"], "s" if q["sec"] else ""), q["pose"], q["x"], q["y"], q["hp"], "%04X" % q["st"],
         "%02X" % q["pr"]) for q in B.sprites(t)]}


def monster_steps(t, want, r, out):
    """m12 13: the monster takes only his charged strikes, on the bosses' scale; no soul of his hurts it."""
    mon = lambda: B.find(t, SAX_MONSTER)
    near = lambda: rig_for(t, mon, 24 * 4, floor=True)
    r["m_hittable_after"] = wait_hittable(t, mon, rig=near())
    want(r["m_hittable_after"] is not None, "monster: never open to projectiles: %r", mon())
    # mplain: three plain swings of Durandal (class 0) beside it: nothing taken, the rule refused them
    h0, s0, f0 = hp_of(t, mon), srule(t), t.read(CHG + 6, 8)
    falls = []
    for _ in range(3):
        rig = near()
        wait_hittable(t, mon, 120, rig)
        falls += strike(t, rig, ["B"] * 2 + ["none"] * 34, mon)
    s1 = srule(t)
    r["mplain"] = {"hp": [h0, hp_of(t, mon)], "falls": falls, "refused": s1["swingRefused"] - s0["swingRefused"],
                   "charged": t.read(CHG + 6, 8) - f0}
    want(h0 is not None and not falls and r["mplain"]["refused"] >= 1 and r["mplain"]["charged"] == 0,
         "mplain: his plain swing took health from the monster, or never met it: %r", r["mplain"])
    # mcharged: B held 70 frames beside it and let go: the charged swing takes Aria's figure x CHARGED_MUL / BOSS_DMG_OUT_K
    rig = near()
    wait_hittable(t, mon, 300, rig)
    m = mon()
    if m:
        t.write(W_FRAC + m["i"], 8, 0)
    atk = t.read(W_ATK, 16)
    worth = E.rule(atk, E.Aria().weapon_el(DURANDAL), E.BOSSES[SAX_BOSS][0], E.BOSSES[SAX_BOSS][1])[0]
    k = B.numbers_k("BOSS_DMG_OUT_K")
    expect = worth * CHARGED_MUL // k
    s0, c0 = srule(t), t.read(CHG + 6, 8)
    falls = strike(t, rig, ["B"] * 70 + ["none"] * 40, mon)
    s1 = srule(t)
    r["mcharged"] = {"atk": atk, "worth": worth, "k": k, "expect": expect, "falls": falls,
                     "taken": s1["swingTaken"] - s0["swingTaken"], "charged_swings": t.read(CHG + 6, 8) - c0}
    want(len(falls) == 1 and falls[0]["took"] == expect and falls[0]["charged_on"]
         and r["mcharged"]["taken"] == 1 and r["mcharged"]["charged_swings"] == 1,
         "mcharged: the charged swing did not take Aria's figure x %d / %d (%d) once: %r", CHARGED_MUL, k, expect,
         r["mcharged"])
    # mheavy (lane C, 2026-11-21; the lead: "No heavy weapon weakness rule for charge beam ... Yes, charged swing only"):
    # three plain swings of the Broadsword (heavy, class 1), which counted as charged before: nothing taken, refused
    for a, v in ((W_WEAPON, BROADSWORD), (REC_WEAPON, BROADSWORD), (REC_OWNS + BROADSWORD, 1)):
        t.write(a, 8, v)
    h0, s0 = hp_of(t, mon), srule(t)
    falls = []
    for _ in range(3):
        rig = near()
        wait_hittable(t, mon, 120, rig)
        falls += strike(t, rig, ["B"] * 2 + ["none"] * 40, mon)
    s1 = srule(t)
    r["mheavy"] = {"hp": [h0, hp_of(t, mon)], "falls": falls, "refused": s1["swingRefused"] - s0["swingRefused"]}
    for a, v in ((W_WEAPON, DURANDAL), (REC_WEAPON, DURANDAL)):
        t.write(a, 8, v)
    want(h0 is not None and not falls and r["mheavy"]["refused"] >= 1,
         "mheavy: a heavy weapon's plain swing took health from the monster, or never met it: %r", r["mheavy"])
    # mred: his spear thrown at it from 60 px: nothing taken (Fusion's monster takes no missile; the rule: no soul)
    met, falls, tries = 0, [], 0
    while not met and tries < 4:
        tries += 1
        rig = rig_for(t, mon, 60 * 4, floor=True)
        wait_hittable(t, mon, 300, rig)
        e0 = t.read(EL_TURNED, 8)
        falls += strike(t, rig, ["UP+B"] * 2 + ["none"] * 40, mon)
        met = (t.read(EL_TURNED, 8) - e0) & 0xFF
    r["mred"] = {"falls": falls, "turned": met, "tries": tries}
    want(not falls and met >= 1, "mred: his spear took health from the monster, or never met it: %r", r["mred"])
    # mblue: Buer's wheels out about him beside it, 120 frames: nothing taken, the rule refused them
    rig = near()
    s0 = srule(t)
    falls = strike(t, rig, ["R"] * 2 + ["none"] * 118, mon)
    s1 = srule(t)
    r["mblue"] = {"falls": falls, "refused": s1["soulRefused"] - s0["soulRefused"], "guard_on": t.read(GUARD_ON, 8)}
    want(not falls and r["mblue"]["refused"] >= 1,
         "mblue: Buer's wheels took health from the monster, or never met it: %r", r["mblue"])
    strike(t, rig, ["R"] * 2 + ["none"] * 30)           # the wheels put away
    # mtouch: its touch with his invincibility let go: on the bosses' scale, 2 x 50 - DEF (m8 49, life.c)
    rig = near()
    l0, res = life(t), None
    for i in range(400):
        keep(t, inv=False)
        rig()
        t.run(1)
        l1 = life(t)
        if l1["hits"] != l0["hits"]:
            res = l1
            break
    d = bal(t)[1]
    r["mtouch"] = {"life": res, "def": d, "expect": max(1, 2 * MONSTER_TOUCH - d)}
    want(res is not None and res["raw"] == MONSTER_TOUCH and res["cost"] == r["mtouch"]["expect"],
         "mtouch: its touch did not cost 2 x %d - DEF on the bosses' scale: %r", MONSTER_TOUCH, r["mtouch"])
    for i in range(80):                                 # his hurt and invincibility pass
        keep(t)
        t.run(1)
    t.shot(os.path.join(out, "monster.png"))


def core_steps(t, want, r, out):
    """m12 13: the Core-X takes only his red souls (through its eye); no swing, no blue soul."""
    mon = lambda: B.find(t, SAX_MONSTER)
    rig = rig_for(t, mon, 24 * 4, floor=True)
    wait_hittable(t, mon, 300, rig)
    m = mon()
    if m:
        t.write(B.SPRITES + 0x38 * m["i"] + 0x14, 16, 1)
    done = None
    for i in range(1500):
        keep(t)
        if B.find(t, ICE_CORE):
            done = i
            break
        m = mon()
        if m and m["hp"]:
            rig()
            t.keys("B" if i % 80 < 70 else "none")
        else:
            t.keys("none")
        t.run(1)
    t.keys("none")
    r["core_after"] = done
    want(done is not None, "core: the monster did not become the Ice Beam Core-X: %r", B.sprites(t))
    if done is None:
        return
    eye = lambda: B.find(t, ICE_EYE, True)
    core = lambda: B.find(t, ICE_CORE)
    for i in range(300):                                # its shell and eye come out of the X
        keep(t)
        if eye():
            break
        t.run(1)
    # The rig from here: he stands at HOME facing right; the Core-X (it comes to sit on him) is held at a place
    # before him, so that its eye, which turns toward him half a block from the core's middle (mf beam_core_x.c
    # BeamCoreXEyeHandleRotation), stands where the attack of the step reaches.
    place = {"at": None}

    def pinned():
        t.write(B.F_X, 16, HOME[0])
        t.write(B.F_Y, 16, HOME[1])
        c, e = core(), eye()
        if c and place["at"]:
            t.write(B.SPRITES + 0x38 * c["i"] + 4, 16, HOME[0] + place["at"][0])
            t.write(B.SPRITES + 0x38 * c["i"] + 2, 16, HOME[1] + place["at"][1])
            if e:
                t.write(B.SPRITES + 0x38 * e["i"] + 0x2E, 8, 0x80)   # its work1, the eye's turn: toward him (west)
        return e
    pinned()
    if not t.read(B.F_DIR, 16) & 0x10:
        t.keys("RIGHT")
        t.run(1)
        t.keys("none")

    def settle(at, frames=900):
        """The core held at `at` (from HOME) and its eye turned toward him (half a block west of the core's middle:
        it turns only 1/128 of a turn a frame, and not always the short way); 20 frames, then until it is open."""
        place["at"] = at
        for i in range(20):
            keep(t)
            pinned()
            t.run(1)
        return wait_hittable(t, eye, frames, pinned)
    # cblue: Buer's wheels about him (28 px from his middle, 18 px above his feet): the eye on their circle
    r["c_open_after"] = settle((28 * 4 + 32, -18 * 4))
    s0 = srule(t)
    falls = strike(t, pinned, ["R"] * 2 + ["none"] * 158, eye)
    s1 = srule(t)
    r["cblue"] = {"falls": falls, "refused": s1["soulRefused"] - s0["soulRefused"], "guard": t.read(GUARD_ON, 8),
                  "eye": eye()}
    want(not falls and r["cblue"]["refused"] >= 1,
         "cblue: Buer's wheels took health from the Core-X's eye, or never met it: %r", r["cblue"])
    strike(t, pinned, ["R"] * 2 + ["none"] * 30)
    # cswing: a charged swing at the eye 16 px before him at his chest: nothing taken, the rule refused it
    r["cswing_open_after"] = settle((16 * 4 + 32, -18 * 4))
    s0, c0 = srule(t), t.read(CHG + 6, 8)
    falls = strike(t, pinned, ["B"] * 70 + ["none"] * 30, eye)
    s1 = srule(t)
    r["cswing"] = {"falls": falls, "refused": s1["swingRefused"] - s0["swingRefused"],
                   "charged_swings": t.read(CHG + 6, 8) - c0, "eye": eye()}
    want(not falls and r["cswing"]["refused"] >= 1 and r["cswing"]["charged_swings"] == 1,
         "cswing: his charged swing took health from the Core-X's eye, or never met it: %r", r["cswing"])
    # cred: his spear at the eye 52 px before him, 28 px up (where the spear is 10 frames after the throw):
    # Samus's missile's figure (numbers.h SOMA_RED_MISSILE for a new Soma's STR and INT)
    worth = B.numbers_k("SOMA_RED_MISSILE")
    falls, tries, s0 = [], 0, srule(t)
    while not falls and tries < 4:
        tries += 1
        r.setdefault("cred_open_after", []).append(settle((52 * 4 + 32, -28 * 4)))
        e = eye()
        if e:
            t.write(W_FRAC + e["i"], 8, 0)              # (combat.c W_FRAC, soma.c's: the remainder by slot: none)
        falls += [f["took"] for f in strike(t, pinned, ["UP+B"] * 2 + ["none"] * 40, eye)]
    s1 = srule(t)
    r["cred"] = {"falls": falls, "tries": tries, "expect": worth, "taken": s1["redTaken"] - s0["redTaken"]}
    want(falls == [worth] and r["cred"]["taken"] == 1,
         "cred: his spear did not take Samus's missile's %d from the Core-X's eye once: %r", worth, r["cred"])
    t.shot(os.path.join(out, "core.png"))


def kick(t, want, r):
    """m12 13.3: Kicker Skeleton and Malphas worn (his abilities, which the mirror copies), he standing at the arena's
    left end with his invincibility held at 0: the mirror jumps toward him, double-jumps and dive-kicks him (its state
    MS_KICK, animation 38, 4 px a frame across; 4.875 down, so 5.102 after its first frame's fall and 5.266 after the
    second, Aria's measured fall, m8-soma-souls.md 10); the kick hurts him
    through Fusion's path with Aria's figure for attack kind 2, STR x kinds[2] / 16 (its yellow soul's STR in: the
    start's none), 2 x figure - DEF; the frame after, the rebound (-3.273 px a frame) and its double jump back."""
    m = mir(t)
    want(m["abil"] & (ABIL_DOUBLE | ABIL_KICK) == ABIL_DOUBLE | ABIL_KICK and m["yellow"] == 0,
         "kick: the mirror's abilities %#x lack the double jump and the kick, or it wears a yellow soul: %r",
         m["abil"], {k: m[k] for k in ("abil", "yellow")})
    k2 = t.read(addr("aria", A_ATTACK_KINDS) + 2 * 2, 16)
    fig = m["str"] * k2 // 16
    rows = []

    tr = []

    def each(t, a, b):
        if os.environ.get("SAX_DEBUG") and b["frames"] % 10 == 0 and len(tr) < 240:
            tr.append((b["frames"], b["state"], b["x"], b["y"], b["vy"], b["grounded"], b["kickPlan"], b["dkMay"],
                       b["kicks"], b["anim"], t.read(B.F_X, 16), t.read(B.F_Y, 16)))
            r["ktrace"] = tr
        if b["state"] == MS_KICK and len(rows) < 40:
            rows.append((b["vx"], b["vy"], b["anim"], a["state"]))
    t.write(SOMA_HP, 16, 9999)
    # (the mirror kick-jumps from 64 to 140 px away, one decision in eight there: whenever it stands within 48 px of
    # him he is put 100 px from it again, on the arena's middle side, so that it has the chance again)
    k0, res, moved = mir(t)["kickHits"], None, 0
    for i in range(3000):
        a = mir(t)
        hx = t.read(B.F_X, 16)
        if a["grounded"] and a["state"] == 0 and abs(a["x"] - hx) < 48 * 4:
            t.write(B.F_X, 16, a["x"] + 100 * 4 if a["x"] < MIDDLE else a["x"] - 100 * 4)
            t.write(B.F_Y, 16, FLOOR[1])
            moved += 1
        t.write(HERO_INV, 8, 0)
        hp0, l0 = t.read(SOMA_HP, 16), life(t)
        fc = t.read(F_FRAME8, 8)
        t.keys("none")
        t.run(1)
        b = mir(t)
        if t.read(F_FRAME8, 8) != fc:
            each(t, a, b)
        if b["kickHits"] > k0:
            res = {"after": i, "hp0": hp0, "hp1": t.read(SOMA_HP, 16), "life0": l0, "life1": life(t),
                   "mir": {k: b[k] for k in ("kicks", "kickHits", "state", "dkBounce")}}
            break
    r["kick_moved"] = moved
    hit_ok(want, r, "kick", res, fig, m["def"])
    after = []
    for i in range(3):
        t.run(1)
        b = mir(t)
        after.append((b["state"], b["vy"], b["dkBounce"]))
    first = [x for x in rows if x[3] != MS_KICK][:1]
    r["kick_seen"] = {"k2": k2, "fig": fig, "first": first, "rows": rows[:12], "after": after,
                      "kicks": mir(t)["kicks"]}
    want(first and abs(first[0][0]) == DK_VX and first[0][1] == DK_VY + 232 and first[0][2] == AN_KICK_FAST
         and len(rows) >= 2 and rows[1][1] == first[0][1] + 168
         and any(st == 1 and vy == DK_BOUNCE_VY for st, vy, _ in after),
         "kick: not souls.c's kick (4 px across, 4.875 down, animation 38) and its rebound (%d): %r", DK_BOUNCE_VY,
         r["kick_seen"])


# ---- Round 6, the lead's answers (m12-sax-soma.md 14): the mirror's Catoblepas, Alura Une and Persephone ----
CATOBLEPAS, ALURA_UNE, PERSEPHONE = 9, 17, 16           # Aria's blue soul bytes (combat.c SOUL_*)
STN = 0x03006C58                        # mirror.c struct Stone: +0 on, +1 the count, +2 starts, +3 frees, +4 presses, +5 hits
MB = 0x03006CD8                         # mirror.c struct MBlue
ANIM = 0x03006070                       # soma_gfx.c struct Anim +0: the animation he is drawn in
SOUL_POSE = 0x03006EE0                  # lane O2's pose hook: Aria animation + 1
STONE_COUNT, AN_STONE = 15, (73, 74)    # Aria's (read: 0x080E1338 [2]; measured: tools/spikes/sax-soma/aria_stone.py)
BS_TILES, BS_ROW = range(0x340, 0x3B0), 13
BLUE_BASE = 10                          # Catoblepas's and Persephone's touch: 10 + 10 / 8 x INT / 2 (combat.c blue_worth)
AU_HEAL, PE_HEAL, AU_EVERY = 10, 5, 17  # Aria's HP: Alura Une every 17 frames, Persephone a hit
MUT.update({"nostone": "SOMA_MUT_MIRROR_NO_STONE", "noheal": "SOMA_MUT_MIRROR_NO_HEAL"})


def stn(t):
    d = bytes(t.mem(STN, 8))
    return {"on": d[0], "n": d[1], "starts": d[2], "frees": d[3], "presses": d[4], "hits": d[5]}


def mb(t):
    d = bytes(t.mem(MB, 0x20))
    u16 = lambda o: d[o] | d[o + 1] << 8
    return {"brOn": d[0], "sheet": d[6], "peState": d[7], "peFrame": d[0xA], "healFrac": d[0xE], "auOn": d[0xF],
            "peHits": u16(0x10), "heals": u16(0x12), "healed": u16(0x14), "clHits": u16(0x16), "maxHp": u16(0x18),
            "brStarts": d[0x1A], "peStarts": d[0x1B], "auStarts": d[0x1C]}


def sax_hp(t):
    s = sax(t)
    return s["hp"] if s else None


def stone(t, want, r):
    """m12 14.1: Catoblepas worn: he is held 48 px before the mirror (once it stands); it breathes; a cloud hurts him by
    Aria's blue touch
    (2 x figure - DEF) and petrifies him (struct Stone: on, the count 15); its clouds drawn from OBJ 0x340 on with row 13.
    held: RIGHT held 30 frames (his invincibility held): he does not move, the count falls by one (one new press), he is
    drawn in Aria's 73 or 74 by the count's bit 1; double: a hit on him meanwhile costs twice; wiggle: 14 more new
    presses of A free him (on 0 the frame after the last), and then RIGHT moves him."""
    m = mir(t)
    fig = BLUE_BASE + (BLUE_BASE >> 3) * (m["intl"] >> 1)
    t.write(SOMA_HP, 16, 9999)
    drawn, res, l0 = 0, None, None
    for i in range(1800):
        q = mir(t)
        if q["grounded"]:               # (he is held 48 px before it, on the arena's middle side: in its clouds' reach)
            t.write(B.F_X, 16, q["x"] + 48 * 4 if q["x"] < MIDDLE else q["x"] - 48 * 4)
            t.write(B.F_Y, 16, FLOOR[1])
        t.write(HERO_INV, 8, 0)
        t.write(B.SOMA_MP, 16, 80)
        l0 = life(t)
        t.keys("none")
        t.run(1)
        if mb(t)["brOn"]:
            drawn = max(drawn, len([e for e in oam(t) if e["tile"] in BS_TILES and e["pal"] == BS_ROW]))
        if stn(t)["on"]:
            res = {"after": i, "life0": l0, "life1": life(t), "stone": stn(t), "mb": mb(t)}
            break
    r["stone"] = dict(res or {}, fig=fig, drawn=drawn, def_=m["def"])
    want(res is not None and res["stone"]["n"] == STONE_COUNT and res["mb"]["clHits"] >= 1 and drawn >= 1,
         "stone: no cloud of the mirror's petrified him (count 15) with its clouds drawn from OBJ 0x340 row 13: %r",
         r["stone"])
    if res is None:
        return
    fig = mimic_fig(fig)                # (lane SX, batch 14: the mirror's hits a little less than his figure)
    want(res["life1"]["raw"] == fig and res["life1"]["cost"] == max(1, 2 * fig - m["def"]),
         "stone: the cloud's hit was not Aria's blue touch %d (cost 2 x %d - DEF): %r", fig, fig, res)
    # held
    x0, rows = t.read(B.F_X, 16), []
    for i in range(30):
        t.write(HERO_INV, 8, 30)
        t.keys("RIGHT")
        t.run(1)
        s = stn(t)
        rows.append((t.read(B.F_X, 16), s["n"], t.read(ANIM, 8), t.read(SOUL_POSE, 8)))
    t.keys("none")
    t.run(1)
    ok_anim = all(a == (AN_STONE[0] if n & 2 else AN_STONE[1]) for _, n, a, _ in rows[2:])
    r["held"] = {"x0": x0, "rows": rows[:4] + rows[-2:], "n": stn(t)["n"]}
    want(all(x == x0 for x, _, _, _ in rows) and stn(t)["n"] == STONE_COUNT - 1 and ok_anim and stn(t)["on"],
         "held: petrified, RIGHT held moved him, or did not count once, or not Aria's 73/74: %r", r["held"])
    # double: the next hit while petrified (his invincibility let go)
    h0, l0, got = stn(t)["hits"], life(t), None
    for i in range(1500):
        t.write(HERO_INV, 8, 0)
        t.keys("none")
        t.run(1)
        if stn(t)["hits"] > h0:
            got = life(t)
            break
        if not stn(t)["on"]:
            break
    r["double"] = {"life": got, "def": m["def"]}
    want(got is not None and got["cost"] == 2 * max(1, 2 * got["raw"] - m["def"]),
         "double: a hit while petrified did not cost twice: %r", r["double"])
    for i in range(60):                 # (his hurt passes; he is still petrified)
        t.write(HERO_INV, 8, 30)
        t.run(1)
    # wiggle
    n0, freed = stn(t)["n"], None
    for i in range(n0):
        t.write(HERO_INV, 8, 30)
        t.keys("A")
        t.run(1)
        t.keys("none")
        t.run(1)
        if not stn(t)["on"]:
            freed = i + 1
            break
    x1 = t.read(B.F_X, 16)
    for i in range(20):
        t.write(HERO_INV, 8, 30)
        t.keys("RIGHT")
        t.run(1)
    t.keys("none")
    r["wiggle"] = {"n0": n0, "freed_after_presses": freed, "moved": t.read(B.F_X, 16) - x1, "stone": stn(t)}
    want(freed == n0 and t.read(B.F_X, 16) != x1 and t.read(SOUL_POSE, 8) == 0,
         "wiggle: %d new presses did not free him, or he could not move after: %r", n0, r["wiggle"])


def alura(t, want, r):
    """m12 14.2: the mirror's blue soul poked to Alura Une (test shortcut), the SA-X's health set to 300 (its most 350),
    he held 120 px from it: it holds Alura Une and the SA-X's health rises by Aria's 10 HP on the bosses' scale (/ 2: 5)
    every 17 frames, its MP 1 a frame."""
    t.write(GUARD + 1, 8, ALURA_UNE)                # (his blue soul too: since round 6's third batch the mirror's set follows
    t.write(MIR + 6, 8, ALURA_UNE)                  # his, m12 16.2)
    t.write(MIR + 0x40, 16, mir(t)["mpMax"])
    s = sax(t)
    t.write(B.SPRITES + 0x38 * s["i"] + 0x14, 16, 300)
    k = B.numbers_k("BOSS_DMG_OUT_K")
    steps, last, f0 = [], 300, None
    for i in range(900):
        m = mir(t)
        t.write(B.F_X, 16, m["x"] + 120 * 4 if m["x"] < MIDDLE else m["x"] - 120 * 4)
        t.write(B.F_Y, 16, FLOOR[1])
        t.write(HERO_INV, 8, 30)
        t.write(SOMA_HP, 16, 9999)
        t.keys("none")
        t.run(1)
        hp = sax_hp(t)
        if hp is not None and hp > last:
            steps.append((i, hp - last))
        last = hp if hp is not None else last
        if len(steps) >= 3:
            break
    gaps = [b[0] - a[0] for a, b in zip(steps, steps[1:])]
    r["alura"] = {"steps": steps, "gaps": gaps, "mb": mb(t), "k": k}
    want(len(steps) >= 3 and all(d == AU_HEAL // k for _, d in steps) and all(g == AU_EVERY for g in gaps),
         "alura: Alura Une did not give the SA-X %d (Aria's %d / %d) every %d frames: %r", AU_HEAL // k, AU_HEAL, k,
         AU_EVERY, r["alura"])


def persephone(t, want, r):
    """m12 14.2: the mirror's blue soul poked to Persephone, its MP filled, he held 24 px before it on the floor with his
    invincibility at 0: it calls the maid (drawn from OBJ 0x340 on, row 13), whose box hurts him by Aria's guardian touch
    (2 x figure - DEF) and gives the SA-X Aria's 5 HP on the bosses' scale (the remainder kept)."""
    t.write(GUARD + 1, 8, PERSEPHONE)                # (his blue soul too: since round 6's third batch the mirror's set follows
    t.write(MIR + 6, 8, PERSEPHONE)                  # his, m12 16.2)
    t.write(MIR + 0x40, 16, mir(t)["mpMax"])
    s = sax(t)
    t.write(B.SPRITES + 0x38 * s["i"] + 0x14, 16, 300)
    m = mir(t)
    fig = BLUE_BASE + (BLUE_BASE >> 3) * (m["intl"] >> 1)
    k = B.numbers_k("BOSS_DMG_OUT_K")
    drawn, res = 0, None
    for i in range(1500):
        m = mir(t)
        t.write(B.F_X, 16, m["x"] + (24 * 4 if m["x"] < MIDDLE else -24 * 4))
        t.write(B.F_Y, 16, FLOOR[1])
        t.write(HERO_INV, 8, 0)
        t.write(SOMA_HP, 16, 9999)
        b0, hp0, l0 = mb(t), sax_hp(t), life(t)
        t.keys("none")
        t.run(1)
        b1 = mb(t)
        if b1["peState"]:
            drawn = max(drawn, len([e for e in oam(t) if e["tile"] in BS_TILES and e["pal"] == BS_ROW]))
        if b1["peHits"] > b0["peHits"]:
            res = {"after": i, "hp": [hp0, sax_hp(t)], "frac0": b0["healFrac"], "life1": life(t), "mb": b1}
            break
    r["persephone"] = dict(res or {}, fig=fig, drawn=drawn, k=k)
    want(res is not None and drawn >= 1, "persephone: no hit of the mirror's maid drawn from OBJ 0x340 row 13: %r",
         r["persephone"])
    if res is None:
        return
    fig = mimic_fig(fig)                # (lane SX, batch 14: the mirror's hits a little less than his figure)
    want(res["life1"]["raw"] == fig and res["life1"]["cost"] == max(1, 2 * fig - m["def"])
         and res["hp"][1] - res["hp"][0] == (res["frac0"] + PE_HEAL) // k,
         "persephone: not Aria's guardian touch %d on him, or not Aria's %d HP (/ %d) to the SA-X: %r", fig, PE_HEAL,
         k, r["persephone"])


def run(check, souls=False, kind=None):
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SAX_MUTATE", "")
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    defines = {MUT[mut]: 1} if mut in MUT else None
    # (each check its own image folder: build_variant rebuilds in place, and the suite runs these checks at once)
    img, _ = C.build_variant(check + ("-mut-" + mut if defines else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"], defines=defines, **opts)
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        red, blue = {"slime": (SLIME, BUER), "mandragora": (MANDRAGORA, FLYING_ARMOR), "monster": (None, BUER),
                     "blues": (None, CATOBLEPAS)}.get(
            kind, (SKELETON, PANTHER) if souls else (None, None))
        weapon = DURANDAL if kind == "monster" else BROADSWORD
        to_fight(t, p, P, want, res, red=red, blue=blue, weapon=weapon, poke=kind != "gomode",
                 abil=ABIL_DOUBLE | ABIL_KICK if kind == "kick" else 0,
                 floor=FLOOR_FAR if souls or kind in ("slime", "kick") else FLOOR)
        if not problems and appear(t, want, res, weapon=weapon):
            a, d, s_, i_ = bal(t)
            if kind == "gomode":
                # m12 15: no infant Metroid held (and none poked), yet the SA-X boss waited in the Operations Deck, woke
                # at his walk on the ledge and the mirror came (appear): the playtest image's go mode
                want(res["gomode"]["infants"] == 0, "gomode: an infant Metroid was held: %r", res["gomode"])
            elif kind == "kick":
                kick(t, want, res)
            elif kind == "blues":
                stone(t, want, res)
                alura(t, want, res)
                persephone(t, want, res)
            elif kind == "monster":
                # m12 13: the mirror's defeat at once (its health 0: Fusion's kneel and monster follow), his record
                # given the charged swing (lane C's B1 item, as its pickup gives it)
                t.write(REC_CHG, 8, t.read(REC_CHG, 8) | 1)
                s = sax(t)
                if s:
                    t.write(B.SPRITES + 0x38 * s["i"] + 0x14, 16, 0)
                if monster(t, want, res):
                    monster_steps(t, want, res, out)
                    core_steps(t, want, res, out)
            elif kind:
                m = mir(t)
                want(m["red"] == red and m["blue"] == blue, "appear: the mirror's souls are not %d, %d: %r", red,
                     blue, {k: m[k] for k in ("red", "blue")})
                if kind == "slime":
                    buer(t, want, res)
                    slime(t, want, res)
                    axe(t, want, res)
                else:
                    armor(t, want, res)
                    mandragora(t, want, res)
            elif souls:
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
                sounds(t, want, res)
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
        res["mx"] = list(t.mem(MX, 0x20))             # (round 6's third batch: struct Mx at the end)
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


def soma_sax_slime(check="soma-sax-slime"):
    return run(check, kind="slime")


def soma_sax_mandragora(check="soma-sax-mandragora"):
    return run(check, kind="mandragora")


def soma_sax_gomode(check="soma-sax-gomode"):
    """m12 15: soma-sax's start with no infant Metroid poked: in the playtest images (the samus-mode patch group) MARS's
    required count reads 0, so the Operations Deck holds the waiting SA-X boss, his walk on the ledge wakes it, and the
    mirror takes it. Mutation AOF_TEST_MUTATE=mars-req-metroids (the five pointers put back): no SA-X boss."""
    return run(check, kind="gomode")


def soma_sax_blues(check="soma-sax-blues"):
    return run(check, kind="blues")


def soma_sax_kick(check="soma-sax-kick"):
    return run(check, kind="kick")


def soma_sax_monster(check="soma-sax-monster"):
    return run(check, kind="monster")


CHECKS = {"soma-sax": soma_sax, "soma-sax-souls": soma_sax_souls, "soma-sax-slime": soma_sax_slime,
          "soma-sax-mandragora": soma_sax_mandragora, "soma-sax-monster": soma_sax_monster,
          "soma-sax-kick": soma_sax_kick, "soma-sax-blues": soma_sax_blues, "soma-sax-gomode": soma_sax_gomode}
