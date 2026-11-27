"""The castle's ship (lane X2; the lead, 2026-11-26: "The ship comes down, lands, lowers the hero, and then remains
there as a Save/recharge room, functioning the same way it did on the Station"; lane S of batch 16, the lead,
2026-11-27: "make the ship full size and park it up higher so that it matches the docking bay ... have the tractor beam
underneath function for the save/swap function just as it did in the docking bay"; src/aria/ship.c, swap.c,
docs/design/m14-ship-garden.md 9). One tracer session a check, on the Samus playtest mode's image (MARS base) with New
for either hero starting at the landing's arrival (crossings/aria.json ship-landing, as the flight after the Omega
hands over to it), so every save is the kernel's commit in a real adventure.

ship-garden-land-HERO    L the landing: the ship comes down (its origin's screen y rising frame by frame to its rest,
                         y 104), then its beam lowers the hero; the ship drawn every frame from its first composition
                         (its 18 entries in OAM), the hero kept out of sight (WIN0 on, OBJ off inside, his place inside
                         it) until the beam's front reaches him; then he stands at x 160 on the floor, the window is
                         off, and the question opens with two answers (Save, Swap).
                         G its tiles are Fusion's gunship's own blocks and bars, composed here from the user's Fusion
                         ROM (tools/ship_gfx.py), word for word in OBJ VRAM; its palette rows are Fusion's, the body's
                         colours 11-15 one row of Fusion's flashing palette (GunshipUpdatePalette's step for the frame).
                         P after Save: the screen's pixels in the ship's middle (x 136-191, y 20-89: clear of the lift,
                         the pillar, the ceiling's lintel, Hammer and the hero) are Fusion's drawing of the gunship at
                         rest at full size with those colours, pixel for pixel (as measured in Fusion's own docking
                         bay: tools/spikes/ship-full/dock_probe.py, equal there but where Samus stands).
ship-garden-save-HERO    Save at the landing saves (1); out from under the ship and back, standing still under the
                         hatch: the beam takes him up (out of sight), asks with three answers (Save, Swap, Cancel), and
                         Save saves (2), then the beam lowers him; his death brings him back to the ship (05-07,
                         x 160), the ship standing (drawn, never coming down again) and nothing asked; a soft reset and
                         Continue find him there again (the save's world row, bit 4: every Aria boot zeroes the RAM).
ship-garden-refill-HERO  after the landing's save the hero is hurt (Soma's HP, Samus's energy written low); the beam
                         takes him and he is refilled before its question; Cancel (B) saves nothing, the beam lowers
                         him, and standing on under the hatch he is not taken again until he steps out (frames 80).
                         Walking through under the hatch without stopping takes nobody.
ship-garden-swap-HERO    the beam, then Swap brings the other hero in at the ship: lowered by its beam (the ship never
                         coming down again), the landing's question asked of the new hero, nothing saved by the swap.

Mutations (SHIP_GARDEN_MUTATE): nodraw (ARIA_MUT_SHIP_NO_DRAW) and nolower (ARIA_MUT_SHIP_NO_LOWER) break land;
noflash (ARIA_MUT_SHIP_NO_FLASH, the static palette of before) and halftiles (ARIA_MUT_SHIP_HALF_TILES, the third slot
not copied) break land's G or P; nocommit (ARIA_MUT_LANDING_NO_COMMIT) breaks save; nobit (ARIA_MUT_SHIP_NO_BIT: the RAM
mark only, never the world row's bit 4) breaks save's death and Continue and swap's re-entry; norefill
(ARIA_MUT_SHIP_NO_REFILL) breaks refill; notouch (ARIA_MUT_SHIP_NO_TOUCH: the beam takes nobody) breaks save, refill and
swap; forget (ARIA_MUT_SHIP_FORGET) breaks swap.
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
LCURSOR = SS.A_SWAP_STATE + 6
P_DOWN, P_LOWER, P_STAND, P_LIFT, P_ASK = 1, 2, 3, 4, 5
PX, PY = 0x02000526, 0x0200052A       # slot 0's screen x and feet y (both heroes)
DISPCNT, WIN0H, WIN0V, WININ = 0x03002CB0, 0x03002C98, 0x03002C9C, 0x03002CA0
SOMA_HP, SOMA_MAXHP = 0x0201327A, 0x0201327E
FRAMES = 0x02000000                   # gEwramData->frameCounter
CX, FLOOR, REST_Y = 160, 144, 104
OAM_FIRST = 98
ON_SCREEN = 16                        # its 18 parts at rest but the right wing's two outermost (x 240-255: off it)
MUTATIONS = {"nodraw": "ARIA_MUT_SHIP_NO_DRAW", "nolower": "ARIA_MUT_SHIP_NO_LOWER",
             "nocommit": "ARIA_MUT_LANDING_NO_COMMIT", "norefill": "ARIA_MUT_SHIP_NO_REFILL",
             "forget": "ARIA_MUT_SHIP_FORGET", "nobit": "ARIA_MUT_SHIP_NO_BIT", "notouch": "ARIA_MUT_SHIP_NO_TOUCH",
             "noflash": "ARIA_MUT_SHIP_NO_FLASH", "halftiles": "ARIA_MUT_SHIP_HALF_TILES"}


def _mutation():
    m = os.environ.get("SHIP_GARDEN_MUTATE", "")
    if m and m not in MUTATIONS:
        raise ValueError("SHIP_GARDEN_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def image(mut, extra=()):
    """The ship-garden image; mut: a MUTATIONS key; extra: more defines (other checks' breakages)."""
    opts = SS.mode_opts()
    opts.update(start_arrival_samus="aria:ship-landing", start_arrival_soma="aria:ship-landing", one_pool=True,
                soma_pickups="seeds/soma-pickups.json")   # a one-pool image (a seed's): its save has the world row
    defines = dict((d, 1) for d in extra)
    if mut:
        defines[MUTATIONS[mut]] = 1
    if defines:
        opts["defines"] = defines
    name = "ship-garden" + ("-mut-" + mut if mut else "") + "".join("-" + d.lower() for d in sorted(extra))
    return C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True, **opts)


