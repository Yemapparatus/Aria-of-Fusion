"""Mandragora's soul on the station (docs/design/m8-soma-mode.md 25): src/soma/combat.c mandragora_step, a gate soul
(the lead: "Power Bomb blocks: Mandragora Soul"; decision 5: it breaks bomb blocks too, as a power bomb does), and its
end in Fusion's Power Bomb explosion (Lane O3, m8-soma-souls.md 40.1; the lead, 2026-11-20).

soma-mandragora      vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session:
  New with SOMA; his record written from Aria's own player block with Mandragora (red soul 37, byte 38) owned and
  equipped, maximum MP and MP 200; a hand-over to Sector 1's west tube room (as soma-exp), a step right. Three blocks
  are put in the room's clipdata in RAM: a Power Bomb block (0x57) 56 px ahead of him at chest height and a bomb block
  (0x55) in the ceiling 72 px above him, both inside Aria's 128 x 128 box about the Mandragora (made 16 px ahead and
  26 px up), and a Power Bomb block 100 px ahead, outside it; and a missile block (0x54) 40 px ahead and 40 px up,
  inside the box (the lead, 2026-11-18: every red soul breaks missile blocks). UP+B.
  Compared with Aria (SkillMandragoraUse, read; tools/spikes/soma-mode/mandragora.py, measured): it stands 16 px ahead
  and 26 px up; its picture is gone by frame 70 (Aria: 70), and a second UP+B meanwhile makes nothing (one at a time);
  the three blocks inside its box were broken within its scream (28 frames) until round 6's playtest batch; since then
  (m8-soma-souls.md 42.1) the scream breaks none (frame 60) and Fusion's blast breaks all four, from frame 70.
  The lead's notes of 2026-11-20: MP 200 to 150 (50, not the table's 110). As the picture goes, Fusion's own Power
  Bomb explosion starts at the Mandragora's place (gCurrentPowerBomb's state set, its place the Mandragora's, the haze
  Fusion's Power Bomb expanding (8) then retracting (9), the slot's kind the blast's, 5); the block outside the box is
  broken by the blast (Fusion's own Power Bomb block pass); UP+B during the blast makes nothing (one Mandragora and its
  blast at a time); once Fusion's explosion has ended, the slot is free, no sprite keeps the blast's stun (its flash
  timer's bit 7), and UP+B makes a new one for 50.
  T  (round 6, lane E; the lead, 2026-11-21: "I still wasn't able to deploy Mandragora when crouched with Up + B (down
     was not needed to hold because this ability is specific to when Soma is stuck in 1 tile tall gaps)"; his option 4
     of 2026-11-20; docs/design/m8-soma-engine-r6.md 11) once the blast has ended: crouched (DOWN), a one-tile gap's
     ceiling laid in the room's clipdata over him (the floor's own clip value one block above his feet's row, in its air
     cells of the seven blocks about him), DOWN let go: he stays crouched. UP+B: Mandragora is thrown from the crouch for
     50 MP (the attack state a ground throw, 23 frames, his crouch (2) drawn throughout, he crouched throughout), made
     16 px ahead and 12 px up (lowered by his crouch, 14 px: a Reading). Then, its blast over, two controls, Aria's rule
     (no red soul thrown from a crouch, all 55 measured, 2.4: the crouched swing): with 10 MP (refused) and with the
     spear's soul (another red soul), UP+B is the crouched swing (kind 3), no throw, no MP spent (his MP may grow by its
     regeneration meanwhile). Lane PB, batch 14 (the lead, 2026-11-26: "Bomber Armor needs to be useable while
     crouched"; m15-playtest-station.md 10): then Bomber Armor (red soul 46, byte 47) poked in as his soul, MP 200:
     UP+B in the tunnel throws its bomb from the crouch for 50 MP (its new cost), he crouched throughout, the bomb made
     8 px ahead and 12 px up (Aria's 8 and 26, lowered by his crouch, 14 px: a Reading). The ceiling put back.
soma-mandragora-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

soma-mandragora-s2-mars  Lane PB, batch 15 (m15-playtest-station.md 11; the lead, 2026-11-26: Mandragora failed while
  crouched in "Sector 2 behind the power bomb block in the big main upper room"). MARS base; the soma-life image. New
  with SOMA, Mandragora owned and equipped, MP 400. O (the open, Aria's slide): the tube room, a slide (DOWN+A) and UP+B
  on its 4th frame: nothing thrown, the slide goes on (Aria: nothing cancels it). S: Sector 2 room 0 (the Entrance
  Lobby) loaded through door 3, the tunnel door on its right: he is crouched in the one-block tunnel on row 28 whose
  left end's floor is the Power Bomb block (28, 29). LEFT, then a slide (DOWN+A) to the tunnel's end; 17 frames after
  it began he lies against the end, still sliding (Fusion's x unchanged for 3 frames, his move 2), which is where the
  lead's press did nothing. UP+B there: the slide ends, Mandragora is thrown from the crouch for 50 MP (51 at most
  with his regeneration), he stays crouched, and its Power Bomb explosion breaks the block (its clip value 0).
  Mutation slidegap (SOMA_MUT_SLIDE_GAP_THROW_NONE, as batch 14: UP+B does nothing in the slide): S fails.

Mutations (SOMA_MANDRAGORA_MUTATE), each must make the check fail:
  screamhits SC_MUT_MD_SCREAM_HITS: the scream hurts and breaks blocks, as before round 6's playtest batch (round 3's
            noblocks, SC_MUT_MANDRAGORA_NO_BLOCKS, has nothing left to break since then).
  cost      SC_MUT_MD_COST: its record's 110.
  noblast   SC_MUT_MD_NO_BLAST: it ends with no Power Bomb explosion.
  crouchnone   SOMA_MUT_CROUCH_UPB_NONE: UP+B while he stays crouched does nothing, as before round 6 (T fails).
  crouchswing  SOMA_MUT_CROUCH_MD_SWING: Mandragora is the crouched swing in the gap, as any other soul (T fails).
  crouchthrow  SOMA_MUT_CROUCH_THROW: UP+B while he stays crouched throws any red soul (T's spear fails).
  crouchba     SOMA_MUT_CROUCH_BA_SWING: Bomber Armor is the crouched swing in the gap, as before batch 14 (T's Bomber
               Armor fails).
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
MUTS = {"screamhits": "SC_MUT_MD_SCREAM_HITS", "cost": "SC_MUT_MD_COST", "noblast": "SC_MUT_MD_NO_BLAST",
        "crouchnone": "SOMA_MUT_CROUCH_UPB_NONE", "crouchswing": "SOMA_MUT_CROUCH_MD_SWING",
        "crouchthrow": "SOMA_MUT_CROUCH_THROW", "crouchba": "SOMA_MUT_CROUCH_BA_SWING"}
SOMA_S = 0x03006000               # soma.c struct SomaState: +2 grounded, +0x23 move (1 crouched)
ANIM = 0x03006070                 # soma_gfx.c struct Anim: +0 the animation drawn
SPEAR_BYTE = 1                    # the Winged Skeleton's soul (Aria's equipped byte)
BA_BYTE = 47                      # Bomber Armor's (red soul 46)
K_THROW = 0x18                    # reds.c: the shared thrower's slot kind (Bomber Armor's bomb)
AN_CROUCH = 2


def quiet(t, frames=600):
    """Until no red soul's slot is out and Fusion's Power Bomb explosion is over."""
    for _ in range(frames):
        if not any(bytes(t.mem(CMB + 0x28, 0x18 * 6))[0::0x18]) and not t.read(POWER_BOMB, 8) and not t.read(CMB + 4, 8):
            return True
        t.run(1)
    return False


def tunnel(t, out, want):
    """Round 6 (m8-soma-engine-r6.md 2, 11): part T, Mandragora from a crouch in a one-tile gap."""
    r = {"quiet": quiet(t)}
    want(r["quiet"], "T: his Mandragora and its blast never ended before the tunnel")
    t.keys("DOWN")
    t.run(14)
    x, y = t.read(F_X, 16), t.read(F_Y, 16)
    c, fr = x // 64, (y - 4) // 64              # his block column, the row of his feet (over the floor)
    solid = t.read(clip_addr(t, c, fr + 1), 16)  # the floor's own clip value under him
    cells = [(cx, fr - 1) for cx in range(c - 3, c + 4)]
    old = {xy: t.read(clip_addr(t, *xy), 16) for xy in cells}
    r.update(him=(x // 4, y // 4), floor_clip=solid, ceiling_row=fr - 1, cells_before=list(old.values()))
    want(solid != 0 and not any(old[(cx, fr - 1)] for cx in range(c - 1, c + 2)),
         "T: no floor under him or the tunnel's row over him is not air: %r", r)
    for xy in cells:
        if not old[xy]:                          # (the room's own walls left as they are)
            t.write(clip_addr(t, *xy), 16, solid)
    t.keys("none")
    t.run(10)
    r["crouched_under"] = t.read(SOMA_S + 0x23, 8)
    want(r["crouched_under"] == 1, "T: he stood up under the tunnel's ceiling (move %d)", r["crouched_under"])
    t.shot(os.path.join(out, "T-tunnel-crouched.png"))

    def press(tag, frames=40):
        mp0, n0 = t.read(SOMA_MP, 16), t.read(CMB + 9, 8)
        rows = []
        t.keys("UP+B")
        for f in range(frames):
            if f == 3:
                t.keys("none")
            t.run(1)
            c8 = bytes(t.mem(CMB, 8))
            sp = bytes(t.mem(CMB + 0x28, 0x18))
            rows.append({"kind": c8[0], "anim_c": c8[1], "n": c8[3], "t": c8[4], "move": t.read(SOMA_S + 0x23, 8),
                         "drawn": t.read(ANIM, 8), "on": sp[0],
                         "sx": int.from_bytes(sp[4:8], "little", signed=True) / 1024.0,
                         "sy": int.from_bytes(sp[8:12], "little", signed=True) / 1024.0})
            if f == 12:
                t.shot(os.path.join(out, "T-%s-12.png" % tag))
        t.keys("none")
        return {"mp": (mp0, t.read(SOMA_MP, 16)), "thrown": t.read(CMB + 9, 8) - n0, "rows": rows}

    t.write(SOMA_MP, 16, 200)
    m = r["md"] = press("md", 30)
    rows = m["rows"]
    att = [i for i, w in enumerate(rows) if w["kind"] == 4 and 1 <= w["t"] <= w["n"]]
    md = next((w for w in rows if w["on"] == MD_ON), None)
    m["att_frames"] = (att[0], att[-1], len(att)) if att else None
    m["pos"] = (round(md["sx"] - x / 4, 2), round(md["sy"] - y / 4, 2)) if md else None
    want(m["mp"][0] - m["mp"][1] == 50 and m["thrown"] == 1, "T: UP+B in the tunnel did not throw Mandragora for 50: %r",
         {k: m[k] for k in ("mp", "thrown")})
    want(att and att[0] == 0 and len(att) == 23, "T: the throw is not a ground throw of 23 frames from the press: %r",
         m["att_frames"])
    want(all(w["move"] == 1 for w in rows), "T: he did not stay crouched through the throw: %r", [w["move"] for w in rows])
    want(all(rows[i]["drawn"] == AN_CROUCH for i in att), "T: his crouch (2) is not drawn through the throw: %r",
         [rows[i]["drawn"] for i in att])
    want(m["pos"] is not None and abs(abs(m["pos"][0]) - 16) <= 1 and abs(m["pos"][1] + 12) <= 1,
         "T: Mandragora not made 16 px ahead and 12 px up: %r", m["pos"])
    r["quiet2"] = quiet(t)
    for tag, mp, soul in (("refused", 10, None), ("spear", 200, SPEAR_BYTE)):
        if soul is not None:
            r["soul_before"] = t.read(CMB + 5, 8)
            t.write(CMB + 5, 8, soul)                # combat.c struct Cmb +5: his red soul (as sc_resolve sets it)
        t.write(SOMA_MP, 16, mp)
        k = r[tag] = press(tag, 30)
        kinds = [w["kind"] for w in k["rows"]]
        k["kinds"] = kinds[:4]
        want(k["mp"][1] >= k["mp"][0] and k["thrown"] == 0 and kinds[0] == 3 and all(w["move"] == 1 for w in k["rows"]),
             "T: %s: UP+B in the tunnel is not the crouched swing with nothing thrown: %r", tag,
             {"mp": k["mp"], "thrown": k["thrown"], "kinds": kinds[:4]})
        t.run(30)
    # lane PB, batch 14: Bomber Armor from the crouch (50 MP; its bomb 8 px ahead, 12 up)
    r["quiet3"] = quiet(t)
    t.write(CMB + 5, 8, BA_BYTE)
    t.write(SOMA_MP, 16, 200)
    b = r["ba"] = press("ba", 30)
    th = next((w for w in b["rows"] if w["on"] == K_THROW), None)
    b["pos"] = (round(th["sx"] - x / 4, 2), round(th["sy"] - y / 4, 2)) if th else None
    want(b["mp"][0] - b["mp"][1] == 50 and b["thrown"] == 1,
         "T: UP+B in the tunnel did not throw Bomber Armor for 50: %r", {k: b[k] for k in ("mp", "thrown")})
    want(all(w["move"] == 1 for w in b["rows"]), "T: he did not stay crouched through Bomber Armor's throw: %r",
         [w["move"] for w in b["rows"]])
    want(b["pos"] is not None and abs(abs(b["pos"][0]) - 8) <= 1 and abs(b["pos"][1] + 12) <= 1,
         "T: Bomber Armor's bomb not made 8 px ahead and 12 px up: %r", b["pos"])
    r["quiet4"] = quiet(t)
    if "soul_before" in r:
        t.write(CMB + 5, 8, r["soul_before"])
    for xy, v in old.items():
        t.write(clip_addr(t, *xy), 16, v)
    t.run(20)
    for k in ("md", "refused", "spear", "ba"):
        if k in r:
            r[k]["rows"] = [[w["kind"], w["t"], w["move"], w["drawn"], w["on"]] for w in r[k]["rows"]]
    return r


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
        # round 6's playtest batch (the lead, 2026-11-21: "Have only the single Power Bomb animation do damage, as it
        # does in Fusion"; m8-soma-souls.md 42.1): the scream breaks nothing; Fusion's blast breaks what a power bomb
        # breaks: all four (the missile block too: measured, it shows Fusion's breaking tile, 0x8006)
        want(cells60 is not None and cells60 == r["cells_poked"] and broke is not None and broke >= 70,
             "the scream broke a block (only the Power Bomb explosion may, from frame 70): %r -> %r (at %r)",
             r["cells_poked"], cells60, broke)
        want(all(a != b for a, b in zip(r["cells_after"], r["cells_poked"])),
             "Fusion's blast did not break every block in its reach: %r -> %r", r["cells_poked"], r["cells_after"])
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
        r["T"] = tunnel(t, out, want)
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


S2_ROOM_DOOR = (2, 3)                  # Sector 2 room 0's tunnel door (no hatch), block x 31, row 28
S2_PB_CELL = (28, 29)                  # the Power Bomb block in the tunnel's floor at its left end
TUBE = 0x0001


def s2_session(img, out, want):
    from .soma_boss import warp
    p = Play(img, out, "tmp-s2")
    t = p.t
    r = {}

    def st():
        return {"move": t.read(SOMA_S + 0x23, 8), "x": t.read(F_X, 16), "y": t.read(F_Y, 16), "kind": t.read(CMB, 8),
                "thrown": t.read(CMB + 9, 8), "mp": t.read(SOMA_MP, 16), "on": t.read(CMB + 0x28, 8)}

    def keys(seq):
        rows = []
        for k, n in seq:
            t.keys(k)
            for _ in range(n):
                t.run(1)
                rows.append(dict(st(), k=k))
        t.keys("none")
        return rows

    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0D] = MD_BYTE
        block[0xC0 + MANDRAGORA // 2] |= 1 << (4 * (MANDRAGORA & 1))
        block[0x24:0x26] = (400).to_bytes(2, "little")
        want(p.put_record(bytes(block), 100, 400) is not None, "the probe could not write his record")
        aid = p.exit_to(TUBE)
        want(aid == TUBE and p.fusion_lit(), "no arrival in the tube room (%r)", aid)
        t.write(0x03006022, 8, t.read(0x03006022, 8) | 2)     # SomaState +0x22: his slide (Skeleton Blaze's)
        keys((("RIGHT", 8), ("none", 20)))
        o = keys((("DOWN", 3), ("DOWN+A", 3), ("none", 3), ("UP+B", 4), ("none", 10)))
        r["O"] = {"thrown": o[-1]["thrown"] - o[0]["thrown"], "moves": [w["move"] for w in o[6:12]]}
        want(r["O"]["thrown"] == 0 and all(m == 2 for m in r["O"]["moves"]),
             "O: UP+B in a slide in the open was not ignored (Aria's slide goes on): %r", r["O"])
        keys((("none", 60),))
        r["room"] = warp(t, *S2_ROOM_DOOR)
        want(r["room"] == [2, 0], "the warp did not reach Sector 2 room 0: %r", r["room"])
        t.write(SOMA_MP, 16, 400)
        r["pb_before"] = t.read(clip_addr(t, *S2_PB_CELL), 16)
        want(r["pb_before"] != 0, "the Power Bomb block is not there: %r", r["pb_before"])
        rows = keys((("none", 30), ("LEFT", 2), ("none", 2), ("DOWN", 3), ("DOWN+A", 3), ("none", 17)))
        r["arrived"] = rows[0]
        last = rows[-3:]
        r["before_press"] = last[-1]
        want(rows[0]["move"] == 1, "S: he did not arrive crouched in the tunnel: %r", rows[0])
        want(all(w["move"] == 2 for w in last) and len({w["x"] for w in last}) == 1,
             "S: he is not lying still at the tunnel's end in his slide before the press: %r", last)
        n0, mp0 = last[-1]["thrown"], last[-1]["mp"]
        after = keys((("UP+B", 4), ("none", 30)))
        r["after"] = [[w["move"], w["kind"], w["on"], w["mp"]] for w in after[:8]]
        r["thrown"], r["mp"] = after[-1]["thrown"] - n0, (mp0, min(w["mp"] for w in after))
        want(r["thrown"] == 1 and 49 <= r["mp"][0] - r["mp"][1] <= 50,
             "S: UP+B at the tunnel's end in his slide did not throw Mandragora for 50: %r", {k: r[k] for k in
                                                                                            ("thrown", "mp")})
        want(all(w["move"] == 1 for w in after), "S: he did not stay crouched: %r", [w["move"] for w in after])
        t.shot(os.path.join(out, "S2-thrown.png"))
        r["quiet"] = quiet(t)
        r["pb_after"] = t.read(clip_addr(t, *S2_PB_CELL), 16)
        want(r["pb_after"] == 0, "S: the Power Bomb block under him was not broken: %r", r["pb_after"])
    finally:
        t.close()
    return r


def soma_mandragora_s2(check="soma-mandragora-s2-mars"):
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_MANDRAGORA_S2_MUTATE", "")
    defines = {"slidegap": {"SOMA_MUT_SLIDE_GAP_THROW_NONE": 1}}.get(mut)
    img, _ = C.build_variant("soma-mandragora-s2" + C.base_suffix("mars") + ("-mut-" + mut if defines else ""),
                             units="all", front_end=True, hero_screen=True, hero_units=True, test_hooks="hero-probe",
                             defines=defines, **C.base_opts("mars"))
    res, problems = {"mutation": mut or None, "base": "mars"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["S2"] = s2_session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-mandragora": soma_mandragora, "soma-mandragora-s2-mars": soma_mandragora_s2,
          "soma-mandragora-mars-demo": lambda: soma_mandragora("soma-mandragora-mars-demo", "mars-demo")}
