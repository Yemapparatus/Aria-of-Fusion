"""Experience from station kills (docs/design/m8-soma-mode.md 20): hero.c soma_hero_kill and the store's keeping.

soma-exp             vanilla base. Image: front end with the hero question, the hero units and the test unit hero-probe
                     (as soma-life). One tracer session, blank chip, under a minute:
  New with SOMA; his record written from Aria's own player block with his experience set one short of level 2
  (f(2) - 1 = 83 by Aria's rule), HP 100, MP 10; hand-over to Sector 1's west tube room, room 49 (the tube
  room of soma-life), a step right, away from the crossing. A Hornoad is put in front of him (Fusion's own AI sets it up), its health set to 1, and he swings
  until it dies (his own swing, Fusion's ProjectileDealDamage). Then, read and compared:
    - the kill's experience: the Hornoad's spawn health in the image's own Fusion stat table times the area's factor
      of numbers.h, / 16, at least 1 (the rule; the factor is provisional);
    - his record (hero.c's buffer): experience 83 + that; level, maximum HP and MP and the four stats as Aria's own
      level rule (cvaos sub_08033CAC, read) gives them with Aria's tables read from the image's Aria half; his
      unit's maxima (SH) the same as the record's;
    - the real exit (LEFT through the room's crossing): the record on the save chip holds the same growth (the store
      re-reads the record first and must keep it); the chip's write trace is clean.
soma-exp-mars-demo   The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_EXP_MUTATE, each a build define), each must make the check fail:
  noexp     kills give nothing (SOMA_MUT_NO_EXP).
  notkept   the exit's store forgets the growth (SOMA_MUT_EXP_NOT_KEPT): the chip's record is the old one.
"""
import json
import os
import re

from . import _common as C
from . import frontend_common as F
from . import soma_visitor as V
from .soma_life import Play, SPRITES, SPR, SOMA_HP, F_X, F_Y

import layout  # noqa: E402
import savelayout  # noqa: E402
import sram_trace as T  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MUT_DEFINES = {"noexp": "SOMA_MUT_NO_EXP", "notkept": "SOMA_MUT_EXP_NOT_KEPT"}
TUBE_ROOM = 0x0001                # arrival id 1 (crossings/fusion.json, ids from 1): s1-west-tube, Sector 1 room 49
HORNOAD = 0x12                    # mf PSPRITE_HORNOAD (samus_freeze.py)
REC = 0x0203E800                  # hero.c's record buffer; Aria's player block from +0x10
SH = 0x03006120                   # hero.c SomaHero: +2 recValid, +8 maxHp, +0xA maxMp
EXP = 0x03006178                  # hero.c SomaExp: +0 grown, +1 levels, +2 last, +4 kills, +6 last id, +7 area
F_AREA = 0x0300002C               # Fusion's gCurrentArea
STATS = 0x082E4D4C                # Fusion's sPrimarySpriteStats (vanilla address, the same in the image)
LV_TABLES = {"str": 0x080E1DCC, "con": 0x080E1DE0, "int": 0x080E1DF4, "mp": 0x080E1E08}   # vanilla Aria
START_EXP = 83                    # f(2) - 1


def need(x):
    return x * (x + 1) * (3 * x + 8)


def growth(b, off):
    """Level, maximum HP and MP, the four stats and the experience from a player block at offset off of b."""
    u16 = lambda o: int.from_bytes(b[off + o:off + o + 2], "little")
    return {"level": b[off + 0x1D], "max_hp": u16(0x22), "max_mp": u16(0x24),
            "stats": [u16(0x26 + 2 * i) for i in range(4)], "exp": int.from_bytes(b[off + 0x30:off + 0x34], "little")}


def aria_rule(g, tables):
    """Aria's sub_08033CAC (cvaos code_08033CAC.c) in Python, on a growth dict."""
    g = json.loads(json.dumps(g))
    while g["level"] < 99 and need(g["level"] + 1) <= g["exp"]:
        k = g["level"] // 5
        g["max_hp"] += 12
        g["max_mp"] += tables["mp"][k]
        g["stats"][0] += tables["str"][k]
        g["stats"][1] += tables["con"][k]
        g["stats"][2] += tables["int"][k] if g["level"] & 3 else 1
        g["stats"][3] += 1
        g["level"] += 1
    return g


def per16():
    s = open(os.path.join(ROOT, "src", "soma", "numbers.h")).read()
    return [int(x) for x in re.search(r"#define SOMA_EXP_PER16 \{([^}]*)\}", s).group(1).split(",")]


