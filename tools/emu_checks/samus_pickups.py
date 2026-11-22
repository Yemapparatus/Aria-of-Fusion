"""The Samus playtest mode's pickups (src/samus/pickups.c; docs/design/m7-samus-pickups.md): while she is the hero, in
an image built with --samus-pickups, every castle room pickup of the approved table is a Fusion item.

samus-pickups-mars-demo   Three tracer sessions, each under a minute, on cold-boot arrivals into the castle (00-00) on
the MARS demo base, so that she starts from Fusion's empty new game (99 of 99 energy, nothing else) and every figure
and bit below starts at zero:
  M  the mode's image (--samus-pickups seeds/samus-pickups.json), SAMUS:
     00-05: two room pickups and the soul canister. Judged before anything is taken: the two are Fusion items (the
        unit's update, their flags 17 and 64, the table's Missile Tank and Energy Tank), each set up in a cell of
        Aria's item-icon cache whose tiles in OBJ VRAM are one of the four frames of that item in MARS's own graphics
        (read from the image's Fusion half) through the item's colour map, drawn by an OAM entry at that cell in the
        row of hers the build chose for it (Aria row 2 or 3, which must hold Fusion's common OBJ rows 3 and 4, read
        from the image), every pixel's colour as drawn within the build's largest error for that item of MARS's own
        colour for it (MARS's palettes read from the image); the canister is Aria's.
        The missile tank, then the energy tank, each touched (she is held on it for a few frames): her missiles and
        their maximum rise by the seed's missile-tank figure (MARS's TankIncrements, read from the image through its
        pointer), her energy maximum by the energy-tank figure with her energy filled to it, and Aria's HUD words
        follow; the entity goes, its flag (EWRAM 0x02000360) is set, Aria's item box is asked for the item's name, and
        her sound bridge starts Fusion's message pop-up (0x14).
        The canister, broken by her beam: the Fusion item the table gives it (Missiles) comes out, an entity of ours
        with the canister's flag (1); touched, it sets the Missiles bit of her equipment and of MARS's
        PermanentUpgrades, adds the seed's missile-data figure, sets flag 1, and starts Fusion's item jingle (0x10)
        on her bridge with Aria's music (player 0) paused, which goes on again once the jingle is over.
     01-06: the Wide Beam (a weapon spot, flag of the table), drawn as above; touched, the beam bit of her equipment and of
        PermanentUpgrades; her pause page, opened before and after, shows WID only after (the page's owned bits).
     06-09: the Plasma Beam, which MARS draws with its other palette (palette 1), drawn as above.
     05-04: a money bag's spot, a Power Bomb Tank, drawn as above: her power bombs and maximum rise by the seed's
        figure.
     00-05 again (she left it for 01-06 and 05-04): none of its three comes back (no entity for flags 17, 64 or 1, no
        canister), and the three flags are still set.
  S  the mode's image with SOMA as the hero: in 00-05, 01-06 and 05-04 every room pickup is Aria's own (its update is
     Aria's, none is the unit's) and the unit made none.
  P  the same rooms on the image without the option (the demo's own build, cold-boot arrival), SAMUS: every room
     pickup is Aria's own, and none is the unit's: what the option changes, and only with it.
     Then (2026-11-16, the lead: "Giant Bat did not spawn from the canister after Balore in addition to Screw Attack")
     08-00, on the pillar its canister stands on: broken by her beam, its item is her Screw Attack, and taking it lets
     the canister's own soul out (the seed's "soul"): the unit's count at PK+0x24 rises by one and Aria's soul
     inventory (EWRAM 0x02013260-0x0201339F) changes as the soul is absorbed (measured: two bytes).
     Then (2026-11-16, the lead: "item pickup jingles are interuptted if another sound occurs during it") the
     missiles just taken are fired (R held, aimed diagonally down with L and DOWN, so that each bursts on the floor)
     every 8 frames for the first 120 frames of their jingle: one of her sounds of two tracks (the burst, 0xD0) is
     asked for, and the jingle still runs its own length to Aria's music (at least 400 frames; 416 undisturbed).
Mutations (SAMUS_PICKUPS_MUTATE): noflag (SM_PK_MUT_NO_FLAG: the flag is not set when one is taken) -> the items come
back in 00-05; aria (SM_PK_MUT_ARIA: every room pickup stays Aria's) -> M fails throughout; nosoul (SM_PK_MUT_NO_SOUL:
the canister's soul is not let out) -> the 08-00 step fails; jingle (SM_MUT_JINGLE_OPEN: her sounds go to the
jingle's player again) -> her missile ends the jingle.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import samus_breakables as SB_
from . import samus_life as SL
from .crossing_progress import aria_room_request

import layout  # noqa: E402
import samus_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402

SEED = "seeds/samus-pickups.json"
P0, SLOT = 0x020004E4, 0x84
POOL_FIRST, POOL_LAST = 0x49, 0xCF
ARIA_ITEM, ARIA_CANISTER = 0x08043DD0, 0x08044840      # Aria's own pickup updates (vanilla)
SBUF = 0x02035800                                      # her Fusion IWRAM buffer
EQ, PERM, SD = SBUF + 0x1310, SBUF + 0x3B, SBUF + 0x1244
BLK = 0x0201325C
FLAGS = 0x02000360
ICON_IDS, ICON_BUF, ICON_VRAM = 0x020115C8, 0x020115D8, 0x06013800
PK = 0x0203DCC0
SND = 0x0203F300
CAM_X, CAM_Y = 0x0200A09A, 0x0200A09E
PLAYERS = {0: 0x03005360, 1: 0x030053E0}               # Aria's music players 0 (its music) and 1 (gMPlayTable)
PAUSE = 0x80000000
U = {"Missiles": 2, "Wide Beam": 14, "Plasma Beam": 17, "Missile Tank": 24, "Energy Tank": 25, "Power Bomb Tank": 26}


def W_x(t):
    return sx(t.read(0x020004E4 + 0x42, 16)) + t.read(CAM_X, 16)


def W_y(t):
    return sx(t.read(0x020004E4 + 0x46, 16)) + t.read(CAM_Y, 16)


def flag_at(room, x, y):
    """The collected flag of the room pickup at (room, x, y), from the user's Aria ROM (tools/samus_pickups.py)."""
    for r in SP.rom_pickups():
        if (r["room"], r["x"], r["y"]) == (room, x, y):
            return r["flag"]
    raise RuntimeError("no room pickup at %s %d, %d" % (room, x, y))


