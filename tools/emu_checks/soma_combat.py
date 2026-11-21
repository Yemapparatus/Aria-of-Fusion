"""Soma's fighting on the station against Aria's own (docs/design/m4-soma-combat.md): the swing, the red soul, his MP.

The reference is the game: the same Soma, with the same weapon and soul, does the same presses in the castle (Aria's
own code, room 03-23) and on the station (the Soma unit, Sector 1's tube room) in one tracer session on one image
(front end with the hero question, both hero units, the test unit hero-probe for the hand-overs). What Aria does is
measured first and never written down in the check: every assertion compares the station's frames with the castle's.

soma-combat             vanilla Fusion base        soma-combat-mars-demo   the MARS demo base (skipped without it)
  A  Aria, Knife (the weapon of a new Soma), then Broadsword and Spear (one weapon of the other two classes, put in
     his hands by writing Aria's equipped-weapon byte): per frame of a script of presses, his displacement, the 64
     tiles of his body in OBJ VRAM (which frame is drawn), the blade's OAM entry relative to his body and its first
     tile, the red soul's OAM entry and tiles, its palette row, his MP.
  B  The station, his record carrying that weapon (the unit must take the weapon from the record: the Broadsword and
     the Spear only swing as themselves if it does) and Aria's own red soul byte: the same script, mirrored. For every
     block of the script and every frame of it: the displacement equals Aria's; the body tiles equal Aria's; the blade
     entry (shape, size, offset, first tile's pixels) equals Aria's (Knife); the soul's entry (shape of flight frame by
     frame relative to the throw, pixels, colours) equals Aria's; the MP spent by the throw equals Aria's.
     Blocks: stand and swing; walk into a swing with the direction held (the lead's fault: he kept walking); a second
     press 26, 27 and 28 frames after the first (the earliest next swing); the other direction held through a swing;
     a jump pressed during a swing; a swing crouched, held and let go; UP+B thrown to the left and to the right
     (the same keys in both worlds, so the soul's matrix reads the same); a swing in the air standing and moving and
     the direction let go in the air (these three in the station's save room, compared up to the first landing).
  C  His MP on the station: it comes back at Aria's rate (frames per MP measured in the castle in this session), never
     past his maximum; the number shown is his (the HUD's MP tiles change exactly when his MP does).
  D  Nothing of Samus's: over the whole station visit, with her missiles and power bombs set to marks, through R,
     R+B, SELECT, DOWN in the air, L, UP+B and a change of her missile count behind his back: her gEquipment is byte
     for byte as set, no Fusion projectile slot is ever in use, her weapon highlight byte stays 0, the HUD's OAM has no
     power-bomb counter, and the MP tiles do not change when her missile count does.
  E  With no red soul in his record (the byte written 0) UP+B on the station throws nothing and costs nothing (since
     m8-soma-mode.md 45 it swings his weapon there, as Aria does: soma-faults U); with a soul the unit does not have
     it throws nothing and costs nothing: since round 6 (every red soul built, Red Minotaur, 48, the last) the byte 56,
     one past Aria's last red soul, which combat.c sc_resolve reads as no soul (Red Minotaur, Weretiger, Ukoback and the
     Bat were used until round 6 and lanes O5, O4 and O built them).
  F  Ownership: every chip store of the session from a known writer into its own rows.

Mutations (SOMA_COMBAT_MUTATE, each a build define of the unit; the check must fail):
  walk-on   SC_MUT_WALK_ON: the attack state does not hold him (the old fault): B fails in the walk block.
  missile   SC_MUT_MISSILE: UP+B is Fusion's missile for 5 MP again: B (soul), D and E fail.
  no-regen  SC_MUT_NO_REGEN: no MP comes back: C fails.
  spear-back  SC_MUT_SPEAR_BACK: the spear's matrix is mirrored (it flies butt first, a fault this stage had and its
            first check did not see, because that check compared flip bits and Aria's spear is a rotated sprite): B
            (soul) fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import hashlib
import json
import os

from . import _common as C
from . import frontend_common as F

import layout  # noqa: E402
import savelayout  # noqa: E402
import sram_trace as T  # noqa: E402

GS_IN_GAME = 4
ENT = 0x020004E4                  # Aria's player entity
ARIA_PLAYER = 0x0201325C          # Aria's player block (cvaos ewram.h): +0x0C weapon, +0x0D red soul, +0x20 MP
A_WEAPON, A_RED, A_MP = ARIA_PLAYER + 0x0C, ARIA_PLAYER + 0x0D, ARIA_PLAYER + 0x20
A_WEAPON_INV, A_RED_INV = ARIA_PLAYER + 0x58, ARIA_PLAYER + 0xC0
HBUF = 0x0203E800
CMD_HERO_WRITE, CMD_HERO_EXIT = 9, 11
SOMA, NO_HERO = 1, 5
SOMA_ON, SOMA_X, SOMA_MP = 0x03006000, 0x03006004, 0x03006032
G_EQUIPMENT, SAMUS, PROJ = 0x03001310, 0x03001244, 0x03000960
VRAM_OBJ, OAM, PAL_OBJ = 0x06010000, 0x07000000, 0x05000200
CASTLE, TUBE, SAVE_ROOM = 0x8001, 0x0001, 0x0003   # aria:dance-hall-03-23 (flat, no enemies), fusion:s1-west-tube,
                                                   # fusion:s1-save-room
KNIFE, BROADSWORD, SPEAR = 0, 18, 43
PAYLOAD = 0x1A0
MUTATIONS = {"walk-on": "SC_MUT_WALK_ON", "missile": "SC_MUT_MISSILE", "no-regen": "SC_MUT_NO_REGEN",
             "spear-back": "SC_MUT_SPEAR_BACK"}


def crc16(b):
    c = 0xFFFF
    for x in b:
        c ^= x << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return c


def soma_record(block, engine=0xA0):
    p = bytearray(block[:0x190]) + bytes(0x10)
    c = crc16(p)
    return bytes([2, 1]) + PAYLOAD.to_bytes(2, "little") + c.to_bytes(2, "little") + bytes([engine]) + bytes(9) + bytes(p)


SOUL_PRESS = 32                # the frame of the soul blocks on which UP+B goes down
AIR_BLOCKS = ("air", "air-moving", "air-let-go")   # run on the station in a room with headroom (the tube room has none)


def script(d, o, full=True, only=None):
    """The presses, as (block, [(keys, frames), ...]). d is the way he walks, o the other way. Every block starts at
    rest; frame 0 of a block is its first frame. only: a tuple of block names to keep."""
    s = [("stand", [("B", 2), (None, 58)]),
         ("walk", [(d, 20), (d + "+B", 2), (d, 40), (None, 24)])]
    if not full:
        return s + [("crouch", [("DOWN", 24), ("DOWN+B", 2), ("DOWN", 56), (None, 30)])]
    for n in (26, 27, 28):
        s.append(("again%d" % n, [("B", 2), (None, n - 2), ("B", 2), (None, 60)]))
    s += [("turn", [("B", 2), (o, 34), (None, 30), (d, 24), (None, 20)]),
          ("jump-in-swing", [("B", 2), (None, 6), ("A", 4), (None, 50)]),
          ("crouch", [("DOWN", 24), ("DOWN+B", 2), ("DOWN", 56), (None, 30)]),
          ("crouch-let-go", [("DOWN", 24), ("DOWN+B", 2), (None, 60)]),
          ("soul", [("LEFT", 2), (None, 30), ("UP+B", 2), (None, 78)]),          # thrown to the left in both worlds
          ("soul-right", [("RIGHT", 2), (None, 30), ("UP+B", 2), (None, 78)]),   # and to the right
          ("air", [("A", 10), ("A+B", 2), ("A", 20), (None, 50)]),
          ("air-moving", [(d + "+A", 10), (d + "+A+B", 2), (d + "+A", 14), (None, 50)]),
          ("air-let-go", [(d + "+A", 10), ("A", 24), (None, 40)])]      # no swing: the direction let go in the air
    return [b for b in s if (b[0] in only if only else b[0] not in AIR_BLOCKS)] if only is not None else s


def oam_entries(raw):
    """The OAM entries shown. A rotated entry (attribute 0 bit 8) carries its matrix (pa, pb, pc, pd, signed 8.8) and
    whether it is double-sized; its flip bits are part of the matrix number and mean nothing."""
    out = []
    for i in range(128):
        a0, a1, a2 = (raw[i * 8 + k] | raw[i * 8 + k + 1] << 8 for k in (0, 2, 4))
        if (a0 & 0x300) == 0x200:
            continue
        x, y = a1 & 0x1FF, a0 & 0xFF
        e = {"tile": a2 & 0x3FF, "pal": a2 >> 12, "shape": a0 >> 14, "size": a1 >> 14,
             "hflip": (a1 >> 12) & 1, "x": x - 512 if x >= 256 else x, "y": y - 256 if y >= 192 else y}
        if a0 & 0x100:
            m = (a1 >> 9) & 31
            v = [raw[(m * 4 + j) * 8 + 6] | raw[(m * 4 + j) * 8 + 7] << 8 for j in range(4)]
            e["matrix"] = tuple(q - 65536 if q >= 32768 else q for q in v)
            e["double"] = bool(a0 & 0x200)
            e["hflip"] = 0
        out.append(e)
    return out


WIDTH = {(0, 0): 8, (0, 1): 16, (0, 2): 32, (0, 3): 64, (1, 0): 16, (1, 1): 32, (1, 2): 32, (1, 3): 64,
         (2, 0): 8, (2, 1): 8, (2, 2): 16, (2, 3): 32}


def strip(e, t):
    """A 32 x 32 entry whose first and last tile rows are empty in VRAM is the same picture as a 32 x 16 entry of its
    two middle rows 8 px lower (Aria draws the spear as the former, the unit as the latter): returned as the latter.
    Any other entry is returned unchanged."""
    if (e["shape"], e["size"]) != (0, 2):
        return e
    rows = [bytes(t.mem(VRAM_OBJ + (e["tile"] + 32 * r) * 32, 4 * 32)) for r in range(4)]
    if any(rows[0]) or any(rows[3]):
        return e
    return dict(e, shape=1, size=2, tile=e["tile"] + 32, y=e["y"] + 8)


def rel(e, body, left, t):
    """An OAM entry as its place relative to his body's first part, turned so that he faces left (Aria's own
    drawing), with the pixels it shows; the body's parts are 64 px wide."""
    if "matrix" in e:
        # A rotated entry: its centre relative to his body (not turned: the soul blocks face the same way in both
        # worlds), its matrix and its pixels, so that Aria's 32 x 32 cell and the unit's double-sized two middle rows
        # of it read the same.
        k = 2 if e["double"] else 1
        box_w = WIDTH[(e["shape"], e["size"])] * k
        box_h = {(0, 2): 32, (1, 2): 16}[(e["shape"], e["size"])] * k
        q = strip(e, t)
        px = b"".join(bytes(t.mem(VRAM_OBJ + (q["tile"] + 32 * r) * 32, 128)) for r in range(2))
        return ("rotated", e["x"] + box_w // 2 - body["x"], e["y"] + box_h // 2 - body["y"], e["matrix"],
                (q["shape"], q["size"]), hashlib.sha1(px).hexdigest()[:12])
    e = strip(e, t)
    w = WIDTH[(e["shape"], e["size"])]
    h = {(0, 1): 2, (0, 2): 4, (1, 2): 2}.get((e["shape"], e["size"]), 1)
    dx = e["x"] - body["x"]
    if not left:
        dx = 64 - dx - w
    px = b"".join(bytes(t.mem(VRAM_OBJ + (e["tile"] + 32 * r) * 32, w * 4)) for r in range(h))
    return (e["shape"], e["size"], dx, e["y"] - body["y"], e["hflip"] ^ (0 if left else 1),
            hashlib.sha1(px).hexdigest()[:12])


