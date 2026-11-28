#!/usr/bin/env python3
"""Lane M, batch 16 (the lead, 2026-11-27: "Mimic Soma stays frozen for too long when hit with freeze by the player.
It's easy to stunlock him. Make his freeze really short like it is for the SA-X and prevent the cheese win";
docs/design/m14-sox.md 15): how long Fusion's SA-X boss stays frozen when Samus freezes it, whether it can be frozen
again at once, and how long the mirror (the SA-X's Soma) stays frozen when Soma freezes it.

    python3 tools/spikes/mimic16/freeze.py sax BASE [missile|beam|charge|all]
    python3 tools/spikes/mimic16/freeze.py mirror [milican|cockatrice|catoblepas] [TAG]

sax     BASE vanilla or mars: the Soma mode's options on that base (make samus-mode's; the vanilla base as
        soma-boss-omega-vanilla builds it), New as SAMUS on a blank chip, the release under her ship. Then the SA-X
        boss's room: on vanilla the event set to 0x65 (room 13 loads spriteset 84, the SA-X boss alone, from event
        0x63, read from the ROM; SaXBossInit asks for EVENT_ENTERED_OPERATION_DECK, 0x65, exactly); on MARS go mode
        as soma_sax.py sets it. Main Deck room 13 through its top-left door, the walk on the ledge that wakes the
        SA-X, she put on the arena's floor; her energy held at 999. Once the SA-X
        has shown itself her kit is set (missiles: missile, super and ice, 99; beams: Charge, Wide, Plasma, Wave, Ice)
        and she fires at it, facing it, in one of three ways for 900 frames each:
          missile  R+B every 24 frames (Ice Missiles: the best missile she has),
          beam     B two frames in 8 (her uncharged beam, Ice among its beams),
          charge   B held 70 frames, let go (the charged beam),
          single   one Ice Missile whenever the SA-X is not frozen and her last was 30 or more frames before, none
                   while it is frozen: each freeze's own length, and the frames from a thaw to the next freeze,
          sbeam    the same with one uncharged shot (B two frames).
        Every frame: the SA-X's freezeTimer (SpriteData +0x32), pose, health, place. A line per freeze: the frame,
        the timer before (0 = it was thawed, else frozen again before it thawed), and per thaw the frames it stayed
        frozen; the falls of its health.
mirror  The same image (MARS), New as SOMA with the weapon or soul given (Milican's Sword, Aria's weapon 8; red soul
        Cockatrice 22; blue soul Catoblepas 9), soma_sax.to_fight's start: the mirror comes. His HP held. A bot on the
        floor faces it and attacks it when near (B for the sword within 40 px; UP+B every 34 frames for Cockatrice
        within 40 px; R held for Catoblepas within 50 px) for 1,800 frames. TAG single: no attack while it is
        frozen. Every frame: the sprite's freezeTimer, struct Mh +0xC (frozen),
        the mirror's state and place, its health, its attacks begun (struct Mir +0x50 swings, +0x54 throws). Lines as
        for sax, and at the end: the frames it was frozen, the frames it was free, its attacks begun, its health lost.
Written to build/mimic16/<mode>-<arg>[-TAG]/log.jsonl and result.json. Emulator only (mGBA through
tools/sram_trace.py).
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
from emu_checks import soma_sax as X  # noqa: E402
import sram_trace as T  # noqa: E402

EQ = 0x03001310                         # mf gEquipment: +0 energy, +4 missiles, +6 max, +0xA beams, +0xB missiles
EVENT = 0x03000B87                      # mf gEventCounter
SAX_BOSS = 0xC0
FLOOR = (1100, 1855)
MH = 0x03006C40                         # mirror.c struct Mh: +1 on, +0xC frozen
MILICAN, COCKATRICE, CATOBLEPAS = 8, 22, 9


def log(out, rec):
    with open(os.path.join(out, "log.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")


def build(base):
    sm = json.load(open(os.path.join(TOOLS, "..", "layout.json")))["samus_mode"]
    opts = dict(C.base_opts(base))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True))
    if base != "vanilla":
        opts["samus_pickups"] = "seeds/samus-pickups.json"
    return C.build_variant("mimic16-" + base, units="all", front_end=True, hero_screen=True, hero_units=True,
                           links=sm["links"], **opts)


def spr(t, s, off, bits=8):
    return t.read(B.SPRITES + 0x38 * s["i"] + off, bits)


def to_sax(t, p, P, out, base):
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    H.new_game(p, 0, P, "New as SAMUS")
    rel = SM.release(t)
    if base == "vanilla":
        t.write(EVENT, 8, 0x65)       # EVENT_ENTERED_OPERATION_DECK: SaXBossInit asks for it exactly
    else:
        ptr = t.read(X.METROID_COUNT_PTR, 32)
        t.write(X.INFANT, 8, t.read(ptr + 1, 8))
    room = B.warp(t, 0, 193)
    log(out, {"release": rel["room"], "room": room, "event": t.read(EVENT, 8), "sax": B.find(t, SAX_BOSS),
              "sprites": B.sprites(t)})
    trig = None
    for i in range(160):
        t.write(EQ, 16, 999)
        B.hold(t, "RIGHT", 1)
        s = B.find(t, SAX_BOSS)
        if s and spr(t, s, 0x2E):
            trig = i
            break
    t.write(B.F_X, 16, FLOOR[0])
    t.write(B.F_Y, 16, FLOOR[1])
    seen = None
    for i in range(400):
        t.write(EQ, 16, 999)
        t.run(1)
        s = B.find(t, SAX_BOSS)
        if s and s["pose"] >= 0x45 and s["pose"] < 0x51:
            seen = i
            break
    t.run(60)
    t.write(EQ + 0xA, 8, 0x1F)
    t.write(EQ + 0xB, 8, 0x07)
    t.write(EQ + 4, 16, 99)
    t.write(EQ + 6, 16, 99)
    log(out, {"trigger": trig, "appeared": seen, "sax": B.find(t, SAX_BOSS), "beams": t.read(EQ + 0xA, 8),
              "missiles": t.read(EQ + 0xB, 8)})
    return B.find(t, SAX_BOSS) is not None


LAST = {"shot": -99}


def her_keys(t, i, mode, s):
    x = t.read(B.F_X, 16)
    right = bool(t.read(B.F_DIR, 16) & 0x10)
    if s and (s["x"] > x) != right and abs(s["x"] - x) > 16:
        return "RIGHT" if s["x"] > x else "LEFT"
    if mode in ("single", "sbeam"):
        arm = "R" if mode == "single" else "none"
        if s and spr(t, s, 0x32):
            return arm
        if i - LAST["shot"] >= 30:
            LAST["shot"] = i
        if i - LAST["shot"] < 2:
            return "R+B" if mode == "single" else "B"
        return arm
    if mode == "beam":
        return "B" if i % 8 < 2 else "none"
    if mode == "charge":
        return "B" if i % 80 < 70 else "none"
    return "R+B" if i % 24 < 2 else "R"


class Watch:
    """Per frame: a freeze (the timer rose), a thaw (it reached 0), the frames each freeze lasted."""

    def __init__(self, out, tag):
        self.out, self.tag = out, tag
        self.prev, self.since, self.frozen, self.free = 0, None, 0, 0
        self.freezes, self.thaws, self.refreezes = [], [], 0
        self.hp0, self.hp_falls = None, []

    def frame(self, i, fz, hp, extra=None):
        if self.hp0 is not None and hp < self.hp0:
            self.hp_falls.append({"f": i, "took": self.hp0 - hp, "frozen": bool(fz)})
        self.hp0 = hp
        if fz > self.prev:
            rec = {"tag": self.tag, "f": i, "freeze": fz, "before": self.prev}
            if extra:
                rec.update(extra)
            self.freezes.append(rec)
            log(self.out, rec)
            if self.prev:
                self.refreezes += 1
            if self.since is None:
                self.since = i
        if fz == 0 and self.prev:
            rec = {"tag": self.tag, "f": i, "thaw_after": i - self.since if self.since is not None else None}
            self.thaws.append(rec)
            log(self.out, rec)
            self.since = None
        if fz:
            self.frozen += 1
        else:
            self.free += 1
        self.prev = fz

    def summary(self):
        return {"tag": self.tag, "freezes": len(self.freezes), "refreezes_while_frozen": self.refreezes,
                "frozen_runs": [r["thaw_after"] for r in self.thaws], "frames_frozen": self.frozen,
                "frames_free": self.free, "hp_falls": self.hp_falls[:40], "hp_fall_frames": len(self.hp_falls),
                "freeze_values": sorted({r["freeze"] for r in self.freezes}),
                "first_thaw_then_refreeze": next((b["f"] - a["f"] for a, b in zip(self.thaws, self.freezes[1:])
                                                  if b["before"] == 0 and b["f"] >= a["f"]), None)}


def sax_mode(t, out, mode):
    w = Watch(out, mode)
    LAST["shot"] = -99
    for i in range(900):
        t.write(EQ, 16, 999)
        t.write(EQ + 4, 16, 99)
        s = B.find(t, SAX_BOSS)
        t.keys(her_keys(t, i, mode, s))
        t.run(1)
        s = B.find(t, SAX_BOSS)
        if not s:
            break
        w.frame(i, spr(t, s, 0x32), s["hp"], {"pose": "%02X" % s["pose"]})
    t.keys("none")
    return w.summary()


def main_sax(base, modes):
    out = os.path.join(C.out_root(), "..", "mimic16", "sax-" + base)
    out = os.path.normpath(out)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "log.jsonl")):
        os.remove(os.path.join(out, "log.jsonl"))
    img, _ = build(base)
    P = []
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    p = AP.Play(t, P)
    res = {"base": base}
    try:
        if not to_sax(t, p, P, out, base):
            res["error"] = "no SA-X boss"
        else:
            for m in modes:
                res[m] = sax_mode(t, out, m)
                log(out, res[m])
                # let it thaw before the next way
                for _ in range(120):
                    t.write(EQ, 16, 999)
                    t.run(1)
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    print(json.dumps({k: v for k, v in res.items()}, default=str)[:3000])


def his_keys(t, i, what, s, single=False):
    if single and spr(t, s, 0x32):
        return "none"                           # TAG single: no attack while it is frozen (each freeze's own length)
    x = t.read(B.F_X, 16)
    dx = s["x"] - x
    face = bool(t.read(B.F_DIR, 16) & 0x10)
    if face != (dx > 0):
        return "RIGHT" if dx > 0 else "LEFT"
    if what == "milican":
        if abs(dx) > 40 * 4:
            return "RIGHT" if dx > 0 else "LEFT"
        return "B" if i % 16 < 2 else "none"
    if what == "cockatrice":
        # its beam meets what is about 27-30 px before him at his feet (soma_stone.py cock_at)
        if abs(dx) > 40 * 4:
            return "RIGHT" if dx > 0 else "LEFT"
        return "UP+B" if i % 34 < 2 else "none"
    # catoblepas
    if abs(dx) > 50 * 4:
        return "RIGHT" if dx > 0 else "LEFT"
    return "R"


def main_mirror(what, tag):
    out = os.path.normpath(os.path.join(C.out_root(), "..", "mimic16", "mirror-" + what + ("-" + tag if tag else "")))
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "log.jsonl")):
        os.remove(os.path.join(out, "log.jsonl"))
    img, _ = build("mars")
    res, problems = {"what": what}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    P = []
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    p = AP.Play(t, P)
    try:
        kw = {}
        if what == "milican":
            kw["weapon"] = MILICAN
        elif what == "cockatrice":
            kw["red"] = COCKATRICE
        else:
            kw["blue"] = CATOBLEPAS
        X.to_fight(t, p, P, want, res, **kw)
        if not problems and X.appear(t, want, res, weapon=kw.get("weapon", X.BROADSWORD)):
            w = Watch(out, what)
            m0 = X.mir(t)
            hp0 = X.sax(t)["hp"]
            res["start"] = {"hp": hp0, "swings": m0["swings"], "throws": m0["throws"], "swingHits": m0["swingHits"],
                            "soulHits": m0["soulHits"]}
            acts = []
            for i in range(1800):
                t.write(X.SOMA_HP, 16, 9999)
                t.write(B.SOMA_MP, 16, 999)
                s = X.sax(t)
                if not s or X.mh(t)["on"] != 1:
                    res["ended"] = i
                    break
                mb = X.mir(t)
                t.keys(his_keys(t, i, what, s, tag == "single"))
                t.run(1)
                s = X.sax(t)
                if not s:
                    res["ended"] = i
                    break
                m = X.mir(t)
                if m["swings"] > mb["swings"] or m["throws"] > mb["throws"]:
                    acts.append(i)
                w.frame(i, spr(t, s, 0x32), s["hp"], {"state": m["state"], "x": m["x"]})
            t.keys("none")
            m1 = X.mir(t)
            s = X.sax(t)
            res["summary"] = w.summary()
            res["end"] = {"hp": s["hp"] if s else None, "swings": m1["swings"], "throws": m1["throws"],
                          "swingHits": m1["swingHits"], "soulHits": m1["soulHits"]}
            res["mirror_attacks_begun_at"] = acts[:60]
            res["mirror_attacks_begun"] = len(acts)
            log(out, res["summary"])
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    print(json.dumps(res, default=str)[:4000])


if __name__ == "__main__":
    if sys.argv[1] == "sax":
        base = sys.argv[2]
        which = sys.argv[3] if len(sys.argv) > 3 else "all"
        main_sax(base, ["single", "missile", "sbeam", "beam", "charge"] if which == "all" else which.split(","))
    else:
        main_mirror(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")
