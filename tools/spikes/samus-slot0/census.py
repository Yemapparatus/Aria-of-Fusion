"""samus-slot0 spike, step 1: census of Aria's own accesses to the player entity (slot 0) and the hero byte.

Builds slot_watch.c against the libmgba SDK beside GBA_RUNNER (as tools/sram_trace.py does), runs ROM (vanilla Aria
or an Aria-only image) through a new game and a short route in phases, and writes build/samus-slot0/<tag>/census.csv
plus screenshots. One emulator session under 60 s; takes the project's emulator lock.
Usage: python3 tools/spikes/samus-slot0/census.py ROM TAG
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import emu  # noqa: E402
import sram_trace  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-slot0")
BIN = os.path.join(OUT, "slot_watch")
GAMESTATE, INPUTLOCK, MENUSTATE, PLAYER = 0x02000010, 0x0200001B, 0x02000064, 0x020004E4


def build():
    src = os.path.join(HERE, "slot_watch.c")
    if os.path.isfile(BIN) and os.path.getmtime(BIN) >= os.path.getmtime(src):
        return
    sdk = sram_trace.sdk_dir()
    os.makedirs(OUT, exist_ok=True)
    subprocess.run(["gcc", "-O2", "-std=gnu11", "-Wall", "-I", os.path.join(sdk, "include"), src,
                    os.path.join(sdk, "lib", "libmgba.a"), "-lm", "-lpthread", "-o", BIN], check=True)


class W:
    def __init__(self, rom, delta=0):
        build()
        emu.heavy_acquire()
        self.p = subprocess.Popen([BIN, rom, "58", hex(delta)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                  bufsize=1)
        self.p.stdout.readline()

    def cmd(self, line):
        self.p.stdin.write(line + "\n")
        self.p.stdin.flush()
        l = self.p.stdout.readline()
        if not l:
            raise RuntimeError("driver exited")
        return json.loads(l)

    def rd(self, a, bits=32):
        return self.cmd("read 0x%X %d" % (a, bits))["value"]

    def press(self, k, h=4, r=10):
        return self.cmd("press %s %d %d" % (k, h, r))

    def close(self):
        try:
            self.cmd("quit")
        finally:
            self.p.wait(timeout=5)
            emu.heavy_release()


def new_game(e, combined=False, dummy=False):
    if combined:  # the kernel boots Aria when SELECT is held at power-on
        e.cmd("keys SELECT")
        e.cmd("reset")
        e.cmd("run 20")
        e.cmd("keys none")
    e.cmd("until 4000 0x%X 8 == 1" % GAMESTATE)
    e.cmd("until 4000 0x%X 8 == 0" % INPUTLOCK)
    e.cmd("run 120")
    for _ in range(40):
        if e.rd(GAMESTATE, 8) == 2:
            break
        e.press("A", 4, 30)
    if dummy:  # samus-dummy test unit: the next player create makes the third hero (hero byte 2)
        e.cmd("write 0x0203F810 32 %d" % 0x53414D44)
    e.press("A", 4, 40)
    e.press("A", 4, 40)
    for _ in range(6):
        e.press("START", 4, 40)
        if e.cmd("until 300 0x%X 8 == 4" % GAMESTATE)["met"]:
            break
        e.press("A", 4, 40)
    for _ in range(600):
        if (e.rd(GAMESTATE, 8) == 4 and e.rd(MENUSTATE, 8) == 1 and e.rd(INPUTLOCK, 8) == 0 and e.rd(PLAYER)):
            e.cmd("run 60")
            if e.rd(MENUSTATE, 8) == 1 and e.rd(INPUTLOCK, 8) == 0:
                return
            continue
        if e.rd(MENUSTATE, 8) == 6:
            e.press("B", 4, 30)
        else:
            e.press("A", 2, 10)
    raise RuntimeError("no control")


def sram(e):
    """The 32 KiB save chip, byte by byte through the bus (not traced)."""
    return bytes(e.rd(0x0E000000 + i, 8) for i in range(0x8000))


def state(e):
    return {"hurt": [e.rd(0x03001A50 + 2 * i, 16) for i in range(4)], "stats": [e.rd(0x0203F814), e.rd(0x0203F818)], "upd2": hex(e.rd(PLAYER + 4)), "x": e.rd(PLAYER + 0x40), "y": e.rd(PLAYER + 0x44), "upd": hex(e.rd(PLAYER)),
            "hp": e.rd(0x0201327A, 16), "menu": e.rd(MENUSTATE, 8), "room": hex(e.rd(0x02000088)), "map": hex(e.rd(0x0200008C)),
            "hero": e.rd(0x02013266, 8)}


def main():
    rom, tag = sys.argv[1], sys.argv[2]
    mode = sys.argv[3] if len(sys.argv) > 3 else "vanilla"  # vanilla | combined | dummy (combined + samus-dummy); combined images built with --boot-selector
    combined = mode != "vanilla"
    delta = 0
    if combined:
        import layout
        delta = layout.load().to_combined("aria", 0x08001990) - 0x08001990
    od = os.path.join(OUT, tag)
    os.makedirs(od, exist_ok=True)
    e = W(rom, delta)
    log = [("mode", mode, hex(delta))]
    try:
        new_game(e, combined, mode == "dummy")
        log.append(("control", state(e)))
        e.cmd("phase 1")  # idle and walk in the first room
        e.cmd("run 60")
        e.cmd("keys LEFT")
        e.cmd("run 40")
        e.cmd("keys RIGHT")
        e.cmd("run 60")
        e.press("A", 10, 40)
        log.append(("walk", state(e)))
        e.cmd("shot %s/p1.bmp" % od)
        e.cmd("phase 2")  # keep walking right: enemies, doors, room changes; attack now and then
        for i in range(40):
            e.cmd("keys RIGHT")
            e.cmd("run 30")
            e.press("RIGHT+B", 4, 2)
            if i % 5 == 4:
                e.press("RIGHT+A", 12, 4)
        log.append(("route", state(e)))
        e.cmd("shot %s/p2.bmp" % od)
        e.cmd("phase 3")  # pause menu open and close
        e.cmd("keys none")
        e.press("START", 4, 60)
        e.cmd("shot %s/p3.bmp" % od)
        e.press("B", 4, 30)
        e.press("START", 4, 60)
        log.append(("pause", state(e)))
        e.cmd("phase 4")  # stand still (idle baseline after all that)
        e.press("B", 4, 30)
        e.cmd("run 120")
        log.append(("idle", state(e)))
        e.cmd("phase 0")
        # teleport (aos-kb) into Dance Hall 03-20 near its right door; camera (0,48) as measured for crossings/aria.json
        st = e.rd(0x08001990 + delta)
        r20 = e.rd(e.rd(st + 3 * 4) + 20 * 4)
        e.cmd("write 0x020003F8 32 %d" % r20)
        e.cmd("write 0x020003FC 32 %d" % (48 << 16))
        e.cmd("write 0x02000400 32 %d" % (200 | (111 << 16)))
        e.cmd("write 0x02000065 8 0")
        e.cmd("write 0x02000064 8 8")
        e.cmd("until 600 0x02000088 32 == %d" % r20)
        e.cmd("until 600 0x02000064 8 == 1")
        e.cmd("run 30")
        log.append(("teleported", state(e)))
        e.cmd("shot %s/p5a.bmp" % od)
        e.cmd("phase 5")  # walk right through the ordinary door into the save room 03-21
        e.cmd("keys RIGHT")
        for _ in range(20):
            e.cmd("run 20")
            if e.rd(0x02000088) != r20 and e.rd(0x02000064, 8) == 1:
                break
        e.cmd("keys none")
        e.cmd("run 40")
        log.append(("door", state(e)))
        e.cmd("shot %s/p5b.bmp" % od)
        e.cmd("phase 6")  # walk to the statue (room centre) and save: UP, then confirm with A
        e.cmd("keys RIGHT")
        for _ in range(40):
            e.cmd("run 4")
            if e.rd(PLAYER + 0x40) >> 16 >= 112:
                break
        e.cmd("keys none")
        e.cmd("run 20")
        chip0 = sram(e)
        e.press("UP", 6, 60)
        e.cmd("shot %s/p6a.bmp" % od)
        for _ in range(6):
            e.press("A", 4, 40)
        e.cmd("shot %s/p6b.bmp" % od)
        log.append(("save", state(e)))
        chip1 = sram(e)
        diff = [i for i in range(len(chip0)) if chip0[i] != chip1[i]]
        log.append(("chip_changed", len(diff), hex(diff[0]) if diff else None, hex(diff[-1]) if diff else None))
        log.append(("save_sector_room", [e.rd(0x0200009E, 8), e.rd(0x0200009F, 8)]))
        e.cmd("phase 0")
        e.cmd("dump %s/census.csv" % od)
        log.append(("status", e.cmd("status")))
    finally:
        e.close()
    with open(os.path.join(od, "log.json"), "w") as f:
        json.dump(log, f, indent=1)
    print(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
