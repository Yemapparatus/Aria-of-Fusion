"""His holding-up pose on the station as Aria has it (docs/design/m8-soma-engine-r3.md 5; the lead, 2026-11-18: "Soma
doesn't have his 'holding up' pose").

The reference is the game: the same Soma (with the back-dash's soul, Aria's ability soul 0, given in his player block)
does the same key scripts in the castle (Aria's own code, room 03-23) and on the station (the Soma unit: Sector 1's
tube room for the trials on the ground, its save room for the jumps, the tube's ceiling being too low), in one tracer
session on one image (front end with the hero question, both hero units, the test unit hero-probe for the hand-overs).
Every assertion compares the station's frames with the castle's, frame by frame from the trial's first frame (for the
jumps: up to either world's landing, then from each world's own landing frame, the station landing a frame early,
m3-heroes.md 5); and the castle is held to the measurement the station was built from
(tools/spikes/soma-mode/hold_up.py), so that the reference is what the check was written for.

Per frame, in each world: his animation (Aria: the player entity's animation pointer as an index of Aria's list;
station: the animation the unit draws, soma_gfx.c struct Anim), the frame of his sheet it shows (Aria: the current
entry's frame number; station: struct Anim +3), whether a throw runs (Aria's state 2; station: combat.c's kinds 4 and
5 inside the attack state), whether a swing runs (Aria's state 1; station: kinds 1-3) and his travel from the first
frame.

Trials (all facing left; frame 0 the first recorded):
  stand        UP held 60 frames: the pose (23) from the fifth frame, played once and held on its last frame (57);
               let go, the stand at once
  tap3         UP held 3 frames: nothing
  walk-up      a walk, then UP alone: the walk's stop for 4 frames, then the pose, his slide to rest going on under it
  up-walk-up   the pose; UP+LEFT walks (UP does not stop the walk); UP alone again: the pose at once (the count kept)
  turn         the pose; UP+RIGHT turns and walks; UP alone: the pose at once; LEFT turns back
  crouch       DOWN, DOWN+UP (crouched: DOWN wins), UP alone: the stand-up for 5 frames, then the pose
  throw        the pose, then UP+B: the red soul's throw as ever (Aria's 22), then the pose at once
  throw0       UP+B from a stand: the throw, the stand for 3 frames, the pose
  swing-up     B, then UP: the swing, its recovery cut by the pose
  bd-up        a back-dash, UP held from its 9th frame: the back-dash runs out, the stand for 3 frames, the pose
  up-l         UP+L: no back-dash (Aria's test), the pose goes on
  jump-up      the pose, UP+A: the jump as ever; UP held to the landing: the pose on the landing frame
  air-up       A, then UP in the air: the landing shows the stand (not the landing, 13) for 4 frames, then the pose
  land         A alone: the landing (13) as ever (the control)
  land-late    A, then UP 3 frames after the landing: the landing plays 4 frames more, then the pose
A canary over 0x030067E4-0x030067FF (the rest of lane E's round-3 reserve) must stay intact.

soma-uppose (vanilla Fusion base), soma-uppose-mars-demo (the MARS demo base; skipped without it).
Mutations (SOMA_UPPOSE_MUTATE, a build define of the unit; the check must fail):
  none   SOMA_MUT_UP_NONE: no holding-up pose (the station as before)
  now    SOMA_MUT_UP_NOW: the pose on UP's first frame, without Aria's count of 4
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import frontend_common as F
from .soma_bdcancel import soma_record
import layout

GS_IN_GAME = 4
ENT = 0x020004E4                  # Aria's player entity
CAM_X = 0x0200A09A                # Aria's camera x
ANIM_LIST = 0x08639660            # Aria's animation list (vanilla address; read in the image's Aria half)
PAGES = 0x081604A8                # his graphics pages (vanilla; soma_gfx.c frame_src): 4 frames of 64 x 64 a page
ARIA_PLAYER = 0x0201325C
A_MP = ARIA_PLAYER + 0x20
A_ABIL_OWN, A_ABIL_ON = ARIA_PLAYER + 0x136, ARIA_PLAYER + 0x13A
HBUF = 0x0203E800
CMD_HERO_WRITE, CMD_HERO_EXIT = 9, 11
SOMA, NO_HERO = 1, 5
SOMA_S, SOMA_A, CMB = 0x03006000, 0x03006070, 0x03006200
S_MP = 0x03006032
UPH = 0x030067E2                  # soma.c struct Up (lane E, round 3): +0 the count and this frame's bits, +1 stamp
CANARY0, CANARY1 = 0x030067E4, 0x03006800
F_X = 0x0300125A
CASTLE, TUBE, SAVE_ROOM = 0x8001, 0x0001, 0x0003
PX = 1024.0
AN_UP, AN_FALL, AN_STAND, AN_THROW = 23, 13, 0, 22
UP_FRAMES = [58, 57, 56, 20, 56, 57]    # animation 23's frames (Aria's list, read in the spike)
# name, room ("ground" or "air"), plan {frame: keys from that frame on}, frames recorded, plan after the landing
# {frames after the landing frame: keys} (air trials only)
TRIALS = [
    ("stand", "ground", {0: "UP", 60: "none"}, 76, None),
    ("tap3", "ground", {0: "UP", 3: "none"}, 20, None),
    ("walk-up", "ground", {0: "LEFT", 20: "UP", 50: "none"}, 60, None),
    ("up-walk-up", "ground", {0: "UP", 30: "UP+LEFT", 50: "UP", 80: "none"}, 90, None),
    ("turn", "ground", {0: "UP", 30: "UP+RIGHT", 42: "UP", 70: "UP+LEFT", 82: "none"}, 100, None),
    ("crouch", "ground", {0: "DOWN", 20: "DOWN+UP", 40: "UP", 70: "none"}, 80, None),
    ("throw", "ground", {0: "UP", 20: "UP+B", 22: "UP", 76: "none"}, 84, None),
    ("throw0", "ground", {0: "UP+B", 2: "UP", 50: "none"}, 60, None),
    ("swing-up", "ground", {0: "B", 2: "none", 4: "UP", 50: "none"}, 60, None),
    ("bd-up", "ground", {0: "L", 1: "none", 9: "UP", 50: "none"}, 60, None),
    ("up-l", "ground", {0: "UP", 20: "UP+L", 22: "UP", 50: "none"}, 60, None),
    ("jump-up", "air", {0: "UP", 20: "UP+A"}, 130, {0: "UP", 30: "none"}),
    ("air-up", "air", {0: "A", 8: "UP+A"}, 100, {0: "UP", 30: "none"}),
    ("land", "air", {0: "A", 20: "none"}, 100, {}),
    ("land-late", "air", {0: "A", 20: "none"}, 100, {3: "UP", 30: "none"}),
]
# What the castle must show, as measured (hold_up.py): the first frame of the pose (from the trial's first frame, or
# for the air trials from the landing frame), None for no pose.
ARIA_POSE_FROM = {"stand": 4, "tap3": None, "walk-up": 24, "up-walk-up": 4, "turn": 4, "crouch": 45, "throw": 4,
                  "throw0": 27, "swing-up": 32, "bd-up": 30, "up-l": 4, "jump-up": 0, "air-up": 4, "land": None,
                  "land-late": 7}
# ... and the animation the castle shows on one frame: (frame, anim) (from the landing for the air trials)
ARIA_ANIM_AT = {"stand": [(61, 0), (40, 23)], "walk-up": [(20, 25)], "up-walk-up": [(52, 23)], "crouch": [(41, 10)],
                "throw": [(21, 22)], "throw0": [(3, 22), (24, 0)], "swing-up": [(28, 5)], "bd-up": [(20, 21), (28, 0)],
                "up-l": [(25, 23)], "air-up": [(0, 0)], "land": [(0, 13)], "land-late": [(4, 13)]}
MUTATIONS = {"none": "SOMA_MUT_UP_NONE", "now": "SOMA_MUT_UP_NOW"}


def frame_sigs(rom, delta):
    """Each frame of his sheet by its 2 KiB of tiles (8 rows of 8 tiles, as soma_gfx.c frame_src reads them), so that the
    frame in OBJ VRAM, the one the screen shows, can be named in both worlds."""
    base = PAGES + delta - 0x08000000
    sig = {}
    for n in range(148):
        p = base + (n >> 2) * 0x2004 + 4 + (n & 1) * 0x100 + ((n >> 1) & 1) * 0x1000
        sig.setdefault(b"".join(rom[p + r * 0x200:p + r * 0x200 + 0x100] for r in range(8)), n)
    return sig


def screen(t, sig, tile0):
    """The frame of his sheet in OBJ VRAM at his body's tiles (two 64 x 32 entries, 2D mapping: the top half's rows at
    tile0 + 32 r, the bottom half's at tile0 + 8 + 32 r), None if they hold no whole frame of his."""
    if tile0 is None:
        return None
    v = t.mem(0x06010000 + tile0 * 32, 32 * (32 * 3 + 16))
    rows = [v[32 * tl:32 * tl + 0x100] for tl in [32 * r for r in range(4)] + [8 + 32 * r for r in range(4)]]
    return sig.get(b"".join(rows))


