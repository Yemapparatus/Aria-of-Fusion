"""Spike (lane C, batch 16): New as Soma on IMG, the rooms of ROOMS by Aria's room request (sweep.py's way, no START),
then FRAMES frames filmed every STEP frames with the facts (pictures build/c16-compass/film-<n>.png)."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sweep as SW  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import aria_save as AS  # noqa: E402
from emu_checks.adventure_play import Play, choose, launch, wait_screen  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

out = os.path.join(projconfig.BUILD, "c16-compass")
C.set_out(os.path.join(out, "spike"))
img = os.environ.get("IMG", os.path.join(projconfig.BUILD, "leadseed", "lead.gba"))
t = T.Tracer(img, os.path.join(out, "tmp-film"))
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
    for spec in os.environ.get("ROOMS", "9-1,9-2").split(","):
        s, r = (int(v) for v in spec.split("-"))
        aria_room_request(t, s, r, 0x80, 0x60)
        t.write(0x020003FC, 32, 0)
        t.run(20)
        for _ in range(30):
            if AS.controllable(t):
                break
            t.run(10)
        print(spec, json.dumps(SW.facts(t)), flush=True)
    step = int(os.environ.get("STEP", "30"))
    for n in range(int(os.environ.get("FRAMES", "600")) // step):
        t.run(step)
        f = SW.facts(t)
        f["42c"] = "0x%08X" % t.read(0x0200042C)
        print(n, json.dumps(f), flush=True)
        t.shot(os.path.join(out, "film-%02d.png" % n))
finally:
    t.close()
