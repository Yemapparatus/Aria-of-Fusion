"""Aria's pictures at the station's item spots while Soma is the hero (src/soma/pickups.c P6;
docs/design/m8-soma-pickups.md 15): the lead's note of 2026-11-18, "Are we able to have item sprites for the pickups?".

soma-pickup-pictures   The hero image with --soma-pickups (as soma-pickups builds it: the bare MARS base, the hero units,
the test unit hero-probe). Two tracer sessions, about 50 s together.
  S  New with SOMA: first the castle, Aria's own hero there, as the yardstick. Aria's room request into 00-05; there,
     for 64 frames, Aria's own soul canister (the pool entity whose update is cvaos 0x08044840; its kind is the
     ability souls') as Aria draws it: its two body halves (8 x 32, OBJ row 8) and its soul (16 x 16, in front), from
     OBJ VRAM and the OBJ palette, the soul's place against the body each frame; and Aria's own item icon in its cache
     cell 0 (EWRAM 0x020115C8 its id; OBJ tiles 0x1C0 and 0x1E0), which must be the icon's two tile rows as cvaos
     sub_0801232C cuts them from its sheet in the image. Then the probe's hand-over to the station (his record from
     Aria's player block) and Fusion's own room load from a door of each room:
     Sector 2 room 54 (door 132): two seed spots in slots 0 and 1, an item (Tasty Meat) and an armour (Sherman
        Ring); Main Deck room 73 (door 170): a canister of souls (red, its first soul's kind). For each room slot k of a
        spot: the unit's slot bit set; VRAM 0x06004A00 + 0x80 k holds, for an item, weapon or armour, Aria's icon of
        the seed's thing (its id read from Aria's record +2 in the image, its tiles cut as sub_0801232C cuts them),
        for a canister the canister picture of its first soul's kind (the unit's own, read from the image); the room's
        BG1 block of a visible tank is MARS's alternate metatile 0x53 + k, whose row (the tileset's spare one) holds
        Aria's OBJ row 6 exactly as the castle held it; the screen (Soma put two blocks beside each tank, the camera
        still for 10 frames) shows each pixel of the picture in that colour (the HUD's top 24 rows not judged). After
        90 more frames (18 of MARS's animation steps) the same, and the unit counted its own draws.
     Main Deck room 71 (door 167), the Quarantine Bay's tank (Malphas, an ability soul): the ability canister's
        picture, drawn in the spare row, against Aria's own canister in 00-05 at a frame where its soul stands where
        the picture puts it: transparent where Aria's is, and every other pixel within the build's largest colour
        error for that picture (combined.json soma_pickups.pictures.canister_colours) of Aria's colour.
     Main Deck room 45 (door 102), a hidden tank (the Short Sword): revealed by his spear thrown in a jump as
        soma-pickups-playtest reveals it, its BG1 block is then the alternate metatile and its slot holds the Short
        Sword's icon.
     Lane P's round-3 RAM canary (0x03006670-0x0300669F, written at the arrival) unchanged at the end.
  M  New with SAMUS (the station), Sector 2 room 54: MARS's tanks: the unit's slot bits 0; each slot's tiles one of
     the four frames of MARS's own item graphics for the slot's sprite (@TankTiles, read from UpdateTankAnimation's
     pool in the image), its BG1 block a tank metatile 0x40-0x4F, the spare row the tileset's own (from the ROM).
Round 4 (P12, m8-soma-pickups.md 25): a canister is drawn whole as sprites. For Main Deck room 73's and the Quarantine
Bay's the check wants the tank's BG tiles blank, the canister's slot the lowest sprite slot the room's set leaves free
(struct Cn at 0x03006500), its five entries (the soul in front) with their foot on the spot block's, and, rendered from
OAM, OBJ VRAM and the palette, Aria's own canister of 00-05 pixel for pixel (a castle frame with the soul as far to the
side; its body in Aria's row 8, its soul in the row of the kind it shows); and the Quarantine Bay's soul turning
(two frames on, on the other side, mirrored, as Aria's).
Mutations (SOMA_PICTURES_MUTATE): pic (SOMA_MUT_PK_PIC: the unit sets up no picture, MARS's tanks for him as before
P6): S fails throughout; canbg (SOMA_MUT_PK_CAN_BG: P6's half canister in the BG, as before P12): the canisters fail.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import samus_breakables as SB
from . import soma_quarantine_bay as Q
from . import soma_visitor as V
from . import soma_pickups_playtest as PT
from .soma_life import Play
from .samus_pickups import _symbol

import crossings  # noqa: E402
import layout  # noqa: E402
import soma_pickups as SP  # noqa: E402

SEED = "seeds/soma-pickups.json"
MUT_DEFINES = {"pic": "SOMA_MUT_PK_PIC", "canbg": "SOMA_MUT_PK_CAN_BG"}
ARRIVAL = "fusion:s4-s5-tube-s4"
PX = 0x03006660                          # pickups.c struct Px (lane P's round-3 reserve, to 0x0300669F)
CANARY = (0x03006670, 0x30)
ROOM_TANKS = 0x030053DC                  # MARS RoomTanks: 3 x {delay, frame, location index, sprite}
TILEMAP_PTR = 0x03004DDC                 # MARS TilemapAndClipdataPtrs +0
SLOT_VRAM = 0x06004A00
BG1X, BG1Y = 0x03001228, 0x0300122A      # mf gBg1XPosition, gBg1YPosition (sub-pixels)
MINORS_PTR = 0x087FF004
TILESETS = 0x083BF888
ANIM_POOL_TILES = 0x08069AF8             # MARS UpdateTankAnimation's pool: @TankTiles (samus_pickups found it so)
P0, SLOT = 0x020004E4, 0x84
ARIA_CANISTER, ARIA_SOUL = 0x08044840, 0x08044FF4
ICON_IDS, ICON_TILES = 0x020115C8, 0x06013800
ROOMS = [(2, 54, 132), (0, 73, 170)]     # area, room, a door: two icons in two slots; a canister of souls
SAMUS_ROOM = (2, 54, 132)
QB = (0, 71, 167)
HIDDEN = (0, 45)
DIMS = {0: ([8, 16, 32, 64], [8, 16, 32, 64]), 1: ([16, 32, 32, 64], [8, 8, 16, 32]),
        2: ([8, 8, 16, 32], [16, 32, 32, 64])}


def rgb(c):
    return (c & 31, (c >> 5) & 31, (c >> 10) & 31)


def tile_px(b):
    """8 x 8 colour indices of a 4bpp tile."""
    return [[(b[y * 4 + x // 2] >> (4 * (x & 1))) & 15 for x in range(8)] for y in range(8)]


def pic_px(b):
    """16 x 16 colour indices of four tiles in a tank metatile's order (TL, TR, BL, BR)."""
    out = [[0] * 16 for _ in range(16)]
    for t in range(4):
        px = tile_px(b[32 * t:32 * t + 32])
        for y in range(8):
            out[(t >> 1) * 8 + y][(t & 1) * 8:(t & 1) * 8 + 8] = px[y]
    return out