def aria_body_tile(t):
    """Aria's player body: the 64 x 32 entry (shape 1, size 3) in palette row 0 with the lower tile number."""
    oam, best = t.mem(0x07000000, 0x400), None
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", oam, 8 * i)
        if (a0 & 0x300) != 0x200 and a0 >> 14 == 1 and a1 >> 14 == 3 and a2 >> 12 == 0:
            best = a2 & 0x3FF if best is None else min(best, a2 & 0x3FF)
    return best


def aria_frame(t, ptrs, sig=None):
    e = t.mem(ENT, 0x84)
    a = int.from_bytes(e[0x68:0x6C], "little")
    an = ptrs.index(a) if a in ptrs else None
    fr = None
    if an is not None:
        h = t.mem(a, 4 + 4 * (e[0x6E] + 1))
        if e[0x6E] < (h[0] | h[1] << 8):
            fr = h[4 + 4 * e[0x6E]]
    return {"state": e[0x0A], "air": bool(e[0x10] & 2), "anim": an, "frame": fr,
            "swing": e[0x0A] == 1, "throw": e[0x0A] == 2, "screen": screen(t, sig, aria_body_tile(t)) if sig else None,
            "x": int.from_bytes(e[0x40:0x44], "little", signed=True) / 65536.0 + t.read(CAM_X, 16),
            "vy": int.from_bytes(e[0x4C:0x50], "little", signed=True) / 65536.0}


