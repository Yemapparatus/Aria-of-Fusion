"""Lane O, round 6 (docs/design/m8-soma-souls.md 41): what the station's enemies see while his red souls are out
(src/soma/sight.c, the patches soma-ai-sec and soma-ai-pri on Fusion's SpriteUpdate), and Killer Mantle's list. In
soma-reds5c's session (Sector 1 room 21, he faces left), with the room's ground Zebesian (sprite slot 1, mf
PSPRITE_ZEBESIAN_GROUND 0x73, a chosen sprite) as the witness: its own AI decides by Fusion's
ZebesianGroundCheckInRange (mf zebesian_ground.c, read): with Samus's place in front of it within 4 blocks it starts its
jump warning (pose 0x17), within 13 its shot (0x29), behind it within 13 it turns round (pose 3). So where it thinks
Samus is shows in the pose it takes. Each part puts it 40 px before him (to his left), facing him (X_FLIP), walking
(pose 2), not frozen, then watches its pose; his HP and invincibility are held as soma-reds5c holds them.

soma-sight       vanilla base; the soma-life image (hero units, hero-probe).
  D  The Waiter Skeleton's dish (41.1): thrown left, it rests about 76 px before him (Aria's measured 76.25); with the
     Zebesian between it and him (the dish behind the Zebesian, he in front) it turns round toward the dish (pose 3)
     and starts no jump at him (0x17), while struct Sight counts AI calls run with the dish's place (+8) and holds that
     place (+2, +4: the dish's x, its floor). After the dish is gone it jumps at him (pose 0x17).
  K  The Killer Doll (41.1): the same with the doll at rest (about 68 px before him, Aria's measured 68.2); the
     Zebesian's health unchanged all along (Aria's doll has no box).
  N  Nemesis (41.2): with the Zebesian 40 px before him facing him for 60 frames: no jump, no shot, no turn (it does not
     see him), struct Sight +0xA counting; then, Nemesis still out, put on him with his invincibility let go: his HP
     falls (its touch still hurts him).
  C  Chronomage (41.3): the Zebesian placed while time stands: its place, pose, animation frame and the counter of its
     frame do not change for the stop's frames; after the stop (frame 300 on) it acts (pose 0x17, him in front). The
     music group playing has its hold bit (+0x1E bit 0) set from the stop's first frame to its last and clear after; a
     BG and an OBJ row-8 colour are the negative (c ^ 0x7FFF) of what they were while the clock is out, and the same as
     before after it; OBJ rows 0-3 unchanged.
  B  (round 6's playtest batch, 42.5) Chronomage again: the Zebesian 6 blocks before him shoots; with its beams out
     time stands: the Zebesian and each beam keep their places for the stop; a sprite forming from an X (pose 0x59)
     keeps its pose, and one put on him does not move.
  M  Killer Mantle (41.4): thrown with the Zebesian in its cape: the Zebesian (not on the list) takes an ordinary hit
     (less than its health); with its id read as a Gold Zebesian (0xA2) for the frames of the cape, a Ripper (0x88: no
     weakness to a red soul at all) and a Powamp (0xBD), each loses its whole health on the hit and struct Sight +0x14
     counts the kill (the id written back and its health put back after each).
soma-sight-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_SIGHT_MUTATE), each must make the check fail:
  off     SIGHT_MUT_OFF: nothing is drawn, hidden or stopped (D, K, N, C fail).
  noneg   SIGHT_MUT_NO_NEG: no negative palettes (C fails).
  nohold  SIGHT_MUT_NO_HOLD: the music is not held (C fails).
  mantle  SIGHT_MUT_MANTLE_NONE: Killer Mantle kills nothing at once (M fails).
  stopexempt SIGHT_MUT_STOP_EXEMPT: the stop passes by what the redirects pass by (B fails).
"""
import json
import os

from . import _common as C
from .soma_souls_red import keep_on, hold_him, him, clear_slots, s16, SOMA_S, SOMA_MP, CMB, SPEAR0, ENEMY
from .soma_reds5 import slots
from .soma_reds5c import keep_at, wait_still, session as session_c

