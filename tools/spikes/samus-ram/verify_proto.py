"""Verifier pass: does samus-proto's narrowed swap (CTL+0x1E = 1) let SamusUpdatePhysics clear Aria's IWRAM byte
0x03004810 (gSamusUseYVelocityForX's address, inside Aria's ARM code)? Runs a copy of the samus-proto image
(build/verify-samus-ram/proto.gba, copied from build/samus-proto/img-dance-hall-03-23/) with the prototype idle on
a flat floor, narrowed or whole window (argument 'narrow' or 'whole'). Run from the repository root."""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "verify-samus-ram")
CTL = 0x0203B000
A_MENU = 0x02000064


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "narrow"
    t = T.Tracer(os.path.join(OUT, "proto.gba"), os.path.join(OUT, "scratch"), timeout=58)
    res = {"mode": mode}
    try:
        met, fr = t.until(1500, A_MENU, 8, "==", 1)
        res["in_play"] = fr if met else None
        t.run(30)
        for addr in range(0x02035800, 0x0203D400, 4):
            t.write(addr, 32, 0)
        res["b4810_before"] = t.read(0x03004810, 32)
        t.write(CTL + 0x0E, 16, 8)
        t.write(CTL + 0x10, 16, 10)
        t.write(CTL + 0x02, 16, 10)
        t.write(CTL + 0x01, 8, 1 | 0x10 | 4 | 8)
        t.write(CTL + 0x1E, 8, 1 if mode == "narrow" else 0)
        t.write(CTL + 0x00, 8, 1)
        t.run(120)
        res["proto_frames"] = t.read(CTL + 4)
        res["b4810_after"] = t.read(0x03004810, 32)
        t.shot(os.path.join(OUT, "proto-%s.png" % mode))
    finally:
        t.close()
    with open(os.path.join(OUT, "proto-%s.json" % mode), "w") as fh:
        json.dump(res, fh, indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
