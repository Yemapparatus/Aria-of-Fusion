"""Soma's life on the station (docs/design/m4-soma-life.md): being hurt, the damage he takes, his death, what he
collects. The Soma unit's life.c with its five hooks, and the death and hurt changes in soma.c and soma_gfx.c.

soma-life            vanilla base. Image: front end with the hero question, the hero units and the test unit hero-probe
                     (as soma-visitor). Tracer sessions, each under a minute, blank chip:
  H  New with SOMA, his record written (HP 300, MP 20), hand-over to s1-save-room, the left hatch, the next room
     (Sector 1 room 21), whose large sprite is moved onto him.
       H1 the hit. The damage the hook measured is that sprite's own figure in Fusion's stat table (read from the ROM
          through the routine's own literals), times 1 or 2; his HP drops by Aria's rule on it (2 x D - DEF, D on the
          area's scale since m8-soma-mode.md 58: soma_damage_rule.py); Samus's gEquipment is byte for byte unchanged
          on every frame. He flinches as Aria shows it: the frames drawn and how
          long each stays equal Aria's own hurt animation (list entry 14, read from the Aria half), he is not moved,
          and Fusion's invincibility timer starts at no more than 50.
       H2 the same sprite hits again, now with Samus given the Varia and Gravity bits and 20 energy (pokes that stand
          for a kitted, wounded Samus). The damage is again a table figure, not reduced and not capped by her energy,
          and her energy and suit byte are as poked afterwards.
       H3 his HP set to 1, the next hit kills him. From that frame to Fusion's game mode 8: the frames drawn are
          Aria's own death animation (list entry 51) at the half speed Aria shows it; on every frame his 64 x 64 cell
          in OBJ VRAM holds exactly Aria's page for the frame drawn (no foreign tile: the stray piece was Samus's
          hair, copied there by Fusion's dying code); once Fusion has switched the backgrounds off, the only objects on
          screen are his two parts and every pixel outside them is one colour; he does not move. Then game mode 8 and
          the kernel's restore (an entry token).
       The save chip's write trace of the session is clean.
  R  New with SOMA, record HP 100 and MP 10. In the save room its save pad is turned into an energy-and-ammunition
     recharge pad (its sprite id rewritten: a stand-in, no recharge room was located from an arrival): he steps on
     it, the pad's own AI runs Samus's recharge poses and Fusion's refill steps, and his HP and MP rise to his
     record's maxima in steps of the rule, with Samus's gEquipment unchanged. Then the same room as H. The sprite is
     made to die (pose and health poked, Fusion's
     own death and X code then run); each X is brought to him. His HP or MP rises by the recorded rule (energy x 3,
     missiles x 4), capped by his record's maxima; his HUD mailbox follows; Samus's gEquipment does not change. Then a
     hand-over to the tube room, a pickup stood in for by a poke (missile maximum and count + 5, as Fusion's tank
     code writes them), and the real exit: the live block holds a valid Samus record with the new figures, Fusion's
     live slot holds them too, and his own record is as he left. He then comes back through another boundary end:
     her kit in RAM has what he collected, and he is Soma with his HP as he left.
  Y  The yardstick, the same image with SAMUS chosen at New: the same room and sprite. Her energy drop from its
     touch is the damage H1 measured for Soma (same figure, her with no suit); the X parasites give her what Fusion
     gives (10 energy or 2 missiles), and Soma's gain in R is that times the rule; her death takes the same number of
     frames to game mode 8 as his (within 3).
  A  (vanilla only) Aria itself, a check image cold-booted into the castle corridor 00-00: the frames Aria draws when
     Soma is hit and when he dies, and for how long, measured from his OBJ block. H1 and H3 must equal them.
soma-life-mars, soma-life-mars-demo  The same on the MARS bases without session A (skipped without the MARS patch).

Mutations (SOMA_LIFE_MUTATE, each a build define, never in a shipping build), each must make the check fail:
  suit-damage    life.c measures the hit as before (Samus's suits and energy decide): H2 fails.
  death-stage0   Fusion's dying stage 0 runs for him (her hair into his cell, the slide to the middle): H3 fails.
  death-stand    the old standing death instead of Aria's frames: H3 fails.
  no-refill      a refill gives him nothing: R fails.
  no-kit-record  Samus's record is not written when he collected something: R fails.
  death-blade    integration (soma-combat merged): a swing in progress is not ended by his death, so its blade stays
                 drawn through the death: H3 fails (he is killed while swinging).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct
import zlib

from . import _common as C
from . import frontend_common as F
from . import soma_visitor as V
from . import soma_damage_rule as R

DRAIN_MARK = 0x030066A8                 # life.c struct Drain +4: her energy the unit compares with (m8-soma-mode.md 58)

import layout  # noqa: E402
import savelayout  # noqa: E402
import sram_trace as T  # noqa: E402

MUT_DEFINES = {"suit-damage": "SOMA_MUT_SUIT_DAMAGE", "death-stage0": "SOMA_MUT_DEATH_STAGE0",
               "death-stand": "SOMA_MUT_DEATH_STAND", "no-refill": "SOMA_MUT_NO_REFILL",
               "no-kit-record": "SOMA_MUT_NO_KIT_RECORD", "death-blade": "SOMA_MUT_DEATH_BLADE"}
SOMA = 0x03006000
SOMA_ON, SOMA_KNOCK, SOMA_HP, SOMA_MP = SOMA, SOMA + 3, SOMA + 0x30, SOMA + 0x32
ANIM = 0x03006070                 # soma_gfx.c struct Anim: +0 animation, +3 frame
LIFE = 0x03006180                 # life.c struct Life
BOX = 0x03006130                  # hud.c mailbox: +2 HP, +4 MP
SAMUS = 0x03001244
POSE, INVINC, F_X, F_Y = SAMUS + 1, SAMUS + 5, SAMUS + 0x16, SAMUS + 0x18
G_EQ = 0x03001310
SPRITES, SPR = 0x03000140, 0x38
ENEMY = SPRITES + SPR             # sprite slot 1 of Sector 1 room 21
PRIM_STATS_LIT, SEC_STATS_LIT = 0x0800FE8C, 0x0800FE4C   # literals of SpriteUtilTakeDamageFromSprite (vanilla)
ARIA_ANIMS, ARIA_PAGES = 0x08639660, 0x081604A8          # vanilla Aria: Soma's animation list, his graphics pages
AN_HURT, AN_DEATH = 14, 51
PSPRITE_X = 56                    # mf include/constants/sprite.h, enum PrimarySpriteId
PSPRITE_SAVE_PAD, PSPRITE_RECHARGE_BOTH = 31, 42
DEF, HP_NUM, MP_NUM, X_HP_NUM = 11, 3, 4, 1    # src/soma/numbers.h (X_HP_NUM: an X's energy as HP)
SAVE_ROOM, TUBE_ROOM, ROOM21 = 0x0003, 0x0001, 21
# Integration (soma-combat merged with soma-life): his walk now starts one frame after the key and ends with Aria's
# 3.75 px slide, so the 120 frames of LEFT this walk had put him 15 sub-pixels further into room 21, and on the MARS
# bases over the edge of the pit there (measured: x 745, a fall into room 51). 118 frames end within 1 px of the place
# the walk ended before (x 763 against 760 on mars-demo).
TO_ROOM21 = (("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 118), ("none", 40))
# Round 4 (m8-soma-engine-r4.md 4): his speed now goes on through the save room's hatch, so on the frame of the room
# change he also walks his 1.5 px and the walk ends 6 sub-pixels further. Part R's walk (after the recharge pad, from
# in front of the left hatch) then went over the pit's edge on the MARS bases (soma-life-mars: a fall into room 51);
# 117 frames end it where 118 did before. The other walks keep 118 (soma-souls-red's palette timing counts on it).
TO_ROOM21_R = TO_ROOM21[:4] + (("LEFT", 117), ("none", 40))
SIZES = (((8, 8), (16, 16), (32, 32), (64, 64)), ((16, 8), (32, 8), (32, 16), (64, 32)),
         ((8, 16), (8, 32), (16, 32), (32, 64)), ((8, 8),) * 4)


def oam_on_screen(t):
    """Hardware OAM entries that are not hidden and touch the screen: (y, x, tile, palette, w, h)."""
    oam = bytes(t.mem(0x07000000, 128 * 8))
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(oam[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 >> 8) & 3 == 2:
            continue
        w, h = SIZES[a0 >> 14][a1 >> 14]
        y, x = a0 & 0xFF, a1 & 0x1FF
        y -= 256 if y >= 160 else 0
        x -= 512 if x >= 240 else 0
        if y + h <= 0 or x + w <= 0:
            continue
        out.append((y, x, a2 & 0x3FF, a2 >> 12, w, h))
    return out


def sheet(frames, path, cols=6):
    """A contact sheet PNG of (w, h, rgb) frames."""
    if not frames:
        return
    w, h, _ = frames[0]
    rows = (len(frames) + cols - 1) // cols
    W, H = cols * (w + 2), rows * (h + 2)
    buf = bytearray(b"\x40" * (W * H * 3))
    for i, (_, _, rgb) in enumerate(frames):
        ox, oy = (i % cols) * (w + 2), (i // cols) * (h + 2)
        for y in range(h):
            buf[((oy + y) * W + ox) * 3:((oy + y) * W + ox + w) * 3] = rgb[y * w * 3:(y + 1) * w * 3]
    raw = b"".join(b"\x00" + bytes(buf[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(k, d):
        return struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def crop(px, x0, y0, w, h, k=2):
    W, H, rgb = px
    out = bytearray()
    for y in range(h * k):
        sy = min(max(y0 + y // k, 0), H - 1)
        for x in range(w * k):
            sx = min(max(x0 + x // k, 0), W - 1)
            out += rgb[(sy * W + sx) * 3:(sy * W + sx) * 3 + 3]
    return w * k, h * k, bytes(out)


def flat_outside(px, rects):
    """Every pixel outside the rectangles (x0, y0, x1, y1) has one colour."""
    w, h, rgb = px
    colour = None
    for y in range(h):
        cuts = sorted((max(a, 0), min(c, w)) for a, b, c, d in rects if b <= y < d)
        x = 0
        for a, c in cuts + [(w, w)]:
            if a > x:
                seg = rgb[(y * w + x) * 3:(y * w + a) * 3]
                if colour is None:
                    colour = seg[:3]
                if seg != colour * (a - x):
                    return False
            x = max(x, c)
    return True


def runs(seq):
    """[(value, how many frames in a row)] of a per-frame sequence."""
    out = []
    for v in seq:
        if out and out[-1][0] == v:
            out[-1][1] += 1
        else:
            out.append([v, 1])
    return [tuple(x) for x in out]


class Play:
    """One tracer session on the hero image: New as a hero, the probe's hand-overs, the walk to room 21."""

    def __init__(self, img, out, sub):
        self.t = F.tracer(img, out, sub)
        self.delta = layout.load().aria_delta
        self.pages = {}

    def new(self, soma=True):
        t = self.t
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        t.clear_trace()
        F.wait_screen(t)
        F.key(t, "A")
        F.key(t, "A")
        if soma:
            F.key(t, "DOWN")
        t.keys("A")
        aid = F.catch_entry(t, 40)
        t.keys("none")
        return aid

    def wait_aria(self):
        self.t.until(600, F.A_GS, 8, "==", 4)
        self.t.run(20)

    def put_record(self, block, hp, mp):
        t = self.t
        rec = V.soma_record(block, hp, mp)
        for i in range(0, len(rec), 4):
            t.write(V.HBUF + i, 32, int.from_bytes(rec[i:i + 4], "little"))
        ok, box = F.probe(t, V.CMD_HERO_WRITE, V.SOMA)
        return rec if ok and box[4] == 1 else None

    def exit_to(self, to):
        t = self.t
        for i, a in enumerate((V.NO_HERO, to & 0xFF, to >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, V.CMD_HERO_EXIT)
        return F.catch_entry(t, 60)

    def fusion_lit(self, maxf=600):
        t = self.t
        for _ in range(maxf):
            t.run(1)
            if t.read(F.F_MODE, 16) == 1 and F.frame_class(t.pixels())[0] != "black":
                t.run(30)
                return True
        return False

    def keys(self, seq):
        for k, n in seq:
            self.t.keys(k)
            self.t.run(n)
        self.t.keys("none")

    def sprites(self):
        m = bytes(self.t.mem(SPRITES, 24 * SPR))
        out = []
        for i in range(24):
            s = m[i * SPR:(i + 1) * SPR]
            if s[0] & 1:
                out.append({"slot": i, "id": s[0x1D], "y": s[2] | s[3] << 8, "x": s[4] | s[5] << 8,
                            "health": s[0x14] | s[0x15] << 8, "pose": s[0x24], "collision": s[0x25],
                            "secondary": bool(s[0x34] & 0x80)})
        return out

    def table_damages(self):
        """Fusion's own damage figures of the live sprites, from its stat tables in the ROM (mf sprite_data.h:
        primary entries are 7 halfwords, secondary 4; the damage is the second)."""
        t = self.t
        prim, sec = t.read(PRIM_STATS_LIT, 32), t.read(SEC_STATS_LIT, 32)
        return sorted(set(t.read((sec + s["id"] * 8 if s["secondary"] else prim + s["id"] * 14) + 2, 16)
                          for s in self.sprites()))

    def life(self):
        b = bytes(self.t.mem(LIFE, 0x2C))
        return {"lastRaw": b[2] | b[3] << 8, "lastCost": b[4] | b[5] << 8, "hits": b[6], "refills": b[7],
                "hpGain": b[8] | b[9] << 8, "mpGain": b[10] | b[11] << 8, "kitInit": b[0x12], "kitStores": b[0x13],
                "dead": b[0x28]}

    def enemy_onto_hero(self):
        t = self.t
        t.write(ENEMY + 4, 16, t.read(F_X, 16))
        t.write(ENEMY + 2, 16, t.read(F_Y, 16) + 1)

    def aria_anim(self, n):
        """Aria's animation list entry n as [(frame, duration)], read from the Aria half of the image."""
        t = self.t
        p = t.read(ARIA_ANIMS + self.delta + 4 * n, 32)
        cnt = t.read(p, 16)
        m = bytes(t.mem(p + 4, 4 * cnt))
        return [(m[4 * e], m[4 * e + 1]) for e in range(cnt)]

    def cell_ok(self, frames):
        """His 64 x 64 cell in Fusion's OBJ VRAM equals Aria's page data for one of `frames` (the frame drawn, or the
        one before it while the VBlank copy is pending). Returns the list of (row, column) tiles that differ from the
        best candidate."""
        t = self.t
        got = [bytes(t.mem(0x06010000 + (32 * r if r < 4 else 8 + 32 * (r - 4)) * 32, 0x100)) for r in range(8)]
        best = None
        for n in frames:
            if n >> 2 not in self.pages:
                self.pages[n >> 2] = bytes(t.mem(ARIA_PAGES + self.delta + (n >> 2) * 0x2004 + 4, 0x2000))
            pg, base = self.pages[n >> 2], (n & 1) * 0x100 + ((n >> 1) & 1) * 0x1000
            diff = [(r, c) for r in range(8) for c in range(8)
                    if pg[base + r * 0x200 + c * 32: base + r * 0x200 + c * 32 + 32] != got[r][c * 32:c * 32 + 32]]
            if best is None or len(diff) < len(best):
                best = diff
        return best


def death_watch(p, out, tag, maxf=320):
    """From now to Fusion's game mode 8, every frame: what is drawn and where. For Soma's death."""
    t = p.t
    rows, shots = [], []
    prev = t.read(ANIM + 3, 8)
    for f in range(maxf):
        t.run(1)
        mode = t.read(F.F_MODE, 16)
        if mode == 8:
            break
        fr = t.read(ANIM + 3, 8)
        px = t.pixels()
        ents = oam_on_screen(t)
        row = {"f": f, "pose": t.read(POSE, 8), "frame": fr, "x": t.read(F_X, 16), "y": t.read(F_Y, 16),
               "cell_diff": p.cell_ok({fr, prev}), "bg_off": (t.read(0x04000000, 16) & 0x0F00) == 0,
               "objects": [e[2:] for e in ents]}
        prev = fr
        if row["bg_off"]:
            row["flat_outside"] = flat_outside(px, [(e[1], e[0], e[1] + e[4], e[0] + e[5]) for e in ents])
        rows.append(row)
        if f % 8 == 0:
            shots.append(px)
    sheet(shots, os.path.join(out, tag + "-death-sheet.png"))
    return rows, f


def session_h(img, info, out, res, want, S):
    p = Play(img, out, "tmp-h")
    t = p.t
    h = {}
    try:
        p.new()
        p.wait_aria()
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(block, 300, 20) is not None, "H: the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "H: no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA_ON, 8) == 1, "H: not Soma in room 21 (room %d)",
             t.read(F.F_ROOM, 8))
        hurt_list, death_list = p.aria_anim(AN_HURT), p.aria_anim(AN_DEATH)
        h["aria_hurt_list"], h["aria_death_list"] = hurt_list, death_list
        e0 = bytes(t.mem(G_EQ, 16))
        table = p.table_damages()
        # H1
        p.enemy_onto_hero()
        rows, crops, eq_same, hit_at = [], [], True, None
        for f in range(90):
            t.run(1)
            p.enemy_onto_hero()
            a = bytes(t.mem(ANIM, 4))
            rows.append({"hits": t.read(LIFE + 6, 8), "hp": t.read(SOMA_HP, 16), "anim": a[0], "frame": a[3],
                         "x": t.read(F_X, 16), "inv": t.read(INVINC, 8), "knock": t.read(SOMA_KNOCK, 8)})
            eq_same = eq_same and bytes(t.mem(G_EQ, 16)) == e0
            if f % 3 == 0 and f < 54:
                body = [e for e in oam_on_screen(t) if e[2] == 0 and e[4] == 64]
                if body:
                    crops.append(crop(t.pixels(), body[0][1] - 24, body[0][0] - 8, 112, 80))
            if rows[-1]["hits"] and hit_at is None:
                hit_at = f
                table = sorted(set(table) | set(p.table_damages()))
            if hit_at is not None and f >= hit_at + 40:
                break
        sheet(crops, os.path.join(out, "H1-hurt-sheet.png"))
        first = next((i for i, r in enumerate(rows) if r["hits"] == 1), None)
        figures = sorted(set(d * m for d in table for m in (1, 2)))
        h["table_damages"] = table
        want(first is not None, "H1: the sprite never hit him")
        if first is not None:
            raw1 = t.read(LIFE + 2, 16) if rows[-1]["hits"] == 1 else None
            cost1 = 300 - rows[first]["hp"]
            hurt = [r for r in rows[first:] if r["anim"] == AN_HURT]
            drawn = runs(r["frame"] for r in hurt)
            h["H1"] = {"cost": cost1, "raw": raw1, "frames_drawn": drawn, "x": sorted(set(r["x"] for r in hurt)),
                       "invincibility_first": rows[first]["inv"], "flinch_frames": len(hurt),
                       "second_hit_after": next((i - first for i, r in enumerate(rows) if r["hits"] == 2), None)}
            want(raw1 is None or raw1 in figures, "H1: the damage %r is not a figure of Fusion's stat table %r", raw1,
                 figures)
            want(any(cost1 == R.cost_here(t, d, DEF) for d in figures), "H1: his HP dropped by %d, not Aria's rule on a "
                 "table figure %r", cost1, figures)
            want(eq_same, "H1: Samus's gEquipment changed while he was hit")
            # Aria holds the animation one frame past its listed 26 (session A measures 27 frames of it), on its
            # last frame; so does he.
            want([x[0] for x in drawn] == [x[0] for x in hurt_list] and drawn[:-1] == [tuple(x) for x in hurt_list[:-1]]
                 and drawn[-1][1] in (hurt_list[-1][1], hurt_list[-1][1] + 1),
                 "H1: hurt frames drawn %r, Aria's hurt animation is %r", drawn, hurt_list)
            want(len(h["H1"]["x"]) == 1, "H1: he was moved by the hit (x %r); Aria does not move him", h["H1"]["x"])
            want(0 < rows[first]["inv"] <= 50, "H1: invincibility %r frames at the hit (Aria: at most 50)",
                 rows[first]["inv"])
        # H2: the same sprite, Samus kitted and wounded
        t.write(SOMA_HP, 16, 300)
        t.write(G_EQ, 16, 20)
        t.write(DRAIN_MARK, 16, 20)             # m8-soma-mode.md 58: this poke is not a sprite's drain (life.c)
        t.write(G_EQ + 0x0C, 8, e0[0x0C] | 0x30)
        e1 = bytes(t.mem(G_EQ, 16))
        n0 = t.read(LIFE + 6, 8)
        for f in range(150):
            t.run(1)
            p.enemy_onto_hero()
            if t.read(LIFE + 6, 8) > n0:
                break
        lf = p.life()
        figures = sorted(set(figures) | set(d * m for d in p.table_damages() for m in (1, 2)))
        h["H2"] = {"raw": lf["lastRaw"], "cost": lf["lastCost"], "hp": t.read(SOMA_HP, 16),
                   "equipment": bytes(t.mem(G_EQ, 16)).hex(), "poked": e1.hex()}
        want(lf["hits"] > n0, "H2: no second hit")
        want(lf["lastRaw"] in figures, "H2: with Samus in the Varia and Gravity suits and 20 energy the damage is %d, "
             "not a figure of Fusion's table %r (her suits or her energy decided it)", lf["lastRaw"], figures)
        want(lf["lastCost"] == R.cost_here(t, lf["lastRaw"], DEF) and h["H2"]["hp"] == 300 - lf["lastCost"],
             "H2: cost %r for damage %r, HP %r", lf["lastCost"], lf["lastRaw"], h["H2"]["hp"])
        want(bytes(t.mem(G_EQ, 16)) == e1, "H2: Samus's gEquipment changed (energy and suits must stay hers)")
        # H3: the death
        t.write(G_EQ, 16, int.from_bytes(e0[0:2], "little"))
        t.write(DRAIN_MARK, 16, int.from_bytes(e0[0:2], "little"))
        t.write(G_EQ + 0x0C, 8, e0[0x0C])
        # Integration (soma-combat merged): he is killed in the middle of a swing, so that a blade left drawn through
        # the death would be caught below as a third object. The timing is the check's own: the sprite is held off
        # until Fusion's invincibility timer has run out, B starts a swing, the timer is written to 10 frames and the
        # sprite put back on him, so the hit lands about 10 frames into the Knife's 27.
        t.write(SOMA_HP, 16, 1)
        attack_before = 0
        for f in range(80):
            t.write(ENEMY + 4, 16, (t.read(F_X, 16) + 400) & 0xFFFF)
            t.run(1)
            if t.read(INVINC, 8) == 0 and t.read(SOMA + 0x1A, 8) == 0 and t.read(SOMA_KNOCK, 8) == 0:
                break
        t.keys("B")
        t.write(INVINC, 8, 10)
        for f in range(150):
            if f == 4:
                t.keys("none")
            attack_before = t.read(SOMA + 0x1A, 8)
            t.run(1)
            p.enemy_onto_hero()
            if t.read(LIFE + 0x28, 8):
                break
        t.keys("none")
        want(t.read(LIFE + 0x28, 8) == 1 and t.read(POSE, 8) == 0x3E, "H3: the hit at HP 1 did not start his death")
        want(2 <= attack_before <= 20, "H3: he was not in the middle of a swing when he was killed (swing clock %d: "
             "the check's own timing)", attack_before)
        x0, y0 = t.read(F_X, 16), t.read(F_Y, 16)
        t.shot(os.path.join(out, "H3-first.png"))
        rows, n = death_watch(p, out, "H3")
        drawn = runs(r["frame"] for r in rows)
        expect = [(fr, 2 * d) for fr, d in death_list]
        h["H3"] = {"frames_to_mode8": n, "frames_drawn": drawn, "aria_death_x2": expect,
                   "swing_clock_when_killed": attack_before,
                   "cell_bad_frames": [r["f"] for r in rows if r["cell_diff"]][:10],
                   "first_cell_diff": next((r["cell_diff"] for r in rows if r["cell_diff"]), None),
                   "moved": sorted(set((r["x"], r["y"]) for r in rows) - {(x0, y0)})[:4],
                   "bg_off_frames": sum(1 for r in rows if r["bg_off"]),
                   "bad_objects": next((r["objects"] for r in rows if r["bg_off"] and
                                        sorted(o[0] for o in r["objects"]) != [0, 8]), None),
                   "not_flat": [r["f"] for r in rows if r["bg_off"] and not r.get("flat_outside")][:10]}
        want(t.read(F.F_MODE, 16) == 8, "H3: game mode 8 never came (%d frames)", n)
        want(200 <= n <= 260, "H3: %d frames from the hit to game mode 8 (Fusion's sequence: about 229)", n)
        want(len(drawn) == len(expect) and [x[0] for x in drawn] == [x[0] for x in expect]
             and abs(drawn[0][1] - expect[0][1]) <= 1 and drawn[1:-1] == expect[1:-1],
             "H3: frames drawn %r; Aria's death animation at the speed Aria shows it is %r", drawn, expect)
        want(not h["H3"]["cell_bad_frames"], "H3: a tile in his cell is not his (frames %r, tiles %r)",
             h["H3"]["cell_bad_frames"], h["H3"]["first_cell_diff"])
        want(not h["H3"]["moved"], "H3: he moved during his death: %r from %r", h["H3"]["moved"], (x0, y0))
        want(h["H3"]["bg_off_frames"] > 100 and h["H3"]["bad_objects"] is None,
             "H3: objects on the black or white screen are not just his two parts: %r", h["H3"]["bad_objects"])
        want(not h["H3"]["not_flat"], "H3: pixels outside his two parts are not one colour on frames %r",
             h["H3"]["not_flat"])
        aid = F.catch_entry(t, 120)
        h["H3"]["restore_entry"] = aid
        want(aid is not None, "H3: no entry after game mode 8 (the kernel's restore)")
        path = os.path.join(out, "trace-h.csv")
        t.save_trace(path)
        own = T.classify(T.read_trace(path), T.writers(info), S, reads=t.reads())
        h["save_chip"] = {k: own.get(k) for k in ("stores", "violations", "ok")}
        want(own.get("ok"), "H: save-chip ownership: %r", h["save_chip"])
    finally:
        t.close()
    res["H"] = h
    return h


