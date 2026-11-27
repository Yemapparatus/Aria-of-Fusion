"""Spike (lane C, batch 16): which BG0 slots of 0x200-0x3FF (VRAM 0x06004000-0x06007FFF; slot n is 32 bytes at
0x06000000 + 32 n, BG0's tile n while BG0CNT is 0x1C00) the castle ever fills or names in play, so that the compass
and the mark can live where no affine sky (8-bit tiles 0-255 of char base 0 reach 0x06003FFF at most) and no text can.

On IMG, New as Soma: sampled every 8 frames through the opening scene (its text boxes), then for every room of ROOMS
(default all) three samples (on arrival, +60, +120 frames: the area's name banner); at 00-14 the statue's question
(open, sampled, B); HERO_TOO=1 then swaps to Samus there and samples her rooms of SAMUS_ROOMS. A sample: the slots of
0x200-0x3FF holding any pixel and those BG0's map names (while BG0CNT is 0x1C00 or anything else, kept apart).
Writes build/c16-compass/free-<TAG>.json: per slot the first place it was seen filled or named.

    TAG=all python3 tools/spikes/c16-compass/free.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sweep as SW  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import aria_save as AS  # noqa: E402
from emu_checks import statue_twice as ST  # noqa: E402
from emu_checks import swap_statue as S  # noqa: E402
from emu_checks.adventure_play import Play, choose, launch, wait_screen  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

LO, HI = 0x200, 0x400


class Seen:
    def __init__(self, t):
        self.t = t
        self.filled, self.named, self.named_other = {}, {}, {}
        self.n = 0

    def sample(self, where):
        t = self.t
        self.n += 1
        v = t.mem(0x06000000 + 32 * LO, 32 * (HI - LO))
        for k in range(HI - LO):
            if any(v[32 * k:32 * k + 32]):
                self.filled.setdefault(LO + k, where)
        cnt = t.read(0x04000008, 16)
        sb = (cnt >> 8) & 31
        cb = (cnt >> 2) & 3
        m = t.mem(0x06000000 + sb * 0x800, 0x800)
        dest = self.named if cnt == 0x1C00 else self.named_other
        for i in range(1024):
            e = m[2 * i] | m[2 * i + 1] << 8
            s = cb * 0x200 + (e & 0x3FF)
            if e and LO <= s < HI:
                dest.setdefault(s, where)


def main():
    tag = os.environ.get("TAG", "x")
    out = os.path.join(projconfig.BUILD, "c16-compass")
    C.set_out(os.path.join(out, "spike"))
    img = os.environ.get("IMG", os.path.join(projconfig.BUILD, "leadseed", "lead.gba"))
    t = T.Tracer(img, os.path.join(out, "tmp-free-" + tag), timeout=int(os.environ.get("TIMEOUT", "60")))
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    P = []
    p = Play(t, P)
    sn = Seen(t)
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "New as Soma", P)
        for i in range(400):                           # the opening scene, its text sampled; A through its lines
            if AS.controllable(t):
                break
            sn.sample("intro")
            p.press("A", 2, 6)
        sn.sample("00-00")
        if os.environ.get("STATUE", "1") == "1":
            ptr = aria_room_request(t, 0, 14, 0x60, 0x80)
            p.until(lambda r: r["a_room"] == ptr, 600)
            p.aria_ctl(1200)
            p.run(30)
            ST.walk_to_statue(p)
            S.open_dialogue(p)
            for _ in range(4):
                sn.sample("statue")
                p.run(8)
            if os.environ.get("HERO_TOO"):
                S.swap(p, "swap", P)
                p.run(30)
                sn.sample("samus 00-14")
            else:
                p.press("B", 2, 30)
        for s, r in SW.rooms(os.environ.get("ROOMS", "all")):
            if not os.environ.get("HERO_TOO"):
                t.write(AS.MAXHP, 16, 999)
                t.write(AS.HP, 16, 999)
            aria_room_request(t, s, r, 0x80, 0x60)
            t.write(0x020003FC, 32, 0)
            t.run(20)
            for _ in range(30):
                if AS.controllable(t):
                    break
                t.run(10)
            for _ in range(60):
                if AS.controllable(t):
                    break
                sn.sample("%d-%d scene" % (s, r))
                p.press("START", 2, 8)
            for k in range(3):
                sn.sample("%d-%d" % (s, r))
                t.run(60)
    finally:
        t.close()
        res = {"samples": sn.n,
               "filled": {"0x%03X" % k: v for k, v in sorted(sn.filled.items())},
               "named": {"0x%03X" % k: v for k, v in sorted(sn.named.items())},
               "named_other": {"0x%03X" % k: v for k, v in sorted(sn.named_other.items())}}
        with open(os.path.join(out, "free-%s.json" % tag), "w") as fh:
            json.dump(res, fh, indent=1)
    used = set(sn.filled) | set(sn.named)
    free = [k for k in range(LO, HI) if k not in used]
    runs, a = [], None
    for k in free + [None]:
        if a is None:
            a = b = k
        elif k == b + 1:
            b = k
        else:
            runs.append((a, b))
            a = b = k
    print("samples", sn.n, "used", len(used), "free runs:", ", ".join("0x%03X-0x%03X" % rb for rb in runs if rb[0] is not None))


if __name__ == "__main__":
    main()
