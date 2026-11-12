#!/usr/bin/env python3
"""Probe 2 (docs/design/m4-demo-world.md): the inputs of the wooden door's "open" test (vanilla 0x0804DAB4, state 0)
while a hero stands at 00-05's door from inside the room: the hero entity's flags (+0x10), screen x/y (+0x42, +0x46)
and flip byte (+0x58), the door entity's state (+0x0A), x/y and flip byte, and the player-block flags word 0x02013260.

    python3 tools/spikes/demo-world/door_probe2.py RUN soma|samus [mars-demo|vanilla] [poke]

With `poke` the DOOR entity's screen y (+0x46) is written to the hero's y + 1 before every frame from frame 180 on
(where Soma's door has it): a test that the y window is the input that fails; it changes nothing in the build.
Output: one line per change. Emulator only.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "demo-survey-castle"))
import drive as D  # noqa: E402
import sram_trace as T  # noqa: E402

SLOT, P0, DOOR, FLAGS = 0x84, 0x020004E4, 0x020004E4 + 28 * 0x84, 0x02013260


def main():
    run, hero = sys.argv[1], sys.argv[2]
    base = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "poke" else "mars-demo"
    poke = "poke" in sys.argv
    out = os.path.join(ROOT, "build", "demo-world", run)
    os.makedirs(out, exist_ok=True)
    img = D.image(base, hero, "aria:bound-00-04-left")
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=58)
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
        for f in range(400):
            t.run(1)
            if d.state()["x"] >= 70:
                break
        t.keys("none")
        t.run(20)
        t.keys("LEFT")
        last = None
        for f in range(300):
            if poke and f >= 180:
                t.write(DOOR + 0x46, 16, (t.read(P0 + 0x46, 16) + 1) & 0xFFFF)
            t.run(1)
            p, q = t.mem(P0, SLOT), t.mem(DOOR, SLOT)
            k = (int.from_bytes(p[0x10:0x14], "little"), int.from_bytes(p[0x46:0x48], "little", signed=True),
                 p[0x58], q[0x0A], int.from_bytes(q[0x42:0x44], "little", signed=True),
                 int.from_bytes(q[0x46:0x48], "little", signed=True), q[0x58], t.read(FLAGS, 32))
            if k != last:
                print("f %3d room %s x %4d | hero +10 %08X sy %d +58 %02X | door st %d sx %d sy %d +58 %02X | flags %08X"
                      % (f, d.room(), int.from_bytes(p[0x42:0x44], "little", signed=True), k[0], k[1], k[2], k[3], k[4],
                         k[5], k[6], k[7]))
                last = k
            if d.room() != "00-05":
                break
        t.keys("none")
        d.shot("end")
    finally:
        t.close()


if __name__ == "__main__":
    main()
