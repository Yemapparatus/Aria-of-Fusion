#!/usr/bin/env python3
"""Spike (lane H of batch 17; the lead, 2026-11-27: "The Garden Hammer works now, but my first time talking to him
killed the garden music and didn't start the Hammer music, the second time talking to him did work though"). Aria's
music state per frame around Hammer's talks: music players 0 and 1 (their song by header, status, priority), Aria's
own song bookkeeping (gEwramData+0x90 currentSong, +0x254C4 the four ambient songs, +0x254CC, +0x254CE), the
driver's gCurrentSong and player volumes (cvaos code_080D73B8.c .bss at IWRAM 0x030020D8), his scene's state and the
menu byte.

    python3 tools/spikes/hammer-music/probe.py garden IMAGE LANDING.sav OUT_DIR     Continue at the landing's save
    python3 tools/spikes/hammer-music/probe.py flight IMAGE ENDGAME.sav OUT_DIR     the station, the flight, Save
    python3 tools/spikes/hammer-music/probe.py room00 IMAGE - OUT_DIR               New as Soma at 00-00 (an image
                                                                                     with that start), 0x2E poked

Each: walk to him, talk (UP, A through his boxes), his shop (B out), 200 frames, talk again, shop, 200 frames.
Rows where anything but the clocks changes are printed; all rows go to OUT_DIR/rows-<mode>.json.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import sram_trace as T  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import hammer_garden as HG  # noqa: E402
from emu_checks import hero_sound as HS  # noqa: E402
from emu_checks import ship_garden as G  # noqa: E402

CUR_SONG, AMB, AMB_CC, AMB_CE = 0x02000090, 0x020254C4, 0x020254CC, 0x020254CE
DRV = 0x030020D8                       # gAudioPaused u16, gCurrentSong s16; gMPlayVolume[8] (6 u16 each: step, updated,
#                                        coarse, target, current, direction) from 0x030020E0 (INFERRED from a fade's values)
MENU, HOLD = 0x02000064, 0x0200042C


def snap(t, tb, tag=None):
    r = {"f": t.frame(), "tag": tag, "menu": t.read(MENU, 8), "hold": t.read(HOLD, 32) & 0x21,
         "cur": t.read(CUR_SONG, 16), "amb": list(struct.unpack("<4H", bytes(t.mem(AMB, 8)))),
         "cc": t.read(AMB_CC, 16), "ce": t.read(AMB_CE, 16)}
    d = bytes(t.mem(DRV, 8 + 12 * 8))
    r["paused"], r["gcur"] = struct.unpack_from("<Hh", d, 0)
    r["vol"] = [list(struct.unpack_from("<6H", d, 8 + 12 * p)) for p in (0, 1)]
    for p in (0, 1):
        info = tb.a_info[p]
        hdr, st = t.read(info), t.read(info + 4)
        r["p%d" % p] = {"song": tb.aria_id(hdr), "hdr": "%08X" % hdr, "st": "%08X" % st,
                        "prio": t.read(info + 9, 8), "clock": t.read(info + 0xC)}
    hs = HG.hammers(t)
    r["ham"] = hs[0][1] if hs else None
    r["conv"] = t.read(0x020004E4 + hs[0][0] * 0x84 + 0x14) if hs else None
    r["ev20"] = "%08X" % t.read(0x02000340)
    return r


def key(r):
    return json.dumps({k: (dict((kk, vv) for kk, vv in v.items() if kk != "clock") if isinstance(v, dict) else v)
                       for k, v in r.items() if k not in ("f",)}, sort_keys=True)


class Rec:
    def __init__(self, t, p, tb, out=None):
        self.t, self.p, self.tb, self.rows, self.out, self.sound = t, p, tb, [], out, {}

    def listen(self, name, n, keys=None, tag=None):
        """n frames recorded (the mixer's output samples): their RMS and peak, left and right together."""
        raw = os.path.abspath(os.path.join(self.out, "audio-%s.raw" % name))
        self.t.audio_start(raw)
        self.run(n, keys, tag)
        self.t.audio_stop()
        d = open(raw, "rb").read()
        os.remove(raw)
        v = struct.unpack("<%dh" % (len(d) // 2), d)
        rms = (sum(x * x for x in v) / max(1, len(v))) ** 0.5
        k = 2 * 548 * 10                        # about 10 frames of stereo samples (548 a frame here)
        steps = [round((sum(x * x for x in v[i:i + k]) / max(1, len(v[i:i + k]))) ** 0.5) for i in range(0, len(v), k)]
        self.sound[name] = {"rms": round(rms, 1), "peak": max((abs(x) for x in v), default=0), "samples": len(v) // 2,
                            "per10": steps}

    hold = ""                                   # a key held under every other (PROBE_HOLD), while set

    def run(self, n, keys=None, tag=None):
        h = self.hold
        for _ in range(n):
            if keys is not None or h:
                k = keys if keys not in (None, "none") else ""
                self.t.keys("+".join(x for x in (k, h) if x) or "none")
            self.p.run(1)
            self.rows.append(snap(self.t, self.tb, tag))
        if keys is not None or h:
            self.t.keys(h or "none")


TALK_KEY = os.environ.get("PROBE_TALK_KEY", "UP")
PRE = [k for k in os.environ.get("PROBE_PRE", "").split(",") if k]
DURING = [k for k in os.environ.get("PROBE_DURING", "").split(",") if k]


def talk(R, tag):
    t, p = R.t, R.p
    if tag == "T1":
        for k in PRE:                           # keys pressed beside him before the first talk (each 2 frames, 20 after)
            R.run(2, k, "pre-" + k)
            R.run(20, None, "pre")
    R.listen(tag + "-before", 60, None, "beside")
    R.listen(tag + "-talk", 2, TALK_KEY if tag == "T1" else "UP", tag + "-up")
    if tag == "T1":
        for k in DURING:                        # keys during his first box (each 2 frames, 10 after)
            if ":" in k:
                k, n = k.split(":")
                R.run(int(n), None, "wait")
            R.run(2, k, "during-" + k)
            R.run(10, None, "during")
    R.listen(tag + "-lines", 90, None, tag)
    R.hold = ""
    for _ in range(20):
        if t.read(MENU, 8) == 9:
            break
        R.run(2, "A", tag + "-A")
        R.run(40, None, tag)
    R.run(60, None, tag + "-shop")
    for _ in range(12):
        if t.read(MENU, 8) == 1:
            break
        R.run(2, "B", tag + "-B")
        R.run(40, None, tag + "-out")
    R.listen(tag + "-after", 200, None, tag + "-after")


def to_him(R):
    t, p = R.t, R.p
    if not getattr(R, "held_once", False):
        R.hold, R.held_once = os.environ.get("PROBE_HOLD", ""), True   # held on the way to the first talk
    last, still = None, 0
    for i in range(400):
        x = G.sx(t.read(G.PX, 16))
        if x <= HG.HAMMER_X + 16:
            break
        still = still + 1 if x == last else 0
        last = x
        R.run(1, "LEFT+A" if still > 6 else "LEFT", "walk")
        if still > 10:
            still = 0
    R.run(20, None, "beside")


def flight(t, p, R, sav, out, variant="save"):
    """lane I3's finale.py flight, up to the landing's Save (the same steps), recorded from the landing's arrival."""
    sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "i3-endgame")))
    import finale as FN  # noqa: E402
    P, res = [], {}

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    res["continue"] = FN.cont(t, p, P, sav, "fusion")
    p.run(60)
    t.write(FN.GS.STORY_FLAGS, 16, t.read(FN.GS.STORY_FLAGS, 16) | FN.GS.SAX_DEFEATED)
    FN.B.omega(t, want, res, out, weapon=t.read(FN.B.REC + 0x10 + 0x0C, 8))   # the save's own weapon (finale.py)
    for n in range(1500):
        t.run(1)
        _, aid, ok = FN.C.read_token(t)
        if ok and aid:
            break
    res["flight_frames"] = n
    p.until(lambda r: r["lit"] and r["engine"] == "aria" and r["a_gs"] == 4, 600)
    for _ in range(600):
        R.run(1, None, "landing")
        if t.read(FN.SS.A_SWAP_STATE + 5, 8) == FN.SS.L_UP:
            break
    R.run(12, None, "question")
    t.shot(os.path.join(out, "flight-question.png"))
    res["saves_before"] = FN.SS.saves(t)
    if variant == "swap":                       # Swap at the landing: RIGHT, A; the other hero lowered, asked again
        R.run(2, "RIGHT", "swap")
        R.run(8, None, "swap")
        R.run(4, "A", "swap")
        for _ in range(900):
            R.run(1, None, "swapping")
            if t.read(FN.SS.A_SWAP_STATE + 5, 8) == FN.SS.L_UP and t.read(MENU, 8) == 1:
                break
        R.run(14, None, "question2")
    R.run(4, "A", "save")
    R.run(30, None, "saved")
    R.run(300, None, "saved")
    res["saves_after"] = FN.SS.saves(t)
    res["hero"] = "samus" if G.is_samus(t) else "soma"
    if variant == "pause":
        R.run(2, "START", "pause")
        R.run(60, None, "paused")
        R.run(2, "B", "unpause")
        R.run(60, None, "unpaused")
    if variant == "beam":                       # out from under the hatch and back: the beam, Cancel
        R.run(30, "RIGHT", "beam-out")
        R.run(10, None, "beam")
        for _ in range(240):
            x = G.sx(t.read(G.PX, 16))
            if abs(x - G.CX) <= 4:
                break
            R.run(1, "LEFT" if x > G.CX else "RIGHT", "beam-back")
        for _ in range(400):
            R.run(1, None, "beam-wait")
            if t.read(G.LANDING, 8) == 2:
                break
        R.run(14, None, "beam-q")
        R.run(2, "B", "beam-cancel")
        R.run(200, None, "beam-lowered")
    with open(os.path.join(out, "flight-landing.sav"), "wb") as f:
        f.write(t.sram())
    res["problems"] = P
    return res


