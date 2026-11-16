#!/usr/bin/env python3
"""samus-mode spike (the lead, 2026-11-16: "a constant highish pitched scratch behind the normal space jump sound";
neither listening trial of m7-sixth-report.md 19 removed it). Records what the emulator puts out (the tracer's
"audio" command: mGBA's own output samples) while Samus spins with the Screw Attack, in the castle (Aria's driver
playing her Fusion sound) and in the station (Fusion's own engine), on the MARS demo image, and compares them.

Each place: the music faded out first (Aria: player 0's fade fields, as m4aMPlayFadeOut writes them; Fusion: every
track group's fade but her movement sounds' (2), as mf ApplyMusicSoundFading writes it), then BASE frames standing (the room's own sound), FRAMES frames
of spin (DIR held, A pressed every TAP frames), AFTER frames let go. Writes build/samus-mode/spinaudio/<place>.wav
(the three parts in a row) and prints each part's level by frequency band.
WHERE=castle|station|both. ROOM/AT: the castle room (default the Arena's shaft 08-05; 07-33 at 80,1150 lets her spin
without landing). MUTE=0 keeps the music. SUITSET/SUITCLR: bits of her suitMiscStatus set and cleared (default Space
Jump and Screw Attack on; SUITSET=4 SUITCLR=8 for the Space Jump alone, sound 0x6F). Per-frame logs, one at a time:
LOG=1 her pose and sound requests (station: track group 2), CHANS=1 Aria's busy channels and their players, PSG=1 the
noise channel's registers, TRACK=P,T one Aria track's bytes, PROF=f,... the code that ran in those frames (the
tracer's prof). m7-sixth-report.md 20."""
import cmath
import math
import os
import struct
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402,F401
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

E = os.environ.get
WHERE = E("WHERE", "both")
room = [int(v) for v in E("ROOM", "08-05").split("-")]
at = [int(v) for v in E("AT", "120,620").split(",")]
TAP, FRAMES, BASE, AFTER = int(E("TAP", "14")), int(E("FRAMES", "240")), int(E("BASE", "120")), int(E("AFTER", "60"))
DIR = E("DIR", "RIGHT")
MUTE = E("MUTE", "1") != "0"
img = E("IMG") or os.path.join(TOOLS, "..", "build", "demo-mars", "combined.gba")
out = os.path.join(TOOLS, "..", "build", "samus-mode", "spinaudio")
os.makedirs(out, exist_ok=True)

SB = 0x02035800 - 0x03000000          # her Fusion IWRAM as kept in the castle (samus.c's swap buffer)
SUIT_MISC = 0x0300131C                 # mf gEquipment.suitMiscStatus
SUIT_SET = int(E("SUITSET", "0x0C"), 0)   # bits set in her suitMiscStatus: SMF_SPACE_JUMP 4 | SMF_SCREW_ATTACK 8
SUIT_CLR = int(E("SUITCLR", "0"), 0)      # and cleared (SUITSET=4 SUITCLR=8: Space Jump without the Screw Attack)
F_TRACKS = [0x03005530, 0x03005470, 0x030055B0, 0x03005430, 0x030054F0, 0x030055F0, 0x030054B0, 0x03005570]
# Fusion's track groups' RAM (sMusicTrackDataRom, read from the image): flags +0, maybe_volume +6, fadingTimer +8;
# all but group 2 (her movement sounds, 0x70 among them) are faded as mf ApplyMusicSoundFading does
A_MPLAY_TABLE = 0x0827CCD8             # cvaos gMPlayTable (vanilla Aria address): player 0's info pointer first
BANDS = [(0, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 6000), (6000, 8000), (8000, 11000),
         (11000, 16384)]


