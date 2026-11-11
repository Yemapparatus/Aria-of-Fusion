#!/usr/bin/env python3
"""drive.py - combined-rom spike: drive an Aria image (vanilla or relocated) through a fixed, condition-driven flow
in the lead's headless runner, dump RAM / VRAM at checkpoints, and optionally diff against a reference run.

  python3 -I tools/spikes/combined-rom/drive.py IMAGE.gba --delta 0x800000 --out DIR [--ref REFDIR] [--label L]

--delta 0 means vanilla (Aria at 0x08000000). The flow (all waits are on RAM state, never fixed frame counts, so a
correctly relocated image reaches every step on exactly the same frame as vanilla):
  power-on -> title (game state 1, input unlocked) -> A until file select (2) -> A, A -> START until in game (4)
  -> A until Soma is controllable -> checkpoint "control"
  -> START (pause menu, 90 frames) -> B -> 60 frames
  -> teleport to room 0 of sectors 0..9 (room pointer read from the image's own sector table), 150 frames each
  -> checkpoint "tour"
Writes dumps + screenshots to DIR and prints one JSON summary line. Keep each run well under 60 s.
"""
import argparse
import json
import os
import struct
import subprocess
import sys

RUNNER = os.environ["DIAMONDSOUL_DIR"] + "/.tools/mgba/0.10.5/linux-x64/bin/aos-runner-1.1.0"
GS, LOCK, MENU, ROOM, HP, PUPD = 0x02000010, 0x0200001B, 0x02000064, 0x02000088, 0x0201327A, 0x020004E4
REGIONS = [("ewram", 0x02000000, 0x40000), ("iwram", 0x03000000, 0x8000), ("vram", 0x06000000, 0x18000),
           ("pal", 0x05000000, 0x400), ("oam", 0x07000000, 0x400)]


class Emu:
    def __init__(self, rom, log):
        self.p = subprocess.Popen([RUNNER, "--rom", rom, "--stdin", "--hang-frames", "300"], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True, bufsize=1)
        self.ready = json.loads(self.p.stdout.readline())
        self.log = log
        self.failed = None

    def cmd(self, line):
        self.p.stdin.write(line + "\n")
        self.p.stdin.flush()
        r = json.loads(self.p.stdout.readline())
        if r.get("fail") and not self.failed:
            self.failed = r["fail"]
            self.log.append({"fail_at": line, "frame": r.get("frame"), "fail": r["fail"]})
        return r

    def read(self, addr, bits=32):
        return int(self.cmd("read 0x%X %d" % (addr, bits))["value"], 0) if True else 0

    def close(self):
        self.p.stdin.write("report\n")
        self.p.stdin.flush()
        rep = json.loads(self.p.stdout.readline())
        self.p.stdin.write("quit\n")
        self.p.stdin.flush()
        rest = self.p.stdout.read()
        self.p.wait(timeout=30)
        final = None
        for line in rest.splitlines():
            try:
                j = json.loads(line)
            except ValueError:
                continue
            if j.get("type") == "report":
                final = j
        return rep, final


