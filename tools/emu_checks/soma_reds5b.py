"""Lane O3, round 5 (docs/design/m8-soma-souls.md 15): the lead's notes of 2026-11-20 for the red souls (src/soma/
combat.c, reds.c, souls.c), on the station, thrown with UP+B, in the session soma-reds5 uses.

soma-reds5b      vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New with
  SOMA; his record written from Aria's own player block with the Ghost owned and equipped and MP 80; a hand-over to
  s1-save-room and the walk to Sector 1 room 21 (as soma-reds5), so he faces left. The room's sprite in slot 1 (the
  ground Zebesian, weak to power bombs) is kept where the part says, his HP and Fusion's invincibility timer held.
  P  Mandragora's end in Fusion's Power Bomb explosion hits every sprite on the screen, as a Power Bomb's blast does
     (15.1). Samus's kit is given power bombs for the part (gEquipment +0xB bit 5, so that Fusion's own blast check
     runs too; put back after). P1: the sprite kept at the screen's far side from the Mandragora, out of its scream's
     128 x 128 box, health 999: no frame of Fusion's lost while it stands (its age is the frame's), so its explosion
     begins on frame 70, as Aria's picture goes; no hit while it screams; one hit of exactly 50 (Fusion's power bomb's)
     once Fusion's explosion has begun, on the first frame its box (gCurrentPowerBomb's place and hitbox of the frame
     before) meets the sprite's, and none from Fusion's own check; after every frame the sprite's flash timer has no
     bit 7 (the stun Fusion's check sees is taken off again, so his attacks meet it). P2: the sprite kept in the
     scream's box (at the Mandragora's middle): one hit of 50 in the scream, and none from the blast, his or Fusion's
     (one hit a sprite a Mandragora).
soma-reds5b-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_REDS5B_MUTATE), each must make the check fail:
  noblast   SC_MUT_MD_NO_BLAST: Mandragora ends with no Power Bomb explosion (P1 fails).
  nostun    SC_MUT_MD_NO_STUN: what it hit is not stunned (P1 and P2 fail: Fusion's own blast check hits it again).
  allcells  SC_MUT_MD_ALL_CELLS: the scream's block pass takes every cell of its box, as before (P1 fails: frames lost).
"""
import json
import os

from . import _common as C
from .soma_life import Play, TO_ROOM21, SAVE_ROOM, ROOM21
from . import frontend_common as F
from .soma_souls_red import record, keep_on, hold_him, clear_slots, him, s16, SOMA_S, SOMA_MP, CMB, SPEAR0, ENEMY, BG1X
from .soma_reds5 import GHOST

MANDRAGORA = 38                   # equipped byte
MD_ON, MD_BLAST = 4, 5
POWER_BOMB = 0x03000110           # mf gCurrentPowerBomb: +0 animationState, +4 x, +6 y, +8..+F the hitbox (s16)
EQUIP_WEAPONS = 0x03001310 + 0x0B  # mf gEquipment.weaponsStatus (Samus's kit while he plays)
MBF_POWER_BOMBS = 0x20
MUTS = {"noblast": "SC_MUT_MD_NO_BLAST", "nostun": "SC_MUT_MD_NO_STUN", "allcells": "SC_MUT_MD_ALL_CELLS"}


def wait_still(t, n=20):
    for _ in range(n):
        hold_him(t)
        t.run(1)


def sprite_box(t):
    """The sprite of slot 1's box, Fusion sub-pixels (l, r, t, b)."""
    y, x = t.read(ENEMY + 2, 16), t.read(ENEMY + 4, 16)
    return (x + s16(t.read(ENEMY + 0x0E, 16)), x + s16(t.read(ENEMY + 0x10, 16)),
            y + s16(t.read(ENEMY + 0x0A, 16)), y + s16(t.read(ENEMY + 0x0C, 16)))


def pb_box(pb):
    x, y = int.from_bytes(pb[4:6], "little"), int.from_bytes(pb[6:8], "little")
    h = [s16(int.from_bytes(pb[o:o + 2], "little")) for o in (8, 10, 12, 14)]
    return x + h[0], x + h[1], y + h[2], y + h[3]


