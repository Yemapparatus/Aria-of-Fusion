"""Lane O, round 6 (docs/design/m8-soma-souls.md 41.5 and 41.7): the Biphron's hits as Aria's and the blasts' Fusion
explosion, in soma-reds5c's session (Sector 1 room 21, he faces left; the ground Zebesian of sprite slot 1 kept where
a part says, frozen, its health held at 500 or more).

soma-reds6       vanilla base; the soma-life image (hero units, hero-probe).
  B  Biphron (41.5): the floor made whole before him (as soma-reds5d B), the Zebesian kept 70 px before him on the
     floor, where Aria's Minotaur stood when measured (tools/spikes/soma-souls/nemesis_aria.py: 5 hits of 29, 13 frames
     apart). It is hit again every 13 frames while the fires touch it, at least four times (the Zebesian's box is
     smaller than the Minotaur's: the count is recorded, the spacing is Aria's).
  X  Zombie Soldier's grenade and Bomber Armor's bomb (41.7), on a whole floor: on the frame the blast goes off (80, Aria's) Fusion's
     particle table holds a new effect 0x0D (its super missile explosion with no sound or shake) at the middle of the
     blast's box (the slot's x, its y less 10, in sub-pixels), and Fusion's OAM shows its entries in row 3 within the
     two frames after; Aria's 0xD7 is the last song started that frame.
soma-reds6-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_REDS6_MUTATE), each must make the check fail:
  biphonce  REDS_MUT_BIPH_ONCE: one hit a sprite a Biphron, as before (B fails).
  noboom    REDS_MUT_TH_NO_EXPLOSION: no explosion (X fails).
"""
import json
import os

from . import _common as C
from .soma_souls_red import hold_him, him, ENEMY
from .soma_reds5 import throw
from .soma_reds5c import keep_at, floor_value, Cells, wait_still, session as session_c

MUTS = {"biphonce": "REDS_MUT_BIPH_ONCE", "noboom": "REDS_MUT_TH_NO_EXPLOSION"}
BIPHRON, ZOMBIE, BOMBER = 37, 9, 47
K_BIPHRON, K_THROW = 0x30, 0x18
PARTICLES = 0x030007F8            # mf gParticleEffects[16], 12 B: status, anim counter, effect, stage, frames, -, u16 frame,
                                  # u16 y, u16 x
PE_EXPLOSION = 0x0D
BLAST = 80
ARIA_BIPH = {"hits": 5, "gap": 13}


def particles(t):
    b = bytes(t.mem(PARTICLES, 12 * 16))
    return [{"i": i, "status": b[12 * i], "effect": b[12 * i + 2], "y": int.from_bytes(b[12 * i + 8:12 * i + 10], "little"),
             "x": int.from_bytes(b[12 * i + 10:12 * i + 12], "little")} for i in range(16) if b[12 * i]]


def part_b(p, img, want):
    t = p.t
    r = {}
    hx, hy = him(t)
    cells = Cells(t)
    fv = floor_value(t)
    frow = (hy + 8) // 16
    cells.put([(c, frow) for c in range((hx - 200) // 16, hx // 16 + 2)], fv)
    cells.put([(c, frow - j) for c in range((hx - 200) // 16, (hx - 16) // 16) for j in (1, 2)], 0)   # (no wall)
    _, _, mp0, rows = throw(p, BIPHRON, 120, 116, keep_at(t, -70, -14))
    cells.back()
    dealt = [(q["f"], q["hit"]) for q in rows if q["hit"]]
    hits = [f for f, h in dealt]
    gaps = [b - a for a, b in zip(hits, hits[1:])]
    r["B"] = {"dealt": dealt, "gaps": gaps, "aria": ARIA_BIPH}
    want(len(hits) >= 4 and all(g == ARIA_BIPH["gap"] for g in gaps),
         "B: the sprite 70 px before him not hit again every 13 frames (Aria's: 5 hits, 13 apart): %r", r["B"])
    wait_still(t, 60)
    return r


def part_x(p, img, want):
    """The blast's explosion, frame by frame (the throw driven here so the particle table is read each frame)."""
    from .soma_souls_red import clear_slots, CMB, SOMA_MP
    from .soma_reds5 import SND_LAST
    from .soma_reds5 import slots
    t = p.t
    r = {}
    hx, hy = him(t)
    cells = Cells(t)
    fv = floor_value(t)
    frow = (hy + 8) // 16
    cells.put([(c, frow) for c in range((hx - 200) // 16, hx // 16 + 2)], fv)        # (a whole floor before him)
    cells.put([(c, frow - j) for c in range((hx - 200) // 16, (hx - 16) // 16) for j in (1, 2)], 0)
    for soul in (ZOMBIE, BOMBER):
        clear_slots(t)
        t.write(CMB + 5, 8, soul)
        t.write(SOMA_MP, 16, 120)
        keep = keep_at(t, 100, -100)
        for _ in range(4):
            hold_him(t)
            keep()
            t.run(1)
        p0 = {(q["i"], q["effect"], q["x"], q["y"]) for q in particles(t)}
        t.keys("UP+B")
        found, oam3, snd, place = None, [], None, None
        for f in range(BLAST + 8):
            if f == 2:
                t.keys("none")
            hold_him(t)
            keep()
            t.run(1)
            sl = next((s for s in slots(t) if s["on"] == K_THROW), None)
            if sl is not None:
                place = ((sl["x"] >> 10) * 4, ((sl["y"] >> 10) - 10) * 4, f)
            new = [q for q in particles(t) if (q["i"], q["effect"], q["x"], q["y"]) not in p0 and q["effect"] == PE_EXPLOSION]
            if new and found is None:
                found = (f, new[0]["x"], new[0]["y"], place)
                snd = t.read(SND_LAST, 16)
            if found is not None and f <= found[0] + 2:
                oam = bytes(t.mem(0x07000000, 1024))
                oam3.append(sum(1 for i in range(128) if (oam[8 * i + 1] & 3) != 2
                                and (int.from_bytes(oam[8 * i + 4:8 * i + 6], "little") >> 12) == 3
                                and 0xE0 <= (int.from_bytes(oam[8 * i + 4:8 * i + 6], "little") & 0x3FF) < 0x140))
        r[soul] = {"found": found, "snd": snd and hex(snd), "oam3": oam3}
        want(found is not None and found[0] == BLAST and found[3] is not None and (found[1], found[2]) == found[3][:2],
             "X %d: no Fusion explosion (0x0D) at the blast's middle on frame %d: %r", soul, BLAST, r[soul])
        want(snd == 0xD7, "X %d: not Aria's 0xD7 the frame the blast goes off: %r", soul, snd)
        want(any(oam3), "X %d: no OAM entry of the explosion (row 3, its tiles) after it: %r", soul, oam3)
        wait_still(t, 40)
    cells.back()
    wait_still(t, 20)
    return r


PARTS = [("B", part_b), ("X", part_x)]


def soma_reds6(check="soma-reds6", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_REDS6_MUTATE", "")
    name = "soma-reds6" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    defs = {MUTS[mut]: 1} if mut in MUTS else {}
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defs or None, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    parts = os.environ.get("SOMA_REDS6_PARTS", "")
    res.update(session_c(img, out, want, parts.split(",") if parts else None, PARTS))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-reds6": soma_reds6,
          "soma-reds6-mars-demo": lambda: soma_reds6("soma-reds6-mars-demo", "mars-demo")}
