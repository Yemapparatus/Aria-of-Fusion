#!/usr/bin/env python3
"""Lane B of Soma's round 4 (docs/design/m8-soma-bosses.md 9): Yakuza, Nettori, the Core-X's X with Soma. Probes in
the playtest image as `make samus-mode` builds it (Soma's pickups too), one tracer session each from a blank chip: New
as SOMA (or SAMUS with HERO=samus), the station, then a scenario. Writes build/soma-bosses/r4-<tag>/.

    python3 tools/spikes/soma-bosses/r4.py TAG SCENARIO [ARG ...]

Environment: IMAGE=NAME reuses build/soma-bosses/images/NAME (built once if missing); DEFINES=A,B builds with those
C defines (a separate image name is then wise); HERO=samus starts as Samus; WEAPON=n equips Aria's weapon n in the
castle before the trip; WALK=1 has the nettori scenario hop the pillars (the Samus Eater pits hold him: m8-soma-bosses.md
9.4) instead of putting him on the last.

Scenarios: look AREA DOOR [FRAMES EVERY]; keys STEP...; yakuza [FRAMES MODE HPSET] (with HPSET, Yakuza's health set at
its open mouth and its second phase's path logged); nettori [FRAMES MODE HPSET]; samus yakuza|nettori [FRAMES BEAMS]
(HERO=samus: her missiles); corex [FRAMES EVERY] (the Charge Core-X: the X its shell sends out); grab [MODE EVERY
FRAMES] (Yakuza's grab, m8-soma-bosses.md 9.10: mode none, wiggle or hold; rows.json every frame held).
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
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as SM  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
from emu_checks import soma_walker as WK  # noqa: E402
import sram_trace as T  # noqa: E402

os.environ.setdefault("PICKUPS", "soma")
import drive  # noqa: E402


def to_station(t, p, P):
    if os.environ.get("HERO") == "samus":
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 0, P, "New as SAMUS")
        return SM.release(t)
    want = []
    w = os.environ.get("WEAPON")
    B.to_station(t, p, P, lambda c, m, *a: want.append(m % a if a else m) if not c else None,
                 weapon=int(w, 0) if w else None)
    return want


def room_map(t, out, name):
    rm = WK.Room(t)
    with open(os.path.join(out, name + ".txt"), "w") as f:
        f.write("room %d/%d %d x %d\n" % (rm.a, rm.r, rm.w, rm.h))
        f.write("\n".join(rm.draw()) + "\n")
        f.write(json.dumps(rm.doors) + "\n")
    return rm


def log(out, rec):
    with open(os.path.join(out, "log.jsonl"), "a") as f:
        f.write(json.dumps(rec, default=str) + "\n")
    print(json.dumps(rec, default=str)[:600])


def spr_line(t):
    return [(s["i"], "%02X%s" % (s["id"], "s" if s["sec"] else ""), "p%02X" % s["pose"], s["x"], s["y"], s["hp"],
             "st%04X" % s["st"], "pr%02X" % s["pr"], "i%d" % s["isft"]) for s in B.sprites(t)]


# ---------------------------------------------------------------- scenarios

def look(t, out, area, door, frames="600", every="60"):
    """Warp in through a door; the room's map; then frames of nothing, a sprite line every `every`."""
    r = B.warp(t, int(area), int(door))
    log(out, {"room": r, "at": B.pos(t)})
    room_map(t, out, "map")
    t.shot(os.path.join(out, "0.png"))
    for i in range(int(frames)):
        t.run(1)
        if i % int(every) == 0:
            log(out, {"f": i, "at": B.pos(t), "pose": "%02X" % t.read(B.F_POSE, 8), "spr": spr_line(t)})
    t.shot(os.path.join(out, "1.png"))