def absorb_all(p, hero_hp, hero_mp, out, tag, before=None):
    """Make the room's sprite die into X parasites (Fusion's own death and X code), bring each to the hero, and list
    what each gave: [(collision type, d first figure, d second figure)]. hero_hp/hero_mp read the two figures."""
    t = p.t
    t.write(ENEMY + 0x14, 16, 0)
    t.write(ENEMY + 0x24, 8, 0x57)          # SPRITE_POSE_DYING_INIT, as ProjecileDealDamage leaves a killed sprite
    for _ in range(120):
        t.run(1)
        xs = [s for s in p.sprites() if s["id"] == PSPRITE_X]
        if xs and all(s["pose"] in (0x5C, 0x5D) for s in xs):
            break
    got = []
    for k in range(4):
        xs = [s for s in p.sprites() if s["id"] == PSPRITE_X and s["pose"] in (0x5C, 0x5D)]
        if not xs:
            break
        if before:
            before(k)
        a = SPRITES + xs[0]["slot"] * SPR
        h0, m0 = hero_hp(), hero_mp()
        for _ in range(120):
            t.write(a + 4, 16, t.read(F_X, 16))
            t.write(a + 2, 16, t.read(F_Y, 16) - 60)
            t.run(1)
            if (hero_hp(), hero_mp()) != (h0, m0) or t.read(a + 0x24, 8) not in (0x5C, 0x5D):
                break
        t.run(4)
        got.append((xs[0]["collision"], hero_hp() - h0, hero_mp() - m0))
        if k == 0:
            t.shot(os.path.join(out, tag + "-x-absorbed.png"))
        t.run(60)
    return got


