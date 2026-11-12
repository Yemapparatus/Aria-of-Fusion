#!/usr/bin/env python3
"""Probe (docs/design/m4-demo-world.md): what a castle wooden door (special object 0x00) does while a hero stands at
it from inside the room. Uses the castle survey's driver and its no-links cold-boot images.

    python3 tools/spikes/demo-world/door_probe.py RUN soma|samus [mars-demo|vanilla]

Arrives at aria:bound-00-04-left, walks right into 00-05 and on to room x 70 (past the door), turns and holds LEFT
for 260 frames, logging per frame the hero's room x, every entity slot whose bytes change (slot index and the
changed offsets) and two bytes of the door's slot (22 in this room: +9 and +89, the ones that change).
Output: build/demo-world/RUN/probe.json and screenshots. Emulator only.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "demo-survey-castle"))
import drive as D  # noqa: E402
import sram_trace as T  # noqa: E402

SLOT, NSLOT, P0 = 0x84, 40, 0x020004E4


def main():
    run, hero = sys.argv[1], sys.argv[2]
    base = sys.argv[3] if len(sys.argv) > 3 else "mars-demo"
    out = os.path.join(ROOT, "build", "demo-world", run)
    os.makedirs(out, exist_ok=True)
    img = D.image(base, hero, "aria:bound-00-04-left")
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=58)
    log = []
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        for _ in range(120):
            t.run(10)
            if t.read(D.A_GS, 8) == 4 and t.read(D.A_MENU, 8) == 1 and t.read(D.A_LOCK, 8) == 0 and t.read(P0) != 0:
                break
        t.run(30)
        d = D.Drive(t, out, hero)
        d.step("RIGHT:300!")
        t.keys("RIGHT")
        ent = []
        for f in range(400):
            t.run(1)
            b = t.mem(P0 + 22 * SLOT, SLOT)
            ent.append({"f": f, "x": d.state()["x"], "b9": b[9], "b89": b[89]})
            if ent[-1]["x"] >= 70:
                break
        t.keys("none")
        t.run(20)
        log.append({"entry": ent})
        prev = t.mem(P0, SLOT * NSLOT)
        t.keys("LEFT")
        for f in range(260):
            t.run(1)
            cur = t.mem(P0, SLOT * NSLOT)
            ch = {}
            for s in range(1, NSLOT):
                a, b = prev[s * SLOT:(s + 1) * SLOT], cur[s * SLOT:(s + 1) * SLOT]
                if a != b:
                    ch[s] = [i for i in range(SLOT) if a[i] != b[i]]
            st = d.state()
            log.append({"f": f, "x": st["x"], "y": st["y"], "room": st["room"], "changed": ch,
                        "b9": cur[22 * SLOT + 9], "b89": cur[22 * SLOT + 89]})
            prev = cur
            if st["room"] != "00-05":
                break
            if f in (60, 120, 200):
                d.shot("probe-%d" % f)
        t.keys("none")
        d.shot("end")
        # the slots that hold something, for the record
        slots = []
        for s in range(NSLOT):
            b = cur[s * SLOT:(s + 1) * SLOT]
            if any(b[:4]):
                slots.append({"slot": s, "update": "0x%08X" % int.from_bytes(b[0:4], "little"),
                              "sx": int.from_bytes(b[0x42:0x44], "little", signed=True),
                              "sy": int.from_bytes(b[0x46:0x48], "little", signed=True)})
    finally:
        t.close()
    with open(os.path.join(out, "probe.json"), "w") as f:
        json.dump({"run": run, "hero": hero, "base": base, "log": log, "slots": slots}, f, indent=1)
    ent = log.pop(0)["entry"]
    last = None
    for e in ent:
        k = (e["b9"], e["b89"])
        if k != last:
            print("entry frame", e["f"], "x", e["x"], "slot22 +9/+89", k)
            last = k
    print("entry: passed at frame", ent[-1]["f"], "x", ent[-1]["x"])
    last = None
    for e in log:
        k = (e["b9"], e["b89"])
        if k != last:
            print("back frame", e["f"], "x", e["x"], "slot22 +9/+89", k)
            last = k
    xs = [e["x"] for e in log]
    print("x first/last/min", xs[0], xs[-1], min(xs), "frames", len(log), "end room", log[-1]["room"])
    seen = {}
    for e in log:
        for s, offs in e["changed"].items():
            seen.setdefault(s, set()).update(offs)
    for s in sorted(seen):
        print("slot", s, "changed offsets", sorted(seen[s]))
    for s in slots:
        print(s)


if __name__ == "__main__":
    main()
