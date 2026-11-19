"""Mandragora's soul on the station (docs/design/m8-soma-mode.md 25): src/soma/combat.c mandragora_step, a gate soul
(the lead: "Power Bomb blocks: Mandragora Soul"; decision 5: it breaks bomb blocks too, as a power bomb does).

soma-mandragora      vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session:
  New with SOMA; his record written from Aria's own player block with Mandragora (red soul 37, byte 38) owned and
  equipped, maximum MP and MP 200 (its cost is 110); a hand-over to Sector 1's west tube room (as soma-exp), a step
  right. Three blocks are put in the room's clipdata in RAM: a Power Bomb block (0x57) 56 px ahead of him at chest
  height and a bomb block (0x55) in the ceiling 72 px above him, both inside Aria's 128 x 128 box about the
  Mandragora (made 16 px ahead and 26 px up), and a Power Bomb block 100 px ahead, outside it; and a missile block
  (0x54) 40 px ahead and 40 px up, inside the box (the lead, 2026-11-18: every red soul breaks missile blocks). UP+B, 90 frames.
  Compared with Aria (SkillMandragoraUse, read; tools/spikes/soma-mode/mandragora.py, measured): MP 200 to 90 (the
  table's 110); it stands 16 px ahead and 26 px up; it is gone by frame 70 (Aria: 70), and a second UP+B meanwhile
  makes nothing (one at a time); the three blocks inside its box are broken within its scream (28 frames), the
  one outside is not.
soma-mandragora-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutation (SOMA_MANDRAGORA_MUTATE=noblocks, SC_MUT_MANDRAGORA_NO_BLOCKS: it breaks nothing) must make the check fail.
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, F_X, F_Y

TUBE_ROOM = 0x0001
MANDRAGORA, MD_BYTE = 37, 38
CMB = 0x03006200                  # combat.c struct Cmb: +9 thrown, +0x28 the six projectiles (0x18 each)
SOMA_MP = 0x03006032
CLIP = (0x0300009C, 0x030000A0)   # gBackgroundsData.pClipDecomp, .clipdataWidth
PB_BLOCK, BOMB_BLOCK, MISSILE_BLOCK = 0x57, 0x55, 0x54


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


def session(img, out, want):
    p = Play(img, out, "tmp-m")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0D] = MD_BYTE
        block[0xC0 + MANDRAGORA // 2] |= 1 << (4 * (MANDRAGORA & 1))
        block[0x24:0x26] = (200).to_bytes(2, "little")
        want(p.put_record(bytes(block), 100, 200) is not None, "the probe could not write his record")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in the tube room (%r)", aid)
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(20)
        x, y = t.read(F_X, 16) // 4, t.read(F_Y, 16) // 4
        cells = [((x + 56) // 16, (y - 8) // 16), ((x + 16) // 16, (y - 72) // 16), ((x + 100) // 16, (y - 8) // 16),
                 ((x + 40) // 16, (y - 40) // 16)]
        kinds = [PB_BLOCK, BOMB_BLOCK, PB_BLOCK, MISSILE_BLOCK]
        r["him"], r["cells"] = (x, y), cells
        r["cells_before"] = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        for (cx, cy), k in zip(cells, kinds):
            t.write(clip_addr(t, cx, cy), 16, k)
        r["cells_poked"] = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        mp0, n0 = t.read(SOMA_MP, 16), t.read(CMB + 9, 8)
        t.keys("UP+B")
        on, broke, mp1, pos = [], None, None, None
        for f in range(90):
            if f == 4:
                t.keys("none")
            if f == 40:
                t.keys("UP+B")              # a second one while it stands: none (one at a time)
            if f == 44:
                t.keys("none")
            t.run(1)
            s = bytes(t.mem(CMB + 0x28, 0x18))
            on.append(s[0])
            if s[0] == 4 and pos is None:
                pos = (int.from_bytes(s[4:8], "little", signed=True) / 1024 - x,
                       int.from_bytes(s[8:12], "little", signed=True) / 1024 - y)
            if f == 2:
                mp1 = t.read(SOMA_MP, 16)
            if broke is None and t.read(clip_addr(t, *cells[0]), 16) == 0:
                broke = f
        r["cells_after"] = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        r["mp"], r["thrown"], r["pos"], r["broke_at"] = [mp0, mp1], t.read(CMB + 9, 8) - n0, pos, broke
        r["gone_at"] = next((i for i in range(len(on)) if i > 0 and on[i] == 0 and on[i - 1] == 4), None)
        want(r["cells_poked"] == kinds, "the blocks did not take: %r", r["cells_poked"])
        want(mp0 - mp1 == 110 and r["thrown"] == 1, "UP+B did not make one Mandragora for 110 MP: %r", r)
        want(pos is not None and abs(pos[0] - 16) <= 1 and abs(pos[1] + 26) <= 1, "not 16 px ahead and 26 px up: %r",
             pos)
        want(r["gone_at"] is not None and 68 <= r["gone_at"] <= 71, "it did not go at frame 70: %r", r["gone_at"])
        want(r["cells_after"][:2] == [0, 0] and r["cells_after"][2] == PB_BLOCK and r["cells_after"][3] == 0
             and broke is not None and broke < 28,
             "the blocks in its box were not broken in its scream, or the one outside was: %r -> %r (at %r)",
             r["cells_poked"], r["cells_after"], broke)
    finally:
        t.close()
    return r


def soma_mandragora(check="soma-mandragora", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_MANDRAGORA_MUTATE", "")
    name = "soma-mandragora" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={"SC_MUT_MANDRAGORA_NO_BLOCKS": 1} if mut == "noblocks" else None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["M"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-mandragora": soma_mandragora,
          "soma-mandragora-mars-demo": lambda: soma_mandragora("soma-mandragora-mars-demo", "mars-demo")}
