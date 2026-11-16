"""The visiting heroes' sounds (docs/design/m4-sound.md): Samus's own sound effects in the castle through Aria's
driver (src/samus/sound.c), Soma's own on the station through Fusion's driver (src/soma/sound.c). Emulator only (mGBA
0.10.5, HLE BIOS, tools/sram_trace.py). NOTHING IS HEARD: every claim is read from the sound driver's own RAM, frame
by frame, and compared with what the hero's own game does for the same keys in the hero's own world.

hero-sound-samus   R  the reference: Samus on the station in an image WITHOUT the hero units (Fusion's own code and
                      driver), cold-boot arrival fusion:s1-west-tube, a fixed kit, a fixed list of keys (beam, jump and
                      landing, missile, morph, bomb, unmorph, run and spin jump with the Screw Attack). Every start of a
                      sound on Fusion's track groups 2-6 is logged with its header (Fusion's own table gives the id).
                   C  the same kit and keys (mirrored: she faces the other way) in the castle, cold-boot arrival
                      aria:dance-hall-03-23 with Samus the hero. Every start on Aria's players that holds one of the
                      unit's header copies is logged with the Fusion header it came from. The two lists must name the
                      same headers in the same order, each start within TOL frames of the reference, each sound must
                      end, each copy must carry the voice group and track pointers of the Fusion header, a priority on
                      Aria's scale and no reverb bit; the mixer's reverb byte never changes.
                   R2 the station again (fusion:s1-save-room and its neighbour room): a sprite's hit, then her death:
                      what Fusion starts for her hurt pose and her death, and for how many frames.
                   H  castle corridor 00-00 (music, zombies): she waits for a zombie. A hit starts her hurt sound
                      (Fusion id 0x88) on player 6 at the energy loss, as long as on the station; Aria's own hit sound
                      (song 179) plays as it does for Soma.
                   M  the same session with the same keys in an image whose unit takes no request (SAMUS_SND_MUTATE=1):
                      Aria's music player 0 (its info block and its seven tracks, without each track's pointer to its
                      mixer channel) is byte for byte the same on every frame of H and M, no music note is without a
                      channel only in H, and Aria's own effects start on the same frames on the same players.
                   D  00-00 at energy 1: the first hit is her death; her dying sound (0x8E) starts on player 1 with its
                      five tracks, about as long as on the station (within 6 %: the two drivers count tempo
                      differently); no voice of Soma's (songs 400-440) starts; the reverb byte does not change.
                   Every chip store of C, H, M and D passes the ownership rules.
hero-sound-soma    R  the reference: Soma in the castle in an image WITHOUT the hero units, cold-boot arrivals
                      aria:dance-hall-03-23 (B, then A: swing and voice, jump, landing) and aria:castle-corridor-00-00
                      (a zombie's hit, then at HP 1 the killing hit). Starts on Aria's players 2-7 are logged.
                   S  Soma on the station (cold-boot arrival fusion:s1-save-room, Soma the hero): the same keys; then
                      the soma-visitor check's way to a sprite: a hit, then at HP 1 the killing hit. Every start on
                      Fusion's groups that holds one of the unit's copies is logged with the Aria header it came from.
                      Same headers in the same order per action as R, starts within TOL frames of the key or the hit,
                      each ends; Samus's dying sound (Fusion id 0x8E) is never started; chip stores owned.
hero-sound-native  With the native hero nothing changes: (1) Soma in castle corridor 00-00, an image with the hero units
                      against one without: the whole of Aria's driver RAM (music players, tracks, mixer and its PCM
                      buffer) is byte for byte the same on every frame of the same keys; (2) Samus on the station, the
                      same with Fusion's driver RAM (gMusicInfo with its PCM buffers, the track groups), with her
                      low-energy beep sounding (the wrapper the unit now gates).
*-mars             hero-sound-samus and hero-sound-native on the MARS base.

Deliberate breakage: AOF_HERO_SOUND_MUTATE=name (results in docs/design/m4-sound.md 7):
  samus-wrong   SAMUS_SND_MUTATE=2: her sounds come from the wrong table entries         hero-sound-samus fails
  samus-mute    SAMUS_SND_MUTATE=1 also in C and H: she is silent, as before the unit    hero-sound-samus fails
  samus-cry     her death as before stage 4 (slot 0 to Soma's update, through life.c's   hero-sound-samus fails
                test switch): Soma's death cry sounds at her death again
  soma-wrong    SOMA_SND_MUTATE=2                                                        hero-sound-soma fails
  soma-mute     SOMA_SND_MUTATE=1: no sound of his (Samus's dying sound plays again)     hero-sound-soma fails
  gate-voice    the hurt-sound gate always takes the castle path (image patched)         hero-sound-native fails
  kernel-samus  the kernel always answers Samus (image patched)                          hero-sound-native fails
"""
import hashlib
import os
import struct

from . import _common as C
from . import aria_save as AS
from .aria_checkpoint import Run
from .samus_in_aria import unit_symbol

import sram_trace as T  # noqa: E402

TOL = 2                                   # frames a start may differ from the reference
SB = 0x02035800                           # her swap buffer: Fusion IWRAM 0x03000000 + x lives at SB + x
F_EQUIP, F_BUTTONS, F_WEAPON_HL = 0x03001310, 0x03001450, 0x0300124C
VISV = 0x0203F400 + 0x1C0
P0 = 0x020004E4
A_HP = 0x0201327A
LIFE_DYING, LIFE_TEST = 0x0203F600, 0x0203F601   # src/samus/life.c: L_DYING (2 = Aria's death state has the frame), L_TEST
SSND = 0x0203F300                         # src/samus/sound.c (moved at the integration: m3-heroes.md, the map)
MSND = 0x030062C0                         # src/soma/sound.c (the same)
SOMA_ON, SOMA_HP, SOMA_DYING = 0x03006000, 0x03006030, 0x03006039
SPRITE1 = 0x03000140 + 0x38
F_X, F_Y = 0x03001244 + 0x16, 0x03001244 + 0x18
F_MUSICINFO = 0x030019D0
FUSION_TABLE, FUSION_GROUPS, ARIA_SONGS, ARIA_PLAYERS = 0x080A8D3C, 0x080A8CDC, 0x0827CD38, 0x0827CCD8
KIT = bytes([99, 0, 99, 0, 10, 0, 10, 0, 0, 0, 0, 0x11, 0x48])   # gEquipment 0x00-0x0C: missiles, bombs, morph, screw
MUT = os.environ.get("AOF_HERO_SOUND_MUTATE") or None
MUTATIONS = ("samus-wrong", "samus-mute", "samus-cry", "soma-wrong", "soma-mute", "gate-voice", "kernel-samus")


def u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


