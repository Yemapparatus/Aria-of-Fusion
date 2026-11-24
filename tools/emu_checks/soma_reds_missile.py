"""Lane PB, the playtest batch after R2 (docs/design/m15-playtest-station.md 2; the lead, 2026-11-22: "Make sure missile
blocks are weak to all red souls, I was unable to break a missile block with Giant Skeleton").

soma-reds-missile-a, soma-reds-missile-b   vanilla base; the soma-reds session (the probe's hand-over to Sector 1's save
  room, the walk to room 21, facing left, held in place). Each red soul (Aria's equipped byte; -a 1-28, -b 29-55) is
  thrown with UP+B against missile blocks (clip 0x54) laid in the room's clipdata in RAM and put back after:
  ring   one free cell around his body, then a ring of blocks (two columns before his front edge to two behind his
         back, from four rows over his feet's row to the floor row under it): whatever way a soul goes it meets one.
  wall   (the souls whose hit stays by him: the Ukoback's flame, made 8 px before him where it stays, and Needles'
         ball, 20 px before him, whose needles have no box; and the Giant Skeleton, the lead's case) a two-block wall
         in the column right before his front edge, at his two rows.
  Between throws he is walked back to where the walk ended (the Werejaguar's and Weretiger's dashes carry him toward
  the pit on his left) and faces left again; each layout is laid about where he stands.
  ahead, above, below  (the souls the logic counts as missiles, tools/soma_logic.py MISSILE_SOULS; the lead,
         2026-11-22: "Yes, logically, but all souls should break em") one side at a time: the two-block wall above;
         the row right over his head, over him and a cell each side; the floor row beside him, two cells before him
         and one behind (not under his own columns, so he stays standing).
  A side and the wall are thrown at up to three times, until a throw breaks a block (the Slime's way, among others,
  is Aria's chance: measured breaking the row over his head on one throw of two).
  A block counts as broken when its clip value leaves both the missile block's and the revealed one's (0x8006, a
  power bomb's reveal, mf block.c).
  Judged: every red soul with a hit but the two power bombs breaks at least one block of the ring (or, those three,
  of the wall) within 240 frames of the throw; Mandragora and Bomber Armor (the lead, 2026-11-23: "as \"power bombs\"
  shouldn't break missile blocks, only reveal them") break none and reveal at least one; the Giant Skeleton breaks the wall (before the repair its skull's middle arced over it while
  its 32 x 32 box covered it); the four red souls with no hit (Killer Doll, Nemesis, Kyoma Demon, Chronomage: Aria's
  own, tools/soma_logic.py NO_HIT_SOULS) break none, as the logic counts them; every soul the logic counts as a
  missile breaks a block on each of the three sides.
Mutations (SOMA_REDS_MISSILE_MUTATE): point (REDS_MUT_BOX_POINT: a red soul's box breaks blocks only where it did
before, at its middle or when its routine asked) fails both (-a's Evil Butcher, Werewolf, Une, Fleaman, Harpy, ...;
-b's Giant Skeleton and Ripper, ...); logic (the Winged Skeleton judged as a missile to the logic) fails -a; pbmissile
(REDS_MUT_PB_MISSILE: Bomber Armor's bomb a missile to the walls it meets and the cells it passes, as before) fails -b.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import frontend_common as F
from .samus_mode import walk_to
from .soma_life import Play, TO_ROOM21, SAVE_ROOM, ROOM21, F_X
from .soma_souls_red import record, hold_him, clear_slots, him, pin_phase, SOMA_S, SOMA_MP, CMB, ENEMY, MISSILE_BLOCK
from .soma_souls_red import CLIP

MUTS = {"point": "REDS_MUT_BOX_POINT", "pbmissile": "REDS_MUT_PB_MISSILE"}
HALF_W = 6                       # his half width, px (soma.c HALF_W, 24 sub-pixels)
FRAMES = 240
GIANT_SKELETON, UKOBACK, NEEDLES = 41, 28, 26    # Aria's equipped bytes (index + 1)
WALL_SOULS = (NEEDLES, UKOBACK, GIANT_SKELETON)
NO_HIT = (51, 52, 54, 55)                        # Killer Doll, Nemesis, Kyoma Demon, Chronomage (soma_logic NO_HIT_SOULS)
HALVES = {"a": (1, 28), "b": (29, 55)}
SIDES = ("ahead", "above", "below")
REVEALED = 0x8006      # a missile block revealed by a power bomb (mf block.c: its tilemap value, CLIPDATA_TILEMAP_FLAG)
PB_SOULS = (38, 47)    # Mandragora and Bomber Armor (the lead, 2026-11-23: power bombs reveal missile blocks only)
TRIES = 3              # a side's (and the wall's) throws until one breaks a block: some souls' ways are Aria's chance


def _logic_bytes():
    """The red souls tools/soma_logic.py counts as missiles (the lead, 2026-11-22: only those that reach a block from
    every side), as Aria's equipped bytes."""
    import soma_logic
    return tuple(i + 1 for k, i in soma_logic.GATE_SOULS["missile"])