# --------------------------------------------------------------------------------- the picture, from the Fusion ROM

def _t(c, r):
    return 0x200 + r * 32 + c


BLOCKS = [(520, _t(0, 0), 8, 8), (720, _t(8, 0), 4, 4), (512, _t(12, 0), 4, 4), (776, _t(8, 4), 4, 4),
          (780, _t(12, 4), 4, 2), (528, _t(12, 6), 4, 2), (641, _t(0, 8), 4, 2), (736, _t(0, 10), 4, 1),
          (646, _t(4, 8), 2, 4), (774, _t(6, 8), 2, 4), (516, _t(8, 8), 2, 4), (849, _t(10, 8), 1, 1)]
TB = _t(11, 8)
BEAM_FRAMES = (0x082F46CC, 0x082F46D4, 0x082F46E2)      # Fusion's beam frames 0-2 (ship.c F_FRAME_BEAM*)
FLASH = 0x082F4738                                      # sGunshipFlashingPal (ship.c F_FLASH)


def expected_tiles(rom):
    """{OBJ tile: 32 bytes}: Fusion's tile blocks where ship.c puts them, and the beam's three bars, from the ROM."""
    out = {}
    for src, dst, w, h in BLOCKS:
        for r in range(h):
            for c in range(w):
                o = ship_gfx.GFX - 0x08000000 + (src - ship_gfx.TILE0 + r * 32 + c) * 32
                out[dst + r * 32 + c] = bytes(rom[o:o + 32])
    for i, frame in enumerate(BEAM_FRAMES):
        ps = ship_gfx.parts(rom, frame)

        def px(x, y):
            for p in ps:
                v = ship_gfx.pixel(rom, p, x - 16, y - 4)
                if v:
                    return v[1]
            return 0
        for c in range(4):
            b = bytearray()
            for y in range(8):
                for x in range(0, 8, 2):
                    b.append(px(c * 8 + x, y) | px(c * 8 + x + 1, y) << 4)
            out[TB + 32 * i + c] = bytes(b)
    return out


def flash_step(frames):
    s = (frames >> 3) % 12
    return s if s <= 6 else 12 - s


