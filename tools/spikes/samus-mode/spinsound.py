#!/usr/bin/env python3
"""samus-mode spike (the lead, 2026-11-16: "a constant highish pitched scratch behind the normal space jump sound").
Samus on the MARS demo image in a tall room (ROOM, AT; default the Arena's shaft 08-05 at its bottom), A pressed to
jump and pressed again every TAP frames in the air (her Space Jump), FRAMES frames; every sound request her code made
(sound.c's ring of the last 16, EWRAM 0x0203F3C0: op << 12 | id) sampled every frame, and Aria's music players' status
words, printed as they change. DIR= a direction held throughout (a spin jump needs one). SUIT= writes her suitMisc (e.g. 0x00 to leave the Screw Attack out: bit 3).
CHANS=N lists Aria's busy sound channels (SoundInfo at 0x03007FF0: status, sample) and its reverb byte (+5) every
N frames, AFTER=M frames more with the keys let go. IMG= another image (the trial images of m7-sixth-report.md 19
are built as in that section)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402,F401
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import sram_trace as T  # noqa: E402

E = os.environ.get
room = [int(v) for v in E("ROOM", "08-05").split("-")]
at = [int(v) for v in E("AT", "120,620").split(",")]
tap, frames = int(E("TAP", "14")), int(E("FRAMES", "180"))
img = E("IMG") or os.path.join(TOOLS, "..", "build", "demo-mars", "combined.gba")
out = os.path.join(TOOLS, "..", "build", "samus-mode", "spinsound")
os.makedirs(out, exist_ok=True)
SND = 0x0203F300
PLAYERS = [0x03005360 + 0x40 * i for i in range(8)]   # (unused unless the layout below is right)
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=90)
p = AP.Play(t, [])
try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, 0, [], "New")
    W.ride_in(p, [], "r")
    W.step_off_and_board(p, 0, [], "b")
    W.elevator_to_castle(p, [], "c")
    p.run(100)
    aria_room_request(t, room[0], room[1], at[0], at[1])
    p.run(60)
    if E("SUIT") is not None:
        a = 0x02035800 + (0x03001310 - 0x03000000) + 0x0C
        t.write(a, 8, int(E("SUIT"), 0))
        p.run(4)
    n0 = t.read(SND + 0x1F, 8)
    seen = []
    last_n = n0
    poses = set()
    for f in range(frames):
        d = E("DIR", "")
        k = "A" if f % tap < 4 else ""
        t.keys("+".join(x for x in (d, k) if x) or "none")
        p.run(1)
        poses.add(t.read(0x02035800 + 0x1245, 8))
        n = t.read(SND + 0x1F, 8)
        while last_n != n:
            v = t.read(SND + 0xC0 + 2 * (last_n & 15), 16)
            seen.append((f, "%s 0x%03X" % ({0: "play", 1: "stop", 2: "stopall"}.get(v >> 12, str(v >> 12)), v & 0xFFF)))
            last_n = (last_n + 1) & 0xFF
        if f in (60, 120):
            t.shot(os.path.join(out, "f%d.png" % f))
        if E("CHANS") and f % int(E("CHANS")) == 0:
            si = t.read(0x03007FF0, 32)
            ch = []
            for c in range(12):
                base = si + 0x50 + 0x40 * c
                st = t.read(base, 8)
                if st:
                    ch.append("c%d st%02X wav%08X" % (c, st, t.read(base + 0x24, 32)))
            print(f, "keys", "A" if f % tap < 4 else "-", "reverb", t.read(si + 5, 8), ch, flush=True)
    t.keys("none")
    for f in range(int(E("AFTER", "0"))):
        p.run(1)
        if E("CHANS") and f % int(E("CHANS")) == 0:
            si = t.read(0x03007FF0, 32)
            ch = []
            for c in range(12):
                base = si + 0x50 + 0x40 * c
                st = t.read(base, 8)
                if st:
                    ch.append("c%d st%02X wav%08X" % (c, st, t.read(base + 0x24, 32)))
            print("after", f, "reverb", t.read(si + 5, 8), ch, flush=True)
    print("poses", sorted(hex(x) for x in poses))
    print("y", W.a_room(t), "requests", len(seen))
    for s in seen:
        print(" ", s)
finally:
    t.close()
