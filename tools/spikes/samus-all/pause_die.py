"""samus-all, items 2 and 5 (docs/design/port-samus-all.md): with Samus as the player, (a) START opens Aria's pause
menu and START closes it, (b) energy reaching 0 from an Aria enemy's hit takes Aria's own death path. One tracer
session each (< 60 s). Compare with Soma: --soma runs the same script with the selector on Soma (CTL+0xBA = 1 written
before the player is created is not possible from the tracer, so --soma uses a plain image without the unit).

    python3 tools/spikes/samus-all/pause_die.py [--fusion-base vanilla] [--soma] [--nobuild]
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

CTL = 0x0203B000
A_MENU, A_FRAME, HP, HERO, P = 0x02000064, 0x02000000, 0x0201327A, 0x02013266, 0x020004E4
ARRIVAL = "castle-corridor-00-00"


def st(t, tag):
    return {"tag": tag, "frame": t.frame(), "aria_frame": t.read(A_FRAME), "menu": t.read(A_MENU, 8),
            "hero_byte": t.read(HERO, 8), "hp": t.read(HP, 16), "upd": t.read(CTL + 4),
            "slot0_update": hex(t.read(P)), "inv_1E": t.read(P + 0x1E, 8), "handoffs": t.read(CTL + 0xC0), "x": t.read(0x02035800 + 0x1244 + 0x16, 16) // 4 - 64,
            "gamemode": [t.read(0x02000000 + o, 8) for o in (0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x66)]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fusion-base", default="vanilla")
    ap.add_argument("--soma", action="store_true", help="the same script on a plain image (Soma, no unit)")
    ap.add_argument("--nobuild", action="store_true")
    ap.add_argument("--handoff", action="store_true", help="CTL+0xBB bit2: at HP 0 slot 0 goes to Soma's update (death)")
    ap.add_argument("--out", default=os.path.join("build", "samus-fix"), help="output folder under build/")
    a = ap.parse_args()
    out = os.path.join(ROOT, a.out)
    name = ("plain" if a.soma else a.fusion_base) + "-pause-die" + ("-handoff" if a.handoff else "")
    d = os.path.join(out, "img-" + ("plain" if a.soma else a.fusion_base) + "-pause-die")
    if not a.nobuild:
        build_combined.build(units="aria", out_dir=d, cold_boot_arrival="aria:" + ARRIVAL,
                             test_hooks=() if a.soma else ("samus-all",), fusion_base=a.fusion_base)
    od = os.path.join(out, name)
    os.makedirs(od, exist_ok=True)
    log = []
    t = T.Tracer(os.path.join(d, "combined.gba"), os.path.join(out, "scratch"), timeout=58)
    try:
        met, fr = t.until(1500, A_MENU, 8, "==", 1)
        t.run(60)
        log.append(st(t, "play"))
        t.press("START", 4, 60)
        log.append(st(t, "start-pressed"))
        t.shot(os.path.join(od, "1-pause.png"))
        for key in ("B", "B", "START", "B", "START"):
            if t.read(A_MENU, 8) == 1:
                break
            t.press(key, 4, 40)
        t.run(30)
        log.append(st(t, "closed"))
        t.shot(os.path.join(od, "2-closed.png"))
        # Death: energy 1, then walk right into the corridor's zombies until the HP word drops or 1560 frames pass.
        t.write(HP, 16, 1)
        t.write(CTL + 0x34, 16, 1)                 # her last-seen HP too, so the write is not taken as a hit
        if a.handoff:
            t.write(CTL + 0xBB, 8, t.read(CTL + 0xBB, 8) | 4)
        # Walk right through the door into the zombie corridor and on; the zombies there reach her (verifier,
        # 2026-11-11: once slot 0 +0x1E counts down; before that no enemy could touch her).
        t.keys("RIGHT")
        for i in range(260):
            t.run(6)
            if t.read(HP, 16) != 1 or t.read(A_MENU, 8) not in (1, 3):
                break
        t.keys("none")
        log.append(st(t, "hp0"))
        t.shot(os.path.join(od, "3-hit.png"))
        for k in range(8):
            t.run(60)
            log.append(st(t, "after-%d" % k))
            if k == 1:
                t.shot(os.path.join(od, "3b-dying.png"))
        t.shot(os.path.join(od, "4-after.png"))
    except Exception as e:  # noqa: BLE001
        log.append({"error": repr(e)})
    finally:
        t.close()
    json.dump(log, open(os.path.join(od, "log.json"), "w"), indent=1)
    for x in log:
        print(x)


if __name__ == "__main__":
    main()
