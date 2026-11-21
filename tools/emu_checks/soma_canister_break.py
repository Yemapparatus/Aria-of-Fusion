"""A canister of souls taken as Soma is broken as Aria breaks its soul canisters, and its souls fly out and into him as
Aria's soul flies into him (src/soma/pickups.c P7; docs/design/m8-soma-pickups.md 16): the lead's note of 2026-11-18,
"Are you able to have soul drops resemble breakable canisters as in Aria? with the soul flying out and then flying into
Soma?".

soma-canister-break   The hero image with --soma-pickups (as soma-pickup-pictures builds it: the bare MARS base, the hero
units, the test unit hero-probe). One tracer session, about 50 s:
  A  New with SOMA: the castle first, Aria's own hero there, as the yardstick. Aria's room request into 00-05; its soul
     canister (the pool entity whose update is cvaos 0x08044840) made new to him (its soul's owned nibble cleared), he
     walks to it swinging until it breaks (its +0x0A goes to 1). From that frame, 70 frames of Aria's pool: the soul
     (update 0x080446D4) its speed (+0x20) and turn step (+0x1C) on each frame it flies; the puffs (update 0x0806E524),
     the frame each appears and its place against the canister; when the soul is taken, the songs Aria's music players
     start (gSongTable ids); the soul's 16 x 16 cell as drawn (its OAM entry, VRAM tiles) and Aria's OBJ rows 6-9.
  S  Then the probe's hand-over to the station (his record from Aria's player block) and Fusion's own room load into
     Main Deck room 73 (door 170): the canister of Ghost, Witch, Succubus, Siren (red, blue, yellow, red; new to him),
     his position written into its block (6, 10) for three frames, in which his touch must be refused (round 5,
     m8-soma-pickups.md 32: a canister breaks by a hit, not a touch), then a block beside it, facing it, and B: his
     swing takes it (struct Ht: one taking, by his swing). From the taking, every frame until MARS's box has closed (A pressed once it waits): the
     unit's struct Cb (EWRAM 0x0201A000), the box sprite's pose, the OAM entries in OBJ tiles 0x3C0-0x3FF, the canister
     slot's tiles. Judged:
       - the canister (drawn whole as sprites since round 4, P12: struct Cn +0xC its five entries) drawn until the
         break and gone from its first frame (Px.broken), its tank's BG tiles blank, its BG block left as MARS's touch
         leaves it;
       - Aria's break song (0xA2, measured in A) started through Fusion's track group 4 on the first frame;
       - eight puffs, on frames 0, 2, ..., 14 (A's spacing), within 4 px of the block's middle, each rising half a
         pixel a frame, drawn from Aria's puff cells;
       - four souls leaving SOUL_GAP frames apart; each soul's speed and turn step on its first 30 frames equal to
         Aria's soul's in A, frame for frame; every soul taken inside his box, a burst at him for each; for each new
         soul the songs A heard when Aria's was taken (0xBE, then 0xBC a frame later);
       - sparkles drawn behind each flying soul (every second frame, as in A);
       - row 15's colours exactly Aria's rows' (A's live rows 6, 7, 8) for every index the cells use; each soul's
         16 x 16 cell in OBJ VRAM equal pixel for pixel to Aria's soul cell of A with the colours of its kind's row;
       - MARS's box held (pose 0x3F, not drawn) from the first frame until the last particle is gone, then shown as
         before (its text the four names) and closed with A; his record took the four souls (as before P7);
       - nothing drawn by the unit after the release; lane P's EWRAM past struct Cb (0x0201AF80-0x0201AFFF since round 4, a canary
         written at the arrival) unchanged.
     Then Sector 1 room 52 (door 113), struck by the Winged Skeleton's spear (round 5: his red soul set to it, UP+B
     from two or three blocks away, facing it; never on the spot; struct Ht: taken by a block test of his with a
     missile's action), a canister of five souls of three kinds (red, yellow, red, blue, red), its last
     (Evil Butcher) made his before the touch (its owned nibble put in his record: an owned soul, so Aria's 0xBF; until
     2026-11-18 this was Sector 5 room 50's canister with Grave Keeper last, which A gave him, and Grave Keeper is no
     longer a pickup): five souls taken, five bursts, row 15 holding at most 15 colours with the largest error the unit
     reports (Cb.maxErr2) and every used colour within it of Aria's.
Mutations (SOMA_BREAK_MUTATE): nobreak (SOMA_MUT_PK_BREAK: no break, the box at once, as before P7): S fails
throughout. touch (SOMA_MUT_PK_TOUCH: taken by his touch, a hit does nothing, as before round 5): Main Deck room 73's is
taken while he stands on it, Sector 1 room 52's not by the spear.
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
from .soma_life import Play
from .soma_pickups import box_text, box_model, PK, REC, HT, strike
from .soma_pickups_playtest import box_names, diff

import crossings  # noqa: E402
import layout  # noqa: E402
import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402

SEED = "seeds/soma-pickups.json"
MUT_DEFINES = {"nobreak": "SOMA_MUT_PK_BREAK", "touch": "SOMA_MUT_PK_TOUCH"}
C_SOUL = 0x03006205                       # combat.c struct Cmb +5: the red soul equipped (Aria's index, 0 none)
ARRIVAL = "fusion:s4-s5-tube-s4"
P0, SLOT = 0x020004E4, 0x84
CANISTER, SOUL, PUFF = 0x08044840, 0x080446D4, 0x0806E524
INFO = [0x03005360, 0x030053E0, 0x03005420, 0x030054B0, 0x03005460, 0x030052E0, 0x03005320, 0x030053A0]
SONGS = 0x0827CD38                        # Aria's gSongTable (vanilla), 8 bytes a song
ABILITY_OWN = 0x0201325C + 0x136          # Aria's player block: ability souls' owned nibbles
CB = 0x0201A000                           # pickups.c struct Cb (to 0x0201AE5B): souls at +0xE0 (36 B), puffs +0x194
S0, SS, P_0, C0 = 0xE0, 36, 0x194, 0xC5C
CANARY = (0x0201AF80, 0x80)              # round 4: 0x0201AE80-0x0201AF7F is the box text (TX)
PX = 0x03006660
SND = 0x030062C0                          # sound.c: +0x80 + 4 g the Aria header group g last got
SLOT_VRAM = 0x06004A00
ROOMS = [(0, 73, 170, 6, 10), (1, 52, 113, 13, 7)]
SOUL_GAP = 8
DIMS = {0: ([8, 16, 32, 64], [8, 16, 32, 64]), 1: ([16, 32, 32, 64], [8, 8, 16, 32]),
        2: ([8, 8, 16, 32], [16, 32, 32, 64])}


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def u32(d, o):
    return int.from_bytes(d[o:o + 4], "little")


def rgb(c):
    return (c & 31, (c >> 5) & 31, (c >> 10) & 31)


def tile_px(b):
    return [[(b[y * 4 + x // 2] >> (4 * (x & 1))) & 15 for x in range(8)] for y in range(8)]


def cell16(vram, tile):
    """16 x 16 colour indices of a 2D-mapped OBJ cell at `tile` (32 tiles a row)."""
    out = [[0] * 16 for _ in range(16)]
    for ty in range(2):
        for tx in range(2):
            n = tile + 32 * ty + tx
            px = tile_px(vram[32 * n:32 * n + 32])
            for y in range(8):
                out[8 * ty + y][8 * tx:8 * tx + 8] = px[y]
    return out


def oam_list(oam):
    out = []
    for i in range(128):
        a0, a1, a2 = (oam[i * 8 + k] | oam[i * 8 + k + 1] << 8 for k in (0, 2, 4))
        if (a0 & 0x300) == 0x200:
            continue
        out.append({"i": i, "x": a1 & 0x1FF, "y": a0 & 0xFF, "w": DIMS[a0 >> 14][0][a1 >> 14],
                    "h": DIMS[a0 >> 14][1][a1 >> 14], "tile": a2 & 0x3FF, "pal": a2 >> 12, "hf": (a1 >> 12) & 1,
                    "vf": (a1 >> 13) & 1})
    return out


OWN = {"item": 0x38, "weapon": 0x58, "armor": 0x93, "red soul": 0xC0, "blue soul": 0xF8, "yellow soul": 0x112,
       "ability soul": 0x136}
OWN2 = {"red soul": 0xDC, "blue soul": 0x105, "yellow soul": 0x124}


def give_model(rec, things):
    """His player block (Aria's, from +0x10 of his record) after the things are given as Aria's own room pickup gives
    them (cvaos sub_080441F8; pickups.c give): a count under 9 up by one; a soul's owned nibble (index byte - 1 for
    every kind, blue too) likewise while its two nibbles total under 9; an ability soul also switched on (+0x13A)."""
    b = bytearray(rec)
    for kind, i in things:
        if kind not in OWN2 and kind != "ability soul":
            if b[OWN[kind] + i] < 9:
                b[OWN[kind] + i] += 1
            continue
        if kind == "blue soul":
            i -= 1          # Aria's SoulInventory_GetSoulTotal: blue soul b at nibble b - 1 (m9-soma-menu.md 6), not b
        nib = (b[OWN[kind] + i // 2] >> (4 * (i & 1))) & 15
        nib2 = (b[OWN2[kind] + i // 2] >> (4 * (i & 1))) & 15 if kind in OWN2 else 0
        if nib + nib2 < 9:
            b[OWN[kind] + i // 2] = (b[OWN[kind] + i // 2] + (0x10 if i & 1 else 1)) & 0xFF
        if kind == "ability soul":
            b[0x13A + (i >> 3)] |= 1 << (i & 7)
    return bytes(b)


def song_ids(img, delta):
    tab = SONGS + delta - 0x08000000
    return {u32(img, tab + 8 * i): i for i in range(495)}, (lambda i: u32(img, tab + 8 * i))


def castle(t, P, delta, ids, want):
    """Aria's own canister in 00-05 broken by Aria's own Soma: the yardstick."""
    r = {}
    ok = SB.to_room(AP.Play(t, P), t, False, (0, 5), (215, 300))
    want(ok, "00-05 was not entered")
    t.run(20)
    can = [e for e in range(0x49, 0xD0) if (t.read(P0 + e * SLOT, 32) & ~1) - delta == CANISTER]
    want(len(can) == 1, "00-05 holds %d canisters of Aria's", len(can))
    if not can:
        return r
    a = P0 + can[0] * SLOT
    r["kind"], r["soul"] = t.read(a + 0x36, 8), t.read(a + 0x32, 16)
    want(r["kind"] == 3, "00-05's canister is not an ability soul's (%r)", r["kind"])
    b = t.read(ABILITY_OWN + r["soul"] // 2, 8)
    t.write(ABILITY_OWN + r["soul"] // 2, 8, b & (0xF0 if r["soul"] % 2 == 0 else 0x0F))
    pal = bytes(t.mem(0x05000200, 512))             # before the break: Aria's window for a new soul dims them
    r["rows"] = {k: [pal[32 * k + 2 * i] | pal[32 * k + 2 * i + 1] << 8 for i in range(16)] for k in (6, 7, 8, 9)}
    for k in range(240):
        if t.read(a + 0x0A, 8) or not t.read(a, 32):
            break
        dx = AP.AC.sx(t.read(a + 0x42, 16)) - AP.AC.sx(t.read(P0 + 0x42, 16))
        side = "RIGHT" if dx > 0 else "LEFT"
        t.keys(side + "+B" if (k % 8) < 2 else side)
        t.run(1)
    t.keys("none")
    r["broke_after"] = k
    want(t.read(a + 0x0A, 8) == 1, "Aria's Soma did not break 00-05's canister in %d frames", k)
    cx, cy = s32(t.read(a + 0x40, 32)) / 65536, s32(t.read(a + 0x44, 32)) / 65536   # its place at the break
    soul, puffs, taken, songs, cell = [], {}, None, [], None
    for f in range(70):
        pool = bytes(t.mem(P0 + 0x49 * SLOT, SLOT * 0x87))
        mus = [t.read(INFO[q], 32) for q in range(8)]
        songs.append([ids.get(h, 0) for h in mus])
        here = False
        for j in range(0x87):
            d = pool[j * SLOT:(j + 1) * SLOT]
            upd = u32(d, 0)
            if not upd:
                continue
            fn = (upd & ~1) - delta
            if fn == SOUL and not d[0x59] & 8:
                here = True
                soul.append({"f": f, "spd": u32(d, 0x20), "turn": u32(d, 0x1C), "ang": u32(d, 0x18) & 0xFFFF,
                             "x": s16(d[0x42] | d[0x43] << 8), "y": s16(d[0x46] | d[0x47] << 8)})
            elif fn == PUFF and (0x49 + j) not in puffs:
                puffs[0x49 + j] = {"f": f, "dx": s32(u32(d, 0x40)) / 65536 - cx,
                                   "dy": s32(u32(d, 0x44)) / 65536 - cy}
        if soul and not here and taken is None:
            taken = f
        if cell is None and here and len(soul) >= 4:   # its drawing of the frame before: at its place then
            px, py = soul[-2]["x"] - 8, soul[-2]["y"] - 8
            oam = oam_list(bytes(t.mem(0x07000000, 1024)))
            ring = [o for o in oam if o["w"] == 16 and o["h"] == 16 and o["pal"] == 9 and not o["hf"] and not o["vf"]
                    and abs(o["x"] - px) <= 1 and abs(o["y"] - py) <= 1]
            if ring:
                cell = cell16(bytes(t.mem(0x06010000, 0x8000)), ring[0]["tile"])
        t.run(1)
    r["soul_seq"] = [(s["spd"], s["turn"]) for s in soul]
    r["puffs"] = sorted(puffs.values(), key=lambda p: p["f"])
    r["taken"] = taken
    r["cell"] = cell
    # the songs: the break's (already started on the frame the break was seen) and those started at the taking
    r["break_songs"] = songs[0]
    r["taken_songs"] = [songs[f] for f in range(taken, min(taken + 3, len(songs)))] if taken is not None else []
    want(len(soul) >= 30, "Aria's soul flew %d frames before it was taken (30 judged)", len(soul))
    want(taken is not None, "Aria's soul was not taken in 70 frames")
    want(162 in songs[0], "Aria's break song 0xA2 not playing at the break: %r", songs[0])
    want(len(r["puffs"]) == 9 and [p["f"] for p in r["puffs"]] == list(range(1, 18, 2))
         and all(abs(p["dx"]) <= 4 and abs(p["dy"] + 24) <= 5 for p in r["puffs"]),
         "Aria's puffs (nine, on the odd frames after the break, within 4 px of 24 px above its foot): %r", r["puffs"])
    want(cell is not None, "Aria's flying soul's cell was not seen drawn")
    if taken is not None and len(songs) > taken + 1:
        want(songs[taken][2] == 0xBE and songs[taken + 1][2] == 0xBC, "the songs at Aria's taking: %r",
             r["taken_songs"])
    for f in range(200):                             # Aria's window for a new soul: A once it takes keys
        t.keys("A" if f % 20 < 3 else "none")
        t.run(1)
    t.keys("none")
    t.run(30)
    return r


def station_room(t, img, delta, header, out, want, spot, things, names, castle_r, tag, how="swing"):
    area, room, door, bx, by = spot
    r = {"room": tag, "loaded": Q.load_room_from(t, area, door)}
    want(r["loaded"] == [area, room], "%s: not in room %d/%d: %r", tag, area, room, r["loaded"])
    t.run(10)
    k_slot = [k for k in range(3) if t.read(PX, 8) >> k & 1]
    rec0 = bytes(t.mem(REC + 0x10, 0x190))
    side = next((d for d in (-2, 2, -3, 3) if Q.block(t, 0x18, bx + d, by) == 0), -2)
    t.write(Q.F_X, 16, (bx + side) * 64 + 32)     # beside it until the camera stands still, then onto it
    t.write(Q.F_Y, 16, (by + 1) * 64 - 1)
    t.run(20)
    still, last = 0, None
    for _ in range(150):
        t.run(1)
        cam = (t.read(0x03001228, 16), t.read(0x0300122A, 16))
        still = still + 1 if cam == last else 0
        last = cam
        if still >= 10:
            break
    r["side"] = side
    ht0 = bytes(t.mem(HT, 16))
    if how == "spear":                            # round 5: the Winged Skeleton's spear thrown from where he stands
        t.write(C_SOUL, 8, 1)                     # combat.c struct Cmb +5: the red soul (1, the Winged Skeleton)
        t.write(REC + 0x10 + 0x0D, 8, 1)
        face = "RIGHT" if side < 0 else "LEFT"
        t.keys(face)
        t.run(1)
        t.keys("none")
        t.run(3)
        r["strike"] = {"touched": bool(t.read(Q.LAST_TANK, 16)), "refused": 0, "from": side}
        t.keys("UP+B")
        t.run(2)
        t.keys("none")
    else:                                         # round 5: on it (the touch refused), then his swing
        r["strike"] = strike(t, bx, by)
        want(r["strike"]["refused"] > 0, "%s: his touch was not refused: %r", tag, r["strike"])
    want(not r["strike"]["touched"], "%s: taken before his hit: %r", tag, r["strike"])
    rows, touched, closed, text, souls_seq, seen = [], None, None, None, {}, None
    shots = {7, 9, 13, 17, 25, 35, 45, 55, 62, 66}
    for f in range(900):
        lt = t.read(Q.LAST_TANK, 16)
        if touched is None and lt:
            touched = f
        if touched is not None:
            cb = bytes(t.mem(CB, 0x200))
            spr = bytes(t.mem(Q.SPRITES, 24 * 0x38))
            ban = [(spr[i * 0x38 + 0x24], spr[i * 0x38] | spr[i * 0x38 + 1] << 8)
                   for i in range(24) if spr[i * 0x38] & 1 and spr[i * 0x38 + 0x1D] == 0x21]
            oam = [o for o in oam_list(bytes(t.mem(0x07000000, 1024))) if o["tile"] >= 0x380]
            mine = [o for o in oam if o["pal"] in (14, 15)]
            souls = [{"x": s32(u32(cb, S0 + SS * k)) / 65536, "y": s32(u32(cb, S0 + 4 + SS * k)) / 65536,
                      "spd": u32(cb, S0 + 0x10 + SS * k), "turn": cb[S0 + 0x16 + SS * k] | cb[S0 + 0x17 + SS * k] << 8,
                      "st": cb[S0 + 0x1A + SS * k], "var": cb[S0 + 0x1B + SS * k], "new": cb[S0 + 0x1C + SS * k],
                      "launch": cb[S0 + 0x1F + SS * k]} for k in range(cb[1])]
            for k, s in enumerate(souls):
                if s["st"] == 1:
                    souls_seq.setdefault(k, []).append((s["spd"], s["turn"]))
            puffs = [{"x": s32(u32(cb, P_0 + 12 * i)) / 65536, "y": s32(u32(cb, P_0 + 4 + 12 * i)) / 65536,
                      "on": cb[P_0 + 8 + 12 * i]} for i in range(9)]
            if cb[0] and seen is None and (cb[4] | cb[5] << 8) >= 5:   # the colours and tiles while ours (the box
                                                                         # takes them after the release)
                seen = (bytes(t.mem(0x050003C0, 64)), bytes(t.mem(0x06010000, 0x8000)))
            rows.append({"f": f - touched, "on": cb[0], "n": cb[1], "launched": cb[2], "arrived": cb[3],
                         "t": cb[4] | cb[5] << 8, "held": cb[8], "puffs_made": cb[9], "sparks": cb[0xA] | cb[0xB] << 8,
                         "bursts": cb[0xC], "song": cb[0x26] | cb[0x27] << 8, "banner": ban, "mine": len(mine),
                         "entries": cb[0x24] | cb[0x25] << 8, "prep": cb[0x2B], "prepAt": cb[0xBF],
                         "fc": t.read(0x03000BE5, 8),
                         "cam": [t.read(0x03001228, 16) >> 2, t.read(0x0300122A, 16) >> 2],
                         "slot_zero": [not any(t.mem(SLOT_VRAM + 0x80 * k, 0x80)) for k in k_slot],
                         "broken": t.read(PX + 0xC, 8), "souls": souls, "puffs": puffs,
                         "cn": t.read(0x0300650C, 8),   # round 4, P12: the canister's sprite entries drawn
                         "snd": [t.read(SND + 0x80 + 4 * g, 32) for g in (3, 4)],
                         "sparks_drawn": len([o for o in mine if o["w"] == 8]),
                         "rings": len([o for o in mine if o["w"] == 16])})
            if f - touched in shots:
                t.shot(os.path.join(out, "S-%s-f%03d.png" % (tag, f - touched)))
            if ban and ban[0][0] == 0x18 and text is None:
                text = box_text(t)
                t.shot(os.path.join(out, "S-%s-box.png" % tag))
            if f - touched > 5 and not lt:
                closed = f - touched
                break
        t.keys("A" if touched is not None and rows and rows[-1]["banner"] and rows[-1]["banner"][0][0] == 0x18
               and f % 20 == 10 else "none")
        t.run(1)
    t.keys("none")
    t.run(10)
    rec1 = bytes(t.mem(REC + 0x10, 0x190))
    r["rec"] = diff(rec0, rec1)
    model = give_model(rec0, things)
    r["rec_model"] = diff(rec0, model)
    r["rec_model_ok"] = diff(model, rec1) == {}
    r["touched"], r["closed"], r["text"] = touched, closed, text
    want(touched is not None and closed is not None, "%s: the canister was not taken and its box not closed (%r, %r)",
         tag, touched, closed)
    ht1 = bytes(t.mem(HT, 16))
    r["hit"] = {"takes": (ht1[4] - ht0[4]) & 0xFF, "by": ht1[7], "caa": ht1[0xC]}
    # (round 6's playtest batch, m8-soma-pickups.md 47: a soul's box strikes a canister too, by 3, which the spear's
    # box may do before its missile's block test, by 2 with action 8)
    want(r["hit"]["takes"] == 1 and (r["hit"]["by"] in (1, 2) if how == "swing"
                                     else r["hit"] in (dict(r["hit"], by=2, caa=8), dict(r["hit"], by=3, caa=0))),
         "%s: not taken by his %s (struct Ht: by 1 his swing's box, 2 a block test of his, action 8 a missile's, 3 a "
         "soul's box) %r", tag, how, r["hit"])
    if not rows:
        return r
    cbm = bytes(t.mem(CB, 0xE5C))
    r["seen"] = seen
    n = len(things)
    r["n"], r["palN"], r["maxErr2"], r["cells"], r["failed"] = cbm[1], cbm[0xE], cbm[0x1C] | cbm[0x1D] << 8, \
        cbm[0xD], cbm[0xF]

    want(r["n"] == n and r["failed"] == 0, "%s: the unit took %d souls of %d, %d cells did not fit", tag, r["n"], n,
         r["failed"])
    k0 = next((i for i, x in enumerate(rows) if x["t"] >= 1), None)   # the break (the step of t 0) has run
    r["break_row"] = k0
    want(k0 is not None and k0 <= 16, "%s: the break came %r frames after the touch (its preparation: a part a frame)",
         tag, k0)
    rel = next((i for i, x in enumerate(rows) if x["held"] == 2), len(rows) - 1)
    r["late"] = [x["f"] for i, x in enumerate(rows[1:rel + 1], 1) if (x["fc"] - rows[i - 1]["fc"]) & 0xFF != 1]
    want(not r["late"], "%s: frames of Fusion's ran late (its frame counter stood still) after the touch: %r", tag,
         r["late"])
    if k0 is None:
        return r
    before, first = rows[k0 - 1], rows[k0]
    r["first"] = {k: first[k] for k in ("on", "held", "slot_zero", "broken", "song", "banner", "snd")}
    r["first"]["cn"], r["cn_before"] = first["cn"], before["cn"]
    want(before["cn"] == 5 and first["on"] == 1 and first["slot_zero"] and all(first["slot_zero"]) and first["broken"]
         and first["cn"] == 0,
         "%s: the canister (P12: drawn whole as sprites, its BG tiles blank) not there until the break, then gone: "
         "entries %r, then %r", tag, before["cn"], r["first"])
    want(first["song"] == 0xA2 and first["snd"][1] == header(0xA2),
         "%s: Aria's break song 0xA2 not started through Fusion's group 4 at the break: %r", tag, r["first"])
    # puffs: eight, two frames apart from the first frame, around the block's middle, rising half a pixel a frame
    seq = rows[k0:k0 + 24]
    r["puff_t"] = [x["t"] - 1 for i, x in enumerate(seq) if x["puffs_made"] > (seq[i - 1]["puffs_made"] if i else 0)]
    want(r["puff_t"] == [p["f"] for p in castle_r.get("puffs", [])], "%s: puffs made on frames %r, Aria's on %r", tag,
         r["puff_t"], [p["f"] for p in castle_r.get("puffs", [])])
    mx, my = bx * 16 + 8, by * 16 + 8
    kp = k0 + 1                                       # the first puff's row (made at t 1)
    p0 = rows[kp]["puffs"][0]
    want(abs(p0["x"] - mx) <= 4 and abs(p0["y"] - my) <= 4, "%s: the first puff at %r, not within 4 px of %r", tag,
         p0, (mx, my))
    rise = [rows[kp + k]["puffs"][0]["y"] for k in range(6)]
    want(all(abs((rise[k] - rise[k + 1]) - 0.5) < 1e-6 for k in range(5)), "%s: the first puff's rise %r", tag, rise)
    # the souls: launched SOUL_GAP apart; each one's speed and turn step as Aria's soul's, frame for frame
    r["launches"] = [s["launch"] for s in rows[-1]["souls"]]
    want(r["launches"] == [SOUL_GAP * k for k in range(n)], "%s: the souls left at %r", tag, r["launches"])
    aria = castle_r.get("soul_seq", [])[:30]
    for k in range(n):
        seq = souls_seq.get(k, [])[:30]
        want(len(seq) == 30 and seq == aria, "%s: soul %d's speed and turn %r, Aria's %r", tag, k, seq[:6], aria[:6])
    last = rows[-1]
    want(last["arrived"] == n and last["bursts"] == n, "%s: %d souls taken, %d bursts, of %d", tag, last["arrived"],
         last["bursts"], n)
    # every soul taken inside his box (12 x 28 px, the soul's 16 x 16 touching it)
    hx, feet = (t.read(Q.F_X, 16) >> 2), (t.read(Q.F_Y, 16) >> 2)
    for k, s in enumerate(last["souls"]):
        want(s["st"] == 2 and abs(s["x"] - hx) < 14 + 1 and s["y"] - 8 < feet + 1 and s["y"] + 8 > feet - 29,
             "%s: soul %d taken at %r, he at %r", tag, k, s, (hx, feet))
    # the songs at each taking: new souls Aria's 0xBE then 0xBC, owned ones 0xBF (A measured the new ones)
    takes = [i for i in range(1, len(rows)) if rows[i]["arrived"] > rows[i - 1]["arrived"]]
    r["takes"] = takes
    for i in takes:
        k = rows[i]["arrived"] - 1
        new = rows[i]["souls"][k]["new"]
        got = [rows[i]["song"], rows[i + 1]["song"] if i + 1 < len(rows) else None]
        if new:
            want(got == [0xBE, 0xBC] and rows[i + 1]["snd"][0] == header(0xBC),
                 "%s: soul %d (new) taken with songs %r", tag, k, got)
        else:
            want(got[0] == 0xBF and rows[i]["snd"][0] == header(0xBF), "%s: soul %d (his) taken with songs %r", tag,
                 k, got)
    # sparkles drawn while souls fly
    flying = [x for x in rows if any(s["st"] == 1 for s in x["souls"])]
    nfly = [sum(1 for s in x["souls"] if s["st"] == 1 and 8 <= s["x"] - x["cam"][0] < 232
                and 8 <= s["y"] - x["cam"][1] < 152) for x in flying]
    flying = [x for x, k in zip(flying, nfly) if k]
    nfly = [k for k in nfly if k]
    want(flying and all(x["entries"] > 2 * k for x, k in zip(flying[2:], nfly[2:])) and rows[-1]["sparks"] >= n * 10
         and any(x["mine"] > 0 for x in flying), "%s: sparkles: entries %r for %r souls flying, %d made", tag,
         [x["entries"] for x in flying[:8]], nfly[:8], rows[-1]["sparks"])
    # the box: held unseen while the sequence runs, then shown with his names, then closed
    seq_rows = [x for x in rows[1:] if x["on"]]
    want(seq_rows and all(x["banner"] and x["banner"][0][0] == 0x3F and x["banner"][0][1] & 4 for x in seq_rows)
         and rows[-1]["held"] == 2,
         "%s: MARS's box not held unseen while the souls flew: %r", tag,
         [x["banner"] for x in seq_rows if not (x["banner"] and x["banner"][0][0] == 0x3F)][:4])
    after = [x for x in rows if not x["on"] and x["f"] > 1]
    want(after and all(x["entries"] == 0 for x in after), "%s: the unit drew after the release", tag)
    want(any(x["banner"] and x["banner"][0][0] == 0x18 and not x["banner"][0][1] & 4 for x in after),
         "%s: MARS's box was not shown after the release", tag)
    want(text is not None and box_names(text[:2], names), "%s: the box %r does not list %r", tag, text, names)
    want(r["rec_model_ok"], "%s: the canister changed his record %r, not as Aria's own taking would (%r)", tag,
         r["rec"], r["rec_model"])
    r["frames"] = len(rows)
    r["seen_at"] = bool(seen)
    r["release"] = seq_rows[-1]["f"] + 1 if seq_rows else None
    r["rows_sample"] = rows[:3] + rows[-3:]
    r["early"] = [{k: x[k] for k in ("f", "t", "prep", "prepAt", "fc", "held", "entries")} for x in rows[:16]]
    return r, cbm


def colours_and_cells(t, want, r, cbm, castle_r, exact, tag):
    """Rows 15 and 14 (read while the sequence ran) against Aria's rows (A's live palette) for every index the cells
    use; each soul's 16 x 16 cell (OBJ VRAM, read then) against Aria's soul cell of A, pixel for pixel, in its kind's
    colours."""
    rows = castle_r.get("rows", {})
    if not rows or not r.get("seen"):
        want(r.get("seen"), "%s: the palette and tiles were not read while the sequence ran", tag)
        return
    palb, vram = r["seen"]
    pal = {14: [palb[2 * i] | palb[2 * i + 1] << 8 for i in range(16)],
           15: [palb[32 + 2 * i] | palb[33 + 2 * i] << 8 for i in range(16)]}
    masks = [cbm[0xB0 + 2 * v] | cbm[0xB1 + 2 * v] << 8 for v in range(4)]
    slots = cbm[0xBC]                    # P9: bits 0-3 the first sprite slot taken, 4-7 the second (0xF none)
    want(slots == 0x67, "%s: the break took sprite slots %02x, not 7 and 6 (the room's set leaves both)", tag, slots)
    row_of = [8 + ((slots >> 4) if cbm[0xB8 + v] else (slots & 15)) for v in range(4)]
    worst = 0
    for v in range(4):
        for i in range(1, 16):
            if masks[v] >> i & 1:
                a, c = rgb(rows[6 + v][i]), rgb(pal[row_of[v]][cbm[0x70 + 16 * v + i]])
                worst = max(worst, sum((x - y) ** 2 for x, y in zip(a, c)))
    r["worst_err2"], r["rows_used"], r["slots"] = worst, sorted({row_of[v] for v in range(4) if masks[v]}), slots
    if exact:
        want(worst == 0, "%s: rows 14-15's colours differ from Aria's rows (worst %d squared)", tag, worst)
    else:
        want(worst <= r["maxErr2"], "%s: rows 14-15's colours: worst %d squared, the unit's %d", tag, worst,
             r["maxErr2"])
    cell = castle_r.get("cell")
    if not cell:
        return
    cells = [(cbm[C0 + 4 + 8 * i] | cbm[C0 + 5 + 8 * i] << 8, cbm[C0 + 8 * i], cbm[C0 + 1 + 8 * i], cbm[C0 + 2 + 8 * i],
              cbm[C0 + 3 + 8 * i]) for i in range(cbm[0xD])]
    ring = [c for c in cells if c[3] == 0x22 and (c[1], c[2]) == (0x10, 0x30)]
    kinds = {sl["var"] for sl in r["rows_sample"][-1]["souls"]}
    want(ring and {c[4] for c in ring} == kinds, "%s: the souls' cells %r for kinds %r", tag, ring, kinds)
    bad = 0
    for tile, _, _, _, var in ring:
        ours = cell16(vram, tile)
        for y in range(16):
            for x in range(16):
                a = cell[y][x]
                if (a == 0) != (ours[y][x] == 0):
                    bad += 1
                elif a and exact and rgb(pal[row_of[var]][ours[y][x]]) != rgb(rows[6 + var][a]):
                    bad += 1
    r["soul_cells"] = len(ring)
    r["soul_cell_bad_pixels"] = bad
    want(bad == 0, "%s: %d pixels of the souls' cells differ from Aria's soul cell", tag, bad)


def soma_canister_break(check="soma-canister-break", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_BREAK_MUTATE", "")
    img_path, info = C.build_variant(check + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                                     hero_screen=True, hero_units=True, test_hooks="hero-probe", soma_pickups=SEED,
                                     defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None,
                                     **C.base_opts(base))
    img = open(img_path, "rb").read()
    delta = layout.load().aria_delta
    ids, header_of = song_ids(img, delta)
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    seed = SP.load(SEED)
    aria = SP.aria_rom()
    gets = SP.resolve_gets(seed, aria)
    nm = SP.names(aria)
    specs = []
    for spot in ROOMS:
        k = [i for i, s in enumerate(seed["spots"])
             if (s["area"], s["room"], s.get("x"), s.get("y")) == (spot[0], spot[1], spot[3], spot[4])]
        want(len(k) == 1, "the seed row of %r", spot)
        things = gets[k[0]] if k else []
        specs.append((spot, things, [nm[a][b] for a, b in things]))
    want(len(specs[0][1]) == 4 and len(specs[1][1]) == 5, "the two canisters hold %r", [len(s[1]) for s in specs])
    p = Play.__new__(Play)
    p.t = T.Tracer(img_path, os.path.join(out, "tmp"), timeout=110)
    p.delta, p.pages = delta, {}
    t = p.t
    P = []
    try:
        p.new()
        p.wait_aria()
        cr = castle(t, P, delta, ids, want)
        res["castle"] = {k: v for k, v in cr.items() if k != "cell"}
        t.shot(os.path.join(out, "A-castle.png"))
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        want(p.put_record(bytes(block), 100, 80) is not None, "the probe could not write his record")
        model = crossings.resolve(crossings.load(), layout.load())
        aid = p.exit_to(crossings.parse_arrival(ARRIVAL, model))
        want(aid is not None and p.fusion_lit(), "no arrival on the station (%r)", aid)
        for a in range(CANARY[0], CANARY[0] + CANARY[1], 4):
            t.write(a, 32, 0x5A5A5A5A)
        res["rooms"] = []
        for (spot, things, names), exact in zip(specs, (True, False)):
            tag = "%d-%d" % (spot[0], spot[1])
            if not exact and things:                 # the last soul made his: Aria's 0xBF for an owned one
                kind, i = things[-1]
                a = REC + 0x10 + OWN[kind] + i // 2
                t.write(a, 8, t.read(a, 8) + (0x10 if i & 1 else 1))
            got = station_room(t, img, delta, header_of, out, want, spot, things, names, cr, tag,
                               "swing" if exact else "spear")
            if isinstance(got, tuple):
                r, cbm = got
                colours_and_cells(t, want, r, cbm, cr, exact, tag)
            else:
                r = got
            r.pop("seen", None)
            if not exact:
                last = (r.get("rows_sample") or [{}])[-1].get("souls", [])
                r["owned_taken"] = sum(1 for sl in last if not sl.get("new"))
                want(r["owned_taken"] == 1, "%s: not one soul of his among the five (%r)", tag, r["owned_taken"])
            res["rooms"].append(r)
        res["canary"] = bytes(t.mem(*CANARY)).hex()
        want(res["canary"] == "5a" * CANARY[1], "lane P's EWRAM past struct Cb was written")
    finally:
        t.close()
    for m in P:
        want(False, m)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=lambda o: o.hex() if isinstance(o, bytes) else str(o))
    return not problems, res


CHECKS = {"soma-canister-break": soma_canister_break}
