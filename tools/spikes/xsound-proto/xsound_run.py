#!/usr/bin/env python3
"""xsound-proto: drive the xsound test unit (src/kernel/testhooks/xsound/) in one engine and log the mixer.

usage: xsound_run.py aria|fusion IMAGE LABEL [CMD ...]
  CMD is "n"     built-in sound n (cmd 1; 0, 1, 2)
      or "id:slot"  foreign id from the foreign game's table on host slot (cmd 2), e.g. "1:7" (Aria song 1, Fusion group 7)
The image must be built with --test-hooks xsound and a cold-boot arrival in that engine, so the hero is in a room
with its music. Each command is sent after the previous sound ended (or 60 frames). For every frame the script logs
the music player's / group's state and every busy mixer channel with its owner and sample pointer.
Output: build/xsound-proto/<LABEL>.json and a screenshot.
"""
import json, os, pathlib, struct, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import emu  # noqa: E402

BOX = 0x0203FF00
OUT = ROOT / "build/xsound-proto"


def combined(engine, vanilla):
    if engine == "fusion":
        return vanilla
    o = subprocess.run([sys.executable, str(ROOT / "tools/layout.py"), "aria", hex(vanilla)], capture_output=True,
                       text=True, check=True).stdout.split()[0]
    return int(o, 16)


def rom_words(img, addr, n):
    with open(img, "rb") as f:
        f.seek(addr - 0x08000000)
        return struct.unpack("<%dI" % n, f.read(4 * n))


def owners(engine, img):
    """{owner pointer as seen in a channel: (slot, track)}."""
    m = {}
    if engine == "aria":
        t = combined("aria", 0x0827CCD8)
        for p in range(8):
            info, tracks, ntr = rom_words(img, t + 12 * p, 3)
            for k in range(ntr & 0xFF):
                m[tracks + 0x50 * k] = (p, k)
        return m, None
    t = 0x080A8CDC
    groups = []
    for g in range(8):
        trk, var, mx = rom_words(img, t + 12 * g, 3)
        groups.append((trk, var, mx & 0xFFFF))
        for k in range(mx & 0xFFFF):
            m[var + 0x50 * k] = (g, k)  # ASSUMED stride 0x50 (InitTrack fills 0x50 x tracks)
    return m, groups


def chans(r, engine, own):
    out = []
    if engine == "aria":
        si = r.read(0x03007FF0)
        for c in range(8):
            b = si + 0x50 + 0x40 * c
            st = r.read(b, 8)
            if st:
                o = r.read(b + 0x2C)
                out.append({"ch": c, "st": st, "type": r.read(b + 1, 8), "vol": [r.read(b + 2, 8), r.read(b + 3, 8)],
                            "env": r.read(b + 9, 8), "wav": hex(r.read(b + 0x24)), "owner": own.get(o, hex(o))})
        cgb = r.read(si + 0x1C)
        for c in range(4):
            b = cgb + 0x40 * c
            st = r.read(b, 8)
            if st:
                o = r.read(b + 0x2C)
                out.append({"ch": "cgb%d" % (c + 1), "st": st, "type": r.read(b + 1, 8), "owner": own.get(o, hex(o))})
        return out
    base = 0x030019D0 + 0x1824
    for c in range(11):
        b = base + 0x34 * c
        st = r.read(b, 8)
        if st:
            o = r.read(b + 0x28)
            out.append({"ch": c, "st": st, "type": r.read(b + 1, 8), "p14": hex(r.read(b + 0x14)),
                        "p20": hex(r.read(b + 0x20)), "owner": own.get(o, hex(o))})
    return out


def aria_new_game(r):
    """tools/emu_checks/aria_route.py's route up to "Soma in control" (condition-driven)."""
    A_GS, A_LOCK, A_MENU, A_PUPD, A_HP = 0x02000010, 0x0200001B, 0x02000064, 0x020004E4, 0x0201327A
    r.keys("SELECT"); r.run(30); r.keys("0x0")
    r.until(3000, A_GS, 8, "==", 1); r.until(3000, A_LOCK, 8, "==", 0); r.run(120)
    for _ in range(40):
        if r.read(A_GS, 8) == 2:
            break
        r.press("A", 4, 30)
    r.press("A", 4, 40); r.press("A", 4, 40)
    for _ in range(6):
        r.press("START", 4, 40)
        if r.until(300, A_GS, 8, "==", 4)[0]:
            break
        r.press("A", 4, 40)
    ctl = lambda: (r.read(A_GS, 8) == 4 and r.read(A_MENU, 8) == 1 and r.read(A_LOCK, 8) == 0
                   and r.read(A_PUPD) != 0 and r.read(A_HP, 16) > 0)
    spent = 0
    while spent < 12000 and not r.fail:
        if ctl():
            r.run(60)
            if ctl():
                break
            continue
        r.press("B", 4, 30) if r.read(A_MENU, 8) == 6 else r.press("A", 2, 10)
        spent += 12
    r.run(120)
    return {"frame": r.frame(), "room": hex(r.read(0x02000088)), "in_control": ctl()}