WIDE = ("01-06", 448, 120)                             # the table: Wide Beam (a weapon spot)
PLASMA = ("06-09", 720, 120)                           # the table: Plasma Beam, drawn by MARS with palette 1
PBT = ("05-04", 192, 328)                              # the table: Power Bomb Tank (a money bag's spot)
GIANT_BAT = ("08-00", 80, 128)                         # the table: Screw Attack, and the canister's soul too
SOULS = (0x02013260, 0x140)                            # Aria's soul inventory and ability bits (gEwramData +0x13260)


def sx(v):
    return v - 0x10000 if v & 0x8000 else v


def pool(t, delta, ours):
    """Aria's pickup pool: slot, update (vanilla, or "ours"), state, flag, room position, cache cell, frame shown."""
    out = []
    cam = (t.read(CAM_X, 16), t.read(CAM_Y, 16))
    for e in range(POOL_FIRST, POOL_LAST + 1):
        d = t.mem(P0 + e * SLOT, SLOT)
        upd = int.from_bytes(d[0:4], "little")
        if not upd:
            continue
        name = "ours" if (upd & ~1) == ours else "0x%08X" % ((upd & ~1) - delta if 0x08800000 <= upd < 0x09000000
                                                            else upd & ~1)
        out.append({"slot": e, "upd": name, "state": d[0x0A], "flag": d[0x30] | d[0x31] << 8,
                    "x": sx(d[0x42] | d[0x43] << 8) + cam[0], "y": sx(d[0x46] | d[0x47] << 8) + cam[1],
                    "sx": sx(d[0x42] | d[0x43] << 8), "sy": sx(d[0x46] | d[0x47] << 8),
                    "cell": d[0x10], "shown": d[0x0C], "gone": bool(d[0x59] & 8)})
    return out


def her(t):
    d = t.mem(EQ, 0x10)
    return {"energy": d[0] | d[1] << 8, "max": d[2] | d[3] << 8, "mis": d[4] | d[5] << 8, "mis_max": d[6] | d[7] << 8,
            "pb": d[8], "pb_max": d[9], "beams": d[10], "weapons": d[11], "suit": d[12],
            "perm": list(t.mem(PERM, 3)), "hp_word": t.read(BLK + 0x1E, 16), "maxhp_word": t.read(BLK + 0x22, 16),
            "mp_word": t.read(BLK + 0x20, 16), "maxmp_word": t.read(BLK + 0x24, 16)}