def frame_row(t, world):
    """One frame's facts in either world."""
    oam = oam_entries(t.mem(OAM, 1024))
    if world == "aria":
        e = t.mem(ENT, 0x84)
        x = int.from_bytes(e[0x40:0x44], "little", signed=True) / 65536.0
        body = [o for o in oam if o["tile"] == 0x390]
        blk = b"".join(bytes(t.mem(VRAM_OBJ + (0x390 + 32 * r) * 32, 16 * 32)) for r in range(4))
        other = [o for o in oam if 0x280 <= o["tile"] < 0x390]
        mp = t.read(A_MP, 16)
        anim = e[0x6D]
        air = not (e[0x13] & 0x08)      # entity state flags, byte 3 bit 3: on the ground (diamondsoul aos-kb, DSVEdit)
    else:
        x = int.from_bytes(t.mem(SOMA_X, 4), "little", signed=True) / 1024.0
        body = [o for o in oam if o["tile"] == 0 and o["shape"] == 1 and o["size"] == 3]
        blk = b"".join(bytes(t.mem(VRAM_OBJ + (32 * r) * 32, 16 * 32)) for r in range(4))
        # everything of the hero's that is not his body, the HUD (tiles 0x50-0x7F, 0xC5-0xC6, 0xDC) or a room sprite
        other = [o for o in oam if (0x10 <= o["tile"] < 0x40 or 0x80 <= o["tile"] < 0xC0) and o["pal"] in (1, 2)]
        mp = t.read(SOMA_MP, 16)
        anim = t.read(0x03006070, 8)
        air = not t.read(0x03006002, 8)
    b = body[0] if body else None
    left = bool(b["hflip"]) if b else True      # his drawing faces right in both worlds; hflip set = facing left
    row = {"x": x, "body": hashlib.sha1(blk).hexdigest()[:12], "mp": mp, "anim": anim, "left": left, "air": air,
           "other": sorted(rel(o, b, left, t) for o in other) if b else None}
    if other:       # the 15 colours of the palette row the first of them is drawn with
        row["pal"] = hashlib.sha1(bytes(t.mem(PAL_OBJ + 32 * other[0]["pal"] + 2, 30))).hexdigest()[:12]
    return row