def val(r):
    v = r.get("value")
    return int(v, 0) if isinstance(v, str) else v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--delta", type=lambda s: int(s, 0), default=0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ref")
    ap.add_argument("--label", default="run")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    log, steps = [], {}
    e = Emu(a.image, log)
    rd = lambda ad, b=32: val(e.cmd("read 0x%X %d" % (ad, b)))  # noqa: E731

    def until(addr, bits, op, v, mx):
        r = e.cmd("until %d 0x%X %d %s %d" % (mx, addr, bits, op, v))
        return bool(r.get("met")), r.get("frame")

    def mark(name):
        steps[name] = {"frame": e.cmd("status").get("frame"), "gs": rd(GS, 8), "menu": rd(MENU, 8),
                       "room": "0x%08X" % rd(ROOM), "fail": e.failed}

    def checkpoint(name):
        for rn, ad, ln in REGIONS:
            e.cmd('dump 0x%X 0x%X "%s"' % (ad, ln, os.path.join(a.out, "%s-%s.bin" % (name, rn))))
        e.cmd('screenshot "%s" force' % os.path.join(a.out, "%s.png" % name))
        mark(name)

    def in_control():
        return rd(GS, 8) == 4 and rd(MENU, 8) == 1 and rd(LOCK, 8) == 0 and rd(PUPD) != 0 and rd(HP, 16) > 0

    try:
        ok, _ = until(GS, 8, "==", 1, 3000)
        if not ok:
            raise RuntimeError("title never reached")
        until(LOCK, 8, "==", 0, 3000)
        e.cmd("run 120")
        mark("title")
        for _ in range(40):
            if rd(GS, 8) == 2 or e.failed:
                break
            e.cmd("press A 4 30")
        if rd(GS, 8) != 2:
            raise RuntimeError("file select never reached")
        mark("file_select")
        e.cmd("press A 4 40")
        e.cmd("press A 4 40")
        for _ in range(6):
            e.cmd("press START 4 40")
            ok, _ = until(GS, 8, "==", 4, 300)
            if ok or e.failed:
                break
            e.cmd("press A 4 40")
        if rd(GS, 8) != 4:
            raise RuntimeError("in-game never reached")
        mark("in_game")
        spent = 0
        while not e.failed:
            if in_control():
                e.cmd("run 60")
                if in_control():
                    break
                continue
            if spent > 12000:
                raise RuntimeError("never controllable")
            e.cmd("press B 4 30" if rd(MENU, 8) == 6 else "press A 2 10")
            spent += 12
        checkpoint("control")
        e.cmd('savestate "%s"' % os.path.join(a.out, "control.state"))
        e.cmd("press START 4 90")
        e.cmd('screenshot "%s" force' % os.path.join(a.out, "pause.png"))
        e.cmd("press B 4 60")
        mark("after_pause")
        sect_tab = rd(0x08001990 + a.delta)
        rooms = []
        for s in range(1, 11):
            if e.failed:
                break
            sec = rd(sect_tab + s * 4)
            rp = rd(sec)
            e.cmd("write 0x020003F8 32 %d" % rp)
            e.cmd("write 0x020003FC 32 0")
            e.cmd("write 0x02000400 32 %d" % (120 | (100 << 16)))
            e.cmd("write 0x%X 8 0" % (MENU + 1))  # sub-state 0, else state 8 ends at once (DS EMULATOR-TESTS.md)
            e.cmd("write 0x%X 8 8" % MENU)
            ok, fr = until(ROOM, 32, "==", rp, 600)
            e.cmd("run 150")
            rooms.append({"sector": s, "roomptr": "0x%08X" % rp, "entered": ok, "frame": fr})
        steps["tour_rooms"] = rooms
        checkpoint("tour")
    except Exception as ex:  # noqa: BLE001
        log.append({"error": str(ex)})
        try:
            checkpoint("abort")
        except Exception:  # noqa: BLE001
            pass
    rep, final = e.close()
    rp_ = final or rep
    summary = {"label": a.label, "image": os.path.basename(a.image), "delta": hex(a.delta), "steps": steps, "log": log,
               "result": rp_.get("result"), "frames": rp_.get("frames"), "fps": rp_.get("fps"),
               "events": rp_.get("events"), "logs": rp_.get("logs")}
    if a.ref:
        summary["diff"] = diff(a.ref, a.out, a.delta)
    with open(os.path.join(a.out, "summary.json"), "w") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps({k: summary[k] for k in ("label", "result", "frames", "steps", "log", "diff") if k in summary}))


def diff(refdir, outdir, D):
    res = {}
    for cp in ("control", "tour"):
        r = {}
        for rn, ad, ln in REGIONS:
            fa, fb = os.path.join(refdir, "%s-%s.bin" % (cp, rn)), os.path.join(outdir, "%s-%s.bin" % (cp, rn))
            if not (os.path.exists(fa) and os.path.exists(fb)):
                r[rn] = "missing"
                continue
            A, B = open(fa, "rb").read(), open(fb, "rb").read()
            if rn in ("ewram", "iwram"):
                n = len(A) // 4
                wa, wb = struct.unpack("<%dI" % n, A), struct.unpack("<%dI" % n, B)
                same = ok = stale = div = poison = 0
                stale_at, div_at = [], []
                for i in range(n):
                    x, y = wa[i], wb[i]
                    if (y & 0xFF00FF00) == 0xDE00DE00:
                        poison += 1
                    if x == y:
                        if D and 0x08000000 <= x < 0x08800000:
                            stale += 1
                            if len(stale_at) < 12:
                                stale_at.append("0x%08X" % (ad + 4 * i))
                        else:
                            same += 1
                    elif 0x08000000 <= x < 0x08800000 and y == x + D:
                        ok += 1
                    else:
                        div += 1
                        if len(div_at) < 12:
                            div_at.append("0x%08X" % (ad + 4 * i))
                r[rn] = {"words": n, "identical": same, "relocated_ptr_ok": ok, "stale_old_window_ptr": stale,
                         "divergent": div, "poison_words": poison, "stale_at": stale_at, "divergent_at": div_at}
            else:
                r[rn] = {"bytes": len(A), "differing_bytes": sum(1 for i in range(len(A)) if A[i] != B[i])}
        res[cp] = r
    return res


if __name__ == "__main__":
    main()
