#!/usr/bin/env python3
"""Does a kernel record in SRAM survive a crossing between the two *vanilla* engines? (findings section 6)

A 256-byte marker stands for the handoff record at 0x0100-0x01FF, the kernel directory's place in the layout. Each
case writes the marker into a chip formatted by one engine, power-cycles into the other engine, runs to its title
(1500 frames) and reports how many marker bytes are left, plus every SRAM store by caller.

  X1 Fusion-formatted chip + marker, then Aria boots      (the crossing Fusion -> Aria)
  X2 Aria-formatted chip + marker, then Fusion boots      (the crossing Aria -> Fusion)
  X3 Fusion-formatted chip + marker, then Fusion boots    (control: Fusion's header is valid)
  X4 Aria-formatted chip + marker, then Aria boots        (control: Aria's magic is valid)

Run: python3 tools/spikes/sram/cross_sram.py   (about 5 s)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

OUT = os.path.join(C.OUT, "cross")
MARK = (0x0100, 0x0200)


def formatted(game):
    t = C.Tracer(C.rom(game))
    try:
        t.cmd("reset")
        t.run(1500)
        return t.sram_bytes("fmt-%s.bin" % game)
    finally:
        t.close()


def boot(game, image, name):
    t = C.Tracer(C.rom(game))
    try:
        t.sram_load_bytes(image, name + "-in.bin")
        t.cmd("reset")
        t.cmd("trace clear")
        t.run(1500)
        path = os.path.join(OUT, name + ".csv")
        t.cmd("trace save %s" % path)
        after = t.sram_bytes(name + ".bin")
        return after, C.callers(path)
    finally:
        t.close()


def main():
    os.makedirs(OUT, exist_ok=True)
    marker = C.pattern(7)[MARK[0]:MARK[1]]
    fmt = {g: formatted(g) for g in ("fusion", "aria")}
    res = {}
    for name, first, second in (("X1_fusion_then_aria", "fusion", "aria"), ("X2_aria_then_fusion", "aria", "fusion"),
                                ("X3_fusion_then_fusion", "fusion", "fusion"), ("X4_aria_then_aria", "aria", "aria")):
        img = bytearray(fmt[first])
        img[MARK[0]:MARK[1]] = marker
        after, groups = boot(second, bytes(img), name)
        kept = sum(1 for i in range(MARK[0], MARK[1]) if after[i] == img[i])
        res[name] = {"marker_bytes_kept": kept, "of": MARK[1] - MARK[0], "bytes_changed": C.diff_ranges(img, after),
                     "writes_by_caller": groups}
        print(name, "marker kept %d/%d" % (kept, MARK[1] - MARK[0]), "changed", res[name]["bytes_changed"][:8])
        for g in groups:
            print("    ", g["lr"], g["chain"][:45], g["writes"], g["ranges"][:5])
    print("wrote", C.save_json(os.path.join("cross", "results.json"), res))


if __name__ == "__main__":
    main()
