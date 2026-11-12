"""Scratch probe library for docs/design/m5-samus-castle.md (Samus's faults in the castle other than speed).

Spikes are evidence, not the build. Images are cold-boot arrivals into the castle with either hero (the hero units
in), built under build/samus-castle/images/<name>/ and rebuilt on every call (never cached). Sessions run through
the save-chip tracer (tools/sram_trace.py), which takes the emulator lock. Adapted from the stage 4 verifier's
build/verify-samus/vlib.py (scratch, not in the repository)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build_combined  # noqa: E402
import sram_trace as T  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-castle")
SB = 0x02035800                 # her Fusion IWRAM buffer (Fusion 0x03000000 + x)
EQ = SB + 0x1310                # gEquipment
SD = SB + 0x1244                # gSamusData
CTL = 0x0203B000
WPN = 0x0203DD00
VIS = 0x0203F400
VISV = VIS + 0x1C0
P0 = 0x020004E4                 # Aria's player entity (slot 0)
BLK = 0x0201325C                # Soma's player block
A_STATE = 0x02000064
A_ROOM = 0x0200009E
CAM_X, CAM_Y = 0x0200A09A, 0x0200A09E
EXP = 0x0201328C


def build(name, hero, arrival="aria:castle-corridor-00-00", base=None, defines=None):
    d = os.path.join(OUT, "images", name)
    opts = {"fusion_base": base} if base not in (None, "vanilla") else {}
    info = build_combined.build(out_dir=d, units="aria", cold_boot_arrival=arrival, cold_boot_hero=hero,
                                hero_units=True, front_end=False, hero_screen=False, defines=defines, **opts)
    return os.path.join(d, "combined.gba"), info


def sym(info, unit, name):
    for u in info.get("units", []):
        if u.get("name") == unit:
            return u["symbols"][name]
    raise KeyError(name)


class Sess:
    def __init__(self, img, out, tag, timeout=60):
        self.out = out
        os.makedirs(out, exist_ok=True)
        self.t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=timeout)
        self.t.sram_load(b"\xff" * T.SRAM_SIZE)
        self.t.cmd("reset")
        self.tag = tag
        self.shots = []

    def shot(self, name):
        path = os.path.join(self.out, "%s-%s.png" % (self.tag, name))
        self.t.shot(path)
        self.shots.append(path)
        return path

    def play(self, seq):
        for k, n in seq:
            self.t.keys(k)
            self.t.run(n)
        self.t.keys("none")

    def close(self):
        self.t.close()


def room(t):
    v = t.read(A_ROOM, 16)
    return (v & 0xFF, v >> 8)


def samus_in(t):
    return t.read(VISV + 4, 8) == 1 and t.read(P0) != 0 and t.read(CTL, 8) == 1


def wait_play(t, samus, maxf=900):
    for _ in range(maxf // 4):
        t.run(4)
        if t.read(A_STATE, 8) == 1 and t.read(P0) and (not samus or samus_in(t)):
            return True
    return False


def goto(s, samus, sector, rm, x, y):
    aria_room_request(s.t, sector, rm, x, y)
    s.t.run(30)
    ok = wait_play(s.t, samus)
    s.t.run(20)
    return ok and room(s.t) == (sector, rm)


def sx(v):
    return v - 0x10000 if v & 0x8000 else v


def hero_xy(t):
    return (sx(t.read(P0 + 0x42, 16)) + t.read(CAM_X, 16), sx(t.read(P0 + 0x46, 16)) + t.read(CAM_Y, 16))


def her(t):
    d = t.mem(EQ, 0x10)
    return {"energy": d[0] | d[1] << 8, "max": d[2] | d[3] << 8, "mis": d[4] | d[5] << 8, "mis_max": d[6] | d[7] << 8,
            "pb": d[8], "pb_max": d[9], "beams": d[10], "weapons": d[11], "suit": d[12],
            "pose": t.read(SD + 1, 8), "x": t.read(SD + 0x16, 16) // 4 - 64, "y": t.read(SD + 0x18, 16) // 4,
            "hp_word": t.read(BLK + 0x1E, 16), "mp_word": t.read(BLK + 0x20, 16),
            "maxhp_word": t.read(BLK + 0x22, 16), "maxmp_word": t.read(BLK + 0x24, 16)}


def give_kit(t, energy=999):
    """The seed's kind of kit, written into her equipment in the castle: missiles, bombs, power bombs, morph ball,
    Screw Attack, the plain beam."""
    t.write(EQ + 0, 16, energy)
    t.write(EQ + 2, 16, energy)
    t.write(EQ + 4, 16, 10)
    t.write(EQ + 6, 16, 10)
    t.write(EQ + 8, 8, 10)
    t.write(EQ + 9, 8, 10)
    t.write(EQ + 0x0B, 8, 0x31)
    t.write(EQ + 0x0C, 8, 0x58)


def entities(t, alive_only=False):
    out = []
    cam = (t.read(CAM_X, 16), t.read(CAM_Y, 16))
    for e in range(0x1B, 0x49):
        d = t.mem(P0 + e * 0x84, 0x84)
        upd = int.from_bytes(d[0:4], "little")
        hp = int.from_bytes(d[0x34:0x36], "little", signed=True)
        if upd and (hp > 0 or not alive_only):
            out.append({"slot": e, "upd": upd, "hp": hp, "state": d[0x0A],
                        "x": int.from_bytes(d[0x42:0x44], "little", signed=True) + cam[0],
                        "y": int.from_bytes(d[0x46:0x48], "little", signed=True) + cam[1],
                        "f58": d[0x58], "f59": d[0x59], "kind36": d[0x36], "v32": d[0x32] | d[0x33] << 8,
                        "h80": int.from_bytes(d[0x80:0x84], "little")})
    return out


def oam(t):
    d = t.mem(0x07000000, 0x400)
    out = []
    for i in range(128):
        a0, a1, a2 = (d[i * 8] | d[i * 8 + 1] << 8, d[i * 8 + 2] | d[i * 8 + 3] << 8, d[i * 8 + 4] | d[i * 8 + 5] << 8)
        if (a0 & 0x300) == 0x200:
            continue
        out.append({"i": i, "y": a0 & 0xFF, "x": a1 & 0x1FF, "tile": a2 & 0x3FF, "pal": a2 >> 12,
                    "prio": (a2 >> 10) & 3, "shape": a0 >> 14, "size": a1 >> 14})
    return out


def dump(path, obj):
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, default=str)


def montage(out, files, cols=3, scale=2):
    import importlib.util
    spec = importlib.util.spec_from_file_location("montage", os.path.join(ROOT, "tools", "spikes", "samus-weapons",
                                                                          "montage.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.main([out, "--cols", str(cols), "--scale", str(scale)] + list(files))
    return out
