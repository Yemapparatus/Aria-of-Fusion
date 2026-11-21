"""Lane O2, round 5 (docs/design/m8-soma-souls.md 21): Witch, "Repels bullets with shield", on the station.
src/soma/blues.c ("Witch" and the companion drawer) and its hooks in combat.c (guard_step, sc_draw, sc_transfer).

soma-souls-witch  vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA, Witch (blue soul 5) owned and equipped in Aria's player block, his record written from it, a hand-over to
  s1-save-room and the walk to Sector 1 room 21 (as soma-souls-sk; he faces left, as in Aria's first measurement). The
  room's sprite parked away, Fusion's invincibility timer held.
  W  R for one frame, then 40 frames. Aria (tools/spikes/soma-souls/blue_soul.py 5, the castle's 00-00, facing left
     and right): the shield from the press frame, growing 8 frames (state 1), its box live from the 9th (state 2);
     animation 0 (frames 0, 2, 1, 3, four frames each) from the press; MP down by one on frames 19 and 39; matrix 0 on
     frame f of the growth (-0x800 / f, 0, 0, 0x800 / f facing left, measured); from then on its OAM entry one 32 x 32
     part at (-8, -32) about his whole pixel and feet, mirrored facing left (measured: (148, 79) for his 172.25, 111).
     Here: the unit's state 1 on frames 0-7, 2 from 8; its drawn frame each frame animation 0's (read from the image);
     MP; hardware matrix 25 on frames 1-8 Aria's figures; on frames 10-39 its entries in its slot's row the frame
     before's part (as two 32 x 16 halves) mirrored about his whole pixel and feet; its tiles the sheet's cells and the
     row Aria's 16 colours (read from the image).
  N  The room's sprite held in the shield's box (24 px in front of him, 16 up) for 30 frames: the shield hurts nothing
     itself (its box is Aria's kind 7, which no damage switch names: read). On the MARS demo base the room's Space
     Pirate fires a Zebesian ground beam into the shield there: it is repelled and the bolt hits the pirate (recorded
     as n_real_repels; only hits before a repel would be the box's own).
  S  An enemy shot (a Hornoad spit, Fusion's secondary sprite 2) put 24 px in front of him and 16 px up, inside the box,
     and the room's sprite 80 px in front and 16 up: the shot gone on the next frame, one shot repelled, a bolt made at
     the meeting point flying away from his x, 16 px over his feet, at 4 px a frame (here straight ahead: -4, 0), one
     guardian hit on the sprite of Aria's worth for base 30 (35 + 4 x INT / 2 for the knight; here 30 + 3 x INT / 2)
     through the unit's scale, and the bolt ended 24 px off the screen.
  M  (round 6's second batch, m8-soma-souls.md 51.7; the lead: "Witch: Match Aria") two shots put in the box 12 frames
     apart: both repelled (the room's pirate may add its own beams), two or more bolts flying at once (struct Wi +4, a
     bit a bolt), the room's sprite hit by two or more.
  O  R again: its state 3 (shrinking, affine) for 8 frames, then away (state 0, G.on 0, no entry in its row).
soma-souls-witch-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_WITCH_MUTATE), each must make the check fail:
  none     BLUES_MUT_NONE: the companions not built, R calls nothing (W fails).
  back     BLUES_MUT_WI_BACK: the shield's box behind him (S fails: the shot is not repelled).
  norepel  BLUES_MUT_WI_NOREPEL: shots pass the shield (S fails).
  onebolt  BLUES_MUT_WI_ONEBOLT: one bolt at a time, as before (M fails).
"""
import json
import os
import struct

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, ENEMY, F_X, F_Y, INVINC, SAVE_ROOM, TO_ROOM21, ROOM21, SPRITES
from . import frontend_common as F
from . import soma_elements as E
from .soma_souls_sk import Sprite, oam, snd, songs, SND_STARTED, SND_LAST, BLUE_INV, BLUE, G_ON, G_BLUE, S_MP, BG1X, BG1Y, BAL, W_FRAC, K
import layout  # noqa: E402