def record(t, p, name, frames, keys_of, castle):
    raw = os.path.join(out, "%s.raw" % name)
    t.audio_start(raw)
    log = []
    prof = [int(v) for v in E("PROF", "").split(",") if v] if name.endswith("-spin") else []
    for f in range(frames):
        t.keys(keys_of(f))
        if f in prof:
            # the code that ran in this frame, by 16-byte block (the tracer's prof), to find who starts a sound
            t.cmd("prof 1 %s" % os.path.join(out, "prof-%s-%d.txt" % (name, f)))
        else:
            p.run(1)
        if E("TRACK") and castle:
            # one track of an Aria player, bytes 0x00-0x1F (cvaos MP2KTrack: key 5, keyShiftCalculated 8,
            # pitchCalculated 9, modCalculated 0x16, modDepth 0x17, modType 0x18, lfoSpeed 0x19, lfoSpeedCounter 0x1A,
            # lfoDelay 0x1B, lfoDelayCounter 0x1C) and the noise channel's NR43
            pl, tk = [int(v) for v in E("TRACK").split(",")]
            tr = t.read(layout_aria(A_MPLAY_TABLE) + 12 * pl + 4, 32) + 0x50 * tk
            log.append("%d:%s nr43 %02X" % (f, t.mem(tr, 0x20).hex(), t.read(0x0400007C, 8)))
        elif E("PSG"):
            # the noise channel as the hardware has it: SOUNDCNT_X's channel-on bits, NR42 (envelope) and NR43
            log.append("%d:on%X nr42 %02X nr43 %02X" % (f, t.read(0x04000084, 8) & 0xF, t.read(0x04000079, 8),
                                                        t.read(0x0400007C, 8)))
        elif E("LOG"):
            # her pose; the castle: her sound requests taken (sound.c LOG_N) and the last one; the station: track
            # group 2's flags and header (her movement sounds)
            if castle and E("CHANS"):
                log.append("%d:%s" % (f, chans(t)))
            elif castle:
                n = t.read(0x0203F31F, 8)
                log.append("%d:p%02X n%d %04X" % (f, t.read(SB + 0x03001245, 8), n,
                                                  t.read(0x0203F3C0 + 2 * ((n - 1) & 15), 16)))
            else:
                log.append("%d:p%02X f%02X %08X" % (f, t.read(0x03001245, 8), t.read(F_TRACKS[2], 8),
                                                     t.read(F_TRACKS[2] + 0x10, 32)))
    if log:
        print(name, " | ".join(log))
    r = t.audio_stop()
    with open(raw, "rb") as fh:
        d = fh.read()
    os.remove(raw)
    return d, r


PLAYERS = None


def chans(t):
    """Aria's busy channels: DirectSound (SoundInfo +0x50, 12 x 0x40) and CGB (*(SoundInfo +0x1C), 4 x 0x40): status,
    envelope volume, right/left volume, the sample's game and address, the player whose track it plays."""
    global PLAYERS
    L = layout.load()
    if PLAYERS is None:
        tab = L.to_combined("aria", A_MPLAY_TABLE)
        PLAYERS = []
        for i in range(8):
            tr, nt = t.read(tab + 12 * i + 4, 32), t.read(tab + 12 * i + 8, 8)
            PLAYERS.append((tr, tr + 0x50 * nt))
    si = t.read(0x03007FF0, 32)
    res = []
    for kind, base, n in (("d", si + 0x50, 12), ("c", t.read(si + 0x1C, 32), 4)):
        for c in range(n):
            ch = base + 0x40 * c
            st = t.read(ch, 8)
            if not st:
                continue
            wav = t.read(ch + 0x24, 32)
            g, v = L.from_combined(wav) if 0x08000000 <= wav < 0x0A000000 else ("ram", wav)
            tr = t.read(ch + 0x2C, 32)
            pl = next((i for i, (a, b) in enumerate(PLAYERS) if a <= tr < b), "?")
            hdr = ""
            if pl != "?" and g == "aria":
                info = t.read(L.to_combined("aria", A_MPLAY_TABLE) + 12 * pl, 32)
                hg, hv = L.from_combined(t.read(info, 32))
                hdr = " H%s%08X" % ((hg or "x")[0], hv)
            res.append("%s%d st%02X env%d v%d/%d %s%08X P%s%s" % (kind, c, st, t.read(ch + 9, 8), t.read(ch + 2, 8),
                                                              t.read(ch + 3, 8), (g or "x")[0], v, pl, hdr))
    return ";".join(res) or "-"


def spin_keys(f):
    k = "A" if f % TAP < 4 else ""
    return "+".join(x for x in (DIR, k) if x) or "none"


