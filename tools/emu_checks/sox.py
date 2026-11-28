"""The SO-X ending (lane SX, round R2; docs/design/m14-sox.md; src/soma/sox.c and mirror.c soma_sox_omega; the lead,
2026-11-21: "When Soma comes near it, have it stun him and steal all his souls and leave, using the same animation that
Chaos Phase 1 uses ... Disallow all soul use from then until Soma reaches the Omega fight. Instead of the SA-X, have the
SO-X run in, attack the Omega with Lightning Doll, and then get swiped. When he gets swiped, make him explode into all
the souls which fly out of him and back into Soma, which gives him his souls back and makes the Omega vulnerable").

sox-steal (MARS, about 25 s)   soma-sax-monster's start (make samus-mode's options; New as SOMA with Durandal, go mode,
  the Operations Deck, the mirror; its health 0, Fusion's monster, ended by his charged swing; the Ice Beam Core-X).
  His record and his live state are given a red (the Skeleton, 3), blue (Black Panther, 3) and yellow (Skula, 2) soul,
  and a canary is written over EWRAM 0x02019FC0-0x02019FFF (past struct Sox). Then:
  throw0   (the yardstick) UP+B throws his red soul: one of his six slots (combat.c Cmb +0x28) is out.
  rest     The core's eye's health 0 (its own death path); he is kept at the arena's left end; within 600 frames the
           core rests (pose 0x37) at Fusion's own place, the room's Core-X target's (1056, 896), within 8 sub-pixels
           (the lead's answer 4: not moved; sox-reach shows the way up to it). His record owns Malphas from the start
           (to_core): with neither Malphas nor Hippogryph it would rest low (the lead's answer 11; sox-rest).
  stun     He is put on the middle left platform (880, 1151: sox-reach's last hop) and jumps RIGHT toward it: the
           core's pose becomes the steal's (0x39) when Fusion's own near test is met (3 blocks both ways); from then
           until it flees his place does not change though RIGHT is held, and struct Mx +1 (his update skipped) is set
           on every frame but the first.
  souls    13 souls made (struct Sox +5), 13 arrived (+6) and none by the timeout (+0x20); 13 bursts and 13 songs (Aria's
           0xBC, struct Mir's song record); each soul's speed and turn step on each of its frames are Aria's rule
           (sub_08044BB4, measured by lane P on the canister's soul: 3 px a frame plus 0x1800 a frame to 8 px, the turn
           0x2A a frame to 0x4000); OAM entries with OBJ tiles 0x380-0x3FF and rows 14 or 15 seen; on no frame of the
           steal (nor of the core's rest before it) does an entry name those tiles with another row, or those rows with
           other tiles (nothing else holds them then: the grant's condition, m14-sox.md 6).
  voice    (lane M, batches 16 and 17, m14-sox.md 15.2, 15.8, 16; the lead: "Replace that with like a grunt or some
           negative sound", "can you make it so the full groan plays at the end of the soul steal?", then "I liked the
           stuttering grunt during the soul steal, just leave the full grunt at the end") while the souls arrive, 13
           starts on the mirror's path (struct Mir +0xEC, +0xF0), every one his hurt voice, Aria's song 411 (the voice
           Aria plays a frame after an enemy's hit on him, measured in vanilla Aria, m4-sound.md 4), none 0xBC; on the
           frame the steal ends (after the 13th arrival) one more start, 411; from then group 5 plays the mirror's
           header copy holding 411's track on every frame until it stops by itself, at least 12 frames (the whole 411
           runs 14, 15.8; an arrival's is cut about 8 frames on), with no other start in between.
  flee     Then pose 0x38 (Fusion's flee); the core gone within 300 frames, MARS's story flag 8 (SaxDefeated) set.
  lock     His record's status byte +8 (EWRAM 0x0203E9A8) has bit 1; his live red, blue and yellow souls (combat.c Cmb +5,
           struct Guard +1, struct Water +0) are 0 while his record keeps 3, 3, 2; UP+B for 40 frames throws nothing.
  canary   0x02019FC0-0x02019FFF unchanged.
Mutations (SOX_MUTATE): steal (SOX_MUT_NO_STEAL: Fusion's flee at once) fails stun and souls; lock (SOX_MUT_NO_LOCK:
no bit, no lock) fails lock; stealsong (SOX_MUT_STEAL_SONG_OLD: the soul-gained 0xBC, as before batch 16),
noarrival (SOX_MUT_STEAL_NO_ARRIVAL_VOICE: silent arrivals, as c0cd183) and noend (SOX_MUT_STEAL_NO_END_GROAN: no groan
at the end, as 7042e3f) fail voice.

sox-reach (MARS, about 25 s)   The lead's answer 4 (2026-11-22): "Soma should be able to reach it just fine via the
  platforms in the middle of the room". The same start; the core rests at Fusion's own place, the room's Core-X target
  (1056, 896) (rest). Then the way up, hop by hop, each from a standing start where the hop before ends (room 13's map,
  tools/spikes/sox/room13.py: floor top 1856; the low left platform, blocks 6-11, top 1600; the wall step, block 7,
  top 1472; the middle platforms, blocks 11-14 and 19-22, top 1152): with no movement soul his jump from the floor
  under the core does not meet Fusion's near test, and does not reach the low platform; with Malphas's double jump it
  does; the wall step by a plain jump; the middle platform not by a plain jump, by the double jump; and from the middle
  platform a plain jump meets the near test (the steal begins). So he needs Malphas (or a higher rise) to leave the
  floor, and nothing more. Mutation SOX_MUTATE=moved (SOX_MUT_REST_MOVED: the first build's resting place above the
  floor's middle) fails rest and floor_jump (his jump from the floor then meets it).

sox-lock-castle (about 15 s)   The demo image, New as SOMA (the castle's start). His MP read; then the Aria unit's
  struct Dg +0xF (EWRAM 0x0203F2FF: his record's status byte +8 as this boot read it) given bit 1, as a crossing after
  the steal carries it: within 2 frames his MP (0x0201327C) is 0 and stays 0 for 120 frames (Aria's MP regeneration
  runs); bit 1 taken away again: his MP rises. Mutation SOX_MUTATE=castle (ARIA_MUT_SOX_NO_LOCK) fails.

sox-omega (MARS, about 30 s)   soma-boss-omega's start (New as SOMA with the Broadsword, the station, event 0x68, MARS's
  music sub-event 0x9B, Main Deck room 4 walked into room 63, the husk woken, his swings until the Omega's swipe holds
  him), his souls taken as the steal leaves them (his record's bit 1 set, his record wearing 3, 3, 2, his live souls 0).
  Then every frame until the SO-X and its souls are gone:
  drawn    while it is the SO-X (struct Mh +0xE 2): eight or more OAM entries in OBJ 0x200-0x23F with row 8 on 90 % of
           its frames, row 8's colours red (each colour's red the largest of its three), gSaXData.screenFlag 0 (the
           SA-X's own picture off); frame time recorded (Fusion's 8-bit counter's missed steps).
  doll     no SSPRITE_SA_X_ICE_BEAM (secondary 0) ever exists; it throws at least two dolls (struct Mir +0x54), a slot of
           struct Mir +0x100 holds reds.c's K_DOLL on more than 10 frames, with entries from OBJ 0x240, row 9, drawn.
  swipe    the Omega swipes it (its pose 0x47 or 0x48: the Omega sets 0x47, mf OmegaMetroidSwipingSaX).
  turn     (lane M, batch 16, m14-sox.md 15.8; the lead: "Can you make it so Soma can change the direction he's facing
           from crouched right to crouched left - during the SO-X cutscene when he's immobilized") 20 and 70 frames
           after the SO-X's coming, while the Omega's hold keeps him (Fusion's pose lock 0x80), the direction he does
           not face is held 4 frames: he faces it (gSamusData.direction), both ways; his x and y unchanged, still
           kneeling (pose 0x3F) and held; his body's two OAM entries (tiles 0 and 8, row 0) mirrored to match. The scene's steps
           (drawn, doll, swipe, return, vulnerable, souls, doll) then pass as before.
  tiles    on no frame from its coming to its souls' end does an entry name OBJ 0x200-0x27F with another row than 8 or 9,
           or rows 8, 9 with other tiles (nothing else holds them then: the grant's condition).
  return   struct Sox: mode 2, 13 souls made and arrived (none by the timeout), entries drawn from OBJ 0x200-0x27F;
           (batch 16) each arrival here still starts the soul-gained song 0xBC: 13 songs, all 0xBC.
  doll     (lane M, batch 16, m14-sox.md 15.3; the lead: "Have the SO-X Core-X give the player Lightning Doll if they
           don't have it already") his record owns no Lightning Doll before the SO-X comes (red soul byte 45: both
           groups' nibbles, player block +0xC0 and +0xDC, made 0); after the return the first group's nibble is 1, the
           second 0, struct Sox +0x2B counts one given.
  vulnerable  the event 0x6B, the pose lock cleared, the Omega's immune-to-projectiles bit gone within 300 frames, and
           no Fusion X (0x4D) left.
  souls    his record's bit clear, his live souls 3, 3, 2 again, and UP+B throws.
Mutations: omega (SOX_MUT_OMEGA_OLD: Fusion's SA-X and its X for him) fails drawn, doll and return; return
(SOX_MUT_NO_RETURN: the souls fly but the bit stays) fails souls; heal (SOX_MUT_NO_HEAL: no heal of Fusion's energy
as the X gives it) fails vulnerable; nodoll (SOX_MUT_NO_DOLL) fails the Lightning Doll step; noturn
(SOMA_MUT_OMEGA_NO_TURN: his facing held, as before) fails turn.

sox-omega-samus (MARS, about 30 s)   The same Omega with New as SAMUS (her energy held at 1 to 999 as the yardstick of
  soma-boss-omega): Fusion's own SA-X (0xC9) through the AI table entry, its picture (gSaXData.screenFlag 2), its Ice
  Beam (secondary 0), and then Fusion's X (0x4D) with the event 0x6A; struct Mh +0xE never set. Frame time recorded.

sox-rest (MARS, about 50 s; the lead's answer 11, 2026-11-22, m14-sox.md 12.1)   The core's resting place by what his
  record owns of Malphas and Hippogryph as the fight begins (sox-steal and sox-reach own Malphas: Fusion's own place).
  A owning neither: it rests low (1100, 1679) and walking under it on the floor meets Fusion's near test (the steal
  begins); B owning Hippogryph alone: Fusion's own place, and his jump from the floor does not meet it. Mutations
  neverlow (SOX_MUT_REST_NEVER_LOW) fails A, moved (SOX_MUT_REST_MOVED) fails B.

sox-monster-head (MARS, about 30 s; the lead's note, m14-sox.md 12.2)   The monster (its sheet 0x4000 bytes from graphics
  slot 0, outside the room's set) hit twice by his charged swing: no tile it draws from and not its row 8 changed, no
  element effect drawn over it; pictures before-zoom.png and after-zoom.png. Mutation sheets
  (SOMA_MUT_SHEET_SLOTS_OLD: the set alone counted, the effects in slot 7) fails it.

sox-omega-souls (MARS, about 40 s; the lead's note, m14-sox.md 12.3)   The Omega vulnerable after the SO-X: his swing,
  the Skeleton's bone, Lightning Doll and Buer's wheels each take health from it. Mutation omegasouls
  (SOMA_MUT_OMEGA_SOULS_OLD: the Omega's own weakness, the beam's, alone) fails it on the red souls (the swing and Buer
  hurt it before too). (Lane M, batch 16) his record owns two Lightning Dolls before the SO-X comes: after the return
  still two, none given (struct Sox +0x2B 0). Mutation dollalways (SOX_MUT_DOLL_ALWAYS: given whatever he owns) fails
  it.

Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from . import soma_boss as B
from . import soma_sax as S

import sram_trace as T  # noqa: E402

SOX = 0x02019E00                        # sox.c struct Sox
CANARY, CANARY_N = 0x02019FC0, 0x40
MX_SKIP = 0x03006FC1                    # mirror.c struct Mx +1
REC = 0x0203E800                        # hero.c: his record buffer
R_RED, R_BLUE, R_YELLOW = REC + 0x10 + 0x0D, REC + 0x10 + 0x0E, REC + 0x10 + 0x0F
R_STATUS8 = REC + 0x1A8
LIVE_RED, LIVE_BLUE, LIVE_YELLOW = 0x03006205, 0x030061C5, 0x03006390
STORY = 0x030006AC + 0x0C               # MARS MiscProgress_StoryFlags (bit 8 SaxDefeated)
REST = (1056, 896)                      # the room's Core-X target (PSPRITE_CORE_X_TARGET 0x0E): Fusion's own place
STEAL_POSE, WAIT_POSE, FLEE_POSE = 0x39, 0x37, 0x38
SKELETON, PANTHER, SKULA = 3, 3, 2
MUT = {"steal": "SOX_MUT_NO_STEAL", "lock": "SOX_MUT_NO_LOCK",
       "castle": "ARIA_MUT_SOX_NO_LOCK", "omega": "SOX_MUT_OMEGA_OLD", "return": "SOX_MUT_NO_RETURN",
       "heal": "SOX_MUT_NO_HEAL",
       # lane M, batch 16 (m14-sox.md 15)
       "stealsong": "SOX_MUT_STEAL_SONG_OLD", "nodoll": "SOX_MUT_NO_DOLL", "dollalways": "SOX_MUT_DOLL_ALWAYS",
       "noarrival": "SOX_MUT_STEAL_NO_ARRIVAL_VOICE", "noend": "SOX_MUT_STEAL_NO_END_GROAN",
       "noturn": "SOMA_MUT_OMEGA_NO_TURN"}
# lane M, batch 16: the songs the mirror's sound path started (mirror.c struct Mir +0xEC sounds, +0xF0 the last four)
SONG_STEAL, SONG_ARRIVE = 411, 0xBC     # his hurt voice (m4-sound.md 4), the soul-gained song (m14-sox.md 2)
R_DOLL = (REC + 0x10 + 0xC0 + 22, REC + 0x10 + 0xDC + 22)   # Lightning Doll (red byte 45): nibble 44, low, both groups
SOX_DOLLS = 0x02019E00 + 0x2B           # struct Sox +0x2B: Lightning Dolls the return gave


def song_starts(t, prev):
    """The mirror's song count and the ids started since `prev` (up to the four it keeps)."""
    m = bytes(t.mem(0x02019C00 + 0xEC, 12))
    n = m[0] | m[1] << 8
    ids = [m[4 + 2 * k] | m[5 + 2 * k] << 8 for k in range(4)]
    return n, [ids[j & 3] for j in range(max(prev + 1, n - 3), n + 1)]