LOGIC = _logic_bytes()
LOGIC_MUT = 1          # mutation `logic`: the Winged Skeleton (byte 1, its hit goes ahead only) judged as a missile


def layout(geom, hx, hy):
    """Cells (bx, by), facing left: his front edge at hx - HALF_W, his feet's row (hy - 1) // 16."""
    fr = (hy - 1) // 16
    cf, cb = (hx - HALF_W) // 16, (hx + HALF_W - 1) // 16
    if geom in ("wall", "ahead"):                    # a two-block wall right before him, at his two rows
        return [(cf - 1, fr - 1), (cf - 1, fr)]
    if geom == "above":                              # the row right over his head, over him and a cell each side
        return [(bx, fr - 2) for bx in range(cf - 1, cb + 2)]
    if geom == "below":                              # the floor row beside him, before and behind (not under his
        return [(cf - 2, fr + 1), (cf - 1, fr + 1), (cb + 1, fr + 1)]   # own columns: he stays standing)
    l, r, top, bot = cf - 2, cb + 2, fr - 4, fr + 1
    return [(bx, by) for bx in range(l, r + 1) for by in range(top, bot + 1) if bx in (l, r) or by in (top, bot)]


class Clip:
    def __init__(self, t):
        self.t, self.base, self.w = t, t.read(CLIP[0], 32), t.read(CLIP[1], 16)

    def addr(self, bx, by):
        return self.base + 2 * (by * self.w + bx)

    def read(self, cells):
        """{cell: clip value}, a row's span read at once."""
        out, rows = {}, {}
        for bx, by in cells:
            rows.setdefault(by, []).append(bx)
        for by, xs in rows.items():
            lo, hi = min(xs), max(xs)
            b = bytes(self.t.mem(self.addr(lo, by), 2 * (hi - lo + 1)))
            for bx in xs:
                out[(bx, by)] = int.from_bytes(b[2 * (bx - lo):2 * (bx - lo) + 2], "little")
        return out

    def write(self, vals):
        for xy, v in vals.items():
            self.t.write(self.addr(*xy), 16, v)


def throw(t, clip, soul, geom):
    clear_slots(t)
    hx, hy = him(t)                                 # (a soul may have moved him: the layout is his own each throw)
    cells = layout(geom, hx, hy)
    before = clip.read(cells)
    clip.write({xy: MISSILE_BLOCK for xy in cells})
    t.write(CMB + 5, 8, soul)
    t.write(ENEMY + 0x14, 16, 999)
    for _ in range(4):
        hold_him(t)
        t.write(SOMA_MP, 16, 500)
        t.run(1)
    thrown0 = t.read(CMB + 9, 8)
    t.keys("UP+B")
    broke, shown, first = [], [], None
    for f in range(FRAMES):
        if f == 2:
            t.keys("none")
        hold_him(t)
        t.write(SOMA_MP, 16, 500)
        t.run(1)
        if f % 4 == 3:
            now = clip.read(cells)
            broke = [list(xy) + [now[xy]] for xy in cells if now[xy] not in (MISSILE_BLOCK, REVEALED)]
            shown = [list(xy) for xy in cells if now[xy] == REVEALED]
            if broke:
                first = f
                break
    r = {"geom": geom, "him": [hx, hy], "broken": broke, "revealed": shown, "first": first,
         "thrown": (t.read(CMB + 9, 8) - thrown0) & 0xFF}
    t.keys("none")
    clear_slots(t)
    clip.write(before)
    for _ in range(40):
        hold_him(t)
        t.run(1)
    return r