def run_script(t, world, sc, shots=None, out=None, tag=""):
    """Run the script; {block: [row per frame]}. Displacement is per frame, forward positive."""
    res = {}
    for name, steps in sc:
        t.keys("none")
        t.run(40)
        if name.startswith("soul"):     # full MP first: none comes back during the block, the cost reads exactly
            if world == "aria":
                t.write(A_MP, 16, t.read(ARIA_PLAYER + 0x24, 16))
            else:
                t.write(SOMA_MP, 16, t.read(0x0300612A, 16))
            t.run(2)
        rows, px = [], None
        f = 0
        for keys, n in steps:
            t.keys(keys or "none")
            for _ in range(n):
                t.run(1)
                r = frame_row(t, world)
                r["d"] = 0.0 if px is None else r["x"] - px
                px = r["x"]
                rows.append(r)
                if shots and (name, f) in shots:
                    t.shot(os.path.join(out, "%s-%s-%s-%02d.png" % (tag, world, name, f)))
                f += 1
        t.keys("none")
        res[name] = rows
    return res


def compare(a_rows, f_rows, what, problems, body=True, blade=True, sign=-1.0, until=None, body_from=1):
    """Frame by frame: displacement (the two worlds walk opposite ways: sign), body tiles, the other entries.
    until: compare only the frames before this one. body_from: the first frame whose body tiles are compared."""
    bad = {"d": [], "body": [], "other": []}
    if until is not None:
        a_rows, f_rows = a_rows[:until], f_rows[:until]
    for i, (a, f) in enumerate(zip(a_rows, f_rows)):
        if abs(a["d"] * sign - f["d"]) > 0.01:
            bad["d"].append((i, round(a["d"] * sign, 2), round(f["d"], 2)))
        # Frame 0 shows what was drawn before the block's first press took effect: the idle animation, whose phase
        # is whatever the wait before the block left it at in each world.
        if body and i >= body_from and a["body"] != f["body"]:
            bad["body"].append(i)
        if blade and a["other"] != f["other"]:
            bad["other"].append((i, a["other"], f["other"]))
    for k, v in bad.items():
        if v:
            problems.append("%s: %s differs from Aria on %d of %d frames, first %r" % (what, {
                "d": "his displacement", "body": "the frame drawn (body tiles)", "other": "the blade or soul drawn"}[k],
                len(v), len(a_rows), v[:3]))
    return {k: len(v) for k, v in bad.items()}


