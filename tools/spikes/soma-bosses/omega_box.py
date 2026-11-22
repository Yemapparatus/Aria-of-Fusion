#!/usr/bin/env python3
"""Lane B of the final playtest batch (docs/design/m8-soma-bosses.md 14; the lead, 2026-11-21: "The Omega Metroid's
weak point is quite hard to hit with most weapons, open the hitbox a bit so that straight weapons like Rahab's Sword are
more viable"). Probes in the image the soma-boss-omega checks build (MARS base, the Samus mode's pickups), one tracer
session each from a blank chip: New as SOMA (or SAMUS with HERO=samus), the station, then a scenario. Reuses final.py
(the third batch's spike) for the way to the fight. Writes build/soma-bosses/obox-<tag>/.

    python3 tools/spikes/soma-bosses/omega_box.py TAG SCENARIO [ARG ...]

Environment: as final.py (IMAGE, DEFINES, HERO=samus, BASE); NEAR (sub-pixels from the Omega's x the bot keeps, default
170).

Scenarios:
  geo [FRAMES]       to the fight (final.py to_fight: the swipe, the SA-X, the X absorbed, 0x6B); then FRAMES frames
                     (default 900) with the hero kept NEAR from the Omega, facing it, not attacking: each frame the
                     Omega's torso (its weak point: the primary sprite) and its seven parts, their boxes, poses, draw
                     orders and properties, his place (rows.json), and a summary of the torso's height over the floor.
  reach WEAPON       in the Omega's room by its left door before it comes (the event 0x68, the husk asleep): Aria's
                     weapon WEAPON (index) swung standing, crouched, rising, at a jump's top, falling, from a short jump
                     (A 4 frames) and at the double jump's top: the live box (weapons.c struct Ws) every frame, relative
                     to his feet, to the floor and to his front (px).
  fight WEAPON MODE [FRAMES]  to the fight; WEAPON equipped; the Omega's health kept at 1,200; for FRAMES (default
                     1200) a bot NEAR from it: MODE stand (B, 3 frames in 12), crouch (DOWN+B), hop (a short jump, B at
                     once), jump (a jump, B near its top; made no swing when tried), djump (the double jump, B at its
                     top), mix (stand and jump by turns). Each frame of a live box: does it meet the torso's own box,
                     boss.c's shield count (struct Fx +0 and +9), his weapon's refusals (WeapState +0x22, +0x24); the
                     torso's hits; at the end boss.c struct Ob (+0 hits through the opening alone, +1 hits).
  beam [FRAMES]      HERO=samus: to the fight; her beam at the Omega by turns of 150 frames (BEAM_MODES, default stand,
                     crouch, jump, diag (L held), diagjump): shots fired and the torso's hits by mode, her projectiles'
                     heights over the floor.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import final as FN  # noqa: E402  (sets PICKUPS=none, the soma-boss-omega checks' image)

B = FN.B
C = FN.C
T = FN.T
AP = FN.AP
log = FN.log
samus = FN.samus

SPRITES = 0x03000140
WEAP = 0x03006040            # soma.c struct WeapState: +0 weapon, +1 cls, +3 t, +0x22 blocked, +0x24 lastSlot
WS = 0x03006588              # weapons.c struct Ws: +0 act, +4 l, r, t, b (s16), +0x10 ox, oy
FXS = 0x030066B4             # boss.c struct Fx: +0 shielded (u16), +8 lastShield, +9 lastHidden
REC = 0x0203E800
R_WEAPON, R_WINV = REC + 0x10 + 0x0C, REC + 0x10 + 0x58
PROJ = 0x03000960            # mf gProjectileData[16], 0x20 each
PARTS = {0: "head", 1: "l_arm", 2: "l_leg", 3: "torso", 4: "r_arm", 5: "r_claw", 6: "tail", 7: "r_leg"}
FLOOR = 703                  # room 0/63: his feet on the arena's floor (soma_boss.OM_FLOOR)
NEAR = int(os.environ.get("NEAR", "170"))


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def omega_parts(t):
    """The Omega's sprites by roomSlot (3 the primary, the torso): box (l, r, t, b), pose, draw order, properties."""
    d = t.mem(SPRITES, 24 * 0x38)
    out = {}
    for i in range(24):
        s = d[i * 0x38:(i + 1) * 0x38]
        if not s[0] & 1:
            continue
        sid, sec = s[0x1D], bool(s[0x34] & 0x80)
        if not ((sid == B.OMEGA and not sec) or (sid == 0x70 and sec)):
            continue
        y, x = s[2] | s[3] << 8, s[4] | s[5] << 8
        hb = [s16(s[k] | s[k + 1] << 8) for k in (0x0A, 0x0C, 0x0E, 0x10)]
        slot = 3 if sid == B.OMEGA else s[0x1E]
        out[PARTS.get(slot, slot)] = {"i": i, "x": x, "y": y, "box": [x + hb[2], x + hb[3], y + hb[0], y + hb[1]],
                                      "pose": s[0x24], "do": s[0x22], "pr": s[0x34], "st": s[0] | s[1] << 8,
                                      "hp": s[0x14] | s[0x15] << 8, "isft": s[0x2C], "face_r": bool(s[1] & 2)}
    return out


