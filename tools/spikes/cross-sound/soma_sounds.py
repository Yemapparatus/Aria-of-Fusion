#!/usr/bin/env python3
"""cross-sound: which Aria song ids does Soma start? Vanilla Aria, aria-route's way into
control, then a few actions; every frame the eight music players' songHeader and the first
track's cmdPtr are read, and a new header (or a restarted one) is mapped back to its id
through gSongTable 0x0827CD38. Output build/cross-sound/soma-sounds.json.
usage: soma_sounds.py [IMAGE]"""
import json, os, pathlib, struct, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/emu_checks"))
import _common as C  # noqa: E402

INFOS = [0x03005360, 0x030053E0, 0x03005420, 0x030054B0, 0x03005460, 0x030052E0, 0x03005320, 0x030053A0]


def song_index(img):
    b = open(img, "rb").read()
    idx, a = {}, 0x0827CD38 - 0x08000000
    for i in range(495):
        h = struct.unpack_from("<I", b, a + 8 * i)[0]
        idx.setdefault(h, i)
    return idx


def main():
    img = sys.argv[1] if len(sys.argv) > 1 else C.rom("aria")
    idx = song_index(img)
    r = C.Runner(img, aos=True)
    log = []
    try:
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
        prev = [None] * 8

        def watch(tag, n):
            for _ in range(n):
                r.run(1)
                for p, inf in enumerate(INFOS):
                    h = r.read(inf); st = r.read(inf + 4); tr = r.read(inf + 0x2C)
                    cp = r.read(tr + 0x40) if tr else 0
                    if prev[p] is not None and (h != prev[p][0] or cp < prev[p][1] or (st & 0xFFFF and not prev[p][2])):
                        log.append({"action": tag, "frame": r.frame(), "player": p, "header": hex(h),
                                    "song": idx.get(h), "status": hex(st)})
                    prev[p] = (h, cp, st & 0xFFFF)

        watch("idle", 30)
        for tag, k in [("jump", "A"), ("attack", "B"), ("attack2", "B"), ("walk", "RIGHT"),
                       ("crouch-attack", "DOWN+B"), ("slide/back-dash", "L"), ("bullet-soul", "UP+B"),
                       ("jump2", "A")]:
            r.keys(k); watch(tag, 8); r.keys("0x0"); watch(tag, 40)
        hp0 = r.read(C.A_HP, 16)
        r.keys("RIGHT"); watch("walk-into-enemy", 240); r.keys("0x0"); watch("walk-into-enemy", 30)
        hp1 = r.read(C.A_HP, 16)
        log.append({"hp_before_walk": hp0, "hp_after_walk": hp1})
        r.shot(str(ROOT / "build/cross-sound/soma.png"))
        fail = r.fail
    finally:
        rep = r.close().get("result")
    out = {"image": os.path.relpath(img, ROOT), "fail": fail, "report": rep, "starts": log}
    (ROOT / "build/cross-sound/soma-sounds.json").write_text(json.dumps(out, indent=1))
    for e in log:
        print(e)
    print(fail, rep)


if __name__ == "__main__":
    main()