def session_r(img, info, out, res, want, S):
    p = Play(img, out, "tmp-r")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        block = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        maxhp, maxmp = (int.from_bytes(block[o:o + 2], "little") for o in (0x22, 0x24))
        rec0 = p.put_record(block, 100, 10)
        want(rec0 is not None, "R: the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "R: no lit Fusion frame")
        e0 = bytes(t.mem(G_EQ, 16))
        r["maxima"] = [maxhp, maxmp]
        # A recharge pad. No recharge room was located from an arrival, so the save pad of this room is turned into
        # an energy-and-ammunition recharge pad by rewriting its sprite id: the pad's own AI (Fusion's code) then runs
        # under the save pad's picture, with Samus's pad poses on her code and the refill steps through the hooks.
        pad = next((x for x in p.sprites() if x["id"] == PSPRITE_SAVE_PAD), None)
        want(pad is not None, "R: no save pad in the save room: %r", p.sprites())
        if pad is not None:
            a = SPRITES + pad["slot"] * SPR
            t.write(a + 0x1D, 8, PSPRITE_RECHARGE_BOTH)
            t.write(a + 0x24, 8, 0)
            # Lane B (m8-soma-bosses.md 3): a pad takes Soma only when he stops on it, so he walks RIGHT to the
            # pad's middle and stops there (before, 60 frames of RIGHT walked him onto it and the pad took him).
            p.keys((("none", 40),))
            t.keys("RIGHT")
            for _ in range(60):
                if t.read(F_X, 16) >= pad["x"] - 8:
                    break
                t.run(1)
            t.keys("none")
            p.keys((("none", 30), ("A", 10), ("RIGHT+A", 3), ("A", 5), ("none", 10)))
            poses, eq_same, seen = set(), True, []
            for f in range(240):
                t.run(1)
                poses.add(t.read(POSE, 8))
                eq_same = eq_same and bytes(t.mem(G_EQ, 16)) == e0
                v = (t.read(SOMA_HP, 16), t.read(SOMA_MP, 16))
                if not seen or seen[-1] != v:
                    seen.append(v)
                if v == (maxhp, maxmp) and f > 30:
                    break
            t.shot(os.path.join(out, "R-recharged.png"))
            r["pad"] = {"steps": seen, "samus_poses": sorted(poses), "refill_calls": p.life()["refills"]}
            want(seen and seen[-1] == (maxhp, maxmp), "R: the recharge pad left him at %r, his maxima are %r",
                 seen[-1] if seen else None, (maxhp, maxmp))
            want(0x38 in poses, "R: Fusion's being-recharged pose never ran (poses %r)", sorted(poses))
            want(all(b[0] - a_[0] in (0, 10 * HP_NUM) or b[0] == maxhp for a_, b in zip(seen, seen[1:]))
                 and all(b[1] - a_[1] in (0, 10 * MP_NUM) or b[1] == maxmp for a_, b in zip(seen, seen[1:])),
                 "R: the pad's steps are not the rule's (10 energy or 10 missiles a step): %r", seen)
            want(eq_same, "R: Samus's gEquipment changed on the recharge pad")
            for _ in range(12):             # Fusion holds the hero until the pad's sequence is over (and A)
                if t.read(0x03001348, 8) == 0 and t.read(SOMA + 0x26, 8) == 0:   # gPreventMovementTimer, his ride
                    break
                p.keys((("none", 30), ("A", 4), ("none", 6)))
            t.keys("LEFT")                  # back to where the arrival put him, in front of the left hatch
            for _ in range(200):
                t.run(1)
                if t.read(F_X, 16) <= 300:
                    break
            t.keys("none")
            t.run(10)
            r["pad"]["walked_off_to_x"] = t.read(F_X, 16)
            t.write(SOMA_HP, 16, 100)
            t.write(SOMA_MP, 16, 10)
        p.keys(TO_ROOM21_R)
        want(t.read(F.F_ROOM, 8) == ROOM21, "R: not in room 21 after the pad (room %d)", t.read(F.F_ROOM, 8))

        def near_cap(k):
            if k == 1:                      # the second X meets a nearly full Soma: the caps
                t.write(SOMA_HP, 16, maxhp - 5)
                t.write(SOMA_MP, 16, maxmp - 3)

        got = absorb_all(p, lambda: t.read(SOMA_HP, 16), lambda: t.read(SOMA_MP, 16), out, "R", near_cap)
        r["absorbed"] = got
        r["mailbox"] = [t.read(BOX + 2, 16), t.read(BOX + 4, 16), t.read(SOMA_HP, 16), t.read(SOMA_MP, 16)]
        want(len(got) >= 1 and any(g[1] or g[2] for g in got[:1]), "R: the X gave him nothing: %r", got)
        want(bytes(t.mem(G_EQ, 16)) == e0, "R: Samus's gEquipment changed when he absorbed an X")
        want(r["mailbox"][0] == r["mailbox"][2] and r["mailbox"][1] == r["mailbox"][3],
             "R: his HUD mailbox does not show his HP and MP: %r", r["mailbox"])
        want(t.read(SOMA_HP, 16) <= maxhp and t.read(SOMA_MP, 16) <= maxmp, "R: a refill went over his maxima")
        if len(got) >= 2:
            want(got[1][1] <= 5 and got[1][2] <= 3 and (got[1][1] == 5 or got[1][2] == 3),
                 "R: the second X, taken 5 HP and 3 MP under his maxima, gave %r", got[1])
        # The kit: a pickup, then the real exit
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "R: no tube room arrival")
        t.keys("RIGHT")                     # a step, so that he moves himself (the kit is read then)
        t.run(8)
        t.keys("none")
        t.run(4)
        t.write(SOMA_HP, 16, 77)
        t.run(2)
        e1 = bytearray(t.mem(G_EQ, 16))
        mis = int.from_bytes(e1[4:6], "little") + 5, int.from_bytes(e1[6:8], "little") + 5
        t.write(G_EQ + 4, 16, mis[0])       # stands in for Fusion's tank code (mf bg_clip.c: both figures + 5)
        t.write(G_EQ + 6, 16, mis[1])
        e2 = bytes(t.mem(G_EQ, 16))
        r["kit_read"] = p.life()["kitInit"]
        t.shot(os.path.join(out, "R-after-pickup.png"))
        r["hud_after_pickup"] = [t.read(BOX, 8), t.read(BOX + 2, 16)]
        want(r["hud_after_pickup"] == [1, 77], "R: the HUD is not his after the pickup: %r", r["hud_after_pickup"])
        t.keys("LEFT")
        aid2 = F.catch_entry(t, 400)
        t.keys("none")
        want(aid2 is not None and aid2 & 0x8000, "R: LEFT into the tube made no crossing (%r)", aid2)
        chip = bytes(t.sram())
        a = S.shared_row(0, True)
        blk = S.unpack_shared(chip[a:a + S.sb_used])
        lo, n = S.slot("fusion", 0, True)
        srec = blk and bytes(blk["records"]["samus"])
        mrec = blk and bytes(blk["records"]["soma"])
        r["exit"] = {"valid": blk and blk["valid"], "active": blk and blk["active"],
                     "samus_missiles": srec and [int.from_bytes(srec[0x14:0x16], "little"),
                                                 int.from_bytes(srec[0x16:0x18], "little")],
                     "soma_hp": mrec and int.from_bytes(mrec[0x2E:0x30], "little"),
                     "slot_has_kit": e2[:0x0D] in chip[lo:lo + n]}
        want(blk and blk["active"] == V.SOMA and blk["valid"]["soma"] and r["exit"]["soma_hp"] == 77,
             "R: his own record after the exit: %r", r["exit"])
        want(blk and blk["valid"]["samus"] and srec[0:2] == bytes([1, 1])
             and srec[4:6] == V.crc16(srec[0x10:0x30]).to_bytes(2, "little")
             and srec[0x10:0x1D] == e2[:0x0D], "R: Samus's record does not hold the kit with what he collected: %r",
             r["exit"])
        want(r["exit"]["slot_has_kit"], "R: Fusion's live slot does not hold her kit with what he collected")
        p.wait_aria()
        # He comes back through another boundary end: her kit in RAM is the one with what he collected (his arrival
        # reads her record, valid now), and he is still himself.
        aid = p.exit_to(V.OTHER_END)
        want(aid == V.OTHER_END and p.fusion_lit(), "R: no arrival at the other boundary end (%r)", aid)
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(4)
        r["return"] = {"kit": bytes(t.mem(G_EQ, 16)).hex(), "her_record_valid_at_arrival": t.read(LIFE + 0x25, 8),
                       "hp": t.read(SOMA_HP, 16), "on": t.read(SOMA_ON, 8), "hud": t.read(BOX, 8)}
        t.shot(os.path.join(out, "R-return.png"))
        want(bytes(t.mem(G_EQ, 16))[:0x0D] == e2[:0x0D] and r["return"]["her_record_valid_at_arrival"] == 1,
             "R: on his return her kit is not the one with what he collected: %r", r["return"])
        want(r["return"]["on"] == 1 and r["return"]["hp"] == 77 and r["return"]["hud"] == 1,
             "R: on his return he is not Soma as he left: %r", r["return"])
        path = os.path.join(out, "trace-r.csv")
        t.save_trace(path)
        own = T.classify(T.read_trace(path), T.writers(info), S, reads=t.reads())
        r["save_chip"] = {k: own.get(k) for k in ("stores", "violations", "ok")}
        want(own.get("ok"), "R: save-chip ownership: %r", r["save_chip"])
    finally:
        t.close()
    res["R"] = r
    return r