def flag_set(t, f):
    return bool((t.read(FLAGS + 4 * (f >> 5)) >> (f & 31)) & 1)


def to_room(p, t, samus, room, at):
    return SB_.to_room(p, t, samus, room, at)


def hold_on(t, x, y, frames=14):
    """She is held with her feet at (x, y) in room pixels for a few frames (her Fusion position in her buffer)."""
    for _ in range(frames):
        t.write(SD + 0x16, 16, (x + 64) * 4)
        t.write(SD + 0x18, 16, y * 4)
        t.run(1)


class Image:
    """What the check reads from the image itself: MARS's item graphics and palettes, her common-sheet rows (Fusion's
    common OBJ rows 3 and 4), the seed's tank figures; and the colour maps the build makes from them."""
    def __init__(self, path, info):
        self.b = open(path, "rb").read()
        self.tiles = int(info["samus_pickups"]["tank_tiles"], 16) if info.get("samus_pickups") else None
        ptr = struct.unpack_from("<I", self.b, 0x087FF00C - 0x08000000)[0]
        self.incs = list(struct.unpack_from("<5h", self.b, ptr - 0x08000000))
        self.pal0 = list(struct.unpack_from("<16H", self.b, SP.COMMON_BG_PAL - 0x08000000))
        self.pal1 = list(struct.unpack_from("<16H", self.b, SP.ALT_TANK_PAL - 0x08000000))
        # The ids drawn with palette 1, as the build's sm_pk_pal1 has them: PALETTE1 also names the security levels,
        # which only a --one-pool image's table can hold.
        ups = SP.upgrades(one_pool=bool(info.get("one_pool")))
        self.pal1_items = {ups[n] for n in SP.PALETTE1 if n in ups}
        self.her_rows = {r: list(struct.unpack_from("<16H", self.b, a - 0x08000000)) for r, a in SP.HER_ROWS}
        self.maps = SP.her_row_maps(self.b, self.tiles) if self.tiles else {}

    def frames(self, up):
        o = self.tiles - 0x08000000 + up * 512
        return [self.b[o + k * 128:o + k * 128 + 128] for k in range(4)]


def cell_vram(t, cell):
    top, bot = t.mem(ICON_VRAM + cell * 0x40, 0x40), t.mem(ICON_VRAM + 0x400 + cell * 0x40, 0x40)
    return bytes(top) + bytes(bot)


def judge_drawn(t, e, up, im, P, tag):
    """One entity of ours, as the screen has it: its cell is ours in Aria's cache; its tiles in OBJ VRAM are one of
    the four frames of MARS's item through the item's colour map; the row the build chose for it (2 or 3) holds her
    common-sheet colours (Fusion's OBJ rows 3 and 4, read from the image); an OAM entry draws the cell in that row
    (when it is on the screen); and every pixel's colour as drawn is within the build's largest error for the item of
    MARS's own colour for that pixel (MARS's palette read from the image)."""
    m = im.maps[up]
    r = {"cell": e["cell"], "cache_id": t.read(ICON_IDS + e["cell"], 8), "row": m["row"], "max_error": m["max_error"]}
    v = cell_vram(t, e["cell"])
    raw = im.frames(up)
    fr = [remap(f, m["lut"]) for f in raw]
    r["vram_frame"] = fr.index(v) if v in fr else None
    if r["cache_id"] != 0xF0 + e["cell"]:
        P.append("%s: flag %d's cache cell %d holds id %d, not ours" % (tag, e["flag"], e["cell"], r["cache_id"]))
    if r["vram_frame"] is None:
        P.append("%s: flag %d's tiles in OBJ VRAM (cell %d) are no frame of MARS's item %d through its colour map"
                 % (tag, e["flag"], e["cell"], up))
    row = [t.read(0x05000200 + m["row"] * 32 + 2 * i, 16) for i in range(16)]
    if row[1:] != im.her_rows[m["row"]][1:]:
        P.append("%s: OBJ palette row %d is %r, not her common-sheet colours %r" % (tag, m["row"], row,
                                                                                   im.her_rows[m["row"]]))
    if r["vram_frame"] is not None:
        own = im.pal1 if up in im.pal1_items else im.pal0
        worst = 0.0
        for a, b in zip(raw[r["vram_frame"]], v):
            for sh in (0, 4):
                i, j = (a >> sh) & 15, (b >> sh) & 15
                if i:
                    worst = max(worst, SP.colour_error(own[i], row[j]))
        r["drawn_error"] = round(worst, 1)
        if worst > m["max_error"] + 0.05:
            P.append("%s: flag %d is drawn with colours up to %.1f from MARS's own, more than its %.1f"
                     % (tag, e["flag"], worst, m["max_error"]))
    tile = 0x1C0 + 2 * e["cell"]
    onscreen = -8 <= e["sx"] < 248 and -8 <= e["sy"] < 168
    r["oam"] = [o for o in SL_oam(t) if o["tile"] == tile]
    r["onscreen"] = onscreen
    if onscreen and not any(o["pal"] == m["row"] for o in r["oam"]):
        P.append("%s: flag %d is on the screen at %r but no OAM entry draws its cell (tile 0x%03X) in row %d: %r"
                 % (tag, e["flag"], (e["sx"], e["sy"]), tile, m["row"], r["oam"]))
    return r


