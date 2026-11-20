"""Soma climbing the station's ladders (docs/design/m8-soma-mode.md 28): src/soma/soma.c ladder_grab and ladder_frame,
his borrowed hanging pose in soma_gfx.c (the lead: "Ladders: Allow Soma to climb"; decision 6: a borrowed pose of his).

soma-ladder           vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New
  with SOMA, a hand-over to the Main Deck's docking hall (0/3, arrival 0x0002). Fusion's rung clipdata is put in the
  room's clipdata in RAM, as the gate checks put blocks; every figure compared is Samus's own on the same cells,
  measured by tools/spikes/soma-mode/ladder.py (HERO=samus):
  W  a wall ladder: column 15, rows 4..10, clip value 0x19 (RIGHT_WALL_RUNGS), the hall's roof opened above it. He
     stands right of it facing left; A, then LEFT held: he catches it while falling (his side against the wall, x
     262), hangs still (no gravity) and is drawn in his hanging frame (Aria's frame 131); UP: 1 px a frame, 24 moving
     frames and one still (hers: the same), his frames 131 and 143 by turns; at the top he pulls himself up on her
     path for her 24 frames (m8-soma-mode.md 41: still, 8 x 3 px up, 4 frames 27 px up moving 2, 1, 1, 1 px across,
     then on the top 1 px a frame to his end), drawn hanging while he rises and crouched after; on the column (x
     247.75, y 63.75, hers after her pull-up: 247.5, 63.75), crouched, and stands.
  D  the same, caught again, DOWN: 1 px a frame with one still frame after 24 (hers), down to the floor (175.75),
     landed (how he left it: 4).
  A  caught again; A with nothing held lets go (2) and he falls.
  C  a ceiling ladder: row 6, columns 13..19, clip value 0x18 (CEILING_RUNGS). A with UP held under it: caught, his
     feet at 146.0 (hers: 146.0, 34 px under the rung row's bottom); RIGHT (he faces left): 6 still frames, then 41
     moving frames of 1 px and 2 still (hers: the same), stopping at the last rung's edge (319.75, hers 319.75);
     DOWN lets go (6) and he lands.
  Also: the unused tail of lane E's reserve (0x030061F4-0x030061FF; 0x030061EC-0x030061F3 is combat.c struct Pic,
  m8-soma-mode.md 35) holds a canary the whole session.
  Round 4 (docs/design/m8-soma-engine-r4.md 9, 10):
  K  his climbing look: on the wall ladder his frames while he climbs are 131 (the reach) and 133 (the grip) by turns,
     every 4 moving frames; along the ceiling ladder 131 only, his body's OAM entries 2 px higher on every other 4
     moving frames (two heights, 2 px apart) and at one height while he hangs still.
  B  his attack from a ladder (the lead: "Soma can't attack while hanging from a ladder or a ledge, he should be able
     to, as Samus does"; Samus, mf samus.c read: on a wall ladder she turns away from the wall to shoot and stays, on a
     ceiling ladder she shoots in her facing): caught on the wall ladder, a Hornoad held 24 px out from the wall at his
     chest (health 999), B: the attack state starts on the press frame (combat.c struct Cmb +0 kind 2, the air's
     swing), he faces away from the wall while it runs, holds still on the ladder (struct Ladder +0 stays 1, his place
     the same), it is drawn in the attack's animation (to its last frame; the frame after shows him hanging), the
     Hornoad is hurt; after it he faces the wall again and UP
     climbs. UP+B there (the spear poked in as his red soul) throws it (kind 5) away from the wall, still on the
     ladder. On the ceiling ladder B
     swings in his facing (kind 2), he stays on it, still.
soma-ladder-mars-demo The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_LADDER_MUTATE): noladder (SOMA_MUT_NO_LADDER: no ladders) must make the check fail: nothing is caught;
nopull (SOMA_MUT_NO_PULL: put on the top at once, as before m8 41) must make it fail at the pull-up; look
(SOMA_MUT_LADDER_LOOK: 131 and 143 by turns, no lift, as before round 4) must fail K; noattack
(SOMA_MUT_LADDER_NO_ATTACK: B does nothing on a ladder, as before round 4) must fail B.
"""
import json
import os

