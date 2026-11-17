"""The Slime soul on the station (docs/design/m8-soma-mode.md 23): src/soma/combat.c slime_step, a gate soul (the lead:
"Missile blocks: Slime Soul").

soma-slime           vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session:
  New with SOMA; his record written from Aria's own player block with the Slime (red soul 31, byte 32) owned and
  equipped and MP 80; a hand-over to Sector 1's west tube room (as soma-exp), a step right. Two missile blocks (clip
  value 0x54, Fusion's MISSILE_BLOCK_NEVER_REFORM) are put in the room's clipdata in RAM, standing on the floor 3 and
  4 blocks ahead of him (a stand-in for a room's own: the break is Fusion's own code either way). UP+B, then 90
  frames. Compared with Aria's rule (SkillSlimeUse 0x0802CFC4, sub_0802CE20, read) and Aria's soul table (read from
  the image): his MP falls by the Slime's cost (20); it is made 12 px in front and 26 px above his feet; it moves
  3 px a frame (within 0.05) at 22.5 to 28.2 degrees below level; it turns up once it meets the floor (its vertical
  step changes sign); the first missile block it reaches is broken (its clip value 0 after: Fusion's missile path,
  ClipdataProcess with CAA_MISSILE, as Fusion's missiles break it).
soma-slime-mars-demo The same on the MARS demo base (skipped without the MARS patch).

Mutation (SOMA_SLIME_MUTATE=noblocks, SC_MUT_SLIME_NO_BLOCKS: it breaks nothing) must make the check fail.
"""
import json
import math
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, F_X, F_Y

import savelayout  # noqa: E402

TUBE_ROOM = 0x0001
SLIME, SLIME_BYTE = 31, 32
CMB = 0x03006200                  # combat.c struct Cmb: +9 thrown, +0x28 the six projectiles (0x18 each)
SOMA_MP = 0x03006032
CLIP = (0x0300009C, 0x030000A0)   # gBackgroundsData.pClipDecomp, .clipdataWidth
MISSILE_BLOCK = 0x54
RED_SOULS = 0x080E1598            # Aria's red soul table (vanilla), 16 bytes a soul: +6 cost


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


def session(img, out, want):
    p = Play(img, out, "tmp-s")
    t = p.t
    b = open(img, "rb").read()
    cost = int.from_bytes(b[RED_SOULS + p.delta - 0x08000000 + 16 * SLIME_BYTE + 6:][:2], "little")
    r = {"cost": cost}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0D] = SLIME_BYTE
        block[0xC0 + SLIME // 2] |= 1 << (4 * (SLIME & 1))
        want(p.put_record(bytes(block), 100, 80) is not None, "the probe could not write his record")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in the tube room (%r)", aid)
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(20)
        x, y = t.read(F_X, 16), t.read(F_Y, 16)
        bx, by = (x // 4 + 40) // 16, (y // 4 - 1) // 16
        cells = [(bx, by), (bx + 1, by)]
        before = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        r["him"], r["cells"], r["cells_before"] = (x / 4, y / 4), cells, before
        want(before == [0, 0], "the cells ahead of him are not air: %r", before)
        for cx, cy in cells:
            t.write(clip_addr(t, cx, cy), 16, MISSILE_BLOCK)
        r["cells_poked"] = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        want(r["cells_poked"] == [MISSILE_BLOCK] * 2, "the missile blocks did not take: %r", r["cells_poked"])
        mp0, n0, mp1 = t.read(SOMA_MP, 16), t.read(CMB + 9, 8), None
        t.keys("UP+B")
        track = []
        for f in range(90):
            if f == 4:
                t.keys("none")
            t.run(1)
            s = bytes(t.mem(CMB + 0x28, 0x18))
            if s[0] == 3:
                track.append((int.from_bytes(s[4:8], "little", signed=True) / 1024,
                              int.from_bytes(s[8:12], "little", signed=True) / 1024))
            if f == 2:
                mp1 = t.read(SOMA_MP, 16)
            if f == 20:
                t.shot(os.path.join(out, "S-slime.png"))
        after = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        r.update(mp=[mp0, mp1], thrown=t.read(CMB + 9, 8) - n0, cells_after=after, track=track[:60])
        want(r["thrown"] == 1 and mp0 - r["mp"][1] == cost == 20, "UP+B did not throw the Slime for its cost: %r", r)
        want(len(track) >= 20, "no Slime flew: %r", track)
        if len(track) >= 20:
            x0, y0 = track[0]
            steps = [(b_[0] - a_[0], b_[1] - a_[1]) for a_, b_ in zip(track, track[1:])]
            speeds = [math.hypot(dx, dy) for dx, dy in steps]
            first = steps[0]
            ang = math.degrees(math.atan2(first[1], first[0]))
            ups = [i for i, (dx, dy) in enumerate(steps) if dy < 0]
            r["start_rel"] = (x0 - x / 4, y0 - y / 4)
            r["speeds"] = (round(min(speeds), 3), round(max(speeds), 3))
            r["first_angle"] = round(ang, 2)
            r["turned_up_at"] = ups[0] if ups else None
            want(abs(r["start_rel"][0] - 12) <= 1 and abs(r["start_rel"][1] + 26) <= 1,
                 "it was not made 12 px ahead and 26 px up: %r", r["start_rel"])
            free = [sp for (dx, dy), sp in zip(steps, speeds)][:10]
            want(all(abs(sp - 3) <= 0.05 for sp in free) and 22.4 <= ang <= 28.3,
                 "its first steps are not 3 px a frame at 22.5-28.2 degrees down: %r %r", free, ang)
            want(ups, "it never turned up at the floor: %r", steps)
        want(after[0] == 0, "the first missile block was not broken: %r -> %r", before, after)
    finally:
        t.close()
    return r


def soma_slime(check="soma-slime", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SLIME_MUTATE", "")
    name = "soma-slime" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={"SC_MUT_SLIME_NO_BLOCKS": 1} if mut == "noblocks" else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["S"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-slime": soma_slime,
          "soma-slime-mars-demo": lambda: soma_slime("soma-slime-mars-demo", "mars-demo")}
