"""The station's sound after the castle (bug desk, 2026-11-28; docs/design/m1-crossing-prototype.md section 11): a beta
tester heard "extremely muffled audio when returning to the BSL from the castle", until a power-on.

The cause (VERIFIED, tools/spikes/bug-muffled/): each sound FIFO plays its words through a 4-byte latch that a FIFO
reset does not empty (mGBA src/gba/audio.c); it moves only on timer ticks while the FIFO is routed. Aria routes FIFO A
only, Fusion both FIFOs with the same mono signal. Back on the station the two FIFOs started some samples apart, and
heard together that is a comb filter (a low-pass for small offsets). The kernel's hand-over now runs both latches
empty (src/kernel/handover.s step 3a).

fifo-latch   The Samus mode's image (as make samus-mode). One tracer session: New as Samus, her release under the
             ship, then (A) FIFO A sent to the left output only and FIFO B to the right only for 120 frames (SOUNDCNT_H
             rewritten every frame; both stay routed, so neither latch moves differently) and the emulator's output
             recorded: the lag that lines the right channel up with the left one is the FIFOs' offset. Then "To
             castle", the castle's start, Mina's "Return to the station?", Yes, the release again, and the same
             measure (B); then a second trip, Arikado's question, and again (C). Each: the best lag within +-32 output
             samples (65536 Hz; one FIFO sample is about 6) is 0 and the correlation there at least 0.99, with sound
             on both sides. A is the control: the first entry, in step with or without the fix (as measured).
             Then a second session on the same composition built with AOF_TEST_FIFO_SKEW (every hand-over leaves
             FIFO A's latch 1-3 samples ahead of FIFO B's before step 3a, as the castle does): New as Samus, the
             same measure (S). In step only if step 3a ran.
Mutation: FIFO_LATCH_MUTATE=nodrain (KERNEL_MUT_NO_FIFO_DRAIN: the hand-over's step 3a left out) fails S for certain,
and C as measured (B came back in step by chance in that run).
"""
import json
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import heroes_play as H
from . import samus_mode as SM

import sram_trace as T  # noqa: E402  (tools/ is on sys.path through _common)

SOUNDCNT_H = 0x04000082
FRAMES = 120
SPAN, N, START = 32, 30000, 20000          # lags tried, samples correlated, samples skipped first (output samples)
MUTATIONS = {"nodrain": "KERNEL_MUT_NO_FIFO_DRAIN"}