from . import _common as C
from .soma_life import Play, F_X, F_Y, ANIM

HALL = 0x0002
LAD = 0x030061E0                  # soma.c struct Ladder: +0 kind, +5 lets, +6 why, +0xB pulls
PULL_STEP = 0x030064CC            # soma.c struct Pull +8: the pull-up's step (m8 41)
SOMA_MOVE = 0x03006023
CANARY = (0x030061F4, 12)        # (0x030061EC-0x030061F3: combat.c struct Pic, the pictures)
CLIP = (0x0300009C, 0x030000A0)   # gBackgroundsData.pClipDecomp, .clipdataWidth
WALL_RUNGS, CEIL_RUNGS = 0x19, 0x18
PILLAR = [(15, y) for y in range(4, 11)]
ROOF = [(x, y) for x in range(14, 18) for y in range(1, 5) if (x, y) != (15, 4)]
CEILING = [(x, 6) for x in range(13, 20)]
FLOOR_Y = 11 * 64 - 1
# Samus on the same cells (tools/spikes/soma-mode/ladder.py, HERO=samus, 2026-11-17)
WALL_CYCLE = (24, 1)
CEIL_CYCLE = (41, 2)
CEIL_TURN = 6
CEIL_FEET = 146.0
CMB = 0x03006200                  # combat.c struct Cmb: +0 kind, +1 anim, +4 t
DIR = 0x03001244 + 0x12           # gSamusData.direction (0x10 right, 0x20 left)
FRAME_REACH, FRAME_GRIP = 131, 133
MUTS = {"noladder": "SOMA_MUT_NO_LADDER", "nopull": "SOMA_MUT_NO_PULL", "look": "SOMA_MUT_LADDER_LOOK",
        "noattack": "SOMA_MUT_LADDER_NO_ATTACK"}


def body_y(t):
    """The y of his body's upper OAM entry (tile 0, 64 x 32: soma_gfx.c), or None."""
    m = bytes(t.mem(0x07000000, 128 * 8))
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(m[i * 8 + q:i * 8 + q + 2], "little") for q in (0, 2, 4))
        if (a0 & 0x300) != 0x200 and (a2 & 0x3FF) == 0 and (a0 >> 14) == 1 and (a1 >> 14) == 3:
            return a0 & 0xFF
    return None
CEIL_END = 319.75
TOP = (247.5, 63.75)
# m8 41: her pull-up from her last climbing place (263.5, 95.0), per frame (dx, dy) in px: a still frame, 8 frames up
# 3 px, 4 at 27 px up moving across 2, 1, 1, 1 px, then on the top (31.25 up) 1 px a frame; 24 frames, his across
# stopping at his own end (262 to 247.75: 14.25 px)
PULL_PATH = ([(0.0, 0.0)] + [(0.0, -3.0 * k) for k in range(1, 9)] + [(-2.0 - k, -27.0) for k in range(4)]
             + [(max(-6.0 - k, -14.25), -31.25) for k in range(11)])
ANIM_LIST = 0x08639660             # vanilla Aria: Soma's animation list (soma_gfx.c sa_aria_anim_list)


def crouch_frame(img):
    """The first frame of Aria's crouch (animation 2), read from the image's animation list."""
    with open(img, "rb") as fh:
        b = fh.read()
    o = ANIM_LIST + C.layout.load().aria_delta - 0x08000000 + 4 * 2
    a = int.from_bytes(b[o:o + 4], "little") - 0x08000000
    return b[a + 4]


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


def put(t, cells, v):
    for cx, cy in cells:
        t.write(clip_addr(t, cx, cy), 16, v)


def runs(seq):
    """[(value, length)] of consecutive equal values."""
    out = []
    for v in seq:
        if out and out[-1][0] == v:
            out[-1][1] += 1
        else:
            out.append([v, 1])
    return [tuple(x) for x in out]


