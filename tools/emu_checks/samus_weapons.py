"""Samus's whole arsenal in the castle (docs/design/m4-samus-weapons.md): missiles, bombs, power bombs, the Screw
Attack and the charged shot, each compared with the same weapon used by the same Samus on the station, in the same
image and the same session. Emulator only (mGBA 0.10.5, HLE BIOS, the save-chip tracer).

samus-weapons-mars-demo
    The hero image on the Fusion base mars-demo (the seed gives her every ability), built as `make demo-mars` was
    until stage 4's demo world: the same units and base, with the links of before (crossings/links-statue-loop.json:
    the tube room's tube leads to 03-23) and the default start (the tube room). Integration: the demo's own links
    now put the crossing at Sector 1's elevator and the castle's 00-04 (docs/design/m4-demo-world.md), where this
    script of keys has no room to run; the check keeps the rooms it was measured in, as the adventure checks do.
    Her weapons on the image `make demo-mars` itself are judged by the heroes checks (session W there).
    Session W: FILE 1, NEW, SAMUS. On the station (the tube room), then, after LEFT through the tube, in castle room
    03-23, the same script of keys:
      missile   R held, then B: a missile-type projectile appears the same number of frames after B as on the
                station, of the same type, moving the same distance a frame; the missile count goes down by one in
                both; the highlighted weapon is the missile while R is held.
      charge    B held 90 frames and released: a charged shot and its flare, as on the station.
      bomb      morph (DOWN twice), B: a bomb, its stages on the same frames as on the station, then she is thrown up
                (the bomb jump).
      power     R held and B in the ball: a power bomb, the count down by one; the blast starts the same number of
      bomb      frames after it is laid as Fusion's own (140), lasts as long as Fusion's (within 4 frames), and
                brightens Aria's picture while it lasts; no second blast state is left behind.
      screw     un-morph, run and jump: the Screw Attack pose.
    What is drawn is compared with what the station draws: every tile of every sprite of hers that is not her body,
    read from the hardware OAM and from VRAM, must hold exactly the bytes the station's VRAM holds for the same Fusion
    tile, in a palette row holding exactly the station's colours for the same Fusion row; and the Fusion tiles drawn
    for each weapon in the castle must be tiles the station drew for it. Her arm cannon strips in VRAM (the Screw
    Attack's effect is one) must be the strips Fusion's own graphics record names, in both worlds.
    Then Aria's room-change request takes her to the zombies of castle corridor 00-00, where each weapon must hurt:
    a beam shot, a missile, a bomb's explosion and a power bomb's blast each take an enemy's HP through the unit's
    hit step, and contact in the Screw Attack hurts the enemy while her own hit counter stays still. Aria's frame
    counter must keep pace with the emulator's through the castle probes (full speed).
    Every store of the session passes the ownership rules.
samus-weapons
    The vanilla base: New gives her nothing, so the kit (missiles, bombs, power bombs, Screw Attack, plain beam) is
    written into Fusion's equipment on the station before the first probe; it crosses in her record. The same
    assertions, except that the station's own missile tiles are not compared (Fusion loads them at a room load, which
    the written kit does not get) and that there is no charge beam, so the "charge" probe is a plain shot in both
    worlds (no flare).

Deliberate breakage, AOF_WEAPONS_MUTATE=<name> (test switches of the unit set in RAM by the check, never in play):
  no-buttons    her button assignments are zeroed in the castle, as they were before this work
  no-split      the common-sheet tiles are not brought to Aria (W+0x2F bit0)
  no-particles  Fusion's particle step is not run (bit3)
  no-blast      bombs and blasts do not hit (bit1)
  no-contact    contact does not hit and does not protect her (bit2)
  old-cannon    the arm cannon strips are read from the old fields (CTL+0x40 bit5)
  old-hits      the hit step as it was (CTL+0x40 bit6)
Each must make the check fail (results: m4-samus-weapons.md 7).
"""
import os

from . import _common as C
from . import frontend_common as F
from .aria_checkpoint import Run
from .crossing_progress import aria_room_request
from .samus_in_aria import unit_symbol

DEMO_LINKS = "crossings/links-statue-loop.json"   # the demo's links of before stage 4 (see the note above)
SB = 0x02035800                          # her swap buffer: Fusion IWRAM 0x03000000 + x is at SB + x in the castle
CTL = 0x0203B000
WPN = 0x0203DD00                         # the weapons block (src/samus/weapons.c)
VISV = 0x0203F400 + 0x1C0
HOOK = 0x0203F7F0
P0 = 0x020004E4
MUTATIONS = ("no-buttons", "no-split", "no-particles", "no-blast", "no-contact", "old-cannon", "old-hits")
W_SWITCH = {"no-split": 1, "no-blast": 2, "no-contact": 4, "no-particles": 8}
CTL40_SWITCH = {"old-cannon": 0x20, "old-hits": 0x40}
SIZES = {(0, 0): (1, 1), (0, 1): (2, 2), (0, 2): (4, 4), (0, 3): (8, 8), (1, 0): (2, 1), (1, 1): (4, 1),
         (1, 2): (4, 2), (1, 3): (8, 4), (2, 0): (1, 2), (2, 1): (1, 4), (2, 2): (2, 4), (2, 3): (4, 8)}
