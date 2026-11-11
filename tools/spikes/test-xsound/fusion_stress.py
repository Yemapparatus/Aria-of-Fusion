#!/usr/bin/env python3
"""test-xsound: adversarial run of the xsound unit with Fusion as host.
usage: fusion_stress.py IMAGE LABEL MODE   (MODE: test = send commands, control = same frames and keys, no commands)
Every frame: PCM-buffer energy (gMusicInfo 0x030019D0 + 0xBC4, 2 x 1584 B, as verify_fusion_gameplay.py), busy mixer
channels with owner group, gMusicInfo.reverb (0x030019D4). Output build/test-xsound/<LABEL>.json."""
import json, pathlib, struct, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import emu  # noqa: E402

BOX, MI = 0x0203FF00, 0x030019D0
PCM, CH = MI + 0xBC4, MI + 0x1824
OUT = ROOT / "build/test-xsound"


def main():
    img, label, mode = sys.argv[1], sys.argv[2], sys.argv[3]
    data = open(img, "rb").read()
    own = {}
    for g in range(8):
        trk, var, mx = struct.unpack_from("<3I", data, 0x080A8CDC + 12 * g - 0x08000000)
        for k in range(mx & 0xFFFF):
            own[var + 0x50 * k] = g
    r = emu.Runner(img, aos=False)
    log = {"frames": [], "cmds": []}
    n = [0]
    tmp = OUT / ("pcm-%s.bin" % label)

    def frame(tag=""):
        r.run(1); n[0] += 1
        r.cmd('dump 0x%X %d "%s"' % (PCM, 2 * 1584, tmp))
        e = 0
        try:
            pcm = tmp.read_bytes()
            e = sum(abs(x - 256 if x > 127 else x) for x in pcm)
        except OSError:
            pass
        groups = []
        for c in range(11):
            b = CH + 0x34 * c
            if r.read(b, 8):
                groups.append(own.get(r.read(b + 0x28), -1))
        log["frames"].append({"n": n[0], "tag": tag, "pcm_energy": e, "groups": groups, "reverb": r.read(MI + 4, 8)})

    def send(code, a1=0, a2=0, a3=0, tag=""):
        if mode == "test":
            for off, v in ((1, a1), (2, a2), (3, a3), (13, 0), (12, 0x58), (0, code)):
                r.cmd("write 0x%X 8 %d" % (BOX + off, v))
        frame(tag)
        res = {"tag": tag, "frame": n[0], "box0_after1": r.read(BOX, 8), "status": r.read(BOX + 4, 8),
               "slot": r.read(BOX + 3, 8), "prio": r.read(BOX + 5, 8), "tracks": r.read(BOX + 6, 8),
               "cap": r.read(BOX + 7, 8), "copy": hex(r.read(BOX + 8))}
        log["cmds"].append(res)

    try:
        r.run(420)
        log["box_at_420"] = [hex(r.read(BOX + 4 * i)) for i in range(36)]
        for _ in range(20):
            frame("idle")
        # A: built-in beam-slot sound (swing, group 3) ten times, one per frame (overlapping)
        for i in range(10):
            send(1, 0, tag="A-swing-x10-every-frame")
        for _ in range(30):
            frame("A-after")
        # B: built-in jump ten times every 6 frames
        for i in range(10):
            send(1, 1, tag="B-jump-x10-every-6")
            for _ in range(5):
                frame("B")
        # C: all three overlapping in one frame each
        send(1, 0, tag="C-swing"); send(1, 1, tag="C-jump"); send(1, 2, tag="C-voice")
        for _ in range(30):
            frame("C-after")
        # D: track guard, Aria song 39 (2 tracks, reverb 0x99) on group 7 (cap 1): expect refused 3
        send(2, 39, 0, 7, tag="D-song39-on-g7-cap1")
        for _ in range(10):
            frame("D-after")
        # E: reverb bit 7, Aria song 39 on group 3 (cap 2): expect started; watch gMusicInfo.reverb
        send(2, 39, 0, 3, tag="E-song39-rev0x99-on-g3")
        for _ in range(60):
            frame("E-after")
        # F: Fusion's own sound effects at the same time: jump with key A held a few frames, plus foreign swing
        r.keys("A")
        send(1, 0, tag="F-swing-with-samus-jump")
        for _ in range(8):
            frame("F")
        r.keys("0x0")
        for _ in range(30):
            frame("F-after")
        # G: pause (START), send while paused, unpause
        r.keys("START"); frame("G-start"); frame("G-start"); r.keys("0x0")
        for _ in range(40):
            frame("G-paused")
        send(1, 1, tag="G-jump-while-paused")
        for _ in range(20):
            frame("G-paused-after")
        r.keys("START"); frame("G-unpause"); frame("G-unpause"); r.keys("0x0")
        for _ in range(60):
            frame("G-after")
        r.shot(str(OUT / ("%s.png" % label)))
        log["fail"] = r.fail
    finally:
        log["report"] = r.close().get("result")
        try:
            tmp.unlink()
        except OSError:
            pass
    (OUT / ("%s.json" % label)).write_text(json.dumps(log))
    print(json.dumps({"cmds": log["cmds"], "fail": log.get("fail"), "report": log["report"],
                      "box_at_420": log["box_at_420"]}, indent=0))


if __name__ == "__main__":
    main()
