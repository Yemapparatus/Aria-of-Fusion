#!/usr/bin/env python3
"""test-xsound: adversarial run of the xsound unit with Aria as host (boot-selector image, aria-route to Soma in control).
usage: aria_stress.py IMAGE LABEL MODE   (MODE test | control)
Every frame: PCM energy (SoundInfo + 0x350, 2 x 1584 B, as verify_aria_gameplay.py), mixer reverb (SoundInfo + 5),
busy channels' owner player. Output build/test-xsound/<LABEL>.json."""
import importlib.util, json, pathlib, struct, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import emu  # noqa: E402
spec = importlib.util.spec_from_file_location("xr", ROOT / "tools/spikes/xsound-proto/xsound_run.py")
xr = importlib.util.module_from_spec(spec); spec.loader.exec_module(xr)  # only for aria_new_game (read-only use)

BOX = 0x0203FF00
OUT = ROOT / "build/test-xsound"


def main():
    img, label, mode = sys.argv[1], sys.argv[2], sys.argv[3]
    data = open(img, "rb").read()
    t = int(subprocess.run([sys.executable, str(ROOT / "tools/layout.py"), "aria", "0x0827CCD8"], capture_output=True,
                           text=True, check=True).stdout.split()[0], 16)
    own = {}
    for p in range(8):
        info, tracks, ntr = struct.unpack_from("<3I", data, t + 12 * p - 0x08000000)
        for k in range(ntr & 0xFF):
            own[tracks + 0x50 * k] = p
    r = emu.Runner(img, aos=False)
    log = {"frames": [], "cmds": []}
    n = [0]
    tmp = OUT / ("pcm-%s.bin" % label)

    def frame(tag=""):
        r.run(1); n[0] += 1
        si = r.read(0x03007FF0)
        r.cmd('dump 0x%X %d "%s"' % (si + 0x350, 2 * 1584, tmp))
        try:
            e = sum(abs(x - 256 if x > 127 else x) for x in tmp.read_bytes())
        except OSError:
            e = -1
        pl = []
        for c in range(8):
            b = si + 0x50 + 0x40 * c
            if r.read(b, 8):
                pl.append(own.get(r.read(b + 0x2C), -1))
        log["frames"].append({"n": n[0], "tag": tag, "pcm_energy": e, "groups": pl, "reverb": r.read(si + 5, 8)})

    def send(code, a1=0, a2=0, a3=0, tag=""):
        if mode == "test":
            for off, v in ((1, a1), (2, a2), (3, a3), (13, 0), (12, 0x58), (0, code)):
                r.cmd("write 0x%X 8 %d" % (BOX + off, v))
        frame(tag)
        log["cmds"].append({"tag": tag, "status": r.read(BOX + 4, 8), "slot": r.read(BOX + 3, 8),
                            "prio": r.read(BOX + 5, 8), "tracks": r.read(BOX + 6, 8), "cap": r.read(BOX + 7, 8)})

    try:
        log["route"] = xr.aria_new_game(r)
        for _ in range(20):
            frame("idle")
        for i in range(10):
            send(1, 0, tag="A-beam-x10-every-frame")
        for _ in range(30):
            frame("A-after")
        send(1, 0, tag="C-beam"); send(1, 1, tag="C-jump"); send(1, 2, tag="C-hurt")
        for _ in range(30):
            frame("C-after")
        # R1: Fusion sound 1 (1 track, reverb byte 0x80) on player 2
        send(2, 1, 0, 2, tag="R1-fusion1-rev0x80-p2")
        for _ in range(60):
            frame("R1-after")
        # R2: Fusion dying 0x8E (5 tracks, reverb 0xD0) on player 7, the prototype document's own case
        send(2, 0x8E, 0, 7, tag="R2-fusion8E-rev0xD0-p7")
        for _ in range(60):
            frame("R2-after")
        # P: pause menu (START), send, close
        r.keys("START"); frame("P"); frame("P"); r.keys("0x0")
        for _ in range(40):
            frame("P-menu")
        send(1, 0, tag="P-beam-in-menu")
        for _ in range(30):
            frame("P-menu-after")
        r.keys("START"); frame("P"); frame("P"); r.keys("0x0")
        for _ in range(60):
            frame("P-after")
        r.shot(str(OUT / ("%s.png" % label)))
        log["fail"] = r.fail
    finally:
        log["report"] = r.close().get("result")
        try:
            tmp.unlink()
        except OSError:
            pass
    (OUT / ("%s.json" % label)).write_text(json.dumps(log, default=str))
    print(json.dumps({"route": log.get("route"), "cmds": log["cmds"], "fail": log.get("fail"),
                      "report": log["report"]}, default=str))


if __name__ == "__main__":
    main()