def md_throw(p, at, frames=300):
    """Mandragora thrown with the sprite kept at `at` (whole px relative to his whole pixel); per frame: the slot's
    kind, the sprite's health and flash timer, the explosion's state and box, the sprite's box."""
    t = p.t
    clear_slots(t)
    t.write(CMB + 5, 8, MANDRAGORA)
    t.write(SOMA_MP, 16, 120)
    hx, hy = him(t)

    def keep():
        keep_on(t, (hx + at[0]) * 4, (hy + at[1]) * 4)
        t.write(ENEMY + 0x32, 8, 30)            # (frozen: its own AI does not move it)
    t.write(ENEMY + 0x14, 16, 999)
    for _ in range(4):
        hold_him(t)
        keep()
        t.run(1)
    mp0 = t.read(SOMA_MP, 16)
    rows = []
    t.keys("UP+B")
    for f in range(frames):
        if f == 2:
            t.keys("none")
        hold_him(t)
        keep()
        pbb = bytes(t.mem(POWER_BOMB, 16))
        sb = sprite_box(t)
        h0 = t.read(ENEMY + 0x14, 16)
        t.run(1)
        rows.append({"f": f, "on": t.read(SPEAR0, 8), "age": t.read(SPEAR0 + 2, 8), "hp": t.read(ENEMY + 0x14, 16), "hit": h0 - t.read(ENEMY + 0x14, 16),
                     "isft": t.read(ENEMY + 0x2C, 8), "pb": t.read(POWER_BOMB, 8), "pb_before": pbb[0],
                     "box_before": pb_box(pbb), "sbox": sb, "mp": t.read(SOMA_MP, 16)})
        if f > 80 and not rows[-1]["pb"] and not rows[-1]["on"]:
            break
    return hx, hy, mp0, rows


def meets(a, b):
    return not (a[0] > b[1] or a[1] < b[0] or a[2] > b[3] or a[3] < b[2])


def part_p(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    cam = t.read(BG1X, 16) >> 2
    md_x = hx - 16                                  # he faces left: the Mandragora 16 px before him, 26 px up
    far = max((cam + 8 - hx, cam + 232 - hx), key=lambda dx: abs(hx + dx - md_x))
    r["far"] = far
    want(abs(hx + far - md_x) > 64 + 24, "P1: no place on the screen out of the scream's box (%r)", far)
    w0 = t.read(EQUIP_WEAPONS, 8)
    t.write(EQUIP_WEAPONS, 8, w0 | MBF_POWER_BOMBS)
    _, _, mp0, rows = md_throw(p, (far, -16))
    t.write(EQUIP_WEAPONS, 8, w0)
    r["kit"] = w0
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    r["P1_dealt"] = dealt
    begin = next((q["f"] for q in rows if q["pb"]), None)
    end = next((q["f"] for q in rows if q["f"] > 80 and q["on"] == 0), None)
    r["P1_blast"] = (begin, end)
    lost = [q["f"] for q in rows if q["on"] == MD_ON and q["age"] != q["f"] + 1]
    r["P1_lost"] = lost[:5]
    want(not lost and begin == 70, "P1: frames lost while it stood (its age stood still), its blast not at frame 70: "
         "%r", (lost[:5], begin))
    want(mp0 - rows[1]["mp"] == 50, "P1: Mandragora did not cost 50: %r", (mp0, rows[1]["mp"]))
    exp = next((q["f"] for q in rows if q["pb_before"] and q["on"] == MD_BLAST and meets(q["box_before"], q["sbox"])),
               None)
    r["P1_expected"] = exp
    want(len(dealt) == 1 and dealt[0][1] == 50 and begin is not None and dealt[0][0] > begin
         and exp is not None and dealt[0][0] == exp,
         "P1: the sprite out of its scream's box was not hit once for 50 as the blast reached it: %r",
         (dealt, begin, exp))
    stun = [q["f"] for q in rows if q["isft"] & 0x80]
    r["P1_stun"] = stun[:5]
    want(end is not None and not stun, "P1: the stun was left on the sprite after a frame: %r", (stun[:5], end))
    wait_still(t)
    t.write(EQUIP_WEAPONS, 8, w0 | MBF_POWER_BOMBS)
    _, _, _, rows = md_throw(p, (-16, -26))
    t.write(EQUIP_WEAPONS, 8, w0)
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    r["P2_dealt"] = dealt
    want(len(dealt) == 1 and dealt[0][1] == 50 and dealt[0][0] < 28 and any(q["on"] == MD_BLAST for q in rows),
         "P2: the sprite in its scream's box was not hit once for 50 in the scream (and not by its blast): %r", dealt)
    wait_still(t)
    return r


def session(img_path, out, want):
    img = open(img_path, "rb").read()
    p = Play(img_path, out, "tmp-r5b")
    p.out = out
    t = p.t
    res = {}
    try:
        p.new()
        p.wait_aria()
        want(record(p, GHOST, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA_S, 8) == 1, "not Soma in room 21 (room %d)",
             t.read(F.F_ROOM, 8))
        wait_still(t, 30)
        res["P"] = part_p(p, img, want)
        t.shot(os.path.join(out, "P-end.png"))
    finally:
        t.close()
    return res


def soma_reds5b(check="soma-reds5b", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_REDS5B_MUTATE", "")
    name = "soma-reds5b" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    defs = {MUTS[mut]: 1} if mut in MUTS else {}
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defs or None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res.update(session(img, out, want))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-reds5b": soma_reds5b,
          "soma-reds5b-mars-demo": lambda: soma_reds5b("soma-reds5b-mars-demo", "mars-demo")}
