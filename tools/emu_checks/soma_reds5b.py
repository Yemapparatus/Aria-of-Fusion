"""Lane O3, round 5 (docs/design/m8-soma-souls.md 40): the lead's notes of 2026-11-20 for the red souls (src/soma/
combat.c, reds.c, souls.c), on the station, thrown with UP+B, in the session soma-reds5 uses.

soma-reds5b      vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA; his record written from Aria's own player block with the Ghost owned and equipped and MP 80; a hand-over to
  s1-save-room and the walk to Sector 1 room 21 (as soma-reds5), so he faces left. The room's sprite in slot 1 (the
  ground Zebesian, weak to power bombs) is kept where the part says, his HP and Fusion's invincibility timer held.
  P  Mandragora's end in Fusion's Power Bomb explosion hits every sprite on the screen, as a Power Bomb's blast does
     (40.1). Samus's kit is given power bombs for the part (gEquipment +0xB bit 5, so that Fusion's own blast check
     runs too; put back after). P1: the sprite kept at the screen's far side from the Mandragora, out of its scream's
     128 x 128 box, health 999: no frame of Fusion's lost while it stands (its age is the frame's), so its explosion
     begins on frame 70, as Aria's picture goes; no hit while it screams; one hit of exactly 50 (Fusion's power bomb's)
     once Fusion's explosion has begun, on the first frame its box (gCurrentPowerBomb's place and hitbox of the frame
     before) meets the sprite's, and none from Fusion's own check; after every frame the sprite's flash timer has no
     bit 7 (the stun Fusion's check sees is taken off again, so his attacks meet it). P2 (round 6's playtest batch: the
     scream hurts nothing, m8-soma-souls.md 42.1): the sprite kept in the
     scream's box (at the Mandragora's middle): one hit of 50 in the scream, and none from the blast, his or Fusion's
     (one hit a sprite a Mandragora).
  S  The shared thrower's later songs and Cockatrice's looped one, as Aria plays them (40.3; Aria measured with
     tools/spikes/soma-mode/sound_probe.py in the room of 0x8001, thrown left). The floor's row put whole at his feet
     for 160 px before him. Zombie Soldier: 0x11B (Aria's last song started, sound.c) on the frame its grenade bounces
     falling faster than 1 px a frame, 0xD7 on the frame its blast goes off; Rock Armor: 0xD3 on the frame the floor
     breaks it (Bomber Armor: Fusion's Power Bomb since round 6's playtest batch, not 0xD7); each on the frame of its
     event, and those frames Aria's measured (37 and 80, 45). Cockatrice: 0xCD the frame after the press, its group playing it to frame 31 (Aria's player busy
     to 31) and not after.
  D  A red soul thrown keeps flying when the Doppelganger changes his set (40.4). His record's sets written (A wears
     Altair, B the Tiny Devil, the rest alike; both owned). Altair thrown twice with the sprite kept where its eagle is
     made: once as it is; once with SELECT pressed on frame 20 (the set swapped: the unit's red soul and his record's
     worn one become the Tiny Devil) and UP+B on frame 50: the eagle's places and ages, its life, its one hit (frame
     32, the eagle's worth), its OAM in row 2 on every frame and the tiles under its entries and row 2's colours on
     frames 40 and 60 are the first throw's; the UP+B while it flies throws nothing (the new set's soul waits: a
     Reading) and costs nothing; once it is gone UP+B throws the Tiny Devil for its 18 MP.
  K  Evil Butcher's and Ripper's knife (40.5; Aria's routine read, measured with red_soul.py). The sprite kept on its
     path 60 px before him, 26 up (and, once the knife holds on, moved a pixel a frame away from him): MP falls by the
     record's cost; Aria's 0xE6 the frame after the press; its flight 6 px a frame from his whole pixel 26 px up, moved
     on the throw's frame (Aria's measured), to the frame it meets the sprite. Evil Butcher: one hit, held against it
     the next frame, then gone. Ripper: held against the sprite as it moves, a stab every 21 frames, held to the 119th
     frame after the first hit, then 16 frames blinking (shown every other frame), then gone. Then a wall (the floor's
     clip value) 40 px before him at the knife's height: Evil Butcher's knife stops on the frame its side probe (6 px
     out) enters it, with Aria's 0x138, and falls back by Aria's arithmetic (1.5 px a frame back, 2 up, 0.125 down more
     a frame), 50 frames, then gone.
soma-reds5b-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_REDS5B_MUTATE), each must make the check fail:
  noblast   SC_MUT_MD_NO_BLAST: Mandragora ends with no Power Bomb explosion (P1 fails).
  nostun    SC_MUT_MD_NO_STUN: what it hit is not stunned (P1 and P2 fail: Fusion's own blast check hits it again).
  allcells  SC_MUT_MD_ALL_CELLS: the scream's block pass takes every cell of its box, as before (P1 fails: frames lost).
  thsilent  REDS_MUT_TH_SONGS: the thrower's later songs and Cockatrice's 0xCD are not played (S fails).
  swapends  REDS_MUT_SWAP_ENDS: the slots step and draw as the worn soul, as before (D fails: the eagle ends).
  knifeloose REDS_MUT_KNIFE_LOOSE: the knife flies on through what it hit (K fails).
  knifewall REDS_MUT_KNIFE_NO_WALL: walls do nothing to the knife (K fails).
"""
import json
import os

