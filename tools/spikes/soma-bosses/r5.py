#!/usr/bin/env python3
"""Lane B of Soma's round 5 (docs/design/m8-soma-bosses.md 10): Nightmare, the Wave Core-X (B.O.X. 2's), Ridley and
the Omega Metroid with Soma. Probes in the playtest image as `make samus-mode` builds it (Soma's pickups too), one
tracer session each from a blank chip: New as SOMA (or SAMUS with HERO=samus), the station, then a scenario. Writes
build/soma-bosses/r5-<tag>/. Reuses round 4's spike (r4.py) for the station, the room map, the log and `look`/`keys`.

    python3 tools/spikes/soma-bosses/r5.py TAG SCENARIO [ARG ...]

Environment: as r4.py (IMAGE, DEFINES, HERO=samus, WEAPON=n, BASE=mars|vanilla for the image's Fusion half).

Scenarios: look AREA DOOR [FRAMES EVERY]; keys STEP...; fight BOSS [FRAMES MODE HPSET] (BOSS nightmare, ridley, box2,
omega; MODE swing, spear or (HERO=samus) missile, beam, charge; a line on every change of a watched sprite's health or
pose); event N (gEventCounter set before the fight: the Omega's); gravity [poke|fight|early] (10.10: his or her walk
and jump with Nightmare's gravity off, then on; lag frames counted by Fusion's gFrameCounter16Bit); lag PLACE [SCRIPT]
and sweep AREA DOORS (11: lag frames and, with DEFINES=SOMA_PROF, where the frame's lines go).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
sys.path.insert(0, HERE)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
import sram_trace as T  # noqa: E402

os.environ.setdefault("PICKUPS", "soma")
import drive  # noqa: E402
import r4  # noqa: E402

EQ = 0x03001310                 # mf gEquipment: +0 energy, +4 missiles, +6 max, +0xA beams, +0xB missiles' kinds
EVENT = 0x03000B87              # mf gEventCounter (MARS CurrEvent)

# area, door (into the boss's room), the boss's primary id, the parts to watch (secondary ids)
BOSSES = {
    "nightmare": (5, 58, 0xCE, (0x80,)),
    "ridley": (1, 58, 0xCB, (0x7B, 0x7C)),
    "box2": (6, 31, 0x55, (0x6C, 0x58, 0x59)),
    "omega": (0, 145, 0xC3, (0x70,)),
}


def watch_line(t, ids, sec_ids):
    return [(s["i"], "%02X%s" % (s["id"], "s" if s["sec"] else ""), s["slot0"], "p%02X" % s["pose"], s["x"], s["y"],
             s["hp"], "st%04X" % s["st"], "pr%02X" % s["pr"], "i%d" % s["isft"])
            for s in B.sprites(t) if (not s["sec"] and s["id"] in ids) or (s["sec"] and s["id"] in sec_ids)]


def box(t, s):
    """The sprite's hitbox (l, r, t, b) in Fusion sub-pixels (SpriteData +0x0A top, +0x0C bottom, +0x0E left, +0x10
    right, signed)."""
    d = t.mem(B.SPRITES + s["i"] * 0x38 + 0x0A, 8)
    sg = [int.from_bytes(d[k:k + 2], "little", signed=True) for k in (0, 2, 4, 6)]
    return s["x"] + sg[2], s["x"] + sg[3], s["y"] + sg[0], s["y"] + sg[1]


def fight(t, out, boss, frames="3000", mode="swing", hpset=""):
    """Warp in through the boss's door; HP 9999 (or her energy 999) each frame; the double jump; the bot faces the
    nearest hittable watched sprite and attacks (swing: B 3 frames in 12; spear: UP+B when spear_bot's aim says; her
    missile: R+B every 20 frames; beam: B every 8; charge: B held 60 and let go). A line on every change of a watched
    sprite's health or pose (with its stun timer the frame after a fall)."""
    area, door, pid, parts = BOSSES[boss]
    r = B.warp(t, area, door)
    log = r4.log
    log(out, {"room": r, "at": B.pos(t)})
    r4.room_map(t, out, "map")
    if boss == "nightmare":
        B.hold(t, "RIGHT", 60)          # into the room: Nightmare rises from below the floor (mf NightmareAppearing)
    if boss == "ridley":
        B.hold(t, "LEFT", 70)           # off the door's ledge to the floor, within 5 blocks right of the pre-spawn
        t.run(60)
    samus = os.environ.get("HERO") == "samus"
    if samus:
        t.write(EQ + 4, 16, 99)
        t.write(EQ + 6, 16, 99)
        t.write(EQ + 0xB, 8, t.read(EQ + 0xB, 8) | 1)
    else:
        t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | 4)
    ids = {pid}
    ids |= {0x48, 0x49, 0x59}   # the Gravity Suit, Screw Attack and Wave Beam Core-X
    prev, held, pend, jump_t, grab_last = {}, 0, [], -1, None
    for i in range(int(frames)):
        if samus:
            t.write(EQ, 16, 999)
        elif not os.environ.get("NOREFILL") or i == 0:
            t.write(B.SOMA_HP, 16, 9999)
            if t.read(B.SOMA_MP, 16) < 12:
                t.write(B.SOMA_MP, 16, 80)
        ws = [s for s in B.sprites(t) if (not s["sec"] and s["id"] in ids) or (s["sec"] and s["id"] in parts)]
        if os.environ.get("GRABLOG"):                   # a sprite whose samusCollision (+0x25) is a grab's, his HP
            g = [k for k in range(24) if t.read(B.SPRITES + k * 0x38 + 0x25, 8) in (0x1A, 0x1B)
                 and t.read(B.SPRITES + k * 0x38 + 0x25, 8) == 0x1B]
            hp = t.read(B.SOMA_HP, 16) if not samus else t.read(EQ, 16)
            sig = (bool(g), hp, t.read(B.F_POSE, 8))
            if sig != grab_last:
                log(out, {"f": i, "grabbed": g, "hp": hp, "pose": "%02X" % sig[2], "me": B.pos(t),
                          "inv": t.read(0x03001249, 8)})
                grab_last = sig
        for p in pend:
            s = next((s for s in ws if s["i"] == p["i"]), None)
            p["isft_next"] = s and s["isft"]
            log(out, p)
        pend = []
        for s in ws:
            k = s["i"]
            o = prev.get(k)
            if o is None or o["hp"] != s["hp"] or o["pose"] != s["pose"] or (o["pr"] ^ s["pr"]) & 0x40 \
                    or (o["st"] ^ s["st"]) & 0x8000:
                rec = {"f": i, "i": k, "id": "%02X%s" % (s["id"], "s" if s["sec"] else ""), "slot0": s["slot0"],
                       "hp": s["hp"], "pose": "%02X" % s["pose"], "pr": "%02X" % s["pr"], "st": "%04X" % s["st"],
                       "isft": s["isft"], "xy": [s["x"], s["y"]], "me": B.pos(t),
                       "boss_hits": t.read(B.BOSS + 8, 16)}
                if o is not None and s["hp"] < o["hp"]:
                    rec["took"] = o["hp"] - s["hp"]
                    pend.append(rec)
                else:
                    log(out, rec)
            prev[k] = s
        if hpset:
            for s in ws:
                if s["hp"] > int(hpset) and s["hp"] < 0x8000 and not s["pr"] & 0x40 and not s["st"] & 0x8000 \
                        and s["id"] != 0x48:
                    t.write(B.SPRITES + s["i"] * 0x38 + 0x14, 16, int(hpset))
        if i % 300 == 0:
            log(out, {"f": i, "at": B.pos(t), "pose": "%02X" % t.read(B.F_POSE, 8), "ev": t.read(EVENT, 8),
                      "spr": r4.spr_line(t)})
        tg = [s for s in ws if not s["st"] & 0x8004 and not s["pr"] & 0x40 and s["hp"] > 0]
        x, y = B.pos(t)
        boxes = {s["i"]: box(t, s) for s in tg}
        tg.sort(key=lambda s: abs((boxes[s["i"]][0] + boxes[s["i"]][1]) // 2 - x) + abs(boxes[s["i"]][3] - y))
        kk = []
        right = bool(t.read(B.F_DIR, 16) & 0x10)
        grounded = samus or t.read(0x03006002, 8)
        if jump_t >= 0:                     # a jump and the double jump, B at the top of each
            jump_t += 1
            kk += ["A"] if jump_t < 14 or 18 <= jump_t < 34 else []
            kk += ["B"] if jump_t in (12, 13, 30, 31) else []
            if jump_t > 36 and grounded:
                jump_t = -1
        elif tg:
            g = tg[0]
            l, r, tp, bt = boxes[g["i"]]
            cx = (l + r) // 2
            want = cx - 40 if x < cx else cx + 40     # stand a little to one side, facing it
            if abs(want - x) > 24 and not (samus and abs(cx - x) < 96):
                kk.append("RIGHT" if want > x else "LEFT")
            elif (cx > x) != right and abs(cx - x) > 8:
                kk.append("RIGHT" if cx > x else "LEFT")
            elif mode == "swing":
                kk += ["B"] if i % 12 < 3 else []
            elif mode == "jswing" and grounded:
                jump_t = 0
                kk.append("A")
            elif mode == "spear":
                kk += ["UP+B"] if not held and B.aim(t, g, None, right) is not None else []
            elif mode == "missile":
                kk += ["UP", "R"] + (["B"] if i % 20 < 2 else []) if tp < y - 160 else ["R"] + (
                    ["B"] if i % 20 < 2 else [])
            elif mode == "beam":
                kk += (["UP"] if tp < y - 160 else []) + (["B"] if i % 8 < 2 else [])
            elif mode == "charge":
                kk += (["UP"] if tp < y - 160 else []) + (["B"] if i % 70 < 62 else [])
        held = "UP+B" in kk
        t.keys("+".join(kk) or "none")
        t.run(1)
        if not ws and i > 200:
            log(out, {"f": i, "gone": r4.spr_line(t)})
            break
    t.keys("none")
    log(out, {"end": i, "at": B.pos(t), "ev": t.read(EVENT, 8), "hp": t.read(B.SOMA_HP, 16),
              "en": t.read(EQ, 16), "spr": r4.spr_line(t)})
    t.shot(os.path.join(out, "end.png"))


POSE_LOCK = 0x03001243          # mf gPoseLock (linker.ld)
OMEGA, SAX_OMEGA, ICE_X = 0xC3, 0xC9, 0x4D


def omega(t, out, frames="6000", mode="swing", every="0"):
    """Main Deck room 63 (door 145). Phase A (gEventCounter below 0x6B, Ice Beam recovered): walk right to the Omega
    and let it swipe (her energy, his HP left alone); when the X it leaves (0x4D) waits, walk under it and jump. Phase
    B: attack the Omega (mode swing/jswing for him; beam/charge/missile for her) with HP or energy refilled. A line
    on every change of the event, the pose lock, Fusion's pose, the Omega's pose, health or immunity, and the
    SA-X's and the X's presence."""
    r = B.warp(t, 0, 145)
    log = r4.log
    log(out, {"room": r, "at": B.pos(t), "ev": t.read(EVENT, 8)})
    samus = os.environ.get("HERO") == "samus"
    if not samus:
        t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | 4)
    last, jump_t, hits = None, -1, []
    prev_hp = prev = None
    for i in range(int(frames)):
        ev = t.read(EVENT, 8)
        sp = B.sprites(t)
        om = next((s for s in sp if s["id"] == OMEGA and not s["sec"]), None)
        sx = next((s for s in sp if s["id"] == SAX_OMEGA and not s["sec"]), None)
        ix = next((s for s in sp if s["id"] == ICE_X and not s["sec"]), None)
        st = (ev, t.read(POSE_LOCK, 8), t.read(B.F_POSE, 8), om and om["pose"], om and om["pr"] & 0x40,
              bool(sx), ix and ix["pose"])
        hp = t.read(B.SOMA_HP, 16) if not samus else t.read(EQ, 16)
        if st != last or (int(every) and i % int(every) == 0) or (prev_hp is not None and hp != prev_hp):
            rec = {"f": i, "ev": "%02X" % ev, "lock": "%02X" % st[1], "pose": "%02X" % st[2], "me": B.pos(t),
                   "hp" if not samus else "en": hp, "omega": om and [om["pose"], om["hp"], "%02X" % om["pr"],
                                                                      "%04X" % om["st"], om["isft"], om["x"], om["y"]],
                   "sax": sx and [sx["pose"], sx["x"], sx["y"]], "x": ix and [ix["pose"], ix["x"], ix["y"]],
                   "en_f": t.read(EQ, 16)}
            log(out, rec)
            last = st
        prev_hp = hp
        if om and prev and om["hp"] < prev:
            hits.append((i, prev - om["hp"]))
        prev = om and om["hp"]
        phase_b = ev >= 0x6B
        if phase_b:
            if samus:
                t.write(EQ, 16, 999)
            else:
                t.write(B.SOMA_HP, 16, 9999)
        x, y = B.pos(t)
        right = bool(t.read(B.F_DIR, 16) & 0x10)
        kk = []
        if jump_t >= 0:
            jump_t += 1
            kk += ["A"] if jump_t < 14 or 18 <= jump_t < 34 else []
            if jump_t in (12, 13, 30, 31) and phase_b:
                kk.append("B")
            if ix:
                kk.append("RIGHT" if ix["x"] > x + 8 else "LEFT" if ix["x"] < x - 8 else "")
            if jump_t > 40:
                jump_t = -1
        elif ix and ix["pose"] == 0x5E:                     # the X waits: under it, a jump
            if abs(ix["x"] - x) > 12:
                kk.append("RIGHT" if ix["x"] > x else "LEFT")
            else:
                jump_t = 0
                kk.append("A")
        elif om and not phase_b:
            husk = next((s for s in sp if s["id"] == 0x4C and not s["sec"]), None)
            if husk and husk["pose"] == 1 and husk["x"] - x > 200:
                kk.append("RIGHT")                          # to the husk (mf OmegaMetroidHuskWaitingForSamus)
            elif husk and husk["pose"] == 2 and x > husk["x"] - 700:
                kk.append("LEFT")                           # back 10 blocks: the Omega comes out
            elif om["pose"] not in (0x37,) and om["x"] - x > 260 and t.read(B.F_POSE, 8) != 0x3F:
                kk.append("RIGHT")
        elif om and phase_b:
            if (om["x"] > x) != right:
                kk.append("RIGHT" if om["x"] > x else "LEFT")
            elif abs(om["x"] - x) > 200:
                kk.append("RIGHT" if om["x"] > x else "LEFT")
            elif mode == "swing":
                kk += ["B"] if i % 12 < 3 else []
            elif mode == "jswing":
                jump_t = 0
                kk.append("A")
            elif mode == "beam":
                kk += ["B"] if i % 8 < 2 else []
            elif mode == "missile":
                kk += ["R"] + (["B"] if i % 20 < 2 else [])
        kk = [k for k in kk if k]
        t.keys("+".join(kk) or "none")
        t.run(1)
        if om is None and i > 300 and phase_b:
            break
    t.keys("none")
    log(out, {"end": i, "me": B.pos(t), "ev": "%02X" % t.read(EVENT, 8), "hits": hits[:40], "n_hits": len(hits),
              "sum": sum(h[1] for h in hits), "spr": r4.spr_line(t)})
    t.shot(os.path.join(out, "end.png"))


def event(t, out, n, *rest):
    """gEventCounter set to n, then the scenario named in rest (fight BOSS ... or look ...)."""
    t.write(EVENT, 8, int(n, 0))
    SCEN[rest[0]](t, out, *rest[1:])


SLOWED = 0x03001330             # mf gSamusPhysics.slowed (linker.ld): 0x80 while Nightmare's gravity is on


def gravity(t, out, mode="poke"):
    """Nightmare's room: his or her walk and jump with Nightmare's gravity off, then on. mode poke: gSamusPhysics.slowed
    written (0, then 0x80) while Nightmare rises, its generator running (mf NightmarePartGenerator ends every frame
    with NightmareReduceSamusXVelocity while the flag is 0x80); mode fight: the flag left to Nightmare, the generator's
    health set under 4/5 once it opens (its own start). Each state: to the floor's left end, still 30 frames, RIGHT 70
    frames (x every frame), still 30, A held 45 frames (y every frame) until he or she lands (150 at most)."""
    log = r4.log
    r = B.warp(t, 5, 58)
    log(out, {"room": r, "at": B.pos(t)})
    samus = os.environ.get("HERO") == "samus"
    if not samus:
        t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) & ~4)    # no double jump: one jump measured

    def refill():
        if samus:
            t.write(EQ, 16, 999)
        else:
            t.write(B.SOMA_HP, 16, 9999)

    def run_keys(keys, n):
        t.keys(keys)
        for _ in range(n):
            refill()
            t.run(1)
        t.keys("none")

    run_keys("RIGHT", 60)
    if mode == "early":             # the generator's health under 4/5 while Nightmare rises: does its own start come?
        for i in range(400):
            g = B.find(t, B.NM_PART, True, slot0=B.NM_GEN)
            n = B.find(t, B.NIGHTMARE)
            if i == 0 and g:
                t.write(B.SPRITES + g["i"] * 0x38 + 0x14, 16, 470)
            if i % 20 == 0 or t.read(SLOWED, 8):
                log(out, {"f": i, "slowed": t.read(SLOWED, 8), "gen": g and [g["pose"], g["hp"], "%04X" % g["st"]],
                          "nm": n and [n["pose"], n["x"], n["y"]], "me": B.pos(t)})
            if t.read(SLOWED, 8):
                break
            run_keys("none", 1)
        mode = "fight"
    if mode == "fight":
        for i in range(0, 1500, 10):
            n = B.find(t, B.NIGHTMARE)
            if n and n["pose"] == 0x3A:
                break
            run_keys("none", 10)
        g = B.find(t, B.NM_PART, True, slot0=B.NM_GEN)
        log(out, {"rose": B.find(t, B.NIGHTMARE), "gen": g})
    for state in ("off", "on"):
        if mode == "poke":
            t.write(SLOWED, 8, 0x80 if state == "on" else 0)
        elif state == "on":
            g = B.find(t, B.NM_PART, True, slot0=B.NM_GEN)
            if g:
                t.write(B.SPRITES + g["i"] * 0x38 + 0x14, 16, 470)
            for _ in range(120):
                if t.read(SLOWED, 8) == 0x80:
                    break
                run_keys("none", 1)
        for _ in range(300):
            if B.pos(t)[0] <= 320:
                break
            run_keys("LEFT", 1)
        run_keys("none", 30)
        x0, y0 = B.pos(t)
        xs = []
        fc0 = t.read(0x03000002, 16)    # mf gFrameCounter16Bit: the game loop's count (agbmain.c)
        t.keys("RIGHT")
        for _ in range(70):
            refill()
            t.run(1)
            xs.append(B.pos(t)[0])
        t.keys("none")
        sp = [b - a for a, b in zip([x0] + xs, xs)]
        lag = 70 - ((t.read(0x03000002, 16) - fc0) & 0xFFFF)
        run_keys("none", 30)
        x1, y1 = B.pos(t)
        ys = []
        t.keys("A")
        for i in range(150):
            if i == 45:
                t.keys("none")
            refill()
            t.run(1)
            ys.append(B.pos(t)[1])
            if i > 5 and ys[-1] == y1 and ys[-2] == y1:
                break
        t.keys("none")
        dy = [a - b for a, b in zip([y1] + ys, ys)]
        top = min(ys)
        log(out, {"state": state, "slowed": t.read(SLOWED, 8), "lag70": lag, "x0": x0, "dx": sp, "max_dx": max(sp),
                  "first_max": sp.index(max(sp)) + 1, "dist70": xs[-1] - x0, "y1": y1, "dy": dy,
                  "height": y1 - top, "apex_f": ys.index(top) + 1, "air": len(ys) - 2,
                  "fall_max": -min(dy), "rise_max": max(dy)})
    t.shot(os.path.join(out, "end.png"))