def samus_to_room21(p, want, tag):
    t = p.t
    p.new(soma=False)
    want(p.fusion_lit(), "%s: no lit Fusion frame after New with SAMUS", tag)
    p.exit_to(SAVE_ROOM)
    want(p.fusion_lit(), "%s: no save room arrival", tag)
    p.keys(TO_ROOM21[:4])
    t.keys("LEFT")                          # she runs faster than he walks: stop soon after the door
    for _ in range(200):
        t.run(1)
        if t.read(F.F_ROOM, 8) == ROOM21 and t.read(0x03000BE0, 16) == 2:   # gSubGameMode1: playing
            break
    t.keys("none")                          # at the door: further in, a pit leads out of the room on the MARS bases
    t.run(60)
    want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA_ON, 8) == 0, "%s: not Samus in room 21 (room %d)", tag,
         t.read(F.F_ROOM, 8))


def session_y(img, info, out, res, want):
    """Samus herself in the same image and room: what Fusion does for her. Y: the sprite's touch and her death.
    X (a second session): the X parasites."""
    y = {}
    p = Play(img, out, "tmp-y")
    t = p.t
    try:
        samus_to_room21(p, want, "Y")
        en0 = t.read(G_EQ, 16)
        p.enemy_onto_hero()
        for f in range(40):
            t.run(1)
            p.enemy_onto_hero()
            if t.read(G_EQ, 16) != en0:
                break
        y["hit_energy_drop"] = en0 - t.read(G_EQ, 16)
        y["suit_bits"] = t.read(G_EQ + 0x0C, 8) & 0x30
        t.write(G_EQ, 16, 1)                # the next touch kills her, as H3 kills him
        n = None
        for f in range(600):
            t.run(1)
            if n is None:
                p.enemy_onto_hero()
                if t.read(POSE, 8) == 0x3E:
                    n = f
            if t.read(F.F_MODE, 16) == 8:
                break
        y["death_frames_to_mode8"] = (f - n - 1) if n is not None else None
    finally:
        t.close()
    p = Play(img, out, "tmp-x")
    t = p.t
    try:
        samus_to_room21(p, want, "X")
        t.write(G_EQ, 16, 40)
        t.write(G_EQ + 4, 16, 3)
        t.write(G_EQ + 0x0B, 8, t.read(G_EQ + 0x0B, 8) | 1)     # a missile launcher, or a green X gives her nothing
        y["absorbed"] = absorb_all(p, lambda: t.read(G_EQ, 16), lambda: t.read(G_EQ + 4, 16), out, "Y")
    finally:
        t.close()
    res["Y"] = y
    return y


