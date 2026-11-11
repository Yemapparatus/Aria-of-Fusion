#!/usr/bin/env python3
"""SP-05 samus-ram: record which RAM Samus's code touches, and what Aria uses in play (research only).

    python3 tools/spikes/samus-ram/mkdriver.py          # build the RAM-map tracer (build/samus-ram/bin/ram_trace)
    python3 tools/spikes/samus-ram/run.py fusion        # session 1: Samus in play, map saved to build/samus-ram/
    python3 tools/spikes/samus-ram/run.py aria          # session 2: Soma in play after the demo's tube crossing
    python3 tools/spikes/samus-ram/analyse.py           # tables for docs/design/port-samus-ram.md

Image: build/demo/aria-of-fusion-demo.gba (the demo: New on FILE 1 puts Samus in the tube room; LEFT crosses into
Aria room 03-23). Fusion is unmodified at 0x08000000 in that image, so Fusion PCs are vanilla. One session each,
under 60 s of wall time, through the machine-wide emulator lock (tools/sram_trace.Tracer).
"""
import json
import os
import sys
import time

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-ram")
BIN = os.path.join(OUT, "bin", "ram_trace")
IMG = os.path.join(ROOT, "build", "demo", "aria-of-fusion-demo.gba")

# Fusion ROM ranges (vanilla bus addresses; function addresses from ref/mf src/*.c @brief comments, file ends from
# the next file in ref/mf linker.ld): tag 0 samus.c, 1 projectile.c, 2 hud.c.
RANGES = [(0, 0x08004D60, 0x0800C9E0), (1, 0x0808116C, 0x08084D74), (2, 0x080719F8, 0x08072788)]
F_MODE = 0x03000BDE
EQUIP = 0x03001310
A_VEC = 0x03003CD0                      # Aria's IRQ handler in IWRAM (tools/emu_checks/adventure_play.py)


def tracer():
    sram_trace.build = lambda force=False: BIN
    sram_trace.BIN = BIN
    t = sram_trace.Tracer(IMG, os.path.join(OUT, "scratch"), timeout=58)
    for tag, lo, hi in RANGES:
        t.cmd("ram range %d 0x%08X 0x%08X" % (tag, lo, hi))
    return t


def ram_save(t, name):
    """The tracer's command parser splits on blanks: hand it a path relative to its working directory."""
    rel = os.path.relpath(os.path.join(OUT, name))
    if " " in rel:
        raise SystemExit("run from the repository root (the map path must have no blanks)")
    t.cmd("ram save " + rel)


def press(t, k, hold, rel=4):
    t.keys(k)
    t.run(hold)
    t.keys("none")
    t.run(rel)


def to_fusion_play(t, log):
    t.run(200)
    press(t, "A", 2, 6)
    press(t, "A", 2, 6)
    for _ in range(80):
        t.run(10)
        if t.read(F_MODE, 16) == 1:
            break
    t.run(60)
    log.append(("fusion_mode", t.read(F_MODE, 16), t.frame()))


def grant(t):
    """Missiles, bombs, power bombs, morph ball, high jump, charge beam: so every weapon path runs."""
    t.write(EQUIP + 4, 16, 50)
    t.write(EQUIP + 6, 16, 50)
    t.write(EQUIP + 8, 8, 10)
    t.write(EQUIP + 9, 8, 10)
    t.write(EQUIP + 10, 8, 0x1F)
    t.write(EQUIP + 11, 8, 0x31)
    t.write(EQUIP + 12, 8, 0x41)


