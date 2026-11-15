#!/usr/bin/env python3
"""title-screen spike: the title's music against each game's own title, sequencer state frame by frame.

"Vanilla" here is the game itself on its own title screen, run from a selector image of this project (front end
off: the kernel only chooses the engine at power-on; SELECT held -> Aria), so the ROM is the same image and every
pointer compares as it is. "Ours" is a front-end image with the theme forced. In each, from the first frame the
song's header is in its player, FRAMES frames of the sequencer are recorded: for Fusion the track group holding
MUSIC_TITLE (its TrackData's first 0x10 bytes and every track's 0x50-byte variables), for Aria music player 0
(its 0x40-byte info and its seven 0x50-byte tracks). Prints the first frame that differs, if any.

    python3 tools/spikes/title-screen/vs_vanilla.py [fusion|aria|both] [FRAMES]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "title-screen", "vs-vanilla")
F_TRACK_ROM, F_ENTRIES, F_TITLE = 0x080A8CDC, 0x080A8D3C, 0x4A
A_MPLAY_TABLE, A_SONGS, A_TITLE = 0x0827CCD8, 0x0827CD38, 27


def fusion_state(t, want):
    for g in range(8):
        trk = t.read(F_TRACK_ROM + 12 * g)
        if t.read(trk + 0x10) == want and t.read(trk, 8) & 2:
            n = t.read(trk + 1, 8)
            return bytes(t.mem(trk, 0x10)) + bytes(t.mem(t.read(trk + 0x18), 0x50 * n)), g
    return None, None


def aria_state(t, L, want):
    tab = L.to_combined("aria", A_MPLAY_TABLE)
    info, trk, n = t.read(tab), t.read(tab + 4), t.read(tab + 8, 8)
    if t.read(info) != want:
        return None, None
    return bytes(t.mem(info, 0x40)) + bytes(t.mem(trk, 0x50 * n)), 0


def record(img, out, tag, game, frames, keys=None, maxf=3000, skip=False):
    L = C.layout.load()
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=58)
    rows, start = [], None
    try:
        t.sram_load(b"\x00" * T.SRAM_SIZE)
        if keys:
            t.keys(keys)
        t.cmd("reset")
        want = t.read(F_ENTRIES + 8 * F_TITLE) if game == "fusion" else \
            t.read(L.to_combined("aria", A_SONGS) + 8 * A_TITLE)
        for i in range(maxf):
            t.run(1)
            if keys and i == 40:
                t.keys("none")
            if skip and i % 90 in (60, 63):   # skip Fusion's intro to its title
                t.keys("START" if i % 90 == 60 else "none")
            s, g = fusion_state(t, want) if game == "fusion" else aria_state(t, L, want)
            if s is not None:
                start = i
                rows.append(s)
                break
        for _ in range(frames - 1):
            t.run(1)
            s, _ = fusion_state(t, want) if game == "fusion" else aria_state(t, L, want)
            rows.append(s)
    finally:
        t.close()
    return start, rows


def compare(game, frames):
    os.makedirs(OUT, exist_ok=True)
    van, _ = C.build_variant("title-vanilla-selector", units="all")
    ours, _ = F.image("title-music-%d" % (1 if game == "fusion" else 2),
                      defines={"AOF_KFRONT_TEST_THEME": 1 if game == "fusion" else 2})
    s0, a = record(van, OUT, game + "-vanilla", game, frames, keys="SELECT" if game == "aria" else None,
                   skip=game == "fusion")
    s1, b = record(ours, OUT, game + "-ours", game, frames)
    print("%s: song first seen at frame %r (vanilla) and %r (ours); %d and %d frames recorded"
          % (game, s0, s1, len(a), len(b)))
    for shift in (0, -1, 1):
        diff = [k for k in range(min(len(a), len(b)) - 1) if a[k + max(shift, 0)] != b[k + max(-shift, 0)]]
        print("  shift %+d: %d of %d frames differ%s" % (shift, len(diff), min(len(a), len(b)) - 1,
                                                       (", first %d" % diff[0]) if diff else ""))
        if diff and shift == 0:
            k = diff[0]
            x, y = a[k], b[k]
            if x and y:
                print("    frame %d: bytes differ at %s" % (k, [hex(i) for i in range(min(len(x), len(y)))
                                                               if x[i] != y[i]][:12]))


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    for g in ("fusion", "aria"):
        if which in (g, "both"):
            compare(g, n)