def session(img, info, out, res, want, S):
    p = Play(img, out, "tmp-x")
    t = p.t
    rom = open(img, "rb").read()
    delta = layout.load().aria_delta
    tables = {k: list(rom[a + delta - 0x08000000:a + delta - 0x08000000 + 20]) for k, a in LV_TABLES.items()}
    r = {}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x30:0x34] = START_EXP.to_bytes(4, "little")
        g0 = growth(block, 0)
        r["record_before"] = g0
        want(g0["level"] == 1, "a new game's Soma is not level 1: %r", g0)
        want(p.put_record(bytes(block), 100, 10) is not None, "the probe could not write his record")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in the tube room (%r)", aid)
        t.keys("RIGHT")                     # a step away from the crossing, facing right (he moves himself)
        t.run(8)
        t.keys("none")
        t.run(10)
        want(t.read(SH + 2, 8) == 1, "his record was not valid at the arrival")
        x, y = t.read(F_X, 16), t.read(F_Y, 16)
        slot = C_spawn(t, HORNOAD, y - 24 * 4, x + 8 * 4)   # at his chest: the slash is 18-39 px up
        want(slot is not None, "no free sprite slot for the Hornoad")
        if slot is None:
            return r
        a = SPRITES + slot * SPR
        t.run(4)                            # Fusion's own init (pose 0) sets its health from the stat table
        r["hornoad_health_at_init"] = t.read(a + 0x14, 16)
        t.write(a + 0x14, 16, 1)
        swings = 0
        for k in range(8):
            t.keys("B")
            for i in range(30):
                if i == 4:
                    t.keys("none")
                if t.read(a + 0x14, 16) != 0:
                    t.write(a + 4, 16, x + 8 * 4)
                    t.write(a + 2, 16, y - 24 * 4)
                    t.write(SOMA_HP, 16, 100)   # its touch must not matter
                t.run(1)
            swings += 1
            if t.read(a + 0x14, 16) == 0:
                break
        t.keys("none")
        t.run(4)
        t.shot(os.path.join(out, "X-after-kill.png"))
        e = bytes(t.mem(EXP, 8))
        r["swings"], r["killed"] = swings, t.read(a + 0x14, 16) == 0
        r["exp_state"] = {"grown": e[0], "levels": e[1], "last": e[2] | e[3] << 8, "kills": e[4] | e[5] << 8,
                          "last_id": e[6], "area": e[7]}
        area = t.read(F_AREA, 8)
        health = int.from_bytes(rom[STATS - 0x08000000 + 14 * HORNOAD:STATS - 0x08000000 + 14 * HORNOAD + 2], "little")
        award = max(1, health * per16()[min(area, 6)] // 16)
        r["expected_award"] = {"area": area, "table_health": health, "factor_per16": per16()[min(area, 6)],
                               "award": award}
        want(r["killed"], "his swings did not kill the Hornoad: %r", r)
        want(r["exp_state"]["kills"] == 1 and r["exp_state"]["last"] == award and r["exp_state"]["last_id"] == HORNOAD,
             "the kill gave %r, the rule %r", r["exp_state"], r["expected_award"])
        g0x = dict(g0, exp=START_EXP + award)
        want_g = aria_rule(g0x, tables)
        g1 = growth(bytes(t.mem(REC, 0x50)), 0x10)
        r["record_after_kill"], r["aria_rule"] = g1, want_g
        want(g1 == want_g, "his record after the kill %r; Aria's rule gives %r", g1, want_g)
        want(want_g["level"] == 2, "the rule's own figures: not level 2 after the kill: %r", want_g)
        sh = (t.read(SH + 8, 16), t.read(SH + 10, 16))
        r["unit_maxima"] = sh
        want(sh == (want_g["max_hp"], want_g["max_mp"]), "his unit's maxima %r, the record's %r", sh,
             (want_g["max_hp"], want_g["max_mp"]))
        # the real exit: LEFT through the room's crossing (soma-life R's tube)
        t.keys("LEFT")
        aid2 = F.catch_entry(t, 400)
        t.keys("none")
        want(aid2 is not None and aid2 & 0x8000, "LEFT made no crossing (%r)", aid2)
        chip = bytes(t.sram())
        row = S.shared_row(0, True)
        blk = S.unpack_shared(chip[row:row + S.sb_used])
        mrec = blk and bytes(blk["records"]["soma"])
        g2 = mrec and growth(mrec, 0x10)
        r["chip_record"] = g2
        want(blk and blk["valid"]["soma"] and g2 == want_g, "his record on the chip after the exit %r; wanted %r",
             g2, want_g)
        path = os.path.join(out, "trace-x.csv")
        t.save_trace(path)
        own = T.classify(T.read_trace(path), T.writers(info), S, reads=t.reads())
        r["save_chip"] = {k: own.get(k) for k in ("stores", "violations", "ok")}
        want(own.get("ok"), "save-chip ownership: %r", r["save_chip"])
    finally:
        t.close()
    return r


def C_spawn(t, sprite_id, y, x):
    from .samus_freeze import spawn
    return spawn(t, sprite_id, y, x)


def soma_exp(check="soma-exp", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_EXP_MUTATE", "")
    name = "soma-exp" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                test_hooks="hero-probe", defines={MUT_DEFINES[mut]: 1} if mut in MUT_DEFINES else None,
                                **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["X"] = session(img, info, out, res, want, savelayout.load())
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-exp": soma_exp,
          "soma-exp-mars-demo": lambda: soma_exp("soma-exp-mars-demo", "mars-demo")}
