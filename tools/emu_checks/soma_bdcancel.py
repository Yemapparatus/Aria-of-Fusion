"""The back-dash and the swing on the station as Aria has them (docs/design/m8-soma-engine-r3.md 1; the lead, 2026-11-18:
"Backdash doesn't cancel a weapon animation like it should. Make sure to check the vanilla Aria behavior for this one,
it's very important").

The reference is the game: the same Soma, with the back-dash's soul (Aria's ability soul 0, given in his player block),
does the same key scripts in the castle (Aria's own code, room 03-23) and on the station (the Soma unit, Sector 1's tube
room), in one tracer session on one image (front end with the hero question, both hero units, the test unit hero-probe
for the hand-overs). Nothing Aria does is written down in the check: every assertion compares the station's frames with
the castle's, frame by frame from the press, and the castle is held to the measurement the station was built from
(tools/spikes/soma-mode/bdcancel.py), so that the reference is what the check was written for.

Per frame, in each world: his animation (Aria: the player entity's animation pointer as an index of Aria's list;
station: the animation the unit draws), whether the attack state runs (Aria: the player's state 1, a swing, or 2, a
throw; station: combat.c's clock inside the attack), the weapon's attack box relative to his place (as soma-swing
reads both), whether the weapon is drawn (its OAM entries: Aria's tiles 0x200-0x38F in palette row 1, the station's
0x10-0x3F in row 1), his travel from the press frame in pixels, and the frames on which the back-dash's sound (Aria's
song 169) starts.

Trials (all facing left, so the back-dash runs right; P the press of B on frame 0):
  same-frame   B and L on frame 0: Aria swings, keeping the back-dash's first speed, which slides to rest under the swing
  cancel-1     L on frame 1: the earliest cancel
  cancel-6     L on frame 6 (the Short Sword's box is live from frame 5): the box and the blade go, the back-dash starts at
               3.75 px a frame
  cancel-26    L on the swing's last frame (P + N - 1)
  lost-27      L on frame P + N, the frame the attack state ends: nothing
  after-28     L on P + N + 1: the ordinary back-dash
  hammer-30    a heavy swing, L after its weapon is gone but while the attack state runs
  lance-12, gun-5   the thrust and the gun (whose flying shot's box goes too)
  crouch-6, air-6, up-l-6   L does nothing: crouched, in the air, with UP held
  throw-8      L on frame 8 of a red soul's throw (the spear, thrown on frame 0): nothing, as Aria (round 6, the lead,
               2026-11-20: "In Aria, red souls can't be backdash cancelled"; m8-soma-engine-r6.md 1; round 5's rule,
               which cancelled it, is gone)
  air-throw    round 6 (the lead: "if a red soul is used in-mid air, the player can cancel the landing lag by
               backdashing upon landing. Implement this as in Aria"; m8-soma-engine-r6.md 1): a short jump (A held 6
               frames: 03-23's ceiling stops a full one), the spear thrown on frame 10, nothing more: Aria's air throw
               (state 2, animation 49) ends on the landing frame (30), which shows the landing (13) and takes keys as
               any landing does
  air-throw-l  the same, L on the castle's landing frame: the back-dash from that frame (Aria's ordinary one)
  air-throw-l29  L on the frame before it, still in the throw in the air: nothing
  air-throw-b  B on the landing frame: the ground swing from that frame
  air-throw-up  the spear thrown on frame 27, UP held on through the landing: the landing frame shows the stand (0), not
               13, as any landing with UP held does (m8-soma-engine-r3.md 5)
  The air trials run in Sector 1's save room. Aria lands on frame 30; the station lands from the same speeds a frame
  earlier (stage 4, m4-soma-combat.md 2.3: it reads his keys before his fall lands him, Aria after), so its landing
  frame may be 29 and that frame alone is not compared; from Aria's landing frame on every frame is.
  crouch-throw  round 6 (the lead's option 4 for Mandragora while crouched, "as in Aria"; m8-soma-engine-r6.md 2):
               crouched (DOWN 30 frames), then UP+B with DOWN let go: he stands and throws on that frame (state 2, 22)
  crouch-up-swing  crouched, DOWN+UP+B (a keyboard can): the crouched swing, no throw (Aria's throw test needs its
               crouch flag clear: no red soul is thrown from a crouch, measured for all 55 with
               tools/spikes/soma-mode/crouch_throw_all.py; the lead, 2026-11-20, "Only the red souls that Aria allows
               to throw from a crouch": none, so a one-block tunnel too gives this swing, soma-mandragora T); the
               station did nothing there before round 6
  out-3        B on frame 3 of a back-dash: the swing starts at once, the back-dash's speed sliding to rest under it
  out-flag-6   B and L on frame 0, L again on frame 6: nothing (a swing begun with a back-dash is not cancelled)
  out-end-26   B on the back-dash's last frame (26), L on frame 30: cancelled (the back-dash had ended)
  out-throw-3  UP+B on frame 3 of a back-dash: the throw starts at once with the same slide

soma-bdcancel (vanilla Fusion base), soma-bdcancel-mars-demo (the MARS demo base; skipped without it).
Mutations (SOMA_BDC_MUTATE, a build define of the unit; the check must fail):
  none   SOMA_MUT_BDC_NONE: the station as before (L ignored during a swing, B ignored during a back-dash)
  speed  SOMA_MUT_BDC_SPEED: the cancel's back-dash starts at the ordinary back-dash's 3.59375 px a frame
  flag   SOMA_MUT_BDC_FLAG: no back-dash flag (a swing begun with a back-dash is cancelled by L)
  throw  SOMA_MUT_BDC_THROW_ON: round 5's rule: L cancels a ground throw (fails throw-8)
  land   SOMA_MUT_THROW_LAND_ON: an air throw goes on as a ground throw after its landing, as before round 6 (fails the
         air-throw trials: no back-dash on the landing, the throw's pose and attack state after it)
  pose   SOMA_MUT_THROW_AIR_22: the air throw shows the ground throw's 22, as before round 6 (fails the air-throw trials)
  crouch SOMA_MUT_CROUCH_UPB_NONE: UP+B while he stays crouched does nothing, as before round 6 (fails crouch-up-swing)
  crouchthrow SOMA_MUT_CROUCH_THROW: UP+B while he stays crouched throws the red soul (fails crouch-up-swing)
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import frontend_common as F
import layout

GS_IN_GAME = 4
ENT = 0x020004E4                  # Aria's player entity
CAM_X = 0x0200A09A                # Aria's camera x
WEAPON_ENT = 0x0201311C           # cvaos gEwramData->unk_13110.unk_1311C[0]: his weapon entity, 0 none
BOXES = 0x03001A58                # Aria's box table: 8 B by an entity's +0x73: attack box x, y, w, h, then hurt box
ANIM_LIST = 0x08639660            # Aria's animation list (vanilla address; read in the image's Aria half)
SONGS = 0x0827CD38                # Aria's song table (vanilla address)
A_INFO = [0x03005420, 0x030054B0, 0x03005460, 0x030052E0, 0x03005320]   # Aria's music players 2-6, info RAM
ARIA_PLAYER = 0x0201325C
A_WEAPON, A_WEAPON_INV, A_MP = ARIA_PLAYER + 0x0C, ARIA_PLAYER + 0x58, ARIA_PLAYER + 0x20
A_ABIL_OWN, A_ABIL_ON = ARIA_PLAYER + 0x136, ARIA_PLAYER + 0x13A
HBUF = 0x0203E800
CMD_HERO_WRITE, CMD_HERO_EXIT = 9, 11
SOMA, NO_HERO = 1, 5
SOMA_S, W_WEAPON, CMB, WS = 0x03006000, 0x03006040, 0x03006200, 0x03006588
S_MP = 0x03006032
SND_SRC = 0x030062C0 + 0x80      # sound.c: the Aria song header each group last got, the count started, the last id
BDC = 0x030067C0                  # soma.c struct Bdc (lane E, round 3)
SOUL_POSE = 0x03006EE0            # soma_gfx.c: the pose hook's byte (round 6, lane O2's range)
CANARY0, CANARY1 = 0x030067E4, 0x03006800   # (0x030067C4-0x030067E3: combat.c struct Door and the red souls' wait,
#                                              m8-soma-engine-r3 2 and 3)
F_X = 0x0300125A
CASTLE, TUBE, SAVE_ROOM = 0x8001, 0x0001, 0x0003
PAYLOAD = 0x1A0
SONG_BD = 169
PX = 1024.0
SHORT, HAMMER, LANCE, GUN = 3, 34, 45, 55
# name, weapon, before (keys, frames) or None, plan {frame: keys from that frame on}, frames recorded
TRIALS = [
    ("same-frame", SHORT, None, {0: "B+L", 1: "B", 2: "none"}, 34),
    ("cancel-1", SHORT, None, {0: "B", 1: "B+L", 2: "none"}, 32),
    ("cancel-6", SHORT, None, {0: "B", 2: "none", 6: "L", 7: "none"}, 38),
    ("cancel-26", SHORT, None, {0: "B", 2: "none", 26: "L", 27: "none"}, 58),
    ("lost-27", SHORT, None, {0: "B", 2: "none", 27: "L", 28: "none"}, 36),
    ("after-28", SHORT, None, {0: "B", 2: "none", 28: "L", 29: "none"}, 58),
    ("hammer-30", HAMMER, None, {0: "B", 2: "none", 30: "L", 31: "none"}, 60),
    ("lance-12", LANCE, None, {0: "B", 2: "none", 12: "L", 13: "none"}, 42),
    ("gun-5", GUN, None, {0: "B", 2: "none", 5: "L", 6: "none"}, 36),
    ("crouch-6", SHORT, ("DOWN", 30), {0: "DOWN+B", 2: "DOWN", 6: "DOWN+L", 7: "DOWN"}, 32),
    ("air-6", SHORT, ("A", 6), {0: "A+B", 2: "none", 6: "L", 7: "none"}, 32),
    ("throw-8", SHORT, None, {0: "UP+B", 2: "none", 8: "L", 9: "none"}, 30),
    ("crouch-throw", SHORT, ("DOWN", 30), {0: "UP+B", 2: "none"}, 30),
    ("crouch-up-swing", SHORT, ("DOWN", 30), {0: "DOWN+UP+B", 2: "DOWN"}, 32),
    ("air-throw", SHORT, None, {0: "A", 6: "none", 10: "UP+B", 13: "none"}, 50),
    ("air-throw-l", SHORT, None, {0: "A", 6: "none", 10: "UP+B", 13: "none", 30: "L", 31: "none"}, 50),
    ("air-throw-l29", SHORT, None, {0: "A", 6: "none", 10: "UP+B", 13: "none", 29: "L", 30: "none"}, 50),
    ("air-throw-b", SHORT, None, {0: "A", 6: "none", 10: "UP+B", 13: "none", 30: "B", 31: "none"}, 50),
    ("air-throw-up", SHORT, None, {0: "A", 6: "none", 27: "UP+B", 30: "UP", 31: "none"}, 50),
    ("up-l-6", SHORT, None, {0: "B", 2: "none", 6: "L+UP", 7: "none"}, 32),
    ("out-3", SHORT, None, {0: "L", 2: "none", 3: "B", 4: "none"}, 34),
    ("out-flag-6", SHORT, None, {0: "B+L", 1: "B", 2: "none", 6: "L", 7: "none"}, 32),
    ("out-end-26", SHORT, None, {0: "L", 2: "none", 26: "B", 27: "none", 30: "L", 31: "none"}, 60),
    ("out-throw-3", SHORT, None, {0: "L", 2: "none", 3: "UP+B", 4: "none"}, 30),
]
# What the castle must show, as measured (the reference is what the check was written for): the first frame of the
# back-dash's animation (21), None for none in the trial.
ARIA_BD_FROM = {"same-frame": None, "cancel-1": 1, "cancel-6": 6, "cancel-26": 26, "lost-27": None, "after-28": 28,
                "hammer-30": 30, "lance-12": 12, "gun-5": 5, "crouch-6": None, "air-6": None, "throw-8": None,
                "up-l-6": None, "out-3": 0, "out-flag-6": None, "out-end-26": 0, "out-throw-3": 0,
                "crouch-throw": None, "crouch-up-swing": None, "air-throw": None, "air-throw-l": 30, "air-throw-l29": None, "air-throw-b": None, "air-throw-up": None}
# ... and the castle's state on one frame (1 a swing, 2 a throw): the throws threw, the swings out of a back-dash swung
ARIA_STATE_AT = {"throw-8": (8, 2), "out-throw-3": (3, 2), "out-3": (3, 1), "same-frame": (0, 1), "out-end-26": (26, 1),
                 "crouch-throw": (0, 2), "crouch-up-swing": (0, 1), "air-throw": (29, 2), "air-throw-l": (29, 2), "air-throw-l29": (29, 2), "air-throw-b": (30, 1),
                 "air-throw-up": (29, 2)}
AIR_TRIALS = ("air-6", "air-throw", "air-throw-l", "air-throw-l29", "air-throw-b", "air-throw-up")
# Round 6 (m8-soma-engine-r6.md 1): the air throws. The castle's landing frame (measured, tools/spikes/soma-mode/
# air_throw_land.py), the throw's frame, and Aria's air throw animation (its table 0x080E1918 by stance: 49 in the air)
ARIA_THROW_LAND, AN_AIR_THROW, AN_LAND, AN_STAND = 30, 49, 13, 0
LAND_ANIM = {"air-throw": AN_LAND, "air-throw-l29": AN_LAND, "air-throw-up": AN_STAND}   # the castle's landing frame
MUTATIONS = {"none": "SOMA_MUT_BDC_NONE", "speed": "SOMA_MUT_BDC_SPEED", "flag": "SOMA_MUT_BDC_FLAG",
             "throw": "SOMA_MUT_BDC_THROW_ON", "land": "SOMA_MUT_THROW_LAND_ON", "pose": "SOMA_MUT_THROW_AIR_22",
             "crouch": "SOMA_MUT_CROUCH_UPB_NONE", "crouchthrow": "SOMA_MUT_CROUCH_THROW"}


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


def blade(oam, world):
    """Entries of the weapon's own picture in palette row 1 (soma_weapon_gfx.py's ranges)."""
    lo, hi = (0x200, 0x390) if world == "aria" else (0x10, 0x40)
    n = 0
    for i in range(128):
        a0, _, a2 = struct.unpack_from("<HHH", oam, 8 * i)
        if (a0 & 0x300) != 0x200 and lo <= (a2 & 0x3FF) < hi and a2 >> 12 == 1:
            n += 1
    return n


def aria_frame(t, ptrs, snd):
    e = t.mem(ENT, 0x84)
    px, py = struct.unpack_from("<h", e, 0x42)[0], struct.unpack_from("<h", e, 0x46)[0]
    a = int.from_bytes(e[0x68:0x6C], "little")
    row = {"state": e[0x0A], "air": bool(e[0x10] & 2), "att": e[0x0A] in (1, 2),
           "anim": ptrs.index(a) if a in ptrs else None,
           "x": int.from_bytes(e[0x40:0x44], "little", signed=True) / 65536.0 + t.read(CAM_X, 16), "box": None}
    wp = t.read(WEAPON_ENT, 32)
    if 0x02000000 <= wp < 0x02040000:
        w = t.mem(wp, 0x84)
        if not w[0x72] & 2:
            bx, by, bw, bh = struct.unpack_from("<bbBB", t.mem(BOXES + 8 * w[0x73], 4))
            ex, ey = struct.unpack_from("<h", w, 0x42)[0], struct.unpack_from("<h", w, 0x46)[0]
            if bw > 1 and bh > 1:
                x0 = ex - bx - bw + 1 if w[0x58] & 0x40 else ex + bx
                row["box"] = [x0 - px, x0 + bw - 1 - px, ey + by - py, ey + by + bh - 1 - py]
    row["blade"] = blade(t.mem(0x07000000, 0x400), "aria") > 0
    # a song starts when a player goes from idle (status bit 31) to playing, or plays a new header
    pl = [(t.read(i, 32), t.read(i + 4, 32)) for i in A_INFO]
    row["songs"] = [snd["ids"][h] for (h, s), (h0, s0) in zip(pl, snd["prev"]) if h in snd["ids"]
                    and not s & 0x80000000 and (h != h0 or s0 & 0x80000000)] if snd["prev"] else []
    snd["prev"] = pl
    return row


def station_frame(t, snd):
    s = t.mem(SOMA_S, 0x80)
    c = t.mem(CMB, 8)
    ws = t.mem(WS, 0x14)
    row = {"kind": c[0], "t": c[4], "n": c[3], "att": c[0] != 0 and 1 <= c[4] <= c[3], "anim": s[0x70],
           "x": int.from_bytes(s[4:8], "little", signed=True) / PX, "move": s[0x23], "grounded": s[2], "box": None}
    if ws[0]:
        l, r, tp, b = struct.unpack_from("<hhhh", ws, 4)
        ox, oy = struct.unpack_from("<HH", ws, 0x10)
        row["box"] = [(l - ox) // 4, (r - 3 - ox) // 4, (tp - oy) // 4, (b - 3 - oy) // 4]
    row["blade"] = blade(t.mem(0x07000000, 0x400), "station") > 0
    m = t.mem(SND_SRC, 0x28)       # sound.c: SRC(g) for 8 groups, then the count started (+0x20), the last id (+0x26)
    n, last = struct.unpack_from("<H", m, 0x20)[0], struct.unpack_from("<H", m, 0x26)[0]
    srcs = [snd["ids"].get(v) for v in struct.unpack_from("<8I", m, 0)]
    row["songs"] = []
    if snd["prev"] is not None and n != snd["prev"][0]:
        row["songs"] = [last]
        # two started on one frame (B with L): the back-dash's is seen as its group's header newly his (run_trial
        # clears the group's record of it before each trial, while nothing of his plays)
        if SONG_BD in srcs and SONG_BD not in snd["prev"][1] and last != SONG_BD:
            row["songs"].append(SONG_BD)
    snd["prev"] = (n, srcs)
    row["bdc"] = list(t.mem(BDC, 4))
    sp = t.mem(CMB + 0x28, 0x18 * 6)            # combat.c struct Cmb +0x28: the six struct Spear slots (+0 on, +4 x)
    on = [i for i in range(6) if sp[0x18 * i]]
    row["spears"] = len(on)
    row["spear_x"] = int.from_bytes(sp[0x18 * on[0] + 4:0x18 * on[0] + 8], "little", signed=True) / PX if on else None
    return row


def run_trial(t, plan, before, frames, framefn):
    if before:
        t.keys(before[0])
        t.run(before[1])
    framefn()                       # (the sound watch's previous state)
    rows, keys = [], "none"
    for f in range(frames):
        keys = plan.get(f, keys)
        t.keys(keys)
        t.run(1)
        rows.append(framefn())
    t.keys("none")
    t.run(45)
    return rows


def soma_bdcancel(check="soma-bdcancel", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_BDC_MUTATE", "")
    if mut and mut not in MUTATIONS:
        raise ValueError("SOMA_BDC_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    name = "soma-bdcancel" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    try:
        img, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                    test_hooks="hero-probe", defines={MUTATIONS[mut]: 1} if mut else None,
                                    **C.base_opts(base))
    except Exception as e:      # noqa: BLE001
        if "hero-probe" in str(e) and "src/samus" in str(e) and "overlaps" in str(e):
            return None, {"skipped": "hero-probe cannot be built beside this src/samus: %s" % e}
        raise
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []
    rom = open(img, "rb").read()
    delta = layout.load().aria_delta
    tab = SONGS + delta - 0x08000000
    song_ids = {int.from_bytes(rom[tab + 8 * i:tab + 8 * i + 4], "little"): i for i in range(495)}

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    def exit_to(to):
        for i, a in enumerate((NO_HERO, to & 0xFF, to >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, CMD_HERO_EXIT)
        return F.catch_entry(t, 60)

    aria, station = {}, {}
    t = F.tracer(img, out)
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
        lst = t.mem(ANIM_LIST + delta, 4 * 128)
        ptrs = [int.from_bytes(lst[i:i + 4], "little") for i in range(0, len(lst), 4)]
        aid = exit_to(CASTLE)
        t.run(5)
        met, _ = t.until(600, F.A_GS, 8, "==", GS_IN_GAME)
        want(aid == CASTLE and met, "no hand-over to the castle room 03-23")
        calm = 0
        for _ in range(1500):
            calm = calm + 1 if t.read(F.A_GS, 8) == GS_IN_GAME and t.mem(ENT, 0x84)[0x0A] == 0 else 0
            if calm >= 90:
                break
            t.run(1)
        want(calm >= 90, "Soma never stood still in 03-23 after the hand-over")
        # the back-dash's soul, owned and switched on (Aria's ability soul 0)
        t.write(A_ABIL_OWN, 8, (t.read(A_ABIL_OWN, 8) & 0xF0) | 1)
        t.write(A_ABIL_ON, 8, t.read(A_ABIL_ON, 8) | 1)
        snd = {"ids": song_ids, "prev": None}

        def ax():
            return int.from_bytes(t.mem(ENT + 0x40, 4), "little", signed=True) / 65536.0 + t.read(CAM_X, 16)
        x0 = ax() - 100              # (never right of the arrival: 03-23's right door is the crossing to the station)

        def goto_a(xt):
            t.keys("LEFT")
            for _ in range(300):
                if ax() <= xt:
                    break
                t.run(1)
            t.keys("RIGHT")
            for _ in range(300):
                if ax() >= xt - 2:
                    break
                t.run(1)
            t.keys("none")
            t.run(20)
            t.keys("LEFT")
            t.run(3)
            t.keys("none")
            t.run(45)

        def equip_a(w):
            for _ in range(10):
                t.write(A_WEAPON_INV + w, 8, 1)
                t.write(A_WEAPON, 8, w)
                t.run(3)
                if t.read(A_WEAPON, 8) == w:
                    break
            return t.read(A_WEAPON, 8) == w

        # warm-up swings (the first weapon written after the hand-over is often not taken: lane W's finding)
        for w in (SHORT, SHORT):
            equip_a(w)
            goto_a(x0)
            t.keys("B")
            t.run(2)
            t.keys("none")
            t.run(60)
        for name, w, before, plan, frames in TRIALS:
            want(equip_a(w), "castle: weapon %d not in his hands", w)
            goto_a(x0)
            t.write(A_MP, 16, 80)
            if "throw" in name:
                t.run(100)           # the last spear gone
            aria[name] = run_trial(t, plan, before, frames, lambda: aria_frame(t, ptrs, snd))
        block = bytearray(t.mem(ARIA_PLAYER, 0x190))
        block[0x0C] = SHORT
        block[0x58 + SHORT] = 1
        t.shot(os.path.join(out, "A-castle-end.png"))

        # ---- the station, Sector 1's tube room (its mouth to the castle is on the left: he works right of it)
        def to_station(arrival):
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
            return ok and box[4] == 1 and aid == arrival and lit is not None and t.read(SOMA_S, 8) == 1
        want(to_station(TUBE), "no station arrival as Soma (tube room)")
        want(t.read(SOMA_S + 0x22, 8) & 1, "the station's Soma has no back-dash (abilities %#x)",
             t.read(SOMA_S + 0x22, 8))
        res["station_bdc_at_arrival"] = list(t.mem(BDC, 8))
        for a in range(CANARY0, CANARY1, 4):
            t.write(a, 32, 0x5AA5C33C)
        sx0 = t.read(F_X, 16) + 240   # 60 px right of the arrival place (a wall stands about 185 px right of it)

        def goto_s(xt):
            t.keys("RIGHT")
            for _ in range(300):
                if t.read(F_X, 16) >= xt:
                    break
                t.run(1)
            t.keys("LEFT")
            for _ in range(300):
                if t.read(F_X, 16) <= xt + 8:
                    break
                t.run(1)
            t.keys("none")
            t.run(20)
            t.keys("RIGHT")
            t.run(3)
            t.keys("LEFT")
            t.run(3)
            t.keys("none")
            t.run(45)
        ssnd = {"prev": None, "ids": song_ids}
        hdr_bd = int.from_bytes(rom[tab + 8 * SONG_BD:tab + 8 * SONG_BD + 4], "little")

        def forget_bd():
            # sound.c's record of the header each group last got from him: the back-dash's is forgotten while nothing
            # of his plays (between trials), so that a start of it on a frame that starts two is seen (station_frame)
            for g in range(8):
                if t.read(SND_SRC + 4 * g, 32) == hdr_bd:
                    t.write(SND_SRC + 4 * g, 32, 0)
        for name, w, before, plan, frames in TRIALS:
            if name in AIR_TRIALS:
                continue
            t.write(W_WEAPON, 8, w)
            goto_s(sx0)
            t.write(S_MP, 16, 80)
            if "throw" in name:
                t.run(100)
            forget_bd()
            station[name] = run_trial(t, plan, before, frames, lambda: station_frame(t, ssnd))
        t.shot(os.path.join(out, "B-tube-end.png"))
        canary = t.mem(CANARY0, CANARY1 - CANARY0)
        want(all(canary[i:i + 4] == bytes.fromhex("3cc3a55a") for i in range(0, len(canary), 4)),
             "the canary over 0x%08X-0x%08X was written: %s", CANARY0, CANARY1 - 1, canary.hex())
        # ---- the air trials in Sector 1's save room (the tube's ceiling is too low for a jump: soma-swing's choice)
        # round 6 (m8-soma-engine-r6.md 4): the pose hook's byte, left set, is cleared by the hand-over (Fusion's start),
        # so that a pose held as he leaves is never drawn after it
        t.write(SOUL_POSE, 8, 0x5A)
        want(to_station(SAVE_ROOM), "no station arrival as Soma (save room)")
        res["soul_pose_after_handover"] = t.read(SOUL_POSE, 8)
        want(res["soul_pose_after_handover"] == 0, "the pose hook's byte (0x%08X) is %#x after a hand-over, not 0",
             SOUL_POSE, res["soul_pose_after_handover"])
        sx_save = t.read(F_X, 16)
        for name, w, before, plan, frames in TRIALS:
            if name not in AIR_TRIALS:
                continue
            t.write(W_WEAPON, 8, w)
            goto_s(sx_save)          # (round 6: back where the save room's trials began; the back-dashes move him)
            if "throw" in name:
                t.write(S_MP, 16, 80)
                t.run(100)
            forget_bd()
            station[name] = run_trial(t, plan, before, frames, lambda: station_frame(t, ssnd))
        t.shot(os.path.join(out, "B-save-end.png"))
    finally:
        t.close()

    # ---- the comparison
    cmp = {}
    for name, w, before, plan, frames in TRIALS:
        a, s = aria.get(name), station.get(name)
        if not a or not s:
            want(False, "%s: not run in both worlds", name)
            continue
        c = {}
        bd_a = next((f for f, r in enumerate(a) if r["anim"] == 21), None)
        want(bd_a == ARIA_BD_FROM[name], "%s: the castle's back-dash animation starts on frame %r, not %r as measured "
             "(the reference is not what the check was written for)", name, bd_a, ARIA_BD_FROM[name])
        bd_r = next((f for f, r in enumerate(a) if r["anim"] == 21), None)
        bd_s = next((f for f, r in enumerate(s) if r["anim"] == 21), None)
        song_a = [f for f, r in enumerate(a) if SONG_BD in r["songs"]]
        song_s = [f for f, r in enumerate(s) if SONG_BD in r["songs"]]
        c.update(aria_bd_from=bd_r, station_bd_from=bd_s, aria_bd_song=song_a, station_bd_song=song_s)
        want(bd_s == bd_r, "%s: the station's back-dash animation starts on frame %r, the castle's on %r", name,
             bd_s, bd_r)
        if name in ARIA_STATE_AT:
            f, st = ARIA_STATE_AT[name]
            ca = aria[name]
            want(ca[f]["state"] == st, "%s: the castle's state on frame %d is %d, not %d (the reference is not what the "
                 "check was written for)", name, f, ca[f]["state"], st)
        want(song_s == song_a, "%s: the back-dash's sound starts on frames %r on the station, %r in the castle", name,
             song_s, song_a)
        if name == "air-6":
            # the two jumps land on different frames (m4-soma-combat.md 2.3): in the air the swing is compared up to
            # either world's landing, and neither may move sideways or back-dash
            la = next((f for f, r in enumerate(a) if not r["air"]), frames)
            ls = next((f for f, r in enumerate(s) if r["grounded"]), frames)
            until = min(la, ls)
            c.update(aria_landing=la, station_landing=ls)
            want(until > 8, "%s: only %d frames in the air", name, until)
            for f in range(until):
                for k in ("anim", "att", "box", "blade"):
                    if a[f][k] != s[f][k]:
                        want(False, "%s frame %d: %s castle %r, station %r", name, f, k, a[f][k], s[f][k])
            want(all(abs(r["x"] - a[0]["x"]) < 1e-6 for r in a) and all(abs(r["x"] - s[0]["x"]) < 1e-6 for r in s),
                 "%s: he moved sideways (castle %r, station %r)", name, [r["x"] - a[0]["x"] for r in a][:12],
                 [r["x"] - s[0]["x"] for r in s][:12])
        elif name.startswith("air-throw"):
            # round 6: the castle held to the measurement (its throw in the air with 49 to the frame before its landing,
            # then the landing taking keys); the station to the castle on every frame but its own landing frame when that
            # is the castle's frame before (stage 4's one-frame difference), on which its throw must be over already
            la = next((f for f, r in enumerate(a) if f > 2 and not r["air"]), frames)
            ls = next((f for f, r in enumerate(s) if f > 2 and r["grounded"]), frames)
            thr = min(f for f, k in plan.items() if "UP+B" in k)
            c.update(aria_landing=la, station_landing=ls)
            want(la == ARIA_THROW_LAND, "%s: the castle lands on frame %d, not %d as measured (the reference is not what "
                 "the check was written for)", name, la, ARIA_THROW_LAND)
            want(all(a[f]["anim"] == AN_AIR_THROW and a[f]["state"] == 2 for f in range(thr, min(la, frames))),
                 "%s: the castle's air throw is not state 2 with %d from frame %d to its landing: %r", name, AN_AIR_THROW,
                 thr, [(r["state"], r["anim"]) for r in a[thr:la]])
            if name in LAND_ANIM and la < frames:
                want(a[la]["state"] == 0 and a[la]["anim"] == LAND_ANIM[name], "%s: the castle's landing frame shows "
                     "state %d animation %r, not 0 and %d (its throw ended by the landing)", name, a[la]["state"],
                     a[la]["anim"], LAND_ANIM[name])
            want(ls in (la - 1, la), "%s: the station lands on frame %d, the castle on %d", name, ls, la)
            if ls < frames:
                want(not s[ls]["att"] and s[ls]["anim"] == LAND_ANIM.get(name, AN_LAND), "%s: on the station's landing "
                     "frame %d the throw goes on (kind %d, clock %d) or it shows %r, not %d", name, ls, s[ls]["kind"],
                     s[ls]["t"], s[ls]["anim"], LAND_ANIM.get(name, AN_LAND))
            want(s[thr]["att"] and s[thr]["kind"] == 5, "%s: the station threw nothing in the air on frame %d (kind %d)",
                 name, thr, s[thr]["kind"])
            bad = []
            for f in range(frames):
                if ls <= f < la:
                    continue
                da, ds = a[f]["x"] - a[0]["x"], s[f]["x"] - s[0]["x"]
                for k in ("anim", "att", "box", "blade"):
                    if a[f][k] != s[f][k]:
                        bad.append((f, k, a[f][k], s[f][k]))
                if abs(da - ds) > 0.5 / PX:
                    bad.append((f, "travel", round(da, 5), round(ds, 5)))
            c["differ"] = bad[:20]
            want(not bad, "%s: %d differences, first %r", name, len(bad), bad[:4])
        else:
            bad = []
            for f in range(frames):
                da, ds = a[f]["x"] - a[0]["x"], s[f]["x"] - s[0]["x"]
                for k in ("anim", "att", "box", "blade"):
                    if a[f][k] != s[f][k]:
                        bad.append((f, k, a[f][k], s[f][k]))
                if abs(da - ds) > 0.5 / PX:
                    bad.append((f, "travel", round(da, 5), round(ds, 5)))
            c["differ"] = bad[:20]
            want(not bad, "%s: %d differences, first %r", name, len(bad), bad[:4])
        c["aria"] = [[r["anim"], r["state"], r["box"], r["blade"], round(r["x"] - a[0]["x"], 5), r["songs"]] for r in a]
        c["station"] = [[r["anim"], r["kind"], r["t"], r["box"], r["blade"], round(r["x"] - s[0]["x"], 5), r["songs"],
                         r["bdc"]] for r in s]
        cmp[name] = c
    res["compare"] = cmp
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-bdcancel": soma_bdcancel,
          "soma-bdcancel-mars-demo": lambda: soma_bdcancel("soma-bdcancel-mars-demo", "mars-demo")}
