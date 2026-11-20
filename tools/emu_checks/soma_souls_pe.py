"""Round 5, lane O2c (docs/design/m8-soma-souls.md 28): Persephone, the maid, on the station. src/soma/blues.c
("Persephone" and the companion drawer) and its hooks in combat.c (guard_step, sc_draw, sc_transfer).

soma-souls-pe  vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA, Persephone (blue soul 16) owned and equipped in Aria's player block, his record written from it, a hand-over to
  s1-save-room and the walk to Sector 1 room 21 (he faces left, as in Aria's measurement). The room's sprite parked
  away, Fusion's invincibility timer held, his HP set to 100.
  K  R held 50 frames. Aria (blue_soul.py 16 --plan "R:60,none:30" --tag H, the castle's 00-00 facing left,
     build/soma-combat/blue-16H/): the maid from the press frame at his whole pixel and feet, animation 0 (frames 0-3,
     eight frames each) from its start, mirrored facing left, song 0x9C, MP down on frames 3, 7, 11 ...; its box (the
     frame's, 16 to 32 px in front, 8 to 24 up) live from frame 8. Here: its frame animation 0's at its count, MP on
     frames 3, 7, 11, 15, 0x9C on the press frame, its entries on frames 2-49 its frame before's parts mirrored about
     his whole pixel and feet, tiles the sheet's cells and its row Aria's colours.
  H  R still held, the room's sprite and a copy of it (round 6: its 0x38 bytes in the highest empty sprite slot) held in
     its box (24 px in front, 16 up) 45 frames: a guardian hit every 21 frames (3) on each, each sprite hit giving him
     5 HP (Aria's handler sub_08031F28: sub_08021FEC(5) for each enemy body it meets): 6 sprites hit, 30 HP.
  S  Round 6 (m8-soma-souls.md 50.7, with lane O's slot owners): its slot taken away (struct Cd +2 = 0, as when Red
     Minotaur's axe holds the only free one) as H begins: the drawer chooses it again on that frame and draws it.
  X  Round 6 (m8-soma-souls.md 50.1; the lead, 2026-11-20: "Persephone: Only sprites with health"): both sprites' health
     set to 1 and held on: its next hit kills both (2 sprites hit, 10 HP); their dying (health 0, about 100 frames)
     and the free X parasites they become (Fusion's PSPRITE_X_PARASITE, IGNORE_PROJECTILES: mf XParasiteInit), held in
     its box to the end of 170 frames, give no hit and no HP.
  F  R let go: Aria's state 3 for 16 frames where it stood, drawn on every other frame from the first, then gone.
soma-souls-pe-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_PE_MUTATE), each must make the check fail:
  none     BLUES_MUT_NONE: the companions not built, R calls nothing (K fails).
  noheal   BLUES_MUT_PE_NOHEAL: its hits heal nothing (H fails).
  frame    BLUES_MUT_PE_FRAME: round 5's rule, 5 HP a frame its box dealt damage (H fails: 15 HP, not 30).
  any      BLUES_MUT_PE_ANY: Aria's rule unchanged, every sprite its box meets heals (X fails: the X parasites heal).
  rechoose BLUES_MUT_NO_RECHOOSE: a companion with no slot waits for a new room (S fails).
  nofade   BLUES_MUT_PE_NOFADE: gone at once when let go (F fails).
  nosongs  BLUES_MUT_NO_SONGS: the blue souls' songs not played (K's 0x9C).
"""
import json
import os
import struct

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, ENEMY, F_X, F_Y, INVINC, SAVE_ROOM, TO_ROOM21, ROOM21
from . import frontend_common as F
from .soma_souls_sk import oam, snd, songs, SND_STARTED, BLUE_INV, BLUE, G_ON, G_BLUE, S_MP, BG1X, BG1Y, BAL
from .soma_souls_bp import rects, BSprite
import layout  # noqa: E402

