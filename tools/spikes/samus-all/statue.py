"""samus-all, item 5 (docs/design/port-samus-all.md): a statue save with Samus as the player, then whether she, her
shots and Aria's sprites are still drawn. Uses the image run_all.py built for castle-corridor-00-00 and the emulator
checks' own statue routine (tools/emu_checks/save_survival.aria_statue_save: sector 0 room 14). One tracer session.

    python3 tools/spikes/samus-all/statue.py [--fusion-base vanilla]
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402
from emu_checks import save_survival as SS  # noqa: E402

CTL = 0x0203B000


def st(t, tag):
    return {"tag": tag, "frame": t.frame(), "aria_frame": t.read(0x02000000), "menu": t.read(0x02000064, 8),
            "upd": t.read(CTL + 4), "draw_pending": t.read(CTL + 0x15, 8), "oam_n": t.read(CTL + 0x14, 8),
            "place": [t.read(CTL + 0xB4 + i, 8) for i in range(4)], "slot0_flags": hex(t.read(0x020004E4 + 0x58, 8)),
            "dispcnt": hex(t.read(0x04000000, 16)), "x": t.read(0x02035800 + 0x1244 + 0x16, 16) // 4 - 64}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fusion-base", default="vanilla")
    ap.add_argument("--plain", action="store_true", help="the same on the plain image (Soma; soma_oam.py builds it)")
    ap.add_argument("--out", default=os.path.join("build", "samus-fix"), help="folder under build/ (images as run_all.py)")
    a = ap.parse_args()
    out = os.path.join(ROOT, a.out)
    img = os.path.join(out, ("img-plain-castle-corridor-00-00" if a.plain else
                             "img-%s-castle-corridor-00-00" % a.fusion_base), "combined.gba")
    od = os.path.join(out, ("plain" if a.plain else a.fusion_base) + "-statue")
    os.makedirs(od, exist_ok=True)
    log = []
    t = T.Tracer(img, os.path.join(out, "scratch"), timeout=58)
    try:
        t.until(1500, 0x02000064, 8, "==", 1)
        t.run(30)
        log.append(st(t, "play"))
        r = SS.aria_statue_save(t)
        log.append(dict(st(t, "after-route"), save=r))
        # The routine walks Soma 16 frames right; Samus stops short of the statue (x 95). Walk her onto it and ask
        # again: UP, then A while Aria's lock byte is set (the routine's own loop).
        t.keys("RIGHT")
        t.run(12)
        t.keys("none")
        t.run(20)
        log.append(st(t, "at-statue"))
        t.press("UP", 4, 20)
        t.shot(os.path.join(od, "0-prompt.png"))
        locks = 0
        for _ in range(12):
            t.run(30)
            if t.read(SS.C.A_LOCK, 8) != 0:
                locks += 1
                t.press("A", 4, 20)
        SS.aria_wait_control(t, 1200)
        log.append(dict(st(t, "after-save"), lock_frames=locks))
        t.shot(os.path.join(od, "1-after-save.png"))
        t.keys("LEFT")
        t.run(40)
        t.keys("none")
        t.press("B", 3, 10)
        t.run(4)
        log.append(st(t, "walk-shoot"))
        t.shot(os.path.join(od, "2-walk-shoot.png"))
        trace = os.path.join(od, "sram-trace.csv")
        t.save_trace(trace)
        reads = t.reads()
        # Ownership of every save-chip store and load (verifier, 2026-11-11: the classify result was quoted but not
        # computed by this script).
        info = json.load(open(os.path.join(os.path.dirname(img), "combined.json")))
        own = T.classify(trace, T.writers(info), SS.C.savelayout.load(), reads=reads)
        log.append({"classify": {k: own[k] for k in ("ok", "stores", "violations", "first_violations", "by_writer")}})
    except Exception as e:  # noqa: BLE001
        log.append({"error": repr(e)})
    finally:
        t.close()
    json.dump(log, open(os.path.join(od, "log.json"), "w"), indent=1)
    for x in log:
        print(x)


if __name__ == "__main__":
    main()