WITCH = 5
S_X, S_Y = 0x03006004, 0x03006008  # soma.c's state: his place, 1/1024 px
CD = 0x03006C00                   # blues.c struct Cd: +0 kind, +2 slot
BOLTS = (0x03006C1E, 0x03006F60, 0x03006F6C)    # blues.c: bolt 0 in struct Wi +8, bolts 1, 2 (round 6's second batch)
WI = 0x03006C16                   # blues.c struct Wi: +0 state, +1 t, +2 scale, +4 bolt, +5 repelled, +8 bx, +0xC by,
#                                   +0x10 vx, +0x12 vy (1/256 px)
A_SPRITE, A_SHEET, A_PAL = 0x0823693C, 0x081DE95C, 0x0820B59C   # vanilla Aria: its sprite, tiles, colours
WI_BASE = 30
SHOT_ID = 0x02                    # mf SSPRITE_HORNOAD_SPIT
MUT_DEFINES = {"none": "BLUES_MUT_NONE", "back": "BLUES_MUT_WI_BACK", "norepel": "BLUES_MUT_WI_NOREPEL",
               "onebolt": "BLUES_MUT_WI_ONEBOLT"}


class WSprite(Sprite):
    """Aria's Witch sprite, read from the image."""

    def __init__(self, img, delta):
        self.b, self.d = img, delta
        self.frames = self.u32(A_SPRITE + delta + 4)
        self.anims = self.u32(A_SPRITE + delta + 12)


def want_rects(spr, fr, x0, y0, mirror):
    """The station's entries for Aria's frame fr: its parts about (x0, y0), mirrored or not, a 32-tall part as halves."""
    out = []
    for x, y, sx, sy, w, h in spr.parts(fr):
        xx = x0 - (x + w) if mirror else x0 + x
        if h == 32:
            out += [(xx, y0 + y, w, 16, sx, sy), (xx, y0 + y + 16, w, 16, sx, sy + 16)]
        else:
            out.append((xx, y0 + y, w, h, sx, sy))
    return sorted(out)


def put_shot(t, x, y):
    """A secondary sprite (the Hornoad's spit) in the first free slot, with a 4 x 4 px hit box: Fusion's own AI would set
    it up on its next update (pose 0); the shield removes it first."""
    for i in range(24):
        if t.read(SPRITES + i * 0x38, 16) & 1:
            continue
        b = SPRITES + i * 0x38
        for o in range(0, 0x38, 4):
            t.write(b + o, 32, 0)
        t.write(b + 0x02, 16, y & 0xFFFF)
        t.write(b + 0x04, 16, x & 0xFFFF)
        for o, v in ((0x0A, -8), (0x0C, 8), (0x0E, -8), (0x10, 8)):
            t.write(b + o, 16, v & 0xFFFF)
        t.write(b + 0x1D, 8, SHOT_ID)
        t.write(b + 0x23, 8, 1)                         # primarySpriteRamSlot: the room's sprite
        t.write(b + 0x26, 8, 1)
        t.write(b + 0x34, 8, 0x80)                      # SP_SECONDARY_SPRITE
        t.write(b + 0x00, 16, 0x0007)                   # EXISTS | ON_SCREEN | NOT_DRAWN
        return i
    return None


