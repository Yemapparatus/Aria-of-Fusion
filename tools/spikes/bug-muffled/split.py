#!/usr/bin/env python3
"""Spike (bug desk, 2026-11-28, the muffled station after the castle): are the two sound FIFOs out of step? The same
journey as probe.py; after each release (A after New, B after the return) SOUNDCNT_H is rewritten every frame so
FIFO A goes to the left output only and FIFO B to the right only (bits 8-9, 12-13), and the emulator's output is
recorded. Fusion mixes in mono (DISABLE_STEREO: the same signal into both FIFOs, both to both sides), so the lag
that best lines the right channel up with the left one is the two FIFOs' offset; heard together, an offset of a few
samples is a comb filter, a low-pass for the smallest ones.

    python3 tools/spikes/bug-muffled/split.py OUT_DIR IMAGE [FRAMES]       (SPLIT_CASTLE=1: three castle points too)
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import sram_trace as T  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as SM  # noqa: E402

SOUNDCNT_H = 0x04000082
CASTLE = os.environ.get("SPLIT_CASTLE") == "1"   # also measure in the castle (it changes what B finds)


def split_record(t, out, name, n):
    raw = os.path.abspath(os.path.join(out, "split-%s.raw" % name))
    h0 = t.read(SOUNDCNT_H, 16)
    t.audio_start(raw)
    for _ in range(n):
        t.write(SOUNDCNT_H, 16, (t.read(SOUNDCNT_H, 16) & ~0x3300 & 0x77FF) | 0x0200 | 0x1000)
        t.run(1)
    t.audio_stop()
    t.write(SOUNDCNT_H, 16, h0 & 0x77FF)
    d = open(raw, "rb").read()
    os.remove(raw)
    v = struct.unpack("<%dh" % (len(d) // 2), d)
    return v[0::2], v[1::2]


def lag(L, R, span=48, n=40000, start=20000):
    """The lag k (output samples) maximising the correlation of L[i] with R[i + k], and the correlation there."""
    L, R = L[start:start + n + 2 * span], R[start:start + n + 2 * span]
    ml = sum(L) / len(L)
    mr = sum(R) / len(R)
    L = [x - ml for x in L]
    R = [x - mr for x in R]
    best = None
    rows = {}
    el = sum(x * x for x in L[span:span + n]) ** 0.5
    for k in range(-span, span + 1):
        s = sum(L[i] * R[i + k] for i in range(span, span + n))
        er = sum(R[i + k] ** 2 for i in range(span, span + n)) ** 0.5
        c = s / (el * er) if el and er else 0
        rows[k] = round(c, 4)
        if best is None or c > best[1]:
            best = (k, round(c, 4))
    return best, rows


def main(out, image, n):
    os.makedirs(out, exist_ok=True)
    P = []
    t = T.Tracer(image, os.path.join(out, "tmp"), timeout=110)
    p = AP.Play(t, P)
    rec = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        SM.release(t)
        rec["A"] = split_record(t, out, "A", n)
        SM.board_and_depart(t, out, None)
        for i in range(400):
            t.run(1)
            if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1:
                break
        if CASTLE:                                  # measuring in the castle routes FIFO B there: it moves its latch
            rec["castle-arrival"] = split_record(t, out, "c0", n)
        for i in range(400):
            t.run(1)
            if t.read(C.A_LOCK, 8):
                break
        for _ in range(30):
            p.press("A", 4, 12)
        p.press("START", 4, 20)
        if CASTLE:
            rec["castle-free"] = split_record(t, out, "c1", n)
        q = SM.talk(p, SM.MINA_X)
        if q["presses"] is not None:
            if CASTLE:
                rec["castle-question"] = split_record(t, out, "c2", n)
            SM.go_yes(p, P, "yes")
            SM.release(t)
            rec["B"] = split_record(t, out, "B", n)
    finally:
        t.close()
    res = {}
    for k, (L, R) in rec.items():
        best, rows = lag(L, R)
        res[k] = {"best_lag": best, "at_0": rows[0], "samples": len(L)}
        print(k, "best lag (output samples, 65536 Hz): %s, correlation at 0: %s" % (best, rows[0]))
    res["problems"] = P
    json.dump(res, open(os.path.join(out, "split.json"), "w"), indent=1)
    print("problems", P)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 240)