PROF = 0x030067F0               # soma.c / soma_gfx.c SOMA_PROF (test images only): scanlines, see lag() below
FC16 = 0x03000002               # mf gFrameCounter16Bit: one a game-loop pass
END = 0x03006D70                # life.c soma_low_health under SOMA_PROF: the line the in-game frame's work ended on
LAG_SCRIPT = "still:none:90,left:LEFT:60,right:RIGHT:60,swing:B/12:120,jump:A/40:80"


def lag_place(t, place):
    """Into the place: serris (Sector 4 room 42, on the third platform: Serris comes), nettori (Sector 2 room 22, on
    the pillar before it), nightmare (Sector 5 room 20, Nightmare up), or room:AREA/DOOR (any room by its door)."""
    samus = os.environ.get("HERO") == "samus"
    if place == "serris":
        r = B.warp(t, 4, 26)
        B.hold(t, "LEFT", 10)
        B.to_x(t, 2208)
        for i in range(300):
            t.run(1)
            z = B.find(t, B.SERRIS)
            if z and z["pose"] not in (0x55, 0x56):
                break
    elif place == "nettori":
        r = B.warp(t, 2, 51)
        B.hold(t, "RIGHT", 40)
        t.run(60)
        t.write(B.F_X, 16, B.NETTORI_PILLAR[0])
        t.write(B.F_Y, 16, B.NETTORI_PILLAR[1])
        t.run(30)
    elif place == "nightmare":
        r = B.warp(t, 5, 58)
        B.hold(t, "RIGHT", 60)
        for i in range(0, 1500, 10):
            n = B.find(t, B.NIGHTMARE)
            if n and n["pose"] == 0x3A:
                break
            t.run(10)
    else:
        a, d = place.split(":")[1].split("/")
        r = B.warp(t, int(a), int(d))
        t.run(30)
    if not samus:
        t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | 4)
    return r


