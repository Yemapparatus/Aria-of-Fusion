"""character-swap spike, step 4: a swap 8 frames into a jump (room 2), on a swap test ROM. Traces mode, x, y, state,
vy and the +0x10 flag word for 50 frames, both directions (Soma->Julius, then Julius->Soma). Writes build/character-swap/<tag>/.
Usage: python3 -I midair.py <rom> <tag>"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu import Emu, OUT, aria_new_game, PLAYER  # noqa: E402

rom, tag = sys.argv[1], sys.argv[2]
odir = os.path.join(OUT, tag)
os.makedirs(odir, exist_ok=True)
e = Emu(rom)
MAIL = 0x0203F810
aria_new_game(e)
r0 = e.rd(0x02000088)
e.keys("RIGHT")
for _ in range(60):
    e.run(30)
    if e.rd(0x02000088) != r0:
        break
e.keys("none")
e.run(240)
e.cmd("savestate %s/room2.state" % odir)
res = {}


def tr(n):
    out = []
    for _ in range(n):
        e.run(1)
        out.append([e.rd(0x02013266, 8), e.rds(PLAYER + 0x42, 16), e.rds(PLAYER + 0x46, 16), e.rd(PLAYER + 0x0A, 8),
                    round(e.rds(PLAYER + 0x4C) / 65536, 3), e.rb(PLAYER + 0x10, 4).hex()])
    return out


for label in ("soma_to_julius", "julius_to_soma"):
    e.keys("A")
    res[label + "_jump8"] = tr(8)
    e.wr(MAIL, 8, 1)
    res[label + "_after"] = tr(50)
    e.keys("none")
    e.run(30)
    e.cmd("screenshot %s/midair-%s.png force" % (odir, label))
res["final"] = e.close().get("result")
with open(os.path.join(odir, "midair.json"), "w") as f:
    json.dump(res, f, indent=1)
for k, v in res.items():
    if isinstance(v, list):
        print(k)
        for x in v[::4]:
            print("  ", x)
    else:
        print(k, v)