PERSEPHONE = 16
S_X, S_Y, S_HP = 0x03006004, 0x03006008, 0x03006030   # soma.c's state: his place (1/1024 px), HP
CD = 0x03006C00                   # blues.c struct Cd: +0 kind, +2 slot
PE = 0x03006C16                   # blues.c struct Pe: +0 state, +1 t, +2 fade, +3 right, +4 boxed, +5 frame, +8/+A place
A_SPRITE, A_SHEET, A_PAL = 0x08237464, 0x081E096C, 0x0820B62C   # vanilla Aria: its sprite, tiles, colours
MUT_DEFINES = {"none": "BLUES_MUT_NONE", "noheal": "BLUES_MUT_PE_NOHEAL", "nofade": "BLUES_MUT_PE_NOFADE",
               "nosongs": "BLUES_MUT_NO_SONGS", "frame": "BLUES_MUT_PE_FRAME", "any": "BLUES_MUT_PE_ANY",
               "rechoose": "BLUES_MUT_NO_RECHOOSE"}
BLUE_MET = 0x03006EE1             # combat.c (round 6): sprites with health the souls' attacks hit
SPRITES = 0x03000140              # mf gSpriteData, 24 slots of 0x38
PSPRITE_X = 56                    # mf PSPRITE_X_PARASITE
IGNORE_PROJ = 0x8000              # mf SPRITE_STATUS_IGNORE_PROJECTILES


class PeSprite(BSprite):
    """Aria's Persephone sprite, read from the image."""

    def __init__(self, img, delta):
        self.b, self.d = img, delta
        self.frames = self.u32(A_SPRITE + delta + 4)
        self.anims = self.u32(A_SPRITE + delta + 12)