def session_a(out, res, want):
    """Aria itself: Soma hit and killed in the castle corridor, his frames read from his OBJ block."""
    img, _ = C.build_variant("soma-life-aria", units="all", cold_boot_arrival="aria:castle-corridor-00-00")
    t = F.tracer(img, out, "tmp-a")
    a = {}
    delta = layout.load().aria_delta
    cache = {}
    HP = 0x0201327A

    def frame_no():
        got = b"".join(bytes(t.mem(x, 0x100)) for x in (0x06017600, 0x06017A00, 0x06017300))
        for n in range(148):
            if n >> 2 not in cache:
                cache[n >> 2] = bytes(t.mem(ARIA_PAGES + delta + (n >> 2) * 0x2004 + 4, 0x2000))
            pg, b = cache[n >> 2], (n & 1) * 0x100 + ((n >> 1) & 1) * 0x1000
            if got == pg[b + 0x200:b + 0x300] + pg[b + 0x400:b + 0x500] + pg[b + 0x800:b + 0x900]:
                return n
        return None

    def anim():
        lst = bytes(t.mem(ARIA_ANIMS + delta, 4 * 64))
        ptr = bytes(t.mem(0x020004E4 + 0x68, 4))
        return next((i for i in range(64) if lst[4 * i:4 * i + 4] == ptr), None)

    def walk_into_hit():
        hp0 = t.read(HP, 16)
        t.keys("RIGHT")
        for _ in range(900):
            t.run(1)
            v = t.read(HP, 16)
            if v < hp0 or v > 0x7FFF:
                break
        t.keys("none")
        return hp0

    try:
        t.until(3000, F.A_GS, 8, "==", 4)
        t.run(60)
        walk_into_hit()
        seq, xs = [], []
        for f in range(40):
            if anim() == AN_HURT:
                seq.append(frame_no())
                xs.append(int.from_bytes(bytes(t.mem(0x020004E4 + 0x40, 4)), "little", signed=True) >> 16)
            t.run(1)
        a["hurt_frames"] = runs(seq[1:])            # the block is copied one frame after the animation changes
        a["hurt_animation_frames"] = len(seq)
        a["hurt_x_px"] = sorted(set(xs))
        t.run(110)
        t.write(HP, 16, 1)
        walk_into_hit()
        seq, shots = [], []
        for f in range(110):
            if anim() == AN_DEATH:
                seq.append(frame_no())
            if f % 6 == 0:
                shots.append(t.pixels())
            t.run(1)
        a["death_frames"] = runs(seq[1:])
        sheet(shots, os.path.join(out, "A-aria-death-sheet.png"))
    finally:
        t.close()
    res["A"] = a
    return a


