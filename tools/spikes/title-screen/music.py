#!/usr/bin/env python3
"""title-screen spike: the title's music, read from each sound driver's own RAM (nobody can listen here: the tracer
has no audio output). For each theme, forced with AOF_KFRONT_TEST_THEME on a front-end image: power on over a blank
chip, wait for the screen, then for FRAMES frames record what the driver says -- the song it plays, its DMA and
master enable, and whether its PCM buffer moves and holds something other than silence.

    python3 tools/spikes/title-screen/music.py [fusion|aria|both] [FRAMES]
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402

OUT = os.path.join(ROOT, "build", "title-screen", "music")
K = F.KFRONT_RAM
# Fusion (mf linker.ld, include/structs/audio.h)
F_MUSIC = 0x030019D0
F_TRACK_ROM = 0x080A8CDC            # sMusicTrackDataRom: 8 x 12 B, +0 the group's TrackData (RAM)
F_ENTRIES = 0x080A8D3C              # sSoundDataEntries: 8 B per id, +0 the header
F_PCM, F_PCM_LEN = F_MUSIC + 0x24 + 768 * 4, 2 * 88 * 16
# Aria (cvaos linker.ld, m4a SoundInfo)
A_MPLAY0, A_SOUNDINFO, A_SONGS = 0x03005360, 0x030054F0, 0x0827CD38
A_PCM, A_PCM_LEN = A_SOUNDINFO + 0x350, 2 * 1584


def sample(t, theme, L):
    r = {"dma1": t.read(0x040000C6, 16), "soundcnt_x": t.read(0x04000084, 16), "frame": t.frame()}
    if theme == 1:
        trk = t.read(F_TRACK_ROM)
        r.update({"music_track": t.read(F_MUSIC + 0x1C, 16), "dma_count": t.read(F_MUSIC + 0x10, 8),
                  "group0_header": t.read(trk + 0x10), "group0_flags": t.read(trk, 8),
                  "want_header": t.read(F_ENTRIES + 8 * 0x4A)})
        pcm = t.mem(F_PCM, F_PCM_LEN)
    else:
        songs = L.to_combined("aria", A_SONGS)
        r.update({"player0_header": t.read(A_MPLAY0), "player0_status": t.read(A_MPLAY0 + 4),
                  "want_header": t.read(songs + 8 * 27), "ident": t.read(A_SOUNDINFO)})
        pcm = t.mem(A_PCM, A_PCM_LEN)
    r["pcm_sha1"] = hashlib.sha1(bytes(pcm)).hexdigest()[:10]
    r["pcm_nonzero"] = sum(1 for b in pcm if b not in (0, 0x80))
    return r


def run(theme, frames):
    L = C.layout.load()
    img, _ = F.image("title-music-%d" % theme, defines={"AOF_KFRONT_TEST_THEME": theme})
    t = F.tracer(img, OUT, "tmp-%d" % theme)
    rows = []
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        F.wait_screen(t, 200, title=True)
        st = t.mem(K + 0x2E, 10)
        print("theme", st[0], "playing", st[1], "roll 0x%08X" % int.from_bytes(st[2:6], "little"),
              "seq", int.from_bytes(st[6:10], "little"))
        for i in range(frames):
            t.run(1)
            if i % 10 == 0 or i < 4:
                rows.append(sample(t, theme, L))
        F.pass_title(t)
        t.run(10)
        rows.append(dict(sample(t, theme, L), at="files"))
    finally:
        t.close()
    for r in rows:
        print(r)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    for th, name in ((1, "fusion"), (2, "aria")):
        if which in (name, "both"):
            print("==", name)
            run(th, n)