def keys(t, out, *steps):
    """K:N steps (as drive.py) after nothing; a sprite line after each; shot:NAME; warp:A/D; poke:X,Y;
    w:ADDR=V/B; hp (his HP 9999); dj (Malphas's double jump)."""
    for st in steps:
        k, _, v = st.partition(":")
        if k == "warp":
            a, d = v.split("/")
            log(out, {"warp": B.warp(t, int(a), int(d)), "at": B.pos(t)})
            room_map(t, out, "map-%s-%s" % (a, d))
            continue
        if k == "shot":
            t.shot(os.path.join(out, v + ".png"))
            continue
        if k == "poke":
            x, y = v.split(",")
            t.write(B.F_X, 16, int(x))
            t.write(B.F_Y, 16, int(y))
            continue
        if k == "w":
            a, _, vb = v.partition("=")
            val, _, bits = vb.partition("/")
            t.write(int(a, 0), int(bits or 8), int(val, 0))
            continue
        if k == "hp":
            t.write(B.SOMA_HP, 16, 9999)
            continue
        if k == "dj":
            t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | 4)
            continue
        if k == "to":
            B.to_x(t, int(v))
        elif k == "watch":
            n, _, ev = v.partition("/")
            for i in range(int(n)):
                t.run(1)
                if i % int(ev or 30) == 0:
                    log(out, {"f": t.frame(), "at": B.pos(t), "hp": t.read(B.SOMA_HP, 16), "spr": spr_line(t)})
            continue
        else:
            B.hold(t, k, int(v))
        log(out, {"step": st, "at": B.pos(t), "pose": "%02X" % t.read(B.F_POSE, 8), "hp": t.read(B.SOMA_HP, 16),
                  "spr": spr_line(t)})


YAKUZA, YAKUZA_PART, YAKUZA_SPIT = 0x51, 0x64, 0x7E
Y_WINDOW = (0x31, 0x32, 0x1B, 0x1C)       # mf yakuza.c: opening its mouth, opened (not immune until 0x1D)
Y_FLOOR = (128, 1088)                       # room 0/86's floor: blocks 2-16, row 31 (feet at y 1983)


def yakuza(t, out, frames="6000", mode="jump", hpset=""):
    """Down from door 3 to the arena's floor; HP 9999, the double jump; Yakuza comes. The bot: while Yakuza opens its
    mouth (Y_WINDOW) get under it and (mode jump) jump, the double jump at the top, and swing (B) or (mode spear)
    throw at the top; else keep 3 blocks from it. A line on every change of Yakuza's health, pose or phase."""
    B.warp(t, 0, 3)
    t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | 4)
    B.hold(t, "LEFT", 150)
    t.write(B.SOMA_HP, 16, 9999)
    room_map(t, out, "map")
    last, lastpose, top, hits = None, None, 9999, []
    jump_t, cross, cross_r = -1, 0, False
    for i in range(int(frames)):
        y = B.find(t, YAKUZA)
        if y is None:
            log(out, {"f": i, "gone": spr_line(t)})
            break
        if hpset and y["pose"] == 0x32 and y["hp"] > int(hpset):
            t.write(B.SPRITES + y["i"] * 0x38 + 0x14, 16, int(hpset))
        if y["pose"] == 0x24:
            p2 = []
            for k in range(400):
                y = B.find(t, YAKUZA)
                if k % 3 == 0:
                    p2.append((k, y["x"], y["y"], "%02X" % y["pr"], "%04X" % y["st"], y["isft"], B.pos(t)))
                t.keys("none")
                t.run(1)
            log(out, {"phase2": p2})
            break
        if y["hp"] != last or y["pose"] != lastpose:
            log(out, {"f": i, "hp": y["hp"], "pose": "%02X" % y["pose"], "pr": "%02X" % y["pr"], "isft": y["isft"],
                      "st": "%04X" % y["st"], "y": [y["x"], y["y"]], "me": B.pos(t), "top": top,
                      "W": "%d/%d" % (t.read(0x03006066, 16), t.read(B.BOSS + 8, 16))})
            if last is not None and y["hp"] < last:
                hits.append(last - y["hp"])
            last, lastpose = y["hp"], y["pose"]
        x, my = B.pos(t)
        top = min(top, my)
        kk = []
        win = y["pose"] in Y_WINDOW and not y["pr"] & 0x40
        if jump_t >= 0:
            jump_t += 1
            if abs(y["x"] - x) > 16:
                kk.append("RIGHT" if y["x"] > x else "LEFT")
            if jump_t < 14 or 18 <= jump_t < 34:
                kk.append("A")
            if mode == "jump" and jump_t in (20, 21, 22, 23, 24):
                kk.append("B")
            if mode == "spear" and jump_t in (30, 31):
                kk.append("UP+B")
            if jump_t > 30 and t.read(0x03006002, 8):
                jump_t = -1
        elif win or y["pose"] == 0x24:
            if abs(y["x"] - x) > 16:
                kk.append("RIGHT" if y["x"] > x else "LEFT")
            elif t.read(0x03006002, 8):
                jump_t = 0
                kk.append("A")
        elif cross:
            cross -= 1
            kk.append("RIGHT" if cross_r else "LEFT")
        elif abs(y["x"] - x) < 192:
            if x < Y_FLOOR[0] + 96 or x > Y_FLOOR[1] - 96:
                cross, cross_r = 90, x < 600            # cornered: under it to the other side
            else:
                kk.append("LEFT" if y["x"] > x else "RIGHT")
        t.keys("+".join(kk) or "none")
        t.run(1)
        if i % 600 == 0:
            t.shot(os.path.join(out, "f%05d.png" % i))
    t.keys("none")
    log(out, {"hits": hits, "top": top, "me_hp": t.read(B.SOMA_HP, 16), "dropped": t.read(0x0300603A, 8),
              "lastdrop": "%02X" % t.read(0x0300603B, 8), "spr": spr_line(t)})


