"""Black Panther's soul on the station (docs/design/m8-soma-mode.md 30): src/soma/soma.c (the dash), combat.c
guard_step (the upkeep) and sc_panther_blocks (the gate soul: the lead's "Speed Booster blocks: Black Panther Soul";
section 4: his body breaks one while he dashes, as hers does while she boosts).

soma-panther           vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session:
  New with SOMA; his record written from Aria's own player block with Black Panther (blue soul 3) owned and equipped
  and MP 80; a hand-over to Sector 1's west tube room (as soma-ghost), a step right. Two Speed Booster blocks (clip
  value 0x58, Fusion's SPEEDBOOST_BLOCK_NO_REFORM) are put in the room's clipdata in RAM, the cell column two right of
  his, at his body's two heights. Walking RIGHT he stops at them, and they stay (no dash, no break). R+RIGHT held: the
  soul is on from the press frame (Aria's entity is made on it); the frame after, his speed is 4 px a frame and the
  next frame moves by it (Aria, tools/spikes/soma-mode/hold_soul.py: 1.5, 1.5, then 4 a frame from a walk); the
  blocks break and he runs on through them at 4 px a frame without a stop; MP 80 to 79 on the 30th frame held (Aria:
  the same frame). Let go of R with RIGHT held: two more frames at 4, then 1.5 (Aria's). R+LEFT: the turn (Aria's 24),
  then the dash drawn in Aria's 3; then nothing held: the speed runs out by 0.25 px a frame (3.75, 3.5 ...: Aria's),
  drawn in Aria's 25. A
  canary in 0x03006398-0x030063FF (lane E's reserve after the structs Panther and Water) stays.
soma-panther-mars-demo The same on the MARS demo base (skipped without the MARS patch).

  F  Round 4 (the lead, 2026-11-19: "Can you make Panther flicker like it does in Aria?"; m8-soma-engine-r4.md 6),
     first, in the castle (the reference): New's room 00-00, Black Panther given and equipped in Aria's player block,
     MP 400, R+RIGHT 40 frames (the room's wall ends the dash after about 13); the 2 KiB of his frame's tiles (OBJ
     0x390) every frame of animation 3: the same frame on six of every nine frames, three others once each, and the
     nine begun again (Aria's 3: (43, 2), (40, 1), (43, 2), (41, 1), (43, 2), (42, 1), looped). On the station the
     frames drawn (soma_gfx.c struct Anim +3) over the dash of part P: the same nine, three times over.
Mutations (SOMA_PANTHER_MUTATE) must make the check fail:
  noblocks  SOMA_MUT_PANTHER_NO_BLOCKS: his dash breaks nothing: the blocks stay and stop him.
  slow      SOMA_MUT_PANTHER_SLOW: the dash at the walk's speed.
  once      SOMA_MUT_PANTHER_ONCE: the dash's animation played once, its last frame held (as before round 4): fails F.
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play

TUBE_ROOM = 0x0001
PANTHER = 3
GUARD = 0x030061C4                # combat.c struct Guard: +0 on, +1 blue
PAN = 0x0300638C                  # soma.c struct Panther: +0 dash, +1 fast, +2 frames
CANARY = (0x030063F4, 0x03006400)   # 0x03006390-0x03006397: soma.c struct Water (m8 32); to 0x030063DB the Slime's trail (m8 39); to 0x030063F3 the blue souls' wait (m8 48)
SOMA_S = 0x03006000
SOMA_MP = 0x03006032
ANIM = 0x03006070                 # soma_gfx.c struct Anim: +0 Aria's animation shown
CLIP = (0x0300009C, 0x030000A0)   # gBackgroundsData.pClipDecomp, .clipdataWidth
SPEED_BLOCK = 0x58                # mf CLIPDATA_SPEEDBOOST_BLOCK_NO_REFORM


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


def pos(t):
    def s32(a):
        v = t.read(a, 32)
        return v - (1 << 32) if v & 0x80000000 else v
    return s32(SOMA_S + 4) / 1024.0, s32(SOMA_S + 8) / 1024.0


def run_keys(t, k, n):
    t.keys(k)
    rows = []
    for _ in range(n):
        t.run(1)
        x, y = pos(t)
        rows.append((round(x, 2), round(y, 2), t.read(GUARD, 8), t.read(PAN, 8), t.read(SOMA_MP, 16),
                     t.read(ANIM, 8), t.read(ANIM + 3, 8)))
    return rows


def castle_flicker(t):
    """F, the castle: his frame's tiles every frame of Aria's 3 while R+RIGHT is held."""
    import hashlib
    ent = 0x020004E4
    t.write(V.ARIA_PLAYER + 0xF8 + PANTHER // 2, 8,
            t.read(V.ARIA_PLAYER + 0xF8 + PANTHER // 2, 8) | (1 << (4 * (PANTHER & 1))))
    t.write(V.ARIA_PLAYER + 0x0E, 8, PANTHER)
    t.write(V.ARIA_PLAYER + 0x20 + 4, 16, 400)
    t.write(V.ARIA_PLAYER + 0x20, 16, 400)
    t.run(5)
    t.keys("R+RIGHT")
    seq = []
    for _ in range(40):
        t.run(1)
        if t.read(ent + 0x6D, 8) == 3:
            seq.append(hashlib.sha1(bytes(t.mem(0x06010000 + 0x390 * 32, 2048))).hexdigest()[:8])
    t.keys("none")
    t.run(30)
    return seq


def labels(seq):
    """The sequence as the order its values first appear in (a, b, c ...), so two worlds' frames can be compared."""
    m = {}
    return "".join(m.setdefault(v, "abcdefghijklmnop"[len(m)]) for v in seq)