def song_tracks(t, sid):
    """Aria's song `sid` in the image: its track pointers, and whether group 5 now plays the mirror's copy of them."""
    hdr = t.read(S.addr("aria", S.A_SONGS) + 8 * sid, 32)
    n = t.read(hdr, 8)
    tracks = bytes(t.mem(hdr + 8, 4 * n))
    g = S.group5(t)
    return {"tracks": n, "playing": g["playing"], "copy": g["header"] == S.SND_COPY,
            "same": bytes(t.mem(S.SND_COPY + 8, 4 * n)) == tracks}


def dolls(t):
    return [t.read(R_DOLL[0], 8) & 0xF, t.read(R_DOLL[1], 8) & 0xF, t.read(SOX_DOLLS, 8)]


def set_dolls(t, n):
    for a, v in zip(R_DOLL, (n, 0)):
        t.write(a, 8, (t.read(a, 8) & 0xF0) | v)
OAM_HW = 0x07000000
F_FRAME8 = 0x03000BE5                   # gFrameCounter8Bit


def sox(t):
    d = bytes(t.mem(SOX, 0x50))
    return {"magic": struct.unpack_from("<I", d, 0)[0], "mode": d[4], "made": d[5], "arrived": d[6],
            "cells": d[7], "t": struct.unpack_from("<H", d, 8)[0], "sparks": struct.unpack_from("<H", d, 0x1C)[0],
            "bursts": struct.unpack_from("<H", d, 0x1E)[0], "timeouts": struct.unpack_from("<H", d, 0x20)[0],
            "songs": struct.unpack_from("<H", d, 0x22)[0], "steals": struct.unpack_from("<H", d, 0x24)[0],
            "returns": struct.unpack_from("<H", d, 0x26)[0], "oamMax": d[0x28], "odd": d[0x29], "held": d[0x2A],
            "locks": struct.unpack_from("<H", d, 0x2C)[0],
            "unlocks": struct.unpack_from("<H", d, 0x2E)[0]}


def souls(t):
    d = bytes(t.mem(SOX + 0x50, 8 * 24))
    out = []
    for i in range(8):
        x, y, spd, ang, turn, age, on, var = struct.unpack_from("<iiHHHHBB", d, 24 * i)
        if on:
            out.append({"i": i, "spd": spd << 4, "turn": turn, "age": age, "var": var})
    return out


def oam_entries(t):
    raw = bytes(t.mem(OAM_HW, 1024))
    out = []
    for k in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", raw, 8 * k)
        if (a0 & 0x300) == 0x200:
            continue
        out.append((a2 & 0x3FF, a2 >> 12))
    return out


def owned_wrongly(ents, tiles, rows):
    """Entries that name the act's tiles with another row, or its rows with other tiles."""
    return [e for e in ents if (tiles[0] <= e[0] < tiles[1]) != (e[1] in rows)]


def his_slots(t):
    return [b for b in bytes(t.mem(S.CMB + 0x28, 6 * 0x18))[::0x18]]


