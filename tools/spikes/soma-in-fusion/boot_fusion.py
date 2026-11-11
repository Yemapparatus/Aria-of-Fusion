"""Boot Fusion (USA) to Samus in control after a new game; keep build/soma-in-fusion/fusion-control.state.
Watches gMainGameMode 0x03000BDE (byte), gSubGameMode1 and Samus pose 0x03001245 / x,y 0x0300125A/C.
"""
import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from emu import Emu, MF_ROM, OUT
e = Emu(MF_ROM, aos=False)
log = []
def st():
    return {"f": e.cmd("status")["frame"], "gm": e.rd(0x03000BDE, 16), "pose": e.rd(0x03001245, 8),
            "x": e.rd(0x0300125A, 16), "y": e.rd(0x0300125C, 16), "area": e.rd(0x0300002C, 8), "room": e.rd(0x0300002D, 8)}
e.run(400)
seq = sys.argv[1] if len(sys.argv) > 1 else "START,run60,A,run60,A,run60,A,run60,A,run60,A,run60"
for step in seq.split(","):
    if step.startswith("run"):
        e.run(int(step[3:]))
    elif step.startswith("shot"):
        e.shot(step[4:] + ".png")
    elif step.startswith("hold"):
        k, n = step[4:].split(":"); e.cmd("keys " + k); e.run(int(n)); e.cmd("keys none")
    else:
        e.press(step, 4, 20)
    log.append((step, st()))
for l in log: print(json.dumps(l))
if os.environ.get("SAVE"):
    e.cmd("savestate %s/%s" % (OUT, os.environ["SAVE"]))
e.shot("fusion-last.png")
print(e.close().get("result"))
