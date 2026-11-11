"""Independent check of port-samus-ram.md (verifier pass). Vanilla Aria to control with the spike's tracer, then:
the byte Aria holds at 0x03004810 (gSamusUseYVelocityForX's address, which the samus-proto narrowed swap leaves
out), and an IWRAM value diff from control over about 900 frames of play (walk, attack, pause, map). Writes dumps to
build/verify-samus-ram/ (git-ignored). Run from the repository root."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run  # noqa: E402  (the spike's session helpers and constants)

OUT = os.path.join(run.ROOT, "build", "verify-samus-ram")


def main():
    sys.path.insert(0, os.path.join(run.ROOT, "tools"))
    import projconfig
    rom = projconfig.path(projconfig.load(), "ARIA_ROM")
    run.sram_trace.build = lambda force=False: run.BIN
    run.sram_trace.BIN = run.BIN
    os.makedirs(OUT, exist_ok=True)
    t = run.sram_trace.Tracer(rom, os.path.join(OUT, "scratch"), timeout=58)
    A_GS, A_MENU, A_LOCK, A_PUPD, A_HP = run.A_GS, run.A_MENU, run.A_LOCK, run.A_PUPD, run.A_HP
    press = run.press

    def in_control():
        return (t.read(A_GS, 8) == 4 and t.read(A_MENU, 8) == 1 and t.read(A_LOCK, 8) == 0
                and t.read(A_PUPD) != 0 and t.read(A_HP, 16) > 0)
    log = {}
    try:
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
        log["control_frame"] = t.frame()
        a = t.mem(0x03000000, 0x8000)
        log["b_4810_at_control"] = a[0x4810]
        press(t, "RIGHT", 240)
        press(t, "A", 20, 30)
        press(t, "B", 3, 30)
        press(t, "RIGHT+B", 120, 10)
        press(t, "START", 4, 90)
        press(t, "B", 2, 60)
        press(t, "SELECT", 2, 60)
        press(t, "B", 2, 60)
        press(t, "RIGHT", 240)
        b = t.mem(0x03000000, 0x8000)
        t.shot(os.path.join(OUT, "aria-play.png"))
        log["end_frame"] = t.frame()
        log["b_4810_at_end"] = b[0x4810]
        with open(os.path.join(OUT, "iwram-control.bin"), "wb") as fh:
            fh.write(bytes(a))
        with open(os.path.join(OUT, "iwram-end.bin"), "wb") as fh:
            fh.write(bytes(b))
        ch = [i for i in range(0x8000) if a[i] != b[i]]
        log["changed_total"] = len(ch)
        log["changed_6000_7C80"] = [hex(0x03000000 + i) for i in ch if 0x6000 <= i < 0x7C80][:40]
        log["nonzero_6000_7C80_at_end"] = sum(1 for i in range(0x6000, 0x7C80) if b[i])
        log["changed_in_private_spans"] = sum(1 for i in ch if any(lo <= i < hi for lo, hi in (
            (0x110, 0x124), (0x7A7, 0x7C0), (0x7F8, 0x8B8), (0x8C4, 0x954), (0x960, 0xB84), (0x1243, 0x147C),
            (0x4810, 0x4812), (0x4D28, 0x4D90))))
    finally:
        t.close()
    with open(os.path.join(OUT, "verify-log.json"), "w") as fh:
        json.dump(log, fh, indent=1)
    print(json.dumps(log))


if __name__ == "__main__":
    main()