def session(img_path, out, want, delta):
    img = open(img_path, "rb").read()
    spr = WSprite(img, delta)
    loop = spr.anim(0)
    p = Play(img_path, out, "tmp-witch")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        inv = V.ARIA_PLAYER + BLUE_INV + (WITCH - 1) // 2
        t.write(inv, 8, t.read(inv, 8) | (1 << (4 * ((WITCH - 1) & 1))))
        t.write(V.ARIA_PLAYER + BLUE, 8, WITCH)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "not in room 21 (room %d)", t.read(F.F_ROOM, 8))
        r["blue"] = t.read(G_BLUE, 8)
        want(r["blue"] == WITCH, "the unit read blue soul %d", r["blue"])
        t.write(ENEMY + 0x14, 16, 2000)

        def park():
            t.write(ENEMY + 4, 16, t.read(F_X, 16) + 120 * 4)
            t.write(ENEMY + 2, 16, t.read(F_Y, 16))
            t.write(INVINC, 8, 40)
        for _ in range(20):
            park()
            t.run(1)
        # W: R for one frame
        mp0 = t.read(S_MP, 16)
        n0 = t.read(SND_STARTED, 16)
        rows = []
        for f in range(40):
            park()
            t.keys("R" if f == 0 else "none")
            t.run(1)
            wi = bytes(t.mem(WI, 0x14))
            ents, _ = oam(t)
            raw = bytes(t.mem(0x07000000, 1024))
            mtx = [struct.unpack_from("<h", raw, (25 * 4 + j) * 8 + 6)[0] for j in range(4)]
            px, py = t.read(S_X, 32) >> 10, t.read(S_Y, 32) >> 10
            slot_ = t.read(CD + 2, 8)
            mine = [e for e in ents if slot_ and e["row"] == 8 + slot_ - 1]
            tiles = [bytes(t.mem(0x06010000 + (e["tile"] + 32 * rr + cc) * 32, 32)) for e in mine[:1]
                     for rr in range(e["h"] // 8) for cc in range(e["w"] // 8)]
            rows.append({"f": f, "on": t.read(G_ON, 8), "state": wi[0], "scale": wi[2], "t": wi[1],
                         "slot": slot_, "mp": t.read(S_MP, 16), "mtx": mtx, "tiles": tiles,
                         "x0": px - (t.read(BG1X, 16) >> 2), "y0": py - (t.read(BG1Y, 16) >> 2), "ents": ents,
                         "snd": snd(t)})
        t.keys("none")
        r["mp0"] = mp0
        r["songs"] = songs(rows, n0)
        want(r["songs"][:1] == [(0, 0x97)], "W: not Aria's song 0x97 on the press frame: %r", r["songs"])
        slot = rows[-1]["slot"]
        r["slot"] = slot
        want(slot, "no free sprite graphics slot found for its pictures")
        row = 8 + slot - 1 if slot else -1
        r["states"] = [x["state"] for x in rows]
        r["ts"] = [x["t"] for x in rows]
        want(r["states"] == [1] * 8 + [2] * 32, "W: its states %r (1 x 8 then 2 expected)", r["states"])
        want(r["ts"] == list(range(40)), "W: its frame count %r (0 from the press frame)", r["ts"][:10])
        # each frame's drawn entry (the frame before's) shows animation 0's frame at that count: the entry's upper
        # half's tiles are the sheet's cells of that frame's part (frames 0-3: one 32 x 32 part at sheet x 32 f)
        bad = []
        for x in rows[10:40]:
            fr = loop[(x["f"] - 1) % len(loop)]
            (px_, py_, sx, sy, w, h), = spr.parts(fr)
            cell = [A_SHEET + delta + ((sy // 8 + rr) * 16 + sx // 8 + cc) * 32 - 0x08000000
                    for rr in range(2) for cc in range(4)]
            want_t = [img[a:a + 32] for a in cell]
            if [bytes(b) for b in x["tiles"][:8]] != want_t:
                bad.append(x["f"])
        r["frame_bad"] = bad[:5]
        want(not bad, "W: on frames %r its tiles are not animation 0's frame at its count", bad[:5])
        drops = [x["f"] for i, x in enumerate(rows) if x["mp"] < (rows[i - 1]["mp"] if i else mp0)]
        r["mp_drops"] = drops
        want(19 in drops and 39 in drops, "W: MP fell on frames %r (19 and 39 expected)", drops)
        bad = []
        for x in rows[1:9]:
            f = x["f"]
            wm = [-(0x800 // f), 0, 0, 0x800 // f]       # Aria's matrix 0, measured (blue-5): -2048, -1024, -682 ...
            if x["mtx"] != wm:
                bad.append((f, x["mtx"], wm))
        r["mtx_bad"] = bad
        want(not bad, "W: matrix 25 is not Aria's on frames %r", bad[:3])
        grow = [e for e in rows[4]["ents"] if e["row"] == row]
        want(grow and all(e["affine"] and e["mtx"] == 25 for e in grow), "W: growing, its entries are not affine with "
             "matrix 25 (%r)", grow[:2])
        bad = []
        for x in rows[10:40]:
            if not all(e["hf"] for e in x["ents"] if e["row"] == row):
                bad.append((x["f"], "not flipped facing left"))
            got = sorted((e["x"], e["y"], e["w"], e["h"]) for e in x["ents"] if e["row"] == row)
            prev = rows[x["f"] - 1]
            exp = [w[:4] for w in want_rects(spr, loop[prev["f"] % len(loop)], prev["x0"], prev["y0"], True)]
            if got != exp:
                bad.append((x["f"], got, exp))
        r["oam_bad"] = bad[:3]
        want(not bad, "W: on %d frames its entries are not Aria's part (first %r)", len(bad), bad[:1])
        ents, _ = oam(t)
        mine = [e for e in ents if e["row"] == row]
        want(all(e["hf"] for e in mine), "W: its entries not flipped facing left")
        exp = want_rects(spr, loop[rows[-1]["f"] % len(loop)], rows[-1]["x0"], rows[-1]["y0"], True)
        tiles_bad = 0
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
        want(mine and tiles_bad == 0, "W: %d of its tiles are not the sheet's cells", tiles_bad)
        pal = bytes(t.mem(0x05000200 + 32 * row, 32)) if slot else b""
        a = A_PAL + delta - 0x08000000
        want(pal == img[a:a + 32], "W: its row %d does not hold its colours", row)

        def place(dx, dy, a=ENEMY):
            px, py = t.read(F_X, 16), t.read(F_Y, 16)
            top, bot = struct.unpack("<hh", bytes(t.mem(a + 0x0A, 4)))
            left, right = struct.unpack("<hh", bytes(t.mem(a + 0x0E, 4)))
            t.write(a + 4, 16, (px - dx * 4 - (left + right) // 2) & 0xFFFF)
            t.write(a + 2, 16, (py - dy * 4 - (top + bot) // 2) & 0xFFFF)
            t.write(INVINC, 8, 40)
        # N: the room's sprite inside the shield's box: nothing
        hits0, dealt0 = t.read(BAL + 0x0A, 8), t.read(BAL + 8, 16)
        hp0 = t.read(ENEMY + 0x14, 16)
        rep0 = t.read(WI + 5, 8)
        nlog = []
        for f in range(30):
            place(24, 16)
            t.run(1)
            nlog.append((f, t.read(WI + 4, 8), t.read(WI + 5, 8) - rep0, t.read(BAL + 0x0A, 8) - hits0,
                         [(i, t.read(SPRITES + i * 0x38 + 0x1D, 8), t.read(SPRITES + i * 0x38 + 0x34, 8))
                          for i in range(24) if t.read(SPRITES + i * 0x38, 16) & 1]))
        r["n_log"] = nlog
        r["n_hits"] = t.read(BAL + 0x0A, 8) - hits0
        r["n_hp"] = hp0 - t.read(ENEMY + 0x14, 16)
        # On the MARS demo base the room's Space Pirate fires Zebesian ground beams (secondary sprite 0x3F) at him: the
        # shield repels one and its bolt hits the pirate. Only hits before any shot was repelled are the box's own.
        before = [x for x in nlog if x[2] == 0]
        r["n_real_repels"] = nlog[-1][2]
        want(all(x[3] == 0 for x in before) and (r["n_real_repels"] or r["n_hp"] == 0),
             "N: the shield itself hurt the sprite (%d hits, %d health, %d shots repelled)", r["n_hits"], r["n_hp"],
             r["n_real_repels"])
        # S: an enemy shot in the box, the room's sprite further ahead
        intl = t.read(BAL + 6, 16)
        frac0 = t.read(W_FRAC + 1, 8)
        hits0, dealt0 = t.read(BAL + 0x0A, 8), t.read(BAL + 8, 16)
        rep0 = t.read(WI + 5, 8)
        n0 = t.read(SND_STARTED, 16)
        px, py = t.read(F_X, 16), t.read(F_Y, 16)
        place(80, 16)
        bits0 = t.read(WI + 4, 8)
        shot = put_shot(t, px - 24 * 4, py - 16 * 4)
        want(shot is not None, "S: no free sprite slot for the shot")
        bolt, kb = [], None
        r["first_song_s"] = None
        for f in range(70):
            place(80, 16)
            t.run(1)
            if r["first_song_s"] is None and t.read(SND_STARTED, 16) != n0:
                r["first_song_s"] = t.read(SND_LAST, 16)
            wi = bytes(t.mem(WI, 0x14))
            if kb is None:                              # (round 6's second batch: the bolt its shot made, of three)
                new = wi[4] & ~bits0
                kb = min(k for k in range(3) if new >> k & 1) if new else None
            bb = bytes(t.mem(BOLTS[kb], 12)) if kb is not None else wi[8:0x14]
            bx, by = struct.unpack_from("<ii", bb, 0)
            vx, vy = struct.unpack_from("<hh", bb, 8)
            bolt.append({"f": f, "on": (wi[4] >> kb & 1) if kb is not None else 0, "x": bx / 256.0, "y": by / 256.0,
                         "vx": vx, "vy": vy,
                         "hits": t.read(BAL + 0x0A, 8) - hits0, "dealt": t.read(BAL + 8, 16) - dealt0,
                         "shot": t.read(SPRITES + shot * 0x38, 16) & 1 if shot is not None else None,
                         "px": t.read(S_X, 32) / 1024.0, "py": t.read(S_Y, 32) / 1024.0})
        r["bolt"] = bolt[:20] + bolt[-3:]
        r["repelled"] = t.read(WI + 5, 8) - rep0
        r["bolt_song"] = (t.read(SND_STARTED, 16) - n0, t.read(SND_LAST, 16))
        want(r["first_song_s"] == 0x98, "S: Aria's 0x98 not played for the bolt (first song after the shot: %r)",
             r["first_song_s"])
        want(bolt[0]["shot"] == 0, "S: the shot is still there on the next frame")
        want(r["repelled"] == 1, "S: %d shots repelled (1 expected)", r["repelled"])
        want(bolt[0]["on"] and (bolt[0]["vx"], bolt[0]["vy"]) == (-4 * 256, 0),
             "S: no bolt flying straight back at 4 px a frame (%r)", bolt[0])
        moved = [round(bolt[i + 1]["x"] - bolt[i]["x"], 3) for i in range(5)]
        want(moved == [-4.0] * 5, "S: the bolt moved %r a frame", moved)
        worth = WI_BASE + (WI_BASE >> 3) * (intl >> 1)
        # round 5's integration (m8-soma-mode.md 67.8): the bolt's hit goes through combat.c sc_blue_box, which gives it
        # Witch's elements (elements.c BLUE_EL[5]: Holy, read by lane R in Aria's Skill_Witch_GiantGhost_Use, not
        # measured), by the lead's table and Aria's rule, as soma-souls-sk's knight (room 21's Space Pirate is weak to Holy)
        ew, er = E.table(t.read(0x0300002C, 8), t.read(ENEMY + 0x1D, 8))
        worth = E.rule(worth, E.HOLY, ew, er)[0]
        r["hits"], r["dealt"] = bolt[-1]["hits"], bolt[-1]["dealt"]
        r["want_dealt"] = (worth + frac0) // K
        want(r["hits"] == 1, "S: %d guardian hits from the bolt (1 expected)", r["hits"])
        want(r["dealt"] == r["want_dealt"], "S: it dealt %d, not Aria's guardian worth %d (INT %d) / %d = %d",
             r["dealt"], worth, intl, K, r["want_dealt"])
        want(not bolt[-1]["on"], "S: the bolt still flies 70 frames on")
        ends = [b["f"] for b in bolt if not b["on"]]
        if ends:
            e = bolt[ends[0] - 1]
            r["bolt_end"] = (ends[0], e["x"])
        if shot is not None:
            for o in range(0, 0x38, 4):
                t.write(SPRITES + shot * 0x38 + o, 32, 0)
        t.shot(os.path.join(out, "S.png"))
        # M (round 6's second batch, 51.7; the lead: "Witch: Match Aria"): two shots 12 frames apart, a bolt for each
        for _ in range(30):
            place(80, 16)
            t.run(1)
        rep0, hits0 = t.read(WI + 5, 8), t.read(BAL + 0x0A, 8)
        m_rows, shots = [], []
        for f in range(60):
            if f in (0, 12):
                px, py = t.read(F_X, 16), t.read(F_Y, 16)
                shots.append(put_shot(t, px - 24 * 4, py - 16 * 4))
            place(80, 16)
            t.run(1)
            m_rows.append((t.read(WI + 4, 8), t.read(BAL + 0x0A, 8) - hits0))
        r["m_bits"] = sorted({b for b, _ in m_rows})
        r["m_repelled"] = t.read(WI + 5, 8) - rep0
        r["m_hits"] = m_rows[-1][1]
        # (the room's Space Pirate may fire into the shield too: more shots, more bolts)
        want(None not in shots and r["m_repelled"] >= 2 and any(bin(b).count("1") >= 2 for b in r["m_bits"])
             and r["m_hits"] >= 2, "M: shots repelled %d (2 or more), bolts flying %r (two or more at once), hits %d "
             "(2 or more)", r["m_repelled"], r["m_bits"], r["m_hits"])
        for sh in shots:
            if sh is not None:
                for o in range(0, 0x38, 4):
                    t.write(SPRITES + sh * 0x38 + o, 32, 0)
        # O: R again
        t.keys("R")
        t.run(1)
        t.keys("none")
        gone = [(t.read(WI, 8), t.read(G_ON, 8))]
        for f in range(10):
            park()
            t.run(1)
            ents, _ = oam(t)
            gone.append((t.read(WI, 8), t.read(G_ON, 8), len([e for e in ents if e["row"] == row]),
                         all(e["affine"] for e in ents if e["row"] == row)))
        r["gone"] = gone
        want([g[0] for g in gone] == [3] * 8 + [0] * 3, "O: its states after R %r (3 x 8, then 0)", [g[0] for g in gone])
        want(gone[-1][1] == 0 and gone[-1][2] == 0, "O: not gone: %r", gone[-1])
        want(all(g[3] for g in gone[1:8]), "O: shrinking, its entries are not affine")
    finally:
        t.close()
    return r


def soma_souls_witch(check="soma-souls-witch", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_WITCH_MUTATE", "")
    name = "soma-souls-witch" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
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


CHECKS = {"soma-souls-witch": soma_souls_witch,
          "soma-souls-witch-mars-demo": lambda: soma_souls_witch("soma-souls-witch-mars-demo", "mars-demo")}