def station_frame(t, sig=None):
    s = t.mem(SOMA_S, 0x80)
    c = t.mem(CMB, 8)
    att = c[0] != 0 and 1 <= c[4] <= c[3]
    return {"anim": s[0x70], "frame": s[0x73], "kind": c[0], "t": c[4], "swing": att and 1 <= c[0] <= 3,
            "throw": att and c[0] in (4, 5), "x": int.from_bytes(s[4:8], "little", signed=True) / PX,
            "vy": int.from_bytes(s[0x10:0x14], "little", signed=True) / PX,
            "grounded": s[2], "air": not s[2], "move": s[0x23], "up": list(t.mem(UPH, 2)),
            "screen": screen(t, sig, 0) if sig else None}


def run_trial(t, plan, frames, framefn, land_plan=None):
    """The keys of `plan` by frame; for an air trial, from the frame after the first frame on the ground the keys of
    `land_plan` by frames after that landing frame (the keys of plan go on until then)."""
    rows, keys, land, flew = [], "none", None, False
    for f in range(frames):
        if land is None:
            keys = plan.get(f, keys)
        else:
            keys = land_plan.get(f - land, keys)
        t.keys(keys)
        t.run(1)
        r = framefn()
        r["keys"] = keys
        rows.append(r)
        flew = flew or r["air"]
        if land_plan is not None and land is None and flew and not r["air"]:
            land = f
            keys = land_plan.get(0, keys)
    t.keys("none")
    t.run(45)
    return rows