NETTORI = 0x54


def hop(t, x0, lo, hi):
    """From x0 a jump, the double jump at its top, steered to land between lo and hi (Nettori's pillars)."""
    if x0 is not None:
        B.to_x(t, x0)
    for i in range(160):
        x = B.pos(t)[0]
        d = "RIGHT" if x < lo else ("LEFT" if x > hi else None)
        a = i < 14 or 18 <= i < 34
        t.keys("+".join(([d] if d else []) + (["A"] if a else [])) or "none")
        t.run(1)
        if i > 20 and t.read(0x03006002, 8):
            break
    t.keys("none")
    t.run(4)


def to_front(t, tries=12):
    """Pillar to pillar (hops, the double jump) until he stands on the one before Nettori (blocks 15-16, feet y
    1279); out of a pit the same way (a spore's hit may knock him back). The hops taken, or None."""
    for k in range(tries):
        x, y = B.pos(t)
        if 15 * 64 <= x <= 17 * 64 - 24 and y == 1279 and t.read(0x03006002, 8):
            return k
        t.run(20)
        if x < 10 * 64 - 8 or (x < 12 * 64 and y > 1151):
            hop(t, None, 10 * 64 + 24, 12 * 64 - 24)
        else:
            hop(t, None, 15 * 64 + 24, 17 * 64 - 30)
    return None


def nettori(t, out, frames="3000", mode="swing", hpset=""):
    """In through door 51, down the shaft onto the first pillar, over the pits to the pillar before Nettori (blocks
    15-16); HP 9999; then (mode swing) face it and swing, B 3 frames in 12, or (spear) throw, or (both)."""
    B.warp(t, 2, 51)
    t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | 4)
    t.write(B.SOMA_HP, 16, 9999)
    B.hold(t, "RIGHT", 40)
    t.run(60)
    if os.environ.get("WALK"):
        log(out, {"pillar1": B.pos(t), "front": to_front(t)})
    else:
        t.write(B.F_X, 16, 1010)
        t.write(B.F_Y, 16, 1279)
        t.run(30)
    log(out, {"at": B.pos(t)})
    n = B.find(t, NETTORI)
    if hpset and n:
        t.write(B.SPRITES + n["i"] * 0x38 + 0x14, 16, int(hpset))
    last, hits = None, []
    me = {"hp": None}
    for i in range(int(frames)):
        n = B.find(t, NETTORI)
        B.soma_hits(t, me)
        if n is None or n["hp"] == 0:
            log(out, {"f": i, "dead": spr_line(t)})
            break
        if n["hp"] != last:
            log(out, {"f": i, "hp": n["hp"], "isft": n["isft"], "pr": "%02X" % n["pr"], "me": B.pos(t),
                      "W": "%d/%d" % (t.read(0x03006066, 16), t.read(B.BOSS + 8, 16))})
            if last is not None and n["hp"] < last:
                hits.append(last - n["hp"])
            last = n["hp"]
        x = t.read(B.F_X, 16)
        right = bool(t.read(B.F_DIR, 16) & 0x10)
        if t.read(B.SOMA_MP, 16) < 12:
            t.write(B.SOMA_MP, 16, 80)
        if not right:
            kk = "RIGHT"
        elif x < 15 * 64 + 16:
            kk = "RIGHT"
        elif mode == "swing" or (mode == "both" and i % 120 < 60):
            kk = "B" if i % 12 < 3 else "none"
        else:
            kk = "UP+B" if i % 24 < 2 else "none"
        t.keys(kk)
        t.run(1)
        if i % 600 == 0:
            t.shot(os.path.join(out, "f%05d.png" % i))
    t.keys("none")
    log(out, {"hits": hits, "me_falls": me.get("falls", [])[:40], "me_hp": t.read(B.SOMA_HP, 16),
              "spr": spr_line(t)})


