#!/usr/bin/env python3
"""cross-sound measurement: does Aria's MP2K driver accept a song header that sits in
Fusion's half of the combined image?

No code is changed. The script boots an image to Aria's title (SELECT held 30 frames, as
the aria-boot check does), then does by RAM writes what MPlayStart does for music player
7 (1 track; RAM addresses from ref/cvaos src/m4a.c and sound/music_player_table.inc, not
relocated), pointing it at a chosen song header. It then runs frames and records, every
frame, the track's status and command pointer and every busy DirectSound channel's sample
pointer (SoundMixerState at *(0x03007FF0), chans at +0x50, 0x40 bytes each, wav at +0x24).

usage: aria_plays_fusion.py IMAGE HEADER [aos|noaos] [label]
Output: build/cross-sound/emu-<label>.json and a screenshot.
"""
import json, os, pathlib, struct, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import emu  # noqa: E402

A_GS, A_LOCK = 0x02000010, 0x0200001B   # tools/emu_checks/_common.py
INFO7, TRACK7 = 0x030053A0, 0x030027B0  # gMPlayInfo_7, gMPlayTrack_7
SOUND_INFO_PTR = 0x03007FF0


def rom_u32(img, addr):
    with open(img, "rb") as f:
        f.seek(addr - 0x08000000)
        return struct.unpack("<I", f.read(4))[0]


def rom_u8(img, addr):
    with open(img, "rb") as f:
        f.seek(addr - 0x08000000)
        return f.read(1)[0]


def main():
    img, hdr = sys.argv[1], int(sys.argv[2], 0)
    aos = len(sys.argv) > 3 and sys.argv[3] == "aos"
    label = sys.argv[4] if len(sys.argv) > 4 else "run"
    out = ROOT / "build/cross-sound"
    out.mkdir(parents=True, exist_ok=True)
    ntr, prio = rom_u8(img, hdr), rom_u8(img, hdr + 2)
    vg, part0 = rom_u32(img, hdr + 4), rom_u32(img, hdr + 8)
    res = {"image": os.path.relpath(img, ROOT), "header": hex(hdr), "tracks": ntr, "priority": prio,
           "voicegroup": hex(vg), "part0": hex(part0), "frames": []}
    r = emu.Runner(img, aos=aos)
    try:
        r.keys("SELECT"); r.run(30); r.keys("0x0")
        res["title"] = r.until(3000, A_GS, 8, "==", 1)
        res["unlock"] = r.until(3000, A_LOCK, 8, "==", 0)
        r.run(60)
        si = r.read(SOUND_INFO_PTR)
        res["sound_info"] = hex(si)
        res["num_chans"] = r.read(si + 6, 8)
        res["player7_before"] = {"header": hex(r.read(INFO7)), "status": hex(r.read(INFO7 + 4)),
                                 "lock": hex(r.read(INFO7 + 0x34)), "tracks": r.read(INFO7 + 8, 8)}
        # What MPlayStart does (ref/cvaos src/m4a.c MPlayStart), player 7 has 1 track.
        w = lambda a, b, v: r.cmd("write 0x%X %d %d" % (a, b, v))
        w(INFO7 + 0x34, 32, 0x68736D54)          # lock (ID_NUMBER+1) while we edit
        w(INFO7 + 0x04, 32, 0)                   # status
        w(INFO7 + 0x00, 32, hdr)                 # songHeader
        w(INFO7 + 0x30, 32, vg)                  # voicegroup
        w(INFO7 + 0x09, 8, prio)
        w(INFO7 + 0x0C, 32, 0)                   # clock
        w(INFO7 + 0x1C, 16, 150); w(INFO7 + 0x20, 16, 150); w(INFO7 + 0x1E, 16, 0x100)
        w(INFO7 + 0x22, 16, 0); w(INFO7 + 0x24, 16, 0)
        w(TRACK7 + 0x00, 8, 0xC0)                # MPT_FLG_EXIST | MPT_FLG_START
        w(TRACK7 + 0x20, 32, 0)                  # chan
        w(TRACK7 + 0x40, 32, part0)              # cmdPtr
        w(INFO7 + 0x34, 32, 0x68736D53)          # ID_NUMBER: unlock
        res["write_ack"] = r.read(INFO7) == hdr
        for i in range(90):
            r.run(1)
            fr = {"f": i, "trk_status": r.read(TRACK7, 8), "cmd": hex(r.read(TRACK7 + 0x40)),
                  "ply_status": hex(r.read(INFO7 + 4))}
            chans = []
            for c in range(res["num_chans"] or 0):
                base = si + 0x50 + 0x40 * c
                st = r.read(base, 8)
                if st:
                    chans.append({"ch": c, "status": st, "type": r.read(base + 1, 8),
                                  "wav": hex(r.read(base + 0x24)), "track": hex(r.read(base + 0x2C))})
            fr["chans"] = chans
            cgb = r.read(si + 0x1C)  # SoundMixerState.cgbChans, 4 x 0x40 B
            fr["cgb"] = [{"ch": c + 1, "status": r.read(cgb + 0x40 * c, 8), "type": r.read(cgb + 0x40 * c + 1, 8),
                          "track": hex(r.read(cgb + 0x40 * c + 0x2C))} for c in range(4)
                         if r.read(cgb + 0x40 * c, 8)]
            res["frames"].append(fr)
        r.shot(str(out / ("emu-%s.png" % label)))
        res["fail"] = r.fail
    finally:
        res["report"] = r.close().get("result")
    mine = [f for f in res["frames"] if any(c["track"] == hex(TRACK7) for c in f["chans"])]
    res["frames_with_player7_channel"] = len(mine)
    res["player7_wavs"] = sorted({c["wav"] for f in mine for c in f["chans"] if c["track"] == hex(TRACK7)})
    res["frames_with_player7_cgb"] = sum(1 for f in res["frames"] if any(c["track"] == hex(TRACK7) for c in f["cgb"]))
    res["player7_cgb_types"] = sorted({c["type"] for f in res["frames"] for c in f["cgb"] if c["track"] == hex(TRACK7)})
    res["track_ended"] =any(f["trk_status"] == 0 for f in res["frames"])
    (out / ("emu-%s.json" % label)).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "frames"}, indent=1))


if __name__ == "__main__":
    main()