def landing(rows):
    """The first frame on the ground after a frame in the air."""
    flew = False
    for f, r in enumerate(rows):
        if flew and not r["air"]:
            return f
        flew = flew or r["air"]
    return None


def soma_uppose(check="soma-uppose", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_UPPOSE_MUTATE", "")
    if mut and mut not in MUTATIONS:
        raise ValueError("SOMA_UPPOSE_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    name = "soma-uppose" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    try:
        img, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                    test_hooks="hero-probe", defines={MUTATIONS[mut]: 1} if mut else None,
                                    **C.base_opts(base))
    except Exception as e:      # noqa: BLE001
        if "hero-probe" in str(e) and "src/samus" in str(e) and "overlaps" in str(e):
            return None, {"skipped": "hero-probe cannot be built beside this src/samus: %s" % e}
        raise
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []
    delta = layout.load().aria_delta
    sig = frame_sigs(open(img, "rb").read(), delta)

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
        h = t.mem(ptrs[AN_UP], 4 + 4 * len(UP_FRAMES))
        res["aria_anim_23"] = [h[4 + 4 * i] for i in range(h[0] | h[1] << 8)]
        want(res["aria_anim_23"] == UP_FRAMES, "Aria's animation 23 is %r, not the frames measured %r",
             res["aria_anim_23"], UP_FRAMES)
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
        t.write(A_ABIL_OWN, 8, (t.read(A_ABIL_OWN, 8) & 0xF0) | 1)
        t.write(A_ABIL_ON, 8, t.read(A_ABIL_ON, 8) | 1)

        def ax():
            return int.from_bytes(t.mem(ENT + 0x40, 4), "little", signed=True) / 65536.0 + t.read(CAM_X, 16)
        x0 = ax() - 60               # (never right of the arrival: 03-23's right door is the crossing to the station)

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
            t.run(60)
        for name, room, plan, frames, land_plan in TRIALS:
            goto_a(x0)
            t.write(A_MP, 16, 80)
            if name.startswith("throw"):
                t.run(100)           # the last spear gone
            aria[name] = run_trial(t, plan, frames, lambda: aria_frame(t, ptrs, sig), land_plan)
        block = bytearray(t.mem(ARIA_PLAYER, 0x190))
        t.shot(os.path.join(out, "A-castle-end.png"))

        # ---- the station: Sector 1's tube room (its mouth to the castle is on the left: he works right of it)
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
            t.run(60)
        for name, room, plan, frames, land_plan in TRIALS:
            if room != "ground":
                continue
            goto_s(sx0)
            t.write(S_MP, 16, 80)
            if name.startswith("throw"):
                t.run(100)
            station[name] = run_trial(t, plan, frames, lambda: station_frame(t, sig), land_plan)
        t.shot(os.path.join(out, "B-tube-end.png"))
        canary = t.mem(CANARY0, CANARY1 - CANARY0)
        want(all(canary[i:i + 4] == bytes.fromhex("3cc3a55a") for i in range(0, len(canary), 4)),
             "the canary over 0x%08X-0x%08X was written: %s", CANARY0, CANARY1 - 1, canary.hex())
        # ---- the jumps in Sector 1's save room (the tube's ceiling is too low for a jump: soma-swing's choice)
        want(to_station(SAVE_ROOM), "no station arrival as Soma (save room)")
        for name, room, plan, frames, land_plan in TRIALS:
            if room != "air":
                continue
            t.keys("LEFT")
            t.run(3)
            t.keys("none")
            t.run(60)
            station[name] = run_trial(t, plan, frames, lambda: station_frame(t, sig), land_plan)
        t.shot(os.path.join(out, "B-save-end.png"))
    finally:
        t.close()

    # ---- the comparison
    cmp = {}
    keys_cmp = ("anim", "swing", "throw")

    def differ(ra, rs, f, tag):
        """Frame f of two runs: the animation, swing and throw; and the frame of his sheet on the screen (OBJ VRAM after
        frame f holds the drawing of frame f - 1, in both worlds), unless both drew the stand then, whose looping
        frames run in whatever phase the time before the trial left them."""
        out = [(tag, f, k, ra[f][k], rs[f][k]) for k in keys_cmp if ra[f][k] != rs[f][k]]
        if f >= 1 and not (ra[f - 1]["anim"] == AN_STAND and rs[f - 1]["anim"] == AN_STAND) \
                and ra[f]["screen"] != rs[f]["screen"]:
            out.append((tag, f, "screen", ra[f]["screen"], rs[f]["screen"]))
        return out
    for name, room, plan, frames, land_plan in TRIALS:
        a, s = aria.get(name), station.get(name)
        if not a or not s:
            want(False, "%s: not run in both worlds", name)
            continue
        c, bad = {}, []
        if room == "air":
            # in the air the animations only, while both rise alike (03-23's ceiling stops Aria's jump on its 11th
            # frame, the save room's does not stop his; the frames of the jump itself are not this check's); from
            # each world's landing frame on, everything
            la, ls = landing(a), landing(s)
            c.update(aria_landing=la, station_landing=ls)
            want(la is not None and ls is not None, "%s: no landing (castle %r, station %r)", name, la, ls)
            if la is None or ls is None:
                continue
            alike = next((f for f in range(min(la, ls)) if abs(a[f]["vy"] - s[f]["vy"]) > 1e-6), min(la, ls))
            c["air_alike"] = alike
            want(alike >= 8, "%s: the two jumps differ from frame %d", name, alike)
            for f in range(alike):
                if a[f]["anim"] != s[f]["anim"]:
                    bad.append(("air", f, "anim", a[f]["anim"], s[f]["anim"]))
            n = min(len(a) - la, len(s) - ls)
            want(n >= 40, "%s: only %d frames after the landing", name, n)
            ra, rs = a[la:la + n], s[ls:ls + n]
            for f in range(n):
                bad += differ(ra, rs, f, "landed")
        else:
            for f in range(frames):
                da, ds = a[f]["x"] - a[0]["x"], s[f]["x"] - s[0]["x"]
                bad += differ(a, s, f, "ground")
                if abs(da - ds) > 0.5 / PX:
                    bad.append(("ground", f, "travel", round(da, 5), round(ds, 5)))
            ra, rs = a, s
        pose_a = next((f for f, r in enumerate(ra) if r["anim"] == AN_UP), None)
        pose_s = next((f for f, r in enumerate(rs) if r["anim"] == AN_UP), None)
        c.update(aria_pose_from=pose_a, station_pose_from=pose_s, differ=bad[:20])
        want(pose_a == ARIA_POSE_FROM[name], "%s: the castle's pose starts on frame %r, not %r as measured (the "
             "reference is not what the check was written for)", name, pose_a, ARIA_POSE_FROM[name])
        for f, an in ARIA_ANIM_AT.get(name, ()):
            want(ra[f]["anim"] == an, "%s: the castle's animation on frame %d is %r, not %r as measured", name, f,
                 ra[f]["anim"], an)
        want(pose_s == pose_a, "%s: the station's pose starts on frame %r, the castle's on %r", name, pose_s, pose_a)
        want(not bad, "%s: %d differences, first %r", name, len(bad), bad[:4])
        if pose_a is not None:
            shown = [r["frame"] for r in ra[pose_a:] if r["anim"] == AN_UP]
            want(set(shown) <= set(UP_FRAMES), "%s: the castle's pose shows frames %r", name, sorted(set(shown)))
        c["aria"] = [[r["anim"], r["frame"], r["screen"], r["state"], round(r["x"] - a[0]["x"], 4), r["vy"],
                      r["keys"]] for r in a]
        c["station"] = [[r["anim"], r["frame"], r["screen"], r["kind"], r["t"], round(r["x"] - s[0]["x"], 4), r["vy"],
                         r["up"], r["move"], r["keys"]] for r in s]
        cmp[name] = c
    res["compare"] = cmp
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-uppose": soma_uppose,
          "soma-uppose-mars-demo": lambda: soma_uppose("soma-uppose-mars-demo", "mars-demo")}