def fft(a):
    n = len(a)
    if n == 1:
        return a
    ev, od = fft(a[0::2]), fft(a[1::2])
    out_ = [0] * n
    for k in range(n // 2):
        w = cmath.exp(-2j * math.pi * k / n) * od[k]
        out_[k], out_[k + n // 2] = ev[k] + w, ev[k] - w
    return out_


def bands(d, rate, N=2048):
    s = struct.unpack("<%dh" % (len(d) // 2), d)
    mono = [(s[i] + s[i + 1]) / 2.0 for i in range(0, len(s) - 1, 2)]
    hann = [0.5 - 0.5 * math.cos(2 * math.pi * i / (N - 1)) for i in range(N)]
    acc = [0.0] * (N // 2)
    nwin = 0
    for st in range(0, len(mono) - N, N):
        X = fft([mono[st + i] * hann[i] for i in range(N)])
        for k in range(N // 2):
            acc[k] += abs(X[k]) ** 2
        nwin += 1
    nwin = max(nwin, 1)
    res = []
    for lo, hi in BANDS:
        e = sum(acc[k] for k in range(N // 2) if lo <= k * rate / N < hi) / nwin
        res.append(10 * math.log10(e + 1e-9))
    peaks = sorted(((acc[k] / nwin, k * rate / N) for k in range(N // 2) if k * rate / N >= 2000), reverse=True)[:6]
    return res, [(round(f), round(10 * math.log10(e + 1e-9), 1)) for e, f in peaks]


def wav(name, parts, rate):
    path = os.path.join(out, "%s.wav" % name)
    w = wave.open(path, "wb")
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(rate)
    for d in parts:
        w.writeframes(d)
    w.close()
    return path


def place(name):
    t = T.Tracer(img, os.path.join(out, "tmp-" + name), timeout=120)
    p = AP.Play(t, [])
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, [], "New")
        W.ride_in(p, [], "r")
        if name == "castle":
            W.step_off_and_board(p, 0, [], "b")
            W.elevator_to_castle(p, [], "c")
            p.run(100)
            aria_room_request(t, room[0], room[1], at[0], at[1])
            p.run(60)
            a = SB + SUIT_MISC
            t.write(a, 8, (t.read(a, 8) | SUIT_SET) & ~SUIT_CLR)
            if MUTE:
                info = t.read(layout_aria(A_MPLAY_TABLE), 32)
                t.write(info + 0x24, 16, 1)
                t.write(info + 0x26, 16, 1)
                t.write(info + 0x28, 16, 256)
        else:
            p.run(30)
            t.write(SUIT_MISC, 8, (t.read(SUIT_MISC, 8) | SUIT_SET) & ~SUIT_CLR)
            if MUTE:
                p.run(60)
                fls = []
                for g, tr in enumerate(F_TRACKS):
                    fl = t.read(tr, 8)
                    fls.append("%d:0x%02X" % (g, fl))
                    if g != 2 and fl & 2 and not fl & 0xF8:
                        t.write(tr, 8, fl | 8)
                        t.write(tr + 6, 16, 0xFFFF)
                        t.write(tr + 8, 16, 0xFFFF // 16)
                print(name, "track group flags before the fade", " ".join(fls))
        p.run(60)
        castle = name == "castle"
        if castle:
            si = t.read(0x03007FF0, 32)
            L = layout.load()
            print(name, "SoundInfo 0x%08X" % si, " ".join("+0x%X %s 0x%08X" % ((o,) + L.from_combined(t.read(si + o, 32) & ~1))
                                                     for o in (0x20, 0x28, 0x2C, 0x30)))
        print(name, "SOUNDCNT_L 0x%04X SOUNDCNT_H 0x%04X SOUNDCNT_X 0x%04X SOUNDBIAS 0x%04X" % tuple(
            t.read(a, 16) for a in (0x04000080, 0x04000082, 0x04000084, 0x04000088)))
        base, r0 = record(t, p, name + "-base", BASE, lambda f: "none", castle)
        spin, r1 = record(t, p, name + "-spin", FRAMES, spin_keys, castle)
        after, r2 = record(t, p, name + "-after", AFTER, lambda f: "none", castle)
        rate = round(r1["samples"] * 59.7275 / FRAMES)
        print(name, "samples per frame %.1f, interval %d, rate ~%d" % (r1["samples"] / FRAMES, r1["interval"], rate))
        path = wav(name, [base, spin, after], rate)
        print(name, "wav", path)
        for part, d in (("base", base), ("spin", spin), ("after", after)):
            b, pk = bands(d, rate)
            print(name, part.ljust(5), " ".join("%5.1f" % x for x in b), "peaks>=2k", pk)
    finally:
        t.close()


def layout_aria(addr):
    return layout.load().to_combined("aria", addr)


print("bands (Hz):", " ".join("%d-%d" % b for b in BANDS))
for nm in (("castle", "station") if WHERE == "both" else (WHERE,)):
    place(nm)