def expected_rows(rom, k):
    """OBJ palette rows 12 and 13 as ship.c writes them at flashing step k: Fusion's rows 8 and 9, the body's colours
    11-15 from row k of Fusion's flashing palette."""
    h = lambda a: rom[a - 0x08000000] | rom[a - 0x08000000 + 1] << 8   # noqa: E731
    glass = [h(ship_gfx.PAL + 2 * i) for i in range(16)]
    body = [h(ship_gfx.PAL + 32 + 2 * i) if i < 11 else h(FLASH + 32 * k + 2 * i) for i in range(16)]
    return glass, body


def rgb(c):
    return tuple((v << 3) | (v >> 2) for v in (c & 31, c >> 5 & 31, c >> 10 & 31))


def ours_in_oam(t):
    """Our ship's entries shown (not hidden) in OAM 98-127 (the beam's bars counted apart): (ship, bars)."""
    oam = t.mem(0x07000000, 1024)
    ship = bars = 0
    for i in range(OAM_FIRST, 128):
        a0, a1, a2 = (oam[8 * i + 2 * k] | oam[8 * i + 2 * k + 1] << 8 for k in range(3))
        if (a0 >> 8) & 3 == 2 or (a0 == 0 and a1 == 0x1E0) or (a2 >> 12) not in (12, 13) \
                or not 0x200 <= a2 & 0x3FF < 0x380:
            continue
        if a2 & 0x3FF in (TB, TB + 32, TB + 64):
            bars += 1
        else:
            ship += 1
    return ship, bars


def is_samus(t):
    return t.read(H.HOOK, 32) == VISITOR_MAGIC


def sx(v):
    return v - 0x10000 if v >= 0x8000 else v


class Run:
    def __init__(self, check, hero, extra=()):
        self.check, self.hero, self.mut, self.extra = check, hero, _mutation(), extra
        self.out = C.out_dir(check)
        self.P, self.res = [], {"hero": hero, "mutation": self.mut or None}

    def want(self, cond, msg, *a):
        if not cond:
            self.P.append(msg % a if a else msg)

    def start(self):
        img, info = image(self.mut, self.extra)
        t = T.Tracer(img, os.path.join(self.out, "tmp"), timeout=150)
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        self.t, self.p = t, AP.Play(t, [])
        AP.wait_screen(self.p)
        AP.choose(self.p, "A", "A", "UP" if self.hero == "samus" else "DOWN")
        self.res["new"] = AP.launch(self.p, "aria", "New at the landing", [])
        return t

    def row(self, i):
        t = self.t
        ship, bars = ours_in_oam(t)
        return {"i": i, "phase": t.read(ST + 2, 8), "y": sx(t.read(ST + 6, 16)), "oam": ship, "bars": bars,
                "win": bool(t.read(DISPCNT, 16) & 0x2000), "wh": t.read(WIN0H, 16), "wv": t.read(WIN0V, 16),
                "px": sx(t.read(PX, 16)), "py": sx(t.read(PY, 16)), "landing": t.read(LANDING, 8)}

    def landing(self, record=False):
        """From the room lit until the question is up; per frame: the phase, the ship's origin, our OAM entries, the
        window, the hero's place."""
        rows = []
        for i in range(500):
            self.t.run(1)
            r = self.row(i)
            if record:
                rows.append(r)
            if r["landing"] == 2:
                break
        return rows, r

    def answers(self):
        """The question is up: after its quiet frames, how many answers it offers (RIGHT until the cursor stops; then
        back to the first, Save)."""
        p, t = self.p, self.t
        p.run(14)
        seen = [t.read(LCURSOR, 8)]
        for _ in range(3):
            p.press("RIGHT", 2, 6)
            seen.append(t.read(LCURSOR, 8))
        for _ in range(3):
            p.press("LEFT", 2, 6)
        return max(seen) + 1, seen[0], t.read(LCURSOR, 8)

    def answer(self, key):
        """The question is up (answers() run, or its quiet frames waited here): save (A on Save), swap (RIGHT, A) or
        cancel (B)."""
        p = self.p
        p.run(14)
        if key == "swap":
            p.press("RIGHT", 2, 6)
        p.press("B" if key == "cancel" else "A", 2, 6)

    def stand_under(self):
        """Out from under the ship to the right, back to its hatch, and standing there: the beam takes him and asks.
        Returns the phases seen and whether he was asked (the question up)."""
        t, p = self.t, self.p
        p.keys("RIGHT")
        p.run(30)
        p.keys("none")
        p.run(10)
        for _ in range(240):
            x = sx(t.read(PX, 16))
            if abs(x - CX) <= 4:
                break
            p.keys("LEFT" if x > CX else "RIGHT")
            p.run(1)
        p.keys("none")
        phases, hidden = [], 0
        for _ in range(400):
            p.run(1)
            ph = t.read(ST + 2, 8)
            if not phases or phases[-1] != ph:
                phases.append(ph)
            if t.read(LANDING, 8) == 2:
                return phases, True
        return phases, False

    def lowered(self, stay=0):
        """After the beam's question was answered (Save, Cancel): until he stands again; the phases, then `stay`
        frames standing on (the phases seen then), and the hold lifted (RIGHT moves him)."""
        t, p = self.t, self.p
        phases, standing = [], set()
        for _ in range(200):
            p.run(1)
            ph = t.read(ST + 2, 8)
            if not phases or phases[-1] != ph:
                phases.append(ph)
            if ph == P_STAND and phases[0] != P_STAND:
                break
        for _ in range(stay):
            p.run(1)
            standing.add(t.read(ST + 2, 8))
        p.run(4)
        x0 = sx(t.read(PX, 16))
        p.keys("RIGHT")
        p.run(24)                               # Samus runs at half speed in the castle (her lag)
        p.keys("none")
        p.run(4)
        return {"phases": phases, "standing_on": sorted(standing), "moved": sx(t.read(PX, 16)) - x0,
                "hold": t.read(0x0200042C, 32) & 1, "window": bool(t.read(DISPCNT, 16) & 0x2000)}

    def finish(self):
        self.res["problems"] = self.P
        with open(os.path.join(self.out, "result.json"), "w", encoding="utf-8") as f:
            json.dump(self.res, f, indent=1, default=lambda o: sorted(o) if isinstance(o, set) else str(o))
        return not self.P, self.res


