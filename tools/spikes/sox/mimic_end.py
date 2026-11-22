#!/usr/bin/env python3
"""Lane SX, round R2 (docs/design/m14-sox.md 3): the mimic fight's end on the MARS base with Soma as the hero, measured
before the SO-X's soul-steal is built (the lead, 2026-11-21: "When the SO-X turns into the blue core X at the end of the
Mimic Fight, Soma needs to attempt to collect it in order for it to make its escape").

    python3 tools/spikes/sox/mimic_end.py TAG [HERO]

The soma-sax-monster check's image and start (make samus-mode's options, the bare MARS base; New as SOMA, the castle's
start, the station; go mode poked; the Operations Deck; the mirror comes), then: the mirror's health 0 (Fusion's kneel
and monster), the monster ended by his charged swing (soma_sax.corex), the Ice Beam Core-X's eye's health 0 (its own
death path: mf BeamCoreXEye, the primary to pose 0x5c). He is kept 200 px away while it goes to its resting place
(pose 0x5d, then 0x37: BeamCoreXWaitToFlee) for WAIT frames, then walked toward it until it flees (0x38) and on until it
is gone. Every frame: the core's pose, place, status (drawn bit), his place, Fusion's event counter and MARS's story
flags; every 8 frames a screenshot, the OAM (tile, row) list, the OBJ palette rows 8-15, and which OBJ tiles 0x200-0x3FF
the OAM names. HERO=samus runs New as SAMUS instead (the yardstick: Fusion's own SA-X).
Writes build/sox/mimic-<TAG>/log.jsonl and PNGs. Emulator only (mGBA through tools/sram_trace.py).
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
from emu_checks import soma_sax as S  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

EVENT = 0x03000B87              # mf gEventCounter (linker.ld; MARS CurrEvent, the same)
STORY = 0x030006AC + 0x0C       # MARS MiscProgress_StoryFlags (bit 8 StoryFlag_SaxDefeated)
WAIT = int(os.environ.get("WAIT", "240"))


def main():
    tag = sys.argv[1]
    out = os.path.join(projconfig.BUILD, "sox", "mimic-" + tag)
    os.makedirs(out, exist_ok=True)
    logp = os.path.join(out, "log.jsonl")
    if os.path.exists(logp):
        os.remove(logp)
    C._STATE["out"] = out
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    img, _ = C.build_variant("sox-mimic", units="all", front_end=True, hero_screen=True, hero_units=True,
                             links=sm["links"], **opts)
    res, problems = {}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    f = open(logp, "a")
    try:
        S.to_fight(t, p, P, want, res, weapon=S.DURANDAL)
        if not S.appear(t, want, res, weapon=S.DURANDAL):
            raise SystemExit(json.dumps({"problems": problems, "res": res}))
        t.write(S.REC_CHG, 8, t.read(S.REC_CHG, 8) | 1)
        s = S.sax(t)
        t.write(B.SPRITES + 0x38 * s["i"] + 0x14, 16, 0)
        if not S.monster(t, want, res):
            raise SystemExit(json.dumps({"problems": problems, "res": res}))
        S.corex(t, want, res, out)
        core = B.find(t, S.ICE_CORE)
        res["core_first"] = core
        eye = B.find(t, S.ICE_EYE, sec=True)
        res["eye"] = eye
        if eye:
            t.write(B.SPRITES + 0x38 * eye["i"] + 0x14, 16, 0)
        stage = "wait"
        n_wait = 0
        for i in range(1400):
            c = B.find(t, S.ICE_CORE)
            fx, fy = t.read(B.F_X, 16), t.read(B.F_Y, 16)
            if c and stage == "wait":
                # keep him on the arena's floor, far from it (the left end, or the right end when it is near that)
                t.write(B.F_X, 16, S.FLOOR_FAR[0] if c["x"] > 1050 else 1700)
                t.write(B.F_Y, 16, S.FLOOR_FAR[1])
                t.write(S.SOMA_HP, 16, 9999)
                if c["pose"] == 0x37:
                    n_wait += 1
                    if n_wait >= WAIT:
                        stage = "walk"
            if c and stage == "walk":
                # APPROACH=floor: walk on the floor under it and jump (A held 30 of every 60 frames); =ledge: put on
                # the top-left ledge (the arrival's row, y 703) 100 px left of it once, then walk RIGHT
                how = os.environ.get("APPROACH", "floor")
                if how == "ledge" and not res.get("put"):
                    res["put"] = [c["x"] - 400, 703]
                    t.write(B.F_X, 16, c["x"] - 400)
                    t.write(B.F_Y, 16, 703)
                near = abs(c["x"] - fx) < 32
                keys = "RIGHT" if c["x"] > fx + 16 else "LEFT" if c["x"] < fx - 16 else ""
                if how == "floor" and near and i % 60 < 30:
                    keys = (keys + "+A") if keys else "A"
                t.keys(keys or "none")
                if c["pose"] == 0x38:
                    stage = "fled"
                    t.keys("none")
            t.run(1)
            rec = {"f": i, "stage": stage, "hx": fx, "hy": fy, "ev": t.read(EVENT, 8), "story": t.read(STORY, 16),
                   "core": None if not c else {k: c[k] for k in ("pose", "x", "y", "st", "pr", "i")}}
            if i % 8 == 0:
                t.shot(os.path.join(out, "f%04d.png" % i))
                raw = bytes(t.mem(S.OAM_HW, 1024))
                ents = []
                for k in range(128):
                    a0, a1, a2 = struct.unpack_from("<HHH", raw, 8 * k)
                    if (a0 & 0x300) == 0x200:
                        continue
                    ents.append([a2 & 0x3FF, a2 >> 12])
                rec["oam"] = ents
                rec["pal"] = bytes(t.mem(S.PAL_OBJ + 8 * 32, 8 * 32)).hex()
                rec["sprites"] = B.sprites(t)
            f.write(json.dumps(rec) + "\n")
            if stage == "fled" and not c:
                break
        t.keys("none")
        t.run(60)
        rec = {"end": True, "ev": t.read(EVENT, 8), "story": t.read(STORY, 16), "sprites": B.sprites(t)}
        f.write(json.dumps(rec) + "\n")
        t.shot(os.path.join(out, "end.png"))
    finally:
        f.close()
        t.close()
    print(json.dumps({"problems": problems, "res": res}, indent=1, default=str)[:3000])


if __name__ == "__main__":
    main()
