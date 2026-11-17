#!/usr/bin/env python3
"""soma-pickups spike (research only; docs/design/m8-soma-pickups.md 12): the Quarantine Bay (Main Deck room 71) with
Soma in the built playtest image (`make samus-mode`).

    python3 tools/spikes/soma-pickups/quarantine.py [walk|put]

New as SOMA on a blank chip, the castle's opening skipped (A, START), Mina's "Go to the station?", Yes, Fusion's release
under the ship and a RIGHT tap (as slice.py). Then Fusion's own room load from door 167 (Main Deck room 71's only
door, its right wall). Read: the clip and BG1 values at the seed's block (6, 9) in the loaded room (MARS LevelLayers),
lane P's struct Pk. `walk`: LEFT held with A pressed at each wall, x and y every 10 frames, until the tank's touch
(MARS LastTankCollected) or 600 frames; `put`: his position written into the block (as slice.py). Then the box (A
every 40 frames), his record's Malphas bytes, his abilities, and a jump with and without a second A in the air
(the top of each). Pictures in build/soma-pickups/quarantine/.
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as M  # noqa: E402
import slice as SL  # noqa: E402
import sram_trace as T  # noqa: E402

F_X, F_Y = 0x0300125A, 0x0300125C
LAYERS = 0x03000084
PK, REC = 0x03006400, 0x0203E800


def block(t, layer, x, y):
    data, stride = t.read(LAYERS + layer, 32), t.read(LAYERS + layer + 4, 16)
    return t.read(data + 2 * (y * stride + x), 16)


def jump(t, second):
    y0, top, ys = t.read(F_Y, 16), None, []
    t.keys("A")
    for f in range(90):
        if f == 10:
            t.keys("none")
        if second and f == 16:
            t.keys("A")
        if second and f == 22:
            t.keys("none")
        t.run(1)
        y = t.read(F_Y, 16)
        ys.append((y // 4, t.read(0x03006025, 8)))
        top = y if top is None or y < top else top
    t.keys("none")
    t.run(40)
    return {"y0": y0 // 4, "top": top // 4, "height_px": (y0 - top) // 4, "back": t.read(F_Y, 16) // 4,
            "ys": ys[:40]}


def main():
    how = sys.argv[1] if len(sys.argv) > 1 else "walk"
    img = os.environ.get("IMG") or os.path.join(ROOT, "build", "samus-mode", "aria-of-fusion-samus-mode.gba")
    out = os.path.join(ROOT, "build", "soma-pickups", "quarantine")
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=100)
    P = []
    p = AP.Play(t, P)
    log = {"how": how}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 1, P, "New as SOMA")
        for _ in range(200):
            t.run(1)
        for _ in range(30):
            p.press("A", 4, 12)
        p.press("START", 4, 20)
        q = M.talk(p, M.MINA_X)
        M.go_yes(p, P, "yes")
        log["release"] = M.release(t)
        t.keys("RIGHT")
        t.run(2)
        t.keys("none")
        t.run(20)
        log["abil_before"] = t.read(0x03006022, 8)
        log["room"] = SL.load_room(t, 0, 167)
        log["at_door"] = [t.read(F_X, 16), t.read(F_Y, 16)]
        log["clip_bg1"] = [hex(block(t, 0x18, 6, 9)), hex(block(t, 0x08, 6, 9))]
        log["pk0"] = bytes(t.mem(PK, 0x10)).hex()
        t.shot(os.path.join(out, "1-room.png"))
        if how == "put":
            for _ in range(3):
                t.write(F_X, 16, 6 * 64 + 32)
                t.write(F_Y, 16, 10 * 64 - 1)
                t.run(1)
        else:
            trail, lastx, still = [], None, 0
            for f in range(900):
                if t.read(SL.LAST_TANK, 16):
                    break
                x = t.read(F_X, 16)
                still = still + 1 if x == lastx else 0
                lastx = x
                k = "LEFT"
                if still >= 4 and f % 30 < 14:
                    k = "LEFT+A"
                t.keys(k)
                t.run(1)
                if f % 10 == 0:
                    trail.append([f, x // 4, t.read(F_Y, 16) // 4])
            t.keys("none")
            log["trail"] = trail
        log["touch_close"] = SL.wait_tank(t, os.path.join(out, "2-box.png"))
        log["text"] = SL.text(t)
        log["pk1"] = bytes(t.mem(PK, 0x10)).hex()
        rec = bytes(t.mem(REC + 0x10, 0x190))
        log["malphas"] = {"owned+0x137": hex(rec[0x137]), "on+0x13A": hex(rec[0x13A])}
        log["abil_after"] = t.read(0x03006022, 8)
        log["clip_after"] = hex(block(t, 0x18, 6, 9))
        t.run(30)
        log["jump1"] = jump(t, False)
        log["jump2"] = jump(t, True)
        t.shot(os.path.join(out, "3-after.png"))
        log["problems"] = P
    finally:
        t.close()
        print(json.dumps(log, indent=1))
        with open(os.path.join(out, "log-%s.json" % how), "w") as f:
            json.dump(log, f, indent=1)


if __name__ == "__main__":
    main()