from . import _common as C
from .soma_life import Play, TO_ROOM21, SAVE_ROOM, ROOM21
from . import frontend_common as F
from .soma_souls_red import (record, keep_on, hold_him, clear_slots, him, s16, clip_addr, SOMA_S, SOMA_MP, CMB, SPEAR0,
                             ENEMY, BG1X)
from .soma_reds5 import GHOST, throw, hum_playing

MANDRAGORA = 38                   # equipped byte
MD_ON, MD_BLAST = 4, 5
POWER_BOMB = 0x03000110           # mf gCurrentPowerBomb: +0 animationState, +4 x, +6 y, +8..+F the hitbox (s16)
EQUIP_WEAPONS = 0x03001310 + 0x0B  # mf gEquipment.weaponsStatus (Samus's kit while he plays)
MBF_POWER_BOMBS = 0x20
MUTS = {"noblast": "SC_MUT_MD_NO_BLAST", "nostun": "SC_MUT_MD_NO_STUN", "allcells": "SC_MUT_MD_ALL_CELLS",
        "thsilent": "REDS_MUT_TH_SONGS", "swapends": "REDS_MUT_SWAP_ENDS", "knifeloose": "REDS_MUT_KNIFE_LOOSE",
        "knifewall": "REDS_MUT_KNIFE_NO_WALL"}
ZOMBIE, ROCK, BOMBER, COCKATRICE = 9, 14, 47, 22    # equipped bytes
K_THROW, SO_COCK = 0x18, 0x13
# Aria, measured (tools/spikes/soma-mode/sound_probe.py, the room of 0x8001, thrown left): the frame (from the press)
# each later song's header was set: Zombie Soldier 0x11B on 37 (its bounce), 0xD7 on 80 (its blast); Rock Armor 0xD3 on
# 45 (broken on the floor); Bomber Armor 0xD7 on 80; Cockatrice 0xCD as it is thrown, its player busy to frame 31.
TH_SONGS_ARIA = {ZOMBIE: {0x11B: 37, 0xD7: 80}, ROCK: {0xD3: 45}}
# (round 6's playtest batch, m8-soma-souls.md 42.2: Bomber Armor's bomb is Fusion's own Power Bomb from frame 80, whose
# sound is Fusion's, not Aria's 0xD7: soma-reds-thrower 2 checks it)
ALTAIR, DEVIL, K_DEVIL, K_EAGLE = 20, 12, 0x1C, 0x20
BUTCHER, RIPPER, K_KNIFE = 18, 34, 0x27
# Aria, measured (red_soul.py "Evil Butcher" and "Ripper", thrown left, no enemy, no wall): the knife at (-6.25, -26)
# from his exact place on frame 0, 6 px a frame further on each (-222.25 on frame 36: Aria's arithmetic)
REC = 0x0203E800                  # the Soma unit's record buffer: +0x10 Aria's player block, +0x1A0 the status area
PB = REC + 0x10
DG_MAGIC = 0xD6                   # doppel.c DG_REC_MAGIC: +1 the set he wears, +2..+7 the other set
SWAP_AT, AGAIN_AT = 20, 50        # SELECT while the eagle stands; UP+B again while it flies


