#!/usr/bin/env python3
"""soma-menu spike (research only; round 5, the lead's notes of 2026-11-20): what his menu's sounds do on the station.
"No sound when consuming consumables in the menu" and "If you access the pause menu in Soma's landing pose, the sound
doesn't work".

The playtest image (soma-menu's build: `make samus-mode`'s options, MARS base). One tracer session: the station, Main
Deck room 8 through its door, soma_menu.give (Potions, HP 150). Then two trials:

  plain    START; DOWN, DOWN, A: ITEM USE; recorded: 30 quiet frames, A on the Potion (0xF8) and 40 frames, B (0xF0)
           and 40 frames.
  landing  B, B: play. A jump (A held 12 frames); on the frame his landing sound starts (sound.c SND_LAST 187, its
           count moved) START; then DOWN on the main page (0xF1) and 40 frames, recorded.
  lengths  B: play. How many frames group 2 plays each of his sounds 179, 185, 187, 169, 189 (started through sound.c's
           next-frame slot, SND +0xA4).
  hurt     a hit's sound (179) started the same way, START REACT (default 10) frames later, ITEM USE, A on the Potion
           and 40 frames, recorded.

Per frame: Fusion's track groups 2 and 4 (flags +0, header +0x10, unk_1E +0x1E: bit 0 set while Fusion's pause holds
the group, mf music_wrappers.c unk_3190), sound.c's started / refused / lost counters and the last song. Writes
build/soma-menu/menu-audio/<trial>.wav and log.json; prints each recorded part's level (RMS of the samples).
Results of 2026-11-20 (before lane E's 17b83b1): docs/design/m9-soma-menu.md 9.1-9.2.

    python3 tools/spikes/soma-menu/menu_audio.py [DEFINE ...]

A DEFINE argument builds the image with that define set (a mutation or a repair under test).
"""
import json
import math
import os
import struct
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_walker as SW  # noqa: E402
from emu_checks import soma_menu as SM  # noqa: E402
from emu_checks.soma_fixes_1119b import door_to  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(TOOLS, "..", "build", "soma-menu", "menu-audio")
TRACK_ROM = 0x080A8CDC          # mf sMusicTrackDataRom: 8 x 12 B, +0 the group's TrackData in RAM
SND = 0x030062C0                # sound.c: +0xA0 started (u16), +0xA2 refused, +0xA3 lost, +0xA6 last (u16)


def rms(raw):
    n = len(raw) // 2
    if not n:
        return 0.0
    s = struct.unpack("<%dh" % n, raw[:2 * n])
    return math.sqrt(sum(v * v for v in s) / n)


def main():
    defines = {d: 1 for d in sys.argv[1:]}
    os.makedirs(OUT, exist_ok=True)
    tag = "menu-audio" + ("-" + "-".join(sorted(defines)).lower() if defines else "")
    C.set_out(OUT)
    img, _ = _build(tag, defines)
    t = T.Tracer(img, os.path.join(OUT, "tmp"), timeout=150)
    groups = [t.read(TRACK_ROM + 12 * g, 32) for g in range(8)]
    watch = []
    for g in (2, 4):
        watch += [(groups[g], 8), (groups[g] + 0x10, 32), (groups[g] + 0x1E, 8)]
    watch += [(SND + 0xA0, 16), (SND + 0xA2, 8), (SND + 0xA3, 8), (SND + 0xA6, 16), (0x03001245, 8)]
    names = ["g2flags", "g2head", "g2paused", "g4flags", "g4head", "g4paused", "started", "refused", "lost", "last",
             "pose"]
    P, log, levels = [], {}, {}
    p = AP.Play(t, P)

    def rec(trial, part, script):
        raw = os.path.join(OUT, "%s-%s.raw" % (trial, part))
        t.audio_start(raw)
        rows = []
        for keys, n in script:
            t.keys(keys)
            got, _ = t.frames(n, watch)
            rows += [dict(zip(names, r["v"]), frame=r["frame"], keys=keys) for r in got]
        t.audio_stop()
        d = open(raw, "rb").read()
        os.remove(raw)
        levels["%s-%s" % (trial, part)] = round(rms(d), 1)
        log.setdefault(trial, []).extend(rows)
        return d

    def wav(trial, parts):
        with wave.open(os.path.join(OUT, "%s.wav" % trial), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(65536)
            w.writeframes(b"".join(parts))

    try:
        SW.to_station(t, p, P)
        SW.warp(t, 0, door_to(0, 8))
        t.run(60)
        SM.give(t)
        t.run(10)
        SM.press(t, "START", 40)
        SM.press(t, "DOWN", 8)
        SM.press(t, "DOWN", 8)
        SM.press(t, "A", 40)
        parts = [rec("plain", "quiet", [("none", 30)]), rec("plain", "potion", [("A", 2), ("none", 38)]),
                 rec("plain", "back", [("B", 2), ("none", 38)])]
        wav("plain", parts)
        SM.press(t, "B", 80)
        t.keys("A")
        t.run(12)
        t.keys("none")
        landed = None
        for f in range(120):
            n0, l0 = t.read(SND + 0xA0, 16), t.read(SND + 0xA6, 16)
            t.run(1)
            if t.read(SND + 0xA0, 16) != n0 and t.read(SND + 0xA6, 16) == 187:
                landed = f
                break
        log["landed_after"] = landed
        parts = [rec("landing", "open", [("START", 2), ("none", 40)]), rec("landing", "down", [("DOWN", 2),
                                                                                              ("none", 38)])]
        wav("landing", parts)
        SM.press(t, "B", 80)
        # how long each of his group-2 sounds plays (started through sound.c's next-frame voice slot, SND +0xA4)
        g2 = groups[2]
        lengths = {}
        for sid in (179, 185, 187, 169, 189):
            t.write(SND + 0xA4, 16, sid)
            t.run(1)
            n = 0
            while t.read(g2, 8) & 2 and n < 300:
                t.run(1)
                n += 1
            lengths[sid] = n
            t.run(20)
        log["lengths"] = lengths
        # a hit's sound (179, as soma_snd(HURT) starts it), then START REACT frames later, then a Potion
        react = int(os.environ.get("REACT", "10"))
        t.write(SND + 0xA4, 16, 179)
        t.run(1 + react)
        SM.press(t, "START", 40)
        SM.press(t, "DOWN", 8)
        SM.press(t, "DOWN", 8)
        SM.press(t, "A", 40)
        parts = [rec("hurt", "potion", [("A", 2), ("none", 38)])]
        wav("hurt", parts)
        SM.press(t, "B", 40)
        SM.press(t, "B", 80)
    finally:
        t.close()
    log["levels"] = levels
    with open(os.path.join(OUT, "log.json"), "w") as f:
        json.dump(log, f, indent=0)
    print(json.dumps(levels))
    print("landed after", landed, "lengths", log["lengths"])
    for trial in ("plain", "landing", "hurt"):
        prev = None
        for r in log[trial]:
            k = {n: r[n] for n in names}
            if k != prev:
                print(trial, r["frame"], r["keys"], " ".join("%s=%X" % (n, v) for n, v in k.items()))
            prev = k


def _build(tag, defines):
    import json as _j
    sm = _j.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json", soma_pickups="seeds/soma-pickups.json",
                     defines=defines or None))
    return C.build_variant(tag, units="all", front_end=True, hero_screen=True, hero_units=True, links=sm["links"],
                           **opts)


if __name__ == "__main__":
    main()
