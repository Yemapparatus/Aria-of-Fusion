"""samus-speed spike: probe library (Samus in the castle, the castle's speed). Scratch evidence, not a check; adapted
from the stage 4 verifier's build/verify-samus/vlib.py (our own scratch code). Outputs go to build/samus-speed/.

Images: KIND "vanilla" or "mars" is build/demo/combined.gba or build/demo-mars/combined.gba of this tree (make demo,
make demo-mars); SS_IMG_<KIND>=<path to a .gba> overrides (for the stage 5 baseline images)."""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-speed")
SB = 0x02035800
EQ = SB + 0x1310
SD = SB + 0x1244
CTL = 0x0203B000
WPN = 0x0203DD00
VISV = 0x0203F400 + 0x1C0
HOOK = 0x0203F7F0
P0 = 0x020004E4
A_FRAME = 0x02000000
IMG = {"vanilla": os.path.join(ROOT, "build", "demo", "combined.gba"),
       "mars": os.path.join(ROOT, "build", "demo-mars", "combined.gba")}


def image(kind):
    return os.environ.get("SS_IMG_" + kind.upper()) or IMG[kind]


class Sess:
    def __init__(self, img, out, tag, timeout=60):
        self.out = out
        os.makedirs(out, exist_ok=True)
        self.P = []
        self.t0 = time.time()
        self.t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=timeout)
        self.t.sram_load(b"\xff" * T.SRAM_SIZE)
        self.t.cmd("reset")
        self.t.clear_trace()
        self.p = AP.Play(self.t, self.P)
        self.tag = tag
        self.shots = []

    def shot(self, name):
        path = os.path.join(self.out, "%s-%s.png" % (self.tag, name))
        self.t.shot(path)
        self.shots.append(path)
        return path

    def wall(self):
        return round(time.time() - self.t0, 1)

    def close(self):
        self.t.close()


def new_samus_to_castle(s):
    p, P = s.p, s.P
    H.new_game(p, 0, P, "New as Samus")
    W.ride_in(p, P, "New")
    W.step_off_and_board(p, 0, P, "board")
    return W.elevator_to_castle(p, P, "elevator -> 00-04")


def new_soma(s):
    H.new_game(s.p, 1, s.P, "New as Soma")


def wait_castle_control(s, maxf=600):
    t = s.t
    for _ in range(maxf // 2):
        s.p.run(2)
        if t.read(C.A_MENU, 8) == 1 and t.read(VISV + 4, 8) == 1 and t.read(HOOK, 32) == 0x56495331:
            return True
    return False


def goto_room(s, sector, rm, x, y, samus=True):
    aria_room_request(s.t, sector, rm, x, y)
    s.p.run(30)
    ok = wait_castle_control(s) if samus else True
    s.p.run(30)
    return ok and W.a_room(s.t) == (sector, rm)


def kit(t):
    """Missiles, bombs and power bombs for the vanilla base, where New gives her nothing (as samus_weapons.py writes
    them on the station); counts high so a run never runs out."""
    t.write(EQ, 16, 1999)
    t.write(EQ + 2, 16, 1999)
    t.write(EQ + 4, 16, 200)
    t.write(EQ + 6, 16, 200)
    t.write(EQ + 8, 8, 50)
    t.write(EQ + 9, 8, 50)
    t.write(EQ + 0x0B, 8, t.read(EQ + 0x0B, 8) | 0x31)
    t.write(EQ + 0x0C, 8, t.read(EQ + 0x0C, 8) | 0x58)


def enemies(t):
    out = []
    cam = (t.read(0x0200A09A, 16), t.read(0x0200A09E, 16))
    for e in range(0x1B, 0x49):
        d = t.mem(P0 + e * 0x84, 0x84)
        upd = int.from_bytes(d[0:4], "little")
        hp = int.from_bytes(d[0x34:0x36], "little", signed=True)
        if upd and hp > 0:
            out.append({"slot": e, "hp": hp, "x": int.from_bytes(d[0x42:0x44], "little", signed=True) + cam[0],
                        "y": int.from_bytes(d[0x46:0x48], "little", signed=True) + cam[1]})
    return out


def dump(path, obj):
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, default=str)


def montage(out, files, cols=4, scale=2):
    import importlib.util
    spec = importlib.util.spec_from_file_location("montage", os.path.join(ROOT, "tools", "spikes", "samus-weapons",
                                                                         "montage.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.main([out, "--cols", str(cols), "--scale", str(scale)] + list(files))