def samus(t, out, boss, frames="2400", beams="0"):
    """HERO=samus: Fusion's own fight, for comparison. Yakuza (0/86, door 3: down to the floor; under the open mouth,
    UP held, a missile every 20 frames) or Nettori (2/22, door 51, put on the pillar before it: a missile every 20
    frames, facing it). Her energy kept at 999; 99 missiles (normal only; beamStatus = beams). Each fall of the
    boss's health with its stun timer the frame after."""
    eq = 0x03001310
    if boss == "yakuza":
        B.warp(t, 0, 3)
        B.hold(t, "LEFT", 150)
        sid = YAKUZA
    else:
        B.warp(t, 2, 51)
        B.hold(t, "RIGHT", 40)
        t.run(60)
        t.write(B.F_X, 16, 1010)
        t.write(B.F_Y, 16, 1279)
        t.run(30)
        sid = NETTORI
    t.write(eq + 4, 16, 99)
    t.write(eq + 6, 16, 99)
    t.write(eq + 0xA, 8, int(beams, 0))
    t.write(eq + 0xB, 8, t.read(eq + 0xB, 8) | 1)
    last, steps = None, []
    for i in range(int(frames)):
        t.write(eq, 16, 999)
        y = B.find(t, sid)
        if y is None or y["hp"] == 0:
            log(out, {"f": i, "dead": spr_line(t)})
            break
        if last is not None and y["hp"] < last:
            t.run(1)
            y2 = B.find(t, sid) or y
            steps.append([last - y["hp"], y2["isft"], "%02X" % y["pose"]])
            log(out, {"f": i, "hp": y["hp"], "isft_next": y2["isft"], "pose": "%02X" % y["pose"], "me": B.pos(t)})
        last = y["hp"]
        x = B.pos(t)[0]
        kk = []
        if boss == "yakuza":
            win = y["pose"] in Y_WINDOW and not y["pr"] & 0x40
            if abs(y["x"] - x) > 24:
                kk.append("RIGHT" if y["x"] > x else "LEFT")
            elif win:
                kk += ["UP", "R"] + (["B"] if i % 20 < 2 else [])
        else:
            kk += ["R"] + (["B"] if i % 20 < 2 else [])
            if not t.read(B.F_DIR, 16) & 0x10:
                kk = ["RIGHT"]
        t.keys("+".join(kk) or "none")
        t.run(1)
    t.keys("none")
    log(out, {"steps": steps, "missiles": t.read(eq + 4, 16), "spr": spr_line(t)})


XP = 0x32                                   # mf PSPRITE_X_PARASITE_CORE_X_OR_PARASITE


def corex(t, out, frames="900", every="6"):
    """The Charge Core-X (1/40, door 82): to the statue, its fake ball broken (his swing or her beam), the Core-X
    forms; then (B every `every` frames, facing the shell) for `frames`: every new X parasite (0x32) with its
    primary slot and the shell's stun timer the frame before. HERO=samus fires her beam."""
    B.warp(t, 1, 82)
    B.hold(t, "LEFT", 4)
    B.to_x(t, 500)
    formed = None
    for i in range(300):
        B.hold(t, "B" if i % 12 < 3 else "none", 1)
        if B.find(t, 0x56):
            formed = i
            break
    t.write(B.SOMA_HP, 16, 9999)
    t.run(150)
    log(out, {"formed": formed, "spr": spr_line(t)})
    seen, spawns, prev_isft = set(), [], {}
    for s_ in B.sprites(t):
        if s_["id"] == XP and not s_["sec"]:
            seen.add(s_["i"])
    hits = 0
    for i in range(int(frames)):
        t.write(0x03001310, 16, 99)
        if os.environ.get("HERO") != "samus":
            t.write(B.SOMA_HP, 16, 9999)
        sh = B.find(t, 0x28, True)
        core = B.find(t, 0x56)
        x = B.pos(t)[0]
        kk = []
        if core and ((core["x"] > x) != bool(t.read(B.F_DIR, 16) & 0x10)):
            kk.append("RIGHT" if core["x"] > x else "LEFT")
        elif i % int(every) < 2:
            kk.append("B")
        t.keys("+".join(kk) or "none")
        t.run(1)
        for s_ in B.sprites(t):
            if s_["id"] == XP and not s_["sec"] and s_["i"] not in seen:
                seen.add(s_["i"])
                spawns.append({"f": i, "slot": s_["i"], "at": [s_["x"], s_["y"]], "shell_isft_before": prev_isft.get("sh"),
                               "shell": sh and [sh["x"], sh["y"]]})
            if s_["i"] in seen and not (s_["id"] == XP and not s_["sec"]):
                seen.discard(s_["i"])
        if sh:
            prev_isft["sh"] = sh["isft"]
    t.keys("none")
    log(out, {"spawns": spawns, "n": len(spawns), "W": "%d" % t.read(0x03006066, 16), "spr": spr_line(t)})
    t.shot(os.path.join(out, "end.png"))