def main(argv):
    mode, img, sav, out = argv[:4]
    os.makedirs(out, exist_ok=True)
    tb = HS.Tables()
    t = T.Tracer(img, os.path.join(out, "tmp-" + mode), timeout=170)
    mode_tag = mode + ("-" + argv[4] if len(argv) > 4 else "")
    p = AP.Play(t, [])
    R = Rec(t, p, tb, out)
    res = {"mode": mode}
    try:
        if mode == "garden":
            t.sram_load(open(sav, "rb").read())
            t.cmd("reset")
            AP.wait_screen(p)
            AP.choose(p, "A")
            res["continue"] = AP.launch(p, "aria", "Continue", [])
            R.run(60, None, "in")
            if len(argv) > 4 and argv[4] == "death":     # his death in 05-07: back at the ship's save
                R.run(30, "RIGHT", "off-hatch")
                res["death"] = AP.soma_dies(p, "his death", [])
                R.run(120, None, "restored")
        elif mode == "flight":
            res.update(flight(t, p, R, sav, out, argv[4] if len(argv) > 4 else "save"))
        elif mode == "room00":
            t.sram_load(b"\xff" * T.SRAM_SIZE)
            t.cmd("reset")
            AP.wait_screen(p)
            AP.choose(p, "A", "A", "DOWN")
            res["new"] = AP.launch(p, "aria", "New", [])
            R.run(30, None, "in")
            t.write(HG.FLAGS_20_3F, 32, t.read(HG.FLAGS_20_3F) | 1 | 1 << 14)
            room0 = t.read(0x02000088)
            for _ in range(300):
                R.run(1, "RIGHT", "out")
                if t.read(0x02000088) != room0:
                    break
            R.run(60, None, "next")
            for _ in range(300):
                R.run(1, "LEFT", "back")
                if t.read(0x02000088) == room0 and t.read(MENU, 8) == 1:
                    break
            R.run(40, None, "in00")
            for _ in range(400):
                now = HG.hammers(t)
                if now and abs(G.sx(t.read(G.PX, 16)) - now[0][2]) <= 20:
                    break
                R.run(1, "LEFT", "walk")
            R.run(10, None, "beside")
        if mode != "room00":
            to_him(R)
        t.shot(os.path.join(out, mode_tag + "-beside.png"))
        talk(R, "T1")
        t.shot(os.path.join(out, mode_tag + "-after1.png"))
        if mode != "room00":
            to_him(R)
        talk(R, "T2")
        t.shot(os.path.join(out, mode_tag + "-after2.png"))
    finally:
        t.close()
    with open(os.path.join(out, "rows-%s.json" % mode_tag), "w") as f:
        json.dump({"res": res, "sound": R.sound, "rows": R.rows}, f, default=str)
    print(json.dumps(R.sound, indent=1))
    print(json.dumps({k: res[k] for k in res if k in ("saves_before", "saves_after", "hero")}))


if __name__ == "__main__":
    main(sys.argv[1:])