def samus_play(t, shots):
    t.cmd("ram on")
    t.run(30)                                   # standing
    press(t, "RIGHT", 40)                       # running
    press(t, "A", 20, 30)                       # jump
    press(t, "RIGHT+A", 25, 30)                 # running jump
    press(t, "B", 2, 20)                        # beam
    press(t, "B", 70, 40)                       # charge beam
    t.keys("R")
    t.run(4)
    t.keys("R+B")
    t.run(3)
    t.keys("R")
    t.run(30)                                   # missile
    t.keys("none")
    t.run(10)
    press(t, "UP+B", 3, 20)                     # beam upwards
    t.shot(os.path.join(OUT, shots + "-a.png"))
    press(t, "DOWN", 3, 6)
    press(t, "DOWN", 3, 10)                     # morph
    press(t, "B", 2, 70)                        # bomb
    press(t, "R+B", 3, 160)                     # power bomb
    t.shot(os.path.join(OUT, shots + "-b.png"))
    press(t, "UP", 3, 10)
    press(t, "UP", 3, 20)                       # stand up
    press(t, "LEFT", 30)
    e = t.read(EQUIP, 16)
    t.write(EQUIP, 16, 20)                      # low energy (low-health sound path)
    t.run(60)
    t.write(EQUIP, 16, e)


A_FRAME, A_GS, A_LOCK, A_MENU, A_ROOM, A_HP, A_PUPD = (0x02000000, 0x02000010, 0x0200001B, 0x02000064, 0x02000088,
                                                       0x0201327A, 0x020004E4)   # tools/emu_checks/_common.py
A_SECTOR_TABLE = 0x08001990                                                  # tools/emu_checks/aria_route.py