def main():
    engine, img, label = sys.argv[1], sys.argv[2], sys.argv[3]
    cmds = sys.argv[4:] or ["0", "1", "2"]
    OUT.mkdir(parents=True, exist_ok=True)
    own, groups = owners(engine, img)
    res = {"engine": engine, "image": os.path.relpath(img, ROOT), "commands": []}
    r = emu.Runner(img, aos=False)
    try:
        if os.environ.get("XS_ROUTE") == "1" and engine == "aria":
            res["route"] = aria_new_game(r)   # selector image: SELECT, title, new game, Soma in control
        else:
            r.run(420)  # arrival, room music under way
        res["box_before"] = [r.read(BOX + 4 * i) for i in range(36)]  # mailbox and copy area, expect all 0
        if engine == "aria":
            t = combined("aria", 0x0827CCD8)
            info0 = rom_words(img, t, 1)[0]
            res["music_before"] = {"header": hex(r.read(info0)), "status": hex(r.read(info0 + 4))}
        else:
            res["music_before"] = {"g0_flags": hex(r.read(groups[0][0])), "g0_header": hex(r.read(groups[0][0] + 0x10))}
        res["chans_before"] = chans(r, engine, own)
        for c in cmds:
            nf = 70
            if "/" in c:
                c, nf = c.split("/")[0], int(c.split("/")[1])
            if ":" in c:
                i, s = (int(x, 0) for x in c.split(":"))
                r.cmd("write 0x%X 8 %d" % (BOX + 1, i & 0xFF)); r.cmd("write 0x%X 8 %d" % (BOX + 2, i >> 8))
                r.cmd("write 0x%X 8 %d" % (BOX + 3, s)); code = 2
            else:
                r.cmd("write 0x%X 8 %d" % (BOX + 1, int(c))); code = 1
            r.cmd("write 0x%X 8 0" % (BOX + 13))
            r.cmd("write 0x%X 8 %d" % (BOX + 12, 0x58))
            r.cmd("write 0x%X 8 %d" % (BOX, code))
            rec = {"cmd": c, "frames": []}
            for f in range(nf):
                r.run(1)
                ch = chans(r, engine, own)
                rec["frames"].append({"f": f, "box0": r.read(BOX, 8), "chans": ch})
            rec["result"] = {"status": r.read(BOX + 4, 8), "slot": r.read(BOX + 3, 8), "prio": r.read(BOX + 5, 8),
                             "tracks": r.read(BOX + 6, 8), "cap": r.read(BOX + 7, 8), "copy": hex(r.read(BOX + 8)),
                             "engine": hex(r.read(BOX + 13, 8))}
            slot = rec["result"]["slot"]
            mine = [x for fr in rec["frames"] for x in fr["chans"] if isinstance(x["owner"], tuple) and x["owner"][0] == slot]
            music = [fr for fr in rec["frames"] if any(isinstance(x["owner"], tuple) and x["owner"][0] == 0 for x in fr["chans"])]
            rec["frames_with_sound_channel"] = sum(1 for fr in rec["frames"] if any(
                isinstance(x["owner"], tuple) and x["owner"][0] == slot for x in fr["chans"]))
            rec["sound_samples"] = sorted({x.get("wav") or x.get("p14") or x["type"] for x in mine}, key=str)
            rec["frames_with_music_channel"] = len(music)
            rec["foreign_owner_channels"] = sorted({str(x["owner"]) for fr in rec["frames"] for x in fr["chans"]
                                                    if not isinstance(x["owner"], tuple)})
            res["commands"].append(rec)
        if engine == "aria":
            res["music_after"] = {"header": hex(r.read(info0)), "status": hex(r.read(info0 + 4))}
        else:
            res["music_after"] = {"g0_flags": hex(r.read(groups[0][0])), "g0_header": hex(r.read(groups[0][0] + 0x10))}
        r.shot(str(OUT / ("%s.png" % label)))
        res["fail"] = r.fail
    finally:
        res["report"] = r.close().get("result")
    (OUT / ("%s.json" % label)).write_text(json.dumps(res, indent=1, default=str))
    summ = {k: v for k, v in res.items() if k != "commands"}
    summ["commands"] = [{k: v for k, v in c.items() if k != "frames"} for c in res["commands"]]
    print(json.dumps(summ, indent=1, default=str))


if __name__ == "__main__":
    main()
