"""Samus's lag frames in Graham's fight (the lead, 2026-11-27, playtest notes on release 344b: "Samus still has a decent
amount of lag in the castle. The Graham fight was especially noticable"; docs/design/m5-samus-speed.md 11; src/samus
samus.c swap and kinds_scan).

samus-lag-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under half a minute.
  S  New as SAMUS, the ride and the elevator into 00-04; Aria's room request into 09-04 at x 40, RIGHT for 60 frames,
     A tapped through his scene (700 frames); then 300 frames of each of his three phases: his first form, his second
     form with its two hands, and its core once the hands are down. Her input in each: standing, B tapped every 8
     frames (2 held), 20 frames RIGHT and 10 LEFT in every 160 (away from the door she came in by, which his hits
     can knock her through), a jump (A 14 frames) in every 80; her energy put back to full every 8 frames (a death
     would restore her to the station).
     The phases are reached the same way for either hero, by writing what his hit handlers write on a lethal hit (cvaos
     sub_080D4C98: the first time +0x16 bit 1 and state 3, then state 5, which brings the second form; sub_080D5E6C:
     a hand's state 0xF0), since Soma's swing does not land on the first form in a scripted session (goal_castle.py).
  N  New as SOMA, the same room, scene, phases and keys: the yardstick, Aria's own hero.
Measured in each phase: lag frames (emulated frames less the rise of Aria's frame counter 0x02000000, which AgbMain
adds one to each pass of its main loop) and each pass's work (scanlines from the VBlank it woke at to its store of that
counter, from the tracer's watch of the store with its scanline; the pass's wait comes about five lines after it);
for S also her update's cost and its segments (the unit's own counters, CTL+0x08 and CTL+0x60...).
Judged: N runs all three phases without a lag frame (Aria's own fight is not what lags; measured 0, his work 142 to
157 lines a pass on average); S lags at most 70 frames of the 900 (measured 49 with m5 11's cuts; 82 on the image of
m1 before them, 0ab643ee); her swap in and out together at most 19 scanlines on average (17.6; 21.6 before: the
windows her update leaves alone are no longer exchanged); her physics segment (which holds the walk of the room's
entity slots for the repaired objects, every 16 frames) never above 13 scanlines (10 to 11; 16 to 18 before, on the
walk's frames). The figures are the same on every run of one image (the emulator replays the same keys the same way);
a change to the image can shift Graham's paths and with them the lag by some frames, which the margin allows for.
Mutation: SAMUS_LAG_MUTATE=old (SM_MUT_SWAP_FULL: every window exchanged every frame, in this lane's smaller pieces;
SM_MUT_KINDS_EVERY_SLOT: the walk compares every slot): 141 lag frames, the swap 25.2, the physics segment 17; fails
all three.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import hashlib
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H

import layout  # noqa: E402
import sram_trace as T  # noqa: E402

BASE = "mars-demo"
CTL = 0x0203B000
P0, SLOT = 0x020004E4, 0x84
A_FRAME, A_MENU, A_HP, A_MP, A_ROOM = 0x02000000, 0x02000064, 0x0201327A, 0x0201327C, 0x0200009E
A_SECTOR_TABLE_LIT = 0x08001990               # vanilla: the literal holding Aria's sector table address
A_ROOM_REQ = (0x020003F8, 0x020003FC, 0x02000400)
VISV = 0x0203F400 + 0x1C0                     # the Samus unit's visitor block (+4: in play)
GRAHAM = 0x6F
G_FORM1, G_HAND, G_CORE = 0x080D4C98, 0x080D5E6C, 0x080D5E44   # vanilla: his parts' hit handlers
MAIN = (0x080001F4, 0x08000384)               # vanilla: AgbMain, whose pass stores 0x02000000
TAIL = 5                                      # lines from that store to the pass's wait (m5-samus-speed.md 11)
LAG_MAX, SWAP_MAX, PHYS_MAX = 70, 19.0, 13
MUTATIONS = {"old": {"SM_MUT_SWAP_FULL": 1, "SM_MUT_KINDS_EVERY_SLOT": 1}}


def fight_keys(i):
    k = []
    if i % 160 < 20:
        k.append("RIGHT")
    elif 80 <= i % 160 < 90:
        k.append("LEFT")
    if i % 8 < 2:
        k.append("B")
    if 40 <= i % 80 < 54:
        k.append("A")
    return "+".join(k) or "none"


def pass_work(stores):
    """[(frame, vcount)] of AgbMain's frame-counter stores -> each pass's work in scanlines (see the docstring). The
    tracer's frame number rises at the start of VBlank (line 160): a store at line v of frame F lies (v + 68) % 228
    lines into F, and the next pass wakes at the start of F + 1, or of F + 2 when the wait came after F + 1 had begun
    (a store within TAIL lines of the VBlank whose next store is not in F + 1)."""
    out = []
    for (f0, v0), (f1, v1) in zip(stores, stores[1:]):
        wake = f0 + 1 + ((v0 + 68) % 228 + TAIL >= 228 and f1 - f0 >= 2)
        out.append((f1 - wake) * 228 + (v1 + 68) % 228 + TAIL)
    return out


class Fight:
    def __init__(self, img, out, tag, hero, P):
        self.t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=90)
        self.p = AP.Play(self.t, P)
        self.out, self.tag, self.hero, self.P = out, tag, hero, P
        L = layout.load()
        self.A = lambda a: L.to_combined("aria", a)

    def keep(self):
        self.t.write(A_HP, 16, 99 if self.hero == 0 else 300)
        self.t.write(A_MP, 16, 99 if self.hero == 0 else 200)

    def start(self):
        t, p, P = self.t, self.p, self.P
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        if self.hero == 0:
            H.new_game(p, 0, P, self.tag + ": New as SAMUS")
            W.ride_in(p, P, self.tag + ": ride")
            W.step_off_and_board(p, 0, P, self.tag + ": board")
            W.elevator_to_castle(p, P, self.tag + ": elevator")
        else:
            H.new_game(p, 1, P, self.tag + ": New as SOMA")
        p.run(100)
        sect = t.read(self.A(A_SECTOR_TABLE_LIT))
        t.write(A_ROOM_REQ[0], 32, t.read(t.read(sect + 9 * 4) + 4 * 4))
        t.write(A_ROOM_REQ[1], 32, 0)
        t.write(A_ROOM_REQ[2], 32, 40 | (120 << 16))
        t.write(A_MENU + 1, 8, 0)
        t.write(A_MENU, 8, 8)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(A_MENU, 8) == 1 and (self.hero or t.read(VISV + 4, 8) == 1):
                break
        p.run(40)
        t.keys("RIGHT")
        p.run(60)
        for i in range(700):
            if i % 8 == 0:
                self.keep()
            t.keys("A" if i % 8 < 2 else "none")
            t.run(1)
        t.keys("none")
        v = t.read(A_ROOM, 16)
        return (v & 0xFF, v >> 8) == (9, 4)

    def parts(self, h):
        t = self.t
        return [P0 + e * SLOT for e in range(0x1B, 0xD0) if t.read(P0 + e * SLOT, 32) and
                t.read(P0 + e * SLOT + 0x36, 8) == GRAHAM and t.read(P0 + e * SLOT + 0x80, 32) & ~1 == self.A(h)]

    def window(self, n=300):
        t = self.t
        f0, a0 = t.frame(), t.read(A_FRAME, 32)
        wpath = os.path.join(self.out, "watch-%s.txt" % self.tag)
        t.cmd("watch 0x%X 0x%X %s" % (A_FRAME, A_FRAME + 4, wpath))
        watch = [(CTL + 0x08, 16), (CTL + 0x60, 8), (CTL + 0x61, 8), (CTL + 0x64, 8)] if self.hero == 0 else []
        rows, i = [], 0
        while i < n:
            k = fight_keys(i)
            j = i + 1
            while j < n and fight_keys(j) == k and j - i < 8:   # her energy put back every 8 frames: his hits
                                                                  # cannot take 99 in that time, so she never dies
                j += 1
            self.keep()
            t.keys(k)
            got, _ = t.frames(j - i, watch)
            rows.extend(r["v"] for r in got)
            i = j
        t.keys("none")
        t.cmd("watch off")
        f1, a1 = t.frame(), t.read(A_FRAME, 32)
        lo, hi = self.A(MAIN[0]), self.A(MAIN[1])
        st = [(int(f[0]), int(f[6])) for f in (ln.split() for ln in open(wpath))
              if len(f) >= 7 and lo <= int(f[1], 16) < hi]
        work = sorted(pass_work(st))
        v = t.read(A_ROOM, 16)
        r = {"in_09_04": (v & 0xFF, v >> 8) == (9, 4), "emulated": f1 - f0, "aria": a1 - a0,
             "lag": (f1 - f0) - (a1 - a0), "passes": len(work),
             "work_mean": round(sum(work) / len(work), 1) if work else None,
             "work_p90": work[int(0.9 * (len(work) - 1))] if work else None, "work_max": work[-1] if work else None}
        if watch and rows:
            m = len(rows)
            r["update_mean"] = round(sum(x[0] for x in rows) / m, 1)
            r["swap_mean"] = round(sum(x[1] + x[3] for x in rows) / m, 2)
            r["physics_max"] = max(x[2] for x in rows)
        return r

    def wait(self, n):
        for _ in range(n // 8):                        # his attacks go on: her energy kept up (a death restores)
            self.keep()
            self.p.run(8)

    def fight(self):
        t, res = self.t, {"form1": len(self.parts(G_FORM1))}
        res["1"] = self.window()
        for i in range(900):
            if i % 8 == 0:
                self.keep()
            if self.parts(G_HAND):
                break
            for a in self.parts(G_FORM1):
                if t.read(a + 0x0A, 8) not in (3, 5):
                    if not t.read(a + 0x16, 16) & 2:
                        t.write(a + 0x16, 16, t.read(a + 0x16, 16) | 2)
                        t.write(a + 0x0A, 8, 3)
                    else:
                        t.write(a + 0x0A, 8, 5)
                    t.write(a + 0x0B, 8, 0)
                    t.write(a + 0x0C, 8, 0)
            t.keys("A" if i % 8 < 2 else "none")
            t.run(1)
        t.keys("none")
        res["hands"] = len(self.parts(G_HAND))
        self.wait(60)
        res["2"] = self.window()
        for a in self.parts(G_HAND):
            for o, b, v in ((0x34, 16, 0), (0x0A, 8, 0xF0), (0x0B, 8, 0), (0x0C, 8, 0)):
                t.write(a + o, b, v)
        self.wait(120)
        res["core"] = len(self.parts(G_CORE))
        res["3"] = self.window()
        t.shot(os.path.join(self.out, self.tag + "-core.png"))
        return res

    def close(self):
        self.t.close()


def session(img, out, tag, hero, P):
    f = Fight(img, out, tag, hero, P)
    try:
        res = {"in_09_04": f.start()}
        res.update(f.fight())
    finally:
        f.close()
    return res


def samus_lag(check="samus-lag-mars-demo", base=BASE):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_LAG_MUTATE", "")
    if mut and mut not in MUTATIONS:
        return False, {"problems": ["unknown SAMUS_LAG_MUTATE %r" % mut]}
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut:
        opts["defines"] = MUTATIONS[mut]
    img, info = C.build_variant("lag-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                                front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    P = []
    res = {"mutation": mut or None, "base": base, "image_sha1": hashlib.sha1(open(img, "rb").read()).hexdigest()}
    res["S"] = session(img, out, "S", 0, P)
    res["N"] = session(img, out, "N", 1, P)

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)
    for tag in ("S", "N"):
        r = res[tag]
        want(r.get("in_09_04") and r.get("form1") and r.get("hands") and r.get("core"), "%s: Graham's three phases "
             "not all reached (09-04 %r, his first form %r, the hands %r, the core %r)", tag, r.get("in_09_04"),
             r.get("form1"), r.get("hands"), r.get("core"))
        want(all((r.get(k) or {}).get("in_09_04") for k in "123"), "%s: not in 09-04 at the end of every phase: %r",
             tag, [(r.get(k) or {}).get("in_09_04") for k in "123"])
    n = res["N"]
    want(all((n.get(k) or {}).get("lag") == 0 for k in "123"), "N: Soma lagged in his own fight: %r",
         [(n.get(k) or {}).get("lag") for k in "123"])
    s = res["S"]
    lag = sum((s.get(k) or {}).get("lag", 999) for k in "123")
    res["S_lag"] = lag
    want(lag <= LAG_MAX, "S: %d lag frames in the three phases' 900 frames (at most %d wanted; 82 before m5 11)",
         lag, LAG_MAX)
    sw = max((s.get(k) or {}).get("swap_mean", 99) for k in "123")
    want(sw <= SWAP_MAX, "S: her swap in and out %r scanlines on average (at most %r; 21.6 before m5 11)", sw, SWAP_MAX)
    ph = max((s.get(k) or {}).get("physics_max", 99) for k in "123")
    want(ph <= PHYS_MAX, "S: her physics segment up to %r scanlines (at most %r; 16 to 18 on the kinds walk's frames "
         "before m5 11)", ph, PHYS_MAX)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


# ---------------------------------------------------------------------------------------------------- samus-swap-same
# samus-swap-same-mars-demo (2026-11-27, R2 lane F; the coordinating session: "a check that Samus's position and
# velocity trace over a scripted input sequence in the castle ... is identical frame for frame with narrowed windows and
# with SM_MUT_SWAP_FULL"; docs/design/m5-samus-speed.md 11.8). Two images, the demo-mars image (her swap's windows
# narrowed, m5 11.4) and the same with SM_MUT_SWAP_FULL (every window exchanged every update, as before), one session
# each: New as SAMUS, the ride and the elevator into 00-04, Aria's room request into 00-00 at x 200, 60 frames. Then
# SWAP_SCRIPT, one step a pass of Aria's main loop (the keys are set when the frame counter 0x02000000 has risen, so a
# pass that takes longer in one image gets the same keys as in the other): standing, a walk into a run, a running
# jump and its landing, a stop, the same to the left, a held stretch (Aria's hold byte 0x0200001B set: Aria gives the
# player no keys) with RIGHT pressed, the world stopped (gEwramData+0xA074 bit 0, Aria's pause's, as lane C's item box
# sets it) with RIGHT pressed, then a walk and a jump. After every pass: her Fusion x, y, x and y speeds and pose (her
# swap buffer) and slot 0's room x and y. Judged: both traces have every pass and are identical, pass for pass.
# Mutation SAMUS_SWAP_SAME_MUTATE=samusdata (SM_MUT_SWAP_DROP_SAMUSDATA in the narrowed image: gSamusData,
# 0x03001244-0x0300126F, exchanged on the first update only, as a narrowing that cut a needed piece would): fails.
# (gSamusPhysics dropped the same way changes nothing: her update writes it whole before reading it.)
SWAP_SCRIPT = (("none", 30, ""), ("RIGHT", 60, ""), ("RIGHT+A", 20, ""), ("RIGHT", 40, ""), ("none", 20, ""),
               ("LEFT", 60, ""), ("LEFT+A", 20, ""), ("none", 40, ""), ("RIGHT", 40, "hold"), ("none", 10, ""),
               ("RIGHT", 40, "stop"), ("none", 10, ""), ("RIGHT", 30, ""), ("RIGHT+A", 14, ""), ("none", 40, ""))
A_HOLD, A074 = 0x0200001B, 0x0200A074
SD = 0x02035800 + 0x1244                      # her gSamusData in the swap buffer (+1 pose, +0x16 x, +0x18 y, +0x1A/+0x1C speeds)
CAMS = (0x0200A09A, 0x0200A09E)


def swap_trace(img, out, tag, P):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=90)
    p = AP.Play(t, P)
    steps = [(k, why) for k, n, why in SWAP_SCRIPT for _ in range(n)]
    trace, frames = [], 0
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, tag + ": New as SAMUS")
        W.ride_in(p, P, tag + ": ride")
        W.step_off_and_board(p, 0, P, tag + ": board")
        W.elevator_to_castle(p, P, tag + ": elevator")
        p.run(100)
        L = layout.load()
        sect = t.read(L.to_combined("aria", A_SECTOR_TABLE_LIT))
        t.write(A_ROOM_REQ[0], 32, t.read(t.read(sect) + 0))
        t.write(A_ROOM_REQ[1], 32, 0)
        t.write(A_ROOM_REQ[2], 32, 200 | (150 << 16))
        t.write(A_MENU + 1, 8, 0)
        t.write(A_MENU, 8, 8)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(A_MENU, 8) == 1 and t.read(VISV + 4, 8) == 1:
                break
        p.run(60)
        stop0 = t.read(A074, 8)
        watch = [(A_FRAME, 32), (SD + 0x16, 16), (SD + 0x18, 16), (SD + 0x1A, 16), (SD + 0x1C, 16), (SD + 1, 8),
                 (P0 + 0x42, 16), (P0 + 0x46, 16), (CAMS[0], 16), (CAMS[1], 16)]
        a_prev, i = t.read(A_FRAME, 32), 0

        def set_step(i):
            k, why = steps[i]
            t.keys(k)
            t.write(A_HOLD, 8, 1 if why == "hold" else 0)
            t.write(A074, 8, (stop0 | 1) if why == "stop" else stop0)
        set_step(0)
        while i < len(steps) and frames < 3 * len(steps):
            r = t.frames(1, watch)[0][0]["v"]
            frames += 1
            if r[0] != a_prev:
                a_prev = r[0]
                x, y = ((r[6] ^ 0x8000) - 0x8000) + r[8], ((r[7] ^ 0x8000) - 0x8000) + r[9]
                trace.append([r[1], r[2], r[3], r[4], r[5], x, y])
                i += 1
                if i < len(steps):
                    set_step(i)
                elif steps[i - 1][1]:
                    set_step(i - 1)
        t.keys("none")
        t.write(A_HOLD, 8, 0)
        t.write(A074, 8, stop0)
        t.shot(os.path.join(out, tag + ".png"))
    finally:
        t.close()
    return {"passes": len(trace), "frames": frames, "trace": trace}


def samus_swap_same(check="samus-swap-same-mars-demo", base=BASE):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_SWAP_SAME_MUTATE", "")
    if mut and mut != "samusdata":
        return False, {"problems": ["unknown SAMUS_SWAP_SAME_MUTATE %r" % mut]}
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    P, res, runs = [], {"mutation": mut or None, "base": base}, {}
    for tag, defs in (("narrow", {"SM_MUT_SWAP_DROP_SAMUSDATA": 1} if mut else {}), ("full", {"SM_MUT_SWAP_FULL": 1})):
        o = dict(opts)
        if defs:
            o["defines"] = defs
        img, _ = C.build_variant("swap-same-" + tag + C.base_suffix(base) + ("-mut-" + mut if mut else ""),
                                 units="all", front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **o)
        runs[tag] = swap_trace(img, out, tag, P)
        res[tag] = {k: v for k, v in runs[tag].items() if k != "trace"}
    a, b = runs["narrow"]["trace"], runs["full"]["trace"]
    n = sum(k for _, k, _ in SWAP_SCRIPT)
    diff = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    res["first_difference"] = ({"pass": diff[0], "narrow": a[diff[0]], "full": b[diff[0]]} if diff else None)
    res["differing_passes"] = len(diff)
    res["moved"] = [a[0][5:], a[-1][5:]] if a else None
    if len(a) != n or len(b) != n:
        P.append("not every pass traced: %d and %d of %d" % (len(a), len(b), n))
    if diff:
        P.append("her trace differs with narrowed windows from pass %d (x, y, x speed, y speed, pose, room x, room y: "
                 "%r narrowed, %r full); %d passes differ" % (diff[0], a[diff[0]], b[diff[0]], len(diff)))
    if a and len({tuple(r[5:]) for r in a}) < 50:
        P.append("she hardly moved (%d places): the script did not run as meant" % len({tuple(r[5:]) for r in a}))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-lag-mars-demo": samus_lag, "samus-swap-same-mars-demo": samus_swap_same}
