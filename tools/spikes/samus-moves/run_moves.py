"""Samus moves and shots in a castle corridor (docs/design/port-samus-moves.md). Builds a test image (Aria unit,
cold-boot arrival castle-corridor-00-00, test unit samus-moves) under build/samus-moves/, runs one tracer session
(< 60 s) scripting crouch, morph, roll, unmorph, turn, spin jump, aiming, beam and missile shots and mid-air morph,
and writes build/samus-moves/result.json plus screenshots.

    python3 tools/spikes/samus-moves/run_moves.py [--arrival castle-corridor-00-00] [--no-build]
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build_combined  # noqa: E402
import sram_trace as T  # noqa: E402
import units as _units  # noqa: E402

# Shared tree: another agent's half-made test unit (a testhooks folder without unit.json yet) would otherwise be
# compiled into the kernel unit. Skip such folders in this spike's builds only.
_orig_sources = _units.Unit.sources


def _sources(self):
    th = os.path.join(ROOT, "src", "kernel", "testhooks") + os.sep
    out = []
    for p in _orig_sources(self):
        if p.startswith(th):
            sub = p[len(th):].split(os.sep)[0]
            if not os.path.isfile(os.path.join(th, sub, "unit.json")):
                continue
        out.append(p)
    return out


_units.Unit.sources = _sources

OUT = os.path.join(ROOT, "build", "samus-moves")
CTL = 0x0203B000
SB = 0x02035800                  # her IWRAM buffer; Fusion IWRAM offset + SB
SD = SB + 0x1244                 # gSamusData
EQ = SB + 0x1310                 # gEquipment
PROJ = SB + 0x960                # gProjectileData[16], 0x20 each
A_MENU, A_FRAME = 0x02000064, 0x02000000
P = 0x020004E4                   # Aria player entity

KA, KB, RIGHT, LEFT, UP, DOWN, KR, KL = 0x001, 0x002, 0x010, 0x020, 0x040, 0x080, 0x100, 0x200


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


class Run:
    def __init__(self, t):
        self.t = t
        self.samples = []
        self.suffix = ""

    def K(self, k):
        self.t.write(CTL + 0x18, 16, k)

    def projs(self):
        out = []
        for i in range(16):
            b = PROJ + i * 0x20
            st = self.t.read(b, 8)
            if st & 1:
                out.append({"slot": i, "status": st, "type": self.t.read(b + 0xF, 8), "x": self.t.read(b + 0xA, 16),
                            "y": self.t.read(b + 8, 16), "dir": self.t.read(b + 0x10, 8)})
        return out

    def sample(self, tag):
        t = self.t
        r = {"tag": tag, "frame": t.frame(), "aria_frame": t.read(A_FRAME), "menu": t.read(A_MENU, 8),
             "n": t.read(CTL + 4), "cost": t.read(CTL + 8, 16), "max_cost": t.read(CTL + 0xA, 16),
             "keys": t.read(CTL + 0xC, 16), "clipq": t.read(CTL + 0x12, 16), "clipb": t.read(CTL + 0x1C, 8), "crumb": t.read(CTL + 0x16, 8), "oam": t.read(CTL + 0x14, 8),
             "pose": t.read(SD + 1, 8), "x": t.read(SD + 0x16, 16), "y": t.read(SD + 0x18, 16),
             "xv": s16(t.read(SD + 0x1A, 16)), "yv": s16(t.read(SD + 0x1C, 16)), "standing": t.read(SD + 0x20, 8),
             "dir": t.read(SD + 0x12, 16), "cannon": t.read(SD + 7, 8), "diag": t.read(SD + 0xD, 8),
             "newproj": t.read(SD + 9, 8), "cooldown": t.read(SD + 0xA, 8), "weapon": t.read(SD + 8, 8),
             "missiles": t.read(EQ + 4, 16), "suit": t.read(EQ + 0xC, 8), "cam": [t.read(0x0200A09A, 16), t.read(0x0200A09E, 16)],
             "proj": self.projs()}
        self.samples.append(r)
        print(tag, r["frame"], "n", r["n"], "suit", r["suit"], "aria", r["aria_frame"], "menu", r["menu"], "pose", r["pose"], "xy", r["x"], r["y"],
              "v", r["xv"], r["yv"], "dir", r["dir"], "can", r["cannon"], "diag", r["diag"], "clipq", r["clipq"], "cost", r["cost"],
              r["max_cost"], "oam", r["oam"], "proj", [(p["type"], p["x"], p["y"]) for p in r["proj"]], flush=True)
        return r

    def hold(self, k, frames, tag, every=None):
        self.K(k)
        every = every or frames
        done = 0
        while done < frames:
            step = min(every, frames - done)
            self.t.run(step)
            done += step
            self.sample(tag)

    def shot(self, name):
        self.t.shot(os.path.join(OUT, name + self.suffix + ".png"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arrival", default="dance-hall-03-23")
    ap.add_argument("--follow", action="store_true", help="Soma's entity follows her (camera; she can take doors)")
    ap.add_argument("--no-build", action="store_true")
    ap.add_argument("--part", default="moves", choices=("moves", "shots", "up", "enemy"))
    ap.add_argument("--shots", default="6")
    ap.add_argument("--no-hit", action="store_true", help="enemy part without the hit test (control run)")
    ap.add_argument("--scan", type=int, default=0, help="frames to run first, looking for an enemy")
    ap.add_argument("--scan-key", type=lambda v: int(v, 0), default=0x20)
    a = ap.parse_args()
    d = os.path.join(OUT, "img-" + a.arrival)
    if not a.no_build:
        build_combined.build(units="aria", out_dir=d, cold_boot_arrival="aria:" + a.arrival,
                             test_hooks=("samus-moves",))
    rom = os.path.join(d, "combined.gba")
    res = {"arrival": a.arrival, "part": a.part}
    t = T.Tracer(rom, os.path.join(OUT, "scratch-" + a.part), timeout=58)
    R = Run(t)
    R.suffix = "-follow" if a.follow else ""
    try:
        met, fr = t.until(1500, A_MENU, 8, "==", 1)
        res["in_play_frame"] = fr if met else None
        t.run(30)
        nz = sum(1 for b in t.mem(0x02030000, 0xDE00) if b)
        res["buffer_nonzero_bytes_before"] = nz
        if nz:
            for addr in range(0x02035800, 0x0203DE00, 4):
                t.write(addr, 32, 0)
        # draw, aria clip, at soma, follow, keys from CTL; narrowed swap
        t.write(CTL + 0x01, 8, 1 | 0x10 | 4 | 8 | 0x20 | 0x40 | (0x80 if a.follow else 0))
        t.write(CTL + 0x1E, 8, 1)
        t.write(CTL + 0x00, 8, 1)
        t.run(2)
        # Equipment (in her buffer): morph ball, missiles.
        t.write(EQ + 0xC, 8, 0x40)          # suitMiscStatus = SMF_MORPH_BALL
        t.write(EQ + 0xB, 8, 0x01)          # weaponsStatus = MBF_MISSILES
        t.write(EQ + 0xA, 8, 0x00)          # beamStatus: normal beam
        t.write(EQ + 4, 16, 10)
        t.write(EQ + 6, 16, 10)
        t.write(CTL + 0x1F, 8, 1 | 2)       # projectiles on; load their graphics once
        for i, k in enumerate((KR, KL, 0x004, 0x008)):   # gButtonAssignments: arm missiles R, diagonal L, select, start
            t.write(SB + 0x1450 + i * 2, 16, k)
        res["buttons"] = [t.read(SB + 0x1450 + i * 2, 16) for i in range(6)]
        R.hold(0, 40, "idle")
        R.shot(a.part + "-idle")
        if a.part == "moves":
            R.hold(DOWN, 8, "crouch", 4)
            R.shot("moves-crouch")
            R.hold(0, 4, "crouch-rel")
            R.hold(DOWN, 12, "morph", 4)
            R.shot("moves-morph")
            R.hold(RIGHT, 24, "roll-right", 8)
            R.shot("moves-roll")
            R.hold(0, 4, "ball-rel")
            R.hold(UP, 10, "unmorph", 5)
            R.hold(0, 4, "unmorph-rel")
            R.hold(UP, 10, "unmorph2", 5)
            R.hold(0, 10, "after-unmorph", 5)
            R.shot("moves-unmorphed")
            R.hold(LEFT, 3, "turn", 1)
            R.hold(0, 10, "turn-done", 10)
            R.hold(RIGHT, 20, "run-right", 10)
            R.hold(RIGHT | KA, 16, "spin-jump", 4)
            R.shot("moves-spin")
            R.hold(RIGHT, 30, "spin-fall", 10)
            R.hold(0, 20, "spin-land", 10)
            R.hold(UP, 8, "aim-up", 4)
            R.shot("moves-aim-up")
            R.hold(KL | UP, 8, "aim-diag-up-L", 4)
            R.hold(KL | DOWN, 8, "aim-diag-down-L", 4)
            R.hold(KR | UP, 8, "aim-diag-up-R", 4)
            R.shot("moves-aim-diag")
            R.hold(0, 10, "aim-rel", 10)
            R.hold(KA, 8, "jump-for-midair-morph", 4)
            R.hold(DOWN, 6, "midair-down1", 3)
            R.hold(0, 2, "midair-rel", 2)
            R.hold(DOWN, 6, "midair-down2", 3)
            R.shot("moves-midair-morph")
            R.hold(0, 40, "midair-fall", 10)
            R.hold(LEFT, 120, "run-left-to-wall", 20)
            R.hold(LEFT | KA, 10, "jump-at-wall", 5)
            R.hold(RIGHT, 4, "away-from-wall", 2)
            R.hold(RIGHT | KA, 8, "wall-jump-try", 2)
            R.shot("moves-walljump")
            R.hold(0, 40, "end", 20)
        elif a.part == "enemy":
            def ents():
                out = []
                for e in range(0x1B, 0x49):
                    b = P + e * 0x84
                    if t.read(b, 32) and s16(t.read(b + 0x34, 16)) > 0:
                        out.append({"slot": e, "hp": s16(t.read(b + 0x34, 16)), "id": t.read(b + 0x36, 8),
                                    "x": s16(t.read(b + 0x42, 16)) + t.read(0x0200A09A, 16),
                                    "y": s16(t.read(b + 0x46, 16)) + t.read(0x0200A09E, 16),
                                    "flash": t.read(b + 0x2D, 8)})
                return out
            if a.scan:
                for i in range(a.scan // 20):
                    R.hold(a.scan_key, 20, "scan", 20)
                    print("scan-ents", ents(), "cam", R.samples[-1]["cam"], flush=True)
                    if ents():
                        break
                R.hold(0, 4, "stop", 4)
            res["entities_before"] = ents()
            print("entities", res["entities_before"])
            t.write(CTL + 0x1F, 8, 1 | (0 if a.no_hit else 4))
            sx = t.read(SD + 0x16, 16) // 4
            tgt = min(res["entities_before"], key=lambda e: abs(e["x"] - sx)) if res["entities_before"] else None
            res["target"] = tgt
            if tgt and a.scan:
                # The door moved Soma (and the camera) into the next room, not her: put her 64 px left of the enemy,
                # on its height, and stop the follow so Soma stays put.
                t.write(CTL + 0x01, 8, t.read(CTL + 0x01, 8) & ~0x80)
                t.write(SD + 0x16, 16, max(tgt["x"] - 64, 16) * 4)
                t.write(SD + 0x18, 16, (tgt["y"] - 4) * 4)
                R.hold(0, 160, "placed", 40)
                sx = t.read(SD + 0x16, 16) // 4
            if tgt:
                R.hold(LEFT if tgt["x"] < sx else RIGHT, 2, "face", 1)
                R.hold(0, 10, "faced", 10)
                for i in range(int(a.shots)):
                    R.hold(KB, 1, "fire-%d" % i, 1)
                    R.hold(0, 12, "after-%d" % i, 12)
                    hits = [t.read(CTL + 0x20, 16), s16(t.read(CTL + 0x22, 16)), t.read(CTL + 0x24, 8), t.read(CTL + 0x25, 8)]
                    print("hits", hits, "ents", ents(), flush=True)
                    R.samples[-1]["hits"] = hits
                    R.samples[-1]["ents"] = ents()
                R.shot("enemy-after")
            res["entities_after"] = ents()
        elif a.part == "up":
            R.hold(UP, 4, "aim-up", 4)
            R.hold(UP | KB, 1, "fire-up", 1)
            R.hold(UP, 12, "beam-up", 1)
            R.shot("up-beam")
            R.hold(0, 10, "end", 5)
        else:
            R.hold(KB, 1, "fire", 1)
            R.hold(0, 3, "beam", 1)
            R.shot("shots-beam-3")
            R.hold(0, 8, "beam-fly", 2)
            R.shot("shots-beam-11")
            R.hold(0, 30, "beam-later", 10)
            R.hold(KR, 4, "arm-missile", 2)
            R.hold(KR | KB, 1, "fire-missile", 1)
            R.hold(KR, 4, "missile", 2)
            R.shot("shots-missile-5")
            R.hold(0, 30, "missile-fly", 5)
            R.shot("shots-missile-later")
            R.hold(LEFT, 2, "turn-left", 1)
            for i in range(4):          # four beams fired left, two frames apart, for the cost
                R.hold(LEFT | KB, 1, "burst-%d" % i, 1)
                R.hold(LEFT, 8, "burst-gap-%d" % i, 8)
            R.shot("shots-burst")
            R.hold(0, 40, "end", 10)
    except Exception as e:  # noqa: BLE001
        res["error"] = repr(e)
        print("ERROR", repr(e))
    finally:
        t.close()
    res["samples"] = R.samples
    with open(os.path.join(OUT, "result-%s-%s%s.json" % (a.part, a.arrival, R.suffix + ("-nohit" if a.no_hit else ""))), "w") as f:
        json.dump(res, f, indent=1)
    print({k: v for k, v in res.items() if k != "samples"})


if __name__ == "__main__":
    main()
