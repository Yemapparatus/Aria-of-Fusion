"""Soma's back-dash: plain vanilla Aria against the MARS demo (Soma native). Scratch."""
import json, os, sys
ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C
from emu_checks import adventure_play as AP
from emu_checks import heroes_play as H
import sram_trace as T
import layout
A_GS, A_MENU, A_LOCK, A_HP, A_ROOM = 0x02000010, 0x02000064, 0x0200001B, 0x0201327A, 0x0200009E
P0 = 0x020004E4
CAM = (0x0200A09A, 0x0200A09E)
SND = 0x030054F0
DEMO = os.path.join(ROOT, "build", "demo", "aria-of-fusion-demo-mars.gba")

def s16(v): return v - 0x10000 if v & 0x8000 else v

def press(t, k, hold=4, release=30):
    t.keys(k); t.run(hold); t.keys("none"); t.run(release)

def in_control(t):
    return t.read(A_GS, 8) == 4 and t.read(A_MENU, 8) == 1 and t.read(A_LOCK, 8) == 0 and t.read(P0) != 0 and t.read(A_HP, 16) > 0

def boot(kind, out, tag):
    if kind == "vanilla":
        t = T.Tracer(C.rom("aria"), os.path.join(out, "tmp-" + tag), timeout=60)
        t.sram_load(b"\xff" * T.SRAM_SIZE); t.cmd("reset")
        t.until(3000, A_GS, 8, "==", 1); t.until(3000, A_LOCK, 8, "==", 0); t.run(120)
        for _ in range(40):
            if t.read(A_GS, 8) == 2: break
            press(t, "A", 4, 30)
        press(t, "A", 4, 40); press(t, "A", 4, 40)
        for _ in range(6):
            press(t, "START", 4, 40)
            if t.until(300, A_GS, 8, "==", 4)[0]: break
            press(t, "A", 4, 40)
        spent = 0
        while spent < 12000:
            if in_control(t):
                t.run(60)
                if in_control(t): break
                continue
            press(t, "B", 4, 30) if t.read(A_MENU, 8) == 6 else press(t, "A", 2, 10)
            spent += 12
        return t, 0
    t = T.Tracer(DEMO, os.path.join(out, "tmp-" + tag), timeout=60)
    P = []
    t.sram_load(b"\xff" * T.SRAM_SIZE); t.cmd("reset"); t.clear_trace()
    p = AP.Play(t, P)
    H.new_game(p, 1, P, "New as Soma")
    for _ in range(600):
        t.run(2)
        if in_control(t): break
    t.run(30)
    return t, layout.load().aria_delta

def state(t, delta, lst):
    e = bytes(t.mem(P0, 0x84))
    cam = (t.read(CAM[0], 16), t.read(CAM[1], 16))
    x = int.from_bytes(e[0x40:0x44], "little", signed=True) / 65536.0 + cam[0]
    y = int.from_bytes(e[0x44:0x48], "little", signed=True) / 65536.0 + cam[1]
    ap = int.from_bytes(e[0x68:0x6C], "little")
    v = t.read(A_ROOM, 16)
    return {"room": "%02d-%02d" % (v & 0xFF, v >> 8), "x": round(x, 4), "y": round(y, 4),
            "vx": int.from_bytes(e[0x48:0x4C], "little", signed=True) / 65536.0,
            "vy": int.from_bytes(e[0x4C:0x50], "little", signed=True) / 65536.0,
            "anim": lst.index(ap) if ap in lst else None, "left": bool(e[0x58] & 0x40), "e": e.hex()}

def anim_list(t, delta):
    m = bytes(t.mem(0x08639660 + delta, 4 * 128))
    return [int.from_bytes(m[i:i + 4], "little") for i in range(0, len(m), 4)]
