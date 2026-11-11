"""Minimal Python driver for diamondsoul's prebuilt aos-runner (read-only use; nothing is written inside DS).

Spike helper for the character-swap feasibility study (copied from tools/spikes/soma-in-fusion/emu.py). Standard library only; run with `python3 -I`.
"""
import json
import os
import subprocess

DS = os.environ["DIAMONDSOUL_DIR"]
RUNNER = DS + "/.tools/mgba/0.10.5/linux-x64/bin/aos-runner-1.1.0"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
AOS_ROM = ROOT + "/roms/aria-of-sorrow-usa/Castlevania - Aria of Sorrow (USA).gba"
MF_ROM = ROOT + "/roms/metroid-fusion-usa/Metroid Fusion (USA, Australia).gba"
OUT = ROOT + "/build/character-swap"


class Emu:
    def __init__(self, rom, aos=True, extra=()):
        args = [RUNNER, "--rom", rom, "--stdin"] + ([] if aos else ["--no-aos"]) + list(extra)
        self.p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.ready = json.loads(self.p.stdout.readline())

    def cmd(self, line):
        self.p.stdin.write(line + "\n")
        self.p.stdin.flush()
        while True:
            l = self.p.stdout.readline()
            if not l:
                raise RuntimeError("runner exited")
            r = json.loads(l)
            if r.get("type") in ("reply", "report"):
                if r.get("fail"):
                    raise RuntimeError("fail: %r" % (r["fail"],))
                return r

    def run(self, n):
        return self.cmd("run %d nostatus" % n)

    def press(self, keys, hold=4, release=10):
        return self.cmd("press %s %d %d" % (keys, hold, release))

    def keys(self, k):
        return self.cmd("keys %s" % k)

    def until(self, maxf, addr, bits, op, val):
        return self.cmd("until %d 0x%X %d %s %d" % (maxf, addr, bits, op, val))

    def rd(self, addr, bits=32):
        return self.cmd("read 0x%X %d" % (addr, bits))["value"]

    def rds(self, addr, bits=32):
        v = self.rd(addr, bits)
        if v >= 1 << (bits - 1):
            v -= 1 << bits
        return v

    def rb(self, addr, n):
        out = b""
        while n > 0:
            k = min(n, 0x40000)
            out += bytes.fromhex(self.cmd("readbytes 0x%X %d" % (addr, k))["hex"])
            addr += k
            n -= k
        return out

    def wr(self, addr, bits, val):
        return self.cmd("write 0x%X %d %d" % (addr, bits, val))

    def fill(self, addr, n, byte):
        return self.cmd("fill 0x%X %d %d" % (addr, n, byte))

    def shot(self, name):
        return self.cmd("screenshot %s/%s force" % (OUT, name))

    def close(self):
        try:
            r = self.cmd("quit")
        except Exception:
            r = None
        self.p.wait(timeout=10)
        return r


# ---- Aria flow (mirrors DS/tools/emu/scripts/aos-flow.mjs; RAM from DS aos-kb) ----
GAMESTATE, INPUTLOCK, MENUSTATE = 0x02000010, 0x0200001B, 0x02000064
PLAYER = 0x020004E4


def aria_new_game(e):
    e.until(4000, GAMESTATE, 8, "==", 1)
    e.until(4000, INPUTLOCK, 8, "==", 0)
    e.run(120)
    for _ in range(40):
        if e.rd(GAMESTATE, 8) == 2:
            break
        e.press("A", 4, 30)
    e.press("A", 4, 40)
    e.press("A", 4, 40)
    for _ in range(6):
        e.press("START", 4, 40)
        if e.until(300, GAMESTATE, 8, "==", 4)["met"]:
            break
        e.press("A", 4, 40)
    # advance dialogue until controllable for 60 idle frames
    for _ in range(600):
        ok = (e.rd(GAMESTATE, 8) == 4 and e.rd(MENUSTATE, 8) == 1 and e.rd(INPUTLOCK, 8) == 0
              and e.rd(PLAYER) != 0)
        if ok:
            e.run(60)
            if e.rd(MENUSTATE, 8) == 1 and e.rd(INPUTLOCK, 8) == 0:
                return
            continue
        if e.rd(MENUSTATE, 8) == 6:
            e.press("B", 4, 30)
        else:
            e.press("A", 2, 10)
    raise RuntimeError("no control")