def aria_icon(img, delta, icon):
    """Aria's icon as cvaos sub_0801232C cuts it from its sheet (the image's Aria half): TL, TR, BL, BR."""
    q = icon - 1
    sheet = SP.ICON_SHEETS[q >> 6] + delta - 0x08000000
    q &= 63
    s = sheet + 4 + ((q >> 3) << 10) + ((q & 7) << 6)
    return bytes(img[s:s + 0x40] + img[s + 0x200:s + 0x240])


def icon_of(img, delta, kind, n):
    base, size = SP.ICON_TABLES[kind]
    return img[base + delta - 0x08000000 + size * n + 2]


def seed_things(img, idx):
    """The seed row's things at MARS minor location idx (by its area, room and block in the image's table)."""
    p = struct.unpack_from("<I", img, MINORS_PTR - 0x08000000)[0] - 0x08000000
    e = img[p + 16 * idx:p + 16 * idx + 16]
    seed = SP.load(SEED)
    gets = SP.resolve_gets(seed, SP.aria_rom())
    for r, g in zip(seed["spots"], gets):
        if (r["area"], r["room"], r.get("x"), r.get("y")) == (e[0], e[1], e[3], e[4]):
            return g, (e[3], e[4])
    return None, (e[3], e[4])


def slots(t):
    rt = t.mem(ROOM_TANKS, 12)
    return [{"k": k, "idx": rt[4 * k + 2], "sprite": rt[4 * k + 3], "frame": rt[4 * k + 1]} for k in range(3)]


def bg1_block(t, x, y):
    return Q.block(t, 8, x, y)


