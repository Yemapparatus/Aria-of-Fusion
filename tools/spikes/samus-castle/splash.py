#!/usr/bin/env python3
"""samus-castle spike: what Aria does when its own hero enters water -- which objects it creates and which sound it
starts -- so that her entering the same water can do the same (m5-samus-water.md 4, "No splash, no sound").

Soma, New as SOMA in the demo image, put on 00-05's platform by Aria's room request, walks LEFT off it into the pool
(the surface is y 400). Every frame: his feet's y, every slot 0x01-0xCF whose update pointer changed (new or gone),
and Aria's eight music players' song headers, mapped back to song ids through its song table.
    python3 tools/spikes/samus-castle/splash.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-castle", "splash")
P0, SLOT, CAM_X, CAM_Y = 0x020004E4, 0x84, 0x0200A09A, 0x0200A09E
MPLAY_TABLE, SONGS = 0x0827CCD8, 0x0827CD38


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def main():
    L = C.layout.load()
    opts = dict(C.base_opts("mars-demo"))
    opts.update(W.starts())
    img, _ = C.build_variant("waterjump-demo-mars-demo", units="all", front_end=True, hero_screen=True,
                             hero_units=True, links=W.LINKS, **opts)
    P = []
    t = T.Tracer(img, os.path.join(OUT, "tmp"), timeout=58)
    p = AP.Play(t, P)
    delta = L.aria_delta
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 1, P, "New as SOMA")
        p.run(120)
        aria_room_request(t, 0, 5, 96, 380)             # left of the pool (its wall is at x 128)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(0x02000064, 8) == 1:
                break
        p.run(60)
        songs = L.to_combined("aria", SONGS)
        hdr_to_id = {}
        for i in range(0x200):
            h = t.read(songs + 8 * i)
            hdr_to_id.setdefault(h, i)
        tab = L.to_combined("aria", MPLAY_TABLE)
        infos = [t.read(tab + 12 * k) for k in range(8)]

        def slots():
            m = t.mem(P0, SLOT * 0xD0)
            return {e: int.from_bytes(m[e * SLOT:e * SLOT + 4], "little") for e in range(1, 0xD0)}

        def players():
            return [t.read(i) for i in infos]
        for e in range(0x1B, 0x49):                       # the pool's mermen out of the way
            if t.read(P0 + e * SLOT):
                t.write(P0 + e * SLOT, 32, 0)
        p.run(4)
        print("start: feet y %d x %d" % (s16(t.read(P0 + 0x46, 16)) + t.read(CAM_Y, 16),
                                         s16(t.read(P0 + 0x42, 16)) + t.read(CAM_X, 16)))
        prev_s, prev_p = slots(), players()
        t.keys("RIGHT")
        for f in range(90):
            t.run(1)
            y = s16(t.read(P0 + 0x46, 16)) + t.read(CAM_Y, 16)
            s, pl = slots(), players()
            new = {e: v for e, v in s.items() if v and v != prev_s.get(e)}
            snd = [(k, hdr_to_id.get(h, "?")) for k, h in enumerate(pl) if h != prev_p[k]]
            if f % 10 == 0:
                print("frame %2d feet y %d x %d" % (f, y, s16(t.read(P0 + 0x42, 16)) + t.read(CAM_X, 16)))
            if new or snd:
                print("frame %2d feet y %d: new %s; sounds %s" % (
                    f, y, {"0x%02X" % e: "0x%08X" % ((v & ~1) - delta if v & 0x08800000 == 0x08800000 else v)
                           for e, v in new.items()}, snd))
            prev_s, prev_p = s, pl
            if f == 40:
                t.keys("none")
    finally:
        t.close()


if __name__ == "__main__":
    main()
