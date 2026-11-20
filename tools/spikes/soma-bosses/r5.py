#!/usr/bin/env python3
"""Lane B of Soma's round 5 (docs/design/m8-soma-bosses.md 10): Nightmare, the Wave Core-X (B.O.X. 2's), Ridley and
the Omega Metroid with Soma. Probes in the playtest image as `make samus-mode` builds it (Soma's pickups too), one
tracer session each from a blank chip: New as SOMA (or SAMUS with HERO=samus), the station, then a scenario. Writes
build/soma-bosses/r5-<tag>/. Reuses round 4's spike (r4.py) for the station, the room map, the log and `look`/`keys`.

    python3 tools/spikes/soma-bosses/r5.py TAG SCENARIO [ARG ...]

Environment: as r4.py (IMAGE, DEFINES, HERO=samus, WEAPON=n, BASE=mars|vanilla for the image's Fusion half).

Scenarios: look AREA DOOR [FRAMES EVERY]; keys STEP...; fight BOSS [FRAMES MODE HPSET] (BOSS nightmare, ridley, box2,
omega; MODE swing, spear or (HERO=samus) missile, beam, charge; a line on every change of a watched sprite's health or
pose); event N (gEventCounter set before the fight: the Omega's).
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


SCEN = {"look": r4.look, "keys": r4.keys, "fight": fight, "event": event, "omega": omega}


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
