"""Spike (lane C, batch 16): after ROOMS (sweep.py's walk), profile PROF frames and say whether Aria's HP display draw
(sub_08042E98), the mark's and the compass's code ran; and read the compass's conditions. On IMG with the bundle's
ELFs (ELF_DIR, default build/rando/bundle/units)."""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sweep as SW  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import aria_save as AS  # noqa: E402
from emu_checks.adventure_play import Play, choose, launch, wait_screen  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import layout  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402


def syms(elf):
    nm = os.path.join(projconfig.ROOT, ".tools", "arm-gnu-toolchain-14.3.rel1", "bin", "arm-none-eabi-nm")
    out = subprocess.run([nm, elf], capture_output=True, text=True).stdout
    return {ln.split()[2]: int(ln.split()[0], 16) for ln in out.splitlines() if len(ln.split()) == 3}


def main():
    out = os.path.join(projconfig.BUILD, "c16-compass")
    C.set_out(os.path.join(out, "spike"))
    img = os.environ.get("IMG", os.path.join(projconfig.BUILD, "leadseed", "lead.gba"))
    elf_dir = os.environ.get("ELF_DIR", os.path.join(projconfig.BUILD, "rando", "bundle", "units"))
    A = syms(os.path.join(elf_dir, "aria", "aria.elf"))
    L = layout.load()
    want = {"hud_draw": L.to_combined("aria", 0x08042E98), "dg_hook": A["aria_dg_hud_hook"],
            "dg_hud": A["aria_dg_hud"], "compass_hud": A["aria_compass_hud"]}
    t = T.Tracer(img, os.path.join(out, "tmp-probe"))
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    P = []
    p = Play(t, P)
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "New as Soma", P)
        for _ in range(120):
            if AS.controllable(t):
                break
            p.press("START", 2, 8)
        p.run(30)
        for spec in os.environ.get("ROOMS", "9-2,9-5").split(","):
            s, r = (int(v) for v in spec.split("-"))
            t.write(AS.MAXHP, 16, 999)
            t.write(AS.HP, 16, 999)
            aria_room_request(t, s, r, 0x80, 0x60)
            t.write(0x020003FC, 32, 0)
            t.run(20)
            for _ in range(30):
                if AS.controllable(t):
                    break
                t.run(10)
            for _ in range(60):
                if AS.controllable(t):
                    break
                p.press("START", 2, 8)
            t.run(40)
            f = SW.facts(t)
            path = os.path.join(out, "prof-%d-%d.txt" % (s, r))
            t.cmd("prof 2 %s" % path)
            ran = {}
            blocks = {int(a, 16): int(c) for a, c in (ln.split() for ln in open(path))}
            for k, v in want.items():
                ran[k] = blocks.get((v & ~1) & ~0xF, 0) + blocks.get(((v & ~1) & ~0xF) + 0x10, 0)
            f["ran"] = ran
            f["want"] = [s, r]
            f["flags42c"] = "0x%08X" % t.read(0x0200042C)
            f["hud_entity_draw"] = None
            print(json.dumps(f), flush=True)
            t.shot(os.path.join(out, "probe-%d-%d.png" % (s, r)))
    finally:
        t.close()


if __name__ == "__main__":
    main()