def _base_skip():
    return C.base_unavailable("mars")


def picture(R, rom, tag):
    """The screen against Fusion's gunship drawn from the ROM at its rest (x 136-191, y 20-89), with the flashing
    step of the frame shown (the frame counter read before and after the screenshot: both candidates tried)."""
    t = R.t
    f0 = t.read(FRAMES)
    w, h, raw = t.pixels(os.path.join(R.out, tag + ".png"))
    shot = [[tuple(raw[3 * (y * w + x):3 * (y * w + x) + 3]) for x in range(w)] for y in range(h)]
    f1 = t.read(FRAMES)
    img = ship_gfx.compose(rom, scale=1)
    best = None
    for f in sorted({f0 - 1, f0, f1 - 1, f1}):
        glass, body = expected_rows(rom, flash_step(f))
        same = diff = 0
        bad = []
        for y in range(20, 90):
            for x in range(136, 192):
                v = img[y - REST_Y + 104][x - CX + 96]
                if not v:
                    continue
                want = rgb((glass, body)[v[0]][v[1]])
                if shot[y][x] == want:
                    same += 1
                else:
                    diff += 1
                    if len(bad) < 4:
                        bad.append((x, y, v, want, shot[y][x]))
        if best is None or diff < best["differ"]:
            best = {"equal": same, "differ": diff, "frames": f, "first_bad": bad}
    return best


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
        # out of sight: inside the window (OBJ off), its top above his head (40 px over his feet) while the ship comes
        # down, and at the beam's front (from the hull down to the floor, never below his feet) while it lowers him
        hidden = [r for r in down if r["win"] and (r["wh"] >> 8) <= r["px"] <= (r["wh"] & 0xFF)
                  and r["py"] <= (r["wv"] & 0xFF) and (r["wv"] >> 8) <= r["py"] - 40]
        fronts = [r["wv"] >> 8 for r in lower]
        hidden_lower = [r for r in lower if r["win"] and (r["wh"] >> 8) <= r["px"] <= (r["wh"] & 0xFF)
                        and r["py"] <= (r["wv"] & 0xFF)]
        drawn = [r for r in down[3:] if r["oam"] >= 1] + [r for r in lower if r["oam"] == ON_SCREEN]
        R.res["L"] = L = {"down_frames": len(down), "lower_frames": len(lower), "y_first": ys[:3], "y_last": ys[-3:],
                          "hidden": len(hidden), "hidden_lower": len(hidden_lower), "fronts": fronts[:2] + fronts[-2:],
                          "drawn": len(drawn), "bars_lowering": max([r["bars"] for r in lower] or [0]), "after": last}
        R.want(len(down) >= 60 and ys == sorted(ys) and ys[-1] >= REST_Y - 4 and len(lower) >= 40,
               "L: the ship did not come down to its rest and lower the hero: %r", L)
        R.want(len(drawn) == len(down[3:] + lower), "L: the ship was not drawn every frame it came down: %r", L)
        R.want(len(hidden) == len(down) and len(hidden_lower) == len(lower) and fronts == sorted(fronts)
               and fronts[0] <= FLOOR - 50, "L: the hero was not out of sight until the beam's front passed him: %r", L)
        R.want(L["bars_lowering"] >= 6, "L: no beam lowered the hero: %r", L)
        R.want(last["landing"] == 2 and not last["win"] and last["px"] == CX and last["py"] == FLOOR - 1
               and last["oam"] == ON_SCREEN, "L: after the landing the hero is not on the floor under the ship, asked: "
               "%r", L)
        n, first, back = R.answers()
        R.res["L_answers"] = {"count": n, "first": first, "back": back}
        R.want(n == 2 and first == 0 and back == 0, "L: the landing's question does not offer Save and Swap, Save "
               "first: %r", R.res["L_answers"])
        import fusion_base
        rom = fusion_base.rom("mars")               # the image's Fusion half: the MARS base (SS.mode_opts)
        exp = expected_tiles(rom)
        vram = t.mem(0x06010000, 0x8000)
        bad = [hex(k) for k, v in exp.items() if bytes(vram[32 * k:32 * k + 32]) != v]
        f = t.read(FRAMES)
        pal = t.mem(0x05000200 + 12 * 32, 64)
        got = [pal[2 * i] | pal[2 * i + 1] << 8 for i in range(32)]
        steps = [k for k in range(7) if sum(expected_rows(rom, k), []) == got]
        R.res["G"] = G = {"tiles": len(exp), "tiles_wrong": bad[:8], "flash_step": steps,
                          "step_of_frame": [flash_step(f - 1), flash_step(f)], "composed": t.read(ST + 8, 16)}
        R.want(not bad and steps and steps[0] in G["step_of_frame"],
               "G: the ship's tiles or colours are not Fusion's gunship's (its flashing included): %r", G)
        R.answer("save")
        R.p.run(40)
        R.res["P"] = Pc = picture(R, rom, "P-picture")
        R.want(Pc["differ"] == 0 and Pc["equal"] > 2000, "P: the ship on the screen is not Fusion's gunship at full "
               "size with its colours: %r", Pc)
    finally:
        t.close()
    return R.finish()


