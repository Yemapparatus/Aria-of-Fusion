"""The lead's wave-gate rule (2026-11-19, 00-lead-directives.md b380b82, docs/design/m8-soma-souls.md 7.4): "Allow
any soul to hit it, from any angle, just no weapons from through the gate." (It replaced the first rule of that day,
under which only red souls that pass walls hit it from behind.) A Fusion gate (mf sprites_AI/gate.c) is opened by its
switch, a secondary sprite (SSPRITE_GATE_SWITCH, 0x0F) at the gate's place whose box lies 29-37 px to one side of it
(its roomSlot: 1 and 3 the left, 2 and 4 the right); the switch is weak to beams and bombs only, so Samus opens it with
her beam from its side and with the Wave Beam through the gate from the other. On the station (combat.c attack_box,
sc_gate_behind; soma.c swing_hit) any soul of his meets a switch from either side, as a beam; his weapons never meet it
while he stands on the gate's far side from it. His logical Wave Beam (twelve souls) is the logic's, not play's
(tools/tests/test_soma_gates.py).

soma-wave       vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA (his record from Aria's own player block, the Axe Armor owned and equipped, MP 80), s1-save-room, the walk to
  Sector 1 room 21 (as soma-faults S: he faces left). The room's sprite in slot 1 is made a gate switch in RAM (its id
  0x0F, secondary, roomSlot 1: a switch left of its gate; Fusion's GateSwitchInit runs on it: health 1), and after it
  its box is put where each step needs it (the gate's place is the sprite's x; the side is his x against it). His
  swing's live box is measured first (weapons.c struct Ws).
  F  The gate 40 px right of him (he is on the switch's side): the switch's box in the far end of his swing's box.
     A swing: its health 1 -> 0.
  B  The switch made again (pose 0: Fusion's init), the gate 40 px left of him (he is behind it): the same box. A swing:
     health stays 1.
  W  As B, the switch's box on the axe's path (26 px up, 40 px out). The Axe Armor thrown: health 1 -> 0 (a soul,
     and one of the lead's twelve).
  S  As B (behind), his red soul poked to the Winged Skeleton (byte 1), the box on the spear's path: thrown, health 1
     -> 0 (a soul not among the twelve, whose spear stops at walls in Aria: any soul opens it, from either side).
soma-wave-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_WAVE_MUTATE), each must make the check fail:
  behind    SOMA_MUT_WAVE_BEHIND: hits from behind count (B fails: the swing opens it through the gate).
  old       SOMA_MUT_WAVE_OLD: the replaced soul test (only red souls that pass walls meet it from behind; S fails).
"""
import json
import os

from . import _common as C
from .soma_life import Play, TO_ROOM21, SAVE_ROOM, ROOM21
from . import frontend_common as F
from .soma_souls_red import record, hold_him, clear_slots, him, s16, SOMA_S, SOMA_MP, CMB, SPEAR0, ENEMY

RW_HITS = 0x030067E1                # combat.c the red souls' wait +0x19: the hits it counts (m3-heroes.md 6)

AXE, WINGED = 5, 1
WS = 0x03006588                  # weapons.c struct Ws: +0 live, +4 s16 l, r, t, b (Fusion sub-pixels)
GATE_SWITCH = 0x0F
MUTS = {"behind": "SOMA_MUT_WAVE_BEHIND", "old": "SOMA_MUT_WAVE_OLD"}


def make_switch(t, gate_x, gate_y, box):
    """Slot 1 made a gate switch left of its gate at (gate_x, gate_y), its box (l, r, t, b, sub-pixels, absolute)."""
    t.write(ENEMY + 0x1D, 8, GATE_SWITCH)
    t.write(ENEMY + 0x34, 8, 0x80)                  # secondary
    t.write(ENEMY + 0x1E, 8, 1)                     # roomSlot: GATE_TYPE_LEFT_THIN
    t.write(ENEMY + 0x23, 8, 1)                     # its primary: itself (the press sets that one's pose)
    t.write(ENEMY + 0x24, 8, 0)                     # pose 0: Fusion's GateSwitchInit
    t.write(ENEMY + 0x2C, 8, 0)
    t.write(ENEMY + 4, 16, gate_x & 0xFFFF)
    t.write(ENEMY + 2, 16, gate_y & 0xFFFF)
    for _ in range(2):
        hold_him(t)
        t.run(1)
    l, r, tp, b = box
    t.write(ENEMY + 4, 16, gate_x & 0xFFFF)
    t.write(ENEMY + 2, 16, gate_y & 0xFFFF)
    t.write(ENEMY + 0x0E, 16, (l - gate_x) & 0xFFFF)
    t.write(ENEMY + 0x10, 16, (r - gate_x) & 0xFFFF)
    t.write(ENEMY + 0x0A, 16, (tp - gate_y) & 0xFFFF)
    t.write(ENEMY + 0x0C, 16, (b - gate_y) & 0xFFFF)
    return t.read(ENEMY + 0x14, 16), t.read(ENEMY + 0x1D, 8), t.read(ENEMY, 16)


def keep(t, gate_x, gate_y):
    t.write(ENEMY + 4, 16, gate_x & 0xFFFF)
    t.write(ENEMY + 2, 16, gate_y & 0xFFFF)


