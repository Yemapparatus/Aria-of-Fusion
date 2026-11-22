"""The castle's weapons drawn on the station as Aria draws them (docs/design/m8-soma-weapons.md, lane W, piece W1).

The reference is the game: the same Soma swings the same weapon in the castle (Aria's own code, room 03-23) and on the
station (the Soma unit, Sector 1's tube room), in one tracer session on one image (front end with the hero question,
both hero units, the test unit hero-probe for the hand-overs). Nothing Aria draws is written down in the check: every
assertion compares the station's frames with the castle's.

What is compared, frame by frame from the press for 44 frames, facing left in both worlds: the picture of the weapon,
rasterized from each world's OAM, OBJ VRAM and OBJ palette RAM as the GBA shows it (plain entries with their flips,
Aria's turned entries through their matrix, with mGBA's affine sampling): every pixel of the weapon, its place relative
to the top-left of his body's first OAM part and its colour. So a weapon Aria draws as one turned 32 x 32 entry and the
station as two plain 32 x 16 halves of the same picture compare equal, and nothing else does. Also: the weapon's
entries come before his body's in OAM in both worlds (Aria draws the weapon in front of him), the station's use only
lane W's tiles (0x10-0x1F, 0x30-0x3F) and palette row 1, and no piece was left out (weapons.c struct Wd +7).

Weapons, one of each kind of drawing (m8-soma-weapons.md 2): Short Sword (sword class, one part a frame), Lance (thrust,
two parts, a 32 x 32 part split in two), Gungner (a part flipped upside down, 8 x 16 parts), Cestus (fist), Handgun (gun),
Claimh Solais (heavy: two turned 32 x 32 parts, all 32 tiles), Hammer (heavy with the slower turn, record +0x16 = 0);
then Short Sword and Claimh Solais crouched. The station's first weapon comes from his record (a hand-over carrying it);
the others are put in his hands by writing the weapon byte the record fills (0x03006040), as Aria's are by writing its
equipped-weapon byte.

Death's Sickle (2026-11-21, the lead's "The Death Sickle sprite looks wrong"; m8-soma-weapons.md 19): the only heavy
weapon with three 32 x 32 parts a frame (Aria: three turned entries); the station drew two and left its blade out. It
is swung standing, crouched and facing right (the one run facing right: a tap RIGHT in place of LEFT in both worlds),
compared as above, and Aria's frames must hold three turned entries (so the reference is the three-part one).

Valmanway (2026-11-21, the lead's "Valmanway should be in the pool as well and playable"; m8-soma-weapons.md 20): Aria's
whip (class 5), no swing but an entity of its own drawn by the plain rule (16 rows, the last four frames upside down),
swung standing, crouched and facing right, compared as above.

soma-weapon-gfx             vanilla Fusion base
soma-weapon-gfx-mars-demo   the MARS demo base (skipped without it)

The heavy weapon's time (m8-soma-weapons.md 18): the comparison is frame by frame from the press, so a station frame
that runs past its V-blank (a lag: the whole station a frame behind Aria from then on) fails it. The turns must have
run from IWRAM (weapons.c struct Wc +A, the last heavy frame's choice), with the range never found holding something
else (+F); where a picture differs, the castle frame it equals is reported (behind or ahead).

Mutations (SOMA_WEAPON_GFX_MUTATE, a build define of the unit; the check must fail):
  knife     SW_MUT=1: every weapon drawn with the Knife's sheet (the fault of m4-soma-combat.md 7).
  unturned  SW_MUT=2: heavy weapons drawn without their turn.
  lag       SW_MUT=5: a heavy swing's press frame runs past its V-blank (the lag of m8-soma-mode.md 58.2).
  rom       SW_MUT=6: the turns never run from IWRAM (the cartridge's loops).
  sickle    SW_MUT=7: a heavy frame of more than two parts drawn the two-part way (Death's Sickle without its blade).
  whip      SW_MUT=8: the whip (Valmanway) not drawn, as before 2026-11-21.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import frontend_common as F

GS_IN_GAME = 4
ENT = 0x020004E4                  # Aria's player entity
ARIA_PLAYER = 0x0201325C          # Aria's player block (cvaos ewram.h): +0x0C weapon
A_WEAPON, A_WEAPON_INV = ARIA_PLAYER + 0x0C, ARIA_PLAYER + 0x58
HBUF = 0x0203E800
CMD_HERO_WRITE, CMD_HERO_EXIT = 9, 11
SOMA, NO_HERO = 1, 5
SOMA_ON, SOMA_X, W_WEAPON = 0x03006000, 0x03006004, 0x03006040
WD = 0x03006540                   # weapons.c struct Wd: +7 pieces left out, +8 frames drawn
WC = 0x0300659C                   # weapons.c struct Wc: +A the last heavy frame ran from IWRAM, +B parts unpacked ahead,
                                  # +C turns not made again, +E copies into IWRAM, +F frames that found the range foreign
VRAM_OBJ, OAM, PAL_OBJ = 0x06010000, 0x07000000, 0x05000200
CASTLE, TUBE = 0x8001, 0x0001     # aria:dance-hall-03-23, fusion:s1-west-tube
PAYLOAD = 0x1A0
FRAMES = 44
SHORT_SWORD, LANCE, GUNGNER, CESTUS, HANDGUN, CLAIMH, HAMMER, SICKLE, VALMANWAY = 3, 45, 48, 50, 55, 25, 34, 39, 58
# (weapon, crouched, facing right)
RUNS = [(SHORT_SWORD, False, False), (LANCE, False, False), (GUNGNER, False, False), (CESTUS, False, False),
        (HANDGUN, False, False), (CLAIMH, False, False), (HAMMER, False, False), (SHORT_SWORD, True, False),
        (CLAIMH, True, False), (SICKLE, False, False), (SICKLE, True, False), (SICKLE, False, True),
        (VALMANWAY, False, False), (VALMANWAY, True, False), (VALMANWAY, False, True)]
MUTATIONS = {"knife": 1, "unturned": 2, "lag": 5, "rom": 6, "sickle": 7, "whip": 8}
DIMS = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64), (1, 0): (16, 8), (1, 1): (32, 8),
        (1, 2): (32, 16), (1, 3): (64, 32), (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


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


def oam(raw):
    out = []
    for i in range(128):
        a0, a1, a2 = (raw[i * 8 + k] | raw[i * 8 + k + 1] << 8 for k in (0, 2, 4))
        if (a0 & 0x300) == 0x200:
            continue
        x, y = a1 & 0x1FF, a0 & 0xFF
        e = {"i": i, "tile": a2 & 0x3FF, "pal": a2 >> 12, "shape": a0 >> 14, "size": a1 >> 14,
             "x": x - 512 if x >= 256 else x, "y": y - 256 if y >= 192 else y, "affine": bool(a0 & 0x100)}
        if e["affine"]:
            m = (a1 >> 9) & 31
            v = [raw[(m * 4 + j) * 8 + 6] | raw[(m * 4 + j) * 8 + 7] << 8 for j in range(4)]
            e["m"] = [q - 65536 if q >= 32768 else q for q in v]
            e["double"] = bool(a0 & 0x200)
        else:
            e["hflip"], e["vflip"] = (a1 >> 12) & 1, (a1 >> 13) & 1
        out.append(e)
    return out


def raster(entries, vram, vbase, pal, bx, by):
    """{(x, y) relative to the body: BGR555 colour} of the entries, the first entry in OAM order in front, as the GBA
    shows them (4 bpp, 2D mapping; affine sampling as mGBA's software renderer). vram holds OBJ tiles from vbase."""
    px = {}
    for e in sorted(entries, key=lambda q: q["i"]):
        w, h = DIMS[(e["shape"], e["size"])]

        def texel(u, v):
            t = e["tile"] + (v >> 3) * 32 + (u >> 3)
            o = ((t & 0x3FF) - vbase) * 32 + (v & 7) * 4 + ((u & 7) >> 1)
            b = vram[o] if 0 <= o < len(vram) else 0
            return b >> 4 if u & 1 else b & 15

        if e["affine"]:
            bw, bh = (2 * w, 2 * h) if e["double"] else (w, h)
            pa, pb, pc, pd = e["m"]
            for j in range(bh):
                for i in range(bw):
                    dx, dy = i - bw // 2, j - bh // 2
                    u, v = ((pa * dx + pb * dy) >> 8) + w // 2, ((pc * dx + pd * dy) >> 8) + h // 2
                    if 0 <= u < w and 0 <= v < h:
                        c = texel(u, v)
                        if c:
                            px.setdefault((e["x"] + i - bx, e["y"] + j - by), pal[16 * e["pal"] + c])
        else:
            for j in range(h):
                for i in range(w):
                    c = texel(w - 1 - i if e["hflip"] else i, h - 1 - j if e["vflip"] else j)
                    if c:
                        px.setdefault((e["x"] + i - bx, e["y"] + j - by), pal[16 * e["pal"] + c])
    return px


def frame(t, world):
    ents = oam(t.mem(OAM, 1024))
    if world == "aria":
        body = [o for o in ents if o["tile"] == 0x390]
        weap = [o for o in ents if 0x200 <= o["tile"] < 0x390 and o["pal"] == 1]
    else:
        body = [o for o in ents if o["tile"] == 0 and o["shape"] == 1 and o["size"] == 3 and not o["affine"]]
        weap = [o for o in ents if (0x10 <= o["tile"] < 0x40) and o["pal"] == 1]
    if not body:
        return {"body": False, "px": {}, "n": len(weap)}
    b = body[0]
    if not weap:
        return {"body": True, "px": {}, "n": 0}
    raw = bytes(t.mem(PAL_OBJ, 512))
    pal = [raw[2 * k] | raw[2 * k + 1] << 8 for k in range(256)]
    vbase, vn = (0x200, 0x200) if world == "aria" else (0, 0x80)     # the tiles each world's weapon can use
    px = raster(weap, bytes(t.mem(VRAM_OBJ + vbase * 32, vn * 32)), vbase, pal, b["x"], b["y"])
    return {"body": True, "px": px, "n": len(weap), "before_body": all(o["i"] < b["i"] for o in weap),
            "tiles": sorted({o["tile"] for o in weap}), "affine": any(o["affine"] for o in weap),
            "turned": sum(1 for o in weap if o["affine"])}


SHOTS = (3, 8, 14)          # frames of every swing saved as screenshots in both worlds, to be looked at


def swing(t, world, crouch, out, tag):
    rows = []
    t.keys("DOWN" if crouch else "none")
    t.run(30 if crouch else 2)
    for f in range(FRAMES):
        t.keys(("DOWN+B" if crouch else "B") if f < 2 else ("DOWN" if crouch else "none"))
        t.run(1)
        rows.append(frame(t, world))
        if f in SHOTS:
            t.shot(os.path.join(out, "%s-%s-%02d.png" % (world, tag, f)))
    t.keys("none")
    t.run(50)
    return rows


def soma_weapon_gfx(check="soma-weapon-gfx", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_WEAPON_GFX_MUTATE", "")
    if mut and mut not in MUTATIONS:
        raise ValueError("SOMA_WEAPON_GFX_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    name = "soma-weapon-gfx" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    try:
        img, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                    test_hooks="hero-probe", defines={"SW_MUT": MUTATIONS[mut]} if mut else None,
                                    **C.base_opts(base))
    except Exception as e:      # noqa: BLE001
        if "hero-probe" in str(e) and "src/samus" in str(e) and "overlaps" in str(e):
            return None, {"skipped": "hero-probe cannot be built beside this src/samus: %s" % e}
        raise
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    def exit_to(to):
        for i, a in enumerate((NO_HERO, to & 0xFF, to >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, CMD_HERO_EXIT)
        return F.catch_entry(t, 60)

    t = F.tracer(img, out)
    aria, station = {}, {}
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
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
        aid = exit_to(CASTLE)
        t.run(5)
        met, _ = t.until(600, F.A_GS, 8, "==", GS_IN_GAME)
        want(aid == CASTLE and met, "no hand-over to the castle room 03-23")
        calm = 0                        # the arrival settles (his state 35, then 0 for 90 frames) before anything
        for _ in range(1500):           # is put in his hands
            calm = calm + 1 if t.read(F.A_GS, 8) == GS_IN_GAME and t.mem(ENT, 0x84)[0x0A] == 0 else 0
            if calm >= 90:
                break
            t.run(1)
        want(calm >= 90, "A: Soma never stood still in 03-23 after the hand-over")
        # ---- A. the castle: 40 frames to the left (never right: 03-23's right door, where he arrives, is the crossing
        # to the station), a warm-up swing, then each run: the weapon in his hands, a 3-frame tap left (right for the
        # run facing right: 3 frames, a few pixels back), the swing.
        t.keys("LEFT")
        t.run(40)
        t.keys("none")
        t.run(30)
        for k, (w, crouch, right) in enumerate([(0, False, False)] + RUNS):
            for _ in range(10):
                t.write(A_WEAPON_INV + w, 8, 1)
                t.write(A_WEAPON, 8, w)
                t.run(3)
                if t.read(A_WEAPON, 8) == w:
                    break
            want(t.read(A_WEAPON, 8) == w and t.read(F.A_GS, 8) == GS_IN_GAME, "A: weapon %d not in his hands", w)
            t.keys("RIGHT" if right else "LEFT")
            t.run(3)
            t.keys("none")
            t.run(40)
            rows = swing(t, "aria", crouch, out, "%d%s%s" % (w, "c" if crouch else "", "r" if right else ""))
            if k:
                aria[(w, crouch, right)] = rows
        block = bytearray(t.mem(ARIA_PLAYER, 0x190))
        block[0x0C] = RUNS[0][0]
        block[0x58 + RUNS[0][0]] = 1
        t.shot(os.path.join(out, "A-castle-end.png"))

        # ---- B. the station: his record carries the first weapon; then the byte it fills is written
        rec = soma_record(bytes(block))
        for i in range(0, len(rec), 4):
            t.write(HBUF + i, 32, int.from_bytes(rec[i:i + 4], "little"))
        ok, box = F.probe(t, CMD_HERO_WRITE, SOMA)
        aid = exit_to(TUBE)
        lit = None
        for f in range(400):
            t.run(1)
            if t.read(F.F_MODE, 16) == 1 and F.frame_class(t.pixels())[0] != "black":
                lit = f
                break
        t.run(40)
        t.keys("RIGHT")         # away from the tube's mouth (LEFT there is the exit)
        t.run(40)
        t.keys("none")
        t.run(30)
        want(ok and box[4] == 1 and aid == TUBE and lit is not None and t.read(SOMA_ON, 8) == 1,
             "B: no station arrival as Soma")
        want(t.read(W_WEAPON, 8) == RUNS[0][0], "B: the weapon from his record is %d, not %d", t.read(W_WEAPON, 8),
             RUNS[0][0])
        dropped0 = t.read(WD + 7, 8)
        for w, crouch, right in RUNS:
            t.write(W_WEAPON, 8, w)
            t.keys("RIGHT")     # a step right (LEFT alone would take him into the tube's mouth by the last run)
            t.run(6)
            t.keys("none")
            t.run(20)
            if not right:
                t.keys("LEFT")  # a tap: he turns to the left (facing right: the step has turned him)
                t.run(3)
                t.keys("none")
            t.run(40)
            station[(w, crouch, right)] = swing(t, "fusion", crouch, out,
                                                "%d%s%s" % (w, "c" if crouch else "", "r" if right else ""))
            if (w, crouch, right) == (CLAIMH, False, False):
                t.shot(os.path.join(out, "B-station-claimh-end.png"))
                wc = bytes(t.mem(WC, 0x10))
                res["claimh_iwram"] = {"iwram": wc[0xA], "ahead": wc[0xB], "skipped": wc[0xC] | wc[0xD] << 8,
                                       "copies": wc[0xE], "foreign": wc[0xF]}
        res["dropped"] = t.read(WD + 7, 8) - dropped0
        res["station_frames_drawn"] = t.read(WD + 8, 16)
        want(res["dropped"] == 0, "B: weapons.c left %d pieces out", res["dropped"])
        iw = res.get("claimh_iwram", {})
        want(iw.get("iwram") == 1 and iw.get("copies", 0) >= 1 and iw.get("foreign") == 0,
             "B: Claimh Solais's turns did not run from IWRAM (weapons.c struct Wc: %r)", iw)
    finally:
        t.close()

    # ---- C. the comparison
    cmp = {}
    for key in RUNS:
        a, s = aria[key], station[key]
        label = "%d%s%s" % (key[0], " crouched" if key[1] else "", " right" if key[2] else "")
        drawn_a = sum(1 for r in a if r["px"])
        bad = [i for i, (x, y) in enumerate(zip(a, s)) if x["px"] != y["px"]]
        order = [i for i, y in enumerate(s) if y["px"] and not y["before_body"]]
        order_a = [i for i, x in enumerate(a) if x["px"] and not x["before_body"]]
        tiles = sorted({tl for y in s for tl in y.get("tiles", []) if not (0x10 <= tl < 0x20 or 0x30 <= tl < 0x40)})
        cmp[label] = {"aria_frames_drawn": drawn_a, "station_frames_drawn": sum(1 for r in s if r["px"]),
                      "frames_differ": bad, "aria_turned": any(r.get("affine") for r in a),
                      "aria_turned_entries": max(r.get("turned", 0) for r in a),
                      "station_entries": max(r["n"] for r in s),
                      "pixels_first_frame": len(a[1]["px"]) if len(a) > 1 else 0}
        want(drawn_a >= 10 and all(r["body"] for r in a), "C %s: Aria drew the weapon on only %d frames (the reference "
             "is not a swing)", label, drawn_a)
        if bad:     # the castle frames whose picture the station's first differing frame shows (a lag: earlier ones)
            cmp[label]["station_first_differing_equals_aria"] = [g for g, x in enumerate(a)
                                                                 if s[bad[0]]["px"] and x["px"] == s[bad[0]]["px"]]
        want(not bad, "C %s: the weapon's picture differs from Aria's on %d of %d frames, first %r (Aria %d pixels, "
             "station %d; the station's equals Aria's frames %r)", label, len(bad), FRAMES, bad[:5],
             len(a[bad[0]]["px"]) if bad else 0, len(s[bad[0]]["px"]) if bad else 0,
             cmp[label].get("station_first_differing_equals_aria", [])[:3])
        want(not order and not order_a, "C %s: the weapon is not in front of his body (station frames %r, Aria %r)",
             label, order[:3], order_a[:3])
        want(not tiles, "C %s: the station's weapon uses OBJ tiles outside 0x10-0x1F, 0x30-0x3F: %r", label, tiles)
    want(cmp.get("25", {}).get("aria_turned") and cmp.get("34", {}).get("aria_turned"),
         "C: Aria's heavy weapons were not turned entries (the reference is not what this check was written for)")
    want(all(cmp.get(k, {}).get("aria_turned_entries") == 3 for k in ("39", "39 crouched", "39 right")),
         "C: Aria's Death's Sickle was not three turned entries a frame (the reference is not the three-part one): %r",
         {k: cmp.get(k, {}).get("aria_turned_entries") for k in ("39", "39 crouched", "39 right")})
    res["compare"] = cmp
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-weapon-gfx": soma_weapon_gfx,
          "soma-weapon-gfx-mars-demo": lambda: soma_weapon_gfx("soma-weapon-gfx-mars-demo", "mars-demo")}