def wait_still(t, n=20):
    for _ in range(n):
        hold_him(t)
        t.run(1)


def sprite_box(t):
    """The sprite of slot 1's box, Fusion sub-pixels (l, r, t, b)."""
    y, x = t.read(ENEMY + 2, 16), t.read(ENEMY + 4, 16)
    return (x + s16(t.read(ENEMY + 0x0E, 16)), x + s16(t.read(ENEMY + 0x10, 16)),
            y + s16(t.read(ENEMY + 0x0A, 16)), y + s16(t.read(ENEMY + 0x0C, 16)))


def pb_box(pb):
    x, y = int.from_bytes(pb[4:6], "little"), int.from_bytes(pb[6:8], "little")
    h = [s16(int.from_bytes(pb[o:o + 2], "little")) for o in (8, 10, 12, 14)]
    return x + h[0], x + h[1], y + h[2], y + h[3]


def md_throw(p, at, frames=300):
    """Mandragora thrown with the sprite kept at `at` (whole px relative to his whole pixel); per frame: the slot's
    kind, the sprite's health and flash timer, the explosion's state and box, the sprite's box."""
    t = p.t
    clear_slots(t)
    t.write(CMB + 5, 8, MANDRAGORA)
    t.write(SOMA_MP, 16, 120)
    hx, hy = him(t)

    def keep():
        keep_on(t, (hx + at[0]) * 4, (hy + at[1]) * 4)
        t.write(ENEMY + 0x32, 8, 30)            # (frozen: its own AI does not move it)
    t.write(ENEMY + 0x14, 16, 999)
    for _ in range(4):
        hold_him(t)
        keep()
        t.run(1)
    mp0 = t.read(SOMA_MP, 16)
    rows = []
    t.keys("UP+B")
    for f in range(frames):
        if f == 2:
            t.keys("none")
        hold_him(t)
        keep()
        pbb = bytes(t.mem(POWER_BOMB, 16))
        sb = sprite_box(t)
        h0 = t.read(ENEMY + 0x14, 16)
        t.run(1)
        rows.append({"f": f, "on": t.read(SPEAR0, 8), "age": t.read(SPEAR0 + 2, 8), "hp": t.read(ENEMY + 0x14, 16), "hit": h0 - t.read(ENEMY + 0x14, 16),
                     "isft": t.read(ENEMY + 0x2C, 8), "pb": t.read(POWER_BOMB, 8), "pb_before": pbb[0],
                     "box_before": pb_box(pbb), "sbox": sb, "mp": t.read(SOMA_MP, 16)})
        if f > 80 and not rows[-1]["pb"] and not rows[-1]["on"]:
            break
    return hx, hy, mp0, rows


def meets(a, b):
    return not (a[0] > b[1] or a[1] < b[0] or a[2] > b[3] or a[3] < b[2])