def split_lag(t, out, name, n=FRAMES):
    """n frames with FIFO A on the left only and FIFO B on the right only; the lag k maximising the correlation of
    left[i] with right[i + k], the correlation there and at 0, and each side's RMS."""
    raw = os.path.abspath(os.path.join(out, "split-%s.raw" % name))
    h0 = t.read(SOUNDCNT_H, 16)
    t.keys("none")
    t.audio_start(raw)
    for _ in range(n):
        t.write(SOUNDCNT_H, 16, (t.read(SOUNDCNT_H, 16) & ~0x3300 & 0x77FF) | 0x0200 | 0x1000)
        t.run(1)
    t.audio_stop()
    t.write(SOUNDCNT_H, 16, h0 & 0x77FF)
    d = open(raw, "rb").read()
    os.remove(raw)
    v = struct.unpack("<%dh" % (len(d) // 2), d)
    L, R = v[0::2][START:START + N + 2 * SPAN], v[1::2][START:START + N + 2 * SPAN]
    if len(L) < N + 2 * SPAN or len(R) < N + 2 * SPAN:
        return {"samples": len(v) // 2, "best": None}
    ml, mr = sum(L) / len(L), sum(R) / len(R)
    L = [x - ml for x in L]
    R = [x - mr for x in R]
    el = sum(x * x for x in L[SPAN:SPAN + N]) ** 0.5
    best, at0, er0 = None, None, sum(x * x for x in R[SPAN:SPAN + N]) ** 0.5
    for k in range(-SPAN, SPAN + 1):
        er = sum(R[i + k] ** 2 for i in range(SPAN, SPAN + N)) ** 0.5
        c = sum(L[i] * R[i + k] for i in range(SPAN, SPAN + N)) / (el * er) if el and er else 0.0
        if k == 0:
            at0 = c
        if best is None or c > best[1]:
            best = (k, c)
    return {"samples": len(v) // 2, "best": [best[0], round(best[1], 4)], "at_0": round(at0, 4),
            "rms_left": round(el / N ** 0.5, 1), "rms_right": round(er0 / N ** 0.5, 1)}


def in_step(m):
    return (m and m.get("best") is not None and m["best"][0] == 0 and m["at_0"] >= 0.99
            and m["rms_left"] >= 50 and m["rms_right"] >= 50)


def back_by(p, P, x, what):
    """From the castle's start: the talk beside x, Yes, the crossing to the ship's start, Fusion's release."""
    t = p.t
    q = SM.talk(p, x)
    if q["presses"] is None:
        return {"talk": q}
    y = SM.go_yes(p, P, what)
    return {"talk_presses": q["presses"], "entry": y.get("entry"), "station": SM.release(t)}


def fifo_latch(check="fifo-latch", base="mars"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("FIFO_LATCH_MUTATE", "")
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts(base))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json",
                     soma_pickups="seeds/soma-pickups.json"))   # as make samus-mode
    defs = {MUTATIONS[mut]: 1} if mut else {}
    img, _ = C.build_variant("samus-mode" + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"], defines=defs or None, **opts)
    skew, _ = C.build_variant("samus-mode-fifo-skew" + ("-mut-" + mut if mut else ""), units="all",
                              front_end=True, hero_screen=True, hero_units=True, links=sm["links"],
                              defines=dict(defs, AOF_TEST_FIFO_SKEW=1), **opts)
    res, P = {"mutation": mut or None, "base": base}, []
    t = T.Tracer(skew, os.path.join(out, "tmp"), timeout=60)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS (skewed)")
        res["S_release"] = SM.release(t)
        res["S"] = split_lag(t, out, "S")
    finally:
        t.close()
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=110)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        res["A_release"] = SM.release(t)
        res["A"] = split_lag(t, out, "A")
        res["trip1"] = SM.board_and_depart(t, out, None)[1]
        rows, r = p.until(lambda r: r["engine"] == "aria" and r["lit"] and r["a_gs"] == 4, 400)
        for i in range(400):                         # the opening scene holds her; A through it, START frees her
            t.run(1)
            if t.read(C.A_LOCK, 8):
                break
        for _ in range(30):
            p.press("A", 4, 12)
        p.press("START", 4, 20)
        res["B_way"] = back_by(p, P, SM.MINA_X, "yes")
        if "station" in res["B_way"]:
            res["B"] = split_lag(t, out, "B")
            res["trip2"] = SM.board_and_depart(t, out, None)[1]
            rows, r = p.until(lambda r: r["engine"] == "aria" and r["lit"] and r["a_gs"] == 4, 400)
            p.aria_ctl(120)
            res["C_way"] = back_by(p, P, SM.ARIKADO_LATER_X, "again")
            if "station" in res["C_way"]:
                res["C"] = split_lag(t, out, "C")
    finally:
        t.close()
    for k, what in (("A", "after New"), ("B", "after Mina's way back"), ("C", "after Arikado's way back"),
                    ("S", "after New, the hand-over's latches skewed first")):
        m = res.get(k)
        if not in_step(m):
            P.append("%s (%s): the two FIFOs are not in step (best lag 0 with correlation >= 0.99, sound on both "
                     "sides): %r" % (k, what, m))
    for k in ("B_way", "C_way"):
        w = res.get(k, {})
        if not (w.get("station") and SM.released(w["station"])):
            P.append("%s: not back under the ship by the way back: %r" % (k, w))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"fifo-latch": fifo_latch}