def swing_box(t):
    """A swing's live box (the far end of it is where the switch goes)."""
    t.keys("B")
    box = None
    for f in range(40):
        if f == 2:
            t.keys("none")
        hold_him(t)
        t.run(1)
        if t.read(WS, 8) and box is None:
            box = tuple(s16(t.read(WS + 4 + 2 * i, 16)) for i in range(4))
    t.keys("none")
    for _ in range(30):
        hold_him(t)
        t.run(1)
    return box


def act(t, keys, frames, gx, gy):
    health = []
    t.keys(keys)
    for f in range(frames):
        if f == 2:
            t.keys("none")
        hold_him(t)
        keep(t, gx, gy)
        t.run(1)
        health.append(t.read(ENEMY + 0x14, 16))
    t.keys("none")
    for _ in range(20):
        hold_him(t)
        t.run(1)
    return health


def session(img_path, out, want):
    p = Play(img_path, out, "tmp-w")
    t = p.t
    res = {}
    try:
        p.new()
        p.wait_aria()
        want(record(p, AXE, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA_S, 8) == 1, "not Soma in room 21 (room %d)",
             t.read(F.F_ROOM, 8))
        for _ in range(30):
            hold_him(t)
            t.run(1)
        hx, hy = him(t)
        res["him"] = (hx, hy)
        box = swing_box(t)
        res["swing_box"] = box
        want(box is not None and box[1] <= hx * 4, "no live swing box to his left: %r", box)
        if box is None:
            return res
        # the switch's box: an 8 x 8 px square at the far (left) end of the swing's box, at its middle height
        mid = (box[2] + box[3]) // 2
        sbox = (box[0], box[0] + 32, mid - 16, mid + 16)
        gy = hy * 4
        # F: the gate 40 px right of him: he is on the switch's (left) side
        gx = (hx + 40) * 4
        res["F_made"] = make_switch(t, gx, gy, sbox)
        want(res["F_made"][0] == 1, "F: the switch was not made by Fusion's init (health %r)", res["F_made"])
        h = act(t, "B", 40, gx, gy)
        res["F"] = h[:: 4]
        want(h[-1] == 0, "F: his swing from the switch's side did not open it: health %r", h[-1])
        # B: the gate 40 px left of him: he is behind it
        gx = (hx - 40) * 4
        res["B_made"] = make_switch(t, gx, gy, sbox)
        want(res["B_made"][0] == 1, "B: the switch was not made again (health %r)", res["B_made"])
        h = act(t, "B", 40, gx, gy)
        res["B"] = h[:: 4]
        want(h[-1] == 1, "B: his swing from behind the gate met the switch: health %r", h[-1])
        # W: behind again, the switch on the axe's path (26 px up, 30-46 px out to his left)
        abox = ((hx - 46) * 4, (hx - 30) * 4, (hy - 34) * 4, (hy - 18) * 4)
        res["W_made"] = make_switch(t, gx, gy, abox)
        clear_slots(t)
        t.write(CMB + 5, 8, AXE)
        t.write(SOMA_MP, 16, 80)
        h = act(t, "UP+B", 60, gx, gy)
        res["W"] = h[:: 4]
        res["W_thrown"] = t.read(CMB + 9, 8)
        want(h[-1] == 0, "W: the axe (a soul) thrown from behind the gate did not open it: health %r", h[-1])
        # S: behind again (gate left of him), the Winged Skeleton's spear on its path: a soul not among the twelve
        gx = (hx - 40) * 4
        sp_box = ((hx - 40) * 4, (hx - 8) * 4, (hy - 40) * 4, (hy - 8) * 4)
        res["S_made"] = make_switch(t, gx, gy, sp_box)
        clear_slots(t)
        t.write(CMB + 5, 8, WINGED)
        t.write(SOMA_MP, 16, 80)
        mp0 = t.read(SOMA_MP, 16)
        rw0 = t.read(RW_HITS, 8)
        h = act(t, "UP+B", 40, gx, gy)
        res["S"] = h[:: 4]
        res["S_mp"] = (mp0, t.read(SOMA_MP, 16))
        want(t.read(SOMA_MP, 16) < mp0, "S: the spear was not thrown: MP %d -> %d", mp0, t.read(SOMA_MP, 16))
        # the spear meets a sprite through its slot's mask (round 3) or, since lane E's E15 (round 4, merged at the
        # integration, m8-soma-mode.md 65.6), through the red souls' per-slot wait, whose hits combat.c counts
        res["S_met"] = t.read(CMB + 0x10, 32)
        res["S_rw_hits"] = (t.read(RW_HITS, 8) - rw0) & 0xFF
        want(res["S_met"] & 2 or res["S_rw_hits"], "S: the spear never met the switch (its slot's mask %#x, wait hits %d)",
             res["S_met"], res["S_rw_hits"])
        want(h[-1] == 0, "S: the spear (a soul not among the twelve) thrown from behind the gate did not open it: "
             "health %r", h[-1])
        t.shot(os.path.join(out, "S-end.png"))
    finally:
        t.close()
    return res


def soma_wave(check="soma-wave", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_WAVE_MUTATE", "")
    name = "soma-wave" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUTS[mut]: 1} if mut in MUTS else None,
                             **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res.update(session(img, out, want))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-wave": soma_wave,
          "soma-wave-mars-demo": lambda: soma_wave("soma-wave-mars-demo", "mars-demo")}