def lag(t, out, place, script=LAG_SCRIPT):
    """Lag and cost in a place. SCRIPT: NAME:KEYS:FRAMES stretches; KEYS may be K/N (K pressed 3 frames in N). Per
    stretch: lag frames (emulator frames over Fusion's game-loop passes), and with DEFINES=SOMA_PROF the scanlines of
    his update (+0), its swing (+2) and souls' step (+4), his drawing (+6), the update's marks (+8..+0xD: lines from its
    start to each PROF_MARK, 0-5), or Samus's own steps while she is the hero (+8 velocity/position, +9 collisions);
    his tile copy's most (+0xE), live sprites. His HP or her energy kept full."""
    samus = os.environ.get("HERO") == "samus"
    r = lag_place(t, place)
    import hashlib
    hud = bytes(t.mem(0x06010000 + 0x50 * 32, 0x2A * 32))      # OBJ tiles 0x50-0x79: his HUD's (labels, HP, MP)
    r4.log(out, {"place": place, "room": r, "at": B.pos(t), "spr": r4.spr_line(t),
                 "hud_tiles_sha1": hashlib.sha1(hud).hexdigest(),
                 "label_tiles_sha1": hashlib.sha1(hud[:3 * 32] + hud[8 * 32:10 * 32]).hexdigest()})
    t.shot(os.path.join(out, "start.png"))
    t.write(PROF, 32, 0)
    t.write(PROF + 4, 32, 0)
    t.write(PROF + 8, 32, 0)
    t.write(PROF + 12, 32, 0)
    total = {"frames": 0, "lag": 0}
    for st in script.split(","):
        name, keys, n = st.split(":")
        n = int(n)
        k, _, every = keys.partition("/")
        fc0 = t.read(FC16, 16)
        rows, nspr = [], []
        for i in range(n):
            if samus:
                t.write(EQ, 16, 999)
            else:
                t.write(B.SOMA_HP, 16, 9999)
                if t.read(B.SOMA_MP, 16) < 20:
                    t.write(B.SOMA_MP, 16, 80)
            kk = k if not every else (k if i % int(every) < 3 else "none")
            t.keys(kk)
            f0 = t.read(FC16, 16)
            t.run(1)
            if t.read(FC16, 16) != f0:
                rows.append(list(t.mem(PROF, 16)) + list(t.mem(END, 16)))
            m = bytes(t.mem(B.SPRITES, 24 * 0x38))
            nspr.append(sum(1 for q in range(24) if m[q * 0x38] & 1))
        t.keys("none")
        lagged = n - ((t.read(FC16, 16) - fc0) & 0xFFFF)
        cols = {"upd": 0, "swing": 2, "souls": 4, "draw": 6, "m0": 8, "m1": 9, "m2": 10, "m3": 11, "m4": 12,
                "m5": 13}
        stat = {c: [round(sum(rw[j] for rw in rows) / max(1, len(rows)), 1), max([rw[j] for rw in rows] or [0])]
                for c, j in cols.items()}
        ends = [rw[16] for rw in rows if rw[16] < 160]     # the frame's work ended on line E: 160 - E lines to spare
        spare = sorted(160 - e for e in ends)
        stat["spare"] = [round(sum(spare) / max(1, len(spare)), 1), spare[0] if spare else None]

        def seg(a, b):          # lines from stamp a to stamp b, mod a frame (228 lines)
            v = [(rw_b - rw_a) % 228 for rw_a, rw_b in ((a(rw), b(rw)) for rw in rows if rw[16] < 160)]
            return [round(sum(v) / max(1, len(v)), 1), max(v or [0])]
        up0 = lambda rw: rw[15]                     # his (or her) update begins
        up1 = lambda rw: (rw[15] + rw[0]) % 228     # and ends
        stat["seg"] = {"to_update": seg(lambda rw: 160, up0), "update": seg(up0, up1),
                       "sprites_scroll": seg(up1, lambda rw: rw[19]), "gfx_proj": seg(lambda rw: rw[19], lambda rw: rw[18]),
                       "hud": seg(lambda rw: rw[18], lambda rw: rw[24]),
                       "hud_gfx": seg(lambda rw: rw[18], lambda rw: rw[21] if rw[21] else rw[24]),
                       "hud_labels": seg(lambda rw: rw[21], lambda rw: rw[22]),
                       "hud_hp": seg(lambda rw: rw[22], lambda rw: rw[23]),
                       "hud_mp_oam": seg(lambda rw: rw[23], lambda rw: rw[24]),
                       "particles_spritedraw": seg(lambda rw: rw[24], lambda rw: rw[20]),
                       "herodraw": seg(lambda rw: rw[20], lambda rw: (rw[20] + rw[6]) % 228),
                       "after": seg(lambda rw: (rw[20] + rw[6]) % 228, lambda rw: rw[16])}
        rec = {"stretch": name, "frames": n, "lag": lagged, "sprites": [min(nspr), max(nspr)],
               "tilecopy_most": t.read(PROF + 14, 8), "mean_most": stat}
        r4.log(out, rec)
        total["frames"] += n
        total["lag"] += lagged
    r4.log(out, {"total": total, "at": B.pos(t)})
    t.shot(os.path.join(out, "end.png"))


