"""Spike (fusion-elevators): cold-boot arrival on one elevator end, ride it, hand over to another Fusion arrival.

    python3 tools/spikes/fusion-elevators/probe.py ARRIVAL_LOCAL TARGET_LOCAL RIDE_KEY [TAG]

Builds a test image under build/fusion-elevators/ (units fusion, AOF_FUSION_TEST_EXIT_TARGET = TARGET_LOCAL), prints
Samus's state every few frames, and screenshots. Evidence for docs/design/m2-boundaries-elevators.md.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa: E402

RAM = {"mode": (0x03000BDE, 16), "sub1": (0x03000BE0, 16), "area": (0x0300002C, 8), "room": (0x0300002D, 8),
       "door": (0x0300002E, 8), "x": (0x0300125A, 16), "y": (0x0300125C, 16), "pose": (0x03001245, 8),
       "edir": (0x03001258, 16), "yvel": (0x03001260, 16), "xing": (0x020334F0, 32), "be3": (0x03000BE3, 8),
       "dis": (0x0300002A, 8)}


def sample(r):
    s = {k: r.read(a, b) for k, (a, b) in RAM.items()}
    s["f"] = r.frame()
    _, aid, ok = C.read_token(r)
    s["tok"] = "0x%04X" % aid if ok else None
    return s


def main():
    arr, tgt, key = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    tag = sys.argv[4] if len(sys.argv) > 4 else "p%d-%d" % (arr, tgt)
    out = os.path.join(C.projconfig.BUILD, "fusion-elevators", "spike", tag)
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(C.projconfig.BUILD, "fusion-elevators", "spike"))
    defines = {"AOF_FUSION_TEST_EXIT_TARGET": tgt}
    if os.environ.get("NOELEV") == "1":     # the state before elevator.c: no ride-in on arrival
        defines["AOF_FUSION_TEST_NO_ELEVATOR_ARRIVAL"] = 1
    img, _ = C.build_variant("elev-%d-%d-%s" % (arr, tgt, os.environ.get("NOELEV", "0")), units="fusion",
                             cold_boot_arrival="fusion:%d" % arr, defines=defines)
    r = C.Runner(img, aos=False)
    log = []
    try:
        r.run(50)
        log.append(("arrived", sample(r)))
        r.shot(os.path.join(out, "a-arrived.png"))
        for _ in range(100):
            r.run(5)
            if sample(r)["pose"] != 23:
                break
        r.run(20)
        log.append(("settled", sample(r)))
        r.shot(os.path.join(out, "b-settled.png"))
        r.keys("RIGHT")       # leave the facing-the-screen pose (as a player does after a ride)
        r.run(2)
        r.keys("0x0")
        r.run(30)
        log.append(("turned", sample(r)))
        r.keys(key)
        r.run(6)
        r.keys("0x0")
        prev = None
        for i in range(400):
            r.run(2)
            s = sample(r)
            sig = (s["pose"], s["area"], s["room"], s["sub1"], s["mode"], s["xing"], s["tok"])
            if sig != prev:
                log.append(("t%d" % i, s))
                r.shot(os.path.join(out, "c-%03d.png" % i))
                prev = sig
            if s["mode"] == 1 and s["sub1"] == 2 and log[-1][1]["area"] != log[1][1]["area"] and i > 100:
                break
        r.run(120)
        log.append(("end", sample(r)))
        r.shot(os.path.join(out, "d-end.png"))
        log.append(("fail", r.fail))
    finally:
        log.append(("report", r.close().get("result")))
    for k, s in log:
        print(k, json.dumps(s))


if __name__ == "__main__":
    main()
