"""The castle's ship (lane X2; the lead, 2026-11-26: "The ship comes down, lands, lowers the hero, and then remains
there as a Save/recharge room, functioning the same way it did on the Station"; src/aria/ship.c,
docs/design/m14-ship-garden.md). One tracer session a check, on the Samus playtest mode's image (MARS base) with New
for either hero starting at the landing's arrival (crossings/aria.json ship-landing, as the flight after the Omega
hands over to it), so every save is the kernel's commit in a real adventure.

ship-garden-land-HERO    the landing: the ship comes down (its feet's screen y rising frame by frame to the floor),
                         drawn every frame from its first composition (its four entries in OAM), the hero kept out
                         of sight around him the whole time (WIN0 on, OBJ off inside, his place inside it) until its
                         beam goes down to the floor; then the hero stands at x 160 on the floor, the window is off,
                         and the landing's question opens. Its tiles are Fusion's gunship at rest at half size,
                         composed here from the user's Fusion ROM (tools/ship_gfx.py), and its two palette rows
                         Fusion's: compared word for word with OBJ VRAM and palette RAM.
ship-garden-save-HERO    Stay at the landing saves (the kernel's commit, the hero the active one); walking out from
                         under the ship and back touches it: the question again, and Stay saves again; then the
                         hero's death brings him back to the ship (05-07, x 160), the ship standing (drawn, no new
                         landing) and nothing asked; then a soft reset and Continue find him there again, the ship
                         standing (the save's world row, bit 4: every Aria boot zeroes the RAM).
ship-garden-refill-HERO  after the landing's save the hero is hurt (Soma's HP, Samus's energy written low); touching
                         the ship gives them back in full, before its question.
ship-garden-swap-HERO    touching the ship and choosing Swap brings the other hero in at the ship: the other hero in
                         play in 05-07, the ship standing and drawn (it does not come down again), the question asked
                         of the new hero, nothing saved by the swap.

Mutations (SHIP_GARDEN_MUTATE): nodraw (ARIA_MUT_SHIP_NO_DRAW) and nolower (ARIA_MUT_SHIP_NO_LOWER) break land;
nocommit (ARIA_MUT_LANDING_NO_COMMIT) breaks save; nobit (ARIA_MUT_SHIP_NO_BIT: the RAM mark only, never the world
row's bit 4) breaks save's death and Continue and swap's re-entry; norefill (ARIA_MUT_SHIP_NO_REFILL) breaks refill; forget
(ARIA_MUT_SHIP_FORGET) breaks swap.
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import heroes_play as H
from . import ship_swap as SS
from .swap_statue import facts, VISITOR_MAGIC

import sram_trace as T  # noqa: E402
import ship_gfx  # noqa: E402

ST = 0x0203F2A8                       # src/aria/ship.c aria_ship_state
LANDING = SS.A_SWAP_STATE + 5         # swap.c: 0 none, 1 pending, 2 the question up, 3 its swap's darkening
P_DOWN, P_LOWER, P_STAND = 1, 2, 3
PX, PY = 0x02000526, 0x0200052A       # slot 0's screen x and feet y (both heroes)
DISPCNT, WIN0H, WIN0V, WININ = 0x03002CB0, 0x03002C98, 0x03002C9C, 0x03002CA0
SOMA_HP, SOMA_MAXHP = 0x0201327A, 0x0201327E
CX, FLOOR = 160, 144
TILE0 = 0x200
MUTATIONS = {"nodraw": "ARIA_MUT_SHIP_NO_DRAW", "nolower": "ARIA_MUT_SHIP_NO_LOWER",
             "nocommit": "ARIA_MUT_LANDING_NO_COMMIT", "norefill": "ARIA_MUT_SHIP_NO_REFILL",
             "forget": "ARIA_MUT_SHIP_FORGET", "nobit": "ARIA_MUT_SHIP_NO_BIT"}


def _mutation():
    m = os.environ.get("SHIP_GARDEN_MUTATE", "")
    if m and m not in MUTATIONS:
        raise ValueError("SHIP_GARDEN_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def image(mut):
    opts = SS.mode_opts()
    opts.update(start_arrival_samus="aria:ship-landing", start_arrival_soma="aria:ship-landing", one_pool=True,
                soma_pickups="seeds/soma-pickups.json")   # a one-pool image (a seed's): its save has the world row
    if mut:
        opts["defines"] = {MUTATIONS[mut]: 1}
    return C.build_variant("ship-garden" + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                           hero_screen=True, hero_units=True, **opts)


def expected_tiles(rom):
    """{OBJ tile: 32 bytes} as ship.c composes them, from the ROM by ship_gfx's own composition."""
    img = ship_gfx.compose(rom)
    bp = ship_gfx.parts(rom, ship_gfx.FRAME_BEAM)

    def beam_px(x, y):
        for p in bp:
            v = ship_gfx.pixel(rom, p, -16 + 2 * x, -4 + 2 * y)
            if v:
                return v
        return None
    beam = [[beam_px(x, y) for x in range(16)] for y in range(4)]
    out = {}

    def pack(get, row):
        b = bytearray()
        for y in range(8):
            for x in range(0, 8, 2):
                lo, hi = get(x, y), get(x + 1, y)
                b.append((lo[1] if lo and lo[0] == row else 0) | ((hi[1] if hi and hi[0] == row else 0) << 4))
        return bytes(b)

    def at(px, py):
        return img[py][px] if 0 <= py < len(img) else None
    for tr in range(7):
        for tc in range(12):
            out[TILE0 + tr * 32 + tc] = pack(lambda x, y: at(tc * 8 + x, tr * 8 + y), 1)
    for tr in range(4):
        for tc in range(4):
            out[TILE0 + tr * 32 + 12 + tc] = pack(lambda x, y: at((4 + tc) * 8 + x, (1 + tr) * 8 + y), 0)
    for tc in range(2):
        out[TILE0 + 4 * 32 + 12 + tc] = pack(lambda x, y: beam[y][tc * 8 + x] if y < 4 else None, 0)
    return out