def keep_hp(t, om):
    if not samus:
        t.write(B.SOMA_HP, 16, 9999)
    else:
        t.write(FN.EQ + 2, 16, 999)
        t.write(FN.EQ, 16, 999)
    if om and om["hp"] < 700:
        t.write(SPRITES + om["i"] * 0x38 + 0x14, 16, 1200)


def omega_live(t, out):
    om = FN.to_fight(t, out)
    if om is None:
        return None
    for i in range(400):
        om = B.find(t, B.OMEGA)
        if om and not om["pr"] & 0x40:
            break
        t.run(1)
    log(out, {"vulnerable": i, "omega": om, "at": B.pos(t)})
    return om


def geo(t, out, frames="900"):
    om = omega_live(t, out)
    if om is None:
        return
    rows = []
    for i in range(int(frames)):
        om = B.find(t, B.OMEGA)
        keep_hp(t, om)
        x = B.pos(t)[0]
        right = bool(t.read(B.F_DIR, 16) & 0x10)
        kk = "none"
        if om and ((om["x"] > x) != right or abs(om["x"] - x) > NEAR):
            kk = "RIGHT" if om["x"] > x else "LEFT"
        t.keys(kk)
        t.run(1)
        rows.append({"f": t.frame(), "hero": list(B.pos(t)), "parts": omega_parts(t)})
        if i % 150 == 0:
            t.shot(os.path.join(out, "geo-%04d.png" % i))
    t.keys("none")
    with open(os.path.join(out, "rows.json"), "w") as f:
        json.dump(rows, f)
    summary(out, rows)