def soul_track(rows):
    """The thrown soul over a block's frames: (first frame it is drawn, [its entry per frame while it moves],
    [drawn or not per frame from the frame it stops moving until it is gone for good])."""
    seen = [r["other"][0] if r["other"] else None for r in rows]
    first = next((i for i, e in enumerate(seen) if e), None)
    if first is None:
        return None, [], []
    flight, i = [seen[first]], first + 1
    while i < len(seen) and seen[i] and seen[i] != seen[i - 1]:
        flight.append(seen[i])
        i += 1
    last = max(j for j, e in enumerate(seen) if e)
    return first, flight, [bool(e) for e in seen[i:last + 2]]


def soma_combat(check="soma-combat", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_COMBAT_MUTATE", "")
    if mut and mut not in MUTATIONS:
        raise ValueError("SOMA_COMBAT_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    name = "soma-combat" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    try:
        img, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                    test_hooks="hero-probe", defines={MUTATIONS[mut]: 1} if mut else None,
                                    **C.base_opts(base))
    except Exception as e:      # noqa: BLE001
        if "hero-probe" in str(e) and "src/samus" in str(e) and "overlaps" in str(e):
            return None, {"skipped": "hero-probe cannot be built beside this src/samus: %s" % e}
        raise
    S = savelayout.load()
    res, problems = {"mutation": mut or None}, []
    cmp_res, aria, station_knife = {}, {}, None

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    def exit_to(to):
        for i, a in enumerate((NO_HERO, to & 0xFF, to >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, CMD_HERO_EXIT)
        return F.catch_entry(t, 60)

    def to_castle():
        aid = exit_to(CASTLE)
        t.run(5)
        met, _ = t.until(600, F.A_GS, 8, "==", GS_IN_GAME)
        t.run(60)
        return aid == CASTLE and met

    def samus_marks():
        """D: marks in Samus's kit at every station arrival (as a seed that gives her missiles and power bombs: hers,
        never his); her gEquipment as it then is."""
        t.write(G_EQUIPMENT + 4, 16, 37)
        t.write(G_EQUIPMENT + 6, 16, 50)
        t.write(G_EQUIPMENT + 8, 8, 3)
        t.write(G_EQUIPMENT + 9, 8, 9)
        t.run(2)
        return bytes(t.mem(G_EQUIPMENT, 16))

    def to_station(block, arrival=TUBE, step=True):
        rec = soma_record(bytes(block))
        for i in range(0, len(rec), 4):
            t.write(HBUF + i, 32, int.from_bytes(rec[i:i + 4], "little"))
        ok, box = F.probe(t, CMD_HERO_WRITE, SOMA)
        aid = exit_to(arrival)
        lit = None
        for f in range(400):
            t.run(1)
            if t.read(F.F_MODE, 16) == 1 and F.frame_class(t.pixels())[0] != "black":
                lit = f
                break
        t.run(40)
        if step:
            t.keys("RIGHT")     # away from the tube's mouth (LEFT there is the exit)
            t.run(40)
            t.keys("none")
        t.run(30)
        return ok and box[4] == 1 and aid == arrival and lit is not None and t.read(SOMA_ON, 8) == 1

    t = F.tracer(img, out)
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        t.clear_trace()
        F.wait_screen(t)
        F.key(t, "A")
        F.key(t, "A")
        F.key(t, "DOWN")
        t.keys("A")
        F.catch_entry(t, 40)
        t.keys("none")
        met, _ = t.until(600, F.A_GS, 8, "==", GS_IN_GAME)
        want(met, "Aria never reached play")
        t.run(20)
        res["new_soma"] = {"weapon": t.read(A_WEAPON, 8), "red_soul": t.read(A_RED, 8), "mp": t.read(A_MP, 16)}
        want(to_castle(), "no hand-over to the castle room 03-23")

        # ---- A. Aria's own Soma
        shots = {("walk", 19), ("walk", 24), ("walk", 30), ("walk", 44), ("walk", 52), ("soul", 40), ("soul", 56), ("soul-right", 40),
                 ("crouch", 34), ("air", 18)}
        blocks = {}
        for w in (KNIFE, BROADSWORD, SPEAR):
            # the same place for every weapon: towards the room's right edge (he arrives there), then 30 frames in
            # (not to the edge itself: the room's right door is a crossing)
            t.keys("RIGHT")
            for _ in range(200):
                if t.read(ENT + 0x42, 16) >= 215:
                    break
                t.run(1)
            t.keys("LEFT")
            t.run(12)
            t.keys("none")
            t.run(30)
            want(190 < t.read(ENT + 0x42, 16) < 236 and t.read(F.A_GS, 8) == GS_IN_GAME,
                 "A: Soma is not at the start place before weapon %d (x %d)", w, t.read(ENT + 0x42, 16))
            t.write(A_WEAPON_INV + w, 8, 1)
            t.write(A_WEAPON, 8, w)
            t.run(3)
            # (the Knife's script ends with the throw; give the MP back so every weapon starts alike)
            aria[w] = run_script(t, "aria", script("LEFT", "RIGHT", full=(w == KNIFE), only=None),
                                 shots if w == KNIFE else None, out, "A")
            blocks[w] = bytearray(t.mem(ARIA_PLAYER, 0x190))
        # Aria's MP: what the throw cost (MP was full at the press), and how fast it comes back (frames per MP).
        soul_a = aria[KNIFE]["soul"]
        a_cost = t.read(ARIA_PLAYER + 0x24, 16) - soul_a[SOUL_PRESS]["mp"]
        t.write(A_MP, 16, 20)
        ups, last = [], 20
        for f in range(200):
            t.run(1)
            v = t.read(A_MP, 16)
            if v != last:
                ups.append(f)
                last = v
        a_period = (ups[-1] - ups[0]) // (len(ups) - 1) if len(ups) >= 2 else None
        for w in blocks:
            blocks[w][0x20:0x22] = blocks[w][0x24:0x26]     # every record leaves with full MP
        res["aria"] = {"throw_cost": a_cost, "mp_period": a_period, "mp_ticks": ups,
                       "anims": {str(w): {b: sorted({r["anim"] for r in rows}) for b, rows in aria[w].items()}
                                 for w in aria}}
        want(a_cost and a_cost > 0, "A: Aria's own throw cost no MP (%r): the reference is not a throw", a_cost)
        want(a_period, "A: Aria's MP did not come back in 200 frames (%r)", ups)
        want(any(r["other"] for r in soul_a), "A: Aria drew no soul after UP+B: the reference is not a throw")

        # ---- B. the station, weapon by weapon
        e_mark = None
        samus_bad, proj_seen, whl_seen, pb_oam = [], 0, 0, 0
        for w in (KNIFE, BROADSWORD, SPEAR):
            want(to_station(blocks[w]), "B: no station arrival as Soma with weapon %d", w)
            e_mark = samus_marks()
            st = run_script(t, "fusion", script("RIGHT", "LEFT", full=(w == KNIFE), only=()),
                            shots if w == KNIFE else None, out, "B")
            for b in st:
                # Heavy and thrust weapons: displacement and the frame drawn; their blades are not built (m4 doc).
                # The soul's drawing is compared below (the two rooms stop it at different places).
                # The soul blocks press the same keys in both worlds (no mirror); before the throw he turns in one
                # world and not in the other (he ends the blocks before facing opposite ways), so his drawing is
                # compared from the frame after the press.
                soul = b.startswith("soul")
                cmp_res["%d/%s" % (w, b)] = compare(aria[w][b], st[b], "B weapon %d, %s" % (w, b), problems,
                                                    blade=(w == KNIFE and not soul), sign=1.0 if soul else -1.0,
                                                    body_from=SOUL_PRESS + 1 if soul else 1)
            if w == KNIFE:
                soul_f = st["soul"]
                # The soul on screen: first drawn on the same frame after the press; the same entry (shape, offset
                # from his body, pixels) on every frame both worlds' spears fly; and once stopped (each room stops it
                # where its own floor or wall is) the same blinking and the same number of frames until it is gone.
                res["soul"] = {}
                for blk in ("soul", "soul-right"):
                    fa, ta, sa = soul_track(aria[w][blk])
                    ff, tf, sf = soul_track(st[blk])
                    n = min(len(ta), len(tf))
                    res["soul"][blk] = {"first_drawn": {"aria": fa, "station": ff}, "flight_frames": {
                        "aria": len(ta), "station": len(tf)}, "after_stop": {"aria": len(sa), "station": len(sf)}}
                    want(fa is not None and fa == ff, "B %s: the soul is first drawn on frame %r on the station, %r "
                         "in the castle", blk, ff, fa)
                    want(n >= 10 and ta[:n] == tf[:n], "B %s: the soul in flight differs from Aria's within its "
                         "first %d frames: %r", blk, n, [(i, x, y) for i, (x, y) in enumerate(zip(ta, tf))
                                                         if x != y][:3])
                    want(sa and sa == sf, "B %s: the stopped soul's frames differ: station %r, castle %r", blk, sf,
                         sa)
                    want(all(e[0] == "rotated" for e in ta + tf), "B %s: a soul entry is not a rotated sprite", blk)
                f_cost = t.read(0x0300612A, 16) - soul_f[SOUL_PRESS]["mp"]
                res["station_throw_cost"] = f_cost
                want(f_cost == a_cost, "B: the throw cost %r MP on the station, %r in the castle", f_cost, a_cost)
                pa = {r.get("pal") for r in soul_a if r.get("pal")}
                pf = {r.get("pal") for r in soul_f if r.get("pal")}
                res["soul_colours"] = {"aria": sorted(pa), "station": sorted(pf)}
                want(pa and pa == pf, "B: the soul's colours on the station %r are not Aria's %r", pf, pa)
                station_knife = st
                eq = bytes(t.mem(G_EQUIPMENT, 16))
                if eq != e_mark:
                    samus_bad.append((w, e_mark.hex(), eq.hex()))
                # The swings in the air, in the save room (a whole jump fits there; in the tube room he hits the
                # ceiling after 4 px). Compared from the jump to the frame before either world's landing: the fall
                # itself is not the same in the two worlds (m4-soma-combat.md, not repaired) and the two rooms'
                # ceilings and floors differ.
                want(to_station(blocks[w], SAVE_ROOM, step=False), "B: no save-room arrival as Soma")
                e_mark = samus_marks()
                st2 = run_script(t, "fusion", script("RIGHT", "LEFT", only=AIR_BLOCKS), shots, out, "B")
                station_knife.update(st2)
                for b in st2:
                    ar, fr = aria[w][b], st2[b]
                    press = 10
                    want(ar[press]["air"] and fr[press]["air"], "B %s: not in the air at the press (castle %r, "
                         "station %r)", b, ar[press]["air"], fr[press]["air"])
                    land = next((i for i in range(press + 1, len(ar)) if not ar[i]["air"] or not fr[i]["air"]),
                                len(ar))
                    res.setdefault("air_compared_frames", {})[b] = land
                    want(land >= press + 14, "B %s: only %d frames in the air in both worlds after frame 10", b,
                         land - press)
                    # air-let-go has no swing: it is there for the displacement after the direction is let go in
                    # the air (Aria slides to rest there too); its drawing follows the jump's height, which the two
                    # rooms' ceilings make different.
                    cmp_res["%d/%s" % (w, b)] = compare(ar, fr, "B weapon %d, %s" % (w, b), problems, until=land,
                                                        body=(b != "air-let-go"))
            # D, sampled after each weapon's script
            eq = bytes(t.mem(G_EQUIPMENT, 16))
            if eq != e_mark:
                samus_bad.append((w, e_mark.hex(), eq.hex()))
        t.shot(os.path.join(out, "B-station-end.png"))

        # ---- C. his MP on the station (Spear visit still running): spend, then watch it come back
        t.write(SOMA_MP, 16, 20)
        t.run(2)
        hud0 = bytes(t.mem(VRAM_OBJ + 0x78 * 32, 64))
        ticks, last, hud_changes = [], 20, []
        for f in range(200):
            t.run(1)
            v = t.read(SOMA_MP, 16)
            h = bytes(t.mem(VRAM_OBJ + 0x78 * 32, 64))
            if v != last:
                ticks.append(f)
                last = v
            if h != hud0:
                hud_changes.append(f)
                hud0 = h
        f_period = (ticks[-1] - ticks[0]) // (len(ticks) - 1) if len(ticks) >= 2 else None
        res["station_mp"] = {"ticks": ticks, "period": f_period, "hud_changes": hud_changes}
        want(f_period == a_period, "C: MP comes back every %r frames on the station, every %r in the castle",
             f_period, a_period)
        want(len(hud_changes) == len(ticks) and all(0 <= h - k <= 1 for h, k in zip(hud_changes, ticks)),
             "C: the HUD's MP tiles changed at %r, his MP at %r", hud_changes, ticks)
        maxmp = int.from_bytes(blocks[SPEAR][0x24:0x26], "little")
        t.write(SOMA_MP, 16, maxmp)
        t.run(140)
        want(t.read(SOMA_MP, 16) == maxmp, "C: MP went past his maximum %d (%d)", maxmp, t.read(SOMA_MP, 16))

        # ---- D. Samus's controls do nothing of hers, and her counters never show
        hud_ref = bytes(t.mem(VRAM_OBJ + 0x78 * 32, 64)) + bytes(t.mem(VRAM_OBJ + 0x58 * 32, 64))
        d_rows = []
        for keys, n in (("R", 30), ("R+B", 2), ("R", 30), (None, 20), ("SELECT", 4), (None, 20), ("A", 12),
                        ("DOWN", 10), (None, 40), ("R+DOWN", 6), (None, 20), ("L", 3), (None, 40), ("UP+B", 2),
                        (None, 70)):
            t.keys(keys or "none")
            for _ in range(n):
                t.run(1)
                pr = t.mem(PROJ, 16 * 0x20)
                proj_seen += sum(1 for i in range(16) if pr[i * 0x20] & 1)
                whl_seen += t.read(SAMUS + 8, 8)
                # (round 5, m10-doppelganger.md 10.1: the Doppelganger's mark is one 8 x 8 entry on tile 0x7A at
                # (0x55, 6), not her counter, whose 16 x 16 entry Fusion puts at (0x54, 2) on tile 0x5A)
                pb_oam += sum(1 for o in oam_entries(t.mem(OAM, 1024)) if o["tile"] in (0x5A, 0x5B, 0x7A, 0x7B)
                              and not (o["tile"] == 0x7A and o["shape"] == 0 and o["size"] == 0
                                       and (o["x"], o["y"]) == (0x55, 6)))
            d_rows.append((keys, bytes(t.mem(G_EQUIPMENT, 16)).hex()))
        t.keys("none")
        t.shot(os.path.join(out, "D-after-controls.png"))
        eq = bytes(t.mem(G_EQUIPMENT, 16))
        if eq != e_mark:
            samus_bad.append(("controls", e_mark.hex(), eq.hex()))
        # her missile count changes behind his back: his MP tiles must not follow
        t.write(SOMA_MP, 16, maxmp)
        t.run(3)
        before = bytes(t.mem(VRAM_OBJ + 0x78 * 32, 64))
        t.write(G_EQUIPMENT + 4, 16, 11)
        t.run(6)
        after = bytes(t.mem(VRAM_OBJ + 0x78 * 32, 64))
        t.write(G_EQUIPMENT + 4, 16, 37)
        t.run(2)
        res["samus"] = {"equipment_changes": samus_bad, "projectile_slot_frames": proj_seen,
                        "weapon_highlight_frames": whl_seen, "power_bomb_oam_frames": pb_oam,
                        "mp_tiles_follow_her_missiles": before != after}
        want(not samus_bad, "D: Samus's gEquipment changed while Soma played: %r", samus_bad)
        want(proj_seen == 0, "D: a Fusion projectile slot was in use on %d frame-slots (a beam or missile of hers)",
             proj_seen)
        want(whl_seen == 0, "D: Samus's weapon highlight was set on %d frames", whl_seen)
        want(pb_oam == 0, "D: a power-bomb counter entry was in the HUD's OAM on %d frames", pb_oam)
        want(before == after, "D: his MP tiles changed when Samus's missile count did")

        # ---- E. no soul, and a soul the unit does not have
        e_res = {}
        # round 6 (lane O, m8-soma-souls.md 41.8): every red soul is built (Red Minotaur, 48, the last): the step throws
        # byte 56, one past Aria's last red soul (55), which combat.c sc_resolve reads as no soul (s < 0x38)
        for label, soul in (("none", 0), ("not-built", 56)):
            blk = bytearray(blocks[KNIFE])
            blk[0x0D] = soul
            if soul and soul <= 55:
                blk[0xC0 + soul - 1] = 1
            want(to_station(blk), "E: no station arrival (%s)", label)
            mp1 = t.read(SOMA_MP, 16)
            t.keys("UP+B")
            t.run(2)
            t.keys("none")
            seen = 0
            for _ in range(40):
                t.run(1)
                pr = t.mem(PROJ, 16 * 0x20)
                seen += sum(1 for i in range(16) if pr[i * 0x20] & 1)
                seen += sum(1 for o in oam_entries(t.mem(OAM, 1024)) if 0x80 <= o["tile"] < 0xC0 and o["pal"] == 2)
            mp2 = t.read(SOMA_MP, 16)
            e_res[label] = {"mp_before": mp1, "mp_after": mp2, "things_seen": seen}
            want(mp2 >= mp1 and mp2 - mp1 <= 1 and seen == 0, "E: UP+B with %s soul: MP %d -> %d, %d things drawn or "
                 "fired", label, mp1, mp2, seen)
        res["no_soul"] = e_res

        # ---- F. ownership
        path = os.path.join(out, "trace.csv")
        t.save_trace(path)
        own = T.classify(T.read_trace(path), T.writers(info), S, reads=t.reads())
        res["save_chip"] = {k: own.get(k) for k in ("stores", "violations", "first_violations", "ok")}
        want(own.get("ok"), "F: save-chip ownership: %r", res["save_chip"])
    finally:
        t.close()
    res["compare"] = cmp_res
    with open(os.path.join(out, "frames.json"), "w") as f:      # every frame of both worlds, for reading
        json.dump({"aria": {str(w): v for w, v in aria.items()}, "station_knife": station_knife}, f)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-combat": soma_combat,
          "soma-combat-mars-demo": lambda: soma_combat("soma-combat-mars-demo", "mars-demo")}
