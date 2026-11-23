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
  Judged: every red soul with a hit breaks at least one block of the ring (or, those two, of the wall) within 240
  frames of the throw; the Giant Skeleton breaks the wall (before the repair its skull's middle arced over it while
  its 32 x 32 box covered it); the four red souls with no hit (Killer Doll, Nemesis, Kyoma Demon, Chronomage: Aria's
  own, tools/soma_logic.py NO_HIT_SOULS) break none, as the logic counts them.
Mutation (SOMA_REDS_MISSILE_MUTATE=point, REDS_MUT_BOX_POINT: a red soul's box breaks blocks only where it did before,
at its middle or when its routine asked) fails both (-a: the Giant Skeleton is -b's; -a's Evil Butcher, Werewolf, Une,
Fleaman, Harpy, Ripper...).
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

MUTS = {"point": "REDS_MUT_BOX_POINT"}
HALF_W = 6                       # his half width, px (soma.c HALF_W, 24 sub-pixels)
FRAMES = 240
GIANT_SKELETON, UKOBACK, NEEDLES = 41, 28, 26    # Aria's equipped bytes (index + 1)
WALL_SOULS = (NEEDLES, UKOBACK, GIANT_SKELETON)
NO_HIT = (51, 52, 54, 55)                        # Killer Doll, Nemesis, Kyoma Demon, Chronomage (soma_logic NO_HIT_SOULS)
HALVES = {"a": (1, 28), "b": (29, 55)}


def layout(geom, hx, hy):
    """Cells (bx, by), facing left: his front edge at hx - HALF_W, his feet's row (hy - 1) // 16."""
    fr = (hy - 1) // 16
    cf, cb = (hx - HALF_W) // 16, (hx + HALF_W - 1) // 16
    if geom == "wall":
        return [(cf - 1, fr - 1), (cf - 1, fr)]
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
    broke, first = [], None
    for f in range(FRAMES):
        if f == 2:
            t.keys("none")
        hold_him(t)
        t.write(SOMA_MP, 16, 500)
        t.run(1)
        if f % 4 == 3:
            now = clip.read(cells)
            broke = [list(xy) for xy in cells if now[xy] != MISSILE_BLOCK]
            if broke:
                first = f
                break
    r = {"geom": geom, "him": [hx, hy], "broken": broke, "first": first,
         "thrown": (t.read(CMB + 9, 8) - thrown0) & 0xFF}
    t.keys("none")
    clear_slots(t)
    clip.write(before)
    for _ in range(40):
        hold_him(t)
        t.run(1)
    return r


def session(img, out, souls, want):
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
            if abs(t.read(F_X, 16) - x0) > 8:
                walk_to(t, x0 + 24)              # (the LEFT tap after it slides him 24 sub-pixels back)
                t.keys("LEFT")
                t.run(1)
                t.keys("none")
                for _ in range(20):
                    hold_him(t)
                    t.run(1)
            if t.read(F.F_ROOM, 8) != ROOM21:
                want(False, "before soul %d he is no longer in room 21 (room %d)", soul, t.read(F.F_ROOM, 8))
                break
            res[soul] = {"ring": throw(t, clip, soul, "ring")}
            if soul in WALL_SOULS:
                res[soul]["wall"] = throw(t, clip, soul, "wall")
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
        else:
            want(r["ring"]["thrown"] == 1, "soul %d was not thrown: %r", soul, r["ring"])
            want(hit, "soul %d broke no missile block (ring, and wall if tried): %r", soul, r)
        if soul == GIANT_SKELETON:
            want(r["wall"]["broken"], "the Giant Skeleton did not break the two-block wall right before him (the "
                 "lead's case): %r", r["wall"])
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-reds-missile-a": lambda: soma_reds_missile("a", "soma-reds-missile-a"),
          "soma-reds-missile-b": lambda: soma_reds_missile("b", "soma-reds-missile-b")}