SD = 0x03001244                             # mf gSamusData: +1 pose, +3 forcedMovement, +5 invincibility, +0xF counter


def grab(t, out, mode="none", every="4", frames="900"):
    """Yakuza's grab (m8-soma-bosses.md 9.10). Down from door 3 to the floor; under Yakuza, A pressed until the body is
    held (Fusion's pose 0x40, GRABBED_BY_YAKUZA; for Soma his unit's request). Then for `frames`: mode none (no input),
    wiggle (LEFT and RIGHT in turn, one press every `every` frames, a frame each) or hold (RIGHT held). A line every
    frame while held and 30 after: Samus's pose, counter, invincibility, forcedMovement, energy (Samus: max 999),
    position, Yakuza's pose and y. HERO=samus for Fusion's own."""
    eq = 0x03001310
    samus_ = os.environ.get("HERO") == "samus"
    B.warp(t, 0, 3)
    B.hold(t, "LEFT", 150)
    if samus_:
        t.write(eq + 2, 16, 999)
        t.write(eq, 16, 999)
    else:
        t.write(B.SOMA_HP, 16, 9999)
    held = None
    for i in range(3000):
        y = B.find(t, YAKUZA)
        x = B.pos(t)[0]
        if t.read(SD + 1, 8) == 0x40 or (y and y["pose"] in (0x27, 0x28)):
            held = i
            break
        kk = []
        if y and abs(y["x"] - x) > 8:
            kk.append("RIGHT" if y["x"] > x else "LEFT")
        elif i % 30 < 12:
            kk.append("A")
        t.keys("+".join(kk) or "none")
        t.run(1)
    log(out, {"held_at": held, "spr": spr_line(t)})
    if held is None:
        return
    rows, after, k = [], None, 0
    for i in range(int(frames)):
        kk = "none"
        if mode == "wiggle" and i % int(every) == 0:
            kk = "LEFT" if (i // int(every)) % 2 else "RIGHT"
        elif mode == "hold":
            kk = "RIGHT"
        t.keys(kk)
        t.run(1)
        y = B.find(t, YAKUZA)
        pose = t.read(SD + 1, 8)
        row = [i, kk, "%02X" % pose, t.read(SD + 0xF, 8), t.read(SD + 5, 8), t.read(SD + 3, 8),
               t.read(eq, 16) if samus_ else t.read(B.SOMA_HP, 16), B.pos(t),
               y and "%02X" % y["pose"], y and y["y"]]
        rows.append(row)
        if pose != 0x40 and after is None:
            after = i
        if after is not None and i - after > 60:
            break
    with open(os.path.join(out, "rows.json"), "w") as f:
        json.dump(rows, f)
    log(out, {"released_at": after, "first": rows[:3], "around": rows[max(0, (after or 0) - 3):(after or 0) + 6],
              "last": rows[-2:]})


SCEN = {"look": look, "keys": keys, "yakuza": yakuza, "nettori": nettori, "samus": samus, "corex": corex, "grab": grab}


def main():
    tag, scen, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-bosses"))      # not build/test, where a suite may run
    out = os.path.join(C.out_root(), "r4-" + tag)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "log.jsonl")):
        os.remove(os.path.join(out, "log.jsonl"))
    defines = [d for d in os.environ.get("DEFINES", "").split(",") if d]
    os.environ.setdefault("IMAGE", "r4" + ("-" + "-".join(defines) if defines else ""))
    img, _ = drive.build(tag, defines or None)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=int(os.environ.get("TIMEOUT", "150")))
    P = []
    p = AP.Play(t, P)
    try:
        log(out, {"station": to_station(t, p, P), "at": B.pos(t)})
        SCEN[scen](t, out, *args)
    finally:
        t.close()


if __name__ == "__main__":
    main()