def session(img, out, want):
    crouch = crouch_frame(img)
    p = Play(img, out, "tmp-l")
    t = p.t
    r = {}

    def pos():
        return t.read(F_X, 16) / 4, t.read(F_Y, 16) / 4

    def place(xpx):
        t.write(F_X, 16, xpx * 4)
        t.write(F_Y, 16, FLOOR_Y)
        t.run(10)
        t.keys("LEFT")
        t.run(1)
        t.keys("none")
        t.run(20)

    def frames(keys, n):
        """n frames with keys held: per frame (kind, x, y, drawn frame)."""
        rec = []
        t.keys(keys)
        for _ in range(n):
            t.run(1)
            rec.append((t.read(LAD, 8),) + pos() + (t.read(ANIM + 3, 8), body_y(t)))
            if rec[-1][0] == 3 and t.read(PULL_STEP, 8) in (5, 14):    # m8 41: pictures of the pull-up
                t.shot(os.path.join(out, "L-pull-%02d.png" % t.read(PULL_STEP, 8)))
        t.keys("none")
        return rec

    def catch_wall():
        put(t, ROOF, 0)
        put(t, PILLAR, WALL_RUNGS)
        place(16 * 16 + 9)
        frames("A", 22)
        return frames("LEFT", 40)

    try:
        p.new()
        p.wait_aria()
        aid = p.exit_to(HALL)
        want(aid == HALL and p.fusion_lit(), "no arrival in the docking hall (%r)", aid)
        for i in range(CANARY[1]):
            t.write(CANARY[0] + i, 8, 0xA5 ^ i)
        r["cells_before"] = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in PILLAR + CEILING]
        want(all(v in (0, 0x10) for v in r["cells_before"]), "the cells used are not plain air or solid: %r",
             r["cells_before"])

        # W: caught, still, up, the top
        rec = catch_wall()
        held = [i for i, f in enumerate(rec) if f[0] == 1]
        r["W_caught_at"] = held[0] if held else None
        r["W_hang"] = rec[-1]
        if held:
            still = rec[held[0] + 1:]
            r["W_still"] = len(set((f[1], f[2]) for f in still)) == 1
        up = frames("UP", 60)
        t.shot(os.path.join(out, "L-wall-climbing.png"))
        dy = [round(a[2] - b[2], 2) for a, b in zip([rec[-1]] + up, up)]
        on = [i for i, f in enumerate(up) if f[0] == 1]
        r["W_up_steps"] = runs(dy[:on[-1] + 1]) if on else []
        r["W_up_frames"] = sorted(set(f[3] for f in up if f[0] == 1))
        # m8 41: the pull-up (kind 3), on her path from where it began
        pull = [i for i, f in enumerate(up) if f[0] == 3]
        if pull:
            x0, y0 = up[pull[0]][1], up[pull[0]][2]
            r["P_path"] = [(round(up[i][1] - x0, 2), round(up[i][2] - y0, 2)) for i in range(pull[0], pull[-1] + 2)]
            r["P_frames"] = [up[i][3] for i in range(pull[0], pull[-1] + 2)]
            r["P_kinds"] = [up[i][0] for i in range(pull[0], pull[-1] + 2)]
        t.run(15)
        r["W_top"] = pos()
        r["W_after"] = {"kind": t.read(LAD, 8), "why": t.read(LAD + 6, 8), "pulls": t.read(LAD + 0xB, 8),
                        "move": t.read(SOMA_MOVE, 8)}
        t.shot(os.path.join(out, "L-wall-top.png"))

        # D: down to the floor
        catch_wall()
        down = frames("DOWN", 70)
        on = [i for i, f in enumerate(down) if f[0] == 1]
        dy = [round(b[2] - a[2], 2) for a, b in zip(down, down[1:])]
        r["D_steps"] = runs(dy[:on[-1]]) if on else []
        t.run(10)
        r["D_end"] = {"pos": pos(), "kind": t.read(LAD, 8), "why": t.read(LAD + 6, 8)}

        # B: the attack from the wall ladder (and the throw), round 4
        from .soma_exp import C_spawn, HORNOAD
        from .soma_life import SPRITES, SOMA_HP
        catch_wall()
        t.run(25)
        hx, hy = t.read(F_X, 16), t.read(F_Y, 16)
        wall_dir = t.read(DIR, 16) & 0x30
        out_dx = 24 * 4 if wall_dir == 0x20 else -24 * 4         # away from the wall
        s_ = C_spawn(t, HORNOAD, hy - 16 * 4, hx + out_dx)
        want(s_ is not None, "B: no free sprite slot for the Hornoad")

        def hold_h():
            if s_ is None:
                return
            a = SPRITES + s_ * 0x38
            hb = bytes(t.mem(a, 0x38))
            top, bot, lft, rgt = (int.from_bytes(hb[o:o + 2], "little", signed=True) for o in (0x0A, 0x0C, 0x0E, 0x10))
            t.write(a + 4, 16, (hx + out_dx - (lft + rgt) // 2) & 0xFFFF)
            t.write(a + 2, 16, (hy - 16 * 4 - (top + bot) // 2) & 0xFFFF)
            t.write(a + 0x14, 16, 999)
            t.write(a + 0x26, 8, 8)
            t.write(SOMA_HP, 16, 300)
        hold_h()
        t.run(2)
        h0 = t.read(SPRITES + s_ * 0x38 + 0x14, 16) if s_ is not None else 0
        att = []
        t.keys("B")
        for i in range(60):
            if i == 2:
                t.keys("none")
            hold_h()
            t.run(1)
            att.append({"kind": t.read(CMB, 8), "ct": t.read(CMB + 4, 8), "lad": t.read(LAD, 8), "dir": t.read(DIR, 16) & 0x30,
                        "x": t.read(F_X, 16), "y": t.read(F_Y, 16), "anim": t.read(ANIM, 8), "canim": t.read(CMB + 1, 8),
                        "hp": t.read(SPRITES + s_ * 0x38 + 0x14, 16) if s_ is not None else None})
            if i == 6:
                t.shot(os.path.join(out, "L-wall-attack.png"))
        r["B_wall"] = {"wall_dir": wall_dir, "rows": att, "hp0": h0}
        climb = frames("UP", 10)
        r["B_wall_climb"] = [f[2] for f in climb]
        if s_ is not None:
            t.write(SPRITES + s_ * 0x38, 16, 0)
        t.run(10)
        t.write(0x03006032, 16, 80)                      # MP for the throw
        t.write(CMB + 5, 8, 1)                          # combat.c struct Cmb +5: the red soul, the Winged Skeleton's
        t.keys("UP+B")
        thr = []
        for i in range(12):
            if i == 2:
                t.keys("none")
            t.run(1)
            thr.append((t.read(CMB, 8), t.read(LAD, 8), t.read(DIR, 16) & 0x30, t.read(CMB + 0x28, 8),
                        t.read(CMB + 0x29, 8)))
        r["B_throw"] = thr
        t.run(40)

        # A: let go
        catch_wall()
        r["A_before"] = t.read(LAD, 8)
        frames("A", 2)
        fall = frames("none", 20)
        r["A_after"] = {"kind": t.read(LAD, 8), "why": t.read(LAD + 6, 8), "fell": fall[-1][2] - fall[0][2]}
        put(t, PILLAR, 0)

        # C: the ceiling ladder
        put(t, CEILING, CEIL_RUNGS)
        place(16 * 16 + 8)
        jump = frames("A+UP", 40)
        held = [i for i, f in enumerate(jump) if f[0] == 2]
        r["C_caught_at"] = held[0] if held else None
        r["C_feet"] = jump[-1][2]
        t.shot(os.path.join(out, "L-ceiling.png"))
        along = frames("RIGHT", 90)
        xs = [jump[-1][1]] + [f[1] for f in along]
        dx = [round(b - a, 2) for a, b in zip(xs, xs[1:])]
        r["C_steps"] = runs(dx)
        r["C_end"] = along[-1][1:3]
        r["C_frames"] = sorted(set(f[3] for f in along))
        moving = [f for f, d in zip(along, dx) if d]
        r["K_ceiling_y"] = sorted(set(f[4] for f in moving if f[4] is not None))
        r["K_ceiling_frames"] = sorted(set(f[3] for f in moving))
        still = frames("none", 12)
        r["K_ceiling_still_y"] = sorted(set(f[4] for f in still[4:] if f[4] is not None))
        cdir = t.read(DIR, 16) & 0x30
        t.keys("B")
        catt = []
        for i in range(40):
            if i == 2:
                t.keys("none")
            t.run(1)
            catt.append((t.read(CMB, 8), t.read(LAD, 8), t.read(DIR, 16) & 0x30, t.read(F_X, 16), t.read(F_Y, 16)))
        r["B_ceiling"] = {"dir": cdir, "rows": catt}
        t.run(20)
        frames("DOWN", 2)
        t.run(40)
        r["C_after"] = {"kind": t.read(LAD, 8), "why": t.read(LAD + 6, 8), "pos": pos()}
        put(t, CEILING, 0)
        r["canary"] = all(t.read(CANARY[0] + i, 8) == 0xA5 ^ i for i in range(CANARY[1]))
    finally:
        t.close()

    want(r.get("canary"), "the canary in 0x030061F4-0x030061FF was written")
    want(r["W_caught_at"] is not None and abs(r["W_hang"][1] - 262.0) < 0.3 and r.get("W_still"),
         "the wall ladder was not caught and held still beside its wall: %r %r", r["W_caught_at"], r["W_hang"])
    want(r["W_hang"][3] == 131, "not drawn in his hanging frame (131) on the wall ladder: %r", r["W_hang"][3])
    st = r["W_up_steps"]
    want(len(st) >= 3 and st[0] == (1.0, WALL_CYCLE[0]) and st[1] == (0.0, WALL_CYCLE[1])
         and st[2][0] == 1.0, "the climb up is not 24 frames of 1 px and one still (hers): %r", st)
    want(set(r["W_up_frames"]) == {FRAME_REACH, FRAME_GRIP}, "K: his reach and grip (131, 133) not shown by turns "
         "while climbing the wall: %r", r["W_up_frames"])
    want(r.get("P_path") == PULL_PATH and r.get("P_kinds") == [3] * 23 + [0],
         "the pull-up is not her 24 frames on her path (his end 247.75): %r %r", r.get("P_path"), r.get("P_kinds"))
    want(r.get("P_frames") and set(r["P_frames"][:9]) <= {FRAME_REACH, FRAME_GRIP}
         and set(r["P_frames"][9:23]) == {crouch},
         "the pull-up not drawn in his hanging frames, then crouched: %r", r.get("P_frames"))
    want(abs(r["W_top"][0] - 247.75) < 0.3 and abs(r["W_top"][1] - TOP[1]) < 0.3 and r["W_after"]["pulls"] == 1
         and r["W_after"]["kind"] == 0 and r["W_after"]["move"] == 0,
         "not put on the ladder's top and standing (Samus %r): %r %r", TOP, r["W_top"], r["W_after"])
    st = r["D_steps"]
    want(len(st) >= 3 and st[0][0] == 1.0 and st[0][1] >= WALL_CYCLE[0] - 1 and st[1] == (0.0, WALL_CYCLE[1]),
         "the climb down is not 24 frames of 1 px and one still (hers): %r", st)
    want(r["D_end"]["kind"] == 0 and r["D_end"]["why"] == 4 and abs(r["D_end"]["pos"][1] - 175.75) < 0.3,
         "not landed on the floor at the ladder's foot: %r", r["D_end"])
    want(r["A_before"] == 1 and r["A_after"]["kind"] == 0 and r["A_after"]["why"] == 2 and r["A_after"]["fell"] > 4,
         "A did not let go of the wall ladder: %r %r", r["A_before"], r["A_after"])
    want(r["C_caught_at"] is not None and r["C_feet"] == CEIL_FEET,
         "the ceiling ladder not caught with his feet where hers are (%r): %r %r", CEIL_FEET, r["C_caught_at"],
         r["C_feet"])
    st = r["C_steps"]
    want(len(st) >= 4 and st[0] == (0.0, CEIL_TURN) and st[1] == (1.0, CEIL_CYCLE[0])
         and st[2] == (0.0, CEIL_CYCLE[1]) and st[3][0] == 1.0,
         "along the ceiling ladder not as hers (6 still, 41 of 1 px, 2 still): %r", st)
    want(abs(r["C_end"][0] - CEIL_END) < 0.01, "not stopped at the last rung's edge (%r): %r", CEIL_END, r["C_end"])
    want(r["C_after"]["kind"] == 0 and r["C_after"]["why"] == 6 and abs(r["C_after"]["pos"][1] - 175.75) < 0.3,
         "DOWN did not let go of the ceiling ladder: %r", r["C_after"])
    # K: the ceiling's hand-over-hand lift
    ky = r.get("K_ceiling_y", [])
    want(r.get("K_ceiling_frames") == [FRAME_REACH] and len(ky) == 2 and ky[1] - ky[0] == 2
         and len(r.get("K_ceiling_still_y", [])) == 1,
         "K: along the ceiling ladder not 131 at two heights 2 px apart (frames %r, heights %r, still %r)",
         r.get("K_ceiling_frames"), ky, r.get("K_ceiling_still_y"))
    # B: the wall ladder's attack
    bw = r.get("B_wall", {})
    rows = bw.get("rows", [])
    run = [q for q in rows if q["kind"] == 2]
    away = 0x30 ^ bw.get("wall_dir", 0)
    want(rows and rows[0]["kind"] == 2 and run and all(q["dir"] == away and q["lad"] == 1 for q in run)
         and len(set((q["x"], q["y"]) for q in rows)) == 1 and all(q["anim"] == q["canim"] for q in run[1:-1]),
         "B: B on the wall ladder is not his air swing, turned away from the wall, still on the ladder: %r",
         [(q["kind"], q["lad"], q["dir"], q["x"], q["y"], q["anim"]) for q in rows[:6]])
    want(rows and rows[-1]["kind"] == 0 and rows[-1]["dir"] == bw.get("wall_dir") and rows[-1]["lad"] == 1,
         "B: after the attack he does not face the wall again on the ladder: %r", rows[-1:] )
    want(rows and min(q["hp"] for q in rows if q["hp"] is not None) < 999,
         "B: the Hornoad out from the wall was not hurt by the swing")
    cl = r.get("B_wall_climb", [])
    want(cl and cl[-1] < cl[0], "B: UP did not climb after the attack: %r", cl)
    th = r.get("B_throw", [])
    want(th and th[0][0] == 5 and all(q[1] == 1 for q in th) and th[1][2] == away and th[1][3] in (1, 2),
         "B: UP+B on the wall ladder did not throw the red soul away from the wall from the ladder: %r", th[:4])
    bc = r.get("B_ceiling", {})
    crow = bc.get("rows", [])
    want(crow and crow[0][0] == 2 and all(q[1] == 2 for q in crow) and all(q[2] == bc["dir"] for q in crow)
         and len(set((q[3], q[4]) for q in crow)) == 1,
         "B: B on the ceiling ladder is not his air swing in his facing, still on it: %r", crow[:4])
    return r


def soma_ladder(check="soma-ladder", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_LADDER_MUTATE", "")
    name = "soma-ladder" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={MUTS[mut]: 1} if mut else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["L"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-ladder": soma_ladder,
          "soma-ladder-mars-demo": lambda: soma_ladder("soma-ladder-mars-demo", "mars-demo")}