def ours_in_oam(t):
    oam = t.mem(0x07000000, 1024)
    return sum(1 for i in range(128) if (oam[8 * i + 4] | oam[8 * i + 5] << 8) & 0x3FF in (0x200, 0x208, 0x20C, 0x28C)
               and (oam[8 * i + 5] >> 4) in (12, 13))


def is_samus(t):
    return t.read(H.HOOK, 32) == VISITOR_MAGIC


def sx(v):
    return v - 0x10000 if v >= 0x8000 else v


class Run:
    def __init__(self, check, hero):
        self.check, self.hero, self.mut = check, hero, _mutation()
        self.out = C.out_dir(check)
        self.P, self.res = [], {"hero": hero, "mutation": self.mut or None}

    def want(self, cond, msg, *a):
        if not cond:
            self.P.append(msg % a if a else msg)

    def start(self):
        img, info = image(self.mut)
        t = T.Tracer(img, os.path.join(self.out, "tmp"), timeout=150)
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        self.t, self.p = t, AP.Play(t, [])
        AP.wait_screen(self.p)
        AP.choose(self.p, "A", "A", "UP" if self.hero == "samus" else "DOWN")
        self.res["new"] = AP.launch(self.p, "aria", "New at the landing", [])
        return t

    def landing(self, record=False):
        """From the room lit until the question is up; per frame: the phase, the ship's feet, our OAM entries, the
        window, the hero's place."""
        t, rows = self.t, []
        for i in range(400):
            t.run(1)
            r = {"i": i, "phase": t.read(ST + 2, 8), "y": sx(t.read(ST + 6, 16)), "oam": ours_in_oam(t),
                 "win": bool(t.read(DISPCNT, 16) & 0x2000), "wh": t.read(WIN0H, 16), "wv": t.read(WIN0V, 16),
                 "px": sx(t.read(PX, 16)), "py": sx(t.read(PY, 16)), "landing": t.read(LANDING, 8)}
            if record:
                rows.append(r)
            if r["landing"] == 2:
                break
        return rows, r

    def answer(self, key):
        """The question is up: after its quiet frames, `key` (A: Stay, LEFT then A: Swap)."""
        p = self.p
        p.run(14)
        if key == "swap":
            p.press("LEFT", 2, 6)
        p.press("A", 2, 6)

    def touch(self):
        """Out from under the ship to the right, then back until the hero is under the hatch; True once asked."""
        t, p = self.t, self.p
        p.keys("RIGHT")
        p.run(30)
        p.keys("none")
        p.run(10)
        p.keys("LEFT")
        for _ in range(240):
            p.run(1)
            if abs(sx(t.read(PX, 16)) - CX) <= 6:
                break
        p.keys("none")
        for _ in range(90):
            p.run(1)
            if t.read(LANDING, 8) == 2:
                return True
        return False

    def finish(self):
        self.res["problems"] = self.P
        with open(os.path.join(self.out, "result.json"), "w", encoding="utf-8") as f:
            json.dump(self.res, f, indent=1, default=lambda o: sorted(o) if isinstance(o, set) else str(o))
        return not self.P, self.res


def _base_skip():
    return C.base_unavailable("mars")