MUTS = {"off": "SIGHT_MUT_OFF", "noneg": "SIGHT_MUT_NO_NEG", "nohold": "SIGHT_MUT_NO_HOLD",
        "mantle": "SIGHT_MUT_MANTLE_NONE", "stopexempt": "SIGHT_MUT_STOP_EXEMPT"}
WAITER, KDOLL, NEMESIS, CHRONO, MANTLE = 19, 51, 52, 55, 53     # equipped bytes
K_THROW, K_KDOLL, K_NEMESIS, K_CHRONO, K_MANTLE = 0x18, 0x39, 0x31, 0x33, 0x36
SG = 0x03006EA0
P_WALK, P_TURN, P_JUMPWARN, P_SHOOT = 2, 3, 0x17, 0x29
MUSIC_ROM = 0x080A8CDC            # mf sMusicTrackDataRom (vanilla; the same on MARS: sound.c's symbol)
INVINC_W = 0x03001244 + 5         # gSamusData invincibilityTimer


def sg(t):
    b = bytes(t.mem(SG, 0x1A))
    w = lambda o: int.from_bytes(b[o:o + 2], "little")  # noqa: E731
    return {"mode": b[0], "x": w(2), "y": w(4), "neg": b[6], "held": b[7], "drawn": w(8), "hidden": w(0xA),
            "stopped": w(0xC), "kills": w(0x14), "negs": b[0x16], "holds": b[0x17], "last": b[0x18], "lastKill": b[0x19]}


def enemy(t):
    b = bytes(t.mem(ENEMY, 0x38))
    return {"x": int.from_bytes(b[4:6], "little"), "y": int.from_bytes(b[2:4], "little"), "pose": b[0x24],
            "frame": int.from_bytes(b[0x16:0x18], "little"), "cnt": b[0x1C], "hp": int.from_bytes(b[0x14:0x16], "little"),
            "status": int.from_bytes(b[0:2], "little"), "id": b[0x1D]}