def part_p(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    cam = t.read(BG1X, 16) >> 2
    md_x = hx - 16                                  # he faces left: the Mandragora 16 px before him, 26 px up
    far = max((cam + 8 - hx, cam + 232 - hx), key=lambda dx: abs(hx + dx - md_x))
    r["far"] = far
    want(abs(hx + far - md_x) > 64 + 24, "P1: no place on the screen out of the scream's box (%r)", far)
    w0 = t.read(EQUIP_WEAPONS, 8)
    t.write(EQUIP_WEAPONS, 8, w0 | MBF_POWER_BOMBS)
    _, _, mp0, rows = md_throw(p, (far, -16))
    t.write(EQUIP_WEAPONS, 8, w0)
    r["kit"] = w0
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    r["P1_dealt"] = dealt
    begin = next((q["f"] for q in rows if q["pb"]), None)
    end = next((q["f"] for q in rows if q["f"] > 80 and q["on"] == 0), None)
    r["P1_blast"] = (begin, end)
    lost = [q["f"] for q in rows if q["on"] == MD_ON and q["age"] != q["f"] + 1]
    r["P1_lost"] = lost[:5]
    want(not lost and begin == 70, "P1: frames lost while it stood (its age stood still), its blast not at frame 70: "
         "%r", (lost[:5], begin))
    want(mp0 - rows[1]["mp"] == 50, "P1: Mandragora did not cost 50: %r", (mp0, rows[1]["mp"]))
    exp = next((q["f"] for q in rows if q["pb_before"] and q["on"] == MD_BLAST and meets(q["box_before"], q["sbox"])),
               None)
    r["P1_expected"] = exp
    want(len(dealt) == 1 and dealt[0][1] == 50 and begin is not None and dealt[0][0] > begin
         and exp is not None and dealt[0][0] == exp,
         "P1: the sprite out of its scream's box was not hit once for 50 as the blast reached it: %r",
         (dealt, begin, exp))
    stun = [q["f"] for q in rows if q["isft"] & 0x80]
    r["P1_stun"] = stun[:5]
    want(end is not None and not stun, "P1: the stun was left on the sprite after a frame: %r", (stun[:5], end))
    wait_still(t)
    t.write(EQUIP_WEAPONS, 8, w0 | MBF_POWER_BOMBS)
    _, _, _, rows = md_throw(p, (-16, -26))
    t.write(EQUIP_WEAPONS, 8, w0)
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    r["P2_dealt"] = dealt
    # round 6's playtest batch (m8-soma-souls.md 42.1): the scream hurts nothing; the blast hits it once, for 50
    want(len(dealt) == 1 and dealt[0][1] == 50 and dealt[0][0] >= 70 and any(q["on"] == MD_BLAST for q in rows),
         "P2: the sprite in its scream's box was not hit once for 50 by its blast alone (none in the scream): %r", dealt)
    wait_still(t)
    return r


def part_s(p, img, want):
    """The thrower's later songs (on the frame of their event, Aria's measured frames where room 21's floor is the
    castle's) and Cockatrice's looped one."""
    t = p.t
    r = {}

    def keep():
        hx, hy = him(t)
        keep_on(t, (hx + 120) * 4, (hy - 120) * 4)      # (out of the way)
        t.write(ENEMY + 0x32, 8, 30)
    for soul, songs in sorted(TH_SONGS_ARIA.items()):
        hx, hy = him(t)
        floor = next(v for v in (t.read(clip_addr(t, hx // 16 + d, (hy + 8) // 16), 16) for d in (0, 1, -1, 2, -2)) if v)
        cells = [(c, (hy + 8) // 16) for c in range((hx - 160) // 16, hx // 16 + 2)]      # a whole floor at his feet
        kept = [(c, t.read(clip_addr(t, *c), 16)) for c in cells]
        for c in cells:
            t.write(clip_addr(t, *c), 16, floor)
        _, _, _, rows = throw(p, soul, 120, 100, keep)
        for c, v in kept:
            t.write(clip_addr(t, *c), 16, v)
        k = next((i for i, s in enumerate(rows[0]["sl"]) if s["on"] == K_THROW), None)
        ev = {}
        if k is not None:
            prev = None
            for q in rows:
                s = q["sl"][k]
                vy, st = s16(s["vy"] & 0xFFFF), s["vy"] >> 24 & 7
                if prev is not None and s["on"] == K_THROW:
                    pvy, pst = prev
                    if pvy > 256 and vy < 0:
                        ev.setdefault(0x11B, q["f"])        # bounced (falling faster than 1 px a frame)
                    if pst == 1 and st == 2:
                        ev.setdefault(0xD7, q["f"])         # the blast
                    if pst == 1 and st == 3 and soul == ROCK:
                        ev.setdefault(0xD3, q["f"])         # broken on the floor
                prev = (vy, st) if s["on"] == K_THROW else prev
        heard = {}
        for q, q0 in zip(rows[1:], rows):
            if q["snd"] != q0["snd"]:
                heard.setdefault(q["snd"], q["f"])
        r[soul] = {"events": {hex(a): b for a, b in ev.items()}, "heard": {hex(a): b for a, b in heard.items()},
                   "aria": {hex(a): b for a, b in songs.items()}}
        bad = [(hex(s), ev.get(s), heard.get(s)) for s in songs if ev.get(s) is None or heard.get(s) != ev.get(s)]
        want(not bad, "S: soul %d: its songs not on the frames of their events: %r", soul, bad)
        r[soul]["as_aria"] = all(ev.get(s) == f for s, f in songs.items())
        want(r[soul]["as_aria"], "S: soul %d: its events (on a whole floor at his feet) not on Aria's measured frames: %r",
             soul, r[soul])
        wait_still(t, 40)
        clear_slots(t)
    _, _, _, rows = throw(p, COCKATRICE, 120, 3, keep)
    on = [hum_playing(t, img, p.delta, 0xCD)]
    for f in range(40):
        hold_him(t)
        keep()
        t.run(1)
        on.append(hum_playing(t, img, p.delta, 0xCD))
    playing = [i + 2 for i, v in enumerate(on) if v]                   # (on[i]: after frame 2 + i from the press)
    r["cock"] = {"snd1": rows[1]["snd"], "playing": playing[:1] + playing[-1:], "n": len(playing)}
    want(rows[1]["snd"] == 0xCD and playing and playing[-1] == 31 and len(playing) == 30,
         "S: Cockatrice's 0xCD not started the frame after the press and played to frame 31 (Aria's): %r", r["cock"])
    wait_still(t)
    return r


def part_d(p, img, want):
    """A soul thrown before the Doppelganger changes his set flies, hits and looks as itself to its end; the new
    set's soul waits for it (40.4)."""
    t = p.t
    r = {}
    for b in (ALTAIR, DEVIL):                              # both owned (doppel.c empties a byte he does not own)
        i = b - 1
        t.write(PB + 0xC0 + i // 2, 8, t.read(PB + 0xC0 + i // 2, 8) | (1 << (4 * (i & 1))))
    worn = list(t.mem(PB + 0x0C, 6))
    worn[1] = ALTAIR
    other = worn[:]
    other[1] = DEVIL
    for i, v in enumerate(worn):
        t.write(PB + 0x0C + i, 8, v)
    for i, v in enumerate([DG_MAGIC, 0] + other):
        t.write(REC + 0x1A0 + i, 8, v)
    frame = [0]

    def keep_ref():
        hx, hy = him(t)
        keep_on(t, (hx - 20) * 4, (hy - 26) * 4)           # on the place the eagle is made: met once it flies
        t.write(ENEMY + 0x32, 8, 30)
        t.write(ENEMY + 0x14, 16, max(t.read(ENEMY + 0x14, 16), 500))

    def keep_swap():
        keep_ref()
        f = frame[0]
        frame[0] += 1
        if f == SWAP_AT:
            t.keys("SELECT")
        elif f in (SWAP_AT + 2, AGAIN_AT + 2):
            t.keys("none")
        elif f == AGAIN_AT:
            t.keys("UP+B")
    tiles = {40: None, 60: None}
    _, _, mp0, ref = throw(p, ALTAIR, 120, 120, keep_ref, tiles_at=tiles)
    ref_tiles = dict(tiles)
    wait_still(t, 30)
    tiles = {40: None, 41: None, 60: None, 61: None}
    frame[0] = -4                                          # (throw's four frames before the press call keep too)
    _, _, mp1, rows = throw(p, ALTAIR, 120, 120, keep_swap, tiles_at=tiles)
    r["after_swap"] = {"soul": t.read(CMB + 5, 8), "worn": t.read(PB + 0x0D, 8)}
    want(r["after_swap"] == {"soul": DEVIL, "worn": DEVIL}, "D: SELECT did not put on the set with the Tiny Devil: %r",
         r["after_swap"])
    # The swap itself (doppel.c: his record written to the kernel) may cost a frame of Fusion's: the two throws are
    # compared by the eagle's age, and frame f of the first with frame f + d of the second from the swap on.
    ea = lambda rs: {s["age"]: (q["f"], s["x"], s["y"]) for q in rs for s in q["sl"] if s["on"] == K_EAGLE}  # noqa
    a, b = ea(ref), ea(rows)
    d = (max(f for f, _, _ in b.values()) - max(f for f, _, _ in a.values())) if a and b else None
    r["life"] = (max(a, default=None), max(b, default=None), d)
    bad = [g for g in a if g not in b or a[g][1:] != b[g][1:]]
    want(a and not bad and max(a) == max(b) and d in (0, 1) and max(f for f, _, _ in a.values()) > AGAIN_AT,
         "D: the eagle did not fly on as itself after the swap (by its age): %r", (bad[:3], r["life"]))
    d = d if d in (0, 1) else 0
    sh = lambda f: f + d if f >= SWAP_AT else f                                                          # noqa
    # (its one hit, on its frame 32, after the swap; his swing at the refused UP+B may meet the sprite later)
    dref = [(sh(q["f"]), q["hit"]) for q in ref if q["hit"] and q["f"] < AGAIN_AT - 2]
    dswap = [(q["f"], q["hit"]) for q in rows if q["hit"] and q["f"] < AGAIN_AT - 1]
    r["dealt"] = (dref, dswap)
    want(dref and dref == dswap, "D: its hit after the swap is not as before (the eagle's worth): %r", r["dealt"])
    obad = [q["f"] for q in ref if q["f"] < AGAIN_AT - 2 and q["f"] != SWAP_AT and q["oam"] != rows[sh(q["f"])]["oam"]]
    want(not obad, "D: its pictures after the swap are not as before: frames %r", obad[:4])
    tb = [f for f in ref_tiles if ref_tiles[f] != tiles[f + d]]
    want(not tb, "D: its tiles or row 2's colours after the swap are not as before: frames %r", tb)
    q = rows[AGAIN_AT + 2]
    r["again"] = {"mp": (rows[AGAIN_AT - 1]["mp"], q["mp"]), "kinds": sorted({s["on"] for s in q["sl"] if s["on"]})}
    want(q["mp"] >= rows[AGAIN_AT - 1]["mp"] and K_DEVIL not in r["again"]["kinds"],
         "D: UP+B threw the new set's soul while the old one was out: %r", r["again"])
    wait_still(t, 40)
    _, _, mp2, rows = throw(p, DEVIL, 120, 6, keep_ref)
    r["then"] = {"mp": (mp2, rows[2]["mp"]), "kinds": sorted({s["on"] for s in rows[2]["sl"] if s["on"]})}
    want(mp2 - rows[2]["mp"] == 18 and K_DEVIL in r["then"]["kinds"],
         "D: once it was gone UP+B did not throw the new set's soul: %r", r["then"])
    wait_still(t, 60)
    return r


def knife_track(rows):
    return {q["f"]: s for q in rows for s in q["sl"] if s["on"] == K_KNIFE}


def part_k(p, img, want):
    """Evil Butcher's and Ripper's knife (40.5)."""
    t = p.t
    r = {}
    for soul in (BUTCHER, RIPPER):
        name = "K-%d" % soul
        q = {}
        move = [0]

        def keep():
            hx, hy = him(t)
            keep_on(t, (hx - 60 - move[0]) * 4, (hy - 26) * 4)     # on its path; moved away once it holds on
            t.write(ENEMY + 0x32, 8, 30)
            t.write(ENEMY + 0x14, 16, max(t.read(ENEMY + 0x14, 16), 500))
            if any(t.read(SPEAR0 + 0x18 * k, 8) == K_KNIFE and (t.read(SPEAR0 + 0x18 * k + 12, 32) >> 24 & 7) == 5
                   for k in range(6)):
                move[0] += 1
        hx, hy, mp0, rows = throw(p, soul, 120, 170 if soul == RIPPER else 30, keep)
        q["him"] = (hx, hy, him(t))
        tr = knife_track(rows)
        cost = int.from_bytes(img[0x080E1598 + p.delta - 0x08000000 + 16 * soul + 6:][:2], "little")
        q["mp"] = (mp0, rows[1]["mp"], cost)
        want(mp0 - rows[1]["mp"] == cost, "%s: UP+B did not throw for its cost: %r", name, q["mp"])
        want(rows[1]["snd"] == 0xE6, "%s: not Aria's 0xE6 the frame after the press: %r", name, hex(rows[1]["snd"]))
        dealt = [(x["f"], x["hit"]) for x in rows if x["hit"]]
        q["dealt"] = dealt[:8]
        first = dealt[0][0] if dealt else None
        bad = [(f, (s["x"] - (hx << 10)) / 1024, s["y"] - ((hy - 26) << 10)) for f, s in tr.items()
               if first is not None and f <= first
               and (s["x"] != ((hx - 6 * (f + 1)) << 10) or s["y"] != (hy - 26) << 10)]
        want(tr and not bad and tr.get(0) is not None, "%s: its flight is not Aria's (6 px a frame from his whole "
             "pixel 26 px up, moved on the throw's frame): %r", name, bad[:3])
        want(first is not None, "%s: the sprite on its path was not hit", name)
        if first is None:
            r[soul] = q
            continue
        held = [f for f, s in tr.items() if f > first and (s["vy"] >> 24 & 7) in (4, 5)]
        q["held"] = held[:1] + held[-1:]
        if soul == BUTCHER:
            want(len(dealt) == 1 and held == [first + 1] and max(tr) == first + 1,
                 "%s: not one hit, then held one frame and gone: %r", name, (dealt, held, max(tr)))
        else:
            gaps = [b[0] - a[0] for a, b in zip(dealt, dealt[1:])]
            q["gaps"] = gaps[:8]
            want(len(dealt) >= 5 and all(g == 21 for g in gaps), "%s: it does not stab again every 21 frames: %r",
                 name, dealt[:8])
            blink = [f for f, s in tr.items() if (s["vy"] >> 24 & 7) == 3]
            q["blink"] = blink[:1] + blink[-1:]
            # (Aria: the callback sets 120; held while it counts to 0 on frame first + 120, which turns it to 15 more
            # frames, blinking; gone on the update after they run out)
            want(held and held[0] == first + 1 and held[-1] == first + 119 and len(blink) == 16
                 and blink[0] == first + 120 and max(tr) == first + 135,
                 "%s: not held 120 frames, then 15 blinking, then gone: %r", name, (q["held"], q["blink"], max(tr)))
            shown = [f for f in blink if f + 1 < len(rows) and rows[f + 1]["oam"]]
            q["shown"] = len(shown)
            want(len(shown) in (7, 8), "%s: its blink is not every other frame: %r", name, shown)
            moved = [(f, s["x"] >> 10) for f, s in sorted(tr.items()) if (s["vy"] >> 24 & 7) == 5][1:]
            q["moved"] = moved[:1] + moved[-1:]
            want(len(moved) > 100 and moved[0][1] - moved[-1][1] == moved[-1][0] - moved[0][0],
                 "%s: held, it does not follow the sprite (moved a pixel a frame): %r", name, q["moved"])
        wait_still(t, 30)
        r[soul] = q
    # the wall: Evil Butcher's bounces back, falls and blinks 50 frames (0x138)
    hx, hy = him(t)
    wx = hx - 40
    r["wall_him"] = (hx, hy, t.read(BG1X, 16) >> 2)
    floor = next(v for v in (t.read(clip_addr(t, hx // 16 + d, (hy + 8) // 16), 16) for d in (0, 1, -1, 2, -2)) if v)
    cell = (wx // 16, (hy - 26) // 16)
    kept = t.read(clip_addr(t, *cell), 16)
    t.write(clip_addr(t, *cell), 16, floor)

    def keep_away():
        hx2, hy2 = him(t)
        keep_on(t, (hx2 + 120) * 4, (hy2 - 120) * 4)
        t.write(ENEMY + 0x32, 8, 30)
    _, _, _, rows = throw(p, BUTCHER, 120, 70, keep_away)
    t.write(clip_addr(t, *cell), 16, kept)
    tr = knife_track(rows)
    edge = (cell[0] + 1) * 16                                   # the wall cell's right side + 1
    hit_f = next((f for f in range(40) if (hx - 6 * (f + 1)) - 6 < edge), None)
    w = {"hit_f": hit_f, "snd": [(x["f"], hex(x["snd"])) for x in rows[(hit_f or 0):(hit_f or 0) + 2]]}
    fall = [(f, s["x"] >> 10, s["y"] >> 10) for f, s in sorted(tr.items()) if (s["vy"] >> 24 & 7) == 2]
    w["fall"] = fall[:3] + fall[-1:]
    w["last"] = max(tr) if tr else None
    r["wall"] = w
    ok_start = hit_f is not None and tr.get(hit_f) and (tr[hit_f]["vy"] >> 24 & 7) == 2 \
        and (tr[hit_f]["x"] >> 10) - 6 == edge
    want(ok_start and rows[hit_f]["snd"] == 0x138, "K wall: the knife did not stop at the wall with Aria's 0x138: %r", w)
    exp, x, y, vy = [], (edge + 6) << 10, (hy - 26) << 10, -2048
    for i in range(1, 50):
        x += 1536
        y += vy
        vy += 128
        exp.append((hit_f + i, x >> 10, y >> 10))
    got = [(f, s["x"] >> 10, s["y"] >> 10) for f, s in sorted(tr.items()) if f > hit_f]
    want(got[:len(exp)] == exp[:len(got)] and w["last"] == hit_f + 50,
         "K wall: its fall is not Aria's (1.5 back, 2 up, 0.125 down a frame, 50 frames): %r",
         (got[:2], exp[:2], w["last"]))
    wait_still(t, 30)
    return r


def session(img_path, out, want):
    img = open(img_path, "rb").read()
    p = Play(img_path, out, "tmp-r5b")
    p.out = out
    t = p.t
    res = {}
    try:
        p.new()
        p.wait_aria()
        want(record(p, GHOST, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA_S, 8) == 1, "not Soma in room 21 (room %d)",
             t.read(F.F_ROOM, 8))
        wait_still(t, 30)
        res["P"] = part_p(p, img, want)
        t.shot(os.path.join(out, "P-end.png"))
        res["S"] = part_s(p, img, want)
        res["D"] = part_d(p, img, want)
        res["K"] = part_k(p, img, want)
    finally:
        t.close()
    return res


def soma_reds5b(check="soma-reds5b", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_REDS5B_MUTATE", "")
    name = "soma-reds5b" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    defs = {MUTS[mut]: 1} if mut in MUTS else {}
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defs or None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res.update(session(img, out, want))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-reds5b": soma_reds5b,
          "soma-reds5b-mars-demo": lambda: soma_reds5b("soma-reds5b-mars-demo", "mars-demo")}