def geoms_default(soul):
    logic = soul in LOGIC or os.environ.get("SOMA_REDS_MISSILE_MUTATE") == "logic" and soul == LOGIC_MUT
    return ["ring"] + (["wall"] if soul in WALL_SOULS else []) + (list(SIDES) if logic else [])


def session(img, out, souls, want, geoms_of=geoms_default):
    p = Play(img, out, "tmp")
    t = p.t
    res = {}
    try:
        p.new()
        p.wait_aria()
        want(record(p, 5, 80) is not None, "the probe could not write his record")
        p.exit_to(SAVE_ROOM)
        want(p.fusion_lit(), "no lit Fusion frame")
        p.keys(TO_ROOM21)
        want(t.read(F.F_ROOM, 8) == ROOM21 and t.read(SOMA_S, 8) == 1, "not Soma in room 21")
        pin_phase(t)
        for _ in range(30):
            hold_him(t)
            t.run(1)
        clip = Clip(t)
        x0 = t.read(F_X, 16)
        for soul in souls:
            res[soul] = {}
            for geom in geoms_of(soul):
                for n in range(TRIES if geom in SIDES or geom == "wall" else 1):
                    if abs(t.read(F_X, 16) - x0) > 8:
                        walk_to(t, x0 + 24)          # (the LEFT tap after it slides him 24 sub-pixels back)
                        t.keys("LEFT")
                        t.run(1)
                        t.keys("none")
                        for _ in range(20):
                            hold_him(t)
                            t.run(1)
                    if t.read(F.F_ROOM, 8) != ROOM21:
                        want(False, "before soul %d (%s) he is no longer in room 21 (room %d)", soul, geom,
                             t.read(F.F_ROOM, 8))
                        return res
                    res[soul][geom] = r = throw(t, clip, soul, geom)
                    r["tries"] = n + 1
                    if r["broken"]:
                        break
    finally:
        t.close()
    return res


def soma_reds_missile(half, check):
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_REDS_MISSILE_MUTATE", "")
    name = "soma-reds-missile" + ("-mut-" + mut if mut in MUTS else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUTS[mut]: 1} if mut in MUTS else None)
    lo, hi = HALVES[half]
    res, problems = {"mutation": mut or None, "souls": [lo, hi]}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    got = session(img, out, range(lo, hi + 1), want)
    for soul, r in sorted(got.items()):
        res[str(soul)] = r
        hit = r["ring"]["broken"] or (r.get("wall") or {}).get("broken")
        if soul in NO_HIT:
            want(not hit, "soul %d (no hit) broke a missile block: %r", soul, r)
        elif soul in PB_SOULS:
            want(not hit and r["ring"]["revealed"], "soul %d, a power bomb (the lead, 2026-11-23), did not reveal a "
                 "missile block without breaking one: %r", soul, r["ring"])
        else:
            want(r["ring"]["thrown"] == 1, "soul %d was not thrown: %r", soul, r["ring"])
            want(hit, "soul %d broke no missile block (ring, and wall if tried): %r", soul, r)
        if soul == GIANT_SKELETON:
            want(r["wall"]["broken"], "the Giant Skeleton did not break the two-block wall right before him (the "
                 "lead's case): %r", r["wall"])
        if soul in LOGIC or os.environ.get("SOMA_REDS_MISSILE_MUTATE") == "logic" and soul == LOGIC_MUT:
            miss = [g for g in SIDES if not (r.get(g) or {}).get("broken")]
            want(not miss, "soul %d, a missile to the logic (soma_logic MISSILE_SOULS), broke no block %s: %r", soul,
                 "/".join(miss), {g: r.get(g) for g in SIDES})
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-reds-missile-a": lambda: soma_reds_missile("a", "soma-reds-missile-a"),
          "soma-reds-missile-b": lambda: soma_reds_missile("b", "soma-reds-missile-b")}
