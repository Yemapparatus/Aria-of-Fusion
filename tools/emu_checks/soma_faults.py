"""Faults of m8-soma-mode.md section 6 and round 1 on the station (docs/design/m8-soma-mode.md 44, 45): UP+B that
throws nothing swings his weapon as in Aria; his thrown soul passes sprites Fusion's projectiles pass (hidden, or
ignoring projectiles: the Charge Core-X's closed eye). src/soma/soma.c (UP+B), src/soma/combat.c (sc_soul_throw,
spear_hits).

soma-faults           vanilla base; the soma-life image (hero units, the test unit hero-probe).
  U  (one tracer session per case) New with SOMA; his record written from Aria's own player block with the red soul
     byte and MP set; a hand-over to the save room (s1-save-room, arrival 0x0003); UP+B. Aria, measured in the castle
     (tools/spikes/soma-mode/upb.py, the room of 0x8001): with no red soul, and with the Winged Skeleton and MP 0 (its
     cost is 12), UP+B is his ordinary swing (state 1, animation 4 standing; 8 in the air) and costs nothing; with
     MP 12 and 13 the spear is thrown. On the station: no soul and MP 0 start the ground swing (combat.c's attack
     state kind 1 on the press frame, the swing's animation 4), MP unchanged; MP 80 throws (kind 4, MP 68); a red soul
     the unit does not have (the Bat, 2) does nothing (it would be thrown in Aria; not this piece's).
  S  New with SOMA, the Winged Skeleton and MP 80; the save room, the left hatch, Sector 1 room 21 (soma-life's walk).
     Its sprite in slot 1 is kept on the spear's centre every frame after UP+B, with its status bit HIDDEN (1 << 13),
     then IGNORE_PROJECTILES (1 << 15) set, then neither: Fusion's projectiles skip a sprite with either bit (mf
     ProjectileCheckHittingSprite's test, (status & (EXISTS | HIDDEN | IGNORE_PROJECTILES)) == EXISTS, read). The
     spear takes nothing from it in the first two throws and something in the third (its health and combat.c's soul
     damage count agree).
soma-faults-mars-demo The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_FAULTS_MUTATE): upb (SOMA_MUT_UPB_NONE: UP+B that throws nothing does nothing, as before) fails U;
skip (SOMA_MUT_SPEAR_ALL: the spear hits every sprite, as before) fails S.
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, F_X, F_Y, TO_ROOM21, SAVE_ROOM, ROOM21
from . import frontend_common as F

SOMA_S = 0x03006000
SOMA_MP = 0x03006032
CMB = 0x03006200                  # combat.c struct Cmb: +0 kind, +1 anim, +4 t, +0xA refused, +0xE soulDealt
SPEAR0 = CMB + 0x28               # struct Spear sp[0]: +0 on, +4 x, +8 y (sub-pixels << 8)
ANIM = 0x03006070
ENEMY = 0x03000140 + 0x38         # Fusion sprite slot 1
HIDDEN, IGNORE = 1 << 13, 1 << 15
MUTS = {"upb": "SOMA_MUT_UPB_NONE", "skip": "SOMA_MUT_SPEAR_ALL"}


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def record(p, soul, mp):
    t = p.t
    block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
    block[0x0D] = soul
    if soul:
        block[0xC0 + soul - 1] = 1
    return p.put_record(bytes(block), 100, mp)


def session_u(img, out, want, soul, mp, label):
    p = Play(img, out, "tmp-u")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        want(record(p, soul, mp) is not None, "U %s: the probe could not write his record", label)
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "U %s: no lit Fusion frame", label)
        t.keys("LEFT")
        t.run(2)
        t.keys("none")
        t.run(40)
        mp0 = t.read(SOMA_MP, 16)
        t.keys("UP+B")
        t.run(1)
        r["press"] = {"kind": t.read(CMB, 8), "anim": t.read(CMB + 1, 8), "t": t.read(CMB + 4, 8)}
        t.run(1)
        t.keys("none")
        anims = []
        for _ in range(30):
            t.run(1)
            anims.append(t.read(ANIM, 8))
        r["anims"] = sorted(set(anims))
        r["mp"] = (mp0, t.read(SOMA_MP, 16))
        r["refused"] = t.read(CMB + 0x0A, 8)
    finally:
        t.close()
    return r


def session_s(img, out, want):
    p = Play(img, out, "tmp-s")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        want(record(p, 1, 80) is not None, "S: the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "S: no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA_S, 8) == 1, "S: not Soma in room 21 (room %d)",
             t.read(F.F_ROOM, 8))
        t.write(ENEMY + 0x14, 16, 999)              # its health: never killed here
        r["enemy_id"] = t.read(ENEMY + 0x1D, 8)
        for label, bits in (("hidden", HIDDEN), ("ignore", IGNORE), ("plain", 0)):
            for k in range(6):                      # the spears of the throw before are put away (combat.c's own
                t.write(SPEAR0 + 0x18 * k, 8, 0)    # struct), so this one is in slot 0 and never one too many
            k = 0
            sp = SPEAR0
            t.write(SOMA_MP, 16, 80)
            t.write(ENEMY + 0x14, 16, 999)
            h0, d0 = t.read(ENEMY + 0x14, 16), t.read(CMB + 0x0E, 16)
            t.keys("UP+B")
            met = 0
            for f in range(40):
                if f == 1:
                    r.setdefault("press", {})[label] = {"kind": t.read(CMB, 8), "knock": t.read(SOMA_S + 3, 8),
                                                         "hp": t.read(SOMA_S + 0x30, 16), "g": t.read(SOMA_S + 2, 8)}
                if f == 2:
                    t.keys("none")
                t.write(SOMA_S + 0x30, 16, 100)     # his HP kept (the sprite's touch is not what is measured)
                if t.read(sp, 8) == 1 and f >= 6:
                    sy, sx = t.read(sp + 8, 32) >> 8, t.read(sp + 4, 32) >> 8
                    top, bot = s16(t.read(ENEMY + 0x0A, 16)), s16(t.read(ENEMY + 0x0C, 16))
                    lf, rt = s16(t.read(ENEMY + 0x0E, 16)), s16(t.read(ENEMY + 0x10, 16))
                    t.write(ENEMY + 2, 16, (sy - (top + bot) // 2) & 0xFFFF)
                    t.write(ENEMY + 4, 16, (sx - (lf + rt) // 2) & 0xFFFF)
                    met += 1
                st = t.read(ENEMY, 16)
                t.write(ENEMY, 16, (st & ~(HIDDEN | IGNORE)) | bits)
                t.run(1)
            t.write(ENEMY, 16, t.read(ENEMY, 16) & ~(HIDDEN | IGNORE))
            t.run(10)
            r[label] = {"slot": k, "status": t.read(ENEMY, 16), "id": t.read(ENEMY + 0x1D, 8), "met_frames": met, "health": (h0, t.read(ENEMY + 0x14, 16)),
                        "dealt": t.read(CMB + 0x0E, 16) - d0}
        t.shot(os.path.join(out, "S-end.png"))
    finally:
        t.close()
    return r


def soma_faults(check="soma-faults", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_FAULTS_MUTATE", "")
    name = "soma-faults" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUTS[mut]: 1} if mut in MUTS else None,
                             **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    u = {}
    for label, soul, mp in (("none", 0, 80), ("nomp", 1, 0), ("throw", 1, 80), ("unbuilt", 2, 80)):
        u[label] = session_u(img, out, want, soul, mp, label)
    res["U"] = u
    for label in ("none", "nomp"):
        q = u[label]
        want(q["press"]["kind"] == 1 and q["press"]["t"] == 1 and 4 in q["anims"] and q["mp"][1] >= q["mp"][0],
             "U %s: UP+B is not his ground swing as in Aria (kind 1 on the press frame, animation 4, no MP): %r",
             label, q)
    q = u["throw"]
    want(q["press"]["kind"] == 4 and q["mp"][0] - q["mp"][1] in (11, 12), "U throw: the spear was not thrown: %r", q)
    q = u["unbuilt"]
    want(q["press"]["kind"] == 0 and q["mp"][1] >= q["mp"][0], "U unbuilt: UP+B did something: %r", q)

    s = res["S"] = session_s(img, out, want)
    for label in ("hidden", "ignore"):
        q = s.get(label, {})
        want(q.get("met_frames", 0) >= 5 and q.get("dealt") == 0 and q["health"][0] == q["health"][1],
             "S %s: the spear took something from a sprite Fusion's projectiles pass: %r", label, q)
    q = s.get("plain", {})
    want(q.get("met_frames", 0) >= 5 and q.get("dealt", 0) > 0 and q["health"][0] - q["health"][1] == q["dealt"],
         "S plain: the spear took nothing from the sprite (the yardstick): %r", q)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-faults": soma_faults,
          "soma-faults-mars-demo": lambda: soma_faults("soma-faults-mars-demo", "mars-demo")}
