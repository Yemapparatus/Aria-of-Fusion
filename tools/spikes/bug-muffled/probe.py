#!/usr/bin/env python3
"""Spike (bug desk, 2026-11-28: a beta tester's report "extremely muffled audio when returning to the BSL from the
castle. Persists until a hard reset", with a video of Samus in the docking bay after the return). The Samus mode's
journey (tools/emu_checks/samus_mode.py: New as Samus under her ship, "To castle", the castle's start, Mina's "Return
to the station?", Yes) with the docking bay's sound recorded twice: after New (A) and after the return (B), the same
room, the same arrival. Each: the emulator's audio output for N frames (WAV), the sound registers and Fusion's
gMusicInfo header (mf structs/audio.h, IWRAM 0x030019D0) and track volumes.

    python3 tools/spikes/bug-muffled/probe.py [OUT_DIR] [IMAGE]   (default build/bug-muffled, the Samus mode image;
                                                                    IMAGE: any image with that journey, e.g. a seed's)
"""
import json
import os
import struct
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import sram_trace as T  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as SM  # noqa: E402

REGS = [("SOUNDCNT_L", 0x04000080), ("SOUNDCNT_H", 0x04000082), ("SOUNDCNT_X", 0x04000084),
        ("SOUNDBIAS", 0x04000088), ("TM0CNT_L", 0x04000100), ("TM0CNT_H", 0x04000102),
        ("DMA1CNT_H", 0x040000C6), ("DMA2CNT_H", 0x040000D2)]
MUSIC_INFO = 0x030019D0
REGS_SHOWN = ("SOUNDCNT_L", "SOUNDCNT_H", "SOUNDCNT_X", "SOUNDBIAS")
LISTEN = int(os.environ.get("PROBE_LISTEN", "240"))


def snap(t):
    r = {k: "0x%04X" % t.read(a, 16) for k, a in REGS}
    m = bytes(t.mem(MUSIC_INFO, 0x24))
    r["mi"] = m.hex()
    r["reverb"], r["maxch"], r["volume"], r["freqIndex"] = m[4], m[5], m[6], m[7]
    r["volumeDownFlag"] = m[0xB]
    r["sampleRate"] = struct.unpack_from("<H", m, 0x12)[0]
    r["musicTrack"] = struct.unpack_from("<H", m, 0x1C)[0]
    return r


def listen(t, out, name, n, fire=False):
    """n frames of the emulator's audio output; with fire, B pressed 4 frames in every 16 (her beam)."""
    raw = os.path.abspath(os.path.join(out, "audio-%s.raw" % name))
    t.audio_start(raw)
    t.keys("none")
    if fire:
        for i in range(n):
            t.keys("B" if i % 16 < 4 else "none")
            t.run(1)
        t.keys("none")
    else:
        t.run(n)
    t.audio_stop()
    d = open(raw, "rb").read()
    os.remove(raw)
    v = struct.unpack("<%dh" % (len(d) // 2), d)
    rate = round(len(v) / 2 / n * 59.7275)
    with wave.open(os.path.join(out, "audio-%s.wav" % name), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(d)
    mono = [(v[i] + v[i + 1]) / 2 for i in range(0, len(v) - 1, 2)]
    rms = (sum(x * x for x in mono) / max(1, len(mono))) ** 0.5
    diff = [mono[i] - mono[i - 1] for i in range(1, len(mono))]
    drms = (sum(x * x for x in diff) / max(1, len(diff))) ** 0.5
    return {"rate": rate, "samples": len(mono), "rms": round(rms, 1), "diff_rms": round(drms, 1),
            "bright": round(drms / rms, 4) if rms else None}


def main(out, image=None):
    os.makedirs(out, exist_ok=True)
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json",
                     soma_pickups="seeds/soma-pickups.json"))
    img = image or C.build_variant("bug-muffled-samus-mode", units="all", front_end=True, hero_screen=True,
                                   hero_units=True, links=sm["links"], **opts)[0]
    res, P = {"image": img}, []
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=110)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        res["A_release"] = SM.release(t)
        res["A"] = snap(t)
        res["A"]["audio"] = listen(t, out, "A-new", LISTEN)
        res["A"]["after"] = snap(t)
        res["A"]["fire"] = listen(t, out, "A-fire", LISTEN, fire=True)
        t.shot(os.path.join(out, "A.png"))
        res["boarding"], res["departure"] = SM.board_and_depart(t, out, None)
        for i in range(400):
            t.run(1)
            if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and t.read(C.A_LOCK, 8):
                break
        for _ in range(30):
            p.press("A", 4, 12)
        p.press("START", 4, 20)
        res["castle"] = snap(t)
        q = SM.talk(p, SM.MINA_X)
        res["question"] = q
        if q["presses"] is not None:
            res["yes"] = SM.go_yes(p, P, "yes")
            res["B_release"] = SM.release(t)
            res["B"] = snap(t)
            res["B"]["audio"] = listen(t, out, "B-return", LISTEN)
            res["B"]["after"] = snap(t)
            res["B"]["fire"] = listen(t, out, "B-fire", LISTEN, fire=True)
            t.shot(os.path.join(out, "B.png"))
    finally:
        t.close()
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    if "castle" in res:
        print("castle", {x: res["castle"][x] for x in REGS_SHOWN})
    for k in ("A", "B"):
        if k in res:
            r = res[k]
            print(k, {x: r[x] for x in r if x not in ("mi", "after")})
            print("  after", {x: r["after"][x] for x in r["after"] if x != "mi"})
    print("problems", P)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(C.projconfig.ROOT, "build", "bug-muffled"),
         sys.argv[2] if len(sys.argv) > 2 else None)
