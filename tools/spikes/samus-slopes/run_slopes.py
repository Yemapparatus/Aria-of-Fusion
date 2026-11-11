"""samus-slopes driver (docs/design/port-samus-slopes.md). Builds a test image (Aria unit, a cold-boot arrival, test
unit samus-slopes) under build/samus-slopes/, runs one tracer session (< 60 s) with a scripted key sequence, and
writes build/samus-slopes/run-<name>.json: every frame her feet y against the true floor under her centre, as logged
by the unit (12 bytes a frame at EWRAM 0x0203D400), plus screenshots.

    python3 tools/spikes/samus-slopes/run_slopes.py --arrival castle-corridor-00-00 --script R60,A20,_40,L60
Script steps: KEY+FRAMES with KEY in R (right), L (left), A (jump), RA / LA (run and jump), D (down), DA (down + A),
_ (nothing); S+NAME takes a screenshot named NAME.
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

OUT = os.path.join(ROOT, "build", "samus-slopes")
CTL = 0x0203B000
LOG = 0x0203D400
A_MENU = 0x02000064
KEYS = {"_": 0, "R": 0x10, "L": 0x20, "A": 0x01, "D": 0x80, "U": 0x40, "RA": 0x11, "LA": 0x21, "DA": 0x81}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arrival", default="castle-corridor-00-00")
    ap.add_argument("--script", default="_60,R90,_30,L90,_30")
    ap.add_argument("--name", default=None)
    ap.add_argument("--start", default=None, help="start x,y in room pixels (feet); default: where Soma stands")
    ap.add_argument("--no-build", action="store_true")
    ap.add_argument("--centre", action="store_true", help="slope height under her centre (unit option CTL+0x2A)")
    ap.add_argument("--whole", action="store_true", help="swap the whole IWRAM window (default: the narrowed list)")
    a = ap.parse_args()
    name = a.name or a.arrival
    d = os.path.join(OUT, "img-" + a.arrival)
    if not a.no_build:
        build_combined.build(units="aria", out_dir=d, cold_boot_arrival="aria:" + a.arrival,
                             test_hooks=("samus-slopes",))
    rom = os.path.join(d, "combined.gba")
    res = {"centre": a.centre, "arrival": a.arrival, "script": a.script, "start": a.start}
    t = T.Tracer(rom, os.path.join(OUT, "scratch-" + name), timeout=58)
    try:
        met, fr = t.until(1500, A_MENU, 8, "==", 1)
        res["in_play_frame"] = fr if met else None
        t.run(30)
        nz = sum(1 for b in t.mem(0x02030000, 0xF000) if b)
        res["buffer_nonzero_bytes_before"] = nz
        if nz:
            for addr in range(0x02035800, 0x0203F400, 4):
                t.write(addr, 32, 0)
        flags = 1 | 0x10 | 4 | 8 | 0x20 | 0x80
        if a.start:
            sx, sy = (int(v, 0) for v in a.start.split(","))
            # start block fields are in 16 px blocks; set_start_state puts her at block*64+32, block*64-1. Use the
            # Soma-relative start instead when no start is given.
            t.write(CTL + 0x0E, 16, sx // 16)
            t.write(CTL + 0x10, 16, sy // 16)
        else:
            flags |= 0x40
        t.write(CTL + 0x01, 8, flags)
        t.write(CTL + 0x22, 8, 1)
        t.write(CTL + 0x2A, 8, 1 if a.centre else 0)
        t.write(CTL + 0x1E, 8, 0 if a.whole else 1)
        t.write(CTL + 0x00, 8, 1)
        for step in a.script.split(","):
            if step.startswith("S"):
                t.shot(os.path.join(OUT, "%s-%s.png" % (name, step[1:])))
                continue
            k = step.rstrip("0123456789")
            n = int(step[len(k):])
            t.write(CTL + 0x18, 16, KEYS[k])
            t.run(n)
        t.write(CTL + 0x18, 16, 0)
        t.shot(os.path.join(OUT, "%s-end.png" % name))
        n = t.read(CTL + 0x20, 16)
        raw = t.mem(LOG, n * 12)
        res["frames_logged"] = n
        res["max_cost_scanlines"] = t.read(CTL + 0xA, 16)
        res["last_cost_scanlines"] = t.read(CTL + 0x8, 16)
        res["menu"] = t.read(A_MENU, 8)
        res["phys_coll_scanlines_last_max"] = [t.read(CTL + 0x26, 16), t.read(CTL + 0x28, 16)]
        res["bridge_calls_last_frame"] = t.read(CTL + 0x24, 16)
        log = []
        for i in range(n):
            e = raw[i * 12:i * 12 + 12]
            x, y, f, pc, c = (int.from_bytes(e[j:j + 2], "little") for j in (0, 2, 4, 6, 8))
            log.append({"x": x, "y": y, "floor": None if f == 0xFFFF else f, "pose": pc & 0xFF, "cell": pc >> 8,
                        "ceil": None if c == 0xFFFF else c})
        res["log"] = log
    except Exception as e:  # noqa: BLE001
        res["error"] = repr(e)
    finally:
        t.close()
    with open(os.path.join(OUT, "run-%s.json" % name), "w") as f:
        json.dump(res, f, indent=0)
    print({k: v for k, v in res.items() if k != "log"})


if __name__ == "__main__":
    main()
