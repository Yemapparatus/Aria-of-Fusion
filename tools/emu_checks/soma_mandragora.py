"""Mandragora's soul on the station (docs/design/m8-soma-mode.md 25): src/soma/combat.c mandragora_step, a gate soul
(the lead: "Power Bomb blocks: Mandragora Soul"; decision 5: it breaks bomb blocks too, as a power bomb does), and its
end in Fusion's Power Bomb explosion (Lane O3, m8-soma-souls.md 15.1; the lead, 2026-11-20).

soma-mandragora      vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session:
  New with SOMA; his record written from Aria's own player block with Mandragora (red soul 37, byte 38) owned and
  equipped, maximum MP and MP 200; a hand-over to Sector 1's west tube room (as soma-exp), a step right. Three blocks
  are put in the room's clipdata in RAM: a Power Bomb block (0x57) 56 px ahead of him at chest height and a bomb block
  (0x55) in the ceiling 72 px above him, both inside Aria's 128 x 128 box about the Mandragora (made 16 px ahead and
  26 px up), and a Power Bomb block 100 px ahead, outside it; and a missile block (0x54) 40 px ahead and 40 px up,
  inside the box (the lead, 2026-11-18: every red soul breaks missile blocks). UP+B.
  Compared with Aria (SkillMandragoraUse, read; tools/spikes/soma-mode/mandragora.py, measured): it stands 16 px ahead
  and 26 px up; its picture is gone by frame 70 (Aria: 70), and a second UP+B meanwhile makes nothing (one at a time);
  the three blocks inside its box are broken within its scream (28 frames), the one outside is not (frame 60).
  The lead's notes of 2026-11-20: MP 200 to 150 (50, not the table's 110). As the picture goes, Fusion's own Power
  Bomb explosion starts at the Mandragora's place (gCurrentPowerBomb's state set, its place the Mandragora's, the haze
  Fusion's Power Bomb expanding (8) then retracting (9), the slot's kind the blast's, 5); the block outside the box is
  broken by the blast (Fusion's own Power Bomb block pass); UP+B during the blast makes nothing (one Mandragora and its
  blast at a time); once Fusion's explosion has ended, the slot is free, no sprite keeps the blast's stun (its flash
  timer's bit 7), and UP+B makes a new one for 50.
soma-mandragora-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_MANDRAGORA_MUTATE), each must make the check fail:
  noblocks  SC_MUT_MANDRAGORA_NO_BLOCKS: it breaks nothing.
  cost      SC_MUT_MD_COST: its record's 110.
  noblast   SC_MUT_MD_NO_BLAST: it ends with no Power Bomb explosion.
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
POWER_BOMB = 0x03000110           # mf gCurrentPowerBomb: +0 animationState, +4 x, +6 y (sub-pixels)
HAZE = 0x03000043                 # mf gCurrentHazeValue (8 Power Bomb expanding, 9 retracting)
SPRITES = 0x03000140              # mf gSpriteData, 0x38 each: +0 status, +0x2C invincibilityStunFlashTimer
MD_ON, MD_BLAST = 4, 5
MUTS = {"noblocks": "SC_MUT_MANDRAGORA_NO_BLOCKS", "cost": "SC_MUT_MD_COST", "noblast": "SC_MUT_MD_NO_BLAST"}


def clip_addr(t, bx, by):
    return t.read(CLIP[0], 32) + 2 * (by * t.read(CLIP[1], 16) + bx)


def stunned(t):
    """Sprite slots that exist with bit 7 of their flash timer set (Fusion's power-bomb stun)."""
    spr = bytes(t.mem(SPRITES, 24 * 0x38))
    return [i for i in range(24) if spr[i * 0x38] & 1 and spr[i * 0x38 + 0x2C] & 0x80]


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
        on, broke, mp1, pos, pb, haze, md_xy, cells60 = [], None, None, None, [], [], None, None
        mp_blast = n_blast = None
        for f in range(300):
            if f == 4:
                t.keys("none")
            if f in (40, 120):
                t.keys("UP+B")              # while it stands, and during its blast: none (one at a time)
            if f in (44, 124):
                t.keys("none")
            t.run(1)
            s = bytes(t.mem(CMB + 0x28, 0x18))
            on.append(s[0])
            pbs = bytes(t.mem(POWER_BOMB, 8))
            pb.append(pbs[0])
            haze.append(t.read(HAZE, 8))
            if s[0] == MD_ON:
                md_xy = (int.from_bytes(s[4:8], "little", signed=True) >> 8,
                         int.from_bytes(s[8:12], "little", signed=True) >> 8)
            if s[0] == MD_ON and pos is None:
                pos = (int.from_bytes(s[4:8], "little", signed=True) / 1024 - x,
                       int.from_bytes(s[8:12], "little", signed=True) / 1024 - y)
            if pbs[0] and "pb_at" not in r:
                r["pb_at"], r["pb_xy"] = f, (int.from_bytes(pbs[4:6], "little"), int.from_bytes(pbs[6:8], "little"))
                r["md_xy"] = md_xy
                t.shot(os.path.join(out, "blast-begin.png"))
            if f == 90:
                t.shot(os.path.join(out, "blast-90.png"))
            if f == 2:
                mp1 = t.read(SOMA_MP, 16)
            if f == 60:
                cells60 = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
            if f == 130:
                mp_blast, n_blast = t.read(SOMA_MP, 16), t.read(CMB + 9, 8)
            if broke is None and t.read(clip_addr(t, *cells[0]), 16) == 0:
                broke = f
            if f > 80 and not pbs[0] and not s[0]:
                break
        r["cells_after"] = [t.read(clip_addr(t, cx, cy), 16) for cx, cy in cells]
        r["mp"], r["thrown"], r["pos"], r["broke_at"] = [mp0, mp1], t.read(CMB + 9, 8) - n0, pos, broke
        r["cells60"] = cells60
        r["gone_at"] = next((i for i in range(len(on)) if i > 0 and on[i] != MD_ON and on[i - 1] == MD_ON), None)
        r["kind_after"] = on[r["gone_at"]] if r["gone_at"] is not None else None
        r["blast_end"] = next((i for i in range(len(on)) if i > 80 and on[i] == 0), None)
        r["pb_end"] = next((i for i in range(len(pb)) if i > 80 and pb[i] == 0 and pb[i - 1]), None)
        r["haze_seen"] = sorted(set(haze))
        r["stunned_after"] = stunned(t)
        r["during_blast"] = (mp_blast, n_blast, n0 + 1)
        want(r["cells_poked"] == kinds, "the blocks did not take: %r", r["cells_poked"])
        want(mp0 - mp1 == 50 and r["thrown"] == 1, "UP+B did not make one Mandragora for 50 MP: %r", r)
        want(pos is not None and abs(pos[0] - 16) <= 1 and abs(pos[1] + 26) <= 1, "not 16 px ahead and 26 px up: %r",
             pos)
        want(r["gone_at"] is not None and 68 <= r["gone_at"] <= 71, "its picture did not go at frame 70: %r",
             r["gone_at"])
        want(cells60 is not None and cells60[:2] == [0, 0] and cells60[2] == PB_BLOCK and cells60[3] == 0
             and broke is not None and broke < 28,
             "the blocks in its box were not broken in its scream, or the one outside was by frame 60: %r -> %r (at %r)",
             r["cells_poked"], cells60, broke)
        want(r.get("pb_at") is not None and r["gone_at"] is not None and r["pb_at"] == r["gone_at"]
             and r["kind_after"] == MD_BLAST,
             "Fusion's Power Bomb explosion did not start as its picture went: %r", (r.get("pb_at"), r["gone_at"],
                                                                                 r["kind_after"]))
        want(r.get("pb_xy") is not None and r["md_xy"] is not None and r["pb_xy"] == tuple(v & 0xFFFF for v in r["md_xy"]),
             "the explosion is not at the Mandragora's place: %r", (r.get("pb_xy"), r.get("md_xy")))
        want(8 in r["haze_seen"] and 9 in r["haze_seen"], "Fusion's Power Bomb haze was not seen: %r", r["haze_seen"])
        want(r["cells_after"][2] == 0, "the blast did not break the Power Bomb block outside the scream's box: %r",
             r["cells_after"])
        want(mp_blast is not None and mp_blast >= mp1 and n_blast == n0 + 1, "UP+B during the blast made another: %r",
             r["during_blast"])
        # (Fusion's explosion ends in RoomUpdate, after his update: the slot sees it on the next frame)
        want(r["pb_end"] is not None and r["blast_end"] is not None and r["blast_end"] == r["pb_end"] + 1,
             "the blast's slot did not end with Fusion's explosion: %r", (r["pb_end"], r["blast_end"]))
        want(not r["stunned_after"], "sprites keep the blast's stun after it: %r", r["stunned_after"])
        if r["blast_end"] is not None:
            mp2 = t.read(SOMA_MP, 16)
            t.keys("UP+B")
            t.run(4)
            t.keys("none")
            t.run(2)
            r["after"] = (mp2, t.read(SOMA_MP, 16), t.read(CMB + 0x28, 8))
            want(r["after"][0] - r["after"][1] == 50 and r["after"][2] == MD_ON,
                 "UP+B after the blast did not make a new one for 50: %r", r["after"])
            t.run(80)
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
                             test_hooks="hero-probe", defines={MUTS[mut]: 1} if mut in MUTS else None,
                             **C.base_opts(base))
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