def land(hero):
    if _base_skip():
        return _base_skip()
    R = Run("ship-garden-land-" + hero, hero)
    t = R.start()
    try:
        rows, last = R.landing(record=True)
        t.shot(os.path.join(R.out, "landed.png"))
        down = [r for r in rows if r["phase"] == P_DOWN]
        lower = [r for r in rows if r["phase"] == P_LOWER]
        ys = [r["y"] for r in down]
        hidden = [r for r in down + lower if r["win"] and r["wh"] >> 8 <= r["px"] <= (r["wh"] & 0xFF)
                  and r["py"] <= (r["wv"] & 0xFF)]
        drawn = [r for r in down[3:] + lower if r["oam"] >= 3]
        R.res["L"] = L = {"down_frames": len(down), "lower_frames": len(lower), "y_first": ys[:3], "y_last": ys[-3:],
                          "hidden": len(hidden), "drawn": len(drawn), "after": last}
        R.want(len(down) >= 60 and ys == sorted(ys) and ys[-1] >= FLOOR - 8 and lower,
               "L: the ship did not come down to the floor and lower the hero: %r", L)
        R.want(len(drawn) == len(down[3:] + lower), "L: the ship was not drawn every frame it came down: %r", L)
        R.want(len(hidden) == len(down + lower), "L: the hero was not kept out of sight until the beam reached him: %r",
               L)
        R.want(last["landing"] == 2 and not last["win"] and last["px"] == CX and last["py"] == FLOOR - 1
               and last["oam"] >= 3, "L: after the landing the hero is not on the floor under the ship, asked: %r", L)
        import fusion_base
        rom = fusion_base.rom("mars")               # the image's Fusion half: the MARS base (SS.mode_opts)
        exp = expected_tiles(rom)
        vram = t.mem(0x06010000, 0x8000)
        bad = [hex(k) for k, v in exp.items() if bytes(vram[32 * k:32 * k + 32]) != v]
        pal = t.mem(0x05000200 + 12 * 32, 64)
        fpal = rom[ship_gfx.PAL - 0x08000000:ship_gfx.PAL - 0x08000000 + 64]
        R.res["G"] = G = {"tiles": len(exp), "tiles_wrong": bad[:8], "palette_same": bytes(pal) == bytes(fpal),
                          "composed": t.read(ST + 8, 16)}
        R.want(not bad and G["palette_same"], "G: the ship's tiles or colours are not Fusion's gunship: %r", G)
    finally:
        t.close()
    return R.finish()


def _landed_and_saved(R):
    rows, last = R.landing()
    R.answer("stay")
    R.p.run(40)
    f = facts(R.t.sram())                   # the directory's count of saves (its block reading is version 2's: the
    R.res["K1"] = k = {"saves": f["saves"], "in_play": "samus" if is_samus(R.t) else "soma",   # hero is read live)
                       "landing": R.t.read(LANDING, 8)}
    R.want(k["saves"] == 1 and k["in_play"] == R.hero and k["landing"] == 0,
           "K1: Stay at the landing did not save there with the hero: %r", k)
    return f