def alt_row(t):
    tm = t.read(TILEMAP_PTR, 32)
    return t.read(tm + 8 * 0x53, 16) >> 12


def pal_row(t, row, base=0x05000000):
    return [t.read(base + 32 * row + 2 * i, 16) for i in range(16)]


def screen_check(t, x, y, px, row6, out, tag):
    """Soma put two blocks beside the tank at (x, y) (blocks; the side with air), the camera on him: the tank's 16 x 16
    on the screen must show each picture pixel in Aria's row-6 colour (0 is not judged: the room shows through; nor
    are the screen's top 24 rows, Fusion's HUD)."""
    side = next((d for d in (-2, 2, -3, 3) if Q.block(t, 0x18, x + d, y) == 0), -2)
    t.write(Q.F_X, 16, (x + side) * 64 + 32)
    t.write(Q.F_Y, 16, (y + 1) * 64 - 1)
    t.run(20)
    still, last = 0, None
    for _ in range(150):                           # until the camera has stood still for 10 frames
        t.run(1)
        cam = (t.read(BG1X, 16), t.read(BG1Y, 16))
        still = still + 1 if cam == last else 0
        last = cam
        if still >= 10:
            break
    sx = (x * 64 - t.read(BG1X, 16)) // 4
    sy = (y * 64 - t.read(BG1Y, 16)) // 4
    w, h, rgbb = t.pixels(os.path.join(out, "S-%s.png" % tag))
    if not (0 <= sx <= w - 16 and 0 <= sy <= h - 16):
        return {"on_screen": False, "at": [sx, sy]}
    bad, judged = [], 0
    for yy in range(16):
        for xx in range(16):
            c = px[yy][xx]
            if not c or sy + yy < 24:
                continue
            judged += 1
            o = 3 * ((sy + yy) * w + sx + xx)
            got = tuple(v >> 3 for v in rgbb[o:o + 3])
            if got != rgb(row6[c]):
                bad.append([xx, yy, got, rgb(row6[c])])
    return {"on_screen": judged >= 64, "at": [sx, sy], "judged": judged, "wrong_pixels": len(bad),
            "first_wrong": bad[:4]}


def castle_yardstick(t, P, delta, want):
    """Aria's own canister in 00-05 for 64 frames and its item icon cell: what the station's pictures are judged by."""
    r = {}
    ok = SB.to_room(AP.Play(t, P), t, False, (0, 5), (215, 300))
    want(ok, "00-05 was not entered")
    t.run(20)
    can = [e for e in range(0x49, 0xD0) if (t.read(P0 + e * SLOT, 32) & ~1) - delta == ARIA_CANISTER]
    want(len(can) == 1, "00-05 holds %d canisters of Aria's", len(can))
    pal = bytes(t.mem(0x05000200, 512))
    r["obj_row6"] = [pal[64 * 3 + 2 * i] | pal[64 * 3 + 2 * i + 1] << 8 for i in range(16)]
    frames = []
    for f in range(64):
        oam = bytes(t.mem(0x07000000, 1024))
        parts = []
        for i in range(128):
            a0, a1, a2 = (oam[i * 8 + k] | oam[i * 8 + k + 1] << 8 for k in (0, 2, 4))
            if (a0 & 0x300) == 0x200:
                continue
            w, h = DIMS[a0 >> 14][0][a1 >> 14], DIMS[a0 >> 14][1][a1 >> 14]
            if (w, h) in ((8, 32), (16, 16)):
                parts.append({"i": i, "x": a1 & 0x1FF, "y": a0 & 0xFF, "w": w, "h": h, "tile": a2 & 0x3FF,
                              "pal": a2 >> 12, "hflip": (a1 >> 12) & 1})
        bodies = sorted([p for p in parts if p["w"] == 8 and p["pal"] == 8], key=lambda p: p["x"])
        if len(bodies) == 2:
            bx, by = bodies[0]["x"], bodies[0]["y"]
            souls = [p for p in parts if p["w"] == 16 and abs(p["x"] - bx) < 8 and abs(p["y"] - by) < 8]
            if len(souls) == 1:
                frames.append({"f": f, "body": bodies, "soul": souls[0], "dx": souls[0]["x"] - bx,
                               "dy": souls[0]["y"] - by})
        t.run(1)
    r["soul_offsets"] = sorted({(fr["dx"], fr["dy"]) for fr in frames})
    r["soul_flips"] = [(fr["f"], fr["dx"], fr["soul"]["hflip"]) for fr in frames]
    want(frames, "Aria's canister was not found drawn in 00-05")
    r["frames"] = frames
    vram = bytes(t.mem(0x06010000, 0x8000))
    r["vram"] = vram
    r["pal"] = pal
    r["icon_cell0"] = t.read(ICON_IDS, 8)
    r["icon_tiles"] = bytes(t.mem(ICON_TILES, 0x40) + t.mem(ICON_TILES + 0x400, 0x40))
    t.shot(os.path.join(OUT[0], "S-0-castle-00-05.png"))
    return r


