"""Samus prototype driver (docs/design/port-samus-proto.md). Builds a test image (Aria unit, cold-boot arrival
dance-hall 03-23, test unit samus-proto) under build/samus-proto/, runs it in the tracer (one session, < 60 s) and
writes build/samus-proto/result.json plus screenshots.

    python3 tools/spikes/samus-proto/run_proto.py [--floor ROW] [--draw]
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

OUT = os.path.join(ROOT, "build", "verify-samus-mars", "proto")  # copy of tools/spikes/samus-proto/run_proto.py, own output folder
CTL = 0x0203B000
SAMUS_BUF = 0x02035800
SD = SAMUS_BUF + 0x1244          # gSamusData in her buffer
EQ = SAMUS_BUF + 0x1310          # gEquipment
A_MENU, A_FRAME = 0x02000064, 0x02000000
P = 0x020004E4                   # Aria player entity


KA, RIGHT, LEFT = 0x001, 0x010, 0x020


def K(t, k):
    t.write(CTL + 0x18, 16, k)        # Samus's keys (flags bit4); the emulator's keys stay up, so Soma stays put


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def samus(t):
    return {"pose": t.read(SD + 1, 8), "x": t.read(SD + 0x16, 16), "y": t.read(SD + 0x18, 16),
            "xv": s16(t.read(SD + 0x1A, 16)), "yv": s16(t.read(SD + 0x1C, 16)),
            "standing": t.read(SD + 0x20, 8), "dir": t.read(SD + 0x12, 16)}


def sample(t, tag):
    r = {"tag": tag, "frame": t.frame(), "aria_frame": t.read(A_FRAME), "menu": t.read(A_MENU, 8),
         "proto_frames": t.read(CTL + 4), "cost": t.read(CTL + 8, 16), "max_cost": t.read(CTL + 0xA, 16),
         "keys_fed": t.read(CTL + 0xC, 16), "clip_queries": t.read(CTL + 0x12, 16), "oam": t.read(CTL + 0x14, 8),
         "soma_px": [s16(t.read(P + 0x42, 16)), s16(t.read(P + 0x46, 16))],
         "cam": [t.read(0x0200A09A, 16), t.read(0x0200A09E, 16)], "aria_clip_byte": t.read(CTL + 0x1C, 8)}
    r.update(samus(t))
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--floor", type=int, default=10)
    ap.add_argument("--draw", action="store_true")
    ap.add_argument("--frames", type=int, default=600)
    ap.add_argument("--aria-clip", action="store_true", help="collision from Aria's map, start where Soma stands")
    ap.add_argument("--at-soma", action="store_true", help="start where Soma stands (else block x 8, y FLOOR)")
    ap.add_argument("--x", type=int, default=8, help="start block x")
    ap.add_argument("--right-frames", type=int, default=60)
    ap.add_argument("--arrival", default="dance-hall-03-23")
    ap.add_argument("--run-left", action="store_true", help="the first run goes left")
    ap.add_argument("--narrow", action="store_true", help="swap only the narrowed IWRAM ranges")
    ap.add_argument("--fusion-base", default=None, help="vanilla (default), mars or mars-demo")
    ap.add_argument("--follow", action="store_true", help="Soma's entity (and so the camera) follows her")
    a = ap.parse_args()
    d = os.path.join(OUT, "img")
    d = os.path.join(OUT, "img-" + a.arrival + ("-" + a.fusion_base if a.fusion_base else ""))
    build_combined.build(units="aria", out_dir=d, cold_boot_arrival="aria:" + a.arrival,
                         test_hooks=("samus-proto",), fusion_base=a.fusion_base)
    rom = os.path.join(d, "combined.gba")
    tag = ("-" + a.arrival if a.arrival != "dance-hall-03-23" else "") + "".join(x for x, on in (("-ariaclip", a.aria_clip), ("-atsoma", a.at_soma), ("-follow", a.follow), ("-draw", a.draw), ("-narrow", a.narrow), ("-" + str(a.fusion_base), bool(a.fusion_base))) if on)
    res = {"floor": a.floor, "draw": a.draw, "samples": []}
    t = T.Tracer(rom, os.path.join(OUT, "scratch"), timeout=58)
    try:
        met, fr = t.until(1500, A_MENU, 8, "==", 1)
        res["in_play_frame"] = fr if met else None
        t.run(30)
        # Buffers must start zeroed (the room-0 canary found this range zero; check it here).
        nz = sum(1 for b in t.mem(0x02030000, 0xD400) if b)
        res["buffer_nonzero_bytes_before"] = nz
        if nz:
            for addr in range(0x02035800, 0x0203D400, 4):
                t.write(addr, 32, 0)
        t.write(CTL + 0x0E, 16, a.x)           # start block x
        t.write(CTL + 0x10, 16, a.floor)      # start block y (feet on the floor)
        t.write(CTL + 0x02, 16, a.floor)
        t.write(CTL + 0x01, 8, 1 | 0x10 | (4 | 8 if a.draw else 0) | (0x20 if a.aria_clip else 0) | (0x40 if a.at_soma else 0) | (0x80 if a.follow else 0))
        t.write(CTL + 0x1E, 8, 1 if a.narrow else 0)
        t.write(CTL + 0x00, 8, 1)
        t.shot(os.path.join(OUT, "before%s.png" % tag))
        # Rung 1: idle
        for i in range(a.frames // 60):
            t.run(60)
            res["samples"].append(sample(t, "idle"))
        t.shot(os.path.join(OUT, "idle%s.png" % tag))
        # Rung 2: input
        K(t, LEFT if a.run_left else RIGHT)
        for i in range(4):
            t.run(a.right_frames // 4)
            res["samples"].append(sample(t, "right"))
        K(t, 0)
        t.run(20)
        res["samples"].append(sample(t, "release"))
        K(t, KA)
        for i in range(6):
            t.run(4)
            res["samples"].append(sample(t, "jump"))
        K(t, 0)
        for i in range(6):
            t.run(10)
            res["samples"].append(sample(t, "fall"))
        K(t, LEFT)
        for i in range(3):
            t.run(15)
            res["samples"].append(sample(t, "left"))
        K(t, 0)
        t.run(10)
        res["samples"].append(sample(t, "end"))
        t.shot(os.path.join(OUT, "end%s.png" % tag))
    except Exception as e:  # noqa: BLE001
        res["error"] = repr(e)
    finally:
        t.close()
    tag = ("-" + a.arrival if a.arrival != "dance-hall-03-23" else "") + "".join(x for x, on in (("-ariaclip", a.aria_clip), ("-atsoma", a.at_soma), ("-follow", a.follow), ("-draw", a.draw), ("-narrow", a.narrow), ("-" + str(a.fusion_base), bool(a.fusion_base))) if on)
    p = os.path.join(OUT, "result-floor%d%s.json" % (a.floor, tag))
    with open(p, "w") as f:
        json.dump(res, f, indent=1)
    for s in res["samples"]:
        print(s["tag"], s["frame"], "aria", s["aria_frame"], "menu", s["menu"], "n", s["proto_frames"], "cost",
              s["cost"], s["max_cost"], "pose", s["pose"], "xy", s["x"], s["y"], "v", s["xv"], s["yv"], "keys",
              s["keys_fed"], "clipq", s["clip_queries"], "soma", s["soma_px"], "cam", s["cam"], "oam", s["oam"])
    print({k: v for k, v in res.items() if k != "samples"})


if __name__ == "__main__":
    main()