def sweep(t, out, area, doors, script="still:none:30,left:LEFT:60,right:RIGHT:60"):
    """Room after room (area, doors comma-separated: each warp enters the room that owns the door): 30 frames to settle,
    then SCRIPT; per room the lag frames (emulator frames over game-loop passes), the frame's spare lines (SOMA_PROF:
    160 less the line the in-game work ended on; mean and least) and his HUD's lines."""
    samus = os.environ.get("HERO") == "samus"
    for door in doors.split(","):
        r = B.warp(t, int(area), int(door))
        t.run(30)
        fc0, n, rows = t.read(FC16, 16), 0, []
        for st in script.split(","):
            name, k, m = st.split(":")
            t.keys(k)
            for i in range(int(m)):
                if samus:
                    t.write(EQ, 16, 999)
                else:
                    t.write(B.SOMA_HP, 16, 9999)
                f0 = t.read(FC16, 16)
                t.run(1)
                n += 1
                if t.read(FC16, 16) != f0:
                    e = t.mem(END, 16)
                    rows.append((e[0], (e[8] - e[2]) % 228))
            t.keys("none")
        lagged = n - ((t.read(FC16, 16) - fc0) & 0xFFFF)
        sp = sorted(160 - e for e, _ in rows if e < 160)
        hud = [h for _, h in rows if h is not None]
        r4.log(out, {"door": int(door), "room": r, "frames": n, "lag": lagged,
                     "spare": [round(sum(sp) / max(1, len(sp)), 1), sp[0] if sp else None],
                     "hud": round(sum(hud) / max(1, len(hud)), 1) if hud else None,
                     "sprites": sum(1 for q in range(24) if t.read(B.SPRITES + q * 0x38, 16) & 1)})


SCEN = {"look": r4.look, "keys": r4.keys, "fight": fight, "event": event, "omega": omega, "gravity": gravity,
        "lag": lag, "sweep": sweep}


def main():
    tag, scen, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-bosses"))      # not build/test, where a suite may run
    out = os.path.join(C.out_root(), "r5-" + tag)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "log.jsonl")):
        os.remove(os.path.join(out, "log.jsonl"))
    defines = [d for d in os.environ.get("DEFINES", "").split(",") if d]
    os.environ.setdefault("IMAGE", "r5" + ("-" + os.environ["BASE"] if os.environ.get("BASE") else "")
                          + ("-" + "-".join(defines) if defines else ""))
    img, _ = drive.build(tag, defines or None)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=int(os.environ.get("TIMEOUT", "150")))
    P = []
    p = AP.Play(t, P)
    try:
        r4.log(out, {"station": r4.to_station(t, p, P), "at": B.pos(t)})
        SCEN[scen](t, out, *args)
    finally:
        t.close()


if __name__ == "__main__":
    main()