def _landed_and_saved(R):
    rows, last = R.landing()
    R.answer("save")
    R.p.run(40)
    f = facts(R.t.sram())                   # the directory's count of saves (its block reading is version 2's: the
    R.res["K1"] = k = {"saves": f["saves"], "in_play": "samus" if is_samus(R.t) else "soma",   # hero is read live)
                       "landing": R.t.read(LANDING, 8)}
    R.want(k["saves"] == 1 and k["in_play"] == R.hero and k["landing"] == 0,
           "K1: Save at the landing did not save there with the hero: %r", k)
    return f


def save(hero):
    if _base_skip():
        return _base_skip()
    R = Run("ship-garden-save-" + hero, hero)
    t = R.start()
    try:
        _landed_and_saved(R)
        phases, asked = R.stand_under()
        t.shot(os.path.join(R.out, "K2-asked.png"))
        n, first, _ = R.answers() if asked else (0, None, None)
        R.answer("save")
        lw = R.lowered()
        f = facts(t.sram())
        R.res["K2"] = k = {"phases": phases, "asked": asked, "answers": n, "first": first, "saves": f["saves"],
                           "touches": t.read(ST + 10, 16), "lowered": lw}
        R.want(asked and P_LIFT in phases and phases[-1] == P_ASK and n == 3 and first == 0 and k["saves"] == 2
               and lw["phases"][:2] == [P_LOWER, P_STAND] and lw["moved"] >= 4 and not lw["hold"] and not lw["window"],
               "K2: standing under the ship, its beam did not take him, ask Save/Swap/Cancel, save and lower him: "
               "%r", k)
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
            x["drawn"] += ours_in_oam(t)[0] >= 8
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
            c["drawn"] += ours_in_oam(t)[0] >= 8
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
        # walking through under the hatch without stopping: nobody taken
        p = R.p
        p.keys("RIGHT")
        p.run(30)
        p.keys("LEFT")
        through = set()
        for _ in range(60):
            p.run(1)
            through.add(t.read(ST + 2, 8))
        p.keys("none")
        p.run(10)
        if hero == "soma":
            full = t.read(SOMA_MAXHP, 16)
            t.write(SOMA_HP, 16, 20)
            before = t.read(SOMA_HP, 16)
        else:
            full = t.read(H.EQ_SWAP + 2, 16) or t.read(H.EQ_SWAP, 16)
            t.write(H.EQ_SWAP, 16, 20)
            before = t.read(H.EQ_SWAP, 16)
        phases, asked = R.stand_under()
        after = t.read(SOMA_HP if hero == "soma" else H.EQ_SWAP, 16)
        R.answer("cancel")
        lw = R.lowered(stay=80)                 # standing on under the hatch: not taken again
        again = set(lw["standing_on"])
        R.res["R"] = r = {"walked_through": sorted(through), "full": full, "before": before, "after_taken": after,
                          "asked": asked, "phases": phases, "lowered": lw, "saves": facts(t.sram())["saves"],
                          "standing_again": sorted(again)}
        R.want(through == {P_STAND}, "R: walking through under the hatch, the beam took him: %r", r)
        R.want(before == 20 and after == full and asked, "R: taken up by the beam, the hero was not refilled: %r", r)
        R.want(r["saves"] == 1 and lw["phases"][:2] == [P_LOWER, P_STAND] and lw["moved"] >= 4 and not lw["hold"],
               "R: Cancel saved, or the beam did not lower him and let him go: %r", r)
        R.want(again == {P_STAND}, "R: standing on under the hatch after the beam let him go, it took him again: %r", r)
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
        phases, asked = R.stand_under()
        R.answer("swap")
        s = {"asked": asked, "phases": set(), "asked_again": 0, "drawn": 0}
        for i in range(500):
            R.p.run(1)
            s["phases"].add(t.read(ST + 2, 8))
            s["asked_again"] = max(s["asked_again"], t.read(LANDING, 8) if i > 60 else 0)
            if i > 60:
                s["drawn"] += ours_in_oam(t)[0] >= 8
            if i > 60 and t.read(LANDING, 8) == 2:
                break
        t.shot(os.path.join(R.out, "swapped.png"))
        n, first, _ = R.answers()
        s.update({"samus": is_samus(t), "room": [t.read(0x0200009E, 8), t.read(0x0200009F, 8)],
                  "px": sx(t.read(PX, 16)), "saves": facts(t.sram())["saves"], "answers": n})
        s["phases"] = sorted(s["phases"])
        R.res["S"] = s
        R.want(asked and s["samus"] == (hero == "soma") and s["room"] == [5, 7] and s["asked_again"] == 2
               and P_DOWN not in s["phases"] and P_LOWER in s["phases"] and s["drawn"] >= 20 and s["saves"] == 1
               and n == 2, "S: Swap at the ship did not bring the other hero in at the standing ship, lowered and "
               "asked again: %r", s)
    finally:
        t.close()
    return R.finish()


CHECKS = {}
for _h in ("samus", "soma"):
    CHECKS["ship-garden-land-" + _h] = (lambda h: lambda: land(h))(_h)
    CHECKS["ship-garden-save-" + _h] = (lambda h: lambda: save(h))(_h)
    CHECKS["ship-garden-refill-" + _h] = (lambda h: lambda: refill(h))(_h)
    CHECKS["ship-garden-swap-" + _h] = (lambda h: lambda: swap(h))(_h)