def aria_canister_top(y, fr):
    """Aria's canister as drawn at frame fr, its soul put at the middle of its sway (Aria's frames have it 2 px to
    either side of its body's middle: measured), from Aria's own tiles, palette and OAM: the upper 16 rows of its
    16 x 32, as (r, g, b) or None (transparent)."""
    vram, pal = y["vram"], y["pal"]
    bx, by = fr["body"][0]["x"], fr["body"][0]["y"]
    canvas = [[None] * 16 for _ in range(16)]
    for p in sorted(fr["body"] + [fr["soul"]], key=lambda p: -p["i"]):     # lower OAM index drawn last (in front)
        shift = fr["dx"] if p is fr["soul"] else 0
        for yy in range(p["h"]):
            for xx in range(p["w"]):
                cy, cx = p["y"] + yy - by, p["x"] + xx - bx - shift
                if not (0 <= cy < 16 and 0 <= cx < 16):
                    continue
                sx = p["w"] - 1 - xx if p["hflip"] else xx
                tile = p["tile"] + (yy // 8) * 32 + sx // 8
                b = vram[32 * tile:32 * tile + 32]
                c = tile_px(b)[yy % 8][sx % 8]
                if c:
                    canvas[cy][cx] = rgb(pal[32 * p["pal"] + 2 * c] | pal[32 * p["pal"] + 2 * c + 1] << 8)
    return canvas


CN = 0x03006500                          # pickups.c struct Cn (round 4, P12): +0 on, +1 slot, +2 k, +3 kinds, +6 cur
ARIA_ROW6 = 0x08209A40                   # Aria's OBJ rows 6, 7, 8 (0x20 apart) and 9 (0x80 on), as the castle holds them


def aria_rows(img, delta):
    a = ARIA_ROW6 + delta - 0x08000000
    return {6 + v: list(struct.unpack_from("<16H", img, a + (0x80 if v == 3 else 0x20 * v))) for v in range(4)}


def render(parts, vram, colour, x0, y0, w=16, h=32):
    """OBJ parts (lower index in front) into a w x h canvas from (x0, y0): colour(part, index) or None."""
    canvas = [[None] * w for _ in range(h)]
    for p in sorted(parts, key=lambda p: -p["i"]):
        for yy in range(p["h"]):
            for xx in range(p["w"]):
                cy, cx = p["y"] + yy - y0, p["x"] + xx - x0
                if not (0 <= cy < h and 0 <= cx < w):
                    continue
                sx = p["w"] - 1 - xx if p["hflip"] else xx
                tile = p["tile"] + (yy // 8) * 32 + sx // 8
                c = tile_px(vram[32 * tile:32 * tile + 32])[yy % 8][sx % 8]
                if c:
                    canvas[cy][cx] = colour(p, c)
    return canvas


def obj_canister(t, img, delta, y, want, tag, bx, by, kind_of=None):
    """P12: the canister drawn whole as sprites at block (bx, by): its slot the lowest the room's set leaves free, its
    tank's BG tiles blank, its five entries (the soul in front), and, rendered from OAM, OBJ VRAM and the palette,
    Aria's own canister of the castle (a frame of its sway with the soul as far to the side), its body in Aria's row 8,
    its soul in the row of the kind it shows (Aria's rows 6-9 as the castle holds them), pixel for pixel."""
    from .soma_canisters import set_usage
    cn = bytes(t.mem(CN, 0x10))
    used = set_usage(t, img)[0]
    free = [s_ for s_ in range(8) if not used >> s_ & 1]
    r = {"cn": cn.hex(), "free": free}
    want(cn[0] == 1 and free and cn[1] == free[0], "%s: the canister's sprite slot %d, the lowest free %r (Cn %s)", tag,
         cn[1], free[:1], cn.hex())
    if not (cn[0] == 1 and cn[1] < 8):
        return r
    k, slot, cur = cn[2], cn[1], cn[6]
    r["bg_tiles_blank"] = not any(t.mem(SLOT_VRAM + 0x80 * k, 0x80))
    want(r["bg_tiles_blank"], "%s: the tank's BG tiles are not blank under the drawn canister", tag)
    oam = bytes(t.mem(0x07000000, 1024))
    parts = []
    for i in range(128):
        a0, a1, a2 = (oam[i * 8 + k_] | oam[i * 8 + k_ + 1] << 8 for k_ in (0, 2, 4))
        if (a0 & 0x300) == 0x200 or not (0x200 + 0x40 * slot <= (a2 & 0x3FF) < 0x240 + 0x40 * slot):
            continue
        parts.append({"i": i, "x": a1 & 0x1FF, "y": a0 & 0xFF, "w": DIMS[a0 >> 14][0][a1 >> 14],
                      "h": DIMS[a0 >> 14][1][a1 >> 14], "tile": a2 & 0x3FF, "pal": a2 >> 12, "hflip": (a1 >> 12) & 1})
    r["entries"] = len(parts)
    want(len(parts) == 5 and all(p_["pal"] == 8 + slot for p_ in parts), "%s: %d canister entries, rows %r", tag,
         len(parts), [p_["pal"] for p_ in parts])
    if len(parts) != 5:
        return r
    soul = min(parts, key=lambda p_: p_["i"])
    body = [p_ for p_ in parts if p_ is not soul]
    want(soul["w"] == 16 and soul["h"] == 16 and all(p_["w"] == 8 and p_["h"] == 16 for p_ in body),
         "%s: the soul is not in front of the body's four 8 x 16 cells: %r", tag, parts)
    x0, y0 = min(p_["x"] for p_ in body), min(p_["y"] for p_ in body)
    cam = (t.read(0x03001228, 16) >> 2, t.read(0x0300122A, 16) >> 2)
    r["place"] = [x0 + cam[0], y0 + cam[1]]
    want(r["place"] == [bx * 16, (by + 1) * 16 - 32], "%s: the canister at %r, not on block (%d, %d)'s foot", tag,
         r["place"], bx, by)
    dx, dy = soul["x"] - x0, soul["y"] - y0
    r["soul"] = [dx, dy, cur]
    vram, pal = bytes(t.mem(0x06010000, 0x8000)), bytes(t.mem(0x05000200, 512))
    ours = render(parts, vram, lambda p_, c: pal[32 * p_["pal"] + 2 * c] | pal[32 * p_["pal"] + 2 * c + 1] << 8,
                  x0, y0)
    rows = aria_rows(img, delta)
    fr = [f for f in y["frames"] if f["dx"] == dx and f["dy"] == dy]
    want(fr, "%s: Aria's canister never stood with its soul at %r", tag, (dx, dy))
    if not fr:
        return r
    a_soul, a_body = fr[0]["soul"], fr[0]["body"]
    aria = render(a_body + [a_soul], y["vram"],
                  lambda p_, c: rows[6 + cur][c] if p_ is a_soul else rows[8][c],
                  a_body[0]["x"], a_body[0]["y"])
    wrong = [[xx, yy, aria[yy][xx], ours[yy][xx]] for yy in range(32) for xx in range(16)
             if aria[yy][xx] != (ours[yy][xx] & 0x7FFF if ours[yy][xx] is not None else None)]
    r["pixels"] = sum(1 for row in aria for v in row if v is not None)
    r["wrong"] = wrong[:6]
    if wrong:                                         # both as text, for looking at
        key = {}
        art = lambda cv: ["".join(".0123456789abcdefghijklmnopqrstuvwxyz"[key.setdefault(v, len(key)) % 36]
                                  if v is not None else " " for v in row) for row in cv]
        r["aria_art"], r["ours_art"] = art(aria), art([[v & 0x7FFF if v is not None else None for v in row]
                                                         for row in ours])
        r["parts"], r["aria_parts"] = parts, a_body + [a_soul]
    want(r["pixels"] > 100 and not wrong, "%s: %d of %d pixels differ from Aria's canister (soul kind %d): %r", tag,
         len(wrong), r["pixels"], cur, wrong[:4])
    return r


def room_step(t, img, delta, canisters, row6, out, want, area, room, door, y=None):
    """One room's seed tank spots as Soma: their slots, tiles, BG1 blocks, the spare row, the screen; then again after
    90 frames (18 of MARS's animation steps)."""
    tag = "%d-%d" % (area, room)
    r = {"room": tag, "loaded": Q.load_room_from(t, area, door)}
    want(r["loaded"] == [area, room], "not in room %s: %r", tag, r["loaded"])
    px0 = bytes(t.mem(PX, 16))
    r["px"] = px0.hex()
    r["alt_row"] = row = alt_row(t)
    r["row_live"] = pal_row(t, row)
    want(r["row_live"][1:] == row6[1:], "%s: the spare row %d holds %r, not Aria's row 6 %r", tag, row,
         r["row_live"], row6)
    r["slots"] = []
    for s in slots(t):
        if s["idx"] == 0xFF:
            continue
        things, (bx, by) = seed_things(img, s["idx"])
        if not things:
            continue
        k = s["k"]
        d = {"k": k, "idx": s["idx"], "block": [bx, by], "things": things, "sprite": s["sprite"]}
        kind = things[0][0]
        if kind in SP.ICON_TABLES:
            d["icon"] = icon_of(img, delta, kind, things[0][1])
            d["want"] = aria_icon(img, delta, d["icon"])
        else:
            d["want"] = canisters[SP.SOUL_KINDS.index(kind)]
        vram = bytes(t.mem(SLOT_VRAM + 0x80 * k, 0x80))
        want(px0[0] >> k & 1, "%s slot %d: no picture set up (Px %s)", tag, k, px0.hex())
        if kind in SP.SOUL_KINDS:                     # round 4, P12: drawn whole as sprites, the BG tiles blank
            d["want"] = bytes(0x80)
            d["obj"] = (bx, by)
        d["tiles_ok"] = vram == d["want"]
        want(d["tiles_ok"], "%s slot %d (%r): its tiles are not Aria's picture (or blank, a canister)", tag, k, things)
        d["bg1"] = bg1_block(t, bx, by)
        want(d["bg1"] == 0x53 + k, "%s slot %d: BG1 block 0x%X, not the alternate metatile 0x%X", tag, k, d["bg1"],
             0x53 + k)
        r["slots"].append(d)
    want(r["slots"], "%s: no seed spot in its slots", tag)
    for d in r["slots"]:
        if d.get("obj"):
            screen_check(t, d["block"][0], d["block"][1], pic_px(d["want"]), row6, out, "%s-slot%d" % (tag, d["k"]))
            d["screen"] = {"on_screen": True, "obj": obj_canister(t, img, delta, y, want, tag, *d["obj"])}
            continue
        d["screen"] = screen_check(t, d["block"][0], d["block"][1], pic_px(d["want"]), row6, out,
                                   "%s-slot%d" % (tag, d["k"]))
        want(not d["screen"]["on_screen"] or d["screen"]["wrong_pixels"] == 0, "%s slot %d: the screen shows %r",
             tag, d["k"], d["screen"])
    draws0 = t.read(PX + 8, 16)
    t.run(90)
    r["after_90"] = [bytes(t.mem(SLOT_VRAM + 0x80 * d["k"], 0x80)) == d["want"] for d in r["slots"]]
    r["draws"] = [draws0, t.read(PX + 8, 16)]
    want(all(r["after_90"]) and r["draws"][1] - r["draws"][0] >= 9 * len(r["slots"]),
         "%s after 90 frames: tiles %r, the unit's draws %r", tag, r["after_90"], r["draws"])
    for d in r["slots"]:
        d["want"] = d["want"].hex()
    return r


def soma_session(img_path, img, info, out, want, mut):
    p = Play(img_path, out, "tmp-soma")
    t = p.t
    P, res = [], {}
    delta = layout.load().aria_delta
    elf = os.path.join(C.projconfig.ROOT, info["units"]["soma"]["elf"])
    can_addr = _symbol(elf, "soma_pk_canisters")
    canisters = [bytes(img[can_addr - 0x08000000 + 0x80 * k:can_addr - 0x08000000 + 0x80 * (k + 1)]) for k in range(4)]
    errs = {e["kind"]: max(e["body_max"], e["soul_max"]) for e in info["soma_pickups"]["pictures"]["canister_colours"]}
    try:
        p.new()
        p.wait_aria()
        y = castle_yardstick(t, P, delta, want)
        res["castle"] = {k: v.hex() if isinstance(v, bytes) else v for k, v in y.items()
                         if k not in ("vram", "pal", "frames")}
        want(y["icon_cell0"] and y["icon_tiles"] == aria_icon(img, delta, y["icon_cell0"]),
             "Aria's own icon cell (id %d) is not its sheet's icon as cut by sub_0801232C", y["icon_cell0"])
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(bytes(block), 100, 80) is not None, "the probe could not write his record")
        model = crossings.resolve(crossings.load(), layout.load())
        aid = p.exit_to(crossings.parse_arrival(ARRIVAL, model))
        want(aid is not None and p.fusion_lit(), "no arrival on the station (%r)", aid)
        for a in range(CANARY[0], CANARY[0] + CANARY[1], 4):
            t.write(a, 32, 0x5A5A5A5A)
        row6 = y["obj_row6"]
        res["rooms"], all_slots = [], []
        for area, room, door in ROOMS:
            r = room_step(t, img, delta, canisters, row6, out, want, area, room, door, y)
            res["rooms"].append(r)
            all_slots += r["slots"]
        kinds = {"canister" if d["things"][0][0] in SP.SOUL_KINDS else "icon" for d in all_slots}
        want(kinds == {"icon", "canister"} and any(d["k"] for d in all_slots),
             "the rooms' spots are not icons and a canister, in more than one slot: %r", all_slots)
        want(sum(1 for d in all_slots if d["screen"]["on_screen"]) >= 2, "fewer than two tanks judged on the screen: "
             "%r", [d["screen"] for d in all_slots])
        # the Quarantine Bay: Malphas, the ability canister, against Aria's own
        q = res["qb"] = {"loaded": Q.load_room_from(t, QB[0], QB[2])}
        want(q["loaded"] == [QB[0], QB[1]], "not in the Quarantine Bay: %r", q["loaded"])
        st = [s for s in slots(t) if s["idx"] != 0xFF]
        want(len(st) == 1, "the Quarantine Bay's slots: %r", st)
        if st:
            k = st[0]["k"]
            t.write(Q.F_X, 16, (Q.QB_X - 2) * 64 + 32)        # beside it, the camera still (screen_check's way)
            t.write(Q.F_Y, 16, (Q.QB_Y + 1) * 64 - 1)
            t.run(40)
            q["aria_soul_offsets"] = y["soul_offsets"]
            q["bg1"] = bg1_block(t, Q.QB_X, Q.QB_Y)
            want(q["bg1"] == 0x53 + k, "the Quarantine Bay's BG1 block 0x%X", q["bg1"])
            q["obj"] = obj_canister(t, img, delta, y, want, "qb", Q.QB_X, Q.QB_Y)
            t.run(2)                                      # two frames on: the other side of its turn
            q["obj2"] = obj_canister(t, img, delta, y, want, "qb+32", Q.QB_X, Q.QB_Y)
            want(q["obj"].get("soul") and q["obj2"].get("soul") and q["obj"]["soul"][0] != q["obj2"]["soul"][0],
                 "the Quarantine Bay's canister soul did not turn: %r, %r", q["obj"].get("soul"), q["obj2"].get("soul"))
            t.shot(os.path.join(out, "S-qb.png"))
        # a hidden tank, revealed by his spear
        h = res["hidden"] = {}
        hid = seed_row(0, PT.HIDDEN[0], PT.HIDDEN[2], PT.HIDDEN[3])
        want(hid == [("weapon", _weapon_index("Short Sword"))], "room 45's hidden tank holds %r", hid)

        def revealed(t_):
            st = [s for s in slots(t_) if s["idx"] != 0xFF]
            hk = st[0]["k"] if st else 0
            h["slots"] = st
            h["bg1"] = bg1_block(t_, PT.HIDDEN[2], PT.HIDDEN[3])
            h["tiles_ok"] = bytes(t_.mem(SLOT_VRAM + 0x80 * hk, 0x80)) == aria_icon(
                img, delta, icon_of(img, delta, *hid[0]))
            want(len(st) == 1 and h["bg1"] == 0x53 + hk and h["tiles_ok"], "the revealed hidden tank: %r", h)
        h["step"] = PT.hidden_step(t, out, want, hid, revealed=revealed)
        res["canary"] = bytes(t.mem(*CANARY)).hex()
        want(res["canary"] == "5a" * CANARY[1], "lane P's round-3 RAM past struct Px was written: %s", res["canary"])
        t.shot(os.path.join(out, "S-9-end.png"))
    finally:
        t.close()
    for m in P:
        want(False, m)
    return res


def seed_row(area, room, x, y):
    seed = SP.load(SEED)
    gets = SP.resolve_gets(seed, SP.aria_rom())
    for r, g in zip(seed["spots"], gets):
        if (r["area"], r["room"], r.get("x"), r.get("y")) == (area, room, x, y):
            return g
    return None


def _weapon_index(name):
    nm = SP.names(SP.aria_rom())["weapon"]
    return [i for i, n in nm.items() if n == name][0]


def samus_session(img_path, img, out, want):
    p = Play(img_path, out, "tmp-samus")
    t = p.t
    r = {}
    try:
        aid = p.new(soma=False)
        want(aid is not None and p.fusion_lit(), "New as Samus did not reach the station (%r)", aid)
        r["loaded"] = Q.load_room_from(t, SAMUS_ROOM[0], SAMUS_ROOM[2])
        want(r["loaded"] == [SAMUS_ROOM[0], SAMUS_ROOM[1]], "Samus: not in room %d/%d: %r", SAMUS_ROOM[0],
             SAMUS_ROOM[1], r["loaded"])
        t.run(12)
        r["px"] = bytes(t.mem(PX, 4)).hex()
        want(t.read(PX, 8) == 0, "Samus: the unit set up pictures (%s)", r["px"])
        tiles = struct.unpack_from("<I", img, ANIM_POOL_TILES - 0x08000000)[0] - 0x08000000
        row = alt_row(t)
        room_entry = struct.unpack_from("<I", img, SP.ROOM_ENTRIES_PTRS - 0x08000000 + 4 * SAMUS_ROOM[0])[0] \
            + 0x3C * SAMUS_ROOM[1]
        ts = img[room_entry - 0x08000000]
        pal_ptr = struct.unpack_from("<I", img, TILESETS - 0x08000000 + 0x14 * ts + 4)[0] - 0x08000000
        want_row = list(struct.unpack_from("<16H", img, pal_ptr + 32 * (row - 2)))
        r["row"] = [row, pal_row(t, row)[1:] == want_row[1:]]
        want(r["row"][1], "Samus: the spare row %d is not the tileset's own", row)
        r["slots"] = []
        for s in slots(t):
            if s["idx"] == 0xFF:
                continue
            things, (bx, by) = seed_things(img, s["idx"])
            if not things:
                continue
            k = s["k"]
            vram = bytes(t.mem(SLOT_VRAM + 0x80 * k, 0x80))
            spr = s["sprite"] if s["sprite"] <= 35 else 0
            frames = [bytes(img[tiles + 0x200 * spr + 0x80 * f:tiles + 0x200 * spr + 0x80 * (f + 1)]) for f in range(4)]
            d = {"k": k, "sprite": s["sprite"], "mars_frame": vram in frames, "bg1": bg1_block(t, bx, by)}
            want(d["mars_frame"] and 0x40 <= d["bg1"] < 0x50, "Samus: slot %d is not MARS's tank: %r", k, d)
            r["slots"].append(d)
        want(len(r["slots"]) == 2, "Samus: the room's slots %r", r["slots"])
        t.shot(os.path.join(out, "M-room.png"))
    finally:
        t.close()
    return r


OUT = [None]


def soma_pickup_pictures(check="soma-pickup-pictures", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    OUT[0] = out
    mut = os.environ.get("SOMA_PICTURES_MUTATE", "")
    name = check + ("-mut-" + mut if mut else "")
    img_path, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                     test_hooks="hero-probe", soma_pickups=SEED,
                                     defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None,
                                     **C.base_opts(base))
    img = open(img_path, "rb").read()
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)
    res["soma"] = soma_session(img_path, img, info, out, want, mut)
    res["samus"] = samus_session(img_path, img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=lambda o: o.hex() if isinstance(o, bytes) else str(o))
    return not problems, res


CHECKS = {"soma-pickup-pictures": soma_pickup_pictures}