def soma_life(check="soma-life", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_LIFE_MUTATE", "")
    name = "soma-life" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    try:
        img, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                    test_hooks="hero-probe",
                                    defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None,
                                    **C.base_opts(base))
    except Exception as e:      # noqa: BLE001
        if "hero-probe" in str(e) and "src/samus" in str(e) and "overlaps" in str(e):
            return None, {"skipped": "hero-probe cannot be built beside this src/samus: %s" % e}
        raise
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []
    S = savelayout.load()

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    h = session_h(img, info, out, res, want, S)
    r = session_r(img, info, out, res, want, S)
    y = session_y(img, info, out, res, want)
    # Soma against Samus in the same room (what Fusion itself does for her)
    raws = [x.get("raw") for x in (h.get("H1") or {}, h.get("H2") or {}) if x.get("raw")]
    drop, suited = y.get("hit_energy_drop"), y.get("suit_bits")
    if suited:
        # MARS seeds may give her suits from the start: her loss is then smaller than the hit's own figure, and his
        # is not (the point of H2).
        want(drop and raws and 0 < drop < min(raws), "Y: Samus in a suit lost %r energy to the sprite; the damage "
             "measured for Soma was %r", drop, raws)
    else:
        want(drop and drop in raws, "Y: Samus (no suit) lost %r energy to the sprite; the damage measured for Soma "
             "was %r", drop, raws)
    sam = {c: (de, dm) for c, de, dm in y.get("absorbed", []) if de > 0 or dm > 0}
    first = (r.get("absorbed") or [None])[0]
    want(bool(sam), "Y: Samus absorbed no X: %r", y.get("absorbed"))
    if first and first[0] in sam:
        de, dm = sam[first[0]]
        want((de <= 0 or first[1] == de * X_HP_NUM) and (dm <= 0 or first[2] == dm * MP_NUM),
             "R/Y: an X of collision type %d gave Samus %r and Soma %r (the rule: energy x %d as HP, missiles x %d as "
             "MP)", first[0], (de, dm), first[1:], HP_NUM, MP_NUM)
    elif first:
        res["note"] = "the X types of sessions R and Y differ (not compared): %r, %r" % (first, sam)
    n_soma, n_samus = (h.get("H3") or {}).get("frames_to_mode8"), y.get("death_frames_to_mode8")
    want(n_soma is not None and n_samus is not None and abs(n_soma - n_samus) <= 3,
         "H3/Y: his death takes %r frames to game mode 8, hers %r", n_soma, n_samus)
    if base is None:
        a = session_a(out, res, want)
        want(a.get("hurt_frames") and (h.get("H1") or {}).get("frames_drawn") is not None
             and [x[0] for x in a["hurt_frames"]] == [x[0] for x in h["H1"]["frames_drawn"]]
             and all(abs(p_[1] - q[1]) <= 1 for p_, q in zip(a["hurt_frames"], h["H1"]["frames_drawn"])),
             "A: Aria drew the hurt frames %r, the station %r", a.get("hurt_frames"),
             (h.get("H1") or {}).get("frames_drawn"))
        want(a.get("hurt_animation_frames") == (h.get("H1") or {}).get("flinch_frames"),
             "A: Aria holds its hurt animation %r frames, the station %r", a.get("hurt_animation_frames"),
             (h.get("H1") or {}).get("flinch_frames"))
        want(len(a.get("hurt_x_px", [])) <= 2 and (max(a["hurt_x_px"]) - min(a["hurt_x_px"]) <= 1 if a.get("hurt_x_px")
             else False), "A: Aria moved him while hurt: x %r", a.get("hurt_x_px"))
        ad, sd = a.get("death_frames") or [], (h.get("H3") or {}).get("frames_drawn") or []
        want(len(ad) >= 4 and [x[0] for x in ad[:4]] == [x[0] for x in sd[:4]]
             and all(abs(p_[1] - q[1]) <= 1 for p_, q in zip(ad[:4], sd[:4])),
             "A: Aria drew the death frames %r, the station %r", ad, sd)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-life": soma_life,
          "soma-life-mars": lambda: soma_life("soma-life-mars", "mars"),
          "soma-life-mars-demo": lambda: soma_life("soma-life-mars-demo", "mars-demo")}
