#!/usr/bin/env python3
"""cross-sound measurement, other direction: does Fusion's sound driver accept a song header
that sits in Aria's (relocated) half of the combined image?

No code is changed. Boots the image with no keys (the v0 selector starts Fusion), runs to
Fusion's title, then does by RAM writes what InitTrack 0x080045A8 does (read from
ref/mf asm/audio_internal.s) for track group 7 (gTrackData7 0x03005570, 1 track, variables
0x030047C0), pointing it at a chosen header. Records per frame the track flags, the track's
data pointer and every sound channel (gMusicInfo 0x030019D0 + 0x1824, 11 x 0x34 B, from
ref/mf include/structs/audio.h and linker.ld) whose pVariables is group 7's.

usage: fusion_plays_aria.py IMAGE HEADER label
"""
import json, os, pathlib, struct, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import emu  # noqa: E402

TRK, VARS = 0x03005570, 0x030047C0
CHANS = 0x030019D0 + 0x1824


def rom(img, addr, n):
    with open(img, "rb") as f:
        f.seek(addr - 0x08000000)
        return f.read(n)


def main():
    img, hdr, label = sys.argv[1], int(sys.argv[2], 0), sys.argv[3]
    out = ROOT / "build/cross-sound"
    word, vg = struct.unpack("<II", rom(img, hdr, 8))
    ntr = word & 0xFF
    parts = struct.unpack("<%dI" % ntr, rom(img, hdr + 8, 4 * ntr))
    res = {"image": os.path.relpath(img, ROOT), "header": hex(hdr), "tracks": ntr, "priority": (word >> 16) & 0xFF,
           "voicegroup": hex(vg), "parts": [hex(p) for p in parts], "frames": []}
    r = emu.Runner(img, aos=False)
    try:
        r.run(700)
        w = lambda a, b, v: r.cmd("write 0x%X %d %d" % (a, b, v))
        res["before"] = {"flags": hex(r.read(TRK)), "hdr": hex(r.read(TRK + 0x10)), "occupied": r.read(TRK + 0x1C, 8),
                         "vars": hex(r.read(TRK + 0x18))}
        w(TRK + 0x1C, 8, 1)
        w(TRK + 0x00, 32, ((word << 8) & 0xFFFFFF00) | 2)
        w(TRK + 0x14, 32, vg)
        w(TRK + 0x10, 32, hdr)
        w(TRK + 0x0C, 16, 0x100)
        for i, p in enumerate(parts[:1]):  # group 7 holds one track
            v = VARS + 0x50 * i
            for o in range(0, 0x50, 4):
                w(v + o, 32, 0)
            w(v + 0, 8, 1); w(v + 0x1A, 16, 0x0C02); w(v + 4, 32, 0x404000); w(v + 0x24, 32, p)
        w(TRK + 0x1C, 8, 0)
        for i in range(90):
            r.run(1)
            fr = {"f": i, "flags": r.read(TRK, 8), "data": hex(r.read(VARS + 0x24))}
            ch = []
            for c in range(11):
                b = CHANS + 0x34 * c
                if r.read(b + 0x28) == VARS and r.read(b, 8):
                    ch.append({"ch": c, "state": r.read(b, 8), "type": r.read(b + 1, 8),
                               "p14": hex(r.read(b + 0x14)), "p20": hex(r.read(b + 0x20))})
            fr["chans"] = ch
            res["frames"].append(fr)
        r.shot(str(out / ("emu-%s.png" % label)))
        res["fail"] = r.fail
    finally:
        res["report"] = r.close().get("result")
    res["frames_with_group7_channel"] = sum(1 for f in res["frames"] if f["chans"])
    res["group7_ptrs"] = sorted({(c["p14"], c["p20"]) for f in res["frames"] for c in f["chans"]})
    res["track_ended"] = any(f["flags"] & 2 == 0 for f in res["frames"])
    (out / ("emu-%s.json" % label)).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "frames"}))


if __name__ == "__main__":
    main()