def remap(frame, lut):
    return bytes(lut[b & 15] | lut[b >> 4] << 4 for b in frame)


def SL_oam(t):
    d = t.mem(0x07000000, 0x400)
    out = []
    for i in range(128):
        a0, a1, a2 = (d[i * 8] | d[i * 8 + 1] << 8, d[i * 8 + 2] | d[i * 8 + 3] << 8, d[i * 8 + 4] | d[i * 8 + 5] << 8)
        if (a0 & 0x300) == 0x200:
            continue
        out.append({"i": i, "y": a0 & 0xFF, "x": a1 & 0x1FF, "tile": a2 & 0x3FF, "pal": a2 >> 12})
    return out


MULTI_TRACK = set()     # multi_track(), set by samus_pickups
JINGLE_FRAMES = 400     # the item jingle to Aria's music, undisturbed: 416 frames (measured 2026-11-16)


def multi_track(img):
    """Fusion's sounds of two tracks or more in group 2-7 (sSoundDataEntries, read from the image): her effects that
    go to Aria's five-track player."""
    d = open(img, "rb").read()
    out = set()
    for sid in range(745):
        h, g = struct.unpack_from("<IH", d, 0x080A8D3C + 8 * sid - 0x08000000)
        if 0x08000000 <= h < 0x0A000000 and g >= 2 and d[h - 0x08000000] >= 2:
            out.add(sid)
    return out


def sound(t):
    return {"last": t.read(SND + 0x1C, 16), "player": t.read(SND + 0x1E, 8), "started": t.read(SND + 0x14),
            "log": [t.read(SND + 0xC0 + 2 * i, 16) for i in range(16)],
            "bgm": "%08X" % t.read(PLAYERS[0] + 4), "p1": "%08X" % t.read(PLAYERS[1] + 4)}


def take(t, p, delta, ours, flag, P, tag, res):
    """Hold her on the entity of ours with this flag until it is gone; what changed. None if there was none."""
    ent = next((e for e in pool(t, delta, ours) if e["flag"] == flag and e["upd"] == "ours"), None)
    if not ent:
        P.append("%s: no Fusion item with flag %d to take (pool %r)" % (tag, flag, pool(t, delta, ours)))
        return None
    before = her(t)
    hold_on(t, ent["x"], ent["y"] + 8)
    after_snd = sound(t)
    left = [e for e in pool(t, delta, ours) if e["flag"] == flag and e["upd"] == "ours"]
    r = {"at": (ent["x"], ent["y"]), "before": before, "after": her(t), "gone": not left,
         "flag_set": flag_set(t, flag), "box_id": t.read(0x02000420, 16), "pk": t.mem(PK, 0x24).hex(),
         "sound": after_snd, "item": t.read(PK + 0x0C, 8)}
    res[tag] = r
    if not r["gone"]:
        P.append("%s: the Fusion item with flag %d was not taken (she was held on it at %r)" % (tag, flag, r["at"]))
    if not r["flag_set"]:
        P.append("%s: flag %d is not set after it was taken" % (tag, flag))
    return r