def throw_test(t, frames=40):
    """UP+B pressed (2 frames of every 20): his slots that came out."""
    seen = 0
    for i in range(frames):
        t.keys("UP+B" if i % 20 < 2 else "none")
        t.run(1)
        seen = max(seen, sum(1 for b in his_slots(t) if b))
    t.keys("none")
    return seen


def image(check, mut):
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    defines = {MUT[mut]: 1} if mut in MUT else None
    img, _ = C.build_variant(check + ("-mut-" + mut if defines else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"], defines=defines, **opts)
    return img


def finish(check, out, res, problems):
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


R_ABIL_OWN = REC + 0x10 + 0x136         # his record's player block: the ability souls owned, a nibble each
MALPHAS, HIPPOGRYPH = 2, 4              # Aria's ability souls (the lead's answer 11: the core's rest asks these two)


def own_abilities(t, owns):
    """His record owns Malphas and Hippogryph as `owns` says (one each), nothing of the two otherwise."""
    for i in (MALPHAS, HIPPOGRYPH):
        a, sh = R_ABIL_OWN + i // 2, 4 * (i & 1)
        t.write(a, 8, (t.read(a, 8) & ~(0xF << sh) & 0xFF) | ((1 << sh) if i in owns else 0))
    return [(t.read(R_ABIL_OWN + i // 2, 8) >> (4 * (i & 1))) & 0xF for i in (MALPHAS, HIPPOGRYPH)]


def to_core(t, p, P, want, res, out, owns=(MALPHAS,)):
    """soma-sax-monster's start to the Ice Beam Core-X, his souls given, the canary written. owns (the lead's answer
    11, m14-sox.md 12.1): the ability souls of the two his record owns as the fight begins; Malphas by default, so that
    the core rests at Fusion's own place (sox-rest checks the other cases)."""
    S.to_fight(t, p, P, want, res, weapon=S.DURANDAL)
    res["owns"] = own_abilities(t, owns)
    if not S.appear(t, want, res, weapon=S.DURANDAL):
        return False
    t.write(S.REC_CHG, 8, t.read(S.REC_CHG, 8) | 1)
    s = S.sax(t)
    t.write(B.SPRITES + 0x38 * s["i"] + 0x14, 16, 0)
    if not S.monster(t, want, res):
        return False
    S.corex(t, want, res, out)
    if not B.find(t, S.ICE_CORE):
        return False
    for a, v in ((R_RED, SKELETON), (R_BLUE, PANTHER), (R_YELLOW, SKULA), (LIVE_RED, SKELETON),
                 (LIVE_BLUE, PANTHER), (LIVE_YELLOW, SKULA)):
        t.write(a, 8, v)
    for i in range(CANARY_N // 4):
        t.write(CANARY + 4 * i, 32, 0xC0DE0000 | i)
    return True


def sox_steal(check="sox-steal"):
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOX_MUTATE", "")
    img = image(check, mut)
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        if not to_core(t, p, P, want, res, out):
            want(False, "start: the Ice Beam Core-X was not reached: %r", B.sprites(t))
            return finish(check, out, res, problems)
        t.write(S.SOMA_HP, 16, 9999)
        res["throw0"] = throw_test(t)
        want(res["throw0"] >= 1, "throw0: UP+B threw nothing before the steal (the test sees no throw): %r", res)
        t.run(60)
        eye = B.find(t, S.ICE_EYE, sec=True)
        want(eye is not None, "rest: no eye to end: %r", B.sprites(t))
        if eye:
            t.write(B.SPRITES + 0x38 * eye["i"] + 0x14, 16, 0)
        rest, wrong_rest = None, []
        for i in range(600):
            c = B.find(t, S.ICE_CORE)
            t.write(B.F_X, 16, S.FLOOR_FAR[0])
            t.write(B.F_Y, 16, S.FLOOR_FAR[1])
            t.run(1)
            if i % 4 == 0:
                wrong_rest += owned_wrongly(oam_entries(t), (0x380, 0x400), (14, 15))
            c = B.find(t, S.ICE_CORE)
            if c and c["pose"] == WAIT_POSE:
                rest = c
                break
        res["rest"] = rest and {k: rest[k] for k in ("x", "y", "pose")}
        want(rest is not None and abs(rest["x"] - REST[0]) <= 8 and abs(rest["y"] - REST[1]) <= 8,
             "rest: the core did not rest at Fusion's own place %r: %r", REST, res["rest"])
        want(not wrong_rest, "rest: before the steal OBJ 0x380-0x3FF or rows 14-15 were named otherwise: %r",
             wrong_rest[:6])
        if rest is None:
            return finish(check, out, res, problems)
        # stun and souls
        start = steal_x = None
        xs, skips, wrong, seen, rule_bad, n_souls = set(), [], [], 0, [], 0
        nsong, steal_songs, voice_play = song_starts(t, 0)[0], [], None
        t.write(B.F_X, 16, 880)                 # the middle left platform (sox-reach's last hop)
        t.write(B.F_Y, 16, 1151)
        t.write(0x03006010, 32, 0)
        t.run(20)
        t.keys("RIGHT")
        for i in range(900):
            if i == 10:
                t.keys("RIGHT+A")
            t.run(1)
            c = B.find(t, S.ICE_CORE)
            pose = c and c["pose"]
            if start is None and pose == STEAL_POSE:
                start = i
                steal_x = t.read(B.F_X, 16)
                t.shot(os.path.join(out, "steal-start.png"))
            if start is not None and pose == STEAL_POSE:
                xs.add(t.read(B.F_X, 16))
                skips.append(t.read(MX_SKIP, 8))
                ents = oam_entries(t)
                wrong += owned_wrongly(ents, (0x380, 0x400), (14, 15))
                seen = max(seen, sum(1 for e in ents if 0x380 <= e[0] < 0x400))
                for s in souls(t):
                    n_souls += 1
                    want_spd = min(0x30000 + 0x1800 * s["age"], 0x80000)
                    want_turn = min(0x2A * s["age"], 0x4000)
                    if s["spd"] != want_spd or s["turn"] != want_turn:
                        rule_bad.append(s)
                if i - start in (24, 48, 72):
                    t.shot(os.path.join(out, "steal-%03d.png" % (i - start)))
                nsong, new = song_starts(t, nsong)
                steal_songs += new
                if new and voice_play is None:
                    voice_play = song_tracks(t, SONG_STEAL)
            if start is not None and pose != STEAL_POSE:
                break
            if start is None and i > 400:
                break
        t.keys("none")
        sx = sox(t)
        skips = skips[1:]                   # (the steal begins in the core's update, after his: from the next frame)
        res["stun"] = {"start": start, "x_at": steal_x, "xs": sorted(xs), "frames": len(skips),
                       "skipped": sum(1 for v in skips if v)}
        res["souls"] = dict(sx, oam_seen=seen, soul_frames=n_souls, rule_bad=rule_bad[:4], wrong=wrong[:6])
        want(start is not None, "stun: the core did not take the steal's pose (0x39) when he came near: %r",
             B.sprites(t))
        want(start is not None and len(xs) == 1 and res["stun"]["skipped"] == len(skips) and len(skips) > 40,
             "stun: he was not held still through the steal: %r", res["stun"])
        want(sx["made"] == 13 and sx["arrived"] == 13 and sx["timeouts"] == 0 and sx["bursts"] == 13
             and sx["songs"] == 13 and sx["odd"] == 0,
             "souls: not 13 souls made and arrived at the core, each with its burst and song: %r", sx)
        want(n_souls > 60 and not rule_bad, "souls: a soul's speed or turn step left Aria's rule: %r", rule_bad[:4])
        want(seen >= 2 and not wrong, "souls: the souls' entries in OBJ 0x380-0x3FF (rows 14, 15) not seen, or those "
             "tiles or rows named otherwise: seen %d, %r", seen, wrong[:6])
        nsong, at_end = song_starts(t, nsong)       # (the frame the steal ended: its pose left 0x39)
        end_play = song_tracks(t, SONG_STEAL)
        plays, other, stopped = 0, [], None
        # flee (and the groan to its end)
        gone = None
        for i in range(300):
            t.run(1)
            nsong, new = song_starts(t, nsong)
            other += new
            if stopped is None:
                st = song_tracks(t, SONG_STEAL)
                if st["playing"] and st["copy"] and st["same"]:
                    plays += 1
                else:
                    stopped = {"after": i, "state": st}
            if not B.find(t, S.ICE_CORE) and stopped is not None:
                gone = i
                break
        res["voice"] = {"during": steal_songs, "at_end": at_end, "arrived_by_then": sx["arrived"], "end_play": end_play,
                        "played_frames": plays, "stopped": stopped, "other_starts": other}
        want(steal_songs == [SONG_STEAL] * 13 and at_end == [SONG_STEAL] and sx["arrived"] == 13
             and end_play["playing"] and end_play["copy"] and end_play["same"] and stopped is not None and plays >= 12
             and not other, "voice: not 13 arrival grunts (411) and one whole groan at the steal's end: %r",
             res["voice"])
        res["flee"] = {"gone_after": gone, "story": t.read(STORY, 16)}
        want(gone is not None and res["flee"]["story"] & 0x100, "flee: the core did not flee and go (MARS's flag 8): %r",
             res["flee"])
        # lock
        t.run(30)
        res["lock"] = {"rec_bit": t.read(R_STATUS8, 8), "live": [t.read(a, 8) for a in (LIVE_RED, LIVE_BLUE,
                                                                                         LIVE_YELLOW)],
                       "rec": [t.read(a, 8) for a in (R_RED, R_BLUE, R_YELLOW)]}
        res["lock"]["throw"] = throw_test(t)
        lk = res["lock"]
        want(lk["rec_bit"] & 2 and lk["live"] == [0, 0, 0] and lk["rec"] == [SKELETON, PANTHER, SKULA]
             and lk["throw"] == 0, "lock: his souls were not taken (the record's bit, his live souls, a throw): %r", lk)
        cn = [t.read(CANARY + 4 * i, 32) for i in range(CANARY_N // 4)]
        res["canary_ok"] = cn == [0xC0DE0000 | i for i in range(CANARY_N // 4)]
        want(res["canary_ok"], "canary: EWRAM 0x02019FC0-0x02019FFF (past struct Sox) was written")
        t.shot(os.path.join(out, "end.png"))
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    return finish(check, out, res, problems)


def sox_lock_castle(check="sox-lock-castle"):
    out = C.out_dir(check)
    mut = os.environ.get("SOX_MUTATE", "")
    opts = W.starts()
    defines = {MUT[mut]: 1} if mut == "castle" else None
    img, _ = C.build_variant(check + ("-mut-" + mut if defines else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=W.LINKS, defines=defines, **opts)
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    MP, DG_ST8, DG_ON = 0x0201327C, 0x0203F2FF, 0x0203F2F1
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=120)
    P = []
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 1, P, "New as SOMA")
        p.run(120)
        res["before"] = {"mp": t.read(MP, 16), "dg_on": t.read(DG_ON, 8), "st8": t.read(DG_ST8, 8)}
        t.write(DG_ST8, 8, t.read(DG_ST8, 8) | 2)
        mps = []
        for i in range(122):
            t.run(1)
            mps.append(t.read(MP, 16))
        res["locked"] = {"first": mps[:3], "max_after_2": max(mps[2:])}
        t.write(DG_ST8, 8, t.read(DG_ST8, 8) & ~2)
        t.run(240)
        res["after"] = t.read(MP, 16)
        want(res["before"]["dg_on"] == 1 and res["before"]["mp"] > 0,
             "start: Soma not the hero of the castle's boot, or no MP: %r", res["before"])
        want(res["locked"]["max_after_2"] == 0, "castle: his MP was not held at 0 while the bit was set: %r",
             res["locked"])
        want(res["after"] > 0, "castle: his MP did not come back once the bit was gone: %r", res["after"])
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    return finish(check, out, res, problems)


CHECKS = {"sox-steal": sox_steal, "sox-lock-castle": sox_lock_castle}


# ---- the SO-X at the Omega (m14-sox.md 5.3, 5.4) ----
SAX_OMEGA, ICE_X, OMEGA = 0xC9, 0x4D, 0xC3
MH_ON, MH_ACT = 0x03006C41, 0x03006C4E
MIR = 0x02019C00
MIR_THROWS = MIR + 0x54                 # struct Mir +0x54 (counters: swings, swingHits, throws)
K_DOLL = 0x24                           # reds.c K_DOLL (Lightning Doll), struct Mir +0x100 six struct Spear (+0 on)
SAX_SCREEN = 0x03001458                 # gSaXData +0 screenFlag
PAL_ROW8 = 0x05000200 + 8 * 32
EVENT = 0x03000B87
POSE_LOCK = 0x03001243
SP_IMMUNE = 0x40


def to_omega(t, p, P, want, res, samus=False):
    """soma-boss-omega's start (event 0x68, MARS's music sub-event 0x9B, room 4 walked into room 63, the husk woken)
    to the Omega's swipe holding the hero."""
    if samus:
        from . import samus_mode as SM
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 0, P, "New as SAMUS")
        SM.release(t)
    else:
        B.to_station(t, p, P, want, weapon=B.BROADSWORD)
        # his souls taken, as the steal leaves them (sox-steal): the record keeps what he wears, bit 1 set
        for a, v in ((R_RED, SKELETON), (R_BLUE, PANTHER), (R_YELLOW, SKULA), (LIVE_RED, 0), (LIVE_BLUE, 0),
                     (LIVE_YELLOW, 0)):
            t.write(a, 8, v)
        t.write(R_STATUS8, 8, t.read(R_STATUS8, 8) | 2)
    t.write(EVENT, 8, 0x68)
    t.write(B.SUBEVENT, 16, 0x9B)
    B.warp(t, 0, 4)
    for i in range(600):
        if t.read(B.ROOM, 8) == 63 and t.read(B.F_SUB, 16) == B.SUB_PLAYING:
            break
        B.hold(t, "RIGHT", 1)
    t.run(30)
    res["room"] = [t.read(B.AREA, 8), t.read(B.ROOM, 8)]
    for i in range(600):
        husk = B.find(t, B.OMEGA_HUSK)
        if husk is None or husk["pose"] != 1 or husk["x"] - B.pos(t)[0] <= 200:
            break
        B.hold(t, "RIGHT", 1)
    for i in range(600):
        om = B.find(t, OMEGA)
        if om and om["pose"] != 0x37:
            break
        B.hold(t, "LEFT", 1)
    if samus:
        for i in range(1500):
            t.write(0x03001310, 16, 999)
            t.run(1)
            if t.read(POSE_LOCK, 8) & 0x80:
                break
    else:
        B.omega_bot(t, lambda: None if t.read(POSE_LOCK, 8) & 0x80 else B.find(t, OMEGA), 1500)
    t.keys("none")
    res["held"] = bool(t.read(POSE_LOCK, 8) & 0x80)
    want(res["room"] == [0, 63] and res["held"], "start: the Omega's swipe did not hold the hero in room 63: %r", res)
    return res["held"]


def body_flips(t):
    """His body's OAM entries (soma_gfx.c sa_hero_draw: two 64 x 32 entries, tiles 0 and 8, row 0): whether each is
    mirrored (attr1 bit 12)."""
    raw = bytes(t.mem(OAM_HW, 1024))
    out = []
    for k in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", raw, 8 * k)
        if ((a0 & 0x300) != 0x200 and a0 >> 14 == 1 and a1 >> 14 == 3 and a2 >> 12 == 0
                and (a2 & 0x3FF) in (0, 8)):
            out.append(bool(a1 & 0x1000))
    return out


def secondaries(t, sid):
    return [s for s in B.sprites(t) if s["sec"] and s["id"] == sid]


def red_colours(t):
    d = bytes(t.mem(PAL_ROW8, 32))
    cols = [d[2 * i] | d[2 * i + 1] << 8 for i in range(1, 16)]
    return all(c == 0 or (c & 31) >= ((c >> 5) & 31) and (c & 31) >= ((c >> 10) & 31) for c in cols), cols


def sox_omega(check="sox-omega"):
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOX_MUTATE", "")
    img = image(check, mut)
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        if not to_omega(t, p, P, want, res):
            return finish(check, out, res, problems)
        set_dolls(t, 0)                         # (batch 16) he owns no Lightning Doll as the SO-X comes
        res["dolls_before"] = dolls(t)
        nsong, ret_songs = song_starts(t, 0)[0], []
        first = body_frames = body_drawn = screen_bad = beams = 0
        poses, wrong, doll_seen, doll_oam, red_ok, ret_seen, ret_wrong = set(), [], 0, 0, None, 0, []
        swiped = back = None
        fc_runs = fc_steps = 0                  # frame time while it lives: Fusion's 8-bit counter against ours
        turns, turn_key, turn_left = [], None, 0
        for i in range(2400):
            if first and i - first in (20, 70) and turn_key is None:
                d0 = t.read(B.F_DIR, 16) & 0x30
                turn_key, turn_left = ("LEFT" if d0 & 0x10 else "RIGHT"), 4
                turns.append({"at": i - first, "key": turn_key, "dir0": d0, "x0": t.read(B.F_X, 16),
                              "y0": t.read(B.F_Y, 16), "lock0": t.read(POSE_LOCK, 8)})
            t.keys(turn_key or "none")
            fc = t.read(F_FRAME8, 8)
            t.run(1)
            if turn_key:
                turn_left -= 1
                if not turn_left:
                    turns[-1].update(dir1=t.read(B.F_DIR, 16) & 0x30, x1=t.read(B.F_X, 16), y1=t.read(B.F_Y, 16),
                                     pose=t.read(B.F_POSE, 8), lock1=t.read(POSE_LOCK, 8), flips=body_flips(t))
                    turn_key = None
                    t.keys("none")
            s = B.find(t, SAX_OMEGA)
            act = t.read(MH_ACT, 8)
            if s:
                fc_runs += 1
                fc_steps += (t.read(F_FRAME8, 8) - fc) & 0xFF
                poses.add(s["pose"])
                if not first:
                    first = i
                if s["pose"] in (0x47, 0x48) and swiped is None:
                    swiped = i
                    t.shot(os.path.join(out, "swiped.png"))
            beams += len(secondaries(t, 0))
            nsong, new = song_starts(t, nsong)
            if act == 3 or (act == 0 and back is not None):
                ret_songs += new
            if i % 2 == 0 and (s or act):
                ents = oam_entries(t)
                wrong += owned_wrongly(ents, (0x200, 0x280), (8, 9))
                if act == 2:
                    body_frames += 1
                    if sum(1 for e in ents if 0x200 <= e[0] < 0x240 and e[1] == 8) >= 8:
                        body_drawn += 1
                    if t.read(SAX_SCREEN, 8) != 0:
                        screen_bad += 1
                    doll = [b for b in bytes(t.mem(MIR + 0x100, 6 * 0x18))[::0x18] if b == K_DOLL]
                    if doll:
                        doll_seen += 1
                        doll_oam += sum(1 for e in ents if 0x240 <= e[0] < 0x280 and e[1] == 9) > 0
                        if doll_seen == 6:
                            t.shot(os.path.join(out, "doll.png"))
                    if red_ok is None and body_frames == 40:
                        red_ok = red_colours(t)
                        t.shot(os.path.join(out, "sox.png"))
                if act == 3:
                    ret_seen = max(ret_seen, sum(1 for e in ents if 0x200 <= e[0] < 0x280))
                    if ret_seen and back is None:
                        back = i
                        t.shot(os.path.join(out, "return.png"))
                    if back is not None and i - back in (30, 60, 90):
                        t.shot(os.path.join(out, "return-%02d.png" % (i - back)))
            if first and not s and not act:
                break
        sx = sox(t)
        res["sox"] = {"first": first, "poses": sorted(poses), "body_frames": body_frames, "body_drawn": body_drawn,
                      "screen_bad": screen_bad, "ice_beams": beams, "throws": t.read(MIR_THROWS, 16),
                      "doll_frames": doll_seen, "doll_oam_frames": doll_oam, "red": red_ok and red_ok[0],
                      "swiped": swiped, "wrong": wrong[:6], "missed": fc_runs - fc_steps, "of": fc_runs}
        want(first and body_frames > 100 and body_drawn >= body_frames * 9 // 10 and screen_bad == 0 and red_ok
             and red_ok[0], "drawn: the SO-X (his body in OBJ 0x200-0x23F, row 8, red; the SA-X's picture off) was "
             "not drawn: %r", res["sox"])
        want(beams == 0 and res["sox"]["throws"] >= 2 and doll_seen > 10 and doll_oam >= doll_seen // 2,
             "doll: Lightning Doll was not thrown (reds.c K_DOLL, entries from 0x240, row 9), or the SA-X's Ice Beam "
             "was: %r", res["sox"])
        want(swiped is not None, "swipe: the Omega never swiped the SO-X (pose 0x47): %r", res["sox"])
        res["turns"] = turns
        want(len(turns) == 2 and {r["key"] for r in turns} == {"LEFT", "RIGHT"}
             and all(r.get("dir1") == (0x20 if r["key"] == "LEFT" else 0x10) and r["dir0"] != r["dir1"]
                     and (r["x0"], r["y0"]) == (r["x1"], r["y1"]) and r["pose"] == 0x3F and r["lock0"] & 0x80
                     and r["lock1"] & 0x80 and r["flips"] and set(r["flips"]) == {r["key"] == "LEFT"} for r in turns),
             "turn: held by the Omega he did not turn both ways in place, kneeling: %r", turns)
        want(not wrong, "tiles: OBJ 0x200-0x27F or rows 8-9 named otherwise while the SO-X lived: %r", wrong[:6])
        res["return"] = dict(sx, oam_seen=ret_seen, first=back, songs=ret_songs)
        want(sx["mode"] == 2 and sx["made"] == 13 and sx["arrived"] == 13 and sx["timeouts"] == 0 and ret_seen >= 2,
             "return: 13 souls did not fly from the SO-X back into him: %r", res["return"])
        want(len(ret_songs) == 13 and all(v == SONG_ARRIVE for v in ret_songs),
             "return: the return's arrivals did not each start the soul-gained song 0xBC: %r", ret_songs)
        res["dolls_after"] = dolls(t)
        want(res["dolls_before"][:2] == [0, 0] and res["dolls_after"] == [1, 0, 1],
             "doll: the SO-X's return did not give him one Lightning Doll he lacked: before %r, after %r",
             res["dolls_before"], res["dolls_after"])
        # the Omega vulnerable, him freed and healed, his souls his again
        vuln = None
        for i in range(300):
            t.run(1)
            om = B.find(t, OMEGA)
            if om and not om["pr"] & SP_IMMUNE and vuln is None:
                vuln = i
                break
        om = B.find(t, OMEGA)
        res["after"] = {"event": t.read(EVENT, 8), "lock": t.read(POSE_LOCK, 8), "omega": om, "vulnerable_after": vuln,
                        "hp": t.read(B.SOMA_HP, 16), "rec_bit": t.read(R_STATUS8, 8),
                        "live": [t.read(a, 8) for a in (LIVE_RED, LIVE_BLUE, LIVE_YELLOW)],
                        "ice_x": B.find(t, ICE_X), "energy": [t.read(0x03001310, 16), t.read(0x03001312, 16)]}
        a = res["after"]
        want(a["event"] >= 0x6B and not a["lock"] & 0x80 and vuln is not None and a["ice_x"] is None,
             "vulnerable: no event 0x6B, the lock not cleared, the Omega still immune, or Fusion's X left: %r", a)
        # the X's heal (IceBeamAbilityGettingAbsorbed): Fusion's energy to its maximum, which the Omega's later holds
        # need before they let him go (soma.c omega_frame); measured: without it the fight could not be won
        want(a["energy"][0] == a["energy"][1], "vulnerable: Fusion's energy was not filled, as the X fills it: %r",
             a["energy"])
        t.run(30)
        # lane K, batch 16 (m14-swap.md 11.1): the SO-X's X counted as a Core-X fills both heroes; recorded, not judged
        # here (heal-both judges the rule): his HP and MP with their maxima, Samus's figures in gEquipment
        a["full_both"] = {"soma": [t.read(x, 16) for x in (B.SOMA_HP, B.SOMA_MP, 0x03006128, 0x0300612A)],
                          "samus": [t.read(0x03001310 + o, 16) for o in (0, 2, 4, 6)]
                          + [t.read(0x03001318, 8), t.read(0x03001319, 8)]}
        a["throw"] = throw_test(t)
        want(not a["rec_bit"] & 2 and a["live"] == [SKELETON, PANTHER, SKULA] and a["throw"] >= 1,
             "souls: his souls are not his again (the record's bit, his live souls, a throw): %r", a)
        t.shot(os.path.join(out, "end.png"))
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    return finish(check, out, res, problems)


def sox_omega_samus(check="sox-omega-samus"):
    """New as SAMUS, the same Omega: Fusion's own SA-X through the AI table entry (its picture, screenFlag 2, its Ice
    Beam), Fusion's X after it (0x4D) and the event 0x6A; nothing of the SO-X's (struct Mh +0xE stays 0)."""
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    img = image(check, "")
    res, problems = {}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        if not to_omega(t, p, P, want, res, samus=True):
            return finish(check, out, res, problems)
        seen = screen2 = beams = acts = 0
        x_after = ev = None
        missed = 0
        for i in range(1800):
            fc = t.read(F_FRAME8, 8)
            t.run(1)
            if t.read(0x03001310, 16) < 2:
                t.write(0x03001310, 16, 1)
            s = B.find(t, SAX_OMEGA)
            acts += t.read(MH_ACT, 8) != 0
            if s:
                missed += 1 - ((t.read(F_FRAME8, 8) - fc) & 0xFF)
                seen += 1
                screen2 += t.read(SAX_SCREEN, 8) == 2
                beams += len(secondaries(t, 0))
            if seen and not s and B.find(t, ICE_X):
                x_after = i
                ev = t.read(EVENT, 8)
                break
        res["samus"] = {"sax_frames": seen, "missed": missed, "screen2": screen2, "beam_frames": beams, "x_after": x_after,
                        "event": ev, "sox_frames": acts}
        r = res["samus"]
        want(seen > 200 and screen2 > seen // 2 and beams > 0 and x_after is not None and ev == 0x6A
             and acts == 0, "samus: Fusion's own SA-X, its Ice Beam and its X did not come as before: %r", r)
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    return finish(check, out, res, problems)


CHECKS.update({"sox-omega": sox_omega, "sox-omega-samus": sox_omega_samus})


# ---- reaching the core (the lead's answer 4, 2026-11-22; m14-sox.md 3, 5.1) ----
TARGET = (1056, 896)                    # the room's Core-X target (PSPRITE_CORE_X_TARGET 0x0E): Fusion's own place
SOMA_ABIL, SOMA_VY = 0x03006022, 0x03006010
ABIL_DJ = 4                             # soma.c +0x22 bit 2: Malphas's double jump
LOW_TOP, STEP_TOP, MIDDLE_TOP = 1599, 1471, 1151    # his feet standing on each (room13.py's map: tops 1600, 1472, 1152)
MIDDLE_X = (704, 959)                   # the middle left platform, blocks 11-14
HOPS = [
    # name, abilities, start (x, y) standing, keys [(frames, keys)], goal (his feet's y standing on the next surface,
    # or "near": Fusion's near test met), reached (wanted)
    ("floor_jump", 0, (1054, 1855), [(40, "A"), (40, "none")], "near", False),
    ("floor_to_low", 0, (840, 1855), [(2, "LEFT"), (24, "LEFT+A"), (40, "LEFT")], LOW_TOP, False),
    ("floor_to_low_dj", ABIL_DJ, (840, 1855),
     [(2, "LEFT"), (20, "LEFT+A"), (3, "LEFT"), (20, "LEFT+A"), (40, "LEFT")], LOW_TOP, True),
    ("low_to_step", 0, (600, 1599), [(2, "LEFT"), (20, "LEFT+A"), (40, "LEFT")], STEP_TOP, True),
    ("step_to_middle", 0, (480, 1471), [(2, "RIGHT"), (24, "RIGHT+A"), (40, "RIGHT")], MIDDLE_TOP, False),
    ("step_to_middle_dj", ABIL_DJ, (480, 1471),
     [(2, "RIGHT"), (20, "RIGHT+A"), (3, "RIGHT"), (22, "RIGHT+A"), (14, "RIGHT"), (40, "none")], MIDDLE_TOP, True),
    ("middle_to_core", 0, (880, 1151), [(10, "RIGHT"), (24, "RIGHT+A"), (40, "none")], "near", True),
]


def sox_reach(check="sox-reach"):
    """The core rests at Fusion's own place, and the way there, hop by hop (each from a standing start where the hop
    before ends): with no movement soul he cannot leave the floor; with Malphas's double jump the low left platform,
    the wall step (a plain jump) and the middle platform; from the middle platform a plain jump meets Fusion's near test
    (the steal begins)."""
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOX_MUTATE", "")
    img = image(check, mut if mut == "moved" else "")
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        if not to_core(t, p, P, want, res, out):
            want(False, "start: the Ice Beam Core-X was not reached: %r", B.sprites(t))
            return finish(check, out, res, problems)
        eye = B.find(t, S.ICE_EYE, sec=True)
        if eye:
            t.write(B.SPRITES + 0x38 * eye["i"] + 0x14, 16, 0)
        rest = None
        for i in range(700):
            t.write(B.F_X, 16, S.FLOOR_FAR[0])
            t.write(B.F_Y, 16, S.FLOOR_FAR[1])
            t.write(S.SOMA_HP, 16, 9999)
            t.run(1)
            c = B.find(t, S.ICE_CORE)
            if c and c["pose"] == WAIT_POSE:
                rest = c
                break
        tgt = [s for s in B.sprites(t) if s["id"] == 0x0E]
        res["rest"] = {"core": rest and [rest["x"], rest["y"]], "target": [(s["x"], s["y"]) for s in tgt]}
        want(rest is not None and abs(rest["x"] - TARGET[0]) <= 8 and abs(rest["y"] - TARGET[1]) <= 8
             and res["rest"]["target"] == [TARGET],
             "rest: the core did not rest at Fusion's own place, the room's Core-X target %r: %r", TARGET, res["rest"])
        for name, abil, (x0, y0), keys, goal, reach in HOPS:
            c = B.find(t, S.ICE_CORE)
            if not c or c["pose"] != WAIT_POSE:
                res[name] = {"skipped": "the core is not waiting", "core": c}
                want(False, "%s: the core was no longer waiting before this hop: %r", name, c)
                continue
            t.write(SOMA_ABIL, 8, abil)
            t.write(B.F_X, 16, x0)
            t.write(B.F_Y, 16, y0)
            t.write(SOMA_VY, 32, 0)
            t.keys("none")
            t.run(20)
            top, near = 0xFFFF, None
            for n, k in keys:
                t.keys(k)
                for i in range(n):
                    t.run(1)
                    top = min(top, t.read(B.F_Y, 16))
                    c = B.find(t, S.ICE_CORE)
                    if near is None and c and c["pose"] != WAIT_POSE:
                        near = c["pose"]
            t.keys("none")
            t.run(20)
            end = [t.read(B.F_X, 16), t.read(B.F_Y, 16)]
            res[name] = {"abil": abil, "start": [x0, y0], "end": end, "top": top, "core_pose": near}
            t.shot(os.path.join(out, name + ".png"))
            if goal == "near":
                got = near == STEAL_POSE
            else:
                got = end[1] == goal and near is None and (goal != MIDDLE_TOP or MIDDLE_X[0] <= end[0] <= MIDDLE_X[1])
            res[name]["reached"] = got
            want(got == reach, "%s: %s %s (abilities %#x): %r", name, "did not reach" if reach else "reached",
                 "Fusion's near test" if goal == "near" else "the surface at y %d" % goal, abil, res[name])
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    return finish(check, out, res, problems)


CHECKS["sox-reach"] = sox_reach
MUT["moved"] = "SOX_MUT_REST_MOVED"


# ---- the core's rest by what he owns (the lead's answer 11, 2026-11-22; m14-sox.md 12.1) ----
LOW = (1100, 1679)                      # sox.c REST_LOW_X, REST_LOW_Y: 3 blocks less a quarter above his feet
MUT["neverlow"] = "SOX_MUT_REST_NEVER_LOW"
REST_CASES = [
    # tag, what his record owns of Malphas and Hippogryph, where the core must rest, reached from the floor (wanted)
    ("A", (), LOW, True),
    ("B", (HIPPOGRYPH,), TARGET, False),
]


def rest_case(img, out, tag, owns, place, reach, want):
    """One session: to the core with `owns`; its eye ended; the core's resting place; then from the floor, his
    abilities off: walk under it from 150 px away (RIGHT) and jump (A, 40 frames): whether Fusion's near test is met
    (the steal's pose)."""
    r = {"owns_wanted": list(owns)}
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        if not to_core(t, p, P, want, r, out, owns=owns):
            want(False, "%s start: the Ice Beam Core-X was not reached: %r", tag, B.sprites(t))
            return r
        eye = B.find(t, S.ICE_EYE, sec=True)
        if eye:
            t.write(B.SPRITES + 0x38 * eye["i"] + 0x14, 16, 0)
        rest = None
        for i in range(700):
            t.write(B.F_X, 16, S.FLOOR_FAR[0])
            t.write(B.F_Y, 16, S.FLOOR_FAR[1])
            t.write(S.SOMA_HP, 16, 9999)
            t.run(1)
            c = B.find(t, S.ICE_CORE)
            if c and c["pose"] == WAIT_POSE:
                rest = c
                break
        r["rest"] = rest and [rest["x"], rest["y"]]
        want(rest is not None and abs(rest["x"] - place[0]) <= 8 and abs(rest["y"] - place[1]) <= 8,
             "%s rest: owning %r of Malphas and Hippogryph, the core did not rest at %r: %r", tag, r["owns"], place,
             r["rest"])
        t.shot(os.path.join(out, "%s-rest.png" % tag))
        if rest is None:
            return r
        t.write(SOMA_ABIL, 8, 0)
        t.write(B.F_X, 16, rest["x"] - 600)
        t.write(B.F_Y, 16, S.FLOOR[1])
        t.write(SOMA_VY, 32, 0)
        t.keys("none")
        t.run(20)
        near, top = None, 0xFFFF
        for n, k in ((150, "RIGHT"), (40, "A"), (40, "none")):
            for i in range(n):
                kk = k
                if k == "RIGHT" and t.read(B.F_X, 16) >= rest["x"]:
                    kk = "none"
                t.keys(kk)
                t.write(S.SOMA_HP, 16, 9999)
                t.run(1)
                top = min(top, t.read(B.F_Y, 16))
                c = B.find(t, S.ICE_CORE)
                if near is None and c and c["pose"] != WAIT_POSE:
                    near = c["pose"]
        t.keys("none")
        r["floor"] = {"under_x": t.read(B.F_X, 16), "top": top, "core_pose": near, "abil": t.read(SOMA_ABIL, 8)}
        t.shot(os.path.join(out, "%s-floor.png" % tag))
        got = near == STEAL_POSE
        want(got == reach, "%s floor: from the floor (no ability on) he %s Fusion's near test: %r", tag,
             "did not meet" if reach else "met", r["floor"])
        r["problems_play"] = P + p.violations
    finally:
        t.close()
    return r


def sox_rest(check="sox-rest"):
    """The lead's answer 11: A, his record owning neither Malphas nor Hippogryph as the fight begins: the core rests
    low (sox.c's REST_LOW), and from the floor, walking under it, Fusion's near test is met (the steal begins); B,
    owning Hippogryph alone: Fusion's own place, which his jump from the floor does not reach (as sox-reach, which owns
    Malphas). Mutations: neverlow (SOX_MUT_REST_NEVER_LOW) fails A; moved (SOX_MUT_REST_MOVED, low whatever he owns)
    fails B."""
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOX_MUTATE", "")
    img = image(check, mut if mut in ("moved", "neverlow") else "")
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    for tag, owns, place, reach in REST_CASES:
        res[tag] = rest_case(img, out, tag, owns, place, reach, want)
    return finish(check, out, res, problems)


CHECKS["sox-rest"] = sox_rest


# ---- the monster's head (the lead's note, 2026-11-22; m14-sox.md 12.2) ----
MUT["sheets"] = "SOMA_MUT_SHEET_SLOTS_OLD"
FXS = 0x030066C8                        # elemfx.c struct Efx: two struct Fx of 12 B (+0 on), +0x18 made, +0x19 dropped
VRAM_T200 = 0x06014000                  # OBJ tiles 0x200-0x3FF: Fusion's eight sprite graphics slots
OAM_SIZES = {(0, 0): (1, 1), (0, 1): (2, 2), (0, 2): (4, 4), (0, 3): (8, 8), (1, 0): (2, 1), (1, 1): (4, 1),
             (1, 2): (4, 2), (1, 3): (8, 4), (2, 0): (1, 2), (2, 1): (1, 4), (2, 2): (2, 4), (2, 3): (4, 8)}


def row_tiles(t, row):
    """Every OBJ tile the shown OAM entries of palette row `row` draw from (Fusion's 2D mapping)."""
    raw = bytes(t.mem(OAM_HW, 1024))
    out = set()
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", raw, 8 * i)
        if (a0 & 0x300) == 0x200 or a2 >> 12 != row:
            continue
        w, h = OAM_SIZES.get((a0 >> 14, a1 >> 14), (1, 1))
        out.update((a2 & 0x3FF) + r * 32 + c for r in range(h) for c in range(w))
    return out


def png_crop(t, path, cx, cy, w=160, h=160, k=3):
    """The frame as a PNG, and beside it (path with -zoom) an enlarged crop about (cx, cy) on the screen."""
    import zlib
    W, H, rgb = t.pixels(path)
    raw = bytearray()
    for y in range(h * k):
        raw.append(0)
        sy = cy - h // 2 + y // k
        for x in range(w * k):
            sx = cx - w // 2 + x // k
            raw += rgb[3 * (W * sy + sx):3 * (W * sy + sx) + 3] if 0 <= sx < W and 0 <= sy < H else b"\x40\x40\x40"

    def chunk(n, d):
        c = struct.pack(">I", len(d)) + n + d
        return c + struct.pack(">I", zlib.crc32(n + d) & 0xFFFFFFFF)
    with open(path.replace(".png", "-zoom.png"), "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * k, h * k, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def head_shot(t, out, name):
    m = B.find(t, S.SAX_MONSTER)
    cam = (t.read(0x03001228, 16), t.read(0x0300122A, 16))     # mf gBg1XPosition, gBg1YPosition
    if m:
        png_crop(t, os.path.join(out, name + ".png"), (m["x"] - cam[0]) // 4, (m["y"] - cam[1]) // 4 - 70)


def sox_monster_head(check="sox-monster-head"):
    """The lead's note: "The second phase monster gets some odd graphics at the top of its head when hit". soma-sax-
    monster's start (the mirror's health 0: Fusion's monster), the charged swing given; the monster's sheet (its
    palette row 8) is 0x4000 bytes from graphics slot 0 (every slot), outside the room's set. OBJ tiles 0x200-0x3FF and
    row 8 kept as they are before any hit; two of his charged swings hit it (its health falls twice); he stands away
    until the monster stands on the floor again. Every tile its entries drew from, over the whole session: none may
    differ from before the hits, and row 8 neither (the hit effects wrote their frame into slot 7, which it draws from,
    and it stayed: m14-sox.md 12.2); no element effect made while it lives (no slot is free). Pictures before.png and
    after.png, each with an enlarged crop of its head. Mutation sheets (SOMA_MUT_SHEET_SLOTS_OLD: the room's set alone
    counted) fails it."""
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOX_MUTATE", "")
    img = image(check, mut if mut == "sheets" else "")
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        S.to_fight(t, p, P, want, res, weapon=S.DURANDAL)
        S.appear(t, want, res, weapon=S.DURANDAL)
        t.write(S.REC_CHG, 8, t.read(S.REC_CHG, 8) | 1)
        s = S.sax(t)
        if s:
            t.write(B.SPRITES + 0x38 * s["i"] + 0x14, 16, 0)
        if not S.monster(t, want, res):
            return finish(check, out, res, problems)
        mon = lambda: B.find(t, S.SAX_MONSTER)
        m0 = mon()

        def far():                                      # he stands at the arena's middle, where the camera holds him
            t.write(B.F_X, 16, S.FLOOR[0])
            t.write(B.F_Y, 16, S.FLOOR[1])

        def on_floor(n, maxf):
            """Until the monster stands on the floor within 90 px of him (in the picture), no effect out."""
            for i in range(maxf):
                S.keep(t)
                far()
                t.run(1)
                m = mon()
                if (i >= n and m and m["y"] >= m0["y"] - 4 and abs(m["x"] - S.FLOOR[0]) <= 360
                        and not any(t.mem(FXS, 24)[::12])):
                    return i
            return None
        on_floor(30, 300)
        res["monster"] = m0 and {"gfx_slot": t.read(B.SPRITES + 0x38 * m0["i"] + 0x1F, 8), "x": m0["x"],
                                 "y": m0["y"]}
        tiles0, row8 = bytes(t.mem(VRAM_T200, 0x200 * 32)), bytes(t.mem(PAL_ROW8, 32))
        fx0 = bytes(t.mem(FXS + 0x18, 2))
        head_shot(t, out, "before")
        used = row_tiles(t, 8)
        rig = S.rig_for(t, mon, 24 * 4, floor=True)
        falls, last = [], m0["hp"]
        for i in range(1200):
            S.keep(t)
            m = mon()
            if not m or len(falls) >= 2:
                break
            rig()
            t.keys("B" if i % 80 < 70 else "none")
            t.run(1)
            used |= row_tiles(t, 8)
            m = mon()
            if m and m["hp"] < last:
                falls.append([i, last, m["hp"]])
            if m:
                last = m["hp"]
        t.keys("none")
        for i in range(240):                            # its animation goes on: every tile it draws from, counted
            S.keep(t)
            far()
            t.run(1)
            used |= row_tiles(t, 8)
        after = on_floor(0, 900)
        head_shot(t, out, "after")
        tiles1, row8b = bytes(t.mem(VRAM_T200, 0x200 * 32)), bytes(t.mem(PAL_ROW8, 32))
        changed = [0x200 + k for k in range(0x200) if tiles0[32 * k:32 * k + 32] != tiles1[32 * k:32 * k + 32]]
        fx1 = bytes(t.mem(FXS + 0x18, 2))
        res["hits"] = falls
        res["after"] = after
        res["drawn"] = [hex(min(used)), hex(max(used)), len(used)] if used else None
        res["slot7_drawn"] = sorted(hex(x) for x in used if x >= 0x3C0)[:12]
        res["changed"] = [hex(x) for x in changed][:16]
        res["changed_drawn"] = [hex(x) for x in sorted(set(changed) & used)]
        res["row8_changed"] = row8 != row8b
        res["effects"] = {"made": fx1[0] - fx0[0], "dropped": fx1[1] - fx0[1]}
        want(len(falls) == 2, "hits: his charged swings did not hit the monster twice: %r", falls)
        want(res["slot7_drawn"], "yardstick: the monster drew nothing from slot 7 (0x3C0-0x3FF): %r", res["drawn"])
        want(after is not None, "after: the monster did not stand on the floor again with no effect out")
        want(not res["changed_drawn"] and not res["row8_changed"],
             "head: tiles the monster draws from (or its row 8) changed after the hits: %r", res)
        want(res["effects"]["made"] == 0, "effects: an element effect was drawn while the monster held every slot: %r",
             res["effects"])
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    return finish(check, out, res, problems)


CHECKS["sox-monster-head"] = sox_monster_head


# ---- the Omega and his souls (the lead, 2026-11-22; m14-sox.md 12.3) ----
MUT["omegasouls"] = "SOMA_MUT_OMEGA_SOULS_OLD"
GUARD_ON = 0x030061C4                   # combat.c struct Guard +0: a blue soul out
OMEGA_ATTACKS = [
    # name, red soul, blue soul (equipped bytes), keys of one try [(frames, keys)], his distances (px) in turn: two
    # tries at each until its health falls (the Omega's box is high, 45 to 89 px above his feet, and a bone thrown
    # from where the last stopped is a miss: tools/spikes/sox/omega_red.py)
    ("swing", 0, 0, [(3, "B"), (60, "none")], (28, 36)),
    ("skeleton", SKELETON, 0, [(3, "UP+B"), (90, "none")], (48, 44, 52)),
    ("lightning_doll", 45, 0, [(3, "UP+B"), (110, "none")], (40, 56, 24)),
    ("buer", 0, 4, [(3, "R"), (100, "none"), (3, "R"), (30, "none")], (20, 28)),
]


def to_vulnerable(t, p, P, want, res, doll=None):
    """sox-omega's start, the SO-X's coming, swipe, burst and return (not judged here), then the Omega vulnerable.
    doll (batch 16): the Lightning Dolls his record owns (first group) as the SO-X comes."""
    if not to_omega(t, p, P, want, res):
        return None
    if doll is not None:
        set_dolls(t, doll)
        res["dolls_before"] = dolls(t)
    first = 0
    for i in range(2400):
        t.run(1)
        s, act = B.find(t, SAX_OMEGA), t.read(MH_ACT, 8)
        if s and not first:
            first = i
        if first and not s and not act:
            break
    for i in range(300):
        t.run(1)
        om = B.find(t, OMEGA)
        if om and not om["pr"] & SP_IMMUNE:
            res["vulnerable_after"] = i
            return om
    want(False, "start: the Omega did not become vulnerable: %r", B.find(t, OMEGA))
    return None


def sox_omega_souls(check="sox-omega-souls"):
    """The lead (2026-11-22): "Make the Omega Metroid weak to all soul abilities, so that the Mimic using Lightning
    Doll is consistent". sox-omega's start to the Omega vulnerable (after the SO-X and his souls' return). Then each
    attack in turn, the Omega's health read before and 30 frames after it ends: his swing (the yardstick: the Omega's
    own weakness, the beam's, which his swing carries), the Skeleton's bone (a red soul by combat.c's thrower, a
    missile's weakness), Lightning Doll (a red soul by reds.c), Buer's wheels (a blue soul). He is held on the floor at
    a distance before it, facing it, his HP, MP and invincibility kept. Each must take health from it. Mutation
    omegasouls (SOMA_MUT_OMEGA_SOULS_OLD, the Omega's own weakness alone: what hurt it before the change) fails it on
    the souls, not on the swing."""
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOX_MUTATE", "")
    img = image(check, mut if mut in ("omegasouls", "dollalways") else "")
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        om = to_vulnerable(t, p, P, want, res, doll=2)
        if om is None:
            return finish(check, out, res, problems)
        res["dolls_after"] = dolls(t)
        want(res["dolls_before"][:2] == [2, 0] and res["dolls_after"] == [2, 0, 0],
             "doll: the SO-X's return gave a Lightning Doll to him who owned two: before %r, after %r",
             res["dolls_before"], res["dolls_after"])
        t.run(40)
        floor_y = t.read(B.F_Y, 16)
        res["attacks"] = {}
        for name, red, blue, keys, dists in OMEGA_ATTACKS:
            for a, v in ((R_RED, red), (LIVE_RED, red), (R_BLUE, blue), (LIVE_BLUE, blue)):
                t.write(a, 8, v)
            r = res["attacks"][name] = {"red": red, "blue": blue, "tries": [], "dealt": 0}
            for dist in [d for d in dists for _ in range(2)]:
                om = B.find(t, OMEGA)
                if om is None or r["dealt"]:
                    break
                left = t.read(B.F_X, 16) < om["x"]

                def hold():
                    q = B.find(t, OMEGA)
                    if q:
                        t.write(B.F_X, 16, q["x"] - 4 * dist if left else q["x"] + 4 * dist)
                        t.write(B.F_Y, 16, floor_y)
                hold()
                t.keys("RIGHT" if left else "LEFT")
                t.run(1)
                t.keys("none")
                for i in range(30):
                    S.keep(t)
                    hold()
                    t.run(1)
                hp0, out_frames = B.find(t, OMEGA)["hp"], 0
                for n, k in keys:
                    t.keys(k)
                    for i in range(n):
                        S.keep(t)
                        hold()
                        t.run(1)
                        out_frames += any(his_slots(t)) or bool(t.read(GUARD_ON, 8))
                t.keys("none")
                for i in range(30):
                    S.keep(t)
                    hold()
                    t.run(1)
                q = B.find(t, OMEGA)
                dealt = hp0 - (q["hp"] if q else 0)
                r["tries"].append({"dist": dist, "hp": [hp0, q and q["hp"]], "out_frames": out_frames})
                r["dealt"] = dealt
            t.shot(os.path.join(out, name + ".png"))
            want(r["dealt"] > 0, "%s: it took nothing from the Omega: %r", name, r)
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    return finish(check, out, res, problems)


CHECKS["sox-omega-souls"] = sox_omega_souls


# ---- the Mimic Soma's health and strength (the lead, 2026-11-26; m14-sox.md 13.1) ----
MUT["mimic"] = "SOMA_MUT_MIMIC_OLD"
DEATHS_SICKLE = 39                      # Aria's weapon 39: his figure high enough that 14 of his swings pass 350
SAX_HEALTH = 350                        # Fusion's SA-X boss (sPrimarySpriteStats, both bases)


def soma_sax_mimic(check="soma-sax-mimic"):
    """soma-sax's start with Death's Sickle (owned and worn from the castle): when the mirror takes the SA-X its health is
    MIMIC_HITS (numbers.h, 14) of his swings on it (the mirror's swing figure, his, / BOSS_DMG_OUT_K), and more than
    Fusion's 350 here (the yardstick that the rule acted), struct MBlue +0x18 the same (its most); then, standing, the
    mirror's first swing on him is worth MIMIC_STR_NUM / MIMIC_STR_DEN (3 / 4) of its figure in life.c's record (raw)
    and costs 2 x that - DEF. Mutation mimic (SOMA_MUT_MIMIC_OLD: Fusion's 350, its full figure) fails both."""
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOX_MUTATE", "")
    img = image(check, mut if mut == "mimic" else "")
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    from . import soma_sax6c as S6
    for part, weapon in (("health", DEATHS_SICKLE), ("strength", S.DURANDAL)):
        # (two sessions: Death's Sickle makes 14 of his swings pass 350; Durandal is the weapon whose swing the soma-sax
        # checks land on him standing, which the mirror's Death's Sickle does not do there, measured with or without
        # the change)
        r = res[part] = {"weapon": weapon}
        t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
        P = []
        p = AP.Play(t, P)
        try:
            S.to_fight(t, p, P, want, r, weapon=weapon)
            if not S.appear(t, want, r, weapon=weapon):
                continue
            s, m, k = S.sax(t), S.mir(t), B.numbers_k("BOSS_DMG_OUT_K")
            hits = B.numbers_k("MIMIC_HITS")
            r.update(sax=s and s["hp"], most=S.mb(t)["maxHp"], atk=m["atk"], k=k, hits=hits,
                     want=max(SAX_HEALTH, m["atk"] // k * hits))
            want(r["sax"] == r["want"] and r["most"] == r["want"],
                 "%s: the SA-X's health when the mirror came is not the most of Fusion's %d and %d of his swings "
                 "(%d / %d each): %r", part, SAX_HEALTH, hits, m["atk"], k, r)
            if part == "health":
                want(r["want"] > SAX_HEALTH, "health: his figure did not make it more than Fusion's (the yardstick): %r",
                     r)
            else:
                t.write(S.SOMA_HP, 16, 9999)
                S6.wait_grounded(t)
                S6.floor_beside(t, 60)              # (as soma-sax-swap's swing step: on the floor beside it)
                m = S.mir(t)
                S.hit_ok(want, r, "swing", S.stand_until(t, want, r, "swingHits", 1500), m["atk"], m["def"])
            r["problems_play"] = P + p.violations
        finally:
            t.close()
    return finish(check, out, res, problems)


CHECKS["soma-sax-mimic"] = soma_sax_mimic