class Tables:
    """Both games' sound tables, read from the user's ROMs (addresses and small numbers only)."""

    def __init__(self, base=None):
        with open(C.rom("fusion"), "rb") as fh:
            f = fh.read()
        with open(C.rom("aria"), "rb") as fh:
            a = fh.read()
        self.L = C.layout.load()
        o = FUSION_GROUPS - 0x08000000
        self.f_track = [u32(f, o + 12 * g) for g in range(8)]
        self.f_vars = [u32(f, o + 12 * g + 4) for g in range(8)]
        o = FUSION_TABLE - 0x08000000
        self.f_hdr = {}
        for i in range(744, -1, -1):
            self.f_hdr[u32(f, o + 8 * i)] = i
        self.f_of = {i: h for h, i in self.f_hdr.items()}
        self.f_head = {h: f[h - 0x08000000:h - 0x08000000 + 8 + 4 * min(f[h - 0x08000000], 5)]
                       for h in self.f_hdr if 0x08000000 <= h < 0x08000000 + len(f) - 32}
        o = ARIA_PLAYERS - 0x08000000
        self.a_info = [u32(a, o + 12 * p) for p in range(8)]
        self.a_tracks = [u32(a, o + 12 * p + 4) for p in range(8)]
        self.a_ntr = [a[o + 12 * p + 8] for p in range(8)]
        o = ARIA_SONGS - 0x08000000
        self.a_hdr = {}
        for i in range(494, -1, -1):
            self.a_hdr[u32(a, o + 8 * i)] = i
        self.a_of = {i: h for h, i in self.a_hdr.items()}

    def aria_id(self, combined):
        """The Aria song id of a header address in the combined image, or None."""
        try:
            game, v = self.L.from_combined(combined)
        except Exception:  # noqa: BLE001
            return None
        return self.a_hdr.get(v) if game == "aria" else None