def mode_session(img, im, out, P, delta, ours, res):
    t = T.Tracer(img, os.path.join(out, "tmp-M"), timeout=60)
    p = SB_.AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        for _ in range(300):
            t.run(3)
            if t.read(0x02000064, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1:
                break
        res["start"] = her(t)
        if not to_room(p, t, True, (0, 5), (215, 300)):
            P.append("M: 00-05 was not entered")
            return
        t.run(4)
        pl = pool(t, delta, ours)
        res["00-05_pool"] = pl
        for flag, up in ((17, U["Missile Tank"]), (64, U["Energy Tank"])):
            e = next((x for x in pl if x["flag"] == flag), None)
            if not e or e["upd"] != "ours":
                P.append("M: 00-05's pickup with flag %d is %r, not a Fusion item" % (flag, e and e["upd"]))
                continue
            res["drawn_%d" % flag] = judge_drawn(t, e, up, im, P, "M 00-05")
        can = next((x for x in pl if x["flag"] == 1), None)
        if not can or can["upd"] != "0x%08X" % ARIA_CANISTER:
            P.append("M: 00-05's canister (flag 1) is %r, not Aria's canister" % (can and can["upd"]))
        t.shot(os.path.join(out, "M-00-05.png"))

        # the missile tank and the energy tank
        r = take(t, p, delta, ours, 17, P, "M missile tank", res)
        if r:
            b, a, n = r["before"], r["after"], im.incs[0]
            if (a["mis"], a["mis_max"]) != (b["mis"] + n, b["mis_max"] + n) or a["mp_word"] != a["mis"]:
                P.append("M: the missile tank gave missiles %d/%d -> %d/%d (MP word %d), not +%d"
                         % (b["mis"], b["mis_max"], a["mis"], a["mis_max"], a["mp_word"], n))
            if r["box_id"] != 0x7F00 + U["Missile Tank"]:
                P.append("M: the item box was asked for text id 0x%04X, not the missile tank's" % r["box_id"])
            if 0x14 not in [v & 0xFFF for v in r["sound"]["log"]]:
                P.append("M: Fusion's message pop-up (0x14) was not asked for: %r" % r["sound"])
        t.run(20)
        r = take(t, p, delta, ours, 64, P, "M energy tank", res)
        if r:
            b, a, n = r["before"], r["after"], im.incs[1]
            if a["max"] != b["max"] + n or a["energy"] != a["max"] or (a["hp_word"], a["maxhp_word"]) != (
                    a["energy"], a["max"]):
                P.append("M: the energy tank gave energy %d/%d -> %d/%d (HP words %d/%d), not +%d and full"
                         % (b["energy"], b["max"], a["energy"], a["max"], a["hp_word"], a["maxhp_word"], n))
            if r["box_id"] != 0x7F00 + U["Energy Tank"]:
                P.append("M: the item box was asked for text id 0x%04X, not the energy tank's" % r["box_id"])
        t.shot(os.path.join(out, "M-energy-box.png"))

        # the canister: broken by her beam, its Fusion item comes out
        to_room(p, t, True, (0, 5), (215, 300))
        pl = pool(t, delta, ours)
        can = next((x for x in pl if x["flag"] == 1 and x["upd"] == "0x%08X" % ARIA_CANISTER), None)
        res["canister"] = {"slot": can and can["slot"]}
        if can:
            k = SB_.hit_one(t, P0 + can["slot"] * SLOT, True, 90)
            t.keys("none")
            t.run(6)
            res["canister"]["frames"] = k
            item = next((x for x in pool(t, delta, ours) if x["flag"] == 1 and x["upd"] == "ours"), None)
            res["canister"]["item"] = item
            if not item:
                P.append("M: no Fusion item came out of the broken canister: %r" % pool(t, delta, ours))
            else:
                t.run(10)
                item = next((x for x in pool(t, delta, ours) if x["flag"] == 1 and x["upd"] == "ours"), item)
                res["canister"]["drawn"] = judge_drawn(t, item, U["Missiles"], im, P, "M canister")
                t.shot(os.path.join(out, "M-canister-item.png"))
                r = take(t, p, delta, ours, 1, P, "M missiles", res)
                if r:
                    b, a, n = r["before"], r["after"], im.incs[3]
                    if not (a["weapons"] & 1 and a["perm"][1] & 1) or (b["weapons"] & 1 or b["perm"][1] & 1):
                        P.append("M: Missiles did not set the bit of her equipment and of PermanentUpgrades: %r -> %r"
                                 % ((b["weapons"], b["perm"]), (a["weapons"], a["perm"])))
                    if (a["mis"], a["mis_max"]) != (b["mis"] + n, b["mis_max"] + n):
                        P.append("M: Missiles gave missiles %d/%d -> %d/%d, not the seed's data figure +%d"
                                 % (b["mis"], b["mis_max"], a["mis"], a["mis_max"], n))
                    s = r["sound"]
                    if 0x10 not in [v & 0xFFF for v in s["log"]] or not int(s["bgm"], 16) & PAUSE:
                        P.append("M: Fusion's item jingle did not start with Aria's music paused: %r" % s)
                    # (2026-11-16, the lead: "item pickup jingles are interuptted if another sound occurs during
                    # it") her missiles (just taken) fired every 8 frames for the jingle's first 120 frames: a sound
                    # of two tracks went to the jingle's player and ended it. Undisturbed it runs 416 frames.
                    # (2026-11-18) Aimed diagonally down (L held first, then DOWN: mf SamusAimCannonStanding, with no
                    # crouch since her cannon already points diagonally up), so that each missile bursts on the floor
                    # at once: its burst (0xD0) is the sound of two tracks. Fired straight ahead, as before, the
                    # burst came only when a missile met something near her, which a frame's difference in the
                    # scenario's timing took away (measured: only 0xCE/0xCF, fire and thrust, asked).
                    n0 = t.read(SND + 0x1F, 8)
                    for k in range(600):
                        if k < 3:
                            t.keys("R+L")
                        elif k < 60:
                            t.keys("R+L+DOWN+B" if k % 4 == 0 else "R+L+DOWN")
                        elif k == 60:
                            t.keys("none")
                        t.run(2)
                        if t.read(PK + 0x1B, 8):
                            break
                    res["jingle_frames"] = 2 * k
                    asked = [t.read(SND + 0xC0 + 2 * (i & 15), 16) & 0xFFF for i in range(n0, t.read(SND + 0x1F, 8))]
                    res["asked_in_jingle"] = ["0x%X" % v for v in asked]
                    if not any(v in MULTI_TRACK for v in asked):
                        P.append("M: none of her sounds of two tracks was asked for during the jingle: %r"
                                 % res["asked_in_jingle"])
                    if res["jingle_frames"] < JINGLE_FRAMES:
                        P.append("M: with her missiles fired, the jingle gave way to Aria's music after %d frames (%d "
                                 "wanted, its own length)" % (res["jingle_frames"], JINGLE_FRAMES))
                    res["after_jingle"] = sound(t)
                    if not t.read(PK + 0x1B, 8) or int(res["after_jingle"]["bgm"], 16) & PAUSE:
                        P.append("M: Aria's music did not go on after the jingle: %r" % res["after_jingle"])
        else:
            P.append("M: 00-05 has no canister of Aria's to break")

        # the Wide Beam, and her pause page
        if not to_room(p, t, True, (1, 6), (420, 120)):
            P.append("M: 01-06 was not entered")
        else:
            t.run(4)
            wf = flag_at(*WIDE)
            wide = next((x for x in pool(t, delta, ours) if x["upd"] == "ours" and x["flag"] == wf), None)
            res["01-06_pool"] = pool(t, delta, ours)
            t.press("START", 4, 60)
            res["page_before"] = SL.pause_page(t)["kit"]
            SL.close_menu(t)
            t.run(10)
            if wide:
                res["drawn_wide"] = judge_drawn(t, wide, U["Wide Beam"], im, P, "M 01-06")
                r = take(t, p, delta, ours, wide["flag"], P, "M wide beam", res)
                if r:
                    b, a = r["before"], r["after"]
                    if not (a["beams"] & 2 and a["perm"][0] & 2) or (b["beams"] & 2 or b["perm"][0] & 2):
                        P.append("M: the Wide Beam did not set the bit of her equipment and of PermanentUpgrades: "
                                 "%r -> %r" % ((b["beams"], b["perm"]), (a["beams"], a["perm"])))
                t.run(30)
                t.press("START", 4, 60)
                res["page_after"] = SL.pause_page(t)["kit"]
                t.shot(os.path.join(out, "M-page-after.png"))
                SL.close_menu(t)
                if "WID" in res["page_before"][0] or "WID" not in res["page_after"][0] or any(
                        c in res["page_after"][0] for c in ("CHG", "PLA", "WAV")):
                    P.append("M: her pause page's first row was %r before and %r after the Wide Beam (WID only "
                             "after wanted)" % (res["page_before"][0], res["page_after"][0]))
            else:
                P.append("M: 01-06 has no Fusion item")

        # an item MARS draws with its other palette (palette 1): the Plasma Beam, 06-09
        if not to_room(p, t, True, (6, 9), (690, 120)):
            P.append("M: 06-09 was not entered")
        else:
            t.run(8)
            pf = flag_at(*PLASMA)
            pl = next((x for x in pool(t, delta, ours) if x["upd"] == "ours" and x["flag"] == pf), None)
            if not pl:
                P.append("M: 06-09 has no Fusion item with the Plasma Beam's flag %d" % pf)
            else:
                res["drawn_plasma"] = judge_drawn(t, pl, U["Plasma Beam"], im, P, "M 06-09")
            t.shot(os.path.join(out, "M-plasma.png"))

        # a power bomb tank where a money bag was
        if not to_room(p, t, True, (5, 4), (200, 320)):
            P.append("M: 05-04 was not entered")
        else:
            t.run(4)
            res["05-04_pool"] = pool(t, delta, ours)
            pb = [x for x in res["05-04_pool"] if x["upd"] == "ours" and x["flag"] == flag_at(*PBT)]
            if not pb:
                P.append("M: 05-04 has no Fusion item")
            else:
                res["drawn_pb"] = judge_drawn(t, pb[0], U["Power Bomb Tank"], im, P, "M 05-04")
                r = take(t, p, delta, ours, pb[0]["flag"], P, "M power bomb tank", res)
                if r:
                    b, a, n = r["before"], r["after"], im.incs[2]
                    if (a["pb"], a["pb_max"]) != (b["pb"] + n, b["pb_max"] + n):
                        P.append("M: the power bomb tank gave %d/%d -> %d/%d, not +%d"
                                 % (b["pb"], b["pb_max"], a["pb"], a["pb_max"], n))
        # m7 (the lead, 2026-11-16: "Giant Bat did not spawn from the canister after Balore in addition to Screw
        # Attack"): the 08-00 canister's row has "soul": its own soul comes out when she takes the item
        fgb = flag_at(*GIANT_BAT)
        if not to_room(p, t, True, (8, 0), (94, 120)):    # on the pillar it stands on, beside it
            P.append("M: 08-00 was not entered")
        else:
            t.run(10)
            gb = next((x for x in pool(t, delta, ours) if x["flag"] == fgb
                       and x["upd"] == "0x%08X" % ARIA_CANISTER), None)
            res["giant_bat"] = {"canister": gb and gb["slot"]}
            if not gb:
                P.append("M: 08-00 has no canister of Aria's to break: %r" % pool(t, delta, ours))
            else:
                res["giant_bat"]["hit_frames"] = SB_.hit_one(t, P0 + gb["slot"] * SLOT, True, 240)
                res["giant_bat"]["her"] = [W_x(t), W_y(t)]
                t.keys("none")
                t.run(16)
                souls0 = bytes(t.mem(*SOULS))
                n0 = t.read(PK + 0x24, 8)
                r = take(t, p, delta, ours, fgb, P, "M screw attack", res)
                for k in range(240):
                    t.run(1)
                    if bytes(t.mem(*SOULS)) != souls0:
                        break
                t.run(30)
                t.shot(os.path.join(out, "M-giant-bat.png"))
                souls1 = bytes(t.mem(*SOULS))
                res["giant_bat"].update({"item": r and r["item"], "souls_let_out": t.read(PK + 0x24, 8) - n0,
                                         "soul_bytes_changed": [hex(SOULS[0] + i) for i in range(len(souls0))
                                                                if souls0[i] != souls1[i]], "frames": k})
                if not (r and r["item"] == SP.UPGRADES["Screw Attack"]):
                    P.append("M: 08-00's item was not her Screw Attack (%d): %r" % (SP.UPGRADES["Screw Attack"],
                                                                                    r and r["item"]))
                if res["giant_bat"]["souls_let_out"] != 1 or not res["giant_bat"]["soul_bytes_changed"]:
                    P.append("M: the Giant Bat canister's soul did not come out to her with the Screw Attack: %r"
                             % res["giant_bat"])
        # gone after leaving and coming back
        if not to_room(p, t, True, (0, 5), (215, 300)):
            P.append("M: 00-05 was not entered again")
        t.run(10)
        back = [e for e in pool(t, delta, ours) if e["flag"] in (1, 17, 64)]
        res["00-05_again"] = back
        if back:
            P.append("M: after leaving 00-05 and coming back, these came back: %r" % back)
        for f in (1, 17, 64):
            if not flag_set(t, f):
                P.append("M: flag %d is not set after coming back" % f)

        res["counters"] = t.mem(PK, 0x24).hex()
        res["end"] = her(t)
    finally:
        t.close()


def aria_session(img, out, tag, samus, P, delta, ours, res):
    """The same rooms with every room pickup Aria's own: Soma on the mode's image, or her on the plain image."""
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=60)
    p = SB_.AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        for _ in range(300):
            t.run(3)
            if t.read(0x02000064, 8) == 1 and t.read(P0, 32) and (not samus or t.read(0x0203F400 + 0x1C0 + 4, 8)):
                break
        for room, at, flags in (((0, 5), (215, 300), (17, 64, 1)), ((1, 6), (420, 120), (flag_at(*WIDE),)),
                                ((5, 4), (200, 320), (flag_at(*PBT),))):
            name = "%02d-%02d" % room
            if not to_room(p, t, samus, room, at):
                P.append("%s: %s was not entered" % (tag, name))
                continue
            t.run(4)
            pl = pool(t, delta, ours)
            res[name] = pl
            mine = [e for e in pl if e["upd"] == "ours"]
            if mine:
                P.append("%s: %s has Fusion items: %r" % (tag, name, mine))
            have = {e["flag"] for e in pl if e["upd"] != "ours"}
            if any(f not in have for f in flags):
                P.append("%s: %s's room pickups %r are not all there as Aria's own: %r" % (tag, name, flags, pl))
        res["counters"] = t.mem(PK, 0x24).hex()
        if t.mem(PK + 4, 2) != b"\0\0":
            P.append("%s: the unit made Fusion items: %s" % (tag, res["counters"]))
    finally:
        t.close()