def place_witness(t, dx=-40, hp=500):
    """The Zebesian dx px before him (left), on his floor, facing him, walking, not frozen."""
    hx, hy = him(t)
    t.write(ENEMY + 0x32, 8, 0)
    t.write(ENEMY + 4, 16, ((hx + dx) * 4) & 0xFFFF)
    t.write(ENEMY + 2, 16, (((hy + 8) // 16) * 64) & 0xFFFF)     # on the floor's top row (its feet in the block)
    t.write(ENEMY + 0x24, 8, P_WALK)
    st = t.read(ENEMY, 16)
    t.write(ENEMY, 16, (st | 0x40) & 0xFFFF)          # X_FLIP: facing right, toward him
    t.write(ENEMY + 0x14, 16, max(t.read(ENEMY + 0x14, 16), hp))


def park(t):
    """The Zebesian far away and frozen (keep_at's), not a witness."""
    keep_at(t, 100, -100)()


def press(t, soul, mp):
    clear_slots(t)
    t.write(CMB + 5, 8, soul)
    t.write(SOMA_MP, 16, mp)
    for _ in range(4):
        hold_him(t)
        park(t)
        t.run(1)
    t.keys("UP+B")


def step(t, f):
    if f == 2:
        t.keys("none")
    hold_him(t)
    t.run(1)


def kind_out(t, kind):
    return next((s for s in slots(t) if s["on"] == kind), None)


def draw_part(p, want, name, soul, kind, settle):
    """The dish or the doll: thrown left, at rest by `settle`; the witness placed between it and him."""
    t = p.t
    r = {}
    press(t, soul, 200)
    hx, hy = him(t)
    for f in range(settle):
        park(t)
        step(t, f)
    s = kind_out(t, kind)
    want(s is not None, "%s: no slot of kind 0x%X at rest", name, kind)
    if s is None:
        return r
    dx = (s["x"] >> 10) - hx
    r["rest"] = (dx, (s["y"] >> 10) - hy)
    want(dx < -20 and kind_out(t, kind) and (kind_out(t, kind)["x"], kind_out(t, kind)["y"]) == (s["x"], s["y"]),
         "%s: not at rest before him: %r", name, r["rest"])
    g0 = sg(t)
    place_witness(t, dx // 2)
    hp0 = t.read(ENEMY + 0x14, 16)
    poses = []
    for f in range(60):
        hold_him(t)
        t.run(1)
        poses.append(t.read(ENEMY + 0x24, 8))
    g1 = sg(t)
    r["poses"] = poses
    r["sg"] = (g0, g1)
    r["dealt"] = hp0 - t.read(ENEMY + 0x14, 16)
    want(P_TURN in poses and P_JUMPWARN not in poses,
         "%s: the Zebesian between it and him did not turn round toward it (pose 3) or jumped at him: %r", name, poses)
    want(g1["drawn"] > g0["drawn"] and g1["x"] == (s["x"] >> 10) * 4,
         "%s: struct Sight did not run AIs with its place: %r", name, (g1, s["x"] >> 10))
    return r


def after_gone(p, want, name, kind, r):
    """Once the soul is gone the witness, placed again, jumps at him."""
    t = p.t
    for _ in range(400):
        if kind_out(t, kind) is None:
            break
        park(t)
        hold_him(t)
        t.run(1)
    wait_still(t, 4)
    place_witness(t, -40)
    poses = []
    for _ in range(30):
        hold_him(t)
        t.run(1)
        poses.append(t.read(ENEMY + 0x24, 8))
    r["after"] = poses
    want(P_JUMPWARN in poses, "%s: with it gone, the Zebesian 40 px before him did not jump at him: %r", name, poses)
    park(t)
    wait_still(t, 30)


def part_d(p, img, want):
    r = draw_part(p, want, "D", WAITER, K_THROW, 60)
    after_gone(p, want, "D", K_THROW, r)
    return r


def part_k(p, img, want):
    r = draw_part(p, want, "K", KDOLL, K_KDOLL, 90)
    want(r.get("dealt", 1) == 0, "K: the doll hurt the Zebesian: %r", r.get("dealt"))
    after_gone(p, want, "K", K_KDOLL, r)
    return r


def part_n(p, img, want):
    t = p.t
    r = {}
    press(t, NEMESIS, 200)
    for f in range(4):
        park(t)
        step(t, f)
    want(kind_out(t, K_NEMESIS) is not None, "N: Nemesis not out")
    g0 = sg(t)
    place_witness(t, -40)
    poses = []
    for f in range(60):
        hold_him(t)
        t.run(1)
        poses.append(t.read(ENEMY + 0x24, 8))
    g1 = sg(t)
    r["poses"], r["sg"] = poses, (g0, g1)
    want(not ({P_JUMPWARN, P_SHOOT, P_TURN} & set(poses)), "N: the Zebesian saw him (jump, shot or turn): %r", poses)
    want(g1["hidden"] > g0["hidden"], "N: struct Sight did not hide him from any AI: %r", (g0, g1))
    # its touch still hurts him: put on him, his invincibility let go
    hx, hy = him(t)
    hp0 = t.read(SOMA_S + 0x30, 16)
    hurt = None
    for f in range(20):
        t.write(SOMA_S + 0x30, 16, 100)
        hp0 = 100
        t.write(INVINC_W, 8, 0)
        keep_on(t, hx * 4, (hy - 14) * 4)
        t.write(ENEMY + 0x32, 8, 0)                  # (not frozen: a frozen sprite is a platform, it hurts nothing)
        t.run(1)
        if t.read(SOMA_S + 0x30, 16) < hp0:
            hurt = f
            break
    r["hurt"] = hurt
    want(hurt is not None and kind_out(t, K_NEMESIS) is not None,
         "N: the Zebesian's touch did not hurt him while Nemesis was out: %r", hurt)
    park(t)
    for _ in range(400):
        if kind_out(t, K_NEMESIS) is None:
            break
        hold_him(t)
        park(t)
        t.run(1)
    wait_still(t, 30)
    return r


def music_tracks(t, img, delta):
    """(group, TrackData address) of groups 0 and 1 (Fusion's music)."""
    out = []
    for g in (0, 1):
        a = int.from_bytes(img[MUSIC_ROM - 0x08000000 + 12 * g:][:4], "little")
        out.append((g, a))
    return out


def part_c(p, img, want):
    t = p.t
    r = {}
    tracks = music_tracks(t, img, p.delta)
    pal0 = (bytes(t.mem(0x05000000, 512)), bytes(t.mem(0x05000200, 512)))
    playing = [(g, a) for g, a in tracks if t.read(a, 8) & 2]
    r["playing"] = [g for g, a in playing]
    want(playing, "C: no music group playing in room 21: %r", [(g, t.read(a, 8)) for g, a in tracks])
    press(t, CHRONO, 200)
    for f in range(6):
        park(t)
        step(t, f)
    want(kind_out(t, K_CHRONO) is not None, "C: Chronomage not out")
    place_witness(t, -40)
    hold_him(t)
    t.run(1)
    e0 = enemy(t)                                       # (after its first frame stopped: X_FLIP and pose settled)
    held, same, negs, n = [], [], [], 7
    while kind_out(t, K_CHRONO) is not None and n < 400:
        hold_him(t)
        t.run(1)
        n += 1
        e = enemy(t)
        if n < 12:
            r.setdefault("early", []).append((n, e, sg(t)))
        same.append((n, (e["x"], e["y"], e["pose"], e["frame"], e["cnt"]) == (e0["x"], e0["y"], e0["pose"], e0["frame"],
                                                                              e0["cnt"])))
        held.append((n, all(t.read(a + 0x1E, 8) & 1 for g, a in playing)))
        if n == 10:
            r["mus"] = [(g, t.read(a, 8), t.read(a + 0x1E, 8), t.read(a + 0x1C, 8)) for g, a in tracks] + [
                ("info20", t.read(0x030019D0 + 0x20, 8))]
        if n in (30, 200, 310):
            negs.append((n, bytes(t.mem(0x05000000, 512)), bytes(t.mem(0x05000200, 512))))
    g = sg(t)
    r["end"] = n
    stop_frames = [f for f, s in same if f < 299]
    moved = [f for f, s in same if not s]
    r["moved"] = moved[:3]
    want(stop_frames and all(s for f, s in same if f < 299) and moved and min(moved) >= 299,
         "C: the Zebesian moved or animated during the stop, or never after it: %r", moved[:5])
    want(all(h for f, h in held if f < 299) and not any(h for f, h in held if f > 301),
         "C: the music not held for the stop or not let go after it: %r",
         [f for f, h in held if (f < 299) != h][:5])
    bad = []
    for f, bg, ob in negs:
        for i in (1, 33, 100, 200):
            o = int.from_bytes(pal0[0][2 * i:2 * i + 2], "little")
            if int.from_bytes(bg[2 * i:2 * i + 2], "little") != o ^ 0x7FFF:
                bad.append(("bg", f, i))
        for i in (8 * 16 + 1, 9 * 16 + 3):
            o = int.from_bytes(pal0[1][2 * i:2 * i + 2], "little")
            if int.from_bytes(ob[2 * i:2 * i + 2], "little") != o ^ 0x7FFF:
                bad.append(("obj", f, i))
        if ob[96:128] != pal0[1][96:128]:
            bad.append(("obj row 3 (the HUD) changed", f))
    want(negs and not bad, "C: the palettes not their negative while the clock was out: %r", bad[:4])
    wait_still(t, 4)
    after = (bytes(t.mem(0x05000000, 512)), bytes(t.mem(0x05000200, 512)))
    r["restored"] = after[0][:32] + after[0][64:] == pal0[0][:32] + pal0[0][64:] and after[1][256:] == pal0[1][256:]
    r["diff"] = ([i for i in range(256) if after[0][2 * i:2 * i + 2] != pal0[0][2 * i:2 * i + 2]][:8],
                 [i for i in range(128, 256) if after[1][2 * i:2 * i + 2] != pal0[1][2 * i:2 * i + 2]][:8])
    want(r["restored"], "C: the palettes not as before after the clock")
    r["sg"] = g
    want(g["stopped"] > 0 and g["holds"] >= 1 and g["negs"] >= 1, "C: struct Sight counted no stop: %r", g)
    # after the stop: him in front, it jumps
    poses = []
    place_witness(t, -40)
    for _ in range(30):
        hold_him(t)
        t.run(1)
        poses.append(t.read(ENEMY + 0x24, 8))
    r["after"] = poses
    want(P_JUMPWARN in poses, "C: after the stop the Zebesian did not act: %r", poses)
    park(t)
    wait_still(t, 30)
    return r


def part_m(p, img, want):
    t = p.t
    r = {}
    first = None
    for idv, killed in ((None, False), (0xA2, True), (0x88, True), (0xBD, True)):
        keep = bytes(t.mem(ENEMY, 0x38))
        for attempt in range(6):                        # (a throw right after a kill is refused: its LEVEL UP)
            press(t, MANTLE, 200)
            hx, hy = him(t)
            k0 = sg(t)["kills"]
            own = t.read(ENEMY + 0x1D, 8)
            dealt, f_hit, thrown = 0, None, True
            for f in range(26):
                if f == 2:
                    t.keys("none")
                hold_him(t)
                side = 16 if t.read(0x03001244 + 0x12, 16) & 0x10 else -16     # (in front of him: gSamusData direction)
                keep_on(t, (hx + side) * 4, (hy - 20) * 4)
                t.write(ENEMY + 0x32, 8, 30)
                t.write(ENEMY + 0x14, 16, 500)
                t.write(ENEMY + 0x2C, 8, 0)                  # (its stun flash: his attacks wait one out)
                if idv is not None and f >= (first or 0) and f_hit is None:
                    t.write(ENEMY + 0x1D, 8, idv)        # (from the ordinary hit's frame only: its own AI runs after)
                t.run(1)
                hp = t.read(ENEMY + 0x14, 16)
                if idv is not None:
                    t.write(ENEMY + 0x1D, 8, own)
                if f == 1 and kind_out(t, K_MANTLE) is None:
                    thrown = False
                    break
                if hp < 500 and f_hit is None:
                    f_hit, dealt = f, 500 - hp
                    for o in range(0, 0x38, 4):          # (a kill undone: the witness's record as it was)
                        if o not in (0, 4):
                            t.write(ENEMY + o, 32, int.from_bytes(keep[o:o + 4], "little"))
                    t.write(ENEMY + 0x14, 16, 500)
                    if first is None:
                        first = f
            if thrown:
                break
            t.keys("none")
            park(t)
            wait_still(t, 60)
        g = sg(t)
        key = "%02X" % (idv or own)
        r[key] = {"hit": f_hit, "dealt": dealt, "kills": g["kills"] - k0, "last": g["lastKill"]}
        if killed:
            want(dealt == 500 and g["kills"] - k0 == 1 and g["lastKill"] == idv,
                 "M: Killer Mantle did not kill sprite id 0x%X at once: %r", idv, r[key])
        else:
            want(0 < dealt < 500 and g["kills"] == k0, "M: the Zebesian (not on the list) did not take an ordinary hit: %r",
                 r[key])
        park(t)
        wait_still(t, 30)
        for _ in range(200):                            # (a kill's LEVEL UP stands the world still: wait it out)
            if not t.read(0x0300648A, 8):
                break
            hold_him(t)
            t.run(1)
        wait_still(t, 10)
    return r


def part_b(p, img, want):
    """(Round 6's playtest batch, the lead: "Chronomage didn't fully freeze enemies, I still had some Space Pirates
    moving, and their projectile beams didn't freeze".) The Zebesian put 6 blocks before him, facing him, walking: it
    shoots (pose 0x29); with its beams out, Chronomage: the Zebesian and each beam stand while time stands."""
    t = p.t
    r = {}
    place_witness(t, -96)
    beams, f0 = [], None
    for f in range(120):
        hold_him(t)
        t.run(1)
        beams = [i for i in range(24) if t.read(0x03000140 + 0x38 * i, 16) & 1 and t.read(0x03000140 + 0x38 * i + 0x34, 8)
                 & 0x80 and t.read(0x03000140 + 0x38 * i + 0x23, 8) == 1]
        if beams:
            f0 = f
            break
    r["shot_at"], r["beams"] = f0, beams
    want(beams, "B: the Zebesian 6 blocks before him did not shoot in 120 frames (pose %r)", t.read(ENEMY + 0x24, 8))
    if not beams:
        park(t)
        return r
    press(t, CHRONO, 200)
    for f in range(4):
        step(t, f)
    sx = lambda i: (t.read(0x03000140 + 0x38 * i + 4, 16), t.read(0x03000140 + 0x38 * i + 2, 16),  # noqa: E731
                    t.read(0x03000140 + 0x38 * i, 16) & 1)
    s0 = {i: sx(i) for i in beams + [1]}
    moved = []
    for f in range(4, 200):
        hold_him(t)
        t.run(1)
        for i in s0:
            if sx(i) != s0[i]:
                moved.append((f, i, s0[i], sx(i)))
        if moved:
            break
    r["moved"] = moved[:3]
    r["sprites"] = {i: (t.read(0x03000140 + 0x38 * i + 0x1D, 8), t.read(0x03000140 + 0x38 * i + 0x24, 8)) for i in s0}
    want(not moved, "B: during Chronomage's stop the Zebesian or its beam moved: %r", moved[:3])
    for _ in range(200):
        if kind_out(t, K_CHRONO) is None:
            break
        hold_him(t)
        t.run(1)
    park(t)
    wait_still(t, 60)
    # forming from an X (pose 0x59, as Fusion's Space Pirates often come) and touching him: they stand too
    press(t, CHRONO, 200)
    for f in range(4):
        step(t, f)
    place_witness(t, -40)
    t.write(ENEMY + 0x24, 8, 0x59)
    seen = []
    for f in range(60):
        hold_him(t)
        t.run(1)
        seen.append(enemy(t)["pose"])
    r["forming"] = sorted(set(seen))
    want(set(seen) == {0x59}, "B: a sprite forming from an X ran during the stop (its pose %r)", r["forming"])
    hx, hy = him(t)
    t.write(ENEMY + 0x24, 8, P_WALK)
    keep_on(t, hx * 4, (hy - 14) * 4)
    e0 = None
    touch, still = [], []
    for f in range(40):
        hold_him(t)
        t.run(1)
        e = enemy(t)
        touch.append(bool(e["status"] & 0x800))
        if e0 is None:
            e0 = e
        still.append((e["x"], e["y"], e["pose"], e["frame"]) == (e0["x"], e0["y"], e0["pose"], e0["frame"]))
    r["touching"] = (sum(touch), sum(still))
    want(all(still), "B: a sprite on him moved during the stop (touching on %d frames)" % sum(touch))
    for _ in range(300):
        if kind_out(t, K_CHRONO) is None:
            break
        hold_him(t)
        t.run(1)
    park(t)
    t.write(ENEMY + 0x24, 8, P_WALK)
    wait_still(t, 60)
    return r


PARTS = [("D", part_d), ("K", part_k), ("N", part_n), ("C", part_c), ("M", part_m), ("B", part_b)]   # (B last: it
# leaves the witness in poses of its own)


def soma_sight(check="soma-sight", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SIGHT_MUTATE", "")
    name = "soma-sight" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    defs = {MUTS[mut]: 1} if mut in MUTS else {}
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defs or None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    parts = os.environ.get("SOMA_SIGHT_PARTS", "")
    res.update(session_c(img, out, want, parts.split(",") if parts else None, PARTS))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-sight": soma_sight,
          "soma-sight-mars-demo": lambda: soma_sight("soma-sight-mars-demo", "mars-demo")}
