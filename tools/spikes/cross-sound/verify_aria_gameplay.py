#!/usr/bin/env python3
"""cross-sound independent verification, Aria host during play.

Unlike aria_plays_fusion.py (title screen, RAM pokes that imitate MPlayStart), this runs the
game's own call path: it copies the combined image to build/verify-cross-sound/ and, in that
copy only, points two gSongTable entries (relocated table, vanilla 0x0827CD38) at Fusion headers:
  id 201 (Soma's swing, player 2) -> Fusion normal beam 0x0827D2B4
  id 185 (Soma's jump, player 4)  -> Fusion morph ball 0x0827C8F4 (voice type 0x20)
Soma then attacks (B) and jumps (A) in the first castle rooms with the room's music playing,
so the real PlaySong -> StartSong -> MPlayStart runs. Every frame it dumps Aria's PCM buffer
(SoundMixerState +0x350, 2 x 1584 B) and the DirectSound channels (status, type, wav,
current, count). Run once with the patched copy ("foreign") and once with the unpatched
image ("native"): identical inputs, so the PCM must be identical until the key press.

usage: verify_aria_gameplay.py IMAGE native|foreign|foreign20|foreigndie
Output: build/verify-cross-sound/aria-<mode>/ (pcm per frame, log.json). Image copy is git-ignored.
"""
import json, os, pathlib, shutil, struct, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/emu_checks"))
import _common as C  # noqa: E402
import subprocess  # noqa: E402

PATCH = {201: 0x0827D2B4, 185: 0x0827C8F4}   # Aria id -> Fusion header (Fusion half is at its vanilla base)
SI_PTR = 0x03007FF0
INFOS = [0x03005360, 0x030053E0, 0x03005420, 0x030054B0, 0x03005460, 0x030052E0, 0x03005320, 0x030053A0]


def combined(vaddr):
    return int(subprocess.check_output([sys.executable, str(ROOT / "tools/layout.py"), "aria", hex(vaddr)],
                                       text=True).split()[0], 16)


def main():
    img, mode = sys.argv[1], sys.argv[2]
    out = ROOT / "build/verify-cross-sound" / ("aria-" + mode)
    out.mkdir(parents=True, exist_ok=True)
    if mode.startswith("foreign"):
        if mode == "foreign20":  # id 201 -> Fusion morph ball (voice type 0x20) instead of the beam
            PATCH[201] = 0x0827C8F4
        if mode == "foreigndie":  # id 201 -> Fusion's Samus dying (5 tracks, reverb byte 0xD0)
            PATCH[201] = 0x0827CD60
        dst = ROOT / "build/verify-cross-sound" / ("aria-%s.gba" % mode)
        shutil.copyfile(img, dst)
        tbl = combined(0x0827CD38)
        with open(dst, "r+b") as f:
            for sid, hdr in PATCH.items():
                f.seek(tbl + 8 * sid - 0x08000000)
                f.write(struct.pack("<I", hdr))
        img = str(dst)
    r = C.Runner(img, aos=False)
    log = {"image": os.path.relpath(img, ROOT), "mode": mode, "frames": []}
    try:
        r.keys("SELECT"); r.run(30); r.keys("0x0")
        r.until(3000, C.A_GS, 8, "==", 1); r.until(3000, C.A_LOCK, 8, "==", 0); r.cmd("run 120")
        for _ in range(40):
            if r.read(C.A_GS, 8) == 2:
                break
            r.press("A", 4, 30)
        r.press("A", 4, 40); r.press("A", 4, 40)
        for _ in range(6):
            r.press("START", 4, 40)
            if r.until(300, C.A_GS, 8, "==", 4)[0]:
                break
            r.press("A", 4, 40)
        ctl = lambda: (r.read(C.A_GS, 8) == 4 and r.read(C.A_MENU, 8) == 1 and r.read(C.A_LOCK, 8) == 0
                       and r.read(C.A_PUPD) != 0)
        for _ in range(1000):
            if ctl():
                r.cmd("run 60")
                if ctl():
                    break
                continue
            r.press("B", 4, 30) if r.read(C.A_MENU, 8) == 6 else r.press("A", 2, 10)
        r.run(60)
        si = r.read(SI_PTR)
        log["sound_info"] = hex(si)
        log["num_chans"] = r.read(si + 6, 8)
        log["start_frame"] = r.frame()
        log["music_player0"] = {"header": hex(r.read(INFOS[0])), "status": hex(r.read(INFOS[0] + 4))}
        script = [("pre", None, 10), ("B", "B", 6), ("after-B", "0x0", 50), ("A", "A", 6), ("after-A", "0x0", 50)]
        n = 0
        for tag, k, cnt in script:
            if k:
                r.keys(k)
            for _ in range(cnt):
                r.run(1)
                r.cmd('dump 0x%X %d "%s"' % (si + 0x350, 2 * 1584, out / ("pcm-%03d.bin" % n)))
                ch = []
                for c in range(log["num_chans"]):
                    b = si + 0x50 + 0x40 * c
                    st = r.read(b, 8)
                    if st:
                        ch.append({"ch": c, "st": st, "type": r.read(b + 1, 8), "wav": hex(r.read(b + 0x24)),
                                   "cur": hex(r.read(b + 0x28)), "count": r.read(b + 0x18),
                                   "track": hex(r.read(b + 0x2C))})
                log["frames"].append({"n": n, "tag": tag, "chans": ch,
                                      "players": [hex(r.read(i)) for i in INFOS],
                                      "p0_status": hex(r.read(INFOS[0] + 4)),
                                      "reverb": r.read(si + 5, 8)})
                n += 1
        r.shot(str(out / "end.png"))
        log["fail"] = r.fail
    finally:
        log["report"] = r.close().get("result")
    (out / "log.json").write_text(json.dumps(log, indent=1))
    print(json.dumps({k: v for k, v in log.items() if k != "frames"}))


if __name__ == "__main__":
    main()