def save(hero):
    if _base_skip():
        return _base_skip()
    R = Run("ship-garden-save-" + hero, hero)
    t = R.start()
    try:
        _landed_and_saved(R)
        asked = R.touch()
        R.answer("stay")
        R.p.run(40)
        f = facts(t.sram())
        R.res["K2"] = k = {"asked": asked, "saves": f["saves"], "touches": t.read(ST + 10, 16)}
        R.want(asked and k["saves"] == 2, "K2: touching the ship did not ask again and save: %r", k)
        R.p.keys("RIGHT")
        R.p.run(20)
        R.p.keys("none")
        if hero == "soma":
            R.res["X_death"] = AP.soma_dies(R.p, "X his death", R.P)
        else:
            R.res["X_death"] = H.samus_dies_in_castle(R.p, R.P, R.out, t.read(0x020004E4, 32), "X her death")
        x = {"room": [t.read(0x0200009E, 8), t.read(0x0200009F, 8)], "samus": is_samus(t), "phases": set(),
             "asked": 0, "drawn": 0}
        for i in range(90):
            R.p.run(1)
            x["phases"].add(t.read(ST + 2, 8))
            x["asked"] = max(x["asked"], t.read(LANDING, 8))
            x["drawn"] += ours_in_oam(t) >= 3
        x.update({"px": sx(t.read(PX, 16)), "saves": facts(t.sram())["saves"]})
        t.shot(os.path.join(R.out, "restored.png"))
        x["phases"] = sorted(x["phases"])
        R.res["X"] = x
        R.want(x["room"] == [5, 7] and x["samus"] == (hero == "samus") and x["px"] == CX and x["drawn"] >= 80
               and P_DOWN not in x["phases"] and x["asked"] == 0,
               "X: the death did not bring the hero back to the ship's save, the ship standing: %r", x)
        # ---------------- C: a soft reset and Continue: the save's world row says the ship landed (bit 4), so it
        # stands there (every Aria boot zeroes the RAM mark: only the bit can keep it)
        R.res["C_reset"] = AP.soft_reset(R.p, "aria", "C the soft reset", R.P)
        R.res["C_files"], _ = AP.screen_files(R.p)
        AP.choose(R.p, "A")                     # file 1: its options, CONTINUE first (adventure_play's P1)
        R.res["C_continue"] = AP.launch(R.p, "aria", "C Continue", R.P)
        c = {"room": [t.read(0x0200009E, 8), t.read(0x0200009F, 8)], "samus": is_samus(t), "phases": set(),
             "asked": 0, "drawn": 0, "ram_mark": t.read(ST, 16)}
        for i in range(90):
            R.p.run(1)
            c["phases"].add(t.read(ST + 2, 8))
            c["asked"] = max(c["asked"], t.read(LANDING, 8))
            c["drawn"] += ours_in_oam(t) >= 3
        c.update({"px": sx(t.read(PX, 16)), "phases": sorted(c["phases"])})
        t.shot(os.path.join(R.out, "continued.png"))
        R.res["C"] = c
        R.want(c["room"] == [5, 7] and c["samus"] == (hero == "samus") and c["px"] == CX and c["drawn"] >= 80
               and P_DOWN not in c["phases"] and c["asked"] == 0,
               "C: Continue did not find the hero at the ship's save with the ship standing: %r", c)
    finally:
        t.close()
    return R.finish()


def refill(hero):
    if _base_skip():
        return _base_skip()
    R = Run("ship-garden-refill-" + hero, hero)
    t = R.start()
    try:
        _landed_and_saved(R)
        if hero == "soma":
            full = t.read(SOMA_MAXHP, 16)
            t.write(SOMA_HP, 16, 20)
            before = t.read(SOMA_HP, 16)
        else:
            full = t.read(H.EQ_SWAP + 2, 16) or t.read(H.EQ_SWAP, 16)
            t.write(H.EQ_SWAP, 16, 20)
            before = t.read(H.EQ_SWAP, 16)
        asked = R.touch()
        after = t.read(SOMA_HP if hero == "soma" else H.EQ_SWAP, 16)
        R.res["R"] = r = {"full": full, "before": before, "after_touch": after, "asked": asked,
                          "touches": t.read(ST + 10, 16)}
        R.want(before == 20 and after == full and asked, "R: touching the ship did not refill the hero: %r", r)
        R.answer("stay")
        R.p.run(30)
    finally:
        t.close()
    return R.finish()


def swap(hero):
    if _base_skip():
        return _base_skip()
    R = Run("ship-garden-swap-" + hero, hero)
    t = R.start()
    try:
        _landed_and_saved(R)
        asked = R.touch()
        R.answer("swap")
        s = {"asked": asked, "phases": set(), "asked_again": 0, "drawn": 0}
        for i in range(400):
            R.p.run(1)
            s["phases"].add(t.read(ST + 2, 8))
            s["asked_again"] = max(s["asked_again"], t.read(LANDING, 8) if i > 60 else 0)
            if i > 60:
                s["drawn"] += ours_in_oam(t) >= 3
            if i > 60 and t.read(LANDING, 8) == 2:
                break
        t.shot(os.path.join(R.out, "swapped.png"))
        s.update({"samus": is_samus(t), "room": [t.read(0x0200009E, 8), t.read(0x0200009F, 8)],
                  "px": sx(t.read(PX, 16)), "saves": facts(t.sram())["saves"]})
        s["phases"] = sorted(s["phases"])
        R.res["S"] = s
        R.want(asked and s["samus"] == (hero == "soma") and s["room"] == [5, 7] and s["asked_again"] == 2
               and P_DOWN not in s["phases"] and s["drawn"] >= 20 and s["saves"] == 1,
               "S: Swap at the ship did not bring the other hero in at the standing ship, asked again: %r", s)
    finally:
        t.close()
    return R.finish()


CHECKS = {}
for _h in ("samus", "soma"):
    CHECKS["ship-garden-land-" + _h] = (lambda h: lambda: land(h))(_h)
    CHECKS["ship-garden-save-" + _h] = (lambda h: lambda: save(h))(_h)
    CHECKS["ship-garden-refill-" + _h] = (lambda h: lambda: refill(h))(_h)
    CHECKS["ship-garden-swap-" + _h] = (lambda h: lambda: swap(h))(_h)
