"""Spike (lane C, batch 16): the first seconds of New as Soma (or Samus, HERO=samus) on IMG; facts and pictures."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sweep as SW  # noqa: E402
from emu_checks.adventure_play import Play, choose, launch, wait_screen  # noqa: E402
from emu_checks import _common as C  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

out = os.path.join(projconfig.BUILD, "c16-compass")
C.set_out(os.path.join(out, "spike"))
img = os.environ.get("IMG", os.path.join(projconfig.BUILD, "leadseed", "lead.gba"))
t = T.Tracer(img, os.path.join(out, "tmp-start"))
t.sram_load(b"\xff" * T.SRAM_SIZE)
t.cmd("reset")
P = []
p = Play(t, P)
try:
    wait_screen(p)
    t.shot(os.path.join(out, "start-0.png"))
    for i, k in enumerate(os.environ.get("KEYS", "A,A,DOWN").split(",")):
        choose(p, k)
        t.shot(os.path.join(out, "start-%d.png" % (i + 1)))
    print(launch(p, "aria", "New", P))
    from emu_checks import aria_save as AS
    for i in range(int(os.environ.get("N", "6"))):
        for _ in range(6):
            if AS.controllable(t):
                break
            p.press(os.environ.get("SKIP", "START"), 2, 8)
        f = SW.facts(t)
        print(i, json.dumps(f), flush=True)
        t.shot(os.path.join(out, "start-r%d.png" % i))
finally:
    t.close()
print(P)