ARIA_ROW_OF = {0: 1, 1: 5, 2: 15, 3: 2, 4: 3}         # Fusion OBJ palette row -> Aria's (weapons.c; row 0 -> 6 before m5)
PROJ_TILE = 0x310        # src/samus/weapons.c PROJ_TILE: her projectile window, the slot the unit
                         # claims, laid out as Aria lays a slot out -- four strips of sixteen (m5 25)
FUSION_ROW_OF = {v: k for k, v in ARIA_ROW_OF.items()}
FLARE_TILES = set(range(0x94, 0x9C)) | set(range(0xB4, 0xBC))
MISSILE_TILES = set(range(0x9C, 0xA0)) | set(range(0xBC, 0xC0))


def _mutation():
    m = os.environ.get("AOF_WEAPONS_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_WEAPONS_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


class World:
    """Her Fusion RAM and what the screen shows of her weapons, on the station or in the castle."""

    def __init__(self, t, castle):
        self.t, self.castle = t, castle

    def a(self, addr):
        return SB + (addr - 0x03000000) if self.castle else addr

    def r(self, addr, bits=8):
        return self.t.read(self.a(addr), bits)

    def projectiles(self):
        d = self.t.mem(self.a(0x03000960), 16 * 0x20)
        out = []
        for i in range(16):
            p = d[i * 0x20:(i + 1) * 0x20]
            if p[0] & 1:
                out.append({"type": p[15], "x": p[10] | p[11] << 8, "y": p[8] | p[9] << 8, "stage": p[18],
                            "status": p[0], "timer": p[0x1E]})
        return out

    def units(self):
        """{Fusion tile: (Fusion palette row, the tile's 32 bytes in VRAM now)} of every 8x8 tile of every sprite on
        screen that is not her body, the HUD of either game or an Aria sprite. On the station the bytes are None
        (its sheet does not change: the caller reads VRAM once)."""
        t = self.t
        d = t.mem(0x07000000, 0x400)
        cells = t.mem(WPN + 0x40, 64) if self.castle else b""
        ncell = t.read(WPN + 0x2C, 8) if self.castle else 0
        # Two regions, read separately: her projectile window (wherever src/samus/weapons.c PROJ_TILE puts it)
        # and the single-tile cells at 0x3D0-0x3FF. They were one buffer from 0x340 while the window happened
        # to sit just below the cells; it does not any more (m5 section 22). The window is four strips of
        # sixteen tiles, 32 apart, because that is the shape of an Aria OBJ slot (m5 25), so it is read strip
        # by strip and indexed by the Fusion tile's own place in Fusion's two rows of thirty-two.
        projv = b"".join(t.mem(0x06010000 + (PROJ_TILE + 32 * k) * 32, 0x10 * 32)
                         for k in range(4)) if self.castle else b""   # strip by strip, in strip order
        cellv = t.mem(0x06010000 + 0x3D0 * 32, 0x30 * 32) if self.castle else b""
        out = {}
        for i in range(128):
            a0, a1, a2 = (d[i * 8] | d[i * 8 + 1] << 8, d[i * 8 + 2] | d[i * 8 + 3] << 8, d[i * 8 + 4] | d[i * 8 + 5] << 8)
            if (a0 & 0x300) == 0x200 or 160 <= (a0 & 0xFF) < 192:
                continue
            w, h = SIZES[(a0 >> 14, a1 >> 14)]
            tile, row = a2 & 0x3FF, a2 >> 12
            for j in range(h):
                for k in range(w):
                    vt = tile + k + 32 * j
                    if self.castle:
                        if row not in FUSION_ROW_OF:
                            continue
                        if 0 <= (vt - PROJ_TILE) < 0x70 and ((vt - PROJ_TILE) & 31) < 16:
                            # the inverse of src/samus/weapons.c PROJ_MAP: strip = 2 * (column >> 4) + row
                            strip, col = (vt - PROJ_TILE) >> 5, (vt - PROJ_TILE) & 15
                            ft = 0x80 + 32 * (strip & 1) + 16 * (strip >> 1) + col
                            o = strip * 16 * 32 + col * 32
                            raw = projv[o:o + 32]
                        elif 0x3D0 <= vt < 0x400 and (vt & 0x10):
                            c = (vt & 15) + (((vt - 0x3D0) >> 5) << 4)
                            if c >= ncell:
                                continue
                            ft = cells[c * 2] | cells[c * 2 + 1] << 8
                            o = (vt - 0x3D0) * 32
                            raw = cellv[o:o + 32]
                        else:
                            continue
                        out[ft] = (FUSION_ROW_OF[row], raw)
                    else:
                        if vt < 0x80 or vt >= 0x200 or row in (5, 6, 7) or 0xC0 <= vt < 0xE0 and row == 6:
                            continue
                        out[vt] = (row, None)
        return out

    def state(self):
        return {"pose": self.r(0x03001245), "hl": self.r(0x0300124C), "x": self.r(0x0300125A, 16),
                "y": self.r(0x0300125C, 16), "missiles": self.r(0x03001314, 16), "pb": self.r(0x03001318),
                "energy": self.r(0x03001310, 16)}

    def blast(self):
        """Is a power bomb blast going on (Fusion's own state on the station, the unit's in the castle)."""
        return self.t.read(WPN, 8) != 0 if self.castle else self.t.read(0x03000110, 8) != 0

    def watch(self, n, keys, rows, tiles=None):
        self.t.keys(keys)
        for _ in range(n):
            self.t.run(1)
            s = self.state()
            s["proj"] = self.projectiles()
            s["blast"] = self.blast()
            if self.castle:
                s["drop"] = self.t.read(WPN + 0x2E, 8)
                self.drop_max = max(getattr(self, "drop_max", 0), s["drop"])
            if tiles is not None:
                u = self.units()
                s["tiles"] = sorted(u)
                tiles.update(u)
            rows.append(s)
        return rows


def first(rows, pred):
    for i, r in enumerate(rows):
        if pred(r):
            return i
    return None


def types(rows):
    return sorted({p["type"] for r in rows for p in r["proj"]})


def body_map(n):
    """src/samus/samus.c DRAW_MAP: Fusion's four rows of thirty-two into two slots of sixteen columns (m5 28)."""
    return (0x290 if (n & 16) else 0x210) + ((((n >> 5) & 3) << 5) + (n & 15))


def body_read(w, fusion_tile, nbytes):
    """Read `nbytes` of her body window from Fusion tile `fusion_tile`, following the window's own layout: in the
    castle it is runs of sixteen tiles, so a strip of thirty-two is read in two pieces."""
    t = w.t
    if not w.castle:
        return t.mem(0x06010000 + fusion_tile * 32, nbytes)
    out, n, ft = b"", nbytes, fusion_tile
    while n:
        room = (16 - (ft & 15)) * 32
        m = min(n, room)
        out += t.mem(0x06010000 + body_map(ft) * 32, m)
        n -= m
        ft += m >> 5
    return out


def strips(w):
    """Her arm cannon strips as Fusion's graphics record names them (gSamusGraphicsInfo +0x2C..+0x38), and what VRAM
    holds where they go (Fusion tiles 0x40 and 0x60, wherever her body window puts them)."""
    t = w.t
    g = t.mem(w.a(0x0300129C), 0x3C)
    top, tl = int.from_bytes(g[0x2C:0x30], "little"), int.from_bytes(g[0x30:0x32], "little")
    bot, bl = int.from_bytes(g[0x34:0x38], "little"), int.from_bytes(g[0x38:0x3A], "little")
    return {"lens": (tl, bl),
            "want": (t.mem(top, tl) if 0 < tl <= 0x400 else b"") + (t.mem(bot, bl) if 0 < bl <= 0x400 else b""),
            "vram": (body_read(w, 0x40, tl) if 0 < tl <= 0x400 else b"")
                    + (body_read(w, 0x60, bl) if 0 < bl <= 0x400 else b"")}


def cost(t):
    """The unit's own counters: her update's cost in scanlines (last, largest), the draw hook's OAM placement
    (largest), her entries after the split and the most dropped for want of room."""
    return {"update_scanlines_max": t.read(CTL + 0x0A, 16), "placement_scanlines_max": t.read(CTL + 0xB9, 8),
            "entries_now": t.read(WPN + 0x2D, 8), "dropped_now": t.read(WPN + 0x2E, 8),
            # m5 25 and 28: sprites of hers whose run of tiles crossed a sixteen-column seam of her windows
            "seam_crossings": t.read(WPN + 0x80, 32)}


def brightness(t):
    w, h, rgb = t.pixels()
    return sum(rgb[::97]) // max(1, len(rgb[::97]))


def probes(w, out, tag, face, shots=True):
    """The script of keys of the module docstring, in one world. Returns what was measured."""
    t = w.t
    res, T = {}, {}
    t.keys(face)
    t.run(40)
    t.keys("none")
    t.run(20)
    res["start"] = w.state()
    # missile
    T["missile"] = {}
    rows = w.watch(10, "R", [])
    n0 = len(rows)
    w.watch(4, "R+B", rows, T["missile"])
    w.watch(30, "R", rows, T["missile"])
    if shots:
        t.shot(os.path.join(out, tag + "-missile.png"))
    w.watch(30, "none", rows, T["missile"])
    i = first(rows, lambda r: any(10 <= p["type"] <= 14 for p in r["proj"]))
    xs = [p["x"] for r in rows[i:i + 8] for p in r["proj"] if 10 <= p["type"] <= 14][:8] if i is not None else []
    res["missile"] = {"frames_to_appear": None if i is None else i - n0, "types": types(rows),
                      "count": [rows[0]["missiles"], rows[-1]["missiles"]], "hl_armed": rows[n0 - 1]["hl"],
                      "steps": [abs(b - a) for a, b in zip(xs, xs[1:])]}
    # charge
    T["charge"] = {}
    rows = w.watch(90, "B", [], T["charge"])
    w.watch(4, "none", rows, T["charge"])
    if shots:
        t.shot(os.path.join(out, tag + "-charged.png"))
    w.watch(40, "none", rows, T["charge"])
    res["charge"] = {"types": types(rows)}
    # morph and bomb
    rows = []
    for k, n in (("DOWN", 6), ("none", 6), ("DOWN", 6), ("none", 20)):
        w.watch(n, k, rows)
    res["morph_pose"] = rows[-1]["pose"]
    T["bomb"] = {}
    y0 = rows[-1]["y"]
    rows = w.watch(4, "B", [], T["bomb"])
    w.watch(40, "none", rows, T["bomb"])
    if shots:
        t.shot(os.path.join(out, tag + "-bomb.png"))
    w.watch(42, "none", rows, T["bomb"])
    if shots:
        t.shot(os.path.join(out, tag + "-bomb-explosion.png"))
    w.watch(60, "none", rows, T["bomb"])
    b0 = first(rows, lambda r: any(p["type"] == 16 for p in r["proj"]))
    stage = lambda k: first(rows, lambda r: any(p["type"] == 16 and p["stage"] == k for p in r["proj"]))  # noqa: E731
    res["bomb"] = {"appears": b0, "fast_spin": stage(2), "explodes": stage(3), "types": types(rows),
                   "rise": y0 - min(r["y"] for r in rows), "poses": sorted({r["pose"] for r in rows})}
    # power bomb
    T["power"] = {}
    rows = w.watch(10, "R", [])
    pb0 = rows[-1]["pb"]
    hl = rows[-1]["hl"]
    w.watch(4, "R+B", rows, T["power"])
    w.watch(30, "none", rows, T["power"])
    if shots:
        t.shot(os.path.join(out, tag + "-pb-laid.png"))
    dark = brightness(t)
    w.watch(140, "none", rows, T["power"])
    if shots:
        t.shot(os.path.join(out, tag + "-pb-blast.png"))
    lit = brightness(t)
    w.watch(160, "none", rows, T["power"])
    laid = first(rows, lambda r: any(p["type"] == 17 for p in r["proj"]))
    b_on = first(rows, lambda r: r["blast"])
    b_off = None if b_on is None else first(rows[b_on:], lambda r: not r["blast"])
    res["power"] = {"laid": laid, "types": types(rows), "count": [pb0, rows[-1]["pb"]], "hl_armed": hl,
                    "blast_after_laid": None if None in (laid, b_on) else b_on - laid, "blast_frames": b_off,
                    "blast_over": not rows[-1]["blast"], "brightness": [dark, lit, brightness(t)]}
    # un-morph, Screw Attack
    rows = []
    for k, n in (("UP", 6), ("none", 10), ("UP", 6), ("none", 20), (face, 12)):
        w.watch(n, k, rows)
    sc, ok, pal_ok = [], [], []
    t.keys(face + "+A")
    prev = None
    for i in range(26):
        t.run(1)
        s = w.state()
        sc.append(s["pose"])
        cur = strips(w)
        if s["pose"] == 30 and len(sc) > 1 and sc[-2] == 30 and cur["lens"][0]:
            # the hardware shows the frame before in the castle (the draw hook copies in the next VBlank)
            ok.append(cur["vram"] in (cur["want"], prev["want"]))
            if w.castle:
                pal_ok.append(t.mem(0x05000200 + 5 * 32, 32) == t.mem(SB + 0x4D28 + 32, 32))
            else:
                pal_ok.append(t.mem(0x05000200 + 32, 32) == t.mem(0x03004D28 + 32, 32))
        prev = cur
        if i == 14 and shots:
            t.shot(os.path.join(out, tag + "-screw.png"))
    t.keys("none")
    t.run(60)
    res["screw"] = {"poses": sorted(set(sc)), "frames_in_pose": sc.count(30), "strips_compared": len(ok),
                    "strips_equal": sum(ok), "row1_equal": sum(pal_ok)}
    res["tiles"] = {k: sorted(v) for k, v in T.items()}
    if w.castle:
        res["cost"] = dict(cost(t), dropped_max=getattr(w, "drop_max", 0))
    return res, T


def tile_bytes(vram, n):
    return vram[n * 32:n * 32 + 32]


def differing(units, st_vram, st_pal, ca_pal, seeded):
    """The Fusion tiles of castle units whose bytes or whose palette row's colours are not the station's."""
    out = []
    for ft, (row, data) in sorted(units.items()):
        if ft in FLARE_TILES or (not seeded and ft in MISSILE_TILES):
            continue                                   # the flare's tiles change by stage; see the module docstring
        ar = ARIA_ROW_OF[row]
        if data != tile_bytes(st_vram, ft) or ca_pal[ar * 32 + 2:ar * 32 + 32] != st_pal[row * 32 + 2:row * 32 + 32]:
            out.append(ft)
    return out


def enemies(t):
    out = []
    cam = (t.read(0x0200A09A, 16), t.read(0x0200A09E, 16))
    for e in range(0x1B, 0x49):
        ent = P0 + e * 0x84
        d = t.mem(ent, 0x48)
        hp = int.from_bytes(d[0x34:0x36], "little", signed=True)
        if int.from_bytes(d[0:4], "little") and hp > 0:
            out.append({"slot": e, "hp": hp, "x": int.from_bytes(d[0x42:0x44], "little", signed=True) + cam[0],
                        "y": int.from_bytes(d[0x46:0x48], "little", signed=True) + cam[1]})
    return out


def her_x(t):
    return t.read(SB + 0x125A, 16) // 4 - 64


def hits(t):
    return {"contact": t.read(WPN + 0x14), "bomb": t.read(WPN + 0x18), "shot": t.read(WPN + 0x1C),
            "blast": t.read(WPN + 0x20), "last_type": t.read(WPN + 0x30, 16), "taken": t.read(VISV + 0x10),
            "scaled": t.read(VISV + 0x20)}


def face_nearest(t):
    es = enemies(t)
    if not es:
        return None, None
    x = her_x(t)
    e = min(es, key=lambda q: abs(q["x"] - x))
    return ("RIGHT" if e["x"] > x else "LEFT"), e


def castle_hits(t, out, want):
    """Among the zombies of corridor 00-00: each weapon until it hurts (bounded tries)."""
    f = {}
    t.write(SB + 0x1310, 16, 1999)                    # energy enough for the whole scene
    t.write(SB + 0x1312, 16, 1999)
    t.write(SB + 0x1314, 16, 50)
    t.write(SB + 0x1318, 8, 20)

    def until_enemy(maxf=600):
        # The lead's sixth play report (2026-11-16) doubled her beams: zombies now die to the beam and missile steps
        # and drop souls, whose message holds the scene (measured: "Becomes stronger when poisoned." over the whole
        # bomb step, she never got into the ball). This step is about hits, not kills: every live enemy is kept
        # alive by the check.
        for q in enemies(t):
            if q["hp"] < 0x2000:
                t.write(P0 + q["slot"] * 0x84 + 0x34, 16, 0x3000)
        for _ in range(maxf // 10):
            k, e = face_nearest(t)
            if e is not None and abs(e["x"] - her_x(t)) < 110:
                return k, e
            t.keys("RIGHT")
            t.run(10)
        return None, None

    # the beam: B at the nearest enemy until a shot counts
    h0 = hits(t)
    tried = 0
    for tried in range(1, 25):
        k, e = until_enemy()
        if k is None:
            break
        t.keys(k)
        t.run(6)
        t.keys(k + "+B")
        t.run(4)
        t.keys("none")
        for _ in range(20):
            t.run(1)
            if hits(t)["shot"] > h0["shot"]:
                break
        if hits(t)["shot"] > h0["shot"]:
            break
    h1 = hits(t)
    f["beam"] = {"tries": tried, "before": h0, "after": h1}
    want(h1["shot"] > h0["shot"] and h1["last_type"] < 10 and h1["scaled"] > h0["scaled"],
         "hits: no beam shot hurt an enemy in %d tries: %r", tried, f["beam"])
    t.run(40)
    # missiles
    h0 = hits(t)
    tried = 0
    ex, wc = {}, World(t, True)
    for tried in range(1, 25):
        k, e = until_enemy()
        if k is None:
            break
        t.keys(k)
        t.run(6)
        t.keys(k + "+R")
        t.run(6)
        t.keys(k + "+R+B")
        t.run(4)
        t.keys("R")
        for _ in range(24):
            t.run(1)
            if hits(t)["shot"] > h0["shot"]:
                break
        ex.clear()
        for _ in range(4):                              # the frames of the hit itself
            t.run(1)
            ex.update(wc.units())
        if hits(t)["shot"] > h0["shot"] and 10 <= hits(t)["last_type"] <= 14:
            break
    h1 = hits(t)
    f["missile"] = {"tries": tried, "before": h0, "after": h1}
    t.keys("none")
    # The explosion Fusion's particle step draws at the hit. Integration: 48 frames, not 30. Measured after the merge
    # with samus-life (frame by frame, particle 11's own timer): the hit came a few frames later in the scene, the
    # 30 frames ended on the explosion's 29th and its last stage (tiles 0x198, 0x199, 0x1B8, 0x1B9) was never
    # sampled, with no entry dropped. The whole effect is watched now.
    for _ in range(48):
        t.run(1)
        ex.update(wc.units())
    f["explosion_units"] = ex
    t.shot(os.path.join(out, "hit-missile.png"))
    want(h1["shot"] > h0["shot"] and 10 <= h1["last_type"] <= 14 and h1["scaled"] > h0["scaled"],
         "hits: no missile hurt an enemy in %d tries: %r", tried, f["missile"])
    # bombs: in the ball, a bomb whenever an enemy is close
    t.keys("none")
    t.run(20)
    for k, n in (("DOWN", 6), ("none", 6), ("DOWN", 6), ("none", 16)):
        t.keys(k)
        t.run(n)
    h0 = hits(t)
    laid = 0
    until_enemy(0)                                      # (the enemies kept alive, as above)
    for _ in range(90):
        k, e = face_nearest(t)
        if e is not None and abs(e["x"] - her_x(t)) < 40 and t.read(SB + 0x1245, 8) in (13, 14):
            t.keys("B")
            t.run(3)
            laid += 1
        t.keys("none")
        t.run(12)
        if hits(t)["bomb"] > h0["bomb"]:
            break
    h1 = hits(t)
    f["bomb"] = {"laid": laid, "before": h0, "after": h1, "pose": t.read(SB + 0x1245, 8)}
    t.shot(os.path.join(out, "hit-bomb.png"))
    want(h1["bomb"] > h0["bomb"] and h1["scaled"] > h0["scaled"], "hits: no bomb hurt an enemy (%d laid): %r", laid,
         f["bomb"])
    # power bomb: one, then wait for its blast among the enemies
    t.run(60)
    h0 = hits(t)
    for _ in range(3):
        if t.read(SB + 0x1245, 8) not in (13, 14, 16):
            for k, n in (("DOWN", 6), ("none", 6), ("DOWN", 6), ("none", 16)):
                t.keys(k)
                t.run(n)
        t.keys("R")
        t.run(8)
        t.keys("R+B")
        t.run(4)
        t.keys("none")
        for _ in range(30):
            t.run(10)
            if hits(t)["blast"] > h0["blast"]:
                break
        if hits(t)["blast"] > h0["blast"]:
            break
    t.shot(os.path.join(out, "hit-power-bomb.png"))
    t.run(140)
    h1 = hits(t)
    f["power"] = {"before": h0, "after": h1}
    want(h1["blast"] > h0["blast"] and h1["scaled"] > h0["scaled"], "hits: no blast hurt an enemy: %r", f["power"])
    # Screw Attack: on her feet, jump at the nearest enemy until a contact counts; no hit on her while in the
    # pose. m5 30: the corridor is entered again first, because she has to come out of the ball of the power
    # bomb above and a hit in the ball cancels an unmorph. Since her hits stopped reaching an enemy Aria holds
    # out of reach, the zombies live through the blast while they rise and were still on her afterwards:
    # measured, 13 hits on her in 30 attempts, every one of them in the ball (poses 0x0D, 0x0E, 0x10 and 0x12,
    # mf SPOSE_MORPH_BALL and friends), and the pose this step is about was never reached. A fresh arrival puts
    # her standing among fresh zombies; UP and her energy below are kept for the case of her landing in the ball.
    BALL = (0x0D, 0x0E, 0x0F, 0x10, 0x12, 0x14)
    aria_room_request(t, 0, 0, 496, 620)               # the corridor again: on her feet, with its own zombies
    t.run(30)
    for _ in range(300):
        t.run(2)
        if t.read(C.A_MENU, 8) == 1 and t.read(VISV + 4, 8) == 1 and t.read(SB + 0x1245, 8) not in BALL:
            break
    t.run(30)
    for _ in range(24):
        t.write(SB + 0x1310, 16, 1999)
        if t.read(SB + 0x1245, 8) not in BALL:
            break
        t.keys("UP")
        t.run(6)
        t.keys("none")
        t.run(14)
    f["out of the ball"] = t.read(SB + 0x1245, 8)
    h0 = hits(t)
    hurt_in_pose, in_pose, jumps, poses = 0, 0, 0, set()
    for jumps in range(1, 31):
        k, e = until_enemy(300)
        if k is None:
            break
        t.keys(k)
        t.run(8)
        t.keys(k + "+A")
        taken = hits(t)["taken"]
        was = False
        for _ in range(36):
            t.run(1)
            pose = t.read(SB + 0x1245, 8)
            poses.add(pose)
            now = pose == 30
            tk = t.read(VISV + 0x10)
            in_pose += now
            if was and tk != taken:                     # a hit lands as her hurt pose: judge by the frame before
                hurt_in_pose += 1
            taken, was = tk, now
        t.keys("none")
        t.run(20)
        if hits(t)["contact"] > h0["contact"]:
            break
    h1 = hits(t)
    f["screw"] = {"jumps": jumps, "before": h0, "after": h1, "frames_in_pose": in_pose,
                  "hurt_in_pose": hurt_in_pose, "poses": sorted(poses),
                  "her energy": t.read(SB + 0x1310, 16)}
    t.shot(os.path.join(out, "hit-screw.png"))
    want(h1["contact"] > h0["contact"] and h1["scaled"] > h0["scaled"],
         "hits: no Screw Attack contact hurt an enemy in %d jumps: %r", jumps, f["screw"])
    want(hurt_in_pose == 0 and in_pose > 0, "hits: she was hurt during the Screw Attack: %r", f["screw"])
    return f


def weapons(base=None):
    name = "samus-weapons" + C.base_suffix(base)
    na = C.base_unavailable(base) if base else None
    if na:
        return na
    out = C.out_dir(name)
    S = C.savelayout.load()
    owners, P = {}, []
    m = _mutation()
    opts = dict(C.base_opts(base)) if base else {}
    img, info = C.build_variant("weapons-demo" + C.base_suffix(base), units="all", front_end=True, hero_screen=True,
                                hero_units=True, links=DEMO_LINKS, **opts)
    upd = unit_symbol(info, "samus", "sm_update")
    seeded = base == "mars-demo"
    res = {"base": base or "vanilla", "mutation": m}

    def want(ok, msg, *a):
        if not ok:
            P.append(msg % a if a else msg)

    def body(t, ctx):
        f = {}
        F.wait_screen(t)
        for k in ("A", "A", "UP", "A"):
            F.key(t, k)
        met, _ = t.until(900, 0x03000BDE, 16, "==", 1)
        want(met, "Fusion never reached play")
        t.run(200)
        if not seeded:
            # the kit a seed would give: missiles, bombs, power bombs, morph ball, Screw Attack (plain beam)
            t.write(0x03001314, 16, 10)
            t.write(0x03001316, 16, 10)
            t.write(0x03001318, 8, 10)
            t.write(0x03001319, 8, 10)
            t.write(0x0300131B, 8, 0x31)              # weapons: missiles, bombs, power bombs
            t.write(0x0300131C, 8, 0x58)              # morph ball, Space Jump, Screw Attack
        f["kit"] = t.mem(0x03001310, 0x10).hex()
        ws = World(t, False)
        st, st_t = probes(ws, out, "station", "RIGHT")
        st_vram, st_pal = t.mem(0x06010000, 0x4000), t.mem(0x05000200, 0x200)
        f["station"] = st
        f["kit_leaving"] = t.mem(0x03001310, 0x10).hex()
        # the crossing
        t.keys("LEFT")
        ok = False
        for _ in range(400):
            t.run(2)
            if t.read(HOOK) == 0x56495331 and t.read(C.A_MENU, 8) == 1 and t.read(VISV + 4, 8) == 1 \
                    and t.read(P0) == upd:
                ok = True
                break
        t.keys("none")
        want(ok, "she did not arrive in the castle as the hero")
        t.run(40)
        if m in W_SWITCH:
            t.write(WPN + 0x2F, 8, W_SWITCH[m])
        if m in CTL40_SWITCH:
            t.write(CTL + 0x40, 8, t.read(CTL + 0x40, 8) | CTL40_SWITCH[m])
        if m == "no-buttons":
            t.write(SB + 0x1450, 32, 0)
        f["buttons"] = t.mem(SB + 0x1450, 8).hex()
        f["kit_castle"] = t.mem(SB + 0x1310, 0x10).hex()
        want(f["kit_castle"][:26] == f["kit_leaving"][:26],
             "her kit did not cross: station %s castle %s", f["kit_leaving"], f["kit_castle"])
        wc = World(t, True)
        t.write(CTL + 0x0A, 16, 0)                    # her update's largest cost, from here
        fr0 = (t.frame(), t.read(C.A_FRAME))
        ca, ca_t = probes(wc, out, "castle", "LEFT")
        fr1 = (t.frame(), t.read(C.A_FRAME))
        f["frames_emulated_and_aria"] = [fr1[0] - fr0[0], fr1[1] - fr0[1]]
        want(ca["cost"]["dropped_max"] == 0, "entries of hers were dropped for want of room: %r", ca["cost"])
        want(fr1[0] - fr0[0] == fr1[1] - fr0[1], "the castle did not run at full speed under her weapons: %d frames "
             "emulated, Aria counted %d", fr1[0] - fr0[0], fr1[1] - fr0[1])
        ca_pal = t.mem(0x05000200, 0x200)
        f["castle"] = ca
        # ---- the comparison with the station
        sm, cm = st["missile"], ca["missile"]
        want(sm["frames_to_appear"] is not None and sm["count"][1] == sm["count"][0] - 1,
             "station: Fusion's own missile did not fire: %r", sm)
        want(cm["frames_to_appear"] == sm["frames_to_appear"] and [x for x in cm["types"] if x >= 10] ==
             [x for x in sm["types"] if x >= 10] and cm["steps"] == sm["steps"],
             "missile: not as on the station (frames to appear, type, motion): castle %r station %r", cm, sm)
        want(cm["count"][1] == cm["count"][0] - 1 and cm["hl_armed"] == sm["hl_armed"] == 1,
             "missile: the count or the highlighted weapon is not as on the station: castle %r station %r", cm, sm)
        want((15 in st["charge"]["types"] or not seeded) and ca["charge"]["types"] == st["charge"]["types"],
             "charge: the charged shot and its flare are not as on the station: castle %r station %r",
             ca["charge"], st["charge"])
        sb, cb = st["bomb"], ca["bomb"]
        want(sb["explodes"] is not None and 16 in sb["types"], "station: Fusion's own bomb did not go off: %r", sb)
        want((cb["appears"], cb["fast_spin"], cb["explodes"]) == (sb["appears"], sb["fast_spin"], sb["explodes"])
             and cb["types"] == sb["types"], "bomb: its stages are not on the station's frames: castle %r station %r",
             cb, sb)
        want(cb["rise"] > 40 and 16 in cb["poses"], "bomb: no bomb jump in the castle: %r (station %r)", cb, sb)
        sp, cp = st["power"], ca["power"]
        want(sp["laid"] is not None and sp["blast_after_laid"] is not None and sp["count"][1] == sp["count"][0] - 1,
             "station: Fusion's own power bomb did not go off: %r", sp)
        want(cp["laid"] == sp["laid"] and cp["types"] == sp["types"] and cp["count"][1] == cp["count"][0] - 1
             and cp["hl_armed"] == sp["hl_armed"],
             "power bomb: not laid as on the station: castle %r station %r", cp, sp)
        want(cp["blast_after_laid"] == sp["blast_after_laid"] and cp["blast_frames"] is not None
             and sp["blast_frames"] is not None and abs(cp["blast_frames"] - sp["blast_frames"]) <= 4
             and cp["blast_over"], "power bomb: the blast's timing is not Fusion's: castle %r station %r", cp, sp)
        want(cp["brightness"][1] > cp["brightness"][0] + 20 and abs(cp["brightness"][2] - cp["brightness"][0]) <= 2,
             "power bomb: the blast does not brighten the picture and give it back: %r", cp["brightness"])
        ss, cs = st["screw"], ca["screw"]
        want(ca["cost"].get("seam_crossings") == 0,
             "a sprite of hers crossed a sixteen-column seam of her windows %r times, which tears it (m5 28); "
             "every weapon and pose this check drives is counted", ca["cost"].get("seam_crossings"))
        want(30 in ss["poses"] and ss["strips_compared"] > 0 and ss["strips_equal"] == ss["strips_compared"],
             "station: the Screw Attack's strips are not the ones Fusion's record names (the method is wrong): %r", ss)
        want(30 in cs["poses"] and cs["strips_compared"] > 0 and cs["strips_equal"] == cs["strips_compared"]
             and cs["row1_equal"] == cs["strips_compared"],
             "Screw Attack: her arm cannon strips or her second palette row are not Fusion's in the castle: %r", cs)
        # what is drawn: every tile unit of the castle against the station's VRAM and palette
        bad, unseen, drawn = [], [], {}
        st_all = set().union(*[set(v) for v in st_t.values()])
        # The station's missile ends on the hatch a few pixels away; in 03-23 it flies out of sight. Its explosion
        # is compared among the zombies, below.
        explosion = sorted(x for x in st_t["missile"] if x not in ca_t["missile"])
        for wname in ("missile", "charge", "bomb", "power"):
            cu, su = ca_t[wname], st_t[wname]
            drawn[wname] = [len(cu), len(su)]
            bad += ["%s 0x%X" % (wname, x) for x in differing(cu, st_vram, st_pal, ca_pal, seeded)]
            unseen += ["%s 0x%X" % (wname, x) for x in cu if x not in st_all]
            want(len(cu) > 0, "%s: nothing of it is drawn in the castle", wname)
            miss = [x for x in su if x not in cu and x not in FLARE_TILES and not (wname == "missile" and x in explosion)]
            want(len(miss) * 4 <= len(su), "%s: %d of the %d tiles the station draws for it are never drawn in the "
                 "castle: %r", wname, len(miss), len(su), ["0x%X" % x for x in sorted(miss)[:12]])
        f["drawn_tiles_castle_station"] = drawn
        want(not bad, "tiles or colours in the castle differ from the station's: %r", bad[:12])
        want(not unseen, "the castle draws tiles the station never drew for the weapon: %r", unseen[:12])
        want(any(x in ca_t["bomb"] for x in (0x14E, 0x14F, 0x150, 0x151)) and any(x in ca_t["power"] for x in
             (0x14B, 0x14C, 0x14D)), "the bomb's or the power bomb's own tiles were not drawn: bomb %r power %r",
             ["0x%X" % x for x in sorted(ca_t["bomb"])], ["0x%X" % x for x in sorted(ca_t["power"])])
        f["weapons_block"] = t.mem(WPN, 0x38).hex()
        # ---- the zombies of corridor 00-00
        aria_room_request(t, 0, 0, 496, 620)
        t.run(30)
        arrived = False
        for _ in range(300):
            t.run(2)
            if t.read(C.A_MENU, 8) == 1 and t.read(P0) == upd and t.read(VISV + 4, 8) == 1:
                arrived = True
                break
        want(arrived, "she did not reach corridor 00-00")
        t.run(30)
        if m in W_SWITCH:
            t.write(WPN + 0x2F, 8, W_SWITCH[m])
        if m in CTL40_SWITCH:
            t.write(CTL + 0x40, 8, t.read(CTL + 0x40, 8) | CTL40_SWITCH[m])
        if m == "no-buttons":
            t.write(SB + 0x1450, 32, 0)
        f["hits"] = castle_hits(t, out, want)
        f["cost_zombies"] = cost(t)
        ex = f["hits"].pop("explosion_units")
        got = [x for x in explosion if x in ex]
        f["missile_explosion_tiles"] = {"station": ["0x%X" % x for x in explosion], "castle": ["0x%X" % x for x in got]}
        want(explosion and len(got) * 4 >= len(explosion) * 3,
             "missile: its explosion on an enemy does not draw the station's explosion tiles: %r",
             f["missile_explosion_tiles"])
        d = differing(ex, st_vram, st_pal, t.mem(0x05000200, 0x200), seeded)
        want(not d, "missile explosion: tiles or colours differ from the station's: %r", ["0x%X" % x for x in d[:12]])
        res["steps"] = f
        return f

    run = Run(out, S, owners, P)
    try:
        run(name, img, info, bytes([0xFF]) * S.chip_size, body)
    except Exception as e:  # noqa: BLE001
        P.append("session: %r" % e)
    res["ownership"] = owners
    res["problems"] = P
    return not P, res


CHECKS = {"samus-weapons": weapons, "samus-weapons-mars-demo": lambda: weapons("mars-demo")}
