#!/usr/bin/env python3
"""Lane S, round 6 (docs/design/m12-sax-soma.md 13): Fusion's own SA-X monster and Ice Beam Core-X, measured with
Samus as the hero, before the rule for Soma is built (the lead, 2026-11-20: "SA-X Monster should only be damaged by
charged weapon strikes, Core X should only be damaged by red souls").

The Soma mode's image (make samus-mode's options, the MARS base), New as SAMUS on a blank chip, the release under her
ship; go mode set as tools/emu_checks/soma_sax.py sets it, the Operations Deck through its top-left door, the walk on
the ledge that wakes the SA-X, she put on the arena's floor. Once the SA-X shows itself (pose 0x45 or on) its pose is
set to 0x51 (Fusion's kneel) with its health 0, so that Fusion's own defeat path brings the monster. Her equipment is
then set (gEquipment: beams BEAMS, every missile kind, 99 missiles), her energy kept at 999.

    python3 tools/spikes/sax-soma/samus_monster.py TAG [monster|core]

monster  She faces the monster on the floor and fires, in turn, MODE for its frames: beam (B 2 frames in 8), charge
         (B held 70 frames, let go), missile (R+B every 24 frames), super (the same with super missiles selected). A
         line on every fall of the monster's health: what she fired, the fall, the stun timer the frame after.
core     As monster for 120 frames of charge, then the monster's health set to 1 and charge shots until it is the Ice
         Beam Core-X (0xC2); then beam, charge and missile at the core: a line on every fall of any of its sprites'
         health (the core 0xC2, the shell 0x75, the eye 0x76), with the eye's ignore-projectiles bit, and the X
         parasites the shell sent out.
Environment: BEAMS (default 0x0F: Charge, Wide, Plasma, Wave, as vanilla has them at the SA-X; 0x01 Charge alone).
Writes build/sax-soma/samus-<TAG>/log.jsonl. Emulator only (mGBA through tools/sram_trace.py).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as SM  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
import sram_trace as T  # noqa: E402

INFANT = 0x0300003B + 3                 # MARS PermanentUpgrades_InfantMetroids
METROID_COUNT_PTR = 0x087FF010          # MARS reserve_pointer MetroidCountPointer: total, required
EQ = 0x03001310                         # mf gEquipment: +0 energy, +4 missiles, +6 max, +0xA beams, +0xB missile kinds
SAX_BOSS, SAX_MONSTER, ICE_CORE, ICE_SHELL, ICE_EYE, XP = 0xC0, 0xC1, 0xC2, 0x75, 0x76, 0x32
FLOOR = (1100, 1855)


def log(out, rec):
    with open(os.path.join(out, "log.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")


def build():
    import json as _j
    sm = _j.load(open(os.path.join(TOOLS, "..", "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    return C.build_variant("sax-samus", units="all", front_end=True, hero_screen=True, hero_units=True,
                           links=sm["links"], **opts)


def to_monster(t, p, P, out):
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    H.new_game(p, 0, P, "New as SAMUS")
    rel = SM.release(t)
    ptr = t.read(METROID_COUNT_PTR, 32)
    t.write(INFANT, 8, t.read(ptr + 1, 8))
    room = B.warp(t, 0, 193)
    log(out, {"release": rel["room"], "room": room, "sax": B.find(t, SAX_BOSS)})
    trig = None
    for i in range(160):
        B.hold(t, "RIGHT", 1)
        s = B.find(t, SAX_BOSS)
        if s and t.read(B.SPRITES + 0x38 * s["i"] + 0x2E, 8):
            trig = i
            break
    t.write(B.F_X, 16, FLOOR[0])
    t.write(B.F_Y, 16, FLOOR[1])
    seen = None
    for i in range(400):
        t.write(EQ, 16, 999)
        t.run(1)
        s = B.find(t, SAX_BOSS)
        if s and s["pose"] >= 0x45:
            seen = i
            break
    log(out, {"trigger": trig, "appeared": seen, "sax": B.find(t, SAX_BOSS)})
    s = B.find(t, SAX_BOSS)
    if s:
        t.write(B.SPRITES + 0x38 * s["i"] + 0x14, 16, 0)
        t.write(B.SPRITES + 0x38 * s["i"] + 0x24, 8, 0x51)
    mon = None
    for i in range(900):
        t.write(EQ, 16, 999)
        t.run(1)
        if B.find(t, SAX_MONSTER):
            mon = i
            break
    beams = int(os.environ.get("BEAMS", "0x0F"), 0)
    t.write(EQ + 0xA, 8, beams)
    t.write(EQ + 0xB, 8, 0x0F)
    t.write(EQ + 4, 16, 99)
    t.write(EQ + 6, 16, 99)
    m = B.find(t, SAX_MONSTER)
    log(out, {"monster_after": mon, "monster": m, "beams": beams,
              "parts": [s for s in B.sprites(t) if s["sec"]][:12]})
    return m is not None


def fire(t, i, mode, target, sel):
    """One frame of her fire at target (a sprite dict), facing it from the floor."""
    x = t.read(B.F_X, 16)
    right = bool(t.read(B.F_DIR, 16) & 0x10)
    kk = []
    if target and (target["x"] > x) != right and abs(target["x"] - x) > 16:
        kk.append("RIGHT" if target["x"] > x else "LEFT")
    elif mode == "beam":
        kk += ["B"] if i % 8 < 2 else []
    elif mode == "charge":
        kk += ["B"] if i % 80 < 70 else []
    elif mode in ("missile", "super"):
        kk += ["R"] + (["B"] if i % 24 < 2 else [])
    return "+".join(kk) or "none"


def watch(t, out, ids, sec_ids, mode, frames, target, prev, extra=None):
    falls = []
    pend = []
    for i in range(frames):
        t.write(EQ, 16, 999)
        t.write(EQ + 4, 16, 99)
        tg = target()
        t.keys(fire(t, i, mode, tg, None))
        t.run(1)
        for rec in pend:
            s = next((q for q in B.sprites(t) if q["i"] == rec["i"]), None)
            rec["isft_next"] = s and s["isft"]
            log(out, rec)
            falls.append(rec)
        pend = []
        for s in B.sprites(t):
            if (s["sec"] and s["id"] in sec_ids) or (not s["sec"] and s["id"] in ids):
                o = prev.get(s["i"])
                if o is not None and o["id"] == s["id"] and s["hp"] < o["hp"]:
                    pend.append({"mode": mode, "f": i, "i": s["i"], "id": "%02X%s" % (s["id"], "s" if s["sec"] else ""),
                                 "took": o["hp"] - s["hp"], "hp": s["hp"], "pose": "%02X" % s["pose"],
                                 "st": "%04X" % s["st"], "pr": "%02X" % s["pr"]})
                prev[s["i"]] = s
        if extra:
            extra(i)
    t.keys("none")
    return falls


def main(tag, what="monster"):
    out = os.path.join(C.out_root(), "sax-soma", "samus-" + tag)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "log.jsonl")):
        os.remove(os.path.join(out, "log.jsonl"))
    img, _ = build()
    P = []
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    p = AP.Play(t, P)
    try:
        if not to_monster(t, p, P, out):
            log(out, {"error": "no monster", "spr": B.sprites(t)})
            return
        prev = {}
        mon = lambda: B.find(t, SAX_MONSTER)
        if what == "monster":
            summary = {}
            for mode, n in (("beam", 400), ("charge", 560), ("missile", 300)):
                f = watch(t, out, {SAX_MONSTER}, set(), mode, n, mon, prev)
                summary[mode] = [r["took"] for r in f]
                log(out, {"mode_done": mode, "falls": summary[mode], "monster": mon()})
            t.write(EQ + 0xB, 8, 0x02)            # super missiles alone
            f = watch(t, out, {SAX_MONSTER}, set(), "super", 300, mon, prev)
            summary["super"] = [r["took"] for r in f]
            log(out, {"summary": summary})
            t.shot(os.path.join(out, "monster.png"))
            return
        # core
        f = watch(t, out, {SAX_MONSTER}, set(), "charge", 160, mon, prev)
        m = mon()
        if m:
            t.write(B.SPRITES + 0x38 * m["i"] + 0x14, 16, 1)
        core = None
        for i in range(1400):
            t.write(EQ, 16, 999)
            tg = mon()
            t.keys(fire(t, i, "charge", tg, None) if tg and tg["hp"] else "none")
            t.run(1)
            if B.find(t, ICE_CORE):
                core = i
                break
        t.keys("none")
        log(out, {"core_after": core, "spr": B.sprites(t)})
        if core is None:
            return
        t.run(90)
        xs0 = {s["i"] for s in B.sprites(t) if s["id"] == XP and not s["sec"]}
        cx = lambda: B.find(t, ICE_CORE)
        eye_shut = []

        def note(i):
            e = B.find(t, ICE_EYE, True)
            if e and i % 30 == 0:
                eye_shut.append((i, bool(e["st"] & 0x8000), e["hp"]))
        summary = {}
        for mode, n in (("beam", 400), ("charge", 400), ("missile", 400)):
            f = watch(t, out, {ICE_CORE}, {ICE_SHELL, ICE_EYE}, mode, n, cx, prev, note)
            xs = [s for s in B.sprites(t) if s["id"] == XP and not s["sec"] and s["i"] not in xs0]
            summary[mode] = {"falls": [(r["id"], r["took"]) for r in f], "new_x": len(xs)}
            xs0 |= {s["i"] for s in xs}
            log(out, {"mode_done": mode, "summary": summary[mode], "core": cx(), "eye": B.find(t, ICE_EYE, True),
                      "shell": B.find(t, ICE_SHELL, True)})
        log(out, {"summary": summary, "eye_shut": eye_shut[:40]})
        t.shot(os.path.join(out, "core.png"))
    finally:
        t.close()


if __name__ == "__main__":
    main(*sys.argv[1:])
