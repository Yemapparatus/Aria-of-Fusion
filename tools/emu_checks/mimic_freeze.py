"""The Mimic Soma's freeze against the SA-X's (lane M, batch 16; docs/design/m14-sox.md 15.1; the lead, 2026-11-27:
"Mimic Soma stays frozen for too long when hit with freeze by the player. It's easy to stunlock him. Make his freeze
really short like it is for the SA-X").

mimic-freeze (MARS, about 45 s)   The Soma mode's image (make samus-mode's options: the bare MARS base, both hero units,
  the mode's starts and links). One tracer session from a blank chip, two parts.
  S, the yardstick: Fusion's own SA-X boss frozen by Samus. New as SAMUS, the release under her ship; go mode set
    (soma_sax.py's poke), the Operations Deck through its top-left door, the walk on the ledge that wakes the SA-X, she
    put on the arena's floor, her energy held. Once it has shown itself she has Missiles, Super and Ice Missiles (99)
    and fires one Ice Missile at it whenever it is not frozen and her last was 30 or more frames before, none while it
    is frozen, for 700 frames. Every frame its freezeTimer (SpriteData +0x32): each freeze is 240 (mf
    ProjectileIceMissileDealDamage's 60 x 4) and lasts F frames until 0 (mf SaXUpdateFreezeTimer: 3 a frame), F the
    same for at least three freezes (80, measured on both bases: tools/spikes/mimic16/freeze.py).
  M, the mirror: New as SOMA with Milican's Sword (Aria's weapon 8, its petrify element: soma.c swing_hit's freeze)
    and Catoblepas worn (blue soul 9: combat.c ON_FREEZE), soma_sax.to_fight's start; the mirror comes. His HP and MP
    held, its health 2,000 (it outlives the bot). Before each part he waits for it to be thawed and on the ground and
    is put on the floor 30 px before it. A bot on the floor faces it and holds R for Catoblepas within 50 px,
    never while it is frozen, for 900 frames; then, his blue soul none (the mirror follows), it swings when within
    40 px, never while it is frozen, for 900 frames. Every frame the sprite's
    freezeTimer, struct Mh +0xC (frozen) and the mirror's place and attack counts. For each of the two:
    at least three freezes, each lasting F or F - 1 frames (the swing's freeze is set within the frame the mirror's
    update thaws it in, Samus's projectile after it: the same 80 updates of 3 from 240); while frozen its place does
    not change and it begins no attack.
Mutation thaw (SOMA_MUT_MIRROR_THAW_SLOW: it thaws 1 a frame, as Fusion's other sprites) fails M (239 frames, measured).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import heroes_play as H
from . import samus_mode as SM
from . import soma_boss as B
from . import soma_sax as X

import sram_trace as T  # noqa: E402

MUT = {"thaw": "SOMA_MUT_MIRROR_THAW_SLOW"}
EQ = 0x03001310                         # mf gEquipment: +0 energy, +4 missiles, +6 max, +0xB missile kinds
SAX_BOSS = 0xC0
FREEZE_TIME = 60 * 4                    # mf ProjectileIceMissileDealDamage (and combat.c FREEZE_TIME)
MILICAN, CATOBLEPAS = 8, 9              # Aria's weapon 8; blue soul byte 9
MH_FROZEN = X.MH + 0xC                  # mirror.c struct Mh +0xC: its frozen tint is on


def image(mut):
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    defines = {MUT[mut]: 1} if mut in MUT else None
    img, _ = C.build_variant("mimic-freeze" + ("-mut-" + mut if defines else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"], defines=defines, **opts)
    return img


def fz(t, s):
    return t.read(B.SPRITES + 0x38 * s["i"] + 0x32, 8)


class Runs:
    """Freezes (the timer rose from 0) and the frames each lasted until it was 0 again."""

    def __init__(self):
        self.prev, self.since, self.values, self.runs, self.renewed = 0, None, [], [], 0

    def frame(self, i, v):
        if v > self.prev:
            if self.prev:
                self.renewed += 1
            else:
                self.since = i
            self.values.append(v)
        if v == 0 and self.prev and self.since is not None:
            self.runs.append(i - self.since)
            self.since = None
        self.prev = v

    def summary(self):
        return {"freezes": len(self.values), "values": sorted(set(self.values)), "runs": self.runs,
                "renewed": self.renewed}


def samus_part(t, p, P, want, r):
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    H.new_game(p, 0, P, "New as SAMUS")
    SM.release(t)
    ptr = t.read(X.METROID_COUNT_PTR, 32)
    t.write(X.INFANT, 8, t.read(ptr + 1, 8))
    room = B.warp(t, 0, 193)
    want(room == [0, 13], "S: the warp did not reach the Operations Deck: %r", room)
    for i in range(160):
        t.write(EQ, 16, 999)
        B.hold(t, "RIGHT", 1)
        s = B.find(t, SAX_BOSS)
        if s and t.read(B.SPRITES + 0x38 * s["i"] + 0x2E, 8):
            break
    t.write(B.F_X, 16, X.FLOOR[0])
    t.write(B.F_Y, 16, X.FLOOR[1])
    shown = None
    for i in range(400):
        t.write(EQ, 16, 999)
        t.run(1)
        s = B.find(t, SAX_BOSS)
        if s and 0x45 <= s["pose"] < 0x51:
            shown = i
            break
    want(shown is not None, "S: the SA-X did not show itself: %r", B.sprites(t))
    if shown is None:
        return None
    t.run(60)
    t.write(EQ + 0xB, 8, 0x07)              # Missiles, Super, Ice: she fires Ice Missiles
    t.write(EQ + 4, 16, 99)
    t.write(EQ + 6, 16, 99)
    w, last = Runs(), -99
    for i in range(700):
        t.write(EQ, 16, 999)
        t.write(EQ + 4, 16, 99)
        s = B.find(t, SAX_BOSS)
        if not s:
            break
        x = t.read(B.F_X, 16)
        right = bool(t.read(B.F_DIR, 16) & 0x10)
        if (s["x"] > x) != right and abs(s["x"] - x) > 16:
            k = "RIGHT" if s["x"] > x else "LEFT"
        elif fz(t, s):
            k = "R"
        else:
            if i - last >= 30:
                last = i
            k = "R+B" if i - last < 2 else "R"
        t.keys(k)
        t.run(1)
        s = B.find(t, SAX_BOSS)
        if s:
            w.frame(i, fz(t, s))
    t.keys("none")
    r["S"] = w.summary()
    runs = r["S"]["runs"]
    want(len(runs) >= 3 and len(set(runs)) == 1 and r["S"]["values"] == [FREEZE_TIME] and r["S"]["renewed"] == 0,
         "S: Samus's Ice Missile did not freeze the SA-X for the same frames each time from 240: %r", r["S"])
    return runs[0] if runs and len(set(runs)) == 1 else None


def settle(t, frames=600):
    """Until the mirror is thawed and on the ground, then he is put on the floor 30 px before it (on the arena's middle
    side). His HP held."""
    for i in range(frames):
        t.write(X.SOMA_HP, 16, 9999)
        s, m = X.sax(t), X.mir(t)
        if s and not fz(t, s) and m["grounded"]:
            break
        t.keys("none")
        t.run(1)
    m = X.mir(t)
    t.write(B.F_X, 16, m["x"] + 30 * 4 if m["x"] < X.MIDDLE else m["x"] - 30 * 4)
    t.write(B.F_Y, 16, X.FLOOR[1])
    t.run(2)


def mirror_runs(t, want, r, tag, frames, keys_for):
    settle(t)
    w, still_bad, acts = Runs(), [], 0
    for i in range(frames):
        t.write(X.SOMA_HP, 16, 9999)
        t.write(B.SOMA_MP, 16, 999)
        s = X.sax(t)
        if not s or X.mh(t)["on"] != 1:
            break
        m0 = X.mir(t)
        frozen = fz(t, s)
        t.keys("none" if frozen else keys_for(t, i, s))
        t.run(1)
        s = X.sax(t)
        if not s:
            break
        m1 = X.mir(t)
        v = fz(t, s)
        if frozen and v:
            if (m1["x"], m1["y"]) != (m0["x"], m0["y"]) or t.read(MH_FROZEN, 8) != 1:
                still_bad.append({"f": i, "x": [m0["x"], m1["x"]], "y": [m0["y"], m1["y"]]})
            if m1["swings"] > m0["swings"] or m1["throws"] > m0["throws"]:
                acts += 1
        w.frame(i, v)
    t.keys("none")
    r[tag] = dict(w.summary(), moved_while_frozen=still_bad[:4], attacks_while_frozen=acts)
    return r[tag]


def mirror_part(t, p, P, want, r, f_sax):
    X.to_fight(t, p, P, want, r, weapon=MILICAN, blue=CATOBLEPAS)
    if not X.appear(t, want, r, weapon=MILICAN):
        return

    def sword(t, i, s):
        dx = s["x"] - t.read(B.F_X, 16)
        if bool(t.read(B.F_DIR, 16) & 0x10) != (dx > 0) or abs(dx) > 40 * 4:
            return "RIGHT" if dx > 0 else "LEFT"
        return "B" if i % 16 < 2 else "none"

    def breath(t, i, s):
        dx = s["x"] - t.read(B.F_X, 16)
        if bool(t.read(B.F_DIR, 16) & 0x10) != (dx > 0) or abs(dx) > 50 * 4:
            return "RIGHT" if dx > 0 else "LEFT"
        return "R"

    for tag, frames, keys_for in (("catoblepas", 900, breath), ("milican", 900, sword)):
        if tag == "milican":
            t.write(X.GUARD + 1, 8, 0)          # his blue soul none again (the mirror follows: mirror.c take_set)
        s = X.sax(t)
        if s:
            t.write(B.SPRITES + 0x38 * s["i"] + 0x14, 16, 2000)     # (it outlives the bot)
        m = mirror_runs(t, want, r, tag, frames, keys_for)
        runs = m["runs"]
        want(len(runs) >= 3 and f_sax is not None and all(f_sax - 1 <= n <= f_sax for n in runs)
             and m["renewed"] == 0, "M %s: the mirror's freezes did not last the SA-X's %r frames: %r", tag, f_sax, m)
        want(not m["moved_while_frozen"] and m["attacks_while_frozen"] == 0,
             "M %s: the mirror moved or attacked while frozen: %r", tag, m)


def mimic_freeze(check="mimic-freeze"):
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("MIMIC_FREEZE_MUTATE", "")
    img = image(mut)
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        f_sax = samus_part(t, p, P, want, res)
        res["sax_frames"] = f_sax
        mirror_part(t, p, P, want, res, f_sax)
        res["problems_play"] = P + p.violations
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"mimic-freeze": mimic_freeze}