def mutation():
    if MUT and MUT not in MUTATIONS:
        raise ValueError("AOF_HERO_SOUND_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return MUT


# ---------------------------------------------------------------- the drivers' state, one row per frame
def aria_row(t, tb, music=False):
    lo = min(tb.a_info)
    b = t.mem(lo, max(tb.a_info) + 0x40 - lo + 0x10)        # the eight info blocks, then gSoundInfo's first 16 bytes
    snd = t.mem(SSND, 0xE0)
    row = {"f": t.frame(), "p": [], "rev": b[max(tb.a_info) + 0x40 - lo + 5]}
    for p in range(8):
        o = tb.a_info[p] - lo
        hdr, st, clock = u32(b, o), u32(b, o + 4), u32(b, o + 0xC)
        ours = SSND + 0x40 <= hdr < SSND + 0xC0
        row["p"].append({"hdr": hdr, "busy": bool(st & 0xFFFF) and not st >> 31, "clock": clock,
                         "src": u32(snd, 0x20 + 4 * p) if ours else 0,
                         "copy": bytes(snd[hdr - SSND:hdr - SSND + 28]) if ours else b""})
    if music:
        # Player 0's info block and its tracks, without each track's pointer to the mixer channel its note sounds on
        # (+0x20): which of the eight channels a note gets depends on what else is sounding, as for Aria's own effects.
        tr = bytearray(t.mem(tb.a_tracks[0], 0x50 * tb.a_ntr[0]))
        row["chan"] = [u32(tr, 0x50 * i + 0x20) for i in range(tb.a_ntr[0])]
        for i in range(tb.a_ntr[0]):
            tr[0x50 * i + 0x20:0x50 * i + 0x24] = bytes(4)
        row["music"] = bytes(b[tb.a_info[0] - lo:tb.a_info[0] - lo + 0x40]) + bytes(tr)
    row["snd"] = bytes(snd[:0x20])
    row["log"] = (snd[0x1F], [struct.unpack_from("<H", snd, 0xC0 + 2 * i)[0] for i in range(16)])
    return row


def requests(rows):
    """Every request her code made (src/samus/sound.c's ring of the last 16), as [frame, op, id]."""
    out, n0 = [], None
    for r in rows:
        n, ring = r["log"]
        if n0 is not None:
            for k in range((n - n0) & 0xFF):
                q = ring[(n0 + k) & 15]
                out.append([r["f"], q >> 12, q & 0xFFF])
        n0 = n
    return out


def aria_starts(rows, tb):
    """Every start of a song on players 1-7: [frame, player, kind, header, length in frames or None]."""
    out, prev = [], None
    for r in rows:
        for p in range(1, 8):
            x = r["p"][p]
            y = prev["p"][p] if prev else {"busy": False, "hdr": 0, "clock": 0, "src": 0}
            if x["busy"] and (not y["busy"] or x["hdr"] != y["hdr"] or x["clock"] < y["clock"] or x["src"] != y["src"]):
                kind = "silence" if x["src"] and x["src"] == x["hdr"] else "fusion" if x["src"] else "aria"
                out.append({"f": r["f"], "slot": p, "kind": kind, "hdr": x["src"] or x["hdr"], "copy": x["copy"],
                            "id": tb.f_hdr.get(x["src"]) if kind == "fusion" else
                            tb.aria_id(x["hdr"]) if kind == "aria" else None})
        prev = r
    _lengths(out, rows, lambda r, s: r["p"][s]["busy"])
    return out


def fusion_row(t, tb, music=False):
    lo, hi = min(tb.f_track), max(tb.f_track) + 0x40
    b = t.mem(lo, hi - lo)
    snd = t.mem(MSND, 0xB0)
    row = {"f": t.frame(), "g": []}
    for g in range(8):
        o = tb.f_track[g] - lo
        hdr = u32(b, o + 0x10)
        ours = MSND <= hdr < MSND + 0x80
        row["g"].append({"hdr": hdr, "busy": bool(b[o] & 2), "raw": t.read(tb.f_vars[g] + 0x24),
                         "src": u32(snd, 0x80 + 4 * g) if ours else 0,
                         "copy": bytes(snd[hdr - MSND:hdr - MSND + 16]) if ours else b""})
    if music:
        row["music"] = bytes(b[tb.f_track[0] - lo:tb.f_track[0] - lo + 0x40]) + t.mem(tb.f_vars[0], 0x320)
    return row


def fusion_starts(rows, tb, groups=range(2, 8)):
    out, prev = [], None
    for r in rows:
        for g in groups:
            x = r["g"][g]
            y = prev["g"][g] if prev else {"busy": False, "hdr": 0, "raw": 0, "src": 0}
            if x["busy"] and (not y["busy"] or x["hdr"] != y["hdr"] or x["raw"] < y["raw"] or x["src"] != y["src"]):
                kind = "aria" if x["src"] else "fusion"
                out.append({"f": r["f"], "slot": g, "kind": kind, "hdr": x["src"] or x["hdr"], "copy": x["copy"],
                            "id": tb.aria_id(x["src"]) if x["src"] else tb.f_hdr.get(x["hdr"])})
        prev = r
    _lengths(out, rows, lambda r, s: r["g"][s]["busy"])
    return out


def _lengths(events, rows, busy):
    """Frames each started sound holds its slot: until the slot is idle or the next start on it; None if it never
    ends inside the log."""
    by_f = {r["f"]: i for i, r in enumerate(rows)}
    for k, e in enumerate(events):
        nxt = min([x["f"] for x in events[k + 1:] if x["slot"] == e["slot"]], default=None)
        n, i = None, by_f[e["f"]]
        for j in range(i, len(rows)):
            if not busy(rows[j], e["slot"]) or (nxt is not None and rows[j]["f"] >= nxt):
                n = rows[j]["f"] - e["f"]
                break
        e["len"] = n
        e["cut"] = nxt is not None and n is not None and e["f"] + n >= nxt


def play(t, steps, grab, rows, marks=None):
    """Hold each (keys, frames) of steps, one row per frame; marks[name] = the frame a step tagged (keys, n, name)
    begins."""
    for st in steps:
        k, n = st[0], st[1]
        if len(st) > 2 and marks is not None:
            marks[st[2]] = t.frame()
        t.keys(k)
        for _ in range(n):
            t.run(1)
            rows.append(grab(t))
    t.keys("none")


def show(events, t0=0):
    return [{"f": e["f"] - t0, "slot": e["slot"], "kind": e["kind"], "id": e["id"], "hdr": "0x%08X" % e["hdr"],
             "len": e["len"], "cut": e["cut"]} for e in events]


def wait_her(t, upd, maxf=900):
    start = t.frame()
    while t.frame() - start < maxf:
        if t.read(P0) == upd and t.read(VISV + 4, 8) == 1 and t.read(C.A_MENU, 8) == 1 \
                and (t.read(C.A_LOCK, 8) >> 2) == 0:
            t.run(10)
            return t.frame()
        t.run(2)
    return None


def patch_image(img, out, name, edits):
    with open(img, "rb") as fh:
        data = bytearray(fh.read())
    for addr, b in edits:
        off = (addr & ~1) - 0x08000000
        data[off:off + len(b)] = b
    path = os.path.join(out, "mutated-%s.gba" % name)
    with open(path, "wb") as fh:
        fh.write(data)
    return path


# ---------------------------------------------------------------- hero-sound-samus
def samus_keys(d):
    """The key list; d is the way she walks (RIGHT on the station, LEFT in 03-23: each arrival faces into its room)."""
    return [("none", 20), ("B", 4, "beam"), ("none", 40), ("A", 12, "jump"), ("none", 60),
            ("R", 6, "arm"), ("R+B", 4, "missile"), ("R", 2), ("none", 50),
            (d, 16, "run"), (d + "+A", 14, "spin"), (d, 40), ("none", 40),
            ("DOWN", 4, "crouch"), ("none", 4), ("DOWN", 4, "morph"), ("none", 30), ("B", 4, "bomb"), ("none", 100),
            ("UP", 4, "unmorph"), ("none", 6), ("UP", 4), ("none", 30)]


# What each key must start within WINDOW frames, as Fusion's own code names it (mf src/samus.c, src/projectile.c):
# the comparison is with the station's own log, this table only says which marks are compared and what they are.
ACTIONS = ["beam", "jump", "arm", "missile", "spin", "crouch", "morph", "bomb"]
WINDOW = 6


def samus_defines(extra=None):
    m = mutation()
    d = dict(extra or {})
    if m == "samus-wrong":
        d["SAMUS_SND_MUTATE"] = 2
    elif m == "samus-mute":
        d["SAMUS_SND_MUTATE"] = 1
    return d


def hero_sound_samus(base=None):
    if base and C.base_missing(base):
        return C.base_unavailable(base)
    tag = "hero-sound-samus" + C.base_suffix(base)
    out = C.out_dir(tag)
    tb = Tables()
    S = C.savelayout.load()
    opts = C.base_opts(base) if base else {}
    P, res, owners = [], {"base": base or "vanilla", "mutation": mutation(), "heard_by_ear": False}, {}
    sfx = C.base_suffix(base) + ("-mut-" + MUT if MUT else "")

    def want(ok, msg, *a):
        if not ok:
            P.append(msg % a if a else msg)

    # R: the station, Fusion's own code and driver (no hero units in the image)
    img, info = C.build_variant("snd-ref-fusion" + C.base_suffix(base), units="all",
                                cold_boot_arrival="fusion:s1-west-tube", **opts)
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rows, marks = [], {}
    try:
        t.cmd("reset")
        t.run(240)
        for i, v in enumerate(KIT):
            t.write(F_EQUIP + i, 8, v)
        buttons = t.mem(F_BUTTONS, 8)
        t0r = t.frame()
        play(t, samus_keys("RIGHT"), lambda t: fusion_row(t, tb), rows, marks)
        t.shot(os.path.join(out, "R-station-end.png"))
    finally:
        t.close()
    ref = [e for e in fusion_starts(rows, tb, range(2, 7)) if e["id"] is not None and e["id"] >= 0x64]
    res["R"] = {"events": show(ref, t0r), "marks": {k: v - t0r for k, v in marks.items()}}

    # R2: the station again, the save room's neighbour (the soma-visitor check's way to a sprite): a hit on her, then at
    # energy 1 the killing hit. What Fusion itself starts for her hurt pose and her death, and for how long.
    img, info = C.build_variant("snd-ref-fusion-save" + C.base_suffix(base), units="all",
                                cold_boot_arrival="fusion:s1-save-room", **opts)
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rows, m2 = [], {}
    try:
        t.cmd("reset")
        t.run(240)
        grab = lambda t: fusion_row(t, tb)   # noqa: E731
        # Integration: 118 frames of LEFT, not 120 (his walk now ends with Aria's slide, which carried him over the
        # pit's edge in room 21 on the MARS bases: see soma_life.py TO_ROOM21).
        play(t, [("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 118), ("none", 10)], grab, rows)
        e0 = t.read(F_EQUIP, 16)
        t.write(SPRITE1 + 4, 16, t.read(F_X, 16))
        t.write(SPRITE1 + 2, 16, t.read(F_Y, 16) + 1)
        m2["hurt"] = t.frame()
        play(t, [("none", 100)], grab, rows)
        m2["energy"] = [e0, t.read(F_EQUIP, 16)]
        t.shot(os.path.join(out, "R-station-hurt.png"))
        m2["death"] = t.frame()
        for _ in range(20):                         # until her dying pose: energy 1 and the sprite onto her again
            if t.read(0x03001245, 8) == 0x3E:
                break
            if t.read(F_EQUIP, 16) > 1:
                t.write(F_EQUIP, 16, 1)
            t.write(SPRITE1 + 4, 16, t.read(F_X, 16))
            t.write(SPRITE1 + 2, 16, t.read(F_Y, 16) + 1)
            play(t, [("none", 20)], grab, rows)
        play(t, [("none", 330)], grab, rows)
        t.shot(os.path.join(out, "R-station-death.png"))
    finally:
        t.close()
    ev2 = fusion_starts(rows, tb, range(0, 8))
    ref_hurt = [e for e in ev2 if e["id"] == 0x88]
    ref_dying = [e for e in ev2 if e["id"] == 0x8E]
    res["R2"] = {"energy": m2["energy"], "hurt": show(ref_hurt, m2["hurt"]), "dying": show(ref_dying, m2["death"]),
                 "all": show([e for e in ev2 if e["id"] is not None and e["id"] >= 0x64], m2["hurt"])}
    want(ref_hurt, "R2: the station shows no hurt sound (Fusion 0x88) when a sprite hits her")
    # On the MARS base the sprite did not hit her a second time in 400 frames (not looked into): the station's death
    # is then not there to compare with, and the summary says so; the vanilla base's run makes the comparison.
    res["R2"]["death_reference"] = bool(ref_dying)
    want(ref_dying or base, "R2: the station shows no dying sound (Fusion 0x8E) at her death")

    # C: the castle, 03-23
    img, info = C.build_variant("snd-samus-0323" + sfx, units="all", cold_boot_arrival="aria:dance-hall-03-23",
                                cold_boot_hero="samus", hero_units=True, defines=samus_defines(), **opts)
    upd = unit_symbol(info, "samus", "sm_update")
    box = {}

    def body_c(t, ctx):
        rows, marks = [], {}
        want(wait_her(t, upd) is not None, "C: Samus never became the player in 03-23")
        for i, v in enumerate(KIT):
            t.write(SB + (F_EQUIP - 0x03000000) + i, 8, v)
        # Integration: the station's gButtonAssignments are no longer copied into her swap here. The sound builder had
        # to (they were zero in the castle, so R armed nothing); the weapons piece now sets them at her set-up
        # (src/samus/weapons.c sw_init), and the missile sounds below prove it in play.
        box["buttons"] = [bytes(buttons).hex(), bytes(t.mem(SB + (F_BUTTONS - 0x03000000), 8)).hex()]
        rev0 = t.read(max(tb.a_info) + 0x40 + 5, 8)
        box["t0"] = t.frame()
        for st in samus_keys("LEFT"):
            play(t, [st], lambda t: aria_row(t, tb), rows, marks)
            if len(st) > 2 and st[2] in ("beam", "bomb", "spin"):
                t.shot(os.path.join(out, "C-%s.png" % st[2]))
        box.update(rows=rows, marks=marks, rev0=rev0, snd=t.mem(SSND, 0xE0))
        t.shot(os.path.join(out, "C-castle-end.png"))
        return {}

    run = Run(out, S, owners, P)
    try:
        run(tag + "-C", img, info, bytes([0xFF]) * S.chip_size, body_c)
    except Exception as e:  # noqa: BLE001
        P.append("C session: %r" % e)
    if "rows" in box:
        rows, t0c = box["rows"], box["t0"]
        got = [e for e in aria_starts(rows, tb) if e["kind"] == "fusion"]
        other = [e for e in aria_starts(rows, tb) if e["kind"] != "fusion"]
        res["C"] = {"events": show(got, t0c), "aria_own": show(other, t0c),
                    "marks": {k: v - t0c for k, v in box["marks"].items()},
                    "counters": {"started": u32(box["snd"], 0x14), "stopped": u32(box["snd"], 0x18),
                                 "queue_full": box["snd"][1], "refused": box["snd"][2], "lost": box["snd"][3]},
                    "reverb": sorted({r["rev"] for r in rows}), "reverb_before": box["rev0"]}
        a = [(e["id"], e["f"] - t0r) for e in ref]
        b = [(e["id"], e["f"] - t0c) for e in got]
        res["C"]["requests"] = [[f - t0c, op, "0x%X" % i] for f, op, i in requests(rows)]
        want(len(a) >= 8, "R: the reference shows only %d of her sounds: %r", len(a), a)
        # Per key: what starts within WINDOW frames of it, here and on the station (her own code's reaction to the
        # key; what comes later depends on the room: when she lands, what her shot hits).
        res["C"]["by_action"] = {}
        for k in ACTIONS:
            ra = sorted((e["id"], e["f"] - marks[k], e["len"], e["cut"]) for e in after(ref, marks[k], WINDOW))
            ca = sorted((e["id"], e["f"] - box["marks"][k], e["len"], e["cut"])
                        for e in after(got, box["marks"][k], WINDOW))
            res["C"]["by_action"][k] = {"station": ["0x%X@%d len %s" % x[:3] for x in ra],
                                        "castle": ["0x%X@%d len %s" % x[:3] for x in ca]}
            want(ra, "R: the station shows no sound for %s", k)
            want([x[0] for x in ra] == [x[0] for x in ca],
                 "C: %s does not sound as on the station: station %r, castle %r", k,
                 res["C"]["by_action"][k]["station"], res["C"]["by_action"][k]["castle"])
            if [x[0] for x in ra] == [x[0] for x in ca]:
                want(all(abs(x[1] - y[1]) <= TOL for x, y in zip(ra, ca)),
                     "C: %s starts more than %d frames from the station's: %r", k, TOL, res["C"]["by_action"][k])
                # a sound that ran to its end in both worlds must be as long in Aria's driver as in Fusion's
                want(all(x[3] or y[3] or x[2] is None or y[2] is None or abs(x[2] - y[2]) <= TOL
                         for x, y in zip(ra, ca)),
                     "C: %s is not as long as on the station: %r", k, res["C"]["by_action"][k])
        only_r = sorted({x[0] for x in a} - {x[0] for x in b})
        only_c = sorted({x[0] for x in b} - {x[0] for x in a})
        res["C"]["ids_only_on_station"] = ["0x%X" % i for i in only_r]
        res["C"]["ids_only_in_castle"] = ["0x%X" % i for i in only_c]
        want(not only_c, "C: the castle plays sounds of hers the station run never asked for: %r",
             res["C"]["ids_only_in_castle"])
        # the landing after the jump: the same sound, whenever the room lets her land
        la = [x for x in a if marks["jump"] - t0r + WINDOW <= x[1] < marks["arm"] - t0r]
        lb = [x for x in b if box["marks"]["jump"] - t0c + WINDOW <= x[1] < box["marks"]["arm"] - t0c]
        res["C"]["landing"] = {"station": ["0x%X@%d" % x for x in la], "castle": ["0x%X@%d" % x for x in lb]}
        want(la and [x[0] for x in la] == [x[0] for x in lb], "C: the landing does not sound as on the station: %r",
             res["C"]["landing"])
        want(all(e["len"] is not None for e in got), "C: a sound of hers never ended: %r",
             [("0x%X" % e["id"], e["f"] - t0c) for e in got if e["len"] is None])
        for e in got:
            src = tb.f_head.get(e["hdr"])
            c = e["copy"]
            n = c[0] if c else 0
            okc = bool(src) and n == min(src[0], tb.a_ntr[e["slot"]]) and c[4:8 + 4 * n] == src[4:8 + 4 * n] \
                and 40 <= c[2] <= 100 and not c[3] & 0x80 and c[1] == src[1]
            want(okc, "C: the header copy for id 0x%X on player %d is not Fusion's header with Aria's priority: %s",
                 e["id"] or 0, e["slot"], c.hex())
        want(res["C"]["reverb"] == [box["rev0"]], "C: the mixer's reverb byte changed: %r", res["C"]["reverb"])
        # Sounds that need the world to answer (her shot hitting something, her bomb going off) are reported, not
        # judged: m4-sound.md 3 says which did not come in the castle and why.
        res["C"]["world_dependent"] = {"0x%X" % i: {"station": i in {x[0] for x in a}, "castle": i in {x[0] for x in b}}
                                       for i in (0xD0, 0xDE, 0xF2)}

    # H and M: corridor 00-00, a hit, her death; with and without her sounds, the same keys
    keys_h = []

    def session_h(name, mute, replay):
        defs = samus_defines({"SAMUS_SND_MUTATE": 1} if mute else None)
        img, info = C.build_variant("snd-samus-0000" + ("-mute" if mute else "") + sfx, units="aria",
                                    cold_boot_arrival="aria:castle-corridor-00-00", cold_boot_hero="samus",
                                    hero_units=True, defines=defs, **opts)
        upd = unit_symbol(info, "samus", "sm_update")
        h = {}

        def body(t, ctx):
            rows = []
            EQ = SB + (F_EQUIP - 0x03000000)

            def step(k, n):
                if not replay:
                    keys_h.append((k, n))
                play(t, [(k, n)], lambda t: aria_row(t, tb, music=True), rows)

            want(wait_her(t, upd) is not None, "%s: Samus never became the player in 00-00", name)
            h["t0"] = t.frame()
            if replay:
                for k, n in keys_h:
                    play(t, [(k, n)], lambda t: aria_row(t, tb, music=True), rows)
            elif name == "H":
                # the samus-in-aria check's way to a zombie: hold RIGHT at the arrival's door until one reaches her
                step("none", 30)
                e0 = t.read(EQ, 16)
                for _ in range(400):
                    step("RIGHT", 4)
                    if t.read(EQ, 16) < e0:
                        break
                h["hit_frame"] = t.frame()
                h["energy"] = [e0, t.read(EQ, 16)]
                t.shot(os.path.join(out, "H-hit.png"))
                step("none", 90)
            else:
                # Integration (samus-life merged): her death is Fusion's own dying pose inside her update, about 228
                # frames, then Aria's end of a death and the kernel's restore, which boots Aria again. It begins when
                # the unit's deaths counter moves (life.c sm_life_dying); slot 0 keeps her update. The sound driver is
                # judged up to the frame Aria's death state takes over (life.c L_DYING = 2): the boot after it resets
                # the mixer, reverb byte included. Before, the death was the hand-over of slot 0 to Soma's update.
                if mutation() == "samus-cry":
                    t.write(LIFE_TEST, 8, t.read(LIFE_TEST, 8) | 1)     # the m3 death: Soma's update, his cry
                t.write(EQ, 16, 1)
                for _ in range(400):
                    step("RIGHT", 4)
                    if t.read(VISV + 0x18):
                        break
                h["death_frame"] = t.frame()
                h["died"] = t.read(VISV + 0x18) != 0
                h["slot0_hers"] = t.read(P0) == upd
                t.shot(os.path.join(out, "D-death.png"))
                for i in range(260):
                    step("none", 1)
                    if "over_frame" not in h and (t.read(LIFE_DYING, 8) == 2 or t.read(P0) != upd):
                        h["over_frame"] = t.frame()
                    if i == 100:
                        t.shot(os.path.join(out, "D-dying.png"))
            h["rows"] = rows
            h["deaths"] = t.read(VISV + 0x18)
            return {}

        try:
            Run(out, S, owners, P)(tag + "-" + name, img, info, bytes([0xFF]) * S.chip_size, body)
        except Exception as e:  # noqa: BLE001
            P.append("%s session: %r" % (name, e))
        return h

    h = session_h("H", mutation() == "samus-mute", False)
    m = session_h("M", True, True) if h.get("rows") else {}
    dd = session_h("D", mutation() == "samus-mute", False)
    if h.get("rows"):
        t0 = h["t0"]
        ev = aria_starts(h["rows"], tb)
        hers = [e for e in ev if e["kind"] == "fusion"]
        res["H"] = {"hit_frame": h.get("hit_frame", 0) - t0, "energy": h.get("energy"),
                    "hers": show([e for e in hers if e["id"] not in (0x64, 0x65)], t0),
                    "footsteps": sum(1 for e in hers if e["id"] in (0x64, 0x65)),
                    "aria_own": show([e for e in ev if e["kind"] == "aria"], t0),
                    "reverb": sorted({r["rev"] for r in h["rows"]})}
        want(any(e["kind"] == "aria" and e["id"] == 179 and abs(e["f"] - h.get("hit_frame", 0)) <= 6 for e in ev),
             "H: Aria's own hit sound (179) did not play at the hit")
        want(h.get("energy") and h["energy"][1] < h["energy"][0], "H: no zombie hit her in 00-00")
        hurt = [e for e in hers if e["id"] == 0x88]
        want(hurt and hurt[0]["slot"] == 6 and abs(hurt[0]["f"] - h.get("hit_frame", 0)) <= 6
             and hurt[0]["len"] is not None,
             "H: no hurt sound (Fusion 0x88) on player 6 at the hit (frame %d): %r", h.get("hit_frame", 0) - t0,
             show(hurt, t0))
        want(len(set(r["rev"] for r in h["rows"])) == 1, "H: the mixer's reverb byte changed: %r", res["H"]["reverb"])
        if hurt and ref_hurt:
            res["H"]["hurt_length"] = {"station": ref_hurt[0]["len"], "castle": hurt[0]["len"]}
            want(ref_hurt[0]["cut"] or hurt[0]["cut"] or None in (ref_hurt[0]["len"], hurt[0]["len"])
                 or abs(ref_hurt[0]["len"] - hurt[0]["len"]) <= TOL,
                 "H: her hurt sound is not as long as on the station: %r", res["H"]["hurt_length"])
    if dd.get("rows"):
        t0 = dd["t0"]
        ev = aria_starts(dd["rows"], tb)
        hers = [e for e in ev if e["kind"] == "fusion"]
        res["D"] = {"death_frame": dd.get("death_frame", 0) - t0, "died": dd.get("died"), "deaths": dd.get("deaths"),
                    "hers": show([e for e in hers if e["id"] not in (0x64, 0x65)], t0),
                    "aria_own": show([e for e in ev if e["kind"] == "aria"], t0),
                    "silence": show([e for e in ev if e["kind"] == "silence"], t0),
                    "over_frame": dd.get("over_frame", 0) - t0, "slot0_hers": dd.get("slot0_hers"),
                    "reverb": sorted({r["rev"] for r in dd["rows"] if r["f"] < dd.get("over_frame", 1 << 30)})}
        cry = [e for e in ev if e["kind"] == "aria" and e["id"] in range(400, 441)]
        want(not cry, "D: Soma's voice sounded at her death: %r", show(cry, t0))
        want(any(e["kind"] == "aria" and e["id"] == 179 for e in ev),
             "D: Aria's own hit sound (179) did not play at the killing hit")
        want(dd.get("died"), "D: she did not die at energy 1")
        dying = [e for e in hers if e["id"] == 0x8E]
        want(dying and dying[0]["slot"] == 1 and dying[0]["copy"][:1] == b"\x05"
             and abs(dying[0]["f"] - dd.get("death_frame", 0)) <= 6,
             "D: no dying sound (Fusion 0x8E, 5 tracks) on player 1 at her death (frame %d): %r",
             dd.get("death_frame", 0) - t0, show(dying, t0))
        want(len(res["D"]["reverb"]) == 1, "D: the mixer's reverb byte changed before her death was over (her dying "
             "header has the reverb bit): %r", res["D"]["reverb"])
        want(mutation() == "samus-cry" or (dd.get("slot0_hers") and dd.get("over_frame")),
             "D: her death is not her own (slot 0 hers at its start: %r; frame Aria's death state took over: %r)",
             dd.get("slot0_hers"), dd.get("over_frame"))
        if dying and ref_dying:
            res["D"]["dying_length"] = {"station": ref_dying[0]["len"], "castle": dying[0]["len"]}
            # Measured: 230 frames in Fusion's driver, 241 in Aria's. The song changes tempo (the one-track effects,
            # which do not, are frame for frame as long in both drivers); m4-sound.md 3. Judged within 6 %.
            want(None not in (ref_dying[0]["len"], dying[0]["len"])
                 and abs(ref_dying[0]["len"] - dying[0]["len"]) * 100 <= 6 * ref_dying[0]["len"],
                 "D: her dying sound is not as long as on the station: %r", res["D"]["dying_length"])
    if h.get("rows") and m.get("rows"):
        n = min(len(h["rows"]), len(m["rows"]))
        dead = n
        diff = [h["rows"][i]["f"] - h["t0"] for i in range(min(n, dead)) if h["rows"][i]["music"] != m["rows"][i]["music"]]
        firstoff = []
        if diff:
            i = next(i for i in range(n) if h["rows"][i]["music"] != m["rows"][i]["music"])
            firstoff = [hex(o) for o in range(len(h["rows"][i]["music"]))
                        if h["rows"][i]["music"][o] != m["rows"][i]["music"][o]][:12]
        silent = sum(1 for i in range(min(n, dead)) for x, y in zip(h["rows"][i]["chan"], m["rows"][i]["chan"])
                     if y and not x)
        res["M"] = {"frames_compared": min(n, dead), "music_frames_differing": len(diff), "first": diff[:5],
                    "first_offsets": firstoff, "music_notes_without_a_channel_only_with_her_sounds": silent,
                    "music_header": "0x%08X" % h["rows"][0]["p"][0]["hdr"],
                    "music_busy_frames": sum(1 for r in h["rows"][:dead] if r["p"][0]["busy"])}
        want(len(h["rows"]) == len(m["rows"]), "M: the two sessions are not the same length (%d, %d)",
             len(h["rows"]), len(m["rows"]))
        want(not diff, "M: Aria's music player differs with her sounds on %d frames (first %r)", len(diff), diff[:5])
        want(res["M"]["music_busy_frames"] > min(n, dead) // 2, "M: 00-00's music was not playing: %r", res["M"])
        own_h = [(e["f"] - h["t0"], e["slot"], e["id"]) for e in aria_starts(h["rows"][:dead], tb) if e["kind"] == "aria"]
        own_m = [(e["f"] - m["t0"], e["slot"], e["id"]) for e in aria_starts(m["rows"][:dead], tb) if e["kind"] == "aria"]
        res["M"]["aria_own_effects"] = len(own_m)
        # The same effects in the same order, each within a frame: her sounds cost her update a little time, and an
        # effect Aria starts from its own game logic can then come a frame later (measured 2026-11-16: Aria's effect
        # 179 at frame 439 with her sounds, 438 without, after the sixth report's repairs made her update a little
        # longer). What the judgment is for -- her sounds taking an effect of Aria's away or changing it -- still
        # fails it.
        same = len(own_h) == len(own_m) and all(a[1:] == b[1:] and abs(a[0] - b[0]) <= 1
                                                for a, b in zip(own_h, own_m))
        want(same, "M: Aria's own effects differ with her sounds: only with %r, only without %r",
             sorted(set(own_h) - set(own_m))[:6], sorted(set(own_m) - set(own_h))[:6])
        want(not [e for e in aria_starts(m["rows"], tb) if e["kind"] == "fusion"],
             "M: the silent image started one of her sounds")
    res["ownership"] = owners
    res["problems"] = P
    return not P, res


# ---------------------------------------------------------------- hero-sound-soma
SOMA_KEYS = [("none", 20), ("B", 4, "swing"), ("none", 50), ("B", 4, "swing2"), ("none", 50), ("A", 14, "jump"),
             ("none", 70)]
ATTACK_VOICES = (402, 403, 404)          # Aria gives a swing one of these, at some swings (m4-sound.md 4)


def voice_class(i):
    return 402 if i in ATTACK_VOICES else i


def soma_defines(extra=None):
    m = mutation()
    d = dict(extra or {})
    if m == "soma-wrong":
        d["SOMA_SND_MUTATE"] = 2
    elif m == "soma-mute":
        d["SOMA_SND_MUTATE"] = 1
    return d


def after(events, f0, n=40):
    return [e for e in events if f0 <= e["f"] < f0 + n]


def hero_sound_soma(base=None):
    if base and C.base_missing(base):
        return C.base_unavailable(base)
    tag = "hero-sound-soma" + C.base_suffix(base)
    out = C.out_dir(tag)
    tb = Tables()
    S = C.savelayout.load()
    opts = C.base_opts(base) if base else {}
    P, res, owners = [], {"base": base or "vanilla", "mutation": mutation(), "heard_by_ear": False}, {}
    sfx = C.base_suffix(base) + ("-mut-" + MUT if MUT else "")

    def want(ok, msg, *a):
        if not ok:
            P.append(msg % a if a else msg)

    ref = {}
    # R1: the castle, Aria's own Soma and driver (no hero units): swing, jump, landing
    img, info = C.build_variant("snd-ref-aria-0323", units="all", cold_boot_arrival="aria:dance-hall-03-23")
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rows, marks = [], {}
    try:
        t.cmd("reset")
        want(AS.wait_control(t, 900) is not None, "R: Soma never reached control in 03-23")
        t.run(10)
        play(t, SOMA_KEYS, lambda t: aria_row(t, tb), rows, marks)
        t.shot(os.path.join(out, "R-castle-swing-jump.png"))
    finally:
        t.close()
    ev = aria_starts(rows, tb)
    for k, w in (("swing", 20), ("swing2", 20), ("jump", WINDOW)):
        ref[k] = [(voice_class(e["id"]), e["f"] - marks[k]) for e in after(ev, marks[k], w)]
    ref["landing"] = [(e["id"], 0) for e in after(ev, marks["jump"] + WINDOW, 80)]
    len_r = {e["id"]: e["len"] for e in ev if not e["cut"]}
    # R2: the castle, a zombie's hit and the killing hit
    img, info = C.build_variant("snd-ref-aria-0000", units="aria", cold_boot_arrival="aria:castle-corridor-00-00")
    t = T.Tracer(img, os.path.join(out, "tmp"))
    rows = []
    try:
        t.cmd("reset")
        want(AS.wait_control(t, 900) is not None, "R: Soma never reached control in 00-00")
        hp0 = t.read(A_HP, 16)
        for _ in range(260):
            play(t, [("RIGHT", 6)], lambda t: aria_row(t, tb), rows)
            if t.read(A_HP, 16) < hp0:
                break
        hit_f = next((r["f"] for r in rows[-6:] if True), 0)
        play(t, [("none", 90)], lambda t: aria_row(t, tb), rows)
        t.write(A_HP, 16, 1)
        k0 = len(rows)
        for _ in range(260):
            play(t, [("RIGHT", 6)], lambda t: aria_row(t, tb), rows)
            if t.read(A_HP, 16) == 0:
                break
        death_f = rows[max(k0, len(rows) - 6)]["f"]
        play(t, [("none", 120)], lambda t: aria_row(t, tb), rows)
        t.shot(os.path.join(out, "R-castle-death.png"))
    finally:
        t.close()
    ev = aria_starts(rows, tb)
    # his own sounds at a hit: players 4 and 6 (the zombies' own are on other players)
    h1 = [e for e in after(ev, hit_f, 12) if e["slot"] in (4, 6)]
    d1 = [e for e in after(ev, death_f, 12) if e["slot"] in (4, 6)]
    ref["hurt"] = [(e["id"], e["f"] - h1[0]["f"]) for e in h1] if h1 else []
    ref["death"] = [(e["id"], e["f"] - d1[0]["f"]) for e in d1] if d1 else []
    res["R"] = {k: ["%d@%d" % x for x in v] for k, v in ref.items()}
    len_r.update({e["id"]: e["len"] for e in ev if e["slot"] in (2, 4, 5, 6) and not e["cut"]})
    res["R"]["lengths"] = {str(k): v for k, v in len_r.items()}
    for k in ("swing", "swing2", "jump", "landing", "hurt", "death"):
        want(ref.get(k), "R: the castle shows no sound for Soma's %s", k)

    # S: the station
    img, info = C.build_variant("snd-soma-station" + sfx, units="all", cold_boot_arrival="fusion:s1-save-room",
                                cold_boot_hero="soma", hero_units=True, defines=soma_defines(), **opts)
    box = {}

    def body(t, ctx):
        rows, marks = [], {}
        grab = lambda t: fusion_row(t, tb)   # noqa: E731
        t.run(240)
        want(t.read(SOMA_ON, 8) == 1, "S: Soma is not the hero on the station")
        play(t, SOMA_KEYS, grab, rows, marks)
        t.shot(os.path.join(out, "S-station-swing-jump.png"))
        # the soma-visitor check's way to a sprite: open the left hatch, walk into the next room
        # Integration: 118 frames of LEFT, not 120 (his walk now ends with Aria's slide, which carried him over the
        # pit's edge in room 21 on the MARS bases: see soma_life.py TO_ROOM21).
        play(t, [("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 118), ("none", 10)], grab, rows)

        def sprite_on_him():
            t.write(SPRITE1 + 4, 16, t.read(F_X, 16))
            t.write(SPRITE1 + 2, 16, t.read(F_Y, 16) + 1)
        hp0 = t.read(SOMA_HP, 16)
        sprite_on_him()
        marks["hurt"] = t.frame()
        # Integration (soma-life merged): this sprite's touch now costs him 177 of 320 HP (the hit's own figure, not
        # Samus's suited loss) and his invincibility is Aria's 50 frames, so a second touch inside this wait killed
        # him before the death step. His HP is kept up here; the death step below is the one that kills.
        hp_low = hp0
        for _ in range(100):
            play(t, [("none", 1)], grab, rows)
            hp_now = t.read(SOMA_HP, 16)
            hp_low = min(hp_low, hp_now)
            if hp_now < 200:
                t.write(SOMA_HP, 16, hp0)
        box["hp"] = [hp0, hp_low]
        t.shot(os.path.join(out, "S-station-hurt.png"))
        t.write(SOMA_HP, 16, 1)
        t.run(1)
        rows.append(grab(t))
        sprite_on_him()
        marks["death"] = t.frame()
        for _ in range(240):
            play(t, [("none", 1)], grab, rows)
            if t.read(SOMA_DYING, 8) and "dying" not in marks:
                marks["dying"] = t.frame()
        t.shot(os.path.join(out, "S-station-death.png"))
        box.update(rows=rows, marks=marks, snd=t.mem(MSND, 0xB0))
        return {}

    try:
        Run(out, S, owners, P)(tag + "-S", img, info, bytes([0xFF]) * S.chip_size, body)
    except Exception as e:  # noqa: BLE001
        P.append("S session: %r" % e)
    if "rows" in box:
        rows, marks = box["rows"], box["marks"]
        allev = fusion_starts(rows, tb, range(0, 8))
        his = [e for e in allev if e["kind"] == "aria"]
        res["S"] = {"his": show(his), "marks": marks, "hp": box["hp"],
                    "counters": {"started": struct.unpack_from("<H", box["snd"], 0xA0)[0], "refused": box["snd"][0xA2],
                                 "lost": box["snd"][0xA3], "deaths": box["snd"][0xA8]}}
        got = {}
        for k, w in (("swing", 20), ("swing2", 20), ("jump", WINDOW)):
            got[k] = [(voice_class(e["id"]), e["f"] - marks[k]) for e in after(his, marks[k], w)]
        got["landing"] = [(e["id"], 0) for e in after(his, marks["jump"] + WINDOW, 80)]
        hh = after(his, marks["hurt"], 20)
        got["hurt"] = [(e["id"], e["f"] - hh[0]["f"]) for e in hh] if hh else []
        dd = after(his, marks.get("dying", marks["death"]), 30)
        got["death"] = [(e["id"], e["f"] - dd[0]["f"]) for e in dd] if dd else []
        res["S"]["by_action"] = {k: ["%d@%d" % x for x in v] for k, v in got.items()}
        len_s = {e["id"]: e["len"] for e in his if not e["cut"]}
        res["S"]["lengths"] = {str(k): v for k, v in len_s.items()}
        bad = {i: (len_r[i], len_s[i]) for i in len_s if i in len_r and None not in (len_r[i], len_s[i])
               and abs(len_r[i] - len_s[i]) > TOL}
        want(not bad, "S: sounds not as long in Fusion's driver as in Aria's (id: castle, station): %r", bad)
        for k in ("swing", "swing2", "jump", "landing", "hurt", "death"):
            a, b = ref.get(k, []), got.get(k, [])
            want(sorted(x[0] for x in a) == sorted(x[0] for x in b) and a,
                 "S: Soma's %s on the station does not sound as in the castle.\n  castle  %r\n  station %r", k,
                 ["%d@%d" % x for x in a], ["%d@%d" % x for x in b])
            if sorted(x[0] for x in a) == sorted(x[0] for x in b):
                da, db = dict(a), dict(b)
                late = [(i, da[i], db[i]) for i in da if abs(da[i] - db[i]) > TOL]
                want(not late, "S: %s: starts too far from the castle's (id, castle, station): %r", k, late)
        want(all(e["len"] is not None for e in his), "S: a sound of his never ended: %r",
             [(e["id"], e["f"]) for e in his if e["len"] is None])
        want(box["hp"][1] < box["hp"][0], "S: the sprite did not hurt him (HP %r)", box["hp"])
        dying_hdr = tb.f_of.get(0x8E)
        samus_dying = [r["f"] for r in rows if any(g["hdr"] == dying_hdr and g["busy"] for g in r["g"])]
        want(not samus_dying, "S: Samus's dying sound (Fusion 0x8E) played at his death (frames %r)", samus_dying[:4])
        want("dying" in marks, "S: he did not die")
        for e in his:
            c = e["copy"]
            vh = tb.L.from_combined(e["hdr"])[1]
            want(len(c) >= 12 and c[0] == 1 and 128 <= c[2] and not c[3] & 0x80,
                 "S: the header copy for Aria id %r is not on Fusion's scale: %s (Aria header 0x%08X)", e["id"],
                 c.hex(), vh)
    res["ownership"] = owners
    res["problems"] = P
    return not P, res


# ---------------------------------------------------------------- hero-sound-native
def digest(*parts):
    h = hashlib.sha1()
    for p in parts:
        h.update(p)
    return h.hexdigest()


def hero_sound_native(base=None):
    if base and C.base_missing(base):
        return C.base_unavailable(base)
    tag = "hero-sound-native" + C.base_suffix(base)
    out = C.out_dir(tag)
    tb = Tables()
    opts = C.base_opts(base) if base else {}
    P, res = [], {"base": base or "vanilla", "mutation": mutation()}
    m = mutation()

    def images(stem, **kw):
        r = {}
        for name, hu in (("units", True), ("plain", False)):
            img, info = C.build_variant("snd-native-%s-%s%s" % (stem, name, C.base_suffix(base)), units="all",
                                        hero_units=hu, defines={"AOF_NO_NATIVE_RECORD": 1} if hu else None,
                                        **dict(opts, **kw))
            if hu and m == "gate-voice":
                a = unit_symbol(info, "samus", "sm_voicesound_gate") & ~1
                img = patch_image(img, out, m, [(a + 8, b"\xc0\x46")])       # the bne becomes a nop
            if hu and m == "kernel-samus":
                img = patch_image(img, out, m, [(int(info["kernel_symbols"]["kernel_hero_active"], 16),
                                                 b"\x00\x20\x70\x47")])
            r[name] = img
        return r

    # (1) Soma in the castle
    lo = min(tb.a_info)
    runs = {}
    for name, img in images("aria", cold_boot_arrival="aria:castle-corridor-00-00").items():
        t = T.Tracer(img, os.path.join(out, "tmp"))
        hs = []
        try:
            t.cmd("reset")
            t.run(200)
            for k, n in (("none", 20), ("B", 4), ("none", 40), ("A", 14), ("none", 50), ("LEFT", 240), ("B", 4),
                         ("none", 60)):
                t.keys(k)
                for _ in range(n):
                    t.run(1)
                    hs.append(digest(t.mem(lo, 0x030064A0 - lo), t.mem(min(tb.a_tracks), 0x5A0)))
            runs[name] = hs
            if name == "units":
                res["castle_hp"] = t.read(A_HP, 16)
                t.shot(os.path.join(out, "castle-soma.png"))
        finally:
            t.close()
    d = [i for i, (x, y) in enumerate(zip(runs["units"], runs["plain"])) if x != y]
    res["castle"] = {"frames": len(runs["plain"]), "frames_differing": len(d), "first": d[:5]}
    if d:
        P.append("castle, Soma the hero: Aria's sound driver differs with the hero units on %d of %d frames (first %r)"
                 % (len(d), len(runs["plain"]), d[:5]))

    # (2) Samus on the station, with the low-energy beep (the wrapper at 0x08003B78)
    runs, beeps, pcms = {}, {}, {}
    for name, img in images("fusion", cold_boot_arrival="fusion:s1-west-tube").items():
        t = T.Tracer(img, os.path.join(out, "tmp"))
        hs, rows, pcm = [], [], []
        try:
            t.cmd("reset")
            t.run(240)
            t.write(F_EQUIP, 16, 20)
            t.write(F_EQUIP + 0x0F, 8, 1)
            for k, n in (("none", 20), ("B", 4), ("none", 40), ("A", 14), ("none", 50), ("RIGHT", 60), ("none", 60)):
                t.keys(k)
                for _ in range(n):
                    t.run(1)
                    # Two digests a frame. (a) The driver's state: gMusicInfo's header, everything after its buffers
                    # (mixer channels, PSG, track variables) and the eight track groups. (b) The PCM buffers that are
                    # played (soundRawData, gMusicInfo + 0xC24, 0xC60 bytes). Left out: the 32-bit mixing scratch
                    # buffer (musicRawData, +0x24, 0xC00 bytes), half written when the emulator's frame ends (the two
                    # images differ there in a few words at the mixer's position of that instant: measured).
                    hs.append(digest(t.mem(F_MUSICINFO, 0x24),
                                     t.mem(F_MUSICINFO + 0xC24 + 0xC60, 0x03004810 - F_MUSICINFO - 0xC24 - 0xC60),
                                     t.mem(min(tb.f_track), 0x200)))
                    pcm.append(digest(t.mem(F_MUSICINFO + 0xC24, 0xC60)))
                    rows.append(fusion_row(t, tb))
            runs[name] = hs
            pcms[name] = pcm
            beeps[name] = sum(1 for e in fusion_starts(rows, tb, range(0, 8)) if e["id"] == 0x8D)
            res.setdefault("station_ids", {})[name] = sorted({e["id"] for e in fusion_starts(rows, tb, range(0, 8))
                                                              if e["id"] is not None})
            if name == "units":
                t.shot(os.path.join(out, "station-samus.png"))
        finally:
            t.close()
    d = [i for i, (x, y) in enumerate(zip(runs["units"], runs["plain"])) if x != y]
    # The PCM of the first frames still holds samples mixed during the start-up, when the image with the hero units
    # spends one kernel call more (m3-soma-in-fusion.md 7): measured, 3 bytes on 2 frames on the vanilla base. The
    # buffers are compared from PCM_SKIP frames on; what the first frames show is recorded.
    PCM_SKIP = 8
    dp = [i for i, (x, y) in enumerate(zip(pcms["units"], pcms["plain"])) if x != y]
    res["station"] = {"frames": len(runs["plain"]), "frames_differing": len(d), "first": d[:5], "beeps": beeps,
                      "pcm_frames_differing": dp[:8], "pcm_compared_from_frame": PCM_SKIP}
    if [i for i in dp if i >= PCM_SKIP]:
        P.append("station, Samus the hero: the PCM Fusion plays differs with the hero units on frames %r"
                 % [i for i in dp if i >= PCM_SKIP][:8])
    if d:
        P.append("station, Samus the hero: Fusion's sound driver differs with the hero units on %d of %d frames "
                 "(first %r)" % (len(d), len(runs["plain"]), d[:5]))
    if not beeps.get("plain") or beeps.get("plain") != beeps.get("units"):
        P.append("station: the low-energy beep (Fusion 0x8D, through the wrapper at 0x08003B78) did not sound the same "
                 "number of times with and without the hero units: %r" % beeps)
    res["problems"] = P
    return not P, res


CHECKS = {"hero-sound-samus": hero_sound_samus, "hero-sound-samus-mars": lambda: hero_sound_samus("mars"),
          "hero-sound-soma": hero_sound_soma, "hero-sound-soma-mars": lambda: hero_sound_soma("mars"),
          "hero-sound-native": hero_sound_native, "hero-sound-native-mars": lambda: hero_sound_native("mars")}
