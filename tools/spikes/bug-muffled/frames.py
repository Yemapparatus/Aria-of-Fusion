#!/usr/bin/env python3
"""Spike (bug desk, 2026-11-28, the muffled station after the castle): the same journey as probe.py, but frame by
frame from the end of each release (A after New, B after the return): the sound I/O registers 0x04000060-0x040000AF
(the tone channels, the mixer's control, the wave RAM as read), Fusion's gMusicInfo header (IWRAM 0x030019D0, 0x24
bytes), its PSG sound records (gPsgSounds, 0x03003464, 4 x 0x28) and the mixer's PCM ring (soundRawData,
0x030025F4, 2 x 1536 bytes: a digest and its first difference's RMS). Then the first frame where A and B differ,
field by field.

    python3 tools/spikes/bug-muffled/frames.py OUT_DIR IMAGE [FRAMES]
"""
import hashlib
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

PCM, PCM_N = 0x030025F4, 3072


def row(t):
    io = bytes(t.mem(0x04000060, 0x50))
    mi = bytes(t.mem(0x030019D0, 0x24))
    psg = bytes(t.mem(0x03003464, 4 * 0x28))
    pcm = bytes(t.mem(PCM, PCM_N))
    s = struct.unpack("<%db" % PCM_N, pcm)
    d = [s[i] - s[i - 1] for i in range(1, 1536)] + [s[i] - s[i - 1] for i in range(1537, PCM_N)]
    r = (sum(x * x for x in s) / PCM_N) ** 0.5
    dr = (sum(x * x for x in d) / len(d)) ** 0.5
    return {"io": io.hex(), "mi": mi.hex(), "psg": psg.hex(), "pcm": hashlib.sha1(pcm).hexdigest()[:12],
            "pcm_rms": round(r, 2), "pcm_drms": round(dr, 2)}


def record(t, n):
    rows = []
    t.keys("none")
    for i in range(n):
        t.keys("B" if i % 16 < 4 else "none")
        t.run(1)
        rows.append(row(t))
    t.keys("none")
    return rows


def main(out, image, n):
    os.makedirs(out, exist_ok=True)
    P = []
    t = T.Tracer(image, os.path.join(out, "tmp"), timeout=110)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        SM.release(t)
        res["A"] = record(t, n)
        SM.board_and_depart(t, out, None)
        for i in range(400):
            t.run(1)
            if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and t.read(C.A_LOCK, 8):
                break
        for _ in range(30):
            p.press("A", 4, 12)
        p.press("START", 4, 20)
        q = SM.talk(p, SM.MINA_X)
        if q["presses"] is not None:
            SM.go_yes(p, P, "yes")
            SM.release(t)
            res["B"] = record(t, n)
    finally:
        t.close()
    json.dump(res, open(os.path.join(out, "frames.json"), "w"))
    A, B = res["A"], res.get("B", [])
    for key in ("io", "mi", "psg", "pcm"):
        first = next((i for i in range(min(len(A), len(B))) if A[i][key] != B[i][key]), None)
        same = sum(A[i][key] == B[i][key] for i in range(min(len(A), len(B))))
        print("%-4s first differing frame %s, frames equal %d of %d" % (key, first, same, min(len(A), len(B))))
        if first is not None and key != "pcm":
            a, b = bytes.fromhex(A[first][key]), bytes.fromhex(B[first][key])
            print("     bytes", [("+0x%02X" % k, "%02X" % a[k], "%02X" % b[k]) for k in range(len(a)) if a[k] != b[k]][:16])
    for lo, hi in ((0, 120), (120, 240), (240, 360), (360, n)):
        if hi <= len(A) and hi <= len(B):
            avg = lambda R, k: sum(r[k] for r in R[lo:hi]) / (hi - lo)
            print("frames %3d-%3d  pcm rms A %.2f B %.2f   pcm diff-rms A %.2f B %.2f" % (
                lo, hi, avg(A, "pcm_rms"), avg(B, "pcm_rms"), avg(A, "pcm_drms"), avg(B, "pcm_drms")))
    print("problems", P)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 480)