def samus_pickups(check="samus-pickups-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_PICKUPS_MUTATE", "")
    defs = {"noflag": {"SM_PK_MUT_NO_FLAG": 1}, "aria": {"SM_PK_MUT_ARIA": 1},
            "nosoul": {"SM_PK_MUT_NO_SOUL": 1}, "jingle": {"SM_MUT_JINGLE_OPEN": 1}}.get(mut)
    sfx = C.base_suffix(base) + ("-mut-" + mut if mut else "")
    common = dict(C.base_opts(base), units="all", cold_boot_arrival="aria:castle-corridor-00-00", hero_units=True)
    img_m, info_m = C.build_variant("pickups-samus" + sfx, cold_boot_hero="samus", samus_pickups=SEED,
                                    defines=defs, **common)
    img_s, info_s = C.build_variant("pickups-soma" + sfx, cold_boot_hero="soma", samus_pickups=SEED,
                                    defines=defs, **common)
    img_p, _ = C.build_variant("pickups-plain" + C.base_suffix(base), cold_boot_hero="samus", **common)
    delta = layout.load().aria_delta
    ours = {}
    for name, info in (("M", info_m), ("S", info_s)):
        elf = os.path.join(C.projconfig.ROOT, info["units"]["samus"]["elf"])
        ours[name] = _symbol(elf, "sm_pk_update")
    res, P = {"mutation": mut or None, "base": base, "image_sha1": {}}, []
    im = Image(img_m, info_m)
    res["incs"] = im.incs
    res["M"], res["S"], res["P"] = {}, {}, {}
    global MULTI_TRACK
    MULTI_TRACK = multi_track(img_m)
    mode_session(img_m, im, out, P, delta, ours["M"], res["M"])
    aria_session(img_s, out, "S", False, P, delta, ours["S"], res["S"])
    aria_session(img_p, out, "P", True, P, delta, ours["M"], res["P"])
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


def _symbol(elf, name):
    import subprocess
    nm = os.path.join(os.path.dirname(C.projconfig.path(C.projconfig.load(), "ARM_TOOLCHAIN_BIN") + "/"),
                      "arm-none-eabi-nm")
    if not os.path.exists(nm):
        nm = "arm-none-eabi-nm"
    for line in subprocess.run([nm, elf], capture_output=True, text=True, check=True).stdout.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[2] == name:
            return int(parts[0], 16) & ~1
    raise RuntimeError("%s has no %s" % (elf, name))


CHECKS = {"samus-pickups-mars-demo": samus_pickups}