def summary(out, rows):
    """The torso's box over the floor (px), by the Omega's pose; how far its front is from the nearest armoured part's
    front at each height."""
    by = {}
    for r in rows:
        p = r["parts"].get("torso")
        if not p:
            continue
        l, rr, tp, bt = p["box"]
        k = "%02X" % p["pose"]
        e = by.setdefault(k, {"n": 0, "bottom_px": set(), "top_px": set(), "left": set(), "y": set()})
        e["n"] += 1
        e["bottom_px"].add((FLOOR - bt) // 4)
        e["top_px"].add((FLOOR - tp) // 4)
        e["y"].add(p["y"])
    res = {k: {"n": v["n"], "bottom_px": sorted(v["bottom_px"]), "top_px": sorted(v["top_px"]),
               "y": sorted(v["y"])[:6]} for k, v in sorted(by.items())}
    log(out, {"torso_by_pose": res})
    # one frame of each pose in full
    seen = {}
    for r in rows:
        p = r["parts"].get("torso")
        if p and p["pose"] not in seen:
            seen[p["pose"]] = r
    for k, r in sorted(seen.items()):
        log(out, {"pose": "%02X" % k, "f": r["f"], "hero": r["hero"],
                  "parts": {n: {"box": q["box"], "do": q["do"], "pr": "%02X" % q["pr"], "st": "%04X" % q["st"]}
                            for n, q in r["parts"].items()}})


def equip(t, w):
    t.write(R_WINV + w, 8, 1)
    t.write(R_WEAPON, 8, w)
    t.write(WEAP, 8, w)


def box_line(t):
    ws = t.mem(WS, 0x14)
    x, y = B.pos(t)
    right = bool(t.read(B.F_DIR, 16) & 0x10)
    l, r, tp, bt = (s16(ws[k] | ws[k + 1] << 8) for k in (4, 6, 8, 10))
    fwd = (r - x) // 4 if right else (x - l) // 4
    back = (l - x) // 4 if right else (x - r) // 4
    return {"act": ws[0], "row": ws[1], "box": [l, r, tp, bt], "fwd_px": fwd, "back_px": back,
            "top_px": (y - tp) // 4, "bottom_px": (y - bt) // 4, "x": x, "y": y,
            "top_floor": (FLOOR - tp) // 4, "bottom_floor": (FLOOR - bt) // 4,
            "wt": t.read(WEAP + 3, 8), "cls": t.read(WEAP + 1, 8), "gr": t.read(0x03006002, 8),
            "move": t.read(0x03006023, 8)}


def swing_rows(t, keys_at, n=60):
    rows = []
    for f in range(n):
        t.keys(keys_at(f))
        t.run(1)
        b = box_line(t)
        b["k"] = f
        rows.append(b)
    t.keys("none")
    t.run(30)
    return rows


def reach(t, out, weapon):
    w = int(weapon, 0)
    t.write(B.EVENT, 8, 0x68)
    log(out, {"room": B.warp(t, 0, 145), "at": B.pos(t)})      # the Omega's room by its left door (the husk asleep)
    B.hold(t, "RIGHT", 40)
    equip(t, w)
    t.write(B.SOMA_ABIL, 8, t.read(B.SOMA_ABIL, 8) | 4)
    t.run(20)
    res = {"weapon": w}
    stances = {
        "stand": lambda f: "B" if f < 3 else "none",
        "crouch": lambda f: "DOWN+B" if f < 3 else "DOWN",
        "jump_top": lambda f: ("A" if f < 14 else "none") if not 12 <= f < 15 else "A+B",
        "jump_rise": lambda f: ("A" if f < 14 else "none") if not 3 <= f < 6 else "A+B",
        "jump_fall": lambda f: ("A" if f < 14 else "none") if not 24 <= f < 27 else "B",
        "hop": lambda f: ("A" if f < 4 else "none") if not 1 <= f < 4 else "A+B",
        "djump_top": lambda f: ("A" if f < 14 or 18 <= f < 32 else "none") if not 30 <= f < 33 else "A+B",
    }
    for name, ka in stances.items():
        rows = swing_rows(t, ka, 70)
        live = [r for r in rows if r["act"]]
        res[name] = {"cls": rows[5]["cls"], "live": len(live),
                     "top_px": [min(r["top_px"] for r in live), max(r["top_px"] for r in live)] if live else None,
                     "bottom_px": [min(r["bottom_px"] for r in live), max(r["bottom_px"] for r in live)]
                     if live else None,
                     "fwd_px": max(r["fwd_px"] for r in live) if live else None,
                     "floor_px": [min(r["bottom_floor"] for r in live), max(r["top_floor"] for r in live)] if live else None,
                     "frames": [(r["k"], r["top_px"], r["bottom_px"], r["back_px"], r["fwd_px"], r["gr"], r["bottom_floor"], r["top_floor"])
                                for r in live]}
        log(out, {name: res[name]})
        t.run(30)
    with open(os.path.join(out, "reach.json"), "w") as f:
        json.dump(res, f)


def meets(a, b):
    return not (a[0] > b[1] or a[1] < b[0] or a[2] > b[3] or a[3] < b[2])


def fight(t, out, weapon, mode, frames="1200"):
    om = omega_live(t, out)
    if om is None:
        return
    w = int(weapon, 0)
    equip(t, w)
    t.run(2)
    st = {"weapon": w, "mode": mode, "live": 0, "meet": 0, "hits": 0, "swings": 0, "shield": 0, "shield_torso": 0,
          "refused": 0, "refused_parts": {}, "hit_rows": [], "meet_rows": [], "miss_rows": [], "jump": 0}
    last_hp, sh0, bl0 = None, t.read(FXS, 16), t.read(WEAP + 0x22, 8)
    jump_t, was_t = -1, 0
    for i in range(int(frames)):
        om = B.find(t, B.OMEGA)
        keep_hp(t, om)
        x = B.pos(t)[0]
        right = bool(t.read(B.F_DIR, 16) & 0x10)
        gr = t.read(0x03006002, 8)
        kk = []
        jm = mode in ("jump", "djump", "hop") or (mode == "mix" and (i // 120) % 2)
        if jump_t >= 0:
            jump_t += 1
            if mode == "djump":
                kk += ["A"] if jump_t < 14 or 18 <= jump_t < 32 else []
                kk += ["B"] if jump_t in (30, 31, 32) else []
            elif mode == "hop":             # a short jump (A held 4 frames), the swing at once
                kk += ["A"] if jump_t < 4 else []
                kk += ["B"] if jump_t in (1, 2, 3) else []
            else:
                kk += ["A"] if jump_t < 14 else []
                kk += ["B"] if jump_t in (11, 12, 13) else []
            if jump_t > 20 and gr:
                jump_t = -1
        elif om and ((om["x"] > x) != right or abs(om["x"] - x) > NEAR):
            kk.append("RIGHT" if om["x"] > x else "LEFT")
        elif jm and gr:
            jump_t = 0
            st["jump"] += 1
            kk.append("A")
        elif mode == "crouch":
            kk.append("DOWN")
            if i % 12 < 3:
                kk.append("B")
        elif i % 12 < 3:
            kk.append("B")
        t.keys("+".join(kk) or "none")
        t.run(1)
        wt = t.read(WEAP + 3, 8)
        if wt and not was_t:
            st["swings"] += 1
        was_t = wt
        parts = omega_parts(t)
        tor = parts.get("torso")
        b = box_line(t)
        sh = t.read(FXS, 16)
        if sh != sh0:
            st["shield"] += (sh - sh0) & 0xFFFF
            if tor and t.read(FXS + 9, 8) == tor["i"]:
                st["shield_torso"] += 1
            sh0 = sh
        bl = t.read(WEAP + 0x22, 8)
        if bl != bl0:
            st["refused"] += (bl - bl0) & 0xFF
            ls = t.read(WEAP + 0x24, 8)
            nm = next((n for n, q in parts.items() if q["i"] == ls), str(ls))
            st["refused_parts"][nm] = st["refused_parts"].get(nm, 0) + 1
            bl0 = bl
        hit = False
        if tor:
            if last_hp is not None and tor["hp"] < last_hp:
                st["hits"] += 1
                hit = True
            last_hp = tor["hp"]
        if b["act"] and tor:
            st["live"] += 1
            line = {"f": t.frame(), "box": b["box"], "torso": tor["box"], "pose": "%02X" % tor["pose"],
                    "hero": [b["x"], b["y"]], "gr": b["gr"], "move": b["move"], "top_px": b["top_px"],
                    "torso_bottom_px": (FLOOR - tor["box"][3]) // 4}
            if meets(b["box"], tor["box"]):
                st["meet"] += 1
                if len(st["meet_rows"]) < 40:
                    st["meet_rows"].append(line)
            elif len(st["miss_rows"]) < 40 and b["box"][2] > tor["box"][3]:
                st["miss_rows"].append(line)
        if hit and len(st["hit_rows"]) < 20:
            st["hit_rows"].append({"f": t.frame(), "box": b["box"], "torso": tor["box"], "gr": b["gr"],
                                   "move": b["move"]})
        if i % 200 == 0:
            t.shot(os.path.join(out, "fight-%04d.png" % i))
    t.keys("none")
    ob = t.mem(0x03006F98, 8)                   # boss.c struct Ob (the final batch): +0 below, +1 landed
    st["ob_below"], st["ob_landed"] = ob[0], ob[1]
    small = {k: v for k, v in st.items() if not k.endswith("_rows")}
    log(out, {"fight": small})
    with open(os.path.join(out, "fight.json"), "w") as f:
        json.dump(st, f, indent=1)


def beam(t, out, frames="900"):
    """Her beam at the Omega from NEAR, by turns of 150 frames: stand (B), crouch (DOWN+B), jump (B near the top),
    diag (L held: aimed up and forward, B), diagjump (L held through a jump, B near the top). Shots fired and the
    torso's hits by mode; her projectiles' heights over the floor."""
    om = omega_live(t, out)
    if om is None:
        return
    modes = os.environ.get("BEAM_MODES", "stand,crouch,jump,diag,diagjump").split(",")
    st = {"shots": {m: 0 for m in modes}, "hits": {m: 0 for m in modes}, "proj": {}}
    last_hp, jump_t, live = None, -1, set()
    for i in range(int(frames)):
        om = B.find(t, B.OMEGA)
        keep_hp(t, om)
        x, y = B.pos(t)
        right = bool(t.read(B.F_DIR, 16) & 0x10)
        mode = modes[(i // 150) % len(modes)]
        kk = []
        if jump_t >= 0:
            jump_t += 1
            kk += ["A"] if jump_t < 16 else []
            kk += ["B"] if jump_t in (12, 13) else []
            kk += ["L"] if mode == "diagjump" else []
            if jump_t > 40:
                jump_t = -1
        elif om and ((om["x"] > x) != right or abs(om["x"] - x) > NEAR):
            kk.append("RIGHT" if om["x"] > x else "LEFT")
        elif mode in ("jump", "diagjump"):
            jump_t = 0
            kk.append("A")
        elif mode == "crouch":
            kk.append("DOWN")
            if i % 12 < 2 and (i // 12) % 2:
                kk.append("B")
        elif mode == "diag":
            kk.append("L")
            if i % 12 < 2 and (i // 12) % 2:
                kk.append("B")
        elif i % 12 < 2:
            kk.append("B")
        t.keys("+".join(kk) or "none")
        t.run(1)
        d = t.mem(PROJ, 16 * 0x20)
        now = set()
        for k in range(16):
            p = d[k * 0x20:(k + 1) * 0x20]
            if not p[0] & 1:
                continue
            now.add(k)
            if k not in live:
                st["shots"][mode] += 1
            py = p[8] | p[9] << 8
            hb = [s16(p[j] | p[j + 1] << 8) for j in (0x16, 0x18, 0x1A, 0x1C)]
            e = st["proj"].setdefault("%s-%d" % (mode, p[0xF]), {"top_px": set(), "bottom_px": set()})
            e["top_px"].add((FLOOR - (py + hb[0])) // 4)
            e["bottom_px"].add((FLOOR - (py + hb[1])) // 4)
        live = now
        tor = omega_parts(t).get("torso")
        if tor:
            if last_hp is not None and tor["hp"] < last_hp:
                st["hits"][mode] += 1
            last_hp = tor["hp"]
        if i % 150 == 75:
            t.shot(os.path.join(out, "beam-%04d-%s.png" % (i, mode)))
    t.keys("none")
    st["proj"] = {k: {"top_px": [min(v["top_px"]), max(v["top_px"])],
                      "bottom_px": [min(v["bottom_px"]), max(v["bottom_px"])]} for k, v in st["proj"].items()}
    log(out, {"beam": st})


SCEN = {"geo": geo, "reach": reach, "fight": fight, "beam": beam}


def main():
    tag, scen, args = sys.argv[1], sys.argv[2], sys.argv[3:]
    C.set_out(os.path.join(FN.TOOLS, "..", "build", "soma-bosses"))
    out = os.path.join(C.out_root(), "obox-" + tag)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "log.jsonl")):
        os.remove(os.path.join(out, "log.jsonl"))
    defines = [d for d in os.environ.get("DEFINES", "").split(",") if d]
    os.environ.setdefault("IMAGE", "obox" + ("-" + "-".join(defines) if defines else ""))
    img, _ = FN.drive.build(tag, defines or None)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=int(os.environ.get("TIMEOUT", "150")))
    P = []
    p = AP.Play(t, P)
    try:
        log(out, {"station": FN.r4.to_station(t, p, P), "at": B.pos(t)})
        SCEN[scen](t, out, *args)
    finally:
        t.close()


if __name__ == "__main__":
    main()