def nine_cycle(seq, need):
    """The nine-frame pattern seq repeats (from one of its first four frames on, to its end, over `need` frames at
    least), as labels, or None: one value on six of the nine, three others once each."""
    for st in range(4):
        s = seq[st:]
        if len(s) < need:
            return None
        w = s[:9]
        if sorted(w.count(v) for v in set(w)) == [1, 1, 1, 6] and all(s[i] == w[i % 9] for i in range(len(s))):
            # the same loop whatever frame of it the run began on: labelled from its frame after the long one's run
            k = next(i for i in range(9) if w.count(w[i]) == 1)
            return labels(w[k:] + w[:k])
    return None


def steps(rows, x0):
    xs = [x0] + [r[0] for r in rows]
    return [round(b - a, 2) for a, b in zip(xs, xs[1:])]


def session(img, out, want):
    p = Play(img, out, "tmp-p")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        r["F_castle"] = castle_flicker(t)
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0E] = PANTHER
        block[0xF8 + PANTHER // 2] |= 1 << (4 * (PANTHER & 1))
        want(p.put_record(bytes(block), 100, 80) is not None, "the probe could not write his record")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in the tube room (%r)", aid)
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(20)
        for a in range(CANARY[0], CANARY[1], 4):
            t.write(a, 32, 0x5A5A5A5A)
        x0, y0 = pos(t)
        col = int(x0) // 16 + 2
        cells = [(col, (int(y0) - 4) // 16), (col, (int(y0) - 20) // 16)]
        r["him"], r["cells"] = (x0, y0), cells
        r["cells_before"] = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        want(r["cells_before"] == [0, 0], "the cells right of him are not air: %r", r["cells_before"])
        for cx, cy in cells:
            t.write(clip_addr(t, cx, cy), 16, SPEED_BLOCK)
        r["cells_poked"] = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        # walking: the blocks stop him and stay
        walk = run_keys(t, "RIGHT", 30)
        t.keys("none")
        t.run(10)
        r["walk_x"] = pos(t)[0]
        r["cells_walked"] = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        want(r["cells_poked"] == [SPEED_BLOCK] * 2, "not set up: %r", r["cells_poked"])
        want(r["cells_walked"] == [SPEED_BLOCK] * 2 and r["walk_x"] < col * 16 - 5,
             "walking (no dash) the blocks did not stop him: %r, x %r", r["cells_walked"], r["walk_x"])
        want(max(steps(walk, x0)) == 1.5, "his walk is not 1.5 px a frame: %r", steps(walk, x0)[:8])
        # the dash: R+RIGHT held 32 frames
        xa = pos(t)[0]
        mp0 = t.read(SOMA_MP, 16)
        dash = run_keys(t, "R+RIGHT", 32)
        st = steps(dash, xa)
        r["dash"], r["dash_steps"] = dash, st
        r["cells_dashed"] = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        want(dash[0][2] == 1, "the soul is not on on the press frame: %r", dash[0])
        want(r["cells_dashed"] == [0, 0], "his dash did not break the Speed Booster blocks: %r", r["cells_dashed"])
        want(dash[-1][0] > col * 16 + 32, "he did not run on through the blocks: x %r", dash[-1][0])
        # Aria: 1.5 on the press frame (here 0: he stands at the blocks), then 4 a frame (the first 4 moves the frame
        # after the speed was set), unbroken through the blocks
        fours = [s for s in st[2:20]]
        want(fours == [4.0] * len(fours), "not 4 px a frame through the blocks (Aria's): %r", st[:20])
        want(all(row[3] == 1 for row in dash[1:]), "the dash flag is not up while dashing: %r",
             [row[3] for row in dash])
        want(all(row[5] == 3 for row in dash[3:]), "not drawn in Aria's 3 while dashing: %r", [row[5] for row in dash])
        # F: the dash's frames loop as Aria's (the flicker)
        r["F_station"] = [row[6] for row in dash if row[5] == 3]
        fc, fs = nine_cycle(r["F_castle"], 12), nine_cycle(r["F_station"], 27)
        r["F_cycles"] = (fc, fs)
        want(fc, "F: the castle's dash frames are not the nine-frame loop of Aria's 3 (the reference is not what the "
             "check was written for): %r", labels(r["F_castle"]))
        want(fs and fs == fc, "F: the station's dash frames %r are not the castle's loop (%r)", r["F_station"], fc)
        mps = [row[4] for row in dash]
        r["dash_mp"] = mps
        # Aria: 80 to 79 on the 30th frame held (index 29); the unit's own return of 1 every 64 frames may add one
        drop = [i for i in range(1, len(mps)) if mps[i] < mps[i - 1]]
        want(drop == [29], "MP not drained as Aria's (1 on the 30th frame held): %r from %r", drop, mp0)
        # let go of R, RIGHT held: one more frame at 4, then the walk
        rel = run_keys(t, "RIGHT", 6)
        r["release_steps"] = steps(rel, dash[-1][0])
        want(r["release_steps"][:3] == [4.0, 4.0, 1.5] and rel[0][2] == 0,
             "letting go of R did not give the walk back as Aria's (4, 4, then 1.5): %r", r["release_steps"])
        # dash back left (the turn first), then nothing held: the speed runs out by 0.25 a frame, drawn in 25
        back = run_keys(t, "R+LEFT", 12)
        r["back_anims"] = [row[5] for row in back]
        want(24 in r["back_anims"][:4] and r["back_anims"][-1] == 3, "the turn while dashing is not Aria's 24, "
             "then 3: %r", r["back_anims"])
        xb = pos(t)[0]
        skid = run_keys(t, "none", 20)
        r["skid_steps"] = steps(skid, xb)
        r["skid_anims"] = [row[5] for row in skid]
        want(r["skid_steps"][:6] == [-4.0, -3.75, -3.5, -3.25, -3.0, -2.75],
             "the dash's speed does not run out as Aria's (0.25 a frame): %r", r["skid_steps"])
        want(r["skid_anims"][:16] == [25] * 16, "the run-out is not drawn in Aria's 25: %r", r["skid_anims"])
        t.shot(os.path.join(out, "P-after.png"))
        r["canary"] = [t.read(a, 32) for a in range(CANARY[0], CANARY[1], 4)]
        want(all(v == 0x5A5A5A5A for v in r["canary"]), "lane E's free range was written: %r",
             [hex(v) for v in r["canary"] if v != 0x5A5A5A5A][:4])
    finally:
        t.close()
    return r


def soma_panther(check="soma-panther", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_PANTHER_MUTATE", "")
    name = "soma-panther" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    defines = {"noblocks": {"SOMA_MUT_PANTHER_NO_BLOCKS": 1}, "slow": {"SOMA_MUT_PANTHER_SLOW": 1},
               "once": {"SOMA_MUT_PANTHER_ONCE": 1}}.get(mut)
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defines, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["P"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-panther": soma_panther,
          "soma-panther-mars-demo": lambda: soma_panther("soma-panther-mars-demo", "mars-demo")}