def aria_vanilla(log):
    """Vanilla Aria (the user's ROM, no kernel): new game to control, then play, a pause, the map, damage from the
    first enemies, and a teleport tour through ten areas (the aria-route check's method). The whole session is mapped
    from power-on, as a second, kernel-free witness of what Aria uses."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import projconfig
    rom = projconfig.path(projconfig.load(), "ARIA_ROM")
    sram_trace.build = lambda force=False: BIN
    sram_trace.BIN = BIN
    t = sram_trace.Tracer(rom, os.path.join(OUT, "scratch"), timeout=58)
    t.cmd("ram stacktop 0x03008000")

    def in_control():
        return (t.read(A_GS, 8) == 4 and t.read(A_MENU, 8) == 1 and t.read(A_LOCK, 8) == 0
                and t.read(A_PUPD) != 0 and t.read(A_HP, 16) > 0)
    try:
        t.cmd("ram on")
        t.until(3000, A_GS, 8, "==", 1)
        t.until(3000, A_LOCK, 8, "==", 0)
        t.run(120)
        for _ in range(40):
            if t.read(A_GS, 8) == 2:
                break
            press(t, "A", 4, 30)
        press(t, "A", 4, 40)
        press(t, "A", 4, 40)
        for _ in range(6):
            press(t, "START", 4, 40)
            if t.until(300, A_GS, 8, "==", 4)[0]:
                break
            press(t, "A", 4, 40)
        spent = 0
        while spent < 12000:
            if in_control():
                t.run(60)
                if in_control():
                    break
                continue
            press(t, "B", 4, 30) if t.read(A_MENU, 8) == 6 else press(t, "A", 2, 10)
            spent += 12
        log.append(("control", t.frame()))
        ram_save(t, "aria-vanilla-boot.map")    # power-on to control (Aria's start-up clears all RAM by DMA)
        t.cmd("ram clear")                      # aria-vanilla.map: from control on
        hp = t.read(A_HP, 16)
        press(t, "RIGHT", 240)
        press(t, "A", 20, 30)
        press(t, "B", 3, 30)
        press(t, "RIGHT+B", 120, 10)
        press(t, "UP+B", 3, 40)
        press(t, "R", 3, 30)
        press(t, "START", 4, 90)
        press(t, "A", 2, 40)
        for _ in range(4):
            press(t, "B", 2, 30)
        press(t, "SELECT", 2, 60)
        for _ in range(3):
            press(t, "B", 2, 30)
        press(t, "RIGHT", 300)
        log.append(("hp_before_after", hp, t.read(A_HP, 16)))
        t.shot(os.path.join(OUT, "aria-vanilla-a.png"))
        sect_tab = t.read(A_SECTOR_TABLE)
        rooms = []
        for sct in range(1, 11):
            rp = t.read(t.read(sect_tab + sct * 4))
            t.write(0x020003F8, 32, rp)
            t.write(0x020003FC, 32, 0)
            t.write(0x02000400, 32, 120 | (100 << 16))
            t.write(A_MENU + 1, 8, 0)
            t.write(A_MENU, 8, 8)
            ok, fr = t.until(600, A_ROOM, 32, "==", rp)
            press(t, "LEFT+A", 30, 30)
            press(t, "RIGHT+B", 30, 60)
            rooms.append((sct, ok, fr))
        log.append(("tour", rooms))
        t.shot(os.path.join(OUT, "aria-vanilla-b.png"))
        ram_save(t, "aria-vanilla.map")
        log.append(("frame", t.frame()))
    finally:
        t.close()


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "fusion"
    if which == "aria-vanilla":
        log = []
        aria_vanilla(log)
        with open(os.path.join(OUT, which + "-log.json"), "w") as fh:
            json.dump(log, fh, indent=1, default=str)
        print(json.dumps(log, default=str))
        return
    os.makedirs(OUT, exist_ok=True)
    log, t0 = [], time.time()
    t = tracer()
    try:
        to_fusion_play(t, log)
        grant(t)
        t.run(10)
        if which == "fusion":
            samus_play(t, "fusion")
            log.append(("regs", t.cmd("ram regs")))
            ram_save(t, "fusion-play.map")      # before the door: play only
            # the door: LEFT out of the tube room. Marking stops when Aria's engine has taken over.
            t.keys("LEFT")
            for _ in range(60):
                t.run(5)
                if t.read(F_MODE, 16) != 1:
                    break
            log.append(("left_fusion_mode", t.read(F_MODE, 16), t.frame()))
            ram_save(t, "fusion.map")
            t.keys("none")
        else:
            t.cmd("ram stacktop 0x03008000")    # Aria's stack top is not known here: scan everything (no tags)
            t.cmd("ram clear")
            t.keys("LEFT")
            for _ in range(120):
                t.run(5)
                if t.read(0x03007FFC, 32) == A_VEC:
                    break
            log.append(("aria_vec", t.frame()))
            t.keys("none")
            t.run(150)                          # the hand-over and Aria's first frames in 03-23
            t.shot(os.path.join(OUT, "aria-a.png"))
            t.cmd("ram clear")
            t.cmd("ram on")
            t.run(30)
            press(t, "LEFT", 360)               # across 03-23 and through its west door into 03-20 (an Aria door)
            t.shot(os.path.join(OUT, "aria-b.png"))
            press(t, "A", 20, 30)               # jump
            press(t, "B", 3, 30)                # attack
            press(t, "UP+B", 3, 40)             # bullet soul
            press(t, "R", 3, 30)                # back dash
            press(t, "DOWN", 20, 10)
            press(t, "LEFT+A", 30, 30)
            press(t, "START", 2, 60)            # pause menu
            press(t, "A", 2, 40)                # into SOULSET
            for _ in range(4):
                press(t, "B", 2, 30)
            press(t, "SELECT", 2, 60)           # map
            for _ in range(3):
                press(t, "B", 2, 30)
            log.append(("regs", t.cmd("ram regs")))
            press(t, "LEFT", 200)
            t.shot(os.path.join(OUT, "aria-c.png"))
            press(t, "RIGHT+A", 40, 30)
            ram_save(t, "aria.map")
        log.append(("frame", t.frame(), "wall", round(time.time() - t0, 1)))
    finally:
        t.close()
    with open(os.path.join(OUT, which + "-log.json"), "w") as fh:
        json.dump(log, fh, indent=1, default=str)
    print(json.dumps(log, default=str))


if __name__ == "__main__":
    main()
