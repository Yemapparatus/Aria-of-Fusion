#!/usr/bin/env python3
"""cross-sound independent verification, Fusion host during play.

Runs the game's own SoundPlay -> InitTrack path instead of RAM pokes. IMAGE is a cold-boot-arrival
build (Samus starts in a station room with its music). In a copy under build/verify-cross-sound/
("foreign"), sSoundDataEntries[0xC8] (normal beam, vanilla table 0x080A8D3C, group 3) is pointed at
Aria's swing header 201 (vanilla 0x083998E8, combined through tools/layout.py). Samus fires (B)
with the room music playing. Every frame: Fusion's PCM buffer (gMusicInfo 0x030019D0 +0xBC4,
2 x 1584 B, ref/mf include/structs/audio.h) and its 11 sound channels. "native" runs the
unpatched image with identical inputs.

usage: verify_fusion_gameplay.py IMAGE native|foreign
Output: build/verify-cross-sound/fusion-<mode>/"""
import json, os, pathlib, shutil, struct, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import emu  # noqa: E402

MI = 0x030019D0
PCM, CH = MI + 0xBC4, MI + 0x1824
TRK3 = 0x03005430  # sMusicTrackDataRom[3].pTrack


def main():
    img, mode = sys.argv[1], sys.argv[2]
    out = ROOT / "build/verify-cross-sound" / ("fusion-" + mode)
    out.mkdir(parents=True, exist_ok=True)
    if mode == "foreign":
        hdr = int(subprocess.check_output([sys.executable, str(ROOT / "tools/layout.py"), "aria", "0x083998E8"],
                                          text=True).split()[0], 16)
        dst = ROOT / "build/verify-cross-sound/fusion-foreign.gba"
        shutil.copyfile(img, dst)
        with open(dst, "r+b") as f:
            f.seek(0x0A8D3C + 8 * 0xC8)
            f.write(struct.pack("<I", hdr))
        img = str(dst)
    r = emu.Runner(img, aos=False)
    log = {"image": os.path.relpath(img, ROOT), "mode": mode, "frames": []}
    try:
        r.run(420)
        r.shot(str(out / "start.png"))
        log["start_frame"] = r.frame()
        script = [("pre", "0x0", 10), ("B", "B", 4), ("after-B", "0x0", 56)]
        n = 0
        for tag, k, cnt in script:
            r.keys(k)
            for _ in range(cnt):
                r.run(1)
                r.cmd('dump 0x%X %d "%s"' % (PCM, 2 * 1584, out / ("pcm-%03d.bin" % n)))
                ch = []
                for c in range(11):
                    b = CH + 0x34 * c
                    st = r.read(b, 8)
                    if st:
                        ch.append({"ch": c, "st": st, "type": r.read(b + 1, 8), "wav": hex(r.read(b + 0x14)),
                                   "cur": hex(r.read(b + 0x20)), "vars": hex(r.read(b + 0x28))})
                log["frames"].append({"n": n, "tag": tag, "chans": ch, "p0_status": hex(r.read(0x03005530, 8)),
                                      "reverb": r.read(MI + 0x3, 8), "trk3_hdr": hex(r.read(TRK3 + 0x10))})
                n += 1
        r.shot(str(out / "end.png"))
        log["fail"] = r.fail
    finally:
        log["report"] = r.close().get("result")
    (out / "log.json").write_text(json.dumps(log, indent=1))
    print(json.dumps({k: v for k, v in log.items() if k != "frames"}))


if __name__ == "__main__":
    main()