def session(img_path, out, want, delta):
    img = open(img_path, "rb").read()
    spr = PeSprite(img, delta)
    seq = spr.anim(0)
    p = Play(img_path, out, "tmp-pe")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        inv = V.ARIA_PLAYER + BLUE_INV + (PERSEPHONE - 1) // 2
        t.write(inv, 8, t.read(inv, 8) | (1 << (4 * ((PERSEPHONE - 1) & 1))))
        t.write(V.ARIA_PLAYER + BLUE, 8, PERSEPHONE)
        t.run(10)
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21, "not in room 21 (room %d)", t.read(F.F_ROOM, 8))
        r["blue"] = t.read(G_BLUE, 8)
        want(r["blue"] == PERSEPHONE, "the unit read blue soul %d", r["blue"])
        t.write(ENEMY + 0x14, 16, 2000)
        hold = {"in": False, "held": [ENEMY]}

        def place():
            for a in hold["held"]:
                if hold["in"]:
                    px, py = t.read(F_X, 16), t.read(F_Y, 16)
                    face = 1 if t.read(0x03001244 + 0x12, 16) & 0x10 else -1
                    top, bot = struct.unpack("<hh", bytes(t.mem(a + 0x0A, 4)))
                    left, right = struct.unpack("<hh", bytes(t.mem(a + 0x0E, 4)))
                    t.write(a + 4, 16, (px + face * 24 * 4 - (left + right) // 2) & 0xFFFF)
                    t.write(a + 2, 16, (py - 16 * 4 - (top + bot) // 2) & 0xFFFF)
                else:
                    t.write(a + 4, 16, t.read(F_X, 16) + 120 * 4)
                    t.write(a + 2, 16, t.read(F_Y, 16))
            t.write(INVINC, 8, 40)
        for _ in range(20):
            place()
            t.run(1)
        t.write(S_HP, 16, 100)
        rows = []

        def frame(key, tag):
            place()
            t.keys(key)
            t.run(1)
            ents, _ = oam(t)
            pe = bytes(t.mem(PE, 12))
            px, py = t.read(S_X, 32) >> 10, t.read(S_Y, 32) >> 10
            bgx, bgy = t.read(BG1X, 16) >> 2, t.read(BG1Y, 16) >> 2
            row = {"tag": tag, "on": t.read(G_ON, 8), "kind": t.read(CD, 8), "slot": t.read(CD + 2, 8),
                   "state": pe[0], "t": pe[1], "fade": pe[2], "boxed": pe[4], "frame": pe[5],
                   "place": struct.unpack_from("<hh", pe, 8), "x0": px - bgx, "y0": py - bgy, "bgx": bgx, "bgy": bgy,
                   "mp": t.read(S_MP, 16), "hp": t.read(S_HP, 16), "hits": t.read(BAL + 0x0A, 8), "ents": ents,
                   "snd": snd(t), "met": t.read(BLUE_MET, 8),
                   "sprites": [(t.read(a + 0x1D, 8), t.read(a, 16), t.read(a + 0x14, 16), t.read(a + 0x24, 8))
                               for a in hold["held"]]}
            rows.append(row)
            return row
        # K: R held 50 frames
        mp0, n0 = t.read(S_MP, 16), t.read(SND_STARTED, 16)
        k_rows = [frame("R", "K") for _ in range(50)]
        r["songs"] = songs(k_rows, n0)
        want(r["songs"][:1] == [(0, 0x9C)], "K: not Aria's song 0x9C on the press frame: %r", r["songs"])
        slot = k_rows[-1]["slot"]
        r["slot"] = slot
        want(slot, "no free sprite graphics slot found for its pictures")
        row = 8 + slot - 1 if slot else -1
        r["states"] = sorted({x["state"] for x in k_rows})
        want(r["states"] == [2], "K: its states %r (2 while held)", r["states"])
        bad = [(x["t"], x["frame"]) for x in k_rows if x["frame"] != seq[x["t"] % len(seq)]]
        want(not bad, "K: its frames are not animation 0's at its count: %r", bad[:3])
        boxed = [x["t"] for x in k_rows if x["boxed"]]
        want(boxed and boxed[0] == 8, "K: its box live from count %r (Aria's 8)", boxed[:1])
        drops = [i for i, x in enumerate(k_rows) if x["mp"] < (k_rows[i - 1]["mp"] if i else mp0)]
        r["mp_drops"] = drops
        want(drops[:4] == [3, 7, 11, 15], "K: MP fell on frames %r (3, 7, 11, 15 expected)", drops[:6])
        bad = []
        for i in range(2, 50):
            prev, x = k_rows[i - 1], k_rows[i]
            exp = sorted(e[:4] for e in rects(spr, prev["frame"], prev["x0"], prev["y0"]))
            got = sorted((e["x"], e["y"], e["w"], e["h"]) for e in x["ents"] if e["row"] == row)
            if got != exp:
                bad.append((i, got, exp))
        r["oam_bad"] = bad[:3]
        want(not bad, "K: on %d frames its entries are not Aria's parts about him (first %r)", len(bad), bad[:1])
        last, x = k_rows[-2], k_rows[-1]
        exp = rects(spr, last["frame"], last["x0"], last["y0"])
        tiles_bad, mine = 0, [e for e in x["ents"] if e["row"] == row]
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
        want(mine and tiles_bad == 0, "K: %d of its tiles are not the sheet's cells", tiles_bad)
        pal = bytes(t.mem(0x05000200 + 32 * row, 32)) if slot else b""
        a = A_PAL + delta - 0x08000000
        want(pal == img[a:a + 32], "K: its row %d does not hold its colours", row)
        # H: the sprite and its copy in its box
        free = [k for k in range(23, 1, -1) if not t.read(SPRITES + k * 0x38, 16) & 1]
        want(free, "H: no empty sprite slot for the copy")
        copy = SPRITES + (free[0] if free else 23) * 0x38
        r["copy_slot"] = free[0] if free else None
        for o in range(0, 0x38, 2):
            t.write(copy + o, 16, t.read(ENEMY + o, 16))
        hold["held"] = [ENEMY, copy]
        hold["in"] = True
        hp0, hits0, met0 = t.read(S_HP, 16), t.read(BAL + 0x0A, 8), t.read(BLUE_MET, 8)
        t.write(CD + 2, 8, 0)                           # S: its slot taken away (round 6, 50.7)
        h_rows = [frame("R", "H") for _ in range(45)]
        r["s_slots"] = [x["slot"] for x in h_rows[:3]]
        r["s_drawn"] = len([e for e in h_rows[1]["ents"] if e["row"] == row])
        want(r["s_slots"] == [slot] * 3 and r["s_drawn"], "S: with no slot it chose %r and drew %d entries (slot %d "
             "again at once, drawn)", r["s_slots"], r["s_drawn"], slot)
        r["hits"] = h_rows[-1]["hits"] - hits0
        r["met"] = (h_rows[-1]["met"] - met0) & 0xFF
        r["hp_gain"] = h_rows[-1]["hp"] - hp0
        r["hit_at"] = [i for i, x in enumerate(h_rows) if x["hits"] > (h_rows[i - 1]["hits"] if i else hits0)]
        r["met_at"] = [(i, (x["met"] - (h_rows[i - 1]["met"] if i else met0)) & 0xFF) for i, x in enumerate(h_rows)
                       if x["met"] != (h_rows[i - 1]["met"] if i else met0)]
        want(r["hit_at"] == [0, 21, 42], "H: hits on frames %r (0, 21, 42 expected)", r["hit_at"])
        want(r["met_at"] == [(0, 2), (21, 2), (42, 2)], "H: sprites hit %r (both on frames 0, 21, 42 expected)",
             r["met_at"])
        want(r["hp_gain"] == 5 * r["met"] == 30, "H: he gained %d HP for %d sprites hit (5 each, Aria's: 30)",
             r["hp_gain"], r["met"])
        t.shot(os.path.join(out, "H.png"))
        # X: both killed by its next hit, their X parasites held in its box
        for a in hold["held"]:
            t.write(a + 0x14, 16, 1)
        hp0, met0 = t.read(S_HP, 16), t.read(BLUE_MET, 8)
        x_rows = [frame("R", "X") for _ in range(170)]
        r["x_trace"] = [(i, x["sprites"]) for i, x in enumerate(x_rows)
                        if i == 0 or [q[0] for q in x["sprites"]] != [q[0] for q in x_rows[i - 1]["sprites"]]]
        xs = [i for i, x in enumerate(x_rows) if all(q[0] == PSPRITE_X for q in x["sprites"])]
        r["x_from"] = xs[0] if xs else None
        want(xs and len(xs) >= 42, "X: no X parasites in its box for two of its hit windows (from %r)", r["x_from"])
        r["x_met_at"] = [(i, (x["met"] - (x_rows[i - 1]["met"] if i else met0)) & 0xFF) for i, x in enumerate(x_rows)
                         if x["met"] != (x_rows[i - 1]["met"] if i else met0)]
        r["x_hp"] = [(i, x["hp"] - (x_rows[i - 1]["hp"] if i else hp0)) for i, x in enumerate(x_rows)
                     if x["hp"] != (x_rows[i - 1]["hp"] if i else hp0)]
        r["x_sprites"] = x_rows[-1]["sprites"]
        want(r["x_met_at"] == [(18, 2)], "X: sprites hit %r (both once, on frame 18, expected)", r["x_met_at"])
        want(r["x_hp"] == [(18, 10)], "X: his HP rose %r (10 on frame 18 only expected)", r["x_hp"])
        want(all(sid == PSPRITE_X and st & IGNORE_PROJ for sid, st, _, _ in r["x_sprites"]),
             "X: the sprites did not become free X parasites: %r", r["x_sprites"])
        t.shot(os.path.join(out, "X.png"))
        # F: let go
        hold["in"] = False
        f_rows = [frame(None, "F") for _ in range(20)]
        r["fade_states"] = [x["state"] for x in f_rows]
        want(r["fade_states"] == [3] * 16 + [0] * 4, "F: its states %r (3 for 16 frames, then gone)", r["fade_states"])
        place0 = f_rows[0]["place"]
        seen = []
        for i in range(1, 18):
            prev, x = f_rows[i - 1], f_rows[i]
            got = sorted((e["x"], e["y"], e["w"], e["h"]) for e in x["ents"] if e["row"] == row)
            exp = sorted(e[:4] for e in rects(spr, prev["frame"], place0[0] - prev["bgx"], place0[1] - prev["bgy"]))
            seen.append(1 if got and got == exp else 0 if not got else -1)
        r["fade_seen"] = seen
        want(seen == [1, 0] * 8 + [0], "F: drawn %r (on every other frame from the first, where it stood)", seen)
        want(f_rows[-1]["kind"] == 0 and f_rows[-1]["on"] == 0, "F: not gone after its 16 frames")
    finally:
        t.close()
    return r


def soma_souls_pe(check="soma-souls-pe", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_PE_MUTATE", "")
    name = "soma-souls-pe" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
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


CHECKS = {"soma-souls-pe": soma_souls_pe,
          "soma-souls-pe-mars-demo": lambda: soma_souls_pe("soma-souls-pe-mars-demo", "mars-demo")}
